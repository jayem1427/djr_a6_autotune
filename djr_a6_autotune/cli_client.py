"""The command-line commands that talk to the running app (client.py).

    djr_a6_autotune status
    djr_a6_autotune watch [--all] [--until-run-ends]
    djr_a6_autotune runs list [--axis X] [--limit N]
    djr_a6_autotune runs show RUN
    djr_a6_autotune runs step RUN AXIS STEP [--trace]
    djr_a6_autotune params AXIS
    djr_a6_autotune backups AXIS
    djr_a6_autotune preview AXIS (--backup ID | --run RUN --step N)
    djr_a6_autotune marks list RUN
    djr_a6_autotune marks add RUN AXIS STEP [--kind K] [--severity S] [--note TEXT]
    djr_a6_autotune marks rm RUN AXIS STEP
    djr_a6_autotune limits RUN [--axis X]
    djr_a6_autotune propose retune AXIS RUN [--ceiling KEY=VALUE]
    djr_a6_autotune propose restore AXIS BACKUP
    djr_a6_autotune proposal ID
    djr_a6_autotune stop

Each takes ``--port P`` (default 8765) and ``--json``. Text is for people and
JSON (the same shapes the MCP tools return) is for programs. The same powers as
MCP: read, mark, propose, stop. Nothing here starts motion or writes a drive.

Exit codes: 0 done, 1 the app refused, 2 bad usage, 3 the app is not running.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from .client import DEFAULT_PORT, KINDS, SEVERITIES, AppClient, AppError, Tools, event_json, event_line

COMMANDS = ("status", "watch", "runs", "params", "backups", "preview", "marks", "limits", "propose", "proposal", "stop")


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------


def port_number(text: str) -> int:
    """argparse type for --port: 1-65535. http.client wraps a larger number
    (70000 went to port 4464), so it is refused here."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a port number: {text!r}") from None
    if not 1 <= value <= 65535:
        raise argparse.ArgumentTypeError(f"port must be 1-65535, not {value}")
    return value


def step_number(text: str) -> int:
    """argparse type for a step: a whole number, 1 or more."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a step number: {text!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"step must be 1 or more, not {value}")
    return value


def positive(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number: {text!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be 1 or more, not {value}")
    return value


def add_commands(sub: Any) -> None:
    """Add the client commands to the main parser's subparsers."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--port", type=port_number, default=DEFAULT_PORT, help=f"the port the app listens on (default {DEFAULT_PORT})")
    common.add_argument("--json", action="store_true", help="print JSON for programs instead of text")
    kw = {"parents": [common]}

    sub.add_parser("status", help="app: connection, axes, stop latch, run in progress", **kw)
    p = sub.add_parser("watch", help="app: follow events live, one line each (--json: one JSON object each)", **kw)
    p.add_argument("--all", action="store_true", help="every event, status ticks and traces included")
    p.add_argument("--until-run-ends", action="store_true", help="exit when the next run finishes")

    runs = sub.add_parser("runs", help="app: past runs").add_subparsers(dest="action", required=True, metavar="list|show|step")
    p = runs.add_parser("list", help="past runs, newest first", **kw)
    p.add_argument("--axis", help="only runs that tuned this axis")
    p.add_argument("--limit", type=positive, default=20, help="most runs to show (default 20, max 100)")
    p = runs.add_parser("show", help="one run: result and steps", **kw)
    p.add_argument("run")
    p = runs.add_parser("step", help="one step of a run: metrics, spectrum peaks, trace", **kw)
    p.add_argument("run")
    p.add_argument("axis")
    p.add_argument("step", type=step_number)
    p.add_argument("--trace", action="store_true", help="print the trace (at most 200 points)")

    p = sub.add_parser("params", help="app: parameters on the drive now", **kw)
    p.add_argument("axis")
    p = sub.add_parser("backups", help="app: parameter backups of an axis", **kw)
    p.add_argument("axis")
    p = sub.add_parser("preview", help="app: what a backup or a step's gains would change (writes nothing)", **kw)
    p.add_argument("axis")
    p.add_argument("--backup", default="", metavar="ID")
    p.add_argument("--run", default="", metavar="RUN")
    p.add_argument("--step", type=step_number, default=None, metavar="N")

    marks = sub.add_parser("marks", help="app: marks on the steps of a run").add_subparsers(dest="action", required=True, metavar="list|add|rm")
    p = marks.add_parser("list", help="marks on a run", **kw)
    p.add_argument("run")
    p = marks.add_parser("add", help="mark a step of a finished run", **kw)
    p.add_argument("run")
    p.add_argument("axis")
    p.add_argument("step", type=step_number)
    p.add_argument("--kind", choices=KINDS, default="ringing")
    p.add_argument("--severity", choices=SEVERITIES, default="slight")
    p.add_argument("--note", default="")
    p = marks.add_parser("rm", help="remove the mark on a step", **kw)
    p.add_argument("run")
    p.add_argument("axis")
    p.add_argument("step", type=step_number)

    p = sub.add_parser("limits", help="app: re-tune limits from the marks on a run", **kw)
    p.add_argument("run")
    p.add_argument("--axis")

    prop = sub.add_parser("propose", help="app: put a re-tune or restore on the Tune screen (does not start it)")
    prop = prop.add_subparsers(dest="action", required=True, metavar="retune|restore")
    p = prop.add_parser("retune", help="re-tune an axis within the limits from a run's marks", **kw)
    p.add_argument("axis")
    p.add_argument("run")
    p.add_argument("--ceiling", action="append", default=[], metavar="KEY=VALUE",
                   help="a tighter limit than the marks give (repeatable)")
    p = prop.add_parser("restore", help="restore a parameter backup", **kw)
    p.add_argument("axis")
    p.add_argument("backup")

    p = sub.add_parser("proposal", help="app: state of a proposal", **kw)
    p.add_argument("id")
    sub.add_parser("stop", help="app: STOP key: ramp down, drives off, latch (not an E-stop)", **kw)


