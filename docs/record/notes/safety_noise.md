# People safety: impact on a person and propeller noise, PURSUIT-1

Calculation and simulation only. Nothing is built or measured, nothing has flown, and no number here is a test result.
Tags: (spec) set, drawn or documented value; (calc) computed here from (spec) values; (est) estimate or assumption;
(sim) flight-simulation result (`sim/deploy_sil`); (FE) frame finite-element result (`docs/record/notes/fe.md`);
(lit) published value, numbered source in section 8.
Code: `sim/people/` (`run_all.m`, MATLAB, about 30 s at 2 threads). Every input with its tag and source:
`sim/people/out/inputs.csv`; results: `cases.csv`, `guard_limits.csv`, `noise_*.csv`, `results.json` in the same folder.
Figures (`docs/record/fig/`, vector PDF and 300 dpi PNG): `safe_impact_cases`, `safe_force_time`, `safe_finger_probe`,
`noise_spectrum`, `noise_distance`, `noise_directivity`. Date 2026-11-22.

## 1. Inputs

| Quantity | Value | Tag | Source |
|---|---|---|---|
| All-up mass | 110.2 g | (spec) | DEPLOY_CORE.md section 3 |
| Follow pitch clamp (companion) | 12 deg | (spec) | `CompanionConfig::max_cmd_angle_deg`; `vision/pursuit/config.py` |
| Betaflight angle limit, output limit | 25 deg, 70 % | (spec) | `docs/deploy/betaflight_matrix1s.txt` |
| Companion throttle cap | 0.85 | (spec) | `CompanionConfig::max_throttle` |
| Height ceiling; largest take-off peak | 1.0 m; 1.114 m | (spec); (sim) | companion.h; sil.md section 4 |
| Follow standoff; walking subject | 3.0 m; 1.2 m/s | (spec); (est) | config.py; sil.md section 1 |
| Failsafe | DROP after 0.5 s of no radio link | (spec) | betaflight_matrix1s.txt |
| Translational drag, linear | 0.08 N per m/s (0.05 to 0.15) | (est) | SIL plant, sil.md section 1 |
| Drag area, frontal; planform in a fall | 5e-3 m2 (3e-3 to 8e-3); 8e-3 m2 | (est) | rings 3.4e-3 m2 at Cd 1 (AERO_STUDY section 5) plus core, cell and canopy |
| ANGLE response; command slew; thrust lag | 20 rad/s, damping 0.8; 110 deg/s; 40 ms | (est); (spec); (est) | sil.md; config.py |
| Thrust per motor, curves a and b | 107 u^2 g; 93 u + 14 u^2 g | (est); (spec) | `sim/deploy_sil/deploy_sil.py` |
| Trim error that drifts the aircraft without flow | 1 deg (2 deg upper) | (est) | accelerometer trim |
| Guard squeeze stiffness | 6.5 N/mm at azimuth 0 (4.5 to 9.9 over azimuth; 4.49 in the 2026-11-18 run) | (FE) | fe.md sections 3 and 7 |
| Guard stress at a 10 N squeeze, P99.9 max principal | 12.3 to 18.6 MPa | (FE) | fe.md section 3 |
| Across-layer strength of printed PLA | 25 to 40 MPa | (est) | fe.md section 4 |
| Guard strength (crack force) | 13.4 to 32.5 N | (calc) | 10 N x strength / stress |
| Tip gap, nominal and worst case; closing per N | 0.85, 0.307 mm; 0.033 to 0.090 mm/N | (spec); (FE) | checks.json; fe.md |
| Squeeze that puts a blade on the wall | 9.5 to 25.4 N (nominal gap), 3.4 to 9.2 N (worst case) | (FE) | fe.md section 3 |
| One foot: stiffness, stress at 10 N | 32.0 N/mm, 7.9 MPa P99.9 | (FE) | fe.md section 3 |
| Foot end | flat, 4.0 mm diameter, 5 mm proud of the plate | (spec) | params.json `foot_d`, frame.py `foot()` |
| Contact patch on the guard | 5.5 mm2 (FE patch) to 40 mm2 | (FE); (est) | fe.md section 2 |
| Guard section | throat 52.5 mm, lip radius 2.5 mm, OD 59.1 mm, wall 0.84 mm, blade plane 11.6 mm above the bed, lip top 15.1 mm | (spec) | params.json, `sim/duct_cfd/guard_profiles.py`, checks.json |
| Diamond openings | 18, 5.2 mm across the corners (3.68 mm side), between 2.4 and 7.6 mm above the bed | (spec) | params.json `lipduct_dia_*`, frame.py |
| Spokes; keel | 3, 1.2 mm wide, 4 mm tall; 1.2 mm wide, 7 mm tall | (spec) | params.json `fin_*`, frame.py |
| Prop | Gemfan 2015, 2 blades, 50.8 mm, 0.5 g | (spec) | DEPLOY_CORE.md section 2 |
| Rotating bell | 1.2 g at 5.5 mm radius of gyration | (est) | |
| Hover point per rotor | 27.55 g: 27,672 rpm (25,100 to 33,400), 1.32e-3 N m, 3.83 W shaft | (calc) | blade-element model, `sim/duct_cfd/bemt_gf2015.json`, power law between its 24.25 g and 50 g points |
| Body regions | spring constant, effective mass, pain-onset force (quasi-static): forehead 150 N/mm, 4.4 kg, 130 N; face 75, 4.4, 65; chest 25, 40, 140; abdomen 10, 40, 110; lower arm 40, 2, 160; hand 75, 0.6, 140; lower leg 60, 75, 130 | (lit) | ISO/TS 15066 Annex A [9] |
| Test finger | 12 mm, 80 mm, jointed, 10 N push (IP2X) | (spec) | IEC 61032 probe B [11] |
| Broadband source | 0.24 m two-blade UAS rotor, 5400 rpm, 2.10 N, 1.905 m, 0, 22.5 and 45 deg below the plane | (lit) | Zawodny et al. 2016, Fig. 11 [15]; read from the figure to about 0.5 dB, `sim/people/data/` |
| Gemfan c/R at 0.75 R; source c/R | 0.255; 0.13 | (est); (lit) | `bemt.py gemfan_2015()`; [15] Fig. 3 |
| Rooms | 50 m3, 85 m2, 0.5 s; 240 m3, 268 m2, 0.8 s | (est) | furnished room; larger room |
| Ear of the followed person | 1.6 m high, aircraft at 1.0 m, 3 m away: 11.3 deg above the rotor plane | (calc) | |
| Background in each speech octave | 30 dB | (est) | quiet room |

