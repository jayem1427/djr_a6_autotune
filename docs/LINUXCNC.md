# Using DJR A6 Autotune next to LinuxCNC

![Machine screen: Import LinuxCNC INI fills the axis table](screenshots/03-setup-1366.png)

Short version: the app and LinuxCNC take turns on the EtherCAT cable, the
tuned gains live **in the drives**, and neither program writes gains when it
starts. So whichever one tuned last is what both of them run with, and you
choose which result to keep with a backup, not by editing a config.

## When to use it

| Situation | Use it? |
|---|---|
| New machine or new drives, nothing tuned | Yes. This is what it is for: it needs no LinuxCNC config, no HAL and no `ethercat-conf.xml` |
| Building the LinuxCNC config and you want to know which drive is which, check scale, direction and limit switches | Yes: Machine, Jog and Limits work on their own and move nothing until you arm an axis |
| Something changed mechanically: new ballscrew or coupling, a vise or fixture that changes the load a lot, belts re-tensioned, a motor swapped | Yes, on the axis that changed |
| An axis started to whine, ring or throw following errors | Yes. A **dry run** measures and changes nothing, which tells you whether the gains or the mechanics moved |
| Already tuned and cutting well, and you want to know if it could be better | Yes: this is A/B testing. Save your tune as candidate A, let the app (or another algorithm, or an old preset) produce B, and the Compare screen plays the same moves on both and says which has the lowest score, or that there is no clear winner. Nothing is kept unless you press Write to drive. See [COMPARE.md](COMPARE.md) |
| Already tuned, just checking | A dry run is a cheap health check: it measures and writes nothing |

On a tuned machine the rule is: your tune stays unless something measurably
beats it. Save a copy of it first, then experiment freely; Compare puts the
drive back the way it found it, and Write to drive or Restore previous gains is always one click away.

## What you need first

Nothing from LinuxCNC. The list is:

1. **Drives the app knows.** StepperOnline A6-EC today. Any other CiA402
   drive can be found, jogged and watched, but not tuned, until it has a
   profile ([ADDING_A_DRIVE.md](ADDING_A_DRIVE.md)).
2. **A wired network port used for nothing else**, cabled to the first
   drive's IN port. On Windows, Npcap as well.
3. **Linux with the installer run once** ([INSTALL.md](INSTALL.md)): Python
   3.10+, a C compiler, git. A PREEMPT_RT kernel is recommended for a 1 ms
   cycle; without it use 2 to 4 ms.
4. **Two one-time `sudo` steps** the installer prints: the raw-socket
   capability, and real-time limits ([PERMISSIONS.md](PERMISSIONS.md)).
5. **Per axis, three facts:** counts per mm or degree, how far it may move
   from where it sits, and which drive input each limit switch is on. An
   existing LinuxCNC INI fills these in; without one you type them.
6. **Room to move and a working E-stop.** Each axis needs its test stroke
   clear on the positive side of where you arm it. There is no homing. A run
   starts by creeping the test stroke once (the travel check), so a window
   that reaches an end stop is found slowly, but give it real room anyway.
7. **LinuxCNC and the IgH master stopped** while the app is connected (next
   section). Only if the PC runs them at all.

### Is an `ethercat-conf.xml` needed?

No, and it should not be. The app is its own EtherCAT master: it scans the
bus, recognises each drive by vendor and product code, and sets up the
process data itself. An `ethercat-conf.xml` is a LinuxCNC (lcec) file, so
requiring one would mean writing a LinuxCNC config before you could tune the
drives that config is for. When the file exists, the import reads three
things from it and nothing else: the cycle time, which slave is which drive,
and the following-error window.

## Taking turns on the cable

One EtherCAT master per network port. The app refuses to scan or connect
while `/dev/EtherCAT0` exists or a `linuxcnc` / `rtapi_app` process is
running, and says so.

- To use the app: close LinuxCNC, then press **Connect to drives** on the Connect
  screen.
