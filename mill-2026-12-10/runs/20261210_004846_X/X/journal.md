# DJR A6 Autotune tune: axis X

- started: 2026-12-10T00:48:46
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
    "pos_gain_max_rad_s": 250.0,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "profile": "conservative",
    "rescue_max_steps": 3,
    "resonance_vs_rms": 0.1,
    "rest_capture_s": 1.0,
    "rest_ferr_rms_max": 0.002,
    "rest_noise_floor_pct": 0.9,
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
    "torque_filter_max_hz": 1000.0,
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_ff_source": 0.0,
    "torque_filter_hz": 320.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261210_004846_pre_one_click

**[     4.0s | sweep | ok]** travel check passed: the test stroke is free; out torque +7.4% mean, 10.9% peak; back torque -6.1% mean, 10.0% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.24064807537578134,
  "legs": {
    "back": {
      "ferr_peak": 0.1247406005859375,
      "torque_mean_pct": -6.0741100323624595,
      "torque_peak_pct": 10.0
    },
    "out": {
      "ferr_peak": 0.1024627685546875,
      "torque_mean_pct": 7.380312837108955,
      "torque_peak_pct": 10.9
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

**[     4.6s | baseline | stimulus]** speed feedforward is 0%: at F2824.3 the axis would trail by about 0.735 mm (speed / position gain), too close to the 0.8 mm abort limit. Test speed lowered to F1843.2 for this run
```json
{
  "expected_lag": 0.7354935845859377,
  "feed": 1843.2,
  "feed_before": 2824.295364810001
}
```

**[     8.7s | measure | measurement]** warmup_1: peak=0.48164 rms=0.28232 score=1.04628 stable dom=29.6Hz tq=15% lag=+0.47239 over=0.00160 noise=0.39%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 29.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 1.5702286022112015e-06,
    "ms": 1.502159306001351,
    "n_samples": 4051,
    "peak_abs": 0.4816436767578125,
    "peaks": [
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00045697565913068914,
        "prominence": 151.06439558602196
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00042875927514020675,
        "prominence": 141.73678500550676
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00038364807141433993,
        "prominence": 126.82418169974281
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00028099471369777835,
        "prominence": 92.88962276102875
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.00027270819242350707,
        "prominence": 90.15031202795859
      }
    ],
    "rest_noise_pct": 0.3884459095784199,
    "ring_score": 0.011933092477075415,
    "rms": 0.28908374697533873,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 1.50 @ 23 Hz (GM>=9.5 dB, PM>=39 deg, bw~12 Hz; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.4723907610692015,
      "lag_per_speed": 0.015441390734298819,
      "legs": 4,
      "loop_peak": 0.18033096351418348,
      "loop_rms": 0.04494577449042942,
      "loop_score": 0.2702225124950423,
      "move_peak": 0.4816436767578125,
      "move_rms": 0.4261424359491535,
      "move_score": 1.3339285486561194,
      "overshoot": 0.0016021728515625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[     8.7s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.48164 rms=0.28232 score=1.04628 stable dom=29.6Hz tq=15% lag=+0.47239 over=0.00160 noise=0.39%

**[    12.8s | measure | measurement]** baseline_1: peak=0.48195 rms=0.28232 score=1.04658 stable dom=29.6Hz tq=15% lag=+0.47236 over=0.00160 noise=0.37%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 29.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 1.536216096578414e-06,
    "ms": 1.492320737295024,
    "n_samples": 4051,
    "peak_abs": 0.4819488525390625,
    "peaks": [
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00044993579362440886,
        "prominence": 146.60210699166157
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00043724775899239626,
        "prominence": 142.46797799593878
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0003996892758044629,
        "prominence": 130.23033687295163
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00027493573930289605,
        "prominence": 89.58202312475045
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.00026661202821885423,
        "prominence": 86.86991708606303
      }
    ],
    "rest_noise_pct": 0.3700242146281456,
    "ring_score": 0.011952641157524747,
    "rms": 0.28925274465007156,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 1.49 @ 23 Hz (GM>=9.6 dB, PM>=39 deg, bw~12 Hz; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.4723617133744266,
      "lag_per_speed": 0.015440899024150325,
      "legs": 4,
      "loop_peak": 0.18224219534078512,
      "loop_rms": 0.04500501125506576,
      "loop_score": 0.27225221785091663,
      "move_peak": 0.4819488525390625,
      "move_rms": 0.42614522685696693,
      "move_score": 1.3342393062529965,
      "overshoot": 0.0016021728515625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    16.9s | measure | measurement]** baseline_2: peak=0.48126 rms=0.28231 score=1.04588 stable dom=29.6Hz tq=15% lag=+0.47236 over=0.00160 noise=0.38%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 29.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 1.4860249177328492e-06,
    "ms": 1.5161775550601184,
    "n_samples": 4051,
    "peak_abs": 0.48126220703125,
    "peaks": [
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00042863020948703345,
        "prominence": 145.60978465385026
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0004017379295819073,
        "prominence": 136.47421977959016
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0003981308398944768,
        "prominence": 135.24885688871402
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.0002801719134359546,
        "prominence": 95.17708056622789
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00026615158584248597,
        "prominence": 90.41424109183671
      }
    ],
    "rest_noise_pct": 0.37778451006756586,
    "ring_score": 0.011952960395587572,
    "rms": 0.2892529486689015,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 1.52 @ 23 Hz (GM>=9.4 dB, PM>=39 deg, bw~12 Hz; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.47236145089525694,
      "lag_per_speed": 0.015440546681329593,
      "legs": 4,
      "loop_peak": 0.1821753483322803,
      "loop_rms": 0.0449961508521257,
      "loop_score": 0.2721676500365317,
      "move_peak": 0.48126220703125,
      "move_rms": 0.4261334611593006,
      "move_score": 1.3335291293498512,
      "overshoot": 0.0016021728515625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    21.0s | measure | measurement]** baseline_3: peak=0.48157 rms=0.28231 score=1.04618 stable dom=26.9Hz tq=15% lag=+0.47234 over=0.00160 noise=0.38%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 1.5328078683851674e-06,
    "ms": 1.5114290066201819,
    "n_samples": 4051,
    "peak_abs": 0.4815673828125,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00044223618223802164,
        "prominence": 149.92547515977196
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00042174279777847036,
        "prominence": 142.9778744745878
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0003910901514352822,
        "prominence": 132.58611379899145
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.00027473006117090395,
        "prominence": 93.13809366134612
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.0002661048728245518,
        "prominence": 90.21401030248298
      }
    ],
    "rest_noise_pct": 0.3782540687305919,
    "ring_score": 0.011951265487273,
    "rms": 0.2892486277885241,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 1.51 @ 23 Hz (GM>=9.4 dB, PM>=39 deg, bw~12 Hz; 5 coherent bins)",
    "tracking": {
      "cruise_lag": 0.47233914016583645,
      "lag_per_speed": 0.01544009733418045,
      "legs": 4,
      "loop_peak": 0.18171446892811177,
      "loop_rms": 0.04503418915917051,
      "loop_score": 0.2717828472464528,
      "move_peak": 0.4815673828125,
      "move_rms": 0.42612995751847504,
      "move_score": 1.33382729784945,
      "overshoot": 0.0016021728515625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    21.0s | baseline | noise]** baseline spread 0.1% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    1.0465833566966358,
    1.0458813296140557,
    1.0461826222850044
  ],
  "spread_pct": 0.0671036841585876
}
```

**[    21.0s | baseline | rest-noise]** torque noise at standstill 0.38% of rated -> a step louder than 1.13% is refused
```json
{
  "limit_pct": 1.1333535302026976,
  "rest_noise_pct": 0.37778451006756586
}
```

**[    22.1s | rest | standstill]** baseline: rest FERR rms 0.00028 mm, torque rms 0.35% (about mean -2.2%)
```json
{
  "ferr_peak": 0.000762939453125,
  "ferr_rms": 0.00027522981290693506,
  "n": 1000.0,
  "torque_mean_pct": -2.2453000000000003,
  "torque_peak_pct": 3.9000000000000004,
  "torque_rms_pct": 0.3538614276803846
}
```

**[    22.7s | speed_ff | write]** SDO write speed_ff_pct=0, speed_ff_source=1
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct",
    "speed_ff_source"
  ]
}
```

