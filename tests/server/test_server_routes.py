"""Every REST route in ARCHITECTURE.md, against DemoService."""

import asyncio

from server_harness import Harness, run


def axis(st, name):
    return next(a for a in st["axes"] if a["name"] == name)


def test_interfaces_and_scan():
    async def go():
        async with Harness() as h:
            ifs = await h.get("/api/interfaces")
            assert any(i["is_sim"] for i in ifs)
            assert {"name", "description", "mac", "is_sim"} <= set(ifs[0])
            slaves = await h.post("/api/scan", {"interface": "enp3s0"})
            assert [s["position"] for s in slaves] == list(range(5))
            assert slaves[0]["profile_id"] == "a6ec" and slaves[0]["profile_name"]
            assert slaves[4]["profile_id"] == "generic-cia402"
            assert await h.post("/api/scan", {"interface": "enp4s0"}) == []
            err = await h.post("/api/scan", {"interface": "nope0"}, expect=400)
            assert "nope0" in err["error"]
            await h.post("/api/scan", {}, expect=400)
    run(go())


def test_status_shape_before_and_after_connect():
    async def go():
        async with Harness() as h:
            st = await h.get("/api/status")
            assert st["type"] == "state" and st["connected"] is False and st["axes"] == []
            await h.connect()
            st = await h.get("/api/status")
            assert st["connected"] and st["sim"] and st["interface"] == "sim://a6x4"
            assert {"in_op", "cycle_us", "wkc_ok", "jitter_us_max", "jitter_us_rms",
                    "stop_latched", "stop_reason"} <= set(st["bus"])
            x = axis(st, "X")
            assert {"name", "slave", "armed", "enabled", "fault", "pos", "origin", "cmd", "vel",
                    "torque_pct", "ferr", "di", "limits", "travel", "busy", "error"} <= set(x)
            assert len(x["di"]) == 5 and x["travel"] == [-5.0, 60.0]
            assert st["tune"] == {"running": False, "run_id": "", "phase": "", "axis": ""}
            await h.post("/api/connect", expect=409)  # already connected
            st = await h.post("/api/disconnect")
            assert st["connected"] is False
    run(go())


def test_connect_with_setup_body_and_refusals():
    async def go():
        async with Harness() as h:
            setup = await h.get("/api/setup")
            setup["interface"] = "enp4s0"
            err = await h.post("/api/connect", setup, expect=409)
            assert "enp4s0" in err["error"]
            setup["interface"] = "enp3s0"
            setup["axes"] = setup["axes"][:2]
            st = await h.post("/api/connect", setup)
            assert [a["name"] for a in st["axes"]] == ["X", "Y"] and st["sim"] is False
    run(go())


def test_setup_roundtrip_warnings_and_validation():
    async def go():
        async with Harness() as h:
            setup = await h.get("/api/setup")
            assert [a["name"] for a in setup["axes"]] == ["X", "Y", "Z", "A"]
            assert setup["axes"][0]["limit_inputs"][0] == {"bit": 4, "active_high": True, "side": "both", "label": "X end stops", "source_slave": None, "side_dir": None}
            setup["axes"][0]["travel_pos"] = 12.0
            setup["axes"][1]["limit_inputs"] = []
            out = await h.put("/api/setup", setup)
            assert out["setup"]["axes"][0]["travel_pos"] == 12.0
            assert any(w.startswith("axis X:") and "test move" in w for w in out["warnings"])
            # no limit input is not a setup warning any more (issue #21): Tune says it before a run
            assert not any(w.startswith("axis Y:") and "limit" in w for w in out["warnings"])

            bad = await h.get("/api/setup")
            bad["axes"][1]["name"] = "X"
            assert "unique" in (await h.put("/api/setup", bad, expect=400))["error"]
            bad = await h.get("/api/setup")
            bad["axes"][0]["counts_per_unit"] = "many"
            assert "counts_per_unit" in (await h.put("/api/setup", bad, expect=400))["error"]
            bad = await h.get("/api/setup")
            bad["axes"][0]["unit"] = "furlong"
            await h.put("/api/setup", bad, expect=400)
            bad = await h.get("/api/setup")
            bad["axes"][0]["limit_inputs"] = [{"bit": 1, "side": "up"}]
            await h.put("/api/setup", bad, expect=400)
            await h.put("/api/setup", [1, 2], expect=400)
            # unknown keys from a newer UI are ignored, not fatal
            ok = await h.get("/api/setup")
            ok["future_field"] = 1
            await h.put("/api/setup", ok)
    run(go())


