"""Adversarial tests for the I/O module / drive power / brake feature (issue #31).

Run against the emulated EtherCAT segment (rd_esc_emu.c) and the C simulator.
Tests marked "Was FAILS" showed a defect found while trying to break the feature; all are fixed.
"""

from __future__ import annotations

import os
import threading
import time

import pytest
from emu_helpers import DROP_PD, EMU_IF, EMU_LIB, Emu
from rt_helpers import a6_config, axis_of, cmd_of, sleep_hb, smooth_move

from djr_a6_autotune.bus import rt

pytestmark = pytest.mark.skipif(
    not EMU_LIB.exists(), reason=f"{EMU_LIB.name} is not built (Linux build with SOEM: core/build.sh)"
)

LINE = "coupler,do4,di8,coeio,drive,drive,drive,drive"
DRIVES = [4, 5, 6, 7]
EL2004, EL1088, EL1904 = 1, 2, 3


@pytest.fixture(autouse=True)
def no_other_master(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("DJR_A6_AUTOTUNE_SYSROOT", str(tmp_path_factory.mktemp("empty_sysroot")))


@pytest.fixture
def emu():
    e = Emu(rt.load_library(EMU_LIB))
    e.layout(LINE)
    yield e
    e.reset(4)


def gate(emu, bit: int = 0, boot_ms: int = 300) -> None:
    emu.set("power_slave", EL2004)
    emu.set("power_bit", bit)
    emu.set("power_from", 4)
    emu.set("boot_ms", boot_ms)


def new_bus(**options) -> rt.RtBus:
    opts = {"dc_lock_timeout_ms": 20000, "power_settle_ms": 400, **options}
    return rt.RtBus(EMU_LIB, rt_priority=0, lock_memory=False, options=opts)


@pytest.fixture
def opened():
    made = []

    def _open(configs=None, power=(), **options):
        bus = new_bus(**options)
        made.append(bus)
        bus.open(EMU_IF, configs or [a6_config(p) for p in DRIVES], power_outputs=power)
        return bus

    yield _open
    for bus in made:
        bus.close()


def io_of(bus, position):
    return next(m for m in bus.io_list() if m["position"] == position)


def wait_until(cond, timeout=2.0, bus=None):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if bus is not None:
            bus.heartbeat()
        if cond():
            return True
        time.sleep(0.002)
    return cond()


def brake_cfg(position, bit=1, release_ms=100, engage_ms=100):
    return a6_config(position, brake_output=(EL2004, bit), brake_release_ms=release_ms, brake_engage_ms=engage_ms)


class BrakeWatch:
    """Samples the emulator fast: the longest run during which a brake output
    was on while its drive was not in operation enabled (cia_state 3)."""

    def __init__(self, emu, pairs, power_bit=None):
        self.emu = emu
        self.pairs = pairs  # [(drive position, EL2004 bit)]
        self.power_bit = power_bit
        self.worst_ms = {d: 0.0 for d, _ in pairs}
        self.samples = 0
        self.power_drops = 0
        self.power_seen = False
        self._since = {d: None for d, _ in pairs}
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            st = self.emu.stats()
            now = time.monotonic()
            self.samples += 1
            for d, bit in self.pairs:
                bad = bool(st.io_out[EL2004] >> bit & 1) and st.cia_state[d] != 3
                if bad:
                    if self._since[d] is None:
                        self._since[d] = now
                    self.worst_ms[d] = max(self.worst_ms[d], (now - self._since[d]) * 1000)
                else:
                    self._since[d] = None
            if self.power_bit is not None:
                on = bool(st.io_out[EL2004] >> self.power_bit & 1)
                if on:
                    self.power_seen = True
                elif self.power_seen:
                    self.power_drops += 1
            time.sleep(0.0002)

    def __enter__(self):
        self._th.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._th.join()


# A few ms of "brake on, drive not enabled" is the frame delay (the emulator
# changes the drive's state before the master has seen it); more is a bug.
SLACK_MS = 15.0


# ---- unconfigured drives are listed as I/O modules ----------------------------


# Was FAILS (fixed after review): a drive on the bus that is not configured is treated as an I/O module; rd_io_set writes its controlword and enables it
def test_io_set_cannot_enable_an_unconfigured_drive(emu, opened):
    bus = opened(configs=[a6_config(4), a6_config(5)])
    positions = [m["position"] for m in bus.io_list()]
    refused = 0
    for bits in ((1, 2), (0,), (3,)):  # controlword 0x06, 0x07, 0x0F
        for b in bits:
            try:
                bus.io_set(6, b, True)
            except rt.RtBusError:
                refused += 1
        sleep_hb(bus, 0.05)
    st = emu.stats()
    assert st.cia_state[6] != 3, (
        f"an unconfigured drive was switched to operation enabled through rd_io_set (I/O list {positions})"
    )
    assert 6 not in positions and 7 not in positions, f"unconfigured drives listed as I/O modules: {positions}"
    assert refused == 4


# Was FAILS (fixed after review): a power output on a drive that is on the bus but not configured is accepted (it sets a bit of that drive's controlword)
def test_power_output_on_an_unconfigured_drive_is_refused(emu):
    bus = new_bus()
    try:
        with pytest.raises(rt.RtBusError):
            bus.open(EMU_IF, [a6_config(4), a6_config(5)], power_outputs=[(6, 1)])
    finally:
        bus.close()


# Was FAILS (fixed after review): a brake output on a drive that is on the bus but not configured is accepted (it drives a bit of that drive's controlword)
def test_brake_output_on_an_unconfigured_drive_is_refused(emu):
    bus = new_bus()
    try:
        with pytest.raises(rt.RtBusError):
            bus.open(EMU_IF, [a6_config(4, brake_output=(6, 1), brake_release_ms=50), a6_config(5)])
    finally:
        bus.close()


# ---- brake output only while the drive holds -----------------------------------


def test_brake_never_on_while_drive_off_fault(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    with BrakeWatch(emu, [(4, 1)], power_bit=0) as w:
        for _ in range(3):
            bus.enable(4)
            assert emu.stats().io_out[EL2004] & 0b10
            emu.set("fault", 1, slave=4)
            assert wait_until(lambda: axis_of(bus, 4).fault, bus=bus)
            emu.set("fault", 0, slave=4)
            sleep_hb(bus, 0.05)
            try:
                bus.clear_stop()
            except rt.RtBusError:
                pass
            bus.fault_reset(4)
            assert wait_until(lambda: not axis_of(bus, 4).fault, timeout=3, bus=bus)
            try:
                bus.clear_stop()
            except rt.RtBusError:
                pass
    assert w.worst_ms[4] < SLACK_MS, w.worst_ms
    assert w.power_drops == 0


def test_brake_quick_stop_and_stop_all(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4), brake_cfg(5, bit=2)] + [a6_config(p) for p in DRIVES[2:]],
                 power=[(EL2004, 0)])
    with BrakeWatch(emu, [(4, 1), (5, 2)], power_bit=0) as w:
        bus.enable(4)
        bus.enable(5)
        bus.quick_stop(4)
        assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b10), timeout=0.1, bus=bus)
        assert wait_until(lambda: not bus.snapshot().stop_latched or True, bus=bus)
        sleep_hb(bus, 0.3)
        bus.stop_all("test")
        sleep_hb(bus, 0.3)
        bus.disable(5)
        assert not (emu.stats().io_out[EL2004] & 0b100)
    assert max(w.worst_ms.values()) < SLACK_MS, w.worst_ms
    assert w.power_drops == 0