**[    22.7s | speed_ff | switch-on]** speed FF was off: source set to 1 at 0% (no effect yet)

**[    22.7s | speed_ff | start]** speed FF first pass from 0% (lag +0.47234 mm at 30.6649 mm/s, limit 100%, may end a move 0.12269 mm past the target)

**[    23.3s | speed_ff | write]** SDO write speed_ff_pct=25
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    27.4s | measure | measurement]** sff_25pct: peak=0.36163 rms=0.21254 score=0.78671 stable dom=26.9Hz tq=16% lag=+0.35506 over=0.00168 noise=0.37%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/06_sff_25pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 2.3646121854041383e-06,
    "ms": 1.084215423194444,
    "n_samples": 4051,
    "peak_abs": 0.36163330078125,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0004829274861263056,
        "prominence": 160.73993680560275
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0004150426176105108,
        "prominence": 138.14480650392508
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0004099462184426577,
        "prominence": 136.44849618051023
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.0002831530504757619,
        "prominence": 94.24604054920951
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00027002588538184425,
        "prominence": 89.87673097737625
      }
    ],
    "rest_noise_pct": 0.36599505131152593,
    "ring_score": 0.012048021556208884,
    "rms": 0.21756895832281195,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 1.08 @ 20 Hz (GM>=22.2 dB, PM>=55 deg, bw~16 Hz; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.35506204727592816,
      "lag_per_speed": 0.01165807183146927,
      "legs": 4,
      "loop_peak": 0.12766998882097105,
      "loop_rms": 0.029893870756944968,
      "loop_score": 0.187457730334861,
      "move_peak": 0.36163330078125,
      "move_rms": 0.32083451741017094,
      "move_score": 1.003302335601592,
      "overshoot": 0.001678466796875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 25.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    27.4s | speed_ff | accept]** 25% accepted: error while moving +24.8%, lag +0.35506, past target 0.00168 (allowed 0.12269)

**[    28.0s | speed_ff | write]** SDO write speed_ff_pct=50
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    32.0s | measure | measurement]** sff_50pct: peak=0.24422 rms=0.14311 score=0.53043 stable dom=26.9Hz tq=16% lag=+0.23805 over=0.00160 noise=0.36%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/07_sff_50pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 5.129050891082723e-06,
    "ms": 0.9286325430131908,
    "n_samples": 4051,
    "peak_abs": 0.2442169189453125,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0005201694072371313,
        "prominence": 175.24702370989775
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00042343732161790844,
        "prominence": 142.65762136103598
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0003802560517978411,
        "prominence": 128.1096896474528
      },
      {
        "freq_hz": 32.090841767468355,
        "magnitude": 0.00027266529424869844,
        "prominence": 91.86196001004834
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00024451885195528317,
        "prominence": 82.37931806433548
      }
    ],
    "rest_noise_pct": 0.36384297644851366,
    "ring_score": 0.012662479641744911,
    "rms": 0.14637978014931008,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.93 @ 20 Hz (GM>=inf dB, PM>=180 deg, bw~16 Hz; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.23804507124314614,
      "lag_per_speed": 0.007878373848414343,
      "legs": 4,
      "loop_peak": 0.07309138725582472,
      "loop_rms": 0.016037082920294283,
      "loop_score": 0.10516555309641329,
      "move_peak": 0.2442169189453125,
      "move_rms": 0.2160287978543321,
      "move_score": 0.6762745146539767,
      "overshoot": 0.0016021728515625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 50.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    32.1s | speed_ff | accept]** 50% accepted: error while moving +32.6%, lag +0.23805, past target 0.00160 (allowed 0.12269)

**[    32.7s | speed_ff | write]** SDO write speed_ff_pct=75
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    36.7s | measure | measurement]** sff_75pct: peak=0.15793 rms=0.07460 score=0.30713 stable dom=26.9Hz tq=16% lag=+0.12121 over=0.00145 noise=0.37%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/08_sff_75pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 2.143742885752992e-05,
    "ms": 0.8642887076223578,
    "n_samples": 4051,
    "peak_abs": 0.1583099365234375,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0005306878061629217,
        "prominence": 185.25681512544674
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.000428079749109039,
        "prominence": 149.43756012229576
      },
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00040788237870139103,
        "prominence": 142.3868978078858
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00034663390784694443,
        "prominence": 121.00578350673098
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00028315677027966407,
        "prominence": 98.84666810511573
      }
    ],
    "rest_noise_pct": 0.3722358679762379,
    "ring_score": 0.016264058342186017,
    "rms": 0.07608869712759506,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.86 @ 20 Hz (GM>=inf dB, PM>=180 deg, bw~20 Hz; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 0.1212050061707103,
      "lag_per_speed": 0.0040978083254555545,
      "legs": 4,
      "loop_peak": 0.04760960081602095,
      "loop_rms": 0.009726385195594007,
      "loop_score": 0.06706237120720895,
      "move_peak": 0.157928466796875,
      "move_rms": 0.11263013179006207,
      "move_score": 0.38318873037699913,
      "overshoot": 0.0014495849609375,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 75.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    36.8s | speed_ff | accept]** 75% accepted: error while moving +43.3%, lag +0.12121, past target 0.00145 (allowed 0.12269)

