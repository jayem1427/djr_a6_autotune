# DJR A6 Autotune tune: axis Z

- started: 2026-12-30T05:04:29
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
    "axis": "Z",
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

**[     0.0s | preflight | machine]** drive ready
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

**[     0.2s | baseline | backup]** backup saved  20261230_050430_pre_one_click

**[     5.9s | sweep | ok]** passed  +8 mm  F180  out trq +29.6 % mean 33.8 % peak  back trq -4.8 % mean 27.2 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.19999999999999998,
  "legs": {
    "back": {
      "ferr_peak": 0.035400390625,
      "torque_mean_pct": -4.759382759843916,
      "torque_peak_pct": 27.200000000000003
    },
    "out": {
      "ferr_peak": 0.0193023681640625,
      "torque_mean_pct": 29.56959914863427,
      "torque_peak_pct": 33.800000000000004
    }
  }
}
```

**[     6.6s | baseline | ferr-window]** 0x6065  0.500031 → 1 mm  until the end of the run
```json
{
  "abort_ferr": 0.8,
  "prior": 0.500030517578125,
  "tuning": 1.0
}
```

**[    10.6s | measure | measurement]** warmup_1: peak 32.3 µm, RMS 11.19 µm, score 54.7, torque 37 %, strongest at 30.0 Hz, lag -1.1 µm, overshoot 32.3 µm, rest noise 0.23 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 30.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.00225968499665594,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.037841796875,
    "peaks": [
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005228555131907236,
        "prominence": 146.09519108891286
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00046282268312714924,
        "prominence": 129.32094359896266
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00037888939507831385,
        "prominence": 105.86848025706338
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.00036947765535451696,
        "prominence": 103.23867167947715
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.0003040776990684929,
        "prominence": 84.9647530350964
      }
    ],
    "rest_noise_pct": 0.22657466314429545,
    "ring_score": 0.038894182697502604,
    "rms": 0.01190506680294436,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0010714715130850992,
      "lag_per_speed": -1.8247966376919625e-05,
      "legs": 4,
      "loop_peak": 0.0323486328125,
      "loop_rms": 0.011187511495026505,
      "loop_score": 0.054723655802553006,
      "move_peak": 0.0251007080078125,
      "move_rms": 0.009056091605528714,
      "move_score": 0.043212891218869925,
      "overshoot": 0.0323486328125,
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

**[    10.6s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 32.3 µm, RMS 11.19 µm, score 54.7, torque 37 %, strongest at 30.0 Hz, lag -1.1 µm, overshoot 32.3 µm, rest noise 0.23 %, stable

**[    14.7s | measure | measurement]** baseline_1: peak 32.8 µm, RMS 11.26 µm, score 55.3, torque 39 %, strongest at 30.0 Hz, lag -1.0 µm, overshoot 32.8 µm, rest noise 0.22 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 30.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.002643647378138417,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.032806396484375,
    "peaks": [
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005615332588048925,
        "prominence": 155.14950723852678
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0003777483711229435,
        "prominence": 104.37044061221721
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.0003123930876444467,
        "prominence": 86.31302394431839
      },
      {
        "freq_hz": 25.769326995249273,
        "magnitude": 0.0002910094472798505,
        "prominence": 80.40480530630943
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0002870646436111207,
        "prominence": 79.31487103125197
      }
    ],
    "rest_noise_pct": 0.22409613031221173,
    "ring_score": 0.03839351381128907,
    "rms": 0.011601081039431818,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0010195719837630768,
      "lag_per_speed": -1.6155433801054015e-05,
      "legs": 4,
      "loop_peak": 0.032806396484375,
      "loop_rms": 0.011255196142396517,
      "loop_score": 0.055316788769168034,
      "move_peak": 0.0257110595703125,
      "move_rms": 0.009043090975271261,
      "move_score": 0.043797241520855026,
      "overshoot": 0.032806396484375,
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

**[    18.7s | measure | measurement]** baseline_2: peak 33.9 µm, RMS 11.80 µm, score 57.5, torque 41 %, strongest at 30.0 Hz, lag -1.0 µm, overshoot 33.9 µm, rest noise 0.24 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 30.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0025808725646028078,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.03387451171875,
    "peaks": [
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005010014871602536,
        "prominence": 139.43418940862804
      },
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00039197246828724913,
        "prominence": 109.09022185926096
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 0.00035240047585651484,
        "prominence": 98.07690387663614
      },
      {
        "freq_hz": 29.021766324746757,
        "magnitude": 0.00035051385016548114,
        "prominence": 97.55183532756288
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0003292474394343315,
        "prominence": 91.63316079680185
      }
    ],
    "rest_noise_pct": 0.2353019838769056,
    "ring_score": 0.038760797304084764,
    "rms": 0.012047018454637534,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0010345524472740075,
      "lag_per_speed": -1.3590075313141003e-05,
      "legs": 4,
      "loop_peak": 0.03387451171875,
      "loop_rms": 0.01179446067681059,
      "loop_score": 0.05746343307237118,
      "move_peak": 0.027008056640625,
      "move_rms": 0.009069293486223295,
      "move_score": 0.045146643613071594,
      "overshoot": 0.03387451171875,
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

**[    22.7s | measure | measurement]** baseline_3: peak 35.3 µm, RMS 12.16 µm, score 59.6, torque 42 %, strongest at 25.5 Hz, lag -1.1 µm, overshoot 35.3 µm, rest noise 0.24 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0026697315471622945,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0353240966796875,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0003869167086318412,
        "prominence": 110.1920434642115
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0003641417936931141,
        "prominence": 103.70585571156553
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00034667442523805033,
        "prominence": 98.73123202366159
      },
      {
        "freq_hz": 27.5206404803633,
        "magnitude": 0.00032033445206776823,
        "prominence": 91.22973259581539
      },
      {
        "freq_hz": 46.03452589442589,
        "magnitude": 0.0003009432410200992,
        "prominence": 85.7072076623636
      }
    ],
    "rest_noise_pct": 0.24166348540950683,
    "ring_score": 0.03925471720171773,
    "rms": 0.012484830196171803,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0010749096522515425,
      "lag_per_speed": -1.2688423527599362e-05,
      "legs": 4,
      "loop_peak": 0.0353240966796875,
      "loop_rms": 0.012153229176028202,
      "loop_score": 0.0596305550317439,
      "move_peak": 0.0264739990234375,
      "move_rms": 0.00923705413403498,
      "move_score": 0.04494810729150746,
      "overshoot": 0.0353240966796875,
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

**[    22.8s | baseline | noise]** score 57.47  spread 7.5 %  n 3  improvement limit 15.0 %
```json
{
  "improve_pct": 15.0,
  "scores": [
    0.055324374806179646,
    0.05746855604968937,
    0.05963488903145678
  ],
  "spread_pct": 7.500648218044851
}
```

**[    22.8s | baseline | rest-noise]** torque noise at rest 0.24 %  limit 0.90 %
```json
{
  "limit_pct": 0.9,
  "rest_noise_pct": 0.2353019838769056
}
```

**[    23.8s | rest | standstill]** baseline  following error 0.13 µm RMS  trq 0.44 % RMS  mean 13.1 %
```json
{
  "ferr_peak": 0.00030517578125,
  "ferr_rms": 0.00012603519612903872,
  "n": 1000.0,
  "torque_mean_pct": 13.088100000000003,
  "torque_peak_pct": 14.4,
  "torque_rms_pct": 0.4445541474331333
}
```

**[    23.8s | speed_ff | start]** speed FF first pass  start 101 %  lag -1.0 µm at 29.9674 mm/s  cap 100 %  overshoot limit 37.1 µm

**[    24.5s | speed_ff | write]** SDO write speed_ff_pct=100
```json
{
  "before": {
    "speed_ff_pct": 101.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_pct": 100.0
  },
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    28.5s | measure | measurement]** sff_100pct: peak 34.3 µm, RMS 11.94 µm, score 58.2, torque 43 %, strongest at 25.5 Hz, lag +4.6 µm, overshoot 34.3 µm, rest noise 0.24 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/06_sff_100pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0021728123338882253,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.034332275390625,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0004652451797012767,
        "prominence": 122.89470291334733
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00033890486353036425,
        "prominence": 89.52185715539255
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0002476043163159427,
        "prominence": 65.40478057880833
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.00023287552827223166,
        "prominence": 61.51416524332491
      },
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 0.00022489553037743343,
        "prominence": 59.406245562867284
      }
    ],
    "rest_noise_pct": 0.23504321156803698,
    "ring_score": 0.040800686149353144,
    "rms": 0.012257805324894733,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004628799503964927,
      "lag_per_speed": 0.0001777224599173594,
      "legs": 4,
      "loop_peak": 0.034332275390625,
      "loop_rms": 0.011501402295350857,
      "loop_score": 0.05733507998132671,
      "move_peak": 0.030364990234375,
      "move_rms": 0.009768499782112324,
      "move_score": 0.04990198979859965,
      "overshoot": 0.034332275390625,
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
    "speed_ff_pct": 100.0,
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

