# Quatrefoil r6

**Socket names, corrected 1 December 2026:** this file was written with left and right exchanged. Where it says ESC1, ESC2, ESC3, ESC4 the real socket is ESC3, ESC4, ESC1, ESC2. Positions, lengths and clearances stand.

The r5 body with the board mounts changed for carrier release f. Designed, not printed, not tested.
Tags: (CAD) read off the solids, (calc) arithmetic on stated inputs, (slicer) Bambu Studio CLI, (est) estimate.
Board files read: `hardware/carrier_f/carrier.kicad_pcb` md5 ec8d2477, `design.py` md5 e3d64394, 1 Dec 2026. Not a release yet.

## Blockers, first

1. **Motor leads are too short (calc).** With the arrow at 225 deg the four sockets lie on the diagonal from the front-left to the rear-right
   motor. Motor edge (r 6.75) through the duct wire slot to the socket centre, plan only, against 50 mm (spec) leads:

   | Motor | Nearest socket in plan | Assigned | Straight | Via slot | Left of 50 |
   |---|---|---|---|---|---|
   | front-left (+x +y) | ESC3 (ESC4 35.2) | ESC3 | 34.6 | 37.6 | 12.4 |
   | rear-left (-x +y) | ESC2 (44.0, but 49.4 via the slot) | ESC4 | 45.7 | 45.7 | 4.3 |
   | rear-right (-x -y) | ESC1 (41.6, via slot 44.1) | ESC2 | 42.1 | 42.8 | 7.2 |
   | front-right (+x -y) | ESC1 | ESC1 | 51.0 | 51.5 | **-1.5** |

   The plug, the bend and the service slack are not in these lengths; they need about 5 mm or more (est). So front-right fails outright, rear-left
   fails with slack, rear-right is marginal. Arrow 45 gives the same lengths. Arrow 135 or 315 gives worst 52.5 (rear-right) and is no better.
   Lead exit taken at the motor edge facing the slot (est). Options: extend two leads by about 15 mm (6 joints), soldered joints on the board,
   or move the Matrix centre toward -y (the carrier front edge stops this).
   The front-right lead runs under the carrier: 2.5 mm floor to board, 1.3 mm under the wire joints (1.2 mm joint tails, est).
   The motor order is a firmware remap. Not checked here.
2. **ELRS element to the Matrix is 11.56 mm to the top-part envelope, 13.39 mm to the PCB (CAD).** r5 was 15.8 mm. The rule is 15 mm.
   MaixCAM 15.03, packs 15.37, carrier 37.8 (r5 19.4) pass. The board is 3.0 mm nearer and 1.7 mm higher. Mirroring the element does not help
   (11.55). Options: accept after an RF check, or move the element, which the MaixCAM limit at 15.03 mm blocks.
3. **ELRS coax run is 23.4 mm straight (r5 14.4, CAD).** The antenna pad moved to frame (-7.5, 17.9). The coax length of the stock antenna is
   not published. Mirroring the element (feed at -10.5, 24.95) gives 14.3 mm and needs the two hoop grooves mirrored. Not done.
4. **Height: 7.5 mm under the PCB, not 8, and only 0.5 mm over the top parts (below).**

## What changed (CAD)

| Part | Change |
|---|---|
| Tray | Four old posts and their pilots removed. Two fixed Matrix posts at (+/-12.75, 17.75), dia 4.2, top z 6.7, pilot dia 1.2, floor pads dia 5.4 |
| Two new parts, `block_px`, `block_nx` (0.122 g each) | Loose corner blocks at (+/-12.75, -7.75): the two -y Matrix posts, each with a carrier nose hook and seat |
| Tray | Dia 1.7 floor hole under each block, a 1.0 mm fence (z 0.8 to 1.8) so the block cannot turn |
| Tray | Driver holes dia 3.4 in the pack ledge over the block posts, ledge rail widened 1.3 mm outboard there |
| Tray | Floor windows under ESC2, ESC3 and USB, about 84 mm2 more opening, so the motor plugs go in from the belly |
| Frame, cap, adapter, pin, XIAO retainer, CFD STL | r5, byte for byte (md5) |

