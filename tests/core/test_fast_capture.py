"""Fast capture (issue #7) through the service, on the C simulator.

The simulated X axis rings near 750 Hz with a stiff speed loop. A 1 ms cycle
folds that to about 250 Hz; a 250 us cycle shows it where it is.
"""

from __future__ import annotations

import json
import os
import threading

import numpy as np
import pytest

from djr_a6_autotune import fastcapture
from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, Follower, MachineSetup, TuneRequest
from djr_a6_autotune.service import AutotuneService, BadRequest, ServiceError

STIFF = {"pos_gain_rad_s": 150.0, "speed_gain_hz": 150.0, "integral_ms": 4.0}


class Bus(rt.RtBus):
    """Records every open and every write, and can refuse a cycle or report another minimum."""

    def __init__(self):
        super().__init__(sim_fast=True, rt_priority=0, lock_memory=False)
        self.opens, self.shifts, self.writes = [], [], []
        self.refuse, self.min_ns = set(), {}

    def open(self, ifname, slaves, cycle_us=1000):
        self.opens.append(cycle_us)
        self.shifts.append(slaves[0].dc_sync0_shift_ns)
        if cycle_us in self.refuse:
            raise rt.RtBusError("cycle refused")
        super().open(ifname, slaves, cycle_us)

    def sdo_read(self, slave, index, sub, size):
        if (index, sub) == (0x1C32, 5) and slave in self.min_ns:
            return self.min_ns[slave].to_bytes(4, "little")
        return super().sdo_read(slave, index, sub, size)

    def sdo_write(self, slave, index, sub, data):
        self.writes.append((slave, index, sub, bytes(data)))
        super().sdo_write(slave, index, sub, data)


