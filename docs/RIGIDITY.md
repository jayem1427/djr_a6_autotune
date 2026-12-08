# Rigidity presets: what does each level set?

The A6-EC has one "rigidity" number, C00.05 (stiffness level). While the
drive's own gain mode is on (C00.04 = 1 standard, 2 positioning) the drive
fills in loop gains from a table indexed by that level. In manual mode
(C00.04 = 0, which every tune run forces) the level is ignored.

The table itself could not be confirmed from the manual, so the app asks the
drive: **Drive parameters, Rigidity presets, Read out the presets**.

![Readout](screenshots/13-rigidity-readout-1366.png)

*Screenshot from the simulator. Its numbers are invented, see below.*

## What the readout does

1. Refuses unless the axis is disarmed and the drive is disabled. Nothing moves.
2. Saves a backup of every parameter ("Before rigidity readout").
3. In manual mode, writes the lowest and highest level and checks that nothing else changed.
4. For standard mode, then positioning mode: writes each level from the
   lowest to the highest and reads every parameter back.
5. Sets manual mode, restores the backup, reads everything again and
   compares. Anything that did not come back is named in red, with the
   backup to restore by hand.

The table shows only the parameters that followed the level, per mode. The
result is also saved as JSON and CSV in the data folder under `rigidity/`.
Stop ends it early; the restore still runs.

Things to know before running it on a real drive:

- The A6-EC stores every write in EEPROM, so this is about 70 level writes
  plus whatever the drive stores itself. Fine now and then, not something
  to loop.
- Arming, parameter writes, Compare and tune runs are refused while it runs.
- If the table comes back empty, the drive only applies a preset while it is
  enabled. The app will not do that for you: an enabled axis with gains
  jumping through 32 levels is how machines get hurt.
- A level the drive refuses (0 may be one) is shown as refused and the sweep goes on.

## What is known, and what is not

| Claim | Status |
|---|---|
| C00.05 is the rigidity level, 0 (softest) to 31 | StepperOnline help article. The older code here said 1 to 31. Not checked on a drive |
| C00.04: 0 manual, 1 standard, 2 positioning | StepperOnline help article |
| Two gain sets of four: C01.00 to C01.03 and C01.08 to C01.0B | Drive object dictionary, used on the mill |
| Standard mode sets the first four, positioning mode all eight | **Guess**, from how similar drives work. The readout settles it |
| Values per level | **Unknown.** A6-EC manual section 7.3 should have it; it could not be opened from the cloud session that wrote this |

One hint: the factory defaults fit simple rules. With fv the speed gain in Hz,
the first set (20 Hz) has position gain 1.5 fv, integral time 4 / (2 pi fv)
and torque filter 10 fv; the second set (35 Hz) has 1.6 fv, 5 / (2 pi fv)
and 8 fv. If the real table follows the same rules, one speed gain per level
describes it.

## The simulator's table is invented

The simulated drives (`core/src/sim/rd_sim.c`, `bus/fake.py`, the demo
service) answer with a made-up table so the feature can be tested: the rules
above, with the speed gain stepping 15 % per level and 20 Hz at level 12.
Do not read anything about the real drive from it. The C simulator also
refuses level 0, to exercise the "refused" row.

## For other drives

A drive profile opts in by naming `stiffness_level` and `auto_modes` in its
`TuningMap` (see `drives/a6ec.py`). API: `POST /api/axes/{axis}/rigidity`,
progress as `rigidity.progress` events. The logic is `djr_a6_autotune/rigidity.py`.

Sources: [StepperOnline: How to eliminate vibration in A6 servo motors](https://help.omc-stepperonline.com/hc/s/articles/how-to-eliminate-vibration-of-a6-servo-motor),
[A6-EC manual](https://files.omc-stepperonline.com/A6-EC_Series_Servo_Drive_Manual_72c14248.pdf) (chapter 7, not re-read).
