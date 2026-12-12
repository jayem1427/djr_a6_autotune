"""Hand the EtherCAT port over between the IgH master (LinuxCNC) and this app.

One master per network port: before this app can scan or connect, LinuxCNC
has to be closed and the IgH master stopped, and before LinuxCNC can start
again the master has to be started. Those two steps need root. They are done
by a small root-owned helper (``packaging/djr_a6_autotune-bus``) that the
installer's sudo steps put in ``/usr/local/sbin`` together with a sudoers
rule for exactly that file, so the app can run it with ``sudo -n`` and
nobody has to open a terminal.

Nothing here runs with privileges itself, and nothing here ever closes
LinuxCNC: ``take`` refuses while it runs.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import Dict, List, Optional

HELPER = "/usr/local/sbin/djr_a6_autotune-bus"  # packaging/install.sh --steps
PACKAGE_HELPER = "/usr/sbin/djr_a6_autotune-bus"  # the .deb package
SETUP_HINT = (
    "The bus handover helper is not installed. Install the .deb package, or from a source "
    "checkout run `packaging/install.sh --steps` and do the step it prints for the "
    "handover helper (two sudo commands)."
)


class HandoverError(RuntimeError):
    pass


def helper_path() -> str:
    """The installed helper. ``DJR_A6_AUTOTUNE_BUS_HELPER`` overrides it (tests)."""
    override = os.environ.get("DJR_A6_AUTOTUNE_BUS_HELPER")
    if override:
        return override
    return PACKAGE_HELPER if os.path.isfile(PACKAGE_HELPER) else HELPER


def supported() -> bool:
    return sys.platform.startswith("linux")


def installed() -> bool:
    path = helper_path()
    return supported() and os.path.isfile(path) and os.access(path, os.X_OK)


def igh_configured(conf_paths: Optional[List[str]] = None) -> bool:
    """Is there an IgH master on this PC at all? Without one there is nothing
    to hand over and the buttons are not shown."""
    for path in conf_paths or ["/etc/ethercat.conf", "/etc/sysconfig/ethercat"]:
        if os.path.exists(path):
            return True
    return False


def _command(verb: str) -> List[str]:
    path = helper_path()
    # The override is a test double run directly; the real helper needs root.
    if os.environ.get("DJR_A6_AUTOTUNE_BUS_HELPER") or os.geteuid() == 0:
        return [path, verb]
    sudo = shutil.which("sudo")
    if not sudo:
        raise HandoverError("sudo is not installed: run the helper as root yourself: " + f"{path} {verb}")
    return [sudo, "-n", path, verb]


def run(verb: str, timeout: float = 60.0) -> Dict[str, str]:
    """Run ``status``, ``take`` or ``give``. Returns the helper's key=value
    lines; raises HandoverError with a sentence a user can act on."""
    if verb not in ("status", "take", "give"):
        raise ValueError(verb)
    if not supported():
        raise HandoverError("the bus handover is for Linux PCs that also run LinuxCNC")
    if not installed():
        raise HandoverError(SETUP_HINT)
    try:
        proc = subprocess.run(  # noqa: S603 - fixed command, one fixed word
            _command(verb), capture_output=True, text=True, timeout=timeout, check=False,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        raise HandoverError(f"the handover helper did not finish within {timeout:g} s") from None
    except OSError as exc:
        raise HandoverError(f"could not run the handover helper: {exc}") from None
    out: Dict[str, str] = {}
    for line in proc.stdout.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            out[key.strip()] = value.strip()
    if "error" in out:
        raise HandoverError(out["error"])
    if proc.returncode != 0:
        err = (proc.stderr or "").strip()
        if "password is required" in err or "not allowed" in err or "may not run" in err:
            raise HandoverError(
                "sudo will not run the handover helper without a password. " + SETUP_HINT
                + " You also have to be in the app's group (`djr-a6-autotune` with the package, "
                "`realtime` with a source install)."
            )
        raise HandoverError(err.splitlines()[-1] if err else f"the handover helper failed (exit {proc.returncode})")
    return out
