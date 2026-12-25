# Changelog

The format is [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The
version is set in `djr_a6_autotune/__init__.py`.

## Unreleased

Changes on `mill-test` since `main`. Tested in the simulator and the drive
emulator only.

### Added

- Ganged (gantry) axes: set up, arm, jog, tune and stop as one axis.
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

- STOP is always a filled red button; its second line no longer clips.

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
