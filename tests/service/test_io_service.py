"""Beckhoff-style I/O modules through the service (issue #31).

``sim://a6x2?io=3&power=1`` has an EK1100-like coupler (0), an EL2004-like
4-output terminal (1) and an EL1088-like 8-input terminal (2) ahead of two
drives (3, 4). With power=1 the drives answer only while output 0 of the
EL2004 is on: the machine's contactor.
"""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, IoOutput, MachineSetup
from djr_a6_autotune.service import (
    AutotuneService,
    BadRequest,
    ServiceError,
    setup_from_dict,
    setup_to_dict,
    validate_setup,
)

IF = "sim://a6x2?io=3&power=1"


def powered_setup(**z_kw) -> MachineSetup:
    return MachineSetup(
        name="beckhoff",
        interface=IF,
        axes=[AxisSetup("X", 3), AxisSetup("Z", 4, vertical=True, **z_kw)],
        power_outputs=[IoOutput(1, 0, "contactor")],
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


def z(svc):
    return next(a for a in svc.status()["axes"] if a["name"] == "Z")


def wait(cond, timeout=3.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return True
        time.sleep(0.01)
    return False


def test_scan_without_power_lists_only_the_modules(make_svc):
    rows = make_svc().scan(IF, [])
    assert [r["position"] for r in rows] == [0, 1, 2]
    assert not any(r["is_drive"] for r in rows)
    assert all(r["profile_id"] == "" for r in rows)


def test_scan_with_the_power_output_finds_the_drives(make_svc):
    rows = make_svc().scan(IF, [{"position": 1, "bit": 0}])
    assert [r["is_drive"] for r in rows] == [False, False, False, True, True]
    assert rows[3]["profile_id"]


def test_scan_uses_the_saved_power_outputs(make_svc):
    svc = make_svc()
    svc.put_setup(powered_setup())
    assert len(svc.scan(IF)) == 5


def test_connect_arm_jog_with_drive_power_and_brake(make_svc):
    svc = make_svc()
    svc.connect(powered_setup(brake_output=IoOutput(1, 1, "Z brake"), brake_release_ms=50, brake_engage_ms=50))
    io = svc.io_list()
    el2004 = next(m for m in io if m["position"] == 1)
    assert el2004["outputs"][0] == {"bit": 0, "on": True, "role": "drive power", "locked": True}
    assert el2004["outputs"][1]["role"] == "Z brake" and not el2004["outputs"][1]["on"]
    assert z(svc)["brake"] and not z(svc)["brake_released"]
    svc.arm("Z")
    assert wait(lambda: z(svc)["brake_released"])
    assert wait(lambda: next(m for m in svc.io_list() if m["position"] == 1)["outputs"][1]["on"])
    svc.jog("Z", 0.5, 5.0)
    assert wait(lambda: abs(z(svc)["pos"] - 0.5) < 0.01), z(svc)["pos"]
    # STOP switches a braked vertical axis off: the brake closes first.
    svc.stop()
    st = z(svc)
    assert not st["enabled"] and not st["brake_released"]
    assert not next(m for m in svc.io_list() if m["position"] == 1)["outputs"][1]["on"]


def test_user_outputs_switch_and_power_outputs_are_refused(make_svc):
    svc = make_svc()
    svc.connect(powered_setup())
    svc.io_set(1, 3, True)
    assert wait(lambda: next(m for m in svc.io_list() if m["position"] == 1)["outputs"][3]["on"])
    svc.io_set(1, 3, False)
    assert wait(lambda: not next(m for m in svc.io_list() if m["position"] == 1)["outputs"][3]["on"])
    with pytest.raises(ServiceError, match="not switched"):
        svc.io_set(1, 0, False)  # drive power
    with pytest.raises(ServiceError, match="not switched"):
        svc.io_set(3, 0, True)  # a drive, not an I/O module
    with pytest.raises(ServiceError, match="not switched"):
        svc.io_set(1, 7, True)  # EL2004 has 4 outputs
    with pytest.raises(BadRequest):
        svc.io_set(1, 2, 1)  # not a bool
    # the status carries the modules too
    assert any(m["position"] == 2 and len(m["inputs"]) == 8 for m in svc.status()["io"])


def test_io_needs_a_connection(make_svc):
    with pytest.raises(ServiceError, match="not connected"):
        make_svc().io_list()
    with pytest.raises(ServiceError, match="not connected"):
        make_svc().io_set(1, 2, True)


def test_connect_without_power_outputs_names_the_missing_drives(make_svc):
    setup = powered_setup()
    setup.power_outputs = []
    with pytest.raises(ServiceError, match="no drive at bus position 3"):
        make_svc().connect(setup)


def test_axis_on_an_io_module_is_refused(make_svc):
    setup = powered_setup()
    setup.axes[0].slave = 1
    with pytest.raises(BadRequest, match="on a drive, not on an I/O module"):
        validate_setup(setup)  # the power output would be on the axis' "drive"
    setup.power_outputs = []
    with pytest.raises(ServiceError, match="'EL2004 \\(simulated\\)', not a servo drive"):
        make_svc().connect(setup)


def test_disconnect_drops_drive_power_and_reconnect_works(make_svc):
    svc = make_svc()
    svc.connect(powered_setup())
    svc.disconnect()
    # Without power the drives are gone again.
    assert len(svc.scan(IF, [])) == 3
    svc.connect(powered_setup())
    svc.arm("X")
    svc.jog("X", 0.2, 5.0)


@pytest.mark.parametrize(
    "change, match",
    [
        (lambda s: s.power_outputs.append(IoOutput(1, 0)), "listed twice"),
        (lambda s: s.power_outputs.append(IoOutput(1, 40)), "output 0-31"),
        (lambda s: s.power_outputs.append(IoOutput(300, 0)), "position 0-255"),
        (lambda s: s.power_outputs.append(IoOutput(3, 0)), "on a drive"),
        (lambda s: setattr(s.axes[1], "brake_output", IoOutput(1, 0)), "also a drive power output"),
        (lambda s: setattr(s.axes[1], "brake_output", IoOutput(4, 0)), "on a drive"),
        (lambda s: (setattr(s.axes[0], "brake_output", IoOutput(1, 1)),
                    setattr(s.axes[1], "brake_output", IoOutput(1, 1))), "used by another axis"),
        (lambda s: (setattr(s.axes[1], "brake_output", IoOutput(1, 1)),
                    setattr(s.axes[1], "brake_engage_ms", 9000)), "0-5000 ms"),
    ],
)
def test_bad_outputs_are_refused(change, match):
    s = powered_setup()
    change(s)
    with pytest.raises(BadRequest, match=match):
        validate_setup(s)


def test_setup_round_trip_keeps_the_outputs():
    s = powered_setup(brake_output=IoOutput(1, 1, "Z brake"), brake_release_ms=120)
    back = setup_from_dict(setup_to_dict(s))
    assert back == s
    # short form [position, bit]
    short = setup_from_dict({"power_outputs": [[1, 0]], "axes": [{"name": "Z", "slave": 4, "brake_output": [1, 2]}]})
    assert short.power_outputs == [IoOutput(1, 0)] and short.axes[0].brake_output == IoOutput(1, 2)
    with pytest.raises(BadRequest):
        setup_from_dict({"power_outputs": ["x"]})


def test_fake_bus_refuses_power_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    from djr_a6_autotune.bus.fake import FakeBus

    svc = AutotuneService(bus_factory=lambda: FakeBus(), home=str(tmp_path / "h"), disable_settle_s=0.0)
    s = powered_setup()
    s.interface = "sim://a6x5"
    with pytest.raises(ServiceError, match="real-time core"):
        svc.connect(s)
    svc.close()
