"""Review findings on arm, stop, connect and options (FakeBus)."""

from __future__ import annotations

import json
import math
import os
import threading

import numpy as np
import pytest

from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.engine import config as config_mod
from djr_a6_autotune.engine.config import OptionError, config_for_axis, validate_option
from djr_a6_autotune.service import BadRequest, NotFound, ServiceError


def _noisy(bus, slave, sigma_raw=300.0):
    real = bus.capture

    def capture(seconds, slaves=None):
        cap = real(seconds, slaves)
        rng = np.random.default_rng(1)
        cap.torque[slave] = cap.torque[slave] + rng.normal(0.0, sigma_raw, cap.torque[slave].size)
        return cap

    bus.capture = capture


def _enabled(h, slave):
    return next(a.enabled for a in h.bus.snapshot().axes if a.position == slave)


# ------------------------------------------------------------------ arm


def test_arm_refuses_while_another_axis_plays(harness):
    h = harness().connect()
    h.svc._rt["Y"].job = object()
    try:
        with pytest.raises(ServiceError, match="another axis is moving"):
            h.svc.arm("X")
    finally:
        h.svc._rt["Y"].job = None
    assert not _enabled(h, 0)
    h.svc.arm("X")


def test_arm_refuses_while_a_motion_job_holds_the_lock(harness):
    h = harness().connect()
    assert h.svc._motion.acquire(blocking=False)
    try:
        with pytest.raises(ServiceError, match="another move is running"):
            h.svc.arm("X")
    finally:
        h.svc._motion.release()
    assert not _enabled(h, 0)


def test_a_failure_after_enable_switches_the_drive_off(harness):
    h = harness().connect()

    def broken(*a, **k):
        raise RuntimeError("trip write failed")

    h.bus.set_ferr_trip = broken
    with pytest.raises(ServiceError, match="trip write failed"):
        h.svc.arm("X")
    assert not _enabled(h, 0)
    x = h.axis("X")
    assert not x["armed"] and "trip write failed" in x["error"]


def test_axis_is_not_armed_while_the_noise_check_listens(harness):
    h = harness().connect()
    seen = []
    real = h.bus.capture

    def capture(seconds, slaves=None):
        seen.append(h.svc._rt["X"].armed)
        with pytest.raises(ServiceError, match="being armed"):
            h.svc.jog("Y", 1.0)
        return real(seconds, slaves)

    h.svc.arm("Y")
    h.bus.capture = capture
    h.svc.arm("X")
    assert seen == [False]
    assert h.axis("X")["armed"]


def test_noisy_drive_that_will_not_switch_off_stops_the_bus(harness):
    h = harness().connect()
    _noisy(h.bus, 0)
    stops = []
    real_stop = h.bus.stop_all
    h.bus.stop_all = lambda reason="user": (stops.append(reason), real_stop(reason))

    def no_disable(slave):
        raise RuntimeError("SDO timeout")

    h.bus.disable = no_disable
    with pytest.raises(ServiceError, match="may still be powered"):
        h.svc.arm("X")
    assert stops
    x = h.axis("X")
    assert not x["armed"]
    assert "may still be powered" in x["error"] and "E-stop" in x["error"]


def test_noisy_vertical_axis_returns_a_warning_and_keeps_the_error(harness):
    setup = MachineSetup(interface="sim://a6x4", axes=[AxisSetup("Z", 0, vertical=True)])
    h = harness(setup).connect()
    _noisy(h.bus, 0)
    out = h.svc.arm("Z")
    assert "vertical" in out["warning"]
    z = h.axis("Z")
    assert z["armed"] and z["enabled"] and "noisy at standstill" in z["error"]


def test_quiet_arm_returns_no_warning(harness):
    h = harness().connect()
    assert h.svc.arm("X") == {}


def test_capture_failure_while_something_moves_refuses_the_arm(harness):
    h = harness().connect()

    def broken(seconds, slaves=None):
        h.svc._rt["Y"].job = object()  # something started meanwhile
        raise RuntimeError("capture busy")

    h.bus.capture = broken
    try:
        with pytest.raises(ServiceError, match="while another axis moves"):
            h.svc.arm("X")
    finally:
        h.svc._rt["Y"].job = None
    assert not _enabled(h, 0) and not h.axis("X")["armed"]