## 2. Method

**Contact speeds.** Eight cases (`pp_speeds.m`, `pp_cases.m`), each with a central and an upper speed:
1. Drift: no position hold (vision failsafe without flow, 3 s before the landing) and a 1 to 2 deg trim error; speed
   where linear plus quadratic drag balances the tilt (calc). The SIL has no trim error and drifts 3 to 9 mm/s (sim).
2. Follow: the four SIL walk runs with turns (`s11_follow_*`): closing speed on the person (range smoothed over 0.5 s,
   then differentiated; the logged range moves in steps) and the fastest aircraft speed (sim).
3. Follow fault: the 12 deg clamp held toward the person from rest at the standoff, height held, at the command slew
   and ANGLE response; point mass with linear and quadratic drag; speed after 3 m (calc).
4. The same with the person walking toward the aircraft at 1.2 m/s; relative speed at contact (calc).
5. Range-loss landing: SIL touchdown speeds (sim), from `sim/deploy_sil/out/results.json` and README D-17, D-18.
6. Motors stopped at the ceiling (Betaflight DROP): fall from 1.0 m with planform drag, upper value from the 1.114 m
   take-off peak without drag (calc). A powered descent cannot beat this: zero throttle is a fall, and the firmware's
   fastest commanded descent is the range-loss sink (row 5).
7. Flyaway, level: Betaflight's 25 deg angle limit (the pilot's full stick, or a command past the companion's clamp)
   with the height held; speed after 3 m (calc).
8. Flyaway, climbing: 25 deg at the 70 % output limit, no height hold (thrust curves a and b): speed where the path
   crosses 1.6 m, the face height of a standing adult (calc). The companion's own limits (12 deg, throttle 0.85) climb
   too and are slower (section 3.1).

**Contact model** (`pp_contact.m`, calc). Two linear springs in series driven by the reduced mass of the aircraft and
the body region: the aircraft's spring is the guard ring (FE squeeze stiffness) for horizontal cases and one foot (FE
landing stiffness) for vertical ones; the body's is the ISO/TS 15066 effective spring constant [9]. Undamped, so
F = v sqrt(mu k), pulse length pi sqrt(mu / k), both upper values for that spring pair. The aircraft's spring holds
only to its strength: 10 N times the PLA across-layer strength over the FE stress at 10 N (guard 13.4 to 32.5 N; one
foot and the plate beside it 32 to 51 N). Above that the part cracks; the rigid bound then replaces it by a rigid
part (the motor and frame behind a broken guard): F = v sqrt(mu k_body). The truth lies between the two once the
strength is passed (the crushing absorbs some energy, the frame is not rigid). Forces are given for the forehead,
the stiffest region (the highest force at a given speed); other regions are in `cases.csv` and `guard_limits.csv`.
Pressure: force over 5.5 to 40 mm2 on the guard, over the 12.6 mm2 flat end of a foot. Head acceleration and HIC15
from the rigid-bound pulse on a 4.4 kg head. For the eye, the normalised energy of the projectile studies [5, 6]:
kinetic energy of the relative motion over the projected area of the feature that would meet the eye, a foot
(12.6 mm2) for the vertical cases and the guard rim across an eye (80 mm2, est) for the horizontal ones.

