# CFD of the rotor guard: model, cases, pictures, status

Pictures `docs/record/fig/sim_cfd_*`, drawn from the guard study in `sim/duct_cfd/` (study text:
`docs/deploy/AERO_STUDY_2026-11-18.md`). Tags: (CFD) simulation result, (calc) hand calculation, (spec) set or drawn
value. Nothing is measured. Validated: the induced power of the open rotor. Not validated: every result with a guard.

## 1 Model

| Item | Setting | Tag |
|---|---|---|
| Solver | OpenFOAM v2606, simpleFoam: steady incompressible RANS on a 5 deg axisymmetric wedge | (spec) |
| Turbulence model | k-omega SST, wall functions on the guard | (spec) |
| Rotor model | actuator disk, D 50.8 mm, in 12 radial bands, each with the BEMT axial and swirl force at hover; thrust 0.2379 N (24.25 gf); hub as a slip rod of radius 3.05 mm | (spec) |
| Domain | 6 R upstream and radially, 12 R downstream (152, 152, 305 mm) | (spec) |
| Mesh sizes | open 17,370, ring 22,110, lip duct 27,753 hexahedra (mesh factor 1.0); 0.6 mm at rotor and guard | (CFD) |
| Boundary conditions | inlet and side: total pressure 0 Pa; outlet: static pressure 0 Pa; hub rod: slip; guard: no slip | (spec) |
| Guards as meshed | ring: 0.84 mm wall with a round top, gap 1.25 mm. Lip duct: round bead of radius 2.5 mm on the same wall, gap 0.80 mm, outer diameter 62.4 mm (the drawn lip is a quarter round with a 45 deg chamfer, 59.0 mm). Tops 3.4 and 3.5 mm above the rotor plane, both solid down to 11.6 mm below it | (spec) |
| Momentum theory | induced velocity 7.04 m/s; induced power 1.676 W for uniform loading, 1.756 W for the 12-band loading; disk loading 119 Pa | (calc) |

## 2 Cases used and convergence

| Case | Folder in `sim/duct_cfd/`, time folder | Residuals at the last step (CFD) | Monitors (CFD) |
|---|---|---|---|
| Open rotor | `cases_v4/o_b_sst`, 1516, steady | Ux 1.2e-7, Ur 2.0e-7, p 8.5e-9, k 1.9e-7, omega 1.3e-7; residual control met | disk power within 0.0001 % over the last 500 iterations |
| Plain ring | `fig_record/cases/d_ring_full_tr`, 0.02, mean of 15 to 20 ms | Ux 1.6e-5, Ur 1.6e-4, p 3.8e-3 falling to 8.2e-6 inside the time step | in the mean window: disk power within 0.23 %, guard thrust 0.87 to 1.11 % of rotor thrust |
| Lip duct | `cases_v4/d_lip25_g08_full`, 4000, steady | Ux 1.1e-4, Ur 3.9e-5, p 3.6e-6, k 1.5e-4, omega 2.1e-4; control not met, still falling | last 500 iterations: disk power within 0.002 %, guard thrust 12.70 % within 0.002 points |

The steady ring run `cases_v4/d_ring_full` is not converged and is not pictured: Ux 2.4e-3, Ur 1.3e-2, disk power
cycling by 1.5 %, guard thrust between 0.5 and 2.5 % of rotor thrust (CFD). The pictured ring field is a transient
restart from it, made for these pictures with the solver settings of `cases_v4/d_ring_short_tr` (pimpleFoam, 20 ms,
2,880 time steps, 9 min of solver time). Its induced power is 2.114 W; the steady snapshot gives 2.330 W (CFD).

| Result (CFD) | Open rotor | Plain ring | Lip duct |
|---|---|---|---|
| Disk-mean axial velocity, m/s | 7.01 | 7.76 | 8.01 |
| Induced power from face fluxes, W | 1.873 | 2.114 | 2.208 |
| Guard thrust / rotor thrust | 0 | +0.010 | +0.127 |
| Power against the open rotor at equal total thrust | 1.00 | 1.11 | 0.99 |

The study table gives 1.22 for the ring on the solid skirt, from the steady run that did not settle.

## 3 Pictures

Height is measured up from the rotor plane; the air moves downward. Velocity magnitude includes swirl. Streamlines
are level lines of the stream function built from the face fluxes. Pressures are for air at 1.2 kg/m3 (spec).

