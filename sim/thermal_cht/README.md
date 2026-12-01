# PURSUIT-1 canopy CHT: the boards in the closed Quatrefoil body, hover

Prediction only. Nothing of this build is bought, printed, powered or measured. This folder holds the set-up, the mesh
check and a smoke run. The full run is NOT done (CPU held for the vehicle CFD); `run_full.sh` does it. Smoke-run
temperatures are not converged and are not results: no limit is cleared or failed by them.

Corrections of 30 Nov 2026 to the 29 Nov text (the numbers of sections 3 and 7 and the hover CFD they used are superseded
by `RESULTS.md`):
- The stated cause of the orthotropic divergence (cross-diffusion on snapped faces) was never tested and is wrong as
  written. The carrier solved alone, orthotropic, converges at every anisotropy ratio and diffusion scheme tried
  (`tools/ortho_test.py`). The same boards coupled to each other, with no air at all, diverge (`tools/solids_bench.py`:
  orthotropic diverges, isotropic does not, only the Matrix orthotropic does not).
- "Under 5 % of the board-to-air resistance" holds for the film on the board faces only. Where heat leaves through a
  few square millimetres (the battery leads, the header pins) the through-plane value matters: about 160 K/W per lead
  (calc) against 45 to 95 K/W for the lead itself. The in-plane value in every direction makes the Matrix run colder.
- The (spec) tags on sources [INC], [DRK], [ST5] and part of [E3] claimed more than was checked; see section 11.
- "The jets' kinetic energy turned into heat" in leg 1 is an inference from one energy sum, not a demonstrated cause.
- BetaFPV does not publish an 85 C board limit: it lists -10 to 80 C for the Matrix 5IN1 and the Air 4IN1 (search
  extracts), and the 4IN1 page gives none. 85 C is the STM32G473's ambient rating.
- The carrier is now release e (D2 replaced by an ideal diode, leads at 10 mm or less) and the body is r5 (fillets at
  the spoke roots, all inside the rotor columns, so the mesh is unchanged).

Tags: (spec) published or set, (calc) arithmetic on stated values, (sim) simulation (this model unless another file
is named), (est) estimate, (CFD) the hover CFD this model takes its flow from.

## 1. Model

OpenFOAM v2606 (`openfoam` wrapper), `chtMultiRegionSimpleFoam`, steady. Air: perfect gas, k-omega SST, gravity on
(-9.81 m/s2 along z), properties of air at 300 K (spec, [INC]). Radiation: off in the base case (section 9, item 2).

Frame axes: x forward, y left, z up, bed face z = 0, mm. Geometry from the CAD only:
`cad/concepts2/quatrefoil_r3/build/r3_layout.py`, `r3_build.py` (stage_cfd, bought), `hardware/carrier/design.py`,
the printed STLs (r3 frame, r3 cap, r4 tray, camera adapter, XIAO retainer, tail pin). Board-level blocks, not
component level: each board is a slab, its heat put in boxes at the parts that make it (`tools/make_geom.py`).

| Region | What | Cells (sim mesh) |
|---|---|---|
| fluid | air inside the body (open to the outside through the two -y cap vents, the tray floor windows and the nose eyes) and the local outer box | 1,152,925 |
| shell | PLA: frame, cap, r4 tray, camera adapter, XIAO retainer, tail pin | 194,059 |
| matrix | Matrix 1S 4IN1, 29.5 x 29.5 x 1.0 mm (est outline and thickness), 1.5 mm above the carrier on its dampers (est) | 7,080 |
| carrier | carrier rev A outline, 0.8 mm, with the four 220 uF cans | 16,176 |
| xiao | XIAO ESP32-S3: board, shield can, USB-C block | 7,138 |
| maixcam | MaixCAM board, 23.2 x 36.9 x 1.2 mm (CAD) | 10,212 |
| soc | SG2002 package as silicon, 10 x 10 x 1.0 mm on top of the MaixCAM (est size, side and place) | 800 |
| camera | GC4653 board, sensor block and lens, tilted 10 deg as the CFD body | 10,190 |
| links | the Matrix battery lead pair to the carrier BAT pads; the XIAO header pins in their sockets | 8,112 |
| packs | two GNB 1050 mAh packs, 9 x 18.5 x 65 mm (spec) | 93,840 |
| sensors | 3901-L0X board and the Pololu 3417 range module | 6,708 |
| trapped | 16 air pockets under 0.5 mm that the mesh closes off, as still air | 107 |

Total 1,507,347 cells (sim mesh). Cell size (spec, mesh settings): 0.5 mm on every solid surface and through every PLA
wall (the 0.76 mm (spec) skin always has a cell centre in it, so no face-connected leak can cross it), 1 mm in the air
inside the body, 2 mm and 4 mm outside.

