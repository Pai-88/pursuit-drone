# PURSUIT-1 frame, finite-element study

Prediction only. Nothing is built or measured. Linear static and modal analysis of the printed PLA frame
(`cad/frame_b/out/frame_only.step`, checks version 3.4, 23.56 g in CAD, 23.57 g in the mesh) and of the canopy latch tab
(`cad/frame_b/out/canopy.step`). Results of 2026-11-21 for frame v3.4. The v3.3d results of the same morning are kept,
unchanged, in `results_v33d.json` and are quoted beside the new ones. Design-record note: `docs/record/notes/fe.md`.
Pictures: `docs/record/fig/sim_fe_<case>.png`.

## 1. How to run

Tools: gmsh and CalculiX (`ccx`) from the FreeCAD bundle (`/Applications/FreeCAD.app/Contents/Resources/bin/`),
MATLAB R2026a (headless), Python 3 with numpy and scipy.

    cd sim/fe
    ./run_all.sh          # whole study, about 45 min on four threads
    ./run_all.sh post     # re-read solver output, rebuild results.json and the pictures

`FE_BIN`, `MATLAB` and `FE_LEGACY_DIR` override the tool folders. Large files go to `work/` (ignored by git).

| File | Role |
|---|---|
| `mesh_frame.py` | gmsh: STEP to quadratic tetrahedra (C3D10), `main` (0.3 to 1.2 mm) and `coarse` (0.5 to 1.8 mm) meshes |
| `frame_cases.py` | CalculiX decks and runs for cases 1 to 4 and the earlier-method reruns |
| `tab_case.py` | canopy latch tab, separate fine mesh (0.1 to 0.25 mm) |
| `fe_common.py` | shared material, geometry from `params.json`, mesh, deck and result-reading code; stops if the saddle seat or the cell axis disagrees with `checks.json` |
| `post_frame.py` | stress and displacement fields, percentiles, plot data (`work/plot_*.mat`) |
| `collect.py` | merges everything into `results.json`, with the derived limits and the v3.3d values beside the new ones |
| `results_v33d.json` | `results.json` as it stood for frame v3.3d, kept for the comparison |
| `plot_fe.m` | MATLAB pictures (parula, 300 dpi, Avenir, white ground, no title) |

Solver limit. The SPOOLES solver of this CalculiX build (it has no PARDISO or PaStiX) stops with a segmentation fault on
the v3.4 frame meshed at 0.3 to 1.15 mm, the size the v3.3d study used (390525 nodes, 1.17 million equations). The
crash is inside SPOOLES after the factorisation (`FrontMtx_splitUpperMatrices`, `I2Ohash_insert`, from an lldb
backtrace). The stack limit raised to the 64 MB maximum (`ulimit -s 65520`), 64 MB OpenMP thread stacks and a single
thread change nothing. The iterative solver (`SOLVER=ITERATIVE CHOLESKY`) had not converged after 2300 iterations
(residual about 3e-4 against a limit of 4e-6), and `*FREQUENCY` cannot use it. The reference mesh is therefore 0.3 to
1.2 mm (366420 nodes, 1.10 million equations, which solves), and the coarse mesh stays at 0.5 to 1.8 mm.

## 2. Model

Units mm, N, MPa, Hz, g. PLA, E 3000 MPa (est), Poisson 0.35 (est), density 1.24 g/cm3 (est), isotropic and linear
elastic. A printed part is weaker and less stiff across layers than along them; every number carries this assumption.
Main mesh: 181081 C3D10 elements, 366420 nodes, smallest element 0.3 mm at the fine features. Stress values quoted
are the 99.9th percentile of nodal values (P99.9) unless "peak node" is stated; a single-node peak at a sharp corner
depends on the mesh.

Saddle seats. From v3.4 the saddles are cut at the cell radius plus the 1 mm foam pad (`saddle_pad_t`), r 10.3 mm,
about the unchanged cell axis at z 19.4 (`checks.json` `cell_pads`: `saddle_cut_r` 10.3, `cell_axis_z` 19.4). The seat
picked for the restraint is that cylinder between the latch arms, x -6 to 6 on both saddles, 30.7 mm2 (v3.3d: r 9.3,
x -7 to 7, 38.0 mm2). The pad itself is not modelled: the frame is held, or the cell carried, at the seat surface.

Seam boss. At azimuth 45 the squeeze patch on guard 1 sits on the v3.4 seam boss (3.4 mm wide, 0.25 mm proud, over
the throat seam relief at the +y point of the guard); the patch takes the boss faces and the wall either side.

