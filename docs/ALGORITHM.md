# The tuning algorithm, and where it comes from

What the gain ladder does in each step, the number behind each step, and the
book, paper or drive manual that number rests on. Where a number is our own
rule of thumb with nothing behind it, this page says so.

Read this first:

- Everything here has run on the two simulators only. The ladder itself is a
  port of the tuner that tuned the Lemontart mill's X and Y on 2026-11-27;
  the speed feedforward steps are new and have not touched a real drive.
- The method is a careful version of what a person does by hand with a drive
  manual open: raise a gain until the axis rings, back off, move to the next
  loop. That procedure is in every servo vendor's manual and in Ellis's book.
  It is not a new control method and nothing here is claimed to be optimal.
- The code is `djr_a6_autotune/engine/tuner.py`; the numbers are fields of
  `OneClickConfig` in `engine/config.py`. Field names are given in `code`.

## The loop being tuned

The A6-EC (like every drive of its kind) is a cascade: a proportional
position loop outside a proportional-integral speed loop outside the current
loop, with two feedforward paths taken from the position command.

```
                      speed FF (C01.14 %, filter C01.15)
                ┌──────────── d/dt ─────────────┐
                │                               ▼
command ──┬──► (+) ─► Kp ──────────────────► (+) ─► speed PI ─► notch, filter ─► motor
          │     ▲ −   C01.00 rad/s               ▲ −   C01.01 Hz, C01.02 ms
          │     │                                │
          │   position                         speed
          └──► d²/dt² ─► torque FF (C01.17 %) ─────────────────────► (added to torque)
```

This structure, and tuning it from the inside out (speed loop first, then
position loop), is the subject of Ellis [1] and of the manual-tuning
chapters of the drive manuals [5] [6] [8].

## The steps at a glance

| Step | What it does | Number | Basis |
|---|---|---|---|
| Travel check | Creep the whole test stroke out and back once, before anything is written | `sweep_feed`: a tenth of the test speed, at most 300 units/min | Ours. See "Travel check" |
| Baseline | 1 warm-up move, then 3 scored moves. Their spread sets the smallest change that counts | `noise_k` 2 × spread, at least 3 % | Ours. Plain repeat-measurement practice |
| Score | peak + 2 × RMS of following error over the move | `SCORE_RMS_WEIGHT` 2 | Ours. See "The score" |
| Speed feedforward, first pass | Step toward zero lag at steady speed | 25 points per step, limit 100 % | Physics of the loop [2]; start at 100 % [7]; overshoot [3] |
| Speed gain ladder | × 1.15 per step until the axis rings or reaches the ceiling | `speed_step_ratio` 1.15, ceiling `speed_gain_max_hz` 120 Hz | Raise-until-it-rings is standard [1] [4] [5]. The step size is ours |
| Margin | Settle at 0.5 × the first ringing gain | `margin_ratio` 0.5 (6 dB) | Ziegler and Nichols: 0.5 and 0.45 of the ultimate gain [9] |
| Speed gain cap | At most a quarter of the torque filter cutoff | `speed_vs_filter_cap` 0.25 | Vendor rule [5] |
| Notch | One notch on a clear resonance, then try the ringing gain again | 40 to 500 Hz, width 5 %, depth 10 % | Notches for resonance are standard [1] [5]. The width and depth are ours |
| Position gain ladder | × 1.2 per step toward 2 × the speed gain, never past 2.4 × | `pos_to_speed_ratio` 2.0 | Vendor rule is 1.57 × [5]. Ours is above it. See "Position gain" |
| Integral ladder | Integral time × 0.7 per step while RMS improves, floor 3 ms | `integral_step_ratio` 0.7, `integral_min_ms` | Lower-until-it-stops-helping is standard [4] [5]. The fixed floor is ours, is the weakest number here, and on a slow axis breaks the vendor's hard limit [5] |
| Speed feedforward, trim | Strict overshoot limit, then the filter one step either way | 3 µm past the target | Overshoot is the known cost of speed feedforward [3] |
| Torque feedforward | × 1.15 up, else down, only if the drive has it on | `ff_step_ratio` 1.15 | Acceleration feedforward [3] [10]. Step size is ours |
| Verify | Final move plus 1 s at rest. Back off 25 % once, else restore | `backoff_ratio` 0.75 | Ours |
| Sensitivity peak Ms | Measured on every move, reported, not used to decide | `ms_max` 0 (off) | Ms 1.2 to 2.0 [11] [12]. See the warning under "Ms" |

## Travel check

The app does not home, so it only knows the travel window the user typed in.
If that window reaches past a real end stop, the first fast test move would
be the one to find out. So before the baseline, and before a single
parameter is written, the tuner creeps the whole test stroke out and back
once.

- **Speed:** a tenth of the test speed, at most 300 units/min (`sweep_feed`
  sets it). On the mill's default 8 mm stroke that is 4.7 mm/s and about 4 s.
- **What stops it:** the core's stall detector (`CORE.md`, "Obstruction"),
  which on the simulator finds a hard stop with the command less than 0.3 mm
  past it, and a following-error limit of three times the position-loop lag
  at that speed (v / Kp) plus 0.02, at least 0.05 (`sweep_ferr`). The limit
  is a backstop; it is loose on purpose so that a soft, untuned loop passes.
- **If anything stops it, the run ends.** The message says where
  ("travel check stopped at +3.98 mm from the start") and whether the axis
  hit something or just could not follow. Nothing has been changed, and the
  blocked drive has been switched off so it is not left pushing.
- The trace is saved with the run (`NN_sweep.csv`: following error, torque
  and position), and the journal has the mean and peak torque of each
  direction. That is the friction and gravity along the stroke, measured
  for free.

`sweep_enabled` false skips it. Do that only for a stroke you have just
checked another way.

After the travel check, a move that hits something is still caught: the
core latches an obstruction, and the tuner treats that as a machine fault,
not as a tuning step. It puts the starting values back and stops. It never
retries a move that ended in an obstruction. (Before this, a crash that
tripped the following-error limit counted as "this gain was unstable", and
the ladder would have tried the same stroke again with a lower gain.)

