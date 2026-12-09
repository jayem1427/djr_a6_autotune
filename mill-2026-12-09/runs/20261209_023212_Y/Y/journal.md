# DJR A6 Autotune tune: axis Y

- started: 2026-12-09T02:32:12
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_023213_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +12.6% mean, 20.5% peak; back torque -10.9% mean, 15.9% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.17690529804500005,
  "legs": {
    "back": {
      "ferr_peak": 0.0138092041015625,
      "torque_mean_pct": -10.8945523193096,
      "torque_peak_pct": 15.9
    },
    "out": {
      "ferr_peak": 0.0069427490234375,
      "torque_mean_pct": 12.60151024811219,
      "torque_peak_pct": 20.5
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

**[     8.2s | measure | measurement]** warmup_1: peak=0.04875 rms=0.00785 score=0.06446 stable dom=36.9Hz tq=45% lag=+0.00422 over=0.01045
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02957747255127115,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0487518310546875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009040336635906413,
        "prominence": 228.77672162718258
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.000606052887091494,
        "prominence": 153.36905938965563
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000598416516287851,
        "prominence": 151.43658281500228
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005220578422908149,
        "prominence": 132.11309099340687
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0004722675023125035,
        "prominence": 119.51303946026077
      }
    ],
    "ring_score": 0.11094099587625648,
    "rms": 0.00785221890525956,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.1256035998376666
    },
    "tracking": {
      "cruise_lag": 0.004222141711460559,
      "lag_per_speed": 8.468882964887668e-05,
      "legs": 6,
      "loop_peak": 0.0448318326272097,
      "loop_rms": 0.007593427553705556,
      "loop_score": 0.06001868773462082,
      "move_peak": 0.0487518310546875,
      "move_rms": 0.012210081104997612,
      "move_score": 0.07317199326468272,
      "overshoot": 0.0104522705078125,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04875 rms=0.00785 score=0.06446 stable dom=36.9Hz tq=45% lag=+0.00422 over=0.01045

**[    11.8s | measure | measurement]** baseline_1: peak=0.04868 rms=0.00790 score=0.06447 stable dom=36.9Hz tq=45% lag=+0.00424 over=0.01038
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02973988659672948,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.048675537109375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008598838317394566,
        "prominence": 220.67043543412606
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006087757733398236,
        "prominence": 156.22902771981663
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005729478623084621,
        "prominence": 147.03457559016988
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005128475433430214,
        "prominence": 131.61113923016148
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0004887233632068856,
        "prominence": 125.42019443199788
      }
    ],
    "ring_score": 0.11112986347128997,
    "rms": 0.007898357019753466,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.12702149893146802
    },
    "tracking": {
      "cruise_lag": 0.004239204602363782,
      "lag_per_speed": 8.56569810326212e-05,
      "legs": 6,
      "loop_peak": 0.04471072578369594,
      "loop_rms": 0.007635111695204562,
      "loop_score": 0.05998094917410507,
      "move_peak": 0.048675537109375,
      "move_rms": 0.012292895263432264,
      "move_score": 0.07326132763623952,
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.04860 rms=0.00793 score=0.06445 stable dom=36.9Hz tq=45% lag=+0.00421 over=0.01076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029503850650779224,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0485992431640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008328240467668765,
        "prominence": 208.1098893968444
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006181068106181106,
        "prominence": 154.45536244125574
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006019779084966418,
        "prominence": 150.42499846506888
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0004992177154480647,
        "prominence": 124.74681050596932
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0004822535148077325,
        "prominence": 120.50771830795833
      }
    ],
    "ring_score": 0.11101166333822232,
    "rms": 0.00792591757977628,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.12327558109933702
    },
    "tracking": {
      "cruise_lag": 0.004208013203069356,
      "lag_per_speed": 8.590462880066857e-05,
      "legs": 6,
      "loop_peak": 0.04462296894693319,
      "loop_rms": 0.007662073985148247,
      "loop_score": 0.05994711691722968,
      "move_peak": 0.0485992431640625,
      "move_rms": 0.012326835599278916,
      "move_score": 0.07325291436262032,
      "overshoot": 0.0107574462890625,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.04906 rms=0.00792 score=0.06489 stable dom=36.9Hz tq=45% lag=+0.00420 over=0.01076
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03004007337252973,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0490570068359375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008212420956274912,
        "prominence": 205.90088142298768
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005993944757747021,
        "prominence": 150.2794992355838
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.000585992949589112,
        "prominence": 146.91948387748423
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005140163944247148,
        "prominence": 128.87360407048766
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005025039225825205,
        "prominence": 125.98721026251567
      }
    ],
    "ring_score": 0.11128947970894687,
    "rms": 0.00791623082171666,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 23.43749999999998,
      "ratio": 0.1292402725983347
    },
    "tracking": {
      "cruise_lag": 0.004201057629707532,
      "lag_per_speed": 8.567002378054764e-05,
      "legs": 6,
      "loop_peak": 0.045091591799573415,
      "loop_rms": 0.007653518931781797,
      "loop_score": 0.06039862966313701,
      "move_peak": 0.0490570068359375,
      "move_rms": 0.01230572127072111,
      "move_score": 0.07366844937737972,
      "overshoot": 0.0107574462890625,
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

**[    19.1s | baseline | noise]** baseline spread 0.7% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.06447225114888193,
    0.06445107832361506,
    0.06488946847937083
  ],
  "spread_pct": 0.6799671919992648
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00006 mm, torque rms 0.29% (about mean -2.9%)
```json
{
  "ferr_peak": 0.000152587890625,
  "ferr_rms": 6.193452069885988e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.88,
  "torque_peak_pct": 3.8000000000000003,
  "torque_rms_pct": 0.289965515191031
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00424 mm at 46.9165 mm/s, limit 100%, may end a move 0.01444 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | start]** serval sweep: factory position gain and integral, then speed gain over 50, 65, 80, 100 Hz

**[    20.7s | speed | write]** SDO write pos_gain_rad_s=40, integral_ms=31.84, speed_gain_hz=50
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s",
    "integral_ms",
    "speed_gain_hz"
  ]
}
```

