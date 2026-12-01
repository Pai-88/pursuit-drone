# Follow-law feed-forward in the flight SIL: results, 30 Nov 2026

Simulation only: nothing is built, flown or measured, and nothing here shows what an aircraft does. `pursuit_sil.slx` (R2026a, accelerator mode,
untouched), go thrust curve only, linear drag plant (est). 4288 report runs, 1948 tuning runs. Courses and marks: `COURSES.md`, frozen before any law was tuned. Tags as in `docs/record/notes`.

## 0 Reading

| Question | Answer (sim) |
|---|---|
| Does any law meet MIS-01 on the build as ordered (no rear sensor, 12 deg)? | No. s11 (a): stock 0/60, best 3/60 (5 % [1.7, 13.7]). 1.0 m/s (b10): 12/60 (20 % [11.8, 31.8]). 1.5 m/s (b15): 0/60 for every law |
| Best law | vffT: velocity feed-forward with higher gains and a 2.8 m set point (section 2). Median in band on a 46 to 57 %, on b10 39 to 79 % |
| What it breaks | The 2.0 m floor: under 2.0 m in 23/60 on a (stock 13), keep-out landings 13 (stock 8); on b10 14 (7) and 8 (5). 10 and 7 draws are newly under 2.0 m. On the unmodified draws of `mc/` (a): 47/116 under 2.0 m against 27/116, landings 29 against 16 |
| Rear sensor | Changes more than any law: with one fitted vffT on a 14/40, b10 24/40, under 2.0 m 0/40 and 1/40. Still no 90 % of draws. b15 stays 0/40 |
| Drag-compensated lean | No gain over vffT: ffdT 1/60, 9/60, 0/60. At stock gains it is worse than the stock law on the floor (ffd0 a: 44/60 under 2.0 m, 24 landings). The lean is added to a loop that cannot back up |
| Lean clamp 16, 20 deg | No gain on a, b10, b15 (1/60, 1/60; 9, 11; 0, 0). The clamp is not the limit, the shield is |
| Speed limit | The shield holds the aircraft at about 1.43 m/s (sim, median top speed), so 1.5 m/s walk, jog and run cannot be held by any lean law or clamp (section 5) |
| Run 4.0 m/s | Gap 24 m median (25 to 26 at 5 m) after 8 s; stock and feed-forward alike. Braking in section 6 |
| Margin rule (35 deg, REQUIREMENTS) | vffT 38.9 deg at the worst corner (lin), ffdT 38.0; stock 35.6. Gain margin falls to 7.1 and 6.1 dB, delay margin from 0.41 to 0.24 and 0.20 s |
| Recommendation | Do not adopt a feed-forward for the build as ordered: it trades band for the 2.0 m floor. If a rear sensor is fitted, vffT is the candidate; it would still fail MIS-01 |

## 1 What was run

- `control_ff.py` is generated from `vision/pursuit/control.py` by `mk_control.py` (import lines and three textual patches, each asserted to match once);
  `vision/` is untouched. The law is `ff_law.py`. Law `cur` gives the stock numbers: on course a, draws k 0, 1, 8, 12 reproduce
  `mc/sil_cases_mc` s11 to every printed digit (12 decimals) with the stock library and with `lib/libfcsil_ff.dylib`.
- `lib/libfcsil_ff.dylib` (`build_lib.sh`) is a COPY of the companion with two run-time switches: the follow clamp and shield clamp in degrees, and one that
  removes the shield's FRONT speed cap. The second is diagnosis only. `firmware/` and `sim/deploy_sil` are untouched.
- Draws: `mc/mc_draw.m` k 1 to 60 for the report, `ff` condition: latency redrawn U 45 to 150 ms, flow scale error U +/- 10 % (est), jog and run drag
  scaled to the CFD k(V). `mc` condition: draws unchanged, k 1 to 116, course a, which ties to the 0/116 record (reproduced: cur 0/116,
  27/116 under 2.0 m, smallest 0.89 m, as in `mc/RESULTS_mc.md`). Same draw, same noise, every law (paired). Draws with the aircraft never airborne: 8 of 60 (5 of 40, 4 of 30); rates are over all draws, and over
  airborne ones where marked. They are exactly the 8 draws with latency of 143.1 ms or more (the largest that flew was 141.6 ms). Probable cause, not traced: the 150 ms frame-age rule (SAF-19) and the app's own check. **Exposure-to-command latency must stay under about 142 ms or
  the aircraft does not take off (sim).**
- Person, box noise (U 1.0 to 2.2 px), gait ripple, 33 ms frames, the 4x4 front sensor and the shield are the SIL's. Faces are not modelled: no
  face is read here at any range, and the 2.4 m face range was not exercised.

## 2 Laws and tuning

| Law | Range axis |
|---|---|
| cur | 7.3 (r - 3.0) with the 0.10 m deadband + 6.5 rdot (stock) |
| vff0 | stock gains; velocity error is the person's estimated speed vt less the newest flow speed in place of filtered rdot |
| ffd0 | vff0 + atan(k vt / (m g)), k 0.102 N per m/s to 2.6 m/s falling to 0.083 at 4.5 (CFD) |
| vffT | vff tuned: kp 15, kd 15, vt from TargetKF on range + own travel (person accel 3 m/s^2), no low-pass, set point 2.8 m (bias -0.2 m) |
| ffdT | ffd tuned: kp 13, kd 18, kf 0.7 of the drag lean, vt TargetKF, person accel 2 m/s^2, set point 3.0 m, clamp 12; ffdT16, ffdT20 the same law, clamp 16, 20 |
| suffix R, n | R rear sensor fitted (perfect placement). n: front speed cap off, diagnosis only |
| orc... | ffdT with the person's true speed (oracle), and then: R rear, f no crouch hold, All also no front cap and clamp 20. Diagnosis only |

Velocity feed-forward is a velocity loop on vt; mathematically it is the stock D term with less delay and noise. It does nothing to the drag lag
except through the gains it allows. vt is estimated from the person-only Kalman filter (the TargetKF class; the aircraft's own flow travel is
removed first) at the latency drawn; its rms error against truth was 0.36 to 0.42 m/s on a and b10, 1.1 on b15 and 1.7 on c3, where the shield leaves the aircraft far behind.

