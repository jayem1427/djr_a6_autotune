"""The real machine, the standard simulator and the gantry simulator each keep
their own saved setup. On 2026-12-30 two drives joined in the gantry simulator
turned up joined on the real mill."""

import json
import os

from djr_a6_autotune.contracts import AxisSetup, Follower, MachineSetup
from djr_a6_autotune.service import AutotuneService, setup_family, setup_to_dict


def _write_real(home, axes):
    os.makedirs(os.path.join(home, "config"), exist_ok=True)
    path = os.path.join(home, "config", "setup.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(setup_to_dict(MachineSetup(name="mill", interface="eno1", axes=axes)), fh)
    return path


def _gantry():
    return MachineSetup(interface="sim://gantry",
                        axes=[AxisSetup("X", 0, followers=[Follower(slave=1)]), AxisSetup("Z", 2)])


def test_families():
    assert [setup_family(i) for i in ("eno1", "", "sim://a6x4", "sim://a6x1", "sim://gantry")] == [
        "real", "real", "sim", "sim", "gantry"]


def test_a_gantry_joined_in_the_simulator_never_reaches_the_real_setup(tmp_path):
    home = str(tmp_path)
    path = _write_real(home, [AxisSetup("X", 0, counts_per_unit=1000.0), AxisSetup("Y", 1), AxisSetup("Z", 2)])
    with open(path, encoding="utf-8") as fh:
        before = fh.read()
    svc = AutotuneService(home=home, disable_settle_s=0.0)
    try:
        svc.connect(_gantry())
        assert svc.get_setup().axes[0].followers
        svc.set_window("X", 5, 5)
        svc.disconnect()
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == before
        real = svc.setup_for("eno1")
        assert [a.name for a in real.axes] == ["X", "Y", "Z"] and not any(a.followers for a in real.axes)
        assert real.axes[0].counts_per_unit == 1000.0
        # a connect body that leaves the second drive out must not get it back from the simulator
        merged = svc._merge_saved({"interface": "eno1", "axes": [{"name": "X", "slave": 0}]})
        assert not merged["axes"][0]["followers"] and merged["axes"][0]["counts_per_unit"] == 1000.0
        assert svc.setup_for("sim://a6x4").axes == []
    finally:
        svc.close()
    again = AutotuneService(home=home, disable_settle_s=0.0)
    try:
        assert again.get_setup().interface == "eno1"
        kept = again.setup_for("sim://gantry")
        assert kept.axes[0].followers[0].slave == 1 and kept.axes[0].travel_neg == 5
    finally:
        again.close()


def test_with_no_real_setup_the_real_machine_starts_empty(tmp_path):
    svc = AutotuneService(home=str(tmp_path), disable_settle_s=0.0)
    try:
        svc.connect(_gantry())
        svc.disconnect()
        assert svc.setup_for("eno1").axes == []
        assert not os.path.exists(svc.paths.setup_file)
    finally:
        svc.close()
    again = AutotuneService(home=str(tmp_path), disable_settle_s=0.0)
    try:
        assert again.setup_for("eno1").axes == []
        assert again.setup_for("sim://gantry").axes[0].followers[0].slave == 1
    finally:
        again.close()


def test_two_real_ports_share_the_machine_setup(tmp_path):
    _write_real(str(tmp_path), [AxisSetup("X", 0)])
    svc = AutotuneService(home=str(tmp_path), disable_settle_s=0.0)
    try:
        assert [a.name for a in svc.setup_for("enp3s0").axes] == ["X"]
    finally:
        svc.close()


def test_sim_session_keeps_setup_json(tmp_path):
    svc = AutotuneService(home=str(tmp_path), force_sim=True, disable_settle_s=0.0)
    try:
        assert svc._setup_file("sim://a6x4") == svc.paths.setup_file
        assert svc._setup_file("sim://gantry").endswith("setup_gantry.json")
    finally:
        svc.close()


def test_simulator_backups_stay_out_of_the_real_machines_folder(tmp_path):
    """Issue #30: a gantry simulator opened from the normal app wrote its gain
    backups into backups/X of the real mill."""
    import pytest
    from djr_a6_autotune.service import ServiceError

    svc = AutotuneService(home=str(tmp_path), disable_settle_s=0.0)
    try:
        svc.connect(_gantry())
        backup_id = svc.save_backup("X", "from the gantry sim")["id"]
        folder = svc._backup_dir("X")
        assert folder.endswith(os.path.join("backups_gantry", "X"))
        with open(os.path.join(folder, backup_id + ".json"), encoding="utf-8") as fh:
            assert json.load(fh)["interface"] == "gantry"
        assert not os.path.isdir(os.path.join(svc.paths.backups_dir, "X"))
        # a backup that says it is from the real machine is refused here
        real = os.path.join(folder, "real_one.json")
        with open(os.path.join(folder, backup_id + ".json"), encoding="utf-8") as fh:
            data = json.load(fh)
        data.update(id="real_one", interface="real")
        with open(real, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        with pytest.raises(ServiceError, match="real machine"):
            svc.restore_backup("X", "real_one")
        svc.disconnect()
        svc.connect(MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0)]))
        assert svc._backup_dir("X").endswith(os.path.join("backups_sim", "X"))
        assert svc.list_backups("X") == []
    finally:
        svc.close()
    forced = AutotuneService(home=str(tmp_path / "s"), force_sim=True, disable_settle_s=0.0)
    try:
        forced.connect(MachineSetup(interface="sim://a6x4", axes=[AxisSetup("X", 0)]))
        assert forced._backup_dir("X") == os.path.join(forced.paths.backups_dir, "X")
    finally:
        forced.close()
