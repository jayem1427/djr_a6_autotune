"""I/O modules ahead of the drives, on the real EtherCAT path (issue #31).

A machine like the one in issue #31: Pi - EK1100 - EL2004 - EL1088 - EL1904 -
four drives, where an EL2004 output pulls in the contactor that powers the
drives. These run the real transport (``rd_soem.c`` and SOEM) against the
emulated line in ``core/tests/emu/rd_esc_emu.c``:

- the scan tells the drives from the modules;
- with the drives powered some other way, they open behind the modules and
  the modules' I/O is readable and switchable;
- with the drives behind the contactor, the core brings the modules to OP,
  switches the output on, waits for the drives and adds them without
  resetting the modules (the output must never drop);
- a brake on an EL2004 output opens only while its drive is enabled.
"""

from __future__ import annotations

import time

import pytest
from emu_helpers import AL_OP, EMU_IF, EMU_LIB, Emu
from rt_helpers import a6_config, axis_of, cmd_of, sleep_hb, smooth_move

from djr_a6_autotune.bus import rt
from djr_a6_autotune.drives import match_slave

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
    e.reset(4)  # the library is shared with the other emulator tests


def gate(emu, bit: int = 0) -> None:
    """The drives only answer while EL2004 output `bit` is on (in OP)."""
    emu.set("power_slave", EL2004)
    emu.set("power_bit", bit)
    emu.set("power_from", 4)
    emu.set("boot_ms", 300)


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
        time.sleep(0.005)
    return cond()


# ---- scan --------------------------------------------------------------------


def test_scan_tells_drives_from_io_modules(emu):
    found = rt.RtBus(EMU_LIB).scan(EMU_IF)
    assert [s.position for s in found] == list(range(8))
    assert [s.is_drive for s in found] == [False] * 4 + [True] * 4
    assert [s.has_coe for s in found] == [False, False, False, True] + [True] * 4
    assert found[EL1904].device_type == 0x00001389  # CoE, but not a CiA402 device
    assert all(s.device_type == 0x00020192 for s in found[4:])
    assert (found[EL2004].out_bits, found[EL2004].in_bits) == (4, 0)
    assert (found[EL1088].out_bits, found[EL1088].in_bits) == (0, 8)
    # the app's view: no drive profile for a module, the A6 profile for the drives
    assert [match_slave(s) is None for s in found] == [True] * 4 + [False] * 4
    assert [s.profile_id for s in found] == [""] * 4 + ["a6ec"] * 4
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and not st.socket_open  # a scan never switches an output on


def test_powered_scan_switches_the_output_on_and_off_again(emu):
    gate(emu)
    bus = new_bus()
    assert len(bus.scan(EMU_IF)) == 4  # contactor open: the line ends at the EL1904
    found = bus.scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert [s.is_drive for s in found] == [False] * 4 + [True] * 4
    assert all(s.name == "A6-EC (emulated)" for s in found[4:])
    st = emu.stats()
    assert st.present == 4 and st.io_out[EL2004] == 0  # off again once the scan is done
    assert not st.socket_open


def test_powered_scan_reports_when_nothing_appears(emu):
    gate(emu, bit=2)  # the contactor is on output 2, the setup says 0
    bus = new_bus(power_wait_ms=1500)
    t0 = time.monotonic()
    with pytest.raises(rt.RtBusError, match=r"no more slaves appeared within 1500 ms of switching on slave 1 output 0"):
        bus.scan(EMU_IF, power_outputs=[(EL2004, 0)])
    assert time.monotonic() - t0 < 6
    assert emu.stats().io_out[EL2004] == 0


# ---- drives powered separately: behind the modules --------------------------


def test_drives_behind_io_modules_open_and_the_io_works(emu, opened):
    bus = opened()
    snap, extra = bus.snapshot(), bus.snapshot_extra()
    assert snap.in_op and snap.wkc_ok and extra["wkc"] == extra["wkc_expected"]
    assert [a.position for a in snap.axes] == DRIVES
    st = emu.stats()
    assert list(st.al_state[:8]) == [AL_OP] * 8  # the modules are in OP with the drives
    mods = {m["position"]: m for m in bus.io_list()}
    assert sorted(mods) == [0, 1, 2, 3]
    assert (mods[EL2004]["out_bits"], mods[EL1088]["in_bits"]) == (4, 8)
    bus.io_set(EL2004, 2, True)
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b0100, bus=bus)
    assert io_of(bus, EL2004)["outputs"] == 0b0100
    bus.io_set(EL2004, 2, False)
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0, bus=bus)
    emu.set("di", 0xA5, slave=EL1088)
    assert wait_until(lambda: io_of(bus, EL1088)["inputs"] == 0xA5, bus=bus)
    # a drive still moves normally
    bus.enable(5)
    start = cmd_of(bus, 5)
    bus.play({5: smooth_move(start, 5000, 0.2)}).wait(5)
    assert abs(axis_of(bus, 5).pos_counts - (start + 5000)) <= 1
    bus.disable(5)


