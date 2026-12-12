# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point of the packaged app. Started by djr_a6_autotune-launch as
``/usr/bin/python3 -I /usr/lib/djr_a6_autotune/launch.py <arguments>``.

The launcher puts four capabilities in the ambient set so that this process
has them. The first thing done here is to empty that set again: this process
keeps what it has, but nothing it starts later (a browser, sudo for the bus
helper, a web view's helper processes) inherits a capability.
"""
import ctypes
import os
import sys

PR_CAP_AMBIENT = 47
PR_CAP_AMBIENT_CLEAR_ALL = 4


def _clear_ambient() -> None:
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0)
    except Exception:  # noqa: BLE001 - never stop the app over this
        pass


_clear_ambient()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from djr_a6_autotune.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
