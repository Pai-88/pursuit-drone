# Simulink SIL on the final build: results, 29 Nov 2026

Sections 0 to 9 are the run before the firmware fixes (`out/sil_before_fixes`). Section 10 is the four fixes approved
the same day and the rerun (`out/sil`): existing set 43 pass, 34 fail before; 61 pass, 16 fail after (sim).

Quatrefoil r3 body, two GNB 1050 mAh packs on carrier rev A, companion sources of 23 Nov. Model
`sim/simulink/pursuit_sil.slx` (Aerospace Blockset 6DoF, fixed step 1 ms, ode4) built by `build_sil_model.m` from
`pursuit_params.m`; companion `sim/deploy_sil/libfcsil.dylib` in C Caller blocks; the onboard vision app
(`vision/maixcam`, `vision/pursuit` as on disk) through `maixcam_sim.py`. Simulation only: nothing is built, flown or
measured. Tags: (spec) set in code, CLI or data sheet; (calc) arithmetic from stated inputs; (CFD) the hover CFD;
(sim) a result of this model; (est) an estimate.

## 0 Summary

| Item | Result |
|---|---|
| Plant | Moved to the final build (section 1). Mass, lift, sensor and camera positions change results; inertia and CG are in the model but move nothing here (rate loops closed as lags around J; CG trim is Betaflight's I term) |
| Companion library | Rebuilt from the 23 Nov sources; no warnings. On the frame B plant it gives the same value in every metric of all 77 cases as the 22 Nov library (sim) |
| Existing set, 77 cases | Frame B rerun 59 pass, 18 fail (sim). Final build 43 pass, 34 fail (sim). The 22 Nov record holds 3 cases (2 pass, 1 fail); the rerun gives the same 3 results |
| What changed | 17 pass to FAIL and 1 FAIL to pass, all on curve b, one cause: a take-off hand-over that lands on the front sensor's keep-out, 1 take-off in 8 on curve b (section 3.2). On noise seed 2 the b set matches frame B case for case. Curve go: no pass/fail change |
| Lens lever arm (s22) | 0.12 m/s (calc) phantom sideways velocity at 200 deg/s, read as 0.119 m/s (sim). CG drift from the yaw start to 4 s after: HOLD 0.101 m at 100 deg/s, 0.374 m at 200 deg/s against 0.004 and 0.010 m with the lens at the CG (sim). The 46 deg/s yaw command clamp is the only limit that catches it, and only for commanded yaw |
| Crouch onset (s23) | At the 3 m standoff a forward command of up to 7.26 deg (two frames at the pitch slew) goes out 0.29 to 0.35 s into a 0.6 to 1.0 s crouch; aircraft pitch peak 1.87 to 2.33 deg; closing 0.09 to 0.14 m; closest 2.67 m against 2.0 m (sim). Feet hold at 0.09 to 0.19 s, posture rule at 0.19 to 0.55 s (sim) |
| Current | Peak 9.6 to 11.1 A on curve go, 14.5 to 16.1 A on curve b (sim), against 24 A (spec); per motor 3.81 A at most against 6 A (spec) |

## 1 Plant: what changed

Every value is in `pursuit_params.m` with its source; `pursuit_params('build','frameB')` returns the 22 Nov numbers.

| Quantity | 22 Nov model (frame B v3.4) | Final build (Quatrefoil r3) | Source |
|---|---|---|---|
| All-up mass | 131.69 g (est) | 128.27 g (est) | `r3_cg.py` with `body_mass.json` |
| CG from the rotor centre (x fwd, y left, z up from the underside) | at the centre | (0.65, 0.68, 11.42) mm (calc) | same |
| Inertia about the CG, body axes | diag 6.5e-5, 5.5e-5, 9.0e-5 kg m^2 (est) | Jxx 7.58e-5, Jyy 1.571e-4, Jzz 2.222e-4; Jxy 1.9e-6, Jxz -3.9e-6, Jyz 2.7e-6 kg m^2 (calc) | `lib/qf_mass_props.m`, method below |
| Rotor axes | (+/-40.31, +/-40.31) mm (spec) | same, disk plane 11.6 mm (spec) | `r3_layout.py` MOTORS, ZPROP |
| Guard outer radius | 28.3 mm (calc) | 29.0 mm (calc) | frame STL y extent 69.30 - 40.31 mm |
| Reach ahead / behind the CG (wall metrics) | guard, 68.6 mm both (calc) | nose 75.56 mm, tail 85.80 mm (calc) | frame STL x 76.21 and -85.15 mm |
| Front VL53L5CX from the CG | 37.1 ahead, 0 right, 22.5 mm above the feet | 73.12 ahead, 10.88 right, 14.4 mm above the feet (calc) | `r4_pololu.py`: back face 71.25 + 1.02 board + 1.5 package |
| Front zone map | 22 Nov map in block and library | driver (r, c) = wire row 3-c, column r in `tof_front.m` and the library (`TOF_FRONT_TURNS_CW = 1`, spec) | `tof.h` |
| 3901-L0X lens from the CG | at the CG | 34.35 ahead, 0.68 right, 10.57 mm below (calc) | FLOW lens x 35.0, z0 0.85 |
| Lens above the floor at rest | 9.4 mm (calc) | 6.85 mm: 0.85 mm + 6.0 mm soles (calc; soles est) | `r3_cg.py` soles at z -3.0 |
| Camera from the CG; above the lens | at the CG; 21.1 mm (calc) | 64.65 ahead, 6.32 mm left; 10.75 mm (calc; position est) | `r3_cg.py` camera item |
| Hover thrust per rotor | weight share, no airframe lift | disk 0.298 N, 30.4 gf (calc, CFD); airframe lift taken as 5.5 % of disk thrust, gain 1.0553 (calc, CFD) | `cfd.md` section 6. `sim/aero_campaign/rotor_model/RESULTS.md` appeared at 12:31 during the runs with no hover value (summary, Gemfan and validation sections unfilled; it takes 0.298 N as its own target), so 0.298 N stands |
| Motor power at hover | 4.35 g/W at 131.7 g (calc) | 29.1 W, four motors at 128.27 g (calc) | `cells.md` scaling; CFD hover power equal to frame B within -1.3 to +3.4 % |
| Thrust curve go | GO limit just met at 32.9 gf | GO limit just met at 30.4 gf of disk thrust | `MOTOR_TEST.md` GO definition |
| Cell | P30B 3000 mAh, data sheet curves, path 12.5 mOhm (est) | two GNB 1050 mAh LiHV in parallel charged to 4.20 V: 1850 mAh (est, 88 % of rated), P30B open-circuit shape (est; no GNB curve published), packs 5 mOhm (est), path 8.5 mOhm (calc) | `carrier_path.inc` |
| Current limit | output limit 0.70, about 24 A (est) | output limit 0.70 (spec, provisional); 6 A per motor and 24 A total checked in every case, not enforced (spec) | `betaflight_matrix1s.txt` |
| Battery thresholds | 3.30 V cap, 3.15 V landing (spec) | unchanged (spec) | `companion.h`; CLI `vbat_warning_cell_voltage = 330` |
| Hover seed at a full cell, go / b | 0.79 / 0.51 (sim) | 0.79 / 0.45 (sim) | gate-3 rule |

Inertia method (calc): the component list is `r3_cg.py` items() with the CAD body masses, the list that gives 128.27 g
and the CG above. Bought parts are point masses at their `r3_cg.py` positions. The six printed parts are solids: each
STL integrated by signed tetrahedra at uniform density, scaled to its CAD mass, moved to the CG by the parallel-axis
rule; STL centroids sit within 0.04 mm of the CAD centres of mass (calc). Left out: the bought parts' own inertia; the
two packs as boxes would add 0.7e-6, 15.6e-6, 15.6e-6 kg m^2 (calc), 1 %, 10 % and 7 %. Jyy is 2.9 times the 5.5e-5
the 22 Nov model used (calc); the SIL closes the rate loops as 30 ms and 50 ms lags, so this does not reach any result
here, but it is the pitch inertia Betaflight's PIDs see.

Model changes, no new physics paths besides these: full inertia tensor in the 6DoF and the rate-loop gain; airframe
lift gain after the thrust lag (power still on disk thrust); lens lever arm v_lens = v_cg + w x r in `blocks/flow_geom.m`;
lateral offset of the front sensor in `blocks/tof_front.m`; camera offset in `maixcam_sim.py`; wall metrics on the nose
and tail. Check: the current model with `build frameB` (run C below) gives the 22 Nov results in every metric.

## 2 Companion library

`sim/deploy_sil/build.sh`, Apple clang, `-O2 -Wall -Wextra`: no warnings. Sources newer than the 22 Nov library:
`companion.cpp`, `companion.h`, `source_arbiter.*`, `uart_frame.*`, `status_light.*`, `link_policy.cpp`, `led_strip.h`
(23 Nov 00:04), `tof.cpp`, `tof.h` (16:43), `estimator.h` (16:44, comment only). md5 73e58eb95925498e08f6216b6eeb04ea
(22 Nov) to 274f9b309940340a78caf3f8fcef2c19 (29 Nov). The 22 Nov library is kept as
`sim/deploy_sil/old/fcsil1122.dylib` (install name changed, code unchanged) for run A.

## 3 Existing scenario set (s01 to s21)

### 3.1 Runs

77 cases: scenarios 1 to 20 on thrust curves go and b, s21 once. Criteria as written in `lib/sil_cases.m`; noise seed 1.

| Run | Model and library | Plant | Pass | Fail | Results |
|---|---|---|---|---|---|
| 22 Nov record | 22 Nov | frame B | 2 (sim) | 1 (sim) | 3 cases only: `out/sil_prev_20261122` |
| A | 22 Nov model, 22 Nov library | frame B | 59 (sim) | 18 (sim) | `out/sil_frameB` |
| C | current model, 23 Nov library | frame B | 59 (sim) | 18 (sim) | `out/sil_frameB_lib1123` |
| B | current model, 23 Nov library | final build | 43 (sim) | 34 (sim) | `out/sil` |

A gives the three recorded results: s01_gate3_go and s14_charge_go to the last digit; s13_walkat_norear_go with the same
modes and result but values moved (wall clearance 1.471 to 1.493 m), because every run here uses the vision code as on
disk, which changed on 23 Nov (posture rule, feet check, range gate); the 22 Nov vision tree is not on disk. A and C
agree in every metric of all 77 cases: the 23 Nov companion changes and the model's restructuring move nothing on the
frame B plant. Every change from A to B is the plant.

### 3.2 What changed from A to B, and why

| Change | Cases | Cause |
|---|---|---|
| pass to FAIL (17) | s01_gate3_b, s02_steps_b, s05_dropout_b, s05_stall_b, s06_failsafe_flow_b, s06_failsafe_noflow_b, s08_early_hi_b, s08_range_050cm_b, s08_range_100cm_b, s09_port_b, s09_replies_b, s10_surface_b, s12_draft_b, s12_entry_b, s13_walkat_norear_b, s15_frozen_cam_b, s15_frozen_pipe_b | keep-out landing at the take-off hand-over, below |
| FAIL to pass (1) | s14_charge_b | the same: the aircraft is on the floor by 7.6 s and never charges the wall. Not a pass in substance |

Mechanism (s01_gate3_b, sim): on curve b the take-off hands over at 5.40 s. On that pass the companion's height reads
0.148 m against a true lens height of 0.089 m, +0.059 m: the first range samples, two sigma high (0.03 m noise, est),
on a height filter seeded from them. The front sensor's floor mask then expects the floor farther than it is, the
lower zones count the floor as an obstacle inside 1.2 m, and 20 ms after the hand-over the shield's hold-and-land
starts a committed landing (reason KEEPOUT_LAND 22, shield bits 84). Peak height 0.377 m, on the floor at 7.6 s (sim).
Every b case shares the take-off, so every b case that tests something in the air fails. Eight b cases still pass in
B with the aircraft on the floor and test nothing on this seed: s01_ceiling_b, s14_charge_b, s17_range_frozen_b,
s17_range_12cm_b, s17_range_3cm_b, s18_front_dead_b, s19_trim_draft_b, s20_crouch_b.

Isolation (s01_gate3_b, final build, one number back to frame B at a time, sim):

| Change | Hand-over | Height error at hand-over | Keep-out landing |
|---|---|---|---|
| none (final) | 5.40 s | +0.059 m | yes |
| front sensor at the frame B place | 5.40 s | +0.059 m | no |
| no airframe lift (seed 0.48) | 5.52 s | 0.000 m | no |
| P30B cell and path (seed 0.47) | 5.52 s | +0.002 m | no |
| mass 131.69 g (seed 0.46) | 5.50 s | -0.017 m | no |
| lens height 9.4 mm, lever arm off, camera at the CG | 5.40 s | +0.059 to +0.060 m | yes |
| seed forced 0.44 / 0.451 to 0.50 | 5.50 s / 5.40 s | -0.019 m / +0.059 m | no / yes |

Eight noise seeds, s01 take-off (sim): final b 1 of 8 land (height error at hand-over -0.028 to +0.059 m); final go 0 of
8 (-0.032 to +0.029 m); frame B go and b 0 of 16 (-0.039 to +0.040 m). Reading: the nose mount puts the sensor 8.1 mm
lower than on frame B (14.4 against 22.5 mm above the feet, calc) and 36 mm further forward, so its lower rows leave the
floor tolerance (0.10 m or 15 %, spec) for a smaller height error; on frame B a +0.040 m error did not fire, on the
Quatrefoil +0.059 m does. The lighter, lifted airframe brings curve b's hand-over onto the 5.40 s frame that carries
the high sample. A nuisance landing in the safe direction, about 1 take-off in 8 on curve b (sim, 8 seeds), none in 8
on curve go. A fix belongs in the firmware (section 8, item 1).

The b set rerun on noise seed 2 (`out/sil_seed2`, final build): 29 pass, 9 fail (sim), the same pass or fail as run A in
all 38 b cases (the folder also holds s11_follow_box_go, picked up by its id prefix: FAIL as in A); s01_gate3_b hands
over at 5.46 s and holds 0.5 m within 0.096 m (sim). Curve b on the final build is
otherwise as frame B; the 17 changes are the one hand-over event.

### 3.3 Failures in both builds (A, C and B)

| Cases | Value A / B (sim) | Criterion | Reason |
|---|---|---|---|
| s04_link_050cm, s04_link_100cm, s16_powercut (go and b) | HOLD 0.12 / 0.12 s after the last command, held 2.3 / 2.3 s | HOLD at the 400 ms timeout +/- 0.06 s, held 2.0 +/- 0.06 s | the 150 ms frame-age HOLD (spec) now enters HOLD first; the landing comes 0.4 + 2.0 = 2.4 s after the last command (spec) as designed. The criterion predates the frame-age rule. Touchdown 0.04 to 0.34 / under 0.26 m/s against 1 m/s |
| s07_battery (go, b) | A: cap 24.8 s and landing 6.6 s after the first crossing; height 0.43 m off (go). B: no take-off | cap and landing 2 +/- 0.25 s after 3.30 and 3.15 V; within 0.1 m | A: the reported cell crosses 3.30 V and comes back, so the 2 s timer restarts; on go the throttle sits at the 0.85 limit at a low cell. B: the case starts the packs at 3.34 V loaded, which is 3.47 V at rest on 13.5 mOhm (calc), under the 3.60 V take-off minimum (spec): section 6 |
| s11_follow, s11_follow_box (go, b) | 53 % / 53 % inside 3.0 +/- 0.5 m; walk standoff 3.92 / 4.02 m (go) | 90 % (MIS-01) | the P law against drag trails while walking (`sil.md` section 6, `control.md` finding 5). B trails 0.10 m more: the follow law holds the camera's range and the camera now sits 64.65 mm ahead of the CG |
| s12_fast (go, b) | HOLD 0.16 s, then a committed landing | HOLD 10 s | the stimulus flies the aircraft at the person standing 3 m ahead: at 20.22 s the CG is 1.41 m from them and the shield's hold-and-land fires (reason 22) as designed. The case needs the person out of the path |
| s13_walkat_rear (go, b) | wall clearance -0.227 / -0.030 m (go) | 0.35 m | with the optional rear sensor the aircraft backs into the wall; not in the order |
| s14_charge_go | wall clearance 0.046 / 0.091 m; 1.74 / 1.72 m/s | 0.35 m | a 12 deg charge reaches 1.7 m/s before the shield starts to cut the lean at 1.94 m from the wall; the keep-out landing at 1.17 m and the shield's brake stop the nose 0.091 m short (B). The CG stops 0.052 m earlier than on frame B (calc from the two clearances and reaches) |

### 3.4 Values that moved with pass/fail unchanged (go, A to B, sim)

s01 hold error 0.098 to 0.096 m; s11 walk standoff 3.92 to 4.02 m; s12_draft travel 0.69 to 0.71 m; s13_walkat_norear
wall clearance 1.49 to 1.46 m (tail metric); s14 wall clearance 0.046 to 0.091 m. Touchdown speeds move by up to
+/- 0.7 m/s between single-seed runs (s06_failsafe_flow 0.10 to 0.36, s17_range_frozen 0.95 to 0.22 m/s) and stay
under 1 m/s where that is the criterion; they are single samples of a contact event, not a trend.

### 3.5 Current against the one limit

Peak cell current, every flown final-build case (sim): curve go 9.6 to 11.1 A, curve b 14.5 to 16.1 A (take-off ramp), against
24 A (spec): margin 7.9 A at the worst case. Per motor at most 3.81 A against 6 A (spec). The current is the
momentum-scaled power model through the 29.1 W hover point (calc), not a motor measurement; `MOTOR_TEST.md` decides.

### 3.6 Case table

A and B values, all (sim); C equals A in every value. Rows s22 and s23 are in sections 4 and 5.

| Case | 22 Nov record | A: frame B, 22 Nov library | C: frame B, 23 Nov library | B: final build | Metrics A / B (sim) |
|---|---|---|---|---|---|
| s01_ceiling_b | - | pass | pass | pass | peak_z 1.09 / 0.377; hold_max_err 0.0999 / -; t_handover 5.6 / 5.4; I_peak_A 14.5 |
| s01_ceiling_go | - | pass | pass | pass | peak_z 1.1 / 1.08; hold_max_err 0.0997 / 0.0978; t_handover 6.32 / 6.26; I_peak_A 9.78 |
| s01_gate3_b | - | pass | pass | FAIL | peak_z 0.547 / 0.377; hold_max_err 0.0994 / -; t_handover 5.6 / 5.4; I_peak_A 14.5 |
| s01_gate3_go | pass | pass | pass | pass | peak_z 0.547 / 0.546; hold_max_err 0.0983 / 0.096; t_handover 6.32 / 6.26; I_peak_A 9.78 |
| s01_noseed_b | - | pass | pass | pass | I_peak_A 0.788 |
| s01_noseed_go | - | pass | pass | pass | I_peak_A 0.788 |
| s02_steps_b | - | pass | pass | FAIL | peak 1.05 / 0.377; err08 0.0333 / 0.8; errceil 0.0303 / 1; err05 0.057 / 0.5; I_peak_A 14.5 |
| s02_steps_go | - | pass | pass | pass | peak 1.05 / 1.05; err08 0.0298 / 0.0334; errceil 0.0396 / 0.0397; err05 0.0694 / 0.0697; I_peak_A 9.78 |
| s03_seed_hi_b | - | pass | pass | pass | peak_z 0.733 / 0.451; flew yes / yes; I_peak_A 16.1 |
| s03_seed_hi_go | - | pass | pass | pass | peak_z 0.679 / 0.679; flew yes / yes; I_peak_A 9.65 |
| s03_seed_lo_b | - | pass | pass | pass | peak_z 0.571 / 0.553; flew yes / yes; I_peak_A 10.9 |
| s03_seed_lo_go | - | pass | pass | pass | peak_z 0.52 / 0.524; flew yes / yes; I_peak_A 9.66 |
| s04_link_050cm_b | - | FAIL | FAIL | FAIL | hold_after 0.12 / -; hold_s 2.3 / -; touchdown_speed 0.0478 / -; I_peak_A 14.5 |
| s04_link_050cm_go | - | FAIL | FAIL | FAIL | hold_after 0.12 / 0.12; hold_s 2.3 / 2.3; touchdown_speed 0.338 / -0.00257; I_peak_A 9.66 |
| s04_link_100cm_b | - | FAIL | FAIL | FAIL | hold_after 0.12 / -; hold_s 2.3 / -; touchdown_speed 0.00383 / -; I_peak_A 14.5 |
| s04_link_100cm_go | - | FAIL | FAIL | FAIL | hold_after 0.12 / 0.12; hold_s 2.3 / 2.3; touchdown_speed 0.0358 / 0.256; I_peak_A 9.67 |
| s05_dropout_b | - | pass | pass | FAIL | max_dev 0.0414 / 0.5; landed no / yes; I_peak_A 14.5 |
| s05_dropout_go | - | pass | pass | pass | max_dev 0.0421 / 0.0389; landed no / no; I_peak_A 9.71 |
| s05_stall_b | - | pass | pass | FAIL | max_dev 0.0431 / 0.5; landed no / yes; I_peak_A 14.5 |
| s05_stall_go | - | pass | pass | pass | max_dev 0.0436 / 0.041; landed no / no; I_peak_A 9.71 |
| s06_failsafe_flow_b | - | pass | pass | FAIL | hold_s 9.98 / -; touchdown_speed 0.396 / -; hold_drift_m 0.00796 / -; I_peak_A 14.5 |
| s06_failsafe_flow_go | - | pass | pass | pass | hold_s 9.98 / 9.98; touchdown_speed 0.102 / 0.359; hold_drift_m 0.00697 / 0.00975; I_peak_A 9.67 |
| s06_failsafe_noflow_b | - | pass | pass | FAIL | hold_s 3 / -; touchdown_speed 0.00279 / -; hold_drift_m 0.00298 / -; I_peak_A 14.5 |
| s06_failsafe_noflow_go | - | pass | pass | pass | hold_s 3 / 3; touchdown_speed 0.355 / 0.641; hold_drift_m 0.00295 / 0.00179; I_peak_A 9.73 |
| s07_battery_b | - | FAIL | FAIL | FAIL | cap_delay 18.5 / -; land_delay 17.6 / -; hold_err_before_land 0.193 / -; touchdown_speed 0.31 / -; q0_mAh 1570 / 1415; I_peak_A 0.967 |
| s07_battery_go | - | FAIL | FAIL | FAIL | cap_delay 24.8 / -; land_delay 6.56 / -; hold_err_before_land 0.429 / -; touchdown_speed 0.339 / -; q0_mAh 1570 / 1415; I_peak_A 0.967 |
| s07_battery_tomin_b | - | - | FAIL | FAIL | cap_delay - / 8.7; land_delay - / 6.6; hold_err_before_land - / 0.201; touchdown_speed - / -0.0125; q0_mAh - / 1150; I_peak_A 14.8 |
| s07_battery_tomin_go | - | - | FAIL | FAIL | cap_delay - / 7.3; land_delay - / 4.5; hold_err_before_land - / 0.438; touchdown_speed - / -0.0116; q0_mAh - / 1150; I_peak_A 11.1 |
| s08_early_hi_b | - | pass | pass | FAIL | touchdown_speed 1.3 / -; peak_after 1.17 / -5.93e-05; z_before 1.18 / -4.69e-05; I_peak_A 16.1 |
| s08_early_hi_go | - | pass | pass | pass | touchdown_speed 0.68 / 0.192; peak_after 1.17 / 1.17; z_before 1.17 / 1.17; I_peak_A 9.58 |
| s08_early_lo_b | - | pass | pass | pass | touchdown_speed 1.84 / 0.0549; peak_after 0.84 / 0.955; z_before 0.811 / 0.937; I_peak_A 10.8 |
| s08_early_lo_go | - | pass | pass | pass | touchdown_speed 0.0953 / -0.00936; peak_after 0.995 / 0.956; z_before 0.982 / 0.945; I_peak_A 9.6 |
| s08_range_050cm_b | - | pass | pass | FAIL | touchdown_speed 0.0386 / -; peak_after 0.496 / -5.93e-05; z_before 0.497 / -5.93e-05; I_peak_A 14.5 |
| s08_range_050cm_go | - | pass | pass | pass | touchdown_speed 0.515 / 0.397; peak_after 0.497 / 0.502; z_before 0.495 / 0.499; I_peak_A 9.64 |
| s08_range_100cm_b | - | pass | pass | FAIL | touchdown_speed 0.0376 / -; peak_after 0.998 / -5.93e-05; z_before 1 / -5.93e-05; I_peak_A 14.5 |
| s08_range_100cm_go | - | pass | pass | pass | touchdown_speed 1.2 / 1.21; peak_after 0.997 / 1; z_before 0.995 / 1; I_peak_A 9.64 |
| s09_port_b | - | pass | pass | FAIL | handback_after 0.16 / 0.46; pilot_after 0.3 / 0; I_peak_A 14.5 |
| s09_port_go | - | pass | pass | pass | handback_after 0.16 / 0.16; pilot_after 0.3 / 0.3; I_peak_A 9.64 |
| s09_replies_b | - | pass | pass | FAIL | handback_after 0.16 / 0.46; pilot_after 0.46 / 0; I_peak_A 14.5 |
| s09_replies_go | - | pass | pass | pass | handback_after 0.16 / 0.16; pilot_after 0.46 / 0.46; I_peak_A 9.64 |
| s10_acc_b | - | pass | pass | pass | max_h -6.09e-05 / -5.93e-05; I_peak_A 0.788 |
| s10_acc_go | - | pass | pass | pass | max_h -6.09e-05 / -5.93e-05; I_peak_A 0.788 |
| s10_surface_b | - | pass | pass | FAIL | peak_on 0.531 / 85.6; peak_off 0.509 / 0.3; thr_exc_on 0.225 / 0; I_peak_A 14.5 |
| s10_surface_go | - | pass | pass | pass | peak_on 0.533 / 0.537; peak_off 0.514 / 0.516; thr_exc_on 0.0985 / 0.0979; I_peak_A 9.78 |
| s11_follow_b | - | FAIL | FAIL | FAIL | frac_inside 0.534 / 0.0966; range_min 2.72 / 2.99; walk_mean 3.93 / 20.5; I_peak_A 14.5 |
| s11_follow_box_b | - | FAIL | FAIL | FAIL | frac_inside 0.545 / 0.0966; range_min 2.59 / 2.99; walk_mean 3.7 / 20.5; I_peak_A 14.5 |
| s11_follow_box_go | - | FAIL | FAIL | FAIL | frac_inside 0.545 / 0.538; range_min 2.61 / 2.77; walk_mean 3.7 / 3.78; I_peak_A 9.83 |
| s11_follow_go | - | FAIL | FAIL | FAIL | frac_inside 0.534 / 0.531; range_min 2.72 / 2.78; walk_mean 3.92 / 4.02; I_peak_A 9.83 |
| s12_draft_b | - | pass | pass | FAIL | lean_max_deg 1.01 / []; speed_last3 0.0795 / -; travel_m 0.691 / []; hold_s 9.98 / -; I_peak_A 14.5 |
| s12_draft_go | - | pass | pass | pass | lean_max_deg 1 / 1.06; speed_last3 0.0796 / 0.0815; travel_m 0.691 / 0.706; hold_s 9.98 / 9.98; I_peak_A 9.67 |
| s12_entry_b | - | pass | pass | FAIL | lean_max_deg 7.8 / []; speed_last3 0.00216 / -; travel_m 0.313 / []; hold_s 9.98 / -; I_peak_A 14.5 |
| s12_entry_go | - | pass | pass | pass | lean_max_deg 7.8 / 7.9; speed_last3 0.00219 / 0.0018; travel_m 0.317 / 0.312; hold_s 9.98 / 9.98; I_peak_A 9.67 |
| s12_fast_b | - | FAIL | FAIL | FAIL | lean_max_deg 8 / []; speed_last3 0.513 / -; travel_m 0.21 / []; hold_s 0.16 / -; I_peak_A 14.5 |
| s12_fast_go | - | FAIL | FAIL | FAIL | lean_max_deg 8 / 8; speed_last3 0.514 / 0.51; travel_m 0.212 / 0.208; hold_s 0.16 / 0.16; I_peak_A 9.64 |
| s13_walkat_norear_b | - | pass | pass | FAIL | wall_clear_min 1.49 / 1.42; forward_inside_15 0 / 0; range_min 0.00421 / 0.027; I_peak_A 14.5 |
| s13_walkat_norear_go | pass | pass | pass | pass | wall_clear_min 1.49 / 1.46; forward_inside_15 0 / 0; range_min 0.00818 / 0.0109; I_peak_A 9.66 |
| s13_walkat_rear_b | - | FAIL | FAIL | FAIL | wall_clear_min -0.327 / -0.232; forward_inside_15 0 / 0; range_min 0.269 / 0.235; I_peak_A 14.6 |
| s13_walkat_rear_go | - | FAIL | FAIL | FAIL | wall_clear_min -0.227 / -0.0302; forward_inside_15 0 / 0; range_min 0.243 / 0.17; I_peak_A 9.66 |
| s14_charge_b | - | FAIL | FAIL | pass | wall_clear_min 0.0422 / 2.92; speed_max 1.74 / 0.00279; I_peak_A 14.5 |
| s14_charge_go | FAIL | FAIL | FAIL | FAIL | wall_clear_min 0.046 / 0.0913; speed_max 1.74 / 1.72; I_peak_A 9.66 |
| s15_frozen_cam_b | - | pass | pass | FAIL | hold_after 0.14 / -; t_stale 0.14 / 0.14; I_peak_A 14.5 |
| s15_frozen_cam_go | - | pass | pass | pass | hold_after 0.14 / 0.14; t_stale 0.14 / 0.14; I_peak_A 9.67 |
| s15_frozen_pipe_b | - | pass | pass | FAIL | hold_after 0.14 / -; t_stale 0.14 / 0.14; I_peak_A 14.5 |
| s15_frozen_pipe_go | - | pass | pass | pass | hold_after 0.14 / 0.14; t_stale 0.14 / 0.14; I_peak_A 9.67 |
| s16_powercut_b | - | FAIL | FAIL | FAIL | hold_after 0.12 / -; hold_s 2.3 / -; touchdown_speed 0.0478 / -; I_peak_A 14.5 |
| s16_powercut_go | - | FAIL | FAIL | FAIL | hold_after 0.12 / 0.12; hold_s 2.3 / 2.3; touchdown_speed 0.338 / -0.00257; I_peak_A 9.66 |
| s17_range_12cm_b | - | pass | pass | pass | rise 0.00854 / -0.5; left_follow_after 1.34 / 0; I_peak_A 14.5 |
| s17_range_12cm_go | - | pass | pass | pass | rise 0.0121 / 0.0179; left_follow_after 1.34 / 1.34; I_peak_A 9.64 |
| s17_range_3cm_b | - | pass | pass | pass | rise 0.0115 / -0.5; left_follow_after 1.34 / 0; I_peak_A 14.5 |
| s17_range_3cm_go | - | pass | pass | pass | rise 0.0158 / 0.0219; left_follow_after 1.34 / 1.34; I_peak_A 9.64 |
| s17_range_frozen_b | - | pass | pass | pass | rise 0.0556 / -0.5; left_follow_after 0.44 / 0; I_peak_A 14.5 |
| s17_range_frozen_go | - | pass | pass | pass | rise 0.0766 / 0.0888; left_follow_after 0.44 / 0.44; I_peak_A 9.64 |
| s18_front_dead_b | - | pass | pass | pass | v_forward_max 0.275 / -1.14e-219; travel 3.56 / 0; I_peak_A 14.5 |
| s18_front_dead_go | - | pass | pass | pass | v_forward_max 0.274 / 0.274; travel 3.57 / 3.55; I_peak_A 9.67 |
| s19_trim_draft_b | - | pass | pass | pass | ve_trim_end 0.00416 / 1.36e-122; ve_draft 0.0137 / 0.000761; I_peak_A 14.5 |
| s19_trim_draft_go | - | pass | pass | pass | ve_trim_end 0.00492 / 0.00546; ve_draft 0.0137 / 0.0145; I_peak_A 9.78 |
| s20_crouch_b | - | pass | pass | pass | range_min 2.65 / 2.99; pitch_max_during 0.0851 / 2.29e-128; I_peak_A 14.5 |
| s20_crouch_go | - | pass | pass | pass | range_min 2.64 / 2.7; pitch_max_during 0.133 / 0.125; I_peak_A 9.78 |
| s21_bright_room | - | pass | pass | pass | interlock_reason 20.0 / 20.0; max_h -6.09e-05 / -5.93e-05; I_peak_A 0.788 |

## 4 Yaw and the flow lens lever arm (s22)

The 3901-L0X lens is 34.35 mm ahead of the CG (calc); the firmware subtracts the roll and pitch rates from the flow and
nothing else, so a yaw rate r reads as r x 34.35 mm sideways at the lens: 0.060 m/s at 100 deg/s, 0.120 m/s at 200
deg/s (calc). `blocks/flow_geom.m` now carries v_lens = v_cg + w x r_lens. Cases, curve go, 0.5 m, 4 s of yaw from 14 s:

- cmd: FOLLOW with a lock, the source asks for the yaw rate; the companion clamps it.
- fol: FOLLOW with a lock (the EC-02 a sideways law on flow), the yaw rate put on the yaw stick Betaflight uses, after the
  companion: a yaw the companion did not command (a yaw upset, or a clamp raised later).
- hold: HOLD on flow (MIS-03) from 12 s, the same yaw from 14 s; landing at 22 s.
- noarm: the same with the lens at the CG, to isolate the lever arm.

Drift criterion set for these cases: CG under 0.10 m from the yaw start to 4 s after it.

| Case | Yaw flown (deg/s) | Companion flow v_y (m/s) | Roll command peak (deg) | CG drift, max to 4 s after (m) | Same, lens at CG (m) | Result |
|---|---|---|---|---|---|---|
| cmd 0 | 0.0 | -0.001 | 0.30 | 0.031 | | pass |
| cmd 100 | 46.0 | 0.007 | 0.35 | 0.062 | | pass |
| cmd 200 | 46.0 | 0.007 | 0.35 | 0.062 | | pass |
| fol 100 | 100.0 | 0.030 | 0.65 | 0.062 | 0.015 | pass |
| fol 200 | 200.0 | 0.119 | 2.10 | 0.218 (0.291 at 6 s) | 0.021 | FAIL |
| hold 0 | 0.0 | -0.001 | 0.30 | 0.013 | | pass |
| hold 100 | 100.0 | 0.017 | 0.70 | 0.101 (0.113 at 6 s) | 0.004 | FAIL by 0.001 m |
| hold 200 | 200.0 | 0.094 | 2.65 | 0.374 (0.424 at 6 s) | 0.010 | FAIL |
| circle, real follow law, person at 3 m and 2.2 m/s | 41.7 | -0.014 | 0.80 | 0.343 | 0.329 | FAIL both; lever arm +0.014 |

All values (sim) except the case settings. Figures: `figures/slx_final_s22_hold_200`, `slx_final_s22_fol_200`,
`slx_final_s22_drift` (PNG and PDF).

Findings:

1. The phantom velocity is as calculated: 0.119 m/s read at 200 deg/s in FOLLOW against 0.120 m/s (calc).
2. HOLD stores it. The position terms integrate flow velocity in body axes (`companion.cpp` px_, py_). During the yaw
   the lean turns with the body and the CG stays within 0.053 m; the integral meanwhile collects the phantom
   displacement, and when the yaw stops HOLD flies it back as a real error: 0.374 m by 4 s after, 0.424 m by 6 s
   (200 deg/s). With the lens at the CG the same yaw drifts 0.010 m.
3. FOLLOW stores it in the sideways integral (follow_vy_ki 2 deg per m, clamp 3 deg, spec): 0.218 m by 4 s after,
   0.291 m by 6 s and still sliding.
4. Limits. The 46 deg/s yaw command clamp (spec) is the one limit that acts: asked for 100 or 200 deg/s, the aircraft
   yaws 46.0 deg/s and drifts 0.062 m against 0.031 m at 0 deg/s. The real follow law circling a person at 42 deg/s
   adds 0.014 m from the lever arm. Nothing catches an uncommanded yaw: lean stays under hold_max_deg 8 deg (2.65 deg
   peak, margin 5.35 deg) and max_cmd_angle 12 deg (2.10 deg), flow stays valid (quality and height checks do not see
   it), no mode change, no shield bit.
5. Exposure. In the follow envelope the error is 0.028 m/s at the clamp (calc) and costs centimetres. At 100 deg/s and
   over (a yaw upset, a prop or motor fault, or a clamp raised later) HOLD, the mode used after a lost person, drifts
   0.10 to 0.37 m within 8 s of the yaw start on a 10 s hold.

Firmware proposal (not edited):

- (a) Lever-arm term in `FlowVelocity::update` (`estimator.h`, `estimator.cpp`): pass the yaw gyro in as well, add
  `lens_x_m = 0.0344f, lens_y_m = 0.0007f, lens_z_m = 0.0106f` (lens from the CG, body forward, right, down; calc) to
  its Config, and remove w x r_lens from the lens velocity:
  vx_cg = vx_lens - (q_up x lens_z - r x lens_y), vy_cg = vy_lens - (r x lens_x - p x lens_z),
  with p = gyro_roll, q_up = -gyro_pitch (the firmware's pitch is + nose down), r = gyro_yaw (+ nose right), rad/s.
  The yaw term carries 0.12 m/s at 200 deg/s; the pitch and roll terms 0.01 m/s per rad/s (calc).
- (b) Integrate the HOLD position in a heading-fixed frame (rotate the flow velocity by Betaflight's heading from
  MSP_ATTITUDE before px_, py_, and rotate the lean back). Any residual body-fixed error then traces a bounded circle
  of about 34 mm radius (calc) instead of a stored offset flown after the yaw.
- Bench gate for (a): props off, the aircraft turned by hand at about 90 deg/s about a vertical axis through the CG over
  a textured floor at 0.3 m: vy within +/- 0.02 m/s with the correction; a wrong yaw sign doubles it to about 0.11 m/s
  (calc), which settles the sign of Betaflight's yaw gyro that `estimator.h` says is unchecked.

## 5 Crouch onset at the standoff (s23)

The real follow law, the person standing at the 3 m standoff (2.81 m from the CG at onset, sim) crouches: the box top
falls from 1.75 to 0.90 m over 0 (a step, as s20), 0.3, 0.6 or 1.0 s (est span of a real crouch), stays down 6 s and
rises again; the feet stay. Curve go. Times from crouch onset.

| Crouch | Forward command before any hold (deg) | Feet hold (s) | Posture rule (s) | Forward command peak (deg, at s) | Aircraft pitch peak (deg) | Closing (m) | Closest (m) |
|---|---|---|---|---|---|---|---|
| step | 0 | 0.024 | 0.024 | 0 | 0.06 | 0.041 | 2.770 |
| 0.3 s | 0.75 | 0.090 | 0.189 | 0.75 at 0.056 | 0.08 | 0.039 | 2.772 |
| 0.6 s | 3.83 | 0.155 | 0.354 | 7.26 at 0.320 | 1.87 | 0.088 | 2.723 |
| 1.0 s | 3.16 | 0.189 | 0.552 | 7.26 at 0.354 | 2.33 | 0.143 | 2.668 |

All values (sim). Criterion (SAF-R04, as s20): never inside 2.0 m: met with 0.67 to 0.77 m of margin (sim). Figures:
`figures/slx_final_s23_crouch_onset`, `slx_final_s23_range`.

Findings:

1. The feet hold starts 0.09 to 0.19 s into a 0.3 to 1.0 s crouch (sim), earlier than the 0.24 s quoted in
   `vision/pursuit/config.py`. Before it, the box shrinking reads as walking away and up to 3.83 deg of forward command
   goes out (sim).
2. The hold does not last. The ground-plane range (the box bottom, 1.5 px noise, est) moves 0.2 to 0.4 m between
   frames (sim); the median of its last three frames rises past 0.35 of the box's rise (the feet-confirm end rule in
   `rangefuse.FeetCheck`), the hold releases after 0.10 to 0.13 s, and the pitch slews up at 3.63 deg a frame to
   7.26 deg for two frames before the posture rule takes over.
3. The posture rule waits on the range source. At 2.7 to 2.8 m the front sensor does not return the dark-clothed person
   (17 %: about 2.5 m of range at the modelled ambient, est), the fusion uses the camera standing in for the ToF, and the
   posture ratio then compares the box range with itself; the rule trips only when the source falls to the ground
   plane, 0.19 to 0.55 s in (sim).
4. The 12 deg clamp and the 110 deg/s pitch slew bound the excursion to 2.3 deg of attitude and 0.14 m of closing here.
   Proposals for `vision/pursuit` (not edited): keep the feet hold for its full max_hold_s unless the ground range has
   risen for 2 or more consecutive frames; and take the ground-plane range, not the camera stand-in, as the posture
   reference whenever the ToF has no zone under the box.

## 6 Battery on the two packs

- s07 as written starts at the charge that gives 3.34 V loaded at hover. On the packs (13.5 mOhm cell and path, est and
  calc) that is 3.47 V at rest (sim), under the companion's 3.60 V take-off minimum (spec, `takeoff_min_vbat_v`): no
  take-off, both curves. On the P30B (higher resistance) the same start was 3.66 V at rest (sim).
- s07_battery_tomin (new, starts at 3.62 V at rest when s07's start is lower): take-off at 3.618 V (sim); first 3.30 V
  crossing 120.8 s, cap 128.1 s, landing flag 183.6 s, touchdown 183.9 s (go, sim, est cell). Cap 7.3 s and landing
  4.5 s after the first crossings (criterion 2 +/- 0.25 s): the reported cell dithers about each threshold and the 2 s
  timer restarts. Height 0.44 m off on go with the throttle at its 0.85 limit; 0.20 m on b (sim). FAIL, as frame B.
  Figure `figures/slx_final_s07_battery`.
- About 122 s of hover from the take-off minimum to the throttle cap and 178 s to the landing (sim, est cell), against
  "about 4 min of hover left" in PWR-06 (spec). The cell curve is the P30B shape on the packs' charge; the endurance
  study decides.
- The companion's backstop `mah_land = 2450` mAh (spec, 84 % of the P30B) is more than the two packs hold (2100 mAh rated,
  1850 mAh at a 4.20 V charge, est): it can never act.

## 7 Not modelled

- CG offset moment: 0.80 mN m roll, 0.53 mN m pitch (CFD) trimmed by Betaflight's I term (1.6 % and 1.0 % of disk thrust,
  CFD); the rate loops are lags, so a take-off lean before the I term builds is not in this model.