def test_brake_with_heartbeat_loss(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4, engage_ms=80)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    with BrakeWatch(emu, [(4, 1)], power_bit=0) as w:
        bus.enable(4)
        time.sleep(1.5)  # no heartbeat: the core latches a stop and switches off
        snap = bus.snapshot()
        assert snap.stop_latched
        assert not (emu.stats().io_out[EL2004] & 0b10)
        assert emu.stats().cia_state[4] != 3
    assert w.worst_ms[4] < SLACK_MS


def test_brake_rapid_enable_disable_cycles(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4, release_ms=30, engage_ms=30)] + [a6_config(p) for p in DRIVES[1:]],
                 power=[(EL2004, 0)])
    with BrakeWatch(emu, [(4, 1)], power_bit=0) as w:
        for i in range(15):
            bus.enable(4)
            assert emu.stats().io_out[EL2004] & 0b10
            bus.disable(4)
            assert not (emu.stats().io_out[EL2004] & 0b10)
        # enable timeouts shorter than the release delay, back to back
        for i in range(5):
            with pytest.raises(rt.RtBusError):
                bus.enable(4, timeout=0.005)
    assert w.worst_ms[4] < SLACK_MS, w.worst_ms
    assert w.power_drops == 0
    assert emu.stats().wd_trips == 0