- To go back: press **Hand drives back to LinuxCNC**, start LinuxCNC, home.
- Closing the app does **not** give the bus back. Until you press it (or
  run `djr_a6_autotune bus give`), LinuxCNC will not start. A reboot gives it
  back by itself when the `ethercat` service is enabled at boot (the usual
  setup): nothing Take changes survives a restart.
- Checked on a real machine (2026-12-08, IgH 1.6.8 with the native
  `ec_e1000e` driver, four A6-EC drives): Take, scan and a run. Give has only
  been run against a test setup so far.

The buttons need the handover helper, installed once with two `sudo`
commands the installer prints. Without it the same two steps are
`sudo systemctl stop ethercat` and `sudo systemctl start ethercat` in a
terminal. The app never closes LinuxCNC, and it will not take the bus while
LinuxCNC is running. Details, including the native-driver case:
[PERMISSIONS.md](PERMISSIONS.md) and [FIRST_RUN.md](FIRST_RUN.md).

## Who owns which setting

| Setting | Where it lives | Who writes it |
|---|---|---|
| Loop gains, notches, feedforward (C00, C01) | Drive EEPROM. The A6-EC stores every write | The app during a run or a hand edit. LinuxCNC's own tuning tab. Nothing at startup, on either side, as long as `ethercat-conf.xml` has no gain lines |
| Following-error window `0x6065`, time `0x6066`, torque limit `0x6072`, input functions `0x2004`, speed observer `0x2001:11` | Drive EEPROM, rewritten from `ethercat-conf.xml` at every LinuxCNC start | LinuxCNC. The app widens `0x6065` during a run and puts it back afterwards (also after a crash, at the next connect). It does not touch the others |
| Process data mapping | Rewritten by whichever master opens the bus | Both, each for itself |
| Scale, travel, speeds, limit switches | LinuxCNC: INI and HAL. App: its own setup file under `~/.config/djr_a6_autotune` | Each its own. The import **reads** the LinuxCNC files and never writes them |

The app never writes to the INI, HAL or `ethercat-conf.xml`.

**Gantry squaring stays with LinuxCNC.** The app does not home. A ganged
axis (two joints on one letter, imported as one axis with two drives) keeps
the two sides at the offset they had when it was armed, so home and square
the gantry in LinuxCNC before you hand the bus over. The app only watches
that the two sides stay together (the racking limit).

### The one way they can fight

If `ethercat-conf.xml` contains `sdoConfig` lines for loop gains, LinuxCNC
writes those old values back at every start and a tune from the app is gone
the next time you launch. The import checks for this and names the lines
("writes C01.01 1st speed loop gain to drive 0 every time LinuxCNC starts").
Delete them: the drive remembers its gains on its own.

## Keeping the result you prefer

Every real run and every hand edit saves a full backup of the drive's
parameters first. That gives three moves:

- **Keep the app's tune.** Do nothing. Start LinuxCNC; the drives already
  have it.
- **Go back to what you had.** Press **Restore previous gains** on the finished run, or pick
  the "before" backup on Drive parameters and restore it. Do this before
  the first tune and you always have your known-good set one click away.
- **Carry a tune elsewhere.** Each run folder has `apply_gains.sh`, plain
  IgH `ethercat download` lines, for writing the same gains from a terminal
  with the IgH master running, or onto a second machine.

If you later change gains from LinuxCNC's side (its tuning tab, or
`ethercat download`), the app simply reads the new values at the next
connect: its "before" numbers always come from the drive, not from a file.

### Presets from the LinuxCNC tuning tab

The tuning tab's presets and the app's backups are two lists, but they
speak the same format. The Compare screen imports a preset file or an axis
folder as candidates, and exports any backup as a preset file
([COMPARE.md](COMPARE.md)). The app only reads the tab's folder; putting an
exported file there is yours to do. The drive is always the truth: whichever
program wrote last is what both run with.
