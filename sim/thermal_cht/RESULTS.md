# PURSUIT-1 canopy CHT: interim results, 30 Nov 2026

Prediction only. Nothing of this build is bought, printed, powered or measured. INTERIM: the ESC, conductivity and
radiation sensitivities are set up and have not run. No limit below is cleared: see sections 3 and 4.
Tags: (spec), (calc), (sim), (est). C = deg C.

## 1. Runs

OpenFOAM v2606, chtMultiRegionSimpleFoam, 12 regions, 2 ranks each. Air boundary data: hover CFD
`sim/aero_campaign/quatrefoil_r3_gm_hover_trim`, time 673, 1,985,245 cells, 37,500 rpm, 1.2893 N (sim), velocities
scaled by 0.9883 to 1.2592 N (calc). trim2 (37,060 rpm) has since stopped converged at 1.2687 N +/-0.24 % (sim), 0.75 %
over target; not used here. Its duct films are 62.9, 56.7, 62.5, 54.0 W/(m2 K) (sim); the model holds 60.
Heat 6.804 W, radiation off, boards isotropic at the in-plane value.

| Run | Box | Room | Iterations | State |
|---|---|---|---|---|
| `runs/B0_T25` | base | 25 C | 1000 | ended at cap; closest to settled |
| `runs/B1_T25` | faces +20 mm | 25 C | 800 | ended at cap; not settled |
| `runs/B1_T30` | faces +20 mm | 30 C | 532 | stopped by the 240 iteration rule; fails the 100 iteration rule |
| `mesh_b2` | faces +40 mm | 25 C | 0 | no run, section 5 |

## 2. Peaks, mean of the last 240 iterations (sim), and margins

Solids carry no thermal inertia in this solver, so a peak follows the wandering air. The means are over iterations, not
over time. Spread is max minus min in the window. The peak of a region is its largest cell value.

| Zone | Limit | B0 25 C | B1 25 C | B1 30 C | Margin B0 25 | Margin B1 25 | Margin B1 30 |
|---|---|---|---|---|---|---|---|
| Matrix FC/ESC board | 80 / 85 | 74.8 (spread 1.8) | 73.0 (5.9) | 75.0 (5.4) | +5.2 / +10.2 | +7.0 / +12.0 | +5.0 / +10.0 |
| MaixCAM SoC | 70 | 47.1 | 45.9 | 50.6 | +22.9 | +24.1 | +19.4 |
| MaixCAM board | 70 | 46.6 | 45.3 | 50.1 | +23.4 | +24.7 | +19.9 |
| Carrier board and copper | 105 | 48.5 | 46.7 | 50.2 | +56.5 | +58.3 | +54.8 |
| Battery leads, header pins | 105 | 62.7 | 60.1 | 62.8 | +42.3 | +44.9 | +42.2 |
| Packs | 60 | 28.2 | 27.8 | 33.1 | +31.8 | +32.2 | +26.9 |
| Printed body (PLA) | 54 | 43.2 (spread 4.4) | 42.0 (5.3) | 46.4 (3.9) | +10.8 | +12.0 | +7.6 |
| XIAO | 65 | 32.0 | 31.7 | 36.7 | +33.0 | +33.3 | +28.3 |
| Camera | 60 (est) | 34.1 | 33.6 | 38.7 | +25.9 | +26.4 | +21.3 |
| Range and flow modules | 85 | 37.0 | 36.7 | 41.7 | +48.0 | +48.3 | +43.3 |

Hottest single value after iteration 500 (B0, B1 25 C), 270 (B1 30 C): Matrix 78.5, 76.0, 77.1 C; PLA 46.2, 45.6, 49.2 C.

Matrix stages, means over those same longer windows (500 on for 25 C, 270 on for 30 C), esc1 / 2 / 3 / 4, C:
B0 25 C 74.8 / 70.5 / 67.8 / 72.7; B1 25 C 72.7 / 68.4 / 65.5 / 69.9; B1 30 C 75.2 / 71.0 / 68.3 / 72.4. The FC area
(core zone) covers the board, so its peak equals the hottest stage. No die is modelled: board to junction is extra.

