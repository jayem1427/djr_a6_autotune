"""Read out what a drive's rigidity (stiffness) presets set. Nothing moves.

Many drives have one "rigidity level" number that fills in the loop gains
from a table inside the drive. The table is often not printed in the manual.
This job asks the drive itself: with the drive disabled it switches the
drive's own gain mode on, steps the level through its range, and reads every
parameter back after each step. What changed is the preset.

When it ends, however it ends, the drive is put back: gain mode to manual
first (so the drive stops overwriting gains), then every parameter from the
backup taken at the start, then a read-back that names anything that did not
come back.

The services supply the callables, so the real service and the simulators
share this file:

    read() -> {key: value} of every readable parameter
    write({key: value})    write to the drive, raise on failure
    snapshot(label) -> backup id of what is on the drive now
    restore(backup_id)     write that backup to the drive, no extra backup
    same(key, a, b) -> True when two values are the same number on the drive
"""

from __future__ import annotations

import math
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

Values = Dict[str, float]


def run_readout(
    axis: str,
    *,
    mode_key: str,
    level_key: str,
    manual_value: float,
    modes: Sequence[Tuple[float, str]],
    levels: Sequence[int],
    read: Callable[[], Values],
    write: Callable[[Values], None],
    snapshot: Callable[[str], str],
    restore: Callable[[str], None],
    same: Callable[[str, float, float], bool],
    writable: Callable[[str], bool],
    progress: Optional[Callable[[str, int, int], None]] = None,
    cancelled: Optional[Callable[[], bool]] = None,
    settle_s: float = 0.05,
) -> Dict[str, Any]:
    """Step every level in every mode and record what the drive set.

    Returns a dict the UI can show as it is. ``rows`` holds one entry per
    (mode, level) with the values of the parameters that the presets touch.
    """
    if not modes:
        raise ValueError("this drive profile names no automatic gain mode")
    levels = [int(v) for v in levels]
    if not levels:
        raise ValueError("no rigidity level to step through")

    backup_id = snapshot("Before rigidity readout")
    baseline = read()
    own = (mode_key, level_key)
    total = len(modes) * len(levels) + 2
    step = 0
    raw_rows: List[Dict[str, Any]] = []
    manual_changed: List[str] = []
    error = ""
    was_cancelled = False

    def tick(label: str) -> None:
        nonlocal step
        step += 1
        if progress:
            progress(label, step, total)

    def differs(values: Values, ref: Values) -> List[str]:
        return [k for k in values if k not in own and k in ref and not same(k, values[k], ref[k])]

    try:
        # In manual mode the level should do nothing. Check, do not assume.
        write({mode_key: manual_value})
        for level in (levels[0], levels[-1]):
            tick(f"Manual mode, level {level}")
            try:
                write({level_key: float(level)})
            except Exception:  # noqa: BLE001 - a refused level shows up in the rows below
                continue
            time.sleep(settle_s)
            for key in differs(read(), baseline):
                if key not in manual_changed:
                    manual_changed.append(key)
        for mode_value, mode_label in modes:
            write({mode_key: float(mode_value)})
            for level in levels:
                if cancelled and cancelled():
                    was_cancelled = True
                    break
                tick(f"{mode_label} mode, level {level}")
                row: Dict[str, Any] = {"mode": mode_value, "mode_label": mode_label, "level": level}
                try:
                    write({level_key: float(level)})
                    time.sleep(settle_s)
                    row["all"] = read()
                except Exception as exc:  # noqa: BLE001 - one refused level must not end the sweep
                    row["error"] = str(exc)
                raw_rows.append(row)
            if was_cancelled:
                break
    except Exception as exc:  # noqa: BLE001 - reported in the result, after the restore
        error = str(exc)

    # ---- put the drive back, whatever happened above
    restore_error = ""
    not_restored: List[Dict[str, Any]] = []
    try:
        write({mode_key: manual_value})
        restore(backup_id)
        after = read()
        for key, value in baseline.items():
            if key in after and writable(key) and not same(key, after[key], value):
                not_restored.append({"key": key, "was": value, "now": after[key]})
    except Exception as exc:  # noqa: BLE001
        restore_error = str(exc)
    if progress:
        progress("", 0, 0)

    # ---- which parameters do the presets own?
    good = [r for r in raw_rows if "all" in r]
    keys: List[str] = []
    for key in baseline:
        if key in own:
            continue
        seen = [r["all"][key] for r in good if key in r["all"]]
        if any(not same(key, v, baseline[key]) for v in seen) or any(
            not same(key, v, seen[0]) for v in seen[1:]
        ):
            keys.append(key)
    per_mode: Dict[str, List[str]] = {}
    for _, mode_label in modes:
        mine = [r for r in good if r["mode_label"] == mode_label]
        per_mode[mode_label] = [
            k for k in keys
            if len(mine) > 1 and any(not same(k, r["all"][k], mine[0]["all"][k]) for r in mine[1:])
        ]
    rows = []
    for r in raw_rows:
        out = {k: v for k, v in r.items() if k != "all"}
        if "all" in r:
            out["values"] = {k: r["all"][k] for k in keys if k in r["all"]}
        rows.append(out)

    return {
        "axis": axis,
        "mode_key": mode_key,
        "level_key": level_key,
        "levels": levels,
        "modes": [label for _, label in modes],
        "keys": keys,
        "keys_by_mode": per_mode,
        "rows": rows,
        "baseline": {k: baseline[k] for k in keys + [k for k in own if k in baseline]},
        "manual_mode_changed": manual_changed,
        "backup_id": backup_id,
        "cancelled": was_cancelled,
        "error": error,
        "restored": not restore_error and not not_restored,
        "restore_error": restore_error,
        "not_restored": not_restored,
    }