**[    37.4s | speed_ff | write]** SDO write speed_ff_pct=100
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_pct"
  ]
}
```

**[    41.4s | measure | measurement]** sff_100pct: peak=0.05287 rms=0.01344 score=0.07975 stable dom=28.6Hz tq=17% lag=+0.00008 over=0.02541 noise=0.31%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/09_sff_100pct.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010457762399086255,
    "ms": 0.8929804962334262,
    "n_samples": 4051,
    "peak_abs": 0.074920654296875,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.0005804544243910763,
        "prominence": 200.02423802832354
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00040622103878210054,
        "prominence": 139.9835203921531
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0003919790846086983,
        "prominence": 135.07575173390308
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00039060405722013983,
        "prominence": 134.60191814058865
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.0003055749521169802,
        "prominence": 105.30094076181891
      }
    ],
    "rest_noise_pct": 0.3066190053598089,
    "ring_score": 0.04910467527020391,
    "rms": 0.014441706562448583,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.89 @ 23 Hz (GM>=inf dB, PM>=180 deg, bw~23 Hz; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 8.495575791105218e-05,
      "lag_per_speed": 7.85618378674551e-05,
      "legs": 4,
      "loop_peak": 0.050937255173092166,
      "loop_rms": 0.013363264642766649,
      "loop_score": 0.07766378445862546,
      "move_peak": 0.0528717041015625,
      "move_rms": 0.018128892550470954,
      "move_score": 0.08912948920250441,
      "overshoot": 0.0254058837890625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    41.5s | speed_ff | accept]** 100% accepted: error while moving +76.7%, lag +0.00008, past target 0.02541 (allowed 0.12269)

**[    41.5s | speed_ff | done]** speed FF settled at 100%

**[    41.5s | speed | filter]** torque filter 320 Hz follows the speed gain: raised to 6 x the speed gain when needed, never lowered, at most 1000 Hz

**[    41.5s | speed | start]** speed ladder from 40.0 Hz, cap 120.0 Hz

**[    42.1s | speed | write]** SDO write speed_gain_hz=46
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    46.2s | measure | measurement]** speed_46.0hz: peak=0.04845 rms=0.01203 score=0.07251 stable dom=28.6Hz tq=16% lag=+0.00035 over=0.02190 noise=0.31%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/10_speed_46.0hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010610466479944547,
    "ms": 0.7915405594675023,
    "n_samples": 4051,
    "peak_abs": 0.064849853515625,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.0005160167874512435,
        "prominence": 169.27198110043335
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0003416358901124836,
        "prominence": 112.06880345886833
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.0003308573702289221,
        "prominence": 108.53306303648284
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00032279491492456195,
        "prominence": 105.8882890386375
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.0002714604052343379,
        "prominence": 89.04873194398647
      }
    ],
    "rest_noise_pct": 0.3082200502264493,
    "ring_score": 0.0493011773522015,
    "rms": 0.012859415366980256,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.79 @ 23 Hz (GM>=inf dB, PM>=180 deg, bw~23 Hz; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0003452476011503727,
      "lag_per_speed": 8.055983221572453e-05,
      "legs": 4,
      "loop_peak": 0.04651256382553099,
      "loop_rms": 0.011944465368448908,
      "loop_score": 0.0704014945624288,
      "move_peak": 0.0484466552734375,
      "move_rms": 0.01648739183007876,
      "move_score": 0.08142143893359502,
      "overshoot": 0.0218963623046875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 46.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    46.2s | speed | accept]** 46.0 Hz accepted (speed_46.0hz: peak=0.04845 rms=0.01203 score=0.07251 stable dom=28.6Hz tq=16% lag=+0.00035 over=0.02190 noise=0.31%)

**[    46.8s | speed | write]** SDO write speed_gain_hz=52.9
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    50.9s | measure | measurement]** speed_52.9hz: peak=0.04425 rms=0.01084 score=0.06593 stable dom=28.6Hz tq=16% lag=+0.00052 over=0.01930 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/11_speed_52.9hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010388017398217783,
    "ms": 0.7077135546880796,
    "n_samples": 4051,
    "peak_abs": 0.05615234375,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.0004497856613797637,
        "prominence": 149.1530336264889
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.000305161112058989,
        "prominence": 101.1942120804986
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0003006731626510572,
        "prominence": 99.70596706419059
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00028827477552572034,
        "prominence": 95.59454864736777
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00024187197200508496,
        "prominence": 80.20695515973759
      }
    ],
    "rest_noise_pct": 0.2967361304984223,
    "ring_score": 0.049330785413062926,
    "rms": 0.011507955378770618,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.71 @ 23 Hz (GM>=inf dB, PM>=180 deg, bw~23 Hz; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0005181338808952122,
      "lag_per_speed": 8.008719228366656e-05,
      "legs": 4,
      "loop_peak": 0.04232774403734566,
      "loop_rms": 0.010743036349700521,
      "loop_score": 0.0638138167367467,
      "move_peak": 0.04425048828125,
      "move_rms": 0.015049578124056382,
      "move_score": 0.07434964452936277,
      "overshoot": 0.0193023681640625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 52.900000000000006,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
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

**[    50.9s | speed | accept]** 52.9 Hz accepted (speed_52.9hz: peak=0.04425 rms=0.01084 score=0.06593 stable dom=28.6Hz tq=16% lag=+0.00052 over=0.01930 noise=0.30%)

**[    51.5s | speed | write]** SDO write speed_gain_hz=60.835, torque_filter_hz=366
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    55.6s | measure | measurement]** speed_60.8hz: peak=0.04013 rms=0.00980 score=0.05974 stable dom=28.6Hz tq=16% lag=+0.00065 over=0.01755 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/12_speed_60.8hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009826071374982905,
    "ms": 0.6324594006867126,
    "n_samples": 4051,
    "peak_abs": 0.049285888671875,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.0003747966915072151,
        "prominence": 131.64737037929825
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0002457061625742361,
        "prominence": 86.30431090201827
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0002398380769455608,
        "prominence": 84.24314531630024
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00023368337001412813,
        "prominence": 82.08130397314433
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00023255691366573094,
        "prominence": 81.68563608312854
      }
    ],
    "rest_noise_pct": 0.2956140177669919,
    "ring_score": 0.04912735729748439,
    "rms": 0.010356353516777833,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.63 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0006455237712335149,
      "lag_per_speed": 7.807476109730336e-05,
      "legs": 4,
      "loop_peak": 0.03835922664709958,
      "loop_rms": 0.00970077536390867,
      "loop_score": 0.057760777374916916,
      "move_peak": 0.040130615234375,
      "move_rms": 0.013734682527476935,
      "move_score": 0.06759998028932887,
      "overshoot": 0.017547607421875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 60.800000000000004,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 366.0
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

**[    55.6s | speed | accept]** 60.8 Hz accepted (speed_60.8hz: peak=0.04013 rms=0.00980 score=0.05974 stable dom=28.6Hz tq=16% lag=+0.00065 over=0.01755 noise=0.30%)

**[    56.2s | speed | write]** SDO write speed_gain_hz=69.92, torque_filter_hz=420
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    60.3s | measure | measurement]** speed_69.9hz: peak=0.03662 rms=0.00889 score=0.05440 stable dom=28.6Hz tq=16% lag=+0.00072 over=0.01579 noise=0.30%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/13_speed_69.9hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0009010103653734655,
    "ms": 0.5627741935027999,
    "n_samples": 4051,
    "peak_abs": 0.04302978515625,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.0003228613574322534,
        "prominence": 114.70767066839323
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00021833869690902636,
        "prominence": 77.57237824431184
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0002161294628890185,
        "prominence": 76.78747140252713
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00020997332588882864,
        "prominence": 74.60029068439036
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00020269259959493002,
        "prominence": 72.0135607003833
      }
    ],
    "rest_noise_pct": 0.30250650238129945,
    "ring_score": 0.04902590702628432,
    "rms": 0.009332502883028062,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.56 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0007205928137543004,
      "lag_per_speed": 7.517115105878096e-05,
      "legs": 4,
      "loop_peak": 0.03489225831282514,
      "loop_rms": 0.008785125108485144,
      "loop_score": 0.052462508529795435,
      "move_peak": 0.03662109375,
      "move_rms": 0.012540937535344123,
      "move_score": 0.06170296882068825,
      "overshoot": 0.0157928466796875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 69.9,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 420.0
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

**[    60.3s | speed | accept]** 69.9 Hz accepted (speed_69.9hz: peak=0.03662 rms=0.00889 score=0.05440 stable dom=28.6Hz tq=16% lag=+0.00072 over=0.01579 noise=0.30%)

**[    60.9s | speed | write]** SDO write speed_gain_hz=80.385, torque_filter_hz=483
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    65.0s | measure | measurement]** speed_80.4hz: peak=0.03319 rms=0.00808 score=0.04935 stable dom=28.6Hz tq=16% lag=+0.00078 over=0.01457 noise=0.33%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/14_speed_80.4hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008549713513972153,
    "ms": 0.4953155129326765,
    "n_samples": 4051,
    "peak_abs": 0.03814697265625,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00027051327470663196,
        "prominence": 91.02932455961343
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0001915492045767661,
        "prominence": 64.45744568899248
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.0001913310199901883,
        "prominence": 64.38402527896996
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00018988120604560487,
        "prominence": 63.89615427058538
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00018371872066786897,
        "prominence": 61.822441318227845
      }
    ],
    "rest_noise_pct": 0.33148814036571317,
    "ring_score": 0.04879392762637205,
    "rms": 0.008450309896259132,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.50 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0007803505713786554,
      "lag_per_speed": 7.168033528263085e-05,
      "legs": 4,
      "loop_peak": 0.03161206583357564,
      "loop_rms": 0.007974555086613327,
      "loop_score": 0.04756117600680229,
      "move_peak": 0.0331878662109375,
      "move_rms": 0.01144344464060683,
      "move_score": 0.05607475549215116,
      "overshoot": 0.0145721435546875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 80.4,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 483.0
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

**[    65.0s | speed | accept]** 80.4 Hz accepted (speed_80.4hz: peak=0.03319 rms=0.00808 score=0.04935 stable dom=28.6Hz tq=16% lag=+0.00078 over=0.01457 noise=0.33%)

**[    65.6s | speed | write]** SDO write speed_gain_hz=92.46, torque_filter_hz=555
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    69.7s | measure | measurement]** speed_92.5hz: peak=0.03014 rms=0.00737 score=0.04488 stable dom=28.6Hz tq=16% lag=+0.00081 over=0.01350 noise=0.38%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/15_speed_92.5hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007841434857880608,
    "ms": 0.4302827909278908,
    "n_samples": 4051,
    "peak_abs": 0.03448486328125,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00022963874210502337,
        "prominence": 77.59826244211254
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00020724425148628152,
        "prominence": 70.03083917389154
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00017333906717785969,
        "prominence": 58.57378551650015
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00016195448714141433,
        "prominence": 54.72677076035201
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.0001614706682902377,
        "prominence": 54.563281351535814
      }
    ],
    "rest_noise_pct": 0.37819807946158246,
    "ring_score": 0.048646614678562135,
    "rms": 0.007703346723733151,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.43 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.000809485759210149,
      "lag_per_speed": 6.799892051211649e-05,
      "legs": 4,
      "loop_peak": 0.028641239210386183,
      "loop_rms": 0.007269327198492262,
      "loop_score": 0.043179893607370706,
      "move_peak": 0.0301361083984375,
      "move_rms": 0.010483287351462669,
      "move_score": 0.05110268310136284,
      "overshoot": 0.0135040283203125,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 92.5,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 555.0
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

**[    69.7s | speed | accept]** 92.5 Hz accepted (speed_92.5hz: peak=0.03014 rms=0.00737 score=0.04488 stable dom=28.6Hz tq=16% lag=+0.00081 over=0.01350 noise=0.38%)

**[    70.4s | speed | write]** SDO write speed_gain_hz=106.375, torque_filter_hz=639
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    74.4s | measure | measurement]** speed_106.4hz: peak=0.02747 rms=0.00675 score=0.04096 stable dom=28.6Hz tq=18% lag=+0.00082 over=0.01259 noise=0.39%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/16_speed_106.4hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0007196071835122818,
    "ms": 0.38639904245678736,
    "n_samples": 4051,
    "peak_abs": 0.030517578125,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00019662876588592696,
        "prominence": 67.77928193213742
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.0001697276297473798,
        "prominence": 58.506276111172255
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00015061067500292427,
        "prominence": 51.9165309155986
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00014936433386343077,
        "prominence": 51.48690859102805
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00014206699939438985,
        "prominence": 48.971467434177306
      }
    ],
    "rest_noise_pct": 0.3903093465816608,
    "ring_score": 0.04842959636493644,
    "rms": 0.0070222584380437774,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.39 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0008151728078859662,
      "lag_per_speed": 6.40017923254735e-05,
      "legs": 4,
      "loop_peak": 0.026058822868910266,
      "loop_rms": 0.006645919693615324,
      "loop_score": 0.039350662256140916,
      "move_peak": 0.0274658203125,
      "move_rms": 0.009617051959715373,
      "move_score": 0.04669992423193074,
      "overshoot": 0.0125885009765625,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 106.4,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 639.0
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

**[    74.5s | speed | accept]** 106.4 Hz accepted (speed_106.4hz: peak=0.02747 rms=0.00675 score=0.04096 stable dom=28.6Hz tq=18% lag=+0.00082 over=0.01259 noise=0.39%)

**[    75.1s | speed | write]** SDO write speed_gain_hz=120, torque_filter_hz=720
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz",
    "torque_filter_hz"
  ]
}
```

