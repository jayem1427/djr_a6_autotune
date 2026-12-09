# DJR A6 Autotune tune: axis Y

- started: 2026-12-09T02:33:20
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
    "integral_floor_k": 1.0,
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
    "notch_speed_ratio": 4.0,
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
  "position": 0.0228118896484375,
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

**[     0.2s | baseline | backup]** baseline backup saved: 20261209_023320_pre_one_click

**[     3.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +13.0% mean, 21.1% peak; back torque -10.8% mean, 15.0% peak
```json
{
  "feed": 282.4295364810001,
  "ferr_limit": 0.17690529804500005,
  "legs": {
    "back": {
      "ferr_peak": 0.0118255615234375,
      "torque_mean_pct": -10.756310679611651,
      "torque_peak_pct": 15.0
    },
    "out": {
      "ferr_peak": 0.0063323974609375,
      "torque_mean_pct": 12.96569579288026,
      "torque_peak_pct": 21.1
    }
  }
}
```

**[     4.5s | baseline | ferr-window]** 6065 set to 1 mm for tuning (was 0.500031); it is restored when the run ends
```json
{
  "abort_ferr": 0.8,
  "prior": 0.500030517578125,
  "tuning": 1.0
}
```

**[     8.2s | measure | measurement]** warmup_1: peak=0.04959 rms=0.00797 score=0.06552 stable dom=36.9Hz tq=46% lag=+0.00424 over=0.01099
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/02_warmup_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.029647771182951768,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.049591064453125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008742349563895931,
        "prominence": 219.3910995998824
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006454174596406904,
        "prominence": 161.96886790744142
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0006082007426685767,
        "prominence": 152.62925456856345
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.000537522559507504,
        "prominence": 134.8924159668827
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005055734937484275,
        "prominence": 126.87473077042263
      }
    ],
    "ring_score": 0.11091435142976926,
    "rms": 0.007965740683518038,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004236704943186877,
      "lag_per_speed": 8.579913568983264e-05,
      "legs": 6,
      "loop_peak": 0.04561967320380031,
      "loop_rms": 0.007703916402514973,
      "loop_score": 0.06102750600883025,
      "move_peak": 0.049591064453125,
      "move_rms": 0.012389858739709476,
      "move_score": 0.07437078193254396,
      "overshoot": 0.010986328125,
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

**[     8.2s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.04959 rms=0.00797 score=0.06552 stable dom=36.9Hz tq=46% lag=+0.00424 over=0.01099

**[    11.8s | measure | measurement]** baseline_1: peak=0.04974 rms=0.00800 score=0.06573 stable dom=36.9Hz tq=46% lag=+0.00428 over=0.01114
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/03_baseline_1.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030610785849574086,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04974365234375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009232628051821413,
        "prominence": 228.85286558713827
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006648368570318061,
        "prominence": 164.79578623299923
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005893835417391691,
        "prominence": 146.0928694406746
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.0005329621957689374,
        "prominence": 132.10748344537987
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0005198009923076577,
        "prominence": 128.8451629990417
      }
    ],
    "ring_score": 0.11119985164658482,
    "rms": 0.00799561254047368,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004281481446703614,
      "lag_per_speed": 8.671328772504477e-05,
      "legs": 6,
      "loop_peak": 0.04572994766825843,
      "loop_rms": 0.007729115900583396,
      "loop_score": 0.061188179469425216,
      "move_peak": 0.04974365234375,
      "move_rms": 0.012409885058623345,
      "move_score": 0.07456342246099669,
      "overshoot": 0.011138916015625,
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

**[    15.4s | measure | measurement]** baseline_2: peak=0.04974 rms=0.00797 score=0.06567 stable dom=36.9Hz tq=46% lag=+0.00430 over=0.01114
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/04_baseline_2.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030767658611717496,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.04974365234375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009383580612845313,
        "prominence": 230.73650410312274
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0006700965234509575,
        "prominence": 164.7726338292171
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005716997473097044,
        "prominence": 140.57746880791294
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005286283679335321,
        "prominence": 129.9864802352215
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0005186833443862224,
        "prominence": 127.5410598128848
      }
    ],
    "ring_score": 0.1113467954116446,
    "rms": 0.007965626335695421,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004301370039285078,
      "lag_per_speed": 8.658805858160951e-05,
      "legs": 6,
      "loop_peak": 0.04573574415933495,
      "loop_rms": 0.007698877240748764,
      "loop_score": 0.06113349864083248,
      "move_peak": 0.04974365234375,
      "move_rms": 0.012353524509970288,
      "move_score": 0.07445070136369057,
      "overshoot": 0.011138916015625,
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

