"""The command-line client against the app on synthetic drives (DemoService).

Every command in text and --json, the route list, exit codes, and that no
command can start motion.
"""

import asyncio
import json

from djr_a6_autotune import cli, cli_client
from djr_a6_autotune.client import ROUTES, AppClient, Tools
from djr_a6_autotune.server.app import CLIENT_HEADER
from server_harness import Harness, run


async def _cli(capsys, *argv, code=0):
    """Run the command on a worker thread (it blocks) and return its output."""
    got = await asyncio.to_thread(cli.main, list(argv))
    out = capsys.readouterr()
    assert got == code, f"{argv} -> {got}\nout: {out.out}\nerr: {out.err}"
    return out


async def _json(capsys, *argv):
    return json.loads((await _cli(capsys, *argv, "--json")).out)


def test_every_command_in_text_and_json(capsys):
    async def go():
        async with Harness() as h:
            port = str(h.client.port)
            p = ("--port", port)
            st = await _json(capsys, "status", *p)
            assert st["connected"] is False and st["run"] is None
            assert "not connected" in (await _cli(capsys, "status", *p)).out

            await h.connect(arm=["X"])
            rid = (await h.post("/api/tune", {"axes": ["X"], "options": {"speed_gain_max_hz": 200.0}}))["run_id"]
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)

            text = (await _cli(capsys, "status", *p)).out
            assert "connected, simulated" in text and "armed" in text
            # Apply changes? is answered in the app; the CLI shows it is open (issue #18)
            st = await _json(capsys, "status", *p)
            assert st["apply"], "the demo run improves X"
            if st["apply"]:
                assert st["apply"]["run_id"] == rid and "not applied yet" in text
                assert (await _json(capsys, "runs", "show", rid, *p))["apply"]["state"] == "pending"
            await h.finish_run()
            runs = await _json(capsys, "runs", "list", "--axis", "X", "--limit", "1", *p)
            assert runs["runs"][0]["run_id"] == rid and runs["total"] >= 1
            assert (await _json(capsys, "runs", "list", "--axis", "Q", *p))["runs"] == []
            assert rid in (await _cli(capsys, "runs", "list", *p)).out

            full = await _json(capsys, "runs", "show", rid, *p)
            # the same shape MCP returns: one shared client
            same = await asyncio.to_thread(Tools(AppClient(h.client.port, client="mcp")).get_run, rid)
            assert full == same
            assert {"run_id", "started", "status", "axes", "mode", "speed_ceiling_hz", "dry_run", "result",
                    "before_after", "steps"} <= set(full)
            assert {"axis", "step", "label", "verdict", "gains", "error_rms", "error_peak", "rest_noise_pct"} <= set(full["steps"][0])
            text = (await _cli(capsys, "runs", "show", rid, *p)).out
            assert f"run      {rid}" in text and "speed Hz" in text and "0.001" in text

            raised = [s["step"] for i, s in enumerate(full["steps"]) if i
                      and s["gains"]["speed_gain_hz"] > full["steps"][i - 1]["gains"]["speed_gain_hz"]][-1]
            one = await _json(capsys, "runs", "step", rid, "X", str(raised), *p)
            assert "trace" not in one and one["step"] == raised
            one = await _json(capsys, "runs", "step", rid, "X", str(raised), "--trace", *p)
            assert 0 < len(one["trace"]["ferr"]) <= 200
            text = (await _cli(capsys, "runs", "step", rid, "X", str(raised), "--trace", *p)).out
            assert "t ms" in text and "peak Hz" in text
            err = (await _cli(capsys, "runs", "step", rid, "X", "999", *p, code=1)).err
            assert "no step 999" in err

            params = await _json(capsys, "params", "X", *p)
            assert params["params"][0]["key"]
            assert params["params"][0]["key"] in (await _cli(capsys, "params", "X", *p)).out
            backup = (await _json(capsys, "backups", "X", *p))["backups"][0]["id"]
            assert backup in (await _cli(capsys, "backups", "X", *p)).out
            assert (await _json(capsys, "preview", "X", "--backup", backup, *p))["changes"]
            assert "now" in (await _cli(capsys, "preview", "X", "--backup", backup, *p)).out
            await _cli(capsys, "preview", "X", *p, code=2)
            await _cli(capsys, "preview", "X", "--run", rid, *p, code=2)
            assert "changes" in await _json(capsys, "preview", "X", "--run", rid, "--step", str(raised), *p)

            assert "mark the step" in (await _cli(capsys, "propose", "retune", "X", rid, *p, code=1)).err
            assert "no marks" in (await _cli(capsys, "marks", "list", rid, *p)).out
            marks = (await _json(capsys, "marks", "add", rid, "X", str(raised), "--note", "rang at the end", *p))["marks"]
            assert marks[0]["source"] == "cli" and marks[0]["kind"] == "ringing"
            assert "rang at the end" in (await _cli(capsys, "marks", "list", rid, *p)).out
            limits = await _json(capsys, "limits", rid, "--axis", "X", *p)
            assert limits["usable"] and limits["options"]
            assert "max" in (await _cli(capsys, "limits", rid, *p)).out
            gains = await h.get("/api/axes/X/params")
            n_runs = len(await h.get("/api/runs"))

            await _cli(capsys, "propose", "retune", "X", rid, "--ceiling", "oops", *p, code=2)
            prop = await _json(capsys, "propose", "retune", "X", rid, *p)
            assert prop["status"] == "pending" and prop["source"] == "cli"
            assert prop["limits"]["options"] == limits["options"]
            text = (await _cli(capsys, "proposal", prop["id"], *p)).out
            assert "pending" in text and "Tune screen" in text and "CLI" in text
            # nothing moved, nothing written, nothing started
            assert await h.get("/api/axes/X/params") == gains
            assert len(await h.get("/api/runs")) == n_runs
            assert not (await h.get("/api/status"))["tune"]["running"]

            await h.post(f"/api/proposals/{prop['id']}/accept", {"at_machine": True})  # the page, not the CLI
            got = await _json(capsys, "proposal", prop["id"], *p)
            assert got["status"] == "accepted" and got["new_run_id"]
            await h.finish_run()
            assert (await h.get(f"/api/runs/{got['new_run_id']}"))["proposed_by"] == "cli"
            assert (await _json(capsys, "marks", "rm", rid, "X", str(raised), *p))["marks"] == []

            restore = await _json(capsys, "propose", "restore", "X", backup, *p)
            assert restore["status"] == "pending" and restore["changes"]
            assert "STOP sent" in (await _cli(capsys, "stop", *p)).out
            assert (await h.get("/api/status"))["bus"]["stop_latched"]
            assert (await _json(capsys, "stop", *p)) == {"stopped": True}
            assert (await _json(capsys, "proposal", restore["id"], *p))["status"] == "expired"
    run(go())


