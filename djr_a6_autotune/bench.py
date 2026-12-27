"""Engine against engine on simulated machines, with nothing to set up.

    python3 -m djr_a6_autotune.bench                          # every engine, every plant
    python3 -m djr_a6_autotune.bench ladder ladder_critical_integral
    python3 -m djr_a6_autotune.bench --plants factory,soft-mount --out bench.json

Each tuning engine is run on each simulated machine ("plant") from exactly
the same starting point: a fresh simulated drive, the same plant, the same
starting gains. Then every result is judged the same way, by a judge that is
not any of the engines:

    in-sample   the move the engines tuned on (same stroke and speed)
    held-out    a short positioning move the engines never saw: a quarter of
                the stroke at the same speed limit, so it is mostly
                acceleration and settling
    at rest     torque noise with the axis standing still (hiss, buzz)
    margin      the speed gain is raised x1.25, x1.5, x2 until the axis
                rings: how far the tune sits from the edge
    heavier     the load inertia is doubled (a heavy vise, a part, a wrong
                inertia ratio) and the in-sample move is played again

A tune that wins in-sample but loses held-out learned the test move, not the
machine. A tune that wins both but has little margin or rings when the load
doubles is living on the edge. That is the point of the extra columns.

This needs the C core's built-in simulator (``core/build.sh``). The
simulator is a model: a result here is a hypothesis to try on the machine
with the Compare screen's head to head, not a proof (docs/ENGINES.md).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .contracts import AxisSetup, PdoEntry, SlaveConfig
from .drives import a6ec
from .engine import SPEED_CEILING_HZ, OneClickTuner, StandaloneTuneIO, config_for_axis
from .engine.algorithms import available, factory_for

JUDGE_REPEATS = 3
MARGIN_STEPS = (1.25, 1.5, 2.0)
HELD_OUT_STROKE = 0.25


@dataclass
class Plant:
    """One simulated machine: plant knobs of the C simulator and the gains
    the drive starts with."""

    name: str
    about: str
    sim: Dict[str, float] = field(default_factory=dict)  # rd_sim_set_param names
    drive: Dict[str, float] = field(default_factory=dict)  # profile parameter keys
    vertical: bool = False


PLANTS: List[Plant] = [
    Plant("factory", "A6 straight from the box: speed feedforward off, factory gains"),
    Plant(
        "tuned-before",
        "A drive someone has already tuned by hand: inertia ratio set to the load, speed "
        "feedforward 100 %, 37.5 Hz, Kp 60, integral 10 ms",
        drive={"inertia_ratio_pct": 160.0, "speed_ff_source": 1, "speed_ff_pct": 100.0,
               "speed_gain_hz": 37.5, "pos_gain_rad_s": 60.0, "integral_ms": 10.0},
    ),
    Plant("heavy", "Load inertia 6 x the motor's (a big table or a heavy vise)",
          sim={"load_ratio": 6.0}),
    Plant("light", "Load inertia 0.3 x the motor's (a light axis, direct drive)",
          sim={"load_ratio": 0.3}),
    Plant("soft-mount", "Mechanical resonance at 180 Hz, inside the loop's reach: the notch case",
          sim={"resonance_hz": 180.0, "zeta": 0.02}),
    Plant("sticky", "High friction: stiff ways or a tight gib (5 % Coulomb, 3 x the viscous drag)",
          sim={"coulomb": 0.05, "viscous": 1.8e-4}),
    Plant(
        "wrong-inertia",
        "The drive's inertia ratio C00.06 says 300 % but the load is 1 x: every gain in Hz is "
        "really a third of what it says (the open question on the mill's Y)",
        sim={"load_ratio": 1.0},
        drive={"inertia_ratio_pct": 300.0},
    ),
    Plant("vertical", "Gravity-loaded axis (a Z) with a holding brake: 15 % holding torque",
          sim={"gravity": 0.15, "brake": 1.0}, vertical=True),
]


# The drive's own following-error window (0x6065), as on the Lemontart mill.
DRIVE_FERR_WINDOW = 0.5
# Command travel per 20 ms below which the core's stall detector does not
# judge the axis; the same value the app sets when an axis is armed.
STALL_MIN_MOVE = 0.005
# The simulated motor's datasheet: the C core's sim gives the bare motor
# 25 000 rad/s^2 at 100 % torque (acc_rated), so 1 N m over 4e-5 kg m^2.
SIM_MOTOR = {"motor_rated_torque_nm": 1.0, "motor_rotor_inertia_kgm2": 4.0e-5}


def _slave_config(axis: AxisSetup) -> SlaveConfig:
    return SlaveConfig(
        position=0, rx_pdos=list(a6ec.PROFILE.rx_pdos), tx_pdos=list(a6ec.PROFILE.tx_pdos),
        max_step_counts=1.25 * axis.max_vel * axis.counts_per_unit * 1e-3 + 2,
        ferr_trip_counts=axis.ferr_trip * axis.counts_per_unit,
    )


def _axis(plant: Plant) -> AxisSetup:
    if plant.vertical:
        return AxisSetup(name="X", slave=0, travel_neg=2.0, travel_pos=20.0, vertical=True)
    return AxisSetup(name="X", slave=0)


class _Machine:
    """A fresh simulated drive with the plant applied and the drive enabled."""

    def __init__(self, plant: Plant) -> None:
        from .bus import rt  # noqa: PLC0415 - needs the C core

        self.plant = plant
        self.axis = _axis(plant)
        self.bus = rt.RtBus(sim_fast=True, rt_priority=0, lock_memory=False)
        ax = self.axis
        cpu = ax.counts_per_unit
        self.bus.open("sim://a6x1", [_slave_config(ax)], cycle_us=1000)
        for name, value in plant.sim.items():
            self.bus.sim_set_param(0, name, float(value))
        drive = {"following_error": DRIVE_FERR_WINDOW, **plant.drive}
        res = a6ec.PROFILE.write_params(self.bus, 0, drive, cpu)
        if res["failed"]:
            raise RuntimeError(f"plant {plant.name}: could not set {res['failed']}")
        self.bus.enable(0)
        self.origin = next(a.cmd_counts for a in self.bus.snapshot().axes if a.position == 0)
        # What the app sets when an axis is armed (service.arm).
        self.bus.set_soft_limits(0, self.origin - ax.travel_neg * cpu, self.origin + ax.travel_pos * cpu)
        self.bus.set_ferr_trip(0, ax.ferr_trip * cpu)
        self.bus.set_stop_decel(0, ax.max_accel * cpu)
        self.bus.set_stall(0, max(16.0, STALL_MIN_MOVE * cpu))

    def io(self, cfg: Any) -> StandaloneTuneIO:
        return StandaloneTuneIO(
            self.bus, self.axis, a6ec.PROFILE, self.origin, cfg,
            backup_fn=lambda label, notes: label, disable_settle_s=0.0,
        )

    def close(self) -> None:
        self.bus.close()


class Judge:
    """Scores gain sets on one machine, the same way for every engine.

    It uses the default gain-ladder scoring (peak + 2 x RMS, the resonance
    gate, tracking metrics), with the test speed fixed once from the plant's
    starting gains so that every engine is judged on the same moves.
    """

    def __init__(self, machine: _Machine) -> None:
        self.m = machine
        cfg, _ = config_for_axis(machine.axis, True, {"settle_hold_s": 0.0})
        self.cfg = cfg
        self.io = machine.io(cfg)
        self.engine = OneClickTuner(cfg, self.io)
        self.engine._preflight()
        self.engine._read_baseline()
        self.engine._limit_feed_for_lag()  # same lowered speed for everyone on this plant
        self.spec = cfg.stimulus
        self.held_out = replace(self.spec, stroke=self.spec.stroke * HELD_OUT_STROKE)

    def _move(self, spec: Any, label: str) -> Dict[str, Any]:
        samples, meta = self.io.run_stimulus(
            spec, math.copysign(spec.stroke, self.engine.signed_stroke),
            self.engine.abort_ferr, threading.Event(),
        )
        m = self.engine.score_external(label, samples, meta)
        if meta.get("aborted"):
            self._recover(meta)
        tr = m.tracking
        return {
            "score": m.score, "rms": m.rms, "peak": m.peak, "stable": not m.unstable,
            "why": m.unstable_why, "torque_peak_pct": m.torque_peak_pct,
            "overshoot": tr.overshoot if tr else None,
            "move_rms": tr.move_rms if tr else None,
        }

    def _recover(self, meta: Dict[str, Any]) -> None:
        snap = self.m.bus.snapshot()
        if snap.stop_latched:
            self.m.bus.clear_stop()
        axis = next(a for a in snap.axes if a.position == 0)
        if not axis.enabled:
            try:
                self.m.bus.fault_reset(0)
            except Exception:  # noqa: BLE001
                pass
            self.m.bus.enable(0)

    def moves(self, spec: Any, label: str, repeats: int = JUDGE_REPEATS) -> Dict[str, Any]:
        self._move(spec, label + "_warmup")
        runs = [self._move(spec, f"{label}_{i}") for i in range(repeats)]
        out: Dict[str, Any] = {"stable": all(r["stable"] for r in runs),
                               "why": next((r["why"] for r in runs if r["why"]), "")}
        for key in ("score", "rms", "peak", "overshoot", "move_rms", "torque_peak_pct"):
            vals = [r[key] for r in runs if r[key] is not None]
            out[key] = float(np.mean(vals)) if vals else None
        scores = [r["score"] for r in runs]
        out["spread"] = (max(scores) - min(scores)) / 2.0 if len(scores) > 1 else 0.0
        return out

    def rest(self) -> Dict[str, float]:
        rest = self.io.capture_rest(1.0) or {}
        tq = np.asarray(rest.get("torque_pct", []), dtype=float)
        fe = np.asarray(rest.get("ferr", []), dtype=float)
        return {
            "torque_rms_pct": float(np.std(tq)) if tq.size else float("nan"),
            "ferr_rms": float(np.sqrt(np.mean(fe**2))) if fe.size else float("nan"),
        }

    def margin(self) -> Dict[str, Any]:
        """Raise the speed gain step by step until a move rings."""
        values, _ = self.io.read_params()
        base = values["speed_gain_hz"]
        rang_at = None
        try:
            for k in MARGIN_STEPS:
                self.io.write_params({"speed_gain_hz": min(base * k, 2000.0)})
                r = self._move(self.spec, f"margin_x{k:g}")
                if not r["stable"]:
                    rang_at = k
                    break
        finally:
            self.io.write_params({"speed_gain_hz": base})
            self._move(self.spec, "margin_settle")
        db = 20.0 * math.log10(rang_at) if rang_at else None
        return {"rang_at": rang_at, "db": db,
                "text": f"rings at x{rang_at:g} ({db:.1f} dB)" if rang_at
                else f"quiet up to x{MARGIN_STEPS[-1]:g}"}

    def heavier(self) -> Dict[str, Any]:
        base = self.m.bus.sim_get_param(0, "load_ratio")
        try:
            self.m.bus.sim_set_param(0, "load_ratio", base * 2.0)
            return self.moves(self.spec, "heavier", repeats=1)
        finally:
            self.m.bus.sim_set_param(0, "load_ratio", base)


GAIN_KEYS = ("speed_gain_hz", "pos_gain_rad_s", "integral_ms", "speed_ff_pct", "notch_freq_hz", "inertia_ratio_pct")


def run_one(plant: Plant, algorithm: str, ceiling_hz: float = SPEED_CEILING_HZ,
            probes: bool = True) -> Dict[str, Any]:
    """Tune one plant with one engine, then judge the result."""
    machine = _Machine(plant)
    try:
        judge = Judge(machine)
        cfg, _ = config_for_axis(machine.axis, False,
                                 {"settle_hold_s": 0.0, "speed_gain_max_hz": float(ceiling_hz), **SIM_MOTOR})
        engine = factory_for(algorithm, bench=True)(cfg, machine.io(cfg))
        t0 = time.monotonic()
        result = engine.run()
        row: Dict[str, Any] = {
            "plant": plant.name, "algorithm": algorithm, "speed_ceiling_hz": float(ceiling_hz),
            "status": result.status, "reason": result.reason,
            "moves": result.measurements, "seconds": round(time.monotonic() - t0, 1),
            "claimed_pct": result.improvement_pct,
            "gains": {k: result.final_values.get(k) for k in GAIN_KEYS},
            "start": {k: result.baseline_values.get(k) for k in GAIN_KEYS},
        }
        row["in_sample"] = judge.moves(judge.spec, "judge")
        row["held_out"] = judge.moves(judge.held_out, "held_out")
        if probes:
            row["rest"] = judge.rest()
            row["heavier"] = judge.heavier()
            row["margin"] = judge.margin()
        return row
    finally:
        machine.close()


def winner(rows: List[Dict[str, Any]], key: str) -> Tuple[Optional[str], str]:
    """Best stable score on a judge, and whether it beats the scatter."""
    ok = [r for r in rows if r[key]["stable"] and r[key]["score"] is not None]
    if not ok:
        return None, "none stable"
    ok.sort(key=lambda r: r[key]["score"])
    if len(ok) == 1:
        return ok[0]["algorithm"], "only stable one"
    a, b = ok[0], ok[1]
    gap = b[key]["score"] - a[key]["score"]
    pct = 100.0 * gap / b[key]["score"] if b[key]["score"] else 0.0
    clear = gap > a[key]["spread"] + b[key]["spread"] and pct >= 3.0
    return a["algorithm"], (f"{pct:.0f} % lower score" if clear else "no clear winner")


def run_bench(algorithms: Sequence[str], plants: Sequence[Plant], ceiling_hz: float = SPEED_CEILING_HZ,
              probes: bool = True, log=print) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for plant in plants:
        for algo in algorithms:
            log(f"  {plant.name:<14} {algo} ...")
            try:
                rows.append(run_one(plant, algo, ceiling_hz, probes))
            except Exception as exc:  # noqa: BLE001 - one bad pairing must not end the bench
                rows.append({"plant": plant.name, "algorithm": algo, "error": f"{type(exc).__name__}: {exc}"})
    verdicts = []
    for plant in plants:
        mine = [r for r in rows if r["plant"] == plant.name and "error" not in r]
        if not mine:
            continue
        w_in, why_in = winner(mine, "in_sample")
        w_out, why_out = winner(mine, "held_out")
        verdicts.append({"plant": plant.name, "in_sample": w_in, "in_sample_why": why_in,
                         "held_out": w_out, "held_out_why": why_out})
    return {"speed_ceiling_hz": float(ceiling_hz), "algorithms": list(algorithms),
            "plants": [{"name": p.name, "about": p.about} for p in plants],
            "rows": rows, "verdicts": verdicts}


def _f(v: Any, digits: int = 1, scale: float = 1.0) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    return f"{v * scale:.{digits}f}"


def to_markdown(report: Dict[str, Any]) -> str:
    """The report as Markdown tables, one per plant. Errors in µm."""
    lines: List[str] = []
    about = {p["name"]: p["about"] for p in report["plants"]}
    verdicts = {v["plant"]: v for v in report["verdicts"]}
    for plant in [p["name"] for p in report["plants"]]:
        mine = [r for r in report["rows"] if r["plant"] == plant]
        lines += [f"### {plant}", "", about[plant], ""]
        lines.append("| Engine | Tune | Speed Hz | Kp | Ti ms | Speed FF % | Notch | C00.06 % | "
                     "Score µm | Held-out µm | Overshoot µm | Rest torque % | Margin | Load x2 |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in mine:
            if "error" in r:
                err = r["error"].split(" - ")[0].split(". ")[0][:160]
                lines.append(f"| {r['algorithm']} | stopped: {err} |" + " |" * 12)
                continue
            g = r["gains"]
            notch = g.get("notch_freq_hz")
            ins, out = r["in_sample"], r["held_out"]
            lines.append(
                f"| {r['algorithm']} | {r['status']}, {r['moves']} moves "
                f"| {_f(g.get('speed_gain_hz'))} | {_f(g.get('pos_gain_rad_s'))} "
                f"| {_f(g.get('integral_ms'), 2)} | {_f(g.get('speed_ff_pct'), 0)} "
                f"| {'off' if notch is None or notch >= 7999 else _f(notch, 0)} "
                f"| {_f(g.get('inertia_ratio_pct'), 0)} "
                f"| {_f(ins['score'], 1, 1000)}{'' if ins['stable'] else ' RINGS'} "
                f"| {_f(out['score'], 1, 1000)}{'' if out['stable'] else ' RINGS'} "
                f"| {_f(ins['overshoot'], 1, 1000)} "
                f"| {_f(r.get('rest', {}).get('torque_rms_pct'), 2)} "
                f"| {r.get('margin', {}).get('text', '-')} "
                f"| {_f(r['heavier']['score'], 1, 1000) + ('' if r['heavier']['stable'] else ' RINGS') if 'heavier' in r else '-'} |"
            )
        v = verdicts.get(plant)
        if v:
            lines += ["", f"In-sample: **{v['in_sample']}** ({v['in_sample_why']}). "
                      f"Held-out: **{v['held_out']}** ({v['held_out_why']})."]
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    known = [a["id"] for a in available(bench=True)]
    ap = argparse.ArgumentParser(prog="python3 -m djr_a6_autotune.bench", description=__doc__.split("\n\n")[0])
    ap.add_argument("algorithms", nargs="*", help=f"engines to run (default: all). Known: {', '.join(known)}")
    ap.add_argument("--plants", default="", help="comma-separated plant names (default: all). "
                    + ", ".join(p.name for p in PLANTS))
    ap.add_argument("--ceiling", type=float, default=SPEED_CEILING_HZ,
                    help=f"speed gain ceiling, Hz (default {SPEED_CEILING_HZ:g})")
    ap.add_argument("--no-probes", action="store_true", help="skip rest, margin and heavier-load probes")
    ap.add_argument("--out", default="", help="write the full report as JSON here")
    ap.add_argument("--list", action="store_true", help="list engines and plants, then exit")
    args = ap.parse_args(argv)
    if args.list:
        for a in available(bench=True):
            print(f"engine  {a['id']:<26} {a['name']}")
        for p in PLANTS:
            print(f"plant   {p.name:<26} {p.about}")
        return 0
    algos = args.algorithms or known
    bad = [a for a in algos if a not in known]
    if bad:
        print(f"unknown engine(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    names = [n for n in args.plants.split(",") if n] or [p.name for p in PLANTS]
    by_name = {p.name: p for p in PLANTS}
    if any(n not in by_name for n in names):
        print(f"unknown plant(s): {', '.join(n for n in names if n not in by_name)}", file=sys.stderr)
        return 2
    try:
        from .bus import rt  # noqa: PLC0415

        rt.find_library()
    except Exception as exc:  # noqa: BLE001
        print(f"the bench needs the C core's simulator: {exc} (run core/build.sh)", file=sys.stderr)
        return 2
    print(f"{len(algos)} engines x {len(names)} plants, speed gain ceiling {args.ceiling:g} Hz", file=sys.stderr)
    report = run_bench(algos, [by_name[n] for n in names], args.ceiling, not args.no_probes,
                       log=lambda s: print(s, file=sys.stderr))
    print(to_markdown(report))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1, default=float)
    return 0


if __name__ == "__main__":
    sys.exit(main())
