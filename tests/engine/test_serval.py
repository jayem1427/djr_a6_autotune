"""The two ideas from dderg/serval (engine/serval.py), on synthetic signals."""

from __future__ import annotations

import math

import numpy as np
import pytest

from djr_a6_autotune.engine import serval


def test_psd_rule_flags_a_ring_and_passes_a_smooth_error():
    fs = 1000.0
    t = np.arange(4000) / fs
    smooth = 1e-4 * np.sin(2 * math.pi * 2.0 * t)  # error that follows the 2 Hz move
    ringing = smooth + 1e-3 * np.sin(2 * math.pi * 180.0 * t)
    ok = serval.psd_resonance(smooth, fs)
    bad = serval.psd_resonance(ringing, fs)
    assert not ok.detected
    assert bad.detected and abs(bad.peak_hz - 180.0) < 2.0 and bad.ratio >= 8.0


def test_inertia_fit_recovers_mass_friction_and_gravity():
    fs = 1000.0
    t = np.arange(3000) / fs
    pos = 5.0 * (1 - np.cos(2 * math.pi * 1.0 * t))  # mm
    v = np.gradient(pos, 1 / fs)
    a = np.gradient(v, 1 / fs)
    m, b, c, d = 0.004, 0.02, 1.5, 3.0
    torque = m * a + b * v + c * np.sign(v) + d
    ferr = np.zeros_like(pos)
    fit = serval.fit_inertia(pos, ferr, torque, fs)
    assert fit.torque_per_accel == pytest.approx(m, rel=0.03)
    assert fit.offset == pytest.approx(d, abs=0.2)
    # 13107.2 counts/mm, 131072 counts/rev: 10 mm per rev
    ratio = serval.inertia_ratio_pct(fit, 1.0, 4e-5, 13107.2, 131072.0)
    j = m / 100 * 1.0 / (2 * math.pi / 10.0)
    assert ratio == pytest.approx(100 * (j / 4e-5 - 1), rel=0.05)


def test_both_engines_are_bench_only():
    """Issue 3: neither may be picked for a run on a machine; the bench keeps them."""
    from djr_a6_autotune.engine.algorithms import available, factory_for

    ids = [a["id"] for a in available()]
    assert "serval_sweep" not in ids and "ladder_measured_inertia" not in ids
    assert ids[0] == "ladder"
    bench = [a["id"] for a in available(bench=True)]
    assert "serval_sweep" in bench and "ladder_measured_inertia" in bench
    for algo in ("serval_sweep", "ladder_measured_inertia"):
        with pytest.raises(ValueError, match="bench only"):
            factory_for(algo)
        assert callable(factory_for(algo, bench=True))


def _fit(m=0.05, accel_peak=1200.0, residual=0.5, condition=20.0):
    return serval.InertiaFit(m, 0.02, 1.5, 0.0, 400, residual, condition, accel_peak)


def test_a_sound_inertia_fit_is_accepted():
    assert serval.inertia_fit_problem(_fit(), 140.0, 100.0) == ""


@pytest.mark.parametrize(
    "fit,ratio,drive,word",
    [
        (_fit(m=-0.004), -149.0, 100.0, "falls with acceleration"),  # torque falls with acceleration
        (_fit(m=0.02), -49.0, 100.0, "cannot be"),             # the mill's Y: less than the bare rotor
        (_fit(m=0.0055, accel_peak=1200.0, residual=4.36), 60.0, 100.0, "poor"),  # the mill: 6.6 % against 4.36 %
        (_fit(m=0.001, accel_peak=1200.0, residual=0.05), 120.0, 100.0, "too gentle"),  # 1.2 % torque
        (_fit(m=0.02, residual=6.0), 120.0, 100.0, "poor"),    # 24 % against a 6 % residual
        (_fit(condition=5000.0), 120.0, 100.0, "friction"),
        (_fit(), 900.0, 100.0, "times away"),
        (_fit(), 0.0, 600.0, "times away"),
        (_fit(m=float("nan")), 100.0, 100.0, "not a number"),
    ],
)
def test_an_impossible_or_weak_inertia_fit_is_refused(fit, ratio, drive, word):
    assert word in serval.inertia_fit_problem(fit, ratio, drive)