def test_a_cli_request_reaches_only_the_client_routes(capsys):
    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            cli_hdr = {CLIENT_HEADER: "cli"}
            # with the label, even the page's own token does not open a motion route
            for method, path, body in (("POST", "/api/tune", {"axes": ["X"]}), ("POST", "/api/axes/X/arm", None),
                                       ("POST", "/api/stop/clear", None), ("PUT", "/api/setup", {})):
                data = await h.call(method, path, body, expect=403, headers=dict(cli_hdr))
                assert "Not available from the CLI" in data["error"]
            assert not (await h.get("/api/status"))["tune"]["running"]
            # STOP is on the list, token or not
            await h.call("POST", "/api/stop", headers=dict(cli_hdr), token=False)
            assert (await h.get("/api/status"))["bus"]["stop_latched"]
    run(go())


def test_no_command_can_start_a_run(capsys):
    parser = cli._parser()
    sub = next(a for a in parser._actions if a.dest == "command")
    names = set(sub.choices)
    assert set(cli_client.COMMANDS) <= names
    assert not {"start", "arm", "jog", "write", "restore", "connect", "clear"} & names
    assert all(m == "GET" or r in {"/api/runs/{id}/feedback", "/api/runs/{id}/feedback/{axis}/{step}",
                                  "/api/proposals", "/api/stop"} for m, r in ROUTES)


def test_exit_codes_when_the_app_is_not_running(capsys):
    async def go():
        out = await _cli(capsys, "status", "--port", "1", code=3)
        assert "not answering" in out.err and "Start it first" in out.err
        out = await _cli(capsys, "runs", "list", "--port", "1", "--json", code=3)
        assert json.loads(out.err) == {"error": json.loads(out.err)["error"], "code": 3}
    run(go())


def test_a_refusal_is_exit_1_and_json_on_stderr(capsys):
    async def go():
        async with Harness() as h:
            out = await _cli(capsys, "runs", "show", "nope", "--port", str(h.client.port), "--json", code=1)
            err = json.loads(out.err)
            assert err["code"] == 1 and err["error"] and out.out == ""
    run(go())


