# ELRS receiver antenna, final build: placement and uplink fade margin

Quatrefoil r3 body, carrier rev A, two GNB 1050 mAh packs, BetaFPV Matrix 1S 4IN1. Prediction only: nothing is
built or measured. Tools: MATLAB R2026a, Antenna Toolbox 26.1 (method of moments, `customAntennaStl` on meshes written
by `rf_fb_mesh.m`), Communications Toolbox `fspl`. Scripts `sim/rf/rf_fb_*.m`, all run by `rf_fb_run_all.m` with two
compute threads. Tags: (spec) published value, (sim) solver result, (calc) arithmetic from stated inputs, (calc on
sim) arithmetic on solver results, (est) assumed here.

## 1. Result

| Item | Standing up | Lying along the frame (as drawn) | Tag |
|---|---|---|---|
| Worst realized gain toward the radio over 360 deg of heading, 10 m (el 2.3 deg), any polarisation / vertical | -2.09 / -3.21 dBi | -13.27 / -14.04 dBi | (sim) |
| Standing up against lying | +11.2 dB any polarisation, +10.8 dB vertical; of which pattern 4.7 dB, match into 50 ohm 6.5 dB | | (calc on sim) |
| Fade margin left, obstructed path with a person between, 25 mW: 3 / 10 / 20 m | 30.5 / 15.3 / 6.4 dB | 18.9 / 4.2 / -4.7 dB | (calc on sim) |
| Fade margin left, one room, line of sight, 25 mW: 3 / 10 / 20 m | 49.7 / 39.6 / 33.6 dB | 37.2 / 28.8 / 22.9 dB | (calc on sim) |
| Clearance to pack / MaixCAM (15 mm rule) | 7.35 / 5.10 mm: fails by 9.9 mm | element 15.55 / 15.45 mm; its feed coax 9.40 / 3.74 mm | (calc) |

- The earlier note's "standing it up gains about 8 dB worst-case" (`docs/record/notes/rf_toolbox.md`, frame B with one
  18650) holds in sign. In this build the size depends on the feed: 4.7 dB from the pattern alone, 11.2 dB realized
  into 50 ohm against the drawn U.FL pigtail, 5.6 dB if the same pigtail's element is stood up on a mast (sim).
- The 0.03 mm clearance margin is to the MaixCAM, not to the pack. From `r3_layout.py` with the r3 check's 0.57 mm
  radius: 15.13 mm to pack 1 (margin 0.13 mm) and 15.03 mm to the MaixCAM (margin 0.03 mm) (calc, section 6).
- Each margin assumes the 50 ohm port, the estimated radio antenna (-2 dBi, -5 dBi obstructed), a 10 dB person,
  the ITU-R P.1238-10 office exponent and a level aircraft (section 7).

## 2. The antenna

- BetaFPV lists the receiver antenna of the Matrix 1S 4IN1 P1 HD, a sibling board, as "Copper wire 31mm length"
  (spec, read from a search extract; the page refused the fetch, HTTP 429, as for `rf_toolbox.md`). No listing of the
  plain 4IN1 names its antenna. 31 mm is a quarter wave at 2.44 GHz (30.7 mm, calc).
- The build documents draw something else: the "stock 31 mm U.FL antenna", a 1.13 mm coax from the board to a 31 mm
  element laid across the +y arm crest (`r3_layout.py` WIRE, BUILD.md section 4 step 7, DEPLOY_CORE section 6).
- The study takes each where it can physically go:
  - Standing up: the 31 mm wire soldered at the board exit, vertical (the intent of PCB_SPEC section 9). Exit on the
    board edge over the open fork end, frame (10.5, 16.75, 5.0) mm (est).
  - Lying along the frame: the drawn build. Coax from the exit to the element root (10.5, 24.95, 21.5) mm, 18.4 mm
    (calc); element along WIRE to (-7.5, 50.3, 21.5) mm, fed at the root. A soldered 31 mm wire cannot follow it.
  - Mast (comparison only): the same coax, the element vertical at the drawn root, to separate orientation from feed.

