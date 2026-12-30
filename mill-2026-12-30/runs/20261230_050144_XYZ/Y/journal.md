# DJR A6 Autotune tune: axis Y

- started: 2026-12-30T05:02:29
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

**[     0.2s | baseline | backup]** backup saved  20261230_050229_pre_one_click

**[     5.9s | sweep | ok]** passed  +8 mm  F180  out trq +12.9 % mean 15.6 % peak  back trq -11.2 % mean 14.0 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.12000000000000001,
  "legs": {
    "back": {
      "ferr_peak": 0.012359619140625,
      "torque_mean_pct": -11.24767648102164,
      "torque_peak_pct": 14.0
    },
    "out": {
      "ferr_peak": 0.0101470947265625,
      "torque_mean_pct": 12.941965235899255,
      "torque_peak_pct": 15.600000000000001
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

**[    10.5s | measure | measurement]** warmup_1: peak 27.1 µm, RMS 5.51 µm, score 38.1, torque 26 %, strongest at 27.3 Hz, lag +0.9 µm, overshoot 14.4 µm, rest noise 0.18 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.00515034424175182,
    "ms": 0.3375726618569664,
    "n_samples": 3997,
    "peak_abs": 0.0274658203125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00031850128899022504,
        "prominence": 100.94805734647854
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00023826476544179913,
        "prominence": 75.51732453491633
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00022076721644843946,
        "prominence": 69.971527264191
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.0002069423672183423,
        "prominence": 65.5897815032528
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.00020176486714650155,
        "prominence": 63.94878791160797
      }
    ],
    "rest_noise_pct": 0.1795111314354096,
    "ring_score": 0.0653256373892618,
    "rms": 0.005646431850653033,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.34 @ 27 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0009404129224785408,
      "lag_per_speed": 6.321792047434517e-05,
      "legs": 4,
      "loop_peak": 0.02564797332971284,
      "loop_rms": 0.0053921574092340675,
      "loop_score": 0.036432288148180975,
      "move_peak": 0.0270843505859375,
      "move_rms": 0.007558628876653372,
      "move_score": 0.042201608339244245,
      "overshoot": 0.0144195556640625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0,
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

**[    10.5s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 27.1 µm, RMS 5.51 µm, score 38.1, torque 26 %, strongest at 27.3 Hz, lag +0.9 µm, overshoot 14.4 µm, rest noise 0.18 %, stable

**[    14.6s | measure | measurement]** baseline_1: peak 27.2 µm, RMS 5.51 µm, score 38.3, torque 25 %, strongest at 27.3 Hz, lag +0.9 µm, overshoot 14.0 µm, rest noise 0.18 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.005005126227598078,
    "ms": 0.45756322994405124,
    "n_samples": 3997,
    "peak_abs": 0.027313232421875,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.0003349633876080588,
        "prominence": 108.32920401214282
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00023050155322346976,
        "prominence": 74.54560918603602
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.00020122558788502815,
        "prominence": 65.07758330879784
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.0001997268882136713,
        "prominence": 64.59289468771989
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00018959005500929037,
        "prominence": 61.31458095893903
      }
    ],
    "rest_noise_pct": 0.1759500412164631,
    "ring_score": 0.0647701259775567,
    "rms": 0.0056506055199932155,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.46 @ 31 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0009490901308509925,
      "lag_per_speed": 6.332503383870501e-05,
      "legs": 4,
      "loop_peak": 0.02574591848407172,
      "loop_rms": 0.005391863925715987,
      "loop_score": 0.03652964633550369,
      "move_peak": 0.0272369384765625,
      "move_rms": 0.0075669000595292605,
      "move_score": 0.04237073859562102,
      "overshoot": 0.0139617919921875,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0,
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

**[    18.6s | measure | measurement]** baseline_2: peak 27.1 µm, RMS 5.53 µm, score 38.1, torque 25 %, strongest at 27.5 Hz, lag +1.0 µm, overshoot 14.4 µm, rest noise 0.18 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.004987159379886667,
    "ms": 0.4351905508455695,
    "n_samples": 3997,
    "peak_abs": 0.0273895263671875,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.0003309192063268936,
        "prominence": 100.66941796509033
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0002274605790531194,
        "prominence": 69.19611695387721
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.00021423558013089594,
        "prominence": 65.17292060070444
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00020605106377115707,
        "prominence": 62.68309685367549
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.0002001172347026662,
        "prominence": 60.87795799437573
      }
    ],
    "rest_noise_pct": 0.18094120238114506,
    "ring_score": 0.06492317429436271,
    "rms": 0.005662363566151043,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.44 @ 31 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0009517915259103407,
      "lag_per_speed": 6.351150606247583e-05,
      "legs": 4,
      "loop_peak": 0.025641302758166326,
      "loop_rms": 0.005409349584430485,
      "loop_score": 0.036460001927027294,
      "move_peak": 0.0270843505859375,
      "move_rms": 0.007594809193925687,
      "move_score": 0.04227396897378888,
      "overshoot": 0.0144195556640625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0,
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

**[    22.6s | measure | measurement]** baseline_3: peak 27.1 µm, RMS 5.60 µm, score 38.3, torque 25 %, strongest at 25.5 Hz, lag +1.0 µm, overshoot 14.4 µm, rest noise 0.19 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.006243124524759442,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0270843505859375,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00032574708258659656,
        "prominence": 102.49940496914533
      },
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.0002408858158193274,
        "prominence": 75.7970035861317
      },
      {
        "freq_hz": 44.28321240931186,
        "magnitude": 0.00018123790062715686,
        "prominence": 57.028222093753435
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00018042218042001353,
        "prominence": 56.77154800418189
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 0.00017537514235334447,
        "prominence": 55.183449671627585
      }
    ],
    "rest_noise_pct": 0.1856418795011757,
    "ring_score": 0.06512691740362116,
    "rms": 0.005728144636923613,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0009744668723175965,
      "lag_per_speed": 6.402721279814974e-05,
      "legs": 4,
      "loop_peak": 0.025576797434230334,
      "loop_rms": 0.005477419197445546,
      "loop_score": 0.036531635829121424,
      "move_peak": 0.0270843505859375,
      "move_rms": 0.007695406705255782,
      "move_score": 0.042475163996449065,
      "overshoot": 0.0144195556640625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 37.5,
    "torque_ff_pct": 125.0,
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