Carrier parts, same longer windows, B0 25 C / B1 25 C / B1 30 C: battery path 48.0 / 46.3 / 49.9, C2 41.4 / 40.1 / 44.0,
F2 39.7 / 38.3 / 42.5 C.

Limits and where they come from
- Matrix 80 C: BetaFPV, -10 to 80 C on the Matrix 1S 5IN1 and Air 4IN1 pages, read as search extracts; the Matrix
  4IN1 page gives none. The 85 C asked for is the STM32G473 ambient rating (heat.md), not a BetaFPV board limit. Both are
  shown. The STM32 105 C junction limit was not checked and the model has no die.
- SoC, MaixCAM 70 C: SG2002 0 to 70 C, milkv.io/chips/sg2002; ambient or junction not stated; data sheet not opened.
- PLA 54 C: Bambu PLA Basic HDT at 1.8 MPa as heat.md quotes it (57 C at 0.45 MPa); not confirmed by search. The 55 C in
  the brief was not found. Packs 60 C: thermal.md, from the P30B; GNB publishes none. XIAO 65 C: ESP32-S3R8 ambient
  (search extract). Sensors 85 C: VL53L5CX -30 to 85 C (search extract); 3901-L0X rating not found.
- Carrier 105 C: APXF capacitor rating. Camera 60 C: no GC4653 rating found (est).

## 3. Converged and not

Asked: peaks drift under 0.5 K over the last 100 iterations (here: mean of the last 50 minus the 50 before).

| Run | Matrix | Leads | Carrier | SoC | PLA | Packs | Asked level |
|---|---|---|---|---|---|---|---|
| B0_T25 | -0.57 | +0.22 | +0.14 | +0.13 | -0.23 | +0.10 | Matrix just misses, rest pass |
| B1_T25 | -2.17 | -1.66 | -1.17 | -0.53 | +0.39 | +0.14 | fails on four |
| B1_T30 | -2.73 | -2.37 | -1.17 | +0.25 | -0.37 | -0.24 | fails on three |

- B0: Matrix inside 73.9 to 75.5 C over the last 100; block means (100 iterations, from 500) 74.9 +/-0.61 SE; worst
  drift of any region between the halves of the last 240 is 1.45 K (carrier).
- B1 25 C: Matrix 70 to 76 C from iteration 500, no flat stretch. The 3 block SE of 0.14 K understates it.
- B1 30 C: the stop rule (halves of a 240 iteration window within 0.5 K) was met at 530 with 0.39 K worst, but the
  Matrix moves 71.7 to 77.1 C in the last 100. Matrix 30 C minus 25 C is +2.0 K; about +5 K is expected (calc); SoC +4.7,
  packs +5.3, XIAO +5.0, camera +5.1 are as expected. So the Matrix figures carry about +/-3 K of flow wander (est).
- Energy, means of the last 240: B0 overall -0.57 %, B1 25 C +0.15 %, B1 30 C -0.23 % of 6.804 W; single iterates swing
  to +/-5 %.

Uncertainty band, Matrix, 25 C (est, not a confidence interval): about 70 to 79 C (sim extremes of both boxes), before
the ESC loss (2.4 to 6.1 W for the Matrix against 3.49 W used, README section 9), in-plane copper, through-board lead
resistance and radiation. Linear scaling of the B1 rise, 48 K at 3.49 W, gives about 33 to 84 K over 2.4 to 6.1 W
(calc, not run): 58 to 109 C at 25 C. The 80 and 85 C lines are inside that band. ESC loss decides it.

## 4. Loads and assumptions

