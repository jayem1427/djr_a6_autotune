# Comparing tunes (A/B testing)

![Two gain sets measured back to back](screenshots/14-compare-result-1366.png)

The Compare screen answers one question with measurements instead of
feel: **of these saved sets of gains, which one follows closest on this
machine today?** It is the way to use the app on a machine that is already
tuned: your current tune is candidate A, and anything else has to beat it.

## What it does

1. Saves what is on the drive right now (a backup called "Before compare").
2. For each gain set you chose: writes it to the drive, makes one warm-up
   move that is not scored, then the axis' normal test move as many times as
   you asked, scoring each exactly the way a tune run does.
3. Does the whole thing again in the opposite order (A B, then B A), so a
   machine that is warming up does not favour whichever went first.
4. Puts the starting gains back. This happens at the end, on Stop (which ends the
   Compare for good, without a winner, also when the stop is cleared right
   away), and on an error. **Comparing never changes the tuning.**
5. Shows the candidates side by side.

![Choosing what to compare](screenshots/13-compare-setup-1366.png)

## Reading the result

| Row | Meaning |
|---|---|
| Score | The same single number a tune run minimises: following error during the move, with penalties for ringing. Lower is better. `±` is how much it moved from one move to the next |
| Following error, peak and RMS | The largest and the typical distance between where the axis was told to be and where it was |
| Torque, peak | How hard the motor worked. Much higher for the same error means a harsher tune |
| Noise at standstill | Torque noise while the axis holds still, % of rated torque (the tuner's rest noise). The ear's stand-in: on the mill, about 0.3 to 0.6 % was quiet and 2.6 to 3 % rang |
| Sensitivity peak Ms | Stability margin estimate. Lower is calmer; above about 2 is living close to the edge |
| Gains | Only the gains that differ between the candidates are listed |
| Trace | Command, following error and torque for the last move. On B, C and D the faint line is A's error |

The headline is cautious on purpose. A candidate wins only if it stayed
stable on every move **and** its score is lower by more than the
move-to-move scatter. Otherwise it says "No clear winner", which means
keep what you have. A candidate that rang or tripped the following-error
limit cannot win.

**A set much noisier at rest than the quietest set cannot win.** The limit is
the tuner's rest-noise gate with the same numbers: max(3 × the
quietest noise, 0.9 %), and never above 1.5 % (a first guess from one mill).
The quietest is taken over the start and every candidate. The start alone is
not enough: right after a tune the set on the drive is often the one that
rang, and it must not set its own bar. The start is "On the drive" when it
is a candidate; otherwise the gains on the drive are measured first (two
extra moves). A refused set is tagged *over noise limit* and the headline says why.
Reason: on 2026-12-09 Compare picked the balanced Y set (0.74 µm, 2.8 % noise)
that rang audibly; with this rule the Yaskawa-limits set (1.85 µm, 0.5 %) wins,
also when the balanced set is the one on the drive.
Engine compare holds every engine against its start the same way.

Still listen. A whine above a few hundred hertz shows in neither number (the
mill's Z axis taught this: a tune that scored better whined).

**Every scored move is saved**, with its trace and metrics, plus the result,
in `~/.local/share/djr_a6_autotune/compare/<date>_<axis>/` (the folder is
named under the result). The first mill Compare kept only the means, so its
verdict could not be checked afterwards.

**Write to drive** writes that set to the drive, after backing up what was
there. Nothing else on the screen writes gains.

## Where candidates come from

- **On the drive.** Always in the list. *Save copy* gives it a name
  ("My current tune") so it stays available after you change things.
- **Every tune run** leaves two: the gains from before it and the gains it
  found. A finished run has a **Compare with previous** button that opens this
  screen with those two chosen.
- **Hand edits** on Drive parameters each leave a backup of what was there.
- **Presets from the LinuxCNC servo tuning tab.** *Import LinuxCNC presets…* reads one
  preset file or an axis folder (on the mill:
  `~/linuxcnc/configs/ethercat_mill/config/tuning/presets/X`). Only gains
  the drive profile knows are taken; the files are not changed.
- **Export** on any row downloads it in that same preset format, to drop
  into the tuning tab's folder yourself. The app never writes there.

## A/B on a machine that is already tuned

1. Scan for drives, fill in Machine (or import your INI), arm the axis mid-travel.
2. Compare: *Save copy* of what is on the drive as *My current tune*.
3. Tune that axis, with whichever ceiling or algorithm you want to try.
4. On the finished run press **Compare with previous**, then **Run
   compare**.
5. Keep the winner. If there is no clear winner, keep your own.

To try several ideas, repeat step 3 from your own tune each time (write *My
current tune* back, tune again with other settings), then compare up to four at
once.

## Trying other tuning algorithms

Algorithms are plug-ins: `djr_a6_autotune/engine/algorithms.py` holds a
registry, and Tune > Advanced has an Algorithm choice that lists it. Today
there is the gain ladder and two variants of it made for comparing: one that
leaves speed feedforward alone, and one that holds the speed integral to the
vendors' rule ([ALGORITHM.md](ALGORITHM.md) says why each is worth a look).
A new one is a class with the same
constructor and `run()` as `OneClickTuner`; it gets the same safety checks,
backup, run record and restore for free, and its result is judged here on the
same moves as everything else. The three profiles and the Advanced options
(margin, notch on or off, feedforward on or off) already give different
candidates from the one algorithm.

## Engine compare

The second mode on this screen runs a full tune with each chosen engine,
from the same starting gains, then compares the results. Method, the
simulator bench and first findings: [ENGINES.md](ENGINES.md).

![Choosing engines](screenshots/15-engines-setup-1366.png)

## API

| | | |
|---|---|---|
| POST | `/api/axes/{axis}/backups` | `{label}`: save what is on the drive now |
| POST | `/api/axes/{axis}/backups/import` | `{path}`: read tuning-tab presets in as backups |
| GET | `/api/axes/{axis}/backups/{id}/preset` | a backup as a tuning-tab preset |
| POST | `/api/compare` | `{axis, candidates: [backup id or "current"], repeats}` -> candidates with mean metrics, scatter, last trace, `winner`, `clear`, `reason` |
| POST | `/api/head_to_head` | `{axis, repeats, contenders: [{algorithm, options?, label?}]}`: tune with each engine from the same start, then compare (see [ENGINES.md](ENGINES.md)) |
| GET | `/api/algorithms` | `[{id, name, summary}]` |
| WS | `compare.progress` | `{axis, message, step, of}` while a comparison runs |
| WS | `h2h.progress` | `{axis, message, step, of}` while a head to head runs |
