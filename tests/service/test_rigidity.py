"""Rigidity preset readout: steps the level, reads the gains, restores the drive."""

from __future__ import annotations

import os

import pytest

from djr_a6_autotune.contracts import AxisSetup, MachineSetup
from djr_a6_autotune.rigidity import sim_preset_raw, to_csv
from djr_a6_autotune.service import ServiceError

FIRST = ["pos_gain_rad_s", "speed_gain_hz", "integral_ms", "torque_filter_hz"]
SECOND = ["pos_gain_2_rad_s", "speed_gain_2_hz", "integral_2_ms", "torque_filter_2_hz"]


@pytest.fixture()
def svc(harness):
    h = harness(MachineSetup(interface="sim://a6x4", cycle_us=1000,
                             axes=[AxisSetup("X", 0), AxisSetup("Y", 1), AxisSetup("Z", 2)], source="manual"))
    h.svc._readout_settle_s = 0.0
    h.connect()
    return h.svc, h.bus


def test_readout_finds_the_eight_gains_and_restores(svc):
    service, bus = svc
    service.write_params("X", {"speed_gain_hz": 150.0, "pos_gain_rad_s": 360.0, "integral_ms": 3.0})
    before = service.read_params("X")["params"]
    out = service.rigidity_readout("X")

    assert out["error"] == "" and out["restored"] and not out["not_restored"]
    assert service.read_params("X")["params"] == before
    assert out["manual_mode_changed"] == []
    assert out["keys_by_mode"]["Standard"] == FIRST
    assert out["keys_by_mode"]["Positioning"] == FIRST + SECOND
    assert len(out["rows"]) == 2 * 32
    row = next(r for r in out["rows"] if r["mode_label"] == "Positioning" and r["level"] == 12)
    raw = sim_preset_raw(12)
    assert row["values"]["speed_gain_hz"] == pytest.approx(raw["first"][1] / 10)
    assert row["values"]["integral_2_ms"] == pytest.approx(raw["second"][2] / 100)
    assert os.path.exists(out["files"]["json"])
    with open(out["files"]["csv"], encoding="utf-8") as fh:
        assert fh.read() == to_csv(out, out["labels"])
    assert any(b["id"] == out["backup_id"] for b in service.list_backups("X"))
    # the other axes were never touched
    assert all(w[0] == 0 for w in bus.sdo_write_log)


def test_readout_refuses_an_armed_axis(svc):
    service, bus = svc
    service.arm("Y")
    n = len(bus.sdo_write_log)
    with pytest.raises(ServiceError, match="disarm axis Y first"):
        service.rigidity_readout("Y")
    assert len(bus.sdo_write_log) == n


def test_a_refused_level_is_reported_and_the_sweep_goes_on(svc):
    service, bus = svc
    real = bus.sdo_write

    def picky(slave, index, sub, data):
        if (index, sub) == (0x2000, 0x06) and int.from_bytes(data, "little") == 0:
            raise RuntimeError("SDO abort 0x06090030: value out of range")
        real(slave, index, sub, data)

    bus.sdo_write = picky
    before = service.read_params("X")["params"]
    out = service.rigidity_readout("X")
    refused = [r for r in out["rows"] if "error" in r]
    assert [r["level"] for r in refused] == [0, 0]
    assert out["restored"] and service.read_params("X")["params"] == before


def test_write_failure_mid_sweep_still_restores(svc):
    service, bus = svc
    before = service.read_params("Z")["params"]
    real = bus.sdo_write
    calls = {"n": 0}

    def flaky(slave, index, sub, data):
        calls["n"] += 1
        if 40 <= calls["n"] < 43 and (index, sub) == (0x2000, 0x05):
            raise RuntimeError("SDO timeout")
        real(slave, index, sub, data)

    bus.sdo_write = flaky
    out = service.rigidity_readout("Z")
    assert out["restored"]
    assert service.read_params("Z")["params"] == before


def test_failed_restore_is_loud(svc):
    service, bus = svc
    real = bus.sdo_write
    state = {"block": False}

    def stuck(slave, index, sub, data):
        if state["block"] and (index, sub) == (0x2001, 0x02):
            raise RuntimeError("SDO timeout")
        real(slave, index, sub, data)

    bus.sdo_write = stuck
    state["block"] = True
    out = service.rigidity_readout("X")
    assert not out["restored"]
    assert out["restore_error"] or out["not_restored"]
    # nothing else may run on top of a half restored drive without the user knowing
    assert out["backup_id"]


def test_stop_cancels_and_restores(svc):
    service, bus = svc
    before = service.read_params("X")["params"]
    seen = []

    def on_event(ev):
        if ev.get("type") == "rigidity.progress" and ev.get("step") == 10:
            service._readout_cancel.set()
        seen.append(ev)

    service.subscribe(on_event)
    out = service.rigidity_readout("X")
    assert out["cancelled"] and len(out["rows"]) < 64
    assert out["restored"] and service.read_params("X")["params"] == before
