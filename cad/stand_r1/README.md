# Thrust stand r1: design note

One GTS V3 1003 on the owned scale, rotor hanging upside down. Designed only: nothing printed, bought or measured.
Tags: (spec) (calc) (sim) (est) (CAD) read off the solid. Every dimension is in `params.py` with its source.

## Choice: thrust presses the scale

The module hangs inverted: prop below the pod, wake up into the room, thrust down on the pan. The old frame B stand
lifted the scale, blew on the table and needed ballast against tipping. Upright, an arm 3.5 mm wide across the far wake
costs about 3 gf of 32 (calc, 0.5 x 1.2 x 16^2 Pa x 3.5 x 46 mm x Cd 1.2). Inverted there is no arm in the wake, no wake on
the pan or bench, no tipping moment (the rotor axis passes through the foot), and the sign is plain: thrust is positive.
Cost: the intake faces the foot, so the clearance is on the inflow side (below).
Not in this stand: cap, body wall at r 29.25 above z 15 on the inboard side of the flight duct, other rotors.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Prop radius, blade plane z | 25.4, 11.6 mm | `r3_layout.py` RP, ZPROP (spec) |
| Duct inner r, lip r, wall; tip gap | 26.25, 2.5, 0.77; 0.85 mm | `r3_layout.py`, cut from the r5 STEP (CAD) |
| Motor holes | 3 x 1.8 on 6.6 mm, pod 1.6 thick | `r3_build.py` hub_units, unchanged by the cut |
| Motor axis to Matrix centre | 58.44 mm | `r3_layout.py`: motor (-40.31,-40.31), Matrix +2.0 y (calc) |
| Matrix outline, holes | 29.5 (assumed, not published), 25.5 (spec) | `cad/frame_b/params.json` |
| Motor, prop, Matrix mass | 3.45, 0.5 (est), 3.6 g | `docs/BOM.csv`, `pid_tuning.md` |
| 2p coin | 25.9 x 2.03 mm, 7.12 g (spec) | `cad/frame_b/stand.py` |
| Everything else in `params.py` | design choices | (est) |

## Checks (CAD, `checks.json`; slicer, `print/slice_report.json`; air and electrics, `calc_out.txt`)

| Check | Result |
|---|---|
| Parts | Every solid valid, single, mesh closed. No overlap between stand, yoke, coupons, board, prop (the motor bell meets the two locating pins by 3.5 mm3, as r5) |
| Coupon C throat | Gap 0.85 mm at the blade plane all round (72 rays, CAD). No material inside the throat between spokes and lip |
| Coupon C is cut, not reshaped | r5 frame STEP cut by r 27.16 below z 12.6, r 28.40 to z 13.6, r 28.75 above; three arms added outside r 26.77. Duct 2.74 g (CAD). Lead slot kept. Body wall inboard at r 29.25 and the tray boss are cut away |
| Coupon A | r5 pod, spokes and pins inside r 26.25, duct removed, arms from r 25.65 outward (outside the 25.4 tip circle) |
| Clearances | Prop to anything but the coupon 11.8 mm. Board to duct lip 9.6 mm. Fins from r 52 (2.05 R), yoke bore r 43 (1.69 R) |
| Prop plane | 149.4 mm, 2.94 D above the foot; 126.4 mm, 2.49 D above the coin cup. Foot-image velocity 0.02 m/s = 0.25 % of induced at the disk; pan suction 0.003 gf (calc) |
| Masses | Frame 70.4, yoke 24.7, coupon 5.3 (slicer); motor, prop, Matrix, screws 9 (est), capacitor and stubs 8 (est), 4 coins 28.5. Weighed 154 g, CG about (1, -5, 79) mm (solid-PLA masses). With 60 g thrust 214 g; reversed 60 g covered 2.6 times |
| Tipping | Foot edge 22 deg off plumb from the CG (solid-PLA masses, hard foot; less on pads). About 30 gf sideways at the rotor plane tips it (calc at 154 g), so three cords at z 126, one per fin, 3 to 5 mm slack |
| Shield foot | Slot 3.6 wide, 20 deep, full 24 mm depth, open both ends (CAD). Base 30 mm toward the scale, 80 mm away |

## Modes (sim, `fe/`, CalculiX 2.23 and gmsh from the FreeCAD bundle)

Solid PLA E 3000 MPa, all joints bonded, motor on the whole pod face, infill and screws not modelled, damping 0.02 (est). Real printed parts are lower.

