"""History: load a past run's gains, its result or those from before it (issue #30)."""

import json
import os

import pytest

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.service import BadRequest, NotFound, ServiceError


def _tuned(h):
    before = {a: h.svc.read_params(a)["params"] for a in ("X", "Y")}
    for a in ("X", "Y"):
        h.svc.arm(a)
    run_id = h.svc.start_tune(TuneRequest(axes=["X", "Y"]))
    assert h.svc.wait_tune(120.0)
    h.svc.apply_run(run_id, ["X", "Y"])
    after = {a: h.svc.read_params(a)["params"] for a in ("X", "Y")}
    assert after != before, "the simulated run should change the gains"
    return run_id, before, after


def test_load_the_gains_from_before_then_the_result(harness):
    h = harness().connect()
    run_id, before, after = _tuned(h)
    info = h.svc.run_gains(run_id)
    assert info["why"] == "" and [r["axis"] for r in info["axes"]] == ["X", "Y"]
    assert all(r["before"] and r["result"] and not r["missing"] for r in info["axes"])
    out = h.svc.load_run_gains(run_id, "X", "before")
    assert out["which"] == "before" and out["backup_id"], "a backup of the present gains comes first"
    assert h.svc.read_params("X")["params"] == before["X"]
    assert h.svc.read_params("Y")["params"] == after["Y"], "only the one axis"
    row = next(r for r in info["axes"] if r["axis"] == "X")
    # the result backup is taken while the run still has 0x6065 widened: it stores the normal window
    stored = h.svc._backup_data("X", row["result"])
    assert stored["params"]["following_error"] == before["X"]["following_error"]
    assert "0x6065" in stored["notes"]
    changes = h.svc.preview_run_gains(run_id, "X", "result")
    assert changes and "following_error" not in {c["key"] for c in changes}
    h.svc.load_run_gains(run_id, "X", "result")
    assert h.svc.read_params("X")["params"] == after["X"]
    assert h.svc.read_params("X")["params"]["following_error"] == before["X"]["following_error"]
    assert any("gains loaded" in e["message"] for e in h.of("log"))


def test_refusals(harness):
    h = harness().connect()
    run_id, _before, _after = _tuned(h)
    with pytest.raises(BadRequest):
        h.svc.load_run_gains(run_id, "X", "latest")
    with pytest.raises(NotFound):
        h.svc.load_run_gains(run_id, "Q", "result")
    with pytest.raises(NotFound):
        h.svc.run_gains("20000101_000000_X")
    # a run from another kind of machine is never loaded
    path = os.path.join(h.svc.paths.runs_dir, run_id, "run.json")
    with open(path, encoding="utf-8") as fh:
        rec = json.load(fh)
    rec["interface"] = "eno1"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh)
    assert "real machine" in h.svc.run_gains(run_id)["why"]
    with pytest.raises(ServiceError, match="real machine"):
        h.svc.load_run_gains(run_id, "X", "before")
    h.svc.disconnect()
    assert h.svc.run_gains(run_id)["why"] == "not connected"


def test_a_missing_backup_is_named(harness):
    h = harness().connect()
    run_id, _before, _after = _tuned(h)
    row = next(r for r in h.svc.run_gains(run_id)["axes"] if r["axis"] == "Y")
    os.remove(os.path.join(h.svc._backup_dir("Y"), row["result"] + ".json"))
    row = next(r for r in h.svc.run_gains(run_id)["axes"] if r["axis"] == "Y")
    assert row["result"] == "" and row["missing"]
    with pytest.raises(NotFound, match="not found"):
        h.svc.load_run_gains(run_id, "Y", "result")