## 3. Model

| Conductor | Geometry (frame mm: x forward, y left, z up from the bed face) | Tag |
|---|---|---|
| Matrix board ground | 29.5 x 29.5 sheet, centre (0, 2.0), z 5.0 | (est) size and height, (calc) centre from r3 CARRIER dy |
| Carrier B.Cu ground | x -12.5 to 12.5, y -54.8 to -13.0 (board Y 15.0 to 56.8), z 2.5 | (calc) PCB_SPEC section 8; X width simplified (est) |
| BAT- lead | 2 mm strip, Matrix edge to carrier ground at x 0, the only ground joint | (est) |
| Packs, closed conductors, floating | x -9.6 to 55.4 and -76.2 to -11.2; y -9.25 to 9.25; z 12.3 to 21.3 | (calc) the r3_checks.py boxes; 9 x 18.5 x 65 (spec) |
| MaixCAM, closed conductor, floating | x -11.5 to 11.5, y 22 to 58, z 0.2 to 5.9 | (calc) r3_layout MAI |
| Motor bells, closed conductors, floating | 13.5 mm diameter at (+/-40.31, +/-40.31), z 1.6 to 10.8 | (spec) size, (calc) position, (est) z |
| Wire | strip 0.6 mm wide (a round wire of 0.30 mm), 31 mm | (est) diameter, (spec) length, sibling board |
| Coax | strip 2.26 mm wide (1.13 mm coax); its outer surface is a conductor joined to the board ground at the exit | (est) |

Left out: the PLA body and cap, the pack, A30 and motor leads, the XIAO, the range and flow sensors, the camera, the
Matrix's matching network (a plain 50 ohm port, est), the radio's real antenna and the pilot. The aircraft is level.
Radio at 1.2 m (est), aircraft at 0.8 m (spec, FRONTIER section 2.4): the radio is 7.7, 4.6, 2.3 and 1.1 deg above
the aircraft's horizon at 3, 5, 10 and 20 m (calc). "Worst" is the lowest gain over 360 deg of heading at that
elevation, 2 deg steps. Realized gain = gain less the mismatch into 50 ohm.

## 4. Checks on the model

| Check | This study's mesh route | Reference | Tag |
|---|---|---|---|
| Half-wave strip dipole, 0.47 wavelength | 69.3 - j9.6 ohm, 2.09 dBi | Antenna Toolbox catalog dipole: 68.7 - j11.3 ohm, 2.09 dBi | (sim) |
| Board-edge junction feed: 29.5 mm sheet, 31 mm strip in plane | 84.8 + j37.1 ohm, 2.34 dBi at zenith | the toolbox's own mesher (customAntennaGeometry, 2.5 mm): 85.1 + j33.3 ohm, 2.35 dBi | (sim) |
| Mesh 1.5 x denser, standing up (5481 against 2563 triangles) | 26.5 + j19.2 against 25.5 + j20.8 ohm; worst realized at 10 m -2.16 / -3.27 against -2.09 / -3.21 dBi | within 0.07 dB | (sim) |
| Mesh 1.5 x denser, lying (5527 against 2592 triangles) | 141.9 + j338.3 against 135.6 + j334.3 ohm; -13.15 / -14.03 against -13.27 / -14.04 dBi | within 0.12 dB | (sim) |

A strip fed on an interior sheet edge (three triangles on the feed edge) gave 0.9 + j16.7 ohm against the catalog
monopole's 48.2 + j37.3 ohm: that feed is not valid in this solver, so every feed here sits on a two-triangle edge.

## 5. Results (sim)

At 2.44 GHz; worst-heading gains at the 10 m elevation (2.3 deg). Mismatch into 50 ohm.

