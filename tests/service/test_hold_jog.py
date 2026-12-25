"""Hold-to-move jog and "set window here" (issue #13, 2026-12-24).

A held jog runs toward the window edge only while the page renews its lease;
a frozen or closed page cannot keep an axis moving. Setting the window here
lets an axis walk away from an end stop without switching its drive off.
"""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune.service import JOG_HOLD_LEASE_S, ServiceError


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


def test_a_held_jog_never_leaves_the_window_and_is_refused_at_its_edge(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", -1, 20.0, hold=True)
    end = time.monotonic() + 3.0
    while time.monotonic() < end and h.axis("X")["busy"]:
        h.svc.jog_keep("X")
        time.sleep(0.05)
    assert _wait(lambda: not h.axis("X")["busy"], 2.0)
    assert _pos(h) == pytest.approx(-10.0, abs=0.01)
    with pytest.raises(ServiceError, match="end of its travel window"):
        h.svc.jog("X", -1, 2.0, hold=True)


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