| Item | W | Tag |
|---|---|---|
| Matrix stages, 4 x 0.616: FET 0.476 (FET resistance not published) + plug contacts 0.140 | 2.464 | (calc on est) |
| Matrix core: FC and receiver 0.55 + 5 V regulator loss at 88 % + copper | 1.027 | (est) |
| Carrier: capacitors 0.348 (calc), fuses 0.071 (calc), D1 0.036 (calc on est current), path 0.130 (0.12 calc + 0.01 est) | 0.585 | mixed |
| XIAO | 0.239 | (est) |
| MaixCAM: SoC 1.10, board 0.30, camera 0.20, split of 1.6 W | 1.6 | (est) |
| Flow 0.20, range 0.31 | 0.51 | (spec) |
| Packs, 10 mOhm each (not published) | 0.378 | (est) |
| Total | 6.804 | |

(est): link pads as k 5 (calc on est), Matrix copper 70 % of 4 layers, contact layers, emissivities, PLA duct film 60 (sim).
Carrier k in plane 17.6 W/(m K) (calc, 733.6 and 855.1 mm2 of copper on 1445.4 mm2, 35 um, release e, copper results).
Boards are isotropic at the in-plane value: the orthotropic form diverges when the boards are coupled (`solids_bench/`),
converges for a board alone (`ortho_test/`); cause not proven. Under the battery leads this errs cold.

## 5. Box sensitivity and mesh_b2

B0 to B1 (25 C, last 240): Matrix -1.8, leads -2.6, carrier -1.8, SoC -1.2, MaixCAM -1.3, PLA -1.2 K; XIAO, camera, range
and packs -0.5 K or less. The 1 K rule is NOT met. The pair stands as a measured difference between two boxes
with the same flow set-up; it does not show box independence, and B1 is not settled, so part of it may be wander.
Outside the Matrix and leads the margins are large against it. Bigger box gave the cooler parts.

