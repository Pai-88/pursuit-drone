# Quatrefoil r3 frame: finite-element study (PURSUIT-1)

Prediction only. Nothing of this body is printed, assembled, flown or tested. Tags: (FE) CalculiX result of this
study, (calc) arithmetic on stated inputs, (spec) a CAD, data-sheet or set value, (est) an estimate. Date 2026-11-29.
Frame B's study (`sim/fe`, `sim/fe_extra`, `docs/record/notes/fe.md`, `drop_fatigue.md`) is the method base; what is
reused is named where it is used.

## 0. Summary

Linear static, modal and energy-equivalent drop analyses in CalculiX on the frame solid of the STEP, L3 mesh
(373,574 nodes) and a hub submodel (184,392 nodes). Margin = SF at the low end of the printed-PLA strength (central in
brackets), on the 0.1 mm3 hot spot; MS = SF - 1.

| Case | Governing stress (hot spot) | Where | SF low (central) | Rests on |
|---|---|---|---|---|
| Hover, 0.298 N per rotor | 4.06 MPa along layers (FE) | hub 2 rim at a spoke root (-35.0, 35.6, 1.6) | 9.6 (11.1) (calc) | thrust through the screw heads, no fillet at the spoke roots, room temperature |
| 2 g pull-up | 8.12 MPa along layers (FE) | same | 4.8 (5.5) (calc) | as hover, n = 2 |
| 3x thrust burst | 12.19 MPa along, 5.65 across, 4.35 shear (FE) | same; shear in the spokes | 3.2 (3.7) along, 3.5 (4.8) across (calc) | as hover, n = 3; blade-tip gap closes 0.074 of 0.85 mm (FE) |
| Ligaments, 0.65 mm, 3x burst | 2.26 MPa along layers, peak (FE, converged 0.3 %) | edge of a screw hole, hub top face | 17 (20) (calc) | screw-head path; a bonded base leaves 0.02 MPa |
| Ligaments, 10 N screw clamp | 3.80 MPa von Mises, -4.35 MPa across (compression) (FE) | between hole edges | 4.6 against across-layer strength used for compression (est) | clamp force 10 N per screw (est) |
| Flat drop 1 m, hard floor | 174 MPa along layers (FE) | cap-seat tab (7.7, -57.5, 15.2) | 0.22 (0.26); first damage at about 5 cm (calc) | upper bound: rigid floor, rigid cap and motors, all at peak together |
| Corner drop 1 m, 30 deg bank | 70.4 MPa across layers; 123.8 along (FE) | guard 3 wall at the tray boss; hub 3 rim | 0.28 (0.38) across, 0.32 along; first damage at 8 to 15 cm (calc) | energy method with inertia relief, rigid floor, quasi-static (24 ms contact) |

Modes (FE): first six elastic, bare 51.6 to 129.8 Hz; with the four motors as point masses 42.1 to 118.1 Hz; flight set
(payload rigid on the bosses, cap) 92.5 to 159.8 Hz. Hover rotor 28,980 rpm (calc, BEMT), 1P 483 Hz, blade pass
966 Hz. Within +/-15 %: flight set 12 modes at 1P (8 with strong hub motion, closest 484.9 Hz, +0.4 %, and 476.2 Hz,
-1.4 %) and 11 at blade pass (little hub motion); motors-only set 5 at 1P and 6 at blade pass. At the rotor_model CFD
speed (34,190 rpm, 1P 570 Hz, calc) the closest is 574.1 Hz (+0.7 %). Flagged: no rotor speed near hover is clear of
frame modes.

Mesh convergence: first mode 0.2 %, displacements 3 %, hub von Mises hot spot 0.7 %, ligament 0.3 % (section 6). The
spoke-root corner has no fillet and no converged peak.

Reading. In flight the frame has margins of 3 or more at the burst, governed by the unfilleted spoke roots on the hub
rims; the 0.65 mm ligaments carry less than a fifth of that stress and are sized by the screw clamp, not by thrust. A
1 m drop on a hard floor breaks the frame in this model in either attitude, with first damage predicted from a few
centimetres; the foam mat and the 1.0 m ceiling carry the drop case, not the frame.

## 1. Files and how to run

Tools: OpenCASCADE through FreeCAD 1.1.3's `freecadcmd` (geometry), gmsh 4.15 and CalculiX ccx 2.23 from
`/Applications/FreeCAD.app/Contents/Resources/bin/`, FreeCAD's .frd reader for VTU, ParaView 6.2.1 `pvbatch` for every
field picture, Python 3 with numpy, scipy and trimesh for decks and result reading. Two threads throughout.

    cd sim/fe_quatrefoil
    ./run_all.sh          # whole study, about 2 h 30 on two threads (est)
    ./run_all.sh post     # re-read the solver output, rebuild the numbers and the pictures

| File | Role |
|---|---|
| `extract_frame.py` | the frame solid (STEP root body `shell`) and the cap from `quatrefoil_r3_assembly.step`, OpenCASCADE; removes one 0.0008 mm sliver face (section 2.1) |
| `mesh.py` | gmsh surface mesh of the STEP faces, two 0.1 mm gaps closed, gmsh volume mesh, straight-sided C3D10; levels L1, L2, L3 |
| `cases.py` | CalculiX decks: flight (hover, 2 g, 3x burst), flat and corner drop unit and energy-equivalent cases, modal |
| `submodel.py` | hub submodel (r 14 mm about a motor axis) driven by the global result (`*SUBMODEL`), levels S1, S2, S3 |
| `post.py` | reads .frd/.dat: peaks, hot spots, regions, energy factors, tip gap, modes |
| `report.py`, `tovtu.py`, `figs.py` | .frd to VTU (FreeCAD reader), picture list, ParaView pictures in `figs/` |
| `fq_common.py` | material, geometry, masses, loads; mesh, deck and frd helpers copied from `sim/fe/fe_common.py` |

Results, decks and logs are in `work/` (large; not for git). Numbers below come from `work/post_*.json`,
`work/*_energy.json` and `work/mesh_*.json`.

## 2. Model

### 2.1 Geometry

