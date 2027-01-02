# Changelog

The format is [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The
version is set in `djr_a6_autotune/__init__.py`.

## Unreleased

Safety fixes: ways an axis could keep moving. Simulator and a simulated page only.

### Fixed

- **A held arrow key could not be let go** once another axis was touched: the
  axis ran on to the end of the jog range. The jog now ends with the key,
  whatever axis is open, and when another axis is opened; also an arrow of the
  number block when Num Lock changes meanwhile. Jog keys also work
  again after a stop took the held one away (issue #35).
- **Walking the axes list with Up / Down jogged a vertical axis** that was armed
  (issue #36). From the list, Left / Right jog, and the keyboard stays in the
  list after Arm.
- **STOP and Cancel run from a browser that is not paired** asked for the pairing
  code and sent nothing. They now go out at once. STOP is also sent while the
  page shows no connection. The other way round, a jog, Arm, Clear stop or
  anything else that reaches a drive, pressed before pairing, is not sent late,
  when the code is typed: press again (issue #37).
- **Ending the app left an axis moving** while a page was open (Ctrl+C, `kill`),
  or cut it off at speed (terminal closed; `kill` with the app's own window
  open). The machine is now stopped first, every time, no page can start it again
  meanwhile, and a second Ctrl+C no longer kills the app before a cut-off tune has
  its old gains back (issue #38).
- **A limit switch at one end of a reversed axis** did not stop it, and the axis
  could not be jogged off the switch. Also on the second drive of a gantry that
  is mounted the other way round (issue #39).
  **Check after updating:** on a reversed axis, a switch set to one end in an
  older version now stops both ways until you set its end again on Machine; a
  warning says so at every save and connect. Axes that are not reversed, and
  switches for both ends, are unchanged. The same happens when a direction is
  changed after the end was set. The direction of a second drive can only be
  changed with the bus disconnected, and joining two drives keeps the second
  one's switches that are wired to another drive.
- **STOP did not end a Compare on a vertical axis** if Clear stop was pressed
  before its next move. The same held for a tune and an engine compare, which
  could still drive back to their start point. And a STOP pressed just after a
  tune's own following error trip was cleared by the tune, which went on. A job
  that STOP ended now says so and names no winner, and a gain write under way
  cannot switch a drive back on (issue #40).

## 0.3.0rc3 (2027-01-02, pre-release)

From a review of 0.3.0rc2 on an emulated copy of the issue #31 chain.
Simulator and emulator only.

### Fixed

- **Bus layout check at connect** ([docs/IO_MODULES.md](docs/IO_MODULES.md#bus-layout-check)).
  A terminal taken out of the chain moved every drive down one position, and
  connect went ahead: Z then switched on another drive and opened the Z brake.
  Each good connect now records the bus; a different bus is refused until
  accepted on the Machine screen (**Connect with this layout**). With drive
  power outputs, the modules are compared before any output comes on.
- **Drive power after lost drives**: the drive power outputs stayed on after
  an E-stop or a pulled cable, so releasing the E-stop powered the drives
  again. They now go off once the drives have been gone 100 ms, and stay off
  until disconnect.
- Disconnect after the drives were lost took about 5 s (waiting on stale
  status words); now it does not wait for them.

## 0.3.0rc2 (2027-01-01, pre-release)

Tested on the simulator and on an EtherCAT slave emulator only. No real
Beckhoff hardware yet.

### Added

- **I/O modules on the bus** (issue #31, [docs/IO_MODULES.md](docs/IO_MODULES.md)).
  Couplers and terminals (EK1100, EL2004, EL1088, EL1904 ...) are listed in bus
  order and never offered as axes (drives are told apart by the CiA402 device
  type). The scan no longer stops at the first modules.
- **Drive power output**: drives behind a contactor switched by a module output
  are found and connected. The modules are brought up first, the output is
  switched on, the drives are added without resetting the modules, and the
  output stays on while connected. New outputs need the at-the-machine tick on
  real hardware.
- **Brake output** per axis: released only while the drive holds, closed before
  it switches off, at once on a fault or lost process data, never reopened
  under a latched stop.
- **I/O modules panel** on the Machine screen: outputs with their role and
  inputs, live; spare outputs switchable at the machine, off while a stop is
  latched. `GET /api/io`, `POST /api/io/set`.
- **I/O simulator**: `sim://a6x4?io=3&power=1`, simulator choice **I/O**.

### Changed

- C API ABI 5 (`rd_scan_powered`, `rd_io_list`, `rd_io_set`, power and brake
  options). `SlaveInfo` carries `is_drive`, `has_coe`, `device_type`,
  `out_bits`, `in_bits`.

## 0.3.0rc1 (2027-01-01, pre-release)

Tested in the simulator only (including the real `serve --sim` process).

### Added

- **Limits learned from earlier marks** (issue #11). Tune lists, per axis,
  the newest run whose "this rang" marks give usable limits ("Speed gain max
  60.13 Hz, step 11 marked"), with **Use** (runs as a re-tune of that run)
  and **Reset** (hidden until a newer run is marked). Nothing is used unless
  picked. `GET /api/learned_limits`, `POST /api/axes/{axis}/learned_limits/reset`.
- **Safe start check** (issue #6). Tune names any axis whose gains break the
  vendor's critical limits (position gain < 2π × speed gain, integral time >
  1000 / (2π × speed gain), an active notch above 4 × the speed gain, manual
  gain mode) and offers **Write factory start…**: the drive's factory loop
  gains with feedforward off, written with the drive off after a backup.
  Read-only until the key is pressed; the tuner itself is unchanged.
  `GET /api/axes/{axis}/start_check`, `POST /api/axes/{axis}/factory_start`.
- **Discard** on Apply changes? (issue #27): a plain second key, always in
  sight, that puts the gains from before the run back on every axis of it.
  The red stop band shows **Discard tune: previous gains back** while the
  question is open, and **Switch Z off (brake holds)** for a vertical axis
  that STOP left powered (issue #26).
- **Vertical axis with a brake** (issue #26): a "brake, off on STOP" tick next
  to Vertical on the Machine page (`brake` in the axis setup). Ticked, STOP
  switches that axis off like the others and the brake holds it. Unticked
  (the default), STOP leaves it powered and holding, as before.
- **History: load a run's gains** (issue #30). Per axis, **Load result** (the
  run's tuning gains) or **Load previous** (the whole parameter set from
  before the run), with a preview of what is written and a backup of the
  present gains first. Refused for a run from another kind of machine
  (simulator vs real), while not connected and during a run. Server:
  `GET /api/runs/{id}/gains`, `GET /api/runs/{id}/gains/preview?axis=&which=`,
  `POST /api/runs/{id}/gains/load {axis, which}`.
- **Engine compare follows the run** (issue #29): the panel lists each engine
  with its state (tuned / tuning with its phase / waiting), a live scope of
  the axis, and what is on the drive now. **Disarm** next to the armed tag.

- `djr_a6_autotune watch`: follows the running app live, one line per event
  (steps, log, stops, proposals), `--json` for one JSON object per line,
  `--until-run-ends` to exit when the next run finishes. Read-only.
- MCP tools `wait_for_proposal` and `wait_for_run`: return when the person at
  the machine starts or refuses a proposal, and when a run ends (with its
  result and the last 40 event lines). They time out after 50 s by default so
  the client's call limit is not hit; call again to keep waiting.
- `djr_a6_autotune mcp --config` prints the Claude Code and Claude Desktop
  setup lines with the full path; `mcp --check` says whether the SDK is found
  and the app answers; `mcp --install-sdk` installs the SDK into a venv in the
  user's own folder, for the .deb.
- History says "Source: CLI proposal" for a run started from a CLI proposal.

### Security (review of the CLI and MCP, 2027-01-01)

- **The session token is no longer served over HTTP** (jonathan's choice after
  the review). Until now `GET /` (a meta tag) and `GET /api/session` handed it
  to any program on the PC, or to any PC with `--host`: one `curl` plus
  `"at_machine": true` moved the machine. Now the app's window gets it from
  Python through pywebview's bridge, and a browser pairs once per tab with the
  code `serve` prints to its terminal (**Pair this browser**, `POST
  /api/pair`, 5 wrong codes lock pairing until restart). Until paired a
  browser reads only. `GET /api/session` is gone.

An independent review and pen test of the CLI, the MCP server and the HTTP
guard (simulator, the built .deb in Ubuntu 24.04 containers, the launcher with
real file capabilities). The CLI/MCP tools could not reach motion, arming,
jogging, writes, restores or accepting a proposal. Fixed:

- **Launcher kept its capabilities for `djr_a6_autotune -- mcp`** (critical
  for a group member on Python 3.13, e.g. Debian 13): argparse reads `--
  mcp` as `mcp`, and the launcher only dropped capabilities when the first
  word was a client command, so the MCP SDK from the user's own folder could
  run with cap_net_raw/cap_net_admin. The launcher now keeps them only for
  `serve`, `scan`, `interfaces`, `bus`, `tune` and `check` (an allow-list),
  and `cli.main()` drops them again after parsing. `test-launcher.sh` checks it.
- **A request with no token could delete or overwrite a mark made in the
  app**, loosening the next run's limits, with no log line. Marks made in the
  app are now changed only in the app; removals are logged.
- **A restore proposal did not pin the backup**: it now expires if the backup
  file changes after the person read it.
- **No proposal while Apply changes? is open** (accepting it was refused anyway).
- **Origin check ignored the scheme** (`evil://localhost:8765` passed; not
  reachable from a browser). Now only `http`/`https` and this host.
- File errors no longer show paths of this PC; run and backup ids may not
  start with a dot.

### Fixed

- **`mcp --install-sdk` never worked from the .deb**: the launcher set
  `argv[0]` to `djr_a6_autotune`, so `sys.executable` was the launcher and
  `-m venv` started the app again (the message then blamed python3-venv). The
  launcher now passes the interpreter's path and the install uses the real
  interpreter. Checked end to end in an Ubuntu 24.04 container.
- **MCP `stop` could wait behind open waits**: each `wait_for_*` held a
  worker thread for up to 600 s; with enough open, `stop` queued (13.6 s
  measured). Waits now run on the event loop and `stop` has its own thread.
- `wait_for_proposal` returned the proposal as it was when the wait began
  after a time-out, and did not notice a stop or expiry until the time-out.
- `mcp --check` said "ok" for an MCP SDK version 1 that the server cannot use.
- `--port 70000` went to port 4464 (now a usage error, exit 2); a busy app
  was called "not running" (exit 3, now 1); an error page counted as another
  program; a NaN wait became 1 s; `--limit 0` and negative steps are usage errors.

- **Putting gains back with a stop latched** (issue #27). On the mill the old
  values reached Z but the app called it "write-back failed" (the drive could
  not be switched back on under the stop) and left the question pending. Now
  the write counts, the drive stays off, and the run record says
  `discarded` (or `applied`). The error text no longer says a backup "holds
  the previous values" when it holds the tuned ones.
- **A result backup no longer stores the wide tuning window.** A run widens
  0x6065 while it tunes and saved its `_one_click` backup before narrowing it
  again, so restoring that backup left the wide window on the drive. Backups
  taken while the window is widened now store the window from before the run.
  Backups already on disk are not changed: check 0x6065 after restoring an
  older `_one_click` backup from Drive parameters.
- **Simulator backups stay out of the real machine's folder** (issue #30):
  `backups_sim` / `backups_gantry`; new backups record their machine and one
  from the other kind is refused.

### Changed

- The .deb launcher drops every capability for the commands that only talk
  to the app (the CLI client commands and `mcp`).
- The app's event stream is on the CLI/MCP route list; such a connection is a
  watcher, never counted as an open window, and gets no scope data.

## 0.2.0 (2026-12-31)

Everything that was on the `mill-test` branch, merged into `main`. The first full machine test (Lemontart
mill, 2026-12-30: X, Y, Z one at a time, Simultaneous dry runs, Circle) ran
everything up to "A simulator setup no longer reaches the real machine";
README "What has run on a real machine" lists what it covered. The changes
made after that test (issues #16 to #22, #24, #25) have run in the simulator
and the drive emulator only.

### Fixed

- **A simulator setup no longer reaches the real machine** (2026-12-30). Two
  drives joined in the gantry simulator were saved as the real machine's
  setup. The real machine (`setup.json`), the standard simulator
  (`setup_sim.json`) and the gantry simulator (`setup_gantry.json`) now each
  keep their own. `GET /api/setup?interface=` reads the one for an interface.
  A real setup that was already changed this way is not repaired: press
  **Split** and save.
- **A stop's log line says where it came from** (issue #25, 2026-12-30):
  `stop  Esc key  motion halted  drives off and disarmed`. Sources: STOP key,
  Esc key, Quit, CLI, MCP, disconnect, and "page, no source" for a page loaded
  before this change. The page sends `{"source": "button"|"esc"}` with
  `POST /api/stop`; the CLI and MCP are named by their `X-DJR-Client` header,
  so their separate "CLI  stop" line is gone. A stop asked for while not
  connected is logged too, and every `POST /api/stop` also goes to stderr
  ("stop requested: Esc key"), which outlives the page. The latched reason is
  still "user stop".
- **Tests no longer depend on the PC** (issue #24, 2026-12-30): the CLI test
  ignores an installed app on port 8765; the emulator tests look for another
  EtherCAT master in an empty pretend `/sys` and give the clock lock 20 s; a
  gang test waits for the play to reach the core instead of sleeping 0.1 s,
  and no longer compares a switched-off drive's dithering position exactly;
  the core-refuses half of the IgH test is skipped on a `--sim-only` build;
  `pytest tests/service tests/server` works in one call.

### Changed

- **Apply changes?** (issue #18, 2026-12-30). A run that writes gains no longer
  keeps them by itself. At the end it asks, with a tick per axis: ticked axes
  keep the new gains, unticked ones get the backup from before the run written
  back. The new gains are on the drives (and in their EEPROM) while the
  question is open. A new run waits for the answer. Closing the bus or quitting
  without an answer writes the old gains back; if that write fails, the run
  record and log say the new gains are still on the drive. A restore by hand
  (Restore previous gains, Drive parameters, an MCP proposal) answers it for
  that axis. Circle Match lags asks the same, per drive written. A vertical
  axis gets the brake note at this step. Server: `POST /api/tune/apply
  {run_id, keep}`, `apply` in the state and in `run.json`. CLI: `status` and
  `runs show` show it (it is answered in the app); `tune --sim --apply
  all|none|X,Y`.
- **Together is now Simultaneous** (issue #19), and each mode button has a
  small line drawing (one arrow lit / both arrows and their diagonal / a
  circle in the X/Y frame) with one line under it on what moves and what must
  be clear. The moves table says when the tool sweeps a box.
- **Jog keys on every axis at once, and Arm all** (issue #20). Each row of the
  Tune axes list has its own − / + keys (or Arm while off); one Jog mode and
  Speed choice under the list applies to every axis. The position panel keeps
  the window, the zero and the arrow keys for the selected axis.
- **Machine page warnings** (issue #21): "no limit inputs" and "vertical" are
  no longer setup warnings, and **Save and open Tune** always goes on to Tune.
  Tune says both where they matter (moves table, Apply changes?). A **Back**
  key on Tune (to Machine) and on a finished run (to the run setup).
- **Simulator** (issue #22): a big SIMULATOR ribbon with **Exit simulator**
  for as long as a simulator is open, Disconnect reads Exit simulator there,
  and the start page has one plain **Try the simulator** link under Scan for
  drives instead of two picture cards. The gantry simulator is a Standard /
  Gantry choice on the Machine page, inside the simulator.
- **Split** is on the row of a gantry axis, not only under More (2026-12-30).
- **Pages scale to the window** (2026-12-30), down to 65 %; below that they
  scroll. The top bar and STOP keep their size.
- **Take bus** is now **Connect to drives**, and **Release bus to LinuxCNC** is
  **Hand drives back to LinuxCNC** (2026-12-30).
- **One speed gain ceiling instead of three profiles** (2026-12-27).
  Conservative, Balanced and Aggressive ran the same algorithm with ten
  different numbers; only the ceilings and the rest-noise gate mattered on
  the mill. Every setting is now the old Conservative value. The one choice
  left is the speed gain ceiling (120 Hz; Tune > Advanced, `--ceiling`, or
  `options.speed_gain_max_hz`); the position gain and torque filter
  ceilings follow it. Raising it does not loosen the step size, margin or
  rest-noise gate. A tune request with `profile` is refused. Saved runs that
  name a profile still read back with its numbers
  ([docs/ALGORITHM.md](docs/ALGORITHM.md#one-setting-the-speed-gain-ceiling)).

### Added

- **Circle: following error of X and Y** (issue #17), each on its own lane,
  next to the polar plot (kept): live from the 100 Hz scope while the run
  goes, the two plotted circles' recorded traces when finished and in History.
- **Live replay of recorded runs** (issue #16, 2026-12-30): a run folder this
  app wrote on a machine plays at the speed it was recorded, through the
  normal Tune run view (Circle included), to watch next to a video of the
  machine. The replay bar under the top bar has the run, **Play run** /
  **Pause run**, a seek bar, the run clock (time since the run started,
  `mm:ss.s`) and the speed (0.25 to 4×). The event log shows the run clock
  too. Seek back rebuilds the run from its start. The recordings have no
  live scope stream, so the live traces stay empty and the run view says so.
  `python3 -m djr_a6_autotune.server.replay --run-dir PATH` plays any run
  folder (`events.json` or `events.json.gz`, plus `run.json`); without it the
  two runs filmed on 2026-12-30 are offered (`replay_data/mill_2026-12-30`,
  `events.json` gzipped and `run.json` only, 0.5 MB). Routes:
  `GET /api/replay/live`, `POST /api/replay/live/{load,play,pause,seek,speed}`,
  replay service only. Tested in the replay service only: nothing new runs
  on a machine.
- **Circle mode** (issue #10, 2026-12-26): the two-axis path check is now
  **Circle** on Tune, with **Measure** (writes nothing) or **Match lags**.
  Matching makes the leading axis as slow as the other: C01.15 FF filter,
  then C01.14 FF %, then C01.00 position gain, each kept only if the measured
  lag difference drops past its noise bar. Gains only go down; backup first;
  a failed or cancelled run writes the starting gains back; a verify pass
  gives the after picture. The run view is a ballbar-style polar plot
  (before faint, after bright, one shared scale), readouts with before →
  after, the parameters written and each step. History shows the same.
- **Command line for the running app** (issue #14, 2026-12-26): `status`,
  `runs list|show|step`, `params`, `backups`, `preview`, `marks list|add|rm`,
  `limits`, `propose retune|restore`, `proposal`, `stop`. Text by default,
  `--json` for programs; exit codes 0 / 1 refused / 2 usage / 3 app not
  running. The same powers as MCP: read, mark, propose, stop. docs/CLI.md.
- The CLI and the MCP server share one client and one route list
  (`client.py`, `CLIENT_ROUTES`). The app names `CLI` or `MCP` in its log,
  on marks, on proposals and on a run started from one.

- **Jog arrows and two speeds** (2026-12-26): the jog buttons are arrows
  that point the way the axis moves: left / right on a linear axis, down / up
  on a vertical one (which also takes the up / down keys), a turn on a rotary
  one (+ is counter-clockwise). Speed is **Slow** (2 units/s) or **Fast**
  (20 units/s), both capped at a quarter of the axis maximum.
- **Tune, rebuilt around positioning** (issue #13, 2026-12-25): one line per
  axis (tick, state, position) and one pendant-style position panel for the
  axis picked: Arm, hold an arrow button (or the arrow keys), jog mode and
  speed, the tuning window and **Set zero here**. The run settings (profile,
  mode, dry run, moves, the at-the-machine tick, Start) are one column beside
  it. The whole first run fits 1366x768 without scrolling.
- **Jogging is no longer boxed into the tuning window.** A jog may go up to
  500 mm (720 °) from the zero; limit inputs, the stall detector, release,
  STOP and Esc stop it. The core's soft limits open to that range for the jog
  only and close back on the tuning window when it ends.
- The tuning window is set on the axis, armed: two numbers next to Set zero
  here, saved with the setup (`POST /api/axes/{axis}/window`). Before the zero
  is set the window rides on the pointer, dashed; after, it stays put and the
  pointer moves; outside it the band turns amber.
- **here** buttons measure the room: jog to a safe end, press, that side of
  the window reaches it.
- A run is refused when an axis stands outside its tuning window, and Start
  stays off when the test move has no room from where the axis stands.
- Ganged (gantry) axes: set up, arm, jog, tune and stop as one axis.
- **Gantry setup by hand push** (2026-12-26): with the drives off, push the
  beam; the two drives that turn together light up and an offer appears,
  "Drives 0 and 1 turned together". **Join as one axis** opens a dialog with a
  top view of the beam, both live positions, the direction measured from the
  push (Same / Mirrored) and the racking limit. **Join two drives** opens the
  same dialog without a push; **Split into two axes** undoes it. The status
  carries `moved_together` (`gang_detect.py`). Tune shows racking as a
  centre-zero bar against the limit, with the peak marked.
- Simulator: hand push on the Machine screen (`POST /api/sim/push`, sim param
  `push`; on `sim://gantry` drives 0 and 1 move together) and an **Open gantry
  simulator** link on the scan screen.
- Measure-only two-axis interpolation run.
- Ringing and Clean marks on a step, and re-tune below it.
- Debian package with a capability launcher and a first-run system check.
- Hold-to-move jog (default) and **Set zero here**; step choices cut to 0.1 and 1.
- Tune is one working page: each axis row has Arm, hold-to-move jog, Set zero here and a tick; Start shows the live run. An axis cannot start until it is armed and its zero is set since that arm.
- Connecting always lands on Machine (scale), never straight on Tune.
- **Quit** button: stop, drives off, bus closed, optionally given back to LinuxCNC, app exits.
- Desktop shortcut; starting the app twice opens the one already running. No terminal window.
- The old Jog screen is the **Scope** tool (live error and torque, one test move).

### Changed

- `djr_a6_autotune tune` runs on the simulated machine only. On real drives it
  is refused before the bus opens (tune in the app, or `propose retune`), and
  `--yes`, which skipped the only confirmation, is gone. `scan` is refused
  while the app runs.
- STOP is always a filled red button; its second line no longer clips.
- Machine asks per axis only drive, letter, linear or rotary, scale and
  Vertical. The tuning window moved to Tune (and to the row's More).
- Start no longer arms axes on its own: every ticked axis is armed, with its
  zero set, before Start is offered.

- Connect and Set up are one screen, **Machine**: scan, then one row per axis
  with only axis letter, type, scale, travel and Vertical. Limit switches and the
  rest are under each row's **More**; the LinuxCNC import is a header button.
- Jog is slow by default and set per axis. The default profile is conservative.
- Compare, Engine compare and feedforward steps also judge standstill noise.
- The two serval engines run on the simulator bench only.
- A jog stops when its window closes. A tuning run keeps going.

### Fixed

- Connect cannot wipe the setup, and IPv6 `--allowed-host` works.
- A drive alarm at connect is no longer a latched stop.
- Restore previous gains also restores a gain whose re-enable failed.

### Security

- Motion and writes need a session token. Runs need the at-the-machine confirmation.
