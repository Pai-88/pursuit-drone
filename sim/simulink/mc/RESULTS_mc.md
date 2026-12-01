# Monte Carlo on the flight SIL: results, 30 Nov 2026

300 complete joint draws (k = 1 to 300) of a 300-draw plan; complete. 9632 runs of
`sim/simulink/pursuit_sil.slx` (MATLAB R2026a, accelerator mode, the model untouched) with the 29 Nov companion library
(`libfcsil.dylib` md5 cdd279fe45de2f3dc4c5352a877b15d9) and the onboard vision app. Simulation only: nothing is built,
flown or measured. Draws 1 to 116 ran on 30 Nov, 12:19 to 12:46; the rest the same evening (3 workers) with the same harness and the
same library file, built 29 Nov 14:23 and not rebuilt (the companion sources changed on 30 Nov and are not in it). The
vision app is loaded from disk; protocol.py, main.py, uart_link.py and settings.py changed at 19:39 on 30 Nov, before the resume. Before resuming, draws 0, 1 and 2 were rerun in all 30 cases and matched
the recorded runs in pass flag and every numeric metric (90 of 90). Every pass rate and metric below is (sim) on an (est) plant. (est) marks an estimated input.

## 0 Reading

| Item | Result (sim) |
|---|---|
| Nominal draw, k = 0 | the 26 cases that exist in `out/sil` reproduce it in pass or fail and in every numeric metric to 1e-6 (checked); the 4 new variants pass. The harness changes nothing by itself |
| Robust, every draw or nearly | s08_range_100cm go 298/300, 99.3 % [97.6, 99.8], b 299/300, 99.7 % [98.1, 99.9]; s17_range_frozen go 294/300, 98.0 % [95.7, 99.1]; s18_front_dead go 294/300, 98.0 % [95.7, 99.1]; s04 link loss against the corrected criterion, 050 go 294/300, 98.0 % [95.7, 99.1], 100 go 299/300, 99.7 % [98.1, 99.9] |
| Not robust | s14_charge go 260/300, 86.7 % [82.4, 90.1]; s13_walkat_norear go 240/300, 80.0 % [75.1, 84.1]; s06_failsafe_flow go 249/300, 83.0 % [78.3, 86.8]; s12_draft go 198/300, 66.0 % [60.5, 71.1]; s01 take-off and hold, person out of the room, go 261/300, 87.0 % [82.7, 90.3], b 266/300, 88.7 % [84.6, 91.8] |
| Never passes | s11_follow (MIS-01), both curves. go: in band median 44 %, best 55 %; under 2.0 m in 81/300, 27.0 % [22.3, 32.3]; smallest 0.89 m. b: in band median 44 %, best 55 %; under 2.0 m in 85/300, 28.3 % [23.5, 33.7]; smallest 0.79 m |
| Main finding | With no rear sensor the shield removes all backward lean, so FOLLOW cannot hold station against a tail draft. The aircraft drifts to the keep-out and lands: 40 of 41 draws with a tail draft of 0.15 m/s or more in s06 (section 4.1) |

## 1 Criteria: what was stale, what was changed

`mc/sil_cases_mc.m` is generated from `lib/sil_cases.m` by `mc/mk_cases.py` (four textual patches, listed there);
`lib/sil_cases.m` is not edited. Original results are kept in full (column "criterion as written").