Why loose blocks: with four fixed posts no way in was found. It has 4.2 mm sockets below, 1.0 mm of PCB and 2.0 mm of parts (all est), and only 0.5 mm of
free height, and the ledge is in the way from above. A tilt search of the fixed-post version from the +y side found no path (calc). From -y the sockets (bottom z 3.3, 0.5 mm of lift) meet the -y posts (top z 6.7); this is a height argument, not a search.

**Carrier nose retainer.** The board slides in +y flat on the H5 and H6 posts, its front edge goes under the two 45 deg hook lips, then H5 and H6 screws hold it.
Lip X 12.4 to 14.9, Y 13.3 to 14.15, seat Y 13.3 to 14.7. 0.10 mm above the board at the edge (calc, 0.8 mm board). Nearest pad 0.70 mm (WP7, CAD).
Both hooks stay clear of F1, F2, T1 to T4, the fiducials and the range pads. This is the front edge, not the X +/-15 side edges: the sides
between Y 17 and 26 hold the range pads, T holes and FID2. Copper rule areas were not parsed; the plastic touches solder mask only.

## Height stack (est unless marked)

| | mm |
|---|---|
| Floor top 0.8, post and block top | z 6.7 |
| Damper flange 0.8, PCB underside | z 7.5 (6.7 above the floor top, 7.5 above the belly plane) |
| PCB 1.0, top parts 2.0 | top z 10.5 |
| Ledge and shield underside (CAD) | z 11.0, so 0.5 clear |
| Socket 4.2 below the PCB | mouth z 3.3, so 3.3 for plug and bend through the open floor windows |
| Screw head top | z 10.2 |

This is below your 7 to 8 mm above the floor top. 7.0 would leave 0.2 mm above the parts, 8.0 would be -0.8 mm.
The PCB and damper heights are not published. Measure the real board first. If it is too tall:

| Option | Gives |
|---|---|
| Damper and posts 0.5 lower | 1.0 above, 2.8 under the socket mouth |
| Side-exit or soldered motor leads | PCB can drop to about z 6 (est), 2.0 above |
| Ledge and packs raised 0.5 | cap inner 22.44 against pack and foam top 21.8 (CAD), so 0.14 left. Not more than about 0.6 |
| Shield ribs notched over a tall part | local only, weakens the puncture shield |

M1.4 x 5 gives 2.4 mm of thread from above, under the 2.5 rule. Use M1.4 x 6 (3.4). M1.4 x 3 from below gives 2.2, a light hold. Together 5.6 of 5.9 mm, so they do not meet (calc).

## Assembly order

Matrix wired on the bench (BAT, 5 V, J3 leads). Flow sensor in. Matrix in from -y, straight, between floor and ledge, with its -y edge unsupported.
Corner blocks in from -y, M1.4 x 3 from below. M1.4 x 6 down through the dampers, through the ledge holes. Carrier in from -y, flat, last 1.5 mm under the lips, H5 and H6 screws.
BAT leads into (3.3, 12.2) and (-0.9, 12.2) and soldered from below through the floor window (ledge rail stands over them from above).
Motor plugs from the belly. The two new belly heads stand about 0.9 mm proud, like the four tray screws.

## Checks