| Item | Value | Tag |
|---|---|---|
| Source | `cad/concepts2/quatrefoil_r3/quatrefoil_r3_assembly.step`, root body `shell` (the printed frame), 498 faces | (spec) |
| Check against the print STL | OCC tessellation of the STEP solid lies within 0.036 mm of `quatrefoil_r3_frame.stl` (15,000 samples) | (calc) |
| Defeatured | one planar face 0.0008 mm wide and 22 mm long at z 13.05 by the tail (a cap-seat gap remnant), removed by OCC `BRepAlgoAPI_Defeaturing`; solid valid, one piece, OCC volume -2.2 mm3 | (calc) |
| Narrow faces kept | 58 faces under 0.13 mm wide (cap-seat gaps, tab cuts) meshed with sizes graded from 0.03 or 0.12 mm | (spec) |
| Surface mesh repair | where the lip of guards 1 and 4 meets the nose skin gmsh cannot project onto a 1.06 mm B-spline edge; two gaps of about 0.1 mm (8 open edges) closed with 2 to 4 triangles each | (FE) |
| Volume in the mesh | 18,348 / 18,370 / 18,400 mm3 (L1 / L2 / L3) against 18,571 mm3 from the CAD mass (23.028 g at 1.24 g/cm3): the faceted thin walls lose 0.9 to 1.2 % | (FE), (calc) |
| Ligament | centre hole r 1.75, screw holes r 0.9 on a 3.3 circle: 3.3 - 0.9 - 1.75 = 0.65 mm wide (calc, `r3_build.py` hub_units), 0.66 mm in the CAD wall check (`build/walls.json`), 1.6 mm tall (the hub) | (calc), (spec) |
| Print | upright on the plate (identity transform in `print/P1_frame.3mf`), 0.2 mm layers, 2 walls (0.42 / 0.45 mm lines, Arachne), 15 % gyroid; layers lie in x-y | (spec) |

Print check of the ligament (calc, from the toolpaths in `P1_frame.3mf`, `Metadata/plate_1.gcode`, motor 1, arc moves
included): every layer from z 0.2 to 1.6 lays either one outer-wall bead of 0.64 to 0.65 mm across the ligament or two
beads of 0.39 to 0.42 mm side by side; the top layer adds two gap-fill lines of 0.10 to 0.14 mm. The slicer fills the
0.65 mm section; the bead runs along the ligament (tangential to the holes), so its tension along the ligament is
taken against the along-layer strength.

### 2.2 Meshes

Quadratic tetrahedra (C3D10), straight-sided (mid-side nodes at edge mid-points, `sim/fe/fe_common.py` tet4_to_tet10).

| Mesh | Walls / hubs / spokes (mm) | Nodes | Elements | Equations | Mass in mesh (g) | Quality under 0.01 |
|---|---|---|---|---|---|---|
| L1 | 2.0 / 1.0 / 0.9 | 198,668 | 97,476 | 596,004 | 22.75 | 802 (0.82 %) |
| L2 | 1.9 / 0.7 / 0.62 | 281,273 | 143,817 | 843,819 | 22.78 | 757 (0.53 %) |
| L3 | 1.7 / 0.58 / 0.52 | 373,574 | 196,833 | 1,120,722 | 22.82 | 730 (0.37 %) |
| S1 (hub 2 submodel) | ligament 0.16 / hub 0.4 / spokes 0.4; 3.0 elements across the ligament | 51,440 | 29,560 | 154,320 | | min quality 0.11 |
| S2 (hub 2 submodel) | ligament 0.08 / hub 0.3 / spokes 0.35; 5.9 elements across the ligament | 132,877 | 82,449 | 398,631 | | min quality 0.18 |
| S3 (hub 2 submodel) | ligament 0.055 / hub 0.3 / spokes 0.35; 8.5 elements across the ligament | 184,392 | 118,910 | 553,176 | | min quality 0.17 |

All tags (FE). At walls of 2.1 mm and coarser the surface triangles of the 0.1 mm cap-seat gaps cross and gmsh's
volume mesher stops, so L1 is 2.0 mm, close to L2: the three levels differ mainly at the hubs and spokes (1.0 / 0.7 /
0.58 mm), where the peaks are. The hub 3 submodels have the same sizes (51,899 / 132,760 / 184,184 nodes).

The bundled SPOOLES solver stops with a segmentation fault above about 1.1 million equations (`sim/fe/README.md`
section 1; here a 404,673-node submodel failed the same way), so L3 is the finest global mesh this build solves.
Every wall of 0.77 mm carries one to two quadratic elements through its thickness at all three levels; the hubs and
spokes, where the peaks are, are refined from 1.0 / 0.9 mm to 0.58 / 0.52 mm. Elements with a shape quality under 0.01
(0.4 to 0.8 % of them, slivers where the lip meets the nose skin and along the narrow cap-seat faces) are left out of
every peak and hot spot, with their nodes.

### 2.3 Material and strength

| Item | Value | Tag |
|---|---|---|
| PLA in the model | E 3000 MPa, Poisson 0.35, 1.24 g/cm3, isotropic, linear (as `sim/fe`) | (est) |
| Along the layers (in-plane principal) | 39 to 54 MPa, central 45 | (est) `docs/record/notes/drop_fatigue.md` section 2 |
| Across the layers (szz) | 20 to 35 MPa, central 27 | (est) same |
| Interface shear (sqrt(syz^2 + szx^2)) | taken equal to the across-layer strength | (est) same |
| Behaviour | linear and brittle to the strength | (spec) same |

Margins below: safety factor SF = strength / stress at the low end of the range (first damage), central in brackets;
MS = SF - 1. Stress measure: the hot spot, the level exceeded in 0.1 mm3 of material (`sim/fe_extra/hotspot.py`);
single-node peaks are given beside it and sit at re-entrant corners with no fillet in the CAD (the spoke roots on the
hub rim), where they grow with refinement (section 6). For the 0.65 mm ligament the hot-spot volume is 0.01 mm3.

### 2.4 Masses (r3_cg.py with body_mass.json, 128.27 g)