**[    19.1s | measure | measurement]** baseline_3: peak=0.04982 rms=0.00797 score=0.06576 stable dom=36.9Hz tq=46% lag=+0.00429 over=0.01152
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/05_baseline_3.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030511867745733074,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0498199462890625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0009493932221057112,
        "prominence": 237.91538096548817
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.000692742434107486,
        "prominence": 173.59938567508615
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005567964498983864,
        "prominence": 139.53168867583918
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.0005367033325889303,
        "prominence": 134.49640766881805
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0005213131712521374,
        "prominence": 130.63967474476974
      }
    ],
    "ring_score": 0.11166184841524103,
    "rms": 0.007968936989615448,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.004286263403389869,
      "lag_per_speed": 8.676218561765842e-05,
      "legs": 6,
      "loop_peak": 0.04580397827302239,
      "loop_rms": 0.007701210421016191,
      "loop_score": 0.06120639911505477,
      "move_peak": 0.0498199462890625,
      "move_rms": 0.012354374948624722,
      "move_score": 0.07452869618631194,
      "overshoot": 0.0115203857421875,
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

**[    19.1s | baseline | noise]** baseline spread 0.1% over 3 runs -> a step must improve the score by >= 4.0%
```json
{
  "improve_pct": 4.0,
  "scores": [
    0.06573487742469736,
    0.06567490501514084,
    0.0657578202682934
  ],
  "spread_pct": 0.1261358602935572
}
```

