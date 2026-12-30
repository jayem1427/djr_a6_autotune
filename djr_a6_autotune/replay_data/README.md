# Recorded tuning runs (replay data)

`lemontart_mill/` holds 15 one-click tuning runs recorded on a real machine:
the Lemontart EtherCAT mill (three StepperOnline A6-EC drives on 10 mm
ballscrews, X, Y and Z), on 2026-07-12, 2026-07-16 and 2026-11-27.

They were **not** made by this app. They were made by the tuner this app was
ported from: `a6_auto_tune` (engine v2.1 for the November runs), which runs
inside LinuxCNC and Probe Basic on that mill. Source:
<https://github.com/jayem1427/lemontart_lcnc_config>, folder
`logs/tuning/one_click/`, commit `5685a69`.

Each folder is one run on one axis:

* `journal.json`: every step the engine took (gains written, scores,
  verdicts, the before and after gains). Copied as recorded, except that the
  absolute folder prefix was cut from file paths.
* `NN_<label>.csv`: the following error of each measurement move, one sample
  per line at 1 kHz, in mm.

What the recordings do not contain: the commanded position and the torque
trace of each move (only the torque peak was kept), and anything about
jogging, limit switches or the EtherCAT scan.

`python -m djr_a6_autotune.server.replay` plays these runs through the app's
screens. See `djr_a6_autotune/server/replay_service.py`.

Worth knowing about `20261127_234614_Z`: the run reported a 44 % better
score, but the axis whined audibly at those gains (above what a 1 kHz capture
can see), so Z was put back to its old gains by hand afterwards.

## mill_2026-12-30: this app's own runs, for live replay

Two runs made by this app on the same mill on 2026-12-30, both filmed by the
owner: `20261230_052155_XYZ` (Simultaneous, X+Y+Z, dry run) and
`20261230_052250_XY` (Circle, Match lags). Copied from the branch
`field-data/mill-2026-12-30` (`mill-2026-12-30/runs/<run>/`), only:

* `events.json.gz`: `events.json` (every event the page received, with its
  time) gzipped, unchanged otherwise.
* `run.json`: the request and the result, unchanged.

The per-step CSV captures, `contour.json` and the journals are left on the
field-data branch (5.8 MB for the two runs); the events already carry every
trace the page draws. `python -m djr_a6_autotune.server.replay` offers both
runs in its replay bar, played at recorded speed (issue #16,
`djr_a6_autotune/server/live_replay.py`).
