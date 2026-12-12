"""Tuning IO for a ganged axis: one axis, two drives (a gantry).

The real-time core runs the pair (bus/rt.py ``set_gang``): the second drive
follows every move of the first, one enable switches both, and the core stops
the bus when the two sides drift apart by more than the racking limit.

This wraps :class:`StandaloneTuneIO` so the engine sees one axis:

- every gain write goes to both drives and is read back from both; any
  difference between the two afterwards (a write that failed on one side, a
  change made behind the tuner's back) stops the step with an error,
- the 0x6065 window is relaxed and restored on both,
- a measurement is scored on the worse of the two sides, and carries the
  racking peak and RMS during the move (``meta["racking_peak"]``),
- the slow travel check runs with the racking limit halved.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..contracts import Capture, Follower
from .tracking import rest_torque_noise
from .io import (
    PRE_S,
    POST_S,
    ReenableError,
    StandaloneTuneIO,
    TuneIOError,
    axis_snapshot,
    wait_play,
)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def _rest_hiss(capture: Capture, slave: int, torque_pct: np.ndarray, fs_hz: float) -> float:
    """The tuner's rest measure (high-frequency torque noise at standstill).
    A slow drift, such as holding against gravity, is not counted."""
    cmd = capture.cmd.get(slave) if capture.cmd else None
    cmd = np.zeros(torque_pct.size) if cmd is None or len(cmd) != torque_pct.size else np.asarray(cmd, dtype=float)
    noise = rest_torque_noise(cmd, torque_pct, fs_hz)
    if noise is None:  # too short to judge: sample-to-sample spread
        d = np.diff(torque_pct)
        return float(np.std(d) / np.sqrt(2.0)) if d.size else 0.0
    return noise


class GangTuneIO(StandaloneTuneIO):
    name = "gang"

    def __init__(self, *args: Any, follower: Follower, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.follower = follower
        self.fslave = int(follower.slave)
        # The follower's counts in the leader's count direction.
        self.fsign = 1.0 if int(follower.direction) >= 0 else -1.0
        self.racking_limit = float(self.axis.racking_limit)

    # -- parameters -----------------------------------------------------------

    def _raw(self, key: str, value: float) -> int:
        return int(self.profile.param_by_key[key].to_raw(float(value), self.cpu))

    def read_follower_params(self) -> Tuple[Dict[str, float], Dict[str, str]]:
        by_key, failed_keys = self.profile.read_params(
            self.bus, self.fslave, self.cpu, keys=list(self._roles.values())
        )
        values = {role: by_key[key] for role, key in self._roles.items() if key in by_key}
        failed = {role: failed_keys[key] for role, key in self._roles.items() if key in failed_keys}
        return values, failed

    def check_sides_match(self, intended: Optional[Dict[str, float]] = None,
                          follower_intended: Optional[Dict[str, float]] = None) -> None:
        """Raise TuneIOError when the two drives hold different tuning values.

        With ``follower_intended`` (equalising), each side is checked against
        what was written to it instead, and the sides are not compared.
        """
        keys = list(dict.fromkeys(
            list(self._roles.values()) + list(intended or {}) + list(follower_intended or {})
        ))
        lead, lf = self.profile.read_params(self.bus, self.slave, self.cpu, keys=keys)
        foll, ff = self.profile.read_params(self.bus, self.fslave, self.cpu, keys=keys)
        bad: List[str] = []
        for key in keys:
            if key in lf or key in ff:
                bad.append(f"{key} unreadable ({lf.get(key) or ff.get(key)})")
                continue
            if key not in lead or key not in foll:
                continue
            if follower_intended is not None:
                if intended and key in intended and self._raw(key, lead[key]) != self._raw(key, intended[key]):
                    bad.append(f"{key} on drive {self.slave} is {lead[key]:g}, wrote {intended[key]:g}")
                if key in follower_intended and self._raw(key, foll[key]) != self._raw(key, follower_intended[key]):
                    bad.append(f"{key} on drive {self.fslave} is {foll[key]:g}, wrote {follower_intended[key]:g}")
            elif self._raw(key, lead[key]) != self._raw(key, foll[key]):
                bad.append(f"{key} is {lead[key]:g} on drive {self.slave} but {foll[key]:g} on drive {self.fslave}")
        if bad:
            raise TuneIOError(
                f"ganged axis {self.axis.name}: the two drives do not hold the same gains: "
                + "; ".join(bad)
            )

    def write_profile_params(
        self, by_key: Dict[str, float], follower_by_key: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """Write to both drives (the same values unless ``follower_by_key``),
        cycling the pair's enable when the drive needs it, then read both back."""
        fvalues = dict(by_key) if follower_by_key is None else dict(follower_by_key)
        _, snap = axis_snapshot(self.bus, self.slave)
        _, fsnap = axis_snapshot(self.bus, self.fslave)
        live = bool(self._opt("live_writes", False))
        enabled = snap.enabled or fsnap.enabled
        cycle = enabled and not live and (
            self.profile.needs_disable(by_key) or self.profile.needs_disable(fvalues)
        )
        before = (float(snap.pos_counts), float(fsnap.pos_counts))
        if cycle:
            if snap.busy or fsnap.busy:
                raise TuneIOError(f"axis {self.axis.name} is moving: cannot write parameters")
            self.bus.disable(self.slave)  # switches both off
            time.sleep(self.disable_settle_s)
        # A write that raises leaves the pair off: the sides may now differ.
        # That holds for a live write too: switch the pair off before raising.
        try:
            result = self.profile.write_params(self.bus, self.slave, by_key, self.cpu)
            fresult = self.profile.write_params(self.bus, self.fslave, fvalues, self.cpu)
        except Exception:
            self._switch_off_after_half_write(enabled and not cycle)
            raise
        merged = {
            "written": [k for k in result["written"] if k in fresult["written"]],
            "failed": list(result["failed"])
            + [(k, f"drive {self.fslave}: {e}") for k, e in fresult["failed"]],
            "skipped": list(result.get("skipped") or []),
        }
        # Both sides must hold the same values before the pair moves again.
        try:
            self.check_sides_match(by_key if follower_by_key is not None else None, follower_by_key)
        except Exception:
            self._switch_off_after_half_write(enabled and not cycle)
            raise
        if cycle:
            try:
                self.bus.enable(self.slave)  # switches both on
            except Exception as exc:  # noqa: BLE001
                raise ReenableError(
                    f"parameters were written ({', '.join(merged['written']) or 'none'}) but "
                    f"axis {self.axis.name} could not be re-enabled: {exc}",
                    merged,
                ) from exc
            try:
                self._wait_settled()
            except TuneIOError as exc:
                raise ReenableError(str(exc), merged) from exc
            _, after = axis_snapshot(self.bus, self.slave)
            _, fafter = axis_snapshot(self.bus, self.fslave)
            moved = max(
                abs(float(after.pos_counts) - before[0]),
                abs(float(fafter.pos_counts) - before[1]),
            ) / self.cpu
            if moved > self.max_disable_drift:
                raise ReenableError(
                    f"axis {self.axis.name} moved {moved:.3f} {self.unit} while it was "
                    "disabled for a parameter write. Parameters were written.",
                    merged,
                )
        merged["cycled_enable"] = cycle
        return merged

    def _switch_off_after_half_write(self, still_on: bool) -> None:
        """The two sides may now hold different gains: never leave them enabled."""
        if not still_on:
            return
        try:
            self.bus.disable(self.slave)  # switches both off
        except Exception:  # noqa: BLE001  the original error is the one to report
            pass

    def equalise(self, values: Dict[str, float]) -> Dict[str, Any]:
        """Write ``values`` (role -> value) to both drives."""
        by_key = {self._roles[r]: v for r, v in values.items() if r in self._roles}
        return self.write_profile_params(by_key)

    def _wait_settled(self) -> None:
        super()._wait_settled()
        _, fsnap = axis_snapshot(self.bus, self.fslave)
        if not fsnap.enabled or fsnap.fault:
            raise TuneIOError(
                f"axis {self.axis.name}: drive {self.fslave} (second drive) did not come back on"
            )

    # -- 0x6065 window --------------------------------------------------------

    def relax_ferr_window(self, window: float) -> Tuple[float, float]:
        prior, target = super().relax_ferr_window(window)
        marker = self._marker_path()
        if marker and os.path.exists(marker):
            with open(marker, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            data["followers"] = [self.fslave]
            with open(marker, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        return prior, target

    # -- state ----------------------------------------------------------------

    def machine_ready(self) -> Tuple[bool, str]:
        ok, why = super().machine_ready()
        if not ok:
            return ok, why
        try:
            _, fsnap = axis_snapshot(self.bus, self.fslave)
        except Exception as exc:  # noqa: BLE001
            return False, f"second drive {self.fslave}: {exc}"
        if fsnap.fault:
            return False, f"second drive {self.fslave} of axis {self.axis.name} is in fault ({fsnap.last_error})"
        if not fsnap.enabled:
            return False, f"second drive {self.fslave} of axis {self.axis.name} is not enabled"
        return True, "ok"

    def end_session(self) -> None:
        try:
            super().end_session()
        finally:
            self.bus.set_ferr_trip(self.fslave, float(self.axis.ferr_trip) * self.cpu)

    # -- motion ---------------------------------------------------------------

    def arm_measure(self, abort_ferr: float) -> None:
        super().arm_measure(abort_ferr)
        self.bus.set_ferr_trip(self.fslave, abs(abort_ferr) * self.cpu)

    def tripped(self, capture: Capture, abort_ferr: float) -> Optional[float]:
        first = super().tripped(capture, abort_ferr)
        if first is not None or self.fslave not in capture.ferr:
            return first
        ferr = np.asarray(capture.ferr[self.fslave], dtype=float)
        over = np.nonzero(np.abs(ferr) / self.cpu >= abs(abort_ferr) * 0.999)[0]
        if over.size == 0:
            return None
        return float(ferr[over[0]] * self.sign * self.fsign / self.cpu)

    def _play_blocking(self, trajectories, cancel=None) -> Capture:
        handle = self.bus.play(
            trajectories, pre_s=PRE_S, post_s=POST_S, capture_slaves=[self.slave, self.fslave]
        )
        return wait_play(handle, cancel, self.dt() * max(a.size for a in trajectories.values()))

    def racking(self, capture: Capture, n_window: Optional[int] = None) -> Optional[np.ndarray]:
        """Change of the gap between the two sides during the capture, axis units."""
        if self.fslave not in capture.pos or self.slave not in capture.pos:
            return None
        sl = slice(None, n_window)
        pa = np.asarray(capture.pos[self.slave], dtype=float)[sl]
        pb = np.asarray(capture.pos[self.fslave], dtype=float)[sl]
        if pa.size == 0 or pa.size != pb.size:
            return None
        r = (pa - pa[0]) - self.fsign * (pb - pb[0])
        return r * (self.sign / self.cpu)

    def extract(self, capture: Capture, abort_ferr: float, n_window: Optional[int] = None,
                cancelled: bool = False) -> Tuple[np.ndarray, Dict[str, Any]]:
        samples, meta = super().extract(capture, abort_ferr, n_window, cancelled)
        if samples.size == 0 or self.fslave not in capture.ferr:
            return samples, meta
        sl = slice(None, n_window)
        fs_ = np.asarray(capture.ferr[self.fslave], dtype=float)[sl] * (self.sign * self.fsign / self.cpu)
        lead_tq = np.asarray(meta.get("torque_pct"), dtype=float)
        foll_tq = None
        if self.fslave in capture.torque:
            foll_tq = self.sign * self.fsign * np.asarray(
                self.profile.torque_pct(np.asarray(capture.torque[self.fslave], dtype=float)[sl])
            )
        if fs_.size == samples.size and _rms(fs_) > _rms(samples):
            samples = fs_
            if foll_tq is not None:
                meta["torque_pct"] = foll_tq
            meta["worse_side"] = self.fslave
        else:
            meta["worse_side"] = self.slave
        # Rest noise: judge the louder side, whichever side gives the score.
        pos_cmd, fs = meta.get("pos_cmd"), float(meta.get("fs_hz") or 0.0)
        if pos_cmd is not None:
            noise = {self.slave: rest_torque_noise(pos_cmd, lead_tq, fs)}
            if foll_tq is not None:
                noise[self.fslave] = rest_torque_noise(pos_cmd, foll_tq, fs)
            known = {k: v for k, v in noise.items() if v is not None}
            if known:
                side = max(known, key=lambda k: known[k])
                meta["rest_noise_pct"] = known[side]
                meta["rest_noise_side"] = side
        rack = self.racking(capture, n_window)
        if rack is not None and rack.size:
            meta["racking_peak"] = float(np.max(np.abs(rack)))
            meta["racking_rms"] = _rms(rack)
        if not meta.get("machine_fault"):
            _, fsnap = axis_snapshot(self.bus, self.fslave)
            if fsnap.fault or not fsnap.enabled:
                meta["machine_fault"] = True
                meta["machine_state"] = (
                    f"second drive {self.fslave}: "
                    + (f"fault ({fsnap.last_error})" if fsnap.fault else "dropped out of enable")
                )
        return samples, meta

    def sweep(self, signed_stroke: float, feed: float, ferr_limit: float, cancel=None) -> Dict[str, Any]:
        """The slow travel check with the racking limit halved and the
        tight following-error stop on both drives."""
        cpu_limit = self.racking_limit * self.cpu
        set_limit = getattr(self.bus, "set_racking_limit", None)
        if set_limit is not None:
            set_limit(self.slave, cpu_limit / 2.0)
        self.bus.set_ferr_trip(self.fslave, abs(ferr_limit) * self.cpu)
        try:
            return super().sweep(signed_stroke, feed, ferr_limit, cancel)
        finally:
            try:
                self.bus.set_ferr_trip(self.fslave, float(self.axis.ferr_trip) * self.cpu)
            except Exception:  # noqa: BLE001
                pass
            if set_limit is not None:
                # Refused while moving: wait for the pair to stop.
                deadline = time.monotonic() + 5.0
                while True:
                    try:
                        set_limit(self.slave, cpu_limit)
                        break
                    except Exception:  # noqa: BLE001
                        if time.monotonic() >= deadline:
                            # Refused while a racking stop is latched. The
                            # halved limit is the safer side; Clear Stop puts
                            # the setup value back. Do not hide the first error.
                            break
                        time.sleep(0.02)

    def rest_from_capture(self, capture: Capture) -> Dict[str, Any]:
        lead = super().rest_from_capture(capture)
        if self.fslave not in capture.torque:
            return lead
        tq = self.sign * self.fsign * np.asarray(
            self.profile.torque_pct(np.asarray(capture.torque[self.fslave], dtype=float))
        )
        t0 = np.asarray(lead["torque_pct"], dtype=float)
        if tq.size and _rest_hiss(capture, self.slave, tq, lead["fs_hz"]) > (
            _rest_hiss(capture, self.slave, t0, lead["fs_hz"]) if t0.size else 0.0
        ):
            return {
                "ferr": np.asarray(capture.ferr[self.fslave], dtype=float) * (self.sign * self.fsign / self.cpu),
                "torque_pct": tq,
                "fs_hz": lead["fs_hz"],
            }
        return lead

    def capture_rest(self, seconds: float) -> Optional[Dict[str, Any]]:
        capture = self.bus.capture(max(seconds, 0.2), [self.slave, self.fslave])
        return self.rest_from_capture(capture)
