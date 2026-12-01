# Flight cases and loop margins on the 1 Dec code: results, 1 Dec 2026

Simulation only: nothing built, flown or measured. `firmware/`, `vision/`, `sim/deploy_sil` and `sim/simulink/out` read, not changed. Tags: (spec) set in code, CLI or
data sheet; (calc) arithmetic or linear analysis; (lin) linear model; (slx) Simulink run; (sim) flight SIL; (est) estimate.

## 0 Summary

| Item | Result |
|---|---|
| 29 Nov code rebuilt | Byte-identical to `sim/deploy_sil/libfcsil.dylib` (md5 cdd279fe45de2f3dc4c5352a877b15d9) with its install name. 61 pass, 16 fail of the existing 77 (sim), as recorded |
| 1 Dec code | 61 pass, 16 fail, the same cases (sim). Second set (20: s07_tomin, s22, s23): 13, 7, as recorded |
| Cases that changed | 2 of 97, `s13_walkat_rear_go` and `_b`, metrics only, FAIL before and after (section 1) |
| Rear changes and the no-rear build | No effect found: 95 of 97 cases (every case with no rear sensor) equal in every metric, 29 Nov code to 1 Dec code |
| Height loop (throttle), curve go | 45.4 deg, 12.1 dB, 152 ms, disk 6.9 dB / 41.1 deg (lin). Worst corner 36.6 deg, 9.2 dB, 119 ms, disk 5.35 dB / 33.3 deg (576 corners, 0 unstable) |
| Bearing loop, break at the aircraft | 90.8 deg, 16.2 dB, 842 ms, disk 16.2 dB / 72 deg. Worst corner 86.2 deg, 13.7 dB, 819 ms, disk 13.6 dB / 66 deg (calc) |
| Bearing loop, break at the command | 111.2 deg, no phase crossover, 734 ms, disk 9.6 dB / 53 deg. Worst corner 107.1 deg, 8.2 dB, 703 ms, disk 5.6 dB / 34.6 deg (calc) |
| First-hover PIDs, Quatrefoil inertia | Both axes meet 45 deg and 6 dB at lags 20 to 50 ms only, was 15 to 55 ms (calc). Yaw P 45 I 30: 43.1 deg, under 45 (calc) |

## 1 Flight cases

Harness: `fc_worker.m` runs `lib/sil_cases.m` on the stock `pursuit_sil.slx`, library swapped in memory (`SimUserLibraries`), seed 1, accelerator, 4 processes. "Existing 77": the ids of
`out/sil_frameB`. Equal means every numeric and text metric (relative 1e-9).

- `lib/libfcsil_pre.dylib`: firmware on disk with `shield.*`, `tof.*`, `pursuit_link.h` of 29 Nov (`src_pre/`). Every other compiled file is unchanged since.
- `lib/libfcsil_now.dylib`: firmware on disk at 1 Dec 00:50. Compiled differences: `shield` (rule 2a, option C; rear clear 0.80 m and trusted), `tof` (rear floor rule, 0.80 m cap), one constant in `pursuit_link.h`.
  `tof_hw`, `tof_boot`, `main_companion` are not in the library, so the boot order is not exercised.
- Verification: 29 Nov code gives 61 and 16 with every metric of 95 of 97 cases equal to `out/sil`. The two that differ, s13 rear, differ because the vision reverse gate on disk moved from 1.0 to 0.80 m on 30 Nov.
  With the 1.0 m rule put back (`old_rear.py`) both cases equal the record in every metric.

| s13_walkat_rear, person walks at 1.6 m/s, wall 1.5 m behind, rear sensor on (not in the order) | go | b |
|---|---|---|
| Tail to wall, m, criterion 0.35: recorded (29 Nov firmware and vision) | 0.220 | 0.219 |
| 29 Nov firmware, vision on disk | 0.311 | 0.243 |
| 1 Dec firmware, vision on disk | **0.351** | **0.348** |
| Largest nose-down command under 1.5 m, deg, criterion 0.5: 29 Nov / 1 Dec firmware | 0 / 3.40 | 0 / 3.45 |
| Fastest backward, m/s: 29 Nov / 1 Dec | 1.08 / 0.72 | 0.82 / 0.72 |
| Closest to the person (CG), m: 29 Nov / 1 Dec | 0.013 / 0.021 | 0.006 / 0.020 |
| Result, all rows | FAIL | FAIL |