The verify points of `verify_offsets` are outside the checked stroke and are
not swept. All of this is ours; the tests are
`tests/core/test_travel_check.py`.

## Speed feedforward

### Why it comes first

A proportional position loop can only make the motor move by being behind.
At a steady speed *v* it trails the command by

    lag = v / Kp

which is the textbook steady-state error of a type 1 system following a ramp
[2]. With the A6's factory position gain of 30 rad/s, an axis moving at
30 mm/s is 1 mm behind. Speed feedforward adds the commanded speed straight
to the speed loop's input, so the position loop no longer has to ask for it:

    lag = v × (1 − FF/100) / Kp

At 100 % the steady-speed lag is zero. Yaskawa prints the first formula
as the way to work out the position error ("Position Error = Motor Speed /
Pn102") [16]; Panasonic's manual has the second for its own speed
feedforward gain [6].

That lag does more than spoil the tracking number. It hides the speed loop.
On the simulated factory drive (speed feedforward off), raising the speed
gain from 20 Hz to 119 Hz changed the score by 0.5 %: the following error is
all lag, and the lag depends on Kp only. The old ladder took one step, saw
no improvement, and left the speed gain at 20 Hz. With feedforward at 100 %
the same change improved the score 5.3 times. So the tuner brings speed
feedforward up before it starts on the gains. (The mill never showed this
because its drives were already at 100 %.)

| Simulated factory A6, same plant | Speed gain found | Score vs baseline |
|---|---|---|
| Ladder without the speed feedforward steps | 20 Hz (unchanged) | 37 % better |
| Ladder with them | 119 Hz | 99.8 % better |

These two runs are `tests/core/test_tune_speed_ff.py`.

### What the first pass does

1. If the drive has speed feedforward off (C01.13 = 0), switch it on at 0 %,
   so the switch itself changes nothing. `speed_ff_switch_on` false forbids
   this, and then a drive that has it off is left alone.
2. Measure the lag at steady speed (`cruise_lag`: mean following error over
   the constant-speed part of each leg).
3. Work out the feedforward at which that lag would be zero. The lag is a
   straight line in FF, so one measured point and the slope −v/(100 Kp)
   give the answer; from the second step on the line comes from the last two
   measured points (the secant method). The step is limited to 25 points
   (`speed_ff_step_pct`) and the value to 100 % (`speed_ff_max_pct`).
4. Keep the step if the error while moving improved by more than the noise
   bar, the axis is stable and it is not too loud at rest (the rest-noise
   gate below). Otherwise put the previous value back and stop. The log
   gives the change in score while moving with its sign, so a minus is less
   error ("score while moving -19.5 %").

Yaskawa is more careful than we are about how far to go: "Too high value may
cause the machine to vibrate. For ordinary machines, set 80% or less" [16].
The tuner goes to 100 % when the measured overshoot allows it (the mill has
run at 100 % since July). To follow Yaskawa's advice instead, set
`speed_ff_max_pct` to 80.

Kollmorgen's procedure starts velocity feedforward at unity ("Set Velocity
feed forward to unity") and tunes the rest around it [7]. We arrive at the
same place in steps because every write is stored in the drive and every
move is on a real machine.

### Overshoot, and why there are two passes

Ellis on velocity feedforward: "The primary shortcoming, however, is that it
induces overshoot" [3]. The speed loop cannot follow its input instantly, so
at the end of a move the feedforward has already asked for speed that the
position loop then has to take back. How much depends on the speed loop: on
the simulated drive, 100 % feedforward overshot 0.145 mm with the speed gain
at 20 Hz and 0.0004 mm once the gains were tuned.

So the limit is applied in two stages:

- **First pass**, loops still soft: the axis may end a move past the target
  by up to 25 % of the lag the pass started with
  (`speed_ff_first_pass_overshoot`), on top of the strict limit. This is a
  test move in free air inside the travel the user set; the ladders that
  follow are what remove the overshoot.
- **Trim**, after the ladders: the strict limit applies. The axis may end a
  move at most 0.003 units (3 µm on a mm axis, `speed_ff_overshoot_max`)
  further past the target than it did before the tuner touched feedforward.
  If it does, feedforward comes down 10 points at a time until it does not.
  If there is still lag, it goes up again by the same secant rule. A step
  that overshoots is tried once more at half size.

Overshoot is measured for 0.3 s after the command stops, on every leg
(`engine/tracking.py`).

Yaskawa's own guided tuning has the same two stages in the same order:
raise the feedforward level to shorten the move ("overshooting and
vibrations will occur if" it goes too far), then raise the feedback level
because "Overshooting will be reduced if the FB LEVEL is increased", and
place a notch if vibration appears on the way [16].

The trim also tries the feedforward filter (C01.15, a low-pass cutoff in
Hz): one step of × 2 up, and if that does not help, one step down, within
100 to 1250 Hz. A higher cutoff delays the feedforward less. The vendor
manuals describe the filter as the cure for noise and overshoot from the
feedforward and give no rule for its value [5] [6]; the search and its
bounds are ours.

What the literature would add: Ellis pairs velocity feedforward with
acceleration feedforward, which "eliminates the overshoot caused by velocity
feed forward without reducing loop gains" [3], and the motion-control
literature builds feedforward from acceleration, velocity and jerk terms
together [10] [13]. The A6's torque feedforward is the acceleration term.
The tuner adjusts it only when it is already on. Switching it on needs a
correct inertia ratio (C00.06), which this app cannot yet measure. That is
the next step worth taking.

### Lower test speed on a drive with no feedforward

With feedforward off, the lag itself can reach the following-error stop. The
tuner predicts v/Kp before the first move and lowers the test speed until
the lag is at most 60 % of the abort limit (`lag_feed_ratio`). The journal
says so. Yaskawa sizes its position error alarm the same way round: the
alarm level should be 1.2 to 2 times speed / Kp [16], or 2.0 times in the Σ-7 manual [5]; 60 % is
a factor of 1.67. A drive that already has feedforward keeps the full speed.

## One setting: the speed gain ceiling

Until 2026-12-27 a run picked one of three profiles. They ran the same
algorithm and differed only in ten numbers: the ceilings (speed gain
120 / 200 / 400 Hz, position gain 250 / 400 / 800 rad/s, torque filter
1000 / 1600 / 3200 Hz, integral floor 3 / 3 / 1 ms), how hard the ladder
pushed (step × 1.15 / 1.25 / 1.4, 4 / 3 / 2 % needed to keep climbing,
margin 0.5 / 0.55 / 0.65) and the rest-noise gate (3 × and 0.9 %, 5 × and
1.5 %, 8 × and 2.5 %).

On the mill only the ceilings and the gate decided the result. X from
factory stopped at the Conservative ceilings. Balanced on Y climbed to 200 Hz
and rang, because its looser gate let it through. So the profiles were
replaced by one number:

- **Every setting is the old Conservative value**, including the step size,
  the margin and the rest-noise gate.
- **Speed gain ceiling** (`speed_gain_max_hz`, default 120 Hz, Tune >
  Advanced, `--ceiling` on the command line). The position gain ceiling
  (× 250/120, about 2.08) and the torque filter ceiling (× 1000/120, about
  8.3) follow it unless they are set too (`follow_ceiling` in
  `engine/config.py`). The old profiles kept the same ratios.
- **Raising the ceiling does not loosen anything else.** The gate still
  stops a step that is loud at rest, so a raised ceiling only helps an axis
  that is quiet up there.

A saved run that names a profile is read with that profile's numbers
(`LEGACY_PROFILES`), so feedback and re-tune limits from older runs stay
right. `REVERT:` the git history of `engine/config.py`.

## Speed gain: the ladder and the margin

Raising the speed loop gain until the axis rings, then backing off, is the
procedure in the manuals and in Ellis. Yaskawa: "Increase the Speed loop
gain (Pn100) and reduce the speed loop integral time constant (Pn101) as far
as possible within the range that does not cause machine vibration", then
"return the settings about 10% to 20%", and only then raise the position
loop gain; the order to change things in is torque filter, speed gain,
integral, position gain [5]. Ellis: the gain goes "as high as possible
without causing overshoot", then "reduce the gain slightly" [4]. StepperOnline
support's version for this drive, as passed on by a user: raise C01.01
"until slight noise or vibration occurs, then back it off by 15–20%" [8].

The tuner's version:

- **× 1.15 per step** (1.2 dB). Ours. Smaller steps find the edge more
  finely and cost more moves. Yaskawa's guideline for a person at the
  machine is "approximately 5% each" [5].
- **Ringing** is decided from the spectrum of the following error: a peak
  four times above the noise floor, or 35 % of the energy at high frequency,
  or a decaying oscillation. All thresholds are ours, tuned on the mill.
- **0.5 × the first gain that rang** (6 dB below it). The old profiles used
  0.5, 0.55 (5.2 dB) and 0.65 (3.7 dB).

Where 0.55 sits: Ziegler and Nichols set a proportional controller at 0.5 of
the ultimate gain (the gain of steady oscillation) and a PI controller at
0.45 [9]. Åström and Hägglund showed that those rules are on the aggressive
side: they "give too aggressive tuning, which does not give robust
closed-loop systems" [11]. Two things make our number more cautious than it
looks and one makes it less:

- More cautious: we stop at the first sign of ringing, which comes before
  steady oscillation, so our "first ringing gain" is below the ultimate
  gain.
- Less cautious: the ladder only tests every 1.25 ×. The real edge is
  somewhere between the last quiet step and the ringing one, so the margin
  to the real edge is between 3.3 and 5.2 dB.
- More cautious than hand tuning: the manuals' 15 to 20 % back-off is 1.4 to
  1.9 dB.

The cap at a quarter of the torque filter cutoff is the vendors' rule that
the torque filter should sit at least four times above the speed loop:
"Adjusted value for stable control: Pn401 [ms] ≤ 1000 / (2π × Pn100 [Hz] ×
4)", with "× 1" as the critical value [16].

Something better exists. Åström and Hägglund's relay method finds the
ultimate gain and frequency from a small controlled oscillation, with no
ladder and no ringing at full gain [14]. It needs a way to inject a
switching torque, which on this drive means mapping the torque offset object
0x60B2. That is planned, not built.

## Notch

When a ladder step rings with one clear peak between 40 and 500 Hz, the
tuner places one notch on it (notch 3: the drive's adaptive notch owns 1 and
2), retries the same gain, and removes the notch again if it did not help.
Notch filters for mechanical resonance are standard practice [1] [5] [16].
The fixed width (5 %) and depth (10 %) are ours. The cost of a narrow notch
is in the manual: "A higher Q value produces a sharper notch and phase
delay" [16].

One vendor limit the tuner does not respect: "Critical gain: Pn409 [Hz] >
4 × Pn100 [Hz]", the notch must sit more than four times above the speed
gain [5]. The tuner places a notch anywhere from 40 to 500 Hz and then keeps
climbing; a notch at 180 Hz with the speed gain at 60 Hz is inside that
limit. A notch that close to the loop takes phase from it.

## Position gain

The ladder climbs × 1.2 per step toward 2 × the speed gain in Hz, and never
past 2.4 ×, with the same ring test and margin.

Yaskawa gives two limits [5]. "Stable gain: Pn102 [/s] ≤ 2π × Pn100/4
[Hz]", which is 1.57 × the speed gain in Hz: the position loop a quarter as
fast as the speed loop. And "Critical gain: Pn102 [/s] < 2π × Pn100 [Hz]"
(6.28 ×), past which "operation will become more unstable"; the manual says
"Always stay within the critical gain conditions". The reason for keeping
the loops apart is in the same section: "the response characteristic must be
increased more with the inner loops. If this relationship is not maintained,
the response characteristic will suffer and vibration will occur more
easily". The
A6's own factory values follow it: 30 rad/s with 20 Hz, and 56 with 35
(ratios 1.5 and 1.6). Yaskawa ships at a ratio of 1.0 (40 /s with 40 Hz)
[16]. Our target of 2.0 is a third as fast, and the cap of
2.4 is above the stable rule by half and well inside the critical one. The
mill's X and Y both ended at 2.4.

This is a heuristic that runs hotter than its source. What protects it is
that each step must be stable and must improve the score. A change worth
testing: with speed feedforward at 100 % the position gain no longer has to
carry the tracking, so a ratio of 1.57 should cost little and buy margin.
Set `pos_to_speed_ratio` to 1.3 (the cap is 1.2 × that) and judge it on the
Compare screen.

## Speed integral

Integral time is shortened × 0.7 per step while the RMS error improves by
0.5 % and the peak does not get more than 10 % worse, down to a floor of
3 ms.

Shortening the integral until it stops helping is the manual procedure [4]
[5]. The floor is where this algorithm is weakest. Yaskawa ties the integral
to the speed gain, again with two limits [5]: "Stable gain: Pn101 [ms] ≥
4,000/(2π × Pn100 [Hz])" and "Critical gain: Pn101 [ms] > 1,000/(2π × Pn100
[Hz])". Its worked example: 40 Hz gives 15.92 ms. The A6's
factory values are exactly that rule: 31.84 ms = 4 / (2π × 20 Hz), and the
second gain set's 22.74 ms = 5 / (2π × 35 Hz). Yaskawa's own factory values
fit it too: 40 Hz with 20 ms is 5 / (2π × 40 Hz) [16]. Against it:

| Axis (mill, 2026-11-27) | Speed gain | Integral found | Stable: at least | Critical: more than |
|---|---|---|---|---|
| X | 150 Hz | 3 ms | 4.2 ms | 1.1 ms |
| Y | 37.5 Hz | 3 ms | 17 ms | 4.2 ms |

X sits between the two limits. Y's integral is nearly six times stronger
than the stable rule and is past the critical one, the limit the manual says
never to cross. An integral that strong costs phase margin and shows as
low-frequency hunting or overshoot under cutting load, which the unloaded
test move cannot see. It may still be fine: Yaskawa's limits assume the
inertia ratio is set correctly ("require that the setting of Pn103 ... is
correctly set for the actual machine"), and the "Hz" of C01.01 is only the
true bandwidth when C00.06 is right. But it is the first thing to check on
the machine.

The rule is available now as an option, off by default so that the default
is still what ran on the mill: `integral_floor_k` 4 holds the integral time
at or above the stable limit 4 / (2π × speed gain), and 1 holds it at the
critical limit. It is also a ready-made variant on the
Tune screen ("Gain ladder, integral held to the vendor rule") so the two
results can be put side by side on the Compare screen.

## The score

    score = peak |following error| + 2 × RMS following error

over the test move from its second cycle on (see below), lower is better. Ours. The control literature
scores a response with one integral of the error (IAE, ISE, ITAE) [11]; we
mix the worst case and the average because both matter on a machine tool,
and the weight of 2 has no source. Scores are only compared within one run,
on the same move.

The feedforward steps use two extra numbers from the same capture: the error
while the command is moving, and the overshoot after it stops.

### The first cycle is not scored

Each measurement plays the test move three times. The score, and every
number a step is accepted on, comes from the **second cycle on**. Whether the
axis rings is still judged on the whole capture.

Why: every gain write disables the drive and enables it again. On the first
move after an enable the speed integrator starts from zero against static
friction, and the following error spikes about 40 ms into the move. The
baseline follows a warm-up move, so it has no such spike. On the mill's X
axis, started from rigidity level 15 (40 Hz, 64 rad/s, 19.9 ms), this hid
every improvement and the tuner gave up with "no change":

| Capture | Cycle 1 peak | Cycle 2 | Cycle 3 |
|---|---|---|---|
| Baseline, 40 Hz | 26 µm | 23.1 | 23.1 |
| Speed gain 46 Hz | 33 µm | 21.4 | 21.4 |
| Position gain 76.8 rad/s | 34 µm | 20.8 | 20.3 |
| Same gains as the baseline, measured last | 38 µm | 23.0 | 22.6 |

With a fast integral (3 ms) the spike is small, so runs from an already
tuned axis did not show it. Switch: `score_skip_first_cycle`. No source: this
is from our own data (run `20261209_235120_X` in
[issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2)).

## Rest noise: the tuner's ear

The tuner samples at 1 kHz and scores following error, so it cannot hear a
hiss or a whine. On the mill's Y axis the balanced profile reached 200 Hz
and 387 rad/s with every step "stable", and the axis rang audibly.

Every capture already holds the answer. While the command stands still, the
torque should be smooth. The tuner takes the sample-to-sample torque
difference during those standstills (80 ms after each stop is left out) and
reports its standard deviation divided by √2, in % of rated torque. Slow
changes (holding against gravity, friction settling) cancel out. Noise above
500 Hz folds down and is still counted, so a tone the capture cannot place
in frequency still raises the number.

| Mill, 2026-12-09 | Rest noise | By ear |
|---|---|---|
| Y, old gains (37.5 Hz / 90 rad/s) | 0.25 % | quiet |
| Y, conservative (86.6 / 208) | 0.7 % | "a little ringing" |
| X, its accepted tune (150 / 360) | 0.9 to 1.3 % | accepted |
| Y, balanced (200 / 387) | 2.6 to 2.9 % | audibly ringing |

**The gate.** The baseline's rest noise is measured first. A speed gain,
position gain or integral step whose rest noise is above
max(ratio × baseline, floor) is refused, and that ladder stops one step
lower: 3 × and 0.9 %, whatever the speed gain ceiling (the old Balanced
profile used 5 × and 1.5 %, Aggressive 8 × and 2.5 %). `rest_noise_max_ratio = 0` switches it off. A re-tune from
feedback adds `rest_noise_max_pct`, a fixed cap in %: the limit is then the
lower of the two, so it does not grow when the next baseline is louder.

These numbers come from one mill and one evening. They are a first guess
and need more machines. The noise of every step is in the journal
(`noise=` in each measurement line), so they can be checked afterwards.

Speed feedforward steps and speed FF filter steps go through the same gate
(since mill-test): a step that tracks better but is too loud at rest is put
back, and the log says "rejected" with the noise. Compare and Engine
compare use it too, with the same numbers
([COMPARE.md](COMPARE.md)).

## Ganged axes: one set of gains, and the racking gate

On a gantry (one axis, two drives) both drives always get the same gains.
Two motors on one beam with different loops fight each other through the
beam. Every write goes to both drives and both are read back. If the two
hold different values afterwards, for any tuning value and not only the one
just written, the step stops with an error and the run puts back its
baseline. That also catches a value changed on one drive while the tune
runs.

If the two drives start with different gains, the tuner first gives both the
softer set: the one from the drive with the lower speed gain, and the
tighter of the two 0x6065 windows. It takes a backup of both drives before,
the summary says so, and Restore previous gains goes back to that backup.

Each move is scored on the worse side (higher following error RMS). Rest
noise is measured on both sides' torque and the louder one is judged,
whichever side gave the score. The standstill check before a run does the
same, with the same measure. If a parameter write lands on one drive and
fails on the other while the pair is enabled, both drives are switched off
before the error is reported. Each move also records its **racking**: how far the two sides moved
apart during the move, peak and RMS, in axis units.

**The gate.** The baseline's racking peak is measured with the baseline
repeats. A step whose racking peak is above
baseline + max(2 × spread, ratio × baseline, floor) is refused like a step
that is too loud at rest: it is put back and that ladder stops one step
lower. It is not ringing, so no notch is tried and no margin back-off is
taken. Ratio 0.5, floor
0.002 mm, always. `racking_gate_ratio = 0` switches it off. The
real-time core still stops the bus at the axis' `racking_limit`, and halves
that limit during the slow travel check.

These numbers are a first guess from the simulator's gantry (`sim://gantry`,
a 90 Hz twist mode). No real gantry has been tuned with it yet.

## Torque filter

The torque filter (C01.03) smooths the torque command. A filter close to the
speed loop's bandwidth adds phase lag and makes the loop ring, so the speed
gain is kept at or below a quarter of the filter (`speed_vs_filter_cap`
0.25, a vendor rule). A filter far above it passes encoder noise into the
motor: hiss, or the "airhorn" of the drive's high rigidity levels (their
filter is 8 × the speed gain, [RIGIDITY.md](RIGIDITY.md)).

