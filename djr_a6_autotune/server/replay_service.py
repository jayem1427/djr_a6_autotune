"""Replay of tuning runs recorded on a real mill.

``ReplayService`` puts the journals in ``djr_a6_autotune/replay_data`` behind
the same Service interface the UI talks to, so the Tune, History and Drive
parameters screens show what really happened on a machine: the gains each step
wrote, the engine's verdicts and scores, and the following error of every
measurement move, sample for sample.

What is recorded and what is not
--------------------------------
* Recorded (from the journals, unchanged): gains per step, verdict, score,
  following error RMS and peak, torque peak, the engine's own notes, the
  before and after gains, the drive parameters read before each run.
* Recorded (from the capture files): the following error trace of every move.
  Its spectrum is computed here from that trace, with this app's own
  ``engine.resonance.compute_spectrum``.
* Not recorded: the commanded position and the torque trace of each move, so
  those two channels are empty. The only torque trace is the one the engine
  kept for the Y run that faulted.
* Simulated (inherited from ``DemoService``): everything that is not a tuning
  run. The bus scan, the live readouts and scope, jogging and the limit
  inputs. The journals say nothing about those.

Live replay (issue #16)
-----------------------
The service also plays runs this app recorded on the mill (``events.json`` of a
run folder) at the speed they were recorded, through the normal Tune run view:
``live_replay_*`` below, ``live_replay.py`` for the player, ``/api/replay/live``
in ``app.py``. Those recordings carry no live scope stream, so the simulated
scope is switched off while one is loaded.

The runs were made by the tuner this app was ported from (``a6_auto_tune``
inside LinuxCNC and Probe Basic), not by this app. Nothing moves in a replay.
"""

from __future__ import annotations

import copy
import json
import math
import os
import re
from datetime import datetime
from typing import Any, Dict, Iterator, List, Optional, Tuple

import numpy as np

from ..contracts import AxisSetup, LimitInput, MachineSetup, TuneRequest
from ..engine.config import settings_for
from ..drives.a6ec import PROFILE as A6EC
from ..engine.resonance import compute_spectrum
from ..runlog import GAP, RunLog, item_of, line, param_ref, spaced
from .demo_service import GAIN_KEYS, GAIN_TEXT, DemoService
from .live_replay import LivePlayer, PlayerThread, RecordedSession, bundled_folders

DATA_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "replay_data", "lemontart_mill"))
INTERFACE = "replay://lemontart-mill"
MACHINE = "Lemontart mill"

# The run each axis replays when a tune is started on the Tune screen.
LIVE_RUNS = {"X": "20261127_233356_X", "Y": "20261127_233216_Y", "Z": "20261127_234614_Z"}

# Things the mill's owner wrote down about a run that its journal cannot know.
RUN_NOTES = {
    "20261127_234614_Z": "Audible noise at the new gains, above the 500 Hz limit of a 1 kHz capture. "
                         "Z set back to 26 Hz and 50 rad/s by hand.",
}

STATUS = {"improved": "improved", "no-change": "no_change", "reverted": "reverted", "failed": "failed",
          "cancelled": "cancelled", "dry-run": "dry_run", "margin-limited": "margin_limited"}

# Measurement label prefix -> the phase the UI files it under.
LABEL_PHASE = (("warmup", "baseline"), ("baseline", "baseline"), ("rescue", "rescue"), ("speed", "speed"),
               ("pos", "position"), ("integral", "integral"), ("ff", "feedforward"), ("verify", "verify"))

VERIFY_TEXT = {
    "verify": "final gains, then 1 s at rest",
    "verify_backoff": "unstable, speed gain and Kp reduced",
    "verify_best": "best stable step",
    "verify_baseline": "original gains",
}

