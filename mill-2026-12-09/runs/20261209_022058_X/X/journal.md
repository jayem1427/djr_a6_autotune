# DJR A6 Autotune tune: axis X

- started: 2026-12-09T02:20:58
- engine: djr_a6_autotune v3.0
- profile: balanced
- stimulus: 3x 0<->8 mm @ F2824.3 (~3.0s per measurement)
- dry run: False
- io: standalone

**[     0.0s | setup | config]** campaign configuration
```json
{
  "config": {
    "allow_notch": true,
    "axis": "X",
    "backoff_ratio": 0.75,
    "baseline_repeats": 3,
    "baseline_warmup": 1,
    "dry_run": false,
    "encoder_counts_per_rev": 131072.0,
    "ferr_abort_fallback": 0.8,
    "ferr_abort_max": 5.0,
    "ferr_abort_ratio": 0.8,
    "ferr_window_tuning": 1.0,
    "ff_enabled": true,
    "ff_improve_min_pct": 3.0,
    "ff_max_pct": 200.0,
    "ff_min_pct": 50.0,
    "ff_step_ratio": 1.15,
    "frf_nperseg": 256,
    "gate_min_hz_cap": 120.0,
    "gate_min_hz_factor": 6.0,
    "gate_min_hz_floor": 25.0,
    "hf_fail": 0.35,
    "improvement_min_pct": 3.0,
    "inertia_change_min_pct": 10.0,
    "integral_floor_k": 0.0,
    "integral_improve_min_pct": 0.5,
    "integral_min_ms": 3.0,
    "integral_peak_guard_pct": 10.0,
    "integral_skip_improved_pct": 0.0,
    "integral_step_ratio": 0.7,
    "keep_best_min_improve_pct": 1.0,
    "lag_feed_ratio": 0.6,
    "live_writes": false,
    "margin_ratio": 0.55,
    "max_noise_threshold_pct": 15.0,
    "max_stall_steps": 2,
    "max_steps_per_phase": 8,
    "min_meaningful_rms": 0.0005,
    "min_prominence_ratio": 4.0,
    "min_resonance_amplitude": 0.001,
    "motor_rated_torque_nm": 0.0,
    "motor_rotor_inertia_kgm2": 0.0,
    "ms_max": 0.0,
    "noise_k": 2.0,
    "notch_depth_pct": 10.0,
    "notch_max_hz": 500.0,
    "notch_min_hz": 40.0,
    "notch_speed_ratio": 0.0,
    "notch_width_pct": 5.0,
    "pos_gain_max_rad_s": 400.0,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "profile": "balanced",
    "rescue_max_steps": 3,
    "resonance_vs_rms": 0.1,
    "rest_capture_s": 1.0,
    "rest_ferr_rms_max": 0.002,
    "rest_torque_rms_max_pct": 5.0,
    "ring_fail": 0.85,
    "save_presets": true,
    "settle_ferr": 0.02,
    "settle_hold_s": 0.3,
    "settle_timeout_s": 5.0,
    "speed_ff_enabled": true,
    "speed_ff_filter_max_hz": 1250.0,
    "speed_ff_filter_min_hz": 100.0,
    "speed_ff_filter_step_ratio": 2.0,
    "speed_ff_filter_tune": true,
    "speed_ff_first_pass_overshoot": 0.25,
    "speed_ff_improve_min_pct": 3.0,
    "speed_ff_max_pct": 100.0,
    "speed_ff_overshoot_max": 0.003,
    "speed_ff_step_pct": 25.0,
    "speed_ff_switch_on": true,
    "speed_gain_max_hz": 200.0,
    "speed_step_ratio": 1.25,
    "speed_vs_filter_cap": 0.25,
    "stimulus": {
      "axis": "X",
      "cycles": 3,
      "dwell_s": 0.25,
      "feed": 2824.295364810001,
      "settle_s": 0.5,
      "stroke": 8.0,
      "unit": "mm"
    },
    "sweep_enabled": true,
    "sweep_feed": 0.0,
    "sweep_ferr": 0.0,
    "sweep_speed_gains_hz": [
      50.0,
      65.0,
      80.0,
      100.0
    ],
    "torque_guard_drive_ratio": 0.8,
    "torque_guard_pct": 250.0,
    "verify_hf_margin": 0.12,
    "verify_offsets": []
  }
}
```

**[     0.0s | preflight | machine]** drive ready
```json
{
  "enabled": true,
  "max_limit": 10.0,
  "min_limit": -10.0,
  "opmode": null,
  "position": 0.0,
  "vertical": false
}
```

**[     0.0s | preflight | info]** drive torque limit 0x6072 = 80% -> guard 64%

