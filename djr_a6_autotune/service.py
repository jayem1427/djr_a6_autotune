"""AutotuneService: the application layer between the HTTP server and a bus.

Implements ``contracts.Service``. Everything here speaks axis units (mm or
deg) and % rated torque; counts stay below (bus, engine.io).

Threads (all daemon, started on first use):

* heartbeat   10 Hz ``bus.heartbeat()`` while connected. If this process
              hangs, the core stops and disables the drives after 500 ms.
* state       ~20 Hz "state" events, plus "limit" and "stop" edge events
* scope       100 Hz sampling, ~10 Hz "scope" batches; also watches limit
              inputs that are wired to another drive (see ``foreign_slave``)
* tune worker one per tuning run

Safety-relevant behaviour, in one place:

* connect refuses a real network card while LinuxCNC / the IgH master is up
* nothing moves unless the axis is armed; arming records the session origin
  and pushes soft limits, limit inputs and the following-error trip to the bus
* every move is checked against the travel window here and again in the core
* every parameter write is preceded by a backup of the full parameter set
* a 0x6065 window left wide by a crashed run is restored at the next connect
"""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import os
import re
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .contracts import (
    JOG_RANGE,
    AxisSetup,
    AxisSnapshot,
    BusSnapshot,
    Event,
    Follower,
    BusDevice,
    IoOutput,
    LimitInput,
    MachineSetup,
    MotionBus,
    SlaveConfig,
    TuneRequest,
)
from .drives import DriveProfile, match_slave
from .drives.base import AXIS_UNIT
from .engine.config import OptionError, config_for_axis, estimate_campaign_seconds, settings_for
from .engine.io import MotionStopped, ReenableError, StandaloneTuneIO, wait_play
from . import fastcapture, feedback
from .alarms import DriveAlarms, fault_words, stop_slave
from .gang_detect import GangDetector
from .engine.journal import jsonable
from .engine.simultaneous import Member, SimultaneousCoordinator
from .engine.tracking import rest_torque_noise
from .engine.trajectory import scurve_move
from .engine.tuner import Measurement, OneClickResult, OneClickTuner
from .runlog import RunLog, contour_line, line, param_ref, stop_source, write_line

SIM_PREFIX = "sim://"
BusFactory = Callable[[], MotionBus]

LINUXCNC_PROCESS_NAMES = ("linuxcnc", "linuxcncsvr", "rtapi_app", "milltask")
IGH_DEVICE = "/dev/EtherCAT0"
# Stop button: how long to wait for every axis to finish its decel ramp
# before the drives are switched off anyway.
STOP_SETTLE_S = 1.0
# Quit: how long to wait for a cancelled run to put the gains back.
QUIT_WAIT_S = 30.0
FAULT_RECHECK_S = 0.3  # after a fault reset: an alarm back within this is reported

# Jog: slow unless a speed is given, and never above this share of the axis maximum.
JOG_DEFAULT_SPEED = 2.0  # axis units per second (mm/s, deg/s)
JOG_MAX_FRACTION = 0.25
# Jog range: how far a jog may take an axis from its zero, in axis units. It is
# separate from (and much wider than) the tuning window, so an axis armed at an
# end stop or at a LinuxCNC home can be walked to a spot with room on both sides
# in one go (issue #13). The app has no homing and does not know where the end
# stops are: hold-to-move, slow speed, limit inputs, the stall detector and STOP
# bound a jog, and this range only keeps a runaway page from going on forever.
# JOG_RANGE lives in contracts.py, shared with the demo service.
# Hold-to-move jog: the move runs to the jog range's end but only while the page
# renews this lease (it sends a keep every ~150 ms while the button is held).
# A missed renewal ramps the axis down: a frozen page cannot keep it moving.
JOG_HOLD_LEASE_S = 0.4
# Check at enable: standstill torque noise (engine/tracking.py rest_torque_noise,
# % of rated torque) above which a drive that was just armed is switched off
# again. The mill's quiet axes read 0.3 to 0.6 %, audible ringing 1.5 to 3 %.
# The scream of far too high gains was never measured: 10 % is a first guess.
ARM_NOISE_LIMIT_PCT = 10.0
ARM_NOISE_WATCH_S = 0.5
LIMIT_ESCAPE_DISTANCE = 5.0  # axis units a creep jog may travel with the switch still active
# Command travel per 20 ms window below which the stall detector does not judge
# an axis (axis units). 0.005 is 0.25 units/s.
STALL_MIN_MOVE = 0.005


def speed_ceiling(req: TuneRequest) -> float:
    """The speed gain ceiling a request runs with, Hz."""
    return float(settings_for(req.options)["speed_gain_max_hz"])


class ServiceError(RuntimeError):
    """A request the service refuses; the message is meant for the user."""


class NotFound(ServiceError, KeyError):
    """Unknown axis, run or backup (the HTTP layer answers 404)."""

    def __str__(self) -> str:  # KeyError would add quotes
        return str(self.args[0]) if self.args else ""


class BadRequest(ServiceError, ValueError):
    """The request itself is wrong (the HTTP layer answers 400)."""


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------


@dataclass
class Paths:
    config_dir: str
    data_dir: str

    @property
    def setup_file(self) -> str:
        return os.path.join(self.config_dir, "setup.json")

    @property
    def runs_dir(self) -> str:
        return os.path.join(self.data_dir, "runs")

    @property
    def backups_dir(self) -> str:
        return os.path.join(self.data_dir, "backups")

    @property
    def state_dir(self) -> str:
        return os.path.join(self.data_dir, "state")


def setup_family(interface: str) -> str:
    """Which saved setup an interface uses. The real machine, the standard
    simulator and the gantry simulator each keep their own, so two drives
    joined in the simulator are never joined on the real machine."""
    if not interface.startswith(SIM_PREFIX):
        return "real"
    if interface.startswith(SIM_PREFIX + "gantry"):
        return "gantry"
    # Drives behind I/O modules (issue #31): other bus positions, drive power.
    return "io" if re.search(r"[?&]io=", interface) else "sim"


def default_paths(home: Optional[str] = None, sim: bool = False) -> Paths:
    """Where DJR A6 Autotune keeps its files.

    ``DJR_A6_AUTOTUNE_HOME`` (or ``home``) puts everything under one folder (tests,
    portable installs). Otherwise Linux uses ``~/.config/djr_a6_autotune`` and
    ``~/.local/share/djr_a6_autotune`` (XDG variables respected), Windows
    ``%APPDATA%\\djr_a6_autotune``.
    """
    root = home or os.environ.get("DJR_A6_AUTOTUNE_HOME")
    if root:
        paths = Paths(os.path.join(root, "config"), os.path.join(root, "data"))
    elif sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        root = os.path.join(base, "djr_a6_autotune")
        paths = Paths(root, root)
    else:
        user = os.path.expanduser("~")
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(user, ".config")
        data = os.environ.get("XDG_DATA_HOME") or os.path.join(user, ".local", "share")
        paths = Paths(os.path.join(config, "djr_a6_autotune"), os.path.join(data, "djr_a6_autotune"))
    if sim:
        # Simulator sessions keep their own setup, runs and backups so trying
        # the app never overwrites a real machine's files.
        paths = Paths(os.path.join(paths.config_dir, "sim"), os.path.join(paths.data_dir, "sim"))
    return paths


def default_sim_setup(interface: str = "sim://a6x4") -> MachineSetup:
    """Four simulated axes, laid out like the Lemontart mill."""
    return MachineSetup(
        name="Simulated machine",
        interface=interface,
        cycle_us=1000,
        axes=[
            AxisSetup("X", 0),
            AxisSetup("Y", 1),
            AxisSetup("Z", 2, vertical=True),
            AxisSetup("A", 3, unit="deg", counts_per_unit=364.088888889,
                      travel_neg=45.0, travel_pos=45.0, max_vel=360.0, max_accel=1200.0,
                      max_jerk=30000.0, ferr_trip=5.0),
        ],
        source="manual",
    )


# ---------------------------------------------------------------------------
# Setup (de)serialisation and validation
# ---------------------------------------------------------------------------


def setup_to_dict(setup: MachineSetup) -> Dict[str, Any]:
    return asdict(setup)


def _pick(cls: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    names = {f.name for f in dataclasses.fields(cls)}
    return {k: v for k, v in data.items() if k in names}


def setup_from_dict(data: Dict[str, Any]) -> MachineSetup:
    """Tolerant loader: unknown keys are dropped, missing ones get defaults."""
    axes = []
    for raw in data.get("axes") or []:
        fields_ = _pick(AxisSetup, raw)
        fields_["limit_inputs"] = [
            LimitInput(**_pick(LimitInput, li)) for li in raw.get("limit_inputs") or []
        ]
        fields_["stimulus"] = dict(raw.get("stimulus") or {})
        fields_["followers"] = [
            Follower(**{
                **_pick(Follower, f),
                "limit_inputs": [LimitInput(**_pick(LimitInput, li)) for li in f.get("limit_inputs") or []],
            })
            for f in raw.get("followers") or []
        ]
        brake = raw.get("brake_output")
        fields_["brake_output"] = _io_output(brake) if brake else None
        if "brake" in fields_:
            fields_["brake"] = fields_["brake"] in (True, 1, "true")
        for key in ("brake_release_ms", "brake_engage_ms"):
            v = fields_.get(key)
            fields_[key] = int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else 0
        axes.append(AxisSetup(**fields_))
    top = _pick(MachineSetup, data)
    top["axes"] = axes
    top["power_outputs"] = [_io_output(o) for o in data.get("power_outputs") or []]
    raw_layout = data.get("bus_layout")
    layout = [d for d in (_bus_device(x) for x in raw_layout)] if isinstance(raw_layout, list) else []
    good = [d for d in layout if d is not None]
    if raw_layout and not good:
        # Damaged beyond reading: a record that matches no bus, so the next
        # connect has to be accepted rather than pass unchecked.
        good = [BusDevice(-1, "unreadable record")]
    top["bus_layout"] = good
    return MachineSetup(**top)


def _io_output(raw: Any) -> IoOutput:
    """An I/O module output from {"position", "bit", "label"} or [position, bit]."""
    if isinstance(raw, IoOutput):
        return raw
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        raw = {"position": raw[0], "bit": raw[1]}
    if not isinstance(raw, dict):
        raise BadRequest("an I/O output is {\"position\": N, \"bit\": N}")
    pos, bit = raw.get("position"), raw.get("bit")

    def whole(v: Any) -> bool:
        return isinstance(v, int) and not isinstance(v, bool) or (isinstance(v, float) and v.is_integer())

    if not (whole(pos) and whole(bit)):
        raise BadRequest("an I/O output needs a whole-number position and bit")
    return IoOutput(int(pos), int(bit), str(raw.get("label") or ""))


def keep_io_outputs(new: MachineSetup, old: MachineSetup) -> List[str]:
    """Carry drive power outputs and brake outputs (by drive) from ``old``
    into ``new`` where ``new`` has none: a LinuxCNC INI knows nothing of I/O
    module outputs (issue #31). Returns one note per thing kept."""
    notes = []
    if not new.power_outputs and old.power_outputs:
        new.power_outputs = list(old.power_outputs)
        notes.append("drive power outputs kept: " + ", ".join(f"{o.position}.{o.bit}" for o in old.power_outputs))
    by_slave = {a.slave: a for a in old.axes if a.brake_output is not None}
    for a in new.axes:
        o = by_slave.get(a.slave)
        if o is not None and a.brake_output is None:
            a.brake_output, a.brake_release_ms, a.brake_engage_ms = o.brake_output, o.brake_release_ms, o.brake_engage_ms
            notes.append(f"axis {a.name}: brake output {o.brake_output.position}.{o.brake_output.bit} kept")
    return notes


def has_brake(axis: AxisSetup) -> bool:
    """STOP may switch this axis off: a brake holds it (drive's or an I/O output)."""
    return bool(axis.brake or axis.brake_output is not None)


def _brake_sig(a: AxisSetup) -> Any:
    b = a.brake_output
    return (a.name, (b.position, b.bit) if b else None, int(a.brake_release_ms or 0), int(a.brake_engage_ms or 0))


def _switch_sig(a: AxisSetup) -> Any:
    def switches(inputs: Sequence[LimitInput]) -> Any:
        return [(li.bit, li.active_high, li.side, li.label, li.source_slave,
                 None if li.side == "both" else 1 if li.side_dir is None else li.side_dir) for li in inputs]
    return (a.name, a.slave, switches(a.limit_inputs), [(f.slave, f.direction, switches(f.limit_inputs)) for f in a.followers])


def power_pairs(setup: MachineSetup) -> List[Tuple[int, int]]:
    return [(int(o.position), int(o.bit)) for o in setup.power_outputs]


class BusLayoutChanged(ServiceError):
    """The bus is not laid out as at the last good connect (rc2 review of #31).
    The HTTP layer answers 409 with code "bus_layout_changed", the changes and
    a token: accepting sends the token back, so only the layout that was shown
    is accepted (a bus changed again in between is refused again)."""

    code = "bus_layout_changed"

    def __init__(self, changes: Sequence[str], token: str, before_power: bool = False) -> None:
        self.changes = list(changes)
        self.token = token
        head = ("bus layout changed since the last connect, drive power outputs not switched on: "
                if before_power else "bus layout changed since the last connect: ")
        super().__init__(head + "; ".join(self.changes)
                         + ". Axes follow bus positions: check each axis against this layout, then connect with it.")

    @property
    def extra(self) -> Dict[str, Any]:
        return {"changes": self.changes, "layout_token": self.token}


def _layout_hash(devices: Sequence[BusDevice]) -> str:
    import hashlib  # noqa: PLC0415

    raw = json.dumps([asdict(d) for d in devices], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _accepts(accept: Any, part: int, devices: Sequence[BusDevice]) -> bool:
    """``accept`` is True (a direct caller that checked) or a token
    "<modules hash>.<bus hash>"; ``part`` 0 checks the first, 1 the second."""
    if accept is True:
        return True
    if not isinstance(accept, str):
        return False
    parts = accept.split(".")
    return len(parts) == 2 and parts[part] != "" and parts[part] == _layout_hash(devices)


def bus_layout_of(infos: Sequence[Any]) -> List[BusDevice]:
    """The bus as a scan found it: [(SlaveInfo, profile)] or [SlaveInfo]."""
    out = []
    for item in infos:
        info = item[0] if isinstance(item, tuple) else item
        out.append(BusDevice(
            position=int(info.position), name=str(info.name or ""),
            vendor_id=int(getattr(info, "vendor_id", 0) or 0),
            product_code=int(getattr(info, "product_code", 0) or 0),
            serial=int(getattr(info, "serial", 0) or 0),
        ))
    return sorted(out, key=lambda d: d.position)


def layout_span(setup: MachineSetup) -> int:
    """The highest bus position the setup names (axes, second drives, outputs);
    -1 for none. Devices after it cannot move what the setup points at."""
    used = [a.slave for a in setup.axes]
    used += [f.slave for a in setup.axes for f in a.followers]
    used += [o.position for o in setup.power_outputs]
    used += [a.brake_output.position for a in setup.axes if a.brake_output is not None]
    return max((int(p) for p in used), default=-1)


def _dev_label(d: BusDevice) -> str:
    return d.name or f"vendor 0x{d.vendor_id:x} product 0x{d.product_code:x}"


def bus_layout_changes(saved: Sequence[BusDevice], now: Sequence[BusDevice], span: int) -> List[str]:
    """What differs between the recorded bus and this one, from position 0 up
    to ``span``. A serial number is compared only when both devices report one."""
    if not saved:
        return []
    old = {d.position: d for d in saved}
    new = {d.position: d for d in now}
    out = []
    for pos in range(span + 1):
        a, b = old.get(pos), new.get(pos)
        if a is None and b is None:
            continue
        if a is None:
            out.append(f"position {pos}: {_dev_label(b)}, not there before")
        elif b is None:
            out.append(f"position {pos}: {_dev_label(a)} missing")
        elif (a.name, a.vendor_id, a.product_code) != (b.name, b.vendor_id, b.product_code):
            out.append(f"position {pos}: {_dev_label(a)} before, {_dev_label(b)} now")
        elif a.serial and b.serial and a.serial != b.serial:
            out.append(f"position {pos}: {_dev_label(b)}, serial {b.serial} now, {a.serial} before")
    return out


def _bus_device(raw: Any) -> Optional[BusDevice]:
    if isinstance(raw, BusDevice):
        return raw
    if not isinstance(raw, dict):
        return None
    try:
        return BusDevice(
            position=int(raw["position"]), name=str(raw.get("name") or ""),
            vendor_id=int(raw.get("vendor_id") or 0), product_code=int(raw.get("product_code") or 0),
            serial=int(raw.get("serial") or 0),
        )
    except (KeyError, TypeError, ValueError):
        return None


def tune_request_from(req: Any) -> TuneRequest:
    if isinstance(req, TuneRequest):
        return req
    return TuneRequest(**_pick(TuneRequest, dict(req)))


def foreign_slave(inp: LimitInput) -> Optional[int]:
    """Slave whose DI word carries this input, when it is not the axis' own.

    ``contracts.LimitInput`` only has a bit number, which the core reads from
    the axis' own drive. Machines wire limit switches to whatever drive has a
    free input (the Lemontart mill's Y limit is on the X drive), so a label
    containing ``@slaveN`` marks an input that lives on drive N. Those are
    watched here at 100 Hz instead of every cycle in the core.
    """
    if getattr(inp, "source_slave", None) is not None:
        return int(inp.source_slave)
    found = re.search(r"@slave\s*(\d+)", inp.label or "")
    return int(found.group(1)) if found else None


# START limit switch ends (reversed drives)
OTHER_END = {"neg": "pos", "pos": "neg", "both": "both"}


def drive_signs(axis: AxisSetup) -> List[Tuple[int, int, List[LimitInput]]]:
    """(slave, sign, limit inputs) of an axis' drives. sign is -1 when the
    drive's counts fall while the axis moves toward its positive end."""
    def way(direction: Any) -> int:  # a damaged file may hold anything: validate_setup refuses it
        return -1 if isinstance(direction, (int, float)) and direction < 0 else 1

    own = way(axis.direction)
    return [(axis.slave, own, axis.limit_inputs)] + [
        (f.slave, own * way(f.direction), f.limit_inputs) for f in axis.followers
    ]


def core_side(li: LimitInput, sign: int) -> str:
    """The side of a switch in its drive's counts. "both" when its end was set
    for a drive that ran the other way: see settle_sides()."""
    if li.side not in OTHER_END or (1 if li.side_dir is None else li.side_dir) != sign:
        return "both"
    return li.side if sign > 0 else OTHER_END[li.side]


def drive_limit_inputs(axis: AxisSetup, core_reads_other_drives: bool) -> Dict[int, List[LimitInput]]:
    """Limit inputs to hand to the bus, per drive of the axis. The setup says
    which end of the axis a switch is at; the bus only knows each drive's
    counts, so the side is turned round on a drive that runs reversed."""
    return {
        slave: core_limit_inputs(
            slave,
            [dataclasses.replace(li, side=core_side(li, sign)) for li in inputs],
            core_reads_other_drives,
        )
        for slave, sign, inputs in drive_signs(axis)
    }


def axis_ends(active: Dict[str, bool], sign: int) -> Dict[str, bool]:
    """A drive's active limit sides (counts) as ends of its axis."""
    neg, pos = bool(active.get("neg")), bool(active.get("pos"))
    return {"neg": neg, "pos": pos} if sign > 0 else {"neg": pos, "pos": neg}


def settle_sides(setup: MachineSetup, saved: Optional[MachineSetup] = None) -> List[str]:
    """Decide for every switch whether its end is certain. One that is not stops
    both ways, and can be left at creep speed only, until its end is set again.
    Returns one note per such switch.

    An end is set for the way the axis runs at that moment (``side_dir``). When
    the direction changes, "negative" moves to the other end while the switch
    stays bolted where it is. And a file of 0.3.0rc3 or older may name, on a
    reversed drive, the end of the axis (picked on the page, or imported) or
    the opposite one (turned round by someone who saw that only that worked).
    Taking it either way lets the axis run through the switch in the other case.

    A client that does not say ``side_dir`` is held against ``saved``, the setup
    it replaces: what it repeats unchanged keeps its meaning."""
    def key(slave: int, li: LimitInput) -> Tuple[int, int, int]:
        other = foreign_slave(li)
        return slave, li.bit, slave if other is None else other

    signs: Dict[int, int] = {}
    was: Dict[Tuple[int, int, int], LimitInput] = {}
    for axis in saved.axes if saved is not None else []:
        for slave, sign, inputs in drive_signs(axis):
            signs[slave] = sign
            was.update({key(slave, li): li for li in inputs})

    def certain(slave: int, sign: int, li: LimitInput) -> bool:
        if li.side_dir is not None:
            return li.side_dir == sign if li.side != "both" else li.side_dir != 0
        before = was.get(key(slave, li))
        if before is not None and before.side_dir == 0:
            return False
        if li.side == "both":
            return True
        if before is not None and before.side == li.side and (1 if before.side_dir is None else before.side_dir) == sign:
            return True
        return sign > 0 and signs.get(slave, 1) > 0

    notes: List[str] = []
    for axis in setup.axes:
        for slave, sign, inputs in drive_signs(axis):
            for li in inputs:
                if certain(slave, sign, li):
                    if sign < 0 or li.side_dir is not None:  # not said = 1: most setups look as they always did
                        li.side_dir = sign
                    continue
                li.side, li.side_dir = "both", 0
                where = f"drive {slave}" + (
                    f" (read on drive {li.source_slave})" if foreign_slave(li) not in (None, slave) else "")
                notes.append(
                    f"axis {axis.name}: the limit switch on input {li.bit + 1} of {where} stops both ways. Which end it "
                    "is at is not certain: the direction was changed, or the setup is from an older version. "
                    "Set its end on the Machine page")
    return notes
# END limit switch ends


def core_limit_inputs(axis_slave: int, inputs: Sequence[LimitInput], core_reads_other_drives: bool) -> List[LimitInput]:
    """Limit inputs to hand to the bus for one axis.

    The C core (RtBus) checks inputs on any drive every cycle via
    ``source_slave``; other buses only see the axis' own drive, so inputs on
    another drive stay with the Python watcher.
    """
    out: List[LimitInput] = []
    for li in inputs:
        other = foreign_slave(li)
        if other in (None, axis_slave):
            out.append(li)
        elif core_reads_other_drives:
            out.append(dataclasses.replace(li, source_slave=other))
    return out


def validate_setup(setup: MachineSetup) -> List[str]:
    """Raise ServiceError for unusable setups; return warnings otherwise."""
    warnings: List[str] = []
    names = [a.name for a in setup.axes]
    if any(not n or not str(n).strip() for n in names):
        raise BadRequest("every axis needs a name")
    if len(set(names)) != len(names):
        raise BadRequest("axis names must be unique")
    slaves = [a.slave for a in setup.axes]
    if len(set(slaves)) != len(slaves):
        raise BadRequest("two axes use the same drive (slave position)")
    followers = [f.slave for a in setup.axes for f in a.followers]
    for f in followers:
        if f in slaves:
            raise BadRequest(
                f"drive {f} is the second drive of a ganged axis and cannot also be an axis of its own"
            )
    if len(set(followers)) != len(followers):
        raise BadRequest("two ganged axes use the same second drive")
    slaves = slaves + followers
    if not 250 <= int(setup.cycle_us) <= 20000:
        raise BadRequest("cycle time must be between 250 and 20000 us")
    power = power_pairs(setup)
    if len(power) > 8:
        raise BadRequest("at most 8 drive power outputs")
    if len(set(power)) != len(power):
        raise BadRequest("a drive power output is listed twice")
    brakes: List[Tuple[int, int]] = []
    for pos, bit in power:
        if not 0 <= pos <= 255 or not 0 <= bit < 32:
            raise BadRequest(f"drive power output {pos}.{bit}: position 0-255, output 0-31")
        if pos in slaves:
            raise BadRequest(f"drive power output {pos}.{bit} is on a drive, not on an I/O module")
    for a in setup.axes:
        where = f"axis {a.name}: "
        if a.slave < 0:
            raise BadRequest(where + "slave position must be >= 0")
        if a.unit not in ("mm", "deg"):
            raise BadRequest(where + "unit must be mm or deg")
        if not (a.counts_per_unit > 0 and math.isfinite(a.counts_per_unit)):
            raise BadRequest(where + "counts per unit must be positive")
        if a.direction not in (1, -1):
            raise BadRequest(where + "direction must be +1 or -1")
        if a.travel_neg < 0 or a.travel_pos < 0:
            raise BadRequest(where + "travel must be >= 0 on both sides")
        if a.max_vel <= 0 or a.max_accel <= 0 or a.max_jerk <= 0:
            raise BadRequest(where + "max velocity, acceleration and jerk must be positive")
        if a.ferr_trip <= 0:
            raise BadRequest(where + "following error trip must be positive")
        if len(a.followers) > 1:
            raise BadRequest(where + "a ganged axis has two drives at most")
        for f in a.followers:
            if f.slave < 0 or f.slave == a.slave:
                raise BadRequest(where + "the second drive must be another drive")
            if f.direction not in (1, -1):
                raise BadRequest(where + "second drive direction must be +1 or -1")
            for inp in f.limit_inputs:
                if not 0 <= inp.bit < 32 or inp.side not in ("neg", "pos", "both"):
                    raise BadRequest(where + "second drive: bad limit input")
        if a.followers:
            if not (a.racking_limit > 0 and math.isfinite(a.racking_limit)):
                raise BadRequest(where + "racking limit must be positive")
            if a.unit != "mm":
                raise BadRequest(where + "only a linear (mm) axis can be ganged")
            span = a.travel_neg + a.travel_pos
            if span > 0 and a.racking_limit > 0.25 * span:
                raise BadRequest(
                    where + f"racking limit {a.racking_limit:g} mm is too large for a "
                    f"{span:g} mm travel window"
                )
            if a.racking_limit > 2.0:
                warnings.append(where + f"racking limit {a.racking_limit:g} mm is above 2 mm")
            warnings.append(
                where + "ganged with drive " + ", ".join(str(f.slave) for f in a.followers)
                + ": check each side's direction with a 0.1 mm jog before faster moves"
            )
        for inp in a.limit_inputs:
            if not 0 <= inp.bit < 32:
                raise BadRequest(where + f"limit input bit {inp.bit} out of range")
            if inp.side not in ("neg", "pos", "both"):
                raise BadRequest(where + "limit input side must be neg, pos or both")
            other = foreign_slave(inp)
            if other is not None and other not in slaves:
                warnings.append(
                    where + f"limit input '{inp.label}' is on slave {other}, which is not "
                    "an axis in this setup: it cannot be read and will be ignored"
                )
        if a.brake_output is not None:
            b = (int(a.brake_output.position), int(a.brake_output.bit))
            if not 0 <= b[0] <= 255 or not 0 <= b[1] < 32:
                raise BadRequest(where + f"brake output {b[0]}.{b[1]}: position 0-255, output 0-31")
            if b[0] in slaves:
                raise BadRequest(where + f"brake output {b[0]}.{b[1]} is on a drive, not on an I/O module")
            if b in power:
                raise BadRequest(where + f"brake output {b[0]}.{b[1]} is also a drive power output")
            if b in brakes:
                raise BadRequest(where + f"brake output {b[0]}.{b[1]} is used by another axis")
            if a.followers:
                raise BadRequest(where + "a brake output on a ganged axis is not supported")
            for ms in (a.brake_release_ms, a.brake_engage_ms):
                if not 0 <= int(ms) <= 2000:
                    raise BadRequest(where + "brake release and engage times must be 0-2000 ms")
            brakes.append(b)
        if a.travel_neg + a.travel_pos == 0:
            warnings.append(where + "tuning window is 0: the axis cannot be tuned")
        # No warning for "no limit inputs" or "vertical" here (issue #21): the
        # owner found them noise on the Machine page. Tune says each where it
        # matters: the moves table names an axis with no limit input, and a
        # vertical axis gets the brake note before a run and before a write.
    if not setup.axes:
        warnings.append("no axes configured")
    if not setup.interface:
        warnings.append("no network interface selected")
    return warnings


# ---------------------------------------------------------------------------
# LinuxCNC coexistence
# ---------------------------------------------------------------------------


def linuxcnc_conflicts(dev_path: str = IGH_DEVICE, proc_root: str = "/proc") -> List[str]:
    """What is running that owns the EtherCAT bus (empty list = clear)."""
    found: List[str] = []
    if os.path.exists(dev_path):
        found.append(f"the IgH EtherCAT master is running ({dev_path} exists)")
    try:
        entries = os.listdir(proc_root)
    except OSError:
        entries = []
    seen = set()
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, entry, "comm"), "r", encoding="utf-8") as fh:
                name = fh.read().strip()
        except OSError:
            continue
        if name in LINUXCNC_PROCESS_NAMES and name not in seen:
            seen.add(name)
            found.append(f"process '{name}' is running (pid {entry})")
    return found


