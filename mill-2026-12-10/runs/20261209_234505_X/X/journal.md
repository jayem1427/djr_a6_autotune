# DJR A6 Autotune tune: axis X

- started: 2026-12-09T23:45:05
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
  "position": -1.0,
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_234505_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +6.5% mean, 17.1% peak; back torque -5.4% mean, 15.7% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.05922632451125001,
  "legs": {
    "back": {
      "ferr_peak": 0.001220703125,
      "torque_mean_pct": -5.360571736785329,
      "torque_peak_pct": 15.700000000000001
    },
    "out": {
      "ferr_peak": 0.0008392333984375,
      "torque_mean_pct": 6.548705501618124,
      "torque_peak_pct": 17.1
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.00191 rms=0.00055 score=0.00300 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00092
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.056535691009345794,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.551319320728194e-05,
        "prominence": 9.580544555891775
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.3462024400477135e-05,
        "prominence": 9.027192058679013
      },
      {
        "freq_hz": 329.9083587892249,
        "magnitude": 3.30357302570094e-05,
        "prominence": 8.912188881928044
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 3.01181928324802e-05,
        "prominence": 8.12511245300663
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 2.9444715688850727e-05,
        "prominence": 7.943425671301123
      }
    ],
    "ring_score": 0.34454731926090476,
    "rms": 0.0005482533264935007,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.1514715211004273e-05,
      "lag_per_speed": 1.9556492085433934e-06,
      "legs": 6,
      "loop_peak": 0.0019471219957644763,
      "loop_rms": 0.000546305966665628,
      "loop_score": 0.0030397339290957324,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008634854432347451,
      "move_score": 0.0036343195192819902,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.00191 rms=0.00055 score=0.00300 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00092

**[    11.8s | measure | measurement]** baseline_1: peak=0.00191 rms=0.00055 score=0.00301 stable dom=36.9Hz tq=19% lag=+0.00005 over=0.00092
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.057605367494231105,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.9257877884880066e-05,
        "prominence": 10.19798205144708
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.8916383926888766e-05,
        "prominence": 10.109272486847455
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 3.1713976723591444e-05,
        "prominence": 8.238309935029848
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 2.9862188446417443e-05,
        "prominence": 7.757272634208913
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.7977653829783246e-05,
        "prominence": 7.267728847554869
      }
    ],
    "ring_score": 0.3444338922388224,
    "rms": 0.0005493401821200325,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.1514715211004273e-05,
      "lag_per_speed": 1.953834578844884e-06,
      "legs": 6,
      "loop_peak": 0.0019470850904108438,
      "loop_rms": 0.0005474003002021872,
      "loop_score": 0.003041885690815218,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008642739251162523,
      "move_score": 0.0036358964830450046,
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

**[    15.5s | measure | measurement]** baseline_2: peak=0.00191 rms=0.00055 score=0.00301 stable dom=36.9Hz tq=18% lag=+0.00006 over=0.00076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05701393565209079,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.96292680997151e-05,
        "prominence": 10.459804122776676
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.7779387978034274e-05,
        "prominence": 9.971544191386753
      },
      {
        "freq_hz": 329.9083587892249,
        "magnitude": 3.584223834326211e-05,
        "prominence": 9.460250223371965
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 3.139492085095579e-05,
        "prominence": 8.286419060902
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.6891623968612775e-05,
        "prominence": 7.097812620392001
      }
    ],
    "ring_score": 0.353882848196854,
    "rms": 0.000550120859690533,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.531854439325143e-05,
      "lag_per_speed": 1.9941907735637802e-06,
      "legs": 6,
      "loop_peak": 0.0019479058416851027,
      "loop_rms": 0.0005481027432606966,
      "loop_score": 0.003044111328206496,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008652954920012964,
      "move_score": 0.0036379396168150927,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.00191 rms=0.00055 score=0.00301 stable dom=36.9Hz tq=20% lag=+0.00005 over=0.00092
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05487685486577356,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0019073486328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.619367190138668e-05,
        "prominence": 9.51872563064407
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.549381317243834e-05,
        "prominence": 9.334666847130169
      },
      {
        "freq_hz": 48.8753124132185,
        "magnitude": 2.935781921044555e-05,
        "prominence": 7.720936050359025
      },
      {
        "freq_hz": 329.9083587892249,
        "magnitude": 2.8384276276988152e-05,
        "prominence": 7.464899909608181
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 2.7776310309898602e-05,
        "prominence": 7.305008389088736
      }
    ],
    "ring_score": 0.34365336642395333,
    "rms": 0.0005497666782603908,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.184075771233974e-05,
      "lag_per_speed": 1.982753964861817e-06,
      "legs": 6,
      "loop_peak": 0.001947673243557827,
      "loop_rms": 0.0005477703955704593,
      "loop_score": 0.0030432140346987454,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0008650521439669379,
      "move_score": 0.003637452920746376,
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

