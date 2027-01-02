"""DemoService: a contracts.Service with believable synthetic behaviour.

Nothing here touches hardware or the C core. It exists so the UI and the HTTP
server can be built, tested and tried without a bus:

    python -m djr_a6_autotune.server.demo

What it pretends to be: a four-drive A6-EC bus (X, Y, Z, A) on ``sim://a6x4``,
or the same four drives plus one unknown CiA402 drive on ``enp3s0``. It serves
live state at 20 Hz, arming, jogging inside the travel window, limit switches
(reachable by jogging, or pressed through ``demo_set_input``), a parameter
table with backups, and a tune run that walks the real engine's phases and
emits the same events the real service will.

The synthetic servo model is only a picture of the real thing. It is not used
for anything but drawing plausible traces.
"""

from __future__ import annotations

import copy
import math
import threading
import time
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np

from .. import feedback
from ..contracts import JOG_RANGE, AxisSetup, Event, LimitInput, MachineSetup, TuneRequest
from ..drives.a6ec import PROFILE as A6EC
from ..engine.config import OptionError, settings_for, validate_option
from ..runlog import RunLog, contour_line, line, param_ref, stop_source, write_line

# ---------------------------------------------------------------------------
# Static demo data
# ---------------------------------------------------------------------------

A6_VENDOR = 0x00400000
A6_PRODUCT = 0x00000715

INTERFACES = [
    {"name": "sim://a6x4", "description": "Simulator: four A6-EC drives", "mac": "", "is_sim": True},
    {"name": "enp3s0", "description": "Intel I219-LM (onboard)", "mac": "8c:16:45:9a:20:1e", "is_sim": False},
    {"name": "enp4s0", "description": "Realtek RTL8111 (PCIe)", "mac": "00:e0:4c:68:03:b7", "is_sim": False},
]

# Speed gain (Hz) where each demo axis starts to ring, and where it resonates.
PLANT = {
    "X": {"crit": 165.0, "res": 187.0, "inertia": 34.0, "friction": 5.0},
    "Y": {"crit": 98.0, "res": 142.0, "inertia": 41.0, "friction": 6.5},
    "Z": {"crit": 41.0, "res": 412.0, "inertia": 28.0, "friction": 7.0},
    "A": {"crit": 240.0, "res": 96.0, "inertia": 12.0, "friction": 3.0},
}
DEFAULT_PLANT = {"crit": 150.0, "res": 160.0, "inertia": 30.0, "friction": 5.0}

DEFAULT_STIMULI = {
    "X": {"stroke": 40.0, "feed": 3000.0, "cycles": 3},
    "Y": {"stroke": 15.0, "feed": 10000.0, "cycles": 4},
    "Z": {"stroke": 10.0, "feed": 6000.0, "cycles": 4},
    "A": {"stroke": 60.0, "feed": 3600.0, "cycles": 3},
}



def _limits(options: Dict[str, Any]) -> Dict[str, float]:
    """The simulated ladder's limits, from the same settings a real run uses:
    the speed gain ceiling (options) and the fixed defaults."""
    s = settings_for(options)
    return {"speed_cap": float(s["speed_gain_max_hz"]), "pos_cap": float(s["pos_gain_max_rad_s"]),
            "step": float(s["speed_step_ratio"]), "ti_floor": float(s["integral_min_ms"]),
            "margin": float(s["margin_ratio"])}

GAIN_KEYS = {
    "speed_gain_hz": "C01.01",
    "pos_gain_rad_s": "C01.00",
    "integral_ms": "C01.02",
    "torque_ff_pct": "C01.17",
    "notch3_hz": "C01.46",
}


GAIN_TEXT = {
    "speed_gain_hz": ("speed gain", "Hz"),
    "pos_gain_rad_s": ("Kp", "rad/s"),
    "integral_ms": ("Ti", "ms"),
    "torque_ff_pct": ("torque FF", "%"),
}

# the engine's own measurement labels
LABELS = {
    "speed_gain_hz": "speed_{:g}hz",
    "pos_gain_rad_s": "pos_{:g}rads",
    "integral_ms": "integral_{:g}ms",
    "torque_ff_pct": "ff_{:g}pct",
}


def _code_ref(key: str) -> str:
    """``C01.00`` -> ``C01.00 0x2001:01``, from the A6-EC profile."""
    for pd in A6EC.params:
        if pd.label.split(" ", 1)[0] == key:
            return param_ref(pd.label, pd.index, pd.sub)
    return key


def _p(key, label, unit, lo, hi, group, writable=True, help=""):
    return {"key": key, "label": label, "unit": unit, "min": lo, "max": hi,
            "group": group, "writable": writable, "help": help}


A6_SCHEMA: List[Dict[str, Any]] = [
    _p("C00.04", "Gain mode", "", 0, 2, "Loop gains", help="0 = manual. A tune run sets 0."),
    _p("C00.06", "Load inertia ratio", "%", 0, 12000, "Loop gains", help="Load inertia / rotor inertia. Scales every gain. Set before tuning."),
    _p("C01.00", "Position loop gain", "rad/s", 1, 2000, "Loop gains", help="Outer loop. Sets following error."),
    _p("C01.01", "Speed loop gain", "Hz", 1, 2000, "Loop gains", help="Inner loop. Sets stiffness and damping."),
    _p("C01.02", "Speed integral time", "ms", 0.15, 512, "Loop gains", help="Removes steady lag. Lower value = stronger action."),
    _p("C01.03", "Torque filter", "Hz", 50, 5000, "Loop gains", help="Low-pass on the torque command. Speed gain cap = 0.25 × this value."),
    _p("C01.10", "Speed feedback filter", "Hz", 100, 5000, "Loop gains"),
    _p("C01.14", "Speed feedforward", "%", 0, 100, "Feedforward"),
    _p("C01.15", "Speed feedforward filter", "ms", 0, 64, "Feedforward"),
    _p("C01.16", "Torque feedforward source", "", 0, 2, "Feedforward", help="0 = off, 1 = internal. Not changed by a tune run."),
    _p("C01.17", "Torque feedforward", "%", 0, 200, "Feedforward"),
    _p("C01.18", "Torque feedforward filter", "ms", 0, 64, "Feedforward"),
    _p("C01.30", "Adaptive notch mode", "", 0, 4, "Notch filters", help="0 = off. Keep at 0 during manual tuning."),
    _p("C01.40", "Notch 1 frequency", "Hz", 50, 5000, "Notch filters", help="5000 Hz = off."),
    _p("C01.41", "Notch 1 width", "", 0, 20, "Notch filters"),
    _p("C01.42", "Notch 1 depth", "", 0, 99, "Notch filters"),
    _p("C01.43", "Notch 2 frequency", "Hz", 50, 5000, "Notch filters"),
    _p("C01.44", "Notch 2 width", "", 0, 20, "Notch filters"),
    _p("C01.45", "Notch 2 depth", "", 0, 99, "Notch filters"),
    _p("C01.46", "Notch 3 frequency", "Hz", 50, 5000, "Notch filters", help="Set by a tune run."),
    _p("C01.47", "Notch 3 width", "", 0, 20, "Notch filters"),
    _p("C01.48", "Notch 3 depth", "", 0, 99, "Notch filters"),
    _p("0x6072", "Torque limit", "%", 0, 300, "Protection", help="Of rated torque. Torque guard of a tune run = 80 % of this value."),
    _p("0x6065", "Following error window", "counts", 0, 1073741824, "Protection", help="Fault Er47.0 when exceeded for the following error time."),
    _p("0x6066", "Following error time", "ms", 0, 65535, "Protection"),
    _p("C13.10", "Store SDO writes in EEPROM", "", 0, 1, "EtherCAT", help="1 = writes persist across a power cycle."),
    _p("C13.04", "Sync loss count", "", 0, 65535, "EtherCAT", writable=False),
    _p("C13.09", "Invalid frame count", "", 0, 65535, "EtherCAT", writable=False),
    _p("C13.12", "IRQ loss count", "", 0, 65535, "EtherCAT", writable=False),
    _p("C00.00", "Motor rated current", "A", 0, 100, "Motor and encoder", writable=False),
    _p("C00.01", "Encoder resolution", "counts/rev", 0, 8388608, "Motor and encoder", writable=False),
    _p("C00.02", "Firmware", "", 0, 9999, "Motor and encoder", writable=False),
]

_COMMON_PARAMS = {
    "C00.04": 0, "C01.03": 1200, "C01.10": 2000, "C01.14": 30, "C01.15": 0.5,
    "C01.18": 0.5, "C01.30": 0, "C01.40": 5000, "C01.41": 2, "C01.42": 0,
    "C01.43": 5000, "C01.44": 2, "C01.45": 0, "C01.46": 5000, "C01.47": 2, "C01.48": 0,
    "0x6072": 80.0, "0x6065": 6554, "0x6066": 250, "C13.10": 1, "C13.04": 0,
    "C13.09": 0, "C13.12": 0, "C00.00": 4.6, "C00.01": 131072, "C00.02": 715,
}
_AXIS_PARAMS = {
    "X": {"C00.06": 110, "C01.00": 90.0, "C01.01": 37.5, "C01.02": 12.0, "C01.16": 1, "C01.17": 100, "C13.09": 24064},
    "Y": {"C00.06": 120, "C01.00": 48.0, "C01.01": 26.0, "C01.02": 15.0, "C01.16": 1, "C01.17": 100},
    "Z": {"C00.06": 100, "C01.00": 50.0, "C01.01": 26.0, "C01.02": 3.0, "C01.16": 0, "C01.17": 0},
    "A": {"C00.06": 60, "C01.00": 40.0, "C01.01": 30.0, "C01.02": 10.0, "C01.16": 0, "C01.17": 0,
          "0x6065": 3641},
}


def default_setup() -> MachineSetup:
    """The demo machine: a small three-axis mill with a rotary."""

    def lim(bit, side, label):
        return LimitInput(bit=bit, active_high=True, side=side, label=label)

    return MachineSetup(
        name="Demo mill",
        interface="sim://a6x4",
        cycle_us=1000,
        source="manual",
        axes=[
            AxisSetup("X", 0, "mm", 13107.2, 1, 5.0, 60.0, 500.0, 6865.0, 30000.0, False,
                      [lim(4, "both", "X end stops")], 0.5, dict(DEFAULT_STIMULI["X"])),
            AxisSetup("Y", 1, "mm", 13107.2, 1, 5.0, 30.0, 500.0, 6865.0, 30000.0, False,
                      [lim(0, "both", "Y end stops")], 0.5, dict(DEFAULT_STIMULI["Y"])),
            AxisSetup("Z", 2, "mm", 13107.2, -1, 2.0, 20.0, 166.7, 6865.0, 30000.0, True,
                      [lim(1, "pos", "Z top")], 0.5, dict(DEFAULT_STIMULI["Z"])),
            AxisSetup("A", 3, "deg", 364.0889, 1, 90.0, 90.0, 180.0, 3600.0, 30000.0, False, [], 2.0, dict(DEFAULT_STIMULI["A"])),
        ],
    )


# ---------------------------------------------------------------------------
# Synthetic servo response
# ---------------------------------------------------------------------------


def _stimulus_profile(stroke: float, feed: float, cycles: int, accel: float, dt: float = 0.001):
    """Back-and-forth move with a smoothed trapezoid. Returns (pos, vel, acc)."""
    v = max(feed / 60.0, 1e-6)
    cycles = max(1, int(cycles))
    t_acc = v / accel
    d_acc = 0.5 * accel * t_acc * t_acc
    if 2 * d_acc > stroke:  # triangular
        t_acc = math.sqrt(stroke / accel)
        v = accel * t_acc
        t_cruise = 0.0
    else:
        t_cruise = (stroke - 2 * d_acc) / v
    n_acc = max(2, int(round(t_acc / dt)))
    n_cruise = int(round(t_cruise / dt))
    one = np.concatenate([np.linspace(0, v, n_acc), np.full(n_cruise, v), np.linspace(v, 0, n_acc)])
    dwell = np.zeros(int(0.06 / dt))
    leg = np.concatenate([one, dwell, -one, dwell])
    vel = np.concatenate([np.zeros(int(0.05 / dt))] + [leg] * cycles + [np.zeros(int(0.15 / dt))])
    k = max(3, int(0.008 / dt))  # jerk limit: boxcar smoothing
    vel = np.convolve(vel, np.ones(k) / k, mode="same")
    pos = np.cumsum(vel) * dt
    acc = np.gradient(vel, dt)
    return pos, vel, acc


