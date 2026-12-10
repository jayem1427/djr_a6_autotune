# Field data: mill, 2026-12-09 evening to 2026-12-10

Second session. App built from `main` 1c8043d (soft-start fix) and fc15a1c
(torque filter follows speed, Stop switches drives off). Discussion and run
table: [issue 2](https://github.com/jayem1427/djr_a6_autotune/issues/2).

| Run | Axis | What | Result |
|---|---|---|---|
| (compare) | Y | Compare: old gains, Yaskawa limits, conservative, balanced | balanced "won" on score but rings; see `compare/` |
| (rigidity) | A | Rigidity readout, drive disabled | full A6-EC table, `rigidity/` |
| 20261209_234505_X | X | balanced from the 11-27 tune, from the GUI | no change |
| 20261209_234749_X | X | dry run at rigidity level 15 gains (FF kept on) | baseline 11.0 µm RMS |
| 20261209_234815_X | X | conservative from level 15, filter 320 Hz | no change (first-cycle spike, filter cap 80 Hz) |
| 20261209_235120_X | X | conservative from level 15, filter 600 Hz | no change (first-cycle spike) |
| 20261210_001442_X | X | same start, **after the soft-start fix** | 10.6 -> 0.82 µm RMS, 120 / 250 / 3 ms |
| 20261210_004846_X | X | **true factory level 15** (filter 320, FF off), after the filter fix | 282 -> 0.70 µm RMS, 120 / 250 / 3 ms, filter 720, SFF on |

Screen recordings of the last two runs exist on the mill PC (not uploaded).
Layout as in `../mill-2026-12-09/README.md`.
