"""STOP ends a job (Compare, engine compare, tune, test move) for good, also
when the stop is cleared before the job's next move.

A vertical axis stays powered and armed after STOP, so nothing but the job
itself keeps it from moving again. Real core, simulated drives.
"""
import threading
import time

import pytest

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, MachineSetup, TuneRequest
from djr_a6_autotune.engine.io import StandaloneTuneIO
from djr_a6_autotune.service import AutotuneService, ServiceError

CPU = 13107.2
SPEED_GAIN = (0x2001, 2)  # 0.1 Hz


class Bus(rt.RtBus):
    on_write = None
    on_play = None

    def sdo_write(self, slave, index, sub, data):
        if self.on_write:
            self.on_write()
        return super().sdo_write(slave, index, sub, data)

    def play(self, *a, **k):
        if self.on_play:
            self.on_play()
        return super().play(*a, **k)


@pytest.fixture
def z(tmp_path, monkeypatch):
    """A vertical axis without a brake tick, armed, with a second gain set saved."""
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    bus = Bus(sim_fast=True, rt_priority=0, lock_memory=False)
    svc = AutotuneService(bus_factory=lambda: bus, home=str(tmp_path), disable_settle_s=0.15, engine_overrides={"settle_hold_s": 0.02})
    svc.bus, svc.events = bus, []
    svc.subscribe(svc.events.append)
    svc.connect(MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0), AxisSetup("Z", 2, vertical=True)]))
    svc.write_params("Z", {"speed_gain_hz": 30.0})
    svc.other = svc.save_backup("Z", "other")["id"]
    svc.write_params("Z", {"speed_gain_hz": 20.0})
    svc.arm("Z")
    yield svc
    bus.on_write = bus.on_play = None
    svc.close()


def job(fn, *a, **k):
    def go():
        try:
            t.out = fn(*a, **k)
        except Exception as exc:  # noqa: BLE001
            t.out = exc
    t = threading.Thread(target=go, daemon=True)
    t.out = None
    t.start()
    return t


def until(fn, timeout=30.0):
    end = time.monotonic() + timeout
    while not fn():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.001)


def said(svc, text):
    return lambda: any(text in str(e.get("message", "")) for e in list(svc.events))


def travel_until_done(svc, thread, timeout=60):
    """How far Z gets from here, in mm, until the job has ended."""
    at, far, end = None, 0.0, time.monotonic() + timeout
    while thread.is_alive():
        assert time.monotonic() < end
        p = next(a for a in svc.bus.snapshot().axes if a.position == 2).pos_counts
        at = p if at is None else at
        far = max(far, abs(p - at) / CPU)
        time.sleep(0.002)
    return far


def stop_and_clear(svc):
    svc.stop("button")
    try:
        svc.clear_stop()
    except ServiceError:
        pass  # refused while the job winds down: fine too


def gain(svc):
    return int.from_bytes(svc.bus.sdo_read(2, *SPEED_GAIN, 2), "little") / 10


def test_stop_and_clear_while_the_next_gain_set_is_written(z):
    t = job(z.compare, "Z", ["current", z.other], 1)
    until(said(z, "On the drive, move 1"))
    writing = threading.Event()
    z.bus.on_write = writing.set
    assert writing.wait(20)
    z.bus.on_write = None
    stop_and_clear(z)
    assert travel_until_done(z, t) < 0.5
    assert "stopped" in (t.out.get("error", "") if isinstance(t.out, dict) else str(t.out))
    assert gain(z) == 20.0  # the gains from before went back


def test_a_stop_that_came_from_elsewhere_ends_it_too(z):
    """A limit switch or an E-stop latches the core without the service's stop()."""
    t = job(z.compare, "Z", ["current", z.other], 1)
    until(said(z, "On the drive, move 1"))
    writing = threading.Event()
    z.bus.on_write = writing.set
    assert writing.wait(20)
    z.bus.on_write = None
    z.bus.stop_all("limit slave 2 neg")
    z.clear_latch()
    assert travel_until_done(z, t) < 0.5


def test_stop_and_clear_in_the_last_moment_before_a_move(z):
    """Between the last look at the stop and the start of the move."""
    def press():
        z.bus.on_play = None
        t2 = job(stop_and_clear, z)  # another person's click: waits for the gate, then stops this very move
        t2.join(0.05)
    z.bus.on_play = press
    t = job(z.compare, "Z", ["current", z.other], 1)
    until(lambda: z.bus.on_play is None)
    assert travel_until_done(z, t) < 2.0
    assert not isinstance(t.out, dict) or t.out["error"]


def test_stop_and_clear_while_a_test_move_gets_ready(z):
    t_out = {}
    real = z._io

    def slow_io(*a, **k):
        out = real(*a, **k)
        t_out["ready"] = True
        time.sleep(0.3)
        return out
    z._io = slow_io
    t = job(z.test_move, ["Z"])
    until(lambda: t_out.get("ready"))
    stop_and_clear(z)
    assert travel_until_done(z, t) < 0.5
    assert isinstance(t.out, ServiceError) and "stopped" in str(t.out)


