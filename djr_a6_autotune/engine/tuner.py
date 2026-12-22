"""One-click per-axis tuning engine.

Port of the Lemontart mill's ``a6_auto_tune.OneClickTuner`` (engine v2.1,
run on the machine on 2026-11-27) with the LinuxCNC parts replaced by a
``TuneIO`` object (see ``engine.io``). The campaign for one axis:

    PREFLIGHT   drive enabled and healthy, stimulus fits the travel window,
                torque guard derived from the drive's 0x6072
    BASELINE    read the gains, save a ``pre_one_click`` backup, widen 0x6065
                for the run, one unscored warm-up move, then N repeats whose
                spread sets the smallest improvement that counts
    RESCUE      if the baseline already rings: notch or soften until stable
    SPEED FF    first pass: raise speed feedforward until the velocity lag
                v/Kp is gone or the axis starts to run past the target. Done
                before the ladders because that lag otherwise hides what
                they measure.
    SPEED       climb the speed loop gain until the stability gate trips or
                improvement stalls; on a ring, settle at margin_ratio x the
                first ringing gain. A clear resonance gets one notch attempt.
    POSITION    climb the position loop gain toward ~2x the speed gain
    INTEGRAL    tighten the speed integral while RMS improves
    SPEED FF    second pass: trim speed feedforward against the final gains,
                then try its filter one step either way
    FEEDFORWARD hill-climb torque FF (only if the drive already has it on)
    VERIFY      re-measure (plus a standstill noise check); back off once,
                salvage the best stable step, or restore the baseline
    FINALIZE    save a ``one_click`` backup, restore 0x6065, write the journal

The engine is a generator (``steps()``): every time it needs the machine to
do something that takes time (a stimulus move, a standstill capture, a move
to another position) it yields a request and is resumed with the result.
``run()`` serves those requests through the IO for a single axis; the
simultaneous coordinator serves several engines at once so their stimuli can
be played in the same bus cycle. SDO writes are done inline by the engine.

Safety model (unchanged from the original):

* only parameters that were read successfully at baseline are ever written
* every move is watched: it is aborted when |FERR| crosses
  ``ferr_abort_ratio`` x the drive's 0x6065 window
* a mark from the user during the run (``hold_below``) only lowers a ceiling;
  when the drive is above it, the gains go back to a step already played
* cancel or any error restores every touched parameter to its baseline
* the widened 0x6065 is restored in a ``finally`` block
"""

from __future__ import annotations

import math
import queue
import re
import threading
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple

import numpy as np

from .config import (
    CEILING_OPTIONS,
    CORE_GAIN_KEYS,
    FILTER_KEY,
    MODE_KEY,
    NOTCH_KEYS,
    SCORE_RMS_WEIGHT,
    TOUCHABLE_KEYS,
    OneClickConfig,
    sweep_feed_for,
)
from .frf import SensitivityReport, sensitivity
from .io import ReenableError
from .journal import EventHook, TuneJournal
from .tracking import TrackingMetrics, rest_torque_noise, second_cycle_start, tracking_metrics
from .resonance import ResonanceReport, analyze_ferr_resonance, suggest_manual_notch

ProgressFn = Callable[[str, str, Optional[int], Optional[int]], None]
MeasurementFn = Callable[["Measurement", Dict[str, Any]], None]


class OneClickError(RuntimeError):
    """Campaign-fatal problem (preflight failure, SDO write failure, ...)."""


class OneClickCancelled(RuntimeError):
    """The operator cancelled: the engine reverts and finalizes."""


# ---------------------------------------------------------------------------
# Requests the engine yields. The driver answers each with ``gen.send(...)``.
# ---------------------------------------------------------------------------


@dataclass
class StimulusRequest:
    """Play the stimulus now. Answer: ``(samples, meta)``.

    ``samples``: following error in axis units, one per bus cycle.
    ``meta`` keys: aborted, abort_reason, tripped_ferr, position_drift, fs_hz,
    torque_pct (array or None), pos_cmd (array or None), machine_fault (bool),
    capture_error (str or None).
    """

    label: str


@dataclass
class RestRequest:
    """Capture at standstill. Answer: ``{"ferr", "torque_pct", "fs_hz"}`` or None."""

    label: str
    seconds: float


@dataclass
class MoveRequest:
    """Move the axis to ``target`` (axis units, session frame). Answer: None."""

    target: float
    feed: float


@dataclass
class SweepRequest:
    """Creep the whole test stroke out and back once. Answer: the dict of
    ``StandaloneTuneIO.sweep`` (``ok``, ``reason``, ``obstruction``, ...)."""

    stroke: float  # signed, axis units from the current position
    feed: float  # axis units per minute
    ferr_limit: float  # axis units


MeasureGen = Generator[Any, Any, "Measurement"]


# ---------------------------------------------------------------------------
# Measurement / result
# ---------------------------------------------------------------------------


@dataclass
class Measurement:
    label: str
    n_samples: int
    peak: float
    rms: float
    score: float
    unstable: bool
    unstable_why: str
    aborted: bool
    abort_reason: str
    dominant_hz: Optional[float]
    dominant_mag: Optional[float]
    report: Optional[ResonanceReport] = None
    torque_peak_pct: Optional[float] = None
    fs_hz: float = 1000.0
    ms: Optional[float] = None  # sensitivity peak
    f_ms_hz: Optional[float] = None
    gains: Dict[str, float] = field(default_factory=dict)
    tracking: Optional[TrackingMetrics] = None  # during the move / after the stop
    rest_noise_pct: Optional[float] = None  # torque noise at standstill (tracking.rest_torque_noise)
    racking_peak: Optional[float] = None  # ganged axes: largest gap between the two sides (units)
    racking_rms: Optional[float] = None
    unit: str = "mm"  # axis unit, for the wording of summary()

    def summary(self, named: bool = True) -> str:
        """One line a person can read. Errors are in thousandths of the axis
        unit (um on a linear axis), the way the screens show them."""
        eu = "m\u00b0" if self.unit == "deg" else "\u00b5m"
        k = 1000.0
        bits = [
            (f"{self.label}: " if named else "") + f"peak {self.peak * k:.1f} {eu}",
            f"RMS {self.rms * k:.2f} {eu}",
            f"score {self.score * k:.1f}",
        ]
        if self.torque_peak_pct is not None:
            bits.append(f"torque {self.torque_peak_pct:.0f} %")
        if self.dominant_hz is not None:
            bits.append(f"strongest at {self.dominant_hz:.1f} Hz")
        if self.tracking is not None:
            bits.append(f"lag {self.tracking.cruise_lag * k:+.1f} {eu}")
            bits.append(f"overshoot {self.tracking.overshoot * k:.1f} {eu}")
        if self.rest_noise_pct is not None:
            bits.append(f"rest noise {self.rest_noise_pct:.2f} %")
        if self.racking_peak is not None:
            bits.append(f"racking {self.racking_peak * k:.1f} {eu}")
        bits.append(f"unstable ({self.unstable_why})" if self.unstable else "stable")
        return ", ".join(bits)

    def verdict(self) -> str:
        """stable | ringing | hf | fault (the UI's four states)."""
        if not self.unstable:
            return "stable"
        if self.aborted:
            return "fault"
        reasons = [r.strip() for r in self.unstable_why.split(";") if r.strip()]
        if reasons and all(r.startswith("HF energy") for r in reasons):
            return "hf"
        return "ringing"

    def metrics(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "ferr_rms": self.rms,
            "ferr_peak": self.peak,
            "torque_peak_pct": self.torque_peak_pct,
            "ms": self.ms,
            "score": self.score,
        }
        if self.rest_noise_pct is not None:
            out["rest_noise_pct"] = self.rest_noise_pct
        if self.racking_peak is not None:
            out["racking_peak"] = self.racking_peak
            out["racking_rms"] = self.racking_rms
        if self.tracking is not None:
            out["cruise_lag"] = self.tracking.cruise_lag
            out["move_rms"] = self.tracking.move_rms
            out["overshoot"] = self.tracking.overshoot
        return out


def report_to_dict(report: Optional[ResonanceReport]) -> Dict[str, Any]:
    if report is None:
        return {}
    return {
        "n_samples": int(report.n_samples),
        "peak_abs": float(report.peak_abs),
        "rms": float(report.rms),
        "hf_energy_ratio": float(report.hf_energy_ratio),
        "ring_score": float(report.ring_score),
        "gate_stable": bool(report.stable),
        "gate_reason": str(report.reason),
        "peaks": [
            {
                "freq_hz": float(p.freq_hz),
                "magnitude": float(p.magnitude),
                "prominence": float(p.prominence),
            }
            for p in (report.peaks or [])[:5]
        ],
    }


@dataclass
class OneClickResult:
    axis: str
    # improved | margin_limited | no_change | reverted | dry_run | failed | cancelled
    status: str
    reason: str
    journal_dir: Optional[str]
    baseline_values: Dict[str, float] = field(default_factory=dict)
    final_values: Dict[str, float] = field(default_factory=dict)
    baseline_score: Optional[float] = None
    final_score: Optional[float] = None
    improvement_pct: Optional[float] = None
    preset_name: Optional[str] = None
    backup_name: Optional[str] = None
    measurements: int = 0
    baseline_metrics: Dict[str, Any] = field(default_factory=dict)
    final_metrics: Dict[str, Any] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)

    def changed(self) -> Dict[str, Tuple[Optional[float], Optional[float]]]:
        return {
            k: (self.baseline_values.get(k), self.final_values.get(k))
            for k in sorted(set(self.baseline_values) | set(self.final_values))
            if self.baseline_values.get(k) != self.final_values.get(k)
        }

    def summary(self) -> str:
        bits = [f"{self.axis}: {self.status.upper()}: {self.reason}"]
        if self.baseline_score is not None and self.final_score is not None:
            bits.append(
                f"score {self.baseline_score:.5f} -> {self.final_score:.5f}"
                + (
                    f" ({self.improvement_pct:+.1f}%)"
                    if self.improvement_pct is not None
                    else ""
                )
            )
        for key, (old, new) in self.changed().items():
            bits.append(f"{key}: {_fmt(old)} -> {_fmt(new)}")
        if self.preset_name:
            bits.append(f"backup of the result: {self.preset_name}")
        if self.journal_dir:
            bits.append(f"journal: {self.journal_dir}")
        return "\n".join(bits)

    def to_dict(self) -> Dict[str, Any]:
        """Shape used by the ``tune.finished`` event's per-axis summary."""
        return {
            "status": self.status,
            "reason": self.reason,
            "before": {**self.baseline_values, "metrics": self.baseline_metrics},
            "after": {**self.final_values, "metrics": self.final_metrics},
            "improvement_pct": self.improvement_pct,
            "measurements": self.measurements,
            "backup_before": self.backup_name,
            "backup_after": self.preset_name,
            "journal_dir": self.journal_dir,
            "notes": list(self.notes),
        }


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class _StepBack(Exception):
    """A mark from the user put the gains back to an earlier step. Raised out
    of the running phase; steps() goes on from the phase that step was in."""

    def __init__(self, ref: Measurement, phase: int) -> None:
        super().__init__(f"back to {ref.label}")
        self.ref = ref
        self.phase = phase