- Lens height change with attitude (34 mm x sin of the tilt: under 5 mm at 8 deg, calc), camera height change with
  pitch, the r4 tray mass (+0.12 g, calc) and the Pololu module mass (-0.38 g, calc).
- GNB discharge data (none published), the TP4056 charge end voltage spread, and pack-to-pack imbalance (one-pack flight
  is prohibited in rev A).
- Forward-flight aerodynamics (CFD running), FE of the frame, ground effect on the Quatrefoil body.
- Betaflight's real PID loops at the new inertia; the SIL's rate loops are first-order lags of 30 and 50 ms (est).

## 8 Open problems

1. Hand-over keep-out landing (section 3.2): 1 take-off in 8 on curve b (sim). Proposal for `companion.cpp` and
   `tof.cpp` (not edited): for the first 0.5 s after the height filter is seeded (its settling time, `control.md`
   section 4) widen the floor tolerance by 3 sqrt(P00), or do not start a hold-and-land on zones that sit within the
   floor band of a height 0.10 m lower. Repeat the 8-seed take-off on both curves.
2. Lens lever arm (section 4): proposals (a) and (b) and the yaw-sign bench gate.
3. Crouch onset (section 5): the feet hold released by ground-range noise after 0.10 to 0.13 s; the posture rule blind
   while the camera stands in for the ToF at the standoff.
