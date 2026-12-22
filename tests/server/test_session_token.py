"""Who may move the machine: the session token and the at-the-machine flag.

Every POST, PUT and DELETE under /api/ needs the token, except a short list of
routes that can only make the machine safer or only change the app's own run
records. Routes that start motion also need {"at_machine": true}.
"""

import re

from djr_a6_autotune.contracts import TuneRequest
from djr_a6_autotune.server.app import (
    AT_MACHINE_ROUTES,
    TOKEN_FREE,
    TOKEN_HEADER,
    check_retune_tightens,
    create_app,
)
from djr_a6_autotune.server.demo_service import DemoService

import pytest

from server_harness import Harness, run  # noqa: E402


def _write_routes():
    svc = DemoService(step_s=0.004, tick_hz=50.0)
    try:
        app = create_app(svc)
        out = set()
        for route in app.router.routes():
            canonical = route.resource.canonical if route.resource is not None else ""
            if canonical.startswith("/api/") and route.method in ("POST", "PUT", "DELETE"):
                out.add((route.method, canonical))
        return out
    finally:
        svc.close()


def _concrete(path):
    return re.sub(r"\{(\w+)\}", lambda m: {"axis": "X", "step": "1"}.get(m.group(1), "x"), path)


def test_every_write_route_needs_the_token_unless_listed():
    routes = _write_routes()
    assert set(TOKEN_FREE) <= routes, "allow-list names a route that does not exist"
    # The allow-list stays short and each entry says why. A new one has to be added here too.
    assert set(TOKEN_FREE) == {
        ("POST", "/api/stop"), ("POST", "/api/tune/cancel"), ("POST", "/api/runs/{id}/feedback"),
        ("DELETE", "/api/runs/{id}/feedback/{axis}/{step}"), ("POST", "/api/proposals"),
    } and all(TOKEN_FREE.values())
    must = {
        ("POST", "/api/axes/{axis}/arm"), ("POST", "/api/axes/{axis}/disarm"),
        ("POST", "/api/axes/{axis}/jog"), ("POST", "/api/tune"), ("POST", "/api/compare"),
        ("POST", "/api/head_to_head"), ("POST", "/api/test_move"), ("POST", "/api/fast_capture"), ("PUT", "/api/axes/{axis}/params"),
        ("POST", "/api/axes/{axis}/backups/{id}/restore"), ("POST", "/api/axes/{axis}/rigidity"),
        ("POST", "/api/clear_stop"), ("POST", "/api/reset_faults"), ("POST", "/api/connect"), ("POST", "/api/disconnect"),
        ("POST", "/api/bus/take"), ("POST", "/api/bus/give"), ("PUT", "/api/setup"),
        ("POST", "/api/axes/{axis}/backups/import"), ("POST", "/api/demo/input"),
        ("POST", "/api/proposals/{id}/accept"), ("POST", "/api/proposals/{id}/refuse"),
    }
    assert must <= routes
    assert not (must & set(TOKEN_FREE))

    async def go():
        async with Harness() as h:
            for method, path in sorted(routes - set(TOKEN_FREE)):
                for token in (False, "wrong-token"):
                    resp = await h.client.request(
                        method, _concrete(path), json={},
                        headers={} if token is False else {TOKEN_HEADER: token},
                    )
                    data = await resp.json()
                    assert resp.status == 403, (method, path, resp.status, data)
                    assert TOKEN_HEADER in data["error"]
    run(go())


def test_stop_and_cancel_need_no_token():
    async def go():
        async with Harness() as h:
            await h.connect(arm=("X",))
            await h.post("/api/stop", token=False)
            await h.post("/api/tune/cancel", token=False)
    run(go())


def test_wrong_token_moves_nothing():
    async def go():
        async with Harness() as h:
            await h.connect()
            await h.post("/api/axes/X/arm", token="nope", expect=403)
            st = await h.get("/api/status")
            assert not next(a for a in st["axes"] if a["name"] == "X")["armed"]
    run(go())


