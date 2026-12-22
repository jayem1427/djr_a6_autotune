"""Two-axis contour paths and metrics (engine/contour.py). Pure numpy: no bus."""

from __future__ import annotations

import math

import numpy as np
import pytest

from djr_a6_autotune.contracts import AxisSetup
from djr_a6_autotune.engine import contour
from djr_a6_autotune.engine.contour import (
    AxisLimits,
    ContourError,
    build_plan,
    circle_path,
    contour_report,
    diagonal_path,
    fit_feed,
    fit_stop_room,
    measure_move,
    stop_room,
    within_limits,
)
from djr_a6_autotune.engine.trajectory import derivative_peaks

DT = 0.001
CPU = 13107.2  # counts per mm on the mill
A, J = 1500.0, 30000.0
LIM = [AxisLimits(500.0, 6865.0, 60000.0), AxisLimits(500.0, 6865.0, 60000.0)]


def axis(name="X", slave=0, **kw):
    base = dict(travel_neg=10.0, travel_pos=10.0, max_vel=500.0, max_accel=6865.0, max_jerk=60000.0)
    base.update(kw)
    return AxisSetup(name=name, slave=slave, **base)


def at_rest_on_start(path):
    for arr in (path.x, path.y):
        assert arr[0] == 0.0 and arr[-1] == 0.0
        assert arr[1] - arr[0] == pytest.approx(0.0, abs=1e-4)
        assert arr[-1] - arr[-2] == pytest.approx(0.0, abs=1e-4)


def lag(cmd, tau, dt=DT):
    """First-order lag with time constant tau (steady-state lag = v * tau)."""
    out = np.empty_like(cmd)
    y = cmd[0]
    k = dt / (tau + dt)
    for i, c in enumerate(cmd):
        y += k * (c - y)
        out[i] = y
    return out


# ------------------------------------------------------------------ paths


@pytest.mark.parametrize("angle", [45.0, -45.0])
def test_diagonal_starts_and_ends_at_rest_and_stays_on_the_line(angle):
    p = diagonal_path(8.0, 50.0, A, J, DT, angle)
    at_rest_on_start(p)
    ux, uy = p.meta["direction"]
    assert uy == pytest.approx(math.copysign(ux, angle))
    xc, yc = np.round(p.x * CPU), np.round(p.y * CPU)
    off = np.abs(-xc * uy + yc * ux)
    assert off.max() <= 1.0  # counts
    assert np.hypot(p.x, p.y).max() == pytest.approx(8.0)
    assert len(p.meta["windows"]) == 2
    for i0, i1 in p.meta["windows"]:
        v = np.hypot(np.diff(p.x[i0:i1]), np.diff(p.y[i0:i1])) / DT
        assert v.min() == pytest.approx(p.meta["feed"], rel=1e-3)
        assert v.max() == pytest.approx(p.meta["feed"], rel=1e-3)


@pytest.mark.parametrize("cw", [False, True])
@pytest.mark.parametrize("centre_axis", [0, 1])
def test_circle_starts_and_ends_at_rest_on_the_start_and_stays_on_the_circle(cw, centre_axis):
    p = circle_path(4.0, 50.0, A, J, DT, clockwise=cw, centre_axis=centre_axis)
    at_rest_on_start(p)
    cx, cy = p.meta["centre"]
    assert (cx, cy) == ((4.0, 0.0) if centre_axis == 0 else (0.0, 4.0))
    r = np.hypot(np.round(p.x * CPU) - cx * CPU, np.round(p.y * CPU) - cy * CPU)
    assert np.abs(r - 4.0 * CPU).max() <= 1.0
    assert p.meta["clockwise"] is cw
    assert p.meta["feed"] == pytest.approx(50.0, rel=0.01)
    # turning sense, measured: signed area swept about the centre
    area = np.sum((p.x[:-1] - cx) * np.diff(p.y) - (p.y[:-1] - cy) * np.diff(p.x))
    assert bool(area < 0) is cw
    (i0, i1), = p.meta["windows"]
    v = np.hypot(np.diff(p.x[i0:i1]), np.diff(p.y[i0:i1])) / DT
    assert v.min() == pytest.approx(p.meta["feed"], rel=1e-3)
    # the scored window is two full turns
    assert (i1 - i0) * DT * p.meta["feed"] == pytest.approx(2 * 2 * math.pi * 4.0, rel=2e-3)
    assert p.meta["turns"] == 3