4. Battery (section 6): `mah_land` beyond the packs' capacity; s07's start below the take-off minimum (the scenario
   needs its start redefined); the low-cell throttle limit on go; hover time from the take-off minimum to the cap
   about 122 s (sim, est cell).
5. Criteria behind the firmware: s04 and s16 (frame-age HOLD), s12_fast (person in the path), s13_walkat_rear (rear
   sensor not ordered) fail on their own definitions in both builds.
6. s14_charge_go: 0.091 m from the wall against 0.35 m, both builds; the shield cannot stop a 1.7 m/s charge inside the
   sensor's guaranteed range.
7. MIS-01 (s11): 53 % inside 3.0 +/- 0.5 m against 90 %, both builds.
8. Hover thrust rests on a CFD section marked superseded (29 Nov); rerun with the rotorDisk hover thrust when
   `sim/aero_campaign/rotor_model/RESULTS.md` carries one (`T_disk_hover` in `pursuit_params.m`).
9. Inertia: Jxx 7.58e-5 and Jyy 1.571e-4 kg m^2 (calc) against 1.037e-4 and 1.049e-4 in `docs/record/notes/pid_tuning.md`
   for frame B with two GNB packs: roll 27 % lower, pitch 50 % higher (calc), while the first-hover PIDs are near equal
   on the two axes (roll 27/30/42, pitch 28/30/43, spec). The SIL cannot judge this (rate loops as lags); the PID study
   should be rerun on the Quatrefoil numbers.

