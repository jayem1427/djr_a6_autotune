"""Ganged axes through the service: one axis, two drives, on ``sim://gantry``.

Drives 0 and 1 of the simulator are the two ends of one beam. The service
sets them up as axis X with a second drive, arms, jogs, tunes, stops and
restores them as one.
"""

from __future__ import annotations

import os
import struct
import threading
import time

import numpy as np
import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, Follower, MachineSetup, TuneRequest
from djr_a6_autotune.engine.gang import GangTuneIO
from djr_a6_autotune.engine.io import TuneIOError
from djr_a6_autotune.linuxcnc_import import import_ini
from djr_a6_autotune.service import AutotuneService, ServiceError, setup_from_dict, validate_setup

GANTRY_INI = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "fixtures", "gantry", "gantry.ini")
)
SPEED_GAIN = (0x2001, 0x02)  # 0.1 Hz
POS_GAIN = (0x2001, 0x01)  # 0.1 rad/s


def wr16(bus, slave, index, sub, value):
    bus.sdo_write(slave, index, sub, struct.pack("<H", int(value)))


def rd16(bus, slave, index, sub):
    return struct.unpack("<H", bus.sdo_read(slave, index, sub, 2))[0]


def gantry_setup(**axis_kw) -> MachineSetup:
    return MachineSetup(
        name="gantry",
        interface="sim://gantry",
        axes=[AxisSetup("X", 0, followers=[Follower(1, 1)], **axis_kw), AxisSetup("Y", 2)],
    )


@pytest.fixture
def make_svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    made = []

    def _make(setup=None):
        s = AutotuneService(
            bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
            home=str(tmp_path / f"home{len(made)}"),
            engine_overrides={"settle_hold_s": 0.02},
            disable_settle_s=0.0,
        )
        made.append(s)
        s.connect(setup or gantry_setup())
        return s

    yield _make
    for s in made:
        s.close()


@pytest.fixture
def svc(make_svc):
    return make_svc()


def axis(svc, name="X"):
    return next(a for a in svc.status()["axes"] if a["name"] == name)


def enabled(svc):
    return {a.position: a.enabled for a in svc._bus.snapshot().axes}


def gains(svc, slave):
    return {k: v for k, v in svc._rt["X"].profile.read_params(svc._bus, slave, 13107.2)[0].items()}


# ---- set-up checks ---------------------------------------------------------


def test_setup_checks_refuse_bad_gangs():
    def bad(axes, match):
        with pytest.raises(ServiceError, match=match):
            validate_setup(MachineSetup(interface="sim://gantry", axes=axes))

    bad([AxisSetup("X", 0, followers=[Follower(0)])], "own drive|same drive|second drive")
    bad([AxisSetup("X", 0, followers=[Follower(1)]), AxisSetup("Y", 1)], "drive 1")
    bad([AxisSetup("X", 0, followers=[Follower(1), Follower(2)])], "one second drive|at most")
    bad([AxisSetup("X", 0, followers=[Follower(2)]), AxisSetup("Y", 1, followers=[Follower(2)])], "same second drive")
    bad([AxisSetup("X", 0, followers=[Follower(1, 0)])], "direction")
    bad([AxisSetup("X", 0, followers=[Follower(1)], racking_limit=0.0)], "racking")
    bad([AxisSetup("X", 0, followers=[Follower(1)], racking_limit=50.0)], "racking")
    warnings = validate_setup(MachineSetup(interface="sim://gantry", axes=[AxisSetup("X", 0, followers=[Follower(1, -1)])]))
    assert any("ganged with drive 1" in w for w in warnings)


def test_setup_round_trips_through_the_dict_form():
    data = {"interface": "sim://gantry", "axes": [{"name": "X", "slave": 0, "racking_limit": 0.1,
            "followers": [{"slave": 1, "direction": -1, "limit_inputs": [{"bit": 4, "side": "both"}]}]}]}
    setup = setup_from_dict(data)
    f = setup.axes[0].followers[0]
    assert (f.slave, f.direction, f.limit_inputs[0].bit) == (1, -1, 4)
    assert setup.axes[0].racking_limit == 0.1


