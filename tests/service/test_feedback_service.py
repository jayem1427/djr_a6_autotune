"""Marks on a run and the re-tune under their limits, through the service."""

import json
import os

import pytest

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.service import BadRequest, NotFound, ServiceError


def _tuned(h, axis="X", **req):
    h.svc.arm(axis)
    run_id = h.svc.start_tune(TuneRequest(axes=[axis], **req))
    assert h.svc.wait_tune(60.0)
    if h.svc.pending_apply():  # Apply changes? (issue #18): keep the new gains
        h.svc.apply_run(run_id, [axis])
    return run_id


def _speed_steps(run):
    """Ladder steps that raised the speed gain: (step, gain before, gain at the step)."""
    out, prev = [], None
    for m in run["measurements"]:
        g = m["gains"].get("speed_gain_hz")
        if prev is not None and g is not None and g > prev * 1.000001 and m["label"].startswith("speed_"):
            out.append((m["step"], prev, g))
        prev = g if g is not None else prev
    return out


def test_steps_are_numbered_like_the_capture_files(harness):
    h = harness().connect()
    run_id = _tuned(h)
    run = h.svc.get_run(run_id)
    live = [e["step"] for e in h.of("tune.measurement")]
    assert live == [m["step"] for m in run["measurements"]]
    assert live == sorted(set(live)) and all(isinstance(s, int) for s in live)
    files = os.listdir(os.path.join(run["files"]["dir"], "X"))
    for m in run["measurements"]:
        assert any(f.startswith(f"{m['step']:02d}_") and f.endswith(".csv") for f in files)
    assert run["feedback"] == [] and run["parent_run"] == ""


def test_old_runs_without_stored_numbers_get_them_from_the_files(harness):
    h = harness().connect()
    run_id = _tuned(h)
    want = [m["step"] for m in h.svc.get_run(run_id)["measurements"]]
    path = os.path.join(h.svc.paths.runs_dir, run_id, "events.json")
    events = json.load(open(path))
    for e in events:
        e.pop("step", None)
    json.dump(events, open(path, "w"))
    assert [m["step"] for m in h.svc.get_run(run_id)["measurements"]] == want


def test_mark_list_remove_and_refusals(harness):
    h = harness().connect()
    run_id = _tuned(h)
    run = h.svc.get_run(run_id)
    step = run["measurements"][-1]["step"]
    before = json.dumps(run["measurements"], sort_keys=True)

    marks = h.svc.add_feedback(run_id, {"axis": "X", "step": step, "note": "rang"})
    assert len(marks) == 1 and marks[0]["label"] == run["measurements"][-1]["label"]
    assert h.svc.list_feedback(run_id) == marks
    assert os.path.isfile(os.path.join(run["files"]["dir"], "feedback.json"))
    marks = h.svc.add_feedback(run_id, {"axis": "X", "step": step, "kind": "fine"})
    assert len(marks) == 1 and marks[0]["kind"] == "fine"  # one mark per step
    # a mark sits next to the record, it never changes it
    assert json.dumps(h.svc.get_run(run_id)["measurements"], sort_keys=True) == before

    for bad in ({"axis": "Q", "step": step}, {"axis": "X", "step": 999}, {"axis": "X", "step": step, "kind": "x"},
                {"axis": "X", "step": step, "note": "n" * 400}):
        with pytest.raises(BadRequest):
            h.svc.add_feedback(run_id, bad)
    with pytest.raises(BadRequest):
        h.svc.add_feedback(run_id, {"axis": "X", "step": step}, source="web")
    with pytest.raises(NotFound):
        h.svc.add_feedback("19990101_000000_X", {"axis": "X", "step": 1})
    with pytest.raises(BadRequest):
        h.svc.add_feedback("../x", {"axis": "X", "step": 1})
    with pytest.raises(NotFound):
        h.svc.remove_feedback(run_id, "X", 999)
    with pytest.raises(NotFound):
        h.svc.feedback_limits(run_id, "Q")
    assert h.svc.remove_feedback(run_id, "X", step) == []
    assert h.svc.feedback_limits(run_id)["usable"] is False


