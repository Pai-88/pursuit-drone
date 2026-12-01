# Drop to failure and fatigue of the motor arms, PURSUIT-1 printed frame

Finite-element study of the PLA frame (v3.4 geometry, `cad/frame_b/out/frame_only.step`) carrying the whole 110.2 g
aircraft. Prediction only: nothing is built, dropped or flown. Tags: (spec) set, drawn or data-sheet value; (calc) hand
or script calculation from tagged inputs; (est) estimate or assumption, with its basis; (sim) this study's CalculiX
result or another simulation of this project. Code and run order: `sim/fe_extra/README.md` (`run_all.sh`). Pictures:
`docs/record/fig/drop_speed`, `drop_field`, `drop_ladder`, `fat_sn`, `fat_goodman`, `fat_life_temp` (PDF and PNG).
The static and modal study of the bare frame is `docs/record/notes/fe.md` (sim/fe); this study reads it and writes
nothing there. Date 2026-11-22.

## 1. Summary

| Attitude (hard floor) | First yield | First crack | Crack near certain | Governing spot and direction |
|---|---|---|---|---|
| Flat, four feet | 0.47 to 0.54 m/s, 1.1 to 1.5 cm | 0.62 to 0.74 m/s, 2.0 to 2.8 cm | 0.74 to 0.95 m/s, 2.8 to 4.6 cm | end-stop junction with the guard wall, across the layers (dynamic model and direct integration); rib top meeting the guard wall over each foot, in-plane (energy method) |
| One guard first, 10 deg bank: the guard impact | 1.04 to 1.15 m/s, 5.5 to 6.7 cm | 1.40 to 1.55 m/s, 10 to 12 cm | 1.81 to 2.01 m/s, 17 to 20 cm | end-stop junction, across; the feet that land after the turn crack first (finding 4) |
| Corner first, centre of mass above the struck guard | 0.29 to 0.34 m/s, 0.4 to 0.6 cm | 0.39 to 0.46 m/s, 0.8 to 1.1 cm | 0.50 to 0.60 m/s, 1.3 to 1.8 cm | the struck guard's wall where a spoke meets it, 60 deg round from the struck point, across |
| Nose first, centre of mass above the nose edge | 0.35 to 0.36 m/s, 0.6 to 0.7 cm | 0.48 to 0.49 m/s, 1.2 cm | 0.62 to 0.63 m/s, 2.0 cm | end-stop junction with guard 4, across |

Ranges: energy method to dynamic model (sections 3 and 4; for the flat drop also the direct time integration of section
4.3), at the low, central and high end of the cited strength (section 2). Drop height = v^2 / (2 g). The range-loss
touchdown of D-18 (1.42 to 1.47 m/s from the 1.0 m ceiling, 1.10 to 1.14 m/s from 0.5 m, sim, `notes/sil.md`) is about
twice the predicted flat-drop crack speed: on a hard floor both ceilings crack the frame by this prediction.

Fatigue of the arms (motor 1, the four alike), props balanced to G 6.3, damping ratio 0.02, design S-N curve (90 %
survival), Goodman, 19-minute flights: spoke roots 1.1e5 flights at room temperature, margin 2.3 on stress at 1000
flights; arm roots 1.3e8 flights, margin 8.5. The spoke roots govern, at the inner end of the keel where it meets the
pod top beside the motor base, in-plane; 99.9 % of their damage comes from the rotor's once-per-revolution unbalance
force crossing the rocking modes of the motor pods (575 to 586 Hz) between hover (430 to 470 Hz) and the 0.70 output
limit (about 620 Hz). A G 16 prop cuts the life to 630 flights, a G 40 prop to 4. With the motor mount at 45 C the
life is 1000 flights, at 50 C 3 flights (strength of printed PLA near its glass transition).

## 2. Inputs