The tuner used to leave the filter where it found it, so the filter alone
decided how far the speed gain could go. On the mill's X the tuned 150 Hz is
exactly its 600 Hz filter / 4, and a true rigidity-level-15 start (320 Hz)
would stop at 80 Hz.

Now the filter follows the speed gain. When a speed step needs more room,
the filter is raised in the same write to **6 × the new speed gain**: more
than the 4 × minimum, for phase margin, and less than the presets' 8 ×, for
less noise. It is never lowered below where it started, and never raised
above its ceiling: 1000 Hz at the default 120 Hz speed gain ceiling, and
8.3 × a raised one (`torque_filter_max_hz`). A step that is reverted puts the filter
back with it, and the rest-noise gate above judges the noise a higher filter
lets through. `torque_filter_max_hz = 0` restores the old behaviour.

On the simulator, raising the filter to only 4 × let the ladder reach 200 Hz
on the factory plant and ring (seen by the neutral judge, not by the tuner);
6 × was stable on the factory, tuned-before and soft-mount plants. Not yet
run on the machine.

## How many steps a ladder takes

A ladder takes as many steps as it needs to reach its cap, up to 20
(`ladder_steps_limit`). Before, it stopped after 6 (conservative) or 8
steps wherever it was. That is why Y's conservative run ended at exactly
86.6 Hz (37.5 × 1.15⁶), and why a factory drive (20 Hz) could not get past
46 Hz in one run. What stops a ladder now is its cap, a step that rings, a
step that is too loud at rest, or two steps in a row that do not help.

