"""Lag matching for two axes that cut together (interpolation, stage 2).

Single-axis tuning leaves each axis with its own lag time tau (seconds behind
its command at steady speed). On a circle or a diagonal a difference in tau
bends the path: about ``v * |tau_a - tau_b| / 2`` at path speed v. This
module brings the two lags together by making the FASTER axis a little
slower. It never raises a gain, so it cannot take an axis past the stability
margin its own tune found.

Steps, in order, each one kept only when the lag difference drops by more
than its noise bar and the circle error does not grow past its noise bar
(otherwise the step is written back):

1. Speed feedforward filter (C01.15): when the faster axis has the higher
   cutoff, give it the slower axis' cutoff. A first-order filter delays by
   about 1 / (2 pi f), so this is often the whole difference.
2. Speed feedforward % (C01.14) on the faster axis: lowered by the amount the
   model ``tau = (1 - ff/100) / Kp`` asks for, then corrected by the secant
   of the measured lag (up to ``FF_TRIES`` writes).
3. Position gain (C01.00) on the faster axis: only when feedforward is off or
   below 100 % and steps 1 and 2 left a mismatch. Lowered toward the value the
   same model asks for, never below a quarter of what it was (``KP_TRIES`` writes).

Not touched: speed gain, integral time, torque filter, notches, inertia
ratio, torque feedforward. Those set each axis' stability.

The matcher talks to the machine only through three callbacks, so it runs
the same on the real bus, the simulators and a pure model in the tests:

``measure(label) -> {"tau": [a, b], "circle_rms": float, ...}``
    Plays the short matching set (diagonals and circles at the test feed)
    and returns the lags of both axes and the worst circle RMS error.
``read(i) -> {role: value}``
    Current gains of axis ``i`` (0 or 1), canonical role names.
``write(i, {role: value}) -> {role: stored value}``
    Writes gains to axis ``i`` and returns what the drive holds after
    rounding.

Restoring on a failure or a cancel is the caller's job (``Matcher.original``
holds the values before the first write, ``Matcher.changed`` what moved).
"""

from __future__ import annotations

import dataclasses
import math
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence

ROLES = ("speed_ff_filter_hz", "speed_ff_pct", "pos_gain_rad_s")
BASELINE_REPEATS = 2
TAU_NOISE_FLOOR_S = 20e-6  # 20 us: below this two lags count as equal
RMS_NOISE_FLOOR = 0.5e-3  # 0.5 um (units: mm)
NOISE_MULT = 2.0  # a change must beat the spread of the repeats by this much
FF_TRIES = 3
KP_TRIES = 3
FF_MAX_STEP_PCT = 40.0  # most speed FF taken off in one write
KP_MIN_SHARE = 0.25  # the position gain never goes below a quarter of its start value
FILTER_REL = 0.02  # filters within 2 % count as equal


class MatchCancelled(Exception):
    """The cancel event was set between two steps."""


@dataclasses.dataclass
class Trial:
    step: str  # "filter", "ff", "kp"
    axis: str
    role: str
    before: float
    after: float
    tau: List[float]
    mismatch: float  # tau_a - tau_b, seconds
    circle_rms: float
    kept: bool
    why: str

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


def _mismatch(m: Dict[str, Any]) -> float:
    return float(m["tau"][0]) - float(m["tau"][1])


