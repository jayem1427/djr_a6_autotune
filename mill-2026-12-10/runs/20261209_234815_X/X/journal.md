# DJR A6 Autotune tune: axis X

- started: 2026-12-09T23:48:15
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
  "position": 0.0013122558593750555,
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
    "torque_filter_hz": 320.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_234815_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.9% mean, 9.8% peak; back torque -5.8% mean, 9.2% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.24064807537578134,
  "legs": {
    "back": {
      "ferr_peak": 0.056304931640625,
      "torque_mean_pct": -5.757982740021575,
      "torque_peak_pct": 9.200000000000001
    },
    "out": {
      "ferr_peak": 0.025787353515625,
      "torque_mean_pct": 6.883495145631068,
      "torque_peak_pct": 9.8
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04082 rms=0.01156 score=0.06393 stable dom=46.1Hz tq=16% lag=+0.00765 over=0.01862
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.000794201449338649,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0408172607421875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015660060173975098,
        "prominence": 45.65333944475932
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001443157112671547,
        "prominence": 42.07195936986549
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012079346041549069,
        "prominence": 35.214582765269675
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.000119015179726204,
        "prominence": 34.696165523993784
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011706535741922875,
        "prominence": 34.12773923029897
      }
    ],
    "ring_score": 0.02587614260492663,
    "rms": 0.011558042801624908,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007647544230491008,
      "lag_per_speed": 0.00019815432598338295,
      "legs": 6,
      "loop_peak": 0.03549883891453212,
      "loop_rms": 0.010569066175403544,
      "loop_score": 0.05663697126533921,
      "move_peak": 0.0408172607421875,
      "move_rms": 0.013863726412040972,
      "move_score": 0.06854471356626944,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04082 rms=0.01156 score=0.06393 stable dom=46.1Hz tq=16% lag=+0.00765 over=0.01862

**[    11.8s | measure | measurement]** baseline_1: peak=0.02602 rms=0.01103 score=0.04807 stable dom=46.1Hz tq=15% lag=+0.00738 over=0.01846
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007967446937251169,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0260162353515625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001577731252854387,
        "prominence": 47.44886815386154
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00014460618502380273,
        "prominence": 43.48902764658982
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011882377505849865,
        "prominence": 35.73519651141216
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011805748078915197,
        "prominence": 35.504740306101475
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.00011508669107934935,
        "prominence": 34.611301648546515
      }
    ],
    "ring_score": 0.025212517092488174,
    "rms": 0.011026471670086092,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007379102571058138,
      "lag_per_speed": 0.0001874126115092533,
      "legs": 6,
      "loop_peak": 0.021487262338836174,
      "loop_rms": 0.010099906074792596,
      "loop_score": 0.04168707448842136,
      "move_peak": 0.0260162353515625,
      "move_rms": 0.012708984355441865,
      "move_score": 0.051434204062446226,
      "overshoot": 0.018463134765625,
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

**[    15.5s | measure | measurement]** baseline_2: peak=0.02563 rms=0.01100 score=0.04764 stable dom=46.1Hz tq=16% lag=+0.00724 over=0.01793
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007770199749241486,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.025634765625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015262132090317494,
        "prominence": 45.69187659909091
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001402023637137705,
        "prominence": 41.973880607248745
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0001226373687970944,
        "prominence": 36.715260281812114
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00011589611397885652,
        "prominence": 34.69705875233272
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011372250270514953,
        "prominence": 34.04632150602347
      }
    ],
    "ring_score": 0.025340152858559836,
    "rms": 0.011004390979332661,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007242273401331018,
      "lag_per_speed": 0.00018593918402969031,
      "legs": 6,
      "loop_peak": 0.021002149906341125,
      "loop_rms": 0.010090997514503883,
      "loop_score": 0.04118414493534889,
      "move_peak": 0.025634765625,
      "move_rms": 0.012711554277812957,
      "move_score": 0.05105787418062591,
      "overshoot": 0.0179290771484375,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.02602 rms=0.01100 score=0.04802 stable dom=46.1Hz tq=16% lag=+0.00723 over=0.01793
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007845148879337901,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0260162353515625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001587978823066863,
        "prominence": 49.32036228923652
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00014480090134260827,
        "prominence": 44.973099201869715
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.00011896342812608716,
        "prominence": 36.948347730586335
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011757049755684098,
        "prominence": 36.515723319473004
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011394540095737376,
        "prominence": 35.389819906769404
      }
    ],
    "ring_score": 0.02544132910792903,
    "rms": 0.011000553627665619,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007233904977130075,
      "lag_per_speed": 0.0001864307121025318,
      "legs": 6,
      "loop_peak": 0.021358003096691155,
      "loop_rms": 0.010081755003399995,
      "loop_score": 0.04152151310349114,
      "move_peak": 0.0260162353515625,
      "move_rms": 0.012717591591787137,
      "move_score": 0.051451418535136774,
      "overshoot": 0.0179290771484375,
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

