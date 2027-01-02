"""aiohttp application: the REST routes and the /ws event stream from
ARCHITECTURE.md, on top of any ``contracts.Service``.

    from djr_a6_autotune.server.app import run
    run(service)                       # blocks; opens a window or a browser tab

The Service methods block (bus scans, SDO traffic, whole test moves), so every
call runs in a thread pool. ``stop`` and ``cancel`` get a pool of their own so
they are never queued behind a slow call. Service events arrive on worker
threads and are handed to the event loop with ``call_soon_threadsafe``.
"""

from __future__ import annotations

import asyncio
import dataclasses
import ipaddress
import json
import logging
import hmac
import inspect
import math
import os
import secrets
import signal
import socket
import sys
import threading
import time
import weakref
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set

from aiohttp import WSMsgType, web

from .proposals import ProposalDesk
from ..contracts import AxisSetup, Follower, IoOutput, LimitInput, MachineSetup, TuneRequest
from ..runlog import stop_source

log = logging.getLogger("djr_a6_autotune.server")

STATIC_DIR = Path(__file__).parent / "static"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]"}

# Per-client backlog of events that must not be dropped (tune.*, limit, stop, log).
MAX_QUEUE = 2000
# Scope batches kept for a client that is not keeping up (about one second).
MAX_SCOPE = 10

_SERVICE = web.AppKey("service", object)
_HUB = web.AppKey("hub", object)
_POOL = web.AppKey("pool", ThreadPoolExecutor)
_URGENT = web.AppKey("urgent", ThreadPoolExecutor)
_SOCKETS = web.AppKey("sockets", weakref.WeakSet)
# Ending the app: how long an open request may still take once the machine is
# stopped. aiohttp's own default is 60 s, and the drives stay powered for it.
SHUTDOWN_WAIT_S = 3.0
# Told to end and still not gone after this long: the next signal kills it.
END_LIMIT_S = 30.0
_DESK = web.AppKey("proposals", ProposalDesk)
# How this process ends itself after Quit: set by run(), absent under tests.
QUIT_HOOK = web.AppKey("quit_hook", object)
TOKEN_KEY = web.AppKey("token", str)
PAIR_KEY = web.AppKey("pairing", object)

# Who may move the machine. Every POST, PUT and DELETE under /api/ needs the
# session token in this header, except the routes in TOKEN_FREE. The token is
# never served over HTTP (since 2027-01-01): the app's own window gets it from
# Python through the web view's bridge (pywebview js_api), and a browser gets
# it from POST /api/pair with the pairing code printed in the terminal the app
# was started from. So a program on this PC (a script, an assistant with a
# shell) cannot read it with one request, as it could from the page before.
TOKEN_HEADER = "X-DJR-Token"
PAIR_ATTEMPTS = 5  # wrong codes before pairing is off until the app restarts
PAIR_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L
TOKEN_FREE = {
    # Anything may make the machine safer.
    ("POST", "/api/stop"): "stop",
    ("POST", "/api/tune/cancel"): "cancel run",
    # The app's own record of a run. The next run still needs the token and the
    # at-the-machine tick, so a mark can never move anything by itself. On the
    # run in progress a mark lowers a gain: there it is refused without the token.
    ("POST", "/api/runs/{id}/feedback"): "mark added to a run",
    ("DELETE", "/api/runs/{id}/feedback/{axis}/{step}"): "mark removed from a run",
    # Asks for something and does nothing. Accepting it needs the token and the
    # at-the-machine tick.
    ("POST", "/api/proposals"): "proposal added",
    # Trades the pairing code from the terminal for the token. Wrong codes are
    # counted; after PAIR_ATTEMPTS pairing is off until the app restarts.
    ("POST", "/api/pair"): "pair a browser",
}
# What a request marked as coming from the command line or the MCP server may
# reach, token or not. Neither asks for the token; this holds even if one had
# it. The label is not a lock (anything can leave it out): the lock is the
# token. The label keeps an honest client inside this list and names it in the log.
CLIENT_HEADER = "X-DJR-Client"
CLIENT_LABELS = ("cli", "mcp")
CLIENT_ROUTES = {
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
    # The event stream, read-only: `djr_a6_autotune watch` and the MCP wait
    # tools. Such a client is a watcher, not a window (EventHub.add).
    ("GET", "/ws"),
}
# Routes that start motion also need {"at_machine": true} in the body: the
# page sends it only when "I am at the machine" is ticked.
AT_MACHINE_ROUTES = {
    "/api/tune", "/api/compare", "/api/head_to_head", "/api/test_move", "/api/fast_capture",
    "/api/proposals/{id}/accept", "/api/io/set",
}


# ---------------------------------------------------------------------------
# JSON
# ---------------------------------------------------------------------------


def _default(obj: Any) -> Any:
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.asdict(obj)
    if hasattr(obj, "tolist"):  # numpy arrays and scalars
        return obj.tolist()
    if isinstance(obj, (set, frozenset, tuple)):
        return list(obj)
    if isinstance(obj, (bytes, bytearray)):
        return obj.hex()
    if isinstance(obj, Path):
        return str(obj)
    raise TypeError(f"not JSON serialisable: {type(obj).__name__}")