**Thresholds** (lit): FAA operations over people, category 2: no worse injury than a rigid object transferring
11 ft-lb, 14.9 J, and no exposed rotating parts that would lacerate skin; category 3: 25 ft-lb, 33.9 J [1]. 11 ft-lb is
the RCC and AFSCOM inert-debris value, at which an object would most likely not cause worse than AIS 3 in a
one-year-old;
NAVAIR uses 15 ft-lb, 20.3 J, for a 10 % probability of skull fracture [2]. EU class C0: under 250 g and 19 m/s [10]
(45 J at both limits, calc). Lowest dynamic skull fracture force 8,809 N [8, via 2]. Nasal bone: 50 % risk of fracture
at 450 to 850 N [7]. ISO/TS 15066 pain onset (quasi-static): face 65 N, forehead 130 N [9]. HIC15 700 for the 50th
percentile adult dummy (FMVSS 208) [3]. Skin penetration energy density: under 10 % probability at
1.7 J/cm2 (AFSCOM 91-710), 7.23 J/cm2 with light clothing (RCC 321-07) [2, Table 31]. Eye, 50 % risk in normalised
energy: hyphema 11,700, lens damage 17,300, retinal damage 17,979 J/m2 [6]; globe rupture of human eyes 35,519 J/m2
(32,018 to 40,641) [5]. Drone blades on a fetal bovine skin surrogate: minor abrasions above 25 m/s tip speed, minor
lacerations above 60 m/s [4]. In the ASSURE laceration tests a stock guard on a DJI Phantom 3 prevented lacerations
until it failed at an equivalent impact speed of 3.5 ft/s; then the cuts matched the unguarded case [2, section 4.10.4].

**Finger probe** (`pp_finger.m`, `pp_guard_section.m`): the guard section is ported line for line from
`guard_profiles.section("lip", 0.85, rl=2.5, throat_above=1.0)` with the frame's parameters, so the drawing and the
checks use the CAD numbers. The 12 mm test finger is brought from above, below and the side; openings are scored
against ISO 13857:2019 Table 4 (reaching through regular openings, age 14 and over) [12].

**Noise** (`pp_gutin.m`, `pp_broadband.m`, `pp_noise.m`): (1) tones: Gutin's steady-loading formula [13],
p_m = m B W / (2 sqrt 2 pi c r) |-T cos(theta) + Q c / (W Re^2)| J_mB(m B W Re sin(theta) / c), Re = 0.8 R, the
blade-element thrust and torque at 27.55 g per rotor, 20 harmonics, and the same for all 24 blade-element cases for
the band. (2) Broadband: the NASA broadband spectra of a 0.24 m two-blade rotor at tip Mach 0.198 [15] scaled to this
rotor (tip Mach 0.215) with the trailing-edge scaling of Brooks, Pope and Marcolini [17]: intensity proportional to
displacement thickness x span x M^5 (-6.7 dB at equal distance: thickness ratio 0.66 at Reynolds 23,700 against
52,100, span 0.21, M^5 1.54) and frequency to U / displacement thickness (x 1.66, so the estimate starts near 1 kHz).
Directivity per band a + (1 - a) sin^2(elevation), fitted to the measured 0 and 45 deg levels; it predicts the
measured 22.5 deg level within 0.1 dB. (3) Four rotors added in power. (4) A-weighting (IEC 61672-1 [14]), 1/3-octave
bands, sound power by integrating over the sphere, free field by spherical spreading, rooms by the diffuse-field
formula L = LW + 10 lg(Q / (4 pi r^2) + 4 / R) with Sabine's room constant. (5) Speech interference level by the
octave method of ISO 9921-1 [21] (mean of the 500 Hz to 4 kHz octaves), and by its LA - 8 dB shortcut. Band: low =
quietest blade-element case and broadband -6 dB; high = loudest case, harmonics 2 to 10 raised to 10 dB under the
BPF (strut and duct interaction, [16]) and broadband +6 dB.

Check of the Gutin code against the NASA rotor [15] at 5400 rpm, 2.10 N, torque from a figure of merit of 0.5 (est),
blade-passing tone at 1.905 m:

| Elevation | +45 deg | +22.5 | 0 | -22.5 | -45 |
|---|---|---|---|---|---|
| Gutin (calc) | 32.4 dB | 43.0 | 48.3 | 49.7 | 46.8 |
| Measured (lit) [15, Fig. 14] | 41.3 dB | 46.6 | 49.4 | 50.1 | 47.6 |

In and below the rotor plane Gutin is within 1.1 dB. Above the plane it is low by 3.6 and 8.9 dB: there the thrust and
torque terms cancel, and the thickness noise and unsteady loading it leaves out fill in. At the 11 deg of the
followed person's ear it reads about 2 dB low (interpolated), inside the band of section 3.5.

## 3. Results

### 3.1 Contact speeds

