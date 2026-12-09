# DJR A6 Autotune tune: axis X

- started: 2026-12-09T02:22:12
- engine: djr_a6_autotune v3.0
- profile: balanced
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
    "improvement_min_pct": 3.0,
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
    "margin_ratio": 0.55,
    "max_noise_threshold_pct": 15.0,
    "max_stall_steps": 2,
    "max_steps_per_phase": 8,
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
    "pos_gain_max_rad_s": 400.0,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "profile": "balanced",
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
    "speed_gain_max_hz": 200.0,
    "speed_step_ratio": 1.25,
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_022213_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.2% mean, 15.6% peak; back torque -5.3% mean, 13.8% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.05922632451125001,
  "legs": {
    "back": {
      "ferr_peak": 0.0011444091796875,
      "torque_mean_pct": -5.330097087378641,
      "torque_peak_pct": 13.8
    },
    "out": {
      "ferr_peak": 0.0012969970703125,
      "torque_mean_pct": 6.168716289104638,
      "torque_peak_pct": 15.600000000000001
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.00198 rms=0.00056 score=0.00309 stable dom=36.9Hz tq=19% lag=+0.00006 over=0.00084
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05702374114426895,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.7063186618016736e-05,
        "prominence": 9.392095332769639
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.7999317297715318e-05,
        "prominence": 7.095241432499362
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.698731243601729e-05,
        "prominence": 6.83879165023283
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.4825822619221626e-05,
        "prominence": 6.291053577158261
      },
      {
        "freq_hz": 51.09691752291025,
        "magnitude": 2.388161336549389e-05,
        "prominence": 6.051783721155559
      }
    ],
    "ring_score": 0.35930894129658675,
    "rms": 0.0005555316097254356,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.716611856748575e-05,
      "lag_per_speed": 2.1242968627198992e-06,
      "legs": 6,
      "loop_peak": 0.0020180116795306662,
      "loop_rms": 0.0005532634024559566,
      "loop_score": 0.0031245384844425794,
      "move_peak": 0.001983642578125,
      "move_rms": 0.000872216569167494,
      "move_score": 0.003728075716459988,
      "overshoot": 0.0008392333984375,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.00198 rms=0.00056 score=0.00309 stable dom=36.9Hz tq=19% lag=+0.00006 over=0.00084

**[    11.8s | measure | measurement]** baseline_1: peak=0.00191 rms=0.00056 score=0.00302 stable dom=36.9Hz tq=19% lag=+0.00005 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05619527895257422,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.8109086981469794e-05,
        "prominence": 9.732474781527113
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.812111892140027e-05,
        "prominence": 7.1817013318616505
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.6884878507276428e-05,
        "prominence": 6.865984540740015
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.6742869105323376e-05,
        "prominence": 6.82971752327198
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 2.5919377650441325e-05,
        "prominence": 6.619410469173841
      }
    ],
    "ring_score": 0.35080694562891357,
    "rms": 0.0005581195794063609,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.379701272035256e-05,
      "lag_per_speed": 2.1136216591955455e-06,
      "legs": 6,
      "loop_peak": 0.0019480431701931436,
      "loop_rms": 0.0005558846116454795,
      "loop_score": 0.0030598123934841024,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008766849101148968,
      "move_score": 0.0036607184530422937,
      "overshoot": 0.000762939453125,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.00191 rms=0.00056 score=0.00302 stable dom=36.9Hz tq=19% lag=+0.00005 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.057422081687962194,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.406554431833036e-05,
        "prominence": 9.000805147768524
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 3.227227864662379e-05,
        "prominence": 8.526988122025953
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.827026398913071e-05,
        "prominence": 7.4695749835772585
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.5619047156789642e-05,
        "prominence": 6.7690699251700295
      },
      {
        "freq_hz": 332.96306581505104,
        "magnitude": 2.4960739024986672e-05,
        "prominence": 6.595131614771105
      }
    ],
    "ring_score": 0.365627227495318,
    "rms": 0.0005558879337305011,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.3362289385238606e-05,
      "lag_per_speed": 2.085532792926078e-06,
      "legs": 6,
      "loop_peak": 0.0019544715263693935,
      "loop_rms": 0.0005537033202586854,
      "loop_score": 0.0030618781668867645,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008726187816129085,
      "move_score": 0.003652586196038317,
      "overshoot": 0.000762939453125,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.00198 rms=0.00056 score=0.00310 stable dom=36.9Hz tq=18% lag=+0.00006 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.06002244822475237,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.461253066391864e-05,
        "prominence": 8.52732082028842
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.073985172305336e-05,
        "prominence": 7.573227746788944
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.793404819924166e-05,
        "prominence": 6.8819755803826475
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 2.773441104338002e-05,
        "prominence": 6.8327919453513974
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.729105992389254e-05,
        "prominence": 6.723565686554759
      }
    ],
    "ring_score": 0.36673400395158373,
    "rms": 0.0005585856742929326,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.7057437733707266e-05,
      "lag_per_speed": 2.197066780188117e-06,
      "legs": 6,
      "loop_peak": 0.0020259437230934732,
      "loop_rms": 0.0005561723844739748,
      "loop_score": 0.0031382884920414227,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0008758298316281881,
      "move_score": 0.003735302241381376,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    19.1s | baseline | noise]** baseline spread 2.7% over 3 runs -> a step must improve the score by >= 5.4%