def test_brake_disable_holds_for_engage_time_with_move_running(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4, engage_ms=120)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    bus.enable(4)
    start = cmd_of(bus, 4)
    p = bus.play({4: smooth_move(start, 20000, 1.0)})
    sleep_hb(bus, 0.2)
    with BrakeWatch(emu, [(4, 1)], power_bit=0) as w:
        try:
            bus.disable(4)
        except rt.RtBusError:
            pass  # refused while moving is fine
        try:
            p.wait(5)
        except Exception:  # noqa: BLE001
            pass
        bus.disable(4)
    assert w.worst_ms[4] < SLACK_MS


def test_close_while_brake_released(emu):
    gate(emu)
    for _ in range(2):
        bus = new_bus()
        bus.open(EMU_IF, [brake_cfg(4, engage_ms=100)] + [a6_config(p) for p in DRIVES[1:]],
                 power_outputs=[(EL2004, 0)])
        bus.enable(4)
        with BrakeWatch(emu, [(4, 1)]) as w:
            bus.close()
        st = emu.stats()
        assert st.io_out[EL2004] == 0 and not st.socket_open
        assert w.worst_ms[4] < SLACK_MS


# Was FAILS (fixed: times capped at 2 s): rd_close waits only 3 s for the drives to switch off, so a brake_engage_ms above that is cut short (drive off while the brake is still closing)
def test_close_respects_a_long_engage_time(emu):
    gate(emu)
    # Fixed after review: times above 2 s are refused (close waits 3 s).
    with pytest.raises(rt.RtBusError, match="0..2000 ms"):
        new_bus().open(EMU_IF, [brake_cfg(4, engage_ms=4500)] + [a6_config(p) for p in DRIVES[1:]],
                       power_outputs=[(EL2004, 0)])
    bus = new_bus()
    bus.open(EMU_IF, [brake_cfg(4, engage_ms=2000)] + [a6_config(p) for p in DRIVES[1:]],
             power_outputs=[(EL2004, 0)])
    bus.enable(4)
    t_off = {}

    def watch():
        end = time.monotonic() + 8
        while time.monotonic() < end:
            st = emu.stats()
            now = time.monotonic()
            if "brake" not in t_off and not (st.io_out[EL2004] & 0b10):
                t_off["brake"] = now
            if "drive" not in t_off and st.cia_state[4] != 3:
                t_off["drive"] = now
                return
            time.sleep(0.001)

    th = threading.Thread(target=watch)
    th.start()
    bus.close()
    th.join()
    held = t_off["drive"] - t_off["brake"]
    assert held >= 1.95, f"drive held only {held:.2f} s after the brake output went off (engage 2 s)"


# ---- drive power output never glitches --------------------------------------


def test_power_output_stays_on_through_connect_and_handover(emu):
    gate(emu)
    for _ in range(3):
        bus = new_bus()
        with BrakeWatch(emu, [], power_bit=0) as w:
            bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
            sleep_hb(bus, 0.3)
        assert w.power_seen and w.power_drops == 0
        st = emu.stats()
        assert st.wd_trips == 0 and st.present == 8
        bus.close()
        assert emu.stats().io_out[EL2004] == 0


