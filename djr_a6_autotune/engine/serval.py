"""Two ideas from dderg's serval, as engines to test against the gain ladder.

Both are bench only (engine/algorithms.py): they cannot be picked for a run
on a machine. See docs/ENGINES.md and docs/INERTIA.md for why.

serval (https://github.com/dderg/serval, tuning tools in
https://github.com/dderg/serval-dashboard) drives A6-EC servos from a 3D
printer firmware. This file re-writes two of its methods for this app; no
code is copied. See docs/ENGINES.md "serval" for what was tested and why.

``serval_sweep``
    serval's gain pick (``SERVO_CALIBRATE_GAINS``, verdict in
    ``servo-ident/src/resonance.rs``): set the factory position gain and
    integral, then try the speed gain at each value of a fixed list (50, 65,
    80, 100 Hz) and keep the highest step that is not flagged. A step is
    flagged when the strongest peak of the following-error power spectrum in
    20 to 450 Hz is at least 8 times the mean power in 1 to 4 Hz
    (resonance), or the torque reaches the rail. No margin back-off, no
    integral or position ladder. Speed feedforward is brought up first, as
    serval's tuning order does.

    Differences from serval, all for safety or because this app has no
    other way: the spectrum is taken over the whole capture, not only the
    moving parts; the torque rail is this app's torque guard; the sweep
    stops climbing at the first flagged step or abort (serval plays every
    step); the normal verify and safety checks still run at the end.

``ladder_measured_inertia``
    serval's inertia identification (``SERVO_CALIBRATE_INERTIA_RATIO``,
    fit in ``servo-ident``): the measured torque is regressed on the
    acceleration, velocity, sign of velocity and a constant. serval uses the
    command's constant-acceleration plateaus; this app's test move has none,
    so the fit uses the measured motion while the axis accelerates. Torque per
    acceleration plus the motor's rated torque and rotor inertia give the load
    inertia ratio C00.06. Written before the gain ladder when it differs by
    more than 10 % and the fit passes ``inertia_fit_problem``. Needs the motor's
    datasheet values (``motor_rated_torque_nm``, ``motor_rotor_inertia_kgm2``);
    without them the step is skipped and the run is the plain ladder.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import numpy as np

from .tuner import Measurement, MeasureGen, OneClickTuner

# serval-dashboard servo-ident/src/resonance.rs
RESONANCE_BAND_HZ = (20.0, 450.0)
LOW_BAND_HZ = (1.0, 4.0)
RESONANCE_RATIO_LIMIT = 8.0
# serval-dashboard SERVO_APPLY_GAINS defaults: the A6 factory "Low" preset
FACTORY_POS_GAIN_RAD_S = 40.0
FACTORY_INTEGRAL_MS = 31.84


# ---------------------------------------------------------------------------
# The resonance rule
# ---------------------------------------------------------------------------


def welch_psd(x: Any, fs: float) -> Tuple[np.ndarray, np.ndarray]:
    """One-sided PSD over half-overlapping Hann segments, segment length the
    largest power of two up to 1024 (as serval's welch_psd)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = 1
    while n * 2 <= min(1024, x.size):
        n *= 2
    if n < 64:
        raise ValueError(f"too few samples for a spectrum ({x.size})")
    win = np.hanning(n)
    scale = 1.0 / (fs * float(np.sum(win**2)))
    step = n // 2
    acc = np.zeros(n // 2 + 1)
    count = 0
    for start in range(0, x.size - n + 1, step):
        seg = x[start : start + n]
        seg = (seg - seg.mean()) * win
        acc += np.abs(np.fft.rfft(seg)) ** 2
        count += 1
    psd = acc / count * scale
    psd[1:-1] *= 2.0
    return np.fft.rfftfreq(n, 1.0 / fs), psd


@dataclass
class PsdResonance:
    detected: bool
    ratio: float
    peak_hz: float


def psd_resonance(ferr: Any, fs: float) -> PsdResonance:
    freqs, psd = welch_psd(ferr, fs)
    lo, hi = RESONANCE_BAND_HZ
    band = (freqs >= lo) & (freqs < hi)
    if not band.any():
        return PsdResonance(False, 0.0, 0.0)
    i = int(np.argmax(np.where(band, psd, -1.0)))
    low = (freqs >= LOW_BAND_HZ[0]) & (freqs < LOW_BAND_HZ[1])
    low_mean = float(psd[low].mean()) if low.any() else 0.0
    ratio = float(psd[i]) / low_mean if low_mean > 0 else 0.0
    return PsdResonance(ratio >= RESONANCE_RATIO_LIMIT, ratio, float(freqs[i]))


# ---------------------------------------------------------------------------
# Inertia from torque
# ---------------------------------------------------------------------------


@dataclass
class InertiaFit:
    torque_per_accel: float  # % rated per (unit/s^2)
    viscous: float  # % rated per (unit/s)
    coulomb: float  # % rated
    offset: float  # % rated (gravity on a vertical axis)
    samples: int
    residual_pct: float
    condition: float
    accel_peak: float = 0.0  # largest |acceleration| in the fitted samples, unit/s^2

    @property
    def accel_torque_pct(self) -> float:
        """Torque the fit says the acceleration took at its peak, % rated."""
        return abs(self.torque_per_accel) * self.accel_peak


# What a fit must show before C00.06 is written from it (issue 2: on the mill's
# Y axis the fit gave -49 % and the engine wrote 0 %).
INERTIA_MIN_ACCEL_TORQUE_PCT = 1.5    # the acceleration must take this much torque, % rated (the bench plant reads about 2.0 %)
INERTIA_MIN_SIGNAL_TO_RESIDUAL = 5.0  # ... and this many times the fit's residual
INERTIA_MAX_CONDITION = 1000.0
INERTIA_MAX_STEP = 3.0                # total inertia may change by at most this factor


def inertia_fit_problem(fit: InertiaFit, ratio_pct: float, drive_pct: float) -> str:
    """Why this fit must not be written to the drive, or "" when it may be.

    ``ratio_pct`` is the C00.06 value the fit gives, ``drive_pct`` what the
    drive holds now."""
    if not all(math.isfinite(v) for v in (fit.torque_per_accel, fit.residual_pct, fit.condition, ratio_pct)):
        return "the fit is not a number"
    if fit.torque_per_accel <= 0:
        return "the fit says torque falls as the axis accelerates, which cannot be"
    if ratio_pct < 0:
        return (f"the fit gives {ratio_pct:.0f} %: less inertia than the bare motor, "
                "which cannot be")
    if fit.accel_torque_pct < INERTIA_MIN_ACCEL_TORQUE_PCT:
        return (f"the move is too gentle: accelerating takes only {fit.accel_torque_pct:.1f} % "
                f"of rated torque (need {INERTIA_MIN_ACCEL_TORQUE_PCT:g} %)")
    if fit.accel_torque_pct < INERTIA_MIN_SIGNAL_TO_RESIDUAL * fit.residual_pct:
        return (f"the fit is poor: {fit.residual_pct:.2f} % torque left unexplained against "
                f"{fit.accel_torque_pct:.1f} % for the acceleration")
    if fit.condition > INERTIA_MAX_CONDITION:
        return "the move does not separate inertia from friction"
    now, new = 1.0 + max(drive_pct, 0.0) / 100.0, 1.0 + ratio_pct / 100.0
    if not 1.0 / INERTIA_MAX_STEP <= new / now <= INERTIA_MAX_STEP:
        return (f"the fit ({ratio_pct:.0f} %) is more than {INERTIA_MAX_STEP:g} times away from "
                f"what the drive has ({drive_pct:g} %)")
    return ""


def fit_inertia(pos_cmd: Any, ferr: Any, torque_pct: Any, fs: float,
                accel_frac: float = 0.3, smooth_ms: float = 9.0) -> InertiaFit:
    """Least-squares fit of torque = m a + b v + c sign(v) + d.

    serval regresses on the command's constant-acceleration plateaus, where
    the loop has caught up. This app's test move is jerk-limited and has no
    plateau, so the fit uses the axis' measured motion instead (command minus
    following error, smoothed over ``smooth_ms``) on the samples where it
    accelerates at least ``accel_frac`` of its peak. The torque produces the
    measured motion, so the loop's lag does not bias the fit."""
    x = np.asarray(pos_cmd, dtype=float)
    e = np.asarray(ferr, dtype=float)
    tq = np.asarray(torque_pct, dtype=float)
    n = min(x.size, e.size, tq.size)
    if n < 50:
        raise ValueError("capture too short to fit")
    dt = 1.0 / fs
    k = max(1, int(round(smooth_ms * 1e-3 * fs)))
    kern = np.ones(k) / k

    def smooth(y: np.ndarray) -> np.ndarray:
        return np.convolve(y, kern, mode="same")

    actual = x[:n] - e[:n]
    # Every column goes through the same two passes of the filter, so a
    # fast part of the move is attenuated alike in torque and acceleration
    # (one pass on torque against two on acceleration biased the mass).
    v_raw = np.gradient(actual, dt)
    a = smooth(np.gradient(smooth(v_raw), dt))
    v = smooth(smooth(v_raw))
    t = smooth(smooth(tq[:n]))
    edge = 2 * k  # the smoothing is wrong near the ends
    sel = np.zeros(n, dtype=bool)
    sel[edge:n - edge] = True
    a_peak = float(np.max(np.abs(a[sel]))) if sel.any() else 0.0
    if a_peak <= 0:
        raise ValueError("the axis never accelerates")
    sel &= np.abs(a) >= accel_frac * a_peak
    if sel.sum() < 20:
        raise ValueError(f"only {int(sel.sum())} samples while accelerating")
    A = np.column_stack([a[sel], v[sel], np.sign(v[sel]), np.ones(int(sel.sum()))])
    y = t[sel]
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = float(np.sqrt(np.mean((A @ coef - y) ** 2)))
    cond = float(np.linalg.cond(A / np.maximum(np.abs(A).max(axis=0), 1e-12)))
    return InertiaFit(float(coef[0]), float(coef[1]), float(coef[2]), float(coef[3]),
                      int(sel.sum()), resid, cond, float(np.max(np.abs(a[sel]))))


def inertia_ratio_pct(fit: InertiaFit, rated_torque_nm: float, rotor_inertia_kgm2: float,
                      counts_per_unit: float, counts_per_rev: float) -> float:
    """C00.06 (load inertia / motor inertia, %) from the fit and the datasheet.

    torque [% rated] = m * a [unit/s^2]; the motor shaft turns
    a * cpu * 2 pi / counts_per_rev rad/s^2, so the inertia seen at the shaft
    is J = (m / 100) * T_rated / (a_rad per a_unit)."""
    rad_per_unit = counts_per_unit * 2.0 * math.pi / counts_per_rev
    j_total = fit.torque_per_accel / 100.0 * rated_torque_nm / rad_per_unit  # signed: see inertia_fit_problem
    return 100.0 * (j_total / rotor_inertia_kgm2 - 1.0)


# ---------------------------------------------------------------------------
# Engines
# ---------------------------------------------------------------------------


class _KeepsCapture(OneClickTuner):
    """Remembers the last capture and serval's resonance rule on it."""

    _psd: Dict[str, PsdResonance]
    _last_capture: Optional[Tuple[Any, Any, float]]

    def _score(self, label: str, samples: Any, meta: Dict[str, Any], fatal: bool = True):
        m, context = super()._score(label, samples, meta, fatal)
        if not hasattr(self, "_psd"):
            self._psd = {}
        fs = float(meta.get("fs_hz") or 1000.0)
        try:
            res = psd_resonance(samples, fs)
            self._psd[label] = res
            context["fft"]["serval_psd"] = {"detected": res.detected, "ratio": res.ratio, "peak_hz": res.peak_hz}
        except ValueError:
            pass
        if meta.get("pos_cmd") is not None and meta.get("torque_pct") is not None:
            self._last_capture = (meta["pos_cmd"], meta["torque_pct"], fs, np.asarray(samples, dtype=float))
        return m, context


class ServalSweepTuner(_KeepsCapture):
    def _flag(self, label: str, m: Measurement) -> str:
        res = self._psd.get(label) if hasattr(self, "_psd") else None
        if res is not None and res.detected:
            return f"PSD peak {res.ratio:.1f} x the 1-4 Hz level at {res.peak_hz:.0f} Hz"
        if m.aborted:
            return f"aborted ({m.abort_reason})"
        if "torque" in m.unstable_why and ">= guard" in m.unstable_why:
            return "torque rail"
        return ""

    def _phase_speed(self, ref: Measurement) -> MeasureGen:
        key = "speed_gain_hz"
        start = dict(self._current)
        factory = {"pos_gain_rad_s": FACTORY_POS_GAIN_RAD_S, "integral_ms": FACTORY_INTEGRAL_MS}
        self.journal.event("speed", "start", "serval sweep: factory position gain and integral, then "
                           "speed gain over " + ", ".join(f"{g:g}" for g in self.cfg.sweep_speed_gains_hz) + " Hz")
        best: Optional[Tuple[float, Measurement]] = None
        lo, hi = self._pmin(key), self._pmax(key)
        for i, gain in enumerate(sorted(self.cfg.sweep_speed_gains_hz)):
            self._check_cancel()
            gain = min(max(gain, lo), hi)
            self._progress("speed", f"sweep step {i + 1}: {gain:g} Hz")
            self._write_values("speed", {**factory, key: gain})
            m = yield from self._measure(f"sweep_{gain:g}hz")
            why = self._flag(m.label, m)
            if why:
                self.journal.event("speed", "flagged", f"{gain:g} Hz flagged: {why}; sweep stops")
                break
            self.journal.event("speed", "clean", f"{gain:g} Hz clean ({m.summary(False)})")
            best = (gain, m)
        if best is None:
            self.journal.event("speed", "none", "every step flagged: back to the starting gains")
            self._write_values("speed", {k: start[k] for k in (key, *factory) if k in start})
            return ref
        gain, m = best
        self._write_values("speed", {**factory, key: gain})
        self.journal.event("speed", "pick", f"highest clean step: {gain:g} Hz")
        self._update_best(m)
        return m

    def _phase_position(self, ref: Measurement) -> MeasureGen:
        self.journal.event("position", "skip", "serval sweep tunes only the speed gain")
        return ref
        yield  # noqa: unreachable - keeps this a generator

    def _phase_integral(self, ref: Measurement) -> MeasureGen:
        self.journal.event("integral", "skip", "serval sweep tunes only the speed gain")
        return ref
        yield  # noqa: unreachable - keeps this a generator


class MeasuredInertiaTuner(_KeepsCapture):
    _inertia_done = False

    def _phase_speed_ff(self, ref: Measurement, trim: bool) -> MeasureGen:
        if not trim and not self._inertia_done:
            self._inertia_done = True
            ref = yield from self._phase_inertia(ref)
        return (yield from super()._phase_speed_ff(ref, trim))

    def _phase_inertia(self, ref: Measurement) -> MeasureGen:
        cfg = self.cfg
        key = "inertia_ratio_pct"
        if cfg.motor_rated_torque_nm <= 0 or cfg.motor_rotor_inertia_kgm2 <= 0:
            self.journal.event("inertia", "skip", "motor rated torque and rotor inertia not given: "
                               "C00.06 left as it is")
            return ref
        if key not in self._current or getattr(self, "_last_capture", None) is None:
            self.journal.event("inertia", "skip", "no C00.06 reading or no torque capture")
            return ref
        pos, tq, fs, ferr = self._last_capture
        try:
            fit = fit_inertia(pos, ferr, tq, fs)
        except ValueError as exc:
            self.journal.event("inertia", "skip", f"could not fit: {exc}")
            return ref
        cpu = float(getattr(self.io, "cpu", 0.0) or 0.0)
        if cpu <= 0:
            self.journal.event("inertia", "skip", "counts per unit unknown")
            return ref
        ratio = inertia_ratio_pct(fit, cfg.motor_rated_torque_nm, cfg.motor_rotor_inertia_kgm2,
                                  cpu, cfg.encoder_counts_per_rev)
        cur = self._current[key]
        self._progress("inertia", f"measured load inertia {ratio:.0f} % (drive has {cur:g} %)")
        self.journal.event(
            "inertia", "fit", f"C00.06 measured {ratio:.0f} % (drive {cur:g} %), "
            f"{fit.samples} samples, residual {fit.residual_pct:.2f} %, "
            f"acceleration torque {fit.accel_torque_pct:.1f} %",
            torque_per_accel=fit.torque_per_accel, viscous=fit.viscous, coulomb=fit.coulomb,
            offset=fit.offset, condition=fit.condition, accel_torque_pct=fit.accel_torque_pct,
        )
        problem = inertia_fit_problem(fit, ratio, cur)
        if problem or not self._pmin(key) <= ratio <= self._pmax(key):
            # Never clamp a fit into range and write it: an out-of-range fit is a bad fit.
            self.journal.event(
                "inertia", "reject",
                "C00.06 left at " + f"{cur:g} %: " + (problem or f"the fit ({ratio:.0f} %) is outside the drive's range"),
            )
            return ref
        target = round(ratio)
        if abs(target - cur) <= cfg.inertia_change_min_pct / 100.0 * max(cur, 1.0):
            return ref
        self._write_values("inertia", {key: float(target)})
        m = yield from self._measure(f"inertia_{target:.0f}pct")
        # Put it back when it rings, is louder at rest (or racks), or scores
        # worse than before by more than the baseline spread.
        why = ""
        if m.unstable:
            why = f"unstable ({m.unstable_why})"
        elif self._too_loud(m):
            why = self._too_loud(m)
        elif ref.score > 0 and m.score > ref.score * (1.0 + self._improve_pct / 100.0):
            why = f"score {m.score * 1000:.2f} worse than {ref.score * 1000:.2f} before"
        if why:
            self.journal.event("inertia", "revert", f"C00.06 {target:.0f} %: {why}; back to {cur:g} %")
            self._write_values("inertia", {key: cur})
            return ref
        self._update_best(m)
        return m


def make_serval_sweep(config: Any, io: Any, **kw: Any) -> ServalSweepTuner:
    return ServalSweepTuner(config, io, **kw)


def make_measured_inertia(config: Any, io: Any, **kw: Any) -> MeasuredInertiaTuner:
    return MeasuredInertiaTuner(config, io, **kw)
