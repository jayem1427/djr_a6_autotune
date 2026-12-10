"""Tracking metrics of one stimulus capture: what happens *during* the move
and what happens right after it stops.

The campaign score (peak + 2 x rms of the whole capture) mixes the two. Speed
feedforward needs them apart: it acts only while the command is moving, and
its failure mode is the axis running past the target when the move ends.

    cruise_lag   mean following error at constant speed, signed so that
                 positive = the axis is behind the command. With a P position
                 loop and speed feedforward Kff this is v (1 - Kff) / Kp
                 (see docs/ALGORITHM.md).
    move_rms /   following error while the command is moving
    move_peak
    overshoot    how far the axis is past the target after the command has
                 stopped (0 when it settles from behind)
    loop_score   peak + 2 x rms of the error that is left after taking out
                 the part proportional to the commanded speed (least-squares
                 fit). That part is the velocity lag, which speed
                 feedforward removes and loop gain only shrinks; what is
                 left is what the feedback loops themselves answer for. The
                 gain ladders judge their steps on this.

Following error here is command minus actual, in axis units, with the same
sign convention as the command (``TuneIO`` applies the axis direction to
both).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

import numpy as np

MOVING_FRACTION = 0.02  # |v| above this fraction of the peak = moving
CRUISE_FRACTION = 0.95  # |v| above this fraction of the peak = cruise
SETTLE_WINDOW_S = 0.3  # overshoot is looked for this long after each stop


@dataclass
class TrackingMetrics:
    v_cruise: float  # axis units / s (peak command speed)
    cruise_lag: float  # signed, + = behind
    move_rms: float
    move_peak: float
    move_score: float  # move_peak + rms_weight * move_rms
    overshoot: float  # >= 0
    legs: int
    lag_per_speed: float = 0.0  # fitted lag, axis units per (axis unit / s) = seconds
    loop_rms: float = 0.0
    loop_peak: float = 0.0
    loop_score: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return asdict(self)


def tracking_metrics(
    pos_cmd: Any, ferr: Any, fs_hz: float, rms_weight: float = 2.0
) -> Optional[TrackingMetrics]:
    """Metrics for a capture, or None when it holds no usable move."""
    cmd = np.asarray(pos_cmd, dtype=float)
    err = np.asarray(ferr, dtype=float)
    if cmd.size != err.size or cmd.size < 16 or fs_hz <= 0:
        return None
    ok = np.isfinite(cmd) & np.isfinite(err)
    if not np.all(ok):
        return None
    vel = np.gradient(cmd) * fs_hz
    v_peak = float(np.max(np.abs(vel)))
    if v_peak <= 0.0:
        return None
    moving = np.abs(vel) > MOVING_FRACTION * v_peak
    cruise = np.abs(vel) > CRUISE_FRACTION * v_peak
    if not np.any(moving) or not np.any(cruise):
        return None

    lag = float(np.mean(err[cruise] * np.sign(vel[cruise])))
    move_err = err[moving]
    move_rms = float(np.sqrt(np.mean(move_err**2)))
    move_peak = float(np.max(np.abs(move_err)))

    # Each stop: the sample where the command goes from moving to still.
    edges = np.flatnonzero(moving[:-1] & ~moving[1:])
    starts = np.flatnonzero(~moving[:-1] & moving[1:])
    window = max(1, int(round(SETTLE_WINDOW_S * fs_hz)))
    overshoot = 0.0
    for edge in edges:
        direction = np.sign(vel[edge])
        if direction == 0.0:
            continue
        begin = edge + 1
        later = starts[starts >= begin]
        end = min(begin + window, int(later[0]) + 1 if later.size else err.size)
        if end <= begin:
            continue
        # Past the target = actual ahead of a command that has stopped.
        overshoot = max(overshoot, float(np.max(-direction * err[begin:end])))
    vv = float(np.dot(vel, vel))
    k = float(np.dot(err, vel)) / vv if vv > 0 else 0.0
    resid = err - k * vel
    loop_rms = float(np.sqrt(np.mean(resid**2)))
    loop_peak = float(np.max(np.abs(resid)))
    return TrackingMetrics(
        v_cruise=v_peak,
        cruise_lag=lag,
        move_rms=move_rms,
        move_peak=move_peak,
        move_score=move_peak + rms_weight * move_rms,
        overshoot=max(0.0, overshoot),
        legs=int(edges.size),
        lag_per_speed=k,
        loop_rms=loop_rms,
        loop_peak=loop_peak,
        loop_score=loop_peak + rms_weight * loop_rms,
    )


def second_cycle_start(pos_cmd: Any, fs_hz: float) -> int:
    """Index where the second out-and-back cycle of a capture begins, or 0.

    The first cycle of a capture is not like the others. The drive has just
    been enabled (every gain write disables it first), so its speed integrator
    starts from zero against static friction, and the first move shows a
    following-error spike the later cycles do not have. A baseline that
    follows a warm-up move has no such spike, so a step judged on its whole
    capture loses to the baseline even when it is better (mill X from
    rigidity level 15, 2026-12-09: cycle peaks 33 / 21.4 / 21.4 um against a
    baseline of 26 / 23.1 / 23.1). Scoring from the second cycle on compares
    like with like.

    A cycle is one move away from the start position and back. Returns 0
    when the capture holds fewer than two cycles, so a single-cycle stimulus
    is scored whole.
    """
    cmd = np.asarray(pos_cmd, dtype=float)
    if cmd.size < 16 or fs_hz <= 0 or not np.all(np.isfinite(cmd)):
        return 0
    span = float(np.max(cmd) - np.min(cmd))
    if span <= 0.0:
        return 0
    away = np.abs(cmd - cmd[0]) > 1e-3 * span
    leaves = np.flatnonzero(~away[:-1] & away[1:]) + 1  # first sample of each cycle's motion
    if leaves.size < 2:
        return 0
    return int(leaves[1])


REST_SKIP_S = 0.08  # after each stop, this long is left out (settling)


def rest_torque_noise(pos_cmd: Any, torque_pct: Any, fs_hz: float) -> Optional[float]:
    """High-frequency torque noise while the command stands still, in % of
    rated torque, or None when the capture has no usable standstill.

    It is the standard deviation of the sample-to-sample torque difference,
    divided by sqrt(2): white noise of sigma s gives s, a slow drift (holding
    against gravity, friction settling) gives almost nothing. This is the
    part of the torque you hear. Energy above half the sampling rate folds
    down and is still counted, so a whine the 1 kHz capture cannot resolve
    in frequency still raises this number.

    Mill, 2026-12-09: Y quiet 0.30 %, "a little ringing" 0.8 %, audibly
    ringing 2.95 %; X at its accepted tune 0.9 to 1.3 %.
    """
    cmd = np.asarray(pos_cmd, dtype=float)
    tq = np.asarray(torque_pct, dtype=float)
    if cmd.size != tq.size or cmd.size < 64 or fs_hz <= 0:
        return None
    if not (np.all(np.isfinite(cmd)) and np.all(np.isfinite(tq))):
        return None
    still_now = np.abs(np.diff(cmd, prepend=cmd[0])) <= 1e-12 * max(1.0, float(np.max(np.abs(cmd))))
    skip = max(1, int(round(REST_SKIP_S * fs_hz)))
    run = 0
    still = np.zeros(cmd.size, dtype=bool)
    for i, flag in enumerate(still_now):
        run = run + 1 if flag else 0
        still[i] = run > skip
    pairs = still[1:] & still[:-1]
    if int(np.count_nonzero(pairs)) < 50:
        return None
    d = np.diff(tq)[pairs]
    return float(np.std(d) / np.sqrt(2.0))