def test_import_linuxcnc():
    async def go():
        async with Harness() as h:
            setup = await h.post("/api/import/linuxcnc", {"ini_path": "/home/jon/linuxcnc/configs/ethercat_mill/ethercat_mill.ini"})
            assert setup["source"].endswith("ethercat_mill.ini") and setup["name"] == "ethercat_mill"
            assert len(setup["axes"]) == 4
            await h.post("/api/import/linuxcnc", {"ini_path": "/tmp/notes.txt"}, expect=400)
            await h.post("/api/import/linuxcnc", {}, expect=400)
    run(go())


def test_arm_jog_disarm():
    async def go():
        async with Harness() as h:
            await h.post("/api/axes/X/arm", expect=409)  # not connected
            await h.connect()
            await h.post("/api/axes/Q/arm", expect=404)
            err = await h.post("/api/axes/X/jog", {"distance": 1}, expect=409)
            assert "not armed" in err["error"]
            await h.post("/api/axes/X/arm")
            st = await h.get("/api/status")
            x0 = axis(st, "X")
            assert x0["armed"] and x0["enabled"] and abs(x0["origin"] - x0["cmd"]) < 1e-9
            await h.post("/api/axes/X/jog", {"distance": 1.5, "speed": 400})
            st = await h.wait_status(lambda s: not axis(s, "X")["busy"] and abs(axis(s, "X")["cmd"] - x0["origin"] - 1.5) < 1e-6)
            assert abs(axis(st, "X")["pos"] - x0["origin"] - 1.5) < 0.01
            err = await h.post("/api/axes/X/jog", {"distance": 500}, expect=400)
            assert "jog range" in err["error"]
            # The tuning window is set at the axis, armed, and saved with the setup.
            await h.post("/api/axes/X/window", {"travel_neg": 3, "travel_pos": 25})
            st = await h.get("/api/status")
            assert axis(st, "X")["travel"] == [-3.0, 25.0] and axis(st, "X")["armed"]
            assert (await h.get("/api/setup"))["axes"][0]["travel_pos"] == 25.0
            err = await h.post("/api/axes/X/window", {"travel_neg": 0, "travel_pos": 0}, expect=400)
            assert "window" in err["error"]
            await h.post("/api/axes/X/jog", {"distance": "far"}, expect=400)
            await h.post("/api/axes/X/jog", {"distance": 1, "speed": -3}, expect=400)
            await h.post("/api/axes/X/jog", {}, expect=400)
            await h.post("/api/axes/X/disarm")
            assert axis(await h.get("/api/status"), "X")["armed"] is False
    run(go())


def test_stop_latches_and_clear_stop():
    async def go():
        async with Harness() as h:
            await h.connect(arm="X")
            await h.post("/api/axes/X/jog", {"distance": 20, "speed": 5})
            await h.post("/api/stop")
            st = await h.get("/api/status")
            assert st["bus"]["stop_latched"] and st["bus"]["stop_reason"] == "user stop"
            assert axis(st, "X")["busy"] is False
            err = await h.post("/api/axes/X/jog", {"distance": 1}, expect=409)
            assert "latched" in err["error"]
            await h.post("/api/clear_stop")
            assert (await h.get("/api/status"))["bus"]["stop_latched"] is False
            await h.post("/api/axes/X/jog", {"distance": 0.1})
    run(go())


def test_quit_makes_safe_and_answers_without_ending_the_test_process():
    async def go():
        async with Harness() as h:
            await h.connect(arm="X")
            out = await h.post("/api/quit", {"release_bus": False})
            assert out["ok"] and out["exiting"] is False  # no quit hook under tests
            assert out["was_connected"] is True and out["released"] is False
            assert (await h.get("/api/status"))["connected"] is False
    run(go())


