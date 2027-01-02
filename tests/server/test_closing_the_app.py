"""Ending the app while an axis moves stops the machine, whatever is still open.

The real program in its own process (real service, real-time core, simulated
drives). Each way out used to leave the axis moving or cut it at speed when a
page was open, which is the normal case: Ctrl+C, kill, the terminal closed, the
app's own window closed. By then the port is shut, so no STOP can come in.
"""
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = [
    pytest.mark.skipif(not any((ROOT / "djr_a6_autotune" / "lib").glob("libdjr_a6_autotune_rt*")), reason="real-time core not built"),
    pytest.mark.skipif(os.name != "posix", reason="POSIX signals"),
]

# Starts `serve` with a bus that writes down, every 10 ms, whether anything
# moves or is switched on: the only witness left once the port is shut.
WATCHED = """
import json, sys, threading, time
from djr_a6_autotune.bus import rt
from djr_a6_autotune import cli
trace = open(sys.argv[1], "w", buffering=1)
real_open, real_close = rt.RtBus.open, rt.RtBus.close
def write(bus):
    s = bus.snapshot()
    trace.write(json.dumps({"t": time.time(), "busy": any(a.busy for a in s.axes), "on": [a.position for a in s.axes if a.enabled],
                            "moved": abs(s.axes[0].vel_counts_s), "stop": s.stop_latched}) + "\\n")
def opened(self, *a, **k):
    out = real_open(self, *a, **k)
    self.watching = True
    def loop():
        while self.watching:
            try: write(self)
            except Exception: return
            time.sleep(0.01)
    threading.Thread(target=loop, daemon=True).start()
    return out
def closed(self):
    self.watching = False
    real_close(self)
    trace.write(json.dumps({"t": time.time(), "busy": False, "on": [], "moved": 0, "stop": None, "closed": True}) + "\\n")
rt.RtBus.open, rt.RtBus.close = opened, closed
sys.exit(cli.main(sys.argv[2:]))
"""

# Stands in for pywebview: one window, open until destroy() or until the file appears.
WEBVIEW = """
import os, time
windows = []
class Window:
    open = True
    def destroy(self):
        while os.environ.get("WINDOW_HANGS") == "destroy": time.sleep(1)
        if not os.environ.get("WINDOW_HANGS"): self.open = False
def create_window(*a, **k):
    windows.append(Window())
    with open(os.environ["WINDOW_TOKEN"], "w") as f: f.write(k["js_api"].session_token())
def start():
    # One long call into the toolkit, as a real one is: Python runs no signal handler meanwhile.
    import ctypes
    if os.environ.get("WINDOW_GTK"):
        # GTK's Python binding puts its own wakeup descriptor there and lets handlers run from its loop.
        import signal, socket
        mine = socket.socketpair(); mine[1].setblocking(False)
        signal.set_wakeup_fd(mine[1].fileno())
        while windows[0].open and not os.path.exists(os.environ["WINDOW_CLOSE"]): time.sleep(0.02)
        return
    while windows[0].open and not os.path.exists(os.environ["WINDOW_CLOSE"]):
        ctypes.PyDLL(None).usleep(20000)
"""


class Refused(Exception):
    pass


