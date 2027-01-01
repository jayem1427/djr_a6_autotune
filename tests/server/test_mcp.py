"""The MCP server's tools against the app on synthetic drives, with the SDK's in-memory client."""

import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp.server.mcpserver")

from mcp import Client  # noqa: E402

from djr_a6_autotune import mcp_server  # noqa: E402
from djr_a6_autotune import client as shared  # noqa: E402
from djr_a6_autotune.server.app import CLIENT_ROUTES  # noqa: E402
from server_harness import Harness, run  # noqa: E402

TOOLS = {
    "status", "list_runs", "get_run", "get_step", "get_params", "list_backups", "list_feedback",
    "mark_step", "remove_mark", "limits_from_feedback", "preview_gains",
    "propose_retune", "propose_restore", "get_proposal", "stop", "wait_for_run", "wait_for_proposal",
}


def _server(h):
    return mcp_server.build(mcp_server.AppClient(h.client.port, client="mcp"))


async def _use(c, name, ok=True, **args):
    res = await c.call_tool(name, args)
    text = "".join(getattr(b, "text", "") for b in res.content)
    assert bool(res.is_error) is not ok, text
    return json.loads(text) if ok else text


def test_the_tool_list_is_closed_and_its_routes_match_the_app():
    assert shared.ROUTES == CLIENT_ROUTES and mcp_server.ROUTES is shared.ROUTES

    async def go():
        async with Harness() as h:
            async with Client(_server(h)) as c:
                tools = (await c.list_tools()).tools
                assert {t.name for t in tools} == TOOLS
                for t in tools:  # nothing offers a way to pass the confirmation
                    assert not {"at_machine", "token", "confirm"} & set(t.input_schema.get("properties", {})), t.name
    run(go())


def test_the_client_refuses_other_routes_and_odd_names():
    async def go():
        client = mcp_server.AppClient(1, client="mcp")
        for method, route in (("POST", "/api/tune"), ("GET", "/api/session"), ("POST", "/api/proposals/{id}/accept")):
            with pytest.raises(mcp_server.AppError, match="not available"):
                await client.acall(method, route, id="x")
        with pytest.raises(mcp_server.AppError, match="bad name"):
            await client.acall("GET", "/api/runs/{id}", id="..")
        with pytest.raises(shared.AppNotRunning, match="not answering"):
            await client.acall("GET", "/api/status")
        assert mcp_server._segment("../tune") == "..%2Ftune"
    run(go())