def _scrub(obj: Any) -> Any:
    """Replace NaN/inf (not valid JSON) with null."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {str(k): _scrub(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_scrub(v) for v in obj]
    if hasattr(obj, "tolist"):
        return _scrub(obj.tolist())
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return _scrub(dataclasses.asdict(obj))
    return obj


def dumps(obj: Any) -> str:
    try:
        return json.dumps(obj, default=_default, allow_nan=False, separators=(",", ":"))
    except ValueError:
        return json.dumps(_scrub(obj), default=_default, allow_nan=False, separators=(",", ":"))


def _json(data: Any, status: int = 200) -> web.Response:
    return web.Response(text=dumps(data), status=status, content_type="application/json",
                        headers={"Cache-Control": "no-store"})


def _error(message: str, status: int) -> web.Response:
    return _json({"error": message}, status)


# ---------------------------------------------------------------------------
# dict -> contracts dataclasses
# ---------------------------------------------------------------------------


class BadRequest(Exception):
    pass


def _build(cls, data: Any, what: str):
    if not isinstance(data, dict):
        raise BadRequest(f"{what} must be an object")
    names = {f.name for f in dataclasses.fields(cls)}
    unknown = sorted(set(data) - names)
    kwargs = {k: v for k, v in data.items() if k in names}
    try:
        obj = cls(**kwargs)
    except TypeError as exc:
        raise BadRequest(f"{what}: {exc}") from None
    return obj, unknown


def _num(value: Any, what: str, integer: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise BadRequest(f"{what} must be a number")
    if integer and int(value) != value:
        raise BadRequest(f"{what} must be a whole number")
    return int(value) if integer else float(value)


def setup_from_dict(data: Any) -> MachineSetup:
    setup, _ = _build(MachineSetup, data, "setup")
    if not isinstance(setup.name, str) or not isinstance(setup.interface, str):
        raise BadRequest("setup: name and interface must be text")
    setup.cycle_us = _num(setup.cycle_us, "cycle_us", integer=True)
    if not isinstance(setup.axes, list):
        raise BadRequest("setup: axes must be a list")
    axes: List[AxisSetup] = []
    for i, raw in enumerate(setup.axes):
        axis, _ = _build(AxisSetup, raw, f"axes[{i}]")
        label = axis.name if isinstance(axis.name, str) and axis.name else f"axes[{i}]"
        if not isinstance(axis.name, str):
            raise BadRequest(f"{label}: name must be text")
        if axis.unit not in ("mm", "deg"):
            raise BadRequest(f"{label}: unit must be mm or deg")
        axis.slave = _num(axis.slave, f"{label}: slave", integer=True)
        axis.direction = _num(axis.direction, f"{label}: direction", integer=True)
        for f in ("counts_per_unit", "travel_neg", "travel_pos", "max_vel", "max_accel", "max_jerk", "ferr_trip"):
            setattr(axis, f, _num(getattr(axis, f), f"{label}: {f}"))
        axis.vertical = bool(axis.vertical)
        if not isinstance(axis.limit_inputs, list):
            raise BadRequest(f"{label}: limit_inputs must be a list")
        inputs: List[LimitInput] = []
        for j, li_raw in enumerate(axis.limit_inputs):
            li, _ = _build(LimitInput, li_raw, f"{label}: limit_inputs[{j}]")
            li.bit = _num(li.bit, f"{label}: limit input bit", integer=True)
            if li.side not in ("neg", "pos", "both"):
                raise BadRequest(f"{label}: limit input side must be neg, pos or both")
            li.active_high = bool(li.active_high)
            li.label = str(li.label or "")
            if li.side_dir is not None:
                li.side_dir = _num(li.side_dir, f"{label}: limit input side_dir", integer=True)
            if li.source_slave is not None:
                li.source_slave = _num(li.source_slave, f"{label}: limit input drive", integer=True)
                if li.source_slave < 0:
                    raise BadRequest(f"{label}: limit input drive must be a bus position, 0 or more")
                if li.source_slave == axis.slave:
                    li.source_slave = None  # the axis' own drive is the default
            inputs.append(li)
        axis.limit_inputs = inputs
        if not isinstance(axis.followers, list):
            raise BadRequest(f"{label}: followers must be a list")
        followers: List[Follower] = []
        for j, f_raw in enumerate(axis.followers):
            f, _ = _build(Follower, f_raw, f"{label}: followers[{j}]")
            f.slave = _num(f.slave, f"{label}: second drive", integer=True)
            f.direction = _num(f.direction, f"{label}: second drive direction", integer=True)
            if not isinstance(f.limit_inputs, list):
                raise BadRequest(f"{label}: second drive limit_inputs must be a list")
            f_inputs: List[LimitInput] = []
            for k, li_raw in enumerate(f.limit_inputs):
                li, _ = _build(LimitInput, li_raw, f"{label}: second drive limit_inputs[{k}]")
                li.bit = _num(li.bit, f"{label}: limit input bit", integer=True)
                if li.side not in ("neg", "pos", "both"):
                    raise BadRequest(f"{label}: limit input side must be neg, pos or both")
                li.active_high = bool(li.active_high)
                li.label = str(li.label or "")
                if li.side_dir is not None:
                    li.side_dir = _num(li.side_dir, f"{label}: limit input side_dir", integer=True)
                if li.source_slave is not None:
                    li.source_slave = _num(li.source_slave, f"{label}: limit input drive", integer=True)
                    if li.source_slave == f.slave:
                        li.source_slave = None
                f_inputs.append(li)
            f.limit_inputs = f_inputs
            followers.append(f)
        axis.followers = followers
        axis.racking_limit = _num(axis.racking_limit, f"{label}: racking_limit")
        if not isinstance(axis.stimulus, dict):
            raise BadRequest(f"{label}: stimulus must be an object")
        axis.stimulus = {str(k): _num(v, f"{label}: stimulus {k}") for k, v in axis.stimulus.items() if v is not None}
        if not isinstance(axis.brake, bool):
            raise BadRequest(f"{label}: brake must be true or false")
        axis.brake_output = _io_output(axis.brake_output, f"{label}: brake_output") if axis.brake_output is not None else None
        # An emptied field arrives as null: the core default (200 ms).
        axis.brake_release_ms = 0 if axis.brake_release_ms is None else _num(axis.brake_release_ms, f"{label}: brake_release_ms", integer=True)
        axis.brake_engage_ms = 0 if axis.brake_engage_ms is None else _num(axis.brake_engage_ms, f"{label}: brake_engage_ms", integer=True)
        axes.append(axis)
    setup.axes = axes
    if not isinstance(setup.power_outputs, list):
        raise BadRequest("setup: power_outputs must be a list")
    setup.power_outputs = [_io_output(o, f"power_outputs[{i}]") for i, o in enumerate(setup.power_outputs)]
    return setup


def _io_output(raw: Any, what: str) -> IoOutput:
    """An I/O module output: {"position": N, "bit": N, "label": "..."} (issue #31)."""
    out, _ = _build(IoOutput, raw, what)
    out.position = _num(out.position, f"{what}: position", integer=True)
    out.bit = _num(out.bit, f"{what}: bit", integer=True)
    if not isinstance(out.label, str):
        raise BadRequest(f"{what}: label must be text")
    return out


def tune_request_from_dict(data: Any) -> TuneRequest:
    if isinstance(data, dict) and "profile" in data:
        raise BadRequest(
            "tune request: profiles were removed. Raise the speed gain ceiling with "
            "options.speed_gain_max_hz (default 120 Hz) instead"
        )
    req, _ = _build(TuneRequest, data, "tune request")
    if not isinstance(req.axes, list) or not all(isinstance(a, str) for a in req.axes):
        raise BadRequest("tune request: axes must be a list of axis names")
    if req.mode not in ("sequential", "simultaneous", "interpolation"):
        raise BadRequest("tune request: mode must be sequential, simultaneous or interpolation")
    req.dry_run = bool(req.dry_run)
    if not isinstance(req.options, dict):
        raise BadRequest("tune request: options must be an object")
    if not isinstance(req.parent_run, str):
        raise BadRequest("tune request: parent_run must be a run id")
    return req


# ---------------------------------------------------------------------------
# Event fan-out
# ---------------------------------------------------------------------------


class _Client:
    """One WebSocket. 'state' keeps only the newest, 'scope' keeps the last few,
    everything else is queued in order up to MAX_QUEUE."""

    def __init__(self, window: str = "", watcher: bool = False) -> None:
        self.window = window
        self.watcher = watcher  # the CLI or MCP following events: never counts as a window
        self.state: Optional[str] = None
        self.scope: List[str] = []
        self.queue: List[str] = []
        self.dropped = 0
        self.wake = asyncio.Event()
        self.overflow = False

    def push(self, kind: str, text: str) -> None:
        if kind == "state":
            self.state = text
        elif kind == "scope":
            self.scope.append(text)
            if len(self.scope) > MAX_SCOPE:
                del self.scope[0]
                self.dropped += 1
        else:
            if len(self.queue) >= MAX_QUEUE:
                self.overflow = True
            else:
                self.queue.append(text)
        self.wake.set()

    def take(self) -> List[str]:
        out = self.queue
        self.queue = []
        out.extend(self.scope)
        self.scope = []
        if self.state is not None:
            out.append(self.state)
            self.state = None
        self.wake.clear()
        return out


class EventHub:
    """Bridges Service.subscribe (any thread) to the WebSocket clients (loop thread)."""

    def __init__(self, service: Any) -> None:
        self._service = service
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._clients: List[_Client] = []
        self.jogs: Dict[str, Optional[str]] = {}  # axis -> window of its last jog
        self._unsubscribe: Optional[Callable[[], None]] = None
        self._closed = False
        self.closing = False  # the app was told to end: only a STOP is taken any more

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._unsubscribe = self._service.subscribe(self._on_event)

    def stop(self) -> None:
        self._closed = self.closing = True
        if self._unsubscribe is not None:
            try:
                self._unsubscribe()
            except Exception:  # pragma: no cover
                log.exception("unsubscribe failed")
            self._unsubscribe = None
        for c in self._clients:
            c.wake.set()

    # Called on whatever thread the service emits from.
    def _on_event(self, event: Dict[str, Any]) -> None:
        loop = self._loop
        if loop is None or self._closed or loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(self._dispatch, event)
        except RuntimeError:  # loop shut down between the check and the call
            pass

    def emit(self, event: Dict[str, Any]) -> None:
        """Send an event of the server's own to every page. Any thread."""
        self._on_event(event)

    def emit_log(self, level: str, message: str) -> None:
        self.emit({"type": "log", "level": level, "message": message, "t": 0})

    def _dispatch(self, event: Dict[str, Any]) -> None:
        if not self._clients:
            return
        try:
            text = dumps(event)
        except Exception:
            log.exception("dropping an event that cannot be serialised")
            return
        kind = event.get("type", "") if isinstance(event, dict) else ""
        for c in self._clients:
            if c.watcher and kind == "scope":
                continue  # 50 Hz plot data: of no use to a watcher
            c.push(kind, text)

    def has_window(self, window: str) -> bool:
        return any(c.window == window for c in self._clients)

    @property
    def empty(self) -> bool:
        """No page open. A CLI or MCP watcher is not a page."""
        return not any(not c.watcher for c in self._clients)

    def add(self, window: str = "", watcher: bool = False) -> _Client:
        c = _Client("" if watcher else window, watcher)
        self._clients.append(c)
        return c

    def remove(self, c: _Client) -> None:
        if c in self._clients:
            self._clients.remove(c)

    @property
    def closed(self) -> bool:
        return self._closed


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------


def _host_only(value: str) -> str:
    """A Host value or --allowed-host name without its port. IPv6 comes back
    bracketed and in its short form, however it was written."""
    value = value.strip().lower()
    if value.startswith("["):
        address = value[1:].split("]")[0]
    elif value.count(":") > 1:  # a bare IPv6 address: no port to cut off
        address = value
    else:
        return value.split(":")[0]
    try:
        address = ipaddress.IPv6Address(address).compressed
    except ValueError:
        pass
    return f"[{address}]"


def _route_key(request: web.Request):
    info = request.match_info
    route = getattr(info, "route", None)
    resource = getattr(route, "resource", None) if route is not None else None
    canonical = getattr(resource, "canonical", request.path) if resource is not None else request.path
    return (request.method, canonical)


def _has_token(request: web.Request) -> bool:
    given = request.headers.get(TOKEN_HEADER, "")
    return hmac.compare_digest(given.encode(), request.app[TOKEN_KEY].encode())


def _client(request: web.Request) -> str:
    """'cli' or 'mcp' when the request says so, else ''."""
    label = request.headers.get(CLIENT_HEADER, "").strip().lower()
    return label if label in CLIENT_LABELS else ""


def _source(request: web.Request) -> str:
    """Who made a mark or a proposal: the app's own page has the token and no
    client label; anything else is the CLI or MCP (unlabelled counts as MCP)."""
    label = _client(request)
    return "ui" if _has_token(request) and not label else (label or "mcp")


# Log lines for the write routes the CLI and MCP may use.
CLIENT_SAID = {
    "/api/runs/{id}/feedback": "mark a step",
    "/api/runs/{id}/feedback/{axis}/{step}": "remove a mark",
    "/api/proposals": "propose",
}
WILDCARD_HOSTS = {"0.0.0.0", "::", "[::]", ""}


def allowed_hosts_for(bound_host: str, extra: Optional[Sequence[str]] = None) -> Set[str]:
    """The Host header values the server answers (DNS rebinding guard).

    Bound to loopback: the loopback names. Bound to one address: that
    address and this PC's host names. Bound to every address (0.0.0.0, ::):
    only with ``extra`` (``--allowed-host``) named, because the server cannot
    know which names the other PCs will use. ``extra`` is always added.
    Raises ValueError for a wildcard bind with no ``extra``.
    """
    names = {_host_only(h) for h in (extra or []) if h and h.strip()}
    bound = (bound_host or "").strip().lower()
    if bound in LOOPBACK_HOSTS:
        return set(LOOPBACK_HOSTS) | names
    if bound in WILDCARD_HOSTS:
        if not names:
            raise ValueError(
                f"listening on every address ({bound_host or 'all'}) needs --allowed-host "
                "with the host name or address used on the other PC (repeatable). "
                "Requests to any other name are refused."
            )
        return set(LOOPBACK_HOSTS) | names
    out = {_host_only(bound)} | names
    try:
        hostname = socket.gethostname().lower()
        out |= {hostname, socket.getfqdn().lower(), hostname.split(".")[0] + ".local"}
    except OSError:
        pass
    return {h for h in out if h}


def _same_origin(origin: str, host: str) -> bool:
    """Origin is http:// or https:// and exactly this Host. The scheme counts:
    "evil://localhost:8765" and "null" are another origin."""
    scheme, sep, rest = origin.partition("://")
    return bool(sep) and scheme.lower() in ("http", "https") and rest.lower() == host.lower()


def _make_guard(bound_host: str, allowed_hosts: Optional[Sequence[str]] = None):
    """This server moves machines. Refuse requests another web page could forge:
    a Host header that is not ours (DNS rebinding) and cross-origin writes or
    WebSockets. Which Host values count as ours: allowed_hosts_for()."""
    allowed = allowed_hosts_for(bound_host, allowed_hosts)

    @web.middleware
    async def guard(request: web.Request, handler):
        host = request.headers.get("Host", "")
        if _host_only(host) not in allowed:
            return _error("Unexpected Host header", 403)
        origin = request.headers.get("Origin")
        is_ws = request.path == "/ws"
        checked = is_ws or request.method not in ("GET", "HEAD", "OPTIONS")
        if origin is not None and checked and not _same_origin(origin, host):
            return _error("Cross-origin request refused", 403)
        if request.path.startswith("/api/") and request.method in ("POST", "PUT") and request.can_read_body:
            if request.content_type != "application/json":
                return _error("Send JSON (Content-Type: application/json)", 415)
        label = _client(request)
        if label:
            key = _route_key(request)
            if key not in CLIENT_ROUTES:
                return _error(f"Not available {'over MCP' if label == 'mcp' else 'from the CLI'}. Use the app.", 403)
            log.info("via %s: %s %s", label.upper(), request.method, request.path)
            if request.method != "GET" and key != ("POST", "/api/stop"):  # the stop's own line names the client
                request.app[_HUB].emit_log("info", f"{label.upper()}  {CLIENT_SAID.get(key[1], key[1])}")
        if request.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
            if _route_key(request) not in TOKEN_FREE:
                if not _has_token(request):
                    return _error(
                        "Refused: request not from the app's own page "
                        f"(missing or wrong {TOKEN_HEADER}). Reload the page.",
                        403,
                    )
        return await handler(request)

    return guard


@web.middleware
async def _errors(request: web.Request, handler):
    try:
        return await handler(request)
    except web.HTTPException as exc:
        if request.path.startswith("/api/") and exc.status >= 400:
            return _error(exc.reason or "error", exc.status)
        raise
    except BadRequest as exc:
        return _error(str(exc), 400)
    except (KeyError, LookupError) as exc:
        msg = exc.args[0] if exc.args and isinstance(exc.args[0], str) else str(exc)
        return _error(msg or "Not found", 404)
    except (ValueError, TypeError) as exc:
        return _error(str(exc) or "Bad request", 400)
    except NotImplementedError as exc:
        return _error(str(exc) or "Not supported by this service", 501)
    except OSError as exc:
        if getattr(exc, "filename", None):  # a file error: the reason, not this PC's paths
            log.info("%s %s: %s", request.method, request.path, exc)
            return _error(exc.strerror or exc.__class__.__name__, 409)
        return _error(str(exc) or exc.__class__.__name__, 409)
    except (RuntimeError, PermissionError) as exc:
        # The service refused: not connected, stop latched, busy, bus error.
        code = getattr(exc, "code", None)
        if isinstance(code, str):  # one the page acts on: "bus_layout_changed"
            extra = getattr(exc, "extra", None)
            return _json({**(extra if isinstance(extra, dict) else {}), "error": str(exc), "code": code}, 409)
        return _error(str(exc) or exc.__class__.__name__, 409)
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001
        log.exception("unhandled error in %s %s", request.method, request.path)
        return _error(f"{exc.__class__.__name__}: {exc}", 500)


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------


async def _call(request: web.Request, fn: Callable, *args, urgent: bool = False, closing_too: bool = False):
    hub = request.app[_HUB]

    def go() -> Any:
        # Looked at when its turn comes, not when it arrived. The machine is
        # being stopped for good: a Clear stop or a jog that was still on its
        # way in must not undo that.
        if hub.closing and not closing_too:
            raise RuntimeError("the app is closing")
        return fn(*args)
    return await asyncio.get_running_loop().run_in_executor(request.app[_URGENT if urgent else _POOL], go)


async def _body(request: web.Request, required: bool = True) -> Any:
    if not request.can_read_body:
        if required:
            raise BadRequest("A JSON body is required")
        return None
    raw = await request.text()
    if not raw.strip():
        if required:
            raise BadRequest("A JSON body is required")
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BadRequest(f"Body is not valid JSON: {exc.msg}") from None


def _svc(request: web.Request) -> Any:
    return request.app[_SERVICE]


def _axis(request: web.Request) -> str:
    return request.match_info["axis"]


async def interfaces(request):
    return _json(await _call(request, _svc(request).interfaces))


async def scan(request):
    body = await _body(request)
    iface = body.get("interface") if isinstance(body, dict) else None
    if not isinstance(iface, str) or not iface:
        raise BadRequest("interface is required")
    power = body.get("power_outputs")
    if power is None:
        return _json(await _call(request, _svc(request).scan, iface))
    if not isinstance(power, list):
        raise BadRequest("power_outputs must be a list of {position, bit}")
    # Outputs named here (not the saved ones) could be any output of the
    # machine (a spindle, a clamp), held on for the scan: a person must be there.
    if power and not iface.startswith("sim://"):
        _require_at_machine(body)
    return _json(await _call(request, _svc(request).scan, iface, power))


async def io_list(request):
    fn = getattr(_svc(request), "io_list", None)
    if fn is None:
        raise BadRequest("this server has no bus")
    return _json(await _call(request, fn))


async def io_set(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("body must be an object")
    _require_at_machine(body)
    fn = getattr(_svc(request), "io_set", None)
    if fn is None:
        raise BadRequest("this server has no bus")
    position = _num(body.get("position"), "position", integer=True)
    bit = _num(body.get("bit"), "bit", integer=True)
    on = body.get("on")
    if not isinstance(on, bool):
        raise BadRequest("on must be true or false")
    await _call(request, fn, position, bit, on)
    return _json({"ok": True})


async def connect(request):
    body = await _body(request, required=False)
    svc = _svc(request)
    if body is not None:
        if not isinstance(body, dict):
            raise BadRequest("connect: the body must be an object")
        if set(body) - {"accept_bus_layout", "at_machine"} == {"interface"}:
            # Only the port: the saved setup is used on it.
            if not isinstance(body["interface"], str) or not body["interface"]:
                raise BadRequest("interface must be the name of a network interface")
            saved = await _setup_for(request, body["interface"])
            setup = dataclasses.replace(saved, interface=body["interface"])
        elif not isinstance(body.get("axes"), list):
            # A partial body once replaced the saved setup with an empty machine.
            raise BadRequest(
                'connect needs a whole setup (with its axes), or only {"interface": "<name>"} '
                "to use the saved setup. Nothing was changed."
            )
        else:
            setup = setup_from_dict(body)
            await _keep_saved_outputs(request, body, setup)
    else:
        setup = await _call(request, svc.get_setup)
    await _check_new_power_outputs(request, body, setup)
    if isinstance(body, dict) and "accept_bus_layout" in body:
        # Connecting to a bus laid out differently: each axis was checked at
        # the machine. Only the layout_token of the refusal is accepted, so a
        # bus changed again since is refused again.
        token = body["accept_bus_layout"]
        if not isinstance(token, str) or not token:
            raise BadRequest("accept_bus_layout must be the layout_token of the bus_layout_changed answer")
        if not setup.interface.startswith("sim://"):
            _require_at_machine(body)
        await _call(request, svc.connect, setup, token)
    else:
        await _call(request, svc.connect, setup)
    return _json(await _call(request, svc.status))


async def disconnect(request):
    svc = _svc(request)
    await _call(request, svc.disconnect)
    return _json(await _call(request, svc.status))


async def bus_handover(request):
    fn = getattr(_svc(request), "bus_handover", None)
    if fn is None:  # demo and replay services have no bus to hand over
        return _json({"supported": False, "relevant": False, "installed": False, "holder": "free"})
    return _json(await _call(request, fn))


async def bus_take(request):
    fn = getattr(_svc(request), "take_bus", None)
    if fn is None:
        raise BadRequest("this server has no real bus")
    return _json(await _call(request, fn))


async def bus_give(request):
    fn = getattr(_svc(request), "give_bus", None)
    if fn is None:
        raise BadRequest("this server has no real bus")
    return _json(await _call(request, fn))


async def quit_app(request):
    """Quit: stop, switch every drive off, close the interface, optionally hand
    the bus back to LinuxCNC, then end this process."""
    body = await _body(request, required=False)
    release = bool(body.get("release_bus")) if isinstance(body, dict) else False
    svc = _svc(request)
    fn = getattr(svc, "quit", None)
    if fn is None:  # demo and replay services: nothing to make safe
        result: Dict[str, Any] = {"released": False, "bus_error": "", "was_connected": False}
        if callable(getattr(svc, "stop", None)):
            await _call(request, _stop_with(svc, "quit"), urgent=True)
    else:
        result = await _call(request, fn, release)
    hook = request.app.get(QUIT_HOOK)
    if callable(hook):
        request.app[_HUB].closing = True
        # After the answer is on its way: the page shows "the app has quit".
        asyncio.get_running_loop().call_later(0.4, hook)
    return _json({"ok": True, "exiting": callable(hook), **result})


async def system_check(request):
    """What real drives need from this PC, each as ok / warn / fail. Reads only."""
    fn = getattr(_svc(request), "system_check", None)
    if fn is None:
        from .. import syscheck  # noqa: PLC0415

        fn = syscheck.check
    return _json(await _call(request, fn))


class Pairing:
    """The browser pairing code: shown only in the terminal the app was
    started from, traded once per browser tab for the session token."""

    def __init__(self) -> None:
        self.code = "".join(secrets.choice(PAIR_ALPHABET) for _ in range(8))
        self.wrong = 0
        self.lock = threading.Lock()

    @property
    def shown(self) -> str:
        return f"{self.code[:4]}-{self.code[4:]}"

    @property
    def locked(self) -> bool:
        return self.wrong >= PAIR_ATTEMPTS

    def check(self, given: Any) -> bool:
        text = "".join(c for c in str(given or "").upper() if c.isalnum())
        with self.lock:
            if self.locked:
                return False
            if hmac.compare_digest(text.encode(), self.code.encode()):
                return True
            self.wrong += 1
            return False


async def pair_state(request):
    """Whether a browser can still pair. Never the code, never the token."""
    pairing = request.app[PAIR_KEY]
    return _json({"pairing": "locked" if pairing.locked else "open", "header": TOKEN_HEADER})


async def pair(request):
    """The pairing code from the terminal for the session token."""
    body = await _body(request)
    pairing = request.app[PAIR_KEY]
    if pairing.locked:
        return _error("Pairing is off after too many wrong codes. Restart the app, or use its own window.", 403)
    if not isinstance(body, dict) or not pairing.check(body.get("code")):
        left = max(0, PAIR_ATTEMPTS - pairing.wrong)
        request.app[_HUB].emit_log("warn", f"pairing  wrong code  {left} tries left")
        return _error(f"Wrong pairing code ({left} tries left). It is printed where the app was started.", 403)
    request.app[_HUB].emit_log("info", "pairing  browser paired")
    return _json({"token": request.app[TOKEN_KEY], "header": TOKEN_HEADER})


async def status(request):
    return _json(await _call(request, _svc(request).status))


async def _keep_saved_outputs(request, body: Dict[str, Any], setup: MachineSetup) -> None:
    """Outputs a body leaves out keep their saved values (issue #31): a
    script or an older page that sends only its axes must not drop the
    contactor or a brake output. Brakes follow the drive (bus position),
    where the brake physically is. An explicit null removes one."""
    saved = await _setup_for(request, setup.interface)
    if "power_outputs" not in body:
        setup.power_outputs = list(saved.power_outputs)
    by_slave = {a.slave: a for a in saved.axes}
    for raw, axis in zip(body.get("axes") or [], setup.axes):
        old = by_slave.get(axis.slave)
        if old is not None and isinstance(raw, dict) and "brake_output" not in raw:
            axis.brake_output = old.brake_output
            axis.brake_release_ms = old.brake_release_ms
            axis.brake_engage_ms = old.brake_engage_ms


async def _check_new_power_outputs(request, body: Any, setup: MachineSetup) -> None:
    """Drive power outputs not yet saved for this interface can be any
    output of the machine (a spindle, a clamp): switching them on, or saving
    them to be switched on at the next connect, needs a person at the
    machine. The simulator needs no tick."""
    if not setup.power_outputs or setup.interface.startswith("sim://"):
        return
    saved = await _setup_for(request, setup.interface)
    pairs = lambda s: sorted((o.position, o.bit) for o in s.power_outputs)  # noqa: E731
    if saved.interface == setup.interface and pairs(saved) == pairs(setup):
        return
    _require_at_machine(body)


async def _setup_for(request, interface):
    """The saved setup of ``interface``: the simulators keep their own."""
    svc = _svc(request)
    fn = getattr(svc, "setup_for", None)  # the demo services keep one setup
    return await (_call(request, fn, interface) if fn else _call(request, svc.get_setup))


async def get_setup(request):
    interface = request.query.get("interface")
    if interface:
        return _json(await _setup_for(request, interface))
    return _json(await _call(request, _svc(request).get_setup))


async def put_setup(request):
    svc = _svc(request)
    body = await _body(request)
    setup = setup_from_dict(body)
    await _keep_saved_outputs(request, body, setup)
    await _check_new_power_outputs(request, body, setup)
    warnings = await _call(request, svc.put_setup, setup)
    return _json({"setup": await _call(request, svc.get_setup), "warnings": list(warnings or [])})


async def import_linuxcnc(request):
    body = await _body(request)
    path = body.get("ini_path") if isinstance(body, dict) else None
    if not isinstance(path, str) or not path.strip():
        raise BadRequest("ini_path is required")
    return _json(await _call(request, _svc(request).import_linuxcnc, path.strip()))


async def linuxcnc_configs(request):
    """LinuxCNC INI files found on this PC, so the UI can offer them instead of asking for a path."""
    fn = getattr(_svc(request), "linuxcnc_configs", None)
    return _json(await _call(request, fn) if fn else [])


async def arm(request):
    out = await _call(request, _svc(request).arm, _axis(request))
    warning = out.get("warning", "") if isinstance(out, dict) else ""
    return _json({"ok": True, **({"warning": warning} if warning else {})})


async def rebase_gang(request):
    return _json(await _call(request, _svc(request).rebase_gang, _axis(request)))


async def sim_push(request):
    """Simulator only: push a drive by hand, as a person would turn a motor."""
    body = await _body(request)
    slave = body.get("slave") if isinstance(body, dict) else None
    distance = body.get("distance") if isinstance(body, dict) else None
    if not isinstance(slave, int) or isinstance(slave, bool) or slave < 0:
        raise BadRequest("slave must be a bus position")
    if not isinstance(distance, (int, float)) or isinstance(distance, bool):
        raise BadRequest("distance must be a number")
    fn = getattr(_svc(request), "sim_push", None)
    if fn is None:
        raise BadRequest("hand push is a simulator feature")
    await _call(request, fn, slave, float(distance))
    return _json({"ok": True})


async def disarm(request):
    await _call(request, _svc(request).disarm, _axis(request))
    return _json({"ok": True})


async def jog(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("Body must be an object")
    distance = _num(body.get("distance"), "distance")
    speed = body.get("speed")
    if speed is not None:
        speed = _num(speed, "speed")
        if speed <= 0:
            raise BadRequest("speed must be greater than zero")
    hold = bool(body.get("hold", False))
    # A jog belongs to the window that asked for it and stops when that window's
    # WebSocket closes. Scripts send no window and are not tied to one.
    window = body.get("window")
    if hold and window is None:
        raise BadRequest("a hold-to-move jog needs the window that holds it")
    hub: EventHub = request.app[_HUB]
    if window is not None and not (isinstance(window, str) and hub.has_window(window)):
        return _error("This window is not connected to the server. Reload the page.", 409)
    axis = _axis(request)
    await _call(request, _svc(request).jog, axis, distance, speed, hold)
    hub.jogs[axis] = window
    if window is not None and not hub.has_window(window):  # closed while starting
        await _call(request, _svc(request).stop_jog, axis, urgent=True)
    return _json({"ok": True})


async def jog_keep(request):
    return _json({"ok": await _call(request, _svc(request).jog_keep, _axis(request), urgent=True)})


async def jog_release(request):
    await _call(request, _svc(request).release_jog, _axis(request), urgent=True)
    return _json({"ok": True})


async def recenter(request):
    await _call(request, _svc(request).recenter, _axis(request))
    return _json({"ok": True})


async def set_window(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("Body must be an object")
    neg = _num(body.get("travel_neg"), "travel_neg")
    pos = _num(body.get("travel_pos"), "travel_pos")
    return _json(await _call(request, _svc(request).set_window, _axis(request), neg, pos))


# Sources the page may name in POST /api/stop (issue #25). Anything else from
# the page counts as "page"; the CLI and MCP are named by their header.
PAGE_STOP_SOURCES = ("button", "esc")


async def _stop_source(request: web.Request) -> str:
    """Where a stop came from, for its log line. Never refuses: a stop with a
    body that cannot be read still stops."""
    label = _client(request)
    if label:
        return label
    if not _has_token(request):
        return "unlabelled"
    try:
        body = await _body(request, required=False)
    except Exception:  # noqa: BLE001 - the stop matters, the label does not
        body = None
    given = body.get("source") if isinstance(body, dict) else None
    return given if given in PAGE_STOP_SOURCES else "page"


def _stop_with(svc: Any, source: str) -> Callable[[], None]:
    """svc.stop(source), or svc.stop() for a service that takes no source."""
    fn = svc.stop
    try:
        inspect.signature(fn).bind(source)
    except (TypeError, ValueError):
        return fn
    return lambda: fn(source)


async def stop(request):
    svc = _svc(request)
    source = await _stop_source(request)
    # Also to stderr (the terminal or the journal): the page's event log is
    # gone once the page reloads, and a new page does not get old lines.
    log.warning("stop requested: %s", stop_source(source))
    await _call(request, _stop_with(svc, source), urgent=True, closing_too=True)
    return _json({"ok": True})


async def clear_stop(request):
    # The latch on the urgent pool (it must never wait behind anything); the
    # drive resets, which can take seconds, on the normal one, so Stop never
    # queues behind them.
    svc = _svc(request)
    await _call(request, svc.clear_latch, urgent=True)
    await _call(request, svc.reset_after_clear)
    return _json({"ok": True})


async def reset_faults(request):
    await _call(request, _svc(request).reset_faults)
    return _json({"ok": True})


async def get_params(request):
    return _json(await _call(request, _svc(request).read_params, _axis(request)))


async def put_params(request):
    body = await _body(request)
    values = body.get("values") if isinstance(body, dict) else None
    if not isinstance(values, dict) or not values:
        raise BadRequest("values must be an object of parameter key to number")
    clean = {str(k): _num(v, f"{k}") for k, v in values.items()}
    return _json(await _call(request, _svc(request).write_params, _axis(request), clean))


async def backups(request):
    return _json(await _call(request, _svc(request).list_backups, _axis(request)))


async def restore(request):
    result = await _call(request, _svc(request).restore_backup, _axis(request), request.match_info["id"])
    return _json(result if result is not None else {"ok": True})


async def algorithms(request):
    fn = getattr(_svc(request), "algorithms", None)
    return _json(await _call(request, fn) if fn else [])


async def save_backup(request):
    body = await _body(request, required=False)
    label = body.get("label") if isinstance(body, dict) else ""
    if label is not None and not isinstance(label, str):
        raise BadRequest("label must be text")
    return _json(await _call(request, _svc(request).save_backup, _axis(request), label or ""))


async def import_presets(request):
    body = await _body(request)
    path = body.get("path") if isinstance(body, dict) else None
    if not isinstance(path, str) or not path.strip():
        raise BadRequest("path is required")
    return _json(await _call(request, _svc(request).import_presets, _axis(request), path.strip()))


async def export_preset(request):
    return _json(await _call(request, _svc(request).export_preset, _axis(request), request.match_info["id"]))


async def rigidity_readout(request):
    return _json(await _call(request, _svc(request).rigidity_readout, _axis(request)))


async def drive_cycles(request):
    fn = getattr(_svc(request), "drive_cycles", None)
    if fn is None:  # demo and replay services have no bus
        raise BadRequest("this server has no bus")
    return _json(await _call(request, fn))


async def fast_capture(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("body must be an object")
    _require_at_machine(body)
    axis = body.get("axis")
    if not isinstance(axis, str) or not axis:
        raise BadRequest("axis is required")
    cycle = _num(body.get("cycle_us"), "cycle_us", integer=True)
    fn = getattr(_svc(request), "fast_capture", None)
    if fn is None:
        raise BadRequest("this server has no bus")
    return _json(await _call(request, fn, axis, cycle))


async def compare(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("body must be an object")
    _require_at_machine(body)
    axis, cands = body.get("axis"), body.get("candidates")
    if not isinstance(axis, str) or not axis:
        raise BadRequest("axis is required")
    if not isinstance(cands, list) or not all(isinstance(c, str) and c for c in cands):
        raise BadRequest("candidates must be a list of backup ids")
    repeats = _num(body.get("repeats", 3), "repeats", integer=True)
    return _json(await _call(request, _svc(request).compare, axis, cands, repeats))


async def head_to_head(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("body must be an object")
    _require_at_machine(body)
    axis, cands = body.get("axis"), body.get("contenders")
    if not isinstance(axis, str) or not axis:
        raise BadRequest("axis is required")
    if not isinstance(cands, list):
        raise BadRequest("contenders must be a list of engines")
    repeats = _num(body.get("repeats", 3), "repeats", integer=True)
    return _json(await _call(request, _svc(request).head_to_head, axis, cands, repeats))


def _require_at_machine(body: Any) -> None:
    if not isinstance(body, dict) or body.get("at_machine") is not True:
        raise BadRequest(
            "Refused: at-the-machine confirmation missing (path clear, E-stop within reach; "
            'send "at_machine": true). No motion.'
        )


def _strip_at_machine(body: Any) -> Any:
    if isinstance(body, dict):
        body = dict(body)
        body.pop("at_machine", None)
    return body


def check_retune_tightens(req: TuneRequest) -> None:
    """A re-tune (parent_run set) may only tighten.

    The feedback options (feedback.LADDERS caps plus the rest-noise ratio,
    floor and cap) must each be a positive number: 0 would switch a ceiling
    or the rest-noise gate off. The rest-noise ratio and floor may not be
    above the defaults (the gate is fixed). The service compares each limit
    with what the parent run ran with (Service._check_retune_tightens).
    """
    if not req.parent_run:
        return
    from ..engine.config import OneClickConfig  # noqa: PLC0415
    from ..feedback import LADDERS  # noqa: PLC0415

    keys = [opt for opt, _label, _unit in LADDERS.values()] + ["rest_noise_max_ratio", "rest_noise_floor_pct", "rest_noise_max_pct"]
    defaults = {f.name: f.default for f in dataclasses.fields(OneClickConfig)}
    for key in keys:
        if key not in (req.options or {}):
            continue
        value = req.options[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise BadRequest(f"re-tune: {key} must be a positive number")
        if key in ("rest_noise_max_ratio", "rest_noise_floor_pct") and value > defaults[key] + 1e-9:
            raise BadRequest(
                f"re-tune: {key} = {value:g} is looser than the default ({defaults[key]:g}). "
                "A re-tune can only tighten."
            )


async def tune(request):
    body = await _body(request)
    _require_at_machine(body)
    req = tune_request_from_dict(_strip_at_machine(body))
    req.proposed_by = ""  # only an accepted proposal sets it
    check_retune_tightens(req)
    run_id = await _call(request, _svc(request).start_tune, req)
    return _json({"run_id": run_id})


async def tune_apply(request):
    """Answer "Apply changes?" of a finished run: keep the new gains on the
    axes listed, write the gains from before the run back on the others."""
    body = await _body(request)
    if not isinstance(body, dict) or not isinstance(body.get("run_id"), str):
        raise BadRequest("run_id missing")
    keep = body.get("keep", [])
    if not isinstance(keep, list) or not all(isinstance(k, str) for k in keep):
        raise BadRequest("keep must be a list of axis names")
    fn = getattr(_svc(request), "apply_run", None)
    if fn is None:
        raise KeyError("this service has no Apply changes step")
    return _json(await _call(request, fn, body["run_id"], keep))


async def tune_cancel(request):
    await _call(request, _svc(request).cancel_tune, urgent=True)
    return _json({"ok": True})


async def runs(request):
    return _json(await _call(request, _svc(request).list_runs))


async def run_detail(request):
    return _json(await _call(request, _svc(request).get_run, request.match_info["id"]))


async def start_check(request):
    return _json(await _call(request, _svc(request).start_check, _axis(request)))


async def factory_start(request):
    return _json(await _call(request, _svc(request).write_factory_start, _axis(request)))


async def learned_limits(request):
    fn = getattr(_svc(request), "learned_limits", None)
    return _json({"offers": await _call(request, fn) if fn else []})


async def learned_limits_reset(request):
    return _json(await _call(request, _svc(request).reset_learned_limits, _axis(request)))


async def run_gains(request):
    return _json(await _call(request, _svc(request).run_gains, request.match_info["id"]))


async def run_gains_preview(request):
    """What loading a past run's gains on one axis would change. Reads only."""
    q = request.query
    return _json({"changes": await _call(request, _svc(request).preview_run_gains, request.match_info["id"],
                                         q.get("axis", ""), q.get("which", ""))})


async def run_gains_load(request):
    """Put a past run's gains (its result, or those from before it) on one axis (issue #30)."""
    body = await _body(request)
    if not isinstance(body, dict) or not isinstance(body.get("axis"), str) or not isinstance(body.get("which"), str):
        raise BadRequest('body must be {"axis": name, "which": "result" | "before"}')
    return _json(await _call(request, _svc(request).load_run_gains, request.match_info["id"],
                             body["axis"], body["which"]))


# Feedback on a run: these change only the app's own record of the run
# (feedback.json). None of them moves an axis or writes to a drive.


async def feedback_list(request):
    marks = await _call(request, _svc(request).list_feedback, request.match_info["id"])
    return _json({"marks": marks})


async def feedback_add(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("Body must be an object")
    marks = await _call(request, _svc(request).add_feedback, request.match_info["id"], body, _source(request))
    return _json({"marks": marks})


async def feedback_remove(request):
    try:
        step = int(request.match_info["step"])
    except ValueError:
        raise BadRequest("step must be a whole number") from None
    marks = await _call(
        request, _svc(request).remove_feedback, request.match_info["id"], request.match_info["axis"], step,
        _source(request),
    )
    return _json({"marks": marks})


async def feedback_limits(request):
    axis = request.query.get("axis") or None
    return _json(await _call(request, _svc(request).feedback_limits, request.match_info["id"], axis))


async def preview_gains(request):
    """What a backup, or the gains of one step, would change on the drive. Reads only."""
    q = request.query
    backup, run_id, step = q.get("backup", ""), q.get("run", ""), q.get("step", "")
    if bool(backup) == bool(run_id):
        raise BadRequest("give backup=<id>, or run=<id> and step=<number>")
    if run_id and not step.isdigit():
        raise BadRequest("step must be a whole number")
    changes = await _call(request, _svc(request).preview_gains, _axis(request), backup, run_id, int(step) if run_id else None)
    return _json({"changes": changes})


# Proposals (server/proposals.py): asked for by an assistant, started by the
# person at the machine or not at all.


async def proposal_add(request):
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("Body must be an object")
    return _json(await _call(request, request.app[_DESK].create, body, _source(request)))


async def proposal_pending(request):
    return _json({"proposal": await _call(request, request.app[_DESK].pending)})


async def proposal_get(request):
    return _json(await _call(request, request.app[_DESK].get, request.match_info["id"]))


async def proposal_accept(request):
    _require_at_machine(await _body(request))
    return _json(await _call(request, request.app[_DESK].accept, request.match_info["id"]))


async def proposal_refuse(request):
    return _json(await _call(request, request.app[_DESK].refuse, request.match_info["id"]))


async def contour_plan(request):
    """Moves of a two-axes-together run and the box they sweep. Moves nothing."""
    fn = getattr(_svc(request), "contour_plan", None)
    if fn is None:
        raise BadRequest("this server cannot plan two axes together")
    axes = [a for a in request.query.get("axes", "").split(",") if a]
    if len(axes) != 2:
        raise BadRequest("axes must name two axes, e.g. axes=X,Y")
    return _json(await _call(request, fn, axes))


async def test_move(request):
    body = await _body(request)
    _require_at_machine(body)
    axes = body.get("axes") if isinstance(body, dict) else None
    if not isinstance(axes, list) or not axes or not all(isinstance(a, str) for a in axes):
        raise BadRequest("axes must be a list of axis names")
    return _json(await _call(request, _svc(request).test_move, axes))


async def demo_input(request):
    """Only registered when the service is a simulator that offers it."""
    body = await _body(request)
    if not isinstance(body, dict):
        raise BadRequest("Body must be an object")
    axis = body.get("axis")
    if not isinstance(axis, str):
        raise BadRequest("axis is required")
    bit = _num(body.get("bit"), "bit", integer=True)
    await _call(request, _svc(request).demo_set_input, axis, bit, bool(body.get("active")))
    return _json({"ok": True})


# Live replay of a recorded run (issue #16). Only registered when the service
# plays recordings (ReplayService). Nothing here moves an axis.


async def live_replay_runs(request):
    return _json(await _call(request, _svc(request).live_replay_runs))


async def live_replay_load(request):
    body = await _body(request)
    run_id = body.get("run") if isinstance(body, dict) else None
    if not isinstance(run_id, str) or not run_id:
        raise BadRequest("run is required")
    return _json(await _call(request, _svc(request).live_replay_load, run_id))


async def live_replay_play(request):
    return _json(await _call(request, _svc(request).live_replay_play))


async def live_replay_pause(request):
    return _json(await _call(request, _svc(request).live_replay_pause, urgent=True))


async def live_replay_seek(request):
    body = await _body(request)
    t = _num(body.get("t") if isinstance(body, dict) else None, "t")
    return _json(await _call(request, _svc(request).live_replay_seek, t))


async def live_replay_speed(request):
    body = await _body(request)
    speed = _num(body.get("speed") if isinstance(body, dict) else None, "speed")
    return _json(await _call(request, _svc(request).live_replay_speed, speed))


def _window_gone(request: web.Request, hub: EventHub, window: str) -> None:
    """Hand the work to the stop pool without awaiting it: aiohttp may cancel a
    closing socket's handler, and a cancelled await drops the queued call."""
    svc = _svc(request)

    def submit(fn: Callable, *args) -> None:
        def call() -> None:
            try:
                fn(*args)
            except Exception:  # noqa: BLE001
                log.exception("after a window closed")

        request.app[_URGENT].submit(call)

    if window and not hub.has_window(window):
        for axis, owner in list(hub.jogs.items()):
            if owner == window:
                del hub.jogs[axis]
                submit(svc.stop_jog, axis)
    note = getattr(svc, "last_window_closed", None)
    if hub.empty and callable(note):
        submit(note)


async def _close_socket(ws: web.WebSocketResponse) -> None:
    try:
        await asyncio.wait_for(ws.close(code=1001, message=b"the app is closing"), 1.0)
    except asyncio.TimeoutError:
        pass  # a page that does not answer; the request is cancelled after SHUTDOWN_WAIT_S


async def websocket(request: web.Request) -> web.WebSocketResponse:
    # The ping also finds a window whose network went away without closing.
    ws = web.WebSocketResponse(heartbeat=5.0, compress=False, max_msg_size=64 * 1024)
    await ws.prepare(request)
    hub: EventHub = request.app[_HUB]
    request.app[_SOCKETS].add(ws)
    watcher = bool(_client(request))
    client = hub.add(request.query.get("window", ""), watcher=watcher)

    async def sender() -> None:
        while not ws.closed and not hub.closed:
            await client.wake.wait()
            if client.overflow:
                await ws.close(code=1013, message=b"client too slow")
                return
            for text in client.take():
                await ws.send_str(text)

    task = asyncio.create_task(sender())
    try:
        # A fresh client gets the current state straight away.
        try:
            client.push("state", dumps(await _call(request, _svc(request).status)))
        except Exception:  # noqa: BLE001
            log.exception("status() failed for a new WebSocket")
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                except ValueError:
                    continue
                if isinstance(data, dict) and data.get("type") == "ping":
                    client.push("pong", '{"type":"pong"}')
            elif msg.type in (WSMsgType.ERROR, WSMsgType.CLOSE):
                break
    finally:
        hub.remove(client)
        if not hub.closed and not watcher:  # on shutdown the service stops everything itself
            _window_gone(request, hub, client.window)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, ConnectionError, RuntimeError):
            pass
    return ws


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------

_NO_UI = """<!doctype html><meta charset="utf-8"><title>DJR A6 Autotune</title>
<body style="font:16px/1.5 system-ui;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>DJR A6 Autotune: the UI has not been built</h1>
<p>The server is running, but <code>djr_a6_autotune/server/static/index.html</code> is missing.</p>
<pre>cd web
npm install
npm run build</pre>
<p>The API is at <a href="/api/status">/api/status</a>.</p>"""


def _static_handlers(static_dir: Path):
    root = static_dir.resolve()

    async def index(request: web.Request) -> web.StreamResponse:
        path = root / "index.html"
        if not path.is_file():
            return web.Response(text=_NO_UI, content_type="text/html", headers={"Cache-Control": "no-cache"})
        # No token in the page (it was a meta tag until 2027-01-01): any local
        # program could read it there. See Pairing and the window's bridge.
        text = path.read_text(encoding="utf-8")
        return web.Response(
            text=text, content_type="text/html",
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer", **NO_FRAMES},
        )

    async def asset(request: web.Request) -> web.StreamResponse:
        rel = request.match_info["path"]
        path = (root / rel).resolve()
        if root not in path.parents or not path.is_file():
            raise web.HTTPNotFound()
        hashed = rel.startswith("assets/")
        cache = "public, max-age=31536000, immutable" if hashed else "no-cache"
        return web.FileResponse(path, headers={"Cache-Control": cache, **NO_FRAMES})

    return index, asset


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------


# No other page may show this one in a frame (a click on a hidden Arm or
# Start button would move the machine).
NO_FRAMES = {"X-Frame-Options": "DENY", "Content-Security-Policy": "frame-ancestors 'none'"}


def create_app(
    service: Any, host: str = "127.0.0.1", static_dir: Optional[Path] = None,
    allowed_hosts: Optional[Sequence[str]] = None,
) -> web.Application:
    app = web.Application(
        middlewares=[_errors, _make_guard(host, allowed_hosts)], client_max_size=4 * 1024 * 1024
    )
    hub = EventHub(service)
    app[_SERVICE] = service
    app[_HUB] = hub
    app[_POOL] = ThreadPoolExecutor(max_workers=8, thread_name_prefix="a6tune-svc")
    app[_URGENT] = ThreadPoolExecutor(max_workers=2, thread_name_prefix="a6tune-stop")
    app[_SOCKETS] = weakref.WeakSet()
    app[_DESK] = ProposalDesk(service, hub.emit, check_retune_tightens)
    app[TOKEN_KEY] = secrets.token_urlsafe(32)
    app[PAIR_KEY] = Pairing()

    async def on_startup(app: web.Application) -> None:
        hub.start(asyncio.get_running_loop())

    async def on_shutdown(app: web.Application) -> None:
        # Ctrl+C, kill, the terminal or the app's window closed. The port is
        # already shut, so no STOP can come in any more: stop the machine
        # first, before waiting for anything.
        hub.stop()
        log.warning("closing: stopping every axis and switching the drives off")
        try:
            await asyncio.wait_for(
                asyncio.get_running_loop().run_in_executor(None, _stop_with(service, "shutdown")), SHUTDOWN_WAIT_S)
        except Exception:  # noqa: BLE001 - the caller still closes the bus
            log.exception("stop while closing")
        app[_DESK].close()
        # Open pages would hold the exit up, with a vertical axis still powered.
        await asyncio.gather(*(_close_socket(ws) for ws in list(app[_SOCKETS])), return_exceptions=True)

    async def on_cleanup(app: web.Application) -> None:
        app[_POOL].shutdown(wait=False, cancel_futures=True)
        app[_URGENT].shutdown(wait=False, cancel_futures=True)

    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    app.on_cleanup.append(on_cleanup)

    r = app.router
    r.add_get("/api/interfaces", interfaces)
    r.add_post("/api/scan", scan)
    r.add_get("/api/io", io_list)
    r.add_post("/api/io/set", io_set)
    r.add_post("/api/connect", connect)
    r.add_post("/api/disconnect", disconnect)
    r.add_get("/api/status", status)
    r.add_get("/api/pair", pair_state)
    r.add_post("/api/pair", pair)
    r.add_get("/api/system/check", system_check)
    r.add_get("/api/bus", bus_handover)
    r.add_post("/api/bus/take", bus_take)
    r.add_post("/api/bus/give", bus_give)
    r.add_get("/api/setup", get_setup)
    r.add_put("/api/setup", put_setup)
    r.add_post("/api/import/linuxcnc", import_linuxcnc)
    r.add_get("/api/import/linuxcnc/configs", linuxcnc_configs)
    r.add_post("/api/axes/{axis}/arm", arm)
    r.add_post("/api/axes/{axis}/disarm", disarm)
    r.add_post("/api/axes/{axis}/rebase_gang", rebase_gang)
    r.add_post("/api/sim/push", sim_push)
    r.add_post("/api/axes/{axis}/jog", jog)
    r.add_post("/api/axes/{axis}/jog/keep", jog_keep)
    r.add_post("/api/axes/{axis}/jog/release", jog_release)
    r.add_post("/api/axes/{axis}/recenter", recenter)
    r.add_post("/api/axes/{axis}/window", set_window)
    r.add_post("/api/stop", stop)
    r.add_post("/api/quit", quit_app)
    r.add_post("/api/clear_stop", clear_stop)
    r.add_post("/api/reset_faults", reset_faults)
    r.add_get("/api/axes/{axis}/params", get_params)
    r.add_put("/api/axes/{axis}/params", put_params)
    r.add_get("/api/axes/{axis}/backups", backups)
    r.add_post("/api/axes/{axis}/backups", save_backup)
    r.add_post("/api/axes/{axis}/backups/import", import_presets)
    r.add_get("/api/axes/{axis}/backups/{id}/preset", export_preset)
    r.add_post("/api/axes/{axis}/backups/{id}/restore", restore)
    r.add_post("/api/axes/{axis}/rigidity", rigidity_readout)
    r.add_get("/api/drive_cycles", drive_cycles)
    r.add_post("/api/fast_capture", fast_capture)
    r.add_post("/api/compare", compare)
    r.add_post("/api/head_to_head", head_to_head)
    r.add_get("/api/algorithms", algorithms)
    r.add_post("/api/tune", tune)
    r.add_post("/api/tune/cancel", tune_cancel)
    r.add_post("/api/tune/apply", tune_apply)
    r.add_get("/api/runs", runs)
    r.add_get("/api/runs/{id}", run_detail)
    r.add_get("/api/runs/{id}/gains", run_gains)
    r.add_get("/api/learned_limits", learned_limits)
    r.add_get("/api/axes/{axis}/start_check", start_check)
    r.add_post("/api/axes/{axis}/factory_start", factory_start)
    r.add_post("/api/axes/{axis}/learned_limits/reset", learned_limits_reset)
    r.add_get("/api/runs/{id}/gains/preview", run_gains_preview)
    r.add_post("/api/runs/{id}/gains/load", run_gains_load)
    r.add_get("/api/runs/{id}/feedback", feedback_list)
    r.add_post("/api/runs/{id}/feedback", feedback_add)
    r.add_get("/api/runs/{id}/feedback/limits", feedback_limits)
    r.add_delete("/api/runs/{id}/feedback/{axis}/{step}", feedback_remove)
    r.add_get("/api/axes/{axis}/preview", preview_gains)
    r.add_get("/api/proposals", proposal_pending)
    r.add_post("/api/proposals", proposal_add)
    r.add_get("/api/proposals/{id}", proposal_get)
    r.add_post("/api/proposals/{id}/accept", proposal_accept)
    r.add_post("/api/proposals/{id}/refuse", proposal_refuse)
    r.add_post("/api/test_move", test_move)
    r.add_get("/api/contour/plan", contour_plan)
    if callable(getattr(service, "demo_set_input", None)):
        r.add_post("/api/demo/input", demo_input)
    if callable(getattr(service, "live_replay_load", None)):
        r.add_get("/api/replay/live", live_replay_runs)
        r.add_post("/api/replay/live/load", live_replay_load)
        r.add_post("/api/replay/live/play", live_replay_play)
        r.add_post("/api/replay/live/pause", live_replay_pause)
        r.add_post("/api/replay/live/seek", live_replay_seek)
        r.add_post("/api/replay/live/speed", live_replay_speed)
    r.add_get("/ws", websocket)

    async def api_404(request: web.Request) -> web.Response:
        return _error(f"No such route: {request.method} {request.path}", 404)

    r.add_route("*", "/api/{tail:.*}", api_404)

    index, asset = _static_handlers(static_dir or STATIC_DIR)
    r.add_get("/", index)
    r.add_get("/index.html", index)
    r.add_get("/{path:.+}", asset)
    return app


def window_bridge(token: str) -> Any:
    """What the app's own window may ask Python for (pywebview js_api, not
    HTTP): the session token. Held in a closure, not an attribute, because
    newer pywebview versions expose attributes to the page as well."""

    class Bridge:
        def session_token(self) -> str:
            return token

    return Bridge()


class _Ending:
    """What Ctrl+C, kill and a closed terminal do: the first one ends the app.
    More of them are ignored while the machine is being stopped, the gains of a
    cut-off tune are written back and the drives are switched off: dying half
    way through is the one thing that must not happen. After END_LIMIT_S one
    more signal kills the process, whatever it hangs in."""

    def __init__(self, first: Callable[[], None]) -> None:
        self._first, self._since = first, 0.0

    def __call__(self, sig: int, _frame: Any = None) -> None:
        if not self._since:
            self._since = time.monotonic()
            self._first()
        elif time.monotonic() - self._since > END_LIMIT_S:
            signal.signal(sig, signal.SIG_DFL)
            signal.raise_signal(sig)


def _end_signals() -> List[int]:
    """The signals that end the app. A closed terminal that nohup told it to
    ignore stays ignored. None outside the main thread, where they cannot be caught."""
    if threading.current_thread() is not threading.main_thread():
        return []
    names = ("SIGINT", "SIGTERM", "SIGHUP", "SIGQUIT", "SIGBREAK")  # the last one is Ctrl+Break on Windows
    found = [getattr(signal, n) for n in names if hasattr(signal, n)]
    return [s for s in found if s != getattr(signal, "SIGHUP", None) or signal.getsignal(s) != signal.SIG_IGN]


def _watch_end_signals(act: Callable[[], None]) -> None:
    """Run ``act`` once, in a thread of its own, when the app is told to end.
    For the app's own window: its toolkit holds the main thread, where Python
    runs a signal handler only when it gets a turn. So the wakeup descriptor,
    which the signal itself writes to, is watched too. A toolkit may put its own
    descriptor there (GTK does): then it wakes up and lets the handler run."""
    watched = _end_signals()
    if not watched:
        return
    told = threading.Event()
    ending = _Ending(told.set)
    for s in watched:
        signal.signal(s, ending)

    def first() -> None:
        told.wait()
        act()

    threading.Thread(target=first, name="a6tune-ending", daemon=True).start()
    if os.name != "posix":
        return
    reader, writer = socket.socketpair()
    writer.setblocking(False)
    signal.set_wakeup_fd(writer.fileno(), warn_on_full_buffer=False)

    def wait() -> None:
        with writer:  # kept open: the descriptor belongs to the signals now
            while True:
                got = reader.recv(1)
                if not got or got[0] in watched:
                    break
            told.set()
            threading.Event().wait()

    threading.Thread(target=wait, name="a6tune-signals", daemon=True).start()


def _open_ui(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:  # noqa: BLE001
        log.info("Open %s in a browser", url)


def run(
    service: Any, host: str = "127.0.0.1", port: int = 8765, open_window: bool = True,
    allowed_hosts: Optional[Sequence[str]] = None,
) -> None:
    """Serve the UI and block until interrupted (or until the window closes)."""
    app = create_app(service, host=host, allowed_hosts=allowed_hosts)
    shown = "127.0.0.1" if host in WILDCARD_HOSTS else host
    if ":" in shown and not shown.startswith("["):
        shown = f"[{shown}]"
    url = f"http://{shown}:{port}/"

    def tell_code(window: bool) -> None:
        # Only to the terminal: never the log, never an event (anyone can
        # read those). Started without a terminal and with the window, the
        # code is not printed: the window needs none.
        if window and not sys.stdout.isatty():
            return
        print(f"Browser pairing code: {app[PAIR_KEY].shown}  (for a browser or another PC; the app's own window needs none)",
              flush=True)

    webview = None
    if open_window:
        try:
            import webview  # type: ignore  # pywebview, optional
        except Exception:  # noqa: BLE001
            webview = None

    if webview is None:
        async def announce(app: web.Application) -> None:
            print(f"DJR A6 Autotune is at {url}  (Quit in the app, or Ctrl+C here)", flush=True)
            tell_code(False)
            if open_window:
                asyncio.get_running_loop().call_later(0.3, _open_ui, url)

        running: List[asyncio.AbstractEventLoop] = []

        def leave() -> None:
            raise web.GracefulExit()

        def end() -> None:
            app[_HUB].closing = True  # from here on only a STOP is taken
            if running:
                running[0].call_soon_threadsafe(leave)
            else:
                leave()

        async def started(app: web.Application) -> None:
            running.append(asyncio.get_running_loop())

        app.on_startup.append(announce)
        app.on_startup.append(started)
        ending = _Ending(end)
        app[QUIT_HOOK] = lambda: ending(signal.SIGTERM)  # Quit button: the same clean way out as Ctrl+C
        for s in _end_signals():
            signal.signal(s, ending)
        # The handlers stay after this: the caller still has to close the bus.
        web.run_app(app, host=host, port=port, print=None, handle_signals=False, shutdown_timeout=SHUTDOWN_WAIT_S)
        return

    # pywebview owns the main thread, so the server runs on its own.
    ready = threading.Event()
    failure: List[BaseException] = []
    state: Dict[str, Any] = {}

    def serve() -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        runner = web.AppRunner(app, handle_signals=False, shutdown_timeout=SHUTDOWN_WAIT_S)
        try:
            loop.run_until_complete(runner.setup())
            loop.run_until_complete(web.TCPSite(runner, host, port).start())
        except BaseException as exc:  # noqa: BLE001
            failure.append(exc)
            ready.set()
            return
        state["loop"] = loop
        ready.set()
        try:
            loop.run_forever()
        finally:
            loop.run_until_complete(runner.cleanup())
            loop.close()

    thread = threading.Thread(target=serve, name="a6tune-http", daemon=True)
    thread.start()
    ready.wait()
    if failure:
        raise failure[0]
    def close_windows() -> None:
        for w in list(getattr(webview, "windows", []) or []):
            try:
                w.destroy()
            except Exception:  # noqa: BLE001
                pass

    def quit_window() -> None:  # Quit button: closing the window ends the app
        app[_HUB].closing = True
        close_windows()

    app[QUIT_HOOK] = quit_window
    tell_code(True)
    ended = threading.Event()

    def on_signal() -> None:
        """Ctrl+C, kill or the terminal closed: stop the machine at once, then
        close the window, which ends the app like its close button does."""
        app[_HUB].closing = True  # pages can still ask while the window closes
        log.warning("closing: stopping every axis and switching the drives off")
        try:
            _stop_with(service, "shutdown")()
        except Exception:  # noqa: BLE001
            log.exception("stop while closing")
        # In a thread of its own: a toolkit that hangs may never come back from it.
        threading.Thread(target=close_windows, name="a6tune-window", daemon=True).start()
        for _ in range(20):
            if ended.wait(0.5):
                return
        # The window toolkit hangs. Drives off, then out.
        try:
            service.close()
        finally:
            os._exit(1)

    _watch_end_signals(on_signal)
    try:
        webview.create_window("DJR A6 Autotune", url, width=1440, height=900, min_size=(1280, 720),
                              js_api=window_bridge(app[TOKEN_KEY]))
        webview.start()
    finally:
        ended.set()
        app[_HUB].closing = True
        loop = state.get("loop")
        if loop is not None:
            loop.call_soon_threadsafe(loop.stop)
        # Stops the machine first (on_shutdown), then waits for open pages.
        thread.join(timeout=3 * SHUTDOWN_WAIT_S)
