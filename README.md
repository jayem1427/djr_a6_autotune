# DJR A6 Autotune

> [!CAUTION]
> ## This is the `mill-test` branch. Nothing on it has run on real drives.
>
> **It is untested on hardware. jonathan tests it on his mill first.**
> Do not run this branch on your machine. Use `main` instead. This branch
> holds every new feature and fix since 2026-12-11 (ganged axes, two-axis
> measurement, ringing marks on a step, the Debian package, the jog and arm
> changes, review fixes). All of it has only run in the simulator and the
> drive emulator. It may move an axis in a way nobody has seen yet.
> What to test, in order: [Machine test on the mill-test branch](#machine-test-on-the-mill-test-branch).

Servo tuning for EtherCAT CiA402 drives, without a CNC controller in the loop.

DJR A6 Autotune is its own EtherCAT master. Plug the PC into the drives, say which
drive is which axis, and it measures each axis, raises the loop gains step by
step, finds the resonance, sets a notch, and stops when the axis starts to
ring. It tunes one axis at a time or several at once, and shows every move it
made and why.

![Tuning two axes: the live scope, the gain ladder and the move just measured](docs/screenshots/10-tune-running-1920.png)

*Real data, replayed. The gains, scores and following-error traces in this
picture were recorded on a real mill on 2026-11-27 by the Probe Basic tuner
this app was ported from, and are played back through this app's screens.
The live scope across the top is simulated: the recordings hold measured
moves, not a live stream.
[Where the pictures come from](#where-the-pictures-come-from).*

> **This moves real machinery, and it is not ready for other people's
> machines yet.** It is a pre-release that has run on one mill, over a few
> evenings. Keep a hand on the E-stop, start with short travel limits, and try
> the built-in simulator first. Read [Status](#status) before you connect it
> to a drive.

## Who it is for

- People tuning a machine with StepperOnline **A6-EC** drives (EtherCAT, CiA402 CSP). No other drive has a tuning profile.
- Other CiA402 drives can be scanned, jogged and watched. A [drive profile](docs/ADDING_A_DRIVE.md) (one Python file) adds tuning.
- It will not work with the RS485 (step/direction, Modbus) A6: Modbus is too slow to show ringing or overshoot.
  The drive's USB port may be fast enough, but its protocol is unknown ([issue #8](https://github.com/jayem1427/djr_a6_autotune/issues/8)).
- It will not tune while LinuxCNC runs on the same network card.
- A working hardware E-stop within reach is required.

## Machine test on the mill-test branch

For jonathan, at the mill, with a hand on the E-stop. Do these in order and
stop at the first one that fails. Send back the run folder and the event log
(History) for any failure. The stages are in [docs/FIRST_RUN.md](docs/FIRST_RUN.md).

1. **Install.** `packaging/build-deb.sh`, then `sudo apt install ./dist/*.deb`
   (or `packaging/install.sh` as before). Run `djr_a6_autotune check`.
   **Pass:** every line OK or a clear fix to run. The same list is on
   the Machine screen ([docs/INSTALL.md](docs/INSTALL.md)).
2. **Stages 0 to 3 as before** (no drive is enabled).
3. **Drive alarm at connect** (issue #12). Close LinuxCNC, take the bus,
   connect. **Pass:** no red "Stop latched" bar. If a drive kept an alarm, an
   amber bar names it with its code (likely `0x8700`, EtherCAT sync lost) and
   the A6 code (`0x203F`). Write both down with what the drive's display shows.
   Press **Reset alarm**: the bar goes and the log says what was reset. Also
   check: arm an axis, press STOP, then **Clear stop**: drives are ready
   without a second click. If the "Cycle jitter too high" bar shows, note the
   numbers.
4. **Position each axis on Tune** (stages 4 to 6, issue #13). Click the axis
   in the list, Arm it, then hold an arrow button (or the arrow keys) to walk it off
   LinuxCNC's home to a spot with room both ways: the jog is not limited by
   the tuning window any more (up to 500 mm, held, slow). The dashed window
   rides on the pointer until **Set zero here** drops it. Try the **here**
   buttons: jog to a safe end, press it, that side of the window reaches it.
   Arm listens for 0.5 s and switches the axis off if it hisses. On Z it only
   warns. **Pass:** one hold walks an axis 50 mm without re-arming; a limit
   switch still stops it; Start stays off while an axis sits outside its window.
5. **STOP with an axis armed and one not.** **Pass:** every drive that was
   on goes off (Z keeps holding).
6. **Tune A, then X, at the default 120 Hz speed gain ceiling** (stage 8;
   the three profiles are gone, every setting is the old Conservative one). The at-the-machine tick is now checked by the server too.
   Stop one run half-way. **Pass:** gains on Drive parameters match the
   backup taken before the run, including the position gain.
7. **Mark a step as Ringing** on a run that rang (or one you heard), then
   **Re-tune below step N**. **Pass:** the ceiling field is off, the new run
   stays under that step's gain, and its rest noise stays under the limit
   shown.
8. **Compare and Engines on Y** (stage 9). **Pass:** a set that rings is no
   longer picked; captures are saved under the data folder (`compare/`).
9. **Circle, X and Y** (stage 8b). **Measure** first (writes nothing;
   **pass:** diagonal shift close to the prediction at each feed), then
   **Match lags** (writes lower gains on the leading axis, backup first;
   **pass:** lag difference down, no new sound, Cancel restores both drives).
10. **Optional: pretend gantry** (FIRST_RUN "Optional: ganged axes"). Only
    with time to spare. Put the normal setup back afterwards.
11. **Hand back to LinuxCNC** (stage 10) and home once.

Watch for: any axis moving when you did not press anything, a jog that
is faster than the speed shown, a stop that leaves a drive on, a run
that ends with gains different from both the backup and the result shown,
and a drive fault during a run that does not latch a stop.

## Try it in two minutes (no hardware)

Linux, with Python 3.10+, a C compiler and git:

```sh
git clone https://github.com/jayem1427/djr_a6_autotune
djr_a6_autotune/packaging/install.sh
djr_a6_autotune serve --sim
```

That builds the app into `~/.local/lib/djr_a6_autotune`, adds a `djr_a6_autotune` command and
a menu entry, and opens the UI on four simulated drives. The installer never
runs `sudo`; it prints the two or three root steps real drives need and leaves
them to you. Windows and the details: [docs/INSTALL.md](docs/INSTALL.md).

To see real tuning runs instead of simulated ones, run
`python3 -m djr_a6_autotune.server.replay` from the cloned folder (with
`numpy` and `aiohttp` installed). It plays back 15 runs recorded on a mill.

## What it does

| | |
|---|---|
| ![Start](docs/screenshots/00-start-1366.png) | **1. Machine.** One button: **Scan for drives** looks on each network card, stops at the one with servo drives on it and connects. No hardware? The simulator is one click away. |
| ![Machine](docs/screenshots/03-setup-1366.png) | The same screen then lists one row per drive, in cable order: axis letter, linear or rotary and scale, plus a Vertical tick. That is all a run needs. Turn a motor by hand and its row turns green, which settles which drive is which. Limit switches, speeds, the test move, the following-error trip, direction and a second gantry drive have safe starting values under each row's **More**. A LinuxCNC user can fill the table from an INI file with **Import LinuxCNC INI**. |
| ![Gantry](docs/screenshots/03h-gantry-join-1366.png) | **Gantry (two drives, one axis).** Push the beam by hand with the drives off: the two drives that turn together are offered as one axis, with the direction measured from the push. One dialog to check it and join. From then on both drives arm, jog, tune and stop together with the same gains, and the bus stops if the two ends drift apart by more than the racking limit (live bar on Tune). Untested on a real gantry. |
| ![Jog](docs/screenshots/04-jog-1366.png) | **Jog.** Arm an axis where it stands (that spot becomes zero for the session, there is no homing) and nudge it to check direction and scale before anything automatic runs. |
| ![Limits](docs/screenshots/05-limits-1366.png) | **Limits.** Live view of every drive input and end stop, with a log of each edge. Useful on its own when wiring a machine. |
| ![Tune](docs/screenshots/08-tune-setup-1366.png) | **2. Tune.** The app does not assume where the machine is. Pick an axis in the list, **Arm** it, and hold **−** / **+** (or the arrow keys) to walk it to a spot with room both ways: the jog is not limited by the tuning window, so an axis parked at LinuxCNC's home or against an end stop walks off it in one go. **Set zero here** drops the tuning window where the axis stands (the two numbers beside it set its size, and **here** measures each side from the machine). Then the run column on the right: the ceilings line (speed gain ≤ 120 Hz unless raised under *Advanced*), the moves, the at-the-machine tick, Start. Several axes run one after another, or in lockstep so that a gain change on X that makes Y ring is caught. A dry run only measures. |
| ![Tune finished](docs/screenshots/11-tune-finished-1366.png) | The result in one line per axis (following error 2.1 → 0.67 µm RMS), with **Restore previous gains** to put the old gains back. Every gain and measurement, before and after, is one click below. |
| ![Compare](docs/screenshots/14-compare-result-1366.png) | **Compare.** A/B testing for a machine that is already tuned: the same test move on up to four saved gain sets (your current tune, a tune run's result, a preset from the LinuxCNC tuning tab), back to back in both orders, scored side by side. The drive ends as it started; **Write to drive** writes the winner. [docs/COMPARE.md](docs/COMPARE.md) |
| ![Engine compare](docs/screenshots/16-engines-result-1366.png) | **Engine against engine.** Each tuning engine tunes the axis from the same start, then all results are judged on the same moves. Plus a simulator bench (`python3 -m djr_a6_autotune.bench`) that runs every engine on eight simulated machines. [docs/ENGINES.md](docs/ENGINES.md) |
| ![Drive parameters](docs/screenshots/06-params-1366.png) | **Drive parameters.** Read and edit the gains by hand. Every write is preceded by a full backup, and any backup can be restored. |
| ![History](docs/screenshots/12-runs-1366.png) | **History.** Every tuning run is kept: each step, its trace and spectrum, and the verdict. |

**Command line and Claude.** With the app running, a terminal, a script or
Claude can read runs, mark the step that rang and put a re-tune on the Tune
screen. Nothing there starts motion: the person at the machine presses Start.
Text by default, `--json` for programs. [docs/CLI.md](docs/CLI.md), [docs/MCP.md](docs/MCP.md)

```sh
djr_a6_autotune runs list --axis Y
djr_a6_autotune marks add 20261226-101500 Y 12      # step 12 rang
djr_a6_autotune propose retune Y 20261226-101500    # waits on the Tune screen
```

## How it keeps the machine safe

- The PC generates the motion (cyclic synchronous position, a new target every
  cycle) in a small C core. Every trajectory is checked against the travel
  limits, speed and acceleration before the first cycle, and again every cycle
  while it plays.
- End stops, drive faults, lost frames and following error all stop the move
  with a controlled ramp and latch. Nothing moves again until you clear it.
- If the app stops responding for half a second, the core stops and disables
  the drives by itself.
- The red **STOP** key (or `Esc`) is on every screen. It ramps every axis to
  rest, then switches every drive off and disarms it (a vertical axis keeps
  holding so it cannot fall). The machine's E-stop is still the real stop.
- Gains are backed up before every write, and a cancelled or failed run puts
  the old gains back.

The full list is in [ARCHITECTURE.md](ARCHITECTURE.md#safety-model-non-negotiable).

## Status

Pre-release, as of 2026-12-10. Developed against one machine: a mill with
four A6-EC drives (400 W motors, 10 mm ballscrews) on Linux with PREEMPT_RT.
The raw data from its runs is on the
[`field-data/mill-2026-12-09`](https://github.com/jayem1427/djr_a6_autotune/tree/field-data/mill-2026-12-09)
branch, and the discussion is in
[issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2).

**Checked on the real mill (X and Y only, 8 runs)**

- Taking the bus from LinuxCNC, finding the drives, arming, the slow travel
  check before a run, and putting the drive's following-error window back
  after a run.
- X, already tuned: RMS following error 0.90 to 0.56 µm from one change (the
  speed feedforward filter). A second run found nothing more to do.
- Y, **conservative** profile: 7.9 to 2.0 µm RMS, peak 49 to 17 µm, and
  acceptable by ear. A second run landed within 0.15 µm of the first.

**Known problems. Read these.**

- **The tuner cannot hear.** The **balanced** profile on Y reached 0.75 µm
  but rang audibly, and every step was reported "stable". Since 2026-12-10
  each step is also checked for torque noise at standstill and refused when
  it is too loud ([docs/ALGORITHM.md](docs/ALGORITHM.md#rest-noise-the-tuners-ear)),
  but the limits are a first guess from one mill. On X (2026-12-10) the gate
  never had to fire, and a faint ring could still be heard on every set,
  including the hand-made tune. Keep the default 120 Hz speed gain ceiling, listen to
  the axis after every run, and press Restore previous gains if it whines or rings.
- **The `ladder_measured_inertia` engine is gone from the app.** On the mill
  it fitted an impossible inertia (-49 %), wrote 0 % to the drive, and the
  axis went unstable before the engine put it back. It and `serval_sweep`
  now run on the simulator bench only, and the fit refuses to write a value
  it cannot support. Not run on the mill since.
- **Fixed, not yet run on the mill: a stop while the drive is being
  re-enabled left one parameter changed.** The run's own restore missed a
  position gain it had just written. The restore now covers a gain from the
  moment its write is attempted. Until this has been seen on the machine,
  after a stopped or failed run check the gains on the Drive parameters
  screen against the backup taken before the run.
- **Fixed, not yet run on the mill: jog was too fast** after a LinuxCNC
  import. Jog speed is now set per axis, starts at 2 mm/s and is capped at
  a quarter of the axis' maximum
  ([issue 1](https://github.com/jayem1427/djr_a6_autotune/issues/1)).

**Also run on the mill since (2026-12-09 evening)**

- Compare on Y (four saved gain sets). It works, but picks on following
  error alone: it chose the balanced set that rings
  ([issue 3](https://github.com/jayem1427/djr_a6_autotune/issues/3)).
- The rigidity readout on A, drive disabled: the full A6-EC table is now in
  [docs/RIGIDITY.md](docs/RIGIDITY.md), and the drive was restored and checked.

**Tuned from factory settings (2026-12-10)**

- X from the drive's own rigidity level 15 (40 Hz, 64 rad/s, 19.9 ms, torque
  filter 320 Hz, both feedforwards off): **282 to 0.70 µm RMS** in 2 min 40 s,
  conservative. The tuner switched speed feedforward on, raised the torque
  filter with the speed gain (to 720 Hz) and stopped at the conservative ceilings
  (120 Hz, 250 rad/s, 3 ms). Two fixes made this possible: the first cycle of
  each measurement is no longer scored, and the torque filter follows the
  speed gain ([docs/ALGORITHM.md](docs/ALGORITHM.md)).
- Not yet from factory: Y, Z, a raised ceiling, a second machine.

**Not run on real hardware yet**

- The Z axis (a vertical axis with gravity) and rotary axes.
- Tuning several axes at once.
- Giving the bus back to LinuxCNC from the app.
- The Stop button since it switches every drive off (2026-12-10).
- Limit switch monitoring and cycle times below 1 ms.
- Any second machine.

**Experimental**

- **Windows**: builds and passes its tests in CI. It has never been connected
  to a drive.
- **Drives other than the A6-EC**: can be scanned, jogged and watched, not
  tuned. No other drive has been connected.

## First run on real drives

Follow [docs/FIRST_RUN.md](docs/FIRST_RUN.md) stage by stage, with someone at the E-stop. What has and has not run on real hardware is listed under [Status](#status).

## Requirements

| | Linux (primary) | Windows (best effort) |
|---|---|---|
| Timing | PREEMPT_RT kernel recommended; 1 ms cycle | Not real time; use a 2 to 4 ms cycle |
| Network | A wired port used for nothing else | The same, plus [Npcap](https://npcap.com) |
| Privileges | No root. One file capability for the raw socket | Normal account |
| Build tools | Python 3.10+, C compiler, git (CMake is fetched if yours is older than 3.28) | Python 3.10+, CMake 3.28+, git, Visual Studio C++ build tools |

DJR A6 Autotune cannot share the port with another EtherCAT master. If the PC also
runs LinuxCNC with the IgH master, stop that first;
[docs/PERMISSIONS.md](docs/PERMISSIONS.md) has the exact commands, and the
installer prints them for your machine. No LinuxCNC config or
`ethercat-conf.xml` is needed; if you have one, the two do not overwrite each
other's tuning ([docs/LINUXCNC.md](docs/LINUXCNC.md)).

## Documentation

- [docs/ALGORITHM.md](docs/ALGORITHM.md): what the tuner does in each step, the number behind it, and the book, paper or drive manual it comes from. Says plainly which numbers are rules of thumb
- [docs/FIRST_RUN.md](docs/FIRST_RUN.md): the first run on real drives, stage by stage, and what each stage proves
- [docs/ENGINES.md](docs/ENGINES.md): the tuning engines, the simulator bench that ranks them, and Engine compare on a real axis
- [docs/INERTIA.md](docs/INERTIA.md): why the tuner leaves the load inertia ratio (C00.06) at its default, what that costs, and when to set it by hand
- [docs/COMPARE.md](docs/COMPARE.md): A/B testing a tuned machine, reading the result, where candidates come from, adding a tuning algorithm
- [docs/QUESTIONS.md](docs/QUESTIONS.md): questions from the first mill sessions and the answers (handover, crash detection, ringing, engines, inertia, presets, travel)
- [docs/RIGIDITY.md](docs/RIGIDITY.md): what each of the A6-EC's rigidity levels sets (measured), and the developer tool that reads it out without moving anything
- [docs/CLI.md](docs/CLI.md) and [docs/MCP.md](docs/MCP.md): reading runs, marking steps and proposing a re-tune from a terminal, a script or Claude. No motion
- [docs/LINUXCNC.md](docs/LINUXCNC.md): when to use the app, what it needs first, and how it and a LinuxCNC config keep out of each other's way
- [docs/INSTALL.md](docs/INSTALL.md): installing, updating, removing, Windows, troubleshooting
- [docs/PERMISSIONS.md](docs/PERMISSIONS.md): what real hardware needs from the operating system, and why
- [docs/ADDING_A_DRIVE.md](docs/ADDING_A_DRIVE.md): supporting another CiA402 drive
- [ARCHITECTURE.md](ARCHITECTURE.md): how it is built, the safety model, the HTTP and WebSocket API
- [docs/CORE.md](docs/CORE.md): the real-time core
- [docs/UI.md](docs/UI.md) and [web/README.md](web/README.md): the interface and how to work on it

## Development

```sh
cd djr_a6_autotune
core/build.sh                          # C core + its tests (simulator)
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest                       # everything runs on simulated drives
```

CI (`.github/workflows/ci.yml`) runs the installer and the tests on
Linux and Windows, the core under AddressSanitizer, and the UI type check.

## More pictures

| | |
|---|---|
| ![Machine and bus](docs/screenshots/01b-machine-bus-1920.png) Machine name, bus cycle and every device's hardware IDs, under *Machine and bus* | ![Setup, reconnect prompt](docs/screenshots/03b-setup-reconnect-1920.png) Setup changes that need a reconnect say so |
| ![One axis opened](docs/screenshots/03c-setup-more-1920.png) One axis opened with **More**: scale calculator, limit switches, motion and safety | ![Safety confirmation](docs/screenshots/09-tune-confirm-1920.png) What will move, how far and how fast, before anything does |
| ![Live run](docs/screenshots/10-tune-running-1920.png) A run in progress | ![Ladder from the keyboard](docs/screenshots/10b-tune-ladder-keyboard-1920.png) Stepping through ladder points from the keyboard |
| ![Finished](docs/screenshots/11-tune-finished-1920.png) Before and after for every axis | ![Parameter write](docs/screenshots/07-params-confirm-1920.png) Every hand edit shows its diff and makes a backup first |

### Real runs from the mill, replayed

Recorded on the Lemontart mill by the Probe Basic tuner, shown in this app's screens.

| | |
|---|---|
| ![X and Y details](docs/screenshots/11b-tune-finished-details-1920.png) X and Y on 2026-11-27, every gain before and after. X: speed gain 80 to 150 Hz, position gain 130 to 360 rad/s, following error 2.1 to 0.7 µm RMS | ![X run record](docs/screenshots/12b-runs-x-recorded-1920.png) The X run as filed in History: 17 moves, each with its trace and spectrum |
| ![Z finished](docs/screenshots/11c-tune-finished-z-1920.png) Z the same night. The numbers say 1.8× less error, but the axis whined audibly at these gains, above what a 1 kHz capture can see, and Z was put back by hand. A tuner cannot hear: listen after a run | ![Z reverted](docs/screenshots/12c-runs-z-reverted-1920.png) An earlier Z attempt: the final check was not clean, so the engine restored the old gains by itself |
| ![Y fault](docs/screenshots/12d-runs-y-fault-1920.png) A Y run that faulted on its first step. The drive dropped out mid-move, the run stopped and the gains were put back | ![X in July](docs/screenshots/12e-runs-x-july-1920.png) X in July 2026, on engine v1.0: steps judged as high-frequency noise, then reverted |
| ![Replay bus](docs/screenshots/20-replay-connect-1920.png) The replay bus: the mill's three axes | ![Drive parameters](docs/screenshots/06-params-1920.png) The X drive's parameters as read before its November run |

## Where the pictures come from

No picture here is a live capture from this app on real drives (its own first
runs are listed under [Status](#status)). The pictures come from two sources, and each one shows which in its
top bar: a grey **replay** or **simulator** tag next to the drive count.

**Replay of real runs.** The tuning engine is a port of `a6_auto_tune`, the
one-click tuner that runs inside LinuxCNC and Probe Basic on the
[Lemontart mill](https://github.com/jayem1427/lemontart_lcnc_config). That
tuner kept a journal and the following error of every move. Fifteen of its
runs (X, Y and Z, July and November 2026) are in
[`djr_a6_autotune/replay_data`](djr_a6_autotune/replay_data/README.md), and
`python3 -m djr_a6_autotune.server.replay` plays them through this app's
screens. In those pictures:

- real: the gains written at each step, each verdict and score, following
  error peak and RMS, torque peak, the before and after gains, the engine's
  notes, the drive parameters, and the following-error trace of every move.
  The spectrum is computed from that trace by this app
- not recorded, so not drawn: the commanded position and the torque trace of
  each move (the trace plot says so)
- simulated: the live position, error and torque readouts in the dark strip
  under the top bar, and the run times (a replay takes seconds, the real X
  run took two and a half minutes)

Replay pictures: Drive parameters (06), Tune (08 to 11c), History (12 to 12e)
and 20.

**Live replay of this app's own runs** (issue #16). The two runs the owner
filmed on 2026-12-30 (Simultaneous X+Y+Z dry run, Circle Match lags) are in
`djr_a6_autotune/replay_data/mill_2026-12-30`: every event the page received
during each run, with its time. The replay bar plays one at the speed it was
recorded, through the Tune page, with a run clock (time since the run
started, `mm:ss.s`) to line it up with a video by hand; pause and seek too.
Any run folder from a machine plays the same way:

```
python3 -m djr_a6_autotune.server.replay --run-dir runs/20261230_052250_XY
```

Real: everything the page showed during the run (progress, every measured
move with its traces, the circles, the log, the result) and when it showed
it. Not recorded: the live scope stream, so the live traces stay empty and
the page says so. Simulated: the readouts under the top bar.

**Simulator.** Everything the recordings say nothing about: finding drives
and the Machine screen (00 to 03), Jog (04), Limits (05), the parameter write dialog
(07), Compare (13, 14), Engine compare (15, 16), the rigidity readout (13) and Fast capture (17). No back-to-back comparison was ever recorded on
the mill.

Retake them all with `cd web && npm run build && npm run screenshots`.

## Licence

GPL-3.0-or-later: see [LICENSE](LICENSE). The real-time core links
[SOEM](https://github.com/OpenEtherCATsociety/SOEM), which is GPLv3. The
bundled fonts (Barlow Semi Condensed, B612) are SIL OFL 1.1. Npcap is not
bundled: Windows users install it themselves under its own licence.
