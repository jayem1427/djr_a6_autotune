# DJR A6 Autotune tune: axis X

- started: 2026-12-30T05:21:55
- engine: djr_a6_autotune v3.0
- speed ceiling: 120 Hz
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
    "pos_gain_max_rad_s": 250.00000000000003,
    "pos_step_ratio": 1.2,
    "pos_to_speed_ratio": 2.0,
    "racking_gate_floor": 0.002,
    "racking_gate_ratio": 0.5,
    "rescue_max_steps": 3,
    "resonance_vs_rms": 0.1,
    "rest_capture_s": 1.0,
    "rest_ferr_rms_max": 0.002,
    "rest_noise_floor_pct": 0.9,
    "rest_noise_max_pct": 0.0,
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
      "feed": 1800.0,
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
    "torque_filter_max_hz": 1000.0000000000001,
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

**[     0.0s | preflight | info]** 0x6072 torque limit 80 %  guard 64 %

**[     0.0s | preflight | stimulus]** test move +8 mm  F1800  3 cycles
```json
{
  "direction": 1.0,
  "spec": "3x 0<->8 mm @ F1800 (~3.6s per measurement)"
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

**[     0.2s | baseline | backup]** backup saved  20261230_052156_pre_one_click

**[     6.3s | sweep | ok]** passed  +8 mm  F180  out trq +7.3 % mean 15.7 % peak  back trq -7.4 % mean 17.8 % peak
```json
{
  "feed": 180.0,
  "ferr_limit": 0.05,
  "legs": {
    "back": {
      "ferr_peak": 0.0009918212890625,
      "torque_mean_pct": -7.425753813409011,
      "torque_peak_pct": 17.8
    },
    "out": {
      "ferr_peak": 0.001068115234375,
      "torque_mean_pct": 7.308229868747784,
      "torque_peak_pct": 15.700000000000001
    }
  }
}
```

**[    21.7s | measure | measurement]** warmup_1: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 21 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 1.1 µm, rest noise 0.90 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/X/02_warmup_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.15664620066145576,
    "ms": 0.017737479223987027,
    "n_samples": 3997,
    "peak_abs": 0.00213623046875,
    "peaks": [
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 7.59626429937116e-05,
        "prominence": 19.65254022775282
      },
      {
        "freq_hz": 381.7863397548582,
        "magnitude": 7.004962897668174e-05,
        "prominence": 18.12276531133021
      },
      {
        "freq_hz": 385.28896672508625,
        "magnitude": 6.426157482429721e-05,
        "prominence": 16.62531916428705
      },
      {
        "freq_hz": 375.2814610958632,
        "magnitude": 5.073409928349737e-05,
        "prominence": 13.125582362507798
      },
      {
        "freq_hz": 379.03427570682186,
        "magnitude": 4.83159638584003e-05,
        "prominence": 12.49997875203563
      }
    ],
    "rest_noise_pct": 0.8951005962442428,
    "ring_score": 0.6774590375244637,
    "rms": 0.0004960350667100009,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.0546974542314915e-05,
      "lag_per_speed": 2.0550195206556106e-06,
      "legs": 4,
      "loop_peak": 0.0019239571304631071,
      "loop_rms": 0.0004792048378688375,
      "loop_score": 0.0028823668062007823,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0007111341471006477,
      "move_score": 0.0033296169270137952,
      "overshoot": 0.001068115234375,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    21.7s | baseline | warmup]** warm-up move (not scored): warmup_1: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 21 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 1.1 µm, rest noise 0.90 %, stable

**[    25.8s | measure | measurement]** baseline_1: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 21 %, strongest at 381.8 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 0.87 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/X/03_baseline_1.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 381.8 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.17098631414446477,
    "ms": 0.018494321009516066,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 381.7863397548582,
        "magnitude": 8.557529138863198e-05,
        "prominence": 21.986920171826455
      },
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 8.088970229700625e-05,
        "prominence": 20.783048450867977
      },
      {
        "freq_hz": 377.2829622217078,
        "magnitude": 6.735480519842286e-05,
        "prominence": 17.305517761676878
      },
      {
        "freq_hz": 375.5316487365938,
        "magnitude": 5.964517951059275e-05,
        "prominence": 15.324678178167126
      },
      {
        "freq_hz": 379.03427570682186,
        "magnitude": 5.7044677493294855e-05,
        "prominence": 14.656529354678598
      }
    ],
    "rest_noise_pct": 0.8732351319934815,
    "ring_score": 0.7009743118455558,
    "rms": 0.0004948225473077126,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.0792555911346565e-05,
      "lag_per_speed": 2.0615480009991085e-06,
      "legs": 4,
      "loop_peak": 0.0020042080186247774,
      "loop_rms": 0.00048156937358879304,
      "loop_score": 0.0029673467658023634,
      "move_peak": 0.001983642578125,
      "move_rms": 0.0007150220242206376,
      "move_score": 0.0034136866265662754,
      "overshoot": 0.0009918212890625,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    29.9s | measure | measurement]** baseline_2: peak 1.9 µm, RMS 0.48 µm, score 2.9, torque 21 %, strongest at 383.5 Hz, lag +0.0 µm, overshoot 1.0 µm, rest noise 0.83 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/X/04_baseline_2.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 383.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1661942741213348,
    "ms": 0.01834726528819291,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 383.5376532399722,
        "magnitude": 8.620775097268884e-05,
        "prominence": 22.06981481683401
      },
      {
        "freq_hz": 385.03877908435567,
        "magnitude": 6.626430089158221e-05,
        "prominence": 16.964145719420273
      },
      {
        "freq_hz": 380.78558919193586,
        "magnitude": 6.309545342451071e-05,
        "prominence": 16.152897589269912
      },
      {
        "freq_hz": 379.03427570682186,
        "magnitude": 6.121428198164952e-05,
        "prominence": 15.671303940042066
      },
      {
        "freq_hz": 378.03352514389957,
        "magnitude": 5.547355504750907e-05,
        "prominence": 14.201635854272963
      }
    ],
    "rest_noise_pct": 0.8324539067941046,
    "ring_score": 0.6974321176721541,
    "rms": 0.0004935731199288228,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.0546974542314915e-05,
      "lag_per_speed": 2.0310127880268593e-06,
      "legs": 4,
      "loop_peak": 0.00189270550205081,
      "loop_rms": 0.0004796884413269423,
      "loop_score": 0.0028520823847046945,
      "move_peak": 0.0019073486328125,
      "move_rms": 0.0007125515894787312,
      "move_score": 0.003332451811769962,
      "overshoot": 0.0009918212890625,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    34.0s | measure | measurement]** baseline_3: peak 2.0 µm, RMS 0.48 µm, score 2.9, torque 21 %, strongest at 381.5 Hz, lag +0.0 µm, overshoot 0.9 µm, rest noise 0.93 %, stable
```json
{
  "csv": "~/.local/share/djr_a6_autotune/runs/20261230_052155_XYZ/X/05_baseline_3.csv",
  "fft": {
    "fs_hz": 1000.0000000001102,
    "gate_min_hz": 25.0,
    "gate_reason": "peak at 381.5 Hz",
    "gate_stable": false,
    "hf_energy_ratio": 0.1566909667828171,
    "ms": 0.018578940801359287,
    "n_samples": 3997,
    "peak_abs": 0.001983642578125,
    "peaks": [
      {
        "freq_hz": 381.5361521141276,
        "magnitude": 7.469158221378614e-05,
        "prominence": 19.380955473622254
      },
      {
        "freq_hz": 379.78483862901356,
        "magnitude": 6.855648870443353e-05,
        "prominence": 17.789022746973906
      },
      {
        "freq_hz": 383.2874655992416,
        "magnitude": 6.519747815253751e-05,
        "prominence": 16.9174274210724
      },
      {
        "freq_hz": 375.5316487365938,
        "magnitude": 5.6553881657607746e-05,
        "prominence": 14.674588886460784
      },
      {
        "freq_hz": 384.28821616216396,
        "magnitude": 5.188126011299423e-05,
        "prominence": 13.462138066473633
      }
    ],
    "rest_noise_pct": 0.9306747279992145,
    "ring_score": 0.6729568330673169,
    "rms": 0.0004906464057620103,
    "scored_from_sample": 1192,
    "sensitivity": "Ms 0.02 @ 23 Hz (GM>=inf dB, PM>=180 deg; 4 coherent bins)",
    "tracking": {
      "cruise_lag": 2.2757206863599786e-05,
      "lag_per_speed": 2.1629740524541543e-06,
      "legs": 4,
      "loop_peak": 0.001968048037277722,
      "loop_rms": 0.0004769416404991205,
      "loop_score": 0.0029219313182759633,
      "move_peak": 0.001983642578125,
      "move_rms": 0.000707029708768464,
      "move_score": 0.0033977019956619283,
      "overshoot": 0.00091552734375,
      "v_cruise": 29.967385587571474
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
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

**[    34.0s | baseline | noise]** score 2.94  spread 2.7 %  n 3  improvement limit 5.4 %
```json
{
  "improve_pct": 5.449634937705082,
  "scores": [
    0.0029496645761442164,
    0.0028695350512060332,
    0.0029407300068406725
  ],
  "spread_pct": 2.724817468852541
}
```

**[    34.0s | baseline | rest-noise]** torque noise at rest 0.87 %  limit 2.62 %
```json
{
  "limit_pct": 2.6197053959804446,
  "rest_noise_pct": 0.8732351319934815
}
```

**[    34.0s | finalize | result]** dry run  dry run, baseline only, nothing written
```json
{
  "baseline_score": 0.0029407300068406725,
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
  },
  "final_score": 0.0029407300068406725,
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
    "torque_ff_pct": 120.0,
    "torque_filter_hz": 600.0
  },
  "improvement_pct": null,
  "measurements": 4,
  "notch_applied": false,
  "preset": null,
  "reason": "dry run, baseline only, nothing written"
}
```


---

**FINAL STATUS: DRY_RUN** 2026-12-30T05:22:29