**[    22.7s | baseline | noise]** score 38.26  spread 0.4 %  n 3  improvement limit 4.0 %
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.03826132235276863,
    0.038144344238227504,
    0.038281393652576864
  ],
  "spread_pct": 0.358193094022647
}
```

**[    22.7s | baseline | rest-noise]** torque noise at rest 0.18 %  limit 0.90 %
```json
{
  "limit_pct": 0.9,
  "rest_noise_pct": 0.18094120238114506
}
```

**[    23.7s | rest | standstill]** baseline  following error 0.05 µm RMS  trq 0.21 % RMS  mean -0.7 %
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 5.066515416224363e-05,
  "n": 1000.0,
  "torque_mean_pct": -0.6883,
  "torque_peak_pct": 1.4000000000000001,
  "torque_rms_pct": 0.21408668804949083
}
```

**[    23.7s | speed_ff | start]** speed FF first pass  start 100 %  lag +0.9 µm at 29.9674 mm/s  cap 100 %  overshoot limit 17.2 µm

**[    23.7s | speed_ff | done]** speed FF 100 %  settled

**[    23.7s | speed | filter]** torque filter 920 Hz  tracks 6 × speed gain  range 920 to 1000 Hz

**[    23.7s | speed | start]** start 37.5 Hz  cap 120.0 Hz  step ×1.15

**[    24.3s | speed | write]** SDO write speed_gain_hz=43.125
```json
{
  "before": {
    "speed_gain_hz": 37.5
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 43.125
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    28.3s | measure | measurement]** speed_43.1hz: peak 24.5 µm, RMS 5.09 µm, score 34.7, torque 25 %, strongest at 27.5 Hz, lag +0.9 µm, overshoot 13.1 µm, rest noise 0.19 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/06_speed_43.1hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.00817053360683079,
    "ms": 0.19848976722484488,
    "n_samples": 3997,
    "peak_abs": 0.0244903564453125,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.0003528350361798439,
        "prominence": 109.09994211187323
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.0002594962656932048,
        "prominence": 80.23870835476066
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.00021847395006980314,
        "prominence": 67.55421900170535
      },
      {
        "freq_hz": 26.519889917441002,
        "magnitude": 0.00020221984442525233,
        "prominence": 62.528295260966395
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.0001808164887683131,
        "prominence": 55.91017454241713
      }
    ],
    "rest_noise_pct": 0.1902316506937983,
    "ring_score": 0.06788382956614654,
    "rms": 0.005202004356367595,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.20 @ 23 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0009284612958523337,
      "lag_per_speed": 5.8211782895540926e-05,
      "legs": 4,
      "loop_peak": 0.023167723869484978,
      "loop_rms": 0.004977373983510661,
      "loop_score": 0.0331224718365063,
      "move_peak": 0.0244903564453125,
      "move_rms": 0.007007438345138453,
      "move_score": 0.03850523313558941,
      "overshoot": 0.01312255859375,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 43.1,
    "torque_ff_pct": 125.0,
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

**[    28.3s | speed | accept]** 43.1 Hz accepted (peak 24.5 µm, RMS 5.09 µm, score 34.7, torque 25 %, strongest at 27.5 Hz, lag +0.9 µm, overshoot 13.1 µm, rest noise 0.19 %, stable)

**[    28.9s | speed | write]** SDO write speed_gain_hz=49.565
```json
{
  "before": {
    "speed_gain_hz": 43.1
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 49.565
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    32.9s | measure | measurement]** speed_49.6hz: peak 22.2 µm, RMS 4.66 µm, score 31.5, torque 25 %, strongest at 27.3 Hz, lag +0.8 µm, overshoot 12.1 µm, rest noise 0.20 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/07_speed_49.6hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.007311255565334737,
    "ms": 0.16228480079295463,
    "n_samples": 3997,
    "peak_abs": 0.0222015380859375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00037291991006369735,
        "prominence": 114.75845275199138
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.0001851392032189075,
        "prominence": 56.97279209766331
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.00017710222277969595,
        "prominence": 54.49957622714462
      },
      {
        "freq_hz": 26.519889917441002,
        "magnitude": 0.00017388333936660088,
        "prominence": 53.50903088454614
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00017289582937672247,
        "prominence": 53.20514494159334
      }
    ],
    "rest_noise_pct": 0.1953256263944843,
    "ring_score": 0.06864747735152943,
    "rms": 0.004752111706961195,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.16 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0008479106068099517,
      "lag_per_speed": 5.264434608070289e-05,
      "legs": 4,
      "loop_peak": 0.021005403496065504,
      "loop_rms": 0.0045607518765438376,
      "loop_score": 0.03012690724915318,
      "move_peak": 0.0222015380859375,
      "move_rms": 0.006467078098846808,
      "move_score": 0.035135694283631114,
      "overshoot": 0.0121307373046875,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 49.6,
    "torque_ff_pct": 125.0,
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

**[    33.0s | speed | accept]** 49.6 Hz accepted (peak 22.2 µm, RMS 4.66 µm, score 31.5, torque 25 %, strongest at 27.3 Hz, lag +0.8 µm, overshoot 12.1 µm, rest noise 0.20 %, stable)