```json
{
  "improve_pct": 5.403476404001079,
  "scores": [
    0.003023587791625222,
    0.003019124500273502,
    0.003100813926710865
  ],
  "spread_pct": 2.7017382020005396
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00007 mm, torque rms 0.69% (about mean -2.7%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 6.742416716090607e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.6582,
  "torque_peak_pct": 4.7,
  "torque_rms_pct": 0.6929305592914777
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00005 mm at 46.9165 mm/s, limit 100%, may end a move 0.00378 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | cap]** speed gain capped at 150.0 Hz (0.25 x torque filter 600 Hz)

**[    20.1s | speed | start]** speed ladder from 150.0 Hz, cap 150.0 Hz

**[    20.1s | speed | skip]** already at/above cap - nothing to climb

**[    20.1s | position | start]** position ladder from 360.0 rad/s toward ~300.0 (cap 360.0)

**[    20.1s | position | skip]** already at/above cap - leaving it alone

**[    20.1s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    20.1s | integral | skip]** already at/below floor

**[    20.1s | feedforward | start]** speed FF trim from 100% (lag +0.00005 mm at 46.9165 mm/s, limit 100%, may end a move 0.00376 mm past the target)

**[    20.1s | feedforward | done]** speed FF settled at 100%

**[    20.7s | feedforward | write]** SDO write speed_ff_filter_hz=625
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    24.3s | measure | measurement]** sff_filter_625hz: peak=0.00237 rms=0.00067 score=0.00371 stable dom=36.9Hz tq=19% lag=+0.00006 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/06_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03761254988856589,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0023651123046875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.8988971082531194e-05,
        "prominence": 10.220593832224887
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 2.9058168265799784e-05,
        "prominence": 7.617326826207318
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.9036157236627298e-05,
        "prominence": 7.611556840933148
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 2.7236566852308055e-05,
        "prominence": 7.139811065863303
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 2.552246271768067e-05,
        "prominence": 6.6904747109982425
      }
    ],
    "ring_score": 0.28383441905131074,
    "rms": 0.0006717544511245637,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.129599025106838e-05,
      "lag_per_speed": 2.413100864455592e-06,
      "legs": 6,
      "loop_peak": 0.002411572854003231,
      "loop_rms": 0.0006693345538259859,
      "loop_score": 0.0037502419616552026,
      "move_peak": 0.0023651123046875,
      "move_rms": 0.0010579933044105642,
      "move_score": 0.004481098913508628,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 625.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    24.3s | feedforward | stall]** filter 625 Hz: error while moving -22.4%, lag +0.00006, past target 0.00099 (allowed 0.00376) - back to 1250 Hz

**[    24.9s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    24.9s | feedforward | start]** torque FF 120% (search 50-200%)

**[    25.5s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    29.1s | measure | measurement]** ff_138pct: peak=0.00198 rms=0.00056 score=0.00309 stable dom=43.0Hz tq=22% lag=+0.00006 over=0.00092
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/07_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 43.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.061908964943334754,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.787564628606758e-05,
        "prominence": 7.058771150832096
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 2.7557820772349832e-05,
        "prominence": 6.978290234113386
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 2.4902110097998633e-05,
        "prominence": 6.305801650326308
      },
      {
        "freq_hz": 330.18605942793636,
        "magnitude": 2.4277424565986468e-05,
        "prominence": 6.147616538976493
      },
      {
        "freq_hz": 324.90974729241844,
        "magnitude": 2.414974398416302e-05,
        "prominence": 6.115284804018754
      }
    ],
    "ring_score": 0.3863920177418698,
    "rms": 0.0005552507526560335,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.412169192930911e-05,
      "lag_per_speed": 2.4736389780760814e-06,
      "legs": 6,
      "loop_peak": 0.0020145524061038174,
      "loop_rms": 0.000552171374528835,
      "loop_score": 0.0031188951551614874,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0008688971512601384,
      "move_score": 0.003721436880645277,
      "overshoot": 0.00091552734375,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    29.1s | feedforward | stall]** 138% no better - back to 120%

**[    29.7s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    30.3s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    33.9s | measure | measurement]** ff_104.3pct: peak=0.00206 rms=0.00056 score=0.00317 stable dom=43.0Hz tq=20% lag=+0.00004 over=0.00084
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/08_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 43.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.049792257350400125,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0020599365234375,
    "peaks": [
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.1995474765256766e-05,
        "prominence": 8.521571821661789
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.0378983765976938e-05,
        "prominence": 8.091040809057752
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.8142800360134422e-05,
        "prominence": 7.495462914399112
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 2.563566469310052e-05,
        "prominence": 6.827720466130182
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 2.4552910343071316e-05,
        "prominence": 6.539343155692215
      }
    ],
    "ring_score": 0.32358390636764944,
    "rms": 0.0005562338584776811,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 4.064663183315527e-05,
      "lag_per_speed": 1.6818669865151991e-06,
      "legs": 6,
      "loop_peak": 0.002097938533883575,
      "loop_rms": 0.0005548149521053487,
      "loop_score": 0.0032075684380942727,
      "move_peak": 0.0020599365234375,
      "move_rms": 0.000876155001110129,
      "move_score": 0.003812246525657758,
      "overshoot": 0.0008392333984375,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    33.9s | feedforward | stall]** 104.3% no better - back to 120%

**[    34.5s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    39.1s | rest | standstill]** verify: rest FERR rms 0.00005 mm, torque rms 0.59% (about mean -3.1%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 5.400188711299557e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.1414,
  "torque_peak_pct": 5.0,
  "torque_rms_pct": 0.5934189413896392
}
```