**[    24.3s | measure | measurement]** sweep_50hz: peak=0.13092 rms=0.03809 score=0.20709 stable dom=36.9Hz tq=35% lag=+0.05712 over=0.05081
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/06_sweep_50hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0006792380701818253,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.13092041015625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0005319679974874129,
        "prominence": 145.96525445485034
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0004042730472250291,
        "prominence": 110.92738376397416
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0004040792736977723,
        "prominence": 110.8742147719554
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.000402849110269506,
        "prominence": 110.53667356895814
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0003706431004705458,
        "prominence": 101.69975398453923
      }
    ],
    "ring_score": 0.03200469541280445,
    "rms": 0.03808658301861727,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.008400338608464555
    },
    "tracking": {
      "cruise_lag": 0.05711634274561521,
      "lag_per_speed": 0.0009628794937948562,
      "legs": 6,
      "loop_peak": 0.08574545052409521,
      "loop_rms": 0.030559402776308562,
      "loop_score": 0.14686425607671233,
      "move_peak": 0.13092041015625,
      "move_rms": 0.049154110596751004,
      "move_score": 0.22922863134975202,
      "overshoot": 0.050811767578125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 50.0,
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

**[    24.3s | speed | clean]** 50 Hz clean (sweep_50hz: peak=0.13092 rms=0.03809 score=0.20709 stable dom=36.9Hz tq=35% lag=+0.05712 over=0.05081)

**[    24.9s | speed | write]** SDO write pos_gain_rad_s=40, integral_ms=31.84, speed_gain_hz=65
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s",
    "integral_ms",
    "speed_gain_hz"
  ]
}
```

**[    28.5s | measure | measurement]** sweep_65hz: peak=0.10124 rms=0.03019 score=0.16162 stable dom=36.9Hz tq=37% lag=+0.04472 over=0.04318
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/07_sweep_65hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.000817070475370847,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.1012420654296875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004637986445833289,
        "prominence": 119.14086894831013
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0003372113652945648,
        "prominence": 86.6230540982581
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00033689985095807277,
        "prominence": 86.54303211205143
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00033594155117779695,
        "prominence": 86.29686350015821
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00031426147990802985,
        "prominence": 80.72767402513966
      }
    ],
    "ring_score": 0.03256980424046327,
    "rms": 0.030188781110733195,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.008205684150947024
    },
    "tracking": {
      "cruise_lag": 0.04472053288734197,
      "lag_per_speed": 0.0007592357593997096,
      "legs": 6,
      "loop_peak": 0.06562136210886471,
      "loop_rms": 0.02429202187559844,
      "loop_score": 0.11420540586006159,
      "move_peak": 0.1012420654296875,
      "move_rms": 0.03901538317491485,
      "move_score": 0.1792728317795172,
      "overshoot": 0.043182373046875,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 65.0,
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

**[    28.6s | speed | clean]** 65 Hz clean (sweep_65hz: peak=0.10124 rms=0.03019 score=0.16162 stable dom=36.9Hz tq=37% lag=+0.04472 over=0.04318)

**[    29.2s | speed | write]** SDO write pos_gain_rad_s=40, integral_ms=31.84, speed_gain_hz=80
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s",
    "integral_ms",
    "speed_gain_hz"
  ]
}
```

