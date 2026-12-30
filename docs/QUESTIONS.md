# Questions from the first mill sessions

The questions asked while the app was first run on a real mill (four A6-EC
drives, 400 W motors, 10 mm ballscrews, LinuxCNC on the same PC), December
2026, with the answers we reached. Raw data: the field data log,
[issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2).

## Handing the bus over

**Can the app do the EtherCAT start and stop itself, so nobody needs a terminal?**
Yes. **Connect to drives** and **Hand drives back to LinuxCNC** on the Machine screen call
a small root helper through one sudo rule. Installing the helper takes two
sudo commands, once ([PERMISSIONS.md](PERMISSIONS.md)). Take refuses while
LinuxCNC runs, and Give refuses while an axis is armed.

**If I close the app, does the bus go back to LinuxCNC?**
No. Press Give first, or LinuxCNC will not start. A reboot also gives it back,
because the `ethercat` service starts at boot. Give has not been run on the
real master yet.

**Why did it still ask for permissions after install?**
The EtherCAT library needs two capabilities, `cap_net_raw` and
`cap_net_admin` (it switches the port to promiscuous mode), and they must sit
on the venv's `python3` file. Re-login is also needed once for the
`realtime` group.

## Safety

**Can the signals tell a crash from bad tuning?**
Mostly. The core flags an **obstruction** when the axis stops moving while
the command goes on and the torque keeps pushing one way. It then switches
that drive off and ends the run instead of trying a lower gain. Every run
also starts with a slow **travel check**: the test stroke, out and back at
creep speed, before anything is written. A soft obstruction can still be
missed, and a move that starts already pressed against a stop is only
reclassified after about 100 ms. See [CORE.md](CORE.md#obstruction-stall-detector).

**What stops a move?** The hardware E-stop. Stop in the app (or Esc) ends a
run and restores the gains. Closing the window that jogged stops the jog. A
tuning run keeps going when a browser tab closes
([ARCHITECTURE.md](../ARCHITECTURE.md), "A window that goes away").

## Tuning results

**Why did the balanced tune follow much better but ring?**
The tuner judges following error only, and it samples at 1 kHz, so it cannot
hear a whine. On Y it went from 37.5 to 200 Hz speed gain and 90 to 387 rad/s
(7.8 to 0.75 µm RMS). The standstill torque noise in its own captures rose
10 times, in two jumps: speed gain above about 143 Hz (broadband hiss), and
position gain above about 224 rad/s (a tone near 350 Hz). The conservative
profile stopped at 86.6 Hz / 208 rad/s (2.0 µm) and was acceptable by ear.
Since 2026-12-27 there is no balanced profile: every run uses the
conservative settings with a 120 Hz speed gain ceiling, which can be raised
under Advanced. Listen after every run, and keep your old gains as a preset.
Fix proposed in [issue 3](https://github.com/jayem1427/djr_a6_autotune/issues/3).

**Did testing engines against each other prove one better?**
No. The plain ladder and `ladder_yaskawa_limits` reached the same gains,
because the Yaskawa limits never applied. `serval_sweep` lost clearly (70 µm
against 2 µm). The profile (now the speed gain ceiling) mattered far more than the engine. Compare also
picked the ringing set as the winner, for the same reason as above.

**Should we measure the inertia ratio (C00.06)?**
No, leave it at 100 %. The tuner sets gains by result, so a wrong ratio
changes the Hz label, not the motion. The measuring engine fitted -49 % on Y,
wrote 0 %, and the axis went unstable until it was put back
([INERTIA.md](INERTIA.md)).

**The axis rings after a tune that measured well. Is it the tuner?**
Maybe not. Y later rang on gains that had been quiet, which points at the
mechanics (assembly, a loose part). Go back to the old gains, fix the
mechanics, then tune again.

## The drive's own presets

**Can the rigidity presets be read out without the machine vibrating?**
Yes. The readout runs with the drive disabled, so nothing moves. It is now
under Developer tools, because the A6-EC table is measured
([RIGIDITY.md](RIGIDITY.md)). The "airhorn" heard before came from an enabled
drive at a high level: the preset's torque filter is 8 × the speed gain, so
it lets kilohertz encoder noise into the motor.

**Why do the presets not suit most machines?** See
[RIGIDITY.md](RIGIDITY.md#why-the-presets-do-not-suit-most-machines).

## Questions for StepperOnline

Open. Only StepperOnline can answer these
([issue 4](https://github.com/jayem1427/djr_a6_autotune/issues/4)).

- **Where do the three rules come from** (position gain 1.6 × fv, integral
  5 / (2π fv), torque filter 8 × fv)? Were they taken from another maker's
  design or tuned on a reference load? Does chapter 7 of the A6 manual say?
- **What load are the levels designed for?** A level gives the bandwidth it
  names only if the inertia ratio C00.06 is right ([INERTIA.md](INERTIA.md)).

## Test move and travel

**What do we lose with only ±10 mm of travel?**
The test move comes from the travel window. ±10 mm gives an 8 mm stroke at
47 mm/s and about 1200 mm/s² peak: on the mill, a sixth of the real
acceleration and under a tenth of rapid speed. Torque headroom, resonances
only hard acceleration excites, and feedforward at speed are not seen.
±50 mm gives the largest move (40 mm cap, 135 mm/s, about 2000 mm/s²).

**Should the default be larger?** Not for other people's machines. The app
does not home, so the window is the end-stop protection. Widen it per axis on
the Machine screen when you know there is room.

**Can we test maximum speed and acceleration?** Not as a tune. It would be a
separate test that steps speed and acceleration up and stops at a torque
headroom you choose. The catch is stopping distance: from 500 mm/s a
controlled stop needs 20 to 40 mm, which the window must allow for. Not built.

## Before other people try it

What has to be checked on a machine first, most important first:

1. Hand drives back to LinuxCNC, on the real master.
2. Stop during every phase of a run, then compare the drive with its backup
   (a stop while re-enabling once left a gain changed).
3. The obstruction detector against a real block in the stroke.
4. Faults on an unloaded axis: pull the EtherCAT cable, kill the app, power
   off one drive, all mid-move.
5. Limit switches during a slow move.
6. A fresh install on a second PC, following [INSTALL.md](INSTALL.md) only.
7. Changes first: judge on rest noise (issue 3), slow jog by default
   ([issue 1](https://github.com/jayem1427/djr_a6_autotune/issues/1)),
   conservative as the default profile.
8. A vertical axis (Z), last, with someone listening.

## Bugs found along the way

- `POST /api/connect` with a JSON body replaces the whole machine setup with
  it. Sending only `{"interface": ...}` wiped the setup. Connect with no body.
- The jog screen's "Slow" is 10 % of the axis maximum: 50 mm/s on a mill
  with 500 mm/s rapids (issue 1).
- The kernel's ACPI module `ec_sys` was mistaken for an EtherCAT driver
  (fixed).
