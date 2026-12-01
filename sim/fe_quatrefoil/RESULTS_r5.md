# Quatrefoil r5 frame: finite-element study against r3 (PURSUIT-1)

Prediction only. Neither body is printed, assembled, flown or tested. Tags: (FE) CalculiX result, (calc) arithmetic on
stated inputs, (spec) a CAD, data-sheet or set value, (est) an estimate. Date 2026-11-29. Method, cases, strengths and
tools are those of `RESULTS.md` (r3); only what differs is stated here. Run: `FQ_VARIANT=r5 ./run_all.sh` (results in
`work_r5/`, pictures in `figs_r5/`); `compare_r5.py` prints the comparison from both studies' post files,
`rootsub.py` is the duct-wall root submodel (r5 only). The steps were run as `work_r5/queue_r5.sh`; `run_all.sh` is the
same order and was not run end to end for r5.

## 0. Summary

Same model, cases, strengths and mesh levels as r3 (`RESULTS.md`), run on the r5 frame: L3 global mesh (372,447
nodes), hub submodels S1 to S3 (to 185,335 nodes), CalculiX 2.23. Margin = SF on the 0.1 mm3 hot spot at the low end of
the printed-PLA strength (central in brackets); single-node peak in brackets after the hot spot. Both columns
use the same region split (`post.py`, 29 Nov); r3's governing values are those of `RESULTS.md`.

| Case | r3: hot (peak) MPa, where | r3 SF low (central) | r5: hot (peak) MPa, where | r5 SF low (central) |
|---|---|---|---|---|
| Hover, 0.298 N per rotor, along layers | 4.06 (4.80), hub-rim spoke root, hub 2 | 9.6 (11) | 1.83 (1.94), R 1.5 rim fillet at a spoke root, hubs 2 and 3 | 21 (25) |
| 2 g pull-up, along | 8.12 (9.59), same | 4.8 (5.5) | 3.65 (3.89), same | 10.7 (12) |
| 3x thrust burst, along | 12.19 (14.4), same | 3.2 (3.7) | 5.48 (5.83), same | 7.1 (8.2) |
| 3x thrust burst, across layers | 5.65 (6.53), hub-rim spoke root | 3.5 (4.8) | 3.76 (3.93), hub top at the R 0.5 fillet toe, hub 4 (35.4, -35.4, 1.6) | 5.3 (7.2) |
| 3x thrust burst, interface shear | 4.35 (5.08), spoke root | 4.6 (6.2) | 2.05 (2.42), spoke root, hub 2 | 9.7 (13) |
| Ligament 0.65 mm, 3x burst, along (S3) | 2.26 peak, screw-3 hole edge | 17 (20) | 2.40 peak, same | 16 (19) |
| Ligament, 10 N screw clamp (S3) | 3.80 von Mises, -4.35 across | 4.6 (across, est) | 3.83 von Mises, -4.38 across | 4.6 (across, est) |
| Flat drop 1 m, along | 174.0 (180.0), cap-seat tab (-7.7, 57.5, 15.2) | 0.22 (0.26) | 169.3 (169.3), same | 0.23 (0.27) |
| Corner drop 1 m, along | 123.8 (258.3), hub 3 rim spoke root | 0.32 (0.36) | 86.6 (86.6), nose top skin (57.2, 10.9, 22.4); hub 3 spoke roots now 66.6 (71.6) | 0.45 (0.52) |
| Corner drop 1 m, across | 70.4 (77.3), guard 3 inner spoke root at the tray boss | 0.28 (0.38) | 69.7 (69.7), cap seat (-7.7, 59.6, 13.2); guard 3 inner spoke root 66.3 (77.5) | 0.29 (0.39) |
| Spoke-root hot spot of hub 2, 3x burst, against mesh (global L1 / L2 / L3, submodel S1 / S2 / S3) | 7.6 / 10.1 / 9.1, 9.5 / 8.5 / 9.0; peak node 10.8 rising to 17.6 to 18.6: not converged, a sharp corner | | 4.3 / 5.2 / 4.6, 5.2 / 5.2 / 5.2: converges in the submodels (S1 to S2, 0.4 to 0.3 mm: 0.0 %; S3 -0.9 %); the global levels are not monotone (L3 11 % low); the peak node is not converged (4.4 to 7.5, then 6.1) | |
| Duct-wall spoke roots (sharp in both), 3x burst, along / across | 3.96 / 3.28 (global L3) | 9.8 / 6.1 | 3.98 / 3.30 global L3; submodel of guard 2's root 3.5 to 3.9 along, 3.7 to 4.3 across; single-node peak grows 2.0 times from 0.4 to 0.1 mm: a sharp corner | 9.8 / 6.1 global; 10 / 4.7 to 5.5 submodel |

All stresses (FE), SF (calc). Support reactions 0.0023 n N (FE, 0.19 % of the weight); tip gap closes 0.067 of 0.85 mm
in the burst (FE; r3 0.074).

Reading. The R 1.5 and R 0.5 fillets cut the flight hot spot at the hub roots by 55 % (12.19 to 5.48 MPa along the
layers in the burst) and its across-layer value by a third (5.65 to 3.76): the burst margins go from 3.2 / 3.5 to 7.1 /
5.3. The hot spot now converges in the hub submodels (0.0 % from 0.4 to 0.3 mm elements; r3 moved -11 %), but on the
global meshes it still rises 5 % from L2 to L3 (r3 7 %), so the convergence claim rests on the submodels (section 4). In flight the along-layer
stress still governs at the hub roots, by 32 % over the next region. The 1 m drops do not change: the cap-seat tabs, the
nose top skin and the cap seat govern at 1 m, with first damage predicted from 5 cm (flat) and 8 cm (corner) on a hard
floor, as r3. Duct-wall roots: resolved by submodel they are sharp corners with a growing peak, and their across-layer hot
spot (3.7 to 4.3 MPa, SF 4.7 to 5.5 at the 3x burst) is now the lowest across-layer margin of r5 in flight, below the
hub roots (section 3.3): filleting them is justified as the next change, not as a strength need. Modes: the first six
elastic modes rise 0.3 to 2.6 %; the hub family (hubs turning on S-bent spokes) rises 17 to 23 %, from 336 to 361 Hz
to 394 to 434 Hz (motors-only) and to 404 to 418 Hz (flight set), 7 to 16 % below the lower end of the hover 1P range
(468 to 562 Hz over 28,100 to 33,750 rpm) where r3's sat 23 to 28 % below; 8 flight-set modes lie inside that range,
2 of them with hub share 0.97 to 1.00 (527.3 and 547.9 Hz): flagged, with no response amplitude modelled.

## 1. What changed