def synth_measurement(
    axis: str,
    setup: AxisSetup,
    gains: Dict[str, float],
    rng: np.random.Generator,
    label: str = "",
    max_points: int = 2000,
) -> Dict[str, Any]:
    """One stimulus move's worth of fake capture, scored like the real engine."""
    plant = PLANT.get(axis, DEFAULT_PLANT)
    stim = dict(DEFAULT_STIMULI.get(axis, {"stroke": 10.0, "feed": 3000.0, "cycles": 3}))
    stim.update({k: v for k, v in (setup.stimulus or {}).items() if v})
    accel = min(setup.max_accel, 2500.0 if setup.unit == "mm" else 3600.0)
    dt = 0.001
    cycles = int(stim["cycles"])
    while True:  # keep the trace a sensible length
        pos, vel, acc = _stimulus_profile(stim["stroke"], stim["feed"], cycles, accel, dt)
        if len(pos) <= 4000 or cycles <= 1:
            break
        cycles -= 1
    n = len(pos)
    t = np.arange(n) * dt

    ks = float(gains.get("speed_gain_hz", 30.0))
    kp = float(gains.get("pos_gain_rad_s", 50.0))
    ti = float(gains.get("integral_ms", 10.0))
    ff = float(gains.get("torque_ff_pct", 0.0))
    notch = float(gains.get("notch3_hz", 5000.0))
    unit_scale = 1.0 if setup.unit == "mm" else 1.5

    crit = plant["crit"]
    notched = abs(notch - plant["res"]) < 0.12 * plant["res"]
    if notched:
        crit *= 1.45
    r = ks / crit  # 1.0 = sustained ringing
    rp = kp / (2.6 * ks)  # position loop too close to the speed loop

    ff_help = 1.0 - 0.35 * math.exp(-((ff - 115.0) / 40.0) ** 2) if ff > 0 else 1.0
    lag = 0.008 * vel / kp
    acc_err = 0.0045 * acc / (2 * math.pi * ks) * ff_help
    ti_tail = 0.00004 * ti * np.convolve(acc, np.exp(-np.arange(200) * dt / 0.03), mode="same") * dt / 0.03 / ks
    ferr = (lag + acc_err + ti_tail) * unit_scale

    # Ringing launched by every acceleration edge.
    jerk = np.abs(np.gradient(acc, dt))
    kick = jerk / (jerk.max() + 1e-9)
    ring_amp = 0.0
    wave = np.zeros(n)
    if r > 0.55 or rp > 0.8:
        f_ring = plant["res"] if r > 0.55 and r >= rp * 0.9 else max(18.0, kp / (2 * math.pi) * 1.6)
        sev = max(r, rp if rp > 0.8 else 0.0)
        zeta = max(0.004, (1.0 - sev) * 0.35)
        tau = 1.0 / (2 * math.pi * f_ring * zeta)
        m = min(n, int(6 * tau / dt) + 1)
        kernel = np.exp(-np.arange(m) * dt / tau) * np.sin(2 * math.pi * f_ring * np.arange(m) * dt)
        wave = np.convolve(kick, kernel)[:n]
        wave /= np.abs(wave).max() + 1e-9
        ring_amp = 0.0008 * max(0.0, (sev - 0.55) / 0.45) ** 3
        if sev >= 1.0:
            ring_amp = 0.006 * (1 + 3 * (sev - 1.0))
            wave = 0.55 * wave + 0.45 * np.sin(2 * math.pi * f_ring * t + 0.4)
        ring_amp *= unit_scale
    else:
        f_ring = plant["res"]
    hf_noise = 0.0
    if ti < 2.0:  # integral too tight: broadband hash
        hf_noise = 0.0012 * (2.0 - ti) * unit_scale
    ferr = ferr + ring_amp * wave + rng.normal(0, 0.00028 * unit_scale + hf_noise, n)

    gravity = 12.0 if setup.vertical else 0.0
    torque = (
        plant["inertia"] * acc / accel
        + plant["friction"] * np.tanh(vel / (0.02 * max(stim["feed"] / 60.0, 1e-6)))
        + gravity
        + ring_amp / unit_scale * wave * 2500.0 * (ks / 60.0)
        + rng.normal(0, 0.35 + hf_noise * 2500, n)
    )

    ferr_rms = float(np.sqrt(np.mean(ferr ** 2)))
    ferr_peak = float(np.max(np.abs(ferr)))
    torque_peak = float(np.max(np.abs(torque)))
    ms = 1.12 + 0.95 * r ** 3 + 0.5 * max(0.0, rp - 0.5) ** 2 + float(rng.normal(0, 0.015))
    score = ferr_peak + 2 * ferr_rms

    # Spectrum of the following error.
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft((ferr - ferr.mean()) * win)) * 2.0 / win.sum()
    freq = np.fft.rfftfreq(n, dt)
    keep = (freq >= 2.0) & (freq <= 500.0)
    freq, spec = freq[keep], spec[keep]
    if len(freq) > 600:
        k = int(math.ceil(len(freq) / 600))
        m = len(freq) // k * k
        freq = freq[:m].reshape(-1, k).mean(axis=1)
        spec = spec[:m].reshape(-1, k).max(axis=1)

    resonance = None
    band = freq >= 40.0
    if band.any():
        i = int(np.argmax(np.where(band, spec, 0)))
        floor = float(np.median(spec[band])) + 1e-12
        prom = float(spec[i] / floor)
        if prom >= 6.0 and ring_amp > 0 and abs(float(freq[i]) - f_ring) < 0.2 * f_ring:
            resonance = {"freq_hz": round(float(freq[i]), 1), "prominence": round(prom, 1)}

    hf_energy = float(np.sum(spec[freq >= 40.0] ** 2) / (np.sum(spec ** 2) + 1e-18))
    if torque_peak >= 150.0:
        verdict = "fault"
    elif max(r, rp) >= 1.0:
        verdict = "hf" if f_ring >= 300.0 else "ringing"
    elif hf_noise > 0 and hf_energy > 0.35:
        verdict = "hf"
    else:
        verdict = "stable"

    step = max(1, int(math.ceil(n / max_points)))
    cmd = pos * setup.direction

    def dec(a, nd):
        return [round(float(x), nd) for x in a[::step]]

    return {
        "axis": axis,
        "label": label,
        "verdict": verdict,
        "gains": {k: round(float(v), 3) for k, v in gains.items()},
        "metrics": {
            "ferr_rms": round(ferr_rms, 6),
            "ferr_peak": round(ferr_peak, 6),
            "torque_peak_pct": round(torque_peak, 2),
            "ms": round(float(ms), 3),
            "score": round(score, 6),
        },
        "resonance": resonance,
        "trace": {"dt": dt * step, "cmd": dec(cmd, 4), "ferr": dec(ferr, 6), "torque_pct": dec(torque, 2)},
        "spectrum": {"freq_hz": [round(float(f), 2) for f in freq], "amp": [float(f"{a:.3e}") for a in spec]},
    }


# ---------------------------------------------------------------------------
# The service
# ---------------------------------------------------------------------------


class _Axis:
    def __init__(self, setup: AxisSetup, pos: float):
        self.setup = setup
        self.pos = pos
        self.cmd = pos
        self.origin = pos
        self.armed = False
        self.fault = False
        self.error = ""
        self.target: Optional[float] = None
        self.speed = 0.0
        self.hold_until = 0.0  # hold-to-move jog lease (monotonic), 0 = not held
        self.zero_set = False  # as service: set zero since the last arm
        self.vel = 0.0
        self.di = [False] * 5
        self.forced_di = [False] * 5
        self.limits = {"neg": False, "pos": False}
        self.busy = False
        self.stroke_until = 0.0
        self.stroke: Tuple[float, float, float] = (0.0, 0.0, 1.0)  # start time, stroke, period