| Check | r6 | Source |
|---|---|---|
| Tray solid | valid, 1 solid, STEP reads back valid, mesh closed | `fc/r6_tray.json` |
| Blocks | valid, 1 solid each, closed | (CAD) |
| Interference, every pair with a changed part (frame, cap, packs, MaixCAM, flow, camera, range set, retainer, plugs, motors) | none real. The three listed commons are joints between leads and their own pads or plugs (coax and Matrix envelope, coax and element, range trunk and its pads) | `fc/check_out.txt` |
| Tray to frame | 0.05 mm, as r5 | (CAD) |
| Matrix top envelope to tray | 0.50 mm, the least gap of that envelope except the coax leaving it | (CAD) |
| Matrix to frame, packs, MaixCAM, flow, range trunk | 5.2, 1.8, 2.6, 2.7, 3.7 mm | (CAD) |
| Socket and plug rooms | sockets 0.84 or more from blocks (photo +/-0.3 not taken off). Plug rooms to the floor: ESC2 0.45, ESC3 0.42, ESC4 0.69, USB 0.03 mm: USB plug fit is not shown | (CAD) |
| XIAO (+0.1 y) to retainer | 0.05, as r5. Retainer to carrier 0.09, as r5 | (CAD) |
| ELRS coax run to cap | 0.23 mm (r5 0.64): tight | (CAD) |
| Range rings and leads | unchanged, rings not touched | (CAD) |
| Matrix insertion from -y | found, straight, 0.15 and 0.25 gap, dampers as rigid discs (they just touch the posts) | `r6_insert.py` |
| Carrier slide, blocks slide | no common volume. Kicad STEP board is 0.71 mm thick, so the 0.10 lip gap is (calc) | `fc/sweep_out.txt` |
| Sensor fields | 0 rays blocked | `fov.json` |
| Walls under 0.75 | tray 1.8 mm2, min 0.5 at the range mount (r5: 3.5 mm2, sampling); blocks none | `r6_checks_out.txt` |
| Frame and cap walls | not rerun, files unchanged | |

## Mass and CG (calc)

| | r5 | r6 |
|---|---|---|
| Tray | 5.793 g | 5.803 g, plus two blocks 0.244 g |
| Printed set | 35.103 g | 35.357 g |
| Aircraft | 128.40 g, (0.714, 0.664, 11.411) | 128.19 g, (0.714, 0.614, 11.496) |

Carrier PCB scaled by outline area from the 2.89 g figure (r5's board 1445 mm2, f 1183 mm2, so 2.37 g). Matrix 3.6 g (spec) at frame y 5.0. Pack shift for zero pitch -1.91 mm, as r5.

## Print, P1S 0.4, PLA, Textured PEI 55 C, r5 settings (slicer)

Plate `print/P3_tray_r6.3mf` (tray, two blocks, camera adapter, XIAO retainer, tail pin): 59 min 34 s, 10.21 g by 1.24 filament length, support 3.94 g, no warnings.
r4 plate: 57 min 5 s, 9.97 g, 3.91 g. Blocks print upright on their z 0.8 face with the lips at 45 deg, no support meant; they stand on about 3.5 x 5.5 mm, so a brim is sensible (est).
Frame plate P1 and cap plate P2 are unchanged: use r5's P1.

## Files

`quatrefoil_r6_tray.step/.stl`, `quatrefoil_r6_block_px.*`, `quatrefoil_r6_block_nx.*`, `quatrefoil_r6_assembly.step` (73 bodies; the Matrix is envelopes, (est) heights), the five unchanged parts and the CFD STL.
`quatrefoil_r6_assembled_cfd.stl` is r5's bytes, still with the r3 tray: outside hull unchanged, but that mesh also holds the inside parts and belly floor: the old Matrix place, the old carrier fork, the old windows and no new screw heads. The CFD holds for the outer shape; the inside-flow part does not describe r6.
`build/r6_layout.py`, `r6_checks.py`, `r6_cg.py`, `r6_insert.py`, `r6_leads.py`, `r6_slice.py`, `build/fc/` (FreeCAD scripts), `build/carrier_f.step` (kicad-cli export), `build/carrier/` (copied board), `build/r5_copy/` (r5 scripts and records, not r6 results), `pictures/`.

Rebuild: `freecadcmd -c "exec(open('fc/fc_tray.py').read())"`, then fc_check, fc_sweep, fc_export the same way, `python3 r6_checks.py all`, `python3 r6_slice.py`, `pvbatch pv_pics.py`.

## Open

1. The blockers above. 2. Measure the real Matrix (outline, sockets, heights, damper) before printing; the photo outline is +/-0.3 mm (est).
3. `body_mass.json` block masses are typed in from the FreeCAD output. 4. align_board_yaw for the 225 deg arrow and the motor order.
5. `docs/BUILD.md` still describes r5's fork and posts.
6. USB socket type and height are not published: cable access from the belly is not shown. 7. Tray floor beside ESC2 is now a 1.8 mm strip: stiffness not calculated.
