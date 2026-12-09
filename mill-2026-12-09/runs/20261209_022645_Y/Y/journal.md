# DJR A6 Autotune tune: axis Y

- started: 2026-12-09T02:26:45
- engine: djr_a6_autotune v3.0
- profile: conservative
- stimulus: 3x 0<->8 mm @ F2824.3 (~3.0s per measurement)
- dry run: False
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
    "improvement_min_pct": 4.0,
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
    "pos_gain_max_rad_s": 250.0,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "profile": "conservative",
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
    "speed_gain_max_hz": 120.0,
    "speed_step_ratio": 1.15,
    "speed_vs_filter_cap": 0.25,
    "stimulus": {
      "axis": "Y",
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
  "position": 0.0154876708984375,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 920.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_022645_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +11.9% mean, 17.3% peak; back torque -10.9% mean, 15.8% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.17690529804500005,
  "legs": {
    "back": {
      "ferr_peak": 0.013885498046875,
      "torque_mean_pct": -10.93915857605178,
      "torque_peak_pct": 15.8
    },
    "out": {
      "ferr_peak": 0.0070953369140625,
      "torque_mean_pct": 11.901618122977345,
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04868 rms=0.00787 score=0.06441 stable dom=36.9Hz tq=45% lag=+0.00415 over=0.01060
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03020987758697108,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.048675537109375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00083804441669814,
        "prominence": 219.0228015641777
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005949934320769022,
        "prominence": 155.5014576902886
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000577720704132172,
        "prominence": 150.98723244192288
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005374980221031532,
        "prominence": 140.47503961671367
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005109192199573711,
        "prominence": 133.52867306119734
      }
    ],
    "ring_score": 0.11080064302306036,
    "rms": 0.007865364295067123,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004150629722834313,
      "lag_per_speed": 8.400241556680079e-05,
      "legs": 6,
      "loop_peak": 0.0448047385698121,
      "loop_rms": 0.007611260660345064,
      "loop_score": 0.06002725989050223,
      "move_peak": 0.048675537109375,
      "move_rms": 0.012224401972341075,
      "move_score": 0.07312434105405716,
      "overshoot": 0.0106048583984375,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04868 rms=0.00787 score=0.06441 stable dom=36.9Hz tq=45% lag=+0.00415 over=0.01060

**[    11.8s | measure | measurement]** baseline_1: peak=0.04852 rms=0.00788 score=0.06428 stable dom=36.9Hz tq=45% lag=+0.00417 over=0.01068
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030189603159578207,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04852294921875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008513419673648735,
        "prominence": 222.48152934833058
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005969263329451204,
        "prominence": 155.99499208642055
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005796107609975114,
        "prominence": 151.46990689607188
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005346540026522665,
        "prominence": 139.72133965210955
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005056566247951344,
        "prominence": 132.14344355388843
      }
    ],
    "ring_score": 0.11123539245949424,
    "rms": 0.007877529856554032,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00416595372039708,
      "lag_per_speed": 8.45623994275992e-05,
      "legs": 6,
      "loop_peak": 0.04462634684133396,
      "loop_rms": 0.007620380744098762,
      "loop_score": 0.05986710832953148,
      "move_peak": 0.04852294921875,
      "move_rms": 0.012235491629249558,
      "move_score": 0.07299393247724911,
      "overshoot": 0.01068115234375,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.04906 rms=0.00790 score=0.06486 stable dom=36.9Hz tq=46% lag=+0.00417 over=0.01083
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030960701971411802,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0490570068359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008559150316420858,
        "prominence": 219.50030716450115
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00061765868088448,
        "prominence": 158.39921623628788
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006076800123550358,
        "prominence": 155.84017623075889
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005496170803421736,
        "prominence": 140.949876445693
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005111428972890263,
        "prominence": 131.08313186724223
      }
    ],
    "ring_score": 0.11189545278414194,
    "rms": 0.007902117562958543,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00417247457042379,
      "lag_per_speed": 8.46786462696167e-05,
      "legs": 6,
      "loop_peak": 0.04515504784938976,
      "loop_rms": 0.0076450783829925765,
      "loop_score": 0.060445204615374906,
      "move_peak": 0.0490570068359375,
      "move_rms": 0.01226921761928342,
      "move_score": 0.07359544207450434,
      "overshoot": 0.010833740234375,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.04898 rms=0.00792 score=0.06483 stable dom=36.9Hz tq=46% lag=+0.00419 over=0.01076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030242126216363675,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.048980712890625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008653019694759904,
        "prominence": 221.2903783708526
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006358301753312524,
        "prominence": 162.60577814686516
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006059222278080429,
        "prominence": 154.9571869530712
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.000536868025392837,
        "prominence": 137.297420629169
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0004994440146275017,
        "prominence": 127.72668833622036
      }
    ],
    "ring_score": 0.1113678240477399,
    "rms": 0.007922822761837301,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004194754141348379,
      "lag_per_speed": 8.508307126484252e-05,
      "legs": 6,
      "loop_peak": 0.04506011815806543,
      "loop_rms": 0.007663981916376687,
      "loop_score": 0.060388081990818805,
      "move_peak": 0.048980712890625,
      "move_rms": 0.012297915086748688,
      "move_score": 0.07357654306412237,
      "overshoot": 0.0107574462890625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0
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

