# DJR A6 Autotune tune: axis X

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

**[     0.2s | baseline | backup]** backup saved  20261230_052109_pre_one_click

**[     6.1s | sweep | ok]** passed  +8 mm  F180  out trq +7.4 % mean 16.0 % peak  back trq -7.4 % mean 15.7 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05,
  "legs": {
    "back": {
      "ferr_peak": 0.0009918212890625,
      "torque_mean_pct": -7.41078396594537,
      "torque_peak_pct": 15.700000000000001
    },
    "out": {
      "ferr_peak": 0.001373291015625,
      "torque_mean_pct": 7.384639943242284,
      "torque_peak_pct": 16.0
    }
  }
}
```

**[    15.8s | measure | measurement]** warmup_1: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 20 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.94 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12944542928543545,
    "ms": 0.02107557788292399,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 6.156332645362915e-05,
        "prominence": 16.09616869526059
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 5.6796325137433696e-05,
        "prominence": 14.84980236361335
      },
      {
        "freq_hz": 384.28821616216396,
        "magnitude": 5.2298412267271475e-05,
        "prominence": 13.673791116247639
      },
      {
        "freq_hz": 382.5369026770499,
        "magnitude": 4.7884219845157525e-05,
        "prominence": 12.519669174295645
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.217353678918797e-05,
        "prominence": 11.026570553263713
      }
    ],
    "rest_noise_pct": 0.9438157284816501,
    "ring_score": 0.6058600687746301,
    "rms": 0.0004904786798883843,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.6850229680793992e-05,
      "lag_per_speed": 2.2238121686036824e-06,
      "legs": 4,
      "loop_peak": 0.00195680364339472,
      "loop_rms": 0.0004738969743461883,
      "loop_score": 0.0029045975920870964,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0007035577941755486,
      "move_score": 0.0033907581664760975,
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

**[    15.8s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 20 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.94 %, stable

**[    19.9s | measure | measurement]** baseline_1: peak 2.1 µm, RMS 0.48 µm, score 3.0, torque 18 %, strongest at 383.3 Hz, lag +0.0 µm, overshoot 1.1 µm, rest noise 0.91 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1330190925286369,
    "ms": 0.020064778763402135,
    "n_samples": 3997,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 383.2874655992416,
        "magnitude": 6.01523314210371e-05,
        "prominence": 15.795412928380948
      },
      {
        "freq_hz": 381.5361521141276,
        "magnitude": 5.489027610603032e-05,
        "prominence": 14.413648754175632
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 4.464799670115077e-05,
        "prominence": 11.724126524429694
      },
      {
        "freq_hz": 375.2814610958632,
        "magnitude": 4.1738863043775096e-05,
        "prominence": 10.960216526320636
      },
      {
        "freq_hz": 377.783337503169,
        "magnitude": 4.1302231567781543e-05,
        "prominence": 10.845561378333562
      }
    ],
    "rest_noise_pct": 0.9092385757124088,
    "ring_score": 0.6284431051411574,
    "rms": 0.0004917196812328966,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.300278823263144e-05,
      "lag_per_speed": 2.0849336735689328e-06,
      "legs": 4,
      "loop_peak": 0.0020807352530275865,
      "loop_rms": 0.00047653306513885054,
      "loop_score": 0.0030338013833052877,
      "move_peak": 0.0020599365234375,
      "move_rms": 0.0007070902902557622,
      "move_score": 0.0034741171039490244,
      "overshoot": 0.001068115234375,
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

**[    23.9s | measure | measurement]** baseline_2: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 19 %, strongest at 383.3 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.92 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1450644530739094,
    "ms": 0.01832139130766772,
    "n_samples": 3997,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 383.2874655992416,
        "magnitude": 8.547489378431739e-05,
        "prominence": 22.58003900547327
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 6.833728537301017e-05,
        "prominence": 18.052769660578882
      },
      {
        "freq_hz": 381.5361521141276,
        "magnitude": 5.085288916432672e-05,
        "prominence": 13.433888830198052
      },
      {
        "freq_hz": 375.5316487365938,
        "magnitude": 4.7911281152307614e-05,
        "prominence": 12.656799550417153
      },
      {
        "freq_hz": 386.03952964727796,
        "magnitude": 4.5485889671877905e-05,
        "prominence": 12.01608001504297
      }
    ],
    "rest_noise_pct": 0.922063267210599,
    "ring_score": 0.6454273393588994,
    "rms": 0.000490198018966842,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.5540462379291847e-05,
      "lag_per_speed": 2.165715900906694e-06,
      "legs": 4,
      "loop_peak": 0.0020052471691788744,
      "loop_rms": 0.00047592707468882274,
      "loop_score": 0.00295710131855652,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0007064033958412451,
      "move_score": 0.0033964493698074904,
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

**[    28.0s | measure | measurement]** baseline_3: peak 1.9 µm, RMS 0.47 µm, score 2.8, torque 19 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.91 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052108_XY/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12688965293159316,
    "ms": 0.01763418097998435,
    "n_samples": 3997,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 5.126498190781689e-05,
        "prominence": 13.76082665662653
      },
      {
        "freq_hz": 379.534650988283,
        "magnitude": 4.068206286573697e-05,
        "prominence": 10.920101681417513
      },
      {
        "freq_hz": 381.7863397548582,
        "magnitude": 4.0098517462152833e-05,
        "prominence": 10.763463234544911
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 4.0077867019470036e-05,
        "prominence": 10.757920129845264
      },
      {
        "freq_hz": 382.5369026770499,
        "magnitude": 4.005854749770957e-05,
        "prominence": 10.752734278214364
      }
    ],
    "rest_noise_pct": 0.9068782740602839,
    "ring_score": 0.6026436279630685,
    "rms": 0.0004831375527223472,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.2184183669192597e-05,
      "lag_per_speed": 2.088682101341401e-06,
      "legs": 4,
      "loop_peak": 0.0018885423403851795,
      "loop_rms": 0.000466706782681961,
      "loop_score": 0.0028219559057491017,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0006931510026492943,
      "move_score": 0.0032936506381110887,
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

**[    28.0s | baseline | noise]** score 2.94  spread 5.9 %  n 3  improvement limit 11.7 %
```json
{
  "improve_pct": 11.717157660746045,
  "scores": [
    0.0030159826584938224,
    0.0029387158148089644,
    0.0028438156758826003
  ],
  "spread_pct": 5.858578830373022
}
```

**[    28.0s | baseline | rest-noise]** torque noise at rest 0.91 %  limit 2.73 %
```json
{
  "limit_pct": 2.7277157271372268,
  "rest_noise_pct": 0.9092385757124088
}
```

**[    28.0s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.0029387158148089644,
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
  "final_score": 0.0029387158148089644,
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

**FINAL STATUS: DRY_RUN** 2026-12-30T05:21:36
