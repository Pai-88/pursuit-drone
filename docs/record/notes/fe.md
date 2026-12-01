# Printed frame stiffness, stress and modes, PURSUIT-1

Finite-element study of the PLA frame v3.4, simulation only. Nothing is built or measured.
Tags: (FE) this model, (est) estimate or assumption, (spec) CAD or data-sheet value.
Pictures: `docs/record/fig/sim_fe_thrust.png`, `sim_fe_landing.png`, `sim_fe_squeeze.png`, `sim_fe_modes.png`,
`sim_fe_tab.png` (MATLAB, `sim/fe/plot_fe.m`). Numbers, scripts and the comparisons with v3.3d and with the earlier run:
`sim/fe/README.md`, `sim/fe/results.json`; the v3.3d results are kept in `sim/fe/results_v33d.json`. Date 2026-11-21.

## 1. Model

| Item | Value | Tag |
|---|---|---|
| Geometry | `frame_only.step`, checks 3.4, 23.56 g in CAD, 23.57 g in the mesh (v3.3d 22.76 g) | (spec) |
| Mesh, main | 181081 quadratic tetrahedra (C3D10), 366420 nodes, 0.3 to 1.2 mm | (FE) |
| Mesh, coarse | 107717 elements, 220415 nodes, 0.5 to 1.8 mm | (FE) |
| Tab mesh | 26601 elements, 48868 nodes, 0.1 to 0.25 mm | (FE) |
| Solver | CalculiX 2.23, linear static and modal | (FE) |
| Material | PLA, E 3000 MPa, Poisson 0.35, density 1.24 g/cm3, isotropic, linear | (est) |
| Saddle seat | r 10.3 about the cell axis at z 19.4: cell radius 9.3 plus the 1 mm foam pad, read from `params.json` and checked against `checks.json`; the pad itself is not modelled | (spec) |

The v3.3d study meshed the frame at 0.3 to 1.15 mm. On v3.4 that size (390525 nodes) stops the solver bundled with
FreeCAD inside its SPOOLES factorisation; a larger stack, fewer threads and the iterative solver did not get round it.
The main mesh is therefore 0.3 to 1.2 mm, the size that solves (details: `sim/fe/README.md`, section 1).

Anisotropy: a printed part is weaker and less stiff across layers than along them, and the model has one E. Stiffness
and frequencies are therefore upper-side estimates for loads across layers; stresses carry no strength allowance.
Stress is the 99.9th percentile of nodal values (P99.9) unless "peak node" is stated.

## 2. Cases

| Case | Restraint | Load | Tag |
|---|---|---|---|
| 1 Thrust | saddle seats fixed (alternative: four standoff tops) | 1.05 N up on each motor seat, 4.2 N in all; also one motor alone | (est) |
| 2 Landing | saddle seats | 10 N up on the foot-1 underside ring, 9.2 mm2, about 9 times the 110.2 g weight | (est) |
| 2b Flat landing | saddle seats | 10 N up on each of the four foot rings at once, 40 N in all (new in v3.4) | (est) |
| 3 Guard squeeze | saddle seats | 10 N on a 5 mm by 1.1 mm patch of the guard wall at the prop plane, azimuth swept; at 45 deg the patch covers the seam boss | (est) |
| 4 Modal | free-free | masses: cell 47 g, motors 3.45 g each, board 3.76 g; cell bonded or free to turn on the saddles | (est) |
| 5 Latch tab | root fixed | 0.45 mm push on the latch strip | (FE) |

## 3. Results