**[    19.1s | baseline | noise]** baseline spread 0.9% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.04806917869173469,
    0.04764354758366532,
    0.048017342606893734
  ],
  "spread_pct": 0.8864112109533147
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00036 mm, torque rms 0.52% (about mean 1.6%)
```json
{
  "ferr_peak": 0.0006866455078125,
  "ferr_rms": 0.00035546756576508505,
  "n": 1000.0,
  "torque_mean_pct": 1.6057000000000003,
  "torque_peak_pct": 3.3000000000000003,
  "torque_rms_pct": 0.515827015577897
}
```

**[    20.2s | speed_ff | start]** speed FF first pass from 100% (lag +0.00723 mm at 46.9165 mm/s, limit 100%, may end a move 0.02274 mm past the target)

**[    20.2s | speed_ff | done]** speed FF settled at 100%

**[    20.2s | speed | cap]** speed gain capped at 80.0 Hz (0.25 x torque filter 320 Hz)

**[    20.2s | speed | start]** speed ladder from 40.0 Hz, cap 80.0 Hz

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

**[    24.4s | measure | measurement]** speed_46.0hz: peak=0.03288 rms=0.01009 score=0.05306 stable dom=46.1Hz tq=16% lag=+0.00648 over=0.01633
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/06_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008721865030634245,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0328826904296875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001463772225250101,
        "prominence": 45.92505323260571
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012604209085417456,
        "prominence": 39.54501685559628
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001105278351983133,
        "prominence": 34.67750396958052
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00010895204403945521,
        "prominence": 34.183108109311604
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 0.00010145984026012823,
        "prominence": 31.832470138049846
      }
    ],
    "ring_score": 0.02745546428485361,
    "rms": 0.010090980565437661,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006475204076522436,
      "lag_per_speed": 0.0001729293921419623,
      "legs": 6,
      "loop_peak": 0.028822739698063406,
      "loop_rms": 0.009228299475828925,
      "loop_score": 0.04727933864972125,
      "move_peak": 0.0328826904296875,
      "move_rms": 0.012237178997753582,
      "move_score": 0.057357048425194665,
      "overshoot": 0.016326904296875,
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

**[    24.4s | speed | stall]** 46.0 Hz stable but no 4.0% improvement (speed_46.0hz: peak=0.03288 rms=0.01009 score=0.05306 stable dom=46.1Hz tq=16% lag=+0.00648 over=0.01633) - reverting to 40.0 Hz (stall 1/2)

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

**[    29.2s | measure | measurement]** speed_46.0hz: peak=0.03387 rms=0.01013 score=0.05413 stable dom=46.1Hz tq=16% lag=+0.00647 over=0.01640
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/07_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009185504234456622,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.03387451171875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001490380460214293,
        "prominence": 44.545377323608825
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013639435409053345,
        "prominence": 40.76635550427926
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.00011366770974372891,
        "prominence": 33.97368091713185
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00010884696938651443,
        "prominence": 32.53282937671115
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00010226335138364338,
        "prominence": 30.565078484095263
      }
    ],
    "ring_score": 0.02769866733403422,
    "rms": 0.01012852751315184,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006473247821514423,
      "lag_per_speed": 0.00017390987241050154,
      "legs": 6,
      "loop_peak": 0.029792406903773334,
      "loop_rms": 0.009259112549115156,
      "loop_score": 0.048310632002003646,
      "move_peak": 0.03387451171875,
      "move_rms": 0.012309164055363116,
      "move_score": 0.05849283982947623,
      "overshoot": 0.0164031982421875,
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

**[    29.2s | speed | stall]** 46.0 Hz stable but no 4.0% improvement (speed_46.0hz: peak=0.03387 rms=0.01013 score=0.05413 stable dom=46.1Hz tq=16% lag=+0.00647 over=0.01640) - reverting to 40.0 Hz (stall 2/2)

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

**[    29.9s | position | start]** position ladder from 64.0 rad/s toward ~80.0 (cap 96.0)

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

**[    34.1s | measure | measurement]** pos_76.8rads: peak=0.03410 rms=0.00970 score=0.05351 stable dom=46.1Hz tq=15% lag=+0.00569 over=0.01610
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/08_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0011302044847900667,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0341033935546875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.000161036933942561,
        "prominence": 48.99675388152798
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00014181578774580413,
        "prominence": 43.14856895607928
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.000124125979105329,
        "prominence": 37.76630552775396
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012165959837714573,
        "prominence": 37.01588979045457
      },
      {
        "freq_hz": 66.92585392946397,
        "magnitude": 0.00010818832043807443,
        "prominence": 32.91714751133392
      }
    ],
    "ring_score": 0.029297639590620695,
    "rms": 0.00970082595799026,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005685311776620371,
      "lag_per_speed": 0.0001592243408855926,
      "legs": 6,
      "loop_peak": 0.03058000985385088,
      "loop_rms": 0.00894296728013701,
      "loop_score": 0.0484659444141249,
      "move_peak": 0.0341033935546875,
      "move_rms": 0.01179746118103458,
      "move_score": 0.05769831591675666,
      "overshoot": 0.0160980224609375,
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