Why: rule 2a brakes the backward drift inside the keep-out, so the tail keeps more room. The case counts any forward command over 0.5 deg under 1.5 m as a fail; the rule predates the exception, so go now
fails on that line alone (wall passes by 1 mm), b also misses 0.35 by 2 mm. The person still reaches the aircraft in both (range under 0.03 m; the plant has no person contact). Not a pass to quote.

Failing now, reasons as in RESULTS_final_build section 10: s04_link (4), s07_battery (2), s11 (4), s12_fast (2), s13_walkat_rear (2), s16 (2); second set s07_battery_tomin (2), s22_circle_go, s22_circle_noarm_go,
s22_fol_100_noarm, s22_fol_200_noarm, s22_hold_200_noarm. Passing: the other 61 and 13 (`cases.csv`). Metric differences: `changed.csv`.

## 2 Height loop

Model `loops/pursuit_height_final.slx` (rebuilt from `old/build_height_model.m`) and `height_loop_now.m`. Plant: `pursuit_params` final build, curve go and b, lift, sag compensation at the hover cell voltage, gains from `alt_hold.cpp`
(0.35, 0.08, 0.22 (spec)), filter from `estimator.h`.

- The 22 Nov model was short of one thing the firmware does: a range sample is moved to now on the filter's climb rate, age + 16.5 ms (`companion.cpp` EC-01, `range_age_extra_s`). Added. Without it: 36.3 deg, 11.2 dB (lin).
- "Nominal" takes the sensor 16.5 ms late (half a VL53L0X budget, calc), which the firmware corrects. Taken at the frame instant, as in the SIL: 51.0 deg, 11.1 dB, disk 7.1 dB.
- Attitude inertia does not enter the height loop. The mass (128.27 g) does.
- Check: sine probe on the throttle stick of `pursuit_sil` on the 1 Dec library, 0.3 to 2.2 Hz: within 6 deg and 1.8 dB of the model with the cell voltage held, 1.2 dB with the cell's sag in the gain (both curves, `probe_height.csv`);
  at 3 Hz the SIL is 5 to 6 dB lower. With 60 ms thrust lag (0.5, 1.0, 1.7 Hz) within 5 deg and 0.9 dB (sag in the gain).

| | Phase deg | Gain dB | Delay ms | Disk dB / deg | Crossover Hz |
|---|---|---|---|---|---|
| go, nominal | 45.4 | 12.1 | 152 | 6.85 / 41.1 | 0.83 |
| b, nominal | 45.7 | 12.2 | 155 | 6.93 / 41.5 | 0.82 |
| go, cell sag in the gain | 46.7 | 12.7 | 166 | 7.19 / 42.8 | 0.78 |
| go, thrust lag 60 ms | 40.4 | 10.7 | 138 | 5.91 / 36.3 | 0.81 |
| worst of 576 corners | 36.6 | 9.2 | 119 | 5.35 / 33.3 | |

Corners: mass 125, 131 g and drag 0.05, 0.10, 0.15 (follow study, `ff/margin_corners.m`); thrust lag 30, 40, 60 ms, thrust scale 0.95, 1.05, cell 3.85, 4.20 V (`mc/mc_draw.m`, the follow study has none of them); range late 0, 16.5 ms;
sag in the gain or not; both curves. Worst: b, 125 g, drag 0.05, 60 ms, 1.05, 4.20 V, sensor 16.5 ms late (gain margin worst with it 0 late).
Step 0.5 to 0.8 m: overshoot 3.1 cm, both curves (slx, no noise). 

## 3 Bearing loop

