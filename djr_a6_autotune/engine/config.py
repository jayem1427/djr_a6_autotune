"""Tuning campaign configuration: stimulus, knobs, the speed gain ceiling.

Ported from the Lemontart one-click tuner (engine v2.1). The numbers are the
ones validated on the mill on 2026-11-27; the only changes are that axis
names are arbitrary and the default stimulus is derived from the axis setup
instead of a per-machine table.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields
from typing import Any, Dict, List, Optional, Tuple

from ..contracts import AxisSetup
from .trajectory import plan_scurve

# Canonical parameter roles the engine may write (see drives.base.TuningMap).
CORE_GAIN_KEYS = ("speed_gain_hz", "pos_gain_rad_s", "integral_ms")
NOTCH_KEYS = ("notch_freq_hz", "notch_width_pct", "notch_depth_pct")
MODE_KEY = "manual_mode"
SPEED_FF_KEYS = ("speed_ff_pct", "speed_ff_filter_hz", "speed_ff_source")
FF_KEYS = ("torque_ff_pct",) + SPEED_FF_KEYS
INERTIA_KEY = "inertia_ratio_pct"
FILTER_KEY = "torque_filter_hz"
TOUCHABLE_KEYS = CORE_GAIN_KEYS + NOTCH_KEYS + FF_KEYS + (MODE_KEY, INERTIA_KEY, FILTER_KEY)

# Gains a ladder raises: the option that caps each, and what to call it
# (feedback.LADDERS is the same list, for the screens).
CEILING_OPTIONS = {
    "speed_gain_hz": ("speed_gain_max_hz", "speed gain", "Hz"),
    "pos_gain_rad_s": ("pos_gain_max_rad_s", "position gain", "rad/s"),
    "speed_ff_filter_hz": ("speed_ff_filter_max_hz", "speed feedforward filter", "Hz"),
}

# Score = peak + SCORE_RMS_WEIGHT * rms, both in axis units. Lower is better.
SCORE_RMS_WEIGHT = 2.0


@dataclass
class StimulusSpec:
    """One repeatable back-and-forth move used for every measurement.

    Relative strokes from wherever the axis sits when the campaign starts.
    The same spec is reused for every step: comparability matters more than
    the exact numbers.
    """

    axis: str
    stroke: float  # axis units, unsigned; direction picked in preflight
    feed: float  # axis units per minute
    cycles: int = 3
    dwell_s: float = 0.25
    settle_s: float = 0.5
    unit: str = "mm"

    def leg_time_s(self) -> float:
        if self.feed <= 0:
            return 1.0
        return abs(self.stroke) / (self.feed / 60.0)

    def total_time_s(self) -> float:
        per_leg = self.leg_time_s() + self.dwell_s
        return self.cycles * 2.0 * per_leg + self.settle_s

    def describe(self) -> str:
        return (
            f"{self.cycles}x 0<->{self.stroke:g} {self.unit} @ F{self.feed:g} "
            f"(~{self.total_time_s():.1f}s per measurement)"
        )


def default_stimulus(axis: AxisSetup) -> StimulusSpec:
    """Stimulus for an axis: derived from its travel and limits, then
    overridden by ``AxisSetup.stimulus`` (stroke, feed, cycles, dwell_s,
    settle_s).

    Derivation: stroke is 40 % of the travel window (80 % of the positive
    travel for a vertical axis, which only moves up first), capped at 40 mm /
    60 deg. Speed is 30 % of the axis maximum, lowered until accelerating and
    braking take at most half the stroke, so every leg has a cruise section.
    """
    over = dict(axis.stimulus or {})
    if axis.vertical:
        room = 0.8 * axis.travel_pos
    else:
        room = 0.4 * (axis.travel_neg + axis.travel_pos)
    cap = 40.0 if axis.unit == "mm" else 60.0
    stroke = abs(float(over.get("stroke", min(room, cap))))
    if stroke <= 0.0:
        raise ValueError(
            f"axis {axis.name}: no travel configured for a tuning stroke "
            "(set travel_neg / travel_pos)"
        )
    if "feed" in over:
        feed = abs(float(over["feed"]))
    else:
        v = 0.3 * axis.max_vel
        for _ in range(60):
            curve = plan_scurve(stroke, v, axis.max_accel, axis.max_jerk)
            if curve.v_peak * curve.t_accel <= 0.5 * stroke and curve.v_peak >= v * 0.999:
                break
            v *= 0.9
        feed = v * 60.0
    return StimulusSpec(
        axis=axis.name,
        stroke=stroke,
        feed=min(feed, axis.max_vel * 60.0),
        cycles=max(1, int(over.get("cycles", 3))),
        dwell_s=float(over.get("dwell_s", over.get("dwell", 0.25))),
        settle_s=float(over.get("settle_s", over.get("settle", 0.5))),
        unit=axis.unit,
    )


# The speed gain ceiling a run starts with, Hz, and how the position gain
# ceiling (rad/s per Hz) and torque filter ceiling (Hz per Hz) follow it.
SPEED_CEILING_HZ = 120.0
POS_CEILING_PER_HZ = 250.0 / 120.0
FILTER_CEILING_PER_HZ = 1000.0 / 120.0


@dataclass
class OneClickConfig:
    axis: str
    stimulus: Optional[StimulusSpec] = None
    dry_run: bool = False

    # One setting, the speed gain ceiling (speed_gain_max_hz), replaced the
    # Conservative / Balanced / Aggressive profiles on 2026-12-27. Every
    # default below is the old Conservative value. The position gain and
    # torque filter ceilings follow the speed gain ceiling (follow_ceiling);
    # step size, back-off and the rest-noise gate do not move with it.
    # REVERT: git history of this file, LEGACY_PROFILES below.

    # Ladder shape
    speed_step_ratio: float = 1.15
    speed_gain_max_hz: float = SPEED_CEILING_HZ
    # Rule of thumb: speed gain above ~1/4 of the torque filter cutoff fights
    # the filter's phase lag. 0 disables the cap.
    speed_vs_filter_cap: float = 0.25
    # The torque filter follows the speed gain (docs/ALGORITHM.md, "Torque
    # filter"): when a speed step needs it, the filter is raised to
    # speed / speed_vs_filter_cap, never lowered, never above this. 0 keeps
    # the old behaviour (the filter stays put and caps the ladder).
    # REVERT: torque_filter_max_hz = 0
    torque_filter_max_hz: float = SPEED_CEILING_HZ * FILTER_CEILING_PER_HZ
    # When the filter is raised, it goes to this many times the speed gain:
    # more than the 4 x minimum above, for phase margin (the A6 presets use 8).
    torque_filter_ratio: float = 6.0
    pos_step_ratio: float = 1.2
    pos_to_speed_ratio: float = 2.0  # position gain rad/s ~ 2x speed gain Hz
    pos_gain_max_rad_s: float = SPEED_CEILING_HZ * POS_CEILING_PER_HZ
    integral_step_ratio: float = 0.7
    integral_min_ms: float = 3.0
    # Optional floor that follows the speed gain: Ti >= k / (2 pi fv). 4 is
    # the servo vendors' "stable gain" rule (docs/ALGORITHM.md). 0 = off: the
    # fixed integral_min_ms is the only floor, as on the mill.
    integral_floor_k: float = 0.0
    max_steps_per_phase: int = 6
    max_stall_steps: int = 2
    backoff_ratio: float = 0.75  # verify backoff / rescue softening step
    rescue_max_steps: int = 3
    # Stability margin: when a ladder step rings, the gain is set to
    # margin_ratio x the FIRST ringing gain, not to the last stable step.
    # 0.5 is 6 dB of gain margin.
    margin_ratio: float = 0.5
    # Baseline is measured this many times; the run-to-run spread sets the
    # smallest score change that counts as a real improvement.
    baseline_repeats: int = 3
    # Unscored warm-up moves before the baseline repeats (the first move of a
    # campaign can carry a start-up transient). 0 = off.
    baseline_warmup: int = 1
    # Score each capture from its second cycle on (engine/tracking.py,
    # second_cycle_start): the first move after a drive re-enable carries a
    # spike that baselines do not have. REVERT: set False to score the whole
    # capture as before 2026-12-09.
    score_skip_first_cycle: bool = True
    # Rest-noise gate (engine/tracking.py, rest_torque_noise). The tuner
    # cannot hear, but the torque noise at standstill in every capture rises
    # with the hiss and whine a person hears. A step is refused when that
    # noise is above max(ratio x the baseline's, floor): the ladder stops one
    # step lower. Provisional numbers from one mill (docs/ALGORITHM.md).
    # REVERT: rest_noise_max_ratio = 0 switches the gate off.
    rest_noise_max_ratio: float = 3.0
    rest_noise_floor_pct: float = 0.9
    # Absolute cap on that limit, % of rated torque. 0 = none. A re-tune
    # from feedback sets it (feedback.py rule B), so the limit does not move
    # with the next run's baseline. It only ever lowers the limit.
    rest_noise_max_pct: float = 0.0
    # Racking gate, ganged axes only (engine/gang.py). The two sides of a
    # gantry must stay together: a step whose racking peak during the move
    # is above the baseline's by more than max(2 x spread, ratio x baseline,
    # floor) is refused like an unstable one. Floor in axis units.
    # REVERT: racking_gate_ratio = 0 switches the gate off.
    racking_gate_ratio: float = 0.5
    racking_gate_floor: float = 0.002
    # A ladder may take as many steps as it needs to reach its cap, up to
    # this many. max_steps_per_phase is the least it is allowed.
    ladder_steps_limit: int = 20
    noise_k: float = 2.0  # improvement must beat noise_k x spread (%)
    max_noise_threshold_pct: float = 15.0
    # Torque guard (% rated). A clipped torque hides instability. Lowered at
    # preflight to torque_guard_drive_ratio x the drive's 0x6072.
    torque_guard_pct: float = 250.0
    torque_guard_drive_ratio: float = 0.8
    # Sensitivity |S| from commanded position vs following error. 0 = report
    # only; >0 marks a step unstable when the measured peak Ms exceeds it.
    ms_max: float = 0.0
    frf_nperseg: int = 256
    # Torque feedforward phase. Runs only when the drive's torque FF source
    # is already on; the tuner never switches it on.
    ff_enabled: bool = True
    ff_step_ratio: float = 1.15
    ff_min_pct: float = 50.0
    ff_max_pct: float = 200.0
    ff_improve_min_pct: float = 3.0
    # Speed feedforward phase (docs/ALGORITHM.md, "Speed feedforward"). It
    # runs twice: once before the gain ladders, because the velocity lag
    # v/Kp otherwise hides what the ladders are trying to measure, and once
    # after them as a trim. False = leave speed FF exactly as it is.
    speed_ff_enabled: bool = True
    # May the tuner switch speed FF on (source 0 -> the profile's "on" value)
    # when the drive has it off? Off drives start from 0 %, so the switch by
    # itself changes nothing. False = only adjust a speed FF that is on.
    speed_ff_switch_on: bool = True
    speed_ff_step_pct: float = 25.0  # largest change per step, % points
    # Above 100 % the drive commands more speed than the move has: it leads,
    # and runs past the target when the move ends.
    speed_ff_max_pct: float = 100.0
    # The axis may end a move this far past the target (axis units) beyond
    # what it did before the phase. More than that and the step is refused.
    speed_ff_overshoot_max: float = 0.003
    # First pass only (the loops are still soft): on top of that, a fraction
    # of the velocity lag the pass started with.
    speed_ff_first_pass_overshoot: float = 0.25
    speed_ff_improve_min_pct: float = 3.0
    # Feedforward filter (trim pass only): try a higher, then a lower cutoff.
    speed_ff_filter_tune: bool = True
    speed_ff_filter_step_ratio: float = 2.0
    speed_ff_filter_min_hz: float = 100.0
    speed_ff_filter_max_hz: float = 1250.0
    # With little or no speed FF the axis lags by v/Kp. The stimulus speed is
    # lowered at the start of a run until that lag is at most this fraction
    # of the following-error abort limit. 0 = never lower it.
    lag_feed_ratio: float = 0.6
    # Slow sweep of the whole test stroke, out and back, before the first fast
    # move (docs/ALGORITHM.md, "Travel check"). A travel window that reaches
    # past a real end stop is then found at creep speed. Anything that stops
    # the sweep ends the run before a single parameter is written.
    sweep_enabled: bool = True
    # Axis units per minute. 0 = a tenth of the stimulus feed, at most 300.
    sweep_feed: float = 0.0
    # Following-error stop during the sweep, axis units. 0 = three times the
    # position-loop lag at the sweep speed (v / Kp) plus 0.02, at least 0.05,
    # and never above the run's own abort limit.
    sweep_ferr: float = 0.0
    # Extra verify points, axis units from the start position. A vertical
    # axis accepts only positive (upward) offsets. Empty = start only.
    verify_offsets: Tuple[float, ...] = ()
    # Standstill noise gate at verify.
    rest_capture_s: float = 1.0
    # Measured about the mean (AC rms): a vertical axis holds a steady
    # gravity torque that is not oscillation.
    rest_torque_rms_max_pct: float = 5.0
    rest_ferr_rms_max: float = 0.002  # axis units
    # Hardware behaviour
    live_writes: bool = False  # write gains with the drive enabled
    settle_ferr: float = 0.02  # after re-enable, |FERR| must stay below this...
    settle_hold_s: float = 0.3  # ...for this long...
    settle_timeout_s: float = 5.0  # ...within this time, or the run stops
    # 0x6065 is widened to this (axis units) for the run and restored after.
    # Never narrowed: a drive whose window is already wider keeps it.
    ferr_window_tuning: float = 1.0

    # Acceptance / stability gates
    improvement_min_pct: float = 4.0  # keep climbing only if score improves
    integral_improve_min_pct: float = 0.5  # RMS gate for the integral phase
    integral_peak_guard_pct: float = 10.0  # peak may not regress more
    integral_skip_improved_pct: float = 0.0
    keep_best_min_improve_pct: float = 1.0  # salvage best stable step after verify fail
    verify_hf_margin: float = 0.12  # verify HF fail needs baseline_hf + this margin
    hf_fail: float = 0.35
    ring_fail: float = 0.85
    min_prominence_ratio: float = 4.0
    # A spectral peak below this absolute amplitude (axis units) is noise.
    min_resonance_amplitude: float = 0.001
    # ...and it must stand out against the tracking error itself: forced
    # motion harmonics have huge prominence but little of the buffer RMS.
    resonance_vs_rms: float = 0.10
    # Ignore FFT peaks below ~gate_min_hz_factor / leg_time (capped): that
    # band is dominated by the stimulus pulse train, not mechanics.
    gate_min_hz_factor: float = 6.0
    gate_min_hz_floor: float = 25.0
    gate_min_hz_cap: float = 120.0
    min_meaningful_rms: float = 0.0005
    # The move is aborted when |FERR| crosses this fraction of the drive's
    # 0x6065 window (or ferr_abort_fallback when 0x6065 is unreadable).
    ferr_abort_ratio: float = 0.8
    ferr_abort_fallback: float = 0.8  # axis units
    # Upper bound on that abort limit, whatever the drive's window says: a
    # drive with 0x6065 set very wide (or switched off) must not leave a
    # tuning move without a following-error stop.
    ferr_abort_max: float = 5.0  # axis units

    # Notch handling
    allow_notch: bool = True
    notch_width_pct: float = 5.0
    notch_depth_pct: float = 10.0
    notch_min_hz: float = 40.0
    notch_max_hz: float = 500.0
    # Keep a placed notch above this many times the speed gain: the speed
    # gain is capped at notch_hz / ratio while the notch is in, and a notch
    # that would cap it below where backing off would land is not placed.
    # 4 is Yaskawa's critical limit (docs/ALGORITHM.md). 0 = off.
    notch_speed_ratio: float = 0.0

    # Ideas from dderg/serval, used by the engines in engine/serval.py.
    # Gain pick: the speed gains tried in turn (Hz); the highest step not
    # flagged by the PSD resonance rule (or a torque/abort guard) is kept.
    sweep_speed_gains_hz: Tuple[float, ...] = (50.0, 65.0, 80.0, 100.0)
    # Measured inertia: the motor's rated torque and rotor inertia from its
    # datasheet. Both are needed to turn fitted torque per acceleration into
    # the C00.06 load inertia ratio; 0 = unknown, the step is skipped.
    motor_rated_torque_nm: float = 0.0
    motor_rotor_inertia_kgm2: float = 0.0
    encoder_counts_per_rev: float = 131072.0
    # Write C00.06 only when the measured value differs by more than this.
    inertia_change_min_pct: float = 10.0

    # Persistence
    save_presets: bool = True

    @classmethod
    def for_axis(
        cls,
        axis: str,
        stimulus: Optional[StimulusSpec] = None,
        **overrides: Any,
    ) -> "OneClickConfig":
        return cls(axis=axis, stimulus=stimulus, **follow_ceiling(overrides))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def follow_ceiling(overrides: Dict[str, Any]) -> Dict[str, Any]:
    """Overrides with the position gain and torque filter ceilings derived
    from a given speed gain ceiling, unless they are given too.

    At the 120 Hz default this gives 250 rad/s and 1000 Hz, the old
    Conservative caps; the old profiles kept the same ratios (about 2 x and
    8 x). Lowering the ceiling lowers them, raising it raises them.
    """
    out = dict(overrides)
    speed = out.get("speed_gain_max_hz")
    if isinstance(speed, (int, float)) and not isinstance(speed, bool) and speed > 0:
        out.setdefault("pos_gain_max_rad_s", float(speed) * POS_CEILING_PER_HZ)
        out.setdefault("torque_filter_max_hz", float(speed) * FILTER_CEILING_PER_HZ)
    return out


def settings_for(options: Optional[Dict[str, Any]] = None, legacy_profile: str = "") -> Dict[str, Any]:
    """Every setting a run used: the defaults, an old profile when a saved
    run names one (runs before 2026-12-27), then its options."""
    out = {f.name: f.default for f in fields(OneClickConfig)}
    out.update(LEGACY_PROFILES.get(legacy_profile or "", {}))
    out.update(follow_ceiling(dict(options or {})))
    return out


# The three profiles as they were before 2026-12-27. Only read to interpret
# saved runs that name one; a new run cannot choose them.
LEGACY_PROFILES: Dict[str, Dict[str, Any]] = {
    "conservative": dict(
        speed_step_ratio=1.15,
        speed_gain_max_hz=120.0,
        pos_gain_max_rad_s=250.0,
        torque_filter_max_hz=1000.0,
        max_steps_per_phase=6,
        improvement_min_pct=4.0,
        rest_noise_max_ratio=3.0,
        rest_noise_floor_pct=0.9,
        integral_min_ms=3.0,
        margin_ratio=0.5,
    ),
    "balanced": dict(
        speed_step_ratio=1.25,
        speed_gain_max_hz=200.0,
        pos_gain_max_rad_s=400.0,
        torque_filter_max_hz=1600.0,
        max_steps_per_phase=8,
        improvement_min_pct=3.0,
        rest_noise_max_ratio=5.0,
        rest_noise_floor_pct=1.5,
        integral_min_ms=3.0,
        margin_ratio=0.55,
    ),
    "aggressive": dict(
        speed_step_ratio=1.4,
        speed_gain_max_hz=400.0,
        pos_gain_max_rad_s=800.0,
        torque_filter_max_hz=3200.0,
        max_steps_per_phase=10,
        improvement_min_pct=2.0,
        integral_min_ms=1.0,
        margin_ratio=0.65,
        rest_noise_max_ratio=8.0,
        rest_noise_floor_pct=2.5,
    ),
}

_RESERVED = {"axis", "stimulus", "dry_run"}


class OptionError(ValueError):
    """A tuning option (TuneRequest.options) that is unknown or out of range."""


# Allowed range of each numeric option (inclusive). An option that is not
# listed must be a finite number from 0 to OPTION_MAX. The ranges are wide:
# they keep out nonsense (a negative step, a 1e9 Hz cap, NaN), not choices.
OPTION_MAX = 1e6
OPTION_BOUNDS: Dict[str, Tuple[float, float]] = {
    "speed_step_ratio": (1.01, 3.0),
    "speed_gain_max_hz": (1.0, 2000.0),
    "speed_vs_filter_cap": (0.01, 1.0),
    "torque_filter_max_hz": (10.0, 10000.0),
    "torque_filter_ratio": (1.0, 50.0),
    "pos_step_ratio": (1.01, 3.0),
    "pos_to_speed_ratio": (0.1, 20.0),
    "pos_gain_max_rad_s": (1.0, 5000.0),
    "integral_step_ratio": (0.1, 0.99),
    "integral_min_ms": (0.1, 1000.0),
    "max_steps_per_phase": (0, 100),
    "max_stall_steps": (0, 20),
    "backoff_ratio": (0.1, 0.99),
    "rescue_max_steps": (0, 20),
    "margin_ratio": (0.05, 1.0),
    "baseline_repeats": (1, 20),
    "baseline_warmup": (0, 10),
    "rest_noise_max_ratio": (0.1, 100.0),
    "rest_noise_floor_pct": (0.01, 100.0),
    "racking_gate_ratio": (0.01, 1.0),
    "ladder_steps_limit": (1, 100),
    "noise_k": (0.1, 20.0),
    "max_noise_threshold_pct": (0.1, 100.0),
    "torque_guard_pct": (10.0, 400.0),
    "torque_guard_drive_ratio": (0.1, 1.0),
    "frf_nperseg": (16, 65536),
    "ff_step_ratio": (1.01, 3.0),
    "ff_max_pct": (0.0, 300.0),
    "ff_min_pct": (0.0, 300.0),
    "speed_ff_max_pct": (0.0, 100.0),
    "speed_ff_step_pct": (0.1, 100.0),
    "speed_ff_filter_step_ratio": (1.01, 10.0),
    "speed_ff_filter_min_hz": (1.0, 10000.0),
    "speed_ff_filter_max_hz": (1.0, 10000.0),
    "lag_feed_ratio": (0.05, 1.0),
    "sweep_feed": (0.0, 60000.0),
    "sweep_ferr": (0.0, 10.0),
    "rest_capture_s": (0.1, 30.0),
    "settle_ferr": (1e-4, 5.0),
    "settle_hold_s": (0.0, 10.0),
    "settle_timeout_s": (0.1, 60.0),
    "ferr_window_tuning": (0.01, 10.0),
    "ferr_abort_ratio": (0.1, 1.0),
    "ferr_abort_fallback": (0.001, 10.0),
    "ferr_abort_max": (0.001, 20.0),
    "notch_width_pct": (0.5, 100.0),
    "notch_depth_pct": (0.0, 100.0),
    "notch_min_hz": (10.0, 5000.0),
    "notch_max_hz": (10.0, 5000.0),
    "notch_speed_ratio": (0.0, 100.0),
    "motor_rated_torque_nm": (0.0, 1000.0),
    "motor_rotor_inertia_kgm2": (0.0, 10.0),
    "encoder_counts_per_rev": (1.0, 1e9),
}
# Tuple options: (per-item range, most items).
OPTION_LISTS: Dict[str, Tuple[Tuple[float, float], int]] = {
    "verify_offsets": ((-10.0, 10.0), 16),
    "sweep_speed_gains_hz": ((1.0, 2000.0), 32),
}


def _finite(key: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OptionError(f"option {key} must be a number, not {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise OptionError(f"option {key} must be a finite number")
    return number


def validate_option(key: str, value: Any) -> Any:
    """Check one OneClickConfig override; return it in the field's type.
    Raises OptionError for an unknown key, a wrong type or a value out of range."""
    known = {f.name: f for f in fields(OneClickConfig)}
    if key in _RESERVED or key not in known:
        raise OptionError(f"unknown tuning option {key!r}")
    default = known[key].default
    if key in OPTION_LISTS:
        (lo, hi), most = OPTION_LISTS[key]
        if isinstance(value, (str, bytes, dict)) or not hasattr(value, "__iter__"):
            raise OptionError(f"option {key} must be a list of numbers")
        items = [_finite(key, v) for v in value]
        if len(items) > most:
            raise OptionError(f"option {key} takes at most {most} values")
        bad = [v for v in items if not lo <= v <= hi]
        if bad:
            raise OptionError(f"option {key}: {bad[0]:g} is outside {lo:g}..{hi:g}")
        return tuple(items)
    if isinstance(default, bool):
        if isinstance(value, bool):
            return value
        if isinstance(value, int) and value in (0, 1):
            return bool(value)
        raise OptionError(f"option {key} must be true or false")
    number = _finite(key, value)
    lo, hi = OPTION_BOUNDS.get(key, (0.0, OPTION_MAX))
    if not lo <= number <= hi:
        raise OptionError(f"option {key} = {number:g} is outside {lo:g}..{hi:g}")
    if isinstance(default, int):
        if number != int(number):
            raise OptionError(f"option {key} must be a whole number")
        return int(number)
    return number


def config_for_axis(
    axis: AxisSetup,
    dry_run: bool = False,
    options: Optional[Dict[str, Any]] = None,
) -> Tuple[OneClickConfig, List[str]]:
    """Config for an AxisSetup. Returns (config, ignored option names).

    ``options`` are OneClickConfig field overrides (TuneRequest.options).
    Every one goes through validate_option: an unknown name, a wrong type or
    a value out of range raises OptionError (a ValueError). The ignored list
    is kept for callers and is always empty.
    """
    overrides: Dict[str, Any] = {}
    for key in ("motor_rated_torque_nm", "motor_rotor_inertia_kgm2"):
        value = float(getattr(axis, key, 0.0) or 0.0)
        if value > 0:
            overrides[key] = value
    ignored: List[str] = []
    for key, value in (options or {}).items():
        if key == "no_ff":  # the UI's "Leave feedforward alone"
            if not isinstance(value, bool):
                raise OptionError("option no_ff must be true or false")
            if value:
                overrides["ff_enabled"] = False
                overrides["speed_ff_enabled"] = False
        else:
            overrides[key] = validate_option(key, value)
    cfg = OneClickConfig.for_axis(
        axis.name,
        stimulus=default_stimulus(axis),
        dry_run=dry_run,
        **overrides,
    )
    return cfg, ignored


def sweep_feed_for(cfg: OneClickConfig) -> float:
    """Feed of the slow travel check, axis units per minute."""
    if cfg.sweep_feed > 0:
        return float(cfg.sweep_feed)
    stim_feed = cfg.stimulus.feed if cfg.stimulus is not None else 3000.0
    return max(min(0.1 * stim_feed, 300.0), 1.0)


def estimate_campaign_seconds(cfg: OneClickConfig) -> float:
    """Rough worst-case duration for the confirm dialog / CLI banner."""
    stim = cfg.stimulus
    stim_s = stim.total_time_s() if stim is not None else 3.0
    sweep_s = 0.0
    if cfg.sweep_enabled and stim is not None:
        sweep_s = 2.0 * abs(stim.stroke) / (sweep_feed_for(cfg) / 60.0) + 0.5
    if cfg.dry_run:
        return sweep_s + (cfg.baseline_warmup + max(1, cfg.baseline_repeats)) * (stim_s + 0.5)
    measures = (
        cfg.baseline_warmup
        + max(1, cfg.baseline_repeats)
        + cfg.rescue_max_steps
        + (cfg.max_steps_per_phase + 1) * 2  # speed + position (+ notch retry)
        + cfg.max_steps_per_phase  # integral
        + (cfg.max_steps_per_phase if cfg.ff_enabled else 0)
        + ((math.ceil(100.0 / max(cfg.speed_ff_step_pct, 1.0)) + 5) if cfg.speed_ff_enabled else 0)
        + 2  # verify (+ one backoff re-verify)
        + len(cfg.verify_offsets)
        + (1 if cfg.verify_offsets else 0)
    )
    write_overhead_s = 0.3 if cfg.live_writes else 1.5  # disable -> SDO -> enable
    return sweep_s + measures * (stim_s + write_overhead_s)