def test_stop_and_clear_before_an_engine_compare_starts_its_tune(z):
    started, restored = [], threading.Event()
    real_start, real_restore = z.start_tune, z.restore_backup

    def restore(*a, **k):
        out = real_restore(*a, **k)
        restored.set()
        time.sleep(0.3)  # the last SDOs of a real drive
        return out
    z.restore_backup = restore
    z.start_tune = lambda req, **k: (started.append(1), real_start(req, **k))[1]
    t = job(z.head_to_head, "Z", [{"algorithm": "ladder"}, {"algorithm": "ladder_no_speed_ff"}], 1)
    assert restored.wait(20), t.out
    stop_and_clear(z)
    assert travel_until_done(z, t) < 0.5
    assert not started


def test_a_compare_after_a_stop_runs_as_usual(z):
    stop_and_clear(z)
    out = z.compare("Z", ["current", z.other], 1)
    assert out["error"] == "" and all(r["n"] == 2 for r in out["candidates"])


def test_stop_alone_still_ends_it_at_once(z):
    t = job(z.compare, "Z", ["current", z.other], 3)
    until(said(z, "On the drive, move 2"))
    z.stop("button")
    assert travel_until_done(z, t) < 2.0
    assert z.status()["bus"]["stop_latched"]


# -- a tune, and the tunes inside an engine compare


ENGINES = [{"algorithm": "ladder"}, {"algorithm": "ladder_no_speed_ff"}]


def assert_cancelled(z, t):
    """The job says that it was stopped, for every axis, and left no gains of its own behind."""
    if isinstance(t.out, dict):  # an engine compare
        assert t.out["error"] and not t.out["winner"]
    done = [e for e in z.events if e["type"] == "tune.finished"][-1]
    assert done["status"] == "cancelled", done["summary"] or done["error"]
    assert done["summary"] and all(v["status"] == "cancelled" for v in done["summary"].values())
    assert gain(z) == 20.0


def start(z, how):
    """(thread, the moves started so far) of one job that tunes Z."""
    plays = []
    z.bus.on_play = lambda: plays.append(1)
    if how == "engine compare":
        return job(z.head_to_head, "Z", ENGINES, 1), plays
    if how == "both axes":
        z.arm("X")
        z.start_tune(TuneRequest(axes=["X", "Z"], mode="simultaneous"))
    else:
        z.start_tune(TuneRequest(axes=["Z"]))
    z._tune.thread.out = None
    return z._tune.thread, plays


@pytest.mark.parametrize("how", ["tune", "engine compare", "both axes"])
def test_a_tune_does_not_drive_home_after_a_stop_and_clear(z, how):
    t, plays = start(z, how)
    until(lambda: len(plays) >= 4, 60)
    until(lambda: any(a.busy for a in z.bus.snapshot().axes))
    time.sleep(0.02)
    n = len(plays)
    z.bus.stop_all("limit slave 2 neg")
    until(lambda: not any(a.busy for a in z.bus.snapshot().axes))
    z.clear_latch()
    assert travel_until_done(z, t) < 0.5
    assert len(plays) == n


@pytest.mark.parametrize("how", ["tune", "engine compare", "both axes"])
def test_a_job_never_clears_the_operators_stop(z, how, monkeypatch):
    """A tune clears the stop of its own following-error trip. STOP pressed
    while it looks at that trip must stay latched, and nothing may move."""
    seen = {}
    real_prepare, real_trip, real_look = StandaloneTuneIO.prepare_stimulus, StandaloneTuneIO.tripped, StandaloneTuneIO.obstruction
    calls = []

    def prepare(self, *a, **k):
        traj = real_prepare(self, *a, **k)
        if self.slave == 2:
            calls.append(1)
            if len(calls) == 3:
                self.bus.set_ferr_trip(2, 0.4 * CPU)
        return traj

    def look(self, capture, abort_ferr=None):
        if capture.aborted and not seen:
            seen["why"] = str(capture.abort_reason)
            job(z.stop, "button").join()
            seen["plays"] = len(plays)
        return real_look(self, capture, abort_ferr)

    monkeypatch.setattr(StandaloneTuneIO, "prepare_stimulus", prepare)
    monkeypatch.setattr(StandaloneTuneIO, "obstruction", look)
    monkeypatch.setattr(StandaloneTuneIO, "tripped",
                        lambda self, c, limit: real_trip(self, c, 0.4 if self.slave == 2 and len(calls) == 3 else limit))
    t, plays = start(z, how)
    until(lambda: "plays" in seen or not t.is_alive(), 60)
    assert "following error" in seen["why"]
    assert travel_until_done(z, t) < 0.5
    bus = z.status()["bus"]
    assert bus["stop_latched"] and len(plays) == seen["plays"]
    assert_cancelled(z, t)