**[    19.1s | baseline | noise]** baseline spread 0.9% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.06427800893185806,
    0.06486124196185458,
    0.0648263584142996
  ],
  "spread_pct": 0.899685011255962
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00006 mm, torque rms 0.25% (about mean -2.7%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 6.207533449343259e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.6844000000000006,
  "torque_peak_pct": 3.4000000000000004,
  "torque_rms_pct": 0.24903140364219128
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00419 mm at 46.9165 mm/s, limit 100%, may end a move 0.01481 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | start]** speed ladder from 37.5 Hz, cap 120.0 Hz

**[    20.7s | speed | write]** SDO write speed_gain_hz=43.125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    24.4s | measure | measurement]** speed_43.1hz: peak=0.04456 rms=0.00712 score=0.05879 stable dom=36.9Hz tq=46% lag=+0.00374 over=0.01007
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/06_speed_43.1hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03207064432354379,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0445556640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0007479951073731686,
        "prominence": 189.86946543702044
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005515273498388125,
        "prominence": 139.99851343352285
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000517772670178631,
        "prominence": 131.43029832101521
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0004716172628023718,
        "prominence": 119.71430922005149
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0004511919692351002,
        "prominence": 114.52959673626073
      }
    ],
    "ring_score": 0.11220519799738715,
    "rms": 0.007118093059948298,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0037428592344974183,
      "lag_per_speed": 7.67907434280602e-05,
      "legs": 6,
      "loop_peak": 0.041017176561781506,
      "loop_rms": 0.006883374313172372,
      "loop_score": 0.05478392518812625,
      "move_peak": 0.0445556640625,
      "move_rms": 0.011052953572374699,
      "move_score": 0.0666615712072494,
      "overshoot": 0.01007080078125,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 43.1,
    "torque_ff_pct": 125.0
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

**[    24.4s | speed | accept]** 43.1 Hz accepted (speed_43.1hz: peak=0.04456 rms=0.00712 score=0.05879 stable dom=36.9Hz tq=46% lag=+0.00374 over=0.01007)

**[    25.0s | speed | write]** SDO write speed_gain_hz=49.565
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    28.6s | measure | measurement]** speed_49.6hz: peak=0.04059 rms=0.00646 score=0.05351 stable dom=36.9Hz tq=47% lag=+0.00335 over=0.00954
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/07_speed_49.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03205280807366807,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04058837890625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0006473233292587905,
        "prominence": 157.24186225951215
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00047014230373238413,
        "prominence": 114.2026681635364
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00045189873539372747,
        "prominence": 109.77110741148725
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0004054511590330025,
        "prominence": 98.48848700482885
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00038821778532989947,
        "prominence": 94.30231349368279
      }
    ],
    "ring_score": 0.11169784303330985,
    "rms": 0.006462089652501219,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0033483478078814993,
      "lag_per_speed": 6.950812003278648e-05,
      "legs": 6,
      "loop_peak": 0.03738547185059853,
      "loop_rms": 0.006250278804469797,
      "loop_score": 0.04988602945953813,
      "move_peak": 0.04058837890625,
      "move_rms": 0.010034565449911341,
      "move_score": 0.06065750980607268,
      "overshoot": 0.0095367431640625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 49.6,
    "torque_ff_pct": 125.0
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

