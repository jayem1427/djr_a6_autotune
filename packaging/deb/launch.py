# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point of the packaged app. Started by djr_a6_autotune-launch as
``/usr/bin/python3 -I /usr/lib/djr_a6_autotune/launch.py <arguments>``.

The launcher puts four capabilities in the ambient set so that this process
has them. The first thing done here is to empty the ambient and the
inheritable sets again: this process keeps what it has (effective and
permitted), but nothing it starts later (a browser, sudo for the bus helper,
a web view's helper processes) inherits a capability, even a program that
carries file capabilities of its own.
"""
import ctypes
import os
import sys

PR_CAP_AMBIENT = 47
PR_CAP_AMBIENT_CLEAR_ALL = 4
_LINUX_CAPABILITY_VERSION_3 = 0x20080522


class _CapHeader(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]


class _CapData(ctypes.Structure):
    _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32),
                ("inheritable", ctypes.c_uint32)]


def _clear_inheritable() -> None:
    """capget, inheritable = 0, capset (both 32-bit words)."""
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        header = _CapHeader(_LINUX_CAPABILITY_VERSION_3, 0)
        data = (_CapData * 2)()
        if libc.capget(ctypes.byref(header), data) != 0:
            return
        if not (data[0].inheritable or data[1].inheritable):
            return
        for word in data:
            word.inheritable = 0
        libc.capset(ctypes.byref(header), data)
    except Exception:  # noqa: BLE001 - never stop the app over this
        pass


def _clear_ambient() -> None:
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0)
    except Exception:  # noqa: BLE001 - never stop the app over this
        pass
    # An ambient capability needs the same one in the inheritable set, so
    # this also keeps the ambient set empty.
    _clear_inheritable()


# Only these commands keep the four capabilities: the app itself and the
# commands that open the EtherCAT port. Everything else (the CLI client
# commands, the MCP server, import-linuxcnc, --help, and anything that does
# not start with one of these words, such as "-- mcp") drops every capability
# before any of its code runs, so the MCP SDK (which may come from the user's
# own folder, see ``mcp --install-sdk``) never runs with one. An allow-list,
# not a block-list: argparse reads "djr_a6_autotune -- mcp" as the mcp command.
# cli.main() drops them again after parsing, for the same reason.
PRIVILEGED_COMMANDS = {"serve", "scan", "interfaces", "bus", "tune", "check"}


def _drop_all() -> None:
    """capset with every set empty (both 32-bit words)."""
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        header = _CapHeader(_LINUX_CAPABILITY_VERSION_3, 0)
        libc.capset(ctypes.byref(header), (_CapData * 2)())
    except Exception:  # noqa: BLE001 - never stop the app over this
        pass


_clear_ambient()
if len(sys.argv) > 1 and sys.argv[1] not in PRIVILEGED_COMMANDS:
    _drop_all()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from djr_a6_autotune.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
