"""ReplayService: recorded mill runs behind the Service interface."""

import time

import pytest

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.server.replay_service import INTERFACE, LIVE_RUNS, ReplayService, load_runs


@pytest.fixture()
def svc():
    s = ReplayService(step_s=0.0, autostart=False)
    yield s
    s.close()


def test_every_recorded_run_loads():
    runs = load_runs()
    assert len(runs) == 15
    assert {r.axis for r in runs} == {"X", "Y", "Z"}
    assert all(name in {r.name for r in runs} for name in LIVE_RUNS.values())


def test_history_is_the_recorded_runs(svc):
    listed = svc.list_runs()
    assert len(listed) == 15
    assert listed[0]["run_id"] == "20261127-234614-Z"  # newest first
    x = svc.get_run("20261127-233356-X")
    assert x["status"] == "improved" and len(x["measurements"]) == 17
    s = x["summary"]["X"]
    assert s["before"]["gains"] == {"speed_gain_hz": 80.0, "pos_gain_rad_s": 130.0, "integral_ms": 5.0, "torque_ff_pct": 120.0}
    assert s["after"]["gains"]["speed_gain_hz"] == 150.0 and s["after"]["gains"]["pos_gain_rad_s"] == 360.0
    assert s["before"]["metrics"]["score"] == pytest.approx(0.01307, abs=1e-5)
    assert s["after"]["metrics"]["score"] == pytest.approx(0.00454, abs=1e-5)
    assert any("Recorded on" in n for n in s["notes"])


def test_measurements_carry_the_recorded_following_error_only(svc):
    m = svc.get_run("20261127-233356-X")["measurements"][0]
    assert m["label"] == "baseline_1" and m["verdict"] == "stable"
    assert len(m["trace"]["ferr"]) > 1000 and m["trace"]["cmd"] == [] and m["trace"]["torque_pct"] == []
    assert max(abs(v) for v in m["trace"]["ferr"]) == pytest.approx(m["metrics"]["ferr_peak"], rel=0.05)
    assert len(m["spectrum"]["freq_hz"]) == len(m["spectrum"]["amp"]) > 100
    labels = [x["label"] for x in svc.get_run("20261127-233216-Y")["measurements"]]
    assert len(set(labels)) == len(labels)  # repeated steps get their own label


def test_fault_run_keeps_its_torque_trace(svc):
    run = svc.get_run("20261127-232720-Y")
    assert run["status"] == "failed"
    fault = run["measurements"][-1]
    assert fault["verdict"] == "fault" and fault["trace"]["torque_pct"]


def test_params_are_what_the_drive_held_before_the_run(svc):
    svc.connect(svc.get_setup())
    got = svc.read_params("X")
    assert got["params"]["C01.01"] == 80.0 and got["params"]["C01.00"] == 130.0
    assert {s["key"] for s in got["schema"]} == set(got["params"])


def test_live_tune_replays_the_recording(svc):
    setup = svc.get_setup()
    assert setup.interface == INTERFACE and [a.name for a in setup.axes] == ["X", "Y", "Z"]
    svc.connect(setup)
    assert svc.status()["replay"] is True
    events = []
    svc.subscribe(events.append)
    svc.arm("X")
    svc.start_tune(TuneRequest(axes=["X"]))
    deadline = time.time() + 20
    while not any(e["type"] == "tune.finished" for e in events) and time.time() < deadline:
        time.sleep(0.02)
    done = next(e for e in events if e["type"] == "tune.finished")
    assert done["status"] == "improved"
    assert sum(1 for e in events if e["type"] == "tune.measurement") == 17
    assert svc.read_params("X")["params"]["C01.01"] == 150.0
    assert done["summary"]["X"]["backup_before"]


def test_replay_refuses_what_was_not_recorded(svc):
    svc.connect(svc.get_setup())
    svc.arm("X"); svc.arm("Y")
    with pytest.raises(RuntimeError, match="one axis at a time"):
        svc.start_tune(TuneRequest(axes=["X", "Y"], mode="simultaneous"))
    with pytest.raises(RuntimeError, match="No comparison in the recording"):
        svc.compare("X", ["current", "x"])
