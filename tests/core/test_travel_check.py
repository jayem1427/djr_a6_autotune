"""The slow travel check before a tuning run, and what the tuner does when an
axis runs into something: it stops, changes nothing and does not try again.

Run on the C simulator with a hard stop (``wall_pos``) placed inside the
test stroke, which is what a travel window set past a real end stop looks
like.
"""

from __future__ import annotations

import struct

import pytest
from rt_helpers import a6_config, wr16

from djr_a6_autotune.contracts import AxisSetup
from djr_a6_autotune.drives import a6ec
from djr_a6_autotune.engine import OneClickTuner, StandaloneTuneIO, config_for_axis

GAINS = ((0x2001, 0x01), (0x2001, 0x02), (0x2001, 0x03), (0x2001, 0x14), (0x2001, 0x15))


def _drive_values(bus):
    out = {k: struct.unpack("<H", bus.sdo_read(0, k[0], k[1], 2))[0] for k in GAINS}
    out["6065"] = struct.unpack("<I", bus.sdo_read(0, 0x6065, 0, 4))[0]
    return out


def _engine(bus, dry_run=False, wall_at=None, **options):
    bus.enable(0)
    axis = AxisSetup(name="X", slave=0)
    opts = {"settle_hold_s": 0.05}
    opts.update(options)
    cfg, ignored = config_for_axis(axis, "balanced", dry_run, opts)
    assert not ignored
    origin = next(a.cmd_counts for a in bus.snapshot().axes if a.position == 0)
    if wall_at is not None:
        bus.sim_set_param(0, "wall_pos", origin + wall_at * axis.counts_per_unit)
    io = StandaloneTuneIO(
        bus, axis, a6ec.PROFILE, origin, cfg, backup_fn=lambda label, notes: label, disable_settle_s=0.0
    )
    return OneClickTuner(cfg, io), axis, origin


def _events(engine, phase, kind=None):
    return [e for e in engine.journal.events if e["phase"] == phase and (kind is None or e["kind"] == kind)]


def test_free_stroke_passes_the_travel_check_and_the_run_goes_on(make_bus):
    bus = make_bus(n=1)
    engine, axis, origin = _engine(bus, dry_run=True)
    result = engine.run()
    assert result.status == "dry_run", result.reason
    ok = _events(engine, "sweep", "ok")
    assert len(ok) == 1 and "passed" in ok[0]["message"]
    assert set(ok[0]["data"]["legs"]) == {"out", "back"}
    # back where it started, so every stimulus begins at the same place
    assert abs(next(a.cmd_counts for a in bus.snapshot().axes) - origin) <= 1.0


def test_wall_inside_the_stroke_stops_the_run_before_anything_is_written(make_bus):
    bus = make_bus(n=1)
    before = _drive_values(bus)
    engine, axis, origin = _engine(bus)
    stroke = engine.cfg.stimulus.stroke
    wall = 0.5 * stroke
    bus.sim_set_param(0, "wall_pos", origin + wall * axis.counts_per_unit)
    result = engine.run()

    assert result.status == "failed"
    assert "travel check stopped" in result.reason and "obstruction inside the test stroke" in result.reason
    assert "Nothing was changed" in result.reason
    assert engine._measure_count == 0  # not one fast move
    assert _drive_values(bus) == before  # gains and the 0x6065 window untouched
    stopped = _events(engine, "sweep", "stopped")[0]
    assert stopped["data"]["obstruction"] is True
    # found at creep speed: the command got less than 0.3 mm past the stop
    assert wall - 0.05 < stopped["data"]["stopped_at"] < wall + 0.3
    snap = bus.snapshot()
    assert snap.stop_latched and snap.stop_reason.startswith("obstruction")
    assert not snap.axes[0].enabled and not snap.axes[0].fault  # it let go


def test_a_tuned_drive_with_a_wall_is_caught_the_same_way(make_bus):
    bus = make_bus(n=1)
    wr16(bus, 0, 0x2001, 0x01, 1000)  # 100 rad/s
    wr16(bus, 0, 0x2001, 0x02, 1000)  # 100 Hz
    wr16(bus, 0, 0x2001, 0x14, 1)
    wr16(bus, 0, 0x2001, 0x15, 1000)  # speed FF 100 %
    engine, axis, origin = _engine(bus, wall_at=2.0)
    result = engine.run()
    assert result.status == "failed" and "obstruction inside the test stroke" in result.reason
    assert engine._measure_count == 0


def test_crash_during_a_fast_move_ends_the_run_and_is_not_retried(make_bus):
    """The travel check switched off (or something moved into the way after
    it): the first fast move hits the stop. That is one move, not a ladder
    of softer and softer gains into the same stop."""
    bus = make_bus(n=1)
    before = _drive_values(bus)
    engine, axis, origin = _engine(bus, sweep_enabled=False)
    wall = 0.5 * engine.cfg.stimulus.stroke
    bus.sim_set_param(0, "wall_pos", origin + wall * axis.counts_per_unit)
    result = engine.run()

    assert result.status == "failed"
    assert "obstruction" in result.reason and "end stops" in result.reason
    assert engine._measure_count == 1
    assert not [e for e in engine.journal.events if e["kind"] == "write" and e["phase"] not in ("error", "cancel", "finalize")]
    after = _drive_values(bus)
    assert after == before, (before, after)
    assert not bus.snapshot().axes[0].enabled


def test_sweep_settings(make_bus):
    bus = make_bus(n=1)
    engine, axis, origin = _engine(bus, dry_run=True, sweep_feed=120.0, sweep_ferr=0.2)
    engine.run()
    ok = _events(engine, "sweep", "ok")[0]
    assert ok["data"]["feed"] == 120.0 and ok["data"]["ferr_limit"] == pytest.approx(0.2)

    bus2 = make_bus(n=1)
    engine2, _, _ = _engine(bus2, dry_run=True, sweep_enabled=False)
    engine2.run()
    assert not _events(engine2, "sweep")
