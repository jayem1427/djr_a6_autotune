"""Lag matching (engine/matcher.py) against a pure lag model, no bus."""

from __future__ import annotations

import math
import threading

import pytest

from djr_a6_autotune.engine import matcher as M


class Model:
    """Two axes whose lag is (1 - ff/100) / Kp + 1 / (2 pi f_filter) when FF is on."""

    def __init__(self, a, b, noise=0.0, base_rms=0.002):
        self.g = [dict(a), dict(b)]
        self.noise = noise
        self.base_rms = base_rms
        self.writes = []
        self.k = 0

    def tau(self, g):
        on = g.get("speed_ff_source", 1) and g["speed_ff_pct"] > 0
        ff = g["speed_ff_pct"] / 100.0 if on else 0.0
        t = (1.0 - ff) / g["pos_gain_rad_s"]
        if on:
            t += ff / (2 * math.pi * g["speed_ff_filter_hz"])
        return t

    def measure(self, label):
        self.k += 1
        jitter = self.noise * (1 if self.k % 2 else -1)
        ta, tb = self.tau(self.g[0]) + jitter, self.tau(self.g[1])
        return {"tau": [ta, tb], "circle_rms": self.base_rms + 50.0 * abs(ta - tb) / 2}

    def read(self, i):
        return dict(self.g[i])

    def write(self, i, values):
        self.writes.append((i, dict(values)))
        out = {}
        for role, v in values.items():
            v = round(v, 1)
            self.g[i][role] = v
            out[role] = v
        return out

    def matcher(self, **kw):
        return M.Matcher(["X", "Y"], self.measure, self.read, self.write, **kw)


FF100 = {"speed_ff_source": 1, "speed_ff_pct": 100.0, "pos_gain_rad_s": 200.0}


def test_filter_step_alone_fixes_a_filter_mismatch():
    m = Model({**FF100, "speed_ff_filter_hz": 1250.0}, {**FF100, "pos_gain_rad_s": 90.0, "speed_ff_filter_hz": 318.0})
    out = m.matcher().run()
    assert out["status"] == "matched"
    assert out["changes"] == {"X": {"speed_ff_filter_hz": [1250.0, 318.0]}}
    assert abs(out["after"]["tau"][0] - out["after"]["tau"][1]) < 1e-5
    assert all(i == 0 for i, _ in m.writes)  # only the faster axis touched