def test_circle_reaches_speed_within_a_quarter_turn_or_slows_down():
    fast = circle_path(1.0, 200.0, 500.0, 5000.0, DT)
    assert fast.meta["lowered"] and fast.meta["feed"] < 200.0
    (i0, _), = fast.meta["windows"]
    v = math.hypot(fast.x[i0 + 1] - fast.x[i0], fast.y[i0 + 1] - fast.y[i0]) / DT
    assert v == pytest.approx(fast.meta["feed"], rel=1e-3)


def test_vertical_axis_goes_up_first_and_never_below_the_start():
    for cw in (False, True):
        p = circle_path(4.0, 40.0, A, J, DT, clockwise=cw, centre_axis=1)
        assert p.y.min() >= -1e-9
        moving = np.flatnonzero(np.abs(np.diff(p.y)) > 1e-9)
        assert p.y[moving[0] + 1] > 0
    plan = build_plan(axis("X", 0), axis("Z", 2, vertical=True, travel_neg=0.0, travel_pos=20.0))
    for m in plan["moves"]:
        assert m.y.min() >= -1e-9, m.meta["name"]
    plan = build_plan(axis("Z", 2, vertical=True, travel_neg=0.0, travel_pos=20.0), axis("X", 0))
    for m in plan["moves"]:
        assert m.x.min() >= -1e-9, m.meta["name"]


def test_creep_circle_is_one_turn_with_nothing_scored():
    p = circle_path(4.0, 5.0, A, J, DT, scored_turns=0)
    assert p.meta["turns"] == 1 and p.meta["windows"] == []
    at_rest_on_start(p)


def test_bad_arguments_are_refused():
    with pytest.raises(ContourError):
        diagonal_path(8.0, 50.0, A, J, DT, 30.0)
    with pytest.raises(ContourError):
        circle_path(0.0, 50.0, A, J, DT)
    with pytest.raises(ContourError):
        circle_path(4.0, 50.0, A, J, DT, centre_axis=2)


# ----------------------------------------------------------------- limits


def test_paths_respect_each_axis_speed_acceleration_and_jerk():
    weak = [AxisLimits(100.0, 2000.0, 50000.0), AxisLimits(60.0, 1500.0, 20000.0)]
    a = 0.5 * 1500.0
    j = 0.5 * 20000.0
    for make in (
        lambda f: diagonal_path(8.0, f, a, j, DT),
        lambda f: circle_path(4.0, f, a, j, DT),
        lambda f: circle_path(4.0, f, a, j, DT, clockwise=True, centre_axis=1),
    ):
        p = fit_feed(make, 200.0, weak, DT)
        assert p.meta["lowered"] and p.meta["feed"] < 200.0
        assert p.meta["feed_requested"] == 200.0
        for arr, lim in zip((p.x, p.y), weak):
            v, acc, jerk = derivative_peaks(arr, DT)
            assert v <= 0.8 * lim.max_vel
            assert acc <= 0.8 * lim.max_accel
            assert jerk <= 0.8 * lim.max_jerk
        assert within_limits(p, weak, DT)


def test_a_feed_that_fits_is_not_lowered():
    p = fit_feed(lambda f: circle_path(4.0, f, A, J, DT), 30.0, LIM, DT)
    assert not p.meta["lowered"] and p.meta["feed"] == pytest.approx(30.0, rel=0.01)


def test_circle_feed_is_lowered_for_centripetal_acceleration():
    # v^2 / R at 100 mm/s on 1 mm radius is 10000 mm/s^2: over 80 % of 6865
    p = fit_feed(lambda f: circle_path(1.0, f, 200.0, 20000.0, DT), 100.0, LIM, DT)
    assert p.meta["lowered"]
    assert p.meta["feed"] ** 2 / 1.0 <= 0.8 * 6865.0 * 1.01