## 3. Cases

v3.3d values in brackets.

| Case | Restraint | Load | Result (main mesh) |
|---|---|---|---|
| 1 Thrust, main | saddle seats fixed | 1.05 N up on each of 4 motor seats (4.2 N) | hub uz 0.42 mm (0.62), max displacement 0.83 mm (1.26), P99.9 von Mises 3.9 MPa (5.1), P99.9 max principal 3.5 MPa (4.8), peak node 7.5 MPa von Mises (25) on the -y cell end stop where it meets the guard wall |
| 1 Thrust, one motor | saddle seats | 1.05 N on motor 1 only | hub uz 0.46 mm (0.57), max displacement 0.90 mm (1.15), P99.9 von Mises 3.1 MPa (3.9), peak node 6.9 MPa (12) |
| 1 Thrust, alternative | four standoff tops fixed | 4.2 N | hub uz 0.29 mm (0.35), max displacement 0.61 mm (0.76), P99.9 von Mises 4.3 MPa (5.5) |
| 2 Landing on a foot | saddle seats | 10 N up, traction on the foot-1 underside ring (9.2 mm2) | foot uz 0.31 mm (0.37), 32.0 N/mm (27.0), P99.9 von Mises 7.9 MPa (9.5), max principal 6.2 MPa (7.1), peak node 22 MPa (24) at the root of the +x +y latch arm |
| 2b Flat landing (new) | saddle seats | 10 N up on each of the four foot rings at once (40 N) | foot uz 0.29 mm (0.289 to 0.298), 34.0 N/mm per foot, P99.9 von Mises 11.8 MPa over the whole frame and 8.4 MPa at the same node count round each foot (see section 4), max principal 11.4 MPa, peak node 21 MPa at a latch-arm root |
| 3 Guard squeeze | saddle seats | 10 N traction, 5 mm x 1.1 mm patch on the outer wall of guard 1 at z 11.6, pointing at the guard axis | 6.5 N/mm at azimuth 0 (5.5), 5.0 N/mm at azimuth 90 (4.0); P99.9 von Mises 17.5 MPa (18.8), max principal 15.0 MPa (15.9) |
| 3 Azimuth sweep | saddle seats | same, azimuth -45, 0, 30, 45, 60, 90, 120 deg | gap closing 0.033 to 0.090 mm/N (0.044 to 0.100); weakest azimuth for the tip gap -45 (0.090 mm/N), with 60 next (0.089); v3.3d: 60 |
| 4 Modal | free-free | none | bare 63.3, 100.5, 156.9, 161.8, 171.2 Hz; with masses, cell bonded 74.7, 96.4, 122.8, 131.2, 132.4 Hz; with masses, cell free to turn 48.9, 84.8, 121.1, 131.2, 132.1 Hz |
| 5 Canopy latch tab | tab root fixed | 0.45 mm push on the latch strip | 0.44 N per tab (0.64), P99.9 max principal 16.5 MPa (20.1), across-layer stress P99.9 16.0 MPa (19.5), peak node 30 MPa (37) |

Case 3, force at which a blade tip meets the wall (force = gap / gap closing per N, rigid prop disc, static), at the
v3.4 gaps from `checks.json` (0.85 mm nominal, 0.307 mm worst case; the worst case already carries 0.053 mm of
thrust deflection):

| Azimuth (deg) | Stiffness (N/mm) | Gap closing (mm/N) | Force at 0.85 mm gap (N) | Force at 0.307 mm gap (N) | v3.3d force at 0.8 / 0.31 mm (N) |
|---|---|---|---|---|---|
| -45 (weakest) | 5.14 | 0.0898 | 9.5 | 3.4 | 9.4 / 3.6 |
| 0 | 6.48 | 0.0874 | 9.7 | 3.5 | 8.5 / 3.3 |
| 30 | 5.33 | 0.0712 | 11.9 | 4.3 | 10.8 / 4.2 |
| 45 (seam boss) | 4.81 | 0.0789 | 10.8 | 3.9 | 9.2 / 3.6 |
| 60 | 4.54 | 0.0895 | 9.5 | 3.4 | 8.0 / 3.1 |
| 90 | 4.96 | 0.0778 | 10.9 | 3.9 | 8.9 / 3.5 |
| 120 | 9.90 | 0.0335 | 25.4 | 9.2 | 18.3 / 7.1 |