class App:
    def __init__(self, tmp, window=False, hangs="", gtk=False, wrap=()):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.tmp, self.trace = tmp, tmp / "trace.jsonl"
        (tmp / "watched.py").write_text(WATCHED)
        path = [str(ROOT)]
        if window:
            (tmp / "view").mkdir()
            (tmp / "view" / "webview.py").write_text(WEBVIEW)
            path.append(str(tmp / "view"))
        env = {**os.environ, "DJR_A6_AUTOTUNE_HOME": str(tmp / "home"), "PYTHONPATH": os.pathsep.join(path),
               "WINDOW_TOKEN": str(tmp / "token"), "WINDOW_CLOSE": str(tmp / "close")}
        if hangs:
            env["WINDOW_HANGS"] = hangs
        if gtk:
            env["WINDOW_GTK"] = "1"
        self.proc = subprocess.Popen(
            [*wrap, sys.executable, str(tmp / "watched.py"), str(self.trace), "serve", "--sim", "--port", str(self.port),
             *([] if window else ["--no-window"])],
            # a test run may itself have been started with a closed terminal ignored
            preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_DFL),
            cwd=str(ROOT), env=env, stdout=open(tmp / "out.txt", "w"), stderr=subprocess.STDOUT)
        end = time.time() + 30
        self.token = None
        while self.token is None:
            assert time.time() < end and self.proc.poll() is None, (tmp / "out.txt").read_text()
            time.sleep(0.05)
            try:
                if window:
                    self.token = (tmp / "token").read_text() or None
                else:
                    text = (tmp / "out.txt").read_text()
                    code = text.split("Browser pairing code:", 1)[1].split()[0]
                    self.token = self.post("/api/pair", {"code": code})["token"]
            except (OSError, IndexError):
                pass
        self.sockets = []

    def post(self, path, body=None, timeout=30):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body or {}).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-DJR-Token": self.token or ""})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raise Refused(f"{path}: {e.code} {e.read().decode()}") from None

    def open_page(self):
        """A page that is open and never answers a close: a tablet that fell asleep."""
        s = socket.create_connection(("127.0.0.1", self.port), timeout=10)
        s.sendall(f"GET /ws?window=w{len(self.sockets)} HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nUpgrade: websocket\r\n"
                  "Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        assert b"101" in s.recv(200)
        self.sockets.append(s)

    def half_request(self):
        """A request that never comes in whole: the server waits for it while it closes."""
        s = socket.create_connection(("127.0.0.1", self.port), timeout=10)
        s.sendall(f"POST /api/status HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nX-DJR-Token: {self.token}\r\n"
                  "Content-Type: application/json\r\nContent-Length: 50\r\n\r\n{".replace("/api/status", "/api/axes/Z/jog").encode())
        self.sockets.append(s)

    def connect(self):
        for left in range(3, -1, -1):  # a busy PC can miss the simulated bus' start
            try:
                self.post("/api/connect", {"interface": "sim://a6x4"})
                break
            except Refused:
                if not left:
                    raise
                time.sleep(0.5)

    def move(self, axis="X"):
        """Connected, one axis on a slow move of 60 mm."""
        self.connect()
        self.post(f"/api/axes/{axis}/arm")
        self.post(f"/api/axes/{axis}/jog", {"distance": 60, "speed": 10})
        time.sleep(0.4)
        assert self.rows()[-1]["busy"]

    def rows(self):
        return [json.loads(x) for x in self.trace.read_text().splitlines() if x.endswith("}")]

    def end(self, how, timeout=20):
        """Seconds until the last motion, until every drive is off, and until the process is gone."""
        t0 = time.time()
        how()
        self.proc.wait(timeout)
        gone = time.time() - t0
        rows = self.rows()
        moving = [r["t"] - t0 for r in rows if r["busy"]]
        on = [r["t"] - t0 for r in rows if r["on"]]
        assert rows[-1].get("closed"), "the process died with the bus open: no ramp, no switch-off"
        return max(moving), max(on), gone

    def close(self):
        for s in self.sockets:
            s.close()
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(10)


@pytest.fixture
def start(tmp_path):
    made = []

    def make(**kw):
        made.append(App(tmp_path, **kw))
        return made[-1]
    yield make
    for a in made:
        a.close()


@pytest.mark.parametrize("sig", ["SIGINT", "SIGTERM", "SIGHUP", "SIGQUIT"])
def test_a_signal_with_a_page_open_stops_the_axis_at_once(start, sig):
    app = start()
    app.open_page()
    app.half_request()
    app.move()
    moving, on, gone = app.end(lambda: app.proc.send_signal(getattr(signal, sig)))
    assert moving < 1.0 and on < 1.5 and gone < 12, (moving, on, gone)


def test_a_vertical_axis_is_not_left_powered_while_open_pages_are_waited_for(start):
    """STOP leaves it holding, so it goes off when the bus closes: that must not wait a minute for a page."""
    app = start()
    for _ in range(3):
        app.open_page()
    app.move("Z")
    moving, on, gone = app.end(lambda: app.proc.send_signal(signal.SIGTERM))
    assert moving < 1.0 and on < 8, (moving, on, gone)


def test_the_terminal_signal_sent_twice_does_not_cut_the_way_out(start):
    """The shell and the kernel both send SIGHUP when a terminal window closes."""
    app = start()
    app.open_page()
    app.move()

    def twice():
        app.proc.send_signal(signal.SIGHUP)
        for _ in range(20):
            time.sleep(0.05)
            if app.proc.poll() is None:
                app.proc.send_signal(signal.SIGHUP)
    moving, on, _ = app.end(twice)
    assert moving < 1.0 and on < 1.5


@pytest.mark.parametrize("window", [False, True], ids=["browser", "window"])
@pytest.mark.parametrize("sig", ["SIGINT", "SIGTERM"])
def test_an_impatient_second_signal_does_not_leave_a_tune_half_undone(start, sig, window):
    """The gains of the cut-off tune go back and the bus is closed, however often Ctrl+C is pressed."""
    app = start(window=window)
    app.open_page()
    app.connect()
    app.post("/api/axes/X/arm")
    app.post("/api/axes/X/recenter")
    run = app.post("/api/tune", {"axes": ["X"], "at_machine": True})["run_id"]
    while not app.rows()[-1]["busy"]:
        time.sleep(0.02)
    time.sleep(0.3)

    def again():
        for _ in range(40):
            if app.proc.poll() is None:
                app.proc.send_signal(getattr(signal, sig))
            time.sleep(0.05)
    app.end(again)
    with open(app.tmp / "home" / "data" / "sim" / "runs" / run / "run.json", encoding="utf-8") as fh:
        record = json.load(fh)
    assert record["status"] == "cancelled" and "original gains restored" in record["summary"]["X"]["reason"]


def test_a_signal_with_nothing_connected_ends_it_too(start):
    app = start()
    t0 = time.time()
    app.proc.send_signal(signal.SIGTERM)
    app.proc.wait(10)
    assert time.time() - t0 < 8


def test_ctrl_c_ends_an_app_that_a_script_started_in_the_background(start):
    """The shell starts `serve &` with Ctrl+C ignored: kill -INT still has to end it."""
    app = start(wrap=("env", "--ignore-signal=INT"))
    app.move()
    moving, on, _ = app.end(lambda: app.proc.send_signal(signal.SIGINT))
    assert moving < 1.0 and on < 1.5


def test_nohup_still_keeps_the_app_running(start):
    app = start(wrap=("nohup",))
    app.move()
    app.proc.send_signal(signal.SIGHUP)
    time.sleep(0.5)
    assert app.proc.poll() is None and app.rows()[-1]["busy"]
    app.end(lambda: app.proc.send_signal(signal.SIGTERM))


def test_closing_the_apps_window_with_a_browser_also_open(start):
    app = start(window=True)
    app.open_page()
    app.move()
    moving, on, gone = app.end((app.tmp / "close").touch)
    assert moving < 1.0 and on < 1.5 and gone < 12, (moving, on, gone)


@pytest.mark.parametrize("gtk", [False, True], ids=["busy toolkit", "GTK"])
@pytest.mark.parametrize("sig", ["SIGINT", "SIGTERM", "SIGHUP"])
def test_a_signal_while_the_apps_window_is_open(start, sig, gtk):
    """The toolkit holds the main thread, so a plain Python handler may never run. Or it takes the
    wakeup descriptor for itself, and then only a handler runs."""
    app = start(window=True, gtk=gtk)
    app.open_page()
    app.move()
    moving, on, gone = app.end(lambda: app.proc.send_signal(getattr(signal, sig)))
    assert moving < 1.0 and on < 1.5 and gone < 12, (moving, on, gone)


@pytest.mark.parametrize("hangs", ["open", "destroy"])
def test_a_window_that_does_not_close_cannot_keep_the_drives_on(start, hangs):
    app = start(window=True, hangs=hangs)
    app.move("Z")
    moving, on, _ = app.end(lambda: app.proc.send_signal(signal.SIGTERM), timeout=30)
    assert moving < 1.0 and on < 15, (moving, on)


def test_a_page_cannot_start_the_machine_again_while_the_window_closes(start):
    app = start(window=True, hangs="open")
    app.move()
    app.proc.send_signal(signal.SIGTERM)
    time.sleep(0.6)
    for path, body in (("/api/clear_stop", {}), ("/api/axes/X/arm", {}), ("/api/axes/X/jog", {"distance": 60, "speed": 10})):
        with pytest.raises(Refused, match="closing"):
            app.post(path, body)
    app.post("/api/stop")  # never refused
    moving, on, _ = app.end(lambda: None, timeout=30)
    assert moving < 0 and app.rows()[-2]["stop"]


def test_a_request_that_waited_its_turn_is_refused_too():
    """Accepted before the app was told to end, run after: a Clear stop would take the closing stop back."""
    import asyncio
    import threading

    from server_harness import Harness, run

    from djr_a6_autotune.server import app as app_mod

    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            hold = threading.Event()
            urgent = h.app[app_mod._URGENT]
            busy = [urgent.submit(hold.wait) for _ in range(urgent._max_workers)]
            late = asyncio.ensure_future(h.post("/api/clear_stop", expect=409))
            await asyncio.sleep(0.1)
            h.app[app_mod._HUB].closing = True
            h.service.stop()
            hold.set()
            assert "closing" in str(await late)
            assert h.service.status()["bus"]["stop_latched"] and all(b.result() for b in busy)
    run(go())


def test_nothing_can_start_again_once_the_app_is_closing():
    """A Clear stop or a jog that was already on its way in when the app was told to end."""
    from server_harness import Harness, run

    from djr_a6_autotune.server import app as app_mod

    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            await h.app.shutdown()
            for path, body in (("/api/clear_stop", {}), ("/api/axes/X/arm", {}), ("/api/axes/X/jog", {"distance": 5.0})):
                r = await h.client.post(path, json=body, headers={app_mod.TOKEN_HEADER: h.app[app_mod.TOKEN_KEY]})
                assert r.status == 409 and "closing" in (await r.json())["error"], path
            r = await h.client.post("/api/stop", json={})  # a STOP is never refused
            assert r.status == 200
            assert h.service.status()["bus"]["stop_latched"]
    run(go())


@pytest.mark.parametrize("window", [False, True], ids=["browser", "window"])
def test_after_quit_nothing_can_start_again(start, window):
    app = start(window=window)
    app.connect()
    app.post("/api/quit", {"release_bus": False})
    with pytest.raises(Refused, match="closing"):
        app.post("/api/connect", {"interface": "sim://a6x4"})
    app.proc.wait(15)