def test_limit_switch_stops_motion():
    async def go():
        async with Harness() as h:
            await h.connect(arm="X")
            await h.post("/api/axes/X/jog", {"distance": -5, "speed": 400})
            st = await h.wait_status(lambda s: s["bus"]["stop_latched"])
            assert st["bus"]["stop_reason"].startswith("limit X")
            assert axis(st, "X")["limits"]["neg"] is True and axis(st, "X")["di"][4] is True
    run(go())


def test_demo_input_route():
    async def go():
        async with Harness() as h:
            await h.connect()
            await h.post("/api/demo/input", {"axis": "Y", "bit": 0, "active": True})
            st = await h.wait_status(lambda s: axis(s, "Y")["di"][0])
            assert axis(st, "Y")["limits"] == {"neg": True, "pos": True}
            assert st["bus"]["stop_latched"] is False  # nothing armed, nothing to stop
            await h.post("/api/demo/input", {"axis": "Y", "bit": 9, "active": True}, expect=400)
    run(go())


def test_params_write_backup_restore():
    async def go():
        async with Harness() as h:
            await h.connect()
            data = await h.get("/api/axes/X/params")
            keys = {s["key"] for s in data["schema"]}
            assert keys == set(data["params"])
            for s in data["schema"]:
                assert {"key", "label", "unit", "min", "max", "group", "writable", "help"} <= set(s)
            before = data["params"]["C01.01"]
            n_backups = len(await h.get("/api/axes/X/backups"))

            out = await h.put("/api/axes/X/params", {"values": {"C01.01": 44.0}})
            assert out["params"]["C01.01"] == 44.0 and out["backup_id"]
            listing = await h.get("/api/axes/X/backups")
            assert len(listing) == n_backups + 1
            assert listing[0]["id"] == out["backup_id"] and {"id", "created", "label"} <= set(listing[0])

            await h.post(f"/api/axes/X/backups/{out['backup_id']}/restore")
            assert (await h.get("/api/axes/X/params"))["params"]["C01.01"] == before

            assert "outside" in (await h.put("/api/axes/X/params", {"values": {"C01.01": 99999}}, expect=400))["error"]
            assert "read only" in (await h.put("/api/axes/X/params", {"values": {"C13.09": 0}}, expect=400))["error"]
            await h.put("/api/axes/X/params", {"values": {"C99.99": 1}}, expect=400)
            await h.put("/api/axes/X/params", {"values": {}}, expect=400)
            await h.put("/api/axes/X/params", {"values": {"C01.01": "fast"}}, expect=400)
            await h.post("/api/axes/X/backups/nope/restore", expect=404)
            await h.get("/api/axes/Q/params", expect=404)
    run(go())


def test_tune_run_and_history():
    async def go():
        async with Harness() as h:
            seeded = await h.get("/api/runs")
            assert len(seeded) == 2 and "measurements" not in seeded[0]
            await h.post("/api/tune", {"axes": ["X"]}, expect=409)  # not connected
            await h.connect()
            assert "not armed" in (await h.post("/api/tune", {"axes": ["X"]}, expect=409))["error"]
            await h.post("/api/tune", {"axes": []}, expect=400)
            await h.post("/api/tune", {"axes": ["X"], "profile": "reckless"}, expect=400)
            await h.post("/api/tune", {"axes": ["X"], "mode": "both"}, expect=400)
            await h.post("/api/axes/X/arm")
            start_gain = (await h.get("/api/axes/X/params"))["params"]["C01.01"]

            run_id = (await h.post("/api/tune", {"axes": ["X"], "options": {"speed_gain_max_hz": 200.0, "speed_step_ratio": 1.25}}))["run_id"]
            await h.post("/api/tune", {"axes": ["X"]}, expect=409)  # already running
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)

            runs = await h.get("/api/runs")
            assert runs[0]["run_id"] == run_id and runs[0]["status"] == "improved"
            full = await h.get(f"/api/runs/{run_id}")
            x = full["summary"]["X"]
            assert x["after"]["metrics"]["score"] < x["before"]["metrics"]["score"]
            assert x["after"]["gains"]["speed_gain_hz"] > x["before"]["gains"]["speed_gain_hz"]
            labels = [m["label"] for m in full["measurements"]]
            assert len(labels) == len(set(labels)) and "verify" in labels
            assert any(m["verdict"] == "ringing" for m in full["measurements"])
            m = full["measurements"][0]
            assert len(m["trace"]["cmd"]) == len(m["trace"]["ferr"]) == len(m["trace"]["torque_pct"]) <= 2000
            assert len(m["spectrum"]["freq_hz"]) == len(m["spectrum"]["amp"])
            # gains were written to the drive, with a backup first
            assert (await h.get("/api/axes/X/params"))["params"]["C01.01"] > start_gain
            assert any(run_id in b["label"] for b in await h.get("/api/axes/X/backups"))
            await h.get("/api/runs/nope", expect=404)
    run(go())