def test_fake_bus_refuses_a_gang(harness):
    h = harness(MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0, followers=[Follower(1)])]))
    with pytest.raises(ServiceError, match="real-time core"):
        h.connect()


# ---- arm, jog, stop ----------------------------------------------------------


def test_arm_enables_both_and_jog_moves_both(svc):
    svc.arm("X")
    assert enabled(svc)[0] and enabled(svc)[1] and not enabled(svc)[2]
    gang = axis(svc)["gang"]
    assert gang["slave"] == 1 and gang["enabled"] and not gang["fault"]
    assert gang["racking"] is not None and abs(gang["racking"]) < 0.01
    before = {a.position: a.pos_counts for a in svc._bus.snapshot().axes}
    svc.jog("X", 2.0, 10.0)
    assert svc.wait_idle(10.0)
    time.sleep(0.1)
    after = {a.position: a.pos_counts for a in svc._bus.snapshot().axes}
    for s in (0, 1):
        assert after[s] - before[s] == pytest.approx(2.0 * 13107.2, abs=200)
    gang = axis(svc)["gang"]
    assert gang["racking_peak"] < 0.2 / 2


def test_the_second_drive_cannot_move_alone(svc):
    svc.arm("X")
    bus = svc._bus
    a = next(x for x in bus.snapshot().axes if x.position == 1)
    with pytest.raises(rt.MotionRefused):
        bus.play({1: np.full(50, float(a.cmd_counts))})
    with pytest.raises(rt.MotionRefused):
        bus.enable(1)
    with pytest.raises(ServiceError):
        validate_setup(MachineSetup(interface="sim://gantry",
                                    axes=[AxisSetup("X", 0, followers=[Follower(1)]), AxisSetup("Y", 1)]))


def test_mirrored_soft_limits_and_racking_in_the_scope(svc):
    svc.arm("X")
    rt_ = svc._rt["X"]
    assert rt_.follower_origin_counts is not None
    seen = []
    svc.subscribe(lambda e: seen.append(e) if e.get("type") == "scope" else None)
    svc.jog("X", 1.0, 10.0)
    svc.wait_idle(10.0)
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not any("racking" in (e.get("axes", {}).get("X") or {}) for e in seen):
        time.sleep(0.05)
    assert any("racking" in (e.get("axes", {}).get("X") or {}) for e in seen)


def test_stop_switches_both_off(svc):
    svc.arm("X")
    svc.jog("X", 5.0, 5.0)
    time.sleep(0.1)
    svc.stop()
    st = enabled(svc)
    assert not st[0] and not st[1]
    assert not axis(svc)["armed"]


def test_disarm_switches_both_off(svc):
    svc.arm("X")
    svc.disarm("X")
    assert not enabled(svc)[0] and not enabled(svc)[1]


def test_second_drive_dropping_out_disarms_the_axis(svc):
    svc.arm("X")
    svc._bus.disable(1)  # the core switches the partner off too
    time.sleep(0.05)
    assert not axis(svc)["armed"]


# ---- writes, backups, restore -----------------------------------------------


def test_param_write_goes_to_both_and_restore_puts_both_back(svc):
    wr16(svc._bus, 1, *SPEED_GAIN, 300)  # the two sides start different
    start0 = rd16(svc._bus, 0, *SPEED_GAIN)
    backup = svc._save_backup("X", "start")
    out = svc.write_params("X", {"speed_gain_hz": 45.0})
    assert out["backup_id"]
    assert rd16(svc._bus, 0, *SPEED_GAIN) == 450 and rd16(svc._bus, 1, *SPEED_GAIN) == 450
    svc.restore_backup("X", backup)
    assert rd16(svc._bus, 0, *SPEED_GAIN) == start0
    assert rd16(svc._bus, 1, *SPEED_GAIN) == 300


def test_gang_backup_holds_both_drives(svc):
    wr16(svc._bus, 1, *SPEED_GAIN, 333)
    backup = svc._save_backup("X", "both")
    import json

    with open(os.path.join(svc._backup_dir("X"), backup + ".json")) as fh:
        data = json.load(fh)
    assert data["followers"][0]["slave"] == 1
    assert any(abs(v - 33.3) < 1e-6 for v in data["followers"][0]["params"].values())