| Input | Value | Tag and source |
|---|---|---|
| Frame geometry | v3.4, `frame_only.step`; mesh 0.3 to 1.2 mm C3D10, 366 395 nodes, 181 083 elements, 19 006.8 mm3, 23.57 g (sim/fe's mesh: 366 420 nodes, 19 006.7 mm3) | (spec) CAD, (sim) |
| Mesh setting | the reference size of sim/fe; the bundled SPOOLES stops on finer meshes of this frame | (spec) sim/fe/README.md section 1 |
| Material in the model | PLA, E 3000 MPa, Poisson 0.35, 1.24 g/cm3, isotropic, linear; Bambu PLA Basic lists E 2680 MPa in X-Y and 2160 in Z | (est) as sim/fe; (spec) Bambu Lab PLA Basic technical data sheet V2.0 |
| Print | Bambu P1S, PLA Basic, 0.2 mm layers, three walls (0.42 and 0.45 mm lines), 4 top and 3 bottom shell layers (the 1.6 mm plate prints solid), 20 % gyroid only in thick features, 220 C nozzle, flat on the plate | (spec) `cad/frame_b/print_ready/PLATE_2_frame.3mf`, docs/BUILD.md section 0 |
| In-plane tensile strength | 39 to 54 MPa, central 45: 39 +- 2 (Bambu, X-Y, annealed specimens); 41.9 to 53.9 (flat, beads along the load, as printed); 40.9 to 42.9 (flat, +-45 deg rasters) | (est) range from Bambu TDS V2.0; von Windheim et al., Rapid Prototyping J. 27(7) 2021, 1327; Ezeh and Susmel, Int. J. Fatigue 126 (2019) 319; Ahmed and Susmel, Fatigue Fract. Eng. Mater. Struct. 41 (2018) 2071 |
| Across-layer tensile strength | 20 to 35 MPa, central 27: 20.1 to 33.8 (upright, as printed); 35 +- 3 (Bambu, Z, annealed); Prusament quotes 17 +- 3 for interlayer adhesion (own method), a lower outlier | (est) von Windheim 2021; Bambu TDS V2.0; Prusament PLA data sheet v1.1 |
| Interface shear strength | taken equal to the across-layer tensile strength | (est) |
| Stress-strain behaviour | linear to the strength: 0.2 % proof 41.7 against UTS 42.9 MPa; brittle | (spec) Ahmed and Susmel 2018; Ezeh and Susmel 2019 |
| S-N curve | design curve for PLA printed flat: maximum stress 0.1 UTS at 2e6 cycles, negative inverse slope 5.5, over 90 % survival; median 0.17 UTS (their scatter ratio 2.9); mean stress by the maximum stress in the cycle, tested for load ratios -1 to 0.3 at 10 Hz | (spec) Ezeh and Susmel 2019; median (calc) |
| Strength against temperature | UTS / UTS(20 C) = 1.00, 0.86, 0.68, 0.14, 0.02 at 20, 30, 40, 50, 60 C (read from their Fig. 6, mean of three infill orientations, +-1 MPa); joined linearly | (spec) Grasso et al., "Effect of temperature on the mechanical properties of 3D-printed PLA tensile specimens", Rapid Prototyping J. (2018), DOI 10.1108/RPJ-04-2017-0055 |
| Glass transition of the filament | Tg 60 C (DSC); heat deflection 54 C at 1.8 MPa, 57 C at 0.45 MPa; Vicat 57 C | (spec) Bambu TDS V2.0 |
| Motor-mount temperature | 40 to 55 C carried as a range; another study is computing it | (est) |
| Aircraft mass and parts | 110.16 g: frame 23.57, feet 0.42, cell with leads and cell-side XT30 49.0, motors 4 x 3.45, props 4 x 0.5, AIO with pigtail 5.93, XIAO 3.0, flow 2.0, C04 2.74, canopy 3.7, wiring, screws, antenna and strip 4.0 | (spec) DEPLOY_CORE.md section 3, checks.json |
| Mass model | cell a rigid cylinder bonded to both saddle seats; each motor rigid on its seat, prop at the blade plane z 11.6; the rest smeared on the standoffs, the XIAO and flow pads, the camera cradle, the latch arms, the core plate and the foot rings | (est) as sim/fe case 4, all parts added |
| Rigid-body properties | centre of mass (0.89, -0.19, 12.09) mm; inertia about it 89 360, 72 479, 146 842 g mm2 | (calc) |
| Hover thrust per motor | 0.270 N (110.16 g x g / 4) | (calc) |
| Rotor reaction torque at hover | 1.5 N mm (about 4.2 W shaft power at 2830 rad/s) | (est) from DEPLOY_CORE.md section 3 and notes/cfd.md |
| Rotor speed | 430 to 470 Hz at hover, two blades (2/rev 860 to 940 Hz); about 620 Hz at the 0.70 output limit (thrust as speed squared, 52 g per motor) | (spec) brief; (calc) |
| Time above hover speed | 10 s per flight spread over 470 to 620 Hz (climbs and height steps) | (est) |
| Armed idle | 80 to 130 Hz rotor speed, 20 s per flight | (est) |
| Height-loop thrust cycling | +-15 % of hover thrust at 1 Hz (+-30 % checked), 1140 cycles per flight: 1 s throttle moves of 0.08 to 0.10 (largest 0.13 to 0.19) at a hover throttle near 0.6 | (sim) notes/sil.md section 4, (calc) |
| Climb | 0 to 1.90 x hover load once per flight (0.70 output limit) | (calc) |
| Rotor unbalance | rotating force m e w^2 at the blade plane, e w = G: G 6.3, the grade UAV propellers are typically balanced to; G 16 and G 40 bracket an unbalanced prop (G 40 is the car-wheel grade of the same standard); rotating mass 1.8 g (prop 0.5, bell 1.3) | (spec) Tyto Robotics, drone propeller balancing standards, citing ISO 21940-11:2016; brackets and bell mass (est) |
| 2/rev force | 5 % of hover thrust, vertical (2 to 10 % checked) | (est) |
| Damping ratio | 0.02 (0.01 to 0.04 checked) | (est) |
| Flight | 19 min | (spec) DEPLOY_CORE.md section 3 |
| Touchdown speeds | 1.42 to 1.47 m/s from 1.0 m, 1.10 to 1.14 m/s from 0.5 m | (sim) notes/sil.md D-18 |
| Contact patches | foot rings (as sim/fe, 9.2 mm2); guard bed-face edge 0.5 x 5 mm at its outermost radius 28.09 mm; lip nose band 0.1 mm deep, 5 mm long, radius 29.55 mm, z 14.6 to 14.8 | (spec) geometry, (est) patch size |

Strength numbers are for specimens of other printers and profiles; the frame's own will differ (the drop test of
section 7 measures it).

