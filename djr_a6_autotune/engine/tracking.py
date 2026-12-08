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