**[    32.8s | measure | measurement]** sweep_80hz: peak=0.08492 rms=0.02528 score=0.13548 stable dom=36.9Hz tq=39% lag=+0.03712 over=0.03738
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/08_sweep_80hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009192732903956721,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0849151611328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003844710160999907,
        "prominence": 96.09913973503802
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002934938921081179,
        "prominence": 73.35926342427578
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00028580001294127686,
        "prominence": 71.43616613424115
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00028326801003589685,
        "prominence": 70.80328799564474
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00026638022488605133,
        "prominence": 66.58215933582339
      }
    ],
    "ring_score": 0.03281144753445952,
    "rms": 0.025281094615445192,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.007764207026118423
    },
    "tracking": {
      "cruise_lag": 0.03711765647953392,
      "lag_per_speed": 0.0006365671493469213,
      "legs": 6,
      "loop_peak": 0.05504964269543483,
      "loop_rms": 0.02032974024686761,
      "loop_score": 0.09570912318917005,
      "move_peak": 0.0849151611328125,
      "move_rms": 0.03286328279469954,
      "move_score": 0.1506417267222116,
      "overshoot": 0.037384033203125,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 80.0,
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

**[    32.8s | speed | clean]** 80 Hz clean (sweep_80hz: peak=0.08492 rms=0.02528 score=0.13548 stable dom=36.9Hz tq=39% lag=+0.03712 over=0.03738)

**[    33.4s | speed | write]** SDO write pos_gain_rad_s=40, integral_ms=31.84, speed_gain_hz=100
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s",
    "integral_ms",
    "speed_gain_hz"
  ]
}
```

**[    37.0s | measure | measurement]** sweep_100hz: peak=0.07050 rms=0.02110 score=0.11269 stable dom=36.9Hz tq=41% lag=+0.03055 over=0.03258
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/09_sweep_100hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009961756765414658,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.07049560546875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00033345101694166917,
        "prominence": 78.5103566812288
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002468605566921092,
        "prominence": 58.122810762980954
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002417031747827894,
        "prominence": 56.90851579109655
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00023615739515611366,
        "prominence": 55.60277337483644
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023525261488558784,
        "prominence": 55.38974471950759
      }
    ],
    "ring_score": 0.03284630808909338,
    "rms": 0.021096764874960504,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.006923452691595523
    },
    "tracking": {
      "cruise_lag": 0.030553225438479346,
      "lag_per_speed": 0.000529321957822464,
      "legs": 6,
      "loop_peak": 0.04566165871721843,
      "loop_rms": 0.016997734506628566,
      "loop_score": 0.07965712773047556,
      "move_peak": 0.07049560546875,
      "move_rms": 0.02759955525663631,
      "move_score": 0.12569471598202261,
      "overshoot": 0.0325775146484375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    37.0s | speed | clean]** 100 Hz clean (sweep_100hz: peak=0.07050 rms=0.02110 score=0.11269 stable dom=36.9Hz tq=41% lag=+0.03055 over=0.03258)

**[    37.6s | speed | write]** SDO write pos_gain_rad_s=40, integral_ms=31.84, speed_gain_hz=100
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s",
    "integral_ms",
    "speed_gain_hz"
  ]
}
```

**[    37.6s | speed | pick]** highest clean step: 100 Hz

**[    37.6s | position | skip]** serval sweep tunes only the speed gain

**[    37.6s | integral | skip]** serval sweep tunes only the speed gain

**[    37.6s | feedforward | start]** speed FF trim from 100% (lag +0.03055 mm at 46.9165 mm/s, limit 100%, may end a move 0.01338 mm past the target)

