# DJR A6 Autotune tune: axis Y

- started: 2026-12-09T02:23:18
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_022318_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +12.8% mean, 17.5% peak; back torque -10.3% mean, 14.5% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.17690529804500005,
  "legs": {
    "back": {
      "ferr_peak": 0.0107574462890625,
      "torque_mean_pct": -10.346062567421791,
      "torque_peak_pct": 14.5
    },
    "out": {
      "ferr_peak": 0.0133514404296875,
      "torque_mean_pct": 12.829341963322545,
      "torque_peak_pct": 17.5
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04967 rms=0.00776 score=0.06519 stable dom=36.9Hz tq=44% lag=+0.00419 over=0.01038
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03237941982880436,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0496673583984375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008482934057308533,
        "prominence": 219.43708766990082
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006779769330129891,
        "prominence": 175.3795121860756
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006573875496426074,
        "prominence": 170.05343715921262
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0006088762572407942,
        "prominence": 157.50450461789993
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005328066887828614,
        "prominence": 137.82677937573163
      }
    ],
    "ring_score": 0.11065310459798046,
    "rms": 0.007762462273910733,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004189754822994569,
      "lag_per_speed": 8.336384222556312e-05,
      "legs": 6,
      "loop_peak": 0.04582598506932822,
      "loop_rms": 0.007508842632716772,
      "loop_score": 0.06084367033476177,
      "move_peak": 0.0496673583984375,
      "move_rms": 0.012109698664850172,
      "move_score": 0.07388675572813784,
      "overshoot": 0.0103759765625,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04967 rms=0.00776 score=0.06519 stable dom=36.9Hz tq=44% lag=+0.00419 over=0.01038

**[    11.8s | measure | measurement]** baseline_1: peak=0.04936 rms=0.00777 score=0.06490 stable dom=36.9Hz tq=44% lag=+0.00418 over=0.00999
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03225898698281019,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0493621826171875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008735981297414701,
        "prominence": 220.12247794245292
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006753774331024027,
        "prominence": 170.17636492068704
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006724067906084552,
        "prominence": 169.42784547612
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00060205815995738,
        "prominence": 151.70194340332625
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005307246846817137,
        "prominence": 133.7278878240484
      }
    ],
    "ring_score": 0.11090091034387595,
    "rms": 0.007767659582689292,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004180842994624733,
      "lag_per_speed": 8.406887664371459e-05,
      "legs": 6,
      "loop_peak": 0.0454883215771272,
      "loop_rms": 0.00750983644147686,
      "loop_score": 0.06050799446008092,
      "move_peak": 0.0493621826171875,
      "move_rms": 0.012111691405489174,
      "move_score": 0.07358556542816586,
      "overshoot": 0.0099945068359375,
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.04906 rms=0.00776 score=0.06459 stable dom=36.9Hz tq=45% lag=+0.00418 over=0.00999
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03231494699860444,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0490570068359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008951959275823213,
        "prominence": 228.2513688895083
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006687370805664449,
        "prominence": 170.51033116147394
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006656472156050646,
        "prominence": 169.72249702886847
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00058883528366174,
        "prominence": 150.13747874079172
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005203138102153398,
        "prominence": 132.66630887666307
      }
    ],
    "ring_score": 0.1109571428005665,
    "rms": 0.007764019000400248,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004183668696302973,
      "lag_per_speed": 8.42511963696629e-05,
      "legs": 6,
      "loop_peak": 0.04517474457402932,
      "loop_rms": 0.007504931444714836,
      "loop_score": 0.060184607463458994,
      "move_peak": 0.0490570068359375,
      "move_rms": 0.01209710163295075,
      "move_score": 0.07325121010183899,
      "overshoot": 0.0099945068359375,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.04921 rms=0.00777 score=0.06475 stable dom=36.9Hz tq=44% lag=+0.00417 over=0.01022
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03204415978582764,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0492095947265625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008906378274578798,
        "prominence": 222.9114198686054
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006733426845666791,
        "prominence": 168.52616096860686
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006500749028535869,
        "prominence": 162.7026330440606
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005731037403434338,
        "prominence": 143.43806713959165
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005208861996269293,
        "prominence": 130.36890952657387
      }
    ],
    "ring_score": 0.1110302794890413,
    "rms": 0.007769006897089188,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004171605123753561,
      "lag_per_speed": 8.428495548992735e-05,
      "legs": 6,
      "loop_peak": 0.04532577685756214,
      "loop_rms": 0.007509880303979151,
      "loop_score": 0.06034553746552044,
      "move_peak": 0.0492095947265625,
      "move_rms": 0.01209551434931762,
      "move_score": 0.07340062342519774,
      "overshoot": 0.010223388671875,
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