| File | Shows |
|---|---|
| `sim_cfd_velocity.png` | Velocity magnitude and streamlines of the three cases on one scale, 0 to 20 m/s. Between neighbouring streamlines flows 1.40 L/s, one tenth of the open rotor's disk flow. Jet core 14 to 18 m/s (CFD). |
| `sim_cfd_lip_detail.png` | Lip and tip gap of the ring and the lip duct. Outside air climbs the outer wall and passes over the top into the disk. Next to the inner wall the flow runs upward, through the gap at a mean 9.0 m/s (ring) and 6.7 m/s (lip duct), then back down through the disk (CFD). |
| `sim_cfd_pressure.png` | Gauge static pressure round the lip of the lip duct, and along its surface. Lip surface -28 to -47 Pa; wall minimum -62 Pa, 0.6 mm above the rotor plane; pressure force on the guard 29.6 mN towards the inlet, 12 % of rotor thrust (CFD). |
| `sim_cfd_mesh.png` | Cell edges at the lip and gap of the lip duct. Throat cells 0.6 mm by 0.3 mm; the force layer is 3 cells (0.88 mm) thick and reaches r = 25.61 mm, 0.21 mm past the blade tip (CFD). |
| `sim_cfd_disk_profile.png`, `.pdf` | Axial velocity through the disk against radius, from the face fluxes, with momentum theory. Peaks 11.1, 14.7 and 12.6 m/s (open, ring, lip duct) at r = 16.6 to 18.5 mm; reversed outboard of r = 23.8, 23.0 and 23.9 mm (CFD). |

## 4 Validation status

1. Open rotor, validated. Induced power from the face fluxes against momentum theory for the same loading, 1.756 W
   (calc): 1.873 W (+6.7 %), 1.853 W (+5.5 %), 1.840 W (+4.8 %) on 17,370, 38,745 and 87,493 cells; 1.875 W on a
   9 R domain; 1.874 W as a transient mean (CFD). Criterion: within 10 %. Disk-mean axial velocity 7.01 m/s (CFD)
   against 7.04 m/s (calc). Not validated: the radial distribution outboard of r = 23.8 mm, where the flow reverses.
2. Guarded cases, not validated. The rotor loading is held at the open-rotor BEMT shape (no blade, no tip vortex, no
   change of tip loss with the gap). The lip Reynolds number is about 1,200 (calc). There is no ducted reference at
   this size. The cut-outs are not modelled. The lip duct's guard thrust moves from 12.7 to 9.7 % of rotor thrust
   between mesh factors 1.0 and 1.5 (CFD).
3. Features of the pictured fields that follow from the fixed rotor loading or from the mesh, and are not confirmed
   by any measurement (CFD):
   a. Upward flow through the tip gap of both guards, 11.5 % (ring) and 4.0 % (lip duct) of the flow through the
      force cells, and through the outer 1.5 to 2.4 mm of the disk in all three cases.
   b. Neither skirt runs full: from about r = 22 mm out to the wall the flow inside the guard is upward, at up to
      7.6 m/s (ring) and 4.0 m/s (lip duct).
   c. Swirl of 12 m/s at r = 22 to 23 mm in the rotor plane with a guard (6 m/s at most without); pressure minimum
      just above the disk -190 Pa (ring), -114 Pa (lip duct), -87 Pa (open).
   d. Steps in wall pressure at the two mesh block corners on the nose: 8 and 14 Pa (lip duct), 4 and 26 Pa (ring).
   e. One cell column without rotor force in the 0.8 mm gap, two in the 1.25 mm gap.

## 5 Deciding test

The thrust-stand comparison in `docs/deploy/MOTOR_TEST.md` (Guard comparison) decides the guard. Coupons: A open,
B ring at 1.25 mm, C lip duct at 0.8 mm, D lip at 1.25 mm (spec). Supply 3.70 V (spec), run order A, B, C, A, B, C.
Electrical power is compared at each coupon's own hover thrust: 24.0, 26.6, 27.3 and 27.4 g for A to D (calc, 109.4 g
aircraft, as that file stood on 2026-11-21). Pass for C: 4.5 g/W or more at 27.3 g (spec). C is adopted if it also
beats B by more than the A-to-A repeat spread. If D is no better than B while C is, the gain is the gap. The CFD
thrust of 24.25 gf per rotor is the earlier 97 g estimate (spec); at 27.3 g the velocities are about 6 % higher (calc).

Reproduce: `sim/duct_cfd/fig_record/run_all.sh` (`extract_fields.py` writes `fig_record/data/*.csv`, `make_figures.m`
draws in MATLAB; the solver is not rerun).

## 6 Whole aircraft in hover: Quatrefoil r3 against frame B v3.4