| Case | Z (ohm) | Mismatch, 2.400 / 2.440 / 2.479 GHz (dB) | Peak (dBi) | Worst gain, any / vertical (dBi) | Worst realized, any / vertical (dBi) | Worst heading, any / vertical |
|---|---|---|---|---|---|---|
| Standing up | 25.5 + j20.8 | 0.61 / 0.80 / 1.08 | 4.09 | -1.29 / -2.42 | -2.09 / -3.21 | 94 / 106 deg |
| Standing up, no packs | 34.8 + j12.3 | 0.18 / 0.23 / 0.39 | 2.49 | -0.35 / -0.96 | -0.59 / -1.19 | 146 / -20 deg |
| Lying along the frame | 135.6 + j334.3 | 6.84 / 7.32 / 7.72 | 3.83 | -5.95 / -6.73 | -13.27 / -14.04 | 4 / 124 deg |
| Lying, no packs | 149.9 + j340.0 | 6.85 / 7.15 / 7.42 | 3.54 | -4.44 / -4.86 | -11.59 / -12.01 | 0 / -28 deg |
| Mast at the crest | 212.7 + j387.8 | 6.70 / 7.12 / 7.50 | 4.64 | -0.58 / -1.25 | -7.70 / -8.37 | 36 / 118 deg |

Worst realized gain against distance, any polarisation / vertical (dBi, sim):

| Case | 3 m (7.7 deg) | 5 m (4.6 deg) | 10 m (2.3 deg) | 20 m (1.1 deg) |
|---|---|---|---|---|
| Standing up | -2.60 / -3.58 | -2.30 / -3.34 | -2.09 / -3.21 | -2.00 / -3.19 |
| Lying along the frame | -14.21 / -16.09 | -13.53 / -14.79 | -13.27 / -14.04 | -13.14 / -13.84 |
| Mast at the crest | -8.45 / -8.84 | -8.00 / -8.54 | -7.70 / -8.37 | -7.57 / -8.33 |

1. Standing up beats lying by 11.2 dB (any polarisation) and 10.8 dB (vertical) on worst realized gain at 10 m (calc
   on sim). The pattern gives 4.7 dB of it: a vertical quarter wave on the board edge radiates near evenly round the
   radio's elevation, while the horizontal element at z 21.5, 15.6 mm over the MaixCAM board, is weakest in vertical
   polarisation along its own axis (124 deg) and weakest in total nose-on. The match gives 6.5 dB: the drawn
   pigtail, fed at the element root against 18.4 mm of coax shield and the board, presents 135.6 + j334.3 ohm
   (7.32 dB into 50 ohm) where the soldered wire presents 25.5 + j20.8 ohm (0.80 dB). The 6.5 dB depends on a feed
   and a receiver input that are not published.
2. With the same pigtail, standing the element up at the crest (mast) gives 5.6 dB over lying (calc on sim).
3. The packs cost 1.5 dB standing up and 1.7 dB lying (worst realized, any polarisation; 2.0 dB each vertical), with
   the pack 7.35 mm from the standing wire and 15.55 mm from the lying element (calc on sim).
4. Standing up, the worst heading is side-on from +y (94 deg): the pack sits 7.35 mm behind the wire as seen from
   that side. Lying, it is nose-on (0 to 6 deg) for 5 to 20 m.
5. Across the 80 ELRS channels the mismatch moves by 0.47 dB standing up and 0.88 dB lying (sim): the PLA cap's
   detuning is not modelled; the earlier study bracketed it at +/- 3 % in frequency (`rf_toolbox.md` section 8).

## 6. Clearance (calc)

From the `r3_layout.py` numbers (pack boxes of `r3_checks.py`, MaixCAM box MAI), surface to surface: conductor axis
to the box or bell, less the conductor radius. Rule: no pack, lead or tall part within 15 mm of the wire (PCB_SPEC
section 15, `hardware/carrier/constraints.md`). Canopy top over the antenna 23.3 mm (calc, `build/heights.json`).