**[    20.1s | rest | standstill]** baseline: rest FERR rms 0.00006 mm, torque rms 0.26% (about mean -2.6%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 6.235600812287155e-05,
  "n": 1000.0,
  "torque_mean_pct": -2.5561,
  "torque_peak_pct": 3.3000000000000003,
  "torque_rms_pct": 0.26492034651947743
}
```

**[    20.1s | speed_ff | start]** speed FF first pass from 100% (lag +0.00428 mm at 46.9165 mm/s, limit 100%, may end a move 0.01521 mm past the target)

**[    20.1s | speed_ff | done]** speed FF settled at 100%

**[    20.1s | speed | start]** speed ladder from 37.5 Hz, cap 120.0 Hz

**[    20.7s | speed | write]** SDO write speed_gain_hz=43.125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    24.3s | measure | measurement]** speed_43.1hz: peak=0.04456 rms=0.00715 score=0.05886 stable dom=36.9Hz tq=47% lag=+0.00381 over=0.01022
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/06_speed_43.1hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03199072638560095,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0445556640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0008058325220581701,
        "prominence": 194.24617875895805
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0005750002220538365,
        "prominence": 138.6039814256187
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0005054132943149527,
        "prominence": 121.83003096463428
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00047970436661152295,
        "prominence": 115.63288598762742
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00044020211869171764,
        "prominence": 106.11085690494257
      }
    ],
    "ring_score": 0.11193912033758337,
    "rms": 0.007150269156203088,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.003807198288094284,
      "lag_per_speed": 7.800471852164909e-05,
      "legs": 6,
      "loop_peak": 0.04096123706304658,
      "loop_rms": 0.0069090673766155335,
      "loop_score": 0.05477937181627765,
      "move_peak": 0.0445556640625,
      "move_rms": 0.011096842643814138,
      "move_score": 0.06674934935012827,
      "overshoot": 0.010223388671875,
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

**[    24.3s | speed | accept]** 43.1 Hz accepted (speed_43.1hz: peak=0.04456 rms=0.00715 score=0.05886 stable dom=36.9Hz tq=47% lag=+0.00381 over=0.01022)

**[    24.9s | speed | write]** SDO write speed_gain_hz=49.565
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    28.5s | measure | measurement]** speed_49.6hz: peak=0.04044 rms=0.00645 score=0.05333 stable dom=36.9Hz tq=47% lag=+0.00337 over=0.00969
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/07_speed_49.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03247847928668137,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.040435791015625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0006771415666450636,
        "prominence": 166.61523593661363
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0004804187231369745,
        "prominence": 118.21025742138615
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0004356842675872659,
        "prominence": 107.20304381487377
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00040188069713974206,
        "prominence": 98.8854479928965
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00039002079716087175,
        "prominence": 95.96723985075789
      }
    ],
    "ring_score": 0.1115962871040888,
    "rms": 0.006449174874343315,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0033730183571492166,
      "lag_per_speed": 7.029827888355271e-05,
      "legs": 6,
      "loop_peak": 0.03719647374837508,
      "loop_rms": 0.006231987839712144,
      "loop_score": 0.04966044942779937,
      "move_peak": 0.040435791015625,
      "move_rms": 0.010006370976762354,
      "move_score": 0.060448532969149704,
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

**[    28.5s | speed | accept]** 49.6 Hz accepted (speed_49.6hz: peak=0.04044 rms=0.00645 score=0.05333 stable dom=36.9Hz tq=47% lag=+0.00337 over=0.00969)

**[    29.1s | speed | write]** SDO write speed_gain_hz=57.04
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    32.7s | measure | measurement]** speed_57.0hz: peak=0.03662 rms=0.00590 score=0.04841 stable dom=36.9Hz tq=48% lag=+0.00304 over=0.00900
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/08_speed_57.0hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03228438188285652,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.03662109375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0005840405244431137,
        "prominence": 140.59728212702692
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0004276393666680158,
        "prominence": 102.94650827761588
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0003709220999261814,
        "prominence": 89.29284347211447
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00036298020491955474,
        "prominence": 87.38097467853271
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0003498478842693562,
        "prominence": 84.21960399590915
      }
    ],
    "ring_score": 0.11092239774938123,
    "rms": 0.0058953254067146445,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0030418678566261573,
      "lag_per_speed": 6.40200249874916e-05,
      "legs": 6,
      "loop_peak": 0.033671075973102864,
      "loop_rms": 0.00569830287608328,
      "loop_score": 0.045067681725269426,
      "move_peak": 0.03662109375,
      "move_rms": 0.009145375124732066,
      "move_score": 0.05491184399946413,
      "overshoot": 0.009002685546875,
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

**[    32.7s | speed | accept]** 57.0 Hz accepted (speed_57.0hz: peak=0.03662 rms=0.00590 score=0.04841 stable dom=36.9Hz tq=48% lag=+0.00304 over=0.00900)

**[    33.3s | speed | write]** SDO write speed_gain_hz=65.55
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    37.0s | measure | measurement]** speed_65.5hz: peak=0.03319 rms=0.00543 score=0.04404 stable dom=36.9Hz tq=47% lag=+0.00274 over=0.00854
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/09_speed_65.5hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.030982001424011616,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0331878662109375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.000502354548308006,
        "prominence": 120.93018052957939
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0003719107540607343,
        "prominence": 89.52886916409717
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0003162779665011266,
        "prominence": 76.13656871492877
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0003107518273120827,
        "prominence": 74.80627915745686
      },
      {
        "freq_hz": 46.93140794223822,
        "magnitude": 0.00029775308634921667,
        "prominence": 71.6771344197589
      }
    ],
    "ring_score": 0.10894061814576154,
    "rms": 0.005427564007314748,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0027428868829015313,
      "lag_per_speed": 5.8386945044240576e-05,
      "legs": 6,
      "loop_peak": 0.03049741856033319,
      "loop_rms": 0.005249622084574937,
      "loop_score": 0.04099666272948307,
      "move_peak": 0.0331878662109375,
      "move_rms": 0.008419393648514907,
      "move_score": 0.05002665350796731,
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

**[    37.0s | speed | accept]** 65.5 Hz accepted (speed_65.5hz: peak=0.03319 rms=0.00543 score=0.04404 stable dom=36.9Hz tq=47% lag=+0.00274 over=0.00854)

**[    37.6s | speed | write]** SDO write speed_gain_hz=75.325
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    41.2s | measure | measurement]** speed_75.3hz: peak=0.02968 rms=0.00503 score=0.03974 stable dom=36.9Hz tq=48% lag=+0.00249 over=0.00809
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/10_speed_75.3hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.02950736249335677,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0296783447265625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0004256967791649682,
        "prominence": 97.90482915669499
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00031025704002864585,
        "prominence": 71.35516166753781
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002682155971449588,
        "prominence": 61.68616607141831
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002616958874379648,
        "prominence": 60.186716002130545
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00026103138642275165,
        "prominence": 60.033889244792825
      }
    ],
    "ring_score": 0.10698531578255654,
    "rms": 0.005032238219318514,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.002489334497696314,
      "lag_per_speed": 5.376853521666429e-05,
      "legs": 6,
      "loop_peak": 0.02720071159914853,
      "loop_rms": 0.004869515620539438,
      "loop_score": 0.036939742840227406,
      "move_peak": 0.0296783447265625,
      "move_rms": 0.00780281495282175,
      "move_score": 0.045283974632206,
      "overshoot": 0.008087158203125,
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

**[    41.2s | speed | accept]** 75.3 Hz accepted (speed_75.3hz: peak=0.02968 rms=0.00503 score=0.03974 stable dom=36.9Hz tq=48% lag=+0.00249 over=0.00809)

**[    41.8s | speed | write]** SDO write speed_gain_hz=86.595
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_gain_hz"
  ]
}
```

