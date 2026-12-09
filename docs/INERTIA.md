# Inertia ratio: why the tuner leaves it alone

The A6 has a parameter for how heavy the load is compared with the motor's
own rotor: **C00.06, load inertia ratio**, in percent. The factory value is
100 % (load as heavy as the rotor). Servo manuals tell you to measure it
before tuning anything else.

This app does not measure it. The advice is:

> **Leave C00.06 where it is** (100 % from the factory, or whatever your drive
> already has). Tune with the gain ladder. Do not change C00.06 after a tune
> without tuning again.

This page says why that is sound, what it costs, and when it is the wrong
advice. It is written after the first runs on the mill (2026-12-09), where
all four drives have 100 %.

## What the parameter does

The speed loop turns a speed error into torque. The drive works out how much
torque from two numbers multiplied together:

    torque per speed error = 2π × C01.01 (Hz) × rotor inertia × (1 + C00.06 / 100)

So C00.06 is a **multiplier on the speed gain**. With the right value, the
"Hz" you type in C01.01 is the real bandwidth of the speed loop. With the
wrong value, the loop behaves like a different Hz than the label says:

    real bandwidth = label × (1 + C00.06 set) / (1 + real ratio)

Torque feedforward (C01.17) uses the same multiplier: 100 % means "the torque
that the assumed inertia needs for the commanded acceleration".

How sure are we? This is how Yaskawa, Panasonic and Delta drives document it,
and it is how the app's simulator models the A6. The A6 manual's gain chapter
(7.3) could not be opened from the session that wrote this page, so the
formula is **not quoted from StepperOnline**. One thing was seen on the real
drive: writing 0 % to Y (from 100 %) with nothing else changed made a stable
axis ring at 37 Hz. That is what halving the speed gain would do, so on the
A6 the parameter does scale the loop.

## Why the ladder does not need it

The ladder never trusts the label. It raises C01.01 one step at a time,
makes a move after each step, and looks at the measured following error and
torque. It stops where the *machine* starts to ring and backs off. The
position gain and the integral are then set from what the speed loop
actually did.

The loop only feels the product `C01.01 × (1 + C00.06)`. The ladder searches
that product directly. If C00.06 is half of what it should be, the ladder
ends on a C01.01 label twice as high, and the axis behaves the same.

Torque feedforward is trimmed the same way, by result. The mill shows it:
with C00.06 at 100 %, X was tuned to 120 % torque feedforward and Y to 125 %.
If the feedforward scales as assumed above, that means the real load ratio
is about 140 to 150 %, and the percentage has quietly absorbed the
difference. (An inference from two numbers, not a measurement.)

What the mill did with every drive at 100 % and nothing measured:

| Axis | Before | After | Note |
|---|---|---|---|
| X | 0.90 µm RMS | 0.56 µm | already hand-tuned, one filter changed |
| Y, conservative | 7.9 µm RMS | 2.0 µm | acceptable by ear, repeatable to 0.15 µm |

The problems on those runs (the balanced profile ringing audibly, the tuner
not hearing it) come from how far the ladder climbs, not from the inertia
setting. Data: branch `field-data/mill-2026-12-09`, issue 2.

## Why the default is a safe starting point

A load cannot have less than zero inertia. So with 100 % set, the real loop
gain can be at most **twice** the label (a bare motor with nothing on it).
In the other direction there is no limit: a heavy load makes the loop
*softer* than the label, which is sluggish but stable. The factory value can
only be badly wrong on the safe side.

## Why measuring it is not worth it yet

The measured-inertia engine fits torque against acceleration. On the mill it
found −49 % on Y, wrote 0 %, and the axis went unstable until the engine put
100 % back.

The captures say why. In the tuning move (about 1100 mm/s², 0.11 g) the
torque needed to accelerate the load is about 6 to 7 % of rated torque if the
ratio is 100 %. The torque actually measured peaks at 16 % (X) and 33 % (Y),
and is mostly friction. Torque and acceleration barely move together:
correlation 0.28 on X and 0.06 on Y. There is almost no inertia signal in
that move to fit.