# --------------------------------------------------------------------------
# Running a command
# --------------------------------------------------------------------------


class UsageError(Exception):
    pass


def run(args: argparse.Namespace, tools: Optional[Tools] = None) -> int:
    tools = tools or Tools(AppClient(args.port, client="cli"))
    if args.command == "watch":
        try:
            return asyncio.run(_watch(args, tools.client))
        except AppError as exc:
            return _fail(args, str(exc), exc.code)
    try:
        data, text = _dispatch(args, tools)
    except UsageError as exc:
        return _fail(args, str(exc), 2)
    except AppError as exc:
        return _fail(args, str(exc), exc.code)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(text(data))
    return 0


async def _watch(args: argparse.Namespace, client: AppClient) -> int:
    """Print events as they come. Ends on Ctrl-C, when the app quits (3), or
    with --until-run-ends at the next tune.finished (0)."""
    from datetime import datetime  # noqa: PLC0415

    async for ev in client.events():
        if args.json:
            if args.all or event_line(ev) or ev.get("type") == "tune.measurement":
                print(json.dumps(ev if args.all else event_json(ev), ensure_ascii=False), flush=True)
        else:
            line = event_line(ev) or (ev.get("type", "") if args.all else "")
            if line:
                print(f"{datetime.now().strftime('%H:%M:%S')}  {line}", flush=True)
        if args.until_run_ends and ev.get("type") == "tune.finished":
            return 0 if ev.get("status") in ("improved", "margin_limited", "no_change", "dry_run") else 1
    return 3


def _fail(args: argparse.Namespace, message: str, code: int) -> int:
    if getattr(args, "json", False):
        print(json.dumps({"error": message, "code": code}), file=sys.stderr)
    else:
        print(f"djr_a6_autotune: {message}", file=sys.stderr)
    return code