**[    79.1s | measure | measurement]** speed_120.0hz: peak=0.02533 rms=0.00627 score=0.03787 stable dom=28.6Hz tq=19% lag=+0.00083 over=0.01167 noise=0.49%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/17_speed_120.0hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 28.6 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0006703113742326034,
    "ms": 0.3512042409493475,
    "n_samples": 4051,
    "peak_abs": 0.0272369384765625,
    "peaks": [
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00016319876068321418,
        "prominence": 57.23255051715628
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.000145534264293895,
        "prominence": 51.037747457810376
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00012739718656225215,
        "prominence": 44.67721375544504
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00012319282562946537,
        "prominence": 43.20277670414194
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00011609394510720725,
        "prominence": 40.71325388911248
      }
    ],
    "rest_noise_pct": 0.48963601572484294,
    "ring_score": 0.04850871703216278,
    "rms": 0.006500106863426221,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.35 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0008262844260679472,
      "lag_per_speed": 6.0739736422123554e-05,
      "legs": 4,
      "loop_peak": 0.023994304521807105,
      "loop_rms": 0.0061715782565246865,
      "loop_score": 0.03633746103485648,
      "move_peak": 0.02532958984375,
      "move_rms": 0.008956055460236013,
      "move_score": 0.04324170076422203,
      "overshoot": 0.0116729736328125,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[    79.2s | speed | accept]** 120.0 Hz accepted (speed_120.0hz: peak=0.02533 rms=0.00627 score=0.03787 stable dom=28.6Hz tq=19% lag=+0.00083 over=0.01167 noise=0.49%)

**[    79.2s | position | start]** position ladder from 64.0 rad/s toward ~240.0 (cap 250.0)

