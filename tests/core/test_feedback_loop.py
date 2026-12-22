"""Feedback loop on the C simulator: tune, mark a step, re-tune under the limits."""

from __future__ import annotations

import threading

import pytest

from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.service import AutotuneService


@pytest.fixture
def svc(tmp_path):
    s = AutotuneService(
        bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
        home=str(tmp_path / "home"),
        engine_overrides={"settle_hold_s": 0.05},
        disable_settle_s=0.0,
    )
    s.connect(MachineSetup(name="rig", interface="sim://a6x1", axes=[AxisSetup("X", 0)], source="manual"))
    yield s
    s.close()


def test_retune_below_the_marked_step_on_the_simulated_drive(svc):
    svc.arm("X")
    first = svc.start_tune(TuneRequest(axes=["X"], profile="balanced"))
    assert svc.wait_tune(300.0)
    run = svc.get_run(first)
    assert run["status"] == "improved", run.get("error")
    assert all(isinstance(m["step"], int) for m in run["measurements"])
    assert any("rest_noise_pct" in m["metrics"] for m in run["measurements"])

    ladder, prev = [], None
    for m in run["measurements"]:
        g = m["gains"]["speed_gain_hz"]
        if prev is not None and g > prev * 1.000001 and m["label"].startswith("speed_"):
            ladder.append((m["step"], prev))
        prev = g
    assert len(ladder) >= 3
    step, ceiling = ladder[len(ladder) // 2]
    reached = run["summary"]["X"]["after"]["speed_gain_hz"]
    assert reached > ceiling

    svc.add_feedback(first, {"axis": "X", "step": step, "kind": "ringing"})
    limits = svc.feedback_limits(first, "X")
    assert limits["options"]["speed_gain_max_hz"] == pytest.approx(ceiling, abs=0.01)
    assert limits["warnings"], "the first run was kept: the drive is above the new ceiling"

    svc.restore_backup("X", run["summary"]["X"]["backup_before"])
    assert svc.feedback_limits(first, "X")["warnings"] == []
    second = svc.start_tune(
        TuneRequest(axes=["X"], profile="balanced", options=limits["options"], parent_run=first)
    )
    assert svc.wait_tune(300.0)
    child = svc.get_run(second)
    assert child["status"] in ("improved", "margin_limited"), child.get("error")
    assert child["parent_run"] == first
    assert child["summary"]["X"]["after"]["speed_gain_hz"] <= ceiling * 1.0005
    assert max(m["gains"]["speed_gain_hz"] for m in child["measurements"]) <= ceiling * 1.0005
    noise_limit = limits["noise_limit_pct"]
    if noise_limit is not None:
        final = child["measurements"][-1]["metrics"].get("rest_noise_pct")
        assert final is None or final <= noise_limit * 1.05


def test_a_mark_during_the_run_steps_back_and_holds(svc):
    """The mark lands while a later move plays: the engine goes back to a step it
    has measured, keeps the speed gain at the ceiling and finishes the run."""
    svc.arm("X")
    seen, marked, raised = [], {}, []

    def on_event(ev):
        if ev.get("type") != "tune.measurement":
            return
        g = ev["gains"]["speed_gain_hz"]
        if seen and ev["label"].startswith("speed_") and g > seen[-1]["gains"]["speed_gain_hz"]:
            raised.append((ev["step"], seen[-1]["gains"]["speed_gain_hz"]))
        seen.append(ev)
        if len(raised) == 3 and not marked:  # two steps after the one that rang
            marked["step"], marked["ceiling"] = raised[1]
            marked["at"] = ev["step"]
            threading.Thread(target=lambda: svc.add_feedback(
                ev["run_id"], {"axis": "X", "step": marked["step"], "kind": "ringing"})).start()

    svc.subscribe(on_event)
    logs = []
    svc.subscribe(lambda ev: logs.append(ev["message"]) if ev.get("type") == "log" else None)
    rid = svc.start_tune(TuneRequest(axes=["X"], profile="balanced"))
    assert svc.wait_tune(300.0)
    run = svc.get_run(rid)
    assert marked and run["status"] in ("improved", "margin_limited"), run.get("error")
    ceiling = marked["ceiling"]
    assert run["summary"]["X"]["after"]["speed_gain_hz"] <= ceiling * 1.0005
    assert svc.read_params("X")["params"]["speed_gain_hz"] <= ceiling * 1.0005
    kinds = [e["kind"] for e in run["journals"]["X"]["events"]]
    assert "hold" in kinds and "step-back" in kinds
    late = [m for m in run["measurements"] if m["step"] > marked["at"] + 1]
    assert late and max(m["gains"]["speed_gain_hz"] for m in late) <= ceiling * 1.0005
    # the gains it went back to were measured before the mark, all of them together
    back = next(e for e in run["journals"]["X"]["events"] if e["kind"] == "step-back")["data"]["values"]
    assert any(m["gains"] == back for m in run["measurements"] if m["step"] <= marked["at"] + 1)
    assert any("marked: speed gain held at" in line for line in logs)
    assert run["feedback"][0]["step"] == marked["step"]
    assert run["measurements"][-1]["label"].startswith("verify")
