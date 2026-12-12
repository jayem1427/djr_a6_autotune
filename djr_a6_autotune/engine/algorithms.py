"""The tuning algorithms a run can use, by name.

An algorithm is a class with the constructor and the ``run()`` of
``OneClickTuner``: it gets the per-axis config and a ``TuneIO`` (move, read
and write gains, save a backup), reports through ``progress`` and
``on_measurement``, honours ``cancel``, and returns a ``OneClickResult``.
Everything around it stays the same whichever one runs: the safety checks,
the backup before the run, the run record, Undo, and the Compare screen,
which is where two algorithms' results are judged on the same moves.

To add one: write the class, call ``register()`` here, and it appears under
Tune > Advanced and can be asked for with ``options={"algorithm": "<id>"}``.

An engine registered with ``bench_only=True`` is a baseline for the simulator
bench (``python3 -m djr_a6_autotune.bench``) and nothing else: it is not
listed in the app and ``factory_for`` refuses it unless the bench asks.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from .tuner import OneClickTuner

DEFAULT = "ladder"

_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register(algo_id: str, name: str, summary: str, factory: Callable[..., Any],
             bench_only: bool = False) -> None:
    _REGISTRY[algo_id] = {"id": algo_id, "name": name, "summary": summary, "factory": factory,
                          "bench_only": bool(bench_only)}


def available(bench: bool = False) -> List[Dict[str, str]]:
    """Engines a run may use. ``bench=True`` adds the bench-only baselines."""
    return [{k: v[k] for k in ("id", "name", "summary")} for v in _REGISTRY.values()
            if bench or not v["bench_only"]]


def factory_for(algo_id: str, bench: bool = False) -> Callable[..., Any]:
    entry = _REGISTRY.get(algo_id or DEFAULT)
    if entry is None:
        known = ", ".join(sorted(k for k, v in _REGISTRY.items() if bench or not v["bench_only"]))
        raise ValueError(f"unknown tuning algorithm {algo_id!r} (known: {known})")
    if entry["bench_only"] and not bench:
        raise ValueError(
            f"tuning algorithm {algo_id!r} is a baseline for the simulator bench only: "
            "it cannot tune a machine (docs/ENGINES.md)"
        )
    return entry["factory"]


register(
    DEFAULT,
    "Gain ladder",
    "Brings speed feedforward up first, then raises each loop gain step by step until the "
    "axis rings and settles a margin below. Places a notch on a clear resonance.",
    OneClickTuner,
)


def _ladder_without_speed_ff(config: Any, io: Any, **kw: Any) -> OneClickTuner:
    config.speed_ff_enabled = False
    return OneClickTuner(config, io, **kw)


register(
    "ladder_no_speed_ff",
    "Gain ladder, speed feedforward left alone",
    "The gain ladder without its speed feedforward steps: the drive's speed feedforward "
    "stays exactly as it is. For judging what speed feedforward adds, on the Compare screen.",
    _ladder_without_speed_ff,
)


def _ladder_vendor_integral(config: Any, io: Any, **kw: Any) -> OneClickTuner:
    config.integral_floor_k = 4.0
    return OneClickTuner(config, io, **kw)


register(
    "ladder_vendor_integral",
    "Gain ladder, integral held to the vendor rule",
    "The gain ladder, but the speed integral time is never taken below 4 / (2 pi x speed "
    "gain), the stable-gain rule in servo vendors' manuals. Softer against load changes, "
    "more margin. See docs/ALGORITHM.md.",
    _ladder_vendor_integral,
)


def _variant(**overrides: Any) -> Callable[..., OneClickTuner]:
    """The gain ladder with some OneClickConfig fields set: one idea each."""

    def make(config: Any, io: Any, **kw: Any) -> OneClickTuner:
        for key, value in overrides.items():
            setattr(config, key, value)
        return OneClickTuner(config, io, **kw)

    make.overrides = dict(overrides)  # type: ignore[attr-defined]
    return make


register(
    "ladder_critical_integral",
    "Gain ladder, integral held to the critical limit",
    "The gain ladder, but the speed integral time never goes below 1 / (2 pi x speed gain), "
    "the limit Yaskawa says never to cross. Less strict than the stable rule; the mill's Y "
    "axis tune is past it. See docs/ALGORITHM.md.",
    _variant(integral_floor_k=1.0),
)

register(
    "ladder_notch_limit",
    "Gain ladder, notch kept 4 x above the speed gain",
    "The gain ladder, but a notch is only placed where it stays more than four times above "
    "the speed gain, Yaskawa's critical limit, and the speed gain stops there.",
    _variant(notch_speed_ratio=4.0),
)

register(
    "ladder_yaskawa_limits",
    "Gain ladder inside Yaskawa's critical limits",
    "Both of the above together: integral at or above 1 / (2 pi x speed gain), notch more "
    "than four times above the speed gain.",
    _variant(integral_floor_k=1.0, notch_speed_ratio=4.0),
)


# Ideas from dderg/serval (engine/serval.py, docs/ENGINES.md).
from .serval import make_measured_inertia, make_serval_sweep  # noqa: E402

# Bench only since 2026-12 (issue 3): on the mill serval_sweep left Y nine times
# worse than its start, and the inertia fit wrote an impossible value.
register(
    "serval_sweep",
    "serval's gain sweep",
    "From dderg/serval: speed feedforward first, factory position gain and integral, then the "
    "speed gain at 50, 65, 80 and 100 Hz; keeps the highest step whose following-error spectrum "
    "shows no peak 8 x above the 1-4 Hz level. No margin back-off.",
    make_serval_sweep,
    bench_only=True,
)

register(
    "ladder_measured_inertia",
    "Gain ladder after measuring the inertia",
    "From dderg/serval: fits the measured torque against the acceleration and sets C00.06 "
    "from it before the gain ladder, when the fit is trustworthy. Needs the motor's rated "
    "torque and rotor inertia; without them it is the plain ladder.",
    make_measured_inertia,
    bench_only=True,
)
