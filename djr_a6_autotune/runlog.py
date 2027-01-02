"""The event log's line format, for the service, the demo, the replay and the CLI.

One line per event. Fields are two spaces apart and in a fixed order::

    <axis>  <item>  <state>  <values with units>

    X  write  drive 0  C01.00 0x2001:01  187.2 → 224.6 rad/s
    X  Kp 224.6 rad/s  accepted  peak 4.81 µm  RMS 1.08 µm  score 6.98  stable  49.5 Hz  trq 18 %

``RunLog`` turns one axis' tuning run into these lines. A measured move is held
until the engine's next journal entry, which says what came of it, so a step is
one line and not three.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, Optional, Tuple

GAP = "  "

Param = Tuple[str, str]  # ("C01.00 0x2001:01", "rad/s")

#: Measurement label -> item. Kp is the position loop gain, Ti the speed integral time.
_ITEMS = [
    (r"^warmup_(\d+)$", "warm-up {0}"),
    (r"^baseline_warmup$", "warm-up"),
    (r"^baseline(?:_(\d+))?$", "baseline {0}"),
    (r"^(?:speed|spd)_margin_([\d.]+)hz$", "speed gain {0} Hz (margin)"),
    (r"^(?:speed|spd)_([\d.]+)hz_notched$", "speed gain {0} Hz + notch"),
    (r"^(?:speed|spd)_([\d.]+)hz$", "speed gain {0} Hz"),
    (r"^pos_margin_([\d.]+)rads$", "Kp {0} rad/s (margin)"),
    (r"^pos_([\d.]+)rads$", "Kp {0} rad/s"),
    (r"^integral_([\d.]+)ms$", "Ti {0} ms"),
    (r"^sff_filter_([\d.]+)hz$", "speed FF filter {0} Hz"),
    (r"^sff_([\d.]+)pct$", "speed FF {0} %"),
    (r"^ff_([\d.]+)pct$", "torque FF {0} %"),
    (r"^rescue_notch_(\d+)$", "original gains + notch {0}"),
    (r"^rescue_soften_(\d+)$", "reduced gains {0}"),
    (r"^verify_pos([+-][\d.]+)$", "verify at {0}"),
    (r"^verify_baseline$", "verify, original gains"),
    (r"^verify_backoff$", "verify, backed off"),
    (r"^verify_best$", "verify, best step"),
    (r"^inertia_([\d.]+)pct$", "inertia ratio {0} %"),
]

#: Gain key -> its name in a line of text.
GAIN_NAME = {"speed_gain_hz": "speed gain", "pos_gain_rad_s": "Kp", "integral_ms": "Ti", "torque_ff_pct": "torque FF",
             "speed_ff_pct": "speed FF", "speed_ff_filter_hz": "speed FF filter"}
VERDICT = {"stable": "stable", "ringing": "ringing", "hf": "HF noise", "fault": "fault"}
_ACCEPT = {"accept", "reduce", "notch-ok", "clean"}
_REJECT = {"stall", "backoff", "overshoot", "noise", "flagged"}
#: Entries that repeat a measurement, or that hold data and not an event.
_SILENT = {"config", "params", "measurement", "warmup", "unstable", "position", "best-check",
           "baseline-check", "preset-check", "machine"}
_LEVEL = {"CRITICAL": "error", "exception": "error", "fault": "error", "warning": "warn", "revert": "warn",
          "stopped": "warn", "best-rejected": "warn", "no-salvage": "warn", "keep-best": "warn"}
_PHASE = {"speed": "speed gain", "position": "position gain", "speed_ff": "speed FF", "sweep": "travel check",
          "measure": "move", "rest": "at rest", "finalize": "end", "error": "run"}


def line(*fields: Any) -> str:
    """Fields of one log line, empty ones left out."""
    return GAP.join(str(f) for f in fields if f not in (None, ""))


#: Where a stop came from -> its field in the stop's log line (issue #25). The
#: page sends ``button`` or ``esc``; the server adds ``cli``/``mcp`` from the
#: X-DJR-Client header and ``page`` for a page that sent no source (one loaded
#: before this field existed); the service itself passes ``quit`` and
#: ``disconnect``. The core's stop reason stays "user stop" whatever the source.
STOP_SOURCES = {
    "button": "STOP key",
    "esc": "Esc key",
    "quit": "Quit",
    "cli": "CLI",
    "mcp": "MCP",
    "page": "page, no source",
    "unlabelled": "request, no client label",
    "disconnect": "disconnect",
    "shutdown": "app closing",
}


def stop_source(source: Any) -> str:
    """``esc`` -> ``Esc key``; empty -> ``source not given``."""
    key = str(source or "").strip().lower()
    return STOP_SOURCES.get(key, "source not given" if not key else f"source {key[:32]}")


def item_of(label: str) -> str:
    """``pos_224.6rads`` -> ``Kp 224.6 rad/s``."""
    for pattern, text in _ITEMS:
        found = re.match(pattern, label, re.I)
        if found:
            return text.format(*(g or "" for g in found.groups())).strip()
    return label.replace("_", " ")


def small(unit: str) -> str:
    """Following error is shown in thousandths of the axis unit."""
    return "m°" if unit == "deg" else "µm"


def spaced(text: str) -> str:
    """``12%`` -> ``12 %``, and an instability reason without its FFT internals."""
    text = re.sub(r" \(mag [^,)]*, x([\d.]+) floor[^)]*\)", r" ×\1 floor", text)
    return re.sub(r"(?<=\d)%", " %", text).replace("FERR", "following error").replace(" rms", " RMS").replace("; ", GAP)


def measured_line(axis: str, m: Dict[str, Any], state: str, why: str = "", unit: str = "mm", item: str = "") -> str:
    """The line of one measured move, from its ``tune.measurement`` event."""
    x = m.get("metrics") or {}
    eu, k = small(unit), 1000.0

    def num(name: str, text: str, digits: int, of: str = "", scale: float = 1.0, sign: str = "") -> str:
        v = x.get(name)
        return "" if v is None else f"{text} {v * scale:{sign}.{digits}f}{' ' + of if of else ''}"

    label = str(m.get("label") or "")
    peak = (m.get("resonance") or {}).get("freq_hz")
    verdict = str(m.get("verdict") or "stable")
    bad = verdict != "stable"
    return line(
        axis, item or item_of(label), state,
        num("ferr_peak", "peak", 2, eu, k), num("ferr_rms", "RMS", 2, eu, k), num("score", "score", 2, "", k),
        VERDICT.get(verdict, verdict),
        "" if peak is None else f"{peak:.1f} Hz",
        num("torque_peak_pct", "trq", 0, "%"),
        *((num("cruise_lag", "lag", 1, eu, k, "+"), num("overshoot", "overshoot", 1, eu, k)) if label.startswith("sff") else ()),
        num("racking_peak", "racking", 1, eu, k),
        spaced(str(m.get("why") or "")) if bad else "",
        spaced(why),
    )


def write_line(axis: str, slave: Any, code: str, old: Optional[float], new: float, unit: str = "") -> str:
    """One parameter written: drive, code and object, old -> new."""
    was = "" if old is None else f"{old:.6g} → "
    return line(axis, "write", f"drive {slave}", code, f"{was}{new:.6g}{' ' + unit if unit else ''}")


class RunLog:
    """One axis of one run. ``emit(level, text)`` gets every finished line."""

    def __init__(
        self,
        axis: str,
        emit: Callable[[str, str], None],
        slave: Any = "",
        param: Optional[Callable[[str], Param]] = None,
        unit: str = "mm",
    ) -> None:
        self.axis, self.emit, self.slave, self.unit = axis, emit, slave, unit
        self._param = param or (lambda key: (key, ""))
        self._held: Optional[Dict[str, Any]] = None

    def measured(self, event: Dict[str, Any], item: str = "") -> None:
        self.flush()
        self._held = dict(event, _item=item)

    def flush(self, state: str = "", why: str = "") -> None:
        """Write the held move. Without a ``state`` it is read off the move itself."""
        m, self._held = self._held, None
        if m is None:
            return
        label, ok = str(m.get("label") or ""), m.get("verdict", "stable") == "stable"
        if not state:
            if label.startswith("verify"):
                state = "passed" if ok else "failed"
            elif label.startswith(("warmup", "baseline", "rescue")):
                state = "measured" if not label.startswith("warmup") else "not scored"
            else:
                state = "measured" if ok else "rejected"
        self.emit("info" if ok else "warn", measured_line(self.axis, m, state, why, self.unit, m["_item"]))

    def entry(self, entry: Dict[str, Any]) -> None:
        """One journal entry of the engine."""
        kind, phase = str(entry.get("kind")), str(entry.get("phase"))
        data = entry.get("data") or {}
        if kind == "measurement":
            return  # measured() gets the same move as an event
        if self._held is not None and phase not in ("baseline", "rescue") and (kind in _ACCEPT or kind in _REJECT):
            held_ok = self._held.get("verdict") == "stable"
            why = str(data.get("why") or "") if held_ok else ""
            self.flush("accepted" if kind in _ACCEPT else "rejected", why)
            return
        self.flush()
        if kind == "write":
            before = data.get("before") or {}
            for key, new in (data.get("values") or {}).items():
                old = before.get(key)
                if old is not None and abs(float(old) - float(new)) < 1e-9:
                    continue
                code, unit = self._param(key)
                self.emit("info", write_line(self.axis, self.slave, code, old, float(new), unit))
            return
        if kind in _SILENT or kind == "backoff" or (kind, phase) == ("ok", "verify"):
            return
        text = str(entry.get("message") or "")
        self.emit(_LEVEL.get(kind, "info"), line(self.axis, _PHASE.get(phase, phase), text))


def contour_line(pair: str, r: Dict[str, Any]) -> str:
    """One scored move of two axes together."""

    def um(name: str, text: str) -> str:
        return "" if r.get(name) is None else f"{text} {r[name] * 1000:.1f} µm"

    lead = [um("shift", "shift"), um("predicted_shift", "predicted")] if r.get("kind") == "diagonal" else []
    return line(pair, f"{r.get('name', 'move')} {r.get('feed', 0):.3g} mm/s", "measured",
                *lead, um("contour_peak", "peak"), um("contour_rms", "RMS"))


def param_ref(label: str, index: int, sub: int) -> str:
    """``C01.00 0x2001:01``: the drive's own code when it has one, and the object."""
    code = label.split(" ", 1)[0]
    return line(code if re.match(r"^C\d+\.\w+$", code) else "", f"0x{index:04X}:{sub:02X}").replace(GAP, " ")
