import asyncio
"""Proposals: asked for without the token, started only by the app's page with the at-the-machine tick."""

import pytest

from djr_a6_autotune.server import proposals
from djr_a6_autotune.server.app import _DESK, CLIENT_ROUTES, TOKEN_FREE
from server_harness import Harness, run

MCP = {"X-DJR-Client": "mcp"}


async def _marked(h, profile="balanced"):
    """A finished run on X with its last raised speed step marked."""
    await h.connect(arm=["X"])
    rid = (await h.post("/api/tune", {"axes": ["X"], "profile": profile}))["run_id"]
    await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
    ms = (await h.get(f"/api/runs/{rid}"))["measurements"]
    step = [m["step"] for i, m in enumerate(ms) if i and m["gains"]["speed_gain_hz"] > ms[i - 1]["gains"]["speed_gain_hz"]][-1]
    out = await h.post(f"/api/runs/{rid}/feedback", {"axis": "X", "step": step}, token=False, headers=MCP)
    assert out["marks"][0]["source"] == "mcp"
    return rid, step


async def _propose(h, body, expect=200):
    return await h.post("/api/proposals", body, token=False, headers=MCP, expect=expect)


def test_a_proposal_moves_nothing_and_only_the_page_can_start_it():
    async def go():
        async with Harness() as h:
            rid, step = await _marked(h)
            before = await h.get("/api/axes/X/params")
            p = await _propose(h, {"kind": "retune", "axis": "X", "run_id": rid})
            assert p["status"] == "pending" and p["source"] == "mcp" and 0 < p["expires_in_s"] <= 600
            assert p["limits"]["step"] == step and p["limits"]["reasons"] and p["moves"]["travel"]
            assert not any(k.startswith("_") for k in p)
            assert not (await h.get("/api/status"))["tune"]["running"]
            assert await h.get("/api/axes/X/params") == before
            assert (await h.get("/api/proposals"))["proposal"]["id"] == p["id"]

            url = f"/api/proposals/{p['id']}/accept"
            await h.post(url, {"at_machine": True}, token=False, expect=403)            # no token
            await h.post(url, {"at_machine": True}, token=False, headers=MCP, expect=403)
            await h.post(url, {"at_machine": True}, headers=MCP, expect=403)             # MCP, even with the token
            for flag in ({}, {"at_machine": False}, {"at_machine": 1}, {"at_machine": "true"}):
                assert "at-the-machine confirmation missing" in (await h.post(url, flag, expect=400))["error"]
            await h.post(f"/api/proposals/{p['id']}/refuse", {}, token=False, expect=403)
            assert (await h.get("/api/proposals"))["proposal"]["status"] == "pending"
            assert not (await h.get("/api/status"))["tune"]["running"]

            done = await h.post(url, {"at_machine": True})
            assert done["status"] == "accepted" and done["new_run_id"]
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            child = await h.get(f"/api/runs/{done['new_run_id']}")
            assert child["parent_run"] == rid and child["proposed_by"] == "mcp"
            assert child["request"]["options"] == p["limits"]["options"]
            await h.post(url, {"at_machine": True}, expect=409)  # once only
            assert (await h.get("/api/proposals"))["proposal"] is None
    run(go())


def test_a_proposal_can_only_tighten():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked(h)
            base = {"kind": "retune", "axis": "X", "run_id": rid}
            cap = (await h.get(f"/api/runs/{rid}/feedback/limits?axis=X"))["options"]["speed_gain_max_hz"]
            for bad in (
                {"profile": "aggressive"}, {"profile": "fast"},
                {"limits": {"speed_gain_max_hz": cap + 5}}, {"limits": {"speed_gain_max_hz": 0}},
                {"limits": {"speed_gain_max_hz": True}}, {"limits": {"pos_gain_max_rad_s": 5000}},
                {"limits": {"rest_noise_max_ratio": 99}}, {"limits": {"verify_offsets": 3}},
                {"limits": {"margin_ratio": 0.9}}, {"limits": [1]},
                {"options": {"speed_gain_max_hz": 1}}, {"dry_run": False}, {"at_machine": True}, {"run_id": "nope"},
            ):
                await _propose(h, {**base, **bad}, expect=404 if bad == {"run_id": "nope"} else 400)
            await _propose(h, {"kind": "jog", "axis": "X"}, expect=400)
            assert (await h.get("/api/proposals"))["proposal"] is None
            p = await _propose(h, {**base, "profile": "conservative", "limits": {"speed_gain_max_hz": cap * 0.8}})
            assert p["limits"]["options"]["speed_gain_max_hz"] == pytest.approx(min(cap * 0.8, 120))
            assert (await _propose(h, base, expect=409))["error"].startswith("a proposal is already pending")
            assert (await h.post(f"/api/proposals/{p['id']}/refuse"))["status"] == "refused"
            p2 = await _propose(h, base)
            assert p2["id"] != p["id"]
    run(go())


def test_a_run_with_no_marks_gives_no_proposal():
    async def go():
        async with Harness() as h:
            rid, step = await _marked(h)
            await h.call("DELETE", f"/api/runs/{rid}/feedback/X/{step}", token=False, headers=MCP)
            assert "mark the step" in (await _propose(h, {"kind": "retune", "axis": "X", "run_id": rid}, expect=400))["error"]
    run(go())


