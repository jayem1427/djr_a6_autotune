"""What the user heard, as a record on a step of a run, and the limits it gives.

A mark says "step N of this run rang" (or "sounded fine"). It is saved next to
the run in ``feedback.json`` and never changes what the engine recorded.
``limits_from_feedback`` turns the marks of one axis into ordinary engine
options for the next run (``TuneRequest.options``): a ceiling on the gain the
marked step raised, and a limit on torque noise at standstill. The rules are
fixed and written out in docs/ALGORITHM.md ("Feedback from the user").

Nothing in this module touches a drive.

Public names
    KINDS, SEVERITIES, SOURCES, NOTE_MAX
    assign_steps(measurements, csv_names)      number the steps of a run
    steps_of(run, axis)                        the numbered steps of one axis
    clean_mark(run, data, source)              validate one mark
    load_marks(run_dir) / save_marks(run_dir, marks)
    put_mark(marks, mark) / drop_mark(marks, axis, step)
    limits_from_feedback(run, marks, axis=None, unit="mm")
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .engine.config import settings_for

KINDS = ("ringing", "hiss", "whine", "rough", "fine")
SEVERITIES = ("slight", "bad")
SOURCES = ("ui", "cli", "mcp")
NOTE_MAX = 280
FILE_NAME = "feedback.json"

NOISE_FACTOR = 0.8  # new noise limit = this x what the marked step measured
BLIND_RATIO = 1.5  # a marked step quieter than this x the baseline: the tuner did not measure the sound

# Gains a step can raise, the option that caps each, and what to call it.
LADDERS = {
    "speed_gain_hz": ("speed_gain_max_hz", "Speed gain", "Hz"),
    "pos_gain_rad_s": ("pos_gain_max_rad_s", "Position gain", "rad/s"),
    "speed_ff_filter_hz": ("speed_ff_filter_max_hz", "Speed feedforward filter", "Hz"),
}


class FeedbackError(ValueError):
    """A mark or a request that cannot be used. The message is for the user."""


# --------------------------------------------------------------------------
# Step numbers
# --------------------------------------------------------------------------


def _safe(label: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in str(label))


def assign_steps(
    measurements: List[Dict[str, Any]], csv_names: Optional[Dict[str, Sequence[str]]] = None
) -> List[Dict[str, Any]]:
    """Give every measurement a ``step`` number, in place. Returns the list.

    The number is the one in the name of the step's capture file
    (``12_speed_178.8hz.csv`` is step 12). A run whose events do not carry it
    gets it from the files in the run folder (``csv_names``: axis -> file
    names), matched in order by label. A row with no file of its own gets
    ``None`` and does not move the numbers of the rows after it. With no
    files, steps are counted from 1 in the order they were measured, per axis.
    """
    by_axis: Dict[str, List[Dict[str, Any]]] = {}
    for m in measurements:
        by_axis.setdefault(str(m.get("axis", "")), []).append(m)
    for axis, rows in by_axis.items():
        files = []
        for name in sorted((csv_names or {}).get(axis) or []):
            found = re.fullmatch(r"(\d+)_(.+)\.csv", name)
            if found:
                files.append((int(found.group(1)), found.group(2)))
        files.sort()
        at = 0
        last = 0
        for m in rows:
            step = m.get("step")
            if isinstance(step, int) and not isinstance(step, bool) and step > last:
                last = step
                while at < len(files) and files[at][0] <= step:
                    at += 1
                continue
            want = _safe(m.get("label", ""))
            hit = next((i for i in range(at, len(files)) if files[i][1] == want), None)
            if hit is not None and files[hit][0] > last:
                last = files[hit][0]
                at = hit + 1
            elif files:
                m["step"] = None  # no capture file: no number, and nothing shifts
                continue
            else:
                last += 1
            m["step"] = last
    return measurements


def _is_step(step: Any) -> bool:
    return isinstance(step, int) and not isinstance(step, bool)


def steps_of(run: Dict[str, Any], axis: str) -> List[Dict[str, Any]]:
    """The measurements of one axis, numbered, in run order."""
    rows = [m for m in run.get("measurements") or [] if m.get("axis") == axis]
    # None is a decided "no number" (assign_steps found no file): keep it.
    if any("step" not in m for m in rows):
        assign_steps(rows)
    return rows


def gains_at(run: Dict[str, Any], axis: str, step: Any) -> Dict[str, float]:
    """The gains a step was measured with."""
    row = next((m for m in steps_of(run, axis) if _is_step(step) and m.get("step") == step), None)
    if row is None:
        raise FeedbackError(f"axis {axis} has no step {step} in this run")
    return {k: float(v) for k, v in (row.get("gains") or {}).items() if isinstance(v, (int, float))}


def _axes(run: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for m in run.get("measurements") or []:
        a = m.get("axis")
        if isinstance(a, str) and a not in out:
            out.append(a)
    return out


# --------------------------------------------------------------------------
# Marks
# --------------------------------------------------------------------------


def clean_mark(run: Dict[str, Any], data: Any, source: str = "ui") -> Dict[str, Any]:
    """Check one mark against the run and return it in stored form.

    ``note`` is kept as text and never interpreted."""
    if not isinstance(data, dict):
        raise FeedbackError("a mark must be an object")
    if source not in SOURCES:
        raise FeedbackError(f"source must be one of {', '.join(SOURCES)}")
    axis = data.get("axis")
    if not isinstance(axis, str) or axis not in _axes(run):
        raise FeedbackError(f"this run has no axis {axis!r}")
    step = data.get("step")
    if isinstance(step, bool) or not isinstance(step, int):
        raise FeedbackError("step must be a whole number")
    row = next((m for m in steps_of(run, axis) if m.get("step") == step), None)
    if row is None:
        raise FeedbackError(f"axis {axis} has no step {step} in this run")
    kind = data.get("kind", "ringing")
    if kind not in KINDS:
        raise FeedbackError(f"kind must be one of {', '.join(KINDS)}")
    severity = data.get("severity", "slight")
    if severity not in SEVERITIES:
        raise FeedbackError(f"severity must be one of {', '.join(SEVERITIES)}")
    note = data.get("note", "")
    if note is None:
        note = ""
    if not isinstance(note, str):
        raise FeedbackError("note must be text")
    note = "".join(c for c in note if c == " " or c.isprintable()).strip()
    if len(note) > NOTE_MAX:
        raise FeedbackError(f"note is longer than {NOTE_MAX} characters")
    return {
        "axis": axis,
        "step": step,
        "label": str(row.get("label", "")),
        "kind": kind,
        "severity": "slight" if kind == "fine" else severity,
        "note": note,
        "source": source,
        "t": datetime.now().isoformat(timespec="seconds"),
    }


def load_marks(run_dir: str) -> List[Dict[str, Any]]:
    try:
        with open(os.path.join(run_dir, FILE_NAME), "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    marks = data.get("marks") if isinstance(data, dict) else data
    return [m for m in marks if isinstance(m, dict)] if isinstance(marks, list) else []


def save_marks(run_dir: str, marks: List[Dict[str, Any]]) -> None:
    path = os.path.join(run_dir, FILE_NAME)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"marks": marks}, fh, indent=2)
    os.replace(tmp, path)


def put_mark(marks: List[Dict[str, Any]], mark: Dict[str, Any]) -> List[Dict[str, Any]]:
    """One mark per step: a new one replaces the old one."""
    out = drop_mark(marks, mark["axis"], mark["step"])
    out.append(mark)
    out.sort(key=lambda m: (str(m.get("axis")), int(m.get("step", 0))))
    return out


def check_owner(marks: List[Dict[str, Any]], axis: str, step: int, source: str) -> None:
    """A mark made in the app (source "ui") is changed or removed only in the
    app. Without this, a request with no token (the CLI, MCP, any local
    program) could delete or overwrite the person's "rang" mark, which loosens
    the limits the next run gets. A mark with no source predates the field and
    counts as the app's."""
    if source == "ui":
        return
    for m in marks:
        if m.get("axis") == axis and m.get("step") == step and (m.get("source") or "ui") == "ui":
            raise FeedbackError(f"axis {axis} step {step} was marked in the app; change or remove that mark in the app")