**[    28.6s | speed | accept]** 49.6 Hz accepted (speed_49.6hz: peak=0.04059 rms=0.00646 score=0.05351 stable dom=36.9Hz tq=47% lag=+0.00335 over=0.00954)

**[    29.2s | speed | write]** SDO write speed_gain_hz=57.04
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    32.8s | measure | measurement]** speed_57.0hz: peak=0.03654 rms=0.00590 score=0.04835 stable dom=36.9Hz tq=47% lag=+0.00303 over=0.00893
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/08_speed_57.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03250410427849844,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0365447998046875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0005537469160465433,
        "prominence": 130.8012768285847
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0004192193929916023,
        "prominence": 99.02435622774084
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00038945545963384116,
        "prominence": 91.99377894808546
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00036160211322390983,
        "prominence": 85.41450388795732
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00035389905057958676,
        "prominence": 83.5949534757193
      }
    ],
    "ring_score": 0.11121440972033166,
    "rms": 0.005904240348782299,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.003030021645744302,
      "lag_per_speed": 6.34199381424366e-05,
      "legs": 6,
      "loop_peak": 0.03362243379551367,
      "loop_rms": 0.005711258099817945,
      "loop_score": 0.04504494999514956,
      "move_peak": 0.0365447998046875,
      "move_rms": 0.009164840578318262,
      "move_score": 0.054874480961324024,
      "overshoot": 0.0089263916015625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 57.0,
    "torque_ff_pct": 125.0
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

**[    32.8s | speed | accept]** 57.0 Hz accepted (speed_57.0hz: peak=0.03654 rms=0.00590 score=0.04835 stable dom=36.9Hz tq=47% lag=+0.00303 over=0.00893)

**[    33.4s | speed | write]** SDO write speed_gain_hz=65.55
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.1s | measure | measurement]** speed_65.5hz: peak=0.03296 rms=0.00544 score=0.04384 stable dom=36.9Hz tq=47% lag=+0.00274 over=0.00854
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/09_speed_65.5hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.031553406439588316,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.032958984375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004858425411751417,
        "prominence": 118.00600418172327
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003632931167248351,
        "prominence": 88.2400477894085
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0003304630696558614,
        "prominence": 80.26597729665828
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00031659120505432597,
        "prominence": 76.89664840212045
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0003061791494615878,
        "prominence": 74.36767044797693
      }
    ],
    "ring_score": 0.1094966502504133,
    "rms": 0.0054384746509711975,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0027433216062366455,
      "lag_per_speed": 5.8056695769976546e-05,
      "legs": 6,
      "loop_peak": 0.03028375448212191,
      "loop_rms": 0.005262938289039949,
      "loop_score": 0.04080963106020181,
      "move_peak": 0.032958984375,
      "move_rms": 0.008438876064471476,
      "move_score": 0.04983673650394295,
      "overshoot": 0.008544921875,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 65.5,
    "torque_ff_pct": 125.0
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

**[    37.1s | speed | accept]** 65.5 Hz accepted (speed_65.5hz: peak=0.03296 rms=0.00544 score=0.04384 stable dom=36.9Hz tq=47% lag=+0.00274 over=0.00854)

**[    37.7s | speed | write]** SDO write speed_gain_hz=75.325
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    41.3s | measure | measurement]** speed_75.3hz: peak=0.02953 rms=0.00505 score=0.03962 stable dom=36.9Hz tq=49% lag=+0.00250 over=0.00832
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/10_speed_75.3hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03001171002819215,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0295257568359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004137003373646827,
        "prominence": 97.18038866717455
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00031467869297235245,
        "prominence": 73.91968274218367
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00029044791995177296,
        "prominence": 68.2277465091942
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00026777263536562697,
        "prominence": 62.90120270394234
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002662642080901458,
        "prominence": 62.54686519036616
      }
    ],
    "ring_score": 0.10758916805784104,
    "rms": 0.005047463264251778,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.002500311261907942,
      "lag_per_speed": 5.35762937289605e-05,
      "legs": 6,
      "loop_peak": 0.027056982121282568,
      "loop_rms": 0.004886424785754388,
      "loop_score": 0.036829831692791345,
      "move_peak": 0.0295257568359375,
      "move_rms": 0.007829171881519553,
      "move_score": 0.04518410059897661,
      "overshoot": 0.0083160400390625,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 75.3,
    "torque_ff_pct": 125.0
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