**[    28.5s | speed_ff | stall]** 100%: score while moving +10.5 %, overshoot limit 37.1 µm; back to 101%
```json
{
  "why": "score while moving +10.5 %, overshoot limit 37.1 \u00b5m"
}
```

**[    29.2s | speed_ff | write]** SDO write speed_ff_pct=101
```json
{
  "before": {
    "speed_ff_pct": 100.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_pct": 101.0
  },
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    29.2s | speed | filter]** torque filter 150 Hz  tracks 6 × speed gain  range 150 to 1000 Hz

**[    29.2s | speed | start]** start 26.0 Hz  cap 120.0 Hz  step ×1.15

**[    29.9s | speed | write]** SDO write speed_gain_hz=29.9, torque_filter_hz=180
```json
{
  "before": {
    "speed_gain_hz": 26.0,
    "torque_filter_hz": 150.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 29.9,
    "torque_filter_hz": 180.0
  },
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    33.9s | measure | measurement]** speed_29.9hz: peak 31.7 µm, RMS 10.99 µm, score 53.7, torque 43 %, strongest at 25.5 Hz, lag -1.5 µm, overshoot 31.7 µm, rest noise 0.23 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/07_speed_29.9hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.001943990487858013,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.03204345703125,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.00046759012616420494,
        "prominence": 129.02709448657865
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0002714485872744277,
        "prominence": 74.90368285964686
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.00020408128447150579,
        "prominence": 56.314309693528955
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.0001781806873324479,
        "prominence": 49.1672836822345
      },
      {
        "freq_hz": 37.02777082812517,
        "magnitude": 0.00017551966429164696,
        "prominence": 48.43299941893546
      }
    ],
    "rest_noise_pct": 0.23398810425909744,
    "ring_score": 0.03943724737652323,
    "rms": 0.011337751028466944,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0015113896054771325,
      "lag_per_speed": -2.677102227852154e-05,
      "legs": 4,
      "loop_peak": 0.03173828125,
      "loop_rms": 0.010977374017228293,
      "loop_score": 0.053693029284456587,
      "move_peak": 0.026702880859375,
      "move_rms": 0.009040450385000292,
      "move_score": 0.04478378162937559,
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
    "speed_gain_hz": 29.900000000000002,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 180.0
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

