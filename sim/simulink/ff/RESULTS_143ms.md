# The 143 ms take-off fault: cause, margin, effect on the numbers quoted on 30 Nov 2026

Simulation and reading of code. Nothing edited. `latency.m`, `latency.csv` (213 runs: 25 latencies, 3 seeds, ARM cycled or not, 4 ARM phases), `latmode.txt`, `lat140.md`.

## Cause: the 150 ms frame-age rule counts the hold time, and it acts twice before the aircraft is up

1. The companion's clock for a command's frame is age when sent (t_ms - exposure_ms, `pursuit_link.h:522`, set in `main_companion.cpp` read_command) plus `age_s_`, time since the
   command arrived, +20 ms every pass with no new command (`companion.cpp:333`). `frame_stale_` is true when that sum exceeds 0.150 s (`companion.cpp:340`).
2. Commands come every 33 ms and the companion runs every 20 ms, so every command is kept for one extra pass (and two after a lost one): the sum passes 150 ms at an age
   when sent over 130 ms. Measured (sim, all 25 latencies): no stale pass at age 130 or less (latency 143 ms or less), then 12 % of passes at 144 ms, 19 % at 145, 29 % at 146, 39 % from 147 to 160 ms (13 of
   33 passes), 72 % at 165, all at 170.
3. Two gates read it, both on the ground:
   - Edge: `companion.cpp:373` refuses the ARM edge with FRAME_STALE (reason 12) on a stale pass, and `:386-392` goes to IDLE and holds the disarm until ARM is cycled. From 147 ms every
     run refuses the first edge; from 144 to 146 ms the pass at the edge decides (refused in 2 of 3 seeds at 144, 145 and 146 ms).
   - Ramp: an edge that is accepted starts TAKEOFF, then a stale pass makes `fs` true (`:343`), the branch at `:449` sets HOLD on the floor, HOLD finds no valid height and `lost_range()` (`:352`) ends in BLIND_LAND, GROUNDED,
     reason 23. At 145 ms: TAKEOFF at 3.08 s, GROUNDED at 3.24 s; ramp never starts (it has a 1.0 s delay, then about 2 s).
4. A second ARM cycle does not get past 144 ms (sim): either edge refusal or the ramp ends it. The app's own check (age over 150 ms, `maixcam/main.py:239`) plays no part under 165 ms: the age when sent is 128 at 140 ms, 133 at 145, 148 at 160 ms.

## Real product behaviour or harness artefact

- **Real.** The gate, timer and thresholds are the product's companion code, running unmodified. SAF-19 ("a command whose camera frame is more than 150 ms old") is applied to the age at use, which the hold time is part of.
  The harness supplies the 33 ms frame, the 20 ms pass, the UART and the age when sent. Different real frame or pass periods move the threshold by at most a pass.
- **Artefact, small:** latency is one constant per run plus +/- 2 ms. Real latency varies, so the edge would be smeared and an isolated stale pass in the 3 s ramp would be likelier. The 35 ms capture latency in the stamp
  is (est), and T_tail 14 ms (UART, pass wait, MSP) is after the age is taken.
- A lost command holds the old one 33 ms longer, so the rule trips at an age when sent of about 97 ms, latency about 110 ms (calc, not run), which HOLDs in flight rather than refusing.

## True margin

Usable exposure-to-motor latency in this build is 143 ms; the largest age when sent is 130 ms. The (est) budget is 45 to 70 ms exposure to motor, 31 to 56 ms when sent, so the margin is 73 to 98 ms
(calc) at constant latency, or 40 to 65 ms if one command is lost (calc). Not a problem for the budgeted path; it is a problem for the 150 ms edge this study drew.

## Effect on the numbers

Lost draws: 8 of 60, 5 of 40, 4 of 30 (those with latency of 143.1 ms or more). Every pass rate in RESULTS_ff.md counts them as a fail. Draws 1 to 116 of the `mc` condition and all of `mc/RESULTS_mc.md` have latency 45 to 70 ms and
are not affected. Rerun with those draws at 140 ms (all 8 or 5 fly): the passes change by 0 to 2 (a vffTR 14 to 15, b10 vffTR 24 to 26, b10 ffdT 9 to 10, ffdTR 7 to 8);
counts of draws under 2.0 m rise by 0 to 7 (the lost draws cannot drop under 2.0 m while on the floor). The ordering of laws does not change. Full table: `lat140.md`, below.
RESULTS_range.md used airborne draws, so its rates do not move by definition; its 4 of 20 lost draws were not rerun.

| Reading | Effect |
|---|---|
| over airborne draws, RESULTS_ff | vffT a 3/52, b10 12/52, b15 0/52; ffdT 1/52, 9/52, 0/52; rates rise by about 1/8; none reaches 90 % |
| "Under 2.0 m" on a | 13/60 becomes 13/52 (cur), 23/52 (vffT); with 140 ms 16/60 and 26/60 |

## Proposal (one, with reason; no edit made)