**[    79.8s | position | write]** SDO write pos_gain_rad_s=76.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    83.9s | measure | measurement]** pos_76.8rads: peak=0.02342 rms=0.00553 score=0.03449 stable dom=26.9Hz tq=17% lag=+0.00054 over=0.00938 noise=0.50%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/18_pos_76.8rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0008555521389117928,
    "ms": 0.3432431962656435,
    "n_samples": 4051,
    "peak_abs": 0.024566650390625,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00015770560058101294,
        "prominence": 55.07497665930259
      },
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00014602705867076545,
        "prominence": 50.99652021417996
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00012946310944846726,
        "prominence": 45.21195001855574
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00012568647045068225,
        "prominence": 43.89304755797525
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00011982877082677003,
        "prominence": 41.84738355571018
      }
    ],
    "rest_noise_pct": 0.49862339193816285,
    "ring_score": 0.05235442132907099,
    "rms": 0.005722546467277166,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.34 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0005408820755984805,
      "lag_per_speed": 4.9554604255883604e-05,
      "legs": 4,
      "loop_peak": 0.022369243720355488,
      "loop_rms": 0.005461538460734972,
      "loop_score": 0.03329232064182543,
      "move_peak": 0.0234222412109375,
      "move_rms": 0.00806658400513609,
      "move_score": 0.039555409221209675,
      "overshoot": 0.0093841552734375,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[    83.9s | position | accept]** 76.8 rad/s accepted (pos_76.8rads: peak=0.02342 rms=0.00553 score=0.03449 stable dom=26.9Hz tq=17% lag=+0.00054 over=0.00938 noise=0.50%)

**[    84.5s | position | write]** SDO write pos_gain_rad_s=92.16
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    88.6s | measure | measurement]** pos_92.2rads: peak=0.02174 rms=0.00491 score=0.03157 stable dom=26.9Hz tq=17% lag=+0.00034 over=0.00732 noise=0.49%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/19_pos_92.2rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0010953922041499178,
    "ms": 0.3314366930172005,
    "n_samples": 4051,
    "peak_abs": 0.0217437744140625,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00016154234772426204,
        "prominence": 56.53610785077811
      },
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00013226378352725293,
        "prominence": 46.289283494953615
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00012578354871812814,
        "prominence": 44.02135029212311
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00012273732744977933,
        "prominence": 42.95524288071746
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00012236953675346404,
        "prominence": 42.82652459250188
      }
    ],
    "rest_noise_pct": 0.4855112645103691,
    "ring_score": 0.05584607824506149,
    "rms": 0.0050434945132529704,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.33 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.0003401730038704128,
      "lag_per_speed": 4.0877251881344695e-05,
      "legs": 4,
      "loop_peak": 0.020875164033669152,
      "loop_rms": 0.004855861408659909,
      "loop_score": 0.03058688685098897,
      "move_peak": 0.0217437744140625,
      "move_rms": 0.007273130309260387,
      "move_score": 0.036290035032583275,
      "overshoot": 0.00732421875,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 92.2,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[    88.6s | position | accept]** 92.2 rad/s accepted (pos_92.2rads: peak=0.02174 rms=0.00491 score=0.03157 stable dom=26.9Hz tq=17% lag=+0.00034 over=0.00732 noise=0.49%)

**[    89.2s | position | write]** SDO write pos_gain_rad_s=110.64
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    93.3s | measure | measurement]** pos_110.6rads: peak=0.01976 rms=0.00437 score=0.02849 stable dom=26.9Hz tq=18% lag=+0.00021 over=0.00534 noise=0.51%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/20_pos_110.6rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0013948219670321335,
    "ms": 0.31430940297969384,
    "n_samples": 4051,
    "peak_abs": 0.0197601318359375,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00018031160005379187,
        "prominence": 62.96786196127185
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00013287071577043743,
        "prominence": 46.40070237761913
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00012401362840133468,
        "prominence": 43.30765758920727
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00011893746812314454,
        "prominence": 41.534976521572055
      },
      {
        "freq_hz": 28.634904961740993,
        "magnitude": 0.00010855310690326994,
        "prominence": 37.908581860030715
      }
    ],
    "rest_noise_pct": 0.5136852738814799,
    "ring_score": 0.05957576940327945,
    "rms": 0.0044620473411511085,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.31 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00020595865512112958,
      "lag_per_speed": 3.397761188043459e-05,
      "legs": 4,
      "loop_peak": 0.019064103370263312,
      "loop_rms": 0.0043232021540094675,
      "loop_score": 0.027710507678282245,
      "move_peak": 0.0197601318359375,
      "move_rms": 0.006532801932261579,
      "move_score": 0.032825735700460656,
      "overshoot": 0.005340576171875,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 110.60000000000001,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[    93.3s | position | accept]** 110.6 rad/s accepted (pos_110.6rads: peak=0.01976 rms=0.00437 score=0.02849 stable dom=26.9Hz tq=18% lag=+0.00021 over=0.00534 noise=0.51%)

**[    93.9s | position | write]** SDO write pos_gain_rad_s=132.72
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    98.0s | measure | measurement]** pos_132.7rads: peak=0.01801 rms=0.00386 score=0.02573 stable dom=26.9Hz tq=16% lag=+0.00012 over=0.00389 noise=0.46%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/21_pos_132.7rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0019556311846701743,
    "ms": 0.2898647235668678,
    "n_samples": 4051,
    "peak_abs": 0.01800537109375,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00018818426698756572,
        "prominence": 65.35630282495099
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00013742075014413818,
        "prominence": 47.72615853930904
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00012225674286858685,
        "prominence": 42.4597063145533
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00011482766505028111,
        "prominence": 39.87959126362082
      },
      {
        "freq_hz": 33.818810170332036,
        "magnitude": 0.00010527533363534262,
        "prominence": 36.56207128900857
      }
    ],
    "rest_noise_pct": 0.4643028692262205,
    "ring_score": 0.06319548547166436,
    "rms": 0.00394853297263782,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.29 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 0.00011785314717424025,
      "lag_per_speed": 2.8083669860997802e-05,
      "legs": 4,
      "loop_peak": 0.017430079524918273,
      "loop_rms": 0.0038313623138667547,
      "loop_score": 0.025092804152651783,
      "move_peak": 0.01800537109375,
      "move_rms": 0.005817116414756461,
      "move_score": 0.02963960392326292,
      "overshoot": 0.0038909912109375,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 132.70000000000002,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[    98.0s | position | accept]** 132.7 rad/s accepted (pos_132.7rads: peak=0.01801 rms=0.00386 score=0.02573 stable dom=26.9Hz tq=16% lag=+0.00012 over=0.00389 noise=0.46%)

**[    98.6s | position | write]** SDO write pos_gain_rad_s=159.24
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[   102.7s | measure | measurement]** pos_159.2rads: peak=0.01617 rms=0.00344 score=0.02304 stable dom=26.9Hz tq=18% lag=+0.00007 over=0.00290 noise=0.53%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/22_pos_159.2rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0027593815923701126,
    "ms": 0.1862447691992741,
    "n_samples": 4051,
    "peak_abs": 0.01617431640625,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00019871925755103102,
        "prominence": 69.27960668474188
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00014446388934979468,
        "prominence": 50.364527110472395
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.0001236446316453479,
        "prominence": 43.10629757093237
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00011208207216802007,
        "prominence": 39.075235947966625
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.000104367077616341,
        "prominence": 36.385553052095325
      }
    ],
    "rest_noise_pct": 0.52662432248221,
    "ring_score": 0.06754409359833924,
    "rms": 0.0034858706125426454,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.19 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 6.59697646394782e-05,
      "lag_per_speed": 2.3654931278924352e-05,
      "legs": 4,
      "loop_peak": 0.015708532984364035,
      "loop_rms": 0.0034085992407218817,
      "loop_score": 0.0225257314658078,
      "move_peak": 0.01617431640625,
      "move_rms": 0.005183276666820702,
      "move_score": 0.026540869739891403,
      "overshoot": 0.002899169921875,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 159.20000000000002,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   102.7s | position | accept]** 159.2 rad/s accepted (pos_159.2rads: peak=0.01617 rms=0.00344 score=0.02304 stable dom=26.9Hz tq=18% lag=+0.00007 over=0.00290 noise=0.53%)