| Case | Central | Upper | Tag |
|---|---|---|---|
| Drift, 1 and 2 deg trim error, no flow | 0.23 m/s | 0.46 m/s | (calc) |
| Follow: closing on the person when they stop; fastest aircraft speed in any follow run | 0.94 m/s | 1.89 m/s | (sim) |
| Follow fault, 12 deg, from rest, after 3 m (2.3 s) | 2.18 m/s | 2.63 m/s (low drag) | (calc) |
| Same, person walking toward it at 1.2 m/s, relative (contact after 1.4 s) | 2.91 m/s | 3.16 m/s | (calc) |
| Range-loss landing from 1.0 m | 1.42, 1.47 m/s (curves a, b) | 2.27, 2.44 m/s (hover seed 0.10 low) | (sim) |
| Motors stopped at 1.0 m (0.45 s fall) | 4.33 m/s | 4.67 m/s (from 1.114 m) | (calc) |
| Flyaway at 25 deg, height held, after 3 m (1.5 s) | 3.75 m/s | 4.27 m/s | (calc) |
| Flyaway at full output, 25 deg, crossing 1.6 m | 3.20 m/s (T/W 1.90, 0.44 s, 0.24 m out) | 4.07 m/s (T/W 2.61, 0.33 s, 0.12 m out) | (calc) |