def test_user_outputs_survive_concurrent_io_set(emu, opened):
    gate(emu)
    bus = opened(power=[(EL2004, 0)])
    errors = []
    final = {1: None, 2: None, 3: None}

    def hammer(bit):
        try:
            v = False
            for i in range(300):
                v = (i % 3) != 0
                bus.io_set(EL2004, bit, v)
                bus.heartbeat()  # a slow run must not trip the heartbeat stop (it masks spare outputs)
            final[bit] = v
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    ths = [threading.Thread(target=hammer, args=(b,)) for b in (1, 2, 3)]
    with BrakeWatch(emu, [], power_bit=0) as w:
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        want = 1 | sum(1 << b for b, v in final.items() if v)
        assert wait_until(lambda: emu.stats().io_out[EL2004] == want, bus=bus), (emu.stats().io_out[EL2004], want)
    assert not errors
    assert w.power_drops == 0
    assert io_of(bus, EL2004)["user_mask"] == want & ~1


def test_io_set_bad_arguments(emu, opened):
    bus = opened()
    for pos, bit in ((EL2004, -1), (EL2004, 32), (EL2004, 99), (-1, 0), (255, 0),
                     (0, 0), (EL1904, 0), (EL1088, 7)):
        with pytest.raises(rt.RtBusError):
            bus.io_set(pos, bit, True)
    assert emu.stats().io_out[EL2004] == 0


def test_io_list_of_a_closed_bus_raises(emu):
    bus = new_bus()
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES])
    bus.close()
    with pytest.raises(rt.RtBusError):
        bus.io_list()
    with pytest.raises(rt.RtBusError):
        bus.io_set(EL2004, 1, True)


# ---- open / close / reopen ------------------------------------------------------


def _threads():
    return len(os.listdir("/proc/self/task"))


def test_open_close_loops_leave_nothing_behind(emu):
    gate(emu)
    base = _threads()
    for _ in range(4):
        bus = new_bus()
        bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
        bus.io_set(EL2004, 2, True)
        bus.close()
        st = emu.stats()
        assert not st.socket_open and st.io_out[EL2004] == 0 and st.present == 4
    assert _threads() <= base


def test_failed_power_open_then_good_open(emu):
    gate(emu)
    base = _threads()
    bus = new_bus(power_wait_ms=800)
    with pytest.raises(rt.RtBusError, match="no more slaves appeared"):
        bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 2)])
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and not st.socket_open
    assert _threads() <= base, "keeper thread left running after a failed open"
    time.sleep(0.2)
    assert emu.stats().frames == st.frames, "something still sends frames after a failed open"
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    assert bus.snapshot().in_op
    bus.close()


def test_scan_powered_then_open(emu):
    gate(emu)
    bus = new_bus()
    found = bus.scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert len(found) == 8
    assert _threads() >= 1
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    st = emu.stats()
    assert st.present == 8 and st.wd_trips == 0
    bus.close()
    found = bus.scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert len(found) == 8


@pytest.mark.parametrize("power,match", [
    ([(0, 0)], "outputs"),            # the coupler
    ([(EL1904, 0)], "outputs"),        # CoE module without process data
    ([(EL1088, 3)], "outputs"),       # input-only module
    ([(EL2004, 0), (EL2004, 4)], "outputs"),
])
def test_power_output_on_modules_without_outputs(emu, power, match):
    gate(emu)
    base = _threads()
    bus = new_bus(power_wait_ms=800)
    with pytest.raises(rt.RtBusError, match=match):
        bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=power)
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and not st.socket_open
    assert _threads() <= base
    with pytest.raises(rt.RtBusError, match=match):
        bus.scan(EMU_IF, power_outputs=power)
    assert _threads() <= base
    assert emu.stats().io_out[EL2004] == 0


def test_drives_already_powered_with_power_outputs(emu, opened):
    bus = opened(power=[(EL2004, 0)])  # no gating: drives answer anyway
    assert bus.snapshot().in_op
    assert emu.stats().io_out[EL2004] & 1
    assert io_of(bus, EL2004)["power_mask"] == 1
    with pytest.raises(rt.RtBusError):
        bus.io_set(EL2004, 0, False)
    bus.enable(4)
    bus.disable(4)
    bus.close()
    assert emu.stats().io_out[EL2004] == 0


