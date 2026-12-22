"""A jog stops when the window that asked for it goes away; a tuning run goes on."""

from server_harness import Harness, run  # noqa: E402


async def _axis(h, name="X"):
    return next(a for a in (await h.get("/api/status"))["axes"] if a["name"] == name)


async def _window(h, name):
    ws = await h.client.ws_connect(f"/ws?window={name}")
    await ws.receive()
    return ws


async def _jog_then_close(window_closed):
    async with Harness() as h:
        await h.connect(arm=["X"])
        windows = {n: await _window(h, n) for n in ("a", "b")}
        start = (await _axis(h))["pos"]
        await h.post("/api/axes/X/jog", {"distance": 20.0, "speed": 1.0, "window": "a"})
        assert (await _axis(h))["busy"]
        await windows[window_closed].close()
        if window_closed == "a":
            await h.wait_status(lambda s: not any(a["busy"] for a in s["axes"]), timeout=2.0)
            st = await h.get("/api/status")
            assert not st["bus"]["stop_latched"]
            x = await _axis(h)
            assert x["armed"] and x["pos"] - start < 19.0
        else:
            assert (await _axis(h))["busy"]


def test_closing_the_window_stops_its_jog():
    run(_jog_then_close("a"))


def test_closing_another_window_leaves_the_jog():
    run(_jog_then_close("b"))


def test_jog_from_a_window_that_is_not_connected_is_refused():
    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            await h.post("/api/axes/X/jog", {"distance": 1.0, "window": "gone"}, expect=409)
            assert not (await _axis(h))["busy"]
    run(go())


def test_a_tuning_run_outlives_the_last_window():
    async def go():
        async with Harness(step_s=0.05) as h:
            await h.connect(arm=["X"])
            seen = []
            h.service.subscribe(lambda e: seen.append(e) if e.get("type") == "log" else None)
            ws = await _window(h, "a")
            await h.post("/api/tune", {"axes": ["X"], "profile": "conservative"})
            await ws.close()
            await h.wait_status(lambda s: any("run continues" in e["message"] for e in seen))
            assert (await h.get("/api/status"))["tune"]["running"]
            assert sum("run continues" in e["message"] for e in seen) == 1
            await h.post("/api/tune/cancel")
    run(go())
