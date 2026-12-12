"""packaging/deb/launch.py empties the ambient and the inheritable capability
sets, so nothing the app starts inherits a capability."""

import os
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LAUNCH = os.path.join(ROOT, "packaging", "deb", "launch.py")

PROBE = r"""
import ctypes, runpy, sys

class H(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

class D(ctypes.Structure):
    _fields_ = [("e", ctypes.c_uint32), ("p", ctypes.c_uint32), ("i", ctypes.c_uint32)]

def inh():
    for line in open("/proc/self/status"):
        if line.startswith("CapInh:"):
            return int(line.split()[1], 16)

libc = ctypes.CDLL(None, use_errno=True)
h, d = H(0x20080522, 0), (D * 2)()
libc.capget(ctypes.byref(h), d)
d[0].i |= d[0].p & (1 << 13)  # CAP_NET_RAW, if this process has it
if libc.capset(ctypes.byref(h), d) != 0 or not inh():
    print("SKIP")
    sys.exit(0)
runpy.run_path(sys.argv[1], run_name="launch_probe")
print("INH", inh())
"""


def test_launch_clears_the_inheritable_set():
    if not sys.platform.startswith("linux"):
        pytest.skip("Linux capabilities only")
    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-c", PROBE, LAUNCH], capture_output=True, text=True,
                         env=env, timeout=60)
    assert out.returncode == 0, out.stderr
    if out.stdout.strip() == "SKIP":
        pytest.skip("this process cannot hold CAP_NET_RAW to set it inheritable")
    assert out.stdout.strip().splitlines()[-1] == "INH 0", out.stdout + out.stderr
