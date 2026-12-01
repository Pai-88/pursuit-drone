# Quatrefoil r5

The r3 body with fillets at the spoke roots (owner's approval, 29 Nov 2026). Designed, not printed, not tested.
Tags: (CAD) read off the solid, (calc) arithmetic on stated inputs, (slicer) Bambu Studio CLI output, (est) estimate.

## Master

The r5 master is `quatrefoil_r5_frame.step`. FreeCAD 1.1.3 (`freecadcmd`, OpenCASCADE fillets) built it from the
r3 frame STEP that Fusion exported (`../quatrefoil_r3/drawings/model/quatrefoil_r3_frame.step`, from the r3 Fusion
model `quatrefoil_r3.f3d`). There is no r5 Fusion model and no f3d. Fusion did not answer on 29 Nov, and the owner
chose FreeCAD. Everything except the spoke roots is the r3 geometry.

## What changed (CAD)

| Where | Plan | Built | Note |
|---|---|---|---|
| Spoke side to hub rim, z 0 to 1.6, 24 edges | R 1.5 | R 1.5 | r 7.05 to 8.35 |
| Spoke side to hub top, z 1.6, 24 edges | R 1.0 | R 0.5 | Runs along the spoke side from r 6.97 to 8.33, up to z 2.17. With the rim at R 1.5, the flat cap left beside the spoke is 0.94 mm wide at most and narrows to 0 (calc). OCC fails at 1.0, 0.9, 0.8, 0.7 and 0.6, applied with the rim in one fillet per hub. Applied alone after the rim, it fails at every radius from 1.0 to 0.2 |
| Spoke end face | none | none | Spoke end at r 6.95, motor bell r 6.75: 0.20 mm gap |
| Spoke to duct wall, 12 edges | R 1.5 | none | OCC fails at 1.5, 1.25, 1.0, 0.75, 0.5 and 0.3, also after ShapeFix. The r3 spoke surface carries a 0.037 mm radius ridge along its top (curvature 27 /mm). It also fails the BOP check on its edge curves, and the junction edge runs over that ridge. Open item 1 |

Fillet material: 13.84 mm3 (B-rep) or 14.22 mm3 (mesh), 0.018 g (calc), 3.46 mm3 per hub, the same on all four hubs.
Every edge picked and every radius tried is in `build/fc/r5_fillet_edges.json` and `build/fc/fc_log.txt`.

## Checks

| Check | r5 | r3 | Source |
|---|---|---|---|
| Solid | valid, closed, 1 solid, 546 faces; the exported STEP reads back the same | valid, closed, 1 solid, 498 faces | `build/fc/r5_check.json` |
| Faces that changed | All at the hubs: 48 new fillet faces (12 per hub) and the trimmed hub, spoke and bottom faces. 453 faces identical, 4 more identical in area | | (CAD) |
| Motor bell (r 6.75, z 1.6 to 10.8) common, per hub | 3.531 mm3 (the two locating pins) | 3.531 mm3 | (CAD) |
| 0.2 mm gap (r 6.94 above z 1.6) common, per hub | 3.531 mm3 | 3.531 mm3 | (CAD) |
| Motor seat band (r 6.75, z 1.55 to 1.65) common, per hub | 6.471 mm3 | 6.471 mm3 | (CAD) |
| Hub pieces to prop-tip circle (r 25.4, z 11.6) | 18.34 mm | 18.34 mm | (CAD) |
| Duct throat, tip gap | unchanged: no fillet at the duct | 0.85 mm (calc, RI - RP) | |
| Interfaces: every part of the r3 assembly STEP, the r4 tray, the Pololu 3417 | no common volume changed. The hub pieces are 20.6 mm from the carrier, 25.9 mm from the packs, 18.0 mm from the r3 and r4 trays, 25.4 mm from the cap | | (CAD) |
| Print: lowest normal z of the fillet faces | -0.18 (10 deg past vertical, from the spoke side's own lean); none past 45 deg | | (CAD) |
| Sensor fields: camera 0 to 20 deg, range 45 x 45, flow cone | 0 rays blocked | 0 | `build/fov.json` |
| Frame walls under 0.75 mm | 108.3 mm2, min 0.58 mm | 125.1 mm2, min 0.56 mm | `build/walls.json` |
| ELRS element to the packs, to the MaixCAM | 15.13 mm, 15.03 mm | same | (calc) |

Booleans between the whole r3 and r5 frames do not hold on this STEP: r5 minus r3 came back as 37 solids of
22,350 mm3. The r3 STEP already carries the BOP-check errors (1461 lines against 1471 in r5); BRepCheck passes both.
The checks were therefore run on the four hub pieces: each frame cut to a cylinder r 9.2, z -0.5 to 3.0 about each
motor axis (`build/fc/fc_hubs.py`). The rest of the frame was compared face by face.

## Mass and CG (calc)

| | r3 | r5 |
|---|---|---|
| Frame | 23.028 g | 23.046 g (+0.018 fillets) |
| Tray | 5.678 g (r3) | 5.793 g (r4) |
| Printed set | 34.970 g | 35.103 g |
| Aircraft, `r5_cg.py` (r3_cg) | 128.27 g, CG (0.653, 0.678, 11.421) mm | 128.40 g, CG (0.714, 0.664, 11.411) mm |

The fillets alone move the CG by under 0.001 mm. The rest of the change is the r4 tray. Pack shift for zero pitch
moment: -1.91 mm (r3 -1.74 mm). See `build/body_mass.json` and `build/r5_mass_cg.json`.

## Print, plate P1 (slicer)

Bambu P1S, 0.4 nozzle, PLA Basic, 0.20 mm, Textured PEI at 55 C, tree supports from the plate. The settings are r3's
(`build/r5_slice.py`). Support is counted from the slicer's own feature-tagged extrusion moves and cross-checked
with a second slice with supports off.

| | r5 | r3, same script |
|---|---|---|
| Time | 1h 41m 17s | 1h 41m 22s |
| Filament (slicer header) | 30.37 g | 30.35 g |
| Support, feature-tagged | 8.10 g | 8.10 g |
| Support, on minus off | 8.23 g | 8.23 g |
| Warnings, supports on | none | none |

The fillets add no support. With supports off the slicer warns of floating regions in both r3 and r5. That warning
comes from r3 overhangs, not from the fillets.

## Files

| File | What |
|---|---|
| `quatrefoil_r5_frame.step` | Master: r5 frame, FreeCAD |
| `quatrefoil_r5_frame.stl` | Print mesh, ASCII, 130,854 facets, closed. The r3 frame STL (Fusion) with an annulus about each motor axis (r 6.80 to 9.0, z up to 2.9) replaced by the r5 hub pieces (FreeCAD mesh, 0.02 mm, 10 deg). Mesh boolean by OpenSCAD 2026.09.18, Manifold backend (`build/r5_meshes.py`). FreeCAD's mesh of the whole r5 STEP keeps a 22-edge crack that the r3 STEP carries (z 13 to 15.1, near x +-68), and so does r3's own FreeCAD mesh |
| `quatrefoil_r5_assembled_cfd.stl` | CFD surface: `../quatrefoil_r3/quatrefoil_r3_assembled_cfd_fixed.stl` (the one the aero campaign uses) with the same annuli replaced, so the fillets are in. OpenSCAD Manifold made it. Everything else stays r3, including the r3 tray and the r3 range block. ASCII, closed, 1 shell, +16.2 mm3 |
| `quatrefoil_r5_assembly.step` | 52 bodies: r5 frame, r4 tray, r3 cap, camera adapter (10 deg), tail pin, XIAO retainer, the r3 bought-part blocks and released carrier. The Pololu 3417 solids of `../quatrefoil_r4/build/r4_pololu.py` replace the r3 range block and lead |
| `quatrefoil_r5_tray.stl`, `.step` | r4 tray, byte for byte |
| `quatrefoil_r5_cap.stl`, `_camera_adapter.stl`, `_tail_pin.stl`, `_xiao_retainer.stl` | r3, byte for byte |
| `pictures/quatrefoil_r5_spoke_root_{top,iso}_{before_r3,after_r5}.png` | Hub 2 tall spoke root (the r3 FE hot spot). ParaView 6.2.1 `pvbatch`, same camera for both, from the r3 and r5 frame STLs (`build/pv_pics.py`) |
| `print/P1_frame_r5.3mf`, `print/slice_report_r5.json`; `print/P1_frame_r3ref.3mf`, `print/slice_report_r3ref.json` | Plate P1 and its report; the r3 baseline |
| `build/fc/` | FreeCAD scripts and records: `fc_build.py` (fillets), `fc_hubs.py` (checks), `fc_export.py` (STEPs), `fc_mesh.py`, `fc_lib.py`. `fc_try*.py` are the radius trials, `fc_check.py` the whole-body check that does not hold |
| `build/` | `r5_layout.py`, `r5_cg.py`, `r5_checks.py` (copies of r3's), `r5_slice.py`, `r5_mass.py`, `r5_meshes.py`, `pv_pics.py`, `body_mass.json`. `fusion_unused/` holds the Fusion-path copies, never run |

## Rebuild

```
cd build/fc
freecadcmd fc_build.py            # r5_frame.brep, r5_fillet_edges.json (about 70 min under load)
freecadcmd fc_export.py           # frame and assembly STEP
freecadcmd fc_hubs.py             # checks, hub pieces
FCMESH=hubs freecadcmd fc_mesh.py # hub piece meshes
cd .. && python3 r5_meshes.py     # frame and CFD STL (OpenSCAD Manifold)
python3 r5_mass.py && python3 r5_checks.py all && python3 r5_slice.py && pvbatch pv_pics.py
```
`freecadcmd` is `/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd`; `pvbatch` is ParaView 6.2.1's.

## Open

1. Duct-wall fillets are not made (above). Owner's call: rebuild the spoke section as a clean surface (that changes
   the spokes, not only their roots), or add an explicit plan-view fillet solid at the duct.
2. The hub-top fillet is R 0.5, not R 1.0.
3. The FE is not rerun on r5, so the change at the hub-rim hot spot (12.2 MPa at the 3x burst on r3) is not
   quantified. The fillets add 0.018 g at the hubs and do not address the two frame modes within 1.4 % of 1P.
4. The r3 drawing set is not redone for r5. The seat face, its 14.1 diameter between spokes, the bores, pins and
   motor axes are unchanged (CAD).
5. The r5 frame STL has 333 sliver triangles under 1e-6 mm2 at the mesh seams (r3: 2), and the CFD STL has 146.
   Both stay closed (calc). A binary STL of the same union does not, which is why both are ASCII.
