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


# --- rest noise (issue 3): the Y Compare of 2026-12-09 ---------------------
# Following error RMS (um) and standstill torque noise (% rated) per set, from
# issue 2: old gains 7.8 um / ~0.3 %, Yaskawa limits 1.85 / ~0.5, conservative
# 2.01 / ~0.6, balanced 0.74 / ~2.8 (rang audibly, and Compare picked it).
MILL_Y = {
    "start": (7.8, 0.30),
    "yaskawa": (1.85, 0.51),
    "conservative": (2.01, 0.61),
    "balanced": (0.74, 2.8),
}


def _noisy_job(table):
    state, recorded = {"on": "start"}, []

    def snapshot(label):
        return "start"

    def restore(bid):
        state["on"] = bid

    def measure():
        rms, noise = table[state["on"]]
        return {"verdict": "stable", "why": "", "gains": {},
                "metrics": {"score": rms * 3.0, "ferr_rms": rms, "rest_noise_pct": noise}}

    def record(cid, label, n, m):
        recorded.append((cid, n, m["metrics"]["rest_noise_pct"]))

    return snapshot, restore, measure, record, recorded


def test_the_balanced_y_set_that_rang_cannot_win():
    snap, restore, measure, record, recorded = _noisy_job(MILL_Y)
    cands = [{"id": "current", "label": "Old gains"}, {"id": "yaskawa", "label": "Yaskawa limits"},
             {"id": "conservative", "label": "Conservative"}, {"id": "balanced", "label": "Balanced"}]
    out = run_compare("Y", cands, 3, snap, restore, measure, noise_ratio=3.0, noise_floor_pct=0.9, record=record)
    assert out["winner"] == "yaskawa"
    rows = {r["id"]: r for r in out["candidates"]}
    assert rows["balanced"]["too_loud"] and not rows["yaskawa"]["too_loud"]
    assert out["reference_noise_pct"] == pytest.approx(0.30)
    assert out["noise_limit_pct"] == pytest.approx(0.9)
    assert "Balanced has the lowest score but is rejected" in out["reason"]
    assert len(recorded) == 4 * 2 * 3  # every scored move was handed out to be saved


def test_reference_is_measured_first_when_the_start_is_not_a_candidate():
    snap, restore, measure, record, recorded = _noisy_job(MILL_Y)
    cands = [{"id": "conservative", "label": "C"}, {"id": "balanced", "label": "B"}]
    out = run_compare("Y", cands, 2, snap, restore, measure, record=record)
    assert out["reference"] == "start"
    assert out["reference_noise_pct"] == pytest.approx(0.30)
    assert out["winner"] == "conservative"
    assert [r for r in recorded if r[0] == "start"]  # the start's moves are kept too


def test_noise_gate_off_and_unknown_reference_still_pick_by_score():
    snap, restore, measure, _, _ = _noisy_job(MILL_Y)
    cands = [{"id": "current", "label": "Old"}, {"id": "balanced", "label": "B"}]
    assert run_compare("Y", cands, 1, snap, restore, measure, noise_ratio=0.0)["winner"] == "balanced"
    rows = [{"id": "a", "label": "A", "verdict": "stable", "spread": 0.0, "metrics": {"score": 1.0}},
            {"id": "b", "label": "B", "verdict": "stable", "spread": 0.0, "metrics": {"score": 5.0}}]
    out = decide(rows, None)
    assert out["winner"] == "a" and "not scored" in out["reason"]


def test_a_reference_that_is_not_a_candidate_is_refused():
    snap, restore, measure, _, _ = _noisy_job(MILL_Y)
    with pytest.raises(ValueError):
        run_compare("Y", [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], 1, snap, restore, measure,
                    reference="zzz")


def test_the_loud_set_on_the_drive_cannot_win_as_its_own_reference():
    """Review finding: right after a tune the rung set is 'current'. It must not
    set the bar it is judged against (the 2026-12-09 Y case)."""
    table = {"start": (0.74, 2.8), "old": (3.9, 0.25), "cons": (1.5, 0.7)}
    snap, restore, measure, record, _ = _noisy_job(table)
    cands = [{"id": "current", "label": "Balanced (on the drive)"}, {"id": "old", "label": "Old"},
             {"id": "cons", "label": "Conservative"}]
    out = run_compare("Y", cands, 2, snap, restore, measure, record=record)
    rows = {r["id"]: r for r in out["candidates"]}
    assert rows["current"]["too_loud"]
    assert out["winner"] == "cons"
    assert out["reference_noise_pct"] == pytest.approx(0.25)


def test_absolute_ceiling_refuses_a_set_when_every_set_is_loud():
    rows = [{"id": "a", "label": "A", "verdict": "stable", "spread": 0.0, "metrics": {"score": 1.0, "rest_noise_pct": 2.6}},
            {"id": "b", "label": "B", "verdict": "stable", "spread": 0.0, "metrics": {"score": 2.0, "rest_noise_pct": 2.4}}]
    out = decide(rows, 2.5)
    assert out["winner"] is None and rows[0]["too_loud"] and rows[1]["too_loud"]
