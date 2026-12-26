"""Two axes together (TuneRequest.mode = "interpolation") on the C simulator.

Measure only: the run plays diagonals and circles on X and Y at once and
must never write a drive parameter.
"""

from __future__ import annotations

import json
import os
import threading

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.service import AutotuneService, BadRequest, ServiceError

FAST = {"stroke": 4.0, "feed_factors": [1.0, 2.0], "scored_turns": 1}


def _svc(tmp_path, monkeypatch, axes=None):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    s = AutotuneService(
        bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
        home=str(tmp_path / "home"),
        disable_settle_s=0.0,
    )
    axes = axes or [AxisSetup("X", 0), AxisSetup("Y", 1), AxisSetup("Z", 2), AxisSetup("A", 3, unit="deg",
                                                                                   counts_per_unit=364.0889)]
    s.connect(MachineSetup(name="rig", interface="sim://a6x4", axes=axes))
    return s


@pytest.fixture
def svc(tmp_path, monkeypatch):
    s = _svc(tmp_path, monkeypatch)
    yield s
    s.close()


def _keys(svc, axis):
    return svc._rt[axis].profile.tuning.as_dict()


def _run(svc, axes=("X", "Y"), options=None):
    run_id = svc.start_tune(TuneRequest(axes=list(axes), mode="interpolation", options=dict(options or FAST)))
    assert svc.wait_tune(120.0)
    return svc.get_run(run_id)


def test_measures_and_writes_nothing(svc):
    before = {a: svc.read_params(a)["params"] for a in ("X", "Y")}
    svc.arm("X")
    svc.arm("Y")
    events = []
    svc.subscribe(events.append)
    run = _run(svc)
    assert run["status"] == "dry_run", run.get("error")
    for a in ("X", "Y"):
        assert svc.read_params(a)["params"] == before[a]
    folder = run["files"]["dir"]
    with open(os.path.join(folder, "contour.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["report"]["contour_peak"] >= 0
    csvs = [n for n in os.listdir(folder) if n.endswith(".csv")]
    assert len(csvs) == len(data["plan"]["moves"])
    report = run["summary"]["X+Y"]["contour"]
    assert report["summary"][-2] == "Nothing was written to a drive."
    assert run["contour"]["results"] and all(r["scored"] for r in run["contour"]["results"])
    assert any(e.get("type") == "tune.contour" for e in events)
    # both axes are back on their armed point and still enabled
    for a in svc.status()["axes"][:2]:
        assert a["armed"] and abs(a["cmd"]) < 1e-3


def test_lag_difference_matches_the_prediction(svc):
    kx, ky = _keys(svc, "X"), _keys(svc, "Y")
    svc.write_params("X", {kx["pos_gain_rad_s"]: 120.0, kx["speed_ff_pct"]: 0.0})
    svc.write_params("Y", {ky["pos_gain_rad_s"]: 40.0, ky["speed_ff_pct"]: 0.0})
    svc.arm("X")
    svc.arm("Y")
    run = _run(svc)
    assert run["status"] == "dry_run", run.get("error")
    report = run["summary"]["X+Y"]["contour"]
    assert report["ahead"] == "X"
    feed = report["feeds"][-1]
    assert feed["diagonal_shift"] == pytest.approx(feed["predicted_shift"], rel=0.3)
    assert feed["diagonal_shift"] > 1e-3  # a real, visible error (micrometres)


def test_refusals(svc):
    svc.arm("X")
    with pytest.raises((BadRequest, ServiceError)):
        svc.start_tune(TuneRequest(axes=["X"], mode="interpolation"))
    with pytest.raises((BadRequest, ServiceError), match="not armed"):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation"))
    svc.arm("Y")
    svc.arm("Z")
    with pytest.raises(BadRequest):
        svc.start_tune(TuneRequest(axes=["X", "Y", "Z"], mode="interpolation"))
    svc.arm("A")
    with pytest.raises(BadRequest, match="rotary"):
        svc.start_tune(TuneRequest(axes=["X", "A"], mode="interpolation"))
    with pytest.raises(BadRequest, match="do not take these options"):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options={"speed_gain_max_hz": 50}))
    svc._bus.stop_all("test")
    with pytest.raises(ServiceError, match="latched"):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation"))


def test_wall_in_the_box_stops_the_creep_pass(svc):
    svc.arm("X")
    svc.arm("Y")
    x0 = svc._bus.snapshot().axes[0].pos_counts
    svc._bus.sim_set_param(0, "wall_pos", x0 + 1.0 * 13107.2)
    events = []
    svc.subscribe(events.append)
    run = _run(svc)
    assert run["status"] == "failed"
    assert "obstruction" in run["error"].lower()
    assert "creep" in run["error"]
    assert not any(e.get("type") == "tune.contour" for e in events)  # nothing scored ran


