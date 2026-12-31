"""The Stop button halts every axis and then switches the drives off.

Asked for on the mill (2026-12-10): Stop must leave no motor powered, at
once and safely. A drive is only switched off once its axis stands still, so
nothing coasts; a vertical axis keeps holding so it cannot fall.
"""

from __future__ import annotations

import threading
import time

from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.service import STOP_SETTLE_S


def _setup(*axes: AxisSetup) -> MachineSetup:
    return MachineSetup(name="stop rig", interface="sim://a6x4", cycle_us=1000, axes=list(axes), source="manual")


def test_stop_disarms_every_armed_axis(harness):
    h = harness().connect()
    for n in ("X", "Y"):
        h.svc.arm(n)
        assert h.axis(n)["enabled"]
    h.svc.stop()
    for n in ("X", "Y"):
        st = h.axis(n)
        assert not st["armed"] and not st["enabled"], st
    assert h.svc.status()["bus"]["stop_latched"]


def test_stop_mid_move_waits_for_the_ramp_then_switches_off(harness):
    h = harness().connect()
    h.svc.arm("X")
    t = threading.Thread(target=lambda: h.svc.jog("X", 8.0, 5.0), daemon=True)
    t.start()
    for _ in range(400):
        if h.axis("X")["busy"]:
            break
        time.sleep(0.005)
    t0 = time.monotonic()
    h.svc.stop()
    assert time.monotonic() - t0 < STOP_SETTLE_S + 0.5
    st = h.axis("X")
    assert not st["armed"] and not st["enabled"] and not st["busy"], st


def test_a_vertical_axis_keeps_holding(harness):
    h = harness(_setup(AxisSetup("X", 0), AxisSetup("Z", 1, vertical=True))).connect()
    h.svc.arm("X")
    h.svc.arm("Z")
    h.svc.stop()
    assert not h.axis("X")["enabled"]
    z = h.axis("Z")
    assert z["armed"] and z["enabled"], z


def test_stop_ends_a_run_with_the_drives_already_off(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.svc.start_tune(TuneRequest(axes=["X"]))
    for _ in range(400):
        if h.svc.status()["tune"]["running"]:
            break
        time.sleep(0.005)
    time.sleep(0.2)
    h.svc.stop()
    for _ in range(1000):
        if not h.svc.status()["tune"]["running"]:
            break
        time.sleep(0.01)
    assert not h.svc.status()["tune"]["running"]
    assert not h.axis("X")["enabled"] and not h.axis("X")["armed"]


def test_the_stop_line_names_its_source_and_the_reason_stays_user_stop(harness):
    """Issue #25: a stop nobody remembers pressing must be traceable."""
    h = harness().connect()
    h.svc.arm("X")
    h.svc.stop("esc")
    lines = [e["message"] for e in h.of("log") if e["message"].startswith("stop  ")]
    assert lines == ["stop  Esc key  motion halted  drives off and disarmed"], lines
    assert h.svc.status()["bus"]["stop_reason"] == "user stop"
    h.svc.quit()  # quit stops first, and says so
    lines = [e["message"] for e in h.of("log") if e["message"].startswith("stop  ")]
    assert lines[-1] == "stop  Quit  motion halted  drives off and disarmed", lines
    h.svc.stop("button")  # not connected any more: still on record
    lines = [e["message"] for e in h.of("log") if e["message"].startswith("stop  ")]
    assert lines[-1] == "stop  STOP key  not connected  nothing to stop", lines


def test_stop_switches_a_vertical_axis_with_a_brake_off(harness):
    """Issue #26: a vertical axis ticked as having a brake goes off on STOP
    (the brake holds it); one without the tick stays powered and holding."""
    from djr_a6_autotune.contracts import AxisSetup, MachineSetup
    setup = MachineSetup(name="rig", interface="sim://a6x4", cycle_us=1000,
                         axes=[AxisSetup("X", 0, vertical=True), AxisSetup("Z", 2, vertical=True, brake=True)],
                         source="manual")
    h = harness(setup).connect()
    for a in ("X", "Z"):
        h.svc.arm(a)
    assert h.axis("Z")["brake"] and not h.axis("X")["brake"]
    h.svc.stop("button")
    assert h.axis("X")["enabled"], "vertical without a brake stays powered"
    assert not h.axis("Z")["enabled"] and not h.axis("Z")["armed"]
    msgs = [e["message"] for e in h.of("log") if e["message"].startswith("stop")]
    assert any("X still powered" in m for m in msgs) and not any("Z still powered" in m for m in msgs)