@pytest.mark.parametrize("path,body", [
    ("/api/tune", {"axes": ["X"], "dry_run": True}),
    ("/api/compare", {"axis": "X", "candidates": ["current", "current"]}),
    ("/api/head_to_head", {"axis": "X", "contenders": [{"algorithm": "ladder"}]}),
    ("/api/test_move", {"axes": ["X"]}),
    ("/api/fast_capture", {"axis": "X", "cycle_us": 500}),
])
def test_motion_needs_at_machine(path, body):
    assert path in AT_MACHINE_ROUTES

    async def go():
        async with Harness() as h:
            await h.connect(arm=("X",))
            for flag in (None, False, "true", 1):
                b = dict(body) if flag is None else {**body, "at_machine": flag}
                err = await h.post(path, b, at_machine=False, expect=400)
                assert "at-the-machine confirmation missing" in err["error"]
            assert not (await h.get("/api/status"))["tune"]["running"]
    run(go())


def test_tune_with_at_machine_starts():
    async def go():
        async with Harness() as h:
            await h.connect(arm=("X",))
            out = await h.post("/api/tune", {"axes": ["X"], "dry_run": True, "at_machine": True}, at_machine=False)
            assert out["run_id"]
            await h.post("/api/tune/cancel")
    run(go())


def test_token_is_in_the_served_page(tmp_path):
    (tmp_path / "index.html").write_text("<!doctype html><html><head><title>t</title></head><body></body></html>")

    async def go():
        async with Harness(static_dir=tmp_path) as h:
            resp = await h.client.get("/")
            text = await resp.text()
            assert f'<meta name="djr-token" content="{h.token}">' in text
            assert resp.headers["Cache-Control"] == "no-store"
    run(go())


def test_session_route_refuses_other_origins():
    async def go():
        async with Harness() as h:
            ok = await h.get("/api/session")
            assert ok["token"] == h.token and ok["header"] == TOKEN_HEADER
            resp = await h.client.get("/api/session", headers={"Origin": "http://evil.example"})
            assert resp.status == 403
            resp = await h.client.get("/api/session", headers={"Host": "evil.example"})
            assert resp.status == 403
            assert "Access-Control-Allow-Origin" not in resp.headers
    run(go())


def test_each_app_gets_its_own_token():
    a, b = DemoService(step_s=0.004), DemoService(step_s=0.004)
    try:
        from djr_a6_autotune.server.app import TOKEN_KEY
        ta, tb = create_app(a)[TOKEN_KEY], create_app(b)[TOKEN_KEY]
        assert ta != tb and len(ta) >= 32
    finally:
        a.close()
        b.close()


# -- a re-tune from feedback can only tighten ---------------------------------


def test_retune_tighter_than_profile_passes():
    check_retune_tightens(TuneRequest(axes=["Y"], profile="balanced", parent_run="r1",
                                      options={"speed_gain_max_hz": 143.0, "rest_noise_max_ratio": 4.4,
                                               "rest_noise_floor_pct": 1.1}))


@pytest.mark.parametrize("options", [
    {"speed_gain_max_hz": 500.0},           # above balanced's 200 Hz
    {"pos_gain_max_rad_s": 900.0},
    {"rest_noise_max_ratio": 0.0},          # 0 switches the gate off
    {"rest_noise_max_ratio": 9.0},
    {"rest_noise_floor_pct": 5.0},
    {"speed_ff_filter_max_hz": float("inf")},
    {"speed_gain_max_hz": True},
    {"speed_gain_max_hz": "100"},
])
def test_retune_looser_than_profile_is_refused(options):
    from djr_a6_autotune.server.app import BadRequest
    with pytest.raises(BadRequest):
        check_retune_tightens(TuneRequest(axes=["Y"], profile="balanced", parent_run="r1", options=options))


def test_without_parent_run_options_are_not_judged_here():
    check_retune_tightens(TuneRequest(axes=["Y"], profile="balanced", options={"speed_gain_max_hz": 500.0}))


def test_retune_route_refuses_a_looser_limit():
    async def go():
        async with Harness() as h:
            await h.connect(arm=("X",))
            err = await h.post("/api/tune", {"axes": ["X"], "profile": "conservative", "parent_run": "x",
                                             "options": {"speed_gain_max_hz": 1000.0}}, expect=400)
            assert "only tighten" in err["error"]
    run(go())