**[     0.0s | preflight | stimulus]** stimulus direction +8 mm
```json
{
  "direction": 1.0,
  "spec": "3x 0<->8 mm @ F2824.3 (~3.0s per measurement)"
}
```

**[     0.1s | baseline | params]** baseline snapshot (15 keys)
```json
{
  "abort_ferr": 0.4000244140625,
  "values": {
    "following_error": 0.500030517578125,
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 600.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_022059_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +7.6% mean, 17.3% peak; back torque -6.3% mean, 17.3% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.05922632451125001,
  "legs": {
    "back": {
      "ferr_peak": 0.0011444091796875,
      "torque_mean_pct": -6.286030204962243,
      "torque_peak_pct": 17.3
    },
    "out": {
      "ferr_peak": 0.0011444091796875,
      "torque_mean_pct": 7.578856526429342,
      "torque_peak_pct": 17.3
    }
  }
}
```

**[     4.6s | baseline | ferr-window]** 6065 set to 1 mm for tuning (was 0.500031); it is restored when the run ends
```json
{
  "abort_ferr": 0.8,
  "prior": 0.500030517578125,
  "tuning": 1.0
}
```

**[     8.2s | measure | measurement]** warmup_1: peak=0.00320 rms=0.00090 score=0.00501 stable dom=36.9Hz tq=19% lag=+0.00009 over=0.00114
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.021240191293616154,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.003204345703125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.171831082997698e-05,
        "prominence": 10.494181509906102
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.1245375204234615e-05,
        "prominence": 7.859729510015217
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.4130202130659227e-05,
        "prominence": 6.069917884784134
      },
      {
        "freq_hz": 51.09691752291025,
        "magnitude": 2.40666877602277e-05,
        "prominence": 6.0539409356091705
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 2.404582382880819e-05,
        "prominence": 6.048692643457101
      }
    ],
    "ring_score": 0.21654632664677026,
    "rms": 0.0009014086563441658,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 8.781411369301995e-05,
      "lag_per_speed": 3.3067193092730878e-06,
      "legs": 6,
      "loop_peak": 0.003248563065981669,
      "loop_rms": 0.0008980220624674389,
      "loop_score": 0.005044607190916547,
      "move_peak": 0.003204345703125,
      "move_rms": 0.0014257113316261812,
      "move_score": 0.006055768366377362,
      "overshoot": 0.0011444091796875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.00320 rms=0.00090 score=0.00501 stable dom=36.9Hz tq=19% lag=+0.00009 over=0.00114

**[    11.8s | measure | measurement]** baseline_1: peak=0.00313 rms=0.00090 score=0.00494 stable dom=36.9Hz tq=19% lag=+0.00009 over=0.00122
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.022401025451882238,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0031280517578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.341859691673586e-05,
        "prominence": 10.954761050510886
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 2.936104125922062e-05,
        "prominence": 7.407959124192118
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.8532304286281926e-05,
        "prominence": 7.198864032296881
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 2.749506470312088e-05,
        "prominence": 6.9371625358747115
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.6004940532116216e-05,
        "prominence": 6.561195660200418
      }
    ],
    "ring_score": 0.22521954723060914,
    "rms": 0.000903519503015631,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 8.770543285924145e-05,
      "lag_per_speed": 3.343985230440817e-06,
      "legs": 6,
      "loop_peak": 0.003196060651071753,
      "loop_rms": 0.0009000641215143402,
      "loop_score": 0.004996188894100433,
      "move_peak": 0.0031280517578125,
      "move_rms": 0.0014289694336355654,
      "move_score": 0.005985990625083631,
      "overshoot": 0.001220703125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    15.5s | measure | measurement]** baseline_2: peak=0.00313 rms=0.00090 score=0.00493 stable dom=36.9Hz tq=20% lag=+0.00009 over=0.00114
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.022226368503675407,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0031280517578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.3373786702240013e-05,
        "prominence": 11.229968299313894
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.9670751035426994e-05,
        "prominence": 7.6820960049465095
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 2.9025016250789635e-05,
        "prominence": 7.514907900965094
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 2.7528138862935532e-05,
        "prominence": 7.127349264940049
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.5235108992976633e-05,
        "prominence": 6.533657666699022
      }
    ],
    "ring_score": 0.22750560571477066,
    "rms": 0.0009025242498994605,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 8.922696453214032e-05,
      "lag_per_speed": 3.371997918136548e-06,
      "legs": 6,
      "loop_peak": 0.003196630364080669,
      "loop_rms": 0.0008990067309415145,
      "loop_score": 0.0049946438259636985,
      "move_peak": 0.0031280517578125,
      "move_rms": 0.001426827125325448,
      "move_score": 0.0059817060084633965,
      "overshoot": 0.0011444091796875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    19.1s | measure | measurement]** baseline_3: peak=0.00313 rms=0.00090 score=0.00494 stable dom=36.9Hz tq=19% lag=+0.00009 over=0.00122
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02363962409469271,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0031280517578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.542041449330121e-05,
        "prominence": 11.640611375596754
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.248021578395356e-05,
        "prominence": 8.324221026038616
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.172956192943341e-05,
        "prominence": 8.131839034470673
      },
      {
        "freq_hz": 398.77811718966916,
        "magnitude": 3.0136775002429315e-05,
        "prominence": 7.72363021849608
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 2.823096839234253e-05,
        "prominence": 7.235198874296533
      }
    ],
    "ring_score": 0.2311863871758224,
    "rms": 0.0009035534940927098,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 9.118321954015313e-05,
      "lag_per_speed": 3.3641559493380882e-06,
      "legs": 6,
      "loop_peak": 0.003196470876648098,
      "loop_rms": 0.0009000563524049873,
      "loop_score": 0.004996583581458073,
      "move_peak": 0.0031280517578125,
      "move_rms": 0.001428163192721903,
      "move_score": 0.005984378143256306,
      "overshoot": 0.001220703125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    19.1s | baseline | noise]** baseline spread 0.0% over 3 runs -> a step must improve the score by >= 3.0%
