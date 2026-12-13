"""A drive fault while every drive is off is not a stop (issue #12).

On a real A6 the drive often reports a sync alarm (0x8700) when the app takes
the bus: a fault kept from the last master, or a short one while the bus comes
up. Nothing can move then, so the core must not latch a stop for it. A fault
while anything is on or moving still latches, as before.
"""

from __future__ import annotations

import pytest
from rt_helpers import axis_of, cmd_of, rd16, sleep_hb, smooth_move

from djr_a6_autotune.bus import rt


def test_fault_with_every_drive_off_is_not_a_stop(bus):
    bus.sim_set_param(0, "fault", 0x8700)
    sleep_hb(bus, 0.05)
    a = axis_of(bus, 0)
    assert a.fault and not a.enabled
    assert not bus.snapshot().stop_latched
    assert a.last_error.startswith("drive fault slave 0 (statusword 0x")
    # still refused until it is reset
    with pytest.raises(rt.RtBusError, match="fault"):
        bus.enable(0)
    bus.fault_reset(0)
    a = axis_of(bus, 0)
    assert not a.fault and a.last_error == ""
    bus.enable(0)
    assert axis_of(bus, 0).enabled


def test_the_fault_code_can_be_read_while_in_fault(bus):
    bus.sim_set_param(1, "fault", 0x8700)
    sleep_hb(bus, 0.02)
    assert rd16(bus, 1, 0x603F, 0) == 0x8700
    assert rd16(bus, 1, 0x203F, 0) == 0x0C11
    bus.fault_reset(1)
    assert rd16(bus, 1, 0x603F, 0) == 0
    assert rd16(bus, 1, 0x203F, 0) == 0


def test_fault_on_an_idle_drive_while_another_is_on_latches(bus):
    bus.enable(0)
    bus.sim_set_param(1, "fault", 0x8700)
    sleep_hb(bus, 0.05)
    snap = bus.snapshot()
    assert snap.stop_latched and "drive fault slave 1" in snap.stop_reason


def test_fault_just_after_a_drive_went_off_latches(bus):
    bus.enable(0)
    bus.disable(0)
    sleep_hb(bus, 0.2)  # well inside the 2 s hold
    bus.sim_set_param(0, "fault", 0x8611)
    sleep_hb(bus, 0.05)
    snap = bus.snapshot()
    assert snap.stop_latched and "drive fault slave 0" in snap.stop_reason


def test_fault_long_after_the_last_drive_went_off_is_not_a_stop(bus):
    bus.enable(0)
    bus.disable(0)
    sleep_hb(bus, 2.3)  # past the 2 s hold
    bus.sim_set_param(0, "fault", 0x8611)
    sleep_hb(bus, 0.05)
    assert axis_of(bus, 0).fault
    assert not bus.snapshot().stop_latched


def test_startup_sync_alarm_that_clears_by_itself(make_bus):
    """Like the A6 at bus start-up: 0x8700 for a moment, then gone without a reset."""
    bus = make_bus(2, url_extra="?opfault=300")
    snap = bus.snapshot()
    assert not snap.stop_latched
    assert any(a.fault for a in snap.axes)
    sleep_hb(bus, 0.6)
    snap = bus.snapshot()
    assert not snap.stop_latched
    for a in snap.axes:
        assert not a.fault and a.last_error == ""
    bus.enable(0)
    assert axis_of(bus, 0).enabled


def test_startup_alarm_that_stays_needs_a_reset(make_bus):
    """Like a sync alarm kept from the last master: it stays until reset, never a stop."""
    bus = make_bus(2, url_extra="?opfault=-1")
    sleep_hb(bus, 0.3)
    snap = bus.snapshot()
    assert not snap.stop_latched
    assert all(a.fault for a in snap.axes)
    assert rd16(bus, 0, 0x603F, 0) == 0x8700
    with pytest.raises(rt.RtBusError, match="fault"):
        bus.enable(0)
    bus.fault_reset(0)
    bus.fault_reset(1)
    bus.enable(0)
    assert axis_of(bus, 0).enabled and not bus.snapshot().stop_latched


def test_fault_while_moving_still_latches_and_aborts(make_bus):
    bus = make_bus(1, fast=False)  # real time: the fault lands mid-move
    bus.enable(0)
    h = bus.play({0: smooth_move(cmd_of(bus, 0), 200000, 1.0)}, pre_s=0.02, post_s=0.1)
    sleep_hb(bus, 0.3)
    bus.sim_set_param(0, "fault", 0x8611)
    cap = h.wait(20)
    assert cap.aborted and "drive fault slave 0" in cap.abort_reason
    assert bus.snapshot().stop_latched
