"""The first-run check (syscheck.py): read-only, one line per requirement."""

import sys

import pytest

from djr_a6_autotune import __version__, cli, syscheck

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux requirements")

NET = (1 << syscheck.CAP_NET_RAW) | (1 << syscheck.CAP_NET_ADMIN)
RT = (1 << syscheck.CAP_SYS_NICE) | (1 << syscheck.CAP_IPC_LOCK)
CORE_OK = lambda: [{"id": "core", "label": "Real-time core", "status": "ok", "detail": "x", "fix": ""}]  # noqa: E731


def run(monkeypatch, caps=0, env=None, rtprio=0, memlock=65536, conflicts=(), rt_kernel=True, uid=1000):
    monkeypatch.setattr(syscheck.os, "geteuid", lambda: uid)
    return syscheck.check(
        environ=env or {}, caps=caps,
        rlimit=lambda name: rtprio if name == "rtprio" else memlock,
        conflicts=lambda: list(conflicts), realtime_kernel=lambda: rt_kernel, core=CORE_OK,
    )


def by_id(result):
    return {i["id"]: i for i in result["items"]}


def test_all_granted_is_ok(monkeypatch):
    out = run(monkeypatch, caps=NET | RT)
    assert out["ok"] and out["worst"] == "ok" and out["version"] == __version__
    assert all(i["status"] == "ok" and not i["fix"] for i in out["items"])


def test_source_install_without_capabilities(monkeypatch):
    out = run(monkeypatch)
    items = by_id(out)
    assert out["install"] == "source" and out["worst"] == "fail" and not out["ok"]
    assert items["network"]["status"] == "fail"
    assert "setcap cap_net_raw,cap_net_admin+ep" in items["network"]["fix"]
    assert "not for the simulator" in items["network"]["detail"]
    assert items["rt_sched"]["status"] == "warn" and items["memlock"]["status"] == "warn"


def test_only_one_network_capability_is_not_enough(monkeypatch):
    out = run(monkeypatch, caps=1 << syscheck.CAP_NET_RAW)
    assert by_id(out)["network"]["status"] == "fail"


def test_group_limits_count_without_capabilities(monkeypatch):
    items = by_id(run(monkeypatch, caps=NET, rtprio=90, memlock=-1))
    assert items["rt_sched"]["status"] == "ok" and items["memlock"]["status"] == "ok"


def test_package_install_names_the_group(monkeypatch):
    env = {"DJR_A6_AUTOTUNE_LAUNCHER": "not-member", "DJR_A6_AUTOTUNE_GROUP": "djr-a6-autotune"}
    out = run(monkeypatch, env=env)
    net = by_id(out)["network"]
    assert out["install"] == "package" and net["status"] == "fail"
    assert "adduser" in net["fix"] and "djr-a6-autotune" in net["fix"] and "no log out" in net["fix"]


def test_package_install_that_lost_its_capabilities(monkeypatch):
    out = run(monkeypatch, env={"DJR_A6_AUTOTUNE_LAUNCHER": "no-file-caps"})
    assert "setcap" in by_id(out)["network"]["fix"] and syscheck.PACKAGE_LAUNCHER in by_id(out)["network"]["fix"]


def test_other_master_and_plain_kernel_are_warnings(monkeypatch):
    out = run(monkeypatch, caps=NET | RT, conflicts=["IgH EtherCAT master is loaded (/dev/EtherCAT0)"], rt_kernel=False)
    items = by_id(out)
    assert out["worst"] == "warn"
    assert items["bus"]["status"] == "warn" and "IgH" in items["bus"]["detail"]
    assert items["kernel"]["status"] == "warn"


def test_root_needs_nothing(monkeypatch):
    assert run(monkeypatch, uid=0)["worst"] == "ok"


def test_effective_caps_parses_proc_status(tmp_path):
    f = tmp_path / "status"
    f.write_text("Name:\tx\nCapPrm:\t0000000000803000\nCapEff:\t0000000000803000\n")
    assert syscheck.effective_caps(str(f)) == 0x803000
    assert syscheck.effective_caps(str(tmp_path / "missing")) == 0


def test_real_check_runs_and_changes_nothing():
    out = syscheck.check()
    assert {"version", "platform", "install", "worst", "ok", "items"} <= set(out)
    assert all({"id", "label", "status", "detail", "fix"} == set(i) for i in out["items"])
    assert all(i["status"] in ("ok", "warn", "fail") for i in out["items"])


def test_cli_check_and_version(capsys):
    rc = cli.main(["check"])
    text = capsys.readouterr().out
    assert rc in (0, 1) and f"DJR A6 Autotune {__version__}" in text and "Real-time core" in text
    with pytest.raises(SystemExit) as stop:
        cli.main(["--version"])
    assert stop.value.code == 0 and __version__ in capsys.readouterr().out