## Ms (sensitivity peak)

Every move also yields |error / command| against frequency, and its peak is
shown as Ms. For a loop with feedback only, that ratio is the sensitivity
function, and its peak bounds both margins at once: gain margin ≥ Ms/(Ms−1)
and phase margin ≥ 2 asin(1/(2 Ms)), so Ms = 2 guarantees 6 dB and 29° [12].
Åström and Hägglund recommend 1.2 to 2.0 and design for 1.4 [11].

Warning: as soon as feedforward is on, error / command is no longer the
sensitivity function. Feedforward shrinks the error without changing the
loop, so the number drops (0.13 on the tuned simulator; a real sensitivity
peak is never below 1) while the margins stay what they were. That is why
`ms_max` is 0 and the number is reported only. Do not set a bound on it for
a drive that uses feedforward. A true Ms needs a disturbance injected inside
the loop (torque offset 0x60B2 again).

## Interpolation (two-axis contour) measurement

**This version only measures. It writes nothing to a drive.** Code:
`engine/contour.py`. The numbers below are unverified on the mill.

**Why.** Single-axis tuning makes each axis follow its own command. It does
not make two axes lag by the same amount. At steady speed an axis trails its
command by a time τ. On a 45° line or a circle at path speed v, two axes with
different τ leave the path by about

    contour error ≈ v × |τx − τy| / 2