Tuned: kp, kd, est, qp, tau, tau_dn, kf, bias, lead (168 random laws in four stages, three of them rerun in the last, plus the diagnosis set; seeds 1 to 4). Course t1 only, tuning draws
301 to 313 (not 301 to 324 as COURSES.md says: 8 to 12 per stage). Stage 4 laws were admitted only with 35 deg and 6 dB at every margin corner, and
the two report laws are the best by one rule fixed in `mk_report.py` (mean band share less half the share under 2.0 m). Nothing was tuned on a, b, c,
d, w; the report draws were not used. t2 was written and not used.

Honest limits of that: (1) t1 is the same person model and speed range as a and b10, so this is a hold-out of course, not of the person model.
(2) Before tuning I ran stock-gain laws on a, b15 and c3 once (draw 0, smoke test) and looked at a t1 trace; the bias parameter and the shield and
crouch diagnostics came from that. (3) 12 draws per law, so the ranking between near-equal laws is noise: vffT against ffdT or any
second-place law is not a finding. (4) Selection of the best of 168 inflates the t1 score (t1 in band: vffT 67 %, against 57 % on a and 79 % on b10).

## 3 Report tables

### a (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 60 (8) | 0/60 [0.0, 6.0] | 46 / 55 % | 1.90 | 2.65 / 0.99 | 13 | 8 (8) | 5.14 / 29.60 | 0 / 39 % | 0.21 / 0.07 | 0 / 0 of 60 |
| vff0 | 60 (8) | 0/60 [0.0, 6.0] | 32 / 52 % | 1.88 | 2.18 / 0.98 | 27 | 13 (13) | 5.12 / 29.60 | 0 / 39 % | 0.19 / 0.09 | 7 / 14 of 60 |
| ffd0 | 60 (8) | 0/60 [0.0, 6.0] | 37 / 64 % | 2.78 | 1.71 / 1.00 | 44 | 24 (24) | 5.94 / 29.60 | 0 / 44 % | 0.18 / 0.09 | 13 / 31 of 60 |
| vffT | 60 (8) | 3/60 [1.7, 13.7] | 57 / 96 % | 1.08 | 2.18 / 0.95 | 23 | 13 (13) | 3.94 / 29.60 | 0 / 44 % | 0.23 / 0.11 | 43 / 10 of 60 |
| ffdT | 60 (8) | 1/60 [0.3, 8.9] | 54 / 92 % | 1.48 | 2.24 / 0.94 | 25 | 12 (12) | 4.16 / 29.60 | 0 / 38 % | 0.25 / 0.16 | 39 / 12 of 60 |
| ffdT16 | 60 (8) | 1/60 [0.3, 8.9] | 54 / 94 % | 1.17 | 2.21 / 0.94 | 26 | 14 (13) | 4.04 / 29.60 | 0 / 39 % | 0.27 / 0.07 | 38 / 13 of 60 |
| ffdT20 | 60 (8) | 1/60 [0.3, 8.9] | 55 / 93 % | 1.14 | 2.22 / 0.94 | 26 | 14 (13) | 4.02 / 29.60 | 0 / 39 % | 0.27 / 0.03 | 40 / 13 of 60 |
| curR | 40 (5) | 0/40 [0.0, 8.8] | 50 / 54 % | 1.86 | 2.91 / 1.48 | 2 | 0 (0) | 5.05 / 29.60 | 0 / 23 % | 0.16 / 0.07 | 13 / 0 of 40 |
| vffTR | 40 (5) | 14/40 [22.1, 50.5] | 82 / 99 % | 0.83 | 2.61 / 2.37 | 0 | 0 (0) | 4.06 / 29.60 | 0 / 23 % | 0.24 / 0.14 | 35 / 0 of 40 |
| ffdTR | 40 (5) | 7/40 [8.7, 32.0] | 65 / 96 % | 1.38 | 2.59 / 1.41 | 1 | 1 (0) | 4.66 / 29.60 | 0 / 37 % | 0.26 / 0.22 | 33 / 0 of 40 |
| ffdTf | 40 (5) | 2/40 [1.4, 16.5] | 58 / 96 % | 0.97 | 2.21 / 1.02 | 16 | 10 (9) | 3.75 / 29.60 | 0 / 38 % | 0.20 / 0.12 | 28 / 6 of 40 |
| ffdTn | 40 (5) | 0/40 [0.0, 8.8] | 54 / 87 % | 1.48 | 2.20 / 1.02 | 16 | 10 (10) | 4.32 / 29.60 | 0 / 38 % | 0.02 / 0.17 | 25 / 6 of 40 |
| orc | 40 (5) | 7/40 [8.7, 32.0] | 70 / 98 % | 1.07 | 2.32 / 1.01 | 16 | 11 (11) | 3.82 / 29.60 | 0 / 43 % | 0.03 / 0.03 | 31 / 6 of 40 |
| orcR | 40 (5) | 22/40 [39.8, 69.3] | 91 / 100 % | 0.65 | 2.48 / 1.42 | 6 | 0 (0) | 3.70 / 29.60 | 0 / 23 % | 0.03 / 0.04 | 35 / 0 of 40 |
| orcRf | 40 (5) | 27/40 [52.0, 79.9] | 96 / 100 % | 0.46 | 2.48 / 1.42 | 6 | 0 (0) | 3.54 / 29.60 | 0 / 23 % | 0.01 / 0.03 | 35 / 0 of 40 |
| orcAll | 40 (5) | 29/40 [57.2, 83.9] | 97 / 100 % | 0.46 | 2.47 / 1.42 | 5 | 0 (0) | 3.49 / 29.60 | 0 / 23 % | 0.00 / 0.00 | 35 / 0 of 40 |

### a (mc)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 116 (0) | 0/116 [0.0, 3.2] | 46 / 54 % | 1.95 | 2.66 / 0.89 | 27 | 16 (15) | 5.06 / 27.62 | 0 / 39 % | 0.22 / 0.10 | 0 / 0 of 116 |
| vffT | 116 (0) | 10/116 [4.7, 15.1] | 63 / 99 % | 1.06 | 2.28 / 0.88 | 47 | 29 (27) | 3.93 / 27.74 | 0 / 44 % | 0.24 / 0.13 | 105 / 20 of 116 |
| ffdT | 116 (0) | 2/116 [0.5, 6.1] | 60 / 96 % | 1.33 | 2.22 / 0.90 | 47 | 30 (29) | 4.22 / 27.79 | 0 / 44 % | 0.26 / 0.16 | 101 / 20 of 116 |