**[    33.5s | speed | write]** SDO write speed_gain_hz=57.04
```json
{
  "before": {
    "speed_gain_hz": 49.6
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 57.04
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.6s | measure | measurement]** speed_57.0hz: peak 19.9 µm, RMS 4.29 µm, score 28.5, torque 25 %, strongest at 27.5 Hz, lag +0.8 µm, overshoot 11.0 µm, rest noise 0.23 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/08_speed_57.0hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0064841441475694955,
    "ms": 0.14104778911061855,
    "n_samples": 3997,
    "peak_abs": 0.0199127197265625,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.0003409330336613479,
        "prominence": 108.60028958642633
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.000155952297969618,
        "prominence": 49.676807610236786
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00015172775836413868,
        "prominence": 48.33112919475037
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.000145547389312095,
        "prominence": 46.362443844448904
      },
      {
        "freq_hz": 47.785839379539915,
        "magnitude": 0.00014368309466734406,
        "prominence": 45.76859426607251
      }
    ],
    "rest_noise_pct": 0.2334313557557376,
    "ring_score": 0.0691789227169732,
    "rms": 0.004381385954957625,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.14 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0007884799155042919,
      "lag_per_speed": 4.82922274451425e-05,
      "legs": 4,
      "loop_peak": 0.018815469822830208,
      "loop_rms": 0.00419934023673496,
      "loop_score": 0.02721415029630013,
      "move_peak": 0.0199127197265625,
      "move_rms": 0.005962427416491037,
      "move_score": 0.03183757455954457,
      "overshoot": 0.010986328125,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 57.0,
    "torque_ff_pct": 125.0,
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

**[    37.6s | speed | accept]** 57.0 Hz accepted (peak 19.9 µm, RMS 4.29 µm, score 28.5, torque 25 %, strongest at 27.5 Hz, lag +0.8 µm, overshoot 11.0 µm, rest noise 0.23 %, stable)

**[    38.2s | speed | write]** SDO write speed_gain_hz=65.55
```json
{
  "before": {
    "speed_gain_hz": 57.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 65.55
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    42.2s | measure | measurement]** speed_65.5hz: peak 18.2 µm, RMS 3.97 µm, score 26.2, torque 25 %, strongest at 27.3 Hz, lag +0.7 µm, overshoot 11.0 µm, rest noise 0.25 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/09_speed_65.5hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.006261137460346485,
    "ms": 0.25044746623692904,
    "n_samples": 3997,
    "peak_abs": 0.0182342529296875,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00022716111934956731,
        "prominence": 70.9174879652784
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00020588879777392138,
        "prominence": 64.27647645039445
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.00015661097172921555,
        "prominence": 48.89241933055457
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00014507366502408003,
        "prominence": 45.29058459864303
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.00013938097533447636,
        "prominence": 43.51338234806211
      }
    ],
    "rest_noise_pct": 0.2548067278235836,
    "ring_score": 0.06887329965999364,
    "rms": 0.004053400992425522,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.25 @ 27 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0007474678268760058,
      "lag_per_speed": 4.477726805396141e-05,
      "legs": 4,
      "loop_peak": 0.01721686657869726,
      "loop_rms": 0.003885502027774082,
      "loop_score": 0.024987870634245426,
      "move_peak": 0.0182342529296875,
      "move_rms": 0.0055212303902976234,
      "move_score": 0.029276713710282745,
      "overshoot": 0.010986328125,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 65.5,
    "torque_ff_pct": 125.0,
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

**[    42.2s | speed | accept]** 65.5 Hz accepted (peak 18.2 µm, RMS 3.97 µm, score 26.2, torque 25 %, strongest at 27.3 Hz, lag +0.7 µm, overshoot 11.0 µm, rest noise 0.25 %, stable)

**[    42.8s | speed | write]** SDO write speed_gain_hz=75.325
```json
{
  "before": {
    "speed_gain_hz": 65.5
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 75.32499999999999
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    46.8s | measure | measurement]** speed_75.3hz: peak 16.8 µm, RMS 3.72 µm, score 24.2, torque 25 %, strongest at 25.5 Hz, lag +0.7 µm, overshoot 10.4 µm, rest noise 0.30 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/10_speed_75.3hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.005872256718096611,
    "ms": 0.24755407566151863,
    "n_samples": 3997,
    "peak_abs": 0.01678466796875,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0002445564453894203,
        "prominence": 73.14852909186827
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00018437960159638355,
        "prominence": 55.149217718813006
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.000155105653003976,
        "prominence": 46.39317664683962
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.00013639186633558072,
        "prominence": 40.79575325301993
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 0.00012593656423498387,
        "prominence": 37.66849987537141
      }
    ],
    "rest_noise_pct": 0.29675318943390955,
    "ring_score": 0.06967541376223753,
    "rms": 0.0037962831024854404,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.25 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0007049003895771861,
      "lag_per_speed": 4.1794644281863164e-05,
      "legs": 4,
      "loop_peak": 0.0158715909189229,
      "loop_rms": 0.003639945574834617,
      "loop_score": 0.023151482068592133,
      "move_peak": 0.01678466796875,
      "move_rms": 0.005191298549727221,
      "move_score": 0.02716726506820444,
      "overshoot": 0.0103759765625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 75.3,
    "torque_ff_pct": 125.0,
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

**[    46.8s | speed | accept]** 75.3 Hz accepted (peak 16.8 µm, RMS 3.72 µm, score 24.2, torque 25 %, strongest at 25.5 Hz, lag +0.7 µm, overshoot 10.4 µm, rest noise 0.30 %, stable)

**[    47.4s | speed | write]** SDO write speed_gain_hz=86.595
```json
{
  "before": {
    "speed_gain_hz": 75.3
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 86.59499999999998
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    51.5s | measure | measurement]** speed_86.6hz: peak 15.4 µm, RMS 3.47 µm, score 22.4, torque 25 %, strongest at 25.5 Hz, lag +0.7 µm, overshoot 9.3 µm, rest noise 0.33 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/11_speed_86.6hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0048628100758067805,
    "ms": 0.19169582910894142,
    "n_samples": 3997,
    "peak_abs": 0.015411376953125,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00016727990699243544,
        "prominence": 48.76246440183385
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00015369347183543026,
        "prominence": 44.801988379323575
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 0.00011541185972652409,
        "prominence": 33.64281342958043
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 9.165452636400041e-05,
        "prominence": 26.717497991516808
      },
      {
        "freq_hz": 91.81886414812121,
        "magnitude": 8.49215332238888e-05,
        "prominence": 24.75481553780567
      }
    ],
    "rest_noise_pct": 0.32657734489305185,
    "ring_score": 0.06930185413429392,
    "rms": 0.0035441436210488595,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.19 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0006758399275751073,
      "lag_per_speed": 3.8455354382692574e-05,
      "legs": 4,
      "loop_peak": 0.014537631091177918,
      "loop_rms": 0.003401636906235778,
      "loop_score": 0.021340904903649476,
      "move_peak": 0.015411376953125,
      "move_rms": 0.004874220995348034,
      "move_score": 0.02515981894382107,
      "overshoot": 0.009307861328125,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0,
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

