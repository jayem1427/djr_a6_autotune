"""Drive alarms: the faults the drives report, with their codes.

The core latches a stop for a fault only while something is on or moving
(issue #12). A fault on a drive that is off is shown instead: which drive, its
0x603F code in plain words, and the drive's own code when the profile has one.
The codes are read over SDO on a thread of their own, so the status loop never
waits on the mailbox.

An A6 reports a sync alarm (0x8700) for about 0.2 s while a bus starts and
clears it by itself. Faults younger than ``SHOW_AFTER_S`` are kept out of the
status and the log, unless they latched a stop.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from .contracts import BusSnapshot
from .drives.base import DriveProfile, FaultCode

SHOW_AFTER_S = 0.5
READ_DELAY_S = 0.3  # wait this long before reading the codes of a fault that is not a stop


def stop_slave(snap: BusSnapshot) -> Optional[int]:
    """The drive whose fault latched the stop, or None."""
    if not snap.stop_latched:
        return None
    prefix = "drive fault slave "
    reason = snap.stop_reason or ""
    if not reason.startswith(prefix):
        return None
    digits = ""
    for ch in reason[len(prefix):]:
        if not ch.isdigit():
            break
        digits += ch
    return int(digits) if digits else None


@dataclass
class _Alarm:
    slave: int
    label: str  # "axis X" or "axis X, second drive"
    profile: DriveProfile
    since: float
    stop: bool = False  # this fault latched the stop
    codes: Optional[FaultCode] = None
    read_done: bool = False
    shown: bool = False
    logged: bool = False
    reset_by_app: bool = False
    cleared: bool = False

    def as_dict(self, now: float) -> Dict[str, Any]:
        codes = self.codes.as_dict() if self.codes else FaultCode(None).as_dict()
        return {
            "slave": self.slave,
            "label": self.label,
            "age_s": round(now - self.since, 2),
            "stop": self.stop,
            "active": not self.cleared,
            "read": self.read_done,
            **codes,
        }

    def sentence(self) -> str:
        what = f"Drive {self.slave} ({self.label})"
        c = self.codes
        if c is None or c.code is None:
            return f"{what} is in alarm. Its fault code could not be read: see the drive's display."
        text = f"{what} is in alarm: {c.name or 'unknown fault'} (code 0x{c.code:04X}"
        if c.vendor_code:
            text += f", drive code 0x{c.vendor_code:04X}"
        return text + ")."


class DriveAlarms:
    """Tracks drive faults across status updates. Thread safe."""

    def __init__(
        self,
        log: Callable[[str, str], None],
        clock: Callable[[], float] = time.monotonic,
        show_after_s: float = SHOW_AFTER_S,
        read_delay_s: float = READ_DELAY_S,
    ) -> None:
        self._log = log
        self._clock = clock
        self._show_after = show_after_s
        self._read_delay = read_delay_s
        self._lock = threading.Lock()
        self._live: Dict[int, _Alarm] = {}
        self._stop_alarm: Optional[_Alarm] = None  # kept after the fault clears, until the stop is cleared

    def clear(self) -> None:
        with self._lock:
            self._live.clear()
            self._stop_alarm = None

    def update(self, bus: Any, snap: BusSnapshot, slaves: Dict[int, Tuple[str, DriveProfile]]) -> None:
        """Call with every status snapshot. slaves: position -> (label, profile)."""
        now = self._clock()
        by_slave = {a.position: a for a in snap.axes}
        culprit = stop_slave(snap)
        start: List[_Alarm] = []
        log: List[Tuple[str, str]] = []
        with self._lock:
            for slave, (label, profile) in slaves.items():
                a = by_slave.get(slave)
                if a is None:
                    continue
                e = self._live.get(slave)
                if a.fault and e is None:
                    e = _Alarm(slave, label, profile, now)
                    self._live[slave] = e
                    start.append(e)
                elif not a.fault and e is not None:
                    del self._live[slave]
                    e.cleared = True
                    if e.shown and not e.reset_by_app:
                        log.append(("info", f"Drive {slave} ({e.label}): the alarm cleared by itself."))
                    continue
                if e is None:
                    continue
                if culprit == slave and not e.stop:
                    e.stop = True
                    self._stop_alarm = e
                if not e.shown and (e.stop or now - e.since >= self._show_after):
                    e.shown = True
                if e.shown and e.read_done and not e.logged:
                    e.logged = True
                    log.append(("warn", e.sentence()))
            if culprit is None:
                self._stop_alarm = None
        for e in start:
            threading.Thread(
                target=self._read, args=(bus, e), name=f"alarm-read-{e.slave}", daemon=True
            ).start()
        for level, text in log:
            self._log(level, text)

    def _read(self, bus: Any, e: _Alarm) -> None:
        deadline = self._clock() + self._read_delay
        while not e.stop and not e.cleared and self._clock() < deadline:
            time.sleep(0.02)
        if e.cleared and not e.stop:
            return  # the start-up blip: gone before anyone saw it
        codes = e.profile.read_fault(bus, e.slave)
        with self._lock:
            e.codes = codes
            e.read_done = True
            ready = e.shown and not e.logged
            if ready:
                e.logged = True
        if ready:
            self._log("warn", e.sentence())

    def mark_reset(self, slave: int) -> None:
        """The app reset this drive: its clearing is not "by itself"."""
        with self._lock:
            e = self._live.get(slave)
            if e is not None:
                e.reset_by_app = True

    def get(self, slave: int) -> Optional[_Alarm]:
        with self._lock:
            return self._live.get(slave)

    def items(self) -> List[Dict[str, Any]]:
        """For the status: alarms old enough to show, and the one behind a
        latched stop even after its fault cleared."""
        now = self._clock()
        with self._lock:
            out = [e.as_dict(now) for e in self._live.values() if e.shown]
            st = self._stop_alarm
            if st is not None and st.cleared:
                out.append(st.as_dict(now))
        out.sort(key=lambda d: d["slave"])
        return out
