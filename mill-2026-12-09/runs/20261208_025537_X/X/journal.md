# DJR A6 Autotune tune: axis X

- started: 2026-12-08T02:55:37
- engine: djr_a6_autotune v3.0
- profile: balanced
- stimulus: 3x 0<->8 mm @ F1800 (~3.6s per measurement)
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
    "ms_max": 0.0,
    "noise_k": 2.0,
    "notch_depth_pct": 10.0,
    "notch_max_hz": 500.0,
    "notch_min_hz": 40.0,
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
      "feed": 1800.0,
      "settle_s": 0.5,
      "stroke": 8.0,
      "unit": "mm"
    },
    "sweep_enabled": true,
    "sweep_feed": 0.0,
    "sweep_ferr": 0.0,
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
  "spec": "3x 0<->8 mm @ F1800 (~3.6s per measurement)"
}
```

**[     0.1s | baseline | params]** baseline snapshot (14 keys)
```json
{
  "abort_ferr": 0.4000244140625,
  "values": {
    "following_error": 0.500030517578125,
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0,
    "torque_ff_source": 1.0,
    "torque_filter_hz": 600.0
  }
}
```

**[     0.2s | baseline | backup]** baseline backup saved: 20261208_025538_pre_one_click

**[     5.9s | sweep | ok]** travel check passed: the test stroke is free; out torque +7.9% mean, 16.0% peak; back torque -7.0% mean, 15.5% peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05,
  "legs": {
    "back": {
      "ferr_peak": 0.001068115234375,
      "torque_mean_pct": -6.951401206101456,
      "torque_peak_pct": 15.5
    },
    "out": {
      "ferr_peak": 0.000762939453125,
      "torque_mean_pct": 7.860411493437389,
      "torque_peak_pct": 16.0
    }
  }
}
```

**[     9.9s | measure | measurement]** warmup_1: peak=0.00305 rms=0.00073 score=0.00452 stable dom=27.3Hz tq=20% lag=+0.00004 over=0.00137
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261208_025537_X/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03370990603245306,
    "ms": 0.04014259033475519,
    "n_samples": 3997,
    "peak_abs": 0.0030517578125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 5.428971694000191e-05,
        "prominence": 15.77237802784864
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.712203696854166e-05,
        "prominence": 13.690006550070468
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.2189831225964936e-05,
        "prominence": 12.25709037611034
      },
      {
        "freq_hz": 41.53114836127553,
        "magnitude": 3.224801058711531e-05,
        "prominence": 9.368768936263862
      },
      {
        "freq_hz": 423.06730047540316,
        "magnitude": 3.2072711280379986e-05,
        "prominence": 9.31784056364212
      }
    ],
    "ring_score": 0.2893622690144111,
    "rms": 0.0007334952545376133,
    "sensitivity": "Ms 0.04 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 4.223999547344421e-05,
      "lag_per_speed": 3.4112617732070707e-06,
      "legs": 6,
      "loop_peak": 0.003009493684097926,
      "loop_rms": 0.0007307580215881449,
      "loop_score": 0.004471009727274216,
      "move_peak": 0.0030517578125,
      "move_rms": 0.0010641582998285682,
      "move_score": 0.005180074412157136,
      "overshoot": 0.001373291015625,
      "v_cruise": 29.967385587571474
    }
  },
  "gains": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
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
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[     9.9s | baseline | warmup]** warm-up move (not scored): warmup_1: peak=0.00305 rms=0.00073 score=0.00452 stable dom=27.3Hz tq=20% lag=+0.00004 over=0.00137