**[    39.2s | measure | measurement]** verify: peak=0.00198 rms=0.00055 score=0.00309 stable dom=43.0Hz tq=19% lag=+0.00005 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022212_X/X/09_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 43.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05667788182613127,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.290718792969989e-05,
        "prominence": 8.777749282169905
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 2.7053543625543375e-05,
        "prominence": 7.216332907162246
      },
      {
        "freq_hz": 69.14745903915572,
        "magnitude": 2.658798029595049e-05,
        "prominence": 7.092147328289058
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 2.5493313968805122e-05,
        "prominence": 6.800153172245003
      },
      {
        "freq_hz": 356.01221882810296,
        "magnitude": 2.510936092460506e-05,
        "prominence": 6.697736534113725
      }
    ],
    "ring_score": 0.3517060794998876,
    "rms": 0.0005531595041608756,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.216680021367521e-05,
      "lag_per_speed": 1.9437528062731538e-06,
      "legs": 6,
      "loop_peak": 0.0020096343890711617,
      "loop_rms": 0.0005512529270864666,
      "loop_score": 0.0031121402432440952,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0008686690693177835,
      "move_score": 0.003720980716760567,
      "overshoot": 0.000762939453125,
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
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**[    39.2s | verify | ok]** verify: peak=0.00198 rms=0.00055 score=0.00309 stable dom=43.0Hz tq=19% lag=+0.00005 over=0.00076

**[    39.2s | finalize | result]** campaign status: no_change
```json
{
  "baseline_score": 0.003023587791625222,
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
    "torque_ff_pct": 120.0
  },
  "final_score": 0.003089961586446751,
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
    "torque_ff_pct": 120.0
  },
  "improvement_pct": -2.195199855131451,
  "measurements": 8,
  "notch_applied": false,
  "preset": null,
  "reason": "no meaningful improvement found beyond the baseline"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-09T02:22:52
**[    39.8s | finalize | ferr-window]** 6065 restored to its value before the run