| Item | r3 | r5 | Tag |
|---|---|---|---|
| Master | frame body of `quatrefoil_r3_assembly.step` (Fusion) | `cad/concepts2/quatrefoil_r5/quatrefoil_r5_frame.step` (FreeCAD/OCC fillets on r3's Fusion frame STEP), 546 faces | (spec) |
| Hub-rim spoke roots (24 edges, z 0 to 1.6) | sharp | R 1.5 (r 7.05 to 8.35) | (spec) `build/fc/r5_fillet_edges.json` |
| Hub-top spoke roots (24 edges, z 1.6) | sharp | R 0.5 (up to z 2.17) | (spec) |
| Duct-wall spoke roots (12 edges) | sharp | sharp (OCC failed on a 0.037 mm ridge in the r3 spoke surface) | (spec) |
| Frame mass | 23.028 g CAD, 22.816 g in the L3 mesh | 23.046 g CAD (+0.018 g fillets), 22.807 g in the L3 mesh | (spec), (FE) |
| Tray, aircraft | r3 tray 5.678 g; 128.27 g, CG (0.653, 0.678, 11.421) mm | r4 tray with the Pololu 3417, 5.793 g; 128.40 g, CG (0.714, 0.664, 11.411) mm | (calc) `build/r5_mass_cg.json` |
| Payload on the bosses | 83.28 g at (1.61, 1.01, 11.94) | 83.39 g at (1.70, 0.99, 11.93) | (calc) |
| Rotor speed for the bands | 28,980 rpm (BEMT) | 28,100 to 33,750 rpm: rotorDisk CFD 33,750 rpm at 0.298 N, 28,100 to 33,300 after its validation errors (`sim/aero_campaign/rotor_model/RESULTS.md` section 8) | (CFD), (est) |

Thrust stays 0.298 N per rotor (spec, the brief) for both bodies, so the two compare directly; r5's extra 0.13 g goes
into the 3-2-1 support (0.0023 N at hover, FE, against 0.0045 N for r3's mesh mass deficit).

## 2. Meshes

Same generator, size fields and levels as r3 (`RESULTS.md` section 2.2); quadratic tetrahedra (C3D10), straight-sided.

| Mesh | Walls / hubs / spokes (mm) | Nodes | Elements | Equations | Mass in mesh (g) | Quality under 0.01 |
|---|---|---|---|---|---|---|
| L1 | 2.0 / 1.0 / 0.9 | 215,059 | 108,742 | 645,177 | 22.77 | 801 (0.74 %) |
| L2 | 1.9 / 0.7 / 0.62 | 297,946 | 155,224 | 893,838 | 22.80 | 751 (0.48 %) |
| L3 | 1.85 / 0.58 / 0.52 | 372,447 | 199,496 | 1,117,341 | 22.81 | 858 (0.43 %) |
| S1 (hub 2 submodel) | ligament 0.16 / hub 0.4 / spokes 0.4; 3.1 elements across the ligament | 52,041 | 29,942 | 156,123 | | min quality 0.20 |
| S2 (hub 2 submodel) | ligament 0.08 / hub 0.3 / spokes 0.35; 5.9 across | 133,678 | 83,026 | 401,034 | | min quality 0.26 |
| S3 (hub 2 submodel) | ligament 0.055 / hub 0.3 / spokes 0.35; 8.5 across | 184,609 | 119,027 | 553,827 | | min quality 0.26 |

All tags (FE). Hub 3 submodels (corner drop): 52,420 / 133,658 / 185,335 nodes. Differences from r3:
- L3 walls 1.85 mm (r3 1.7): the 48 fillet faces add surface elements at the hubs, and 1.7 mm walls put the r5 L3
  over the SPOOLES limit of about 1.12 million equations (r3 `RESULTS.md` section 2.2). Hub and spoke sizes, where the
  peaks are, are the same as r3 at every level.
- Fillet resolution (calc, element size against arc length): the R 1.5 rim fillet (arc 2.36 mm) has 2.4 / 3.4 / 4.1
  elements along its arc at L1 / L2 / L3, 5.9 at S1 and 7.9 at S2 and S3. The R 0.5 hub-top fillet (arc 0.79 mm) has
  0.8 / 1.1 / 1.4 at L1 / L2 / L3 and 2.0 / 2.6 / 2.6 in the submodels: it is resolved only in the submodels.
- L3 volume mesh by gmsh Delaunay (HXT stopped on the r5 L3 surface), 6 zero-volume tetrahedra dropped; L1 and L2
  by HXT, 1 dropped each. 11 open surface edges closed by the fill step (r3: 8), at the lip and nose-skin junction and
  at the tail cap-seat strip, which r5 meshes with a 0.12 mm box (r3: 0.3 mm over the whole strip).
- Volume 18,361 / 18,385 / 18,392 mm3 against 18,585 mm3 from the CAD mass (23.046 g at 1.24 g/cm3): the faceted thin
  walls lose 1.2 to 1.0 % (calc), as in r3.

## 3. Results

### 3.1 Flight: hover, 2 g, 3x burst (L3)

Hot spots (0.1 mm3 inside the region) and single-node peaks, MPa (FE). Hover n = 1, burst n = 3 (linear: every value
scales with n to 0.2 %).

| Region | Hover along, r3 / r5 | 3x burst along / across / shear, r3 | 3x burst along / across / shear, r5 | r5 burst von Mises hot / peak |
|---|---|---|---|---|
| Spoke root at the hub (r 6.8 to 8.6 about a motor, z under 3) | 4.06 / 1.83 | 12.19 / 5.65 / 4.35 | 5.48 / 3.76 / 2.05 | 6.49 / 6.91 |
| Hub disc (r under 6.8) | 2.43 / 1.24 | 7.29 / 1.30 / 1.01 | 3.72 / 0.91 / 0.65 | 3.84 / 4.38 |
| Spokes (r 8.6 to 26.1) | 1.20 / 1.16 | 3.59 / 0.14 / 0.80 | 3.48 / 0.16 / 0.92 | 4.39 / 4.57 |
| Spoke root at the duct wall (r 24.6 to 27.2, within 3 mm of a spoke) | 1.32 / 1.33 | 3.96 / 3.28 / 1.85 | 3.98 / 3.30 / 1.77 | 4.59 / 4.70 |
| Duct wall | 1.07 / 1.07 | 3.20 / 2.57 / 1.60 | 3.21 / 2.23 / 1.43 | 3.21 / 3.21 |
| Duct lip | 0.69 / 0.75 | 2.06 / 1.10 / 0.65 | 2.24 / 1.09 / 0.63 | 2.16 / 3.18 |
| Tray-screw bosses | 0.60 / 0.43 | 1.79 / 1.30 / 0.71 | 1.28 / 0.92 / 0.46 | 1.16 / 1.33 |
| Body | 1.44 / 1.35 | 4.33 / 1.82 / 1.57 | 4.05 / 1.56 / 1.00 | 3.49 / 3.49 |
| Upper body and cap seat | 1.35 / 1.38 | 4.04 / 2.48 / 1.24 | 4.15 / 2.57 / 1.26 | 3.97 / 11.67 |

Both columns use the region split of `post.py` (29 Nov), in which the hub disc, the hub spoke roots and the
duct-wall spoke roots are their own regions; the r3 hub-root values equal `RESULTS.md` section 4.1, its spoke and
duct-wall rows there are larger because they still hold the roots.

Where (r5, FE): along the layers, the R 1.5 rim fillet near its top at a spoke root of hubs 2 and 3, (-39.1, +/-47.7,
1.7), r 7.5 about the motor axis; across the layers, the hub top at the toe of the R 0.5 fillet, (35.4, -35.4, 1.6)
on hub 4. The single highest node of r5 (12.0 MPa along the layers in the burst) is not at a hub: it is a corner of the
0.1 mm cap-seat gap at the tail, (-82.6, 0.0, 13.2), the same node as in r3 (12.9 MPa), with a hot spot of 4.15 MPa
there. That node is meshed by the narrow-face size field, not by the level, and does not move with refinement (r3
hover 4.35 / 4.33 / 4.31 MPa at L1 / L2 / L3, FE); it is reported, and the margins use the hot spots.

| Load factor | Along layers: hot (MPa), SF low (central) | Across layers: hot, SF | Interface shear: hot, SF | Hub rise relative to the bosses (mm), motors 1 to 4 | Blade-tip gap closing, largest (mm) |
|---|---|---|---|---|---|
| Hover, n = 1 | 1.83, SF 21 (25) | 1.25, SF 16 (22) | 0.68, SF 29 (39) | 0.12 / 0.25 / 0.20 / 0.12 | 0.022 |
| 2 g pull-up, n = 2 | 3.65, SF 10.7 (12.3) | 2.50, SF 8.0 (10.8) | 1.37, SF 14.6 (19.7) | 0.23 / 0.50 / 0.39 / 0.24 | 0.045 |
| 3x burst, n = 3 | 5.48, SF 7.1 (8.2) | 3.76, SF 5.3 (7.2) | 2.05, SF 9.7 (13.1) | 0.35 / 0.74 / 0.59 / 0.35 | 0.067 |

Stresses and deflections (FE), SF (calc). r3 at the burst: 12.19 along (SF 3.2), 5.65 across (3.5), 4.35 shear (4.6),
tip gap 0.074 mm. Largest displacement relative to the 3-2-1 support 0.44 / 0.89 / 1.33 mm (FE; r3 0.45 / 0.90 /
1.34). Support reactions 0.0023 n N (FE), 0.19 % of the weight. Next highest along-layer hot spots in the r5 burst:
cap-seat region 4.15, body 4.05, duct-wall spoke roots 3.98 MPa (FE): after the fillets the hub roots govern by 32 %,
against 2.8 times in r3. Rests on: as r3 (thrust through the screw heads, no preload, isotropic PLA at room
temperature, payload as a load split, quasi-static), with the r5 fillet geometry as drawn.

### 3.2 Motor-mount ligaments (submodel S3, hub 2; hub 3 for the corner drop)

| Case | Along layers: peak (hot 0.01 mm3) MPa | Across layers: peak | Interface shear: peak | von Mises peak (hot) | Highest ligament | SF low (central) |
|---|---|---|---|---|---|---|
| Hover, thrust through the screw heads | 0.80 (0.62) | 0.03 | 0.07 | 0.80 (0.61) | screw 3 | 49 (56) along |
| Hover, motor base bonded to the hub (bound) | 0.02 | 0.04 | 0.02 | 0.05 | screw 2 | over 400 |
| 3x burst, thrust through the screw heads | 2.40 (1.87) | 0.10 | 0.20 | 2.40 (1.82) | screw 3 | 16 (19) along; 100 shear |
| Screw clamp, 10 N per screw (est), no flight load | 1.66 (1.31) | -4.38 (compression) | 1.11 | 3.83 (3.73) | screw 3 | 20 / 4.38 = 4.6 against the across-layer strength used for compression (est) |
| Flat drop, 1 m, energy-equivalent upper bound | 14.7 (0.3) | -123.8 (compression) | 39.5 (11.1) | 88.3 (45.2) | screw 1 | hot von Mises 45.2 above the 39 MPa along-layer strength used as a proxy: 0.86 |
| Corner drop, 1 m, energy-equivalent (hub 3) | 0.54 (0.23) | 1.00 | 0.42 | 0.95 (0.45) | screw 3 | 20 across |

All (FE); SF (calc). r3 (S3): burst 2.26 along (SF 17), clamp 3.80 von Mises and -4.35 across (4.6), flat 89.6 von
Mises peak, corner 0.92. The ligament is unchanged in role: 6 % more in the burst, the clamp within 1 %, the drops within 3 %. The hub-2 spoke roots carry 2.8 times the ligament's hot spot in the burst (5.15 against 1.87 MPa, S3),
against 5 times in r3. The clamp, not the thrust, still sizes the ligament.

### 3.3 Duct-wall spoke roots (sharp in r3 and r5)

The 12 roots where the spokes meet the duct walls, region r 24.6 to 27.2 mm about each motor axis, z under 6 mm, within
3 mm (arc) of a spoke centreline. Global L3 (FE; hot spot inside the region, 0.1 mm3):

| Case | Along layers hot (peak) | Across layers hot (peak) | Shear hot | von Mises hot (peak) | Where (r5) | SF low, along / across |
|---|---|---|---|---|---|---|
| Hover | 1.33 (1.55) | 1.10 (1.10) | 0.59 | 1.53 (1.57) | along: guard 4 bottom edge; across: guard 2, z 3.6 | 29 / 18 |
| 3x burst | 3.98 (4.66) | 3.30 (3.30) | 1.77 | 4.59 (4.70) | along: guard 4 low spoke (65.1, -33.3, 0); across: guard 2 (-66.4, 33.1, 3.6) | 9.8 / 6.1 |
| Flat drop 1 m | 12.8 (13.1) | 4.6 (4.6) | 4.1 | 14.0 (14.3) | guard 4 inner spoke by the tray boss | 3.0 / 4.3 |
| Corner drop 1 m | 61.8 (61.8) | 66.3 (77.5) | 22.7 | 66.1 (72.4) | along: guard 3 low spoke at the wall (-34.3, -65.2, 2.5); across: guard 3 inner (tall) spoke at the wall by the tray boss (-21.1, -21.3, 4.7) | 0.63 / 0.30 |

r3, same region and mesh (FE): burst 3.96 / 3.28 / 1.85 (along / across / shear), corner 57.1 / 68.2 / 22.3: the roots
are the same in both frames and their stresses move less than 1 % in flight and -3 to +8 % in the corner drop.

The global meshes do not resolve the corner, so two roots were checked by submodel (`rootsub.py`): the solid within R
7 mm and z under 8 mm of the root, cut from the STEP and driven by the L3 displacements; T1 / T2 / T3 have 0.4 / 0.2 /
0.1 mm at the root (7,577 / 25,358 / 141,666 nodes for root A). Root A is guard 2's, the highest across-layer root of
the burst; root B is guard 3's low spoke, the highest along-layer root of the corner drop. (FE)

| Submodel | Quantity | T1 (0.4 mm) | T2 (0.2 mm) | T3 (0.1 mm) |
|---|---|---|---|---|
| A, 3x burst | along layers, hot (single-node peak), MPa | 3.81 (5.3) | 3.85 (8.3) | 3.54 (10.5) |
| A, 3x burst | across layers, hot (peak), MPa | 4.30 (4.95) | 4.19 (5.19) | 3.66 (5.23) |
| A, 3x burst | von Mises, hot (peak), MPa | 5.34 (7.2) | 4.98 (11.4) | 4.74 (12.8) |
| B, 3x burst | along / across layers, hot, MPa | 3.33 / 3.33 | 4.23 / 3.02 | 2.99 / 2.78 |
| B, corner drop | along layers, hot (peak), MPa | 57.4 (58.8) | 56.7 (82.6) | 55.0 (105.9) |

The single-node peak grows 2.0 times from 0.4 to 0.1 mm (A, along) and 1.8 times (B, corner): the root is a sharp
re-entrant corner, as the hub roots of r3 were. The along-layer hot spot of A is settled to 8 % (3.8 to 3.5;
B scatters 3.0 to 4.2); the across-layer hot spot falls 15 % from T1 to T3 and is above the global L3 value (3.30).

Verdict. Yes, the duct-wall roots carry a hot spot, by the across-layer measure: resolved, root A reads 3.7 to 4.3 MPa
across the layers at the 3x burst, SF 4.7 to 5.5 (low strength), against 6.9 for the hub roots of the same hub measure
(S3 2.89 MPa) and 5.3 for the four-hub global value. It is the lowest across-layer margin of r5 in flight, and the last
sharp spoke root. The along-layer margin there is 10 or more, above the hub roots' 7.1; the corner drop does not govern
it (55 to 57 MPa along, SF 0.7, with the cap seat and nose skin lower). Filleting the duct-wall roots is justified as the
next geometry change, not as a strength need: the 4.7 rests on a submodel driven
by the L3 displacements, the 0.1 mm3 measure, isotropic PLA at room temperature and no preload, so it ranks the sites
rather than setting a limit. OCC could not fillet these edges in r5 (section 1). The 12 roots are identical in r3 and
r5, so the same correction applies to r3.

### 3.4 Modes against the rotor (whole hover range)

Free-free, L3, CalculiX *FREQUENCY. Six rigid-body modes at 0.000 to 0.010 Hz in every set (FE). "Hub share" = largest
displacement of any hub (disc and root ring, r under 8.6 mm) divided by the largest of the mode; r3's column in
`RESULTS.md` used the r3 hub region, so hub shares compare to about 0.05, frequencies exactly.

First six elastic modes, Hz (FE):

| Set | r3 | r5 | Change |
|---|---|---|---|
| Bare frame | 51.6 / 54.7 / 108.8 / 110.5 / 113.2 / 129.8 | 51.9 / 54.9 / 109.7 / 111.0 / 114.2 / 131.7 | +0.3 to +1.5 % |
| Motors as point masses (rigid on the hub tops) | 42.1 / 44.9 / 81.5 / 98.3 / 99.5 / 118.1 | 42.4 / 45.1 / 82.4 / 99.1 / 100.9 / 121.2 | +0.4 to +2.6 % |
| Flight set (payload rigid on the bosses, cap) | 92.5 / 104.6 / 107.0 / 119.7 / 151.2 / 159.8 | 94.7 / 106.6 / 108.6 / 121.1 / 153.9 / 161.6 | +1.1 to +2.4 % |

Rotor range: 28,100 to 33,750 rpm (CFD estimate 33,750, 28,100 to 33,300 after the validation errors, section 1).
1P 468.3 to 562.5 Hz, blade pass 936.7 to 1125 Hz (calc). Bands checked: those ranges widened by 15 % each end, 398 to
647 Hz and 796 to 1294 Hz. 3x thrust at sqrt(3) times the speed (calc, constant CT): 1P 811 to 974 Hz (690 to 1120),
blade pass 1622 to 1949 Hz (1379 to 2241). Computed range: bare to 889 Hz (40 modes), motors-only to 1668 Hz (72),
flight set to 1554 Hz (76); the bare set's blade-pass and the 3x blade-pass bands are covered only in part.

| Set | Modes in the 1P band, 398 to 647 Hz (inside the speed range itself, 468 to 562 Hz) | of which hub share 0.6 or more (0.8 or more) | Modes in the blade-pass band, 796 to 1294 Hz (inside 937 to 1125 Hz) | Hub share in the blade-pass band |
|---|---|---|---|---|
| Bare | 10 (5) | 6 (1) | 5 to 889 Hz only (0) | 0.75 to 1.00 (hub discs without the motor mass) |
| Motors as point masses | 15 (3) | 7 (5) | 12 (5) | 0.05 to 0.32 |
| Flight set | 22 (8) | 11 (8) | 19 (8) | 0.03 to 0.32 |
| r3 read against the same bands: flight set | 17 (9) | 10 (3) | 13 to 1141 Hz only (8) | 0.03 to 0.26 |

All counts (FE modes, calc bands).

Modes of the flight set inside the hover 1P range, 468 to 562 Hz (FE): 486.9 (hub share 0.33), 491.5 (0.28), 517.9
(0.40), 527.3 (0.97), 536.1 (0.59), 539.0 (0.50), 547.9 (1.00), 558.3 Hz (0.54). The two that move a hub as much as
anything are mode 34 at 527.3 Hz (hub 2 rocking with guard 2's wall) and mode 37 at 547.9 Hz (hub 3 rocking,
guards 1 and 4 moving with it), figures of section 5. Mode 37 sits at -2.6 % of the CFD 1P (562.5 Hz) and -1.3 % of the 33,300 rpm 1P
(555.0 Hz); the 1P passes 527 Hz at 31,600 rpm (calc). Motors-only: 480.4 (0.54), 532.0 (0.60), 542.5 Hz (0.48).

The fillets moved the family of hub modes up. In r3 the modes in which the hubs and spokes move most (hub share 0.91 to
0.98) lay at 335.8 to 361.0 Hz motors-only and (the spoke-dominated ones) 328 to 355 Hz in the flight set; in r5 they are at 394.3 to 434.0 Hz
(motors-only, hub share 0.97 to 0.99, five modes) and 404.2, 411.2, 413.1 and 417.8 Hz (flight set, 0.97 to 0.98), 17
to 23 % higher (FE). The pictures (`mode_modal_full_24` to `_27`) show the hubs turning about the motor axis on S-bent
spokes, so rotor torque ripple drives them, not a thrust force. They now sit 7 to 16 % below the lower end of the hover
1P range (468 Hz), where r3's sat 23 to 28 % below it, and inside the +/-15 % band edge (398 Hz): flagged. A rotor that
hovers slower than 28,100 rpm (24,250 to 25,070 rpm puts 1P on 404 to 418 Hz, calc) meets them; the CFD hover
speed range does not.

Flags. (1) No part of the hover speed range is clear of flight-set modes: 8 lie inside it, 2 of them hub-dominated
(527.3 and 547.9 Hz). (2) The hub family at 404 to 421 Hz is inside the widened band, below the range. (3) Blade pass:
8 flight-set modes inside 937 to 1125 Hz, hub share 0.10 or less, duct-wall and body modes driven by the blade-tip
pressure on the throat wall, as in r3. (4) 3x thrust: 3 flight-set modes inside 811 to 974 Hz, hub share 0.25 or less.
No response amplitude is modelled (unbalance, duct pressure field and damping unknown), so these are coincidences in
frequency, not predicted resonances. The L3 frequencies carry about +/-2 % from mesh (section 4). Rests on: the payload
as a rigid body on the bosses, motors rigid on the hub tops, isotropic PLA with E 3000 MPa (E scatter moves every mode
by half its relative change, calc).

### 3.5 Drops from 1 m (4.43 m/s, calc)

Same energy-equivalent static loads as r3 (`RESULTS.md` sections 3 and 4.4): linear, rigid floor; first damage at
v1 = 4.43 m/s x strength / stress, h1 = v1^2 / (2 g) (calc). Governing values below are the frame-wide hot spot
(0.1 mm3 anywhere outside the contact zone and the slivers); a region's own hot spot (section 3.3) can sit below it.

Corner (30 deg bank, guard 1's outer bottom edge first), inertia relief:

| Quantity | r3 | r5 | Tag |
|---|---|---|---|
| Contact compliance along the floor normal | 2.18 mm/N (0.46 N/mm) | 2.15 mm/N (0.47 N/mm) | (FE) |
| Effective mass at the contact | 26.5 of 128.1 g | 26.6 of 128.2 g | (calc) |
| Peak contact force at 4.43 m/s | 15.4 N | 15.6 N | (calc) |
| Along layers, hot | 123.8 MPa, hub 3 rim at a spoke root (-47.0, -38.0, 1.6) | 86.6 MPa, nose top skin (57.2, 10.9, 22.4); hub 3 spoke roots 66.6 (submodel S3 70.1) | (FE) |
| Across layers, hot | 70.4 MPa, guard 3 inner spoke root at the tray boss (-21.5, -20.9, 4.7) | 69.7 MPa, cap seat (-7.7, 59.6, 13.2); guard 3 inner spoke root 66.3 | (FE) |
| Interface shear, hot | 47.0 MPa, hub 3 spoke roots | 44.1 MPa, cap seat; hub 3 spoke roots 26.8 | (FE) |
| von Mises, hot / peak | 132.8 / 229.7 MPa, hub 3 spoke root | 116.1 MPa cap seat / 117.6 MPa one node on guard 2's lip | (FE) |
| SF at 1 m (low strength) | along 0.32, across 0.28, shear 0.43 | along 0.45, across 0.29, shear 0.45 | (calc) |
| First damage | across 1.26 m/s, 8 cm (14.7 cm central); along 1.40 m/s, 10 cm | across 1.27 m/s, 8 cm (15.0 cm central); along 1.99 m/s, 20 cm | (calc) |
| Blade-tip gap | 1.52 mm at guard 3; 0.85 mm gap closes at 8.6 N, 2.47 m/s, 31 cm | 1.42 mm at guard 1; closes at 9.3 N, 2.65 m/s, 36 cm | (FE), (calc) |
| Ligaments (hub 3, S3) | 1.2 MPa or less | 1.3 MPa or less | (FE) |

Flat (rigid floor under the whole underside, upper bound):

| Item | Stiffness, r5 (unit case) | Peak force at 4.43 m/s, r5 | Tag |
|---|---|---|---|
| Each motor unit (4.04 g) on a rigid base over the 1.6 mm hub disc | 315,700 to 318,500 N/mm (r3 316,000 to 319,000) | 5.0 kN | (FE), (calc) |
| Cap (5.80 g) on its seats | 865 N/mm (r3 861) | 314 N | (FE), (calc) |
| Frame's own mass (22.8 g), its 1 g shape | 0.57 nJ strain energy at 1 g | 19,860 g | (FE), (calc) |
| All three together (one case) | along 169.3 MPa hot at the cap-seat tab (-7.7, 57.5, 15.2) (r3 174.0); across 60.5 tension, -129.4 compression in the upper body (r3 61.7, -116.1); von Mises 137.0 hot (r3 148.4) | | (FE) |

SF at 1 m (low strength): along 0.23 (r3 0.22), across 0.33 in tension (r3 0.32). First damage (calc): along the
layers at 1.02 m/s, 5.3 cm (7.1 cm on the central 45 MPa; r3 5.0 cm). At the hub spoke roots the fillets take the
along-layer tension from 58.1 to 35.4 MPa (FE) but not the crush: across-layer compression -89.1 MPa (r3 -90.2), the
1.6 mm disc squeezed between a rigid motor and a rigid floor. The cap-seat geometry is the same in r3 and r5, so the
split by item of r3 (`RESULTS.md` section 4.4: the cap on its tabs drives the governing stress) holds.

Reading. The fillets halve the corner-drop stress at the far hub (123.8 to 66.6 MPa along the layers, 229.7 to 79.2
MPa von Mises peak) and move the governing location to the nose skin and cap seat, which r5 does not change. The drop
outcome is the same as r3: at 1 m on a hard floor the frame breaks in this model in both attitudes, with first damage
from 5 cm (flat) and 8 cm (corner). Rests on: as r3 (linear to the strength, rigid floor, no rebound or crush energy,
items at their peaks together in the flat case, the payload carried by the tray onto the floor or as a rigid body on
the bosses).

## 4. Mesh convergence

Element size at the hub spoke roots: L1 1.0, L2 0.7, L3 0.58 mm (global); S1 0.4, S2 and S3 0.3 mm (hub submodels,
S3 refines only the ligament). The submodels are driven by the L3 result of the same case.

Spoke-root hot spot of hub 2 alone (0.1 mm3 inside its root ring, r 6.8 to 8.6 mm, z under 3 mm; the same measure in
the global meshes, `post.py roots`, and in the submodels), 3x burst, along the layers, MPa (FE):

| Frame | Quantity | L1 | L2 | L3 | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| r3 (sharp) | hot spot | 7.62 | 10.14 | 9.15 | 9.50 | 8.48 | 9.04 |
| r3 (sharp) | single-node peak | 10.8 | 13.3 | 14.4 | 18.6 | 17.7 | 17.6 |
| r5 (R 1.5 / R 0.5) | hot spot | 4.34 | 5.20 | 4.63 | 5.20 | 5.20 | 5.15 |
| r5 (R 1.5 / R 0.5) | single-node peak | 4.44 | 5.83 | 5.83 | 7.45 | 6.78 | 6.08 |
| r5 | across layers, hot spot | 3.50 | 3.59 | 3.39 | 3.17 | 3.05 | 2.89 |

Reading. r3: the hot spot scatters between 8.5 and 10.1 MPa from L2 on with no trend, and the single-node peak rises
with refinement from 10.8 to 17.6 to 18.6 MPa: a sharp re-entrant corner with no converged value. r5: the three
submodel levels agree to 1 % (5.20 / 5.20 / 5.15) and match L2; L3 reads 11 % low and L1 17 % low. The single-node peak is not
converged: it rises over the global levels (4.4 / 5.8 / 5.8), is highest at S1 (7.45) and falls to 6.08 at S3, but stays
1.0 to 1.4 times the hot spot, where r3's is 1.4 to 2.1 times and rises. Only S1 and S2 differ at the root (0.4 and
0.3 mm; S3 refines the ligament), so the hot spot of r5 rests on two root sizes plus L2: it converges from 0.4 mm
elements down (5.9 along the R 1.5 arc); on the global levels alone it would not be called converged. The across-layer value at the toe of the
R 0.5 fillet still falls 4 to 5 % per submodel level, so the global value used for its margin (3.76) is on the
cautious side. Margins in section 3.1 use the four-hub hot spot of L3 (5.48 along, 3.76 across), which is above
every hub-2 hot spot of the table; on the converged hub-2 value (5.20) the burst SF along the layers is 7.5 (calc).

Four-hub region values, case 1 (hover), and the global quantities (FE):

| Quantity (case 1, hover) | r3 L1 / L2 / L3 | r5 L1 / L2 / L3 | r5 L1 to L2 | r5 L2 to L3 |
|---|---|---|---|---|
| Spoke roots at the hubs, along layers, hot (MPa) | 3.38 / 3.78 / 4.06 | 1.45 / 1.73 / 1.83 | +20.0 % | +5.3 % |
| Spoke roots at the hubs, across layers, hot (MPa) | 1.21 / 1.46 / 1.88 | 1.27 / 1.32 / 1.25 | +3.8 % | -5.0 % |
| Spoke roots at the hubs, von Mises, hot (MPa) | 3.57 / 3.74 / 3.71 | 1.81 / 2.09 / 2.17 | +15.8 % | +3.4 % |
| Spoke roots at the hubs, von Mises, single-node peak (MPa) | 3.66 / 4.52 / 4.76 | 1.88 / 2.20 / 2.30 | +17.4 % | +4.6 % |
| Spoke roots at the duct walls, along layers, hot, highest guard (MPa) | 1.53 / 1.37 / 1.30 | 1.39 / 1.40 / 1.33 | +0.7 % | -5.1 % |
| Spoke roots at the duct walls, 3x burst, single-node peak, highest guard (MPa) | 4.68 / 4.83 / 4.65 | 4.51 / 4.80 / 4.66 | +6.5 % | -3.0 % |
| Hub 2 rise relative to the bosses (mm) | 0.2568 / 0.2501 / 0.2557 | 0.2461 / 0.2438 / 0.2477 | -0.9 % | +1.6 % |
| Largest displacement (mm) | 0.4502 / 0.4356 / 0.4473 | 0.4342 / 0.4318 / 0.4429 | -0.6 % | +2.6 % |
| Tip-gap closing, largest (mm) | 0.0253 / 0.0255 / 0.0247 | 0.0228 / 0.0226 / 0.0224 | -0.9 % | -0.9 % |
| First elastic mode, motors-only (Hz) | 42.23 / 42.18 / 42.09 | 42.40 / 42.38 / 42.35 | -0.05 % | -0.07 % |
| Sixth elastic mode, motors-only (Hz) | 118.62 / 118.37 / 118.10 | 121.17 / 121.40 / 121.20 | +0.2 % | -0.2 % |
| Fortieth mode, motors-only (Hz) | 555.87 / 548.23 / 539.89 | 590.80 / 587.69 / 582.82 | -0.5 % | -0.8 % |

The duct-wall roots (sharp in both frames) hold their global peak within 7 % over L1 to L3 at the spoke size (0.52 mm at
L3), which is too coarse to show the corner: the submodels of section 3.3 show the peak growing 2.0 times from 0.4 to
0.1 mm, so the global hot spot there (3.30 MPa across) is 10 to 25 % low. Ligament (S1 / S2 / S3, r5): burst peak 2.425 / 2.423 / 2.397
(-0.1 %, -1.1 %), clamp von Mises 3.889 / 3.820 / 3.828 (-1.8 %, +0.2 %), clamp across -4.457 / -4.356 / -4.381,
flat-drop von Mises hot 46.5 / 44.9 / 45.2 (FE): converged as in r3. Corner drop, hub 3 spoke roots (S1 / S2 / S3):
hot 63.9 / 69.2 / 70.1 MPa (+8.3 %, +1.4 %), peak 73.8 / 78.5 / 78.7 (FE); r3 98.4 / 115.0 / 106.2, peak 204 / 217 /
209. Displacements, the tip gap and the low modes are settled to 3 % (the first mode to 0.07 %); the fortieth mode
still moves 0.8 % per level, so the band flags of section 3.4 carry about +/-2 % (small against the +/-15 % bands).

## 5. Figures

ParaView 6.2.1 (`figs.py`) from the CalculiX results through FreeCAD's .frd reader, as for r3: white ground, Viridis,
the same camera for every view of one kind (`iso` for the whole frame, `hub2w` and `hub3` for a hub, `lig2` and
`lig3` for the ligaments, `guard3` for a whole guard). The hub-2 close-ups use `hub2w`, from the west-south-west,
because r5's hub-2 peak sits on the face of a spoke that r3's `hub2` camera does not see. Deformed shapes over the
undeformed outline (thin grey edges), scale factor per picture; von Mises in MPa; the colour scale is capped at the
hot spot and the peak node is marked with a black sphere and its value.

| File | Caption |
|---|---|
| `figs_r5/bc_flight.png` | Loads and supports, case 1 hover (n = 1): thrust 0.256 N per hub on the screw heads (arrows up), payload 0.81 N on the four boss bores and cap 0.032 N on its seats (arrows down), red boxes the 3-2-1 support on three boss bores; frame weight as body load (not drawn); torque on the pins and air loads not drawn. Same as r3 |
| `figs_r5/mesh_global_hub2.png` | L3 mesh at hub 2 (0.58 mm on the hub and its fillets, 0.52 mm on the spokes), elements cut by a 32 mm box about the motor axis |
| `figs_r5/mesh_sub_ligament.png` | S3 submodel mesh of hub 2 at the three ligaments: 0.055 mm elements, 8.5 across the 0.65 mm ligament; 0.3 mm on the hub and the R 1.5 / R 0.5 fillets |
| `figs_r5/vm_hover.png` | Von Mises, case 1 hover (L3). Deformation x 10. Colour capped at the hot spot 2.18 MPa; peak node 3.89 MPa at the tail cap-seat gap (-82.6, 0.0, 13.2), the one-node value of section 3.1 |
| `figs_r5/vm_hover_hub2.png` | As above, hub 2 close-up (camera `hub2w`), deformation x 10; spoke-root peak 2.30 MPa on the R 1.5 fillet, (-39.1, 47.7, 1.7) |
| `figs_r5/vm_burst.png` | Von Mises, 3x thrust burst (L3). Deformation x 2. Colour capped at the hot spot 6.53 MPa; peak node 11.67 MPa at the tail cap-seat gap |
| `figs_r5/vm_burst_hub2.png` | As above, hub 2 close-up (camera `hub2w`), deformation x 2; spoke-root peak 6.91 MPa at (-39.1, 47.7, 1.7). Against r3's `figs/vm_burst_hub2.png`: 14.28 MPa at the sharp corner |
| `figs_r5/vm_flat_eq.png` | Von Mises, 1 m flat drop, energy-equivalent static load, rigid floor (upper bound). Deformation x 0.5. Colour capped at the hot spot 137 MPa; peak node 137 MPa at the cap-seat tab (-7.7, 57.5, 15.2) |
| `figs_r5/vm_corner_eq.png` | Von Mises, 1 m corner drop, 30 deg bank, guard 1 first, energy-equivalent static load with inertia relief. Deformation x 0.1. Colour capped at the hot spot 116 MPa (cap seat); peak node 118 MPa on guard 2's lip (-23.3, 61.5, 13.0) |
| `figs_r5/vm_corner_eq_hub3.png` | As above, hub 3 close-up, deformation x 0.1; spoke-root peak 79 MPa at (-37.6, -47.3, 1.7) (r3: 230 MPa) |
| `figs_r5/vm_corner_eq_guard3.png` | As above, guard 3 whole (camera `guard3`), deformation x 0.1; colour capped at the duct-wall spoke roots' own von Mises hot spot 66 MPa; black sphere at their across-layer maximum, 77 MPa (hot spot 66), the inner spoke where it meets the wall by the tray boss, (-21.1, -21.3, 4.7) |
| `figs_r5/vm_rootA_burst.png` | Von Mises in the duct-wall root submodel A (guard 2, `rootsub.py`, 0.1 mm at the root), 3x burst, undeformed, camera `rootA`. Colour capped at the 0.1 mm3 hot spot 4.74 MPa; peak node 12.8 MPa at (-65.6, 33.2, 3.8), a sharp corner. Yellow on the cut faces (spoke end, wall top z 8) is the boundary layer of the interpolated L3 displacements, outside the r 5 mm read |
| `figs_r5/vm_rootB_corner.png` | As above, root B (guard 3 low spoke), 1 m corner drop, undeformed, camera `rootB`. Colour capped at the hot spot 55.7 MPa; peak node 92.7 MPa at (-33.0, -65.5, 1.8) |
| `figs_r5/vm_ligament_burst.png` | Von Mises in the hub 2 submodel (S3), 3x burst, undeformed. Ligament peak 2.40 MPa at the edge of the screw-3 hole on the top face; the spoke roots exceed the colour range |
| `figs_r5/vm_ligament_flat.png` | Von Mises in the hub 2 submodel (S3), 1 m flat drop upper bound, undeformed: the hub crushed between the rigid motor base and the floor; ligament peak 88.3 MPa |
| `figs_r5/vm_ligament_corner.png` | Von Mises in the hub 3 submodel (S3), 1 m corner drop, undeformed: ligaments under 1 MPa (peak 0.95); the spoke roots carry the far motor's inertia |
| `figs_r5/mode_modal_bare_07.png` | Bare frame, free-free, mode 7: 51.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.57 |
| `figs_r5/mode_modal_bare_08.png` | Bare frame, free-free, mode 8: 54.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.67 |
| `figs_r5/mode_modal_bare_09.png` | Bare frame, free-free, mode 9: 109.7 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 3; hub share 0.68 |
| `figs_r5/mode_modal_bare_10.png` | Bare frame, free-free, mode 10: 111.0 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.56 |
| `figs_r5/mode_modal_bare_11.png` | Bare frame, free-free, mode 11: 114.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 3; hub share 0.48 |
| `figs_r5/mode_modal_bare_12.png` | Bare frame, free-free, mode 12: 131.7 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.42 |
| `figs_r5/mode_modal_motors110_07.png` | Frame with motor point masses, free-free, mode 7: 42.4 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.58 |
| `figs_r5/mode_modal_motors110_08.png` | Frame with motor point masses, free-free, mode 8: 45.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.70 |
| `figs_r5/mode_modal_motors110_09.png` | Frame with motor point masses, free-free, mode 9: 82.4 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 4; hub share 0.85 |
| `figs_r5/mode_modal_motors110_10.png` | Frame with motor point masses, free-free, mode 10: 99.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: tray boss near motor 2; hub share 0.58 |
| `figs_r5/mode_modal_motors110_11.png` | Frame with motor point masses, free-free, mode 11: 100.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 3; hub share 0.35 |
| `figs_r5/mode_modal_motors110_12.png` | Frame with motor point masses, free-free, mode 12: 121.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: tray boss near motor 1; hub share 0.58 |
| `figs_r5/mode_modal_full_07.png` | Flight set, free-free, mode 7: 94.7 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 1; hub share 0.54 |
| `figs_r5/mode_modal_full_08.png` | Flight set, free-free, mode 8: 106.6 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 2; hub share 0.41 |
| `figs_r5/mode_modal_full_09.png` | Flight set, free-free, mode 9: 108.6 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct lip near motor 3; hub share 0.51 |
| `figs_r5/mode_modal_full_10.png` | Flight set, free-free, mode 10: 121.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: upper body and cap seat near motor 1; hub share 0.44 |
| `figs_r5/mode_modal_full_24.png` | Flight set, free-free, mode 24: 404.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: spokes near motor 2; hub share 0.97 |
| `figs_r5/mode_modal_full_25.png` | Flight set, free-free, mode 25: 411.2 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: spokes near motor 1; hub share 0.98 |
| `figs_r5/mode_modal_full_26.png` | Flight set, free-free, mode 26: 413.1 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: spokes near motor 1; hub share 0.97 |
| `figs_r5/mode_modal_full_27.png` | Flight set, free-free, mode 27: 417.8 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: spokes near motor 4; hub share 0.97 |
| `figs_r5/mode_modal_full_28.png` | Flight set, free-free, mode 28: 420.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 3; hub share 0.80 |
| `figs_r5/mode_modal_full_34.png` | Flight set, free-free, mode 34: 527.3 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 2; hub share 0.97 |
| `figs_r5/mode_modal_full_37.png` | Flight set, free-free, mode 37: 547.9 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: spoke root at hub near motor 3; hub share 1.00 |
| `figs_r5/mode_modal_full_40.png` | Flight set, free-free, mode 40: 592.8 Hz (FE). Displacement magnitude divided by its maximum; largest displacement drawn as 6 mm; grey: undeformed edges. Largest motion: duct wall near motor 1; hub share 0.81 |

## 6. Limits and open risks

1. Hard-floor drops still govern, by a wide margin, and the fillets do not change that: the governing hot spots of
   both 1 m drops are above the printed-PLA strength (section 3.5), first damage from 5 cm (flat) and 8 cm (corner). The
   governing locations are now the cap-seat tabs, the nose top skin and the cap seat, none of which r5 changes. The
   foam soles, the floor, the cap shell's own flexibility and crushing at the contact are outside this model; the
   1.0 m ceiling and the foam-mat rule rest on this, as for r3. A drop test of a spare frame on the mat is the open
   check.
2. Hub spoke roots, now filleted. The hot spot converges once the root has 0.4 mm elements or finer (section 4); the
   global L3 mesh reads hub 2 alone 11 % low against the submodels, and the margins use the four-hub hot spot of L3,
   which is the higher number. The R 0.5 hub-top fillet is resolved only in the submodels (2.6 elements over its arc);
   the across-layer hot spot sits at its toe and still falls 5 % per submodel level, so its 5.3 margin is on the
   cautious side of the converged value. The R 1.5 rim fillets are as drawn in the STEP (FreeCAD/OCC); a print that
   rounds them less (0.42 mm wall lines, 0.2 mm layers) is not modelled.
3. Duct-wall spoke roots are sharp (section 3.3). The two submodels (0.4 to 0.1 mm) show a singular peak and an
   across-layer hot spot of 3.7 to 4.3 MPa at the 3x burst, SF 4.7 to 5.5: the lowest across-layer margin of r5 in
   flight. Only two of the twelve roots were resolved; the others, and the boss-side roots of guards 3 and 4, are not. The cut faces
   of the submodels carry a boundary layer from the interpolated L3 displacements (figures); only nodes within r 5 mm of
   the root and z under 6 are read.
4. The far motors in a corner drop: the hub 3 roots, which governed r3's along-layer corner stress (123.8 MPa), now
   carry 66.6 MPa; the governing stress moves to the nose skin and cap seat.
5. Flat-drop numbers are an upper bound with no physical compliance, as r3: 5.0 kN per motor through a 1.6 mm PLA disc
   on a rigid floor; the M1.4 pan heads below the hub are not in the model.
6. Ligaments: unchanged in role. 2.4 MPa in a 3x burst (FE); a 10 N screw clamp (est) puts 3.8 MPa von Mises and
   4.4 MPa compression across the layers in them; no screw torque is specified; creep under the clamp is not modelled.
7. Modes: no rotor speed in 28,100 to 33,750 rpm is clear of flight-set modes: 8 lie inside the 1P range, 2 of
   them hub-dominated (527.3 and 547.9 Hz), and the fillets raise the hub family to 394 to 434 Hz, 7 to 16 % below the
   range's lower end, so a rotor that hovers slower than the CFD (404 to 418 Hz is 24,250 to 25,070 rpm) meets it. The
   response needs the unbalance, the duct pressure field and damping, none of them modelled. A tap test of the printed
   frame and the blackbox gyro spectrum of the tethered hover are the checks.
8. Model limits as r3 (`RESULTS.md` section 7, item 7): isotropic, linear, static, room temperature; the mesh is 1.0 to
   1.2 % light against CAD; the payload a rigid body in the modal and drop cases and a load split in flight; the cap a
   mass on its seats. The rotor band rests on the rotorDisk CFD of an estimated Gemfan geometry with its validation
   errors (28,100 to 33,750 rpm), not on a measured speed: the blackbox rpm log of the tethered hover is the check.
9. One node at the tail cap-seat gap (-82.6, 0.0, 13.2) is the single-node peak of r5 in flight (12.0 MPa along the
   layers in the burst) and of r3 (12.9); it sits in a 0.1 mm gap corner meshed by the narrow-face field, holds its
   value at every level, and the hot spot there is 4.15 MPa. It is reported and left out of the margins, which use hot
   spots.
10. Elements of quality under 0.01 (0.43 % at L3) at the lip and nose-skin junction and along the narrow cap-seat faces
    are excluded from every peak and hot spot; 11 surface gaps of about 0.1 mm were closed there by the fill step.

## Addendum, 30 November: hover speed from the vehicle CFD (calc on FE)

The vehicle CFD puts hover at 36,940 rpm (calc from cfd.md 7.3) and its thrust error against UIUC is -3 to -31 %, so the
speed band moves from 28,100 to 33,750 rpm to 30,700 to 36,900 rpm (calc, thrust as speed squared): 1P 511 to 616 Hz.
Ten flight-set modes lie inside it: 517.9, 527.3, 536.1, 539.0, 547.9, 558.3, 567.9, 592.8, 601.2 and 605.6 Hz (FE, modes 33
to 42). Mode 43 at 616.1 Hz sits on the top end, on the CFD hover 1P of 615.7 Hz. The mode frequencies carry about 2 %.
No response amplitude is modelled. The blackbox rpm log of the tethered hover is the check.
