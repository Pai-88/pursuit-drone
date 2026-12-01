# rotorDisk in place of the coded rotor source: polars, direction test, validation (2026-11-29)

Scope: OpenFOAM v2606 stock `rotorDisk` fvOption added to `tools/gen3d.py` behind a spec key; XFOIL 6.99 section
polars; open-rotor static cases of the GWS 2.5x1 and GWS 3x2 against UIUC data; Gemfan 2015 rpm sweep. Every case
serial (one core, no MPI), outside `tools/gate.py`. Tags: (CFD) OpenFOAM output, (XFOIL), (UIUC meas), (calc)
arithmetic on stated inputs, (est) estimate.

## 0. Summary

- Stock rotorDisk, as shipped, puts lift along the axis and drag along the tangent with no inflow-angle rotation:
  it has no induced torque. With raw XFOIL Cl and Cd it reproduced the GWS 2.5x1 thrust (CT -0.7 %) and missed the
  power by -34 % (CFD against UIUC meas). Writing each station table as rotor-frame force coefficients (Cn, Ct)
  restores the blade-element forces with the solver unchanged; that is the model validated below.
- Direction: +rpm gives thrust along +axis and swirl with the rotation. -rpm with the same tables reverses the
  thrust (-0.168 N, air driven up through the disk). -rpm with the tables mirrored, (alpha, Cd, Cl) ->
  (-alpha, -Cd, Cl), is the exact mirror of the +rpm case (thrust and power within 0.005 %, swirl and torque
  reversed). `gen3d.py` mirrors by default for spin -1.
- Mesh (GWS 2.5x1, 14,993 rpm): halving the disk cell from R/32 (L4) to R/64 changes thrust +1.3 % (CFD), power
  +3.8 %; L4 is the validation mesh. Power does not converge with h (+3 to +4 % per halving).
- Validation on L4 (CFD against UIUC meas): GWS 2.5x1 CT -2.7 to -7.5 %, CP +27 to +40 %; GWS 3x2 CT -26 to -31 %,
  CP +4 to +9 %. CFD FM 0.31 to 0.35 against 0.45 to 0.60 measured. The section polar (2D NACA 4405 from XFOIL at
  Re 10^4) is the leading error; Ncrit 5 changes thrust 2 % and power under 1 %.
- Gemfan 2015 (estimated geometry): 0.298 N at 33,750 rpm, 6.36 W shaft power, CT 0.118, CP 0.088, FM 0.37 (CFD).
  Carried through the validation errors: 28,100 to 33,300 rpm and 3.9 to 5.2 W (est).
- rotorDisk needs U under-relaxation 0.3 (0.2 for the Gemfan): at 0.7 the explicit force coupling locks into a
  period-2 oscillation whose mean is 24 % below the converged thrust.


## 1. gen3d.py interface

A spec without the new keys generates byte for byte as before: all 16 specs in `specs/` were generated with the old
and the new `gen3d.py` into a scratch folder and compared, every file identical (case.json differs only in the case
path). The snappyHexMesh and meshQualityControls code is untouched.

| Key | Values | Effect |
|---|---|---|
| `rotor_model` | `"coded"` (default) or `"rotorDisk"` | `"rotorDisk"`: stock rotorDisk on each rotor's existing topoSet zone `<name>_disk`; rotor `thrust` and `loading` unused |
| `rotordisk.blade` | blade JSON (`tools/xfoil_polars.py`) | stations: r (m), twist (deg), chord (m), Re, polar file |
| `rotordisk.rpm` | rev/min, magnitude | per-rotor `rpm` overrides; sign from `spin` (+1 anticlockwise seen from +axis, -1 clockwise) |
| `rotordisk.frame` | `"inflow"` (default) or `"blade"` | `"inflow"`: tables written as Cn, Ct (section 2); `"blade"`: raw Cl, Cd (rotorDisk as shipped) |
| `rotordisk.tip_B` | B (default 1) | lift zero beyond B R (Prandtl B factor); `"inflow"`: in the tables, tipEffect 1; `"blade"`: rotorDisk tipEffect |
| `rotordisk.cw` | `"mirror"` (default) or `"stock"` | clockwise rotors: tables mirrored (alpha, Cd, Cl) -> (-alpha, -Cd, Cl) (section 4) |
| `rotordisk.rhoRef` | default 1.2 | rotorDisk rhoRef |
| `relax_U` | default 0.7 | momentum under-relaxation; 0.3 needed with rotorDisk (section 5) |
| per-rotor `blade` | blade JSON | different blades per rotor |

