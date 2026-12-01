# 21700 cell variant of frame B v3.3

> Computed on frame v3.3d (109.4 g). Frame v3.4 adds 0.81 g of cell end stops to both builds, which moves every
> time below by about 0.1 min and every thrust-to-weight by about 0.02; `docs/record/notes/cells.md` holds the v3.4 run.


Feasibility study by simulation and CAD checks. Nothing is built, printed or released. Folder: `cad/variants/c21700/`
(README, `attempts.json`, `runs/`). Tags: (CAD) check file value, (spec) data sheet, (sim) cell model of `cells.md`,
(calc) derived here, (est) estimate.

## 1. What was changed per attempt

| Run | Change (CAD parameters) |
|---|---|
| 01 | none: the copy reproduces the released checks |
| 02 | cell 21.7 mm diameter, 70.3 mm long, 75.2 mm with end caps and lead |
| 03 | 02 plus latch arm outer face to the canopy flank (11.05 mm) |
| 04a, 04b | 03 plus cell seat raised 0.1 mm and 0.6 mm |
| 05 | 03 plus canopy clearance 0.15, wall 0.45, end clearance 0.1 mm (latch 10.9 mm) |
| 06, 07 | 03 plus wheelbase 118 mm and 119 mm (from 114 mm) |

## 2. Check table, released against each attempt (CAD)

| Run | FAILS (count) | Cell to guard mm | Canopy to guards mm | Canopy overlap, guards / inflow mm3 | Canopy g | Frame + feet g |
|---|---|---|---|---|---|---|
| released | 0 | 3.34 | 0.96 | 0 / 0 | 3.82 | 23.17 |
| 02 | 3 | 1.99 | 0.00 | 11.4 / 176.8 | 4.78 | 23.14 |
| 03 | 3 | 1.99 | 0.00 | 11.4 / 176.8 | 4.78 | 23.43 |
| 04a | 3 | 2.04 | 0.00 | 11.4 / 178.3 | 4.79 | 23.44 |
| 04b | 3 | 2.29 | 0.00 | 11.4 / 185.4 | 4.86 | 23.48 |
| 05 | 4 | 1.99 | 0.00 | 4.4 / 88.6 | 3.75 | 23.41 |
| 06 | 1 | 3.47 | 0.68 | 0 / 0 | 4.78 | 23.85 |
| 07 | 1 | 3.85 | 1.07 | 0 / 0 | 4.78 | 23.96 |

FAILS text: 02 to 04b: canopy over the 4.0 g ceiling, canopy overlaps something, canopy too close to a guard or prop
inflow. 05: overlap and guard or inflow clearance remain, plus strap 0.15 mm to canopy and shell 0.15 mm to cell (both
under 0.2 mm). 06 and 07: canopy over the 4.0 g ceiling only.

## 3. Mass

- Frame and feet 23.17 g released, 23.96 g at wheelbase 119 (+0.79 g); canopy 3.82 g, 4.78 g (+0.96 g). Total +1.75 g (CAD).
- All-up, CAD sum at wheelbase 119 with a 70.0 g cell: 132.4 g plus the 1.8 g XT30 pigtail = 134.2 g (CAD). The cell
  model of `cells.md` uses +3 g for frame and canopy (est), giving 135.4 g (P45B, 70 g) and 136.4 g (P50B, 71 g), 1.2 to
  2.2 g above the CAD sum; the effect on hover time is about 0.2 min (est).

## 4. Thrust-to-weight (calc)

Vendor 107 g per motor at full output [spec, DEPLOY_CORE.md]; thrust about output squared.

| Cell | All-up g | T:W full output | T:W at 70 % output limit |
|---|---|---|---|
| P30B (released) | 109.4 | 3.91 | 1.92 |
| P45B | 135.4 | 3.16 | 1.55 |
| P50B | 136.4 | 3.14 | 1.54 |

## 5. Verdict

Not a fit on parameters alone: runs 02 to 04b fail three checks and no latch, saddle or canopy-parameter change (runs
03 to 05) clears the canopy against the guards. The geometry clears only with a wheelbase of 118 mm (canopy to guards
0.68 mm) or 119 mm (1.07 mm, released 0.96 mm). That makes it a redesign of named features, not a parameter change:

1. Wheelbase 114 to 119 mm: every motor and guard position, arms, frame mass (+0.79 g), envelope 143.1 mm (released 139.6 mm).
2. Canopy: 4.78 g against the 4.0 g ceiling (run 05 trims it to 3.75 g but then collides with the guards and the strap).
3. SH cradle latch: arm in the plug path 0.244 mm3, arm face to inner rail -0.85 mm (released +0.7 mm). Not in FAILS.
4. BT2 lead position: 30.1 mm3 inside the capped cell, `valid_for_this_cell` false. Not in FAILS.
5. Cell length: the CAD cell is 70.3 mm; the 50S sheet maximum is 70.62 mm (spec), 0.32 mm longer.

## 6. To redo before anything is printed

- Print coupons (lip duct throat, snap, canopy) at the new wheelbase and canopy; the released coupons are for 114 mm.
- Plates: frame, canopy, feet and latch plates regenerated and re-checked with `print-export-check`; none of the released plates apply.
- Structural analysis (`sim/fe`) with 70 to 71 g of cell instead of 47 g and 5 mm longer arms.
- Aerodynamics and power: the guard study and the hover power model are calibrated at 109 g and 114 mm; at 136 g the
  cell model gives 34.4 W (sim) and 8.7 A at the start (sim). Thermal and electrical notes for a 21700 saddle and holder.
- Drawings: `cad/frame_b/drawings/` for the variant; CG and mass list (CG 0.66 mm off the thrust centre at wheelbase 119).

## 7. Integrity

`cad/frame_b/out/checks.json`, `checks_canopy.json` and `params.json` are byte-identical to `runs/00_released_reference/`;
all other files outside `cad/frame_b/drawings/` are older than `attempts.json` (details in the variant README, section 4).
