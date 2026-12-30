# DJR A6 Autotune tune: axis X

- started: 2026-12-30T05:01:44
- engine: djr_a6_autotune v3.0
- speed ceiling: 120 Hz
- stimulus: 3x 0<->8 mm @ F1800 (~3.6s per measurement)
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

**[     0.2s | baseline | backup]** backup saved  20261230_050144_pre_one_click

**[     5.9s | sweep | ok]** passed  +8 mm  F180  out trq +6.9 % mean 15.9 % peak  back trq -7.1 % mean 15.6 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05,
  "legs": {
    "back": {
      "ferr_peak": 0.0009918212890625,
      "torque_mean_pct": -7.107165661582121,
      "torque_peak_pct": 15.600000000000001
    },
    "out": {
      "ferr_peak": 0.0006866455078125,
      "torque_mean_pct": 6.932919474991132,
      "torque_peak_pct": 15.9
    }
  }
}
```

**[     6.5s | baseline | ferr-window]** 0x6065  0.500031 → 1 mm  until the end of the run
```json
{
  "abort_ferr": 0.8,
  "prior": 0.500030517578125,
  "tuning": 1.0
}
```

**[    10.5s | measure | measurement]** warmup_1: peak 2.1 µm, RMS 0.46 µm, score 3.0, torque 21 %, strongest at 396.8 Hz, lag +0.0 µm, overshoot 0.8 µm, rest noise 0.59 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 396.8 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.10772984411179687,
    "ms": 0.023086876485009126,
    "n_samples": 3997,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 396.7975981986927,
        "magnitude": 5.172812025495541e-05,
        "prominence": 13.670648317169595
      },
      {
        "freq_hz": 398.29872404307616,
        "magnitude": 4.698543403976483e-05,
        "prominence": 12.41725664148141
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.016052204891447e-05,
        "prominence": 10.613576724973887
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.8875365049627086e-05,
        "prominence": 10.273936906573107
      },
      {
        "freq_hz": 399.29947460599845,
        "magnitude": 3.560815454510363e-05,
        "prominence": 9.410482260137861
      }
    ],
    "rest_noise_pct": 0.5930385923326289,
    "ring_score": 0.5440767288586308,
    "rms": 0.00047277043480903016,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.1119997736722105e-05,
      "lag_per_speed": 2.0752324864738865e-06,
      "legs": 4,
      "loop_peak": 0.0020431646662703684,
      "loop_rms": 0.0004625976783389588,
      "loop_score": 0.0029683600229482862,
      "move_peak": 0.0020599365234375,
      "move_rms": 0.0006915217633338824,
      "move_score": 0.0034429800501052646,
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

**[    10.6s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 2.1 µm, RMS 0.46 µm, score 3.0, torque 21 %, strongest at 396.8 Hz, lag +0.0 µm, overshoot 0.8 µm, rest noise 0.59 %, stable

**[    14.6s | measure | measurement]** baseline_1: peak 2.0 µm, RMS 0.46 µm, score 2.9, torque 18 %, strongest at 397.5 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.62 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 397.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.10453471626887431,
    "ms": 0.023180048803387164,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 397.54816112088446,
        "magnitude": 4.5529854125727553e-05,
        "prominence": 12.349535447065673
      },
      {
        "freq_hz": 399.29947460599845,
        "magnitude": 4.427659828274888e-05,
        "prominence": 12.00960184186746
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.016875939451741e-05,
        "prominence": 10.89539001459118
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 3.941724530177928e-05,
        "prominence": 10.691549038039609
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 3.689689795378411e-05,
        "prominence": 10.007929037258704
      }
    ],
    "rest_noise_pct": 0.6158419792296183,
    "ring_score": 0.5157533011371523,
    "rms": 0.00047492023011836164,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.144743956209764e-05,
      "lag_per_speed": 2.083316063437364e-06,
      "legs": 4,
      "loop_peak": 0.0019668053901580112,
      "loop_rms": 0.00046176862426120316,
      "loop_score": 0.0028903426386804173,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0006902231879853993,
      "move_score": 0.0033640889540957983,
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

**[    18.6s | measure | measurement]** baseline_2: peak 2.0 µm, RMS 0.46 µm, score 2.9, torque 20 %, strongest at 399.0 Hz, lag +0.0 µm, overshoot 0.8 µm, rest noise 0.54 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 399.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.10555151540850737,
    "ms": 0.021725351556396086,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 399.04928696526787,
        "magnitude": 4.424753991448268e-05,
        "prominence": 12.223495212756452
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 3.9551218544735e-05,
        "prominence": 10.926124513919312
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.9110515161261716e-05,
        "prominence": 10.804379085618832
      },
      {
        "freq_hz": 397.29797348015387,
        "magnitude": 3.743604894228628e-05,
        "prominence": 10.341803542410625
      },
      {
        "freq_hz": 32.77458093570539,
        "magnitude": 3.236764583113744e-05,
        "prominence": 8.941644318074411
      }
    ],
    "rest_noise_pct": 0.5399808994609239,
    "ring_score": 0.5184475874299541,
    "rms": 0.0004758239510362044,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.4803718272196887e-05,
      "lag_per_speed": 2.170861097791875e-06,
      "legs": 4,
      "loop_peak": 0.0019992939827384363,
      "loop_rms": 0.0004624473273020321,
      "loop_score": 0.0029241886373425003,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0006911775513845652,
      "move_score": 0.0033659976808941305,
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

**[    22.6s | measure | measurement]** baseline_3: peak 2.0 µm, RMS 0.46 µm, score 2.9, torque 19 %, strongest at 401.1 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 0.54 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 401.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.09982947216512196,
    "ms": 0.021331523974451348,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 401.0507880911125,
        "magnitude": 4.7568679009901646e-05,
        "prominence": 13.13458931731047
      },
      {
        "freq_hz": 399.29947460599845,
        "magnitude": 4.5864670366996316e-05,
        "prominence": 12.664081113518428
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.2066697046564525e-05,
        "prominence": 11.615390655000759
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 3.930388292568616e-05,
        "prominence": 10.852526737122151
      },
      {
        "freq_hz": 397.54816112088446,
        "magnitude": 3.392925752013955e-05,
        "prominence": 9.368493568541968
      }
    ],
    "rest_noise_pct": 0.5365847812426551,
    "ring_score": 0.5271091224559425,
    "rms": 0.0004723204941337111,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.5540462379291847e-05,
      "lag_per_speed": 2.1845712615496935e-06,
      "legs": 4,
      "loop_peak": 0.0019422999354272714,
      "loop_rms": 0.00045901885220245737,
      "loop_score": 0.002860337639832186,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0006855564139383922,
      "move_score": 0.0033547554060017843,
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

**[    22.7s | baseline | noise]** score 2.91  spread 0.2 %  n 3  improvement limit 4.0 %
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.002910250040081267,
    0.002911865552353126,
    0.0029050757803028354
  ],
  "spread_pct": 0.23330545337269204
}
```