def test_stop_room_rule():
    # a path that brakes more gently than the stop ramp needs only its own extent
    p = circle_path(4.0, 50.0, A, J, DT)
    room = stop_room(p, LIM, [(-10.0, 10.0), (-10.0, 10.0)], DT)
    assert room["fits"]
    ax = room["axes"][0]
    assert ax["box"] == pytest.approx([0.0, 8.0], abs=1e-6)
    assert ax["need"] == pytest.approx([0.0, 8.0], abs=1e-3) and ax["margin"] < 1e-3
    assert not stop_room(p, LIM, [(-10.0, 7.9), (-10.0, 10.0)], DT)["fits"]
    # a stop ramp weaker than the path's braking needs v^2 / (2 a) more
    soft = [AxisLimits(500.0, 200.0, 60000.0)] * 2
    d = diagonal_path(8.0, 50.0, A, J, DT)
    room = stop_room(d, soft, [(-10.0, 10.0), (-10.0, 6.0)], DT)
    ax = room["axes"][0]
    v = 50.0 / math.sqrt(2.0)
    assert 0.5 * v * v / 400.0 < ax["margin"] <= v * v / 400.0 + 1e-6
    assert ax["need"][1] == pytest.approx(ax["box"][1] + ax["margin"])
    assert ax["fits"] and not room["axes"][1]["fits"] and not room["fits"]


def test_fit_stop_room_lowers_feed_then_size():
    soft = [AxisLimits(500.0, 200.0, 60000.0)] * 2
    make = lambda f, s: diagonal_path(s, f, A, J, DT)  # noqa: E731
    # limits not binding (fraction 50): only the room to stop makes it slow down
    path, used, room = fit_stop_room(make, 50.0, 8.0, soft, [(-10.0, 6.0), (-10.0, 6.0)], DT, fraction=50.0)
    assert room["fits"] and used == 8.0 and path.meta["feed"] < 30.0 and not path.meta["shrunk"]
    assert path.meta["lowered"] and path.meta["feed_requested"] == 50.0
    make = lambda f, r: circle_path(r, f, A, J, DT)  # noqa: E731
    path, used, room = fit_stop_room(make, 50.0, 4.0, LIM, [(-10.0, 5.0), (-10.0, 10.0)], DT)
    assert room["fits"] and used < 4.0 and path.meta["shrunk"]
    assert path.x.max() <= 5.0
    with pytest.raises(ContourError):
        fit_stop_room(make, 50.0, 4.0, LIM, [(0.0, 0.0), (-10.0, 10.0)], DT)


# ------------------------------------------------------------------- plan


def test_plan_order_feeds_and_box():
    plan = build_plan(axis("X", 0), axis("Y", 1))
    names = [m.meta["name"] for m in plan["moves"]]
    assert names[:3] == ["diagonal +45 creep", "diagonal -45 creep", "circle ccw creep"]
    assert names[3:7] == ["diagonal +45", "diagonal -45", "circle ccw", "circle cw"]
    # x2 is dropped: on an 8 mm stroke the diagonal cannot go faster than at x1
    assert len(names) == 3 + 4 * 2
    assert any("Feed ×2 dropped" in n for n in plan["notes"])
    assert plan["stroke"] == 8.0 and plan["radius"] == 4.0
    creep = plan["moves"][:3]
    assert all(m.meta["creep"] and m.meta["windows"] == [] for m in creep)
    top = plan["feed"] * 2.0
    for m in creep:
        assert m.meta["feed"] <= top / 10.0 * 1.001
    factors = [m.meta["feed_factor"] for m in plan["moves"][3:]]
    assert factors == [1.0] * 4 + [0.5] * 4
    for m in plan["moves"]:
        at_rest_on_start(m)
        assert m.meta["room"]["fits"]
        assert within_limits(m, LIM, DT)
    assert plan["box"]["X"] == pytest.approx([0.0, 8.0], abs=1e-3)  # X only ever goes one way
    lo, hi = plan["box"]["Y"]
    assert -10.0 <= lo <= -4.0 and 4.0 <= hi <= 10.0
    assert plan["duration_s"] == pytest.approx(sum(m.meta["duration_s"] for m in plan["moves"]))


