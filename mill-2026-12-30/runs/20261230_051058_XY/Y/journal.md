# DJR A6 Autotune tune: axis Y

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

**[     0.4s | baseline | backup]** backup saved  20261230_051058_pre_one_click

**[    11.8s | sweep | ok]** passed  +8 mm  F180  out trq +14.0 % mean 21.9 % peak  back trq -11.6 % mean 18.0 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05600000000000001,
  "legs": {
    "back": {
      "ferr_peak": 0.0023651123046875,
      "torque_mean_pct": -11.637211777225968,
      "torque_peak_pct": 18.0
    },
    "out": {
      "ferr_peak": 0.0022125244140625,
      "torque_mean_pct": 13.982369634622207,
      "torque_peak_pct": 21.900000000000002
    }
  }
}
```

**[    15.8s | measure | measurement]** warmup_1: peak 6.1 µm, RMS 1.26 µm, score 8.6, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.1 µm, rest noise 0.80 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.017651429305263155,
    "ms": 0.04832553099344287,
    "n_samples": 3997,
    "peak_abs": 0.0063323974609375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00011011951716853665,
        "prominence": 29.566024685389017
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 7.061930592577806e-05,
        "prominence": 18.9606002273969
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.631192195486655e-05,
        "prominence": 17.80410931563139
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 5.459877145073038e-05,
        "prominence": 14.659241758512144
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.448308241209865e-05,
        "prominence": 14.628180371212563
      }
    ],
    "rest_noise_pct": 0.7952584408822255,
    "ring_score": 0.1446422794072658,
    "rms": 0.001297964573306779,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.05 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 8.824557193870708e-05,
      "lag_per_speed": 8.474642559629249e-06,
      "legs": 4,
      "loop_peak": 0.005934458026534136,
      "loop_rms": 0.0012497696853675713,
      "loop_score": 0.008433997397269279,
      "move_peak": 0.006103515625,
      "move_rms": 0.001856572025960464,
      "move_score": 0.009816659676920927,
      "overshoot": 0.0030517578125,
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

**[    15.8s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 6.1 µm, RMS 1.26 µm, score 8.6, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.1 µm, rest noise 0.80 %, stable

**[    19.9s | measure | measurement]** baseline_1: peak 6.2 µm, RMS 1.27 µm, score 8.7, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.9 µm, rest noise 0.72 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.017400993042421285,
    "ms": 0.09286114915441974,
    "n_samples": 3997,
    "peak_abs": 0.0061798095703125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 9.733918838979064e-05,
        "prominence": 24.933738083594882
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.227291843839564e-05,
        "prominence": 18.512934499348848
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.826129944278028e-05,
        "prominence": 17.485345724647924
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 6.764126699377698e-05,
        "prominence": 17.3265224701857
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.696254814583584e-05,
        "prominence": 14.591135179337495
      }
    ],
    "rest_noise_pct": 0.7192302812343329,
    "ring_score": 0.14397504640046296,
    "rms": 0.0012977676517652301,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.09 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.783626965698766e-05,
      "lag_per_speed": 8.516689361019328e-06,
      "legs": 4,
      "loop_peak": 0.006009913195318167,
      "loop_rms": 0.001258296194130817,
      "loop_score": 0.008526505583579801,
      "move_peak": 0.0061798095703125,
      "move_rms": 0.0018718202143520777,
      "move_score": 0.009923449999016655,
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

**[    24.0s | measure | measurement]** baseline_2: peak 6.0 µm, RMS 1.27 µm, score 8.6, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.79 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01572914317589187,
    "ms": 0.09343662485756382,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 7.862296848020313e-05,
        "prominence": 20.737687527773954
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.521524318877278e-05,
        "prominence": 19.838861858377243
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 6.803229282731353e-05,
        "prominence": 17.944278341590294
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.380942788796271e-05,
        "prominence": 14.192838596139119
      },
      {
        "freq_hz": 91.81886414812121,
        "magnitude": 5.195167592139033e-05,
        "prominence": 13.702835731434433
      }
    ],
    "rest_noise_pct": 0.7908392922668821,
    "ring_score": 0.14527280648422766,
    "rms": 0.0012998929377491227,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.09 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.538045596667114e-05,
      "lag_per_speed": 8.427602399773955e-06,
      "legs": 4,
      "loop_peak": 0.005859102468463414,
      "loop_rms": 0.0012577089617795015,
      "loop_score": 0.008374520392022416,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.001870087856199532,
      "move_score": 0.009767397392086563,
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

**[    28.0s | measure | measurement]** baseline_3: peak 6.1 µm, RMS 1.27 µm, score 8.6, torque 25 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 2.8 µm, rest noise 0.74 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_051058_XY/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.017905424914567283,
    "ms": 0.07959742357300012,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 8.487143018370807e-05,
        "prominence": 22.957057275347218
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.849324085437885e-05,
        "prominence": 18.526885311872192
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.087469338392961e-05,
        "prominence": 16.466127878475856
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.9946722527076924e-05,
        "prominence": 16.215119028212488
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 5.2228070818398775e-05,
        "prominence": 14.127284182245726
      }
    ],
    "rest_noise_pct": 0.7439215915127408,
    "ring_score": 0.14339609007402604,
    "rms": 0.0012975319798753599,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.08 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.81637114823632e-05,
      "lag_per_speed": 8.313679107785107e-06,
      "legs": 4,
      "loop_peak": 0.0059376690285814875,
      "loop_rms": 0.0012566837000547546,
      "loop_score": 0.008451036428690996,
      "move_peak": 0.006103515625,
      "move_rms": 0.0018678188643767954,
      "move_score": 0.00983915335375359,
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

**[    28.0s | baseline | noise]** score 8.63  spread 1.8 %  n 3  improvement limit 4.0 %
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.00871519271730281,
    0.008561049253186091,
    0.00863481458238954
  ],
  "spread_pct": 1.7851392481674035
}
```

**[    28.1s | baseline | rest-noise]** torque noise at rest 0.74 %  limit 2.23 %
```json
{
  "limit_pct": 2.2317647745382225,
  "rest_noise_pct": 0.7439215915127408
}
```

**[    28.1s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.00863481458238954,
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
  "final_score": 0.00863481458238954,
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

**FINAL STATUS: DRY_RUN** 2026-12-30T05:11:26
