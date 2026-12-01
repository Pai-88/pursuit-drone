# Unbalance response and fatigue, r5 frame, 76 flight-set modes

Prediction only. Nothing printed, flown, tapped or measured. Date 1 December 2026. Tags: (FE), (calc), (spec), (est), (lit).
Run: `FQ_VARIANT=r5` with `fat_stress_r5.py` (nodal stress of the saved modes), `fatigue_r5.py`, `FAT_OUTER=7.25` and `7.60
fatigue_r5.py`, `fat_static_r5.py 2` (truncation), `fat_vtu_r5.py`, `fat_fig_r5.py`. Outputs in `work_fat_r5/`. The modal
FE was not rerun; `modal_full_L3.frd` holds displacements only, so the stress was recovered from them.

## 1. Verdict

**Inconclusive until the tap test. The kill rule is not met.** G 16 at damping 0.008 is over the 2e6-cycle design allowance at
every E from 2160 to 3500 MPa: utilisation 1.36 to 3.71 for one rotor (hub nodes clear of the model's rigid motor edge),
3.03 to 7.85 with all nodes, 3.31 to 8.71 and 7.07 to 19.0 with four rotors in phase. The rule asks under 1. The decision does not turn on which count is used.

| Question | Answer |
|---|---|
| Where | Hub-rim spoke root of hub 2 (R 1.5 fillet), rotor 2 driving: mode 34 (527.3 Hz) carries 71 % of the stress, then 35 and 33 |
| What it needs to pass 2e6 at zeta 0.008, worst E | Balance G 4.3 (one rotor, clear nodes), G 2.0 (all nodes), G 1.8 (four in phase, clear). At zeta 0.02: G 8.4, 4.0, 4.4 |
| At 1000 flights of 18.1 min (6.7e8 cycles, curve extrapolated) | G 1.5 to 2.9 (one rotor, clear, zeta 0.008 to 0.02) |
| Only cell that clears the 2e6 allowance across E for one rotor, clear nodes | G 6.3 at zeta 0.02: 0.29 to 0.75. At 1000 flights it is 0.84 to 2.17, so it does not |
| Static strength | Peak single-rotor amplitude at G 16, zeta 0.008 is 0.30 to 0.78 of the low strength (all nodes), 0.14 to 0.37 (clear): not a first-cycle failure for one rotor. Four in phase on all nodes pass it (0.71 to 1.90) |

Not a predicted failure either: the amplitude scales one for one with an unbalance nobody has measured, and inversely with a damping
nobody has measured (an rpm that sits 5 to 10 % off a hub mode is several times lower). The design curve is for other PLA. The tap test gives the mode
frequencies and the damping; the as-bought prop's G decides the rest.

## 2. Inputs

| Input | Value | Tag, source |
|---|---|---|
| Modes | 76, flight set, L3 (372,447 nodes), E 3000 MPa, nu 0.35; top 1553.6 Hz | (FE) `modal_full_L3` |
| 1P band | 511 to 616 Hz (30,700 to 36,900 rpm); CFD hover 615.7 Hz | (calc) `RESULTS_r5.md` addendum |
| E sweep | 2160, 2400, 2680, 3000, 3250, 3500 MPa; 2680 XY and 2160 Z are Bambu's, 3500 an upper bound | (spec) as `drop_fatigue.md` section 2; (est) |
| E method | response at f, E is that of 3000 MPa at f / sqrt(E / 3000) (stress and w^2 scale with E, masses do not). One axis, exact for an isotropic scale of E | (calc) |
| Damping | 0.008, 0.012, 0.02; not measured on this frame | (est) task range. A PLA beam study reports up to 0.0163 (search extract, not opened) |
| Unbalance | F = m G w at the blade plane (10.0 mm above the seat), rotating, with its moment; m 1.8 g; G 6.3, 16, 40 mm/s: F 0.039, 0.10, 0.25 N at 560 Hz | (est) `fatigue.py`; G 6.3 typical for UAV propellers (lit, Tyto, opened); 16 and 40 brackets (est) |
| Fatigue curve | max stress 0.1 UTS at 2e6 cycles, k 5.5, PS over 90 % | (lit) Ezeh and Susmel 2019, opened: eqs 5 and 6, flat-printed, R -1 to 0.3, 10 Hz, run-outs stopped at 2e6 |
| UTS, low | 39 MPa along, 20 MPa across and interface shear (the curve on them is the project's own use) | (est) |
| Mean stress | Goodman on hover stress of `flight_L3` step 1 | `fatigue.py` (Ezeh rule gives a higher number when the mean is large, so this is not the harshest) |
| Allowance at 2e6 cycles | 3.9 MPa along, 2.0 MPa across and shear | (calc) |
| Cycles | 616 Hz gives 2e6 in 54 min, 3 flights | (calc) |

## 3. Model checks

| Check | Result |
|---|---|
| Aircraft mass from the six rigid modes (mass normalised) | 128.16 g (FE): the loads, masses and modal scale agree |
| Stress recovery against CalculiX on hover step 1 | top-2000 nodes median 0.15 %; hub spoke roots within 0.12 MPa of a 2.3 MPa peak. Up to 7 MPa at 0.1 mm slivers of the lip and cap seat: print digits; nodes of elements with quality under 0.1 (8 % of corner nodes, 4,949 of 60,255: 4,889 on the lip and cap seat, 14 at hub roots, 25 at duct-wall roots) are left out |
| Against `fatigue.py` (harmonic, cycle_states) | 3e-7 and 0.2 % (12 planes, closed form in place of 24 phases). It is imported with its two frame B modules stubbed: frame B's own loader stops on a params mismatch |
| Modal truncation | a CalculiX inertia-relief static run of unit x and y at rotor 2's blade plane matches the 76-mode sum: hub root 9.42 against 9.43 MPa and 9.33 against 9.28; residual under 0.03 MPa per N. Not a limit |
| Blade-plane motion at G 16, E 3000 | 0.108 mm (zeta 0.008), 0.055 mm (0.02) against a 0.85 mm gap |

## 4. Envelope (worst E, worst speed in the band)

Utilisation of the 2e6 allowance on the 0.1 mm3 hot spot, low strength, Goodman. Range = lowest to highest E.

Hub nodes clear of the rigid motor base edge (r over 7.25 mm, z under 3 mm): the count to use.

| G | zeta | One rotor, E range (E 3000) | At the CFD hover 1P, 615.7 Hz | Four rotors in phase | Share of the band over 1 |
|---|---|---|---|---|---|
| 6.3 | 0.008 | 0.54 to 1.46 (1.36) | 0.09 to 1.15 | 1.30 to 3.43 | 0.00 to 0.25 |
| 6.3 | 0.012 | 0.40 to 1.08 (1.00) | 0.09 to 0.85 | 0.91 to 2.36 | 0.00 to 0.06 |
| 6.3 | 0.02 | 0.29 to 0.75 (0.70) | 0.08 to 0.59 | 0.62 to 1.44 | 0.00 |
| 16 | 0.008 | 1.36 to 3.71 (3.44) | 0.23 to 2.93 | 3.31 to 8.71 | 0.13 to 1.00 |
| 16 | 0.012 | 1.02 to 2.74 (2.53) | 0.22 to 2.16 | 2.31 to 6.00 | 0.02 to 0.98 |
| 16 | 0.02 | 0.74 to 1.91 (1.77) | 0.21 to 1.50 | 1.59 to 3.66 | 0.00 to 0.83 |
| 40 | 0.008 | 3.41 to 9.28 (8.61) | 0.58 to 7.32 | 8.26 to 21.8 | 0.48 to 1.00 |
| 40 | 0.012 | 2.55 to 6.84 (6.33) | 0.56 to 5.40 | 5.78 to 15.0 | 0.47 to 1.00 |
| 40 | 0.02 | 1.86 to 4.79 (4.43) | 0.52 to 3.76 | 3.97 to 9.15 | 0.44 to 1.00 |

All nodes, G 16: zeta 0.008 3.03 to 7.85, zeta 0.012 2.38 to 5.77, zeta 0.02 1.73 to 4.03 (one rotor). The edge of the rigid motor
base (r 6.75, hub top) is a corner of the model: across-layer 14.6 MPa there; the real base lifts off and is held by three screws.
Clear of it across is 3.6 MPa. With r over 7.6: 1.26 to 2.93 (one rotor, G 16, 0.008). All counts fail.

E 3000, G 16, zeta 0.008, one rotor, by region (MPa amplitude with Goodman, utilisation), nodes clear:

| Region | Along | Across | Shear |
|---|---|---|---|
| Spoke root at the hub | 13.4, 3.44 (527 Hz) | 3.6, 1.80 | 5.3, 2.67 |
| Spokes | 5.3, 1.37 (568 Hz) | 2.1, 1.06 | 2.6, 1.29 |
| Duct-wall spoke root (sharp) | 3.2, 0.82 | 3.0, 1.49 (604 Hz) | 1.0, 0.49 |
| Tray boss | 4.8, 1.22 | 2.7, 1.34 | 1.6, 0.82 |
| Cap seat, duct wall, lip, body | under 0.6 | under 0.91 | under 0.5 |

The duct-wall roots read 10 to 25 % low across on L3 in flight loads (`RESULTS_r5.md` 4): about 1.9 there. Speeds over the band
(616 to 1067 Hz, the 3x burst) at E 3000, G 16, zeta 0.008: the maximum is its 616 Hz end, 1.56 (one rotor, clear): falling above it.

## 5. Why it stays open

1. Unbalance: G of the Gemfan 2015 on this motor is unknown, 1.8 g is an estimate and F is linear in both. G 16 and 40 are brackets.
2. Damping: 0.008 to 0.02 is a range, not a measurement. It moves the answer 2 times. The tray, foam and screws add to it.
3. Frequency: modes carry about 2 % and E sets 15 %. The band is 18 % wide; ten modes sit in it. Whether a build dwells on mode 34 or 8 % off is the whole answer: hover 1P utilisation runs 0.23 to 2.93 over E.
4. Allowance: flat-printed specimens at 10 Hz, run-outs stopped at 2e6; nothing past it (6.7e8 cycles for 1000 flights), no 500 Hz self-heating, across-layer and shear not tested. Under 500 cycles the curve is not valid, so no life is quoted at the high cells.
5. Model: rigid motor base and payload, isotropic PLA, linear, room temperature. A warm motor seat lowers the strength (`drop_fatigue.md`); the peak is beside it. Global L3, hub-2 hot spot 11 % low against submodels in static flight load.
6. Four rotors in phase is a beat peak and a bound. The 2P vertical force, idle and start-up sweeps and the height loop of `fatigue.py` are not in this study.

## 6. Closing checks

Tap test of the printed frame (first modes and decay at the hub, so damping), the prop's unbalance (balancer or thrust-stand accelerometer), then the blackbox
rpm and gyro spectrum of the tethered hover. With zeta measured, the table gives the G to hold: 4.3 at 0.008, 8.4 at 0.02 (one rotor, 2e6). No change of geometry is proposed here.

## 7. Figures (ParaView 6.2.1, corner nodes of mesh L3)

| File in `work_fat_r5/` | Shows |
|---|---|
| `fat_along_hub2w.png`, `fat_along_iso.png` | Along-layer normal amplitude, G 16, zeta 0.008, rotor 2, 527 Hz on the E 3000 axis (569 Hz at E 3500), F 0.103 N. Capped at 14.5 MPa, the clear-node hot spot |
| `fat_across_hub2w.png`, `fat_across_iso.png` | Across-layer amplitude, same; capped at 15.7 MPa, the all-node hot spot: the highest zone is the rigid motor edge |

Mode shapes 34 and 37: `figs_r5/mode_modal_full_34.png`, `_37.png`. Note: loading `figs.py` at 01:05 on 1 December re-drew the pictures in
`figs_r5/` in one process, which that script warns against; all 40 were re-rendered at once one per process from the untouched `work_r5/figs_jobs.json` and
VTU files against the seven copies kept in the design record (`fig_final`), six are byte-identical; `vm_burst_hub2.png` differs in 5 pixels (11 of 255 at most); the other 33 have no copy to compare.

## 8. Sources opened

Ezeh and Susmel 2019, Int. J. Fatigue 126, 319 (accepted manuscript, eprints.whiterose.ac.uk/146276). Tyto Robotics, tytorobotics.com/blogs/articles/drone-propeller-balancing-standards (G 6.3 typical). Bambu data sheet, Grasso 2018: carried from `drop_fatigue.md`, not reopened.