A 1 ms difference at 50 mm/s is 25 µm. Issue #10 predicts 9 to 19 µm between
X and Y on the mill from their speed feedforward filters. That is a
prediction, not a measurement.

**The moves.** All start and end at rest on the armed point. The speed along
the path is the same S-curve the single-axis move uses.

| Move | Shape | Scored |
|---|---|---|
| Diagonal +45°, −45° | Out and back. One leg is as long as the single-axis stroke, so each axis moves stroke / √2 | The steady-speed part of each leg |
| Circle, both directions | Radius = half the stroke, through the start point, centre along the first axis. Up to speed within a quarter turn, two full turns, then slows down and ends on the start | The two full turns |

They run at three feeds: the single-axis test feed, half and double. Before
that, each shape is traced once at a tenth of the top feed with nothing
scored (the two-axis travel check). Both circle directions cover the same
points, so one slow turn does for both.

A vertical axis never goes below its start: the circle's centre is put above
the start on that axis, and the −45° diagonal sends the other axis backwards
instead.

**Limits.** Speed, acceleration and jerk of each axis are measured on the
final per-cycle targets and must stay under 80 % of that axis' limits. A
circle adds v²/R of acceleration and v³/R² of jerk, so a feed that does not
fit is lowered, and the run says so. On a short stroke the double feed is
often not reachable; the move then runs at what it can reach. A feed factor
that ends up within 5 % of a feed already in the plan is dropped, with a
note.