Model `loops/pursuit_bearing_final.slx` (from `old/build_bearing_model.m`): 33 ms frames, 57.5 ms exposure to motor, UART 1 ms, angle acceleration 45 deg/s^2, `fc_response_s` 0.10 s, yaw lag 50 ms (est).
Body inertia does not enter: the yaw rate loop is that lag (its own margins: section 4). Margins quoted: the real `FollowController` by sine injection (`bearing_law.py`, the probe of `sim/track_toolbox/yaw_margin.py`), break at the
command (predictor told) and at the aircraft (not told), deadband off. Its check against the exact loop reads 0.079, recorded 0.080. One-way delay 14.6 ms as the SIL's own link measures it (the recorded study took 2 ms).
Nominal telemetry stamp 20 ms late: the app stamps attitude when it polls, MSP age 15 ms plus 0 to 33 ms in the queue (calc).

| Break | Case | Phase deg | Gain dB | Delay ms | Disk dB / deg |
|---|---|---|---|---|---|
| aircraft | nominal | 90.8 | 16.2 | 842 | 16.2 / 72.4 |
| aircraft | worst of 36 | 86.2 | 13.7 | 819 | 13.6 / 66.3 |
| command | nominal | 111.2 | none found | 734 | 9.6 / 53.3 |
| command | worst of 36 | 107.1 | 8.2 | 703 | 5.6 / 34.6 |

Corners: latency 45, 57.5, 100, 150 ms (follow study); yaw lag 33, 50, 67 ms (its 20 to 40 ms rate lag over 30, scaled to 50, est); stamp 0, 20, 40 ms late. Drag, mass, flow scale and range noise of the follow study are not in this loop.
The disk margin is on a 27-point grid. The linear `bearing.csv` gives 89.3 deg and 16.2 dB at the aircraft; it has no stamp-error path, so use it only for the model figure.

Probe in the flight SIL at the yaw stick (`probe_yaw.csv`, 1 Dec library): crossover about 0.35 Hz, phase margin 89 to 91 deg, disk 12.1 dB or more on the points up to 2.5 Hz over latency 45 to 140 ms and lag 33 to 67 ms (sim). Above 1 Hz it reads
2 to 4 dB more gain than the linear model, and at 2.5 Hz 32 deg more lag at 57.5 ms, 58 deg at 140 ms (the stamp-error path). Above 3 Hz it does not repeat: 5 Hz at 33 ms reads 0.43 on seed 1, 0.07 on seeds 2 and 3, so nothing above 3 Hz is quoted. 150 ms does not take off (frame-age rule), 140 ms used.

## 4 First-hover PIDs against the Quatrefoil inertia

`loops/pid_final.m`: `sim/pid_tuning` bank, filters, curves, lags, chips, thrust gains; aircraft 128.42 g (Ixx 7.58e-5, Iyy 1.571e-4, Izz 2.222e-4 kg m^2 (calc)), and 125 and 131 g with the inertia scaled, 13,608 corners (3 aircraft, study 4). The same code on the study's own inertia
gives 16,636 of 18,144, as recorded, but only with the 23 Nov plant file (`PURSUIT_BUILD=frameB`); the final plant file gives 16,574.

| Lags ms | Axis | Corners meeting 45 deg and 6 dB | Rate PM deg | Rate GM dB | Attitude GM dB | Disk dB / deg | Rate delay ms |
|---|---|---|---|---|---|---|---|
| 10 to 60 | both | 11,646 of 13,608 (0 unstable) | 18.3 | 1.4 | 5.9 | 1.3 / 8.3 | 1.4 |
| 20 to 60 | both | 8,856 of 9,720 | 39.2 | 6.2 | 5.9 | 5.0 / 31.3 | 7.1 |
| 20 to 60 | roll | 4,860 of 4,860 | 46.8 | 6.2 | 10.8 | 5.2 / 32.6 | 7.1 |
| 20 to 60 | pitch | 3,996 of 4,860 | 39.2 | 11.7 | 5.9 | 5.0 / 31.3 | 24.3 |
| study inertia, 20 to 60 (recorded) | both | 12,492 of 12,960 | 43.3 | 8.2 | 8.4 | 7.0 / 42.1 | |