### b10 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 60 (8) | 0/60 [0.0, 6.0] | 39 / 46 % | 1.38 | 2.71 / 1.01 | 7 | 5 (5) | 4.64 / 28.52 | 0 / 62 % | 0.04 / 0.02 | 0 / 0 of 60 |
| vff0 | 60 (8) | 0/60 [0.0, 6.0] | 36 / 50 % | 1.36 | 2.44 / 1.00 | 18 | 10 (10) | 4.62 / 28.52 | 0 / 62 % | 0.04 / 0.02 | 21 / 11 of 60 |
| ffd0 | 60 (8) | 0/60 [0.0, 6.0] | 62 / 87 % | 1.09 | 2.07 / 1.00 | 25 | 13 (13) | 4.29 / 28.52 | 0 / 62 % | 0.05 / 0.04 | 48 / 18 of 60 |
| vffT | 60 (8) | 12/60 [11.8, 31.8] | 79 / 100 % | 0.66 | 2.40 / 1.06 | 14 | 8 (8) | 3.75 / 28.52 | 0 / 62 % | 0.06 / 0.08 | 50 / 7 of 60 |
| ffdT | 60 (8) | 9/60 [8.1, 26.1] | 74 / 100 % | 0.77 | 2.40 / 1.02 | 15 | 10 (10) | 3.86 / 28.52 | 0 / 62 % | 0.07 / 0.09 | 48 / 8 of 60 |
| ffdT16 | 60 (8) | 9/60 [8.1, 26.1] | 75 / 100 % | 0.71 | 2.42 / 1.02 | 15 | 10 (10) | 3.86 / 28.52 | 0 / 62 % | 0.11 / 0.04 | 48 / 8 of 60 |
| ffdT20 | 60 (8) | 11/60 [10.6, 29.9] | 75 / 100 % | 0.71 | 2.41 / 1.02 | 15 | 10 (10) | 3.81 / 28.52 | 0 / 62 % | 0.11 / 0.02 | 48 / 8 of 60 |
| curR | 40 (5) | 0/40 [0.0, 8.8] | 40 / 45 % | 1.36 | 2.92 / 2.78 | 0 | 0 (0) | 4.64 / 28.52 | 0 / 59 % | 0.03 / 0.02 | 10 / 0 of 40 |
| vffTR | 40 (5) | 24/40 [44.6, 73.7] | 91 / 100 % | 0.57 | 2.62 / 1.78 | 1 | 1 (0) | 3.90 / 28.52 | 0 / 67 % | 0.06 / 0.09 | 34 / 1 of 40 |
| ffdTR | 40 (5) | 9/40 [12.3, 37.5] | 82 / 99 % | 0.82 | 2.64 / 1.88 | 1 | 0 (0) | 4.20 / 28.52 | 0 / 59 % | 0.09 / 0.13 | 35 / 1 of 40 |

### b15 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 60 (8) | 0/60 [0.0, 6.0] | 22 / 36 % | 6.09 | 2.78 / 1.23 | 6 | 6 (5) | 9.75 / 42.03 | 0 / 66 % | 0.42 / 0.42 | 0 / 0 of 60 |
| vff0 | 60 (8) | 0/60 [0.0, 6.0] | 22 / 34 % | 6.16 | 2.52 / 1.00 | 14 | 8 (8) | 9.73 / 42.03 | 0 / 63 % | 0.46 / 0.45 | 20 / 8 of 60 |
| ffd0 | 60 (8) | 0/60 [0.0, 6.0] | 23 / 56 % | 6.11 | 2.51 / 0.98 | 18 | 9 (8) | 9.49 / 42.03 | 0 / 65 % | 0.48 / 0.45 | 30 / 12 of 60 |
| vffT | 60 (8) | 0/60 [0.0, 6.0] | 25 / 54 % | 5.84 | 2.53 / 1.01 | 9 | 7 (6) | 9.35 / 42.03 | 0 / 66 % | 0.46 / 0.45 | 38 / 3 of 60 |
| ffdT | 60 (8) | 0/60 [0.0, 6.0] | 20 / 58 % | 6.23 | 2.60 / 1.02 | 8 | 6 (6) | 9.68 / 42.03 | 0 / 63 % | 0.43 / 0.44 | 12 / 3 of 60 |
| ffdT16 | 60 (8) | 0/60 [0.0, 6.0] | 21 / 60 % | 5.86 | 2.58 / 1.02 | 10 | 6 (6) | 9.20 / 42.03 | 0 / 63 % | 0.52 / 0.36 | 20 / 5 of 60 |
| ffdT20 | 60 (8) | 0/60 [0.0, 6.0] | 23 / 66 % | 5.84 | 2.61 / 1.02 | 8 | 7 (6) | 9.29 / 42.03 | 0 / 65 % | 0.56 / 0.31 | 30 / 3 of 60 |
| curR | 40 (5) | 0/40 [0.0, 8.8] | 27 / 37 % | 6.01 | 3.00 / 2.78 | 0 | 1 (0) | 9.70 / 42.03 | 0 / 66 % | 0.40 / 0.41 | 13 / 0 of 40 |
| vffTR | 40 (5) | 0/40 [0.0, 8.8] | 29 / 78 % | 4.90 | 2.77 / 2.15 | 0 | 1 (0) | 8.49 / 42.03 | 0 / 66 % | 0.46 / 0.46 | 33 / 0 of 40 |
| ffdTR | 40 (5) | 0/40 [0.0, 8.8] | 23 / 44 % | 5.75 | 2.90 / 2.38 | 0 | 0 (0) | 9.32 / 42.03 | 0 / 62 % | 0.42 / 0.45 | 12 / 0 of 40 |
| ffdT20n | 30 (4) | 0/30 [0.0, 11.4] | 39 / 80 % | 1.93 | 2.23 / 0.99 | 11 | 7 (6) | 5.23 / 42.03 | 0 / 68 % | 0.03 / 0.16 | 23 / 9 of 30 |
| ffdT20nR | 30 (4) | 0/30 [0.0, 11.4] | 46 / 65 % | 2.33 | 2.56 / 1.75 | 3 | 0 (0) | 5.68 / 42.03 | 0 / 61 % | 0.00 / 0.17 | 26 / 3 of 30 |