# The recorded engine's sentences -> this app's log fields.
_REWORD = [(re.compile(p), t) for p, t in (
    (r"^stimulus direction (\S+) mm$", r"test move \1 mm"),
    (r"^(\d+) SDO reads failed.*$", r"\1 parameters unreadable, excluded from writes"),
    (r"^baseline preset saved: (.*)$", r"backup saved  \1"),
    (r"^speed gain capped at (\S+) Hz \((\S+) x (C01\.03) torque filter (\S+) Hz\)$", r"cap \1 Hz  \2 × torque filter \3 \4 Hz"),
    (r"^speed ladder from (\S+) Hz, cap (\S+) Hz$", r"start \1 Hz  cap \2 Hz"),
    (r"^position ladder from (\S+) rad/s toward ~(\S+) \(cap (\S+)\)$", r"start \1 rad/s  target \2 rad/s  cap \3 rad/s"),
    (r"^integral tighten from (\S+) ms toward (\S+) ms.*$", r"start \1 ms  floor \2 ms"),
    (r"^torque FF (\S+)% \(search (\S+)-(\S+)%\)$", r"torque FF  start \1 %  range \2 to \3 %"),
    (r"^reached (cap|floor)$", r"\1 reached"),
    (r"^already at/above cap.*$", "at the cap, skipped"),
    (r"^already at/below floor$", "at the floor, skipped"),
    (r"^best already ([\d.]+)% better than baseline \(≥([\d.]+)%\).*$", r"skipped  score -\1 %  limit -\2 %"),
    (r"^baseline unstable \((.*)\) — rescue before ladder$", r"baseline unstable, reducing gains  \1"),
    (r"^speed gain (\S+) -> (\S+) Hz \(attempt (\d+)\)$", r"speed gain \1 → \2 Hz, attempt \3"),
    (r"^baseline stabilized$", "baseline stable"),
    (r"^trying 3rd notch at (\S+) Hz \(width (\S+)%, depth (\S+)%\)$", r"notch 3 at \1 Hz  width \2 %  depth \3 %"),
    (r"^notch did not help.*$", "notch removed, no effect"),
    (r"^final tune unstable on verify \((.*)\) — backing off speed & position by (\S+)x$", r"final gains unstable  \1  speed gain and Kp × \2"),
    (r"^verify unstable \((.*)\); backoff failed \((.*)\) — restoring best stable step \((.*)% better than baseline\)$",
     r"final gains unstable  restoring the best stable step  score -\3 %"),
    (r"^still unstable after backoff and no salvageable best step.*$", "unstable after back-off"),
    (r"^still unstable after backoff.*$", "unstable after back-off"),
    (r"^restoring baseline values for touched keys$", "restoring original gains"),
    (r"^baseline restored$", "original gains restored"),
    (r"^verify failed but best only improved (\S+)% \(need ≥(\S+)%\).*$", r"best stable step -\1 %  limit -\2 %  not kept"),
    (r"^best step failed its re-check: (.*)$", r"best step unstable on re-check  \1"),
    (r"^drive torque limit 0x6072 = (\S+)% -> guard (\S+)%$", r"0x6072 torque limit \1 %  guard \2 %"),
    (r"^6065 set to (\S+) mm for tuning \(was ([\d.]{1,5})\d*\).*$", r"0x6065  \2 → \1 mm  until the end of the run"),
    (r"^6065 restored to (\S+) production window$", r"0x6065  restored  \1 mm"),
    (r"^baseline spread (\S+)% over (\d+) runs -> .* >= (\S+)%$", r"spread \1 % over \2 moves  improvement limit \3 %"),
    (r"^(\w+): rest FERR rms (\S+) um, torque rms (\S+)%(?: \(about mean (\S+)%\))?$",
     lambda m: line(item_of(m[1]), f"following error {m[2]} µm RMS", f"torque {m[3]} % RMS", f"mean {m[4]} %" if m[4] else "")),
    (r"^OneClickError: machine fault during '([\w.]+)' \((.*)\).*$", lambda m: f"machine fault during {item_of(m[1])}  {m[2]}"),
    (r"^score improved (\S+)%$", r"score -\1 %"),
    (r"^no meaningful improvement found beyond the baseline$", "no step above the improvement limit"),
    (r"^verify/backoff failed but best stable step kept \((\S+)% better than baseline\)$", r"final check unstable, best stable step kept  score -\1 %"),
    (r"^baseline was unstable; final tune is stable$", "baseline unstable, final gains stable"),
    (r"^verify stayed unstable after backoff — baseline restored$", "final check unstable after back-off, original gains restored"),
    (r"^final tune saved as preset (.*)$", r"backup saved  \1"),
)]


def _reworded(message: str) -> str:
    for pattern, text in _REWORD:
        if pattern.match(message):
            return spaced(pattern.sub(text, message))
    return spaced(message).replace(" — ", GAP)