**[    22.7s | baseline | rest-noise]** torque noise at rest 0.54 %  limit 1.62 %
```json
{
  "limit_pct": 1.6199426983827716,
  "rest_noise_pct": 0.5399808994609239
}
```

**[    23.7s | rest | standstill]** baseline  following error 0.01 µm RMS  trq 0.31 % RMS  mean -3.2 %
```json
{
  "ferr_peak": 7.62939453125e-05,
  "ferr_rms": 7.62939453125e-06,
  "n": 1000.0,
  "torque_mean_pct": -3.1933000000000002,
  "torque_peak_pct": 4.2,
  "torque_rms_pct": 0.31196972609533763
}
```

**[    23.7s | speed_ff | start]** speed FF first pass  start 100 %  lag +0.0 µm at 29.9674 mm/s  cap 100 %  overshoot limit 3.9 µm

**[    23.7s | speed_ff | done]** speed FF 100 %  settled

**[    23.7s | speed | filter]** torque filter 600 Hz  tracks 6 × speed gain  range 600 to 1000 Hz

**[    23.7s | speed | start]** start 150.0 Hz  cap 120.0 Hz  step ×1.15

**[    23.7s | speed | skip]** at the cap, skipped

**[    23.7s | position | start]** start 360.0 rad/s  target 300.0 rad/s  cap 250.0 rad/s  step ×1.2

