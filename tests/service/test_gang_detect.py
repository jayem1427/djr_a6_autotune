"""Two drives turned together by hand are offered as one ganged axis.

Unit tests of ``gang_detect`` on made-up counts, then the whole path on the
simulator: a push on ``sim://gantry`` drive 0 moves both ends of the beam and
the status lists the pair; on ``sim://a6x4`` it moves one drive and lists none.
"""

from __future__ import annotations

import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, Follower, MachineSetup
from djr_a6_autotune.gang_detect import GangDetector
from djr_a6_autotune.service import AutotuneService, ServiceError


def feed_push(det, t0, steps, moves, rest=(), dt=0.1):
    """``moves``: slave -> counts per step. ``rest``: slaves that sit still."""
    pos = {s: 1000.0 * s for s in list(moves) + list(rest)}
    t = t0
    for _ in range(steps):
        det.feed(t, dict(pos))
        for s, d in moves.items():
            pos[s] += d
        t += dt
    det.feed(t, dict(pos))
    return t


def test_same_way_pair_is_found_with_direction_plus():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 900.0, 1: 880.0}, rest=(2, 3))
    assert det.pairs(t) == [{"slaves": [0, 1], "direction": 1, "age_s": 0.0}]


def test_mirrored_pair_is_found_with_direction_minus():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {1: 700.0, 3: -720.0}, rest=(0, 2))
    assert [(p["slaves"], p["direction"]) for p in det.pairs(t)] == [([1, 3], -1)]


def test_one_motor_turned_alone_is_no_pair():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 900.0}, rest=(1, 2))
    assert det.pairs(t) == []


def test_small_wobble_is_ignored():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 30.0, 1: 30.0})  # 240 counts: well under the threshold
    assert det.pairs(t) == []


def test_two_motors_turned_by_different_amounts_are_no_pair():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 900.0, 1: 300.0})
    assert det.pairs(t) == []


def test_two_motors_turned_one_after_the_other_are_no_pair():
    det = GangDetector()
    pos = {0: 0.0, 1: 0.0}
    t = 0.0
    for i in range(12):
        det.feed(t, dict(pos))
        pos[0 if i < 6 else 1] += 900.0
        t += 0.1
    det.feed(t, dict(pos))
    assert det.pairs(t) == []


def test_three_moving_together_names_no_pair():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 900.0, 1: 900.0, 2: 900.0})
    assert det.pairs(t) == []


def test_pair_is_kept_a_while_then_dropped():
    det = GangDetector()
    t = feed_push(det, 0.0, 8, {0: 900.0, 1: 900.0})
    pos = {0: 7200.0, 1: 8200.0}
    for k in range(1, 30):
        det.feed(t + k, pos)
        if k == 10:
            # the push is still in the 2 s window one second later: last seen at t + 1
            assert det.pairs(t + k)[0]["age_s"] == pytest.approx(9.0, abs=0.2)
    assert det.pairs(t + 29) == []


def test_a_drive_that_switches_on_loses_its_history():
    det = GangDetector()
    t = feed_push(det, 0.0, 4, {0: 900.0, 1: 900.0})
    det.feed(t + 0.1, {0: 3600.0})  # drive 1 armed: left out
    assert det.pairs(t + 0.1, exclude=[1]) == []


def test_threshold_follows_the_axis_scale():
    det2 = GangDetector()
    pos = {0: 0.0, 1: 0.0}
    for i in range(6):
        det2.feed(i * 0.1, dict(pos), min_counts={0: 1e6, 1: 1e6})
        pos[0] += 900.0
        pos[1] += 900.0
    assert det2.pairs(0.5) == []  # 4500 counts is far under a 1e6 count threshold


# ---- through the service, on the simulator --------------------------------


@pytest.fixture
def make_svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    made = []

    def _make(setup):
        s = AutotuneService(
            bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
            home=str(tmp_path / f"home{len(made)}"),
            disable_settle_s=0.0,
        )
        made.append(s)
        s.connect(setup)
        return s

    yield _make
    for s in made:
        s.close()


def four_axes(interface):
    return MachineSetup(
        name="t", interface=interface,
        axes=[AxisSetup(n, i) for i, n in enumerate("XYZA")],
    )


def push_and_watch(svc, slave, mm, steps=6):
    svc.status()
    out = []
    for _ in range(steps):
        svc.sim_push(slave, mm)
        time.sleep(0.06)
        out = svc.status()["moved_together"]
    return out


def test_pushing_the_gantry_beam_offers_drives_0_and_1(make_svc):
    svc = make_svc(four_axes("sim://gantry"))
    found = push_and_watch(svc, 0, 0.5)
    assert [(p["slaves"], p["direction"]) for p in found] == [([0, 1], 1)]


def test_pushing_one_drive_on_separate_axes_offers_nothing(make_svc):
    svc = make_svc(four_axes("sim://a6x4"))
    assert push_and_watch(svc, 0, 0.5) == []
    pos = {a["slave"]: a["pos"] for a in svc.status()["axes"]}
    assert pos[0] == pytest.approx(3.0, abs=0.05) and abs(pos[1]) < 0.01


def test_an_already_ganged_pair_is_not_offered_again(make_svc):
    setup = MachineSetup(name="g", interface="sim://gantry",
                         axes=[AxisSetup("X", 0, followers=[Follower(1, 1)]), AxisSetup("Y", 2)])
    svc = make_svc(setup)
    assert push_and_watch(svc, 0, 0.5) == []


def test_hand_push_is_refused_on_an_enabled_drive(make_svc):
    svc = make_svc(four_axes("sim://a6x4"))
    svc.arm("X")
    try:
        with pytest.raises(ServiceError, match="enabled"):
            svc.sim_push(0, 0.1)
    finally:
        svc.disarm("X")