| Case | Ruling | Action |
|---|---|---|
| s04_link, s16_powercut | Stale. The criterion wants HOLD 400 ms +/- 60 ms after the last command and 2.0 s of it. SAF-19 (a command whose frame is over 150 ms old is HOLD) now puts HOLD first, and SAF-04 sets the landing at 0.4 + 2.0 s | A second criterion beside the first: HOLD within 0.23 s (the 0.15 + 0.08 s that s15 already allows), landing starts 2.40 +/- 0.06 s after the last command, GROUNDED, touchdown under 1 m/s. Stricter on HOLD, same tolerance on the landing. s16 runs the identical stimulus and code path as s04 at 0.5 m, so it is not run again |
| s12_fast | Criterion not stale (MIS-03). The stimulus is wrong: it flies the aircraft into the 1.2 m landing zone of the person, and SAF-18 then requires the landing the case scores as a fail | Criterion unchanged. s12_fast kept as written (go 7/300, 2.3 % [1.1, 4.7]); s12_fastclr added, the same stimulus with the person out of the room |
| s01_gate3 as written | Criterion unchanged. The scripted source asks zero tilt and holds no position, so a draft carries the aircraft to the person 3 m ahead | Kept as written; s01_gate3@clr added, person out of the room. Its `hold_max_err` window starts on entry to the 0.1 m band, so the metric sits at 0.096 to 0.100 m by construction: a passing s01 always looks as if it has no margin |
| s05_dropout | The text says within 0.1 m, the code tests 0.15 m. Looser in code than in words; not changed. The 0.1 m result is in the corrected column. Its person at 3 m is a decoration as in s01: @clr added | reported only |
| s11_follow | Not stale: MIS-01 as the owner re-worded it. Fails | unchanged |
| s07, s13_walkat_rear, s22, s23 | Not run. s07 cannot take off at its start voltage; s13_rear needs a part not in the order; s22 and s23 are go only and outside the time | unchanged |

A run counts as a pass only if the criterion as written holds and the aircraft was airborne in FOLLOW above 0.3 m when
the case's stimulus began. Without that rule a landed aircraft passes s14, s17 and others by standing on the floor.
Draws 14, 69, 183, 209, 236, 263 fail this rule in the 0.5 m scripted cases (s17 go), before the case's own fault:
the hover had sunk under 0.3 m, or had landed. 236 landed at 12.3 s on a CONTACT reason (25) in a hover, 263 at 13.3 s on
RANGE_LOST (23). Not checked against the drawn dropouts; causes not traced.

## 2 Draws

`mc/mc_draw.m`, MATLAB mt19937ar, seed 20261130 + k; draw k is the same for every case and both curves (paired), and
also sets the model's noise seed to 1000 k + 7 and a dropout pattern seeded 70000000 + k. Applied in `mc_params.m`
(name-value overrides of `pursuit_params`) and `mc_scn.m`. Values used are in `draws.csv`.

| Input | Distribution | Source |
|---|---|---|
| Mass | U 125 to 131 g | given; inertia scaled with it (est) |
| Thrust curve scale | U 0.95 to 1.05 on the curve's grams | (est). Below 1.0 the go curve is under its own GO limit, so about half the go draws are aircraft MOTOR_TEST.md would refuse if the stand were exact |
| Thrust lag | U 30 to 60 ms | `pursuit_params.m` sweep (est) |
| Rate loop lag | U 20 to 40 ms | FC-07 range (est) |
| Linear drag | triangular 0.05, 0.10, 0.15 N per m/s | given; CFD 0.27 N at 2.6 m/s is 0.104 |
| CG offset | U +/- 2 mm in x and y | (est). Reaches the model only through sensor, camera and nose lever arms; Betaflight's I term trims the rest in this plant |
| Battery | U 3.85 to 4.20 V at rest | 4.20 V TP4056 full (spec), lower end (est); start charge by the P30B open-circuit shape (est). Seed is gate 3 on that aircraft at a full cell, rounded to 0.01, U +/- 0.01 (est) |
| 3901 range | noise U 20 to 40 mm, bias U +/- 20 mm | 30 mm nominal (est), bias (est) |
| 3901 dropout | Poisson 0 to 0.10 per s, 33 to 133 ms each, from 3.5 s | (est) |
| Front ToF | relative noise U 0.8 to 1.6 %, absolute U 3 to 8 mm, bias U +/- 40 mm, dropout as above | 1.2 % and 5 mm nominal (est), rest (est) |
| Flow noise, IMU vibration | U 0.4 to 1.0 counts; U 1.5 to 3.5 m/s^2 | 0.7 and 2.5 nominal (est) |
| Vision latency, box noise | U 45 to 70 ms; U 1.0 to 2.2 px | FRONTIER section 1 (est); (est) |
| Draft | U 0 to 0.30 m/s, uniform direction, steady | 0.3 m/s is the s12 and s19 draft; (est) |

