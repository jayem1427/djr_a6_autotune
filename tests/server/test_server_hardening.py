"""Host allow-list, frame headers and the arm warning on the HTTP side."""

import socket

import pytest
from aiohttp.test_utils import TestClient, TestServer

from djr_a6_autotune import cli
from djr_a6_autotune.server.app import TOKEN_HEADER, TOKEN_KEY, allowed_hosts_for, create_app
from djr_a6_autotune.server.demo_service import DemoService

from server_harness import Harness, run  # noqa: E402


def test_allowed_hosts_for_each_kind_of_bind():
    assert "localhost" in allowed_hosts_for("127.0.0.1")
    assert "evil.example" not in allowed_hosts_for("127.0.0.1")
    for wild in ("0.0.0.0", "::", ""):
        with pytest.raises(ValueError, match="--allowed-host"):
            allowed_hosts_for(wild)
        assert "mill-pc" in allowed_hosts_for(wild, ["mill-pc:8765"])
    one = allowed_hosts_for("192.168.50.7")
    assert "192.168.50.7" in one
    assert socket.gethostname().lower() in one
    assert "evil.example" not in one
    assert "[fe80::1]" in allowed_hosts_for("fe80::1")


def test_wildcard_bind_without_names_does_not_start():
    svc = DemoService(step_s=0.004, tick_hz=50.0)
    try:
        with pytest.raises(ValueError):
            create_app(svc, host="0.0.0.0")
        create_app(svc, host="0.0.0.0", allowed_hosts=["mill-pc"])
    finally:
        svc.close()


def test_cli_serve_refuses_a_wildcard_bind_without_allowed_host(capsys, monkeypatch):
    made = []
    monkeypatch.setattr(cli, "AutotuneService", lambda *a, **k: made.append(1))
    assert cli.main(["serve", "--host", "0.0.0.0", "--no-window"]) == 2
    assert "--allowed-host" in capsys.readouterr().err
    assert not made


def _guarded_get(bound, allowed, host_header):
    async def go():
        svc = DemoService(step_s=0.004, tick_hz=50.0)
        app = create_app(svc, host=bound, allowed_hosts=allowed)
        client = TestClient(TestServer(app, host="127.0.0.1"))
        await client.start_server()
        try:
            resp = await client.get("/api/status", headers={"Host": host_header})
            return resp.status
        finally:
            await client.close()
            svc.close()
    return run(go())


def test_host_header_is_checked_when_bound_to_an_address():
    assert _guarded_get("192.168.50.7", None, "192.168.50.7:8765") == 200
    assert _guarded_get("192.168.50.7", None, "evil.example:8765") == 403
    assert _guarded_get("192.168.50.7", ["mill-pc"], "mill-pc:8765") == 200
    assert _guarded_get("0.0.0.0", ["mill-pc"], "mill-pc") == 200
    assert _guarded_get("0.0.0.0", ["mill-pc"], "rebound.example") == 403


@pytest.mark.parametrize("name", ["::1", "[::1]", "[::1]:8765", "0:0:0:0:0:0:0:1"])
def test_ipv6_allowed_host_with_or_without_brackets(name):
    assert "[::1]" in allowed_hosts_for("0.0.0.0", [name])
    assert "[fe80::1]" in allowed_hosts_for("fe80:0::1", [name])


@pytest.mark.parametrize("header", ["::1", "[::1]", "[::1]:8080", "[fd00::7]:8765"])
def test_ipv6_host_headers(header):
    assert _guarded_get("::", ["::1", "fd00::7"], header) == 200
    assert _guarded_get("::", ["fd00::7"], "[fd00::8]:8765") == 403


def test_index_and_assets_refuse_to_be_framed(tmp_path):
    (tmp_path / "index.html").write_text("<html><head></head><body></body></html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("1")

    async def go():
        async with Harness(static_dir=tmp_path) as h:
            for path in ("/", "/index.html", "/assets/app.js"):
                resp = await h.client.get(path)
                assert resp.status == 200, path
                assert resp.headers["X-Frame-Options"] == "DENY", path
                assert "frame-ancestors 'none'" in resp.headers["Content-Security-Policy"], path
    run(go())


def test_arm_passes_a_warning_through():
    async def go():
        async with Harness() as h:
            await h.connect()
            h.service.arm = lambda axis: {"warning": f"{axis} is noisy"}
            assert (await h.post("/api/axes/Z/arm"))["warning"] == "Z is noisy"
            h.service.arm = lambda axis: None
            assert "warning" not in await h.post("/api/axes/Z/arm")
    run(go())
