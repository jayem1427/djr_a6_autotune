"""Adversarial service-level tests for I/O modules, drive power and brake
outputs (issue #31), on ``sim://a6x4?io=3&power=1``: coupler (0), EL2004 (1),
EL1088 (2), drives 3..6. The simulator's third drive (position 5) carries a
gravity load, so a brake that opens while nothing holds it lets it sag.
Tests marked "Was FAILS" showed a defect; all are fixed.
"""

from __future__ import annotations

import threading
import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, IoOutput, MachineSetup
from djr_a6_autotune.service import AutotuneService, ServiceError

IF = "sim://a6x4?io=3&power=1"
ZPOS = 5  # gravity-loaded simulated drive


def setup_with(z_brake=True, x_brake=None, release=60, engage=60, power=((1, 0),)) -> MachineSetup:
    z_kw = {}
    if z_brake:
        z_kw = dict(brake_output=IoOutput(1, 1, "Z brake"), brake_release_ms=release, brake_engage_ms=engage)
    x_kw = {}
    if x_brake is not None:
        x_kw = dict(brake_output=IoOutput(*x_brake, "X brake"), brake_release_ms=release, brake_engage_ms=engage)
    return MachineSetup(
        name="breakit",
        interface=IF,
        axes=[AxisSetup("X", 3, **x_kw), AxisSetup("Z", ZPOS, vertical=True, **z_kw)],
        power_outputs=[IoOutput(p, b, "contactor") for p, b in power],
    )


@pytest.fixture
def make_svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    made = []

    def _make():
        s = AutotuneService(
            bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
            home=str(tmp_path / f"home{len(made)}"),
            engine_overrides={"settle_hold_s": 0.02},
            disable_settle_s=0.0,
        )
        made.append(s)
        return s

    yield _make
    for s in made:
        s.close()


def ax(svc, name):
    return next(a for a in svc.status()["axes"] if a["name"] == name)


def out_on(svc, pos, bit):
    return next(m for m in svc.io_list() if m["position"] == pos)["outputs"][bit]["on"]


def wait(cond, timeout=3.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return True
        time.sleep(0.01)
    return cond()


class Sampler:
    """Samples the core snapshot at high rate: brake output on while the drive is not enabled."""

    def __init__(self, bus, slave, pos=1, bit=1):
        self.bus, self.slave, self.pos, self.bit = bus, slave, pos, bit
        self.bad = 0
        self.samples = 0
        self.power_off = 0
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            try:
                snap = self.bus.snapshot()
                ex = self.bus.snapshot_extra()
            except Exception:  # noqa: BLE001 - closed
                return
            a = next((x for x in snap.axes if x.position == self.slave), None)
            io = next((m for m in ex.get("io") or [] if m["position"] == self.pos), None)
            if a is None or io is None:  # bus closing
                return
            out = bool(io["outputs"] >> self.bit & 1)
            if out and not a.enabled:
                self.bad += 1
            if not io["outputs"] & 1:
                self.power_off += 1
            self.samples += 1
            time.sleep(0.0005)

    def __enter__(self):
        self._th.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._th.join()


def test_stop_during_jog_braked_z_holds_and_brake_closes(make_svc):
    svc = make_svc()
    svc.connect(setup_with())
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])
    with Sampler(svc._bus, ZPOS) as s:
        svc.jog("Z", 2.0, 5.0)
        time.sleep(0.15)
        svc.stop()
        z_after = ax(svc, "Z")["pos"]
        time.sleep(0.5)
    st = ax(svc, "Z")
    assert not st["enabled"] and not st["brake_released"]
    assert not out_on(svc, 1, 1)
    assert abs(st["pos"] - z_after) < 0.01, (z_after, st["pos"])  # the brake holds the gravity load
    assert s.bad == 0 and s.power_off == 0


def test_disconnect_while_armed_then_reconnect(make_svc):
    svc = make_svc()
    for _ in range(3):
        svc.connect(setup_with())
        svc.arm("Z")
        svc.arm("X")
        assert wait(lambda: ax(svc, "Z")["brake_released"])
        svc.io_set(1, 3, True)
        svc.disconnect()
        assert len(svc.scan(IF, [])) == 3  # drive power off again
    svc.connect(setup_with())
    assert not out_on(svc, 1, 3), "a user output survived a disconnect"
    assert not out_on(svc, 1, 1)
    assert out_on(svc, 1, 0)


# Was FAILS (fixed after review): after a comms loss latches a stop, the brake output opens again by itself (and Z reports enabled) without clear_stop or arm
def test_comms_loss_keeps_the_brake_closed(make_svc):
    svc = make_svc()
    svc.connect(setup_with())
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])
    svc._bus.sim_drop_frames(20)
    assert wait(lambda: svc._bus.snapshot().stop_latched)
    time.sleep(0.5)
    assert svc._bus.snapshot().stop_latched
    assert not ax(svc, "Z")["brake_released"], "brake open again while the comms stop is still latched"
    assert not out_on(svc, 1, 1)