def test_watch_follows_a_run_and_is_not_a_window(capsys):
    from djr_a6_autotune.server.app import _HUB

    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            port = str(h.client.port)
            watcher = asyncio.create_task(asyncio.to_thread(cli.main, ["watch", "--json", "--until-run-ends", "--port", port]))
            hub = h.app[_HUB]
            for _ in range(200):
                if hub._clients:
                    break
                await asyncio.sleep(0.01)
            assert hub._clients and hub.empty, "a watcher is not a page"
            rid = (await h.post("/api/tune", {"axes": ["X"]}))["run_id"]
            assert await asyncio.wait_for(watcher, 30) == 0
            lines = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
            kinds = {e["type"] for e in lines}
            assert {"tune.started", "tune.finished", "log"} <= kinds and not {"state", "scope"} & kinds
            assert all("trace" not in e for e in lines if e["type"] == "tune.measurement")
            assert lines[-1]["run_id"] == rid
            await h.finish_run()
            # Answering Apply changes? can move X back: a new run waits for it to stand still.
            await h.wait_status(lambda st: not any(a["busy"] for a in st["axes"] if a["name"] == "X"), timeout=10)

            watcher = asyncio.create_task(asyncio.to_thread(cli.main, ["watch", "--until-run-ends", "--port", port]))
            for _ in range(200):
                if hub._clients:
                    break
                await asyncio.sleep(0.01)
            await h.post("/api/tune", {"axes": ["X"]})
            assert await asyncio.wait_for(watcher, 30) == 0
            text = capsys.readouterr().out
            assert "started" in text and "finished" in text and "{" not in text
    run(go())


def test_watch_without_the_app_is_exit_3(capsys):
    assert cli.main(["watch", "--port", "1"]) == 3
    assert "not answering" in capsys.readouterr().err


def test_the_launcher_keeps_capabilities_only_for_an_allow_list():
    """An allow-list, the same in launch.py and cli.py: "-- mcp" (argparse
    reads it as mcp) and every client command run with no capability."""
    import ast
    import os

    launch = os.path.join(os.path.dirname(__file__), "..", "..", "packaging", "deb", "launch.py")
    tree = ast.parse(open(launch, encoding="utf-8").read())
    found = next(ast.literal_eval(n.value) for n in ast.walk(tree)
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PRIVILEGED_COMMANDS")
    assert found == {"serve", "scan", "interfaces", "bus", "tune", "check"}
    assert cli.PRIVILEGED_COMMANDS == found | {None}
    assert not found & (set(cli_client.COMMANDS) | {"mcp", "import-linuxcnc"})
    assert "not in PRIVILEGED_COMMANDS" in open(launch, encoding="utf-8").read()


def test_dash_dash_mcp_is_the_mcp_command_and_drops_capabilities(monkeypatch):
    """Python 3.13's argparse reads "-- mcp" as the mcp command (3.12 refuses
    it); either way it never runs with a capability."""
    dropped = []
    monkeypatch.setattr(cli, "drop_capabilities", lambda: dropped.append(True))
    try:
        args = cli._parser().parse_args(["--", "mcp", "--config"])
    except SystemExit:
        args = None
    if args is not None:
        assert args.command == "mcp"
        assert cli.main(["--", "mcp", "--config"]) == 0
        assert dropped == [True]
        dropped.clear()
    assert cli.main(["status", "--port", "1"]) == 3
    assert dropped == [True]


def test_port_out_of_range_is_a_usage_error(capsys):
    import pytest as _pytest

    for bad in ("70000", "0", "-1", "x"):
        with _pytest.raises(SystemExit) as exc:
            cli.main(["stop", "--port", bad])
        assert exc.value.code == 2
    with _pytest.raises(SystemExit) as exc:
        cli.main(["mcp", "--port", "70000", "--config"])
    assert exc.value.code == 2


def test_bad_numbers_are_usage_errors():
    import pytest as _pytest

    for argv in (["runs", "list", "--limit", "0"], ["preview", "X", "--run", "r", "--step", "-1"],
                 ["marks", "add", "r", "X", "0"], ["runs", "step", "r", "X", "nan"]):
        with _pytest.raises(SystemExit) as exc:
            cli.main(argv + ["--port", "1"])
        assert exc.value.code == 2, argv