mesh_b2: snappyHexMesh finished (End, 217 illegal faces, B0 199, B1 202); the MPI launcher then reported rank 0 exiting
improperly after Finalise, so `tools/mesh.sh` stopped at "FAIL snappy" before reconstructParMesh. The mesh sits in
`mesh_b2/processor*`. It is a small fix: run reconstructParMesh and the rest of mesh.sh from there (est 10 min), then
a 600 iteration run (est 1 h on 2 ranks on a quiet machine, 2 h or more at today's load). Not restarted: battery and
a 4-rank simpleFoam are running. The same exit fault hit trim2, `fwd_V26_p03` and B1_T30 at the end of a run that had
already printed End; runs flagged FAIL rc=1 there may be complete.

## 6. Ventilation

Cap slots (last iterate, sampled planes, sim): 47.5 cm3/s down, into the body, through the two -y slots at about 1.9 m/s at
25 C, 47.9 at 30 C; the +y pockets carry about 0.5 and 0.4. Tray window planes give 1.34 and 1.33 L/s up, 0.29 and 0.45 L/s
down: these do NOT balance against the slots, the window planes take in air outside the floor openings, and they are not to
be used. If the slots alone carried the heat, 48.4 cm3/s x 1.18 kg/m3 x 1007 is 0.058 W/K, 118 K for 6.8 W (calc); the
floor openings and the duct cuts do the work, and how much is not resolved.

## 7. Not done, files that failed

Done since (section 8 and `runs/F_*`): ESC 2.4 and 6.1 W, in-plane k 10 and 30 (80.5 C at 10), carrier k 10 and 30, lead layer (74.1 C), radiation (66.3 C). Not done: B2 run, still air after landing. Both rooms are not at the asked 0.5 K level.
Failed: mesh_b2 (MPI exit, above); stop rule ends on short windows.
Solver data: 100 iteration writes, two kept (`purgeWrite 2`), processor folders kept; B0, B1 25 C and B1 30 C are
reconstructed (reconstructPar ended without error); continue with `tools/extend.sh <run> <endTime> 2`.

Figures (last iterate, not window means): `out/cht_B1_T25_section_x0.png`, `_y2.png`, `_z5.png`, the same for `B1_T30`.
Tables: `out/results_B1.md`; `tools/results.py`, `tools/blocks.py`, `tools/history.py`.

## 8. ESC loss on frozen air, 30 Nov (sim)

`tools/frozen_esc.sh`: air flow fixed at the B1 25 C field, iteration 800, only the Matrix power changed. Solid peaks,
settled within 0.04 K over 60 iterations; energy balance +0.2 to +0.5 %. The fixed field is one snapshot: its base peak is
71.2 C against 73.0 C for the B1 mean of the moving flow, so read these 2 K low. Buoyancy does not respond.

| Matrix power | Matrix peak | Margin to 80 C | Leads | Carrier | PLA |
|---|---|---|---|---|---|
| 2.4 W | 56.6 C | +23.4 | 48.7 C | 40.0 C | 40.3 C |
| 3.49 W (base) | 71.2 C | +8.8 | 58.6 C | 45.2 C | 41.9 C |
| 6.1 W | 106.2 C | -26.2 | 82.1 C | 57.8 C | 53.5 C (limit 54) |

13.4 K per W (calc). 80 C is reached at about 4.1 W on this field, 4.0 W with the 2 K allowance, at 25 C (calc).
The motor test gives the ESC loss: board input power less motor input power at hover current.

## 9. Longer hover runs, third box, landed in still air, 1 Dec (sim)

Simulation only; nothing built or measured. Replaces the "not done" of section 7 for B2 and still air, and the B1 and
box figures of sections 2, 3 and 5. Files: `runs/B1_T25`, `B1_T30`, `B2_T25`, `L_T25`, `Lt_*`. Logs to 532 and 800 kept.

### 9.1 Hover runs and the 0.5 K rule: NOT met as a settled state

Rule: mean of the last 50 iterations minus the 50 before under 0.5 K, every region, checked every 10 iterations. The
runs were taken to 1500 unless it held over 100 further iterations (`tools/stop_hold.py`), so one lucky window does not count.

| Run | Iterations | Checks that pass (from 600) | First pass, Matrix mean of its last 100 | Drift at 1500, worst |
|---|---|---|---|---|
| B1_T30 | 1500 | 1 of 91 | 650, 70.8 C | 2.71 K (leads), Matrix -2.60 |
| B1_T25 | 1500 | 3 of 91 | 900, 70.2 C | 2.07 K (leads), Matrix +1.28 |
| B2_T25 | 1500 | 5 of 91 | 970, 67.4 C | 1.21 K (leads), Matrix -0.79 |

The peaks wander with the air; more iterations do not end it. B0_T25 was not extended (1000). Means over iterations
501 to the end, block SE (100 iteration blocks), and highest single value (sim); margin is limit minus the mean:

| Zone | Limit | B0 25 C | B1 25 C | B2 25 C | B1 30 C | Margin B1 25 / B2 25 / B1 30 | Max B1 25 / B2 25 / B1 30 |
|---|---|---|---|---|---|---|---|
| Matrix | 80 | 74.9 +/-0.6 | 69.8 +/-1.0 | 66.9 +/-0.3 | 72.0 +/-0.5 | +10.2 / +13.1 / +8.0 | 76.0 / 70.2 / 77.0 |
| SoC | 70 | 47.0 | 45.4 | 48.5 +/-0.3 | 50.7 +/-0.3 | +24.6 / +21.5 / +19.3 | 47.1 / 50.2 / 53.9 |
| MaixCAM | 70 | 46.4 | 44.9 | 48.0 | 50.2 | +25.1 / +22.0 / +19.8 | 46.5 / 49.6 / 53.3 |
| Carrier | 105 | 48.4 | 45.2 | 44.5 | 49.2 | +59.8 / +60.5 / +55.8 | 47.8 / 45.7 / 51.8 |
| Leads, pins | 105 | 62.6 | 57.5 +/-0.8 | 56.4 | 60.7 +/-0.5 | +47.5 / +48.6 / +44.3 | 61.6 / 58.4 / 64.5 |
| PLA | 54 | 43.1 | 41.4 | 44.0 +/-0.4 | 46.4 +/-0.4 | +12.6 / +10.0 / +7.6 | 49.0 / 45.7 / 49.5 |
| Packs | 60 | 28.1 | 27.9 | 28.4 | 33.0 | +32.1 / +31.6 / +27.0 | 28.4 / 29.3 / 34.5 |
| XIAO | 65 | 32.4 | 31.5 | 32.2 | 36.5 | +33.5 / +32.8 / +28.5 | 32.4 / 33.3 / 38.4 |
| Camera | 60 (est) | 34.0 | 33.6 | 33.7 | 38.6 | +26.4 / +26.3 / +21.4 | 34.4 / 34.2 / 39.9 |
| Sensors | 85 | 36.7 | 36.6 | 36.6 | 41.6 | +48.4 / +48.4 / +43.4 | 37.3 / 37.2 / 42.6 |

Energy, same windows, overall: B0 -0.51, B1 25 C -0.13, B2 +0.15, B1 30 C -0.66 % of 6.804 W. B1 25 C Matrix falls
4.2 K between the halves of its window (72.2 to 800, 64.6 over the last 100): a slow wander its SE understates. 30 C
minus 25 C on B1: Matrix +2.2 K, SoC +5.3, PLA +5.0, packs +5.1; about +5 is expected (calc), so the Matrix carries 3 K
of wander or more. The ESC loss (sections 3, 8) still decides the Matrix margin.

### 9.2 Box independence: NO (1 K rule)

mesh_b2: snappyHexMesh had printed End; `tools/mesh_resume.sh` runs reconstructParMesh and the rest of `tools/mesh.sh`
(original untouched) in 84 s. Air 1,440,275 cells, all 12 regions Mesh OK (sim mesh); processor folders kept.

| 25 C, means as 9.1 | B0 to B1 | B1 to B2 |
|---|---|---|
| Matrix | -5.1 K | -2.9 K |
| Leads, pins | -5.1 | -1.1 |
| Carrier | -3.2 | -0.7 |
| SoC | -1.6 | +3.1 |
| PLA | -1.7 | +2.6 |
| Packs | -0.2 | +0.5 |
| XIAO, camera, sensors | -0.9 to -0.1 | 0.0 to +0.7 |

Matrix falls with every box (74.9, 69.8, 66.9 C) and the last step is 2.9 K; SoC and PLA reverse. Part is wander
(B1 above). No box is shown large enough. Use B0 for the Matrix and B2 for SoC and PLA as the warmer case. Every
hover margin in 9.1 except the Matrix is large against the box step; PLA at 30 C (+7.6 K, peak 49.5) is the next smallest.

### 9.3 Landed, still air, motors off, electronics on

Model: `tools/make_landed_case.py`, mesh `mesh_landed` (1,325,740 air cells, Mesh OK): floor at z -5 mm (5 mm foam
soles, BUILD.md section 4 step 10), adiabatic (foam mat, est); box sides and top open to the room, laminar, buoyant, no rotor
velocity. Rotor columns are adiabatic slip walls (columns open blew up in one cell at col4,
`runs/L_T25_a_colopen_failed`); duct cut faces 5 W/(m2 K) (est). Motors, their leads and their soak-back heat are out.
Loads, W: Matrix 1.009 (FC 0.55 + 5 V loss 0.326 + 4 ESC MCU at 0.033 (est, heat.md) + copper), MaixCAM and SoC and
camera 1.6, XIAO 0.239, sensors 0.51, carrier 0.048, packs 0.004; 3.41 W, 0.92 A at 3.7 V (calc; BUILD.md has about 1 A).
The MaixCAM keeps its hover power: no separate idle figure is in the repo.

Time to limit: chtMultiRegionFoam, 1 s steps, air velocity frozen at the 25 C steady landed solution (iteration 900), air
and solid energy solved; solids start from the hover B1 last iterates (25 C: iteration 800; 30 C: 1500, a warm snapshot:
SoC 53.9, PLA 49.0 C against means of 50.7 and 46.4, so the 30 C times err short). The 30 C case uses the 25 C landed flow with all room values set
to 30 C. The air starts at that steady field (hot), which
lifts the PLA peak by up to 4 K in the first 5 s (25 C: 40.4 to 42.2 C rad off, 44.4 C rad on).

| Limit | 25 C, rad off | 25 C, rad on | 30 C, rad off | 30 C, rad on |
|---|---|---|---|---|
| PLA 54 C (at the MaixCAM pocket) | 39 s | 46 s | 14 s | 17 s |
| SoC 70 C | 72 s | 93 s | 46 s | 59 s |
| MaixCAM board 70 C | 74 s | 96 s | 48 s | 61 s |
| SoC 80 C (DEPLOY_CORE step 8 gate) | 109 s | 156 s | 80 s | 113 s |
| PLA 60 C (Tg) | 58 s | 72 s | 32 s | 40 s |
| Matrix 80 C | 245 s | not in 300 s (68.0 C) | 169 s | not in 300 s (72.7 C) |
| XIAO 65 C | not in 600 s (60.7 C) | not in 300 s (44.2 C) | not in 300 s (53.5 C) | not in 300 s (49.1 C) |
| Sensors, packs, camera, carrier, leads | not in 600 s | not in 300 s | not in 300 s | not in 300 s |
| SoC, PLA at 300 s | 117.5, 111.4 C | 92.7, 87.0 C | 123.9, 117.8 C | 97.5, 91.8 C |

rad on = fvDOM, emissivities of inputs.py (est). Checks at 25 C, rad off, PLA / SoC: 0.5 s steps 38 / 71 s; air held
motionless (conduction only) 35 / 64 s. So the times are set by the 1.4 W on a board of a few J/K, not by the air model (calc).
Steady end, 25 C, rad off, iteration 900 (last 100 drift up to 1.3 K, XIAO): SoC 172, MaixCAM 172, PLA 166, Matrix 120,
leads and pins 112, carrier 102, sensors 90, XIAO 84, camera 75, packs 64 C. Over limit
by then: all but the carrier. Those levels are not predictions: no radiation,
no throttling or shutdown, PLA as a solid above its Tg. Closure: air side -1.6 %; balance.py's "duct" column uses the hover film
60, so its duct and overall numbers are wrong for L and Lt runs; at 5 W/(m2 K) walls plus duct is 3.29 W of 3.41.
Not done: steady landed state with radiation, the 30 C steady flow, a moving-air transient, powered-down MaixCAM, floor at room
temperature, the MaixCAM to PLA contact (0.05 mm air, est) varied, which sets the PLA figure.
Finding: after landing the first limit is the PLA at the MaixCAM, 39 to 46 s at 25 C and 14 to 17 s at 30 C, then the SoC
at 72 to 93 s and 46 to 59 s (sim on est inputs). It rests on the MaixCAM's 1.6 W (est) and the PLA contact (est):
measure the SoC temperature on the bench first.

### 9.4 Files

`tools/stop_hold.py`, `run_hold.sh`, `extend_hold.sh`, `mesh_resume.sh`, `make_mesh_landed.py`, `make_landed_case.py`,
`make_landed_rad.sh`, `run_transient.sh`. Figures (ParaView, last state, not means): `out/cht_B2_T25_it1500_section_*.png`,
`out/cht_B1_T30_it1500_section_*.png`, `out/cht_landed_T25_rad_t300_section_*.png`. Writes every 100 iterations; two kept.