## 9 Files and rerun

| File | Holds |
|---|---|
| `pursuit_params.m` | every plant number with its source; `build` final or frameB; environment PURSUIT_BUILD, PURSUIT_SEED |
| `build_sil_model.m`, `blocks/*.m`, `maixcam_sim.py`, `maixcam_reset.m` | the model and its sensor geometry |
| `lib/sil_cases.m` | the scenarios: s01 to s21, s07_battery_tomin, s22, s23; PURSUIT_SIL_OUT, PURSUIT_SIL_TS |
| `lib/qf_mass_props.m`, `out/qf_mass_props.json` | the inertia calculation |
| `lib/sil_summary.py` | the comparison table (reads results only) |
| `plot_final_build.m`, `figures/slx_final_*` | the figures, from the 50 Hz logs in `out/sil/ts` |
| `out/sil`, `out/sil_before_fixes`, `out/sil_frameB`, `out/sil_frameB_lib1123`, `out/sil_seed2`, `out/sil_prev_20261122` | run B after the section 10 fixes, run B before them, runs A and C, B on seed 2 (before the fixes), the 22 Nov record |

Rerun: `matlab -batch "build_sil_model(pursuit_params()); sil_cases()"` in `sim/simulink` (one computational thread per
process; `sil_cases(ids, k, n)` splits a set over processes), then `plot_final_build` and
`python3 lib/sil_summary.py`.

