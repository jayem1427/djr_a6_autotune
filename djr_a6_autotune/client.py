"""The shared client of the running app, for the CLI and the MCP server.

``djr_a6_autotune status``, ``runs``, ``marks``, ``propose`` and the rest, and
every MCP tool, are HTTP calls to the app already running on this PC
(127.0.0.1). They hold no bus and no engine. They can read, mark steps, make a
proposal and stop. They cannot move an axis or write to a drive:

* ``AppClient`` only calls the routes in ``ROUTES`` and never asks for the
  session token;
* every request says ``X-DJR-Client: cli`` or ``mcp``, and the app refuses such
  a request on any other route (server/app.py, ``CLIENT_ROUTES``);
* a proposal waits on the Tune screen until the person at the machine ticks
  and presses Start.

``Tools`` turns the app's JSON into the trimmed shapes both front ends return
(``--json`` on the CLI, the tool result over MCP). Field names are a contract:
add fields, never rename them.
"""

from __future__ import annotations

import asyncio
from contextlib import aclosing
import http.client
import json
import re
import socket
from typing import Any, AsyncIterator, Callable, Dict, List, Optional
from urllib.parse import quote, urlencode

DEFAULT_PORT = 8765
CLIENTS = ("cli", "mcp")

# Every route a client may call. The same list as CLIENT_ROUTES in
# server/app.py (tests/server/test_mcp.py compares them).
ROUTES = {
    ("GET", "/api/status"),
    ("GET", "/api/runs"),
    ("GET", "/api/runs/{id}"),
    ("GET", "/api/runs/{id}/feedback"),
    ("GET", "/api/runs/{id}/feedback/limits"),
    ("GET", "/api/axes/{axis}/params"),
    ("GET", "/api/axes/{axis}/backups"),
    ("GET", "/api/axes/{axis}/preview"),
    ("GET", "/api/proposals/{id}"),
    ("POST", "/api/runs/{id}/feedback"),
    ("DELETE", "/api/runs/{id}/feedback/{axis}/{step}"),
    ("POST", "/api/proposals"),
    ("POST", "/api/stop"),
    ("GET", "/ws"),  # the event stream, read-only (watch, wait_for_run, wait_for_proposal)
}

TRACE_POINTS = 200
WAIT_DEFAULT_S = 50.0  # under the usual 60 s tool-call limit of an MCP client
WAIT_MAX_S = 600.0
PROPOSAL_REREAD_S = 5.0  # a waiting proposal is read again this often (expiry)
WAIT_EVENTS = 40
SPECTRUM_PEAKS = 8
RUNS_MAX = 100
KINDS = ("ringing", "hiss", "whine", "rough", "fine")
SEVERITIES = ("slight", "bad")


class AppError(Exception):
    """The app refused. The message is for the user. ``code`` is the CLI exit code."""

    code = 1


class AppNotRunning(AppError):
    """Nothing answers on the port, or it is not this app."""

    code = 3