@pytest.mark.parametrize("position,match", [(0, "no CoE mailbox"), (EL1904, r"device type 0x00001389")])
def test_an_io_module_is_never_configured_as_a_drive(emu, position, match):
    before = emu.stats().sdo_requests
    with pytest.raises(rt.RtBusError, match=match):
        new_bus().open(EMU_IF, [a6_config(position)])
    # at most the 0x1000 read went to it: no PDO mapping, no startup SDO
    assert emu.stats().sdo_requests - before <= 1


def test_io_set_refuses_what_is_not_an_output(emu, opened):
    bus = opened()
    with pytest.raises(rt.RtBusError, match="not an I/O module"):
        bus.io_set(5, 0, True)  # a drive
    with pytest.raises(rt.RtBusError, match="has 4 outputs"):
        bus.io_set(EL2004, 4, True)
    with pytest.raises(rt.RtBusError, match="has 0 outputs"):
        bus.io_set(EL1088, 0, True)


# ---- drives behind the contactor ----------------------------------------------


def test_drive_power_output_brings_the_drives_up_without_resetting_the_modules(emu, opened):
    gate(emu)
    bus = opened(power=[(EL2004, 0)])
    snap, extra = bus.snapshot(), bus.snapshot_extra()
    assert snap.in_op and snap.wkc_ok and extra["wkc"] == extra["wkc_expected"]
    st = emu.stats()
    assert st.present == 8 and list(st.al_state[:8]) == [AL_OP] * 8
    assert st.io_out[EL2004] & 1
    assert st.wd_trips == 0  # the EL2004 never lost its process data on the way
    assert list(st.sync0_active[4:8]) == [1] * 4
    mod = io_of(bus, EL2004)
    assert mod["power_mask"] == 1 and mod["outputs"] & 1
    with pytest.raises(rt.RtBusError, match="drive power output"):
        bus.io_set(EL2004, 0, False)
    # the drives work
    bus.enable(4)
    start = cmd_of(bus, 4)
    bus.play({4: smooth_move(start, -8000, 0.25)}).wait(5)
    assert abs(axis_of(bus, 4).pos_counts - (start - 8000)) <= 1
    bus.disable(4)
    # the other outputs are still free to use
    bus.io_set(EL2004, 3, True)
    assert wait_until(lambda: emu.stats().io_out[EL2004] == 0b1001, bus=bus)
    sleep_hb(bus, 0.3)
    assert emu.stats().wd_trips == 0 and emu.stats().present == 8
    bus.close()
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and st.present == 4  # closing switches the drive power off


def test_power_mode_opens_again_after_close(emu, opened):
    gate(emu)
    for _ in range(2):
        bus = opened(power=[(EL2004, 0)])
        assert bus.snapshot().in_op
        bus.close()
        assert emu.stats().present == 4


def test_no_power_output_means_no_drives(emu):
    gate(emu)
    with pytest.raises(rt.RtBusError, match="configured but the bus has only 4 slaves"):
        new_bus().open(EMU_IF, [a6_config(p) for p in DRIVES])


def test_wrong_power_output_times_out_with_the_outputs_named(emu):
    gate(emu, bit=1)
    with pytest.raises(rt.RtBusError, match=r"no more slaves appeared within 1200 ms of switching on slave 1 output 0"):
        new_bus(power_wait_ms=1200).open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=[(EL2004, 0)])
    st = emu.stats()
    assert st.io_out[EL2004] == 0 and not st.socket_open


@pytest.mark.parametrize(
    "power,match",
    [
        ([(EL1088, 0)], "has 0 outputs"),
        ([(EL2004, 7)], "has 4 outputs"),
        ([(12, 0)], "not on the bus"),
        ([(5, 0)], "configured as a drive"),
    ],
)
def test_bad_power_outputs_are_refused(emu, power, match):
    gate(emu)
    with pytest.raises(rt.RtBusError, match=match):
        new_bus(power_wait_ms=1000).open(EMU_IF, [a6_config(p) for p in DRIVES], power_outputs=power)
    assert emu.stats().io_out[EL2004] == 0


