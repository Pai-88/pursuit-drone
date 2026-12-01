# PID tuning study, PURSUIT-1

Which Betaflight 2026.6.2 gains give the most robust attitude control across the real uncertainty, with the default
filters kept. MATLAB R2026a: Control System Toolbox, Robust Control Toolbox, Simulink and Simulink Control Design.
Prediction only: nothing is built or flown, and no gain here has been on an aircraft. Date 2026-11-23.

Tags: (spec) a published or set value, (calc) arithmetic or a linear analysis, (sim) a time-domain Simulink run,
(est) an estimate.

## 1. Result

1. 45 deg and 6 dB can be met on every corner, but only with gains chosen by the measured motor lag. Each of the four
   table rows meets both limits on every corner of its lag band, on classical and on disk margins (calc).
2. No single tune meets them on all 18,144 corners. The largest passing set is 17,020 corners (93.8 %), with P 22, I 30,
   D 45 on both axes. It fails only at 10 and 15 ms and has 3.1 dB of gain margin at 10 ms (calc). `systune` on roll agrees:
   its margin goal is met in each lag band (0.74 to 0.80, 1 or less is met) and missed across 10 to 60 ms (3.72) (calc).
3. Measure the motor lag first and load that row. If it cannot be measured, the first-hover tune is roll 27, 30, 42 and
   pitch 28, 30, 43. It meets the classical limits from 15 to 55 ms, and 43.3 deg at 60 ms is its worst (calc).
4. The default gains pass 5,147 of the 18,144 corners. 99 corners are unstable, all at 60 ms (calc; 12 of
   them sampled and confirmed by closed-loop poles).
5. The cost is a softer response to gusts and more motor-command noise. A 3 mN m gust moves the attitude by 1.9 to 3.2
   deg against 1.0 to 2.6 deg with default gains (sim). Motor noise changes by -1.0 to +8.5 dB, and stays under 0.3 % rms
   on the estimated vibration (calc).
6. The motor lag estimate is 30 ms, 17 to 50 ms with the manual's resistance (est). The CAD inertia is the right one.

### Gains

| Measured motor lag | Roll P, I, D | Pitch P, I, D |
|---|---|---|
| 10 to 20 ms | 23, 30, 19 | 28, 30, 19 |
| 20 to 30 ms | 33, 30, 30 | 36, 30, 31 |
| 30 to 40 ms | 39, 30, 41 | 38, 30, 50 |
| 40 to 60 ms | 41, 30, 60 | 46, 30, 62 |
| Not measured (first-hover tune) | 27, 30, 42 | 28, 30, 43 |
| Betaflight default | 45, 80, 30 | 47, 84, 34 |

Every proposed row has `d_max` equal to D, yaw P 45 and I 30, `tpa_rate` 65, `tpa_breakpoint` 1800, `angle_p_gain` 50 and
`simplified_pids_mode` OFF. The CLI lines are in `sim/pid_tuning/out/proposed_pid_cli.txt`. The deployed CLI file is
unchanged.

## 2. Margins

Worst corner in each row (calc). Disk is the lower of the rate and attitude loops. Worst-case disk is `wcdiskmargin` on
the rate loop with lag, inertia, thrust gain and mode frequency varying continuously, the lower of roll and pitch.

| Tune | Lags, ms | Corners passing | Rate PM, deg | Rate GM, dB | Attitude GM, dB | Disk, dB and deg | Worst-case disk, dB and deg |
|---|---|---|---|---|---|---|---|
| Default | 10 to 60 | 5,147 of 18,144 | 8.2 | 2.9 | -0.7 | 0.1, 0.5 | 1.3, 8.5 |
| Largest single set | 10 to 60 | 17,020 of 18,144 | 42.2 | 3.1 | 6.3 | 2.9, 18.5 | 2.3, 15.1 |
| First-hover tune | 10 to 60 | 16,636 of 18,144 | 43.3 | 3.4 | 8.4 | 3.1, 20.1 | |
| First-hover tune | 20 to 60 | 12,492 of 12,960 | 43.3 | 8.2 | 8.4 | 7.0, 42.1 | 6.6, 40.0 |
| Row 10 to 20 | 10 to 20 | 7,776 of 7,776 | 52.5 | 9.2 | 14.3 | 8.0, 46.7 | 7.7, 45.4 |
| Row 20 to 30 | 20 to 30 | 5,184 of 5,184 | 48.6 | 10.1 | 15.0 | 8.0, 46.6 | 7.7, 45.4 |
| Row 30 to 40 | 30 to 40 | 5,184 of 5,184 | 47.3 | 10.0 | 14.5 | 8.0, 46.4 | 7.8, 45.7 |
| Row 40 to 60 | 40 to 60 | 7,776 of 7,776 | 47.6 | 10.4 | 13.0 | 8.0, 46.4 | 7.8, 45.5 |

