# DJR A6 Autotune run 20261209_023452_Y

- status: **failed**
- machine: ethercat_mill on `eno1`
- mode: sequential, profile: conservative
- started: 2026-12-09T02:34:52, finished: 2026-12-09T02:35:43

## Axis Y: failed

TuneIOError: parameters were written (pos_gain_rad_s) but axis Y could not be re-enabled: stopped while enabling slave 1: user stop

| metric | before | after |
|---|---|---|
| ferr_peak | 0.049286 | - |
| ferr_rms | 0.0079789 | - |
| score | 0.065244 | - |
| torque_peak_pct | 45 | - |
| ms | - | - |

| parameter | before | after |
|---|---|---|
| inertia_ratio_pct | 100 | 100 |
| integral_ms | 3 | 3 |
| manual_mode | 0 | 0 |
| notch_depth_pct | 100 | 100 |
| notch_freq_hz | 8000 | 8000 |
| notch_width_pct | 0 | 0 |
| pos_gain_rad_s | 90 | 90 |
| speed_ff_filter_hz | 318 | 318 |
| speed_ff_pct | 100 | 100 |
| speed_ff_source | 1 | 1 |
| speed_gain_hz | 37.5 | 37.5 |
| torque_ff_pct | 125 | 125 |

- backup before the run: `20261209_023452_pre_one_click`