| Item | Mass | Where it acts on the frame | Tag |
|---|---|---|---|
| Frame | 23.03 g in CAD; 22.75 to 22.82 g in the meshes | own elements | (spec), (FE) |
| Motor unit, each of four | 4.04 g: motor 3.45 (cylinder r 6.75, z 1.6 to 10.8), prop 0.50 (z 11.6, disc-like inertia), screws 0.09 | through the three M1.4 screw heads (flight) or a rigid base on the hub top r < 6.75 (modes, drops) | (spec) |
| Cap and tail pin | 5.80 g at (-8.2, 0.3, 22.1) | upward cap-seat faces within 0.16 mm under the cap solid, 128 mm2 | (spec), (calc) |
| Payload (tray and everything on it: packs, carrier, Matrix, XIAO, MaixCAM, camera, sensors) | 83.28 g at (1.6, 1.0, 11.9), inertia from the item positions plus box inertia of the packs, tray, MaixCAM, Matrix and carrier | the four tray-screw boss bores (19.6, 19.6) mm, M1.4 self-tappers | (calc) |

### 2.5 Rotor speed

`sim/aero_campaign/rotor_model/RESULTS.md` exists but its Gemfan section is still a placeholder (`@GEMFAN@`, 29 Nov
12:31), so the hover speed comes from the blade-element model `sim/duct_cfd/bemt_gf2015.json`: 26,066 rpm at 24.25 gf
and 36,588 rpm at 50 gf, power law between, at 30.4 gf (0.298 N): 28,980 rpm (calc), BEMT spread 26,240 to 35,210 rpm
(calc). Gemfan 2015, two blades. Cross-check: the rotor_model sweep in `rotor_model/summary.json` (written 15:13, not
yet in its RESULTS.md) gives 0.209 N at 29,000 rpm and 0.258 N at 32,000 rpm (CFD, rotorDisk); a power law through the
two (exponent 2.16) needs 34,190 rpm for 0.298 N (calc), 1P 570 Hz, blade pass 1140 Hz, inside the BEMT spread. Both
speeds are checked in 4.3.

| Point | 1P | 2P (blade pass) | Tag |
|---|---|---|---|
| Hover, 0.298 N | 483 Hz (band +/-15 %: 411 to 555) | 966 Hz (821 to 1111) | (calc) |
| 3x thrust, 0.894 N, 48,950 rpm | 816 Hz (694 to 938) | 1632 Hz (1387 to 1877) | (calc) |

## 3. Load cases and boundary conditions

Each line: what is applied, and why it is the right idealisation. All cases are linear static or linear modal in
CalculiX; inertia relief is done by hand (CalculiX 2.23 has none): every load is balanced by d'Alembert forces and a
statically determinate 3-2-1 support only removes the rigid motion; its reactions are the check.

| Case | Item | Applied | Why |
|---|---|---|---|
| 1 Flight (n = 1 hover, 2 pull-up at 2 g, 3 full-throttle burst) | rotor thrust | 0.298 n N per motor (calc, hover CFD) less the motor unit's own n g (4.04 g), as a uniform upward traction on the three screw-head annuli under the hub (r 0.9 to 1.3 about each screw, 9.4 to 10.0 mm2) | the motor pulls on its three M1.4 screws; no preload credited, so the hub bends between screws and spokes (the bonded-base bound is checked in 4.2) |
| | rotor torque | 1.47 n N mm per motor (calc: BEMT Q/T held constant), alternate senses, as tangential tractions on the two hub pins | the pins sit in holes in the motor base with 0.05 mm clearance against 0.2 mm at the screws, so they take the reaction torque |
| | air loads on the airframe | hover CFD forces scaled by 0.298/0.32 and by n: lip suction +0.0214 n N up per guard on the lip faces, spoke download -0.0118 n N per hub on the spoke faces, canopy lift on the cap seat, core lift on the payload | `docs/record/notes/cfd.md` section 6: the ducts and canopy carry 5 % of the weight in hover |
| | frame weight and inertia | n g on every element (*DLOAD GRAV) | load factor n: every mass sees thrust / weight times g |
| | cap | 5.80 g x n g down on its 128 mm2 of seats | it rests on the frame's seats (0.1 mm below it in CAD) |
| | payload | 83.28 g x n g down, split over the four boss bores by least norm about its centre (0.23 / 0.21 / 0.20 / 0.17 N at n = 1) | the tray hangs on four M1.4 self-tappers in the bosses; the split adds no stiffness (an RBE3 with equal weights) |
| | support | three bore nodes of three bosses: x y z, y z, z | 3-2-1, statically determinate; reactions 0.0045 n N (0.36 % of weight, the mesh mass deficit) |
| 2 Ligaments | submodel | hub, pins and spokes to r 14 about motor 2 (motor 3 for the corner drop), cut faces driven by the L3 displacements of the same case and step | `*SUBMODEL`; the cut is 7 mm from the hub rim, 1.4 to 1.8 spoke heights, so the cut field is settled |
| | loads | the global loads of the region; flight also with the motor rigid on the hub top (bonded base, the other bound); a 10 N clamp per screw (est) as head and base annulus tractions with the cut held | bounds on how the motor base meets the hub |
| 3 Modes | free-free | bare frame; frame with the four motor units rigid on the hub tops (six-point cylinder plus four-point prop inertia, `sim/fe/frame_cases.py` cyl_points); flight set: also the payload rigid on the four boss bores (six points with its inertia tensor) and the cap on its seat nodes | the motor base is aluminium clamped over r 6.75; a rigid payload is the stiff bound for the tray and packs |
| 4a Flat drop | floor | rigid, the whole underside z = 0 held in z (8,629 faces at L3), two in-plane nodes | the hub discs, spoke bottoms, duct rims and body underside are coplanar at z 0 in CAD; the tray's underside is also at z 0, so the payload goes to the floor through the tray, not the frame |
| | method | energy-equivalent static load (named as such): three unit cases (1 N on each motor through its rigid base; 1 N on the cap seat; 1 g on the frame). Each item is a mass on the frame's static spring, 1/2 m v^2 = 1/2 F^2 / k; the frame's own mass is taken in its 1 g shape. The three peaks are then applied together and solved again | a static equivalent of a rigid impact; items stopping at different instants are summed, an upper bound |
| 4b Corner drop | contact | 30 deg bank, guard 1 low: first contact on the outer bottom edge of guard 1 at (59.0, 59.8, 0); 1 N along the floor normal (-0.354, -0.354, 0.866) on the 5 nodes within 0.15 mm of the lowest point | the bottom outer edge of a guard meets the floor first at any bank below 82 deg (calc from the mesh: the lip stands 1.9 mm proud of it at z 14.8); a lip-first hit needs a near edge-on attitude, as against a wall |
| | method | energy-equivalent static load with inertia relief (named as such, the energy method of `sim/fe_extra/drop_energy.py`): the 1 N case balanced by every mass for the rigid-body deceleration a = F/M, alpha = I^-1 (r x F) (frame by consistent nodal weights, motors, cap, payload); compliance c = 2 U / F^2 from its strain energy; effective mass at the contact m_eff = 1 / (1/M + (r x n).I^-1.(r x n)); peak force F = v sqrt(m_eff / c); that load solved again | the contact spring (the guard ring, 0.46 N/mm) is far softer than the hubs and spokes, so the impact lasts about 24 ms and the motor-on-spoke modes (over 90 Hz) follow it quasi-statically |
| | support | 3-2-1 on three underside nodes of the body | reactions 1e-6 N per N of contact (balance check) |

