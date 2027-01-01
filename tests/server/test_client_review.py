"""Findings of the 2027-01-01 review of the CLI and MCP (issue #14): each test
is one hole that was open, or one refusal that held and must keep holding."""

import asyncio
import http.server
import socket
import threading
import time

import pytest

from djr_a6_autotune import client as shared
from djr_a6_autotune.server.app import _same_origin
from server_harness import Harness, run

MCP = {"X-DJR-Client": "mcp"}


async def _marked_run(h, source_headers=None, token=False):
    await h.connect(arm=["X"])
    rid = (await h.post("/api/tune", {"axes": ["X"], "options": {"speed_gain_max_hz": 200.0}}))["run_id"]
    await h.finish_run()
    ms = (await h.get(f"/api/runs/{rid}"))["measurements"]
    step = [m["step"] for i, m in enumerate(ms) if i and m["gains"]["speed_gain_hz"] > ms[i - 1]["gains"]["speed_gain_hz"]][-1]
    return rid, step


# -- the guard ---------------------------------------------------------------

def test_origin_must_be_http_or_https_and_this_host():
    assert _same_origin("http://127.0.0.1:8765", "127.0.0.1:8765")
    assert _same_origin("https://LOCALHOST:8765", "localhost:8765")
    for bad in ("evil://127.0.0.1:8765", "null", "", "127.0.0.1:8765", "http://127.0.0.1:8765/",
                "http://127.0.0.1:8765.evil.com", "http://u@127.0.0.1:8765", "file://127.0.0.1:8765"):
        assert not _same_origin(bad, "127.0.0.1:8765"), bad


def test_a_foreign_scheme_origin_is_refused_even_on_token_free_routes():
    async def go():
        async with Harness() as h:
            host = f"127.0.0.1:{h.client.port}"
            for origin in (f"evil://{host}", ""):
                await h.post("/api/stop", token=False, headers={"Origin": origin}, expect=403)
                await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": "b"}, token=False,
                             headers={"Origin": origin, **MCP}, expect=403)
            assert not (await h.get("/api/status"))["bus"]["stop_latched"]
            await h.post("/api/stop", token=False, headers={"Origin": f"http://{host}"})
    run(go())


def test_file_errors_do_not_show_paths():
    async def go():
        async with Harness() as h:
            await h.connect()

            def boom(*_a, **_k):
                raise FileNotFoundError(2, "No such file or directory", "/home/someone/.local/share/secret")

            h.service.preview_gains = boom
            err = await h.get("/api/axes/X/preview?backup=b", expect=409)
            assert "/home" not in err["error"] and "No such file" in err["error"]
    run(go())


# -- marks ---------------------------------------------------------------------

def test_a_mark_made_in_the_app_is_changed_only_in_the_app():
    """A request with no token (the CLI, MCP, any program) removed or
    overwrote the person's mark, which loosens the next run's limits."""
    async def go():
        async with Harness() as h:
            rid, step = await _marked_run(h)
            await h.post(f"/api/runs/{rid}/feedback", {"axis": "X", "step": step, "severity": "bad"})  # the page
            before = await h.get(f"/api/runs/{rid}/feedback/limits?axis=X")
            for headers in (MCP, {"X-DJR-Client": "cli"}, {}):
                await h.call("DELETE", f"/api/runs/{rid}/feedback/X/{step}", token=False, headers=headers, expect=400)
                await h.post(f"/api/runs/{rid}/feedback", {"axis": "X", "step": step, "kind": "fine"},
                             token=False, headers=headers, expect=400)
            assert await h.get(f"/api/runs/{rid}/feedback/limits?axis=X") == before
            # its own mark the CLI/MCP may remove; the page may remove any
            await h.post(f"/api/runs/{rid}/feedback", {"axis": "X", "step": step - 1}, token=False, headers=MCP)
            await h.call("DELETE", f"/api/runs/{rid}/feedback/X/{step - 1}", token=False, headers=MCP)
            await h.call("DELETE", f"/api/runs/{rid}/feedback/X/{step}")
    run(go())


def test_ids_starting_with_a_dot_are_refused():
    from djr_a6_autotune.service import AutotuneService

    import inspect
    src = inspect.getsource(AutotuneService)
    assert 'fullmatch(r"[A-Za-z0-9._-]+"' not in src
    assert src.count('fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*"') >= 6


# -- proposals -------------------------------------------------------------------

def test_no_proposal_while_apply_changes_waits():
    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            rid = (await h.post("/api/tune", {"axes": ["X"], "options": {"speed_gain_max_hz": 200.0}}))["run_id"]
            st = await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            assert st.get("apply")
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            err = await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": old},
                               token=False, headers=MCP, expect=409)
            assert "Apply changes" in err["error"]
    run(go())


