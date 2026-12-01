# People contact and rotor noise, final build at 128.42 g

Calculation and simulation only. Nothing is built, flown or measured. Date 1 December 2026. Tags as
`docs/record/notes/safety_noise.md`: (spec), (calc), (est), (sim), (FE), (CFD), (lit). Model: `sim/people` unchanged
(`pp_params`, `pp_contact`, `pp_gutin`, `pp_broadband`); mass set to 0.12842 kg. Run, in order: `final_speeds.py`,
`final_contact.m`, `final_noise.m`; outputs in `out_final/`. No flight-simulation run was made.

## 1. Reading

| Question | Answer |
|---|---|
| Does the aircraft keep off a walking person? | No. No rear sensor (as ordered): 56 of 80 saved walk-in runs reach the person (sim), closing at 1.69 m/s median, 1.98 m/s largest. The person brings 1.6 m/s of that (spec of the case): the shield can only take its own speed away |
| Energy | 0.18 to 0.25 J walk-in (calc); 1.40 J worst case of all (motors stopped). FAA category 2 limit 14.9 J (lit): 59 times and 10 times over it in margin |
| Force | Walk-in, forehead: 47 to 55 N with a whole guard (39 to 67 over its spring range), 231 to 271 N after it has cracked (calc). Face 163 to 192 N rigid. Limits used: 130 N forehead, 65 N face (lit, quasi-static pain onset) |
| Verdict on force | Against the rigid bound the walk-in is over the forehead and face limits (1.8 to 2.1 and 2.5 to 2.9 times) and over the lower-leg limit (1.1 to 1.3 times), under chest and abdomen. Against the series value it is under all of them. The guard decides which, and its strength is an estimate (13 to 33 N), under the 47 N it would have to carry |
| Blade | 98 m/s tip at 36,940 rpm (calc) against 60 m/s laceration onset (lit): 1.64 times. Rotor energy 1.08 J (calc). This, not the body energy, is the hazard, and the guard must hold for it not to matter |
| Noise | Model exists; rerun. Hover 78.7 dB(A) sound power (78.2 to 81.8 model band; 75.4 at the 30,700 rpm end), 58.6 dB(A) at the ear at 3 m: 6.8 and 8.7 dB over the 110 g note |

## 2. Speeds used

Saved rows only: `sim/simulink/mc/runs` (300 draws, both curves pooled, 29 Nov companion library, no rear sensor) and
`sim/simulink/ff/runs` stems kb0 and kbC (draws 401 to 440, laws cur and vffT pooled). kb0 no-rear rows stand for the
current code: the no-rear output is bit-identical (`RESULTS_rear.md` section 7) and the three rooms give the same 80 rows.
kbC is the keep-out brake as built (option C). Contact = plan range 0.30 m or less in the air. Closing speed = range rate
over five samples at that instant, so it carries the sample noise of the person's motion (it passes 1.6 m/s plus own
speed by up to about 0.2 m/s).

| Case | Reached | Closing at contact median / p95 / max m/s | Own backward speed max m/s |
|---|---|---|---|
| Walk-in 1.6 m/s, no rear sensor | 56 of 80 | 1.69 / 1.97 / 1.98 | 0.16 (MC 600 runs: 0.21) |
| Same, realistic rear, open room, as built | 14 of 80 | 1.01 / 1.42 / 1.56 | 0.79 |
| Same, realistic rear, wall 1.0 m behind | 56 of 80 | 1.53 / 1.86 / 1.87 | 0.70 |
| Same, realistic rear, wall 1.5 m behind | 53 of 80 | 1.43 / 1.82 / 1.87 | 0.77 |
| Own speed, s14 charge / s11 follow (MC) | - | 1.44 / 1.57 / 1.67; 1.42 / 1.55 / 1.65 | - |
| Touchdown, range loss / link loss 1.0 m (MC) | - | 0.69 / 1.40 / 1.86; 0.16 / 0.51 / 1.10 | - |

All (sim). In MC the no-rear walk-in closes to 0.18 m median range (0.01 m smallest). A rear sensor only helps in an open room. Known rear limits carried: no
return counted past 0.80 m, false clear 0 to 2 %, the governor still allows 0.81 m/s at 0.80 m, wall-room runs are no
better than none for the person. The wall contact itself is 0 of 160 a room as built.

## 3. Contact (calc)

Forehead 4.4 kg, 150 N/mm. Series = guard or foot spring and head. Rigid = that part gone. Central to upper speed.

