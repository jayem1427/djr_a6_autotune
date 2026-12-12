"""First-run check: is this PC set up to talk to real drives?

``check()`` looks at each thing the app needs from the operating system and
says ``ok``, ``warn`` or ``fail`` with one sentence and, where something can
be fixed, the exact command. It only reads: it never changes the system and
never opens the EtherCAT port. The simulator needs none of it.

Served as ``GET /api/system/check`` and printed by ``djr_a6_autotune check``.
"""

from __future__ import annotations

import importlib.util
import os
import platform
import sys
from typing import Any, Callable, Dict, List, Optional

from . import __version__

PACKAGE_LAUNCHER = "/usr/lib/djr_a6_autotune/djr_a6_autotune-launch"
PACKAGE_GROUP = "djr-a6-autotune"
ALL_CAPS = "cap_net_raw,cap_net_admin,cap_sys_nice,cap_ipc_lock"

CAP_NET_ADMIN, CAP_NET_RAW, CAP_IPC_LOCK, CAP_SYS_NICE = 12, 13, 14, 23
ORDER = {"ok": 0, "warn": 1, "fail": 2}


def _item(item_id: str, label: str, status: str, detail: str, fix: str = "") -> Dict[str, str]:
    return {"id": item_id, "label": label, "status": status, "detail": detail, "fix": fix}


def effective_caps(status_path: str = "/proc/self/status") -> int:
    """The calling process' effective capability mask, 0 when unknown."""
    try:
        with open(status_path, "r", encoding="ascii", errors="replace") as fh:
            for line in fh:
                if line.startswith("CapEff:"):
                    return int(line.split()[1], 16)
    except (OSError, ValueError, IndexError):
        pass
    return 0


def _has(caps: int, bit: int) -> bool:
    return bool(caps >> bit & 1)


def install_kind(environ: Optional[Dict[str, str]] = None) -> str:
    """``package`` when started by the .deb's launcher, else ``source``."""
    env = os.environ if environ is None else environ
    return "package" if env.get("DJR_A6_AUTOTUNE_LAUNCHER") else "source"


def _user() -> str:
    try:
        import pwd  # noqa: PLC0415 - not on Windows

        return pwd.getpwuid(os.getuid()).pw_name
    except Exception:  # noqa: BLE001
        return os.environ.get("USER") or "$USER"


def _core_items() -> List[Dict[str, str]]:
    try:
        from .bus import rt  # noqa: PLC0415

        bus = rt.RtBus()
        version = bus.version()
        ethercat = bus.has_ethercat()
    except Exception as exc:  # noqa: BLE001 - library missing or not loadable
        return [
            _item(
                "core", "Real-time core", "fail",
                f"Not available ({exc}). Only the built-in Python simulator works.",
                "Install the package again, or build from source: core/build.sh",
            )
        ]
    out = [_item("core", "Real-time core", "ok", version)]
    if ethercat:
        out.append(_item("ethercat", "EtherCAT support", "ok", "Built in."))
    else:
        out.append(
            _item(
                "ethercat", "EtherCAT support", "fail",
                "This is a simulator-only build. It cannot talk to real drives.",
                "Install the package, or run packaging/install.sh without --sim-only",
            )
        )
    return out