| Case | First modes, Hz | Foot force per 0.01 g mm unbalance, worst 150 to 720 Hz |
|---|---|---|
| Coupon C, foot fixed to a hard pan | 96, 118, 129, 238 | 52 gf side, 44 gf vertical (near 515 to 526 Hz) |
| Coupon C, foot on 6 foam pads | elastic 216 up | 1.0 gf side, 1.0 gf vertical, oscillating |
| Coupon A, fixed / pads | 96 up / 216 up | 31 side and 70 vertical / 1.4 and 0.7 gf |

- **The first bending mode is not above 620 Hz**: fixed 96 Hz. The case is isolation: on the pads the elastic modes start near 216 Hz, the rigid-body modes are 63 Hz vertical and **13 Hz rocking** (calc at 154 g, est foam), and the scale
  reads the mean. Rocking was missing from the first issue, which gave only the vertical figure (and at 250 g). The oscillating force is zero-mean, 1 to 2 gf at 0.01 g mm, scaling with the real unbalance (unknown).
- **Accept the rig on the numbers, not the model:** 10 s spread 0.10 g or less at rest; 9 pads for 6 (78 and 15 Hz) moves the hover thrust 0.15 g or less.
- **Coupon modes cross 1P.** Hub modes near 515 to 540 Hz (C) and 485 Hz (A): hub motion 9 and 8 um per 0.01 g mm at 31,600 and 30,000 rpm. The aircraft has the same kind of modes (`sim/fe_quatrefoil/RESULTS_r5.md`). A hover row is not skipped for a mode: it is re-taken with +20 g on the yoke lugs (MOTOR_TEST.md). +20 g on the stand barely moves a hub mode, so that is a bias check.

## Print

P1S 0.4, PLA, Textured PEI 55 C, 0.20 mm, from `slice.py`. No printing was done. Totals 6 h 24 min, 165.9 g of filament (S1 is slowed above z 90).

| Plate | Time | Filament | Support |
|---|---|---|---|
| S1 stand frame, upright, 3 walls, 20 % gyroid, 5 mm outer brim, all speeds capped at 60 mm/s above z 90 | 3 h 14 min | 70.7 g | none |
| S2 yoke, flat | 55 min | 24.7 g | none |
| S3 coupon C, flight way up | 25 min | 6.6 g | 1.3 g, under the inboard lip ledge (1.4 mm wide at z 13.6, also in the flight frame) |
| S4 coupon A | 14 min | 2.8 g | none |
| S5 four shield feet | 1 h 35 min | 61.2 g | none |

Overhangs: fins lean 25 deg at most from vertical (calc); fin bosses start on a 48 deg cone. Yoke nut pockets open at the bed and bridge 5.7 mm over the M3 hole: clear the hole by hand. Walls: stand 8 mm fins, yoke
5 mm; the duct wall 0.77 mm, spokes 0.76 to 1.24 mm are the flight frame's (two arachne lines, under 2 x 0.42). Layer adhesion: fins carry bending across layers, the load is tens of gf; a thrown blade (52 N at 616 Hz) is beyond any check here and needs the cord and the panel.
Slicer flags no warnings. `drawing/stand_r1_sheet.svg` is a TechDraw-projected outline sheet with the key sizes, not a toleranced drawing.

## Confirm before printing

1. Scale platform takes a 72 mm foot (`FOOT_R` in `params.py`) with its cover off, capacity 300 g or more, 0.01 g; the draught cover does not foul the fins (they reach 70 mm radius above z 80).
2. Matrix: outline 29.5 mm, holes, motor socket position and lead reach (about 43 of 50 mm (est)). The board goes on posts with 1.2 pilots.
3. M3 x 10, x 12 screws, nuts 5.5 AF, 2p coins (4 for the cup, 3 for +20 g), two masses near 20 and 50 g, foam tape in hand.
4. Supply gives 4.7 A for the first session (3 A motor plus 1.7 A bleed), 7.7 A for 6 A (the owner's is unconfirmed). Whether its minus is earthed. Scope and meter models.
5. Prop diameter calliper reading 50.8 (gap 0.85 relies on it).

## Rebuild

`./run_fc.sh build.py log.txt`, then `python3 calc.py > calc_out.txt`, `python3 fe/modal.py <work> C fixed`, `python3 fe/response.py <work> C_fixed_3000`, `python3 slice.py <work>`, `./run_fc.sh drawing/make_sheet.py log.txt`, `ngspice -b elec/bench_bus.cir`.
Run `build.py` before `modal.py` (it reads the BREPs in `fe/`). The prop-plane and pads items are not checked on hardware.