**[    33.9s | speed | stall]** 29.9 Hz stable but no 15.0% improvement (peak 31.7 µm, RMS 10.99 µm, score 53.7, torque 43 %, strongest at 25.5 Hz, lag -1.5 µm, overshoot 31.7 µm, rest noise 0.23 %, stable); reverting to 26.0 Hz (stall 1/2)
```json
{
  "why": "improvement < 15.0 %"
}
```

**[    34.7s | speed | write]** SDO write speed_gain_hz=26, torque_filter_hz=150
```json
{
  "before": {
    "speed_gain_hz": 29.900000000000002,
    "torque_filter_hz": 180.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 26.0,
    "torque_filter_hz": 150.0
  },
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    35.4s | speed | write]** SDO write speed_gain_hz=29.9, torque_filter_hz=180
```json
{
  "before": {
    "speed_gain_hz": 26.0,
    "torque_filter_hz": 150.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 29.9,
    "torque_filter_hz": 180.0
  },
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    39.4s | measure | measurement]** speed_29.9hz: peak 30.7 µm, RMS 10.91 µm, score 52.5, torque 43 %, strongest at 25.5 Hz, lag -1.5 µm, overshoot 30.7 µm, rest noise 0.25 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/08_speed_29.9hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0021049648010350555,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0308990478515625,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0005377738910237559,
        "prominence": 151.3113989468115
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0003015053752917453,
        "prominence": 84.8334232785617
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.00028292297693013386,
        "prominence": 79.60496436894505
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.00025685007543882195,
        "prominence": 72.26893101905053
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.00023747341761204562,
        "prominence": 66.81699433781493
      }
    ],
    "rest_noise_pct": 0.25407075248082833,
    "ring_score": 0.03935238735043984,
    "rms": 0.011258911843856773,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0015023849552793051,
      "lag_per_speed": -2.853892276761814e-05,
      "legs": 4,
      "loop_peak": 0.030670166015625,
      "loop_rms": 0.01089563809989704,
      "loop_score": 0.05246144221541908,
      "move_peak": 0.0264739990234375,
      "move_rms": 0.008978089583970108,
      "move_score": 0.04443017819137772,
      "overshoot": 0.030670166015625,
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
    "speed_gain_hz": 29.900000000000002,
    "torque_ff_pct": 200.0,
    "torque_filter_hz": 180.0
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