def test_plan_moves_toward_the_roomier_side_and_shrinks_to_fit():
    plan = build_plan(axis("X", 0, travel_neg=10.0, travel_pos=2.0), axis("Y", 1))
    circle = next(m for m in plan["moves"] if m.meta["name"] == "circle ccw")
    assert circle.x.min() < -4.0 and circle.x.max() <= 1e-9
    small = build_plan(axis("X", 0), axis("Y", 1, travel_neg=1.5, travel_pos=10.0), {"stroke": 8.0, "feed": 40.0})
    assert small["radius"] < 4.0 and any("stopping distance" in n for n in small["notes"])
    for m in small["moves"]:
        assert m.y.min() >= -1.5


def test_plan_refusals():
    with pytest.raises(ContourError, match="two different"):
        build_plan(axis("X", 0), axis("X", 0))
    with pytest.raises(ContourError, match="two different"):
        build_plan(axis("X", 0), axis("Y", 0))
    with pytest.raises(ContourError, match="rotary"):
        build_plan(axis("X", 0), axis("A", 3, unit="deg"))
    with pytest.raises(ContourError, match="vertical"):
        build_plan(axis("Z", 2, vertical=True), axis("W", 3, vertical=True))


# ---------------------------------------------------------------- metrics


def test_identical_axes_have_no_contour_error_on_the_diagonal():
    p = diagonal_path(8.0, 50.0, A, J, DT)
    r = measure_move(p.meta, p.x, p.y, lag(p.x, 0.002), lag(p.y, 0.002), DT)
    assert r["scored"] and r["contour_peak"] < 1e-9
    assert r["tau"] == pytest.approx([0.002, 0.002], rel=0.01)
    assert r["ahead"] == ""
    perfect = measure_move(p.meta, p.x, p.y, p.x, p.y, DT)
    assert perfect["contour_peak"] == 0.0 and perfect["shift"] == 0.0


@pytest.mark.parametrize("angle", [45.0, -45.0])
@pytest.mark.parametrize("taus", [(0.003, 0.001), (0.0005, 0.0025)])
def test_diagonal_shift_matches_v_dtau_over_2(angle, taus):
    p = diagonal_path(20.0, 50.0, A, J, DT, angle)
    r = measure_move(p.meta, p.x, p.y, lag(p.x, taus[0]), lag(p.y, taus[1]), DT)
    want = 50.0 * abs(taus[0] - taus[1]) / 2.0
    assert r["shift"] == pytest.approx(want, rel=0.02)
    assert r["predicted_shift"] == pytest.approx(want, rel=0.02)
    assert r["tau"] == pytest.approx(list(taus), rel=0.02)
    assert r["ahead"] == ("y" if taus[0] > taus[1] else "x")
    out, back = r["shift_signed"]
    assert out * back < 0  # the sideways shift flips on the way back


def test_capture_offset_is_honoured():
    p = diagonal_path(20.0, 50.0, A, J, DT)
    pad = np.zeros(100)
    cx, cy = np.concatenate([pad, p.x]), np.concatenate([pad, p.y])
    r = measure_move(p.meta, cx, cy, lag(cx, 0.003), lag(cy, 0.001), DT, offset=100)
    assert r["shift"] == pytest.approx(50.0 * 0.002 / 2.0, rel=0.02)


def test_circle_lag_mismatch_is_an_ellipse_at_45_degrees_that_flips_with_direction():
    tx, ty, v = 0.003, 0.001, 50.0
    res = {}
    for cw in (False, True):
        p = circle_path(10.0, v, A, J, DT, clockwise=cw)
        res[cw] = measure_move(p.meta, p.x, p.y, lag(p.x, tx), lag(p.y, ty), DT)
    for r in res.values():
        assert r["ellipse"]["amp"] == pytest.approx(v * (tx - ty) / 2.0, rel=0.02)
        assert min(abs(r["ellipse"]["angle_deg"] - a) for a in (45.0, 135.0)) < 2.0
        assert abs(r["ellipse"]["c2"]) < 0.05 * r["ellipse"]["amp"]
    assert res[False]["ellipse"]["s2"] * res[True]["ellipse"]["s2"] < 0
    assert abs(res[False]["ellipse"]["angle_deg"] - res[True]["ellipse"]["angle_deg"]) == pytest.approx(90.0, abs=3.0)
    report = contour_report(list(res.values()))
    row = report["feeds"][0]
    assert row["lag_ellipse"] == pytest.approx(v * (tx - ty) / 2.0, rel=0.02)
    assert row["geometry_ellipse"] < 0.05 * row["lag_ellipse"]
    # both axes lag, so the circle is also a little small
    assert row["radius_error_mean"] < 0