@pytest.mark.parametrize("change", ["gains", "setup", "stop", "marks", "time"])
def test_a_proposal_goes_stale(change):
    async def go():
        async with Harness() as h:
            rid, step = await _marked(h)
            now = [0.0]
            h.app[_DESK]._clock = lambda: now[0]
            p = await _propose(h, {"kind": "retune", "axis": "X", "run_id": rid})
            if change == "gains":
                old = (await h.get("/api/axes/X/params"))["params"]["C01.00"]
                await h.put("/api/axes/X/params", {"values": {"C01.00": old + 1}})
            elif change == "setup":
                setup = await h.get("/api/setup")
                setup["name"] = "other"
                await h.put("/api/setup", setup)
            elif change == "stop":
                await h.post("/api/stop")
                await h.post("/api/clear_stop")
            elif change == "marks":
                await h.call("DELETE", f"/api/runs/{rid}/feedback/X/{step}")
            else:
                now[0] = proposals.TTL_S
            err = await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True}, expect=409)
            assert "expired" in err["error"]
            assert not (await h.get("/api/status"))["tune"]["running"]
            assert (await h.get(f"/api/proposals/{p['id']}"))["status"] == "expired"
    run(go())


def test_not_armed_leaves_the_proposal_pending():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked(h)
            await h.post("/api/axes/X/disarm")
            p = await _propose(h, {"kind": "retune", "axis": "X", "run_id": rid})
            await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True}, expect=409)
            assert (await h.get(f"/api/proposals/{p['id']}"))["status"] == "pending"
    run(go())


def test_restore_proposal_lists_every_change_and_waits():
    async def go():
        async with Harness() as h:
            rid, _ = await _marked(h)
            old = (await h.get(f"/api/runs/{rid}"))["summary"]["X"]["backup_before"]
            want = (await h.get(f"/api/axes/X/preview?backup={old}"))["changes"]
            p = await _propose(h, {"kind": "restore", "axis": "X", "backup_id": old})
            assert p["changes"] == want and want
            now = (await h.get("/api/axes/X/params"))["params"]
            assert all(now[c["key"]] == c["old"] != c["new"] for c in want)
            await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True}, token=False, expect=403)
            assert (await h.get("/api/axes/X/params"))["params"] == now
            assert (await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True}))["status"] == "accepted"
            now = (await h.get("/api/axes/X/params"))["params"]
            assert all(now[c["key"]] == c["new"] for c in want)
            assert "already holds" in (await _propose(h, {"kind": "restore", "axis": "X", "backup_id": old}, expect=400))["error"]
    run(go())


def test_preview_of_a_step_and_its_refusals():
    async def go():
        async with Harness() as h:
            rid, step = await _marked(h)
            rows = (await h.get(f"/api/axes/X/preview?run={rid}&step=2"))["changes"]
            assert {"key", "label", "unit", "old", "new"} == set(rows[0])
            await h.get("/api/axes/X/preview", expect=400)
            await h.get(f"/api/axes/X/preview?run={rid}&step=x", expect=400)
            await h.get(f"/api/axes/X/preview?run={rid}&step=999", expect=400)
            await h.get(f"/api/axes/X/preview?run={rid}&step=2&backup=b", expect=400)
    run(go())


def test_mcp_reaches_only_its_own_routes_even_with_the_token():
    async def go():
        async with Harness() as h:
            await h.connect()
            for method, path, body in (
                ("POST", "/api/axes/X/arm", {}), ("POST", "/api/tune", {"axes": ["X"]}), ("POST", "/api/clear_stop", {}),
                ("POST", "/api/axes/X/jog", {"distance": 1}), ("PUT", "/api/axes/X/params", {"values": {"C01.00": 1}}),
                ("POST", "/api/axes/X/backups/b/restore", {}), ("POST", "/api/disconnect", {}), ("PUT", "/api/setup", {}),
                ("POST", "/api/test_move", {"axes": ["X"]}), ("GET", "/api/session", None), ("GET", "/api/setup", None),
            ):
                err = await h.call(method, path, body, headers=MCP, expect=403)
                assert "over MCP" in err["error"]
            await h.post("/api/stop", token=False, headers=MCP)
            assert (await h.get("/api/status"))["bus"]["stop_latched"]
    run(go())
    # Every write it may reach needs no token, so none of them moves or writes by itself.
    assert {r for r in CLIENT_ROUTES if r[0] != "GET"} <= set(TOKEN_FREE)


def test_a_run_in_progress_is_marked_only_from_the_page():
    async def go():
        async with Harness(step_s=0.05) as h:
            await h.connect(arm=["X"])
            rid = (await h.post("/api/tune", {"axes": ["X"], "profile": "balanced"}))["run_id"]
            step = None
            for _ in range(400):
                resp = await h.client.get(f"/api/runs/{rid}")
                if resp.status == 404:  # the run's record is written with its first event
                    await asyncio.sleep(0.02)
                    continue
                ms = (await resp.json())["measurements"]
                raised = [(m["step"], ms[i - 1]["gains"]["speed_gain_hz"]) for i, m in enumerate(ms)
                          if i and m["gains"]["speed_gain_hz"] > ms[i - 1]["gains"]["speed_gain_hz"]]
                if raised:
                    step, ceiling = raised[0]
                    break
            assert step
            mark = {"axis": "X", "step": step}
            for kw in ({"token": False}, {"token": False, "headers": MCP}, {"headers": MCP}):
                assert "in progress" in (await h.post(f"/api/runs/{rid}/feedback", mark, expect=409, **kw))["error"]
            assert (await _propose(h, {"kind": "retune", "axis": "X", "run_id": rid}, expect=409))["error"] == "a run is in progress"
            assert (await h.post(f"/api/runs/{rid}/feedback", mark))["marks"][0]["source"] == "ui"
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            done = await h.get(f"/api/runs/{rid}")
            assert done["feedback"][0]["step"] == step  # kept when the run ends
            assert done["summary"]["X"]["after"]["gains"]["speed_gain_hz"] <= ceiling + 1e-6
            assert [r["run_id"] for r in await h.get("/api/runs")].count(rid) == 1
    run(go())
