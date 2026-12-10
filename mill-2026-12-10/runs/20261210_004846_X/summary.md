# DJR A6 Autotune run 20261210_004846_X

- status: **improved**
- machine: ethercat_mill on `eno1`
- mode: sequential, profile: conservative
- started: 2026-12-10T00:48:46, finished: 2026-12-10T00:51:27

## Axis X: improved

score improved 99.5%

| metric | before | after |
|---|---|---|
| ferr_peak | 0.48157 | 0.0035858 |
| ferr_rms | 0.28231 | 0.00070327 |
| score | 1.0462 | 0.0049923 |
| torque_peak_pct | 14.6 | 16.5 |
| ms | 1.5114 | - |

| parameter | before | after |
|---|---|---|
| inertia_ratio_pct | 100 | 100 |
| integral_ms | 19.9 | 3 |
| manual_mode | 0 | 0 |
| notch_depth_pct | 100 | 100 |
| notch_freq_hz | 8000 | 8000 |
| notch_width_pct | 0 | 0 |
| pos_gain_rad_s | 64 | 250 |
| speed_ff_filter_hz | 318 | 1250 |
| speed_ff_pct | 0 | 100 |
| speed_ff_source | 0 | 1 |
| speed_gain_hz | 40 | 120 |
| torque_ff_pct | 0 | 0 |
| torque_filter_hz | 320 | 720 |

- backup before the run: `20261210_004846_pre_one_click`
- backup of the result: `20261210_005126_one_click`