**[    19.1s | baseline | noise]** baseline spread 0.1% over 3 runs -> a step must improve the score by >= 3.0%
```json
{
  "improve_pct": 3.0,
  "scores": [
    0.003006028997052565,
    0.003007590352193566,
    0.0030068819893332814
  ],
  "spread_pct": 0.051926053185319496
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00006 mm, torque rms 0.57% (about mean -3.2%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 5.830375114301392e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.2001000000000004,
  "torque_peak_pct": 5.1000000000000005,
  "torque_rms_pct": 0.5739424971197027
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00005 mm at 46.9165 mm/s, limit 100%, may end a move 0.00393 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.2s | speed | cap]** speed gain capped at 150.0 Hz (0.25 x torque filter 600 Hz)

**[    20.2s | speed | start]** speed ladder from 150.0 Hz, cap 150.0 Hz

**[    20.2s | speed | skip]** already at/above cap - nothing to climb

**[    20.2s | position | start]** position ladder from 360.0 rad/s toward ~300.0 (cap 360.0)

**[    20.2s | position | skip]** already at/above cap - leaving it alone

**[    20.2s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    20.2s | integral | skip]** already at/below floor

**[    20.2s | feedforward | start]** speed FF trim from 100% (lag +0.00005 mm at 46.9165 mm/s, limit 100%, may end a move 0.00392 mm past the target)

**[    20.2s | feedforward | done]** speed FF settled at 100%

**[    20.8s | feedforward | write]** SDO write speed_ff_filter_hz=625
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    24.4s | measure | measurement]** sff_filter_625hz: peak=0.00229 rms=0.00066 score=0.00362 stable dom=36.9Hz tq=18% lag=+0.00006 over=0.00099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/06_sff_filter_625hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03799426843317768,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.002288818359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.914892174352426e-05,
        "prominence": 9.998801258808317
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.6188958650361675e-05,
        "prominence": 9.242814085117237
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 3.0243367603214634e-05,
        "prominence": 7.7242848230333605
      },
      {
        "freq_hz": 329.9083587892249,
        "magnitude": 3.0122650495347323e-05,
        "prominence": 7.69345315982662
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.9788804611067616e-05,
        "prominence": 7.608187499897274
      }
    ],
    "ring_score": 0.28565176006510623,
    "rms": 0.0006647140745388987,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.390433026175214e-05,
      "lag_per_speed": 2.4206336284451096e-06,
      "legs": 6,
      "loop_peak": 0.0023407448142369327,
      "loop_rms": 0.0006622531317310958,
      "loop_score": 0.0036652510776991245,
      "move_peak": 0.002288818359375,
      "move_rms": 0.0010486282232090318,
      "move_score": 0.004386074805793064,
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

**[    24.4s | feedforward | stall]** filter 625 Hz: error while moving -20.6%, lag +0.00006, past target 0.00099 (allowed 0.00392) - back to 1250 Hz

**[    25.0s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    25.0s | feedforward | start]** torque FF 120% (search 50-200%)

**[    25.6s | feedforward | write]** SDO write torque_ff_pct=138
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    29.2s | measure | measurement]** ff_138pct: peak=0.00214 rms=0.00055 score=0.00324 stable dom=334.1Hz tq=19% lag=+0.00007 over=0.00122
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/07_ff_138pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 334.1 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.06454029810814592,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.00213623046875,
    "peaks": [
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 3.924912297820249e-05,
        "prominence": 9.803137889185841
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 3.3576582721574754e-05,
        "prominence": 8.386324210353774
      },
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.262909421481346e-05,
        "prominence": 8.149672795611124
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 2.8612684388455477e-05,
        "prominence": 7.146505938376257
      },
      {
        "freq_hz": 336.0177728408772,
        "magnitude": 2.8209309303818388e-05,
        "prominence": 7.0457561311014425
      }
    ],
    "ring_score": 0.3903218900096314,
    "rms": 0.0005514722955158863,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 6.618662777110042e-05,
      "lag_per_speed": 2.356112221294887e-06,
      "legs": 6,
      "loop_peak": 0.0021656717187078494,
      "loop_rms": 0.0005486600671165099,
      "loop_score": 0.0032629918529408692,
      "move_peak": 0.00213623046875,
      "move_rms": 0.0008642261588136639,
      "move_score": 0.0038646827863773278,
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

**[    29.3s | feedforward | stall]** 138% no better - back to 120%

**[    29.9s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    30.4s | feedforward | write]** SDO write torque_ff_pct=104.3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    34.1s | measure | measurement]** ff_104.3pct: peak=0.00183 rms=0.00055 score=0.00293 stable dom=36.9Hz tq=19% lag=+0.00004 over=0.00069
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/08_ff_104.3pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.056258295114137026,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0018310546875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.887059118621566e-05,
        "prominence": 10.068649910361136
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 3.2037627794574286e-05,
        "prominence": 8.298707284298162
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 3.0665268196467224e-05,
        "prominence": 7.943224953755065
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 2.756522455905706e-05,
        "prominence": 7.140220596491923
      },
      {
        "freq_hz": 39.155790058317095,
        "magnitude": 2.6711539867687707e-05,
        "prominence": 6.919090636053327
      }
    ],
    "ring_score": 0.3440091399624755,
    "rms": 0.0005512714773578941,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 4.368969517895299e-05,
      "lag_per_speed": 1.7904565546236502e-06,
      "legs": 6,
      "loop_peak": 0.0018694628383136517,
      "loop_rms": 0.0005496486386660533,
      "loop_score": 0.0029687601156457586,
      "move_peak": 0.0018310546875,
      "move_rms": 0.000868417159251156,
      "move_score": 0.003567889006002312,
      "overshoot": 0.0006866455078125,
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

**[    34.1s | feedforward | stall]** 104.3% no better - back to 120%

**[    34.7s | feedforward | write]** SDO write torque_ff_pct=120
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    39.3s | rest | standstill]** verify: rest FERR rms 0.00008 mm, torque rms 0.74% (about mean -3.3%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 7.55271525315221e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.3284000000000007,
  "torque_peak_pct": 5.6000000000000005,
  "torque_rms_pct": 0.7428280016262176
}
```

