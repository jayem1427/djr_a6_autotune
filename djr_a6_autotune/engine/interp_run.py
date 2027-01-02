"""Two-axis contour measurement run (TuneRequest.mode = "interpolation").

Plays the moves of ``contour.build_plan`` on two armed axes at once and
measures how far the pair leaves the commanded path. It only measures:
nothing here writes a drive parameter.

Order: a slow pass of every shape first (the two-axis travel check, the stall
detector armed by ``arm`` is on), then the scored moves. Any trip, obstruction
or stop ends the run; no move is ever retried. Each move starts on the
current command of both axes and must end there again.

The service owns the bus, the run folder and the events; this module gets
them as arguments so it can be tested on its own.
"""

from __future__ import annotations

import csv
import dataclasses
import math
import os
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..contracts import AxisSetup, MotionBus, is_obstruction
from . import contour
from .io import MotionStopped, wait_play

PRE_S = 0.1
POST_S = 0.2
START_TOLERANCE_COUNTS = 1.0
# Options this mode understands. Anything else would be an engine option that
# could write a gain, and this mode writes nothing: refused.
ALLOWED_OPTIONS = ("stroke", "feed", "feed_factors", "scored_turns", "match")


LAG_FEED_RATIO = 0.5  # expected lag v / Kp kept under this share of the following-error limit


def lag_feed_cap(axes: Sequence[Dict[str, float]], factors: Sequence[float] = contour.FEED_FACTORS) -> Optional[float]:
    """Highest base feed (units/s) whose fastest move keeps each axis' expected
    lag under LAG_FEED_RATIO of its following-error limit.

    Each entry: ``kp`` (rad/s, position gain), ``ff`` (speed feedforward %,
    0 when off), ``limit`` (units, the smaller of the host trip and the
    drive's window). Without feedforward a P position loop trails by v / Kp,
    and on a circle each axis reaches the full path speed. None = no cap.
    """
    caps = []
    for a in axes:
        kp, ff, limit = float(a.get("kp") or 0), float(a.get("ff") or 0), float(a.get("limit") or 0)
        share = max(0.0, 1.0 - ff / 100.0)
        if kp <= 0 or limit <= 0 or share <= 0:
            continue
        caps.append(LAG_FEED_RATIO * limit * kp / share)
    if not caps:
        return None
    return min(caps) / max(float(f) for f in factors)


class InterpolationError(ValueError):
    """A request this mode refuses (before anything moves)."""


@dataclasses.dataclass
class PairAxis:
    setup: AxisSetup
    origin_counts: float  # session origin (armed position)
    start_counts: float  # current command: where every move starts and ends

    @property
    def sign(self) -> float:
        return 1.0 if self.setup.direction >= 0 else -1.0

    @property
    def cpu(self) -> float:
        return float(self.setup.counts_per_unit)

    @property
    def start_units(self) -> float:
        return (self.start_counts - self.origin_counts) * self.sign / self.cpu

    def to_counts(self, units: np.ndarray) -> np.ndarray:
        """Path units relative to the start -> absolute drive counts."""
        return self.start_counts + self.sign * np.asarray(units, dtype=float) * self.cpu

    def to_units(self, counts: np.ndarray) -> np.ndarray:
        """Absolute drive counts -> units relative to the start."""
        return (np.asarray(counts, dtype=float) - self.start_counts) * self.sign / self.cpu

    def window(self) -> Tuple[float, float]:
        """Travel window relative to the start point."""
        s = self.start_units
        return (-float(self.setup.travel_neg) - s, float(self.setup.travel_pos) - s)


def check_pair(axes: Sequence[AxisSetup], options: Optional[Dict[str, Any]] = None) -> None:
    """Refusals that need no bus. Raises InterpolationError."""
    if len(axes) != 2:
        raise InterpolationError("two axes together needs exactly two axes")
    a, b = axes
    if a.name == b.name or a.slave == b.slave:
        raise InterpolationError("pick two different axes on two different drives")
    for ax in axes:
        if ax.unit != "mm":
            raise InterpolationError(f"axis {ax.name} is rotary: two axes together needs two linear axes")
        if getattr(ax, "followers", None):
            raise InterpolationError(f"axis {ax.name} is ganged: not supported in two axes together yet")
    if a.unit != b.unit:
        raise InterpolationError("the two axes must use the same unit")
    unknown = sorted(set(options or {}) - set(ALLOWED_OPTIONS) - {"algorithm"})
    if unknown:
        raise InterpolationError(
            "circle and diagonal runs do not take these options: " + ", ".join(unknown)
        )
    if (options or {}).get("algorithm"):
        raise InterpolationError("two axes together has no tuning algorithm to choose")
    check_options(options)