_CODE = re.compile(r"^C\d\d\.[0-9A-F]{2}$")


def _schema_key(pd: Any) -> str:
    head = pd.label.split(" ", 1)[0]
    return head if _CODE.match(head) else pd.key


def a6_schema() -> List[Dict[str, Any]]:
    """The A6-EC profile's own parameter list, in the shape the Params screen reads."""
    out = []
    for pd in A6EC.params:
        head, _, rest = pd.label.partition(" ")
        label = rest if _CODE.match(head) and rest else pd.label
        out.append({
            "key": _schema_key(pd), "name": pd.key, "label": label[:1].upper() + label[1:], "unit": pd.unit,
            "min": pd.min, "max": pd.max, "group": pd.group, "writable": bool(pd.writable), "help": pd.help,
        })
    return out


def _read_capture(path: str) -> np.ndarray:
    """One capture file: a comment line, a header line, then one sample per line."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            rows = [ln.split(",")[0] for ln in fh if ln[:1] in "-+.0123456789"]
        return np.asarray([float(r) for r in rows if r.strip()], dtype=float)
    except (OSError, ValueError):
        return np.zeros(0)


def _thin(values: np.ndarray, step: int, nd: int = 6) -> List[float]:
    return [round(float(v), nd) for v in np.nan_to_num(values[::step])]


def _spectrum(samples: np.ndarray, fs_hz: float) -> Dict[str, List[float]]:
    """Same thinning as service.measurement_event: keep the peak of each group."""
    if samples.size < 64:
        return {"freq_hz": [], "amp": []}
    freqs, mag = compute_spectrum(samples, fs_hz=fs_hz)
    freqs, mag = np.asarray(freqs, dtype=float), np.asarray(mag, dtype=float)
    group = max(1, int(math.ceil(freqs.size / 1000.0)))
    usable = (freqs.size // group) * group
    if not usable:
        return {"freq_hz": [], "amp": []}
    f2, m2 = freqs[:usable].reshape(-1, group), mag[:usable].reshape(-1, group)
    pick = np.argmax(m2, axis=1)
    rows = np.arange(f2.shape[0])
    return {"freq_hz": [round(float(v), 3) for v in f2[rows, pick]],
            "amp": [float(f"{v:.6g}") for v in m2[rows, pick]]}


def _phase_of(label: str, fallback: str) -> str:
    for prefix, phase in LABEL_PHASE:
        if label.startswith(prefix):
            return phase
    return fallback


def _gains(values: Dict[str, Any]) -> Dict[str, float]:
    """Journal gain names -> the names the UI labels. The notch only when one is set."""
    out = {k: round(float(values[k]), 3) for k in GAIN_TEXT if values.get(k) is not None}
    notch = values.get("notch3_freq_hz")
    if notch is not None and float(notch) < 7999.0:
        out["notch3_hz"] = round(float(notch), 1)
    return out


class RecordedRun:
    """One journal folder: one axis, one campaign."""

    def __init__(self, folder: str):
        self.dir = folder
        self.name = os.path.basename(folder)
        with open(os.path.join(folder, "journal.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.axis: str = data.get("axis", self.name.rsplit("_", 1)[-1])
        self.engine: str = str(data.get("engine", ""))
        self.events: List[Dict[str, Any]] = data.get("events", [])
        self.started = datetime.strptime(self.name[:15], "%Y%m%d_%H%M%S")
        self.run_id = self.started.strftime("%Y%m%d-%H%M%S") + "-" + self.axis
        self.config: Dict[str, Any] = next(
            (e["data"]["config"] for e in self.events if e.get("kind") == "config"), {})
        self.result: Dict[str, Any] = next(
            (e.get("data", {}) for e in reversed(self.events) if e.get("kind") == "result"), {})
        raw = next((e["message"].rsplit(":", 1)[-1].strip() for e in reversed(self.events)
                    if e.get("kind") == "result"), "failed")
        self.status = STATUS.get(raw, raw.replace("-", "_"))
        self.baseline: Dict[str, float] = next(
            (e["data"]["values"] for e in self.events if e.get("kind") == "params"), {})
        self.backup_name: str = next(
            (e["message"].rsplit(":", 1)[-1].strip() for e in self.events if e.get("kind") == "backup"), "")
        self.position: Optional[float] = next(
            (e["data"].get("position") for e in self.events if e.get("kind") == "machine"), None)
        self.duration = float(self.events[-1]["t"]) if self.events else 0.0
        self.moves = sum(1 for e in self.events if e.get("kind") == "measurement")

    @property
    def source(self) -> str:
        return f"a6_auto_tune v{self.engine} in Probe Basic, {self.started:%Y-%m-%d %H:%M}"

    # -- journal -> UI events ------------------------------------------------

    def _measurement(self, entry: Dict[str, Any], label: str, csv_name: str,
                     torque: Optional[List[float]] = None, fault: str = "") -> Dict[str, Any]:
        data = entry.get("data", {})
        fft = data.get("fft") or {}
        meta = data.get("meta") or {}
        msg = entry.get("message", "")
        fs = float(fft.get("fs_hz") or meta.get("fs_hz") or 1000.0)
        ferr = _read_capture(os.path.join(self.dir, csv_name)) if csv_name else np.zeros(0)
        step = max(1, int(math.ceil(ferr.size / 2000.0)))

        why = fault
        if not why and "UNSTABLE" in msg:
            m = re.search(r"\[(.*)\]\s*$", msg)
            why = m.group(1) if m else "unstable"
        if not why:
            verdict = "stable"
        elif fault or meta.get("aborted"):
            verdict = "fault"
        elif all(r.strip().startswith("HF energy") for r in why.split(";") if r.strip()):
            verdict = "hf"
        else:
            verdict = "ringing"

        metrics: Dict[str, float] = {}
        if ferr.size:
            metrics["ferr_rms"] = float(fft.get("rms", np.sqrt(np.mean(ferr ** 2))))
            metrics["ferr_peak"] = float(fft.get("peak_abs", np.max(np.abs(ferr))))
        m = re.search(r"score=([0-9.]+)", msg)
        if m:
            metrics["score"] = float(m.group(1))
        elif ferr.size:
            metrics["score"] = metrics["ferr_peak"] + 2 * metrics["ferr_rms"]
        m = re.search(r"tq=([0-9.]+)%", msg)
        if m:
            metrics["torque_peak_pct"] = float(m.group(1))
        elif torque:
            metrics["torque_peak_pct"] = float(np.max(np.abs(torque)))
        if fft.get("ms") is not None:
            metrics["ms"] = float(fft["ms"])

        peaks = fft.get("peaks") or []
        tq = np.asarray(torque or [], dtype=float)
        number = re.match(r"(\d+)_", csv_name or "")
        return {
            "type": "tune.measurement", "axis": self.axis, "label": label, "verdict": verdict, "why": why,
            "step": int(number.group(1)) if number else None,  # the number of its capture file
            "gains": _gains(data.get("gains") or {}),
            "metrics": {k: round(v, 6) for k, v in metrics.items()},
            "resonance": ({"freq_hz": round(float(peaks[0]["freq_hz"]), 1),
                           "prominence": round(float(peaks[0]["prominence"]), 1)} if peaks else None),
            # cmd and torque were not recorded (see the module docstring)
            "trace": {"dt": step / fs, "cmd": [], "ferr": _thin(ferr, step), "torque_pct": _thin(tq, step, 2)},
            "spectrum": _spectrum(ferr, fs),
        }

    def summary(self, measurements: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Per-axis block of ``tune.finished``. Metrics need the measurements."""
        res = self.result
        before = {"gains": _gains(res.get("baseline_values") or self.baseline), "metrics": {}}
        after = {"gains": _gains(res.get("final_values") or res.get("baseline_values") or self.baseline),
                 "metrics": {}}
        if measurements:
            base = [m for m in measurements if m["label"].startswith("baseline") and m["metrics"].get("score")]
            target = res.get("baseline_score")
            if base:
                pick = min(base, key=lambda m: abs(m["metrics"]["score"] - target)) if target else base[-1]
                before["metrics"] = dict(pick["metrics"])
            after["metrics"] = dict(before["metrics"])
            if self.status in ("improved", "no_change", "margin_limited"):
                final = [m for m in measurements if m["label"].startswith("verify") and m["verdict"] == "stable"]
                if final:
                    after["metrics"] = dict(final[-1]["metrics"])
        reason = _reworded(str(res.get("reason") or "").strip())
        notes = [reason.replace(GAP, ", ")] if reason else []
        if self.name in RUN_NOTES:
            notes.append(RUN_NOTES[self.name])
        notes.append(f"Recorded on the {MACHINE} by {self.source}")
        return {"before": before, "after": after, "notes": notes, "status": self.status, "backup_before": None}

    def plan(self, with_captures: bool = True) -> Iterator[Dict[str, Any]]:
        """The run as UI events, in order. Each carries the journal's own ``t``."""
        axis = self.axis
        files = sorted(f for f in os.listdir(self.dir) if f.endswith(".csv")) if with_captures else []
        used = 0
        seen_labels: Dict[str, int] = {}
        phase = "preflight"
        last_write = ""
        steps: Dict[str, int] = {}
        max_steps = int(self.config.get("max_steps_per_phase") or 0)
        repeats = int(self.config.get("baseline_repeats") or 1)

        def progress(ph: str, message: str, step: int = 0, of: int = 0, t: float = 0.0) -> Dict[str, Any]:
            return {"type": "tune.progress", "axis": axis, "phase": ph, "message": message,
                    "step": step, "of": of, "t": t}

        out: List[Dict[str, Any]] = []
        slave = sorted(LIVE_RUNS).index(axis) if axis in LIVE_RUNS else 0
        now = 0.0
        gains = dict(self.baseline)

        def param(key: str) -> Tuple[str, str]:
            pd = A6EC.param_by_key[key]
            return param_ref(pd.label, pd.index, pd.sub), pd.unit

        log = RunLog(axis, lambda level, text: out.append({"type": "log", "level": level, "message": text, "t": now}),
                     slave, param)

        def said() -> List[Dict[str, Any]]:
            lines, out[:] = list(out), []
            return lines

        def next_csv() -> str:
            nonlocal used
            name = files[used] if used < len(files) else ""
            used += 1
            return name

        def unique(label: str) -> str:
            n = seen_labels[label] = seen_labels.get(label, 0) + 1
            return label if n == 1 else f"{label}_{n}"

        yield {"type": "log", "level": "info", "message": line(axis, "replay", self.source, "no motion"), "t": 0.0}
        for entry in self.events:
            kind, jphase, msg, t = entry.get("kind"), entry.get("phase"), entry.get("message", ""), entry.get("t", 0.0)
            data = entry.get("data") or {}
            now = t
            if kind in ("config", "params"):
                continue
            if kind == "write":
                values = {k: float(v) for k, v in re.findall(r"(\w+)=([-0-9.]+\d)", msg)}
                log.entry(dict(entry, data={"values": values, "before": dict(gains)}))
                yield from said()
                for key, value in values.items():
                    if key in GAIN_TEXT:
                        name, unit = GAIN_TEXT[key]
                        old = gains.get(key)
                        last_write = f"{name} {'' if old is None else f'{old:.5g} → '}{value:.5g} {unit}"
                gains.update(values)
                continue
            if kind == "measurement":
                raw = msg.split(":", 1)[0].strip()
                ph = _phase_of(raw, phase)
                steps[ph] = steps.get(ph, 0) + 1
                if raw.startswith("warmup"):
                    text, of = "warm-up, not scored", 0
                elif ph == "baseline":
                    text, of = f"move {steps[ph] - (1 if 'warmup_1' in seen_labels else 0)} of {repeats}", repeats
                elif ph == "verify":
                    text, of = VERIFY_TEXT.get(raw, "final gains"), 0
                elif ph == "rescue":
                    text, of = last_write or "baseline unstable, reducing gains", 0
                else:
                    text, of = last_write or item_of(raw), max_steps
                phase = ph
                yield progress(ph, text, steps[ph], of, t)
                event = self._measurement(entry, unique(raw), next_csv())
                yield dict(event, t=t)
                log.measured(event, item_of(raw))
                yield from said()
                continue
            if kind == "fault" and data.get("meta"):
                raw = msg.rsplit(" ", 1)[-1]
                ph = _phase_of(raw, phase)
                phase = ph
                yield progress(ph, last_write or item_of(raw), steps.get(ph, 0) + 1, max_steps, t)
                meta = data["meta"]
                event = self._measurement({"message": msg, "data": {"gains": {}, "meta": meta}}, unique(raw + "_FAULT"),
                                          next_csv(), torque=meta.get("torque_pct"),
                                          fault=str(meta.get("abort_reason") or "machine fault"))
                yield dict(event, t=t)
                log.measured(event, item_of(raw))
                log.flush("rejected")
                yield from said()
                continue
            text = _reworded(msg)
            if jphase in ("speed", "position", "integral", "feedforward", "rescue", "verify") \
                    and kind in ("start", "skip") and jphase != phase:
                phase = jphase
                yield progress(jphase, text.replace("  ", ", "), 0, 0, t)
            if kind == "result":
                reason = _reworded(str(data.get("reason") or ""))
                yield progress("finalize", reason or self.status.replace("_", " "), 1, 1, t)
                text = line(self.status.replace("_", " "), reason)
            log.entry(dict(entry, message=text))
            yield from said()