Superseded by section 7 on 30 November 2026. This section used the in-house BEMT disk, one mesh and unconverged
residuals. It is kept as the record of the frame B comparison; no current number is taken from it.

Two 3D cases in `sim/aero_campaign/`, identical except for the airframe: `v_hover_m1` (frame B v3.4) and
`quatrefoil_r3_v_hover_m1` (the Quatrefoil r3 body as assembled, with the carrier, flight board, XIAO, MaixCAM and
packs inside the canopy, surface `cad/concepts2/quatrefoil_r3/quatrefoil_r3_assembled_cfd_fixed.stl`).

| Item | Setting | Tag |
|---|---|---|
| Solver | OpenFOAM v2606, simpleFoam, k-omega SST, 1500 iterations, 3 ranks | (spec) |
| Rotors | four actuator disks, D 50.8 mm, at (+/-40.31, +/-40.31, 11.6) mm, BEMT band loading, 0.32 N each, the same in both cases | (spec) |
| Domain | x -1290 to 753, y -753 to 753, z -1290 to 538 mm, the same in both cases | (spec) |
| Mesh | Quatrefoil 1,988,376 cells; frame B 1,577,797 cells | (CFD) |
| Mesh check | Quatrefoil: 37 faces over skewness 4, max 8.93, all on the nose sensor window (x 71 mm, z 16 mm) and one canopy slot edge (x 49 to 54 mm, z 21.8 mm), both in air slower than 1 m/s. Frame B: 12 faces, max 5.82 | (CFD) |
| Residuals, last step | Quatrefoil Ux 4.6e-2, Uz 1.9e-2, k 1.6e-2, omega 3.1e-4, p 2.3e-5; frame B Ux 4.9e-2, p 3.5e-5. Not converged in the residual sense: the jets are unsteady, so every value below is the mean of the last 500 iterations and its spread is max minus min over them | (CFD) |

| Vertical force of the air on each part at 0.32 N per disk, N, up positive (CFD) | Frame B v3.4 | Quatrefoil r3 |
|---|---|---|
| Ducts (four lip guards) | +0.1009 (spread 0.0031) | +0.0920 (spread 0.0044) |
| Canopy | +0.0008 | +0.0271 (spread 0.0042) |
| Core plate | +0.0022 | +0.0115 (spread 0.0036) |
| Spokes in the jets | -0.0750 (spread 0.0015) | -0.0508 (spread 0.0016) |
| Motor bells and hubs | -0.0128 | -0.0078 |
| Whole airframe | +0.0132 (spread 0.0045) | +0.0721 (spread 0.0081) |
| Aircraft, disks plus airframe | 1.2932 | 1.3521 |

At the same disk thrust the Quatrefoil airframe gives 59 mN more lift than frame B (CFD). Most of it is less download
on the spokes (+24 mN) and suction on the canopy top (+26 mN) and core (+9 mN); the ducts give 9 mN less.

| At the 128.27 g estimate, weight 1.258 N (calc from the CFD above) | Frame B v3.4 | Quatrefoil r3 |
|---|---|---|
| Disk thrust needed, per rotor | 0.311 N | 0.298 N (4.4 % less) |
| Axial disk power, force-cell measure, scaled as thrust^1.5 | 13.79 W | 13.62 W (1.3 % less) |
| Same, from the slab velocities above and below each disk | 10.06 W | 10.41 W (3.4 % more) |
| Mean downward speed just above the disk at 0.32 N | 7.79 m/s | 8.62 m/s |

The Quatrefoil needs less disk thrust, but its disks pass faster air, and the two power measures disagree in sign. The
hover power of the two airframes is the same within -1.3 to +3.4 % (CFD, calc), so the hover time estimate does not
change. The power values are for actuator disks with no blade losses and are used only as ratios between the two
cases on the same disk model; the force-cell velocity reads high on this grid (`tools/post3d.py`).

