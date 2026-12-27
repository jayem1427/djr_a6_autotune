"""What a step is judged on: the capture from its second cycle on, and the
torque noise at standstill.

Both come from the mill, 2026-12-09. X from rigidity level 15 could not be
tuned: every step was judged with the spike of the first move after a drive
re-enable, which the baseline (after a warm-up move) does not have. And Y
was tuned until it rang audibly while every step read "stable".
"""

from __future__ import annotations

import numpy as np

from djr_a6_autotune.engine.config import LEGACY_PROFILES, OneClickConfig
from djr_a6_autotune.engine.tracking import rest_torque_noise, second_cycle_start

FS = 1000.0


def _cycles(n_cycles: int = 3, stroke: float = 8.0, move: int = 200, dwell: int = 250, pre: int = 60, post: int = 500):
    """Command of n out-and-back cycles, the shape the tuner plays."""
    ramp = stroke * 0.5 * (1 - np.cos(np.linspace(0, np.pi, move)))
    one = np.concatenate([ramp, np.full(dwell, stroke), ramp[::-1], np.zeros(dwell)])
    return np.concatenate([np.zeros(pre), np.tile(one, n_cycles), np.zeros(post)])


def test_second_cycle_starts_where_the_command_leaves_home_again():
    cmd = _cycles()
    k = second_cycle_start(cmd, FS)
    one = 2 * 200 + 2 * 250
    assert 0 <= k - (60 + one) <= 8  # within a few samples of the first motion
    assert cmd[k - 10] == 0.0 and cmd[k + 20] > 0.0


def test_a_capture_with_one_cycle_is_scored_whole():
    assert second_cycle_start(_cycles(n_cycles=1), FS) == 0
    assert second_cycle_start(np.zeros(500), FS) == 0
    assert second_cycle_start(np.zeros(4), FS) == 0


def test_direction_and_offset_do_not_matter():
    cmd = 123.0 - _cycles()
    assert abs(second_cycle_start(cmd, FS) - second_cycle_start(_cycles(), FS)) <= 1


def test_a_first_move_spike_no_longer_decides_the_score():
    cmd = _cycles()
    rng = np.random.default_rng(1)
    err = 0.002 * rng.standard_normal(cmd.size)
    err[100:140] += 0.03  # the first move after an enable
    k = second_cycle_start(cmd, FS)
    assert np.max(np.abs(err)) > 0.025
    assert np.max(np.abs(err[k:])) < 0.012


def test_rest_noise_reads_white_noise_and_ignores_slow_drift():
    cmd = _cycles()
    rng = np.random.default_rng(2)
    t = np.arange(cmd.size) / FS
    drift = 5.0 + 2.0 * np.sin(2 * np.pi * 0.5 * t)  # holding torque wandering
    quiet = drift + 0.3 * rng.standard_normal(cmd.size)
    loud = drift + 3.0 * rng.standard_normal(cmd.size)
    q, l = rest_torque_noise(cmd, quiet, FS), rest_torque_noise(cmd, loud, FS)
    assert 0.25 < q < 0.36 and 2.6 < l < 3.4
    assert rest_torque_noise(cmd, drift, FS) < 0.02


def test_rest_noise_looks_only_at_standstill():
    cmd = _cycles()
    moving = np.abs(np.diff(cmd, prepend=cmd[0])) > 0
    torque = np.where(moving, 40.0 * np.sign(np.sin(np.arange(cmd.size))), 0.0)  # violent only while moving
    assert rest_torque_noise(cmd, torque, FS) < 0.01
    assert rest_torque_noise(np.linspace(0, 8, 400), np.zeros(400), FS) is None  # never stands still


def test_the_rest_noise_gate_is_the_old_conservative_one():
    c = OneClickConfig(axis="X")
    assert c.rest_noise_max_ratio > 0
    old = LEGACY_PROFILES["conservative"]
    assert (c.rest_noise_max_ratio, c.rest_noise_floor_pct) == (old["rest_noise_max_ratio"], old["rest_noise_floor_pct"])
    # raising the ceiling does not loosen the gate
    raised = OneClickConfig.for_axis("X", speed_gain_max_hz=400.0)
    assert (raised.rest_noise_max_ratio, raised.rest_noise_floor_pct) == (3.0, 0.9)