def test_tune_dry_run_and_cancel():
    async def go():
        async with Harness(step_s=0.05) as h:
            await h.connect(arm="XY")
            gain = (await h.get("/api/axes/Y/params"))["params"]["C01.01"]
            run_id = (await h.post("/api/tune", {"axes": ["X", "Y"], "mode": "simultaneous"}))["run_id"]
            await h.wait_status(lambda s: s["tune"]["running"])
            await asyncio.sleep(0.2)
            await h.post("/api/tune/cancel")
            st = await h.get("/api/status")
            assert st["tune"]["running"] is False
            assert (await h.get(f"/api/runs/{run_id}"))["status"] == "cancelled"
            assert (await h.get("/api/axes/Y/params"))["params"]["C01.01"] == gain
            await h.post("/api/tune/cancel")  # harmless when idle
        async with Harness() as h:
            await h.connect(arm="Y")
            gain = (await h.get("/api/axes/Y/params"))["params"]["C01.01"]
            run_id = (await h.post("/api/tune", {"axes": ["Y"], "dry_run": True}))["run_id"]
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            assert (await h.get(f"/api/runs/{run_id}"))["status"] == "dry_run"
            assert (await h.get("/api/axes/Y/params"))["params"]["C01.01"] == gain
    run(go())


def test_stop_during_tune_ends_the_run():
    async def go():
        async with Harness(step_s=0.05) as h:
            await h.connect(arm="X")
            await h.post("/api/tune", {"axes": ["X"]})
            await h.wait_status(lambda s: s["tune"]["running"])
            await h.post("/api/stop")
            st = await h.wait_status(lambda s: not s["tune"]["running"])
            assert st["bus"]["stop_latched"]
    run(go())


def test_test_move():
    async def go():
        async with Harness() as h:
            await h.connect()
            await h.post("/api/test_move", {"axes": ["X"]}, expect=409)
            await h.post("/api/test_move", {"axes": []}, expect=400)
            await h.post("/api/axes/X/arm")
            out = await h.post("/api/test_move", {"axes": ["X"]})
            m = out["measurements"][0]
            assert m["axis"] == "X" and m["verdict"] in ("stable", "ringing", "hf", "fault")
            assert {"ferr_rms", "ferr_peak", "torque_peak_pct", "ms", "score"} <= set(m["metrics"])
    run(go())


def test_errors_are_json_and_routes_are_guarded():
    async def go():
        async with Harness() as h:
            c = h.client
            r = await c.get("/api/nothing")
            assert r.status == 404 and "error" in await r.json()
            r = await c.post("/api/scan", data="interface=eth0", headers={"Content-Type": "text/plain"})
            assert r.status == 415 and "error" in await r.json()
            r = await c.post("/api/scan", data="{not json", headers={"Content-Type": "application/json", "X-DJR-Token": h.token})
            assert r.status == 400 and "JSON" in (await r.json())["error"]
            # a page on another origin must not be able to move the machine
            r = await c.post("/api/stop", headers={"Origin": "http://evil.example"})
            assert r.status == 403
            r = await c.get("/api/status", headers={"Host": "evil.example"})
            assert r.status == 403
            host = f"127.0.0.1:{c.port}"
            r = await c.post("/api/stop", headers={"Origin": f"http://{host}"})
            assert r.status == 200
    run(go())


