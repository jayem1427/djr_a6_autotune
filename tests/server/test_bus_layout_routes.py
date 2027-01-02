"""POST /api/connect on a bus laid out differently from the last good connect
(rc2 review of issue #31): 409 with code "bus_layout_changed", accepted with
"accept_bus_layout": true, which needs the at-the-machine tick on real hardware."""

import asyncio
import dataclasses

from aiohttp.test_utils import TestClient, TestServer

from djr_a6_autotune import service as service_mod
from djr_a6_autotune.bus import rt
from djr_a6_autotune.contracts import AxisSetup, IoOutput, MachineSetup
from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, create_app
from djr_a6_autotune.service import AutotuneService

IF3 = "sim://a6x4?io=3&power=1"
IF2 = "sim://a6x4?io=2&power=1"


def _body(iface):
    s = MachineSetup(name="phil", interface=iface,
                     axes=[AxisSetup("X", 3), AxisSetup("Z", 5, vertical=True, brake_output=IoOutput(1, 1))],
                     power_outputs=[IoOutput(1, 0)])
    return dataclasses.asdict(s)


def test_connect_layout_changed_over_http(tmp_path, monkeypatch):
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    svc = AutotuneService(bus_factory=lambda: rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False),
                          home=str(tmp_path / "home"), disable_settle_s=0.0)

    async def go():
        app = create_app(svc)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()
        hdr = {TOKEN_HEADER: app[TOKEN_KEY]}

        async def call(method, path, body=None, expect=200):
            resp = await client.request(method, path, json=body, headers=hdr)
            data = await resp.json()
            assert resp.status == expect, data
            return data

        try:
            await call("POST", "/api/connect", _body(IF3))
            await call("POST", "/api/disconnect")
            err = await call("POST", "/api/connect", _body(IF2), 409)
            assert err["code"] == "bus_layout_changed" and "position 2" in err["error"]
            assert any(c.startswith("position 2") for c in err["changes"])
            token = err["layout_token"]
            # Only the token of the layout shown: not true, not another token.
            assert "layout_token" in (await call("POST", "/api/connect", {**_body(IF2), "accept_bus_layout": True}, 400))["error"]
            await call("POST", "/api/connect", {**_body(IF2), "accept_bus_layout": "0.0"}, 409)
            # Other refusals carry no code.
            assert "code" not in await call("POST", "/api/axes/Z/arm", {"at_machine": True}, 409)
            # The record cannot be forged from the body.
            await call("POST", "/api/connect", {**_body(IF2), "bus_layout": []}, 409)
            # A real interface: accepting needs the tick, checked before the bus.
            real = {**_body("eth9"), "power_outputs": [], "accept_bus_layout": token}
            assert "at_machine" in (await call("POST", "/api/connect", real, 400))["error"]
            st = await call("POST", "/api/connect", {**_body(IF2), "accept_bus_layout": token})
            assert st["connected"]
            await call("POST", "/api/disconnect")
            # Only the port (with a token too): the saved setup, accepted layout recorded, no question now.
            st = await call("POST", "/api/connect", {"interface": IF2})
            assert st["connected"]
            await call("POST", "/api/disconnect")
            st = await call("POST", "/api/connect", {"interface": IF2, "accept_bus_layout": token})
            assert st["connected"]
        finally:
            await client.close()
            svc.close()

    asyncio.run(go())
