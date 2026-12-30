"""Live replay (issue #16): a recorded run played at its recorded speed.

The player is checked against a fake clock (scaled timing, pause, seek), the
service and routes against the two runs filmed on the mill on 2026-12-30.
"""

import gzip
import json
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, create_app
from djr_a6_autotune.server.live_replay import LivePlayer, RecordedSession, bundled_folders
from djr_a6_autotune.server.replay import main as replay_main
from djr_a6_autotune.server.replay_service import ReplayService

from server_harness import run  # noqa: E402

CIRCLE, XYZ = "20261230_052250_XY", "20261230_052155_XYZ"


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def _folder(tmp_path, events, run=None, packed=False):
    d = tmp_path / "run"
    d.mkdir()
    text = json.dumps(events)
    if packed:
        with gzip.open(d / "events.json.gz", "wt", encoding="utf-8") as fh:
            fh.write(text)
    else:
        (d / "events.json").write_text(text)
    if run is not None:
        (d / "run.json").write_text(json.dumps(run))
    return str(d)


def _toy(tmp_path, **kw):
    t0 = 500.0
    events = [
        {"type": "tune.started", "run_id": "r1", "request": {"axes": ["X"], "mode": "sequential"}, "t": t0},
        {"type": "log", "run_id": "r1", "message": "a", "t": t0 + 1.0},
        {"type": "log", "run_id": "r1", "message": "b", "t": t0 + 2.0},
        {"type": "log", "run_id": "r1", "message": "c", "t": t0 + 4.0},
        {"type": "tune.finished", "run_id": "r1", "status": "dry_run", "summary": {}, "t": t0 + 5.0},
    ]
    return RecordedSession(_folder(tmp_path, events, **kw))


def _msgs(due):
    return [e.get("message", e["type"]) for _, e in due]


# -- the player against a fake clock -------------------------------------------------


def test_events_come_out_with_their_recorded_spacing(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock)
    s = _toy(tmp_path)
    assert s.duration == 5.0 and [rt for rt, _ in s.events] == [0.0, 1.0, 2.0, 4.0, 5.0]
    assert _msgs(p.load(s)) == ["tune.started"]
    assert p.play() == []
    clock.now += 0.99
    assert p.due() == [] and p.wait() == pytest.approx(0.01)
    clock.now += 0.02
    assert _msgs(p.due()) == ["a"]
    clock.now += 3.0
    assert _msgs(p.due()) == ["b", "c"]
    clock.now += 2.0
    assert _msgs(p.due()) == ["tune.finished"]
    assert p.ended and not p.playing and p.position == 5.0 and p.wait() is None


def test_speed_scales_the_spacing(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock, speed=2.0)
    p.load(_toy(tmp_path))
    p.play()
    clock.now += 0.51  # 1.02 s of run time
    assert _msgs(p.due()) == ["a"]
    assert p.wait() == pytest.approx((2.0 - 1.02) / 2.0)
    p.set_speed(0.5)  # from here on, half speed: the run clock does not jump
    assert p.position == pytest.approx(1.02)
    clock.now += 1.0
    assert p.position == pytest.approx(1.52) and p.due() == []
    with pytest.raises(ValueError):
        p.set_speed(0.0)


def test_pause_holds_the_run_clock(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock)
    p.load(_toy(tmp_path))
    p.play()
    clock.now += 1.5
    assert _msgs(p.pause()) == ["a"]
    clock.now += 60.0
    assert p.position == pytest.approx(1.5) and p.due() == [] and p.wait() is None
    p.play()
    clock.now += 0.6
    assert _msgs(p.due()) == ["b"]


def test_seek_forward_hands_out_the_events_in_between(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock)
    p.load(_toy(tmp_path))
    assert _msgs(p.seek(3.0)) == ["a", "b"]
    assert p.position == 3.0 and not p.playing


def test_seek_back_rebuilds_from_the_start(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock)
    p.load(_toy(tmp_path))
    p.play()
    clock.now += 4.5
    p.due()
    assert _msgs(p.seek(1.5)) == ["tune.started", "a"]  # the page rebuilds the run from these
    assert p.playing and p.position == pytest.approx(1.5)
    clock.now += 0.5
    assert _msgs(p.due()) == ["b"]
    assert p.seek(2.0) == []  # nothing handed out after 2.0: no rebuild
    assert _msgs(p.seek(1.9))[0] == "tune.started"  # before "b": rebuild


def test_play_at_the_end_starts_again(tmp_path):
    clock = Clock()
    p = LivePlayer(clock=clock)
    p.load(_toy(tmp_path))
    assert _msgs(p.seek(99.0))[-1] == "tune.finished"
    assert p.ended and not p.playing and p.position == 5.0
    assert _msgs(p.play()) == ["tune.started"]
    assert p.playing and p.position == 0.0


def test_a_folder_without_tune_started_gets_one_from_run_json(tmp_path):
    events = [{"type": "log", "message": "x", "t": 10.0}, {"type": "log", "message": "y", "t": 12.5}]
    s = RecordedSession(_folder(tmp_path, events, run={"run_id": "r9", "axes": ["Y"], "mode": "sequential"}, packed=True))
    assert s.events[0][1]["type"] == "tune.started" and s.events[0][1]["run_id"] == "r9"
    assert [rt for rt, _ in s.events] == [0.0, 0.0, 2.5]
    assert all(e["run_id"] == "r9" for _, e in s.events)
    assert s.axes == ["Y"] and not s.has_scope