Outputs per rotor `<name>` (stock function objects in controlDict, executed at write times):
`readFields` loads `<name>:rotorForce` (rotorDisk writes it unregistered), `exprField` builds rotorT (rho F . axis),
rotorQ (rho ((x - c) x F) . axis) and rotorP (-omega rotorQ), `volFieldValue` volIntegrate over `<name>_disk`
writes `postProcessing/loads_<name>/0/volFieldValue.dat` (thrust N, torque N m, shaft power W), a second
`volFieldValue` writes the mean swirl velocity in `<name>_dn` (`postProcessing/swirl_<name>`), and
`removeRegisteredObject` drops the force field so the next write is re-read. The position is taken through a
registered `exprField` (`rotorPos`) because the expression parser rejects pos() (metres) minus a dimensionless
vector. Thrust from the function object equals rotorDisk's logged "Effective lift" to 1e-9 N in every run.

Files (all under `rotor_model/`): `tools/xfoil_polars.py` (XFOIL driver), `tools/props.py` (UIUC and Gemfan
geometry), `tools/make_specs.py` (open-rotor specs), `tools/run_case.sh` (serial mesh and solve),
`tools/queue_gen.sh`, `tools/queue2.sh`, `tools/continue_cases.sh` (serial queues), `tools/collect.py` and
`tools/summary.py` (read OpenFOAM output), `tools/swirl_dict.txt`
(postProcess swirl above and below the disk), `tools/pv_charts.py` and `tools/pv_field.py` (pvbatch figures),
`polars/`, `blades/`, `specs/`, `cases/` (about 1.2 GB of case data), `figs/`, `summary.json`.

## 2. What stock rotorDisk computes (source read: src/fvOptions/sources/derived/rotorDiskSource, v2606)

Per loaded cell, with the cell-centre velocity (inletFlowType local), W^2 = (Omega r - u_t)^2 + u_a^2 and
f = 0.5 W^2 c B A_cell / (2 pi r), the force on the rotor in the local cylindrical frame is (0, -f Cd, f Cl), and
`eqn -= force` gives the fluid the opposite force.

| Item | rotorDisk as shipped | Blade element | Consequence |
|---|---|---|---|
| axial force | f Cl | f (Cl cos phi - Cd sin phi) | thrust high by about 1/cos(phi) |
| tangential force | f Cd | f (Cl sin phi + Cd cos phi) | induced torque missing: torque and power are profile only |
| loaded cells | top cell layer of the zone only (outward face normal within acos 0.8 of +axis) | | the force sits in one cell layer whatever the zone thickness |
| angle of attack | twist + theta0 - atan2(-u_a, Omega r - u_t) | beta - phi | same at rpm > 0 |
| rpm < 0 | alphaGeom = pi - (twist + theta0): table read at minus the true angle; tangential force keeps the anticlockwise sign | | section 4 |
| Reynolds number | one alpha table per profile | Re per station | one table per station, at the station Re of the run |
| table ends | end values held | | tables cover -180 to +180 deg |
| tip loss | lift zero beyond tipEffect x rMax (rMax = largest loaded cell radius); drag kept | Prandtl F | B factor, below |
| output | `<name>:rotorForce` (force on the rotor / rho, per volume) written unregistered at write times; log "Effective lift" | | function objects of section 1 |