def test_reconnect_after_comms_loss(make_svc):
    svc = make_svc()
    svc.connect(setup_with())
    svc.arm("Z")
    svc._bus.sim_drop_frames(20)
    assert wait(lambda: svc._bus.snapshot().stop_latched)
    svc.stop()
    svc.disconnect()
    svc.connect(setup_with())
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])
    svc.jog("Z", 0.3, 5.0)
    assert wait(lambda: abs(ax(svc, "Z")["pos"] - 0.3) < 0.01)


def test_fault_on_braked_z_closes_brake_at_once(make_svc):
    svc = make_svc()
    svc.connect(setup_with(engage=500))
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])
    with Sampler(svc._bus, ZPOS) as s:
        svc._bus.sim_set_param(ZPOS, "fault", 1)
        assert wait(lambda: not out_on(svc, 1, 1), timeout=0.2)
        time.sleep(0.2)
    assert s.bad <= 2, s.bad  # a sample or two of the fault's own propagation


def test_brake_on_a_non_vertical_axis(make_svc):
    svc = make_svc()
    svc.connect(setup_with(z_brake=False, x_brake=(1, 2)))
    assert not out_on(svc, 1, 2)
    svc.arm("X")
    assert wait(lambda: out_on(svc, 1, 2))
    assert ax(svc, "X")["brake_released"]
    svc.stop()
    assert not out_on(svc, 1, 2)
    assert not ax(svc, "X")["enabled"]


def test_two_brakes_same_module_stop(make_svc):
    svc = make_svc()
    svc.connect(setup_with(x_brake=(1, 2)))
    svc.arm("X")
    svc.arm("Z")
    assert wait(lambda: out_on(svc, 1, 1) and out_on(svc, 1, 2))
    svc.io_set(1, 3, True)
    svc.stop()
    m = next(m for m in svc.io_list() if m["position"] == 1)
    # Both brakes closed, drive power on; since review round 2 a latched stop
    # also switches spare outputs off (they stay off after the stop is cleared).
    assert wait(lambda: [o["on"] for o in next(m for m in svc.io_list() if m["position"] == 1)["outputs"]]
                == [True, False, False, False])


def test_user_io_set_on_brake_and_power_bits_refused(make_svc):
    svc = make_svc()
    svc.connect(setup_with(x_brake=(1, 2)))
    for pos, bit, on in ((1, 0, False), (1, 0, True), (1, 1, True), (1, 2, True), (1, 1, False),
                         (0, 0, True), (2, 0, True), (1, 4, True), (1, -1, True), (99, 0, True)):
        with pytest.raises(ServiceError):
            svc.io_set(pos, bit, on)
    assert not out_on(svc, 1, 1) and not out_on(svc, 1, 2) and out_on(svc, 1, 0)


def test_concurrent_service_io_set(make_svc):
    svc = make_svc()
    svc.connect(setup_with(z_brake=False))
    errs = []

    def go(bit):
        try:
            for i in range(200):
                svc.io_set(1, bit, i % 2 == 0)
            svc.io_set(1, bit, True)
        except Exception as exc:  # noqa: BLE001
            errs.append(exc)

    ths = [threading.Thread(target=go, args=(b,)) for b in (1, 2, 3)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    assert not errs
    assert wait(lambda: all(out_on(svc, 1, b) for b in (0, 1, 2, 3)))


def test_bad_brake_module_fails_connect_cleanly(make_svc):
    svc = make_svc()
    s = setup_with()
    s.axes[1].brake_output = IoOutput(2, 0, "on an input module")
    with pytest.raises(RuntimeError, match="has 0 outputs"):  # RtBusError: a 409 in the server
        svc.connect(s)
    assert not svc.status().get("connected", False)
    svc.connect(setup_with())
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])


def test_wrong_power_output_fails_then_right_one_works(make_svc):
    svc = make_svc()
    with pytest.raises(RuntimeError, match="no more slaves appeared"):
        svc.connect(setup_with(power=((1, 2),)))
    svc.connect(setup_with())
    svc.arm("X")


def test_disconnect_while_jogging_braked_z(make_svc):
    svc = make_svc()
    svc.connect(setup_with())
    svc.arm("Z")
    assert wait(lambda: ax(svc, "Z")["brake_released"])
    bus = svc._bus
    with Sampler(bus, ZPOS) as s:
        svc.jog("Z", 3.0, 5.0)
        time.sleep(0.1)
        svc.disconnect()
    assert s.bad == 0


# Was FAILS (fixed after review): sim only: a scan while connected (service passes no power outputs) lists only the modules, the powered drives of the open bus are missing
def test_scan_while_connected_does_not_touch_power(make_svc):
    svc = make_svc()
    svc.connect(setup_with())
    rows = svc.scan(IF, [])
    assert len(rows) == 7
    assert out_on(svc, 1, 0)
    svc.arm("Z")
