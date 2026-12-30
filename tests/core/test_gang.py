"""Ganged axes in the real-time core: two drives on one machine axis.

Runs on ``sim://gantry`` (drives 0 and 1 are the two ends of one beam, joined
by a twist spring) and, where the beam would get in the way, on two
independent drives of ``sim://a6x4``.
"""

from __future__ import annotations

import threading
import time

import numpy as np
import pytest
from rt_helpers import (
    CPR,
    a6_config,
    axis_of,
    cmd_of,
    sleep_hb,
    smooth_move,
    stiffen,
    there_and_back,
    wr16,
)

from djr_a6_autotune.bus import rt

LIMIT = 2000.0  # racking limit used in most tests, counts (0.15 mm on a 10 mm screw)


@pytest.fixture
def make_gantry():
    made = []

    def _make(fast: bool = True, **kw):
        kw.setdefault("rt_priority", 0)
        kw.setdefault("lock_memory", False)
        bus = rt.RtBus(sim_fast=fast, **kw)
        made.append(bus)
        bus.open("sim://gantry", [a6_config(i) for i in range(4)])
        for s in (0, 1):
            stiffen(bus, s)
        return bus

    yield _make
    for bus in made:
        bus.close()


@pytest.fixture
def gantry(make_gantry):
    return make_gantry()


def racking(cap, a=0, b=1, sign=1):
    return (cap.pos[a] - cap.pos[a][0]) - sign * (cap.pos[b] - cap.pos[b][0])


def stop_code(bus):
    return bus.snapshot_extra()["stop_code"]


def enabled(bus):
    return [a.enabled for a in bus.snapshot().axes]


# ---- the simulator ---------------------------------------------------------


def test_gantry_is_listed_and_has_four_drives(gantry):
    names = [i.name for i in gantry.list_interfaces()]
    assert "sim://gantry" in names and "sim://a6x4" in names
    assert len(gantry.scan("sim://gantry")) == 4
    assert gantry.sim_get_param(0, "twist_hz") == pytest.approx(90.0, rel=1e-6)
    assert gantry.sim_get_param(0, "carriage_pos") == 0.5
    with pytest.raises(rt.RtBusError):
        gantry.sim_set_param(0, "twist_hz", 50.0)  # read only


def test_twist_parameters_need_the_gantry(make_bus):
    bus = make_bus(2)
    with pytest.raises(rt.RtBusError):
        bus.sim_get_param(0, "twist_stiffness")


def test_carriage_position_shifts_load_between_the_ends(gantry):
    """The end the carriage sits at carries more of the load."""
    gantry.enable(0)
    gantry.enable(1)
    ratio = {}
    for pos in (0.0, 1.0):
        gantry.sim_set_param(0, "carriage_pos", pos)
        cap = gantry.play({s: there_and_back(cmd_of(gantry, s), 40000, 0.15) for s in (0, 1)}).wait(10)
        assert not cap.aborted
        rms = [float(np.sqrt(np.mean(np.square(cap.torque[s].astype(float))))) for s in (0, 1)]
        ratio[pos] = rms[0] / rms[1]
    assert ratio[0.0] > 1.05  # carriage at drive 0's end
    assert ratio[1.0] < 0.95  # carriage at drive 1's end


def test_without_a_gang_one_side_can_move_alone(gantry):
    """The hazard this work removes: nothing stops a lone move of one end."""
    gantry.enable(0)
    gantry.enable(1)
    cap = gantry.play({0: there_and_back(cmd_of(gantry, 0), 1500, 0.3)}).wait(10)
    assert not cap.aborted
    assert np.abs(racking(cap)).max() > 800  # the beam is twisted by most of the move
    assert np.ptp(cap.cmd[1]) == 0


