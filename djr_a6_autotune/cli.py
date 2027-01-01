"""The ``djr_a6_autotune`` command.

    djr_a6_autotune                      start the app (local web UI in its own window)
    djr_a6_autotune serve [--host H] [--allowed-host NAME] [--port P] [--no-window] [--sim]
    djr_a6_autotune interfaces           list network interfaces the core can open
    djr_a6_autotune scan IFACE           list the drives on an interface
    djr_a6_autotune tune --sim --axis X [--axis Y] [--simultaneous] [--ceiling HZ] [--dry-run] [--apply all|none|X,Y]
    djr_a6_autotune import-linuxcnc PATH [--save]
    djr_a6_autotune bus status|take|give  hand the EtherCAT port over from / back to LinuxCNC
    djr_a6_autotune mcp [--port P] [--config|--check|--install-sdk]   MCP server on stdio for the app on this PC
    djr_a6_autotune check                is this PC set up for real drives? Changes nothing
    djr_a6_autotune --version

Commands for the app that is running (status, runs, params, backups, preview,
marks, limits, propose, proposal, stop): cli_client.py and docs/CLI.md. They
have the same powers as MCP: read, mark, propose, stop.

``tune`` runs headless on the simulated machine only: connect, arm, tune,
disarm. On real drives a tune starts in the app, by the person at the machine;
from a script or an assistant, ``propose retune`` puts one on the Tune screen.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional

from . import cli_client
from .contracts import TuneRequest
from .service import AutotuneService, ServiceError, default_sim_setup, keep_io_outputs, setup_to_dict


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
    serve.add_argument("--port", type=cli_client.port_number, default=8765)
    serve.add_argument("--no-window", action="store_true", help="do not open a window")
    serve.add_argument("--sim", action="store_true", help="simulated drives only")

    sub.add_parser("interfaces", help="list network interfaces")

    scan = sub.add_parser("scan", help="list the drives on an interface (not while the app runs)")
    scan.add_argument("interface")
    scan.add_argument("--port", type=cli_client.port_number, default=8765, help="the port the app listens on, to check it is closed")

    tune = sub.add_parser("tune", help="tune axes of the simulated machine without the UI")
    tune.add_argument("--axis", action="append", required=True, help="axis name (repeatable)")
    tune.add_argument("--simultaneous", action="store_true", help="tune the axes in lockstep")
    tune.add_argument("--ceiling", type=float, metavar="HZ",
                      help="speed gain ceiling, Hz (default 120); the position gain and "
                      "torque filter ceilings follow it")
    tune.add_argument("--dry-run", action="store_true",
                      help="measure the baseline only, write nothing")
    tune.add_argument("--sim", action="store_true", help="use the simulated machine")
    tune.add_argument("--apply", default="all", metavar="all|none|X,Y",
                      help="Apply changes? at the end: keep the new gains on these axes, "
                           "write the previous gains back on the others (default: all)")
    tune.add_argument("--option", action="append", default=[], metavar="KEY=VALUE",
                      help="engine option override (repeatable)")

    bus = sub.add_parser(
        "bus", help="hand the EtherCAT port over from LinuxCNC's master (take) or back to it (give)"
    )
    bus.add_argument("action", choices=("status", "take", "give"))

    mcp = sub.add_parser("mcp", help="MCP server on stdio, for the app already running on this PC")
    mcp.add_argument("--port", type=cli_client.port_number, default=8765, help="the port the app listens on (default 8765)")
    setup = mcp.add_mutually_exclusive_group()
    setup.add_argument("--config", action="store_true", help="print the lines that add this server to Claude Code or Desktop")
    setup.add_argument("--check", action="store_true", help="is the SDK installed and the app answering?")
    setup.add_argument("--install-sdk", action="store_true",
                       help="install the MCP SDK into a venv in your own data folder (for the .deb)")

    imp = sub.add_parser("import-linuxcnc", help="read a LinuxCNC INI into a setup")
    imp.add_argument("path")
    imp.add_argument("--save", action="store_true", help="store it as the current setup")

    cli_client.add_commands(sub)
    return parser


def _already_running(host: str, port: int) -> str:
    """URL of a DJR A6 Autotune already serving on this port, or ''."""
    import json  # noqa: PLC0415
    import urllib.request  # noqa: PLC0415

    shown = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    if ":" in shown and not shown.startswith("["):
        shown = f"[{shown}]"
    url = f"http://{shown}:{port}/"
    try:
        with urllib.request.urlopen(url + "api/pair", timeout=1.0) as r:  # noqa: S310 - local, fixed scheme
            data = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001 - nothing there, or not this app
        return ""
    return url if isinstance(data, dict) and data.get("header") == "X-DJR-Token" else ""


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
    port = getattr(args, "port", 8765)
    running = _already_running(host, port)
    if running:
        # A second start (the desktop shortcut pressed again): show the app
        # that is already running instead of failing on the busy port.
        print(f"DJR A6 Autotune is already running at {running}  (its own window needs no code; a browser asks for the pairing code printed where it was started)")
        if not getattr(args, "no_window", False):
            import webbrowser  # noqa: PLC0415

            webbrowser.open(running)
        return 0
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
    running = _already_running("127.0.0.1", getattr(args, "port", 8765))
    if running:
        print(f"djr_a6_autotune: the app holds the bus ({running}): scan in the app", file=sys.stderr)
        return 1
    service = AutotuneService()
    rows = service.scan(args.interface)
    if not rows:
        print("no drives found")
        return 1
    drives = [r for r in rows if r.get("is_drive", True)]
    print(f"{'pos':>3}  {'vendor':>10}  {'product':>10}  {'state':<6}  {'profile':<16} name")
    for row in rows:
        print(
            f"{row['position']:>3}  0x{row['vendor_id']:08X}  0x{row['product_code']:08X}  "
            f"{row['state']:<6}  {(row['profile_id'] or 'not a drive'):<16} {row['name']}"
            + ("" if row["tunable"] or not row.get("is_drive", True) else "   (no gain map: monitor and jog only)")
        )
    if not drives:
        print(f"no drives found; {len(rows)} other modules. Drive power off, or drives behind a drive power output (Machine screen)")
        return 1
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
            print(f"run {event['run_id']}  max {event['estimate_s']} s")
        elif kind == "log":
            stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            level = event.get("level", "info")
            print(f"{stamp}  {level.upper() + '  ' if level in ('warn', 'error') else ''}{event['message']}")
        elif kind == "stop":
            print(f"STOP  {event['reason']}")
        elif kind == "tune.finished":
            self.finished = event
            self.done.set()


SIM_ONLY = ("headless tune runs on the simulated machine only (--sim). On real drives: "
            "start the app and tune there, or `djr_a6_autotune propose retune AXIS RUN` "
            "to put a re-tune on its Tune screen")


def _cmd_tune(args: argparse.Namespace) -> int:
    service = AutotuneService(force_sim=args.sim)
    setup = service.get_setup()
    if args.sim and not setup.interface.startswith("sim://"):
        setup = default_sim_setup()
    if not setup.interface.startswith("sim://"):
        # Refused before the bus opens: no motion path outside the app.
        service.close()
        print(f"djr_a6_autotune: {SIM_ONLY}", file=sys.stderr)
        return 1
    printer = _Printer()
    service.subscribe(printer)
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
        dry_run=args.dry_run,
        options={**_options(args.option),
                 **({"speed_gain_max_hz": args.ceiling} if args.ceiling is not None else {})},
    )
    armed: List[str] = []
    code = 1
    try:
        service.connect(setup)
        state = service.status()
        if not state["sim"]:
            print(f"djr_a6_autotune: {SIM_ONLY}", file=sys.stderr)
            return 1
        print(f"connected to {state['interface']} (simulated)")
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
            print("\ncancel: restoring original gains")
            service.cancel_tune()
            printer.done.wait(120.0)
        service.wait_tune(30.0)
        finished = printer.finished or {}
        print(f"\nresult: {str(finished.get('status', 'unknown')).upper()}")
        for name, summary in (finished.get("summary") or {}).items():
            print(f"  {name}  {summary['status']}  {summary['reason']}")
            before, after = summary.get("before", {}), summary.get("after", {})
            for key in sorted(k for k in after if k != "metrics"):
                if before.get(key) != after.get(key):
                    print(f"      {key}: {before.get(key)} → {after.get(key)}")
            for note in summary.get("notes", []):
                print(f"      note: {note}")
        run_id = finished.get("run_id")
        pend = service.pending_apply()
        if pend and pend["run_id"] == run_id:
            choice = str(args.apply or "all").strip()
            keep = pend["axes"] if choice == "all" else [] if choice == "none" else [
                a.strip() for a in choice.split(",") if a.strip()]
            for name, answer in service.apply_run(run_id, keep)["axes"].items():
                print(f"apply: {name}  {answer}")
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
            print("bus free" + (f"  {result['interface']}" if result.get("interface") else ""))
        elif args.action == "give":
            service.give_bus()
            print("bus released to LinuxCNC's EtherCAT master. Next: start LinuxCNC, home all axes.")
        state = service.bus_handover()
        holder = {
            "linuxcnc": "bus in use by LinuxCNC (running)",
            "master": "bus held by LinuxCNC's EtherCAT master (LinuxCNC closed)",
            "free": "bus free",
            "app": "bus in use by this app",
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
        for note in keep_io_outputs(result.setup, service.get_setup()):
            print(f"note: {note}", file=sys.stderr)
        for warning in service.put_setup(result.setup):
            print(f"note: {warning}", file=sys.stderr)
        print(f"saved to {service.paths.setup_file}", file=sys.stderr)
    return 0


# Commands that may keep capabilities (the .deb launcher gives the process four).
# Every other command talks to the running app over HTTP, reads a file, or
# prints help, and needs none. packaging/deb/launch.py keeps the same list.
PRIVILEGED_COMMANDS = {None, "serve", "scan", "interfaces", "bus", "tune", "check"}


def drop_capabilities() -> None:
    """Empty every capability set of this process (Linux; a no-op elsewhere or
    when it holds none). Run before a client command or the MCP server imports
    anything, so code from the user's own folder never runs with one. Not as
    root: root owns every file anyway, and the tests call main() as root."""
    if not sys.platform.startswith("linux") or os.geteuid() == 0:
        return
    try:
        import ctypes  # noqa: PLC0415

        class _Header(ctypes.Structure):
            _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

        class _Data(ctypes.Structure):
            _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32),
                        ("inheritable", ctypes.c_uint32)]

        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl(47, 4, 0, 0, 0)  # PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL
        libc.capset(ctypes.byref(_Header(0x20080522, 0)), (_Data * 2)())
    except Exception:  # noqa: BLE001 - nothing to drop, or not Linux
        pass


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if args.command not in PRIVILEGED_COMMANDS:
        drop_capabilities()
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

            if args.config:
                print(mcp_server.config_text(args.port))
                return 0
            if args.check:
                return mcp_server.check(args.port)
            if args.install_sdk:
                return mcp_server.install_sdk()
            return mcp_server.main(args.port)
        if args.command in cli_client.COMMANDS:
            return cli_client.run(args)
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