**[    45.4s | measure | measurement]** speed_86.6hz: peak=0.02640 rms=0.00471 score=0.03581 stable dom=36.9Hz tq=49% lag=+0.00227 over=0.00771
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/11_speed_86.6hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.026782723693218484,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.026397705078125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003692018222461931,
        "prominence": 83.43305620424525
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002640866734935049,
        "prominence": 59.67889903231091
      },
      {
        "freq_hz": 51.09691752291025,
        "magnitude": 0.0002290284846602622,
        "prominence": 51.75637085640036
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002280899503388136,
        "prominence": 51.54427876456117
      },
      {
        "freq_hz": 44.98750347125794,
        "magnitude": 0.0002206292430146138,
        "prominence": 49.858291383143786
      }
    ],
    "ring_score": 0.10368973025970685,
    "rms": 0.004705274994305456,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0022674082351206376,
      "lag_per_speed": 4.969049877130538e-05,
      "legs": 6,
      "loop_peak": 0.0241079862792511,
      "loop_rms": 0.00455669966211261,
      "loop_score": 0.03322138560347632,
      "move_peak": 0.026397705078125,
      "move_rms": 0.007294634269163787,
      "move_score": 0.04098697361645257,
      "overshoot": 0.0077056884765625,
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

**[    45.4s | speed | accept]** 86.6 Hz accepted (speed_86.6hz: peak=0.02640 rms=0.00471 score=0.03581 stable dom=36.9Hz tq=49% lag=+0.00227 over=0.00771)

**[    45.4s | position | start]** position ladder from 90.0 rad/s toward ~173.2 (cap 207.8)

**[    46.0s | position | write]** SDO write pos_gain_rad_s=108
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    49.6s | measure | measurement]** pos_108.0rads: peak=0.02426 rms=0.00406 score=0.03239 stable dom=36.9Hz tq=50% lag=+0.00175 over=0.00626
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/12_pos_108.0rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03586203969226446,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.024261474609375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003697222335821964,
        "prominence": 81.65299651864355
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002470681817914898,
        "prominence": 54.564901851386956
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002421124225944601,
        "prominence": 53.47042456085003
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00023401800394935184,
        "prominence": 51.68277567902391
      },
      {
        "freq_hz": 51.09691752291025,
        "magnitude": 0.00022154256871505267,
        "prominence": 48.927581164793196
      }
    ],
    "ring_score": 0.11818230539381692,
    "rms": 0.004063378136350995,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.001750956913005253,
      "lag_per_speed": 3.893693814374503e-05,
      "legs": 6,
      "loop_peak": 0.02247651044740423,
      "loop_rms": 0.003958042360787531,
      "loop_score": 0.03039259516897929,
      "move_peak": 0.024261474609375,
      "move_rms": 0.006350403582419378,
      "move_score": 0.036962281774213755,
      "overshoot": 0.006256103515625,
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
    "pos_gain_rad_s": 108.0,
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

