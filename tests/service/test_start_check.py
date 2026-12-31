"""Safe start point before the first arm (issue #6)."""

import pytest

from djr_a6_autotune.service import ServiceError


def test_gains_outside_the_critical_limits_are_named(harness):
    h = harness().connect()
    roles = h.svc._rt["X"].profile.tuning.as_dict()
    h.svc.write_params("X", {roles["speed_gain_hz"]: 50.0, roles["pos_gain_rad_s"]: 400.0,
                             roles["integral_ms"]: 2.0, roles["torque_filter_hz"]: 1000.0})
    info = h.svc.start_check("X")
    assert not info["ok"]
    text = " ".join(info["findings"])
    assert "position gain 400" in text and "integral time 2" in text


def test_sane_gains_pass_and_the_factory_start_is_written_only_with_the_drive_off(harness):
    h = harness().connect()
    roles = h.svc._rt["X"].profile.tuning.as_dict()
    h.svc.write_params("X", {roles["speed_gain_hz"]: 40.0, roles["pos_gain_rad_s"]: 60.0,
                             roles["integral_ms"]: 10.0, roles["torque_filter_hz"]: 300.0})
    info = h.svc.start_check("X")
    assert info["ok"], info["findings"]
    h.svc.arm("X")
    with pytest.raises(ServiceError, match="disarm"):
        h.svc.write_factory_start("X")
    h.svc.disarm("X")
    out = h.svc.write_factory_start("X")
    assert out["backup_id"], "the old gains are kept in a backup"
    now = h.svc.read_params("X")["params"]
    for key, value in info["factory"].items():
        assert now[key] == pytest.approx(value, rel=1e-3)
    assert h.svc.start_check("X")["ok"]
