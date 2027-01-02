"""Shared interfaces between the DJR A6 Autotune layers.

Three seams, each owned by a different part of the code base:

    UI (web/)  --HTTP+WS-->  server/  --Python-->  Service   (service.py)
    Service / engine          --Python-->  MotionBus          (bus/rt.py, C core)

Everything here is plain dataclasses and typing.Protocol so each layer can be
built and tested against fakes. Units:
  * The MotionBus speaks raw drive units: encoder counts, counts/s, drive
    torque units (0.1 % rated for CiA402 0x6077), statusword bits.
  * The Service and everything above it speak axis units (mm or deg) and
    percent of rated torque. Conversion lives in drives/ + service.py.

Do not change a signature here without updating every implementation and
ARCHITECTURE.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Literal, Optional, Protocol, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Bus level (raw drive units)
# ---------------------------------------------------------------------------


@dataclass
class NetInterface:
    name: str  # what open() takes: "eth0", "\\Device\\NPF_{...}", or "sim://a6x4"
    description: str
    mac: str = ""
    is_sim: bool = False


@dataclass
class SlaveInfo:
    position: int  # 0-based position on the bus
    name: str  # from SII
    vendor_id: int
    product_code: int
    revision: int
    serial: int
    has_dc: bool
    state: str  # "INIT" | "PREOP" | "SAFEOP" | "OP" | "BOOT" | "?"
    profile_id: str = ""  # filled by drives.registry.match(): "a6ec", "generic-cia402", "" (not a drive)
    has_coe: bool = True  # has a CoE mailbox; couplers and plain I/O terminals have none
    device_type: int = 0  # 0x1000 device type, 0 = not read; low 16 bits 402 = CiA402 drive
    out_bits: int = 0  # I/O modules: size of the output image in bits
    in_bits: int = 0

    @property
    def is_drive(self) -> bool:
        """A servo drive this app may configure (issue #31).

        Couplers and I/O terminals (Beckhoff EK1100, EL2004 ...) often sit on
        the same bus ahead of the drives. A module without a CoE mailbox is
        never a drive; one whose 0x1000 device type answered with a profile
        other than 402 is not one either. An unanswered 0x1000 keeps the
        benefit of the doubt (some drives answer slowly in PREOP)."""
        if not self.has_coe:
            return False
        return self.device_type == 0 or (self.device_type & 0xFFFF) == 402


@dataclass
class PdoEntry:
    index: int
    subindex: int
    bits: int
    role: str = ""  # see PDO_ROLES; "" = mapped but unused by the core


# Roles the core understands. Rx = master -> drive, Tx = drive -> master.
PDO_ROLES_RX = ("controlword", "target_position", "modes_of_operation", "torque_offset")
PDO_ROLES_TX = (
    "statusword",
    "position_actual",
    "velocity_actual",
    "torque_actual",
    "following_error",
    "digital_inputs",
    "modes_display",
)


@dataclass
class LimitInput:
    """A digital input that means 'end of travel'."""

    bit: int  # bit number inside the digital_inputs PDO word
    active_high: bool = True
    # The end this switch is at. In a setup: an end of the AXIS, as the pages
    # show it ("neg" = where a negative jog goes), also for the second drive of
    # a ganged axis. On a MotionBus: the direction of that drive's own COUNTS,
    # which is the other way round when the drive runs reversed.
    # service.drive_limit_inputs() converts.
    side: Literal["neg", "pos", "both"] = "both"
    label: str = ""
    # Bus position of the drive whose digital inputs carry this switch.
    # None = the axis' own drive. Machines often wire a limit switch to
    # whichever drive has a free input.
    source_slave: Optional[int] = None
    # Setup only: the way the drive's counts ran along the axis (1, or -1 on a
    # reversed drive) when ``side`` was set. None: not said (a file, page or
    # script of 0.3.0rc3 or older). 0: the end is not certain, and the switch
    # stops both ways until it is set. See service.settle_sides().
    side_dir: Optional[int] = None


@dataclass
class SlaveConfig:
    """What the core needs to run one drive in CSP."""

    position: int
    rx_pdos: List[PdoEntry]  # mapped into 0x1600 (core writes 0x1C12/0x1600)
    tx_pdos: List[PdoEntry]  # mapped into 0x1A00 (core writes 0x1C13/0x1A00)
    startup_sdos: List[Tuple[int, int, int, bytes]] = field(default_factory=list)
    # (index, sub, unused, raw little-endian bytes) written in PREOP. Never loop gains.
    dc_sync0_shift_ns: int = 300_000
    limit_inputs: List[LimitInput] = field(default_factory=list)
    soft_min_counts: Optional[float] = None
    soft_max_counts: Optional[float] = None
    max_step_counts: float = 0.0  # max |cmd change| per cycle; 0 = no check
    ferr_trip_counts: float = 0.0  # host-side following error trip; 0 = off
    # Holding brake released by an I/O module output (issue #31): (bus
    # position of the module, output bit). On only while the drive is enabled.
    brake_output: Optional[Tuple[int, int]] = None
    brake_release_ms: int = 0  # 0 = core default (200 ms)
    brake_engage_ms: int = 0  # 0 = core default (200 ms)


# A stop or abort reason that starts with this word means the axis stopped
# moving while the command went on (a hard stop, a crash, a jammed axis). It
# is never a tuning result: nothing may retry the move.
OBSTRUCTION_WORD = "obstruction"


def is_obstruction(reason: object) -> bool:
    return str(reason or "").strip().lower().startswith(OBSTRUCTION_WORD)


@dataclass
class AxisSnapshot:
    position: int
    enabled: bool
    fault: bool
    statusword: int
    cmd_counts: float
    pos_counts: int
    vel_counts_s: float
    torque_raw: int  # 0x6077, 0.1 % rated
    ferr_counts: int
    di_word: int
    limit_active: Dict[str, bool]  # {"neg": bool, "pos": bool}, in this drive's counts
    busy: bool  # trajectory playing / stopping
    last_error: str = ""


@dataclass
class BusSnapshot:
    open: bool
    in_op: bool
    sim: bool
    cycle_us: int
    cycle_count: int
    wkc_ok: bool
    jitter_us_max: float
    jitter_us_rms: float
    stop_latched: bool  # core stopped everything; clear_stop() to continue
    stop_reason: str
    axes: List[AxisSnapshot]


@dataclass
class Capture:
    """One row per bus cycle, all configured slaves, same time base."""

    t: np.ndarray  # seconds from capture start
    cmd: Dict[int, np.ndarray]  # by slave position, counts (float)
    pos: Dict[int, np.ndarray]
    vel: Dict[int, np.ndarray]  # counts/s
    torque: Dict[int, np.ndarray]  # raw 0.1 %
    ferr: Dict[int, np.ndarray]  # counts (drive 0x60F4 if mapped, else cmd - pos)
    di: Dict[int, np.ndarray]
    aborted: bool = False
    abort_reason: str = ""


class PlayHandle(Protocol):
    def done(self) -> bool: ...
    def wait(self, timeout: Optional[float] = None) -> Capture: ...
    def abort(self, reason: str = "user") -> None: ...  # controlled decel, then hold


class MotionBus(Protocol):
    """Owns the EtherCAT master and a real-time cyclic thread.

    The real-time side does: CiA402 state machine, CSP target playback,
    soft-limit / max-step / limit-input / following-error / WKC checks,
    a host heartbeat watchdog, and lossless capture. On any trip it stops
    playback with a controlled ramp (or holds position if no motion), latches
    stop_reason, and refuses new motion until clear_stop().
    """

    def list_interfaces(self) -> List[NetInterface]: ...
    def scan(self, ifname: str) -> List[SlaveInfo]: ...
    def open(self, ifname: str, slaves: Sequence[SlaveConfig], cycle_us: int = 1000) -> None: ...
    def close(self) -> None: ...  # disables drives first
    def snapshot(self) -> BusSnapshot: ...

    def sdo_read(self, slave: int, index: int, sub: int, size: int) -> bytes: ...
    def sdo_write(self, slave: int, index: int, sub: int, data: bytes) -> None: ...

    def enable(self, slave: int) -> None: ...  # blocks until operation enabled or raises
    def disable(self, slave: int) -> None: ...
    def fault_reset(self, slave: int) -> None: ...
    def stop_all(self, reason: str = "user") -> None: ...  # latches
    def clear_stop(self) -> None: ...

    def set_soft_limits(self, slave: int, min_counts: Optional[float], max_counts: Optional[float]) -> None: ...
    def set_limit_inputs(self, slave: int, inputs: Sequence[LimitInput]) -> None: ...
    def set_ferr_trip(self, slave: int, counts: float) -> None: ...

    def play(
        self,
        trajectories: Dict[int, np.ndarray],
        pre_s: float = 0.1,
        post_s: float = 0.3,
        capture_slaves: Optional[Sequence[int]] = None,
    ) -> PlayHandle:
        """Play per-cycle absolute position targets (counts) on several drives,
        all starting on the same cycle. Each array's first sample must be within
        1 count of that drive's current command. Captures every cycle from
        pre_s before the first sample to post_s after the last."""
        ...

    def capture(self, seconds: float, slaves: Optional[Sequence[int]] = None) -> Capture: ...
    def heartbeat(self) -> None: ...  # call >= 5 Hz while drives are enabled


# ---------------------------------------------------------------------------
# Service level (axis units) - what the HTTP server calls
# ---------------------------------------------------------------------------


@dataclass
class Follower:
    """The second drive of a ganged axis (a gantry with a motor on each side).

    It gets the same target as the axis' own drive, times ``direction``
    relative to it (mirrored motors: -1). Its limit inputs are on its own
    drive unless ``source_slave`` says otherwise, with sides in that drive's
    counts, the same convention as the axis' own inputs.
    """

    slave: int
    direction: int = 1  # +1 or -1, relative to the axis' own drive
    limit_inputs: List[LimitInput] = field(default_factory=list)


@dataclass
class BusDevice:
    """One device on the bus as the last good connect found it (rc2 review of
    issue #31). Axes are tied to bus positions: a terminal taken out of the
    chain moves every drive behind it one position down, and the Z axis would
    then drive another motor. Each connect compares the bus with this record."""

    position: int
    name: str
    vendor_id: int = 0
    product_code: int = 0
    serial: int = 0  # 0 = the device reports none


@dataclass
class IoOutput:
    """One output bit of an I/O module on the bus (a Beckhoff EL2004 channel,
    issue #31). ``position`` is the module's bus position, ``bit`` the output
    channel counted from 0."""

    position: int
    bit: int
    label: str = ""


@dataclass
class AxisSetup:
    name: str  # "X", "Y", "Z", "A", ... unique
    slave: int
    unit: Literal["mm", "deg"] = "mm"
    counts_per_unit: float = 13107.2
    direction: int = 1  # +1 or -1
    # Travel the app may use, relative to the position where the axis was
    # when the session was armed (no homing needed). Both >= 0.
    travel_neg: float = 10.0
    travel_pos: float = 10.0
    max_vel: float = 100.0  # unit/s
    max_accel: float = 2000.0  # unit/s^2
    max_jerk: float = 50000.0  # unit/s^3
    vertical: bool = False  # gravity-loaded (Z): only positive-first moves, gravity-aware rest stats
    limit_inputs: List[LimitInput] = field(default_factory=list)
    ferr_trip: float = 0.5  # unit; host trip, in addition to the drive's 0x6065
    stimulus: Dict[str, float] = field(default_factory=dict)  # stroke, feed, cycles overrides
    # Motor datasheet, for measuring the load inertia (engine/serval.py); 0 = unknown
    motor_rated_torque_nm: float = 0.0
    motor_rotor_inertia_kgm2: float = 0.0
    # Ganged axis: a second drive on the same axis (at most one). Empty for a
    # normal axis. The two sides may drift apart by at most racking_limit
    # (axis units) before the core stops both.
    followers: List[Follower] = field(default_factory=list)
    racking_limit: float = 0.2
    # Last on purpose: some callers build AxisSetup positionally.
    # A vertical axis with a holding brake: STOP switches it off like the
    # others and the brake holds it (issue #26). Without it, STOP leaves a
    # vertical axis powered and holding. Ignored on a non-vertical axis.
    brake: bool = False
    # A holding brake released by an output of an I/O module, not by the
    # drive (issue #31). The core opens it once the drive holds position
    # and closes it, waiting brake_engage_ms, before the drive switches off.
    # Implies ``brake``. 0 ms = 200 ms.
    brake_output: Optional[IoOutput] = None
    brake_release_ms: int = 0
    brake_engage_ms: int = 0


# How far a jog may take an axis from its zero, per unit (mm, deg). Separate
# from the tuning window; see service.py "Jog range".
JOG_RANGE = {"mm": 500.0, "deg": 720.0}


@dataclass
class MachineSetup:
    name: str = "Untitled machine"
    interface: str = ""
    cycle_us: int = 1000
    axes: List[AxisSetup] = field(default_factory=list)
    source: str = ""  # "manual" | path of an imported LinuxCNC INI
    # Outputs of I/O modules that switch on the drives' power (a contactor,
    # issue #31). The core switches them on before it looks for drives and
    # off when the bus closes. Empty: the drives are powered on their own.
    power_outputs: List[IoOutput] = field(default_factory=list)
    # The bus as the last good connect found it. Written by the service only:
    # a client cannot set it (see Service.connect, accept_bus_layout).
    bus_layout: List[BusDevice] = field(default_factory=list)


@dataclass
class TuneRequest:
    axes: List[str]
    mode: Literal["sequential", "simultaneous", "interpolation"] = "sequential"
    dry_run: bool = False
    # OneClickConfig overrides. The speed gain ceiling is options
    # ["speed_gain_max_hz"] (default 120 Hz); the position gain and torque
    # filter ceilings follow it (engine/config.py follow_ceiling).
    options: Dict[str, Any] = field(default_factory=dict)
    parent_run: str = ""  # the run whose feedback marks gave this run its limits (feedback.py)
    proposed_by: str = ""  # "cli" or "mcp" when the run was started from a proposal; set by the server only


Event = Dict[str, Any]  # {"type": "...", ...}; see ARCHITECTURE.md "Events"


class Service(Protocol):
    def subscribe(self, cb: Callable[[Event], None]) -> Callable[[], None]: ...

    # bus
    def interfaces(self) -> List[Dict[str, Any]]: ...
    def scan(self, interface: str) -> List[Dict[str, Any]]: ...
    def connect(self, setup: MachineSetup, accept_bus_layout: Any = False) -> None: ...
    def disconnect(self) -> None: ...
    def status(self) -> Dict[str, Any]: ...  # same shape as the "state" event

    # setup
    def get_setup(self) -> MachineSetup: ...
    def put_setup(self, setup: MachineSetup) -> List[str]: ...  # returns validation warnings
    def import_linuxcnc(self, ini_path: str) -> MachineSetup: ...

    # manual control
    def arm(self, axis: str) -> None: ...  # enable + record session origin for travel window
    def disarm(self, axis: str) -> None: ...
    def jog(self, axis: str, distance: float, speed: Optional[float] = None) -> None: ...
    def stop_jog(self, axis: str) -> None: ...
    def stop(self, source: str = "") -> None: ...  # source: where it came from, for the log (runlog.STOP_SOURCES)
    def clear_stop(self) -> None: ...  # clear_latch() then reset_after_clear()
    def clear_latch(self) -> None: ...  # the stop latch only, quick
    def reset_after_clear(self) -> None: ...  # resets drives in alarm that are off, unless busy
    def reset_faults(self) -> None: ...  # reset drives in alarm that are off

    # drive parameters
    def read_params(self, axis: str) -> Dict[str, Any]: ...  # {"params": {...}, "schema": [...]}
    def write_params(self, axis: str, values: Dict[str, float]) -> Dict[str, Any]: ...
    def list_backups(self, axis: str) -> List[Dict[str, Any]]: ...
    def restore_backup(self, axis: str, backup_id: str) -> Dict[str, Any]: ...
    def rigidity_readout(self, axis: str) -> Dict[str, Any]: ...  # see rigidity.py; no motion

    # tuning
    def start_tune(self, req: TuneRequest) -> str: ...  # run id
    def cancel_tune(self) -> None: ...
    def list_runs(self) -> List[Dict[str, Any]]: ...
    def get_run(self, run_id: str) -> Dict[str, Any]: ...
    def test_move(self, axes: List[str]) -> Dict[str, Any]: ...  # one stimulus + metrics + traces
