# DJR A6 Autotune architecture

DJR A6 Autotune is a standalone servo tuning app for EtherCAT CiA402 drives. It is its
own EtherCAT master: no LinuxCNC, no IgH master, no HAL. It scans the bus,
identifies the drives, lets you say which drive is which axis (scale, travel,
direction, limit inputs), then runs the Lemontart one-click tuning engine on one
axis at a time or on several axes at once. It can also just watch the end-stop
inputs.

First drive family: StepperOnline A6-EC. Everything drive-specific sits behind a
drive profile so other CiA402 drives can be added later.

## Why the PC generates the motion

Tuning needs the drive in cyclic synchronous position (CSP, 0x6060 = 8) with
the host feeding a new target every cycle, exactly like LinuxCNC does. The
drive's own profile-position mode does not work for this on the A6-EC. So the
host needs a real-time cyclic loop. That loop lives in a small C library (the
"core") built on SOEM. Python never sits in the 1 ms loop: it uploads whole
trajectories (one target per cycle) and reads back lossless captures.

Linux with PREEMPT_RT is the target. Windows builds (SOEM + Npcap) work but are
not real time: use a longer cycle (2-4 ms) and expect more jitter; the UI shows
measured jitter so the user can judge.

## Layers and ownership

```
djr_a6_autotune/
  core/                 C11 real-time core (CMake). SOEM via FetchContent.
    include/djr_a6_autotune_rt.h   flat C ABI used by ctypes
    src/                    master, cyclic thread, cia402, playback, safety, capture
    src/sim/                simulated A6-like drives (same object dictionary keys)
    tests/                  C tests, run against sim://
  djr_a6_autotune/             Python package
    contracts.py        shared dataclasses + Protocols (read this first)
    bus/rt.py           ctypes binding -> MotionBus (RtBus)
    bus/fake.py         pure-Python MotionBus for unit tests (engine layer)
    drives/             drive profiles: registry, generic CiA402, A6-EC
    engine/             tuning engine (ported from probe_basic/python/a6_auto_tune.py,
                        resonance_analysis.py, tune_trial.py), trajectory generator,
                        simultaneous coordinator, journal
    service.py          implements contracts.Service on top of a MotionBus
    linuxcnc_import.py  reads a LinuxCNC INI (+ HAL + ethercat-conf.xml) into MachineSetup
    server/             aiohttp app: REST + one WebSocket, serves web/dist
    cli.py              `djr_a6_autotune` command (server + opens UI), local commands, `tune --sim` headless (simulator only)
    cli_client.py       commands for the running app (status, runs, marks, propose, stop): docs/CLI.md
    client.py           the one client and route list the CLI and MCP share
  web/                  UI source (TypeScript, Vite). Built output -> djr_a6_autotune/server/static/
  docs/                 user docs (install, first run, safety, adding a drive)
  tests/                pytest
```

## Units and coordinates

* MotionBus: counts, counts/s, raw 0x6077 torque (0.1 % rated).
* Service and above: axis units (mm or deg), % rated torque.
* No homing. When an axis is **armed**, its current position becomes the
  session origin. Travel limits are `origin - travel_neg ... origin + travel_pos`
  and are pushed to the core as soft limits in counts. Every move is checked in
  Python *and* in the core.

## Safety model (non-negotiable)

These come from real incidents on the Lemontart mill (see ../CLAUDE.md).

1. The core refuses a trajectory whose first sample is more than 1 count from
   the current command, whose per-cycle step exceeds max_step_counts, or any
   sample of which is outside the soft limits. Checked before the first cycle.
2. During playback the core checks every cycle: WKC, drive fault bit, limit
   inputs, soft limits, host following-error trip. Any trip: stop playback with
   a controlled decel ramp (bounded by the axis accel), hold position, latch
   `stop_reason`. New motion is refused until `clear_stop()`.
3. Host heartbeat: if Python stops calling `heartbeat()` for 500 ms while any
   drive is enabled, the core stops and disables.
4. Comms loss: the drives' own watchdog handles it; the core marks the bus not
   OK and latches a stop.
