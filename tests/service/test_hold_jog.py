"""Hold-to-move jog and "set window here" (issue #13, 2026-12-24).

A held jog runs toward the end of the jog range (wider than the tuning window)
only while the page renews its lease;
a frozen or closed page cannot keep an axis moving. Setting the window here
lets an axis walk away from an end stop without switching its drive off.
"""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune.contracts import JOG_RANGE, TuneRequest
from djr_a6_autotune.service import JOG_HOLD_LEASE_S, BadRequest, ServiceError


def _pos(h, name="X"):
    return h.axis(name)["pos"]  # relative to the origin while armed


def _wait(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


def test_a_held_jog_stops_by_itself_when_the_lease_is_not_renewed(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", +1, 2.0, hold=True)
    assert _wait(lambda: h.axis("X")["busy"], 2.0)
    t0 = time.monotonic()
    assert _wait(lambda: not h.axis("X")["busy"], JOG_HOLD_LEASE_S + 2.0)
    assert time.monotonic() - t0 < JOG_HOLD_LEASE_S + 1.5
    assert 0.0 < _pos(h) < 5.0  # moved a little, nowhere near the 10 mm edge
    assert h.axis("X")["enabled"] and h.axis("X")["armed"]


def test_renewing_keeps_it_moving_and_release_stops_it(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", +1, 2.0, hold=True)
    end = time.monotonic() + 1.2
    while time.monotonic() < end:
        assert h.svc.jog_keep("X")
        time.sleep(0.1)
    assert h.axis("X")["busy"]
    moved = _pos(h)
    assert moved > 1.0  # 2 mm/s for well over half a second
    h.svc.release_jog("X")
    assert _wait(lambda: not h.axis("X")["busy"], 2.0)
    assert not h.svc.jog_keep("X")
    assert _pos(h) < 10.0


def test_a_held_jog_goes_past_the_tuning_window_and_stops_at_the_jog_range(harness, monkeypatch):
    # Issue #13 (2026-12-24 evening): jogging is not boxed into the tuning window.
    monkeypatch.setitem(JOG_RANGE, "mm", 15.0)  # short, so the test does not take 25 s
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", -1, 20.0, hold=True)
    end = time.monotonic() + 4.0
    while time.monotonic() < end and h.axis("X")["busy"]:
        h.svc.jog_keep("X")
        time.sleep(0.05)
    assert _wait(lambda: not h.axis("X")["busy"], 2.0)
    assert _pos(h) == pytest.approx(-15.0, abs=0.01)  # 5 mm past the 10 mm window
    with pytest.raises(ServiceError, match="end of its jog range"):
        h.svc.jog("X", -1, 2.0, hold=True)
    # The core is back on the tuning window once the jog ended.
    origin = h.svc._rt["X"].origin_counts
    cpu = h.svc.get_setup().axes[0].counts_per_unit
    assert _wait(lambda: h.bus._drive(0).soft_min == pytest.approx(origin - 10.0 * cpu), 1.0)
    assert h.bus._drive(0).soft_max == pytest.approx(origin + 10.0 * cpu)


def test_a_run_is_refused_outside_the_tuning_window(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.recenter("X")
    h.svc.jog("X", 12.0, 20.0)  # past the +10 mm window
    assert h.svc.wait_idle(5.0)
    with pytest.raises(ServiceError, match="outside its tuning window"):
        h.svc.start_tune(TuneRequest(axes=["X"], dry_run=True))
    h.svc.recenter("X")  # the window comes to the axis
    run_id = h.svc.start_tune(TuneRequest(axes=["X"], dry_run=True))
    assert run_id
    h.svc.cancel_tune()
    h.svc.wait_tune(30.0)


def test_set_window_keeps_the_zero_and_is_saved(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", 3.0, 20.0)
    assert h.svc.wait_idle(5.0)
    h.svc.set_window("X", 4.0, 25.0)
    assert _pos(h) == pytest.approx(3.0, abs=0.01)  # the zero did not move
    x = h.axis("X")
    assert x["travel"] == [-4.0, 25.0] and x["armed"]
    assert h.svc.get_setup().axes[0].travel_pos == 25.0
    origin = h.svc._rt["X"].origin_counts
    cpu = h.svc.get_setup().axes[0].counts_per_unit
    assert h.bus._drive(0).soft_max == pytest.approx(origin + 25.0 * cpu)
    with pytest.raises(BadRequest):
        h.svc.set_window("X", 0.0, 0.0)
    with pytest.raises(BadRequest):
        h.svc.set_window("X", -1.0, 5.0)


def test_set_window_here_moves_the_origin_and_keeps_the_drive_on(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", 4.0, 20.0)
    assert h.svc.wait_idle(5.0)
    assert _pos(h) == pytest.approx(4.0, abs=0.01)
    h.svc.recenter("X")
    x = h.axis("X")
    assert x["armed"] and x["enabled"]
    assert _pos(h) == pytest.approx(0.0, abs=0.01)
    h.svc.jog("X", 9.0, 20.0)  # 13 mm from the first origin: allowed now
    assert h.svc.wait_idle(5.0)
    assert _pos(h) == pytest.approx(9.0, abs=0.01)


def test_set_window_here_is_refused_while_moving_or_stopped(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", +1, 1.0, hold=True)
    assert _wait(lambda: h.axis("X")["busy"], 2.0)
    with pytest.raises(ServiceError, match="moving"):
        h.svc.recenter("X")
    h.svc.release_jog("X")
    assert _wait(lambda: not h.axis("X")["busy"], 2.0)
    h.svc.stop()
    with pytest.raises(ServiceError):
        h.svc.recenter("X")


def test_zero_is_not_set_by_arming_only_by_set_zero_here(harness):
    """Tune waits for it (Position step): arming alone does not say where the
    machine is."""
    h = harness().connect()
    h.svc.arm("X")
    assert h.axis("X")["zero_set"] is False
    h.svc.recenter("X")
    assert h.axis("X")["zero_set"] is True
    h.svc.disarm("X")
    assert h.axis("X")["zero_set"] is False
    h.svc.arm("X")
    assert h.axis("X")["zero_set"] is False