### c3 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 40 (5) | no mark | 24 / 42 % | 16.00 | 2.82 / 1.32 | 3 | 3 (3) | 19.89 / 32.25 | 4 / 36 % | 0.38 / 0.41 | 0 / 0 of 40 |
| vff0 | 40 (5) | no mark | 21 / 41 % | 15.98 | 2.78 / 0.99 | 8 | 3 (3) | 19.87 / 32.25 | 3 / 36 % | 0.44 / 0.43 | 10 / 5 of 40 |
| ffd0 | 40 (5) | no mark | 21 / 41 % | 15.93 | 2.59 / 0.97 | 6 | 3 (3) | 19.82 / 32.25 | 3 / 36 % | 0.42 / 0.43 | 13 / 3 of 40 |
| vffT | 40 (5) | no mark | 26 / 46 % | 14.88 | 2.61 / 1.08 | 3 | 1 (1) | 18.88 / 32.25 | 3 / 36 % | 0.41 / 0.45 | 25 / 0 of 40 |
| ffdT | 40 (5) | no mark | 23 / 38 % | 16.11 | 2.64 / 1.05 | 4 | 4 (3) | 19.97 / 32.25 | 3 / 36 % | 0.33 / 0.43 | 6 / 1 of 40 |
| ffdT16 | 40 (5) | no mark | 22 / 41 % | 15.64 | 2.66 / 1.05 | 4 | 5 (4) | 19.50 / 32.25 | 3 / 36 % | 0.46 / 0.38 | 6 / 1 of 40 |
| ffdT20 | 40 (5) | no mark | 23 / 42 % | 15.48 | 2.76 / 1.05 | 4 | 4 (4) | 19.36 / 32.25 | 3 / 36 % | 0.52 / 0.36 | 12 / 1 of 40 |
| ffdT20n | 30 (4) | no mark | 41 / 64 % | 8.51 | 2.68 / 1.32 | 4 | 3 (2) | 12.00 / 32.25 | 0 / 32 % | 0.01 / 0.33 | 23 / 2 of 30 |
| ffdT20nR | 30 (4) | no mark | 49 / 65 % | 9.30 | 2.90 / 2.54 | 0 | 1 (0) | 12.87 / 32.25 | 0 / 32 % | 0.00 / 0.33 | 24 / 0 of 30 |

| Law | speed toward the person at its stop m/s | distance to under 0.2 m/s, median / largest m | time s | smallest range after the stop m | top speed m/s |
|---|---|---|---|---|---|
| cur | 1.21 | 15.72 / 18.64 | 13.08 | 2.22 | 1.43 |
| vff0 | 1.18 | 15.89 / 18.88 | 13.18 | 1.83 | 1.45 |
| ffd0 | 1.24 | 15.64 / 18.95 | 12.81 | 1.87 | 1.45 |
| vffT | 1.25 | 15.78 / 18.66 | 12.84 | 2.06 | 1.46 |
| ffdT | 1.17 | 15.68 / 18.32 | 13.13 | 2.41 | 1.45 |
| ffdT16 | 1.19 | 14.40 / 19.12 | 11.34 | 2.40 | 1.44 |
| ffdT20 | 1.26 | 13.61 / 17.27 | 10.26 | 2.28 | 1.45 |
| ffdT20n | 1.81 | 6.24 / 13.52 | 4.19 | 1.62 | 2.78 |
| ffdT20nR | 2.18 | 5.23 / 13.50 | 3.26 | 2.54 | 2.99 |

### c5 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 40 (5) | no mark | 19 / 43 % | 16.10 | 4.68 / 3.27 | 0 | 1 (1) | 22.01 / 34.25 | 5 / 40 % | 0.39 / 0.43 | 0 / 0 of 40 |
| vff0 | 40 (5) | no mark | 20 / 37 % | 15.59 | 4.52 / 3.02 | 0 | 2 (1) | 21.44 / 34.25 | 4 / 40 % | 0.38 / 0.45 | 17 / 0 of 40 |
| ffd0 | 40 (5) | no mark | 18 / 37 % | 15.09 | 4.51 / 2.69 | 0 | 1 (0) | 21.00 / 34.25 | 4 / 40 % | 0.40 / 0.45 | 12 / 0 of 40 |
| vffT | 40 (5) | no mark | 16 / 37 % | 15.33 | 4.46 / 3.29 | 0 | 1 (0) | 21.23 / 34.25 | 4 / 40 % | 0.38 / 0.42 | 12 / 0 of 40 |
| ffdT | 40 (5) | no mark | 16 / 36 % | 15.82 | 4.40 / 3.09 | 0 | 2 (1) | 21.71 / 34.25 | 4 / 40 % | 0.35 / 0.41 | 7 / 0 of 40 |
| ffdT16 | 40 (5) | no mark | 16 / 31 % | 15.37 | 4.42 / 3.09 | 0 | 0 (0) | 21.30 / 34.25 | 4 / 40 % | 0.46 / 0.35 | 7 / 0 of 40 |
| ffdT20 | 40 (5) | no mark | 17 / 36 % | 15.16 | 4.40 / 3.09 | 0 | 2 (1) | 21.09 / 34.25 | 4 / 40 % | 0.53 / 0.32 | 8 / 0 of 40 |
| ffdT20n | 30 (4) | no mark | 19 / 46 % | 9.76 | 4.26 / 2.65 | 0 | 2 (1) | 15.30 / 34.25 | 2 / 38 % | 0.05 / 0.31 | 17 / 0 of 30 |
| ffdT20nR | 30 (4) | no mark | 30 / 58 % | 11.10 | 4.76 / 4.21 | 0 | 1 (0) | 16.88 / 34.25 | 2 / 38 % | 0.00 / 0.33 | 19 / 0 of 30 |

| Law | speed toward the person at its stop m/s | distance to under 0.2 m/s, median / largest m | time s | smallest range after the stop m | top speed m/s |
|---|---|---|---|---|---|
| cur | 1.29 | 14.96 / 18.13 | 12.42 | 4.05 | 1.47 |
| vff0 | 1.23 | 14.62 / 18.40 | 12.28 | 3.62 | 1.45 |
| ffd0 | 1.23 | 15.16 / 18.26 | 12.86 | 2.69 | 1.46 |
| vffT | 1.23 | 15.09 / 18.05 | 12.64 | 3.39 | 1.46 |
| ffdT | 1.20 | 14.43 / 18.54 | 12.06 | 3.83 | 1.45 |
| ffdT16 | 1.24 | 12.98 / 18.03 | 9.94 | 4.00 | 1.48 |
| ffdT20 | 1.27 | 13.40 / 17.45 | 11.08 | 3.96 | 1.46 |
| ffdT20n | 2.06 | 6.96 / 12.41 | 4.79 | 2.65 | 2.98 |
| ffdT20nR | 1.91 | 8.19 / 13.51 | 3.90 | 4.21 | 2.86 |