class AppClient:
    """HTTP calls to the app on 127.0.0.1, limited to ``ROUTES``.

    ``call`` blocks (the CLI); ``acall`` runs it on a worker thread (MCP).
    """

    def __init__(self, port: int = DEFAULT_PORT, client: str = "cli", timeout_s: float = 30.0) -> None:
        if client not in CLIENTS:
            raise ValueError(f"client must be one of {', '.join(CLIENTS)}")
        self.port = int(port)
        self.client = client
        self.timeout_s = timeout_s
        self.base = f"http://127.0.0.1:{self.port}"  # this PC only, not configurable

    def call(self, method: str, route: str, body: Any = None, query: Optional[Dict[str, Any]] = None, **parts: Any) -> Any:
        if (method, route) not in ROUTES:
            raise AppError(f"{method} {route} is not available {'over MCP' if self.client == 'mcp' else 'from the CLI'}. Use the app.")
        path = re.sub(r"\{(\w+)\}", lambda m: _segment(parts[m.group(1)]), route)
        if query:
            path += "?" + urlencode({k: str(v) for k, v in query.items()})
        headers = {"X-DJR-Client": self.client, "Accept": "application/json"}
        payload = None
        if body is not None:
            payload = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout_s)
        try:
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
        except (socket.timeout, TimeoutError):
            # Something listens but did not answer: busy, not absent. A stop
            # sent now may still arrive, so this is not "start it first".
            raise AppError(f"the app on {self.base} did not answer within {self.timeout_s:g} s") from None
        except (OSError, http.client.HTTPException) as exc:
            raise AppNotRunning(f"the app is not answering on {self.base} ({exc.__class__.__name__}). Start it first.") from None
        finally:
            conn.close()
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            if resp.status >= 400:
                raise AppError(f"refused ({resp.status})") from None
            raise AppNotRunning(f"the program on {self.base} is not DJR A6 Autotune") from None
        if resp.status >= 400:
            raise AppError(str((data if isinstance(data, dict) else {}).get("error") or f"refused ({resp.status})"))
        return data

    async def events(self, ready: Optional[Callable[[], Any]] = None) -> AsyncIterator[Dict[str, Any]]:
        """Every app event, in order, from the read-only stream. The first one
        is a ``state`` (the status now). ``ready`` runs once the stream is open,
        so a check made in it cannot miss an event that follows."""
        if ("GET", "/ws") not in ROUTES:  # pragma: no cover - the list is fixed
            raise AppError("the event stream is not available")
        import aiohttp  # noqa: PLC0415 - a dependency of the app

        url = f"{self.base}/ws"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.ws_connect(url, headers={"X-DJR-Client": self.client}, heartbeat=10.0,
                                              max_msg_size=16 * 1024 * 1024) as ws:
                    if ready is not None:
                        await asyncio.to_thread(ready)
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            try:
                                event = json.loads(msg.data)
                            except ValueError:
                                continue
                            if isinstance(event, dict):
                                yield event
                        elif msg.type in (aiohttp.WSMsgType.ERROR, aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.CLOSE):
                            break
        except aiohttp.WSServerHandshakeError as exc:
            raise AppError(f"the app refused the event stream ({exc.status})") from None
        except (aiohttp.ClientError, OSError) as exc:
            raise AppNotRunning(f"the app is not answering on {self.base} ({exc.__class__.__name__}). Start it first.") from None
        raise AppNotRunning("the app closed the event stream (it quit, or this reader fell behind)")

    async def acall(self, method: str, route: str, body: Any = None, query: Optional[Dict[str, Any]] = None, **parts: Any) -> Any:
        return await asyncio.to_thread(self.call, method, route, body, query, **parts)


def _segment(value: Any) -> str:
    """One path segment. A value can never reach another route."""
    text = str(value)
    if text in ("", ".", ".."):
        raise AppError(f"bad name {text!r}")
    return quote(text, safe="")


# --------------------------------------------------------------------------
# Shaping: a run with 40 steps has to fit in one tool result
# --------------------------------------------------------------------------


def _n(value: Any, digits: int = 3) -> Optional[float]:
    return round(float(value), digits) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _metrics(m: Dict[str, Any]) -> Dict[str, Any]:
    """Following error in thousandths of the axis unit, the way the app shows it."""
    k = lambda v: None if v is None else round(float(v) * 1000.0, 2)  # noqa: E731
    return {"error_rms": k(m.get("ferr_rms")), "error_peak": k(m.get("ferr_peak")), "rest_noise_pct": _n(m.get("rest_noise_pct"))}


def _side(side: Any) -> Dict[str, Any]:
    side = side if isinstance(side, dict) else {}
    metrics = side.get("metrics") if isinstance(side.get("metrics"), dict) else {}
    gains = side.get("gains") if isinstance(side.get("gains"), dict) else {
        k: v for k, v in side.items() if isinstance(v, (int, float))
    }
    return {"gains": {k: _n(v) for k, v in gains.items()}, **_metrics(metrics)}