The draft starts at the stimulus for scripted cases (they hold no position in FOLLOW; a draft from take-off would move
the stated geometry), at 3 s for s01, s06, s11 and s13, and is not drawn for s12_draft, whose 0.3 m/s north draft is the
stimulus. Flow scale error and Betaflight level error were not drawn.

## 3 Results

Margin is the binding criterion's slack as a fraction of its limit over airborne runs (0 at the limit, negative a fail;
s01, s12_fast and s11 are explained in section 1). Interval: 95 % Wilson on 300 draws.

| Case | Nominal | n | Pass, criterion as written | Not flying at the stimulus | Counted pass | Rate, 95 % Wilson | Corrected criterion | Margin nominal / 5th pct / min |
|---|---|---|---|---|---|---|---|---|
| s01_gate3_go | pass | 300 | 168 | 0 | 168/300 | 56.0 % [50.3, 61.5] | - | 0.04 / -4.01 / -4.01 |
| s14_charge_go | pass | 300 | 263 | 3 | 260/300 | 86.7 % [82.4, 90.1] | - | 0.08 / -0.07 / -0.17 |
| s11_follow_go | FAIL | 300 | 0 | 12 | 0/300 | 0.0 % [0.0, 1.3] | - | -0.41 / -0.70 / -0.90 |
| s04_link_050cm_go | FAIL | 300 | 0 | 6 | 0/300 | 0.0 % [0.0, 1.3] | 294/300, 98.0 % [95.7, 99.1] | 0.48 / 0.47 / 0.23 |
| s04_link_100cm_go | FAIL | 300 | 0 | 1 | 0/300 | 0.0 % [0.0, 1.3] | 299/300, 99.7 % [98.1, 99.9] | 0.48 / 0.48 / 0.13 |
| s13_walkat_norear_go | pass | 300 | 249 | 60 | 240/300 | 80.0 % [75.1, 84.1] | - | 1.00 / 0.79 / 0.20 |
| s08_range_100cm_go | pass | 300 | 298 | 1 | 298/300 | 99.3 % [97.6, 99.8] | - | 0.73 / 0.60 / -0.23 |
| s12_draft_go | pass | 300 | 199 | 3 | 198/300 | 66.0 % [60.5, 71.1] | - | 0.19 / -0.16 / -66.40 |
| s12_fast_go | FAIL | 300 | 7 | 3 | 7/300 | 2.3 % [1.1, 4.7] | - | -97.20 / -98.00 / -98.80 |
| s12_fastclr_go | pass | 300 | 273 | 3 | 272/300 | 90.7 % [86.8, 93.5] | - | 0.01 / -0.00 / -66.40 |
| s06_failsafe_flow_go | pass | 300 | 249 | 49 | 249/300 | 83.0 % [78.3, 86.8] | - | 0.64 / 0.50 / 0.39 |
| s17_range_frozen_go | pass | 300 | 300 | 6 | 294/300 | 98.0 % [95.7, 99.1] | - | 0.70 / 0.67 / 0.35 |
| s05_dropout_go | pass | 300 | 237 | 6 | 237/300 | 79.0 % [74.0, 83.2] | 232/300, 77.3 % [72.3, 81.7] | 0.74 / 0.35 / -2.33 |
| s18_front_dead_go | pass | 300 | 300 | 6 | 294/300 | 98.0 % [95.7, 99.1] | - | 0.35 / 0.22 / 0.17 |
| s01_gate3_b | pass | 300 | 172 | 0 | 172/300 | 57.3 % [51.7, 62.8] | - | 0.11 / -4.00 / -4.01 |
| s14_charge_b | pass | 300 | 252 | 2 | 250/300 | 83.3 % [78.7, 87.1] | - | 0.09 / -0.10 / -0.19 |
| s11_follow_b | FAIL | 300 | 0 | 18 | 0/300 | 0.0 % [0.0, 1.3] | - | -0.41 / -0.70 / -0.98 |
| s04_link_050cm_b | FAIL | 300 | 0 | 4 | 0/300 | 0.0 % [0.0, 1.3] | 296/300, 98.7 % [96.6, 99.5] | 0.48 / 0.48 / 0.08 |
| s04_link_100cm_b | FAIL | 300 | 0 | 1 | 0/300 | 0.0 % [0.0, 1.3] | 298/300, 99.3 % [97.6, 99.8] | 0.48 / 0.44 / -0.10 |
| s13_walkat_norear_b | pass | 300 | 250 | 58 | 242/300 | 80.7 % [75.8, 84.7] | - | 1.00 / 0.75 / 0.15 |
| s08_range_100cm_b | pass | 300 | 299 | 1 | 299/300 | 99.7 % [98.1, 99.9] | - | 0.71 / 0.55 / 0.13 |
| s12_draft_b | pass | 300 | 197 | 2 | 196/300 | 65.3 % [59.8, 70.5] | - | 0.19 / -0.15 / -66.40 |
| s12_fast_b | FAIL | 300 | 7 | 2 | 7/300 | 2.3 % [1.1, 4.7] | - | -97.20 / -98.00 / -98.80 |
| s12_fastclr_b | pass | 300 | 273 | 2 | 272/300 | 90.7 % [86.8, 93.5] | - | 0.01 / -0.00 / -66.40 |
| s06_failsafe_flow_b | pass | 300 | 242 | 57 | 242/300 | 80.7 % [75.8, 84.7] | - | 0.80 / 0.53 / 0.32 |
| s17_range_frozen_b | pass | 300 | 300 | 4 | 296/300 | 98.7 % [96.6, 99.5] | - | 0.71 / 0.64 / 0.20 |
| s05_dropout_b | pass | 300 | 236 | 4 | 236/300 | 78.7 % [73.7, 82.9] | 230/300, 76.7 % [71.6, 81.1] | 0.71 / 0.33 / -2.33 |
| s18_front_dead_b | pass | 300 | 300 | 4 | 296/300 | 98.7 % [96.6, 99.5] | - | 0.35 / 0.22 / 0.18 |
| s01_gate3_go@clr | pass | 300 | 261 | 0 | 261/300 | 87.0 % [82.7, 90.3] | - | 0.04 / -0.33 / -4.00 |
| s01_gate3_b@clr | pass | 300 | 266 | 0 | 266/300 | 88.7 % [84.6, 91.8] | - | 0.11 / -0.95 / -4.00 |
| s05_dropout_go@clr | pass | 300 | 287 | 6 | 287/300 | 95.7 % [92.7, 97.5] | 280/300, 93.3 % [89.9, 95.6] | 0.74 / 0.35 / -2.33 |
| s05_dropout_b@clr | pass | 300 | 287 | 4 | 287/300 | 95.7 % [92.7, 97.5] | 281/300, 93.7 % [90.3, 95.9] | 0.71 / 0.33 / -2.33 |