**[    41.3s | speed | accept]** 75.3 Hz accepted (speed_75.3hz: peak=0.02953 rms=0.00505 score=0.03962 stable dom=36.9Hz tq=49% lag=+0.00250 over=0.00832)

**[    41.9s | speed | write]** SDO write speed_gain_hz=86.595
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    45.5s | measure | measurement]** speed_86.6hz: peak=0.02663 rms=0.00471 score=0.03605 stable dom=36.9Hz tq=50% lag=+0.00227 over=0.00786
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/11_speed_86.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.027589976866653588,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0266265869140625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00035882117820599217,
        "prominence": 81.58647356211928
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00027023915285300984,
        "prominence": 61.44525696594853
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002478834871673741,
        "prominence": 56.36216812335624
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002309733342452981,
        "prominence": 52.51724528127047
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002285922113041193,
        "prominence": 51.97584071630047
      }
    ],
    "ring_score": 0.10444703844174058,
    "rms": 0.004712131954066754,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.002271755468471777,
      "lag_per_speed": 4.961356787947413e-05,
      "legs": 6,
      "loop_peak": 0.024352180018342273,
      "loop_rms": 0.0045642462965110285,
      "loop_score": 0.03348067261136433,
      "move_peak": 0.0266265869140625,
      "move_rms": 0.007307665462061602,
      "move_score": 0.041241917838185704,
      "overshoot": 0.0078582763671875,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    45.5s | speed | accept]** 86.6 Hz accepted (speed_86.6hz: peak=0.02663 rms=0.00471 score=0.03605 stable dom=36.9Hz tq=50% lag=+0.00227 over=0.00786)

**[    45.5s | position | start]** position ladder from 90.0 rad/s toward ~173.2 (cap 207.8)

**[    46.1s | position | write]** SDO write pos_gain_rad_s=108
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    49.8s | measure | measurement]** pos_108.0rads: peak=0.02457 rms=0.00406 score=0.03269 stable dom=36.9Hz tq=50% lag=+0.00177 over=0.00648
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/12_pos_108.0rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03645086051276417,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.024566650390625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003734851800500807,
        "prominence": 83.87728774474174
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002746177936691119,
        "prominence": 61.6736538149159
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00023503413496975926,
        "prominence": 52.7839572270351
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00023050449917032657,
        "prominence": 51.76669178888049
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002269109783144212,
        "prominence": 50.959659009676
      }
    ],
    "ring_score": 0.11870196599648344,
    "rms": 0.0040607784473629185,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0017683458464098113,
      "lag_per_speed": 3.867310350052507e-05,
      "legs": 6,
      "loop_peak": 0.022793781051855155,
      "loop_rms": 0.003956815743449933,
      "loop_score": 0.030707412538755023,
      "move_peak": 0.024566650390625,
      "move_rms": 0.006347100370887792,
      "move_score": 0.03726085113240059,
      "overshoot": 0.0064849853515625,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 108.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    49.8s | position | accept]** 108.0 rad/s accepted (pos_108.0rads: peak=0.02457 rms=0.00406 score=0.03269 stable dom=36.9Hz tq=50% lag=+0.00177 over=0.00648)

**[    50.4s | position | write]** SDO write pos_gain_rad_s=129.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    54.0s | measure | measurement]** pos_129.6rads: peak=0.02266 rms=0.00349 score=0.02964 stable dom=36.9Hz tq=50% lag=+0.00137 over=0.00496
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/13_pos_129.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.048202973951430444,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0226593017578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00036747910407956044,
        "prominence": 84.0747660829949
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002767159666498737,
        "prominence": 63.30926006198447
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002271643038645185,
        "prominence": 51.97244005928788
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002241759798915615,
        "prominence": 51.28874774531028
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00022067386398559404,
        "prominence": 50.48750606293696
      }
    ],
    "ring_score": 0.13493843883381168,
    "rms": 0.003489117008668685,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0013689437822738603,
      "lag_per_speed": 3.0119791261094126e-05,
      "legs": 6,
      "loop_peak": 0.021278537102702347,
      "loop_rms": 0.0034158947571747695,
      "loop_score": 0.028110326617051887,
      "move_peak": 0.0226593017578125,
      "move_rms": 0.00548556887178812,
      "move_score": 0.03363043950138874,
      "overshoot": 0.0049591064453125,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 129.6,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    54.0s | position | accept]** 129.6 rad/s accepted (pos_129.6rads: peak=0.02266 rms=0.00349 score=0.02964 stable dom=36.9Hz tq=50% lag=+0.00137 over=0.00496)