For loads at azimuth 45 to 120 and -45 the tip gap closes most on the far side of the guard (azimuth about -120 to
-140 and 138), where the hub moves; v3.3d did the same. At -45 the largest closing sits at azimuth 138, beside the
junction of the +y end stop with the wall (about 144), and grew 5 percent from v3.3d while every other azimuth closes
less.

Case 4 masses (spec or est): cell 47 g on the two saddle seats, motor with rotor 3.45 g rigid on each seat, board 3.76 g
smeared on the standoffs. The two coupling variants bracket how stiffly the cell is held: bonded to both saddle seats,
or frictionless contact on both seats with one node pinned. Mode 1 in all three: the four pods move up and down in
alternating sign. Mode 2 with the masses: the four pods in phase against the cell. Eighth elastic mode: bare 209.4 Hz,
cell bonded 160.7 Hz, cell free to turn 148.4 Hz.

## 4. Derived limits

Inputs: all-up mass 110.17 g (v3.4; the mass list of `docs/deploy/DEPLOY_CORE.md` section 3) against 109.4 g for v3.3d;
tip gaps 0.85 and 0.307 mm against 0.8 and 0.31 mm; elastic limit 25 MPa, the low end of the 25 to 40 MPa across-layer
strength of printed PLA (est). The method text is also in `results.json`, `derived_limits.method`.

1. Strike force: tip gap / gap closing per N, at each azimuth of case 3; the range is weakest to strongest azimuth.
2. Wall-contact speed: the aircraft as a rigid mass m on the guard as a linear spring k (the squeeze stiffness at the
   patch). The energy balance 1/2 m v^2 = F^2 / (2 k) gives a peak guard force F = v sqrt(k m); the blade reaches the
   wall when F equals the strike force, so v = F_strike / sqrt(k m). The lowest speed over the azimuths is quoted, at
   the worst-case and at the nominal gap. Rigid wall, no rebound loss, no damping.
