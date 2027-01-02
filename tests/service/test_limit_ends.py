"""Which end a limit switch is at, on drives that run reversed.

A setup says the end of the axis, the core knows only each drive's counts. On a
reversed drive the two are the other way round. Real core, simulated drives.
"""
import json
import os
import re
import shutil
import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, Follower, LimitInput, MachineSetup, TuneRequest
from djr_a6_autotune.linuxcnc_import import import_ini
from djr_a6_autotune.server.app import setup_from_dict as from_page
from djr_a6_autotune.service import AutotuneService, ServiceError, setup_from_dict, setup_to_dict

CPU = 13107.2  # counts per mm of a default axis


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    made = []

    def make(home="h"):
        bus = rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False)
        svc = AutotuneService(bus_factory=lambda: bus, home=str(tmp_path / home), disable_settle_s=0.0)
        svc.events = []
        svc.subscribe(svc.events.append)
        svc.bus = bus
        made.append(svc)
        return svc
    yield make
    for s in made:
        s.close()


def machine(*axes, **kw):
    """A setup whose switch ends were set for the directions it has (see LimitInput.side_dir)."""
    for a in axes:
        for li in a.limit_inputs:
            li.side_dir = a.direction
        for f in a.followers:
            for li in f.limit_inputs:
                li.side_dir = a.direction * f.direction
    return MachineSetup(name="t", interface="sim://a6x4", axes=list(axes), **kw)


def without_side_dir(data):
    """What an older version, or a page or script from before, sends and saves."""
    for a in data["axes"]:
        for li in a["limit_inputs"] + [li for f in a["followers"] for li in f["limit_inputs"]]:
            li.pop("side_dir", None)
    return data


def axis(svc, name="X"):
    return next(a for a in svc.status()["axes"] if a["name"] == name)


def switch(svc, drive, bit, sign, at_mm, toward):
    """A switch that closes ``at_mm`` from here on the way to an end of the
    axis and stays closed beyond. sign: -1 when the drive counts backwards."""
    here = next(a for a in svc.bus.snapshot().axes if a.position == drive).pos_counts
    a, b = (here + sign * toward * mm * CPU for mm in (at_mm, 60))
    svc.bus.sim_set_limit_switch(drive, bit, min(a, b), max(a, b), True)


def logs(svc):
    return [str(e.get("message")) for e in svc.events if e.get("type") == "log"]


WAY = {"neg": -1, "pos": 1}


@pytest.mark.parametrize("side", ["neg", "pos"])
@pytest.mark.parametrize("direction", [1, -1])
@pytest.mark.parametrize("wired", [None, 3], ids=["own drive", "another drive"])
def test_a_switch_stops_the_axis_at_its_end_and_lets_it_off(service, direction, side, wired):
    svc = service()
    svc.connect(machine(AxisSetup("X", 0, direction=direction, limit_inputs=[LimitInput(bit=1, side=side, source_slave=wired)]),
                        AxisSetup("A", 3)))
    way = WAY[side]
    if wired is None:
        switch(svc, 0, 1, direction, 3, way)
    svc.arm("X")
    svc.jog("X", way * (8 if wired is None else 400), 10)
    if wired is not None:  # the input of a drive that stands still: closed by hand while X moves
        while abs(axis(svc)["pos"]) < 3:
            time.sleep(0.001)
        p = next(a for a in svc.bus.snapshot().axes if a.position == 3).pos_counts
        svc.bus.sim_set_limit_switch(3, 1, p - CPU, p + CPU, True)
    assert svc.wait_idle(20)
    x = axis(svc)
    # the simulator runs faster than the clock: by hand, the switch closes some way later
    assert 2.5 < way * x["pos"] < (5 if wired is None else 200), f"stopped at {x['pos']:+.2f} mm, the switch is at {way * 3:+d}"
    assert x["limits"] == {"neg": side == "neg", "pos": side == "pos"}  # the page's lamps
    end = "negative" if side == "neg" else "positive"
    assert f"slave 0, X {end} end" in svc.status()["bus"]["stop_reason"]
    svc.clear_stop()
    svc.arm("X")
    time.sleep(0.05)
    with pytest.raises(ServiceError, match=f"{end} limit input is active"):
        svc.jog("X", way * 1, 2)
    svc.jog("X", -way * 2, 2)  # off the switch
    assert svc.wait_idle(20)
    assert not svc.status()["bus"]["stop_latched"]