def test_twist_resonance_rings_at_the_model_frequency(gantry):
    """Twist the beam with one side, switch both drives off, watch it ring."""
    f_model = gantry.sim_get_param(0, "twist_hz")
    gantry.enable(0)
    gantry.enable(1)
    cap = gantry.play({0: smooth_move(cmd_of(gantry, 0), 1500, 0.3)}).wait(10)
    assert not cap.aborted
    gantry.disable(0)
    gantry.disable(1)
    cap = gantry.capture(0.5)
    r = (cap.pos[0] - cap.pos[1]).astype(float)
    assert np.ptp(r) > 300  # it does ring
    r -= r.mean()
    spec = np.abs(np.fft.rfft(r * np.hanning(r.size), 8 * r.size))
    freqs = np.fft.rfftfreq(8 * r.size, 0.001)
    band = freqs > 30
    assert freqs[band][np.argmax(spec[band])] == pytest.approx(f_model, rel=0.06)


# ---- registering a gang ------------------------------------------------------


def test_set_gang_checks_its_arguments(gantry):
    with pytest.raises(rt.RtBusError):
        gantry.set_gang(0, 0, 1, LIMIT)
    with pytest.raises(rt.RtBusError):
        gantry.set_gang(0, 1, 2, LIMIT)
    with pytest.raises(rt.RtBusError):
        gantry.set_gang(0, 1, 1, 0.0)
    with pytest.raises(rt.RtBusError):
        gantry.set_gang(0, 9, 1, LIMIT)
    gantry.enable(1)
    with pytest.raises(rt.RtBusError, match="enabled"):
        gantry.set_gang(0, 1, 1, LIMIT)
    gantry.disable(1)
    gantry.set_gang(0, 1, 1, LIMIT)
    with pytest.raises(rt.RtBusError, match="already"):
        gantry.set_gang(2, 1, 1, LIMIT)
    with pytest.raises(rt.RtBusError, match="already"):
        gantry.set_gang(0, 3, 1, LIMIT)
    (g,) = gantry.gangs()
    assert {k: g[k] for k in ("leader", "follower", "sign", "racking_peak_counts", "limit_counts")} == {
        "leader": 0, "follower": 1, "sign": 1, "racking_peak_counts": 0.0, "limit_counts": LIMIT}
    assert g["offsets_latched"]  # the racking reference is taken here, with both drives off
    assert abs(g["racking_counts"]) < 5
    with pytest.raises(rt.RtBusError):
        gantry.gang_status(1)  # only the leader names the gang
    with pytest.raises(rt.RtBusError):
        gantry.clear_gang(1)
    gantry.enable(0)
    with pytest.raises(rt.RtBusError, match="disable"):
        gantry.clear_gang(0)
    gantry.disable(0)
    gantry.clear_gang(0)
    assert gantry.gangs() == []
    gantry.enable(1)  # a free drive again
    assert enabled(gantry)[:2] == [False, True]