| Case | v m/s | Tag | Energy J | Momentum kg m/s | Series N (guard spring range) | Rigid forehead N | Rigid face N | Rigid chest N | Rigid lower leg N |
|---|---|---|---|---|---|---|---|---|---|
| Walk-in, no rear sensor (as ordered) | 1.69 to 1.98 | (sim) | 0.18 to 0.25 | 0.22 to 0.25 | 47 to 55 (39 to 67) | 231 to 271 | 163 to 192 | 95 to 112 | 148 to 174 |
| Walk-in, rear, wall behind | 1.49 to 1.87 | (sim) | 0.14 to 0.22 | 0.19 to 0.24 | 42 to 52 (35 to 64) | 204 to 256 | 144 to 181 | 84 to 106 | 131 to 164 |
| Walk-in, rear, open room | 1.01 to 1.56 | (sim) | 0.07 to 0.16 | 0.13 to 0.20 | 28 to 44 (24 to 53) | 139 to 213 | 98 to 151 | 57 to 88 | 89 to 137 |
| Drift back, no rear, person standing | 0.15 to 0.21 | (sim) | 0.001 to 0.003 | 0.02 to 0.03 | 4 to 6 | 20 to 29 | 14 to 20 | 8 to 12 | 13 to 18 |
| Backing on an unseen person, rear fitted | 0.64 to 0.79 | (sim) | 0.03 to 0.04 | 0.08 to 0.10 | 18 to 22 (15 to 27) | 88 to 108 | 62 to 77 | 36 to 45 | 56 to 69 |
| Same, that person walking in at 1.6 m/s | 2.24 to 2.39 | (calc) | 0.32 to 0.37 | 0.29 to 0.31 | 63 to 67 (52 to 81) | 307 to 327 | 217 to 231 | 127 to 135 | 197 to 210 |
| Front blind, 0.3 m/s cap, person standing to walking | 0.30 to 1.90 | (calc) | 0.006 to 0.23 | 0.04 to 0.24 | 8 to 53 | 41 to 260 | 29 to 184 | 17 to 108 | 26 to 167 |
| Own speed at its fastest with the shield on (s14) | 1.44 to 1.67 | (sim) | 0.13 to 0.18 | 0.19 to 0.21 | 40 to 47 (34 to 57) | 197 to 228 | 140 to 161 | 82 to 94 | 127 to 146 |
| Shield failed, 12 deg held over 3 m | 2.34 to 2.75 | (calc) | 0.35 to 0.49 | 0.30 to 0.35 | 65 to 77 (55 to 94) | 321 to 376 | 227 to 266 | 133 to 156 | 206 to 241 |
| Same, person walking 1.2 m/s | 3.00 to 3.22 | (calc) | 0.58 to 0.67 | 0.39 to 0.41 | 84 to 90 (70 to 110) | 410 to 440 | 290 to 311 | 170 to 182 | 263 to 282 |
| Flyaway 25 deg level | 3.94 to 4.39 | (calc) | 1.00 to 1.24 | 0.51 to 0.56 | 110 to 123 (92 to 150) | 539 to 601 | 381 to 425 | 223 to 249 | 345 to 385 |
| Flyaway full output, 1.6 m high | 2.96 to 3.66 | (calc) | 0.56 to 0.86 | 0.38 to 0.47 | 82 to 102 (69 to 125) | 405 to 501 | 286 to 354 | 167 to 207 | 259 to 321 |
| Range-loss touchdown on a person | 0.69 to 1.86 | (sim) | 0.03 to 0.22 | 0.09 to 0.24 | not used (below) | 95 to 254 | 67 to 180 | 39 to 105 | 61 to 163 |
| Motors stopped at 1.0 m | 4.35 to 4.67 | (calc) | 1.21 to 1.40 | 0.56 to 0.60 | not used (below) | 595 to 640 | 421 to 452 | 246 to 264 | 381 to 410 |

Pulse 14 ms in series, 2.9 ms rigid. HIC15 1.0 at most against 700; head acceleration 15 g at most. The speed at which
the rigid bound meets the limit: face 0.67, forehead 0.95, lower leg 1.48, hand 1.57, arm 2.30, chest 2.47, abdomen
3.07 m/s. The frame B guard estimate reaches its strength at 0.48 to 1.17 m/s against a forehead, so it is past that at
every walk-in speed. Eye, normalised energy of the rim: walk-in 3,060 J/m2 at most against 11,700 (50 % hyphema, lit);
flyaway 15,000 passes it. Energy density on the 5.5 mm2 guard patch: walk-in 3.2 to 4.5 J/cm2, over the 1.7 J/cm2 skin
screen and under 7.23 (lit); on the 40 mm2 patch 7 times less.

### Limits of the force numbers

1. Frame B parts in the model. The guard spring (6.5, 4.5 to 9.9 N/mm), its strength and the foot are frame B's FE. No
   horizontal squeeze of an r5 duct exists (the tip-gap squeeze of SIM-05 is not done). The r5 corner-drop contact is far softer (0.47
   N/mm inertia relief) and predicts first damage at 1.27 m/s (FE, `fe_quatrefoil/RESULTS_r5.md` 3.5), against a rigid
   floor: walk-in speeds are above it. The rigid bound does not use the guard and stands.
