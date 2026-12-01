# Front range study: design, written before any run of it (30 Nov 2026)

Courses as frozen in COURSES.md. c3, d3 start at 3 m with set points 2.8 and 3.0; c5, d5 start at 5 m with set points 4.0 and 5.0. a, b10, b15 keep the
law's own set point (cur 3.0, vffT 2.8). Laws cur and vffT as they are, nothing tuned. Draws 1 to 20 screen, 21 to 40 confirm. Condition ff.
Hypothetical sensor (est, no part): guaranteed range G for dark clothing in every zone at any ambient; typical range kept in the present ratio
(2.60 / 1.70 of G); 45 deg, 4x4, 30 Hz, noise and floor rules unchanged. G 1.7 is the present code untouched.
Shield a and T, with follow clamp: (2.0, 12 deg), (3.0, 16), (3.5, 20), each at T 0.35 and 0.25 s.
The full grid with 2 laws, 2 rear states and 11 course cells is 26400 runs at 20 draws, over the 2 h limit. Reduced, before seeing a result:
 S1 all 30 shield cells, vffT with rear sensor, on b15, c3 (3.0), c5 (5.0).
 S2 five cells, the other three law and rear states, same three course cells.
 S3 the present cell and the 6 best S1 cells, vffT rear, on the other 8 course cells.
 S4 the 6 best cells, draws 21 to 40, all 11 course cells.
Best = largest share of S1 draws held, mean over the three course cells; ties by smaller median gap.
"Held" for jog and run (a working definition, not a requirement): airborne draw, largest gap at most set point + 3.0 m, closest at least 2.0 m,
no landing, no touchdown, box lost under 2 % of frames. b15: the 90 % mark. First cell that holds: 90 % of airborne draws.
W wall check: scripted charge at a dark wall (17 %) from 12 m at the cell's clamp, draws 1 to 8: clearance 0.35 m or more (SAF-17).

Amended 17:36 after about a third of S1 (rate 0.8 runs per s): S2 cut to 3 cells, S3 to the present cell and 4 best, S4 to b15, c3 (3.0), c5 (5.0), a, d3 (3.0), d5 (5.0)
for 6 cells. S5 added, diagnosis only, because S1 b15 shows the cap gone at G 3 m and the gap still open: the crouch-onset hold and the
posture rule off, on b15, c3 (3.0), c5 (5.0), d5 (5.0), for three cells. They are safety rules; nothing proposes removing them.
17:50: S5 gains G4_a3p5; S6 adds the true person speed (oracle) on G6 a 3.5 to S5's switches.
18:11, after S5: S7 (both vision rules off, diagnosis): G 3 and 4 at all three a, clamp pairs (T 0.35) and G 6 at 3.5, rear fitted, c3 and d3 (3.0); G 4 at a 3.0 and 3.5 with no
rear on c3, c5. S8: crouch hold off only. S9: posture rule off only (G 4 a 3.0, rear, b15, c3). Draws 1 to 20. Not a proposal to remove either rule.
