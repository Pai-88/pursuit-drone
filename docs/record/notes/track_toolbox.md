# Person tracking: filters, range fusion and zone width, PURSUIT-1

MATLAB R2026a (Sensor Fusion and Tracking, Computer Vision, Statistics and Machine Learning toolboxes, MATLAB Coder) with
the flight Python in the loop. Prediction only: nothing is built, flown or measured. Scripts: `sim/track_toolbox/`
(`run_all.m`). Results: `sim/track_toolbox/out/` (`results.json`, `margin.json`, `recheck.txt`, `summary_*.csv`; not in
git). Figures: `docs/record/fig/trk_tb_*`. Date 2026-11-23.

Tags: (spec) a published or set value, (calc) arithmetic or a linear analysis on stated inputs, (sim) a result of this
simulation, (est) an estimate or assumption.

## 1 Summary

The rules below are now in the flight code, and section 12 holds the results of record for them.

| At 70 ms, 200 walks (sim) | Time in 3.0 +/- 0.5 m | Walks meeting MIS-01 | Walks under 2.0 m | Lock lost at a crossing | Range RMS |
|---|---|---|---|---|---|
| Code as it stands, ToF as written | 46.6 % | 0 % | 66 % | 55.0 % | 0.73 m |
| Same code, box height only | 88.9 % | 10 % | 24 % | 5.5 % | 0.34 m |
| Same code, camera gate on the ToF | 91.0 % | 75 % | 5 % | 4.5 % | 0.26 m |
| Gate, plus `kf_angle_accel_dps2` 45 | 91.1 % | 76 % | 5 % | 0.5 % | 0.25 m |
| Toolbox trackingEKF, gate | 86.0 % | 52 % | 6 % | 9.0 % | 0.25 m |
| Toolbox trackingIMM (CV + CT), gate | 84.7 % | 40 % | 3 % | 24.0 % | 0.25 m |

1. **The 4x4 zone width breaks the range fusion behind a person (sim).** At 3 m a centred person straddles the two
   middle zone columns and fills about 28 to 30 % of each zone. The zone reports what is behind them: on the person in
   0 % of zone reports at 3 m for clothes of reflectance 0.17 or 0.35, and 3 % at 0.60. Of the frames that used a ToF
   zone as written, 19 % were on the person, 67 % on the room and 14 % on the second person.
2. **A two-sided camera gate fixes it (sim).** Offer a zone only if it is within 0.35 m of the camera's box range. If
   none is left, use the camera range as the metric range. If the feet are in frame and the box range is more than 1.3 x the
   ground-plane range (a crouch), offer no metric range, so `control.py` takes its ground-plane path. Time in band rises by 44.3 points
   (95 % interval 41.6 to 47.2), and no walk has the track on the other person at a crossing.
3. **Keep the filter in `target_kf.py` and change one number (sim).** `kf_angle_accel_dps2` 30 to 45. The polar
   constant-velocity filter beat both toolbox filters by 5 to 6 points of time in band. The retune does not change time
   in band; it cuts lock loss at crossings from 22 to 3 in 600 paired walks (exact McNemar p = 3.8e-06) and bearing error
   p95 from 1.90 to 1.55 deg. Check the yaw-loop margin in `sim/simulink` before making the change (section 7).
4. **MIS-01 is still not met on every walk (sim).** With the gate and the retune, 76 % of walks meet it in full and 5 %
   go under 2.0 m. With the gate on the shipped tuning, all 10 walks under 2.0 m lost the lock at the crouch and came
   within 1.0 m of the second person (section 8). That failure is open.
5. **A bench run of the real sensor settles the zone finding** before any flight (section 9). The ToF signal and
   detection model are estimates anchored on datasheet minimums, so the numbers in item 1 are predictions.

## 2 Method

### 2.1 What runs where

| Part | Runs in | Status |
|---|---|---|
| Scene, walk, second person | `trackingScenario`, `waypointTrajectory` | model |
| Camera | `cameraIntrinsics` for the GC4653 at the 180 x 320 detector input; bearing, box and pixel noise at 30 Hz | model |
| VL53L5CX | 64 rays per zone, 4x4 at 30 Hz, return histogram, strongest target, one target per zone | model |
| Tracker, lock | `vision/pursuit/bytetrack.py`, `lock.py`, `identity.py` | flight code, unchanged |
| Range fusion | `vision/pursuit/rangefuse.py` | flight code, unchanged |
| Target filter, follow law | `vision/pursuit/target_kf.py`, `control.py`, `config.py` | flight code, unchanged |
| Reference filters | toolbox `trackingEKF` and `trackingIMM` behind the same follow law | toolbox objects, compiled with MATLAB Coder |
| Aircraft | kinematic point: a = g tan(theta) - c v, c = 0.625 per s; yaw rate as commanded; commands act after latency + 0.10 s; solid walls | model |
| Scoring | MATLAB, against the scenario's truth | model |

Each frame MATLAB sends the simulated measurements to one Python process per configuration
(`runner/pursuit_runner.py`, over named pipes). That process calls the real modules in the order of
`vision/maixcam/main.py` and returns the command, which moves the aircraft for the next frame, so the loop is closed
through the flight code. Stand-ins sit only at module edges: flat coloured blocks for the picture (no image of anyone),
random unit vectors for faces with a passing quality record (the pattern of `vision/tests/test_identity_safety.py`), and
the camera profile with `calibrated=True`, because the simulated lens is the nominal lens. The proposed gate lives in the
runner, so nothing under `vision/` is edited.

### 2.2 The walk

