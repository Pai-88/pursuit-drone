# Frame B v3.3d to v3.4 (2026-11-21)

Closure of the mechanical review. Nothing is printed or built: every number is from the scripts' own checks
(out/checks.json, out/checks_canopy.json, out/checks_vision.json, out/coupons_v32.json, out_aero/checks_aero.json,
out_stand/checks.json, print_ready/plates_report.json) or from the FE work files named below. Every FAILS list is empty.
One line per change: parameter or code, old to new, the check that proves it, check value before to after.

| # | Parameter or code | Old to new | Check that proves it | Before to after |
|---|---|---|---|---|
| 1 | `lipduct_tip_gap`; new `tol_thrust_deflection` as the named term `thrust_deflection` in `pod_locate.tip_terms` (worst case and RSS) | gap 0.80 to 0.85 (throat 52.4 to 52.5, guard OD 59.0 to 59.1); thrust term none to 0.053 per motor | checks.json `tip_clearance.worst_clearance_pins_mm` >= 0.30 (now includes thrust); `rss_clearance_pins_mm` | worst 0.31 (no thrust term) to 0.307 (0.36 without it); RSS 0.534 to 0.578 |
| 1a | coupons_aero.py C_lipduct rebuilt at the frame's gap with the seam boss; A, B, D untouched | C gap 0.80 to 0.85 | checks_aero.json `C_lipduct.tip_gap_measured_mm`; A, B, D mass and facet counts | 0.80 to 0.85; A 0.74 g / 3872, B 3.31 g / 12138, D 4.16 g / 18554 identical |
| 2 | new `seam_boss_w` 3.4, `seam_boss_h` 0.25; `pod_locate.seam_boss` fused on the outer wall over each throat relief, z 7.9 to 12.6 (frame and coupon C) | no boss to V boss 3.4 wide, 0.25 proud | checks.json `seam_boss.wall_at_relief_min_mm` (48 probes on the solid, rule >= 0.835); `seam_boss.boss_to_mm` (rule >= 0.5) | wall 0.59 (0.84 - 0.25) to 0.841; nearest ghost to a boss: camera sweep 5.61 |
| 3 | new `fin_foot_root` 1.2, `fin_foot_root_len` 3.0, `spoke_root_fillet_r` 1.0: spokes lofted with a 1.2 foot from the pod to 3 mm past its rim, 1 mm taper to the 0.8 foot; 24 plan-view r 1.0 fillets (bed face to pod top) at the spoke and keel roots | foot 0.8 to 1.2 over 3 mm; root corner sharp to r 1.0 | checks.json `valid`, `solids_in_frame`, `stl_gate`, `motor_bell_to_frame`, `leads_to_frame`, `motor_base_supported_frac`; FE thrust root stress (coarse mesh, indicative, see FE) | one valid solid both; 1.32, 0.10, 0.876 unchanged; FE root peak node (coarse): squeeze 101 to 27 MPa, thrust 13.0 MPa to out of the top 0.1 % (peak now 6.2 on a rib top) |
| 4 | `latch_slit_top` | 21.5 to 24.0 | checks_canopy.json `snap` (canopy.py beam block); `latch.slit_end_under_shoulder_mm` (>= 0.3), `latch.slits_to_strap_notch_y_mm` (>= 1.0); FE tab case | tab 8.0 to 10.5 mm, strain 0.63 to 0.37 %, force 0.74 to 0.33 N per tab; slit end 0.62 under the 25.07 shoulder, 10.35 from the notch; FE P99.9 max principal 20.1 to 16.6 MPa |
| 5 | new `saddle_pad_t` 1.0, `gusset_pad_preload` 0.2: saddle cut radius rc to rc + saddle_pad_t (axis stays z 19.4); gusset contact radius rc + 0.02 to rc + (pad - preload - latch float 0.5) = rc + 0.30 | saddle cut 9.3 to 10.3; gusset tip gap 0.02 to 0.30 | checks_canopy.json `hold_down.gussets_to_cell_mm`: rule was 0 to 0.05, now pad - preload - float = 0.30 +- 0.05, plus `pad_preload_at_upper_stop_mm` >= 0.1; checks.json `cell_pads` | gusset gap 0.02 to 0.30; pad preload at the upper latch stop none to 0.35 (0.70 seated); pad on the saddle 0.0, 0.48 from the latch arms; cell axis 19.4 to 19.4 |
| 6 | new `end_stop_gap` 0.5, `end_stop_t` 1.2, `end_stop_lip` 2.5, `end_stop_half_deg` 45, `end_stop_x` 14.0, `lead_slot_w` 8.8, `lead_slot_h` 4.4; frame.py `end_stop()`; far-end lead route `pod_locate.lead_paths` (`cell_lead_d` 2.2, `far_lead_x` -17, `lead_slot_lead_x` -2.0, `lead_slot_lead_z` 2.8) | no end stops to two U walls at y +-35.5 to +-36.7 bearing from r 6.8 on the bottom quadrant, lead slot at the bed in each | checks.json `end_stops.to_cell70_mm` (0.45 to 0.55), `into_throats_mm3`; `leads.far_to` (standoffs, strap >= 0.3, board >= 0.5, frame >= 0.05); checks_canopy.json `far_lead.to_canopy` (>= 0.3) | none to 0.50 from the cell, 0 in the throats; far lead: frame 0.10, standoffs 0.65, strap 0.91, board 0.90, canopy 1.89 |
| 7 | new `xt30_w` 10, `xt30_h` 5, `xt30_l` 20, `xt30_y0` -40, `xt30_z0` 2, `pos_lead_len` 30; `pod_locate.xt30`; BT2.0 lead ghost removed from canopy.py | BT2.0 lead to mated XT30 under the -y dome plus the 30 mm positive lead | checks_canopy.json `xt30` (guards >= 1.0, downwash >= 0.3, canopy and strap >= 0.5), `pos_lead` | canopy to BT2.0 lead 0.35 to XT30: guards 7.23, downwash 5.76, canopy 4.00, strap 36.6; positive lead route 15.5 of 30 mm, canopy 1.86 |
| 8 | `led_count`, `led_pitch` | 8 at 6.25 to 10 at 5.0 (same 50 mm strip) | checks_canopy.json `diffuser.led1_inside_band_mm`, `led10_inside_band_mm` (>= 1.0) | LED 1 3.12 to 2.50; last LED (8 to 10) 3.12 to 2.50 |
| 9 | plates.py `BRIMMED` + canopy_body, - coupon_snap_body; canopy.py tie bars 0.4 tall across all 15 skirt openings per flank (4 slits, 10 vents, 1 strap notch) in the print STLs only (canopy.stl, canopy_body.stl, coupon_snap_body.stl) | canopy brim none to 3 mm outer; coupon brim 3 mm to none; tie bars none to 30 per canopy | plates_report.json `brimmed`, `OK`; checks_canopy.json `tie_bars` (printed canopy one valid solid), `coupon.tie_bars_g` | brimmed PLATE_2 frame + feet to frame + feet + canopy, PLATE_3 cam + snap to cam; bars 0.026 g canopy, 0.008 g coupon; OK true to true on all three plates |
| 10 | stand.py header and checks key | M1.4 x 5, 2.4 mm into the motor to M1.4 x 4, 1.4 mm (stack 1.6 - 0.6 + 1.6 = 2.6) | out_stand/checks.json `screw_into_motor_M1.4x4_mm` (was `screw_into_motor_M1.4x5_mm`), new FAILS list | 2.4 to 1.4; no FAILS key to [] |
| 11 | new params `elrs_ant` (route, d 1.13, element_len 31) and `vtx_ant`, read by canopy.py, vision_tray.py and render_assembly.py (`pod_locate.elrs_ghost`, `vtx_ghost`); new `xt30_pigtail_d` 2.2, `led_wire_d` 0.9 and `pod_locate.slot_bundle`; `lead_slot_lead_x` -2.0 to -1.6 | ELRS element ending at (16, -38), 24.4 from a rotor axis (inside the 26.25 throat), to a coax through the -y end-stop slot with its 31 mm element flat along -y at x 7.5, y -50 to -81, z 4.5 | checks_canopy.json `elrs_antenna` (guards >= 3, outside throats and prop disks, element to XIAO >= 25, element to VTX element >= 50 and 85 to 95 deg, >= 0.1 from stops, XT30, leads, canopy, strap, frame, camera), `slot_bundle` (every wire >= 0.05 from the others and the frame) | none to: guards 4.08, throats 4.92, prop disks 6.98, XIAO 26.39, VTX element 72.06 at 90.0 deg; slot: coax 0.54 from the walls, closest wires 0.10 apart |
| v | version strings; params `_note` dated line | 3.3d to 3.4 | checks.json and checks_vision.json `version`; checks_canopy.json gains `version` | 3.3d to 3.4 |

