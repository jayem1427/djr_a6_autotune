"""Two-axis contour moves and their metrics (interpolation measurement).

Single-axis tuning makes each axis follow its own command. It does not make
two axes lag by the same amount, and a difference in lag bends a coordinated
path: at path speed v a 45 degree line shifts sideways by about

    v * |tau_x - tau_y| / 2

and a circle becomes an ellipse with that half-amplitude. This module builds
the test moves (a diagonal and a circle, one target per bus cycle for each
axis) and turns a capture of them into numbers. It only measures: nothing
here talks to a bus or writes a drive parameter.

Units: axis units (mm) and seconds, relative to the armed start point (0, 0).
Feeds are path speeds in units per SECOND (``StimulusSpec.feed`` is per
minute; ``build_plan`` converts). Conversion to encoder counts and the axis
direction sign belong to the caller.

Public API
----------
``diagonal_path(stroke, feed, a_max, j_max, dt, angle_deg=45, signs=(1, 1), dwell_s=0.2)``
    Out and back along a +45 or -45 degree line. ``stroke`` is the path
    length of one leg (each axis moves stroke / sqrt 2).
``circle_path(radius, feed, a_max, j_max, dt, clockwise=False, scored_turns=2, centre_axis=0, signs=(1, 1))``
    Starts and ends on (0, 0), centre one radius along ``centre_axis``.
    One extra turn holds the ramp up (a quarter turn at most) and the ramp
    down. ``centre_axis`` = the vertical axis keeps that axis at or above
    the start for the whole move.
``fit_feed(make, feed, limits, fraction=0.8)``
    Lowers the feed until every axis' measured speed, acceleration and jerk
    are under ``fraction`` of its limits.
``stop_room(path, limits, travel)`` and ``fit_stop_room(make, feed, size, limits, travel)``
    The room-to-stop rule: bounding box plus v^2 / (2 a) inside the travel window.
``build_plan(axis_a, axis_b, options=None, dt=0.001)``
    The ordered moves of a measure-only run for two ``AxisSetup`` objects.
``measure_move(meta, cmd_x, cmd_y, pos_x, pos_y, dt, offset=0)``
    Metrics of one captured move.
``contour_report(results)``
    Combines the moves of a run: per-feed table, clockwise minus
    counter-clockwise, linearity, plain-words summary.

A ``ContourPath`` holds the two per-cycle arrays (``x``, ``y``) and ``meta``,
a JSON-safe dict: kind, name, feed, feed_requested, lowered, stroke / radius,
angle_deg, clockwise, centre, direction (unit vector of a diagonal's out
leg), signs, windows (``[[i0, i1], ...]`` half-open sample ranges at steady
speed, the only samples that are scored), turns, n, duration_s.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..contracts import AxisSetup
from .config import default_stimulus
from .trajectory import derivative_peaks, plan_scurve, scurve_move

LIMIT_FRACTION = 0.8  # share of an axis' speed / acceleration / jerk a path may use
PATH_ACCEL_SHARE = 0.5  # along-path acceleration and jerk, as a share of the weaker axis
CREEP_DIVISOR = 10.0  # travel-check pass runs at feed / 10
FEED_FACTORS = (1.0, 0.5, 2.0)  # the single-axis test feed, half of it, double it
SETTLE_S = 0.03  # skipped at the start of a steady-speed section
TRACE_POINTS = 1500
QUADRANT_HALF_WIDTH_DEG = 5.0

CANNOT_SEE = (
    "The drives report the motor encoder, so backlash, screw error, squareness and frame "
    "flex are invisible here. This is servo matching, not a ballbar test."
)


@dataclass
class AxisLimits:
    max_vel: float
    max_accel: float
    max_jerk: float

    @classmethod
    def of(cls, axis: AxisSetup) -> "AxisLimits":
        return cls(float(axis.max_vel), float(axis.max_accel), float(axis.max_jerk))


@dataclass
class ContourPath:
    x: np.ndarray
    y: np.ndarray
    meta: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """The metadata only (no arrays)."""
        return dict(self.meta)


class ContourError(ValueError):
    """A path or plan that cannot be built as asked."""


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------


def _signs(signs: Sequence[float]) -> Tuple[float, float]:
    sx, sy = (1.0 if float(s) >= 0 else -1.0 for s in signs)
    return sx, sy


def _steady(i0: int, i1: int, dt: float) -> Optional[List[int]]:
    """A steady-speed section without its first SETTLE_S (or a quarter of it)."""
    n = i1 - i0
    if n < 4:
        return None
    skip = min(int(round(SETTLE_S / dt)), n // 4)
    return [int(i0 + skip), int(i1)]


def diagonal_path(
    stroke: float,
    feed: float,
    a_max: float,
    j_max: float,
    dt: float,
    angle_deg: float = 45.0,
    signs: Sequence[float] = (1, 1),
    dwell_s: float = 0.2,
) -> ContourPath:
    """Out along a 45 degree line, dwell, and back. ``a_max`` / ``j_max`` are along the path.

    ``angle_deg`` +45 moves both axes the same way, -45 moves the second axis
    the other way. ``signs`` mirrors an axis (for a window with room on the
    negative side, or so a vertical axis goes up first).
    """
    if stroke <= 0 or feed <= 0:
        raise ContourError("stroke and feed must be positive")
    if abs(abs(angle_deg) - 45.0) > 1e-9:
        raise ContourError("a diagonal is +45 or -45 degrees")
    sx, sy = _signs(signs)
    ux = sx / math.sqrt(2.0)
    uy = sy * (1.0 if angle_deg > 0 else -1.0) / math.sqrt(2.0)
    # Like the single-axis test move: speeding up and braking take at most
    # half the leg, so there is a steady section to score.
    v = float(feed)
    for _ in range(200):
        curve = plan_scurve(stroke, v, a_max, j_max)
        if curve.v_peak >= v * 0.999 and curve.v_peak * curve.t_accel <= 0.5 * stroke:
            break
        v *= 0.95
    out = scurve_move(0.0, stroke, v, a_max, j_max, dt)
    back = scurve_move(stroke, 0.0, v, a_max, j_max, dt)
    dwell_n = max(1, int(round(dwell_s / dt)))
    s = np.concatenate([out, np.full(dwell_n, stroke), back[1:], np.zeros(dwell_n)])
    n_leg = out.size - 1  # cycles per leg
    scale = n_leg * dt / curve.duration  # the leg was stretched to whole cycles
    acc_n = int(math.ceil(curve.t_accel * scale / dt)) + 1
    real_feed = curve.v_peak / scale  # the leg was slowed a little to end on a cycle
    windows = []
    for start in (0, out.size + dwell_n - 1):
        w = _steady(start + acc_n, start + n_leg - acc_n + 1, dt)
        if w is not None:
            windows.append(w)
    meta = {
        "kind": "diagonal",
        "name": f"diagonal {'+' if angle_deg > 0 else '-'}45",
        "feed": float(real_feed),
        "feed_requested": float(feed),
        "lowered": bool(real_feed < feed * 0.99),
        "stroke": float(stroke),
        "angle_deg": float(angle_deg),
        "direction": [ux, uy],
        "signs": [sx, sy],
        "windows": windows,
        "n": int(s.size),
        "duration_s": float(s.size * dt),
    }
    return ContourPath(s * ux, s * uy, meta)


def circle_path(
    radius: float,
    feed: float,
    a_max: float,
    j_max: float,
    dt: float,
    clockwise: bool = False,
    scored_turns: int = 2,
    centre_axis: int = 0,
    signs: Sequence[float] = (1, 1),
) -> ContourPath:
    """A circle through the start point, ``scored_turns`` + 1 turns in all.

    The centre lies one radius from the start along ``centre_axis`` (0 = the
    first axis, 1 = the second). The ramp up takes a quarter turn at most,
    then ``scored_turns`` full turns run at steady speed, then the rest of
    the last turn slows down and ends exactly on the start. With
    ``centre_axis`` set to a vertical axis that axis never goes below the
    start. ``scored_turns`` = 0 gives a single turn with nothing scored (the
    creep pass).
    """
    if radius <= 0 or feed <= 0:
        raise ContourError("radius and feed must be positive")
    if centre_axis not in (0, 1):
        raise ContourError("centre_axis is 0 or 1")
    if scored_turns < 0:
        raise ContourError("scored_turns must be 0 or more")
    sx, sy = _signs(signs)
    turns = int(scored_turns) + 1
    length = turns * 2.0 * math.pi * radius
    quarter = 0.5 * math.pi * radius
    v = float(feed)
    for _ in range(200):
        curve = plan_scurve(length, v, a_max, j_max)
        if curve.v_peak >= v * 0.999 and 0.5 * curve.v_peak * curve.t_accel <= quarter:
            break
        v *= 0.95
    else:  # pragma: no cover - 0.95^200 is 3.5e-5 of the feed
        raise ContourError("no feed lets the circle reach steady speed within a quarter turn")
    s = scurve_move(0.0, length, v, a_max, j_max, dt)
    real_feed = curve.v_peak * curve.duration / ((s.size - 1) * dt)
    turn = (-1.0 if clockwise else 1.0) * s / radius
    # Geometry with the centre on the first axis: start at angle pi.
    phi = math.pi + turn
    a = radius + radius * np.cos(phi)  # along the centre axis: 0 .. 2 R, never negative
    b = radius * np.sin(phi)  # across it: -R .. R
    a[0] = a[-1] = 0.0
    b[0] = b[-1] = 0.0
    if centre_axis == 0:
        x, y, centre = sx * a, sy * b, [sx * radius, 0.0]
    else:
        x, y, centre = sx * b, sy * a, [0.0, sy * radius]
    cx, cy = centre
    # The sense is decided from the geometry, not sampled from the path
    # (a sample can sweep more than half a turn on a long circle). Built
    # with the centre on the first axis and both signs +1, the circle turns
    # as asked. One mirrored sign reverses it, and so does putting the
    # centre on the second axis (the swap of x and y).
    if (sx * sy < 0) != (centre_axis == 1):
        # Mirror the across axis (symmetric about the start): it flips the sense back.
        if centre_axis == 0:
            y = -y
        else:
            x = -x
    turned = -1.0 if clockwise else 1.0
    windows: List[List[int]] = []
    if scored_turns > 0:
        i0 = int(np.searchsorted(s, quarter, side="left"))
        i1 = int(np.searchsorted(s, quarter + scored_turns * 2.0 * math.pi * radius, side="left"))
        if i1 - i0 >= 8:
            windows.append([i0, i1])
    meta = {
        "kind": "circle",
        "name": "circle " + ("cw" if turned < 0 else "ccw"),
        "feed": float(real_feed),
        "feed_requested": float(feed),
        "lowered": bool(real_feed < feed * 0.99),
        "radius": float(radius),
        "clockwise": bool(turned < 0),
        "centre": [float(cx), float(cy)],
        "centre_axis": int(centre_axis),
        "signs": [sx, sy],
        "turns": turns,
        "scored_turns": int(scored_turns),
        "windows": windows,
        "n": int(s.size),
        "duration_s": float(s.size * dt),
    }
    return ContourPath(x, y, meta)


# ---------------------------------------------------------------------------
# Limits
# ---------------------------------------------------------------------------


def axis_peaks(path: ContourPath, dt: float) -> List[Tuple[float, float, float]]:
    """(speed, acceleration, jerk) peaks of each axis, measured on the arrays."""
    return [derivative_peaks(path.x, dt), derivative_peaks(path.y, dt)]


def within_limits(
    path: ContourPath, limits: Sequence[AxisLimits], dt: float, fraction: float = LIMIT_FRACTION
) -> bool:
    for (v, a, j), lim in zip(axis_peaks(path, dt), limits):
        if v > fraction * lim.max_vel or a > fraction * lim.max_accel or j > fraction * lim.max_jerk:
            return False
    return True


def fit_feed(
    make: Callable[[float], ContourPath],
    feed: float,
    limits: Sequence[AxisLimits],
    dt: float,
    fraction: float = LIMIT_FRACTION,
) -> ContourPath:
    """``make(feed)`` at the highest feed <= ``feed`` that keeps both axes
    under ``fraction`` of their limits. ``meta["lowered"]`` says if it was lowered."""
    v = float(feed)
    for _ in range(120):
        path = make(v)
        if within_limits(path, limits, dt, fraction):
            path.meta["feed_requested"] = float(feed)
            path.meta["lowered"] = bool(path.meta["feed"] < feed * 0.99)
            return path
        v = min(v, path.meta["feed"]) * 0.9
    raise ContourError(
        "the path does not fit the axes' speed, acceleration and jerk limits at any feed"
    )


def stop_room(
    path: ContourPath,
    limits: Sequence[AxisLimits],
    travel: Sequence[Tuple[float, float]],
    dt: float,
) -> Dict[str, Any]:
    """Room to stop: a stop mid-path ramps each axis down on its own, so from
    every sample the axis needs v^2 / (2 a) more in the direction it is moving.
    The path's extent plus that must be inside the travel window. (A path
    whose own braking is gentler than the stop ramp needs nothing extra.)

    ``travel`` is ``[(-travel_neg, travel_pos), ...]``. Returns
    ``{"fits": bool, "axes": [{"box": [lo, hi], "margin": m, "need": [lo, hi],
    "travel": [lo, hi], "fits": bool}, ...]}``.
    """
    out: Dict[str, Any] = {"fits": True, "axes": []}
    for arr, lim, (lo, hi) in zip((path.x, path.y), limits, travel):
        arr = np.asarray(arr, dtype=float)
        v = np.diff(arr, prepend=arr[0]) / dt
        # where the axis would come to rest if it stopped from each sample
        rest = arr + np.sign(v) * v * v / (2.0 * lim.max_accel)
        box = [float(np.min(arr)), float(np.max(arr))]
        need = [min(box[0], float(np.min(rest))), max(box[1], float(np.max(rest)))]
        fits = need[0] >= lo - 1e-9 and need[1] <= hi + 1e-9
        out["axes"].append(
            {
                "box": box,
                "margin": float(max(box[0] - need[0], need[1] - box[1])),
                "need": need,
                "travel": [float(lo), float(hi)],
                "fits": bool(fits),
            }
        )
        out["fits"] = out["fits"] and fits
    return out


def fit_stop_room(
    make: Callable[[float, float], ContourPath],
    feed: float,
    size: float,
    limits: Sequence[AxisLimits],
    travel: Sequence[Tuple[float, float]],
    dt: float,
    fraction: float = LIMIT_FRACTION,
) -> Tuple[ContourPath, float, Dict[str, Any]]:
    """``make(feed, size)`` shrunk until it fits the limits and the stop-room rule.

    ``size`` is the stroke or the radius. The feed is lowered first (down to
    a quarter), then the size. Returns (path, size used, stop_room result).
    """
    s = float(size)
    for _ in range(60):
        v = float(feed)
        for _ in range(14):  # 0.9^14 is about a quarter
            path = fit_feed(lambda f, _s=s: make(f, _s), v, limits, dt, fraction)
            room = stop_room(path, limits, travel, dt)
            if room["fits"]:
                path.meta["feed_requested"] = float(feed)
                path.meta["lowered"] = bool(path.meta["feed"] < feed * 0.99)
                path.meta["size_requested"] = float(size)
                path.meta["shrunk"] = bool(s < size * 0.999)
                return path, s, room
            v = path.meta["feed"] * 0.9
        s *= 0.9
    raise ContourError("the path does not fit inside the travel windows, even much smaller")


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------


# Two feeds within this fraction of each other count as the same feed.
SAME_FEED_REL = 0.05
# The diagonal error is checked for growing in step with the feed only when
# the fastest scored feed is at least this many times the slowest.
LINEARITY_MIN_SPAN = 1.5


def build_plan(
    axis_a: AxisSetup,
    axis_b: AxisSetup,
    options: Optional[Dict[str, Any]] = None,
    dt: float = 0.001,
) -> Dict[str, Any]:
    """The moves of a measure-only run on two axes, in the order to play them.

    Options: ``stroke`` (units), ``feed`` (units per second), ``feed_factors``
    (default 1, 0.5, 2), ``scored_turns`` (default 2). Defaults come from the
    two axes' single-axis test moves (the smaller stroke and feed).

    Returns ``{"axes": [a, b], "unit", "stroke", "radius", "feed", "dt",
    "box": {axis: [lo, hi]}, "notes": [...], "moves": [ContourPath, ...]}``.
    Each move's meta also carries ``creep`` (the travel-check pass, at a tenth
    of the feed, not scored) and ``room`` (the stop_room result).
    """
    opts = dict(options or {})
    if axis_a.name == axis_b.name or axis_a.slave == axis_b.slave:
        raise ContourError("pick two different axes")
    for axis in (axis_a, axis_b):
        if axis.unit != "mm":
            raise ContourError(f"axis {axis.name} is a rotary axis: contour moves need two linear axes")
    if axis_a.unit != axis_b.unit:
        raise ContourError("the two axes must use the same unit")
    if axis_a.vertical and axis_b.vertical:
        raise ContourError("only one of the two axes can be vertical")
    stims = [default_stimulus(axis_a), default_stimulus(axis_b)]
    stroke = float(opts.get("stroke") or min(s.stroke for s in stims))
    feed = float(opts.get("feed") or min(s.feed for s in stims) / 60.0)
    if stroke <= 0 or feed <= 0:
        raise ContourError("stroke and feed must be positive")
    factors = [float(f) for f in (opts.get("feed_factors") or FEED_FACTORS)]
    scored_turns = int(opts.get("scored_turns", 2))
    limits = [AxisLimits.of(axis_a), AxisLimits.of(axis_b)]
    travel = [(-float(a.travel_neg), float(a.travel_pos)) for a in (axis_a, axis_b)]
    a_path = PATH_ACCEL_SHARE * min(l.max_accel for l in limits)
    j_path = PATH_ACCEL_SHARE * min(l.max_jerk for l in limits)
    # Move toward the side with more room. A vertical axis only ever goes up.
    signs = [
        1.0 if (axis.vertical or axis.travel_pos >= axis.travel_neg) else -1.0
        for axis in (axis_a, axis_b)
    ]
    vertical = 0 if axis_a.vertical else 1 if axis_b.vertical else None
    centre_axis = vertical if vertical is not None else 0
    notes: List[str] = []

    def diag(angle: float) -> Callable[[float, float], ContourPath]:
        sg = list(signs)
        if angle < 0 and vertical is not None:
            # -45 sends one axis the other way: let that be the horizontal one.
            # (diagonal_path flips the second axis for -45, so a vertical first
            # axis needs nothing; a vertical second axis needs both flipped.)
            if vertical == 1:
                sg = [-sg[0], -sg[1]]
        return lambda f, s: diagonal_path(s, f, a_path, j_path, dt, angle, sg)

    def circ(cw: bool, turns: int) -> Callable[[float, float], ContourPath]:
        return lambda f, r: circle_path(r, f, a_path, j_path, dt, cw, turns, centre_axis, signs)

    shapes: List[Tuple[str, Callable[[int], Callable[[float, float], ContourPath]], float]] = [
        ("diagonal +45", lambda turns: diag(45.0), stroke),
        ("diagonal -45", lambda turns: diag(-45.0), stroke),
        ("circle ccw", lambda turns: circ(False, turns), stroke / 2.0),
        ("circle cw", lambda turns: circ(True, turns), stroke / 2.0),
    ]
    top = feed * max(factors)
    # One size per shape, fitted at the fastest feed, so every feed runs the same geometry.
    sizes: Dict[str, float] = {}
    for name, maker, size in shapes:
        _, used, _ = fit_stop_room(maker(scored_turns), top, size, limits, travel, dt)
        sizes[name] = used
        if used < size * 0.999:
            notes.append(f"{name}: made smaller ({used:.3g} mm instead of {size:.3g} mm) to keep room to stop.")
    moves: List[ContourPath] = []

    def add(name: str, maker: Callable[[float, float], ContourPath], f: float, creep: bool) -> None:
        path, _, room = fit_stop_room(maker, f, sizes[name], limits, travel, dt)
        path.meta["creep"] = creep
        path.meta["room"] = room
        path.meta["name"] = name + (" creep" if creep else "")
        path.meta["feed_factor"] = None if creep else round(f / feed, 6)
        if creep:
            path.meta["windows"] = []
        elif path.meta["lowered"]:
            notes.append(
                f"{name}: ran at {path.meta['feed']:.3g} mm/s, not {f:.3g}: the move is too short "
                "or the axis limits do not allow more."
            )
        moves.append(path)

    # Travel check first: every shape once, slowly. Both circle directions
    # trace the same points, so one creep turn covers both.
    for name, maker, _ in shapes[:3]:
        add(name, maker(0), top / CREEP_DIVISOR, True)
    kept: List[Tuple[float, float]] = []
    for factor in factors:
        start = len(moves)
        for name, maker, _ in shapes:
            add(name, maker(scored_turns), feed * factor, False)
        # The feed the report goes by: the diagonals' (contour_report, nominal).
        diag_feeds = [float(m.meta["feed"]) for m in moves[start:] if m.meta.get("kind") == "diagonal"]
        ran = float(np.mean(diag_feeds)) if diag_feeds else max(float(m.meta["feed"]) for m in moves[start:])
        same = next((f for f, r in kept if abs(ran - r) <= SAME_FEED_REL * max(ran, r)), None)
        if same is not None:
            # The axis limits lowered it to a feed already measured: it adds nothing.
            del moves[start:]
            notes.append(
                f"Feed x{factor:g} dropped: the axis limits bring it to the same feed as x{same:g}."
            )
            continue
        kept.append((factor, ran))
    factors = [f for f, _ in kept]
    box = {}
    for i, axis in enumerate((axis_a, axis_b)):
        lo = min(m.meta["room"]["axes"][i]["need"][0] for m in moves)
        hi = max(m.meta["room"]["axes"][i]["need"][1] for m in moves)
        box[axis.name] = [round(lo, 4) + 0.0, round(hi, 4) + 0.0]
    return {
        "axes": [axis_a.name, axis_b.name],
        "unit": axis_a.unit,
        "stroke": stroke,
        "radius": sizes["circle ccw"],
        "feed": feed,
        "feed_factors": factors,
        "dt": dt,
        "box": box,
        "notes": notes,
        "duration_s": float(sum(m.meta["duration_s"] for m in moves)),
        "moves": moves,
    }


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


def _rms(v: np.ndarray) -> float:
    return float(math.sqrt(float(np.mean(np.square(v))))) if v.size else 0.0


def _window_index(meta: Dict[str, Any], n: int, offset: int) -> List[np.ndarray]:
    out = []
    for i0, i1 in meta.get("windows") or []:
        lo, hi = max(0, int(i0) + offset), min(n, int(i1) + offset)
        if hi - lo >= 4:
            out.append(np.arange(lo, hi))
    return out


def _trace(cmd_x: np.ndarray, cmd_y: np.ndarray, pos_x: np.ndarray, pos_y: np.ndarray) -> Dict[str, Any]:
    step = max(1, int(math.ceil(cmd_x.size / float(TRACE_POINTS))))

    def thin(v: np.ndarray) -> List[float]:
        return [round(float(q), 6) for q in v[::step]]

    return {"step": step, "cmd_x": thin(cmd_x), "cmd_y": thin(cmd_y), "pos_x": thin(pos_x), "pos_y": thin(pos_y)}


def measure_move(
    meta: Dict[str, Any],
    cmd_x: Any,
    cmd_y: Any,
    pos_x: Any,
    pos_y: Any,
    dt: float,
    offset: int = 0,
) -> Dict[str, Any]:
    """Metrics of one captured move.

    The four arrays are commanded and measured positions in axis units
    relative to the start point, same rows. ``offset`` is the row of the
    path's sample 0 (the capture's pre-roll). Returns a JSON-safe dict:

    common: ``kind, name, feed, creep, scored`` (False when nothing could be
    scored), ``contour_peak, contour_rms`` (distance from the commanded
    path, scored samples only), ``ferr_rms`` ``[x, y]``, ``trace``.

    diagonal adds: ``shift`` (mean sideways offset per leg, magnitude),
    ``shift_signed`` (per leg), ``tau`` ``[x, y]`` seconds, ``ahead``
    ("x", "y" or ""), ``predicted_shift`` = v * |tau_x - tau_y| / 2.

    circle adds: ``radius_error_mean``, ``ellipse`` ``{"amp", "angle_deg",
    "c2", "s2"}`` (2nd harmonic of radial error against angle; ``angle_deg``
    is where the radius is largest, 0..180), ``reversal`` ``{"0": .., "90":
    .., "180": .., "270": ..}`` (peak radial error, harmonics removed, within
    5 degrees of each quadrant point; 0 and 180 are where the first axis
    reverses), ``clockwise``.
    """
    cx_ = np.asarray(cmd_x, dtype=float)
    cy_ = np.asarray(cmd_y, dtype=float)
    px = np.asarray(pos_x, dtype=float)
    py = np.asarray(pos_y, dtype=float)
    n = min(cx_.size, cy_.size, px.size, py.size)
    cx_, cy_, px, py = cx_[:n], cy_[:n], px[:n], py[:n]
    out: Dict[str, Any] = {
        "kind": meta.get("kind"),
        "name": meta.get("name"),
        "feed": float(meta.get("feed", 0.0)),
        "feed_factor": meta.get("feed_factor"),
        "creep": bool(meta.get("creep", False)),
        "scored": False,
        "trace": _trace(cx_, cy_, px, py),
    }
    wins = _window_index(meta, n, int(offset))
    if not wins:
        return out
    idx = np.concatenate(wins)
    out["ferr_rms"] = [_rms(cx_[idx] - px[idx]), _rms(cy_[idx] - py[idx])]
    if meta.get("kind") == "diagonal":
        ux, uy = (float(v) for v in meta["direction"])
        err = -px * uy + py * ux  # signed distance from the line, left of travel positive
        out["contour_peak"] = float(np.max(np.abs(err[idx])))
        out["contour_rms"] = _rms(err[idx])
        shifts, taus_x, taus_y = [], [], []
        for w in wins:
            shifts.append(float(np.mean(err[w])))
            vx = float(cx_[w[-1]] - cx_[w[0]]) / ((w.size - 1) * dt)
            vy = float(cy_[w[-1]] - cy_[w[0]]) / ((w.size - 1) * dt)
            if abs(vx) > 1e-9:
                taus_x.append(float(np.mean(cx_[w] - px[w])) / vx)
            if abs(vy) > 1e-9:
                taus_y.append(float(np.mean(cy_[w] - py[w])) / vy)
        tau_x = float(np.mean(taus_x)) if taus_x else 0.0
        tau_y = float(np.mean(taus_y)) if taus_y else 0.0
        out["shift_signed"] = shifts
        out["shift"] = float(np.mean(np.abs(shifts)))
        out["tau"] = [tau_x, tau_y]
        out["ahead"] = "" if abs(tau_x - tau_y) < 1e-7 else ("x" if tau_x < tau_y else "y")
        out["predicted_shift"] = out["feed"] * abs(tau_x - tau_y) / 2.0
    elif meta.get("kind") == "circle":
        ccx, ccy = (float(v) for v in meta["centre"])
        radius = float(meta["radius"])
        r_err = np.hypot(px - ccx, py - ccy) - radius
        # Measured angle: radius and angle of the same point. Against the
        # commanded angle a lag along the path would turn the ellipse, one
        # way for each direction, and read as a lag mismatch.
        phi = np.arctan2(py - ccy, px - ccx)
        e, p = r_err[idx], phi[idx]
        basis = np.column_stack([np.ones_like(p), np.cos(p), np.sin(p), np.cos(2 * p), np.sin(2 * p)])
        coef, *_ = np.linalg.lstsq(basis, e, rcond=None)
        resid = e - basis @ coef
        c2, s2 = float(coef[3]), float(coef[4])
        out["contour_peak"] = float(np.max(np.abs(e)))
        out["contour_rms"] = _rms(e)
        out["radius_error_mean"] = float(coef[0])
        out["ellipse"] = {
            "amp": float(math.hypot(c2, s2)),
            "angle_deg": float(math.degrees(0.5 * math.atan2(s2, c2)) % 180.0),
            "c2": c2,
            "s2": s2,
        }
        half = math.radians(QUADRANT_HALF_WIDTH_DEG)
        reversal = {}
        for deg in (0, 90, 180, 270):
            d = np.abs(np.angle(np.exp(1j * (p - math.radians(deg)))))
            near = d <= half
            reversal[str(deg)] = float(np.max(np.abs(resid[near]))) if np.any(near) else 0.0
        out["reversal"] = reversal
        out["clockwise"] = bool(meta.get("clockwise"))
    else:
        return out
    out["scored"] = True
    return out


def _um(value: float) -> str:
    return f"{value * 1000.0:.1f} um"


def contour_report(results: Sequence[Dict[str, Any]], axes: Sequence[str] = ("X", "Y")) -> Dict[str, Any]:
    """Combine the ``measure_move`` results of one run.

    Returns ``{"axes", "contour_peak", "contour_rms" (worst scored move),
    "tau": [x, y] (mean over diagonals, seconds), "ahead": axis name or "",
    "feeds": [{"feed", "feed_factor", "diagonal_shift", "predicted_shift",
    "circle_feed", "circle_peak", "circle_rms", "radius_error_mean", "lag_ellipse",
    "geometry_ellipse", "reversal_peak"}, ...] (slowest first),
    "linearity": {"slope_s", "worst_dev", "proportional"} or None,
    "summary": [sentences]}``.

    ``lag_ellipse`` is half the clockwise minus counter-clockwise 2nd
    harmonic (lag mismatch flips with direction), ``geometry_ellipse`` half
    their sum (scale mismatch and the like do not flip).
    """
    scored = [r for r in results if r.get("scored")]
    name_a, name_b = (str(a) for a in axes)
    report: Dict[str, Any] = {
        "axes": [name_a, name_b],
        "contour_peak": max((r["contour_peak"] for r in scored), default=0.0),
        "contour_rms": max((r["contour_rms"] for r in scored), default=0.0),
        "tau": [0.0, 0.0],
        "ahead": "",
        "feeds": [],
        "linearity": None,
        "summary": [],
    }
    if not scored:
        report["summary"] = ["Nothing was scored.", CANNOT_SEE]
        return report
    diags = [r for r in scored if r["kind"] == "diagonal"]
    if diags:
        tx = float(np.mean([r["tau"][0] for r in diags]))
        ty = float(np.mean([r["tau"][1] for r in diags]))
        report["tau"] = [tx, ty]
        report["ahead"] = "" if abs(tx - ty) < 1e-6 else (name_a if tx < ty else name_b)
    groups: Dict[Any, List[Dict[str, Any]]] = {}
    for r in scored:
        key = r.get("feed_factor")
        groups.setdefault(key if key is not None else round(r["feed"], 3), []).append(r)

    def nominal(group: List[Dict[str, Any]]) -> float:
        d = [r["feed"] for r in group if r["kind"] == "diagonal"]
        return float(np.mean(d)) if d else float(max(r["feed"] for r in group))

    for group in sorted(groups.values(), key=nominal):
        feed = nominal(group)
        d = [r for r in group if r["kind"] == "diagonal"]
        c = [r for r in group if r["kind"] == "circle"]
        row: Dict[str, Any] = {"feed": feed, "feed_factor": group[0].get("feed_factor")}
        if d:
            row["diagonal_shift"] = float(np.mean([r["shift"] for r in d]))
            row["predicted_shift"] = float(np.mean([r["predicted_shift"] for r in d]))
        if c:
            row["circle_feed"] = float(min(r["feed"] for r in c))  # lower than feed if the circle had to slow down
            row["circle_peak"] = max(r["contour_peak"] for r in c)
            row["circle_rms"] = max(r["contour_rms"] for r in c)
            row["radius_error_mean"] = float(np.mean([r["radius_error_mean"] for r in c]))
            row["reversal_peak"] = max(max(r["reversal"].values()) for r in c)
            cw = [r for r in c if r["clockwise"]]
            ccw = [r for r in c if not r["clockwise"]]
            if cw and ccw:
                dc = cw[0]["ellipse"]["c2"] - ccw[0]["ellipse"]["c2"]
                ds = cw[0]["ellipse"]["s2"] - ccw[0]["ellipse"]["s2"]
                sc = cw[0]["ellipse"]["c2"] + ccw[0]["ellipse"]["c2"]
                ss = cw[0]["ellipse"]["s2"] + ccw[0]["ellipse"]["s2"]
                row["lag_ellipse"] = 0.5 * math.hypot(dc, ds)
                row["geometry_ellipse"] = 0.5 * math.hypot(sc, ss)
        report["feeds"].append(row)
    pts = [(row["feed"], row["diagonal_shift"]) for row in report["feeds"] if "diagonal_shift" in row]
    feeds_seen = sorted(p[0] for p in pts)
    distinct = [f for i, f in enumerate(feeds_seen) if i == 0 or f > feeds_seen[i - 1] * (1 + SAME_FEED_REL)]
    spread_ok = len(distinct) >= 2 and distinct[-1] >= LINEARITY_MIN_SPAN * distinct[0] > 0
    lin_note = ""
    if len(pts) >= 2 and not spread_ok:
        lin_note = (
            "The feeds were too close together to tell whether the diagonal error grows with the feed"
            f" (it needs the fastest at least {LINEARITY_MIN_SPAN:g} x the slowest)."
        )
    if len(pts) >= 2 and spread_ok:
        f = np.array([p[0] for p in pts])
        s = np.array([p[1] for p in pts])
        slope = float(np.sum(f * s) / np.sum(f * f))  # line through zero
        worst = float(np.max(np.abs(s - slope * f)))
        report["linearity"] = {
            "slope_s": slope,
            "worst_dev": worst,
            "proportional": bool(worst <= max(0.25 * float(np.max(s)), 2e-4)),
        }
    # ---- plain words
    summary: List[str] = []
    top = report["feeds"][-1]
    summary.append(
        f"Largest distance from the path: {_um(report['contour_peak'])} peak, "
        f"{_um(report['contour_rms'])} RMS."
    )
    if diags:
        tx, ty = report["tau"]
        if report["ahead"]:
            behind = name_b if report["ahead"] == name_a else name_a
            summary.append(
                f"{behind} lags {abs(tx - ty) * 1000.0:.2f} ms more than {report['ahead']} "
                f"({name_a} {tx * 1000.0:.2f} ms, {name_b} {ty * 1000.0:.2f} ms)."
            )
        else:
            summary.append(f"{name_a} and {name_b} lag by the same time ({tx * 1000.0:.2f} ms).")
        if "diagonal_shift" in top:
            summary.append(
                f"At {top['feed']:.3g} mm/s the diagonal sits {_um(top['diagonal_shift'])} off the line; "
                f"the lag difference predicts {_um(top['predicted_shift'])}."
            )
    lin = report["linearity"]
    if lin_note:
        summary.append(lin_note)
    if lin is not None:
        summary.append(
            "The diagonal error grows in step with the feed, as a lag difference does."
            if lin["proportional"]
            else "The diagonal error does not grow in step with the feed: something other than a plain lag difference is at work."
        )
    if "lag_ellipse" in top:
        summary.append(
            f"Circle at {top['circle_feed']:.3g} mm/s: {_um(top['lag_ellipse'])} of ellipse flips with the direction "
            f"(lag mismatch), {_um(top['geometry_ellipse'])} does not (scale or geometry)."
        )
    if "radius_error_mean" in top:
        summary.append(
            f"Mean radius error {top['radius_error_mean'] * 1000.0:+.1f} um, "
            f"largest spike at a reversal {_um(top['reversal_peak'])} (reported only)."
        )
    summary.append("Nothing was written to a drive.")
    summary.append(CANNOT_SEE)
    report["summary"] = summary
    return report