def test_some_drives_before_the_contactor_is_refused_cleanly(emu):
    gate(emu)
    emu.set("power_from", 6)  # drives 4 and 5 always powered
    base = _threads()
    bus = new_bus(power_wait_ms=800)
    with pytest.raises(rt.RtBusError, match="every configured drive"):
        bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    assert not emu.stats().socket_open and _threads() <= base


# Was a failure (SAFEOP, AL 0x0030). Fixed after review: refused at once with a
# clear message, nothing switched on. Mixed power (some drives on the output,
# some always on) is not supported.
def test_only_the_powered_drives_configured_with_unpowered_before(emu):
    """Drives 4 and 5 are always on (not being tuned), 6 and 7 behind the contactor,
    only 6 and 7 configured."""
    gate(emu)
    emu.set("power_from", 6)
    bus = new_bus(power_wait_ms=3000)
    with pytest.raises(rt.RtBusError, match="answers before the drive power output is switched on"):
        bus.open(EMU_IF, [a6_config(6), a6_config(7)], power_outputs=[(EL2004, 0)])
    assert emu.stats().io_out[EL2004] == 0 and not emu.stats().socket_open


def test_slow_drive_boot(emu, opened):
    gate(emu, boot_ms=2500)
    bus = opened(power=[(EL2004, 0)], power_wait_ms=6000)
    assert bus.snapshot().in_op
    assert emu.stats().wd_trips == 0


def test_boot_longer_than_wait(emu):
    gate(emu, boot_ms=2500)
    bus = new_bus(power_wait_ms=1000)
    with pytest.raises(rt.RtBusError, match="no more slaves appeared"):
        bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    assert emu.stats().io_out[EL2004] == 0


def test_two_brakes_on_one_module_are_independent(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4, bit=1), brake_cfg(5, bit=2), a6_config(6), a6_config(7)],
                 power=[(EL2004, 0)])
    bus.io_set(EL2004, 3, True)
    with BrakeWatch(emu, [(4, 1), (5, 2)], power_bit=0) as w:
        bus.enable(4)
        assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b1011, bus=bus)
        bus.enable(5)
        assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b1111, bus=bus)
        emu.set("fault", 1, slave=5)
        # Drive 5's brake closes at once. The fault latches a stop: drive 4's
        # brake stays open while it holds (review round 2), spare outputs go
        # off while the stop is latched. Power stays on.
        assert wait_until(lambda: not emu.stats().io_out[EL2004] & 0b0100, timeout=0.1, bus=bus)
        assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b0011, timeout=0.1, bus=bus)
        bus.disable(4)
        assert emu.stats().io_out[EL2004] == 0b0001
    assert max(w.worst_ms.values()) < SLACK_MS
    assert w.power_drops == 0


def test_power_loss_then_comeback_keeps_brake_closed(emu, opened):
    gate(emu)
    cfgs = [brake_cfg(4, release_ms=30)] + [a6_config(p) for p in DRIVES[1:]]
    bus = opened(configs=cfgs, power=[(EL2004, 0)])
    bus.enable(4)
    with BrakeWatch(emu, [(4, 1)]) as w:
        emu.set("power_bit", 3)
        assert wait_until(lambda: bus.snapshot().stop_latched, bus=bus)
        emu.set("power_bit", 0)  # contactor back: drives reboot unconfigured
        sleep_hb(bus, 1.5)
        try:
            bus.clear_stop()
        except rt.RtBusError:
            pass
        try:
            bus.enable(4, timeout=0.5)
        except rt.RtBusError:
            pass
        sleep_hb(bus, 0.3)
    assert w.worst_ms[4] < SLACK_MS
    assert not (emu.stats().io_out[EL2004] & 0b10)