@pytest.fixture
def rig(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    bus = Bus()
    svc = AutotuneService(bus_factory=lambda: bus, home=str(tmp_path / "home"),
                          engine_overrides={"settle_hold_s": 0.02}, disable_settle_s=0.0)
    svc.connect(MachineSetup(name="rig", interface="sim://a6x3", axes=[AxisSetup("X", 0), AxisSetup("Y", 1)]))
    yield svc, bus
    svc.close()


def at_normal_cycle(svc):
    st = svc.status()
    assert st["connected"] and st["bus"]["in_op"] and st["bus"]["cycle_us"] == 1000
    assert st["fast_capture"] is None
    assert not any(a["enabled"] or a["armed"] for a in st["axes"])
    assert svc.get_setup().cycle_us == 1000
    with open(svc._setup_file(svc.get_setup().interface), encoding="utf-8") as fh:
        assert json.load(fh)["cycle_us"] == 1000
    return st


def on_step(svc, step, action):
    """Run ``action`` once, in its own thread, when the capture reaches ``step``."""
    done = []

    def cb(event):
        if event.get("type") == "fast_capture.progress" and event["step"] == step and not done:
            t = threading.Thread(target=action, daemon=True)
            done.append(t)
            t.start()

    svc.subscribe(cb)
    return done


def test_minimum_cycle_of_every_drive_on_the_bus(rig):
    svc, bus = rig
    bus.min_ns[1] = 500_000
    out = svc.drive_cycles()
    assert [d["slave"] for d in out] == [0, 1, 2]  # slave 2 has no axis and still counts
    assert [d["min_cycle_us"] for d in out] == [250.0, 500.0, 250.0]
    assert out[0]["label"] == "axis X" and out[2]["label"] == ""
    assert out[0]["sync_types"] == ["free run", "SM", "DC SYNC0"]


def test_250_us_shows_the_ring_a_1_ms_capture_folds(rig):
    svc, bus = rig
    svc.write_params("X", STIFF)
    # the same axis and gains at 1 ms: the ring reads near 250 Hz
    svc.arm("X")
    axis, runtime, _ = svc._require("X")
    cfg, _ = svc._engine_config(axis, TuneRequest(axes=["X"], dry_run=True))
    _, meta = svc._io(axis, runtime, cfg).run_stimulus(cfg.stimulus, cfg.stimulus.stroke, 1.0, threading.Event())
    svc.disarm("X")
    before = svc.read_params("X")["params"]
    folded = fastcapture.describe(meta["torque_pct"], meta["fs_hz"], 100.0)["peak"]

    out = svc.fast_capture("X", 250)
    assert bus.opens == [1000, 250, 1000]
    assert bus.shifts == [300_000, 125_000, 300_000]
    assert out["cycle_us"] == 250 and out["nyquist_hz"] == 2000.0 and out["normal_nyquist_hz"] == 500.0
    peak = out["signals"]["torque_moving"]["peak"]
    assert 700 < peak["freq_hz"] < 800 and peak["prominence"] > 10
    assert abs(folded["freq_hz"] - (1000 - peak["freq_hz"])) < 25
    for s in out["signals"].values():
        assert s["spectrum"]["freq_hz"][-1] == 2000.0
        assert len(s["spectrum"]["freq_hz"]) == len(s["spectrum"]["amp"])
    assert out["stats"]["missed_frames"] == 0 and out["stats"]["cycles"] > 4000
    assert sorted(os.listdir(out["files"])) == ["move.csv", "rest.csv", "result.json"]
    at_normal_cycle(svc)
    assert svc.read_params("X")["params"] == before
    # the normal cycle still works
    svc.arm("X")


def test_500_us(rig):
    svc, bus = rig
    out = svc.fast_capture("X", 500)
    assert bus.opens == [1000, 500, 1000] and bus.shifts[1] == 300_000
    assert out["signals"]["ferr_rest"]["spectrum"]["freq_hz"][-1] == 1000.0
    at_normal_cycle(svc)


def test_refusals_leave_the_bus_alone(rig):
    svc, bus = rig
    with pytest.raises(BadRequest, match="cycle_us must be"):
        svc.fast_capture("X", 125)
    bus.min_ns[2] = 500_000  # a drive with no axis: it runs at the bus cycle too
    with pytest.raises(BadRequest, match=r"below the minimum cycle of drive 2 \(500 us\)"):
        svc.fast_capture("X", 250)
    svc.arm("Y")
    with pytest.raises(ServiceError, match="disarm every axis"):
        svc.fast_capture("X", 500)
    svc.disarm("Y")
    svc.stop()
    with pytest.raises(ServiceError, match="stop is latched"):
        svc.fast_capture("X", 500)
    assert bus.opens == [1000]
    svc.clear_stop()
    at_normal_cycle(svc)


def test_refused_on_a_ganged_machine(rig):
    svc, bus = rig
    svc.get_setup().axes[1].followers = [Follower(slave=2)]
    with pytest.raises(ServiceError, match="ganged"):
        svc.fast_capture("X", 500)
    svc.get_setup().axes[1].followers = []
    assert bus.opens == [1000]


def test_a_drive_that_refuses_the_cycle_ends_at_the_normal_one(rig):
    svc, bus = rig
    bus.refuse.add(250)
    with pytest.raises(ServiceError, match="cycle refused"):
        svc.fast_capture("X", 250)
    assert bus.opens == [1000, 250, 1000]
    at_normal_cycle(svc)


@pytest.mark.parametrize("step", [2, 3, 4, 5])
def test_stop_at_any_moment_ends_latched_at_the_normal_cycle(rig, step):
    svc, _ = rig
    stopper = on_step(svc, step, svc.stop)
    try:
        svc.fast_capture("X", 500)
        assert step == 5  # the capture itself was already complete
    except ServiceError as exc:
        assert "stopped" in str(exc)
    stopper[0].join(10.0)
    st = at_normal_cycle(svc)
    assert st["bus"]["stop_latched"] and "user stop" in st["bus"]["stop_reason"]
    svc.clear_stop()
    svc.arm("X")


def test_a_failure_during_the_move_ends_at_the_normal_cycle(rig, monkeypatch):
    svc, bus = rig
    # a hard stop inside the test stroke: the travel check finds it
    real = bus.open

    def walled(ifname, slaves, cycle_us=1000):
        real(ifname, slaves, cycle_us)
        if cycle_us == 500:
            bus.sim_set_param(0, "wall_pos", 0.5 * 13107.2)

    monkeypatch.setattr(bus, "open", walled)
    with pytest.raises(ServiceError, match="travel check stopped"):
        svc.fast_capture("X", 500)
    st = at_normal_cycle(svc)
    assert st["bus"]["stop_latched"] and "obstruction" in st["bus"]["stop_reason"]


def test_other_requests_are_refused_meanwhile_and_disconnect_waits(rig):
    svc, bus = rig
    seen = {}

    def others():
        for name, call in {
            "arm": lambda: svc.arm("Y"), "connect": svc.connect, "scan": lambda: svc.scan("sim://a6x3"),
            "setup": lambda: svc.put_setup(svc.get_setup()), "write": lambda: svc.write_params("Y", {"pos_gain_rad_s": 20.0}),
            "again": lambda: svc.fast_capture("Y", 500), "give": svc.give_bus,
        }.items():
            try:
                call()
                seen[name] = "accepted"
            except ServiceError as exc:
                seen[name] = str(exc)
        svc.disconnect()

    t = on_step(svc, 4, others)
    with pytest.raises(ServiceError):
        svc.fast_capture("X", 250)
    t[0].join(30.0)
    assert len(seen) == 7 and all("fast capture is running" in v for v in seen.values()), seen
    assert bus.opens == [1000, 250, 1000]
    assert not svc.status()["connected"]


def test_writes_no_parameter_on_a_real_drive(rig, monkeypatch):
    svc, bus = rig
    # only the simulator gets its parameters written back (it forgets them at every open)
    monkeypatch.setattr(svc, "_sim_params", lambda: {})
    bus.writes.clear()
    svc.fast_capture("X", 500)
    assert bus.writes == []


def test_spectrum_amplitude_and_frequency():
    fs, t = 4000.0, np.arange(8000) / 4000.0
    freqs, amp = fastcapture.spectrum(3.0 * t + 0.2 * np.sin(2 * np.pi * 760.0 * t), fs)
    i = int(np.argmax(np.where(freqs > 500, amp, 0)))
    assert freqs[i] == 760.0 and amp[i] == pytest.approx(0.2, rel=0.02)
    assert freqs[-1] == 2000.0
