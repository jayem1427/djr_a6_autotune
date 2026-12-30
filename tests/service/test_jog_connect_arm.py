"""Slow jog by default (issue #1), connect that cannot wipe the setup (issue #2),
and the torque-noise check after arming (issue #6), on the FakeBus."""

from __future__ import annotations

import json

import numpy as np
import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.contracts import AxisSetup, Capture, MachineSetup, TuneRequest
from djr_a6_autotune.service import (
    ARM_NOISE_LIMIT_PCT,
    JOG_DEFAULT_SPEED,
    JOG_MAX_FRACTION,
    ServiceError,
)


@pytest.fixture
def jog_speeds(monkeypatch):
    """Record the speed (axis units per second) every jog is planned with."""
    seen = []
    real = service_mod.scurve_move

    def spy(start, end, v, a, j, dt):
        seen.append(v)
        return real(start, end, v, a, j, dt)

    monkeypatch.setattr(service_mod, "scurve_move", spy)
    return seen


def test_jog_is_slow_unless_a_speed_is_given(harness, jog_speeds):
    h = harness().connect()
    h.svc.arm("X")
    cpu = h.setup.axes[0].counts_per_unit
    h.svc.jog("X", 0.5)
    assert h.svc.wait_idle(10.0)
    assert jog_speeds[-1] / cpu == pytest.approx(JOG_DEFAULT_SPEED)
    assert JOG_DEFAULT_SPEED == 2.0  # not 10 % of the 100 mm/s maximum


def test_jog_speed_is_capped_well_below_the_axis_maximum(harness, jog_speeds):
    h = harness().connect()
    h.svc.arm("X")
    axis = h.setup.axes[0]
    h.svc.jog("X", 1.0, speed=axis.max_vel)  # asks for the maximum
    assert h.svc.wait_idle(10.0)
    assert jog_speeds[-1] / axis.counts_per_unit == pytest.approx(JOG_MAX_FRACTION * axis.max_vel)
    h.svc.jog("X", 1.0, speed=5.0)  # under the cap: taken as given
    assert h.svc.wait_idle(10.0)
    assert jog_speeds[-1] / axis.counts_per_unit == pytest.approx(5.0)


def test_default_jog_speed_respects_a_slow_axis(harness, jog_speeds):
    setup = MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0, max_vel=4.0)])
    h = harness(setup).connect()
    h.svc.arm("X")
    h.svc.jog("X", 0.2)
    assert h.svc.wait_idle(10.0)
    assert jog_speeds[-1] / setup.axes[0].counts_per_unit == pytest.approx(1.0)  # 25 % of 4


def test_jog_refusals_are_unchanged(harness):
    h = harness().connect()
    with pytest.raises(ServiceError, match="not armed"):
        h.svc.jog("X", 0.1)
    h.svc.arm("X")
    with pytest.raises(ServiceError, match="outside the jog range"):
        h.svc.jog("X", 500.5)
    h.svc.stop()
    with pytest.raises(ServiceError):
        h.svc.jog("X", 0.1)  # stop latched and the drive is off


def test_default_is_the_conservative_ceiling():
    from djr_a6_autotune.service import speed_ceiling
    assert speed_ceiling(TuneRequest(axes=["X"])) == 120.0


# ----------------------------------------------------------------- connect


def _saved(h):
    with open(h.svc._setup_file("sim://a6x4"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def test_connect_with_only_an_interface_uses_the_saved_setup(harness):
    h = harness().connect()
    h.svc.disconnect()
    h.svc.connect({"interface": "sim://a6x4"})
    assert [a["name"] for a in h.svc.status()["axes"]] == ["X", "Y"]
    assert [a["name"] for a in _saved(h)["axes"]] == ["X", "Y"]


def test_connect_never_saves_a_setup_without_axes(harness):
    h = harness().connect()
    h.svc.disconnect()
    for body in ({"interface": "sim://a6x4", "name": "oops"}, {"name": "oops"}, MachineSetup(interface="sim://a6x4")):
        with pytest.raises(ServiceError, match="no axes"):
            h.svc.connect(body)
        assert [a["name"] for a in _saved(h)["axes"]] == ["X", "Y"], "the saved setup was replaced"
        assert not h.svc.status()["connected"]
    with pytest.raises(ValueError):
        h.svc.connect({"interface": ""})


# ----------------------------------------------------- check after arming


def _noisy_capture(bus, slave, sigma_raw):
    real = bus.capture

    def capture(seconds, slaves=None):
        cap = real(seconds, slaves)
        rng = np.random.default_rng(1)
        cap.torque[slave] = cap.torque[slave] + rng.normal(0.0, sigma_raw, cap.torque[slave].size)
        return cap

    bus.capture = capture


def test_quiet_drive_arms_and_the_check_is_short(harness):
    h = harness().connect()
    h.svc.arm("X")
    assert h.axis("X")["armed"] and h.axis("X")["enabled"]
    assert service_mod.ARM_NOISE_WATCH_S <= 0.5


def test_screaming_drive_is_switched_off_again(harness):
    h = harness().connect()
    _noisy_capture(h.bus, 0, 300.0)  # 30 % of rated torque, white
    with pytest.raises(ServiceError, match="noisy at standstill.*switched off"):
        h.svc.arm("X")
    x = h.axis("X")
    assert not x["armed"] and not x["enabled"]
    assert "torque noise" in x["error"]
    assert any(e["level"] == "error" and "noisy at standstill" in e["message"] for e in h.of("log"))
    # below the limit, or with the check off for this call, it arms
    h.svc.arm("X", noise_limit_pct=0)
    assert h.axis("X")["armed"]
    h.svc.disarm("X")
    h.svc.arm("X", noise_limit_pct=80.0)
    assert h.axis("X")["armed"]
    assert ARM_NOISE_LIMIT_PCT == 10.0


def test_noisy_vertical_axis_is_warned_about_and_left_holding(harness):
    setup = MachineSetup(interface="sim://a6x4", axes=[AxisSetup("Z", 0, vertical=True)])
    h = harness(setup).connect()
    _noisy_capture(h.bus, 0, 300.0)
    h.svc.arm("Z")
    z = h.axis("Z")
    assert z["armed"] and z["enabled"]
    assert any(e["level"] == "error" and "vertical" in e["message"] for e in h.of("log"))


def test_a_failed_noise_capture_does_not_block_arming(harness):
    h = harness().connect()

    def broken(seconds, slaves=None):
        raise RuntimeError("no capture")

    h.bus.capture = broken
    h.svc.arm("X")
    assert h.axis("X")["armed"]
    assert any("could not check the torque noise" in e["message"] for e in h.of("log"))


def test_no_check_while_a_stop_is_latched(harness):
    h = harness().connect()
    h.svc.stop()
    calls = []
    real = h.bus.capture
    h.bus.capture = lambda *a, **k: calls.append(1) or real(*a, **k)
    with pytest.raises(ServiceError, match="stop is latched"):
        h.svc.arm("X")
    assert not calls


def test_stop_jog_ramps_down_and_leaves_the_drive_on(harness):
    h = harness(time_scale=1.0).connect()
    h.svc.arm("X")
    h.svc.jog("X", 5.0, 1.0)
    h.svc.stop_jog("X")
    assert h.svc.wait_idle(3.0)
    st = h.svc.status()
    x = next(a for a in st["axes"] if a["name"] == "X")
    assert x["armed"] and x["pos"] < 4.0 and not st["bus"]["stop_latched"]
