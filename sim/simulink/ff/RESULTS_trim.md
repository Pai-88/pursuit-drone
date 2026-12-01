# Draft trim with no rear sensor: results, 1 December 2026 (sim)

Design and marks: `TRIM_DESIGN.md`, frozen before any run. 1,920 flights, draws 501 to 540, then 400 with a biased flow speed. Tables: `tables_trim.md`.
Study only: `firmware/` and `vision/` are unchanged. The patch is `trim_src/trim.patch`. Simulation, nothing built or measured.

| Mark | Result |
|---|---|
| 1. w15, w30 landings 4 of 40 or fewer | Met: 1 of 40 each, both laws (as shipped: 39). The one is draw 526, a take-off abort, not traced |
| 2. Tail contact with a wall behind | Met: 0 |
| 3. Backward speed p95 0.15 m/s or less | Met: 0.118 m/s at most (as shipped 0.105) |
| 4. Person reaches the aircraft in no more draws | **Not met**: 25 against 21 (cur), 26 against 20 (vffT). In 4 of 4 and 5 of 6 extra draws the shipped rules had landed it before the person walked |
| 5. a, b10: more passes, no more draws under 2.0 m | vffT met: a 2 to 9, b10 6 to 28 of 40, under 2.0 m 20 to 0 and 17 to 0. **cur not met**: 0 passes either way |

So not all marks hold, and it is not put forward as it stands. vffT b10 at 28 of 40 is 70 %, not MIS-01's 90 % of draws. In a 0.30 m/s draft T holds off the landing but sits close: in band about 10 % of the time.
V (vision rule off, shield as shipped) changes the drafts hardly at all; on the walks it cuts landings. The trim is what holds a draft.

Biased flow, 20 draws a cell, vffT (run although marks 4 and 5 did not all hold, because it is the main danger of the idea). The design said -0.05 and -0.10; the bias is applied so that the aircraft believes
it stands while it backs up (forward speed reads 0.05 or 0.10 m/s high).

| Bias | Landed, w30_B | Fastest backward, all courses | Least tail clearance, q_B (1.5 m wall) | Tail contact | b10 passes |
|---|---|---|---|---|---|
| 0.05 m/s, shipped | 19 | 0.170 | 1.01 m | 0 | 2 |
| 0.05 m/s, trim | 0 | 0.170 | 1.01 m | 0 | 10 |
| 0.10 m/s, shipped | 19 | 0.199 | 0.78 m | 0 | 6 |
| 0.10 m/s, trim | 0 | 0.205 | 0.73 m | 0 | 10 |

At 0.10 m/s the trim backs up at up to 0.158 m/s in the standing cases (shipped 0.039) and 0.193 on course a (0.113), over mark 3's figure. No tail contact in these lengths of run; a longer run was not made.