Coupling between regions: `compressible::turbulentTemperatureRadCoupledMixed` on every interface (explicit,
partitioned). Solid to solid faces carry a contact layer on both sides of the face (the boundary condition then gives
the same series flux 1 / (1/K_own + 1/K_nbr + t/k) on each side):

| Face | Layer | Tag |
|---|---|---|
| packs to shell | 0.5 mm foam pad, 0.04 W/(m K) | (est) |
| camera to adapter | 0.5 mm foam tape, 0.05 W/(m K) | (est) |
| any board to PLA | 0.05 mm air, 0.0263 W/(m K) | (est) |
| SoC to MaixCAM | 0.3 mm, 3 W/(m K), balls and underfill | (est) |
| links to boards | none (soldered) | |

## 2. Coupling to the hover CFD

Parent: `sim/aero_campaign/quatrefoil_r3_v_hover_m1`, iteration 1500 (CFD; `docs/record/notes/cfd.md` section 6, which
was marked superseded on 29 Nov 2026 and is being redone with rotorDisk and three meshes). Read through
`parent_hover/`, a folder of links to the parent's mesh and its U, k, omega and nut; nothing is written into the
parent. Its fluid already reaches the air inside the canopy through the vents and windows.

How it is coupled (one way, flow only):
1. Local box x -100 to 92, y -84 to 84, z -24 to 48 mm (spec). The four rotor columns, radius 26.62 mm (spec) about
   each rotor axis (the middle of the duct ring wall, 26.24 to 27.01 mm (calc) measured on the frame STL), are cut out
   over the whole height.
   Disks, spokes, hubs and motors lie inside them and are not in this model.
2. Box sides, box floor and the four column faces: velocity fixed face by face to the parent's, interpolated
   (cellPoint) at each face centre, times (0.298 / 0.32)^0.5 = 0.965 (calc). The parent ran 0.32 N per disk; the
   128.27 g build needs 0.298 N (calc, DEPLOY_CORE section 3); velocity taken as thrust^0.5 (momentum theory). 94 % of
   the column faces and all box faces lie in the parent's air; the other 6 % (next to the duct lips, where the two
   surfaces differ slightly) take the nearest sample. k and omega of the parent (times 0.931 and 0.965) enter on
   inflow. Air enters at room temperature. Mean speed on the faces (CFD, before scaling): box sides 1.0 to 1.2 m/s,
   box top 1.8 m/s, box floor 2.5 m/s (15.5 m/s where the jets spread past the columns), columns 3.4 to 3.7 m/s
   (15 to 16 m/s in the jet shear layer).
3. Box top (z 48 mm, the slow inflow over the aircraft): open to the room, total pressure 1e5 Pa (prghTotalPressure),
   velocity inlet-outlet. It takes up any imbalance of the mapped fluxes. The first smoke leg had this outlet on the
   box floor instead: the jets then slowed inside the box and their kinetic energy turned into heat in the air (36 W
   by iteration 300 against 7 W of electronics), and the air balance could not close (section 7).
4. Inside the box the flow is solved again with the real internal parts, buoyancy and heat. The parent's field is
   only the starting guess inside (mapFields, nearest cell).
5. Cut duct walls (the PLA faces inside the columns): convection to the jet at 60 W/(m2 K) (CFD film of the four
   ducts, 55.7 to 63.9 W/(m2 K) at a 30 K wall rise, `quatrefoil_r3_v_hover_m1/postProcessing/film/film.dat`), to room
   temperature, through the 0.38 mm of wall that lies inside the column.

Assumptions in that: the parent's iteration-1500 snapshot stands for its mean flow (its jets are unsteady and its
forces are 500-iteration means); heat from the boards does not change the flow outside the box; the jets do not carry
warm air back into the box; the parent's interior (parts fused into one solid) does not matter at the box faces;
the parent's nose holds the earlier range module, the r4 tray holds the Pololu 3417 inside the same outer shape.

## 3. Heat loads, hover

Hover point (DEPLOY_CORE section 3): board power 32.2 W (sim, frame B at 127.8 g; the Quatrefoil hover CFD is within
-1.3 to +3.4 %), avionics 3.6 W (est), 8.7 A at 3.7 V, 4.35 A per pack (calc). Per motor drive (32.2 - 3.6) / 4 =
7.15 W (calc).