**[    54.6s | position | write]** SDO write pos_gain_rad_s=155.52
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    58.2s | measure | measurement]** pos_155.5rads: peak=0.02068 rms=0.00299 score=0.02666 stable dom=36.9Hz tq=50% lag=+0.00108 over=0.00389
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/14_pos_155.5rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.06314628443422805,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0206756591796875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00036151272057659094,
        "prominence": 71.86604238218126
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00025583666042538436,
        "prominence": 50.85842692263188
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00022604579838067767,
        "prominence": 44.93622492959573
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.000223388713084015,
        "prominence": 44.40801611791555
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00022133023237590004,
        "prominence": 43.99880545009632
      }
    ],
    "ring_score": 0.15305989686799118,
    "rms": 0.002991267779514662,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0010759402544070513,
      "lag_per_speed": 2.370723139161059e-05,
      "legs": 6,
      "loop_peak": 0.01958886190103781,
      "loop_rms": 0.0029384437290995886,
      "loop_score": 0.025465749359236987,
      "move_peak": 0.0206756591796875,
      "move_rms": 0.004723148905499509,
      "move_score": 0.030121956990686517,
      "overshoot": 0.0038909912109375,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 155.5,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    58.2s | position | accept]** 155.5 rad/s accepted (pos_155.5rads: peak=0.02068 rms=0.00299 score=0.02666 stable dom=36.9Hz tq=50% lag=+0.00108 over=0.00389)

**[    58.8s | position | write]** SDO write pos_gain_rad_s=186.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    62.6s | measure | measurement]** pos_186.6rads: peak=0.01907 rms=0.00257 score=0.02421 stable dom=36.9Hz tq=51% lag=+0.00083 over=0.00320
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/15_pos_186.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.08142435654273368,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003431834712616368,
        "prominence": 74.55903074971847
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.000260905428862308,
        "prominence": 56.68354545689296
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021188659581364974,
        "prominence": 46.033858083680634
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00020759072928021563,
        "prominence": 45.100550766211335
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00019551767671372808,
        "prominence": 42.477594904617845
      }
    ],
    "ring_score": 0.17211544744887639,
    "rms": 0.0025673868594410154,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0008327125484107906,
      "lag_per_speed": 1.848712663260697e-05,
      "legs": 6,
      "loop_peak": 0.018225991376796376,
      "loop_rms": 0.0025300194347936925,
      "loop_score": 0.02328603024638376,
      "move_peak": 0.019073486328125,
      "move_rms": 0.004058712074658084,
      "move_score": 0.02719091047744117,
      "overshoot": 0.003204345703125,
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
    "pos_gain_rad_s": 186.60000000000002,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    62.6s | position | accept]** 186.6 rad/s accepted (pos_186.6rads: peak=0.01907 rms=0.00257 score=0.02421 stable dom=36.9Hz tq=51% lag=+0.00083 over=0.00320)

