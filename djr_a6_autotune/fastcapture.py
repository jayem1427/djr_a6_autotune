"""Fast capture: one test move at a shorter bus cycle, to see above 500 Hz.

The bus cycle is the sample rate, so a 1 ms cycle shows nothing above 500 Hz
and folds a 750 Hz ring down to 250 Hz. ``AutotuneService.fast_capture``
reopens the bus at 500 or 250 us, plays the test move once and goes back to
the normal cycle. This module holds the parts with no bus state: reading the
drives' cycle limits, and the spectra.

Diagnosis only. The speed feedforward and the drive's interpolation see a
finer command at a shorter cycle, so gains judged there may not hold at 1 ms.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .engine.resonance import find_resonance_peaks

CYCLES_US = (500, 250)  # 250 us is the A6-EC's minimum in its manual, and the core's
REST_S = 1.0  # standstill recorded after the move
SEGMENT_S = 0.25  # spectrum segment: 4 Hz between points
PEAK_RATIO = 4.0  # a peak is named when it stands this far above the median of its band

SM_OUTPUT, SM_INPUT = 0x1C32, 0x1C33  # sync manager 2 / 3 parameters (ETG.1020)
SUB_SYNC_TYPES, SUB_MIN_CYCLE = 4, 5


def sync_types(mask: Optional[int]) -> List[str]:
    """The sync modes in 0x1C32:04 / 0x1C33:04, in words."""
    if mask is None:
        return []
    out = [name for bit, name in ((0, "free run"), (1, "SM")) if mask >> bit & 1]
    dc = mask >> 2 & 7
    return out + [name for bit, name in ((0, "DC SYNC0"), (1, "DC SYNC1"), (2, "DC subordinated")) if dc >> bit & 1]


def read_drive_cycle(bus: Any, slave: int) -> Dict[str, Any]:
    """Minimum cycle and sync types of one drive, by SDO in the caller's
    thread. A value the drive does not report (or reports as 0) is None."""

    def read(index: int, sub: int, size: int) -> Optional[int]:
        try:
            return int.from_bytes(bus.sdo_read(slave, index, sub, size), "little")
        except Exception:  # noqa: BLE001 - optional objects: absent is an answer
            return None

    limits: Dict[str, Optional[float]] = {}
    masks: Dict[str, Optional[int]] = {}
    for name, index in (("output", SM_OUTPUT), ("input", SM_INPUT)):
        ns = read(index, SUB_MIN_CYCLE, 4)
        limits[name] = ns / 1000.0 if ns else None
        masks[name] = read(index, SUB_SYNC_TYPES, 2)
    known = [v for v in limits.values() if v]
    return {
        "slave": slave,
        "min_cycle_us": max(known) if known else None,
        "output_min_us": limits["output"],
        "input_min_us": limits["input"],
        "sync_types": sync_types(masks["output"]),
        "input_sync_types": sync_types(masks["input"]),
    }


def below_minimum(drives: Sequence[Dict[str, Any]], cycle_us: int) -> List[Dict[str, Any]]:
    """The drives whose reported minimum cycle is longer than ``cycle_us``."""
    return [d for d in drives if d["min_cycle_us"] is not None and d["min_cycle_us"] > cycle_us]


def spectrum(values: Any, fs_hz: float) -> Tuple[np.ndarray, np.ndarray]:
    """Amplitude spectrum (same unit as ``values``) up to fs/2: Hann segments
    of SEGMENT_S, half overlapping, straight line removed, averaged in power.
    The first point (DC) is left out."""
    x = np.asarray(values, dtype=float)
    if x.size < 64 or not np.all(np.isfinite(x)):
        raise ValueError(f"too few samples for a spectrum ({x.size})")
    n = min(int(round(SEGMENT_S * fs_hz)), x.size)
    win = np.hanning(n)
    ramp = np.linspace(-1.0, 1.0, n)
    power = np.zeros(n // 2 + 1)
    starts = range(0, x.size - n + 1, max(1, n // 2))
    for start in starts:
        seg = x[start : start + n]
        seg = seg - seg.mean()
        seg = seg - ramp * (float(np.dot(seg, ramp)) / float(np.dot(ramp, ramp)))
        power += np.abs(np.fft.rfft(seg * win)) ** 2
    amp = np.sqrt(power / len(starts)) * 2.0 / float(np.sum(win))
    return np.fft.rfftfreq(n, 1.0 / fs_hz)[1:], amp[1:]


def moving_part(pos_cmd: Any) -> slice:
    """From the first to the last sample in which the command moves."""
    steps = np.flatnonzero(np.diff(np.asarray(pos_cmd, dtype=float)))
    return slice(int(steps[0]), int(steps[-1]) + 2) if steps.size else slice(None)


def describe(values: Any, fs_hz: float, above_hz: float) -> Dict[str, Any]:
    """Spectrum of one signal and its largest peak above ``above_hz``."""
    freqs, amp = spectrum(values, fs_hz)
    found = find_resonance_peaks(freqs, amp, min_hz=above_hz, max_peaks=1, min_prominence_ratio=PEAK_RATIO)
    return {
        "spectrum": {
            "freq_hz": [round(float(f), 2) for f in freqs],
            "amp": [float(f"{a:.4g}") for a in amp],
        },
        "peak": None if not found else {
            "freq_hz": round(found[0].freq_hz, 1),
            "amp": float(f"{found[0].magnitude:.4g}"),
            "prominence": round(found[0].prominence, 1),
        },
    }