**[    19.1s | baseline | noise]** baseline spread 0.5% over 3 runs -> a step must improve the score by >= 3.0%
```json
{
  "improve_pct": 3.0,
  "scores": [
    0.06489750178256609,
    0.06458504483673799,
    0.06474760852074088
  ],
  "spread_pct": 0.4825768132084884
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00005 mm, torque rms 0.26% (about mean -3.1%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 5.307778055092189e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.1218000000000004,
  "torque_peak_pct": 3.8000000000000003,
  "torque_rms_pct": 0.2607388732045914
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00417 mm at 46.9165 mm/s, limit 100%, may end a move 0.01427 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | start]** speed ladder from 37.5 Hz, cap 200.0 Hz

**[    20.7s | speed | write]** SDO write speed_gain_hz=46.875
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    24.3s | measure | measurement]** speed_46.9hz: peak=0.04227 rms=0.00661 score=0.05549 stable dom=36.9Hz tq=46% lag=+0.00345 over=0.00931
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/06_speed_46.9hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03358975603811543,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.042266845703125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0006934232018592918,
        "prominence": 166.22046881985702
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005249168848989604,
        "prominence": 125.82782125751415
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005031905364843801,
        "prominence": 120.61979849517816
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00044676588090915265,
        "prominence": 107.09424486852518
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00042473122294376856,
        "prominence": 101.81231722683293
      }
    ],
    "ring_score": 0.11229390048440716,
    "rms": 0.006611179633295264,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0034481168132901533,
      "lag_per_speed": 7.117137835428588e-05,
      "legs": 6,
      "loop_peak": 0.03898729635286408,
      "loop_rms": 0.0063941124202456295,
      "loop_score": 0.051775521193355344,
      "move_peak": 0.042266845703125,
      "move_rms": 0.01028585685891773,
      "move_score": 0.06283855942096046,
      "overshoot": 0.009307861328125,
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
    "speed_gain_hz": 46.900000000000006,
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

**[    24.3s | speed | accept]** 46.9 Hz accepted (speed_46.9hz: peak=0.04227 rms=0.00661 score=0.05549 stable dom=36.9Hz tq=46% lag=+0.00345 over=0.00931)

**[    24.9s | speed | write]** SDO write speed_gain_hz=58.625
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    28.5s | measure | measurement]** speed_58.6hz: peak=0.03555 rms=0.00572 score=0.04700 stable dom=36.9Hz tq=46% lag=+0.00292 over=0.00862
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/07_speed_58.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03232418174642215,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.035552978515625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0005434758830265611,
        "prominence": 124.66213404040383
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00041225877182572305,
        "prominence": 94.56364095949925
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00038489141228677395,
        "prominence": 88.2861343585124
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00034459760749568915,
        "prominence": 79.04356840344023
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00033511778291819404,
        "prominence": 76.86909259123303
      }
    ],
    "ring_score": 0.11070197827500314,
    "rms": 0.005724002101552387,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0029175369827835647,
      "lag_per_speed": 6.144267045656829e-05,
      "legs": 6,
      "loop_peak": 0.032721724230074134,
      "loop_rms": 0.005537166212688381,
      "loop_score": 0.043796056655450895,
      "move_peak": 0.035552978515625,
      "move_rms": 0.008896775503541956,
      "move_score": 0.05334652952270891,
      "overshoot": 0.0086212158203125,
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
    "speed_gain_hz": 58.6,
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

**[    28.6s | speed | accept]** 58.6 Hz accepted (speed_58.6hz: peak=0.03555 rms=0.00572 score=0.04700 stable dom=36.9Hz tq=46% lag=+0.00292 over=0.00862)

**[    29.1s | speed | write]** SDO write speed_gain_hz=73.25
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    32.8s | measure | measurement]** speed_73.2hz: peak=0.02975 rms=0.00507 score=0.03988 stable dom=36.9Hz tq=48% lag=+0.00250 over=0.00816
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/08_speed_73.2hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02979631430240481,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.029754638671875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00042560845274404354,
        "prominence": 95.05908225901278
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00032466981766693235,
        "prominence": 72.5145722685639
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002975060667761454,
        "prominence": 66.44758460950173
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00026248254762376635,
        "prominence": 58.62512815535721
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00026197937322876394,
        "prominence": 58.512744822984985
      }
    ],
    "ring_score": 0.10752809086644538,
    "rms": 0.005065012027488361,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0024985723685674857,
      "lag_per_speed": 5.366625038692981e-05,
      "legs": 6,
      "loop_peak": 0.027294446930696496,
      "loop_rms": 0.004904001638206387,
      "loop_score": 0.03710245020710927,
      "move_peak": 0.029754638671875,
      "move_rms": 0.007870047592412095,
      "move_score": 0.04549473385669919,
      "overshoot": 0.0081634521484375,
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
    "speed_gain_hz": 73.2,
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

**[    32.8s | speed | accept]** 73.2 Hz accepted (speed_73.2hz: peak=0.02975 rms=0.00507 score=0.03988 stable dom=36.9Hz tq=48% lag=+0.00250 over=0.00816)

**[    33.4s | speed | write]** SDO write speed_gain_hz=91.5
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.0s | measure | measurement]** speed_91.5hz: peak=0.02563 rms=0.00456 score=0.03475 stable dom=36.9Hz tq=49% lag=+0.00216 over=0.00755
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/09_speed_91.5hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02600845014306534,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.025634765625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00033667188157777706,
        "prominence": 77.45345282015741
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002541698642781439,
        "prominence": 58.47335244902281
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00021897208734399651,
        "prominence": 50.37588573345568
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00020920959026141174,
        "prominence": 48.1299627782943
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00020585257537910384,
        "prominence": 47.35766070012584
      }
    ],
    "ring_score": 0.10256469545630975,
    "rms": 0.004558290177254096,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.002163509358028401,
      "lag_per_speed": 4.745853861294303e-05,
      "legs": 6,
      "loop_peak": 0.02345915052422152,
      "loop_rms": 0.004418455989837917,
      "loop_score": 0.032296062503897355,
      "move_peak": 0.025634765625,
      "move_rms": 0.007081306145312958,
      "move_score": 0.03979737791562592,
      "overshoot": 0.0075531005859375,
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
    "speed_gain_hz": 91.5,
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

**[    37.0s | speed | accept]** 91.5 Hz accepted (speed_91.5hz: peak=0.02563 rms=0.00456 score=0.03475 stable dom=36.9Hz tq=49% lag=+0.00216 over=0.00755)

**[    37.6s | speed | write]** SDO write speed_gain_hz=114.375
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    41.2s | measure | measurement]** speed_114.4hz: peak=0.02174 rms=0.00418 score=0.03010 stable dom=36.9Hz tq=49% lag=+0.00190 over=0.00694
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/10_speed_114.4hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.021571825621287934,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0217437744140625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00026297936737812027,
        "prominence": 60.37791772939983
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002006431459488505,
        "prominence": 46.06602974160007
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00017274994882641754,
        "prominence": 39.66197919627083
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00016630458289372074,
        "prominence": 38.1821757504716
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00016424304207628886,
        "prominence": 37.70886279397744
      }
    ],
    "ring_score": 0.09641897433790578,
    "rms": 0.004176991427881711,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0019038708461315884,
      "lag_per_speed": 4.268261485574613e-05,
      "legs": 6,
      "loop_peak": 0.019787099300692113,
      "loop_rms": 0.00405363184343905,
      "loop_score": 0.027894362987570212,
      "move_peak": 0.0217437744140625,
      "move_rms": 0.006489795465301473,
      "move_score": 0.03472336534466545,
      "overshoot": 0.0069427490234375,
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
    "speed_gain_hz": 114.4,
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

**[    41.2s | speed | accept]** 114.4 Hz accepted (speed_114.4hz: peak=0.02174 rms=0.00418 score=0.03010 stable dom=36.9Hz tq=49% lag=+0.00190 over=0.00694)

**[    41.8s | speed | write]** SDO write speed_gain_hz=143
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    45.5s | measure | measurement]** speed_143.0hz: peak=0.01839 rms=0.00388 score=0.02615 stable dom=36.9Hz tq=48% lag=+0.00169 over=0.00656
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/11_speed_143.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.016401833402993272,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0183868408203125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00021444111050187987,
        "prominence": 47.65008251264268
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0001565496791718217,
        "prominence": 34.78626422147562
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00013863676678992992,
        "prominence": 30.805909190477966
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00013555760261952277,
        "prominence": 30.121700708035007
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.000134388881048363,
        "prominence": 29.862003865532504
      }
    ],
    "ring_score": 0.08918430063208037,
    "rms": 0.003880513278249612,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0016868352210759438,
      "lag_per_speed": 3.8738408135987227e-05,
      "legs": 6,
      "loop_peak": 0.01661097775785847,
      "loop_rms": 0.0037712113573304252,
      "loop_score": 0.02415340047251932,
      "move_peak": 0.0183868408203125,
      "move_rms": 0.006030575515796126,
      "move_score": 0.030447991851904752,
      "overshoot": 0.006561279296875,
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
    "speed_gain_hz": 143.0,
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

**[    45.5s | speed | accept]** 143.0 Hz accepted (speed_143.0hz: peak=0.01839 rms=0.00388 score=0.02615 stable dom=36.9Hz tq=48% lag=+0.00169 over=0.00656)

**[    46.1s | speed | write]** SDO write speed_gain_hz=178.75
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    49.8s | measure | measurement]** speed_178.8hz: peak=0.01587 rms=0.00366 score=0.02319 stable dom=36.9Hz tq=47% lag=+0.00152 over=0.00641
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/12_speed_178.8hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.012079041443239355,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.015869140625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0001718419555412121,
        "prominence": 37.596445393474006
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00012799743392938128,
        "prominence": 28.00392092882509
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00012017695041252388,
        "prominence": 26.292916299216003
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00011368765413038656,
        "prominence": 24.873155493159892
      },
      {
        "freq_hz": 96.91752291030261,
        "magnitude": 0.00011007885828464606,
        "prominence": 24.083605027889263
      }
    ],
    "ring_score": 0.08352352620132433,
    "rms": 0.0036626718875308623,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0015230532045717592,
      "lag_per_speed": 3.598315045003509e-05,
      "legs": 6,
      "loop_peak": 0.014219585291424471,
      "loop_rms": 0.0035628017530866165,
      "loop_score": 0.021345188797597704,
      "move_peak": 0.015869140625,
      "move_rms": 0.005694666802940906,
      "move_score": 0.02725847423088181,
      "overshoot": 0.00640869140625,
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
    "speed_gain_hz": 178.8,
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

**[    49.8s | speed | accept]** 178.8 Hz accepted (speed_178.8hz: peak=0.01587 rms=0.00366 score=0.02319 stable dom=36.9Hz tq=47% lag=+0.00152 over=0.00641)

**[    50.4s | speed | write]** SDO write speed_gain_hz=200
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    54.1s | measure | measurement]** speed_200.0hz: peak=0.01480 rms=0.00356 score=0.02192 stable dom=36.9Hz tq=49% lag=+0.00145 over=0.00626
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/13_speed_200.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.010950216721576285,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.014801025390625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00015568859998789925,
        "prominence": 35.3699353452086
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0001177722631456512,
        "prominence": 26.755956012478393
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00011340982248260364,
        "prominence": 25.764879952887043
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010967512414286349,
        "prominence": 24.916416810301563
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 0.00010263699647247678,
        "prominence": 23.31746787844496
      }
    ],
    "ring_score": 0.08104020606046514,
    "rms": 0.0035613410779380844,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0014542582367899752,
      "lag_per_speed": 3.452961616138736e-05,
      "legs": 6,
      "loop_peak": 0.013218103612154744,
      "loop_rms": 0.0034667942479165194,
      "loop_score": 0.020151692107987784,
      "move_peak": 0.014801025390625,
      "move_rms": 0.005538397969763737,
      "move_score": 0.025877821330152474,
      "overshoot": 0.006256103515625,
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
    "speed_gain_hz": 200.0,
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

**[    54.1s | speed | accept]** 200.0 Hz accepted (speed_200.0hz: peak=0.01480 rms=0.00356 score=0.02192 stable dom=36.9Hz tq=49% lag=+0.00145 over=0.00626)

**[    54.1s | position | start]** position ladder from 90.0 rad/s toward ~400.0 (cap 400.0)

**[    54.7s | position | write]** SDO write pos_gain_rad_s=108
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    58.3s | measure | measurement]** pos_108.0rads: peak=0.01312 rms=0.00303 score=0.01918 stable dom=36.9Hz tq=48% lag=+0.00108 over=0.00496
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/14_pos_108.0rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.014805827546175938,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.01312255859375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00016069090035879358,
        "prominence": 36.60271538728609
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00011873259857653938,
        "prominence": 27.04531185764892
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00011845723047013798,
        "prominence": 26.98258758139655
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00011153889748759608,
        "prominence": 25.406706355085422
      },
      {
        "freq_hz": 96.91752291030261,
        "magnitude": 0.00010095126098179081,
        "prominence": 22.995018793557467
      }
    ],
    "ring_score": 0.09347317219419828,
    "rms": 0.003029162844831716,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.001084091316940438,
      "lag_per_speed": 2.6340255621003912e-05,
      "legs": 6,
      "loop_peak": 0.01191505706584175,
      "loop_rms": 0.0029646508731552817,
      "loop_score": 0.017844358812152315,
      "move_peak": 0.01312255859375,
      "move_rms": 0.004740338758682146,
      "move_score": 0.02260323611111429,
      "overshoot": 0.0049591064453125,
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
    "pos_gain_rad_s": 108.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    58.3s | position | accept]** 108.0 rad/s accepted (pos_108.0rads: peak=0.01312 rms=0.00303 score=0.01918 stable dom=36.9Hz tq=48% lag=+0.00108 over=0.00496)

**[    58.9s | position | write]** SDO write pos_gain_rad_s=129.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    62.5s | measure | measurement]** pos_129.6rads: peak=0.01152 rms=0.00257 score=0.01667 stable dom=36.9Hz tq=47% lag=+0.00081 over=0.00404
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/15_pos_129.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.019998740191521015,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0115203857421875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00015670521722779888,
        "prominence": 34.36365341539555
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00011848221871861602,
        "prominence": 25.981789068420035
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00011623392053210558,
        "prominence": 25.48876311164288
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00011507529602648146,
        "prominence": 25.234690071483833
      },
      {
        "freq_hz": 96.91752291030261,
        "magnitude": 9.753405169070097e-05,
        "prominence": 21.388096757661476
      }
    ],
    "ring_score": 0.10916947027899801,
    "rms": 0.0025743110082004053,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0008132586791644409,
      "lag_per_speed": 2.0226833660629437e-05,
      "legs": 6,
      "loop_peak": 0.01059853644972651,
      "loop_rms": 0.002529637183597241,
      "loop_score": 0.01565781081692099,
      "move_peak": 0.0115203857421875,
      "move_rms": 0.004050229062661135,
      "move_score": 0.01962084386750977,
      "overshoot": 0.0040435791015625,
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
    "pos_gain_rad_s": 129.6,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    62.5s | position | accept]** 129.6 rad/s accepted (pos_129.6rads: peak=0.01152 rms=0.00257 score=0.01667 stable dom=36.9Hz tq=47% lag=+0.00081 over=0.00404)

**[    63.1s | position | write]** SDO write pos_gain_rad_s=155.52
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    66.8s | measure | measurement]** pos_155.5rads: peak=0.01053 rms=0.00218 score=0.01488 stable dom=36.9Hz tq=48% lag=+0.00061 over=0.00305
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/16_pos_155.5rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.027494654891530964,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.010528564453125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00014857161005709017,
        "prominence": 33.25049268706814
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00011804783959350128,
        "prominence": 26.419238679715647
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00011685679208694416,
        "prominence": 26.152680914126986
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00011437157223745799,
        "prominence": 25.59648592910028
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 0.0001018493422622441,
        "prominence": 22.79399683945092
      }
    ],
    "ring_score": 0.1257658306637123,
    "rms": 0.002176500946497817,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006116557325053419,
      "lag_per_speed": 1.5371874623498696e-05,
      "legs": 6,
      "loop_peak": 0.009827982642683081,
      "loop_rms": 0.002146034719895496,
      "loop_score": 0.014120052082474074,
      "move_peak": 0.010528564453125,
      "move_rms": 0.0034353774052869944,
      "move_score": 0.01739931926369899,
      "overshoot": 0.0030517578125,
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
    "pos_gain_rad_s": 155.5,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    66.8s | position | accept]** 155.5 rad/s accepted (pos_155.5rads: peak=0.01053 rms=0.00218 score=0.01488 stable dom=36.9Hz tq=48% lag=+0.00061 over=0.00305)

**[    67.4s | position | write]** SDO write pos_gain_rad_s=186.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    71.0s | measure | measurement]** pos_186.6rads: peak=0.00946 rms=0.00184 score=0.01315 stable dom=36.9Hz tq=52% lag=+0.00047 over=0.00275
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/17_pos_186.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03743366251536158,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00946044921875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00014616086954284248,
        "prominence": 32.1073566793895
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00011188475324609522,
        "prominence": 24.577875670101182
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00011047387451240058,
        "prominence": 24.26794602288585
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010873404259175764,
        "prominence": 23.885754782419156
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 9.735872404159778e-05,
        "prominence": 21.38692311034428
      }
    ],
    "ring_score": 0.1464135110441454,
    "rms": 0.0018435020436523204,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0004708053719284188,
      "lag_per_speed": 1.185237641914387e-05,
      "legs": 6,
      "loop_peak": 0.008920270513605643,
      "loop_rms": 0.0018221438782643012,
      "loop_score": 0.012564558270134245,
      "move_peak": 0.00946044921875,
      "move_rms": 0.002917315889562107,
      "move_score": 0.015295080997874213,
      "overshoot": 0.00274658203125,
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
    "speed_gain_hz": 200.0,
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

**[    71.0s | position | accept]** 186.6 rad/s accepted (pos_186.6rads: peak=0.00946 rms=0.00184 score=0.01315 stable dom=36.9Hz tq=52% lag=+0.00047 over=0.00275)

**[    71.6s | position | write]** SDO write pos_gain_rad_s=223.92
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    75.2s | measure | measurement]** pos_223.9rads: peak=0.00839 rms=0.00155 score=0.01150 stable dom=36.9Hz tq=48% lag=+0.00035 over=0.00229
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/18_pos_223.9rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.04922044914668536,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.008392333984375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00013918141449607792,
        "prominence": 30.45032797148206
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010716841977806616,
        "prominence": 23.446474820239295
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010558393466659147,
        "prominence": 23.09981868454027
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00010133415943990858,
        "prominence": 22.170046200720456
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 9.442809823408466e-05,
        "prominence": 20.659127307778803
      }
    ],
    "ring_score": 0.1695549223455938,
    "rms": 0.001554970826980372,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0003531040289463141,
      "lag_per_speed": 8.898444734351041e-06,
      "legs": 6,
      "loop_peak": 0.007986782373084918,
      "loop_rms": 0.0015407155768707593,
      "loop_score": 0.011068213526826437,
      "move_peak": 0.008392333984375,
      "move_rms": 0.0024646680601564937,
      "move_score": 0.013321670104687988,
      "overshoot": 0.002288818359375,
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
    "pos_gain_rad_s": 223.9,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    75.2s | position | accept]** 223.9 rad/s accepted (pos_223.9rads: peak=0.00839 rms=0.00155 score=0.01150 stable dom=36.9Hz tq=48% lag=+0.00035 over=0.00229)

**[    75.8s | position | write]** SDO write pos_gain_rad_s=268.68
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    79.6s | measure | measurement]** pos_268.7rads: peak=0.00748 rms=0.00132 score=0.01011 stable dom=36.9Hz tq=48% lag=+0.00027 over=0.00153
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/19_pos_268.7rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.06646340920921796,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.007476806640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00012402968278398295,
        "prominence": 24.603059520493595
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00011114724835420006,
        "prominence": 22.04764460746171
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.0001069456636048866,
        "prominence": 21.214200246825914
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 9.616302000664771e-05,
        "prominence": 19.075308843727047
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 9.361983746077573e-05,
        "prominence": 18.57083225277628
      }
    ],
    "ring_score": 0.21695100657827923,
    "rms": 0.0013153115635447194,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00027039791444088317,
      "lag_per_speed": 6.971469697206506e-06,
      "legs": 6,
      "loop_peak": 0.007159077997792869,
      "loop_rms": 0.0013049743475135411,
      "loop_score": 0.00976902669281995,
      "move_peak": 0.007476806640625,
      "move_rms": 0.0020848791489815792,
      "move_score": 0.011646564938588158,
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
    "pos_gain_rad_s": 268.7,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    79.6s | position | accept]** 268.7 rad/s accepted (pos_268.7rads: peak=0.00748 rms=0.00132 score=0.01011 stable dom=36.9Hz tq=48% lag=+0.00027 over=0.00153)

**[    80.2s | position | write]** SDO write pos_gain_rad_s=322.44
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    83.8s | measure | measurement]** pos_322.4rads: peak=0.00664 rms=0.00111 score=0.00886 stable dom=36.9Hz tq=50% lag=+0.00021 over=0.00122
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/20_pos_322.4rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.08624781701743281,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0066375732421875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00011398838418765984,
        "prominence": 21.509707076722034
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010689846628979325,
        "prominence": 20.171833412945436
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010432866068138357,
        "prominence": 19.686908863177194
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 8.871139237200133e-05,
        "prominence": 16.739916772120324
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 8.750990363916925e-05,
        "prominence": 16.5131948049359
      }
    ],
    "ring_score": 0.2565520919143908,
    "rms": 0.0011106681574061703,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00021084081753027065,
      "lag_per_speed": 5.344138784621435e-06,
      "legs": 6,
      "loop_peak": 0.006394011118719516,
      "loop_rms": 0.00110347942235205,
      "loop_score": 0.008600969963423615,
      "move_peak": 0.0066375732421875,
      "move_rms": 0.0017613192225519833,
      "move_score": 0.010160211687291466,
      "overshoot": 0.001220703125,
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
    "pos_gain_rad_s": 322.40000000000003,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    83.8s | position | accept]** 322.4 rad/s accepted (pos_322.4rads: peak=0.00664 rms=0.00111 score=0.00886 stable dom=36.9Hz tq=50% lag=+0.00021 over=0.00122)

**[    84.4s | position | write]** SDO write pos_gain_rad_s=386.88
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    88.0s | measure | measurement]** pos_386.9rads: peak=0.00587 rms=0.00094 score=0.00776 stable dom=36.9Hz tq=47% lag=+0.00016 over=0.00107
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/21_pos_386.9rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.11509250514255835,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0058746337890625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00010467287869720892,
        "prominence": 18.581252015329824
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010201711637287702,
        "prominence": 18.109808125991705
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010010186659069545,
        "prominence": 17.76981806058071
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 8.552526236200687e-05,
        "prominence": 15.18221790978628
      },
      {
        "freq_hz": 96.91752291030261,
        "magnitude": 8.549620106706147e-05,
        "prominence": 15.177059025727743
      }
    ],
    "ring_score": 0.3290174059912553,
    "rms": 0.0009413312641623438,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00016269520816639956,
      "lag_per_speed": 4.118803907239548e-06,
      "legs": 6,
      "loop_peak": 0.005686916990112161,
      "loop_rms": 0.0009362958351988688,
      "loop_score": 0.007559508660509898,
      "move_peak": 0.0058746337890625,
      "move_rms": 0.0014916427718876077,
      "move_score": 0.008857919332837715,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    88.1s | position | accept]** 386.9 rad/s accepted (pos_386.9rads: peak=0.00587 rms=0.00094 score=0.00776 stable dom=36.9Hz tq=47% lag=+0.00016 over=0.00107)

**[    88.1s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    88.1s | integral | skip]** already at/below floor

**[    88.1s | feedforward | start]** speed FF trim from 100% (lag +0.00016 mm at 46.9165 mm/s, limit 100%, may end a move 0.01322 mm past the target)

**[    88.1s | feedforward | done]** speed FF settled at 100%

**[    88.7s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    92.3s | measure | measurement]** sff_filter_636hz: peak=0.00572 rms=0.00075 score=0.00722 stable dom=95.0Hz tq=47% lag=+0.00013 over=0.00122
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/22_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 95.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.18706598774058344,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0057220458984375,
    "peaks": [
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010149153324197234,
        "prominence": 18.089378748671066
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010011210055737457,
        "prominence": 17.84351508405884
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 9.002004888485026e-05,
        "prominence": 16.04475474195029
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 8.878192631098937e-05,
        "prominence": 15.824077534104276
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 8.868337652600695e-05,
        "prominence": 15.806512478880439
      }
    ],
    "ring_score": 0.4151570733547497,
    "rms": 0.0007481269254185837,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00013161248970575143,
      "lag_per_speed": 3.115348588548173e-06,
      "legs": 6,
      "loop_peak": 0.005580062138630722,
      "loop_rms": 0.0007445031213881831,
      "loop_score": 0.007069068381407088,
      "move_peak": 0.0057220458984375,
      "move_rms": 0.001184250650227823,
      "move_score": 0.008090547198893145,
      "overshoot": 0.001220703125,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    92.3s | feedforward | accept]** filter 636 Hz accepted: error while moving +8.7%, lag +0.00013, past target 0.00122 (allowed 0.01322)

**[    92.9s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    96.5s | measure | measurement]** sff_filter_1250hz: peak=0.00587 rms=0.00066 score=0.00720 stable dom=93.0Hz tq=53% lag=+0.00012 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/23_sff_filter_1250hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 93.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.2408115335740756,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0058746337890625,
    "peaks": [
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010417901041584318,
        "prominence": 18.032611398164793
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.0001006827399980496,
        "prominence": 17.427433008244293
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 8.93883242523903e-05,
        "prominence": 15.47245369621375
      },
      {
        "freq_hz": 101.08303249097463,
        "magnitude": 8.666401285673823e-05,
        "prominence": 15.000895668072653
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 8.653397683051913e-05,
        "prominence": 14.978387399668005
      }
    ],
    "ring_score": 0.4775418387002722,
    "rms": 0.0006644355787542188,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0001243308738425926,
      "lag_per_speed": 2.817732532939517e-06,
      "legs": 6,
      "loop_peak": 0.005746214047969233,
      "loop_rms": 0.0006610973769384186,
      "loop_score": 0.00706840880184607,
      "move_peak": 0.0058746337890625,
      "move_rms": 0.0010506615593571756,
      "move_score": 0.007975956907776851,
      "overshoot": 0.0009918212890625,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[    96.5s | feedforward | stall]** filter 1250 Hz: error while moving +1.4%, lag +0.00012, past target 0.00099 (allowed 0.01322) - back to 636 Hz

**[    97.1s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    97.2s | feedforward | start]** torque FF 125% (search 50-200%)

**[    97.7s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   101.4s | measure | measurement]** ff_143.8pct: peak=0.00595 rms=0.00075 score=0.00745 stable dom=95.0Hz tq=52% lag=+0.00014 over=0.00130
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/24_ff_143.8pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 95.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.18746422777052155,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.005950927734375,
    "peaks": [
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 9.618924054274625e-05,
        "prominence": 16.60320507287529
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 9.20935287108689e-05,
        "prominence": 15.896245093979923
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 8.945766819289927e-05,
        "prominence": 15.441269750829182
      },
      {
        "freq_hz": 101.08303249097463,
        "magnitude": 7.987591382940897e-05,
        "prominence": 13.787365096241034
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 7.962212841857828e-05,
        "prominence": 13.74355924855214
      }
    ],
    "ring_score": 0.474315641132981,
    "rms": 0.0007518318857712863,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00013780729723112536,
      "lag_per_speed": 3.3433094450952104e-06,
      "legs": 6,
      "loop_peak": 0.00579855453063238,
      "loop_rms": 0.000747677493035037,
      "loop_score": 0.007293909516702455,
      "move_peak": 0.005950927734375,
      "move_rms": 0.0011878183440717832,
      "move_score": 0.008326564422518567,
      "overshoot": 0.0012969970703125,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[   101.4s | feedforward | stall]** 143.8% no better - back to 125%

**[   102.0s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   102.6s | feedforward | write]** SDO write torque_ff_pct=108.7
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   106.4s | measure | measurement]** ff_108.7pct: peak=0.00587 rms=0.00075 score=0.00738 stable dom=95.0Hz tq=53% lag=+0.00013 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/25_ff_108.7pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 95.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1906333216224171,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0058746337890625,
    "peaks": [
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00010399970404009224,
        "prominence": 18.237113282774263
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010142056994889722,
        "prominence": 17.784843143866407
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 9.0777200407069e-05,
        "prominence": 15.9184499859597
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 8.958707393523639e-05,
        "prominence": 15.709752552750924
      },
      {
        "freq_hz": 101.08303249097463,
        "magnitude": 8.92715685258158e-05,
        "prominence": 15.654426357873358
      }
    ],
    "ring_score": 0.4028091840006025,
    "rms": 0.0007510531864045223,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0001273739371883903,
      "lag_per_speed": 3.0075995000078424e-06,
      "legs": 6,
      "loop_peak": 0.005737560754419174,
      "loop_rms": 0.0007476894921022504,
      "loop_score": 0.007232939738623675,
      "move_peak": 0.0058746337890625,
      "move_rms": 0.001189044544902338,
      "move_score": 0.008252722878867176,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[   106.4s | feedforward | stall]** 108.7% no better - back to 125%

**[   107.0s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[   111.6s | rest | standstill]** verify: rest FERR rms 0.00012 mm, torque rms 2.58% (about mean -6.9%)
```json
{
  "ferr_peak": 0.0003814697265625,
  "ferr_rms": 0.00012228470095915423,
  "n": 1000.0,
  "torque_mean_pct": -6.887000000000001,
  "torque_peak_pct": 14.5,
  "torque_rms_pct": 2.5830700726074003
}
```

**[   111.6s | measure | measurement]** verify: peak=0.00580 rms=0.00075 score=0.00730 stable dom=93.0Hz tq=54% lag=+0.00013 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_022318_Y/Y/26_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 93.0 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.18353617902680502,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00579833984375,
    "peaks": [
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.00010259665736322515,
        "prominence": 17.088607392365653
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 9.958552420876544e-05,
        "prominence": 16.587069880275696
      },
      {
        "freq_hz": 91.08580949736175,
        "magnitude": 8.89316442903472e-05,
        "prominence": 14.812548411348038
      },
      {
        "freq_hz": 103.02693696195492,
        "magnitude": 8.877424249229965e-05,
        "prominence": 14.786331401955966
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 8.570045357773667e-05,
        "prominence": 14.274357880420943
      }
    ],
    "ring_score": 0.4181188653908811,
    "rms": 0.0007492614796926032,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00013302534054487178,
      "lag_per_speed": 3.188235986202981e-06,
      "legs": 6,
      "loop_peak": 0.005653034199901223,
      "loop_rms": 0.0007454714649581561,
      "loop_score": 0.0071439771298175345,
      "move_peak": 0.00579833984375,
      "move_rms": 0.0011853952218021696,
      "move_score": 0.008169130287354338,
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
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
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

**[   111.6s | verify | ok]** verify: peak=0.00580 rms=0.00075 score=0.00730 stable dom=93.0Hz tq=54% lag=+0.00013 over=0.00076

**[   111.8s | finalize | preset]** final tune saved as backup 20261209_022510_one_click

**[   111.8s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 0.06474760852074088,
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
  "final_score": 0.007296862803135206,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 386.90000000000003,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 200.0,
    "torque_ff_pct": 125.0
  },
  "improvement_pct": 88.73029758188247,
  "measurements": 25,
  "notch_applied": false,
  "preset": "20261209_022510_one_click",
  "reason": "score improved 88.7%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-09T02:25:10
**[   112.4s | finalize | ferr-window]** 6065 restored to its value before the run

