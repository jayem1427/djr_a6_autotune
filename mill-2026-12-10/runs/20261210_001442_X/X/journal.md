# DJR A6 Autotune tune: axis X

- started: 2026-12-10T00:14:42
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
    "pos_gain_max_rad_s": 250.0,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "profile": "conservative",
    "rescue_max_steps": 3,
    "resonance_vs_rms": 0.1,
    "rest_capture_s": 1.0,
    "rest_ferr_rms_max": 0.002,
    "rest_noise_floor_pct": 0.9,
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
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 120.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 600.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261210_001442_pre_one_click

**[     4.0s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.3% mean, 12.0% peak; back torque -5.2% mean, 9.8% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.24064807537578134,
  "legs": {
    "back": {
      "ferr_peak": 0.0569915771484375,
      "torque_mean_pct": -5.177292340884574,
      "torque_peak_pct": 9.8
    },
    "out": {
      "ferr_peak": 0.034637451171875,
      "torque_mean_pct": 6.335113268608414,
      "torque_peak_pct": 12.0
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

**[     8.3s | measure | measurement]** warmup_1: peak=0.02396 rms=0.01072 score=0.04539 stable dom=46.1Hz tq=15% lag=+0.00714 over=0.01900 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005943832857729147,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04364013671875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00014763554321678537,
        "prominence": 46.537382448003235
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001267380402302476,
        "prominence": 39.9501130987465
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00010714229978137595,
        "prominence": 33.773182748838295
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010052395176994278,
        "prominence": 31.68696024529262
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 9.822000244070521e-05,
        "prominence": 30.960713917752717
      }
    ],
    "rest_noise_pct": 0.3044459580613557,
    "ring_score": 0.02581602019109615,
    "rms": 0.011706100637823656,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007143102140508146,
      "lag_per_speed": 0.00018140795164194222,
      "legs": 4,
      "loop_peak": 0.019445211902936563,
      "loop_rms": 0.009873484083325152,
      "loop_score": 0.03919218006958687,
      "move_peak": 0.023956298828125,
      "move_rms": 0.012465899097698076,
      "move_score": 0.04888809702352115,
      "overshoot": 0.0189971923828125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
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

**[     8.3s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.02396 rms=0.01072 score=0.04539 stable dom=46.1Hz tq=15% lag=+0.00714 over=0.01900 noise=0.30%

**[    11.9s | measure | measurement]** baseline_1: peak=0.02419 rms=0.01063 score=0.04545 stable dom=46.1Hz tq=15% lag=+0.00705 over=0.01854 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.000608303162362304,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0263214111328125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013829268090091815,
        "prominence": 43.88577305270189
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012307107601945816,
        "prominence": 39.055351854892734
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011218237372729185,
        "prominence": 35.599933140616635
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010555556533458808,
        "prominence": 33.49698302574901
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 9.840863076070809e-05,
        "prominence": 31.228976167479164
      }
    ],
    "rest_noise_pct": 0.29701162961173727,
    "ring_score": 0.024856011217366792,
    "rms": 0.01110018524177802,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007053929516392895,
      "lag_per_speed": 0.00018078646513390684,
      "legs": 4,
      "loop_peak": 0.019114008052403538,
      "loop_rms": 0.00978838554464691,
      "loop_score": 0.03869077914169736,
      "move_peak": 0.0241851806640625,
      "move_rms": 0.012406176160537952,
      "move_score": 0.048997532985138405,
      "overshoot": 0.0185394287109375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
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

**[    15.5s | measure | measurement]** baseline_2: peak=0.02449 rms=0.01062 score=0.04573 stable dom=46.1Hz tq=15% lag=+0.00704 over=0.01854 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005889464137712324,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0258636474609375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013732658030218573,
        "prominence": 42.49732979999387
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011613569718453166,
        "prominence": 35.9395611100403
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011149088181327571,
        "prominence": 34.50216821597722
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00010738738633148996,
        "prominence": 33.232293145626706
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010216205361772371,
        "prominence": 31.61525231374278
      }
    ],
    "rest_noise_pct": 0.2972283342999718,
    "ring_score": 0.02477766136625459,
    "rms": 0.011093462170970774,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007039746667584802,
      "lag_per_speed": 0.00018055373759577644,
      "legs": 4,
      "loop_peak": 0.019037367302216644,
      "loop_rms": 0.009780322610050012,
      "loop_score": 0.03859801252231666,
      "move_peak": 0.0244903564453125,
      "move_rms": 0.012412008247366135,
      "move_score": 0.04931437294004477,
      "overshoot": 0.0185394287109375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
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

**[    19.2s | measure | measurement]** baseline_3: peak=0.02441 rms=0.01064 score=0.04569 stable dom=46.1Hz tq=16% lag=+0.00694 over=0.01884 noise=0.28%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005957975034908895,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.026397705078125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001336637791639509,
        "prominence": 40.809620380404134
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011340352716856202,
        "prominence": 34.62385189536838
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011334138315898974,
        "prominence": 34.60487836749551
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011204858806659775,
        "prominence": 34.210168018288236
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010245709248709204,
        "prominence": 31.281735978372375
      }
    ],
    "rest_noise_pct": 0.28151136325373377,
    "ring_score": 0.025104056738558807,
    "rms": 0.011103610178193018,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006941770895933494,
      "lag_per_speed": 0.00018006839099266107,
      "legs": 4,
      "loop_peak": 0.019341819831851976,
      "loop_rms": 0.009802432777112223,
      "loop_score": 0.03894668538607642,
      "move_peak": 0.0244140625,
      "move_rms": 0.012427033258511664,
      "move_score": 0.04926812901702333,
      "overshoot": 0.0188446044921875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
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