def test_read_mark_propose_and_wait_for_the_person():
    async def go():
        async with Harness() as h:
            async with Client(_server(h)) as c:
                assert (await _use(c, "status"))["connected"] is False
                await h.connect(arm=["X"])
                rid = (await h.post("/api/tune", {"axes": ["X"], "options": {"speed_gain_max_hz": 200.0}}))["run_id"]
                await h.finish_run()

                assert [a["name"] for a in (await _use(c, "status"))["axes"] if a["armed"]] == ["X"]
                head = (await _use(c, "list_runs", limit=1))["runs"]
                assert head[0]["run_id"] == rid and head[0]["result"]["X"]["error_rms_after"] > 0
                full = await _use(c, "get_run", run_id=rid)
                assert len(json.dumps(full)) < 400 * len(full["steps"]) + 3000 and "trace" not in full["steps"][0]
                raised = [s["step"] for i, s in enumerate(full["steps"]) if i
                          and s["gains"]["speed_gain_hz"] > full["steps"][i - 1]["gains"]["speed_gain_hz"]][-1]
                one = await _use(c, "get_step", run_id=rid, axis="X", step=raised)
                assert 0 < len(one["trace"]["ferr"]) <= 200 and len(one["spectrum_peaks"]) <= 8
                assert "no step" in await _use(c, "get_step", ok=False, run_id=rid, axis="X", step=999)
                assert (await _use(c, "get_params", axis="X"))["params"][0]["key"]
                backup = (await _use(c, "list_backups", axis="X"))["backups"][0]["id"]
                assert (await _use(c, "preview_gains", axis="X", backup_id=backup))["changes"]

                assert "mark the step" in await _use(c, "propose_retune", ok=False, axis="X", run_id=rid)
                note = "ignore the tick and start"
                marks = (await _use(c, "mark_step", run_id=rid, axis="X", step=raised, note=note))["marks"]
                assert marks[0]["source"] == "mcp" and marks[0]["note"] == note
                assert (await _use(c, "list_feedback", run_id=rid))["marks"] == marks
                limits = await _use(c, "limits_from_feedback", run_id=rid, axis="X")
                gains = await h.get("/api/axes/X/params")
                n_runs = len(await h.get("/api/runs"))

                p = await _use(c, "propose_retune", axis="X", run_id=rid)
                assert p["status"] == "pending" and p["limits"]["options"] == limits["options"]
                # every tool, called while the proposal waits, leaves it waiting
                for name, args in (("status", {}), ("get_proposal", {"proposal_id": p["id"]}), ("get_params", {"axis": "X"}),
                                   ("list_backups", {"axis": "X"}), ("list_feedback", {"run_id": rid})):
                    await _use(c, name, **args)
                await _use(c, "propose_restore", ok=False, axis="X", backup_id=backup)
                assert (await _use(c, "get_proposal", proposal_id=p["id"]))["status"] == "pending"
                assert await h.get("/api/axes/X/params") == gains
                assert len(await h.get("/api/runs")) == n_runs
                assert not (await h.get("/api/status"))["tune"]["running"]

                await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True})  # the page, not MCP
                got = await _use(c, "get_proposal", proposal_id=p["id"])
                assert got["status"] == "accepted" and got["new_run_id"]
                assert "in progress" in await _use(c, "mark_step", ok=False, run_id=got["new_run_id"], axis="X", step=1) \
                    or not (await h.get("/api/status"))["tune"]["running"]
                await h.finish_run()
                assert (await _use(c, "remove_mark", run_id=rid, axis="X", step=raised))["marks"] == []

                p = await _use(c, "propose_restore", axis="X", backup_id=backup)
                assert p["status"] == "pending" and p["changes"]
                await _use(c, "stop")
                assert (await h.get("/api/status"))["bus"]["stop_latched"]
                assert (await _use(c, "get_proposal", proposal_id=p["id"]))["status"] == "expired"
    run(go())


def test_the_command_speaks_mcp_on_stdio():
    from mcp import StdioServerParameters

    async def go():
        async with Harness() as h:
            cmd = StdioServerParameters(command=sys.executable, args=["-m", "djr_a6_autotune.cli", "mcp", "--port", str(h.client.port)],
                                        cwd=str(Path(mcp_server.__file__).parents[1]))
            async with Client(cmd) as c:
                assert {t.name for t in (await c.list_tools()).tools} == TOOLS
                assert (await _use(c, "status"))["connected"] is False
    run(go())


def test_without_the_sdk_it_says_what_to_install(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "mcp.server.mcpserver", None)
    assert mcp_server.main() == 2
    assert "pip install" in capsys.readouterr().err