def test_circle_scale_error_is_an_ellipse_on_the_axes_that_does_not_flip():
    eps, R = 0.001, 10.0
    res = []
    for cw in (False, True):
        p = circle_path(R, 30.0, A, J, DT, clockwise=cw)
        cx = p.meta["centre"][0]
        res.append(measure_move(p.meta, p.x, p.y, cx + (p.x - cx) * (1 + eps), p.y, DT))
    for r in res:
        assert r["ellipse"]["amp"] == pytest.approx(eps * R / 2.0, rel=0.02)
        assert min(r["ellipse"]["angle_deg"], 180.0 - r["ellipse"]["angle_deg"]) < 1.0  # on the X axis
        assert r["radius_error_mean"] == pytest.approx(eps * R / 2.0, rel=0.02)
    row = contour_report(res)["feeds"][0]
    assert row["geometry_ellipse"] == pytest.approx(eps * R / 2.0, rel=0.02)
    assert row["lag_ellipse"] < 0.02 * row["geometry_ellipse"]


def test_circle_with_identical_axes_and_reversal_spike():
    p = circle_path(10.0, 50.0, A, J, DT)
    same = measure_move(p.meta, p.x, p.y, p.x, p.y, DT)
    assert same["contour_peak"] < 1e-9 and same["ellipse"]["amp"] < 1e-9
    # a 5 um bump where the first axis reverses at angle 0
    cx, cy = p.meta["centre"]
    phi = np.arctan2(p.y - cy, p.x - cx)
    bump = 0.005 * np.exp(-0.5 * (phi / math.radians(2.0)) ** 2)
    r = measure_move(p.meta, p.x, p.y, cx + (p.x - cx) * (1 + bump / 10.0), cy + (p.y - cy) * (1 + bump / 10.0), DT)
    assert r["reversal"]["0"] == pytest.approx(0.005, rel=0.15)
    assert r["reversal"]["180"] < 0.001 and r["reversal"]["90"] < 0.001


def test_report_table_linearity_and_words():
    plan = build_plan(axis("X", 0, travel_pos=30.0), axis("Y", 1, travel_neg=30.0, travel_pos=30.0),
                      {"stroke": 24.0, "feed": 40.0})
    results = [
        measure_move(m.meta, m.x, m.y, lag(m.x, 0.003), lag(m.y, 0.001), DT) for m in plan["moves"]
    ]
    assert not any(r["scored"] for r in results[:3])  # creep passes
    report = contour_report(results, plan["axes"])
    feeds = [row["feed"] for row in report["feeds"]]
    assert feeds == pytest.approx([20.0, 40.0, 80.0], rel=0.01)
    assert [row["feed_factor"] for row in report["feeds"]] == [0.5, 1.0, 2.0]
    assert report["feeds"][-1]["circle_feed"] <= 80.0
    for row in report["feeds"]:
        assert row["diagonal_shift"] == pytest.approx(row["feed"] * 0.001, rel=0.03)
        assert row["predicted_shift"] == pytest.approx(row["diagonal_shift"], rel=0.03)
    assert report["linearity"]["proportional"]
    assert report["linearity"]["slope_s"] == pytest.approx(0.001, rel=0.03)  # (tau_x - tau_y) / 2
    assert report["ahead"] == "Y"
    assert report["tau"] == pytest.approx([0.003, 0.001], rel=0.03)
    text = " ".join(report["summary"])
    assert "Lag mismatch 2.00 ms, Y ahead of X (X 3.00 ms, Y 1.00 ms)" in text
    assert "Not a ballbar test" in text and "Nothing was written" in text
    import json

    json.dumps(report)
    json.dumps(results)
    assert len(results[5]["trace"]["cmd_x"]) <= contour.TRACE_POINTS