**[    39.4s | speed | stall]** 29.9 Hz stable but no 15.0% improvement (peak 30.7 µm, RMS 10.91 µm, score 52.5, torque 43 %, strongest at 25.5 Hz, lag -1.5 µm, overshoot 30.7 µm, rest noise 0.25 %, stable); reverting to 26.0 Hz (stall 2/2)
```json
{
  "why": "improvement < 15.0 %"
}
```

**[    40.1s | speed | write]** SDO write speed_gain_hz=26, torque_filter_hz=150
```json
{
  "before": {
    "speed_gain_hz": 29.900000000000002,
    "torque_filter_hz": 180.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_gain_hz": 26.0,
    "torque_filter_hz": 150.0
  },
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    40.1s | position | start]** start 50.0 rad/s  target 52.0 rad/s  cap 62.4 rad/s  step ×1.2

**[    40.8s | position | write]** SDO write pos_gain_rad_s=60
```json
{
  "before": {
    "pos_gain_rad_s": 50.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 60.0
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    44.8s | measure | measurement]** pos_60.0rads: peak 30.6 µm, RMS 10.61 µm, score 51.8, torque 44 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 30.6 µm, rest noise 0.25 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/09_pos_60.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.003104546553470885,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0305938720703125,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0006945956156014472,
        "prominence": 196.12177741104145
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0004168234609129662,
        "prominence": 117.69172765377641
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00038673214634435936,
        "prominence": 109.19532778416335
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.0003248351929065545,
        "prominence": 91.71848190162872
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.00028995234640414057,
        "prominence": 81.86917432820542
      }
    ],
    "rest_noise_pct": 0.25056220349133657,
    "ring_score": 0.04407529939146386,
    "rms": 0.010922102141946735,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0009614510597589189,
      "lag_per_speed": -9.638534290404584e-06,
      "legs": 4,
      "loop_peak": 0.0305938720703125,
      "loop_rms": 0.010609694068185667,
      "loop_score": 0.05181326020668384,
      "move_peak": 0.02655029296875,
      "move_rms": 0.008612799719588823,
      "move_score": 0.04377589240792765,
      "overshoot": 0.0305938720703125,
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
    "pos_gain_rad_s": 60.0,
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

**[    44.8s | position | stall]** 60.0 rad/s stable but no improvement (peak 30.6 µm, RMS 10.61 µm, score 51.8, torque 44 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 30.6 µm, rest noise 0.25 %, stable); reverting to 50.0 (stall 1/2)
```json
{
  "why": "improvement < 15.0 %"
}
```