ESC stage on the Matrix. The 4IN1's FETs are not published (listings give 12 A / 18 A and Bluejay at 96 kHz only;
searched again 29 Nov 2026). Winding current from P = E I + I^2 R_loop + P_sw with E = n / Kv: hover speed 26,787 rpm
(calc, heat.md's 25,500 rpm at 27.55 gf scaled to 30.4 gf), Kv 18000 (spec), motor 68 mOhm lead to lead (spec, heat.md
[M1]), two conducting FETs at 12 mOhm each at 25 C (est, range 6 to 25 mOhm, heat.md), 0.4 %/K to 90 C (est), two
mated plug contacts at 5 mOhm each (est, range 2 to 20 mOhm; motor-contact route A decides): I_w = 3.74 A (calc).
Per stage: conduction 3.74^2 x 2 x 15.1 mOhm = 0.424 W, switching and dead time 0.052 W (calc on est times, 96 kHz),
plug contacts 0.140 W (calc on est).

5 V rail at the Matrix regulator: 2.51 W out (calc: MaixCAM 1.6 W (est), its DSL34 0.12 W (est), XIAO 0.51 W with
the range module on its 3V3 (est), its B5817W 0.036 W (calc), 3901-L0X 0.20 W (spec)); regulator 88 % (est) loses
0.34 W (calc).

| Region | Source box | W | Tag | Basis |
|---|---|---|---|---|
| matrix | esc1 | 0.616 | (calc on est) | ESC stage 0.48 W (I_w 3.74 A, 2 x 15.1 mOhm hot, switching 0.052 W) + motor plug contacts 0.14 W |
| matrix | esc2 | 0.616 | (calc on est) | ESC stage 0.48 W (I_w 3.74 A, 2 x 15.1 mOhm hot, switching 0.052 W) + motor plug contacts 0.14 W |
| matrix | esc3 | 0.616 | (calc on est) | ESC stage 0.48 W (I_w 3.74 A, 2 x 15.1 mOhm hot, switching 0.052 W) + motor plug contacts 0.14 W |
| matrix | esc4 | 0.616 | (calc on est) | ESC stage 0.48 W (I_w 3.74 A, 2 x 15.1 mOhm hot, switching 0.052 W) + motor plug contacts 0.14 W |
| matrix | core | 1.043 | (est) | FC and receiver 0.55 + 5 V regulator 0.34 + copper 0.15 W, spread over the board |
| carrier | C1 | 0.087 | (calc) | ripple 2.95 A rms x 10 mOhm ESR (CU, PCB) |
| carrier | C2 | 0.087 | (calc) | ripple 2.95 A rms x 10 mOhm ESR (CU, PCB) |
| carrier | C3 | 0.087 | (calc) | ripple 2.95 A rms x 10 mOhm ESR (CU, PCB) |
| carrier | C4 | 0.087 | (calc) | ripple 2.95 A rms x 10 mOhm ESR (CU, PCB) |
| carrier | F1 | 0.036 | (calc) | 4.35 A x 1.88 mOhm cold (PCB) |
| carrier | F2 | 0.036 | (calc) | 4.35 A x 1.88 mOhm cold (PCB) |
| carrier | D1 | 0.036 | (calc) | B5817W at 0.11 A |
| carrier | D2 | 0.122 | (est) | DSL34 at 0.35 A, 0.35 V |
| carrier | path | 0.140 | (calc) | battery path copper, CU hover row |
| xiao | chip | 0.239 | (est) | ESP32-S3 0.165 + buck 0.030 + input diode 0.044 W |
| soc | sg2002 | 1.100 | (est) | share of the MaixCAM's 1.6 W in the SoC |
| maixcam | board | 0.300 | (est) | share of the MaixCAM's 1.6 W in regulators and the rest of the board |
| camera | sensor | 0.200 | (est) | share of the MaixCAM's 1.6 W in the GC4653 module |
| sensors | flow | 0.200 | (spec) | 3901-L0X 40 mA at 5 V (EL) |
| sensors | range | 0.310 | (spec) | VL53L5CX continuous, 3.3 V rails (ST5) |
| packs | front | 0.189 | (est) | 4.35 A x 10 mOhm (pack resistance not published) |
| packs | rear | 0.189 | (est) | 4.35 A x 10 mOhm (pack resistance not published) |
| all | | 6.95 | (calc) | sum, inside the body |

