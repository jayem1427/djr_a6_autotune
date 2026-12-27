# Inertia ratio: leave it alone

**Do not calibrate the load inertia ratio (C00.06). Leave it at whatever the
drive has, 100 % from the factory. Then tune.**

The inertia ratio tells the drive how heavy the load is compared with the
motor's rotor. Most servo manuals say to measure it first. With this tuner
you do not need to.

## Why

The drive multiplies the speed gain (C01.01) by (1 + inertia ratio). The
axis only feels the product. The tuner raises the speed gain step by step
and measures the axis after each step, so it finds the right product
whatever the ratio says. A wrong ratio changes the number shown in Hz. It
does not change how the axis moves.

Torque feedforward (C01.17) is scaled the same way, and the tuner trims it
by result too.

The default is also safe. With 100 % set, the real gain can be at most twice
what the label says (a motor with no load). A heavier load only makes the
axis softer.

## Evidence from the mill

All drives at 100 %, nothing measured (2026-12-09):

| Axis | Following error before | After |
|---|---|---|
| X | 0.90 µm RMS | 0.56 µm |
| Y, conservative | 7.9 µm RMS | 2.0 µm |

Measuring the ratio was tried once and failed. The fit gave −49 % on Y, the
engine wrote 0 %, and the axis rang until 100 % was put back. The tuning
move is too gentle to show inertia: accelerating the load takes 6 to 7 % of
rated torque, while the measured torque peaks at 16 to 33 % and is mostly
friction. A move hard enough to measure it is a risk on an untuned machine.
Since mill-test that engine is bench only, and the fit is no longer clamped
and written when it is out of range: a negative or poorly supported fit is
skipped with the reason in the journal.

## What you give up

1. **Hz values are labels.** They are true bandwidths only if the ratio is
   right. Do not copy gains between axes or machines by their Hz.
2. **Vendor rules are looser than intended.** Rules such as "position gain
   at most 2π × speed gain / 4" assume a correct ratio. The engines that
   use them (`ladder_yaskawa_limits`, `ladder_vendor_integral`,
   `ladder_critical_integral`, `ladder_notch_limit`) apply them to the label.
3. **Heavy loads tune soft.** The tuner stops at its 120 Hz speed gain
   ceiling on the label, unless the ceiling is raised. On a load six times the rotor, 120 Hz is
   really 34 Hz.
4. **Torque feedforward tops out at 200 %.** That covers loads up to three
   times the rotor.
5. **The drive's rigidity presets (C00.04, C00.05) need a correct ratio.**
   This tuner does not use them.

## When to set it yourself

- **Heavy load**, more than about three times the rotor: direct-drive
  rotary tables, long belts, big gantries. Set C00.06 to an estimate before
  tuning.
- **You use the drive's rigidity presets or its own auto-tune.** Measure the
  ratio with StepperOnline's software.
- **The drive already has a measured value.** Keep it.

Never change C00.06 after a tune without tuning again. It changes every
gain at once.

## Not yet proven

- Tested on two axes of one mill, both close to 100 %. Points 3 and 4 come
  from the simulator and arithmetic, not from a heavy machine.
- How the A6 uses the ratio is taken from Yaskawa, Panasonic and Delta
  manuals and from the 0 % accident on Y. StepperOnline's own text has not
  been read.

A test that would prove it: tune one axis at 100 %, then at 300 % from the
same start. Both results should move and sound the same, with different Hz
labels.

Data: branch `field-data/mill-2026-12-09`, discussion in [issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2). Simulator results:
[ENGINES.md](ENGINES.md).