Fix used (inputs only, solver unchanged; `frame: "inflow"`): each station table is written as the axial and
tangential force coefficients Cn = Cl cos phi - Cd sin phi, Ct = Cl sin phi + Cd cos phi with phi = beta - alpha.
At a station rotorDisk's own alpha is exactly twist - phi (theta0 = 0), so rotorDisk then applies the blade-element
forces; between stations it interpolates the tables linearly in radius. Checked at r/R 0.75, alpha 4 deg, Re 25,400:
Cl 0.5511, Cd 0.0387 (XFOIL) -> Cn 0.5439, Ct 0.0971 written (calc, by hand from the same numbers).

Tip loss: an actuator disk has no finite-blade tip loss, so lift is set to zero beyond B R with Prandtl's
approximation B = 1 - sqrt(2 C_T)/N_b, C_T = T / (rho pi R^2 (Omega R)^2) (Johnson, Helicopter Theory, 1980).
B from the UIUC thrust at the test point (Gemfan: the 0.298 N target): GWS 2.5x1 0.93, GWS 3x2 0.91, Gemfan 2015
0.90 (calc). A posteriori check in section 7.

## 3. Section polars (XFOIL)

Driver `tools/xfoil_polars.py`: writes the XFOIL commands, runs XFOIL, parses its polar files; nothing else.
Build check: NACA 4404, Re 30,000, alpha 4 deg: CL 0.5906, CD 0.03484 (XFOIL), as given.

- Section NACA 4405, the nominal thin cambered section of the earlier BEMT (AERO_STUDY section 3), 200 panels, used
  for all props. The real GWS and Gemfan sections are not measured.
- Ncrit 9: the XFOIL default, Tu about 0.07 % by Mack's correlation N = -8.43 - 2.4 ln(Tu). The UIUC static rig
  runs in still laboratory air and a hovering rotor ingests that air (its wake leaves downwards), so the quiet-flow
  value applies; it is also the earlier BEMT's n_crit. Free transition. Sensitivity at Ncrit 5 in section 7.
- Re = W c / 1.5e-5 per station at the test rpm, W = sqrt((Omega r)^2 + v^2), v = sqrt(T / (2 rho A)) from the
  UIUC thrust at that rpm (Gemfan: 0.298 N). Re rounded to 3 significant figures; 148 polars, Re 3,660 to 48,100
  (plus 18 at Ncrit 5 for the sensitivity run).
- Sweeps 0 to +20 deg and -0.5 to -14 deg in 0.5 deg, ITER 300, boundary layer re-initialised between sweeps. Kept:
  the contiguous converged run from 0 deg; single unconverged points bridged linearly (flag 3 in the file).
  Converged positive range reached +20 deg in 144 of 148 polars (Re 36,000: 9.5 deg; Re 38,100 and 38,200:
  10.5 deg; Re 48,100: 10.0 deg).
- Outside: Viterna-Corrigan (NASA CP-2230, 1982) from the last converged point to +-90 deg, CDmax = 1.11 + 0.018 AR,
  AR = R / c(0.75 R); flat plate beyond +-90 deg. Named in each file header.
- What the polars show (XFOIL): at Re 14,000 to 30,000 and Ncrit 9 the upper surface stays laminar (Top_Xtr 1.0)
  up to 6 to 8 deg; lift slope about 0.08 per deg, Cd 0.03 to 0.06; then a jump (Re 25,400: Cl 0.72 at 6.5 deg to
  1.08 at 7.0 deg) when transition moves forward. The GWS 2.5x1 stations work at alpha 0.4 to 9.0 deg (CFD, L3),
  mostly on that laminar branch; the GWS 3x2 at 3 to 14 deg, the Gemfan at 6 to 23 deg (CFD).

Files: `polars/naca4405_n9/xfoil_Re<Re>.pol` (raw XFOIL), `polars/naca4405_n9/Re<Re>.dat` (alpha Cl Cd source),
`blades/<prop>_<rpm>.json`.

## 4. Direction test (GWS 2.5x1, 14,993 rpm, mesh L3, B 1)