@pytest.mark.parametrize("side", ["neg", "pos"])
@pytest.mark.parametrize("direction", [1, -1])
@pytest.mark.parametrize("second", [1, -1])
def test_a_switch_on_the_second_drive_of_a_gantry(service, direction, second, side):
    svc = service()
    svc.connect(machine(AxisSetup("X", 0, direction=direction, followers=[Follower(1, second, [LimitInput(bit=2, side=side)])])))
    way = WAY[side]
    switch(svc, 1, 2, direction * second, 3, way)
    svc.arm("X")
    svc.jog("X", way * 8, 10)
    assert svc.wait_idle(20)
    x = axis(svc)
    assert 2.5 < way * x["pos"] < 5, f"stopped at {x['pos']:+.2f} mm"
    assert x["limits"] == {"neg": side == "neg", "pos": side == "pos"}


# -- a setup saved by 0.3.0rc3 or older ------------------------------------------------------------------------------


def old_file(svc, setup):
    """Puts a setup file as an older version wrote it."""
    path = svc._setup_file(setup.interface)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(without_side_dir(setup_to_dict(setup)), fh)
    return path


def X(direction, side="neg", bit=0, **k):
    return AxisSetup("X", 0, direction=direction, limit_inputs=[LimitInput(bit=bit, side=side)], **k)


def gantry(direction, second, side):
    return AxisSetup("X", 0, direction=direction, followers=[Follower(1, second, [LimitInput(bit=2, side=side)])])


def first_side(svc):
    return svc.get_setup().axes[0].limit_inputs[0].side


def stops_at_switch(svc, way, dist=8):
    """Jogs X toward a switch at 3 mm on that side; True when it stopped there."""
    svc.arm("X")
    svc.jog("X", way * dist, 10)
    assert svc.wait_idle(20)
    return abs(axis(svc)["pos"]) < 5


@pytest.mark.parametrize("meant", ["the end of the axis", "the other one, found by trying"])
def test_an_old_setup_of_a_reversed_axis_stops_at_the_switch_whatever_it_meant(service, meant):
    """Nobody can tell from the file which end the switch is at, so it stops both ways until someone says."""
    setup = machine(X(-1))
    old_file(service("a"), setup)
    svc = service("a")
    svc.connect({"interface": setup.interface})
    way = -1 if meant == "the end of the axis" else 1
    switch(svc, 0, 0, -1, 3, way)
    assert stops_at_switch(svc, way)
    assert any("limit switch on input 1 of drive 0 stops both ways" in m for m in logs(svc))
    assert first_side(svc) == "both"  # and the page shows "Both ends"


def test_an_old_setup_says_so_until_it_is_saved_and_then_keeps_the_end_that_is_set(service):
    path = old_file(service("a"), machine(X(-1, "pos"), AxisSetup("Y", 1, limit_inputs=[LimitInput(bit=1, side="neg")])))
    svc = service("a")
    page = setup_to_dict(svc.setup_for("sim://a6x4"))
    assert [a["limit_inputs"][0]["side"] for a in page["axes"][:2]] == ["both", "neg"]  # Y is not reversed: unchanged
    page["axes"][0]["limit_inputs"][0].update(side="pos", side_dir=-1)  # set on the page
    assert svc.put_setup(from_page(page)) == []
    assert json.load(open(path, encoding="utf-8"))["axes"][0]["limit_inputs"][0]["side"] == "pos"
    again = service("a")
    again.connect({"interface": "sim://a6x4"})
    assert first_side(again) == "pos"
    assert not any("stops both ways" in m for m in logs(again))


def test_a_page_still_open_from_before_the_update_is_taken_as_old(service):
    svc = service()
    warnings = svc.put_setup(from_page(without_side_dir(setup_to_dict(machine(X(-1))))))
    assert any(w.startswith("axis X:") and "stops both ways" in w for w in warnings)
    assert first_side(svc) == "both"


def test_the_second_drive_of_an_old_gantry(service):
    """Same way round as the axis: unchanged. Counting backwards: both ways."""
    for direction, second, want in ((1, 1, "neg"), (1, -1, "both"), (-1, 1, "both"), (-1, -1, "neg")):
        data = without_side_dir(setup_to_dict(machine(gantry(direction, second, "neg"))))
        old = setup_from_dict(data)
        service_mod.settle_sides(old)
        assert old.axes[0].followers[0].limit_inputs[0].side == want, (direction, second)


