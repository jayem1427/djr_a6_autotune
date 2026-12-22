"""Speed feedforward phase, on the Python stand-in bus.

``FakePlant.speed_ff_ideal_pct`` switches on an honest position loop: with
feedforward off the axis trails by speed / Kp, at the ideal percentage the
lag is gone, above it the axis leads and ends each move past the target.
"""

from __future__ import annotations

import numpy as np
import pytest

from djr_a6_autotune.bus.fake import FakePlant
from djr_a6_autotune.engine.tracking import tracking_metrics

SRC, PCT, FILT = (0x2001, 0x14), (0x2001, 0x15), (0x2001, 0x16)


def kinds(engine, phase=None):
    return [e["kind"] for e in engine.journal.events if phase is None or e["phase"] == phase]


def preset(r, source, pct, slave=0):
    r.bus.set_raw(slave, *SRC, source)
    r.bus.set_raw(slave, *PCT, int(round(pct * 10)))


def test_switched_on_and_taken_to_zero_lag(rig):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    progress = []
    engine = r.engine("X", progress=lambda phase, *_: progress.append(phase))
    result = engine.run()
    assert result.status == "improved", result.reason
    assert r.bus.raw(0, *SRC) == 1
    assert r.gain("X", "speed_ff_pct") == pytest.approx(100.0, abs=3.0)
    assert result.final_values["speed_ff_pct"] == pytest.approx(r.gain("X", "speed_ff_pct"))
    assert result.baseline_values["speed_ff_source"] == 0.0
    # the lag is what the model says before, and gone after
    v = engine.cfg.stimulus.feed / 60.0
    assert result.baseline_metrics["cruise_lag"] == pytest.approx(v / 30.0, rel=0.15)
    assert abs(result.final_metrics["cruise_lag"]) < 0.05 * result.baseline_metrics["cruise_lag"]
    assert result.final_metrics["overshoot"] <= engine._sff_overshoot_limit
    # first pass before the ladders; switched on at 0 % so the switch changes nothing
    seen = list(dict.fromkeys(progress))
    assert seen.index("speed_ff") < seen.index("speed")
    writes = [(w[2], w[3]) for w in r.bus.sdo_write_log if w[1] == 0x2001 and w[2] in (0x14, 0x15)]
    assert writes[:2] == [(0x15, 0), (0x14, 1)] or writes[:2] == [(0x14, 1), (0x15, 0)]
    assert "switch-on" in kinds(engine, "speed_ff")
    # the gain ladders still did their work once the lag was out of the way
    assert r.gain("X", "speed_gain_hz") > 60


def test_feedforward_that_overshoots_is_refused(rig):
    """The plant needs 80 %: anything above runs past the target and is not kept."""
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=80.0)})
    engine = r.engine("X")
    result = engine.run()
    assert result.status == "improved", result.reason
    assert r.gain("X", "speed_ff_pct") == pytest.approx(80.0, abs=4.0)
    assert result.final_metrics["overshoot"] <= engine._sff_overshoot_limit


def test_too_much_feedforward_comes_down(rig):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    preset(r, 1, 130.0)
    engine = r.engine("X")
    result = engine.run()
    assert result.baseline_metrics["cruise_lag"] < 0  # leading
    assert r.gain("X", "speed_ff_pct") == pytest.approx(100.0, abs=3.0)
    assert result.final_metrics["overshoot"] < result.baseline_metrics["overshoot"]


def test_nothing_gained_switches_it_off_again(rig):
    """Default stand-in plant: feedforward has no effect, so none is kept."""
    r = rig("X")
    engine = r.engine("X")
    result = engine.run()
    assert result.status == "improved"
    assert r.bus.raw(0, *SRC) == 0 and r.bus.raw(0, *PCT) == 0
    assert result.final_values["speed_ff_source"] == 0.0
    assert "switch-off" in kinds(engine, "speed_ff")
    assert "feedforward" not in {e["phase"] for e in engine.journal.events if e["kind"] == "switch-on"}


@pytest.mark.parametrize(
    "options",
    [{"speed_ff_enabled": False}, {"speed_ff_switch_on": False}, {"no_ff": True}],
)
def test_left_alone_when_asked(rig, options):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    engine = r.engine("X", options=options)
    engine.run()
    assert not [w for w in r.bus.sdo_write_log if w[1] == 0x2001 and w[2] in (0x14, 0x15, 0x16)]
    assert r.bus.raw(0, *SRC) == 0


def test_switch_on_false_still_adjusts_one_that_is_on(rig):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    preset(r, 1, 50.0)
    engine = r.engine("X", options={"speed_ff_switch_on": False})
    engine.run()
    assert r.gain("X", "speed_ff_pct") == pytest.approx(100.0, abs=3.0)


def test_cancel_puts_the_switch_back(rig):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    engine = None

    def progress(phase, *_):
        if phase == "speed":  # the first pass has finished: feedforward is on by now
            assert r.bus.raw(0, *SRC) == 1
            engine.cancel()

    engine = r.engine("X", progress=progress)
    result = engine.run()
    assert result.status == "cancelled"
    assert r.bus.raw(0, *SRC) == 0 and r.bus.raw(0, *PCT) == 0 and r.bus.raw(0, *FILT) == 318
    assert result.final_values == result.baseline_values