**[    49.6s | position | accept]** 108.0 rad/s accepted (pos_108.0rads: peak=0.02426 rms=0.00406 score=0.03239 stable dom=36.9Hz tq=50% lag=+0.00175 over=0.00626)

**[    50.2s | position | write]** SDO write pos_gain_rad_s=129.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    53.9s | measure | measurement]** pos_129.6rads: peak=0.02228 rms=0.00350 score=0.02928 stable dom=36.9Hz tq=50% lag=+0.00135 over=0.00488
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/13_pos_129.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.04672017669952969,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.02227783203125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003641882329806719,
        "prominence": 85.5472893481606
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00023353001568477146,
        "prominence": 54.85586302379486
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00023321511675577524,
        "prominence": 54.781893720685346
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00022945251541995435,
        "prominence": 53.89806410723837
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002247187454781149,
        "prominence": 52.78610839244827
      }
    ],
    "ring_score": 0.13333138546692505,
    "rms": 0.0035015817021828133,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.001354923954716435,
      "lag_per_speed": 3.0416908355558582e-05,
      "legs": 6,
      "loop_peak": 0.020883446804240483,
      "loop_rms": 0.0034271635069503814,
      "loop_score": 0.027737773818141246,
      "move_peak": 0.02227783203125,
      "move_rms": 0.00550861455360787,
      "move_score": 0.03329506113846574,
      "overshoot": 0.0048828125,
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
    "pos_gain_rad_s": 129.6,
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

**[    53.9s | position | accept]** 129.6 rad/s accepted (pos_129.6rads: peak=0.02228 rms=0.00350 score=0.02928 stable dom=36.9Hz tq=50% lag=+0.00135 over=0.00488)

**[    54.5s | position | write]** SDO write pos_gain_rad_s=155.52
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    58.2s | measure | measurement]** pos_155.5rads: peak=0.02060 rms=0.00301 score=0.02663 stable dom=36.9Hz tq=52% lag=+0.00105 over=0.00381
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/14_pos_155.5rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.06056421738649294,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.020599365234375,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003236064207866998,
        "prominence": 70.29539243758067
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00024069151201246643,
        "prominence": 52.28420453518511
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0002177337596826603,
        "prominence": 47.29720765921079
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021452460142282708,
        "prominence": 46.600098378372465
      },
      {
        "freq_hz": 43.04359900027766,
        "magnitude": 0.00020239465546423332,
        "prominence": 43.96517132923328
      }
    ],
    "ring_score": 0.15180762937156292,
    "rms": 0.003014558401352771,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.00105083498180422,
      "lag_per_speed": 2.39342757965124e-05,
      "legs": 6,
      "loop_peak": 0.019502159686733293,
      "loop_rms": 0.002961131980464528,
      "loop_score": 0.02542442364766235,
      "move_peak": 0.020599365234375,
      "move_rms": 0.004763911549004706,
      "move_score": 0.03012718833238441,
      "overshoot": 0.003814697265625,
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

**[    58.2s | position | accept]** 155.5 rad/s accepted (pos_155.5rads: peak=0.02060 rms=0.00301 score=0.02663 stable dom=36.9Hz tq=52% lag=+0.00105 over=0.00381)

