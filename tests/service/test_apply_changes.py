"""Apply changes? at the end of a run (issue #18), through the service."""

import json
import os

import pytest

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.service import BadRequest, NotFound, ServiceError

def _run(h, axes=("X", "Y"), **req):
    for a in axes:
        if not h.svc.status()["axes"] or not next(x for x in h.svc.status()["axes"] if x["name"] == a)["armed"]:
            h.svc.arm(a)
    run_id = h.svc.start_tune(TuneRequest(axes=list(axes), **req))
    assert h.svc.wait_tune(120.0)
    return run_id


def _record(h, run_id):
    with open(os.path.join(h.svc.paths.runs_dir, run_id, "run.json"), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture
def tuned(harness):
    h = harness().connect()
    before = {a: h.svc.read_params(a)["params"] for a in ("X", "Y")}
    run_id = _run(h)
    pend = h.svc.pending_apply()
    assert pend and pend["run_id"] == run_id, "the simulated run should improve both axes"
    after = {a: h.svc.read_params(a)["params"] for a in pend["axes"]}
    return h, run_id, pend, before, after


def test_the_question_is_open_with_the_new_gains_on_the_drives(tuned):
    h, run_id, pend, before, after = tuned
    assert h.svc.status()["apply"]["run_id"] == run_id
    assert any(after[a] != before[a] for a in pend["axes"])
    assert _record(h, run_id)["apply"]["state"] == "pending"
    # nothing new starts until it is answered
    with pytest.raises(ServiceError, match="Apply changes"):
        h.svc.start_tune(TuneRequest(axes=["X"]))


def test_apply_one_put_back_the_other(tuned):
    h, run_id, pend, before, after = tuned
    assert set(pend["axes"]) == {"X", "Y"}
    out = h.svc.apply_run(run_id, ["X"])
    assert out["axes"] == {"X": "applied", "Y": "not applied"}
    assert h.svc.pending_apply() is None and h.svc.status()["apply"] is None
    assert h.svc.read_params("X")["params"] == after["X"]
    assert h.svc.read_params("Y")["params"] == before["Y"]
    rec = _record(h, run_id)["apply"]
    assert rec["state"] == "applied" and rec["axes"] == {"X": "applied", "Y": "not applied"}
    assert h.svc.get_run(run_id)["apply"]["axes"]["Y"] == "not applied"
    with pytest.raises(NotFound):
        h.svc.apply_run(run_id, ["X"])


def test_apply_none_and_bad_answers(tuned):
    h, run_id, pend, before, _after = tuned
    with pytest.raises(BadRequest):
        h.svc.apply_run(run_id, ["Q"])
    with pytest.raises(NotFound):
        h.svc.apply_run("20000101_000000_X", [])
    h.svc.apply_run(run_id, [])
    for a in pend["axes"]:
        assert h.svc.read_params(a)["params"] == before[a]


def test_closing_the_bus_unanswered_puts_the_previous_gains_back(tuned):
    h, run_id, pend, before, _after = tuned
    h.svc.disconnect()
    assert h.svc.pending_apply() is None
    rec = _record(h, run_id)["apply"]
    assert rec["state"] == "disconnect" and set(rec["axes"].values()) == {"not applied"}
    h.connect()
    for a in pend["axes"]:
        assert h.svc.read_params(a)["params"] == before[a]


def test_a_failed_write_back_stays_open(tuned, monkeypatch):
    h, run_id, pend, _before, after = tuned
    real = h.svc.restore_backup

    def lost(axis, backup_id, *a, **kw):
        if axis == "Y":
            raise ServiceError("bus lost")
        return real(axis, backup_id, *a, **kw)

    monkeypatch.setattr(h.svc, "restore_backup", lost)
    out = h.svc.apply_run(run_id, [])
    assert out["axes"]["Y"].startswith("write-back failed") and out["axes"]["X"] == "not applied"
    assert h.svc.pending_apply()["axes"] == ["Y"]
    assert h.svc.read_params("Y")["params"] == after["Y"]
    # the bus closes before the second try: the record says the new gains are still on
    h.svc.disconnect()
    assert h.svc.pending_apply() is None
    assert _record(h, run_id)["apply"]["axes"]["Y"].startswith("write-back failed")


def test_a_restore_by_hand_answers_that_axis(tuned):
    h, run_id, pend, before, _after = tuned
    backup = h.svc.get_run(run_id)["summary"]["X"]["backup_before"]
    h.svc.restore_backup("X", backup)
    assert h.svc.pending_apply()["axes"] == ["Y"]
    assert _record(h, run_id)["apply"]["axes"]["X"].startswith("not applied")


def test_a_dry_run_asks_nothing(harness):
    h = harness().connect()
    _run(h, ("X",), dry_run=True)
    assert h.svc.pending_apply() is None
