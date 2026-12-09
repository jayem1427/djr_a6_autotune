# DJR A6 Autotune tune: axis Y

- started: 2026-12-09T02:34:52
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
    "motor_rated_torque_nm": 1.27,
    "motor_rotor_inertia_kgm2": 5.9e-05,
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
  "position": 0.0437164306640625,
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_023452_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +13.1% mean, 21.7% peak; back torque -10.8% mean, 16.3% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.17690529804500005,
  "legs": {
    "back": {
      "ferr_peak": 0.01373291015625,
      "torque_mean_pct": -10.847249190938511,
      "torque_peak_pct": 16.3
    },
    "out": {
      "ferr_peak": 0.0067138671875,
      "torque_mean_pct": 13.147195253505934,
      "torque_peak_pct": 21.700000000000003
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04921 rms=0.00793 score=0.06507 stable dom=36.9Hz tq=44% lag=+0.00429 over=0.00984
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0301671263153316,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0492095947265625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009373503538990808,
        "prominence": 239.6206737803122
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006148689190855717,
        "prominence": 157.18274822747836
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006057609541129046,
        "prominence": 154.85442275724233
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005628809129661127,
        "prominence": 143.89273238332692
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0005234866707595462,
        "prominence": 133.82213837188152
      }
    ],
    "ring_score": 0.11019544761876696,
    "rms": 0.007928000169652517,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.12973321882482136
    },
    "tracking": {
      "cruise_lag": 0.00429050195590723,
      "lag_per_speed": 8.635846643264892e-05,
      "legs": 6,
      "loop_peak": 0.04521231369175641,
      "loop_rms": 0.007661385258680308,
      "loop_score": 0.06053508420911703,
      "move_peak": 0.0492095947265625,
      "move_rms": 0.0123423830343592,
      "move_score": 0.0738943607952809,
      "overshoot": 0.0098419189453125,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04921 rms=0.00793 score=0.06507 stable dom=36.9Hz tq=44% lag=+0.00429 over=0.00984

**[    11.8s | measure | measurement]** baseline_1: peak=0.04921 rms=0.00798 score=0.06516 stable dom=36.9Hz tq=45% lag=+0.00431 over=0.00969
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029579917514102452,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0492095947265625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009617425837829918,
        "prominence": 247.473794052532
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006354809780317675,
        "prominence": 163.52077087315558
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005985477509195673,
        "prominence": 154.01718228907936
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005470909638384323,
        "prominence": 140.77641855099876
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0005062586165519239,
        "prominence": 130.26951569211178
      }
    ],
    "ring_score": 0.11049828566453657,
    "rms": 0.007976300483550185,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.1339821869902744
    },
    "tracking": {
      "cruise_lag": 0.004313868335169605,
      "lag_per_speed": 8.760116426638052e-05,
      "legs": 6,
      "loop_peak": 0.04515479284072736,
      "loop_rms": 0.007703539839700415,
      "loop_score": 0.06056187252012819,
      "move_peak": 0.0492095947265625,
      "move_rms": 0.012420835534720035,
      "move_score": 0.07405126579600257,
      "overshoot": 0.0096893310546875,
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.04929 rms=0.00798 score=0.06524 stable dom=36.9Hz tq=45% lag=+0.00432 over=0.00992
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029227795199387292,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.049285888671875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009723002099707044,
        "prominence": 240.87960135537733
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006394648412325953,
        "prominence": 158.42230049660103
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005805826658362233,
        "prominence": 143.83471243381246
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005359130395178847,
        "prominence": 132.76816974471924
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0005194047370175489,
        "prominence": 128.67836982021376
      }
    ],
    "ring_score": 0.11031737005158092,
    "rms": 0.0079788645584713,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.13639569942092128
    },
    "tracking": {
      "cruise_lag": 0.004318758972689637,
      "lag_per_speed": 8.776433239762056e-05,
      "legs": 6,
      "loop_peak": 0.0452235342100918,
      "loop_rms": 0.007705159904281069,
      "loop_score": 0.06063385401865394,
      "move_peak": 0.049285888671875,
      "move_rms": 0.012417746186205765,
      "move_score": 0.07412138104428653,
      "overshoot": 0.009918212890625,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.04959 rms=0.00800 score=0.06560 stable dom=36.9Hz tq=45% lag=+0.00435 over=0.00977
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029293645039197437,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.049591064453125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009861055799696482,
        "prominence": 227.20167637691694
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006542374419946095,
        "prominence": 150.73826432895393
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000580706022241531,
        "prominence": 133.7964051876758
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.000517378583873059,
        "prominence": 119.20557389107609
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005140171625778889,
        "prominence": 118.43109236619189
      }
    ],
    "ring_score": 0.11011207721977735,
    "rms": 0.008002877060629606,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.13685320098965104
    },
    "tracking": {
      "cruise_lag": 0.004354080243667646,
      "lag_per_speed": 8.822119119028783e-05,
      "legs": 6,
      "loop_peak": 0.045507563332965954,
      "loop_rms": 0.007727123788168586,
      "loop_score": 0.060961810909303124,
      "move_peak": 0.049591064453125,
      "move_rms": 0.01245696763522251,
      "move_score": 0.07450499972357003,
      "overshoot": 0.009765625,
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

**[    19.1s | baseline | noise]** baseline spread 0.7% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.06516219569366287,
    0.0652436177888176,
    0.06559681857438421
  ],
  "spread_pct": 0.6661538637053181
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00005 mm, torque rms 0.28% (about mean -3.2%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 4.721602919545227e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.1508000000000003,
  "torque_peak_pct": 4.0,
  "torque_rms_pct": 0.2763681602500549
}
```

**[    20.1s | inertia | fit]** C00.06 measured -49 % (drive 100 %), 682 samples, residual 4.36 %
```json
{
  "condition": 4.323065483313656,
  "coulomb": 1.9058736263312184,
  "offset": 0.39737719846196073,
  "torque_per_accel": 0.0014902142525525409,
  "viscous": 0.3399868954502644
}
```

**[    20.7s | inertia | write]** SDO write inertia_ratio_pct=0
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "inertia_ratio_pct"
  ]
}
```