Highest level speed under the 12 deg clamp (height held): 2.6 m/s (1.5 to 4.0 m/s over the drag range; 1.5, 2.9 and
4.6 m/s with the SIL's linear drag alone) (calc). Under Betaflight's 25 deg: 5.3 m/s (calc). In the SIL follow the
aircraft never closes inside 2.06 m (as built) or 2.88 m (without re-verification) (sim). The companion's own climbing
limit (12 deg, throttle 0.85, T/W 1.38 to 2.19) crosses 1.6 m at 2.1 to 3.5 m/s, 0.12 to 0.36 m out; at full output
the aircraft meets a 2.5 m ceiling at 5.1 to 6.4 m/s (calc). Link-loss landings touch down at 0.45 to 0.58 m/s, worst
1.19 m/s in the sweep (sim).

### 3.2 Impact on a person (`safe_impact_cases`, `safe_force_time`)

Forehead; "in series" = guard ring (or one foot) and head as two springs, central speed at the nominal guard
stiffness, in brackets over the guard's stiffness range and up to the upper speed; "rigid" = after the guard or plate
has cracked, central to upper speed. All (calc).

| Case | Energy, J | Momentum, kg m/s | In series, N | Rigid, N | Face rigid, N | Guard |
|---|---|---|---|---|---|---|
| Drift | 0.003 to 0.012 | 0.03 to 0.05 | 6.0 (5.1 to 14.7) | 30 to 59 | 42 | holds |
| Follow | 0.049 to 0.20 | 0.10 to 0.21 | 24 (20 to 60) | 120 to 240 | 170 | may crack |
| Follow fault, 12 deg | 0.26 to 0.38 | 0.24 to 0.29 | 56 (47 to 83) | 277 to 334 | 236 | cracks |
| Same, person walking | 0.47 to 0.55 | 0.32 to 0.35 | 75 (63 to 100) | 370 to 401 | 283 | cracks |
| Range-loss landing (foot) | 0.12 to 0.33 | 0.16 to 0.27 | 78 to 130 | 186 to 310 | 219 | plate cracks |
| Motors stopped at 1 m (foot) | 1.03 to 1.20 | 0.48 to 0.52 | 231 to 249 | 550 to 594 | 420 | plate cracks |
| Flyaway, 25 deg level | 0.78 to 1.00 | 0.41 to 0.47 | 97 (81 to 135) | 476 to 542 | 383 | cracks |
| Flyaway, full output at the head | 0.57 to 0.91 | 0.35 to 0.45 | 83 (69 to 129) | 407 to 517 | 365 | cracks |

Pulse length: 13 ms through the guard, 6.3 ms through a foot, 2.7 ms rigid (calc). Pressure in series: guard 1.1 to
18 MPa on the 5.5 mm2 patch, 0.15 to 2.4 MPa on 40 mm2; foot 6.2 to 18 MPa (calc). No cited skin threshold for a
blunt edge of this size was found; energy density is the published screen: at a foot, 0.9 to 2.5 J/cm2 in the
range-loss landing and 8.0 to 9.3 J/cm2 in the 1 m drop, against 1.7 and 7.23 J/cm2 [2] (calc). Head: HIC15 at most
0.8 and acceleration at most 14 g, rigid bound, 1 m drop (calc), against 700. Eye, normalised energy (calc): follow
600 to 2,400 J/m2; 12 deg fault 3,200 to 6,700; flyaway 6,900 to 12,200; range-loss landing on a foot 9,200 to
25,500; 1 m drop on a foot 80,000 to 93,000; against 11,700 (hyphema) and 35,519 J/m2 (globe rupture).

Guard limits by body region (`guard_limits.csv`, calc): the guard reaches its strength at 0.52 to 1.26 m/s against the
forehead, 0.65 to 1.56 against the abdomen, 0.57 to 1.38 against a hand; it stores 0.014 to 0.13 J before it cracks.
It pushes the blade onto its own wall at 0.13 to 0.98 m/s (forehead, worst-case to nominal gap). One foot cracks the
plate at 0.59 to 0.95 m/s onto a head, 0.66 to 1.06 m/s onto a lower leg.

### 3.3 Blade (`pp_blade.m`, calc)

| Condition | Thrust per motor | rpm | Tip speed | Rotor energy |
|---|---|---|---|---|
| Hover, 110.2 g | 27.6 g | 27,700 | 74 m/s | 0.60 J (prop 0.45, bell 0.15) |
| Companion throttle cap, curves a, b | 37.9, 60.3 g | 32,000, 40,100 | 85, 107 m/s | 0.81, 1.27 J |
| Betaflight output limit, curves a, b | 52.4, 72.0 g | 37,400, 43,600 | 100, 116 m/s | 1.11, 1.50 J |

The hover tip speed is 1.23 times the 60 m/s at which drone blades lacerated the skin surrogate [4]. The prop energy is
the uniform-rod upper bound of [2] (Eq. 6); the motor keeps driving the blade through a contact.

### 3.4 Test finger on the guard section (`safe_finger_probe`)

| Approach | Geometry (spec, calc) | ISO 13857 reach distance needed / present | Finger reaches the blade |
|---|---|---|---|
| From above | throat 52.5 mm (57.5 mm at the lip top) against a 12 mm finger; blade plane 3.5 mm under the lip top, swept envelope 2.0 mm | 850 mm / 3.5 mm | yes |
| From below | largest clear circle between pod, wall and spokes 18.3 mm; envelope 10.1 mm above the underside, 3.1 mm above the keel, 6.1 mm above the spokes | 120 mm / 10.1 mm | yes |
| From the side | wall 0.84 mm and gap 0.85 mm: 1.69 mm from the blade tip | | no; but the 10 N probe force closes the gap 0.33 to 0.90 mm (FE), so the blade meets the inside of the wall at the weakest azimuth (9.5 N) at the nominal gap, from 3.4 N at the worst-case gap |
| Through a diamond | 3.68 mm square opening; the finger tip (R4) sinks 0.45 mm into the 0.84 mm wall | 2 mm / 3.0 mm | no |
| 2.5 mm rod (probe C) through a diamond | tilts up to 45 deg in the square opening; its upper surface enters the blade envelope at r 23.4 mm, inside the 25.4 mm tip; any rod up to 3.65 mm that passes the opening can do the same | | yes |

### 3.5 Noise (`noise_spectrum`, `noise_distance`, `noise_directivity`)

One rotor at 1 m in its plane: blade-passing tone at 922 Hz, 54.4 dB (53.3 to 58.8 over the blade-element cases);
second harmonic 32 dB (calc). Four rotors, A-weighted, free field (calc):

| Direction | 1 m | 3 m | 5 m |
|---|---|---|---|
| Toward the ear of the followed person (11 deg above the plane) | 59.4 (58.1 to 66.6) | 49.9 (48.5 to 57.1) | 45.4 (44.1 to 52.6) |
| In the rotor plane | 60.6 | 51.1 | 46.6 |
| 45 deg below the plane (65.1 dB unweighted) | 61.9 (58.4 to 68.3) | 52.4 | 47.9 |
| Straight below or above (the highest) | 62.6 (56.6 to 68.6) | 53.0 | 48.6 |
| Room 50 m3, 0.5 s (direct toward the ear plus diffuse) | 66.0 | 65.1 | 65.0 |
| Room 240 m3, 0.8 s | 62.8 | 60.6 | 60.3 |

dB(A). Sound power: 74.6 dB, 71.9 dB(A) (69.0 to 78.5), tones 68.9 and broadband 68.8 dB(A) (calc). Near the plane the
tone dominates (60.5 against 45.9 dB(A) at 1 m); 45 deg below, broadband (59.7 against 58.0); on the axis broadband
only, Gutin's steady loading being zero there. Speech interference level (ISO 9921-1, octave method): 42.9 dB at 1 m,
36.8 dB at 3 m (free field), 48.9 dB at 3 m in the small room, 45.6 dB in the larger; the LA - 8 shortcut gives 51.4,
41.9, 57.1 and 52.6 dB, higher because one tone fills one octave (calc).

Comparison: WHO indoor guideline for dwellings 35 dB LAeq,16h (speech and moderate annoyance) [20]; speech at 1 m,
normal 60 and raised 66 dB(A) [21]; satisfactory speech needs the speech level at the listener 10 dB over the SIL
[21]. Similar small drones: DJI Tello (80 g) hovering, LAFmax 46.1 dB(A) at about 13.3 m [22], 68.6 dB(A) at 1 m by
spherical spreading (an upper figure: a maximum, over reflecting ground); DJI Mini 4 Pro (249 g) C0 version, sound power
74 dB(A) in the EASA register, 63.0 dB(A) at 1 m free field; its C1 version, 81 dB(A) guaranteed [23] (lit, calc).

Duct (lit): a 10 in ducted rotor showed little change of the blade-passing tone and more broadband when the duct lip
radius was too small (Martin and Boxwell 2005, via [18]); a 30 cm duct in a wind tunnel lowered the tone at equal
thrust, most at 10 m/s of flow [19]; a hover model and test found 6 dB less tone power with a duct one fifth of a
wavelength long and the rotor centred, 12 dB with a longer duct, and about 5 dB more noise with the rotor near the
inlet than centred [18]. This guard's solid throat runs from 4 mm under to 1 mm over the blade, about 7.5 mm with the lip: 0.02 of the
370 mm wavelength of the tone, and the blade sits near the inlet. No tonal reduction is expected and none is applied;
the tight gap and the lip may move the broadband a few dB either way (est). Struts: a rod one chord wide 0.1 R under a
small UAS rotor made BPF harmonics as strong as the tone and raised the tonal level by about 8 dB (10 dB(A)) against
0.2 R; at 0.4 R it matched the isolated rotor [16]. Here the struts are 0.19 chord wide at 0.18 R (keel) to 0.30 R
(spokes), so a few dB of harmonics is likely; that is the high edge of the band (est).

## 4. Findings

1. Energy is not the hazard. The worst case carries 1.2 J (motors stopped at 1 m), 12 times under the FAA's 14.9 J
   and 17 times under NAVAIR's 20.3 J for 10 % skull fracture; HIC15 is under 1 and forces stay under 600 N against
   8,809 N for skull fracture. Blunt head trauma of the kind the UAS energy rules address is not credible at 110 g and
   these speeds. The hazards are local: the blade, the eye and the small stiff features.
2. The guard is an edge guard, not a finger guard. It stops a finger, a hand or a wall coming in the rotor plane, and
   the diamonds pass ISO 13857 for fingertips. From above the 52.5 mm throat leaves the blade 3.5 mm under the lip; from
   below 18 mm openings lead 10 mm up to the blade. ISO 13857 would ask 850 and 120 mm of reach distance. A 12 mm finger
   reaches a blade turning at 74 m/s, above the 60 m/s at which drone blades cut the skin surrogate [4]. As drawn, the
   guard would not satisfy the FAA category-2 condition of no exposed rotating parts that would lacerate skin [1].
3. Palm launch (DEPLOY_CORE.md section 8) puts the hand where the guard is open: the blade is 10 mm above the
   underside, through openings that admit a finger. Drop palm launch and hand catches while the props turn, or fit a
   mesh across the bottom (and the top, if hands come near it), with the endurance cost measured on the stand.
4. The guard holds only below about 0.5 to 1.3 m/s against a head (0.65 to 1.6 m/s against the abdomen); above that
   the PLA ring is estimated to crack (13 to 33 N, 0.014 to 0.13 J) and the blade can then reach the person, as the
   ASSURE guard tests showed [2]. The follow loop's own closing speed (0.94 m/s when the person stops) sits inside that
   band; the fastest follow speed (1.9 m/s) and every fault, flyaway and fall case are above it. A speed that keeps the
   guard whole (about 4 deg of pitch, 1 m/s) is under the 5 deg a walking subject needs (control.md finding 5), so the
   follow cannot be made contact-safe by a pitch limit. The design levers are a guard that stays elastic to about
   0.2 J (for 1.9 m/s), for example a soft outer bumper ring, and keeping the aircraft away: the 3 m standoff and a
   companion rule that backs off whenever the measured range falls under a set minimum.
5. A slow drift is enough to put a blade on its own wall: 0.23 to 0.46 m/s against 0.13 to 0.98 m/s. This repeats
   fe.md's wall-contact finding for a person.
6. Falls and landings hit with a flat 4 mm foot: 78 to 249 N in series, 6 to 18 MPa, above the plate's strength beside
   the foot (as fe.md found) and above the face and forehead pain-onset forces; 8 to 9 J/cm2 at the foot in a 1 m drop,
   over both skin-penetration screens [2]. If a foot met an eye, the normalised energy would pass the 50 % hyphema value
   in a range-loss landing and twice the globe-rupture value in a 1 m drop [5, 6]. The 1.0 m ceiling is the face
   height of a seated adult or a small child (est). Operating rule: never fly above any part of a person or near a
   seated, kneeling or lying person or a child. Design option: round, soft feet (larger area) cut the pressure, the
   energy density and the eye exposure together.
7. Once the guard has cracked, the frame meets a forehead with 120 to 240 N in the follow case, 277 to 401 N in a
   12 deg fault and 410 to 590 N in a flyaway or a 1 m drop; a face, half as stiff, takes 170 to 420 N. These pass the
   ISO/TS 15066 pain onset (65 N face, 130 N forehead) from about 0.7 to 1.0 m/s. The face values stay under the 450 to
   850 N at which half of the nasal bones broke, but the flyaway and drop values pass the lowest fracture onset seen in
   that study, 106 N [7].
8. The firmware limits set the speeds: the 12 deg clamp allows 2.6 m/s level (2.2 m/s by the time it has covered the
   3 m standoff); Betaflight's 25 deg allows 5.3 m/s, and full output climbs from the 1.0 m ceiling to head height in
   0.3 to 0.4 s at 3.2 to 4.1 m/s. A person within about 0.3 m of the aircraft, as in a palm launch, is in that path.
9. Noise: about 60 dB(A) at 1 m (58 to 67 toward the ear, up to 63 straight below), 50 dB(A) at the ear at the 3 m
   standoff (48.5 to 57) and 45 dB(A) at 5 m in free field; sound power 72 dB(A) (69 to 78.5). Indoors the reverberant
   field holds the level near 65 dB(A) through a small furnished room and about 60 dB(A) in a larger one. This sits
   with the published small drones (Mini 4 Pro C0, 74 dB(A) sound power; Tello, about 69 dB(A) at 1 m as an upper
   figure); the estimate's low end leaves out motor noise, which NASA found to matter on small rotors [15].
10. Speech: the octave SIL stays under the 50 dB that normal speech at 1 m needs [21], at 37 dB at the standoff in free
    field and 49 dB in a small room (marginal; the LA - 8 shortcut says 57 dB, which would need a raised voice). While
    flying, the level at the person is 15 dB (free field) to 30 dB (small room) over WHO's 35 dB indoor guideline [20];
    flights are short, so this is a reason to tell the people in the room, not a design change.
11. The lip duct is not a noise treatment: its solid throat is 0.02 of the tone's wavelength, against the fifth of a
    wavelength or more of the ducts that cut the tone by 6 to 12 dB [18]. No reduction is claimed.
12. A rod up to about 3.6 mm (a pencil lead, a cable tie, a toy) passes a diamond and reaches the blade. Minor, worth a
    line in the operating notes.

## 5. What a bench measurement would settle

| Measurement | Settles |
|---|---|
| Sound level meter (A and Z weighting, LAeq over 30 s, 1/3 octaves or a calibrated FFT) during the tethered hover of gate 3: at 1 m and 3 m, in the rotor plane, 45 deg below and toward the operator's head; once in the flying room and once in a large room or outdoors; then props off, motors at hover rpm | The 60 dB(A) at 1 m and 50 dB(A) at 3 m estimates, the share of tones and broadband, the room build-up, motor and ESC noise, and the strut harmonics |
| Rotor speed at hover from the bidirectional DShot telemetry in the blackbox | The 27,700 rpm, the 922 Hz tone and the 74 m/s tip speed |
| Guard coupon C on the thrust stand: a 10 N push with a 12 mm rod at the prop plane while the prop is turned slowly by hand | Whether the 10 N test force puts the blade on the wall |
| Guard coupon pushed (or struck by a pendulum) against a load cell behind a 10 mm rubber pad until it cracks, at three azimuths | The 13 to 33 N strength and so the 0.5 to 1.3 m/s limit |
| Props-off drop of a spare frame with a dummy cell from 0.25, 0.5 and 1.0 m onto a load cell or a firm pad with an accelerometer | The foot force and the crack height of the plate |

## 6. Limits

1. No part of this is measured: the speeds come from point-mass models and the SIL, the stiffness and strength of the
   guard and foot from a linear static FE with an assumed PLA strength, the body from the ISO/TS 15066 model, whose
   stiffness values come from a literature survey and are provisional.
2. The contact model is linear and undamped, so its peaks are upper values for each spring pair; the rigid bound
   ignores frame compliance and the energy the cracking takes. The real force after a crack lies between the two.
3. Off-centre contacts make the aircraft turn and lower the effective mass; the model takes a central hit.
4. The eye and energy-density thresholds come from small projectiles that deliver all their energy; the aircraft's
   bulk and the bone round the eye limit what a foot or rim can deliver. They are screens, not predictions.
5. Noise: steady loading only for the tones (no thickness noise or unsteady loading; the check in section 2 bounds the
   error), broadband scaled from one measured rotor at twice this Reynolds number, no motor or ESC noise, compact
   free-field sources or a diffuse room, four rotors added in power (real rotors differ in rpm and beat).

## 7. Figures

| File | Shows |
|---|---|
| `safe_impact_cases` | Kinetic energy and peak forehead force for each case, against the guard's limits, the published energy limits, pain onset and fracture forces |
| `safe_force_time` | Force against time for a guard-first hit on a forehead at the drift, follow and 12 deg fault speeds, with the guard intact and after it has cracked |
| `safe_finger_probe` | The guard section from the CAD parameters with the 12 mm test finger from above, below and the side |
| `noise_spectrum` | 1/3-octave spectrum of the four rotors at 1 m, 45 deg below the plane, tones and broadband, with A-weighting |
| `noise_distance` | A-weighted level against distance toward the followed person's ear, free field and two rooms, with guidance and two published drones |
| `noise_directivity` | A-weighted level at 1 m against elevation, tones, broadband and total |

## 8. Sources

1. 14 CFR 107.120 and 107.125, operations over people, categories 2 and 3; final rule 86 FR 4382, 15 January 2021.
   https://www.law.cornell.edu/cfr/text/14/107.120
2. Arterburn D, Ewing M, Prabhu R, Zhu F, Francis D. FAA UAS Center of Excellence Task A4: UAS Ground Collision Severity
   Evaluation, Revision 2. ASSURE, 2017. Sections 4.2, 4.8 (Yoganandan, Table 28), 4.9 (Table 31), 4.10.4.
   https://rosap.ntl.bts.gov/view/dot/32208
3. 49 CFR 571.208 (FMVSS 208), HIC15 limit of 700 for the 50th percentile adult male dummy.
4. Duma LA, Begonia MT, Miller B, Duma SM. Proposed injury threshold for drone blade lacerations. Ann Biomed Eng
   2021;49(4):1125-1127. doi:10.1007/s10439-021-02759-2
5. Kennedy EA, Ng TP, McNally C, Stitzel JD, Duma SM. Risk functions for human and porcine eye rupture based on
   projectile characteristics of blunt objects. Stapp Car Crash Conference 2006, SAE 2006-22-0026.
6. Duma SM, Bisplinghoff JA, Senge DM, McNally C, Alphonse VD. Evaluating the risk of eye injuries: intraocular pressure
   during high speed projectile impacts. Curr Eye Res 2012;37(1):43-49. doi:10.3109/02713683.2011.601841; 50 % values
   as quoted by Hernandez et al., arXiv:2004.10704 (2020)
7. Cormier J, Manoogian S, Bisplinghoff J, et al. The tolerance of the nasal bone to blunt impact. Ann Adv Automot Med
   2010;54:3-14. PMC3242551
8. Yoganandan N, Pintar F, Sances A, et al. Biomechanics of skull fracture. J Neurotrauma 1995;12(4):659-668 (via [2])
9. ISO/TS 15066:2016 Robots and robotic devices: collaborative robots, Annex A; values as reproduced in Ghanbarzadeh A,
   Najafi E, arXiv:2311.13814 (2023), Table 1
10. Commission Delegated Regulation (EU) 2019/945, Annex Part 1 (class C0).
    https://regulatorylibrary.caa.co.uk/2019-945/Content/Regs/PART%201%20-%20Requirements%20for%20a%20class%20C0%20Unmanned%20aircraft%20system.htm
11. IEC 61032 test probe B and the IEC 60529 IP2X test force, as listed by a probe maker.
    https://moddyren.github.io/IP-Code/IP2X-Access-ProbeB-Jointed-Test-Finger.html
12. ISO 13857:2019 Table 4, as reproduced in the Troax Safety Guide. https://www.troax.com/app/uploads/Brochure-Safety-Guide_EN.pdf
13. Gutin L. On the sound field of a rotating propeller. NACA TM 1195, 1948 (Phys. Z. Sowjetunion 9, 1936)
14. IEC 61672-1:2013 Electroacoustics, sound level meters (A-weighting)
15. Zawodny NS, Boyd DD Jr, Burley CL. Acoustic characterization and prediction of representative, small-scale
    rotary-wing unmanned aircraft system components. AHS 72nd Annual Forum, 2016. NTRS 20160009054
16. Zawodny NS, Boyd DD Jr. Investigation of rotor-airframe interaction noise associated with small-scale rotary-wing
    unmanned aircraft systems. AHS 73rd Annual Forum, 2017; J Am Helicopter Soc 2020;65(1). NTRS 20180001470
17. Brooks TF, Pope DS, Marcolini MA. Airfoil self-noise and prediction. NASA RP-1218, 1989
18. Simon F, Schiller NH, Zawodny NS, Pettingill NA, Galles MB. Fundamental noise characterization of a ducted propeller
    in hover. INTER-NOISE 2022. NTRS 20220006288 (cites Martin and Boxwell 2005 and [19])
19. Malgoezar AMN, Vieira A, Snellen M, Simons DG, Veldhuis LLM. Experimental characterization of noise radiation from a
    ducted propeller of an unmanned aerial vehicle. Int J Aeroacoustics 2019;18(4-5):372-391
20. Berglund B, Lindvall T, Schwela DH (eds). Guidelines for Community Noise. WHO, 1999, Table 1.
    https://www.ruidos.org/Noise/WHO_Noise_guidelines_summary.html
21. ISO 9921-1:1996 Ergonomic assessment of speech communication, Part 1: speech interference level and communication
    distances; Table 1, 5.6, 6.3
22. Hui CTJ, Kingan MJ, Hioka Y, et al. Quantification of the psychoacoustic effect of noise from small unmanned aerial
    vehicles. IJERPH 2021;18(17):8893. PMC8430946
23. EASA drone register: DJI Mini 4 Pro MT4MFVD (C0) and MT4MFVDB (C1).
    https://easa.europa.eu/en/domains/drones-air-mobility/drones-evtol-designs/drones-eu-operations/pr-35-mt4mfvd,
    https://easa.europa.eu/en/domains/drones-air-mobility/drones-evtol-designs/drones-eu-operations/pr-47-mt4mfvdb