**[    13.9s | measure | measurement]** baseline_1: peak=0.00298 rms=0.00073 score=0.00443 stable dom=27.3Hz tq=20% lag=+0.00004 over=0.00137
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261208_025537_X/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03380942718420145,
    "ms": 0.04022269461780632,
    "n_samples": 3997,
    "peak_abs": 0.0029754638671875,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 5.617093361470865e-05,
        "prominence": 15.965977020351689
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.390074585313482e-05,
        "prominence": 12.478309587574865
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 4.070528241599119e-05,
        "prominence": 11.57003385627298
      },
      {
        "freq_hz": 38.02852139104747,
        "magnitude": 3.2067891689042844e-05,
        "prominence": 9.114949473873732
      },
      {
        "freq_hz": 423.06730047540316,
        "magnitude": 3.165969347398028e-05,
        "prominence": 8.998923570403065
      }
    ],
    "ring_score": 0.28820253387478395,
    "rms": 0.0007290273954436751,
    "sensitivity": "Ms 0.04 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 4.1203096359755006e-05,
      "lag_per_speed": 3.340540660720931e-06,
      "legs": 6,
      "loop_peak": 0.0030122010885332154,
      "loop_rms": 0.000726386538568978,
      "loop_score": 0.004464974165671171,
      "move_peak": 0.0029754638671875,
      "move_rms": 0.0010571270354068523,
      "move_score": 0.005089717938001205,
      "overshoot": 0.001373291015625,
      "v_cruise": 29.967385587571474
    }
  },
  "gains": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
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
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    17.9s | measure | measurement]** baseline_2: peak=0.00305 rms=0.00073 score=0.00451 stable dom=27.3Hz tq=18% lag=+0.00004 over=0.00145
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261208_025537_X/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03503095618971755,
    "ms": 0.039773635629050896,
    "n_samples": 3997,
    "peak_abs": 0.0030517578125,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 5.4820958355588484e-05,
        "prominence": 15.719760464731726
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.318438643392344e-05,
        "prominence": 12.383005166645077
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.7308471391422644e-05,
        "prominence": 10.698102535427022
      },
      {
        "freq_hz": 38.02852139104747,
        "magnitude": 3.458465291394907e-05,
        "prominence": 9.917055007261546
      },
      {
        "freq_hz": 32.77458093570539,
        "magnitude": 2.9931277685533047e-05,
        "prominence": 8.582712337278668
      }
    ],
    "ring_score": 0.2903145944452656,
    "rms": 0.0007285078419377904,
    "sensitivity": "Ms 0.04 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 4.196712728563126e-05,
      "lag_per_speed": 3.3395490005415237e-06,
      "legs": 6,
      "loop_peak": 0.003073089033612813,
      "loop_rms": 0.0007258666664685842,
      "loop_score": 0.004524822366549981,
      "move_peak": 0.0030517578125,
      "move_rms": 0.001055845361567613,
      "move_score": 0.0051634485356352264,
      "overshoot": 0.0014495849609375,
      "v_cruise": 29.967385587571474
    }
  },
  "gains": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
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
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    22.0s | measure | measurement]** baseline_3: peak=0.00298 rms=0.00073 score=0.00443 stable dom=27.3Hz tq=18% lag=+0.00004 over=0.00145
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261208_025537_X/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 27.3 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.03273512339514011,
    "ms": 0.040256915081571934,
    "n_samples": 3997,
    "peak_abs": 0.0029754638671875,
    "peaks": [
      {
        "freq_hz": 27.27045283963273,
        "magnitude": 5.419866978550975e-05,
        "prominence": 15.516035761828752
      },
      {
        "freq_hz": 46.785088816617616,
        "magnitude": 4.295233344920301e-05,
        "prominence": 12.29642617594289
      },
      {
        "freq_hz": 34.52589442081942,
        "magnitude": 3.721512331559461e-05,
        "prominence": 10.653973363752401
      },
      {
        "freq_hz": 25.5191393545187,
        "magnitude": 3.242708240469706e-05,
        "prominence": 9.28324942723159
      },
      {
        "freq_hz": 30.022516887669056,
        "magnitude": 3.052979083762823e-05,
        "prominence": 8.740091377010835
      }
    ],
    "ring_score": 0.28489130613906427,
    "rms": 0.0007278248649046112,
    "sensitivity": "Ms 0.04 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 4.016619724606581e-05,
      "lag_per_speed": 3.3243216689447983e-06,
      "legs": 6,
      "loop_peak": 0.0030086263933337123,
      "loop_rms": 0.0007252052990592034,
      "loop_score": 0.00445903699145212,
      "move_peak": 0.0029754638671875,
      "move_rms": 0.0010547943353934387,
      "move_score": 0.005085052537974377,
      "overshoot": 0.0014495849609375,
      "v_cruise": 29.967385587571474
    }
  },
  "gains": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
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
    "fs_hz": 1000.0000000001102,
    "machine_fault": false,
    "position_drift": null,
    "tripped_ferr": null
  }
}
```

**[    22.0s | baseline | noise]** baseline spread 1.8% over 3 runs -> a step must improve the score by >= 3.5%
```json
{
  "improve_pct": 3.503307660041767,
  "scores": [
    0.004433518658074851,
    0.004508773496375581,
    0.0044311135969967224
  ],
  "spread_pct": 1.7516538300208835
}
```

**[    22.0s | finalize | result]** campaign status: dry_run
```json
{
  "baseline_score": 0.004433518658074851,
  "baseline_values": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
    "torque_ff_pct": 120.0
  },
  "final_score": 0.004433518658074851,
  "final_values": {
    "integral_ms": 3.0,
    "manual_mode": 0.0,
    "notch_depth_pct": 100.0,
    "notch_freq_hz": 8000.0,
    "notch_width_pct": 0.0,
    "pos_gain_rad_s": 360.0,
    "speed_ff_filter_hz": 318.0,
    "speed_ff_pct": 100.0,
    "speed_ff_source": 1.0,
    "speed_gain_hz": 150.0,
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

**FINAL STATUS: DRY_RUN** 2026-12-08T02:55:59