class OneClickTuner:
    """State machine that drives one axis campaign. One instance per run."""

    def __init__(
        self,
        config: OneClickConfig,
        io: Any,
        journal_dir: Optional[str] = None,
        progress: Optional[ProgressFn] = None,
        on_measurement: Optional[MeasurementFn] = None,
        journal_hook: Optional[EventHook] = None,
        cancel: Optional[threading.Event] = None,
    ) -> None:
        self.cfg = config
        if self.cfg.stimulus is None:
            raise ValueError(f"no stimulus for axis {config.axis!r}")
        self.io = io
        self.unit: str = getattr(io, "unit", "mm")
        self.journal = TuneJournal(
            journal_dir,
            config.axis,
            header={
                "profile": config.profile,
                "stimulus": config.stimulus.describe(),
                "dry run": config.dry_run,
                "io": getattr(io, "name", "?"),
            },
            hook=journal_hook,
        )
        self.journal.event("setup", "config", "campaign configuration", config=config.to_dict())
        self._progress_fn = progress
        self._measurement_fn = on_measurement
        self._cancel = cancel if cancel is not None else threading.Event()

        # Campaign state
        self._baseline: Dict[str, float] = {}
        self._ok_keys: List[str] = []
        self._current: Dict[str, float] = {}
        self._touched: set = set()
        self._best_values: Dict[str, float] = {}
        self._best_score: float = math.inf
        self._baseline_score: Optional[float] = None
        self._baseline_hf: Optional[float] = None
        self._abort_ferr: float = config.ferr_abort_fallback
        self._measure_count = 0
        self._notch_attempted = False
        self._notch_applied = False
        self._signed_stroke: float = abs(config.stimulus.stroke)
        self._ferr_relaxed = False
        self._improve_pct: float = config.improvement_min_pct
        self._torque_guard: float = config.torque_guard_pct
        self._first_unstable: Dict[str, float] = {}
        self._rest_baseline: Optional[Dict[str, float]] = None
        self._rest_noise_ref: Optional[float] = None  # baseline standstill torque noise, %
        self._racking_ref: Optional[float] = None  # ganged axes: baseline racking peak, units
        self._racking_hard = False  # verify and later: racking above the gate is unstable
        self._racking_spread: float = 0.0
        self._sff_overshoot_limit: Optional[float] = None
        self._sff_gave_up = False  # first pass found nothing to gain
        self._vertical = False
        self._notch_off: float = float(getattr(io, "notch_disabled_hz", 8000.0))
        self._last: Optional[Measurement] = None  # most recent own measurement
        self.result: Optional[OneClickResult] = None
        # Marks during the run: ceilings from hold_below(), taken between two moves.
        self._marks: "queue.SimpleQueue[Tuple[Dict[str, float], int]]" = queue.SimpleQueue()
        self._held: Dict[str, float] = {}  # gain -> its ceiling from the marks
        self._phase_at: Optional[int] = None  # index into steps()' phases; None = marks have no effect
        self._history: List[Tuple[Measurement, int]] = []  # scored moves and the phase each was in

    # -- public API ----------------------------------------------------------

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancel_event(self) -> threading.Event:
        return self._cancel

    @property
    def signed_stroke(self) -> float:
        return self._signed_stroke

    @property
    def abort_ferr(self) -> float:
        return self._abort_ferr

    @property
    def noise_bar_pct(self) -> float:
        """Smallest score change (%) that is not run-to-run noise."""
        return self._improve_pct

    def hold_below(self, limits: Dict[str, float], step: int) -> bool:
        """The user marked ``step`` while the run is going: keep these gains
        (engine option -> ceiling) at or below the ceiling from now on.

        Any thread. Nothing is written here: the engine takes it when the move
        that is playing has been scored. False when the ladders are over (or
        not started) and the ceilings have no effect on this run.
        """
        self._marks.put((dict(limits), int(step)))
        return self._phase_at is not None

    def current_gains(self) -> Dict[str, float]:
        return {k: self._current[k] for k in TOUCHABLE_KEYS if k in self._current}

    def run(self) -> OneClickResult:
        """Run the whole campaign on one axis, serving requests via the IO."""
        gen = self.steps()
        try:
            request = next(gen)
            while True:
                try:
                    answer = self._serve(request)
                except BaseException as exc:  # noqa: BLE001 - engine decides
                    request = gen.throw(exc)
                    continue
                request = gen.send(answer)
        except StopIteration as stop:
            return stop.value

    def prepare_dry_move(self) -> None:
        """Everything a dry run checks before its first test move: drive
        state, room for the stroke, and the travel check. Raises when one
        fails. The caller plays the move itself (service.fast_capture)."""
        self._preflight()
        self._read_baseline()
        gen = self._phase_sweep()
        try:
            request = next(gen)
            while True:
                request = gen.send(self._serve(request))
        except StopIteration:
            pass

    def _serve(self, request: Any) -> Any:
        if isinstance(request, StimulusRequest):
            return self.io.run_stimulus(
                self.cfg.stimulus, self._signed_stroke, self._abort_ferr, self._cancel
            )
        if isinstance(request, RestRequest):
            return self.io.capture_rest(request.seconds)
        if isinstance(request, MoveRequest):
            return self.io.move_to(request.target, request.feed)
        if isinstance(request, SweepRequest):
            return self.io.sweep(request.stroke, request.feed, request.ferr_limit, self._cancel)
        raise OneClickError(f"unknown engine request {request!r}")

    def steps(self) -> Generator[Any, Any, OneClickResult]:
        """The campaign as a generator of requests; returns the result."""
        axis = self.cfg.axis
        result = OneClickResult(
            axis=axis,
            status="failed",
            reason="did not start",
            journal_dir=self.journal.dir,
        )
        self.result = result
        session_open = False
        try:
            self._progress("preflight", "checking drive state...")
            self._preflight()

            self._progress("baseline", "reading drive parameters...")
            self._read_baseline()
            result.baseline_values = {
                k: self._baseline[k] for k in TOUCHABLE_KEYS if k in self._baseline
            }
            result.backup_name = self._save_backup_preset()

            # Before anything is written or moves fast: is the stroke free?
            yield from self._phase_sweep()

            if not self.cfg.dry_run:
                # Set first: the widening write can land on the drive and still
                # raise (a stop while the drive was off for it). The finally
                # block must put the window back in that case too.
                self._ferr_relaxed = True
                prior_ferr, window = self.io.relax_ferr_window(self.cfg.ferr_window_tuning)
                self._abort_ferr = min(
                    window * self.cfg.ferr_abort_ratio, self.cfg.ferr_abort_max
                )
                self.journal.event(
                    "baseline",
                    "ferr-window",
                    f"6065 set to {window:g} {self.unit} for tuning "
                    f"(was {prior_ferr:g}); it is restored when the run ends",
                    prior=prior_ferr,
                    tuning=window,
                    abort_ferr=self._abort_ferr,
                )

            self._limit_feed_for_lag()

            self.io.begin_session()
            session_open = True

            base_m = yield from self._measure_baseline()
            result.baseline_score = base_m.score
            result.baseline_metrics = base_m.metrics()
            self._baseline_score = base_m.score
            if base_m.report is not None:
                self._baseline_hf = float(base_m.report.hf_energy_ratio)
            self._update_best(base_m)
            baseline_unstable = base_m.unstable

            if self.cfg.dry_run:
                result.status = "dry_run"
                result.reason = "dry run: measured the baseline only, wrote nothing"
                result.final_values = dict(result.baseline_values)
                result.final_score = base_m.score
                result.final_metrics = base_m.metrics()
                self._finalize(result)
                return result

            self._ensure_manual_mode()

            ref = base_m
            if baseline_unstable:
                ref = yield from self._phase_rescue(base_m)

            phases = (
                lambda r: self._phase_speed_ff(r, trim=False),
                self._phase_speed,
                self._phase_position,
                self._phase_integral,
                lambda r: self._phase_speed_ff(r, trim=True),
                self._phase_feedforward,
            )
            at = 0
            while True:
                try:
                    while at < len(phases):
                        self._phase_at = at
                        ref = yield from phases[at](ref)
                        at += 1
                    self._phase_at = at
                    # From verify on, racking above the gate counts as unstable:
                    # there is no ladder left to step back, so it must back off
                    # or revert.
                    self._racking_hard = True
                    final_m, verify_outcome = yield from self._phase_verify(ref)
                    if verify_outcome in ("pass", "keep_best") and self.cfg.verify_offsets:
                        final_m, verify_outcome = yield from self._phase_verify_positions(
                            final_m, verify_outcome
                        )
                    break
                except _StepBack as back:  # a mark from the user
                    ref, at = back.ref, back.phase
                    self._racking_hard = False
            self._phase_at = None

            result.measurements = self._measure_count
            result.final_values = {
                k: self._current[k] for k in TOUCHABLE_KEYS if k in self._current
            }
            if final_m is not None:
                result.final_metrics = final_m.metrics()

            if verify_outcome == "revert_baseline":
                result.final_score = final_m.score if final_m is not None else None
                result.status = "reverted"
                result.reason = "verify stayed unstable after backoff: baseline restored"
            elif verify_outcome == "keep_best":
                result.final_score = self._best_score
                improvement = None
                if self._baseline_score and self._best_score < math.inf:
                    improvement = (
                        (self._baseline_score - self._best_score)
                        / self._baseline_score
                        * 100.0
                    )
                result.improvement_pct = improvement
                result.status = "improved"
                result.reason = (
                    f"verify/backoff failed but best stable step kept "
                    f"({improvement:.1f}% better than baseline)"
                    if improvement is not None
                    else "verify/backoff failed but best stable step kept"
                )
                if self.cfg.save_presets:
                    result.preset_name = self._save_final_preset()
            else:
                result.final_score = final_m.score if final_m is not None else None
                improvement = None
                if result.baseline_score and result.final_score is not None:
                    improvement = (
                        (result.baseline_score - result.final_score)
                        / result.baseline_score
                        * 100.0
                    )
                result.improvement_pct = improvement
                if baseline_unstable and final_m is not None and not final_m.unstable:
                    result.status = "improved"
                    result.reason = "baseline was unstable; final tune is stable"
                elif improvement is not None and improvement >= 1.0:
                    result.status = "improved"
                    result.reason = f"score improved {improvement:.1f}%"
                elif self._first_unstable and any(
                    abs(result.final_values.get(k, 0.0) - result.baseline_values.get(k, 0.0))
                    > 1e-6
                    for k in CORE_GAIN_KEYS
                ):
                    # The baseline sat too close to instability; gains were
                    # lowered to the margin even though the air-move score
                    # got worse. Safer, so keep and save it.
                    result.status = "margin_limited"
                    result.reason = (
                        "baseline was within the stability margin; gains lowered "
                        "to "
                        + ", ".join(
                            f"{k}={self._current[k]:g} ({self.cfg.margin_ratio:g} x "
                            f"first ring {v:g})"
                            for k, v in self._first_unstable.items()
                        )
                    )
                else:
                    result.status = "no_change"
                    result.reason = "no meaningful improvement found beyond the baseline"
                if self.cfg.save_presets and result.status in ("improved", "margin_limited"):
                    result.preset_name = self._save_final_preset()

            self._finalize(result)
            return result

        except (OneClickCancelled, KeyboardInterrupt, GeneratorExit) as exc:
            self.journal.event("cancel", "cancelled", "cancelled: reverting")
            self._revert_to_baseline("cancel")
            result.status = "cancelled"
            result.reason = "cancelled by operator; baseline restored"
            result.final_values = dict(result.baseline_values)
            self._finalize(result)
            if isinstance(exc, GeneratorExit):
                raise
            return result
        except Exception as exc:  # noqa: BLE001 - report, revert, never re-raise
            self.journal.exception("error", exc)
            self._revert_to_baseline("error")
            result.status = "failed"
            result.reason = f"{type(exc).__name__}: {exc}"
            result.final_values = dict(result.baseline_values)
            self._finalize(result)
            return result
        finally:
            if self._ferr_relaxed:
                try:
                    self.io.restore_ferr_window()
                    self.journal.event(
                        "finalize", "ferr-window", "6065 restored to its value before the run"
                    )
                except Exception as exc:  # noqa: BLE001
                    self.journal.event(
                        "finalize",
                        "CRITICAL",
                        f"could not restore 6065 following error window: {exc}. "
                        "Restore it from the pre_one_click backup.",
                    )
                    result.notes.append(f"6065 NOT restored: {exc}")
                self._ferr_relaxed = False
            if session_open:
                try:
                    self.io.end_session()
                except Exception as exc:  # noqa: BLE001
                    self.journal.event("finalize", "warning", f"end_session failed: {exc}")

    # -- phases ---------------------------------------------------------------

    def _preflight(self) -> None:
        cfg = self.cfg
        ready, why = self.io.machine_ready()
        if not ready:
            raise OneClickError(f"preflight failed: {why}")
        if not cfg.dry_run and not getattr(self.io, "has_gain_map", True):
            raise OneClickError(
                "preflight failed: no gain map for this drive "
                f"({getattr(self.io, 'profile_name', 'unknown profile')}). "
                "Monitoring, jogging and dry runs work; tuning needs a drive "
                "profile (see docs/ADDING_A_DRIVE.md)"
            )

        state = self.io.axis_state()
        self.journal.event("preflight", "machine", "drive ready", **state)
        opmode = state.get("opmode")
        if opmode is not None and opmode != 8:
            raise OneClickError(
                f"preflight failed: drive opmode is {opmode}, not 8 (CSP)"
            )
        self._vertical = bool(state.get("vertical"))

        drive_lim = self.io.max_torque_pct()
        if drive_lim:
            guard = min(cfg.torque_guard_pct, cfg.torque_guard_drive_ratio * drive_lim)
            self._torque_guard = guard
            self.journal.event(
                "preflight",
                "info",
                f"drive torque limit 0x6072 = {drive_lim:g}% -> guard {guard:g}%",
            )
        else:
            self.journal.event(
                "preflight",
                "info",
                f"0x6072 not readable; torque guard stays {self._torque_guard:g}%",
            )

        stim = cfg.stimulus
        pos = state.get("position")
        lo = state.get("min_limit")
        hi = state.get("max_limit")
        if pos is None or lo is None or hi is None:
            raise OneClickError(
                "preflight failed: no travel window (arm the axis first)"
            )
        margin = abs(stim.stroke) * 0.05 + 0.1
        if pos + stim.stroke + margin <= hi:
            direction = 1.0
        elif not self._vertical and pos - stim.stroke - margin >= lo:
            direction = -1.0
        else:
            raise OneClickError(
                f"preflight failed: no room for a {stim.stroke:g} {self.unit} "
                f"stroke inside the travel window [{lo:g}, {hi:g}] from {pos:g}"
                + (" (a vertical axis only moves up first)" if self._vertical else "")
            )
        self._signed_stroke = direction * abs(stim.stroke)
        self.journal.event(
            "preflight",
            "stimulus",
            f"stimulus direction {'+' if direction > 0 else '-'}"
            f"{abs(stim.stroke):g} {self.unit}",
            direction=direction,
            spec=stim.describe(),
        )

    def _phase_sweep(self) -> Generator[Any, Any, None]:
        """Travel check: creep the test stroke out and back once.

        A user who set the travel window past a real end stop finds out here,
        at a few mm/s with a tight following-error stop, instead of at full
        test speed. Whatever stops the sweep ends the run: nothing has been
        written yet, and a fast move would hit the same thing harder.
        """
        cfg = self.cfg
        if not cfg.sweep_enabled or not hasattr(self.io, "sweep"):
            return
        feed = sweep_feed_for(cfg)
        # Lag of the position loop alone, v / Kp. Speed feedforward removes
        # it at steady speed but not while a soft speed loop is still
        # picking up the move, so it is not taken off here. The stall
        # detector is what finds a stop; this limit is the backstop.
        kp = float(self._baseline.get("pos_gain_rad_s") or 0.0)
        lag = (feed / 60.0) / kp if kp > 0 else 0.0
        limit = cfg.sweep_ferr if cfg.sweep_ferr > 0 else max(3.0 * lag + 0.02, 0.05)
        limit = min(limit, self._abort_ferr)
        stroke = self._signed_stroke
        self._progress(
            "sweep",
            f"travel check: {stroke:+g} {self.unit} and back at F{feed:g} "
            f"(stops at {limit:.3f} {self.unit} of following error)",
        )
        self._check_cancel()
        answer = yield SweepRequest(stroke, feed, limit)
        answer = answer or {}
        if answer.get("cancelled") or self._cancel.is_set():
            raise OneClickCancelled()
        fs = float(answer.get("fs_hz") or 1000.0)
        columns = {k: answer.get(k) for k in ("ferr", "torque_pct", "pos")}
        if all(v is not None and len(v) for v in columns.values()):
            self.journal.record_samples("sweep" if answer.get("ok") else "sweep_STOPPED", columns, fs)
        legs = answer.get("legs") or {}
        if answer.get("ok"):
            self.journal.event(
                "sweep",
                "ok",
                "travel check passed: the test stroke is free"
                + "".join(
                    f"; {leg} torque {v['torque_mean_pct']:+.1f}% mean, {v['torque_peak_pct']:.1f}% peak"
                    for leg, v in legs.items()
                ),
                feed=feed,
                ferr_limit=limit,
                legs=legs,
            )
            return
        where = answer.get("stopped_at")
        at = f" at {where:+.3f} {self.unit} from the start" if where is not None else ""
        why = str(answer.get("reason") or "the move was stopped")
        if answer.get("obstruction"):
            text = (
                f"travel check stopped{at}: the axis hit something inside its test stroke "
                f"({why}). Nothing was changed. Shorten the travel window or move the axis "
                "away from the end stop, then clear the stop and arm it again"
            )
        else:
            text = (
                f"travel check stopped{at} on the {answer.get('leg') or 'first'} leg: {why}. "
                "Nothing was changed. The axis could not follow a slow move over its test "
                "stroke: look for a limit switch, a tight spot or a brake before tuning"
            )
        self.journal.event(
            "sweep", "stopped", text, feed=feed, ferr_limit=limit, legs=legs,
            obstruction=bool(answer.get("obstruction")), stopped_at=where,
        )
        raise OneClickError(text)

    def _read_baseline(self) -> None:
        values, failed = self.io.read_params()
        self._ok_keys = sorted(values)
        if failed:
            self.journal.event(
                "baseline",
                "warning",
                f"{len(failed)} parameter reads failed (they will never be written)",
                failed=failed,
            )
        missing_core = [k for k in CORE_GAIN_KEYS if k not in values]
        if missing_core and not self.cfg.dry_run:
            raise OneClickError(
                "baseline read failed for core gain keys: " + ", ".join(missing_core)
            )
        self._baseline = {k: float(v) for k, v in values.items()}
        self._current = dict(self._baseline)

        window = self._baseline.get("following_error")
        if window is not None and window > 0:
            self._abort_ferr = min(
                window * self.cfg.ferr_abort_ratio, self.cfg.ferr_abort_max
            )
        else:
            self._abort_ferr = self.cfg.ferr_abort_fallback
            self.journal.event(
                "baseline",
                "warning",
                "drive 6065 window unreadable; using fallback FERR abort "
                f"limit {self._abort_ferr:g} {self.unit}",
            )

        notch_missing = [k for k in NOTCH_KEYS if k not in self._baseline]
        if notch_missing and self.cfg.allow_notch:
            self.cfg.allow_notch = False
            self.journal.event(
                "baseline",
                "warning",
                "notch objects unread or not mapped; automatic notch disabled",
                missing=notch_missing,
            )
        self.journal.event(
            "baseline",
            "params",
            f"baseline snapshot ({len(self._baseline)} keys)",
            values={k: self._baseline[k] for k in sorted(self._baseline)},
            abort_ferr=self._abort_ferr,
        )

    def _save_backup_preset(self) -> Optional[str]:
        if not self.cfg.save_presets:
            return None
        try:
            name = self.io.save_backup(
                "pre_one_click", "automatic backup before one-click tuning"
            )
            self.journal.event("baseline", "backup", f"baseline backup saved: {name}")
            return name
        except Exception as exc:  # noqa: BLE001
            # Not fatal (the journal holds the values), but say so.
            self.journal.event(
                "baseline",
                "warning",
                f"could not save the backup ({exc}); the journal still has "
                "the baseline values",
            )
            return None

    def _ensure_manual_mode(self) -> None:
        """The drive's own auto-tuner must be off or it fights our writes."""
        mode = self._current.get(MODE_KEY)
        if mode is None:
            self.journal.event(
                "setup",
                "warning",
                "drive auto-tuning mode unread or not mapped; assuming manual; the drive "
                "may fight gain writes if its auto-tune is active",
            )
            return
        manual = float(self.io.manual_mode_value)
        if abs(float(mode) - manual) > 1e-9:
            self.journal.event(
                "setup",
                "write",
                f"drive auto-tuning mode {mode:g} -> {manual:g} (manual) so the "
                "drive does not overwrite our gains",
            )
            self._write_values("setup", {MODE_KEY: manual})

    def _phase_rescue(self, base_m: Measurement) -> MeasureGen:
        """Baseline already rings: soften speed gain / notch until stable."""
        self._progress("rescue", "baseline unstable; softening first...")
        self.journal.event(
            "rescue",
            "start",
            f"baseline unstable ({base_m.unstable_why}); rescue before ladder",
        )
        m = base_m
        for attempt in range(1, self.cfg.rescue_max_steps + 1):
            self._check_cancel()
            if not m.unstable:
                break
            if self._try_notch("rescue", m):
                m = yield from self._measure(f"rescue_notch_{attempt}")
                if not m.unstable:
                    self.journal.event(
                        "rescue", "ok", "notch stabilized the baseline"
                    )
                    self._update_best(m)
                    return m
                self._revert_notch("rescue")
            new_speed = max(
                self._pmin("speed_gain_hz"),
                self._current["speed_gain_hz"] * self.cfg.backoff_ratio,
            )
            self.journal.event(
                "rescue",
                "backoff",
                f"speed gain {self._current['speed_gain_hz']:.1f} -> "
                f"{new_speed:.1f} Hz (attempt {attempt})",
            )
            self._write_values("rescue", {"speed_gain_hz": new_speed})
            m = yield from self._measure(f"rescue_soften_{attempt}")
        if m.unstable:
            raise OneClickError(
                "rescue failed: axis still unstable after "
                f"{self.cfg.rescue_max_steps} soften steps; check mechanics "
                "(coupling, notch on the drive panel) before auto-tuning"
            )
        self.journal.event("rescue", "ok", "baseline stabilized")
        self._update_best(m)
        return m

    def _phase_speed(self, ref: Measurement) -> MeasureGen:
        cfg = self.cfg
        key = "speed_gain_hz"
        cap = min(cfg.speed_gain_max_hz, self._pmax(key))
        filt = self._current.get("torque_filter_hz")
        # START torque filter follows speed (REVERT: torque_filter_max_hz = 0)
        start_filter = filt
        movable = bool(
            filt
            and cfg.speed_vs_filter_cap > 0
            and cfg.torque_filter_max_hz > 0
            and self._writable([FILTER_KEY])
        )
        if movable:
            fmax = min(cfg.torque_filter_max_hz, self._pmax(FILTER_KEY))
            filt = max(filt, fmax)  # the cap below comes from the highest filter allowed
            self.journal.event(
                "speed",
                "filter",
                f"torque filter {start_filter:g} Hz follows the speed gain: raised to "
                f"{max(cfg.torque_filter_ratio, 1 / cfg.speed_vs_filter_cap):g} x the speed gain when needed, "
                f"never lowered, at most {filt:g} Hz",
            )
        # END torque filter follows speed
        if cfg.speed_vs_filter_cap > 0 and filt:
            filter_cap = filt * cfg.speed_vs_filter_cap
            if filter_cap < cap:
                cap = filter_cap
                self.journal.event(
                    "speed",
                    "cap",
                    f"speed gain capped at {cap:.1f} Hz "
                    f"({cfg.speed_vs_filter_cap:g} x torque filter "
                    f"{filt:g} Hz)",
                )
        cur = self._current[key]
        self.journal.event(
            "speed", "start", f"speed ladder from {cur:.1f} Hz, cap {cap:.1f} Hz"
        )
        if cur >= cap:
            self.journal.event(
                "speed", "skip", "already at or above the cap; nothing to climb"
            )
            return ref

        stalls = 0
        for step in range(1, self._ladder_steps(cur, cap, cfg.speed_step_ratio) + 1):
            self._check_cancel()
            cur = self._current[key]
            limit = min(cap, self._notch_speed_cap())
            cand = min(limit, max(cur * cfg.speed_step_ratio, cur + 2.0))
            if cand <= cur + 0.05:
                self.journal.event(
                    "speed",
                    "done",
                    "reached cap"
                    if limit >= cap
                    else f"reached {limit:.1f} Hz: the notch must stay above "
                    f"{cfg.notch_speed_ratio:g} x the speed gain",
                )
                break
            self._progress(
                "speed", f"step {step}: trying {cand:.1f} Hz (was {cur:.1f})"
            )
            prev_filter = self._current.get(FILTER_KEY)
            self._write_values("speed", self._speed_update(cand, start_filter, movable))
            m = yield from self._measure(f"speed_{cand:.1f}hz")

            if m.unstable:
                if self._try_notch("speed", m):
                    m2 = yield from self._measure(f"speed_{cand:.1f}hz_notched")
                    if not m2.unstable:
                        self.journal.event(
                            "speed",
                            "notch-ok",
                            "notch cleared the ring; continuing ladder",
                        )
                        if self._improved(m2, ref, self._improve_pct):
                            ref = m2
                        self._update_best(m2)
                        continue
                    self._revert_notch("speed")
                target = self._margin_target(key, cand, cur)
                self.journal.event(
                    "speed",
                    "backoff",
                    f"unstable at {cand:.1f} Hz ({m.unstable_why}); margin "
                    f"backoff to {target:.1f} Hz ({cfg.margin_ratio:g} x first "
                    f"ringing gain)",
                    first_unstable=cand,
                    margin_ratio=cfg.margin_ratio,
                )
                self._write_values("speed", self._speed_update(target, start_filter, movable))
                if target < cur - 1e-6:
                    ref = yield from self._measure(f"speed_margin_{target:.1f}hz")
                    if ref.unstable:
                        raise OneClickError(
                            f"still unstable at the margin gain {target:.1f} Hz "
                            f"({ref.unstable_why}); check mechanics"
                        )
                    self._update_best(ref)
                break

            loud = self._too_loud(m)
            if loud:
                self.journal.event(
                    "speed", "noise", f"{cand:.1f} Hz refused: {loud}; staying at {cur:.1f} Hz"
                )
                self._write_values("speed", self._speed_back(cur, prev_filter, movable))
                break

            if self._improved(m, ref, self._improve_pct):
                self.journal.event(
                    "speed",
                    "accept",
                    f"{cand:.1f} Hz accepted ({m.summary(False)})",
                )
                ref = m
                self._update_best(m)
                stalls = 0
            else:
                stalls += 1
                self.journal.event(
                    "speed",
                    "stall",
                    f"{cand:.1f} Hz stable but no {self._improve_pct:.1f}% "
                    f"improvement ({m.summary(False)}); reverting to {cur:.1f} Hz "
                    f"(stall {stalls}/{cfg.max_stall_steps})",
                )
                self._write_values("speed", self._speed_back(cur, prev_filter, movable))
                if stalls >= cfg.max_stall_steps:
                    break
        return ref

    def _phase_position(self, ref: Measurement) -> MeasureGen:
        cfg = self.cfg
        key = "pos_gain_rad_s"
        speed = self._current["speed_gain_hz"]
        target = speed * cfg.pos_to_speed_ratio
        cap = min(
            cfg.pos_gain_max_rad_s,
            self._pmax(key),
            target * 1.2,
        )
        cur = self._current[key]
        self.journal.event(
            "position",
            "start",
            f"position ladder from {cur:.1f} rad/s toward ~{target:.1f} "
            f"(cap {cap:.1f})",
        )
        if cur >= cap:
            self.journal.event(
                "position", "skip", "already at or above the cap; leaving it alone"
            )
            return ref

        stalls = 0
        for step in range(1, self._ladder_steps(cur, cap, cfg.pos_step_ratio) + 1):
            self._check_cancel()
            cur = self._current[key]
            cand = min(cap, max(cur * cfg.pos_step_ratio, cur + 2.0))
            if cand <= cur + 0.05:
                self.journal.event("position", "done", "reached cap")
                break
            self._progress(
                "position",
                f"step {step}: trying {cand:.1f} rad/s (was {cur:.1f})",
            )
            self._write_values("position", {key: cand})
            m = yield from self._measure(f"pos_{cand:.1f}rads")

            if m.unstable:
                target = self._margin_target(key, cand, cur)
                self.journal.event(
                    "position",
                    "backoff",
                    f"unstable at {cand:.1f} rad/s ({m.unstable_why}); margin "
                    f"backoff to {target:.1f} ({cfg.margin_ratio:g} x first "
                    f"ringing gain)",
                    first_unstable=cand,
                    margin_ratio=cfg.margin_ratio,
                )
                self._write_values("position", {key: target})
                if target < cur - 1e-6:
                    ref = yield from self._measure(f"pos_margin_{target:.1f}rads")
                    if ref.unstable:
                        raise OneClickError(
                            f"still unstable at the margin gain {target:.1f} "
                            f"rad/s ({ref.unstable_why}); check mechanics"
                        )
                    self._update_best(ref)
                break
            loud = self._too_loud(m)
            if loud:
                self.journal.event(
                    "position", "noise", f"{cand:.1f} rad/s refused: {loud}; staying at {cur:.1f}"
                )
                self._write_values("position", {key: cur})
                break
            if self._improved(m, ref, self._improve_pct):
                self.journal.event(
                    "position", "accept", f"{cand:.1f} rad/s accepted ({m.summary(False)})"
                )
                ref = m
                self._update_best(m)
                stalls = 0
            else:
                stalls += 1
                self.journal.event(
                    "position",
                    "stall",
                    f"{cand:.1f} rad/s stable but no improvement "
                    f"({m.summary(False)}); reverting to {cur:.1f} "
                    f"(stall {stalls}/{cfg.max_stall_steps})",
                )
                self._write_values("position", {key: cur})
                if stalls >= cfg.max_stall_steps:
                    break
        return ref

    def _phase_integral(self, ref: Measurement) -> MeasureGen:
        cfg = self.cfg
        key = "integral_ms"
        cur = self._current[key]
        floor = max(cfg.integral_min_ms, self._pmin(key))
        fv = self._current.get("speed_gain_hz", 0.0)
        if cfg.integral_floor_k > 0 and fv > 0:
            # Vendor rule: Ti >= k / (2 pi fv). See docs/ALGORITHM.md.
            floor = max(floor, cfg.integral_floor_k * 1000.0 / (2.0 * math.pi * fv))
        if (
            self._baseline_score is not None
            and self._best_score < math.inf
            and cfg.integral_skip_improved_pct > 0
        ):
            imp = (
                (self._baseline_score - self._best_score)
                / self._baseline_score
                * 100.0
            )
            if imp >= cfg.integral_skip_improved_pct:
                self.journal.event(
                    "integral",
                    "skip",
                    f"best already {imp:.1f}% better than baseline "
                    f"(>={cfg.integral_skip_improved_pct:g}%); skipping integral tighten",
                )
                return ref
        self.journal.event(
            "integral",
            "start",
            f"integral tighten from {cur:.2f} ms toward {floor:.2f} ms "
            "(lower = stronger)",
        )
        if cur <= floor:
            self.journal.event("integral", "skip", "already at or below the floor")
            return ref

        steps = self._ladder_steps(floor, cur, 1.0 / max(cfg.integral_step_ratio, 1e-6))
        for step in range(1, steps + 1):
            self._check_cancel()
            cur = self._current[key]
            cand = max(floor, cur * cfg.integral_step_ratio)
            if cand >= cur - 0.01:
                self.journal.event("integral", "done", "reached floor")
                break
            self._progress(
                "integral", f"step {step}: trying {cand:.2f} ms (was {cur:.2f})"
            )
            self._write_values("integral", {key: cand})
            m = yield from self._measure(f"integral_{cand:.2f}ms")

            rms_gain = (
                (ref.rms - m.rms) / ref.rms * 100.0 if ref.rms > 0 else 0.0
            )
            peak_regress = (
                (m.peak - ref.peak) / ref.peak * 100.0 if ref.peak > 0 else 0.0
            )
            if m.unstable:
                self.journal.event(
                    "integral",
                    "backoff",
                    f"unstable at {cand:.2f} ms ({m.unstable_why}); "
                    f"returning to {cur:.2f} ms",
                )
                self._write_values("integral", {key: cur})
                break
            loud = self._too_loud(m)
            if loud:
                self.journal.event(
                    "integral", "noise", f"{cand:.2f} ms refused: {loud}; staying at {cur:.2f} ms"
                )
                self._write_values("integral", {key: cur})
                break
            if (
                rms_gain >= cfg.integral_improve_min_pct
                and peak_regress <= cfg.integral_peak_guard_pct
            ):
                self.journal.event(
                    "integral",
                    "accept",
                    f"{cand:.2f} ms accepted (rms {rms_gain:+.1f}%, "
                    f"peak {peak_regress:+.1f}%)",
                )
                ref = m
                self._update_best(m)
            else:
                self.journal.event(
                    "integral",
                    "stall",
                    f"{cand:.2f} ms: rms {rms_gain:+.1f}% / peak "
                    f"{peak_regress:+.1f}%; not worth it, reverting to "
                    f"{cur:.2f} ms",
                )
                self._write_values("integral", {key: cur})
                break
        return ref

    # -- speed feedforward ------------------------------------------------------

    def _limit_feed_for_lag(self) -> None:
        """Lower the stimulus speed when the expected velocity lag v/Kp would
        come close to the following-error abort limit.

        Without speed feedforward a P position loop trails the command by
        v/Kp. A drive that has it off (the factory setting) would otherwise
        trip the abort on the very first move.
        """
        cfg = self.cfg
        stim = cfg.stimulus
        kp = self._baseline.get("pos_gain_rad_s")
        if cfg.lag_feed_ratio <= 0 or stim is None or not kp or kp <= 0:
            return
        if "speed_ff_source" in self._baseline and "speed_ff_pct" in self._baseline:
            ff = self._baseline["speed_ff_pct"] if self._baseline["speed_ff_source"] else 0.0
        else:
            return  # the drive profile does not say: nothing to predict from
        v = stim.feed / 60.0
        lag = v / kp * max(0.0, 1.0 - ff / 100.0)
        limit = cfg.lag_feed_ratio * self._abort_ferr
        if lag <= limit or lag <= 0:
            return
        feed = stim.feed * limit / lag
        cfg.stimulus = replace(stim, feed=feed)
        self.journal.event(
            "baseline",
            "stimulus",
            f"speed feedforward is {ff:g}%: at F{stim.feed:g} the axis would trail "
            f"by about {lag:.3f} {self.unit} (speed / position gain), too close to "
            f"the {self._abort_ferr:g} {self.unit} abort limit. Test speed lowered "
            f"to F{feed:g} for this run",
            expected_lag=lag,
            feed_before=stim.feed,
            feed=feed,
        )

    def _speed_ff_target(
        self, points: List[Tuple[float, float]], tr: TrackingMetrics
    ) -> float:
        """Speed FF % at which the cruise lag should be zero.

        lag(ff) = v (1 - ff/100) / Kp + c is a straight line in ff. With two
        measured points the line is taken from them (secant); with one, its
        slope -v / (100 Kp) comes from the model.
        """
        ff1, lag1 = points[-1]
        if len(points) >= 2:
            ff0, lag0 = points[-2]
            if abs(ff1 - ff0) >= 0.5 and (lag0 - lag1) * (ff1 - ff0) > 0:
                return ff1 + (ff1 - ff0) * lag1 / (lag0 - lag1)
        kp = self._current.get("pos_gain_rad_s", 0.0)
        if kp <= 0 or tr.v_cruise <= 0:
            return ff1
        return ff1 + 100.0 * lag1 * kp / tr.v_cruise

    def _speed_ff_verdict(
        self, m: Measurement, ref: Measurement, allowed_overshoot: float
    ) -> Tuple[str, str]:
        """("accept" | "overshoot" | "loud" | "stall" | "unstable", text).

        "loud": it tracks better but is much noisier at standstill (the
        rest-noise gate of the ladders, applied to feedforward and its filter
        too). Not an improvement."""
        cfg = self.cfg
        if m.unstable or m.tracking is None or ref.tracking is None:
            return "unstable", m.unstable_why or "no usable move in the capture"
        mt, rt = m.tracking, ref.tracking
        gain = (
            (rt.move_score - mt.move_score) / rt.move_score * 100.0
            if rt.move_score > 0
            else 0.0
        )
        word = "better" if gain >= 0 else "worse"
        text = (
            f"error while moving {abs(gain):.1f}% {word}, lag {mt.cruise_lag:+.5f}, "
            f"past target {mt.overshoot:.5f} (allowed {allowed_overshoot:.5f})"
        )
        if mt.overshoot > allowed_overshoot:
            return "overshoot", text
        loud = self._too_loud(m)
        if loud:
            return "loud", f"{text}; {loud}"
        if gain >= max(cfg.speed_ff_improve_min_pct, self._improve_pct):
            return "accept", text
        return "stall", text

    def _phase_speed_ff(self, ref: Measurement, trim: bool) -> MeasureGen:
        """Speed feedforward, in two passes.

        First pass (before the gain ladders): step toward zero cruise lag.
        The loops are still soft, so the axis may run a little past the
        target at the end of a move; that is allowed up to a fraction of the
        lag being removed, because the ladders cannot see the speed loop
        through a position loop that is busy with v/Kp of lag.

        Trim (after the ladders): the strict overshoot limit applies. Too
        much overshoot takes feedforward back down; otherwise it is stepped
        to zero lag again, and the filter gets one try either way.
        """
        cfg = self.cfg
        # The trim shares the "feedforward" step with torque FF (one step on
        # the UI's timeline, after the ladders).
        phase = "feedforward" if trim else "speed_ff"
        key, fkey, skey = "speed_ff_pct", "speed_ff_filter_hz", "speed_ff_source"
        if not cfg.speed_ff_enabled or self._sff_gave_up:
            return ref
        if not self._writable([key]) or skey not in self._current:
            if not trim:
                self.journal.event(
                    phase, "skip", "this drive profile maps no speed feedforward"
                )
            return ref
        if ref.tracking is None:
            self.journal.event(phase, "skip", "no usable move in the last capture")
            return ref

        if not self._current.get(skey):
            if not cfg.speed_ff_switch_on or not self._writable([skey]):
                if not trim:
                    self.journal.event(
                        phase,
                        "skip",
                        "speed FF is switched off on the drive and "
                        "speed_ff_switch_on is false; left alone",
                    )
                return ref
            on = float(getattr(self.io, "speed_ff_source_on", 1.0))
            # 0 % first: switching on must not change how the axis moves.
            self._write_values(phase, {key: 0.0, skey: on})
            self.journal.event(
                phase,
                "switch-on",
                f"speed FF was off: source set to {on:g} at 0% (no effect yet)",
            )

        lo = max(0.0, self._pmin(key))
        hi = min(cfg.speed_ff_max_pct, self._pmax(key))
        if self._sff_overshoot_limit is None:
            # Strict limit: what the axis did before any feedforward change,
            # plus the allowance.
            self._sff_overshoot_limit = ref.tracking.overshoot + cfg.speed_ff_overshoot_max
        strict = self._sff_overshoot_limit
        allowed = strict
        if not trim:
            allowed += cfg.speed_ff_first_pass_overshoot * abs(ref.tracking.cruise_lag)
        self.journal.event(
            phase,
            "start",
            f"speed FF {'trim' if trim else 'first pass'} from {self._current[key]:g}% "
            f"(lag {ref.tracking.cruise_lag:+.5f} {self.unit} at "
            f"{ref.tracking.v_cruise:g} {self.unit}/s, limit {hi:g}%, may end a move "
            f"{allowed:.5f} {self.unit} past the target)",
        )

        reduced = False
        if trim:
            down = max(1.0, cfg.speed_ff_step_pct / 2.5)
            for step in range(1, cfg.max_steps_per_phase + 1):
                cur = self._current[key]
                if ref.tracking is None or ref.tracking.overshoot <= allowed or cur <= lo + 0.5:
                    break
                self._check_cancel()
                cand = round(max(lo, cur - down), 1)
                self._progress(phase, f"step {step}: speed FF {cand:g}% (was {cur:g})")
                self._write_values(phase, {key: cand})
                m = yield from self._measure(f"sff_{cand:g}pct")
                if (
                    m.unstable
                    or m.tracking is None
                    or m.tracking.overshoot >= ref.tracking.overshoot
                ):
                    self.journal.event(
                        phase,
                        "stall",
                        f"{cand:g}% did not shorten the overshoot "
                        f"({m.summary(False)}); back to {cur:g}%",
                    )
                    self._write_values(phase, {key: cur})
                    break
                self.journal.event(
                    phase,
                    "reduce",
                    f"{cand:g}%: past target {m.tracking.overshoot:.5f} "
                    f"(was {ref.tracking.overshoot:.5f}, allowed {allowed:.5f})",
                )
                ref = m
                reduced = True
                # The higher feedforward scored better and overshot: it must
                # not come back as "best step".
                self._best_score = math.inf
                self._best_values = {}
                self._update_best(m)

        points: List[Tuple[float, float]] = [(self._current[key], ref.tracking.cruise_lag)]
        bisected = False
        for step in range(1, cfg.max_steps_per_phase + 1):
            if reduced:
                break
            self._check_cancel()
            cur = self._current[key]
            target = self._speed_ff_target(points, ref.tracking)
            cand = min(cur + cfg.speed_ff_step_pct, max(cur - cfg.speed_ff_step_pct, target))
            cand = round(min(hi, max(lo, cand)), 1)
            if abs(cand - cur) < 0.5:
                self.journal.event(phase, "done", f"speed FF settled at {cur:g}%")
                break
            while True:
                self._progress(phase, f"step {step}: speed FF {cand:g}% (was {cur:g})")
                self._write_values(phase, {key: cand})
                m = yield from self._measure(f"sff_{cand:g}pct")
                verdict, text = self._speed_ff_verdict(m, ref, allowed)
                if verdict == "overshoot" and not bisected and abs(cand - cur) >= 2.0:
                    # Half the step, once: the limit is somewhere in between.
                    bisected = True
                    self.journal.event(
                        phase, "overshoot", f"{cand:g}%: {text}; trying half the step"
                    )
                    cand = round((cur + cand) / 2.0, 1)
                    continue
                break
            if verdict == "accept":
                self.journal.event(phase, "accept", f"{cand:g}% accepted: {text}")
                points.append((cand, m.tracking.cruise_lag))  # type: ignore[union-attr]
                ref = m
                self._update_best(m)
                if bisected:
                    break
                continue
            self.journal.event(
                phase,
                "backoff" if verdict in ("unstable", "overshoot", "loud") else "stall",
                f"{cand:g}%: {text}; back to {cur:g}%",
            )
            self._write_values(phase, {key: cur})
            break

        if self._current[key] <= 0.05 and not self._baseline.get(skey):
            # Nothing gained: leave the drive's switch as it was found.
            self._write_values(phase, {skey: self._baseline[skey], key: self._baseline[key]})
            self.journal.event(phase, "switch-off", "no speed FF kept: source switched off again")
            self._sff_gave_up = True
            return ref
        if trim and cfg.speed_ff_filter_tune and self._writable([fkey]):
            ref = yield from self._speed_ff_filter(phase, ref, allowed)
        return ref

    def _speed_ff_filter(self, phase: str, ref: Measurement, allowed: float) -> MeasureGen:
        """One-knob hill climb on the speed FF filter cutoff: up, else down."""
        cfg = self.cfg
        key = "speed_ff_filter_hz"
        lo = max(cfg.speed_ff_filter_min_hz, self._pmin(key))
        hi = min(cfg.speed_ff_filter_max_hz, self._pmax(key))
        if not lo <= self._current[key] <= hi:
            return ref  # outside the search range: somebody chose it on purpose
        ratio = max(cfg.speed_ff_filter_step_ratio, 1.05)
        for r in (ratio, 1.0 / ratio):
            moved = False
            for _ in range(3):
                self._check_cancel()
                cur = self._current[key]
                cand = float(round(min(hi, max(lo, cur * r))))
                if abs(cand - cur) < 1.0:
                    break
                self._progress(phase, f"speed FF filter {cand:g} Hz (was {cur:g})")
                self._write_values(phase, {key: cand})
                m = yield from self._measure(f"sff_filter_{cand:g}hz")
                verdict, text = self._speed_ff_verdict(m, ref, allowed)
                if verdict == "accept":
                    self.journal.event(phase, "accept", f"filter {cand:g} Hz accepted: {text}")
                    ref = m
                    self._update_best(m)
                    moved = True
                    continue
                self.journal.event(
                    phase,
                    "backoff" if verdict in ("unstable", "overshoot", "loud") else "stall",
                    f"filter {cand:g} Hz: {text}; back to {cur:g} Hz",
                )
                self._write_values(phase, {key: cur})
                break
            if moved:
                break
        return ref

    def _phase_feedforward(self, ref: Measurement) -> MeasureGen:
        """Hill-climb torque FF % (up, then down if up did not help)."""
        cfg = self.cfg
        key = "torque_ff_pct"
        if not cfg.ff_enabled:
            return ref
        if not self._writable([key]) or not self._current.get("torque_ff_source"):
            self.journal.event(
                "feedforward",
                "skip",
                "torque FF source is off or torque_ff_pct unreadable; "
                "the tuner does not switch FF on",
            )
            return ref
        lo = max(cfg.ff_min_pct, self._pmin(key))
        hi = min(cfg.ff_max_pct, self._pmax(key))
        self.journal.event(
            "feedforward", "start",
            f"torque FF {self._current[key]:g}% (search {lo:g}-{hi:g}%)",
        )
        for ratio in (cfg.ff_step_ratio, 1.0 / cfg.ff_step_ratio):
            moved = False
            for step in range(1, cfg.max_steps_per_phase + 1):
                self._check_cancel()
                cur = self._current[key]
                cand = round(min(hi, max(lo, cur * ratio)), 1)
                if abs(cand - cur) < 0.5:
                    break
                self._progress(
                    "feedforward", f"step {step}: torque FF {cand:g}% (was {cur:g})"
                )
                self._write_values("feedforward", {key: cand})
                m = yield from self._measure(f"ff_{cand:g}pct")
                if m.unstable:
                    self.journal.event(
                        "feedforward", "backoff",
                        f"{cand:g}% unstable ({m.unstable_why}); back to {cur:g}%",
                    )
                    self._write_values("feedforward", {key: cur})
                    break
                if self._improved(m, ref, max(cfg.ff_improve_min_pct, self._improve_pct)):
                    self.journal.event(
                        "feedforward", "accept",
                        f"{cand:g}% accepted ({m.summary(False)})",
                    )
                    ref = m
                    self._update_best(m)
                    moved = True
                else:
                    self.journal.event(
                        "feedforward", "stall",
                        f"{cand:g}% no better; back to {cur:g}%",
                    )
                    self._write_values("feedforward", {key: cur})
                    break
            if moved:
                break
        return ref

    def _phase_verify_positions(
        self, final_m: Optional[Measurement], outcome: str
    ) -> Tuple[Optional[Measurement], str]:
        """Re-verify at other points along travel; always return to start."""
        cfg = self.cfg
        state = self.io.axis_state()
        start = state.get("position")
        lo, hi = state.get("min_limit"), state.get("max_limit")
        if start is None or lo is None or hi is None:
            self.journal.event(
                "verify", "skip", "multi-position verify needs a travel window"
            )
            return final_m, outcome
        reach = abs(self._signed_stroke) + 1.0
        feed = max(cfg.stimulus.feed / 2.0, 1.0)
        failed: Optional[str] = None
        try:
            for off in cfg.verify_offsets:
                self._check_cancel()
                if self._vertical and off < 0:
                    self.journal.event(
                        "verify", "skip", f"offset {off:g} refused (down on a vertical axis)"
                    )
                    continue
                target = start + off
                if not (lo + reach <= target <= hi - reach):
                    self.journal.event(
                        "verify", "skip",
                        f"offset {off:+g} -> {target:.2f} outside limits "
                        f"less stroke [{lo + reach:.2f}, {hi - reach:.2f}]",
                    )
                    continue
                self._progress("verify", f"moving to {cfg.axis}{target:.2f}")
                yield MoveRequest(target, feed)
                m = yield from self._measure(f"verify_pos{off:+g}")
                self.journal.event("verify", "position", m.summary(), offset=off)
                if m.unstable:
                    failed = f"unstable at offset {off:+g}: {m.unstable_why}"
                    break
        finally:
            try:
                yield MoveRequest(start, feed)
            except (OneClickCancelled, GeneratorExit):
                raise
            except Exception as exc:
                self.journal.event("verify", "warning", f"return to start failed: {exc}")
        if failed is None:
            return final_m, outcome
        self.journal.event(
            "verify", "revert", failed + "; restoring baseline (tune only "
            "held at one spot)"
        )
        self._revert_to_baseline("verify")
        m3 = yield from self._measure("verify_baseline")
        return m3, "revert_baseline"

    def _phase_verify(
        self, ref: Measurement
    ) -> Tuple[Optional[Measurement], str]:
        """Final confirmation measure; one backoff attempt, else salvage best."""
        self._progress("verify", "verifying final tune...")
        m = yield from self._measure("verify")
        if not m.unstable:
            self.journal.event("verify", "ok", m.summary())
            self._update_best(m)
            return m, "pass"

        self.journal.event(
            "verify",
            "warning",
            f"final tune unstable on verify ({m.unstable_why}); backing off "
            f"speed & position by {self.cfg.backoff_ratio:g}x",
        )
        soft = {
            "speed_gain_hz": max(
                self._pmin("speed_gain_hz"),
                self._current["speed_gain_hz"] * self.cfg.backoff_ratio,
            ),
            "pos_gain_rad_s": max(
                self._pmin("pos_gain_rad_s"),
                self._current["pos_gain_rad_s"] * self.cfg.backoff_ratio,
            ),
        }
        self._write_values("verify", soft)
        m2 = yield from self._measure("verify_backoff")
        if not m2.unstable:
            self.journal.event(
                "verify", "ok", f"stable after backoff ({m2.summary(False)})"
            )
            self._update_best(m2)
            return m2, "pass"

        if self._keep_best_after_verify_failure(verify_m=m, backoff_m=m2):
            salvage_m = yield from self._measure("verify_best")
            self.journal.event("verify", "best-check", salvage_m.summary())
            # Keep-best exists for the harmless-HF false positive (2026-07-12
            # X). Any other failure on the re-check (ring, resonance, torque,
            # standstill noise, abort) means the best step is not safe.
            hard = [
                r.strip()
                for r in (salvage_m.unstable_why or "").split(";")
                if r.strip() and not r.strip().startswith("HF energy")
            ]
            if not (salvage_m.unstable and hard):
                self._update_best(salvage_m)
                return salvage_m, "keep_best"
            self.journal.event(
                "verify",
                "best-rejected",
                "best step failed its re-check: " + "; ".join(hard),
            )

        self.journal.event(
            "verify",
            "revert",
            "still unstable after backoff and no salvageable best step; "
            "restoring baseline",
        )
        self._revert_to_baseline("verify")
        m3 = yield from self._measure("verify_baseline")
        self.journal.event("verify", "baseline-check", m3.summary())
        return m3, "revert_baseline"

    # -- primitives -----------------------------------------------------------

    def _measure_baseline(self) -> MeasureGen:
        """Measure the baseline N times; spread sets the improvement bar."""
        cfg = self.cfg
        n = max(1, int(cfg.baseline_repeats))
        for i in range(max(0, int(cfg.baseline_warmup))):
            w = yield from self._measure(f"warmup_{i + 1}")
            self.journal.event(
                "baseline", "warmup", f"warm-up move (not scored): {w.summary()}"
            )
        ms: List[Measurement] = []
        for i in range(n):
            m_i = yield from self._measure("baseline" if n == 1 else f"baseline_{i + 1}")
            ms.append(m_i)
        if any(m.unstable for m in ms):
            worst = next(m for m in ms if m.unstable)
            self.journal.event(
                "baseline", "unstable", f"baseline repeat unstable: {worst.summary()}"
            )
            base = worst
        else:
            ordered = sorted(ms, key=lambda m: m.score)
            base = ordered[len(ordered) // 2]  # median
        if n > 1:
            scores = [m.score for m in ms]
            med = base.score if base.score > 0 else max(scores)
            spread_pct = (max(scores) - min(scores)) / med * 100.0 if med > 0 else 0.0
            self._improve_pct = min(
                cfg.max_noise_threshold_pct,
                max(cfg.improvement_min_pct, cfg.noise_k * spread_pct),
            )
            self.journal.event(
                "baseline",
                "noise",
                f"baseline spread {spread_pct:.1f}% over {n} runs -> a step must "
                f"improve the score by >= {self._improve_pct:.1f}%",
                scores=scores,
                spread_pct=spread_pct,
                improve_pct=self._improve_pct,
            )
        noises = sorted(m.rest_noise_pct for m in ms if m.rest_noise_pct is not None)
        if noises:
            self._rest_noise_ref = noises[len(noises) // 2]
            limit = self._rest_noise_limit()
            self.journal.event(
                "baseline",
                "rest-noise",
                f"torque noise at standstill {self._rest_noise_ref:.2f}% of rated"
                + (
                    f" -> a step louder than {limit:.2f}% is refused"
                    if limit is not None
                    else " (gate off)"
                ),
                rest_noise_pct=self._rest_noise_ref,
                limit_pct=limit,
            )
        racks = sorted(m.racking_peak for m in ms if m.racking_peak is not None)
        if racks:
            self._racking_ref = racks[len(racks) // 2]
            self._racking_spread = racks[-1] - racks[0]
            limit = self._racking_limit()
            self.journal.event(
                "baseline",
                "racking",
                f"racking peak {self._racking_ref * 1000:.1f} thousandths of {self.unit}"
                + (f" -> a step above {limit * 1000:.1f} is refused" if limit is not None else " (gate off)"),
                racking_peak=self._racking_ref,
                limit=limit,
            )
        if cfg.rest_capture_s > 0 and not cfg.dry_run:
            self._rest_baseline = yield from self._rest_stats("baseline")
        return base

    def _speed_update(self, speed: float, start_filter: Optional[float], movable: bool) -> Dict[str, float]:
        """The write for one speed step: the speed gain, and the torque filter
        raised to speed / speed_vs_filter_cap when that is above where it
        started. The filter is never set below its starting value."""
        update = {"speed_gain_hz": speed}
        if movable and start_filter:
            need = speed * max(self.cfg.torque_filter_ratio, 1.0 / self.cfg.speed_vs_filter_cap)
            want = max(float(start_filter), math.ceil(need))
            want = min(want, self.cfg.torque_filter_max_hz, self._pmax(FILTER_KEY))
            if abs(want - self._current.get(FILTER_KEY, want)) > 0.5:
                update[FILTER_KEY] = float(want)
        return update

    def _speed_back(self, speed: float, prev_filter: Optional[float], movable: bool) -> Dict[str, float]:
        """Undo one speed step: the speed gain and, if it moved, the filter."""
        update = {"speed_gain_hz": speed}
        if movable and prev_filter is not None and abs(self._current.get(FILTER_KEY, prev_filter) - prev_filter) > 0.5:
            update[FILTER_KEY] = float(prev_filter)
        return update

    # START rest-noise gate (REVERT: rest_noise_max_ratio = 0)
    def _rest_noise_limit(self) -> Optional[float]:
        cfg = self.cfg
        ref = getattr(self, "_rest_noise_ref", None)
        if cfg.rest_noise_max_ratio <= 0:
            return None
        cap = float(getattr(cfg, "rest_noise_max_pct", 0.0) or 0.0)
        limit = None if ref is None else max(cfg.rest_noise_max_ratio * ref, cfg.rest_noise_floor_pct)
        if cap > 0:
            limit = cap if limit is None else min(limit, cap)
        return limit

    def _too_loud(self, m: Measurement) -> str:
        """Why this step must be put back without counting as ringing (too
        noisy at standstill, or a ganged axis racked), or '' when it is fine."""
        why = [w for w in (self._too_noisy(m), self._too_racked(m.racking_peak)) if w]
        return "; ".join(why)

    def _too_noisy(self, m: Measurement) -> str:
        """Why this step is too noisy at standstill, or '' when it is fine."""
        limit = self._rest_noise_limit()
        if limit is None or m.rest_noise_pct is None or m.rest_noise_pct <= limit:
            return ""
        cap = float(getattr(self.cfg, "rest_noise_max_pct", 0.0) or 0.0)
        ref = getattr(self, "_rest_noise_ref", None)
        if cap > 0 and limit >= cap - 1e-12:
            how = "the limit from your feedback"
        else:
            how = (
                f"{self.cfg.rest_noise_max_ratio:g} x the baseline's "
                f"{ref:.2f}%, at least {self.cfg.rest_noise_floor_pct:g}%"
            )
        return (
            f"torque noise at standstill {m.rest_noise_pct:.2f}% is above "
            f"{limit:.2f}% ({how})"
        )

    # START racking gate (REVERT: racking_gate_ratio = 0)
    def _racking_limit(self) -> Optional[float]:
        cfg = self.cfg
        ref = getattr(self, "_racking_ref", None)
        if cfg.racking_gate_ratio <= 0 or ref is None:
            return None
        return ref + max(2.0 * self._racking_spread, cfg.racking_gate_ratio * ref, cfg.racking_gate_floor)

    def _too_racked(self, racking_peak: Optional[float]) -> str:
        """Why the two sides of a ganged axis drifted too far apart, or ''."""
        limit = self._racking_limit()
        if limit is None or racking_peak is None or racking_peak <= limit:
            return ""
        return f"racking {racking_peak * 1000:.1f} above {limit * 1000:.1f} (baseline {self._racking_ref * 1000:.1f})"
    # END racking gate

    def _ladder_steps(self, cur: float, cap: float, ratio: float) -> int:
        """Steps a ladder may take: enough to reach its cap from here."""
        cfg = self.cfg
        need = 0
        if cur > 0 and cap > cur and ratio > 1.0:
            need = int(math.ceil(math.log(cap / cur) / math.log(ratio)))
        return max(1, min(max(cfg.max_steps_per_phase, need), max(cfg.max_steps_per_phase, cfg.ladder_steps_limit)))
    # END rest-noise gate

    def _margin_target(self, key: str, unstable_value: float, cur: float) -> float:
        """Gain to settle on after `unstable_value` rang: margin x first ring."""
        self._first_unstable.setdefault(key, unstable_value)
        first = self._first_unstable[key]
        target = min(
            cur,
            max(self._pmin(key), self.cfg.margin_ratio * first),
        )
        # A "best" step remembered above the margin must never be restored.
        if self._best_values.get(key, -math.inf) > target + 1e-6:
            self.journal.event(
                "margin",
                "best-reset",
                f"best step had {key}={self._best_values[key]:g} above the "
                f"margin {target:g}; it can no longer be kept",
            )
            self._best_values = {}
            self._best_score = math.inf
        return target

    def _rest_stats(self, label: str) -> Generator[Any, Any, Optional[Dict[str, float]]]:
        try:
            data = yield RestRequest(label, self.cfg.rest_capture_s)
        except (OneClickCancelled, GeneratorExit):
            raise
        except Exception as exc:
            self.journal.event("rest", "warning", f"standstill capture failed: {exc}")
            return None
        if data is None:
            return None
        ferr = data.get("ferr") if data.get("ferr") is not None else []
        tq = data.get("torque_pct") if data.get("torque_pct") is not None else []
        stats = {
            "ferr_rms": _rms(ferr),
            "ferr_peak": _peak(ferr),
            # AC rms: steady holding torque (gravity on Z) is not hiss
            "torque_rms_pct": _ac_rms(tq),
            "torque_mean_pct": _mean(tq),
            "torque_peak_pct": _peak(tq),
            "n": float(len(ferr)),
        }
        self.journal.event(
            "rest",
            "standstill",
            f"{label}: rest FERR rms {stats['ferr_rms']:.5f} {self.unit}, "
            f"torque rms {stats['torque_rms_pct']:.2f}% "
            f"(about mean {stats['torque_mean_pct']:.1f}%)",
            **stats,
        )
        return stats

    def _rest_check(self, label: str) -> Generator[Any, Any, str]:
        """'' if standstill noise is acceptable, else the reason."""
        cfg = self.cfg
        if cfg.rest_capture_s <= 0 or cfg.dry_run:
            return ""
        stats = yield from self._rest_stats(label)
        if stats is None:
            return ""
        why = []
        if stats["torque_rms_pct"] > cfg.rest_torque_rms_max_pct:
            why.append(
                f"standstill torque rms {stats['torque_rms_pct']:.1f}% "
                f"> {cfg.rest_torque_rms_max_pct:g}%"
            )
        if stats["ferr_rms"] > cfg.rest_ferr_rms_max:
            why.append(
                f"standstill FERR rms {stats['ferr_rms']:.5f} {self.unit} "
                f"> {cfg.rest_ferr_rms_max:g}"
            )
        return "; ".join(why)

    def _gate_min_hz(self) -> float:
        """Lowest frequency the stability gate treats as a possible resonance.

        The stimulus pulse train forces FERR content up to roughly
        ``gate_min_hz_factor / leg_time`` - flagging those harmonics as
        "resonance" would block the ladder on short/fast strokes.
        """
        cfg = self.cfg
        leg = max(cfg.stimulus.leg_time_s(), 1e-3)
        return min(
            cfg.gate_min_hz_cap,
            max(cfg.gate_min_hz_floor, cfg.gate_min_hz_factor / leg),
        )

    def _classify(
        self,
        report: Optional[ResonanceReport],
        meta: Dict[str, Any],
        label: str = "",
    ) -> Tuple[bool, str]:
        """Engine's own stability gate (report.stable is too twitchy on
        near-silent buffers - tiny spectral peaks must not block the ladder)."""
        if label.startswith("verify"):
            return self._classify_verify(report, meta)
        cfg = self.cfg
        reasons: List[str] = []
        if meta.get("aborted"):
            reasons.append(f"move aborted: {meta.get('abort_reason')}")
        if report is not None:
            if report.n_samples < 64:
                reasons.append(f"short buffer ({int(report.n_samples)})")
            dom = report.dominant
            amp_floor = max(
                cfg.min_resonance_amplitude,
                cfg.resonance_vs_rms * float(report.rms),
            )
            if (
                dom is not None
                and dom.prominence >= cfg.min_prominence_ratio
                and dom.magnitude >= amp_floor
            ):
                reasons.append(
                    f"resonance peak {dom.freq_hz:.1f} Hz "
                    f"(mag {dom.magnitude:.4g}, x{dom.prominence:.1f} floor, "
                    f"amp floor {amp_floor:.4g})"
                )
            if (
                report.hf_energy_ratio >= cfg.hf_fail
                and report.rms >= cfg.min_meaningful_rms
            ):
                reasons.append(f"HF energy {report.hf_energy_ratio:.0%}")
            if (
                report.ring_score >= cfg.ring_fail
                and report.rms >= cfg.min_meaningful_rms
            ):
                reasons.append(f"ring score {report.ring_score:.2f}")
        elif not meta.get("aborted"):
            reasons.append("no FFT report")
        return (bool(reasons), "; ".join(reasons))

    def _classify_verify(
        self, report: Optional[ResonanceReport], meta: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Verify gate: hard-fail real resonance/ring/abort; HF is relative."""
        cfg = self.cfg
        reasons: List[str] = []
        if meta.get("aborted"):
            reasons.append(f"move aborted: {meta.get('abort_reason')}")
        if report is not None:
            if report.n_samples < 64:
                reasons.append(f"short buffer ({int(report.n_samples)})")
            dom = report.dominant
            amp_floor = max(
                cfg.min_resonance_amplitude,
                cfg.resonance_vs_rms * float(report.rms),
            )
            if (
                dom is not None
                and dom.prominence >= cfg.min_prominence_ratio
                and dom.magnitude >= amp_floor
            ):
                reasons.append(
                    f"resonance peak {dom.freq_hz:.1f} Hz "
                    f"(mag {dom.magnitude:.4g}, x{dom.prominence:.1f} floor, "
                    f"amp floor {amp_floor:.4g})"
                )
            if (
                report.ring_score >= cfg.ring_fail
                and report.rms >= cfg.min_meaningful_rms
            ):
                reasons.append(f"ring score {report.ring_score:.2f}")
            score = float(report.peak_abs) + SCORE_RMS_WEIGHT * float(report.rms)
            baseline_hf = self._baseline_hf if self._baseline_hf is not None else 0.0
            hf_limit = max(cfg.hf_fail, baseline_hf + cfg.verify_hf_margin)
            if (
                report.hf_energy_ratio >= hf_limit
                and report.rms >= cfg.min_meaningful_rms
            ):
                beats_baseline = (
                    self._baseline_score is not None
                    and score < self._baseline_score * 0.99
                )
                if not beats_baseline:
                    reasons.append(
                        f"HF energy {report.hf_energy_ratio:.0%} "
                        f"(verify limit {hf_limit:.0%})"
                    )
        elif not meta.get("aborted"):
            reasons.append("no FFT report")
        return (bool(reasons), "; ".join(reasons))

    def _improved(
        self, m: Measurement, ref: Measurement, min_pct: float
    ) -> bool:
        if ref.score <= 0:
            return m.score < ref.score
        return m.score <= ref.score * (1.0 - min_pct / 100.0)

    def _update_best(self, m: Measurement) -> None:
        if m.unstable:
            return
        for key, first in self._first_unstable.items():
            if self._current.get(key, 0.0) > self.cfg.margin_ratio * first + 1e-6:
                return  # above the margin: never a candidate
        if m.score < self._best_score:
            self._best_score = m.score
            self._best_values = {
                k: self._current[k] for k in TOUCHABLE_KEYS if k in self._current
            }

    def _restore_campaign_values(
        self, phase: str, target: Dict[str, float]
    ) -> None:
        keys = self._writable([k for k in TOUCHABLE_KEYS if k in target])
        updates = {
            k: float(target[k])
            for k in keys
            if abs(float(target[k]) - float(self._current.get(k, float("nan"))))
            > 1e-9
        }
        if updates:
            self._write_values(phase, updates)

    def _keep_best_after_verify_failure(
        self, verify_m: Measurement, backoff_m: Measurement
    ) -> bool:
        if not self._best_values or self._baseline_score is None:
            return False
        if self._best_score >= math.inf:
            return False
        improvement = (
            (self._baseline_score - self._best_score)
            / self._baseline_score
            * 100.0
        )
        if improvement < self.cfg.keep_best_min_improve_pct:
            self.journal.event(
                "verify",
                "no-salvage",
                f"verify failed but best only improved {improvement:.1f}% "
                f"(need >={self.cfg.keep_best_min_improve_pct:g}%); reverting",
            )
            return False
        backoff_note = (
            backoff_m.abort_reason
            if backoff_m.aborted
            else backoff_m.unstable_why
        )
        self.journal.event(
            "verify",
            "keep-best",
            f"verify unstable ({verify_m.unstable_why}); "
            f"backoff failed ({backoff_note}); restoring best stable step "
            f"({improvement:.1f}% better than baseline)",
            best_score=self._best_score,
            baseline_score=self._baseline_score,
            best_values={k: self._best_values[k] for k in sorted(self._best_values)},
            verify_score=verify_m.score,
            backoff_score=backoff_m.score,
        )
        self._restore_campaign_values("verify", self._best_values)
        return True

    def _notch_speed_cap(self) -> float:
        """Speed gain allowed by a notch that is in (notch_speed_ratio)."""
        ratio = self.cfg.notch_speed_ratio
        freq = self._current.get("notch_freq_hz", self._notch_off)
        if ratio <= 0 or freq >= self._notch_off - 0.5:
            return math.inf
        return freq / ratio

    def _try_notch(self, phase: str, m: Measurement) -> bool:
        """Write the 3rd manual notch at the dominant FFT peak, if sensible."""
        cfg = self.cfg
        if not cfg.allow_notch or self._notch_attempted:
            return False
        if m.dominant_hz is None or not (cfg.notch_min_hz <= m.dominant_hz <= cfg.notch_max_hz):
            return False
        ringing_gain = self._current.get("speed_gain_hz", 0.0)
        if cfg.notch_speed_ratio > 0 and (
            m.dominant_hz / cfg.notch_speed_ratio <= cfg.margin_ratio * ringing_gain
        ):
            self._notch_attempted = True
            self.journal.event(
                phase,
                "notch-skip",
                f"a notch at {m.dominant_hz:.0f} Hz would hold the speed gain under "
                f"{m.dominant_hz / cfg.notch_speed_ratio:.1f} Hz, lower than backing off "
                f"to {cfg.margin_ratio:g} x {ringing_gain:g} Hz; not placed",
            )
            return False
        current_freq = self._current.get("notch_freq_hz", self._notch_off)
        if current_freq < self._notch_off - 0.5:
            self.journal.event(
                phase,
                "notch-skip",
                f"the manual notch is already in use at {current_freq:g} Hz; "
                "not overwriting it",
            )
            self._notch_attempted = True
            return False
        self._notch_attempted = True
        suggestion = suggest_manual_notch(
            m.dominant_hz,
            width_pct=cfg.notch_width_pct,
            depth_pct=cfg.notch_depth_pct,
            disabled_hz=self._notch_off,
        )
        self.journal.event(
            phase,
            "notch",
            f"trying a notch at {m.dominant_hz:.0f} Hz "
            f"(width {cfg.notch_width_pct:g}%, depth {cfg.notch_depth_pct:g}%)",
            suggestion=suggestion,
        )
        self._write_values(phase, suggestion)
        self._notch_applied = True
        return True

    def _revert_notch(self, phase: str) -> None:
        if not self._notch_applied:
            return
        restore = {
            k: self._baseline[k] for k in NOTCH_KEYS if k in self._baseline
        }
        if restore:
            self.journal.event(
                phase, "notch-revert", "notch did not help; restoring", **restore
            )
            self._write_values(phase, restore)
        self._notch_applied = False

    def _revert_to_baseline(self, phase: str) -> None:
        """Best-effort restore of every touched SDO to its baseline value."""
        self._phase_at = None  # marks can no longer change this run
        if self.cfg.dry_run or not self._touched:
            return
        restore = {
            k: self._baseline[k]
            for k in sorted(self._touched)
            if k in self._baseline
        }
        if not restore:
            return
        self.journal.event(
            phase,
            "revert",
            "restoring baseline values for touched keys",
            values=restore,
        )
        try:
            self._write_values(phase, restore)
            self.journal.event(phase, "revert-ok", "baseline restored")
        except ReenableError as exc:
            failed = list((exc.result or {}).get("failed") or [])
            if not failed:
                # Written. The drive staying off after a stop is expected.
                for key, value in restore.items():
                    self._current[key] = float(value)
                self.journal.event(
                    phase, "revert-ok", f"baseline restored; the drive was left off ({exc})"
                )
                return
            self._revert_failed(phase, restore, exc)
        except Exception as exc:
            self._revert_failed(phase, restore, exc)

    def _revert_failed(self, phase: str, restore: Dict[str, float], exc: BaseException) -> None:
        # This is the one place we must scream: drive may hold a mix.
        self.journal.event(
            phase,
            "CRITICAL",
            "REVERT FAILED; drive may hold a mixed tune. Restore these "
            "values by hand (Parameters page, or restore the "
            "pre_one_click backup): "
            + ", ".join(f"{k}={v:g}" for k, v in restore.items())
            + f" | error: {exc}",
        )

    def _save_final_preset(self) -> Optional[str]:
        try:
            name = self.io.save_backup(
                "one_click", f"one-click auto-tune result ({self.cfg.profile})"
            )
            self.journal.event("finalize", "preset", f"final tune saved as backup {name}")
            return name
        except Exception as exc:  # noqa: BLE001
            self.journal.event("finalize", "warning", f"could not save final backup: {exc}")
            return None

    def _finalize(self, result: OneClickResult) -> None:
        result.measurements = self._measure_count
        self.journal.finalize(
            result.status,
            {
                "reason": result.reason,
                "baseline_score": result.baseline_score,
                "final_score": result.final_score,
                "improvement_pct": result.improvement_pct,
                "baseline_values": result.baseline_values,
                "final_values": result.final_values,
                "measurements": result.measurements,
                "notch_applied": self._notch_applied,
                "preset": result.preset_name,
            },
        )
        self._progress("done", result.summary().splitlines()[0])

    # -- primitives -----------------------------------------------------------

    def _progress(self, phase: str, message: str) -> None:
        if self._progress_fn is None:
            return
        step = of = None
        found = re.match(r"step (\d+):", message)
        if found:
            step, of = int(found.group(1)), self.cfg.max_steps_per_phase
        try:
            self._progress_fn(phase, message, step, of)
        except Exception:  # noqa: BLE001 - UI problems never stop a campaign
            pass

    def _check_cancel(self) -> None:
        if self._cancel.is_set():
            raise OneClickCancelled()

    def _pmin(self, key: str) -> float:
        return float(self.io.param_limits(key)[0])

    def _pmax(self, key: str) -> float:
        return float(self.io.param_limits(key)[1])

    def _writable(self, keys: List[str]) -> List[str]:
        return [k for k in keys if k in self._ok_keys and self.io.is_writable(k)]

    def _write_values(self, phase: str, updates: Dict[str, float]) -> None:
        keys = self._writable(list(updates.keys()))
        dropped = [k for k in updates if k not in keys]
        if dropped:
            self.journal.event(
                phase,
                "warning",
                f"skipping non-writable / unread keys: {', '.join(dropped)}",
            )
        if not keys:
            raise OneClickError(f"nothing writable in update {sorted(updates)}; aborting")
        # Touched from the moment a write is attempted: a write can put the value
        # on the drive and still raise (lost reply, stop latched while the drive
        # was off for the write), and the revert must cover that key.
        self._touched.update(keys)
        result = self.io.write_params({k: float(updates[k]) for k in keys})
        self.journal.event(
            phase,
            "write",
            "SDO write " + ", ".join(f"{k}={updates[k]:g}" for k in keys),
            written=result.get("written"),
            failed=result.get("failed"),
            skipped=result.get("skipped"),
        )
        failed = result.get("failed") or []
        if failed:
            raise OneClickError(
                "SDO write failed: " + "; ".join(f"{k}: {err}" for k, err in failed)
            )
        stored = result.get("values") or {}
        for key in keys:
            self._current[key] = float(stored.get(key, updates[key]))

    def _measure(self, label: str) -> MeasureGen:
        """One stimulus move -> a scored, journaled Measurement."""
        self._check_cancel()
        self._measure_count += 1
        samples, meta = yield StimulusRequest(label)
        if meta.get("abort_reason") == "cancelled" or self._cancel.is_set():
            raise OneClickCancelled()
        m, context = self._score(label, samples, meta)
        if label.startswith("verify"):
            rest_why = yield from self._rest_check(label)
            if rest_why:
                m.unstable = True
                m.unstable_why = "; ".join(r for r in (m.unstable_why, rest_why) if r)
        self._publish(m, context)
        if not label.startswith(("warmup", "verify_pos")):
            self._history.append((m, self._phase_at or 0))
        if not m.unstable:  # after a ring the phase backs off first
            self._take_marks()
        return m

    # START marks during a run (REVERT: drop the _take_marks() call in _measure)
    def _take_marks(self) -> None:
        """Between two moves: apply the ceilings of new marks, and go back to
        an earlier step when the gains on the drive are above one of them."""
        if self._phase_at is None:
            return
        news: List[str] = []
        step = 0
        while True:
            try:
                limits, step = self._marks.get_nowait()
            except queue.Empty:
                break
            for key, (option, name, unit) in CEILING_OPTIONS.items():
                value = limits.get(option)
                if value is None or key not in self._current:
                    continue
                # Never below what this run has measured as stable: the drive
                # is only ever put back to a step that was played.
                known = [m.gains[key] for m, _ in self._history if not m.unstable and key in m.gains]
                value = max([float(value)] + ([min(known)] if known else []))
                if value >= self._held.get(key, math.inf) - 1e-9:
                    continue
                self._held[key] = value
                setattr(self.cfg, option, min(float(getattr(self.cfg, option)), value))
                news.append(f"{name} held at {value:.4g} {unit} or less")
        if not news:
            return
        self.journal.event(
            self._phase_name(), "hold", f"step {step} marked: " + ", ".join(news), step=step, held=dict(self._held)
        )
        if self._best_values and self._above_held(self._best_values):
            self._best_values, self._best_score = {}, math.inf
        if not self._above_held(self._current):
            return
        fits = [
            (m, phase)
            for m, phase in self._history
            if not m.unstable
            and not self._above_held(m.gains)
            and not self._too_loud(m)
            and all(
                m.gains.get(k, 0.0) <= self.cfg.margin_ratio * first + 1e-6
                for k, first in self._first_unstable.items()
            )
        ]
        if not fits:
            raise OneClickError(f"step {step} marked: no measured step is below it")
        back, phase = min(fits, key=lambda f: f[0].score)
        self.journal.event(
            self._phase_name(), "step-back", f"step {step} marked: back to the gains of {back.label}",
            step=step, values=back.gains,
        )
        # The tuning mode stays manual: only the gains go back.
        self._restore_campaign_values("mark", {k: v for k, v in back.gains.items() if k != MODE_KEY})
        self._notch_applied = self._notch_applied and any(
            abs(self._current.get(k, 0.0) - self._baseline.get(k, 0.0)) > 1e-9 for k in NOTCH_KEYS
        )
        self._best_values = {k: self._current[k] for k in TOUCHABLE_KEYS if k in self._current}
        self._best_score = back.score
        raise _StepBack(back, phase)

    def _above_held(self, gains: Dict[str, float]) -> bool:
        return any(gains.get(k, 0.0) > cap * (1 + 1e-6) for k, cap in self._held.items())

    def _phase_name(self) -> str:
        names = ("speed_ff", "speed", "position", "integral", "feedforward", "feedforward", "verify")
        return names[self._phase_at or 0]
    # END marks during a run

    def score_external(
        self, label: str, samples: Any, meta: Dict[str, Any]
    ) -> Measurement:
        """Score a capture the engine did not ask for (coordinator's final
        all-axes check). Journaled and published like any measurement, but it
        does not change the campaign state."""
        m, context = self._score(label, samples, meta, fatal=False)
        self._publish(m, context, remember=False)
        return m

    def _score(
        self, label: str, samples: Any, meta: Dict[str, Any], fatal: bool = True
    ) -> Tuple[Measurement, Dict[str, Any]]:
        cfg = self.cfg
        samples = np.asarray(samples, dtype=float)
        fs = float(meta.get("fs_hz") or 1000.0)
        torque = meta.get("torque_pct")
        pos_cmd = meta.get("pos_cmd")
        columns = {"ferr": samples, "torque_pct": torque, "cmd": pos_cmd}
        meta_journal = {k: v for k, v in meta.items() if k not in ("torque_pct", "pos_cmd")}
        if fatal and meta.get("capture_error"):
            self.journal.record_samples(label + "_INVALID", columns, fs)
            raise OneClickError(f"measurement {label!r} invalid: {meta['capture_error']}")
        if fatal and meta.get("machine_fault"):
            self.journal.record_samples(label + "_FAULT", columns, fs)
            self.journal.event(
                "measure", "fault", f"drive fault / bus stop during {label}", meta=meta_journal
            )
            raise OneClickError(
                f"drive fault or bus stop during {label!r} "
                f"({meta.get('machine_state') or meta.get('abort_reason')}); "
                "stopping the campaign; clear the fault before retrying"
            )
        torque_peak = (
            float(np.max(np.abs(torque))) if torque is not None and len(torque) else None
        )
        sens: Optional[SensitivityReport] = None
        if pos_cmd is not None and len(pos_cmd) == len(samples):
            try:
                sens = sensitivity(pos_cmd, samples, fs, nperseg=cfg.frf_nperseg)
            except Exception as exc:  # noqa: BLE001
                self.journal.event("measure", "warning", f"|S| failed: {exc}")

        report: Optional[ResonanceReport] = None
        gate_min_hz = self._gate_min_hz()
        try:
            report = analyze_ferr_resonance(
                samples,
                axis=cfg.axis,
                fs_hz=fs,
                min_hz=gate_min_hz,
                hf_fail=cfg.hf_fail,
                ring_fail=cfg.ring_fail,
                min_prominence_ratio=cfg.min_prominence_ratio,
            )
        except Exception as exc:  # noqa: BLE001
            self.journal.event("measure", "warning", f"FFT analysis failed: {exc}")

        # Stability is judged on the whole capture (above). The numbers a
        # step is accepted on leave out the first cycle: see
        # tracking.second_cycle_start. START score-skips-first-cycle
        scored, scored_cmd, skip = samples, pos_cmd, 0
        if cfg.score_skip_first_cycle and pos_cmd is not None and len(pos_cmd) == len(samples):
            skip = second_cycle_start(pos_cmd, fs)
            if 0 < skip < len(samples) - 16:
                scored = samples[skip:]
                scored_cmd = np.asarray(pos_cmd, dtype=float)[skip:]
            else:
                skip = 0
        if skip:
            peak, rms = _peak(scored), _rms(scored)
        else:
            peak = float(report.peak_abs) if report is not None else _peak(samples)
            rms = float(report.rms) if report is not None else _rms(samples)
        # END score-skips-first-cycle
        score = peak + SCORE_RMS_WEIGHT * rms
        unstable, why = self._classify(report, meta, label=label)
        reasons = [why] if unstable else []
        if torque_peak is not None and torque_peak >= self._torque_guard:
            reasons.append(f"torque {torque_peak:.0f}% >= guard {self._torque_guard:g}%")
        if sens is not None and sens.ok() and cfg.ms_max > 0 and sens.ms > cfg.ms_max:
            reasons.append(f"Ms {sens.ms:.2f} @ {sens.f_ms_hz:.0f} Hz > {cfg.ms_max:g}")
        # Racking is judged like rest noise (_too_loud): the ladder puts the
        # step back and stops one lower. It is not ringing, so no notch.
        racking_peak = meta.get("racking_peak")
        if getattr(self, "_racking_hard", False):
            racked = self._too_racked(racking_peak)
            if racked:
                reasons.append(racked)
        dominant = report.dominant if report is not None else None

        m = Measurement(
            label=label,
            unit=self.unit,
            n_samples=int(samples.size),
            peak=peak,
            rms=rms,
            score=score,
            unstable=bool(reasons),
            unstable_why="; ".join(r for r in reasons if r),
            aborted=bool(meta.get("aborted")),
            abort_reason=str(meta.get("abort_reason") or ""),
            dominant_hz=float(dominant.freq_hz) if dominant else None,
            dominant_mag=float(dominant.magnitude) if dominant else None,
            report=report,
            torque_peak_pct=torque_peak,
            fs_hz=fs,
            ms=sens.ms if sens is not None else None,
            f_ms_hz=sens.f_ms_hz if sens is not None else None,
            gains=self.current_gains(),
            tracking=(
                tracking_metrics(scored_cmd, scored, fs, SCORE_RMS_WEIGHT)
                if pos_cmd is not None
                else None
            ),
        )
        if meta.get("rest_noise_pct") is not None:
            # A ganged axis judged both sides and sent the louder one.
            m.rest_noise_pct = float(meta["rest_noise_pct"])
        elif torque is not None and pos_cmd is not None and len(torque) == len(samples):
            m.rest_noise_pct = rest_torque_noise(pos_cmd, torque, fs)
        if racking_peak is not None:
            m.racking_peak = float(racking_peak)
            m.racking_rms = float(meta.get("racking_rms") or 0.0)
        fft_info = report_to_dict(report)
        fft_info["rest_noise_pct"] = m.rest_noise_pct
        if m.tracking is not None:
            fft_info["tracking"] = m.tracking.to_dict()
        fft_info["scored_from_sample"] = skip
        fft_info["gate_min_hz"] = gate_min_hz
        fft_info["fs_hz"] = fs
        if sens is not None:
            fft_info["sensitivity"] = sens.summary()
            fft_info["ms"] = sens.ms
        context = {
            "columns": columns,
            "fs_hz": fs,
            "meta": meta_journal,
            "fft": fft_info,
        }
        return m, context

    def _publish(self, m: Measurement, context: Dict[str, Any], remember: bool = True) -> None:
        if remember:
            self._last = m
        columns = context["columns"]
        csv_path = self.journal.record_samples(m.label, columns, context["fs_hz"])
        self.journal.event(
            "measure",
            "measurement",
            m.summary(),
            meta=context["meta"],
            csv=csv_path,
            gains=m.gains,
            fft=context["fft"],
        )
        if self._measurement_fn is not None:
            try:
                self._measurement_fn(
                    m,
                    {
                        "samples": columns["ferr"],
                        "torque_pct": columns["torque_pct"],
                        "pos_cmd": columns["cmd"],
                        "fs_hz": context["fs_hz"],
                        "meta": context["meta"],
                        "csv": csv_path,  # its number is the step number people quote
                    },
                )
            except Exception:  # noqa: BLE001 - UI problems never stop a campaign
                pass


def _fmt(value: Any) -> str:
    if value is None:
        return "?"
    try:
        return f"{round(float(value), 4):g}"
    except (TypeError, ValueError):
        return str(value)


def _finite(samples: Any) -> np.ndarray:
    x = np.asarray(samples, dtype=float).ravel()
    return x[np.isfinite(x)]


def _peak(samples: Any) -> float:
    x = _finite(samples)
    return float(np.max(np.abs(x))) if x.size else 0.0


def _mean(samples: Any) -> float:
    x = _finite(samples)
    return float(np.mean(x)) if x.size else 0.0


def _ac_rms(samples: Any) -> float:
    """RMS about the mean (the DC holding torque removed)."""
    x = _finite(samples)
    return float(np.sqrt(np.mean((x - np.mean(x)) ** 2))) if x.size else 0.0


def _rms(samples: Any) -> float:
    x = _finite(samples)
    return float(np.sqrt(np.mean(x * x))) if x.size else 0.0
