"""Drive alarms in the service (issue #12): codes in the status and log, Clear
stop and Reset alarm reset the drives, arming resets them and says what it was."""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune.service import ServiceError


def wait_for(fn, timeout: float = 3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = fn()
        if value:
            return value
        time.sleep(0.02)
    raise AssertionError("timed out")


def alarms(h):
    return h.svc.status()["alarms"]


def logs(h, level=None):
    return [e["message"] for e in h.of("log") if level is None or e["level"] == level]


def test_idle_alarm_shows_with_its_code_and_is_not_a_stop(harness):
    h = harness().connect()
    h.bus.inject_fault(0, 0x8700, vendor_code=0x0C11)
    al = wait_for(lambda: [a for a in alarms(h) if a["read"]])
    st = h.svc.status()
    assert not st["bus"]["stop_latched"]
    a = al[0]
    assert a["slave"] == 0 and a["label"] == "axis X" and a["active"] and not a["stop"]
    assert a["code_hex"] == "0x8700" and a["vendor_code_hex"] == "0x0C11"
    assert a["name"] == "EtherCAT sync lost" and "reset" in a["hint"].lower()
    line = wait_for(lambda: [m for m in logs(h, "warn") if "Drive 0" in m])
    assert "EtherCAT sync lost (code 0x8700, A6 code 0x0C11)" in line[0]


def test_a_blip_that_clears_quickly_is_never_shown(harness):
    h = harness().connect()
    h.bus.inject_fault(1, 0x8700)
    time.sleep(0.15)
    h.svc.status()
    h.bus.clear_fault(1)
    time.sleep(0.8)
    assert alarms(h) == []
    assert not [m for m in logs(h) if "Drive 1" in m]


def test_reset_faults_clears_the_drive_and_logs_what_it_was(harness):
    h = harness().connect()
    h.bus.inject_fault(1, 0x8700)
    wait_for(lambda: alarms(h))
    h.svc.reset_faults()
    assert not h.axis("Y")["fault"]
    wait_for(lambda: alarms(h) == [])
    assert any("Drive 1 (axis Y): alarm reset. It was: EtherCAT sync lost (code 0x8700)." in m for m in logs(h))
    assert not any("cleared by itself" in m for m in logs(h))


def test_reset_faults_reports_a_drive_that_stays_in_alarm(harness):
    h = harness().connect()
    h.bus.inject_fault(0, 0x7380, sticky=True)
    wait_for(lambda: alarms(h))
    with pytest.raises(ServiceError, match=r"Drive 0 \(axis X\) is still in alarm after a reset: encoder or sensor error \(code 0x7380\)"):
        h.svc.reset_faults()
    assert h.axis("X")["fault"]


def test_clear_stop_also_resets_the_drive_that_faulted(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.bus.inject_fault(0, 0x8611)
    st = wait_for(lambda: (s := h.svc.status())["bus"]["stop_latched"] and s)
    assert st["bus"]["stop_reason"].startswith("drive fault slave 0")
    al = wait_for(lambda: [a for a in alarms(h) if a["stop"] and a["read"]])
    assert al[0]["name"].startswith("following error too large")
    h.svc.clear_stop()
    st = h.svc.status()
    assert not st["bus"]["stop_latched"] and not h.axis("X")["fault"]
    h.svc.arm("X")
    assert h.axis("X")["armed"]


def test_clear_stop_says_when_a_drive_stays_in_alarm(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.bus.inject_fault(0, 0x2310, sticky=True)
    wait_for(lambda: h.svc.status()["bus"]["stop_latched"])
    with pytest.raises(ServiceError, match=r"^Stop cleared\. Drive 0 \(axis X\) is still in alarm"):
        h.svc.clear_stop()
    assert not h.svc.status()["bus"]["stop_latched"]  # the latch itself is gone


def test_arm_resets_an_idle_alarm_and_logs_it(harness):
    h = harness().connect()
    h.bus.inject_fault(0, 0x8700)
    h.svc.arm("X")
    assert h.axis("X")["armed"] and not h.axis("X")["fault"]
    assert any("Drive 0 (axis X): alarm reset. It was: EtherCAT sync lost (code 0x8700)." in m for m in logs(h))


def test_arm_refuses_when_the_alarm_will_not_reset(harness):
    h = harness().connect()
    h.bus.inject_fault(0, 0x8700, sticky=True)
    with pytest.raises(ServiceError, match=r"could not arm axis X: Drive 0 \(axis X\) is still in alarm"):
        h.svc.arm("X")
    assert not h.axis("X")["armed"]


def test_reset_faults_refused_while_a_tune_runs(harness, monkeypatch):
    h = harness().connect()
    monkeypatch.setattr(h.svc._tune, "running", True)
    with pytest.raises(ServiceError, match="tuning run"):
        h.svc.reset_faults()


def test_status_has_an_empty_alarm_list_when_not_connected(harness):
    h = harness()
    assert h.svc.status()["alarms"] == []


def test_a_flapping_drive_keeps_one_reader_thread(harness):
    h = harness().connect()
    for _ in range(15):
        h.bus.inject_fault(0, 0x8700)
        h.svc.status()
        h.bus.clear_fault(0)
        h.svc.status()
    assert h.svc._alarms.readers() <= 1
    wait_for(lambda: h.svc._alarms.readers() == 0)


def test_a_read_in_flight_at_disconnect_is_dropped(harness, monkeypatch):
    h = harness().connect()
    from djr_a6_autotune.drives.a6ec import A6EC

    gate = __import__("threading").Event()
    real = A6EC.read_fault

    def slow(self, bus, slave):
        gate.wait(3.0)
        return real(self, bus, slave)

    monkeypatch.setattr(A6EC, "read_fault", slow)
    h.bus.inject_fault(0, 0x8700)
    wait_for(lambda: alarms(h))  # shown, read still waiting
    h.svc.disconnect()
    gate.set()
    wait_for(lambda: h.svc._alarms.readers() == 0)
    after = logs(h)[logs(h).index("disconnected"):]
    assert not [m for m in after if "Drive 0" in m]


def test_a_stop_whose_fault_cleared_at_once_still_shows_the_code(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.bus.inject_fault(0, 0x8611)
    h.bus.clear_fault(0)  # gone before the status loop looked; 0x603F keeps the code
    al = wait_for(lambda: [a for a in alarms(h) if a["stop"] and a["read"]])
    assert al[0]["slave"] == 0 and not al[0]["active"] and al[0]["code_hex"] == "0x8611"
    h.svc.clear_stop()
    assert alarms(h) == []


def test_clear_stop_says_so_when_it_cannot_reset_yet(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.bus.inject_fault(0, 0x8611)
    wait_for(lambda: h.svc.status()["bus"]["stop_latched"])
    assert h.svc._motion.acquire(blocking=False)  # a move still finishing
    try:
        h.svc.clear_stop()
    finally:
        h.svc._motion.release()
    assert h.axis("X")["fault"]
    assert any("Drives in alarm were not reset" in m for m in logs(h))


def test_an_old_stop_tag_does_not_stick_to_a_drive_still_in_alarm(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.bus.inject_fault(0, 0x2310, sticky=True)
    wait_for(lambda: [a for a in alarms(h) if a["stop"]])
    with pytest.raises(ServiceError):
        h.svc.clear_stop()  # drive 0 stays in alarm
    h.svc.arm("Y")
    h.svc.stop()  # a new, unrelated stop
    st = wait_for(lambda: (s := h.svc.status())["bus"]["stop_latched"] and s)
    assert st["bus"]["stop_slave"] is None
    a0 = [a for a in st["alarms"] if a["slave"] == 0]
    assert a0 and a0[0]["active"] and not a0[0]["stop"]


def test_a_reconnect_reads_codes_on_the_new_bus(harness):
    h = harness().connect()
    h.bus.inject_fault(0, 0x8700)
    wait_for(lambda: [a for a in alarms(h) if a["read"]])
    h.svc.disconnect()
    h.svc.connect(h.setup)
    h.bus.inject_fault(1, 0x8700)
    al = wait_for(lambda: [a for a in alarms(h) if a["read"] and a["slave"] == 1])
    assert al[0]["code_hex"] == "0x8700"


def test_reset_faults_refused_while_a_jog_runs(harness):
    h = harness(time_scale=1.0).connect()
    h.bus.inject_fault(1, 0x8700)  # before anything is on: an alarm, not a stop
    h.svc.arm("X")
    h.svc.jog("X", 5.0, 2.0)
    with pytest.raises(ServiceError, match="moving"):
        h.svc.reset_faults()
    h.svc.stop()
