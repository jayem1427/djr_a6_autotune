"""Fixtures for the service tests: a AutotuneService on an instant FakeBus.

The helpers live in ``service_harness.py`` (a unique module name, so it cannot
collide with another test folder's conftest when several folders run in one
pytest call).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable, List

import pytest

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from djr_a6_autotune import service as service_mod  # noqa: E402
from djr_a6_autotune.contracts import MachineSetup  # noqa: E402

from service_harness import Harness, two_axis_setup  # noqa: E402,F401


@pytest.fixture(autouse=True)
def no_linuxcnc(monkeypatch: pytest.MonkeyPatch) -> None:
    """The machine running the tests may well have LinuxCNC on it."""
    monkeypatch.setattr(service_mod, "linuxcnc_conflicts", lambda *a, **k: [])
    monkeypatch.delenv("DJR_A6_AUTOTUNE_HOME", raising=False)


@pytest.fixture
def harness(tmp_path: Any) -> Callable[..., Harness]:
    made: List[Harness] = []

    def make(setup: MachineSetup = None, **bus_kw: Any) -> Harness:
        h = Harness(str(tmp_path / "home"), setup or two_axis_setup(), **bus_kw)
        made.append(h)
        return h

    yield make
    for h in made:
        h.svc.close()
