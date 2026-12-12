"""The check after arming on the C simulator: gains far too high make the
simulated drive oscillate at standstill, and arm switches it off again."""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune.bus import rt
from djr_a6_autotune.service import AutotuneService, ServiceError, default_sim_setup


@pytest.fixture
def svc(tmp_path):
    s = AutotuneService(
        bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
        home=str(tmp_path), force_sim=True, disable_settle_s=0.0,
    )
    s.connect(default_sim_setup())
    yield s
    s.close()


def _x(svc):
    return next(a for a in svc.status()["axes"] if a["name"] == "X")


def test_quiet_drive_arms_as_before(svc):
    t0 = time.monotonic()
    svc.arm("X")
    assert time.monotonic() - t0 < 2.0
    assert _x(svc)["armed"] and _x(svc)["enabled"]


def test_drive_that_oscillates_at_enable_is_switched_off(svc):
    out = svc.write_params("X", {"speed_gain_hz": 2000.0})
    assert not out["failed"]
    with pytest.raises(ServiceError, match="noisy at standstill"):
        svc.arm("X")
    x = _x(svc)
    assert not x["armed"] and not x["enabled"]
    # the old gains back (drive off), and it arms again
    svc.restore_backup("X", out["backup_id"])
    svc.arm("X")
    assert _x(svc)["armed"] and _x(svc)["enabled"]