**Room to stop.** A stop mid-path ramps each axis down on its own, so the
tool leaves the path. From every sample each axis needs v²/(2a) more in the
direction it is moving, and all of that must be inside the travel window.
If not, the feed is lowered, then the shape is made smaller. The Tune panel
shows the resulting box per axis before Start: both axes move at once,
so the tool sweeps an area, not a line.

**What is measured** (from commanded and measured position of both drives,
same capture rows):

| Number | How | Tells you |
|---|---|---|
| Contour error, peak and RMS | Distance from the measured point to the commanded path. Needs no time alignment between axes | The headline |
| Lag time per axis, τ | Mean following error at steady speed / axis speed, on the diagonals | Which axis is ahead |
| Diagonal shift vs prediction | Mean sideways offset per leg, next to v × \|τx − τy\| / 2 | Whether lag explains the error |
| Linearity | Shift against feed, line through zero. Only when the fastest feed is at least 1.5 × the slowest; otherwise none, with a note | A lag difference grows in step with the feed. Anything else does not |
| Mean radius error | Constant term of the fit below | Both axes too slow for this feed: the circle shrinks |
| Ellipse | Least-squares fit of the 2nd harmonic of radial error against the measured angle (against the commanded angle, a lag along the path would turn it) | Size and direction of the out-of-round |
| Clockwise minus counter-clockwise | Half the difference of the two ellipses, and half their sum | Lag mismatch flips with direction (ellipse at 45°). Scale or geometry does not (ellipse on the axes) |
| Reversal spikes | Largest radial error, harmonics removed, within ±5° of each quadrant point | Friction at reversal. Reported only |

**What it cannot see.** The drives report the motor encoder. Backlash, screw
error, squareness and frame flex are after the encoder and are invisible.
This is servo matching, not a ballbar test.

**How a run uses it** (`engine/interp_run.py`, Tune screen mode **Circle**,
**Measure**). The service builds the plan from the two axes'
setups, lowers the top feed if either axis would trail more than half its
following-error limit (a drive with no speed feedforward trails v / Kp),
and checks the box against both travel windows from where the axes sit. The
creep passes run first. Each move is one play of both axes; its capture gives
`measure_move` the commanded and measured position of both drives on the same
rows. Any trip or obstruction ends the run there. After each move both axes
must be back on the start point within one count. `contour_report` turns the
scored moves into the table and sentences the Tune screen shows.

### Lag matching (Circle, Match lags)

`engine/matcher.py`, issue #10 stage 2. Built 2026-12-26, simulator only.

**Goal.** Equal lag on the two axes, so circles stay round and diagonals stay
on the line. The leading axis is made slower; the lagging axis is not
touched. No gain is ever raised, so neither axis can lose the stability margin
its own tune found.

**Model.** At steady speed, with speed feedforward ff (%) and position gain
Kp, an axis trails its command by about

    tau = (1 - ff/100) / Kp  +  ff/100 * 1 / (2 pi f_ff)

where f_ff is the feedforward filter cutoff (C01.15). The first term is the
plain P loop; the second is the delay of a first-order low-pass. The model
only picks the first value to try; every step is kept or dropped on what the
encoders measure.

**Run.** The normal measure pass first (creep passes, every shape at every
feed). Then, on the test-feed set (both diagonals, both circle directions):

| Step | Parameter, leading axis only | First value | Kept when |
|---|---|---|---|
| Baseline | none, measured twice | | sets the noise bar: spread of \|tau_a − tau_b\| (at least 20 µs) and of circle RMS (at least 0.5 µm) |
| 1 | C01.15 speed FF filter | the other axis' cutoff, only if the leading axis' is higher | lag difference down by more than the noise bar, circle RMS not up by more than 2 × its noise bar |
| 2 | C01.14 speed FF % | model: ff − 100 × Δtau × Kp, at most 40 points per write, never above the start; then the secant of the measured \|Δtau\| (up to 3 writes) | same |
| 3 | C01.00 position gain | model: Kp that adds Δtau; only when FF is off or below 100 %; never below ¼ of the start (up to 3 writes) | same |
| Verify | none | the whole scored plan again | gives the "after" report |

A step is kept only if the lag difference drops by more than 2 × the noise
bar; otherwise it is written back at once. A value is never clamped upward
(a drive limit above the current value means no write). Only the axis that
leads at the start is ever changed; matching stops as soon as the lag
difference is inside 2 × the noise bar, or when that axis stops leading (it
went past). The position gain is at most halved per write. Before the verify
pass the feed cap is worked out again on the lowered gains and the plan
rebuilt if it drops.

**Writes.** Each axis gets a backup before its first write. Every write is
one log line (drive, code, object, old → new). An A6 needs the drive off for
a gain write, so the axis is switched off and on and must settle before the
next move; the moves then start from where it settled. A failed or cancelled
run, the verify pass included, writes the starting values back for every
parameter it ever wrote, also one whose write landed and then raised (the
drive did not come back on or did not settle). If that fails, the run's error
says so first, the screen says so, and Restore previous gains is offered.

**Not touched:** speed gain, integral time, torque filter, notches, inertia
ratio, torque feedforward. They set each axis' stability.

**The trade-off.** A lower position gain or less feedforward makes the
leading axis softer against cutting forces and slower to follow. The run
reports the circle error and the lag difference before and after; the
parameter table shows exactly what was given up. **Measure** writes nothing.

**Unverified.** Whether the A6's residual lag at 100 % feedforward behaves
like the model (the C simulator leads its command at 100 % FF, so tau is
negative there and the matcher trims the axis that leads most). Whether the
lag measured on 4 mm circles holds at real cutting feeds. Whether a matched
pair cuts rounder holes: only a cut part shows that (FIRST_RUN stage 8b, step 6).