def to_csv(result: Dict[str, Any], labels: Optional[Dict[str, str]] = None) -> str:
    """The readout as a table: one line per mode and level."""
    labels = labels or {}
    keys = list(result.get("keys") or [])
    lines = [",".join(["mode", "level"] + [f'"{labels.get(k, k)}"' for k in keys])]
    for row in result.get("rows") or []:
        values = row.get("values") or {}
        cells = [str(row["mode_label"]), str(row["level"])]
        cells += [f"{values[k]:g}" if k in values else "" for k in keys]
        lines.append(",".join(cells))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Stand-in table for the simulators
# ---------------------------------------------------------------------------
#
# NOT the A6's real table: nobody has read that out yet, which is what this
# job is for. It only gives the simulators something to answer with. The
# shape follows the A6 factory defaults, which obey these rules exactly:
#   1st set (20 Hz):  position gain 1.5 x fv, integral 4/(2 pi fv), filter 10 x fv
#   2nd set (35 Hz):  position gain 1.6 x fv, integral 5/(2 pi fv), filter  8 x fv
# The speed gain per level (a 15 % step, 20 Hz at level 12) is invented.

SIM_STANDARD_MODE = 1
SIM_POSITIONING_MODE = 2


def _half_up(x: float) -> int:
    return int(math.floor(x + 0.5))  # as the C simulator rounds


def sim_preset_raw(level: int) -> Dict[str, List[int]]:
    """Raw drive units [position 0.1 rad/s, speed 0.1 Hz, integral 0.01 ms, filter Hz]."""
    fv1 = _half_up(20.0 * 1.15 ** (int(level) - 12) * 10) / 10
    fv2 = _half_up(1.75 * fv1 * 10) / 10

    def gain_set(fv: float, kp: float, ti: float, filt: float) -> List[int]:
        return [
            _half_up(kp * fv * 10),
            _half_up(fv * 10),
            max(15, min(51200, _half_up(ti * 1000.0 / (6.283185307179586 * fv) * 100))),
            max(5, min(16000, _half_up(filt * fv))),
        ]

    return {"first": gain_set(fv1, 1.5, 4.0, 10.0), "second": gain_set(fv2, 1.6, 5.0, 8.0)}
