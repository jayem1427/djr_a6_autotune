"""Mixed EtherCAT lines on the emulated segment.

A machine can have Beckhoff terminals ahead of the drives: EK1100 coupler,
EL2004 outputs (one of them pulls in the contactor that powers the drives),
EL1088 inputs and an EL1904 with a CoE mailbox. ``rd_emu_layout`` builds such
a line, and with power gating the drives are not on the bus until the EL2004
output has been on in OP for ``boot_ms``. These tests only go as far as the
current core does (a scan); bringing the terminals to OP and switching the
power on is exercised by the core that supports it.
"""

from __future__ import annotations

import pytest
from emu_helpers import AL_INIT, EMU_IF, EMU_LIB, Emu

from djr_a6_autotune.bus import rt

pytestmark = pytest.mark.skipif(
    not EMU_LIB.exists(), reason=f"{EMU_LIB.name} is not built (Linux build with SOEM: core/build.sh)"
)

LINE = "coupler,do4,di8,coeio,drive,drive,drive,drive"
BECKHOFF = 0x00000002
A6 = (0x00400000, 0x00000715, "A6-EC (emulated)")
TERMINALS = [
    (BECKHOFF, 0x044C2C52, "EK1100"),
    (BECKHOFF, 0x07D43052, "EL2004"),
    (BECKHOFF, 0x04403052, "EL1088"),
    (BECKHOFF, 0x07703052, "EL1904"),
]


@pytest.fixture(autouse=True)
def no_other_master(tmp_path_factory, monkeypatch):
    """See test_emu_bus.py: look for another master in an empty pretend /sys."""
    monkeypatch.setenv("DJR_A6_AUTOTUNE_SYSROOT", str(tmp_path_factory.mktemp("empty_sysroot")))


@pytest.fixture
def emu():
    e = Emu(rt.load_library(EMU_LIB))
    yield e
    e.reset(4)  # the library is shared with the other emulator tests


def _ident(found):
    return [(s.vendor_id, s.product_code, s.name) for s in found]


def test_scan_of_a_mixed_line_lists_every_slave_in_bus_order(emu):
    emu.layout(LINE)
    found = rt.RtBus(EMU_LIB).scan(EMU_IF)
    assert [s.position for s in found] == list(range(8))
    assert _ident(found) == TERMINALS + [A6] * 4
    # only the drives have distributed clocks; every slave made it to PREOP, mailbox or not
    assert [s.has_dc for s in found] == [False] * 4 + [True] * 4
    assert [s.state for s in found] == ["PREOP"] * 8
    st = emu.stats()
    assert st.n_slaves == 8 and st.present == 8
    assert list(st.al_state[:8]) == [AL_INIT] * 8 and st.pd_frames == 0
    assert list(st.io_out[:8]) == [0] * 8


def test_drives_behind_an_open_contactor_are_not_on_the_bus(emu):
    emu.layout(LINE)
    emu.set("power_slave", 1)  # EL2004
    emu.set("power_bit", 0)
    emu.set("power_from", 4)
    found = rt.RtBus(EMU_LIB).scan(EMU_IF)
    assert _ident(found) == TERMINALS  # a scan never switches an output on
    st = emu.stats()
    assert st.n_slaves == 8 and st.present == 4
    # power gating outlives a socket open, like the other options
    assert len(rt.RtBus(EMU_LIB).scan(EMU_IF)) == 4
    emu.set("power_slave", -1)
    assert len(rt.RtBus(EMU_LIB).scan(EMU_IF)) == 8
    assert emu.stats().present == 8


def test_layout_and_power_options_are_checked(emu):
    with pytest.raises(ValueError):
        emu.layout("coupler,servo")
    with pytest.raises(ValueError):
        emu.layout(",".join(["drive"] * 17))
    with pytest.raises(ValueError):
        emu.layout("")
    emu.layout(" coupler , do4 ,drive")  # spaces are fine
    with pytest.raises(KeyError):
        emu.set("power_slave", 2)  # a drive has no outputs to pull a contactor in
    with pytest.raises(KeyError):
        emu.set("power_bit", 4)  # an EL2004 has 4 outputs
    emu.set("power_slave", 1)
    # rd_emu_reset still means n drives, and drops the layout and the gating
    emu.reset(2)
    found = rt.RtBus(EMU_LIB).scan(EMU_IF)
    assert _ident(found) == [A6] * 2 and emu.stats().present == 2
