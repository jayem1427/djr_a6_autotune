"""Proposals: a re-tune or a restore that an assistant asks for over MCP and
the person at the machine starts, or does not.

A proposal is a record in this server's memory. Making one moves nothing and
writes nothing. ``accept`` is the only way it does anything; its route needs
the session token and ``at_machine: true``, which the MCP server cannot give
(server/app.py).

* One pending proposal at a time. It never changes once made.
* It expires after ``TTL_S``.
* It is void when the gains on the drive, the setup or the marks it came from
  have changed, or a stop has latched since it was made.
* A re-tune can only tighten: its limits start from the marks on the parent
  run (feedback.py) and may only go lower, and the same checks run again at
  Start as for a re-tune from the page.
"""

from __future__ import annotations

import json
import logging
import math
import secrets
import threading
import time
from dataclasses import asdict
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from ..runlog import line
from ..contracts import TuneRequest
from ..feedback import LADDERS, ran_with

log = logging.getLogger("djr_a6_autotune.server")

TTL_S = 600.0
KEEP = 50  # resolved proposals remembered, so their outcome can be read back
# Everything a proposal may limit. Lower is tighter for each.
LIMITS = {opt: (name, unit) for opt, name, unit in LADDERS.values()}
LIMITS.update(
    rest_noise_max_ratio=("Torque noise at rest", "x the baseline"),
    rest_noise_floor_pct=("Torque noise floor", "%"),
    rest_noise_max_pct=("Torque noise at rest", "%"),
)


