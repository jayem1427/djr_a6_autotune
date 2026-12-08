"""The bus handover: the root helper script (run here as a normal user
against a fake /etc, /sys, /dev and stub commands), the Python wrapper, and
the service's take / give.

Nothing in this file touches the real EtherCAT master.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from djr_a6_autotune import handover
from djr_a6_autotune import service as service_mod
from djr_a6_autotune.service import ServiceError

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux only")

HELPER = Path(__file__).resolve().parents[2] / "packaging" / "djr_a6_autotune-bus"
MAC = "00:23:24:d6:7e:3d"

# Stub commands. State lives in $R/state: "modules" (one loaded module per
# line), "procs" (running process names), "log" (what was called).
STUBS = {
    "lsmod": 'echo "Module Size Used by"; while read -r m; do [ -n "$m" ] && echo "$m 1000 0"; done < "$R/state/modules"',
    "pgrep": 'grep -qx -- "$2" "$R/state/procs"',
    "sleep": "exit 0",
    "nmcli": 'echo "nmcli $*" >> "$R/state/log"',
    "ip": 'echo "ip $*" >> "$R/state/log"',
    "modprobe": (
        'echo "modprobe $*" >> "$R/state/log"; echo "$1" >> "$R/state/modules"; '
        'if [ "$1" = e1000e ]; then mkdir -p "$R/sys/class/net/enp0s31f6"; echo "' + MAC.upper() + '" > "$R/sys/class/net/enp0s31f6/address"; fi'
    ),
    "rmmod": (
        'echo "rmmod $*" >> "$R/state/log"; grep -vx -- "$1" "$R/state/modules" > "$R/state/m2"; mv "$R/state/m2" "$R/state/modules"; '
        'if [ "$1" = e1000e ]; then rm -rf "$R/sys/class/net/enp0s31f6"; fi; '
        'if [ "$1" = ec_master ]; then rm -f "$R/dev/EtherCAT0"; fi'
    ),
    # Like ethercatctl: stop unloads ec_* and loads the stock driver again
    # (unless the test says this one does not); start does the reverse.
    "systemctl": (
        'echo "systemctl $*" >> "$R/state/log"; '
        'case "$1" in '
        "cat) exit 0 ;; "
        'restart) echo "RESTART IS FORBIDDEN" >> "$R/state/log"; exit 1 ;; '
        'stop) [ -e "$R/state/stop_fails" ] && exit 0; rm -f "$R/dev/EtherCAT0"; grep -v "^ec_" "$R/state/modules" > "$R/state/m2"; mv "$R/state/m2" "$R/state/modules"; '
        '      [ -e "$R/state/no_reload" ] || "$R/bin/modprobe" e1000e ;; '
        'start) [ -e "$R/state/start_fails" ] && exit 1; "$R/bin/rmmod" e1000e; printf "ec_master\\nec_e1000e\\n" >> "$R/state/modules"; : > "$R/dev/EtherCAT0" ;; '
        "esac"
    ),
}


@pytest.fixture
def box(tmp_path):
    """A fake PC with the IgH master running on a native e1000e port."""
    r = tmp_path / "root"
    for d in ("etc", "dev", "run", "state", "bin", "sys/class/net/lo", "sys/class/net/wlan0"):
        (r / d).mkdir(parents=True)
    (r / "etc/ethercat.conf").write_text(f'# comment\nMASTER0_DEVICE="{MAC}"\nDEVICE_MODULES="e1000e"\n')
    (r / "sys/class/net/lo/address").write_text("00:00:00:00:00:00\n")
    (r / "sys/class/net/wlan0/address").write_text("58:04:4f:0f:68:4c\n")
    (r / "dev/EtherCAT0").write_text("")
    (r / "state/modules").write_text("ec_master\nec_e1000e\n")
    (r / "state/procs").write_text("")
    (r / "state/log").write_text("")
    for name, body in STUBS.items():
        p = r / "bin" / name
        p.write_text(f'#!/bin/bash\nR="{r}"\n{body}\n')
        p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return r


def _run(box, *args):
    env = dict(os.environ, DJR_A6_AUTOTUNE_BUS_TEST_ROOT=str(box))
    proc = subprocess.run([str(HELPER), *args], capture_output=True, text=True, env=env, timeout=30, check=False)
    lines = dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)
    return proc, lines


def _log(box):
    return (box / "state/log").read_text()


def _modules(box):
    return set((box / "state/modules").read_text().split())


def test_status_reads_only(box):
    proc, out = _run(box, "status")
    assert proc.returncode == 0
    assert out == {"master": "running", "linuxcnc": "none", "mac": MAC, "interface": "", "driver": "e1000e", "taken": "no"}
    assert _log(box) == ""


def test_take_stops_the_master_and_brings_the_port_up(box):
    proc, out = _run(box, "take")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert out["interface"] == "enp0s31f6" and proc.stdout.strip().endswith("ok")
    log = _log(box)
    assert "systemctl stop ethercat" in log and "RESTART" not in log and "systemctl restart" not in log
    assert "nmcli device set enp0s31f6 managed no" in log and "ip link set enp0s31f6 up" in log
    assert not (box / "dev/EtherCAT0").exists() and "ec_master" not in _modules(box)
    # the service's own stop put the stock driver back: nothing for "give" to unload
    assert "modules=\n" in (box / "run/djr_a6_autotune-bus.state").read_text()


def test_give_starts_the_master_again(box):
    _run(box, "take")
    (box / "state/log").write_text("")
    proc, out = _run(box, "give")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert out["master"] == "running"
    assert "systemctl start ethercat" in _log(box) and "restart" not in _log(box)
    assert (box / "dev/EtherCAT0").exists() and {"ec_master", "ec_e1000e"} <= _modules(box)
    assert not (box / "run/djr_a6_autotune-bus.state").exists()


def test_take_refuses_while_linuxcnc_runs(box):
    (box / "state/procs").write_text("rtapi_app\nlinuxcncsvr\n")
    proc, out = _run(box, "take")
    assert proc.returncode != 0
    assert "LinuxCNC is running" in out["error"] and "rtapi_app" in out["error"]
    assert _log(box) == ""  # nothing was touched
    assert (box / "dev/EtherCAT0").exists()


def test_take_loads_the_stock_driver_when_the_stop_did_not(box):
    (box / "state/no_reload").write_text("")
    proc, out = _run(box, "take")
    assert proc.returncode == 0 and out["interface"] == "enp0s31f6"
    assert "modprobe e1000e" in _log(box)
    assert "modules=e1000e" in (box / "run/djr_a6_autotune-bus.state").read_text()
    # ...and "give" unloads what "take" loaded, before the start
    (box / "state/log").write_text("")
    proc, _ = _run(box, "give")
    assert proc.returncode == 0
    log = _log(box)
    assert log.index("rmmod e1000e") < log.index("systemctl start ethercat")


def test_take_unloads_by_hand_when_the_service_stop_leaves_the_master(box):
    (box / "state/stop_fails").write_text("")
    proc, out = _run(box, "take")
    assert proc.returncode == 0, proc.stdout
    assert "rmmod ec_e1000e" in _log(box) and "rmmod ec_master" in _log(box)
    assert out["interface"] == "enp0s31f6"


def test_take_twice_and_give_twice_are_harmless(box):
    assert _run(box, "take")[0].returncode == 0
    proc, out = _run(box, "take")
    assert proc.returncode == 0 and out["interface"] == "enp0s31f6"
    assert _run(box, "give")[0].returncode == 0
    (box / "state/log").write_text("")
    proc, out = _run(box, "give")
    assert proc.returncode == 0 and out["master"] == "running"
    assert "systemctl start" not in _log(box)


def test_give_reports_a_master_that_does_not_start(box):
    _run(box, "take")
    (box / "state/start_fails").write_text("")
    proc, out = _run(box, "give")
    assert proc.returncode != 0 and "did not start" in out["error"]


def test_generic_driver_and_wildcard_mac(box):
    (box / "etc/ethercat.conf").write_text('MASTER0_DEVICE="ff:ff:ff:ff:ff:ff"\nDEVICE_MODULES="generic"\n')
    (box / "state/modules").write_text("ec_master\nec_generic\n")
    (box / "state/no_reload").write_text("")
    proc, out = _run(box, "take")
    assert proc.returncode == 0 and out["interface"] == ""  # the user picks the port
    assert "modprobe" not in _log(box) and "nmcli" not in _log(box)
    assert not (box / "dev/EtherCAT0").exists()


def test_no_igh_master_on_this_pc(box):
    (box / "etc/ethercat.conf").unlink()
    (box / "dev/EtherCAT0").unlink()
    (box / "state/modules").write_text("")
    proc, out = _run(box, "take")
    assert proc.returncode != 0 and "not set up" in out["error"]


def test_only_the_three_words_are_accepted(box):
    for args in ([], ["restart"], ["take", "eth0"], ["take; rm -rf /"]):
        proc, out = _run(box, *args)
        assert proc.returncode != 0 and "usage" in out["error"]
    assert _log(box) == ""


def test_a_hostile_conf_cannot_name_a_module_or_run_a_command(box):
    (box / "etc/ethercat.conf").write_text(
        f'MASTER0_DEVICE="{MAC}"\nDEVICE_MODULES="e1000e;touch${{IFS}}{box}/pwned $(touch {box}/pwned2) ../x"\n'
    )
    _run(box, "take")
    assert not (box / "pwned").exists() and not (box / "pwned2").exists()
    assert "../x" not in _log(box)


def test_refuses_to_act_without_root(tmp_path):
    proc = subprocess.run([str(HELPER), "take"], capture_output=True, text=True, timeout=10, check=False,
                          env={k: v for k, v in os.environ.items() if k != "DJR_A6_AUTOTUNE_BUS_TEST_ROOT"})
    if os.geteuid() != 0:
        assert proc.returncode != 0
        assert "LinuxCNC is running" in proc.stdout or "root" in proc.stdout or "not set up" in proc.stdout


# ---- the Python wrapper ---------------------------------------------------


def _fake_helper(tmp_path, body):
    p = tmp_path / "fake-helper"
    p.write_text("#!/bin/sh\n" + body + "\n")
    p.chmod(0o755)
    return str(p)


def test_run_parses_the_helpers_lines(tmp_path, monkeypatch):
    monkeypatch.setenv("DJR_A6_AUTOTUNE_BUS_HELPER", _fake_helper(tmp_path, 'echo "interface=enp9"; echo "mac=aa"; echo ok'))
    assert handover.run("take") == {"interface": "enp9", "mac": "aa"}


def test_run_turns_an_error_line_into_a_sentence(tmp_path, monkeypatch):
    monkeypatch.setenv("DJR_A6_AUTOTUNE_BUS_HELPER", _fake_helper(tmp_path, 'echo "error=LinuxCNC is running (rtapi_app). Close LinuxCNC first"; exit 1'))
    with pytest.raises(handover.HandoverError, match="Close LinuxCNC first"):
        handover.run("take")


def test_run_without_the_helper_says_how_to_install_it(tmp_path, monkeypatch):
    monkeypatch.setenv("DJR_A6_AUTOTUNE_BUS_HELPER", str(tmp_path / "missing"))
    with pytest.raises(handover.HandoverError, match="install.sh --steps"):
        handover.run("give")
    with pytest.raises(ValueError):
        handover.run("restart")


def test_sudo_refusal_is_explained(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "DJR_A6_AUTOTUNE_BUS_HELPER", _fake_helper(tmp_path, 'echo "sudo: a password is required" >&2; exit 1')
    )
    with pytest.raises(handover.HandoverError, match="realtime"):
        handover.run("take")


# ---- the service -----------------------------------------------------------


@pytest.fixture
def helper_log(tmp_path, monkeypatch):
    log = tmp_path / "helper.log"
    monkeypatch.setenv(
        "DJR_A6_AUTOTUNE_BUS_HELPER",
        _fake_helper(tmp_path, f'echo "$1" >> "{log}"; [ "$1" = take ] && echo "interface=enp0s31f6"; echo ok'),
    )
    monkeypatch.setattr(handover, "igh_configured", lambda *a, **k: True)
    return log


def test_service_take_sets_the_interface_and_give_releases(harness, helper_log):
    h = harness()
    h.setup.interface = ""
    h.svc.put_setup(h.setup)
    out = h.svc.take_bus()
    assert out["interface"] == "enp0s31f6"
    assert h.svc.get_setup().interface == "enp0s31f6"
    assert out["handover"]["holder"] == "free" and out["handover"]["installed"]
    h.svc.give_bus()
    assert helper_log.read_text().split() == ["take", "give"]


def test_service_take_refuses_while_linuxcnc_runs(harness, helper_log, monkeypatch):
    h = harness()
    monkeypatch.setattr(
        service_mod, "linuxcnc_conflicts",
        lambda *a, **k: ["the IgH EtherCAT master is running (/dev/EtherCAT0 exists)", "process 'rtapi_app' is running (pid 7)"],
    )
    state = h.svc.bus_handover()
    assert state["holder"] == "linuxcnc" and state["master_running"]
    with pytest.raises(ServiceError, match="Close LinuxCNC first"):
        h.svc.take_bus()
    assert not helper_log.exists()


def test_service_reports_a_stopped_linuxcnc_with_the_master_still_up(harness, helper_log, monkeypatch):
    h = harness()
    monkeypatch.setattr(
        service_mod, "linuxcnc_conflicts", lambda *a, **k: ["the IgH EtherCAT master is running (/dev/EtherCAT0 exists)"]
    )
    assert h.svc.bus_handover()["holder"] == "master"


def test_service_give_refuses_with_an_armed_axis_and_disconnects_otherwise(harness, helper_log):
    h = harness().connect()
    h.svc.arm("X")
    with pytest.raises(ServiceError, match="disarm"):
        h.svc.give_bus()
    assert not helper_log.exists()
    h.svc.disarm("X")
    h.svc.give_bus()
    assert not h.svc.status()["connected"]
    assert helper_log.read_text().split() == ["give"]


def test_service_says_how_to_install_a_missing_helper(harness, monkeypatch, tmp_path):
    monkeypatch.setenv("DJR_A6_AUTOTUNE_BUS_HELPER", str(tmp_path / "missing"))
    monkeypatch.setattr(handover, "igh_configured", lambda *a, **k: True)
    h = harness()
    state = h.svc.bus_handover()
    assert state["relevant"] and not state["installed"] and "install.sh --steps" in state["setup_hint"]
    with pytest.raises(ServiceError, match="install.sh --steps"):
        h.svc.take_bus()
