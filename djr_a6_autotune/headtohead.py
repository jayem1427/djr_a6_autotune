"""Engine against engine on the real machine: tune with each, then judge.

A Compare (compare.py) judges gain sets that already exist. A head to head
makes them first, from the same starting point, so the only difference
between the contenders is the tuning engine (or its profile and options):

    1. save what is on the drive now (the start)
    2. for each contender: put the start back, run a normal tune with that
       engine, save what it left on the drive under the contender's name
    3. put the start back and run a Compare of the start and every result
       (same test move, A B C C B A order, warm-up move, scatter check)
    4. put the start back, whatever happened

So the drive always ends on the gains it started with, like a Compare. The
contenders' results stay as backups: keep one from the Compare screen.

The simulator bench (bench.py) is the cheap version of the same question:
many plants, a held-out move and margin probes, no hardware. See
docs/ENGINES.md for how the two fit together.

The services supply the callables, so the real service and the demo share
this file:

    snapshot(label) -> backup id of what is on the drive now
    restore(backup_id)
    tune(contender) -> {"status", "message", "run_id"}; tunes and leaves the
                       result on the drive
    judge(candidates, repeats) -> compare.run_compare-shaped result
    cancelled() -> True once the person pressed Stop
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Dict, List

from .compare import MAX_CANDIDATES

MAX_CONTENDERS = MAX_CANDIDATES - 1  # the start is judged too
PROFILES = ("conservative", "balanced", "aggressive")


def check_contenders(contenders: Any, known_algorithms: List[str]) -> List[Dict[str, Any]]:
    """Validate and normalise ``[{"algorithm", "profile"?, "options"?, "label"?}]``."""
    if not isinstance(contenders, list) or not 1 <= len(contenders) <= MAX_CONTENDERS:
        raise ValueError(f"choose 1 to {MAX_CONTENDERS} engines")
    out: List[Dict[str, Any]] = []
    for c in contenders:
        if not isinstance(c, dict):
            raise ValueError("each engine must be an object")
        algo = str(c.get("algorithm") or "ladder")
        if algo not in known_algorithms:
            raise ValueError(f"unknown engine {algo!r}")
        profile = str(c.get("profile") or "balanced")
        if profile not in PROFILES:
            raise ValueError(f"unknown profile {profile!r}")
        options = c.get("options") or {}
        if not isinstance(options, dict):
            raise ValueError("options must be an object")
        options = {k: v for k, v in options.items() if k != "algorithm"}
        label = str(c.get("label") or "").strip() or (
            algo if profile == "balanced" and not options else f"{algo} ({profile}{', options' if options else ''})"
        )
        out.append({"algorithm": algo, "profile": profile, "options": options, "label": label[:60]})
    labels = [c["label"] for c in out]
    if len(set(labels)) != len(labels):
        raise ValueError("two engines have the same name: give one a label")
    return out


def run_head_to_head(
    axis: str,
    contenders: List[Dict[str, Any]],
    repeats: int,
    snapshot: Callable[[str], str],
    restore: Callable[[str], None],
    tune: Callable[[Dict[str, Any]], Dict[str, Any]],
    judge: Callable[[List[str], int], Dict[str, Any]],
    cancelled: Callable[[], bool] = lambda: False,
    progress: Callable[[str, int, int], None] = lambda label, step, of: None,
) -> Dict[str, Any]:
    started = datetime.now().isoformat(timespec="seconds")
    start_id = snapshot("Start of head to head")
    rows: List[Dict[str, Any]] = []
    error = ""
    judged: Dict[str, Any] = {}
    of = len(contenders) + 1
    try:
        for i, c in enumerate(contenders):
            row = {**c, "status": "not run", "message": "", "run_id": "", "backup_id": ""}
            rows.append(row)
            if cancelled():
                row["message"] = "stopped before this engine started"
                continue
            progress(f"{c['label']}: tuning from the start", i + 1, of)
            restore(start_id)
            try:
                out = tune(c)
            except Exception as exc:  # noqa: BLE001 - one engine failing is a result
                row.update(status="failed", message=str(exc) or type(exc).__name__)
                continue
            row.update(status=out.get("status", ""), message=out.get("message", ""), run_id=out.get("run_id", ""))
            # Whatever the engine left on the drive is its answer, even when it
            # gave up and went back to the start: that is what it would ship.
            row["backup_id"] = snapshot(c["label"])
        ids = [start_id] + [r["backup_id"] for r in rows if r["backup_id"]]
        if cancelled():
            error = "stopped"
        elif len(ids) < 2:
            error = "no engine finished a tune, so there is nothing to judge"
        else:
            progress("judging every result on the same test move", of, of)
            restore(start_id)
            judged = judge(ids, repeats)
    except Exception as exc:  # noqa: BLE001 - report it, after the drive is put back
        error = str(exc) or type(exc).__name__
    finally:
        try:
            restore(start_id)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"head to head ended but the starting gains could not be put back ({exc}). "
                f"Restore the backup {start_id!r} on the Drive parameters screen."
            ) from exc
    winner_backup = ""
    for cand in judged.get("candidates", []):
        if cand.get("id") == judged.get("winner"):
            winner_backup = cand.get("backup_id", "")
    winner = next((r["label"] for r in rows if r["backup_id"] and r["backup_id"] == winner_backup), "")
    if winner_backup and winner_backup == start_id:
        winner = "the start"
    return {
        "axis": axis,
        "started": started,
        "finished": datetime.now().isoformat(timespec="seconds"),
        "start_id": start_id,
        "repeats": repeats,
        "contenders": rows,
        "compare": judged or None,
        "winner": winner,
        "error": error,
    }