**[    63.2s | position | write]** SDO write pos_gain_rad_s=207.84
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    66.8s | measure | measurement]** pos_207.8rads: peak=0.01785 rms=0.00234 score=0.02254 stable dom=36.9Hz tq=51% lag=+0.00072 over=0.00282
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/16_pos_207.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.09406642284351452,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.017852783203125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00032829324104607075,
        "prominence": 66.05199373043666
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002400349084733812,
        "prominence": 48.29458023275218
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021480880089030734,
        "prominence": 43.219133980458835
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00020071042638246945,
        "prominence": 40.3825670696269
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00019761919049511494,
        "prominence": 39.76061611870194
      }
    ],
    "ring_score": 0.18770062355646125,
    "rms": 0.0023421918609177936,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0007170761412704772,
      "lag_per_speed": 1.581749226560234e-05,
      "legs": 6,
      "loop_peak": 0.017127670799008406,
      "loop_rms": 0.0023122338659620667,
      "loop_score": 0.021752138530932538,
      "move_peak": 0.017852783203125,
      "move_rms": 0.003709954562873243,
      "move_score": 0.025272692328871485,
      "overshoot": 0.0028228759765625,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    66.8s | position | accept]** 207.8 rad/s accepted (pos_207.8rads: peak=0.01785 rms=0.00234 score=0.02254 stable dom=36.9Hz tq=51% lag=+0.00072 over=0.00282)

**[    66.9s | position | done]** reached cap

**[    66.9s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    66.9s | integral | skip]** already at/below floor

**[    66.9s | feedforward | start]** speed FF trim from 100% (lag +0.00072 mm at 46.9165 mm/s, limit 100%, may end a move 0.01376 mm past the target)

**[    66.9s | feedforward | done]** speed FF settled at 100%

**[    67.5s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    71.1s | measure | measurement]** sff_filter_636hz: peak=0.01724 rms=0.00201 score=0.02126 stable dom=36.9Hz tq=52% lag=+0.00065 over=0.00214
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/17_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12778855938218342,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.017242431640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003139961066906457,
        "prominence": 64.36567970871283
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002514434514814125,
        "prominence": 51.543087057607835
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00022539476569716026,
        "prominence": 46.20339866563062
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00020947967878969607,
        "prominence": 42.94098437260434
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00020270409335303808,
        "prominence": 41.552065361310305
      }
    ],
    "ring_score": 0.21518047042773988,
    "rms": 0.00200834464623119,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006461075568131232,
      "lag_per_speed": 1.3790902829383724e-05,
      "legs": 6,
      "loop_peak": 0.016610223036527923,
      "loop_rms": 0.0019817800933670075,
      "loop_score": 0.02057378322326194,
      "move_peak": 0.017242431640625,
      "move_rms": 0.0031816587033026878,
      "move_score": 0.023605749047230375,
      "overshoot": 0.00213623046875,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    71.1s | feedforward | accept]** filter 636 Hz accepted: error while moving +6.6%, lag +0.00065, past target 0.00214 (allowed 0.01376)

**[    71.7s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    75.3s | measure | measurement]** sff_filter_1250hz: peak=0.01694 rms=0.00186 score=0.02065 stable dom=36.9Hz tq=51% lag=+0.00062 over=0.00175
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/18_sff_filter_1250hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.14373828094906263,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.016937255859375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003154108618696562,
        "prominence": 63.274425342154835
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00024281539108571434,
        "prominence": 48.711081933279615
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021783372739723065,
        "prominence": 43.699522075734166
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00019765899546028421,
        "prominence": 39.65227854653118
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00019484380355297472,
        "prominence": 39.08752421591936
      }
    ],
    "ring_score": 0.23151628071190655,
    "rms": 0.00185766928506832,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006246974325587606,
      "lag_per_speed": 1.281714891551898e-05,
      "legs": 6,
      "loop_peak": 0.01634968650843159,
      "loop_rms": 0.0018328609465550257,
      "loop_score": 0.020015408401541642,
      "move_peak": 0.016937255859375,
      "move_rms": 0.002945075531472505,
      "move_score": 0.02282740692232001,
      "overshoot": 0.0017547607421875,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    75.3s | feedforward | stall]** filter 1250 Hz: error while moving +3.3%, lag +0.00062, past target 0.00175 (allowed 0.01376) - back to 636 Hz

**[    75.9s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    75.9s | feedforward | start]** torque FF 125% (search 50-200%)