def run_head(run: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: run.get(k) for k in ("run_id", "started", "status", "axes", "mode", "speed_ceiling_hz", "dry_run")}
    if run.get("parent_run"):
        out["parent_run"] = run["parent_run"]
    result = {}
    for axis, s in (run.get("summary") or {}).items():
        if isinstance(s, dict):
            before, after = _side(s.get("before")), _side(s.get("after"))
            result[axis] = {"status": s.get("status"), "error_rms_before": before["error_rms"], "error_rms_after": after["error_rms"]}
    out["result"] = result
    applied = run.get("apply")
    if isinstance(applied, dict) and applied.get("axes"):
        # Apply changes? (issue #18): what the person chose per axis, or "pending".
        out["apply"] = {"state": applied.get("state"), "axes": dict(applied["axes"])}
    return out


STEP_GAINS = ("speed_gain_hz", "pos_gain_rad_s", "integral_ms", "speed_ff_pct", "speed_ff_filter_hz",
              "torque_ff_pct", "torque_filter_hz", "notch_freq_hz", "notch3_hz")


def step_row(m: Dict[str, Any], marks: Dict[Any, Dict[str, Any]]) -> Dict[str, Any]:
    row = {
        "axis": m.get("axis"), "step": m.get("step"), "label": m.get("label"), "verdict": m.get("verdict"),
        "gains": {k: _n(v) for k, v in (m.get("gains") or {}).items() if k in STEP_GAINS},
        **_metrics(m.get("metrics") or {}),
    }
    mark = marks.get((m.get("axis"), m.get("step")))
    if mark:
        row["mark"] = mark_view(mark)
    return row


def mark_view(mark: Dict[str, Any]) -> Dict[str, Any]:
    return {k: mark.get(k) for k in ("axis", "step", "kind", "severity", "note", "source", "t")}


def peaks(spectrum: Any) -> List[Dict[str, Any]]:
    f, a = (spectrum or {}).get("freq_hz") or [], (spectrum or {}).get("amp") or []
    tops = [i for i in range(1, min(len(f), len(a)) - 1) if a[i] is not None and a[i] >= (a[i - 1] or 0) and a[i] > (a[i + 1] or 0)]
    tops.sort(key=lambda i: -a[i])
    return [{"freq_hz": _n(f[i], 1), "amp": float(f"{a[i]:.4g}")} for i in tops[:SPECTRUM_PEAKS]]


