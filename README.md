# Field data: Lemontart mill, 2026-12-30

First full machine test of DJR A6 Autotune on the mill: X, Y and Z in one
session. App at `mill-test` 788d3c7 plus the changes of f25b72c. Three
StepperOnline A6-EC drives (X = drive 0, Y = drive 1, Z = drive 2, vertical
with brake), 17-bit encoders, 10 mm ballscrews (13107.2 counts/mm), 1 kHz
capture. The 4th axis was unplugged. Every axis: tuning window ±10 mm, speed
gain ceiling 120 Hz. Context and the work that follows: `docs/HANDOFF.md` on
`mill-test`, issues #15 to #25.

- `mill-2026-12-30/runs/<run>/run.json`: the request and the result.
- `runs/<run>/events.json`: every event the page received during the run, in
  order, with times. This is what a live replay plays back (#16).
- `runs/<run>/summary.md`: before/after table (tune runs).
- `runs/<run>/<axis>/journal.md`: every step, every write, every measurement.
- `runs/<run>/<axis>/NN_*.csv`: one capture per step, 1 ms per row.
- Circle runs: `contour.json` and one CSV per diagonal or circle.
- `backups/<axis>/*.json`: full drive gain sets before (`pre_one_click`) and
  after (`one_click`) each run.
- `setup.json`: the app's machine setup as the owner entered it by hand (no
  LinuxCNC import, no limit inputs).

Home folder paths in the files were replaced with `~`. Nothing else was edited.

| Run | Mode | Axes | Result |
|---|---|---|---|
| 20261230_050144_XYZ | One at a time | X, Y, Z | X no change (0.46 µm RMS at 150 Hz / 360 rad/s). Y improved 5.51 → 1.26 µm RMS: speed gain 37.5 → 114.5 Hz, position gain 90 → 250 rad/s, torque FF 125 → 143.8 %. Z no change (11.8 → 11.7 µm at 26 Hz / 50 rad/s): #23 |
| 20261230_051058_XY | Simultaneous ("Together" in this build), dry run | X, Y | baseline only, nothing written |
| 20261230_051207_XY | Circle, Measure | X+Y | nothing written |
| 20261230_051304_XY | Circle, Match lags | X+Y | already matched, nothing written |
| 20261230_052108_XY | Simultaneous, dry run | X, Y | baseline only |
| 20261230_052155_XYZ | Simultaneous, dry run. **Filmed by the owner** | X, Y, Z | baseline only |
| 20261230_052250_XY | Circle, Match lags. **Filmed by the owner** | X+Y | contour error 7.6 µm peak, 2.6 µm RMS; X and Y lag 2.75 ms each; already matched, nothing written |

The drives hold the Y gains of the first run. Not here: `20261230_043206_X`,
which ran on the gantry simulator, not on the mill.