The corners are 2 gyro chips (ICM-42688-P, BMI270), roll and pitch, 7 motor lags (10, 15, 20, 30, 40, 50, 60 ms), base D
and D max, 3 frame cases (whole aircraft, cell bonded, cell free), modes at 0.85, 1 and 1.15, 3 thrust curves, 4 aircraft
and thrust gain 0.8, 1, 1.2. With D max off the two D levels are the same loop. Each table row also passes at nine evenly
spaced lags inside its band, 23,328 of 23,328 corners (calc). Figures: `pid_margins_vs_lag`, `pid_disk_margins`,
`pid_open_loop`.

Checks: the bank reproduces the filter study's default result, 286 of 1080 corners, 8.6 deg, 5.8 dB and 0.9 dB. The
stability flag agreed with the closed-loop poles on all 96 sampled corners, including each proposed tune's six worst. The
linearised Simulink model gives 66.77 deg and 14.00 dB against 66.81 deg and 14.07 dB from the frequency model, with
gains within 0.10 dB from 1 to 600 Hz (calc).

Yaw, 1,512 corners with drag torque and the reaction to spinning the rotors up: default P 45, I 80 has 31.7 deg and
11.1 dB. P 45, I 30 has 47.3 deg and 11.8 dB (calc). Frame modes are not in the yaw model.

## 3. What the Betaflight source sets

All from tag 2026.6.2.

| Item | Value | File |
|---|---|---|
| Scales P, I, D, F | 0.032029, 0.244381, 0.000529, 0.013754 | `flight/pid.h` |
| PID sum to mixer | divided by 1000, limit 500 | `flight/pid.h`, `flight/mixer.c` |
| D path | on the filtered gyro, then D max, then TPA | `flight/pid.c` |
| TPA | D only, rate 65, breakpoint 1350: 57.5 % of D at throttle 0.775 | `flight/pid.c`, `flight/pid_init.c` |
| I-term relax | setpoint type, 15 Hz, threshold 40 deg/s, x 0.2 in ANGLE mode | `flight/pid.c`, `flight/pid.h` |
| Angle loop | gain `angle_p_gain` / 10, then a 50 Hz PT3 | `flight/pid.c`, `flight/pid_init.c` |
| Yaw | I x 2.5, P through a 100 Hz PT1 | `flight/pid_init.c`, `flight/pid.c` |
| Output limit | 70 %, idle 5.5 % | `flight/mixer_init.c`, CLI file |

Three of these shape the tune:

1. PID feedforward is forced to zero on an axis in ANGLE mode (`pidController`). `f_roll` and `f_pitch` do nothing on
   this aircraft, so they are not tuned.
2. For the same reason the D max setpoint boost is zero, and `d_max_gain` defaults to 0, so D max cannot act. It is set
   equal to D so the file says what happens.
3. The CLI command `simplified_tuning apply` and the Configurator's sliders can rewrite the gains while
   `simplified_pids_mode` is on, so it is set OFF.

## 4. Motor lag

Small-signal model at hover: tau = J / (Kt Ke / R + 2 Q0 / w0) (calc).

