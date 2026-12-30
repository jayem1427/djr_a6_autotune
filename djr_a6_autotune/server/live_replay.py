"""Live replay: a recorded run played back at the speed it was recorded (issue #16).

A run folder written by this app on a real machine (``runs/<run>/``) holds
``events.json``: every event the page received during the run, each with the
service time ``t`` it was sent at. :class:`RecordedSession` reads one folder;
:class:`LivePlayer` hands its events out again with their original spacing,
scaled by a speed factor, so the Tune page shows the run as it went, next to a
video of the machine.

Seek rebuilds the run: every event up to the new time is handed out at once,
starting again from ``tune.started`` when the time goes back. The page already
rebuilds a run from its events (``restoreRun`` in ``web/src/lib/live.svelte.ts``),
so nothing on the page knows the difference.

The player has no thread and no clock of its own: the clock is passed in, and
whoever owns the player asks it which events are due. ``ReplayService`` runs
the thread and sends the events (``replay_service.py``).
"""

from __future__ import annotations

import gzip
import json
import os
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

DATA_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "replay_data", "mill_2026-12-30"))

SPEED_MIN, SPEED_MAX = 0.1, 10.0

MODE_TEXT = {"sequential": "one at a time", "simultaneous": "simultaneous", "interpolation": "circle"}