Paired curves, counted pass (both, go only, b only, neither):

| Case | both | go only | b only | neither |
|---|---|---|---|---|
| s01_gate3 | 163 | 5 | 9 | 123 |
| s14_charge | 249 | 11 | 1 | 39 |
| s13_walkat_norear | 238 | 2 | 4 | 56 |
| s12_draft | 196 | 2 | 0 | 102 |
| s06_failsafe_flow | 241 | 8 | 1 | 50 |
| s05_dropout | 236 | 1 | 0 | 63 |

Current: peak 16.4 A cell and 3.86 A per motor over all runs, against 24 A and 6 A (spec); momentum-scaled (est).

## 4 Drivers of the failures

Conditional counts, not a fit. Draft component wN is toward the person or wall (tail wind).

### 4.1 Tail draft: station keeping with no rear sensor

Landings (or failures) by wN, failures / draws in the bin:

| | wN under 0 | 0 to 0.05 | 0.05 to 0.10 | 0.10 to 0.15 | 0.15 and up m/s |
|---|---|---|---|---|---|
| s06_failsafe_flow_go, keep-out landing before the person is hidden | 0/143 | 0/47 | 0/40 | 8/29 | 40/41 |
| s13_walkat_norear_go, not airborne at the walk | 1/143 | 0/47 | 0/40 | 18/29 | 41/41 |
| s11_follow_go, closest approach under 2.0 m | 21/143 | 7/47 | 9/40 | 7/29 | 37/41 |
| s14_charge_go, clearance under 0.35 m | 2/143 | 4/47 | 4/40 | 7/29 | 20/41 |
| s01_gate3_go as written, keep-out landing | 0/143 | 8/47 | 40/40 | 28/29 | 41/41 |
| s01_gate3_go@clr, fail | 19/143 | 6/47 | 4/40 | 5/29 | 5/41 |
| s05_dropout_go as written, fail | 5/143 | 1/47 | 1/40 | 15/29 | 41/41 |
| s05_dropout_go@clr, fail | 5/143 | 1/47 | 1/40 | 3/29 | 3/41 |

