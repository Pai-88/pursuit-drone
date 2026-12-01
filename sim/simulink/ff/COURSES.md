# Courses and marks, frozen before any law was run

Written 30 Nov 2026 before any candidate law ran (`FROZEN_AT.txt`). `ff_course.m` is the code of this page. Simulation only.

Person: 1.75 m, walking acceleration and stop 1.5 m/s^2 (est, as s11); jog and run start 2.0, dead stop 4.0 m/s^2 (est).
Stands at the standoff on the x axis until t = 15 s. Aircraft takes off at 3 s, FOLLOW by about 7 s, on the go thrust curve.

| Id | Role | Person | Window, mark |
|---|---|---|---|
| a | test (s11 exactly) | 1.2 m/s from 15 to 35 s, stop, turn 90 deg, 1.2 m/s from 43 to 53 s, stop | 10 to 70 s: 90 % in 3.0 +/- 0.5 m, never under 2.0 m, no touchdown (MIS-01 as worded) |
| b10 | test | 1.0 m/s 15 to 39 s, turning 90 deg right at 45 deg/s from 27 s, stop 39 to 46, on to 58 s, stop | as a |
| b15 | test | same, 1.5 m/s | as a |
| c3 | test | 2.5 m/s straight 15 to 27 s, dead stop, until 45 s; standoff 3 m | no pass mark exists: max gap, min range, time lost, braking |
| c5 | test | as c3, start and commanded standoff 5 m | as c3 |
| d3 | test | 4.0 m/s straight 15 to 23 s, dead stop, until 45 s; standoff 3 m | as c3 |
| d5 | test | as d3, 5 m | as c3 |
| w | test | stands at 3 m; draft from t = 8 s toward the person (tail), 0.15 or 0.30 m/s, until 48 s; rear sensor fitted or not | landings, min range |
| wa | test | course a with a 0.30 m/s tail draft from 3 s; rear sensor or not | as a, reported apart |
| t1 | tuning only | 1.1 m/s 15 to 28 s, stop 28 to 34, turn 60 deg left, 1.35 m/s 34 to 46 s, stop to 54, turn 60 deg right, 0.8 m/s 54 to 64 s, stop; T 72 | as a |
| t2 | tuning only | 2.0 m/s 15 to 26 s, stop 2.5 m/s^2, until 42 s | max gap, min range |

"Under 2.0 m" counts while airborne in the window. Time lost: share of camera frames in the window with no box.
Jog and run have no requirement; no pass mark is made up for them here.

Seeds: tuning draws k = 301 to 324, report draws k = 1 to 60 (the same draws as `mc/`; course a also 61 to 116). Draws are `mc/mc_draw.m`
unchanged, plus (stream 91000000 + k): vision latency U 45 to 150 ms in place of 45 to 70, flow scale error U +/- 10 %
(est), draft as drawn. Set "mc" on course a uses the draw with no change, to tie to the 0 of 116 record.
Jog and run: the plant's linear drag is the draw's value x k(V) / 0.10, k 0.102 at 2.5 and 0.0875 at 4.0 N per m/s (CFD, line between
0.102 at 2.6 and 0.083 at 4.5). The law's own k is fixed, so a draw from 0.05 to 0.15 is an error of -51 to +47 %; a
+/-30 % subset is reported apart.

Phase margin rule: REQUIREMENTS MIS-01 row, a feed-forward flies only with 35 deg and 2.0 m closest. Used as a tuning constraint.