**[    34.1s | position | stall]** 76.8 rad/s stable but no improvement (pos_76.8rads: peak=0.03410 rms=0.00970 score=0.05351 stable dom=46.1Hz tq=15% lag=+0.00569 over=0.01610) - reverting to 64.0 (stall 1/2)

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

**[    38.9s | measure | measurement]** pos_76.8rads: peak=0.03319 rms=0.00969 score=0.05257 stable dom=46.1Hz tq=15% lag=+0.00576 over=0.01656
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/09_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.001117114887217263,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0331878662109375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00014532148200443857,
        "prominence": 45.38772182774888
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012936380571113075,
        "prominence": 40.403719719954545
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012424119409320828,
        "prominence": 38.803793350233384
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011963187709861613,
        "prominence": 37.36418239471014
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00011609434922277306,
        "prominence": 36.25931937671691
      }
    ],
    "ring_score": 0.02879607472781418,
    "rms": 0.009690457063449582,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00576377933860844,
      "lag_per_speed": 0.00015920950038186,
      "legs": 6,
      "loop_peak": 0.02959050616692936,
      "loop_rms": 0.0089318660612505,
      "loop_score": 0.04745423828943036,
      "move_peak": 0.0331878662109375,
      "move_rms": 0.011734186032232474,
      "move_score": 0.05665623827540245,
      "overshoot": 0.0165557861328125,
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

**[    38.9s | position | stall]** 76.8 rad/s stable but no improvement (pos_76.8rads: peak=0.03319 rms=0.00969 score=0.05257 stable dom=46.1Hz tq=15% lag=+0.00576 over=0.01656) - reverting to 64.0 (stall 2/2)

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

**[    43.7s | measure | measurement]** integral_13.93ms: peak=0.03220 rms=0.00924 score=0.05068 stable dom=46.1Hz tq=16% lag=+0.00506 over=0.01732
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/10_integral_13.93ms.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0013887052293360379,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.032196044921875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015494609730788806,
        "prominence": 49.176206300243784
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00014007743154735824,
        "prominence": 44.45724539994906
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00013391553712559156,
        "prominence": 42.50160665492793
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00013320313361737149,
        "prominence": 42.275506724062076
      },
      {
        "freq_hz": 44.154401555123535,
        "magnitude": 0.00012201006179259503,
        "prominence": 38.723091924643754
      }
    ],
    "ring_score": 0.030950617760206665,
    "rms": 0.009240270211722735,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.005060940386562945,
      "lag_per_speed": 0.00014246521406497317,
      "legs": 6,
      "loop_peak": 0.029224214292814844,
      "loop_rms": 0.008606454907388282,
      "loop_score": 0.046437124107591404,
      "move_peak": 0.032196044921875,
      "move_rms": 0.011397693265778087,
      "move_score": 0.054991431453431175,
      "overshoot": 0.0173187255859375,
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

**[    43.8s | integral | stall]** 13.93 ms: rms +16.0% / peak +23.8% - not worth it, reverting to 19.90 ms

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

**[    44.4s | feedforward | start]** speed FF trim from 100% (lag +0.00723 mm at 46.9165 mm/s, limit 100%, may end a move 0.02093 mm past the target)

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

**[    48.6s | measure | measurement]** sff_filter_625hz: peak=0.03983 rms=0.01185 score=0.06353 stable dom=46.1Hz tq=16% lag=+0.00758 over=0.01991
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/11_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008467238779875123,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.039825439453125,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001598609383082946,
        "prominence": 52.40836252757261
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001360178329102346,
        "prominence": 44.5917055961913
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013410096191634078,
        "prominence": 43.96328397531455
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 0.0001278586386744961,
        "prominence": 41.91681819740217
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00012649028856281564,
        "prominence": 41.46822212711454
      }
    ],
    "ring_score": 0.02603765795896386,
    "rms": 0.01185067077241258,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007580814198551015,
      "lag_per_speed": 0.00019775598378368232,
      "legs": 6,
      "loop_peak": 0.03482305882241967,
      "loop_rms": 0.010892341238826835,
      "loop_score": 0.056607741300073344,
      "move_peak": 0.039825439453125,
      "move_rms": 0.014082574353490161,
      "move_score": 0.06799058816010532,
      "overshoot": 0.0199127197265625,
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

