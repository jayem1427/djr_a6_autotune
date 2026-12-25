"""Quit leaves the machine safe and lets the app exit (2026-12-24: there was
no way to close the app from the app)."""

from __future__ import annotations

import time

from djr_a6_autotune import cli
from djr_a6_autotune import service as service_mod
from djr_a6_autotune.contracts import TuneRequest


def test_quit_switches_everything_off_and_disconnects(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.svc.arm("Y")
    out = h.svc.quit()
    st = h.svc.status()
    assert st["connected"] is False and st["axes"] == []
    assert out == {"released": False, "bus_error": "", "was_connected": True}


def test_quit_during_a_run_ends_it_first(harness):
    h = harness().connect()
    h.svc.arm("X")
    h.svc.start_tune(TuneRequest(axes=["X"], profile="conservative"))
    for _ in range(400):
        if h.svc.status()["tune"]["running"]:
            break
        time.sleep(0.005)
    time.sleep(0.2)
    h.svc.quit()
    st = h.svc.status()
    assert st["connected"] is False and st["tune"]["running"] is False


def test_quit_when_not_connected_is_fine(harness):
    h = harness()
    assert h.svc.quit()["was_connected"] is False


def test_quit_can_give_the_bus_back_and_never_fails_on_it(harness, monkeypatch):
    h = harness().connect()
    h.svc.arm("X")
    called = []
    monkeypatch.setattr(type(h.svc), "give_bus", lambda self: called.append(1) or {"handover": {}})
    assert h.svc.quit(release_bus=True)["released"] is True and called == [1]

    h2 = harness().connect()

    def boom(self):
        raise service_mod.ServiceError("helper not installed")

    monkeypatch.setattr(type(h2.svc), "give_bus", boom)
    out = h2.svc.quit(release_bus=True)
    assert out["released"] is False and "helper not installed" in out["bus_error"]
    assert h2.svc.status()["connected"] is False


def test_a_second_start_finds_nothing_on_a_free_port():
    assert cli._already_running("127.0.0.1", 1) == ""