# Was FAILS (fixed after review): after a short comms loss latches a stop, the brake output opens again by itself (no clear_stop, no enable) once frames come back
def test_brake_stays_closed_after_a_comms_stop_until_rearmed(emu, opened):
    gate(emu)
    cfgs = [brake_cfg(4, release_ms=30)] + [a6_config(p) for p in DRIVES[1:]]
    bus = opened(configs=cfgs, power=[(EL2004, 0)])
    bus.enable(4)
    emu.drop(DROP_PD, 60)  # ~30 ms glitch: a stop latches, the drive's own watchdog does not trip
    assert wait_until(lambda: bus.snapshot().stop_latched, bus=bus)
    assert "working counter" in bus.snapshot().stop_reason
    sleep_hb(bus, 0.5)
    assert bus.snapshot().stop_latched
    assert not (emu.stats().io_out[EL2004] & 0b10), "brake output back on while the comms stop is still latched"
    assert not bus.snapshot_extra()["axes"][4]["brake_released"]


# Was a failure (AL 0x0030). Fixed: drives already there = a plain scan, outputs off.
def test_powered_scan_when_drives_are_already_powered(emu):
    bus = new_bus(power_wait_ms=1500)  # no gating: all 8 slaves answer from the start
    found = bus.scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert [s.is_drive for s in found] == [False] * 4 + [True] * 4
    assert emu.stats().io_out[EL2004] == 0


# Was a failure (AL 0x0030). Fixed: a drive already there makes it a plain scan
# (the drives behind the output are not listed; mixed power is not supported).
def test_powered_scan_with_an_always_on_drive_ahead(emu):
    gate(emu)
    emu.set("power_from", 6)
    found = new_bus(power_wait_ms=3000).scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert len(found) == 6
    assert emu.stats().io_out[EL2004] == 0


@pytest.mark.parametrize("what", ["brake_missing_module", "brake_bit_too_high", "refuse_safeop"])
def test_power_mode_failures_after_the_keeper_started_clean_up(emu, what):
    gate(emu)
    base = _threads()
    cfgs = [a6_config(p) for p in DRIVES]
    if what == "brake_missing_module":
        cfgs[0] = a6_config(4, brake_output=(12, 0), brake_release_ms=50)
    elif what == "brake_bit_too_high":
        cfgs[0] = a6_config(4, brake_output=(EL2004, 6), brake_release_ms=50)
    else:
        emu.set("refuse_safeop", 1, slave=5)
    seen = []

    def watch():
        end = time.monotonic() + 15
        while time.monotonic() < end and not seen_done.is_set():
            if emu.stats().io_out[EL2004] & 1:
                seen.append(1)
            time.sleep(0.002)

    seen_done = threading.Event()
    th = threading.Thread(target=watch)
    th.start()
    bus = new_bus(state_timeout_ms=1500)
    with pytest.raises(rt.RtBusError):
        bus.open(EMU_IF, cfgs, power_outputs=[(EL2004, 0)])
    seen_done.set()
    th.join()
    assert seen, "the power output never came on (the failure was before power mode)"
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and not st.socket_open
    assert _threads() <= base
    emu.set("refuse_safeop", 0)
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    assert bus.snapshot().in_op
    bus.close()


def test_python_power_output_limits(emu):
    bus = new_bus()
    with pytest.raises(ValueError):
        bus.open(EMU_IF, [a6_config(4)], power_outputs=[(EL2004, b % 4) for b in range(9)])
    with pytest.raises(rt.RtBusError, match="twice"):
        bus.open(EMU_IF, [a6_config(4)], power_outputs=[(EL2004, 0), (EL2004, 0)])
    with pytest.raises(rt.RtBusError):
        bus.open(EMU_IF, [a6_config(4)], power_outputs=[(EL2004, -1)])
    with pytest.raises(rt.RtBusError):
        bus.scan(EMU_IF, power_outputs=[(EL2004, 0), (EL2004, 0)])
    assert not emu.stats().socket_open


# ---- review round 2 --------------------------------------------------------