**[    58.8s | position | write]** SDO write pos_gain_rad_s=186.6
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    62.5s | measure | measurement]** pos_186.6rads: peak=0.01869 rms=0.00257 score=0.02384 stable dom=36.9Hz tq=52% lag=+0.00083 over=0.00298
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/15_pos_186.6rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.07689212585924311,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0186920166015625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00033194356928839167,
        "prominence": 73.60434274235048
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00023676052321119377,
        "prominence": 52.49869047215899
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00022333144712869362,
        "prominence": 49.52096048989598
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00020385872899617952,
        "prominence": 45.20312832756984
      },
      {
        "freq_hz": 56.928630935851096,
        "magnitude": 0.00019083429782488728,
        "prominence": 42.31512330306801
      }
    ],
    "ring_score": 0.16946691003681277,
    "rms": 0.00257238323676119,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0008256482942151888,
      "lag_per_speed": 1.8403842693509987e-05,
      "legs": 6,
      "loop_peak": 0.01784833958902524,
      "loop_rms": 0.002535427161466144,
      "loop_score": 0.022919193911957528,
      "move_peak": 0.0186920166015625,
      "move_rms": 0.004070763852698966,
      "move_score": 0.02683354430696043,
      "overshoot": 0.0029754638671875,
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
    "pos_gain_rad_s": 186.60000000000002,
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

**[    62.5s | position | accept]** 186.6 rad/s accepted (pos_186.6rads: peak=0.01869 rms=0.00257 score=0.02384 stable dom=36.9Hz tq=52% lag=+0.00083 over=0.00298)

**[    63.1s | position | write]** SDO write pos_gain_rad_s=207.84
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "pos_gain_rad_s"
  ]
}
```

**[    66.7s | measure | measurement]** pos_207.8rads: peak=0.01785 rms=0.00235 score=0.02255 stable dom=36.9Hz tq=51% lag=+0.00072 over=0.00252
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/16_pos_207.8rads.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.08828417739243316,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.017852783203125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003285993957954075,
        "prominence": 67.9383167748887
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.0002247293521944987,
        "prominence": 46.46306144613661
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00021554412985316467,
        "prominence": 44.564005778177105
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00020475036325144294,
        "prominence": 42.33238166697953
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.00018958323888140967,
        "prominence": 39.19656062409174
      }
    ],
    "ring_score": 0.18092660646048905,
    "rms": 0.0023495433825605335,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0007156632904313569,
      "lag_per_speed": 1.6047493553120777e-05,
      "legs": 6,
      "loop_peak": 0.017117126979309182,
      "loop_rms": 0.0023187997460814643,
      "loop_score": 0.02175472647147211,
      "move_peak": 0.017852783203125,
      "move_rms": 0.0037198791403503318,
      "move_score": 0.025292541483825662,
      "overshoot": 0.0025177001953125,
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
    "pos_gain_rad_s": 207.8,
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

**[    66.7s | position | accept]** 207.8 rad/s accepted (pos_207.8rads: peak=0.01785 rms=0.00235 score=0.02255 stable dom=36.9Hz tq=51% lag=+0.00072 over=0.00252)

**[    66.7s | position | done]** reached cap

**[    66.7s | integral | start]** integral tighten from 3.00 ms toward 3.00 ms (lower = stronger)

**[    66.7s | integral | skip]** already at/below floor

**[    66.7s | feedforward | start]** speed FF trim from 100% (lag +0.00072 mm at 46.9165 mm/s, limit 100%, may end a move 0.01414 mm past the target)

**[    66.7s | feedforward | done]** speed FF settled at 100%

**[    67.3s | feedforward | write]** SDO write speed_ff_filter_hz=636
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    70.9s | measure | measurement]** sff_filter_636hz: peak=0.01740 rms=0.00202 score=0.02144 stable dom=36.9Hz tq=51% lag=+0.00065 over=0.00206
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/17_sff_filter_636hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12028842052255083,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.01739501953125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00031537614776435666,
        "prominence": 64.44959443490669
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00023449797982424105,
        "prominence": 47.921505169660605
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.0002048653455850441,
        "prominence": 41.865843470789365
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00020235092474275976,
        "prominence": 41.35200181005291
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00019612722844383206,
        "prominence": 40.0801405574016
      }
    ],
    "ring_score": 0.21054624752398038,
    "rms": 0.0020216635249084617,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006488245776575855,
      "lag_per_speed": 1.3859831312904002e-05,
      "legs": 6,
      "loop_peak": 0.01675965107743982,
      "loop_rms": 0.0019950101056917277,
      "loop_score": 0.020749671288823275,
      "move_peak": 0.01739501953125,
      "move_rms": 0.003203430225369734,
      "move_score": 0.023801879981989467,
      "overshoot": 0.0020599365234375,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 636.0,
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

**[    70.9s | feedforward | accept]** filter 636 Hz accepted: error while moving +5.9%, lag +0.00065, past target 0.00206 (allowed 0.01414)

**[    71.5s | feedforward | write]** SDO write speed_ff_filter_hz=1250
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "speed_ff_filter_hz"
  ]
}
```