def test_enable_and_disable_act_on_both(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    with pytest.raises(rt.MotionRefused, match="leader"):
        gantry.enable(1)
    assert enabled(gantry)[:2] == [False, False]
    gantry.enable(0)
    assert enabled(gantry)[:2] == [True, True]
    time.sleep(0.01)
    assert gantry.gang_status(0)["offsets_latched"]
    gantry.disable(1)  # either one switches both off
    assert enabled(gantry)[:2] == [False, False]
    assert gantry.gang_status(0)["offsets_latched"]  # the reference outlives the enable
    gantry.enable(0)
    gantry.disable(0)
    assert enabled(gantry)[:2] == [False, False]


def test_quick_stop_on_either_takes_both_down(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.enable(0)
    gantry.quick_stop(1)
    sleep_hb(gantry, 0.4)  # the core's ramp, 200 ms at rest, then both off
    assert enabled(gantry)[:2] == [False, False]
    assert gantry.snapshot().stop_latched


def test_enable_fails_for_both_when_the_follower_is_in_fault(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.sim_set_param(1, "fault", 0xFF00)
    time.sleep(0.01)
    assert not gantry.snapshot().stop_latched  # every drive is off: a fault is not a stop
    with pytest.raises(rt.RtBusError, match="fault"):
        gantry.enable(0)
    assert enabled(gantry)[:2] == [False, False]
    gantry.fault_reset(1)  # stays per drive
    gantry.enable(0)
    assert enabled(gantry)[:2] == [True, True]


def _watch_alone(bus, stop):
    """Longest stretch (s) in which drive 0 was enabled and drive 1 was not."""
    longest, since = 0.0, None
    while not stop.is_set():
        ax = bus.snapshot().axes
        now = time.monotonic()
        if ax[0].enabled and not ax[1].enabled:
            since = now if since is None else since
            longest = max(longest, now - since)
        else:
            since = None
        time.sleep(0.0005)
    return longest


def test_follower_that_does_not_come_up_takes_the_leader_down(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.sim_set_param(1, "servo_on_ms", 60000.0)  # never reaches operation enabled
    stop, out = threading.Event(), []
    t = threading.Thread(target=lambda: out.append(_watch_alone(bus, stop)))
    t.start()
    try:
        with pytest.raises(rt.RtBusError, match="slave 1"):
            bus.enable(0, timeout=0.3)
        sleep_hb(bus, 0.05)
    finally:
        stop.set()
        t.join()
    assert enabled(bus)[:2] == [False, False]
    assert out[0] < 0.08  # the 50 ms watchdog, plus snapshot timing
    assert stop_code(bus) == rt.STOP_DRIVE_DISABLED and "without slave 1" in bus.snapshot().stop_reason


def test_neither_side_is_sent_enable_operation_alone(make_gantry):
    """The follower is slow to switch on: the leader waits for it."""
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.sim_set_param(1, "switch_on_ms", 40.0)
    stop, out = threading.Event(), []
    t = threading.Thread(target=lambda: out.append(_watch_alone(bus, stop)))
    t.start()
    try:
        bus.enable(0)
    finally:
        stop.set()
        t.join()
    assert enabled(bus)[:2] == [True, True]
    assert out[0] < 0.005
    assert not bus.snapshot().stop_latched


# ---- motion ---------------------------------------------------------------------


def test_leader_play_moves_both_and_captures_both(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.enable(0)
    x0, x1 = cmd_of(gantry, 0), cmd_of(gantry, 1)
    cap = gantry.play({0: there_and_back(x0, 50000, 0.3)}, capture_slaves=[0]).wait(10)
    assert not cap.aborted
    assert sorted(cap.pos) == [0, 1]  # the follower is added to the capture
    assert np.ptp(cap.pos[0]) > 49000 and np.ptp(cap.pos[1]) > 49000
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1e-6)
    assert np.abs(racking(cap)).max() < 150  # same gains, same command: noise only
    st = gantry.gang_status(0)
    assert st["offsets_latched"] and st["racking_peak_counts"] < 150
    assert cmd_of(gantry, 0) == pytest.approx(x0, abs=1) and cmd_of(gantry, 1) == pytest.approx(x1, abs=1)


def test_follower_cannot_be_played(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.enable(0)
    x1 = cmd_of(gantry, 1)
    with pytest.raises(rt.MotionRefused, match="leader"):
        gantry.play({1: there_and_back(x1, 500, 0.1)})
    with pytest.raises(rt.MotionRefused, match="leader"):
        gantry.play({0: there_and_back(cmd_of(gantry, 0), 500, 0.1), 1: there_and_back(x1, 500, 0.1)})
    assert cmd_of(gantry, 1) == x1 and not axis_of(gantry, 1).busy


def test_mirrored_follower_moves_the_other_way(make_bus):
    bus = make_bus(4)  # two independent drives: a mirrored pair on one beam would fight it
    for s in (0, 1):
        stiffen(bus, s)
    bus.set_gang(0, 1, -1, 5000.0)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    cap = bus.play({0: smooth_move(x0, 30000, 0.4, dwell=0.2)}).wait(10)
    assert not cap.aborted
    np.testing.assert_allclose(cap.cmd[1] - x1, -(cap.cmd[0] - x0), atol=1e-6)
    assert cap.pos[1][-1] - cap.pos[1][0] == pytest.approx(-30000, abs=60)
    assert np.abs(racking(cap, sign=-1)).max() < 1500
    assert abs(bus.gang_status(0)["racking_counts"]) < 100


@pytest.mark.parametrize("sign", [1, -1])
def test_soft_limit_of_the_follower_refuses_the_move(make_bus, sign):
    bus = make_bus(4)  # independent drives: a mirrored pair would fight the gantry beam
    for s in (0, 1):
        stiffen(bus, s)
    bus.set_gang(0, 1, sign, 5000.0)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    bus.set_soft_limits(1, x1 - 100, x1 + 3000)  # lopsided: 3000 up, 100 down
    up, down = (2000, -2000) if sign > 0 else (-2000, 2000)  # leader moves that take the follower up / down
    with pytest.raises(rt.MotionRefused, match="soft limits"):
        bus.play({0: there_and_back(x0, down, 0.2)})
    with pytest.raises(rt.MotionRefused, match="soft limits"):
        bus.play({0: there_and_back(x0, 2 * up, 0.2)})
    assert cmd_of(bus, 0) == x0 and cmd_of(bus, 1) == x1
    cap = bus.play({0: there_and_back(x0, up, 0.2)}).wait(10)  # inside: fine
    assert not cap.aborted and np.max(cap.cmd[1] - x1) == pytest.approx(2000, abs=1)  # the follower went up


class _PlayEntered:
    """Stands in for the bus's library and says when rd_play was entered.

    The test used to sleep 0.1 s and assume the play thread had passed
    rd_play's gang check by then. On a loaded PC it had not: with the sign
    flipped, a check that ran after the change found a valid gang and the play
    went ahead (issue #24)."""

    def __init__(self, lib):
        self._lib = lib
        self.entered = threading.Event()

    def __getattr__(self, name):
        return getattr(self._lib, name)

    def rd_play(self, *args):
        self.entered.set()
        return self._lib.rd_play(*args)


def test_rt_thread_refuses_a_play_when_the_gang_changed_before_its_start(make_bus):
    """The core's own check at the start, not the API's: the gang is changed
    between rd_play's check and the start."""
    bus = make_bus(4)
    bus.set_gang(0, 1, 1, 5000.0)
    x0 = cmd_of(bus, 0)
    for change, why in (
        (lambda: bus.set_gang(1, 0, 1, 5000.0), "second drive of a ganged axis"),  # roles swapped
        (lambda: bus.set_gang(0, 1, -1, 5000.0), "ganged axis changed"),  # sign flipped
    ):
        bus.sim_set_param(-1, "play_start_gap_ms", 300.0)
        spy = bus._lib = _PlayEntered(bus._lib)
        res = []

        def run():
            try:
                bus.play({0: there_and_back(x0, 500, 0.1)})
                res.append(None)
            except rt.RtBusError as exc:
                res.append(exc)

        t = threading.Thread(target=run)
        t.start()
        try:
            assert spy.entered.wait(10), "the play never reached rd_play"
            time.sleep(0.05)  # its gang check takes microseconds; the gap is 300 ms
            bus.clear_gang(bus.gangs()[0]["leader"])
            change()
        finally:
            t.join()
            bus._lib = spy._lib
            bus.sim_set_param(-1, "play_start_gap_ms", 0.0)
        assert isinstance(res[0], rt.MotionRefused) and why in str(res[0])
        bus.clear_gang(bus.gangs()[0]["leader"])
        bus.set_gang(0, 1, 1, 5000.0)
    # Nothing moved (the move was 500 counts). A drive that is off follows its
    # feedback, which dithers by a count in the simulator, so an exact compare
    # was a coin toss (issue #24).
    assert abs(cmd_of(bus, 0) - x0) <= 2


def test_step_limit_of_the_follower_refuses_the_move(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.enable(0)
    gantry.set_max_step(1, 10.0)
    with pytest.raises(rt.MotionRefused, match="max_step"):
        gantry.play({0: there_and_back(cmd_of(gantry, 0), 20000, 0.2)})


def test_limit_input_on_the_follower_stops_both(gantry):
    from djr_a6_autotune.contracts import LimitInput

    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.set_limit_inputs(1, [LimitInput(bit=0, side="pos")])
    gantry.enable(0)
    x0, x1 = cmd_of(gantry, 0), cmd_of(gantry, 1)
    gantry.sim_set_limit_switch(1, 0, 0, x1 + 8000, x1 + 1e9, 1)
    cap = gantry.play({0: smooth_move(x0, 40000, 0.5)}).wait(10)
    assert cap.aborted and "limit" in cap.abort_reason
    assert cap.cmd[0][-1] < x0 + 30000
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1.0)  # in step through the stop


# ---- racking ----------------------------------------------------------------------


def test_racking_trip_when_one_side_lags(make_bus):
    bus = make_bus(4)  # independent drives, so a soft side really falls behind
    stiffen(bus, 0)  # drive 1 keeps its soft factory gains: it lags at speed
    bus.set_gang(0, 1, 1, LIMIT)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    cap = bus.play({0: smooth_move(x0, 2 * CPR, 0.6)}).wait(10)
    assert cap.aborted and cap.abort_reason.startswith("racking slave 0/1")
    assert stop_code(bus) == rt.STOP_RACKING
    assert "racking" in axis_of(bus, 0).last_error and "racking" in axis_of(bus, 1).last_error
    r = np.abs(racking(cap))
    k = int(np.argmax(r > LIMIT))
    assert r.max() < 4 * LIMIT  # bounded: both ramped down from the trip
    assert cap.cmd[0][-1] < x0 + 2 * CPR - 1000  # the move did not finish
    # one ramp for both (after the ramp both are switched off and their commands follow the axes)
    np.testing.assert_allclose(cap.cmd[1][: k + 50] - x1, cap.cmd[0][: k + 50] - x0, atol=1.0)
    assert k > 0
    with pytest.raises(rt.StopLatched):
        bus.play({0: smooth_move(cmd_of(bus, 0), 100, 0.1)})
    sleep_hb(bus, 0.4)
    assert enabled(bus)[:2] == [False, False]  # a racking stop ends with both off
    bus.clear_stop()
    assert not bus.snapshot().stop_latched
    if abs(bus.gang_status(0)["racking_counts"]) > LIMIT:
        with pytest.raises(rt.MotionRefused, match="racked"):
            bus.enable(0)
        bus.rebase_gang(0)
    bus.enable(0)
    assert enabled(bus)[:2] == [True, True]


def test_racking_is_watched_while_holding(gantry):
    gantry.set_gang(0, 1, 1, 300.0)
    gantry.enable(0)
    gantry.capture(0.05)
    assert not gantry.snapshot().stop_latched
    # something pushes one end: here its drive is given a different position gain and a torque offset
    gantry.sim_set_param(1, "wall_neg", axis_of(gantry, 1).pos_counts + 600.0)  # a stop shoves end 1 forward
    gantry.capture(0.3)
    assert gantry.snapshot().stop_latched and stop_code(gantry) in (rt.STOP_RACKING, rt.STOP_OBSTRUCTION)


def test_racking_limit_can_be_tightened_while_holding_not_while_moving(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    with pytest.raises(rt.RtBusError):
        bus.set_racking_limit(1, 500.0)  # the leader names the gang
    with pytest.raises(rt.RtBusError):
        bus.set_racking_limit(0, -1.0)
    bus.enable(0)
    bus.set_racking_limit(0, 800.0)
    assert bus.gang_status(0)["limit_counts"] == 800.0
    h = bus.play({0: there_and_back(cmd_of(bus, 0), 30000, 0.4)})
    time.sleep(0.1)
    with pytest.raises(rt.RtBusError, match="moving"):
        bus.set_racking_limit(0, 100.0)
    assert not h.wait(10).aborted


def test_wall_on_one_side_stops_and_switches_both_off(gantry):
    gantry.set_gang(0, 1, 1, 50000.0)  # wide, so the stall detector is the one that fires
    gantry.enable(0)
    x0 = cmd_of(gantry, 0)
    gantry.sim_set_param(1, "wall_pos", axis_of(gantry, 1).pos_counts + 6000.0)
    cap = gantry.play({0: smooth_move(x0, 60000, 0.6)}).wait(10)
    assert cap.aborted and cap.abort_reason.startswith("obstruction")
    assert stop_code(gantry) == rt.STOP_OBSTRUCTION
    time.sleep(0.05)
    assert enabled(gantry)[:2] == [False, False]  # neither side keeps pushing the frame
    assert np.abs(racking(cap)).max() < 20000


def test_wall_on_one_side_with_a_tight_limit_trips(gantry):
    for s in (0, 1):
        gantry.set_stall(s, 0.0)  # stall detector off: racking is the check that fires
    gantry.set_gang(0, 1, 1, 400.0)
    gantry.enable(0)
    gantry.sim_set_param(1, "wall_pos", axis_of(gantry, 1).pos_counts + 6000.0)
    cap = gantry.play({0: smooth_move(cmd_of(gantry, 0), 60000, 0.6)}).wait(10)
    assert cap.aborted and cap.abort_reason.startswith("racking slave 0/1")
    assert stop_code(gantry) == rt.STOP_RACKING
    assert cap.cmd[0][-1] - cap.cmd[0][0] < 30000
    sleep_hb(gantry, 0.3)
    assert enabled(gantry)[:2] == [False, False]  # racked against a wall: both off, not holding


# ---- one side drops out -------------------------------------------------------------

def test_fault_on_one_side_switches_the_other_off_at_once(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.enable(0)
    h = bus.play({0: smooth_move(cmd_of(bus, 0), 3 * CPR, 1.0)}, pre_s=0.0, post_s=0.2)
    sleep_hb(bus, 0.4)
    bus.sim_set_param(1, "fault", 0xFF00)
    cap = h.wait(10)
    assert cap.aborted and "drive fault slave 1" in cap.abort_reason
    time.sleep(0.05)
    assert enabled(bus)[:2] == [False, False]
    assert axis_of(bus, 1).fault and not axis_of(bus, 0).fault
    # torque of the healthy side goes to zero within two cycles of the faulted side
    last = [int(np.flatnonzero(cap.torque[s])[-1]) for s in (0, 1)]
    assert last[1] < len(cap.t) - 50  # the capture runs on well past the switch-off
    assert abs(last[0] - last[1]) <= 2


def test_dropped_frames_stop_both_together(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    h = bus.play({0: smooth_move(x0, 3 * CPR, 1.0)}, pre_s=0.0, post_s=0.2)
    sleep_hb(bus, 0.4)
    bus.sim_drop_frames(10)
    cap = h.wait(10)
    assert cap.aborted and "working counter" in cap.abort_reason
    assert cap.cmd[0][-1] < x0 + 3 * CPR - 1000
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1.0)
    assert np.abs(racking(cap)).max() < LIMIT


def test_stop_all_ramps_both_down_in_step(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.set_stop_decel(0, 4.0e6)
    bus.set_stop_decel(1, 9.0e6)  # ignored: the pair stops on the leader's ramp
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    h = bus.play({0: smooth_move(x0, 3 * CPR, 1.0)}, pre_s=0.0, post_s=0.3)
    sleep_hb(bus, 0.5)
    bus.stop_all("test")
    cap = h.wait(10)
    assert cap.aborted and cap.abort_reason == "test"
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1.0)
    assert np.abs(racking(cap)).max() < 300
    assert enabled(bus)[:2] == [True, True] and not axis_of(bus, 1).busy
    assert bus.gang_status(0)["racking_peak_counts"] < 300


def test_play_abort_keeps_the_pair_in_step(make_gantry):
    bus = make_gantry(fast=False)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    h = bus.play({0: smooth_move(x0, 3 * CPR, 1.0)}, pre_s=0.0, post_s=0.2)
    sleep_hb(bus, 0.5)
    h.abort("enough")
    cap = h.wait(10)
    assert cap.aborted and not bus.snapshot().stop_latched
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1.0)


def test_heartbeat_loss_disables_both(make_gantry):
    bus = make_gantry(fast=False, heartbeat_timeout_ms=150)
    bus.set_gang(0, 1, 1, LIMIT)
    bus.enable(0)
    sleep_hb(bus, 0.1)
    assert enabled(bus)[:2] == [True, True]
    time.sleep(0.7)  # no heartbeat: stop, hold 200 ms, then every drive off
    assert bus.snapshot().stop_latched and "heartbeat" in bus.snapshot().stop_reason
    assert enabled(bus)[:2] == [False, False]


def test_ungrouped_drives_are_untouched_by_a_gang(gantry):
    gantry.set_gang(0, 1, 1, LIMIT)
    gantry.enable(0)
    gantry.enable(3)
    x0, x3 = cmd_of(gantry, 0), cmd_of(gantry, 3)
    cap = gantry.play({0: there_and_back(x0, 20000, 0.2), 3: there_and_back(x3, 10000, 0.2)}).wait(10)
    assert not cap.aborted and np.ptp(cap.pos[3]) > 9000
    gantry.disable(3)
    assert enabled(gantry) == [True, True, False, False]


# ---- stop ramp, quick stop, reference ------------------------------------------


def _move_while_off(bus, slave, counts):
    """Move a disabled drive by ``counts`` (the simulator's "position")."""
    bus.sim_set_param(slave, "position", axis_of(bus, slave).pos_counts + counts)
    sleep_hb(bus, 0.02)


def _independent_pair(make_bus, sign, fast=True):
    bus = make_bus(4, fast=fast)
    for s in (0, 1):
        stiffen(bus, s)
    bus.set_gang(0, 1, sign, LIMIT)
    return bus


@pytest.mark.parametrize("sign", [1, -1])
def test_stop_ramp_stops_both_where_the_first_would_cross_its_soft_limit(make_bus, sign):
    """The follower's soft limit sits just past the end of the move. A stop
    late in the move with a gentle ramp would carry it past: the pair stops
    there together instead of the follower alone."""
    bus = _independent_pair(make_bus, sign, fast=False)
    bus.set_stop_decel(0, 1.0e5)  # counts/s^2: a long ramp
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    edge = x1 + sign * 40050.0
    if sign > 0:
        bus.set_soft_limits(1, None, edge)
    else:
        bus.set_soft_limits(1, edge, None)
    h = bus.play({0: smooth_move(x0, 40000, 1.0)}, pre_s=0.0, post_s=0.3)
    sleep_hb(bus, 0.6)
    bus.stop_all("late stop")
    cap = h.wait(10)
    assert cap.aborted
    np.testing.assert_allclose(cap.cmd[1] - x1, sign * (cap.cmd[0] - x0), atol=1.0)  # never apart
    assert sign * (cap.cmd[1].max() if sign > 0 else cap.cmd[1].min()) <= sign * edge + 1e-6
    assert abs(cap.cmd[1][-1] - edge) < 1.0  # it did reach the limit (the ramp was long enough to)
    assert bus.gang_status(0)["racking_peak_counts"] < 300


def test_quick_stop_of_a_gang_is_one_ramp_then_both_off(make_bus):
    bus = _independent_pair(make_bus, 1, fast=False)
    bus.enable(0)
    x0, x1 = cmd_of(bus, 0), cmd_of(bus, 1)
    h = bus.play({0: smooth_move(x0, 3 * CPR, 1.0)}, pre_s=0.0, post_s=0.15)  # ends inside the 200 ms hold
    sleep_hb(bus, 0.5)
    bus.quick_stop(1)
    assert enabled(bus)[:2] == [True, True]  # still powered: ramping on the core's ramp
    cap = h.wait(10)
    assert cap.aborted and "quick stop" in cap.abort_reason
    np.testing.assert_allclose(cap.cmd[1] - x1, cap.cmd[0] - x0, atol=1.0)
    assert cap.cmd[0][-1] < x0 + 3 * CPR - 1000
    sleep_hb(bus, 0.4)
    assert enabled(bus)[:2] == [False, False]
    assert stop_code(bus) == rt.STOP_USER


def test_racking_is_watched_during_a_quick_stop(gantry):
    gantry.set_gang(0, 1, 1, 300.0)
    gantry.enable(0)
    gantry.quick_stop(0)  # at rest: both hold for 200 ms, then go off
    gantry.sim_set_param(1, "wall_neg", axis_of(gantry, 1).pos_counts + 600.0)  # shove end 1 meanwhile
    sleep_hb(gantry, 0.4)
    assert enabled(gantry)[:2] == [False, False]
    assert stop_code(gantry) == rt.STOP_USER  # the first reason stays
    assert "racking" in axis_of(gantry, 0).last_error and "racking" in axis_of(gantry, 1).last_error
    assert gantry.gang_status(0)["racking_peak_counts"] > 300


def test_racking_after_another_stop_still_switches_both_off(make_bus):
    """A stop is latched first; then one side is shoved past the limit while
    both still hold."""
    bus = _independent_pair(make_bus, 1)
    bus.set_racking_limit(0, 300.0)
    bus.enable(0)
    bus.stop_all("first")
    bus.sim_set_param(1, "wall_neg", axis_of(bus, 1).pos_counts + 450.0)  # 1.5x the limit: wait for rest
    sleep_hb(bus, 0.5)
    assert bus.snapshot().stop_reason == "first"
    assert "racking" in axis_of(bus, 1).last_error
    assert enabled(bus)[:2] == [False, False]


def test_reenable_keeps_the_reference(make_bus):
    bus = _independent_pair(make_bus, 1)
    bus.enable(0)
    bus.disable(0)
    _move_while_off(bus, 1, -1000)  # end 1 moves while off
    r = bus.gang_status(0)["racking_counts"]
    assert r == pytest.approx(1000, abs=20)  # seen while off
    bus.enable(0)
    sleep_hb(bus, 0.05)
    assert bus.gang_status(0)["racking_counts"] == pytest.approx(r, abs=150)  # not zeroed by the enable


def test_enable_is_refused_while_racked_until_rebased(make_bus):
    bus = _independent_pair(make_bus, 1)
    _move_while_off(bus, 1, -3000)  # racked while off
    assert abs(bus.gang_status(0)["racking_counts"]) > LIMIT
    with pytest.raises(rt.MotionRefused, match="racked"):
        bus.enable(0)
    assert enabled(bus)[:2] == [False, False]
    with pytest.raises(rt.RtBusError):
        bus.rebase_gang(1)  # the leader names the gang
    bus.rebase_gang(0)
    st = bus.gang_status(0)
    assert st["offsets_latched"] and abs(st["racking_counts"]) < 5
    bus.enable(0)
    assert enabled(bus)[:2] == [True, True]
    with pytest.raises(rt.RtBusError, match="disable"):
        bus.rebase_gang(0)  # not while powered


def test_racking_limit_is_capped_and_not_loosened_while_a_racking_stop_is_latched(make_bus):
    bus = _independent_pair(make_bus, 1)
    with pytest.raises(rt.RtBusError):
        bus.set_racking_limit(0, 2e7)
    with pytest.raises(rt.RtBusError):
        bus.set_gang(2, 3, 1, 1e8)
    bus.set_racking_limit(0, rt.RD_MAX_RACKING_COUNTS)
    bus.set_racking_limit(0, 300.0)
    bus.enable(0)
    bus.sim_set_param(1, "wall_neg", axis_of(bus, 1).pos_counts + 450.0)
    sleep_hb(bus, 0.1)
    assert stop_code(bus) == rt.STOP_RACKING
    with pytest.raises(rt.MotionRefused, match="loosened"):
        bus.set_racking_limit(0, 5000.0)
    bus.set_racking_limit(0, 200.0)  # tighter is fine
    sleep_hb(bus, 0.4)
    bus.clear_stop()
    bus.set_racking_limit(0, 5000.0)


def test_obstruction_drops_the_partner_in_the_same_cycle(gantry):
    gantry.set_gang(0, 1, 1, 50000.0)
    gantry.enable(0)
    gantry.sim_set_param(1, "wall_pos", axis_of(gantry, 1).pos_counts + 6000.0)
    cap = gantry.play({0: smooth_move(cmd_of(gantry, 0), 60000, 0.6)}).wait(10)
    assert cap.aborted and cap.abort_reason.startswith("obstruction")
    tq = int(cap.abort_reason.split("torque ")[1].split(")")[0].split(",")[0])
    k = int(np.flatnonzero(cap.torque[1] == tq)[-1])  # the cycle the stall was seen
    # both controlwords dropped in that cycle: no torque on either from the next sample on
    assert not cap.torque[0][k + 1:].any() and not cap.torque[1][k + 1:].any()