**[    45.5s | position | write]** SDO write pos_gain_rad_s=50
```json
{
  "before": {
    "pos_gain_rad_s": 60.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 50.0
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    46.2s | position | write]** SDO write pos_gain_rad_s=60
```json
{
  "before": {
    "pos_gain_rad_s": 50.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 60.0
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    50.3s | measure | measurement]** pos_60.0rads: peak 30.2 µm, RMS 10.53 µm, score 51.3, torque 43 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 30.2 µm, rest noise 0.26 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/10_pos_60.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0035004103530399274,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.03021240234375,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0007190269910421763,
        "prominence": 198.69957333942025
      },
      {
        "freq_hz": 29.021766324746757,
        "magnitude": 0.0005348657432871334,
        "prominence": 147.80751808911066
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005165470611539333,
        "prominence": 142.7452403591307
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.00038184815292968043,
        "prominence": 105.52185941949247
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.00034018822146513546,
        "prominence": 94.00934221154107
      }
    ],
    "rest_noise_pct": 0.25915054623804806,
    "ring_score": 0.04458174769397875,
    "rms": 0.010839249092440951,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0009663626871395521,
      "lag_per_speed": -9.914427451950416e-06,
      "legs": 4,
      "loop_peak": 0.03021240234375,
      "loop_rms": 0.010524166163689312,
      "loop_score": 0.05126073467112863,
      "move_peak": 0.025482177734375,
      "move_rms": 0.008502081833257857,
      "move_score": 0.04248634140089071,
      "overshoot": 0.03021240234375,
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
    "pos_gain_rad_s": 60.0,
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

**[    50.3s | position | stall]** 60.0 rad/s stable but no improvement (peak 30.2 µm, RMS 10.53 µm, score 51.3, torque 43 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 30.2 µm, rest noise 0.26 %, stable); reverting to 50.0 (stall 2/2)
```json
{
  "why": "improvement < 15.0 %"
}
```

**[    51.0s | position | write]** SDO write pos_gain_rad_s=50
```json
{
  "before": {
    "pos_gain_rad_s": 60.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "pos_gain_rad_s": 50.0
  },
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    51.0s | integral | start]** start 3.00 ms  floor 3.00 ms  step ×0.7

**[    51.0s | integral | skip]** at the floor, skipped

**[    51.0s | feedforward | start]** speed FF trim  start 101 %  lag -1.0 µm at 29.9674 mm/s  cap 100 %  overshoot limit 36.9 µm

**[    51.7s | feedforward | write]** SDO write speed_ff_pct=100
```json
{
  "before": {
    "speed_ff_pct": 101.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_pct": 100.0
  },
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    55.7s | measure | measurement]** sff_100pct: peak 31.8 µm, RMS 11.65 µm, score 55.1, torque 44 %, strongest at 25.5 Hz, lag +4.7 µm, overshoot 30.4 µm, rest noise 0.27 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/11_sff_100pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.003219959348950669,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0318145751953125,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0007309298180195734,
        "prominence": 202.87419502908486
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005118193960309689,
        "prominence": 142.05871126094166
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0004926955405177911,
        "prominence": 136.75076418115162
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.00047295225018082637,
        "prominence": 131.27088904732588
      },
      {
        "freq_hz": 45.033775331503584,
        "magnitude": 0.00035753053535430993,
        "prominence": 99.2348619117096
      }
    ],
    "rest_noise_pct": 0.26650038224837247,
    "ring_score": 0.04221440109625717,
    "rms": 0.012027017358253962,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0046752143827119095,
      "lag_per_speed": 0.0001759965590605724,
      "legs": 4,
      "loop_peak": 0.030364990234375,
      "loop_rms": 0.011202279578220205,
      "loop_score": 0.05276954939081541,
      "move_peak": 0.0318145751953125,
      "move_rms": 0.009617210393002274,
      "move_score": 0.05104899598131705,
      "overshoot": 0.030364990234375,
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
    "speed_ff_pct": 100.0,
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

**[    55.7s | feedforward | stall]** 100%: score while moving +13.1 %, overshoot limit 36.9 µm; back to 101%
```json
{
  "why": "score while moving +13.1 %, overshoot limit 36.9 \u00b5m"
}
```