**[    51.5s | speed | accept]** 86.6 Hz accepted (peak 15.4 µm, RMS 3.47 µm, score 22.4, torque 25 %, strongest at 25.5 Hz, lag +0.7 µm, overshoot 9.3 µm, rest noise 0.33 %, stable)

**[    52.1s | speed | write]** SDO write speed_gain_hz=99.59
```json
{
  "before": {
    "speed_gain_hz": 86.60000000000001
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 99.59
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    56.1s | measure | measurement]** speed_99.6hz: peak 14.3 µm, RMS 3.26 µm, score 20.8, torque 24 %, strongest at 27.5 Hz, lag +0.7 µm, overshoot 8.9 µm, rest noise 0.36 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/12_speed_99.6hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.004742978144175195,
    "ms": 0.1691152640463919,
    "n_samples": 3997,
    "peak_abs": 0.0142669677734375,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00016876584993221283,
        "prominence": 52.662301034699645
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 0.00011373762924463043,
        "prominence": 35.49109771117573
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00010409570447738402,
        "prominence": 32.48239692929001
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 9.693830221896754e-05,
        "prominence": 30.248975460962356
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 8.663085939154217e-05,
        "prominence": 27.03260403692213
      }
    ],
    "rest_noise_pct": 0.3616572751982037,
    "ring_score": 0.06931337657817978,
    "rms": 0.0033307912671389295,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.17 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0006534920229932269,
      "lag_per_speed": 3.590180231452809e-05,
      "legs": 4,
      "loop_peak": 0.013482630155446327,
      "loop_rms": 0.0031976611055317184,
      "loop_score": 0.019877952366509764,
      "move_peak": 0.0142669677734375,
      "move_rms": 0.00458514247258127,
      "move_score": 0.02343725271860004,
      "overshoot": 0.00885009765625,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 99.60000000000001,
    "torque_ff_pct": 125.0,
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

**[    56.1s | speed | accept]** 99.6 Hz accepted (peak 14.3 µm, RMS 3.26 µm, score 20.8, torque 24 %, strongest at 27.5 Hz, lag +0.7 µm, overshoot 8.9 µm, rest noise 0.36 %, stable)

**[    56.7s | speed | write]** SDO write speed_gain_hz=114.54
```json
{
  "before": {
    "speed_gain_hz": 99.60000000000001
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 114.54
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    60.7s | measure | measurement]** speed_114.5hz: peak 13.3 µm, RMS 3.08 µm, score 19.4, torque 26 %, strongest at 27.5 Hz, lag +0.6 µm, overshoot 8.6 µm, rest noise 0.47 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/13_speed_114.5hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.003465275220168495,
    "ms": 0.23529833403847816,
    "n_samples": 3997,
    "peak_abs": 0.013275146484375,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00020060226058698203,
        "prominence": 64.41336803151964
      },
      {
        "freq_hz": 29.021766324746757,
        "magnitude": 8.836405619345162e-05,
        "prominence": 28.373690584003565
      },
      {
        "freq_hz": 26.519889917441002,
        "magnitude": 8.612253057470354e-05,
        "prominence": 27.653936907200436
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 8.465428812211871e-05,
        "prominence": 27.182484386271145
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 7.810699397263407e-05,
        "prominence": 25.080148817233507
      }
    ],
    "rest_noise_pct": 0.46791901828692173,
    "ring_score": 0.06954828995024906,
    "rms": 0.003151014135697938,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.24 @ 31 Hz (GM>=inf dB, PM>=180 deg; 6 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0006123980739085971,
      "lag_per_speed": 3.354777790757361e-05,
      "legs": 4,
      "loop_peak": 0.012542236643737962,
      "loop_rms": 0.0030216107180811645,
      "loop_score": 0.01858545807990029,
      "move_peak": 0.013275146484375,
      "move_rms": 0.004340737344680906,
      "move_score": 0.021956621173736812,
      "overshoot": 0.0086212158203125,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    60.7s | speed | accept]** 114.5 Hz accepted (peak 13.3 µm, RMS 3.08 µm, score 19.4, torque 26 %, strongest at 27.5 Hz, lag +0.6 µm, overshoot 8.6 µm, rest noise 0.47 %, stable)