def _read_events(folder: str) -> List[Dict[str, Any]]:
    plain, packed = os.path.join(folder, "events.json"), os.path.join(folder, "events.json.gz")
    if os.path.isfile(plain):
        with open(plain, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    elif os.path.isfile(packed):
        with gzip.open(packed, "rt", encoding="utf-8") as fh:
            data = json.load(fh)
    else:
        raise FileNotFoundError(f"No events.json in {folder}")
    events = data.get("events") if isinstance(data, dict) else data
    if not isinstance(events, list):
        raise ValueError(f"{folder}: events.json is not a list of events")
    return [e for e in events if isinstance(e, dict) and isinstance(e.get("type"), str)]


class RecordedSession:
    """One run folder: its events with their time since the run started, and run.json."""

    def __init__(self, folder: str):
        self.dir = os.path.abspath(folder)
        raw = _read_events(self.dir)
        if not raw:
            raise ValueError(f"{folder}: events.json has no events")
        self.run: Dict[str, Any] = {}
        run_file = os.path.join(self.dir, "run.json")
        if os.path.isfile(run_file):
            with open(run_file, "r", encoding="utf-8") as fh:
                self.run = json.load(fh)
        self.run_id: str = str(self.run.get("run_id") or next(
            (e["run_id"] for e in raw if e.get("run_id")), os.path.basename(self.dir)))
        timed = [float(e["t"]) for e in raw if isinstance(e.get("t"), (int, float))]
        start = next((float(e["t"]) for e in raw if e["type"] == "tune.started" and isinstance(e.get("t"), (int, float))),
                     min(timed) if timed else 0.0)
        events: List[Tuple[float, Dict[str, Any]]] = []
        last = 0.0
        for e in raw:
            t = e.get("t")
            rt = max(0.0, float(t) - start) if isinstance(t, (int, float)) else last
            rt = max(rt, last)  # keep the recorded order even if a time steps back
            last = rt
            events.append((round(rt, 3), dict(e, run_id=self.run_id)))
        if events[0][1]["type"] != "tune.started":
            request = self.run.get("request") or {"axes": self.run.get("axes", []), "mode": self.run.get("mode", "")}
            events.insert(0, (0.0, {"type": "tune.started", "run_id": self.run_id, "request": request, "estimate_s": 0}))
        self.events = events
        self.duration = events[-1][0]
        self.has_scope = any(e["type"] == "scope" for _, e in events)
        request = next((e.get("request") for _, e in events if e["type"] == "tune.started"), None) or {}
        self.axes: List[str] = list(request.get("axes") or self.run.get("axes") or [])
        self.mode: str = str(request.get("mode") or self.run.get("mode") or "")
        self.dry_run = bool(request.get("dry_run", self.run.get("dry_run", False)))

    @property
    def label(self) -> str:
        """``20261230_052250_XY  circle, X+Y``: the folder name, then what ran."""
        mode = MODE_TEXT.get(self.mode, self.mode)
        if self.mode == "interpolation":
            mode += ", match lags" if (self.run.get("request") or {}).get("options", {}).get("match") else ", measure"
        elif self.dry_run:
            mode += ", dry run"
        joiner = "+" if self.mode == "interpolation" else ", "
        return f"{self.run_id}  {mode}  {joiner.join(self.axes)}".strip()

    def info(self) -> Dict[str, Any]:
        return {"id": self.run_id, "label": self.label, "duration": self.duration, "axes": self.axes,
                "mode": self.mode, "has_scope": self.has_scope, "events": len(self.events)}

    def record(self) -> Dict[str, Any]:
        """The History entry once the run has played to its end: run.json as recorded."""
        r = self.run
        return {k: r[k] for k in ("started", "finished", "status", "mode", "speed_ceiling_hz", "dry_run", "request",
                                  "summary", "parent_run", "error", "coupling") if k in r}


def load_sessions(folders: List[str]) -> List[RecordedSession]:
    return [RecordedSession(f) for f in folders]


def bundled_folders(data_dir: str = DATA_DIR) -> List[str]:
    """The run folders shipped with the package (the two runs filmed on 2026-12-30)."""
    if not os.path.isdir(data_dir):
        return []
    return [os.path.join(data_dir, n) for n in sorted(os.listdir(data_dir))
            if os.path.isfile(os.path.join(data_dir, n, "events.json.gz"))
            or os.path.isfile(os.path.join(data_dir, n, "events.json"))]


Due = List[Tuple[float, Dict[str, Any]]]


class LivePlayer:
    """Plays one RecordedSession against a clock. No thread: call :meth:`due`.

    The run clock (``position``) is seconds since the run started, as recorded.
    It moves at ``speed`` recorded seconds per clock second while playing.
    Every method that changes what is shown returns the events to send, in
    order, as ``(run time, event)``.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic, speed: float = 1.0):
        self._clock = clock
        self.session: Optional[RecordedSession] = None
        self.speed = self._valid_speed(speed)
        self.playing = False
        self._index = 0          # next event to hand out
        self._base_pos = 0.0     # run clock at _base_wall
        self._base_wall = 0.0

    @staticmethod
    def _valid_speed(speed: float) -> float:
        speed = float(speed)
        if not SPEED_MIN <= speed <= SPEED_MAX:
            raise ValueError(f"speed {speed:g} outside {SPEED_MIN:g} to {SPEED_MAX:g}")
        return speed

    # -- clock ---------------------------------------------------------------

    @property
    def duration(self) -> float:
        return self.session.duration if self.session else 0.0

    @property
    def position(self) -> float:
        if not self.session:
            return 0.0
        pos = self._base_pos
        if self.playing:
            pos += (self._clock() - self._base_wall) * self.speed
        return min(max(pos, 0.0), self.duration)

    def _rebase(self, pos: float) -> None:
        self._base_pos = pos
        self._base_wall = self._clock()

    @property
    def ended(self) -> bool:
        return bool(self.session) and self._index >= len(self.session.events)

    # -- controls ------------------------------------------------------------

    def load(self, session: RecordedSession) -> Due:
        """Stand at the start of ``session``, paused. Hands out what happens at 0 s."""
        self.session = session
        self.playing = False
        self._index = 0
        self._rebase(0.0)
        return self._take(0.0)

    def play(self) -> Due:
        if not self.session:
            raise RuntimeError("No recorded run loaded")
        out: Due = []
        if self.ended and self.position >= self.duration:
            out = self.seek(0.0)  # play at the end starts again
        self._rebase(self.position)
        self.playing = True
        return out + self.due()

    def pause(self) -> Due:
        out = self.due()
        self._rebase(self.position)
        self.playing = False
        return out

    def set_speed(self, speed: float) -> None:
        speed = self._valid_speed(speed)
        self._rebase(self.position)
        self.speed = speed

    def seek(self, t: float) -> Due:
        """Jump the run clock to ``t``. Forward: the events in between at once.
        Back: the run from its start, up to ``t``, at once."""
        if not self.session:
            raise RuntimeError("No recorded run loaded")
        t = min(max(float(t), 0.0), self.duration)
        out: Due = []
        if self._index and self.session.events[self._index - 1][0] > t:
            self._index = 0  # rebuild from tune.started
        self._rebase(t)
        out += self._take(t)
        if self.ended and t >= self.duration:
            self.playing = False
        return out

    def due(self) -> Due:
        """The events whose run time has come. When the last one is out, the player stops."""
        if not self.session:
            return []
        out = self._take(self.position)
        if self.playing and self.ended:
            self._rebase(self.duration)
            self.playing = False
        return out

    def wait(self) -> Optional[float]:
        """Clock seconds until the next event is due, or None when nothing is coming."""
        if not self.session or not self.playing or self.ended:
            return None
        return max(0.0, (self.session.events[self._index][0] - self.position) / self.speed)

    def _take(self, upto: float) -> Due:
        assert self.session is not None
        events = self.session.events
        start = self._index
        while self._index < len(events) and events[self._index][0] <= upto + 1e-9:
            self._index += 1
        return events[start:self._index]

    def view(self) -> Optional[Dict[str, Any]]:
        """What the page shows in the replay bar (part of every state event)."""
        s = self.session
        if s is None:
            return None
        return {"run_id": s.run_id, "label": s.label, "t": round(self.position, 3), "duration": s.duration,
                "playing": self.playing, "speed": self.speed, "ended": self.ended, "has_scope": s.has_scope}


class PlayerThread:
    """Sends a LivePlayer's events on time. ``send`` gets ``(run time, event)``.

    Every control goes through here so the events of a seek and the events the
    thread sends never interleave: one lock covers taking events and sending them.
    """

    def __init__(self, player: LivePlayer, send: Callable[[float, Dict[str, Any]], None]):
        self.player = player
        self._send = send
        self._cv = threading.Condition()
        self._closed = False
        self._thread = threading.Thread(target=self._loop, name="live-replay", daemon=True)
        self._thread.start()

    def control(self, fn: Callable[[], Optional[Due]]) -> Dict[str, Any]:
        with self._cv:
            out = fn() or []
            for rt, ev in out:
                self._send(rt, ev)
            self._cv.notify_all()
            return self.player.view() or {}

    def close(self) -> None:
        with self._cv:
            self._closed = True
            self._cv.notify_all()

    def _loop(self) -> None:
        with self._cv:
            while not self._closed:
                wait = self.player.wait()
                if wait is None or wait > 0:
                    self._cv.wait(timeout=0.25 if wait is None else min(wait, 0.25))
                    if self._closed:
                        return
                for rt, ev in self.player.due():
                    try:
                        self._send(rt, ev)
                    except Exception:  # pragma: no cover - a bad event must not stop the clock
                        pass