A 6 x 5 m room. The person starts 3 m ahead, stands, walks 1.9 m away at 1.2 to 1.6 m/s, stops, turns 90 deg, walks 1.8 m
passing behind a second person, stops, crouches for about 4 s, stands, walks back behind the second person, stops, makes a
last short walk and stands, for 60 s. Speeds, pauses, heights, clothes, wall and floor reflectance, the second person's
place and the sensor part are drawn per seed (`trk_tb_scene`).

### 2.3 Filters

| Filter | State and tuning | Source |
|---|---|---|
| `target_kf.py` as shipped | polar constant velocity; angle 6 px, angle accel 30 deg/s^2, range accel 7 m/s^2, range 3 %, gate 4 sigma | (spec) `config.py` |
| `target_kf.py` retuned | the same with angle accel 45 deg/s^2 | (sim) tuning seeds; angle accel from 30, 45, 60, 90 and range accel from 7, 10; the rest held |
| `trackingEKF` | Cartesian constant velocity; angle 3 px, accel 3 m/s^2 | (sim) tuning seeds; each from 1.5, 3, 5 |
| `trackingIMM` | constant velocity + constant turn; angle 2 px, CV 2 m/s^2, CT 5 m/s^2, turn 30 deg/s^2, stay 0.97 and 0.90 | (sim) tuning seeds; CV from 1, 2, 3 and CT from 3, 5, 8; angle, turn and stay held |

Each runs with box height only, with the ToF as written, and with the camera gate, at 45, 70 and 100 ms.

### 2.4 Statistics and checks