def drop_mark(marks: List[Dict[str, Any]], axis: str, step: int) -> List[Dict[str, Any]]:
    return [m for m in marks if not (m.get("axis") == axis and m.get("step") == step)]


# --------------------------------------------------------------------------
# From marks to limits
# --------------------------------------------------------------------------


def _num(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if value == value and abs(value) != float("inf") else None


def ran_with(run: Dict[str, Any]) -> Dict[str, Any]:
    """Every setting the run used: defaults, the old profile a run before
    2026-12-27 names, then its own options (speed gain ceiling included)."""
    request = run.get("request") or {}
    legacy = run.get("profile") or request.get("profile") or ""
    options = request.get("options") if isinstance(request.get("options"), dict) else {}
    return settings_for(options, legacy)


def _run_value(run: Dict[str, Any], name: str) -> float:
    """What the run allowed for one setting."""
    return float(ran_with(run)[name])


def _noise(row: Dict[str, Any]) -> Optional[float]:
    return _num((row.get("metrics") or {}).get("rest_noise_pct"))


def _is_start(row: Dict[str, Any]) -> bool:
    label = str(row.get("label", ""))
    return label.startswith("baseline") or label.startswith("warmup")


def _raised(row: Dict[str, Any], prev: Optional[Dict[str, Any]]) -> Optional[str]:
    """The ladder gain this step raised against the step before it."""
    if prev is None:
        return None
    now, before = row.get("gains") or {}, prev.get("gains") or {}
    for key in LADDERS:
        a, b = _num(now.get(key)), _num(before.get(key))
        if a is not None and b is not None and a > b * (1 + 1e-6):
            return key
    return None


def _last_raises(rows: List[Dict[str, Any]], i: int) -> List[Tuple[str, int]]:
    """For each ladder, the index of the last step before row ``i`` that
    raised it to the gain still in effect at row ``i`` (a raise that was put
    back later is passed over)."""
    now = rows[i].get("gains") or {}
    out = []
    for key in LADDERS:
        here = _num(now.get(key))
        for k in range(i - 1, 0, -1):
            if _is_start(rows[k]) or _raised(rows[k], rows[k - 1]) != key:
                continue
            raised_to = _num((rows[k].get("gains") or {}).get(key))
            if here is not None and raised_to is not None and abs(raised_to - here) <= 1e-6 * max(1.0, abs(here)):
                out.append((key, k))
                break
    return out


def _g(value: float) -> str:
    return f"{value:.4g}"


def limits_from_feedback(
    run: Dict[str, Any],
    marks: Sequence[Dict[str, Any]],
    axis: Optional[str] = None,
    unit: str = "mm",
) -> Dict[str, Any]:
    """Engine options for the next run of ``axis``, from the marks on this one.

    ``run`` is what ``Service.get_run`` returns (``measurements`` with
    ``step``, ``label``, ``gains``, ``metrics``; ``request``). Pure: no
    hardware, no files. Limits only ever tighten what the run allowed.

    Returns ``{run_id, axis, speed_ceiling_hz, options, reasons, notes, blind,
    noise_limit_pct, baseline_noise_pct, preview, step, usable}``:
    ``options`` go into ``TuneRequest.options`` as they are, ``reasons`` is a
    list of ``{option, value, step, text}``, ``notes`` are plain sentences,
    ``step`` is the lowest step marked as a problem, ``usable`` is False
    when the marks give no limit.
    """
    marks = [m for m in marks if isinstance(m, dict)]
    problem = [m for m in marks if m.get("kind") in KINDS and m.get("kind") != "fine"]
    if axis is None:
        axis = (problem[0] if problem else marks[0]).get("axis") if marks else None
    if axis is None:
        axes = _axes(run)
        axis = axes[0] if axes else ""
    rows = steps_of(run, axis)
    by_step = {m["step"]: m for m in rows if _is_step(m.get("step"))}
    mine = {m["step"]: m for m in marks if m.get("axis") == axis and m.get("step") in by_step}
    bad_steps = sorted(s for s, m in mine.items() if m.get("kind") != "fine")
    fine_steps = sorted(s for s, m in mine.items() if m.get("kind") == "fine")
    out: Dict[str, Any] = {
        "run_id": run.get("run_id", ""),
        "axis": axis,
        "speed_ceiling_hz": float(ran_with(run)["speed_gain_max_hz"]),
        "options": {},
        "reasons": [],
        "notes": [],
        "blind": False,
        "noise_limit_pct": None,
        "baseline_noise_pct": None,
        "preview": None,
        "step": bad_steps[0] if bad_steps else None,
        "usable": False,
    }
    if not bad_steps:
        if fine_steps:
            out["notes"].append("No step marked as a problem, no limit set.")
        return out

    # --- Rule A: a ceiling on the gain the marked step raised ----------------
    ceilings: Dict[str, Dict[str, Any]] = {}
    margin = _run_value(run, "margin_ratio")
    for step in bad_steps:
        i = rows.index(by_step[step])
        row = by_step[step]
        if _is_start(row):
            out["notes"].append(
                f"Step {step} is the original gains. Limits cannot go below them."
            )
            continue
        key = _raised(row, rows[i - 1] if i else None)
        if key is not None:
            culprits = [(key, i)]
        else:
            # Verify, notch, feedforward and the like raised no ladder gain:
            # the sound comes from the gains in effect. Take, on each ladder,
            # the last step that raised it and whose gain is still on the drive.
            culprits = _last_raises(rows, i)
            if not culprits:
                out["notes"].append(f"Step {step} raised no loop gain: no gain limit from it.")
                continue
            out["notes"].append(
                f"Step {step} raised no loop gain. Limits taken from the last step that raised each gain: "
                + ", ".join(f"step {rows[k]['step']} ({LADDERS[g][1].lower()})" for g, k in culprits)
                + "."
            )
        for key, k in culprits:
            j = k - 1  # the last earlier step that is not marked as a problem
            while j > 0 and rows[j]["step"] in bad_steps:
                j -= 1
            ceiling = _num((rows[j].get("gains") or {}).get(key))
            here = _num((rows[k].get("gains") or {}).get(key))
            if ceiling is None or here is None:
                continue
            why = f"step {step} marked"
            if k != i:
                why = f"one step below step {rows[k]['step']}, step {step} marked"
            if mine[step].get("severity") == "bad" and margin * here < ceiling:
                ceiling = margin * here
                why = f"{_g(margin)} × step {rows[k]['step']}, step {step} marked bad"
            if key not in ceilings or ceiling < ceilings[key]["value"]:
                ceilings[key] = {"value": ceiling, "step": step, "why": why}
    for key, c in ceilings.items():
        option, name, gain_unit = LADDERS[key]
        cap = _run_value(run, option)
        value = round(c["value"], 3)
        if c["value"] >= cap * (1 - 1e-9):
            # Still sent: the ceiling could change before the re-tune.
            value = round(cap, 3)
            out["notes"].append(
                f"{name}: run limit is {_g(cap)} {gain_unit}."
            )
        out["options"][option] = value
        out["reasons"].append(
            {
                "option": option,
                "value": value,
                "step": c["step"],
                "text": f"{name} max {_g(value)} {gain_unit}, {c['why']}",
            }
        )
    for step in fine_steps:
        if any(step > s for s in bad_steps):
            out["notes"].append(
                f"Step {step} is marked fine, step {bad_steps[0]} before it is marked as a problem. "
                "The earlier step sets the gain limit."
            )
            break

    # --- Rule B: a limit on torque noise at standstill ----------------------
    base_noises = sorted(n for n in (_noise(r) for r in rows if str(r.get("label", "")).startswith("baseline")) if n is not None)
    base = base_noises[len(base_noises) // 2] if base_noises else None
    out["baseline_noise_pct"] = base
    limit: Optional[float] = None
    limit_step = None
    blind_steps: List[int] = []
    unmeasured: List[int] = []
    for step in bad_steps:
        row = by_step[step]
        if _is_start(row):
            continue
        noise = _noise(row)
        if noise is None or base is None or base <= 0:
            unmeasured.append(step)
            continue
        if noise < BLIND_RATIO * base:
            blind_steps.append(step)
            continue
        cand = NOISE_FACTOR * noise
        if limit is None or cand < limit:
            limit, limit_step = cand, step
    if unmeasured:
        out["notes"].append(
            "No torque noise reading for "
            + ("step " if len(unmeasured) == 1 else "steps ")
            + ", ".join(str(s) for s in unmeasured)
            + ": no noise limit."
        )
    if blind_steps:
        out["blind"] = True
        out["notes"].append(
            "Torque noise at rest of step "
            + ", ".join(str(s) for s in blind_steps)
            + " equals the original gains: the marked sound is not in the torque signal. Only the gain limit applies."
        )
    if limit is not None and base:
        fine_noise = [(n, s) for s, n in ((s, _noise(by_step[s])) for s in fine_steps) if n is not None]
        loud_fine = [s for n, s in fine_noise if n > limit]
        if loud_fine:
            # A fine step as loud as one that rang: rest noise cannot tell them apart.
            out["notes"].append(
                f"Step {loud_fine[0]}, marked fine, has more torque noise at rest than "
                f"{_g(NOISE_FACTOR)} × step {limit_step}: no noise limit. Only the gain limit applies."
            )
            limit = None
    if limit is not None and base:
        p_ratio = _run_value(run, "rest_noise_max_ratio")
        p_floor = _run_value(run, "rest_noise_floor_pct")
        p_limit = max(p_ratio * base, p_floor) if p_ratio > 0 else float("inf")
        # An absolute limit (rest_noise_max_pct): it must not move with the
        # next run's baseline. The tuner takes the lower of it and the
        # gate's own limit, so it only ever tightens. Always sent.
        out["options"]["rest_noise_max_pct"] = round(limit, 3)
        out["noise_limit_pct"] = round(limit, 3)
        out["reasons"].append(
            {
                "option": "rest_noise_max_pct",
                "value": round(limit, 3),
                "step": limit_step,
                "text": f"Torque noise at rest max {limit:.2f} %, "
                f"{_g(NOISE_FACTOR)} × step {limit_step}",
            }
        )
        if limit >= p_limit * (1 - 1e-9):
            out["notes"].append(
                f"Torque noise at rest: run limit was {p_limit:.2f} %, below the limit from step {limit_step}."
            )

    out["usable"] = bool(out["options"])
    if out["usable"]:
        out["preview"] = _preview(rows, out, bad_steps, unit)
    return out


def _preview(
    rows: List[Dict[str, Any]], out: Dict[str, Any], bad_steps: Sequence[int], unit: str
) -> Optional[Dict[str, Any]]:
    """The best step of the old run that already meets the new limits."""
    caps = {key: out["options"][opt] for key, (opt, _, _) in LADDERS.items() if opt in out["options"]}
    limit = out["noise_limit_pct"]
    best = None
    for row in rows:
        if _is_start(row) or not _is_step(row.get("step")) or row["step"] in bad_steps or row.get("verdict") not in (None, "stable"):
            continue
        gains = row.get("gains") or {}
        if any((_num(gains.get(k)) or 0.0) > cap * (1 + 1e-6) for k, cap in caps.items()):
            continue
        noise = _noise(row)
        if limit is not None and noise is not None and noise > limit:
            continue
        rms = _num((row.get("metrics") or {}).get("ferr_rms"))
        if rms is None:
            continue
        if best is None or rms < best[0]:
            best = (rms, row)
    final = _num((rows[-1].get("metrics") or {}).get("ferr_rms")) if rows else None
    if best is None:
        return None
    eu = "m°" if unit == "deg" else "µm"
    rms, row = best
    text = f"Estimate {rms * 1000:.1f} {eu} RMS, from step {row['step']}"
    if final is not None:
        text += f" (this run {final * 1000:.2f} {eu})"
    return {
        "step": row["step"],
        "label": row.get("label", ""),
        "ferr_rms": rms,
        "rest_noise_pct": _noise(row),
        "was_ferr_rms": final,
        "text": text,
    }