def test_test_speed_is_lowered_when_the_lag_would_trip_the_abort(rig):
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    engine = r.engine("X")
    before = engine.cfg.stimulus.feed
    result = engine.run()
    after = engine.cfg.stimulus.feed
    assert after < before
    # speed / Kp at the lowered speed = lag_feed_ratio x the abort limit
    assert after / 60.0 / 30.0 == pytest.approx(engine.cfg.lag_feed_ratio * 0.8, rel=0.01)
    assert result.baseline_metrics["ferr_peak"] < 0.8
    assert any(e["kind"] == "stimulus" and "lowered" in e["message"] for e in engine.journal.events)
    # not when feedforward already covers the lag
    r2 = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    preset(r2, 1, 100.0)
    engine2 = r2.engine("X")
    engine2.run()
    assert engine2.cfg.stimulus.feed == before


def test_tracking_metrics_on_a_known_move():
    fs, v, kp = 1000.0, 20.0, 40.0
    t = np.arange(0, 1.0, 1 / fs)
    vel = np.concatenate([np.clip(t * 200, 0, v)[:500], np.clip((1.0 - t[500:]) * 200 - 80, 0, v)])
    cmd = np.concatenate([np.cumsum(vel) / fs, np.full(400, np.sum(vel) / fs)])
    vel_full = np.gradient(cmd) * fs
    # trails by v/Kp while moving, then sits 0.004 past the target for a while
    err = vel_full / kp
    err[650:750] -= 0.004  # the command stops at sample 600
    m = tracking_metrics(cmd, err, fs)
    assert m.v_cruise == pytest.approx(v, rel=0.01)
    assert m.cruise_lag == pytest.approx(v / kp, rel=0.01)
    assert m.overshoot == pytest.approx(0.004, rel=0.05)
    assert m.legs == 1
    assert m.lag_per_speed == pytest.approx(1 / kp, rel=0.02)
    # reversed direction: same numbers, the sign convention follows the move
    r = tracking_metrics(-cmd, -err, fs)
    assert r.cruise_lag == pytest.approx(m.cruise_lag) and r.overshoot == pytest.approx(m.overshoot)
    assert tracking_metrics(np.zeros(100), np.zeros(100), fs) is None


def test_integral_floor_follows_the_speed_gain_when_asked(rig):
    r = rig("X")
    r.engine("X", options={"integral_floor_k": 4.0}).run()
    fv, ti = r.gain("X", "speed_gain_hz"), r.gain("X", "integral_ms")
    assert ti >= 4000.0 / (2 * np.pi * fv) - 0.01
    r2 = rig("X")
    r2.engine("X").run()
    assert r2.gain("X", "integral_ms") < ti  # the fixed floor goes lower


def test_variants_are_offered_for_compare(rig):
    from djr_a6_autotune.engine.algorithms import available, factory_for

    ids = [a["id"] for a in available()]
    assert ids[0] == "ladder" and {"ladder_no_speed_ff", "ladder_vendor_integral"} <= set(ids)
    r = rig("X", plants={0: FakePlant(speed_ff_ideal_pct=100.0)})
    engine = r.engine("X")
    plain = factory_for("ladder_no_speed_ff")(engine.cfg, r.io("X", engine.cfg))
    plain.run()
    assert r.bus.raw(0, *SRC) == 0


def _m(move_score, rest_noise, overshoot=0.0):
    from djr_a6_autotune.engine.tracking import TrackingMetrics
    from djr_a6_autotune.engine.tuner import Measurement

    tr = TrackingMetrics(v_cruise=40.0, cruise_lag=0.001, move_rms=move_score / 3, move_peak=move_score / 3,
                         move_score=move_score, overshoot=overshoot, legs=2)
    return Measurement("sff", 100, 0.0, 0.0, move_score, False, "", False, "", None, None,
                       tracking=tr, rest_noise_pct=rest_noise)


def test_a_feedforward_step_that_makes_the_axis_loud_at_rest_is_refused(rig):
    """Issue 2/5: a speed FF filter step that tracks better but hisses at rest is no gain."""
    r = rig("X")
    engine = r.engine("X")
    engine._rest_noise_ref = 0.3  # conservative-like gate: max(5 x 0.3, 1.5) = 1.5 %
    ref = _m(10.0, 0.3)
    verdict, text = engine._speed_ff_verdict(_m(5.0, 2.8), ref, allowed_overshoot=1.0)
    assert verdict == "loud", text
    assert "torque noise at rest" in text
    assert engine._speed_ff_verdict(_m(5.0, 0.6), ref, allowed_overshoot=1.0)[0] == "accept"


def test_feedforward_verdict_gives_the_score_change_with_its_sign(rig):
    """A higher score is worse and reads with a plus: the mill log once had it as -19.5%."""
    r = rig("X")
    engine = r.engine("X")
    verdict, text = engine._speed_ff_verdict(_m(11.95, None), _m(10.0, None), allowed_overshoot=1.0)
    assert verdict == "stall"
    assert "score while moving +19.5 %" in text
    verdict, text = engine._speed_ff_verdict(_m(8.0, None), _m(10.0, None), allowed_overshoot=1.0)
    assert verdict == "accept" and "score while moving -20.0 %" in text
