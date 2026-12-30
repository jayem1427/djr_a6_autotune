"""The ``djr_a6_autotune`` command, on an instant FakeBus."""

from __future__ import annotations

import json
import os

import pytest

from djr_a6_autotune import cli
from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus.fake import FakeBus
from djr_a6_autotune.service import AutotuneService

MILL_INI = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "fixtures", "ethercat_mill", "ethercat_mill.ini")
)


@pytest.fixture
def fast_cli(tmp_path, monkeypatch):
    """Make the CLI's services use an instant FakeBus and a temp home."""
    monkeypatch.setenv("DJR_A6_AUTOTUNE_HOME", str(tmp_path))
    buses = []

    class Fast(AutotuneService):
        def __init__(self, **kw):
            bus = FakeBus()
            buses.append(bus)
            super().__init__(
                bus_factory=lambda: bus,
                engine_overrides={"settle_hold_s": 0.0},
                disable_settle_s=0.0,
                **kw,
            )

    monkeypatch.setattr(cli, "AutotuneService", Fast)
    # An installed copy of the app may be serving on 8765 on this PC; the CLI
    # would see it and refuse to scan. A test that wants that case patches it
    # back in (issue #24).
    monkeypatch.setattr(cli, "_already_running", lambda host, port: "")
    return buses


def test_interfaces_and_scan(fast_cli, capsys):
    assert cli.main(["interfaces"]) == 0
    assert "sim://" in capsys.readouterr().out
    assert cli.main(["scan", "sim://a6x4"]) == 0
    out = capsys.readouterr().out
    assert out.count("a6ec") == 4 and "0x00400000" in out


def test_tune_sim_headless(fast_cli, capsys, tmp_path):
    assert cli.main(["tune", "--sim", "--axis", "X", "--axis", "Y", "--simultaneous"]) == 0
    out = capsys.readouterr().out
    assert "simulated" in out and "result: IMPROVED" in out and "journal and export:" in out
    run_dir = out.rsplit("journal and export:", 1)[1].strip().splitlines()[0]
    assert run_dir.startswith(str(tmp_path)) and os.sep + "sim" + os.sep in run_dir
    assert os.path.isfile(os.path.join(run_dir, "apply_gains.sh"))
    assert os.path.isfile(os.path.join(run_dir, "summary.md"))
    snap = fast_cli[-1].snapshot() if fast_cli[-1]._open else None
    assert snap is None or not any(a.enabled for a in snap.axes), "drives are released on exit"


def test_tune_dry_run_and_bad_arguments(fast_cli, capsys):
    assert cli.main(["tune", "--sim", "--axis", "X", "--dry-run"]) == 0
    assert "DRY_RUN" in capsys.readouterr().out
    assert fast_cli[-1].sdo_write_log == []
    assert cli.main(["tune", "--sim", "--axis", "Q"]) == 2
    assert "unknown axis Q" in capsys.readouterr().err
    # no saved setup and no --sim: a clear refusal, not a traceback
    assert cli.main(["tune", "--axis", "X"]) == 1
    with pytest.raises(SystemExit):
        cli.main(["tune"])


def test_tune_is_refused_on_real_drives_before_the_bus_opens(fast_cli, capsys, monkeypatch, tmp_path):
    # a saved setup on a real interface: refused, nothing opened
    from djr_a6_autotune.service import default_sim_setup

    setup = default_sim_setup()
    setup.interface = "enp3s0"
    AutotuneService(bus_factory=lambda: FakeBus()).put_setup(setup)
    fast_cli.clear()
    assert cli.main(["tune", "--axis", "X"]) == 1
    err = capsys.readouterr().err
    assert "simulated machine only" in err and "propose retune" in err
    assert all(not b._open and b.play_log == [] and b.sdo_write_log == [] for b in fast_cli)
    with pytest.raises(SystemExit):  # the old confirmation skip is gone
        cli.main(["tune", "--sim", "--axis", "X", "--yes"])


def test_tune_refuses_a_bus_that_turns_out_real(fast_cli, capsys, monkeypatch):
    class NotSim(FakeBus):
        def snapshot(self):
            snap = super().snapshot()
            snap.sim = False
            return snap

    bus = NotSim()
    monkeypatch.setattr(
        cli, "AutotuneService",
        lambda **kw: AutotuneService(bus_factory=lambda: bus, disable_settle_s=0.0, **kw),
    )
    assert cli.main(["tune", "--sim", "--axis", "X"]) == 1
    assert "simulated machine only" in capsys.readouterr().err
    assert bus.play_log == [] and bus.sdo_write_log == []


def test_scan_refuses_while_the_app_runs(fast_cli, capsys, monkeypatch):
    monkeypatch.setattr(cli, "_already_running", lambda host, port: f"http://127.0.0.1:{port}/")
    assert cli.main(["scan", "sim://a6x4"]) == 1
    assert "the app holds the bus" in capsys.readouterr().err
    assert fast_cli == []


@pytest.mark.skipif(not os.path.isfile(MILL_INI), reason="mill config not present")
def test_import_linuxcnc_prints_and_saves(fast_cli, capsys, tmp_path):
    assert cli.main(["import-linuxcnc", MILL_INI]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert [a["name"] for a in data["axes"]] == ["X", "Y", "Z", "A"]
    assert "note:" in captured.err
    assert not os.path.exists(os.path.join(str(tmp_path), "config", "setup.json"))
    assert cli.main(["import-linuxcnc", MILL_INI, "--save"]) == 0
    capsys.readouterr()
    assert os.path.isfile(os.path.join(str(tmp_path), "config", "setup.json"))
    assert cli.main(["import-linuxcnc", str(tmp_path / "nope.ini")]) == 2