def test_a_job_still_clears_the_stop_of_its_own_trip(z):
    def trip():
        z.bus.stop_all("following error slave 2")
        meta = {"aborted": True, "abort_reason": "FERR watchdog tripped"}
        io.recover(meta)
        return meta
    io = z._io(z._axis("Z"), z._rt["Z"], None, service_mod._MoveGate(z, z._stops))
    trip()
    assert not z.bus.snapshot().stop_latched
    z.stop("button")
    assert trip()["abort_reason"] == "cancelled"
    assert z.bus.snapshot().stop_latched


def test_a_stop_during_a_tune_reads_as_cancelled(z):
    t, plays = start(z, "tune")
    until(lambda: len(plays) >= 3, 60)
    stop_and_clear(z)
    travel_until_done(z, t)
    assert_cancelled(z, t)


def test_a_stop_in_the_travel_check_is_not_blamed_on_the_machine(z):
    t, plays = start(z, "tune")
    until(lambda: plays and any(a.busy for a in z.bus.snapshot().axes), 60)
    z.stop("button")
    travel_until_done(z, t)
    assert_cancelled(z, t)


def test_stop_in_the_last_move_of_a_compare_names_no_winner(z):
    t = job(z.compare, "Z", ["current", z.other], 1)
    until(lambda: sum("move 1" in str(e.get("message")) for e in z.events) == 4, 60)  # there and back: the last one
    until(lambda: any(a.busy for a in z.bus.snapshot().axes))
    z.stop("button")
    travel_until_done(z, t)
    assert t.out["error"] and t.out["winner"] is None and not t.out["clear"]


def test_stop_while_an_engine_compare_judges_names_no_winner(z):
    z.start_tune = lambda req, **k: "r1"
    z.wait_tune = lambda *_: True
    z.get_run = lambda *_: {"status": "improved", "summary": {}}
    t = job(z.head_to_head, "Z", ENGINES, 1)
    until(lambda: sum("move 1" in str(e.get("message")) for e in z.events) >= 2 or t.out, 60)
    z.stop("button")
    travel_until_done(z, t)
    assert t.out["error"] and not t.out["winner"]


def test_stop_and_clear_between_the_tunes_and_the_judging(z):
    moved = []
    real = z.compare

    def compare(*a, **k):
        stop_and_clear(z)
        z.bus.on_play = lambda: moved.append(1)
        return real(*a, **k)
    z.compare = compare
    z.start_tune = lambda req, **k: "r1"  # the tunes themselves are not the point here
    z.wait_tune = lambda *_: True
    z.get_run = lambda *_: {"status": "improved", "summary": {}}
    t = job(z.head_to_head, "Z", ENGINES, 1)
    assert travel_until_done(z, t) < 0.5
    assert not moved


def test_stop_ends_the_two_axes_run(z):
    z.arm("X")
    plays = []
    z.bus.on_play = lambda: plays.append(1)
    for press in (lambda: (z.bus.stop_all("limit slave 2 neg"), z.clear_latch()), lambda: z.stop("button")):
        plays.clear()
        z.start_tune(TuneRequest(axes=["X", "Z"], mode="interpolation"))
        t = z._tune.thread
        until(lambda: len(plays) >= 2, 60)
        n = len(plays)
        press()
        assert travel_until_done(z, t) < 2.0
        assert len(plays) == n
    assert [e for e in z.events if e["type"] == "tune.finished"][-1]["status"] == "cancelled"


def test_stop_and_clear_in_a_fast_capture(z, monkeypatch):
    """After its last look at the stop, before its move."""
    z.disarm("Z")
    plays = []
    real = service_mod.OneClickTuner.prepare_dry_move

    def prepare(engine):
        real(engine)
        with z._stop_gate:  # as STOP and Clear stop leave it once both are through
            z._stops += 2
        z._fast.stop_reason = ""
        plays.clear()
    monkeypatch.setattr(service_mod.OneClickTuner, "prepare_dry_move", prepare)
    z.bus.on_play = lambda: plays.append(1)
    t = job(z.fast_capture, "Z", 500)
    t.join(60)
    assert isinstance(t.out, ServiceError) and "stopped" in str(t.out) and not plays


@pytest.mark.parametrize("vertical", [False, True], ids=["horizontal", "vertical"])
def test_a_gain_write_does_not_switch_a_drive_back_on_after_stop(z, vertical):
    """The write has the drive off for a moment, which is when STOP looks for drives that are on."""
    name, slave = ("Z", 2) if vertical else ("X", 0)
    if not vertical:
        z.arm("X")
    writing = threading.Event()
    z.bus.on_write = lambda: (writing.set(), time.sleep(0.05))
    t = job(z.write_params, name, {"speed_gain_hz": 25.0})
    assert writing.wait(20)
    stop_and_clear(z)
    t.join(20)
    z.bus.on_write = None
    on = next(a for a in z.bus.snapshot().axes if a.position == slave).enabled
    assert on == vertical  # without a brake it has to be held again