# ------------------------------------------------------------------ stop


def test_stop_switches_off_a_drive_that_is_on_but_not_armed(harness):
    h = harness().connect()
    h.bus.enable(1)  # e.g. an arm that failed half way
    assert _enabled(h, 1) and not h.axis("Y")["armed"]
    h.svc.stop()
    assert not _enabled(h, 1)


def test_stop_leaves_a_vertical_axis_holding_even_when_not_armed(harness):
    setup = MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0), AxisSetup("Z", 1, vertical=True)])
    h = harness(setup).connect()
    h.bus.enable(1)
    h.svc.stop()
    assert _enabled(h, 1)
    assert any("Z still powered" in e["message"] for e in h.of("log"))


# --------------------------------------------------------------- connect


def _saved(h):
    with open(h.svc.paths.setup_file, "r", encoding="utf-8") as fh:
        return json.load(fh)


def test_connect_body_with_a_partial_axis_keeps_the_saved_safety_fields(harness):
    setup = MachineSetup(
        interface="sim://a6x4",
        axes=[AxisSetup("X", 0, travel_neg=3.0, travel_pos=4.0, max_vel=20.0, ferr_trip=0.2)],
    )
    h = harness(setup).connect()
    h.svc.disconnect()
    h.svc.connect({"interface": "sim://a6x4", "axes": [{"name": "X", "slave": 0, "max_accel": 500.0}]})
    x = h.svc.get_setup().axes[0]
    assert (x.travel_neg, x.travel_pos, x.max_vel, x.ferr_trip, x.max_accel) == (3.0, 4.0, 20.0, 0.2, 500.0)


def test_connect_body_with_a_new_axis_must_give_the_safety_fields(harness):
    h = harness().connect()
    h.svc.disconnect()
    with pytest.raises(BadRequest, match="travel_neg"):
        h.svc.connect({"interface": "sim://a6x4", "axes": [{"name": "Q", "slave": 2}]})
    assert [a["name"] for a in _saved(h)["axes"]] == ["X", "Y"]


def test_a_failed_connect_saves_nothing(harness):
    h = harness().connect()
    h.svc.disconnect()
    full = {k: 1.0 for k in ("counts_per_unit", "travel_neg", "travel_pos", "max_vel", "max_accel", "ferr_trip")}
    full["vertical"] = False
    with pytest.raises(ServiceError, match="no drive at bus position 9"):
        h.svc.connect({"interface": "sim://a6x4", "axes": [{"name": "Q", "slave": 9, **full}]})
    assert [a["name"] for a in _saved(h)["axes"]] == ["X", "Y"]
    assert [a.name for a in h.svc.get_setup().axes] == ["X", "Y"]


# --------------------------------------------------------------- options


def test_options_must_be_known_finite_and_in_range():
    axis = AxisSetup("X", 0)
    for bad in (
        {"nonsense": 1},
        {"speed_gain_max_hz": float("nan")},
        {"speed_gain_max_hz": float("inf")},
        {"speed_gain_max_hz": -5.0},
        {"speed_gain_max_hz": 1e9},
        {"max_steps_per_phase": 2.5},
        {"max_steps_per_phase": True},
        {"live_writes": "yes"},
        {"sweep_speed_gains_hz": [50.0, float("nan")]},
        {"sweep_speed_gains_hz": "abc"},
        {"profile": "aggressive"},
        {"no_ff": "true"},
    ):
        with pytest.raises(OptionError):
            config_for_axis(axis, "balanced", options=bad)
    cfg, ignored = config_for_axis(axis, "balanced", options={"margin_ratio": 0.4, "live_writes": 1})
    assert cfg.margin_ratio == 0.4 and cfg.live_writes is True and ignored == []
    assert validate_option("max_steps_per_phase", 4.0) == 4


def test_every_default_is_inside_its_own_bounds():
    for f in config_mod.fields(config_mod.OneClickConfig):
        if f.name in config_mod._RESERVED:
            continue
        validate_option(f.name, f.default)
    for profile in config_mod.PROFILES.values():
        for key, value in profile.items():
            validate_option(key, value)


def test_a_bad_option_is_a_bad_request_and_starts_nothing(harness):
    h = harness().connect()
    h.svc.arm("X")
    with pytest.raises(BadRequest, match="speed_gain_max_hz"):
        h.svc.start_tune(TuneRequest(axes=["X"], options={"speed_gain_max_hz": float("nan")}))
    assert not h.svc._tune.running