## 4. Results

### 4.1 Flight: hover, 2 g, 3x burst (L3 mesh)

Hot spots (0.1 mm3) and single-node peaks by region, L3 (FE). Hover is n = 1; the 2 g pull-up and the 3x burst are
the same linear model at n = 2 and 3 (solved as their own steps; every number scales with n to 0.1 %).

| Region | Hover: von Mises hot / peak (MPa) | Hover: along layers hot | Hover: across layers hot | Hover: interface shear hot | 3x burst: along / across / shear hot (MPa) |
|---|---|---|---|---|---|
| Hub rim at the spoke roots (r 7.0, z 1.6) | 3.71 / 4.76 | 4.06 | 1.88 | 1.35 | 12.19 / 5.65 / 4.06 |
| Spokes | 3.18 / 3.65 | 2.98 | 0.72 | 1.44 | 8.95 / 2.15 / 4.31 |
| Duct wall | 1.28 / 1.28 | 1.30 | 1.09 | 0.62 | 3.89 / 3.28 / 1.85 |
| Duct lip | 0.67 / 1.03 | 0.69 | 0.37 | 0.22 | 2.06 / 1.10 / 0.65 |
| Tray-screw bosses | 0.43 / 0.55 | 0.60 | 0.43 | 0.24 | 1.79 / 1.30 / 0.71 |
| Body | 1.39 / 1.39 | 1.44 | 0.61 | 0.52 | 4.33 / 1.82 / 1.57 |
| Upper body and cap seat | 1.33 / 4.17 | 1.35 | 0.83 | 0.41 | 4.04 / 2.48 / 1.24 |

Where: the highest along-layer hot spot is on the top face of hub 2's rim at the root of a spoke, (-35.0, 35.6, 1.6);
the single-node peak (4.80 MPa hover, 14.39 burst) is the re-entrant corner where the 0.62 mm spoke rises from the
1.6 mm disc with no fillet. The submodel of hub 2 (section 4.2) gives 3.13 MPa along the layers there at hover and
9.38 MPa at the burst (S3 hot spots); the larger global values are used for the margins.

| Load factor | Along layers: hot (MPa), SF low (central) | Across layers: hot, SF | Interface shear: hot, SF | Hub rise relative to the bosses (mm) | Blade-tip gap closing, largest (mm) |
|---|---|---|---|---|---|
| Hover, n = 1 | 4.06, SF 9.6 (11.1) | 1.88, SF 10.6 (14.4) | 1.45, SF 13.8 (18.6) | 0.12 / 0.26 / 0.20 / 0.12 (motors 1 to 4) | 0.025 |
| 2 g pull-up, n = 2 | 8.12, SF 4.8 (5.5) | 3.77, SF 5.3 (7.2) | 2.90, SF 6.9 (9.3) | 0.25 / 0.51 / 0.41 / 0.24 | 0.049 |
| 3x burst, n = 3 | 12.19, SF 3.2 (3.7) | 5.65, SF 3.5 (4.8) | 4.35, SF 4.6 (6.2) | 0.37 / 0.77 / 0.61 / 0.35 | 0.074 |

All (FE) for stresses and deflections, (calc) for SF. Against single-node peaks the burst SF would be 2.7 along and
3.1 across. The nominal tip gap is 0.85 mm (spec: throat r 26.25 less blade r 25.4); the burst closes 9 % of it.
Largest displacement relative to the 3-2-1 support 0.45 / 0.90 / 1.34 mm (FE). Support reactions 0.0045 n N
(FE), 0.36 % of the weight: the mesh is 0.21 g lighter than CAD and the thrust is the CAD-mass value.
Rests on: thrust through the screw heads with no preload, isotropic PLA at room temperature, no fillet at the spoke
roots, the payload as a load split over the bosses (no stiffening from the tray), quasi-static loads (no rotor
vibration, section 4.3).

### 4.2 Motor-mount ligaments (submodel)

Submodel of hub 2 (hub 3 for the corner drop), S3 mesh: 8.5 elements across the 0.65 mm ligament, driven by the L3
result of the same case. The three ligaments are numbered by their screw (screw 1 at the motor diagonal + 45 deg,
then + 165 and + 285 deg). Peak = highest node in the ligament (converged to 0.3 % from S2 to S3 in flight, section 6);
hot = level exceeded in 0.01 mm3. All (FE); SF (calc) against the low end of the strength, central in brackets.

| Case | Along layers: peak (hot) MPa | Across layers szz: peak | Interface shear: peak | von Mises peak (hot) | Highest ligament | SF |
|---|---|---|---|---|---|---|
| Hover, thrust through the screw heads | 0.75 (0.59) | 0.03 | 0.07 | 0.75 (0.58) | screw 3 | 52 (60) along |
| Hover, motor base bonded to the hub (bound) | 0.02 | 0.04 | 0.02 | 0.05 | screw 2 | over 400 |
| 3x burst, thrust through the screw heads | 2.26 (1.76) | 0.09 | 0.20 | 2.26 (1.73) | screw 3 | 17 (20) along; 100 shear |
| Screw clamp, 10 N per screw (est), no flight load | 1.61 (1.35) | -4.35 (compression) | 0.97 | 3.80 (3.68) | screw 1 | 24 along; 20 / 4.35 = 4.6 against across-layer strength used for compression (est) |
| Flat drop, 1 m, energy-equivalent upper bound (motor 5.0 kN on the hub) | 13.1 (0.4) | -124.7 peak, -36.9 hot (compression) | 40.5 (10.7) | 89.6 (44.9) | screw 1 | in tension 3.0 along (peak); in compression the hot von Mises 44.9 exceeds the 39 MPa along-layer strength used as a proxy: SF 0.87 |
| Corner drop, 1 m, energy-equivalent (hub 3) | 0.63 (0.27) | 1.16 | 0.41 | 0.92 (0.44) | screw 2 | 17 across |