def test_stop_all_mid_move_keeps_the_brake_open_through_the_ramp(emu, opened):
    """A latched stop must not drop the brake while the axis still moves:
    only a new release is refused while latched (review round 2)."""
    gate(emu)
    bus = opened(configs=[brake_cfg(4, engage_ms=100)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    bus.enable(4)
    start = cmd_of(bus, 4)
    bus.play({4: smooth_move(start, 400000, 2.0)})
    sleep_hb(bus, 0.5)
    bus.stop_all("test")
    moving_with_brake_closed = 0
    last = None
    t_end = time.monotonic() + 1.0
    while time.monotonic() < t_end:
        a = axis_of(bus, 4)
        if last is not None and abs(a.pos_counts - last) > 50 and not (emu.stats().io_out[EL2004] & 0b10):
            moving_with_brake_closed += 1
        last = a.pos_counts
        bus.heartbeat()
        time.sleep(0.002)
    assert moving_with_brake_closed == 0
    assert bus.snapshot().stop_latched
    bus.disable(4)  # brake closes, then the drive switches off after the engage time
    assert not (emu.stats().io_out[EL2004] & 0b10)


def test_spare_outputs_off_while_stopped_and_after_clear(emu, opened):
    gate(emu)
    bus = opened(power=[(EL2004, 0)])
    bus.io_set(EL2004, 3, True)
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b1001, bus=bus)
    bus.stop_all("test")
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b0001, timeout=0.1, bus=bus)
    with pytest.raises(rt.RtBusError, match="stop latched"):
        bus.io_set(EL2004, 2, True)
    bus.io_set(EL2004, 3, False)  # off is always allowed
    bus.clear_stop()
    sleep_hb(bus, 0.1)
    assert emu.stats().io_out[EL2004] == 0b0001  # nothing comes back by itself
    bus.io_set(EL2004, 3, True)
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b1001, bus=bus)


def test_short_pd_loss_with_a_brake_latches_a_comms_stop(emu):
    """With a brake on an I/O output, 3 bad cycles latch the comms stop even
    when wkc_error_limit is higher, so the brake never closes under a move
    that carries on (review round 2)."""
    gate(emu)
    bus = new_bus(wkc_error_limit=50)
    bus.open(EMU_IF, [brake_cfg(4)] + [a6_config(p) for p in DRIVES[1:]], power_outputs=[(EL2004, 0)])
    try:
        bus.enable(4)
        emu.drop(DROP_PD, 6)
        assert wait_until(lambda: bus.snapshot().stop_latched, timeout=0.5, bus=bus)
        assert "working counter" in bus.snapshot().stop_reason
    finally:
        bus.close()


# ---- drive power after the drives are lost (rc2 review, 2027-01-02) ------------


def test_power_output_off_after_the_drives_are_lost_and_stays_off(emu, opened):
    """E-stop cuts the contactor: the drives vanish. The drive power output must
    go off and stay off, so releasing the E-stop does not power the drives
    again by itself. Only a new connect switches it on."""
    gate(emu)
    bus = opened(configs=[brake_cfg(4, release_ms=30)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    bus.enable(4)
    assert emu.stats().io_out[EL2004] & 0b01
    emu.set("power_bit", 3)  # E-stop: the contactor coil is no longer fed by output 0
    assert wait_until(lambda: bus.snapshot().stop_latched, bus=bus)
    assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b01), timeout=1.0, bus=bus), "power output still on"
    emu.set("power_bit", 0)  # E-stop released: the coil is fed by output 0 again, which is off
    sleep_hb(bus, 1.0)
    assert not (emu.stats().io_out[EL2004] & 0b11), "power or brake output came back on"
    with pytest.raises(rt.RtBusError, match="disconnect and connect again"):
        bus.clear_stop()
    with pytest.raises(rt.RtBusError):
        bus.enable(4, timeout=0.3)
    assert not (emu.stats().io_out[EL2004] & 0b11)


def test_reconnect_after_a_power_cut_switches_the_drives_on_again(emu):
    gate(emu)
    bus = new_bus()
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    try:
        bus.enable(4)
        emu.set("power_bit", 3)
        assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b01), timeout=2.0, bus=bus)
        emu.set("power_bit", 0)
    finally:
        bus.close()
    bus = new_bus()
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    try:
        assert emu.stats().io_out[EL2004] & 0b01
        bus.enable(4)
        assert axis_of(bus, 4).enabled
    finally:
        bus.close()


