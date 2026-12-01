# Control loops: Simulink models and frequency analysis, PURSUIT-1

Code: `sim/simulink/` (`run_all.m` builds the three models, runs them, draws every figure and writes
`sim/simulink/out/results.json`, about 2 minutes). Every (lin) and (slx) number below is in that file; the SIL's come
from `sim/deploy_sil/out/`. Pictures: `docs/record/fig/slx_*` (block diagrams) and `ss_*` (responses and analysis).
Tags: (lin) linear analysis in base MATLAB, (slx) Simulink run, (sim) deployment SIL (`sim/deploy_sil`), (est)
estimated plant number, (spec) set in code or a CLI file. The plant is the SIL's estimated plant
(`docs/record/notes/sil.md` section 1). Nothing is measured and nothing has flown.

## 1 Models and method

| Model | What it holds | Diagrams |
|---|---|---|
| `pursuit_height.slx` | Companion at 50 Hz: height Kalman filter (state-space form, its periodic-mean gain), altitude hold with its gains, 0.6 m/s setpoint slew, 1.0 m ceiling, integrator clamp and anti-windup, 0.15 to 0.85 limits, hover learner; MSP 3 ms; Betaflight output limit 0.70 and thrust curve; 40 ms thrust lag; 109 g airframe with drag; range frames every 33 ms (3 cm noise); accelerometer 15 ms old (2.5 m/s^2 vibration) | `slx_height`, `slx_height_companion`, `slx_height_kf`, `slx_height_hold`, `slx_height_motors`, `slx_height_airframe` |
| `pursuit_follow.slx` | One axis: walking person; a detection result every 65 ms; 116 ms exposure to command and 4 ms Wi-Fi; target filter at its steady gain; PD on range and range rate with the 0.10 m deadband, 4 m/s rate clamp, 12 deg limit and 110 deg/s slew; companion step and clamp; MSP; Betaflight ANGLE (20 rad/s, damping 0.8); a = g tan(theta) - (drag/m) v | `slx_follow`, `slx_follow_ground`, `slx_follow_airframe` |
| `pursuit_bearing.slx` | Yaw loop: camera bearing plus the heading at exposure (world bearing), bearing filter and lead, Smith predictor on the heading (telemetry plus yaw still owed), PD, 46 deg/s clamp, slew; Wi-Fi, companion, MSP, 50 ms yaw-rate lag | `slx_bearing`, `slx_bearing_ground`, `slx_bearing_prediction` |

Parameters: `sim/simulink/pursuit_params.m`, each with its source file. Blocks are from the base Simulink library only.
Method: frequency responses on s = j w with exp(-s T) delays; exact zero-order-hold discretisation by matrix exponential,
with the 3 ms MSP delay inside the 20 ms step; margins interpolated on the loop gain; poles by eig of the sampled closed
loop (height at 50 Hz, follow at the vision rate) or by roots with 4th-order Pade delays (bearing); Kalman gains by
Riccati iteration. Checks: a sine probe at the cut point of the height and follow models gives the loop gain within
0.07 dB and 1.0 deg of the linear model at 22 frequencies, the follow probe with its deadband off (slx); folding the
30 Hz range into one 50 Hz gain moves the six slowest closed-loop pole radii by at most 0.0004 against the exact
33-step frame schedule (lin); the repository's own range-loop
margins (`vision/tests/test_range_loop_margin.py`, drag 0.2 per s: 45.0 and 39.4 deg for the plain PD at 80 and 150 ms,
37.9 and 31.9 deg with the target filter and 30 Hz hold) are reproduced to 0.1 deg (lin).

## 2 Margins, bandwidths and poles