def test_a_connect_body_that_names_no_switches_keeps_the_saved_ends(service):
    svc = service()
    svc.put_setup(machine(X(-1)))
    svc.connect({"interface": "sim://a6x4", "axes": [{"name": "X", "travel_pos": 5.0}]})
    assert first_side(svc) == "neg"
    svc.disconnect()
    svc.connect({"interface": "sim://a6x4", "axes": [{"name": "X", "limit_inputs": [{"bit": 0, "side": "neg"}]}]})
    assert first_side(svc) == "neg"  # says what is saved already
    svc.disconnect()
    svc.connect({"interface": "sim://a6x4", "axes": [{"name": "X", "limit_inputs": [{"bit": 0, "side": "pos"}]}]})
    assert first_side(svc) == "both"  # a client that does not say what it means
    assert any("stops both ways" in m for m in logs(svc))


@pytest.mark.parametrize("then", ["save", "window", "connect"])
def test_the_warning_comes_back_until_the_end_is_set(service, then):
    """Saving something else first must not lose it."""
    old_file(service("a"), machine(X(-1)))
    first = service("a")
    page = setup_to_dict(first.setup_for("sim://a6x4"))
    if then == "save":
        assert any("stops both ways" in w for w in first.put_setup(from_page(page)))
    elif then == "window":
        first.put_setup(from_page(page))
        first.set_window("X", 5, 5)
    else:
        first.connect({"interface": "sim://a6x4"})
    svc = service("a")
    svc.connect({"interface": "sim://a6x4"})
    assert any("stops both ways" in m for m in logs(svc))
    svc.disconnect()
    page["axes"][0]["limit_inputs"][0].update(side="both", side_dir=-1)  # "Both ends", chosen
    assert svc.put_setup(from_page(page)) == []


def test_an_old_script_that_turns_a_reversed_axis_back(service):
    """It repeats the switch and says nothing about its end, which was never certain or is the other one now."""
    for saved in ("old file", "set on the page"):
        svc = service(saved[:3])
        if saved == "old file":
            old_file(svc, machine(X(-1)))
            svc = service(saved[:3])
        else:
            svc.put_setup(machine(X(-1)))
        body = without_side_dir(setup_to_dict(machine(X(1))))
        for _ in range(2):
            assert any("stops both ways" in w for w in svc.put_setup(from_page(body))), saved
            assert first_side(svc) == "both"


def test_an_old_script_may_send_its_usual_body_to_an_open_bus(service):
    for setup in (machine(X(1)), machine(X(-1)), machine(gantry(1, -1, "neg"))):
        svc = service()
        body = without_side_dir(setup_to_dict(setup))
        svc.connect(from_page(body))
        before = setup_to_dict(svc.get_setup())
        svc.put_setup(from_page(body))
        assert setup_to_dict(svc.get_setup()) == before
        svc.disconnect()
        svc.close()


def test_an_old_script_may_move_a_switch_of_an_axis_that_is_not_reversed(service):
    svc = service()
    svc.put_setup(machine(X(1)))
    assert svc.put_setup(from_page(without_side_dir(setup_to_dict(machine(X(1, "pos")))))) == []
    assert first_side(svc) == "pos"


# -- the direction is changed later ----------------------------------------------------------------------------------


def turned(setup, direction=-1):
    """The same setup with the direction of X changed and the switch rows left alone."""
    out = setup_to_dict(setup)
    out["axes"][0]["direction"] = direction
    return out


def test_changing_the_direction_leaves_no_switch_at_the_wrong_end(service):
    """The switch stays bolted where it is while "negative" moves to the other end."""
    svc = service()
    setup = machine(X(1))
    svc.connect(setup)
    switch(svc, 0, 0, 1, 3, -1)
    warnings = svc.put_setup(from_page(turned(setup)))
    assert any("direction was changed" in w and w.startswith("axis X:") for w in warnings)
    assert stops_at_switch(svc, 1)  # + goes where - went before: toward the switch

    svc.disconnect()
    page = setup_to_dict(svc.get_setup())
    page["axes"][0]["limit_inputs"][0].update(side="pos", side_dir=-1)  # its end, set again on the page
    assert svc.put_setup(from_page(page)) == []
    assert first_side(svc) == "pos"


@pytest.mark.parametrize("how", ["page", "connect", "dict"])
def test_sending_the_change_twice_does_not_make_the_end_certain(service, how):
    """A lost answer, or a script that sends the same body at every start."""
    svc = service()
    setup = machine(X(1))
    svc.put_setup(setup)
    for _ in range(2):
        if how == "connect":
            svc.connect(turned(setup))
            svc.disconnect()
        else:
            notes = svc.put_setup(from_page(turned(setup)) if how == "page" else turned(setup))
            assert any("stops both ways" in n for n in notes)
    svc.connect()
    switch(svc, 0, 0, -1, 3, 1)
    assert stops_at_switch(svc, 1)