**[    61.3s | speed | write]** SDO write speed_gain_hz=120
```json
{
  "before": {
    "speed_gain_hz": 114.5
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 120.0
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    65.4s | measure | measurement]** speed_120.0hz: peak 13.0 µm, RMS 3.03 µm, score 19.1, torque 25 %, strongest at 27.3 Hz, lag +0.6 µm, overshoot 8.5 µm, rest noise 0.50 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/14_speed_120.0hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0033294922226149277,
    "ms": 0.23075662602034078,
    "n_samples": 3997,
    "peak_abs": 0.0130462646484375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.0001715698375035275,
        "prominence": 55.09679577959433
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 9.93881265760221e-05,
        "prominence": 31.916841518037664
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 8.812409200382192e-05,
        "prominence": 28.29958442023314
      },
      {
        "freq_hz": 29.021766324746757,
        "magnitude": 7.993533499099306e-05,
        "prominence": 25.669901491173558
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.385498066810366e-05,
        "prominence": 23.717296970061724
      }
    ],
    "rest_noise_pct": 0.49503246774189297,
    "ring_score": 0.07043202498966274,
    "rms": 0.003101694285307537,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.23 @ 31 Hz (GM>=inf dB, PM>=180 deg; 6 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0006011013309331411,
      "lag_per_speed": 3.2936110165323395e-05,
      "legs": 4,
      "loop_peak": 0.01232671775865612,
      "loop_rms": 0.0029751219683893854,
      "loop_score": 0.01827696169543489,
      "move_peak": 0.0130462646484375,
      "move_rms": 0.004277434171015309,
      "move_score": 0.02160113299046812,
      "overshoot": 0.0084686279296875,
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
    "pos_gain_rad_s": 90.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 125.0,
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

**[    65.4s | speed | stall]** 120.0 Hz stable but no 4.0% improvement (peak 13.0 µm, RMS 3.03 µm, score 19.1, torque 25 %, strongest at 27.3 Hz, lag +0.6 µm, overshoot 8.5 µm, rest noise 0.50 %, stable); reverting to 114.5 Hz (stall 1/2)
```json
{
  "why": "improvement < 4.0 %"
}
```

**[    66.0s | speed | write]** SDO write speed_gain_hz=114.5
```json
{
  "before": {
    "speed_gain_hz": 120.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 114.5
  },
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    66.0s | position | start]** start 90.0 rad/s  target 229.0 rad/s  cap 250.0 rad/s  step ×1.2

**[    66.6s | position | write]** SDO write pos_gain_rad_s=108
```json
{
  "before": {
    "pos_gain_rad_s": 90.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 108.0
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    70.6s | measure | measurement]** pos_108.0rads: peak 11.7 µm, RMS 2.67 µm, score 17.1, torque 26 %, strongest at 27.5 Hz, lag +0.4 µm, overshoot 7.3 µm, rest noise 0.47 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/15_pos_108.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.004954827789358133,
    "ms": 0.2131538765397897,
    "n_samples": 3997,
    "peak_abs": 0.011749267578125,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00016356685808105033,
        "prominence": 51.06385891192375
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0001251048266504527,
        "prominence": 39.05641578145286
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 9.314816293191217e-05,
        "prominence": 29.07988027442035
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 8.69093708445757e-05,
        "prominence": 27.13219476730671
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 8.362916675308676e-05,
        "prominence": 26.108149426488907
      }
    ],
    "rest_noise_pct": 0.4700695688503291,
    "ring_score": 0.07844402859549082,
    "rms": 0.002719050931584278,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.21 @ 31 Hz (GM>=inf dB, PM>=180 deg; 6 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00043647995322559013,
      "lag_per_speed": 2.6480636583363487e-05,
      "legs": 4,
      "loop_peak": 0.011195223474724975,
      "loop_rms": 0.002622149007316683,
      "loop_score": 0.01643952148935834,
      "move_peak": 0.011749267578125,
      "move_rms": 0.0038079646062940176,
      "move_score": 0.019365196790713034,
      "overshoot": 0.00732421875,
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
    "pos_gain_rad_s": 108.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    70.6s | position | accept]** 108.0 rad/s accepted (peak 11.7 µm, RMS 2.67 µm, score 17.1, torque 26 %, strongest at 27.5 Hz, lag +0.4 µm, overshoot 7.3 µm, rest noise 0.47 %, stable)

**[    71.2s | position | write]** SDO write pos_gain_rad_s=129.6
```json
{
  "before": {
    "pos_gain_rad_s": 108.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 129.6
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    75.2s | measure | measurement]** pos_129.6rads: peak 10.7 µm, RMS 2.29 µm, score 15.3, torque 27 %, strongest at 27.3 Hz, lag +0.3 µm, overshoot 6.0 µm, rest noise 0.47 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/16_pos_129.6rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.006470008083764373,
    "ms": 0.190220278854824,
    "n_samples": 3997,
    "peak_abs": 0.01068115234375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.0001563392053130374,
        "prominence": 44.91721194498645
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00012801994589639875,
        "prominence": 36.78091513578081
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 8.46312492549253e-05,
        "prominence": 24.31507664594385
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 7.946283668215164e-05,
        "prominence": 22.830160034748516
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 7.424030107355108e-05,
        "prominence": 21.329693543620788
      }
    ],
    "rest_noise_pct": 0.47001105030537454,
    "ring_score": 0.08673957265613542,
    "rms": 0.0023367255622193253,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.19 @ 31 Hz (GM>=inf dB, PM>=180 deg; 6 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00030124647934549355,
      "lag_per_speed": 2.0596007750460183e-05,
      "legs": 4,
      "loop_peak": 0.010250230050330033,
      "loop_rms": 0.0022590367504520727,
      "loop_score": 0.014768303551234178,
      "move_peak": 0.01068115234375,
      "move_rms": 0.003312760330575224,
      "move_score": 0.01730667300490045,
      "overshoot": 0.0060272216796875,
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
    "pos_gain_rad_s": 129.6,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    75.3s | position | accept]** 129.6 rad/s accepted (peak 10.7 µm, RMS 2.29 µm, score 15.3, torque 27 %, strongest at 27.3 Hz, lag +0.3 µm, overshoot 6.0 µm, rest noise 0.47 %, stable)

