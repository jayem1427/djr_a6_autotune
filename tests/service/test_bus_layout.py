"""Axes are tied to bus positions. A terminal taken out of the chain moves every
drive behind it one position down: the Z axis would then switch on another
drive and open the Z brake while the real Z motor is off (rc2 review of issue
#31, 2027-01-02). Each connect compares the bus with the last good one."""

from __future__ import annotations

import dataclasses
import json

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, BusDevice, Follower, IoOutput, MachineSetup
from djr_a6_autotune.service import (
    AutotuneService,
    BusLayoutChanged,
    bus_layout_changes,
    layout_span,
    setup_from_dict,
)

IF3 = "sim://a6x4?io=3&power=1"  # coupler, EL2004, EL1088, drives 3..6
IF2 = "sim://a6x4?io=2&power=1"  # the EL1088 taken out: drives 2..5


def setup_on(iface=IF3) -> MachineSetup:
    # X, Y, Z set up, the fourth drive (A) not: the reviewer's case.
    return MachineSetup(
        name="phil", interface=iface,
        axes=[AxisSetup("X", 3), AxisSetup("Y", 4),
              AxisSetup("Z", 5, vertical=True, brake_output=IoOutput(1, 1, "Z brake"), brake_release_ms=50,
                        brake_engage_ms=50)],
        power_outputs=[IoOutput(1, 0, "contactor")],
    )


@pytest.fixture
def make_svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    made = []

    def _make(home="home"):
        s = AutotuneService(
            bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
            home=str(tmp_path / home), disable_settle_s=0.0,
        )
        made.append(s)
        return s

    yield _make
    for s in made:
        s.close()


