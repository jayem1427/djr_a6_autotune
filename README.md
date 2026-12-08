# DJR A6 Autotune

Servo tuning for EtherCAT CiA402 drives, without a CNC controller in the loop.

DJR A6 Autotune is its own EtherCAT master. Plug the PC into the drives, say which
drive is which axis, and it measures each axis, raises the loop gains step by
step, finds the resonance, sets a notch, and stops when the axis starts to
ring. It tunes one axis at a time or several at once, and shows every move it
made and why.

![Tuning two axes: gain ladder, the move just measured, and its spectrum](docs/screenshots/10-tune-running-1920.png)

First drive family: **StepperOnline A6-EC**. Other CiA402 drives can be
scanned, jogged and watched today, and tuned once they have a
[drive profile](docs/ADDING_A_DRIVE.md) (one Python file).

> **This moves real machinery.** Keep a hand on the E-stop, start with short
> travel limits, and try the built-in simulator first. Status: early. It has
> been developed against one mill (four A6-EC drives, Linux with PREEMPT_RT).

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

## What it does

| | |
|---|---|
| ![Start](docs/screenshots/00-start-1366.png) | **1. Connect.** One button: **Find drives** looks on each network card and stops at the one with servo drives on it. No hardware? The simulator is one click away. |
| ![Found drives](docs/screenshots/01-connect-scan-1366.png) | The drives appear in cable order with a first guess at their axis letters. Vendor, product and serial numbers are behind *Show hardware details*. |
| ![Set up, first visit](docs/screenshots/03a-setup-first-1366.png) | **2. Set up.** A LinuxCNC user imports their config in one click: the app finds the INI files on the PC and fills in axes, scale, speeds and limit switches. |
| ![Set up](docs/screenshots/03-setup-1366.png) | By hand, only three things need an answer per axis: what it is, how far it may move, and where its limit switches are (including a switch wired to another drive). Speeds, the test move, the following-error trip, direction and bus cycle have safe starting values under *More settings*. Turn a motor by hand and its row says "moving", which settles which drive is which. |
| ![Jog](docs/screenshots/04-jog-1366.png) | **Jog.** Arm an axis where it stands (that spot becomes zero for the session, there is no homing) and nudge it to check direction and scale before anything automatic runs. |
| ![Limits](docs/screenshots/05-limits-1366.png) | **Limits.** Live view of every drive input and end stop, with a log of each edge. Useful on its own when wiring a machine. |
| ![Tune](docs/screenshots/08-tune-setup-1366.png) | **3. Tune.** Arm the axes right here, pick how far to push (Balanced is recommended), and start. Several axes run one after another, or in lockstep so that a gain change on X that makes Y ring is caught. A dry run only measures. The numbers behind each profile are under *Advanced*. |
| ![Tune finished](docs/screenshots/11-tune-finished-1366.png) | The result in one line per axis ("4.1× closer"), with **Undo** to put the old gains back. Every gain and measurement, before and after, is one click below. |
| ![Compare](docs/screenshots/14-compare-result-1366.png) | **Compare.** A/B testing for a machine that is already tuned: the same test move on up to four saved gain sets (your current tune, a tune run's result, a preset from the LinuxCNC tuning tab), back to back in both orders, scored side by side. The drive ends as it started; **Keep this one** writes the winner. [docs/COMPARE.md](docs/COMPARE.md) |
| ![Drive parameters](docs/screenshots/06-params-1366.png) | **Drive parameters.** Read and edit the gains by hand. Every write is preceded by a full backup, and any backup can be restored. |
| ![History](docs/screenshots/12-runs-1366.png) | **History.** Every tuning run is kept: each step, its trace and spectrum, and the verdict. |

The same engine runs without the UI:

```sh
djr_a6_autotune scan enp3s0
djr_a6_autotune tune --axis X --axis Y --simultaneous --profile balanced
djr_a6_autotune tune --axis Z --dry-run          # measure only, write nothing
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
- The red **Stop** key (or `Esc`) is on every screen.
- Gains are backed up before every write, and a cancelled or failed run puts
  the old gains back.

The full list is in [ARCHITECTURE.md](ARCHITECTURE.md#safety-model-non-negotiable).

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

- [docs/COMPARE.md](docs/COMPARE.md): A/B testing a tuned machine, reading the result, where candidates come from, adding a tuning algorithm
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

## Licence

GPL-3.0-or-later: see [LICENSE](LICENSE). The real-time core links
[SOEM](https://github.com/OpenEtherCATsociety/SOEM), which is GPLv3. The
bundled fonts (Barlow Semi Condensed, B612) are SIL OFL 1.1. Npcap is not
bundled: Windows users install it themselves under its own licence.

## First run on real drives

Follow [docs/FIRST_RUN.md](docs/FIRST_RUN.md) stage by stage, with someone at the E-stop. Nothing in DJR A6 Autotune has run on real hardware yet.

## More pictures

| | |
|---|---|
| ![Hardware details](docs/screenshots/01b-connect-details-1920.png) Hardware details: every drive in bus order, with its identity and the matched drive profile | ![Setup, reconnect prompt](docs/screenshots/03b-setup-reconnect-1920.png) Setup changes that need a reconnect say so |
| ![Advanced setup rows](docs/screenshots/03c-setup-more-1920.png) Advanced settings open in place | ![Safety confirmation](docs/screenshots/09-tune-confirm-1920.png) What will move, how far and how fast, before anything does |
| ![Live run](docs/screenshots/10-tune-running-1920.png) A run in progress | ![Ladder from the keyboard](docs/screenshots/10b-tune-ladder-keyboard-1920.png) Stepping through ladder points from the keyboard |
| ![Finished](docs/screenshots/11-tune-finished-1920.png) Before and after for every axis | ![Parameter write](docs/screenshots/07-params-confirm-1920.png) Every hand edit shows its diff and makes a backup first |