| Quantity | v3.4 | v3.3d | Tag |
|---|---|---|---|
| Thrust, four motors: hub uz, max displacement | 0.42 mm, 0.83 mm | 0.62 mm, 1.26 mm | (FE) |
| Thrust, four motors: P99.9 von Mises, peak node | 3.9 MPa, 7.5 MPa | 5.1 MPa, 25 MPa | (FE) |
| Thrust, one motor: hub uz, P99.9 von Mises | 0.46 mm, 3.1 MPa | 0.57 mm, 3.9 MPa | (FE) |
| Thrust, standoff-top restraint: hub uz | 0.29 mm | 0.35 mm | (FE) |
| Tip gap closed by thrust, per motor | 0.046 mm | 0.053 mm | (FE) |
| Landing 10 N on one foot: foot uz, stiffness | 0.31 mm, 32.0 N/mm | 0.37 mm, 27.0 N/mm | (FE) |
| Landing 10 N on one foot: P99.9 von Mises, peak node | 7.9 MPa, 22 MPa | 9.5 MPa, 24 MPa | (FE) |
| Flat landing, 10 N on each foot: foot uz, stiffness per foot | 0.29 mm, 34.0 N/mm | not run | (FE) |
| Flat landing, 10 N on each foot: von Mises at the P99.9 node count round each foot, whole-frame P99.9, peak node | 8.4, 11.8, 21 MPa | not run | (FE) |
| Squeeze stiffness, azimuth -45, 0, 30, 45, 60, 90, 120 deg | 5.1, 6.5, 5.3, 4.8, 4.5, 5.0, 9.9 N/mm | 4.1, 5.5, 4.9, 4.4, 4.0, 4.0, 5.8 N/mm | (FE) |
| Squeeze 10 N: P99.9 max principal over the azimuths | 12.3 to 18.6 MPa | 14.3 to 18.1 MPa | (FE) |
| Squeeze 10 N: single-node peak von Mises over the azimuths | 30 to 51 MPa | 67 to 124 MPa | (FE) |
| Gap closing per N, azimuth -45, 0, 60, 120 | 0.090, 0.087, 0.089, 0.033 mm/N | 0.085, 0.094, 0.100, 0.044 mm/N | (FE) |
| Tip gaps, nominal and worst case | 0.85 mm, 0.307 mm | 0.8 mm, 0.31 mm | (spec) |
| Squeeze that brings a blade tip to the wall, nominal gap, weakest to strongest azimuth | 9.5 N (-45 deg) to 25.4 N (120) | 8.0 N (60) to 18.3 N (120) | (FE) |
| Same, worst-case gap | 3.4 to 9.2 N | 3.1 to 7.1 N | (FE) |
| Latch tab: snap force per tab | 0.44 N | 0.64 N | (FE) |
| Latch tab: P99.9 max principal, across-layer P99.9, peak node | 16.5, 16.0, 30 MPa | 20.1, 19.5, 37 MPa | (FE) |

Modes (Hz, free-free, first five elastic; six rigid-body modes below 0.02 Hz):

| Configuration | 1 | 2 | 3 | 4 | 5 | Tag |
|---|---|---|---|---|---|---|
| Bare frame | 63.3 | 100.5 | 156.9 | 161.8 | 171.2 | (FE) |
| Masses, cell bonded | 74.7 | 96.4 | 122.8 | 131.2 | 132.4 | (FE) |
| Masses, cell free to turn | 48.9 | 84.8 | 121.1 | 131.2 | 132.1 | (FE) |
| v3.3d: bare frame | 58.7 | 97.7 | 134.4 | 143.3 | 144.6 | (FE) |
| v3.3d: masses, cell bonded | 71.0 | 78.6 | 105.7 | 113.4 | 119.7 | (FE) |
| v3.3d: masses, cell free to turn | 45.9 | 73.5 | 104.8 | 111.2 | 119.6 | (FE) |

Mode 1: the four pods move up and down in alternating sign. Mode 2 with the masses: the four pods in phase against the
cell. Eighth elastic mode, cell bonded: 160.7 Hz (v3.3d 158.9 Hz) (FE).

## 4. Derived limits

Inputs: all-up mass 110.17 g (v3.3d 109.4 g), the tip gaps above, and an elastic limit of 25 MPa, the low end of the
25 to 40 MPa across-layer strength of printed PLA (est). Methods (also in `sim/fe/results.json`, `derived_limits`):

1. Squeeze strike force: tip gap / gap closing per N, at each azimuth of case 3.
2. Wall-contact speed: the aircraft as a rigid mass m on the guard as a linear spring of the squeeze stiffness k.
   Energy gives a peak guard force F = v sqrt(k m), so the blade reaches the wall at v = F_strike / sqrt(k m); the
   lowest speed over the azimuths is quoted (azimuth 0 in both versions). Rigid wall, no rebound loss, no damping.