**[    75.9s | position | write]** SDO write pos_gain_rad_s=155.52
```json
{
  "before": {
    "pos_gain_rad_s": 129.6
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 155.51999999999998
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    79.9s | measure | measurement]** pos_155.5rads: peak 9.2 µm, RMS 1.95 µm, score 13.1, torque 25 %, strongest at 27.3 Hz, lag +0.2 µm, overshoot 4.7 µm, rest noise 0.58 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/17_pos_155.5rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.007928245247875118,
    "ms": 0.13523686808140797,
    "n_samples": 3997,
    "peak_abs": 0.0091552734375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00011410018195326902,
        "prominence": 34.21253575490796
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0001012507657623357,
        "prominence": 30.359683784504906
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.320830374871286e-05,
        "prominence": 18.952786183072032
      },
      {
        "freq_hz": 30.773079809860782,
        "magnitude": 6.194735214817997e-05,
        "prominence": 18.574694308195717
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 6.136820503892155e-05,
        "prominence": 18.401039097102622
      }
    ],
    "rest_noise_pct": 0.5822875439801077,
    "ring_score": 0.09732274569301574,
    "rms": 0.001987402615197006,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.14 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00020366881538358368,
      "lag_per_speed": 1.555178449428214e-05,
      "legs": 4,
      "loop_peak": 0.008845036478246224,
      "loop_rms": 0.0019271376604522248,
      "loop_score": 0.012699311799150674,
      "move_peak": 0.0091552734375,
      "move_rms": 0.002848868494304908,
      "move_score": 0.014853010426109816,
      "overshoot": 0.004730224609375,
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
    "pos_gain_rad_s": 155.5,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    79.9s | position | accept]** 155.5 rad/s accepted (peak 9.2 µm, RMS 1.95 µm, score 13.1, torque 25 %, strongest at 27.3 Hz, lag +0.2 µm, overshoot 4.7 µm, rest noise 0.58 %, stable)

**[    80.5s | position | write]** SDO write pos_gain_rad_s=186.6
```json
{
  "before": {
    "pos_gain_rad_s": 155.5
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 186.6
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    84.5s | measure | measurement]** pos_186.6rads: peak 7.9 µm, RMS 1.65 µm, score 11.2, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.8 µm, rest noise 0.62 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/18_pos_186.6rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.012183383897996851,
    "ms": 0.11409121306698412,
    "n_samples": 3997,
    "peak_abs": 0.0079345703125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00012835265305328482,
        "prominence": 37.26814155947368
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 9.141858902308526e-05,
        "prominence": 26.544063062454132
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.49453469276881e-05,
        "prominence": 18.857361537555427
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.238461312096058e-05,
        "prominence": 18.11383354857313
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 5.930167765810388e-05,
        "prominence": 17.21868044877108
      }
    ],
    "rest_noise_pct": 0.6167939547439611,
    "ring_score": 0.11104591580577171,
    "rms": 0.0016860742662022344,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.11 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0001453841704667382,
      "lag_per_speed": 1.200407544717762e-05,
      "legs": 4,
      "loop_peak": 0.007695105325909265,
      "loop_rms": 0.0016399171294555887,
      "loop_score": 0.010974939584820442,
      "move_peak": 0.0079345703125,
      "move_rms": 0.002435740402158659,
      "move_score": 0.012806051116817319,
      "overshoot": 0.003814697265625,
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
    "pos_gain_rad_s": 186.60000000000002,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    84.5s | position | accept]** 186.6 rad/s accepted (peak 7.9 µm, RMS 1.65 µm, score 11.2, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.8 µm, rest noise 0.62 %, stable)

**[    85.1s | position | write]** SDO write pos_gain_rad_s=223.92
```json
{
  "before": {
    "pos_gain_rad_s": 186.60000000000002
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 223.92000000000002
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    89.2s | measure | measurement]** pos_223.9rads: peak 6.8 µm, RMS 1.41 µm, score 9.6, torque 26 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 3.1 µm, rest noise 0.75 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/19_pos_223.9rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.014151078828601863,
    "ms": 0.07286659986450711,
    "n_samples": 3997,
    "peak_abs": 0.0067901611328125,
    "peaks": [
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00015080533342506775,
        "prominence": 40.49150369757346
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 6.681136022750139e-05,
        "prominence": 17.938970580480113
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.157767373336879e-05,
        "prominence": 16.533716328418734
      },
      {
        "freq_hz": 91.06830122592947,
        "magnitude": 5.8109230403072586e-05,
        "prominence": 15.602433045899447
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 5.294382776670514e-05,
        "prominence": 14.215513132660085
      }
    ],
    "rest_noise_pct": 0.7462082851557823,
    "ring_score": 0.12822671285169238,
    "rms": 0.0014347608205600311,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.07 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 9.192929247418187e-05,
      "lag_per_speed": 9.130157854196795e-06,
      "legs": 4,
      "loop_peak": 0.0066173744352193455,
      "loop_rms": 0.0014019090014859982,
      "loop_score": 0.009421192438191343,
      "move_peak": 0.0067901611328125,
      "move_rms": 0.002093004222997276,
      "move_score": 0.010976169578807052,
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
    "pos_gain_rad_s": 223.9,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    89.2s | position | accept]** 223.9 rad/s accepted (peak 6.8 µm, RMS 1.41 µm, score 9.6, torque 26 %, strongest at 27.5 Hz, lag +0.1 µm, overshoot 3.1 µm, rest noise 0.75 %, stable)

**[    89.8s | position | write]** SDO write pos_gain_rad_s=250
```json
{
  "before": {
    "pos_gain_rad_s": 223.9
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 250.00000000000003
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    93.8s | measure | measurement]** pos_250.0rads: peak 6.2 µm, RMS 1.27 µm, score 8.7, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.88 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/20_pos_250.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016303727727813733,
    "ms": 0.10820041734517913,
    "n_samples": 3997,
    "peak_abs": 0.0061798095703125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00013429472000004705,
        "prominence": 37.04686082351247
      },
      {
        "freq_hz": 91.06830122592947,
        "magnitude": 6.458120645381365e-05,
        "prominence": 17.81552519196675
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 5.997635875750593e-05,
        "prominence": 16.54522095574269
      },
      {
        "freq_hz": 38.02852139104747,
        "magnitude": 5.645846720002501e-05,
        "prominence": 15.574767024849804
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 5.5124869734176215e-05,
        "prominence": 15.206877656512225
      }
    ],
    "rest_noise_pct": 0.8825632185778723,
    "ring_score": 0.14185752982734862,
    "rms": 0.0012948585963345064,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.11 @ 27 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 7.326510842777629e-05,
      "lag_per_speed": 7.761372447937796e-06,
      "legs": 4,
      "loop_peak": 0.006032926905687679,
      "loop_rms": 0.001266159259026061,
      "loop_score": 0.008565245423739801,
      "move_peak": 0.0061798095703125,
      "move_rms": 0.0018925250634014544,
      "move_score": 0.009964859697115408,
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
    "torque_ff_pct": 125.0,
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