def test_cancel_leaves_both_axes_holding(svc):
    svc.arm("X")
    svc.arm("Y")
    seen = threading.Event()
    svc.subscribe(lambda e: seen.set() if e.get("type") == "tune.progress" and e.get("step") == 4 else None)
    run_id = svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options=FAST))
    assert seen.wait(60.0)
    svc.cancel_tune()
    assert svc.wait_tune(60.0)
    assert svc.get_run(run_id)["status"] == "cancelled"
    assert svc.wait_idle(10.0)
    for a in svc.status()["axes"][:2]:
        assert a["enabled"] and a["armed"]


def test_plan_moves_nothing(svc):
    svc.arm("X")
    svc.arm("Y")
    before = svc._bus.snapshot()
    plan = svc.contour_plan(["X", "Y"])
    assert set(plan["box"]) == {"X", "Y"}
    assert plan["scored_moves"] == 12 and len(plan["moves"]) == 15
    assert plan["duration_s"] > 0
    after = svc._bus.snapshot()
    assert [a.cmd_counts for a in after.axes[:2]] == [a.cmd_counts for a in before.axes[:2]]


def test_demo_service_runs_the_mode():
    from djr_a6_autotune.server.demo_service import DemoService

    d = DemoService(step_s=0.0, autostart=False)
    setup = d.get_setup()
    setup.interface = "sim://a6x4"
    d.connect(setup)
    for a in ("X", "Y"):
        d.arm(a)
    plan = d.contour_plan(["X", "Y"])
    assert plan["box"]["X"] and plan["scored_moves"] == 12
    run_id = d.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options=FAST))
    d._tune_thread.join(30)
    run = d.get_run(run_id)
    assert run["status"] == "dry_run"
    assert run["summary"]["X+Y"]["contour"]["ahead"] == "X"


def test_demo_service_matches():
    from djr_a6_autotune.server.demo_service import DemoService

    d = DemoService(step_s=0.0, autostart=False)
    setup = d.get_setup()
    setup.interface = "sim://a6x4"
    d.connect(setup)
    for a in ("X", "Y"):
        d.arm(a)
    ff0 = d.read_params("X")["params"]["C01.14"]
    run_id = d.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options=MATCH))
    d._tune_thread.join(60)
    run = d.get_run(run_id)
    assert run["status"] == "improved", run["summary"]
    entry = run["summary"]["X+Y"]
    assert entry["match"]["changes"]["X"]["speed_ff_pct"][1] < ff0
    assert d.read_params("X")["params"]["C01.14"] < ff0
    assert entry["after"]["contour_peak"] < entry["contour"]["contour_peak"]
    assert entry["backups"]["X"]


def test_interpolation_options_are_bounded(svc):
    svc.arm("X")
    svc.arm("Y")
    for bad in (
        {"scored_turns": 0}, {"scored_turns": 1000}, {"scored_turns": 1.5}, {"scored_turns": float("nan")},
        {"feed_factors": []}, {"feed_factors": [1.0] * 7}, {"feed_factors": [0.0]}, {"feed_factors": [50.0]},
        {"feed_factors": [float("nan")]}, {"feed_factors": "12"}, {"stroke": float("inf")}, {"feed": -1.0},
        {"stroke": True},
    ):
        with pytest.raises(BadRequest):
            svc.contour_plan(["X", "Y"], bad)
        with pytest.raises(BadRequest):
            svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options=bad))
        assert not svc._tune.running


def test_feed_cap_uses_the_runs_own_feed_factors(svc, monkeypatch):
    from djr_a6_autotune.engine import interp_run

    seen = []
    real = interp_run.lag_feed_cap
    monkeypatch.setattr(interp_run, "lag_feed_cap", lambda rows, factors=(1.0,): seen.append(list(factors)) or real(rows, factors))
    svc.arm("X")
    svc.arm("Y")
    svc.contour_plan(["X", "Y"], {"stroke": 4.0, "feed_factors": [1.0, 3.0], "scored_turns": 1})
    assert seen[-1] == [1.0, 3.0]


def test_contour_plan_is_refused_while_a_run_is_in_progress(svc):
    svc.arm("X")
    svc.arm("Y")
    svc._tune.running = True
    try:
        with pytest.raises(ServiceError, match="in progress"):
            svc.contour_plan(["X", "Y"], FAST)
    finally:
        svc._tune.running = False
    svc.contour_plan(["X", "Y"], FAST)


# ---------------------------------------------------------------- matching

MATCH = dict(FAST, match=True)


def _gains(svc, axis):
    k = _keys(svc, axis)
    p = svc.read_params(axis)["params"]
    return {r: p[k[r]] for r in ("pos_gain_rad_s", "speed_ff_pct", "speed_ff_filter_hz")}