def test_a_negative_fit_gives_a_negative_ratio_not_its_mirror():
    """The sign used to be dropped, which turned an impossible fit into a plausible one."""
    assert serval.inertia_ratio_pct(_fit(m=-0.05), 1.27, 4e-5, 13107.2, 131072.0) < -100.0


def test_the_engine_writes_nothing_from_a_fit_like_the_mills(rig):
    """Run 20261209_023452_Y: the fit gave -49 % and 0 % was written. Now nothing is."""
    from djr_a6_autotune.engine.algorithms import factory_for

    r = rig("X")
    engine = r.engine("X", options={"motor_rated_torque_nm": 1.27, "motor_rotor_inertia_kgm2": 4e-5})
    engine = factory_for("ladder_measured_inertia", bench=True)(engine.cfg, r.io("X", engine.cfg))
    serval_fit = serval.fit_inertia

    def weak_fit(*a, **k):
        fit = serval_fit(*a, **k)
        return serval.InertiaFit(0.02 * abs(fit.torque_per_accel) / max(abs(fit.torque_per_accel), 1e-12),
                                 fit.viscous, fit.coulomb, fit.offset, fit.samples, 4.36, fit.condition, 300.0)

    serval.fit_inertia = weak_fit
    try:
        engine.run()
    finally:
        serval.fit_inertia = serval_fit
    inertia = [e for e in engine.journal.events if e["phase"] == "inertia"]
    assert [e["kind"] for e in inertia] == ["fit", "reject"], inertia
    assert "C00.06 unchanged at" in inertia[-1]["message"]
    assert not [w for w in r.bus.sdo_write_log if (w[1], w[2]) == (0x2000, 0x07)]  # C00.06


def test_inertia_fit_smooths_torque_like_acceleration():
    """A 30 Hz move: smoothing torque less than acceleration biased the mass by about 20 %."""
    fs = 1000.0
    t = np.arange(3000) / fs
    pos = 0.05 * np.sin(2 * math.pi * 30.0 * t) + 2.0 * t  # always moving forward
    v = np.gradient(pos, 1 / fs)
    a = np.gradient(v, 1 / fs)
    m = 0.004
    torque = m * a + 0.02 * v + 1.5
    fit = serval.fit_inertia(pos, np.zeros_like(pos), torque, fs)
    assert fit.torque_per_accel == pytest.approx(m, rel=0.05)


@pytest.mark.parametrize("worse", ["score", "loud"])
def test_an_inertia_write_that_makes_things_worse_is_put_back(rig, monkeypatch, worse):
    from djr_a6_autotune.engine.algorithms import factory_for

    r = rig("X")
    engine = r.engine("X", options={"motor_rated_torque_nm": 1.27, "motor_rotor_inertia_kgm2": 4e-5})
    engine = factory_for("ladder_measured_inertia", bench=True)(engine.cfg, r.io("X", engine.cfg))
    monkeypatch.setattr(serval, "inertia_fit_problem", lambda *a: "")
    seen = {}

    def ratio(*a, **k):
        seen["cur"] = engine._current["inertia_ratio_pct"]
        return min(engine._pmax("inertia_ratio_pct"), seen["cur"] * 1.6 + 20.0)

    monkeypatch.setattr(serval, "inertia_ratio_pct", ratio)
    real_measure = engine._measure

    def measure(label, *a, **k):
        got = yield from real_measure(label, *a, **k)
        if label.startswith("inertia_"):
            if worse == "score":
                got.score *= 10.0
            else:
                got.rest_noise_pct = 50.0
                engine._rest_noise_ref = engine._rest_noise_ref or 0.3
        return got

    monkeypatch.setattr(engine, "_measure", measure)
    engine.run()
    kinds = [e["kind"] for e in engine.journal.events if e["phase"] == "inertia"]
    assert "revert" in kinds, kinds
    assert engine._current["inertia_ratio_pct"] == pytest.approx(seen["cur"])