class ProposalDesk:
    def __init__(
        self,
        service: Any,
        emit: Callable[[Dict[str, Any]], None],
        check: Callable[[TuneRequest], None],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._service = service
        self._emit = emit
        self._check = check
        self._clock = clock
        self._lock = threading.RLock()
        self._all: Dict[str, Dict[str, Any]] = {}
        self._stops = 0
        self._unsubscribe = service.subscribe(self._on_event)

    def close(self) -> None:
        self._unsubscribe()

    def _on_event(self, event: Dict[str, Any]) -> None:
        if isinstance(event, dict) and event.get("type") == "stop":
            self._stops += 1  # no lock and no drive here: the stop path must not wait

    # -- what the pages and the MCP server see -------------------------------

    @staticmethod
    def _view(p: Dict[str, Any], now: float) -> Dict[str, Any]:
        out = {k: v for k, v in p.items() if not k.startswith("_")}
        if p["status"] == "pending":
            out["expires_in_s"] = max(0, round(p["_until"] - now))
        return out

    def _resolve(self, p: Dict[str, Any], status: str, reason: str = "") -> None:
        p["status"], p["reason"] = status, reason
        self._say(line("proposal", p["id"], status, reason))
        self._emit({"type": "proposal", "id": p["id"], "status": status})

    def _say(self, message: str) -> None:
        log.info(message)
        self._emit({"type": "log", "level": "info", "message": message, "t": 0})

    def _sweep(self, p: Dict[str, Any]) -> None:
        """Close a pending proposal that is out of date. Reads no drive."""
        if p["status"] != "pending":
            return
        if self._clock() >= p["_until"]:
            self._resolve(p, "expired", f"not started within {TTL_S / 60:.0f} min")
        elif p["_stops"] != self._stops:
            self._resolve(p, "expired", "a stop latched since it was made")
        elif p["_setup"] != self._setup_key():
            self._resolve(p, "expired", "the setup changed since it was made")

    def _pending(self) -> Optional[Dict[str, Any]]:
        for p in self._all.values():
            self._sweep(p)
            if p["status"] in ("pending", "starting"):
                return p
        return None

    def pending(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            p = self._pending()
            return self._view(p, self._clock()) if p else None

    def _find(self, pid: str) -> Dict[str, Any]:
        p = self._all.get(pid)
        if p is None:
            raise KeyError(f"no proposal {pid}")
        self._sweep(p)
        return p

    def get(self, pid: str) -> Dict[str, Any]:
        with self._lock:
            return self._view(self._find(pid), self._clock())

    # -- making one ------------------------------------------------------------

    def create(self, body: Dict[str, Any], source: str = "mcp") -> Dict[str, Any]:
        """A proposal from the CLI or MCP (``source``), pending on the Tune screen."""
        source = source if source in ("cli", "mcp") else "mcp"
        kind = body.get("kind")
        axis = body.get("axis")
        if kind not in ("retune", "restore"):
            raise ValueError("kind must be retune or restore")
        if not isinstance(axis, str) or not axis:
            raise ValueError("axis is required")
        allowed = {"retune": {"kind", "axis", "run_id", "limits"}, "restore": {"kind", "axis", "backup_id"}}[kind]
        extra = sorted(set(body) - allowed)
        if extra:
            raise ValueError(f"a proposal cannot set {', '.join(extra)}")
        with self._lock:
            if self._pending() is not None:
                raise RuntimeError("a proposal is already pending: it must be started, refused or expire first")
            self._ready()
            if isinstance(self._service.status().get("apply"), dict):
                # Accepting would be refused until then: not offered at all.
                raise RuntimeError("a finished run waits for Apply changes in the app: answer that first")
            stops, setup = self._stops, self._setup_key()
            made = self._retune(axis, body, source) if kind == "retune" else self._restore(axis, body)
            p = {
                "id": secrets.token_hex(6), "kind": kind, "axis": axis, "source": source,
                "made": datetime.now().isoformat(timespec="seconds"), "status": "pending", "reason": "",
                "new_run_id": None, **made,
                "_until": self._clock() + TTL_S, "_stops": stops, "_setup": setup,
                "_gains": self._gains(axis),
            }
            self._all[p["id"]] = p
            for old in list(self._all)[:-KEEP]:
                del self._all[old]
            self._say(line("proposal", p["id"], "pending", f"{kind} {axis}", f"from {source.upper()}"))
            self._emit({"type": "proposal", "id": p["id"], "status": "pending"})
            return self._view(p, self._clock())

    def _ready(self) -> None:
        st = self._service.status()
        if not st.get("connected"):
            raise RuntimeError("not connected")
        if (st.get("bus") or {}).get("stop_latched"):
            raise RuntimeError("a stop is latched")
        if (st.get("tune") or {}).get("running"):
            raise RuntimeError("a run is in progress")

    def _setup_key(self) -> str:
        return json.dumps(asdict(self._service.get_setup()), sort_keys=True, default=str)

    def _gains(self, axis: str) -> Dict[str, Any]:
        return dict(self._service.read_params(axis)["params"])

    def _axis_setup(self, axis: str) -> Any:
        for a in self._service.get_setup().axes:
            if a.name == axis:
                return a
        raise KeyError(f"unknown axis {axis}")

    def _retune(self, axis: str, body: Dict[str, Any], source: str = "mcp") -> Dict[str, Any]:
        run_id = body.get("run_id")
        if not isinstance(run_id, str) or not run_id:
            raise ValueError("run_id is required")
        found = self._service.feedback_limits(run_id, axis)
        if not found.get("usable"):
            raise ValueError("no marked step of this run gives a limit: mark the step that rang first")
        options: Dict[str, float] = {k: float(v) for k, v in found["options"].items()}
        ran = ran_with(self._service.get_run(run_id))  # what the run itself allowed
        reasons = [{**r, "value": options.get(r["option"], r["value"])} for r in found["reasons"]]
        limits = body.get("limits") or {}
        if not isinstance(limits, dict):
            raise ValueError("limits must be an object of limit name to number")
        for key, value in limits.items():
            if key not in LIMITS:
                raise ValueError(f"{key} is not a limit a proposal can set (only {', '.join(LIMITS)})")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{key} must be a positive number")
            if key in options and value > options[key] + 1e-9:
                raise ValueError(f"{key} = {value:g} is looser than the marks allow ({options[key]:g})")
            own = ran.get(key)
            if isinstance(own, (int, float)) and not isinstance(own, bool) and own > 0 and value > own + 1e-9:
                raise ValueError(f"{key} = {value:g} is looser than the run allowed ({own:g})")
            if key in options and value >= options[key] - 1e-9:
                continue
            options[key] = float(value)
            name, unit = LIMITS[key]
            reasons = [r for r in reasons if r["option"] != key]
            reasons.append({"option": key, "value": float(value), "step": None,
                            "text": f"{name} max {value:.4g} {unit}, from the {source.upper()} request"})
        req = TuneRequest(axes=[axis], options=dict(options), parent_run=run_id, proposed_by=source)
        self._checked(req)
        a = self._axis_setup(axis)
        return {
            "run_id": run_id,
            "limits": {
                "run_id": run_id, "axis": axis, "speed_ceiling_hz": found.get("speed_ceiling_hz"), "options": options, "reasons": reasons,
                "notes": list(found.get("notes") or []), "warnings": list(found.get("warnings") or []),
                "preview": found.get("preview"), "step": found.get("step"), "usable": True,
            },
            "moves": {
                "unit": a.unit, "stroke": a.stimulus.get("stroke"), "feed": a.stimulus.get("feed"),
                "cycles": a.stimulus.get("cycles"), "travel": [-a.travel_neg, a.travel_pos],
            },
            "writes": "New gains within these limits. Backup saved before the first write.",
            "_marks": found["options"],
        }

    def _checked(self, req: TuneRequest) -> None:
        self._check(req)
        deep = getattr(self._service, "check_retune", None)
        if deep is not None:  # the real service also compares with the parent run's own options
            deep(TuneRequest(**{**asdict(req), "options": dict(req.options)}))

    def _restore(self, axis: str, body: Dict[str, Any]) -> Dict[str, Any]:
        backup_id = body.get("backup_id")
        if not isinstance(backup_id, str) or not backup_id:
            raise ValueError("backup_id is required")
        if self._axis_setup(axis).followers:
            raise ValueError(f"axis {axis} has two drives: restore it in the app")
        changes = self._service.preview_gains(axis, backup_id)
        if not changes:
            raise ValueError("the drive already holds these values")
        label = next((b.get("label", "") for b in self._service.list_backups(axis) if b["id"] == backup_id), "")
        return {"backup_id": backup_id, "label": label, "changes": changes}

    # -- the person's answer ---------------------------------------------------

    def refuse(self, pid: str) -> Dict[str, Any]:
        with self._lock:
            p = self._find(pid)
            if p["status"] == "pending":
                self._resolve(p, "refused")
            return self._view(p, self._clock())

    def accept(self, pid: str) -> Dict[str, Any]:
        """Start it. The caller has checked the token and the at-the-machine flag."""
        with self._lock:
            p = self._find(pid)
            if p["status"] == "pending":
                stale = self._stale(p)
                if stale:
                    self._resolve(p, "expired", stale)
            if p["status"] != "pending":
                raise RuntimeError(f"this proposal is {p['status']}" + (f": {p['reason']}" if p["reason"] else ""))
            p["status"] = "starting"
        try:
            self._ready()
            if p["kind"] == "retune":
                req = TuneRequest(axes=[p["axis"]], options=dict(p["limits"]["options"]),
                                  parent_run=p["run_id"], proposed_by=p["source"])
                self._checked(req)
                new_run = self._service.start_tune(req)
            else:
                self._service.restore_backup(p["axis"], p["backup_id"])
                new_run = None
        except BaseException as exc:
            with self._lock:
                if p["kind"] == "retune":
                    p["status"] = "pending"  # refused by the service: nothing started
                else:  # a restore can fail half way: never offer the same one again
                    self._resolve(p, "expired", f"restore failed: {exc}")
            raise
        with self._lock:
            p["new_run_id"] = new_run
            self._resolve(p, "accepted")
            return self._view(p, self._clock())

    def _stale(self, p: Dict[str, Any]) -> str:
        if self._gains(p["axis"]) != p["_gains"]:
            return "the gains on the drive changed since it was made"
        if p["kind"] == "restore":
            # The person read these values. If the backup file changed since
            # (the drive did not: checked above), they would write others.
            try:
                now = self._service.preview_gains(p["axis"], p["backup_id"])
            except Exception as exc:  # noqa: BLE001 - gone or unreadable: not what was read
                return f"the backup cannot be read now: {exc.__class__.__name__}"
            if now != p["changes"]:
                return "the backup changed since it was made"
        if p["kind"] == "retune" and self._service.feedback_limits(p["run_id"], p["axis"])["options"] != p["_marks"]:
            return "the marks changed since it was made"
        return ""