def _parent(h, profile="conservative", options=None, run_id="20260101_000000_X"):
    folder = os.path.join(h.svc.paths.runs_dir, run_id)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "run.json"), "w", encoding="utf-8") as fh:
        json.dump({"run_id": run_id, "profile": profile, "axes": ["X"],
                   "request": {"axes": ["X"], "profile": profile, "options": options or {}},
                   "status": "improved", "summary": {}}, fh)
    return run_id


def test_retune_in_the_service_only_tightens(harness):
    h = harness().connect()
    h.svc.arm("X")
    parent = _parent(h, "conservative", {"speed_gain_max_hz": 80.0})
    for req, match in (
        (TuneRequest(axes=["X"], profile="balanced", parent_run=parent), "looser than the parent"),
        (TuneRequest(axes=["X"], parent_run=parent, options={"speed_gain_max_hz": 100.0}), "looser"),
        (TuneRequest(axes=["X"], parent_run=parent, options={"speed_gain_max_hz": float("nan")}), "finite|positive"),
        (TuneRequest(axes=["X"], parent_run=parent, options={"rest_noise_max_ratio": 0}), "positive|outside"),
    ):
        with pytest.raises(BadRequest, match=match):
            h.svc.start_tune(req)
        assert not h.svc._tune.running
    with pytest.raises(NotFound):
        h.svc.start_tune(TuneRequest(axes=["X"], parent_run="nope"))


def test_retune_with_tighter_limits_is_accepted(harness):
    h = harness().connect()
    parent = _parent(h, "balanced", {"speed_gain_max_hz": 80.0})
    h.svc._check_retune_tightens(
        TuneRequest(axes=["X"], profile="conservative", parent_run=parent,
                    options={"speed_gain_max_hz": 70.0, "rest_noise_max_ratio": 2.0})
    )
    for value in (float("nan"), float("inf"), 0, -1, True):
        with pytest.raises(BadRequest, match="positive"):
            h.svc._check_retune_tightens(
                TuneRequest(axes=["X"], parent_run=parent, options={"speed_gain_max_hz": value})
            )


def _retune_check(tmp_path, parent_options, options):
    import json
    import types
    from djr_a6_autotune.contracts import TuneRequest
    from djr_a6_autotune.service import AutotuneService

    (tmp_path / "r1").mkdir()
    (tmp_path / "r1" / "run.json").write_text(json.dumps(
        {"profile": "conservative", "request": {"profile": "conservative", "options": parent_options}}))
    fake = types.SimpleNamespace(paths=types.SimpleNamespace(runs_dir=str(tmp_path)),
                                 PROFILE_ORDER=AutotuneService.PROFILE_ORDER,
                                 RETUNE_KEYS=AutotuneService.RETUNE_KEYS)
    req = TuneRequest(axes=["X"], profile="conservative", parent_run="r1", options=options)
    AutotuneService._check_retune_tightens(fake, req)
    return req


@pytest.mark.parametrize("opts", [
    {"speed_step_ratio": 3.0}, {"torque_guard_pct": 400}, {"ms_max": 0}, {"racking_gate_ratio": 1.0},
])
def test_a_retune_can_not_change_other_options(tmp_path, opts):
    with pytest.raises(BadRequest, match="can not be changed"):
        _retune_check(tmp_path, {}, opts)


def test_a_retune_keeps_the_parents_limits_when_left_out(tmp_path):
    req = _retune_check(tmp_path, {"speed_gain_max_hz": 60.0, "rest_noise_max_pct": 1.0}, {})
    assert req.options["speed_gain_max_hz"] == 60.0
    assert req.options["rest_noise_max_pct"] == 1.0


def test_drive_cycles_reads_what_the_drive_has_and_blanks_the_rest(harness):
    h = harness().connect()
    h.bus.set_raw(0, 0x1C32, 5, 250_000, size=4)
    first, second = (d for d in h.svc.drive_cycles() if d["slave"] in (0, 1))
    assert first["min_cycle_us"] == 250.0 and first["input_min_us"] is None
    assert second["min_cycle_us"] is None and second["sync_types"] == []