Trim in hover, Quatrefoil (CFD, calc), moments about its centre of gravity (0.65, 0.68, 11.42) mm for 128.27 g
(calc, `cad/concepts2/quatrefoil_r3/build/r3_cg.py` with the CAD body masses of `body_mass.json`; the solver's moment
point was frame B's): side force 15.5 mN towards the tail with a spread of 13.3 mN, so it is not resolved, and at most
a 0.7 deg tilt. The airframe's own moment is -0.31 mN m in pitch and 0.07 mN m in roll. With equal disk thrusts the
whole aircraft has -0.80 mN m in roll and +0.53 mN m in pitch, mostly from the centre of gravity sitting 0.68 mm left
of and 0.65 mm ahead of the rotor centre, met by thrust differences of 1.6 % (left to right) and 1.0 % (front to
rear); 0.17 mN m in yaw, 11 % of one rotor's torque. Each trim is under 2 % of disk thrust.

Limits: the nose of the surface holds the earlier range module, not the Pololu 3417, which fits inside with the outer
shape unchanged, in air slower than 1 m/s. No forward flight, ground or wall case has been run on the Quatrefoil. Not
validated against any measurement; the thrust stand in `docs/deploy/MOTOR_TEST.md` is the deciding test.

| File | Shows |
|---|---|
| `sim_cfd_quatrefoil_hover_diagonal.png` | Speed and streamlines on the vertical plane through the rear-left and front-right rotors. Jet cores at 16 m/s and above (the scale stops at 18); a slow recirculation under the core plate (CFD). |
| `sim_cfd_quatrefoil_hover_centreline.png` | The centre-line section: still air in and over the canopy, the four jets merging about 30 mm below the bed face (CFD). |
| `sim_cfd_quatrefoil_hover_plan.png` | Horizontal section 6 mm under the bed face: the four jets cut by the spoke wakes (CFD). |
| `sim_cfd_quatrefoil_hover_surface_pressure.png` | Static pressure on the aircraft: suction on the duct lips and canopy shoulders, pressure on the spoke and motor tops (CFD). |

Reproduce: `tools/run3d_v3.sh quatrefoil_r3_v_hover_m1 solve`, then `reconstructPar -latestTime` (the MPI shutdown
after the last write returns 1 on this Mac; the solver log ends with "End"), `python3 tools/post3d.py <case>` and
`pvbatch tools/pv_vehicle_figs.py <out> hover_diag|hover_centre|hover_plan|surface_p <case>`, all in
`sim/aero_campaign/`.

## 7 Whole aircraft with rotorDisk: Quatrefoil r3, hover and 2.6 m/s

OpenFOAM v2606, simpleFoam, k-omega SST, four stock `rotorDisk` sources, section polars from XFOIL 6.99 at each station's
Reynolds number, clockwise rotors on mirrored tables (`sim/aero_campaign/rotor_model/RESULTS.md`). Body r3 with the
earlier range module in the nose; rotors D 50.8 mm; air 1.2 kg/m3. Moments about the centre of gravity (0.714, 0.664,
11.411) mm. Results are body axes unless marked: x forward, z up.

### 7.1 Rotor model against measurement

| Propeller, UIUC static test | Thrust | Power |
|---|---|---|
| GWS 2.5x1 | -3 to -8 % | +27 to +40 % |
| GWS 3x2 | -26 to -31 % | +4 to +9 % |

(CFD against measured.) The Gemfan 2015 blade is estimated geometry and has no measurement. Rotor power rises 3 to 4 % for
each halving of the disk cell (`rotor_model/RESULTS.md`), so a power below is not mesh-converged.

### 7.2 Three meshes, hover at 33,750 rpm

| | Coarse | Medium | Fine |
|---|---|---|---|
| Cells | 1,106,108 | 1,985,245 | 3,436,391 |
| Max non-orthogonality, deg / skewness | 63.5 / 3.95 | 64.6 / 4.00 | 64.6 / 3.96 |
| Rotor thrust, N | 0.9987 | 0.9981 | 0.9971 |
| Airframe F_z, mN | 8.5 | 23.5 | 25.0 |
| Total lift, N | 1.0072 | 1.0218 | 1.0226 |
| Rotor shaft power, W | 23.07 | 22.99 | 22.86 |

Iteration spread over the last 300 (max less min): thrust 0.0047 N, total lift 0.0058 N. Medium to fine: thrust -0.10 %,
total lift +0.08 %, both inside the spread; power -0.59 %. For thrust and power the fine step is larger than the coarse
step (ratio 1.74 and 1.76), so the meshes are not in the asymptotic range and no grid-convergence index is claimed. The
total lift and airframe force do shrink, but at observed orders of 15 and 12, which are not physical. Refinement ratio 1.20
to 1.22, under the 1.3 Celik recommends. An earlier script divided the ratios the wrong way round and reported 0.2 %
(thrust) and 1.2 % (power); `tools/post_rd.py --gci` now refuses a case that is not converging. The fine field is kept at
iteration 1300, its monitors at 1380.

### 7.3 Hover at 37,060 rpm, medium mesh, 770 iterations

| Quantity | Value (CFD) |
|---|---|
| Thrust per rotor r1 to r4, N | 0.3116, 0.3084, 0.3105, 0.3096 |
| Airframe F_z, mN | 24.3 (ducts +64.9, canopy +20.3, spokes -61.4, core +2.1, motors -1.5) |
| Total lift, N | 1.2676, spread 0.0066; weight 1.2594 at 128.42 g (calc) |
| Hover speed, thrust as speed squared | 36,940 rpm (calc) |
| Rotor shaft power, W | 31.03 |
| Side force at hover, N | -0.017 along x (aft), steady over the two halves of the window; the mean direction is towards the tail |
| Moment about the CG, mN m | roll -1.15, pitch +0.76, yaw +0.14 |

The -0.017 N force is 0.8 deg of tilt (calc); sensor-window asymmetry, cause not traced. Rotor force and moment from the
integrated `rotorForce` field match the logged "Effective lift" to five digits (`tools/rotor_balance.py`).

### 7.4 Forward flight, 2.6 m/s, 37,060 rpm, medium mesh

| Nose down, deg | Iterations | Total F_x, N | Total F_z, N | World forward, N | World up, N | M_y, mN m | Power, W |
|---|---|---|---|---|---|---|---|
| 0 | 702 | -0.2627 | 1.3049 | -0.2627 | 1.3049 | -1.44 | 30.48 |
| 3 | 744 | -0.2662 | 1.3038 | -0.1976 | 1.3160 | -1.37 | 30.50 |
| 6 | 737 | -0.2652 | 1.2964 | -0.1282 | 1.3170 | -1.06 | 30.49 |
| 11 | 662 | -0.2637 | 1.2923 | -0.0123 | 1.3189 | -0.51 | 30.82 |

World axes: forward is F_x cos(t) + F_z sin(t), up is F_z cos(t) - F_x sin(t), t the nose-down pitch (calc). Pitch
positive is nose down, so the moment pitches the nose up. F_x of the airframe is steady to about 2 mN between the halves
of the window; it was not in the stop rule, which watched thrust, F_z and power at 1 %.
Of the 0.26 N body-axis drag, the ducts carry 0.16 N and the rotors 0.02 N; the canopy 0.06 N.
Trim (calc from the table): zero forward force at 11.5 deg with the rotors at 37,060 rpm (line through 3, 6 and 11 deg,
0.5 deg beyond the last run), where the aircraft lifts 1.32 N, 5 % over weight. For lift equal to weight at 2.6 m/s, lift
scaled as speed squared and body drag as speed: about 11.9 deg at 36,200 rpm, 28.7 W shaft (calc, power as speed cubed).
Drag is 0.264 N, 0.101 N per m/s. Pitch moment at the trim is about -0.5 mN m (nose up), met by about 1 % more
thrust on the rear pair than the mean and 1 % less on the front (calc, 0.0806 m rotor spacing in x, 0.315 N per rotor). The follow clamp is 12 deg, so there is no
pitch left to accelerate at 2.6 m/s. The flight SIL sweeps 0.05 to 0.15 N per m/s; 0.10 is inside it.

### 7.4b 4.5 m/s, nose 25 deg down, 37,060 rpm, medium mesh, 930 iterations, converged

Total F_x -0.375 N, F_z 1.223 N (CFD); world forward +0.177 N, up 1.267 N, weight 1.2594 N; rotor power 30.7 W. The
aircraft pushes forward with 0.18 N in hand, so 25 deg is more lean than 4.5 m/s needs. Pitch for zero forward force with
these forces is 17 to 18 deg (calc, F_x and F_z held across 8 deg from one point), lift there about 1.28 N. F_z spread 1.3 %
max to min; moments M_y +0.99 (nose down, opposite to 2.6 m/s), M_x -1.11, M_z -0.80 mN m. Body-axis F_x is 0.264 N at 2.6 m/s (lean 11 deg) and 0.375 N at 4.5 m/s (lean 25 deg): different attitudes, so not a drag law. Total lift at 4.5 m/s needs about the hover motor speed; control and gust margin are not shown. Beyond 4.5 m/s nothing is run: an extrapolation gives 5.5 m/s (quadratic drag from
here) to 7.8 m/s (constant slope) at 25 deg (est).

### 7.5 Limits

Body r3, not r5. No wind-tunnel data and no thrust stand for this aircraft. Steady RANS of four unsteady jets. Rotors
fixed at one speed in forward flight, so lift exceeds weight by 4 % and the trim speed is lower (calc). One mesh in forward
flight. Rotors are disks: no blade passing, no tip vortex, no tip-gap change.

Figures: `sim/aero_campaign/figs_quatrefoil_rd/` (ParaView).