3. Flat-landing speed: rigid floor, the four feet as four equal linear springs that take the whole kinetic energy,
   1/2 m v^2 = 4 F^2 / (2 k), so each foot sees F = v sqrt(k m / 4) with k the stiffness of one foot. The limit is the
   speed at which the stress, scaled linearly with the foot force, reaches 25 MPa. Three readings:
   - one foot (the v3.3d method): case 2 stiffness and P99.9 von Mises;
   - four feet: case 2b per-foot stiffness, and as the stress the von Mises value at the n-th hottest node of the
     hottest quarter of the frame, n = 0.1 percent of the mesh nodes (366). That is the node count of the P99.9 in case 2,
     where all those nodes sit round foot 1, applied round each foot;
   - four feet, whole-frame P99.9: case 2b with the plain P99.9. It shares the 0.1 percent between four hot spots,
     so it reaches nearer the single-node peaks; it shows how far the answer depends on the stress measure.
   Drop height = v^2 / (2 g). Static equivalent: no strain-rate effect, no yield, no floor or foot compliance, and all
   the inertia reacts at the saddles (the motors' own inertia, outboard of the feet, is not applied).

| Limit | v3.3d (109.4 g) | v3.4 (110.17 g) |
|---|---|---|
| Squeeze that brings a blade tip to the wall, nominal gap | 8.0 to 18.3 N (weakest azimuth 60) | 9.5 to 25.4 N (weakest azimuth -45) |
| Same, worst-case gap | 3.1 to 7.1 N | 3.4 to 9.2 N |
| Wall-contact speed that puts a blade into the wall, worst-case to nominal gap (lowest at azimuth 0 in both) | 0.134 to 0.347 m/s | 0.131 to 0.364 m/s |
| Flat-landing speed, one-foot method | 0.97 m/s (48 mm drop) | 1.07 m/s (58 mm) |
| Flat-landing speed, four feet | not run | 0.97 m/s (48 mm) |
| Flat-landing speed, four feet, whole-frame P99.9 | not run | 0.70 m/s (25 mm) |
| Stress at the 1.42 / 1.47 m/s range-loss touchdown from 1.0 m (flight simulation), linear | 36.5 / 37.8 MPa | 33.3 / 34.5 MPa one foot; 36.6 / 37.9 MPa four feet; 51.0 / 52.8 MPa whole-frame P99.9 |

Case 2b against case 2: loaded together, each foot moves 0.29 mm per 10 N instead of 0.31 mm, and the stress at the
same node count round foot 1 rises from 7.9 to 8.4 MPa (6 percent), so the four load paths interact only a little;
the jump of the whole-frame P99.9 from 7.9 to 11.8 MPa is mostly the percentile being shared by four feet. The
flat-landing speed is therefore about 1 m/s in v3.4 as in v3.3d (0.97 m/s on case 2b), with 0.7 m/s as the reading on
the whole-frame percentile. The range-loss touchdown of 1.42 to 1.47 m/s from 1.0 m is above every reading.

## 5. Mesh sensitivity

Coarse 220415 nodes against main 366420 (the v3.3d pair was 211542 against 372558; this pair is closer because the
reference mesh has to stay under the solver limit, so the spread understates the discretisation error somewhat):
displacements, stiffness and frequencies change by 0.4 to 4.7 percent (modes +0.4 to +1.1 percent, squeeze stiffness
+4.7 percent, thrust hub uz -1.8 percent, landing -1.3 percent, gap closing per N +0.7 percent); the tip-gap closing
under thrust by -4.6 percent (four motors) and -7.5 percent (one motor); P99.9 stresses by 0.3 to 5.6 percent;
single-node peaks by up to 26 percent (landing peak von Mises 22.2 against 16.5 MPa). Tab: snap force 0.442 against
0.452 N, P99.9 16.5 against 17.0 MPa.

## 6. v3.3d against v3.4

Same cases and method; the geometry changed (`cad/frame_b/CHANGES_v34.md`): r 1.0 fillets and a 1.2 mm spoke foot at
the spoke and keel roots, two cell end stops that tie the two guards on each side together, saddles cut for the pad,
a tip gap of 0.85 instead of 0.8, the seam boss, and the canopy slits to 24.0. The reference mesh went from 0.3 to
1.15 mm to 0.3 to 1.2 mm. On the coarse meshes, which have the same sizes in both versions, the changes agree with
those below to within 3.2 percentage points for displacement, stiffness and frequency and 5.4 for P99.9 stress (thrust
hub uz 0.613 to 0.413 mm, squeeze stiffness 5.65 to 6.78 N/mm, first bonded mode 71.5 to 75.3 Hz), so the geometry,
not the mesh, explains them. The geometry changes were not run one at a time, so the reasons below are the likely ones.

| Quantity | v3.3d | v3.4 | Change | Likely reason |
|---|---|---|---|---|
| Thrust hub uz, 4 motors (mm) | 0.621 | 0.420 | -32 % | end stops and root fillets stiffen the arms and the core |
| Thrust P99.9 von Mises (MPa) | 5.09 | 3.93 | -23 % | same |
| Thrust peak node von Mises (MPa) | 25.2 at the arm-3 root, underside | 7.5 on the -y end stop | -70 % | root fillets; the peak moves to where an end stop meets a guard wall |
| Tip-gap closing under full thrust, per motor (mm) | 0.053 | 0.046 | -14 % | stiffer arms; the tip stack in `params.json` still carries 0.053 |
| Landing stiffness, one foot (N/mm) | 27.0 | 32.0 | +19 % | end stops and spoke roots |
| Landing P99.9 von Mises per 10 N (MPa) | 9.46 | 7.90 | -16 % | same |
| Landing peak node per 10 N (MPa) | 24.1 | 22.2 | -8 % | the same corner, at the root of the +x +y latch arm |
| Squeeze stiffness at azimuth 0 / 120 (N/mm) | 5.47 / 5.80 | 6.48 / 9.90 | +18 % / +71 % | azimuth 120 lies next to the end stop's junction with guard 1 |
| Largest gap closing per N (mm/N) | 0.100 (azimuth 60) | 0.090 (azimuth -45) | -10 % | stiffer guard; -45 closes 5 % more (section 3) |
| Squeeze peak at the pod and spoke roots per 10 N, azimuth 0 (MPa) | 101.2 | 30.4 | -70 % | r 1.0 root fillets and the 1.2 mm spoke foot; the highest root node is now on the pod top at the keel root, (35.6, 35.2, 1.6) |
| Squeeze single-node peak von Mises per 10 N over the sweep (MPa) | 67 to 124 | 30 to 51 | | now spread over the pod roots (44 to 49 at azimuths 30 to 60), the keel foot near the guard (-45), the +y end stop's junction with guard 1 (90, 120) and the guard diamond corners |
| First elastic mode bare / bonded / free to turn (Hz) | 58.7 / 71.0 / 45.9 | 63.3 / 74.7 / 48.9 | +5 to +8 % | stiffer core |
| Second mode, cell bonded: pods in phase against the cell (Hz) | 78.6 | 96.4 | +23 % | stiffer arms and guards (root fillets, end stops) |
| Tab snap force (N per tab) | 0.64 | 0.44 | -31 % | latch slits 21.5 to 24.0, a longer tab |
| Tab P99.9 max principal / across layers (MPa) | 20.1 / 19.5 | 16.5 / 16.0 | -18 % | same |

The full list, with the percentage of each change, is `results.json`, `previous_version`.

## 7. The run of 2026-11-18

Earlier = `cad/frame_b/out/fe_v33_summary.json` (geometry v3.3 of 2026-11-18, 22.17 g, before the latch arms, cradle,
tray holes, seam relief and every v3.4 change) and `fe_canopy_tab.json`. "Its method" = the earlier loads, restraint and
measures rerun on the later geometry (`results.json`, `earlier_run`). On v3.3d that rerun reproduced the earlier
displacements, stiffness, gap closing and modes to within 1 percent, so the method explained the differences; on v3.4
it gives a stiffer frame, so the differences below come from the geometry as well as from the method.

| Quantity | 2026-11-18 | Its method on v3.3d / v3.4 | This study, v3.3d / v3.4 | Main reason for the method difference |
|---|---|---|---|---|
| Thrust hub uz, 1.05 N on motor 1 (mm) | 0.368 | 0.367 / 0.321 | 0.572 / 0.460 | earlier: four standoff tops rigid; now the saddle seats, where the cell bears |
| Thrust P99.9 max principal (MPa) | 2.4 | 2.3 / 2.2 | 2.96 / 2.46 one motor; 4.85 / 3.54 four motors | same restraint change; four motors together is the main case |
| Foot uz per 10 N (mm) | 0.119 | 0.119 / 0.103 | 0.370 / 0.312 | traction on the foot ring and the saddle restraint, against equal nodal forces and standoff tops |
| Foot P99.9 max principal per 10 N (MPa) | 3.8 | 3.9 / 3.7 | 7.07 / 6.23 | same |
| Guard stiffness (N/mm) | 4.49 | 4.49 / 5.14 | 5.47 / 6.48 at azimuth 0 | earlier: nodal forces on the lip nose; now a traction patch on the wall at the prop plane |
| Guard peak node per 10 N (MPa) | 239.4 | 194.6 / 60.3 | 155.7 / 49.6 max principal, azimuth 0 | nodal point loads on the nose against a traction patch; in v3.4 the root fillets move the peak from the arm-1 root to a diamond corner of the guard wall, (65.6, 33.2, 4.0) |
| Gap closing (mm/N) | 0.192 | 0.192 / 0.167 | 0.094 / 0.087 at azimuth 0 | the new measure removes the hub's rigid tilt and takes the blade tip against the wall |
| Modes 1 to 5, cell and board rigid on the standoffs (Hz) | 81.6, 94.2, 109.7, 117.1, 117.8 | 82.1, 94.7, 109.9, 117.2, 117.9 / 85.7, 105.2, 127.5, 128.1, 129.3 | bonded 71.0, 78.6, 105.7, 113.4, 119.7 / 74.7, 96.4, 122.8, 131.2, 132.4 | earlier: cell and board rigid on four standoff tops; now the 47 g cell on the saddles, the 3.76 g board smeared |
| Tab snap force (N per tab), P99.9 max principal (MPa) | 0.66, 19.9 | same model | 0.64, 20.1 / 0.44, 16.5 | same model; v3.4 slits |

## 8. Limits

Isotropic PLA, linear and static; no layer-wise strength, no creep, no contact between the cell and the saddles except
the two modal variants, no dynamic load (the 10 N cases are static equivalents), rotor and motor as lumped rigid masses,
modes computed only up to the eighth. The 1 mm foam pads are not modelled: a soft pad lets the cell move on its saddles
more than either modal variant allows, and its stiffness is not known. The landing cases react all the inertia at the
saddles. The squeeze patch is a 5 mm x 1.1 mm traction, not a contact with a real object. The reference mesh is
limited by this solver build (section 1). One percent of the elements have a shape quality under 0.002 (1 is a regular
tetrahedron; v3.3d 0.007), so single-node values near them are unreliable. No test data exist. Peak-node stresses are
mesh dependent and are not used as limits.
