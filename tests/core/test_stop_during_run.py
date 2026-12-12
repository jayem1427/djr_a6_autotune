"""Stop pressed at different moments of a tuning run, on the C simulator.

Whatever the moment (a move, a rest capture, or the instant a drive is off
for a gain write), the drive must end on the gains it had before the run,
with the following-error window back, and the drives off.
"""

from __future__ import annotations

import threading
import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.service import AutotuneService


@pytest.fixture
def svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    s = AutotuneService(
        bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
        home=str(tmp_path / "home"),
        engine_overrides={"settle_hold_s": 0.02},
        disable_settle_s=0.0,
    )
    s.connect(MachineSetup(name="rig", interface="sim://a6x2", axes=[AxisSetup("X", 0), AxisSetup("Y", 1)]))
    yield s
    s.close()


def _finish(svc, run_id):
    assert svc.wait_tune(60.0)
    return svc.get_run(run_id)


def _check_back_on_baseline(svc, before):
    after = svc.read_params("X")["params"]
    diff = {k: (before[k], after.get(k)) for k in before if after.get(k) != before[k]}
    assert not diff, f"left changed after the stop: {diff}"
    st = next(a for a in svc.status()["axes"] if a["name"] == "X")
    assert not st["enabled"] and not st["armed"]


@pytest.mark.parametrize("phase", ["sweep", "baseline", "speed_ff", "speed", "position", "integral", "verify"])
def test_stop_in_each_phase_leaves_the_old_gains(svc, phase):
    before = svc.read_params("X")["params"]
    svc.arm("X")
    hit = threading.Event()
    svc.subscribe(lambda e: hit.set() if e.get("type") == "tune.progress" and e.get("phase") == phase else None)
    run_id = svc.start_tune(TuneRequest(axes=["X"], profile="conservative"))
    assert hit.wait(60.0), f"never reached {phase}"
    svc.stop()
    run = _finish(svc, run_id)
    st = next(a for a in svc.status()["axes"] if a["name"] == "X")
    assert not st["enabled"] and not st["armed"]
    if phase == "verify" and run["status"] == "improved":
        return  # the stop landed after the last move: the finished result is kept
    assert run["status"] in ("cancelled", "failed"), run["status"]
    _check_back_on_baseline(svc, before)


@pytest.mark.parametrize("index,nth", [(0x2001, 1), (0x2001, 3), (0x2001, 6), (0x6065, 1)])
def test_stop_while_the_drive_is_off_for_a_write(svc, index, nth):
    """The Y case from the mill: the stop lands between the SDO write and the re-enable.
    0x6065 is the following-error window the run widens before its first move."""
    svc.write_params("X", {"following_error": 0.5})  # the mill's window: the run has to widen it
    before = svc.read_params("X")["params"]
    svc.arm("X")
    bus = svc._bus
    real_write, seen, stopper = bus.sdo_write, [], []

    def sdo_write(slave, idx, sub, data):
        real_write(slave, idx, sub, data)
        if slave == 0 and idx == index and svc.status()["tune"]["running"]:
            seen.append((idx, sub))
            if len(seen) == nth and not stopper:
                t = threading.Thread(target=svc.stop)
                stopper.append(t)
                t.start()
                t.join(10.0)

    bus.sdo_write = sdo_write
    run_id = svc.start_tune(TuneRequest(axes=["X"], profile="conservative"))
    run = _finish(svc, run_id)
    bus.sdo_write = real_write
    assert stopper, "the run never wrote a gain"
    assert run["status"] in ("cancelled", "failed"), run["status"]
    _check_back_on_baseline(svc, before)
    journal = next(iter(run["journals"].values()))
    kinds = [e["kind"] for e in journal["events"]]
    assert "CRITICAL" not in kinds, [e["message"] for e in journal["events"] if e["kind"] == "CRITICAL"]