def coexistence_error(conflicts: Sequence[str]) -> str:
    return (
        "DJR A6 Autotune cannot share the network card with LinuxCNC's EtherCAT master "
        "(one master per card). Found: "
        + "; ".join(conflicts)
        + ". Close LinuxCNC, then \"Connect to drives\" on the Connect screen "
        "(or run `djr_a6_autotune bus take`). Without the handover helper, stop the "
        "master in a terminal: `sudo systemctl stop ethercat`, and start it again "
        "with `sudo systemctl start ethercat` before starting LinuxCNC. "
        "(If the card is then missing from the interface list, an IgH native "
        "driver (ec_...) still owns it: stopping the service unloads it.)"
    )


# ---------------------------------------------------------------------------
# Bus access
# ---------------------------------------------------------------------------


class _LockedBus:
    """Serialise SDO traffic: the tune worker and the UI share one mailbox."""

    def __init__(self, bus: MotionBus) -> None:
        self._bus = bus
        self._sdo_lock = threading.RLock()

    def sdo_read(self, slave: int, index: int, sub: int, size: int) -> bytes:
        with self._sdo_lock:
            return self._bus.sdo_read(slave, index, sub, size)

    def sdo_write(self, slave: int, index: int, sub: int, data: bytes) -> None:
        with self._sdo_lock:
            self._bus.sdo_write(slave, index, sub, data)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._bus, name)


class _JobStopped(ServiceError, MotionStopped):
    """STOP or Clear stop was pressed since the job began."""


class _JobMove:
    """The handle of one move of a job: see _MoveGate."""

    def __init__(self, handle: Any, name_ends: Callable[[str], str]) -> None:
        self._handle, self._name_ends = handle, name_ends

    def wait(self, timeout: Optional[float] = None) -> Any:
        capture = self._handle.wait(timeout)
        capture.abort_reason = self._name_ends(capture.abort_reason)
        return capture

    def __getattr__(self, name: str) -> Any:
        return getattr(self._handle, name)


class _MoveGate:
    """The bus for one job (a tune, a compare, a test move): it starts no more
    motion, and clears no stop, once STOP or Clear stop was pressed since the
    job began. Without this a STOP that fell between two moves, cleared before
    the next one, left the job running on an axis that STOP keeps powered (a
    vertical one), and a job that clears its own following-error trip could
    clear the operator's STOP with it.

    ``cancel`` is set when something is refused, so the job ends as cancelled.
    Stop reasons come back with the axis and end they mean (_name_ends)."""

    def __init__(self, service: "AutotuneService", since: int,
                 cancel: Optional[threading.Event] = None) -> None:
        self._service, self._since, self._cancel = service, since, cancel
        self._pressed = service._stop_presses

    @property
    def stopped(self) -> bool:
        return self._service._stops != self._since

    @property
    def stop_pressed(self) -> bool:
        """The operator pressed STOP (not: a limit or a drive fault stopped the bus)."""
        return self._service._stop_presses != self._pressed

    def check(self) -> None:
        if self.stopped:
            if self._cancel is not None:
                self._cancel.set()
            raise _JobStopped("stopped.")

    def play(self, *args: Any, **kwargs: Any) -> Any:
        # The gate closes the gap between the check and the start: a move is
        # either refused here or already under way when STOP reaches the core.
        with self._service._stop_gate:
            self.check()
            try:
                return _JobMove(self._service._bus.play(*args, **kwargs), self._service._name_ends)
            except Exception as exc:  # noqa: BLE001 - refused: the same error, naming the end of the axis
                if exc.args:
                    exc.args = (self._service._name_ends(str(exc.args[0])), *exc.args[1:])
                raise

    def enable(self, slave: int) -> None:
        """A parameter write switches its drive off and on again. STOP switched
        every drive off but a vertical one without a brake, which it keeps
        holding: only that one may come back on after it."""
        def stays_off() -> bool:
            axis = next((a for a in self._service._setup.axes if a.slave == slave), None)
            return self.stop_pressed and axis is not None and not (axis.vertical and not has_brake(axis))

        if stays_off():
            self.check()
        self._service._bus.enable(slave)
        if stays_off():  # pressed while it came on, when STOP still saw it off
            self._service._bus.disable(slave)
            self.check()

    def snapshot(self) -> BusSnapshot:
        snap = self._service._bus.snapshot()
        if snap.stop_latched:
            snap = dataclasses.replace(snap, stop_reason=self._service._name_ends(snap.stop_reason))
        return snap

    def clear_stop(self) -> None:
        # Same lock: a STOP is either seen here or latches after this clear.
        with self._service._stop_gate:
            self.check()
            self._service._bus.clear_stop()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._service._bus, name)


def default_bus_factory() -> MotionBus:
    """The real-time core. Raises when the C library is not built."""
    from .bus.rt import RtBus  # noqa: PLC0415 - optional at import time

    return RtBus()


@dataclass
class _AxisRuntime:
    profile: DriveProfile
    armed: bool = False
    origin_counts: Optional[float] = None
    zero_counts: float = 0.0  # display zero while not armed
    error: str = ""
    limits: Dict[str, bool] = field(default_factory=lambda: {"neg": False, "pos": False})
    job: Any = None  # PlayHandle of a jog in flight
    hold_until: float = 0.0  # hold-to-move jog: lease end (monotonic), 0 = not a held jog
    zero_set: bool = False  # zero (and travel window) set by the user since the last arm (Position step)
    writing: bool = False  # a parameter write is cycling the enable
    # ganged axis: the second drive's origin and display zero (counts)
    follower_origin_counts: Optional[float] = None
    follower_zero_counts: float = 0.0


@dataclass
class _FastCapture:
    """A fast capture in progress (service.fast_capture)."""

    owner: int = 0  # thread id running it, 0 when none
    axis: str = ""
    cycle_us: int = 0
    stop_reason: str = ""  # a stop to latch again once the bus is reopened
    cancel: threading.Event = field(default_factory=threading.Event)
    idle: threading.Event = field(default_factory=threading.Event)