**[    76.5s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    80.1s | measure | measurement]** ff_143.8pct: peak=0.01717 rms=0.00200 score=0.02118 stable dom=36.9Hz tq=52% lag=+0.00068 over=0.00237
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/19_ff_143.8pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.11300304759768975,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0171661376953125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003081691756015459,
        "prominence": 64.16448988699563
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00022634129100407318,
        "prominence": 47.12695047871469
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00020327686642213294,
        "prominence": 42.32466279063401
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00019597871942200512,
        "prominence": 40.80510172983219
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00019018261178224916,
        "prominence": 39.5982831396565
      }
    ],
    "ring_score": 0.20754872012443584,
    "rms": 0.0020044997853060076,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006800159769520121,
      "lag_per_speed": 1.451894074077671e-05,
      "legs": 6,
      "loop_peak": 0.01650055405860256,
      "loop_rms": 0.0019749776747438213,
      "loop_score": 0.020450509408090203,
      "move_peak": 0.0171661376953125,
      "move_rms": 0.0031744760683319433,
      "move_score": 0.023515089831976387,
      "overshoot": 0.0023651123046875,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 143.8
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

**[    80.2s | feedforward | stall]** 143.8% no better - back to 125%

**[    80.8s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    81.3s | feedforward | write]** SDO write torque_ff_pct=108.7
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    85.0s | measure | measurement]** ff_108.7pct: peak=0.01747 rms=0.00201 score=0.02150 stable dom=36.9Hz tq=51% lag=+0.00062 over=0.00214
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/20_ff_108.7pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.13350048048313093,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0174713134765625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.000330267755097812,
        "prominence": 67.95853855983289
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002481651855317144,
        "prominence": 51.06445624753884
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002259653725555231,
        "prominence": 46.49644492073896
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002116053291195513,
        "prominence": 43.54160736696279
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00020431255891285453,
        "prominence": 42.04098855798151
      }
    ],
    "ring_score": 0.21832873207260142,
    "rms": 0.002013837929432697,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006229585392183048,
      "lag_per_speed": 1.2874841529215492e-05,
      "legs": 6,
      "loop_peak": 0.016881099355568644,
      "loop_rms": 0.001990768998100465,
      "loop_score": 0.020862637351769575,
      "move_peak": 0.0174713134765625,
      "move_rms": 0.0031992102339203957,
      "move_score": 0.023869733944403292,
      "overshoot": 0.00213623046875,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 108.7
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

**[    85.0s | feedforward | stall]** 108.7% no better - back to 125%

**[    85.6s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    90.3s | rest | standstill]** verify: rest FERR rms 0.00007 mm, torque rms 0.61% (about mean -6.7%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 6.815402659340605e-05,
  "n": 1000.0,
  "torque_mean_pct": -6.6589,
  "torque_peak_pct": 9.200000000000001,
  "torque_rms_pct": 0.6103939629452441
}
```

**[    90.4s | measure | measurement]** verify: peak=0.01732 rms=0.00202 score=0.02136 stable dom=36.9Hz tq=51% lag=+0.00065 over=0.00198
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022645_Y/Y/21_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12367230084587201,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0173187255859375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00032196947606336296,
        "prominence": 64.83256482493388
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00021436487928518658,
        "prominence": 43.16503881787514
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00020571221839468158,
        "prominence": 41.42271776014408
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00019851244564271972,
        "prominence": 39.972953827942945
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00019656169636653333,
        "prominence": 39.58014616042151
      }
    ],
    "ring_score": 0.21407733907515336,
    "rms": 0.00202228188585791,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.000648281173488693,
      "lag_per_speed": 1.3845410055322987e-05,
      "legs": 6,
      "loop_peak": 0.016684018237729862,
      "loop_rms": 0.001995692514717332,
      "loop_score": 0.020675403267164525,
      "move_peak": 0.0173187255859375,
      "move_rms": 0.0032047141397003576,
      "move_score": 0.023728153865338216,
      "overshoot": 0.001983642578125,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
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

**[    90.4s | verify | ok]** verify: peak=0.01732 rms=0.00202 score=0.02136 stable dom=36.9Hz tq=51% lag=+0.00065 over=0.00198

**[    90.5s | finalize | preset]** final tune saved as backup 20261209_022815_one_click

**[    90.5s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 0.0648263584142996,
  "baseline_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0
  },
  "final_score": 0.02136328935765332,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
  },
  "improvement_pct": 67.04536568115951,
  "measurements": 20,
  "notch_applied": false,
  "preset": "20261209_022815_one_click",
  "reason": "score improved 67.0%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-09T02:28:15
**[    91.1s | finalize | ferr-window]** 6065 restored to its value before the run