def test_losing_drive_power_while_open_latches_a_comms_stop_and_closes_the_brake(emu, opened):
    gate(emu)
    cfgs = [a6_config(4, brake_output=(EL2004, 1), brake_release_ms=50)] + [a6_config(p) for p in DRIVES[1:]]
    bus = opened(configs=cfgs, power=[(EL2004, 0)])
    bus.enable(4)
    assert emu.stats().io_out[EL2004] & 0b10
    emu.set("power_bit", 3)  # the contactor drops out (E-stop chain, a wire): the drives vanish
    assert wait_until(lambda: bus.snapshot().stop_latched, timeout=2, bus=bus)
    assert "working counter" in bus.snapshot().stop_reason
    # the EL2004 is still on the bus: the brake output must be off, or a Z would fall
    assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b10), timeout=0.1, bus=bus)
    assert emu.stats().al_state[EL2004] == AL_OP


# ---- brake on an I/O output ------------------------------------------------------


def brake_cfg(position, bit=1, release_ms=150, engage_ms=150):
    return a6_config(position, brake_output=(EL2004, bit), brake_release_ms=release_ms, brake_engage_ms=engage_ms)


def test_brake_opens_after_enable_and_closes_before_the_drive_switches_off(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(4)] + [a6_config(p) for p in DRIVES[1:]], power=[(EL2004, 0)])
    brake = lambda: bool(emu.stats().io_out[EL2004] & 0b10)  # noqa: E731
    assert not brake()
    assert io_of(bus, EL2004)["brake_mask"] == 0b10
    with pytest.raises(rt.RtBusError, match="brake output"):
        bus.io_set(EL2004, 1, True)
    t0 = time.monotonic()
    bus.enable(4)  # returns once the brake is open, not before
    took = time.monotonic() - t0
    assert brake() and axis_of(bus, 4).enabled
    assert took >= 0.14
    assert bus.snapshot_extra()["axes"][4]["brake_released"]
    # disable: the output goes off first, the drive keeps holding for engage_ms
    seen_holding_with_brake_closed = []

    def watch():
        end = time.monotonic() + 1.0
        while time.monotonic() < end:
            st = emu.stats()
            if not (st.io_out[EL2004] & 0b10) and st.cia_state[4] == 3:
                seen_holding_with_brake_closed.append(True)
            time.sleep(0.002)

    import threading

    th = threading.Thread(target=watch)
    th.start()
    bus.disable(4)
    th.join()
    assert seen_holding_with_brake_closed, "the drive switched off before the brake had time to close"
    assert not brake() and emu.stats().cia_state[4] != 3


def test_brake_closes_at_once_on_a_stop(emu, opened):
    gate(emu)
    bus = opened(configs=[brake_cfg(7, bit=2)] + [a6_config(p) for p in DRIVES[:3]], power=[(EL2004, 0)])
    bus.enable(7)
    assert emu.stats().io_out[EL2004] & 0b100
    emu.set("fault", 1, slave=7)  # the drive faults: its brake must close now, no delay
    assert wait_until(lambda: not (emu.stats().io_out[EL2004] & 0b100), timeout=0.1, bus=bus)


def test_enable_waits_for_the_brake_and_gives_up_cleanly(emu, opened):
    bus = opened(configs=[brake_cfg(5, release_ms=2000)] + [a6_config(p) for p in (4, 6, 7)])
    # rd_enable counts the drive as enabled only once its brake is open: with a
    # 2 s release and a 0.5 s timeout it gives up, and switches the drive off
    with pytest.raises(rt.RtBusError, match="did not reach operation enabled"):
        bus.enable(5, timeout=0.5)
    assert not (emu.stats().io_out[EL2004] & 0b10)
    assert wait_until(lambda: emu.stats().cia_state[5] != 3, timeout=1.0, bus=bus)
    # a move is refused while the brake is still closed
    bus.enable(5)  # default 5 s: waits the 2 s
    assert emu.stats().io_out[EL2004] & 0b10


@pytest.mark.parametrize(
    "cfgs,power,match",
    [
        (lambda: [brake_cfg(4, bit=0)], [(EL2004, 0)], "also a drive power output"),
        (lambda: [brake_cfg(4, bit=1), brake_cfg(5, bit=1)], [], "same brake output"),
        (lambda: [a6_config(4, brake_output=(5, 0))] + [a6_config(5)], [], "configured as a drive"),
        (lambda: [a6_config(4, brake_output=(EL1088, 0))], [], "has 0 outputs"),
    ],
)
def test_bad_brake_outputs_are_refused(emu, cfgs, power, match):
    with pytest.raises(rt.RtBusError, match=match):
        new_bus().open(EMU_IF, cfgs(), power_outputs=power)