## 3. Method

### 3.1 Model and stress measures

The frame prints flat: layers are horizontal, 0.2 mm. Three stresses are read at every node: the largest in-plane
principal stress (along the layers and the beads), the normal stress across the layer interfaces (szz) and the shear
on them. Each is compared with its own strength. The hot-spot value is the stress exceeded in 0.1 mm3 of material
(about one bead, 0.42 x 0.2 mm, over 1.2 mm), which does not depend on single-node peaks at sharp corners. Nodes within
3 mm of a loaded or held contact belong to the contact and are left out (the local crush there is reported apart).

Printed PLA is linear and brittle to its strength (section 2), so permanent damage and cracking are separated by the
scatter of the strength, not by plasticity: first yield where the hot spot reaches the low end of the strength range of
its direction, first crack at the central value, crack near certain at the high end. The theory of critical distances
fitted to printed PLA (Ahmed and Susmel 2018, L = 4.6 mm) would credit a larger volume, but the frame's walls (0.84 to
1.6 mm) are thinner than L / 2, so it is not applied; the effect of a larger volume is in section 4.4.

### 3.2 Attitudes

| Attitude | Contact and floor normal in body axes | Effective mass |
|---|---|---|
| Flat | the four foot rings, +z | 110.2 g, shared by four feet |
| One guard first | bank of 10 deg toward motor 1 (5 to 45 deg swept): the bed-face edge of guard 1 at its outboard point, cos(bank) z - sin(bank) s (s the outward diagonal) | 11.0 g at 10 deg (rigid body turning about the contact) (calc) |
| Corner first | aircraft on edge with the centre of mass above the outermost point of guard 1 (its lip nose): -s | 110.2 g |
| Nose first | nose edge down with the centre of mass above it: the lip noses of guards 1 and 4 at their +x points, -x | 110.2 g, shared by two guards |

The guard bed edge is the lowest point for any bank between 5.2 and about 85 deg; at a bank under 5.2 deg the feet
land first (calc).

### 3.3 Energy method

Inertia-relief CalculiX cases (`ir_cases.py`): 1 N on each contact, balanced by the inertia force of every mass for
the rigid-body deceleration it causes (translation and rotation), a statically determinate support whose reactions are
the check (under 1e-4 N against 1 to 4 N, sim). The compliance of the contact is c = 2 U / F^2 from the strain energy;
the aircraft's kinetic energy at the contact, 1/2 m_eff v^2, equals the frame's strain energy, so F = v sqrt(m_eff / c)
per contact and the stress follows from the case. For the one-guard-first touchdown a planar rigid-body model in the
diagonal plane carries springs at the guard edge (its 2 x 2 compliance, so the stiffness follows the floor normal) and
at the feet, and follows the aircraft until it leaves the floor (elastic: no energy lost at any contact). The
saddle-held cases of sim/fe's restraint are run as well (`static_cases.py`) and reproduce sim/fe: 34.0 N/mm per foot
together, 32.0 N/mm for one foot (sim/fe: 34.0 and 32.0).

### 3.4 Dynamic model (the check)

CalculiX modes of the whole aircraft held at each contact along the floor normal (frictionless; 40 modes, to 630 to
650 Hz), and free-free (150 modes, to 4.7 kHz) (`modal_cases.py`). While the contact holds, each held mode moves as
q_i = G_i V sin(w_i t) / w_i with G_i = phi_i' M d; the floor force is R(t) = V sum G_i^2 w_i sin(w_i t) and the contact
ends at its first zero (the aircraft leaves the floor). The state at that instant is projected on the free-free modes
and rings down with damping ratio 0.02 for 12 ms (`drop_dynamic.py`). Modes under 25 Hz of the guard-held cases turn
the aircraft about its contact line and carry no stress. M is the consistent mass of the quadratic tetrahedra plus the
lumped masses; checks: phi' M phi = 1.0000 for every mode, the participation of the bare frame matches CalculiX's own
table to five digits, energy at separation projected on the free-free modes within 2 % (sim).

Check of the check: the flat drop is also run by CalculiX direct time integration (`dynamic_flat.py`, implicit,
0.1 ms steps: feet held for the contact time, then released; rigid links written as linear equations so each step is
one solve); see section 4.3.

### 3.5 Fatigue

Spots: spoke roots = the pod and the first 2.5 mm of its spokes and keel (within 10.5 mm of the motor axis), printed at
the mount temperature; arm roots = where guard and web meet the core (within 20 mm of the foot point in plan, 3 mm clear
of the held saddles), at room temperature. Steady stress: the balanced hover case (thrust against the weight of every
part, the cell's weight on the saddles) plus the reaction torque. Height loop and climb scale the hover field.
Vibration: harmonic response of the 150 free-free modes to the rotating unbalance force at the blade plane of motor 1
(and its moment about the seat) and to the vertical 2/rev force, damage averaged over each speed band (9 to 31
frequencies). Per node and block: mean and amplitude on the worst of 12 vertical planes (in-plane), and of szz and the
interface shear; Goodman equivalent amplitude on the design curve of the direction's strength (also Walker with
exponent 0.6, fitted to Ezeh and Susmel's endurance limits, and their maximum-stress rule held to load ratio 0.3, its
tested range); Miner sum per flight; the hot-spot damage is the level exceeded in 0.1 mm3. Temperature scales the
strength, and with it the curve, at the spoke roots.