def test_match_lowers_the_stiffer_axis_and_the_circle_gets_rounder(svc):
    kx, ky = _keys(svc, "X"), _keys(svc, "Y")
    svc.write_params("X", {kx["pos_gain_rad_s"]: 120.0, kx["speed_ff_pct"]: 0.0})
    svc.write_params("Y", {ky["pos_gain_rad_s"]: 40.0, ky["speed_ff_pct"]: 0.0})
    svc.arm("X")
    svc.arm("Y")
    run = _run(svc, options=MATCH)
    assert run["status"] == "improved", run.get("error")
    entry = run["summary"]["X+Y"]
    assert set(entry["match"]["changes"]) == {"X"}
    assert _gains(svc, "Y")["pos_gain_rad_s"] == 40.0
    assert 30.0 <= _gains(svc, "X")["pos_gain_rad_s"] < 120.0
    assert entry["after"]["contour_peak"] < entry["contour"]["contour_peak"]
    m = entry["match"]
    assert abs(m["after"]["tau"][0] - m["after"]["tau"][1]) < abs(m["before"]["tau"][0] - m["before"]["tau"][1]) / 3
    assert "X" in entry["backups"] and "Y" not in entry["backups"]
    assert run["dry_run"] is False
    # the run record carries the before and after for History
    assert run["contour"]["after"] and run["contour"]["match"]["status"] == "matched"
    for a in svc.status()["axes"][:2]:
        assert a["armed"] and a["enabled"]


def test_match_with_feedforward_trims_the_leading_axis(svc):
    kx, ky = _keys(svc, "X"), _keys(svc, "Y")
    svc.write_params("X", {kx["speed_ff_source"]: 1, kx["speed_ff_pct"]: 100.0, kx["speed_ff_filter_hz"]: 1250})
    svc.write_params("Y", {ky["speed_ff_source"]: 1, ky["speed_ff_pct"]: 100.0, ky["speed_ff_filter_hz"]: 318})
    before = {a: _gains(svc, a) for a in ("X", "Y")}
    svc.arm("X")
    svc.arm("Y")
    run = _run(svc, options=MATCH)
    assert run["status"] in ("improved", "no_change"), run.get("error")
    for a in ("X", "Y"):
        for role, v in _gains(svc, a).items():
            assert v <= before[a][role] + 1e-9  # nothing raised
    if run["status"] == "improved":
        m = run["summary"]["X+Y"]["match"]
        assert abs(m["after"]["tau"][0] - m["after"]["tau"][1]) < abs(m["before"]["tau"][0] - m["before"]["tau"][1])


def test_cancel_during_matching_restores_the_starting_gains(svc):
    kx, ky = _keys(svc, "X"), _keys(svc, "Y")
    svc.write_params("X", {kx["pos_gain_rad_s"]: 120.0, kx["speed_ff_pct"]: 0.0})
    svc.write_params("Y", {ky["pos_gain_rad_s"]: 40.0, ky["speed_ff_pct"]: 0.0})
    start = {a: _gains(svc, a) for a in ("X", "Y")}
    svc.arm("X")
    svc.arm("Y")
    seen = threading.Event()

    def watch(ev):
        if ev.get("type") == "log" and " write " in f" {ev.get('message', '')} ":
            seen.set()

    svc.subscribe(watch)
    run_id = svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options=MATCH))
    assert seen.wait(120.0), "no gain was written"
    svc.cancel_tune()
    assert svc.wait_tune(120.0)
    run = svc.get_run(run_id)
    assert run["status"] == "cancelled"
    for a in ("X", "Y"):
        assert _gains(svc, a) == start[a]


def test_match_option_must_be_a_bool(svc):
    svc.arm("X")
    svc.arm("Y")
    with pytest.raises(BadRequest):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="interpolation", options={"match": "yes"}))


def test_a_write_that_fails_after_landing_is_put_back(svc, monkeypatch):
    from djr_a6_autotune.engine import io as io_mod

    kx, ky = _keys(svc, "X"), _keys(svc, "Y")
    svc.write_params("X", {kx["pos_gain_rad_s"]: 120.0, kx["speed_ff_pct"]: 0.0})
    svc.write_params("Y", {ky["pos_gain_rad_s"]: 40.0, ky["speed_ff_pct"]: 0.0})
    start = {a: _gains(svc, a) for a in ("X", "Y")}
    svc.arm("X")
    svc.arm("Y")
    real = io_mod.StandaloneTuneIO.write_params
    calls = {"n": 0}

    def flaky(self, values):
        out = real(self, values)
        calls["n"] += 1
        if calls["n"] == 1:
            raise io_mod.ReenableError("did not settle", {"written": list(values)})
        return out

    monkeypatch.setattr(io_mod.StandaloneTuneIO, "write_params", flaky)
    run = _run(svc, options=MATCH)
    assert run["status"] == "failed"
    for a in ("X", "Y"):
        assert _gains(svc, a) == start[a]