def test_the_filmed_runs_ship_with_the_package():
    names = sorted(RecordedSession(f).run_id for f in bundled_folders())
    assert names == [XYZ, CIRCLE]
    circle = RecordedSession(next(f for f in bundled_folders() if f.endswith(CIRCLE)))
    assert circle.duration == pytest.approx(58.48, abs=0.01)
    assert circle.mode == "interpolation" and circle.axes == ["X", "Y"] and not circle.has_scope
    assert "circle, match lags" in circle.label
    assert sum(1 for _, e in circle.events if e["type"] == "tune.contour") == 20


# -- the service -----------------------------------------------------------------------


@pytest.fixture()
def svc():
    s = ReplayService(step_s=0.0, autostart=False)
    yield s
    s.close()


def test_the_service_plays_a_recorded_run_as_a_tune_run(svc):
    got = []
    svc.subscribe(got.append)
    view = svc.live_replay_load(CIRCLE)
    assert view["t"] == 0.0 and not view["playing"] and view["duration"] == pytest.approx(58.48, abs=0.01)
    assert [e["type"] for e in got] == ["tune.started"]
    st = svc.status()
    assert st["tune"]["running"] and st["tune"]["run_id"] == CIRCLE and st["replay_player"]["run_id"] == CIRCLE
    assert svc._scope() is None  # no simulated scope next to a recording

    svc.live_replay_seek(20.0)
    assert all(e["run_t"] <= 20.0 for e in got) and got[-1]["run_t"] > 17.0
    record = svc.get_run(CIRCLE)  # what a page opened now reads back
    assert record["status"] == "running" and len(record["events"]) == len(got)

    with pytest.raises(RuntimeError, match="Play it to the end"):
        svc.start_tune(TuneRequest(axes=["X"]))

    svc.cancel_tune()  # shows the rest of the recording, nothing made up
    assert got[-1]["type"] == "tune.finished" and got[-1]["status"] == "no_change"
    assert not svc.status()["tune"]["running"]
    done = svc.get_run(CIRCLE)
    assert done["status"] == "no_change" and done["summary"]["X+Y"]["contour"]["contour_peak"] == pytest.approx(0.00756, abs=1e-5)
    assert CIRCLE in [r["run_id"] for r in svc.list_runs()]


def test_the_service_keeps_real_time(svc):
    got = []
    svc.subscribe(lambda e: got.append((time.monotonic(), e)) if e["type"] != "state" else None)
    svc.live_replay_load(XYZ)
    svc.live_replay_seek(17.0)
    svc.live_replay_speed(4.0)
    start = time.monotonic()
    svc.live_replay_play()
    deadline = start + 10
    while time.monotonic() < deadline and not any(e["type"] == "tune.finished" for _, e in got):
        time.sleep(0.02)
    played = [(w, e) for w, e in got if w >= start]
    assert played and played[-1][1]["type"] == "tune.finished"
    for wall, e in played:  # every event within 0.15 s of its recorded time, at 4x
        assert wall - start == pytest.approx((e["run_t"] - 17.0) / 4.0, abs=0.15)
    assert not svc.status()["replay_player"]["playing"]


def test_cli_takes_a_run_folder(tmp_path, monkeypatch):
    folder = _folder(tmp_path, [
        {"type": "tune.started", "run_id": "r1", "request": {"axes": ["X"], "mode": "sequential"}, "t": 1.0},
        {"type": "tune.finished", "run_id": "r1", "status": "dry_run", "summary": {}, "t": 2.0},
    ])
    seen = {}

    def fake_run(service, **kw):
        seen["view"] = service.status()["replay_player"]
        seen["runs"] = [r["id"] for r in service.live_replay_runs()["runs"]]

    monkeypatch.setattr("djr_a6_autotune.server.replay.run", fake_run)
    assert replay_main(["--run-dir", folder, "--speed", "2", "--no-window"]) == 0
    assert seen["runs"] == ["r1"]
    assert seen["view"]["run_id"] == "r1" and seen["view"]["speed"] == 2.0 and not seen["view"]["playing"]


# -- the routes --------------------------------------------------------------------------


def test_routes_load_play_pause_seek_and_speed():
    async def go():
        service = ReplayService(step_s=0.0, tick_hz=50.0)
        app = create_app(service)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()
        headers = {TOKEN_HEADER: app[TOKEN_KEY]}
        try:
            async def post(path, body=None, expect=200, token=True):
                resp = await client.post(path, json=body, headers=headers if token else {})
                data = await resp.json()
                assert resp.status == expect, (path, resp.status, data)
                return data

            runs = await (await client.get("/api/replay/live")).json()
            assert [r["id"] for r in runs["runs"]] == [XYZ, CIRCLE] and runs["player"] is None
            await post("/api/replay/live/load", {"run": CIRCLE}, token=False, expect=403)
            await post("/api/replay/live/load", {"run": "nope"}, expect=404)
            await post("/api/replay/live/seek", {"t": "x"}, expect=400)
            v = await post("/api/replay/live/load", {"run": CIRCLE})
            assert v["run_id"] == CIRCLE and v["t"] == 0.0
            v = await post("/api/replay/live/seek", {"t": 12.0})
            assert v["t"] == 12.0
            v = await post("/api/replay/live/speed", {"speed": 2})
            assert v["speed"] == 2.0
            await post("/api/replay/live/speed", {"speed": 50}, expect=400)
            v = await post("/api/replay/live/play")
            assert v["playing"]
            v = await post("/api/replay/live/pause")
            assert not v["playing"] and v["t"] >= 12.0
            st = await (await client.get("/api/status")).json()
            assert st["replay_player"]["run_id"] == CIRCLE and st["tune"]["running"]
        finally:
            await client.close()
            service.close()
    run(go())