**[    93.8s | position | accept]** 250.0 rad/s accepted (peak 6.2 µm, RMS 1.27 µm, score 8.7, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.88 %, stable)

**[    93.8s | integral | start]** start 3.00 ms  floor 3.00 ms  step ×0.7

**[    93.8s | integral | skip]** at the floor, skipped

**[    93.8s | feedforward | start]** speed FF trim  start 100 %  lag +0.1 µm at 29.9674 mm/s  cap 100 %  overshoot limit 17.0 µm

**[    93.8s | feedforward | done]** speed FF 100 %  settled

**[    94.4s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "before": {
    "speed_ff_filter_hz": 318.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 636.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    98.5s | measure | measurement]** sff_filter_636hz: peak 5.1 µm, RMS 1.04 µm, score 7.2, torque 26 %, strongest at 27.3 Hz, lag +0.0 µm, overshoot 2.0 µm, rest noise 1.01 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/21_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.026984077377132862,
    "ms": 0.04179026074768759,
    "n_samples": 3997,
    "peak_abs": 0.0051116943359375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 9.968439846450135e-05,
        "prominence": 26.939026977047625
      },
      {
        "freq_hz": 91.06830122592947,
        "magnitude": 7.551083731935913e-05,
        "prominence": 20.4062873924054
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 7.393868674699042e-05,
        "prominence": 19.981424451630335
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.868957516802019e-05,
        "prominence": 18.562887944317527
      },
      {
        "freq_hz": 89.31698774081545,
        "magnitude": 6.1615125306627e-05,
        "prominence": 16.651066249052853
      }
    ],
    "rest_noise_pct": 1.0132956692658215,
    "ring_score": 0.17250754043931055,
    "rms": 0.0010530323150386796,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.04 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 4.9607436544393775e-05,
      "lag_per_speed": 6.3324790268354005e-06,
      "legs": 4,
      "loop_peak": 0.005005766516541912,
      "loop_rms": 0.0010347803838367945,
      "loop_score": 0.007075327284215501,
      "move_peak": 0.0051116943359375,
      "move_rms": 0.0015500878244187695,
      "move_score": 0.00821186998477504,
      "overshoot": 0.001983642578125,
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
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[    98.5s | feedforward | backoff]** filter 636 Hz: score while moving -17.6 %, overshoot limit 17.0 µm; torque noise at rest 1.01% > 0.90% (3 × baseline 0.18%, minimum 0.9%); back to 318 Hz
```json
{
  "why": "score while moving -17.6 %, overshoot limit 17.0 \u00b5m; torque noise at rest 1.01% > 0.90% (3 \u00d7 baseline 0.18%, minimum 0.9%)"
}
```

**[    99.1s | feedforward | write]** SDO write speed_ff_filter_hz=318
```json
{
  "before": {
    "speed_ff_filter_hz": 636.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 318.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    99.7s | feedforward | write]** SDO write speed_ff_filter_hz=159
```json
{
  "before": {
    "speed_ff_filter_hz": 318.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 159.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   103.7s | measure | measurement]** sff_filter_159hz: peak 7.9 µm, RMS 1.77 µm, score 11.5, torque 26 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.8 µm, rest noise 0.71 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/22_sff_filter_159hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0088910309196907,
    "ms": 0.15125026152489898,
    "n_samples": 3997,
    "peak_abs": 0.0079345703125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.0001287167894139041,
        "prominence": 37.91248840992845
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00011228136538829317,
        "prominence": 33.07156730149747
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.84687683364658e-05,
        "prominence": 20.166921485674756
      },
      {
        "freq_hz": 91.06830122592947,
        "magnitude": 6.839328107565137e-05,
        "prominence": 20.14468732404164
      },
      {
        "freq_hz": 89.31698774081545,
        "magnitude": 6.371591197539373e-05,
        "prominence": 18.767006117029496
      }
    ],
    "rest_noise_pct": 0.7072037348475119,
    "ring_score": 0.1068834150278717,
    "rms": 0.0018041968245852726,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.15 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00013899905487191523,
      "lag_per_speed": 1.1300408009079732e-05,
      "legs": 4,
      "loop_peak": 0.007720711996737519,
      "loop_rms": 0.0017569136693455776,
      "loop_score": 0.011234539335428674,
      "move_peak": 0.0079345703125,
      "move_rms": 0.0026229441774301377,
      "move_score": 0.013180458667360275,
      "overshoot": 0.003814697265625,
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
    "speed_ff_filter_hz": 159.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 114.5,
    "torque_ff_pct": 125.0,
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

**[   103.7s | feedforward | stall]** filter 159 Hz: score while moving +32.3 %, overshoot limit 17.0 µm; back to 318 Hz
```json
{
  "why": "score while moving +32.3 %, overshoot limit 17.0 \u00b5m"
}
```