```json
{
  "improve_pct": 3.0,
  "scores": [
    0.004935090763843762,
    0.004933100257611421,
    0.00493515874599792
  ],
  "spread_pct": 0.041711256894809166
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00005 mm, torque rms 0.56% (about mean -2.6%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 5.208144581871342e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.6193,
  "torque_peak_pct": 4.7,
  "torque_rms_pct": 0.5570255918716841
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00009 mm at 46.9165 mm/s, limit 100%, may end a move 0.00424 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | cap]** speed gain capped at 150.0 Hz (0.25 x torque filter 600 Hz)

**[    20.1s | speed | start]** speed ladder from 150.0 Hz, cap 150.0 Hz

**[    20.1s | speed | skip]** already at/above cap - nothing to climb

**[    20.1s | position | start]** position ladder from 360.0 rad/s toward ~300.0 (cap 360.0)

**[    20.1s | position | skip]** already at/above cap - leaving it alone

**[    20.1s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    20.1s | integral | skip]** already at/below floor

**[    20.1s | feedforward | start]** speed FF trim from 100% (lag +0.00009 mm at 46.9165 mm/s, limit 100%, may end a move 0.00422 mm past the target)

**[    20.1s | feedforward | done]** speed FF settled at 100%

**[    20.7s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    24.3s | measure | measurement]** sff_filter_636hz: peak=0.00237 rms=0.00067 score=0.00370 stable dom=36.9Hz tq=22% lag=+0.00006 over=0.00092
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/06_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03932809553252285,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0023651123046875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.826022829215532e-05,
        "prominence": 9.668046820881868
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.7776858339052557e-05,
        "prominence": 7.0189849602655086
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.737176729930597e-05,
        "prominence": 6.916621767106185
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.5843604229785604e-05,
        "prominence": 6.530467455813309
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 2.488085368660828e-05,
        "prominence": 6.287188266332459
      }
    ],
    "ring_score": 0.30154992520290547,
    "rms": 0.0006663826050730984,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.064390524839744e-05,
      "lag_per_speed": 2.412613211793423e-06,
      "legs": 6,
      "loop_peak": 0.0023973737045346237,
      "loop_rms": 0.0006639441167796854,
      "loop_score": 0.0037252619380939945,
      "move_peak": 0.0023651123046875,
      "move_rms": 0.0010508619267091284,
      "move_score": 0.004466836158105757,
      "overshoot": 0.00091552734375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    24.3s | feedforward | accept]** filter 636 Hz accepted: error while moving +25.4%, lag +0.00006, past target 0.00092 (allowed 0.00422)

**[    24.9s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    28.6s | measure | measurement]** sff_filter_1250hz: peak=0.00191 rms=0.00056 score=0.00302 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/07_sff_filter_1250hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.056132355953032294,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.7135434941501695e-05,
        "prominence": 9.47981115605209
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.606111372146734e-05,
        "prominence": 6.652795018695365
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.550066728377089e-05,
        "prominence": 6.509726103498498
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 2.3425244998260642e-05,
        "prominence": 5.979919158549772
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 2.314043781813288e-05,
        "prominence": 5.9072145224588795
      }
    ],
    "ring_score": 0.3514966725105662,
    "rms": 0.0005559896986450928,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.292756605012464e-05,
      "lag_per_speed": 2.090271410361857e-06,
      "legs": 6,
      "loop_peak": 0.001954578596066782,
      "loop_rms": 0.0005537955299866882,
      "loop_score": 0.0030621696560401584,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.000873708555275307,
      "move_score": 0.003654765743363114,
      "overshoot": 0.0009918212890625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    28.6s | feedforward | accept]** filter 1250 Hz accepted: error while moving +18.2%, lag +0.00005, past target 0.00099 (allowed 0.00422)

**[    28.6s | feedforward | start]** torque FF 120% (search 50-200%)

**[    29.2s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    32.8s | measure | measurement]** ff_138pct: peak=0.00191 rms=0.00056 score=0.00302 stable dom=36.9Hz tq=20% lag=+0.00006 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/08_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05749555615100965,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.159790548591076e-05,
        "prominence": 8.26235835905698
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.670220377676755e-05,
        "prominence": 6.982208889718727
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.469609307896379e-05,
        "prominence": 6.457642300943301
      },
      {
        "freq_hz": 331.01916134407077,
        "magnitude": 2.4608082661521043e-05,
        "prominence": 6.434628952524799
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.3920874118859812e-05,
        "prominence": 6.254934660781185
      }
    ],
    "ring_score": 0.38090840038559154,
    "rms": 0.0005556348944827799,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.281752192396724e-05,
      "lag_per_speed": 2.3707960187479817e-06,
      "legs": 6,
      "loop_peak": 0.0019349663029624795,
      "loop_rms": 0.0005528088544724096,
      "loop_score": 0.0030405840119072988,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008697614186224805,
      "move_score": 0.003646871470057461,
      "overshoot": 0.0009918212890625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 138.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    32.8s | feedforward | stall]** 138% no better - back to 120%

**[    33.4s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    34.0s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    37.6s | measure | measurement]** ff_104.3pct: peak=0.00191 rms=0.00056 score=0.00302 stable dom=36.9Hz tq=19% lag=+0.00004 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/09_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05271727893196842,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.7358304545624285e-05,
        "prominence": 9.56345784133244
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.8381696673837053e-05,
        "prominence": 7.265510651701072
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.517115864378003e-05,
        "prominence": 6.443635958192233
      },
      {
        "freq_hz": 51.09691752291025,
        "magnitude": 2.4599771861155973e-05,
        "prominence": 6.297365042710877
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.2928320835655682e-05,
        "prominence": 5.869485576267151
      }
    ],
    "ring_score": 0.3338491766369392,
    "rms": 0.0005574921977274352,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 4.064663183315527e-05,
      "lag_per_speed": 1.6944416550164363e-06,
      "legs": 6,
      "loop_peak": 0.001941809640774205,
      "loop_rms": 0.0005560552263847007,
      "loop_score": 0.0030539200935436064,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008774121302556621,
      "move_score": 0.003662172893323824,
      "overshoot": 0.000762939453125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 104.30000000000001
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    37.6s | feedforward | stall]** 104.3% no better - back to 120%

**[    38.2s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    42.8s | rest | standstill]** verify: rest FERR rms 0.00006 mm, torque rms 0.69% (about mean -2.8%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 6.396873112870662e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.8025,
  "torque_peak_pct": 5.2,
  "torque_rms_pct": 0.6860202256493609
}
```