def test_turned_and_turned_back_before_saving_changes_nothing(service):
    svc = service()
    setup = machine(X(1))
    svc.put_setup(setup)
    assert svc.put_setup(from_page(turned(MachineSetup(**{**vars(setup)}), 1))) == []
    assert first_side(svc) == "neg"


def test_the_own_drive_named_by_number_is_the_same_switch(service):
    svc = service()
    setup = machine(X(1))
    svc.put_setup(setup)
    body = turned(setup)
    body["axes"][0]["limit_inputs"][0]["source_slave"] = 0
    svc.put_setup(body)
    assert first_side(svc) == "both"


def test_the_second_drive_of_an_open_gantry_cannot_be_turned_round(service):
    """The core ties the two drives together at open and would go on with the old way round."""
    svc = service()
    svc.connect(machine(gantry(1, 1, "pos")))
    with pytest.raises(ServiceError, match="disconnect before changing"):
        svc.put_setup(machine(gantry(1, -1, "pos")))


def test_the_lamps_name_the_right_end_right_after_the_direction_was_changed(service):
    """Before the next arm the core still had the old sides."""
    svc = service()
    setup = machine(X(1), AxisSetup("Y", 1, limit_inputs=[LimitInput(bit=3, side="neg")]))
    svc.connect(setup)
    svc.put_setup(from_page(turned(setup)))
    switch(svc, 0, 0, 1, -1, -1)
    time.sleep(0.1)
    assert axis(svc)["limits"] == {"neg": True, "pos": True}


def test_the_lamps_right_after_connect(service):
    """Before the first arm: what connect gave the core."""
    svc = service()
    svc.connect(machine(X(-1)))
    switch(svc, 0, 0, -1, -1, -1)
    time.sleep(0.1)
    assert axis(svc)["limits"] == {"neg": True, "pos": False}


def test_the_lamps_of_a_mirrored_second_drive(service):
    svc = service()
    svc.connect(machine(gantry(-1, 1, "pos")))
    switch(svc, 1, 2, -1, -1, 1)
    time.sleep(0.1)
    assert axis(svc)["gang"]["enabled"] is False
    assert axis(svc)["limits"] == {"neg": False, "pos": True}


def test_an_unsettled_switch_never_reaches_the_drive_one_sided():
    """The last line of defence, whatever put the setup there."""
    a = X(-1)  # side_dir not said
    assert [li.side for li in service_mod.drive_limit_inputs(a, True)[0]] == ["both"]


def test_what_the_caller_passed_in_is_not_changed(service):
    svc = service()
    mine = MachineSetup(name="t", interface="sim://a6x4", axes=[X(-1)])
    svc.put_setup(mine)
    assert mine.axes[0].limit_inputs[0].side == "neg"


def test_a_run_names_the_end_of_the_axis(service):
    svc = service()
    svc.connect(machine(X(-1, "pos", travel_neg=20, travel_pos=20)))
    svc.arm("X")
    switch(svc, 0, 0, -1, 2, 1)
    svc.start_tune(TuneRequest(axes=["X"]))
    assert svc.wait_tune(60)
    run = json.dumps(svc.get_run(svc._tune.run_id)) + json.dumps([e for e in svc.events if str(e.get("type")).startswith("tune.")], default=str)
    assert "X positive end" in run
    assert not re.findall(r".{80}slave 0 neg.{40}", run)


def test_an_imported_reversed_axis_keeps_its_end_and_loses_it_when_turned_round(tmp_path):
    """The HAL pins name ends of the axis, and the importer knows which way the axis runs."""
    src = os.path.join(os.path.dirname(__file__), "..", "fixtures", "gantry")
    folder = tmp_path / "ini"
    shutil.copytree(src, folder)
    hal = folder / "gantry.hal"
    hal.write_text(hal.read_text().replace("joint.1.neg-lim-sw-in joint.1.pos-lim-sw-in", "joint.1.neg-lim-sw-in")
                   .replace("joint.2.neg-lim-sw-in joint.2.pos-lim-sw-in", "joint.2.pos-lim-sw-in"))
    setup = import_ini(str(folder / "gantry.ini")).setup
    body = setup_to_dict(setup)
    ends = [(li.side, li.side_dir) for a in setup.axes for _, _, inputs in service_mod.drive_signs(a) for li in inputs]
    assert ends == [("neg", 1), ("pos", -1)]  # Y and its mirrored second drive
    assert service_mod.settle_sides(setup) == []
    for a in body["axes"]:
        a["direction"] = -a["direction"]  # on the page, before the first save
    assert len(service_mod.settle_sides(setup_from_dict(body))) == 2
