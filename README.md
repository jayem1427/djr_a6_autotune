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