@dataclass
class _TuneState:
    run_id: str = ""
    running: bool = False
    phase: str = ""
    axis: str = ""
    cancel: threading.Event = field(default_factory=threading.Event)
    bus: Any = None  # _MoveGate: what the run moves the axes with
    thread: Optional[threading.Thread] = None
    events: List[Dict[str, Any]] = field(default_factory=list)  # tune.* events of this run
    engines: Dict[str, OneClickTuner] = field(default_factory=dict)  # by axis, for marks during the run


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class AutotuneService:
    def __init__(
        self,
        bus_factory: Optional[BusFactory] = None,
        home: Optional[str] = None,
        force_sim: bool = False,
        fake_time_scale: float = 1.0,
        engine_overrides: Optional[Dict[str, Any]] = None,
        disable_settle_s: float = 0.15,
    ) -> None:
        self.paths = default_paths(home, sim=force_sim)
        self._bus_factory = bus_factory
        self._force_sim = force_sim
        self._fake_time_scale = fake_time_scale
        self._engine_overrides = dict(engine_overrides or {})
        self._disable_settle_s = disable_settle_s

        self._lock = threading.RLock()  # service state
        self._motion = threading.Lock()  # one motion job (jog / test / tune) at a time
        self._subs: List[Callable[[Event], None]] = []
        self._bus: Optional[_LockedBus] = None
        self.backend = ""  # "rt" | "fake"
        self.fallback_reason = ""
        self._connected = False
        self._ifname = ""
        self._rt: Dict[str, _AxisRuntime] = {}
        self._tune = _TuneState()
        # A finished run whose new gains wait for "Apply changes?" (issue #18):
        # {"run_id", "axes": {axis: backup id taken before the run}}. The new
        # gains are on the drives (and in their EEPROM) while it is open.
        self._apply: Optional[Dict[str, Any]] = None
        self._answering = False
        self._readout_axis = ""  # axis of a rigidity readout in progress
        self._arming = ""  # axis being armed (its noise check is listening)
        self._h2h_owner = 0  # thread id running an engine head to head, 0 when none
        self._h2h_cancel = threading.Event()
        # Counts every STOP and every Clear stop. A job that took its number at
        # the start and finds another one now was stopped, even if the latch is
        # long gone again. Changed and compared under _stop_gate (_MoveGate).
        self._stops = 0
        self._stop_presses = 0  # STOP alone
        self._stop_gate = threading.Lock()
        self._fast = _FastCapture()
        self._cycle_override: Optional[int] = None  # bus cycle of a fast capture; never saved
        self._bus_positions: List[int] = []  # every drive found at connect (not I/O modules)
        self._io_names: Dict[int, str] = {}  # I/O modules found at connect, by bus position
        self._readout_cancel = threading.Event()
        self._readout_settle_s = 0.05
        self._t0 = time.monotonic()
        self._threads_started = False
        self._closing = threading.Event()
        self._last_stop = False
        # Two drives turned together by hand (a gantry beam pushed): offered
        # on the Machine screen as one ganged axis.
        self._gang_detect = GangDetector()
        self._gang_detect_lock = threading.Lock()
        self._foreign_stop_sent = False
        self._alarms = DriveAlarms(self._log)
        self.last_import_warnings: List[str] = []
        self._setup = self._load_setup()
        if force_sim and not self._setup.axes:
            self._setup = default_sim_setup()

    # ---------------------------------------------------------------- events

    def subscribe(self, cb: Callable[[Event], None]) -> Callable[[], None]:
        with self._lock:
            self._subs.append(cb)
        self._start_threads()

        def unsubscribe() -> None:
            with self._lock:
                if cb in self._subs:
                    self._subs.remove(cb)

        return unsubscribe

    def _now(self) -> float:
        return round(time.monotonic() - self._t0, 3)

    def _emit(self, event: Event) -> None:
        with self._lock:
            subs = list(self._subs)
        for cb in subs:
            try:
                cb(event)
            except Exception:  # noqa: BLE001 - one bad subscriber must not stop the rest
                pass

    def _emit_run(self, state: "_TuneState", event: Event) -> None:
        """Emit a tune.* event and keep it for the run's stored history."""
        event.setdefault("t", self._now())
        state.events.append(event)
        self._emit(event)

    def _log(self, level: str, message: str) -> None:
        self._emit({"type": "log", "level": level, "message": self._name_ends(message), "t": self._now()})

    def _log_run(self, state: "_TuneState", level: str, message: str) -> None:
        """A log line kept with the run, so a reloaded page shows it again."""
        self._emit_run(state, {"type": "log", "run_id": state.run_id, "level": level,
                               "message": self._name_ends(message)})

    # ------------------------------------------------------------------- bus

    def _get_bus(self) -> _LockedBus:
        with self._lock:
            if self._bus is not None:
                return self._bus
            bus: Optional[MotionBus] = None
            if self._bus_factory is not None:
                bus = self._bus_factory()
                self.backend = "fake" if getattr(bus, "is_fake", False) else "rt"
            else:
                try:
                    bus = default_bus_factory()
                    self.backend = "rt"
                except Exception as exc:  # noqa: BLE001 - library missing / not built
                    self.fallback_reason = (
                        f"Real-time core not available ({type(exc).__name__}: {exc}). "
                        "Python simulator in use. Real drives need the C core (core/build.sh)"
                    )
            if bus is None:
                from .bus.fake import FakeBus  # noqa: PLC0415

                bus = FakeBus(time_scale=self._fake_time_scale)
                self.backend = "fake"
            self._bus = _LockedBus(bus)
            return self._bus

    def interfaces(self) -> List[Dict[str, Any]]:
        bus = self._get_bus()
        out = [asdict(i) for i in bus.list_interfaces()]
        if self._force_sim:
            out = [i for i in out if i.get("is_sim")] or out
        return out

    def _scan(self, interface: str, power: Sequence[Tuple[int, int]] = ()) -> List[Tuple[Any, Optional[DriveProfile]]]:
        bus = self._get_bus()
        if power:
            if not callable(getattr(bus, "io_list", None)):
                raise ServiceError(
                    "drive power outputs need the real-time core (core/build.sh): "
                    "this bus cannot switch I/O module outputs"
                )
            infos = bus.scan(interface, power_outputs=list(power))
        else:
            infos = bus.scan(interface)
        return [(info, match_slave(info)) for info in infos]

    def scan(self, interface: str, power_outputs: Optional[Sequence[Any]] = None) -> List[Dict[str, Any]]:
        """Slaves on the bus, in order. ``power_outputs`` (I/O module outputs
        that switch on the drives' power) are switched on for the scan and off
        after it; None = those of the saved setup for this interface."""
        if not interface:
            raise ServiceError("no interface given")
        self._no_fast_capture()
        self._check_coexistence(interface)
        if power_outputs is None:
            # Saved outputs only on the interface they were saved for: every
            # network card shares one setup family, and "find drives" tries
            # each card in turn.
            saved = self.setup_for(interface)
            power = power_pairs(saved) if saved.interface == interface else []
        else:
            power = [(o.position, o.bit) for o in (_io_output(x) for x in power_outputs)]
            if len(set(power)) != len(power) or len(power) > 8:
                raise BadRequest("drive power outputs: at most 8, none twice")
            for pos, bit in power:
                if not 0 <= pos <= 255 or not 0 <= bit < 32:
                    raise BadRequest(f"drive power output {pos}.{bit}: position 0-255, output 0-31")
        if self._connected:
            # The open bus holds its own outputs; a real port refuses a second
            # scan anyway. The simulator answers as the open bus would.
            power = power_pairs(self._setup) if interface == self._ifname else []
        out = []
        for info, profile in self._scan(interface, power):
            row = asdict(info)
            row["is_drive"] = profile is not None
            if profile is None:
                # A coupler or I/O terminal: listed in bus order, never an axis.
                row["profile_id"] = ""
                row["profile_name"] = ""
                row["tunable"] = False
                row["di_labels"] = []
            else:
                row["profile_id"] = profile.id
                row["profile_name"] = profile.name
                row["tunable"] = profile.has_gain_map()
                row["di_labels"] = profile.di_labels()
            out.append(row)
        return out

    # ------------------------------------------- handover to / from LinuxCNC

    def bus_handover(self) -> Dict[str, Any]:
        """Who holds the EtherCAT port, and whether the app can change that.

        ``holder`` is ``linuxcnc`` (LinuxCNC is running), ``master`` (LinuxCNC
        is closed but its EtherCAT master still has the port), ``free`` or
        ``app`` (connected). Reads only: nothing is run as root for this.
        """
        from . import handover  # noqa: PLC0415

        out: Dict[str, Any] = {
            "supported": handover.supported() and not self._force_sim,
            "relevant": False,
            "installed": False,
            "holder": "free",
            "linuxcnc": [],
            "master_running": False,
            "setup_hint": "",
        }
        if not out["supported"]:
            return out
        out["installed"] = handover.installed()
        conflicts = linuxcnc_conflicts()
        out["master_running"] = any("IgH" in c for c in conflicts)
        out["linuxcnc"] = [c for c in conflicts if "IgH" not in c]
        out["relevant"] = handover.igh_configured() or out["master_running"]
        if self._connected and not self._ifname.startswith(SIM_PREFIX):
            out["holder"] = "app"
        elif out["linuxcnc"]:
            out["holder"] = "linuxcnc"
        elif out["master_running"]:
            out["holder"] = "master"
        if out["relevant"] and not out["installed"]:
            out["setup_hint"] = handover.SETUP_HINT
        return out

    def take_bus(self) -> Dict[str, Any]:
        """Stop LinuxCNC's EtherCAT master so this app can use the port.
        Refused while LinuxCNC itself runs: closing it is the user's call."""
        from . import handover  # noqa: PLC0415

        self._no_fast_capture()
        if self._connected:
            raise ServiceError("already connected: this app has the bus")
        state = self.bus_handover()
        if state["linuxcnc"]:
            raise ServiceError(
                "LinuxCNC is running (" + "; ".join(state["linuxcnc"]) + "). Close LinuxCNC first."
            )
        try:
            result = handover.run("take")
        except handover.HandoverError as exc:
            raise ServiceError(str(exc)) from exc
        interface = result.get("interface", "")
        with self._lock:
            # The port can come back under a new name; drop any stale handle.
            if self._bus is not None and not self._connected:
                self._bus = None
        if interface and self._setup.interface != interface and not self._setup.interface.startswith(SIM_PREFIX):
            setup = dataclasses.replace(self._setup, interface=interface)
            self.put_setup(setup)
        self._log(
            "info",
            line("bus", "taken", interface, "LinuxCNC EtherCAT master stopped"),
        )
        return {"interface": interface, "handover": self.bus_handover()}

    def give_bus(self) -> Dict[str, Any]:
        """Release the port and start LinuxCNC's EtherCAT master again."""
        from . import handover  # noqa: PLC0415

        self._no_fast_capture()
        if self._connected:
            if self._tune.running:
                raise ServiceError("a tuning run is in progress: cancel it first")
            if any(rt.armed for rt in self._rt.values()):
                raise ServiceError("an axis is still armed: disarm every axis first")
            self.disconnect()
        with self._lock:
            self._bus = None  # nothing of this app may keep the port open
        try:
            handover.run("give")
        except handover.HandoverError as exc:
            raise ServiceError(str(exc)) from exc
        self._log("info", line("bus", "released", "LinuxCNC EtherCAT master started"))
        return {"handover": self.bus_handover()}

    def quit(self, release_bus: bool = False) -> Dict[str, Any]:
        """The Quit button: leave the machine safe, then let the app exit.

        1. Stop (ramp every axis down, drives off, a run is cancelled and its
           gains restored with the drives off).
        2. Wait for a run, compare or readout to finish putting things back.
        3. Disconnect (every drive off, the interface closed).
        4. If asked, and this PC has LinuxCNC's master: give the bus back.

        Never raises for the bus step: the app must still be able to quit.
        The caller ends the process afterwards.
        """
        out: Dict[str, Any] = {"released": False, "bus_error": "", "was_connected": bool(self._connected)}
        if self._connected:
            self.stop("quit")
            deadline = time.monotonic() + QUIT_WAIT_S
            while time.monotonic() < deadline:
                thread = self._tune.thread
                busy = self._tune.running or (thread is not None and thread.is_alive()) or bool(self._h2h_owner)
                if not busy:
                    break
                time.sleep(0.05)
            self.disconnect()
        if release_bus:
            try:
                self.give_bus()
                out["released"] = True
            except Exception as exc:  # noqa: BLE001 - quitting goes on
                out["bus_error"] = str(exc)
        self._log("warn", line("app", "quit", "drives off, interface closed"
                               + (", bus released to LinuxCNC" if out["released"] else "")))
        return out

    def _check_coexistence(self, interface: str) -> None:
        if interface.startswith(SIM_PREFIX) or not sys.platform.startswith("linux"):
            return
        conflicts = linuxcnc_conflicts()
        if conflicts:
            raise ServiceError(coexistence_error(conflicts))

    def connect(self, setup: Optional[MachineSetup] = None, accept_bus_layout: Any = False) -> None:
        """Open the bus. ``setup`` is a whole machine setup, ``{"interface": name}``
        alone (the saved setup on that port), or None (the saved setup).

        Axes are tied to bus positions, so a bus laid out differently from the
        last good connect is refused (BusLayoutChanged) unless
        ``accept_bus_layout``: someone has checked each axis against the new
        layout. The layout of this connect is then recorded."""
        self._no_fast_capture()
        if setup is not None and not isinstance(setup, MachineSetup):
            data = dict(setup)
            if "accept_bus_layout" in data:
                accept_bus_layout = data.pop("accept_bus_layout")
            if set(data) == {"interface"}:
                name = data["interface"]
                if not isinstance(name, str) or not name:
                    raise BadRequest("interface must be the name of a network interface")
                setup = dataclasses.replace(self.setup_for(name), interface=name)
            else:
                setup = setup_from_dict(self._merge_saved(data))
        new_setup: Optional[MachineSetup] = None
        with self._gang_detect_lock:
            self._gang_detect.reset()  # positions from another bus session mean nothing
        with self._lock:
            if self._connected:
                raise ServiceError("already connected: disconnect first")
            if setup is not None:
                if not setup.axes:
                    # Never save a machine with no axes over the saved one.
                    raise ServiceError(
                        "no axes configured: connect needs a setup with at least one axis, "
                        'or only {"interface": "<name>"} to use the saved setup. Nothing was saved.'
                    )
                validate_setup(setup)
                saved = self.setup_for(setup.interface)
                if setup is not saved:
                    setup = copy.deepcopy(setup)  # the caller's own object stays as it was
                settle_sides(setup, saved)
                # Saved only once the bus is open: a connect that fails leaves
                # the saved setup as it was.
                new_setup = setup
            setup = new_setup or self._setup
            if not setup.interface:
                raise ServiceError("no network interface selected")
            if not setup.axes:
                raise ServiceError("no axes configured: assign at least one drive to an axis")
            interface = setup.interface
            self._check_coexistence(interface)
            bus = self._get_bus()
            if self.backend == "fake" and not interface.startswith(SIM_PREFIX):
                raise ServiceError(
                    self.fallback_reason
                    or "the Python stand-in bus can only open sim:// interfaces"
                )
            ganged = [a for a in setup.axes if a.followers]
            if ganged and not callable(getattr(bus, "set_gang", None)):
                raise ServiceError(
                    f"axis {ganged[0].name} is ganged (two drives), and this bus cannot tie two "
                    "drives together. Ganged axes need the real-time core (core/build.sh)."
                )
            power = power_pairs(setup)
            if power and not callable(getattr(bus, "io_list", None)):
                raise ServiceError(
                    "drive power outputs need the real-time core (core/build.sh): "
                    "this bus cannot switch I/O module outputs"
                )
            brake_axes = [a for a in setup.axes if a.brake_output is not None]
            if brake_axes and not callable(getattr(bus, "io_list", None)):
                raise ServiceError(
                    f"axis {brake_axes[0].name}: a brake output needs the real-time core (core/build.sh)"
                )
            # Axes follow bus positions: a terminal taken out moves every drive
            # behind it down one, and Z would drive another motor and open
            # its brake (rc2 review of issue #31). The record is the
            # service's own, never what a client sent.
            saved_layout = self.setup_for(interface).bus_layout
            out_span = max([p for p, _ in power] + [a.brake_output.position for a in brake_axes], default=-1)
            pre_hash = ""
            if power and saved_layout:
                # The modules first, with nothing switched on: a drive power
                # output at a position that now holds another module (a
                # spindle, a valve) must not come on for the scan.
                pre = [d for d in bus_layout_of(self._scan(interface)) if d.position <= out_span]
                pre_hash = _layout_hash(pre)
                pre_changes = bus_layout_changes(saved_layout, pre, out_span)
                if pre_changes and not _accepts(accept_bus_layout, 0, pre):
                    raise BusLayoutChanged(pre_changes, pre_hash + ".", before_power=True)
            # Scanned with the power outputs on, so the drives behind them answer.
            infos = self._scan(interface, power)
            now_layout = bus_layout_of(infos)
            if not pre_hash:
                pre_hash = _layout_hash([d for d in now_layout if d.position <= out_span])
            changes = bus_layout_changes(saved_layout, now_layout, layout_span(setup))
            if changes and not _accepts(accept_bus_layout, 1, now_layout):
                raise BusLayoutChanged(changes, pre_hash + "." + _layout_hash(now_layout))
            drive_positions = {info.position for info, profile in infos if profile is not None}
            for pos, bit in power:
                if pos in drive_positions:
                    raise ServiceError(f"drive power output {pos}.{bit} is on a servo drive, not on an I/O module")
            for a in brake_axes:
                if a.brake_output.position in drive_positions:
                    raise ServiceError(
                        f"axis {a.name}: brake output {a.brake_output.position}.{a.brake_output.bit} is on a servo "
                        "drive, not on an I/O module"
                    )
            # Only drives: couplers and I/O terminals on the same bus stay
            # untouched, in their own PDO mapping, outputs at zero (issue #31).
            scanned = {info.position: profile for info, profile in infos if profile is not None}
            not_drives = {info.position: info.name for info, profile in infos if profile is None}
            revisions = {info.position: getattr(info, "revision", None) for info, _ in infos}
            cycle_us = self._cycle_override or setup.cycle_us
            dt = cycle_us * 1e-6
            # SYNC0 fires 300 us after the frame. That is past the end of a 250 us
            # cycle, so there it sits in the middle, furthest from either frame.
            sync0_ns = 300_000 if cycle_us >= 500 else cycle_us * 500
            configs: List[SlaveConfig] = []
            runtime: Dict[str, _AxisRuntime] = {}
            for axis in setup.axes:
                if axis.slave in not_drives:
                    raise ServiceError(
                        f"axis {axis.name}: bus position {axis.slave} is {not_drives[axis.slave]!r}, "
                        "not a servo drive. Scan again and pick a drive."
                    )
                if axis.slave not in scanned:
                    raise ServiceError(
                        f"axis {axis.name}: no drive at bus position {axis.slave} "
                        f"({len(scanned)} found). Scan again and fix the setup."
                    )
                profile = scanned[axis.slave]
                switches = drive_limit_inputs(axis, self._core_reads_other_drives())
                configs.append(
                    SlaveConfig(
                        position=axis.slave,
                        rx_pdos=list(profile.rx_pdos),
                        tx_pdos=list(profile.tx_pdos),
                        startup_sdos=list(profile.startup_sdos),
                        dc_sync0_shift_ns=sync0_ns,
                        limit_inputs=switches[axis.slave],
                        max_step_counts=axis.max_vel * axis.counts_per_unit * dt * 1.25 + 2.0,
                        ferr_trip_counts=axis.ferr_trip * axis.counts_per_unit,
                        brake_output=(
                            (int(axis.brake_output.position), int(axis.brake_output.bit))
                            if axis.brake_output is not None else None
                        ),
                        brake_release_ms=int(axis.brake_release_ms),
                        brake_engage_ms=int(axis.brake_engage_ms),
                    )
                )
                runtime[axis.name] = _AxisRuntime(profile=profile)
                for f in axis.followers:
                    if f.slave in not_drives:
                        raise ServiceError(
                            f"axis {axis.name}: bus position {f.slave} is {not_drives[f.slave]!r}, "
                            "not a servo drive. Scan again and pick a drive."
                        )
                    if f.slave not in scanned:
                        raise ServiceError(
                            f"axis {axis.name}: no second drive at bus position {f.slave} "
                            f"({len(scanned)} found). Scan again and fix the setup."
                        )
                    if scanned[f.slave].id != profile.id or revisions.get(f.slave) != revisions.get(axis.slave):
                        raise ServiceError(
                            f"axis {axis.name}: the two drives of a ganged axis must be the same model "
                            f"and firmware (slave {axis.slave}: {profile.name}, slave {f.slave}: "
                            f"{scanned[f.slave].name})"
                        )
                    configs.append(
                        SlaveConfig(
                            position=f.slave,
                            rx_pdos=list(profile.rx_pdos),
                            tx_pdos=list(profile.tx_pdos),
                            startup_sdos=list(profile.startup_sdos),
                            dc_sync0_shift_ns=sync0_ns,
                            limit_inputs=switches[f.slave],
                            max_step_counts=axis.max_vel * axis.counts_per_unit * dt * 1.25 + 2.0,
                            ferr_trip_counts=axis.ferr_trip * axis.counts_per_unit,
                        )
                    )
            if power:
                bus.open(interface, configs, cycle_us, power_outputs=power)
            else:
                bus.open(interface, configs, cycle_us)
            try:
                for axis in ganged:
                    f = axis.followers[0]
                    bus.set_gang(axis.slave, f.slave, int(f.direction),
                                 axis.racking_limit * axis.counts_per_unit)
            except Exception as exc:  # noqa: BLE001
                try:
                    bus.close()
                except Exception:  # noqa: BLE001
                    pass
                raise ServiceError(f"could not tie the drives of a ganged axis together: {exc}") from exc
            final = dataclasses.replace(new_setup or setup, bus_layout=now_layout)
            if new_setup is not None or final.bus_layout != setup.bus_layout:
                self._setup = final
                try:
                    _write_json(self._setup_file(final.interface), setup_to_dict(final))
                except Exception as exc:  # noqa: BLE001 - connected; the setup is in use either way
                    self._log("error", f"setup  NOT saved  {exc}")
            if changes:
                self._log("warn", line("bus", "layout accepted", *changes))
            self._ifname = interface
            self._rt = runtime
            self._bus_positions = sorted(scanned)
            self._io_names = dict(not_drives)
            self._connected = True
            self._last_stop = False
            self._alarms.clear()
            snap = bus.snapshot()
            for axis in setup.axes:
                for a in snap.axes:
                    if a.position == axis.slave:
                        runtime[axis.name].zero_counts = float(a.pos_counts)
                    if axis.followers and a.position == axis.followers[0].slave:
                        runtime[axis.name].follower_zero_counts = float(a.pos_counts)
        self._start_threads()
        self._recover_ferr_windows()
        self._log(
            "info",
            line("bus", "connected", interface, f"{setup.cycle_us:g} µs",
                 *(f"{a.name} = drive {a.slave} {runtime[a.name].profile.name}" for a in setup.axes)),
        )
        for note in settle_sides(copy.deepcopy(setup)):
            self._log("warn", note)  # at every connect, until its end is set
        if self.fallback_reason:
            self._log("warn", self.fallback_reason)

    # Fields that keep an axis safe. A connect body that names an axis the
    # saved setup does not have must give them: defaults are no basis for
    # travel or speed limits.
    AXIS_SAFETY_FIELDS = ("counts_per_unit", "travel_neg", "travel_pos", "max_vel", "max_accel", "ferr_trip", "vertical")

    def _merge_saved(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """A connect body with axes: each axis is laid over the saved axis of
        the same name, so a field it leaves out keeps the saved value instead
        of a default. An axis the saved setup lacks must give the safety
        fields. The saved setup is the one of the interface being opened."""
        base_setup = self.setup_for(str(data.get("interface") or self._setup.interface))
        top = {k: v for k, v in setup_to_dict(base_setup).items() if k != "axes"}
        out = {**top, **data}
        saved = {a.name: asdict(a) for a in base_setup.axes}
        axes = []
        for raw in data.get("axes") or []:
            if not isinstance(raw, dict):
                raise BadRequest("each axis must be an object")
            base = saved.get(raw.get("name"))
            if base is None:
                missing = [k for k in self.AXIS_SAFETY_FIELDS if k not in raw]
                if missing:
                    raise BadRequest(
                        f"axis {raw.get('name')!r} is new, so it needs {', '.join(missing)}. "
                        "Nothing was saved."
                    )
                axes.append(dict(raw))
            else:
                axes.append({**base, **raw})
        if "axes" in data:
            out["axes"] = axes
        return out

    # ------------------------------------------------------ I/O modules (#31)

    def _io_view(self, raw: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """I/O modules for the screen: each bit with its state and role."""
        names = getattr(self, "_io_names", {})
        roles: Dict[Tuple[int, int], str] = {}
        for o in self._setup.power_outputs:
            roles[(o.position, o.bit)] = "drive power"
        for a in self._setup.axes:
            if a.brake_output is not None:
                roles[(a.brake_output.position, a.brake_output.bit)] = f"{a.name} brake"
        out = []
        for m in raw:
            pos = int(m["position"])
            if pos not in names:
                continue  # only slaves the scan at connect called I/O modules
            out.append({
                "position": pos,
                "name": names.get(pos, ""),
                "outputs": [
                    {
                        "bit": b,
                        "on": bool(int(m["outputs"]) >> b & 1),
                        "role": roles.get((pos, b), ""),
                        "locked": bool((int(m["power_mask"]) | int(m["brake_mask"])) >> b & 1),
                    }
                    for b in range(min(int(m["out_bits"]), 32))
                ],
                "inputs": [
                    {"bit": b, "on": bool(int(m["inputs"]) >> b & 1)}
                    for b in range(min(int(m["in_bits"]), 32))
                ],
            })
        return out

    def io_list(self) -> List[Dict[str, Any]]:
        """I/O modules on the open bus with their outputs and inputs."""
        with self._lock:
            if not self._connected or self._bus is None:
                raise ServiceError("not connected")
            bus = self._bus
        if not callable(getattr(bus, "io_list", None)):
            return []
        return self._io_view(bus.io_list())

    def io_set(self, position: int, bit: int, on: bool) -> None:
        """Switch one output of an I/O module. Drive power and brake outputs
        belong to the core and are refused."""
        try:
            position, bit = int(position), int(bit)
        except (TypeError, ValueError) as exc:
            raise BadRequest("position and bit must be whole numbers") from exc
        if not isinstance(on, bool):
            raise BadRequest("on must be true or false")
        with self._lock:
            if not self._connected or self._bus is None:
                raise ServiceError("not connected")
            if position not in self._io_names:
                raise ServiceError(f"output {position}.{bit} not switched: bus position {position} is not an I/O module")
            if self._tune.running:
                raise ServiceError(f"output {position}.{bit} not switched: a tuning run is in progress")
            bus = self._bus
        if not callable(getattr(bus, "io_set", None)):
            raise ServiceError("this bus has no I/O module outputs")
        try:
            if bus.snapshot().stop_latched and on:
                raise ServiceError(f"output {position}.{bit} not switched on: stop latched. Clear the stop first.")
        except ServiceError:
            raise
        except Exception:  # noqa: BLE001 - no snapshot: the core decides
            pass
        try:
            bus.io_set(position, bit, on)
        except Exception as exc:  # noqa: BLE001
            raise ServiceError(f"output {position}.{bit} not switched: {exc}") from exc
        name = getattr(self, "_io_names", {}).get(position, "")
        self._log("info", line("io", f"module {position}", name, f"output {bit}", "on" if on else "off"))

    def disconnect(self) -> None:
        if self._fast.owner and self._fast.owner != threading.get_ident():
            self.stop("disconnect")
            self._fast.idle.wait(timeout=60.0)  # it puts the bus back at the normal cycle first
        self.cancel_tune()
        thread = self._tune.thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=30.0)
        self._decline_apply("disconnect")
        with self._lock:
            if not self._connected:
                return
            bus = self._bus
            self._connected = False
            try:
                if bus is not None:
                    try:
                        if any(a.busy for a in bus.snapshot().axes):
                            bus.stop_all("disconnect")
                    except Exception:  # noqa: BLE001
                        pass
                    bus.close()
            finally:
                self._rt = {}
                self._alarms.clear()
        self._log("info", "bus  disconnected  drives off")

    def close(self) -> None:
        """Stop threads and release the bus (process shutdown)."""
        try:
            self.disconnect()
        finally:
            self._closing.set()

    # --------------------------------------------------------------- threads

    def _start_threads(self) -> None:
        with self._lock:
            if self._threads_started:
                return
            self._threads_started = True
        for name, target in (
            ("a6tune-heartbeat", self._heartbeat_loop),
            ("a6tune-state", self._state_loop),
            ("a6tune-scope", self._scope_loop),
        ):
            threading.Thread(target=target, name=name, daemon=True).start()

    def _heartbeat_loop(self) -> None:
        while not self._closing.wait(0.1):
            bus = self._bus
            if self._connected and bus is not None:
                try:
                    bus.heartbeat()
                except Exception:  # noqa: BLE001
                    pass

    def _state_loop(self) -> None:
        while not self._closing.is_set():
            try:
                self._emit(self.status())
            except Exception as exc:  # noqa: BLE001
                self._log("error", f"bus  status read failed  {exc}")
            self._closing.wait(0.05 if self._connected else 0.5)

    def _scope_loop(self) -> None:
        period = 0.01
        batch: Dict[str, Dict[str, List[float]]] = {}
        t_batch = self._now()
        count = 0
        next_t = time.monotonic()
        while not self._closing.is_set():
            next_t += period
            delay = next_t - time.monotonic()
            if delay > 0:
                self._closing.wait(delay)
            else:
                next_t = time.monotonic()
            if not self._connected or self._bus is None:
                batch, count = {}, 0
                continue
            try:
                snap = self._bus.snapshot()
            except Exception:  # noqa: BLE001
                continue
            by_slave = {a.position: a for a in snap.axes}
            self._watch_foreign_limits(snap, by_slave)
            if count == 0:
                t_batch = self._now()
            for axis in self._setup.axes:
                a = by_slave.get(axis.slave)
                rt = self._rt.get(axis.name)
                if a is None or rt is None:
                    continue
                k = (1.0 if axis.direction >= 0 else -1.0) / axis.counts_per_unit
                row = batch.setdefault(
                    axis.name, {"ferr": [], "torque_pct": [], "vel": [], "cmd": [], "pos": []}
                )
                # commanded and actual position on the same zero as the readout: the
                # session origin once armed, the display zero before that
                zero = (
                    rt.origin_counts
                    if rt.armed and rt.origin_counts is not None
                    else rt.zero_counts
                )
                row["cmd"].append(round((a.cmd_counts - zero) * k, 5))
                row["pos"].append(round((a.pos_counts - zero) * k, 5))
                row["ferr"].append(round(a.ferr_counts * k, 6))
                row["torque_pct"].append(
                    round(float(rt.profile.torque_pct(a.torque_raw)) * (1 if k > 0 else -1), 2)
                )
                row["vel"].append(round(a.vel_counts_s * k, 4))
                if axis.followers and rt.armed and rt.follower_origin_counts is not None:
                    fa = by_slave.get(axis.followers[0].slave)
                    if fa is not None:
                        rk = (a.pos_counts - rt.origin_counts) - axis.followers[0].direction * (
                            fa.pos_counts - rt.follower_origin_counts)
                        row.setdefault("racking", []).append(round(rk * k, 6))
            count += 1
            if count >= 10:
                self._emit({"type": "scope", "t0": t_batch, "dt": period, "axes": batch})
                batch, count = {}, 0

    def _gang_info(self, axis: AxisSetup, by_slave: Dict[int, AxisSnapshot]) -> Optional[Dict[str, Any]]:
        """The second drive of a ganged axis as the status shows it: enabled,
        fault, its limit inputs (as ends of the axis) and racking
        now and at its peak, in axis units. None for a normal axis."""
        if not axis.followers:
            return None
        f = axis.followers[0]
        fa = by_slave.get(f.slave)
        out: Dict[str, Any] = {
            "slave": f.slave, "direction": f.direction, "enabled": False, "fault": False, "error": "",
            "racking": None, "racking_peak": None, "racking_limit": axis.racking_limit,
            "limits": {"neg": False, "pos": False},
        }
        if fa is not None:
            out.update(enabled=fa.enabled, fault=fa.fault, error=self._name_ends(fa.last_error),
                       limits=axis_ends(fa.limit_active, drive_signs(axis)[1][1]))
        fn = getattr(self._bus, "gang_status", None)
        if callable(fn):
            try:
                st = fn(axis.slave)
                k = (1.0 if axis.direction >= 0 else -1.0) / axis.counts_per_unit
                if st.get("offsets_latched"):
                    out["racking"] = round(float(st["racking_counts"]) * k, 6)
                out["racking_peak"] = round(abs(float(st["racking_peak_counts"]) * k), 6)
            except Exception:  # noqa: BLE001 - status must not fail on this
                pass
        return out

    def _core_reads_other_drives(self) -> bool:
        return self.backend == "rt"

    def _foreign_inputs(self, axis: AxisSetup) -> List[Tuple[LimitInput, int]]:
        """Inputs on another drive that this process has to watch itself."""
        out: List[Tuple[LimitInput, int]] = []
        if self._core_reads_other_drives():
            return out
        for inp in axis.limit_inputs:
            other = foreign_slave(inp)
            if other is not None and other != axis.slave:
                out.append((inp, other))
        return out

    def _limit_state(
        self, axis: AxisSetup, own: AxisSnapshot, by_slave: Dict[int, AxisSnapshot]
    ) -> Dict[str, bool]:
        """Which ends of the axis have an active limit input, on any drive."""
        limits = {"neg": False, "pos": False}
        for slave, sign, _ in drive_signs(axis):
            drive = own if slave == axis.slave else by_slave.get(slave)
            if drive is not None:
                ends = axis_ends(drive.limit_active, sign)
                limits = {side: limits[side] or ends[side] for side in limits}
        for inp, other in self._foreign_inputs(axis):
            src = by_slave.get(other)
            if src is None:
                continue
            if bool((src.di_word >> inp.bit) & 1) == bool(inp.active_high):
                if inp.side in ("neg", "both"):
                    limits["neg"] = True
                if inp.side in ("pos", "both"):
                    limits["pos"] = True
        return limits

    def _name_ends(self, text: str) -> str:
        """The core names a limit stop by the drive's counts ("limit slave 0
        neg"). People read it as an end of the axis, so say which axis and end."""
        def name(m: "re.Match[str]") -> str:
            for axis in self._setup.axes:
                for slave, sign, _ in drive_signs(axis):
                    if slave == int(m.group(2)):
                        if m.group(3) == "both":
                            return f"{m.group(1)}{slave}, {axis.name}"
                        side = m.group(3) if sign > 0 else OTHER_END[m.group(3)]
                        return f"{m.group(1)}{slave}, {axis.name} {'negative' if side == 'neg' else 'positive'} end"
            return m.group(0)

        return re.sub(r"(limit (?:input )?slave )(\d+) (neg|pos|both)\b", name, str(text or ""))

    def _watch_foreign_limits(
        self, snap: BusSnapshot, by_slave: Dict[int, AxisSnapshot]
    ) -> None:
        """Stop motion into a limit switch that the core cannot see."""
        if snap.stop_latched:
            return
        for axis in self._setup.axes:
            foreign = self._foreign_inputs(axis)
            own = by_slave.get(axis.slave)
            if not foreign or own is None or not own.busy:
                continue
            sign = 1.0 if axis.direction >= 0 else -1.0
            vel = own.vel_counts_s * sign
            for inp, other in foreign:
                src = by_slave.get(other)
                if src is None:
                    continue
                if bool((src.di_word >> inp.bit) & 1) != bool(inp.active_high):
                    continue
                creep = 1.5 * self._creep_speed(axis)
                into = (
                    (inp.side == "neg" and vel < 0)
                    or (inp.side == "pos" and vel > 0)
                    or (inp.side == "both" and abs(vel) > creep)
                )
                if into:
                    try:
                        self._bus.stop_all(
                            f"limit {axis.name} {inp.side} ({inp.label or 'input'} on slave {other})"
                        )
                    except Exception:  # noqa: BLE001
                        pass
                    return

    # ---------------------------------------------------------------- status

    def status(self) -> Dict[str, Any]:
        tune = self._tune
        event: Dict[str, Any] = {
            "type": "state",
            "t": self._now(),
            "connected": self._connected,
            "sim": self._ifname.startswith(SIM_PREFIX) if self._connected else False,
            "interface": self._ifname if self._connected else "",
            "backend": self.backend,
            "fallback": self.backend == "fake" and bool(self.fallback_reason),
            "fallback_reason": self.fallback_reason,
            "bus": {
                "in_op": False,
                "cycle_us": self._cycle_override or self._setup.cycle_us,
                "wkc_ok": False,
                "jitter_us_max": 0.0,
                "jitter_us_rms": 0.0,
                "stop_latched": False,
                "stop_reason": "",
                "stop_slave": None,
            },
            "axes": [],
            "alarms": [],
            "tune": {
                "running": tune.running,
                "run_id": tune.run_id,
                "phase": tune.phase,
                "axis": tune.axis,
            },
            "apply": self._apply_view(),
            "fast_capture": (
                {"axis": self._fast.axis, "cycle_us": self._fast.cycle_us} if self._fast.owner else None
            ),
        }
        if not self._connected or self._bus is None:
            return event
        try:
            snap = self._bus.snapshot()
        except Exception as exc:  # noqa: BLE001
            event["bus"]["stop_reason"] = f"status unavailable: {exc}"
            return event
        event["sim"] = bool(snap.sim)
        event["bus"] = {
            "in_op": snap.in_op,
            "cycle_us": snap.cycle_us,
            "wkc_ok": snap.wkc_ok,
            "jitter_us_max": snap.jitter_us_max,
            "jitter_us_rms": snap.jitter_us_rms,
            "stop_latched": snap.stop_latched,
            "stop_reason": self._name_ends(snap.stop_reason),
            "stop_slave": stop_slave(snap),  # the drive whose fault latched it, else None
        }
        brake_state: Dict[int, bool] = {}
        extra_fn = getattr(self._bus, "snapshot_extra", None)
        if callable(extra_fn):
            try:
                extra = extra_fn() or {}
                # False = the cyclic loop runs without real-time scheduling.
                event["bus"]["realtime"] = bool(extra.get("rt_scheduled", True))
                event["bus"]["realtime_note"] = str(extra.get("rt_note", ""))
                brake_state = {
                    pos: bool(v.get("brake_released")) for pos, v in (extra.get("axes") or {}).items()
                }
                event["io"] = self._io_view(extra.get("io") or [])
            except Exception:  # noqa: BLE001
                pass
        by_slave = {a.position: a for a in snap.axes}
        for axis in self._setup.axes:
            a = by_slave.get(axis.slave)
            rt = self._rt.get(axis.name)
            if a is None or rt is None:
                continue
            sign = 1.0 if axis.direction >= 0 else -1.0
            k = sign / axis.counts_per_unit
            zero = rt.origin_counts if rt.armed and rt.origin_counts is not None else rt.zero_counts
            limits = self._limit_state(axis, a, by_slave)
            gang = self._gang_info(axis, by_slave)
            for side in ("neg", "pos"):
                if limits[side] != rt.limits[side]:
                    self._emit(
                        {
                            "type": "limit",
                            "axis": axis.name,
                            "side": side,
                            "active": limits[side],
                            "t": event["t"],
                        }
                    )
            rt.limits = limits
            # A parameter write (manual or by the tuner) disables the drive
            # for a moment on purpose; a fault is never on purpose.
            cycling = rt.writing or tune.running
            if rt.armed and (a.fault or (not a.enabled and not cycling)):
                rt.armed = False  # the drive dropped out: the origin is no longer trusted
                rt.error = a.last_error or ("drive fault" if a.fault else "drive disabled")
                self._log("error", line(axis.name, "drive off", f"drive {axis.slave}", rt.error))
            elif rt.armed and gang is not None and (gang["fault"] or (not gang["enabled"] and not cycling)):
                rt.armed = False
                rt.error = gang["error"] or (
                    f"second drive (slave {gang['slave']}) " + ("in fault" if gang["fault"] else "disabled")
                )
                self._log("error", line(axis.name, "drive off", f"drive {axis.slave}", rt.error))
            event["axes"].append(
                {
                    "name": axis.name,
                    "slave": axis.slave,
                    "unit": axis.unit,
                    "profile_id": rt.profile.id,
                    "profile_name": rt.profile.name,
                    "tunable": rt.profile.has_gain_map(),
                    "armed": rt.armed,
                    "enabled": a.enabled,
                    "vertical": axis.vertical,
                    "brake": axis.vertical and has_brake(axis),
                    "brake_released": bool(brake_state.get(axis.slave, False)),
                    "fault": a.fault,
                    "pos": round((a.pos_counts - zero) * k, 6),
                    "origin": 0.0 if rt.armed else None,
                    "zero_set": bool(rt.armed and rt.zero_set),
                    "cmd": round((a.cmd_counts - zero) * k, 6),
                    "vel": round(a.vel_counts_s * k, 5),
                    "torque_pct": round(float(rt.profile.torque_pct(a.torque_raw)) * sign, 2),
                    "ferr": round(a.ferr_counts * k, 6),
                    "di": rt.profile.di_states(a.di_word),
                    "di_labels": rt.profile.di_labels(),
                    "limits": limits,
                    "travel": [-axis.travel_neg, axis.travel_pos],
                    "jog_range": list(self._jog_range(axis)),
                    "busy": a.busy,
                    "error": self._name_ends(rt.error or a.last_error),
                    "gang": None if gang is None else {k: v for k, v in gang.items() if k != "limits"},
                }
            )
        if snap.stop_latched and not self._last_stop:
            self._emit({"type": "stop", "reason": self._name_ends(snap.stop_reason), "t": event["t"]})
        self._last_stop = snap.stop_latched
        self._alarms.update(self._bus, snap, self._alarm_slaves())
        event["alarms"] = self._alarms.items()
        event["moved_together"] = self._moved_together(event["t"], snap)
        return event

    def _moved_together(self, t: float, snap: Any) -> List[Dict[str, Any]]:
        """Pairs of drives that turned together by hand, drives off (gang_detect).

        Only drives that are off, not armed and in no gang take part. The
        threshold is 0.15 mm (1 degree) of the drive's own axis setup."""
        busy = self._tune.running or bool(self._fast.owner)
        ganged: set = set()
        min_counts: Dict[int, float] = {}
        for axis in self._setup.axes:
            rt = self._rt.get(axis.name)
            if axis.followers or (rt is not None and rt.armed):
                ganged.add(axis.slave)
                ganged.update(f.slave for f in axis.followers)
            if axis.counts_per_unit > 0:
                min_counts[axis.slave] = abs(axis.counts_per_unit) * (0.15 if axis.unit == "mm" else 1.0)
        counts = {
            a.position: float(a.pos_counts)
            for a in snap.axes
            if not busy and not a.enabled and not a.fault and a.position not in ganged
        }
        with self._gang_detect_lock:
            self._gang_detect.feed(float(t), counts, min_counts)
            return self._gang_detect.pairs(float(t), exclude=ganged)

    def sim_push(self, slave: int, distance: float) -> None:
        """Simulator only: push a drive by hand (drive off), ``distance`` in
        the units of the axis on that drive (counts when no axis uses it).
        On ``sim://gantry`` drives 0 and 1 share a beam, so both move."""
        with self._lock:
            if not self._connected or self._bus is None or not self._ifname.startswith(SIM_PREFIX):
                raise ServiceError("hand push is a simulator feature")
            setter = getattr(self._bus, "sim_set_param", None)
            if not callable(setter):
                raise ServiceError("this simulator has no hand push (no real-time core)")
            if not isinstance(distance, (int, float)) or not math.isfinite(distance):
                raise ServiceError("distance must be a number")
            axis = next((a for a in self._setup.axes if a.slave == slave), None)
            counts = float(distance)
            if axis is not None:
                counts = float(distance) * axis.counts_per_unit * (1.0 if axis.direction >= 0 else -1.0)
            if abs(counts) > 5e7:
                raise ServiceError("push too far")
            try:
                setter(int(slave), "push", counts)
            except Exception as exc:  # noqa: BLE001
                raise ServiceError(f"hand push on drive {slave}: {exc}") from exc

    def _alarm_slaves(self) -> Dict[int, Tuple[str, DriveProfile]]:
        """Every drive of the setup: position -> (label, profile)."""
        out: Dict[int, Tuple[str, DriveProfile]] = {}
        for axis in self._setup.axes:
            rt = self._rt.get(axis.name)
            if rt is None:
                continue
            out[axis.slave] = (f"axis {axis.name}", rt.profile)
            for f in axis.followers:
                out[f.slave] = (f"axis {axis.name}, second drive", rt.profile)
        return out

    # ----------------------------------------------------------------- setup

    def _setup_file(self, interface: str) -> str:
        """Where the setup of this interface is saved (see setup_family)."""
        family = setup_family(interface)
        # setup.json is the real machine's; in a --sim session (own folder), the simulator's.
        if not interface or family == ("sim" if self._force_sim else "real"):
            return self.paths.setup_file
        return os.path.join(self.paths.config_dir, f"setup_{family}.json")

    def setup_for(self, interface: str) -> MachineSetup:
        """The saved setup to use on ``interface``: the present one when it is
        of the same family, else that family's own file, else an empty one.
        Drive power outputs only come along for the interface they were
        saved on (issue #31): every network card shares one family."""
        found = self._setup_for_family(interface)
        if found.power_outputs and found.interface and found.interface != interface:
            found = dataclasses.replace(found, power_outputs=[])
        return found

    def _setup_for_family(self, interface: str) -> MachineSetup:
        family = setup_family(interface)
        present = self._setup
        # Axes that name no interface yet (put there before any connect) fit any.
        if setup_family(present.interface) == family or (present.axes and not present.interface):
            return present
        saved = self._load_setup(self._setup_file(interface))
        if saved.axes and setup_family(saved.interface) == family:
            return saved
        return MachineSetup(interface=interface)

    def _load_setup(self, path: Optional[str] = None) -> MachineSetup:
        try:
            file = path or self.paths.setup_file
            with open(file, "r", encoding="utf-8") as fh:
                setup = setup_from_dict(json.load(fh))
            settle_sides(setup)  # connect says what is not certain
            return setup
        except FileNotFoundError:
            return MachineSetup()
        except Exception:  # noqa: BLE001 - a damaged file must not stop the app
            return MachineSetup()

    def get_setup(self) -> MachineSetup:
        return self._setup

    def put_setup(self, setup: MachineSetup) -> List[str]:
        if not isinstance(setup, MachineSetup):
            setup = setup_from_dict(dict(setup))
        warnings = validate_setup(setup)
        with self._lock:
            self._no_fast_capture()
            if self._tune.running:
                raise ServiceError("a tuning run is in progress")
            saved = self.setup_for(setup.interface or self._setup.interface)
            sent, setup = setup, copy.deepcopy(setup)
            notes = settle_sides(setup, saved)
            if self._connected:
                if any(rt.armed for rt in self._rt.values()):
                    raise ServiceError("disarm every axis before changing the setup")
                old = self._setup
                wired = [_switch_sig(a) for a in old.axes]
                structural = (
                    old.interface != setup.interface
                    or old.cycle_us != setup.cycle_us
                    # the second drive of a gantry axis included, and the way it
                    # runs: the core ties the two together at open
                    # (as sent, or as settled: an end that is not certain any
                    # more only makes a switch stop both ways)
                    or all([_switch_sig(a) for a in s.axes] != wired for s in (sent, setup))
                    # Fixed at open in the core (issue #31 review): the core
                    # would keep the old outputs while STOP reads the new.
                    or power_pairs(old) != power_pairs(setup)
                    or [_brake_sig(a) for a in old.axes] != [_brake_sig(a) for a in setup.axes]
                )
                if structural:
                    raise ServiceError(
                        "disconnect before changing the interface, cycle time, "
                        "drive assignment, limit inputs, drive power outputs or brake outputs"
                    )
            # The bus record belongs to the service: kept, whatever was sent.
            setup = dataclasses.replace(setup, bus_layout=list(saved.bus_layout))
            turned = self._connected and (
                [drive_signs(a) for a in self._setup.axes] != [drive_signs(a) for a in setup.axes])
            self._setup = setup
            _write_json(self._setup_file(setup.interface), setup_to_dict(setup))
            if turned:
                # Every drive is off. The core learns the new sides now and not
                # at the next arm, so the pages name the right end meanwhile.
                for a in setup.axes:
                    for slave, inputs in drive_limit_inputs(a, self._core_reads_other_drives()).items():
                        try:
                            self._bus.set_limit_inputs(slave, inputs)
                        except Exception as exc:  # noqa: BLE001 - arm sets them again, and refuses if it cannot
                            self._log("warn", line(a.name, "limit inputs not set yet", str(exc)))
        return warnings + notes

    def linuxcnc_configs(self) -> List[Dict[str, str]]:
        from .linuxcnc_import import find_configs  # noqa: PLC0415

        return find_configs()

    def import_linuxcnc(self, ini_path: str) -> MachineSetup:
        from .linuxcnc_import import import_ini  # noqa: PLC0415

        try:
            result = import_ini(ini_path)
        except (OSError, ValueError) as exc:
            raise ServiceError(f"could not import {ini_path}: {exc}") from exc
        self.last_import_warnings = list(result.warnings)
        for warning in result.warnings:
            self._log("warn", f"import  {warning}")
        setup = result.setup
        if not setup.interface:
            setup.interface = self._setup.interface
        return setup

    # ---------------------------------------------------------- axis helpers

    def _axis(self, name: str) -> AxisSetup:
        for axis in self._setup.axes:
            if axis.name == name:
                return axis
        raise NotFound(f"unknown axis {name!r}")

    def _require(self, name: str) -> Tuple[AxisSetup, _AxisRuntime, _LockedBus]:
        if not self._connected or self._bus is None:
            raise ServiceError("not connected")
        axis = self._axis(name)
        return axis, self._rt[axis.name], self._bus

    def _snap(self, slave: int) -> Tuple[BusSnapshot, AxisSnapshot]:
        snap = self._bus.snapshot()
        for a in snap.axes:
            if a.position == slave:
                return snap, a
        raise ServiceError(f"slave {slave} is not on the bus")

    def _io(self, axis: AxisSetup, rt: _AxisRuntime, cfg: Any = None, bus: Any = None) -> StandaloneTuneIO:
        kind: Any = StandaloneTuneIO
        extra: Dict[str, Any] = {}
        if axis.followers:
            from .engine.gang import GangTuneIO  # noqa: PLC0415

            kind, extra = GangTuneIO, {"follower": axis.followers[0]}
        return kind(
            bus if bus is not None else _MoveGate(self, self._stops),
            axis,
            rt.profile,
            rt.origin_counts if rt.armed else None,
            cfg,
            backup_fn=lambda label, notes, _a=axis.name: self._save_backup(_a, label, notes),
            state_dir=self.paths.state_dir,
            disable_settle_s=self._disable_settle_s,
            **extra,
        )

    def _no_gang(self, axis: str, what: str) -> None:
        if self._axis(axis).followers:
            raise ServiceError(
                f"{what} does not work on a ganged axis yet (axis {axis} has two drives)"
            )

    @staticmethod
    def _creep_speed(axis: AxisSetup) -> float:
        """Speed for leaving a limit switch (axis units per second)."""
        return min(1.0, 0.02 * axis.max_vel)

    def _no_tune(self) -> None:
        if self._tune.running:
            raise ServiceError("a tuning run is in progress: cancel it first")
        self._no_head_to_head()

    def _no_head_to_head(self) -> None:
        owner = self._h2h_owner
        if owner and owner != threading.get_ident():
            raise ServiceError("an engine compare is running: stop it first")
        self._no_fast_capture()

    def _no_fast_capture(self) -> None:
        owner = self._fast.owner
        if owner and owner != threading.get_ident():
            raise ServiceError(f"a fast capture is running on axis {self._fast.axis}: stop it first")

    def _no_readout(self) -> None:
        if self._readout_axis:
            raise ServiceError(
                f"a rigidity readout is running on axis {self._readout_axis}: wait for it to finish"
            )

    # -------------------------------------------------------- manual control

    @staticmethod
    def _drives(setup: AxisSetup) -> List[int]:
        """Every drive of an axis: its own, then a ganged axis' second drive."""
        return [setup.slave] + [f.slave for f in setup.followers]

    @staticmethod
    def _forget_origin(rt: _AxisRuntime) -> None:
        rt.zero_counts = rt.origin_counts if rt.origin_counts is not None else rt.zero_counts
        if rt.follower_origin_counts is not None:
            rt.follower_zero_counts = rt.follower_origin_counts
        rt.armed = False
        rt.origin_counts = None
        rt.follower_origin_counts = None

    def _gang_gains_differ(self, setup: AxisSetup, rt: _AxisRuntime) -> List[str]:
        """Writable tuning roles that differ between the two drives of a ganged
        axis (by raw drive value). Read-only roles may differ and are left out."""
        if not setup.followers or not rt.profile.has_gain_map():
            return []
        io = self._io(setup, rt)
        lead, lf = io.read_params()
        foll, ff = io.read_follower_params()
        if lf or ff:
            raise ServiceError(
                f"axis {setup.name}: cannot read the gains of both drives ({lf or ff})"
            )
        by_key = rt.profile.param_by_key
        cpu = setup.counts_per_unit
        out = []
        for role in lead:
            if role not in foll or not io.is_writable(role):
                continue
            defn = by_key[io._roles[role]]
            if defn.to_raw(float(lead[role]), cpu) != defn.to_raw(float(foll[role]), cpu):
                out.append(role)
        return sorted(out)

    def _switch_off(self, setup: AxisSetup, rt: _AxisRuntime, why: str) -> bool:
        """Disable an axis (a ganged axis through its first drive: the core
        takes both off), clear its soft limits and forget its origin. When the
        disable fails, stop the whole bus and say the drive may still be on.
        True when the disable went through."""
        ok = True
        try:
            self._bus.disable(setup.slave)
        except Exception as exc:  # noqa: BLE001
            ok = False
            try:
                self._bus.stop_all(f"{why}: disable failed")
            except Exception:  # noqa: BLE001 - nothing more to try from here
                pass
            rt.error = (
                f"{why}. The drive could not be switched off ({exc}) and may still be "
                "powered: use the machine E-stop."
            )
            self._log("error", f"{setup.name}  {rt.error}")
        for slave in self._drives(setup):
            try:
                self._bus.set_soft_limits(slave, None, None)
            except Exception:  # noqa: BLE001
                pass
        self._forget_origin(rt)
        return ok

    def _arm_noise_check(
        self, setup: AxisSetup, rt: _AxisRuntime, limit_pct: Optional[float]
    ) -> str:
        """Listen to a drive that was just switched on, and switch it off again
        if it screams.

        Gains that are far too high make a drive oscillate the moment it is
        enabled, before any move could be measured. This watches the standstill
        torque for ARM_NOISE_WATCH_S with the tuner's rest-noise measure
        (engine/tracking.py) and refuses the arm above the limit. A vertical
        axis is left powered (it could fall): it is armed with ``rt.error``
        set, and the returned warning text is shown by the page.

        A capture that fails is only waved through when nothing else is
        moving: arm refuses while another axis plays, so a failure here is a
        real capture fault.
        """
        limit = ARM_NOISE_LIMIT_PCT if limit_pct is None else float(limit_pct)
        if not (math.isfinite(limit) and limit > 0):
            return ""
        bus, name = self._bus, setup.name
        drives = self._drives(setup)
        try:
            capture = bus.capture(ARM_NOISE_WATCH_S, drives)
            t = np.asarray(capture.t, dtype=float)
            fs = 1.0 / float(np.median(np.diff(t))) if t.size > 2 else 1e6 / (self._cycle_override or self._setup.cycle_us)
            noise = None
            for slave in drives:  # a ganged axis: the louder side counts
                tq = np.asarray(rt.profile.torque_pct(np.asarray(capture.torque[slave], dtype=float)))
                # The command stands still for the whole capture.
                n = rest_torque_noise(np.zeros(tq.size), tq, fs)
                if n is not None and (noise is None or n > noise):
                    noise = n
        except Exception as exc:  # noqa: BLE001
            busy = False
            try:
                busy = any(a.busy for a in bus.snapshot().axes) or any(
                    r.job is not None for r in self._rt.values()
                )
            except Exception:  # noqa: BLE001
                busy = True
            if busy:
                self._switch_off(setup, rt, f"arm of axis {name} refused")
                raise ServiceError(
                    f"axis {name}: could not check the torque noise after enable ({exc}) "
                    "while another axis moves. Drive switched off. Arm again with all axes stationary."
                ) from exc
            self._log("warn", f"{name}  armed  could not check the torque noise after enable ({exc})")
            return ""
        if noise is None or noise <= limit:
            return ""
        what = (
            f"axis {name} is noisy at standstill: torque noise {noise:.1f} % of rated, "
            f"limit {limit:g} %. Gains too high."
        )
        fix = (
            "Restore a backup or lower the gains under Drive parameters with the drive off, "
            "then arm again."
        )
        if setup.vertical:
            warning = (
                f"{what} Left powered and armed because the axis is vertical. Support it, "
                f"then disarm. {fix}"
            )
            rt.error = (
                f"noisy at standstill: torque noise {noise:.1f} % (limit {limit:g} %), "
                "left powered because the axis is vertical"
            )
            self._log("error", warning)
            return warning
        off = self._switch_off(
            setup, rt, f"switched off after enable: torque noise {noise:.1f} % (limit {limit:g} %)"
        )
        if off:
            rt.error = f"switched off after enable: torque noise {noise:.1f} % (limit {limit:g} %)"
            self._log("error", f"{what} Drive switched off.")
            raise ServiceError(f"{what} Drive switched off. {fix}")
        raise ServiceError(f"{what} {rt.error}")

    def arm(self, axis: str, noise_limit_pct: Optional[float] = None) -> Dict[str, Any]:
        """Enable the drive and make this spot the origin. ``noise_limit_pct``
        overrides ARM_NOISE_LIMIT_PCT for this call (0 = no check).

        Returns ``{"warning": text}`` when the axis was armed with a problem
        the page should show (a noisy vertical axis), else ``{}``. The axis
        only counts as armed once the noise check has passed, and the motion
        lock is held for the whole arm so nothing starts in between.
        """
        setup, rt, bus = self._require(axis)
        self._no_tune()
        self._no_readout()
        if not self._motion.acquire(blocking=False):
            raise ServiceError("another move is running. Arm when it has finished")
        self._arming = axis
        try:
            self._no_fast_capture()  # one may have started since the check above
            return self._arm_locked(axis, setup, rt, bus, noise_limit_pct)
        finally:
            self._arming = ""
            self._motion.release()

    def _arm_locked(
        self, axis: str, setup: AxisSetup, rt: _AxisRuntime, bus: "_LockedBus",
        noise_limit_pct: Optional[float],
    ) -> Dict[str, Any]:
        snap, a = self._snap(setup.slave)
        if snap.stop_latched:
            raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
        moving = [x.position for x in snap.axes if x.busy]
        jobs = [n for n, r in self._rt.items() if r.job is not None]
        if moving or jobs:
            raise ServiceError(
                "another axis is moving. Arm when it has stopped"
                + (f" ({', '.join(jobs)})" if jobs else "")
            )
        differ = self._gang_gains_differ(setup, rt)
        if differ:
            raise ServiceError(
                f"axis {axis}: the two drives hold different gains ({', '.join(differ)}). "
                "Restore a backup or the gains before the last run, then arm."
            )
        problems = self._reset_faults(self._drives(setup))
        if problems:
            rt.error = " ".join(problems)
            raise ServiceError(f"could not arm axis {axis}: {rt.error}")
        try:
            bus.enable(setup.slave)
        except Exception as exc:  # noqa: BLE001
            rt.error = str(exc)
            raise ServiceError(f"could not enable axis {axis}: {exc}") from exc
        try:
            a = self._arm_setup_limits(setup, rt, bus)
        except Exception as exc:  # noqa: BLE001
            self._switch_off(setup, rt, f"arm of axis {axis} failed")
            if not rt.error:
                rt.error = f"arm failed: {exc}"
            if isinstance(exc, ServiceError):
                raise
            raise ServiceError(f"could not arm axis {axis}: {exc}. Drive switched off.") from exc
        warning = self._arm_noise_check(setup, rt, noise_limit_pct)
        snap, a_now = self._snap(setup.slave)
        if snap.stop_latched or not a_now.enabled:
            # A stop (or a fault) switched the axis off during the noise check.
            self._forget_origin(rt)
            raise ServiceError(f"axis {axis} was switched off while arming and is not armed")
        rt.armed = True
        rt.zero_set = False  # Position step: the user still has to set zero here
        limits = self._limit_state(setup, a, {x.position: x for x in self._bus.snapshot().axes})
        if limits["neg"] or limits["pos"]:
            self._log(
                "warn",
                line(axis, "limit input active", "jog away from the switch only",
                     f"max {self._creep_speed(setup):.3g} {setup.unit}/s"),
            )
        self._log("info", line(axis, "armed", f"drive {setup.slave}", "origin at current position"))
        return {"warning": warning} if warning else {}

    def _arm_setup_limits(self, setup: AxisSetup, rt: _AxisRuntime, bus: "_LockedBus") -> AxisSnapshot:
        """Soft limits, limit inputs, trips and the origin of a just-enabled
        axis (and of its second drive). Leaves ``rt.armed`` False."""
        _, a = self._snap(setup.slave)
        origin = float(a.cmd_counts)
        ends = sorted(
            (
                origin - setup.direction * setup.travel_neg * setup.counts_per_unit,
                origin + setup.direction * setup.travel_pos * setup.counts_per_unit,
            )
        )
        bus.set_soft_limits(setup.slave, ends[0], ends[1])
        switches = drive_limit_inputs(setup, self._core_reads_other_drives())
        bus.set_limit_inputs(setup.slave, switches[setup.slave])
        bus.set_ferr_trip(setup.slave, setup.ferr_trip * setup.counts_per_unit)
        # Optional refinements of the real-time core (not part of MotionBus).
        dt = (self._cycle_override or self._setup.cycle_us) * 1e-6
        if hasattr(bus, "set_stop_decel"):
            bus.set_stop_decel(setup.slave, setup.max_accel * setup.counts_per_unit)
        if hasattr(bus, "set_stall"):
            # Stall ("obstruction") detector: judge the axis whenever the
            # command moves faster than about 0.25 units/s.
            bus.set_stall(setup.slave, max(16.0, STALL_MIN_MOVE * setup.counts_per_unit))
        if hasattr(bus, "set_limit_creep"):
            bus.set_limit_creep(
                setup.slave,
                1.5 * self._creep_speed(setup) * setup.counts_per_unit * dt,
                LIMIT_ESCAPE_DISTANCE * setup.counts_per_unit,
            )
        for f in setup.followers:
            # The core moves this drive with the axis' own, times its sign:
            # its window is the same one, seen from its own counts.
            _, fa = self._snap(f.slave)
            f_origin = float(fa.cmd_counts)
            f_ends = sorted(f_origin + f.direction * (e - origin) for e in ends)
            bus.set_soft_limits(f.slave, f_ends[0], f_ends[1])
            bus.set_limit_inputs(f.slave, switches[f.slave])
            bus.set_ferr_trip(f.slave, setup.ferr_trip * setup.counts_per_unit)
            if hasattr(bus, "set_stop_decel"):
                bus.set_stop_decel(f.slave, setup.max_accel * setup.counts_per_unit)
            if hasattr(bus, "set_stall"):
                bus.set_stall(f.slave, max(16.0, STALL_MIN_MOVE * setup.counts_per_unit))
            if hasattr(bus, "set_limit_creep"):
                bus.set_limit_creep(
                    f.slave,
                    1.5 * self._creep_speed(setup) * setup.counts_per_unit * dt,
                    LIMIT_ESCAPE_DISTANCE * setup.counts_per_unit,
                )
            rt.follower_origin_counts = f_origin
        rt.origin_counts = origin
        rt.armed = False
        rt.error = ""
        return a

    def disarm(self, axis: str) -> None:
        setup, rt, bus = self._require(axis)
        self._no_tune()
        _, a = self._snap(setup.slave)
        if a.busy:
            raise ServiceError(f"axis {axis} is moving: stop it first")
        bus.disable(setup.slave)  # a ganged axis: the core switches both off
        for slave in self._drives(setup):
            bus.set_soft_limits(slave, None, None)
        self._forget_origin(rt)
        self._log("info", line(axis, "disarmed", f"drive {setup.slave}"))

    def rebase_gang(self, axis: str) -> Dict[str, Any]:
        """Take the racking reference of a ganged axis again from where both
        drives stand now. Only with both drives off and at rest, and only after
        the user has squared the axis: the old racking is logged and returned."""
        setup, rt, bus = self._require(axis)
        self._no_tune()
        if not setup.followers:
            raise BadRequest(f"axis {axis} has no second drive")
        fn = getattr(self._bus, "rebase_gang", None)
        if not callable(fn):
            raise ServiceError("this bus cannot re-take the racking reference")
        on = {x.position: x for x in self._bus.snapshot().axes}
        for slave in self._drives(setup):
            x = on.get(slave)
            if x is None or x.enabled or x.busy:
                raise ServiceError(f"axis {axis}: switch both drives off before re-taking the reference")
        info = self._gang_info(setup, on) or {}
        before = info.get("racking")
        fn(setup.slave)
        self._log(
            "warn",
            line(axis, "racking reference set", f"was {before} {setup.unit}"),
        )
        return {"racking_before": before}

    def jog(self, axis: str, distance: float, speed: Optional[float] = None, hold: bool = False) -> None:
        """Jog by ``distance``. With ``hold`` the sign of ``distance`` is the
        direction and the move runs to the travel window's edge, for as long
        as the caller renews the lease (``jog_keep``); see JOG_HOLD_LEASE_S."""
        setup, rt, bus = self._require(axis)
        self._no_tune()
        if not rt.armed or rt.origin_counts is None:
            raise ServiceError(f"axis {axis} is not armed")
        if self._arming:
            raise ServiceError(f"axis {self._arming} is being armed")
        distance = float(distance)
        if distance == 0.0 or not math.isfinite(distance):
            raise BadRequest("jog distance must be a non-zero number")
        snap, a = self._snap(setup.slave)
        if snap.stop_latched:
            raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
        if a.busy:
            raise ServiceError(f"axis {axis} is already moving")
        sign = 1.0 if setup.direction >= 0 else -1.0
        k = sign / setup.counts_per_unit
        pos = (a.cmd_counts - rt.origin_counts) * k
        # The jog range, not the tuning window: jogging is how the axis gets
        # to where the window goes (issue #13).
        lo, hi = self._jog_range(setup)
        if hold:  # START hold-to-move jog
            target = hi if distance > 0 else lo
            if abs(target - pos) < 1e-3:
                raise ServiceError(
                    f"axis {axis} is at the {'positive' if distance > 0 else 'negative'} end of its "
                    f"jog range ({hi:g} {setup.unit} from zero): set zero here to go further"
                )
            distance = target - pos
        else:  # END hold-to-move jog
            target = pos + distance
        if not (lo - 1e-9 <= target <= hi + 1e-9):
            raise ServiceError(
                f"jog to {target:.3f} {setup.unit} is outside the jog range "
                f"[{lo:g}, {hi:g}] (now at {pos:.3f})"
            )
        # Slow unless asked, and never fast: the app has no homing and no
        # idea what is next to the axis.
        cap = JOG_MAX_FRACTION * setup.max_vel
        v = abs(float(speed)) if speed else JOG_DEFAULT_SPEED
        v = min(v, cap)
        limits = self._limit_state(setup, a, {x.position: x for x in snap.axes})
        if limits["neg"] and limits["pos"]:
            v = min(v, self._creep_speed(setup))
            self._log("warn", line(axis, "limit input active", f"jog speed limited to {v:.3g} {setup.unit}/s"))
        elif limits["neg"] and distance < 0:
            raise ServiceError(f"axis {axis}: negative limit input is active")
        elif limits["pos"] and distance > 0:
            raise ServiceError(f"axis {axis}: positive limit input is active")
        if v <= 0:
            raise ServiceError("jog speed must be positive")
        traj = scurve_move(
            a.cmd_counts,
            rt.origin_counts + target / k,
            v * setup.counts_per_unit,
            setup.max_accel * setup.counts_per_unit,
            setup.max_jerk * setup.counts_per_unit,
            snap.cycle_us * 1e-6,
        )
        # The core checks every sample against the soft limits: open them to
        # the jog range for this move only. The tuning window is put back as
        # soon as the jog ends, so every other move is held to it again.
        try:
            self._set_soft_window(setup, rt, bus, lo, hi)
            handle = bus.play({setup.slave: traj}, pre_s=0.0, post_s=0.05,
                              capture_slaves=[setup.slave])
        except Exception as exc:  # noqa: BLE001
            self._restore_soft_window(setup, rt, bus)
            raise ServiceError(f"jog refused: {exc}") from exc
        rt.job = handle
        rt.error = ""
        rt.hold_until = time.monotonic() + JOG_HOLD_LEASE_S if hold else 0.0

        def watch() -> None:
            try:
                if hold:  # START hold lease: ramp down when the page stops renewing
                    while not handle.done():
                        if rt.job is handle and rt.hold_until and time.monotonic() > rt.hold_until:
                            handle.abort("user")
                            break
                        time.sleep(0.01)
                # END hold lease
                capture = wait_play(handle, None, traj.size * snap.cycle_us * 1e-6)
                if capture.aborted and capture.abort_reason not in ("user", "user stop"):
                    rt.error = f"jog stopped: {capture.abort_reason}"
                    self._log("warn", f"{axis}  jog stopped  {capture.abort_reason}")
            except Exception as exc:  # noqa: BLE001
                rt.error = f"jog failed: {exc}"
            finally:
                if rt.job is handle:
                    rt.job = None
                    rt.hold_until = 0.0
                    self._restore_soft_window(setup, rt, bus)

        threading.Thread(target=watch, name="a6tune-jog", daemon=True).start()

    def jog_keep(self, axis: str) -> bool:
        """Renew a hold-to-move jog's lease. False when no held jog is running."""
        rt = self._rt.get(axis)
        if rt is None or rt.job is None or rt.job.done() or not rt.hold_until:
            return False
        rt.hold_until = time.monotonic() + JOG_HOLD_LEASE_S
        return True

    def release_jog(self, axis: str) -> None:
        """The jog button was let go: ramp the axis down (drive stays on)."""
        rt = self._rt.get(axis)
        job = rt.job if rt is not None else None
        if job is None or job.done():
            return
        job.abort("user")

    @staticmethod
    def _jog_range(setup: AxisSetup) -> Tuple[float, float]:
        """How far a jog may go from the zero, in axis units (JOG_RANGE)."""
        r = JOG_RANGE.get(setup.unit, JOG_RANGE["mm"])
        return -r, r

    def _set_soft_window(self, setup: AxisSetup, rt: _AxisRuntime, bus: Any, lo: float, hi: float) -> None:
        """Core soft limits of an armed axis (and its second drive) at
        [lo, hi] axis units from its zero."""
        origin = rt.origin_counts
        if origin is None:
            return
        cpu = setup.counts_per_unit
        ends = sorted((origin + setup.direction * lo * cpu, origin + setup.direction * hi * cpu))
        bus.set_soft_limits(setup.slave, ends[0], ends[1])
        for f in setup.followers:
            if rt.follower_origin_counts is None:
                continue
            f_ends = sorted(rt.follower_origin_counts + f.direction * (e - origin) for e in ends)
            bus.set_soft_limits(f.slave, f_ends[0], f_ends[1])

    def _restore_soft_window(self, setup: AxisSetup, rt: _AxisRuntime, bus: Any) -> None:
        """Back to the tuning window after a jog. Nothing to do once the axis
        was disarmed (a stop clears its soft limits itself)."""
        if not rt.armed or rt.origin_counts is None:
            return
        try:
            self._set_soft_window(setup, rt, bus, -setup.travel_neg, setup.travel_pos)
        except Exception as exc:  # noqa: BLE001 - the bus may be closing
            self._log("warn", line(setup.name, "tuning window NOT restored", str(exc)))

    def set_window(self, axis: str, travel_neg: float, travel_pos: float) -> Dict[str, Any]:
        """Set the tuning window of an axis: how far a run may move it each
        way from its zero. Saved with the setup. Allowed with the axis armed
        (the zero stays where it is), refused while it moves or a run is going."""
        try:
            neg, pos = float(travel_neg), float(travel_pos)
        except (TypeError, ValueError):
            raise BadRequest("window sizes must be numbers") from None
        if not (math.isfinite(neg) and math.isfinite(pos)) or neg < 0 or pos < 0:
            raise BadRequest("window sizes must be 0 or more on both sides")
        if neg + pos <= 0:
            raise BadRequest("window must be larger than 0")
        with self._lock:
            self._no_fast_capture()
            if self._tune.running:
                raise ServiceError("a tuning run is in progress")
            current = self._axis(axis)
            rt = self._rt.get(axis)
            if rt is not None and rt.job is not None and not rt.job.done():
                raise ServiceError(f"axis {axis} is moving")
            setup = copy.deepcopy(self._setup)
            for a in setup.axes:
                if a.name == axis:
                    a.travel_neg, a.travel_pos = neg, pos
            warnings = validate_setup(setup)
            self._setup = setup
            _write_json(self._setup_file(setup.interface), setup_to_dict(setup))
            new = self._axis(axis)
            if self._connected and self._bus is not None and rt is not None:
                self._restore_soft_window(new, rt, self._bus)
        self._log("info", line(axis, "tuning window", f"-{neg:g} to +{pos:g} {current.unit} from zero"))
        return {"warnings": [w for w in warnings if w.startswith(f"axis {axis}:")]}

    def recenter(self, axis: str) -> None:
        """Make the axis' present position the new origin and centre its
        travel window there, without switching the drive off. For walking an
        axis away from an end stop: jog to the window edge, set it here, go on.
        Refused while it moves, while a run is going, or with a stop latched."""
        setup, rt, bus = self._require(axis)
        self._no_tune()
        if not rt.armed or rt.origin_counts is None:
            raise ServiceError(f"axis {axis} is not armed")
        snap, a = self._snap(setup.slave)
        if snap.stop_latched:
            raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
        if a.busy or (rt.job is not None and not rt.job.done()):
            raise ServiceError(f"axis {axis} is moving")
        self._arm_setup_limits(setup, rt, bus)
        rt.armed = True
        rt.zero_set = True
        self._log("info", line(axis, "zero set", "tuning window around the current position"))

    def stop_jog(self, axis: str) -> None:
        """Ramp down the jog in flight on ``axis``, if there is one. The drive
        stays on and nothing latches. Used when the window that jogged goes away."""
        rt = self._rt.get(axis)
        job = rt.job if rt is not None else None
        if job is None or job.done():
            return
        job.abort("user")
        self._log("warn", f"{axis}  jog stopped  its window closed")

    def last_window_closed(self) -> None:
        """A tuning run does not depend on a window; say so once in the log."""
        state = self._tune
        if not (state.running or self._h2h_owner):
            return
        event = {"type": "log", "level": "warn", "message": "window  last one closed  the run continues"}
        if state.running:
            self._emit_run(state, event)  # kept with the run
        else:
            self._log(event["level"], event["message"])

    def wait_idle(self, timeout: float = 30.0) -> bool:
        """Block until no axis is moving (tests, CLI). True when idle."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self._connected or self._bus is None:
                return True
            jobs = any(rt.job is not None for rt in self._rt.values())
            if not jobs and not any(a.busy for a in self._bus.snapshot().axes):
                return True
            time.sleep(0.005)
        return False

    def stop(self, source: str = "") -> None:
        """The Stop button (and Esc): halt every axis, then switch the drives off.

        ``source`` says where the stop came from (``button``, ``esc``,
        ``quit``, ``cli``, ``mcp``, ...: runlog.STOP_SOURCES). It goes into the
        stop's log line only; the latched stop reason stays "user stop".

        1. Every moving axis ramps down at its own deceleration (the core does
           this in the cyclic thread, within one cycle of this call) and the
           stop latches, so nothing can start again until it is cleared.
        2. As soon as every axis stands still (at most STOP_SETTLE_S), every
           drive the snapshot shows on (armed or not) is switched off and
           disarmed; a ganged axis through its first drive. A drive is never switched
           off while it still moves: that would let the axis coast.
        3. Only then are a running tune, compare or readout told to stop, so
           their restore writes find the drives already off and never try to
           re-enable one.

        A vertical axis stays powered and holding, because switching it off
        could let it fall, unless its setup says it has a brake (``brake``,
        issue #26): then it is switched off like the others and the brake
        holds it. The stop band offers a key to switch a held one off. It is named in the log; disarm it by hand once it
        is supported. The machine's E-stop is still the real stop.
        """
        fast = self._fast
        who = stop_source(source)
        with self._stop_gate:
            self._stops += 1  # first of all: no job starts another move from here on
            self._stop_presses += 1
        if fast.owner:
            fast.stop_reason = "user stop"  # first: the reopened bus latches it again
        if self._connected and self._bus is not None:
            try:
                self._bus.stop_all("user stop")
            except Exception:
                if not fast.owner:
                    raise
                # The bus is closing between two cycles, with every drive off.
                self._log("warn", line("stop", who, "fast capture ended", "drives off"))
                fast.cancel.set()
                return
            deadline = time.monotonic() + STOP_SETTLE_S
            while time.monotonic() < deadline:
                try:
                    if not any(a.busy for a in self._bus.snapshot().axes):
                        break
                except Exception:  # noqa: BLE001 - keep going: the drives must still be switched off
                    break
                time.sleep(0.005)
            held = []
            try:
                on = {x.position: x.enabled for x in self._bus.snapshot().axes}
            except Exception:  # noqa: BLE001 - unknown: switch off every axis
                on = None
            for name, rt in list(self._rt.items()):
                try:
                    axis = self._axis(name)
                except Exception:  # noqa: BLE001
                    continue
                # Any drive that is on, armed or not (an arm that failed half
                # way, a tune that left it on): the snapshot decides.
                powered = rt.armed or on is None or any(on.get(s, False) for s in self._drives(axis))
                if not powered:
                    continue
                if axis.vertical and not has_brake(axis):
                    held.append(name)
                    continue
                try:
                    self._bus.disable(axis.slave)  # a ganged axis: both drives
                    for slave in self._drives(axis):
                        self._bus.set_soft_limits(slave, None, None)
                except Exception as exc:  # noqa: BLE001 - try every axis
                    self._log("error", f"stop  {name}  NOT switched off  {exc}")
                    rt.error = f"stop could not switch the drive off ({exc}). The drive may still be powered: use the machine E-stop"
                    continue
                self._forget_origin(rt)
            self._log(
                "warn",
                line("stop", who, "motion halted", "drives off and disarmed",
                     f"{', '.join(held)} still powered and holding (vertical)" if held else ""),
            )
        else:
            # Nothing to stop, but say that a stop was asked for and by what:
            # a stop nobody remembers pressing has to be traceable (issue #25).
            if fast.owner:  # a fast capture between two openings of the bus
                self._log("warn", line("stop", who, "fast capture ended", "drives off"))
            else:
                self._log("info", line("stop", who, "not connected", "nothing to stop"))
        self._tune.cancel.set()
        self._readout_cancel.set()
        self._h2h_cancel.set()
        fast.cancel.set()

    def clear_stop(self) -> None:
        """Clear the stop latch, then reset every drive that is in alarm and
        off, so the drives are ready too. Raises (after clearing the latch)
        when a drive stays in alarm: that one needs a look. The server runs
        the two halves on different pools: clear_latch() is quick."""
        self.clear_latch()
        self.reset_after_clear()

    def clear_latch(self) -> None:
        """Clear the stop latch only (no SDO, no waiting)."""
        if not self._connected or self._bus is None:
            raise ServiceError("not connected")
        with self._stop_gate:
            self._stops += 1  # a limit, a drive fault or an E-stop ends a job for good as well
        self._bus.clear_stop()
        self._fast.stop_reason = ""
        self._last_stop = False
        self._restore_racking_limits()

    def reset_after_clear(self) -> None:
        """The second half of Clear stop: reset drives in alarm that are off,
        unless something is still running (then say so in the log)."""
        if not self._connected or self._bus is None:
            return
        jobs = any(r.job is not None for r in self._rt.values())
        if (self._tune.running or self._readout_axis or self._h2h_owner or self._fast.owner or jobs
                or not self._motion.acquire(blocking=False)):
            # Something is still winding down: leave its drives alone.
            if any(a.fault for a in self._bus.snapshot().axes):
                self._log("info", "stop  cleared  drives in alarm not reset, a move is still ending. "
                          "Reset alarm, or arm the axis.")
            return
        try:
            problems = self._reset_faults(self._all_drives())
        finally:
            self._motion.release()
        if problems:
            raise ServiceError("Stop cleared. " + " ".join(problems))

    def reset_faults(self) -> None:
        """Reset every drive that is in alarm and off (the "Reset alarm" button)."""
        if not self._connected or self._bus is None:
            raise ServiceError("not connected")
        self._no_tune()
        self._no_readout()
        if any(r.job is not None for r in self._rt.values()) or any(a.busy for a in self._bus.snapshot().axes):
            raise ServiceError("an axis is moving. Reset when it has stopped")
        if not self._motion.acquire(blocking=False):
            raise ServiceError("an axis is moving. Reset when it has stopped")
        try:
            problems = self._reset_faults(self._all_drives())
        finally:
            self._motion.release()
        if problems:
            raise ServiceError(" ".join(problems))

    def _all_drives(self) -> List[int]:
        return [s for axis in self._setup.axes for s in self._drives(axis)]

    def _reset_faults(self, slaves: Sequence[int]) -> List[str]:
        """Fault-reset each of these drives that is in alarm and off, and log
        what it was. Returns one sentence per drive still in alarm after it:
        the reset failed, or the alarm came straight back."""
        bus = self._bus
        if bus is None:
            return []
        by_slave = {a.position: a for a in bus.snapshot().axes}
        labels = self._alarm_slaves()
        problems: List[str] = []
        done: List[int] = []
        for slave in slaves:
            a = by_slave.get(slave)
            if a is None or not a.fault or a.enabled or slave not in labels:
                continue
            label, profile = labels[slave]
            alarm = self._alarms.get(slave)
            codes = alarm.codes if alarm is not None and alarm.read_done else profile.read_fault(bus, slave)
            what = fault_words(codes)
            self._alarms.mark_reset(slave)
            try:
                bus.fault_reset(slave)
            except Exception as exc:  # noqa: BLE001 - try every drive
                self._alarms.mark_reset(slave, False)
                problems.append(f"Drive {slave} ({label}) is still in alarm after a reset: {what}. ({exc})")
                continue
            done.append(slave)
            self._log("info", f"alarm  reset  drive {slave}  {label}  {what}")
        if done:
            time.sleep(FAULT_RECHECK_S)  # an alarm that comes straight back is the one that matters
            by_slave = {a.position: a for a in bus.snapshot().axes}
            for slave in done:
                a = by_slave.get(slave)
                if a is not None and a.fault:
                    codes = labels[slave][1].read_fault(bus, slave)
                    what = fault_words(codes)
                    problems.append(
                        f"Drive {slave} ({labels[slave][0]}) went back into alarm right after the reset: {what}. "
                        "Check the code on the drive's display, the wiring, the power and the bus timing."
                    )
        return problems

    def _restore_racking_limits(self) -> None:
        # A racking stop during the travel check leaves the halved limit in the
        # core (it refuses to loosen while latched): put the setup value back.
        set_limit = getattr(self._bus, "set_racking_limit", None)
        if callable(set_limit):
            for axis in self._setup.axes:
                if axis.followers:
                    try:
                        set_limit(axis.slave, axis.racking_limit * axis.counts_per_unit)
                    except Exception as exc:  # noqa: BLE001
                        self._log("warn", f"{axis.name}  racking limit  NOT restored  {exc}")

    # ------------------------------------------------------ drive parameters

    def read_params(self, axis: str) -> Dict[str, Any]:
        setup, rt, bus = self._require(axis)
        values, failed = rt.profile.read_params(bus, setup.slave, setup.counts_per_unit)
        return {
            "params": values,
            "schema": rt.profile.schema(setup.unit),
            "failed": failed,
            "profile": rt.profile.describe(),
        }

    def _backup_family(self) -> str:
        """Which kind of machine the session is on: "real", "sim", "gantry" or "io"."""
        return setup_family(self._setup.interface or "")

    def _backup_dir(self, axis: str) -> str:
        """Backups of an axis. The real machine, the standard simulator and the
        gantry simulator each keep their own folder (like their setups), so a
        simulator opened from the normal app never writes into the real
        machine's backups (issue #30)."""
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", axis) or "axis"
        family = self._backup_family()
        if family == ("sim" if self._force_sim else "real") or not self._setup.interface:
            root = self.paths.backups_dir
        else:
            root = self.paths.backups_dir + "_" + family
        return os.path.join(root, safe)

    def _check_backup_family(self, backup_id: str, data: Dict[str, Any]) -> None:
        """Refuse a backup saved on the other kind of machine. Backups from
        before this check carry no interface and are allowed."""
        saved = data.get("interface")
        if saved and saved != self._backup_family():
            raise ServiceError(
                f"backup {backup_id} is from the {saved} machine, this session is the {self._backup_family()} machine"
            )

    def _backup_params(self, axis: str, backup_id: str) -> Dict[str, float]:
        with open(os.path.join(self._backup_dir(axis), backup_id + ".json"), "r", encoding="utf-8") as fh:
            return dict(json.load(fh).get("params") or {})

    def _save_backup(self, axis: str, label: str, notes: str = "") -> str:
        """Read the full parameter set and store it. Returns the backup id."""
        setup, rt, bus = self._require(axis)
        values, failed = rt.profile.read_params(bus, setup.slave, setup.counts_per_unit)
        if not values:
            raise ServiceError(f"backup failed: no parameter of axis {axis} could be read")
        # A run widens 0x6065 while it tunes and saves its result backup before
        # putting it back. Store the window the axis normally has, so restoring
        # that backup never leaves the wide tuning window on the drive.
        key = rt.profile.ferr_window_key
        marker = os.path.join(self.paths.state_dir, f"ferr_window_{axis}.json")
        if key and key in values and os.path.isfile(marker):
            try:
                with open(marker, "r", encoding="utf-8") as fh:
                    values[key] = float(json.load(fh)["prior"])
                notes = (notes + "; " if notes else "") + "0x6065 stored as before the run (widened while tuning)"
            except Exception:  # noqa: BLE001 - keep what the drive has
                pass
        followers = []
        for f in setup.followers:
            fvalues, ffailed = rt.profile.read_params(bus, f.slave, setup.counts_per_unit)
            if not fvalues:
                raise ServiceError(f"backup failed: no parameter of drive {f.slave} (axis {axis}) could be read")
            followers.append({"slave": f.slave, "params": fvalues, "unread": ffailed})
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", label).strip("_") or "backup"
        base = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe}"
        folder = self._backup_dir(axis)
        backup_id, n = base, 1
        while os.path.exists(os.path.join(folder, backup_id + ".json")):
            n += 1
            backup_id = f"{base}_{n}"
        _write_json(
            os.path.join(folder, backup_id + ".json"),
            {
                "id": backup_id,
                "created": datetime.now().isoformat(timespec="seconds"),
                "label": label,
                "notes": notes,
                "axis": axis,
                "slave": setup.slave,
                "profile": rt.profile.id,
                "interface": self._backup_family(),
                "counts_per_unit": setup.counts_per_unit,
                "params": values,
                "unread": failed,
                **({"followers": followers} if followers else {}),
            },
        )
        return backup_id

    def _write_checked(
        self, axis: str, values: Dict[str, float], label: str, backup: bool = True,
        follower_values: Optional[Dict[str, float]] = None, _in_run: bool = False,
        before: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """Write to the axis' drive, and on a ganged axis to its second drive
        too: ``values`` there unless ``follower_values`` names its own."""
        setup, rt, bus = self._require(axis)
        if not _in_run:
            self._no_tune()
        by_key = rt.profile.param_by_key
        if follower_values and not setup.followers:
            raise BadRequest(f"axis {axis} has no second drive")
        unknown = [k for k in values if k not in by_key]
        if unknown:
            raise BadRequest(f"unknown parameter(s): {', '.join(sorted(unknown))}")
        readonly = [k for k in values if not by_key[k].writable]
        if readonly:
            raise BadRequest(f"read-only parameter(s): {', '.join(sorted(readonly))}")
        clean: Dict[str, float] = {}
        for key, value in values.items():
            try:
                number = float(value)
            except (TypeError, ValueError):
                raise BadRequest(f"{key}: not a number") from None
            defn = by_key[key]
            if not math.isfinite(number) or not defn.min <= number <= defn.max:
                raise BadRequest(
                    f"{key} = {value} is outside the allowed range {defn.min:g}..{defn.max:g}"
                )
            clean[key] = number
        fclean: Optional[Dict[str, float]] = None
        if setup.followers:
            fclean = dict(clean)
            for key, value in (follower_values or {}).items():
                if key not in by_key or not by_key[key].writable:
                    raise BadRequest(f"{key}: unknown or read-only parameter (second drive)")
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    raise BadRequest(f"{key}: not a number (second drive)") from None
                defn = by_key[key]
                if not math.isfinite(number) or not defn.min <= number <= defn.max:
                    raise BadRequest(
                        f"{key} = {value} (second drive) is outside the allowed range {defn.min:g}..{defn.max:g}"
                    )
                fclean[key] = number
        _, a = self._snap(setup.slave)
        if a.busy:
            raise ServiceError(f"axis {axis} is moving. Write when it has stopped")
        if fclean is not None and any(fclean.get(k) != v for k, v in clean.items()):
            # The two drives would end with different gains. Never leave such
            # a pair powered: switch it off first. A vertical axis cannot be
            # switched off safely, so the write is refused there instead.
            try:
                on = {x.position: x.enabled for x in self._bus.snapshot().axes}
            except Exception:  # noqa: BLE001
                on = {s: True for s in self._drives(setup)}
            if any(on.get(s, True) for s in self._drives(setup)):
                if setup.vertical:
                    raise ServiceError(
                        f"axis {axis}: this write gives the two drives different gains. "
                        "Refused on a powered vertical axis: lower it onto a stop, "
                        "disarm, then write again."
                    )
                if not self._switch_off(setup, rt, f"axis {axis}: different gains on its two drives"):
                    raise ServiceError(f"axis {axis}: could not switch the pair off before the write")
                self._log(
                    "warn",
                    line(axis, "drives off", "different gains written to the two drives"),
                )
        backup_id = self._save_backup(axis, label, "before a parameter write") if backup else ""
        if before is None:  # the old values, for the log
            before = self._backup_params(axis, backup_id) if backup_id else {}
        rt.writing = True
        left_off = False
        try:
            io = self._io(setup, rt)
            if fclean is not None:
                result = io.write_profile_params(clean, follower_by_key=fclean)
            else:
                result = io.write_profile_params(clean)
        except ReenableError as exc:
            # The values are on the drive; only switching it back on failed.
            # With a stop latched that is what should happen: the drive stays
            # off (a vertical axis on its brake) and the write counts as done
            # (issue #27: putting gains back after STOP was called a failure).
            if not self._stop_latched_now():
                if setup.followers:
                    self._gang_write_failed(setup, rt, str(exc))
                raise ServiceError(
                    f"parameter write failed: {exc} (backup {backup_id} holds the values "
                    "that were on the drive before this write)"
                ) from exc
            result = dict(exc.result)
            left_off = True
            self._switch_off(setup, rt, f"axis {axis}: stop latched during a parameter write")
            self._log("warn", line(axis, "drive left off", "stop latched", "values written"))
        except Exception as exc:  # noqa: BLE001
            if setup.followers:
                self._gang_write_failed(setup, rt, str(exc))
            raise ServiceError(
                f"parameter write failed: {exc} (backup {backup_id} holds the values "
                "that were on the drive before this write)"
            ) from exc
        finally:
            rt.writing = False
        if setup.followers and result["failed"]:
            self._gang_write_failed(
                setup, rt, "; ".join(f"{k}: {e}" for k, e in result["failed"])
            )
        fresh, _ = rt.profile.read_params(bus, setup.slave, setup.counts_per_unit)
        out = {
            "params": fresh,
            "backup_id": backup_id,
            "written": result["written"],
            "failed": [{"key": k, "error": e} for k, e in result["failed"]],
            "left_off": left_off,
        }
        for key in result["written"]:
            for slave, new in ((s, v) for s, v in (
                (setup.slave, clean.get(key)),
                (setup.followers[0].slave if setup.followers else None, (fclean or clean).get(key)),
            ) if s is not None and v is not None):
                defn = by_key[key]
                self._log("info", write_line(axis, slave, param_ref(defn.label, defn.index, defn.sub), before.get(key),
                                             float(new), setup.unit if defn.scale == AXIS_UNIT else defn.unit))
        if result["failed"]:
            self._log(
                "error",
                line(axis, "write failed", f"drive {setup.slave}",
                     *(f"{k}: {e}" for k, e in result["failed"])),
            )
        return out

    def _stop_latched_now(self) -> bool:
        try:
            return bool(self._bus.snapshot().stop_latched)
        except Exception:  # noqa: BLE001 - unknown: not latched, so the error is reported
            return False

    def _gang_write_failed(self, setup: AxisSetup, rt: _AxisRuntime, why: str) -> None:
        """A write that failed on one drive of a ganged axis may leave the two
        sides with different gains. Never leave such a pair powered: switch
        both off (through the first drive) and disarm. A vertical axis is left
        holding, with the error on it."""
        try:
            on = {x.position: x.enabled for x in self._bus.snapshot().axes}
        except Exception:  # noqa: BLE001
            on = {}
        if not any(on.get(s, True) for s in self._drives(setup)):
            # Already off (the gang IO switches the pair off itself): say why.
            rt.armed = False
            rt.error = (
                f"a parameter write failed on one drive ({why}): the two sides may differ. "
                "Both drives are off. Restore a backup before arming again."
            )
            self._log("error", f"{setup.name}  {rt.error}")
            return
        if setup.vertical:
            rt.error = (
                f"a parameter write failed on one drive ({why}): the two sides may differ. "
                "Left powered because the axis is vertical: support it and disarm."
            )
            self._log("error", f"{setup.name}  {rt.error}")
            return
        self._switch_off(setup, rt, f"a parameter write failed on one drive ({why})")
        if not rt.error:
            rt.error = (
                f"switched off: a parameter write failed on one drive ({why}), so the two "
                "sides may hold different gains. Restore a backup before arming."
            )
        self._log("error", f"{setup.name}  {rt.error}")

    def write_params(self, axis: str, values: Dict[str, float]) -> Dict[str, Any]:
        if not values:
            raise BadRequest("no values given")
        self._no_readout()
        return self._write_checked(axis, dict(values), "pre_write")

    def list_backups(self, axis: str) -> List[Dict[str, Any]]:
        self._axis(axis)
        folder = self._backup_dir(axis)
        out: List[Dict[str, Any]] = []
        if not os.path.isdir(folder):
            return out
        for name in sorted(os.listdir(folder), reverse=True):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(folder, name), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:  # noqa: BLE001
                continue
            out.append(
                {
                    "id": data.get("id", name[:-5]),
                    "created": data.get("created", ""),
                    "label": data.get("label", ""),
                    "notes": data.get("notes", ""),
                    "profile": data.get("profile", ""),
                }
            )
        return out

    # ------------------------------------------------------- compare (A/B)

    def _backup_data(self, axis: str, backup_id: str) -> Dict[str, Any]:
        self._axis(axis)
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", backup_id or ""):
            raise BadRequest("bad backup id")
        try:
            with open(os.path.join(self._backup_dir(axis), backup_id + ".json"), "r", encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            raise NotFound(f"no backup {backup_id!r} for axis {axis}") from None

    def save_backup(self, axis: str, label: str) -> Dict[str, Any]:
        """Keep what is on the drive now under a name, as a candidate to compare or return to."""
        label = (label or "").strip() or "Saved from the drive"
        data = self._backup_data(axis, self._save_backup(axis, label, "saved by hand"))
        return {k: data.get(k, "") for k in ("id", "created", "label", "notes", "profile")}

    def export_preset(self, axis: str, backup_id: str) -> Dict[str, Any]:
        from .compare import preset_from_backup  # noqa: PLC0415

        return preset_from_backup(axis, self._backup_data(axis, backup_id))

    def import_presets(self, axis: str, path: str) -> List[Dict[str, Any]]:
        """Read LinuxCNC tuning-tab presets (one JSON file, or a folder of them) in as backups.

        Only parameters this drive profile knows and can write are kept. The
        files are read, never changed.
        """
        setup, rt, _ = self._require(axis)
        path = os.path.expanduser((path or "").strip())
        if os.path.isdir(path):
            files = sorted(os.path.join(path, n) for n in os.listdir(path) if n.lower().endswith(".json"))
        elif os.path.isfile(path):
            files = [path]
        else:
            raise BadRequest(f"{path or 'that path'} is not a file or folder on this PC")
        by_key = rt.profile.param_by_key
        out: List[Dict[str, Any]] = []
        for file in files:
            try:
                with open(file, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                raw = data["params"]
                params = {k: float(v) for k, v in raw.items()
                          if k in by_key and by_key[k].writable and not isinstance(v, bool)}
            except Exception:  # noqa: BLE001 - not a preset file
                continue
            if not params:
                continue
            if data.get("axis") and str(data["axis"]) != axis:
                continue
            name = str(data.get("name") or os.path.splitext(os.path.basename(file))[0])
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "preset"
            backup_id = f"preset_{safe}"
            _write_json(
                os.path.join(self._backup_dir(axis), backup_id + ".json"),
                {
                    "id": backup_id, "created": str(data.get("created") or ""), "label": name,
                    "notes": f"imported from {file}", "axis": axis, "slave": setup.slave,
                    "profile": rt.profile.id, "counts_per_unit": setup.counts_per_unit,
                    "params": params, "unread": [],
                },
            )
            out.append({"id": backup_id, "created": str(data.get("created") or ""), "label": name,
                        "notes": f"imported from {file}", "profile": rt.profile.id})
        if not out:
            raise BadRequest(f"no tuning preset for axis {axis} found in {path}")
        self._log("info", f"{axis}  presets imported  {len(out)}  {path}")
        return out

    def compare(self, axis: str, candidates: List[str], repeats: int = 3,
                reference: Optional[str] = None, _since: Optional[int] = None) -> Dict[str, Any]:
        """Play the same test move on each saved gain set and score them. See compare.py.

        ``reference`` is the candidate whose noise at standstill the others
        are held against (default: what is on the drive at the start). Every
        scored move and the result are saved under ``compare/`` in the data
        folder; the result names the folder in ``files``. STOP ends it, also
        when the stop is cleared before the next move.
        """
        from .compare import run_compare  # noqa: PLC0415

        gate = _MoveGate(self, self._stops if _since is None else _since)
        self._no_gang(axis, "Compare")
        with self._lock:
            self._no_tune()
            self._no_readout()
            self._check_tunable(TuneRequest(axes=[axis], dry_run=True))
        labels = {b["id"]: b["label"] or b["id"] for b in self.list_backups(axis)}
        cands = []
        for cid in candidates:
            if cid != "current" and cid not in labels:
                raise NotFound(f"no backup {cid!r} for axis {axis}")
            cands.append({"id": cid, "label": "On the drive" if cid == "current" else labels[cid]})

        def measure() -> Dict[str, Any]:
            out = self.test_move([axis], _since=gate._since)
            return out["measurements"][0]

        def restore(bid: str) -> None:
            self.restore_backup(axis, bid, _backup=False)

        def progress(label: str, step: int, of: int) -> None:
            self._emit({"type": "compare.progress", "axis": axis, "message": label, "step": step, "of": of, "t": self._now()})

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = os.path.join(self.paths.data_dir, "compare", re.sub(r"[^A-Za-z0-9._-]+", "_", f"{stamp}_{axis}"))
        saved = {"ok": True}

        def record(cand_id: str, label: str, n: int, m: Dict[str, Any]) -> None:
            # Keep every capture: the mill's first Compare kept only the means.
            if not saved["ok"]:
                return
            try:
                name = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{cand_id}_move{n:02d}.json")
                _write_json(os.path.join(folder, name), jsonable({"candidate": cand_id, "label": label, "move": n, **m}))
            except Exception as exc:  # noqa: BLE001 - a full disk must not stop the compare
                saved["ok"] = False
                self._log("error", f"{axis}  compare  captures NOT saved  {exc}")

        # The tuner's own rest-noise numbers: a set that a tune would refuse
        # cannot win a Compare either.
        quiet = settings_for()
        self._log("info", line(axis, "compare", "start", *(c["label"] for c in cands)))
        try:
            result = run_compare(
                axis, cands, int(repeats),
                snapshot=lambda label: self._save_backup(axis, label, "before a compare"),
                restore=restore, still_wanted=gate.check,
                measure=measure, progress=progress, reference=reference,
                noise_ratio=quiet["rest_noise_max_ratio"], noise_floor_pct=quiet["rest_noise_floor_pct"],
                record=record,
            )
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        except RuntimeError as exc:
            raise ServiceError(str(exc)) from None
        finally:
            self._emit({"type": "compare.progress", "axis": axis, "message": "", "step": 0, "of": 0, "t": self._now()})
        result["files"] = ""
        if saved["ok"]:
            try:
                # The last trace of each set is already in its own move file.
                slim = {**result, "candidates": [
                    {k: v for k, v in row.items() if k not in ("trace", "spectrum")} for row in result["candidates"]]}
                _write_json(os.path.join(folder, "result.json"), jsonable(slim))
                result["files"] = folder
            except Exception as exc:  # noqa: BLE001
                self._log("error", f"{axis}  compare  result NOT saved  {exc}")
        self._log("info", f"{axis}  compare  finished  {result['reason']}")
        return jsonable(result)

    def head_to_head(self, axis: str, contenders: Any, repeats: int = 3) -> Dict[str, Any]:
        """Tune with each engine from the same start, then Compare. See headtohead.py.
        STOP ends it, also when the stop is cleared at once."""
        from .engine.algorithms import available  # noqa: PLC0415
        from .headtohead import check_contenders, run_head_to_head  # noqa: PLC0415

        self._no_gang(axis, "Engine compare")
        try:
            cands = check_contenders(contenders, [a["id"] for a in available()])
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        if not 1 <= int(repeats) <= 10:
            raise BadRequest("repeats must be between 1 and 10")
        with self._lock:
            self._no_tune()
            self._no_readout()
            for c in cands:
                self._check_tunable(TuneRequest(axes=[axis],
                                                options={**c["options"], "algorithm": c["algorithm"]}))
            self._h2h_owner = threading.get_ident()
            self._h2h_cancel.clear()
            gate = _MoveGate(self, self._stops)

        def tune(c: Dict[str, Any]) -> Dict[str, Any]:
            gate.check()
            run_id = self.start_tune(TuneRequest(axes=[axis],
                                                 options={**c["options"], "algorithm": c["algorithm"]}), _since=gate._since)
            while not self.wait_tune(1.0):
                pass
            run = self.get_run(run_id)
            res = (run.get("summary") or {}).get(axis) or {}
            return {"run_id": run_id, "status": res.get("status") or run.get("status", ""),
                    "message": res.get("reason") or run.get("error", "")}

        def progress(label: str, step: int, of: int) -> None:
            self._emit({"type": "h2h.progress", "axis": axis, "message": label, "step": step, "of": of, "t": self._now()})

        self._log("info", line(axis, "engine compare", "start", *(c["label"] for c in cands)))
        try:
            result = run_head_to_head(
                axis, cands, int(repeats),
                snapshot=lambda label: self._save_backup(axis, label, "engine compare"),
                restore=lambda bid: self.restore_backup(axis, bid, _backup=False),
                tune=tune,
                judge=lambda ids, n: self.compare(axis, ids, n, reference=ids[0], _since=gate._since),  # ids[0] is the start
                cancelled=self._h2h_cancel.is_set,
                progress=progress,
            )
        except RuntimeError as exc:
            raise ServiceError(str(exc)) from None
        finally:
            self._h2h_owner = 0
            self._emit({"type": "h2h.progress", "axis": axis, "message": "", "step": 0, "of": 0, "t": self._now()})
        try:
            folder = os.path.join(self.paths.data_dir, "head_to_head")
            name = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{axis}.json"
            _write_json(os.path.join(folder, re.sub(r"[^A-Za-z0-9._-]+", "_", name)), jsonable(result))
        except Exception as exc:  # noqa: BLE001
            self._log("error", f"{axis}  engine compare  record NOT saved  {exc}")
        self._log("info", line(axis, "engine compare", "finished", result["error"]
                               or (f"lowest score {result['winner']}" if result["winner"] else "no clear winner")))
        return jsonable(result)

    # ------------------------------------------------- rigidity preset readout

    def rigidity_readout(self, axis: str) -> Dict[str, Any]:
        """Step the drive's rigidity level and read back what it sets. See rigidity.py.

        Runs with the drive disabled and never moves anything. The drive is
        restored from a backup when it ends.
        """
        from .rigidity import run_readout, to_csv  # noqa: PLC0415

        self._no_gang(axis, "Rigidity readout")
        with self._lock:
            setup, rt, bus = self._require(axis)
            self._no_tune()
            self._no_readout()
            tm = rt.profile.tuning
            by_key = rt.profile.param_by_key
            if tm is None or not tm.stiffness_level or not tm.manual_mode or not tm.auto_modes:
                raise ServiceError(f"drive profile {rt.profile.id} names no rigidity level to read out")
            _, a = self._snap(setup.slave)
            if rt.armed or a.enabled:
                raise ServiceError(
                    f"disarm axis {axis} first: the readout switches on the drive's own gain "
                    "mode, not allowed with the motor powered"
                )
            self._readout_cancel.clear()
            self._readout_axis = axis
        cpu = setup.counts_per_unit
        level = by_key[tm.stiffness_level]

        def read() -> Dict[str, float]:
            return rt.profile.read_params(bus, setup.slave, cpu)[0]

        def write(values: Dict[str, float]) -> None:
            if self._snap(setup.slave)[1].enabled:
                raise ServiceError(f"axis {axis} became enabled: readout stopped")
            result = rt.profile.write_params(bus, setup.slave, values, cpu)
            if result["failed"]:
                raise ServiceError("; ".join(f"{k}: {e}" for k, e in result["failed"]))

        def restore(backup_id: str) -> None:
            result = self.restore_backup(axis, backup_id, _backup=False)
            if result["failed"]:
                raise ServiceError("; ".join(f"{f['key']}: {f['error']}" for f in result["failed"]))

        def progress(label: str, step: int, of: int) -> None:
            self._emit({"type": "rigidity.progress", "axis": axis, "message": label, "step": step, "of": of, "t": self._now()})

        self._log("info", f"{axis}  rigidity readout  start  drive {setup.slave} stays disabled")
        try:
            result = run_readout(
                axis,
                mode_key=tm.manual_mode, level_key=tm.stiffness_level, manual_value=tm.manual_mode_value,
                modes=tm.auto_modes, levels=range(int(level.min), int(level.max) + 1),
                read=read, write=write,
                snapshot=lambda label: self._save_backup(axis, label, "before a rigidity readout"),
                restore=restore,
                same=lambda k, x, y: by_key[k].to_raw(float(x), cpu) == by_key[k].to_raw(float(y), cpu),
                writable=lambda k: k in by_key and by_key[k].writable,
                progress=progress, cancelled=self._readout_cancel.is_set,
                settle_s=self._readout_settle_s,
            )
        finally:
            self._readout_axis = ""
        result["labels"] = {k: by_key[k].label for k in result["keys"]}
        result["units"] = {k: (setup.unit if by_key[k].scale == AXIS_UNIT else by_key[k].unit) for k in result["keys"]}
        result["profile"] = rt.profile.id
        result["simulated"] = str(self._setup.interface).startswith("sim://")
        result["created"] = datetime.now().isoformat(timespec="seconds")
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", axis) or "axis"
        base = os.path.join(self.paths.data_dir, "rigidity", f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe}")
        result["files"] = {"json": base + ".json", "csv": base + ".csv"}
        _write_json(base + ".json", result)
        with open(base + ".csv", "w", encoding="utf-8") as fh:
            fh.write(to_csv(result, result["labels"]))
        if result["restored"]:
            self._log("info", f"{axis}  rigidity readout  finished  {len(result['keys'])} parameters follow the level  drive restored")
        else:
            self._log(
                "error",
                f"{axis}  rigidity readout  drive NOT restored "
                f"({result['restore_error'] or str(len(result['not_restored'])) + ' parameter(s) differ'}). "
                f"Restore backup {result['backup_id']} under Drive parameters before arming the axis.",
            )
        return jsonable(result)

    def preview_gains(self, axis: str, backup_id: str = "", run_id: str = "", step: Optional[int] = None) -> List[Dict[str, Any]]:
        """What writing a backup, or the gains of one step of a run, would
        change: ``[{key, label, unit, old, new}]``, changed values only. Reads only."""
        setup, rt, _ = self._require(axis)
        by_key = rt.profile.param_by_key
        if backup_id:
            data = self._backup_data(axis, backup_id)
            self._check_backup_family(backup_id, data)
            if data.get("profile") and data["profile"] != rt.profile.id:
                raise ServiceError(f"backup {backup_id} is for drive profile {data['profile']}")
            want = dict(data.get("params") or {})
        else:
            roles = rt.profile.tuning.as_dict() if rt.profile.has_gain_map() else {}
            gains = feedback.gains_at(self.get_run(run_id), axis, step)
            want = {roles[r]: v for r, v in gains.items() if r in roles}
        now = self.read_params(axis)["params"]
        out = []
        for key, value in want.items():
            p = by_key.get(key)
            if p is None or not p.writable or value is None:
                continue
            cpu = setup.counts_per_unit
            if key in now and p.to_raw(float(value), cpu) == p.to_raw(float(now[key]), cpu):
                continue
            out.append({"key": key, "label": p.label, "unit": p.schema(setup.unit)["unit"], "old": now.get(key), "new": float(value)})
        return out

    def restore_backup(self, axis: str, backup_id: str, _backup: bool = True,
                       _in_run: bool = False) -> Dict[str, Any]:
        setup, rt, bus = self._require(axis)
        if _backup:
            self._no_readout()
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", backup_id or ""):
            raise BadRequest("bad backup id")
        path = os.path.join(self._backup_dir(axis), backup_id + ".json")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            raise NotFound(f"no backup {backup_id!r} for axis {axis}") from None
        self._check_backup_family(backup_id, data)
        if data.get("profile") and data["profile"] != rt.profile.id:
            raise ServiceError(
                f"backup {backup_id} is for drive profile {data['profile']}, "
                f"axis {axis} is {rt.profile.id}"
            )
        current, _ = rt.profile.read_params(bus, setup.slave, setup.counts_per_unit)
        by_key = rt.profile.param_by_key
        cpu = setup.counts_per_unit

        def differs(saved: Dict[str, Any], now: Dict[str, float]) -> Dict[str, float]:
            return {
                key: float(value)
                for key, value in saved.items()
                if key in by_key
                and by_key[key].writable
                and (
                    key not in now
                    or by_key[key].to_raw(float(value), cpu) != by_key[key].to_raw(now[key], cpu)
                )
            }

        saved = dict(data.get("params") or {})
        todo = differs(saved, current)
        ftodo: Optional[Dict[str, float]] = None
        if setup.followers:
            # A gang backup holds both drives; an older one-drive backup puts
            # the same values on both.
            fsaved = saved
            for row in data.get("followers") or []:
                if int(row.get("slave", -1)) == setup.followers[0].slave:
                    fsaved = dict(row.get("params") or {})
            fcurrent, _ = rt.profile.read_params(bus, setup.followers[0].slave, cpu)
            fdiff = differs(fsaved, fcurrent)
            keys = set(todo) | set(fdiff)
            todo = {k: float(saved[k]) for k in keys if k in saved and k in by_key and by_key[k].writable}
            ftodo = {k: float(fsaved[k]) for k in keys if k in fsaved and k in by_key and by_key[k].writable}
        elif data.get("followers"):
            raise ServiceError(
                f"backup {backup_id} was taken with a second drive on axis {axis}; "
                "set up the gang again before restoring it"
            )
        if not todo and not ftodo:
            return {"params": current, "backup_id": "", "restored": [], "failed": []}
        result = self._write_checked(axis, todo, "pre_restore", backup=_backup, follower_values=ftodo,
                                     _in_run=_in_run, before=current)
        result["restored"] = result.pop("written")
        self._log("info", f"{axis}  backup restored  drive {setup.slave}  {len(result['restored'])} parameters  {backup_id}")
        self._restored_by_hand(axis, backup_id, _in_run)
        return result

    def _restored_by_hand(self, axis: str, backup_id: str, in_run: bool) -> None:
        """A restore asked for while Apply changes is open (Restore previous
        gains, Drive parameters, an MCP proposal) answers it for that axis."""
        pending = self._apply
        if in_run or self._answering or not pending or axis not in pending["axes"]:
            return
        rest = {n: b for n, b in pending["axes"].items() if n != axis}
        with self._lock:
            if self._apply is pending:
                self._apply = {"run_id": pending["run_id"], "axes": rest} if rest else None
        self._record_apply(pending["run_id"], {axis: f"not applied, backup {backup_id} restored"},
                           "applied", bool(rest))
        self._emit({"type": "tune.apply", "run_id": pending["run_id"], "axes": {axis: "not applied"}})

    def _recover_ferr_windows(self) -> None:
        """Restore a 0x6065 window that a crashed run left widened."""
        folder = self.paths.state_dir
        if not os.path.isdir(folder):
            return
        for axis in self._setup.axes:
            marker = os.path.join(folder, f"ferr_window_{axis.name}.json")
            if not os.path.exists(marker):
                continue
            try:
                with open(marker, "r", encoding="utf-8") as fh:
                    prior = float(json.load(fh)["prior"])
                rt = self._rt[axis.name]
                key = rt.profile.ferr_window_key
                for slave in self._drives(axis):
                    result = rt.profile.write_params(
                        self._bus, slave, {key: prior}, axis.counts_per_unit
                    )
                    if result["failed"]:
                        raise RuntimeError(str(result["failed"]))
                os.remove(marker)
                self._log(
                    "warn",
                    line(axis.name, "0x6065 following error window", f"restored to {prior:g} {axis.unit}",
                         "left changed by an earlier run"),
                )
            except Exception as exc:  # noqa: BLE001
                self._log(
                    "error",
                    line(axis.name, "0x6065 following error window", "NOT restored after an earlier run",
                         f"{exc}. Check it under Drive parameters."),
                )

    # ---------------------------------------------------------------- tuning

    def _engine_config(self, axis: AxisSetup, req: TuneRequest) -> Tuple[Any, List[str]]:
        options = dict(self._engine_overrides)
        options.update(req.options or {})
        options.pop("algorithm", None)  # chosen in _make_engine, not an engine setting
        return config_for_axis(axis, req.dry_run, options)

    def algorithms(self) -> List[Dict[str, str]]:
        from .engine.algorithms import available  # noqa: PLC0415

        return available()

    def _check_in_window(self, axis: AxisSetup, rt: _AxisRuntime, snap: Any) -> None:
        """A run moves inside the tuning window around the zero: refuse one
        that would start from outside it (jogged away after Set zero here)."""
        if rt.origin_counts is None:
            return
        a = next((x for x in snap.axes if x.position == axis.slave), None)
        if a is None:
            return
        k = (1.0 if axis.direction >= 0 else -1.0) / axis.counts_per_unit
        pos = (a.cmd_counts - rt.origin_counts) * k
        eps = 1e-3
        if pos < -axis.travel_neg - eps or pos > axis.travel_pos + eps:
            raise ServiceError(
                f"axis {axis.name} is at {pos:+.3f} {axis.unit}, outside its tuning window "
                f"-{axis.travel_neg:g} to +{axis.travel_pos:g}: jog back inside it or set zero here"
            )

    def _check_tunable(self, req: TuneRequest) -> None:
        if not self._connected or self._bus is None:
            raise ServiceError("not connected")
        if not req.axes:
            raise BadRequest("no axes selected")
        if len(set(req.axes)) != len(req.axes):
            raise ServiceError("an axis is listed twice")
        if req.mode not in ("sequential", "simultaneous", "interpolation"):
            raise ServiceError(f"unknown mode {req.mode!r}")
        if req.mode == "interpolation":
            self._check_interpolation(req)
            return
        if req.mode == "simultaneous" and len(req.axes) > 1:
            ganged = [n for n in req.axes if self._axis(n).followers]
            if ganged:
                raise ServiceError(
                    f"axis {', '.join(ganged)} has two drives: tune it on its own "
                    "(sequential), not together with other axes"
                )
        from .engine.algorithms import factory_for  # noqa: PLC0415

        try:
            factory_for(str((req.options or {}).get("algorithm") or ""))
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        snap = self._bus.snapshot()
        if snap.stop_latched:
            raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
        for name in req.axes:
            axis, rt, _ = self._require(name)
            if not rt.armed:
                raise ServiceError(f"axis {name} is not armed")
            self._check_in_window(axis, rt, snap)
            if not req.dry_run and not rt.profile.has_gain_map():
                raise ServiceError(
                    f"axis {name}: no gain map for this drive ({rt.profile.name}). "
                    "Monitoring, jogging and dry runs work; tuning needs a drive profile "
                    "(docs/ADDING_A_DRIVE.md)"
                )
            try:
                self._engine_config(axis, req)
            except OptionError as exc:
                raise BadRequest(f"axis {name}: {exc}") from None
            except (TypeError, ValueError) as exc:
                raise ServiceError(f"axis {name}: {exc}") from exc

    # ------------------------------------------- two axes together (measure)

    def _check_interpolation(self, req: TuneRequest) -> None:
        """Two armed linear axes, nothing written. See engine/interp_run.py."""
        from .engine.interp_run import InterpolationError, check_pair  # noqa: PLC0415

        if req.parent_run:
            raise BadRequest("a circle run cannot be a re-tune")
        try:
            check_pair([self._axis(n) for n in req.axes], req.options)
        except InterpolationError as exc:
            raise BadRequest(str(exc)) from None
        snap = self._bus.snapshot()
        if snap.stop_latched:
            raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
        for name in req.axes:
            _, rt, _ = self._require(name)
            if not rt.armed or rt.origin_counts is None:
                raise ServiceError(f"axis {name} is not armed")
            if (req.options or {}).get("match") and not rt.profile.has_gain_map():
                raise ServiceError(
                    f"axis {name}: no gain map for this drive ({rt.profile.name}). "
                    "Measuring works; matching writes gains and needs a drive profile"
                )

    def _match_gains(self, names: Sequence[str], state: "_TuneState", pair_name: str,
                     backups: Dict[str, str]) -> Any:
        """Read/write access to the two drives for the matching stage. A
        backup of each drive is saved before its first write."""
        from .engine.interp_run import GainAccess  # noqa: PLC0415
        from .engine.matcher import ROLES  # noqa: PLC0415

        axes = [self._require(n) for n in names]

        def io(i: int) -> Any:
            axis, rt, _ = axes[i]
            return self._io(axis, rt)

        def read(i: int) -> Dict[str, float]:
            values, failed = io(i).read_params()
            need = [r for r in ROLES if r in failed]
            if need:
                raise ServiceError(f"axis {names[i]}: could not read {', '.join(need)}")
            return {k: float(v) for k, v in values.items()
                    if k in ROLES + ("speed_ff_source",) and v is not None}

        def write(i: int, values: Dict[str, float]) -> Dict[str, float]:
            axis, rt, _ = axes[i]
            if axis.name not in backups:
                backups[axis.name] = self._save_backup(axis.name, f"before_match_{pair_name}",
                                                       "before lag matching")
            before = read(i)
            rt.writing = True
            try:
                result = io(i).write_params(values)
            finally:
                rt.writing = False
            if result["failed"]:
                raise ServiceError(f"axis {axis.name}: write failed: "
                                   + "; ".join(f"{k}: {e}" for k, e in result["failed"]))
            for role, new in result["values"].items():
                key = rt.profile.tuning.as_dict().get(role, role)
                defn = rt.profile.param_by_key.get(key)
                ref = param_ref(defn.label, defn.index, defn.sub) if defn else role
                self._log_run(state, "info", write_line(axis.name, axis.slave, ref, before.get(role), new,
                                                        getattr(defn, "unit", "") or ""))
            return dict(result["values"])

        def limits(i: int, role: str) -> Tuple[float, float]:
            return io(i).param_limits(role)

        def writable(i: int, role: str) -> bool:
            return io(i).is_writable(role)

        return GainAccess(read, write, limits, writable)

    def _pair(self, names: Sequence[str]) -> List[Any]:
        from .engine.interp_run import PairAxis  # noqa: PLC0415

        snap = self._bus.snapshot()
        by = {a.position: a for a in snap.axes}
        out = []
        for name in names:
            axis, rt, _ = self._require(name)
            a = by.get(axis.slave)
            if a is None:
                raise ServiceError(f"slave {axis.slave} is not on the bus")
            if rt.armed and rt.origin_counts is not None:
                out.append(PairAxis(axis, float(rt.origin_counts), float(a.cmd_counts)))
            else:  # Start arms it where it sits: that point becomes its zero
                out.append(PairAxis(axis, float(a.pos_counts), float(a.pos_counts)))
        return out

    def _lag_feed_cap(self, names: Sequence[str], options: Optional[Dict[str, Any]] = None) -> Optional[float]:
        """Feed cap from each axis' position gain and speed feedforward, for
        the fastest of the run's feed factors (``options["feed_factors"]``)."""
        from .engine import contour  # noqa: PLC0415
        from .engine.interp_run import lag_feed_cap  # noqa: PLC0415

        rows = []
        for name in names:
            axis, rt, bus = self._require(name)
            try:
                gains, _ = self._io(axis, rt).read_params()
            except Exception:  # noqa: BLE001 - no reading, no cap: the core still trips
                continue
            ff = float(gains.get("speed_ff_pct") or 0.0) if gains.get("speed_ff_source", 1) else 0.0
            limit = float(axis.ferr_trip)
            try:
                key = rt.profile.ferr_window_key
                win = rt.profile.read_params(bus, axis.slave, axis.counts_per_unit)[0].get(key)
                if win:
                    limit = min(limit, 0.8 * float(win))
            except Exception:  # noqa: BLE001
                pass
            rows.append({"kp": gains.get("pos_gain_rad_s") or 0.0, "ff": ff, "limit": limit})
        factors = (options or {}).get("feed_factors") or contour.FEED_FACTORS
        return lag_feed_cap(rows, factors)

    def contour_plan(self, axes: Sequence[str], options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """The moves of a two-axes-together run and the box they sweep. Moves
        nothing. Refused while a run is in progress: it reads the drives."""
        if self._tune.running:
            raise ServiceError("a run is in progress")
        return self._contour_plan(axes, options)

    def _contour_plan(self, axes: Sequence[str], options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from .engine.interp_run import InterpolationError, make_plan, plan_to_json  # noqa: PLC0415

        req = TuneRequest(axes=list(axes), mode="interpolation", dry_run=True, options=dict(options or {}))
        self._check_tunable(req)
        try:
            plan = make_plan(self._pair(req.axes), self._setup.cycle_us, req.options,
                             self._lag_feed_cap(req.axes, req.options))
        except InterpolationError as exc:
            raise BadRequest(str(exc)) from None
        return jsonable(plan_to_json(plan))

    def _interp_worker(self, state: "_TuneState", req: TuneRequest) -> None:
        from .engine.interp_run import InterpolationRun  # noqa: PLC0415

        run_dir = os.path.join(self.paths.runs_dir, state.run_id)
        pair_name = "+".join(req.axes)
        matching = bool((req.options or {}).get("match"))
        meta = {
            "run_id": state.run_id,
            "started": datetime.now().isoformat(timespec="seconds"),
            "axes": list(req.axes),
            "mode": req.mode,
            "speed_ceiling_hz": speed_ceiling(req),
            "dry_run": not matching,
            "request": asdict(req),
            "machine": self._setup.name,
            "interface": self._ifname,
            "backend": self.backend,
            "parent_run": "",
        }
        _write_json(os.path.join(run_dir, "run.json"), {**meta, "status": "running"})
        out: Dict[str, Any] = {"status": "failed", "error": "", "report": None, "results": [], "plan": None}
        backups: Dict[str, str] = {}

        def progress(message: str, step: int, of: int) -> None:
            phase = "match" if message.startswith(("baseline", "filter", "ff ", "kp ")) else \
                "verify" if message.startswith("verify") else "contour"
            state.phase, state.axis = phase, pair_name
            self._emit_run(state, {"type": "tune.progress", "run_id": state.run_id, "axis": pair_name,
                                   "phase": phase, "message": message, "step": step, "of": of})

        def on_move(result: Dict[str, Any]) -> None:
            self._log_run(state, "info", contour_line(pair_name, result))
            self._emit_run(state, {"type": "tune.contour", "run_id": state.run_id, "axis": pair_name,
                                   "result": jsonable(result)})

        with self._motion:
            try:
                runner = InterpolationRun(
                    state.bus, self._pair(req.axes), self._setup.cycle_us, req.options,
                    cancel=state.cancel, run_dir=run_dir, progress=progress, on_move=on_move,
                    feed_cap=self._lag_feed_cap(req.axes, req.options),
                    gains=self._match_gains(req.axes, state, pair_name, backups) if matching else None,
                    log=lambda m: self._log_run(state, "info", line(pair_name, "match", m)),
                    feed_cap_fn=(lambda: self._lag_feed_cap(req.axes, req.options)) if matching else None,
                )
                out = runner.run()
            except Exception as exc:  # noqa: BLE001 - never lose a run to a bug
                out["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                status = out["status"]
                if out["error"] and status != "cancelled":
                    self._log("error", f"{pair_name}  path check  failed  {out['error']}")
                entry: Dict[str, Any] = {"status": status, "contour": out["report"]}
                if matching:
                    m = out.get("match") or {}
                    entry.update({"match": m, "after": out.get("after"), "backups": dict(backups)})
                    entry["reason"] = out["error"] or (
                        "Lags matched. New gains stored on the drives." if status == "improved"
                        else "Lags already matched. Nothing written." if m.get("status") == "already_matched"
                        else "No step reduced the lag difference. Starting gains on the drives.")
                else:
                    entry["reason"] = out["error"] or "Measured. Nothing written to the drives."
                summary = {pair_name: entry}
                record = {**meta, "status": status, "finished": datetime.now().isoformat(timespec="seconds"),
                          "error": out["error"] if status != "cancelled" else "", "summary": summary,
                          "coupling": [], "plan": out["plan"]}
                # Matched gains wait for Apply changes too, one choice per drive written.
                offer = dict(backups) if matching and status == "improved" else {}
                if offer:
                    record["apply"] = {"state": "pending", "axes": {n: "pending" for n in offer}, "backups": offer}
                    self._apply = {"run_id": state.run_id, "axes": offer}
                state.running = False
                state.phase = ""
                state.axis = ""
                self._emit_run(state, {"type": "tune.finished", "run_id": state.run_id, "status": status,
                                       "summary": jsonable(summary), "coupling": [],
                                       "error": record["error"], "apply": sorted(offer)})
                try:
                    _write_json(os.path.join(run_dir, "run.json"), record)
                    _write_json(os.path.join(run_dir, "contour.json"),
                                {"plan": out["plan"], "results": out["results"], "report": out["report"],
                                 "after": out.get("after"), "match": out.get("match")})
                    _write_json(os.path.join(run_dir, "events.json"), state.events, indent=None)
                except Exception as exc:  # noqa: BLE001
                    self._log("error", f"run  files NOT written  {exc}")

    def start_tune(self, req: TuneRequest, _since: Optional[int] = None) -> str:
        since = self._stops if _since is None else _since
        req = tune_request_from(req)
        if req.mode == "interpolation":
            # Measure only, unless the request asks to match the two lags.
            req.dry_run = not bool((req.options or {}).get("match"))
        self._no_readout()
        self._no_head_to_head()
        with self._lock:
            if self._tune.running:
                raise ServiceError("a tuning run is already in progress")
            if self._apply:
                raise ServiceError(
                    f"run {self._apply['run_id']}: answer Apply changes first "
                    f"(new gains on {', '.join(self._apply['axes'])} not applied yet)"
                )
            self._check_tunable(req)
            if req.parent_run:
                if not isinstance(req.parent_run, str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", req.parent_run):
                    raise BadRequest("bad parent run id")
                if not os.path.isfile(os.path.join(self.paths.runs_dir, req.parent_run, "run.json")):
                    raise NotFound(f"no run {req.parent_run!r}")
                self._check_retune_tightens(req)
            if any(a.busy for a in self._bus.snapshot().axes):
                raise ServiceError("an axis is still moving")
            run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + "".join(req.axes)
            run_id = re.sub(r"[^A-Za-z0-9._-]+", "_", run_id)
            n = 1
            base = run_id
            while os.path.exists(os.path.join(self.paths.runs_dir, run_id)):
                n += 1
                run_id = f"{base}_{n}"
            state = _TuneState(run_id=run_id, running=True, phase="starting")
            state.bus = _MoveGate(self, since, state.cancel)
            state.thread = threading.Thread(
                target=self._tune_worker, args=(state, req), name="a6tune-tune", daemon=True
            )
            self._tune = state
        estimate = 0.0
        if req.mode == "interpolation":
            try:
                # Before the worker starts, so this read cannot meet the run's own.
                estimate = self._contour_plan(req.axes, req.options)["duration_s"] * 1.3 + 2.0
                if (req.options or {}).get("match"):
                    estimate *= 3.0  # baselines, up to six trials, verify pass
            except Exception:  # noqa: BLE001 - the worker reports the real refusal
                estimate = 0.0
        for name in req.axes if req.mode != "interpolation" else []:
            cfg, _ = self._engine_config(self._axis(name), req)
            estimate = (
                max(estimate, estimate_campaign_seconds(cfg))
                if req.mode == "simultaneous"
                else estimate + estimate_campaign_seconds(cfg)
            )
        self._emit_run(
            state,
            {
                "type": "tune.started",
                "run_id": run_id,
                "request": asdict(req),
                "estimate_s": round(estimate),
            },
        )
        state.thread.start()
        return run_id

    RETUNE_KEYS = tuple(opt for opt, _l, _u in feedback.LADDERS.values()) + (
        "rest_noise_max_ratio", "rest_noise_floor_pct", "rest_noise_max_pct",
    )

    def check_retune(self, req: TuneRequest) -> None:
        """Refuse a re-tune that loosens anything. Starts nothing (proposals)."""
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", str(req.parent_run or "")):
            raise BadRequest("bad parent run id")
        self._check_retune_tightens(req)

    def _check_retune_tightens(self, req: TuneRequest) -> None:
        """A re-tune (``parent_run``) may only tighten what its parent ran with.

        Each feedback limit (feedback.LADDERS caps, the rest-noise ratio and
        floor) must be a finite positive number no higher than what the parent
        ran with: the defaults, the old profile a run before 2026-12-27 names,
        and its own options. Lower is tighter for every one of them. This is
        the check that holds for every caller.
        """
        try:
            with open(os.path.join(self.paths.runs_dir, req.parent_run, "run.json"), "r", encoding="utf-8") as fh:
                parent = json.load(fh)
        except (OSError, ValueError) as exc:
            raise BadRequest(f"re-tune: cannot read run {req.parent_run} ({exc})") from None
        parent_req = parent.get("request") if isinstance(parent.get("request"), dict) else {}
        legacy = str(parent.get("profile") or parent_req.get("profile") or "")
        ran = parent_req.get("options") if isinstance(parent_req.get("options"), dict) else {}
        theirs = settings_for(ran, legacy)
        options = dict(req.options or {})
        # Any other option must be what the parent ran with: a re-tune changes
        # only the feedback limits, and only downwards.
        for key, value in options.items():
            if key in self.RETUNE_KEYS:
                continue
            if key not in ran or ran[key] != value:
                raise BadRequest(
                    f"re-tune: option {key} can not be changed from the parent run. "
                    "A re-tune from feedback changes only the feedback limits."
                )
        # A key left out keeps the parent's value, never the default.
        for key, value in ran.items():
            options.setdefault(key, value)
        req.options = options
        for key in self.RETUNE_KEYS:
            caps = [float(c) for c in (theirs.get(key), ran.get(key))
                    if isinstance(c, (int, float)) and not isinstance(c, bool)
                    and math.isfinite(float(c)) and c > 0]
            if key not in options:
                continue
            value = options[key]
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(float(value)) or value <= 0):
                raise BadRequest(f"re-tune: {key} must be a positive number")
            if caps and float(value) > min(caps) + 1e-9:
                raise BadRequest(
                    f"re-tune: {key} = {float(value):g} is looser than the parent run allows "
                    f"({min(caps):g}). A re-tune from feedback can only tighten."
                )

    def cancel_tune(self) -> None:
        self._h2h_cancel.set()
        self._tune.cancel.set()

    def wait_tune(self, timeout: Optional[float] = None) -> bool:
        """Block until the current run ends (tests, CLI). True when done."""
        thread = self._tune.thread
        if thread is None:
            return True
        thread.join(timeout)
        return not thread.is_alive()

    def _equalise_gang(self, name: str, req: TuneRequest) -> str:
        """Give both drives of a ganged axis the same gains before a tune.

        When they differ, both get the softer set (the side with the lower
        speed gain; the tighter 0x6065 window), after a backup of both.
        Returns that backup's id, or "" when nothing was changed.
        """
        axis, rt, _ = self._require(name)
        if not axis.followers or req.dry_run or not rt.profile.has_gain_map():
            return ""
        io = self._io(axis, rt)
        lead, lf = io.read_params()
        foll, ff = io.read_follower_params()
        if lf or ff:
            raise ServiceError(
                f"axis {name}: cannot read the gains of both drives ({lf or ff})"
            )
        by_key = rt.profile.param_by_key
        cpu = axis.counts_per_unit

        def raw(role: str, value: float) -> int:
            return by_key[io._roles[role]].to_raw(float(value), cpu)

        differ = [
            r for r in lead
            if r in foll and io.is_writable(r) and raw(r, lead[r]) != raw(r, foll[r])
        ]
        if not differ:
            return ""
        backup = self._save_backup(name, "pre_equalise", "both drives, before their gains were made equal")
        inf = float("inf")
        softer = lead if lead.get("speed_gain_hz", inf) <= foll.get("speed_gain_hz", inf) else foll
        values = {r: v for r, v in softer.items() if io.is_writable(r)}
        if "following_error" in values and "following_error" in lead and "following_error" in foll:
            values["following_error"] = min(lead["following_error"], foll["following_error"])
        rt.writing = True
        try:
            io.equalise(values)
        except Exception as exc:  # noqa: BLE001
            rt.writing = False
            try:
                self.restore_backup(name, backup, _backup=False, _in_run=True)
                back = "both drives are back on their own gains"
            except Exception as rexc:  # noqa: BLE001
                back = f"restoring them failed too ({rexc}): restore backup {backup}"
            self._log("error", f"{name}  equal gains on both drives  failed  {exc}; {back}")
            raise ServiceError(
                f"axis {name}: making the two drives' gains equal failed ({exc}); {back}. "
                f"Backup {backup} holds the starting values."
            ) from exc
        finally:
            rt.writing = False
        side = axis.slave if softer is lead else axis.followers[0].slave
        self._log(
            "warn",
            line(name, "equal gains on both drives", f"set of drive {side} (lower gains)",
                 f"differed: {', '.join(sorted(differ))}", f"backup {backup}"),
        )
        return backup

    def _make_engine(
        self, state: _TuneState, req: TuneRequest, name: str, run_dir: str
    ) -> Tuple[OneClickTuner, StandaloneTuneIO]:
        axis, rt, _ = self._require(name)
        cfg, ignored = self._engine_config(axis, req)
        if ignored:
            self._log("warn", f"{name}  unknown tuning options ignored  {', '.join(sorted(ignored))}")
        io = self._io(axis, rt, cfg, state.bus)

        def progress(phase: str, message: str, step: Optional[int], of: Optional[int]) -> None:
            state.phase, state.axis = phase, name
            self._emit_run(
                state,
                {
                    "type": "tune.progress",
                    "run_id": state.run_id,
                    "axis": name,
                    "phase": phase,
                    "message": message,
                    "step": step,
                    "of": of,
                },
            )

        def param(role: str) -> Tuple[str, str]:
            defn = rt.profile.param_by_key[io._roles.get(role, role)]
            return param_ref(defn.label, defn.index, defn.sub), axis.unit if defn.scale == AXIS_UNIT else defn.unit

        log = RunLog(name, lambda level, text: self._log_run(state, level, text), axis.slave, param, axis.unit)

        def measured(m: Measurement, detail: Dict[str, Any]) -> None:
            event = measurement_event(state.run_id, name, m, detail)
            self._emit_run(state, event)
            log.measured(event)

        journal_hook = log.entry

        from .engine.algorithms import factory_for  # noqa: PLC0415

        engine = factory_for(str((req.options or {}).get("algorithm") or ""))(
            cfg,
            io,
            journal_dir=os.path.join(run_dir, re.sub(r"[^A-Za-z0-9._-]+", "_", name)),
            progress=progress,
            on_measurement=measured,
            journal_hook=journal_hook,
            cancel=state.cancel,
        )
        if req.proposed_by:
            engine.journal.event("setup", "source", f"proposal via {req.proposed_by.upper()}")
        state.engines[name] = engine
        return engine, io

    def _tune_worker(self, state: _TuneState, req: TuneRequest) -> None:
        if req.mode == "interpolation":
            self._interp_worker(state, req)
            return
        run_dir = os.path.join(self.paths.runs_dir, state.run_id)
        started = datetime.now().isoformat(timespec="seconds")
        results: Dict[str, OneClickResult] = {}
        coupling: List[Dict[str, Any]] = []
        error = ""
        meta = {
            "run_id": state.run_id,
            "started": started,
            "axes": list(req.axes),
            "mode": req.mode,
            "speed_ceiling_hz": speed_ceiling(req),
            "dry_run": req.dry_run,
            "request": asdict(req),
            "machine": self._setup.name,
            "interface": self._ifname,
            "backend": self.backend,
            "parent_run": req.parent_run or "",
            "proposed_by": req.proposed_by or "",
        }
        if req.parent_run:
            # What the user marked on the parent, and the limits that gave, as they stood at Start.
            limits: Dict[str, Any] = {}
            for name in req.axes:
                try:
                    found = self.feedback_limits(req.parent_run, name)
                    limits[name] = {k: found[k] for k in ("options", "reasons", "notes", "step")}
                except Exception:  # noqa: BLE001 - a record, never a reason to stop a run
                    pass
            meta["feedback_limits"] = limits
        _write_json(os.path.join(run_dir, "run.json"), {**meta, "status": "running"})
        with self._motion:
            try:
                if req.mode == "simultaneous" and len(req.axes) > 1:
                    members = []
                    for name in req.axes:
                        engine, io = self._make_engine(state, req, name, run_dir)
                        members.append(Member(engine, io))

                    def on_round(n: int, labels: Dict[str, str]) -> None:
                        state.phase, state.axis = "lockstep", "+".join(req.axes)
                        self._emit_run(
                            state,
                            {
                                "type": "tune.progress",
                                "run_id": state.run_id,
                                "axis": "+".join(req.axes),
                                "phase": "lockstep",
                                "message": f"round {n}: "
                                + ", ".join(f"{a} {l}" for a, l in labels.items()),
                                "step": n,
                                "of": None,
                            },
                        )

                    def on_coupling(event: Dict[str, Any]) -> None:
                        self._log_run(state, "warn", event["message"])

                    coordinator = SimultaneousCoordinator(
                        state.bus, members, cancel=state.cancel,
                        on_coupling=on_coupling, on_round=on_round,
                    )
                    results = coordinator.run()
                    coupling = coordinator.coupling
                else:
                    for name in req.axes:
                        if state.cancel.is_set() or state.bus.stopped:
                            results[name] = OneClickResult(
                                name, "cancelled", "cancelled before this axis started", None
                            )
                            continue
                        pre_equalise = self._equalise_gang(name, req)
                        engine, _io = self._make_engine(state, req, name, run_dir)
                        results[name] = engine.run()
                        if pre_equalise:
                            res = results[name]
                            res.backup_name = pre_equalise
                            res.notes.append(
                                f"The two drives had different gains. Both were set to the lower set "
                                f"before tuning. Original gains: backup {pre_equalise}."
                            )
                            if res.status in ("failed", "cancelled", "reverted", "no_change"):
                                # Nothing new was kept: give each drive its own gains back.
                                try:
                                    self.restore_backup(name, pre_equalise, _backup=False, _in_run=True)
                                    res.notes.append("Both drives restored to their original gains.")
                                except Exception as exc:  # noqa: BLE001
                                    res.notes.append(
                                        f"Original gains NOT restored ({exc}): "
                                        f"restore backup {pre_equalise} under Drive parameters"
                                    )
                                    self._log("error", f"{name}  {res.notes[-1]}")
                        elif self._axis(name).followers and req.dry_run:
                            results[name].notes.append(
                                "Dry run: the two drives were not checked for equal gains."
                            )
            except Exception as exc:  # noqa: BLE001 - never lose a run to a bug
                error = f"{type(exc).__name__}: {exc}"
                self._log("error", f"run  failed  {error}")
            finally:
                status = overall_status(results, req.axes, error)
                summary = {name: r.to_dict() for name, r in results.items()}
                # A head to head restores after each engine by itself: nothing to ask.
                offer = {} if req.dry_run or self._h2h_owner else {
                    name: r.backup_name for name, r in results.items()
                    if r.status in ("improved", "margin_limited") and r.backup_name
                }
                record = {
                    **meta,
                    "status": status,
                    "finished": datetime.now().isoformat(timespec="seconds"),
                    "error": error,
                    "summary": summary,
                    "coupling": coupling,
                }
                if offer:
                    record["apply"] = {"state": "pending", "axes": {n: "pending" for n in offer}, "backups": offer}
                    self._apply = {"run_id": state.run_id, "axes": dict(offer)}
                state.running = False
                state.phase = ""
                state.axis = ""
                self._emit_run(
                    state,
                    {
                        "type": "tune.finished",
                        "run_id": state.run_id,
                        "status": status,
                        "summary": jsonable(summary),
                        "coupling": jsonable(coupling),
                        "error": error,
                        "apply": sorted(offer),
                    },
                )
                try:
                    _write_json(os.path.join(run_dir, "run.json"), record)
                    _write_json(os.path.join(run_dir, "events.json"), state.events, indent=None)
                    self._export_run(run_dir, record, results)
                except Exception as exc:  # noqa: BLE001
                    self._log("error", f"run  files NOT written  {exc}")

    # ------------------------------------------------------- apply changes

    def _apply_view(self) -> Optional[Dict[str, Any]]:
        pending = self._apply
        if not pending:
            return None
        vertical = []
        for name in pending["axes"]:
            try:
                if self._axis(name).vertical:
                    vertical.append(name)
            except ServiceError:
                pass
        return {"run_id": pending["run_id"], "axes": sorted(pending["axes"]), "vertical": vertical}

    def pending_apply(self) -> Optional[Dict[str, Any]]:
        """The run whose new gains wait for Apply changes, or None."""
        return self._apply_view()

    def apply_run(self, run_id: str, keep: Sequence[str]) -> Dict[str, Any]:
        """Answer "Apply changes?" for a finished run (issue #18).

        Axes in ``keep`` keep the new gains, which are already on the drive.
        Every other axis of the run gets the backup from before the run written
        back (a backup of the new gains is saved first, as with any write).
        An axis whose write-back fails stays open, so it can be tried again.
        """
        pending = self._apply
        if not pending or pending["run_id"] != run_id:
            raise NotFound(f"run {run_id!r} has no changes waiting to be applied")
        if not isinstance(keep, (list, tuple)) or not all(isinstance(k, str) for k in keep):
            raise BadRequest("keep must be a list of axis names")
        unknown = sorted(set(keep) - set(pending["axes"]))
        if unknown:
            raise BadRequest(f"not in run {run_id}: {', '.join(unknown)}")
        if self._tune.running:
            raise ServiceError("a tuning run is in progress")
        # Nothing kept is a discard: every axis gets its gains from before the run.
        answers = self._answer_apply(pending, set(keep), "applied" if keep else "discarded")
        return {"run_id": run_id, "axes": answers, "pending": self._apply_view()}

    def _answer_apply(self, pending: Dict[str, Any], keep: set, how: str) -> Dict[str, str]:
        self._answering = True
        try:
            return self._answer_apply_locked(pending, keep, how)
        finally:
            self._answering = False

    def _answer_apply_locked(self, pending: Dict[str, Any], keep: set, how: str) -> Dict[str, str]:
        answers: Dict[str, str] = {}
        still: Dict[str, str] = {}
        for name, backup in pending["axes"].items():
            if name in keep:
                answers[name] = "applied"
                self._log("info", line(name, "apply", "new gains kept", f"run {pending['run_id']}"))
                continue
            try:
                res = self.restore_backup(name, backup)
                answers[name] = "not applied"
                self._log("info", line(name, "apply", "previous gains written back", f"backup {backup}",
                                       "drive left off, stop latched" if res.get("left_off") else ""))
            except Exception as exc:  # noqa: BLE001 - one axis must not hide the others
                answers[name] = f"write-back failed: {exc}"
                still[name] = backup
                self._log("error", line(name, "apply", "previous gains NOT written back",
                                        f"backup {backup}", str(exc)))
        with self._lock:
            if self._apply is pending:
                self._apply = {"run_id": pending["run_id"], "axes": still} if still else None
        self._record_apply(pending["run_id"], answers, how, bool(still))
        self._emit({"type": "tune.apply", "run_id": pending["run_id"], "axes": answers})
        return answers

    def _decline_apply(self, why: str) -> None:
        """Closing the bus with the question open: not answered is not applied,
        so the gains from before the run go back on (the drives are off by
        then, which is when a write is safest). If that cannot be done the new
        gains stay on the drive and the run record and log say so."""
        pending = self._apply
        if not pending:
            return
        if not self._connected:
            self._apply = None
            self._record_apply(pending["run_id"], {n: f"not answered, {why}: new gains still on the drive"
                                                   for n in pending["axes"]}, why, False)
            return
        answers = self._answer_apply(pending, set(), why)
        with self._lock:
            self._apply = None  # the bus closes: nothing left to answer
        if any(a.startswith("write-back failed") for a in answers.values()):
            self._log("error", line("run", "apply", f"not answered before {why}",
                                    "new gains still on: " + ", ".join(
                                        n for n, a in answers.items() if a.startswith("write-back failed"))))

    def _record_apply(self, run_id: str, answers: Dict[str, str], how: str, open_: bool) -> None:
        path = os.path.join(self.paths.runs_dir, run_id, "run.json")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                record = json.load(fh)
            entry = record.get("apply") or {}
            axes = dict(entry.get("axes") or {})
            axes.update(answers)
            entry.update({"state": "pending" if open_ else how, "axes": axes,
                          "answered": datetime.now().isoformat(timespec="seconds")})
            record["apply"] = entry
            _write_json(path, record)
        except Exception as exc:  # noqa: BLE001 - the record, never the drives
            self._log("error", f"run  {run_id}  apply answer NOT recorded  {exc}")

    def _export_run(
        self, run_dir: str, record: Dict[str, Any], results: Dict[str, OneClickResult]
    ) -> None:
        """Write ``apply_gains.sh`` (IgH ``ethercat download`` lines) + summary.md."""
        script = [
            "#!/bin/sh",
            f"# DJR A6 Autotune run {record['run_id']} ({record['status']})",
            "# Re-applies the tuned gains with the IgH EtherCAT master's command line tool,",
            "# for a machine that normally runs LinuxCNC. The drives already hold these",
            "# values after the run; use this to copy the tune to a spare drive or to put",
            "# it back later. Run it with LinuxCNC's machine power OFF (drives disabled).",
            "# Do NOT put these objects into ethercat-conf.xml: start-up SDOs overwrite",
            "# bench tuning on every launch.",
            "set -e",
        ]
        md = [
            f"# DJR A6 Autotune run {record['run_id']}",
            "",
            f"- status: **{record['status']}**",
            f"- machine: {record['machine']} on `{record['interface']}`",
            f"- mode: {record['request']['mode']}, speed gain ceiling: {record.get('speed_ceiling_hz', '')} Hz",
            f"- started: {record['started']}, finished: {record.get('finished', '')}",
            "",
        ]
        if record.get("error"):
            md += [f"**Error:** {record['error']}", ""]
        for name, result in results.items():
            try:
                axis = self._axis(name)
                rt = self._rt.get(name)
            except ServiceError:
                continue
            md += [f"## Axis {name}: {result.status}", "", result.reason, ""]
            if result.baseline_metrics or result.final_metrics:
                md += ["| metric | before | after |", "|---|---|---|"]
                for key in ("ferr_peak", "ferr_rms", "score", "torque_peak_pct", "ms"):
                    md.append(
                        f"| {key} | {_cell(result.baseline_metrics.get(key))} | "
                        f"{_cell(result.final_metrics.get(key))} |"
                    )
                md.append("")
            if result.final_values:
                md += ["| parameter | before | after |", "|---|---|---|"]
                for key in sorted(set(result.baseline_values) | set(result.final_values)):
                    md.append(
                        f"| {key} | {_cell(result.baseline_values.get(key))} | "
                        f"{_cell(result.final_values.get(key))} |"
                    )
                md.append("")
            for note in result.notes:
                md.append(f"- {note}")
            if result.backup_name:
                md.append(f"- backup before the run: `{result.backup_name}`")
            if result.preset_name:
                md.append(f"- backup of the result: `{result.preset_name}`")
            md.append("")
            if rt is None or rt.profile.tuning is None:
                continue
            if result.status not in ("improved", "margin_limited"):
                continue
            roles = rt.profile.tuning.as_dict()
            script.append(f"\n# Axis {name} (slave {axis.slave}, {rt.profile.name})")
            for role in sorted(result.final_values):
                key = roles.get(role)
                defn = rt.profile.param_by_key.get(key) if key else None
                if defn is None or not defn.writable:
                    continue
                value = result.final_values[role]
                raw = defn.to_raw(value, axis.counts_per_unit)
                kind = ("int" if defn.signed else "uint") + str(8 * defn.size)
                script.append(
                    f"ethercat download -p {axis.slave} -t {kind} "
                    f"0x{defn.index:04X} 0x{defn.sub:02X} {raw}"
                    f"  # {defn.label} = {value:g} {defn.unit}".rstrip()
                )
        if record.get("coupling"):
            md += ["## Cross-axis coupling", ""]
            md += [f"- {c['message']}" for c in record["coupling"]]
            md.append("")
        with open(os.path.join(run_dir, "apply_gains.sh"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(script) + "\n")
        with open(os.path.join(run_dir, "summary.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(md) + "\n")

    def list_runs(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        root = self.paths.runs_dir
        if not os.path.isdir(root):
            return out
        for name in sorted(os.listdir(root), reverse=True):
            try:
                with open(os.path.join(root, name, "run.json"), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:  # noqa: BLE001
                continue
            data.setdefault("run_id", name)
            request = data.get("request") or {}
            for key in ("axes", "mode", "dry_run"):
                data.setdefault(key, request.get(key))
            legacy = data.get("profile") or request.get("profile") or ""
            if not data.get("speed_ceiling_hz"):  # runs before 2026-12-27 name a profile
                data["speed_ceiling_hz"] = settings_for(request.get("options"), legacy)["speed_gain_max_hz"]
            data["axis_status"] = {
                a: s.get("status") for a, s in (data.get("summary") or {}).items()
            }
            out.append(data)
        return out

    # ------------------------------------------------- gains of a past run

    def run_gains(self, run_id: str) -> Dict[str, Any]:
        """What History can put back on the drives from a run (issue #30):
        per axis the backup of the run's result and the one from before it.
        ``why`` says why nothing can be loaded now (another kind of machine,
        not connected, a run in progress); per axis ``missing`` names a backup
        that is gone or an axis that is not set up now. Reads only."""
        run = self._run_record(run_id)
        family = setup_family(str(run.get("interface") or ""))
        rows: Dict[str, Dict[str, Any]] = {}
        for name, entry in (run.get("summary") or {}).items():
            if not isinstance(entry, dict):
                continue
            if entry.get("backup_before") or entry.get("backup_after"):
                rows[name] = {"axis": name, "before": entry.get("backup_before") or "",
                              "result": entry.get("backup_after") or ""}
            for axis, backup in (entry.get("backups") or {}).items():  # Circle: per drive, from before
                rows.setdefault(axis, {"axis": axis, "before": backup, "result": ""})
        why = ""
        if not self._connected:
            why = "not connected"
        elif family != self._backup_family():
            why = f"run on the {family} machine, this session is the {self._backup_family()} machine"
        elif self._tune.running:
            why = "a run is in progress"
        names = {a.name: a for a in self._setup.axes}
        for row in rows.values():
            ax = names.get(row["axis"])
            row["vertical"] = bool(ax and ax.vertical)
            missing = []
            if ax is None:
                missing.append(f"axis {row['axis']} not set up")
            else:
                for which in ("before", "result"):
                    bid = row[which]
                    if bid and not os.path.isfile(os.path.join(self._backup_dir(row["axis"]), bid + ".json")):
                        missing.append(f"backup {bid} not found")
                        row[which] = ""
            row["missing"] = missing
        return {"run_id": run_id, "machine": family, "why": why,
                "axes": sorted(rows.values(), key=lambda r: r["axis"])}

    def _run_gain_values(self, run_id: str, axis: str, which: str) -> Tuple[str, Dict[str, float], bool]:
        """The backup and the values that loading ``which`` of a run writes.

        "before" is the whole backup taken before the run touched anything.
        "result" is the tuning gains only (the profile's gain map): the result
        backup is taken while the run still has its temporary settings on, such
        as the widened following error window (0x6065), and those must never
        go back on a drive. Returns (backup id, values, whole backup?)."""
        if which not in ("result", "before"):
            raise BadRequest('which must be "result" or "before"')
        info = self.run_gains(run_id)
        if info["why"]:
            raise ServiceError(f"gains of run {run_id} not loaded: {info['why']}")
        row = next((r for r in info["axes"] if r["axis"] == axis), None)
        if row is None:
            raise NotFound(f"run {run_id} holds no gains for axis {axis}")
        backup = row[which]
        if not backup:
            raise NotFound(f"run {run_id} has no {'result' if which == 'result' else 'starting'} gains for axis {axis}"
                           + (f" ({'; '.join(row['missing'])})" if row["missing"] else ""))
        setup, rt, _ = self._require(axis)
        data = self._backup_data(axis, backup)
        self._check_backup_family(backup, data)
        if data.get("profile") and data["profile"] != rt.profile.id:
            raise ServiceError(f"backup {backup} is for drive profile {data['profile']}, axis {axis} is {rt.profile.id}")
        if setup.followers or data.get("followers"):
            if which == "result":
                raise ServiceError(f"axis {axis} has two drives: load the result from Drive parameters, backup {backup}")
            return backup, {}, True
        if which == "before":
            return backup, {}, True
        by_key = rt.profile.param_by_key
        gain_keys = set(rt.profile.tuning.as_dict().values()) if rt.profile.has_gain_map() else set()
        values = {k: float(v) for k, v in (data.get("params") or {}).items()
                  if k in gain_keys and k in by_key and by_key[k].writable and isinstance(v, (int, float))}
        if not values:
            raise ServiceError(f"backup {backup} holds no tuning gains for axis {axis}")
        return backup, values, False

    def preview_run_gains(self, run_id: str, axis: str, which: str) -> List[Dict[str, Any]]:
        """What loading ``which`` of a run on ``axis`` would change. Reads only."""
        backup, values, whole = self._run_gain_values(run_id, axis, which)
        if whole:
            return self.preview_gains(axis, backup_id=backup)
        setup, rt, _ = self._require(axis)
        by_key = rt.profile.param_by_key
        now = self.read_params(axis)["params"]
        cpu = setup.counts_per_unit
        out = []
        for key, value in values.items():
            p = by_key[key]
            if key in now and p.to_raw(value, cpu) == p.to_raw(float(now[key]), cpu):
                continue
            out.append({"key": key, "label": p.label, "unit": p.schema(setup.unit)["unit"], "old": now.get(key), "new": value})
        return out

    def load_run_gains(self, run_id: str, axis: str, which: str) -> Dict[str, Any]:
        """Put the gains of a past run on an axis (issue #30): ``which`` is
        "result" (the run's tuned gains) or "before" (the whole parameter set
        the drive had before the run). A backup of the gains on the drive now
        is saved first, as with any write."""
        backup, values, whole = self._run_gain_values(run_id, axis, which)
        if whole:
            result = self.restore_backup(axis, backup)
        else:
            self._no_readout()
            changes = {c["key"]: c["new"] for c in self.preview_run_gains(run_id, axis, which)}
            if changes:
                result = self._write_checked(axis, changes, "pre_load_run")
            else:
                result = {"params": self.read_params(axis)["params"], "backup_id": "", "written": [], "failed": []}
            result["restored"] = result.pop("written")
            self._restored_by_hand(axis, backup, False)
        self._log("info", line(axis, "gains loaded", f"run {run_id}",
                               "result of the run" if which == "result" else "gains from before the run",
                               f"backup {backup}"))
        return {**result, "run_id": run_id, "axis": axis, "which": which, "source_backup": backup}

    def _run_record(self, run_id: str) -> Dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", run_id or ""):
            raise BadRequest("bad run id")
        try:
            with open(os.path.join(self.paths.runs_dir, run_id, "run.json"), "r", encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            raise NotFound(f"no run {run_id!r}") from None

    def get_run(self, run_id: str) -> Dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", run_id or ""):
            raise BadRequest("bad run id")
        run_dir = os.path.join(self.paths.runs_dir, run_id)
        try:
            with open(os.path.join(run_dir, "run.json"), "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            raise NotFound(f"no run {run_id!r}") from None
        journals: Dict[str, Any] = {}
        for entry in sorted(os.listdir(run_dir)):
            path = os.path.join(run_dir, entry, "journal.json")
            if os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        journals[entry] = json.load(fh)
                except Exception:  # noqa: BLE001
                    pass
        data["journals"] = journals
        events: List[Dict[str, Any]] = []
        if self._tune.run_id == run_id and self._tune.running:
            events = list(self._tune.events)  # still running: what we have so far
        else:
            try:
                with open(os.path.join(run_dir, "events.json"), "r", encoding="utf-8") as fh:
                    events = json.load(fh)
            except (OSError, ValueError):
                pass
        data["events"] = events
        data["measurements"] = [e for e in events if e.get("type") == "tune.measurement"]
        if data.get("mode") == "interpolation":
            report, after, match = None, None, None
            for res in (data.get("summary") or {}).values():
                if isinstance(res, dict) and res.get("contour"):
                    report = res["contour"]
                if isinstance(res, dict):
                    after = res.get("after") or after
                    match = res.get("match") or match
            data["contour"] = {
                "results": [e.get("result") for e in events if e.get("type") == "tune.contour"],
                "report": report,
                "plan": data.get("plan"),
                "after": after,
                "match": match,
            }
        csv_names: Dict[str, List[str]] = {}
        for name in data.get("axes") or []:
            folder = os.path.join(run_dir, re.sub(r"[^A-Za-z0-9._-]+", "_", str(name)))
            if os.path.isdir(folder):
                csv_names[str(name)] = [f for f in os.listdir(folder) if f.endswith(".csv")]
        feedback.assign_steps(data["measurements"], csv_names)
        data["feedback"] = feedback.load_marks(run_dir)
        data.setdefault("parent_run", "")
        data["files"] = {
            "dir": run_dir,
            "script": os.path.join(run_dir, "apply_gains.sh"),
            "summary": os.path.join(run_dir, "summary.md"),
        }
        for key in ("script", "summary"):
            try:
                with open(data["files"][key], "r", encoding="utf-8") as fh:
                    data[key + "_text"] = fh.read()
            except OSError:
                data[key + "_text"] = ""
        return data

    # -------------------------------------------- feedback on a run (feedback.py)

    def list_feedback(self, run_id: str) -> List[Dict[str, Any]]:
        """The marks on a run ("step 12 rang")."""
        return self.get_run(run_id)["feedback"]

    def add_feedback(self, run_id: str, mark: Dict[str, Any], source: str = "ui") -> List[Dict[str, Any]]:
        """Mark a step. Returns every mark.

        On a finished run this changes only feedback.json in the run folder.
        On the run in progress the marked gain also gets its ceiling at once
        (engine ``hold_below``), which can put gains on the drive back to an
        earlier step, so there only the app's own page may mark.
        """
        state = self._tune
        live = state.running and state.run_id == run_id
        if live and source != "ui":
            raise ServiceError("Run in progress: its steps can be marked only in the app")
        run = self.get_run(run_id)
        try:
            clean = feedback.clean_mark(run, mark, source)
        except feedback.FeedbackError as exc:
            raise BadRequest(str(exc)) from None
        with self._lock:
            before = feedback.load_marks(run["files"]["dir"])
            try:
                feedback.check_owner(before, clean["axis"], clean["step"], source)
            except feedback.FeedbackError as exc:
                raise ServiceError(str(exc)) from None
            marks = feedback.put_mark(before, clean)
            feedback.save_marks(run["files"]["dir"], marks)
        self._log(
            "info",
            line(clean["axis"], f"step {clean['step']} marked",
                 "fine" if clean["kind"] == "fine" else f"{clean['kind']}, {clean['severity']}",
                 f"via {source.upper()}" if source in ("cli", "mcp") else "", f"run {run_id}"),
        )
        if live and clean["kind"] != "fine":
            self._hold_live(state, run, marks, clean)
        return marks

    def _hold_live(
        self, state: "_TuneState", run: Dict[str, Any], marks: List[Dict[str, Any]], mark: Dict[str, Any]
    ) -> None:
        """Rule A on the run in progress. The noise limit (rule B) waits for a re-tune."""
        name = mark["axis"]
        found = feedback.limits_from_feedback(run, marks, name)
        ceilings = {opt: found["options"][opt] for opt, _n, _u in feedback.LADDERS.values() if opt in found["options"]}
        engine = state.engines.get(name)
        if not ceilings:
            self._log("info", f"{name}  step {mark['step']} marked  no gain limit from this step")
        elif engine is None or not engine.hold_below(ceilings, mark["step"]):
            self._log("info", f"{name}  step {mark['step']} marked  gain steps are finished, applies to a re-tune only")

    def remove_feedback(self, run_id: str, axis: str, step: int, source: str = "ui") -> List[Dict[str, Any]]:
        """Remove a mark. A ceiling it already set on the run in progress stays."""
        if source != "ui" and self._tune.running and self._tune.run_id == run_id:
            raise ServiceError("Run in progress: its steps can be marked only in the app")
        run = self.get_run(run_id)
        with self._lock:
            before = feedback.load_marks(run["files"]["dir"])
            try:
                feedback.check_owner(before, axis, int(step), source)
            except feedback.FeedbackError as exc:
                raise ServiceError(str(exc)) from None
            marks = feedback.drop_mark(before, axis, int(step))
            if len(marks) == len(before):
                raise NotFound(f"run {run_id} has no mark on axis {axis} step {step}")
            feedback.save_marks(run["files"]["dir"], marks)
        self._log("info", line(axis, f"step {step} mark removed",
                               f"via {source.upper()}" if source in ("cli", "mcp") else "", f"run {run_id}"))
        return marks

    def feedback_limits(self, run_id: str, axis: Optional[str] = None) -> Dict[str, Any]:
        """Limits for the next run from the marks on this one. Reads only."""
        run = self.get_run(run_id)
        if axis is not None and axis not in (run.get("axes") or []):
            raise NotFound(f"run {run_id} has no axis {axis!r}")
        unit = "mm"
        result = feedback.limits_from_feedback(run, run["feedback"], axis)
        name = result["axis"]
        try:
            unit = self._axis(name).unit
        except ServiceError:
            pass
        if unit != "mm":
            result = feedback.limits_from_feedback(run, run["feedback"], axis, unit)
        result["warnings"] = self._feedback_warnings(name, result)
        return jsonable(result)

    # ----------------------------------------- safe start point (issue #6)

    # The keys a factory start writes, by role: the loop gains, the torque
    # filter, manual mode and both feedforwards off. Inertia and notches stay.
    FACTORY_ROLES = ("speed_gain_hz", "pos_gain_rad_s", "integral_ms", "torque_filter_hz",
                     "manual_mode", "speed_ff_pct", "torque_ff_pct")

    def start_check(self, axis: str) -> Dict[str, Any]:
        """Compare the gains on a drive with a safe range before it is armed
        (issue #6). The range is the vendor's critical limits (docs/ALGORITHM.md):
        position gain < 2π × speed gain, integral time > 1000 / (2π × speed gain),
        an active notch above 4 × the speed gain, and manual gain mode. (No
        torque filter rule: the A6-EC's own factory point, 200 Hz at 20 Hz,
        would fail the "8 × speed gain" one the plan suggested.) Reads only; nothing is
        changed unless ``write_factory_start`` is called."""
        setup, rt, _ = self._require(axis)
        if not rt.profile.has_gain_map():
            return {"axis": axis, "ok": True, "findings": [], "factory": {}, "gains": {}, "checked": False}
        roles = rt.profile.tuning.as_dict()
        now = self.read_params(axis)["params"]
        g = {r: now.get(k) for r, k in roles.items() if now.get(k) is not None}
        found: List[str] = []
        sp = g.get("speed_gain_hz")
        if sp and sp > 0:
            kp, ti = g.get("pos_gain_rad_s"), g.get("integral_ms")
            if kp is not None and kp >= 2 * math.pi * sp:
                found.append(f"position gain {kp:g} rad/s not below 2π × speed gain ({2 * math.pi * sp:.0f})")
            if ti is not None and 0 < ti <= 1000.0 / (2 * math.pi * sp):
                found.append(f"integral time {ti:g} ms not above 1000 / (2π × speed gain) ({1000.0 / (2 * math.pi * sp):.2f} ms)")
            nf, nd = g.get("notch_freq_hz"), g.get("notch_depth_pct")
            if nf is not None and nd is not None and nd < 100 and 0 < nf < 4 * sp:
                found.append(f"notch at {nf:g} Hz below 4 × speed gain ({4 * sp:.0f} Hz)")
        mode = g.get("manual_mode")
        if mode is not None and mode != 0:
            found.append(f"auto gain mode {mode:g} (the tuner works in manual mode 0)")
        by_key = rt.profile.param_by_key
        factory = {}
        for role in self.FACTORY_ROLES:
            key = roles.get(role)
            p = by_key.get(key) if key else None
            if p is not None and p.writable and getattr(p, "default", None) is not None:
                factory[key] = float(p.default)
        labels = {k: by_key[k].label for k in factory}
        return {"axis": axis, "ok": not found, "findings": found, "factory": factory, "gains": g,
                "labels": labels, "vertical": setup.vertical, "checked": True}

    def write_factory_start(self, axis: str) -> Dict[str, Any]:
        """Write the profile's factory loop gains (feedforward off) with the
        drive off, after a backup of the present gains (issue #6). The old
        gains stay in that backup, ready as candidate A on Compare."""
        setup, rt, _ = self._require(axis)
        self._no_readout()
        info = self.start_check(axis)
        if not info["factory"]:
            raise ServiceError(f"axis {axis}: this drive profile has no factory start point")
        try:
            on = {x.position: x.enabled for x in self._bus.snapshot().axes}
        except Exception:  # noqa: BLE001
            on = {setup.slave: True}
        if rt.armed or any(on.get(sl, False) for sl in self._drives(setup)):
            raise ServiceError(f"axis {axis} is on: disarm it before writing the factory start")
        result = self._write_checked(axis, info["factory"], "before_factory_start")
        self._log("info", line(axis, "factory start written", f"backup {result['backup_id']}"))
        return result

    # ------------------------------------------- limits learned across runs

    def _learned_reset_file(self) -> str:
        return os.path.join(self.paths.state_dir, f"learned_limits_{self._backup_family()}.json")

    def _learned_resets(self) -> Dict[str, str]:
        try:
            with open(self._learned_reset_file(), "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def learned_limits(self) -> List[Dict[str, Any]]:
        """Limits learned from the marks on earlier runs (issue #11), per axis
        of the present setup: the newest run of the same kind of machine with
        a problem mark on that axis whose limits can be used. They are only
        offered: nothing uses them unless the page picks one, as a re-tune of
        that run. Reset hides an axis' offer until a newer run is marked. Reads only."""
        resets = self._learned_resets()
        family = self._backup_family()
        names = [a.name for a in self._setup.axes]
        out: List[Dict[str, Any]] = []
        root = self.paths.runs_dir
        if not names or not os.path.isdir(root):
            return out
        left = set(names)
        for run_id in sorted(os.listdir(root), reverse=True):
            if not left:
                break
            run_dir = os.path.join(root, run_id)
            marks = feedback.load_marks(run_dir)
            bad = {m.get("axis") for m in marks if m.get("kind") != "fine"} & left
            if not bad:
                continue
            try:
                with open(os.path.join(run_dir, "run.json"), "r", encoding="utf-8") as fh:
                    head = json.load(fh)
            except (OSError, ValueError):
                continue
            if setup_family(str(head.get("interface") or "")) != family:
                continue
            for axis in sorted(bad):
                if resets.get(axis) and run_id <= resets[axis]:
                    left.discard(axis)  # reset after this run: older marks stay hidden too
                    continue
                try:
                    limits = self.feedback_limits(run_id, axis)
                except (ServiceError, NotFound, BadRequest):
                    continue
                if not limits.get("usable"):
                    continue
                left.discard(axis)
                out.append({"axis": axis, "run_id": run_id, "started": head.get("started", ""), "limits": limits})
        return sorted(out, key=lambda r: names.index(r["axis"]))

    def reset_learned_limits(self, axis: str) -> Dict[str, Any]:
        """Stop offering the learned limits of ``axis`` until a newer run is marked."""
        self._axis(axis)
        offer = next((o for o in self.learned_limits() if o["axis"] == axis), None)
        if offer is None:
            return {"axis": axis, "reset": False}
        resets = self._learned_resets()
        resets[axis] = offer["run_id"]
        _write_json(self._learned_reset_file(), resets)
        self._log("info", line(axis, "learned limits reset", f"marks up to run {offer['run_id']} not offered"))
        return {"axis": axis, "reset": True, "run_id": offer["run_id"]}

    def _feedback_warnings(self, axis: str, result: Dict[str, Any]) -> List[str]:
        """A ceiling under what the drive holds now does nothing: the tuner never lowers a gain to a cap."""
        out: List[str] = []
        if not result["options"] or not self._connected or self._bus is None or self._tune.running:
            return out
        try:
            setup, rt, _ = self._require(axis)
            now, _ = self._io(setup, rt).read_params()
        except Exception:  # noqa: BLE001 - a warning only
            return out
        for key, (option, name, unit) in feedback.LADDERS.items():
            cap = result["options"].get(option)
            have = now.get(key)
            if cap is not None and have is not None and float(have) > float(cap) * (1 + 1e-6):
                out.append(
                    f"{name} on the drive {float(have):g} {unit}, limit {float(cap):g} {unit}. "
                    "A limit does not lower a gain: restore the previous gains first."
                )
        return out

    def test_move(self, axes: List[str], _since: Optional[int] = None) -> Dict[str, Any]:
        """One stimulus on the given axes (together), scored, nothing written.
        A STOP while it gets ready ends it, cleared or not."""
        bus = _MoveGate(self, self._stops if _since is None else _since)
        bus.check()
        req = TuneRequest(axes=list(axes), dry_run=True)
        with self._lock:
            self._no_tune()
            self._check_tunable(req)
        if not self._motion.acquire(blocking=False):
            raise ServiceError("another motion job is running")
        try:
            members: List[Member] = []
            payloads: Dict[str, Dict[str, Any]] = {}
            for name in axes:
                axis, rt, _ = self._require(name)
                cfg, _ = self._engine_config(axis, req)
                io = self._io(axis, rt, cfg, bus)
                engine = OneClickTuner(
                    cfg,
                    io,
                    journal_dir=None,
                    on_measurement=lambda m, d, _n=name: payloads.__setitem__(
                        _n, measurement_event("", _n, m, d)
                    ),
                )
                try:
                    engine._preflight()
                    engine._read_baseline()
                except Exception as exc:  # noqa: BLE001
                    raise ServiceError(f"axis {name}: {exc}") from exc
                members.append(Member(engine, io))
            coordinator = SimultaneousCoordinator(bus, members, final_check=False)
            tracks = list(coordinator.tracks.values())
            try:
                played = coordinator._play_together(tracks)
            except Exception as exc:  # noqa: BLE001
                raise ServiceError(f"test move refused: {exc}") from exc
            capture = played["capture"]
            if capture is None or played["early"]:
                raise ServiceError("test move refused: an axis could not hold its start point")
            for track in tracks:
                engine, io = track.member.engine, track.member.io
                samples, meta = io.extract(
                    capture, engine.abort_ferr, played["windows"][track.member.axis]
                )
                io.recover(meta)
                if meta.get("abort_reason") == "cancelled":
                    raise ServiceError("stopped.")
                io.end_session()
                engine.score_external("test_move", samples, meta)
            ordered = [payloads[n] for n in axes if n in payloads]
            out: Dict[str, Any] = {"measurements": ordered, "axes": payloads}
            if len(ordered) == 1:
                out.update(ordered[0])
            return jsonable(out)
        finally:
            self._motion.release()

    # ---------------------------------------------------------- fast capture

    def drive_cycles(self) -> List[Dict[str, Any]]:
        """Minimum cycle time and sync types of every slave on the bus
        (0x1C32 / 0x1C33, subindex 4 and 5). Reads only."""
        if not self._connected or self._bus is None:
            raise ServiceError("not connected")
        self._no_tune()
        self._no_readout()
        labels = self._alarm_slaves()
        return [
            {"label": labels[s][0] if s in labels else "", **fastcapture.read_drive_cycle(self._bus, s)}
            for s in self._bus_positions
        ]

    def fast_capture(self, axis: str, cycle_us: int) -> Dict[str, Any]:
        """One test move and one second of standstill at a shorter bus cycle,
        as spectra up to the new Nyquist. See fastcapture.py.

        Reopens the bus at ``cycle_us``, arms the axis (same checks as arm()),
        runs the travel check and the test move of a dry run, and reopens the
        bus at the normal cycle whatever happened. Writes no parameter. Needs
        every drive off at the start, and leaves every drive off. A stop that
        latched during the capture is latched again on the reopened bus.
        """
        if cycle_us not in fastcapture.CYCLES_US:
            raise BadRequest("cycle_us must be " + " or ".join(str(c) for c in fastcapture.CYCLES_US))
        fast = self._fast
        with self._lock:
            setup, _, bus = self._require(axis)
            self._no_tune()
            self._no_readout()
            if fast.owner:
                raise ServiceError("a fast capture is already running")
            normal_us = self._setup.cycle_us
            if cycle_us >= normal_us:
                raise BadRequest(f"the bus already runs at {normal_us} us: choose a shorter cycle")
            ganged = [a.name for a in self._setup.axes if a.followers]
            if ganged:
                # Reopening takes the racking reference again from where both sides stand.
                raise ServiceError(f"fast capture does not work with a ganged axis (axis {', '.join(ganged)})")
            if not self._motion.acquire(blocking=False):
                raise ServiceError("another motion job is running")
            try:
                snap = bus.snapshot()
                if snap.stop_latched:
                    raise ServiceError(f"stop is latched ({self._name_ends(snap.stop_reason)}): clear it first")
                if any(a.enabled or a.busy for a in snap.axes) or any(r.armed for r in self._rt.values()):
                    raise ServiceError("disarm every axis first: the bus is reopened, which switches the drives off")
                fast.axis, fast.cycle_us, fast.stop_reason = axis, int(cycle_us), ""
                fast.cancel.clear()
                fast.idle.clear()
                fast.owner = threading.get_ident()
                since = self._stops
            finally:
                self._motion.release()

        steps = 5

        def progress(step: int, message: str) -> None:
            self._emit({"type": "fast_capture.progress", "axis": axis, "message": message,
                        "step": step, "of": steps if step else 0, "t": self._now()})

        def check() -> None:
            if fast.cancel.is_set() or fast.stop_reason or self._stops != since:
                raise ServiceError("fast capture stopped")

        try:
            progress(1, "minimum cycle, 0x1C32 / 0x1C33")
            drives = self.drive_cycles()
            slow = fastcapture.below_minimum(drives, cycle_us)
            if slow:
                raise BadRequest(
                    f"{cycle_us} us is below the minimum cycle of "
                    + ", ".join(f"drive {d['slave']} ({d['min_cycle_us']:g} us)" for d in slow)
                )
            unknown = [str(d["slave"]) for d in drives if d["min_cycle_us"] is None]
            if unknown:
                self._log("warn", f"{axis}  fast capture  minimum cycle not reported by drive {', '.join(unknown)}")
            kept = self._sim_params() if snap.sim else {}
            self._log("info", f"{axis}  fast capture  start  {cycle_us} µs")
            failure: Optional[Exception] = None
            result: Dict[str, Any] = {}
            try:
                check()
                progress(2, f"bus reopen at {cycle_us} µs")
                self._reopen(cycle_us, kept)
                time.sleep(FAULT_RECHECK_S)  # a sync alarm of the start shows by now, and arm resets it
                check()
                result = self._fast_capture_move(axis, setup, progress, check, since)
            except Exception as exc:  # noqa: BLE001 - reported once the bus is back
                failure = exc
                if fast.cancel.is_set() or fast.stop_reason:
                    failure = ServiceError("fast capture stopped")
            finally:
                progress(5, f"bus reopen at {normal_us} µs")
                self._fast_capture_restore(normal_us, kept)
            if failure is not None:
                self._log("warn", f"{axis}  fast capture  aborted  {failure}")
                if isinstance(failure, ServiceError):
                    raise failure
                raise ServiceError(f"fast capture: {failure}") from failure
        finally:
            self._cycle_override = None
            fast.owner = 0
            fast.idle.set()
            progress(0, "")
        result.update(drives=drives, normal_cycle_us=normal_us, simulated=bool(snap.sim))
        self._save_fast_capture(axis, result)
        stats = result["stats"]
        self._log(
            "info",
            line(axis, "fast capture", "finished", f"{stats['cycles']} cycles", f"{cycle_us} µs",
                 f"jitter {stats['jitter_us_max']:.0f} µs max", f"{stats['jitter_us_rms']:.1f} µs RMS",
                 "" if stats["missed_frames"] is None else f"missed frames {stats['missed_frames']}"),
        )
        return jsonable(result)

    def _fast_capture_move(self, axis: str, setup: AxisSetup, progress: Callable[[int, str], None],
                           check: Callable[[], None], since: int) -> Dict[str, Any]:
        """The part of a fast capture that moves: arm, travel check, test
        move, standstill. The caller reopens the bus afterwards."""
        fast, bus = self._fast, _MoveGate(self, since, self._fast.cancel)
        normal_nyquist = 5e5 / self._setup.cycle_us
        progress(3, "arm, travel check")
        warning = self.arm(axis).get("warning")
        if warning:
            raise ServiceError(warning)
        if not self._motion.acquire(blocking=False):
            raise ServiceError("another motion job is running")
        try:
            check()
            rt = self._rt[axis]
            cfg, _ = self._engine_config(setup, TuneRequest(axes=[axis], dry_run=True))
            io = self._io(setup, rt, cfg, bus)
            engine = OneClickTuner(cfg, io, journal_dir=None, cancel=fast.cancel)
            engine.prepare_dry_move()
            check()
            progress(4, "test move")
            if hasattr(bus, "reset_stats"):
                bus.reset_stats()
            first = bus.snapshot().cycle_count
            ferr, meta = io.run_stimulus(cfg.stimulus, engine.signed_stroke, engine.abort_ferr, fast.cancel)
            check()
            problem = meta.get("capture_error") or meta.get("machine_state")
            if meta.get("aborted") or meta.get("machine_fault") or problem:
                raise ServiceError(f"test move stopped: {problem or meta.get('abort_reason')}")
            rest = io.capture_rest(fastcapture.REST_S)
            snap, a = self._snap(setup.slave)
            check()
            if snap.stop_latched or not a.enabled:
                raise ServiceError(f"stopped at standstill: {snap.stop_reason or a.last_error or 'drive off'}")
        finally:
            self._motion.release()
        extra_fn = getattr(bus, "snapshot_extra", None)
        extra = (extra_fn() if callable(extra_fn) else None) or {}
        part = fastcapture.moving_part(meta["pos_cmd"])
        signals = {
            "ferr_moving": (ferr[part], meta["fs_hz"]),
            "ferr_rest": (rest["ferr"], rest["fs_hz"]),
            "torque_moving": (np.asarray(meta["torque_pct"])[part], meta["fs_hz"]),
            "torque_rest": (rest["torque_pct"], rest["fs_hz"]),
        }
        return {
            "axis": axis,
            "unit": setup.unit,
            "cycle_us": snap.cycle_us,
            "nyquist_hz": 5e5 / snap.cycle_us,
            "normal_nyquist_hz": normal_nyquist,
            "signals": {k: fastcapture.describe(v, fs, normal_nyquist) for k, (v, fs) in signals.items()},
            "stats": {
                "cycles": int(snap.cycle_count - first),
                "jitter_us_max": float(extra.get("jitter_us_max_ever", snap.jitter_us_max)),
                "jitter_us_rms": float(snap.jitter_us_rms),
                "missed_frames": extra.get("wkc_errors"),  # cycles with a wrong working counter
                "late_cycles": extra.get("overruns"),  # woke up a whole cycle late
            },
            "raw": {
                "move": {"cmd": meta["pos_cmd"], "ferr": ferr, "torque_pct": meta["torque_pct"]},
                "rest": {"ferr": rest["ferr"], "torque_pct": rest["torque_pct"]},
            },
        }

    def _reopen(self, cycle_us: Optional[int], sim_params: Dict[str, Dict[str, float]]) -> None:
        """Close the bus and open it with the same setup at ``cycle_us``
        (None = the setup's own cycle). Every drive is off afterwards."""
        self.disconnect()
        self._cycle_override = cycle_us
        self.connect()
        for name, values in sim_params.items():
            axis, rt, bus = self._require(name)
            rt.profile.write_params(bus, axis.slave, values, axis.counts_per_unit)

    def _sim_params(self) -> Dict[str, Dict[str, float]]:
        """Parameters of the simulated drives. A real drive keeps them in its
        EEPROM; the simulator starts from its defaults at every open."""
        out: Dict[str, Dict[str, float]] = {}
        for axis in self._setup.axes:
            profile = self._rt[axis.name].profile
            values, _ = profile.read_params(self._bus, axis.slave, axis.counts_per_unit)
            out[axis.name] = {k: v for k, v in values.items() if profile.param_by_key[k].writable}
        return out

    def _fast_capture_restore(self, normal_us: int, sim_params: Dict[str, Dict[str, float]]) -> None:
        """Reopen the bus at the normal cycle, and latch a stop again that
        latched during the capture (a new bus starts without one)."""
        fast = self._fast
        if self._connected:
            try:
                snap = self._bus.snapshot()
                if snap.stop_latched:
                    fast.stop_reason = snap.stop_reason or "stop"
            except Exception:  # noqa: BLE001 - the reopen is what matters
                pass
        error: Optional[Exception] = None
        for attempt in range(3):
            if attempt:
                time.sleep(1.0)
            try:
                self._reopen(None, sim_params)
                error = None
                break
            except Exception as exc:  # noqa: BLE001
                error = exc
                self._cycle_override = None
        if fast.stop_reason and self._connected:
            self._bus.stop_all(fast.stop_reason)
        if error is not None:
            text = f"the bus did not reopen at {normal_us} us: {error}"
            self._log("error", text)
            raise ServiceError(f"{text}. The drives are off. Connect again.") from error

    def _save_fast_capture(self, axis: str, result: Dict[str, Any]) -> None:
        """Every sample as CSV and the result as JSON, under fast_capture/."""
        raw = result.pop("raw")
        result["created"] = datetime.now().isoformat(timespec="seconds")
        result["files"] = ""
        name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{axis}_{result['cycle_us']}us"
        folder = os.path.join(self.paths.data_dir, "fast_capture", re.sub(r"[^A-Za-z0-9._-]+", "_", name))
        try:
            _write_json(os.path.join(folder, "result.json"), jsonable(result))
            for part, columns in raw.items():
                np.savetxt(
                    os.path.join(folder, f"{part}.csv"), np.column_stack(list(columns.values())),
                    delimiter=",", fmt="%.7g", header=",".join(columns), comments="",
                )
            result["files"] = folder
        except Exception as exc:  # noqa: BLE001 - a full disk must not lose the result
            self._log("error", f"{axis}  fast capture  NOT saved  {exc}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def overall_status(results: Dict[str, OneClickResult], axes: Sequence[str], error: str = "") -> str:
    """Collapse per-axis results into the ``tune.finished`` status."""
    statuses = [results[a].status for a in axes if a in results]
    if error or not statuses or "failed" in statuses:
        return "failed"
    if "cancelled" in statuses:
        return "cancelled"
    if all(s == "dry_run" for s in statuses):
        return "dry_run"
    if "improved" in statuses:
        return "improved"
    if "margin_limited" in statuses:
        return "margin_limited"
    return "no_change"  # includes "reverted": the drive holds its old gains


def _decimate(values: Any, step: int) -> List[float]:
    if values is None:
        return []
    arr = np.asarray(values, dtype=float)[::step]
    return [round(float(v), 6) for v in np.nan_to_num(arr)]


def measurement_event(
    run_id: str, axis: str, m: Measurement, detail: Dict[str, Any]
) -> Dict[str, Any]:
    """Build a ``tune.measurement`` event (traces decimated to <= 2000 points)."""
    samples = detail.get("samples")
    n = len(samples) if samples is not None else 0
    step = max(1, int(math.ceil(n / 2000.0)))
    fs = float(detail.get("fs_hz") or m.fs_hz or 1000.0)
    spectrum = {"freq_hz": [], "amp": []}
    report = m.report
    if report is not None and report.freqs_hz is not None and len(report.freqs_hz):
        freqs = np.asarray(report.freqs_hz, dtype=float)
        mag = np.asarray(report.magnitude, dtype=float)
        group = max(1, int(math.ceil(freqs.size / 1000.0)))
        usable = (freqs.size // group) * group
        if usable:
            f2 = freqs[:usable].reshape(-1, group)
            m2 = mag[:usable].reshape(-1, group)
            pick = np.argmax(m2, axis=1)  # keep peaks when thinning
            rows = np.arange(f2.shape[0])
            spectrum = {
                "freq_hz": [round(float(v), 3) for v in f2[rows, pick]],
                "amp": [float(f"{v:.6g}") for v in m2[rows, pick]],
            }
    dominant = report.dominant if report is not None else None
    found = re.match(r"(\d+)_", os.path.basename(str(detail.get("csv") or "")))
    return {
        "type": "tune.measurement",
        "run_id": run_id,
        "axis": axis,
        "step": int(found.group(1)) if found else None,  # the number of its capture file
        "label": m.label,
        "verdict": m.verdict(),
        "why": m.unstable_why,
        "gains": dict(m.gains),
        "metrics": m.metrics(),
        "resonance": (
            {"freq_hz": dominant.freq_hz, "prominence": dominant.prominence}
            if dominant is not None
            else None
        ),
        "trace": {
            "dt": step / fs,
            "cmd": _decimate(detail.get("pos_cmd"), step),
            "ferr": _decimate(samples, step),
            "torque_pct": _decimate(detail.get("torque_pct"), step),
        },
        "spectrum": spectrum,
    }


def _cell(value: Any) -> str:
    if value is None:
        return "-"
    try:
        return f"{float(value):.5g}"
    except (TypeError, ValueError):
        return str(value)


def _write_json(path: str, data: Any, indent: Optional[int] = 2) -> None:
    """Atomic JSON write (a crash never leaves half a file)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(jsonable(data), fh, indent=indent)
    os.replace(tmp, path)