**[    23.7s | position | skip]** at the cap, skipped

**[    23.7s | integral | start]** start 3.00 ms  floor 3.00 ms  step ×0.7

**[    23.7s | integral | skip]** at the floor, skipped

**[    23.7s | feedforward | start]** speed FF trim  start 100 %  lag +0.0 µm at 29.9674 mm/s  cap 100 %  overshoot limit 3.9 µm

**[    23.7s | feedforward | done]** speed FF 100 %  settled

**[    24.3s | feedforward | write]** SDO write speed_ff_filter_hz=625
```json
{
  "before": {
    "speed_ff_filter_hz": 1250.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 625.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    28.4s | measure | measurement]** sff_filter_625hz: peak 2.4 µm, RMS 0.55 µm, score 3.5, torque 18 %, strongest at 399.3 Hz, lag +0.0 µm, overshoot 1.1 µm, rest noise 0.88 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/06_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 399.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.08160498044577918,
    "ms": 0.02831708856270085,
    "n_samples": 3997,
    "peak_abs": 0.0023651123046875,
    "peaks": [
      {
        "freq_hz": 399.29947460599845,
        "magnitude": 4.914201737383667e-05,
        "prominence": 13.248313731962615
      },
      {
        "freq_hz": 401.0507880911125,
        "magnitude": 4.879270687797073e-05,
        "prominence": 13.154142281818544
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.242607317761744e-05,
        "prominence": 11.437746309770535
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.937668393970456e-05,
        "prominence": 10.61565418832969
      },
      {
        "freq_hz": 394.04553415065635,
        "magnitude": 3.656666631536911e-05,
        "prominence": 9.858094831408367
      }
    ],
    "rest_noise_pct": 0.8757038138245731,
    "ring_score": 0.47519646142955474,
    "rms": 0.0005606060441204594,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.03 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.8487438807671673e-05,
      "lag_per_speed": 2.5279724198075936e-06,
      "legs": 4,
      "loop_peak": 0.002390330667955993,
      "loop_rms": 0.000547363975703147,
      "loop_score": 0.0034850586193622872,
      "move_peak": 0.0023651123046875,
      "move_rms": 0.0008162453090847799,
      "move_score": 0.003997602922857059,
      "overshoot": 0.0011444091796875,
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
    "speed_ff_filter_hz": 625.0,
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

**[    28.4s | feedforward | stall]** filter 625 Hz: score while moving +18.8 %, overshoot limit 3.9 µm; back to 1250 Hz
```json
{
  "why": "score while moving +18.8 %, overshoot limit 3.9 \u00b5m"
}
```

**[    29.0s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "before": {
    "speed_ff_filter_hz": 625.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 1250.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    29.0s | feedforward | start]** torque FF  start 120 %  range 50 to 200 %

**[    29.6s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "before": {
    "torque_ff_pct": 120.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 138.0
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    33.6s | measure | measurement]** ff_138pct: peak 2.0 µm, RMS 0.47 µm, score 2.9, torque 20 %, strongest at 397.5 Hz, lag +0.0 µm, overshoot 1.1 µm, rest noise 0.91 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/07_ff_138pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 397.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.14342215406982234,
    "ms": 0.02084804023059,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 397.54816112088446,
        "magnitude": 6.451711029568293e-05,
        "prominence": 17.316016351451243
      },
      {
        "freq_hz": 396.7975981986927,
        "magnitude": 6.378234043921499e-05,
        "prominence": 17.118808404740033
      },
      {
        "freq_hz": 398.54891168380675,
        "magnitude": 6.250286817175735e-05,
        "prominence": 16.775405505834822
      },
      {
        "freq_hz": 399.29947460599845,
        "magnitude": 4.81246088668875e-05,
        "prominence": 12.916364515197147
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.536185245715803e-05,
        "prominence": 12.174856798148118
      }
    ],
    "rest_noise_pct": 0.9121058303765355,
    "ring_score": 0.6539308611768978,
    "rms": 0.0004773166889910963,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.4312555534133585e-05,
      "lag_per_speed": 2.2833387460334366e-06,
      "legs": 4,
      "loop_peak": 0.0019317627342698034,
      "loop_rms": 0.00046551099295795905,
      "loop_score": 0.0028627847201857216,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0006877847783646201,
      "move_score": 0.00335921213485424,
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
    "torque_ff_pct": 138.0,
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

**[    33.6s | feedforward | stall]** 138% not improved; back to 120%
```json
{
  "why": "improvement < 4.0 %"
}
```

**[    34.2s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "before": {
    "torque_ff_pct": 138.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 120.0
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    34.8s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "before": {
    "torque_ff_pct": 120.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 104.3
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    38.8s | measure | measurement]** ff_104.3pct: peak 2.0 µm, RMS 0.46 µm, score 2.9, torque 17 %, strongest at 46.8 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.74 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/08_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 46.8 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.08803228486306738,
    "ms": 0.023978821042246648,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.363889645130794e-05,
        "prominence": 11.995683739242539
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.144178351983867e-05,
        "prominence": 11.391730064687243
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 3.374286383781958e-05,
        "prominence": 9.27541152435984
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 3.351334400083631e-05,
        "prominence": 9.212319934053339
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 3.305492016764504e-05,
        "prominence": 9.086306038912117
      }
    ],
    "rest_noise_pct": 0.7410828995697931,
    "ring_score": 0.47011984821654096,
    "rms": 0.0004712571163227757,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 1.948278860984442e-05,
      "lag_per_speed": 1.9479110503156605e-06,
      "legs": 4,
      "loop_peak": 0.0020050645114840825,
      "loop_rms": 0.00046089838266547304,
      "loop_score": 0.0029268612768150286,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0006872655883356968,
      "move_score": 0.0033581737547963937,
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
    "torque_ff_pct": 104.30000000000001,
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

**[    38.8s | feedforward | stall]** 104.3% not improved; back to 120%
```json
{
  "why": "improvement < 4.0 %"
}
```

**[    39.4s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "before": {
    "torque_ff_pct": 104.30000000000001
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 120.0
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    44.4s | rest | standstill]** verify  following error 0.08 µm RMS  trq 0.86 % RMS  mean -3.5 %
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 7.791700092582267e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.4717,
  "torque_peak_pct": 6.7,
  "torque_rms_pct": 0.858166131934837
}
```