def test_compare_head_to_head_rigidity_and_simultaneous_refuse_a_gang(svc):
    svc.arm("X")
    svc.arm("Y")
    with pytest.raises(ServiceError, match="ganged"):
        svc.compare("X", ["current"])
    with pytest.raises(ServiceError, match="ganged"):
        svc.head_to_head("X", [{"algorithm": "default"}])
    with pytest.raises(ServiceError, match="ganged"):
        svc.rigidity_readout("X")
    with pytest.raises(ServiceError, match="two drives"):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="simultaneous"))


# ---- tuning ------------------------------------------------------------------


def _tune(svc, **kw):
    run_id = svc.start_tune(TuneRequest(axes=["X"], profile="conservative", **kw))
    assert svc.wait_tune(300.0)
    return svc.get_run(run_id)


def test_full_tune_ends_with_the_same_gains_on_both_sides(svc):
    svc.arm("X")
    run = _tune(svc)
    res = run["summary"]["X"]
    assert run["status"] in ("improved", "margin_limited", "no_change"), (run["status"], res["reason"])
    assert gains(svc, 0) == gains(svc, 1)
    metrics = res["after"]["metrics"] or {}
    assert metrics.get("racking_peak") is not None
    assert metrics["racking_peak"] < 0.2
    assert axis(svc)["gang"]["racking_peak"] < 0.2
    assert enabled(svc)[0] and enabled(svc)[1]


def test_arm_refuses_a_gang_whose_drives_hold_different_gains(svc):
    wr16(svc._bus, 1, *SPEED_GAIN, rd16(svc._bus, 1, *SPEED_GAIN) + 50)
    with pytest.raises(ServiceError, match="different gains.*Restore a backup or Undo"):
        svc.arm("X")
    assert not enabled(svc)[0] and not enabled(svc)[1]


def test_different_starting_gains_are_made_equal_first_and_undo_restores_both(svc):
    # Arm refuses a mismatched pair, so the gains part after arming.
    svc.arm("X")
    wr16(svc._bus, 0, *SPEED_GAIN, 400)
    wr16(svc._bus, 1, *SPEED_GAIN, 250)  # the softer side
    run = _tune(svc, options={"max_steps_per_phase": 2})
    res = run["summary"]["X"]
    assert gains(svc, 0) == gains(svc, 1)
    assert any("softer" in n for n in res["notes"])
    assert "pre_equalise" in res["backup_before"]
    svc.disarm("X")
    svc.restore_backup("X", res["backup_before"])
    assert rd16(svc._bus, 0, *SPEED_GAIN) == 400
    assert rd16(svc._bus, 1, *SPEED_GAIN) == 250


def test_a_gain_changed_behind_the_tuners_back_stops_the_run(svc):
    svc.arm("X")
    bus = svc._bus
    done = []

    def tamper(e):
        if e.get("type") == "tune.progress" and e.get("phase") == "speed" and not done:
            done.append(1)
            wr16(bus, 1, *POS_GAIN, rd16(bus, 1, *POS_GAIN) + 37)

    svc.subscribe(tamper)
    run = _tune(svc)
    assert done, "never reached the speed phase"
    res = run["summary"]["X"]
    assert run["status"] == "failed", (run["status"], res["reason"])
    assert "same gains" in res["reason"]


def test_gang_io_refuses_a_mismatched_readback(svc):
    svc.arm("X")
    setup, rt_ = svc._axis("X"), svc._rt["X"]
    io = svc._io(setup, rt_)
    assert isinstance(io, GangTuneIO)
    io.check_sides_match()  # equal on a fresh sim
    wr16(svc._bus, 1, *POS_GAIN, rd16(svc._bus, 1, *POS_GAIN) + 10)
    with pytest.raises(TuneIOError, match="same gains"):
        io.check_sides_match()