**[    75.2s | measure | measurement]** sff_filter_1250hz: peak=0.01686 rms=0.00188 score=0.02062 stable dom=36.9Hz tq=50% lag=+0.00062 over=0.00183
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/18_sff_filter_1250hz.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1418010401959379,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0168609619140625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003131408968422232,
        "prominence": 62.72834862098796
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00023658289793853737,
        "prominence": 47.3922590415572
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.0002023100490908446,
        "prominence": 40.5267258824192
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.0001993318102123366,
        "prominence": 39.93012541109284
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.00019905186723824384,
        "prominence": 39.874047266558
      }
    ],
    "ring_score": 0.226736577721377,
    "rms": 0.0018775895983104058,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006249147942263177,
      "lag_per_speed": 1.296021124387356e-05,
      "legs": 6,
      "loop_peak": 0.01626683423724102,
      "loop_rms": 0.0018524933235577476,
      "loop_score": 0.019971820884356513,
      "move_peak": 0.0168609619140625,
      "move_rms": 0.002977065206783072,
      "move_score": 0.022815092327628645,
      "overshoot": 0.0018310546875,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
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

**[    75.2s | feedforward | accept]** filter 1250 Hz accepted: error while moving +4.1%, lag +0.00062, past target 0.00183 (allowed 0.01414)

**[    75.2s | feedforward | start]** torque FF 125% (search 50-200%)

**[    75.8s | feedforward | write]** SDO write torque_ff_pct=143.8
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    79.4s | measure | measurement]** ff_143.8pct: peak=0.01656 rms=0.00188 score=0.02032 stable dom=36.9Hz tq=51% lag=+0.00067 over=0.00175
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/19_ff_143.8pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.12842978320627332,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0165557861328125,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00030622634330938043,
        "prominence": 61.40718554147944
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021917820197103437,
        "prominence": 43.951530654191366
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.0001915299709492414,
        "prominence": 38.40726547471384
      },
      {
        "freq_hz": 93.02971396834204,
        "magnitude": 0.0001904160642471895,
        "prominence": 38.1838951572239
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00018994928866221077,
        "prominence": 38.090293233094
      }
    ],
    "ring_score": 0.22138588354049674,
    "rms": 0.0018827213406479226,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006656701068932515,
      "lag_per_speed": 1.388065317220004e-05,
      "legs": 6,
      "loop_peak": 0.015919463154214268,
      "loop_rms": 0.0018539848026402177,
      "loop_score": 0.019627432759494703,
      "move_peak": 0.0165557861328125,
      "move_rms": 0.0029757170596341146,
      "move_score": 0.02250722025208073,
      "overshoot": 0.0017547607421875,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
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

**[    79.4s | feedforward | stall]** 143.8% no better - back to 125%

**[    80.0s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    80.6s | feedforward | write]** SDO write torque_ff_pct=108.7
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    84.4s | measure | measurement]** ff_108.7pct: peak=0.01724 rms=0.00190 score=0.02104 stable dom=36.9Hz tq=53% lag=+0.00060 over=0.00160
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/20_ff_108.7pct.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.14916711039832434,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.017242431640625,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.00032804420934764864,
        "prominence": 68.1890838134538
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00022715500531801262,
        "prominence": 47.217695831540624
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021716076598370467,
        "prominence": 45.140237963974315
      },
      {
        "freq_hz": 94.97361843932232,
        "magnitude": 0.0002074759306686994,
        "prominence": 43.12709452721721
      },
      {
        "freq_hz": 53.04082199389054,
        "magnitude": 0.00019615254039816334,
        "prominence": 40.7733519943266
      }
    ],
    "ring_score": 0.23329472552428632,
    "rms": 0.0018980550374074199,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0005958970116074608,
      "lag_per_speed": 1.2066927556863543e-05,
      "legs": 6,
      "loop_peak": 0.01668925426559406,
      "loop_rms": 0.0018765557124137955,
      "loop_score": 0.02044236569042165,
      "move_peak": 0.017242431640625,
      "move_rms": 0.0030113692696564064,
      "move_score": 0.023265170179937813,
      "overshoot": 0.0016021728515625,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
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