**[    38.2s | feedforward | write]** SDO write speed_ff_pct=90
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    41.9s | measure | measurement]** sff_90pct: peak=0.16647 rms=0.06972 score=0.30592 stable dom=36.9Hz tq=40% lag=+0.14037 over=0.00832
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/10_sff_90pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.668895860096825e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.166473388671875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004289303090438479,
        "prominence": 106.00319661277724
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003133587025432922,
        "prominence": 77.44154109805689
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00025989955195440646,
        "prominence": 64.22997564991219
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002522324479092358,
        "prominence": 62.33517474539565
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023386048580639304,
        "prominence": 57.7948411063684
      }
    ],
    "ring_score": 0.01614332394935284,
    "rms": 0.06972479653585013,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.0011039636305463637
    },
    "tracking": {
      "cruise_lag": 0.14037259963163284,
      "lag_per_speed": 0.002906255887126337,
      "legs": 6,
      "loop_peak": 0.048031510265532956,
      "loop_rms": 0.012419889593733826,
      "loop_score": 0.07287128945300061,
      "move_peak": 0.166473388671875,
      "move_rms": 0.11119457190073578,
      "move_score": 0.38886253247334657,
      "overshoot": 0.0083160400390625,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    41.9s | feedforward | reduce]** 90%: past target 0.00832 (was 0.03258, allowed 0.01338)

**[    42.5s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    46.1s | measure | measurement]** sff_filter_636hz: peak=0.16670 rms=0.06973 score=0.30617 stable dom=36.9Hz tq=40% lag=+0.13995 over=0.00717
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/11_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.625849230358211e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.1667022705078125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00044375634277035324,
        "prominence": 109.27930572800032
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003107981824225492,
        "prominence": 76.53706848363194
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002577218976130461,
        "prominence": 63.46651828395689
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002520194790425891,
        "prominence": 62.06224237330814
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023144410089174014,
        "prominence": 56.995355835126446
      }
    ],
    "ring_score": 0.016097474008454897,
    "rms": 0.06973171778051482,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.0011997569039998472
    },
    "tracking": {
      "cruise_lag": 0.1399493964648994,
      "lag_per_speed": 0.002901935074339934,
      "legs": 6,
      "loop_peak": 0.049777840685606756,
      "loop_rms": 0.013007897534945965,
      "loop_score": 0.07579363575549869,
      "move_peak": 0.1667022705078125,
      "move_rms": 0.11123880799518046,
      "move_score": 0.3891798864981734,
      "overshoot": 0.007171630859375,
      "v_cruise": 46.91652478142845
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 636.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    46.1s | feedforward | stall]** filter 636 Hz: error while moving -0.1%, lag +0.13995, past target 0.00717 (allowed 0.01338) - back to 318 Hz

**[    46.7s | feedforward | write]** SDO write speed_ff_filter_hz=318
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    47.3s | feedforward | write]** SDO write speed_ff_filter_hz=159
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    50.9s | measure | measurement]** sff_filter_159hz: peak=0.16953 rms=0.07018 score=0.30989 stable dom=36.9Hz tq=40% lag=+0.14167 over=0.01053
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/12_sff_filter_159hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.602977819389055e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.169525146484375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00041299244650013135,
        "prominence": 104.30462520631666
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003203006694655368,
        "prominence": 80.8945576730409
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002520659947029071,
        "prominence": 63.661331647952466
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002408842653322596,
        "prominence": 60.83729430526591
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023832057832588318,
        "prominence": 60.18981415251132
      }
    ],
    "ring_score": 0.016388612181357034,
    "rms": 0.07018103159585025,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.0009648419855746179
    },
    "tracking": {
      "cruise_lag": 0.14166524946859418,
      "lag_per_speed": 0.0029309172894012893,
      "legs": 6,
      "loop_peak": 0.03971896787043536,
      "loop_rms": 0.01174120850572885,
      "loop_score": 0.06320138488189306,
      "move_peak": 0.169525146484375,
      "move_rms": 0.11180803210869354,
      "move_score": 0.3931412107017621,
      "overshoot": 0.010528564453125,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 159.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    50.9s | feedforward | stall]** filter 159 Hz: error while moving -1.1%, lag +0.14167, past target 0.01053 (allowed 0.01338) - back to 318 Hz

**[    51.5s | feedforward | write]** SDO write speed_ff_filter_hz=318
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    51.5s | feedforward | start]** torque FF 125% (search 50-200%)

**[    52.1s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    55.7s | measure | measurement]** ff_143.8pct: peak=0.16739 rms=0.07007 score=0.30753 stable dom=36.9Hz tq=41% lag=+0.14092 over=0.00946
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/13_ff_143.8pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.395939976410631e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.167388916015625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00043090572521887273,
        "prominence": 106.12393090778968
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00028887388001288996,
        "prominence": 71.14417351494122
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002449239142829143,
        "prominence": 60.320128129703946
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00024066237288370224,
        "prominence": 59.270591076602706
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023677894622196327,
        "prominence": 58.31417653250139
      }
    ],
    "ring_score": 0.016223920589046013,
    "rms": 0.07007054135916002,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.0010808171298278325
    },
    "tracking": {
      "cruise_lag": 0.14091513435385505,
      "lag_per_speed": 0.0029115535410821278,
      "legs": 6,
      "loop_peak": 0.050285435043875185,
      "loop_rms": 0.013616541326465092,
      "loop_score": 0.07751851769680537,
      "move_peak": 0.167388916015625,
      "move_rms": 0.11168308587260803,
      "move_score": 0.39075508776084106,
      "overshoot": 0.00946044921875,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    55.7s | feedforward | stall]** 143.8% no better - back to 125%