Same mesh (81,356 cells), same tables, same slipstream initial field; only the rpm sign and the table treatment
change. Swirl: postProcess (`tools/swirl_dict.txt`) mean tangential velocity, anticlockwise about +z positive, in
the cell layer just above and just below the loaded layer.

All three: 300 iterations from the same slipstream start at relax_U 0.3 (thrust still rising 2 to 3 % over the
last 200 iterations; the same case run to 500 iterations reaches 0.0985 N, so the table compares like with like,
not converged values).

| Case | rpm | Tables | Thrust on rotor along +z, N (CFD) | Torque about +z, N m (CFD) | Shaft power, W (CFD) | u_z above / below the disk, m/s (CFD) | Swirl above / below, m/s (CFD) |
|---|---|---|---|---|---|---|---|
| dir_ccw2 | +14,993 (anticlockwise) | as given | +0.09708 | -5.214e-4 | 0.8186 | -2.51 / -4.24 | -0.14 / +1.38 |
| dir_cw_stock | -14,993 (clockwise) | as given (stock) | -0.1681 | +3.94e-4 | 0.6183 | +4.15 / +4.23 | -0.85 / -0.02 |
| dir_cw_mirror | -14,993 (clockwise) | mirrored | +0.09708 | +5.214e-4 | 0.8187 | -2.51 / -4.24 | +0.14 / -1.38 |

+rpm: thrust up, air pushed down, wake swirl anticlockwise (with the rotation), torque against the rotation.
-rpm stock: thrust reversed. The rotor is pushed down (-0.168 N) and drives the air up through the disk at 4.2 m/s;
the wake is above the disk and swirls clockwise (-0.85 m/s), so the swirl follows the rotation but the thrust does
not. -rpm mirrored: thrust 0.005 % and power 0.004 % from the +rpm case (solver tolerance), torque and swirl of
opposite sign: the mirror image of the anticlockwise rotor.

Reading: at -rpm with the tables as given, rotorDisk evaluates the table at minus the true angle of attack and
keeps the anticlockwise drag sign; the converged state is a rotor that pushes the air up (wake above the disk, flow
up through it) and is pushed down. The stock way to model a clockwise rotor is the negative rpm with the station
tables mirrored, (alpha, Cd, Cl) -> (-alpha, -Cd, Cl) (`cw: "mirror"`, the default): no code change, and the result
is the mirror image of the anticlockwise rotor: same thrust and power, opposite swirl and torque. Flipping the axis
instead cannot work: rotorDisk's lift always acts along +axis and its frame is right-handed.

Figures: `figs/field_dir_ccw2.png`, `figs/field_dir_cw_stock.png`, `figs/field_dir_cw_mirror.png`,
`figs/field_dir_ccw.png` (the 500-iteration run).

## 5. Convergence: rotorDisk needs U under-relaxation 0.3

rotorDisk computes the force from the velocity of the loaded cell in the same iteration. At the campaign's U
relaxation 0.7 the thrust locked into a period-2 oscillation (alternating 0.042 and 0.108 N on the GWS 2.5x1 at
14,993 rpm, figs/convergence_dir_ccw.png); its mean (0.075 N) is not the solution. Switching the running case to
0.3 at iteration 262 removed it within 10 iterations and the thrust settled at 0.098 N (CFD). All other cases ran
at 0.3 from the start (`relax_U`); the Gemfan runs needed 0.2 (section 8). From rest the first iterations reach
|U| of 10^4 m/s (one 2 mm force layer on still air); cases start from a slipstream (U = -v z inside r < R, setFields) or from a solved case (mapFields).
Convergence criterion: thrust and power change under 0.2 % over the last 100 iterations, from the function-object
writes.

## 6. Mesh study (GWS 2.5x1, 14,993 rpm, B 0.93)

