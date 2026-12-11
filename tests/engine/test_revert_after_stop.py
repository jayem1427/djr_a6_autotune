"""A stop that lands while a drive is off for a gain write.

Every gain write on the A6 switches the drive off, writes, and switches it on
again. If a stop latches in between, the values are on the drive but the
enable fails. Seen on the mill's Y axis (2026-12-09): the gain written in
that step was left out of the revert. The run must put every gain back.
"""

from __future__ import annotations

from djr_a6_autotune.bus.fake import BusError
from djr_a6_autotune.drives import a6ec

GAINS = ("speed_gain_hz", "pos_gain_rad_s", "integral_ms", "torque_filter_hz", "speed_ff_pct", "speed_ff_filter_hz")


def _gains(r):
    roles = a6ec.PROFILE.tuning.as_dict()
    return {g: r.gain("X", roles[g]) for g in GAINS if roles.get(g)}


def _index(role):
    roles = a6ec.PROFILE.tuning.as_dict()
    return a6ec.PROFILE.param_by_key[roles[role]].index, a6ec.PROFILE.param_by_key[roles[role]].sub


def test_stop_during_reenable_reverts_the_gain_just_written(rig):
    r = rig("X")
    before = _gains(r)
    idx, sub = _index("speed_gain_hz")
    engine = r.engine("X", options={"speed_ff_enabled": False})
    real_enable, latched = r.bus.enable, []

    def enable(slave):
        wrote = [w for w in r.bus.sdo_write_log if (w[1], w[2]) == (idx, sub)]
        if latched or wrote:
            latched.append(1)
            r.bus.stop_all("user stop")
            raise BusError("stop latched: user stop")
        real_enable(slave)

    r.bus.enable = enable
    result = engine.run()
    assert latched, "the test never reached a speed gain write"
    assert result.status == "failed"
    assert _gains(r) == before
    kinds = [e["kind"] for e in engine.journal.events]
    assert "revert-ok" in kinds and "CRITICAL" not in kinds
    assert not r.bus.snapshot().axes[0].enabled  # the revert did not switch the drive back on


def test_a_revert_that_cannot_write_still_screams(rig):
    r = rig("X")
    idx, sub = _index("speed_gain_hz")
    engine = r.engine("X", options={"speed_ff_enabled": False})
    real_write, armed = r.bus.sdo_write, []

    def sdo_write(slave, index, s, data):
        if (index, s) == (idx, sub):
            if armed:
                raise BusError("SDO abort")
            armed.append(1)
            real_write(slave, index, s, data)
            raise BusError("mailbox timeout")  # written, then the reply was lost
        real_write(slave, index, s, data)

    r.bus.sdo_write = sdo_write
    result = engine.run()
    assert result.status == "failed"
    kinds = [e["kind"] for e in engine.journal.events]
    assert "CRITICAL" in kinds
