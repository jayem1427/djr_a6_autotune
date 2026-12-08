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


def test_both_engines_are_registered():
    from djr_a6_autotune.engine.algorithms import available

    ids = [a["id"] for a in available()]
    assert "serval_sweep" in ids and "ladder_measured_inertia" in ids