| Input | Low | Nominal | High | Tag |
|---|---|---|---|---|
| Rotor and prop inertia, kg m2 | 0.86e-7 | 1.26e-7 | 1.61e-7 | (est) from the 0.5 g prop and 1.0 to 1.4 g bell |
| Kt = Ke, N m/A | | 5.31e-4 | | (calc) 18000 KV |
| Winding resistance | 68 mOhm | 68 mOhm | 162 mOhm | (spec) manual 68; some listings 162, unconfirmed |
| Torque per thrust, mm | 4.0 | 5.56 | 7.0 | (est) |
| **Motor lag at 125 g** | **17.6 ms** | **30.6 ms** | **48 ms (68 mOhm), 73 ms (162 mOhm)** | (calc) |

Published first-order values for small aircraft are 50 ms (Crazyflie Brushless, Graefe et al., arXiv 2603.05944) and 72 to
73 ms (Crazyflie 2.1, Eschmann et al., arXiv 2404.07837) (spec). They use other motors. The evidence makes 10 ms unlikely
but does not narrow the range enough to pick one row, so the 10 to 60 ms sweep stays. A measured lag above 60 ms is
outside this study.

## 5. Inertia

The CAD values are the right ones. `pursuit_params.m` carries a hand estimate (6.5e-5 and 5.5e-5 kg m2) whose own comment
counts the motors, cell and boards. Those groups alone come to 5.8e-5 and 3.7e-5. It leaves out the printed frame and
canopy (4.2e-5 and 3.8e-5) and, on pitch, the camera and MaixCAM at the nose and tail (2.9e-5) (calc). Figure:
`pid_inertia_breakdown`.

| Aircraft | Mass, g | Ixx, kg m2 | Iyy, kg m2 | Tag |
|---|---|---|---|---|
| P30B, as ordered | 131.69 | 1.068e-4 | 1.048e-4 | (calc) CAD |
| P30B, order estimate | 128 | 1.038e-4 | 1.019e-4 | (est) scaled |
| Two GNB 1050 mAh packs | 125.03 | 1.037e-4 | 1.049e-4 | (calc), pack layout (est) |
| One GNB 1050 mAh pack | 103.03 | 8.93e-5 | 9.88e-5 | (calc), pack layout (est) |

The packs are 21 g each (spec) with 1 g of lead (est), placed on the concept saddles with the long side along y.

## 6. Simulink verification

`sim/pid_tuning/pursuit_pid_tune.slx` runs default and proposed gains in parallel closed loops with the Betaflight PID
path, I-term relax, PID limit, motor limits, thrust curve, motor lag and frame modes. Two packs, roll, curve a, ICM-42688-P,
lags 20, 30, 40 and 60 ms (sim). Figures: `pid_time_response`, `pid_motor_noise`.

| Case | Default | First-hover tune | Table row |
|---|---|---|---|
| 10 deg step: rise | 372 to 435 ms | 399 to 415 ms | 400 to 421 ms |
| 10 deg step: overshoot | 0 to 2.3 % | 0 % | 0 % |
| 3 mN m gust, 0.25 s: peak | 1.01 to 2.56 deg | 2.29 to 3.23 deg | 1.88 to 2.54 deg |
| 25 deg step and gust, 2 % motor headroom: overshoot | 0 to 0.7 % | 0 to 6.6 % | 0 % |
| The same: time at the motor limit | 135 to 198 ms | 182 to 221 ms | 176 to 224 ms |
| Motor-command noise, % rms | 0.099 to 0.104 | 0.181 to 0.188 | 0.089 to 0.262 |

The rise time barely changes because `angle_p_gain` sets it. The spectrum form of the noise model gives 0.105 % for the
default on the ICM-42688-P and 0.114 % on the BMI270. The first-hover tune adds 5.1 to 5.5 dB on both chips, and the table
rows add -1.0 dB at 20 ms to +8.5 dB at 60 ms (calc). The vibration levels are estimates, so read these as differences.

## 7. Height, follow and bearing loops

The attitude bandwidth is 0.85 Hz with default gains and 0.95 to 1.10 Hz with the proposed gains (calc). Range and position
hold cross at 0.21 and 0.25 Hz, at least 3.8 times lower. Against the default gains, the attitude response moves by at most
0.1 deg at those two crossovers and 1.1 deg at the range loop's 0.70 Hz phase crossover. The height loop crosses at 1.03 Hz,
close to the attitude bandwidth, but it acts through collective thrust and does not pass through the attitude loop.