| Loop, cut at | Crossover | Phase margin | Gain margin | Delay margin | Bandwidth | Least damped closed-loop poles | Tag |
|---|---|---|---|---|---|---|---|
| Height, throttle | 1.03 Hz | 35 deg | 9.2 dB at 2.1 Hz | 95 ms | 0.31 Hz setpoint to height; 1.9 Hz complementary | 1.30 Hz, damping 0.34 | (lin) |
| Range (follow), pitch command | 0.21 Hz | 55 deg | 11.1 dB at 0.70 Hz | 0.71 s | 0.44 Hz | slowest 0.28 Hz, damping 0.89; 2.7 Hz, damping 0.63 | (lin) |
| Bearing (yaw), yaw-rate command | 0.45 Hz | 105 deg | 8.6 dB at 5.3 Hz | 0.65 s | | 6.2 Hz, damping 0.25 | (lin) |
| Position hold on flow, lean | 0.25 Hz | 104 deg | 19.4 dB | | | | (lin) |

Other height poles: a second pair at 1.34 Hz, damping 0.72, and real poles at 33, 1.27, 0.35 and 0.05 per s. The
slowest is the hover learner: with the learner frozen it goes and the 0.35 pole moves to 0.28 (lin). Pictures:
`ss_bode_height`, `ss_bode_follow`, `ss_bode_bearing`, `ss_poles`.

