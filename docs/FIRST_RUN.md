# First run on real drives

A staged checklist for the first time DJR A6 Autotune talks to a machine. It is
written for the Lemontart mill (four StepperOnline A6-EC drives, LinuxCNC with
the IgH master on the same PC), with notes where another machine differs.

Each stage has a pass condition. **Do not go on until the stage passes.**
Stages 0 to 3 cannot move anything: the core is opened in a mode that refuses
to enable a drive. From stage 4 on, someone stands at the E-stop.

Status of this document: every stage has been run against the simulator and
against emulated drives in the test suite. **None of it has been run on
hardware yet.** Expect to find something; write it in the last section.

The commands below use the installed interpreter
(`~/.local/lib/djr_a6_autotune/venv/bin/python3`, see `INSTALL.md`). Shorten it once:

```sh
rd() { ~/.local/lib/djr_a6_autotune/venv/bin/python3 -m djr_a6_autotune.bus.rt "$@"; }
```

`<if>` is the EtherCAT network port, for example `enp0s31f6`. `rd list` prints
the names.

## Before you start

- [ ] Spindle stopped, no tool that can reach the vise or table, axes near the
      middle of travel (at least 20 mm from every end).
- [ ] You know what the E-stop button physically cuts. DJR A6 Autotune does not read
      the mill's software E-stop input (slave 3 DI1) unless you add it as a
      limit input in stage 3.
- [ ] DJR A6 Autotune is installed and the sudo steps from the installer are done
      (`packaging/install.sh --steps` prints them again): the raw-socket
      capability and the real-time limits. Details: `PERMISSIONS.md`.
- [ ] Back up the drive parameters if you have not (LinuxCNC tuning tab, SAVE
      preset). On the A6-EC every SDO write is stored in EEPROM.

## Stage 0: hand the bus over

DJR A6 Autotune is its own EtherCAT master. It never shares the port with LinuxCNC.

1. Close LinuxCNC.
2. Stop the IgH master. With the handover helper installed (`INSTALL.md`,
   step 4.3) this is one command, or the **Connect to drives** button in the app:

   ```sh
   djr_a6_autotune bus take
   ```

   It prints the port it freed. Without the helper, run it yourself:

   ```sh
   sudo systemctl stop ethercat
   ```

3. Ask DJR A6 Autotune whether the bus is free:

   ```sh
   rd conflict <if>
   ```

**Pass:** it prints `No other EtherCAT master found: the bus is free.`

If it does not, it prints what it found and the command that fixes it. On this
mill the IgH master uses the native `ec_e1000e` driver. Stopping the service
loads the stock driver again; `bus take` also checks that the port came back
and takes it away from NetworkManager. By hand, if the port is missing from
`rd list`:

```sh
sudo modprobe e1000e
sudo nmcli device set <if> managed no     # keep DHCP and IPv6 frames off the wire
```

The core runs the same test inside `scan` and `open` and refuses with the same
text, so a forgotten LinuxCNC cannot end in two masters on one wire.

## Stage 1: who is on the bus

![The bus after a scan](screenshots/01-machine-1920.png)

*The Machine screen after Scan for drives (simulated drives shown here).*

```sh
rd scan <if>
```

This goes no further than PREOP. No process data, nothing is written.

**Pass:** four slaves at positions 0 to 3, each vendor `0x00400000`, product
`0x00000715`, `DC yes`. Position N is joint N (0 = X, 1 = Y, 2 = Z, 3 = A).

- No slaves: wrong port, drive power, or the cable.
- `REFUSED: could not open network interface ...`: the raw-socket capability
  from the installer steps is missing.

## Stage 2: bus check (no enable)

```sh
rd check <if> --seconds 30
```

This is the first time the drives leave PREOP under DJR A6 Autotune. It rewrites the
PDO mapping, locks the host loop to the reference clock, starts SYNC0, goes to
OP and watches for 30 s. Every drive is held at controlword `0x0006`; an enable
request is refused inside the cyclic thread. Motors stay off.

**Pass:** the first line reads `Bus check on <if>: PASS`, and in the report:

| Line | Expect |
|---|---|
| Each slave | `switch on disabled` or `ready to switch on`, mode 8, `PDO mapping read back OK`, `moved` under a few counts |
| `working counter` | `N of N`, 0 bad cycles |
| `distributed clock` | `locked`, worst phase error well under 20 µs |
| `jitter` | tens of µs on the PREEMPT_RT kernel, 0 overruns |
| `real-time` | `SCHED_FIFO, memory locked` |
| `limit input filter` | `5 cycles (5 ms)` |

What a failure means:

- **PDO mapping not confirmed.** The drive kept a different mapping. Do not
  go on: targets would land in the wrong object. Send the report.
- **Refused at SAFEOP or OP with an AL status code.** `0x001E`/`0x001D` is a
  process-data size mismatch (same cause as above). `0x0030`/`0x001B` is DC or
  watchdog: timing.
- **Jitter in the hundreds of µs, overruns, or "not real-time".** Fix
  scheduling first (`PERMISSIONS.md`). `--cycle-us 2000` is a fair way to
  check that the rest is healthy, but tune at 1000.
- **A drive reports a fault.** The app shows an amber "in alarm" bar with the
  drive's code (`0x603F`) in words, and the A6's own code (`0x203F`). It is not a
  stop: nothing was on. "Reset alarm" (or arming the axis) resets it. Most often
  it is `0x8700`, EtherCAT sync lost, kept from LinuxCNC or the handover. If it
  comes straight back, read the code on the drive's display, and check the bus
  timing (the "Cycle jitter too high" bar) and the cable.
- **The bus did not stay operational, or bad working counters.** Cable,
  connector, or something else still sending on the port.

Run it twice. The second run should look like the first.

## Stage 3: inputs and limits (still no enable)

![Limits screen](screenshots/05-limits-1920.png)

*The Limits screen: every drive input live, and a log of each edge.*

The report prints each drive's digital inputs and which ones changed during
the watch. Use a long watch and press each switch by hand:

```sh
rd check <if> --seconds 90
```

On the A6-EC the word is PDO `0x2040:05` and DI *n* is bit *n − 1*. This mill:

| Switch | Read on | Bit | Use in DJR A6 Autotune |
|---|---|---|---|
| X limit (one input, both ends) | slave 0 DI5 | 4 | X limit, side `both` |
| Y limit | slave 0 DI1 | 0 | Y limit, side `both`, **source: slave 0** |
| X home | slave 0 DI2 | 1 | not a limit |
| Y home | slave 1 DI4 | 3 | not a limit |
| Z home | slave 2 DI2 | 1 | not a limit |
| Software E-stop (normally closed) | slave 3 DI1 | 0 | optional: a `both` input on every axis, source slave 3 |
| Z limit | none | | Z has no limit input: rely on soft limits and short moves |

**Pass:** for each limit switch, exactly the expected bit shows under "changed
while watching", and you have written down its resting level (that gives the
polarity: resting 1 means active low).

The Y limit is wired to the X drive. DJR A6 Autotune's limit inputs take a source
drive, and the core reads that drive's inputs every cycle on behalf of Y, so
it stops Y as fast as it stops X. Enter it that way in the setup; a limit that
is only polled from Python is not good enough.

The limit filter is 5 ms by default (the inputs on this mill are noisy). A
switch has to read active for most of 5 ms to trip, and a chattering contact
still trips.

## Stage 4: first enable, one axis, at the E-stop

![Jog screen](screenshots/04-jog-1920.png)

*The Jog screen: arm one axis, check the readout, then nudge it.*

From here on use the app (`djr_a6_autotune`), connected to the real port. Start with
**A** (slave 3): it is not connected to anything.

1. Connect. The status strip must show real-time yes, DC locked, jitter as in
   stage 2.
2. Check the axis setup before arming: counts per unit (XYZ 13107.2 /mm,
   A 364.0889 /°), limit inputs from stage 3, following-error trip.
3. Hand on the E-stop. Arm A.

**Pass:** the drive goes to "operation enabled", the position does not jump,
the following error stays at a few counts, no sound. Disarm, and the drive
goes back to "switched on disabled".

Arming listens for half a second after the drive switches on. If the
standstill torque noise is above 10 % of rated torque, the drive is switched
off again and the axis stays disarmed: its gains are probably far too high.
Restore a backup or lower the gains on the Drive parameters screen with the
drive off, then arm again. A vertical axis is not switched off (it could
fall): it stays armed with the warning on its row of the Jog screen. If the
drive cannot be switched off, the app stops the bus and says the drive may
still be powered: use the E-stop. Arm waits for nothing: it is refused while
another axis moves. The 10 % is a first guess. A quiet axis on the
mill reads 0.3 to 0.6 %, audible ringing 1.5 to 3 %; a drive that screams at
enable has not been measured. Never tripped on a real drive yet.

The core latches the command to the actual position on the cycle it enables
and never copies feedback into the command of an enabled drive.

Then the same for X, then Y, then **Z last**. Z has gravity and a brake: watch
that it does not drop on disarm. Stop here if it does.

## Stage 5: first motion

One axis at a time, A first.

