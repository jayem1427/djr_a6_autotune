# DJR A6 Autotune tune: axis Y

- started: 2026-12-30T05:21:55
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

**[     0.4s | baseline | backup]** backup saved  20261230_052156_pre_one_click

**[    12.0s | sweep | ok]** passed  +8 mm  F180  out trq +13.8 % mean 20.5 % peak  back trq -11.6 % mean 17.3 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05600000000000001,
  "legs": {
    "back": {
      "ferr_peak": 0.0023651123046875,
      "torque_mean_pct": -11.621248669741044,
      "torque_peak_pct": 17.3
    },
    "out": {
      "ferr_peak": 0.0019073486328125,
      "torque_mean_pct": 13.771018091521816,
      "torque_peak_pct": 20.5
    }
  }
}
```

**[    21.7s | measure | measurement]** warmup_1: peak 6.0 µm, RMS 1.27 µm, score 8.6, torque 26 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.67 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016562927468901152,
    "ms": 0.10008741159282888,
    "n_samples": 3997,
    "peak_abs": 0.00640869140625,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00010082218834908286,
        "prominence": 27.708646139001765
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 7.123961078991444e-05,
        "prominence": 19.578559033289498
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 6.465009964460934e-05,
        "prominence": 17.76758433075589
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.455640090203482e-05,
        "prominence": 17.74183339890072
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.4500240834245e-05,
        "prominence": 17.72639910342458
      }
    ],
    "rest_noise_pct": 0.6690687947042643,
    "ring_score": 0.1407525404304609,
    "rms": 0.0013053619918166498,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.10 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.186045634388411e-05,
      "lag_per_speed": 8.400637300795986e-06,
      "legs": 4,
      "loop_peak": 0.005859640385531129,
      "loop_rms": 0.001257476751418018,
      "loop_score": 0.008374593888367164,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.0018720604810024241,
      "move_score": 0.009771342641692347,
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

**[    21.7s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 6.0 µm, RMS 1.27 µm, score 8.6, torque 26 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.67 %, stable

**[    25.8s | measure | measurement]** baseline_1: peak 6.1 µm, RMS 1.27 µm, score 8.6, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.71 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01644854790508806,
    "ms": 0.10044844246150746,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 9.534626185972869e-05,
        "prominence": 25.200827020499062
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.808947347496596e-05,
        "prominence": 17.99662629127387
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 6.325267259024207e-05,
        "prominence": 16.718218726561503
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.5494950052581616e-05,
        "prominence": 14.66778675438597
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 5.5365302023954683e-05,
        "prominence": 14.63351967899939
      }
    ],
    "rest_noise_pct": 0.710835726056719,
    "ring_score": 0.1459273064710312,
    "rms": 0.0012989167807610166,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.10 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.005952630431868e-05,
      "lag_per_speed": 8.422403085458825e-06,
      "legs": 4,
      "loop_peak": 0.005962628179635782,
      "loop_rms": 0.0012595092496572194,
      "loop_score": 0.008481646678950221,
      "move_peak": 0.006103515625,
      "move_rms": 0.0018743116416838272,
      "move_score": 0.009852138908367655,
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

**[    29.9s | measure | measurement]** baseline_2: peak 6.0 µm, RMS 1.27 µm, score 8.6, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.9 µm, rest noise 0.69 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01708136975824853,
    "ms": 0.09056242184745855,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 9.015618170357562e-05,
        "prominence": 22.994367988570904
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.311913719539672e-05,
        "prominence": 16.098559636920417
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 5.886093720792135e-05,
        "prominence": 15.01250413156561
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.492471320012166e-05,
        "prominence": 14.008568720698449
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 4.852083509561549e-05,
        "prominence": 12.375257206096821
      }
    ],
    "rest_noise_pct": 0.6875968517863753,
    "ring_score": 0.14730260842249177,
    "rms": 0.0012983454279258456,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.09 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.210603771291577e-05,
      "lag_per_speed": 8.252063966397854e-06,
      "legs": 4,
      "loop_peak": 0.0058891836162736095,
      "loop_rms": 0.0012589949687187452,
      "loop_score": 0.0084071735537111,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.0018747686577299885,
      "move_score": 0.009776758995147477,
      "overshoot": 0.002899169921875,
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

**[    34.0s | measure | measurement]** baseline_3: peak 6.0 µm, RMS 1.26 µm, score 8.5, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.70 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016850745032208375,
    "ms": 0.08256200487024677,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00010394697502530026,
        "prominence": 27.498274538205145
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 6.712790307574637e-05,
        "prominence": 17.75810703006619
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 5.8733717523579196e-05,
        "prominence": 15.53749773593381
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 5.284941510041259e-05,
        "prominence": 13.980856347777227
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.092637393669637e-05,
        "prominence": 13.472132415644838
      }
    ],
    "rest_noise_pct": 0.6996433058992017,
    "ring_score": 0.14474138744331735,
    "rms": 0.0012923768914333536,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.08 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 7.948650310991148e-05,
      "lag_per_speed": 8.242702804033583e-06,
      "legs": 4,
      "loop_peak": 0.005813046261691541,
      "loop_rms": 0.0012489104253346633,
      "loop_score": 0.008310867112360868,
      "move_peak": 0.005950927734375,
      "move_rms": 0.0018574844257649068,
      "move_score": 0.009665896585904814,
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

**[    34.0s | baseline | noise]** score 8.56  spread 2.0 %  n 3  improvement limit 4.1 %
```json
{
  "improve_pct": 4.073639847122735,
  "scores": [
    0.008640895057099942,
    0.008562847082735626,
    0.00846648528169469
  ],
  "spread_pct": 2.0368199235613673
}
```

**[    34.0s | baseline | rest-noise]** torque noise at rest 0.70 %  limit 2.10 %
```json
{
  "limit_pct": 2.098929917697605,
  "rest_noise_pct": 0.6996433058992017
}
```

**[    34.1s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.008562847082735626,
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
  "final_score": 0.008562847082735626,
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

**FINAL STATUS: DRY_RUN** 2026-12-30T05:22:29
