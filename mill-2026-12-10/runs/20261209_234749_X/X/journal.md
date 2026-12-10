# DJR A6 Autotune tune: axis X

- started: 2026-12-09T23:47:49
- engine: djr_a6_autotune v3.0
- profile: conservative
- stimulus: 3x 0<->8 mm @ F2824.3 (~3.0s per measurement)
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_234750_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.8% mean, 10.6% peak; back torque -5.8% mean, 9.2% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.24064807537578134,
  "legs": {
    "back": {
      "ferr_peak": 0.056610107421875,
      "torque_mean_pct": -5.782308522114348,
      "torque_peak_pct": 9.200000000000001
    },
    "out": {
      "ferr_peak": 0.0411224365234375,
      "torque_mean_pct": 6.804962243797196,
      "torque_peak_pct": 10.600000000000001
    }
  }
}
```

**[     7.6s | measure | measurement]** warmup_1: peak=0.06187 rms=0.01244 score=0.08676 stable dom=46.1Hz tq=17% lag=+0.00786 over=0.01808
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234749_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007773017794018863,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0618743896484375,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015422728171783992,
        "prominence": 46.737095689866564
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013567155945841912,
        "prominence": 41.11396236887761
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00012317793933857419,
        "prominence": 37.327890848001594
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00011932524230666139,
        "prominence": 36.16036803466432
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011418515906954716,
        "prominence": 34.602715202875494
      }
    ],
    "ring_score": 0.027329774785683342,
    "rms": 0.01244275424066389,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007859580537192842,
      "lag_per_speed": 0.00021406223655327138,
      "legs": 6,
      "loop_peak": 0.056070687247457736,
      "loop_rms": 0.011370326294015035,
      "loop_score": 0.0788113398354878,
      "move_peak": 0.0618743896484375,
      "move_rms": 0.01579362719187221,
      "move_score": 0.09346164403218192,
      "overshoot": 0.0180816650390625,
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

**[     7.6s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.06187 rms=0.01244 score=0.08676 stable dom=46.1Hz tq=17% lag=+0.00786 over=0.01808

**[    11.2s | measure | measurement]** baseline_1: peak=0.02617 rms=0.01099 score=0.04814 stable dom=46.1Hz tq=15% lag=+0.00720 over=0.01785
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234749_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007982995980875534,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0261688232421875,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015831502556549112,
        "prominence": 46.9717875655952
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.0001354290954470649,
        "prominence": 40.18157265122451
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011955707625593331,
        "prominence": 35.47237268097613
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011821081392127687,
        "prominence": 35.07293903173679
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00011681798330426995,
        "prominence": 34.65968865563877
      }
    ],
    "ring_score": 0.025421170247732845,
    "rms": 0.010987210434733628,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007204126428674768,
      "lag_per_speed": 0.00018621933537395986,
      "legs": 6,
      "loop_peak": 0.02165599656768489,
      "loop_rms": 0.010069374196525682,
      "loop_score": 0.04179474496073625,
      "move_peak": 0.0261688232421875,
      "move_rms": 0.012717668036203082,
      "move_score": 0.05160415931459367,
      "overshoot": 0.017852783203125,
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

**[    14.8s | measure | measurement]** baseline_2: peak=0.02563 rms=0.01099 score=0.04761 stable dom=46.1Hz tq=16% lag=+0.00724 over=0.01793
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234749_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007795204658188767,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.025634765625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.00015488012751248232,
        "prominence": 47.13207738087078
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013453330818333982,
        "prominence": 40.940270346114474
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00012099316843500848,
        "prominence": 36.81982620253173
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00012020355594777457,
        "prominence": 36.579536647977925
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00011238309864978281,
        "prominence": 34.19966774909007
      }
    ],
    "ring_score": 0.02533742199663387,
    "rms": 0.010987827288548382,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007236948040475873,
      "lag_per_speed": 0.00018652934135448683,
      "legs": 6,
      "loop_peak": 0.021126777958442897,
      "loop_rms": 0.01006684913550321,
      "loop_score": 0.04126047622944932,
      "move_peak": 0.025634765625,
      "move_rms": 0.01273209157809017,
      "move_score": 0.05109894878118034,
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

**[    18.5s | measure | measurement]** baseline_3: peak=0.02541 rms=0.01096 score=0.04732 stable dom=46.1Hz tq=15% lag=+0.00727 over=0.01801
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234749_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 46.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007631221054514262,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0254058837890625,
    "peaks": [
      {
        "freq_hz": 46.09830602610381,
        "magnitude": 0.0001512432787127955,
        "prominence": 46.24476335766392
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 0.00013580245262898578,
        "prominence": 41.523513234221475
      },
      {
        "freq_hz": 68.86975840044425,
        "magnitude": 0.00011892712606942716,
        "prominence": 36.363644379407596
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00011412590880914285,
        "prominence": 34.895604556942445
      },
      {
        "freq_hz": 43.87670091641207,
        "magnitude": 0.00010786342262069021,
        "prominence": 32.98076117163352
      }
    ],
    "ring_score": 0.02534438901205805,
    "rms": 0.01095830791179938,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.007271725907284989,
      "lag_per_speed": 0.00018648733522746348,
      "legs": 6,
      "loop_peak": 0.020810707676563338,
      "loop_rms": 0.010035055949125647,
      "loop_score": 0.04088081957481463,
      "move_peak": 0.0254058837890625,
      "move_rms": 0.01272379280819158,
      "move_score": 0.05085346940544566,
      "overshoot": 0.01800537109375,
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

**[    18.5s | baseline | noise]** baseline spread 1.7% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.04814324411165476,
    0.04761042020209676,
    0.04732249961266126
  ],
  "spread_pct": 1.723875772382601
}
```

**[    18.5s | finalize | result]** campaign status: dry_run
```json
{
  "baseline_score": 0.04761042020209676,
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
  "final_score": 0.04761042020209676,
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
  "improvement_pct": null,
  "measurements": 4,
  "notch_applied": false,
  "preset": null,
  "reason": "dry run: measured the baseline only, wrote nothing"
}
```


---

**FINAL STATUS: DRY_RUN** 2026-12-09T23:48:08
