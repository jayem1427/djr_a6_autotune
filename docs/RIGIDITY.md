# Rigidity presets: what does each level set?

The A6-EC has one "rigidity" number, C00.05 (stiffness level). While the
drive's own gain mode is on (C00.04 = 1 standard, 2 positioning) the drive
fills in loop gains from a table indexed by that level. In manual mode
(C00.04 = 0, which every tune run forces) the level is ignored.

The table for the A6-EC is measured and printed below. You do not need to
read it out again. The readout is kept for a new drive model or firmware:
**Drive parameters, Developer tools (closed by default), Rigidity presets,
Read out the presets**.

## The A6-EC table (measured)

Read from a real drive (firmware `AS715N_sAxis_V0.10`) on 2026-12-09, with
the drive disabled. Every level follows three rules, where fv is the speed
gain in Hz:

- position gain = 1.6 × fv (rad/s)
- integral time = 5 / (2π × fv), so 31.84 ms at 25 Hz
- torque filter = 8 × fv, capped at 3200 Hz

Level 0 is refused by the drive, so the range is 1 to 31. The first gain set
(C01.00 to C01.03):

| Level | fv (Hz) | Kp (rad/s) | Ti (ms) | Torque filter (Hz) |
|---|---|---|---|---|
| 1 | 2 | 3.2 | 397.95 | 16 |
| 2 | 2.5 | 4 | 318.36 | 20 |
| 3 | 3 | 4.8 | 265.3 | 24 |
| 4 | 3.5 | 5.6 | 227.4 | 28 |
| 5 | 4.5 | 7.2 | 176.87 | 36 |
| 6 | 6 | 9.6 | 132.65 | 48 |
| 7 | 7.5 | 12 | 106.12 | 60 |
| 8 | 9 | 14.4 | 88.43 | 72 |
| 9 | 11 | 17.6 | 72.35 | 88 |
| 10 | 14 | 22.4 | 56.85 | 112 |
| 11 | 18 | 28.8 | 44.22 | 144 |
| 12 (factory) | 25 | 40 | 31.84 | 200 |
| 13 | 30 | 48 | 26.53 | 240 |
| 14 | 35 | 56 | 22.74 | 280 |
| 15 | 40 | 64 | 19.9 | 320 |
| 16 | 50 | 80 | 15.92 | 400 |
| 17 | 60 | 96 | 13.27 | 480 |
| 18 | 75 | 120 | 10.61 | 600 |
| 19 | 90 | 144 | 8.84 | 720 |
| 20 | 115 | 184 | 6.92 | 920 |
| 21 | 140 | 224 | 5.69 | 1120 |
| 22 | 170 | 272 | 4.68 | 1360 |
| 23 | 210 | 336 | 3.79 | 1680 |
| 24 | 250 | 400 | 3.18 | 2000 |
| 25 | 280 | 448 | 2.84 | 2240 |
| 26 | 310 | 496 | 2.57 | 2480 |
| 27 | 340 | 544 | 2.34 | 2720 |
| 28 | 370 | 592 | 2.15 | 2960 |
| 29 | 400 | 640 | 1.99 | 3200 |
| 30 | 450 | 720 | 1.77 | 3200 |
| 31 | 500 | 800 | 1.59 | 3200 |

The second gain set (C01.08 to C01.0B) depends on the mode:

- **Standard (C00.04 = 1):** the same rules, about two levels stiffer than
  the first set (level 12: 35 Hz, 56 rad/s, 22.74 ms, 280 Hz).
- **Positioning (C00.04 = 2):** the same speed gain and torque filter as the
  first set, the integral switched off (512 ms), and the position gain of the
  Standard second set.

Speed feedforward and gain switching do not follow the level. The full table
for both modes is in the field data log,
[issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2#issuecomment-7575272423).

How it compares with a tune: on the mill, Y tuned to 86.6 Hz and X to 150 Hz
(near levels 18 to 20 by speed gain), but both with a 3 ms integral, which the
presets only reach at level 24 and up. A high level on an enabled drive is
also loud: the torque filter at 8 × fv lets kilohertz encoder noise through,
which is the "airhorn" heard when a high level was tried.

![Readout](screenshots/13-rigidity-readout-1366.png)

*Screenshot from the simulator. Its numbers are invented, see below.*

## Why the presets do not suit most machines

The presets are a safe place to start, not a tune. From the table and the
mill's results (one machine, X and Y):

- **One knob.** Position gain, integral time and torque filter move together.
  The tuned axes sit near levels 18 to 20 by speed gain (Y 86.6 Hz, X 150 Hz)
  but use a 3 ms integral, which the presets only reach near level 24. Their
  position gain is 2.4 × fv, where the presets use 1.6 × fv.
- **No feedforward.** Speed feedforward does not follow the level.
- **The torque filter rises with the level.** At 8 × fv, high levels pass
  kilohertz encoder noise into the motor (the "airhorn").
- **Nothing reacts to the machine.** The table has no notch and no knowledge
  of resonances or of the load.
- **Coarse steps.** From one level to the next, fv changes by about 11 to 29 %.

Guess, not confirmed by StepperOnline: the three rules look like textbook
cascade-loop rules rather than values measured on a load. The open questions
are in [QUESTIONS.md](QUESTIONS.md#questions-for-stepperonline).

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
| C00.05 is the rigidity level, 1 (softest) to 31 | Measured: the drive refuses 0 |
| C00.04: 0 manual, 1 standard, 2 positioning | StepperOnline help article |
| Two gain sets of four: C01.00 to C01.03 and C01.08 to C01.0B | Drive object dictionary, used on the mill |
| Standard mode sets all eight, positioning mode seven (its 2nd integral is fixed at 512 ms) | Measured |
| Values per level | Measured, table above |

The factory defaults gave the first hint at these rules. With fv the speed gain in Hz,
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