| Path | Radius (mm) | Pack 1 | Pack 2 | MaixCAM | Motor | Margin to 15 mm | Top against the canopy |
|---|---|---|---|---|---|---|---|
| r3 check: drawn element, WIRE_R | 0.57 | 15.13 | 26.21 | 15.03 | 28.27 | +0.03 (MaixCAM) | 1.8 mm under |
| Lying: element, 0.30 mm wire | 0.15 | 15.55 | 26.63 | 15.45 | 28.69 | +0.45 | 1.8 mm under |
| Lying: coax, exit to element root | 0.565 | 9.40 | 23.31 | 3.74 | 27.97 | -11.26 | under |
| Standing up at the exit | 0.15 | 7.35 | 22.81 | 5.10 | 31.09 | -9.90 | tip 12.7 mm above |
| Mast at the crest | 0.15 | 15.55 | 26.63 | 15.45 | 28.69 | +0.45 | tip 29.2 mm above |

- The noted 0.03 mm is confirmed as a number but belongs to the MaixCAM; the pack margin is 0.13 mm on the same
  radius. Both rest on nominal sizes: a pouch 0.13 mm wider, a little swell, or the MaixCAM's real height closes them.
- The A30 and pack leads are not in the layout, so the rule's "lead" clause is not checked.
- Standing up at the exit cannot meet the rule in this body: the exit is 7.5 mm from the pack side and 5.25 mm from
  the MaixCAM in plan (calc). It also needs a hole in the cap and a clip; in plan the wire is 12.6 mm from the edge of
  the nearest rotor disk (calc).

## 7. Uplink budget with the solved gain (calc on sim)

`rf_fb_budget.m`: the structure and inputs of `rf_elrs_budget.m` and `docs/record/notes/rf.md` section 2, with the
receiver gain and polarisation terms replaced by the worst realized gain above.

| Term | A: one room, line of sight | B: obstructed, person between | Tag |
|---|---|---|---|
| Radio output | 14 dBm (25 mW), 20 dBm (100 mW) | same | (spec) |
| Radio antenna | -2 dBi | -5 dBi | (est) |
| Receiver gain | worst realized, vertical polarisation (radio upright) | worst realized, any polarisation, less 3.01 dB for a mixed polarisation | (sim), (est) |
| Body | 3 dB | 10 dB, one person | (est); (spec) Januszkiewicz 2018 |
| Path loss | free space, `fspl` | ITU-R P.1238-10 office: 20 log10(2440) + 30 log10(d) - 28 | (calc) |
| Sensitivity | -104 dBm, D500 | same | (spec) |
| Fade allowance | 10 dB | 12.8 dB | (est), (calc) |

Fade margin left = received power - sensitivity - fade allowance (dB). Receiver gain in brackets (dBi).

| Antenna, path, output | 3 m | 5 m | 10 m | 20 m |
|---|---|---|---|---|
| Standing up, A, 25 mW | 49.7 (-3.6) | 45.5 (-3.3) | 39.6 (-3.2) | 33.6 (-3.2) |
| Standing up, A, 100 mW | 55.7 | 51.5 | 45.6 | 39.6 |
| Standing up, B, 25 mW | 30.5 (-5.6) | 24.2 (-5.3) | 15.3 (-5.1) | 6.4 (-5.0) |
| Standing up, B, 100 mW | 36.5 | 30.2 | 21.3 | 12.4 |
| Lying, A, 25 mW | 37.2 (-16.1) | 34.0 (-14.8) | 28.8 (-14.0) | 22.9 (-13.8) |
| Lying, A, 100 mW | 43.2 | 40.0 | 34.8 | 28.9 |
| Lying, B, 25 mW | 18.9 (-17.2) | 12.9 (-16.5) | 4.2 (-16.3) | -4.7 (-16.2) |
| Lying, B, 100 mW | 24.9 | 18.9 | 10.2 | 1.3 |
| Mast, A, 25 mW | 44.4 (-8.8) | 40.3 (-8.5) | 34.4 (-8.4) | 28.5 (-8.3) |
| Mast, B, 25 mW | 24.7 (-11.5) | 18.5 (-11.0) | 9.7 (-10.7) | 0.8 (-10.6) |