## Feedback from the user

The tuner hears only what a 1 kHz capture holds. A person at the machine hears
more. After a run you can mark any step: **Ringing** (slight, or *Severe*) or
**Clean**. Each step has a number on the ladder: the number of its
capture file (`12_speed_178.8hz.csv` is step 12). A step with no capture file has
no number and cannot be marked; the steps after it keep theirs. Marks are saved in the run
folder as `feedback.json`. They never change what the engine recorded.

A mark becomes limits for the next run through fixed rules
(`djr_a6_autotune/feedback.py`, `limits_from_feedback`). Nothing guesses gains.

| Rule | What it does |
|---|---|
| A, ceiling | The gain the marked step raised (speed gain, position gain or speed feedforward filter) gets a ceiling. Slight: the value at the last earlier step that is not marked. Bad: the run's margin times the marked step's value, if that is lower. A step that raised no gain (verify, notch, feedforward): each gain is held below the last step that raised it to the value still in effect, and a note names those steps. A ceiling is sent even when the run's own ceiling already stops there, in case that changes |
| B, noise | The marked step's torque noise at rest, times 0.8, becomes a fixed limit in % (`rest_noise_max_pct`). The tuner uses the lower of it and the profile's own limit, so it only tightens and does not move with the next baseline. If a step you marked fine measured more than that, rest noise cannot tell the two apart: no noise limit, with a note |
| Blind | If the marked step's rest noise is under 1.5 x the baseline, the tuner did not measure what you heard. Only rule A applies, and the app says "the marked sound is not in the torque signal" |
| D, tighten only | A ceiling is never above what the parent run allowed. For a re-tune the Tune screen ignores the speed gain ceiling field: the limits carry their own |

**Re-tune below step N** opens Tune with these limits listed in plain words.
The at-the-machine tick and Start are the same as for any run; nothing is
ticked for you. The new run records `parent_run` and the limits it ran under.

If the rung gains are still on the drive, the app warns: the tuner never lowers
a gain to a ceiling, so restore the gains from before that run first. (The plan in issue #11 had the
re-tune lower the gain itself; this version leaves that write to Restore previous gains.)

### Marks during a run

On the live run, **Mark ringing** (key R) marks the step that is playing; the one just
played, or any step picked on the ladder, can be marked too. The engine takes
the mark when the move that is playing has been scored:

- Rule A applies at once: the marked gain gets its ceiling for the rest of the run.
- If the drive is above the ceiling, the gains go back, all together, to the
  best stable step already played that is under it. The run goes on from the
  phase that step was in, so the later ladders climb again under the ceiling.
  Nothing unmeasured is written to get there.
- After a step the engine itself judged ringing, its own back-off comes first.
- A mark never starts a move and never raises a gain. A ceiling is not set below
  the lowest gain this run measured as stable.
- Rule B, the noise limit, waits for the re-tune.
- Removing the mark afterwards does not lift the ceiling in that run.

Only the app's own page can mark a run in progress. The step back is tested on
the simulator, not on a mill.

Worked example, the Y balanced run of 2026-12-09 that rang by ear while every
step read stable. Mark slight ringing on step 12 (178.8 Hz):

- Speed gain no higher than 143 Hz (step 11).
- Rest noise no higher than 1.11 %: 0.8 x 1.388 %, which is 4.4 x the 0.255 % baseline.
- Preview: step 11 measured 3.9 µm RMS under both limits, against 0.75 µm for the run's result. An estimate from one run.