def test_static_files_and_caching(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>DJR A6 Autotune</title>")
    (tmp_path / "assets" / "app-abc123.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("no")

    async def go():
        async with Harness(static_dir=tmp_path) as h:
            c = h.client
            r = await c.get("/")
            assert r.status == 200 and "DJR A6 Autotune" in await r.text()
            assert r.headers["Cache-Control"] == "no-store"  # the page carries the session token
            r = await c.get("/assets/app-abc123.js")
            assert r.status == 200 and "immutable" in r.headers["Cache-Control"]
            assert "javascript" in r.headers["Content-Type"]
            assert (await c.get("/assets/missing.js")).status == 404
            assert (await c.get("/../secret.txt")).status in (403, 404)
            assert (await c.get("/%2e%2e/secret.txt")).status in (403, 404)
        async with Harness(static_dir=tmp_path / "empty") as h:
            r = await h.client.get("/")
            assert r.status == 200 and "has not been built" in await r.text()
    run(go())


def test_linuxcnc_configs_are_listed_for_the_import_picker():
    async def go():
        async with Harness() as h:
            found = await h.get("/api/import/linuxcnc/configs")
            assert found and {"path", "name", "machine"} <= set(found[0])
            assert found[0]["path"].endswith(".ini")
    run(go())


def test_limit_input_on_another_drive_roundtrips():
    async def go():
        async with Harness() as h:
            setup = await h.get("/api/setup")
            # Y's switch is wired to X's drive; "this drive" is stored as None
            setup["axes"][1]["limit_inputs"] = [{"bit": 0, "active_high": False, "side": "both", "label": "Y limit", "source_slave": 0}]
            setup["axes"][0]["limit_inputs"][0]["source_slave"] = setup["axes"][0]["slave"]
            out = (await h.put("/api/setup", setup))["setup"]
            assert out["axes"][1]["limit_inputs"][0]["source_slave"] == 0
            assert out["axes"][0]["limit_inputs"][0]["source_slave"] is None
            bad = await h.get("/api/setup")
            bad["axes"][1]["limit_inputs"][0]["source_slave"] = "zero"
            assert "limit input drive" in (await h.put("/api/setup", bad, expect=400))["error"]
            bad["axes"][1]["limit_inputs"][0]["source_slave"] = -1
            await h.put("/api/setup", bad, expect=400)
    run(go())


def test_finished_run_names_the_backup_to_undo_with():
    async def go():
        async with Harness() as h:
            await h.post("/api/connect")
            await h.post("/api/axes/X/arm")
            run_id = (await h.post("/api/tune", {"axes": ["X"], "mode": "sequential", "dry_run": False, "options": {}}))["run_id"]
            for _ in range(600):
                st = await h.get("/api/status")
                if not st["tune"]["running"]:
                    break
                await asyncio.sleep(0.05)
            detail = await h.get(f"/api/runs/{run_id}")
            backup = detail["summary"]["X"]["backup_before"]
            assert backup in [b["id"] for b in await h.get("/api/axes/X/backups")]
            await h.post(f"/api/axes/X/backups/{backup}/restore")
    run(go())


def test_compare_two_gain_sets_and_leave_the_drive_as_it_was():
    async def go():
        async with Harness() as h:
            await h.post("/api/connect")
            await h.post("/api/axes/X/arm")
            mine = await h.post("/api/axes/X/backups", {"label": "My current tune"})
            assert mine["label"] == "My current tune"
            imported = await h.post("/api/axes/X/backups/import", {"path": "/home/demo/presets/X"})
            assert [p["label"] for p in imported] == ["no_buzz", "new_tuning"]
            before = (await h.get("/api/axes/X/params"))["params"]

            out = await h.post("/api/compare", {"axis": "X", "candidates": ["current", imported[0]["id"]], "repeats": 2})
            assert [c["id"] for c in out["candidates"]] == ["current", imported[0]["id"]]
            for c in out["candidates"]:
                assert c["n"] == 4  # two scored moves, forwards and backwards
                assert c["metrics"]["score"] > 0 and c["trace"]["ferr"]
            assert out["winner"] in ("current", imported[0]["id"]) and out["reason"]
            # comparing never changes what is on the drive
            assert (await h.get("/api/axes/X/params"))["params"] == before

            preset = await h.get(f"/api/axes/X/backups/{mine['id']}/preset")
            assert preset["axis"] == "X" and preset["name"] == "My current tune" and preset["params"]

            await h.post("/api/compare", {"axis": "X", "candidates": ["current"]}, expect=400)
            await h.post("/api/compare", {"axis": "X", "candidates": ["current", "nope"]}, expect=404)
            await h.post("/api/axes/X/disarm")
            await h.post("/api/compare", {"axis": "X", "candidates": ["current", imported[0]["id"]]}, expect=409)
    run(go())


def test_rigidity_readout_route_reads_presets_and_changes_nothing():
    async def go():
        async with Harness() as h:
            await h.post("/api/connect")
            before = (await h.get("/api/axes/X/params"))["params"]
            out = await h.post("/api/axes/X/rigidity")
            assert out["restored"] and out["simulated"] and len(out["rows"]) == 64
            assert out["keys_by_mode"]["Standard"] == out["keys"][:4]
            assert (await h.get("/api/axes/X/params"))["params"] == before
            await h.post("/api/axes/X/arm")
            await h.post("/api/axes/X/rigidity", expect=409)
    run(go())


def test_bus_handover_routes_on_a_server_with_no_real_bus():
    async def go():
        async with Harness() as h:
            state = await h.get("/api/bus")
            assert state["supported"] is False and state["holder"] == "free"
            err = await h.post("/api/bus/take", {}, expect=400)
            assert "no real bus" in err["error"]
            await h.post("/api/bus/give", {}, expect=400)
    run(go())


def test_engine_head_to_head_on_the_demo():
    async def go():
        async with Harness() as h:
            await h.post("/api/connect")
            await h.post("/api/axes/X/arm")
            before = (await h.get("/api/axes/X/params"))["params"]
            out = await h.post("/api/head_to_head", {"axis": "X", "repeats": 1, "contenders": [
                {"algorithm": "ladder"}, {"algorithm": "ladder_notch_limit"}]})
            assert [c["label"] for c in out["contenders"]] == ["ladder", "ladder_notch_limit"]
            assert len(out["compare"]["candidates"]) == 3 and not out["error"]
            assert (await h.get("/api/axes/X/params"))["params"] == before
            await h.post("/api/head_to_head", {"axis": "X", "contenders": [{"algorithm": "nope"}]}, expect=400)
    run(go())


def test_system_check_route():
    async def go():
        async with Harness() as h:
            out = await h.get("/api/system/check")
            assert {"version", "platform", "install", "worst", "ok", "items"} <= set(out)
            assert out["ok"] is True and out["items"] == []  # the demo has no hardware to check
    run(go())


def test_connect_with_a_partial_body_changes_nothing():
    """Issue #2: {"interface": ...} plus anything else once saved an empty machine."""
    async def go():
        async with Harness() as h:
            before = await h.get("/api/setup")
            for body in ({"interface": "enp3s0", "name": "x"}, {"name": "x"}, {"interface": ""}, [1]):
                err = await h.post("/api/connect", body, expect=400)
                assert "error" in err
                assert await h.get("/api/setup") == before
                assert (await h.get("/api/status"))["connected"] is False
            st = await h.post("/api/connect", {"interface": "enp3s0"})
            assert st["connected"] and [a["name"] for a in st["axes"]] == ["X", "Y", "Z", "A"]
            after = await h.get("/api/setup")
            assert [a["name"] for a in after["axes"]] == ["X", "Y", "Z", "A"] and after["interface"] == "enp3s0"
    run(go())


def test_setup_with_a_second_drive_round_trips():
    async def go():
        async with Harness() as h:
            setup = await h.get("/api/setup")
            setup["axes"] = [a for a in setup["axes"] if a["name"] != "Y"]
            setup["axes"][0]["followers"] = [{"slave": 1, "direction": -1, "limit_inputs": [{"bit": 4, "side": "both"}]}]
            setup["axes"][0]["racking_limit"] = 0.1
            out = await h.put("/api/setup", setup)
            x = out["setup"]["axes"][0]
            assert x["followers"][0]["slave"] == 1 and x["followers"][0]["direction"] == -1
            assert x["followers"][0]["limit_inputs"][0]["bit"] == 4 and x["racking_limit"] == 0.1
            again = await h.get("/api/setup")
            assert again["axes"][0]["followers"] == x["followers"]
            bad = await h.get("/api/setup")
            bad["axes"][0]["followers"] = [{"slave": "one"}]
            await h.put("/api/setup", bad, expect=400)
    run(go())


def test_two_axes_together_plan_and_run():
    async def go():
        async with Harness() as h:
            await h.connect()
            # before arming: the plan is from where the axes sit, as Start arms them there
            first = await h.get("/api/contour/plan?axes=X,Y")
            assert set(first["box"]) == {"X", "Y"}
            for a in ("X", "Y"):
                await h.post(f"/api/axes/{a}/arm")
            plan = await h.get("/api/contour/plan?axes=X,Y")
            assert set(plan["box"]) == {"X", "Y"} and plan["moves"]
            await h.get("/api/contour/plan?axes=X", expect=400)
            await h.get("/api/contour/plan?axes=X,A", expect=400)  # A is rotary
            await h.post("/api/tune", {"axes": ["X", "Y"], "mode": "warp"}, expect=400)
            out = await h.post("/api/tune", {"axes": ["X", "Y"], "mode": "interpolation",
                                             "options": {"stroke": 4.0, "feed_factors": [1.0]}})
            for _ in range(400):
                runs = await h.get("/api/runs")
                if runs and runs[0]["run_id"] == out["run_id"]:
                    break
                await asyncio.sleep(0.05)
            run = await h.get(f"/api/runs/{out['run_id']}")
            assert run["status"] == "dry_run" and run["contour"]["report"]["feeds"]
    run(go())


def test_reset_faults_route_on_the_demo():
    async def go():
        async with Harness() as h:
            await h.post("/api/reset_faults", expect=409)  # not connected
            await h.connect()
            h.service._axes["X"].fault = True
            await h.post("/api/reset_faults")
            assert h.service._axes["X"].fault is False
            assert (await h.get("/api/status"))["alarms"] == []
    run(go())


def test_apply_changes_route():
    """Apply changes? (issue #18): the page answers per axis; nothing starts meanwhile."""
    async def go():
        async with Harness() as h:
            await h.connect(arm=["X", "Y"])
            before = (await h.get("/api/axes/Y/params"))["params"]
            rid = (await h.post("/api/tune", {"axes": ["X", "Y"]}))["run_id"]
            st = await h.wait_status(lambda s: not s["tune"]["running"], timeout=30)
            assert st["apply"]["run_id"] == rid and set(st["apply"]["axes"]) <= {"X", "Y"}
            await h.post("/api/tune", {"axes": ["X"]}, expect=409)
            await h.post("/api/tune/apply", {"run_id": rid, "keep": "X"}, expect=400)
            await h.post("/api/tune/apply", {"keep": []}, expect=400)
            await h.post("/api/tune/apply", {"run_id": "nope", "keep": []}, expect=404)
            await h.post("/api/tune/apply", {"run_id": rid, "keep": ["Q"]}, expect=400)
            keep = [a for a in st["apply"]["axes"] if a == "X"]
            out = await h.post("/api/tune/apply", {"run_id": rid, "keep": keep})
            assert all(v == ("applied" if a in keep else "not applied") for a, v in out["axes"].items())
            assert (await h.get("/api/status"))["apply"] is None
            if "Y" in st["apply"]["axes"]:
                assert (await h.get("/api/axes/Y/params"))["params"] == before
            assert (await h.get(f"/api/runs/{rid}"))["apply"]["axes"] == out["axes"]
            # the token is needed, like every write
            await h.post("/api/tune/apply", {"run_id": rid, "keep": []}, expect=403, token=False)
    run(go())
