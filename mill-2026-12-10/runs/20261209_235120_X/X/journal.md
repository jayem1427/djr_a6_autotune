# DJR A6 Autotune tune: axis X

- started: 2026-12-09T23:51:20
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
  "position": 0.0003967285156250555,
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_235120_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.3% mean, 11.1% peak; back torque -5.1% mean, 9.4% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.24064807537578134,
  "legs": {
    "back": {
      "ferr_peak": 0.055999755859375,
      "torque_mean_pct": -5.103775620280476,
      "torque_peak_pct": 9.4
    },
    "out": {
      "ferr_peak": 0.032958984375,
      "torque_mean_pct": 6.286623516720604,
      "torque_peak_pct": 11.100000000000001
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04120 rms=0.01171 score=0.06463 stable dom=46.1Hz tq=16% lag=+0.00761 over=0.01953
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0006984918861076957,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04119873046875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001470788848790605,
        "prominence": 43.63600742239067
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001239745299462553,
        "prominence": 36.781306258682235
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011317548966065752,
        "prominence": 33.577399712582704
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010963533467091002,
        "prominence": 32.52709103274699
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00010311521686255179,
        "prominence": 30.592673938720687
      }
    ],
    "ring_score": 0.025799253752827815,
    "rms": 0.011714848747190646,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007608310449496973,
      "lag_per_speed": 0.000197452910652087,
      "legs": 6,
      "loop_peak": 0.035980172457366365,
      "loop_rms": 0.010747517627055643,
      "loop_score": 0.057475207711477655,
      "move_peak": 0.04119873046875,
      "move_rms": 0.013774650873582246,
      "move_score": 0.0687480322159145,
      "overshoot": 0.01953125,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04120 rms=0.01171 score=0.06463 stable dom=46.1Hz tq=16% lag=+0.00761 over=0.01953

**[    11.8s | measure | measurement]** baseline_1: peak=0.02632 rms=0.01115 score=0.04863 stable dom=46.1Hz tq=15% lag=+0.00730 over=0.01923
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007595922892553848,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0263214111328125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015223334075058076,
        "prominence": 46.016057021794786
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013176864014090807,
        "prominence": 39.83012675484001
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011370160939216599,
        "prominence": 34.36894779726357
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011161330892504672,
        "prominence": 33.737710560402014
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010934309543060038,
        "prominence": 33.051485893078656
      }
    ],
    "ring_score": 0.025163087703184737,
    "rms": 0.011154289256713086,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007304221476584758,
      "lag_per_speed": 0.00018575382056472197,
      "legs": 6,
      "loop_peak": 0.021742808882633812,
      "loop_rms": 0.010256128760128746,
      "loop_score": 0.042255066402891305,
      "move_peak": 0.0263214111328125,
      "move_rms": 0.012570456241020577,
      "move_score": 0.05146232361485366,
      "overshoot": 0.01922607421875,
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

**[    15.5s | measure | measurement]** baseline_2: peak=0.02655 rms=0.01112 score=0.04879 stable dom=46.1Hz tq=15% lag=+0.00731 over=0.01892
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007404461232678818,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.02655029296875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00014757252917627892,
        "prominence": 45.2336078473778
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012733315422601657,
        "prominence": 39.02987904577529
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012073106609862773,
        "prominence": 37.006221478916025
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00011536607345576538,
        "prominence": 35.36175570560521
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011075190558216257,
        "prominence": 33.94743109314836
      }
    ],
    "ring_score": 0.025122053943415344,
    "rms": 0.011118145119182382,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007313785389957265,
      "lag_per_speed": 0.0001853724661105523,
      "legs": 6,
      "loop_peak": 0.021827719583056678,
      "loop_rms": 0.010220667145183571,
      "loop_score": 0.04226905387342382,
      "move_peak": 0.02655029296875,
      "move_rms": 0.012492530295597961,
      "move_score": 0.05153535355994592,
      "overshoot": 0.0189208984375,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.02571 rms=0.01108 score=0.04786 stable dom=46.1Hz tq=15% lag=+0.00724 over=0.01900
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007620718715234174,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0257110595703125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015201692169178858,
        "prominence": 44.45968646674998
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001192207955465525,
        "prominence": 34.86795503636713
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011871759416487626,
        "prominence": 34.72078605405922
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00011218167338282943,
        "prominence": 32.80925551188397
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011205934460105363,
        "prominence": 32.77347857848021
      }
    ],
    "ring_score": 0.02515629836344305,
    "rms": 0.011076630949869923,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007238360891314993,
      "lag_per_speed": 0.00018376448890026155,
      "legs": 6,
      "loop_peak": 0.021024818645647585,
      "loop_rms": 0.01019173407180516,
      "loop_score": 0.041408286789257905,
      "move_peak": 0.0257110595703125,
      "move_rms": 0.012397200784317091,
      "move_score": 0.05050546113894668,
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