def test_sweep_halves_the_racking_limit_and_puts_it_back(svc, monkeypatch):
    svc.arm("X")
    setup, rt_ = svc._axis("X"), svc._rt["X"]
    io = svc._io(setup, rt_)
    seen = []
    real = svc._bus.set_racking_limit
    monkeypatch.setattr(svc._bus, "set_racking_limit", lambda s, c: (seen.append(c), real(s, c)))
    out = io.sweep(0.5, 60.0, 0.3)
    assert out["ok"], out["reason"]
    full = 0.2 * 13107.2
    assert seen[0] == pytest.approx(full / 2) and seen[-1] == pytest.approx(full)
    assert svc._bus.gang_status(0)["limit_counts"] == pytest.approx(full)


# ---- LinuxCNC import -----------------------------------------------------------


def test_gantry_ini_imports_as_one_ganged_axis():
    result = import_ini(GANTRY_INI)
    names = [a.name for a in result.setup.axes]
    assert names == ["X", "Y", "Z"]
    y = result.setup.axes[1]
    assert y.slave == 1 and len(y.followers) == 1
    f = y.followers[0]
    assert f.slave == 2 and f.direction == -1  # SCALE is negative on the second joint
    assert [li.bit for li in f.limit_inputs] == [4]
    assert y.max_vel == 200.0  # the slower of the two joints
    assert any("two joints drive this axis" in w for w in result.warnings)
    validate_setup(result.setup)


# ---- racking gate in the engine ---------------------------------------------


def test_racking_gate_refuses_a_step_that_pulls_the_sides_apart(svc):
    from djr_a6_autotune.engine.tuner import OneClickTuner

    setup, rt_ = svc._axis("X"), svc._rt["X"]
    cfg, _ = svc._engine_config(setup, TuneRequest(axes=["X"], profile="conservative"))
    engine = OneClickTuner(cfg, svc._io(setup, rt_, cfg))
    t = np.arange(2000) / 1000.0
    samples = 1e-4 * np.sin(2 * np.pi * 3 * t)
    meta = {"fs_hz": 1000.0, "torque_pct": np.zeros_like(t), "pos_cmd": np.zeros_like(t)}

    m, _ = engine._score("no_gate_yet", samples, {**meta, "racking_peak": 0.05, "racking_rms": 0.01}, fatal=False)
    assert "racking" not in m.unstable_why  # no baseline yet: nothing to compare with
    assert m.metrics()["racking_peak"] == 0.05

    engine._racking_ref, engine._racking_spread = 0.004, 0.0005
    limit = engine._racking_limit()
    assert limit == pytest.approx(0.004 + max(0.001, cfg.racking_gate_ratio * 0.004, cfg.racking_gate_floor))
    ok, _ = engine._score("close", samples, {**meta, "racking_peak": limit * 0.99, "racking_rms": 0.001}, fatal=False)
    assert "racking" not in ok.unstable_why and engine._too_loud(ok) == ""
    bad, _ = engine._score("apart", samples, {**meta, "racking_peak": limit * 1.5, "racking_rms": 0.002}, fatal=False)
    # Refused like a loud step (put back, stop one lower), not as ringing: no notch, no margin back-off.
    assert not bad.unstable and "racking" in engine._too_loud(bad)
    plain, _ = engine._score("one_drive", samples, meta, fatal=False)
    assert plain.racking_peak is None and "racking_peak" not in plain.metrics()

    cfg.racking_gate_ratio = 0.0  # REVERT switch
    assert engine._racking_limit() is None


def test_a_stopped_run_puts_each_drive_back_on_its_own_starting_gains(svc):
    svc.arm("X")
    wr16(svc._bus, 0, *SPEED_GAIN, 400)
    wr16(svc._bus, 1, *SPEED_GAIN, 250)
    hit = threading.Event()
    svc.subscribe(lambda e: hit.set() if e.get("type") == "tune.progress" and e.get("phase") == "speed" else None)
    run_id = svc.start_tune(TuneRequest(axes=["X"], profile="conservative"))
    assert hit.wait(120.0)
    svc.stop()
    assert svc.wait_tune(120.0)
    run = svc.get_run(run_id)
    assert run["status"] in ("cancelled", "failed")
    assert any("own starting gains" in n for n in run["summary"]["X"]["notes"]), run["summary"]["X"]["notes"]
    assert rd16(svc._bus, 0, *SPEED_GAIN) == 400
    assert rd16(svc._bus, 1, *SPEED_GAIN) == 250
    assert not enabled(svc)[0] and not enabled(svc)[1]