Sources of the parts: MaixCAM about 1.6 W at 5 V (est, DEPLOY_CORE sections 2 and 4; the SoC, board and camera shares
are est); capacitors 2.95 A rms ripple (sim, carrier circuit c7) on 10 mOhm ESR (spec) and fuses 1.88 mOhm cold
(spec), `hardware/carrier/copper_results.md` and PCB_SPEC section 5; carrier copper 0.14 W (calc, copper_results.md
hover row); ESP32-S3R8 at 160 MHz with Wi-Fi off about 50 mA at 3.3 V (est from the Espressif modem-sleep table plus
PSRAM), SGM6029 94 % (spec, electrical.md), XIAO input diode 0.39 V at 0.1 A (spec, electrical.md); 3901-L0X 40 mA at
5 V (spec, electrical.md); VL53L5CX 216 mW typical in continuous mode at 2.8 / 1.8 V and 430 mW maximum (spec, ST
AN5657), 313 mW at 3.3 / 3.3 V (spec, ST community answer), 0.31 W used; GNB pack resistance not published, 10 mOhm
(est). Pack leads and A30 plugs, the motor leads and the motors are outside this model.

## 4. Materials

Board conductivity from Graebner 1995 (Electronics Cooling, October 1995): glass-epoxy 0.8 W/(m K) in plane and 0.59
through the thickness, copper layers 385 +/- 15 W/(m K) (spec); board value k_in = 0.8 + 350 f, k_through =
1 / (1.69 (1 - f) + 0.0026 f), f the copper thickness fraction, within 10 % of measurement. Pure copper 401 W/(m K),
silicon 148 W/(m K), 2330 kg/m3, 712 J/(kg K), air at 300 K: Incropera and DeWitt, Fundamentals of Heat and Mass
Transfer, 6th ed., Tables A.1 and A.4 (spec). PLA: 0.13 W/(m K) (spec, heat.md [PL1]), printed 0.18 to 0.20 (spec,
[PL2]), 1240 kg/m3 (spec, Bambu TDS), 0.16 used.

Every board uses its in-plane value in all directions. Through a 0.8 to 1.2 mm board the true value gives 1.2e-3 to
1.9e-3 m2 K/W, under 5 % of an air film of 10 to 30 W/(m2 K) (calc) on the board faces, but not on the small solid
contacts (see the corrections at the top). The orthotropic form was tried first and made the coupled run unstable. Steady state: density and cp do not enter the answer.

| Region | k used, W/(m K) | k through the board, not used | rho, kg/m3 | cp, J/(kg K) | Tag | Basis |
|---|---|---|---|---|---|---|
| shell | 0.16 |  | 1240 | 1250 | (spec) | PLA, 0.13 to 0.20; PL |
| matrix | 35.1 | 0.656 | 2544 | 854 | (calc on est) | 4 layers 1 oz, 70 % copper per layer (est), 1.0 mm (est); GRB |
| carrier | 17.61 | 0.622 | 2190 | 960 | (calc) | 2 layers 1 oz, copper 50 % top, 60 % bottom (calc from the layout), 0.8 mm; the four capacitor cans take the same properties (est); GRB, CU |
| xiao | 35.1 | 0.656 | 2544 | 854 | (calc on est) | as the Matrix (est); shield and USB blocks too; GRB |
| maixcam | 29.38 | 0.644 | 2428 | 885 | (calc on est) | 1.2 mm (CAD), layers est; GRB |
| soc | 148 |  | 2330 | 712 | (spec) | silicon at 300 K; INC |
| camera | 1 |  | 1500 | 1100 | (est) | board, lens holder and lens;  |
| links | 3.5 |  | 4000 | 500 | (calc on est) | two 20 AWG battery leads, 15 mm, 0.0135 W/K each (calc), as blocks of 0.011 to 0.024 W/K; the 14 header pins in their sockets, 0.050 W/K (calc), as two blocks of 0.029 W/K (low, so the XIAO side errs hot); INC |
| packs | 25 | 0.8 | 1940 | 1000 | (est) | pouch lump, along-layer value used in every direction (across the layers 0.8, est: the 9 mm stack then adds about 0.2 K at 0.19 W, calc); density from 21 g in 9 x 18.5 x 65 mm (calc); DRK |
| sensors | 13.05 | 0.613 | 2098 | 993 | (calc on est) | 2-layer boards (est); GRB |
| trapped | 0.0263 |  | 1.16 | 1007 | (spec) | air pockets the mesh closes off, as still air; INC |

Limits for the peak table:

| Region | Limit, C | Basis |
|---|---|---|
| matrix | 85 | STM32G473CEU6 ambient rating (suffix 6), HT [ST]; FET corners compared with the same line |
| carrier | 105 | APXF capacitor rating, 105 C (PCB) |
| xiao | 65 | ESP32-S3R8 ambient rating without PSRAM ECC (E3) |
| soc | 80 | DEPLOY_CORE step 8 gate (SoC 80 C or less) |
| maixcam | 80 | as the SoC gate |
| camera | 60 | GC4653 rating not found; 60 C (est) |
| sensors | 85 | VL53L5CX -30 to 85 C (spec, ST); 3901-L0X rating not found |
| packs | 60 | Li-ion discharge upper limit used in thermal.md (spec of the P30B; GNB not published) |
| shell | 54 | PLA heat deflection at 1.8 MPa (PL) |
| links | 105 | carrier pads |