**[    84.4s | feedforward | stall]** 108.7% no better - back to 125%

**[    85.0s | feedforward | write]** SDO write torque_ff_pct=125
```json
{
  "failed": [],
  "skipped": [],
  "written": [
    "torque_ff_pct"
  ]
}
```

**[    89.6s | rest | standstill]** verify: rest FERR rms 0.00006 mm, torque rms 0.51% (about mean -6.2%)
```json
{
  "ferr_peak": 0.0002288818359375,
  "ferr_rms": 6.0748380241071724e-05,
  "n": 1000.0,
  "torque_mean_pct": -6.181,
  "torque_peak_pct": 7.800000000000001,
  "torque_rms_pct": 0.5136720743820905
}
```

**[    89.6s | measure | measurement]** verify: peak=0.01701 rms=0.00188 score=0.02077 stable dom=36.9Hz tq=51% lag=+0.00063 over=0.00145
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261209_023320_Y/Y/21_verify.csv",
  "fft": {
    "fs_hz": 999.9999999999991,
    "gate_min_hz": 35.30369206012501,
    "gate_reason": "peak at 36.9 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.14039278271975467,
    "ms": null,
    "n_samples": 3601,
    "peak_abs": 0.0170135498046875,
    "peaks": [
      {
        "freq_hz": 36.934184948625344,
        "magnitude": 0.0003246882905678418,
        "prominence": 68.28132579154351
      },
      {
        "freq_hz": 38.87808941960563,
        "magnitude": 0.00022927453812016636,
        "prominence": 48.21599635056035
      },
      {
        "freq_hz": 54.98472646487082,
        "magnitude": 0.00021918706147668897,
        "prominence": 46.09461932799123
      },
      {
        "freq_hz": 41.09969452929738,
        "magnitude": 0.0001965256636813288,
        "prominence": 41.32897076379257
      },
      {
        "freq_hz": 76.92307692307685,
        "magnitude": 0.00019402113185876285,
        "prominence": 40.80227251719786
      }
    ],
    "ring_score": 0.2280785661818895,
    "rms": 0.001880188600255557,
    "sensitivity": "|S| n/a (only 0 coherent bins (the move did not excite enough frequencies))",
    "tracking": {
      "cruise_lag": 0.0006254581983952102,
      "lag_per_speed": 1.2833337985931559e-05,
      "legs": 6,
      "loop_peak": 0.016425238307291912,
      "loop_rms": 0.0018556189852648355,
      "loop_score": 0.020136476277821582,
      "move_peak": 0.0170135498046875,
      "move_rms": 0.0029810533677444148,
      "move_score": 0.02297565654017633,
      "overshoot": 0.0014495849609375,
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
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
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

**[    89.6s | verify | ok]** verify: peak=0.01701 rms=0.00188 score=0.02077 stable dom=36.9Hz tq=51% lag=+0.00063 over=0.00145

**[    89.8s | finalize | preset]** final tune saved as backup 20261209_023450_one_click

**[    89.8s | finalize | result]** campaign status: improved
```json
{
  "baseline_score": 0.06573487742469736,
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
  "final_score": 0.020773927005198613,
  "final_values": {
    "inertia_ratio_pct": 100.0,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 207.8,
    "speed_ff_filter_hz": 1250.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 86.60000000000001,
    "torque_ff_pct": 125.0
  },
  "improvement_pct": 68.39740512333623,
  "measurements": 20,
  "notch_applied": false,
  "preset": "20261209_023450_one_click",
  "reason": "score improved 68.4%"
}
```


---

**FINAL STATUS: IMPROVED** 2026-12-09T02:34:50
**[    90.4s | finalize | ferr-window]** 6065 restored to its value before the run