def _mean_metrics(ms: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    n = float(len(ms))
    return {
        "tau": [sum(float(m["tau"][0]) for m in ms) / n, sum(float(m["tau"][1]) for m in ms) / n],
        "circle_rms": sum(float(m["circle_rms"]) for m in ms) / n,
    }


def ff_on(g: Dict[str, float]) -> bool:
    return bool(g.get("speed_ff_source", 1)) and float(g.get("speed_ff_pct") or 0.0) > 0.0


def model_ff_for(g: Dict[str, float], extra_tau: float) -> float:
    """Speed FF % that adds ``extra_tau`` seconds of lag (model tau = (1 - ff/100) / Kp)."""
    kp = float(g.get("pos_gain_rad_s") or 0.0)
    return float(g.get("speed_ff_pct") or 0.0) - 100.0 * extra_tau * kp


def model_kp_for(g: Dict[str, float], extra_tau: float) -> Optional[float]:
    """Position gain that adds ``extra_tau`` of lag, None when Kp sets no steady lag (FF 100 %)."""
    kp = float(g.get("pos_gain_rad_s") or 0.0)
    share = 1.0 - (float(g.get("speed_ff_pct") or 0.0) / 100.0 if ff_on(g) else 0.0)
    if kp <= 0 or share <= 1e-3:
        return None
    return share / (share / kp + extra_tau)


class Matcher:
    def __init__(
        self,
        names: Sequence[str],
        measure: Callable[[str], Dict[str, Any]],
        read: Callable[[int], Dict[str, float]],
        write: Callable[[int, Dict[str, float]], Dict[str, float]],
        limits: Optional[Callable[[int, str], Sequence[float]]] = None,
        writable: Optional[Callable[[int, str], bool]] = None,
        cancel: Optional[threading.Event] = None,
        say: Optional[Callable[[str], None]] = None,
        log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.names = [str(n) for n in names]
        self._measure = measure
        self._read = read
        self._write = write
        self._limits = limits or (lambda i, role: (-math.inf, math.inf))
        self._writable = writable or (lambda i, role: True)
        self.cancel = cancel or threading.Event()
        self._say = say or (lambda s: None)
        self._log = log or (lambda s: None)
        self.original: List[Dict[str, float]] = []
        self.gains: List[Dict[str, float]] = []
        self.touched: List[set] = [set(), set()]  # roles written at least once, per axis
        self.trials: List[Trial] = []
        self.baseline: List[Dict[str, Any]] = []
        self.tau_noise = TAU_NOISE_FLOOR_S
        self.rms_noise = RMS_NOISE_FLOOR

    # ------------------------------------------------------------------ util

    def _check_cancel(self) -> None:
        if self.cancel.is_set():
            raise MatchCancelled()

    def changed(self) -> Dict[str, Dict[str, List[float]]]:
        """{axis: {role: [before, after]}} for every role that differs from the start."""
        out: Dict[str, Dict[str, List[float]]] = {}
        for i, name in enumerate(self.names):
            for role in ROLES:
                a, b = self.original[i].get(role), self.gains[i].get(role)
                if a is not None and b is not None and abs(float(a) - float(b)) > 1e-9:
                    out.setdefault(name, {})[role] = [float(a), float(b)]
        return out

    def _clamp(self, i: int, role: str, value: float) -> float:
        lo, hi = (float(v) for v in self._limits(i, role))
        return min(max(value, lo), hi)

    def _put(self, i: int, role: str, value: float) -> float:
        # Recorded before the write: a write that lands and then raises (the
        # drive did not come back on, or did not settle) must still be undone.
        self.gains[i][role] = value
        self.touched[i].add(role)
        stored = self._write(i, {role: value})
        v = float(stored.get(role, value))
        self.gains[i][role] = v
        return v

    def _try(self, step: str, i: int, role: str, value: float, cur: Dict[str, Any]) -> Dict[str, Any]:
        """Write one value, measure, keep it or write the old one back. Returns the metrics in force."""
        self._check_cancel()
        name = self.names[i]
        old = float(self.gains[i][role])
        value = min(self._clamp(i, role, value), old)  # never raises a gain
        if abs(value - old) <= 1e-9 * max(1.0, abs(old)):
            return cur
        new = self._put(i, role, value)
        self._say(f"{step}: {name} {role} {old:g} -> {new:g}")
        m = self._measure(f"{step} {name}")
        before_mm, after_mm = abs(_mismatch(cur)), abs(_mismatch(m))
        better = after_mm < before_mm - NOISE_MULT * self.tau_noise
        worse_rms = float(m["circle_rms"]) > float(cur["circle_rms"]) + NOISE_MULT * self.rms_noise
        kept = better and not worse_rms
        why = (
            "lag difference down" if kept
            else "circle error up" if worse_rms
            else "lag difference not down"
        )
        self.trials.append(Trial(step, name, role, old, new, [float(t) for t in m["tau"]],
                                 _mismatch(m), float(m["circle_rms"]), kept, why))
        self._log(f"{name} {role} {old:g} -> {new:g}: mismatch {after_mm * 1e3:.3f} ms, "
                  f"{'kept' if kept else 'written back, ' + why}")
        if kept:
            return m
        self._put(i, role, old)
        return cur

    # ------------------------------------------------------------------- run

    def run(self) -> Dict[str, Any]:
        """Returns {"status", "before", "after", "changes", "trials", "noise"}.

        status: "matched" (gains changed, mismatch down), "already_matched"
        (inside the noise bar, nothing written), "no_change" (no step helped,
        nothing left changed). Raises MatchCancelled; other errors propagate.
        """
        self.original = [dict(self._read(i)) for i in range(2)]
        self.gains = [dict(g) for g in self.original]
        for k in range(BASELINE_REPEATS):
            self._check_cancel()
            self.baseline.append(self._measure(f"baseline {k + 1} of {BASELINE_REPEATS}"))
        mm = [_mismatch(m) for m in self.baseline]
        rms = [float(m["circle_rms"]) for m in self.baseline]
        self.tau_noise = max(TAU_NOISE_FLOOR_S, max(mm) - min(mm))
        self.rms_noise = max(RMS_NOISE_FLOOR, max(rms) - min(rms))
        before = _mean_metrics(self.baseline)
        cur = dict(before)
        noise = {"tau_s": self.tau_noise, "circle_rms": self.rms_noise}

        def done(status: str) -> Dict[str, Any]:
            return {
                "status": status,
                "before": before,
                "after": cur,
                "changes": self.changed(),
                "trials": [t.to_dict() for t in self.trials],
                "noise": noise,
            }

        if abs(_mismatch(cur)) <= NOISE_MULT * self.tau_noise:
            return done("already_matched")

        def fast_slow() -> tuple:
            d = _mismatch(cur)
            return (0, 1) if d < 0 else (1, 0)

        # Only the axis that leads at the start is ever changed. If a step
        # takes it past the other, matching stops there.
        lead = fast_slow()[0]

        def still_leading() -> bool:
            return fast_slow()[0] == lead

        # 1. speed FF filter: the faster axis takes the slower one's cutoff.
        f, s = fast_slow()
        gf, gs = self.gains[f], self.gains[s]
        if (ff_on(gf) and self._writable(f, "speed_ff_filter_hz")
                and gf.get("speed_ff_filter_hz") and gs.get("speed_ff_filter_hz")
                and float(gf["speed_ff_filter_hz"]) > float(gs["speed_ff_filter_hz"]) * (1 + FILTER_REL)):
            cur = self._try("filter", f, "speed_ff_filter_hz", float(gs["speed_ff_filter_hz"]), cur)

        # 2. speed FF % on the faster axis, model first, then secant.
        if abs(_mismatch(cur)) > NOISE_MULT * self.tau_noise and still_leading():
            f, s = fast_slow()
            if ff_on(self.gains[f]) and self._writable(f, "speed_ff_pct"):
                prev: Optional[tuple] = None  # (ff, mismatch) of the last point
                start_ff = float(self.gains[f]["speed_ff_pct"])
                for _ in range(FF_TRIES):
                    gap = abs(_mismatch(cur))
                    if gap <= NOISE_MULT * self.tau_noise:
                        break
                    ff_now = float(self.gains[f]["speed_ff_pct"])
                    target = model_ff_for(self.gains[f], gap)
                    if prev is not None and abs(prev[1] - abs(_mismatch(cur))) > 1e-9 and abs(prev[0] - ff_now) > 1e-9:
                        # secant on |mismatch| against ff: where it reaches 0
                        slope = (abs(_mismatch(cur)) - prev[1]) / (ff_now - prev[0])
                        if slope > 0:
                            target = ff_now - abs(_mismatch(cur)) / slope
                    target = max(target, ff_now - FF_MAX_STEP_PCT, 0.0)
                    target = min(target, start_ff)  # never above where it started
                    point = (ff_now, abs(_mismatch(cur)))
                    n_before = len(self.trials)
                    cur = self._try("ff", f, "speed_ff_pct", target, cur)
                    if len(self.trials) == n_before or not self.trials[-1].kept:
                        break
                    prev = point
                    if fast_slow()[0] != f:  # went past: the other axis is now the faster one
                        break

        # 3. position gain on the faster axis.
        if abs(_mismatch(cur)) > NOISE_MULT * self.tau_noise and still_leading():
            f, s = fast_slow()
            if self._writable(f, "pos_gain_rad_s"):
                start_kp = float(self.gains[f].get("pos_gain_rad_s") or 0.0)
                for _ in range(KP_TRIES):
                    gap = abs(_mismatch(cur))
                    if gap <= NOISE_MULT * self.tau_noise:
                        break
                    target = model_kp_for(self.gains[f], gap)
                    if target is None:
                        break
                    # at most halved per write, never below KP_MIN_SHARE of the start
                    target = max(target, KP_MIN_SHARE * start_kp, 0.5 * float(self.gains[f]["pos_gain_rad_s"]))
                    n_before = len(self.trials)
                    cur = self._try("kp", f, "pos_gain_rad_s", target, cur)
                    if len(self.trials) == n_before or not self.trials[-1].kept or fast_slow()[0] != f:
                        break

        return done("matched" if self.changed() else "no_change")