def _dispatch(args: argparse.Namespace, t: Tools):
    cmd, action = args.command, getattr(args, "action", None)
    if cmd == "status":
        return t.status(), _t_status
    if cmd == "runs" and action == "list":
        return t.list_runs(args.limit, args.axis), _t_runs
    if cmd == "runs" and action == "show":
        return t.get_run(args.run), _t_run
    if cmd == "runs" and action == "step":
        data = t.get_step(args.run, args.axis, args.step)
        if not args.trace:
            data = {k: v for k, v in data.items() if k != "trace"} if args.json else data
        return data, lambda d: _t_step(d, args.trace)
    if cmd == "params":
        return t.get_params(args.axis), _t_params
    if cmd == "backups":
        return t.list_backups(args.axis), _t_backups
    if cmd == "preview":
        if bool(args.backup) == bool(args.run):
            raise UsageError("preview needs --backup ID, or --run RUN with --step N")
        if args.run and args.step is None:
            raise UsageError("preview --run needs --step N")
        return t.preview_gains(args.axis, args.backup, args.run, args.step), _t_preview
    if cmd == "marks" and action == "list":
        return t.list_feedback(args.run), _t_marks
    if cmd == "marks" and action == "add":
        return t.mark_step(args.run, args.axis, args.step, args.kind, args.severity, args.note), _t_marks
    if cmd == "marks" and action == "rm":
        return t.remove_mark(args.run, args.axis, args.step), _t_marks
    if cmd == "limits":
        return t.limits_from_feedback(args.run, args.axis), _t_limits
    if cmd == "propose" and action == "retune":
        return t.propose_retune(args.axis, args.run, _ceilings(args.ceiling) or None), _t_proposal
    if cmd == "propose" and action == "restore":
        return t.propose_restore(args.axis, args.backup), _t_proposal
    if cmd == "proposal":
        return t.get_proposal(args.id), _t_proposal
    if cmd == "stop":
        return t.stop(), lambda _d: "STOP sent. Axes ramp down, drives off, stop latched. Clear it in the app."
    raise UsageError(f"unknown command {cmd} {action or ''}".strip())