A move that would show it needs several times the acceleration (at the
mill's full 0.7 g the inertial torque is about 40 % of rated). That is a
harder, riskier move on a machine that is not tuned yet, to get a number the
ladder does not need. And a wrong value is worse than no value: it changes
every gain at once.

The simulator agrees that it is not a clear win. With the inertia set
right the ladder did better on two test machines and rang on three others
([ENGINES.md](ENGINES.md)).

## What you lose

Honest list. None of these stopped the mill from tuning well.

1. **The Hz numbers are labels, not bandwidths.** "86.6 Hz" on Y is a real
   bandwidth only if Y's ratio really is 100 %. You cannot copy gains
   between axes or machines by their Hz, or compare them with a textbook.
2. **Vendor rules that tie gains together are off by the same factor.**
   Position gain ≤ 2π × speed gain / 4, integral time ≥ 4 / (2π × speed
   gain), notch above 4 × speed gain: all assume a correct ratio. The
   engines built on them (`ladder_yaskawa_limits`, `ladder_vendor_integral`,
   `ladder_critical_integral`, `ladder_notch_limit`) apply their limit to the
   label. On a load heavier than the setting they are looser than the vendor
   meant.
3. **The ladder's ceiling is in label Hz.** Conservative stops at 120 Hz,
   balanced at 200 Hz, and a phase takes at most 6 steps. On a load six times
   the rotor, 120 Hz on the label is a real 34 Hz, and the tune ends softer
   than the machine could take. This is the main practical cost.
4. **Torque feedforward has a ceiling of 200 %.** With 100 % set, that covers
   a real ratio up to 300 %. Above that the feedforward cannot reach full
   strength. Switching it on from off is also a blind search instead of a
   calculated start.
5. **The drive's own presets are wrong.** Rigidity levels (C00.04 = 1 or 2
   with C00.05) pick gains assuming the ratio is right. This app tunes in
   manual mode (C00.04 = 0) and does not use them. If the A6's observer,
   friction compensation or adaptive notch use the ratio internally, they
   are affected too. That is unchecked (manual chapter not read).
6. **No warning when the load changes.** A measured ratio would show that a
   vise or a fourth axis was added. Without it, the only sign is that the
   axis sounds or tracks differently.

## When this advice is wrong

- **Heavy loads, roughly above 300 % real ratio.** Direct-drive rotary
  tables, long belt drives, large gantries, a motor that is small for its
  load. Points 3 and 4 bite. Set C00.06 by hand to a sensible estimate (from
  the vendor's software, or from mass and screw pitch) **before** tuning,
  then tune.
- **You use the drive's rigidity presets or its own auto-tuning.** They need
  the ratio. Measure it with the vendor's tool.
- **Your drive already has a measured value.** Keep it. "Keep the default"
  means "do not touch it", not "write 100 %".
- **The load changes a lot between jobs** (a rotary axis with light and
  heavy fixtures). No single tune fits, with or without a measured ratio.
  Tune with the heaviest load on.

## How strong the evidence is

Thin, and it should be read that way:

- Two axes (X and Y) of one mill, both ballscrew axes with 400 W motors, both
  probably near 100 to 160 %. Z, A and any other machine have not been tuned
  by this app.
- No machine with a ratio known to be far from 100 % has been tried. The
  heavy-load cost in point 3 is from the simulator and arithmetic.
- The real ratio of the mill's axes is not known. The 140 to 150 % above is
  an inference from the torque feedforward.
- What C00.06 feeds inside the A6 is taken from other vendors' manuals and
  one accidental test, not from StepperOnline's text.

What would settle it: tune one axis at C00.06 = 100 %, then at 300 % from the
same start, and check that the two results move, sound and score the same
with different labels. That is a ten-minute test on the Compare screen.