**[    48.6s | feedforward | stall]** filter 625 Hz: error while moving -32.1%, lag +0.00758, past target 0.01991 (allowed 0.02093) - back to 1250 Hz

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

**[    53.4s | measure | measurement]** ff_138pct: peak=0.03532 rms=0.01151 score=0.05834 stable dom=46.1Hz tq=16% lag=+0.00860 over=0.01991
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/12_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.000818858015217241,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0353240966796875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015046675834458825,
        "prominence": 44.31663246593386
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001326803915616959,
        "prominence": 39.078054269036826
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012766042912126758,
        "prominence": 37.59953613710649
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011942380660397507,
        "prominence": 35.17362242117765
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 0.00011513265436861461,
        "prominence": 33.909759103046426
      }
    ],
    "ring_score": 0.025748475246191286,
    "rms": 0.011510420021491765,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.008596327909377225,
      "lag_per_speed": 0.00020645158119864622,
      "legs": 6,
      "loop_peak": 0.030662543197295125,
      "loop_rms": 0.010427635911818726,
      "loop_score": 0.05151781502093258,
      "move_peak": 0.0353240966796875,
      "move_rms": 0.012496498414361155,
      "move_score": 0.06031709350840981,
      "overshoot": 0.0199127197265625,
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

**[    53.4s | feedforward | stall]** 138% no better - back to 120%

**[    54.0s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    54.6s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    58.3s | measure | measurement]** ff_104.3pct: peak=0.04318 rms=0.01162 score=0.06641 stable dom=46.1Hz tq=16% lag=+0.00617 over=0.01877
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/13_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009144997128391949,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.043182373046875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015440192233079824,
        "prominence": 47.33669251802961
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00013847420889377674,
        "prominence": 42.453558538206195
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013844502888272995,
        "prominence": 42.44461250185029
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.0001353117148349418,
        "prominence": 41.483998013354466
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00013169012947841267,
        "prominence": 40.37368882897443
      }
    ],
    "ring_score": 0.02827523157082262,
    "rms": 0.011615238271721215,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.006174701571124911,
      "lag_per_speed": 0.0001803276246783658,
      "legs": 6,
      "loop_peak": 0.03872637642152222,
      "loop_rms": 0.010806981203676189,
      "loop_score": 0.0603403388288746,
      "move_peak": 0.043182373046875,
      "move_rms": 0.01463192573917667,
      "move_score": 0.07244622452522834,
      "overshoot": 0.018768310546875,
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

**[    63.5s | rest | standstill]** verify: rest FERR rms 0.00038 mm, torque rms 0.54% (about mean 1.7%)
```json
{
  "ferr_peak": 0.0006866455078125,
  "ferr_rms": 0.0003832888145765545,
  "n": 1000.0,
  "torque_mean_pct": 1.7176,
  "torque_peak_pct": 3.4000000000000004,
  "torque_rms_pct": 0.5404537353002569
}
```

**[    63.5s | measure | measurement]** verify: peak=0.03731 rms=0.01136 score=0.06004 stable dom=68.9Hz tq=16% lag=+0.00733 over=0.01846
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234815_X/X/14_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 68.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008640471391267779,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0373077392578125,
    "peaks": [
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00013893372865933493,
        "prominence": 43.63849889849761
      },
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00013576090387905528,
        "prominence": 42.64192800088025
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00012838771853518658,
        "prominence": 40.32604154471399
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00012746072720447505,
        "prominence": 40.034877472789006
      },
      {
        "freq_hz": 71.091363510136,
        "magnitude": 0.00012315007326572127,
        "prominence": 38.680919229723656
      }
    ],
    "ring_score": 0.02612212134665014,
    "rms": 0.011363827889305693,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007334869471710292,
      "lag_per_speed": 0.00019190788481042743,
      "legs": 6,
      "loop_peak": 0.03259008509947091,
      "loop_rms": 0.01042167443355809,
      "loop_score": 0.05343343396658709,
      "move_peak": 0.0373077392578125,
      "move_rms": 0.013302852880446622,
      "move_score": 0.06391344501870574,
      "overshoot": 0.018463134765625,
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

**[    63.5s | verify | ok]** verify: peak=0.03731 rms=0.01136 score=0.06004 stable dom=68.9Hz tq=16% lag=+0.00733 over=0.01846

**[    63.5s | finalize | result]** campaign status: no_change
```json
{
  "baseline_score": 0.048017342606893734,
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
  "final_score": 0.06003539503642388,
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
  "improvement_pct": -25.02856629930359,
  "measurements": 13,
  "notch_applied": false,
  "preset": null,
  "reason": "no meaningful improvement found beyond the baseline"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-09T23:49:18
**[    64.1s | finalize | ferr-window]** 6065 restored to its value before the run