Keep the 150 ms rule. Two cheap corrections to consider, both the owner's call: (1) state the real limit in SAF-19 and the interlock: latency such that age when sent plus one pass stays under 150 ms, i.e. 130 ms when sent at the 50 Hz loop, and
show the refusal (reason 12) on the status light; (2) a stale pass during the take-off dwell should abort with the existing TAKEOFF_ABORTED reason instead of taking the HOLD, then range-lost, path (the outcome is the
same: on the floor). Reason for touching nothing else: the rule is correct, and widening it would hide a slow camera.

## Table

| Course | Law | As quoted | Airborne draws only | Lost draws at 140 ms | Under 2.0 m quoted | airborne | with 140 ms | Lost draws airborne at 140 ms |
|---|---|---|---|---|---|---|---|---|
| a | cur | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 13/60 | 13/52 | 16/60 | 8 of 8 |
| a | vff0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 27/60 | 27/52 | 30/60 | 8 of 8 |
| a | ffd0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 44/60 | 44/52 | 51/60 | 8 of 8 |
| a | vffT | 3/60 [2, 14] | 3/52 [2, 16] | 3/60 [2, 14] | 23/60 | 23/52 | 26/60 | 8 of 8 |
| a | ffdT | 1/60 [0, 9] | 1/52 [0, 10] | 1/60 [0, 9] | 25/60 | 25/52 | 28/60 | 8 of 8 |
| a | ffdT16 | 1/60 [0, 9] | 1/52 [0, 10] | 1/60 [0, 9] | 26/60 | 26/52 | 29/60 | 8 of 8 |
| a | ffdT20 | 1/60 [0, 9] | 1/52 [0, 10] | 1/60 [0, 9] | 26/60 | 26/52 | 29/60 | 8 of 8 |
| a | curR | 0/40 [0, 9] | 0/35 [0, 10] | 0/40 [0, 9] | 2/40 | 2/35 | 2/40 | 5 of 5 |
| a | vffTR | 14/40 [22, 50] | 14/35 [26, 56] | 15/40 [24, 53] | 0/40 | 0/35 | 0/40 | 5 of 5 |
| a | ffdTR | 7/40 [9, 32] | 7/35 [10, 36] | 8/40 [10, 35] | 1/40 | 1/35 | 1/40 | 5 of 5 |
| b10 | cur | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 7/60 | 7/52 | 9/60 | 8 of 8 |
| b10 | vff0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 18/60 | 18/52 | 21/60 | 8 of 8 |
| b10 | ffd0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 25/60 | 25/52 | 30/60 | 8 of 8 |
| b10 | vffT | 12/60 [12, 32] | 12/52 [14, 36] | 12/60 [12, 32] | 14/60 | 14/52 | 17/60 | 8 of 8 |
| b10 | ffdT | 9/60 [8, 26] | 9/52 [9, 30] | 10/60 [9, 28] | 15/60 | 15/52 | 18/60 | 8 of 8 |
| b10 | ffdT16 | 9/60 [8, 26] | 9/52 [9, 30] | 10/60 [9, 28] | 15/60 | 15/52 | 18/60 | 8 of 8 |
| b10 | ffdT20 | 11/60 [11, 30] | 11/52 [12, 34] | 11/60 [11, 30] | 15/60 | 15/52 | 18/60 | 8 of 8 |
| b10 | curR | 0/40 [0, 9] | 0/35 [0, 10] | 0/40 [0, 9] | 0/40 | 0/35 | 0/40 | 5 of 5 |
| b10 | vffTR | 24/40 [45, 74] | 24/35 [52, 81] | 26/40 [50, 78] | 1/40 | 1/35 | 1/40 | 5 of 5 |
| b10 | ffdTR | 9/40 [12, 38] | 9/35 [14, 42] | 9/40 [12, 38] | 1/40 | 1/35 | 1/40 | 5 of 5 |
| b15 | cur | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 6/60 | 6/52 | 7/60 | 8 of 8 |
| b15 | vff0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 14/60 | 14/52 | 15/60 | 8 of 8 |
| b15 | ffd0 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 18/60 | 18/52 | 19/60 | 8 of 8 |
| b15 | vffT | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 9/60 | 9/52 | 10/60 | 8 of 8 |
| b15 | ffdT | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 8/60 | 8/52 | 9/60 | 8 of 8 |
| b15 | ffdT16 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 10/60 | 10/52 | 11/60 | 8 of 8 |
| b15 | ffdT20 | 0/60 [0, 6] | 0/52 [0, 7] | 0/60 [0, 6] | 8/60 | 8/52 | 9/60 | 8 of 8 |
| b15 | curR | 0/40 [0, 9] | 0/35 [0, 10] | 0/40 [0, 9] | 0/40 | 0/35 | 0/40 | 5 of 5 |
| b15 | vffTR | 0/40 [0, 9] | 0/35 [0, 10] | 0/40 [0, 9] | 0/40 | 0/35 | 0/40 | 5 of 5 |
| b15 | ffdTR | 0/40 [0, 9] | 0/35 [0, 10] | 0/40 [0, 9] | 0/40 | 0/35 | 0/40 | 5 of 5 |