def test_first_connect_records_the_bus(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    names = [d.name for d in svc.get_setup().bus_layout]
    assert names[:3] == ["EK1100 (simulated)", "EL2004 (simulated)", "EL1088 (simulated)"] and len(names) == 7
    svc.disconnect()
    svc.connect(setup_on())  # same bus: no question


def test_a_terminal_taken_out_refuses_connect_and_nothing_switches_on(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    with pytest.raises(BusLayoutChanged, match="position 2: EL1088 \\(simulated\\) before") as exc:
        svc.connect(setup_on(IF2))
    assert "position 2" in str(exc.value)
    assert not svc.status()["connected"]
    # The record is unchanged: refusing again, also with the saved setup.
    with pytest.raises(BusLayoutChanged):
        svc.connect({"interface": IF2})


def test_accepting_the_new_layout_records_it(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    fixed = setup_on(IF2)
    fixed.axes = [AxisSetup("X", 2), AxisSetup("Y", 3),
                  AxisSetup("Z", 4, vertical=True, brake_output=IoOutput(1, 1), brake_release_ms=50, brake_engage_ms=50)]
    svc.connect(fixed, accept_bus_layout=True)
    assert [d.name for d in svc.get_setup().bus_layout][2].startswith("A6")
    svc.arm("Z")  # the real Z now
    svc.disconnect()
    svc.connect(fixed)  # recorded: no question now


def test_accept_through_a_dict_body(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    body = dataclasses.asdict(setup_on(IF2))
    with pytest.raises(BusLayoutChanged):
        svc.connect(dict(body))
    svc.connect({**body, "accept_bus_layout": True})
    assert svc.status()["connected"]


def test_a_drive_swapped_for_another_unit_is_seen_by_its_serial(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    s = svc.get_setup()
    rec = list(s.bus_layout)
    rec[5] = dataclasses.replace(rec[5], serial=rec[5].serial + 99)
    svc._setup = dataclasses.replace(s, bus_layout=rec)  # as if Z's drive had been another unit before
    with pytest.raises(BusLayoutChanged, match="position 5: .*serial"):
        svc.connect(setup_on())


def test_the_record_is_the_service_own(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    want = svc.get_setup().bus_layout
    # A client cannot wipe or forge it, through PUT or connect.
    body = dataclasses.asdict(setup_on(IF2))
    body["bus_layout"] = []
    svc.put_setup(setup_from_dict(body))
    assert svc.get_setup().bus_layout == want
    forged = [dataclasses.asdict(d) for d in service_mod.bus_layout_of([])]
    body["bus_layout"] = forged
    with pytest.raises(BusLayoutChanged):
        svc.connect(body)
    assert svc.get_setup().bus_layout == want


def test_the_record_survives_a_restart(make_svc, tmp_path):
    svc = make_svc("h")
    svc.connect(setup_on())
    svc.disconnect()
    svc.close()
    again = make_svc("h")
    assert again.setup_for(IF3).bus_layout
    with pytest.raises(BusLayoutChanged):
        again.connect(setup_on(IF2))


def test_an_old_setup_file_without_a_record_connects_and_gets_one(make_svc, tmp_path):
    svc = make_svc("old")
    path = svc._setup_file(IF3)
    data = dataclasses.asdict(setup_on())
    del data["bus_layout"]
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    svc.close()
    svc = make_svc("old")
    svc.connect({"interface": IF3})
    with open(path, encoding="utf-8") as fh:
        assert len(json.load(fh)["bus_layout"]) == 7


def test_a_damaged_record_never_passes_unchecked():
    good = {"position": 0, "name": "EK1100"}
    s = setup_from_dict({"axes": [], "bus_layout": [good, {"position": "x"}, 3]})
    assert [d.name for d in s.bus_layout] == ["EK1100"]  # bad entries dropped: their positions read as changed
    s = setup_from_dict({"axes": [], "bus_layout": [{"position": "x"}]})
    assert bus_layout_changes(s.bus_layout, [BusDevice(0, "EK1100")], 0)  # matches no bus
    assert setup_from_dict({"axes": [], "bus_layout": "nonsense"}).bus_layout[0].position == -1
    assert setup_from_dict({"axes": []}).bus_layout == []


def test_damaged_entry_in_the_file_means_a_changed_bus(make_svc):
    svc = make_svc("dmg")
    svc.connect(setup_on())
    svc.disconnect()
    path = svc._setup_file(IF3)
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data["bus_layout"][5].pop("position")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    svc.close()
    svc = make_svc("dmg")
    with pytest.raises(BusLayoutChanged, match="position 5"):
        svc.connect(setup_on())


def test_the_modules_are_checked_before_any_power_output_comes_on(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    bus = svc._get_bus()
    seen = []
    real = bus.scan

    def spy(iface, **kw):
        seen.append(kw.get("power_outputs"))
        return real(iface, **kw)

    bus.scan = spy
    # As if position 1 had held another module when recorded: the power
    # output 1.0 is now on a module it was not set up for.
    s = svc.get_setup()
    rec = list(s.bus_layout)
    rec[1] = dataclasses.replace(rec[1], name="EL2008 (spindle, valves)", product_code=0x07D83052)
    svc._setup = dataclasses.replace(s, bus_layout=rec)
    with pytest.raises(BusLayoutChanged, match="not switched on") as exc:
        svc.connect(setup_on())
    assert seen == [None], "a scan with power outputs ran before the modules were checked"
    # Accepting the modules powers the scan; the drives then match, so it connects.
    # Accepting the modules powers the scan, which shows the whole bus to accept.
    with pytest.raises(BusLayoutChanged, match="position 1") as exc2:
        svc.connect(setup_on(), accept_bus_layout=exc.value.token)
    assert "not switched on" not in str(exc2.value) and seen[-1] == [(1, 0)]
    svc.connect(setup_on(), accept_bus_layout=exc2.value.token)
    assert svc.status()["connected"]


def test_an_accept_is_for_the_layout_shown(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    with pytest.raises(BusLayoutChanged) as first:
        svc.connect(setup_on(IF2))
    token = first.value.token
    assert token.count(".") == 1
    # The bus changed again (a drive less): the token of the bus shown does not fit.
    rec = svc.get_setup().bus_layout
    with pytest.raises(BusLayoutChanged):
        svc.connect(setup_on("sim://a6x3?io=2&power=1"), accept_bus_layout=token)
    assert svc.get_setup().bus_layout == rec
    with pytest.raises(BusLayoutChanged):
        svc.connect(setup_on(IF2), accept_bus_layout="nonsense")
    svc.connect(setup_on(IF2), accept_bus_layout=token)
    assert svc.status()["connected"]


def test_a_blank_interface_put_keeps_the_record(make_svc):
    svc = make_svc()
    svc.connect(setup_on())
    svc.disconnect()
    svc.put_setup(dataclasses.replace(svc.get_setup(), interface=""))
    with pytest.raises(BusLayoutChanged):
        svc.connect(setup_on(IF2))


# ---- the comparison itself ----------------------------------------------------

A6 = dict(vendor_id=0x400000, product_code=0x716)


def dev(pos, name="A6-EC", serial=0, **kw):
    return BusDevice(pos, name, **{**A6, **kw, "serial": serial}) if name.startswith("A6") else BusDevice(pos, name, 2, pos, serial)


def test_changes_only_up_to_what_the_setup_uses():
    old = [dev(0, "EK1100"), dev(1, "EL2004"), dev(2, "A6-EC")]
    new = old + [dev(3, "EL1008")]  # a terminal added after the last used device
    assert bus_layout_changes(old, new, 2) == []
    assert bus_layout_changes(old, new, 3) == ["position 3: EL1008, not there before"]
    assert bus_layout_changes(old, old[:2], 2) == ["position 2: A6-EC missing"]
    assert bus_layout_changes([], new, 3) == []  # no record yet


def test_serials_compare_only_when_both_are_reported():
    assert bus_layout_changes([dev(0, serial=0)], [dev(0, serial=7)], 0) == []
    assert bus_layout_changes([dev(0, serial=5)], [dev(0, serial=0)], 0) == []
    assert "serial 7" in bus_layout_changes([dev(0, serial=5)], [dev(0, serial=7)], 0)[0]


def test_span_counts_every_position_the_setup_names():
    s = MachineSetup(axes=[AxisSetup("X", 3, followers=[Follower(slave=8)]),
                           AxisSetup("Z", 4, brake_output=IoOutput(9, 0))],
                     power_outputs=[IoOutput(1, 0)])
    assert layout_span(s) == 9
    assert layout_span(MachineSetup()) == -1