Reading. In flight the ligament is lightly loaded: the thrust enters at the screw heads, whose annuli (r 0.9 to 1.3
about each screw) only graze the ligament, and the hub bends between the screw circle and the spoke roots; the
ligament sits inside the screw circle where the bending moment is small. Its peak is a hoop stress at the edge of the
screw hole on the hub's top face (z 1.6). The governing stress at hub 2 is at the spoke roots on the rim
(section 4.1), about 5 times the ligament's as hot spots (9.4 against 1.8 MPa in the burst) and 8 times as
single-node peaks. A bonded motor base carries the thrust across the whole hub top and leaves the ligament almost
unloaded (0.02 MPa), so the two bounds bracket the real joint. The screw clamp is the larger ligament load in service
(3.8 MPa von Mises at 10 N per screw, est): the clamp, not the thrust, sizes the ligament, and its compression across
the layers is the measure to watch if the screws are tightened hard. In a flat drop on a rigid floor with a rigid motor
the hub disc is crushed between motor and floor: the ligament's tension is small but its compression reaches 37 MPa
hot (FE); this case is an upper bound with no compliance of floor, motor or soles (section 4.4).
Print: the slicer lays one 0.64 to 0.65 mm bead or two 0.4 mm beads across the ligament in every layer (section
2.1); a bead runs along the ligament, so the along-layer strength applies to its hoop stress.

### 4.3 Modes against the rotor

Free-free, L3, CalculiX *FREQUENCY (Lanczos). Six rigid-body modes at 0.000 to 0.020 Hz in every set (FE).
Mode-shape pictures in section 5. "Hub share" = largest displacement of any hub divided by the largest displacement
of the mode: 1 means a hub moves as much as anything, so a rotor force at that hub drives the mode.

First six elastic modes (FE):

| Set | Mass | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Bare frame | 22.8 g | 51.6 | 54.7 | 108.8 | 110.5 | 113.2 | 129.8 Hz |
| Frame with the four motor units as point masses (rigid on the hub tops) | 39.0 g | 42.1 | 44.9 | 81.5 | 98.3 | 99.5 | 118.1 Hz |
| Flight set: + payload rigid on the bosses + cap on its seats | 128.1 g | 92.5 | 104.6 | 107.0 | 119.7 | 151.2 | 159.8 Hz |

Shapes (figures, section 5): in the bare and motors-only sets the first two are the four guards flapping out of plane
about the core in opposite pairs (a saddle), the outboard rims moving most; the payload tied to the four bosses stiffens the core and lifts
the first mode to 92.5 Hz in the flight set (a stiff bound: the tray is held as rigid). With the motors on, a family of
modes in which the hubs and spokes move most (hub share 0.93 to 0.98) sits at 335.8 to 361.0 Hz in the motors-only
set and spreads to 219.9 to 355.0 Hz in the flight set, coupled with the guards.

Rotor bands (calc, section 2.5): hover 1P 483 Hz (+/-15 %: 411 to 555), blade pass 966 Hz (821 to 1111); 3x thrust
1P 816 Hz (694 to 938), blade pass 1632 Hz (1387 to 1877). Computed range: bare to 625 Hz (30 modes), motors-only to
3167 Hz (110 modes), flight set to 1141 Hz (60 modes).

| Set | Modes in hover 1P band (411 to 555 Hz) | of which hub share 0.6 or more | In hover blade-pass band (821 to 1111 Hz) | In 3x 1P band | In 3x blade-pass band |
|---|---|---|---|---|---|
| Bare | 6: 451.5 to 550.0 Hz | 5 (0.64 to 0.90; the hubs ride on the guard-wall modes) | 0 (not computed above 625 Hz) | not computed | not computed |
| Motors-only | 5: 441.0, 508.8, 510.7, 534.4, 539.9 Hz | all 5 (0.65 to 0.88) | 6, hub share 0.06 to 0.33 | 4, hub share 0.10 to 0.22 | 11, hub share 0.04 to 0.30 |
| Flight set | 12: 413.5 to 553.5 Hz | 8: 413.5, 433.4, 464.0, 476.2, 484.9, 517.4, 533.2, 553.5 Hz | 11: 861.1 to 1104.9 Hz, hub share 0.03 to 0.26 | 5: 757.1 to 923.8 Hz, hub share 0.03 to 0.26 | above the computed range |