**[    39.3s | measure | measurement]** verify: peak=0.00198 rms=0.00055 score=0.00308 stable dom=36.9Hz tq=20% lag=+0.00006 over=0.00084
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_234505_X/X/09_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05781070954750392,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 3.928611167992079e-05,
        "prominence": 10.105296799142474
      },
      {
        "freq_hz": 334.07386836989696,
        "magnitude": 3.2046205523585195e-05,
        "prominence": 8.243025442185992
      },
      {
        "freq_hz": 48.0422104970841,
        "magnitude": 2.846832432240523e-05,
        "prominence": 7.322711623792122
      },
      {
        "freq_hz": 332.1299638989166,
        "magnitude": 2.8036229981081373e-05,
        "prominence": 7.211566962801423
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 2.723350004081903e-05,
        "prominence": 7.0050862511952685
      }
    ],
    "ring_score": 0.35500671068047923,
    "rms": 0.0005490223007419803,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 5.7600841902599716e-05,
      "lag_per_speed": 2.0852154768309776e-06,
      "legs": 6,
      "loop_peak": 0.002009698786108004,
      "loop_rms": 0.0005468109328563668,
      "loop_score": 0.0031033206518207377,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0008633922114341426,
      "move_score": 0.003710427000993285,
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

**[    39.3s | verify | ok]** verify: peak=0.00198 rms=0.00055 score=0.00308 stable dom=36.9Hz tq=20% lag=+0.00006 over=0.00084

**[    39.3s | finalize | result]** campaign status: no_change
```json
{
  "baseline_score": 0.0030068819893332814,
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
  "final_score": 0.0030816871796089606,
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
  "improvement_pct": -2.487799339682958,
  "measurements": 8,
  "notch_applied": false,
  "preset": null,
  "reason": "no meaningful improvement found beyond the baseline"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-09T23:45:45
**[    39.9s | finalize | ferr-window]** 6065 restored to its value before the run