## Totals

| Item | v3.3d | v3.4 |
|---|---|---|
| Frame mass, g (feet 0.42 both) | 22.75 | 23.56 (end stops 0.81) |
| Canopy as used, g (printed with tie bars) | 3.82 | 3.79 (3.82) |
| Coupon C, g | 4.09 | 4.10 |
| PLATE_1_test_kit | 2h 26m 43s, 68.5 g | 2h 26m 46s, 68.5 g |
| PLATE_2_frame | 1h 32m 27s, 33.6 g | 1h 35m 56s, 34.5 g |
| PLATE_3_coupons | 48m 6s, 14.0 g | 47m 50s, 14.0 g |

## FE (details in out/fe_v34_indicative.json)

- Canopy latch tab, sim/fe/tab_case.py, main mesh (outputs sim/fe/work/tab_post.json): P99.9 max principal 20.1 to
  16.6 MPa, across layers 19.5 to 16.1 MPa, peak node 37.3 to 30.2 MPa (window ligament corner, both), snap force 0.64 to
  0.44 N per tab. Coarse mesh 20.9 to 17.0 MPa. As committed, tab_case.py stops with UnboundLocalError (the plot block's
  local P shadows the params P read earlier in main()); it ran with that local renamed in memory only, file untouched.
  sim/fe/results.json was not rebuilt (collect.py would stamp the v3.4 frame onto v3.3d frame results).
