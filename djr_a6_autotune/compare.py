"""A/B comparison of saved gain sets on one axis.

Each candidate is a backup (a full parameter set). The job puts one on the
drive, plays the axis' normal test move a few times, scores every move the
way a tune does, then does the same for the next. The order is run forwards
and then backwards (A B, B A), so slow drift such as a warming machine does
not favour whichever went first. When it ends, however it ends, the drive is
put back to what it had at the start: comparing never changes the tuning.

A score cannot hear. On the mill (2026-12-09) Compare picked the Y set that
rang audibly, because it had the lowest following error. So every candidate's
torque noise at standstill is measured too (it is in each test move's dwells),
and a set much noisier than the start cannot win: the same rule as the
tuner's rest-noise gate, ``max(ratio x the start's noise, floor)``, with the
tuner's default numbers unless the caller gives others.

The bar is set by the quietest set measured, the start included, not by the
set on the drive alone: right after a tune the set on the drive is often the
one that rang, and it must not judge itself. On top of that no set louder
than ``NOISE_CEILING_PCT`` can win, even when every set is that loud.

The services supply three callables, so the real service and the simulator
share this file:

    snapshot(label) -> backup id of what is on the drive now
    restore(backup_id)   write that backup to the drive, no extra backup
    measure() -> one tune.measurement-shaped dict from one test move
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Sequence

METRIC_KEYS = ("score", "ferr_rms", "ferr_peak", "torque_peak_pct", "ms", "rest_noise_pct")
REFERENCE_MOVES = 2  # moves on the starting gains when they are not a candidate themselves
VERDICT_RANK = {"stable": 0, "hf": 1, "ringing": 2, "fault": 3}
MAX_CANDIDATES = 4
# Standstill torque noise (% rated) above which no set can win. Field data
# (issue 2): quiet axes 0.25 to 0.6 %, "a little ringing" about 0.8 to 1 %,
# audible ringing 1.4 to 3 %. A first guess from one mill.
NOISE_CEILING_PCT = 1.5


def _mean(values: Sequence[float]) -> Optional[float]:
    vals = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    return sum(vals) / len(vals) if vals else None


def summarise(moves: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Mean of every metric over the scored moves, and how much the score moved."""
    metrics: Dict[str, Optional[float]] = {}
    for key in METRIC_KEYS:
        metrics[key] = _mean([m.get("metrics", {}).get(key) for m in moves])
    scores = [float(m["metrics"]["score"]) for m in moves if m.get("metrics", {}).get("score") is not None]
    spread = (max(scores) - min(scores)) / 2.0 if len(scores) > 1 else 0.0
    worst = max((m.get("verdict", "stable") for m in moves), key=lambda v: VERDICT_RANK.get(v, 3), default="stable")
    why = next((m.get("why") for m in moves if m.get("verdict") == worst and m.get("why")), "")
    return {"metrics": metrics, "spread": spread, "n": len(scores), "verdict": worst, "why": why or ""}


def noise_limit(reference_pct: Optional[float], ratio: float, floor_pct: float,
                ceiling_pct: float = NOISE_CEILING_PCT) -> Optional[float]:
    """Loudest standstill torque noise a candidate may have, in % of rated torque.
    None when the gate is off (ratio <= 0) or no noise reading is known."""
    if ratio <= 0 or reference_pct is None:
        return None
    limit = max(ratio * reference_pct, floor_pct)
    if ceiling_pct and ceiling_pct > 0:
        limit = min(limit, max(ceiling_pct, floor_pct))
    return limit


def quietest(*values: Optional[float]) -> Optional[float]:
    vals = [float(v) for v in values if v is not None and math.isfinite(float(v)) and float(v) >= 0]
    return min(vals) if vals else None