## 5. Mesh check

blockMesh, snappyHexMesh (multi-region, 2 ranks, 559 s (sim log)), a column clean-up (`subsetMesh`, see below), topoSet,
`splitMeshRegions -cellZonesOnly`, then `checkMesh -allRegions -constant` (`mesh/log.checkMesh`,
`out/mesh_check.csv`). Zero failed checks in all 12 regions (sim mesh):

| Region | Cells | Separate parts | Max non-orthogonality, deg | Max skewness | Max aspect ratio | Failed checks |
|---|---|---|---|---|---|---|
| fluid | 1,152,925 | 1 | 65.0 | 3.86 | 14.3 | 0 |
| camera | 10,190 | 1 | 52.7 | 3.23 | 3.7 | 0 |
| carrier | 16,176 | 1 | 38.6 | 2.39 | 3.2 | 0 |
| links | 8,112 | 4 | 27.4 | 0.78 | 1.9 | 0 |
| maixcam | 10,212 | 1 | 37.8 | 3.61 | 3.3 | 0 |
| matrix | 7,080 | 1 | 23.7 | 2.29 | 3.2 | 0 |
| packs | 93,840 | 2 | 40.2 | 2.4 | 3.4 | 0 |
| sensors | 6,708 | 2 | 39.7 | 3.6 | 3.5 | 0 |
| shell | 194,059 | 24 | 65.0 | 3.72 | 34.2 | 0 |
| soc | 800 | 1 | 7.9 | 0.11 | 1.3 | 0 |
| trapped | 107 | 16 | 41.8 | 3.09 | 7.9 | 0 |
| xiao | 7,138 | 1 | 30.0 | 0.52 | 1.8 | 0 |

What the default check does not show, stated so it is not lost: snappyHexMesh ends with 199 faces it calls illegal
under its own stricter rules; `checkMesh -allGeometry` on the air finds 2,956 cells with a small determinant and
68,403 concave cells (warnings, `out/diag/log.checkMesh.fluid.allGeometry`). They sit in thin gaps between parts. The
shell's 24 parts are the six printed bodies plus pieces cut off by the columns; every part touches air or a column face.
In the first mesh snappy kept the inside of rotor column 2 as a zoned island (it showed as PLA filling the column);
`tools/mesh.sh` now removes every cell left inside a column before the split.

## 6. Numerics, and what failed first

Settings (spec): air SIMPLE with relaxation U 0.5, p_rgh 0.7, h 0.95, k and omega 0.7; linearUpwind for U and h,
upwind for k and omega, Gauss linear limited 0.333 for diffusion. Solids: one steady solve per iteration, GAMG, Gauss
linear uncorrected, no relaxation. 2 ranks (scotch).

Before this set-up the first runs diverged within 5 to 15 iterations (sim), each with temperatures falling far below
the room at the same few places (the carrier prong tip over its post at (-12, 16, 2.7) mm, the range module's
corners, the front pack beside the divider):
1. Orthotropic boards (constAnIso, directionalSolidThermo), radiation on: diverged, crash at iteration 15.
2. The same without radiation, then with contact layers on both sides, then with uncorrected solid diffusion, then
   with h under-relaxed to 0.7 (stable, but the boards stopped heating), then with those contacts made adiabatic,
   then with implicit coupling (`useImplicit`, serial; the 2-rank split cannot keep the coupled faces together):
   all still diverged except the under-relaxed one.
3. Isotropic boards: bounded from the first iteration (min air 24.4 to 25.0 C (sim) against the 25 C inflow).
The cause was not established on 29 Nov; the bench of 30 Nov puts it in the coupling between orthotropic boards, not
in the board equation (corrections, top). Isotropic boards are used. A warm start of
smoke leg 2 from leg 1 (`make_case.py --init`) blew up in 2 iterations when the outlet moved (the floor velocities
jumped from leg 1's to the parent's); leg 2 was restarted from the parent field. Logs of the failed runs are in
`out/smoke_attempt1/` and `out/diag/`.

## 7. Smoke run, hover, 25 C room (NOT converged)