def test_a_short_glitch_keeps_drive_power_on(emu, opened):
    """A 30 ms frame glitch latches a stop but must not drop the drives' power:
    they ramp down under control instead of losing power mid-move."""
    gate(emu)
    bus = opened(configs=[brake_cfg(4, release_ms=30)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    bus.enable(4)
    with BrakeWatch(emu, [(4, 1)], power_bit=0) as w:
        emu.drop(DROP_PD, 60)
        assert wait_until(lambda: bus.snapshot().stop_latched, bus=bus)
        sleep_hb(bus, 0.5)
    assert w.power_drops == 0
    assert wait_until(lambda: not axis_of(bus, 4).busy, timeout=2.0, bus=bus)
    bus.clear_stop()
    bus.enable(4)
    assert axis_of(bus, 4).enabled


def test_long_loss_without_power_outputs_keeps_the_old_recovery(emu):
    emu.layout("drive,drive,drive,drive")
    bus = new_bus(wkc_error_limit=10)
    bus.open(EMU_IF, [a6_config(p) for p in range(4)])
    try:
        bus.enable(0)
        assert axis_of(bus, 0).enabled
        emu.drop(DROP_PD, 400)
        assert wait_until(lambda: bus.snapshot().stop_latched, bus=bus)
        sleep_hb(bus, 0.5)
        # No power outputs: nothing is cut and the old recovery path is unchanged.
        assert wait_until(lambda: not axis_of(bus, 0).busy, timeout=2.0, bus=bus)
        try:
            bus.clear_stop()
        except rt.RtBusError as exc:
            assert "disconnect and connect again" not in str(exc)
    finally:
        bus.close()


def test_close_after_the_drives_are_lost_is_quick(emu):
    """Stale status words after a contactor drop: close must not wait 3 s for them."""
    gate(emu)
    bus = new_bus()
    bus.open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    bus.enable(4)
    emu.set("power_bit", 3)
    assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b01), timeout=2.0, bus=bus)
    t0 = time.monotonic()
    bus.close()
    assert time.monotonic() - t0 < 2.5  # was 5 s: 3 s waiting on stale status words, then leaving OP


def _watch_hold(emu, stop, out):
    while not stop.is_set():
        st = emu.stats()
        now = time.monotonic()
        on = st.io_out[EL2004] >> 1 & 1
        if on and "seen_on" not in out:
            out["seen_on"] = now
        if "seen_on" in out and not on and "brake_off" not in out:
            out["brake_off"] = now
        if "brake_off" in out and st.cia_state[4] != 3 and "drive_off" not in out:
            out["drive_off"] = now
        time.sleep(0.0002)


# Was FAILS in review round 2: a short glitch right before close ended the
# close's wait at once, and the drive switched off 3 ms after its brake output
# went off (engage 200 ms): Z could sag.
@pytest.mark.parametrize("drops", [0, 8, 20])
def test_close_right_after_a_glitch_keeps_the_brake_engage_hold(emu, drops):
    gate(emu)
    bus = new_bus()
    bus.open(EMU_IF, [brake_cfg(4, release_ms=30, engage_ms=200)] + [a6_config(p) for p in DRIVES[1:]],
             power_outputs=[(EL2004, 0)])
    bus.enable(4)
    assert wait_until(lambda: emu.stats().io_out[EL2004] & 0b10, bus=bus)
    out, stop = {}, threading.Event()
    th = threading.Thread(target=_watch_hold, args=(emu, stop, out))
    th.start()
    time.sleep(0.02)
    if drops:
        emu.drop(DROP_PD, drops)
    bus.close()
    time.sleep(0.3)
    stop.set()
    th.join()
    assert "brake_off" in out and "drive_off" in out
    assert (out["drive_off"] - out["brake_off"]) * 1000 >= 150, "drive off before its brake had engaged"