Flags (FE frequencies against the calc rotor speed):
- Flight set, hover 1P: mode 35 at 484.9 Hz (+0.4 % of 483 Hz; guard 3's lip and hub 3, hub share 0.76), mode 33 at
  476.2 Hz (-1.4 %; body skin over guard 1, hub 2 share 0.85), mode 32 at 464.0 Hz (-3.9 %; guard 2's lip, hub 3
  share 0.96). Unbalance of a rotor at hover drives these directly at the hub. With the BEMT spread of the hover speed
  (437 to 587 Hz, calc) every mode from 413 to 553 Hz can coincide.
- At the rotor_model speed (34,190 rpm, 1P 570 Hz, band 484 to 655 Hz): flight set 11 modes, closest mode 42 at
  574.1 Hz (+0.7 %, hub share 0.85), then 41 at 555.8 Hz (-2.5 %, 0.67); blade pass 1140 Hz (969 to 1311 Hz): 9 modes
  of the flight set to 1141 Hz, hub share 0.10 or less; motors-only set 11 modes at 1P (hub share 0.35 to 0.92) and
  10 at blade pass (0.06 to 0.33).
- Flight set, hover blade pass: 11 modes from 861 to 1105 Hz, body-skin and lip modes with little hub motion
  (share 0.26 or less): driven by the blade-tip pressure on the throat wall rather than at the hub.
- Motors-only, hover 1P: 441.0 to 539.9 Hz, five modes, hub share 0.65 to 0.88.
- The spectrum is dense (one mode every 10 to 30 Hz from 400 Hz up) so no rotor speed in the throttle range is clear of
  frame modes; the question is response amplitude, which needs the unbalance, the duct pressure field and damping (not
  modelled).

Mesh check: the first motors-only mode is 42.23 / 42.18 / 42.09 Hz on L1 / L2 / L3 (section 6).

### 4.4 Drops from 1 m (4.43 m/s, calc)

Both drops are energy-equivalent static loads (section 3), linear and with a rigid floor. Stresses scale with the
impact speed, so each hot spot also gives the speed and height of first damage: v1 = 4.43 m/s x strength / stress,
h1 = v1^2 / (2 g) (calc). The contact zone (3 mm about the held nodes of the corner case) and the slivers are left
out of the hot spots.

Corner first (30 deg bank, guard 1's outer bottom edge), inertia relief:

| Quantity | Value | Tag |
|---|---|---|
| Contact compliance along the floor normal, whole aircraft in d'Alembert balance | 2.18 mm/N (0.46 N/mm): the guard ring bends in | (FE) |
| Effective mass at the contact | 26.5 g of 128.1 g (the aircraft turns about its centre of mass) | (calc) |
| Peak contact force at 4.43 m/s | 15.4 N; linear deflection 34 mm, far past where the ring would touch the hub and the floor | (calc) |
| Along layers, hot | 123.8 MPa, rim of hub 3 at a spoke root, (-47.0, -38.0, 1.6) (the far motor's inertia); submodel S3 106.2 MPa | (FE) |
| Across layers, hot | 70.4 MPa, guard 3's wall where it meets the tray boss at (-19.6, -19.6), z 4.7 | (FE) |
| Interface shear, hot | 47.0 MPa, spokes of hub 3 | (FE) |
| von Mises, hot / peak | 132.8 / 229.7 MPa, spoke root of hub 3 | (FE) |
| SF at 1 m (low strength) | along 0.32, across 0.28, shear 0.43 | (calc) |
| First damage | across layers at 1.26 m/s, 8 cm drop (14.7 cm on the central 27 MPa); along layers at 1.40 m/s, 10 cm | (calc) |
| Blade-tip gap | closes 1.52 mm at guard 3 at 15.4 N: the 0.85 mm gap closes at 8.6 N, a 2.47 m/s (31 cm) drop with the rotors turning | (FE), (calc) |
| Ligaments (hub 3) | 1.2 MPa or less | (FE) |

Flat (rigid floor under the whole underside, upper bound):

| Item | Stiffness (unit case) | Peak force at 4.43 m/s | Its own governing hot spot | Tag |
|---|---|---|---|---|
| Each motor unit (4.04 g) on a rigid base over the 1.6 mm hub disc | 316,000 to 319,000 N/mm | 5.0 kN | hub rims at the spoke roots: across-layer compression -89.9 MPa, along-layer tension 42.2 MPa | (FE), (calc) |
| Cap (5.80 g) on its seats | 861 N/mm | 313 N | cap-seat tab at y -57.5, z 15.2: along layers 127.1 MPa | (FE), (calc) |
| Frame's own mass (22.8 g), its 1 g shape | 0.57 nJ strain energy at 1 g | 19,800 g | nose top skin (57, 1, 22): along layers 99.6 MPa | (FE), (calc) |
| All three together (solved as one case) | | | cap-seat tab (7.7, -57.5, 15.2): along 174.0 MPa hot (cap 127, frame 47 at that point); across 61.7 tension, -116.1 compression; von Mises 148.4 hot, 153.9 peak | (FE) |

SF at 1 m (low strength): along layers 0.22, across 0.32 in tension. First damage (calc): along layers at 0.99 m/s, a
5 cm drop (6.7 cm on the central 45 MPa), driven by the cap on its seat tabs; the frame's own mass alone reaches the
along-layer strength at 1.73 m/s (15 cm). The motor numbers come from a rigid motor stopped by 1.6 mm of PLA on a rigid
floor. For scale, the elastic stress wave of PLA striking a rigid wall at 4.43 m/s is v sqrt(E rho) = 8.5 MPa (calc);
the 37 to 90 MPa compressions at the hubs come from treating the motor and floor as rigid. The real floor,
the motor's own compliance, the 5 mm soles and the 1 mm screw heads under the hub (est) all lower these numbers;
none is modelled.

Rests on: linear elastic PLA to the strength (brittle), rigid floor, no rebound or crush energy, items at their peaks
together (flat), the payload carried by the tray onto the floor (flat) or as a rigid body on the bosses (corner, its
inertia then loads the bosses: 0.79 N per N of contact at boss (+,+), section 3).

## 5. Figures

All pictures: ParaView 6.2.1 (`figs.py`) from CalculiX results read by FreeCAD's .frd reader; white ground, Viridis
colour map, the same camera for each kind of view (`iso` for the whole frame, `hub2`/`hub3` for a hub, `lig2`/`lig3`
for the ligaments). Deformed shapes are drawn over the undeformed outline (thin grey edges); the scale factor is
given per picture. Von Mises in MPa. Where a single-node peak sits at a re-entrant corner the colour scale is capped
at the 0.1 mm3 hot spot and the peak node is marked with a black sphere and its value.

| File | Caption |
|---|---|
| `figs/bc_flight.png` | Loads and supports, case 1 hover (n = 1): thrust 0.256 N per hub on the screw heads (arrows up), payload 0.81 N on the four boss bores and cap 0.032 N on its seats (arrows down), red boxes the 3-2-1 support on three boss bores; frame weight as body load (not drawn); torque on the pins and air loads (section 3) not drawn |
| `figs/mesh_global_hub2.png` | L3 mesh at hub 2 (0.58 mm on the hub, 0.52 mm on the spokes), elements cut by a 32 mm box about the motor axis |
| `figs/mesh_sub_ligament.png` | S3 submodel mesh of hub 2 at the three ligaments: 0.055 mm elements, 8.5 across the 0.65 mm ligament |
| `figs/vm_hover.png` | Von Mises, case 1 hover (L3). Deformation x 10. Colour capped at the hot spot 3.72 MPa; peak node 4.76 MPa on hub 2's rim at a spoke root, (-39.0, 47.1, 1.6) |
| `figs/vm_hover_hub2.png` | As above, hub 2 close-up, deformation x 10 |
| `figs/vm_burst.png` | Von Mises, 3x thrust burst (L3). Deformation x 2. Colour capped at the hot spot 11.15 MPa; peak node 14.28 MPa, same corner |
| `figs/vm_burst_hub2.png` | As above, hub 2 close-up, deformation x 2 |
| `figs/vm_flat_eq.png` | Von Mises, 1 m flat drop, energy-equivalent static load, rigid floor (upper bound). Deformation x 0.2. Colour capped at the hot spot 148 MPa; peak node 154 MPa at the cap-seat tab (-7.7, 57.5, 15.2) |
| `figs/vm_corner_eq.png` | Von Mises, 1 m corner drop, 30 deg bank, guard 1 first, energy-equivalent static load with inertia relief. Deformation x 0.1. Colour capped at the hot spot 133 MPa; peak node 230 MPa at hub 3's rim, (-38.0, -47.0, 1.6) |
| `figs/vm_corner_eq_hub3.png` | As above, hub 3 close-up, deformation x 0.1 |
| `figs/vm_ligament_burst.png` | Von Mises in the hub 2 submodel (S3), 3x burst, undeformed. Ligament peak 2.26 MPa at the edge of the screw-3 hole on the top face; the spoke roots exceed the colour range |
| `figs/vm_ligament_flat.png` | Von Mises in the hub 2 submodel (S3), 1 m flat drop upper bound, undeformed: the hub crushed between the rigid motor base and the floor |
| `figs/vm_ligament_corner.png` | Von Mises in the hub 3 submodel (S3), 1 m corner drop, undeformed: ligaments under 1 MPa; the spoke roots carry the far motor's inertia |
| `figs/mode_modal_bare_07.png` | Bare frame, free-free, mode 7: 51.6 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.57 |
| `figs/mode_modal_bare_08.png` | Bare frame, free-free, mode 8: 54.7 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.65 |
| `figs/mode_modal_bare_09.png` | Bare frame, free-free, mode 9: 108.8 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: tray boss near motor 2; hub share 0.66 |
| `figs/mode_modal_bare_10.png` | Bare frame, free-free, mode 10: 110.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 3; hub share 0.57 |
| `figs/mode_modal_bare_11.png` | Bare frame, free-free, mode 11: 113.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 3; hub share 0.51 |
| `figs/mode_modal_bare_12.png` | Bare frame, free-free, mode 12: 129.8 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 3; hub share 0.41 |
| `figs/mode_modal_motors110_07.png` | Frame with motor point masses, free-free, mode 7: 42.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.58 |
| `figs/mode_modal_motors110_08.png` | Frame with motor point masses, free-free, mode 8: 44.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.69 |
| `figs/mode_modal_motors110_09.png` | Frame with motor point masses, free-free, mode 9: 81.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 1; hub share 0.87 |
| `figs/mode_modal_motors110_10.png` | Frame with motor point masses, free-free, mode 10: 98.3 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: tray boss near motor 2; hub share 0.56 |
| `figs/mode_modal_motors110_11.png` | Frame with motor point masses, free-free, mode 11: 99.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 3; hub share 0.34 |
| `figs/mode_modal_motors110_12.png` | Frame with motor point masses, free-free, mode 12: 118.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: tray boss near motor 1; hub share 0.57 |
| `figs/mode_modal_full_07.png` | Flight set, free-free, mode 7: 92.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 1; hub share 0.54 |
| `figs/mode_modal_full_08.png` | Flight set, free-free, mode 8: 104.6 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.40 |
| `figs/mode_modal_full_09.png` | Flight set, free-free, mode 9: 107.0 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 3; hub share 0.51 |
| `figs/mode_modal_full_10.png` | Flight set, free-free, mode 10: 119.7 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 1; hub share 0.44 |
| `figs/mode_modal_full_29.png` | Flight set, free-free, mode 29: 413.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 1; hub share 0.65 |
| `figs/mode_modal_full_30.png` | Flight set, free-free, mode 30: 433.4 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 2; hub share 0.69 |
| `figs/mode_modal_full_32.png` | Flight set, free-free, mode 32: 464.0 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 2; hub share 0.96 |
| `figs/mode_modal_full_33.png` | Flight set, free-free, mode 33: 476.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: body near motor 1; hub share 0.85 |
| `figs/mode_modal_full_35.png` | Flight set, free-free, mode 35: 484.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 3; hub share 0.76 |
| `figs/mode_modal_full_37.png` | Flight set, free-free, mode 37: 517.4 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.61 |
| `figs/mode_modal_full_38.png` | Flight set, free-free, mode 38: 533.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 3; hub share 0.70 |
| `figs/mode_modal_full_40.png` | Flight set, free-free, mode 40: 553.5 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: body near motor 4; hub share 0.68 |

## 6. Mesh convergence

Global meshes L1 / L2 / L3 (198,668 / 281,273 / 373,574 nodes), case 1 (hover) and the motors-only modes (FE):

| Quantity (case 1, hover) | L1 | L2 | L3 | L1 to L2 | L2 to L3 |
|---|---|---|---|---|---|
| Hub rim, along layers, hot (MPa) | 3.38 | 3.78 | 4.06 | +11.8 % | +7.3 % |
| Hub rim, von Mises, hot (MPa) | 3.57 | 3.74 | 3.71 | +4.6 % | -0.7 % |
| Hub rim, von Mises, single-node peak (MPa) | 3.66 | 4.52 | 4.76 | +23.5 % | +5.3 % |
| Hub rim, across layers, hot (MPa) | 1.21 | 1.46 | 1.88 | +21.1 % | +28.8 % |
| Spokes, von Mises, hot (MPa) | 2.50 | 2.74 | 3.18 | +9.5 % | +16.2 % |
| Duct wall, von Mises, hot (MPa) | 1.26 | 1.30 | 1.28 | +2.8 % | -1.3 % |
| Hub 2 rise relative to the bosses (mm) | 0.2568 | 0.2501 | 0.2557 | -2.6 % | +2.2 % |
| Largest displacement (mm) | 0.4502 | 0.4356 | 0.4473 | -3.2 % | +2.7 % |
| Tip-gap closing, largest (mm) | 0.0253 | 0.0255 | 0.0247 | +0.6 % | -3.2 % |
| First elastic mode, motors-only (Hz) | 42.23 | 42.18 | 42.09 | -0.1 % | -0.2 % |
| Sixth elastic mode, motors-only (Hz) | 118.62 | 118.37 | 118.10 | -0.2 % | -0.2 % |
| Fortieth mode, motors-only (Hz) | 555.87 | 548.23 | 539.89 | -1.4 % | -1.5 % |

Hub submodels S1 / S2 / S3 (3.0 / 5.9 / 8.5 elements across the ligament), driven by the L3 results (FE):

| Quantity (submodel, MPa) | S1 | S2 | S3 | S1 to S2 | S2 to S3 |
|---|---|---|---|---|---|
| Ligament, hover, along layers, peak | 0.757 | 0.756 | 0.754 | -0.2 % | -0.3 % |
| Ligament, 3x burst, along layers, peak | 2.271 | 2.267 | 2.261 | -0.2 % | -0.3 % |
| Ligament, 3x burst, along layers, hot 0.01 mm3 | 1.857 | 1.761 | 1.759 | -5.1 % | -0.1 % |
| Ligament, 10 N clamp, von Mises, peak | 4.121 | 3.765 | 3.804 | -8.7 % | +1.0 % |
| Ligament, 10 N clamp, across layers, most compressive | -4.787 | -4.313 | -4.353 | +9.9 % | -0.9 % |
| Ligament, flat drop, von Mises, hot 0.01 mm3 | 46.636 | 45.253 | 44.859 | -3.0 % | -0.9 % |
| Ligament, flat drop, von Mises, single-node peak | 64.305 | 81.764 | 89.558 | +27.1 % | +9.5 % |
| Ligament, corner drop (hub 3), across layers, peak | 0.916 | 1.211 | 1.158 | +32.2 % | -4.4 % |
| Hub 2 rim, 3x burst, along layers, hot 0.1 mm3 | 9.951 | 8.484 | 9.383 | -14.7 % | +10.6 % |
| Hub 2 rim, 3x burst, along layers, single-node peak | 18.601 | 17.738 | 17.631 | -4.6 % | -0.6 % |
| Hub 3 rim, corner drop, along layers, hot 0.1 mm3 | 107.704 | 115.000 | 106.174 | +6.8 % | -7.7 % |

Reading. Displacements, the tip gap and the low modes are settled to 3 % (the first mode to 0.2 %); modes near 540 Hz
still move 1.5 % per level, so the band flags of 4.3 carry about +/-3 % (small against the +/-15 % bands). The
ligament is converged: 0.3 % on the flight peaks, 1 % on the clamp, 0.9 % on the flat-drop hot spot (its single-node
peak keeps rising, it sits where the rigid motor base meets the hole edge). The spoke-root corner on the hub rim is not:
its global along-layer hot spot still rises 7 % (L2 to L3) and its across-layer hot spot 29 %, and in the submodel the
hot spot scatters by 11 % between levels while its single-node peak settles (-0.6 %). That corner has no fillet, so a
peak there has no converged value; the margins of 4.1 use the global L3 hot spot, which is above the submodel's
(12.2 against 9.4 MPa along the layers in the burst, 5.65 against 2.7 across). The SPOOLES limit (section 2.2) stops
a finer global mesh.

## 7. Limits and open risks

1. Hard-floor drops are the governing case, by a wide margin. Every linear hot spot of both 1 m drops is several times
   the printed-PLA strength (section 4.4); first damage is predicted at drop heights of centimetres. The frame alone
   does not set the outcome of a drop: the foam soles (5 mm or more, DECISIONS section 4; positions not drawn in r3),
   the floor, the cap shell's own flexibility and crushing at the contact are outside this model. The 1.0 m ceiling
   and the foam-mat rule of BUILD.md rest on this. A drop test of a spare frame on the mat is the open check.
2. Spoke roots on the hub rim. The spokes are 0.38 to 0.62 mm aerofoil blades joined to the 1.6 mm hub disc with no
   fillet; the flight and corner-drop peaks sit at that re-entrant corner (r 6.96 to 7.05 about the motor axis, z 1.6),
   where the single-node peak grows with refinement and only the hot spot settles (section 6). A fillet of r 0.3 to 0.5
   mm at the spoke roots is the obvious change; it is not modelled.
3. The far motors in a corner drop. With guard 1 struck, the aircraft's angular deceleration loads hub 3 and its
   spokes through the motor's and prop's inertia; that hub, not the struck guard, carries the in-plane peak.
4. Flat-drop numbers are an upper bound with no physical compliance: 5.0 kN per motor through the hub (calc) comes from
   a rigid motor on a rigid floor over a 1.6 mm PLA disc. The M1.4 pan heads also stand about 1 mm (est) below the hub
   and would meet a hard floor first; they are not in the model.
5. Ligaments: the 0.65 mm ligament is not where flight stress concentrates (2.3 MPa in a 3x burst, FE); a screw
   clamp of 10 N (est) puts 3.7 MPa von Mises and 4.3 MPa compression across the layers in it; a flat landing with
   a rigid motor crushes it with the whole hub. No screw torque is specified for the motor screws; creep of PLA under the
   clamp is not modelled.
6. Modes. The frame's spectrum is dense: 12 elastic modes of the flight set fall inside +/-15 % of the hover 1P and 11
   inside the blade-pass band, mostly duct-wall, lip and body-skin modes (section 4.3). Which of them a rotor drives
   depends on the unbalance, the blade-tip pressure on the duct wall and damping, none of which is modelled. A
   tap test of the printed frame and the blackbox gyro spectrum in the tethered hover are the checks.
7. Model limits: isotropic, linear, static (no layer-wise stiffness, no creep, no temperature; PLA loses about a third
   of its strength by 40 C, drop_fatigue.md section 2); the frame mesh is 0.9 to 1.2 % light against CAD; the payload
   is a rigid body on the bosses in the modal and drop cases (stiff bound) and a load split in flight; the screw
   threads in the bosses are a uniform traction on the pilot bore; the cap is a mass on its seats, not a shell; the
   hover rotor speed is the BEMT value, with the rotor_model CFD sweep (not yet in its RESULTS.md) as the cross-check; for the flight set, 2P at 3x thrust (1387 to
   1877 Hz) lies above the highest computed mode (1141 Hz).
8. Elements of quality under 0.01 (0.4 % at L3) sit where the lip meets the nose skin and along narrow cap-seat
   faces; they are excluded from every peak. Two 0.1 mm surface gaps were closed there by the fill step of mesh.py.