- Tuning on seeds 1001 to 1020, with the pick rule fixed first: highest time in band; within 0.005, fewest walks under
  2.0 m; then lowest range RMS. The picks are inside the searched grid, except range accel, which sits at its lower limit of 7
  m/s^2 (below it the repository's margin test fails).
- Evaluation on 200 fresh seeds (3001 to 3200), 33 configurations, 6,600 closed-loop walks. Every configuration sees the
  same random draws per seed, so comparisons are paired: bootstrap intervals on time in band, exact McNemar on pass or
  fail counts.
- An earlier evaluation exposed two defects in my first version of the gate (one-sided, and a crouch step passed in as
  closing speed). After fixing them I reran the tuning and used the fresh seeds above, so the rule was not fitted on them.
- Follow-ups on 200 further seeds (4001 to 4200): the box-range cap (section 8) and the gate margin (section 6).
- Sensitivity: 1,020 walks on 60 seeds, one estimated input changed at a time.
- The compiled loop reproduced 30 of 30 saved interpreted runs exactly. Compiled and interpreted filters agree to 1.5e-13.
- Code version: files under `vision/` were rewritten at 01:53 on 23 Nov while the evaluation was running (not by this
  study). `tb_recheck` reran 12 saved seeds, all 13 configurations, on the code as it stands: 6,084 stored values
  compared, 0 differ. Working tree on `onboard-build` (dbab549 plus uncommitted edits), sha-256 prefixes: `target_kf.py` 5d4d444c5f, `rangefuse.py` cc82bf47a0, `control.py` 8fcf60b7a9, `config.py` 8592c6c3c9, `bytetrack.py` f4cbf29fe2, `lock.py` 7ae7a814d6, `identity.py` aadd14696e, `geometry.py` b353b0d704.

## 3 Inputs and sources

| Input | Value | Tag and source |
|---|---|---|
| Detector input, rate | 180 x 320 px, 30 Hz | (spec) `vision/configs/maixcam_device.yaml` |
| Focal length at that input | 187.4 px | (calc) `gc4653_portrait.yaml`, nominal lens |
| Box-edge noise | 0.6 px + 1.0 % of box height, frame correlation 0.70 | (est) |
| Detection | 98 % per frame when clear; falls to 0 at 25 % visible | (est) |
| Latency, exposure to command | 45, 70, 100 ms | (est) 45 to 70 from the brief, 100 as the margin case |
| Response after the command | 0.10 s pure delay | (spec) `fc_response_s` |
| ToF | 4x4, 30 Hz, 45 x 45 deg, 11.25 deg zones | (spec) `firmware/src/companion/tof.h`, DS13754 |
| ToF range, 90 % detection, 17 % grey, inner zones | dark 2.4 m typical, 1.9 m minimum; 5 klx 1.0 and 0.9 m | (spec) DS13754 Rev 2 Table 17; the repository cites the same minimums from Rev 13 tables 19 and 20 |
| ToF range, same, corner zones | dark 2.2 and 1.8 m; 5 klx 0.95 and 0.85 m | (spec) DS13754 Rev 2 Table 17 |
| ToF accuracy | +/-5 % dark, 8 % at 5 klx (2.7 sigma) | (spec) DS13754 Rev 2 Table 19 |
| Target order, targets per zone | strongest, one | (spec) UM2884 Rev 2 sections 4.9 and 4.10; `tof_hw.cpp` keeps them |
| Part-to-part spread | typical to minimum = 3 sigma | (est) |
| Detection roll-off | 90 % at rated signal, 10 % at 1.25 x range | (est) |
| Return merge distance, bin | 0.6 m, 0.2 m | (est) |
| Clothes reflectance at 940 nm | 0.12 to 0.60, log-uniform | (est) |
| Wall, floor reflectance | 0.60 to 0.85, 0.25 to 0.50 | (est) |
| Person | 1.75 m (sd 0.07), 0.44 m shoulders, 0.26 m deep; crouch 0.60 of height | (est); 0.44 m gives the 8.4 deg of `vision_arch.md` |
| Follow law, tracker, lock | all gains and thresholds | (spec) `vision/pursuit/config.py` |
| Drag | 0.08 N per m/s on 128 g | (est) `sim/simulink/pursuit_params.m` |

## 4 Results (sim)

Definitions. Range and bearing error: estimate minus truth to the body axis at the exposure, pooled over frames with an
estimate. Band: share of the 60 s within 3.0 +/- 0.5 m. MIS-01: band at least 90 % and never under 2.0 m. Wall: walks with
the aircraft against a wall at a frame time. Walk-start lag: median time from the person reaching half peak speed to the
aircraft reaching that speed. Excursion: mean peak range above 3 m in the 6 s after the walk starts. Lost at crossing:
lock released from 1 s before to 3 s after a crossing. On other person: the locked track on the second person for 5 frames
or more around a crossing.

### 4.1 At 70 ms

| Configuration | Band % | Band, worst 5 % | MIS-01 % | Under 2.0 m % | Wall % | Closest p05 m | Closest min m | Range RMS m | Range p95 m | Range bias m | Bearing RMS deg | Bearing p95 deg | Walk-start lag s | Excursion m | Lost at crossing % | On other person % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| target_kf.py, ToF as written | 46.6 | 15.5 | 0 | 66 | 10.0 | 1.43 | 0.40 | 0.73 | 1.50 | 0.05 | 1.46 | 1.95 | 0.93 | 1.36 | 55.0 | 9.0 |
| target_kf.py, box height only | 88.9 | 87.6 | 10 | 24 | 0.0 | 1.94 | 1.84 | 0.34 | 0.82 | -0.12 | 1.26 | 1.95 | 0.80 | 1.08 | 5.5 | 0.0 |
| target_kf.py, ground plane as written | 73.6 | 38.7 | 14 | 4 | 9.0 | 2.15 | 0.99 | 0.33 | 0.57 | -0.29 | 1.20 | 1.80 | 0.93 | 1.37 | 16.5 | 0.5 |
| target_kf.py, camera rule, no ToF | 89.6 | 37.7 | 83 | 11 | 0.0 | 1.45 | 1.00 | 0.26 | 0.40 | -0.21 | 1.21 | 1.90 | 0.80 | 1.08 | 2.5 | 0.0 |
| target_kf.py, camera gate | 91.0 | 62.6 | 75 | 5 | 0.0 | 2.09 | 0.99 | 0.26 | 0.41 | -0.22 | 1.21 | 1.90 | 0.80 | 1.08 | 4.5 | 0.0 |
| target_kf.py retuned, camera gate | 91.1 | 62.2 | 76 | 5 | 0.0 | 2.09 | 0.99 | 0.25 | 0.41 | -0.22 | 1.06 | 1.55 | 0.80 | 1.08 | 0.5 | 0.0 |
| target_kf.py retuned, camera rule, no ToF | 89.9 | 37.8 | 84 | 10 | 0.0 | 1.45 | 1.00 | 0.25 | 0.40 | -0.21 | 1.07 | 1.55 | 0.80 | 1.08 | 1.0 | 0.0 |
| trackingEKF, ToF as written | 50.1 | 22.9 | 1 | 42 | 0.0 | 1.67 | 1.03 | 0.73 | 1.54 | 0.11 | 2.19 | 2.10 | 0.93 | 1.29 | 64.5 | 11.0 |
| trackingEKF, box height only | 84.2 | 48.9 | 2 | 80 | 0.0 | 1.70 | 1.33 | 0.34 | 0.75 | -0.12 | 1.12 | 1.70 | 0.90 | 1.18 | 12.0 | 0.0 |
| trackingEKF, camera gate | 86.0 | 40.8 | 52 | 6 | 0.0 | 1.90 | 1.44 | 0.25 | 0.40 | -0.21 | 1.09 | 1.75 | 0.90 | 1.17 | 9.0 | 0.0 |
| trackingIMM, ToF as written | 50.5 | 17.9 | 2 | 36 | 0.5 | 1.68 | 1.05 | 0.73 | 1.55 | 0.09 | 1.85 | 1.95 | 0.97 | 1.32 | 61.0 | 7.0 |
| trackingIMM, box height only | 83.0 | 51.8 | 11 | 14 | 0.0 | 1.93 | 1.43 | 0.34 | 0.80 | -0.11 | 1.45 | 2.35 | 0.93 | 1.21 | 27.0 | 0.0 |
| trackingIMM, camera gate | 84.7 | 51.8 | 40 | 3 | 0.0 | 2.21 | 1.06 | 0.25 | 0.40 | -0.21 | 1.41 | 2.15 | 0.93 | 1.21 | 24.0 | 0.0 |

### 4.2 At 45 ms

| Configuration | Band % | Band, worst 5 % | MIS-01 % | Under 2.0 m % | Wall % | Closest p05 m | Closest min m | Range RMS m | Range p95 m | Range bias m | Bearing RMS deg | Bearing p95 deg | Walk-start lag s | Excursion m | Lost at crossing % | On other person % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| target_kf.py, ToF as written | 47.1 | 17.6 | 0 | 65 | 8.5 | 1.52 | 1.09 | 0.72 | 1.50 | 0.03 | 1.39 | 1.80 | 0.93 | 1.34 | 51.5 | 8.0 |
| target_kf.py, box height only | 89.0 | 87.7 | 12 | 12 | 0.0 | 1.97 | 1.87 | 0.34 | 0.82 | -0.12 | 1.24 | 1.90 | 0.77 | 1.05 | 4.0 | 0.0 |
| target_kf.py, camera gate | 90.8 | 60.8 | 77 | 6 | 0.0 | 1.79 | 1.00 | 0.26 | 0.41 | -0.22 | 1.19 | 1.85 | 0.77 | 1.06 | 2.0 | 0.0 |
| target_kf.py retuned, camera gate | 90.9 | 61.6 | 78 | 6 | 0.0 | 1.70 | 1.01 | 0.25 | 0.41 | -0.22 | 1.06 | 1.55 | 0.77 | 1.06 | 0.5 | 0.0 |
| trackingEKF, ToF as written | 49.7 | 21.1 | 1 | 44 | 0.0 | 1.72 | 1.52 | 0.74 | 1.56 | 0.09 | 2.97 | 2.10 | 0.90 | 1.28 | 62.5 | 11.5 |
| trackingEKF, box height only | 84.5 | 42.4 | 2 | 73 | 0.0 | 1.64 | 1.31 | 0.33 | 0.75 | -0.12 | 1.10 | 1.55 | 0.87 | 1.16 | 10.0 | 0.0 |
| trackingEKF, camera gate | 88.7 | 51.6 | 56 | 4 | 0.0 | 2.22 | 1.27 | 0.25 | 0.40 | -0.21 | 1.06 | 1.65 | 0.87 | 1.16 | 6.0 | 0.0 |
| trackingIMM, ToF as written | 50.5 | 16.8 | 2 | 42 | 0.5 | 1.70 | 0.23 | 0.72 | 1.55 | 0.08 | 2.37 | 2.05 | 0.97 | 1.31 | 62.5 | 8.5 |
| trackingIMM, box height only | 83.9 | 55.3 | 11 | 12 | 0.0 | 1.95 | 1.51 | 0.34 | 0.80 | -0.11 | 1.44 | 2.30 | 0.90 | 1.19 | 23.5 | 0.0 |
| trackingIMM, camera gate | 84.9 | 50.1 | 40 | 4 | 0.0 | 2.21 | 1.39 | 0.25 | 0.40 | -0.21 | 1.34 | 2.10 | 0.90 | 1.19 | 18.5 | 0.0 |

### 4.3 At 100 ms

| Configuration | Band % | Band, worst 5 % | MIS-01 % | Under 2.0 m % | Wall % | Closest p05 m | Closest min m | Range RMS m | Range p95 m | Range bias m | Bearing RMS deg | Bearing p95 deg | Walk-start lag s | Excursion m | Lost at crossing % | On other person % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| target_kf.py, ToF as written | 45.5 | 17.5 | 0 | 71 | 11.5 | 1.47 | 0.02 | 0.78 | 1.49 | 0.05 | 1.47 | 1.90 | 0.93 | 1.38 | 53.0 | 11.5 |
| target_kf.py, box height only | 88.9 | 87.6 | 7 | 42 | 0.0 | 1.91 | 1.80 | 0.35 | 0.81 | -0.12 | 1.28 | 1.95 | 0.80 | 1.10 | 8.0 | 0.0 |
| target_kf.py, camera gate | 89.5 | 39.6 | 72 | 6 | 0.0 | 1.84 | 1.15 | 0.26 | 0.41 | -0.22 | 1.22 | 1.90 | 0.80 | 1.10 | 4.5 | 0.0 |
| target_kf.py retuned, camera gate | 88.8 | 38.6 | 70 | 8 | 0.0 | 1.77 | 1.15 | 0.25 | 0.41 | -0.21 | 1.07 | 1.55 | 0.80 | 1.10 | 0.5 | 0.0 |
| trackingEKF, ToF as written | 49.6 | 24.3 | 2 | 42 | 0.5 | 1.74 | 1.34 | 0.75 | 1.56 | 0.09 | 2.75 | 2.05 | 0.97 | 1.32 | 60.0 | 14.5 |
| trackingEKF, box height only | 83.6 | 48.8 | 0 | 88 | 0.0 | 1.66 | 1.20 | 0.34 | 0.74 | -0.12 | 1.13 | 1.80 | 0.90 | 1.20 | 13.0 | 0.0 |
| trackingEKF, camera gate | 85.1 | 49.2 | 45 | 4 | 0.0 | 2.12 | 1.13 | 0.25 | 0.40 | -0.21 | 1.13 | 1.95 | 0.90 | 1.20 | 11.5 | 0.0 |
| trackingIMM, ToF as written | 49.1 | 15.5 | 2 | 48 | 1.0 | 1.63 | 1.33 | 0.75 | 1.56 | 0.08 | 1.93 | 2.10 | 1.00 | 1.35 | 58.0 | 12.0 |
| trackingIMM, box height only | 82.8 | 51.4 | 10 | 20 | 0.0 | 1.92 | 1.35 | 0.35 | 0.80 | -0.11 | 1.52 | 2.45 | 0.93 | 1.23 | 29.0 | 0.0 |
| trackingIMM, camera gate | 82.1 | 49.8 | 33 | 5 | 0.0 | 2.03 | 1.26 | 0.25 | 0.41 | -0.21 | 1.47 | 2.35 | 0.93 | 1.23 | 25.5 | 0.0 |

### 4.4 Latency

| Configuration | Band % at 45, 70, 100 ms | MIS-01 % at 45, 70, 100 ms | Under 2.0 m % at 45, 70, 100 ms | Walk-start lag s at 45, 70, 100 ms |
|---|---|---|---|---|
| target_kf.py, ToF as written | 47.1, 46.6, 45.5 | 0, 0, 0 | 65, 66, 71 | 0.93, 0.93, 0.93 |
| target_kf.py, box height only | 89.0, 88.9, 88.9 | 12, 10, 7 | 12, 24, 42 | 0.77, 0.80, 0.80 |
| target_kf.py, camera gate | 90.8, 91.0, 89.5 | 77, 75, 72 | 6, 5, 6 | 0.77, 0.80, 0.80 |
| target_kf.py retuned, camera gate | 90.9, 91.1, 88.8 | 78, 76, 70 | 6, 5, 8 | 0.77, 0.80, 0.80 |
| trackingEKF, camera gate | 88.7, 86.0, 85.1 | 56, 52, 45 | 4, 6, 4 | 0.87, 0.90, 0.90 |
| trackingIMM, camera gate | 84.9, 84.7, 82.1 | 40, 40, 33 | 4, 3, 5 | 0.90, 0.93, 0.93 |

With the gate, latency from 45 to 100 ms costs little time in band. The closest-approach percentiles do not move
monotonically because the 5th percentile of 200 walks rests on 10 walks. Walk-start lag (0.80 s) and excursion (1.08 m)
are set by the follow law, not the filter. Figures: `trk_tb_filters`, `trk_tb_latency`, `trk_tb_crossing`.

### 4.5 Paired differences

| A minus B, time in band at 70 ms | Difference, points | 95 % interval | Runs A better, B better |
|---|---|---|---|
| gate minus as written | +44.34 | +41.56 to +47.19 | 194, 6 |
| gate minus box only | +2.02 | +0.37 to +3.55 | 157, 43 |
| gate, retuned minus gate | +0.13 | -0.68 to +0.94 | 49, 40 |
| gate, retuned minus as written | +44.47 | +41.51 to +47.14 | 194, 6 |
| EKF, gate minus gate, retuned | -5.09 | -7.56 to -2.53 | 69, 128 |
| IMM, gate minus gate, retuned | -6.42 | -8.78 to -3.92 | 62, 137 |
| IMM, gate minus EKF, gate | -1.33 | -3.66 to +1.08 | 87, 106 |
| gate minus camera rule, no ToF | +1.39 | -0.35 to +3.44 | 59, 81 |
| gate, retuned minus camera rule, no ToF, retuned | +1.17 | -0.57 to +3.00 | 59, 78 |

The estimate reads 0.21 to 0.22 m short of the body axis under the gate, so the aircraft sits about 0.2 m long of the
3 m standoff (`trk_tb_timeline`). Part of this is geometry: the sensors see the front of a 0.26 m deep body and truth is
its axis, 0.13 m behind. The remainder was not separated.

## 5 Zone width (sim, on (spec) zone geometry)

Yes, a 4x4 zone can see past a person at the standoff. The zone is 11.25 deg (spec) and the person about 8.4 deg at 3 m
(calc), but the optical centre falls on a zone boundary, so the person shares two columns and fills about 28 to 30 % of
each. Their signal is then about one third of the rated signal at reflectance 0.35, and the wall behind competes with the
whole zone (`trk_tb_zones`).

| Clothes reflectance | Zones returning on the person at 3 m | Range where 50 % return on the person | Range where 90 % do |
|---|---|---|---|
| 0.17 | 0 % | 1.5 m | 1.5 m |
| 0.35 | 0 % | 2.0 m | 2.0 m |
| 0.60 | 3 % | 2.5 m | 2.4 m |

At 3 m with reflectance 0.35, a wall 0.5 m behind the person wins 99 % of zone reports. A wall 1.0 m behind is past the
sensor's 4 m limit and gives no return, which is the harmless case. The fusion as written trusts a valid zone under the
box, so a wall near the person reads as the person. The aircraft then holds the wrong range, closes or backs off, and in
10 % of walks reaches a wall. This is the follow law alone: the companion's shield is not modelled.

## 6 The rule

    camera range r_cam = box-height range
    if feet in frame and r_cam > 1.3 x ground-plane range (crouch):
        offer no metric range; control.py takes its ground-plane path
    else:
        reject any valid zone with |zone range - r_cam| > 0.35 m
        if a zone is left: use tof_range on those zones
        otherwise: use r_cam as the metric range

The gate has to be two-sided. A one-sided version let a neighbour's nearer return in. The crouch branch matters too: a
crouch makes the box range jump, and passing that step into the filter reads as closing speed.

Robustness of the rule to the estimated inputs (60 seeds, `trk_tb_sens`):

| Case (60 seeds) | Band %, as written | Band %, gate | MIS-01 %, as written | MIS-01 %, gate | Under 2.0 m %, as written | Under 2.0 m %, gate |
|---|---|---|---|---|---|---|
| study values | 46.0 | 92.3 | 0 | 78 | 58 | 3 |
| light clothes, 0.60 | 53.4 | 86.3 | 0 | 60 | 22 | 10 |
| grey clothes, 0.17 | 41.3 | 92.2 | 0 | 83 | 80 | 3 |
| dull wall, 0.30 | 62.0 | 90.1 | 8 | 82 | 8 | 10 |
| sensor at datasheet minimum | 58.0 | 90.1 | 0 | 82 | 20 | 10 |
| closest-target order | 47.4 | 92.4 | 0 | 83 | 62 | 3 |
| daylit room, 5 klx | 72.1 | 90.0 | 18 | 82 | 5 | 10 |

**Margin.** The 60-seed set favoured 0.20 m:

| Gate margin (60 seeds) | Band % | MIS-01 % | Under 2.0 m % |
|---|---|---|---|
| 0.20 m | 91.6 | 90 | 7 |
| 0.35 m (study value) | 92.3 | 78 | 3 |
| 0.50 m | 80.6 | 30 | 10 |
| 0.80 m | 63.9 | 0 | 45 |

So I checked it on the 200 seeds 4001 to 4200, retuned filter, with the rule fixed first: take 0.20 m only if MIS-01 at
70 ms is higher (p < 0.05) and it does not put significantly more walks under 2.0 m.

| Latency | MIS-01, 0.20 m vs 0.35 m (of 200) | p | Under 2.0 m, 0.20 m vs 0.35 m | p |
|---|---|---|---|---|
| 45 ms | 167 vs 148 | 0.004 | 21 vs 14 | 0.09 |
| 70 ms | 170 vs 148 | 0.0003 | 16 vs 11 | 0.23 |
| 100 ms | 150 vs 131 | 0.004 | 35 vs 25 | 0.013 |

0.20 m passes MIS-01 more often at every latency and also puts more walks under 2.0 m at every latency, significantly so
at 100 ms. The rule did not say which latency its second clause applied to. At 70 ms alone 0.20 m would pass; I read it
across all three because the 2.0 m floor is the safety half of MIS-01, so **the recommendation stays 0.35 m**. Margin is
a real trade between the two halves of MIS-01 and should be set from the bench data.

**What the ToF adds through the gate.** Against the camera rule with no ToF, on the evaluation seeds at 70 ms: walks under
2.0 m 10 vs 22 of 200 (p = 0.002), MIS-01 150 vs 166 of 200 (p = 0.017). Retuned: 10 vs 21 (p = 0.003), 152 vs 168
(p = 0.014). At this standoff the ToF is a near-field guard. It halves the close passes and costs some time-in-band
passes. I recommend keeping it for the guard. Dropping it is the alternative if the bench shows it is rarely on the person.

## 7 Filter and tuning for `target_kf.py`

| Parameter | Now | Recommended | Why |
|---|---|---|---|
| Filter structure | polar constant velocity | keep | EKF -5.09 points of band (interval -7.56 to -2.53), IMM -6.42 (-8.78 to -3.92) against it |
| `kf_angle_accel_dps2` | 30 | **45** | lock loss at crossings 22 to 3 of 600 (19 vs 0 discordant, p = 3.8e-06); bearing RMS 1.21 to 1.06 deg, p95 1.90 to 1.55 deg at 70 ms |
| `kf_angle_std_px` | 6 | keep | not varied |
| `kf_range_accel_mps2` | 7 | keep | 7 picked over 10; below 7 fails `vision/tests/test_range_loop_margin.py` |
| `kf_range_rel_std` | 0.03 | keep | not varied |
| Gate | 4 sigma | keep | not varied |

The retune does not change time in band (+0.13 points, interval -0.68 to +0.94). Its gain is at crossings and in bearing.
At 100 ms it is slightly worse (88.8 vs 89.5 % in band, 8 vs 6 % under 2.0 m). The range-loop margin does not depend on
it: 35.4 deg at 80 ms and 29.3 deg at 150 ms (calc, the repository's `implemented_margin`). **The yaw-loop margin with
45 deg/s^2 was not rerun**, because `sim/simulink` is being restructured by another engineer. Check it there first.

## 8 Open: crouch onset

With the gate on the shipped tuning at 70 ms, 10 of 200 walks went under 2.0 m. All 10 lost the lock between 22 and 29 s,
at the crouch, and those 10 are the only walks that came within 1.0 m of the second person (sim). The chain: as the person starts to crouch the box shrinks, the box range
climbs before it crosses the 1.3 posture ratio, the follow law commands up to about 8 deg forward, the aircraft closes on
the bystander, the boxes overlap, identity freezes, and the lock is released after 1.5 s. The aircraft then glides on drag
alone in this model. The real flow hold and shield are not modelled, so this part is pessimistic.

One candidate was tested and is **not recommended**: capping the box range at 1.10 x the ground-plane range. On seeds 4001
to 4200 it cut walks under 2.0 m from 11 to 4 (retuned; 12 to 5 as shipped; McNemar p = 0.065) but MIS-01 fell from 148 to
105 of 200 (147 to 104 as shipped). The crouch-onset rule remains to be designed.

## 9 The bench and flight test that settle it

These have not been done.

**Bench, ToF only.** The real VL53L5CX in 4x4 at 30 Hz with the firmware's settings, in a dark room and in daylight. A
person, or a person-size target, in the darkest and lightest clothes to hand, at 1.5, 2, 2.5, 3 and 3.5 m, with a wall
0.5, 1 and 2 m behind. Log per-zone status and mm. Compare with section 5:

- person returns in the middle columns at 3 m: 0 to 3 % predicted;
- wall wins at the 0.5 m gap;
- range where half the zones return on the person: 1.5 to 2.5 m depending on clothes.

If the person returns in most zones at 3 m, the model is pessimistic and the as-written fusion should be re-evaluated. If
not, the gate goes in, and the same logs set its margin between 0.20 and 0.35 m.

**Flight.** After the gate is in and the yaw-loop margin is checked: tethered first, with a person-size target on a rolling
stand and nobody within 2 m, because the model's worst walks close on a bystander. Then the walk script over floor marks
with the crossing and the crouch, logging `range_src`, the zones and the command. Pass: MIS-01 over 60 s and no forward
command at crouch onset.

## 10 Limits

- One scripted walk in one room, varied by seed. Furniture, mirrors, glass, several bystanders and a moving second person
  are not in it.
- The aircraft is a kinematic point with a 0.10 s pure delay. Flight dynamics are not modelled (Simulink study).
- The companion's shield and real position hold after a lock loss are not modelled, so closest approaches after a lost
  lock are pessimistic.
- The ToF return, detection roll-off, reflectances and detector behaviour are estimates anchored on datasheet minimums.
  The sensitivity set moves them one at a time, not together.
- Wall strikes are counted at frame times; contacts shorter than a frame are not.
- The picture and faces are stand-ins, so the identity results test the lock logic, not the appearance or face models.
- Range truth is the body axis.
- The 5th-percentile closest approach rests on 10 of 200 walks, or 3 of 60 in the sensitivity set, and is noisy.

## 11 Files and reproduction

`matlab -batch "cd sim/track_toolbox; run_all"` runs everything serially in one MATLAB with no parallel pool and resumes
from saved seeds; allow several hours. It needs `vision/.venv`.

Figures: `trk_tb_scene` (the walk), `trk_tb_zones` (zones over the person and where returns land on them), `trk_tb_rules`
(range rules compared), `trk_tb_filters` (error by filter), `trk_tb_latency`, `trk_tb_crossing`, `trk_tb_timeline` (one walk
as written and gated), `trk_tb_sens`.

Noticed and left unchanged, for its owner:

- `sim/simulink/old/pursuit_params.m` (retired) has `F.kf_acc = 12`; `vision/pursuit/config.py` has 7.0 (section 12.6).

## 12 The rules in the flight code (2026-11-23)

This section supersedes the rule and tuning status in sections 1, 6, 7 and 10. All numbers are (sim) unless tagged.

### 12.1 What changed

| Where | Change |
|---|---|
| `vision/pursuit/rangefuse.py` | `gate_zones`, `metric_range` (rules 1 to 3 of section 6, one implementation), `FeetCheck` (crouch onset) |
| `vision/pursuit/control.py` | `FollowController.update` takes `tof_frame`, `tof_geometry`, `tof_age_s` and applies them; source `camera` is continuous with `tof` in the filter; forward pitch held while `FeetCheck` holds |
| `vision/maixcam/main.py` | hands the ToF frame to the follow law and has no range rule of its own |
| `vision/pursuit/config.py` | `tof_gate_margin_m` 0.35, `posture_ratio` 1.3 (bounded), `feet_*`, and `kf_angle_accel_dps2` 30 to 45 |
| `sim/track_toolbox/runner/pursuit_runner.py` | its copy of the rule is removed; it calls the flight code |

The protocol and the face thresholds (match 0.36, veto 0.15) are unchanged. The laptop path passes no ToF geometry and keeps
its earlier behaviour.

Port check: with `FeetCheck` off, the flight code reproduced the runner's copy exactly on 12 seeds and 4 configurations:
1,872 scores compared, 0 differ (`out/flight_reg.txt`).

### 12.2 Crouch-onset rule

`FeetCheck`: when box range rises faster than 1.6 m/s over 6 frames (faster than the 1.2 to 1.6 m/s walk), forward pitch is
held at zero until the ground range has risen by 35 % of the box's rise, the box stops rising, or 0.6 s passes. It does not
retrigger until the rise has ended. Settings were chosen on 60 seeds used for nothing else (5001 to 5060), by fewest walks
under 2.0 m, then highest MIS-01. The failure it targets was known from the evaluation seeds, so seeds 4001 to 4200 are the
cleaner check.

Candidates screened on those 60 seeds and rejected (rule off: 48 of 60 meet MIS-01, 3 under 2.0 m):

| Candidate | MIS-01 (of 60) | Under 2.0 m | Why rejected |
|---|---|---|---|
| Latch on box over ground ratio, 1.06 to 1.14 | 0 to 4 | 0 to 3 | ground range noise (about 5 % at 3 m) keeps it latched |
| Forward capped at the PD law on the feet | 10 to 16 | 0 | binds on about 30 % of frames while following |
| Hold with trigger 0.9 to 1.2 m/s | 20 to 43 | 0 | delays walk starts |
| Forward slew limit 40 deg/s with the hold | 37 | 0 | walk-start lag 1.57 s |
| Wait of 0.15 to 0.40 s before any forward command | 9 to 33 | 0 | loses following; forward still 11 to 12 deg at the 95th percentile |

**The requirement of no forward command at crouch onset is not met.** The hold starts a median 0.25 s into the
crouch (95th percentile 0.42 s). Before that the command rises: at 70 ms the peak forward pitch in the first 1.0 s
of the crouch has a median of 7.4 deg and a 95th percentile of 12 deg, and 200 of 200 walks exceed 1 deg. In the first
0.2 s, box and edge noise do not separate a crouch from a walk starting, so a rule on these cues alone cannot refuse forward
without also refusing the start of a walk. A cue that sees posture directly is the next candidate: the MaixCAM already runs
a pose model for gestures. It is not in this simulation.

### 12.3 Results on the same 200 seeds

| Latency | Configuration | In band % | MIS-01 (of 200) | Under 2.0 m | Lock lost at crossing | Bystander closest, min m | Bystander closest, 5th pct m | Target closest, 5th pct m | Walk-start lag s |
|---|---|---|---|---|---|---|---|---|---|
| 45 ms | ToF as written | 47.1 | 0 | 130 | 103 | 0.28 | 0.77 | 1.52 | 0.93 |
| 45 ms | gate, runner copy, 30 deg/s^2 | 90.8 | 154 | 12 | 4 | 0.45 | 0.81 | 1.79 | 0.77 |
| 45 ms | gate, runner copy, 45 deg/s^2 | 90.9 | 155 | 13 | 1 | 0.45 | 0.78 | 1.70 | 0.77 |
| 45 ms | **flight code** | 92.1 | 142 | 0 | 1 | 1.06 | 1.53 | 2.84 | 0.97 |
| 70 ms | ToF as written | 46.6 | 0 | 132 | 110 | 0.36 | 0.64 | 1.43 | 0.93 |
| 70 ms | gate, runner copy, 30 deg/s^2 | 91.0 | 150 | 10 | 9 | 0.44 | 0.89 | 2.09 | 0.80 |
| 70 ms | gate, runner copy, 45 deg/s^2 | 91.1 | 152 | 10 | 1 | 0.44 | 0.93 | 2.09 | 0.80 |
| 70 ms | **flight code** | 92.1 | 152 | 0 | 0 | 1.06 | 1.50 | 2.82 | 0.97 |
| 100 ms | ToF as written | 45.5 | 0 | 142 | 106 | 0.34 | 0.68 | 1.47 | 0.93 |
| 100 ms | gate, runner copy, 30 deg/s^2 | 89.5 | 143 | 13 | 9 | 0.43 | 0.78 | 1.84 | 0.80 |
| 100 ms | gate, runner copy, 45 deg/s^2 | 88.8 | 140 | 15 | 1 | 0.43 | 0.76 | 1.77 | 0.80 |
| 100 ms | **flight code** | 91.3 | 147 | 3 | 0 | 0.72 | 1.45 | 2.80 | 0.97 |

| Latency | Flight code against the runner copy, 45 deg/s^2 | Time in band, points (95 % interval) | Walks under 2.0 m: only before, only after (p) | MIS-01: only before, only after (p) |
|---|---|---|---|---|
| 45 ms | 200 walks | +1.19 (-0.54 to +3.01) | 13, 0 (0.000244) | 30, 17 (0.0789) |
| 70 ms | 200 walks | +1.00 (-0.62 to +2.81) | 10, 0 (0.00195) | 24, 24 (1) |
| 100 ms | 200 walks | +2.57 (+0.49 to +4.87) | 14, 2 (0.00418) | 25, 32 (0.427) |

Walks under 2.0 m fall from 13, 10, 15 to 0, 0, 3 at 45, 70, 100 ms, and time in band does not fall. MIS-01 does not change
significantly at any latency (142, 152, 147 against 155, 152, 140 of 200). The cost is walk-start lag, 0.80 to 0.97 s at 70 ms.

On the follow-up seeds 4001 to 4200 at 70 ms, flight code against the runner copy: in band 91.5 vs 90.6 %, MIS-01 154 vs
148, under 2.0 m 2 vs 11 (only before 10, only after 1, p = 0.0117), bystander closest 0.90 vs 0.36 m.

### 12.4 The 10 walks of section 8

All 10 stay at or above 2.87 m from the target and 1.47 m from the bystander. None goes under 2.0 m and no other walk at
70 ms does. They still issue a forward command before the hold starts.

| Seed | Closest to target, before to after m | Closest to bystander, before to after m | Peak forward in the first 1.0 s of the crouch, after, deg | MIS-01 after |
|---|---|---|---|---|
| 3038 | 1.14 to 2.97 | 0.46 to 1.65 | 7.6 | not met |
| 3046 | 1.48 to 2.99 | 0.67 to 1.84 | 7.8 | met |
| 3072 | 1.85 to 2.91 | 0.77 to 1.69 | 7.7 | met |
| 3074 | 1.46 to 2.91 | 0.44 to 1.48 | 11.0 | met |
| 3079 | 1.28 to 2.96 | 0.51 to 1.84 | 11.0 | met |
| 3091 | 1.72 to 2.98 | 0.72 to 1.67 | 7.8 | met |
| 3110 | 0.99 to 2.90 | 0.46 to 1.75 | 8.9 | not met |
| 3119 | 1.43 to 2.87 | 0.47 to 1.77 | 7.3 | not met |
| 3167 | 1.40 to 2.97 | 0.55 to 1.62 | 11.0 | met |
| 3178 | 1.55 to 3.00 | 0.48 to 1.85 | 5.5 | met |

### 12.5 Yaw-loop margin at 45 deg/s^2 (calc)

`sim/track_toolbox/yaw_margin.py` runs the real `FollowController` and `TargetKF` with a sine injected at the yaw command, 22
frequencies, deadband off, in 24 cases per tuning and per break point: latency 45, 70, 100, 150 ms; yaw response of 0.10 s or
17 ms plus a 50 ms lag; telemetry stamps exact or 20 ms off either way. Pass rule, fixed first: phase margin at least 35 deg
and gain margin at least 6 dB in every case. Against the exact loop the probe is within 8 % in gain at its check frequencies.

| Worst case | 30 deg/s^2 | 45 deg/s^2 |
|---|---|---|
| Loop broken at the command (as in `control.md`) | 101.5 deg, 8.00 dB | 101.0 deg, 8.00 dB |
| Loop broken at the aircraft | 86.9 deg, 10.87 dB | 86.4 deg, 10.49 dB |

It passes, so `kf_angle_accel_dps2` is now 45. In 24 of the 96 runs no phase crossing fell below the highest probed
frequency (14.6 Hz), so no gain margin is counted for that run.

### 12.6 Limits of this section

The limits of section 10 apply. In addition: the settings were chosen in this simulation's edge-noise model, which is an
estimate, and the rule depends on it. The pose cue is untested. The flight-run stages were run in separate MATLAB batches,
because MATLAB exited without an error at the end of a multi-tag batch; the cause was not traced. `F.kf_acc = 12` exists only
in the retired `sim/simulink/old/pursuit_params.m`, not in the current `pursuit_params.m` as section 11 first said. It was
left alone, because the numbers in `control.md` were computed with it and the retired models were not rerun.