3. Flat-landing speed: rigid floor, the four feet as four equal linear springs that take the whole kinetic energy, so
   each foot sees F = v sqrt(k m / 4), k the stiffness of one foot; the limit is the speed at which the stress, scaled
   with F, reaches 25 MPa. The v3.3d figure used case 2 (one foot) for k and for the P99.9. v3.4 adds case 2b, all four
   feet at once, with the stress taken at the same node count round each foot (366 nodes, 0.1 percent of the mesh).
   The plain whole-frame P99.9 of case 2b shares that count between four hot spots, so it reaches nearer the
   single-node peaks; it is given to show how far the answer depends on the stress measure. Drop height v^2 / (2 g).

| Limit | v3.4 | v3.3d | Tag |
|---|---|---|---|
| Wall contact that puts a blade into the wall, worst-case to nominal gap | 0.13 to 0.36 m/s | 0.13 to 0.35 m/s | (est) |
| Flat landing the four PLA feet take elastically | about 1 m/s: 0.97 m/s on case 2b, 1.07 m/s by the one-foot method; 0.70 m/s on the whole-frame P99.9 | about 1 m/s (0.97 m/s, one-foot method) | (est) |
| Same as a drop height | 48 mm on case 2b, 58 mm by the one-foot method, 25 mm on the whole-frame P99.9 | 48 mm | (est) |
| Stress at the 1.42 to 1.47 m/s range-loss touchdown from 1.0 m (flight simulation), linear | 37 to 38 MPa on case 2b, 33 to 35 MPa by the one-foot method, 51 to 53 MPa on the whole-frame P99.9 | 37 to 38 MPa | (est) |

Case 2b against case 2: loaded together, each foot moves 0.29 mm per 10 N instead of 0.31 mm, and the stress at the
same node count round foot 1 rises from 7.9 to 8.4 MPa (FE). The four load paths therefore interact only a little,
and the jump of the whole-frame P99.9 to 11.8 MPa comes mostly from the percentile being shared by four feet.

## 5. What it means for the build

1. Thrust. At 4.2 N the guard rim deflects 0.83 mm and the hubs 0.42 mm (FE); P99.9 stress is 3.9 MPa against a PLA
   tensile strength of about 50 MPa along layers (est). Thrust does not govern. The tip gap closes 0.046 mm per motor
   (FE), less than the 0.053 mm thrust term the worst-case tip stack still carries (the v3.3d value in `params.json`),
   so the 0.307 mm worst-case gap is about 0.007 mm on the safe side.
2. Landing. 10 N on one foot gives 0.31 mm at the foot and 7.9 MPa P99.9 (FE); the hot region is the centre plate
   beside the foot-1 arm, and the peak node, 22 MPa, the corner at the root of the +x +y latch arm. Across-layer
   strength is lower than the along-layer value (est), so this is the first place to check. With all four feet loaded
   the stress rises most at the cell end stops, which join the two guards on each side: 17.8 MPa at their highest node
   against 10.8 MPa with one foot (FE).
3. Flat landing against the flight simulation. The four PLA feet take a flat landing elastically up to about 1 m/s
   (0.97 m/s with all four feet loaded, 1.07 m/s by the v3.3d one-foot method, est), a drop of about 5 cm; on the
   whole-frame percentile the figure is 0.7 m/s. A range-loss landing from the 1.0 m ceiling meets the floor at 1.42 to
   1.47 m/s in the flight simulation, above every reading: the linear stress is 33 to 53 MPa against the 25 MPa limit
   and the 25 to 40 MPa across-layer strength (est). v3.4 does not change the finding: such a landing may crack the
   frame where the landing stress is highest, the centre plate beside the foot arms and the latch-arm roots.
4. Squeeze. The guard wall is the most compliant path, 4.5 to 9.9 N/mm by azimuth (FE); guard 1 is stiffest at
   azimuth 120, the swept point nearest the +y end stop's junction with it (9.9 against 5.8 N/mm in v3.3d). A blade tip
   meets the wall at 9.5 to 25.4 N for the 0.85 mm gap and 3.4 to 9.2 N for the 0.307 mm gap, weakest at azimuth -45
   with 60 close behind (FE). A wall contact faster than about 0.13 m/s (worst-case gap) to 0.36 m/s (nominal) puts a
   blade into the wall (est, section 4). At 10 N the guard P99.9 max principal is 12 to 19 MPa (FE) against an
   across-layer strength of 25 to 40 MPa (est), with no allowance for the anisotropy knock-down.