def short_trace(trace: Any) -> Dict[str, Any]:
    trace = trace or {}
    n = len(trace.get("ferr") or [])
    every = max(1, -(-n // TRACE_POINTS))
    out: Dict[str, Any] = {"dt_s": _n((trace.get("dt") or 0) * every, 6)}
    for key, digits in (("cmd", 3), ("ferr", 6), ("torque_pct", 2)):
        out[key] = [_n(v, digits) for v in (trace.get(key) or [])[::every]]
    return out


# --------------------------------------------------------------------------
# The calls both front ends make
# --------------------------------------------------------------------------


class Tools:
    """One method per CLI command and MCP tool. Each returns plain JSON data
    and raises AppError with a message for the user."""

    def __init__(self, client: AppClient) -> None:
        self.client = client

    def _ask(self, method: str, route: str, **kw: Any) -> Any:
        return self.client.call(method, route, **kw)

    def status(self) -> Dict[str, Any]:
        st = self._ask("GET", "/api/status")
        bus, tune = st.get("bus") or {}, st.get("tune") or {}
        return {
            "connected": bool(st.get("connected")),
            "simulated": bool(st.get("sim") or bus.get("sim")),
            "stop_latched": bool(bus.get("stop_latched")),
            "stop_reason": bus.get("stop_reason") or "",
            "axes": [{"name": a.get("name"), "unit": a.get("unit"), "armed": bool(a.get("armed")),
                      "fault": bool(a.get("fault")), "tunable": a.get("tunable") is not False} for a in st.get("axes") or []],
            "run": {"run_id": tune.get("run_id"), "axis": tune.get("axis"), "phase": tune.get("phase")} if tune.get("running") else None,
            # A finished run whose new gains wait for Apply changes in the app (issue #18).
            "apply": {"run_id": st["apply"].get("run_id"), "axes": list(st["apply"].get("axes") or [])}
            if isinstance(st.get("apply"), dict) else None,
        }

    def list_runs(self, limit: int = 20, axis: Optional[str] = None) -> Dict[str, Any]:
        rows = self._ask("GET", "/api/runs")
        if axis:
            rows = [r for r in rows if axis in (r.get("axes") or [])]
        return {"runs": [run_head(r) for r in rows[: max(1, min(int(limit), RUNS_MAX))]], "total": len(rows)}

    def get_run(self, run_id: str) -> Dict[str, Any]:
        run = self._ask("GET", "/api/runs/{id}", id=run_id)
        marks = {(m.get("axis"), m.get("step")): m for m in run.get("feedback") or []}
        out = run_head(run)
        out["before_after"] = {
            a: {"before": _side(s.get("before")), "after": _side(s.get("after")), "backup_before": s.get("backup_before") or s.get("backup_name")}
            for a, s in (run.get("summary") or {}).items() if isinstance(s, dict)
        }
        out["steps"] = [step_row(m, marks) for m in run.get("measurements") or []]
        return out

    def get_step(self, run_id: str, axis: str, step: int) -> Dict[str, Any]:
        run = self._ask("GET", "/api/runs/{id}", id=run_id)
        marks = {(m.get("axis"), m.get("step")): m for m in run.get("feedback") or []}
        m = next((m for m in run.get("measurements") or [] if m.get("axis") == axis and m.get("step") == step), None)
        if m is None:
            raise AppError(f"axis {axis} has no step {step} in this run")
        return {
            **step_row(m, marks), "why": m.get("why") or "", "torque_peak_pct": _n((m.get("metrics") or {}).get("torque_peak_pct"), 1),
            "resonance": m.get("resonance"), "spectrum_peaks": peaks(m.get("spectrum")), "trace": short_trace(m.get("trace")),
        }

    def get_params(self, axis: str) -> Dict[str, Any]:
        data = self._ask("GET", "/api/axes/{axis}/params", axis=axis)
        values = data.get("params") or {}
        return {"axis": axis, "params": [
            {"key": p["key"], "label": p.get("label"), "unit": p.get("unit"), "value": values[p["key"]]}
            for p in data.get("schema") or [] if p.get("key") in values
        ]}

    def list_backups(self, axis: str) -> Dict[str, Any]:
        rows = self._ask("GET", "/api/axes/{axis}/backups", axis=axis)
        return {"backups": [{k: b.get(k) for k in ("id", "created", "label")} for b in rows]}

    def list_feedback(self, run_id: str) -> Dict[str, Any]:
        return {"marks": [mark_view(m) for m in self._ask("GET", "/api/runs/{id}/feedback", id=run_id)["marks"]]}

    def mark_step(self, run_id: str, axis: str, step: int, kind: str = "ringing", severity: str = "slight", note: str = "") -> Dict[str, Any]:
        body = {"axis": axis, "step": step, "kind": kind, "severity": severity, "note": note}
        return {"marks": [mark_view(m) for m in self._ask("POST", "/api/runs/{id}/feedback", id=run_id, body=body)["marks"]]}

    def remove_mark(self, run_id: str, axis: str, step: int) -> Dict[str, Any]:
        out = self._ask("DELETE", "/api/runs/{id}/feedback/{axis}/{step}", id=run_id, axis=axis, step=step)
        return {"marks": [mark_view(m) for m in out["marks"]]}

    def limits_from_feedback(self, run_id: str, axis: Optional[str] = None) -> Dict[str, Any]:
        return self._ask("GET", "/api/runs/{id}/feedback/limits", id=run_id, query={"axis": axis} if axis else None)

    def preview_gains(self, axis: str, backup_id: str = "", run_id: str = "", step: Optional[int] = None) -> Dict[str, Any]:
        query = {k: v for k, v in (("backup", backup_id), ("run", run_id), ("step", step)) if v not in ("", None)}
        return self._ask("GET", "/api/axes/{axis}/preview", axis=axis, query=query)

    def propose_retune(self, axis: str, run_id: str,
                       limits: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {"kind": "retune", "axis": axis, "run_id": run_id}
        if limits:
            body["limits"] = limits
        return self._ask("POST", "/api/proposals", body=body)

    def propose_restore(self, axis: str, backup_id: str) -> Dict[str, Any]:
        return self._ask("POST", "/api/proposals", body={"kind": "restore", "axis": axis, "backup_id": backup_id})

    def get_proposal(self, proposal_id: str) -> Dict[str, Any]:
        return self._ask("GET", "/api/proposals/{id}", id=proposal_id)

    def stop(self) -> Dict[str, Any]:
        self._ask("POST", "/api/stop")
        return {"stopped": True}

    # -- waiting on the person at the machine (MCP cannot stream) -------------

    def wait_for_run(self, run_id: str = "", timeout_s: float = WAIT_DEFAULT_S) -> Dict[str, Any]:
        return asyncio.run(self.await_run(run_id, timeout_s))

    def wait_for_proposal(self, proposal_id: str, timeout_s: float = WAIT_DEFAULT_S) -> Dict[str, Any]:
        return asyncio.run(self.await_proposal(proposal_id, timeout_s))

    # The MCP server awaits these on its own event loop. Run on a worker
    # thread, each wait held a thread of the shared pool for up to 600 s, and
    # enough open waits kept the stop tool waiting for a free thread.
    async def await_run(self, run_id: str = "", timeout_s: float = WAIT_DEFAULT_S) -> Dict[str, Any]:
        return await self._wait_run(run_id, _clamp_wait(timeout_s))

    async def await_proposal(self, proposal_id: str, timeout_s: float = WAIT_DEFAULT_S) -> Dict[str, Any]:
        return await self._wait_proposal(proposal_id, _clamp_wait(timeout_s))

    async def _wait_run(self, run_id: str, timeout_s: float) -> Dict[str, Any]:
        seen: List[Dict[str, Any]] = []
        start: Dict[str, Any] = {}
        box: Dict[str, Any] = {"run_id": run_id, "finished": None}

        async def follow() -> None:
            first = True
            async with aclosing(self.client.events(ready=lambda: start.update(self.status()))) as stream:
                async for ev in stream:
                    if first:  # the stream is open and the status was read after it opened
                        first = False
                        run = start.get("run")
                        if not box["run_id"] and run is not None:
                            box["run_id"] = run["run_id"]
                        if run is None or run.get("run_id") != box["run_id"]:
                            return  # not running: finished already, or never started
                    if ev.get("run_id") in (None, box["run_id"]):
                        line = event_line(ev)
                        if line:
                            seen.append({"type": ev.get("type"), "text": line})
                    if _is(ev, "tune.finished", box["run_id"]):
                        box["finished"] = ev
                        return

        timed_out = False
        try:
            await asyncio.wait_for(follow(), timeout_s)
        except asyncio.TimeoutError:
            timed_out = True
        run_id = box["run_id"]
        out: Dict[str, Any] = {"run_id": run_id or None, "running": timed_out, "timed_out": timed_out,
                               "events": seen[-WAIT_EVENTS:]}
        if not run_id:
            out["reason"] = "no run in progress"
        elif not timed_out:
            try:
                run = await asyncio.to_thread(self._ask, "GET", "/api/runs/{id}", id=run_id)
                out["result"] = run_head(run)
            except AppError as exc:
                out["reason"] = str(exc)
        return out

    async def _wait_proposal(self, proposal_id: str, timeout_s: float) -> Dict[str, Any]:
        box: Dict[str, Any] = {}
        loop = asyncio.get_running_loop()

        def read() -> None:
            box["p"] = self.get_proposal(proposal_id)
            box["at"] = loop.time()

        async def follow() -> None:
            async with aclosing(self.client.events(ready=read)) as stream:
                async for ev in stream:
                    # A proposal event, a stop (it voids the proposal), or every
                    # few seconds on the status ticks: the app only notices an
                    # expiry when the proposal is read.
                    if ((ev.get("type") == "proposal" and ev.get("id") == proposal_id)
                            or ev.get("type") == "stop" or loop.time() - box["at"] >= PROPOSAL_REREAD_S):
                        await asyncio.to_thread(read)
                    if box["p"].get("status") not in ("pending", "starting"):
                        return

        timed_out = False
        try:
            await asyncio.wait_for(follow(), timeout_s)
        except asyncio.TimeoutError:
            timed_out = True
        # Always the state now, not the copy from when the wait began.
        out = dict(await asyncio.to_thread(self.get_proposal, proposal_id))
        out["timed_out"] = timed_out
        return out


def _clamp_wait(value: Any) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return WAIT_DEFAULT_S
    if value != value:  # NaN
        return WAIT_DEFAULT_S
    return max(1.0, min(value, WAIT_MAX_S))


def _is(ev: Dict[str, Any], kind: str, run_id: str) -> bool:
    return ev.get("type") == kind and ev.get("run_id") == run_id


# --------------------------------------------------------------------------
# One line per event (watch, and the events a wait returns)
# --------------------------------------------------------------------------

QUIET = ("state", "scope", "pong")


def event_line(ev: Dict[str, Any]) -> str:
    """The event as one line in the log's voice, or '' for one that says
    nothing to a reader (status ticks, plot data)."""
    kind = ev.get("type", "")
    if kind in QUIET or not kind:
        return ""
    if kind == "log":
        level = ev.get("level", "info")
        return (level.upper() + "  " if level in ("warn", "error") else "") + str(ev.get("message", ""))
    if kind == "stop":
        return f"STOP  {ev.get('reason') or ''}".rstrip()
    if kind == "tune.started":
        req = ev.get("request") or {}
        return f"run {ev.get('run_id')}  started  axes {', '.join(req.get('axes') or [])}  max {ev.get('estimate_s')} s"
    if kind == "tune.progress":
        step = f"  step {ev['step']}/{ev['of']}" if ev.get("step") and ev.get("of") else ""
        return f"{ev.get('axis')}  {ev.get('phase') or ''}{step}  {ev.get('message') or ''}".rstrip()
    if kind == "tune.measurement":
        return ""  # the run's log line for the step says it already; --json keeps the event
    if kind == "tune.finished":
        return f"run {ev.get('run_id')}  finished  {str(ev.get('status') or '').upper()}"
    if kind == "tune.apply":
        axes = ev.get("axes") or {}
        return "apply  " + ", ".join(f"{a} {v}" for a, v in axes.items())
    if kind == "proposal":
        return f"proposal {ev.get('id')}  {ev.get('status')}"
    if kind == "limit":
        return f"{ev.get('axis')}  limit {ev.get('side')}  {'on' if ev.get('active') else 'off'}"
    if kind.endswith(".progress"):
        return f"{kind.split('.')[0]}  {ev.get('message') or ev.get('phase') or ''}".rstrip()
    return kind


def event_json(ev: Dict[str, Any]) -> Dict[str, Any]:
    """The event for --json: traces and spectra left out (``runs step`` has them)."""
    if ev.get("type") == "tune.measurement":
        return {"type": "tune.measurement", "run_id": ev.get("run_id"), **step_row(ev, {}),
                "why": ev.get("why") or "", "resonance": ev.get("resonance")}
    return ev
