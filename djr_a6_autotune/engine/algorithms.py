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
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from .tuner import OneClickTuner

DEFAULT = "ladder"

_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register(algo_id: str, name: str, summary: str, factory: Callable[..., Any]) -> None:
    _REGISTRY[algo_id] = {"id": algo_id, "name": name, "summary": summary, "factory": factory}


def available() -> List[Dict[str, str]]:
    return [{k: v[k] for k in ("id", "name", "summary")} for v in _REGISTRY.values()]


def factory_for(algo_id: str) -> Callable[..., Any]:
    try:
        return _REGISTRY[algo_id or DEFAULT]["factory"]
    except KeyError:
        known = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"unknown tuning algorithm {algo_id!r} (known: {known})") from None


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