2. The Quatrefoil has no feet: the foot series values, pressures and eye values are not given for the two vertical rows.
   Energy and the rigid bound stand. The foam soles are in neither.
3. Undamped, central hit, linear springs. Rigid ignores crushing. Real force lies between the two columns.
4. The limits are quasi-static; the 2016 text's transient factors are not in the reproduction that was opened, and none
   is applied. Pain onset, not injury. A cut by the blade has no force limit.
5. MC ran on the 29 Nov library; kbC on the code as built; 40 draws a law; a cylinder person 0.44 m wide who does not
   stop; the touched aircraft may already be landing (mode 3 in every no-rear contact), so the meeting height is under 1 m.

## 4. Noise

Hover and forward points from the vehicle CFD (`cfd.md` 7.3, 7.4): thrust 0.308 N and torque 1.99 N mm per rotor at
36,940 rpm (calc); 0.315 N and 1.99 N mm at 37,060 rpm, nose 11 deg down; trim 36,200 rpm at 11.9 deg (calc). `final_noise_op.m`
is `pp_noise.m` with the operating point as input; the old 110 g point reproduces 59.4 dB(A) and 71.9 dB(A) exactly.

| Point | Blade pass Hz | Tip m/s | BPF at 1 m, one rotor, in plane dB | Ear, 1 m free field dB(A) (band) | Ear, 3 m free field | 50 m3 room, 3 m | 240 m3 room, 3 m | Sound power dB(A) (band) | Tone / broadband |
|---|---|---|---|---|---|---|---|---|---|
| 110 g note, 27,672 rpm | 922 | 73.6 | 54.4 | 59.4 (58.1 to 66.6) | 49.9 | 65.1 | 60.6 | 71.9 (69.0 to 78.5) | 68.9 / 68.8 |
| Hover 36,940 | 1231 | 98.3 | 62.9 | 68.1 (68.0 to 70.4) | 58.6 (58.5 to 60.9) | 72.0 | 67.6 | 78.7 (78.2 to 81.8) | 78.0 / 70.6 |
| Hover, 30,700 end of the CFD error | 1023 | 81.7 | 59.7 | 64.6 (64.5 to 67.5) | 55.1 | 68.6 | 64.3 | 75.4 (74.5 to 79.2) | 74.1 / 69.4 |
| Forward 37,060, 2.6 m/s | 1235 | 98.6 | 62.9 | 66.0 (65.6 to 68.8) | 56.5 (56.1 to 59.3) | 72.0 | 67.5 | 78.8 (78.3 to 81.8) | 78.1 / 70.6 |
| Forward trim 36,200 | 1207 | 96.3 | 62.1 | 65.1 (64.7 to 68.1) | 55.6 | 71.2 | 66.7 | 78.1 (77.5 to 81.2) | 77.3 / 70.4 |

All (calc) on (CFD) and (lit). Ear 11 deg above the rotor plane in hover, 22 to 23 deg with the disc nose down toward
the person. Speech interference level at 3 m, hover: 41 dB free field, 53 dB in the small room, over the 50 dB that
normal speech at 1 m needs (the 110 g note had 49). Level at the person 24 dB (free field) to 37 dB (small room) over
the 35 dB indoor guideline.

Limits. The band here is the broadband +-6 dB and the raised harmonics only: the note's blade-element spread is not in it, so the
low edge is too tight; the 30,700 rpm row is the speed part of that. Steady loading only: forward flight adds unsteady
loading on an edgewise disc, not modelled, so the forward rows read low by an unknown amount. Source tip Mach 0.198
scaled to 0.29. No motor, ESC, duct or strut noise beyond the harmonic allowance. The CFD speed is -3 to -31 % uncertain
in thrust. The sound meter in the tethered hover is the check.

## 5. Sources

| Source | Opened 1 Dec 2026? | Used for |
|---|---|---|
| 14 CFR 107.120, law.cornell.edu/cfr/text/14/107.120 | yes | 11 ft-lb, no exposed rotating part that would lacerate skin |
| ISO/TS 15066 table as reproduced in Ghanbarzadeh and Najafi, arXiv:2311.13814, Table 1 | yes (PDF) | spring constants, masses, forces; they equal `pp_params` |
| Duma et al. 2021, doi:10.1007/s10439-021-02759-2 | search extract of the abstract only (PubMed page refused) | 25 and 60 m/s |
| ASSURE A4, rosap.ntl.bts.gov/view/dot/32208 | landing page only, report not opened | skin screens and guard tests: carried from the note, not re-read |
| Other sources of `safety_noise.md` section 8 | not reopened | carried |