1. On Tune, click the axis in the list, Arm it in the panel under the list,
   pick 0.1 mm and Slow, and jog away from the nearest end with the arrow
   buttons. Each axis has its own jog mode and speed (Hold and Slow to start;
   Slow 2, Fast 20 units/s). Neither goes above a quarter of the axis maximum.
   Hold (the default) moves while an arrow button or the left / right arrow
   key is held; a vertical axis also takes up / down. **Pass:** it moves the right distance in the right direction, and the
   plot shows position following command.
2. Press Stop during a longer slow move. **Pass:** a smooth ramp to rest,
   then the drive switches off (the motor goes free) and the axis shows
   disarmed. The stop is latched and has to be cleared before arming again.
3. Press **Quit** in the app with an axis armed. **Pass:** the drive
   switches off, the page says the app has quit, and its process is gone.
   Then close the app the hard way during a slow move: `kill` its
   process, with the page open. **Pass:** the axis ramps down within about half
   a second and the drive is disabled. Ctrl+C, closing the terminal the app was
   started from (Linux, macOS) and closing the app's own window do the same.

   Closing the browser tab is **not** a stop: the server keeps running and
   keeps feeding the core's heartbeat, so a move or a tuning run carries on.
   Use the Stop button. A crash or `kill -9` of the whole process stops the
   frames with it; the drives then react on their own (bus fault), without
   the core's ramp. The heartbeat itself covers the case in between, where
   the process lives but its Python side hangs (`tests/core/test_safety.py`).
4. Block the axis by hand on a slow jog if you can do it safely (a wooden
   block against a stop, lowest speed), or skip this and rely on the
   simulator tests. **Pass:** the move ends with `obstruction slave N`, the
   drive is switched off, and nothing pushes.

## Stage 6: limits for real

For X and Y, at the lowest jog speed:

1. Hold the limit switch closed by hand, then try to jog. **Pass:** refused
   before anything moves, and the reason names the switch.
2. Release it. Start a slow move and close the switch by hand during it.
   **Pass:** controlled stop, reason `limit slave N ...`.
3. For Y, the reason must end with `on slave 0`: that proves the cross-drive
   input is the one that tripped.
4. Set zero somewhere, jog 2 mm past the end of the tuning window (the bar
   turns amber, "outside window"), tick the axis and try to start a run.
   **Pass:** Start stays off with "outside the tuning window", and a run
   started anyway (command line) is refused with the same words.

Jogging is not boxed into the tuning window: it may go up to 500 mm (720 °)
from the zero, at jog speed, held. What stops it at an end is the limit
input, the stall detector, letting go, STOP or Esc. The app has no homing and
does not know where the end stops are.

A both-sided switch blocks every move while it is closed. Getting off it uses
the creep allowance (small steps, short distance); the app offers it when a
move is refused for that reason.

## Stage 7: read-only tools (drives disarmed)

Nothing here moves. Do them before the first tune: they give a record of
what the drives hold now.

1. **Save a backup of every axis** (Compare, pick the axis, Save copy,
   name it "Before DJR"). **Pass:** four backups listed, values match the
   LinuxCNC tuning tab.
2. **Import the tuning-tab presets** (Compare, Import LinuxCNC presets…, the folder
   `config/tuning/presets/<axis>`). **Pass:** each preset turns up as a gain
   set, nothing is written.
3. **Rigidity readout: optional, done for the A6-EC.** The table is
   measured (`RIGIDITY.md`, run on A on 2026-12-09, passed). Only run it for
   a new drive model or firmware: Drive parameters, Developer tools, Read
   out the presets, with the axis disarmed. **Pass:** a table per mode, no
   "not restored" warning, and the drive's values afterwards equal the backup.
4. **Minimum cycle time.** Drive parameters, Developer tools, Fast capture
   lists it for every drive (`0x1C32:05`). Opening the page only reads. With
   LinuxCNC's master running the same value is `ethercat upload -p 0 0x1C32 5`,
   in ns. The manual says 250 µs. **Pass:** a value for all four drives; note it
   in this file.
5. **Fast capture (first time on real drives).** On A first, every axis
   disarmed, 500 µs, then 250 µs if the minimum allows it. The bus reopens, A
   runs the travel check and one test move, and the bus reopens at 1000 µs.
   **Pass:** 0 missed frames, no drive in alarm, the top bar shows 1000 µs again.
   Press STOP during one capture: the stop has to stay latched and the bus has to
   come back at 1000 µs. Missed frames, late cycles or a sync alarm (`0x8700`)
   mean the PC or the drive does not hold that cycle. Diagnosis only: do not tune
   at the shorter cycle.