### d3 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 40 (5) | no mark | 29 / 45 % | 20.00 | 2.81 / 1.38 | 4 | 2 (2) | 24.14 / 33.03 | 5 / 41 % | 0.42 / 0.40 | 0 / 0 of 40 |
| vff0 | 40 (5) | no mark | 24 / 43 % | 20.14 | 2.67 / 1.07 | 9 | 4 (4) | 24.33 / 33.03 | 5 / 41 % | 0.41 / 0.40 | 8 / 5 of 40 |
| ffd0 | 40 (5) | no mark | 25 / 43 % | 20.22 | 2.63 / 1.06 | 9 | 4 (4) | 24.42 / 33.03 | 6 / 41 % | 0.41 / 0.39 | 12 / 5 of 40 |
| vffT | 40 (5) | no mark | 29 / 46 % | 19.55 | 2.58 / 1.40 | 3 | 2 (2) | 23.58 / 33.03 | 5 / 41 % | 0.43 / 0.42 | 20 / 0 of 40 |
| ffdT | 40 (5) | no mark | 26 / 44 % | 20.10 | 2.71 / 1.09 | 4 | 4 (4) | 24.24 / 33.03 | 5 / 41 % | 0.39 / 0.40 | 3 / 1 of 40 |
| ffdT16 | 40 (5) | no mark | 28 / 42 % | 19.78 | 2.59 / 1.09 | 4 | 3 (3) | 23.92 / 33.03 | 5 / 41 % | 0.47 / 0.35 | 6 / 1 of 40 |
| ffdT20 | 40 (5) | no mark | 29 / 42 % | 19.59 | 2.64 / 1.09 | 4 | 3 (3) | 23.84 / 33.03 | 5 / 41 % | 0.50 / 0.34 | 10 / 1 of 40 |
| ffdT20n | 30 (4) | no mark | 40 / 64 % | 14.99 | 2.54 / 1.28 | 5 | 5 (4) | 18.98 / 33.03 | 2 / 39 % | 0.01 / 0.30 | 18 / 3 of 30 |
| ffdT20nR | 30 (4) | no mark | 53 / 67 % | 14.36 | 2.93 / 2.41 | 0 | 1 (0) | 18.74 / 33.03 | 2 / 39 % | 0.00 / 0.31 | 25 / 0 of 30 |

| Law | speed toward the person at its stop m/s | distance to under 0.2 m/s, median / largest m | time s | smallest range after the stop m | top speed m/s |
|---|---|---|---|---|---|
| cur | 1.37 | 21.10 / 22.95 | 15.68 | 1.56 | 1.53 |
| vff0 | 1.38 | 21.59 / 23.74 | 16.52 | 1.26 | 1.53 |
| ffd0 | 1.34 | 21.62 / 23.58 | 16.39 | 1.31 | 1.54 |
| vffT | 1.36 | 20.90 / 23.40 | 15.55 | 1.55 | 1.54 |
| ffdT | 1.32 | 20.32 / 23.01 | 16.00 | 2.42 | 1.52 |
| ffdT16 | 1.33 | 20.39 / 22.64 | 15.47 | 2.20 | 1.53 |
| ffdT20 | 1.39 | 20.24 / 24.17 | 15.31 | 2.12 | 1.52 |
| ffdT20n | 2.44 | 15.20 / 20.33 | 7.85 | 1.28 | 3.16 |
| ffdT20nR | 2.41 | 14.09 / 19.81 | 6.47 | 2.41 | 3.37 |

### d5 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 40 (5) | no mark | 26 / 44 % | 19.97 | 4.67 / 3.36 | 0 | 1 (0) | 26.11 / 35.03 | 7 / 46 % | 0.41 / 0.37 | 0 / 0 of 40 |
| vff0 | 40 (5) | no mark | 23 / 44 % | 19.91 | 4.63 / 2.86 | 0 | 1 (1) | 26.02 / 35.03 | 7 / 46 % | 0.43 / 0.41 | 8 / 0 of 40 |
| ffd0 | 40 (5) | no mark | 18 / 44 % | 19.83 | 4.53 / 2.84 | 0 | 1 (0) | 25.99 / 35.03 | 7 / 46 % | 0.44 / 0.40 | 9 / 0 of 40 |
| vffT | 40 (5) | no mark | 17 / 45 % | 19.78 | 4.44 / 2.73 | 0 | 2 (1) | 25.89 / 35.03 | 6 / 46 % | 0.39 / 0.39 | 13 / 0 of 40 |
| ffdT | 40 (5) | no mark | 16 / 34 % | 19.74 | 4.41 / 3.13 | 0 | 0 (0) | 25.92 / 35.03 | 7 / 46 % | 0.38 / 0.37 | 2 / 0 of 40 |
| ffdT16 | 40 (5) | no mark | 19 / 38 % | 19.72 | 4.46 / 3.13 | 0 | 1 (1) | 25.90 / 35.03 | 6 / 46 % | 0.50 / 0.32 | 5 / 0 of 40 |
| ffdT20 | 40 (5) | no mark | 19 / 34 % | 19.43 | 4.36 / 3.13 | 0 | 0 (0) | 25.57 / 35.03 | 6 / 46 % | 0.53 / 0.30 | 6 / 0 of 40 |
| ffdT20n | 30 (4) | no mark | 22 / 57 % | 15.47 | 4.31 / 2.49 | 0 | 2 (1) | 21.95 / 35.03 | 3 / 46 % | 0.04 / 0.30 | 13 / 0 of 30 |
| ffdT20nR | 30 (4) | no mark | 35 / 55 % | 15.92 | 4.75 / 4.09 | 0 | 1 (0) | 22.11 / 35.03 | 3 / 46 % | 0.01 / 0.34 | 18 / 0 of 30 |

| Law | speed toward the person at its stop m/s | distance to under 0.2 m/s, median / largest m | time s | smallest range after the stop m | top speed m/s |
|---|---|---|---|---|---|
| cur | 1.39 | 20.57 / 23.49 | 15.30 | 4.05 | 1.54 |
| vff0 | 1.41 | 21.17 / 24.25 | 15.88 | 2.86 | 1.53 |
| ffd0 | 1.40 | 21.00 / 23.67 | 15.60 | 2.84 | 1.54 |
| vffT | 1.34 | 20.65 / 23.45 | 15.68 | 2.73 | 1.52 |
| ffdT | 1.33 | 19.97 / 23.65 | 15.18 | 3.63 | 1.53 |
| ffdT16 | 1.33 | 19.44 / 22.54 | 14.89 | 3.99 | 1.52 |
| ffdT20 | 1.38 | 19.16 / 23.50 | 13.92 | 3.71 | 1.56 |
| ffdT20n | 2.10 | 14.52 / 20.21 | 7.23 | 2.49 | 3.24 |
| ffdT20nR | 1.64 | 11.79 / 22.63 | 5.22 | 4.09 | 3.17 |