- Hand check, standing up, B, 25 mW, 10 m: 14 - 5 + (-2.09 - 3.01) - 10 - (39.75 + 30) = -75.85 dBm; -75.85 + 104
  = 28.15 dB; less 12.8 = 15.35 dB (calc).
- Against the hand budget (`rf.md` case B, 25 mW, 10 m: 5.45 dB left with an estimated -5 dBi antenna and a 10 dB
  polarisation term): 15.3 dB standing up, 4.2 dB lying.
- Lying, obstructed, at 20 m: 4.7 dB short of the allowance at 25 mW and 1.3 dB left at 100 mW. 100 mW needs the
  EU_CE_2400 listen-before-talk domain at D500 on both ends (`rf.md` finding 3).
- Line of sight in one room keeps 22.9 dB or more over the allowance in every case to 20 m at 25 mW.

## 8. Open problems

1. Which antenna the 4IN1 carries, soldered wire or U.FL pigtail, is not published. It sets the feed and with it the
   6.5 dB match term. Read the board on arrival; the U.FL route of BUILD.md step 7 applies only to a pigtail.
2. Placement and the 15 mm rule conflict in this body. Standing up at the exit is the better antenna (+11.2 dB on
   worst realized gain) but sits 7.35 mm from the pack and 5.10 mm from the MaixCAM and pokes 12.7 mm through the cap.
   The drawn lying route meets the rule for the element by 0.45 mm on a 0.30 mm wire (0.03 mm on the r3 check's
   radius, to the MaixCAM) while its coax passes 3.74 mm from the MaixCAM. The model includes the packs at those
   distances; the record gives no source for the 15 mm figure. The owner decides: move the exit, accept a
   documented exception, or change the antenna route.
3. The Matrix's receiver input impedance and matching are unpublished; 50 ohm is assumed.
4. Not modelled: the PLA body and cap (detuning), the pack, A30 and motor leads near the exit, the XIAO, sensors and
   camera, the pilot's hand and the radio's real antenna, a follow tilt of up to 12 deg, furniture and multipath (the
   fade allowances stand in), the MaixCAM's own emissions.
5. LNK-04 stays the evidence: 12 headings 30 deg apart at 10 m before props, including side-on from +y (the standing
   wire's worst) or nose-on (the lying element's worst), then with a person between.

## 9. Files

- `rf_fb_inputs.m` every input with its source; `rf_fb_mesh.m` the meshes; `rf_fb_check.m` the edge-feed check;
  `rf_fb_solve.m` the solves; `rf_fb_clearance.m` the clearances; `rf_fb_budget.m` the budget; `rf_fb_figs.m` the
  figures; `rf_fb_run_all.m` runs them in order.
- Meshes: `sim/rf/model_fb/*.stl` (metres). Results: `sim/rf/out_fb/rf_fb_solve.mat`, `rf_fb_gains.csv`,
  `rf_fb_clearance.csv`, `rf_fb_budget.csv`, `rf_fb_check.mat`.
- Figures, `sim/rf/fig_fb/`, each `.png` and `.pdf`, standing up and lying side by side at one scale:
  `rf_fb_geometry` (the solved meshes with the packs, feed marked), `rf_fb_pattern3d` (`pattern`, 3-D gain in dBi,
  one colour scale), `rf_fb_azimuth` (`patternAzimuth` at the 10 m elevation, total, with the vertical polarisation
  from `pattern`), `rf_fb_elevation` (`patternElevation` in the nose-tail and side planes). In this headless session
  the toolbox's `show` drew stray lines across the whole view although the STL it reads has no edge over 6.1 mm
  (calc), so the geometry figure draws the same STL triangles with `trisurf`, and the antenna inset of `pattern` is
  left out.
- `rf_elrs_budget.m` and its csv (the hand budget with estimated antenna terms) are kept unchanged; this study replaces
  their receiver gain and polarisation terms.
