"""The stall ("obstruction") detector of the core: an axis that stops moving
while the command goes on is a crash, not a tuning result.

A simulated hard stop (``wall_pos`` / ``wall_neg``) stands in for the end of
travel a user forgot about.
"""

from __future__ import annotations

import numpy as np
import pytest
from rt_helpers import CPR, a6_config, axis_of, cmd_of, settle, smooth_move, stiffen, wr16

from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import is_obstruction

MM = 13107.2  # counts per mm on the mill


def _ramp(start: float, dist: float, speed: float, cycle_s: float = 0.001) -> np.ndarray:
    """Constant-speed move with short smooth ends. speed in counts/s."""
    n = max(int(abs(dist) / speed / cycle_s), 20)
    tau = np.arange(1, n + 1) / n
    blend = 10 * tau**3 - 15 * tau**4 + 6 * tau**5
    lin = tau
    w = np.clip(np.minimum(tau, 1 - tau) * 10, 0, 1)  # blend in/out over 10 % each end
    x = start + dist * (w * lin + (1 - w) * blend)
    return np.concatenate([[start], x])


def test_wall_mid_move_is_an_obstruction_and_the_drive_lets_go(make_bus):
    bus = make_bus(1)
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    wall = x0 + 4 * MM
    bus.sim_set_param(0, "wall_pos", wall)
    traj = smooth_move(x0, 8 * MM, 0.4)  # 8 mm in 0.4 s: about 37 mm/s at the wall
    cap = bus.play({0: traj}, pre_s=0.05, post_s=0.3).wait(20)

    assert cap.aborted and is_obstruction(cap.abort_reason), cap.abort_reason
    assert "slave 0" in cap.abort_reason
    snap = bus.snapshot()
    assert snap.stop_latched and is_obstruction(snap.stop_reason)
    assert bus.snapshot_extra()["stop_code"] == rt.STOP_OBSTRUCTION
    a = axis_of(bus, 0)
    # The blocked drive is switched off so it stops pushing, without a fault.
    assert not a.enabled and not a.fault and not a.busy
    # It was caught close to the wall: the command never got 2 mm past it.
    assert cap.cmd[0].max() - wall < 2 * MM
    # ...and the command no longer sits ahead of the axis.
    assert abs(axis_of(bus, 0).cmd_counts - axis_of(bus, 0).pos_counts) < 50

    with pytest.raises(rt.StopLatched, match="obstruction"):
        bus.enable(0)
    bus.clear_stop()
    bus.enable(0)
    back = smooth_move(cmd_of(bus, 0), -2 * MM, 0.3)
    cap = bus.play({0: back}, pre_s=0.0, post_s=0.1).wait(20)
    assert not cap.aborted


def test_wall_at_creep_speed_is_caught_within_a_fraction_of_a_mm(make_bus):
    bus = make_bus(1)
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    wall = x0 + 2 * MM
    bus.sim_set_param(0, "wall_pos", wall)
    traj = _ramp(x0, 6 * MM, 3 * MM)  # 3 mm/s
    cap = bus.play({0: traj}, pre_s=0.05, post_s=0.2).wait(30)
    assert cap.aborted and is_obstruction(cap.abort_reason), cap.abort_reason
    assert cap.cmd[0].max() - wall < 0.3 * MM


def test_obstruction_wins_over_the_following_error_trip(make_bus):
    """The tuner's following-error trip (0.8 mm) fires before the stall has
    lasted its hold time. It is still reported as an obstruction, so a tuner
    does not take it for an unstable gain."""
    bus = make_bus(1, configs=[a6_config(0, ferr_trip_counts=0.8 * MM)])
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    bus.sim_set_param(0, "wall_pos", x0 + 4 * MM)
    cap = bus.play({0: smooth_move(x0, 8 * MM, 0.17)}, pre_s=0.05, post_s=0.3).wait(20)  # ~90 mm/s at the wall
    assert cap.aborted and is_obstruction(cap.abort_reason), cap.abort_reason
    assert not axis_of(bus, 0).enabled


def test_a_trip_too_tight_to_classify_is_reclassified_once_the_axis_is_seen_held(make_bus):
    """0.15 mm at 37 mm/s is 4 ms after contact: too early to tell a crash from
    a ringing axis. The stop is a following-error stop at first. The axis then
    stays short of its command and keeps pushing, and within the capture the
    stop is renamed and the drive switched off."""
    bus = make_bus(1, configs=[a6_config(0, ferr_trip_counts=0.15 * MM)])
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    bus.sim_set_param(0, "wall_pos", x0 + 4 * MM)
    cap = bus.play({0: smooth_move(x0, 8 * MM, 0.4)}, pre_s=0.05, post_s=0.4).wait(20)
    assert cap.aborted and is_obstruction(cap.abort_reason), cap.abort_reason
    assert bus.snapshot_extra()["stop_code"] == rt.STOP_OBSTRUCTION
    assert not axis_of(bus, 0).enabled and not axis_of(bus, 0).fault


