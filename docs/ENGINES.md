# Engine against engine

![Two engines head to head on the simulator](screenshots/16-engines-result-1366.png)

A tuning engine is the whole procedure that picks the gains: which loop is
raised first, by how much, when to stop, where a notch goes. This page is
about telling two engines apart with measurements, so a change to the
algorithm is kept because it wins, not because it sounds right.

There are two tools, and they are meant to be used in this order:

1. **The bench** (simulator, minutes, no hardware): every engine on eight
   simulated machines, judged by a judge that is none of the engines, with a
   move the engines never saw and two robustness probes. Cheap, so it is
   where a new idea is tried first. But the simulator is a model, so a win
   there is a *hypothesis*.
2. **The head to head** (the real machine, Compare screen): each engine tunes
   one axis from the same starting gains, then the start and every result
   are played on the same test move, back to back in both orders. This is
   the test that counts.

The engines themselves live in `djr_a6_autotune/engine/algorithms.py`. Each
has an id, a name and a one-line summary, and shows up in both tools (and in
Tune > Advanced) as soon as it is registered. A variant that changes one
setting is one line:

```python
register("ladder_notch_limit", "Gain ladder, notch kept 4 x above the speed gain",
         "...", _variant(notch_speed_ratio=4.0))
```

Rule of thumb: **one change per engine**. An engine that changes two things
and wins does not tell you which one helped.

## What makes it a fair fight

| Rule | Why | Where |
|---|---|---|
| Same start for every engine | The starting gains change where a ladder ends | bench: a fresh simulated drive per run; machine: the start is restored before each tune |
| A judge that is not an engine | An engine's own final score is measured on its own terms | bench: `Judge` in bench.py, one per plant, fixed speed and stroke; machine: the Compare move (axis' normal stimulus) |
| Several scored moves, scatter reported | One move is noise | 3 per judge on the bench, 1 to 8 per pass on the machine |
| A B C C B A order | A warming machine favours whoever goes second | machine (compare.py) |
| A warm-up move after every gain change | The first move after a write carries a transient | both |
| "Too close to call" unless the gap beats the scatter and is at least 3 % | Stops a winner being declared from noise | `winner()` in bench.py, `decide()` in compare.py |
| A held-out move | A tune can learn the test move instead of the machine | bench: a quarter of the stroke, same speed. Not yet on the machine |
| Robustness probes | A tune can win by sitting on the edge | bench only: margin (speed gain ×1.25, ×1.5, ×2 until it rings) and load ×2 |

## The bench

```
python3 -m djr_a6_autotune.bench                       # every engine, every plant
python3 -m djr_a6_autotune.bench ladder ladder_notch_limit --plants tuned-before,wrong-inertia
python3 -m djr_a6_autotune.bench --list                # engines and plants
python3 -m djr_a6_autotune.bench --out bench.json      # also keep the raw numbers
```

It needs the C core built (`bash core/build.sh`). Six engines on eight plants
take about a minute. Output is one Markdown table per plant.

The plants (simulated machines):

