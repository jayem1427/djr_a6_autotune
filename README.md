# Field data: Lemontart mill, 2026-12-08/09

First real-machine runs of DJR A6 Autotune (app at `main` cf83959) on the
mill: four StepperOnline A6-EC drives, 17-bit encoders, 10 mm ballscrews
(13107.2 counts/mm), 1 kHz capture. Discussion: see the linked issue.

- `mill-2026-12-09/runs/<run>/summary.md`: before/after table per run.
- `runs/<run>/<axis>/journal.md`: every step, every write, every measurement.
- `runs/<run>/<axis>/NN_*.csv`: one capture per step, columns
  `ferr` (mm), `torque_pct` (% rated), `cmd` (mm), 1 ms per row.
- `backups/<axis>/*.json`: full drive gain sets before and after each run.
- `setup.json`: the app's machine setup (imported from the LinuxCNC INI).

| Run | Axis | Profile | Result |
|---|---|---|---|
| 20261208_025537_X | X | balanced, dry run | baseline only |
| 20261209_022058_X | X | balanced | improved 37 %: only speed FF filter 318 -> 1250 Hz |
| 20261209_022212_X | X | balanced | no change |
| 20261209_022318_Y | Y | balanced | improved 89 %, audibly rings; restored to old gains after |
| 20261209_022645_Y | Y | conservative | improved 67 %, sounds OK with a little ringing |
| 20261209_023212_Y | Y | head to head: serval_sweep, conservative | no change (its own verdict); 70 µm RMS, 9x worse than the old gains |
| 20261209_023320_Y | Y | head to head: ladder_yaskawa_limits, conservative | improved 68 %: 86.6 Hz / 207.8 rad/s, FF filter 1250 Hz (limits never bound) |
| 20261209_023452_Y | Y | head to head: ladder_measured_inertia, conservative | inertia fit -49 %, wrote C00.06 = 0 %, unstable, reverted; then stopped by user (nobody at the E-stop) |

`head_to_head/`: the record of the stopped head to head (no Compare verdict).