| Change | Height | Range | Bearing | Tag |
|---|---|---|---|---|
| As above | 35 deg, 9.2 dB | 55 deg, 11.1 dB | 105 deg, 8.6 dB | (lin) |
| Thrust curve a instead of b | 36 deg, 9.3 dB | | | (lin) |
| Hover learner frozen | 36 deg | | | (lin) |
| Range read 16.5 ms later (half a VL53L0X timing budget; the SIL has none) | 30 deg, 8.9 dB | | | (lin) |
| Thrust lag 60 ms (the SIL's slow corner) | 30 deg, 7.7 dB | | | (lin) |
| Drag 0.05 / 0.15 N per m/s | | 44 / 78 deg | | (lin) |
| ANGLE 12 rad/s (the SIL's slow corner) | | 51 deg, 9.9 dB | | (lin) |
| Vision at 30 Hz with 100 ms latency | | 57 deg, 11.6 dB | | (lin) |
| Repository margin model (0.2 per s drag, 150 ms, first-order angle lag 0.1 s) | | 39 deg (sil.md) | | (lin) |
| Raw camera bearing into the PD (no compensation, no predictor) | | | 71 deg, 9.0 dB | (lin) |
| Predictor delay set to the SIL's yaw (17 ms plus 50 ms lag) instead of 104 ms | | | 99 deg, 10.8 dB | (lin) |

## 3 Time responses against the SIL

Two SIL numbers are its curve b and curve a runs: scenario 2 for the height step, scenario 11 without re-verification
for the walk, read on the same windows as the Simulink run (walk from 15 to 35 s).

| Case | Simulink | SIL | Tag |
|---|---|---|---|
| Height step 0.5 to 0.8 m: time from which it stays within 0.1 m for 2 s (the SIL's measure) | 0.87 s | 0.98, 0.92 s | (slx), (sim) |
| Same: fastest climb | 0.39 m/s | 0.41, 0.38 m/s | (slx), (sim) |
| Same: overshoot | 2.9 cm without noise, 6.7 cm with the SIL's noise (one seed) | 4.8, 5.3 cm | (slx), (sim) |
| Same: 10 to 90 % rise; within 2 cm for 2 s | 1.02 s; 4.95 s | | (slx) |
| Hover, height standard deviation | 1.7 to 2.1 cm (5 seeds); 1.9 cm by covariance | 2.0 cm (scenario 1, 10 to 40 s) | (slx), (lin), (sim) |
| Hover, largest excursion in 30 s | 5.2 to 7.2 cm | 6.5 cm (same window) | (slx), (sim) |
| Thrust falls by 5 % of the weight | sags 3.6 cm at 1.4 s, within 1 cm at 5.9 s (7.0 s with the learner frozen) | | (slx) |
| Person walks off at 1.2 m/s: peak standoff | 3.95 m | 3.98, 4.00 m | (slx), (sim) |
| Same: standoff while walking | 3.80 m (analysis 3.80 m) | 3.84, 3.83 m | (slx), (lin), (sim) |
| Same: closest after the stop | 2.90 m | 2.89, 2.89 m | (slx), (sim) |
| Standing: pitch-command noise from 3 px noise on each box edge | 3.1 deg rms (D term alone 2.8, P term alone 0.4) | 2.8 deg standard deviation | (lin), (sim) |
| Person circling at 1.2 m/s, 3 m (23 deg/s): bearing off centre | 10.6 deg (analysis 10.3 deg) | 10.3, 10.4 deg (largest in scenario 11, a walk with turns, not a circle) | (slx), (lin), (sim) |

Pictures: `ss_height_step`, `ss_height_disturbance`, `ss_follow_walk`.

## 4 Estimators and sampling

| Item | Value | Tag |
|---|---|---|
| Height filter gain at a new range frame, periodic mean [K_h; K_v] | [0.313; 1.77 per s]; 0.285 to 0.333 and 1.63 to 1.87 with 20 or 40 ms since the last frame | (lin) |
| Same as one 50 Hz gain (used in the loop model) | [0.204; 1.16 per s] | (lin) |
| Gain settled after a reset | 0.48 s | (lin) |
| Height estimate standard deviation after a frame | 1.7 cm | (lin) |
| Range and accelerometer paths cross | 2.1 Hz | (lin) |
| Lag of the height estimate behind true height | 8 to 12 ms at 0.5 to 2 Hz (raw 30 Hz range: about 27 ms) | (lin) |
| Height offset per m/s^2 of accelerometer bias | 1.4 cm | (lin) |
| Flow velocity low-pass, -3 dB | 4.08 Hz; 2.7 deg of lag at the position-hold crossover | (lin) |
| Folds at the 50 Hz accelerometer sample | 48.9 Hz to 1.1 Hz, 74.7 Hz to 24.7 Hz, 434 Hz to 15.6 Hz, 450 Hz to 0 Hz | (lin) |
| Folds at the 30 Hz camera | 48.9 Hz to 11.1 Hz, 434 Hz to 14.4 Hz, 450 Hz to 0 Hz | (lin) |

Pictures: `ss_kf`, `ss_flow_lpf`, `ss_sampling`.

## 5 Findings

1. The height loop is the least damped of the three: 35 deg phase margin and a closed-loop pair at 1.3 Hz with damping
   0.34. Source: `firmware/src/alt_hold.cpp` (`default_alt_hold_config`), `sim/deploy_sil/deploy_sil.py` (40 ms thrust
   lag).
2. Delay the SIL leaves out eats that margin: reading the range half a VL53L0X timing budget late, or a 60 ms thrust lag,
   each takes the phase margin to about 30 deg (29.5 and 29.8 deg). Measure the thrust lag (`docs/deploy/MOTOR_TEST.md`)
   before trusting 35 deg. Source: `firmware/src/companion/estimator.cpp`, `sim/deploy_sil/README.md` section 2.
3. The Kalman filter hides the 30 Hz range sampling: with the accelerometer the height estimate lags true height by 8 to
   12 ms, against about 27 ms for the raw range, and its gain settles 0.5 s after a reset. Source:
   `firmware/src/companion/estimator.cpp` (`HeightKF`).
4. The Simulink height model and the SIL agree on the step (settling 0.87 against 0.92 to 0.98 s, climb 0.39 against
   0.38 to 0.41 m/s) and on hover noise (about 2 cm standard deviation in both). The SIL's larger step overshoot (4.8
   to 5.3 cm against 2.9 cm) is sensor noise: with the same noise one Simulink seed overshoots 6.7 cm. Source:
   `sim/deploy_sil/out/results.json` (s02), `sim/deploy_sil/out/s01_takeoff_hover_vendor_gate3.csv`.
5. The range loop is not short of stability: 55 deg at the SIL's drag, 44 deg at 0.05 N per m/s. The standoff error
   while walking is the P law against drag: 1.2 m/s needs 5.1 deg of pitch, which 7.3 deg per m gives at 0.70 m plus the
   0.10 m deadband, so the aircraft trails at 3.80 m (SIL 3.84 m). Source: `vision/pursuit/config.py` (`ControlConfig`).
6. The repository's 39 deg range margin (`sil.md` section 6) uses 0.2 per s drag; the SIL's 0.73 per s, its ANGLE
   response and its timing give 55 deg. At the test's own corner the target filter and the 30 Hz hold give 32 deg.
   Source: `vision/tests/test_range_loop_margin.py`.
7. The pitch command's noise when the person stands is the D term: 3 px of noise on each box edge is 7 cm of range at
   3 m, and 6.5 deg per m/s on the filtered range rate turns it into 2.8 deg rms (0.4 deg through P, 3.1 deg together).
   The SIL shows 2.8 deg. Source: `vision/pursuit/config.py`, `vision/pursuit/target_kf.py`, `sim/deploy_sil/ground.py`.
8. The attitude compensation takes the camera latency out of the yaw loop: 105 deg of phase margin against 71 deg for a
   raw camera bearing. Its gain margin, 8.6 dB at 5.3 Hz, is lower than it need be: the predictor takes the yaw to land
   104 ms after the command (`fc_response_s` 0.10 s, written for the Betaflight angle-mode lag), while the SIL's yaw
   lands after 17 ms plus a 50 ms rate lag. With 67 ms the gain margin is 10.8 dB. Source: `vision/pursuit/control.py`
   (`_heading_at`), `vision/pursuit/config.py`.
9. The yaw law has no integral term, so a person circling at 1.2 m/s at 3 m (23 deg/s) sits 10.6 deg off centre:
   23 deg/s at 2.6 deg/s per deg needs 8.8 deg, plus the 1.5 deg deadband (SIL 10.3 deg). That is well inside the
   C04's half-width of about 62 deg (125 deg field). Source: `vision/pursuit/config.py` (`yaw_kp_dps_per_deg`,
   `yaw_deadband_deg`), `vision/configs/c04_uncalibrated.yaml`.
10. The 50 Hz accelerometer sample folds the first frame mode with the cell free to turn (48.9 Hz) onto 1.1 Hz, the
    height loop's crossover, and rotor speeds near 450 Hz onto 0 Hz. Whatever vibration passes Betaflight's
    accelerometer filter (not set in the CLI file, not modelled) reaches the height filter there; the 2.5 m/s^2 white
    vibration the filter assumes is a guess until the blackbox shows the spectrum. Betaflight's own 4 kHz loop and
    8 kHz gyro see no fold below 2 kHz. Source: `docs/record/notes/fe.md` (section 3, modes; section 5, item 6),
    `firmware/src/companion/fc_link.cpp` (poll), `docs/deploy/betaflight_matrix1s.txt`.
11. The flow low-pass is harmless to position hold: 2.7 deg at its 0.25 Hz crossover, 104 deg of margin. Source:
    `firmware/src/companion/estimator.h` (`lpf_hz`), `companion.h` (`hold_kp_deg_per_ms`).

## 6 Not modelled

- Without the Control System Toolbox there is no `linearize`, so the Simulink loop gains were measured with a sine probe;
  `bode`, `margin`, `c2d`, `pade` and `lsim` are replaced by the short functions in `sim/simulink/lib`. Without the Signal
  Processing Toolbox there is no `pwelch`: hover noise is taken from covariance propagation and time statistics.
- The height filter's innovation gate and re-seat, the take-off ramp and hand-over feed-forward, the cell (thrust is
  fixed at its 4.065 V hover value), MSP jitter, Betaflight's filters, and its ANGLE loop beyond the SIL's second-order
  fit.
- In Simulink the height filter runs at its periodic-mean gain; the firmware's gain moves by up to 9 % with the frame
  gap. `ss_kf` runs the exact time-varying filter.
- The follow model is one axis with a perfect range: no lens model, gait ripple, box noise or turns (finding 7 gives the
  box noise analytically). The yaw model takes the telemetry history as exact.
