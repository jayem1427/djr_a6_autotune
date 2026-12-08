"""A/B comparison of saved gain sets on one axis.

Each candidate is a backup (a full parameter set). The job puts one on the
drive, plays the axis' normal test move a few times, scores every move the
way a tune does, then does the same for the next. The order is run forwards
and then backwards (A B, B A), so slow drift such as a warming machine does
not favour whichever went first. When it ends, however it ends, the drive is
put back to what it had at the start: comparing never changes the tuning.

The services supply three callables, so the real service and the simulator
share this file:

    snapshot(label) -> backup id of what is on the drive now
    restore(backup_id)   write that backup to the drive, no extra backup
    measure() -> one tune.measurement-shaped dict from one test move
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Sequence

METRIC_KEYS = ("score", "ferr_rms", "ferr_peak", "torque_peak_pct", "ms")
VERDICT_RANK = {"stable": 0, "hf": 1, "ringing": 2, "fault": 3}
MAX_CANDIDATES = 4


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


def decide(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Pick the winner by score among the candidates that stayed stable."""
    ok = [r for r in rows if r["verdict"] == "stable" and r["metrics"].get("score") is not None]
    if not ok:
        return {"winner": None, "clear": False, "reason": "No candidate stayed stable through every move."}
    ok.sort(key=lambda r: r["metrics"]["score"])
    best = ok[0]
    if len(ok) == 1:
        others = len(rows) - 1
        return {"winner": best["id"], "clear": others > 0,
                "reason": "The only one that stayed stable." if others else "Only one candidate was measured."}
    second = ok[1]
    gap = second["metrics"]["score"] - best["metrics"]["score"]
    noise = best["spread"] + second["spread"]
    pct = 100.0 * gap / second["metrics"]["score"] if second["metrics"]["score"] else 0.0
    if gap > noise and pct >= 3.0:
        return {"winner": best["id"], "clear": True,
                "reason": f"Score {pct:.0f} % lower than the next best, more than the move-to-move scatter."}
    return {"winner": best["id"], "clear": False,
            "reason": "Too close to call: the difference is within the move-to-move scatter."}


def run_compare(
    axis: str,
    candidates: List[Dict[str, str]],
    repeats: int,
    snapshot: Callable[[str], str],
    restore: Callable[[str], None],
    measure: Callable[[], Dict[str, Any]],
    progress: Callable[[str, int, int], None] = lambda label, step, of: None,
) -> Dict[str, Any]:
    """``candidates`` is ``[{"id", "label"}]``; the id ``"current"`` means what is on the drive now."""
    if not 1 <= repeats <= 10:
        raise ValueError("repeats must be between 1 and 10")
    if not 2 <= len(candidates) <= MAX_CANDIDATES:
        raise ValueError(f"choose 2 to {MAX_CANDIDATES} gain sets to compare")
    if len({c["id"] for c in candidates}) != len(candidates):
        raise ValueError("a gain set is listed twice")

    start_id = snapshot("Before compare")
    real = {c["id"]: (start_id if c["id"] == "current" else c["id"]) for c in candidates}
    moves: Dict[str, List[Dict[str, Any]]] = {c["id"]: [] for c in candidates}
    last: Dict[str, Dict[str, Any]] = {}
    order = list(candidates) + list(reversed(candidates))
    total = len(order) * (repeats + 1)
    step = 0
    error = ""
    try:
        for cand in order:
            restore(real[cand["id"]])
            step += 1
            progress(f"{cand['label']}: warm-up move", step, total)
            measure()  # unscored: the first move after a gain change carries a transient
            for i in range(repeats):
                step += 1
                progress(f"{cand['label']}: move {i + 1} of {repeats}", step, total)
                m = measure()
                moves[cand["id"]].append(m)
                last[cand["id"]] = m
    except Exception as exc:  # noqa: BLE001 - report it, after the drive is put back
        error = str(exc) or type(exc).__name__
    finally:
        try:
            restore(start_id)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"compare ended but the starting gains could not be put back ({exc}). "
                f"Restore the backup {start_id!r} on the Drive parameters screen."
            ) from exc
    if error and not any(moves.values()):
        raise RuntimeError(f"compare stopped: {error} The drive has the gains it started with.")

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
    measured = [r for r in rows if r["n"]]
    verdict = decide(measured) if len(measured) == len(rows) else {
        "winner": None, "clear": False, "reason": "Not every candidate was measured."}
    return {"axis": axis, "repeats": repeats, "start_id": start_id, "candidates": rows, "error": error, **verdict}


def preset_from_backup(axis: str, backup: Dict[str, Any]) -> Dict[str, Any]:
    """A backup in the file format of the LinuxCNC servo tuning tab's presets."""
    return {
        "name": backup.get("label") or backup.get("id", "preset"),
        "axis": axis,
        "created": backup.get("created", ""),
        "notes": backup.get("notes", "") or "exported from DJR A6 Autotune",
        "params": dict(backup.get("params") or {}),
    }