### w15 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | no mark | 12 / 100 % | 1.83 | 1.17 / 1.11 | 26 | 26 (26) | 2.82 / 3.00 | 0 / 0 % | - / - | 0 / 0 of 30 |
| ffd0 | 30 (4) | no mark | 8 / 100 % | 1.82 | 1.18 / 1.11 | 26 | 26 (26) | 2.87 / 3.00 | 0 / 0 % | - / - | 0 / 0 of 30 |
| vffT | 30 (4) | no mark | 10 / 100 % | 1.83 | 1.17 / 1.12 | 26 | 26 (26) | 2.79 / 3.00 | 0 / 0 % | - / - | 3 / 0 of 30 |
| ffdT | 30 (4) | no mark | 8 / 100 % | 1.83 | 1.17 / 1.10 | 26 | 26 (26) | 2.81 / 3.00 | 0 / 0 % | - / - | 1 / 0 of 30 |

### w30 (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | no mark | 4 / 100 % | 2.12 | 0.88 / 0.76 | 26 | 26 (26) | 2.73 / 3.00 | 0 / 0 % | - / - | 0 / 0 of 30 |
| ffd0 | 30 (4) | no mark | 3 / 100 % | 2.13 | 0.87 / 0.78 | 26 | 26 (26) | 2.76 / 3.00 | 0 / 0 % | - / - | 5 / 0 of 30 |
| vffT | 30 (4) | no mark | 4 / 100 % | 2.14 | 0.86 / 0.73 | 26 | 26 (26) | 2.70 / 3.00 | 0 / 0 % | - / - | 4 / 0 of 30 |
| ffdT | 30 (4) | no mark | 3 / 100 % | 2.13 | 0.86 / 0.75 | 26 | 26 (26) | 2.72 / 3.00 | 0 / 0 % | - / - | 0 / 0 of 30 |

### w15R (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | no mark | 100 / 100 % | 0.14 | 2.85 / 1.72 | 1 | 0 (0) | 2.93 / 3.13 | 0 / 0 % | - / - | 0 / 0 of 30 |
| ffd0 | 30 (4) | no mark | 13 / 100 % | 1.52 | 1.46 / 1.41 | 26 | 0 (0) | 2.91 / 3.00 | 0 / 0 % | - / - | 0 / 25 of 30 |
| vffT | 30 (4) | no mark | 100 / 100 % | 0.35 | 2.61 / 2.40 | 0 | 0 (0) | 2.90 / 3.00 | 0 / 0 % | - / - | 1 / 0 of 30 |
| ffdT | 30 (4) | no mark | 100 / 100 % | 0.11 | 2.87 / 2.57 | 0 | 0 (0) | 2.98 / 3.10 | 0 / 0 % | - / - | 1 / 0 of 30 |

### w30R (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | no mark | 100 / 100 % | 0.24 | 2.73 / 1.38 | 11 | 0 (0) | 2.85 / 3.02 | 0 / 0 % | - / - | 0 / 0 of 30 |
| ffd0 | 30 (4) | no mark | 4 / 100 % | 1.55 | 1.43 / 1.36 | 26 | 0 (0) | 2.81 / 3.00 | 0 / 0 % | - / - | 0 / 15 of 30 |
| vffT | 30 (4) | no mark | 100 / 100 % | 0.42 | 2.55 / 1.36 | 5 | 0 (0) | 2.85 / 3.00 | 0 / 0 % | - / - | 7 / 0 of 30 |
| ffdT | 30 (4) | no mark | 100 / 100 % | 0.18 | 2.74 / 1.38 | 9 | 0 (0) | 2.93 / 3.06 | 0 / 0 % | - / - | 9 / 0 of 30 |

### wa (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | 0/30 [0.0, 11.4] | 1 / 10 % | 24.61 | 1.15 / 0.80 | 26 | 26 (26) | 27.61 / 29.51 | 33 / 44 % | 0.02 / 0.00 | 0 / 0 of 30 |
| vffT | 30 (4) | 0/30 [0.0, 11.4] | 1 / 36 % | 24.59 | 1.20 / 0.81 | 26 | 26 (26) | 27.60 / 29.51 | 32 / 44 % | 0.08 / 0.04 | 2 / 0 of 30 |
| ffdT | 30 (4) | 0/30 [0.0, 11.4] | 1 / 35 % | 24.60 | 0.93 / 0.81 | 26 | 26 (26) | 27.60 / 29.51 | 32 / 44 % | 0.04 / 0.03 | 2 / 0 of 30 |

### waR (ff)

| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cur | 30 (4) | 0/30 [0.0, 11.4] | 50 / 54 % | 1.29 | 2.66 / 1.37 | 10 | 0 (0) | 4.51 / 29.51 | 0 / 18 % | 0.10 / 0.02 | 0 / 0 of 30 |
| vffT | 30 (4) | 13/30 [27.4, 60.8] | 90 / 100 % | 0.66 | 2.54 / 1.41 | 4 | 1 (0) | 3.80 / 29.51 | 0 / 37 % | 0.18 / 0.09 | 25 / 0 of 30 |
| ffdT | 30 (4) | 10/30 [19.2, 51.2] | 85 / 99 % | 0.89 | 2.44 / 1.38 | 7 | 1 (0) | 3.90 / 29.51 | 0 / 37 % | 0.19 / 0.09 | 25 / 1 of 30 |

## 4 Robustness: drag, latency, tail draft

Airborne draws only (52 of 60):

| Course, law | Pass | Drag within +/- 30 % of 0.10 | Latency under 95 ms / 95 ms and over |
|---|---|---|---|
| a vffT | 3/52 | 2/45, 21 under 2.0 m | 0/22, 3/30 |
| b10 vffT | 12/52 | 9/45, 13 under 2.0 m | 6/22, 6/30 |
| b10 ffdT | 9/52 | 7/45 | 4/22, 5/30 |
| b15 any | 0/52 | 0/45 | 0 |
| a vffTR (rear) | 14/35 | 13/31 | 8/14, 6/21 |
| b10 vffTR | 24/35 | 22/31 | 10/14, 14/21 |