(Issue #11 quoted 1.42 % and 3.3 x from a hand calculation on a different
noise measure; the numbers above are what the run's own records give.)

Unknown: whether rest noise follows what people hear on other machines, and
whether 0.8 and 1.5 are the right numbers. Only the mill can tell.

## Is the whole approach in the literature?

Tuning from repeated closed-loop experiments, with no model of the machine,
is an established field: iterative feedback tuning [15] does it with
gradients of a cost estimated from special experiments. The ladder is a much
simpler relative: one parameter at a time, a fixed step, accept or reject.
It trades efficiency for being easy to follow in a log and easy to stop.

## Honest list of what has no source

- Step sizes: 1.25, 1.2, 0.7, 1.15, 25 points.
- The travel check speed and its following-error limit, and every threshold
  of the stall detector (20 ms window, a quarter of the commanded travel,
  10 ms hold).
- The score, and its weight of 2.
- The ringing thresholds (peak 4 × floor, 35 % high-frequency energy).
- Notch width 5 % and depth 10 %.
- Position gain target 2.0 and cap 2.4 (the source says 1.57).
- The fixed 3 ms integral floor (the source ties it to the speed gain).
- Overshoot limits: 3 µm, and 25 % of the lag during the first pass.
- Feedforward filter search range, 100 to 1250 Hz.
- Verify back-off of 25 %.
- The racking gate's ratio 0.5 and floor 0.002 mm, and the softer-set rule
  for gantry drives that start apart.

## Changes this page argues for

| Change | Why | State |
|---|---|---|
| Speed feedforward before the ladders | Without it the speed ladder is blind | Done |
| Integral floor from the speed gain | Vendor rule; the mill's Y is past even the critical limit | Engines `ladder_vendor_integral` and `ladder_critical_integral`, off by default. On the bench the stable rule costs 30 to 50 % with no robustness gain ([ENGINES.md](ENGINES.md)). Making the critical limit (`integral_floor_k` 1) the default is the smallest safe step |
| Keep the notch above 4 × the speed gain | Vendor critical limit [5] | Engine `ladder_notch_limit`; wins on two simulated plants where the plain ladder notched an aliased peak ([ENGINES.md](ENGINES.md)). Untested on the mill |
| Position ratio 1.57 instead of 2.0 | Vendor rule | Try `pos_to_speed_ratio` 1.3 on Compare |
| Halve the last ladder step once | Margin to the real edge is 3.3 to 5.2 dB, not 5.2 | Not built |
| Measure the load inertia (C00.06) from torque | Every gain in Hz depends on it; idea from dderg/serval | Engine `ladder_measured_inertia`: within 11 % on the simulator, but the ladder then runs too hot where the drive understated the load ([ENGINES.md](ENGINES.md)) |
| Switch torque feedforward on | Removes the overshoot speed feedforward causes [3] | Needs an inertia measurement (now available, see above) |
| Relay test for the ultimate gain | Finds the edge without ringing at full gain [14] | Needs 0x60B2 |
| True Ms from an injected disturbance | The present number is wrong with feedforward on | Needs 0x60B2 |

## Sources

Marked **read** when the passage was read for this page (December 2026) and
**not re-read** when the document is cited for something it is known for but
the page could not be opened from here. Check those before quoting them
onward.

1. G. Ellis, *Control System Design Guide*, 4th ed., Butterworth-Heinemann,
   2012, ISBN 978-0-12-385920-4. Chapters on tuning, feed-forward,
   resonance and position loops. Not re-read; the articles [3] and [4] are
   the same author's short versions.
2. G. F. Franklin, J. D. Powell, A. Emami-Naeini, *Feedback Control of
   Dynamic Systems*, Pearson. Steady-state error and system type: a type 1
   loop follows a ramp with error v / Kv. Not re-read; the result is checked
   against the simulator in `tests/core/test_sim_plant.py`.
3. G. Ellis, "20 Minute tune-up: Forward march", *Motion System Design*,
   2 November 2010.
   https://www.machinedesign.com/technologies/20-minute-tune-forward-march
   Read. Source of the overshoot and acceleration feedforward quotes, and of
   "as little as 50% velocity feed forward" cutting following error.
4. G. Ellis, "20 Minute tune-up: Zoning in on position loops", *Motion
   System Design*, 1 July 2000.
   https://www.machinedesign.com/automation-iiot/article/21826706/20-minute-tuneup-zoning-in-on-position-loops
   Read. Tune the highest-frequency zone first; speed proportional gain "as
   high as possible without causing overshoot"; integral next; position gain
   "until just before the response starts to overshoot".
5. Yaskawa, *Σ-7-Series AC Servo Drive Σ-7S SERVOPACK with Analog
   Voltage/Pulse Train References Product Manual* (SIEP S800001 26W),
   section 8.13.1 "Tuning the Servo Gains", pages 8-76 to 8-83: the tuning
   procedure example and "Guidelines for Manually Tuning Servo Gains"
   (stable and critical gain expressions for position gain, integral time,
   torque filter, notch frequency and speed feedback filter). Read (copy
   supplied by jonathan, 2026-12-08); every quote above is from it.
6. Panasonic, *MINAS A6 Operating Instructions* and *MINAS A6BL Technical
   Reference* (SX-DSV03306), section 5-2-8 "Feed forward function". Lag at
   constant speed = command speed / position loop gain × (100 − velocity
   feed forward gain) / 100. Table of contents read; formula not re-read.
7. Kollmorgen, *AKD User Guide*, "Determining Feed Forwards".
   https://webhelp.kollmorgen.com/akd/english/Content/Tuning/Determining-FeedForwards.htm
   Read. "Set Velocity feed forward to unity"; "too much feed forward can be
   worse than too little".
8. LinuxCNC forum, "Tuning Steperonline A6 Servos", EtherCAT board.
   https://www.forum.linuxcnc.org/ethercat/58679-tuning-steperonline-a6-servos?start=10
   Read. A user's account of the manual procedure for C01.00 to C01.02. A
   forum post, not the manual. The A6-EC manual itself could not be opened
   for this page; the object numbers for C01.13 to C01.15 (0x2001:14 to :16)
   are from the parameter table that has run on the mill's four drives.
9. J. G. Ziegler, N. B. Nichols, "Optimum settings for automatic
   controllers", *Transactions of the ASME* 64 (1942), 759–768. Gains as
   listed at https://en.wikipedia.org/wiki/Ziegler%E2%80%93Nichols_method
   (read): P 0.5 Ku, PI 0.45 Ku, PID 0.6 Ku.
10. P. Lambrechts, M. Boerlage, M. Steinbuch, "Trajectory planning and
    feedforward design for electromechanical motion systems", *Control
    Engineering Practice* 13 (2005), 145–157. Not re-read.
11. K. J. Åström, T. Hägglund, *Advanced PID Control*, ISA, 2006. Chapter 7,
    "A Ziegler-Nichols Replacement": read (design for M = 1.4; the quoted
    criticism of Ziegler-Nichols). The 1.2 to 2.0 range is from the same
    book's chapter on robustness: not re-read.
12. S. Skogestad, I. Postlethwaite, *Multivariable Feedback Control:
    Analysis and Design*, 2nd ed., Wiley, 2005. Section on maximum peak
    criteria: GM ≥ Ms/(Ms−1), PM ≥ 2 arcsin(1/(2Ms)). Not re-read.
13. M. Boerlage, R. Tousain, M. Steinbuch, "Jerk derivative feedforward
    control for motion systems", *Proc. American Control Conference*, 2004,
    4843–4848. Abstract read.
14. K. J. Åström, T. Hägglund, "Automatic tuning of simple regulators with
    specifications on phase and amplitude margins", *Automatica* 20 (1984),
    645–651. https://doi.org/10.1016/0005-1098(84)90014-1 Abstract read.
15. H. Hjalmarsson, M. Gevers, S. Gunnarsson, O. Lequin, "Iterative feedback
    tuning: theory and applications", *IEEE Control Systems Magazine* 18(4)
    (1998), 26–41. Not re-read.
16. Yaskawa, *Σ-V Series AC Servo Drives User's Manual, Design and
    Maintenance, Linear Motor, Command Option Attachable Type* (SIEP S800000
    66K), chapter 5 "Adjustments". Read (copy supplied by jonathan,
    2026-12-08): 5.1.4 position error = speed / position loop gain and the
    1.2 to 2 alarm margin; 5.5 one-parameter tuning, feedforward level then
    feedback level; 5.9.1 feedforward gain "80% or less" and its filter;
    5.9.3 torque (force) filter rule and notch Q; parameter list for the
    factory gains. This manual does not contain the position gain and
    integral guidelines; those are in [5].
