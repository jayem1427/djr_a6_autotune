"""GET /api/drive_cycles and POST /api/fast_capture on the real service and the C simulator."""

import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, MachineSetup
from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, create_app
from djr_a6_autotune.service import AutotuneService

from server_harness import Harness, run


def test_fast_capture_over_http(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    svc = AutotuneService(bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
                          home=str(tmp_path / "home"))
    svc.connect(MachineSetup(name="rig", interface="sim://a6x2", axes=[AxisSetup("X", 0)]))

    async def go():
        app = create_app(svc)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()

        async def post(body, expect):
            resp = await client.post("/api/fast_capture", json=body, headers={TOKEN_HEADER: app[TOKEN_KEY]})
            data = await resp.json()
            assert resp.status == expect, data
            return data

        try:
            drives = await (await client.get("/api/drive_cycles")).json()
            assert [d["min_cycle_us"] for d in drives] == [250, 250]
            body = {"axis": "X", "cycle_us": 250, "at_machine": True}
            assert "at-the-machine confirmation missing" in (await post({**body, "at_machine": False}, 400))["error"]
            await post({**body, "cycle_us": 100}, 400)
            await post({**body, "cycle_us": "250"}, 400)
            await post({**body, "axis": "Q"}, 404)
            out = await post(body, 200)
            assert out["nyquist_hz"] == 2000 and "raw" not in out
            assert set(out["signals"]) == {"ferr_moving", "ferr_rest", "torque_moving", "torque_rest"}
            status = await (await client.get("/api/status")).json()
            assert status["connected"] and status["bus"]["cycle_us"] == 1000
        finally:
            await client.close()

    try:
        asyncio.run(go())
    finally:
        svc.close()


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/api/drive_cycles", None), ("POST", "/api/fast_capture", {"axis": "X", "cycle_us": 500}),
])
def test_demo_server_says_it_has_no_bus(method, path, body):
    async def go():
        async with Harness() as h:
            await h.connect()
            assert "no bus" in (await h.call(method, path, body, expect=400))["error"]
    run(go())
