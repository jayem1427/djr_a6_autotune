"""Limits learned from marks on earlier runs, offered on the next one (issue #11)."""

import json
import os

from djr_a6_autotune.contracts import TuneRequest


def _tuned(h, axis="X"):
    h.svc.arm(axis)
    run_id = h.svc.start_tune(TuneRequest(axes=[axis]))
    assert h.svc.wait_tune(60.0)
    if h.svc.pending_apply():
        h.svc.apply_run(run_id, [axis])
    return run_id


def _speed_step(h, run_id):
    run = h.svc.get_run(run_id)
    prev = None
    for m in run["measurements"]:
        g = m["gains"].get("speed_gain_hz")
        if prev is not None and g is not None and g > prev * 1.000001 and m["label"].startswith("speed_"):
            return m["step"]
        prev = g if g is not None else prev
    raise AssertionError("no speed step")


def test_nothing_offered_without_marks(harness):
    h = harness().connect()
    _tuned(h)
    assert h.svc.learned_limits() == []


def test_the_newest_marked_run_is_offered_and_reset_hides_it(harness):
    h = harness().connect()
    run_id = _tuned(h)
    h.svc.add_feedback(run_id, {"axis": "X", "step": _speed_step(h, run_id), "note": "rang"})
    offers = h.svc.learned_limits()
    assert [o["axis"] for o in offers] == ["X"] and offers[0]["run_id"] == run_id
    assert offers[0]["limits"]["usable"] and offers[0]["limits"]["options"]
    # offered only: a new run without the limits runs as before
    assert h.svc.reset_learned_limits("X")["reset"]
    assert h.svc.learned_limits() == []
    # a newer marked run is offered again
    newer = _tuned(h)
    h.svc.add_feedback(newer, {"axis": "X", "step": _speed_step(h, newer), "note": "rang"})
    assert [o["run_id"] for o in h.svc.learned_limits()] == [newer]


def test_a_run_from_another_kind_of_machine_is_not_offered(harness):
    h = harness().connect()
    run_id = _tuned(h)
    h.svc.add_feedback(run_id, {"axis": "X", "step": _speed_step(h, run_id), "note": "rang"})
    path = os.path.join(h.svc.paths.runs_dir, run_id, "run.json")
    rec = json.load(open(path, encoding="utf-8"))
    rec["interface"] = "eno1"
    json.dump(rec, open(path, "w", encoding="utf-8"))
    assert h.svc.learned_limits() == []