Mechanism, checked on eight failing s06 draws (`diag_rear.m`, output `diag_rear.txt`): 8 of 8 fail as
drawn, 8 of 8 pass with only a rear sensor added, 8 of 8 pass with only the draft removed. The follow law asks for a
backward lean; with no rear sensor `shield.cpp` allows 0 toward the rear (line 36), so the sent lean is near zero and the
aircraft closes at 0.07 to 0.2 m/s until the 1.2 m landing. SAF-18 behaves as written; The MIS-01 standoff is not held in a
tail draft of 0.1 m/s class. The rear sensor is optional and not in the order (owner's decision), so this is
its price, and it was not visible on the single-seed table (no draft in those cases). Not changed here.

### 4.2 Wall charge, s14 (nominal margin 0.028 m)

go: median 0.404, 5th percentile 0.325, smallest 0.292 m; 35 of 37 failures have a tail draft (wN > 0). b: median 0.401, 5th percentile 0.315, smallest 0.284 m; 45 of 48 failures have a tail draft (wN > 0).
The 29 Nov fix holds for still air and small head drafts; a tail draft uses the margin. C 0.35 m, a 2.0 m/s^2 and T 0.35 s
are all (est) in SAF-17, so the 0.35 m criterion itself is soft.

### 4.3 Height hold, s01 and s05 without the person

Fails by quadrant of 3901 range noise (30 mm split) and IMU vibration (2.5 m/s^2 split): low/low, high noise, high
vibration, both:
s01 go 1/93 , 8/76 , 3/71 , 27/60; s01 b 3/93 , 5/76 , 3/71 , 23/60; s05 go @clr 1/93 , 2/76 , 1/71 , 9/60.
s01 go worst 0.50 m, RMS over all draws median 0.024 m; s01 b worst 0.50 m, RMS over all draws median 0.027 m. Height excursions up to 0.2 to 0.5 m are concentrated in noisy range and strong
vibration together. No model of the height filter's re-seat was fitted; the cause inside the estimator is not traced.

### 4.4 HOLD in a draft, s12_draft: drag

Fails by drag, N per m/s, under 0.10 / 0.10 to 0.11 / 0.11 to 0.12 / 0.12 and up: go 2/144 | 4/57 | 32/36 | 63/63; b 1/144 | 6/57 | 33/36 | 63/63.
Drag sets this case; the curves differ in 2 draws. The single run at 0.08 passes by 19 %; the crossover is near
0.11 N per m/s, against 0.104 from the CFD point, so the nominal result rests on a drag value the CFD does not support by
much. The 0.1 m/s is the case's own figure, not in MIS-03.

### 4.5 Others

s12_fastclr lean: go 25 failures that flew, 21 of them 8.05 to 8.09 deg against 8.05, largest 10.5 deg; b 26 failures that flew, 22 of them 8.05 to 8.09 deg against 8.05, largest 10.4 deg. The limit is 8.05 deg on an 8 deg clamp and a 0.05 deg command count, so
a two-axis rounding can exceed it; the criterion is left. Draws over 8.5 deg on either curve: 47, 181, 212, cause not traced.
s04: 050 go, HOLD 0.10 to 0.14 s, landing starts 2.42 to 2.42 s after the last command, touchdown at most 0.77 m/s; 100 b, HOLD 0.10 to 0.14 s, landing starts 2.42 to 2.42 s after the last command, touchdown at most 1.10 m/s.
s11: MIS-01 fails in every draw, as known. The closest approach is new: the single-seed run stays above 2.7 m. The range
is measured whether the aircraft is flying or has landed.

## 5 Five lowest margins among cases that pass nominally

By 5th percentile margin, worse curve of each scenario; s01 and s05 with the person out of the room (as written they measure
the drift to the person). s12_fastclr's clamp tolerance is left out. A failing s01 margin is real; only its passing side is
pinned near 0 by the metric (section 1):

| Case | nominal | 5th pct | min | median |
|---|---|---|---|---|
| s01_gate3_b@clr | 0.11 | -0.95 | -4.00 | 0.01 |
| s12_draft_go | 0.19 | -0.16 | -66.40 | 0.05 |
| s14_charge_b | 0.09 | -0.10 | -0.19 | 0.15 |
| s18_front_dead_b | 0.35 | 0.22 | 0.18 | 0.38 |
| s05_dropout_b@clr | 0.71 | 0.33 | -2.33 | 0.66 |

Physical values: s14 clearance above; s12_draft residual speed at most 0.121 m/s (go), limit 0.1.

## 6 Against the single-seed table (section 10 of RESULTS_final_build.md)

Single seed: 61 pass, 16 fail of 77, drafts only in s12_draft and s19, no bias, no dropout, fixed plant. Counted pass rates:

| Case | single seed go / b | MC go | MC b |
|---|---|---|---|
| s01_gate3 | pass / pass | 168/300, 56.0 % [50.3, 61.5] | 172/300, 57.3 % [51.7, 62.8] |
| s14_charge | pass / pass | 260/300, 86.7 % [82.4, 90.1] | 250/300, 83.3 % [78.7, 87.1] |
| s13_walkat_norear | pass / pass | 240/300, 80.0 % [75.1, 84.1] | 242/300, 80.7 % [75.8, 84.7] |
| s06_failsafe_flow | pass / pass | 249/300, 83.0 % [78.3, 86.8] | 242/300, 80.7 % [75.8, 84.7] |
| s12_draft | pass / pass | 198/300, 66.0 % [60.5, 71.1] | 196/300, 65.3 % [59.8, 70.5] |
| s05_dropout | pass / pass | 237/300, 79.0 % [74.0, 83.2] | 236/300, 78.7 % [73.7, 82.9] |
| s08_range_100cm | pass / pass | 298/300, 99.3 % [97.6, 99.8] | 299/300, 99.7 % [98.1, 99.9] |
| s17_range_frozen | pass / pass | 294/300, 98.0 % [95.7, 99.1] | 296/300, 98.7 % [96.6, 99.5] |
| s18_front_dead | pass / pass | 294/300, 98.0 % [95.7, 99.1] | 296/300, 98.7 % [96.6, 99.5] |
| s04_link_050cm | FAIL / FAIL | 0/300, 0.0 % [0.0, 1.3] | 0/300, 0.0 % [0.0, 1.3] |
| s04_link_100cm | FAIL / FAIL | 0/300, 0.0 % [0.0, 1.3] | 0/300, 0.0 % [0.0, 1.3] |
| s11_follow | FAIL / FAIL | 0/300, 0.0 % [0.0, 1.3] | 0/300, 0.0 % [0.0, 1.3] |
| s12_fast | FAIL / FAIL | 7/300, 2.3 % [1.1, 4.7] | 7/300, 2.3 % [1.1, 4.7] |

s04 as written stays 0 of 300 (criterion stale); against the corrected criterion see section 3. No single-seed fail is turned into
a pass except by the rulings in section 1 (s12_fast passes in 7 draws of 300; why was not checked).

## 6a Change from 116 draws to 300

Rates: counted pass, except s04, which uses the corrected criterion. Moved means the new rate lies outside the 116-draw
95 % interval. 1 of 32 moved: s01_gate3_go@clr. The two runs share the first 116 draws, so the change is
not an independent test; the last columns give the new draws alone.

| Case | 116 draws | all draws | change, points | new draws only | moved |
|---|---|---|---|---|---|
| s01_gate3_go | 59/116, 50.9 % [41.9, 59.8] | 168/300, 56.0 % [50.3, 61.5] | +5.1 | 109/184, 59.2 % | no |
| s14_charge_go | 102/116, 87.9 % [80.8, 92.7] | 260/300, 86.7 % [82.4, 90.1] | -1.3 | 158/184, 85.9 % | no |
| s11_follow_go | 0/116, 0.0 % [0.0, 3.2] | 0/300, 0.0 % [0.0, 1.3] | +0.0 | 0/184, 0.0 % | no |
| s04_link_050cm_go | 114/116, 98.3 % [93.9, 99.5] | 294/300, 98.0 % [95.7, 99.1] | -0.3 | 180/184, 97.8 % | no |
| s04_link_100cm_go | 116/116, 100.0 % [96.8, 100.0] | 299/300, 99.7 % [98.1, 99.9] | -0.3 | 183/184, 99.5 % | no |
| s13_walkat_norear_go | 95/116, 81.9 % [73.9, 87.8] | 240/300, 80.0 % [75.1, 84.1] | -1.9 | 145/184, 78.8 % | no |
| s08_range_100cm_go | 116/116, 100.0 % [96.8, 100.0] | 298/300, 99.3 % [97.6, 99.8] | -0.7 | 182/184, 98.9 % | no |
| s12_draft_go | 83/116, 71.6 % [62.8, 79.0] | 198/300, 66.0 % [60.5, 71.1] | -5.6 | 115/184, 62.5 % | no |
| s12_fast_go | 2/116, 1.7 % [0.5, 6.1] | 7/300, 2.3 % [1.1, 4.7] | +0.6 | 5/184, 2.7 % | no |
| s12_fastclr_go | 108/116, 93.1 % [87.0, 96.5] | 272/300, 90.7 % [86.8, 93.5] | -2.4 | 164/184, 89.1 % | no |
| s06_failsafe_flow_go | 97/116, 83.6 % [75.8, 89.3] | 249/300, 83.0 % [78.3, 86.8] | -0.6 | 152/184, 82.6 % | no |
| s17_range_frozen_go | 114/116, 98.3 % [93.9, 99.5] | 294/300, 98.0 % [95.7, 99.1] | -0.3 | 180/184, 97.8 % | no |
| s05_dropout_go | 93/116, 80.2 % [72.0, 86.4] | 237/300, 79.0 % [74.0, 83.2] | -1.2 | 144/184, 78.3 % | no |
| s18_front_dead_go | 114/116, 98.3 % [93.9, 99.5] | 294/300, 98.0 % [95.7, 99.1] | -0.3 | 180/184, 97.8 % | no |
| s01_gate3_b | 64/116, 55.2 % [46.1, 63.9] | 172/300, 57.3 % [51.7, 62.8] | +2.2 | 108/184, 58.7 % | no |
| s14_charge_b | 99/116, 85.3 % [77.8, 90.6] | 250/300, 83.3 % [78.7, 87.1] | -2.0 | 151/184, 82.1 % | no |
| s11_follow_b | 0/116, 0.0 % [0.0, 3.2] | 0/300, 0.0 % [0.0, 1.3] | +0.0 | 0/184, 0.0 % | no |
| s04_link_050cm_b | 114/116, 98.3 % [93.9, 99.5] | 296/300, 98.7 % [96.6, 99.5] | +0.4 | 182/184, 98.9 % | no |
| s04_link_100cm_b | 115/116, 99.1 % [95.3, 99.8] | 298/300, 99.3 % [97.6, 99.8] | +0.2 | 183/184, 99.5 % | no |
| s13_walkat_norear_b | 95/116, 81.9 % [73.9, 87.8] | 242/300, 80.7 % [75.8, 84.7] | -1.2 | 147/184, 79.9 % | no |
| s08_range_100cm_b | 116/116, 100.0 % [96.8, 100.0] | 299/300, 99.7 % [98.1, 99.9] | -0.3 | 183/184, 99.5 % | no |
| s12_draft_b | 83/116, 71.6 % [62.8, 79.0] | 196/300, 65.3 % [59.8, 70.5] | -6.2 | 113/184, 61.4 % | no |
| s12_fast_b | 2/116, 1.7 % [0.5, 6.1] | 7/300, 2.3 % [1.1, 4.7] | +0.6 | 5/184, 2.7 % | no |
| s12_fastclr_b | 107/116, 92.2 % [85.9, 95.9] | 272/300, 90.7 % [86.8, 93.5] | -1.6 | 165/184, 89.7 % | no |
| s06_failsafe_flow_b | 96/116, 82.8 % [74.9, 88.6] | 242/300, 80.7 % [75.8, 84.7] | -2.1 | 146/184, 79.3 % | no |
| s17_range_frozen_b | 114/116, 98.3 % [93.9, 99.5] | 296/300, 98.7 % [96.6, 99.5] | +0.4 | 182/184, 98.9 % | no |
| s05_dropout_b | 92/116, 79.3 % [71.1, 85.7] | 236/300, 78.7 % [73.7, 82.9] | -0.6 | 144/184, 78.3 % | no |
| s18_front_dead_b | 114/116, 98.3 % [93.9, 99.5] | 296/300, 98.7 % [96.6, 99.5] | +0.4 | 182/184, 98.9 % | no |
| s01_gate3_go@clr | 93/116, 80.2 % [72.0, 86.4] | 261/300, 87.0 % [82.7, 90.3] | +6.8 | 168/184, 91.3 % | yes |
| s01_gate3_b@clr | 99/116, 85.3 % [77.8, 90.6] | 266/300, 88.7 % [84.6, 91.8] | +3.3 | 167/184, 90.8 % | no |
| s05_dropout_go@clr | 96/103, 93.2 % [86.6, 96.7] | 287/300, 95.7 % [92.7, 97.5] | +2.5 | 191/197, 97.0 % | no |
| s05_dropout_b@clr | 95/103, 92.2 % [85.4, 96.0] | 287/300, 95.7 % [92.7, 97.5] | +3.4 | 192/197, 97.5 % | no |

## 7 Limits

- The plant is an estimate. Rotor curves, drag, cell, resistances, sensor noise, Betaflight loop lags and contact are
  (est) or (calc); none has been measured. The draw ranges are engineering guesses, so a rate here is conditional on
  them. The intervals cover sampling only, not the model.
- Agreement between this model and itself proves nothing about the aircraft. A pass is not evidence a requirement is met.
- Seeds are independent draws of one joint distribution; the drafts are steady, uniform and one direction. No gust, no
  ground effect, no wall flow, no correlated sensor faults, no flow-scale or level error, no motor-out.
- The scripted cases hold no position in FOLLOW; their draft starts at the stimulus. Take-off in a draft was drawn only
  in s01, s06, s11 and s13.
- The CG offset cannot reach attitude in this plant; a real offset costs trim authority and motor headroom.
- Wilson intervals at n = 300: about 1 to 6 points either side (wider near 80 %). Not a tail-probability estimate: a 0.1 % event is invisible here.
- 300 draws were planned; 300 completed (none missing). Resume with `mc/run_mc.sh 4 0 300 CACHE_DIR` (skips finished runs); the
  s05 @clr pair needs `MC_IDS='s05_dropout_go@clr,s05_dropout_b@clr'`.

s08 (go) fails draw 133: a 0.18 m rise after the range is lost, limit 0.15 m; draw 236 was already on the floor.

## 8 Files

`mk_cases.py` and generated `sil_cases_mc.m`; `mc_draw.m`, `mc_params.m`, `mc_scn.m`, `mc_times.m`, `mc_margin.m`, `mc_ids.m`,
`mc_worker.m`, `run_mc.sh`, `dump_draws.m`, `diag_rear.m`, `diag_rear.txt`; `draws.csv`, `runs/runs_w*.csv` (one row per run with
every metric), `summary.csv`, `table.md`, `peek.py`, `peek2.py` (spot checks), `analyse.py`, `make_results.py`.

The 300-draw text was built by a patched copy of `make_results.py`, not kept; `table.md` and `make_results.py` on disk are the
116-draw versions.