def test_a_restore_proposal_expires_if_the_backup_changes_after_it_was_shown():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked_run(h)
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            p = await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": old}, token=False, headers=MCP)
            real = h.service.preview_gains

            def tampered(axis, backup_id=None, *a, **k):
                rows = real(axis, backup_id, *a, **k)
                return [{**r, "new": (r["new"] or 0) * 3} for r in rows]

            h.service.preview_gains = tampered
            before = (await h.get("/api/axes/X/params"))["params"]
            err = await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True}, expect=409)
            assert "backup changed" in err["error"]
            assert (await h.get("/api/axes/X/params"))["params"] == before
    run(go())


# -- the client ------------------------------------------------------------------

def test_wait_for_proposal_returns_on_a_stop_with_the_state_now():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked_run(h)
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            p = await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": old}, token=False, headers=MCP)
            tools = shared.Tools(shared.AppClient(h.client.port, client="mcp"))
            waiting = asyncio.create_task(tools.await_proposal(p["id"], 20))
            await asyncio.sleep(0.5)
            await h.post("/api/stop", token=False, headers=MCP)
            t0 = time.monotonic()
            got = await asyncio.wait_for(waiting, 10)
            assert got["status"] == "expired" and not got["timed_out"], got
            assert time.monotonic() - t0 < 8
    run(go())


def test_wait_for_proposal_after_a_timeout_is_not_a_stale_copy():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked_run(h)
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            p = await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": old}, token=False, headers=MCP)
            tools = shared.Tools(shared.AppClient(h.client.port, client="mcp"))
            desk = h.app[__import__("djr_a6_autotune.server.app", fromlist=["_DESK"])._DESK]
            desk._all[p["id"]]["_until"] = desk._clock() + 0.5  # expires during the wait, silently
            got = await tools.await_proposal(p["id"], 1.5)
            assert got["status"] == "expired", got
    run(go())


def test_nan_wait_is_the_default_not_one_second():
    assert shared._clamp_wait(float("nan")) == shared.WAIT_DEFAULT_S
    assert shared._clamp_wait("x") == shared.WAIT_DEFAULT_S
    assert shared._clamp_wait(-5) == 1.0 and shared._clamp_wait(1e9) == shared.WAIT_MAX_S


class _Stub(http.server.BaseHTTPRequestHandler):
    mode = "slow"

    def do_GET(self):  # noqa: N802
        if self.mode == "slow":
            time.sleep(2)
        self.send_response(500)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<html>boom</html>")

    def log_message(self, *a):
        pass


def _stub(mode):
    handler = type("H", (_Stub,), {"mode": mode})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test_a_slow_app_is_not_reported_as_not_running():
    srv = _stub("slow")
    try:
        c = shared.AppClient(srv.server_address[1], timeout_s=0.5)
        with pytest.raises(shared.AppError) as exc:
            c.call("GET", "/api/status")
        assert not isinstance(exc.value, shared.AppNotRunning) and exc.value.code == 1
        assert "did not answer" in str(exc.value)
    finally:
        srv.shutdown()


def test_an_error_page_is_a_refusal_not_another_program():
    srv = _stub("html500")
    try:
        with pytest.raises(shared.AppError) as exc:
            shared.AppClient(srv.server_address[1]).call("GET", "/api/status")
        assert exc.value.code == 1 and "500" in str(exc.value)
    finally:
        srv.shutdown()


def test_mcp_stop_is_not_held_up_by_open_waits():
    pytest.importorskip("mcp.server.mcpserver")
    from mcp import Client

    from djr_a6_autotune import mcp_server

    async def go():
        async with Harness() as h:
            rid, _ = await _marked_run(h)
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            p = await h.post("/api/proposals", {"kind": "restore", "axis": "X", "backup_id": old}, token=False, headers=MCP)
            server = mcp_server.build(mcp_server.AppClient(h.client.port, client="mcp"))
            async with Client(server) as c:
                waits = [asyncio.create_task(c.call_tool("wait_for_proposal", {"proposal_id": p["id"], "timeout_s": 15}))
                         for _ in range(40)]
                await asyncio.sleep(1.0)
                t0 = time.monotonic()
                res = await c.call_tool("stop", {})
                assert not res.is_error
                assert time.monotonic() - t0 < 3, time.monotonic() - t0
                assert (await h.get("/api/status"))["bus"]["stop_latched"]
                for w in waits:
                    w.cancel()
                await asyncio.gather(*waits, return_exceptions=True)
    run(go())
