"""Helpers for the server tests: a DemoService, the app on a random port, a client."""

import asyncio

from aiohttp.test_utils import TestClient, TestServer  # noqa: E402

from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, create_app  # noqa: E402
from djr_a6_autotune.server.demo_service import DemoService  # noqa: E402


class Harness:
    """A DemoService, the app on a random port, and a client."""

    def __init__(self, static_dir=None, **service_kwargs):
        service_kwargs.setdefault("step_s", 0.004)
        service_kwargs.setdefault("tick_hz", 50.0)
        self.service = DemoService(**service_kwargs)
        self.static_dir = static_dir
        self.client: TestClient = None  # type: ignore[assignment]

    async def __aenter__(self):
        app = create_app(self.service, static_dir=self.static_dir)
        self.app = app
        self.token = app[TOKEN_KEY]
        # The test server answers on 127.0.0.1:<port>, which the Host guard accepts.
        self.client = TestClient(TestServer(app, host="127.0.0.1"))
        await self.client.start_server()
        return self

    async def __aexit__(self, *exc):
        await self.client.close()
        self.service.close()

    # Motion routes need the at-the-machine flag; tests that check the refusal
    # pass at_machine=False.
    AT_MACHINE = ("/api/tune", "/api/compare", "/api/head_to_head", "/api/test_move", "/api/fast_capture")

    async def call(self, method, path, body=None, expect=200, token=True, at_machine=True, **kw):
        if at_machine and method == "POST" and path in self.AT_MACHINE and isinstance(body, dict):
            body = {"at_machine": True, **body}
        if body is not None:
            kw["json"] = body
        if token:
            headers = dict(kw.pop("headers", None) or {})
            headers.setdefault(TOKEN_HEADER, self.token if token is True else token)
            kw["headers"] = headers
        resp = await self.client.request(method, path, **kw)
        data = await resp.json()
        assert resp.status == expect, f"{method} {path} -> {resp.status} {data}"
        return data

    async def get(self, path, **kw):
        return await self.call("GET", path, **kw)

    async def post(self, path, body=None, **kw):
        return await self.call("POST", path, body, **kw)

    async def put(self, path, body=None, **kw):
        return await self.call("PUT", path, body, **kw)

    async def connect(self, arm=()):
        await self.post("/api/connect")
        for axis in arm:
            await self.post(f"/api/axes/{axis}/arm")

    async def finish_run(self, keep=None, timeout=20):
        """Wait for the run to end and answer Apply changes? (issue #18): keep
        the new gains on every axis, or only on ``keep``."""
        st = await self.wait_status(lambda s: not s["tune"]["running"], timeout=timeout)
        if st.get("apply"):
            await self.post("/api/tune/apply", {"run_id": st["apply"]["run_id"],
                                                "keep": st["apply"]["axes"] if keep is None else keep})
        return st

    async def wait_status(self, pred, timeout=5.0):
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while True:
            st = await self.get("/api/status")
            if pred(st):
                return st
            assert loop.time() < end, f"timed out waiting on status: {st}"
            await asyncio.sleep(0.02)


async def ws_collect(ws, until, timeout=10.0):
    """Read events until `until(event)` is true. Returns everything read."""
    out = []
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while True:
        left = end - loop.time()
        assert left > 0, f"timed out; saw types {sorted({e.get('type') for e in out})}"
        ev = await ws.receive_json(timeout=left)
        out.append(ev)
        if until(ev):
            return out


def run(coro):
    return asyncio.run(coro)