**[    56.4s | feedforward | write]** SDO write speed_ff_pct=101
```json
{
  "before": {
    "speed_ff_pct": 100.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "speed_ff_pct": 101.0
  },
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    57.1s | feedforward | write]** SDO write speed_ff_filter_hz=636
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

**[    61.2s | measure | measurement]** sff_filter_636hz: peak 30.4 µm, RMS 11.21 µm, score 52.9, torque 44 %, strongest at 25.5 Hz, lag -1.3 µm, overshoot 30.4 µm, rest noise 0.27 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/12_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.003895567305583044,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0304412841796875,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0008519646979091483,
        "prominence": 233.09403915383498
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0005815511465044454,
        "prominence": 159.11000308573847
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0005032703723021595,
        "prominence": 137.6927050548687
      },
      {
        "freq_hz": 31.773830372783085,
        "magnitude": 0.0004752771283343448,
        "prominence": 130.03386857785253
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0004017123991794065,
        "prominence": 109.90686108556436
      }
    ],
    "rest_noise_pct": 0.26503875233717894,
    "ring_score": 0.043191505402419894,
    "rms": 0.01152941433740114,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.001339318926242288,
      "lag_per_speed": -2.8515496300449448e-05,
      "legs": 4,
      "loop_peak": 0.0304412841796875,
      "loop_rms": 0.011194725562046823,
      "loop_score": 0.05283073530378114,
      "move_peak": 0.02532958984375,
      "move_rms": 0.008204575030129222,
      "move_score": 0.04173873990400845,
      "overshoot": 0.0304412841796875,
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
    "speed_ff_filter_hz": 636.0,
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

**[    61.2s | feedforward | stall]** filter 636 Hz: score while moving -7.5 %, overshoot limit 36.9 µm; back to 318 Hz
```json
{
  "why": "score while moving -7.5 %, overshoot limit 36.9 \u00b5m"
}
```

**[    61.9s | feedforward | write]** SDO write speed_ff_filter_hz=318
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

**[    62.6s | feedforward | write]** SDO write speed_ff_filter_hz=159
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

**[    66.6s | measure | measurement]** sff_filter_159hz: peak 37.4 µm, RMS 13.56 µm, score 64.5, torque 44 %, strongest at 25.5 Hz, lag -0.2 µm, overshoot 37.4 µm, rest noise 0.27 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/13_sff_filter_159hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0032272094147587464,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.03753662109375,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0008910795872297163,
        "prominence": 255.77203981158797
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0005443548025464299,
        "prominence": 156.24949805144792
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0004262534767840836,
        "prominence": 122.35015008344098
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0003883714972368567,
        "prominence": 111.4766531256465
      },
      {
        "freq_hz": 44.28321240931186,
        "magnitude": 0.0003809338801536979,
        "prominence": 109.34178827186702
      }
    ],
    "rest_noise_pct": 0.2713170936614397,
    "ring_score": 0.03909550991483859,
    "rms": 0.013999165172328822,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.00022552555722740074,
      "lag_per_speed": 1.0228714726975321e-05,
      "legs": 4,
      "loop_peak": 0.037384033203125,
      "loop_rms": 0.013562848577370048,
      "loop_score": 0.0645097303578651,
      "move_peak": 0.03265380859375,
      "move_rms": 0.011117650374640095,
      "move_score": 0.05488910934303019,
      "overshoot": 0.037384033203125,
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
    "speed_ff_filter_hz": 159.0,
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

**[    66.6s | feedforward | backoff]** filter 159 Hz: score while moving +21.6 %, overshoot limit 36.9 µm; back to 318 Hz
```json
{
  "why": "score while moving +21.6 %, overshoot limit 36.9 \u00b5m"
}
```

**[    67.3s | feedforward | write]** SDO write speed_ff_filter_hz=318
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

**[    67.3s | feedforward | start]** torque FF  start 200 %  range 50 to 200 %

**[    68.0s | feedforward | write]** SDO write torque_ff_pct=173.9
```json
{
  "before": {
    "torque_ff_pct": 200.0
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 173.9
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    72.1s | measure | measurement]** ff_173.9pct: peak 29.6 µm, RMS 11.36 µm, score 52.3, torque 44 %, strongest at 25.5 Hz, lag -1.2 µm, overshoot 29.6 µm, rest noise 0.27 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/14_ff_173.9pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.003820361223221444,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0304412841796875,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0005151915738870164,
        "prominence": 147.78063757665788
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.0004550052958519566,
        "prominence": 130.51644500789956
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.0004260517670571227,
        "prominence": 122.21124134722588
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.0004094251384227219,
        "prominence": 117.44195957927344
      },
      {
        "freq_hz": 44.28321240931186,
        "magnitude": 0.00038516749572554764,
        "prominence": 110.48375201999893
      }
    ],
    "rest_noise_pct": 0.27085583838124927,
    "ring_score": 0.039983504026233165,
    "rms": 0.011751842785787468,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.001213663125754426,
      "lag_per_speed": -2.3753985578946087e-05,
      "legs": 4,
      "loop_peak": 0.02960205078125,
      "loop_rms": 0.011349116671947001,
      "loop_score": 0.052300284125144,
      "move_peak": 0.02655029296875,
      "move_rms": 0.00923132609811744,
      "move_score": 0.04501294516498488,
      "overshoot": 0.02960205078125,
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
    "torque_ff_pct": 173.9,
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