- Roll (Ixx 27 % under the study's two-pack 1.037e-4): gain too high. At 15 ms 40.8 deg, 4.1 dB; at 10 ms 18.3 deg, 1.4 dB. Pass from 20 ms, gain margin 6.2 dB there.
- Pitch (Iyy 50 % over 1.049e-4): too slow. Below 45 deg at 55 ms (42.2) and 60 ms (39.2, attitude GM 5.9 dB). Passes 10 to 50 ms (45.6 deg at 50).
- Worst-case disk margin, 20 to 60 ms, `wcdiskmargin`: roll 5.3 dB / 33.1 deg (study 6.6 / 40.0), pitch 6.3 / 38.2 (7.2 / 42.7).
- The four lag rows all still meet 45 deg and 6 dB on every corner of their band: 5,832, 3,888, 3,888, 5,832; disk limits 6 dB and 45 deg met by 5,582, 3,574, 3,544, 5,526. So the note's advice stands: measure the lag, load the row.
- Default gains: 315 of 13,608 unstable, all pitch (study 99 of 18,144).
- Yaw P 45 I 30, Izz 2.222e-4: 43.1 deg, 14.1 dB (study 47.3, 11.8). I 26 gives 45.3 deg (calc). Nothing changed in the CLI file.

## 5 Not possible, not modelled

1. **Quatrefoil frame modes in the rate loop: missing.** The modal gains are frame v3.4's (`sim/dyn_toolbox`); no r3 or r5 modal gains at the gyro and motors exist in the repository (r5's first motors-only elastic mode is 42.4 Hz (FE), v3.4's 72 Hz). Rows above keep the v3.4 modes as the study
   did. Rigid body alone gives the same verdict: first-hover 8,856 of 9,720 at 20 to 60 ms; roll GM at 15 ms 4.9 dB. Gain margins near the modes are not a result for this frame.
2. Motor lag, thrust curves and vibration (est). Tunes not re-optimised for the new inertia: not asked.
3. `pt_ops` hover uses the weight per motor, not the 5.5 % airframe lift (inside the 0.8 to 1.2 gain spread).
4. Height: filter gate, re-seat, ramp and cell discharge not in the linear model. Bearing: clamp, deadband and gesture rules not in it.
5. One noise seed per flight case, as recorded. No gust, no contact with people or walls.

## 6 Figures (exported by MATLAB or Simulink, `loops/export_figs.m`; PNG and PDF in `figures/`)

Block diagrams printed from the models: `fc_height_model`, `fc_height_companion`, `fc_height_motors`, `fc_bearing_model`, `fc_bearing_vision`. Simulink run: `fc_height_step`. Control System and Robust Control Toolbox: `fc_height_margin`,
`fc_height_margin_worst`, `fc_height_disk`, `fc_bearing_margin_plant`, `fc_bearing_margin_command` (linear, nominal stamp 0). Probe against model: `fc_height_probe`, `fc_bearing_probe`. PID: `fc_pid_by_lag`. Flight SIL log: `fc_s13_rear`.
No figure of the 95 unchanged cases.

## 7 Files and rerun

`build_libs.sh SCRATCH`; `run_final_code.sh SCRATCH` (97 cases each library, about 10 min); `compare.py SCRATCH/out`; `fc_worker.m`, `old_rear.py`; `loops/` (`ctl_params.m`, `height_loop_now.m`, `height_corners.m`, `sil_probe.m`, `bearing.m`,
`bearing_law.py`, `pid_final.m`, `fc_eval.m`, `export_figs.m`, `*.csv`). Order in `loops`: `height_corners`, `sil_probe('height')`, `sil_probe('yaw')` (FC_CACHE set), `bearing`, `bearing_law.py`, `pid_final`, `export_figs`.