- Frame cases: not rerun in sim/fe. The saddle-seat restraint selector (fe_common.R_CELL = batt_w / 2 = 9.3) finds no
  faces on the v3.4 saddles (pad seat at 10.3), and CalculiX segfaults on the v3.4 main mesh (390758 nodes). Indicative
  coarse-mesh rerun with the scripts unchanged and R_CELL set to 10.3 at run time, against the v3.3d coarse results:
  thrust P99.9 von Mises 5.07 to 3.75 MPa, hub uz 0.613 to 0.413 mm, tip-gap closing per motor 0.051 to 0.044 mm (so the
  0.053 term kept in the stack is conservative); landing 26.3 to 32.4 N/mm; squeeze (azimuth 0) 5.65 to 6.79 N/mm, gap
  closing 0.094 to 0.088 mm/N, P99.9 18.7 to 17.0 MPa; first elastic mode bare 59.1 to 63.6 Hz, with masses 71.5 to
  75.3 Hz (bonded), 46.3 to 49.2 Hz (slip). The end stops tie the two guards on each side together, which accounts for
  part of the stiffening; the restraint now sits on the pad seat.

## Open items

- v2 only: the far-end lead at x -17 runs through the vision tray's base pad (overlap 14.6 mm3); v1 (no tray) is clear.
- The gusset pad preload at the upper latch stop is 0.35, not the 0.2 estimate: the gusset bears on a 45 deg line, so the
  0.5 mm float opens the gap by 0.35.
- The XT30 AIO-side pigtail and the LED lead pass the -y end stop through its 8.8 mm slot; neither is modelled.
- Coupon C keeps the common coupon pod and spokes (no root fillets) so A to D still differ only in the guard.
- render/asm3_frame.stl and asm3_foot.stl are re-exported; the PNG and GLB renders are still v3.3d.
- XT30 size, pad thickness, lead diameter and the 30 mm lead are assumed: MEASURE on arrival (params _measure_on_arrival).
- ELRS: connector position (13.5, -12) kept as modelled, no drawing of it in the repository; the route needs 75.7 mm of
  antenna (coax plus the 31 mm element); the element tip ends 11 mm past the -y guards (the 25 mm XIAO rule sets its
  start at y -50); the slot fit uses assumed wire sizes with 0.10 mm between the closest wires (the slot is open at the
  bed); over the JST-SH cradle the coax runs about 0.9 mm above the rails, and the plug pair in it is not modelled.

FE rerun on the v3.4 frame (sim/fe, 2026-11-21, after this table was written): every case on a 366,420-node mesh;
the indicative numbers above are confirmed within coarse-mesh scatter (thrust P99.9 3.9 MPa, tip-gap closing 0.046 mm,
squeeze root peak 30 MPa, first modes 63.3 Hz bare, 74.7 Hz cell bonded, 48.9 Hz cell free to turn). The tip stack
keeps 0.053 mm for thrust deflection, the v3.3d value (sim/fe/results_v33d.json), 0.007 mm on the safe side. Numbers:
sim/fe/results.json and docs/record/notes/fe.md.