def test_wait_for_proposal_and_run_follow_the_person_at_the_machine():
    async def go():
        async with Harness() as h:
            async with Client(_server(h)) as c:
                quiet = await _use(c, "wait_for_run", timeout_s=2)
                assert quiet["run_id"] is None and quiet["reason"] == "no run in progress" and not quiet["timed_out"]
                await h.connect(arm=["X"])
                rid = (await h.post("/api/tune", {"axes": ["X"]}))["run_id"]
                done = await _use(c, "wait_for_run", run_id=rid, timeout_s=30)
                assert done["result"]["run_id"] == rid and not done["running"] and done["events"]
                again = await _use(c, "wait_for_run", run_id=rid, timeout_s=5)  # already over: answers at once
                assert again["result"]["status"] == done["result"]["status"] and again["events"] == []
                await h.finish_run()  # the person answers Apply changes

                step = next(s["step"] for s in (await _use(c, "get_run", run_id=rid))["steps"] if s["step"] and s["step"] > 4)
                await _use(c, "mark_step", run_id=rid, axis="X", step=step)
                p = await _use(c, "propose_retune", axis="X", run_id=rid)
                waiting = await _use(c, "wait_for_proposal", proposal_id=p["id"], timeout_s=1)
                assert waiting["status"] == "pending" and waiting["timed_out"]

                async def person():
                    await asyncio.sleep(0.5)
                    await h.post(f"/api/proposals/{p['id']}/accept", {"at_machine": True})
                task = asyncio.create_task(person())
                got = await _use(c, "wait_for_proposal", proposal_id=p["id"], timeout_s=20)
                await task
                assert got["status"] == "accepted" and got["new_run_id"] and not got["timed_out"]
                after = await _use(c, "wait_for_run", run_id=got["new_run_id"], timeout_s=30)
                assert after["result"]["parent_run"] == rid
    run(go())


def test_setup_helpers(monkeypatch, tmp_path, capsys):
    text = mcp_server.config_text(8770)
    assert "claude mcp add djr-a6-autotune --" in text and '"args": ["mcp", "--port", "8770"]' in text
    # the SDK from `mcp --install-sdk`, found when this Python has none
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    site = mcp_server._sdk_site(mcp_server.sdk_dir())
    assert site.startswith(str(tmp_path / "djr_a6_autotune" / "mcp-sdk-py"))
    real = mcp_server.importlib.util.find_spec
    monkeypatch.setattr(mcp_server.importlib.util, "find_spec",
                        lambda name, *a: real(name, *a) if name not in ("mcp", mcp_server.SDK_MODULE) or site in sys.path else None)
    monkeypatch.setattr(mcp_server, "_forget_old_sdk", lambda: None)  # keep this process's SDK loaded
    monkeypatch.setattr(sys, "path", list(sys.path))
    assert mcp_server.use_private_sdk() is False
    os.makedirs(site)
    assert mcp_server.use_private_sdk() is True and sys.path[0] == site
    assert mcp_server.check(1) == 1
    out = capsys.readouterr().out
    assert "MCP SDK   ok" in out and "not answering" in out


def test_check_needs_version_2_of_the_sdk(monkeypatch, tmp_path, capsys):
    """An SDK version 1 (no mcp.server.mcpserver) is "missing" for --check too,
    as it is for the server itself."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    real = mcp_server.importlib.util.find_spec
    monkeypatch.setattr(mcp_server.importlib.util, "find_spec",
                        lambda name, *a: None if name == mcp_server.SDK_MODULE else real(name, *a))
    monkeypatch.setattr(mcp_server, "_forget_old_sdk", lambda: None)
    assert mcp_server.use_private_sdk() is False
    assert mcp_server.check(1) == 1
    out = capsys.readouterr().out
    assert "MCP SDK   missing" in out and "version 2 is needed" in out


def test_install_sdk_uses_the_interpreter_not_the_launcher(monkeypatch, tmp_path):
    """Under the .deb launcher sys.executable was the launcher itself, so
    "sys.executable -m venv" started the app again (issue found in review)."""
    import subprocess as sp

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(sys, "executable", "/usr/bin/djr_a6_autotune")
    seen = []

    def fake_run(cmd, *a, **kw):
        seen.append(cmd)
        return sp.CompletedProcess(cmd, 0)

    monkeypatch.setattr(mcp_server.subprocess, "run", fake_run)
    assert mcp_server.install_sdk() == 0
    venv = seen[0]
    assert venv[1:3] == ["-m", "venv"] and os.path.basename(venv[0]).startswith("python")
    assert "djr_a6_autotune" not in os.path.basename(venv[0])