def test_report_flags_an_error_that_is_not_proportional_to_feed():
    rows = []
    for feed, shift in ((20.0, 0.010), (40.0, 0.010), (80.0, 0.010)):
        rows.append({"scored": True, "kind": "diagonal", "feed": feed, "feed_factor": feed / 40.0, "contour_peak": shift,
                     "contour_rms": shift, "shift": shift, "predicted_shift": 0.0, "tau": [0.0, 0.0]})
    report = contour_report(rows)
    assert report["linearity"]["proportional"] is False
    assert contour_report([])["summary"][0] == "No scored move."


def test_ellipse_is_fitted_against_the_measured_angle_so_lag_does_not_turn_it():
    # Both axes lag the same angle along the path, and X has a scale error.
    # The ellipse stays on the X axis in both directions: no lag mismatch.
    eps, R, delta = 0.001, 10.0, 0.1
    res = []
    for cw in (False, True):
        p = circle_path(R, 30.0, A, J, DT, clockwise=cw)
        cx, cy = p.meta["centre"]
        ang = np.arctan2(p.y - cy, p.x - cx) + (delta if cw else -delta)  # behind the command
        rad = np.hypot(p.x - cx, p.y - cy)
        lx, ly = cx + rad * np.cos(ang), cy + rad * np.sin(ang)
        res.append(measure_move(p.meta, p.x, p.y, cx + (lx - cx) * (1 + eps), ly, DT))
    for r in res:
        assert min(r["ellipse"]["angle_deg"], 180.0 - r["ellipse"]["angle_deg"]) < 1.0
    row = contour_report(res)["feeds"][0]
    assert row["lag_ellipse"] < 0.05 * row["geometry_ellipse"]


def test_linearity_needs_distinct_feeds_that_span_enough():
    def rows(feeds):
        return [{"scored": True, "kind": "diagonal", "feed": f, "feed_factor": i, "contour_peak": 0.01,
                 "contour_rms": 0.01, "shift": 0.01, "predicted_shift": 0.0, "tau": [0.0, 0.0]}
                for i, f in enumerate(feeds)]
    for feeds in ((40.0, 40.0, 40.0), (40.0, 50.0)):  # lowered to one feed; or too close together
        report = contour_report(rows(feeds))
        assert report["linearity"] is None, feeds
        assert any("feed range too narrow" in s for s in report["summary"])
    assert contour_report(rows((20.0, 40.0)))["linearity"] is not None


def test_plan_drops_a_feed_factor_that_ends_up_at_the_same_feed():
    slow = dict(max_vel=50.0)
    plan = build_plan(axis("X", 0, travel_pos=30.0, **slow), axis("Y", 1, travel_neg=30.0, travel_pos=30.0, **slow),
                      {"stroke": 24.0, "feed": 40.0, "feed_factors": [1.0, 2.0, 4.0]})
    scored = [m for m in plan["moves"] if not m.meta["creep"]]
    factors = sorted({m.meta["feed_factor"] for m in scored})
    assert factors == [1.0, 2.0]  # 4 x ran at the same feed as 2 x
    assert plan["feed_factors"] == [1.0, 2.0]
    assert any("same feed" in n for n in plan["notes"])


@pytest.mark.parametrize("scored_turns", [2, 3, 4, 5])
def test_circle_direction_holds_for_three_to_six_turns_and_every_mirror(scored_turns):
    for cw in (False, True):
        for centre_axis in (0, 1):
            for signs in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                p = circle_path(2.0, 40.0, A, J, DT, cw, scored_turns, centre_axis, signs)
                cx, cy = p.meta["centre"]
                area = np.sum((p.x[:-1] - cx) * np.diff(p.y) - (p.y[:-1] - cy) * np.diff(p.x))
                assert bool(area < 0) is cw, (cw, centre_axis, signs)
                assert p.meta["clockwise"] is cw