The lower yaw I costs the bearing loop 1.3 to 1.6 deg at its 0.45 Hz crossover. At its 5.3 Hz phase crossover it gives 4.6 to
15 deg more phase and 3.3 to 4.7 dB less gain (calc). `sim/simulink` was read and not changed.

Keep `angle_p_gain` at 50. The CLI file's commented option of 100 drops the first-hover tune to 9,930 of 12,960 corners,
with 2.4 dB of attitude gain margin (calc).

## 8. Bench procedure

### Measure the motor lag

Use the stand, prop, coupon and safety rules of `docs/deploy/MOTOR_TEST.md`. Glasses on.

1. CLI: `set blackbox_mode = MOTOR_TEST`, `set blackbox_sample_rate = 1/2`, `save`. Logging runs while the Motors tab spins
   a motor and for 5 s after.
2. Motors tab, one motor. Hold the hover value H from the motor test for 2 s. Click the slider track to jump to H + 50,
   hold 2 s, jump back, hold 2 s. Do five cycles. Never go above 1700.
3. In the log, for each step, take the time from the `motor[n]` edge to `eRPM[n]` reaching 63 % of its change. Discard a
   step if `motor[n]` took more than 5 ms to change. If `eRPM[n]` is missing from the log, stop and check `dshot_bidir`.
4. Repeat on all four motors. The motor's lag is the mean of its ten steps. Use the largest of the four to pick the row.
5. Put back `blackbox_mode = NORMAL` and `blackbox_sample_rate = 1/8`.

| Check | Pass | Stop |
|---|---|---|
| Up and down steps on one motor | within 30 % | over 50 %: check the prop, bearing and joints |
| Motors against each other | within 25 % | over 40 %: find the slow motor |
| Measured lag | 10 to 60 ms | outside: this table does not apply |

### Confirm the row on the first tethered hover

Paste the row with props off and read it back with `get`. Log at 1/2. Hover for 20 s on the tether, then command three
5 deg steps on roll and on pitch. All limits are (est), set around the predictions above.

| Blackbox reading | Prediction | Pass | Stop and disarm |
|---|---|---|---|
| Gyro oscillation, 2 to 30 Hz, steady hover | none | under 10 deg/s peak to peak | over 30 deg/s, or growing |
| Attitude step overshoot | 0 % | 15 % or less | over 30 % |
| Attitude step rise | 0.40 to 0.42 s | 0.30 to 0.60 s | over 1 s |
| `motor[]` above 20 Hz | 0.09 to 0.30 % rms | 1 % rms or less | over 3 % rms |
| Fixed gyro peak, 100 to 150 Hz | not predicted in level | under 5 deg/s | over 10 deg/s, or rising with D |
| Motor at the output limit in steady hover | never | never | over 100 ms |
| Motor base after the run | | 45 C or less | over 45 C |

After a stop on slow ringing, recheck the measured lag. After a stop on a 100 to 150 Hz peak, go down one row.

## 9. Limits

1. Motor lag is a first-order fit to a motor and ESC that have not been measured. Large steps may be slower than the
   small-signal value.
2. The frame modes are from the 110.2 g frame v3.4 model. For the lighter aircraft their gain is scaled by mass and their
   frequency is covered by +/-15 %. The pack mounting is not modelled, and a concept frame would need its own modes.
3. Thrust curves and vibration levels are estimates. Battery sag appears only through the thrust gain and the 2 % headroom
   case.
4. I is held at 30 or more so that the loop can still trim a steady moment. The search always chose this floor, so it is
   a design choice, and a higher I would trade margin for gust recovery.
5. Each axis is analysed alone. Gyroscopic and cross-axis coupling, ground effect, propwash and the guard flow are not in
   the model. Angle feedforward from stick steps is not in the Simulink model.
6. No gain here is confirmed until the checks in section 8 pass on the aircraft.

Files: `sim/pid_tuning/` (`run_all.m`, `pursuit_pid_tune.slx`, `build_pursuit_pid_tune.m`, `open_photo_windows.m`) and
`sim/pid_tuning/out/` (`proposed_pid_cli.txt`, `results_table.csv`). Figures: `docs/record/fig/pid_*.pdf` and `.png`.