**[    19.2s | baseline | noise]** baseline spread 0.6% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.04544878522145135,
    0.04573494400737231,
    0.04569070440420485
  ],
  "spread_pct": 0.6262954131532871
}
```

**[    19.2s | baseline | rest-noise]** torque noise at standstill 0.30% of rated -> a step louder than 0.90% is refused
```json
{
  "limit_pct": 0.9,
  "rest_noise_pct": 0.29701162961173727
}
```

**[    20.2s | rest | standstill]** baseline: rest FERR rms 0.00033 mm, torque rms 0.46% (about mean 1.8%)
```json
{
  "ferr_peak": 0.0006866455078125,
  "ferr_rms": 0.0003252127301932848,
  "n": 1000.0,
  "torque_mean_pct": 1.7636,
  "torque_peak_pct": 3.1,
  "torque_rms_pct": 0.4621850711565661
}
```

**[    20.2s | speed_ff | start]** speed FF first pass from 100% (lag +0.00694 mm at 46.9165 mm/s, limit 100%, may end a move 0.02358 mm past the target)

**[    20.2s | speed_ff | done]** speed FF settled at 100%

**[    20.2s | speed | start]** speed ladder from 40.0 Hz, cap 120.0 Hz

**[    20.8s | speed | write]** SDO write speed_gain_hz=46
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    24.5s | measure | measurement]** speed_46.0hz: peak=0.02235 rms=0.00950 score=0.04135 stable dom=46.1Hz tq=15% lag=+0.00626 over=0.01694 noise=0.29%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/06_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0006824638270637192,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0327301025390625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00012812827894878421,
        "prominence": 39.38936133432594
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010842844738714494,
        "prominence": 33.333213620697954
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00010714119665776826,
        "prominence": 32.93748533555054
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0001020223750215536,
        "prominence": 31.3638505635154
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 9.456117626281765e-05,
        "prominence": 29.070119185038443
      }
    ],
    "rest_noise_pct": 0.28740155300734144,
    "ring_score": 0.0269756035157836,
    "rms": 0.010144340058598133,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006255451430622329,
      "lag_per_speed": 0.00016345519207866521,
      "legs": 4,
      "loop_peak": 0.01725712672649507,
      "loop_rms": 0.008727175505964626,
      "loop_score": 0.034711477738424326,
      "move_peak": 0.0223541259765625,
      "move_rms": 0.0114434573549216,
      "move_score": 0.0452410406864057,
      "overshoot": 0.016937255859375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 46.0,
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

**[    24.5s | speed | accept]** 46.0 Hz accepted (speed_46.0hz: peak=0.02235 rms=0.00950 score=0.04135 stable dom=46.1Hz tq=15% lag=+0.00626 over=0.01694 noise=0.29%)

**[    25.1s | speed | write]** SDO write speed_gain_hz=52.9
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    28.7s | measure | measurement]** speed_52.9hz: peak=0.02052 rms=0.00852 score=0.03757 stable dom=46.1Hz tq=16% lag=+0.00561 over=0.01526 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/07_speed_52.9hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007024076404213514,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.030059814453125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001085939403604556,
        "prominence": 32.80339930742572
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 9.320622848628824e-05,
        "prominence": 28.155172570644197
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 9.207867180487587e-05,
        "prominence": 27.814567082535447
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 9.154919835042345e-05,
        "prominence": 27.654626950595915
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 8.52344797421292e-05,
        "prominence": 25.747115027422904
      }
    ],
    "rest_noise_pct": 0.2956038564842167,
    "ring_score": 0.028002002202660494,
    "rms": 0.009099655705678078,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005610865405482105,
      "lag_per_speed": 0.00014752436642938519,
      "legs": 4,
      "loop_peak": 0.015679791732800166,
      "loop_rms": 0.007819828874404463,
      "loop_score": 0.03131944948160909,
      "move_peak": 0.0205230712890625,
      "move_rms": 0.01050427402744939,
      "move_score": 0.04153161934396128,
      "overshoot": 0.0152587890625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 52.900000000000006,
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

**[    28.7s | speed | accept]** 52.9 Hz accepted (speed_52.9hz: peak=0.02052 rms=0.00852 score=0.03757 stable dom=46.1Hz tq=16% lag=+0.00561 over=0.01526 noise=0.30%)

**[    29.3s | speed | write]** SDO write speed_gain_hz=60.835
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    32.9s | measure | measurement]** speed_60.8hz: peak=0.01884 rms=0.00768 score=0.03421 stable dom=68.9Hz tq=16% lag=+0.00506 over=0.01381 noise=0.31%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/08_speed_60.8hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 68.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007565774589989281,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0260162353515625,
    "peaks": [
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 9.34385529091861e-05,
        "prominence": 29.0374326503034
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 8.915603089559648e-05,
        "prominence": 27.70657466212468
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 8.773636525808768e-05,
        "prominence": 27.265392258805814
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 8.672764496473543e-05,
        "prominence": 26.951917288686378
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 7.838895336321985e-05,
        "prominence": 24.36054372572044
      }
    ],
    "rest_noise_pct": 0.31287719826077925,
    "ring_score": 0.028903711423529987,
    "rms": 0.00815643251183822,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005057897323217147,
      "lag_per_speed": 0.00013375725401017048,
      "legs": 4,
      "loop_peak": 0.014756456010241259,
      "loop_rms": 0.007041818238621993,
      "loop_score": 0.028840092487485244,
      "move_peak": 0.0188446044921875,
      "move_rms": 0.009692345836992402,
      "move_score": 0.03822929616617231,
      "overshoot": 0.0138092041015625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 60.800000000000004,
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

**[    33.0s | speed | accept]** 60.8 Hz accepted (speed_60.8hz: peak=0.01884 rms=0.00768 score=0.03421 stable dom=68.9Hz tq=16% lag=+0.00506 over=0.01381 noise=0.31%)

**[    33.6s | speed | write]** SDO write speed_gain_hz=69.92
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.2s | measure | measurement]** speed_69.9hz: peak=0.01740 rms=0.00697 score=0.03134 stable dom=68.9Hz tq=16% lag=+0.00457 over=0.01259 noise=0.32%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/09_speed_69.9hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 68.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007439608279560745,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.02288818359375,
    "peaks": [
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 8.072360821469369e-05,
        "prominence": 24.83579358346324
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 7.928792538403905e-05,
        "prominence": 24.39408485386051
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 7.911417703162719e-05,
        "prominence": 24.340628643076535
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 7.31577806823794e-05,
        "prominence": 22.508056567782642
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 7.227866047766663e-05,
        "prominence": 22.237582434847095
      }
    ],
    "rest_noise_pct": 0.32331663532236166,
    "ring_score": 0.03010081514559011,
    "rms": 0.007367597543888492,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004567366379957933,
      "lag_per_speed": 0.00012131342478955696,
      "legs": 4,
      "loop_peak": 0.01399106435334388,
      "loop_rms": 0.006389715948422499,
      "loop_score": 0.026770496250188878,
      "move_peak": 0.01739501953125,
      "move_rms": 0.008995041371185128,
      "move_score": 0.03538510227362025,
      "overshoot": 0.0125885009765625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 69.9,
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

**[    37.2s | speed | accept]** 69.9 Hz accepted (speed_69.9hz: peak=0.01740 rms=0.00697 score=0.03134 stable dom=68.9Hz tq=16% lag=+0.00457 over=0.01259 noise=0.32%)

**[    37.8s | speed | write]** SDO write speed_gain_hz=80.385
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    41.4s | measure | measurement]** speed_80.4hz: peak=0.01625 rms=0.00633 score=0.02891 stable dom=46.9Hz tq=16% lag=+0.00411 over=0.01137 noise=0.33%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/10_speed_80.4hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007848505770788426,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.020751953125,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 8.263062108942715e-05,
        "prominence": 26.795956394419115
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 7.367204586399731e-05,
        "prominence": 23.890815564883987
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 6.843830272133411e-05,
        "prominence": 22.19358575853151
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 6.675514375896012e-05,
        "prominence": 21.647760814146334
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 6.621022131146758e-05,
        "prominence": 21.47105007484852
      }
    ],
    "rest_noise_pct": 0.33330492495206027,
    "ring_score": 0.031236812889469976,
    "rms": 0.006674380676330342,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004108298538077591,
      "lag_per_speed": 0.00010987284826956278,
      "legs": 4,
      "loop_peak": 0.013157667025767648,
      "loop_rms": 0.005803966877539179,
      "loop_score": 0.024765600780846005,
      "move_peak": 0.0162506103515625,
      "move_rms": 0.008324454184786514,
      "move_score": 0.03289951872113553,
      "overshoot": 0.0113677978515625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 80.4,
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

**[    41.4s | speed | accept]** 80.4 Hz accepted (speed_80.4hz: peak=0.01625 rms=0.00633 score=0.02891 stable dom=46.9Hz tq=16% lag=+0.00411 over=0.01137 noise=0.33%)

**[    42.0s | speed | write]** SDO write speed_gain_hz=92.46
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    45.7s | measure | measurement]** speed_92.5hz: peak=0.01518 rms=0.00580 score=0.02679 stable dom=46.9Hz tq=16% lag=+0.00375 over=0.01060 noise=0.38%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/11_speed_92.5hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007739850546659769,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0179290771484375,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 7.22526325938862e-05,
        "prominence": 22.439280913421495
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 6.959853739906242e-05,
        "prominence": 21.61500662043674
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 6.311750714280946e-05,
        "prominence": 19.602212715114735
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 6.013581091074762e-05,
        "prominence": 18.67619636183119
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 5.877008777105166e-05,
        "prominence": 18.252047869500814
      }
    ],
    "rest_noise_pct": 0.37691535480281035,
    "ring_score": 0.03287272259132029,
    "rms": 0.006069912767900031,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.003751445020365919,
      "lag_per_speed": 0.00010054314032516272,
      "legs": 4,
      "loop_peak": 0.01252923963137483,
      "loop_rms": 0.005324207180674315,
      "loop_score": 0.02317765399272346,
      "move_peak": 0.0151824951171875,
      "move_rms": 0.007780920313894507,
      "move_score": 0.030744335744976516,
      "overshoot": 0.0106048583984375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 92.5,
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

**[    45.7s | speed | accept]** 92.5 Hz accepted (speed_92.5hz: peak=0.01518 rms=0.00580 score=0.02679 stable dom=46.9Hz tq=16% lag=+0.00375 over=0.01060 noise=0.38%)

**[    46.3s | speed | write]** SDO write speed_gain_hz=106.375
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    49.9s | measure | measurement]** speed_106.4hz: peak=0.01404 rms=0.00533 score=0.02470 stable dom=46.9Hz tq=16% lag=+0.00346 over=0.00992 noise=0.41%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/12_speed_106.4hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007895852660261746,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.016937255859375,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 6.405926643774794e-05,
        "prominence": 20.581418332097247
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 5.842682668438262e-05,
        "prominence": 18.77178788765562
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 5.617812973115763e-05,
        "prominence": 18.04931048087152
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 5.488946874583559e-05,
        "prominence": 17.635280281931607
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 5.4512107790690317e-05,
        "prominence": 17.51403906091962
      }
    ],
    "rest_noise_pct": 0.41028850043603116,
    "ring_score": 0.034366812517849316,
    "rms": 0.005583418191328243,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.003462897406684028,
      "lag_per_speed": 9.223164599778703e-05,
      "legs": 4,
      "loop_peak": 0.011740163768825198,
      "loop_rms": 0.004893427125912379,
      "loop_score": 0.021527018020649956,
      "move_peak": 0.0140380859375,
      "move_rms": 0.0072649499676502504,
      "move_score": 0.028567985872800503,
      "overshoot": 0.009918212890625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 106.4,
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

**[    49.9s | speed | accept]** 106.4 Hz accepted (speed_106.4hz: peak=0.01404 rms=0.00533 score=0.02470 stable dom=46.9Hz tq=16% lag=+0.00346 over=0.00992 noise=0.41%)

**[    50.5s | speed | write]** SDO write speed_gain_hz=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    54.2s | measure | measurement]** speed_120.0hz: peak=0.01335 rms=0.00496 score=0.02327 stable dom=46.9Hz tq=16% lag=+0.00313 over=0.00916 noise=0.47%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/13_speed_120.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007696551291294116,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0150299072265625,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 5.8893066115583196e-05,
        "prominence": 18.932516413701926
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 5.251051818970189e-05,
        "prominence": 16.880701126468765
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.7885975062135396e-05,
        "prominence": 15.394036490997218
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 4.7159113584478195e-05,
        "prominence": 15.160370326813734
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 4.637558159950332e-05,
        "prominence": 14.908486138323978
      }
    ],
    "rest_noise_pct": 0.4665257133257838,
    "ring_score": 0.03544953729776168,
    "rms": 0.0051779311238932205,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0031337575015858705,
      "lag_per_speed": 8.463539571227219e-05,
      "legs": 4,
      "loop_peak": 0.011013894588485895,
      "loop_rms": 0.004563753639231661,
      "loop_score": 0.020141401866949217,
      "move_peak": 0.0133514404296875,
      "move_rms": 0.00685228341658438,
      "move_score": 0.027056007262856258,
      "overshoot": 0.0091552734375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    54.2s | speed | accept]** 120.0 Hz accepted (speed_120.0hz: peak=0.01335 rms=0.00496 score=0.02327 stable dom=46.9Hz tq=16% lag=+0.00313 over=0.00916 noise=0.47%)

**[    54.2s | position | start]** position ladder from 64.0 rad/s toward ~240.0 (cap 250.0)

**[    54.8s | position | write]** SDO write pos_gain_rad_s=76.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    58.4s | measure | measurement]** pos_76.8rads: peak=0.01213 rms=0.00426 score=0.02065 stable dom=46.9Hz tq=16% lag=+0.00243 over=0.00778 noise=0.47%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/14_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010285867270832273,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.013885498046875,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 6.076692745900405e-05,
        "prominence": 19.67346639706404
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 5.277693309922949e-05,
        "prominence": 17.086682892898825
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 4.887252505604554e-05,
        "prominence": 15.822619632668538
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 4.4182156890079926e-05,
        "prominence": 14.304099536926712
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.356091009321292e-05,
        "prominence": 14.102969111323208
      }
    ],
    "rest_noise_pct": 0.4656902471245944,
    "ring_score": 0.04005616575674352,
    "rms": 0.004447186524109313,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0024288536136985845,
      "lag_per_speed": 6.949888037627456e-05,
      "legs": 4,
      "loop_peak": 0.010487287504021368,
      "loop_rms": 0.003948545894018185,
      "loop_score": 0.01838437929205774,
      "move_peak": 0.0121307373046875,
      "move_rms": 0.006031048368953506,
      "move_score": 0.024192834042594515,
      "overshoot": 0.007781982421875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 76.80000000000001,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    58.4s | position | accept]** 76.8 rad/s accepted (pos_76.8rads: peak=0.01213 rms=0.00426 score=0.02065 stable dom=46.9Hz tq=16% lag=+0.00243 over=0.00778 noise=0.47%)

**[    59.0s | position | write]** SDO write pos_gain_rad_s=92.16
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    62.7s | measure | measurement]** pos_92.2rads: peak=0.01106 rms=0.00365 score=0.01836 stable dom=46.9Hz tq=16% lag=+0.00191 over=0.00664 noise=0.46%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/15_pos_92.2rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0014250075342539849,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0115203857421875,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 6.138817014665809e-05,
        "prominence": 18.7689942526023
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 5.486084507878146e-05,
        "prominence": 16.7733112669202
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 4.49954507613742e-05,
        "prominence": 13.757037466924023
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 4.3592813436077196e-05,
        "prominence": 13.328191130014304
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.1810928307781496e-05,
        "prominence": 12.783392487997766
      }
    ],
    "rest_noise_pct": 0.45575847633448097,
    "ring_score": 0.04582988227418158,
    "rms": 0.0037782595694539726,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0019083267603165065,
      "lag_per_speed": 5.707605965455408e-05,
      "legs": 4,
      "loop_peak": 0.009838249492603193,
      "loop_rms": 0.0034053088377210446,
      "loop_score": 0.016648867168045284,
      "move_peak": 0.0110626220703125,
      "move_rms": 0.005282418993316278,
      "move_score": 0.021627460056945054,
      "overshoot": 0.0066375732421875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 92.2,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    62.7s | position | accept]** 92.2 rad/s accepted (pos_92.2rads: peak=0.01106 rms=0.00365 score=0.01836 stable dom=46.9Hz tq=16% lag=+0.00191 over=0.00664 noise=0.46%)

**[    63.3s | position | write]** SDO write pos_gain_rad_s=110.64
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    66.9s | measure | measurement]** pos_110.6rads: peak=0.01022 rms=0.00313 score=0.01648 stable dom=46.9Hz tq=18% lag=+0.00149 over=0.00557 noise=0.45%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/16_pos_110.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0018289442578294437,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0103759765625,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 5.250020051426867e-05,
        "prominence": 15.36913698285725
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 4.5787370424064225e-05,
        "prominence": 13.403993913147294
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 4.414324624521409e-05,
        "prominence": 12.922685851957931
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.1976018003876594e-05,
        "prominence": 12.288242032925657
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 4.161130314789644e-05,
        "prominence": 12.181473820112478
      }
    ],
    "rest_noise_pct": 0.45015220549737855,
    "ring_score": 0.05247640140960858,
    "rms": 0.003235476653154131,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0014857756785857372,
      "lag_per_speed": 4.695676469921811e-05,
      "legs": 4,
      "loop_peak": 0.00916239426689472,
      "loop_rms": 0.0029358725493173077,
      "loop_score": 0.015034139365529336,
      "move_peak": 0.010223388671875,
      "move_rms": 0.004629169747693958,
      "move_score": 0.019481728167262916,
      "overshoot": 0.0055694580078125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 110.60000000000001,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    66.9s | position | accept]** 110.6 rad/s accepted (pos_110.6rads: peak=0.01022 rms=0.00313 score=0.01648 stable dom=46.9Hz tq=18% lag=+0.00149 over=0.00557 noise=0.45%)

**[    67.5s | position | write]** SDO write pos_gain_rad_s=132.72
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    71.2s | measure | measurement]** pos_132.7rads: peak=0.00908 rms=0.00267 score=0.01442 stable dom=46.9Hz tq=18% lag=+0.00117 over=0.00450 noise=0.45%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/17_pos_132.7rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.002313082426857948,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0095367431640625,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 4.9562106569535515e-05,
        "prominence": 15.85272944350048
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.619525292996475e-05,
        "prominence": 14.775821629884913
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 4.460333897454955e-05,
        "prominence": 14.266638647577178
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.445381520661268e-05,
        "prominence": 14.218812596536546
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.033379967749471e-05,
        "prominence": 12.90100155082377
      }
    ],
    "rest_noise_pct": 0.45379823882040876,
    "ring_score": 0.05796987487565931,
    "rms": 0.002766412570859379,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0011651128785223023,
      "lag_per_speed": 3.833409692180262e-05,
      "legs": 4,
      "loop_peak": 0.008420624006999564,
      "loop_rms": 0.0025211126977168225,
      "loop_score": 0.013462849402433209,
      "move_peak": 0.0090789794921875,
      "move_rms": 0.004013988591970171,
      "move_score": 0.01710695667612784,
      "overshoot": 0.0045013427734375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 132.70000000000002,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    71.2s | position | accept]** 132.7 rad/s accepted (pos_132.7rads: peak=0.00908 rms=0.00267 score=0.01442 stable dom=46.9Hz tq=18% lag=+0.00117 over=0.00450 noise=0.45%)

**[    71.8s | position | write]** SDO write pos_gain_rad_s=159.24
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    75.4s | measure | measurement]** pos_159.2rads: peak=0.00816 rms=0.00228 score=0.01273 stable dom=43.9Hz tq=17% lag=+0.00093 over=0.00351 noise=0.49%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/18_pos_159.2rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 43.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0031604034664348365,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0081634521484375,
    "peaks": [
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 4.5253030109523844e-05,
        "prominence": 14.197186085335963
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.432309901474887e-05,
        "prominence": 13.905439769849302
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.3483538368135564e-05,
        "prominence": 13.64204528110355
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.190852922273494e-05,
        "prominence": 13.147919299500993
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 4.1528040896212164e-05,
        "prominence": 13.028549092426061
      }
    ],
    "rest_noise_pct": 0.4893950774308702,
    "ring_score": 0.0659819762680291,
    "rms": 0.002354978988533159,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0009269388312967415,
      "lag_per_speed": 3.1374802770546084e-05,
      "legs": 4,
      "loop_peak": 0.007624616616644115,
      "loop_rms": 0.0021643134474602123,
      "loop_score": 0.01195324351156454,
      "move_peak": 0.0081634521484375,
      "move_rms": 0.003465503469089699,
      "move_score": 0.015094459086616899,
      "overshoot": 0.003509521484375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 159.20000000000002,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    75.4s | position | accept]** 159.2 rad/s accepted (pos_159.2rads: peak=0.00816 rms=0.00228 score=0.01273 stable dom=43.9Hz tq=17% lag=+0.00093 over=0.00351 noise=0.49%)

**[    76.0s | position | write]** SDO write pos_gain_rad_s=191.04
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    79.7s | measure | measurement]** pos_191.0rads: peak=0.00710 rms=0.00195 score=0.01101 stable dom=38.9Hz tq=17% lag=+0.00074 over=0.00305 noise=0.47%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/19_pos_191.0rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 38.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0042230736112801315,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.007171630859375,
    "peaks": [
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.629616708615164e-05,
        "prominence": 14.077412923248936
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.394505629034619e-05,
        "prominence": 13.362503685962162
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 4.196871726761759e-05,
        "prominence": 12.76155241395928
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.1393168646272635e-05,
        "prominence": 12.586543636558718
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 3.9819685347522724e-05,
        "prominence": 12.108089900137756
      }
    ],
    "rest_noise_pct": 0.465796158668287,
    "ring_score": 0.07611948870694993,
    "rms": 0.0020183182189282985,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0007430508605435364,
      "lag_per_speed": 2.5905218053480064e-05,
      "legs": 4,
      "loop_peak": 0.006650436844151158,
      "loop_rms": 0.001862347491740438,
      "loop_score": 0.010375131827632033,
      "move_peak": 0.0070953369140625,
      "move_rms": 0.0030130236997892544,
      "move_score": 0.013121384313641009,
      "overshoot": 0.0030517578125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 191.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    79.7s | position | accept]** 191.0 rad/s accepted (pos_191.0rads: peak=0.00710 rms=0.00195 score=0.01101 stable dom=38.9Hz tq=17% lag=+0.00074 over=0.00305 noise=0.47%)

**[    80.3s | position | write]** SDO write pos_gain_rad_s=229.2
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    83.9s | measure | measurement]** pos_229.2rads: peak=0.00610 rms=0.00166 score=0.00942 stable dom=38.9Hz tq=17% lag=+0.00060 over=0.00244 noise=0.51%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/20_pos_229.2rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 38.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.005545031396156138,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.5963776320296825e-05,
        "prominence": 13.942600509163636
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.2824643168187595e-05,
        "prominence": 12.990379369195997
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.9948652873474525e-05,
        "prominence": 12.117979689326587
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 3.7763126087512695e-05,
        "prominence": 11.455024438078306
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 3.7056510774126315e-05,
        "prominence": 11.240680539101206
      }
    ],
    "rest_noise_pct": 0.5102816638447809,
    "ring_score": 0.08936304163202294,
    "rms": 0.001702636973358282,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0005989400749532585,
      "lag_per_speed": 2.1200352642282556e-05,
      "legs": 4,
      "loop_peak": 0.0058008178261329275,
      "loop_rms": 0.0015862398990836842,
      "loop_score": 0.008973297624300295,
      "move_peak": 0.006103515625,
      "move_rms": 0.0025764061343184854,
      "move_score": 0.01125632789363697,
      "overshoot": 0.00244140625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 229.20000000000002,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    83.9s | position | accept]** 229.2 rad/s accepted (pos_229.2rads: peak=0.00610 rms=0.00166 score=0.00942 stable dom=38.9Hz tq=17% lag=+0.00060 over=0.00244 noise=0.51%)

**[    84.5s | position | write]** SDO write pos_gain_rad_s=250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    88.2s | measure | measurement]** pos_250.0rads: peak=0.00572 rms=0.00154 score=0.00879 stable dom=38.9Hz tq=17% lag=+0.00054 over=0.00229 noise=0.50%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/21_pos_250.0rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 38.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.006384624170244229,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0057220458984375,
    "peaks": [
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.2495255511737133e-05,
        "prominence": 12.992808672722157
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.171379473434466e-05,
        "prominence": 12.753879167683817
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.007210892303421e-05,
        "prominence": 12.251938200622496
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 3.732261932480563e-05,
        "prominence": 11.41128924188034
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 3.724702293552375e-05,
        "prominence": 11.388175851680419
      }
    ],
    "rest_noise_pct": 0.49622603557900646,
    "ring_score": 0.09749801630658556,
    "rms": 0.001574246801443796,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.000542045658470219,
      "lag_per_speed": 1.9293334644263773e-05,
      "legs": 4,
      "loop_peak": 0.005446576427331773,
      "loop_rms": 0.0014697355199202087,
      "loop_score": 0.00838604746717219,
      "move_peak": 0.0057220458984375,
      "move_rms": 0.0023852073893427857,
      "move_score": 0.010492460677123071,
      "overshoot": 0.002288818359375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    88.2s | position | accept]** 250.0 rad/s accepted (pos_250.0rads: peak=0.00572 rms=0.00154 score=0.00879 stable dom=38.9Hz tq=17% lag=+0.00054 over=0.00229 noise=0.50%)

**[    88.2s | integral | start]** integral tighten from 19.90 ms toward 3.00 ms (lower = stronger)

**[    88.8s | integral | write]** SDO write integral_ms=13.93
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[    92.4s | measure | measurement]** integral_13.93ms: peak=0.00504 rms=0.00133 score=0.00769 stable dom=36.9Hz tq=18% lag=+0.00034 over=0.00206 noise=0.49%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/22_integral_13.93ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.00847511734147983,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.005035400390625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 5.037970635549716e-05,
        "prominence": 15.098368331746245
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.979534651063934e-05,
        "prominence": 14.923240669951474
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.9734833709048876e-05,
        "prominence": 11.90819078433246
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.679179846238056e-05,
        "prominence": 11.026188220562824
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 3.471905679002641e-05,
        "prominence": 10.405005218722085
      }
    ],
    "rest_noise_pct": 0.4860354647203243,
    "ring_score": 0.1127043892752434,
    "rms": 0.0013640400338658409,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00034071441389556625,
      "lag_per_speed": 1.3142031290517329e-05,
      "legs": 4,
      "loop_peak": 0.0048711816302956165,
      "loop_rms": 0.0012918504325583472,
      "loop_score": 0.007454882495412311,
      "move_peak": 0.005035400390625,
      "move_rms": 0.002096295428451794,
      "move_score": 0.00922799124752859,
      "overshoot": 0.0020599365234375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 13.93,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    92.4s | integral | accept]** 13.93 ms accepted (rms +13.6%, peak -12.0%)

**[    93.1s | integral | write]** SDO write integral_ms=9.751
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[    96.7s | measure | measurement]** integral_9.75ms: peak=0.00450 rms=0.00116 score=0.00683 stable dom=36.9Hz tq=18% lag=+0.00024 over=0.00183 noise=0.54%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/23_integral_9.75ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.012055818790724145,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00457763671875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 5.049809760738857e-05,
        "prominence": 15.028111338522146
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.7591734982891625e-05,
        "prominence": 14.163184872368122
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.409938227051356e-05,
        "prominence": 13.123869177684838
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 4.197669447594429e-05,
        "prominence": 12.492162439705828
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 3.665589785461399e-05,
        "prominence": 10.90870627356137
      }
    ],
    "rest_noise_pct": 0.5358201995222619,
    "ring_score": 0.130839375569855,
    "rms": 0.0011895569998526432,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00024029332348424144,
      "lag_per_speed": 9.293380971480219e-06,
      "legs": 4,
      "loop_peak": 0.00444042659531297,
      "loop_rms": 0.00114220366281534,
      "loop_score": 0.00672483392094365,
      "move_peak": 0.0045013427734375,
      "move_rms": 0.0018575525921400592,
      "move_score": 0.008216447957717619,
      "overshoot": 0.0018310546875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 9.75,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[    96.7s | integral | accept]** 9.75 ms accepted (rms +12.4%, peak -10.6%)

**[    97.3s | integral | write]** SDO write integral_ms=6.825
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   100.9s | measure | measurement]** integral_6.82ms: peak=0.00404 rms=0.00102 score=0.00609 stable dom=38.9Hz tq=18% lag=+0.00019 over=0.00145 noise=0.59%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/24_integral_6.82ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 38.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01620769256084695,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.004119873046875,
    "peaks": [
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 4.773887469791974e-05,
        "prominence": 14.229664321018289
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.7467566386871734e-05,
        "prominence": 14.14879466880833
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 4.2549399613208974e-05,
        "prominence": 12.682822487711732
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.9775387819640955e-05,
        "prominence": 11.855964776992822
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 3.515036403110766e-05,
        "prominence": 10.47737057250017
      }
    ],
    "rest_noise_pct": 0.5863561022982446,
    "ring_score": 0.1464501979165254,
    "rms": 0.0010449442450338948,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00019073486328125,
      "lag_per_speed": 6.936645871718728e-06,
      "legs": 4,
      "loop_peak": 0.00399811083153191,
      "loop_rms": 0.0010092593630173306,
      "loop_score": 0.006016629557566572,
      "move_peak": 0.0040435791015625,
      "move_rms": 0.0016469674780141676,
      "move_score": 0.007337514057590835,
      "overshoot": 0.0014495849609375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 6.82,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   101.0s | integral | accept]** 6.82 ms accepted (rms +12.1%, peak -10.2%)

**[   101.6s | integral | write]** SDO write integral_ms=4.774
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   105.2s | measure | measurement]** integral_4.77ms: peak=0.00320 rms=0.00091 score=0.00503 stable dom=36.9Hz tq=17% lag=+0.00015 over=0.00122 noise=0.60%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/25_integral_4.77ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02027052606998522,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.003204345703125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 5.219721860689329e-05,
        "prominence": 15.419095966075606
      },
      {
        "freq_hz": 39.155790058317095,
        "magnitude": 4.302060949840241e-05,
        "prominence": 12.708319026932372
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.213799570698097e-05,
        "prominence": 12.447594277336007
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.9559589719003575e-05,
        "prominence": 11.685931291659656
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 3.860614402233602e-05,
        "prominence": 11.4042827462443
      }
    ],
    "rest_noise_pct": 0.5982399155107905,
    "ring_score": 0.1648607430608761,
    "rms": 0.0009341293571847407,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00015177278437166131,
      "lag_per_speed": 5.423781624829445e-06,
      "legs": 4,
      "loop_peak": 0.0031782189189580065,
      "loop_rms": 0.000903617253932281,
      "loop_score": 0.0049854534268225685,
      "move_peak": 0.003204345703125,
      "move_rms": 0.0014730249483151828,
      "move_score": 0.0061503955997553655,
      "overshoot": 0.001220703125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 4.7700000000000005,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   105.2s | integral | accept]** 4.77 ms accepted (rms +10.7%, peak -20.8%)

**[   105.8s | integral | write]** SDO write integral_ms=3.339
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   109.5s | measure | measurement]** integral_3.34ms: peak=0.00298 rms=0.00084 score=0.00465 stable dom=36.9Hz tq=17% lag=+0.00013 over=0.00122 noise=0.49%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/26_integral_3.34ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.023166042964437087,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0029754638671875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.885575375859126e-05,
        "prominence": 14.165120465372574
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.982103028707963e-05,
        "prominence": 11.5456143376468
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.871077184758431e-05,
        "prominence": 11.223708659538573
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.682695583952155e-05,
        "prominence": 10.67751954902641
      },
      {
        "freq_hz": 49.153013051929975,
        "magnitude": 3.250991955844977e-05,
        "prominence": 9.425848368658789
      }
    ],
    "rest_noise_pct": 0.49169874463985197,
    "ring_score": 0.17492035512442214,
    "rms": 0.0008572652119001084,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0001287867880275107,
      "lag_per_speed": 4.4902530855324305e-06,
      "legs": 4,
      "loop_peak": 0.003027771331695413,
      "loop_rms": 0.0008295587226638088,
      "loop_score": 0.004686888777023031,
      "move_peak": 0.0029754638671875,
      "move_rms": 0.001354620430340935,
      "move_score": 0.0056847047278693694,
      "overshoot": 0.001220703125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.34,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   109.5s | integral | accept]** 3.34 ms accepted (rms +8.4%, peak -7.1%)

**[   110.1s | integral | write]** SDO write integral_ms=3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   113.7s | measure | measurement]** integral_3.00ms: peak=0.00282 rms=0.00082 score=0.00446 stable dom=36.9Hz tq=17% lag=+0.00012 over=0.00130 noise=0.47%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/27_integral_3.00ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.022480292721044327,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0028228759765625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.9498197798384645e-05,
        "prominence": 15.025394957467105
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 4.4823300197720924e-05,
        "prominence": 13.606309294554745
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.629845698985313e-05,
        "prominence": 11.018555763195375
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 3.367544334604788e-05,
        "prominence": 10.222328471496182
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.23652561173222e-05,
        "prominence": 9.824615393940961
      }
    ],
    "rest_noise_pct": 0.465274197509954,
    "ring_score": 0.1723537656691721,
    "rms": 0.00084169901078466,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0001232440655048077,
      "lag_per_speed": 4.231058477265447e-06,
      "legs": 4,
      "loop_peak": 0.002872164053852296,
      "loop_rms": 0.0008147542662240128,
      "loop_score": 0.004501672586300322,
      "move_peak": 0.0028228759765625,
      "move_rms": 0.0013309945261499258,
      "move_score": 0.005484865028862352,
      "overshoot": 0.0012969970703125,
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   113.8s | integral | accept]** 3.00 ms accepted (rms +1.8%, peak -5.1%)

**[   113.8s | feedforward | start]** speed FF trim from 100% (lag +0.00012 mm at 46.9165 mm/s, limit 100%, may end a move 0.02184 mm past the target)

**[   113.8s | feedforward | done]** speed FF settled at 100%

**[   114.4s | feedforward | write]** SDO write speed_ff_filter_hz=625
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   118.0s | measure | measurement]** sff_filter_625hz: peak=0.00336 rms=0.00099 score=0.00533 stable dom=36.9Hz tq=17% lag=+0.00015 over=0.00153 noise=0.65%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/28_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.019109982119428482,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00335693359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 5.583682066358222e-05,
        "prominence": 14.988202807279013
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.2712639171824545e-05,
        "prominence": 11.465296389251202
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 4.240793910000607e-05,
        "prominence": 11.383506158046538
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 3.703996036410955e-05,
        "prominence": 9.942586832723036
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.667936908561418e-05,
        "prominence": 9.845793799946556
      }
    ],
    "rest_noise_pct": 0.6497491091699812,
    "ring_score": 0.16317193852438522,
    "rms": 0.0010114738008245253,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00014623006184895834,
      "lag_per_speed": 5.029535649071237e-06,
      "legs": 4,
      "loop_peak": 0.0034197811164095255,
      "loop_rms": 0.000978559165821135,
      "loop_score": 0.005376899448051795,
      "move_peak": 0.00335693359375,
      "move_rms": 0.001599813127882787,
      "move_score": 0.006556559849515574,
      "overshoot": 0.00152587890625,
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 625.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   118.0s | feedforward | stall]** filter 625 Hz: error while moving -19.5%, lag +0.00015, past target 0.00153 (allowed 0.02184) - back to 1250 Hz

**[   118.7s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   118.7s | feedforward | start]** torque FF 120% (search 50-200%)

**[   119.3s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   122.9s | measure | measurement]** ff_138pct: peak=0.00282 rms=0.00082 score=0.00446 stable dom=36.9Hz tq=18% lag=+0.00015 over=0.00130 noise=0.55%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/29_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.026058772999997693,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0028228759765625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.9769527909334124e-05,
        "prominence": 10.880831114760626
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.55708646479042e-05,
        "prominence": 9.732088641389536
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.313322013747836e-05,
        "prominence": 9.065155951209382
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 3.224546787366558e-05,
        "prominence": 8.822269425718941
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 3.0488813216585932e-05,
        "prominence": 8.341653646366046
      }
    ],
    "rest_noise_pct": 0.5544324442713993,
    "ring_score": 0.1950253017216028,
    "rms": 0.0008367479642963217,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0001465561043502938,
      "lag_per_speed": 4.986369637371877e-06,
      "legs": 4,
      "loop_peak": 0.002876889524955942,
      "loop_rms": 0.0008090345148565215,
      "loop_score": 0.004494958554668985,
      "move_peak": 0.0028228759765625,
      "move_rms": 0.0013193234177524473,
      "move_score": 0.005461522812067394,
      "overshoot": 0.0012969970703125,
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   122.9s | feedforward | stall]** 138% no better - back to 120%

**[   123.5s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   124.1s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   127.8s | measure | measurement]** ff_104.3pct: peak=0.00275 rms=0.00083 score=0.00440 stable dom=36.9Hz tq=18% lag=+0.00011 over=0.00099 noise=0.53%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/30_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02547749502051537,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00274658203125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 5.327343662788047e-05,
        "prominence": 14.301483735066485
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 4.1186765158202594e-05,
        "prominence": 11.056764671002465
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.8176387089249456e-05,
        "prominence": 10.248615700057298
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 3.757293641220976e-05,
        "prominence": 10.086616764210882
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.383262791802122e-05,
        "prominence": 9.082514823736977
      }
    ],
    "rest_noise_pct": 0.5333324756734731,
    "ring_score": 0.18245396748266182,
    "rms": 0.0008449756212478883,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00010808308919270833,
      "lag_per_speed": 3.8383622132585776e-06,
      "legs": 4,
      "loop_peak": 0.002791295545480508,
      "loop_rms": 0.0008204804118809904,
      "loop_score": 0.004432256369242489,
      "move_peak": 0.00274658203125,
      "move_rms": 0.0013413384542343408,
      "move_score": 0.0054292589397186815,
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   127.8s | feedforward | stall]** 104.3% no better - back to 120%

**[   128.4s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   133.0s | rest | standstill]** verify: rest FERR rms 0.00006 mm, torque rms 0.49% (about mean -3.0%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 5.825381216070884e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.0165,
  "torque_peak_pct": 4.6000000000000005,
  "torque_rms_pct": 0.4860018004081878
}
```

