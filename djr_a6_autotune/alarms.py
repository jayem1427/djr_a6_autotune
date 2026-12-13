"""Drive alarms: the faults the drives report, with their codes.

The core latches a stop for a fault only while something is on or moving
(issue #12). A fault on a drive that is off is shown instead: which drive, its
0x603F code in plain words, and the drive's own code when the profile has one.
The codes are read over SDO on a thread of their own (at most one per drive),
so the status loop never waits on the mailbox.

An A6 reports a sync alarm (0x8700) for about 0.2 s while a bus starts and
clears it by itself. Faults younger than ``SHOW_AFTER_S`` are kept out of the
status and the log, unless they latched a stop.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from .contracts import BusSnapshot
from .drives.base import DriveProfile, FaultCode

SHOW_AFTER_S = 0.5
READ_DELAY_S = 0.3  # wait this long before reading the codes of a fault that is not a stop


def fault_words(codes: Optional[FaultCode]) -> str:
    """A fault in a few words: "EtherCAT sync lost (code 0x8700, A6 code 0x0C11)"."""
    if codes is None or codes.code is None:
        return "fault code unreadable, see the drive's display"
    text = f"{codes.name or 'unknown fault'} (code 0x{codes.code:04X}"
    if codes.vendor_code:
        text += f", {codes.vendor_label} 0x{codes.vendor_code:04X}"
    return text + ")"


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
    gen: int  # the DriveAlarms generation it belongs to
    bus: Any = None  # the bus it was seen on: its codes are read there
    stop: bool = False  # this fault latched the stop (until that stop goes)
    was_stop: bool = False  # it ever latched a stop: its code is logged even if it cleared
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
        return f"Drive {self.slave} ({self.label}) is in alarm: {fault_words(self.codes)}."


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
        self._gen = 0  # bumped by clear(): reads from before are dropped
        self._live: Dict[int, _Alarm] = {}
        self._stop_alarm: Optional[_Alarm] = None  # kept after the fault clears, until the stop is cleared
        self._culprit: Optional[int] = None  # the stop's drive, as last seen
        self._readers: Set[int] = set()  # drives with a reader thread running
        self._wanted: Dict[int, _Alarm] = {}  # newest alarm waiting for its codes, by drive

    def clear(self) -> None:
        """Forget everything (connect, disconnect). Reads in flight are dropped."""
        with self._lock:
            self._gen += 1
            self._live.clear()
            self._wanted.clear()
            self._stop_alarm = None
            self._culprit = None

    def update(self, bus: Any, snap: BusSnapshot, slaves: Dict[int, Tuple[str, DriveProfile]]) -> None:
        """Call with every status snapshot. slaves: position -> (label, profile)."""
        now = self._clock()
        by_slave = {a.position: a for a in snap.axes}
        culprit = stop_slave(snap)
        start: List[int] = []
        log: List[Tuple[str, str]] = []
        with self._lock:
            new_stop = culprit is not None and culprit != self._culprit
            if culprit != self._culprit:
                # The stop that alarm caused is gone (cleared, or another one):
                # it no longer explains anything.
                for old in self._live.values():
                    old.stop = False
                self._stop_alarm = None
            self._culprit = culprit
            for slave, (label, profile) in slaves.items():
                a = by_slave.get(slave)
                if a is None:
                    continue
                e = self._live.get(slave)
                if a.fault and e is None:
                    e = _Alarm(slave, label, profile, now, self._gen, bus)
                    self._live[slave] = e
                    self._want(e, start)
                elif not a.fault and e is not None:
                    del self._live[slave]
                    e.cleared = True
                    if e.shown and not e.reset_by_app:
                        log.append(("info", f"Drive {slave} ({e.label}): the alarm cleared by itself."))
                if new_stop and slave == culprit:
                    # Only the fault seen when the stop first shows is its cause.
                    if e is None:
                        # It latched the stop and cleared before this loop saw
                        # it: 0x603F still holds the code, so read it anyway.
                        e = _Alarm(slave, label, profile, now, self._gen, bus, cleared=True)
                        self._want(e, start)
                    e.stop = e.was_stop = e.shown = True
                    self._stop_alarm = e
                if e is None or e.cleared:
                    continue
                if not e.shown and (e.stop or now - e.since >= self._show_after):
                    e.shown = True
                if e.shown and e.read_done and not e.logged:
                    e.logged = True
                    log.append(("warn", e.sentence()))
        for slave in start:
            try:
                threading.Thread(
                    target=self._reader, args=(slave,), name=f"alarm-read-{slave}", daemon=True
                ).start()
            except RuntimeError:  # no thread to be had: the codes stay unread, the alarm still shows
                with self._lock:
                    self._readers.discard(slave)
        for level, text in log:
            self._log(level, text)

    def _want(self, e: _Alarm, start: List[int]) -> None:
        """Queue e for a code read (lock held); start a reader unless one runs."""
        self._wanted[e.slave] = e
        if e.slave not in self._readers:
            self._readers.add(e.slave)
            start.append(e.slave)

    def _reader(self, slave: int) -> None:
        """One per drive: reads the codes of the newest alarm waiting, until none is."""
        while True:
            with self._lock:
                e = self._wanted.pop(slave, None)
                if e is None:
                    self._readers.discard(slave)
                    return
            deadline = e.since + self._read_delay
            while not e.stop and not e.cleared and self._clock() < deadline:
                time.sleep(0.02)
            if e.cleared and not e.stop:
                continue  # the start-up blip: gone before anyone saw it
            with self._lock:
                stale = e.gen != self._gen
            if stale:
                continue  # disconnected or reconnected meanwhile
            codes = e.profile.read_fault(e.bus, slave)
            with self._lock:
                if e.gen != self._gen:
                    continue
                e.codes = codes
                e.read_done = True
                # an alarm that cleared already is not news, unless it caused the stop
                ready = e.shown and not e.logged and (e.was_stop or not e.cleared)
                if ready:
                    e.logged = True
            if ready:
                self._log("warn", e.sentence())

    def mark_reset(self, slave: int, value: bool = True) -> None:
        """The app is resetting this drive, so its clearing is not "by itself".
        Call again with value=False when the reset failed."""
        with self._lock:
            e = self._live.get(slave)
            if e is not None:
                e.reset_by_app = value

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

    def readers(self) -> int:
        """Reader threads running (tests)."""
        with self._lock:
            return len(self._readers)