**[   104.3s | feedforward | write]** SDO write speed_ff_filter_hz=318
```json
{
  "before": {
    "speed_ff_filter_hz": 159.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_filter_hz": 318.0
  },
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   104.3s | feedforward | start]** torque FF  start 125 %  range 50 to 200 %

**[   104.9s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "before": {
    "torque_ff_pct": 125.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 143.8
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   109.0s | measure | measurement]** ff_143.8pct: peak 5.8 µm, RMS 1.26 µm, score 8.3, torque 24 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.88 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/23_ff_143.8pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01601890886674596,
    "ms": 0.08679383044265836,
    "n_samples": 3997,
    "peak_abs": 0.00579833984375,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 8.558364167127682e-05,
        "prominence": 23.078064595964847
      },
      {
        "freq_hz": 91.06830122592947,
        "magnitude": 7.126149236086472e-05,
        "prominence": 19.216024134911716
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 6.968344632286681e-05,
        "prominence": 18.790495988537636
      },
      {
        "freq_hz": 89.31698774081545,
        "magnitude": 5.9936315536166426e-05,
        "prominence": 16.162132559171155
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 5.178084832150994e-05,
        "prominence": 13.962969313547278
      }
    ],
    "rest_noise_pct": 0.8779516093323273,
    "ring_score": 0.1422740723234471,
    "rms": 0.001281472796963601,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.09 @ 27 Hz (GM>=inf dB, PM>=180 deg; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 8.636278144279774e-05,
      "lag_per_speed": 8.297963353206852e-06,
      "legs": 4,
      "loop_peak": 0.005659533989091059,
      "loop_rms": 0.001249996513372954,
      "loop_score": 0.008159527015836967,
      "move_peak": 0.00579833984375,
      "move_rms": 0.001863828075931509,
      "move_score": 0.009525995995613018,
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

**[   109.0s | feedforward | accept]** 143.8% accepted (peak 5.8 µm, RMS 1.26 µm, score 8.3, torque 24 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.88 %, stable)

**[   109.6s | feedforward | write]** SDO write torque_ff_pct=165.4
```json
{
  "before": {
    "torque_ff_pct": 143.8
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 165.4
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   113.8s | measure | measurement]** ff_165.4pct: peak 5.9 µm, RMS 1.24 µm, score 8.4, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 3.2 µm, rest noise 0.89 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/24_ff_165.4pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.018576179883102777,
    "ms": 0.05848764531809749,
    "n_samples": 3997,
    "peak_abs": 0.006103515625,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 7.401195287500142e-05,
        "prominence": 20.20523880087096
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.493085181215665e-05,
        "prominence": 17.726101196442247
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 5.8282217055208925e-05,
        "prominence": 15.911026093765505
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.472758253920213e-05,
        "prominence": 14.940612039605416
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 5.3274880288369256e-05,
        "prominence": 14.544024802754446
      }
    ],
    "rest_noise_pct": 0.8917847338320327,
    "ring_score": 0.14511951332598122,
    "rms": 0.0012716408953028036,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.06 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0001015888263227602,
      "lag_per_speed": 8.901947070758341e-06,
      "legs": 4,
      "loop_peak": 0.005697052046485916,
      "loop_rms": 0.0012290589353117442,
      "loop_score": 0.008155169917109404,
      "move_peak": 0.0058746337890625,
      "move_rms": 0.0018171411871827745,
      "move_score": 0.009508916163428048,
      "overshoot": 0.003204345703125,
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
    "torque_ff_pct": 165.4,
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

**[   113.8s | feedforward | stall]** 165.4% not improved; back to 143.8%
```json
{
  "why": "improvement < 4.0 %"
}
```

**[   114.4s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "before": {
    "torque_ff_pct": 165.4
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 143.8
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   119.4s | rest | standstill]** verify  following error 0.07 µm RMS  trq 0.76 % RMS  mean -5.4 %
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 7.03395420630866e-05,
  "n": 1000.0,
  "torque_mean_pct": -5.398500000000001,
  "torque_peak_pct": 7.6000000000000005,
  "torque_rms_pct": 0.7600708848521959
}
```

**[   119.4s | measure | measurement]** verify: peak 6.0 µm, RMS 1.26 µm, score 8.5, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.79 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Y/25_verify.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016142056290286404,
    "ms": 0.06044646821835497,
    "n_samples": 3997,
    "peak_abs": 0.0060272216796875,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00011108558835907856,
        "prominence": 31.29500759611873
      },
      {
        "freq_hz": 90.06755066300717,
        "magnitude": 6.680500272253904e-05,
        "prominence": 18.820290719464246
      },
      {
        "freq_hz": 31.02326745059136,
        "magnitude": 6.351441579787966e-05,
        "prominence": 17.893267292536624
      },
      {
        "freq_hz": 88.31623717789314,
        "magnitude": 5.752474254577203e-05,
        "prominence": 16.205857857236474
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 5.4862635911890275e-05,
        "prominence": 15.455889760027409
      }
    ],
    "rest_noise_pct": 0.7874331377887211,
    "ring_score": 0.1413258208769473,
    "rms": 0.0012787145926764127,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.06 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 8.857301376408261e-05,
      "lag_per_speed": 8.408718010941816e-06,
      "legs": 4,
      "loop_peak": 0.005859479186348799,
      "loop_rms": 0.0012489686875251872,
      "loop_score": 0.008357416561399173,
      "move_peak": 0.0060272216796875,
      "move_rms": 0.0018588829103845937,
      "move_score": 0.009744987500456687,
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

**[   119.4s | verify | ok]** verify: peak 6.0 µm, RMS 1.26 µm, score 8.5, torque 25 %, strongest at 27.3 Hz, lag +0.1 µm, overshoot 2.7 µm, rest noise 0.79 %, stable

**[   119.6s | finalize | preset]** backup saved  20261230_050429_one_click

**[   119.6s | finalize | result]** improved  score -77.7 %
```json
{
  "baseline_score": 0.03826132235276863,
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
    "torque_ff_pct": 125.0,
    "torque_filter_hz": 920.0
  },
  "final_score": 0.00854361390986075,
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
  "improvement_pct": 77.67036426214233,
  "measurements": 24,
  "notch_applied": false,
  "preset": "20261230_050429_one_click",
  "reason": "score -77.7 %"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-30T05:04:29
**[   120.2s | finalize | ferr-window]** 0x6065  restored