**[    56.3s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    56.9s | feedforward | write]** SDO write torque_ff_pct=108.7
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    60.5s | measure | measurement]** ff_108.7pct: peak=0.16945 rms=0.06981 score=0.30906 stable dom=36.9Hz tq=40% lag=+0.14038 over=0.00702
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/14_ff_108.7pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.831828555800578e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.1694488525390625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004544740691950074,
        "prominence": 110.94856801871494
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003285614853379212,
        "prominence": 80.21013469242135
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002652522727474841,
        "prominence": 64.75476120600251
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00025642010324113465,
        "prominence": 62.5986061563564
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00024251958760135517,
        "prominence": 59.20514014918244
      }
    ],
    "ring_score": 0.0161643969258348,
    "rms": 0.06980626403503574,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.0012605218556907608
    },
    "tracking": {
      "cruise_lag": 0.14038053333249867,
      "lag_per_speed": 0.002916819295097964,
      "legs": 6,
      "loop_peak": 0.04458078908537423,
      "loop_rms": 0.01146033972869402,
      "loop_score": 0.06750146854276227,
      "move_peak": 0.1694488525390625,
      "move_rms": 0.11138775351249638,
      "move_score": 0.39222435956405527,
      "overshoot": 0.00701904296875,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    60.5s | feedforward | stall]** 108.7% no better - back to 125%

**[    61.1s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    65.8s | rest | standstill]** verify: rest FERR rms 0.00014 mm, torque rms 0.42% (about mean -1.7%)
```json
{
  "ferr_peak": 0.0003814697265625,
  "ferr_rms": 0.00014228360575169568,
  "n": 1000.0,
  "torque_mean_pct": -1.6772000000000002,
  "torque_peak_pct": 3.3000000000000003,
  "torque_rms_pct": 0.4200954177326861
}
```

**[    65.8s | measure | measurement]** verify: peak=0.16876 rms=0.07002 score=0.30881 stable dom=36.9Hz tq=40% lag=+0.14075 over=0.00824
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023212_Y/Y/15_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 8.591736509329374e-05,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.16876220703125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004500441189054637,
        "prominence": 113.393835868775
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00032111667815191313,
        "prominence": 80.90907172755018
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002557997636777784,
        "prominence": 64.4517175078172
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0002494671246868632,
        "prominence": 62.85613566108967
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.00023786316600488992,
        "prominence": 59.93238367559127
      }
    ],
    "ring_score": 0.016177244277572635,
    "rms": 0.07002222882456316,
    "sensitivity": "|S| n/a (only 1 coherent bins (the move did not excite enough frequencies))",
    "serval_psd": {
      "detected": false,
      "peak_hz": 20.507812499999982,
      "ratio": 0.001171434220588595
    },
    "tracking": {
      "cruise_lag": 0.1407471137848335,
      "lag_per_speed": 0.0029189180476024046,
      "legs": 6,
      "loop_peak": 0.045818066701997284,
      "loop_rms": 0.012438308078045034,
      "loop_score": 0.07069468285808736,
      "move_peak": 0.16876220703125,
      "move_rms": 0.11167602337568863,
      "move_score": 0.39211425378262726,
      "overshoot": 0.00823974609375,
      "v_cruise": 46.91652478142889
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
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

**[    65.8s | verify | ok]** verify: peak=0.16876 rms=0.07002 score=0.30881 stable dom=36.9Hz tq=40% lag=+0.14075 over=0.00824

**[    65.8s | finalize | result]** campaign status: no_change
```json
{
  "baseline_score": 0.06447225114888193,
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
  "final_score": 0.3088066646803763,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 31.84,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 40.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 90.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 100.0,
    "torque_ff_pct": 125.0
  },
  "improvement_pct": -378.9760853351738,
  "measurements": 14,
  "notch_applied": false,
  "preset": null,
  "reason": "no meaningful improvement found beyond the baseline"
}
```


---

**FINAL STATUS: NO_CHANGE** 2026-12-09T02:33:18
**[    66.4s | finalize | ferr-window]** 6065 restored to its value before the run