5. Limit inputs: in a setup and on the pages `neg` and `pos` are the ends of the
   axis. The core takes them as its drive's counts, so the service turns them
   round on a drive that runs reversed (`drive_limit_inputs`) and turns the
   core's answer back (`axis_ends`). A limit input on side `neg` blocks motion toward negative
   while active, `pos` likewise, `both` blocks all motion except a move that
   leaves the switch at creep speed via explicit `jog`.
6. Gains are never written as startup SDOs. Every write is preceded by a backup
   of the full parameter set to the session folder. The A6-EC stores every SDO
   write in EEPROM, so "undo" = restore a backup.
7. DC: SYNC0 every cycle, shift 300 us (half the cycle below 500 us), master follows the reference clock
   (the slave's clock is the reference; the host adjusts its loop to it).
   Never drive the slave clocks from the host clock: on the Lemontart mill that
   made the machine vibrate on enable.
8. The tuning engine's own guards stay: torque guard from 0x6072, following
   error abort at 0.8 x 0x6065, relaxed 0x6065 restored in `finally`.
9. A ganged axis (two drives, see below) is one axis everywhere: one enable
   switches both, a drive that drops out switches its partner off, the
   second drive can never be enabled or moved on its own, and the core stops
   the bus when the two sides drift apart by more than `racking_limit`. Both
   drives always hold the same gains; a difference found after a write stops
   the step.
10. A drive fault latches a stop only while something is on or moving (or was,
    in the last 2 s). A fault on a drive that is off is an alarm, not a stop: it
    cannot be enabled until reset, and the status shows its code (issue #12).

## Simulator

`sim://a6x4` (and `sim://a6xN`) opens N simulated A6-EC drives inside the C
core: the same cyclic thread, state machine, safety checks and capture, with a
plant model (two-mass, velocity PI + position P loop driven by the C00/C01 gain
objects, torque filter, notches, a resonance) instead of SOEM. The simulator is
how the whole stack is tested in CI and how someone without hardware tries the
app. It honours SDO reads/writes of the A6 gain objects so tuning changes the
response.

## HTTP API (server/)

JSON everywhere. Errors: HTTP 4xx/5xx with `{"error": "message"}`.

| Method | Path | Body / result |
|---|---|---|
| GET | /api/interfaces | `[NetInterface]` |
| POST | /api/scan | `{interface}` -> `[SlaveInfo + profile_id + profile_name]` |
| POST | /api/connect | A whole `MachineSetup`, or `{interface}` alone (the saved setup on that port), or no body (the saved setup). Any other partial body is refused and nothing is saved |
| POST | /api/disconnect | |
| GET | /api/status | state event payload |
| GET | /api/bus | who holds the EtherCAT port on a PC that also runs LinuxCNC: `{supported, relevant, installed, holder: linuxcnc/master/free/app, setup_hint}` |
| POST | /api/bus/take, /api/bus/give | stop / start LinuxCNC's EtherCAT master through the handover helper (docs/PERMISSIONS.md). `take` is refused while LinuxCNC runs |
| GET/PUT | /api/setup | `MachineSetup` (GET takes `?interface=`, the setup saved for it; PUT returns `{setup, warnings}`). A limit input's `side` is an end of the axis and `side_dir` the way its drive ran along the axis (1, or -1 when reversed) when that was set: the axis' `direction`, times the second drive's for its switches. When the two do not match, the switch stops both ways, comes back as `"side": "both", "side_dir": 0`, and every PUT and connect warns until its end is set. Left out, `side_dir` is taken from the saved setup for a switch that is repeated unchanged; otherwise it counts as 1, unless the saved one is not certain or its drive ran reversed |
| POST | /api/import/linuxcnc | `{ini_path}` -> `MachineSetup` |
| POST | /api/axes/{axis}/rigidity | Step the drive's rigidity level with the drive disabled, read back what it sets, restore. See docs/RIGIDITY.md |
| GET | /api/drive_cycles | minimum cycle and sync types of every slave (0x1C32 / 0x1C33): `[{slave, label, min_cycle_us, output_min_us, input_min_us, sync_types, input_sync_types}]`. Reads only |
| POST | /api/fast_capture | `{axis, cycle_us: 500 or 250, at_machine}` -> spectra of one test move at that cycle, then the bus is back at the normal one. Needs every axis disarmed. See docs/CORE.md "Fast capture" |
| POST | /api/compare | A/B: same test move on 2 to 4 backups, see docs/COMPARE.md (also the backup save / import / preset routes and /api/algorithms) |
| GET | /api/import/linuxcnc/configs | machine INI files found under `~/linuxcnc/configs`: `[{path, name, machine}]`, EtherCAT configs first |
| POST | /api/axes/{axis}/arm, /disarm | Arm listens to the standstill torque for 0.5 s and switches a screaming drive off again. A noisy vertical axis stays on and the answer carries `"warning"`. Refused while another axis moves |
| POST | /api/axes/{axis}/jog | `{distance, speed?, hold?, window?}`; speed in units/s, 2 when left out, capped at a quarter of the axis maximum. Bounded by the jog range (`contracts.JOG_RANGE`: 500 mm, 720 °, from the zero), not by the tuning window: the core's soft limits open to the jog range for the jog and close back on the window when it ends. `hold: true` runs toward the end of the range while `/jog/keep` renews a 0.4 s lease; `/jog/release` ramps it down |
| POST | /api/axes/{axis}/recenter | Set zero here: the present position becomes the zero, the tuning window is around it; the drive stays on |
| POST | /api/axes/{axis}/window | `{travel_neg, travel_pos}`: the tuning window each way from the zero, saved with the setup; allowed armed (the zero stays), refused while the axis moves or a run is going |
| POST | /api/stop, /api/clear_stop | Stop takes an optional `{"source": "button"\|"esc"}` from the page, for its log line only (the CLI and MCP are named by `X-DJR-Client`); a body that is not valid JSON still stops. Clear stop also resets every drive in alarm that is off, and answers 409 "Stop cleared. Drive N ..." when one stays in alarm |
| POST | /api/reset_faults | The "Reset alarm" button: reset every drive in alarm that is off. 409 names a drive that stays in alarm or comes straight back. Refused during a tuning run, head to head, readout, jog or move |
| GET | /api/axes/{axis}/params | `{params: {key: value}, schema: [{key, label, unit, min, max, group, writable, help}]}` |
| PUT | /api/axes/{axis}/params | `{values}` -> `{params, backup_id}` |
| GET | /api/axes/{axis}/backups | `[{id, created, label}]` |
| POST | /api/axes/{axis}/backups/{id}/restore | |
| POST | /api/tune | `TuneRequest` (with optional `parent_run`) -> `{run_id}`. `mode` is `sequential`, `simultaneous` or `interpolation` (two axes together, measure only, below) |
| GET | /api/contour/plan?axes=X,Y | the two-axes-together plan for two armed or unarmed linear axes, moves nothing: `{axes, unit, stroke, radius, feed, feed_factors, box: {axis: [lo, hi]}, notes, duration_s, moves, scored_moves}`. `box` is relative to where each axis sits now. 400 unless exactly two axes |
| POST | /api/tune/cancel | |
| GET | /api/runs, /api/runs/{id} | run summaries / full journal |
| GET, POST | /api/runs/{id}/feedback | marks on a run's steps; POST `{axis, step, kind, severity?, note?}` -> `{marks}`. Changes only the run's `feedback.json` |
| DELETE | /api/runs/{id}/feedback/{axis}/{step} | remove a mark -> `{marks}` |
| GET | /api/runs/{id}/feedback/limits?axis= | engine options the marks give, with reasons and a preview (docs/ALGORITHM.md "Feedback from the user"). Reads only |
| GET | /api/axes/{axis}/preview?backup= or ?run=&step= | `{changes: [{key, label, unit, old, new}]}`: what writing a backup, or a step's gains, would change. Reads only |
| GET, POST | /api/proposals | the pending proposal, or null / make one: `{kind: "retune", axis, run_id, limits?}` or `{kind: "restore", axis, backup_id}`. Moves and writes nothing (docs/MCP.md) |
| GET | /api/proposals/{id} | one proposal with its `status` |
| POST | /api/proposals/{id}/accept, /refuse | the person's answer. `accept` needs `at_machine: true` and starts the run or the restore from what the server holds, after checking it is not out of date |
| POST | /api/test_move | `{axes}` -> measurement (as in tune.measurement) |
| WS | /ws | server -> client events below; client -> server `{"type": "ping"}` |
| GET | /api/pair | `{pairing: "open" or "locked", header}`. Never the code or the token |
| POST | /api/pair | `{code}` -> `{token, header}`: the pairing code printed in the terminal for the session token. 5 wrong codes lock pairing until the app restarts |

### Who may call a write route

The server makes a random session token when it starts (`secrets.token_urlsafe(32)`,
new on every start). It never serves it over HTTP (since 2027-01-01; before, the
page carried it in a meta tag and `GET /api/session` returned it, so any program
on the PC could read it with one request). The app's own window gets it from
Python through pywebview's bridge (`window_bridge()`, `js_api`). A browser gets it
from `POST /api/pair` with the 8-character pairing code that `serve` prints to its
terminal (never to the log or an event); five wrong codes switch pairing off until
the app restarts. Every request under `/api/` that is not GET, HEAD or OPTIONS must
carry it in the `X-DJR-Token` header. The server compares it in constant time
(`hmac.compare_digest`) and answers a missing or wrong one with 403 and a plain
message. Nothing moves and nothing is written.

The token guards against another web page in the browser, a stale script, and a
program or assistant on this PC that tries the API: it cannot read the token over
HTTP. Limits: see docs/PERMISSIONS.md ("Who can move the machine").

A short allow-list (`TOKEN_FREE` in `server/app.py`) needs no token, each for a stated
reason. `tests/server/test_session_token.py` enumerates every non-GET route and fails
if one is neither protected nor on this list.

| Route | Why no token |
|---|---|
| POST /api/stop | stops motion and switches the drives off. Stopping must always work |
| POST /api/tune/cancel | stops a run |
| POST /api/runs/{id}/feedback | adds a mark to a run record. Writes only the run's `feedback.json`; nothing reaches a drive or the bus |
| DELETE /api/runs/{id}/feedback/{axis}/{step} | removes such a mark |
| POST /api/proposals | adds a proposal for the person at the machine to read. Accepting it needs the token and `at_machine` |

A mark on the run in progress is different: it lowers a gain (docs/ALGORITHM.md,
"Marks during a run"). There a request without the token is refused with 409.

A request with `X-DJR-Client: mcp` may only reach the routes in `MCP_ROUTES`,
even if it carries the token. `djr_a6_autotune/mcp_server.py` always sends it.

A mark does feed a later re-tune, but that re-tune is `POST /api/tune`, which needs
the token, the at-the-machine flag and passes the tighten check below. The Origin
check still applies to these routes.

**At the machine.** `POST /api/tune`, `/api/compare`, `/api/head_to_head`,
`/api/fast_capture`, `/api/test_move` and `/api/proposals/{id}/accept` also need `"at_machine": true` in the body (exactly `true`: `1` or
`"true"` are refused). Without it the answer is 400 and nothing moves. The UI sends
it from the "I am at the machine" tick on Tune and Compare. Jog's single test move
is one click by design (docs/UI.md, "Starting motion"), so the Jog screen sends it
from that click.

**A re-tune only tightens.** When a `TuneRequest` has `parent_run`, the server
checks the limits the marks set (`speed_gain_max_hz`, `pos_gain_max_rad_s`,
`speed_ff_filter_max_hz`, `rest_noise_max_ratio`, `rest_noise_floor_pct`). Each must
be a positive number (0 would switch a cap or the rest-noise gate off), and the
rest-noise ratio and floor may not be above the defaults. A looser one gets 400.
The service checks again for every caller (`_check_retune_tightens`): each
limit may not be above what the parent run allowed (the defaults, the old
profile a run before 2026-12-27 names, and its own options).

**Options.** Every key in `options` must be a `OneClickConfig` field (plus
`no_ff` and `algorithm`), of the field's type, finite and inside
`engine/config.OPTION_BOUNDS`. Anything else is a 400 before anything moves.

**A window that goes away.** Each page names itself on its WebSocket and in
its jog requests.

- **Jog.** It stops when the socket of the window that asked for it closes: a
  controlled ramp, the drive stays on, nothing latches. A network that drops
  without closing is found by the ping within about 8 s. A jog from a window
  with no open socket is refused (409). A script that sends no `window` is not
  tied to one.
- **Tuning run, compare, head to head.** Keeps going. It is bounded by its own
  travel window and stop checks, and Stop works from any window. The log gets
  one line when the last window disconnects.
- **The app's own window** (pywebview, not a browser tab). Closing it quits
  the app: a run is cancelled and restored, and the bus is closed.

**Host and frames.** Bound to loopback, the server answers only loopback
`Host` names. Bound to one address, that address and this PC's names. Bound to
`0.0.0.0` it does not start without `--allowed-host`. The page and its assets
carry `X-Frame-Options: DENY` and `frame-ancestors 'none'`.

## Events (WebSocket, also Service.subscribe)

```jsonc
{"type": "state", "t": 12.3, "connected": true, "sim": true, "interface": "sim://a6x4",
 "bus": {"in_op": true, "cycle_us": 1000, "wkc_ok": true, "jitter_us_max": 18.2,
         "jitter_us_rms": 3.1, "stop_latched": false, "stop_reason": ""},
 "axes": [{"name": "X", "slave": 0, "armed": true, "enabled": true, "fault": false,
           "pos": 1.2345, "origin": 0.0, "cmd": 1.2345, "vel": 0.0, "torque_pct": 3.2,
           "ferr": 0.0004, "di": [false, true, false, false, false],
           "limits": {"neg": false, "pos": false}, "travel": [-10, 10], "busy": false,
           "error": "", "gang": null}],
 // gang, on a ganged axis: {"slave": 1, "direction": 1, "enabled": true, "fault": false,
 //   "error": "", "racking": 0.0012, "racking_peak": 0.004, "racking_limit": 0.2}
 "alarms": [{"slave": 0, "label": "axis X", "age_s": 1.2, "stop": false, "active": true, "read": true,
             "code": 34560, "code_hex": "0x8700", "vendor_code": 3089, "vendor_code_hex": "0x0C11",
             "name": "EtherCAT sync lost", "hint": "..."}],
 // drives in fault for 0.5 s or more (or the one behind a latched stop): djr_a6_autotune/alarms.py
 "tune": {"running": false, "run_id": "", "phase": "", "axis": ""},
 "fast_capture": null}  // {"axis", "cycle_us"} while one runs; "connected" drops twice during it
{"type": "fast_capture.progress", "axis": "X", "message": "test move", "step": 4, "of": 5}  // of 0: ended
// ~20 Hz

{"type": "scope", "t0": 12.3, "dt": 0.001, "axes": {"X": {"ferr": [...], "torque_pct": [...], "vel": [...], "cmd": [...], "pos": [...]}}}
// a ganged, armed axis also has "racking": [...] (axis units)
// live strip-chart data, decimated, ~10 Hz batches

{"type": "tune.started", "run_id": "...", "request": {...}, "estimate_s": 340}
{"type": "tune.progress", "run_id": "...", "axis": "X", "phase": "speed", "message": "...", "step": 3, "of": 8}
{"type": "tune.measurement", "run_id": "...", "axis": "X", "label": "speed_3", "verdict": "stable|ringing|hf|fault",
 "gains": {...}, "metrics": {"ferr_rms": ..., "ferr_peak": ..., "torque_peak_pct": ..., "ms": ..., "score": ...},
 "resonance": {"freq_hz": ..., "prominence": ...} | null,
 "trace": {"dt": 0.001, "cmd": [...], "ferr": [...], "torque_pct": [...]}, // decimated to <= 2000 points
 "spectrum": {"freq_hz": [...], "amp": [...]}}
{"type": "tune.finished", "run_id": "...", "status": "improved|margin_limited|no_change|dry_run|failed|cancelled",
 "summary": {"X": {"before": {...gains, metrics}, "after": {...}, "notes": [...]}}}
{"type": "tune.contour", "run_id": "...", "axis": "X+Y", "result": {...}}
// one per scored move of a two-axes-together run: engine/contour.measure_move's dict, trace thinned
{"type": "limit", "axis": "X", "side": "neg", "active": true, "t": 12.3}
{"type": "stop", "reason": "limit X neg", "t": 12.3}
{"type": "proposal", "id": "9f2c...", "status": "pending|accepted|refused|expired"}  // read it with GET /api/proposals
{"type": "log", "level": "info|warn|error", "message": "...", "t": 12.3}
```

## Simultaneous tuning

`mode = "simultaneous"` runs one engine per axis in lockstep: each measurement
step, every axis builds its stimulus, the coordinator plays them together in
one `play()` call, and each engine scores its own axis from the shared capture.
Axes that finish early hold position (they still get measured, so a gain
change on X that makes Y ring is visible as Y's rest/ferr metrics getting
worse; the coordinator reports cross-axis coupling when an axis that did not
change degrades by more than its noise bar). Sequential mode tunes axes one
after another with the others enabled and holding.

## Ganged axes (gantry)

A gantry with a motor at each end of the beam is one axis with two drives.
Setup fields on `AxisSetup`:

* `followers`: at most one `Follower(slave, direction, limit_inputs)`. The
  second drive, `direction` +1 when it turns the same way as the axis' own
  drive and -1 when it is mounted the other way round, and its own limit
  inputs (sides are ends of the axis, as on the axis' own drive).
* `racking_limit`: how far apart the two sides may get, in axis units
  (default 0.2 mm). Must be above 0 and at most a quarter of the travel window.

The loaders refuse a second drive that is also an axis, two gangs on one
drive, more than one second drive, and a second drive with another profile or
firmware than the first. Ganged axes need the real-time core (`bus/rt.py`):
the pure Python FakeBus refuses them.

How each part treats the pair:

* `connect` calls `set_gang(axis drive, second drive, direction, racking_limit)`.
* `arm` enables both with one call, sets soft limits on both (the second
  drive's window mirrored when it runs the other way), stop deceleration,
  stall and limit inputs on both, checks the noise of both, and records both
  origins. It refuses a pair whose two drives hold different writable tuning
  gains ("restore a backup or Undo"). A parameter write that fails on one
  drive switches the pair off (`service._gang_write_failed`). Disarm, Stop, jog and the test move go through the axis' own
  drive; the core moves the second drive with it.
* Backups hold both drives. Restore and Undo put both back.
* Tuning uses `engine/gang.GangTuneIO`: every write goes to both drives and
  both are read back; 0x6065 is relaxed and restored on both; a move is
  scored on the worse side and carries its racking peak and RMS; the slow
  travel check runs with the racking limit halved. Two drives that start with
  different gains are both given the softer set first, after a backup (the
  run's Undo goes back to it). If that write fails, both are put back from
  the backup and the run error names it. A run that keeps nothing new
  (failed, cancelled, reverted, no change) puts each drive back on its own
  starting gains.
* Compare, the engine head to head, the rigidity readout and simultaneous mode
  refuse a ganged axis for now.
* LinuxCNC import: two joints on one letter become one ganged axis, with a
  warning. Squaring the two sides stays with LinuxCNC's homing.
* Finding the pair (`gang_detect.GangDetector`): every status call feeds it
  the raw counts of each drive that is off, not armed and in no gang. Two
  drives that each moved at least 0.15 mm (1 degree; 2000 counts with no
  axis) in the last 2 s, by sizes within a factor 1.6, with increments that
  correlate at |r| >= 0.9, are listed in the status as `moved_together:
  [{slaves, direction, age_s}]` for 20 s. `direction` is the sign of r, in
  counts, as `Follower.direction` takes it. Three drives moving at once name
  no pair. It only suggests: the Machine screen offers the join, Save makes it.
* Simulator: `sim_push(slave, distance)` / `POST /api/sim/push` turns a drive
  by hand (drive off, axis units). On `sim://gantry` drives 0 and 1 move
  together.

## Circle (interpolation): measure, and match lags

`mode = "interpolation"` (Tune: **Circle**) takes exactly two armed linear
axes on different drives, neither ganged. It runs `engine/interp_run.py`
instead of a tuning engine. Without `match` it writes nothing: `dry_run` is
on. With `options.match = true` (a bool) it measures, then runs
`engine/matcher.py` on the drives and writes lower gains on the leading axis
(docs/ALGORITHM.md, "Lag matching"); `dry_run` is then off and both drives
need a gain map. Any option other than `stroke`, `feed`, `feed_factors`,
`scored_turns` and `match` is refused, as is `parent_run`. Stroke and feed must be finite and positive, `feed_factors` 1 to
6 values from 0.05 to 4, `scored_turns` a whole number from 1 to 10. The feed
cap from the gains uses the run's own fastest factor. The plan route is
refused while a run is in progress. The plan is `engine/contour.build_plan` (docs/ALGORITHM.md,
"Interpolation"), with two additions in `interp_run`:

- **Feed cap.** Without speed feedforward an axis trails its command by
  v / Kp. The top feed is lowered so neither axis trails more than half its
  following-error limit (the smaller of `ferr_trip` and 80 % of the drive's
  0x6065 window). The plan says so in `notes`.
- **Travel.** The plan's box is checked against each axis' travel window from
  where it sits now, room to stop included, before anything moves.

Then each move is one `bus.play` of both axes, the slow creep passes first.
Before each move both axes must be enabled, the stop latch clear, and both
commands within one count of the start point. Any trip, obstruction or stop
ends the run with nothing more played; nothing is retried. Cancel works
between moves and through the stop latch during one.

**Matching** (`match`). After the measure pass the matcher plays the
test-feed set (both diagonals, both circles) for two baselines and after each
write. It reads and writes through `interp_run.GainAccess`, which the service
builds on `StandaloneTuneIO` (`_match_gains`): a backup per drive before its
first write, every write logged with code and object. After each write the
moves restart from where the axis settled (an A6 gain write switches the
drive off and on). When something changed, the whole scored plan runs again
(the verify pass, `phase = "after"`). A failed or cancelled run writes the
starting gains back to both drives.

Events: `tune.started` (estimate from the plan), `tune.progress` with
`axis = "X+Y"`, phase `contour`, `match` or `verify`, one `tune.contour` per
scored move (each result carries `phase`: `before`, `match` or `after`, and a
circle carries `centre` and `radius`), and `tune.finished` with status
`dry_run` (measure), `improved` (matched), `no_change`, `failed` or
`cancelled` and `summary = {"X+Y": {status, reason, contour: contour_report,
match, after, backups}}` (the last three with `match` only). The run
folder holds `run.json` (with `plan`), `contour.json`, `events.json` and a
CSV per move (`NN_<move>.csv`: t, both commands, both positions, in axis
units from the start point). `GET /api/runs/{id}` adds
`contour: {results, report, plan, after, match}` for such a run.

## LinuxCNC

DJR A6 Autotune cannot share the network card with a running IgH master (one master
per NIC). On Linux, `connect` refuses when `/dev/EtherCAT0` exists or a
`linuxcnc`/`rtapi_app` process is running, and the UI says how to stop it.
`import_linuxcnc` reads axis/joint names, SCALE, limits, MAX_VELOCITY /
MAX_ACCELERATION, and slave order from ethercat-conf.xml, so a LinuxCNC user
can start from their config. Results can be exported back as an `ethercat`
CLI script and a summary; gains are never written into ethercat-conf.xml.
The import warns when ethercat-conf.xml itself carries gain lines, because
LinuxCNC would write them back at every start. Who owns which setting:
[docs/LINUXCNC.md](docs/LINUXCNC.md).