**[   103.3s | position | write]** SDO write pos_gain_rad_s=191.04
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[   107.4s | measure | measurement]** pos_191.0rads: peak=0.01404 rms=0.00300 score=0.02003 stable dom=26.9Hz tq=16% lag=+0.00003 over=0.00206 noise=0.60%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/23_pos_191.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.0038778781917703136,
    "ms": 0.16331802084083868,
    "n_samples": 4051,
    "peak_abs": 0.0140380859375,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00018572050518405497,
        "prominence": 64.87423380334745
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00014319615787439138,
        "prominence": 50.02000730332867
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00011477561131849012,
        "prominence": 40.09239494701275
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00011269407291113139,
        "prominence": 39.36529047798381
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 0.00010583756717457118,
        "prominence": 36.97023692271387
      }
    ],
    "rest_noise_pct": 0.5954294915796786,
    "ring_score": 0.07101224589822402,
    "rms": 0.0030272397512297006,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.16 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 3.1410007301820524e-05,
      "lag_per_speed": 1.9268673421087448e-05,
      "legs": 4,
      "loop_peak": 0.013708028226726149,
      "loop_rms": 0.0029765908651470697,
      "loop_score": 0.01966120995702029,
      "move_peak": 0.0140380859375,
      "move_rms": 0.004524917111539576,
      "move_score": 0.023087920160579152,
      "overshoot": 0.0020599365234375,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 191.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   107.4s | position | accept]** 191.0 rad/s accepted (pos_191.0rads: peak=0.01404 rms=0.00300 score=0.02003 stable dom=26.9Hz tq=16% lag=+0.00003 over=0.00206 noise=0.60%)

**[   108.1s | position | write]** SDO write pos_gain_rad_s=229.2
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[   112.1s | measure | measurement]** pos_229.2rads: peak=0.01175 rms=0.00254 score=0.01683 stable dom=26.9Hz tq=16% lag=+0.00000 over=0.00145 noise=0.60%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/24_pos_229.2rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.005436930488773716,
    "ms": 0.1396252052504702,
    "n_samples": 4051,
    "peak_abs": 0.011749267578125,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00016505505453910535,
        "prominence": 55.1570079521825
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00013311324693804667,
        "prominence": 44.48290566080879
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00011065023509090337,
        "prominence": 36.97636472789051
      },
      {
        "freq_hz": 33.818810170332036,
        "magnitude": 0.00010155711893542469,
        "prominence": 33.937687230261815
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 0.00010135555938325091,
        "prominence": 33.87033139039898
      }
    ],
    "rest_noise_pct": 0.6015488734544538,
    "ring_score": 0.07695765064753023,
    "rms": 0.0025600054661057406,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.14 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 2.6247916965309634e-07,
      "lag_per_speed": 1.4752610770680927e-05,
      "legs": 4,
      "loop_peak": 0.011496566583484663,
      "loop_rms": 0.0025250963008135625,
      "loop_score": 0.016546759185111788,
      "move_peak": 0.011749267578125,
      "move_rms": 0.0038339761443009416,
      "move_score": 0.019417219866726884,
      "overshoot": 0.0014495849609375,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 229.20000000000002,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   112.2s | position | accept]** 229.2 rad/s accepted (pos_229.2rads: peak=0.01175 rms=0.00254 score=0.01683 stable dom=26.9Hz tq=16% lag=+0.00000 over=0.00145 noise=0.60%)

**[   112.8s | position | write]** SDO write pos_gain_rad_s=250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[   116.9s | measure | measurement]** pos_250.0rads: peak=0.01068 rms=0.00233 score=0.01534 stable dom=26.9Hz tq=18% lag=-0.00001 over=0.00137 noise=0.65%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/25_pos_250.0rads.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.006352677096133475,
    "ms": 0.1281276784862592,
    "n_samples": 4051,
    "peak_abs": 0.01068115234375,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00015463600868176702,
        "prominence": 48.7265481775937
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00012613412477301705,
        "prominence": 39.74546782463423
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00010961193053000635,
        "prominence": 34.53924515602918
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 9.874261623017902e-05,
        "prominence": 31.114272076325065
      },
      {
        "freq_hz": 33.818810170332036,
        "magnitude": 9.598167722383512e-05,
        "prominence": 30.24428695025477
      }
    ],
    "rest_noise_pct": 0.6494193747469159,
    "ring_score": 0.08160230573525325,
    "rms": 0.0023468858030585705,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.13 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -1.452384738747133e-05,
      "lag_per_speed": 1.2767247940565102e-05,
      "legs": 4,
      "loop_peak": 0.010451176980559267,
      "loop_rms": 0.002318080292645287,
      "loop_score": 0.015087337565849842,
      "move_peak": 0.01068115234375,
      "move_rms": 0.003517060986327,
      "move_score": 0.017715274316404,
      "overshoot": 0.001373291015625,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   116.9s | position | accept]** 250.0 rad/s accepted (pos_250.0rads: peak=0.01068 rms=0.00233 score=0.01534 stable dom=26.9Hz tq=18% lag=-0.00001 over=0.00137 noise=0.65%)

**[   116.9s | integral | start]** integral tighten from 19.90 ms toward 3.00 ms (lower = stronger)

**[   117.5s | integral | write]** SDO write integral_ms=13.93
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   121.6s | measure | measurement]** integral_13.93ms: peak=0.00900 rms=0.00197 score=0.01293 stable dom=26.9Hz tq=16% lag=-0.00009 over=0.00092 noise=0.53%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/26_integral_13.93ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.008929969773751906,
    "ms": 0.11549081607162674,
    "n_samples": 4051,
    "peak_abs": 0.009002685546875,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00014922848128803745,
        "prominence": 49.56231813466983
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00011755929786224392,
        "prominence": 39.04423116851765
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00010947360608889462,
        "prominence": 36.358781148852096
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 9.524233519666691e-05,
        "prominence": 31.63223853893412
      },
      {
        "freq_hz": 33.818810170332036,
        "magnitude": 9.147829256565094e-05,
        "prominence": 30.382110703143915
      }
    ],
    "rest_noise_pct": 0.5283669647475037,
    "ring_score": 0.09082115279802315,
    "rms": 0.0019831289403585725,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.12 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -8.863046628619552e-05,
      "lag_per_speed": 6.383824808931766e-06,
      "legs": 4,
      "loop_peak": 0.008947794015389003,
      "loop_rms": 0.001962621073163064,
      "loop_score": 0.012873036161715132,
      "move_peak": 0.009002685546875,
      "move_rms": 0.002967392614403544,
      "move_score": 0.014937470775682088,
      "overshoot": 0.00091552734375,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 13.93,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   121.6s | integral | accept]** 13.93 ms accepted (rms +15.6%, peak -15.7%)