| Plant | What it stands for |
|---|---|
| factory | A6 from the box: speed feedforward off, factory gains |
| tuned-before | Already hand-tuned: inertia ratio set, speed FF 100 %, 37.5 Hz / Kp 60 / 10 ms (close to the mill's Y) |
| heavy | Load inertia 6 × the motor's |
| light | Load inertia 0.3 × |
| soft-mount | Mechanical resonance at 180 Hz, lightly damped |
| sticky | 5 % Coulomb friction, 3 × viscous drag |
| wrong-inertia | C00.06 says 300 % but the load is 1 ×, so every gain in Hz is really a third of what it says |
| vertical | 15 % gravity load with a brake |

Columns: the gains each engine ended on, the judge's score on the tuned move
(in-sample) and on the held-out move, overshoot, torque noise at rest, how
much margin is left, and the score with twice the load. "RINGS" marks a
move the judge called unstable.

## The head to head (real machine)

Compare screen, **Tuning engines, head to head**. Pick the axis, tick up to
three engines, press **Run head to head**. For each engine:

1. the gains from the start are written back,
2. a full normal tune runs with that engine (balanced profile), with every
   safety check a normal tune has, and shows up in History as its own run,
3. what the engine left on the drive is saved as a backup under its name.

Then the start and every result are judged as a normal Compare, and the
start is put back. Nothing changes on the drive unless you press **Keep this
one**. Stop (or Esc) ends the head to head and puts the start back.

It takes a while: one full tune per engine (a few minutes each on the mill)
plus the judging moves. The record is saved in
`~/.local/share/djr_a6_autotune/head_to_head/`.

API: `POST /api/head_to_head` with
`{axis, repeats, contenders: [{algorithm, profile?, options?, label?}]}`;
progress comes as `h2h.progress` events, the tunes as normal `tune.*`
events. The answer has the contenders (status, run id, backup id), the
Compare result and the winner.

## What the bench says so far (simulator only, 2026-12-08)

Nothing here has been checked on the mill yet. These are the questions to
take to the head to head.

- **Keeping the notch 4 × above the speed gain** (`ladder_notch_limit`) is
  the one change that wins somewhere. On *tuned-before* it scores 3.9 µm
  against 4.7 µm, keeps 6 dB of margin against 1.9 dB, and stays quiet with
  twice the load where the plain ladder rings (84 µm). On *wrong-inertia* it
  is 2.3 µm against 59 µm. In both, the plain ladder put a notch at about
  233 Hz. The simulated resonance is at 700 Hz, so this is very likely the
  700 Hz peak folded down by the 1 kHz capture (aliasing): the ladder
  notched a frequency the machine does not have, then raised the speed gain
  past it. The same thing can happen on the real drives. Everywhere else
  the two engines tie, because the limit never binds.
- **The vendor "stable" integral rule** (`ladder_vendor_integral`,
  Ti ≥ 4/(2π fv)) costs 30 to 50 % in score on most plants and buys no
  robustness the probes can see. The **critical** limit
  (`ladder_critical_integral`) rarely binds at the speed gains reached here,
  so it ties with the plain ladder.
- **Speed feedforward matters most.** Without it (`ladder_no_speed_ff`) the
  ladder stalls at the factory gain and scores about 100 × worse.
- **Weakness found in the speed feedforward trim, not fixed yet.** On the
  *heavy* plant the trim cut speed feedforward from 75 % to 5 % to meet its
  overshoot limit (about 3 µm), and the final tune scored 162 µm, far worse
  than with the feedforward left on. The overshoot allowance is too strict
  for a heavy load, or the overshoot should be left to the gain ladders or
  torque feedforward. All engines share this, so they tie there.
- **The ladder often ran out of steps** (fixed 2026-12-10: it now climbs to its cap, see [ALGORITHM.md](ALGORITHM.md#how-many-steps-a-ladder-takes)). At the time: 8 steps, 20 to 119 Hz, with margin
  left, so engines that differ only near the edge cannot differ. A longer
  ladder is a candidate engine of its own.

## Two engines from serval

[serval](https://github.com/dderg/serval) (dderg) drives A6-EC servos from a
3D-printer firmware; its tuning tools are in
[serval-dashboard](https://github.com/dderg/serval-dashboard). Two of its
methods are re-written here as engines (`djr_a6_autotune/engine/serval.py`),
so they can be tested against the ladder the same way as everything else.
No code is copied.

| Engine | What it does | Differences from serval |
|---|---|---|
| `serval_sweep` | Speed feedforward first. Then factory position gain (40 rad/s) and integral (31.84 ms), and the speed gain at 50, 65, 80 and 100 Hz. Keeps the highest step not flagged. A step is flagged when the strongest peak of the following-error spectrum in 20 to 450 Hz is 8 × the mean in 1 to 4 Hz, or the torque hits the guard | The spectrum is over the whole capture, not only the moving parts. The sweep stops at the first flagged step (serval plays them all). The usual verify still runs at the end. serval also streams torque and velocity feedforward from its planner, which this app does not |
| `ladder_measured_inertia` | Before the ladder, fits the measured torque against acceleration, velocity, the sign of velocity and a constant. Torque per acceleration plus the motor's rated torque and rotor inertia give C00.06. Writes it when it differs by more than 10 %, then runs the normal ladder | serval fits on the command's constant-acceleration plateaus. Our test move is jerk-limited and has none, so the fit uses the measured motion (command minus following error) while the axis accelerates |

**Both are bench only since mill-test** (issue #3). On the mill
`serval_sweep` left Y 9 × worse than its start (70 µm against 7.9 µm), and
`ladder_measured_inertia` wrote C00.06 = 0 % from a fit of −49 %. Neither
shows in Tune > Advanced, and `POST /api/tune` and head to head refuse them;
`python3 -m djr_a6_autotune.bench` still runs them as baselines. The
inertia step now writes only a fit that is positive, at or above the bare
rotor, strong against its residual and within 3 × of the drive's value;
anything else is logged and skipped.

The measured-inertia engine needs the motor's datasheet: Set up > axis >
**Motor datasheet** (rated torque in N·m, rotor inertia in kg·m²). Without
them it skips the step and runs as the plain ladder.

### What the bench says (simulator, 2026-12-08)

- **The inertia measurement works on the simulator.** It found 111 % where
  the load is 100 % (the drive said 300 %), 613 % for 600 %, and 167 to
  169 % for 160 %. On *wrong-inertia* the result scored 2.5 µm with the
  inertia set right, against 8 to 59 µm for the plain ladder across runs.
  On *soft-mount* it was 27 % better.
- **But a correct C00.06 makes the ladder too hot.** Where the drive had
  understated the load (factory, sticky and vertical: 100 % said, 160 %
  real), setting it right raises the real loop gain. The ladder then still
  climbs to its 119 Hz cap, and the result rings in the judge's moves and
  with twice the load. The ladder's own margin check misses it. A correct
  inertia ratio and the ladder's step limits need to be tuned together:
  that is the next engine to try, not a reason to drop the measurement.
- **serval's sweep loses on its own.** 9 to 164 µm where the ladder gets 2 to
  5 µm, because it leaves the factory position gain (40 rad/s) and integral
  (31.84 ms) in place. serval gets away with that because its streamed
  feedforward does the tracking. Its pick (100 Hz) is close to where the
  ladder ends (119 Hz), and its resonance rule never fired on these plants.
  It only wins on *heavy*, where every engine is poor because of the speed
  feedforward trim weakness above.

## Limits of the method

- The bench's simulator is one model with invented numbers. It does not
  whine, does not warm up, and its resonances are clean.
- The machine head to head has no held-out move and no robustness probes
  yet: only the axis' normal test move.
- A score cannot hear. Listen to the winner before keeping it.
- Each engine is judged on one profile (balanced) unless the API is asked
  for another.
- The simulator has noise, so one engine on one plant can end differently
  from run to run (the plain ladder on *wrong-inertia* scored 8 µm in one
  run and 59 µm in another). Run the bench more than once before trusting a
  single row.
