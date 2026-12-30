"""Issue #25: the log line of a stop names where it came from (STOP key, Esc,
Quit, CLI, MCP, a page that sent no source). The latched reason stays
"user stop", which the page shows as "STOP pressed"."""

from server_harness import Harness, run


def test_each_source_is_named_in_the_stop_line():
    cases = [
        ({"body": {"source": "button"}}, "stop  STOP key  latched  user stop  drives off"),
        ({"body": {"source": "esc"}}, "stop  Esc key  latched  user stop  drives off"),
        ({"body": None}, "stop  page, no source  latched  user stop  drives off"),
        ({"body": {"source": "made up"}}, "stop  page, no source  latched  user stop  drives off"),
        ({"body": None, "token": False, "headers": {"X-DJR-Client": "cli"}}, "stop  CLI  latched"),
        ({"body": None, "token": False, "headers": {"X-DJR-Client": "mcp"}}, "stop  MCP  latched"),
        ({"body": None, "token": False}, "stop  request, no client label  latched"),
    ]

    async def go():
        for kw, want in cases:
            async with Harness() as h:
                logs = []
                h.service.subscribe(lambda e: logs.append(e) if e.get("type") == "log" else None)
                await h.connect()
                body = kw.pop("body")
                await h.post("/api/stop", body, **kw)
                st = await h.get("/api/status")
                assert st["bus"]["stop_latched"] and st["bus"]["stop_reason"] == "user stop"
                lines = [e["message"] for e in logs if e["message"].startswith("stop  ")]
                assert len(lines) == 1 and lines[0].startswith(want), (kw, lines)
                # the CLI's and MCP's own request line is not logged as well
                assert not any(e["message"] in ("CLI  stop", "MCP  stop") for e in logs)

    run(go())


def test_quit_names_itself():
    async def go():
        async with Harness() as h:
            logs = []
            h.service.subscribe(lambda e: logs.append(e) if e.get("type") == "log" else None)
            await h.connect()
            await h.post("/api/quit", {"release_bus": False})
            assert any(e["message"].startswith("stop  Quit  latched  user stop") for e in logs), logs

    run(go())


def test_a_stop_with_an_unreadable_body_still_stops():
    async def go():
        async with Harness() as h:
            await h.connect()
            r = await h.client.post("/api/stop", data="{not json", headers={
                "Content-Type": "application/json", "X-DJR-Token": h.token})
            assert r.status == 200
            assert (await h.get("/api/status"))["bus"]["stop_latched"]

    run(go())


def test_a_service_whose_stop_takes_no_source_still_stops():
    async def go():
        async with Harness() as h:
            called = []
            h.service.stop = lambda: called.append(True)  # an older or a test service
            await h.connect()
            await h.post("/api/stop", {"source": "esc"})
            assert called == [True]

    run(go())