def test_a_write_that_fails_on_one_drive_switches_the_pair_off(svc, monkeypatch):
    svc.arm("X")
    prof = svc._rt["X"].profile
    real = prof.write_params
    monkeypatch.setattr(prof, "needs_disable", lambda values: False)  # a live write

    def one_side(bus, slave, values, cpu):
        if slave == 1:
            raise RuntimeError("SDO abort on drive 1")
        return real(bus, slave, values, cpu)

    monkeypatch.setattr(prof, "write_params", one_side)
    key = prof.tuning.as_dict()["speed_gain_hz"]
    with pytest.raises(ServiceError, match="drive 1"):
        svc.write_params("X", {key: 90.0})
    assert not enabled(svc)[0] and not enabled(svc)[1]
    x = axis(svc)
    assert not x["armed"] and "one drive" in x["error"]


def test_a_failed_equalise_puts_both_drives_back_and_names_the_backup(svc, monkeypatch):
    svc.arm("X")
    wr16(svc._bus, 0, *SPEED_GAIN, 400)
    wr16(svc._bus, 1, *SPEED_GAIN, 250)

    def broken(self, values):
        wr16(self.bus, 0, *SPEED_GAIN, 250)  # half done
        raise TuneIOError("drive 1 did not answer")

    monkeypatch.setattr(GangTuneIO, "equalise", broken)
    run = _tune(svc, options={"max_steps_per_phase": 2})
    assert run["status"] == "failed"
    assert "pre_equalise" in run["error"] and "back on their own gains" in run["error"]
    assert rd16(svc._bus, 0, *SPEED_GAIN) == 400
    assert rd16(svc._bus, 1, *SPEED_GAIN) == 250


def test_a_run_that_keeps_nothing_after_equalising_restores_each_drive(svc, monkeypatch):
    from djr_a6_autotune.engine.tuner import OneClickResult, OneClickTuner

    svc.arm("X")
    wr16(svc._bus, 0, *SPEED_GAIN, 400)
    wr16(svc._bus, 1, *SPEED_GAIN, 250)
    monkeypatch.setattr(OneClickTuner, "run", lambda self: OneClickResult("X", "no_change", "nothing better", None))
    run = _tune(svc)
    notes = run["summary"]["X"]["notes"]
    assert any("own starting gains" in n for n in notes), notes
    assert rd16(svc._bus, 0, *SPEED_GAIN) == 400
    assert rd16(svc._bus, 1, *SPEED_GAIN) == 250


# ---- rest noise on both sides; a half-done write leaves the pair off --------


def _two_side_capture(n=1500, lead_ferr=40.0, foll_ferr=10.0, lead_hiss=0.0, foll_hiss=30.0):
    from djr_a6_autotune.contracts import Capture

    rng = np.random.default_rng(3)
    t = np.arange(n) / 1000.0
    cmd = np.zeros(n)
    cmd[:300] = np.linspace(0.0, 2000.0, 300)
    cmd[300:] = 2000.0  # a move, then a long standstill
    z = np.zeros(n)
    return Capture(
        t=t,
        cmd={0: cmd, 1: cmd.copy()},
        pos={0: cmd.copy(), 1: cmd.copy()},
        vel={0: z, 1: z},
        torque={0: lead_hiss * rng.standard_normal(n), 1: foll_hiss * rng.standard_normal(n)},
        ferr={0: lead_ferr * np.sin(t * 40.0), 1: foll_ferr * np.sin(t * 40.0)},
        di={0: z, 1: z},
    )


