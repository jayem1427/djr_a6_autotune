# DJR A6 Autotune tune: axis X

- started: 2026-12-30T05:10:58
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
    "axis": "X",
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
      "axis": "X",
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

**[     0.0s | preflight | info]** 0x6072 torque limit 80 %  guard 64 %

**[     0.0s | preflight | stimulus]** test move +8 mm  F1800  3 cycles
```json
{
  "direction": 1.0,
  "spec": "3x 0<->8 mm @ F1800 (~3.6s per measurement)"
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
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 600.0
  }
}
```

**[     0.2s | baseline | backup]** backup saved  20261230_051058_pre_one_click

**[     6.1s | sweep | ok]** passed  +8 mm  F180  out trq +7.3 % mean 15.7 % peak  back trq -7.4 % mean 15.8 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05,
  "legs": {
    "back": {
      "ferr_peak": 0.0009918212890625,
      "torque_mean_pct": -7.378183753103938,
      "torque_peak_pct": 15.8
    },
    "out": {
      "ferr_peak": 0.001373291015625,
      "torque_mean_pct": 7.3418588151826905,
      "torque_peak_pct": 15.700000000000001
    }
  }
}
```

**[    15.8s | measure | measurement]** warmup_1: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 22 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 1.07 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1435959234348128,
    "ms": 0.022568892826989897,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 6.550013104306573e-05,
        "prominence": 16.83581529861709
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 6.362248599282622e-05,
        "prominence": 16.35319511513363
      },
      {
        "freq_hz": 377.2829622217078,
        "magnitude": 5.3207661579691475e-05,
        "prominence": 13.676222452715919
      },
      {
        "freq_hz": 375.5316487365938,
        "magnitude": 5.1579230169293505e-05,
        "prominence": 13.257658855737754
      },
      {
        "freq_hz": 390.5429071804283,
        "magnitude": 5.0532467814369494e-05,
        "prominence": 12.988604467778451
      }
    ],
    "rest_noise_pct": 1.073921814255615,
    "ring_score": 0.6465857354386216,
    "rms": 0.0004936336013172455,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 1.6781393550496246e-05,
      "lag_per_speed": 2.028814549034569e-06,
      "legs": 4,
      "loop_peak": 0.0020127773345123045,
      "loop_rms": 0.00047818367153826984,
      "loop_score": 0.0029691446775888444,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0007098446308247857,
      "move_score": 0.0034033318397745714,
      "overshoot": 0.0009918212890625,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    15.8s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 22 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 1.07 %, stable

**[    19.9s | measure | measurement]** baseline_1: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 18 %, strongest at 385.3 Hz, lag +0.0 µm, overshoot 0.8 µm, rest noise 1.07 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 385.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.141639716199001,
    "ms": 0.022792326208899028,
    "n_samples": 3997,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 5.9303916212381284e-05,
        "prominence": 15.368768521195847
      },
      {
        "freq_hz": 384.28821616216396,
        "magnitude": 5.764811391188658e-05,
        "prominence": 14.939662925841356
      },
      {
        "freq_hz": 382.5369026770499,
        "magnitude": 5.447189993775909e-05,
        "prominence": 14.116538578246221
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.4187441342882524e-05,
        "prominence": 11.451293623015392
      },
      {
        "freq_hz": 387.04028021020025,
        "magnitude": 4.373060495820356e-05,
        "prominence": 11.332903251913303
      }
    ],
    "rest_noise_pct": 1.0662311228069805,
    "ring_score": 0.6280030474329075,
    "rms": 0.0004916737740778704,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 1.6945114463184012e-05,
      "lag_per_speed": 2.0688190972431803e-06,
      "legs": 4,
      "loop_peak": 0.0019370578738253195,
      "loop_rms": 0.0004786871367864901,
      "loop_score": 0.0028944321473983,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0007104612111181186,
      "move_score": 0.003328271055048737,
      "overshoot": 0.0008392333984375,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    23.9s | measure | measurement]** baseline_2: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 19 %, strongest at 382.5 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 1.04 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 382.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.13780730471456346,
    "ms": 0.022354881164122344,
    "n_samples": 3997,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 382.5369026770499,
        "magnitude": 5.276620426492983e-05,
        "prominence": 13.562762422191703
      },
      {
        "freq_hz": 385.03877908435567,
        "magnitude": 4.8893734904315186e-05,
        "prominence": 12.567402178700767
      },
      {
        "freq_hz": 383.2874655992416,
        "magnitude": 4.709996139633701e-05,
        "prominence": 12.10633956737894
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.567733753503195e-05,
        "prominence": 11.740675413289969
      },
      {
        "freq_hz": 375.5316487365938,
        "magnitude": 4.542866774091588e-05,
        "prominence": 11.6767585675332
      }
    ],
    "rest_noise_pct": 1.0404502682097474,
    "ring_score": 0.6411529541971985,
    "rms": 0.0004928157375326904,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 1.964650952253219e-05,
      "lag_per_speed": 2.0914282880909643e-06,
      "legs": 4,
      "loop_peak": 0.0019282121509054287,
      "loop_rms": 0.0004774786630232824,
      "loop_score": 0.0028831694769519936,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0007086703071374166,
      "move_score": 0.0033246892470873333,
      "overshoot": 0.0009918212890625,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    28.0s | measure | measurement]** baseline_3: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 20 %, strongest at 385.0 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 1.08 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 385.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.14001891470627242,
    "ms": 0.022309227739107367,
    "n_samples": 3997,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 385.03877908435567,
        "magnitude": 7.154254135853383e-05,
        "prominence": 18.420462127693625
      },
      {
        "freq_hz": 383.2874655992416,
        "magnitude": 6.004319526094578e-05,
        "prominence": 15.459660550596794
      },
      {
        "freq_hz": 378.03352514389957,
        "magnitude": 4.9588178090163466e-05,
        "prominence": 12.767748239659438
      },
      {
        "freq_hz": 386.79009256946966,
        "magnitude": 4.428597212097369e-05,
        "prominence": 11.402559326964475
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.105513033117376e-05,
        "prominence": 10.57069624662842
      }
    ],
    "rest_noise_pct": 1.080466190513593,
    "ring_score": 0.6197798775452206,
    "rms": 0.0004908704455671177,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.021953271693938e-05,
      "lag_per_speed": 2.092532383542494e-06,
      "legs": 4,
      "loop_peak": 0.0019373984080647854,
      "loop_rms": 0.0004804686563401033,
      "loop_score": 0.002898335720744992,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0007130323440144481,
      "move_score": 0.0033334133208413963,
      "overshoot": 0.00091552734375,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    28.0s | baseline | noise]** score 2.87  spread 0.2 %  n 3  improvement limit 4.0 %
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.0028676439308670818,
    0.0028652986091625573,
    0.00287126316604721
  ],
  "spread_pct": 0.20799503105845096
}
```

**[    28.0s | baseline | rest-noise]** torque noise at rest 1.07 %  limit 3.20 %
```json
{
  "limit_pct": 3.1986933684209413,
  "rest_noise_pct": 1.0662311228069805
}
```

**[    28.0s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.0028676439308670818,
  "baseline_values": {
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
  },
  "final_score": 0.0028676439308670818,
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
  },
  "improvement_pct": null,
  "measurements": 4,
  "notch_applied": false,
  "preset": null,
  "reason": "dry run, baseline only, nothing written"
}
```


---

**FINAL STATUS: DRY_RUN** 2026-12-30T05:11:26