class DemoService:
    """Implements djr_a6_autotune.contracts.Service with synthetic data."""

    is_demo = True

    def __init__(self, step_s: float = 0.55, tick_hz: float = 20.0, seed: int = 7, autostart: bool = True):
        self._lock = threading.RLock()
        self._subs: List[Callable[[Event], None]] = []
        self._setup = self._default_setup()
        self._connected = False
        self._interface = ""
        self._t0 = time.monotonic()
        self._rng = np.random.default_rng(seed)
        self._axes: Dict[str, _Axis] = {}
        self._stop_latched = False
        self._stop_reason = ""
        self._params: Dict[str, Dict[str, float]] = {}
        self._backups: Dict[str, List[Dict[str, Any]]] = {}
        self._run_backups: Dict[str, str] = {}
        self._runs: List[Dict[str, Any]] = []
        self._tune = {"running": False, "run_id": "", "phase": "", "axis": ""}
        self._apply: Optional[Dict[str, Any]] = None  # Apply changes? (issue #18), as in service.py
        self._tune_thread: Optional[threading.Thread] = None
        self._cancel = threading.Event()
        self._live_held: Dict[str, Dict[str, float]] = {}  # axis -> gain -> ceiling from marks during the run
        self._step_s = step_s
        self._tick = 1.0 / tick_hz
        self._jitter_bump = 0.0
        self._closed = False
        self._seed_params()
        self._seed_runs()
        self._thread = threading.Thread(target=self._loop, name="demo-ticker", daemon=True)
        if autostart:
            self._thread.start()

    # -- plumbing ----------------------------------------------------------

    def close(self) -> None:
        self._closed = True
        self._cancel.set()

    def subscribe(self, cb: Callable[[Event], None]) -> Callable[[], None]:
        with self._lock:
            self._subs.append(cb)

        def unsubscribe() -> None:
            with self._lock:
                if cb in self._subs:
                    self._subs.remove(cb)

        return unsubscribe

    def _emit(self, event: Event) -> None:
        with self._lock:
            subs = list(self._subs)
        for cb in subs:
            try:
                cb(event)
            except Exception:  # a bad subscriber must not kill the ticker
                pass

    def _now(self) -> float:
        return round(time.monotonic() - self._t0, 3)

    def _log(self, level: str, message: str) -> None:
        self._emit({"type": "log", "level": level, "message": message, "t": self._now()})

    def _axis(self, name: str) -> _Axis:
        ax = self._axes.get(name)
        if ax is None:
            if not self._connected:
                raise RuntimeError("Not connected to a bus")
            raise KeyError(f"No axis named {name}")
        return ax

    # -- what a subclass (the replay service) swaps out ---------------------

    def _default_setup(self) -> MachineSetup:
        return default_setup()

    def _interface_list(self) -> List[Dict[str, Any]]:
        return INTERFACES

    def _start_positions(self) -> Dict[str, float]:
        return {"X": 112.4310, "Y": 86.0275, "Z": -41.2060, "A": 0.0}

    def _schema(self) -> List[Dict[str, Any]]:
        return A6_SCHEMA

    def _status_extra(self) -> Dict[str, Any]:
        return {}

    def _estimate_moves(self, req: TuneRequest) -> int:
        return 26 * len(req.axes) if req.mode == "sequential" else 26

    # -- bus ---------------------------------------------------------------

    def interfaces(self) -> List[Dict[str, Any]]:
        return copy.deepcopy(self._interface_list())

    def scan(self, interface: str, power_outputs: Any = None) -> List[Dict[str, Any]]:
        time.sleep(min(0.5, self._step_s))
        if interface not in [i["name"] for i in self._interface_list()]:
            raise ValueError(f"No network interface named {interface}")
        if interface == "enp4s0":
            return []
        n = 4
        slaves = []
        for i in range(n):
            slaves.append({
                "position": i, "name": "A6-EC servo drive", "vendor_id": A6_VENDOR,
                "product_code": A6_PRODUCT, "revision": 0x00010003, "serial": 0x2411_0380 + i * 17,
                "has_dc": True, "state": "PREOP", "profile_id": "a6ec",
                "profile_name": "StepperOnline A6-EC",
            })
        if interface == "enp3s0":
            slaves.append({
                "position": 4, "name": "EL7-EC400F", "vendor_id": 0x00004321,
                "product_code": 0x00008100, "revision": 0x00000002, "serial": 0,
                "has_dc": True, "state": "PREOP", "profile_id": "generic-cia402",
                "profile_name": "Generic CiA402",
            })
        return slaves

    def connect(self, setup: MachineSetup, accept_bus_layout: bool = False) -> None:
        with self._lock:
            if self._connected:
                raise RuntimeError("Already connected. Disconnect first.")
            if not setup.interface:
                raise ValueError("No network interface selected")
            if setup.interface not in [i["name"] for i in self._interface_list()]:
                raise ValueError(f"No network interface named {setup.interface}")
            if setup.interface == "enp4s0":
                raise RuntimeError("No slaves on enp4s0. Check the cable and the drive power.")
            if not setup.axes:
                setup = copy.deepcopy(setup)
                setup.axes = self._default_setup().axes
        time.sleep(min(0.4, self._step_s))
        with self._lock:
            self._setup = copy.deepcopy(setup)
            self._interface = setup.interface
            start = self._start_positions()
            self._axes = {a.name: _Axis(a, start.get(a.name, 0.0)) for a in setup.axes}
            for a in setup.axes:
                self._params.setdefault(a.name, self._default_params(a.name))
            self._stop_latched = False
            self._stop_reason = ""
            self._connected = True
        self._log("info", line("bus", "connected", setup.interface, f"{setup.cycle_us:g} µs", *(f"{a.name} = drive {a.slave}" for a in setup.axes)))

    def disconnect(self) -> None:
        self.cancel_tune()
        if self._apply and self._connected:
            self._answer_apply(self._apply, set(), "disconnect")
        self._apply = None
        with self._lock:
            was = self._connected
            self._connected = False
            self._axes = {}
            self._stop_latched = False
            self._stop_reason = ""
        if was:
            self._log("info", "bus  disconnected  drives off")

    def status(self) -> Dict[str, Any]:
        with self._lock:
            sim = self._interface.split("://")[0] in ("sim", "replay")
            jit = 6.0 + abs(float(self._rng.normal(0, 2.2))) + self._jitter_bump
            if self._rng.random() < 0.012:
                jit += float(self._rng.uniform(15, 45))
            self._jitter_bump *= 0.6
            axes = []
            for ax in self._axes.values():
                s = ax.setup
                noise = 0.00008 if s.unit == "mm" else 0.0004
                ferr = float(self._rng.normal(0, noise)) if ax.armed else 0.0
                if ax.busy:
                    ferr += 0.004 * ax.vel / max(s.max_vel, 1e-6) * (1 if s.unit == "mm" else 6)
                torque = 0.0
                if ax.armed:
                    torque = (12.0 if s.vertical else 0.0) + float(self._rng.normal(0, 0.3))
                    if ax.busy:
                        torque += 6.0 * math.copysign(1.0, ax.vel) if ax.vel else 0.0
                axes.append({
                    "name": s.name, "slave": s.slave, "unit": s.unit, "armed": ax.armed,
                    "enabled": ax.armed, "fault": ax.fault,
                    "pos": round(ax.pos + (float(self._rng.normal(0, noise * 0.5)) if ax.armed else 0.0), 5),
                    "origin": round(ax.origin, 5), "cmd": round(ax.cmd, 5), "vel": round(ax.vel, 4),
                    "zero_set": bool(ax.armed and ax.zero_set),
                    "torque_pct": round(torque, 2), "ferr": round(ferr, 6),
                    "di": list(ax.di), "limits": dict(ax.limits),
                    "travel": [-s.travel_neg, s.travel_pos], "busy": ax.busy, "error": ax.error,
                    "jog_range": list(self._jog_range(s)),
                })
            return {
                **self._status_extra(),
                "type": "state", "t": self._now(), "connected": self._connected, "sim": sim and self._connected,
                "demo": True, "interface": self._interface if self._connected else "",
                "bus": {
                    "in_op": self._connected, "cycle_us": self._setup.cycle_us, "wkc_ok": self._connected,
                    "jitter_us_max": round(jit, 1) if self._connected else 0.0,
                    "jitter_us_rms": round(jit * 0.21, 1) if self._connected else 0.0,
                    "stop_latched": self._stop_latched, "stop_reason": self._stop_reason,
                },
                "axes": axes,
                "alarms": [],  # the demo has no drive alarms with codes
                "tune": dict(self._tune),
                "apply": self._apply_view(),
            }

    # -- setup -------------------------------------------------------------

    def get_setup(self) -> MachineSetup:
        with self._lock:
            return copy.deepcopy(self._setup)

    def put_setup(self, setup: MachineSetup) -> List[str]:
        warnings: List[str] = []
        names = [a.name for a in setup.axes]
        if len(set(names)) != len(names):
            raise ValueError("Axis names must be unique")
        slaves = [a.slave for a in setup.axes]
        if len(set(slaves)) != len(slaves):
            raise ValueError("One drive is assigned to two axes")
        for a in setup.axes:
            if not a.name.strip():
                raise ValueError("Axis name missing")
            if a.counts_per_unit <= 0:
                raise ValueError(f"{a.name}: scale must be greater than zero")
            if a.travel_neg < 0 or a.travel_pos < 0:
                raise ValueError(f"{a.name}: travel distances cannot be negative")
            if a.direction not in (1, -1):
                raise ValueError(f"{a.name}: direction must be +1 or -1")
            stim = DEFAULT_STIMULI.get(a.name, {"stroke": 10.0})
            stroke = (a.stimulus or {}).get("stroke") or stim["stroke"]
            if a.travel_pos < stroke:
                warnings.append(
                    f"axis {a.name}: tuning window +{a.travel_pos:g} {a.unit} is shorter than the test move "
                    f"{stroke:g} {a.unit}: the move is shortened to fit"
                )
            if a.ferr_trip > (1.0 if a.unit == "mm" else 5.0):
                warnings.append(f"{a.name}: following error trip {a.ferr_trip:g} {a.unit} is wide. The drive's own window (0x6065) also applies.")
            if a.unit == "mm" and a.max_vel > 600:
                warnings.append(f"{a.name}: max velocity {a.max_vel:g} mm/s is {a.max_vel * 0.06:.0f} m/min")
        with self._lock:
            self._setup = copy.deepcopy(setup)
            for a in setup.axes:
                ax = self._axes.get(a.name)
                if ax is not None:
                    ax.setup = copy.deepcopy(a)
        return warnings

    def system_check(self) -> Dict[str, Any]:
        """Nothing to check: no hardware is involved."""
        from .. import __version__  # noqa: PLC0415

        return {"version": __version__, "platform": "demo", "install": "source", "worst": "ok", "ok": True, "items": []}

    def linuxcnc_configs(self) -> List[Dict[str, str]]:
        return [
            {"path": "/home/demo/linuxcnc/configs/ethercat_mill/ethercat_mill.ini", "name": "ethercat_mill", "machine": "Demo mill"},
            {"path": "/home/demo/linuxcnc/configs/sim.axis/axis_mm.ini", "name": "axis_mm", "machine": "LinuxCNC-HAL-SIM-AXIS"},
        ]

    def import_linuxcnc(self, ini_path: str) -> MachineSetup:
        path = (ini_path or "").strip()
        if not path:
            raise ValueError("INI file path missing")
        if not path.lower().endswith(".ini"):
            raise ValueError(f"{path} is not an INI file")
        setup = default_setup()
        setup.name = path.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
        setup.source = path
        setup.axes[0].travel_neg, setup.axes[0].travel_pos = 10.0, 60.0
        self._log("warn", "import  [JOINT_3] has no limit input in HAL. A: no limit input set.")
        self._log("warn", "import  Y and Z home switches share one input, not imported as a limit")
        return setup

    # -- manual control ----------------------------------------------------

    def arm(self, axis: str) -> None:
        with self._lock:
            ax = self._axis(axis)
            if self._stop_latched:
                raise RuntimeError(f"Stop is latched ({self._stop_reason}). Clear it first.")
            if ax.fault:
                raise RuntimeError(f"{axis} drive is in fault")
            ax.armed = True
            ax.zero_set = False
            ax.origin = ax.pos
            ax.cmd = ax.pos
            ax.error = ""
        self._log("info", line(axis, "armed", f"drive {self._axes[axis].setup.slave}", "origin at current position"))

    def disarm(self, axis: str) -> None:
        with self._lock:
            ax = self._axis(axis)
            if self._tune["running"] and self._tune.get("axis") == axis:
                raise RuntimeError(f"{axis} is being tuned. Cancel the run first.")
            ax.armed = False
            ax.target = None
            ax.busy = False
            ax.vel = 0.0
        self._log("info", line(axis, "disarmed", f"drive {self._axes[axis].setup.slave}"))

    def jog(self, axis: str, distance: float, speed: Optional[float] = None, hold: bool = False) -> None:
        with self._lock:
            ax = self._axis(axis)
            s = ax.setup
            if self._stop_latched:
                raise RuntimeError(f"Stop is latched ({self._stop_reason}). Clear it first.")
            if not ax.armed:
                raise RuntimeError(f"{axis} is not armed")
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            if not math.isfinite(distance) or distance == 0:
                raise ValueError("Jog distance must be a number other than 0")
            base = ax.target if ax.target is not None else ax.cmd
            r_lo, r_hi = self._jog_range(s)  # as service.jog: the jog range, not the tuning window
            lo, hi = ax.origin + r_lo, ax.origin + r_hi
            if hold:  # to the end of the jog range, while the lease is renewed
                distance = (hi if distance > 0 else lo) - base
                if abs(distance) < 1e-3:
                    raise RuntimeError(f"axis {axis} is at the end of its jog range: set zero here to go further")
            target = base + distance
            if target < lo - 1e-9 or target > hi + 1e-9:
                raise ValueError(
                    f"jog to {target - ax.origin:.3f} {s.unit} is outside the jog range [{r_lo:g}, {r_hi:g}]"
                )
            side = "pos" if distance > 0 else "neg"
            if ax.limits[side]:
                raise RuntimeError(f"{axis} {side} limit input is active. Jog the other way.")
            ax.target = target
            ax.speed = min(abs(speed) if speed else 2.0, 0.25 * s.max_vel)  # as service.jog
            ax.busy = True
            ax.hold_until = time.monotonic() + 0.4 if hold else 0.0

    def jog_keep(self, axis: str) -> bool:
        with self._lock:
            ax = self._axes.get(axis)
            if ax is None or ax.target is None or not getattr(ax, "hold_until", 0.0):
                return False
            ax.hold_until = time.monotonic() + 0.4
            return True

    def release_jog(self, axis: str) -> None:
        self.stop_jog(axis)

    @staticmethod
    def _jog_range(s: AxisSetup) -> Tuple[float, float]:
        r = JOG_RANGE.get(s.unit, JOG_RANGE["mm"])
        return -r, r

    def set_window(self, axis: str, travel_neg: float, travel_pos: float) -> Dict[str, Any]:
        neg, pos = float(travel_neg), float(travel_pos)
        if not (math.isfinite(neg) and math.isfinite(pos)) or neg < 0 or pos < 0:
            raise ValueError("window sizes must be 0 or more on both sides")
        if neg + pos <= 0:
            raise ValueError("window must be larger than 0")
        with self._lock:
            ax = self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("a tuning run is in progress")
            if ax.target is not None:
                raise RuntimeError(f"axis {axis} is moving")
            for a in self._setup.axes:
                if a.name == axis:
                    a.travel_neg, a.travel_pos = neg, pos
            ax.setup.travel_neg, ax.setup.travel_pos = neg, pos
            unit = ax.setup.unit
        self._log("info", line(axis, "tuning window", f"-{neg:g} to +{pos:g} {unit} from zero"))
        return {"warnings": []}

    def recenter(self, axis: str) -> None:
        with self._lock:
            ax = self._axis(axis)
            if not ax.armed:
                raise RuntimeError(f"{axis} is not armed")
            if ax.busy or ax.target is not None:
                raise RuntimeError(f"{axis} is moving")
            if self._stop_latched:
                raise RuntimeError(f"Stop is latched ({self._stop_reason}). Clear it first.")
            ax.origin = ax.cmd
            ax.zero_set = True
        self._log("info", line(axis, "zero set", "tuning window around the current position"))

    def stop_jog(self, axis: str) -> None:
        with self._lock:
            ax = self._axes.get(axis)
            if ax is None or ax.target is None or self._tune["running"]:
                return
            ax.target = None
            ax.busy = False
            ax.vel = 0.0
        self._log("warn", f"{axis}  jog stopped  its window closed")

    def quit(self, release_bus: bool = False) -> Dict[str, Any]:
        """As service.quit: stop, everything off, disconnect. No bus to give back."""
        was = bool(self._connected)
        if was:
            self.stop("quit")
            self.disconnect()
        return {"released": False, "bus_error": "", "was_connected": was}

    def last_window_closed(self) -> None:
        if self._tune["running"]:
            self._log("warn", "window  last one closed  the run continues")

    def stop(self, source: str = "") -> None:
        """As service.stop: ``source`` is named in the log line only."""
        self._latch_stop("user stop", stop_source(source))

    def _latch_stop(self, reason: str, who: str = "") -> None:
        with self._lock:
            already = self._stop_latched
            self._stop_latched = True
            if not already:
                self._stop_reason = reason
            for ax in self._axes.values():
                ax.target = None
                ax.busy = False
                ax.vel = 0.0
                ax.stroke_until = 0.0
        self._cancel.set()
        if not already:
            self._emit({"type": "stop", "reason": reason, "t": self._now()})
            self._log("warn", line("stop", who, "latched", reason, "drives off"))

    def clear_stop(self) -> None:
        self.clear_latch()
        self.reset_after_clear()

    def reset_after_clear(self) -> None:
        if self._connected:
            self.reset_faults()

    def clear_latch(self) -> None:
        with self._lock:
            for ax in self._axes.values():
                if ax.armed and (ax.limits["neg"] and ax.limits["pos"]):
                    pass  # a 'both' switch still held: allowed to clear, jog off it
            self._stop_latched = False
            self._stop_reason = ""
        self._log("info", "stop  cleared")

    def reset_faults(self) -> None:
        """Like the real service: reset every drive in alarm that is off."""
        if not self._connected:
            raise RuntimeError("Not connected to a bus")
        with self._lock:
            reset = [n for n, ax in self._axes.items() if ax.fault and not ax.armed]
            for n in reset:
                self._axes[n].fault = False
        for n in reset:
            self._log("info", line("alarm", "reset", f"drive {self._axes[n].setup.slave}", f"axis {n}"))

    # -- demo-only hooks (not part of contracts.Service) -------------------

    def demo_set_input(self, axis: str, bit: int, active: bool) -> None:
        """Press or release a drive digital input, as if by hand."""
        with self._lock:
            ax = self._axis(axis)
            if not 0 <= bit < len(ax.forced_di):
                raise ValueError(f"No input bit {bit} on this drive")
            ax.forced_di[bit] = bool(active)

    def demo_jitter_spike(self, us: float = 180.0) -> None:
        self._jitter_bump = float(us)

    # -- parameters --------------------------------------------------------

    def _default_params(self, axis: str) -> Dict[str, float]:
        p = dict(_COMMON_PARAMS)
        p.update(_AXIS_PARAMS.get(axis, _AXIS_PARAMS["A"]))
        return p

    def _seed_params(self) -> None:
        base = datetime.now().replace(microsecond=0)
        for a in self._setup.axes:
            self._params[a.name] = self._default_params(a.name)
            old = dict(self._params[a.name])
            old["C01.01"] = round(old["C01.01"] * 0.8, 1)
            self._backups[a.name] = [
                {"id": f"{a.name}-first-read", "created": (base - timedelta(days=9, hours=3)).isoformat(),
                 "label": "First read from the drive", "params": old},
                {"id": f"{a.name}-pre-write-1", "created": (base - timedelta(days=2, hours=5)).isoformat(),
                 "label": "Before manual write (C01.01)", "params": dict(self._params[a.name])},
            ]

    def read_params(self, axis: str) -> Dict[str, Any]:
        with self._lock:
            self._axis(axis)
            return {"params": dict(self._params[axis]), "schema": copy.deepcopy(self._schema())}

    def _add_backup(self, axis: str, label: str) -> str:
        stamp = datetime.now()
        bid = f"{axis}-{stamp.strftime('%Y%m%d-%H%M%S')}-{len(self._backups.setdefault(axis, []))}"
        self._backups[axis].append({"id": bid, "created": stamp.replace(microsecond=0).isoformat(),
                                    "label": label, "params": dict(self._params[axis])})
        return bid

    def write_params(self, axis: str, values: Dict[str, float]) -> Dict[str, Any]:
        schema = {s["key"]: s for s in self._schema()}
        with self._lock:
            self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            if not values:
                raise ValueError("No values to write")
            for key, val in values.items():
                s = schema.get(key)
                if s is None:
                    raise ValueError(f"Unknown parameter {key}")
                if not s["writable"]:
                    raise ValueError(f"{key} ({s['label']}) is read only")
                if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val):
                    raise ValueError(f"{key}: value must be a number")
                if val < s["min"] or val > s["max"]:
                    raise ValueError(f"{key}: {val:g} is outside {s['min']:g} to {s['max']:g} {s['unit']}".rstrip())
            bid = self._add_backup(axis, "Before manual write (" + ", ".join(sorted(values)) + ")")
            old = dict(self._params[axis])
            self._params[axis].update(values)
            params = dict(self._params[axis])
        slave = self._axes[axis].setup.slave
        for key, val in values.items():
            self._log("info", write_line(axis, slave, _code_ref(key), old[key], float(val), schema[key]["unit"]))
        return {"params": params, "backup_id": bid}

    def list_backups(self, axis: str) -> List[Dict[str, Any]]:
        with self._lock:
            self._axis(axis)
            out = [{"id": b["id"], "created": b["created"], "label": b["label"]} for b in self._backups.get(axis, [])]
        return list(reversed(out))

    def algorithms(self) -> List[Dict[str, str]]:
        from ..engine.algorithms import available

        return available()

    def save_backup(self, axis: str, label: str) -> Dict[str, Any]:
        with self._lock:
            self._axis(axis)
            bid = self._add_backup(axis, (label or "").strip() or "Saved from the drive")
            b = self._backups[axis][-1]
            return {"id": bid, "created": b["created"], "label": b["label"]}

    def export_preset(self, axis: str, backup_id: str) -> Dict[str, Any]:
        from ..compare import preset_from_backup

        with self._lock:
            self._axis(axis)
            found = next((b for b in self._backups.get(axis, []) if b["id"] == backup_id), None)
            if found is None:
                raise KeyError(f"No backup {backup_id} for {axis}")
            return preset_from_backup(axis, found)

    def import_presets(self, axis: str, path: str) -> List[Dict[str, Any]]:
        """The demo has no files to read: it makes two plausible presets from the path's name."""
        path = (path or "").strip()
        if not path:
            raise ValueError("Preset file or folder path missing")
        out = []
        with self._lock:
            self._axis(axis)
            for name, k in (("no_buzz", 0.7), ("new_tuning", 1.6)):
                params = dict(self._params[axis])
                params["C01.01"] = round(params["C01.01"] * k, 1)
                params["C01.00"] = round(params["C01.00"] * k, 1)
                bid = f"{axis}-preset-{name}"
                self._backups[axis] = [b for b in self._backups.get(axis, []) if b["id"] != bid]
                self._backups[axis].append({"id": bid, "created": datetime.now().replace(microsecond=0).isoformat(),
                                            "label": name, "params": params})
                out.append({"id": bid, "created": self._backups[axis][-1]["created"], "label": name})
        self._log("info", f"{axis}  presets imported  {len(out)}  {path}")
        return out

    def compare(self, axis: str, candidates: List[str], repeats: int = 3,
                reference: Optional[str] = None) -> Dict[str, Any]:
        from ..compare import run_compare

        with self._lock:
            ax = self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            if not ax.armed:
                raise RuntimeError(f"{axis} is not armed")
            labels = {b["id"]: b["label"] for b in self._backups.get(axis, [])}
        cands = []
        for cid in candidates:
            if cid != "current" and cid not in labels:
                raise KeyError(f"No backup {cid} for {axis}")
            cands.append({"id": cid, "label": "On the drive" if cid == "current" else labels[cid]})

        def snapshot(label: str) -> str:
            with self._lock:
                return self._add_backup(axis, label)

        def restore(bid: str) -> None:
            with self._lock:
                found = next(b for b in self._backups[axis] if b["id"] == bid)
                self._params[axis] = dict(found["params"])

        def progress(label: str, step: int, of: int) -> None:
            self._emit({"type": "compare.progress", "axis": axis, "message": label, "step": step, "of": of})

        try:
            result = run_compare(axis, cands, int(repeats), snapshot, restore,
                                 lambda: self.test_move([axis])["measurements"][0], progress,
                                 reference=reference)
            result["files"] = ""
        finally:
            self._emit({"type": "compare.progress", "axis": axis, "message": "", "step": 0, "of": 0})
        self._log("info", f"{axis}  compare  finished  {result['reason']}")
        return result

    def head_to_head(self, axis: str, contenders: Any, repeats: int = 3) -> Dict[str, Any]:
        """Same flow as the real one; the demo's "tune" scales the gains per engine instead of moving."""
        import zlib

        from ..engine.algorithms import available
        from ..headtohead import check_contenders, run_head_to_head

        cands = check_contenders(contenders, [a["id"] for a in available()])
        with self._lock:
            ax = self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            if not ax.armed:
                raise RuntimeError(f"{axis} is not armed")

        def snapshot(label: str) -> str:
            with self._lock:
                return self._add_backup(axis, label)

        def restore(bid: str) -> None:
            with self._lock:
                found = next(b for b in self._backups[axis] if b["id"] == bid)
                self._params[axis] = dict(found["params"])

        def tune(c: Dict[str, Any]) -> Dict[str, Any]:
            k = 1.2 + (zlib.crc32((c["algorithm"] + repr(sorted(c["options"].items()))).encode()) % 60) / 100.0
            with self._lock:
                p = self._params[axis]
                for key in ("C01.00", "C01.01"):
                    if key in p:
                        p[key] = round(p[key] * k, 1)
            self._emit({"type": "h2h.progress", "axis": axis, "message": f"{c['label']}, tuned (demo)", "step": 0, "of": 1})
            return {"status": "improved", "message": "demo: gains scaled, no motion", "run_id": ""}

        def progress(label: str, step: int, of: int) -> None:
            self._emit({"type": "h2h.progress", "axis": axis, "message": label, "step": step, "of": of})

        try:
            result = run_head_to_head(axis, cands, int(repeats), snapshot, restore, tune,
                                      lambda ids, n: self.compare(axis, ids, n, reference=ids[0]), progress=progress)
        finally:
            self._emit({"type": "h2h.progress", "axis": axis, "message": "", "step": 0, "of": 0})
        self._log("info", line(axis, "engine compare", "finished", result["error"] or (f"lowest score {result['winner']}" if result["winner"] else "no clear winner")))
        return result

    def rigidity_readout(self, axis: str) -> Dict[str, Any]:
        """Same shape as the real readout, from the simulators' invented table."""
        from ..rigidity import sim_preset_raw

        with self._lock:
            ax = self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            if ax.armed:
                raise RuntimeError(f"{axis} is armed. The rigidity readout runs with the motor off: disarm {axis} first")
            bid = self._add_backup(axis, "Before rigidity readout")
            now = dict(self._params[axis])
        keys = ["C01.00", "C01.01", "C01.02", "C01.03"]
        second = ["C01.08", "C01.09", "C01.0A", "C01.0B"]
        names = ["position loop gain", "speed loop gain", "speed integral time", "torque filter"]
        scales, units = [0.1, 0.1, 0.01, 1.0], ["rad/s", "Hz", "ms", "Hz"]
        levels = list(range(0, 32))
        rows = []
        for mode in ("Standard", "Positioning"):
            for n, level in enumerate(levels):
                self._emit({"type": "rigidity.progress", "axis": axis, "message": f"{mode} mode, level {level}",
                            "step": len(rows) + 1, "of": 2 * len(levels)})
                time.sleep(min(0.03, self._step_s / 10))
                raw = sim_preset_raw(level)
                values = {k: round(v * sc, 2) for k, v, sc in zip(keys, raw["first"], scales)}
                second_raw = raw["second"] if mode == "Positioning" else [560, 350, 2274, 280]
                values.update({k: round(v * sc, 2) for k, v, sc in zip(second, second_raw, scales)})
                rows.append({"mode": 1 if mode == "Standard" else 2, "mode_label": mode, "level": level, "values": values})
        self._emit({"type": "rigidity.progress", "axis": axis, "message": "", "step": 0, "of": 0})
        all_keys = keys + second
        self._log("info", f"{axis}  rigidity readout  finished  drive restored")
        return {
            "axis": axis, "mode_key": "C00.04", "level_key": "C00.05", "levels": levels,
            "modes": ["Standard", "Positioning"], "keys": all_keys,
            "keys_by_mode": {"Standard": keys, "Positioning": all_keys}, "rows": rows,
            "baseline": {**{k: now.get(k) for k in keys}, **dict(zip(second, [56.0, 35.0, 22.74, 280.0])), "C00.04": 0, "C00.05": 12},
            "manual_mode_changed": [], "backup_id": bid, "cancelled": False, "error": "",
            "restored": True, "restore_error": "", "not_restored": [],
            "labels": {**{k: f"{k} 1st {n}" for k, n in zip(keys, names)},
                       **{k: f"{k} 2nd {n}" for k, n in zip(second, names)}},
            "units": dict(zip(all_keys, units + units)), "profile": "a6ec", "simulated": True,
            "created": datetime.now().replace(microsecond=0).isoformat(), "files": {},
        }

    def restore_backup(self, axis: str, backup_id: str) -> Dict[str, Any]:
        with self._lock:
            self._axis(axis)
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            found = next((b for b in self._backups.get(axis, []) if b["id"] == backup_id), None)
            if found is None:
                raise KeyError(f"No backup {backup_id} for {axis}")
            bid = self._add_backup(axis, f"Before restore of {found['label']}")
            self._params[axis] = dict(found["params"])
            params = dict(self._params[axis])
        self._log("info", line(axis, "backup restored", f"drive {self._axes[axis].setup.slave}", backup_id))
        pending = self._apply
        if pending and axis in pending["axes"] and not getattr(self, "_answering", False):
            rest = {n: b for n, b in pending["axes"].items() if n != axis}
            self._apply = {"run_id": pending["run_id"], "axes": rest} if rest else None
            self._note_apply(pending["run_id"], {axis: f"not applied, backup {backup_id} restored"}, bool(rest))
        return {"params": params, "backup_id": bid}

    # -- gains of a past run (issue #30), same answers as the real service ---

    def run_gains(self, run_id: str) -> Dict[str, Any]:
        run = self.get_run(run_id)
        rows: Dict[str, Dict[str, Any]] = {}
        for name, entry in (run.get("summary") or {}).items():
            if not isinstance(entry, dict):
                continue
            if entry.get("backup_before") or entry.get("backup_after"):
                rows[name] = {"axis": name, "before": entry.get("backup_before") or "",
                              "result": entry.get("backup_after") or ""}
            for axis, backup in (entry.get("backups") or {}).items():
                rows.setdefault(axis, {"axis": axis, "before": backup, "result": ""})
        names = {a.name: a for a in self._setup.axes}
        for row in rows.values():
            ax = names.get(row["axis"])
            row["vertical"] = bool(ax and ax.vertical)
            have = {b["id"] for b in self._backups.get(row["axis"], [])}
            row["missing"] = []
            for which in ("before", "result"):
                if row[which] and row[which] not in have:
                    row["missing"].append(f"backup {row[which]} not found")
                    row[which] = ""
        why = "a run is in progress" if self._tune["running"] else ""
        return {"run_id": run_id, "machine": "sim", "why": why, "axes": sorted(rows.values(), key=lambda r: r["axis"])}

    def preview_run_gains(self, run_id: str, axis: str, which: str) -> List[Dict[str, Any]]:
        row = next((r for r in self.run_gains(run_id)["axes"] if r["axis"] == axis), None)
        if row is None or which not in ("result", "before") or not row[which]:
            raise KeyError(f"run {run_id} has no such gains for axis {axis}")
        return self.preview_gains(axis, backup_id=row[which])

    def load_run_gains(self, run_id: str, axis: str, which: str) -> Dict[str, Any]:
        if which not in ("result", "before"):
            raise ValueError('which must be "result" or "before"')
        info = self.run_gains(run_id)
        if info["why"]:
            raise RuntimeError(f"gains of run {run_id} not loaded: {info['why']}")
        row = next((r for r in info["axes"] if r["axis"] == axis), None)
        if row is None or not row[which]:
            raise KeyError(f"run {run_id} has no such gains for axis {axis}")
        out = self.restore_backup(axis, row[which])
        self._log("info", line(axis, "gains loaded", f"run {run_id}",
                               "result of the run" if which == "result" else "gains from before the run"))
        return {**out, "run_id": run_id, "axis": axis, "which": which, "source_backup": row[which]}

    # -- Apply changes? (issue #18) -----------------------------------------

    def _apply_view(self) -> Optional[Dict[str, Any]]:
        p = self._apply
        if not p:
            return None
        vertical = [a.name for a in self._setup.axes if a.name in p["axes"] and a.vertical]
        return {"run_id": p["run_id"], "axes": sorted(p["axes"]), "vertical": vertical}

    def pending_apply(self) -> Optional[Dict[str, Any]]:
        return self._apply_view()

    def _offer_apply(self, run: Dict[str, Any], offer: Dict[str, str]) -> None:
        if offer:
            run["apply"] = {"state": "pending", "axes": {n: "pending" for n in offer}, "backups": dict(offer)}
            self._apply = {"run_id": run["run_id"], "axes": dict(offer)}

    def apply_run(self, run_id: str, keep: List[str]) -> Dict[str, Any]:
        p = self._apply
        if not p or p["run_id"] != run_id:
            raise KeyError(f"run {run_id!r} has no changes waiting to be applied")
        unknown = sorted(set(keep) - set(p["axes"]))
        if unknown:
            raise ValueError(f"not in run {run_id}: {', '.join(unknown)}")
        if self._tune["running"]:
            raise RuntimeError("A tune run is in progress")
        return {"run_id": run_id, "axes": self._answer_apply(p, set(keep), "applied"), "pending": self._apply_view()}

    def _answer_apply(self, p: Dict[str, Any], keep: set, how: str) -> Dict[str, str]:
        answers: Dict[str, str] = {}
        self._answering = True
        try:
            for name, backup in p["axes"].items():
                if name in keep:
                    answers[name] = "applied"
                    self._log("info", line(name, "apply", "new gains kept", f"run {p['run_id']}"))
                    continue
                try:
                    self.restore_backup(name, backup)
                    answers[name] = "not applied"
                    self._log("info", line(name, "apply", "previous gains written back", f"backup {backup}"))
                except Exception as exc:  # noqa: BLE001
                    answers[name] = f"write-back failed: {exc}"
        finally:
            self._answering = False
        self._apply = None
        self._note_apply(p["run_id"], answers, False, how)
        self._emit({"type": "tune.apply", "run_id": p["run_id"], "axes": answers})
        return answers

    def _note_apply(self, run_id: str, answers: Dict[str, str], open_: bool, how: str = "applied") -> None:
        with self._lock:
            for r in self._runs:
                if r["run_id"] == run_id:
                    entry = r.setdefault("apply", {"axes": {}})
                    entry.setdefault("axes", {}).update(answers)
                    entry["state"] = "pending" if open_ else how
                    entry["answered"] = datetime.now().replace(microsecond=0).isoformat()

    # -- tuning ------------------------------------------------------------

    def _gains_of(self, axis: str) -> Dict[str, float]:
        p = self._params[axis]
        return {name: float(p[key]) for name, key in GAIN_KEYS.items()}

    def _tune_request(self, req: TuneRequest) -> None:
        if not req.axes:
            raise ValueError("No axis selected")
        if req.mode not in ("sequential", "simultaneous", "interpolation"):
            raise ValueError(f"Unknown mode {req.mode}")
        if req.mode == "interpolation":
            from ..engine.interp_run import check_pair  # noqa: PLC0415

            check_pair([self._setup_axis(n) for n in req.axes], req.options)
        if "speed_gain_max_hz" in (req.options or {}):
            try:
                validate_option("speed_gain_max_hz", req.options["speed_gain_max_hz"])
            except OptionError as exc:
                raise ValueError(str(exc)) from None
        if len(set(req.axes)) != len(req.axes):
            raise ValueError("An axis is listed twice")

    def start_tune(self, req: TuneRequest) -> str:
        self._tune_request(req)
        with self._lock:
            if not self._connected:
                raise RuntimeError("Not connected to a bus")
            if self._tune["running"]:
                raise RuntimeError("A tune run is already in progress")
            if self._apply:
                raise RuntimeError(f"run {self._apply['run_id']}: answer Apply changes first "
                                   f"(new gains on {', '.join(self._apply['axes'])} not applied yet)")
            if self._stop_latched:
                raise RuntimeError(f"Stop is latched ({self._stop_reason}). Clear it first.")
            if req.parent_run and not any(r["run_id"] == req.parent_run for r in self._runs):
                raise KeyError(f"No run {req.parent_run}")
            for name in req.axes:
                ax = self._axis(name)
                if not ax.armed:
                    raise RuntimeError(f"axis {name} is not armed")
                if ax.busy:
                    raise RuntimeError(f"{name} is still moving")
                rel = ax.cmd - ax.origin
                if rel < -ax.setup.travel_neg - 1e-3 or rel > ax.setup.travel_pos + 1e-3:
                    raise RuntimeError(
                        f"axis {name} is at {rel:+.3f} {ax.setup.unit}, outside its tuning window "
                        f"-{ax.setup.travel_neg:g} to +{ax.setup.travel_pos:g}: jog back inside it or set zero here"
                    )
            run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + "".join(req.axes)
            taken = {r["run_id"] for r in self._runs}
            n = 2
            while run_id in taken:  # two demo runs can start in the same second
                run_id = run_id.rsplit("_", 1)[0] + f"_{n}"
                n += 1
            self._tune = {"running": True, "run_id": run_id, "phase": "preflight", "axis": req.axes[0]}
            self._cancel.clear()
            target = self._run_contour if req.mode == "interpolation" else self._run_tune
            self._tune_thread = threading.Thread(target=target, args=(run_id, req), name="demo-tune", daemon=True)
            self._tune_thread.start()
        return run_id

    # -- two axes together (simulated measurement) --------------------------

    DEMO_TAU_S = {"X": 0.0005, "Y": 0.0009, "Z": 0.0012}

    def _setup_axis(self, name: str) -> AxisSetup:
        for a in self._setup.axes:
            if a.name == name:
                return a
        raise KeyError(f"Unknown axis {name}")

    def contour_plan(self, axes: List[str], options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from ..engine.interp_run import PairAxis, make_plan, plan_to_json  # noqa: PLC0415

        req = TuneRequest(axes=list(axes), mode="interpolation", dry_run=True, options=dict(options or {}))
        self._tune_request(req)
        pair = [PairAxis(self._setup_axis(n), 0.0, 0.0) for n in axes]
        return plan_to_json(make_plan(pair, self._setup.cycle_us, req.options))

    DEMO_ROLE_KEYS = {"pos_gain_rad_s": "C01.00", "speed_ff_pct": "C01.14"}

    def _demo_tau(self, axis: str, start: Dict[str, float]) -> float:
        """Lag of one axis: DEMO_TAU_S at the starting gains, then the model
        tau = (1 - ff/100) / Kp for what matching changed since."""
        p = self._params[axis]
        kp0, ff0 = float(start["C01.00"]), float(start["C01.14"])
        kp, ff = float(p["C01.00"]), float(p["C01.14"])
        return self.DEMO_TAU_S.get(axis, 0.0007) + (1 - ff / 100) / kp - (1 - ff0 / 100) / kp0

    def _run_contour(self, run_id: str, req: TuneRequest) -> None:
        """Plays nothing: the measured path is the command through a first-order lag per axis.
        With ``match`` the lag follows the demo gains, so the matcher really changes them."""
        from ..engine import contour  # noqa: PLC0415
        from ..engine import matcher as matcher_mod  # noqa: PLC0415
        from ..engine.interp_run import PairAxis, make_plan, plan_to_json  # noqa: PLC0415

        started = datetime.now().replace(microsecond=0)
        journal: List[Dict[str, Any]] = []
        pair_name = "+".join(req.axes)
        matching = bool((req.options or {}).get("match"))

        def emit(ev: Dict[str, Any]) -> None:
            ev = dict(ev, run_id=run_id)
            ev.setdefault("t", self._now())
            journal.append(ev)
            self._emit(ev)

        status, error, report, plan_json = "dry_run", "", None, None
        after_report, match, backups = None, None, {}
        results: List[Dict[str, Any]] = []
        start = {n: dict(self._params[n]) for n in req.axes}
        rng = np.random.default_rng(7)
        counter = {"i": 0, "of": 0}
        try:
            pair = [PairAxis(self._setup_axis(n), 0.0, 0.0) for n in req.axes]
            dt = self._setup.cycle_us * 1e-6
            plan = make_plan(pair, self._setup.cycle_us, req.options)
            plan_json = plan_to_json(plan)
            scored_moves = [m for m in plan["moves"] if not m.meta.get("creep")]
            match_moves = [m for m in scored_moves if m.meta.get("feed_factor") == 1.0] or scored_moves[:4]
            counter["of"] = len(plan["moves"]) + (8 * len(match_moves) + len(scored_moves) if matching else 0)
            emit({"type": "tune.started", "request": asdict(req),
                  "estimate_s": round(counter["of"] * min(0.3, max(self._step_s, 0.01)), 1)})

            def play(move: Any, phase: str, label: str = "") -> Dict[str, Any]:
                if self._cancel.is_set():
                    raise matcher_mod.MatchCancelled()
                counter["i"] += 1
                i = counter["i"]
                stage = "match" if phase == "match" else "verify" if phase == "after" else "contour"
                with self._lock:
                    self._tune.update(phase=stage, axis=pair_name)
                emit({"type": "tune.progress", "axis": pair_name, "phase": stage,
                      "message": f"{label + ': ' if label else ''}{move.meta['name']} at {move.meta['feed']:.3g} mm/s",
                      "step": min(i, counter["of"]), "of": counter["of"]})
                time.sleep(min(0.3, self._step_s))
                pre = int(round(0.1 / dt))
                cmd = [np.concatenate([np.zeros(pre), arr, np.zeros(pre)]) for arr in (move.x, move.y)]
                pos = []
                for c, name in zip(cmd, req.axes):
                    tau = max(self._demo_tau(name, start[name]), 1e-5)
                    out = np.zeros_like(c)
                    k = dt / (tau + dt)
                    for j in range(1, c.size):
                        out[j] = out[j - 1] + k * (c[j] - out[j - 1])
                    pos.append(out + rng.normal(0.0, 0.00004, c.size))
                res = contour.measure_move(move.meta, cmd[0], cmd[1], pos[0], pos[1], dt, offset=pre)
                res["index"] = i
                res["phase"] = phase
                if label:
                    res["label"] = label
                results.append(res)
                if not move.meta.get("creep"):
                    emit({"type": "log", "level": "info", "message": contour_line(pair_name, res)})
                    emit({"type": "tune.contour", "axis": pair_name, "result": res})
                return res

            for move in plan["moves"]:
                play(move, "before")
            if matching:
                def measure(label: str) -> Dict[str, Any]:
                    rs = [play(m, "match", label) for m in match_moves]
                    d = [r for r in rs if r.get("scored") and r["kind"] == "diagonal"]
                    c = [r for r in rs if r.get("scored") and r["kind"] == "circle"]
                    return {"tau": [float(np.mean([r["tau"][0] for r in d])), float(np.mean([r["tau"][1] for r in d]))],
                            "circle_rms": max((float(r["contour_rms"]) for r in c), default=0.0)}

                def read(i: int) -> Dict[str, float]:
                    p = self._params[req.axes[i]]
                    return {"pos_gain_rad_s": float(p["C01.00"]), "speed_ff_pct": float(p["C01.14"]),
                            "speed_ff_source": 1.0}

                def write(i: int, values: Dict[str, float]) -> Dict[str, float]:
                    name = req.axes[i]
                    schema = {s_["key"]: s_ for s_ in self._schema()}
                    with self._lock:
                        if name not in backups:
                            backups[name] = self._add_backup(name, f"Before lag matching ({pair_name})")
                        out = {}
                        for role, v in values.items():
                            key = self.DEMO_ROLE_KEYS[role]
                            old = float(self._params[name][key])
                            v = round(float(v), 1)
                            self._params[name][key] = v
                            out[role] = v
                            emit({"type": "log", "level": "info", "message": write_line(
                                name, self._axes[name].setup.slave, _code_ref(key), old, v, schema[key]["unit"])})
                    return out

                def limits(i: int, role: str) -> Tuple[float, float]:
                    s_ = next(x for x in self._schema() if x["key"] == self.DEMO_ROLE_KEYS[role])
                    return float(s_["min"]), float(s_["max"])

                matcher = matcher_mod.Matcher(
                    list(req.axes), measure, read, write, limits=limits,
                    writable=lambda i, role: role in self.DEMO_ROLE_KEYS, cancel=self._cancel,
                    log=lambda m: emit({"type": "log", "level": "info", "message": line(pair_name, "match", m)}),
                )
                def put_back() -> None:
                    with self._lock:
                        for n in req.axes:
                            self._params[n].update({k: start[n][k] for k in self.DEMO_ROLE_KEYS.values()})

                try:
                    match = matcher.run()
                except matcher_mod.MatchCancelled:
                    put_back()
                    raise
                status = "improved" if match["status"] == "matched" else "no_change"
                if match["changes"]:
                    try:
                        after = [play(m, "after", "verify") for m in scored_moves]
                    except matcher_mod.MatchCancelled:
                        put_back()
                        match = dict(match, status="cancelled", restored="starting gains written back")
                        raise
                    after_report = contour.contour_report(after, axes=list(req.axes))
                    after_report["summary"] = [x for x in after_report["summary"]
                                               if x != "Nothing was written to a drive."]
            before = [r for r in results if r.get("scored") and r.get("phase") == "before"]
            report = contour.contour_report(before, axes=list(req.axes)) if before else None
            if matching and report is not None:
                report["summary"] = [x for x in report["summary"] if x != "Nothing was written to a drive."]
        except matcher_mod.MatchCancelled:
            status, error = "cancelled", ""
        except Exception as exc:  # noqa: BLE001
            status, error = "failed", str(exc)
        entry: Dict[str, Any] = {"status": status, "contour": report}
        if matching:
            entry.update({"match": match, "after": after_report, "backups": backups})
            entry["reason"] = error or (
                "Lags matched. New gains stored on the drives." if status == "improved"
                else "Lags already matched. Nothing written." if (match or {}).get("status") == "already_matched"
                else "No step reduced the lag difference. Starting gains on the drives." if match
                else "Starting gains on the drives.")
        else:
            entry["reason"] = error or "Measured. Nothing written to the drives."
        summary = {pair_name: entry}
        run = {
            "run_id": run_id, "started": started.isoformat(),
            "finished": datetime.now().replace(microsecond=0).isoformat(),
            "status": status, "axes": list(req.axes), "mode": req.mode,
            "speed_ceiling_hz": _limits(req.options or {})["speed_cap"],
            "dry_run": not matching, "request": asdict(req), "summary": summary, "parent_run": "",
            "machine": self._setup.name, "interface": self._interface, "plan": plan_json,
            "contour": {"results": [r for r in results if not r.get("creep")], "report": report, "plan": plan_json,
                        "after": after_report, "match": match},
            "measurements": [], "events": journal,
        }
        with self._lock:
            self._tune = {"running": False, "run_id": "", "phase": "", "axis": ""}
            self._offer_apply(run, dict(backups) if matching and status == "improved" else {})
            self._runs.append(run)
        finished = {"type": "tune.finished", "status": status, "summary": summary, "apply": sorted((run.get("apply") or {}).get("backups", {}))}
        if error:
            finished["error"] = error
        emit(finished)

    def cancel_tune(self) -> None:
        with self._lock:
            running = self._tune["running"]
        if running:
            self._cancel.set()
            t = self._tune_thread
            if t is not None and t is not threading.current_thread():
                t.join(timeout=5.0)

    def list_runs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [
                {k: v for k, v in run.items() if k not in ("events", "measurements", "_seed", "_held")}
                for run in reversed(self._runs) if run["status"] != "running"
            ]

    def get_run(self, run_id: str) -> Dict[str, Any]:
        with self._lock:
            run = next((r for r in self._runs if r["run_id"] == run_id), None)
            if run is None:
                raise KeyError(f"No run {run_id}")
            if run.get("_seed") is not None and not run.get("measurements"):
                self._materialise_seed(run)
            feedback.assign_steps(run.get("measurements") or [])
            run.setdefault("feedback", [])
            run.setdefault("parent_run", "")
            return {k: copy.copy(v) for k, v in run.items() if k not in ("_seed", "_held")}

    # -- feedback on a run: the same records and rules as the real service ----

    def list_feedback(self, run_id: str) -> List[Dict[str, Any]]:
        return self.get_run(run_id)["feedback"]

    def _stored_run(self, run_id: str) -> Dict[str, Any]:
        return next(r for r in self._runs if r["run_id"] == run_id)

    def _live_guard(self, run_id: str, source: str) -> bool:
        live = self._tune["running"] and self._tune["run_id"] == run_id
        if live and source != "ui":
            raise RuntimeError("Run in progress: its steps can be marked only in the app")
        return live

    def add_feedback(self, run_id: str, mark: Dict[str, Any], source: str = "ui") -> List[Dict[str, Any]]:
        live = self._live_guard(run_id, source)
        clean = feedback.clean_mark(self.get_run(run_id), mark, source)
        with self._lock:
            run = self._stored_run(run_id)
            feedback.check_owner(run.get("feedback") or [], clean["axis"], clean["step"], source)
            if live and clean["kind"] != "fine":
                marks = feedback.put_mark(run.get("feedback") or [], clean)
                found = feedback.limits_from_feedback(run, marks, clean["axis"])
                held = run["_held"].setdefault(clean["axis"], {})
                for key, (option, name, unit) in feedback.LADDERS.items():
                    cap = found["options"].get(option)
                    if cap is not None and cap < held.get(key, math.inf):
                        held[key] = cap
                        self._log("info", line(clean["axis"], f"step {clean['step']} marked", f"{name.lower()} limit {cap:.4g} {unit}"))
            run["feedback"] = feedback.put_mark(run.get("feedback") or [], clean)
            return list(run["feedback"])

    def remove_feedback(self, run_id: str, axis: str, step: int, source: str = "ui") -> List[Dict[str, Any]]:
        self._live_guard(run_id, source)
        self.get_run(run_id)
        with self._lock:
            run = self._stored_run(run_id)
            feedback.check_owner(run.get("feedback") or [], axis, int(step), source)
            marks = feedback.drop_mark(run.get("feedback") or [], axis, int(step))
            if len(marks) == len(run.get("feedback") or []):
                raise KeyError(f"Run {run_id} has no mark on axis {axis} step {step}")
            run["feedback"] = marks
            return list(marks)

    def learned_limits(self) -> List[Dict[str, Any]]:
        """As the real service: the newest marked run per axis whose limits can be used."""
        resets = getattr(self, "_learned_resets", {})
        out: List[Dict[str, Any]] = []
        left = {a.name for a in self._setup.axes}
        with self._lock:
            runs = sorted(((r["run_id"], list(r.get("feedback") or []), r.get("started", "")) for r in self._runs
                           if r.get("status") != "running"), reverse=True)
        for run_id, marks, started in runs:
            for axis in sorted({m.get("axis") for m in marks if m.get("kind") != "fine"} & left):
                left.discard(axis)
                if resets.get(axis) and run_id <= resets[axis]:
                    continue
                try:
                    limits = self.feedback_limits(run_id, axis)
                except Exception:  # noqa: BLE001
                    continue
                if limits.get("usable"):
                    out.append({"axis": axis, "run_id": run_id, "started": started, "limits": limits})
        names = [a.name for a in self._setup.axes]
        return sorted(out, key=lambda r: names.index(r["axis"]) if r["axis"] in names else 99)

    def reset_learned_limits(self, axis: str) -> Dict[str, Any]:
        offer = next((o for o in self.learned_limits() if o["axis"] == axis), None)
        if offer is None:
            return {"axis": axis, "reset": False}
        self._learned_resets = {**getattr(self, "_learned_resets", {}), axis: offer["run_id"]}
        self._log("info", line(axis, "learned limits reset", f"marks up to run {offer['run_id']} not offered"))
        return {"axis": axis, "reset": True, "run_id": offer["run_id"]}

    def feedback_limits(self, run_id: str, axis: Optional[str] = None) -> Dict[str, Any]:
        run = self.get_run(run_id)
        if axis is not None and axis not in (run.get("axes") or []):
            raise KeyError(f"Run {run_id} has no axis {axis}")
        result = feedback.limits_from_feedback(run, run["feedback"], axis)
        result["warnings"] = []
        return result

    def preview_gains(self, axis: str, backup_id: str = "", run_id: str = "", step: Optional[int] = None) -> List[Dict[str, Any]]:
        if backup_id:
            with self._lock:
                self._axis(axis)
                found = next((b for b in self._backups.get(axis, []) if b["id"] == backup_id), None)
            if found is None:
                raise KeyError(f"No backup {backup_id} for {axis}")
            want = found["params"]
        else:
            gains = feedback.gains_at(self.get_run(run_id), axis, step)
            want = {GAIN_KEYS[k]: v for k, v in gains.items() if k in GAIN_KEYS}
        with self._lock:
            now = dict(self._params[self._axis(axis).setup.name])
        schema = {s["key"]: s for s in self._schema()}
        return [
            {"key": k, "label": schema[k]["label"], "unit": schema[k]["unit"], "old": now.get(k), "new": float(v)}
            for k, v in want.items()
            if k in schema and schema[k]["writable"] and now.get(k) != v
        ]

    def test_move(self, axes: List[str]) -> Dict[str, Any]:
        if not axes:
            raise ValueError("No axis selected")
        with self._lock:
            if self._stop_latched:
                raise RuntimeError(f"Stop is latched ({self._stop_reason}). Clear it first.")
            if self._tune["running"]:
                raise RuntimeError("A tune run is in progress")
            for name in axes:
                if not self._axis(name).armed:
                    raise RuntimeError(f"{name} is not armed")
            self._cancel.clear()
            for name in axes:
                self._start_stroke(name, max(self._step_s * 2.5, 0.05))
        self._sleep(max(self._step_s * 2.5, 0.02))
        out = []
        with self._lock:
            if self._stop_latched:
                raise RuntimeError(f"Test move stopped: {self._stop_reason}")
            for name in axes:
                ax = self._axis(name)
                out.append(synth_measurement(name, ax.setup, self._gains_of(name), self._rng, label="test_move"))
        return {"measurements": out}

    # -- tune internals ----------------------------------------------------

    def _sleep(self, seconds: float) -> bool:
        """Sleep unless cancelled. True = cancelled."""
        return self._cancel.wait(seconds)

    def _start_stroke(self, axis: str, seconds: float) -> None:
        ax = self._axes.get(axis)
        if ax is None:
            return
        stim = dict(DEFAULT_STIMULI.get(axis, {"stroke": 10.0}))
        stim.update({k: v for k, v in (ax.setup.stimulus or {}).items() if v})
        stroke = min(stim["stroke"], ax.setup.travel_pos)
        ax.stroke = (time.monotonic(), stroke, max(seconds, 0.05))
        ax.stroke_until = time.monotonic() + seconds

    def _axis_plan(self, axis: str, req: TuneRequest, summary: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
        """Yields events for one axis. A 'tune.measurement' costs one step of time."""
        prof = _limits(req.options or {})
        opts = req.options or {}
        margin = float(opts.get("margin", prof["margin"]))
        use_notch = not opts.get("no_notch", False)
        use_ff = not opts.get("no_ff", False)
        repeats = int(opts.get("repeats", 3))
        setup = self._axes[axis].setup
        gains = self._gains_of(axis)
        start_gains = dict(gains)
        notes: List[str] = []
        settled = False

        def progress(phase, message, step=0, of=0):
            return {"type": "tune.progress", "axis": axis, "phase": phase, "message": message, "step": step, "of": of}

        def measure(label, g=None):
            m = synth_measurement(axis, setup, g or gains, self._rng, label=label)
            m["type"] = "tune.measurement"
            return m

        out: List[Dict[str, Any]] = []
        log = RunLog(axis, lambda level, text: out.append({"type": "log", "level": level, "message": text}), setup.slave, unit=setup.unit)

        def said():
            """The log lines written since the last call."""
            lines, out[:] = list(out), []
            return lines

        def note(phase, *fields, level="info"):
            out.append({"type": "log", "level": level, "message": line(axis, phase, *fields)})
            return said()

        def wrote(key, old, new):
            """The write line of one gain. A dry run writes nothing."""
            if req.dry_run or old == new:
                return []
            unit = GAIN_TEXT[key][1] if key in GAIN_TEXT else "Hz"
            return note("write", f"drive {setup.slave}", _code_ref(GAIN_KEYS[key]), f"{old:g} → {new:g} {unit}")

        def result(m, state="", why=""):
            log.measured(m)
            log.flush(state, why)
            return said()

        # preflight
        yield progress("preflight", "opmode, torque limit, stroke", 1, 2)
        yield from note("preflight", "drive ready", "opmode 8 (CSP)", "0x6072 torque limit 80 %", "guard 64 %")
        yield progress("preflight", "parameters, backup", 2, 2)
        if not req.dry_run and self._run_backups.get(axis):
            yield from note("baseline", "backup saved", self._run_backups[axis])

        # baseline
        yield progress("baseline", "warm-up, not scored", 0, repeats)
        m = measure("warmup_1")
        yield m
        yield from result(m)
        base = []
        for i in range(repeats):
            yield progress("baseline", f"move {i + 1} of {repeats}", i + 1, repeats)
            m = measure(f"baseline_{i + 1}")
            base.append(m)
            yield m
            yield from result(m)
        scores = [m["metrics"]["score"] for m in base]
        best_score = float(np.mean(scores))
        spread = float(np.std(scores) / (best_score + 1e-12))
        bar = min(0.15, max(0.03, 2 * spread))
        before = {"gains": dict(start_gains), "metrics": {k: round(float(np.mean([m["metrics"][k] for m in base])), 6) for k in base[0]["metrics"]}}
        yield from note("baseline", f"score {best_score * 1000:.2f}", f"spread {spread * 100:.1f} %", f"improvement limit {bar * 100:.0f} %")

        held = self._live_held.get(axis, {})  # ceilings from marks during the run

        def keep_held():
            for k, cap in held.items():
                if gains.get(k, 0.0) > cap:
                    gains[k] = max(cap, start_gains[k])

        def ladder(phase, key, factor, cap, max_steps=8, lower=False):
            """Step one gain until it rings, stops helping, or hits the cap."""
            nonlocal best_score
            best = on_drive = gains[key]
            ring_at = None
            ring_meas = None
            stale = 0
            name, unit = GAIN_TEXT[key]
            title = "position gain" if key == "pos_gain_rad_s" else name
            yield from note(title, f"start {best:g} {unit}", f"{'floor' if lower else 'cap'} {cap:g} {unit}", f"step ×{factor:g}")
            for i in range(1, max_steps + 1):
                cap = cap if lower else min(cap, held.get(key, math.inf))
                cand = gains[key] * factor
                if (not lower and cand > cap) or (lower and cand < cap):
                    yield from note(title, "floor reached" if lower else "cap reached")
                    break
                trial = dict(gains, **{key: round(cand, 2)})
                yield progress(phase, f"{name} {gains[key]:g} → {trial[key]:g} {unit}", i, max_steps)
                yield from wrote(key, gains[key], trial[key])
                on_drive = trial[key]
                m = measure(LABELS[key].format(trial[key]), trial)
                yield m
                if m["verdict"] != "stable":
                    yield from result(m, "rejected")
                    ring_at, ring_meas = trial[key], m
                    break
                yield from result(m, "accepted")
                gains[key] = trial[key]
                if m["metrics"]["score"] < best_score * (1 - bar):
                    best_score = m["metrics"]["score"]
                    best = trial[key]
                    stale = 0
                else:
                    stale += 1
                    if stale >= 2:
                        yield from note(title, f"no improvement over {bar * 100:.0f} % in 2 steps")
                        break
            if ring_at is None:
                gains[key] = best
            keep_held()
            best = gains[key] if ring_at is None else best
            if ring_at is None:
                yield from wrote(key, on_drive, gains[key])
            return best, ring_at, ring_meas

        # speed feedforward: the demo drive is modelled with it already at 100 %
        if use_ff:
            yield progress("speed_ff", "100 % already set", 0, 0)
            yield from note("speed FF", "skipped", "100 % already set")

        # speed
        best, ring_at, ring_meas = yield from ladder("speed", "speed_gain_hz", prof["step"], prof["speed_cap"])
        if ring_at is not None and use_notch and ring_meas["resonance"] and 40 <= ring_meas["resonance"]["freq_hz"] <= 500 \
                and ring_meas["verdict"] == "ringing":
            f = ring_meas["resonance"]["freq_hz"]
            yield progress("notch", f"notch 3 at {f:g} Hz", 1, 1)
            yield from wrote("notch3_hz", gains.get("notch3_hz", 5000.0), f)
            trial = dict(gains, speed_gain_hz=ring_at, notch3_hz=f)
            m = measure(f"speed_{ring_at:g}hz_notched", trial)
            yield m
            if m["verdict"] == "stable":
                yield from result(m, "accepted")
                gains.update(speed_gain_hz=ring_at, notch3_hz=f)
                notes.append(f"notch 3 at {f:g} Hz")
                if m["metrics"]["score"] < best_score:
                    best_score = m["metrics"]["score"]
                best, ring_at, ring_meas = yield from ladder("speed", "speed_gain_hz", prof["step"], prof["speed_cap"], 4)
                if ring_at is None:
                    best = gains["speed_gain_hz"]
            else:
                yield from result(m, "rejected")
                yield from wrote("notch3_hz", f, gains.get("notch3_hz", 5000.0))
        if ring_at is not None:
            settle = round(ring_at * margin, 1)
            kind = "HF noise" if ring_meas["verdict"] == "hf" else "ringing"
            yield progress("speed", f"speed gain {ring_at:g} → {settle:g} Hz, margin {margin:g}", 0, 0)
            yield from wrote("speed_gain_hz", ring_at, settle)
            gains["speed_gain_hz"] = settle
            m = measure(f"speed_margin_{settle:g}hz")
            yield m
            yield from result(m, "accepted")
            notes.append(f"speed gain: {kind} at {ring_at:g} Hz, set to {gains['speed_gain_hz']:g} Hz")
            settled = True
            best_score = min(best_score, m["metrics"]["score"])

        # position
        best, ring_at, ring_meas = yield from ladder("position", "pos_gain_rad_s", 1.2, prof["pos_cap"])
        if ring_at is not None:
            settle = round(ring_at * margin, 1)
            yield progress("position", f"Kp {ring_at:g} → {settle:g} rad/s, margin {margin:g}", 0, 0)
            yield from wrote("pos_gain_rad_s", ring_at, settle)
            gains["pos_gain_rad_s"] = settle
            m = measure(f"pos_margin_{settle:g}rads")
            yield m
            yield from result(m, "accepted")
            notes.append(f"Kp: ringing at {ring_at:g} rad/s, set to {settle:g} rad/s")
            settled = True

        # integral
        if gains["integral_ms"] > prof["ti_floor"]:
            yield from ladder("integral", "integral_ms", 0.75, prof["ti_floor"], 4, lower=True)
        else:
            yield progress("integral", f"at the floor, {prof['ti_floor']:g} ms", 0, 0)
            yield from note("integral", "skipped", f"at the floor {prof['ti_floor']:g} ms")

        # feedforward
        if not use_ff:
            yield progress("feedforward", "off in options", 0, 0)
            yield from note("feedforward", "skipped", "off in options")
        elif self._params[axis].get("C01.16", 0) == 0:
            yield progress("feedforward", "torque FF source C01.16 is 0", 0, 0)
            yield from note("feedforward", "skipped", "torque FF source C01.16 is 0")
            notes.append("feedforward skipped, torque FF source C01.16 is 0")
        else:
            yield from ladder("feedforward", "torque_ff_pct", 1.15, 200.0, 3)

        # verify
        keep_held()
        yield progress("verify", "final gains, then 1 s at rest", 1, 1)
        final = measure("verify")
        yield final
        yield from result(final)
        if final["verdict"] != "stable":
            was = gains["speed_gain_hz"]
            gains["speed_gain_hz"] = round(was * 0.75, 1)
            yield progress("verify", f"speed gain {was:g} → {gains['speed_gain_hz']:g} Hz", 1, 1)
            yield from wrote("speed_gain_hz", was, gains["speed_gain_hz"])
            final = measure("verify_backoff")
            yield final
            yield from result(final)

        # finalize
        after = {"gains": dict(gains), "metrics": final["metrics"]}
        gain_pct = (1 - after["metrics"]["score"] / before["metrics"]["score"]) * 100
        if final["verdict"] != "stable":
            status = "failed"
            reason = "final check unstable, original gains restored"
        elif gain_pct >= bar * 100:
            status = "improved"
            reason = f"score {-gain_pct:+.1f} %"
        elif settled:
            status = "margin_limited"
            reason = f"at the stability margin, score {-gain_pct:+.1f} %"
        else:
            status = "no_change"
            reason = "no step above the improvement limit"
        notes.append(reason)
        if req.dry_run:
            notes.append("dry run, nothing written")
        yield progress("finalize", "nothing written" if req.dry_run else "gains stored on the drive", 1, 1)
        yield from note("end", "dry run" if req.dry_run else status.replace("_", " "), reason, "nothing written" if req.dry_run else "",
                        level="warn" if status == "failed" else "info")
        kept = not req.dry_run and status in ("improved", "margin_limited")
        summary[axis] = {"before": before, "after": after, "notes": notes, "status": status,
                         "backup_before": None if req.dry_run else self._run_backups.get(axis),
                         "backup_after": self._add_backup(axis, "one_click") if kept else None}

    def _apply_gains(self, axis: str, gains: Dict[str, float]) -> None:
        for name, key in GAIN_KEYS.items():
            if name in gains:
                self._params[axis][key] = gains[name]

    def _run_tune(self, run_id: str, req: TuneRequest) -> None:
        started = datetime.now().replace(microsecond=0)
        journal: List[Dict[str, Any]] = []
        measured: List[Dict[str, Any]] = []
        summary: Dict[str, Any] = {}
        status = "failed"
        error = ""

        def emit(ev: Dict[str, Any]) -> None:
            ev = dict(ev)
            ev["run_id"] = run_id
            ev.setdefault("t", self._now())
            journal.append(ev)
            if ev["type"] == "tune.measurement":
                measured.append(ev)
            self._emit(ev)

        request = asdict(req)
        with self._lock:
            n_meas = self._estimate_moves(req)
        emit({"type": "tune.started", "request": request, "estimate_s": round(n_meas * max(self._step_s, 0.01) * 1.1, 1)})
        try:
            with self._lock:
                self._run_backups = {name: self._add_backup(name, f"Before tune run {run_id}") for name in req.axes}
                # The run is on the list from its first move, so its steps can be marked while it goes on.
                self._live_held = {name: {} for name in req.axes}
                self._runs.append({
                    "run_id": run_id, "started": started.isoformat(), "status": "running", "axes": list(req.axes),
                    "mode": req.mode, "speed_ceiling_hz": _limits(req.options or {})["speed_cap"],
                    "dry_run": req.dry_run, "request": request,
                    "summary": {}, "parent_run": req.parent_run or "", "machine": self._setup.name,
                    "interface": self._interface, "events": journal, "measurements": measured,
                    "_held": self._live_held,
                })
            plans = {name: self._axis_plan(name, req, summary) for name in req.axes}
            order = list(req.axes)
            cancelled = False

            def advance(name: str) -> bool:
                """Run one axis up to and including its next measurement. False = plan done."""
                for ev in plans[name]:
                    if ev["type"] == "tune.progress":
                        with self._lock:
                            self._tune.update(phase=ev["phase"], axis=name)
                    if ev["type"] == "tune.measurement":
                        with self._lock:
                            self._start_stroke(name, self._step_s)
                        return_ev = ev
                        pending.append(return_ev)
                        return True
                    emit(ev)
                return False

            if req.mode == "sequential":
                for name in order:
                    while True:
                        pending: List[Dict[str, Any]] = []
                        more = advance(name)
                        if pending:
                            cancelled = self._sleep(self._step_s)
                            if cancelled:
                                break
                            for ev in pending:
                                emit(ev)
                        if not more:
                            break
                    if cancelled:
                        break
            else:
                live = list(order)
                while live and not cancelled:
                    pending = []
                    for name in list(live):
                        if not advance(name):
                            live.remove(name)
                    if pending:
                        cancelled = self._sleep(self._step_s)
                        if cancelled:
                            break
                        for ev in pending:
                            emit(ev)
            with self._lock:
                stopped = self._stop_latched
                reason = self._stop_reason
            if cancelled:
                status = "failed" if stopped and reason != "user stop" else "cancelled"
                for name in req.axes:
                    summary.setdefault(name, {"before": {"gains": self._gains_of(name), "metrics": {}},
                                              "after": {"gains": self._gains_of(name), "metrics": {}},
                                              "notes": [], "status": status})
                    summary[name]["notes"] = [
                        (f"stopped, {reason}, " if stopped else "cancelled, ") + "original gains restored"
                    ]
                    summary[name]["after"] = copy.deepcopy(summary[name]["before"])
                    summary[name]["status"] = status
                for name in req.axes:
                    emit({"type": "log", "level": "warn", "message": line(name, "end", status, "original gains restored")})
            else:
                sts = [summary[n]["status"] for n in req.axes]
                if req.dry_run:
                    status = "dry_run"
                elif "failed" in sts:
                    status = "failed"
                elif "improved" in sts:
                    status = "improved"
                elif "margin_limited" in sts:
                    status = "margin_limited"
                else:
                    status = "no_change"
                if not req.dry_run:
                    with self._lock:
                        for name in req.axes:
                            if summary[name]["status"] in ("improved", "margin_limited"):
                                self._apply_gains(name, summary[name]["after"]["gains"])
        except Exception as exc:  # pragma: no cover - demo safety net
            error = str(exc)
            status = "failed"
            emit({"type": "log", "level": "error", "message": line("run", "failed", exc)})
        finally:
            finished = {"type": "tune.finished", "status": status, "summary": summary}
            if error:
                finished["error"] = error
            run = {
                "run_id": run_id, "started": started.isoformat(),
                "finished": datetime.now().replace(microsecond=0).isoformat(),
                "status": status, "axes": list(req.axes), "mode": req.mode,
                "speed_ceiling_hz": _limits(req.options or {})["speed_cap"], "dry_run": req.dry_run, "request": request, "summary": summary,
                "parent_run": req.parent_run or "", "proposed_by": req.proposed_by or "",
                "machine": self._setup.name, "interface": self._interface,
            }
            # the record is there before the page hears the run is over, so
            # a step can be marked straight away
            run["measurements"] = [e for e in journal if e["type"] == "tune.measurement"]
            run["events"] = journal
            with self._lock:
                for ax in self._axes.values():
                    ax.stroke_until = 0.0
                if not req.dry_run:
                    self._offer_apply(run, {
                        n: v["backup_before"] for n, v in summary.items()
                        if v.get("status") in ("improved", "margin_limited") and v.get("backup_before")})
                    finished["apply"] = sorted((run.get("apply") or {}).get("backups", {}))
                for i, r in enumerate(self._runs):
                    if r["run_id"] == run_id:  # the live entry, with any marks made on it
                        run["feedback"] = r.get("feedback") or []
                        self._runs[i] = run
                        break
                else:
                    self._runs.append(run)
                self._tune = {"running": False, "run_id": "", "phase": "", "axis": ""}
            emit(finished)

    # -- seeded history ----------------------------------------------------

    def _seed_runs(self) -> None:
        now = datetime.now().replace(microsecond=0)
        for days, axes, options, mode, dry in ((6, ["Y"], {"speed_gain_max_hz": 200.0}, "sequential", False),
                                               (2, ["X", "Y"], {}, "simultaneous", True)):
            started = now - timedelta(days=days, hours=2, minutes=13)
            self._runs.append({
                "run_id": started.strftime("%Y%m%d-%H%M%S") + "-" + "".join(axes),
                "started": started.isoformat(), "finished": (started + timedelta(minutes=4, seconds=38)).isoformat(),
                "status": "", "axes": axes, "mode": mode, "dry_run": dry,
                "speed_ceiling_hz": _limits(options)["speed_cap"],
                "request": {"axes": axes, "mode": mode, "dry_run": dry, "options": dict(options)},
                "summary": {}, "machine": self._setup.name, "interface": "sim://a6x4",
                "_seed": days, "events": [], "measurements": [],
            })
        for run in self._runs:
            self._materialise_seed(run)

    def _materialise_seed(self, run: Dict[str, Any]) -> None:
        """Replay the tune plan instantly to fill a historical run."""
        req = TuneRequest(**run["request"])
        saved_params = copy.deepcopy(self._params)
        saved_axes = self._axes
        saved_rng = self._rng
        self._rng = np.random.default_rng(100 + int(run["_seed"]))
        self._axes = {a.name: _Axis(a, 0.0) for a in self._setup.axes}
        try:
            summary: Dict[str, Any] = {}
            events: List[Dict[str, Any]] = []
            t = 0.0
            for name in req.axes:
                for ev in self._axis_plan(name, req, summary):
                    ev = dict(ev, run_id=run["run_id"], t=round(t, 2))
                    if ev["type"] == "tune.measurement":
                        t += 9.5
                    events.append(ev)
            sts = [summary[n]["status"] for n in req.axes]
            status = "dry_run" if req.dry_run else ("improved" if "improved" in sts else
                                                    "margin_limited" if "margin_limited" in sts else "no_change")
            events.append({"type": "tune.finished", "run_id": run["run_id"], "status": status, "summary": summary, "t": t})
            run.update(status=status, summary=summary, events=events,
                       measurements=[e for e in events if e["type"] == "tune.measurement"])
        finally:
            self._params = saved_params
            self._axes = saved_axes
            self._rng = saved_rng
            run["_seed"] = None

    # -- ticker ------------------------------------------------------------

    def _switch_inputs(self, ax: _Axis) -> List[bool]:
        """Physical end stops: just outside the default travel window."""
        s = ax.setup
        rel = ax.pos - ax.origin if ax.armed else 0.0
        di = list(ax.forced_di)
        for li in s.limit_inputs:
            if not 0 <= li.bit < len(di):
                continue
            hit = False
            if li.side in ("neg", "both") and rel <= -(s.travel_neg - 0.5) and s.travel_neg > 0.5:
                hit = True
            if li.side in ("pos", "both") and rel >= (s.travel_pos - 0.5) and s.travel_pos > 0.5:
                hit = True
            if hit:
                di[li.bit] = li.active_high
        return di

    def _step(self, dt: float) -> List[Event]:
        events: List[Event] = []
        stop_reason = ""
        now = time.monotonic()
        with self._lock:
            if not self._connected:
                return events
            for ax in self._axes.values():
                s = ax.setup
                prev = ax.pos
                if ax.stroke_until > now and ax.armed:
                    t0, stroke, period = ax.stroke
                    phase = ((now - t0) / period) % 1.0
                    ax.pos = ax.origin + stroke * 0.5 * (1 - math.cos(2 * math.pi * phase * 2))
                    ax.cmd = ax.pos
                    ax.busy = True
                elif ax.target is not None and ax.hold_until and now > ax.hold_until:
                    ax.target = None  # held jog: lease ran out
                    ax.hold_until = 0.0
                    ax.busy = False
                elif ax.target is not None:
                    d = ax.target - ax.pos
                    step = ax.speed * dt
                    if abs(d) <= step:
                        ax.pos = ax.target
                        ax.target = None
                        ax.busy = False
                    else:
                        ax.pos += math.copysign(step, d)
                    ax.cmd = ax.pos
                elif ax.busy:
                    ax.busy = False
                    if ax.armed and ax.stroke_until:
                        ax.pos = ax.origin
                        ax.cmd = ax.pos
                    ax.stroke_until = 0.0
                ax.vel = (ax.pos - prev) / dt
                ax.di = self._switch_inputs(ax)
                new = {"neg": False, "pos": False}
                for li in s.limit_inputs:
                    if 0 <= li.bit < len(ax.di) and ax.di[li.bit] == li.active_high:
                        if li.side in ("neg", "both"):
                            new["neg"] = True
                        if li.side in ("pos", "both"):
                            new["pos"] = True
                for side in ("neg", "pos"):
                    if new[side] != ax.limits[side]:
                        events.append({"type": "limit", "axis": s.name, "side": side, "active": new[side], "t": self._now()})
                        if new[side] and ax.armed and not self._stop_latched and not stop_reason:
                            stop_reason = f"limit {s.name} {side}"
                ax.limits = new
        if stop_reason:
            for ev in events:
                self._emit(ev)
            self._latch_stop(stop_reason)
            return []
        return events

    def _scope(self) -> Optional[Event]:
        with self._lock:
            if not self._connected or not self._axes:
                return None
            n, dt = 20, 0.005
            axes = {}
            for ax in self._axes.values():
                s = ax.setup
                k = 1.0 if s.unit == "mm" else 5.0
                base_t = (12.0 if s.vertical else 0.0) if ax.armed else 0.0
                moving = 1.0 if ax.busy else 0.0
                ferr = self._rng.normal(0, 0.00009 * k, n) * (1.0 if ax.armed else 0.0) \
                    + moving * 0.004 * k * ax.vel / max(s.max_vel, 1e-6)
                tq = base_t + self._rng.normal(0, 0.3, n) * (1.0 if ax.armed else 0.0) \
                    + moving * 7.0 * math.copysign(1.0, ax.vel or 1.0)
                vel = np.full(n, ax.vel) + self._rng.normal(0, 0.002, n) * (1.0 if ax.armed else 0.0)
                # commanded position from the session origin, filled in between states from the velocity
                cmd = (ax.cmd - (ax.origin if ax.armed else 0.0)) - ax.vel * dt * np.arange(n - 1, -1, -1)
                axes[s.name] = {
                    "cmd": [round(float(x), 5) for x in cmd],
                    "pos": [round(float(x), 6) for x in cmd - ferr],  # following error = command - actual
                    "ferr": [round(float(x), 6) for x in ferr],
                    "torque_pct": [round(float(x), 2) for x in tq],
                    "vel": [round(float(x), 4) for x in vel],
                }
            return {"type": "scope", "t0": round(self._now() - n * dt, 3), "dt": dt, "axes": axes}

    def _loop(self) -> None:
        i = 0
        nxt = time.monotonic()
        while not self._closed:
            nxt += self._tick
            delay = nxt - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            else:
                nxt = time.monotonic()
            try:
                for ev in self._step(self._tick):
                    self._emit(ev)
                self._emit(self.status())
                i += 1
                if i % 2 == 0:
                    sc = self._scope()
                    if sc:
                        self._emit(sc)
            except Exception:  # pragma: no cover - keep the demo alive
                pass