## Stage 8: first tuning runs

![Safety confirmation before a run](screenshots/09-tune-confirm-1920.png)

![A run in progress](screenshots/10-tune-running-1920.png)

Start with A, then X. Keep the first amplitudes small. Every run begins with
the travel check: the axis creeps its test stroke out and back once before
anything fast happens or anything is written. If it stops there, read the
message: it says where, and whether the axis hit something.

1. **Dry run on A, then X** (Tune, tick "Dry run"). **Pass:** baseline
   measured, nothing written, drive values unchanged.
2. **Real run on A**, default engine (Gain ladder), conservative (the default). **Pass:**
   finishes, the speed feedforward phase runs first, and the drive's
   following-error window (0x6065) is back to 0.5 mm (A: 10°) afterwards.
3. **Real run on X.** Same checks. Listen during the speed ladder.
4. **Stop in the middle of a run** (Stop button) on A. **Pass:** stop latched,
   every drive off and disarmed, the backup is restored, 0x6065 restored.
5. **Y**, then **Z last, with someone listening**: the tuner cannot hear a
   whine above 500 Hz in 1 ms data, and Z's last automatic tune whined. Keep
   Z's backup at hand.

Things to look at in each run's History page:

- Did a **notch** go in, and at what frequency? Near 233 Hz (or another
  value with no matching sound) may be a higher resonance folded down by the
  1 kHz sampling (`ENGINES.md`). Compare with `ladder_notch_limit` in stage 9.
- The **speed feedforward** percentage it chose. Ours uses the drive-internal
  source (C01.13 = 1). serval measured that the communication source (5)
  applies 100 % + C01.14; check that 100 % on source 1 means unity: cruise
  following error should be near zero, not negative.

## Stage 8b: two axes together (measure only)

Only after X and Y have each had a tune of their own (stage 8), with someone
at the E-stop. This run changes no gain and writes nothing to a drive.

1. Jog X and Y to the middle of the table, clear of the vise and anything
   clamped, and Set zero here on each. The run sweeps a box, not a line.
2. Tune, tick X and Y only, choose **Circle**, then **Measure**.
   Read the box each axis will sweep on the right. Keep it small (the default
   stroke is the single-axis test stroke). If the box does not fit, the screen
   says so and Start stays off.
3. Start. The first three moves are slow creep passes. **Pass:** the run ends
   as "Dry run", both axes end where they started, and the table shows a
   diagonal shift close to its prediction at every feed.
4. Send back the run folder. The numbers are servo matching only: backlash,
   screw error and squareness are not in them.

If anything trips, the run stops at once and is not retried. Read the message
before running it again.

5. **Match lags** (only after step 3 passed, someone at the E-stop). Same
   setup, choose **Circle**, then **Match lags**. This one writes: the leading
   axis gets a lower speed FF filter, speed FF % or position gain, backup
   first. **Pass:** the run ends "Improved" or "No change", the lag difference
   after is smaller than before, the parameter table lists only the leading
   axis, and **no new sound** on either axis (the tuner cannot hear above
   500 Hz). Cancel once mid-run on purpose: **pass** if both drives end on
   their starting gains (Drive parameters).
6. **Outside the app.** Hand the bus back, start LinuxCNC, cut or trace a
   circle and a diamond at the same feed, then **Restore previous gains** and
   repeat. The part or a dial indicator must agree with the app's direction
   of change. The app only sees the encoders.

## Stage 9: engine against engine

![Engine compare](screenshots/16-engines-result-1920.png)

1. **Compare, Gain sets**, on X: "Before DJR" against the tune from
   stage 8. **Pass:** both measured in both orders, a verdict, and the drive
   ends on what it had before.
2. **Engine compare on X** (Compare, Tuning engines): `ladder`,
   `ladder_notch_limit`, `ladder_yaskawa_limits`. About 15 to 20 minutes.
   **Pass:** three tunes in History, a verdict that lists rest noise for
   each, drive back on its start.
3. Same on **Y** (the axis whose 3 ms integral is past Yaskawa's critical
   limit): add `ladder_critical_integral` as the third engine if you prefer.
4. `serval_sweep` and `ladder_measured_inertia` are not in the list: they
   run on the simulator bench only ([ENGINES.md](ENGINES.md)).
5. **Keep** the winner only after listening to it.

## Optional: ganged axes (gantry)

The Lemontart mill has no ganged axis, so none of the stages above use one.
A gantry axis (a motor at each end of the beam) is set up as one axis with a
second drive. Three ways in:

- **Push the beam by hand** with the drives off. Both rows light up and an
  offer appears: "Drives 0 and 1 turned together". **Join as one axis**
  opens the gantry dialog with the direction already measured (same sign on
  both readouts = Same, opposite = Mirrored). Check the racking limit, join,
  save.
- **Join two drives** under the table: the same dialog, direction set by hand.
- A LinuxCNC config with two joints on one letter imports as a gantry.

The axis row then shows the second drive as a chip next to the drive number.
**Split** on the row makes them two axes again; Save applies it. More, Second
drive (gantry) holds the settings. A push is only an offer: nothing is joined until Join and Save.

To try it with no hardware: **Simulator, Gantry machine** on the scan screen, then
the hand push row under the table (drives 0 and 1 share a beam).

**Plumbing test on the mill (X and Y as a pretend gantry).** X and Y are not
joined, so nothing can twist; the table moves on a diagonal. This checks the
wiring of the feature on real A6 drives, not a gantry's behaviour. Someone
stays at the E-stop.

1. Save the normal setup first (or note it). Then press **Join two drives**:
   first drive 0, second drive 1, Same, racking limit 0.05 mm. Join (axis Y
   goes away), save; the bus reconnects. Optional check of the detector
   before that: turn the X and Y motors by hand at the same time, the same
   way. The offer should name drives 0 and 1. Turn only one: no offer.
2. Arm X. **Pass:** both drives come on together; the X readout shows `rck`
   near 0. Disarm. **Pass:** both go off. Arm refuses a pair whose two drives
   hold different gains: restore a backup or press Restore previous gains first.
3. Jog X by 0.1 mm, then 1 mm, at 2 mm/s. **Pass:** the table moves on the
   diagonal, both readouts follow, racking stays a few µm.
4. Write one gain on the Parameters page with X disarmed. **Pass:** the write goes through.
   Restoring a backup whose two drives differ while X is armed switches X
   off first.
   The app reads both drives back after a write and says so if they differ.
   A write that fails on one drive switches both off. Put the gain back from
   the automatic backup it took.
5. Racking trip: set the racking limit to 0.005 mm, reconnect, arm, jog 5 mm
   at 10 mm/s. **Pass:** the bus stops with "racking slave 0/1" and both
   drives go off. Clear the stop. If Jog then shows "Racked", jog nothing:
   square the pair (here: nothing to square, they are not joined) and press
   **Set as square**. **Pass:** arm works again.
6. Dry run on X. Then, only if all of the above passed, a conservative tune.
   **Pass:** both drives end with the same gains; the summary shows racking.
7. Put the normal setup back and check X and Y each on their own.

**A real gantry** (a forum volunteer with a ganged A6-EC axis, or a bench rig
of two motors on one stiff bar): square it with LinuxCNC's homing first, then
in this order, each step only after the one before passed: set up with the
drives off, arm and hold, a tiny jog each way to check the direction, the
travel check, a dry run, a conservative tune, a balanced tune. A wrong
direction twists the beam on the first move.

## Stage 10: hand back and check LinuxCNC

1. Give the bus back (below), start LinuxCNC, home.
2. **Pass:** LinuxCNC runs as before with the gains you kept; no gain is
   rewritten at start (the gains live in drive EEPROM, `LINUXCNC.md`).
3. Run a short known program (G61, a few rapids and an arc) and compare the
   following error with what it was before.

## Giving the bus back to LinuxCNC

Press **Hand drives back to LinuxCNC** on the Machine screen, or:

```sh
djr_a6_autotune bus give
```

It disconnects (the drives are disabled and the bus goes to INIT) and starts
the IgH master. Then start LinuxCNC as usual. Home before trusting positions.

By hand, without the helper: Disconnect in the app, then

```sh
sudo rmmod e1000e                       # only if you loaded it in stage 0
sudo systemctl start ethercat
```

Use stop, then start. Never `restart` (see the repo's `docs/SETUP.md`).

## What to send back if a stage fails

- The full output of the failing `rd` command (it names the slave and object).
- `rd list` and `rd conflict <if>`.
- The stage number, and what the drive displays showed.

## Notes from real runs

- 2026-12-08 and 2026-12-09, Lemontart mill (four A6-EC, IgH 1.6.8, native
  `ec_e1000e` driver): tuning runs (stage 8) and Engine compare
  (stage 9) on X and Y, after taking the bus and scanning. What was found is
  in the README under [Status](../README.md#status) and in
  [issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2); the raw
  data is on the `field-data/mill-2026-12-09` branch. Later the same evening: Compare on Y and the
  rigidity readout on A (stage 7). Z, stage 6 (limits), minimum cycle time,
  and stage 10 (hand back) have not been run.