**[    44.4s | measure | measurement]** verify: peak 2.1 µm, RMS 0.47 µm, score 3.0, torque 19 %, strongest at 46.8 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 0.91 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/X/09_verify.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 46.8 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.10515231196637041,
    "ms": 0.024252177297703785,
    "n_samples": 3997,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.042726332986017e-05,
        "prominence": 10.76658622301194
      },
      {
        "freq_hz": 399.04928696526787,
        "magnitude": 3.7695386631297315e-05,
        "prominence": 10.03903299276424
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.750022402878847e-05,
        "prominence": 9.987057300759709
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 3.53872595679532e-05,
        "prominence": 9.424332738670941
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 3.4598060828295807e-05,
        "prominence": 9.214153380046442
      }
    ],
    "rest_noise_pct": 0.9088806951897365,
    "ring_score": 0.5399995961936607,
    "rms": 0.0004741852644972287,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.6359066942730686e-05,
      "lag_per_speed": 2.24513072272216e-06,
      "legs": 4,
      "loop_peak": 0.0020823333350906787,
      "loop_rms": 0.0004642662384788253,
      "loop_score": 0.0030108658120483293,
      "move_peak": 0.0020599365234375,
      "move_rms": 0.0006899128218615253,
      "move_score": 0.003439762167160551,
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

**[    44.5s | verify | ok]** verify: peak 2.1 µm, RMS 0.47 µm, score 3.0, torque 19 %, strongest at 46.8 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 0.91 %, stable

**[    44.5s | finalize | result]** no change  no step above the improvement limit
```json
{
  "baseline_score": 0.002910250040081267,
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
  "final_score": 0.00299201461659435,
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
  "improvement_pct": -2.809537853689023,
  "measurements": 8,
  "notch_applied": false,
  "preset": null,
  "reason": "no step above the improvement limit"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-30T05:02:28
**[    45.1s | finalize | ferr-window]** 0x6065  restored

