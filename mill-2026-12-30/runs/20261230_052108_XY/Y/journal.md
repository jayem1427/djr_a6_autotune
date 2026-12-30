# DJR A6 Autotune tune: axis Y

- started: 2026-12-30T05:21:08
- engine: djr_a6_autotune v3.0
- speed ceiling: 120 Hz
- stimulus: 3x 0<->8 mm @ F1800 (~3.6s per measurement)
- dry run: True
- io: standalone

**[     0.0s | setup | config]** campaign configuration
```json
{
  "config": {
    "allow_notch": true,
    "axis": "Y",
    "backoff_ratio": 0.75,
    "baseline_repeats": 3,
    "baseline_warmup": 1,
    "dry_run": true,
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
    "improvement_min_pct": 4.0,
    "inertia_change_min_pct": 10.0,
    "integral_floor_k": 0.0,
    "integral_improve_min_pct": 0.5,
    "integral_min_ms": 3.0,
    "integral_peak_guard_pct": 10.0,
    "integral_skip_improved_pct": 0.0,
    "integral_step_ratio": 0.7,
    "keep_best_min_improve_pct": 1.0,
    "ladder_steps_limit": 20,
    "lag_feed_ratio": 0.6,
    "live_writes": false,
    "margin_ratio": 0.5,
    "max_noise_threshold_pct": 15.0,
    "max_stall_steps": 2,
    "max_steps_per_phase": 6,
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
    "pos_gain_max_rad_s": 250.00000000000003,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "racking_gate_floor": 0.002,
    "racking_gate_ratio": 0.5,
    "rescue_max_steps": 3,
    "resonance_vs_rms": 0.1,
    "rest_capture_s": 1.0,
    "rest_ferr_rms_max": 0.002,
    "rest_noise_floor_pct": 0.9,
    "rest_noise_max_pct": 0.0,
    "rest_noise_max_ratio": 3.0,
    "rest_torque_rms_max_pct": 5.0,
    "ring_fail": 0.85,
    "save_presets": true,
    "score_skip_first_cycle": true,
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
    "speed_gain_max_hz": 120.0,
    "speed_step_ratio": 1.15,
    "speed_vs_filter_cap": 0.25,
    "stimulus": {
      "axis": "Y",
      "cycles": 3,
      "dwell_s": 0.25,
      "feed": 1800.0,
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
    "torque_filter_max_hz": 1000.0000000000001,
    "torque_filter_ratio": 6.0,
    "torque_guard_drive_ratio": 0.8,
    "torque_guard_pct": 250.0,
    "verify_hf_margin": 0.12,
    "verify_offsets": []
  }
}
```

**[     0.2s | preflight | machine]** drive ready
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

**[     0.2s | preflight | info]** 0x6072 torque limit 80 %  guard 64 %

**[     0.2s | preflight | stimulus]** test move +8 mm  F1800  3 cycles
```json
{
  "direction": 1.0,
  "spec": "3x 0<->8 mm @ F1800 (~3.6s per measurement)"
}
```

**[     0.3s | baseline | params]** baseline snapshot (15 keys)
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 920.0
  }
}
```

**[     0.4s | baseline | backup]** backup saved  20261230_052109_pre_one_click

**[    11.8s | sweep | ok]** passed  +8 mm  F180  out trq +14.8 % mean 20.9 % peak  back trq -11.7 % mean 18.1 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05600000000000001,
  "legs": {
    "back": {
      "ferr_peak": 0.0023651123046875,
      "torque_mean_pct": -11.723696346222066,
      "torque_peak_pct": 18.1
    },
    "out": {
      "ferr_peak": 0.0016021728515625,
      "torque_mean_pct": 14.779673643135864,
      "torque_peak_pct": 20.900000000000002
    }
  }
}
```

**[    15.8s | measure | measurement]** warmup_1: peak 6.0 µm, RMS 1.26 µm, score 8.6, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.67 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016259889088545358,
    "ms": 0.09277618774352227,
    "n_samples": 3997,
    "peak_abs": 0.0063323974609375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 9.114558116384775e-05,
        "prominence": 23.937259538127407
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 7.291679975851834e-05,
        "prominence": 19.149895565114143
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.271963254173692e-05,
        "prominence": 19.098114197545453
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.757335408981419e-05,
        "prominence": 15.120297679060979
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 5.3146849386586764e-05,
        "prominence": 13.95777953418876
      }
    ],
    "rest_noise_pct": 0.6746666534604436,
    "ring_score": 0.14135535836326468,
    "rms": 0.0013000195266742339,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.09 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.628092098645386e-05,
      "lag_per_speed": 8.343984320436263e-06,
      "legs": 4,
      "loop_peak": 0.00586077053547411,
      "loop_rms": 0.001252349374498167,
      "loop_score": 0.008365469284470444,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.0018630426875485039,
      "move_score": 0.009753307054784508,
      "overshoot": 0.0028228759765625,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    15.8s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 6.0 µm, RMS 1.26 µm, score 8.6, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.67 %, stable

