"""Helpers for the service tests: a AutotuneService on an instant FakeBus.

A unique module name (not ``conftest``), so a test can import from it even
when pytest is given several test folders at once and another folder's
conftest is the one loaded under that name.
"""

from __future__ import annotations

from typing import Any, Dict, List

from djr_a6_autotune.bus.fake import FakeBus
from djr_a6_autotune.contracts import AxisSetup, MachineSetup
from djr_a6_autotune.service import AutotuneService


class Harness:
    """A service, the FakeBus behind it, and every event it emitted."""

    def __init__(self, home: str, setup: MachineSetup, **bus_kw: Any) -> None:
        self.bus = FakeBus(**bus_kw)
        self.events: List[Dict[str, Any]] = []
        self.svc = AutotuneService(
            bus_factory=lambda: self.bus,
            home=home,
            engine_overrides={"settle_hold_s": 0.0},
            disable_settle_s=0.0,
        )
        self.svc.subscribe(self.events.append)
        self.setup = setup

    def connect(self) -> "Harness":
        self.svc.connect(self.setup)
        return self

    def of(self, kind: str) -> List[Dict[str, Any]]:
        return [e for e in list(self.events) if e.get("type") == kind]

    def axis(self, name: str) -> Dict[str, Any]:
        return next(a for a in self.svc.status()["axes"] if a["name"] == name)


def two_axis_setup() -> MachineSetup:
    return MachineSetup(
        name="test rig",
        interface="sim://a6x4",
        cycle_us=1000,
        axes=[AxisSetup("X", 0), AxisSetup("Y", 1)],
        source="manual",
    )