Two legs on 2 ranks, 300 iterations each, both started from the parent's air field and solids at 45 C:
- Leg 1, `smoke_T25/` (outlet on the box floor): stable and bounded, but the jets slowing inside the box turned their
  kinetic energy into heat in the air. At iteration 300 (sim): enthalpy out 36.0 W, kinetic energy in 32.8 W, open-face
  diffusion out 1.3 W, against 6.95 W of electronics; the air balance read -28 % and was still moving. Wall time
  1587 s, 5.3 s per iteration at a machine load of 10 to 25.
- Leg 2, `smoke_T25b/` (outlet on the box top, every other open face fixed): the case `run_full.sh` uses. Wall time
  1186 s, 3.95 s per iteration at a load of 5 to 10.

Energy balance of leg 2 (sim, W; `smoke_T25b/balance.csv`, every 10 iterations; heat input 6.95 W (calc)):

| Iteration | Into the air through all walls | Out through the cut duct walls | Enthalpy out | Kinetic energy out | Diffusion out | Net mass out, mg/s | Coupling, % | Air, % | Overall, % |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 8.05 | 0.34 | 8.46 | 0.90 | 0.18 | -0.71 | +20.7 | +21.4 | +42.1 |
| 50 | 6.98 | 0.21 | 6.14 | 0.88 | 0.21 | 0.03 | +3.5 | +3.5 | +7.0 |
| 100 | 6.99 | 0.16 | 5.91 | 0.88 | 0.26 | 0.28 | +2.8 | +0.8 | +3.6 |
| 150 | 6.85 | 0.13 | 5.80 | 0.88 | 0.13 | 0.01 | +0.4 | -0.7 | -0.3 |
| 200 | 6.76 | 0.18 | 5.65 | 0.88 | 0.14 | -0.17 | -0.3 | -1.3 | -1.5 |
| 250 | 6.79 | 0.19 | 5.81 | 0.88 | 0.12 | 0.04 | +0.4 | +0.3 | +0.6 |
| 300 | 6.81 | 0.18 | 5.84 | 0.88 | 0.11 | 0.02 | +0.4 | +0.4 | +0.8 |

Coupling = (walls + duct - input) / input: what the solids give up against what the air and the jets take. Air = (all
out - walls) / input. Overall = (all out + duct - input) / input. Means over iterations 160 to 300 (sim,
`tools/converged.py`): coupling +0.13 %, air -0.30 %, overall -0.17 %, spread 0.9, 1.7 and 2.3 %. The coupling and
the energy balance close inside 1 % from about iteration 150. The kinetic energy term is fixed by the face values
(0.88 W, sim): with every face but the top fixed, it no longer drifts.

Peaks at iteration 300 (sim, leg 2; leg 1 in brackets). Not converged: the Matrix peak still moved -1.1 K over the
last 140 iterations with a 4.2 K spread, so no margin here is a result.

| Region | Peak, C | Where, mm | Limit, C | Margin at iteration 300, K |
|---|---|---|---|---|
| Matrix board | 75.1 (81.2) | (13.7, 16.2, 5.8), the +x +y ESC corner | 85 (MCU ambient rating, spec) | 9.9 |
| Matrix ESC corners | 67.3 to 75.1 | four corners | 85 (same line) | 9.9 |
| Links (battery leads, header pins) | 62.4 (68.0) | lead block under the Matrix edge | 105 (carrier pads) | 42.6 |
| SoC (SG2002 block) | 49.2 (51.2) | top of the MaixCAM | 80 (DEPLOY_CORE step 8 gate) | 30.8 |
| MaixCAM board | 48.7 (50.6) | | 80 | 31.3 |
| Carrier | 45.4 (50.7) | (1.7, -11.1, 3.4), under the battery leads | 105 (capacitor rating, spec) | 59.6 |
| Carrier capacitors | 35.1 to 38.5 | C1 to C4 | 105 | 66.5 |
| PLA shell | 43.4 (52.5) | (-10.6, 35.8, 1.7), the tray pocket at the MaixCAM edge | 54 (HDT at 1.8 MPa, spec) | 10.6 |
| Range and flow sensors | 37.9 (37.8) | range module | 85 (VL53L5CX, spec) | 47.1 |
| Camera | 33.4 (33.6) | | 60 (est) | 26.6 |
| XIAO | 32.0 (36.0) | under the shield | 65 (ESP32-S3R8 ambient, spec) | 33.0 |
| Packs | 27.7 (30.2) | front pack | 60 (est) | 32.4 |

Air peak 75.1 C (sim) is the air touching the Matrix corner. Board temperatures, not junctions: the FET and SoC
junctions sit above these by their own package resistances, which are not published for these parts.

What leg 1 against leg 2 shows: the outlet choice alone moved the Matrix peak by 6.1 K and the PLA peak by 9.1 K at the
same iteration (sim). Part of that is the unconverged state; part is that the outer flow condition sets the vent
flow. Treat the outer coupling as the largest modelling uncertainty after the ESC loss (section 9).