## 4. Results: drop

### 4.1 Stiffness and force

| Attitude | Contact stiffness, inertia relief (saddle-held) | Force per contact per m/s | Contact time, dynamic | Floor force per m/s, energy method / dynamic |
|---|---|---|---|---|
| Flat | 60.3 N/mm per foot (34.0) | 40.8 N per foot | 1.25 ms | 163 / 204 N |
| One guard first, 10 deg | 0.93 N/mm axial, 8.0 N/mm inward at the bed edge (0.55, 7.8) | 3.28 N | 11.1 ms | 3.3 / 3.6 N |
| Corner first | 5.17 N/mm at the lip nose (4.82; sim/fe's earlier run 4.49) | 23.9 N | 14.1 ms | 23.9 / 23.9 N |
| Nose first | 4.91 N/mm per guard (4.08) | 16.4 N per guard | 9.3 ms | 32.9 / 36.5 N |

All (sim); the direct integration of section 4.3 gives 200 N for the flat drop. At 1 m/s the guard bed edge deflects 3.4 mm and the lip nose 4.6 mm (sim). With sim/fe's gap closing per
newton, a corner impact above 0.14 to 0.40 m/s (worst-case to nominal gap) brings the wall to the blade tips (calc).

### 4.2 Hot spots (MPa per m/s of impact speed)

| Attitude | In-plane: energy / dynamic | Across layers: energy / dynamic | Where (dynamic unless stated) |
|---|---|---|---|
| Flat | 72.6 / 53.5 | 41.2 / 36.7 | in-plane: inner end of the keel on the pod top, (35.6, 34.7, 1.6), during contact; across: end stop meeting the guard-4 wall, (13.5, -36.7, 5.9), 1.6 ms after the aircraft left the floor; energy method in-plane: top of the rib where it meets the guard wall over each foot, (+-20.7, +-20.7, 3.8) |
| One guard first, 10 deg, guard impact | 24.8 / 24.7 | 17.5 / 19.3 | in-plane: keel root under pod 1, (34.5, 33.6, 0); across: end stop meeting the guard-1 wall, (14.4, 36.2, 6.0) |
| Corner first | 80.6 / 68.4 | 69.4 / 58.2 | guard-1 wall where a spoke meets it, (65.6, 33.1, 3.8 to 4.1), 60 deg round from the struck point (the struck lip itself is the contact zone, left out) |
| Nose first | 39.8 / 46.6 | 55.2 / 56.4 | across: end stop meeting the guard-4 wall, (14.4, -36.1, 5.9); in-plane: keel root of motor 4 |

Which way the layers run at each spot: all are in the flat-printed body, layers horizontal. The guard wall and the end
stops are vertical walls of three perimeters, so their hoop or along-wall stress runs along the beads and szz pulls the
layer interfaces apart; at the end-stop junction and where the spokes meet the struck guard the governing stress is szz,
the weak direction. The keel's inner end is a vertical face cut at r 7.3 mm to clear the motor base, meeting the top of
the 1.6 mm pod plate at a layer interface (z 1.6): in-plane governs there, szz is next. The rib top over each foot is
the top layer of a 2.2 mm rib meeting the guard wall.

The two methods agree within 15 % for the corner and nose drops, which last 9 to 14 ms (longer than the frame's modes).
The flat drop lasts 1.25 ms, shorter than the periods of the guards and motor pods (7 to 8 ms): the energy method,
which assumes every mass decelerates with the frame, puts its hot spot over the feet (72.6, where the dynamic model has
41 to 46), and misses the pods' swing and the end stops' ringing after the bounce, where the dynamic model has its
highest values.

### 4.3 Direct time integration (flat drop)

The check of the dynamic model on the case it is least sure of, the shortest contact: CalculiX *DYNAMIC (implicit,
alpha method with alpha -0.05, whose numerical damping is the only damping), 0.1 ms steps, the same mesh, masses and
rigid links; every node but the foot rings moving down at 1 m/s at t = 0, the foot rings held in z for 1.2 ms (the
dynamic model's contact time of 1.25 ms, to the step), then released and followed to 5.2 ms, fields every 0.2 ms
(`dynamic_flat.py`, 42 min on two threads) (sim).

| Per m/s of impact speed | Dynamic model (3.4) | Direct integration |
|---|---|---|
| In-plane hot spot | 53.5 MPa, the keel's inner end on the pod top, 1.16 ms (end of contact) | 57.0 MPa at the same corner of pod 4, 1.2 ms (end of contact); 57.5 MPa at that of pod 3 at 4.0 ms |
| Across-layer hot spot | 36.7 MPa where the end stop meets the guard-4 wall, (13.5, -36.7, 5.9), 2.89 ms | 42.6 MPa at the same node, 3.0 ms; 41.2 MPa at the keel corner at the end of contact (dynamic model 28.4 there) |
| Interface shear | 18.8 MPa | 19.9 MPa |
| Peak floor force | 204 N | 200 N, from the acceleration of the centre of mass |
| Floor impulse over m V | 1.65 | 1.55 |
| Speed of the centre of mass after the bounce | 0.65 m/s up | 0.55 m/s up, constant to 6e-8 mm over the 4 ms of free flight |

The direct run puts the hot spots at the same places and instants and the peak floor force within 2 %; the constant
speed of the centre of mass in free flight checks the mass model and the release. It reads the in-plane hot spot 7 %
and the across-layer one 16 % higher: the dynamic model's 40 held modes (to 654 Hz) carry 96.7 g of the 110.2 g, and
the stiff local response they leave out adds stress at the corners. From the direct run the flat drop first yields at
0.47 m/s (1.1 cm), first cracks at 0.63 m/s (2.0 cm) and cracks near certainly at 0.82 m/s (3.4 cm), across the layers
at the end-stop junction (calc); these are folded into section 1 and the ladder of section 7. The direct run keeps the
dynamic model's idealisations: the feet held without friction for a set time and no second touchdown. The reaction
CalculiX prints at the held feet swings between -46 and +137 N from one output to the next (the ringing of the foot
rings at the step rate), so the floor force is taken from the centre of mass, which shows it falling to about 20 N at
the release.

### 4.4 Failure speeds and sensitivity

| Attitude | Energy method: yield / crack / certain (m/s) | Dynamic: yield / crack / certain (m/s) |
|---|---|---|
| Flat | 0.49 / 0.62 / 0.74 | 0.54 / 0.74 / 0.95 |
| Flat, direct time integration (4.3) | | 0.47 / 0.63 / 0.82 |
| One guard first, guard impact | 1.15 / 1.55 / 2.01 | 1.04 / 1.40 / 1.81 |
| Corner first | 0.29 / 0.39 / 0.50 | 0.34 / 0.46 / 0.60 |
| Nose first | 0.36 / 0.49 / 0.63 | 0.35 / 0.48 / 0.62 |
| Nose down 10 deg (forward-flying touchdown), front guard edges then feet | 0.48 / 0.66 / 0.92 | not run |

(calc) from the hot spots of 4.2 and 4.3 and the strengths of section 2.

Sensitivity (dynamic model): the hot-spot volume raised from 0.1 to 1 mm3 lowers the flat-drop values by 15 to 21 %, to
3 mm3 by 28 %, the corner's across-layer value by 27 % at 1 mm3 and 40 % at 3 mm3 (sim): with a member-scale measure the
crack speeds rise by about 20 to 65 %. Modulus 2680 instead of 3000 MPa (Bambu X-Y) lowers the impact forces by 5 % (force goes
as the square root of stiffness). The one-guard-first sweep: the guard impact stress grows from 24.3 to 34.8 MPa per
m/s in-plane between 5 and 45 deg bank (calc); the feet that land after the turn take, in the elastic planar model, up
to 86 N at 1.45 m/s for a 10 deg bank, against 59 N per foot in a flat landing, and from a 15 to 30 deg bank even a
slow touchdown tips the aircraft onto one foot hard enough to reach the crack band (no energy lost at the first contact,
so an upper bound).

D-18 touchdown on a hard floor: flat at 1.42 to 1.47 m/s gives 76 to 79 MPa in-plane and 52 to 54 MPa across the layers
(dynamic), 82 to 85 and 61 to 63 (direct integration) or 103 to 107 and 58 to 61 (energy method), against 39 to 54 and
20 to 35 MPa; from 0.5 m (1.10 to 1.14 m/s) 59 to 61 and 40 to 42 (dynamic), 63 to 66 and 47 to 49 (direct) (calc).

## 5. Results: fatigue

### 5.1 Cycles at the hot spots (props G 6.3, damping 0.02, room temperature)

| Block | Cycles per flight | Spoke roots, in-plane: mean / amplitude (MPa) | Arm roots, across: mean / amplitude (MPa) |
|---|---|---|---|
| Height loop, 1 Hz, +-15 % | 1140 | -0.19 / 0.05 | -1.26 / 0.17 |
| Climb, once | 1 | -0.30 / 0.30 | -1.08 / 1.08 |
| 1/rev at hover, 430 to 470 Hz | 5.1e5 | -0.19 / 0.21 (0.26 at the worst speed) | -1.26 / 0.09 |
| 2/rev, 860 to 940 Hz | 1.0e6 | -0.19 / 0.007 | -1.26 / 0.007 |
| Armed idle 1/rev, 80 to 130 Hz | 2100 | 0 / 0.10 | 0 / 0.24 |
| 1/rev above hover, 470 to 620 Hz | 5450 | -0.29 / 1.60 (2.40 at the pod rocking modes) | -1.89 / 0.14 |

Amplitudes damage-equivalent over each band (slope 5.5) (sim, calc). Spoke-root hot spot: the keel's inner end on the
pod top, (35.6, 34.7, 1.6); arm-root hot spot: the end stop meeting the guard wall, (13.5, 36.7, 5.9). Frame modes with
all masses, free-free: first elastic 72.2 Hz; pod bounce 427.5 and 431.3 Hz (at the bottom of the hover band); pod
rocking and in-plane 514 to 535 Hz, 575 to 586 Hz and 612 to 638 Hz (sim). The once-per-revolution response of the
spoke roots peaks at 577 Hz, 59 MPa per newton of unbalance force, against 11 to 12 MPa per newton in the hover band
(sim).

### 5.2 Life in flights (room temperature)

| Spot | Goodman | Walker (0.6) | Maximum stress, to R 0.3 | Margin on stress at 1000 flights, Goodman |
|---|---|---|---|---|
| Spoke roots | 1.1e5 | 1.1e5 | 1.4e4 | 2.3 |
| Spoke roots clear of the spoke-end corners (r 7.9 to 10.5 mm) | 4.9e5 | 4.2e5 | 1.1e5 | 3.1 |
| Arm roots | 1.3e8 | 2.4e6 | 5.8e5 | 8.5 |

(calc) on the design curve. Share of the spoke-root damage: 99.9 % from the rotor's 1/rev above hover. On the median
curve the spoke roots last 2.0e6 flights; with a fatigue limit kept below the curve's 2e6-cycle point (slope 10 beyond),
2.5e6.

| Spoke roots, Goodman | Damping 0.01 | 0.02 | 0.04 |
|---|---|---|---|
| G 6.3 | 6.1e3 | 1.1e5 | 1.4e6 |
| G 16 | 36 | 630 | 8.4e3 |
| G 40 | 0.2 | 4 | 54 |

The height loop at +-30 % leaves the spoke roots unchanged and halves the arm-root life (7.0e7 flights); the 2/rev
force at 10 % changes neither by more than 1 % (calc).

### 5.3 Temperature

Spoke roots (Goodman, G 6.3, damping 0.02): 1.1e5 flights at 23 C, 1.7e4 at 40 C, 1000 at 45 C, 65 at 48 C, 3 at 50 C,
0.1 at 55 C; clear of the spoke-end corners 7.7e4 at 40 C, 4.8e3 at 45 C, 13 at 50 C (calc). The fall between 40 and
50 C follows Grasso's measured strength, which drops from 0.68 to 0.14 of its room value there; it is joined linearly
between their test temperatures, so the shape inside that span is not measured. The arm roots stay at room temperature.

## 6. Findings

1. The frame cracks in a flat drop from a few centimetres onto a hard floor: first crack at 0.62 to 0.74 m/s (2.0 to
   2.8 cm), first yield at 0.47 to 0.54 m/s (1.1 to 1.5 cm) (calc). A CalculiX direct time integration of the flat
   drop confirms the places, the instants and the floor force, and reads the stresses 7 to 16 % above the dynamic model
   (sim). The previous elastic limit of about 1 m/s (fe.md) used
   a gentler stress measure, a single 25 MPa limit and all the inertia at the saddles; here the inertia sits where the
   masses are, the strength depends on the layer direction, and the dynamics are included.
2. D-18: a range-loss touchdown from the 1.0 m ceiling (1.42 to 1.47 m/s) is predicted to crack the frame, stresses 1.5
   to 2 times the strength; from 0.5 m (1.10 to 1.14 m/s) as well. Lowering the ceiling to 0.5 m does not settle D-18
   on a hard floor. What does: a descent-rate hold that keeps a range-loss touchdown under about 0.5 m/s, or soft feet
   (finding 6), to be confirmed by the drop test (section 7).
3. Edge drops are the weakest: corner first cracks the struck guard's wall where a spoke meets it from about 1 cm (0.39 to
   0.46 m/s), nose first the end-stop junctions from about 1.2 cm (sim, calc). At 1 m/s a guard edge deflects 3 to 5 mm,
   so with the rotors turning a corner impact above 0.14 to 0.40 m/s puts the blades into the guard (calc, with fe.md's
   gap closing per newton).
4. A tilted touchdown is worse than a flat one: the guard edge takes only 11 g of the mass (10 deg bank) and survives to
   1.4 m/s, but the aircraft then tips onto its feet and, in the elastic planar model, one foot takes up to 1.5 times the
   flat-landing load (sim). Finding 2 holds for any attitude.
5. Across-layer junctions govern most attitudes: the cell end stops (v3.4) meet the guard walls in vertical T-joints
   whose layer interfaces carry the ringing of the guards after a flat bounce and the load of a nose drop. A fillet
   there, or a short gap between end stop and guard wall, would remove the weakest spot of the flat and nose drops
   (design proposal, not run).
6. Soft feet: a foot of about 8 N/mm (for example a 3 to 5 mm thick foam or TPU pad) in series with each frame foot
   lowers the impact force of a flat drop to 0.34 of the rigid-foot value and raises the predicted first crack to about
   1.8 m/s, 17 cm (energy method, calc), above the D-18 touchdown; the contact then lasts about 6 ms, nearer the
   quasi-static case. The feet are separate prints already.
7. Fatigue at room temperature is not a limit with balanced props: 1.1e5 flights at the spoke roots, margin 2.3 (calc).
   It becomes one through the rotor's unbalance at the motor pods' rocking modes (575 to 586 Hz), which the rotor passes
   in every climb toward the output limit: with a G 16 prop 630 flights, G 40 4 flights (sim, calc). Balancing to G 6.3
   on a 0.5 g, 2-inch prop is a centre-of-mass offset of about 2 um, finer than a hobby static balancer reads, so the
   unbalance of the props as bought is the open input. Raising the rocking modes above about 750 Hz (taller or thicker
   spokes and keel, a fillet at their inner ends) or keeping sustained climbs below 0.6 output would remove the
   coincidence (design proposal).
8. The governing fatigue spot is the same corner as the flat drop's in-plane hot spot: the inner end of the keel and of
   the spokes, cut at r 7.3 mm to clear the motor base, meeting the pod top beside the seat. The model holds the motor
   base as a rigid disc of r 6.75 mm, 0.55 mm from that corner, so the value there leans on that assumption; clear of the
   corner (r 7.9 mm and out) the life is 4.6 times longer (calc).
9. Mount temperature governs the spoke-root life above about 40 C: 1000 flights at 45 C and a few flights at 50 C
   (calc), because printed PLA loses most of its strength between 40 and 50 C (Grasso 2018) and the filament's heat
   deflection temperature is 54 C (Bambu). At such temperatures the steady thrust load also creeps the pod, which tilts
   the rotor toward the 0.85 mm tip gap. The mount temperature from the thermal study decides whether this is the limit.
10. The arm roots (the junction of guard, web and core) last 1.3e8 flights at room temperature, margin 8.5 (calc): thrust
   cycling, climbs and the height loop do not limit the frame.

## 7. Drop test of a spare frame

### 7.1 Specimen

One plate-2 frame printed exactly as for flight (P1S, PLA Basic, `PLATE_2_frame.3mf`), with its feet glued as for flight
and the canopy latched. Dummy masses to 110 +- 2 g, so that no cell, motor or board is put at risk:

| Item | Dummy | Mass |
|---|---|---|
| Cell with leads | aluminium round bar 18 mm x 65 mm (44.6 g, calc) with steel washers taped on, in the foam pads and strap like the cell | 49.0 g |
| Motors with props | a steel disc 12 mm x 4.5 mm on each seat with two M1.4 screws | 4 x 4.0 g |
| AIO and pigtail | a 30 x 30 mm board offcut with washers on the standoffs and shock balls | 5.9 g |
| XIAO, flow sensor, camera | taped blocks at their places under the plate and in the cradle | 3.0, 2.0, 2.7 g |
| Wiring | tape and solder wire on the core | 4.0 g |

### 7.2 Rig

A vertical tape measure on a wall or stand; a 1.2 m upright (a light stand, or a 20 x 20 mm batten clamped to a
table) with a 300 mm arm and an eye at its end, so the aircraft hangs clear of the upright; a thread from the eye to the
aircraft, released by cutting it with scissors at the eye (no swing, no spin). Attitudes: flat, a four-leg bridle of
about 150 mm legs tied round the webs beside the feet, levelled to 1 deg with a phone inclinometer; one guard first,
the same bridle with the motor-1 legs shortened to a 10 +- 1 deg bank; corner first, a single thread tied to the outer
rim of guard 3, so the aircraft hangs with its centre of mass under the thread and the lip nose of guard 1 lowest;
nose first, a two-leg bridle to the outer rims of guards 2 and 3. Height: lowest point to floor with a steel rule; for
steps under 1 cm, stand the lowest point on a stack of cards of the step's thickness, take the weight on the thread,
slide the stack out, release. A phone at 240 frames per second beside the drop, level with the floor and with the tape in
view, gives the impact speed and the attitude at contact. Surfaces: a 10 to 20 mm EVA floor mat; a wood floor (or 18 mm
plywood on concrete); ceramic tile on concrete.

### 7.3 Ladder (drop_ladder chart)

| Block | Surface, attitude | Heights (cm) | Predicted on that surface |
|---|---|---|---|
| A1 | foam mat, flat | 1, 2, 4 | no damage: first yield about 8 cm on foam (est foam stiffness 10 N/mm per foot) |
| A2 | wood floor, flat | 0.5, 0.75, 1, 1.5, 2, 3, 4, 6.4, 8, 10.7, 15 | yield 1.1, crack 2.0, near certain 4.6 |
| A3 | wood, one guard first (10 deg), an undamaged quadrant | 1, 1.5, 2, 3, 4, 6.4, 8, 10.7 | guard: yield 5.5, crack 10; feet after the turn earlier |
| A4 | wood, corner first, an undamaged guard | 0.25, 0.4, 0.6, 0.8, 1, 1.5, 2, 3 | yield 0.4, crack 0.8, near certain 1.8 |
| A5 | wood, nose first (or the rear edge if the nose is damaged) | as A4 | yield 0.6, crack 1.2, near certain 2.1 |
| B1 | tile, flat, a second print | 0.75 x 3, 1.0 x 3, then 1.5, 2, 3 | as A2 |
| B2 | tile, flat, soft feet, a second print | 2, 4, 6.4 x 3, 10.7 x 3, 15, 20 | yield 10, crack 17 (est) |

Each ladder stops at the first crack. 6.4 and 10.7 cm are the drops that match the range-loss touchdown from 0.5 m and
from 1.0 m. With one spare frame run A1 to A5 in order, each edge test on a guard not yet struck; B1 and B2 need a second
print (1 h 36 min, 34.5 g with canopy and feet).

### 7.4 After every drop

1. 10x loupe and a raking light at: the inner ends of the keel and spokes on each pod top; the four end-stop junctions
   with the guard walls; the rib tops over the feet; the struck guard's spoke ends, diamond band and lip; the feet and
   their pins.
2. Marker test: wipe a fine permanent marker over each spot and clean the surface with isopropyl alcohol; ink left in a
   line is a crack.
3. Calliper the struck throat at three angles (52.5 mm, -0.3 to +0.1) and check that all four feet touch a flat plate
   (0.1 mm feeler).
4. Tap test: hold the cell dummy, tap a guard with a pencil, record on a phone and read the first two peaks of a spectrum
   app against the first, undamaged record.
5. Weigh the aircraft (lost fragments) and photograph the spots.

Pass: no whitening, no marker line, throat in tolerance, feet flat, tap peaks within 3 % of the first record. First
yield (record the height, carry on): stress whitening or a permanent set (throat change over 0.1 mm, a foot off the
plate). Fail (record, stop that ladder): any marker line, a broken member, or a tap peak moved more than 3 %.

### 7.5 What the result decides

1. The flat crack height on wood and tile (A2, B1) against 6.4 and 10.7 cm: above 15 cm with B1's repeats at 10.7 cm
   passing three of three, the 1.0 m ceiling stands for flat range-loss landings and the model is conservative by the
   measured ratio; between 6.6 and 10.7 cm the 0.5 m ceiling holds for flat landings only; under 6.4 cm (the
   prediction is 2 to 3 cm) neither ceiling protects the frame and D-18 needs the descent-rate hold or soft feet.
2. B2 decides the soft feet: three passes at 10.7 cm on tile close D-18 for flat landings at the 1.0 m ceiling.
3. A3 says whether a tilted touchdown is worse than a flat one (finding 4) and so whether the descent-rate hold must
   also hold the attitude level.
4. The measured over predicted crack speed is the calibration of the stress measure (section 4.4), to carry to the
   untested attitudes.

## 8. What the bench settles and the limits

Settled by the drop test: the crack heights of section 7.5 and with them the hot-spot measure and the strength of this
print. Settled by the first tethered hover: the frequencies of the pod modes (the gyro spectrum in a slow throttle sweep
from hover to the output limit, props on, should show a peak near 575 Hz if finding 7 holds) and the unbalance of the
props as bought (the 1/rev peak in the same spectrum). Settled by the thermal study or a thermocouple on a pod: the
mount temperature of finding 9.

Limits: linear and isotropic in stiffness (E 3000 MPa); strength by direction only at the check, with no layer-wise
stiffness or interface model; no strain-rate effect (small for printed PLA, Ezeh and Susmel 2019 citing Song et al.
2017); rigid, frictionless floor; the contacts held bilaterally until the floor force changes sign; the tilted
sequences elastic, with no energy lost at a contact; the motor base a rigid disc and the cell bonded to its saddles
(its foam pads not modelled); the hot-spot measure (0.1 mm3) is a choice, its effect in section 4.4; fatigue curves
from specimens of another printer, loaded in-plane at 10 Hz and room temperature, applied across the layers and up to
55 C by scaling with the strength; unbalance grade, damping, time above hover speed and the 2/rev force are estimates;
modes of the held aircraft to 650 Hz only.

## 9. Figures

- `drop_speed`: hot-spot stress against impact speed for the flat, one-guard-first, corner-first and nose-first drops
  onto a hard floor, in-plane in blue and across the layers in black, energy method solid and dynamic model dashed
  (dotted on the one-guard panel: the feet that land after the turn; open circles on the flat panel: the direct time
  integration), against the yield and crack bands of each direction's strength and the touchdown speeds from the
  0.5 m and 1.0 m ceilings.
- `drop_field`: the corner-first drop at 0.46 m/s, its predicted first crack, at the instant of peak across-layer
  stress with the deformation drawn twice true size; left, the struck guard coloured by stress over the central
  strength in its worst direction, highest where the spokes meet the guard wall, the crushed contact zone grey; right,
  the whole frame coloured by displacement.
- `drop_ladder`: the drop ladder for a spare frame, block by block in test order, with the planned heights as dots, the
  predicted range from first yield to first crack (light) and from first crack to crack near certain (dark) on that
  surface, and the heights that match a range-loss touchdown from the 0.5 m and 1.0 m ceilings.
- `fat_sn`: S-N curves of flat-printed PLA (Ezeh and Susmel 2019; median, 90 % survival in-plane and across the layers,
  and in-plane with the strength at 45 C and 50 C) with the Goodman-equivalent amplitude of each load block at the
  spoke roots (circles) and arm roots (squares), plotted at its cycles in 1000 flights.
- `fat_goodman`: lines of constant life from 1e4 to 1e10 cycles on the design curve by Goodman (solid) and by the
  maximum-stress rule (dashed), with the mean stress and amplitude of each load block over the room-temperature
  strength at the spoke roots (circles) and arm roots (squares), and the spoke-root climb-band point with the strength
  at 45 C and 50 C (open circles).
- `fat_life_temp`: fatigue life in 19-minute flights against motor-mount temperature for the spoke roots (Goodman,
  maximum-stress rule, clear of the spoke-end corners, and with a G 16 prop) and the arm roots at room temperature,
  over the 40 to 55 C mount range carried.
