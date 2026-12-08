"""The whole one-click campaign on the C simulator, whose drive model has a
real position loop, speed loop and speed feedforward path.

The simulated drive starts like a factory A6: speed feedforward off. The
point of these tests is the reason the speed feedforward phase runs first:
with the velocity lag v/Kp in the way, a change of speed loop gain does not
show in the following error, and the ladder gives up at once.
"""

from __future__ import annotations

import pytest
from rt_helpers import a6_config, wr16

from djr_a6_autotune.contracts import AxisSetup
from djr_a6_autotune.drives import a6ec
from djr_a6_autotune.engine import OneClickTuner, StandaloneTuneIO, config_for_axis


def _tune(bus, **options):
    bus.enable(0)
    axis = AxisSetup(name="X", slave=0)
    opts = {"settle_hold_s": 0.05}
    opts.update(options)
    cfg, ignored = config_for_axis(axis, "balanced", False, opts)
    assert not ignored
    origin = next(a.cmd_counts for a in bus.snapshot().axes if a.position == 0)
    io = StandaloneTuneIO(
        bus, axis, a6ec.PROFILE, origin, cfg, backup_fn=lambda label, notes: label, disable_settle_s=0.0
    )
    engine = OneClickTuner(cfg, io)
    return engine, engine.run()


def test_factory_drive_gets_speed_feedforward_and_then_real_gains(make_bus):
    bus = make_bus(n=1)
    engine, result = _tune(bus)
    assert result.status == "improved", result.reason
    final = result.final_values
    assert final["speed_ff_source"] == 1.0
    assert final["speed_ff_pct"] == pytest.approx(100.0, abs=5.0)
    assert final["speed_gain_hz"] > 3 * result.baseline_values["speed_gain_hz"]
    assert result.improvement_pct > 95
    # tracking: the lag v/Kp is gone, and the axis does not run past the target
    base, after = result.baseline_metrics, result.final_metrics
    v = engine.cfg.stimulus.feed / 60.0
    assert base["cruise_lag"] == pytest.approx(v / result.baseline_values["pos_gain_rad_s"], rel=0.1)
    assert abs(after["cruise_lag"]) < 0.01 * base["cruise_lag"]
    assert after["overshoot"] <= engine._sff_overshoot_limit
    # the first pass was allowed to overshoot while the loops were soft, the trim was not
    starts = [e["message"] for e in engine.journal.events if e["kind"] == "start" and "speed FF" in e["message"]]
    assert len(starts) == 2 and "first pass" in starts[0] and "trim" in starts[1]


def test_without_the_phase_the_speed_ladder_cannot_see_the_loop(make_bus):
    bus = make_bus(n=1)
    engine, result = _tune(bus, speed_ff_enabled=False)
    final = result.final_values
    assert final["speed_ff_source"] == 0.0 and final["speed_ff_pct"] == 0.0
    assert final["speed_gain_hz"] == result.baseline_values["speed_gain_hz"]
    assert sum(e["kind"] == "stall" and e["phase"] == "speed" for e in engine.journal.events) == 2
    assert result.improvement_pct < 60


def test_drive_that_already_has_it_keeps_it(make_bus):
    """The mill's case: speed feedforward at 100 % before the run."""
    bus = make_bus(n=1)
    wr16(bus, 0, 0x2001, 0x14, 1)
    wr16(bus, 0, 0x2001, 0x15, 1000)
    engine, result = _tune(bus, speed_ff_filter_tune=False)
    assert result.status == "improved", result.reason
    assert result.final_values["speed_ff_pct"] == 100.0
    assert not [e for e in engine.journal.events if e["kind"] == "measurement" and e["message"].startswith("sff_")]
