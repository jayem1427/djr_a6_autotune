# DJR A6 Autotune tune: axis Z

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
    "axis": "Z",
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
      "axis": "Z",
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

**[     0.4s | preflight | machine]** drive ready
```json
{
  "enabled": true,
  "max_limit": 10.0,
  "min_limit": -10.0,
  "opmode": null,
  "position": 0.0,
  "vertical": true
}
```

**[     0.4s | preflight | info]** 0x6072 torque limit 80 %  guard 64 %

**[     0.4s | preflight | stimulus]** test move +8 mm  F1800  3 cycles
```json
{
  "direction": 1.0,
  "spec": "3x 0<->8 mm @ F1800 (~3.6s per measurement)"
}
```

**[     0.5s | baseline | params]** baseline snapshot (15 keys)
```json
{
  "abort_ferr": 0.4000244140625,
  "values": {
    "following_error": 0.500030517578125,
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 150.0
  }
}
```

**[     0.6s | baseline | backup]** backup saved  20261230_052156_pre_one_click

**[    17.6s | sweep | ok]** passed  +8 mm  F180  out trq +32.9 % mean 40.9 % peak  back trq -6.5 % mean 33.9 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.19999999999999998,
  "legs": {
    "back": {
      "ferr_peak": 0.0537109375,
      "torque_mean_pct": -6.470095778644911,
      "torque_peak_pct": 33.9
    },
    "out": {
      "ferr_peak": 0.0188446044921875,
      "torque_mean_pct": 32.92770485987939,
      "torque_peak_pct": 40.900000000000006
    }
  }
}
```

**[    21.7s | measure | measurement]** warmup_1: peak 31.7 µm, RMS 11.81 µm, score 55.4, torque 44 %, strongest at 25.5 Hz, lag -1.1 µm, overshoot 31.7 µm, rest noise 0.25 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Z/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.001991851909057458,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0363922119140625,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00041816281416149687,
        "prominence": 111.68657099485675
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.00040287507516249517,
        "prominence": 107.60338834628335
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00040273306110482954,
        "prominence": 107.56545799332851
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0003668893778237487,
        "prominence": 97.99201448779596
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.0003128268089015079,
        "prominence": 83.55251212743961
      }
    ],
    "rest_noise_pct": 0.25345763319694903,
    "ring_score": 0.03775539428559924,
    "rms": 0.012523415919782758,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0011162491827052038,
      "lag_per_speed": -2.109851824992633e-05,
      "legs": 4,
      "loop_peak": 0.03173828125,
      "loop_rms": 0.011803597491498669,
      "loop_score": 0.055345476232997334,
      "move_peak": 0.0250244140625,
      "move_rms": 0.008781118685468846,
      "move_score": 0.04258665143343769,
      "overshoot": 0.03173828125,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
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

**[    21.8s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 31.7 µm, RMS 11.81 µm, score 55.4, torque 44 %, strongest at 25.5 Hz, lag -1.1 µm, overshoot 31.7 µm, rest noise 0.25 %, stable

**[    25.8s | measure | measurement]** baseline_1: peak 31.2 µm, RMS 11.65 µm, score 54.5, torque 45 %, strongest at 30.0 Hz, lag -1.1 µm, overshoot 31.2 µm, rest noise 0.23 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Z/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 30.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.002402184177105109,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0316619873046875,
    "peaks": [
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.00040568683201855696,
        "prominence": 111.58311747785277
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0004027888695846542,
        "prominence": 110.78604037998485
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0003834884241598889,
        "prominence": 105.47750261332655
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0003769664117044353,
        "prominence": 103.68363989811867
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.00031505290559588015,
        "prominence": 86.6544896267077
      }
    ],
    "rest_noise_pct": 0.23369616823059586,
    "ring_score": 0.038429833589618816,
    "rms": 0.01209789146948581,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0011068352302256571,
      "lag_per_speed": -2.005668161940254e-05,
      "legs": 4,
      "loop_peak": 0.0312042236328125,
      "loop_rms": 0.011643735571227061,
      "loop_score": 0.05449169477526662,
      "move_peak": 0.0241851806640625,
      "move_rms": 0.008833630802781928,
      "move_score": 0.04185244226962635,
      "overshoot": 0.0312042236328125,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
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

**[    29.9s | measure | measurement]** baseline_2: peak 31.7 µm, RMS 11.67 µm, score 55.1, torque 43 %, strongest at 28.3 Hz, lag -1.1 µm, overshoot 31.7 µm, rest noise 0.24 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Z/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0023839517918437005,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.03173828125,
    "peaks": [
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.00046569295564518313,
        "prominence": 131.70732307005096
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0004098505599445026,
        "prominence": 115.91397175906636
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0003616852422755099,
        "prominence": 102.29185233874381
      },
      {
        "freq_hz": 43.28246184638956,
        "magnitude": 0.0002695412912891523,
        "prominence": 76.23169193821215
      },
      {
        "freq_hz": 29.021766324746757,
        "magnitude": 0.00025929817420639983,
        "prominence": 73.33473265525849
      }
    ],
    "rest_noise_pct": 0.23774834128037292,
    "ring_score": 0.037859938318930024,
    "rms": 0.012081686747900638,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0010796575587194877,
      "lag_per_speed": -1.7631922847836324e-05,
      "legs": 4,
      "loop_peak": 0.03173828125,
      "loop_rms": 0.011666773748906963,
      "loop_score": 0.055071828747813925,
      "move_peak": 0.025482177734375,
      "move_rms": 0.008863585149520565,
      "move_score": 0.043209348033416126,
      "overshoot": 0.03173828125,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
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

**[    34.1s | measure | measurement]** baseline_3: peak 33.6 µm, RMS 11.88 µm, score 57.3, torque 43 %, strongest at 30.0 Hz, lag -1.1 µm, overshoot 33.6 µm, rest noise 0.25 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/Z/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 30.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0029254751806366405,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0335693359375,
    "peaks": [
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005363437044019656,
        "prominence": 141.87430090089563
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.000527964993259725,
        "prominence": 139.65795385328485
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00036440025956521407,
        "prominence": 96.39160793649131
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 0.0003067109109110896,
        "prominence": 81.13154998753491
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.00029374759394359186,
        "prominence": 77.70247732941327
      }
    ],
    "rest_noise_pct": 0.24695930066300414,
    "ring_score": 0.03925217373843333,
    "rms": 0.012212439773568142,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0011250082515339994,
      "lag_per_speed": -1.57533898370642e-05,
      "legs": 4,
      "loop_peak": 0.0335693359375,
      "loop_rms": 0.011878583747724129,
      "loop_score": 0.05732650343294826,
      "move_peak": 0.0266265869140625,
      "move_rms": 0.008934237167106191,
      "move_score": 0.04449506124827488,
      "overshoot": 0.0335693359375,
      "v_cruise": 29.967385587567033
    }
  },
  "gains": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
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

**[    34.1s | baseline | noise]** score 55.08  spread 5.1 %  n 3  improvement limit 10.3 %
```json
{
  "improve_pct": 10.277103117618484,
  "scores": [
    0.054502995971341256,
    0.055080545835447164,
    0.057333338217969265
  ],
  "spread_pct": 5.138551558809242
}
```

**[    34.1s | baseline | rest-noise]** torque noise at rest 0.24 %  limit 0.90 %
```json
{
  "limit_pct": 0.9,
  "rest_noise_pct": 0.23774834128037292
}
```

**[    34.1s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.055080545835447164,
  "baseline_values": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
  },
  "final_score": 0.055080545835447164,
  "final_values": {
    "inertia_ratio_pct": 150.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 50.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 101.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 26.0,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 150.0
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