**[    42.8s | measure | measurement]** verify: peak=0.00198 rms=0.00056 score=0.00309 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00084
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022058_X/X/10_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.057532258149075075,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.656675219842212e-05,
        "prominence": 9.377049750245261
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.8190493082605453e-05,
        "prominence": 7.229071225279418
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.6896965979864533e-05,
        "prominence": 6.897363669468223
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.565271684698611e-05,
        "prominence": 6.578292783506304
      },
      {
        "freq_hz": 356.01221882810296,
        "magnitude": 2.5529859105900778e-05,
        "prominence": 6.5467875750560545
      }
    ],
    "ring_score": 0.36542098292028746,
    "rms": 0.0005554283057617583,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.042790687321937e-05,
      "lag_per_speed": 1.932187969933518e-06,
      "legs": 6,
      "loop_peak": 0.0020208438885992767,
      "loop_rms": 0.0005535521086735621,
      "loop_score": 0.003127948105946401,
      "move_peak": 0.001983642578125,
      "move_rms": 0.000873070458083318,
      "move_score": 0.003729783494291636,
      "overshoot": 0.0008392333984375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 999.9999999999991,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    42.8s | verify | ok]** verify: peak=0.00198 rms=0.00056 score=0.00309 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00084

**[    43.0s | finalize | preset]** final tune saved as backup 20261209_022141_one_click

**[    43.0s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 0.004935090763843762,
  "baseline_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "final_score": 0.0030944991896485166,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "improvement_pct": 37.29600249057377,
  "measurements": 9,
  "notch_applied": false,
  "preset": "20261209_022141_one_click",
  "reason": "score improved 37.3%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-09T02:21:41
**[    43.6s | finalize | ferr-window]** 6065 restored to its value before the run