**[   122.2s | integral | write]** SDO write integral_ms=9.751
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   126.3s | measure | measurement]** integral_9.75ms: peak=0.00748 rms=0.00164 score=0.01076 stable dom=26.9Hz tq=16% lag=-0.00008 over=0.00061 noise=0.64%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/27_integral_9.75ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.013081149827676119,
    "ms": 0.09786939762814308,
    "n_samples": 4051,
    "peak_abs": 0.007476806640625,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00013425724098381457,
        "prominence": 42.85642087928755
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00011483402104656041,
        "prominence": 36.65631068513955
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00011197331266868912,
        "prominence": 35.74314040578206
      },
      {
        "freq_hz": 31.350283880526774,
        "magnitude": 8.883472496174603e-05,
        "prominence": 28.357043044816557
      },
      {
        "freq_hz": 29.622315477663093,
        "magnitude": 8.768068017584288e-05,
        "prominence": 27.988658973344577
      }
    ],
    "rest_noise_pct": 0.6350221208033954,
    "ring_score": 0.10387042320342317,
    "rms": 0.0016630498000557812,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.10 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -8.049361202694954e-05,
      "lag_per_speed": 3.352168162130443e-06,
      "legs": 4,
      "loop_peak": 0.007456785067447954,
      "loop_rms": 0.0016400539653115983,
      "loop_score": 0.010736892998071151,
      "move_peak": 0.007476806640625,
      "move_rms": 0.002477172704124944,
      "move_score": 0.012431152048874888,
      "overshoot": 0.0006103515625,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 9.75,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   126.3s | integral | accept]** 9.75 ms accepted (rms +16.5%, peak -16.9%)

**[   127.0s | integral | write]** SDO write integral_ms=6.825
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   131.1s | measure | measurement]** integral_6.82ms: peak=0.00656 rms=0.00138 score=0.00932 stable dom=26.9Hz tq=17% lag=-0.00005 over=0.00069 noise=0.61%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/28_integral_6.82ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 26.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.01829861345388741,
    "ms": 0.08068010432250772,
    "n_samples": 4051,
    "peak_abs": 0.006561279296875,
    "peaks": [
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 0.00012094021140306914,
        "prominence": 37.86537202146027
      },
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00011107297214149431,
        "prominence": 34.77602166288459
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 0.00010409938404838778,
        "prominence": 32.592649363411304
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 8.525951814749269e-05,
        "prominence": 26.694044400713903
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 8.476944515850613e-05,
        "prominence": 26.540606633156187
      }
    ],
    "rest_noise_pct": 0.6081670878676292,
    "ring_score": 0.1183152008339309,
    "rms": 0.001400430101796185,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.08 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -5.100845196925172e-05,
      "lag_per_speed": 2.1507713188800653e-06,
      "legs": 4,
      "loop_peak": 0.006548433334719963,
      "loop_rms": 0.0013801475038787805,
      "loop_score": 0.009308728342477524,
      "move_peak": 0.006561279296875,
      "move_rms": 0.002084495127734066,
      "move_score": 0.010730269552343132,
      "overshoot": 0.0006866455078125,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 6.82,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   131.1s | integral | accept]** 6.82 ms accepted (rms +15.9%, peak -12.2%)

**[   131.7s | integral | write]** SDO write integral_ms=4.774
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   135.8s | measure | measurement]** integral_4.77ms: peak=0.00526 rms=0.00118 score=0.00762 stable dom=44.4Hz tq=16% lag=-0.00002 over=0.00092 noise=0.59%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/29_integral_4.77ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.023422231379784005,
    "ms": 0.06297442677911057,
    "n_samples": 4051,
    "peak_abs": 0.0052642822265625,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 0.00010066887556232565,
        "prominence": 30.695405694976735
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 9.90581320586508e-05,
        "prominence": 30.204266551525812
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 8.758138556301904e-05,
        "prominence": 26.70483946669943
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 8.280409046170525e-05,
        "prominence": 25.24817264251638
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 7.848270347829134e-05,
        "prominence": 23.930518840584735
      }
    ],
    "rest_noise_pct": 0.5921893059955057,
    "ring_score": 0.13292201774195225,
    "rms": 0.001199275741377528,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.06 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -2.1873264137758028e-05,
      "lag_per_speed": 1.823971620696199e-06,
      "legs": 4,
      "loop_peak": 0.005253388148607469,
      "loop_rms": 0.001176213108482207,
      "loop_score": 0.0076058143655718825,
      "move_peak": 0.0052642822265625,
      "move_rms": 0.0017745017632061534,
      "move_score": 0.008813285752974806,
      "overshoot": 0.00091552734375,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 4.7700000000000005,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   135.8s | integral | accept]** 4.77 ms accepted (rms +14.8%, peak -19.8%)

**[   136.4s | integral | write]** SDO write integral_ms=3.339
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   140.5s | measure | measurement]** integral_3.34ms: peak=0.00443 rms=0.00104 score=0.00651 stable dom=44.4Hz tq=16% lag=-0.00000 over=0.00114 noise=0.55%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/30_integral_3.34ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.025372069822997903,
    "ms": 0.05029815192055212,
    "n_samples": 4051,
    "peak_abs": 0.004425048828125,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 9.090050547384782e-05,
        "prominence": 28.399187549962942
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 7.490287668231605e-05,
        "prominence": 23.40119927655223
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 7.248778507276838e-05,
        "prominence": 22.64667498416951
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 6.945127003196055e-05,
        "prominence": 21.698005230435363
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 6.819906284448247e-05,
        "prominence": 21.306789949692696
      }
    ],
    "rest_noise_pct": 0.5505602590615629,
    "ring_score": 0.1400857153262275,
    "rms": 0.0010629761615385295,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.05 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -1.1374097351634174e-06,
      "lag_per_speed": 1.838163598182748e-06,
      "legs": 4,
      "loop_peak": 0.004445050250149454,
      "loop_rms": 0.0010396098826978182,
      "loop_score": 0.00652427001554509,
      "move_peak": 0.004425048828125,
      "move_rms": 0.0015655704417664733,
      "move_score": 0.007556189711657947,
      "overshoot": 0.0011444091796875,
      "v_cruise": 30.66486153846553
    }
  },
  "gains": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.34,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   140.5s | integral | accept]** 3.34 ms accepted (rms +11.6%, peak -15.9%)