**[    72.1s | feedforward | stall]** 173.9% not improved; back to 200%
```json
{
  "why": "improvement < 15.0 %"
}
```

**[    72.8s | feedforward | write]** SDO write torque_ff_pct=200
```json
{
  "before": {
    "torque_ff_pct": 173.9
  },
  "failed": [],
  "skipped": [],
  "values": {
    "torque_ff_pct": 200.0
  },
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    77.8s | rest | standstill]** verify  following error 0.14 µm RMS  trq 0.52 % RMS  mean 14.0 %
```json
{
  "ferr_peak": 0.0003814697265625,
  "ferr_rms": 0.000137921222393514,
  "n": 1000.0,
  "torque_mean_pct": 13.974200000000002,
  "torque_peak_pct": 15.9,
  "torque_rms_pct": 0.5243227631907659
}
```

**[    77.8s | measure | measurement]** verify: peak 31.5 µm, RMS 11.67 µm, score 54.9, torque 44 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 31.5 µm, rest noise 0.27 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_050144_XYZ/Z/15_verify.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 25.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0020943940578993896,
    "ms": null,
    "n_samples": 3997,
    "peak_abs": 0.0315093994140625,
    "peaks": [
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 0.0006104408997185697,
        "prominence": 178.95249886499352
      },
      {
        "freq_hz": 32.77458093570539,
        "magnitude": 0.00047301045724789135,
        "prominence": 138.66437087162362
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 0.00046498239652786443,
        "prominence": 136.3109218685325
      },
      {
        "freq_hz": 28.271203402555027,
        "magnitude": 0.00041834028260079667,
        "prominence": 122.6376525259269
      },
      {
        "freq_hz": 29.27195396547733,
        "magnitude": 0.00036955114772717514,
        "prominence": 108.33497784092303
      }
    ],
    "rest_noise_pct": 0.27201954840762843,
    "ring_score": 0.03885915846891394,
    "rms": 0.011988032939575297,
    "scored_from_sample": 1192,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -0.0009618603620406384,
      "lag_per_speed": -1.7421356444749494e-05,
      "legs": 4,
      "loop_peak": 0.0315093994140625,
      "loop_rms": 0.011667230395947805,
      "loop_score": 0.054843860205958106,
      "move_peak": 0.0252532958984375,
      "move_rms": 0.00900541173043627,
      "move_score": 0.043264119359310044,
      "overshoot": 0.0315093994140625,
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

**[    77.8s | verify | ok]** verify: peak 31.5 µm, RMS 11.67 µm, score 54.9, torque 44 %, strongest at 25.5 Hz, lag -1.0 µm, overshoot 31.5 µm, rest noise 0.27 %, stable

**[    78.0s | finalize | preset]** backup saved  20261230_050547_one_click

**[    78.0s | finalize | result]** improved  score -4.6 %
```json
{
  "baseline_score": 0.05746855604968937,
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
  "final_score": 0.05485237003675043,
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
  "improvement_pct": 4.552378192131525,
  "measurements": 14,
  "notch_applied": false,
  "preset": "20261230_050547_one_click",
  "reason": "score -4.6 %"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-30T05:05:47
**[    78.7s | finalize | ferr-window]** 0x6065  restored

