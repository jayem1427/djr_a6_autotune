"""The ``djr_a6_autotune`` command.

    djr_a6_autotune                      start the app (local web UI in its own window)
    djr_a6_autotune serve [--host H] [--allowed-host NAME] [--port P] [--no-window] [--sim]
    djr_a6_autotune interfaces           list network interfaces the core can open
    djr_a6_autotune scan IFACE           list the drives on an interface
    djr_a6_autotune tune --axis X [--axis Y] [--simultaneous] [--profile P]
                  [--dry-run] [--sim] [--yes]
    djr_a6_autotune import-linuxcnc PATH [--save]
    djr_a6_autotune bus status|take|give  hand the EtherCAT port over from / back to LinuxCNC
    djr_a6_autotune mcp [--port P]       MCP server on stdio for the app running on this PC
    djr_a6_autotune check                is this PC set up for real drives? Changes nothing
    djr_a6_autotune --version

``tune`` runs headless on the saved setup (or the built-in simulated machine
with ``--sim``): connect, arm the axes where they stand, tune, disarm.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from typing import Any, Dict, List, Optional

from .contracts import TuneRequest
from .service import AutotuneService, ServiceError, default_sim_setup, setup_to_dict


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="djr_a6_autotune", description="Standalone EtherCAT servo tuning for CiA402 drives."
    )
    from . import __version__  # noqa: PLC0415

    parser.add_argument("--version", action="version", version=f"djr_a6_autotune {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("check", help="check what real drives need on this PC (changes nothing)")

    serve = sub.add_parser("serve", help="start the web UI (default command)")
    serve.add_argument("--host", default="127.0.0.1",
                       help="address to listen on (default 127.0.0.1, this PC only)")
    serve.add_argument("--allowed-host", action="append", default=[], metavar="NAME",
                       help="a host name or address other PCs use to reach this one (repeatable); "
                            "needed with --host 0.0.0.0")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-window", action="store_true", help="do not open a window")
    serve.add_argument("--sim", action="store_true", help="simulated drives only")

    sub.add_parser("interfaces", help="list network interfaces")

    scan = sub.add_parser("scan", help="list the drives on an interface")
    scan.add_argument("interface")

    tune = sub.add_parser("tune", help="tune one or more axes without the UI")
    tune.add_argument("--axis", action="append", required=True, help="axis name (repeatable)")
    tune.add_argument("--simultaneous", action="store_true", help="tune the axes in lockstep")
    tune.add_argument("--profile", default="conservative",
                      choices=("conservative", "balanced", "aggressive"))
    tune.add_argument("--dry-run", action="store_true",
                      help="measure the baseline only, write nothing")
    tune.add_argument("--sim", action="store_true", help="use the simulated machine")
    tune.add_argument("--yes", action="store_true", help="do not ask before moving")
    tune.add_argument("--option", action="append", default=[], metavar="KEY=VALUE",
                      help="engine option override (repeatable)")

    bus = sub.add_parser(
        "bus", help="hand the EtherCAT port over from LinuxCNC's master (take) or back to it (give)"
    )
    bus.add_argument("action", choices=("status", "take", "give"))

    mcp = sub.add_parser("mcp", help="MCP server on stdio, for the app already running on this PC")
    mcp.add_argument("--port", type=int, default=8765, help="the port the app listens on (default 8765)")

    imp = sub.add_parser("import-linuxcnc", help="read a LinuxCNC INI into a setup")
    imp.add_argument("path")
    imp.add_argument("--save", action="store_true", help="store it as the current setup")
    return parser


def _cmd_serve(args: argparse.Namespace) -> int:
    try:
        from .server.app import allowed_hosts_for, run  # noqa: PLC0415 - optional until the UI is used
    except ImportError as exc:
        print(f"djr_a6_autotune: the web server is not available ({exc})", file=sys.stderr)
        return 2
    host = getattr(args, "host", "127.0.0.1")
    allowed = list(getattr(args, "allowed_host", None) or [])
    try:
        allowed_hosts_for(host, allowed)
    except ValueError as exc:
        print(f"djr_a6_autotune: {exc}", file=sys.stderr)
        return 2
    service = AutotuneService(force_sim=getattr(args, "sim", False))
    try:
        run(
            service,
            host=host,
            port=getattr(args, "port", 8765),
            open_window=not getattr(args, "no_window", False),
            allowed_hosts=allowed,
        )
    finally:
        service.close()
    return 0


def _cmd_interfaces(_args: argparse.Namespace) -> int:
    service = AutotuneService()
    rows = service.interfaces()
    if service.fallback_reason:
        print(f"note: {service.fallback_reason}", file=sys.stderr)
    for row in rows:
        kind = "sim" if row.get("is_sim") else (row.get("mac") or "")
        print(f"{row['name']:<28} {kind:<18} {row.get('description', '')}")
    return 0


def _cmd_scan(args: argparse.Namespace) -> int:
    service = AutotuneService()
    rows = service.scan(args.interface)
    if not rows:
        print("no drives found")
        return 1
    print(f"{'pos':>3}  {'vendor':>10}  {'product':>10}  {'state':<6}  {'profile':<16} name")
    for row in rows:
        print(
            f"{row['position']:>3}  0x{row['vendor_id']:08X}  0x{row['product_code']:08X}  "
            f"{row['state']:<6}  {row['profile_id']:<16} {row['name']}"
            + ("" if row["tunable"] else "   (no gain map: monitor and jog only)")
        )
    return 0


def _options(pairs: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for pair in pairs:
        if "=" not in pair:
            raise ServiceError(f"--option needs KEY=VALUE, got {pair!r}")
        key, text = pair.split("=", 1)
        try:
            out[key.strip()] = json.loads(text)
        except json.JSONDecodeError:
            out[key.strip()] = text
    return out


class _Printer:
    """Readable progress on a terminal."""

    def __init__(self) -> None:
        self.finished: Optional[Dict[str, Any]] = None
        self.done = threading.Event()

    def __call__(self, event: Dict[str, Any]) -> None:
        kind = event.get("type")
        if kind == "tune.started":
            print(f"run {event['run_id']}: about {event['estimate_s']} s at most")
        elif kind == "tune.progress":
            step = f" [{event['step']}/{event['of']}]" if event.get("step") and event.get("of") else ""
            print(f"  {event['axis']:<4} {event['phase']:<11}{step} {event['message']}")
        elif kind == "tune.measurement":
            m = event["metrics"]
            torque = m.get("torque_peak_pct")
            print(
                f"  {event['axis']:<4}   {event['label']:<24} {event['verdict']:<8} "
                f"peak {m['ferr_peak']:.5f}  rms {m['ferr_rms']:.5f}  score {m['score']:.5f}"
                + (f"  torque {torque:.0f}%" if torque is not None else "")
                + (f"  ({event['why']})" if event.get("why") else "")
            )
        elif kind == "log" and event.get("level") in ("warn", "error"):
            print(f"  {event['level'].upper()}: {event['message']}")
        elif kind == "stop":
            print(f"  STOP: {event['reason']}")
        elif kind == "tune.finished":
            self.finished = event
            self.done.set()


def _cmd_tune(args: argparse.Namespace) -> int:
    service = AutotuneService(force_sim=args.sim)
    printer = _Printer()
    service.subscribe(printer)
    setup = service.get_setup()
    if args.sim and not setup.interface.startswith("sim://"):
        setup = default_sim_setup()
    names = {a.name for a in setup.axes}
    missing = [a for a in args.axis if a not in names]
    if missing:
        print(
            f"djr_a6_autotune: unknown axis {', '.join(missing)} (setup has: "
            f"{', '.join(sorted(names)) or 'no axes'})",
            file=sys.stderr,
        )
        return 2
    request = TuneRequest(
        axes=list(args.axis),
        mode="simultaneous" if args.simultaneous else "sequential",
        profile=args.profile,
        dry_run=args.dry_run,
        options=_options(args.option),
    )
    armed: List[str] = []
    code = 1
    try:
        service.connect(setup)
        state = service.status()
        print(f"connected to {state['interface']} ({'simulated' if state['sim'] else 'REAL DRIVES'})")
        if not state["sim"] and not args.yes:
            print(
                "The axes below will be enabled where they stand and moved back and forth:\n  "
                + ", ".join(args.axis)
                + "\nKeep a hand on the E-stop. Type 'yes' to continue: ",
                end="",
                flush=True,
            )
            if sys.stdin.readline().strip().lower() != "yes":
                print("not started")
                return 1
        for name in args.axis:
            out = service.arm(name) or {}
            armed.append(name)
            if out.get("warning"):
                print(f"warning: {out['warning']}", file=sys.stderr)
        service.start_tune(request)
        try:
            while not printer.done.wait(0.2):
                pass
        except KeyboardInterrupt:
            print("\ncancelling: restoring the gains the drives started with...")
            service.cancel_tune()
            printer.done.wait(120.0)
        service.wait_tune(30.0)
        finished = printer.finished or {}
        print(f"\nresult: {str(finished.get('status', 'unknown')).upper()}")
        for name, summary in (finished.get("summary") or {}).items():
            print(f"  {name}: {summary['status']} - {summary['reason']}")
            before, after = summary.get("before", {}), summary.get("after", {})
            for key in sorted(k for k in after if k != "metrics"):
                if before.get(key) != after.get(key):
                    print(f"      {key}: {before.get(key)} -> {after.get(key)}")
            for note in summary.get("notes", []):
                print(f"      note: {note}")
        run_id = finished.get("run_id")
        if run_id:
            print(f"journal and export: {service.get_run(run_id)['files']['dir']}")
        code = 0 if finished.get("status") in ("improved", "margin_limited", "no_change", "dry_run") else 1
    except ServiceError as exc:
        print(f"djr_a6_autotune: {exc}", file=sys.stderr)
        code = 2
    finally:
        for name in armed:
            try:
                service.disarm(name)
            except Exception:  # noqa: BLE001 - best effort on the way out
                pass
        service.close()
    return code


def _cmd_bus(args: argparse.Namespace) -> int:
    service = AutotuneService()
    try:
        if args.action == "take":
            result = service.take_bus()
            print("the bus is free" + (f" on {result['interface']}" if result.get("interface") else ""))
        elif args.action == "give":
            service.give_bus()
            print("the bus is back with LinuxCNC's EtherCAT master: start LinuxCNC and home")
        state = service.bus_handover()
        holder = {
            "linuxcnc": "LinuxCNC is running and has the bus",
            "master": "LinuxCNC is closed; its EtherCAT master still has the bus",
            "free": "the bus is free for this app",
            "app": "this app has the bus",
        }[state["holder"]]
        if args.action == "status":
            print(holder)
            if state.get("setup_hint"):
                print(f"note: {state['setup_hint']}", file=sys.stderr)
    finally:
        service.close()
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    from .linuxcnc_import import import_ini  # noqa: PLC0415

    try:
        result = import_ini(args.path)
    except (OSError, ValueError) as exc:
        print(f"djr_a6_autotune: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(setup_to_dict(result.setup), indent=2))
    for warning in result.warnings:
        print(f"note: {warning}", file=sys.stderr)
    if args.save:
        service = AutotuneService()
        result.setup.interface = result.setup.interface or service.get_setup().interface
        for warning in service.put_setup(result.setup):
            print(f"note: {warning}", file=sys.stderr)
        print(f"saved to {service.paths.setup_file}", file=sys.stderr)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command in (None, "serve"):
            return _cmd_serve(args)
        if args.command == "interfaces":
            return _cmd_interfaces(args)
        if args.command == "scan":
            return _cmd_scan(args)
        if args.command == "tune":
            return _cmd_tune(args)
        if args.command == "bus":
            return _cmd_bus(args)
        if args.command == "import-linuxcnc":
            return _cmd_import(args)
        if args.command == "mcp":
            from . import mcp_server  # noqa: PLC0415

            return mcp_server.main(args.port)
        if args.command == "check":
            from . import syscheck  # noqa: PLC0415

            result = syscheck.check()
            print(syscheck.to_text(result))
            return 0 if result["worst"] != "fail" else 1
    except ServiceError as exc:
        print(f"djr_a6_autotune: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    return 2


if __name__ == "__main__":
    sys.exit(main())