def test_a_following_error_stop_in_free_air_stays_a_following_error_stop(make_bus):
    """Soft gains and a tight trip, nothing in the way: the axis catches up
    after the stop, so nothing is renamed and the drive stays on."""
    bus = make_bus(1, configs=[a6_config(0, ferr_trip_counts=0.3 * MM)])
    bus.enable(0)
    x0 = cmd_of(bus, 0)
    cap = bus.play({0: smooth_move(x0, 8 * MM, 0.3)}, pre_s=0.05, post_s=0.5).wait(20)
    assert cap.aborted and "following error" in cap.abort_reason
    assert bus.snapshot_extra()["stop_code"] != rt.STOP_OBSTRUCTION
    assert axis_of(bus, 0).enabled


def test_other_axes_ramp_down_when_one_is_blocked(make_bus):
    bus = make_bus(2)
    for s in (0, 1):
        bus.enable(s)
        stiffen(bus, s)
    x0, y0 = cmd_of(bus, 0), cmd_of(bus, 1)
    bus.sim_set_param(0, "wall_pos", x0 + 3 * MM)
    cap = bus.play(
        {0: smooth_move(x0, 8 * MM, 0.4), 1: smooth_move(y0, 8 * MM, 0.4)}, pre_s=0.05, post_s=0.3
    ).wait(20)
    assert cap.aborted and "obstruction slave 0" in cap.abort_reason
    y = axis_of(bus, 1)
    assert y.enabled and not y.busy  # stopped under control and still holding
    step = np.diff(cap.cmd[1])
    assert step[-20:].max() == 0 and np.abs(np.diff(step)).max() < 0.05 * MM  # no jerk to a halt


def test_a_free_move_never_reads_as_an_obstruction(make_bus):
    bus = make_bus(1)
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    for seconds in (0.15, 0.4, 3.0):
        traj = np.concatenate([smooth_move(x0, 8 * MM, seconds, dwell=0.1), smooth_move(x0 + 8 * MM, -8 * MM, seconds)[1:]])
        cap = bus.play({0: traj}, pre_s=0.02, post_s=0.1).wait(30)
        assert not cap.aborted, cap.abort_reason


def test_a_soft_untuned_loop_is_not_an_obstruction(make_bus):
    """Factory gains, no feedforward: the axis trails the command by tens of
    milliseconds at the start of every move. That lag is not a stall."""
    bus = make_bus(1)
    bus.set_ferr_trip(0, 0)  # the lag is large here; only the detector is under test
    bus.enable(0)
    x0 = cmd_of(bus, 0)
    for seconds in (0.2, 0.5):
        traj = np.concatenate([smooth_move(x0, 8 * MM, seconds, dwell=0.3), smooth_move(x0 + 8 * MM, -8 * MM, seconds)[1:]])
        cap = bus.play({0: traj}, pre_s=0.02, post_s=0.3).wait(30)
        assert not cap.aborted, cap.abort_reason


def test_an_unstable_loop_trips_as_following_error_not_as_obstruction(make_bus):
    """Gains far too high: the axis rings. It keeps moving and its torque
    reverses, so this must stay a tuning result."""
    bus = make_bus(1, configs=[a6_config(0, ferr_trip_counts=0.05 * MM)])
    bus.enable(0)
    stiffen(bus, 0, pos_gain=1500.0, speed_gain=1500.0)
    wr16(bus, 0, 0x2001, 0x03, 15)  # integral 0.15 ms
    x0 = cmd_of(bus, 0)
    try:
        cap = bus.play({0: smooth_move(x0, 8 * MM, 0.3)}, pre_s=0.05, post_s=0.2).wait(20)
    except rt.RtBusError as exc:  # it may ring hard enough to fault before the move starts
        assert not is_obstruction(str(exc))
        return
    if cap.aborted:
        assert not is_obstruction(cap.abort_reason), cap.abort_reason


def test_detector_can_be_switched_off_per_drive(make_bus):
    bus = make_bus(1)
    bus.set_ferr_trip(0, 0.5 * MM)
    bus.set_stall(0, 0)
    bus.enable(0)
    stiffen(bus, 0)
    x0 = cmd_of(bus, 0)
    bus.sim_set_param(0, "wall_pos", x0 + 4 * MM)
    cap = bus.play({0: smooth_move(x0, 8 * MM, 0.4)}, pre_s=0.05, post_s=0.2).wait(20)
    assert cap.aborted and "following error" in cap.abort_reason


def test_wall_parameters_round_trip(make_bus):
    bus = make_bus(1)
    bus.sim_set_param(0, "wall_neg", -1234.0)
    assert bus.sim_get_param(0, "wall_neg") == -1234.0
    bus.sim_set_param(0, "wall_off", 0)
    settle(bus, 0.05)
    bus.enable(0)
    stiffen(bus, 0)
    cap = bus.play({0: smooth_move(cmd_of(bus, 0), -CPR, 0.3)}, pre_s=0.0, post_s=0.1).wait(20)
    assert not cap.aborted