def test_rest_noise_is_judged_on_the_louder_side_not_the_scored_side(svc):
    from djr_a6_autotune.engine.tracking import rest_torque_noise

    svc.arm("X")
    io = svc._io(svc._axis("X"), svc._rt["X"])
    cap = _two_side_capture()  # leader has the larger FERR, follower hisses
    samples, meta = io.extract(cap, abort_ferr=1.0)
    assert meta["worse_side"] == 0  # the score still comes from the leader
    foll = rest_torque_noise(meta["pos_cmd"], io.profile.torque_pct(cap.torque[1]), meta["fs_hz"])
    assert foll is not None and foll > 2.0
    assert meta["rest_noise_pct"] == pytest.approx(foll)
    assert meta["rest_noise_side"] == 1


def test_rest_capture_picks_the_side_by_the_tuners_rest_measure(svc):
    svc.arm("X")
    io = svc._io(svc._axis("X"), svc._rt["X"])
    rng = np.random.default_rng(5)
    n = 1000
    # Leader: a large slow drift (big std, no hiss). Follower: hiss.
    cap = _two_side_capture(n=n, lead_hiss=0.0, foll_hiss=20.0)
    cap.cmd = {0: np.zeros(n), 1: np.zeros(n)}
    cap.torque[0] = np.linspace(-400.0, 400.0, n)
    cap.torque[1] = 20.0 * rng.standard_normal(n)
    out = io.rest_from_capture(cap)
    expect = io.fsign * io.sign * np.asarray(io.profile.torque_pct(cap.torque[1]))
    assert np.allclose(out["torque_pct"], expect)


def test_a_write_that_fails_on_one_side_while_enabled_switches_the_pair_off(svc, monkeypatch):
    svc.arm("X")
    io = svc._io(svc._axis("X"), svc._rt["X"])
    monkeypatch.setattr(io, "_opt", lambda k, d=None: True if k == "live_writes" else d)
    real = io.profile.write_params

    def flaky(bus, slave, by_key, cpu):
        if slave == io.fslave:
            raise RuntimeError("SDO timeout")
        return real(bus, slave, by_key, cpu)

    monkeypatch.setattr(io.profile, "write_params", flaky)
    key = next(iter(io._roles.values()))
    with pytest.raises(Exception, match="SDO timeout"):
        io.write_profile_params({key: io.read_follower_params()[0][key]})
    assert not any(enabled(svc).values())


# --- second review (2026-12-12) --------------------------------------------


def test_a_no_change_run_never_leaves_the_pair_powered_on_different_gains(svc, monkeypatch):
    from djr_a6_autotune.engine.tuner import OneClickResult, OneClickTuner

    svc.arm("X")
    wr16(svc._bus, 0, *SPEED_GAIN, 400)
    wr16(svc._bus, 1, *SPEED_GAIN, 250)
    monkeypatch.setattr(OneClickTuner, "run", lambda self: OneClickResult("X", "no_change", "nothing", None))
    _tune(svc)
    differ = rd16(svc._bus, 0, *SPEED_GAIN) != rd16(svc._bus, 1, *SPEED_GAIN)
    assert not (differ and any(enabled(svc).values()))


def test_restoring_a_mixed_backup_while_armed_switches_the_pair_off(svc):
    wr16(svc._bus, 1, *SPEED_GAIN, 300)
    b = svc._save_backup("X", "diff")
    wr16(svc._bus, 1, *SPEED_GAIN, rd16(svc._bus, 0, *SPEED_GAIN))
    svc.arm("X")
    svc.restore_backup("X", b)
    assert rd16(svc._bus, 0, *SPEED_GAIN) != rd16(svc._bus, 1, *SPEED_GAIN)
    assert not any(enabled(svc).values())
    assert not svc.status()["axes"][0]["armed"]


def test_set_as_square_needs_both_drives_off(svc):
    svc.arm("X")
    with pytest.raises(ServiceError, match="switch both drives off"):
        svc.rebase_gang("X")
    svc.disarm("X")
    out = svc.rebase_gang("X")
    assert "racking_before" in out


def test_arm_resets_the_second_drive_too(svc):
    """issue #12: arm resets every drive of a ganged axis that is in alarm."""
    svc._bus.sim_set_param(1, "fault", 0x8700)
    time.sleep(0.05)
    assert not svc.status()["bus"]["stop_latched"]  # every drive off: an alarm, not a stop
    svc.arm("X")
    assert axis(svc)["armed"] and enabled(svc)[1]