**[    24.3s | measure | measurement]** inertia_0pct: peak=0.07790 rms=0.01391 score=0.10572 UNSTABLE dom=36.9Hz tq=37% lag=+0.00604 over=0.00710 [resonance peak 36.9 Hz (mag 0.002275, x640.9 floor, amp floor 0.001391)]
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/06_inertia_0pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02330236377488382,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0778961181640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0022753481992242985,
        "prominence": 640.8614444983165
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0016503709493566495,
        "prominence": 464.83395856657575
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0013932331713645935,
        "prominence": 392.41001576289597
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0012932769601768992,
        "prominence": 364.256926090659
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0010230931931224539,
        "prominence": 288.15852528609724
      }
    ],
    "ring_score": 0.11849450723241303,
    "rms": 0.013912310752677669,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.49099501846076155
    },
    "tracking": {
      "cruise_lag": 0.006038850528901798,
      "lag_per_speed": 0.00011405433924162809,
      "legs": 6,
      "loop_peak": 0.07256621590878604,
      "loop_rms": 0.013649269968791995,
      "loop_score": 0.09986475584637003,
      "move_peak": 0.0778961181640625,
      "move_rms": 0.022169022921357303,
      "move_score": 0.12223416400677711,
      "overshoot": 0.0070953369140625,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 0.0,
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

**[    24.3s | inertia | revert]** unstable at C00.06 0 %: back to 100 %

**[    24.9s | inertia | write]** SDO write inertia_ratio_pct=100
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "inertia_ratio_pct"
  ]
}
```

**[    24.9s | speed_ff | start]** speed FF first pass from 100% (lag +0.00432 mm at 46.9165 mm/s, limit 100%, may end a move 0.01400 mm past the target)

**[    24.9s | speed_ff | done]** speed FF settled at 100%

**[    24.9s | speed | start]** speed ladder from 37.5 Hz, cap 120.0 Hz

**[    25.5s | speed | write]** SDO write speed_gain_hz=43.125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    29.1s | measure | measurement]** speed_43.1hz: peak=0.04471 rms=0.00719 score=0.05909 stable dom=36.9Hz tq=46% lag=+0.00386 over=0.00938
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/07_speed_43.1hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03026198346783992,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.044708251953125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008693434101823294,
        "prominence": 204.97697024013317
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.000585253771380618,
        "prominence": 137.9932756999336
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0004886202387444784,
        "prominence": 115.20866778624088
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0004664348710347908,
        "prominence": 109.97772060986405
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.000450849725616232,
        "prominence": 106.30299799595701
      }
    ],
    "ring_score": 0.11081950321948428,
    "rms": 0.007189933477173688,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.10700943177442515
    },
    "tracking": {
      "cruise_lag": 0.0038566480674634973,
      "lag_per_speed": 7.889817410396642e-05,
      "legs": 6,
      "loop_peak": 0.04105628604804982,
      "loop_rms": 0.006944485457643805,
      "loop_score": 0.05494525696333743,
      "move_peak": 0.044708251953125,
      "move_rms": 0.011173841919836839,
      "move_score": 0.06705593579279867,
      "overshoot": 0.0093841552734375,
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

**[    29.1s | speed | accept]** 43.1 Hz accepted (speed_43.1hz: peak=0.04471 rms=0.00719 score=0.05909 stable dom=36.9Hz tq=46% lag=+0.00386 over=0.00938)

**[    29.7s | speed | write]** SDO write speed_gain_hz=49.565
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    33.4s | measure | measurement]** speed_49.6hz: peak=0.04059 rms=0.00648 score=0.05356 stable dom=36.9Hz tq=47% lag=+0.00345 over=0.00854
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/08_speed_49.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03226409191356929,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04058837890625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0007504583218933541,
        "prominence": 183.37160192177626
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005142262545775492,
        "prominence": 125.64920569369114
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0004351367118475131,
        "prominence": 106.32398039793055
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0004262155927911583,
        "prominence": 104.14413930006458
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000418395888910167,
        "prominence": 102.23342476019027
      }
    ],
    "ring_score": 0.11090053912148909,
    "rms": 0.006484243768454046,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.08990230534648537
    },
    "tracking": {
      "cruise_lag": 0.003453224812477742,
      "lag_per_speed": 7.121745599930749e-05,
      "legs": 6,
      "loop_peak": 0.03730670631608161,
      "loop_rms": 0.006262486583799162,
      "loop_score": 0.04983167948367993,
      "move_peak": 0.04058837890625,
      "move_rms": 0.010076338276330499,
      "move_score": 0.060741055458910995,
      "overshoot": 0.008544921875,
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

**[    33.4s | speed | accept]** 49.6 Hz accepted (speed_49.6hz: peak=0.04059 rms=0.00648 score=0.05356 stable dom=36.9Hz tq=47% lag=+0.00345 over=0.00854)

**[    34.0s | speed | write]** SDO write speed_gain_hz=57.04
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.6s | measure | measurement]** speed_57.0hz: peak=0.03662 rms=0.00592 score=0.04846 stable dom=36.9Hz tq=47% lag=+0.00310 over=0.00801
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/09_speed_57.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0321487968633551,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.03662109375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.000664179222873401,
        "prominence": 160.67102780412938
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00043466562332572013,
        "prominence": 105.14958921588826
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.000381442369642172,
        "prominence": 92.27439743343531
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0003733001285976588,
        "prominence": 90.30471486554164
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 0.0003641842266362085,
        "prominence": 88.09949481789934
      }
    ],
    "ring_score": 0.11014024384046553,
    "rms": 0.005917537386928364,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.07521865735825581
    },
    "tracking": {
      "cruise_lag": 0.003096316954349181,
      "lag_per_speed": 6.474538017467805e-05,
      "legs": 6,
      "loop_peak": 0.033637651889041935,
      "loop_rms": 0.005716728856115028,
      "loop_score": 0.04507110960127199,
      "move_peak": 0.03662109375,
      "move_rms": 0.009189739238510089,
      "move_score": 0.05500057222702018,
      "overshoot": 0.0080108642578125,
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

**[    37.6s | speed | accept]** 57.0 Hz accepted (speed_57.0hz: peak=0.03662 rms=0.00592 score=0.04846 stable dom=36.9Hz tq=47% lag=+0.00310 over=0.00801)

**[    38.2s | speed | write]** SDO write speed_gain_hz=65.55
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    41.8s | measure | measurement]** speed_65.5hz: peak=0.03288 rms=0.00544 score=0.04377 stable dom=36.9Hz tq=47% lag=+0.00279 over=0.00763
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/10_speed_65.5hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03097004263585831,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0328826904296875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0005662481421092774,
        "prominence": 136.24990351048308
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003763973293160726,
        "prominence": 90.56824382661085
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00033597863214542435,
        "prominence": 80.84274862408975
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00032826352781900364,
        "prominence": 78.98635009157982
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 0.00031254238703250367,
        "prominence": 75.20354930877043
      }
    ],
    "ring_score": 0.10880932421168273,
    "rms": 0.005443240735132788,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.06243109191294485
    },
    "tracking": {
      "cruise_lag": 0.002793097428107194,
      "lag_per_speed": 5.9135516590593384e-05,
      "legs": 6,
      "loop_peak": 0.030157748894248694,
      "loop_rms": 0.005261171080871981,
      "loop_score": 0.040680091055992657,
      "move_peak": 0.0328826904296875,
      "move_rms": 0.008452884585857835,
      "move_score": 0.04978845960140317,
      "overshoot": 0.00762939453125,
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

**[    41.8s | speed | accept]** 65.5 Hz accepted (speed_65.5hz: peak=0.03288 rms=0.00544 score=0.04377 stable dom=36.9Hz tq=47% lag=+0.00279 over=0.00763)

**[    42.4s | speed | write]** SDO write speed_gain_hz=75.325
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    46.0s | measure | measurement]** speed_75.3hz: peak=0.02960 rms=0.00505 score=0.03970 stable dom=36.9Hz tq=48% lag=+0.00252 over=0.00748
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/11_speed_75.3hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029024406907312665,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.02960205078125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004915030964005889,
        "prominence": 119.79602597364348
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003142925597247501,
        "prominence": 76.6037893226667
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002963192527357682,
        "prominence": 72.2230829412577
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00027126826524196773,
        "prominence": 66.11730503171869
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00025953444261282217,
        "prominence": 63.25737326171497
      }
    ],
    "ring_score": 0.10587519846809934,
    "rms": 0.005047677184118214,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.049940129865226016
    },
    "tracking": {
      "cruise_lag": 0.00252346027950276,
      "lag_per_speed": 5.423331796651652e-05,
      "legs": 6,
      "loop_peak": 0.027103000646036872,
      "loop_rms": 0.004882604826410398,
      "loop_score": 0.036868210298857666,
      "move_peak": 0.02960205078125,
      "move_rms": 0.007836778750452173,
      "move_score": 0.04527560828215435,
      "overshoot": 0.007476806640625,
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

**[    46.0s | speed | accept]** 75.3 Hz accepted (speed_75.3hz: peak=0.02960 rms=0.00505 score=0.03970 stable dom=36.9Hz tq=48% lag=+0.00252 over=0.00748)

**[    46.6s | speed | write]** SDO write speed_gain_hz=86.595
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    50.4s | measure | measurement]** speed_86.6hz: peak=0.02632 rms=0.00472 score=0.03575 stable dom=36.9Hz tq=48% lag=+0.00228 over=0.00710
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023452_Y/Y/12_speed_86.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.026866288725739037,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0263214111328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004061621910679168,
        "prominence": 88.77057705383282
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002703328054951225,
        "prominence": 59.08378393687263
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002473704489535915,
        "prominence": 54.06514437480982
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00023112429759417183,
        "prominence": 50.51439479054229
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00022736835403682173,
        "prominence": 49.693497906735985
      }
    ],
    "ring_score": 0.10365465956235102,
    "rms": 0.004716129713868661,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.038038835439254605
    },
    "tracking": {
      "cruise_lag": 0.00228305827518474,
      "lag_per_speed": 5.0278285432993554e-05,
      "legs": 6,
      "loop_peak": 0.024016531964041816,
      "loop_rms": 0.004564321449557637,
      "loop_score": 0.03314517486315709,
      "move_peak": 0.0263214111328125,
      "move_rms": 0.007313499824992683,
      "move_score": 0.040948410782797866,
      "overshoot": 0.0070953369140625,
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

**[    50.4s | speed | accept]** 86.6 Hz accepted (speed_86.6hz: peak=0.02632 rms=0.00472 score=0.03575 stable dom=36.9Hz tq=48% lag=+0.00228 over=0.00710)

**[    50.4s | position | start]** position ladder from 90.0 rad/s toward ~173.2 (cap 207.8)

**[    50.7s | error | exception]** TuneIOError: parameters were written (pos_gain_rad_s) but axis Y could not be re-enabled: stopped while enabling slave 1: user stop
```json
{
  "traceback": "Traceback (most recent call last):\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/io.py\", line 200, in write_profile_params\n    self.bus.enable(self.slave)\n    ~~~~~~~~~~~~~~~^^^^^^^^^^^^\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/bus/rt.py\", line 868, in enable\n    self._check(self._lib.rd_enable(h, int(slave), int(timeout * 1000)))\n    ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/bus/rt.py\", line 539, in _check\n    raise self._error(rc)\ndjr_a6_autotune.bus.rt.StopLatched: stopped while enabling slave 1: user stop\n\nThe above exception was the direct cause of the following exception:\n\nTraceback (most recent call last):\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/tuner.py\", line 469, in steps\n    ref = yield from self._phase_position(ref)\n          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/tuner.py\", line 1006, in _phase_position\n    self._write_values(\"position\", {key: cand})\n    ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/tuner.py\", line 2068, in _write_values\n    result = self.io.write_params({k: float(updates[k]) for k in keys})\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/io.py\", line 157, in write_params\n    result = self.write_profile_params(by_key)\n  File \"~/.local/lib/djr_a6_autotune/venv/lib/python3.13/site-packages/djr_a6_autotune/engine/io.py\", line 202, in write_profile_params\n    raise TuneIOError(\n    ...<2 lines>...\n    ) from exc\ndjr_a6_autotune.engine.io.TuneIOError: parameters were written (pos_gain_rad_s) but axis Y could not be re-enabled: stopped while enabling slave 1: user stop\n"
}
```

**[    50.7s | error | revert]** restoring baseline values for touched keys
```json
{
  "values": {
    "inertia_ratio_pct": 100.0,
    "speed_gain_hz": 37.5
  }
}
```

**[    50.7s | error | write]** SDO write inertia_ratio_pct=100, speed_gain_hz=37.5
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "inertia_ratio_pct",
    "speed_gain_hz"
  ]
}
```

**[    50.7s | error | revert-ok]** baseline restored

**[    50.7s | finalize | result]** campaign status: failed
```json
{
  "baseline_score": 0.0652436177888176,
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
  "final_score": null,
  "final_values": {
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
  "improvement_pct": null,
  "measurements": 11,
  "notch_applied": false,
  "preset": null,
  "reason": "TuneIOError: parameters were written (pos_gain_rad_s) but axis Y could not be re-enabled: stopped while enabling slave 1: user stop"
}
```


---

**FINAL STATUS: FAILED** 2026-12-09T02:35:43
**[    50.7s | finalize | ferr-window]** 6065 restored to its value before the run