**[   141.1s | integral | write]** SDO write integral_ms=3
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "integral_ms"
  ]
}
```

**[   145.2s | measure | measurement]** integral_3.00ms: peak=0.00420 rms=0.00100 score=0.00621 stable dom=44.4Hz tq=19% lag=+0.00000 over=0.00107 noise=0.50%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/31_integral_3.00ms.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.024757880277357525,
    "ms": 0.047439676448638744,
    "n_samples": 4051,
    "peak_abs": 0.0041961669921875,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 8.439997268265145e-05,
        "prominence": 27.395838076353016
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 7.187010161392893e-05,
        "prominence": 23.328700279910795
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 6.752104977985951e-05,
        "prominence": 21.917018308403208
      },
      {
        "freq_hz": 47.889410022222,
        "magnitude": 6.474464988199058e-05,
        "prominence": 21.01581183143885
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 6.42594128918176e-05,
        "prominence": 20.858306164210497
      }
    ],
    "rest_noise_pct": 0.4981519535241394,
    "ring_score": 0.14096558073161541,
    "rms": 0.0010286946529647636,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.05 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": 3.849694488245413e-06,
      "lag_per_speed": 1.9155079572830344e-06,
      "legs": 4,
      "loop_peak": 0.004218581813548611,
      "loop_rms": 0.0010039466696993471,
      "loop_score": 0.006226475152947305,
      "move_peak": 0.0041961669921875,
      "move_rms": 0.0015111861847776657,
      "move_score": 0.007218539361742831,
      "overshoot": 0.001068115234375,
      "v_cruise": 30.66486153846553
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
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   145.2s | integral | accept]** 3.00 ms accepted (rms +3.4%, peak -5.2%)

**[   145.3s | feedforward | start]** speed FF trim from 100% (lag +0.00000 mm at 30.6649 mm/s, limit 100%, may end a move 0.00460 mm past the target)

**[   145.3s | feedforward | done]** speed FF settled at 100%

**[   145.9s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   149.9s | measure | measurement]** sff_filter_636hz: peak=0.00351 rms=0.00080 score=0.00510 stable dom=44.4Hz tq=16% lag=-0.00002 over=0.00069 noise=0.58%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/32_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.039604790245248246,
    "ms": 0.03933587408952146,
    "n_samples": 4051,
    "peak_abs": 0.0035858154296875,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 7.833031280822659e-05,
        "prominence": 24.15158261355284
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 6.80957405718467e-05,
        "prominence": 20.99595731321135
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 6.49570985328022e-05,
        "prominence": 20.028219922886617
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 6.485036852232866e-05,
        "prominence": 19.995311862483387
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 6.236318000830697e-05,
        "prominence": 19.228437114785887
      }
    ],
    "rest_noise_pct": 0.5800663318897338,
    "ring_score": 0.1847536155006225,
    "rms": 0.000813830529058493,
    "scored_from_sample": 1212,
    "sensitivity": "Ms 0.04 @ 20 Hz (GM>=inf dB, PM>=180 deg; 3 coherent bins)",
    "tracking": {
      "cruise_lag": -2.4760535003942088e-05,
      "lag_per_speed": 5.20984974391703e-07,
      "legs": 4,
      "loop_peak": 0.003507529064192613,
      "loop_rms": 0.0007969656096267237,
      "loop_score": 0.00510146028344606,
      "move_peak": 0.003509521484375,
      "move_rms": 0.001199947483766783,
      "move_score": 0.005909416451908566,
      "overshoot": 0.0006866455078125,
      "v_cruise": 30.66486153846553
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
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   150.0s | feedforward | accept]** filter 636 Hz accepted: error while moving +18.1%, lag -0.00002, past target 0.00069 (allowed 0.00460)

**[   150.6s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[   154.7s | measure | measurement]** sff_filter_1250hz: peak=0.00351 rms=0.00070 score=0.00492 stable dom=44.4Hz tq=16% lag=-0.00003 over=0.00053 noise=0.62%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/33_sff_filter_1250hz.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.049383292871980074,
    "ms": null,
    "n_samples": 4051,
    "peak_abs": 0.003509521484375,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 7.548895290392977e-05,
        "prominence": 23.121393561675525
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 7.116942542971244e-05,
        "prominence": 21.798372233522354
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 6.539052481678161e-05,
        "prominence": 20.028361784504376
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 6.533049144085803e-05,
        "prominence": 20.009974255492928
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 6.189513036550167e-05,
        "prominence": 18.957762873638664
      }
    ],
    "rest_noise_pct": 0.6226823233395002,
    "ring_score": 0.2050743331981773,
    "rms": 0.0007156153170303618,
    "scored_from_sample": 1212,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -3.2897389263188076e-05,
      "lag_per_speed": 1.8890768966239083e-08,
      "legs": 4,
      "loop_peak": 0.00350945797677116,
      "loop_rms": 0.0007037362920613613,
      "loop_score": 0.0049169305608938825,
      "move_peak": 0.003509521484375,
      "move_rms": 0.0010597723905400006,
      "move_score": 0.005629066265455001,
      "overshoot": 0.0005340576171875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   154.7s | feedforward | accept]** filter 1250 Hz accepted: error while moving +4.7%, lag -0.00003, past target 0.00053 (allowed 0.00460)

**[   154.7s | feedforward | skip]** torque FF source is off or torque_ff_pct unreadable - the tuner does not switch FF on

**[   159.8s | rest | standstill]** verify: rest FERR rms 0.00006 mm, torque rms 0.52% (about mean -3.8%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 6.103515625e-05,
  "n": 1000.0,
  "torque_mean_pct": -3.7813000000000003,
  "torque_peak_pct": 5.5,
  "torque_rms_pct": 0.5174362859328673
}
```

**[   159.9s | measure | measurement]** verify: peak=0.00359 rms=0.00070 score=0.00499 stable dom=44.4Hz tq=16% lag=-0.00003 over=0.00053 noise=0.57%
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261210_004846_X/X/34_verify.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 44.4 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.05112376554231732,
    "ms": null,
    "n_samples": 4051,
    "peak_abs": 0.0035858154296875,
    "peaks": [
      {
        "freq_hz": 44.43347321649464,
        "magnitude": 7.654803871408954e-05,
        "prominence": 23.918971539233397
      },
      {
        "freq_hz": 26.906936558877312,
        "magnitude": 6.892348810490565e-05,
        "prominence": 21.5365276244823
      },
      {
        "freq_hz": 30.36287336460467,
        "magnitude": 6.544488492791859e-05,
        "prominence": 20.44956822246008
      },
      {
        "freq_hz": 51.34534682794936,
        "magnitude": 6.391885206852876e-05,
        "prominence": 19.972728617620387
      },
      {
        "freq_hz": 40.97753641076728,
        "magnitude": 6.304406794039104e-05,
        "prominence": 19.699384753879457
      }
    ],
    "rest_noise_pct": 0.5724209265273174,
    "ring_score": 0.2045932709438109,
    "rms": 0.0007214266273273562,
    "scored_from_sample": 1212,
    "sensitivity": "|S| n/a (only 2 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": -3.3684826772147365e-05,
      "lag_per_speed": -4.668201150947852e-08,
      "legs": 4,
      "loop_peak": 0.00358599395725827,
      "loop_rms": 0.0007032666510524022,
      "loop_score": 0.0049925272593630745,
      "move_peak": 0.0035858154296875,
      "move_rms": 0.0010591491678629834,
      "move_score": 0.005704113765413467,
      "overshoot": 0.0005340576171875,
      "v_cruise": 30.66486153846553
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
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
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

**[   159.9s | verify | ok]** verify: peak=0.00359 rms=0.00070 score=0.00499 stable dom=44.4Hz tq=16% lag=-0.00003 over=0.00053 noise=0.57%

**[   160.0s | finalize | preset]** final tune saved as backup 20261210_005126_one_click

**[   160.1s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 1.0461826222850044,
  "baseline_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 19.900000000000002,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 64.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 0.0,
    "speed_ff_source": 0.0,
    "speed_gain_hz": 40.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 320.0
  },
  "final_score": 0.004992349741346094,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 250.0,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 120.0,
    "torque_ff_pct": 0.0,
    "torque_filter_hz": 720.0
  },
  "improvement_pct": 99.5228032243126,
  "measurements": 33,
  "notch_applied": false,
  "preset": "20261210_005126_one_click",
  "reason": "score improved 99.5%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-10T00:51:26
**[   160.7s | finalize | ferr-window]** 6065 restored to its value before the run