def test_ff_step_matches_without_touching_the_position_gain():
    a = {"speed_ff_source": 1, "speed_ff_pct": 90.0, "pos_gain_rad_s": 300.0, "speed_ff_filter_hz": 318.0}
    b = {"speed_ff_source": 1, "speed_ff_pct": 90.0, "pos_gain_rad_s": 100.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    out = m.matcher().run()
    assert out["status"] == "matched"
    assert set(out["changes"]["X"]) == {"speed_ff_pct"}
    assert "Y" not in out["changes"]
    assert abs(out["after"]["tau"][0] - out["after"]["tau"][1]) < 2 * M.NOISE_MULT * out["noise"]["tau_s"]


def test_kp_step_when_feedforward_is_off():
    a = {"speed_ff_source": 0, "speed_ff_pct": 0.0, "pos_gain_rad_s": 120.0, "speed_ff_filter_hz": 318.0}
    b = {"speed_ff_source": 0, "speed_ff_pct": 0.0, "pos_gain_rad_s": 40.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    out = m.matcher().run()
    assert out["status"] == "matched"
    kp = out["changes"]["X"]["pos_gain_rad_s"]
    assert kp[1] < kp[0] and kp[1] >= M.KP_MIN_SHARE * kp[0]
    assert m.g[1]["pos_gain_rad_s"] == 40.0


def test_gains_only_go_down():
    a = {"speed_ff_source": 1, "speed_ff_pct": 80.0, "pos_gain_rad_s": 50.0, "speed_ff_filter_hz": 318.0}
    b = {"speed_ff_source": 1, "speed_ff_pct": 100.0, "pos_gain_rad_s": 400.0, "speed_ff_filter_hz": 2000.0}
    m = Model(a, b)
    start = [dict(g) for g in m.g]
    out = m.matcher().run()
    for i, g in enumerate(m.g):
        for role in M.ROLES:
            assert g[role] <= start[i][role] + 1e-9
    assert out["status"] in ("matched", "no_change")


def test_already_matched_writes_nothing():
    g = {**FF100, "speed_ff_filter_hz": 318.0}
    m = Model(g, g)
    out = m.matcher().run()
    assert out["status"] == "already_matched"
    assert m.writes == [] and out["changes"] == {}


def test_a_step_that_does_not_help_is_written_back():
    a = {**FF100, "speed_ff_filter_hz": 1250.0}
    b = {**FF100, "pos_gain_rad_s": 90.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    real = m.measure
    calls = {"n": 0}

    def stubborn(label):  # the drive ignores every change: nothing may stay changed
        calls["n"] += 1
        return real(label) if calls["n"] <= M.BASELINE_REPEATS else {"tau": [0.0, 0.003], "circle_rms": 0.01}

    out = M.Matcher(["X", "Y"], stubborn, m.read, m.write).run()
    assert out["status"] == "no_change"
    assert out["changes"] == {}
    assert m.g[0]["speed_ff_filter_hz"] == 1250.0
    assert out["trials"] and not any(t["kept"] for t in out["trials"])


def test_read_only_roles_are_left_alone():
    a = {**FF100, "speed_ff_filter_hz": 1250.0}
    b = {**FF100, "pos_gain_rad_s": 90.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    out = m.matcher(writable=lambda i, role: role != "speed_ff_filter_hz").run()
    assert "speed_ff_filter_hz" not in out["changes"].get("X", {})


def test_cancel_between_steps():
    a = {**FF100, "speed_ff_filter_hz": 1250.0}
    b = {**FF100, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    ev = threading.Event()
    real = m.measure

    def measure(label):
        r = real(label)
        if label.startswith("baseline 2"):
            ev.set()
        return r

    with pytest.raises(M.MatchCancelled):
        M.Matcher(["X", "Y"], measure, m.read, m.write, cancel=ev).run()
    assert m.writes == []


def test_noise_bar_from_the_baseline_spread():
    a = {"speed_ff_source": 0, "speed_ff_pct": 0.0, "pos_gain_rad_s": 100.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, dict(a), noise=0.0004)  # 0.4 ms of jitter on X, same gains
    out = m.matcher().run()
    assert out["noise"]["tau_s"] == pytest.approx(0.0008, rel=1e-6)
    assert out["status"] == "already_matched"


def test_a_write_that_lands_and_then_raises_is_on_record():
    a = {**FF100, "speed_ff_filter_hz": 1250.0}
    b = {**FF100, "pos_gain_rad_s": 90.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)

    def write(i, values):
        m.write(i, values)  # lands on the drive
        raise RuntimeError("did not settle after re-enable")

    mt = M.Matcher(["X", "Y"], m.measure, m.read, write)
    with pytest.raises(RuntimeError):
        mt.run()
    assert "speed_ff_filter_hz" in mt.touched[0]  # so the caller writes the start value back
    assert mt.original[0]["speed_ff_filter_hz"] == 1250.0


def test_a_limit_above_the_current_value_never_raises_a_gain():
    a = {**FF100, "speed_ff_filter_hz": 1250.0}
    b = {**FF100, "pos_gain_rad_s": 90.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    # pretend the leading drive cannot go below 2000 Hz
    out = m.matcher(limits=lambda i, role: (2000.0, 16000.0) if role == "speed_ff_filter_hz" else (0.0, 2000.0)).run()
    assert m.g[0]["speed_ff_filter_hz"] == 1250.0
    assert "speed_ff_filter_hz" not in out["changes"].get("X", {})


def test_only_the_leading_axis_is_changed():
    a = {"speed_ff_source": 1, "speed_ff_pct": 90.0, "pos_gain_rad_s": 300.0, "speed_ff_filter_hz": 318.0}
    b = {"speed_ff_source": 1, "speed_ff_pct": 90.0, "pos_gain_rad_s": 100.0, "speed_ff_filter_hz": 318.0}
    m = Model(a, b)
    m.matcher().run()
    assert all(i == 0 for i, _ in m.writes)
