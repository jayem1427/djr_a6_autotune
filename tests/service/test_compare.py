"""The A/B compare job: order, scoring, and putting the drive back."""

import pytest

from djr_a6_autotune.compare import decide, run_compare


def _job(scores, fail_at=None):
    """A fake drive: `scores[id]` is the score a move gets while that set is loaded."""
    log, state, n = [], {"on": "start"}, {"moves": 0}

    def snapshot(label):
        log.append(("snapshot", label))
        return "start"

    def restore(bid):
        log.append(("restore", bid))
        state["on"] = bid

    def measure():
        n["moves"] += 1
        if fail_at and n["moves"] == fail_at:
            raise RuntimeError("stop latched")
        s = scores[state["on"]]
        return {"verdict": "ringing" if s > 90 else "stable", "why": "", "metrics": {"score": s + 0.1 * (n["moves"] % 2), "ferr_rms": s / 10}, "gains": {}}

    return log, snapshot, restore, measure


CANDS = [{"id": "current", "label": "Now"}, {"id": "b", "label": "B"}]


def test_order_is_counterbalanced_and_the_drive_is_put_back():
    log, snap, restore, measure = _job({"start": 20.0, "b": 10.0})
    out = run_compare("X", CANDS, 3, snap, restore, measure)
    assert [b for kind, b in log if kind == "restore"] == ["start", "b", "b", "start", "start"]
    assert out["winner"] == "b" and out["clear"]
    assert [c["n"] for c in out["candidates"]] == [6, 6]
    assert out["candidates"][0]["backup_id"] == "start"


def test_a_stop_midway_still_restores_and_reports():
    log, snap, restore, measure = _job({"start": 20.0, "b": 10.0}, fail_at=6)
    out = run_compare("X", CANDS, 3, snap, restore, measure)
    assert log[-1] == ("restore", "start")
    assert "stop latched" in out["error"] and out["winner"] is None


def test_unstable_candidate_cannot_win_and_close_scores_are_a_tie():
    log, snap, restore, measure = _job({"start": 20.0, "b": 95.0})
    out = run_compare("X", CANDS, 2, snap, restore, measure)
    assert out["winner"] == "current"
    rows = [
        {"id": "a", "verdict": "stable", "spread": 0.5, "metrics": {"score": 10.0}},
        {"id": "b", "verdict": "stable", "spread": 0.5, "metrics": {"score": 10.4}},
    ]
    assert decide(rows)["clear"] is False


def test_bad_requests():
    log, snap, restore, measure = _job({"start": 1.0})
    with pytest.raises(ValueError):
        run_compare("X", CANDS[:1], 3, snap, restore, measure)
    with pytest.raises(ValueError):
        run_compare("X", CANDS, 0, snap, restore, measure)
    assert log == []