Figures (ParaView 6.2.1 pvbatch, `tools/pv_figs.py`; temperature in C, cells within 0.3 K of room left white, cut
outlines in black; smoke run, NOT converged):
- `out/cht_smoke_T25b_it300_section_x0.png`: section x = 0 from the nose. Matrix plate at 70 to 75 C over the carrier
  cut-out (sim); its warm air goes down through the cut-out and the tray window, with a layer of room-temperature air
  between the Matrix and the PLA shield above it; MaixCAM and SoC at 44 to 49 C (sim); a pocket of room-temperature air
  beside the front pack under the -y cap vents.
- `out/cht_smoke_T25b_it300_section_y2.png`: section y = 2 mm from the right. The Matrix plume leaves through the
  floor window under it; packs near 27 C (sim).
- `out/cht_smoke_T25b_it300_section_z5.png`: section z = 5.3 mm from above. Hot corner of the Matrix at +x +y; warm air
  drifts toward the -y arm (carrier side) and the MaixCAM arm.

## 8. Full run

`./run_full.sh [np] [iterations]` (defaults (spec) 2 ranks, 4000 iterations per case). It reuses `mesh/` and
`mesh/parent_map.npz`, writes `hover_T25/` and `hover_T30/` (`tools/make_case.py`, `tools/run_case.sh`), then
`tools/balance.py` (balance.csv, peaks.csv, zones.csv), `tools/converged.py` and the ParaView figures in `out/`.
Pass line for a converged case (spec): the three closures inside 1 % of the heat input as means over the last 500
iterations, and every region peak drifting less than 0.2 K between the two halves of that window (the air under the
canopy does not settle to one steady state in SIMPLE, so means are judged, as the hover CFD's forces were). If a case does not pass, restart it (`startFrom latestTime`) with a larger
`endTime` in its `system/controlDict` and run `tools/run_case.sh <case> <np>` again.

Time: 4000 iterations per case at the smoke run's 3.95 to 5.3 s per iteration on 2 ranks (sim logs; machine load 5 to
25) is 4.4 to 5.9 h per case, 9 to 12 h for both rooms, plus about 5 min of set-up per case. On 6 free ranks about
4 h for both (est, not timed). Whether 4000 iterations converge the peaks is not known: at iteration 300 the Matrix peak
still drifted about 1 K per 140 iterations.

## 9. Open problems

1. Not converged, full run not done. Only the 25 C room has run, 300 iterations per leg. The 30 C case is set up in
   `run_full.sh` and not run. For forced convection with fixed properties it should sit about 5 K above the 25 C case
   (calc); buoyancy makes it not exact.
2. Radiation is off, which errs hot. Matrix at about 75 C among surfaces near 35 C: 4 e sigma T^3 = 7.2 W/(m2 K)
   (calc, e 0.9 est) on 1.74e-3 m2 adds about 0.013 W/K to its roughly 0.08 W/K, about 5 to 8 K off the Matrix peak
   (calc, est). The fvDOM option (`make_case.py --rad 1`) is written but has only run inside the first, unstable set-up
   (section 6); it has not run on the stable one.
3. ESC loss. The 4IN1's FETs are not published. 6 to 25 mOhm per FET at 25 C (est) gives 0.28 to 0.85 W per stage
   (calc); plug contacts at 2 to 20 mOhm (est) give 0.06 to 0.51 W per motor (calc); together the Matrix carries 2.4
   to 6.1 W (calc) against 3.51 W used. Motor-contact route A (PCB_SPEC section 2, D2) settles the contact share. A
   Matrix rise of about 50 K at 3.5 W (sim, not converged) scales to about 35 to 85 K over that band (calc, linear),
   so the 85 C line is inside the load uncertainty.
4. Outer coupling. One way, from a hover CFD that cfd.md marked superseded on 29 Nov 2026 (rotorDisk and three meshes
   being run). Re-map from the new hover case: point `parent_hover/` at it and run `tools/map_parent.py mesh`. The
   two smoke legs differ by 6 K (Matrix) and 9 K (PLA) on the outlet choice alone (section 7). A fully coupled check
   (rotors as actuator disks inside the box, or the box boundary moved further out) is not done.
5. Still air on the ground. After landing the prop wash stops while the MaixCAM, XIAO and flight controller stay
   powered; heat.md found the board peaks there for the earlier build. Not set up here; needs a case with the box
   faces open to still air (natural convection only).
6. Board-level model. Part placements on the Matrix (ESC corners), the SoC position and side, and the 1.5 mm damper
   stand-off are estimates. No junction temperatures. Board conductivity isotropic at the in-plane value (section 4).