**[   133.1s | measure | measurement]** verify: peak=0.00290 rms=0.00082 score=0.00454 stable dom=36.9Hz tq=16% lag=+0.00012 over=0.00107 noise=0.55%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_001442_X/X/31_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02619012407687674,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.002899169921875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 4.7145810165947265e-05,
        "prominence": 12.614690310448774
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 3.965688984753334e-05,
        "prominence": 10.610898027658527
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 3.726252047161026e-05,
        "prominence": 9.97024240927426
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.559261241827004e-05,
        "prominence": 9.523429153426843
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 3.310905648619153e-05,
        "prominence": 8.858910104086652
      }
    ],
    "rest_noise_pct": 0.553014285536865,
    "ring_score": 0.19155753802511596,
    "rms": 0.0008396262267706919,
    "scored_from_sample": 1062,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00011998364049145299,
      "lag_per_speed": 4.198773825485397e-06,
      "legs": 4,
      "loop_peak": 0.00294465204408195,
      "loop_rms": 0.0008133088879048423,
      "loop_score": 0.004571269819891635,
      "move_peak": 0.002899169921875,
      "move_rms": 0.0013262718260026475,
      "move_score": 0.0055517135738802955,
      "overshoot": 0.001068115234375,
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
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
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

**[   133.1s | verify | ok]** verify: peak=0.00290 rms=0.00082 score=0.00454 stable dom=36.9Hz tq=16% lag=+0.00012 over=0.00107 noise=0.55%

**[   133.2s | finalize | preset]** final tune saved as backup 20261210_001655_one_click

**[   133.3s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 0.04569070440420485,
  "baseline_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 120.0
  },
  "final_score": 0.004537170329229904,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 120.0
  },
  "improvement_pct": 90.06981750797357,
  "measurements": 30,
  "notch_applied": false,
  "preset": "20261210_001655_one_click",
  "reason": "score improved 90.1%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-10T00:16:55
**[   133.9s | finalize | ferr-window]** 6065 restored to its value before the run