**[    19.9s | measure | measurement]** baseline_1: peak 6.0 µm, RMS 1.26 µm, score 8.5, torque 25 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.65 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.017838981334452445,
    "ms": 0.07999766146552097,
    "n_samples": 3997,
    "peak_abs": 0.005950927734375,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 9.696017948980439e-05,
        "prominence": 27.7757691254619
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.115952994690687e-05,
        "prominence": 20.38476707945361
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 6.293557235133204e-05,
        "prominence": 18.028885018650545
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.87691706718402e-05,
        "prominence": 16.83535369741706
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 5.790715517009164e-05,
        "prominence": 16.58841579275224
      }
    ],
    "rest_noise_pct": 0.6533867461763246,
    "ring_score": 0.14173020942589165,
    "rms": 0.0012910324522650237,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.08 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.677208372451716e-05,
      "lag_per_speed": 8.329806546899242e-06,
      "legs": 4,
      "loop_peak": 0.005784759417470124,
      "loop_rms": 0.0012501886696859982,
      "loop_score": 0.00828513675684212,
      "move_peak": 0.005950927734375,
      "move_rms": 0.0018587292822162594,
      "move_score": 0.009668386298807518,
      "overshoot": 0.0028228759765625,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    24.0s | measure | measurement]** baseline_2: peak 6.0 µm, RMS 1.26 µm, score 8.5, torque 25 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.69 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016148558617282503,
    "ms": 0.059514609064817085,
    "n_samples": 3997,
    "peak_abs": 0.0060272216796875,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00012083107974937466,
        "prominence": 33.78660859504214
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.164024096542957e-05,
        "prominence": 20.03193868807582
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 6.533344377769872e-05,
        "prominence": 18.268441345238596
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 6.129369735113102e-05,
        "prominence": 17.13885339799219
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 5.043804293331292e-05,
        "prominence": 14.103411294697084
      }
    ],
    "rest_noise_pct": 0.6922003921121745,
    "ring_score": 0.14593910577708355,
    "rms": 0.0012868028584335348,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.06 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 9.233859475590129e-05,
      "lag_per_speed": 8.412355517578635e-06,
      "legs": 4,
      "loop_peak": 0.005859406623036294,
      "loop_rms": 0.0012475858615452957,
      "loop_score": 0.008354578346126885,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.0018550396721210567,
      "move_score": 0.009737301023929614,
      "overshoot": 0.0028228759765625,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    28.0s | measure | measurement]** baseline_3: peak 6.1 µm, RMS 1.26 µm, score 8.6, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.70 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.015442614695665524,
    "ms": 0.06139844742716137,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00012767470262804208,
        "prominence": 35.43319667570673
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.922504266288435e-05,
        "prominence": 19.21182897683469
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.7002836112454704e-05,
        "prominence": 15.819834794759606
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.8184558177493373e-05,
        "prominence": 13.372523228890314
      },
      {
        "freq_hz": 91.81886414812121,
        "magnitude": 4.790622023063502e-05,
        "prominence": 13.295276891046264
      }
    ],
    "rest_noise_pct": 0.6954683789942472,
    "ring_score": 0.14313745399242644,
    "rms": 0.0012877322200870683,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.06 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 8.276092136366684e-05,
      "lag_per_speed": 8.301335649619229e-06,
      "legs": 4,
      "loop_peak": 0.005937915263791953,
      "loop_rms": 0.001247505661779105,
      "loop_score": 0.008432926587350162,
      "move_peak": 0.006103515625,
      "move_rms": 0.0018538539544728713,
      "move_score": 0.009811223533945743,
      "overshoot": 0.00274658203125,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "meta": {
    "abort_reason": "",
    "aborted": false,
    "capture": "bus",
    "capture_error": null,
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    28.1s | baseline | noise]** score 8.54  spread 1.7 %  n 3  improvement limit 4.0 %
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.008469398869675859,
    0.008540884491925955,
    0.008616536081877122
  ],
  "spread_pct": 1.7227397506705378
}
```

**[    28.1s | baseline | rest-noise]** torque noise at rest 0.69 %  limit 2.08 %
```json
{
  "limit_pct": 2.0766011763365237,
  "rest_noise_pct": 0.6922003921121745
}
```

**[    28.1s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.008540884491925955,
  "baseline_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "final_score": 0.008540884491925955,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 143.8,
    "torque_filter_hz": 920.0
  },
  "improvement_pct": null,
  "measurements": 4,
  "notch_applied": false,
  "preset": null,
  "reason": "dry run, baseline only, nothing written"
}
```


---

**FINAL STATUS: DRY_RUN** 2026-12-30T05:21:37