7. Contacts and links are estimates: foam pads, board-to-PLA gaps, battery lead conductance (0.011 to 0.024 W/K
   per lead as modelled against 0.0135 W/K for 15 mm of 20 AWG, calc), XIAO pins (0.029 W/K modelled against
   0.050 W/K, calc, so the XIAO errs hot).
8. Mesh. One mesh only: no grid-convergence check. 2,956 under-determined and 68,403 concave cells in thin gaps
   (section 5). The orthotropic boards could not be run on it.
9. Loads not in the model: pack leads and A30 plugs, motor leads, the 24 A burst (bursts are a transient; the steady
   model cannot hold them), the ELRS element, Wi-Fi on the ground.
10. The parent's nose holds the earlier range module; the Pololu 3417 here sits in the same nose without changing
    the outer shape.

## 10. Files

| Path | What |
|---|---|
| `run_full.sh` | the full run, both rooms |
| `tools/make_geom.py` | solid parts as closed STL (metres) and `geom.json` (source boxes, columns) from the CAD scripts |
| `tools/make_mesh_case.py`, `tools/mesh.sh`, `tools/regions.py`, `tools/mesh_table.py` | mesh case, mesh, region list, check table |
| `tools/map_parent.py` | samples the hover CFD at the open faces (`mesh/parent_map.npz`, `mesh/parent_map.json`) |
| `tools/inputs.py`, `tools/tables.py` | every load, material, contact layer and limit with its tag and source; the tables above |
| `tools/make_case.py`, `tools/run_case.sh` | writes and runs one case |
| `tools/balance.py`, `tools/converged.py`, `tools/tminmax.py` | energy balance, peaks, convergence test, log reader |
| `tools/pv_figs.py` | ParaView figures (pvbatch) |
| `tools/foamio.py` | small OpenFOAM ASCII reader and writer |
| `mesh/` | the split mesh, logs, `regions.json`, `parent_map.*` |
| `parent_hover/` | links to the parent case (read only) and the sampling log |
| `smoke_T25/` | smoke leg 1 (outlet on the box floor): logs, `balance.csv`, `peaks.csv`, `zones.csv`, iteration 300 |
| `smoke_T25b/` | smoke leg 2 (outlet on the box top, as `run_full.sh`): the same files |
| `out/` | `mesh_check.csv`, `input_tables.md`, figures, logs of the failed first runs |

Reproduce from nothing: `python3 tools/make_mesh_case.py mesh --np 2 && tools/mesh.sh mesh 2 && python3
tools/map_parent.py mesh`, then `./run_full.sh`. Smoke leg 2: `python3 tools/make_case.py mesh smoke_T25b --room 25
--iters 300 --write 100 --rad 0 --np 2 && tools/run_case.sh smoke_T25b 2`. Leg 1 needs `OUTLET = "zmin"` and prghPressure there in
`tools/make_case.py`.

## 11. Source keys used in the tables

- CU: `hardware/carrier/copper_results.md` and `copper_solve.py` (hover row: two packs, 8.7 A, 2.95 A rms ripple per
  capacitor, copper 0.14 W).
- PCB: `docs/review/PCB_SPEC_2026-11-22.md` section 5 as quoted in DEPLOY_CORE section 4 (JFC2410-2200TS 1.88 mOhm cold;
  APXF6R3ARA221MF61G 10 mOhm, 105 C).
- EL: `docs/record/notes/electrical.md` (3901-L0X 40 mA; Schottky and XIAO input diode drops; SGM6029 93 to 96 %).
- HT: `docs/record/notes/heat.md` sections 2 and 3 and its source list ([M1] GTS V3 manual, [BG] Matrix listing, [ST]
  STM32G473 suffix 6, [E3] ESP32-S3 data sheet, [PL1], [PL2], [BP] PLA data).
- ST5: ST AN5657 and an ST community answer on VL53L5CX power, from search extracts, the documents not opened.
- GRB: J. E. Graebner, Thermal conductivity of printed wiring boards, Electronics Cooling, October 1995.
- INC: handbook values (Incropera and DeWitt tables) quoted from memory, not checked.
- DRK: Drake et al. 2014, J. Power Sources 252, quoted from memory, not checked (wound Li-ion cell, 0.20 W/(m K)
  across the layers, about 30 along them).
- PL: heat.md sources [PL1], [PL2], [PL3] and [BP] (Bambu PLA Basic TDS).
- CFD: `sim/aero_campaign/quatrefoil_r3_v_hover_m1`, iteration 1500, and its `postProcessing/film/film.dat`.