## 10 Firmware fixes of 29 Nov and the rerun

Four faults from sections 3 to 6, fixed in `firmware/src/companion` (owner's approval, 29 Nov). Host tests (`pio test
-e native`, counts from `make counts`): all pass before and after; five new tests, and `test_mah_backstop_lands` and
`test_shield_backs_away_with_the_rear_clear_and_lands_without_it` rewritten for the new behaviour. With each fix
switched off in a scratch copy, each of those seven tests fails. Companion image
builds (`pio run -e companion`). `libfcsil.dylib` rebuilt (md5 cdd279fe45de2f3dc4c5352a877b15d9).

| Fix | Root cause | Change | Test |
|---|---|---|---|
| 1 mAh backstop | `mah_land` 2450 mAh was 84 % of the P30B's 2900 mAh minimum, more than the two packs hold | 1764 mAh: PWR-08 (84 %) of 2 x 1050 mAh rated (est; no minimum capacity published, `hardware/carrier/SURVEY.md` section 3) | `test_mah_backstop_lands` |
| 2 Hand-over keep-out landing | the floor test took the companion's height as exact; at the hand-over that height came from the first range samples (+0.059 m, sim), and in the row under the horizon at 0.1 m that moves the floor by 60 % (calc) | the floor's nearest point is taken at the low end of the height filter's own sigma beyond its settled 1.7 cm (3 sigma); the sensor's height includes its 38.8 mm and 10.2 mm offsets from the lens at the attitude (calc); the committed keep-out landing needs two front frames in a row inside 1.2 m, the hold and the no-forward rule still act on the first | `test_the_floor_on_a_freshly_seeded_height_is_not_an_obstacle`, `test_the_sensor_ahead_of_the_lens_is_lower_under_a_nose_down_lean`, `test_keep_out_landing_needs_two_front_frames` |
| 3 Lens lever arm | flow velocity was the lens's, 34.35 mm ahead of the CG | `FlowVelocity::update` subtracts w x r_lens with the three gyro rates (lens 34.4 ahead, 0.7 right, 10.6 mm below the CG, calc); yaw sign + nose right (spec), bench check in `estimator.h` | `test_flow_yaw_at_the_lens_is_not_velocity` |
| 4 s14 wall charge | the v_max(d) law assumes 2.0 m/s^2 of braking, but the governor was proportional only (10 deg per m/s): it called for 2 m/s^2 only once the speed ran about 1.1 m/s over v_max (calc), so the speed overran the curve all the way in | toward a measured return the governor feeds forward the curve's deceleration a v / (v_max + a T) (calc); none toward a no-return counted at the guaranteed range | `test_braking_toward_a_measured_return_follows_the_vmax_curve` |

Rerun, same cases, same seed 1 (sim):

| Set | Before | After |
|---|---|---|
| Existing 77 cases | 43 pass, 34 fail | 61 pass, 16 fail (frame B run A: 59, 18) |
| Changes | | 18 FAIL to pass: the 17 curve-b cases of section 3.2 and s14_charge_go; no pass to FAIL |
| s14_charge_go, wall clearance (criterion 0.35 m) | 0.091 m, 1.72 m/s peak | 0.378 m, 1.53 m/s peak: margin 0.028 m |
| s14_charge_b (now flies) | on the floor | 0.380 m |
| s01_gate3_b | keep-out landing at 5.42 s | holds 0.5 m within 0.089 m |
| Take-off hand-over, 8 noise seeds, curve b / go | 1 / 0 of 8 land | 0 / 0 of 8 land (height error at hand-over up to +0.059 m) |
| s13_walkat_norear_go, landing (range under 1.2 m at 23.60 s) | 23.46 s | 23.48 s, 1.467 m from the wall |

Yaw cases after fix 3 (sim), CG drift from the yaw start to 4 s after:

| Case | Before | After |
|---|---|---|
| hold 100 deg/s | 0.101 m (FAIL) | 0.006 m |
| hold 200 deg/s | 0.374 m (FAIL) | 0.008 m |
| fol 100 deg/s | 0.062 m | 0.024 m |
| fol 200 deg/s | 0.218 m (FAIL) | 0.016 m |
| cmd 100 and 200 (flown at the 46 deg/s clamp) | 0.062 m | 0.019 m |
| flow v_y read at 200 deg/s, FOLLOW | 0.119 m/s | 0.002 m/s |

Figures after the fixes carry `_fixed` in their names (`figures/slx_final_*_fixed`, PNG and PDF); in them the dashed
"lens at CG" trace is the plant with its lens at the CG and the firmware's correction still applied. The `_noarm` runs
(plant lens at the CG) now fail by design: the firmware corrects a lever arm that plant does not
have, and drifts 0.32 to 0.34 m at 200 deg/s. This is also the size of the error a wrong yaw-gyro sign would give, which
is why the bench check stays. s22_circle drift is unchanged, 0.33 to 0.36 m (sim): it is the follow law moving the
aircraft, not the lens.

Still failing after the fixes (existing set, 16), reasons as in section 3.3: s04 and s16 (6; criterion predates the
frame-age HOLD), s07 (2; start under the 3.60 V take-off minimum), s11 (4; MIS-01, the P law against drag), s12_fast (2;
the stimulus flies at the person and the keep-out lands it), s13_walkat_rear (2; optional rear sensor backs into the
wall). New cases still failing: s07_battery_tomin (2; cap and landing timers restart on a dithering cell, throttle
limit on go), s22_circle (2), the three `_noarm` controls. s23 is unchanged by the fixes (the feet hold and posture
timings are the vision side's).

Not changed, with a P30B or one-cell origin: `takeoff_min_vbat_v` 3.60 V ("about 4 min of hover left", PWR-06, set on
the P30B curve; on the est GNB curve it leaves about 122 s to the cap, section 6) needs a GNB discharge curve to re-set;
`vbat_cap_v` and `vbat_land_v` stay by decision until the bench regulator-stop test; `vbat_max_plausible_v` 4.4 V
already covers LiHV (4.35 V full); `AltitudeHold`'s 3.70 V compensation reference is a nominal cell voltage, not P30B
data.