MAX_FEED_FACTORS = 6
FEED_FACTOR_RANGE = (0.05, 4.0)
SCORED_TURNS_RANGE = (1, 10)


def _positive(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InterpolationError(f"{name} must be a number")
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise InterpolationError(f"{name} must be a positive number")
    return v


def check_options(options: Optional[Dict[str, Any]]) -> None:
    """Bounds on the options this mode takes. Raises InterpolationError."""
    opts = options or {}
    for name in ("stroke", "feed"):
        if opts.get(name) is not None:
            _positive(name, opts[name])
    if opts.get("feed_factors") is not None:
        factors = opts["feed_factors"]
        if isinstance(factors, (str, bytes, dict)) or not hasattr(factors, "__iter__"):
            raise InterpolationError("feed_factors must be a list of numbers")
        factors = [_positive("each feed factor", f) for f in factors]
        if not 1 <= len(factors) <= MAX_FEED_FACTORS:
            raise InterpolationError(f"feed_factors takes 1 to {MAX_FEED_FACTORS} values")
        lo, hi = FEED_FACTOR_RANGE
        bad = [f for f in factors if not lo <= f <= hi]
        if bad:
            raise InterpolationError(f"feed factor {bad[0]:g} is outside {lo:g}..{hi:g}")
    if opts.get("match") is not None and not isinstance(opts["match"], bool):
        raise InterpolationError("match must be true or false")
    if opts.get("scored_turns") is not None:
        turns = opts["scored_turns"]
        if isinstance(turns, bool) or not isinstance(turns, (int, float)) or not math.isfinite(float(turns)) \
                or float(turns) != int(turns):
            raise InterpolationError("scored_turns must be a whole number")
        lo, hi = SCORED_TURNS_RANGE
        if not lo <= int(turns) <= hi:
            raise InterpolationError(f"scored_turns must be {lo} to {hi}")


def shifted_setup(p: PairAxis) -> AxisSetup:
    """The axis with its travel window moved to the start point, so the plan's
    room-to-stop rule is measured from where the moves really start."""
    lo, hi = p.window()
    if lo > 0 or hi < 0:
        raise InterpolationError(f"axis {p.setup.name} is outside its travel window")
    return dataclasses.replace(p.setup, travel_neg=-lo, travel_pos=hi)


def make_plan(
    pair: Sequence[PairAxis],
    cycle_us: int,
    options: Optional[Dict[str, Any]] = None,
    feed_cap: Optional[float] = None,
) -> Dict[str, Any]:
    """``feed_cap``: highest base feed (units/s) the axes' gains allow, from lag_feed_cap."""
    check_pair([p.setup for p in pair], options)
    opts = {k: v for k, v in (options or {}).items() if k in ALLOWED_OPTIONS and k != "match"}
    capped = False
    if feed_cap is not None and feed_cap > 0:
        base = float(opts.get("feed") or min(
            contour.default_stimulus(p.setup).feed for p in pair) / 60.0)
        if base > feed_cap:
            opts["feed"] = feed_cap
            capped = True
    try:
        plan = contour.build_plan(shifted_setup(pair[0]), shifted_setup(pair[1]), opts, dt=cycle_us * 1e-6)
    except contour.ContourError as exc:
        raise InterpolationError(str(exc)) from None
    # The plan's box is relative to the start; report it relative to the
    # session origin like every other position on screen.
    for p in pair:
        lo, hi = plan["box"][p.setup.name]
        plan["box"][p.setup.name] = [round(lo + p.start_units, 4), round(hi + p.start_units, 4)]
    if capped:
        plan["notes"].insert(0, (
            f"Feed lowered to {feed_cap:.3g} mm/s: speed feedforward is off, "
            "expected lag too close to the following error limit."))
    check_travel(pair, plan)
    return plan


def check_travel(pair: Sequence[PairAxis], plan: Dict[str, Any]) -> None:
    """Every sample of every move inside both travel windows (the core checks too)."""
    for move in plan["moves"]:
        for p, arr in zip(pair, (move.x, move.y)):
            lo, hi = p.window()
            if arr.size and (float(arr.min()) < lo - 1e-9 or float(arr.max()) > hi + 1e-9):
                raise InterpolationError(
                    f"{move.meta['name']}: axis {p.setup.name} would leave its travel window"
                )


def plan_to_json(plan: Dict[str, Any]) -> Dict[str, Any]:
    """The plan without the sample arrays."""
    out = {k: v for k, v in plan.items() if k != "moves"}
    out["moves"] = [
        {k: v for k, v in m.meta.items() if k not in ("room",)} for m in plan["moves"]
    ]
    out["scored_moves"] = sum(1 for m in plan["moves"] if not m.meta.get("creep"))
    return out


class _Stopped(Exception):
    def __init__(self, status: str, error: str) -> None:
        super().__init__(error)
        self.status = status
        self.error = error


@dataclasses.dataclass
class GainAccess:
    """How a matching run reads and writes the two drives (the service's IO).

    ``read(i)`` and ``write(i, values)`` use canonical role names, ``i`` is
    0 or 1 (the pair's order). ``write`` returns what the drive holds after
    rounding. ``limits(i, role)`` -> (lo, hi); ``writable(i, role)`` -> bool.
    """

    read: Callable[[int], Dict[str, float]]
    write: Callable[[int, Dict[str, float]], Dict[str, float]]
    limits: Callable[[int, str], Sequence[float]]
    writable: Callable[[int, str], bool]


class InterpolationRun:
    def __init__(
        self,
        bus: MotionBus,
        pair: Sequence[PairAxis],
        cycle_us: int,
        options: Optional[Dict[str, Any]] = None,
        cancel: Optional[threading.Event] = None,
        run_dir: Optional[str] = None,
        progress: Optional[Callable[[str, int, int], None]] = None,
        on_move: Optional[Callable[[Dict[str, Any]], None]] = None,
        feed_cap: Optional[float] = None,
        gains: Optional[GainAccess] = None,
        log: Optional[Callable[[str], None]] = None,
        feed_cap_fn: Optional[Callable[[], Optional[float]]] = None,
    ) -> None:
        self.feed_cap_fn = feed_cap_fn
        self.feed_cap = feed_cap
        self.bus = bus
        self.pair = list(pair)
        self.cycle_us = int(cycle_us)
        self.dt = self.cycle_us * 1e-6
        self.options = dict(options or {})
        self.cancel = cancel or threading.Event()
        self.run_dir = run_dir
        self._progress = progress
        self._on_move = on_move
        self._log = log
        self.gains = gains
        self.results: List[Dict[str, Any]] = []
        self.plan: Optional[Dict[str, Any]] = None
        self._played = 0
        self._of = 0
        self._phase = "before"

    @property
    def name(self) -> str:
        return "+".join(p.setup.name for p in self.pair)

    @property
    def matching(self) -> bool:
        return bool(self.options.get("match"))

    def _say(self, message: str, step: int, of: int) -> None:
        if self._progress is not None:
            try:
                self._progress(message, step, of)
            except Exception:  # noqa: BLE001 - the UI never stops a run
                pass

    def _snapshot_cmds(self) -> Tuple[Dict[int, Any], Any]:
        snap = self.bus.snapshot()
        return {a.position: a for a in snap.axes}, snap

    def _check_start(self) -> None:
        by, snap = self._snapshot_cmds()
        if snap.stop_latched:
            raise RuntimeError(f"stop is latched ({snap.stop_reason})")
        for p in self.pair:
            a = by.get(p.setup.slave)
            if a is None or not a.enabled or a.fault:
                raise RuntimeError(f"axis {p.setup.name} is not enabled")
            if abs(float(a.cmd_counts) - p.start_counts) > START_TOLERANCE_COUNTS:
                raise RuntimeError(
                    f"axis {p.setup.name} is not back on its start point "
                    f"({abs(float(a.cmd_counts) - p.start_counts):.0f} counts off)"
                )

    def _restart_points(self) -> None:
        """After a gain write (the drive was switched off and on) the command
        is wherever the axis settled: the moves start from there now."""
        by, _ = self._snapshot_cmds()
        for p in self.pair:
            a = by.get(p.setup.slave)
            if a is not None:
                p.start_counts = float(a.cmd_counts)
        if self.plan is not None:
            check_travel(self.pair, self.plan)

    def _play(self, move: Any, label: str = "") -> Dict[str, Any]:
        """Play one move on both axes, save its CSV, return its metrics. Raises _Stopped."""
        if self.cancel.is_set():
            raise _Stopped("cancelled", "cancelled")
        self._check_start()
        self._played += 1
        i = self._played
        meta = move.meta
        what = meta["name"] + f" at {meta['feed']:.3g} mm/s"
        self._say(f"{label + ': ' if label else ''}{what}", min(i, self._of), self._of)
        trajs = {
            self.pair[0].setup.slave: self.pair[0].to_counts(move.x),
            self.pair[1].setup.slave: self.pair[1].to_counts(move.y),
        }
        try:
            handle = self.bus.play(
                trajs, pre_s=PRE_S, post_s=POST_S,
                capture_slaves=[p.setup.slave for p in self.pair],
            )
        except MotionStopped:
            raise _Stopped("cancelled", "cancelled") from None
        capture = wait_play(handle, self.cancel, move.x.size * self.dt)
        self._save_csv(i, meta, capture)
        if capture.aborted:
            reason = str(capture.abort_reason or "stopped")
            snap = self.bus.snapshot()
            if is_obstruction(snap.stop_reason):
                reason = snap.stop_reason
            if self.cancel.is_set() or reason == "cancelled" or getattr(self.bus, "stop_pressed", False):
                raise _Stopped("cancelled", "cancelled")
            raise _Stopped("failed", f"{what}: {reason}. Remaining moves not run.")
        result = self._measure(meta, capture)
        result["index"] = i
        result["phase"] = self._phase
        if label:
            result["label"] = label
        return result

    def _scored(self) -> List[Any]:
        return [m for m in self.plan["moves"] if not m.meta.get("creep")] if self.plan else []

    def _match_moves(self) -> List[Any]:
        """The short set a matching step plays: every shape once at the test feed."""
        moves = self._scored()
        base = [m for m in moves if m.meta.get("feed_factor") == 1.0]
        if not base and moves:
            first = moves[0].meta.get("feed_factor")
            base = [m for m in moves if m.meta.get("feed_factor") == first]
        return base

    def _emit(self, result: Dict[str, Any]) -> None:
        if self._on_move is not None and not result.get("creep"):
            try:
                self._on_move(result)
            except Exception:  # noqa: BLE001
                pass

    def _measure_set(self, label: str) -> Dict[str, Any]:
        """One matching measurement: lags from the diagonals, worst circle RMS."""
        rs = []
        for move in self._match_moves():
            r = self._play(move, label)
            self.results.append(r)
            self._emit(r)
            rs.append(r)
        diags = [r for r in rs if r.get("scored") and r["kind"] == "diagonal"]
        circles = [r for r in rs if r.get("scored") and r["kind"] == "circle"]
        if not diags:
            raise _Stopped("failed", "no diagonal could be scored: lags not measured")
        return {
            "tau": [float(np.mean([r["tau"][0] for r in diags])), float(np.mean([r["tau"][1] for r in diags]))],
            "circle_rms": max((float(r["contour_rms"]) for r in circles), default=0.0),
        }

    def run(self) -> Dict[str, Any]:
        """Returns {"status", "error", "report", "results", "plan"} and, when
        matching, "after" (report of the verify pass) and "match".

        status: dry_run (measured only), improved (matched, gains written),
        no_change (matching ran, nothing kept), failed, cancelled. A failed or
        cancelled matching run writes the starting gains back.
        """
        error = ""
        status = "dry_run"
        match: Optional[Dict[str, Any]] = None
        matcher = None
        after_report = None
        try:
            if self.matching and self.gains is None:
                raise InterpolationError("matching needs access to the drive gains")
            self.plan = make_plan(self.pair, self.cycle_us, self.options, self.feed_cap)
            moves = self.plan["moves"]
            self._of = len(moves)
            if self.matching:
                from . import matcher as matcher_mod  # noqa: PLC0415

                # before + up to 2 baselines and 6 trials of the short set + verify
                self._of = len(moves) + 8 * len(self._match_moves()) + len(self._scored())
            for move in moves:
                r = self._play(move)
                self.results.append(r)
                self._emit(r)
            self._check_start()
            if self.matching:
                self._phase = "match"
                g = self.gains

                def write(i: int, values: Dict[str, float]) -> Dict[str, float]:
                    try:
                        stored = g.write(i, values)
                    finally:
                        self._restart_points()
                    return stored

                matcher = matcher_mod.Matcher(
                    [p.setup.name for p in self.pair], self._measure_set, g.read, write,
                    limits=g.limits, writable=g.writable, cancel=self.cancel,
                    log=lambda s: self._log(s) if self._log else None,
                )
                try:
                    match = matcher.run()
                except matcher_mod.MatchCancelled:
                    raise _Stopped("cancelled", "cancelled") from None
                status = "improved" if match["status"] == "matched" else "no_change"
                if match["changes"]:
                    self._phase = "after"
                    after = []
                    verify = self._scored()
                    if self.feed_cap_fn is not None:
                        # Lower gains trail further: the feed cap again, on the gains now on the drives.
                        cap = self.feed_cap_fn()
                        if cap is not None and (self.feed_cap is None or cap < self.feed_cap):
                            self.feed_cap = cap
                            self.plan = make_plan(self.pair, self.cycle_us, self.options, cap)
                            verify = self._scored()
                    for move in verify:
                        r = self._play(move, "verify")
                        self.results.append(r)
                        self._emit(r)
                        after.append(r)
                    self._check_start()
                    after_report = contour.contour_report(after, axes=[p.setup.name for p in self.pair])
                    after_report["summary"] = [x for x in after_report["summary"]
                                               if x != "Nothing was written to a drive."]
        except _Stopped as exc:
            status, error = exc.status, exc.error
        except InterpolationError as exc:
            status, error = "failed", str(exc)
        except Exception as exc:  # noqa: BLE001 - a run never dies without a record
            status = "cancelled" if getattr(self.bus, "stop_pressed", False) else "failed"
            error = "cancelled" if status == "cancelled" else str(exc) if isinstance(exc, RuntimeError) else f"{type(exc).__name__}: {exc}"
        restored = None
        if status in ("failed", "cancelled") and matcher is not None and any(matcher.touched):
            restored = self._restore(matcher)
            if restored:  # a write-back failed: that is the line to read first
                error = restored + (f" ({error})" if error else "")
            if match is not None:  # the verify pass stopped: the drives hold the starting gains again
                match = dict(match, status=status, restored=restored or "starting gains written back")
        before = [r for r in self.results if r.get("scored") and r.get("phase") == "before"]
        report = contour.contour_report(before, axes=[p.setup.name for p in self.pair]) if before else None
        if match is not None and report is not None:
            report["summary"] = [s for s in report["summary"] if s != "Nothing was written to a drive."]
        out = {
            "status": status,
            "error": error,
            "report": report,
            "results": self.results,
            "plan": plan_to_json(self.plan) if self.plan else None,
        }
        if self.matching:
            out["after"] = after_report
            out["match"] = match
            if matcher is not None and match is None:  # stopped mid-way: what was tried
                out["match"] = {"status": status, "trials": [t.to_dict() for t in matcher.trials],
                                "changes": {}, "restored": restored or "starting gains written back"}
        return out

    def _restore(self, matcher: Any) -> str:
        """Write the starting gains back to every axis that changed. Returns a note on failure."""
        bad = []
        for i, name in enumerate(matcher.names):
            # every role ever written, whatever the record says it holds now
            changed = {r: float(matcher.original[i][r]) for r in matcher.touched[i] if r in matcher.original[i]}
            if not changed:
                continue
            try:
                self.gains.write(i, changed)
                matcher.gains[i].update(changed)
            except Exception as exc:  # noqa: BLE001
                bad.append(f"{name}: {exc}")
        return ("starting gains NOT restored on " + "; ".join(bad)) if bad else ""

    def _measure(self, meta: Dict[str, Any], capture: Any) -> Dict[str, Any]:
        a, b = self.pair
        offset = int(getattr(capture, "pre_rows", round(PRE_S / self.dt)))
        return contour.measure_move(
            meta,
            a.to_units(capture.cmd[a.setup.slave]),
            b.to_units(capture.cmd[b.setup.slave]),
            a.to_units(capture.pos[a.setup.slave]),
            b.to_units(capture.pos[b.setup.slave]),
            self.dt,
            offset=offset,
        )

    def _save_csv(self, i: int, meta: Dict[str, Any], capture: Any) -> None:
        if not self.run_dir:
            return
        try:
            os.makedirs(self.run_dir, exist_ok=True)
            a, b = self.pair
            name = f"{i:02d}_{meta['name'].replace(' ', '_').replace('+', 'p').replace('-', 'm')}.csv"
            cols = [
                np.asarray(capture.t, dtype=float),
                a.to_units(capture.cmd[a.setup.slave]), a.to_units(capture.pos[a.setup.slave]),
                b.to_units(capture.cmd[b.setup.slave]), b.to_units(capture.pos[b.setup.slave]),
            ]
            n = min(len(c) for c in cols)
            with open(os.path.join(self.run_dir, name), "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                an, bn = a.setup.name, b.setup.name
                w.writerow(["t", f"{an}_cmd", f"{an}_pos", f"{bn}_cmd", f"{bn}_pos"])
                for k in range(n):
                    w.writerow([f"{cols[0][k]:.6f}"] + [f"{c[k]:.7f}" for c in cols[1:]])
        except Exception:  # noqa: BLE001 - a missing CSV must not stop the run
            pass