def decide(
    rows: List[Dict[str, Any]],
    reference_noise_pct: Optional[float] = None,
    noise_ratio: float = 3.0,
    noise_floor_pct: float = 0.9,
    noise_ceiling_pct: float = NOISE_CEILING_PCT,
) -> Dict[str, Any]:
    """Pick the winner by score among the candidates that stayed stable and
    are not much noisier at standstill than the quietest set measured (the
    start included), and not above the absolute ceiling. Marks the refused
    rows (``too_loud``: the reason, or "")."""
    if noise_ratio > 0:
        reference_noise_pct = quietest(reference_noise_pct, *[r["metrics"].get("rest_noise_pct") for r in rows])
    limit = noise_limit(reference_noise_pct, noise_ratio, noise_floor_pct, noise_ceiling_pct)
    loud: List[Dict[str, Any]] = []
    for r in rows:
        noise = r["metrics"].get("rest_noise_pct")
        r["too_loud"] = ""
        if limit is not None and noise is not None and noise > limit + 1e-9:
            r["too_loud"] = (
                f"torque noise at rest {noise:.2f} %, limit {limit:.2f} %, "
                f"reference {reference_noise_pct:.2f} %"
            )
            loud.append(r)
    out = _pick([r for r in rows if not r["too_loud"]], len(rows))
    out["noise_limit_pct"] = limit
    out["reference_noise_pct"] = reference_noise_pct
    scored = [r for r in rows if r["verdict"] == "stable" and r["metrics"].get("score") is not None]
    best_by_score = min(scored, key=lambda r: r["metrics"]["score"], default=None)
    if best_by_score is not None and best_by_score["too_loud"]:
        out["reason"] = (
            f"{best_by_score['label']} has the lowest score but is rejected: {best_by_score['too_loud']}. "
            + out["reason"]
        )
    elif loud:
        out["reason"] += " Rejected for torque noise at rest: " + ", ".join(r["label"] for r in loud) + "."
    if limit is None:
        out["reason"] += " Torque noise at rest: no reading, not scored."
    return out


def _pick(rows: List[Dict[str, Any]], total: int) -> Dict[str, Any]:
    ok = [r for r in rows if r["verdict"] == "stable" and r["metrics"].get("score") is not None]
    if not ok:
        return {"winner": None, "clear": False,
                "reason": "No gain set was stable and within the noise limit in every move."}
    ok.sort(key=lambda r: r["metrics"]["score"])
    best = ok[0]
    if len(ok) == 1:
        others = total - 1
        return {"winner": best["id"], "clear": others > 0,
                "reason": "Only gain set stable and within the noise limit." if others else "One gain set measured."}
    second = ok[1]
    gap = second["metrics"]["score"] - best["metrics"]["score"]
    noise = best["spread"] + second["spread"]
    pct = 100.0 * gap / second["metrics"]["score"] if second["metrics"]["score"] else 0.0
    if gap > noise and pct >= 3.0:
        return {"winner": best["id"], "clear": True,
                "reason": f"Score {pct:.0f} % below the next set, outside the move-to-move scatter."}
    return {"winner": best["id"], "clear": False,
            "reason": "No clear winner: difference within the move-to-move scatter."}