5. Weakest point. The v3.3d peak at the arm-1 root, 101 MPa von Mises at a 10 N squeeze at azimuth 0 (single node,
   the same on both meshes), is gone: with the r 1.0 root fillets and the 1.2 mm spoke foot the highest root value at
   azimuth 0 is 30 MPa, on the pod top at the keel root, (35.6, 35.2, 1.6) mm, and 44 to 49 MPa at azimuths 30 to 60
   (FE). Over the sweep the single-node peaks are now 30 to 51 MPa von Mises (v3.3d 67 to 124 MPa), spread over the
   pod roots, the keel foot near the guard (azimuth -45), the junction of the +y end stop with guard 1 (azimuths 90
   and 120) and the corners of the guard diamonds, where the highest max principal value at azimuth 0 sits (50 MPa)
   (FE). They move and change with the mesh (the azimuth-0 root value is 26 MPa on the coarse mesh, at another node),
   so they are corner values, not converged stresses, and none is used as a limit. In thrust the peak node is on the
   -y end stop where it meets a guard wall, 7.5 MPa (FE).
6. Modes against rotor speed. First elastic mode 74.7 Hz with the cell bonded and 48.9 Hz free to turn (FE), against
   a hover rotation frequency of about 430 to 470 Hz (est). Blade pass is 860 to 940 Hz for two blades and 1290 to
   1410 Hz for three (est; blade count is not set in this model). The eight computed modes with the masses (up to
   160.7 Hz with the cell bonded, FE) lie 2.7 times or more below rotation. Modes from 161 to 470 Hz were not computed, so resonance at hover is not
   excluded. Spin-up passes 75 to 161 Hz (4500 to 9600 rpm, est), the range of modes 1 to 8. The cell coupling moves
   mode 1 by 26 Hz (FE); the foam pads, not modelled, make the coupling softer, which moves mode 1 toward the
   free-to-turn value. This is a value to fix before a gyro notch filter is chosen.
7. Latch tab. 0.44 N per tab at 0.45 mm push; P99.9 max principal 16.5 MPa and 16.0 MPa across layers, peak node
   30 MPa at a latch-window corner (FE). That is about a third of the along-layer strength (est), down from 20 MPa in
   v3.3d now that the slits run to 24.0 mm.

## 6. Mesh sensitivity

Coarse against main: displacement, stiffness and frequencies change by 0.4 to 4.7 percent, P99.9 stresses by 0.3 to
5.6 percent (FE). Single-node peaks change by up to 26 percent (landing peak von Mises 22.2 against 16.5 MPa) (FE) and
are not used as limits. Tab snap force 0.442 against 0.452 N (FE). The pair (220415 against 366420 nodes) is closer in
size than the v3.3d pair (211542 against 372558), because the main mesh had to stay inside the solver limit.

## 7. Earlier run

The earlier summary of 2026-11-18 (standoff tops rigid) gave first modes 81.6 to 117.8 Hz, foot 0.119 mm per 10 N,
guard 4.49 N/mm and gap closing 0.192 mm/N (FE). The differences come from the restraint, the load spread and the gap
measure (hub tilt removed halves the gap closing), and on v3.4 also from the stiffer geometry: the earlier method on
v3.4 gives first modes 85.7 to 129.3 Hz, foot 0.103 mm, guard 5.14 N/mm and 0.167 mm/N (FE). Table:
`sim/fe/README.md`, section 7.

## 8. Limits

1. Isotropic PLA with assumed E and Poisson ratio (est); no layer model, creep, humidity or heat.
2. Static and linear; the 10 N loads are static equivalents, not an impact, and the speed limits assume a rigid wall
   or floor with no rebound loss (est).
3. Cell, motors and board are lumped masses; the real cell coupling lies between the two variants or below, because
   the 1 mm foam pads under the cell are not modelled (est).
4. The landing cases react all the inertia at the saddles; the motors' own inertia, outboard of the feet, is not
   applied (est).
5. Modes only up to the eighth, no forced response; strength figures are general PLA values, not measured (est).
6. The main mesh is set by the solver limit, not by a convergence study (section 1).
7. No test has been done.