**[    19.1s | baseline | noise]** baseline spread 1.9% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.04862998964623867,
    0.048786583207114764,
    0.047864321470052346
  ],
  "spread_pct": 1.8964876278433505
}
```

**[    20.2s | rest | standstill]** baseline: rest FERR rms 0.00037 mm, torque rms 0.52% (about mean 1.7%)
```json
{
  "ferr_peak": 0.000762939453125,
  "ferr_rms": 0.00037184200641381343,
  "n": 1000.0,
  "torque_mean_pct": 1.6576,
  "torque_peak_pct": 3.2,
  "torque_rms_pct": 0.5207900152652699
}
```

**[    20.2s | speed_ff | start]** speed FF first pass from 100% (lag +0.00730 mm at 46.9165 mm/s, limit 100%, may end a move 0.02405 mm past the target)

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

**[    24.4s | measure | measurement]** speed_46.0hz: peak=0.03281 rms=0.01016 score=0.05312 stable dom=46.1Hz tq=15% lag=+0.00650 over=0.01717
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/06_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008048937342414404,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.032806396484375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013091316847504443,
        "prominence": 39.790281524344145
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011187745304511884,
        "prominence": 34.00448866028686
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011145926925481304,
        "prominence": 33.87738417615426
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011067423116464804,
        "prominence": 33.63877650223677
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.0001045554438056748,
        "prominence": 31.77900735573143
      }
    ],
    "ring_score": 0.026796125424225433,
    "rms": 0.01015789786745225,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006502700327468394,
      "lag_per_speed": 0.00017082785941118056,
      "legs": 6,
      "loop_peak": 0.028550274619460726,
      "loop_rms": 0.009323042854657158,
      "loop_score": 0.04719636032877504,
      "move_peak": 0.032806396484375,
      "move_rms": 0.011965546200725525,
      "move_score": 0.056737488885826054,
      "overshoot": 0.0171661376953125,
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

**[    24.4s | speed | stall]** 46.0 Hz stable but no 4.0% improvement (speed_46.0hz: peak=0.03281 rms=0.01016 score=0.05312 stable dom=46.1Hz tq=15% lag=+0.00650 over=0.01717) - reverting to 40.0 Hz (stall 1/2)

**[    25.0s | speed | write]** SDO write speed_gain_hz=40
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    25.6s | speed | write]** SDO write speed_gain_hz=46
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    29.2s | measure | measurement]** speed_46.0hz: peak=0.03365 rms=0.01017 score=0.05399 stable dom=46.1Hz tq=15% lag=+0.00646 over=0.01709
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/07_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007990378003331024,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0336456298828125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013381134057597954,
        "prominence": 41.05273157604185
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00010970576936533019,
        "prominence": 33.65724820267228
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00010944420429532604,
        "prominence": 33.57700118801471
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010841559980797592,
        "prominence": 33.261429849028545
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00010350060700996038,
        "prominence": 31.753531645732824
      }
    ],
    "ring_score": 0.026885228578461203,
    "rms": 0.010173054552248416,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006458141185619213,
      "lag_per_speed": 0.0001712274583652311,
      "legs": 6,
      "loop_peak": 0.029547840628142016,
      "loop_rms": 0.009335475394174566,
      "loop_score": 0.048218791416491144,
      "move_peak": 0.0336456298828125,
      "move_rms": 0.012043906813343722,
      "move_score": 0.057733443509499945,
      "overshoot": 0.01708984375,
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

**[    29.2s | speed | stall]** 46.0 Hz stable but no 4.0% improvement (speed_46.0hz: peak=0.03365 rms=0.01017 score=0.05399 stable dom=46.1Hz tq=15% lag=+0.00646 over=0.01709) - reverting to 40.0 Hz (stall 2/2)

**[    29.8s | speed | write]** SDO write speed_gain_hz=40
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    29.8s | position | start]** position ladder from 64.0 rad/s toward ~80.0 (cap 96.0)

**[    30.4s | position | write]** SDO write pos_gain_rad_s=76.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    34.1s | measure | measurement]** pos_76.8rads: peak=0.03387 rms=0.00976 score=0.05339 stable dom=46.1Hz tq=15% lag=+0.00567 over=0.01671
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/08_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009113971163506784,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.03387451171875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001432585394844378,
        "prominence": 42.57093105958674
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012093468642476884,
        "prominence": 35.937140061802985
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011537456230464487,
        "prominence": 34.28488490513042
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0001063421628433868,
        "prominence": 31.600802991747265
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.00010400654797481505,
        "prominence": 30.906748034119317
      }
    ],
    "ring_score": 0.028278950034120214,
    "rms": 0.009758151448698632,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00566737943904692,
      "lag_per_speed": 0.00015790117342811692,
      "legs": 6,
      "loop_peak": 0.030230419552666074,
      "loop_rms": 0.00901809379944227,
      "loop_score": 0.048266607151550615,
      "move_peak": 0.03387451171875,
      "move_rms": 0.01160360822068119,
      "move_score": 0.05708172816011238,
      "overshoot": 0.0167083740234375,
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

**[    34.1s | position | stall]** 76.8 rad/s stable but no improvement (pos_76.8rads: peak=0.03387 rms=0.00976 score=0.05339 stable dom=46.1Hz tq=15% lag=+0.00567 over=0.01671) - reverting to 64.0 (stall 1/2)

**[    34.7s | position | write]** SDO write pos_gain_rad_s=64
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    35.3s | position | write]** SDO write pos_gain_rad_s=76.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    38.9s | measure | measurement]** pos_76.8rads: peak=0.03448 rms=0.00979 score=0.05406 stable dom=46.1Hz tq=15% lag=+0.00565 over=0.01663
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/09_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009276590166635911,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.03448486328125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001440613866449844,
        "prominence": 45.41699492557432
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012811186539209192,
        "prominence": 40.388726472258156
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011220278011915869,
        "prominence": 35.37320592273071
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011123901602615768,
        "prominence": 35.0693683022506
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010562712511114159,
        "prominence": 33.30015569680581
      }
    ],
    "ring_score": 0.028402601509612744,
    "rms": 0.009786274856098743,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005654011696492166,
      "lag_per_speed": 0.00015834689253765952,
      "legs": 6,
      "loop_peak": 0.030825785609492125,
      "loop_rms": 0.009044175651920942,
      "loop_score": 0.04891413691333401,
      "move_peak": 0.03448486328125,
      "move_rms": 0.01169994190058161,
      "move_score": 0.057884747082413215,
      "overshoot": 0.016632080078125,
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

**[    38.9s | position | stall]** 76.8 rad/s stable but no improvement (pos_76.8rads: peak=0.03448 rms=0.00979 score=0.05406 stable dom=46.1Hz tq=15% lag=+0.00565 over=0.01663) - reverting to 64.0 (stall 2/2)

**[    39.5s | position | write]** SDO write pos_gain_rad_s=64
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    39.5s | integral | start]** integral tighten from 19.90 ms toward 3.00 ms (lower = stronger)

**[    40.1s | integral | write]** SDO write integral_ms=13.93
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[    43.7s | measure | measurement]** integral_13.93ms: peak=0.03250 rms=0.00935 score=0.05119 stable dom=46.1Hz tq=15% lag=+0.00497 over=0.01770
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/10_integral_13.93ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010351778081234859,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.032501220703125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013103502542832302,
        "prominence": 40.21252855238912
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0001306771537054768,
        "prominence": 40.10270351266401
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001278456786924832,
        "prominence": 39.23376965751194
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001179164081746454,
        "prominence": 36.186637237017564
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 0.00010786958428375063,
        "prominence": 33.103429588888204
      }
    ],
    "ring_score": 0.03021916025397212,
    "rms": 0.009345608573687002,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004969648486189014,
      "lag_per_speed": 0.00014142061091013602,
      "legs": 6,
      "loop_peak": 0.02947320835742275,
      "loop_rms": 0.008728925698525614,
      "loop_score": 0.04693105975447398,
      "move_peak": 0.032501220703125,
      "move_rms": 0.011312919242773457,
      "move_score": 0.05512705918867192,
      "overshoot": 0.0177001953125,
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

**[    43.7s | integral | stall]** 13.93 ms: rms +16.2% / peak +23.5% - not worth it, reverting to 19.90 ms

**[    44.4s | integral | write]** SDO write integral_ms=19.9
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[    44.4s | feedforward | start]** speed FF trim from 100% (lag +0.00730 mm at 46.9165 mm/s, limit 100%, may end a move 0.02223 mm past the target)

**[    44.4s | feedforward | done]** speed FF settled at 100%

**[    45.0s | feedforward | write]** SDO write speed_ff_filter_hz=625
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    48.6s | measure | measurement]** sff_filter_625hz: peak=0.04051 rms=0.01194 score=0.06440 stable dom=46.1Hz tq=16% lag=+0.00741 over=0.02014
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/11_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005855753109093873,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0405120849609375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001434333762485294,
        "prominence": 44.890007914046116
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00012057449226300954,
        "prominence": 37.73591651736696
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011772805240791805,
        "prominence": 36.845072900881824
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001124137139796405,
        "prominence": 35.1818568465519
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 9.837260832324559e-05,
        "prominence": 30.7874448866369
      }
    ],
    "ring_score": 0.0254037879330858,
    "rms": 0.01194460951225851,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007405620694500089,
      "lag_per_speed": 0.00019591584276255908,
      "legs": 6,
      "loop_peak": 0.03532572817713342,
      "loop_rms": 0.011012816372488405,
      "loop_score": 0.057351360922110226,
      "move_peak": 0.0405120849609375,
      "move_rms": 0.014027647071298416,
      "move_score": 0.06856737910353433,
      "overshoot": 0.0201416015625,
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
    "speed_ff_filter_hz": 625.0,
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

**[    48.6s | feedforward | stall]** filter 625 Hz: error while moving -33.2%, lag +0.00741, past target 0.02014 (allowed 0.02223) - back to 1250 Hz

**[    49.2s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    49.2s | feedforward | start]** torque FF 120% (search 50-200%)

**[    49.8s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    53.4s | measure | measurement]** ff_138pct: peak=0.03418 rms=0.01157 score=0.05732 stable dom=46.1Hz tq=15% lag=+0.00844 over=0.01999
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/12_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005791115993475076,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0341796875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00014037451620881018,
        "prominence": 42.11800796627524
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012438932998620135,
        "prominence": 37.32180835077854
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011276841668438084,
        "prominence": 33.83506636768666
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 9.870913157020817e-05,
        "prominence": 29.616714643802354
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 9.63303770662999e-05,
        "prominence": 28.902992496426336
      }
    ],
    "ring_score": 0.025126258935613204,
    "rms": 0.011569882102902166,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00843917542373353,
      "lag_per_speed": 0.00020414171024274737,
      "legs": 6,
      "loop_peak": 0.029190170425713376,
      "loop_rms": 0.010518391716242553,
      "loop_score": 0.05022695385819848,
      "move_peak": 0.0341796875,
      "move_rms": 0.0123926454115454,
      "move_score": 0.0589649783230908,
      "overshoot": 0.019989013671875,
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

**[    53.5s | feedforward | stall]** 138% no better - back to 120%

**[    54.1s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    54.7s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    58.3s | measure | measurement]** ff_104.3pct: peak=0.04257 rms=0.01160 score=0.06577 stable dom=46.1Hz tq=15% lag=+0.00596 over=0.01884
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/13_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0006496898717431083,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.042572021484375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013979858811267106,
        "prominence": 45.33908745542145
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00013767300953099825,
        "prominence": 44.64972574934925
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012540021044656635,
        "prominence": 40.66944584435185
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00012003984997132822,
        "prominence": 38.93098871355785
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 9.865560246021996e-05,
        "prominence": 31.99570931507701
      }
    ],
    "ring_score": 0.02749246948423202,
    "rms": 0.011599151667782899,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005961252413583956,
      "lag_per_speed": 0.00017720254990406765,
      "legs": 6,
      "loop_peak": 0.038004488339709645,
      "loop_rms": 0.010818507241544265,
      "loop_score": 0.059641502822798176,
      "move_peak": 0.042572021484375,
      "move_rms": 0.014487656730420925,
      "move_score": 0.07154733494521685,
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

**[    58.3s | feedforward | stall]** 104.3% no better - back to 120%

**[    58.9s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    63.5s | rest | standstill]** verify: rest FERR rms 0.00034 mm, torque rms 0.52% (about mean 1.8%)
```json
{
  "ferr_peak": 0.0006866455078125,
  "ferr_rms": 0.00034356850199984945,
  "n": 1000.0,
  "torque_mean_pct": 1.7729000000000001,
  "torque_peak_pct": 3.3000000000000003,
  "torque_rms_pct": 0.5160189822089881
}
```

**[    63.5s | measure | measurement]** verify: peak=0.03838 rms=0.01143 score=0.06124 stable dom=46.9Hz tq=15% lag=+0.00717 over=0.01862
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_235120_X/X/14_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0005668794908347033,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0383758544921875,
    "peaks": [
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0001251430018307937,
        "prominence": 37.66070375322388
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00011851549585633651,
        "prominence": 35.66621316665289
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00011573989706975835,
        "prominence": 34.830920724327875
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00010758592033864607,
        "prominence": 32.37705196947484
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010392081723260129,
        "prominence": 31.27407089756157
      }
    ],
    "ring_score": 0.025468991167979564,
    "rms": 0.011432735080465595,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007166957583522525,
      "lag_per_speed": 0.00019022501644073872,
      "legs": 6,
      "loop_peak": 0.03348387072949718,
      "loop_rms": 0.010513826385156848,
      "loop_score": 0.05451152349981087,
      "move_peak": 0.0383758544921875,
      "move_rms": 0.0132943708661462,
      "move_score": 0.06496459622447989,
      "overshoot": 0.01861572265625,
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

**[    63.6s | verify | ok]** verify: peak=0.03838 rms=0.01143 score=0.06124 stable dom=46.9Hz tq=15% lag=+0.00717 over=0.01862

**[    63.6s | finalize | result]** campaign status: no_change
```json
{
  "baseline_score": 0.04862998964623867,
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
  "final_score": 0.06124132465311869,
  "final_values": {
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
  "improvement_pct": -25.93324633342885,
  "measurements": 13,
  "notch_applied": false,
  "preset": null,
  "reason": "no meaningful improvement found beyond the baseline"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-09T23:52:23
**[    64.2s | finalize | ferr-window]** 6065 restored to its value before the run