A 30 % drag error does not change the picture, and shorter latency does not buy passes without the rear sensor. With it latency under 95 ms helps a (8/14 against 6/21), not b10.

Tail draft and the person standing still (`mc` draws, course a), by north draft wN toward the person: counts of draws with closest approach under 2.0 m / keep-out landing / pass:

| Law | wN < 0 (56) | 0 to 0.05 (17) | 0.05 to 0.10 (19) | 0.10 to 0.15 (12) | 0.15 and up (12) |
|---|---|---|---|---|---|
| cur | 6 / 2 / 0 | 2 / 2 / 0 | 4 / 2 / 0 | 4 / 2 / 0 | 11 / 7 / 0 |
| vffT | 10 / 8 / 8 | 5 / 2 / 2 | 9 / 4 / 0 | 11 / 3 / 0 | 12 / 10 / 0 |
| ffdT | 9 / 9 / 2 | 6 / 2 / 0 | 9 / 4 / 0 | 11 / 3 / 0 | 12 / 11 / 0 |

Feed-forward makes the tail-draft case worse at 0.05 m/s and up without a rear sensor (section 3, w15 and w30: 26 of 26 flying draws land at the
keep-out for every law, feed-forward or not, so it makes no difference there; on course a it moves the 0.10 to 0.15 bin from 4 to 11 of 12 under 2.0 m).
With the rear sensor (w15R, w30R) no draw lands; cur, vffT and ffdT hold 100 % in band at the median, but w30R still has 11, 5, 9 of 26 under 2.0 m. ffd0 with a rear
sensor is under 2.0 m in 26 of 26 at both drafts: at stock gains the drag lean pushes it in. Draft walk (wa): every law lands at the keep-out without
the rear sensor; with it (waR) cur 0/30, vffT 13/30, ffdT 10/30.

## 5 What limits each mark

| Case | Binding cause | Evidence (sim) |
|---|---|---|
| a, b10, stop and stand | no backward motion. The aircraft stops close (2.3 to 2.6 m) and may not back up, so it sits out of the band for the whole stand. vision `no_blind_reverse` and the shield's rear rule | rear sensor alone: a 3/60 to 14/40, b10 12/60 to 24/40. Oracle speed without it 7/40; with it 22/40; plus no crouch hold 27/40; plus no front cap and clamp 20 29/40 |
| a, b10, walk start | delay. Gap opens 0.5 to 0.9 m from camera, filter, the 5 rad/s ANGLE loop and the clamp; `crouch_onset` forward hold acts in 10 to 12 % (cur) or 3 to 4 % (vffT, ffdT) of walking time on a and b10 | the crouch hold off (ffdTf) 2/40 on a against 1/60 with it, not resolved; oracle + rear + no crouch 27/40 |
| b15 | the shield front cap. No return means the guaranteed range, 1.70 m at this light, v_max 1.73 m/s (calc); with the drag slope the aircraft settles at 1.43 m/s (calc 1.43, sim 1.43). It cannot stay with 1.5 m/s, for any law or clamp | cap acts in 0.42 to 0.56 of walking time; clamp 20 alone 0/60; cap off (ffdT20n) p95 1.9 m against 6.1 m, 39 % in band, still 0/30 |
| c, d (jog, run) | the same cap (top speed 1.43 to 1.56 m/s), then range loss. With the cap off and 20 deg the top speed is 2.8 to 3.4 m/s and the run is still lost | ffdT20n d3 max gap 19 m against 24 m; needed 4.0 m/s is over the 20 deg trim speed at drag over about 0.115 N per m/s (calc) |
| keep-out 1.5 m | not the limit on the band; the 1.2 m landing is the failure route in tail drafts | section 4 |
| camera range 2.4 m for faces | not exercised: no face is read in this SIL; at a 3.0 to 2.8 m set point the face is out of range in every law | not simulated |
| drag (12 deg trim at 2.6 m/s) | not reached: the shield caps the aircraft at 1.43 m/s, 6.5 deg of trim | section 3, cap share |

 The oracle rows say how far information can take it: with perfect speed, rear sensor
and every other limit lifted, 29/40 on a (72 %), not 90 % of draws.

## 6 Braking

Aircraft speed when the person stops dead is only what the shield allows (cur 1.2 to 1.4 m/s, ffdT20n 1.8 to 2.4 m/s), so the tables above do not
give a braking distance. `brake.m` is a separate scripted test (no follow law, no person, front cap off, clamp 20): nose 20 deg down to v0, then nose up.

| v0, drag N per m/s | 12 deg: m / s | 16 deg | 20 deg | 12 deg, only 1.0 s of nose-up (`reverse_brake_s`) |
|---|---|---|---|---|
| 2.5, 0.05 | 1.92 / 1.32 | 1.67 / 1.18 | 1.53 / 1.10 | 2.24 / 2.54 |
| 2.5, 0.10 | 1.52 / 1.06 | 1.36 / 0.96 | 1.27 / 0.92 | 1.52 / 1.06 |
| 4.0, 0.05 | 3.63 / 1.76 | 3.11 / 1.52 | 2.79 / 1.38 | 5.70 / 5.64 |
| 4.0, 0.10 | 2.68 / 1.32 | 2.41 / 1.20 | 2.23 / 1.12 | 2.91 / 2.12 |
| 2.5, 0.15 | 1.26 | 1.15 | 1.08 | 1.26 |

4.0 m/s was not reached at 0.15 N per m/s (top 3.1 m/s at 20 deg). The delay before the nose moves is not in the table: latency 0.05 to 0.14 s, the vt filter
about 0.2 s and the ANGLE loop about 0.2 s, 0.4 to 0.5 s in all (est): 1.0 to 1.3 m at 2.5 m/s, 1.6 to 2.0 m at 4.0. The person travels 0.8 and 2.0 m while
stopping at 4 m/s^2 (calc). Closing distance (delay + brake - person), drag 0.05 to 0.10, 12 to 20 deg (est):
- 2.5 m/s: 1.5 to 2.4 m, leaving 0.6 to 1.5 m from a 3 m gap and 2.6 to 3.5 m from 5 m.
- 4.0 m/s: 1.8 to 3.6 m, leaving less than 1.2 m (or contact) from 3 m and 1.4 to 3.2 m from 5 m.
At a 3 m gap a held 2.5 or 4.0 m/s breaks the 2.0 m floor on a dead stop; 5 m keeps 2.0 m at 2.5 m/s but not always at 4.0. The shield as compiled
prevents reaching these speeds. The 1.0 s `reverse_brake_s` limit costs about 2 m at 4.0 m/s and 0.05 N per m/s with 12 deg.

