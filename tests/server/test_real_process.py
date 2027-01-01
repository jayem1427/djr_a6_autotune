"""End to end against the real program, not the test harness: `djr_a6_autotune
serve --sim` in its own process (real service, real-time core, simulated
drives), driven the way the mill PC would be: the page's token for the steps a
person takes, then the CLI and `djr_a6_autotune mcp` on stdio for the rest.

Needs the core library (core/build.sh); skipped without it.
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "djr_a6_autotune" / "lib"

pytestmark = pytest.mark.skipif(not any(CORE.glob("libdjr_a6_autotune_rt*")), reason="real-time core not built")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _cmd(*args):
    return [sys.executable, "-m", "djr_a6_autotune.cli", *args]


@pytest.fixture
def app(tmp_path):
    port = _free_port()
    env = {**os.environ, "DJR_A6_AUTOTUNE_HOME": str(tmp_path), "PYTHONPATH": str(ROOT)}
    proc = subprocess.Popen(_cmd("serve", "--sim", "--no-window", "--port", str(port)), cwd=str(ROOT), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    # The token is never served over HTTP: pair as a browser would, with the
    # code the app prints to its terminal (stdout here).
    code = None
    for line in proc.stdout:
        if line.startswith("Browser pairing code:"):
            code = line.split(":", 1)[1].split()[0]
            break
    if code is None:
        pytest.fail(f"serve printed no pairing code: {proc.stderr.read()}")
    threading.Thread(target=proc.stdout.read, daemon=True).start()  # keep the pipe drained
    token = None
    for _ in range(150):
        try:
            req = urllib.request.Request(base + "/api/pair", data=json.dumps({"code": code}).encode(), method="POST",
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=1) as r:
                token = json.load(r)["token"]
                break
        except OSError:
            if proc.poll() is not None:
                pytest.fail(f"serve exited: {proc.stderr.read()}")
            time.sleep(0.1)
    assert token, "the app did not start"

    def page(path, body=None):
        """What the person does in the page (token, at-the-machine tick)."""
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-DJR-Token": token})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)

    def cli(*args, code=0):
        out = subprocess.run(_cmd(*args, "--port", str(port)), cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
        assert out.returncode == code, f"{args}: {out.returncode}\n{out.stdout}\n{out.stderr}"
        return out

    yield port, page, cli, env
    proc.terminate()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        proc.kill()


def test_cli_and_mcp_against_the_real_app(app):
    port, page, cli, env = app
    assert "not connected" in cli("status").stdout
    page("/api/connect")
    page("/api/axes/X/arm")
    st = json.loads(cli("status", "--json").stdout)
    assert st["connected"] and st["simulated"] and [a["name"] for a in st["axes"] if a["armed"]] == ["X"]

    # a CLI request outside the list is refused by the real server too
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/tune", data=b'{"axes":["X"],"at_machine":true}',
                                 method="POST", headers={"Content-Type": "application/json", "X-DJR-Client": "cli"})
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(req, timeout=10)
    assert refused.value.code == 403

    watch = subprocess.Popen(_cmd("watch", "--json", "--until-run-ends", "--port", str(port)), cwd=str(ROOT), env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(1.0)
    rid = page("/api/tune", {"axes": ["X"], "dry_run": True, "at_machine": True})["run_id"]

    pytest.importorskip("mcp")
    from mcp import Client, StdioServerParameters

    async def mcp_session():
        params = StdioServerParameters(command=sys.executable, args=["-m", "djr_a6_autotune.cli", "mcp", "--port", str(port)],
                                       cwd=str(ROOT), env=env)
        async with Client(params) as c:
            async def use(name, **args):
                res = await c.call_tool(name, args)
                text = "".join(getattr(b, "text", "") for b in res.content)
                assert not res.is_error, text
                return json.loads(text)
            done = await use("wait_for_run", run_id=rid, timeout_s=300)
            assert done["result"]["run_id"] == rid and not done["timed_out"]
            assert (await use("get_run", run_id=rid))["steps"]
            return done

    done = asyncio.run(mcp_session())
    out, err = watch.communicate(timeout=60)
    assert watch.returncode == 0, err
    kinds = [json.loads(line)["type"] for line in out.splitlines()]
    assert kinds[0] in ("log", "tune.started") and kinds[-1] == "tune.finished"
    shown = cli("runs", "show", rid).stdout
    assert rid in shown and done["result"]["status"] in shown
    assert "MCP SDK   ok" in cli("mcp", "--check").stdout