def test_retune_below_a_marked_step_stays_under_the_ceiling(harness):
    """The whole loop on the simulator: tune, mark a step, take the limits, tune again."""
    h = harness().connect()
    key = next(k for k in h.svc.read_params("X")["params"] if "speed" in k.lower() and "gain" in k.lower())
    first = _tuned(h)
    run = h.svc.get_run(first)
    ladder = _speed_steps(run)
    assert len(ladder) >= 2, "the simulated run should climb the speed ladder"
    step, ceiling, _ = ladder[1]
    reached = h.svc.read_params("X")["params"][key]
    assert reached > ceiling

    h.svc.add_feedback(first, {"axis": "X", "step": step})
    limits = h.svc.feedback_limits(first, "X")
    assert limits["usable"] and limits["step"] == step
    assert limits["options"]["speed_gain_max_hz"] == pytest.approx(ceiling, abs=0.01)
    assert f"step {step}" in limits["reasons"][0]["text"]
    # the first run was kept, so the drive is above the ceiling: say so before anything runs
    assert any("restore the previous gains" in w for w in limits["warnings"])

    # undo the first run, as the warning says, then re-tune under the limits
    backup = run["summary"]["X"]["backup_before"] if "backup_before" in run["summary"]["X"] else None
    backup = backup or next(b["id"] for b in reversed(h.svc.list_backups("X")) if "one_click" in b["id"] and "pre" in b["id"])
    h.svc.restore_backup("X", backup)
    assert h.svc.feedback_limits(first, "X")["warnings"] == []

    with pytest.raises(NotFound):
        h.svc.start_tune(TuneRequest(axes=["X"], options=limits["options"], parent_run="20000101_000000_X"))
    with pytest.raises(BadRequest):
        h.svc.start_tune(TuneRequest(axes=["X"], options=limits["options"], parent_run="../x"))
    second = h.svc.start_tune(TuneRequest(axes=["X"], options=limits["options"], parent_run=first))
    assert h.svc.wait_tune(60.0)

    after = h.svc.read_params("X")["params"][key]
    assert after <= ceiling * 1.0005 < reached
    child = h.svc.get_run(second)
    assert child["parent_run"] == first and child["request"]["parent_run"] == first
    assert child["feedback_limits"]["X"]["options"] == limits["options"]
    assert child["feedback_limits"]["X"]["reasons"][0]["text"] == limits["reasons"][0]["text"]
    assert all(m["gains"]["speed_gain_hz"] <= ceiling * 1.0005 for m in child["measurements"])
    listed = {r["run_id"]: r for r in h.svc.list_runs()}
    assert listed[second]["parent_run"] == first and listed[first]["parent_run"] == ""


def test_ceiling_options_match_the_screens():
    from djr_a6_autotune.engine.config import CEILING_OPTIONS
    from djr_a6_autotune.feedback import LADDERS

    assert {k: v[0] for k, v in CEILING_OPTIONS.items()} == {k: v[0] for k, v in LADDERS.items()}


def test_live_marks_come_from_the_app_only_and_never_after_cancel(harness):
    h = harness().connect()
    h.svc.arm("X")
    out = {}

    def on_event(ev):
        if ev.get("type") == "tune.measurement" and ev["label"].startswith("speed_") and not out:
            mark = {"axis": "X", "step": ev["step"]}
            for call in (lambda: h.svc.add_feedback(ev["run_id"], mark, "mcp"),
                         lambda: h.svc.remove_feedback(ev["run_id"], "X", ev["step"], "mcp")):
                with pytest.raises(ServiceError, match="only in the app"):
                    call()
            out["n"] = len(h.svc.add_feedback(ev["run_id"], mark))
            h.svc.cancel_tune()

    h.svc.subscribe(on_event)
    before = h.svc.read_params("X")["params"]
    run_id = h.svc.start_tune(TuneRequest(axes=["X"]))
    assert h.svc.wait_tune(60.0)
    assert out["n"] == 1 and h.svc.get_run(run_id)["status"] == "cancelled"
    assert h.svc.read_params("X")["params"] == before
    # a mark on the finished run is a record again, from anywhere
    first = h.svc.get_run(run_id)["measurements"][0]["step"]
    assert h.svc.add_feedback(run_id, {"axis": "X", "step": first, "kind": "fine"}, "mcp")


def test_preview_gains_lists_changes_and_writes_nothing(harness):
    h = harness().connect()
    run_id = _tuned(h)
    now = h.svc.read_params("X")["params"]
    backup = h.svc.get_run(run_id)["summary"]["X"]["backup_before"]
    rows = h.svc.preview_gains("X", backup)
    assert rows and all(now[r["key"]] == r["old"] != r["new"] for r in rows)
    first = h.svc.get_run(run_id)["measurements"][0]["step"]
    assert any(r["key"] == "speed_gain_hz" for r in h.svc.preview_gains("X", run_id=run_id, step=first))
    assert h.svc.read_params("X")["params"] == now
    with pytest.raises(ValueError):
        h.svc.preview_gains("X", run_id=run_id, step=999)


def test_a_proposal_through_the_real_service(harness):
    from djr_a6_autotune.server.app import check_retune_tightens
    from djr_a6_autotune.server.proposals import ProposalDesk

    h = harness().connect()
    first = _tuned(h)
    run = h.svc.get_run(first)
    step, ceiling, _ = _speed_steps(run)[-1]
    h.svc.add_feedback(first, {"axis": "X", "step": step}, "mcp")
    desk = ProposalDesk(h.svc, lambda ev: None, check_retune_tightens)
    back = desk.create({"kind": "restore", "axis": "X", "backup_id": run["summary"]["X"]["backup_before"]})
    before = h.svc.read_params("X")["params"]
    assert desk.pending()["changes"] and h.svc.read_params("X")["params"] == before
    assert desk.accept(back["id"])["status"] == "accepted"
    assert h.svc.preview_gains("X", back["backup_id"]) == []

    h.svc.disarm("X")
    p = desk.create({"kind": "retune", "axis": "X", "run_id": first})
    with pytest.raises(ServiceError, match="not armed"):
        desk.accept(p["id"])
    h.svc.arm("X")  # Start on the page arms the axis first: that must not void the proposal
    child = desk.accept(p["id"])["new_run_id"]
    assert h.svc.wait_tune(60.0)
    run = h.svc.get_run(child)
    assert run["proposed_by"] == "mcp" and run["parent_run"] == first
    assert max(m["gains"]["speed_gain_hz"] for m in run["measurements"]) <= ceiling * 1.0005
    assert any("via MCP" in e["message"] for e in run["journals"]["X"]["events"])
    desk.close()