Mesh family in rotor radii (`tools/make_specs.py`): box x, y in [-6R, 6R], z in [-12R, 6R], base cell R/2; far box
R/4; wake cylinder r 1.5R, z -8R to 0.6R at R/8; near cylinder r 1.25R, z -0.8R to 0.3R at twice the disk cell;
disk region r 1.15R, 6 cells thick, at the disk cell h. Halving h halves the disk region and the near region
together; the wake and far field are unchanged. snappyHexMesh regions only (no surfaces), checkMesh OK on all
three (max non-orthogonality 25 deg, max skewness 0.33). Each finer mesh started from the coarser solution
(mapFields) and ran until thrust and power changed under 0.1 % per 100 iterations.

| Mesh | Disk cell h | Cells | Loaded cells | Thrust N (CFD) | Change | Shaft power W (CFD) | Change | Iterations |
|---|---|---|---|---|---|---|---|---|
| L3 | R/16 = 1.98 mm | 81,356 | 796 | 0.08507 | | 0.8442 | | 300 |
| L4 | R/32 = 0.99 mm | 116,636 | 3,152 | 0.08665 | +1.85 % | 0.8710 | +3.18 % | 700 |
| L5 | R/64 = 0.50 mm | 361,496 | 12,608 | 0.08777 | +1.29 % | 0.9042 | +3.81 % | 800 |

Thrust: halving the disk cell from L4 to L5 changes it by +1.29 % (under 2 %), and the change shrinks with
refinement (1.85 % then 1.29 %): L4 is the validation mesh. Power does not converge in this range: +3.2 % then
+3.8 %. The loaded layer is one cell thick and its cell-centre velocity sets the angle of attack, so the layer
thickness is itself a model parameter that changes with h; the power error band from the mesh is about +4 % per
halving (est) and it has the same sign as the validation error (section 7), so a finer mesh moves CP further from
the measurement.


## 7. Validation against UIUC static data (mesh L4)

