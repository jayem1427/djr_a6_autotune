"""I/O module routes (issue #31): GET /api/io, POST /api/io/set, POST /api/scan
with power_outputs, and the setup fields, on the real service and the C simulator."""

import asyncio

from aiohttp.test_utils import TestClient, TestServer

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, IoOutput, MachineSetup
from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, BadRequest, create_app, setup_from_dict
from djr_a6_autotune.service import AutotuneService

import pytest

IF = "sim://a6x2?io=3&power=1"


def _setup():
    return MachineSetup(name="rig", interface=IF, axes=[AxisSetup("X", 3), AxisSetup("Z", 4, vertical=True,
                        brake_output=IoOutput(1, 1))], power_outputs=[IoOutput(1, 0)])


def _svc(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    return AutotuneService(bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
                           home=str(tmp_path / "home"), disable_settle_s=0.0)


def test_io_routes_over_http(tmp_path, monkeypatch):
    svc = _svc(tmp_path, monkeypatch)
    svc.put_setup(_setup())

    async def go():
        app = create_app(svc)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()
        hdr = {TOKEN_HEADER: app[TOKEN_KEY]}

        async def call(method, path, body=None, expect=200, headers=hdr):
            resp = await client.request(method, path, json=body, headers=headers)
            data = await resp.json()
            assert resp.status == expect, data
            return data

        try:
            assert "not connected" in (await call("GET", "/api/io", expect=409))["error"]
            # A named output on a real interface needs the tick (the check is before the bus).
            err = await call("POST", "/api/scan", {"interface": "eth9", "power_outputs": [{"position": 1, "bit": 0}]}, 400)
            assert "at-the-machine" in err["error"]
            rows = await call("POST", "/api/scan", {"interface": IF, "power_outputs": [{"position": 1, "bit": 0}]})
            assert len(rows) == 5 and [r["is_drive"] for r in rows] == [False, False, False, True, True]
            # connect with axes only: the saved drive power and brake outputs are kept
            body = {"name": "rig", "interface": IF, "cycle_us": 1000,
                    "axes": [{"name": "X", "slave": 3, "counts_per_unit": 13107.2, "travel_neg": 10, "travel_pos": 10,
                              "max_vel": 100, "max_accel": 2000, "ferr_trip": 0.5, "vertical": False},
                             {"name": "Z", "slave": 4, "counts_per_unit": 13107.2, "travel_neg": 10, "travel_pos": 10,
                              "max_vel": 100, "max_accel": 2000, "ferr_trip": 0.5, "vertical": True}]}
            await call("POST", "/api/connect", body)
            io = await call("GET", "/api/io")
            el = next(m for m in io if m["position"] == 1)
            assert el["outputs"][0]["role"] == "drive power" and el["outputs"][0]["on"]
            assert el["outputs"][1]["role"] == "Z brake"
            err = await call("POST", "/api/io/set", {"position": 1, "bit": 3, "on": True}, 400)
            assert "at-the-machine" in err["error"]
            await call("POST", "/api/io/set", {"position": 1, "bit": 3, "on": True, "at_machine": True})
            await call("POST", "/api/io/set", {"position": 1, "bit": 3, "on": 1, "at_machine": True}, 400)
            err = await call("POST", "/api/io/set", {"position": 1, "bit": 0, "on": False, "at_machine": True}, 409)
            assert "not switched" in err["error"]
            err = await call("POST", "/api/io/set", {"position": 3, "bit": 0, "on": True, "at_machine": True}, 409)
            assert "not an I/O module" in err["error"]
            # no token: refused
            await call("POST", "/api/io/set", {"position": 1, "bit": 3, "on": False, "at_machine": True}, 403, headers={})
        finally:
            await client.close()

    try:
        asyncio.run(go())
    finally:
        svc.close()


def test_strict_loader_outputs():
    base = {"name": "m", "interface": IF, "cycle_us": 1000, "axes": [{"name": "Z", "slave": 4, "brake_output": {"position": 1, "bit": 1}, "brake_release_ms": None}],
            "power_outputs": [{"position": 1, "bit": 0}]}
    s = setup_from_dict(base)
    assert s.axes[0].brake_release_ms == 0 and s.power_outputs == [IoOutput(1, 0)]
    for bad in (
        {**base, "power_outputs": [{"position": "1", "bit": 0}]},
        {**base, "power_outputs": [{"bit": 0}]},
        {**base, "power_outputs": {"position": 1}},
        {**base, "axes": [{"name": "Z", "slave": 4, "brake": "false"}]},
        {**base, "axes": [{"name": "Z", "slave": 4, "brake_output": {"position": 1, "bit": 1.5}}]},
    ):
        with pytest.raises(BadRequest):
            setup_from_dict(bad)


def test_new_power_outputs_need_the_tick_on_real_hardware(tmp_path, monkeypatch):
    """Review round 2: connect and PUT /api/setup switch or save drive power
    outputs; outputs not yet saved for that interface need at_machine."""
    svc = _svc(tmp_path, monkeypatch)

    async def go():
        app = create_app(svc)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()
        hdr = {TOKEN_HEADER: app[TOKEN_KEY]}

        async def call(method, path, body=None):
            resp = await client.request(method, path, json=body, headers=hdr)
            return resp.status, await resp.json()

        real = {"name": "m", "interface": "eth9", "cycle_us": 1000,
                "axes": [{"name": "X", "slave": 3, "counts_per_unit": 13107.2, "travel_neg": 10, "travel_pos": 10,
                          "max_vel": 100, "max_accel": 2000, "ferr_trip": 0.5, "vertical": False}],
                "power_outputs": [{"position": 1, "bit": 0}]}
        try:
            st, data = await call("PUT", "/api/setup", real)
            assert st == 400 and "at-the-machine" in data["error"]
            st, data = await call("POST", "/api/connect", real)
            assert st == 400 and "at-the-machine" in data["error"]
            st, data = await call("PUT", "/api/setup", {**real, "at_machine": True})
            assert st == 200, data
            # saved now: the same outputs need no tick again (the connect then fails on the bus, not on the tick)
            st, data = await call("POST", "/api/connect", {"interface": "eth9"})
            assert "at-the-machine" not in data.get("error", "")
            # a body without power_outputs keeps the saved ones (and needs no tick)
            body = {k: v for k, v in real.items() if k != "power_outputs"}
            st, data = await call("PUT", "/api/setup", body)
            assert st == 200 and data["setup"]["power_outputs"] == [{"position": 1, "bit": 0, "label": ""}]
            # another network card: the saved outputs are not carried over
            st, data = await call("GET", "/api/setup?interface=eth7")
            assert data["power_outputs"] == []
        finally:
            await client.close()

    try:
        asyncio.run(go())
    finally:
        svc.close()