def _ceilings(pairs: Iterable[str]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for pair in pairs:
        key, sep, text = pair.partition("=")
        try:
            if not sep or not key.strip():
                raise ValueError
            out[key.strip()] = float(text)
        except ValueError:
            raise UsageError(f"--ceiling needs KEY=NUMBER, got {pair!r}") from None
    return out


# --------------------------------------------------------------------------
# Text: instrument-panel voice (docs/UI.md), units on every number
# --------------------------------------------------------------------------

DASH = "-"


def _v(value: Any, digits: int = 2) -> str:
    if value is None or value == "":
        return DASH
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        value = value + 0.0 if value else 0.0  # no "-0"
        return f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{value:.0f}"
    return str(value)


def _table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    cells = [[str(h) for h in header]] + [[_v(c) if not isinstance(c, str) else c for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(header))]
    lines = ["  ".join(c.ljust(widths[i]) for i, c in enumerate(r)).rstrip() for r in cells]
    return "\n".join(lines)


def _kv(pairs: Sequence[Sequence[Any]]) -> str:
    width = max(len(k) for k, _ in pairs)
    return "\n".join(f"{k.ljust(width)}  {v}" for k, v in pairs)


def _u(value: Any, unit: str) -> str:
    """A number with its unit, or a dash."""
    return DASH if value is None else f"{_v(value)} {unit}"


def _t_status(d: Dict[str, Any]) -> str:
    run = d.get("run")
    head = _kv([
        ("bus", ("connected, simulated" if d["simulated"] else "connected, real drives") if d["connected"] else "not connected"),
        ("stop", f"latched: {d['stop_reason']}" if d["stop_latched"] else "clear"),
        ("run", f"{run['run_id']}  axis {run.get('axis') or DASH}  {run.get('phase') or ''}".rstrip() if run else "none"),
        *([("apply", f"run {d['apply']['run_id']}: new gains on {', '.join(d['apply']['axes'])} not applied yet (answer in the app)")]
          if d.get("apply") else []),
    ])
    if not d["axes"]:
        return head
    rows = [(a["name"], a.get("unit") or DASH, a["armed"], a["fault"], a["tunable"]) for a in d["axes"]]
    return head + "\n\n" + _table(("axis", "unit", "armed", "fault", "tunable"), rows)


def _arrow(before: Any, after: Any) -> str:
    return f"{_v(before)} -> {_v(after)}"


def _t_runs(d: Dict[str, Any]) -> str:
    if not d["runs"]:
        return "no runs"
    rows = []
    for r in d["runs"]:
        result = "  ".join(f"{a} {_arrow(x['error_rms_before'], x['error_rms_after'])}" for a, x in (r.get("result") or {}).items())
        rows.append((r["run_id"], _date(r.get("started")), ",".join(r.get("axes") or []), _hz(r.get("speed_ceiling_hz")),
                     r.get("status") or DASH, result or DASH))
    shown = f"{len(d['runs'])} of {d['total']} runs" if d["total"] > len(d["runs"]) else f"{d['total']} runs"
    return _table(("run", "started", "axes", "ceiling", "status", "rms error before -> after (0.001 unit)"), rows) + f"\n{shown}"


def _hz(value: Any) -> str:
    return f"{value:g} Hz" if isinstance(value, (int, float)) and not isinstance(value, bool) else DASH


def _date(value: Any) -> str:
    return str(value or DASH).replace("T", " ")[:19]


def _t_run(d: Dict[str, Any]) -> str:
    pairs = [("run", d["run_id"]), ("started", _date(d.get("started"))), ("status", d.get("status") or DASH),
             ("axes", ", ".join(d.get("axes") or []) or DASH), ("mode", d.get("mode") or DASH),
             ("ceiling", _hz(d.get("speed_ceiling_hz")))]
    if d.get("dry_run"):
        pairs.append(("dry run", "yes"))
    if d.get("parent_run"):
        pairs.append(("re-tune of", d["parent_run"]))
    if d.get("apply"):
        pairs.append(("apply", ", ".join(f"{a} {v}" for a, v in d["apply"]["axes"].items())))
    out = [_kv(pairs)]
    for axis, ba in (d.get("before_after") or {}).items():
        b, a = ba["before"], ba["after"]
        out.append(f"\n{axis}  rms error {_arrow(b['error_rms'], a['error_rms'])}  peak {_arrow(b['error_peak'], a['error_peak'])}"
                   f"  (0.001 unit)  backup before: {ba.get('backup_before') or DASH}")
        changed = [(k, b["gains"].get(k), v) for k, v in a["gains"].items() if b["gains"].get(k) != v]
        if changed:
            out.append(_table(("  gain", "before", "after"), [(f"  {k}", x, y) for k, x, y in changed]))
    if d.get("steps"):
        out.append("")
        out.append(_steps(d["steps"]))
    return "\n".join(out)


def _steps(steps: List[Dict[str, Any]]) -> str:
    rows = []
    for s in steps:
        g = s.get("gains") or {}
        mark = s.get("mark")
        rows.append((s.get("axis") or DASH, s.get("step"), s.get("label") or DASH, s.get("verdict") or DASH,
                     g.get("speed_gain_hz"), g.get("pos_gain_rad_s"), g.get("integral_ms"),
                     s.get("error_rms"), s.get("error_peak"), s.get("rest_noise_pct"),
                     f"{mark['kind']} {mark['severity']}" if mark else ""))
    return _table(("axis", "step", "label", "verdict", "speed Hz", "pos rad/s", "integ ms",
                   "rms 0.001u", "peak 0.001u", "rest %", "mark"), rows)


def _t_step(d: Dict[str, Any], trace: bool) -> str:
    g = d.get("gains") or {}
    pairs = [("step", f"{d.get('axis')} {d.get('step')}  {d.get('label') or ''}".rstrip()), ("verdict", d.get("verdict") or DASH),
             ("rms error", _u(d.get("error_rms"), "(0.001 unit)")), ("peak error", _u(d.get("error_peak"), "(0.001 unit)")),
             ("rest noise", _u(d.get("rest_noise_pct"), "%")), ("torque peak", _u(d.get("torque_peak_pct"), "%"))]
    if d.get("why"):
        pairs.append(("why", d["why"]))
    if d.get("mark"):
        m = d["mark"]
        pairs.append(("mark", f"{m['kind']} {m['severity']}, {m.get('source') or DASH}" + (f": {m['note']}" if m.get("note") else "")))
    out = [_kv(pairs)]
    if g:
        out.append("\n" + _table(("gain", "value"), sorted(g.items())))
    if d.get("spectrum_peaks"):
        out.append("\n" + _table(("peak Hz", "amplitude"), [(p["freq_hz"], f"{p['amp']:.4g}") for p in d["spectrum_peaks"]]))
    tr = d.get("trace") or {}
    if trace and tr.get("ferr"):
        dt = tr.get("dt_s") or 0.0
        rows = [(f"{i * dt * 1000:.1f}", c, None if f is None else round(f * 1000, 3), q)
                for i, (c, f, q) in enumerate(zip(tr.get("cmd") or [], tr["ferr"], tr.get("torque_pct") or [None] * len(tr["ferr"])))]
        out.append("\n" + _table(("t ms", "cmd unit", "error 0.001u", "torque %"), rows))
    elif tr.get("ferr"):
        out.append(f"\ntrace: {len(tr['ferr'])} points (--trace prints them)")
    return "\n".join(out)


def _t_params(d: Dict[str, Any]) -> str:
    return _table(("key", "parameter", "value", "unit"),
                  [(p["key"], p.get("label") or DASH, p.get("value"), p.get("unit") or "") for p in d["params"]])


def _t_backups(d: Dict[str, Any]) -> str:
    if not d["backups"]:
        return "no backups"
    return _table(("backup", "created", "label"), [(b["id"], _date(b.get("created")), b.get("label") or "") for b in d["backups"]])


def _t_preview(d: Dict[str, Any]) -> str:
    changes = d.get("changes") or []
    if not changes:
        return "no change: the drive already holds these values"
    return _table(("key", "parameter", "now", "new", "unit"),
                  [(c["key"], c.get("label") or DASH, c.get("old"), c.get("new"), c.get("unit") or "") for c in changes])


def _t_marks(d: Dict[str, Any]) -> str:
    if not d["marks"]:
        return "no marks"
    return _table(("axis", "step", "kind", "severity", "source", "note"),
                  [(m.get("axis"), m.get("step"), m.get("kind"), m.get("severity"), m.get("source") or DASH, m.get("note") or "")
                   for m in d["marks"]])


def _t_limits(d: Dict[str, Any]) -> str:
    out = [_kv([("run", d.get("run_id") or DASH), ("axis", d.get("axis") or DASH),
                ("ceiling", _hz(d.get("speed_ceiling_hz"))),
                ("usable", _v(bool(d.get("usable")))), ("from step", _v(d.get("step")))])]
    if d.get("reasons"):
        out.append("\n" + _table(("option", "max", "reason"), [(r["option"], r.get("value"), r.get("text") or "") for r in d["reasons"]]))
    for line in (d.get("notes") or []) + (d.get("warnings") or []):
        out.append(f"note: {line}")
    return "\n".join(out)


def _t_proposal(d: Dict[str, Any]) -> str:
    pairs = [("proposal", d.get("id") or DASH), ("kind", f"{d.get('kind')} {d.get('axis')}"), ("status", d.get("status") or DASH)]
    if d.get("run_id"):
        pairs.append(("from run", d["run_id"]))
    if d.get("backup_id"):
        pairs.append(("backup", d["backup_id"]))
    if d.get("source"):
        pairs.append(("source", d["source"].upper()))
    if d.get("status") == "pending" and d.get("expires_in_s") is not None:
        pairs.append(("expires in", f"{d['expires_in_s']} s"))
    if d.get("reason"):
        pairs.append(("reason", d["reason"]))
    if d.get("new_run_id"):
        pairs.append(("new run", d["new_run_id"]))
    out = [_kv(pairs)]
    reasons = (d.get("limits") or {}).get("reasons") or []
    if reasons:
        out.append("\n" + _table(("option", "max", "reason"), [(r["option"], r.get("value"), r.get("text") or "") for r in reasons]))
    changes = d.get("changes") or []
    if changes:
        out.append("\n" + _t_preview({"changes": changes}))
    if d.get("status") == "pending":
        out.append("\nWaiting on the Tune screen. Start: the person at the machine, in the app.")
    return "\n".join(out)