Model: stock rotorDisk, NACA 4405 XFOIL tables (Ncrit 9) one per station at the run's Re, rotated tables (`frame:
"inflow"`), B factor, relax_U 0.3. UIUC convention CT = T/(rho n^2 D^4), CP = P/(rho n^3 D^5), rho 1.2 for the CFD;
FM = CT^1.5/(sqrt(pi/2) CP). Measured row: the UIUC static point at that rpm. Every run converged to under 0.2 %
thrust and 0.06 % power change over its last 100 iterations, and the function-object thrust equals rotorDisk's
logged effective lift to 1e-9 N.

| Prop | rpm | CT (CFD) | CT (UIUC meas) | CT error | CP (CFD) | CP (UIUC meas) | CP error | FM (CFD) | FM (UIUC meas) |
|---|---|---|---|---|---|---|---|---|---|
| GWS 2.5x1 | 10,067 | 0.0694 | 0.0750 | -7.5 % | 0.0466 | 0.0366 | +27.1 % | 0.31 | 0.45 |
| GWS 2.5x1 | 14,993 | 0.0711 | 0.0754 | -5.6 % | 0.0451 | 0.0341 | +32.2 % | 0.34 | 0.48 |
| GWS 2.5x1 | 19,987 | 0.0727 | 0.0748 | -2.7 % | 0.0446 | 0.0320 | +39.5 % | 0.35 | 0.51 |
| GWS 3x2 | 10,030 | 0.0938 | 0.1350 | -30.6 % | 0.0720 | 0.0691 | +4.3 % | 0.32 | 0.57 |
| GWS 3x2 | 14,913 | 0.0968 | 0.1369 | -29.3 % | 0.0720 | 0.0694 | +3.7 % | 0.33 | 0.58 |
| GWS 3x2 | 18,937 | 0.1020 | 0.1379 | -26.0 % | 0.0747 | 0.0687 | +8.6 % | 0.35 | 0.60 |

Figures: `figs/validation_gws2.5x1.png`, `figs/validation_gws3x2.png` (CT and CP against rpm, UIUC markers, CFD
markers joined); fields `figs/field_m4_15k.png`, `figs/field_x4_15k.png`; convergence
`figs/convergence_m4_15k.png`. Station GWS 3x2 r/R 0.80 at 18,937 rpm uses the Re 45,700 polar (XFOIL did not
finish at Re 43,200).

Model-form checks on the GWS 2.5x1 at 14,993 rpm, mesh L4 (CFD, errors against UIUC meas):

| Case | Change from the validation model | CT | CT error | CP | CP error |
|---|---|---|---|---|---|
| m4_15k | none | 0.0711 | -5.6 % | 0.0451 | +32.2 % |
| b1_4_15k | no tip loss (B 1) | 0.0813 | +8.0 % | 0.0425 | +24.7 % |
| n5_4_15k | Ncrit 5 polars | 0.0728 | -3.4 % | 0.0448 | +31.6 % |
| sf4_15k | stock tables (raw Cl, Cd; tipEffect 0.93) | 0.0748 | -0.7 % | 0.0225 | -34.1 % |

The stock rotorDisk lands on the measured thrust and misses the power by a third: it has no induced torque, and its
FM of 0.73 is not physical for this prop (UIUC 0.48). With the rotated tables the induced power is in, and the
remaining CP error is the 2D section drag (section 9).

B a posteriori (Prandtl's formula with the CFD thrust): GWS 2.5x1 0.932 (0.93 used), GWS 3x2 0.92 (0.91 used),
Gemfan 0.915 (0.90 used) (calc). From the B 1 run, thrust moves about 2 % per 0.01 of B (calc), so the a-priori
B under-states the GWS 3x2 and Gemfan thrust by about 2 to 3 % (est).


## 8. Gemfan 2015 open rotor, hover at 0.298 N (estimated geometry)

Geometry: `sim/duct_cfd/bemt.py` gemfan_2015() nominal (est, AERO_STUDY section 3; no measured geometry is
published): R 25.4 mm, 2 blades, hub 0.12 R, c/R 0.20 to 0.30, helical twist at the 38.1 mm label pitch (beta 63 deg
at 0.12 R, 17.7 deg at 0.75 R, 13.4 deg at the tip). Polars at each run's station Re (inflow for Re from 0.298 N),
B 0.90, mesh L4 in R units (116,636 cells). This blade's root runs at alpha up to 23 deg (CFD) and at relax_U 0.3
the thrust kept a period-2 oscillation of +-0.1 to +-0.7 %, with the write-time values 1 to 1.5 % below the
converged ones; every Gemfan run was continued at relax_U 0.2 until it disappeared (`figs/convergence_g4_35k.png`).
Converged to under 0.08 % thrust and 0.01 % power over the last 200 iterations.

| rpm | Thrust N (CFD) | Shaft power W (CFD) | CT (CFD) | CP (CFD) | FM (CFD) | Iterations |
|---|---|---|---|---|---|---|
| 26,000 | 0.1635 | 2.790 | 0.1090 | 0.0844 | 0.34 | 800 |
| 29,000 | 0.2120 | 3.918 | 0.1135 | 0.0855 | 0.36 | 1,300 |
| 32,000 | 0.2614 | 5.356 | 0.1150 | 0.0870 | 0.36 | 900 |
| 35,000 | 0.3260 | 7.156 | 0.1199 | 0.0888 | 0.37 | 1,100 |
| 38,000 | 0.3859 | 9.311 | 0.1204 | 0.0903 | 0.37 | 1,100 |

The first sweep (26,000 / 29,000 / 32,000 rpm, around the earlier BEMT hover of 29,200 rpm (calc from 26,066 rpm
at 0.238 N)) did not reach 0.298 N, so 35,000 and 38,000 were added.

Hover, interpolated between 32,000 and 35,000 rpm (CT and CP linear in rpm, T = CT rho n^2 D^4 = 0.298 N):

| Quantity | Value |
|---|---|
| rpm | 33,750 (CFD, interpolated; linear in T gives 33,700) |
| CT | 0.118 (CFD) |
| CP | 0.088 (CFD) |
| shaft power per rotor | 6.36 W (CFD) |
| figure of merit | 0.37 (CFD); ideal power 2.33 W (calc) |

What the validation says about these numbers: on all six UIUC points the CFD FM is 0.31 to 0.35 against 0.45 to
0.60 measured, so the 6.36 W is not usable as an absolute power. With the measured FM of the two validation props
at these points (0.45 to 0.60, UIUC meas) the hover shaft power would be 3.9 to 5.2 W per rotor (est). If the
Gemfan carried the CT error of the GWS 3x2 (the broad-blade prop, -26 to -31 %) the hover rpm would be 28,100 to
29,000; with the GWS 2.5x1 error (-3 to -8 %) 32,500 to 33,300 (est). The earlier BEMT gave 29,200 rpm and 4.6 W (calc, scaled from AERO_STUDY's
median at 0.238 N with its exponent 1.41). Figures: `figs/sweep_gf2015.png`, `figs/field_g4_35k.png`.


## 9. Open problems

1. CP is over-predicted by 27 to 40 % on the GWS 2.5x1 (CFD against UIUC meas). Split at 14,993 rpm, L4 (calc from
   the CFD numbers): ideal induced power T^1.5/sqrt(2 rho A) = 0.293 W, CFD shaft power 0.871 W; with an induced
   factor of 1.15 to 1.25 (est) the profile part is 0.50 to 0.53 W, i.e. an effective section Cd of about 0.042 at
   sigma 0.20, which is what the XFOIL NACA 4405 tables give on their laminar branch (Cd 0.039 at 4 deg, Re 25,400).
   At the measured 0.0918 N and 0.659 W the same split leaves 0.26 to 0.29 W of profile power, an effective Cd of
   0.022 to 0.024 (est). The section drag
   is the largest single error; the real GWS sections (thin curved plates, not measured) and 3D rotational effects
   are not in a 2D NACA 4405 polar. Ncrit 5 instead of 9 moved thrust +2.3 % and power -0.5 % (CFD, L4), so the
   transition setting is not the lever.
2. CT of the higher-pitch GWS 3x2 is under-predicted by about 30 % (CFD against UIUC meas) while its power is within
   +4 to +9 %. Its stations run at alpha 3 to 14 deg (CFD), past the laminar plateau and the transition jump of the
   2D polar; the 2D tables carry no rotational lift augmentation at the inboard stations. A blade-element model with
   2D polars cannot be trusted above about 8 deg at this Re.
3. The rotorDisk force sits in one cell layer and reads its angle of attack from that layer's cell-centre velocity;
   power changes +3 to +4 % per halving of h and does not converge over L3 to L5. Thrust converges (+1.3 % L4 to L5).
4. Tip loss is Prandtl's B factor (sharp lift cut at B R), set from the operating C_T. B 0.93 against 1.0 changes
   thrust by -12.6 % (0.0991 to 0.0866 N) and power by +6.1 % (CFD). The tip region is where the guard gap acts,
   so ducted runs inherit this.
5. Stock rotorDisk as shipped (raw Cl, Cd) gives CT -0.7 % and CP -34.1 % (CFD, L4, against UIUC meas): it has no
   induced torque. The rotated tables are required for any power number; the stock tipEffect cuts lift but keeps drag.
6. Clockwise rotors need the mirrored tables (section 4). `gen3d.py` does this by default; any hand-written
   rotorDisk dictionary with a negative rpm and unmirrored tables reverses the thrust.
7. Under-relaxation 0.3 makes convergence slow: 500 to 1,000 iterations from a neighbouring solution; the Gemfan
   needed 0.2 and 800 to 1,300 iterations. The vehicle cases will need the same, with 4 rotors and their wakes.
8. Torque and power are output only at write times (the force field is unregistered); the thrust history is in
   the log every iteration.
9. Not covered: hub and motor blockage (open disk, hub unloaded inside 0.15 R or 0.12 R), forward flight, the
   ducted guards, and the Gemfan geometry itself (estimate, AERO_STUDY section 3; no measured geometry).