def run_compare(
    axis: str,
    candidates: List[Dict[str, str]],
    repeats: int,
    snapshot: Callable[[str], str],
    restore: Callable[[str], None],
    measure: Callable[[], Dict[str, Any]],
    progress: Callable[[str, int, int], None] = lambda label, step, of: None,
    reference: Optional[str] = None,
    noise_ratio: float = 3.0,
    noise_floor_pct: float = 0.9,
    record: Callable[[str, str, int, Dict[str, Any]], None] = lambda cand_id, label, n, m: None,
    still_wanted: Callable[[], None] = lambda: None,
) -> Dict[str, Any]:
    """``candidates`` is ``[{"id", "label"}]``; the id ``"current"`` means what is on the drive now.

    ``reference`` names the candidate whose standstill noise the others are
    held against. Default: ``"current"`` when it is a candidate; otherwise
    the gains on the drive at the start are measured for it first
    (``REFERENCE_MOVES`` moves, not scored). ``record(candidate id, label,
    move number, measurement)`` is called for every scored move, so the
    caller can keep the captures. ``still_wanted()`` is called before every
    change of gains and after every move, and raises once the operator has
    stopped the compare; the original gains go back either way. A compare that
    ended early names no winner."""
    if not 1 <= repeats <= 10:
        raise ValueError("repeats must be between 1 and 10")
    if not 2 <= len(candidates) <= MAX_CANDIDATES:
        raise ValueError(f"select 2 to {MAX_CANDIDATES} gain sets")
    if len({c["id"] for c in candidates}) != len(candidates):
        raise ValueError("a gain set is listed twice")
    ids = [c["id"] for c in candidates]
    if reference is None and "current" in ids:
        reference = "current"
    if reference is not None and reference not in ids:
        raise ValueError("the reference gain set is not one of the candidates")

    start_id = snapshot("Before compare")
    real = {c["id"]: (start_id if c["id"] == "current" else c["id"]) for c in candidates}
    moves: Dict[str, List[Dict[str, Any]]] = {c["id"]: [] for c in candidates}
    last: Dict[str, Dict[str, Any]] = {}
    order = list(candidates) + list(reversed(candidates))
    total = len(order) * (repeats + 1) + (0 if reference else REFERENCE_MOVES)
    step = 0
    error = ""
    start_moves: List[Dict[str, Any]] = []
    try:
        if reference is None:
            # The drive still has its starting gains: how loud is it at rest?
            for i in range(REFERENCE_MOVES):
                step += 1
                progress(f"Original gains, noise reference, move {i + 1} of {REFERENCE_MOVES}", step, total)
                m = measure()
                still_wanted()  # a move that STOP cut short says nothing about the gains
                start_moves.append(m)
                record("start", "Original gains", len(start_moves), m)
        for cand in order:
            still_wanted()
            restore(real[cand["id"]])
            step += 1
            progress(f"{cand['label']}, warm-up", step, total)
            measure()  # unscored: the first move after a gain change carries a transient
            for i in range(repeats):
                step += 1
                progress(f"{cand['label']}, move {i + 1} of {repeats}", step, total)
                m = measure()
                still_wanted()
                moves[cand["id"]].append(m)
                last[cand["id"]] = m
                record(cand["id"], cand["label"], len(moves[cand["id"]]), m)
    except Exception as exc:  # noqa: BLE001 - report it, after the drive is put back
        error = str(exc) or type(exc).__name__
    finally:
        try:
            restore(start_id)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"compare ended, original gains NOT restored ({exc}). "
                f"Restore the backup {start_id!r} on the Drive parameters screen."
            ) from exc
    if error and not any(moves.values()):
        raise RuntimeError(f"compare stopped: {error} Original gains restored.")

    rows = []
    for cand in candidates:
        row = {"id": cand["id"], "backup_id": real[cand["id"]], "label": cand["label"], **summarise(moves[cand["id"]])}
        m = last.get(cand["id"])
        if m:
            row["gains"] = m.get("gains", {})
            row["trace"] = m.get("trace")
            row["spectrum"] = m.get("spectrum")
            row["resonance"] = m.get("resonance")
        rows.append(row)
    if reference is not None:
        ref_noise = next(r["metrics"].get("rest_noise_pct") for r in rows if r["id"] == reference)
    else:
        ref_noise = _mean([m.get("metrics", {}).get("rest_noise_pct") for m in start_moves])
    for r in rows:
        r.setdefault("too_loud", "")
    measured = [r for r in rows if r["n"]]
    verdict = decide(measured, ref_noise, noise_ratio, noise_floor_pct) if len(measured) == len(rows) else {
        "winner": None, "clear": False, "reason": "Not every gain set was measured.",
        "noise_limit_pct": noise_limit(ref_noise, noise_ratio, noise_floor_pct), "reference_noise_pct": ref_noise}
    if error:
        verdict.update(winner=None, clear=False, reason=f"Ended early: {error}")
    verdict["start_noise_pct"] = (_mean([m.get("metrics", {}).get("rest_noise_pct") for m in start_moves])
                                  if reference is None else
                                  next(r["metrics"].get("rest_noise_pct") for r in rows if r["id"] == reference))
    return {"axis": axis, "repeats": repeats, "start_id": start_id, "reference": reference or "start",
            "candidates": rows, "error": error, **verdict}


def preset_from_backup(axis: str, backup: Dict[str, Any]) -> Dict[str, Any]:
    """A backup in the file format of the LinuxCNC servo tuning tab's presets."""
    return {
        "name": backup.get("label") or backup.get("id", "preset"),
        "axis": axis,
        "created": backup.get("created", ""),
        "notes": backup.get("notes", "") or "exported from DJR A6 Autotune",
        "params": dict(backup.get("params") or {}),
    }