## 7 Stability (linear, `ff_margin.m`, worst corner `margin_corners.m`; not a proof of stability of the limits)

Worst corner: latency 45 to 150 ms, drag 0.05 to 0.15, mass 125 to 131 g, rate lag 20 to 40 ms, flow scale -10 to +10 %, range noise 0.06 to 0.09 m:

| Law | Phase margin deg | Gain margin dB | Disk margin (S - T half circle) | Delay margin s |
|---|---|---|---|---|
| cur | 35.6 | 7.4 | 0.58 | 0.41 |
| vff0 | 44.2 | 14.1 | 0.80 | 0.57 |
| ffd0 | 43.7 | 14.2 | 0.78 | 0.54 |
| vffT | 38.9 | 7.1 | 0.58 | 0.24 |
| ffdT | 38.0 | 6.1 (5.9 at 0.04 m range noise) | 0.51 | 0.20 |

Nominal (57.5 ms, drag 0.10): cur 59.0 deg 10.7 dB; vffT 52.2 / 8.9; ffdT 51.8 / 7.7. Full table `margins.csv`. Stage 3 laws with est 0 (the stock filter's rdot plus flow
speed, the naive version of the request) lost all margin at the gains that helped the band, because the two paths carry different lags; they were not admitted.
Standing command noise 1.7 deg rms (cur), 1.9 (vffT), 1.7 (ffdT).

Probe check (`probe.csv`, +/- 2.5 deg sine on the pitch stick, rear sensor fitted, deadband off, draw 0): between 2.5 and 4 rad/s the SIL is within 0.14 in magnitude and
6 deg of the model for vffT and ffdT (crossover about 2.7 and 3.2), 2 to 10 deg for cur at 2.5 to 4. Below 1.5 rad/s it does not agree (25 to 60 deg):
the person stands, the shield and the rear rule are active and the sine drives the range to its limits. A single-axis, small-signal model; it holds near the crossover only.

## 8 Product change, as a description only (nothing edited)

Not recommended while no rear sensor is fitted. If one is:
1. `vision/maixcam/uart_link.py`: keep a (t, vx, vy) history beside `attitude_history`, stamped t = (clock_ms - offset) / 1000 (offset as for the ToF
   frames), only when ST_FLOW_VALID, the samples moved back 40 ms (the 4 Hz flow low-pass).
2. `vision/pursuit/control.py`: own travel s(t) by trapezoid, a second TargetKF on range + s (pos_std 1, h_std the range std, h_accel_std 3.0), vt its rate,
   vn the newest speed along the bearing; pitch target = 15 db(e) + 15 (vt - vn), set point 2.8 m; fall back to the stock law when flow is stale over 0.3 s.
3. Not part of it: clamp changes, the shield cap (SAF-17: own speed against a receding person is its own question, the owner's decision), any drag lean.
4. Separate finding to act on first: the MaixCAM app will not take off at a frame age of about 142 ms or more; the latency budget is 45 to 70 ms (est).
The margin rule and the 2.0 m floor in REQUIREMENTS MIS-01 both stand in the way of adopting this: it passes the first and fails the second.

## 9 What is unverified

- Every plant number is (est) or (CFD); the aircraft does not exist. Rates are conditional on the draws and on one person model (1.5 m/s^2 walk, one height, no arm
  swing, no occlusion, no second person). Rear sensor rows assume it works; it is not in the order.
- The go curve only, no gust, no flow dropout over 0.2 s, no wall, no correlated faults, no face or identity logic, linear drag, one air density. CFD k(V) is
  applied as a scale on the jog and run runs only, over the whole run including the stop.
- Only 12 to 13 tuning draws; the ranking of laws near the top is not resolved, and vffT was picked by one rule. Report intervals are sampling only.
- The oracle and n rows use switches and truth that no product has. Probe check only near crossover.
- `waR` and `w30R` rely on the SIL's rear sensor model.

## 10 Not done

Monte Carlo resume: 184 draws x 32 cases at 1.6 s a run (mean of the record) is about 40 min on four workers, over the 30 min limit, so it was not started. t2 and the 24-draw
tuning set were not used. No figure made. Wall time from the first file to the last run about 2 h 15 min (14:55 to 17:10), plus this writing.

## 11 Files

`COURSES.md`, `FROZEN_AT.txt`; `ff_course.m`, `ff_params.m`, `ff_run.m`, `ff_worker.m`, `run_ff.sh`, `maixcam_reset.m`, `maixcam_step.m` (shadow the parent's by path
order), `ff_sim.py`, `ff_law.py`, `mk_control.py` and generated `control_ff.py`, `build_lib.sh` and `lib/libfcsil_ff.dylib` (md5 11984c9f91486c583195fdf10fefbd9b);
`mk_tune1.py` to `mk_tune3.py`, `mk_tune4.m`, `mk_report.py`, `laws_*.json`, `tune*.csv`, `report.csv`; `ff_margin.m`, `margin_corners.m`, `ff_margin_at.m`, `report_margins.m`,
`margins.csv`, `probe.csv`, `brake.m`, `brake.csv`; `agg.py`, `make_tables.py`, `tables.md`, `summary.csv`; `runs/*.csv`; `smoke.m`, `eqv.m`, `trace.m`, `try_margin.m`, `try2.m` (checks).
Cache and logs stay in the scratch folder. Rerun: `run_ff.sh 4 report.csv CACHE_ROOT` (resumable; `touch STOP` ends it).

## 12 Deviations from COURSES.md

The pass uses s11's own rule (geometry in band, closest approach over the whole window, no touchdown), not "under 2.0 m while airborne". A zero-length turn in
`ff_params.m` was corrected after the smoke test to match s11 bit for bit. Report sizes: 60 draws on a, b10, b15; 40 on c, d and the rear rows; 30 on w, wa
and the n rows; 116 on the `mc` condition (a). Course a was not extended to draws 61 to 116 in the `ff` condition. Tuning draws 301 to 313, t1 only.
The drag sweep at fixed +/- 30 % was not run as a separate set: section 4 uses the draws inside that band. The delay margin, not only the phase margin, should be
read: it is what feed-forward gives up.