def _linux_items(
    caps: int,
    environ: Dict[str, str],
    rlimit: Callable[[str], int],
    conflicts: Callable[[], List[str]],
    realtime_kernel: Callable[[], bool],
) -> List[Dict[str, str]]:
    from . import handover  # noqa: PLC0415

    kind = install_kind(environ)
    state = environ.get("DJR_A6_AUTOTUNE_LAUNCHER", "")
    group = environ.get("DJR_A6_AUTOTUNE_GROUP") or PACKAGE_GROUP
    root = os.geteuid() == 0
    out: List[Dict[str, str]] = []

    # raw socket + promiscuous mode
    net = root or (_has(caps, CAP_NET_RAW) and _has(caps, CAP_NET_ADMIN))
    if net:
        out.append(_item("network", "Open the EtherCAT port", "ok", "Allowed."))
    elif kind == "package" and state == "not-member":
        out.append(
            _item(
                "network", "Open the EtherCAT port", "fail",
                f"You are not in the {group} group. Needed for real drives; the simulator works without.",
                f"sudo adduser {_user()} {group}    # then start the app again, no log out needed",
            )
        )
    elif kind == "package":
        out.append(
            _item(
                "network", "Open the EtherCAT port", "fail",
                "The launcher has lost its capabilities. Needed for real drives; the simulator works without.",
                f"sudo setcap {ALL_CAPS}+p {PACKAGE_LAUNCHER}    # then start the app again",
            )
        )
    else:
        out.append(
            _item(
                "network", "Open the EtherCAT port", "fail",
                "This Python may not open a raw socket. Needed for real drives; the simulator works without.",
                f"sudo setcap cap_net_raw,cap_net_admin+ep {os.path.realpath(sys.executable)}    # then start the app again",
            )
        )

    # real-time scheduling and locked memory
    rtprio = rlimit("rtprio")
    memlock = rlimit("memlock")
    sched = root or _has(caps, CAP_SYS_NICE) or rtprio >= 50
    lock = root or _has(caps, CAP_IPC_LOCK) or memlock < 0
    if kind == "package":
        fix = f"sudo adduser {_user()} {group}    # then start the app again" if state == "not-member" else (
            f"sudo setcap {ALL_CAPS}+p {PACKAGE_LAUNCHER}"
        )
    else:
        fix = "packaging/install.sh --steps    # prints the limits file and group commands"
    out.append(
        _item("rt_sched", "Real-time priority", "ok", "Allowed.")
        if sched
        else _item("rt_sched", "Real-time priority", "warn",
                   "Not allowed. The 1 ms loop runs with normal scheduling and the jitter is worse.", fix)
    )
    out.append(
        _item("memlock", "Locked memory", "ok", "Allowed.")
        if lock
        else _item("memlock", "Locked memory", "warn",
                   "Not allowed. A page fault can delay the 1 ms loop.", fix)
    )

    out.append(
        _item("kernel", "Real-time kernel", "ok", f"PREEMPT_RT ({platform.release()}).")
        if realtime_kernel()
        else _item("kernel", "Real-time kernel", "warn",
                   f"{platform.release()} is not a PREEMPT_RT kernel. It works; expect more jitter.",
                   "Debian: sudo apt install linux-image-rt-amd64, then reboot")
    )

    # LinuxCNC on the same PC
    if handover.igh_configured():
        if handover.installed():
            out.append(_item("handover", "Bus handover helper", "ok",
                             "Installed: Take the bus and Give back to LinuxCNC work from the app."))
        else:
            out.append(
                _item(
                    "handover", "Bus handover helper", "warn",
                    "Not installed. Without it, stop LinuxCNC's EtherCAT master by hand before connecting.",
                    "Install the .deb package, or: packaging/install.sh --steps",
                )
            )
    found = conflicts()
    if found:
        out.append(
            _item("bus", "EtherCAT port", "warn",
                  "In use: " + "; ".join(found) + ". Close LinuxCNC, then press Take the bus.")
        )
    else:
        out.append(_item("bus", "EtherCAT port", "ok", "No other EtherCAT master is running."))
    return out


def _rlimit(name: str) -> int:
    """Soft limit; -1 = unlimited, 0 when unknown."""
    try:
        import resource  # noqa: PLC0415 - not on Windows

        which = {"rtprio": resource.RLIMIT_RTPRIO, "memlock": resource.RLIMIT_MEMLOCK}[name]
        soft = resource.getrlimit(which)[0]
        return -1 if soft == resource.RLIM_INFINITY else int(soft)
    except Exception:  # noqa: BLE001
        return 0


def _realtime_kernel() -> bool:
    try:
        with open("/sys/kernel/realtime", "r", encoding="ascii") as fh:
            if fh.read().strip() == "1":
                return True
    except OSError:
        pass
    return "PREEMPT_RT" in platform.version() or "PREEMPT RT" in platform.version()


def _conflicts() -> List[str]:
    from .service import linuxcnc_conflicts  # noqa: PLC0415

    return linuxcnc_conflicts()


def check(
    environ: Optional[Dict[str, str]] = None,
    caps: Optional[int] = None,
    rlimit: Callable[[str], int] = _rlimit,
    conflicts: Callable[[], List[str]] = _conflicts,
    realtime_kernel: Callable[[], bool] = _realtime_kernel,
    core: Callable[[], List[Dict[str, str]]] = _core_items,
) -> Dict[str, Any]:
    """Every requirement with its state. The keyword arguments are for tests."""
    env = dict(os.environ) if environ is None else dict(environ)
    items = list(core())
    if sys.platform.startswith("linux"):
        items += _linux_items(effective_caps() if caps is None else caps, env, rlimit, conflicts, realtime_kernel)
    elif sys.platform.startswith("win"):
        items.append(
            _item("npcap", "Npcap", "warn",
                  "Real drives need Npcap with WinPcap API-compatible mode. Windows is not real time.",
                  "https://npcap.com")
        )
    if importlib.util.find_spec("webview") is not None:
        items.append(_item("window", "App window", "ok", "pywebview is installed."))
    else:
        items.append(_item("window", "App window", "ok", "pywebview is not installed: the app opens in your browser."))
    worst = max((i["status"] for i in items), key=lambda s: ORDER[s], default="ok")
    return {
        "version": __version__,
        "platform": sys.platform,
        "install": install_kind(env),
        "worst": worst,
        "ok": worst == "ok",
        "items": items,
    }


def to_text(result: Dict[str, Any]) -> str:
    """The check as lines for a terminal."""
    lines = [f"DJR A6 Autotune {result['version']} ({result['install']} install)"]
    for item in result["items"]:
        lines.append(f"[{item['status']:>4}] {item['label']}: {item['detail']}")
        if item["fix"]:
            lines.append(f"       {item['fix']}")
    return "\n".join(lines)