def load_runs(data_dir: str = DATA_DIR) -> List[RecordedRun]:
    out = []
    for name in sorted(os.listdir(data_dir)):
        if os.path.isfile(os.path.join(data_dir, name, "journal.json")):
            out.append(RecordedRun(os.path.join(data_dir, name)))
    return out


class ReplayService(DemoService):
    """DemoService with the tuning runs, history and drive parameters taken from recordings."""

    is_replay = True

    def __init__(self, step_s: float = 0.55, data_dir: str = DATA_DIR, run_dirs: Optional[List[str]] = None,
                 speed: float = 1.0, **kw: Any):
        self._recorded = {r.name: r for r in load_runs(data_dir)}
        self._live = {axis: self._recorded[name] for axis, name in LIVE_RUNS.items() if name in self._recorded}
        if not self._live:
            raise RuntimeError(f"No recorded runs in {data_dir}")
        self._replay_schema = a6_schema()
        # START live replay (issue #16): run folders played at recorded speed
        sessions = [RecordedSession(f) for f in (run_dirs if run_dirs else bundled_folders())]
        self._sessions: Dict[str, RecordedSession] = {s.run_id: s for s in sessions}
        self._player = LivePlayer(speed=speed)
        self._live_record: Optional[Dict[str, Any]] = None
        # END live replay
        super().__init__(step_s=step_s, **kw)
        self._player_thread = PlayerThread(self._player, self._send_recorded)
        if run_dirs:  # a run asked for on the command line stands ready at 0:00, paused
            self.live_replay_load(sessions[0].run_id)

    def close(self) -> None:
        super().close()
        self._player_thread.close()

    # -- the machine the recordings came from --------------------------------

    def _default_setup(self) -> MachineSetup:
        axes = []
        for slave, (name, run) in enumerate(sorted(self._live.items())):
            stim = run.config.get("stimulus") or {}
            stroke = float(stim.get("stroke", 10.0))
            limit = {"X": LimitInput(4, True, "both", "X end stops"),
                     "Y": LimitInput(0, True, "both", "Y end stops", source_slave=0)}.get(name)
            axes.append(AxisSetup(
                name=name, slave=slave, unit="mm", counts_per_unit=13107.2, direction=1,
                travel_neg=2.0, travel_pos=stroke + 5.0, max_vel=166.7 if name == "Z" else 500.0,
                max_accel=6865.0, max_jerk=30000.0, vertical=name == "Z",
                limit_inputs=[limit] if limit else [], ferr_trip=0.5,
                stimulus={"stroke": stroke, "feed": float(stim.get("feed", 3000.0)),
                          "cycles": int(stim.get("cycles", 3))},
            ))
        return MachineSetup(name=MACHINE, interface=INTERFACE, cycle_us=1000, axes=axes, source="manual")

    def _interface_list(self) -> List[Dict[str, Any]]:
        return [{"name": INTERFACE, "is_sim": True, "mac": "",
                 "description": "Replay: runs recorded on a mill, no motion"}]

    def _start_positions(self) -> Dict[str, float]:
        return {a: float(r.position or 0.0) for a, r in self._live.items()}

    def _schema(self) -> List[Dict[str, Any]]:
        return self._replay_schema

    def _status_extra(self) -> Dict[str, Any]:
        return {"replay": True, "replay_player": self._player.view()}

    def _scope(self) -> Optional[Dict[str, Any]]:
        # A recorded run has no live scope stream: a simulated one next to it would pass for measured.
        if self._player.session is not None:
            return None
        return super()._scope()

    def _estimate_moves(self, req: TuneRequest) -> int:
        return sum(self._live[a].moves for a in req.axes if a in self._live)

    def scan(self, interface: str, power_outputs: Any = None) -> List[Dict[str, Any]]:
        slaves = super().scan(interface)
        return slaves[: len(self._live)]

    def linuxcnc_configs(self) -> List[Dict[str, str]]:
        return []

    # -- drive parameters: what each drive held before its November run --------

    def _default_params(self, axis: str) -> Dict[str, float]:
        run = self._live.get(axis)
        if run is None:
            return super()._default_params(axis)
        return {s["key"]: float(run.baseline[s["name"]]) for s in self._replay_schema if s["name"] in run.baseline}

    def _schema_for(self, axis: str) -> List[Dict[str, Any]]:
        have = self._params.get(axis, {})
        return [s for s in self._replay_schema if s["key"] in have]

    def read_params(self, axis: str) -> Dict[str, Any]:
        with self._lock:
            self._axis(axis)
            return {"params": dict(self._params[axis]), "schema": copy.deepcopy(self._schema_for(axis))}

    def _seed_params(self) -> None:
        for a in self._setup.axes:
            run = self._live[a.name]
            self._params[a.name] = self._default_params(a.name)
            self._backups[a.name] = [{
                "id": run.backup_name or f"{a.name}-recorded", "created": run.started.isoformat(),
                "label": "Before the recorded run", "params": dict(self._params[a.name]),
            }]

    # -- tuning ----------------------------------------------------------------

    def start_tune(self, req: TuneRequest) -> str:
        if self._player.session is not None and not self._player.ended:
            raise RuntimeError(f"Recorded run {self._player.session.run_id} is loaded. Play it to the end first.")
        missing = [a for a in req.axes if a not in self._live]
        if missing:
            raise RuntimeError(f"No recorded run for {', '.join(missing)}")
        if req.mode != "sequential" and len(req.axes) > 1:
            raise RuntimeError("The recorded runs are one axis at a time. Set Order to one at a time.")
        return super().start_tune(req)

    def _axis_plan(self, axis: str, req: TuneRequest, summary: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
        run = self._live[axis]
        measurements = []
        for ev in run.plan():
            ev.pop("t", None)  # live events are stamped as they are sent
            if ev["type"] == "tune.measurement":
                measurements.append(ev)
            yield ev
        block = run.summary(measurements)
        block["backup_before"] = None if req.dry_run else self._run_backups.get(axis)
        if req.dry_run:
            block["notes"].append("dry run, nothing written")
        summary[axis] = block

    def test_move(self, axes: List[str]) -> Dict[str, Any]:
        """The last recorded move of each axis's run at the gains the drive holds now."""
        super().test_move(axes)  # same checks and timing; its synthetic result is dropped
        out = []
        for name in axes:
            run = self._live[name]
            tuned = abs(self._gains_of(name)["speed_gain_hz"] - float(run.baseline.get("speed_gain_hz", 0))) > 1e-6
            want = "verify" if tuned else "baseline"
            picked = [e for e in run.plan() if e["type"] == "tune.measurement" and e["label"].startswith(want)]
            if picked:
                out.append(dict(picked[-1], label="test_move"))
        return {"measurements": out}

    def compare(self, axis: str, candidates: List[str], repeats: int = 3) -> Dict[str, Any]:
        raise RuntimeError("No comparison in the recording. Compare runs on the simulator or a connected machine.")

    def head_to_head(self, axis: str, contenders: Any, repeats: int = 3) -> Dict[str, Any]:
        raise RuntimeError("No engine compare in the recording. It runs on the simulator or a connected machine.")

    # -- history: every recorded run -----------------------------------------------

    def _seed_runs(self) -> None:
        for run in self._recorded.values():
            request = {"axes": [run.axis], "mode": "sequential", "profile": run.config.get("profile", "balanced"),
                       "dry_run": bool(run.config.get("dry_run")), "options": {}}
            ceiling = settings_for({}, request["profile"])["speed_gain_max_hz"]  # recorded before 2026-12-27
            self._runs.append({
                "run_id": run.run_id, "started": run.started.isoformat(),
                "finished": datetime.fromtimestamp(run.started.timestamp() + run.duration).replace(microsecond=0).isoformat(),
                "status": run.status, "axes": [run.axis], "mode": "sequential", "speed_ceiling_hz": ceiling,
                "dry_run": request["dry_run"], "request": request, "summary": {run.axis: run.summary()},
                "machine": f"{MACHINE}, recorded by a6_auto_tune v{run.engine}", "interface": INTERFACE,
                "_seed": run.name, "events": [], "measurements": [],
            })

    def _materialise_seed(self, run: Dict[str, Any]) -> None:
        rec = self._recorded[run["_seed"]]
        events = [dict(ev, run_id=run["run_id"]) for ev in rec.plan()]
        measurements = [e for e in events if e["type"] == "tune.measurement"]
        summary = {rec.axis: rec.summary(measurements)}
        events.append({"type": "tune.finished", "run_id": run["run_id"], "status": rec.status,
                       "summary": summary, "t": rec.duration})
        run.update(summary=summary, events=events, measurements=measurements, _seed=None)


    # -- live replay (issue #16) ------------------------------------------------

    def live_replay_runs(self) -> Dict[str, Any]:
        return {"runs": [s.info() for s in self._sessions.values()], "player": self._player.view()}

    def live_replay_load(self, run_id: str) -> Dict[str, Any]:
        session = self._sessions.get(run_id)
        if session is None:
            raise KeyError(f"No recorded run {run_id}")
        with self._lock:
            if self._tune["running"] and (self._player.session is None or self._player.ended):
                raise RuntimeError("A tune run is in progress")
        return self._player_thread.control(lambda: self._player.load(session))

    def live_replay_play(self) -> Dict[str, Any]:
        return self._player_thread.control(self._player.play)

    def live_replay_pause(self) -> Dict[str, Any]:
        return self._player_thread.control(self._player.pause)

    def live_replay_seek(self, t: float) -> Dict[str, Any]:
        return self._player_thread.control(lambda: self._player.seek(t))

    def live_replay_speed(self, speed: float) -> Dict[str, Any]:
        return self._player_thread.control(lambda: self._player.set_speed(speed))

    def stop(self) -> None:
        if self._player.session is not None:
            self._player_thread.control(self._player.pause)
        super().stop()

    def cancel_tune(self) -> None:
        """Cancel during a recorded run shows the rest of it at once: nothing is made up."""
        if self._player.session is not None and not self._player.ended:
            self._player_thread.control(lambda: self._player.seek(self._player.duration))
            return
        super().cancel_tune()

    def _send_recorded(self, rt: float, ev: Dict[str, Any]) -> None:
        """One recorded event out to the page, stamped with this service's clock and the run clock."""
        out = dict(ev, t=self._now(), run_t=rt)
        session = self._player.session
        kind = out["type"]
        with self._lock:
            if kind == "tune.started" and session is not None:
                self._runs[:] = [r for r in self._runs if r["run_id"] != session.run_id]
                self._live_record = {
                    "run_id": session.run_id, "started": session.run.get("started", ""), "status": "running",
                    "axes": list(session.axes), "mode": session.mode, "dry_run": session.dry_run,
                    "request": out.get("request") or {}, "summary": {}, "parent_run": "",
                    "machine": f"{session.run.get('machine') or MACHINE}, live replay",
                    "interface": session.run.get("interface", ""), "events": [], "measurements": [],
                }
                self._runs.append(self._live_record)
                axes = session.axes
                self._tune = {"running": True, "run_id": session.run_id, "phase": "preflight",
                              "axis": "+".join(axes) if session.mode == "interpolation" else (axes[0] if axes else "")}
            elif kind == "tune.progress" and self._tune["running"]:
                self._tune.update(phase=out.get("phase", ""), axis=out.get("axis", ""))
            elif kind == "tune.finished":
                self._tune = {"running": False, "run_id": "", "phase": "", "axis": ""}
            rec = self._live_record
            if rec is not None:
                rec["events"].append(out)
                if kind == "tune.measurement":
                    rec["measurements"].append(out)
                if kind == "tune.finished" and session is not None:
                    rec.update(session.record())
                    rec["status"] = out.get("status", rec.get("status"))
                    rec["summary"] = out.get("summary", rec.get("summary", {}))
        self._emit(out)
