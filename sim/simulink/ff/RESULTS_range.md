# Front range and the running-follow limit: results, 30 Nov 2026

Simulation only, on an estimated plant, one person model, go thrust curve. Design and cuts: `RANGE_DESIGN.md`. Laws `cur` and `vffT` (RESULTS_ff.md), nothing
tuned. The sensor is hypothetical (est), no part chosen. All shares are over airborne draws (16 of draws 1 to 20, 19 of 21 to 40; the rest are the
143 ms latency draws that never take off). `lib/libfcsil_rg.dylib` is a copy of the companion with the guaranteed range, shield a and T and the clamp as run-time values; at
defaults it repeats the s11 record to every printed digit (draws 0, 1, 8). `firmware/`, `vision/`, `sim/deploy_sil` unedited.

## 0 Reading

| Question | Answer (sim) |
|---|---|
| Does a longer front range fix running? | No, not by itself. In every cell S1 to S4 (G to 8 m, a to 3.5, clamp to 20 deg, rear fitted) jog is held in at most 1/16 and run in 0. Walk 1.5 m/s: 0/16 and 0/19 |
| Does it remove the shield cap? | Yes. Cap share at 1.5 m/s falls from 0.46 to 0.01 at G 3 m and no further gain beyond 3 m. Top speed 1.5 to 2.0 (12 deg), 2.6 (16 deg), 3.1 m/s (20 deg); the clamp then sets it |
| What limits it next? | The vision crouch-onset hold and the posture rule (box range over 1.3 x ground range): "no forward pitch". They act in 10 to 17 % and 12 to 15 % of walking time at 1.5 m/s and more in jog. The trigger is a box-range rise of 1.6 m/s, which a runner starting always makes |
| First cell that holds c3 (2.5 m/s, 3 m) | Only with BOTH rules off (S5, S7, diagnosis): G 4 m, a 3.0, T 0.35, clamp 16, rear fitted, vffT: 15/16, gap 4.8 m, one draw under 2.0 m. G 3 m with a 3.5, clamp 20: 15/16; G 3, a 3.0: 13/16; a 2.0, clamp 12: 3/16 and 5/16. One rule off is not enough: crouch off 7/16, posture off 1/16 |
| First cell that holds d3 (4.0 m/s, 3 m) | None. Best 5/16 (G 4, a 3.5, clamp 20, both rules off): gap 6.2 m median, 3/16 under 2.0 m. At 5 m d5: 3/16 by the same definition. With the true person speed (oracle) as well: d5 13/16 |
| c5 (2.5 m/s, 5 m) | Both rules off: 6/16 (a 3.0, 16 deg), 10/16 (a 3.5, 20 deg). Oracle: 15/16 |
| b15 | 0/16 in every product-like cell; best 1/16 with both rules off, 3/16 with the oracle. The walk start (gap 3.8 m against a 3.5 m band edge) is the binding part |
| Rear sensor | Needed. Both rules off, no rear: c3 9/16 (a 3.0) and 8/16 (a 3.5) against 15/16, with 7 of 16 keep-out landings (c5 7 and 11 of 16). Law cur does not hold jog or run in any cell |
| a, b10 | No gain from range, and the screened cells are not better: a 5/16 (present cell) against 1/16, b10 9/16 against 4/16; min range median rises 2.62 to 2.84, so the aircraft stops a little further out. Draws 21 to 40: a 3/19 in every cell (present cell not rerun there) |

**Is there an achievable configuration?** For run at 4.0 m/s: no, none found. For jog at 2.5 m/s at 3 m: in this simulation one exists on paper (about 4 m guaranteed range on
dark clothing, shield a 3.0, clamp 16, a rear sensor, vffT), but only with the crouch-onset and posture rules switched off. Those are safety rules against walking
into a person who has sat, crouched or fallen, so it is not a configuration to fly. The real next question is
whether those two rules can be reworked to tell a runner from a crouch (not studied). Nothing here is a requirement met: c and d have no pass mark, "held" is this study's
working definition (gap at most set point + 3.0 m, never under 2.0 m, no landing or touchdown, box lost under 2 %).

## 1 Cells and course results

Cells: G m guaranteed range, shield a (m/s^2), T (s), matched clamp (deg). S1 vffT, rear fitted, draws 1 to 20. Full tables below and in `summary_range.csv`; "held" for c, d, "pass of the 90 % mark" for a, b10, b15.
S1 and S3 pass shares and gaps in short (vffT, rear, set point 3.0 for c3 and d3, 5.0 for c5 and d5):

| Cell | b15 | c3 held, gap med m | c5 held, gap | d3 | d5 |
|---|---|---|---|---|---|
| present: G 1.7, a 2.0, T 0.35, 12 deg | 0/16 | 0/16, 19.2 | 0/16, 22.5 | 0/16, 24.0 | 0/16, 26.6 |
| G 3, a 3.5, T 0.35, 20 deg | 0/16 | 0/16, 11.6 | 1/16, 14.8 | 0/16, 17.0 | 0/16, 22.7 |
| G 4, a 3.5, T 0.25, 20 deg | 0/16 | 0/16, 10.1 | 0/16, 15.8 | 0/16, 18.0 | 0/16, 20.3 |
| G 6, a 3.5, T 0.25, 20 deg | 0/16 | 0/16, 10.4 | 0/16, 16.1 | 0/16, 17.7 | 0/16, 20.3 |

c3 at 2.8 m, c5 at 4.0, d3 at 2.8, d5 at 4.0: 0 or 1 of 16 held in each of the five cells, like the table. G 6 and 8 m give nearly the same numbers as each other and no better ones than 4 m (a person at 3 to 5 m is already measured).
Six best S1 cells by the stated rule are ties at zero or one held draw (order then set by gap): all a 3.5 / clamp 20, G 3 to 8. Confirmation on draws 21 to 40
(S4): c3 0/19, c5 0 or 1/19, d3 0/19, d5 0/19, b15 0/19, a 3/19 in every one of the six. The fresh draws do not change the screen's reading.

## 2 Shield a, T against what the SIL brakes

Braking from `brake.csv` (drag 0.05 to 0.10, scripted nose-up, flat start from 20 deg down). Formula: stop distance v T + v^2 / (2 a) in the shield, set against the SIL distance
plus 0.10 s for sensing and the pass (est):

| a, T, clamp | shield at 2.5 m/s | SIL + 0.10 s, low drag 0.05 | shield at 4.0 | SIL + 0.10 s, low drag |
|---|---|---|---|---|
| 2.0, 0.35, 12 | 2.44 | 2.17 | 5.40 | 4.03 |
| 2.0, 0.25, 12 | 2.19 | 2.17 | 5.00 | 4.03 |
| 3.0, 0.35, 16 | 1.92 | 1.92 | 4.07 | 3.51 |
| 3.0, 0.25, 16 | 1.67 | 1.92 (not covered) | 3.67 | 3.51 |
| 3.5, 0.35, 20 | 1.77 | 1.78 (marginal) | 3.69 | 3.19 |
| 3.5, 0.25, 20 | 1.52 | 1.78 (not covered) | 3.29 | 3.19 |

So at T 0.25 the a 3.0 and 3.5 cells claim more braking than the SIL gives at 2.5 m/s at low drag, and at T 0.35 a 3.5 has no margin. The wall check passes: a scripted
charge at a dark wall (17 %) from 12 m, draws 1 to 8, smallest clearance 0.80 m over all 30 cells (required 0.35 m; `wall.csv`), top speed to 4.1 m/s. It is one
wall, seen at the hypothetical sensor's typical range. No claim that a real aircraft brakes at these rates: Betaflight, motor and thrust limits are untested.

## 3 What a real front sensor would have to do (class, no part chosen, est)

- Guaranteed, not typical, range on 17 % reflectance (dark clothing) of 4 m at the brightest light the aircraft is allowed, per zone including the corners; 3 m is nearly
  enough for the cap with a 3.5, clamp 20; beyond 4 m nothing was gained at the 3 m set point, and 5 m set points need about the same 4 m to 6 m (10/16 either way).
  This sweep held G constant with ambient: the present kind loses half of it between dark and 5 klx, so a part whose stated minimum falls with light fails outdoors or
  near a window even if the dark figure is right.
- A no-return is counted at that figure, so the number that matters is the stated minimum at 30 Hz and the zone it holds for. Typical range plays no part in the shield.
- 45 deg or more of view, both axes, so the torso stays in view at 20 deg nose-down (the upper half of the view then sits a few degrees above level) and floor returns are maskable; enough rows that a person is
  apart from the floor at 3 to 5 m. Reported distances must reach 8.2 m or more (the zone word carries 13 bits of mm).
- 30 Hz or more, frame under 80 ms old, no more latency than the present sensor (the sweep held it). Must also keep the 1.5 m keep-out and 1.2 m behaviour.
- A measured person is braked against as if standing still. A longer range therefore buys less speed than the v_max formula says: at 3 m, a 2.0, T 0.35 about 1.65 m/s and
  a 3.5, T 0.25 about 2.1 m/s steady at 0.10 N per m/s (calc); 4.0 m/s needs the person near 5 m or the rule to know the person's own speed.
- A rear sensor is a condition, not an option, for any of it.

## 4 Limits

- Person: one model, one height, upright, no arm swing, sit, crouch, occlusion, second person or face. The two rules that bind were not tested against a real crouch, and the
  runs with them off have no crouch to catch. Cause of the posture trips at range (ground-plane range against box range at 5 m and lean) not traced.
- Plant: linear drag, scaled to CFD for jog and run; 20 deg lean, thrust headroom, height hold and flow at 3 to 4.7 m/s unmeasured. Braking unproven.
- Sensor: ideal at range (noise law unchanged, no multi-target, no sunlight); the ToF zone is not resolution-limited in the sim beyond the 4x4 rays. Typical range kept at
  the present ratio. No mass, power, mounting or price.
- Screen sizes: 16 airborne draws a cell: 15/16 is 72 to 99 % (Wilson). The S5 to S9 rows were added after seeing S1 and are diagnosis on draws 1 to 20, not confirmed on fresh draws.
- One draw (k common to several cells, smallest range 1.42 m with rear fitted) is under 2.0 m in most cells; not traced. The "held" definition ignores the 2.0 to 2.5 m band.
- Reduced from the 26400-run full grid (2 h limit): laws cur and the no-rear state were run at 3 cells, set points 2.8 and 4.0 only at five cells, and S4 without b10 or c, d at 2.8 and 4.0.

## 5 Full tables

### rs1 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 29 % | 8.5 / 36.5 | nan | 2.77 / 2.34 | 0 | 1 (0) | 1.48 | 0.46 |
| 1.7, 2, 0.25, 12 | vffT R | 0/16 | 32 % | 8.2 / 13.4 | nan | 2.76 / 2.43 | 0 | 0 (0) | 1.65 | 0.35 |
| 1.7, 3, 0.35, 16 | vffT R | 0/16 | 36 % | 6.3 / 35.9 | nan | 2.65 / 2.33 | 0 | 1 (0) | 1.73 | 0.41 |
| 1.7, 3, 0.25, 16 | vffT R | 0/16 | 47 % | 5.7 / 35.6 | nan | 2.57 / 2.20 | 0 | 1 (0) | 1.88 | 0.26 |
| 1.7, 3.5, 0.35, 20 | vffT R | 0/16 | 42 % | 5.6 / 35.8 | nan | 2.62 / 2.27 | 0 | 1 (0) | 1.86 | 0.39 |
| 1.7, 3.5, 0.25, 20 | vffT R | 0/16 | 53 % | 5.6 / 35.6 | nan | 2.55 / 2.18 | 0 | 1 (0) | 2.04 | 0.23 |
| 3, 2, 0.35, 12 | vffT R | 0/16 | 36 % | 7.2 / 36.3 | nan | 2.88 / 2.34 | 0 | 1 (0) | 2.03 | 0.01 |
| 3, 2, 0.25, 12 | vffT R | 0/16 | 37 % | 7.2 / 36.3 | nan | 2.86 / 2.35 | 0 | 1 (0) | 2.03 | 0.00 |
| 3, 3, 0.35, 16 | vffT R | 0/16 | 43 % | 5.6 / 12.9 | nan | 2.85 / 2.46 | 0 | 0 (0) | 2.43 | 0.01 |
| 3, 3, 0.25, 16 | vffT R | 0/16 | 42 % | 5.8 / 12.7 | nan | 2.83 / 2.39 | 0 | 0 (0) | 2.48 | 0.00 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 46 % | 5.4 / 35.6 | nan | 2.70 / 2.16 | 0 | 1 (0) | 2.66 | 0.01 |
| 3, 3.5, 0.25, 20 | vffT R | 0/16 | 46 % | 5.5 / 35.6 | nan | 2.82 / 2.49 | 0 | 1 (0) | 2.62 | 0.00 |
| 4, 2, 0.35, 12 | vffT R | 0/16 | 35 % | 7.5 / 36.2 | nan | 2.86 / 2.38 | 0 | 1 (0) | 2.02 | 0.00 |
| 4, 2, 0.25, 12 | vffT R | 0/16 | 36 % | 7.5 / 36.2 | nan | 2.86 / 2.35 | 0 | 1 (0) | 2.02 | 0.00 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 44 % | 6.0 / 12.7 | nan | 2.83 / 2.28 | 0 | 0 (0) | 2.44 | 0.00 |
| 4, 3, 0.25, 16 | vffT R | 0/16 | 43 % | 5.9 / 12.8 | nan | 2.83 / 2.32 | 0 | 0 (0) | 2.45 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 43 % | 5.6 / 35.6 | nan | 2.84 / 2.19 | 0 | 1 (0) | 2.64 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 45 % | 5.4 / 35.6 | nan | 2.71 / 2.50 | 0 | 1 (0) | 2.63 | 0.01 |
| 6, 2, 0.35, 12 | vffT R | 0/16 | 36 % | 7.4 / 36.4 | nan | 2.86 / 2.38 | 0 | 1 (0) | 2.04 | 0.00 |
| 6, 2, 0.25, 12 | vffT R | 0/16 | 36 % | 7.4 / 36.4 | nan | 2.86 / 2.35 | 0 | 1 (0) | 2.04 | 0.00 |
| 6, 3, 0.35, 16 | vffT R | 0/16 | 43 % | 6.0 / 12.8 | nan | 2.84 / 2.35 | 0 | 0 (0) | 2.44 | 0.00 |
| 6, 3, 0.25, 16 | vffT R | 0/16 | 42 % | 5.9 / 13.2 | nan | 2.83 / 2.32 | 0 | 0 (0) | 2.48 | 0.00 |
| 6, 3.5, 0.35, 20 | vffT R | 0/16 | 43 % | 5.6 / 35.6 | nan | 2.81 / 2.34 | 0 | 1 (0) | 2.63 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 46 % | 5.4 / 35.6 | nan | 2.74 / 2.50 | 0 | 1 (0) | 2.63 | 0.01 |
| 8, 2, 0.35, 12 | vffT R | 0/16 | 36 % | 7.4 / 36.4 | nan | 2.86 / 2.38 | 0 | 1 (0) | 2.04 | 0.00 |
| 8, 2, 0.25, 12 | vffT R | 0/16 | 36 % | 7.4 / 36.4 | nan | 2.86 / 2.35 | 0 | 1 (0) | 2.04 | 0.00 |
| 8, 3, 0.35, 16 | vffT R | 0/16 | 43 % | 6.0 / 12.8 | nan | 2.84 / 2.35 | 0 | 0 (0) | 2.44 | 0.00 |
| 8, 3, 0.25, 16 | vffT R | 0/16 | 42 % | 5.9 / 13.2 | nan | 2.83 / 2.32 | 0 | 0 (0) | 2.48 | 0.00 |
| 8, 3.5, 0.35, 20 | vffT R | 0/16 | 43 % | 5.6 / 35.6 | nan | 2.81 / 2.34 | 0 | 1 (0) | 2.63 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 0/16 | 46 % | 5.4 / 35.6 | nan | 2.74 / 2.50 | 0 | 1 (0) | 2.63 | 0.01 |

### rs1 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 30 % | 19.2 / 23.0 | 18.9 | 2.92 / 2.70 | 0 | 0 (0) | 1.47 | 0.41 |
| 1.7, 2, 0.25, 12 | vffT R | 0/16 | 33 % | 18.3 / 23.2 | 18.1 | 2.93 / 2.76 | 0 | 0 (0) | 1.60 | 0.32 |
| 1.7, 3, 0.35, 16 | vffT R | 0/16 | 32 % | 18.1 / 26.0 | 17.9 | 2.93 / 2.66 | 0 | 1 (0) | 1.67 | 0.39 |
| 1.7, 3, 0.25, 16 | vffT R | 0/16 | 38 % | 16.7 / 21.1 | 16.5 | 2.91 / 2.64 | 0 | 1 (0) | 1.88 | 0.35 |
| 1.7, 3.5, 0.35, 20 | vffT R | 0/16 | 36 % | 16.8 / 26.0 | 16.6 | 2.93 / 2.59 | 0 | 1 (0) | 1.82 | 0.42 |
| 1.7, 3.5, 0.25, 20 | vffT R | 0/16 | 40 % | 15.6 / 25.5 | 15.4 | 2.93 / 2.59 | 0 | 1 (0) | 2.06 | 0.36 |
| 3, 2, 0.35, 12 | vffT R | 0/16 | 34 % | 17.8 / 23.1 | 17.7 | 3.03 / 1.43 | 1 | 0 (0) | 2.00 | 0.01 |
| 3, 2, 0.25, 12 | vffT R | 0/16 | 35 % | 16.5 / 23.1 | 16.3 | 3.03 / 1.43 | 1 | 0 (0) | 2.00 | 0.01 |
| 3, 3, 0.35, 16 | vffT R | 0/16 | 42 % | 14.8 / 18.7 | 14.7 | 3.03 / 1.43 | 1 | 0 (0) | 2.50 | 0.03 |
| 3, 3, 0.25, 16 | vffT R | 0/16 | 44 % | 14.9 / 17.8 | 14.8 | 3.03 / 1.43 | 1 | 0 (0) | 2.49 | 0.00 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 52 % | 11.6 / 17.6 | 10.0 | 2.96 / 1.43 | 1 | 0 (0) | 3.09 | 0.03 |
| 3, 3.5, 0.25, 20 | vffT R | 0/16 | 51 % | 10.2 / 15.7 | 10.1 | 2.95 / 1.43 | 1 | 0 (0) | 3.09 | 0.01 |
| 4, 2, 0.35, 12 | vffT R | 0/16 | 36 % | 17.8 / 23.1 | 17.7 | 3.03 / 1.43 | 1 | 0 (0) | 2.01 | 0.00 |
| 4, 2, 0.25, 12 | vffT R | 0/16 | 35 % | 16.6 / 23.1 | 16.5 | 3.03 / 1.43 | 1 | 0 (0) | 2.00 | 0.00 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 41 % | 15.0 / 21.3 | 14.9 | 3.00 / 1.43 | 1 | 1 (0) | 2.62 | 0.00 |
| 4, 3, 0.25, 16 | vffT R | 0/16 | 45 % | 14.1 / 18.7 | 14.0 | 3.03 / 1.43 | 1 | 0 (0) | 2.62 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 49 % | 10.8 / 16.8 | 10.1 | 2.90 / 1.43 | 2 | 0 (0) | 3.11 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 48 % | 10.1 / 16.7 | 10.1 | 2.93 / 1.43 | 3 | 0 (0) | 3.11 | 0.01 |
| 6, 2, 0.35, 12 | vffT R | 0/16 | 35 % | 18.0 / 22.5 | 17.8 | 3.03 / 1.43 | 1 | 0 (0) | 2.01 | 0.00 |
| 6, 2, 0.25, 12 | vffT R | 0/16 | 35 % | 17.0 / 22.5 | 16.9 | 3.03 / 1.43 | 1 | 0 (0) | 2.00 | 0.00 |
| 6, 3, 0.35, 16 | vffT R | 0/16 | 40 % | 15.3 / 21.3 | 15.2 | 3.03 / 1.43 | 1 | 1 (0) | 2.59 | 0.00 |
| 6, 3, 0.25, 16 | vffT R | 0/16 | 44 % | 14.2 / 18.7 | 14.1 | 3.03 / 1.43 | 1 | 0 (0) | 2.66 | 0.00 |
| 6, 3.5, 0.35, 20 | vffT R | 0/16 | 52 % | 11.1 / 18.0 | 10.3 | 2.90 / 1.43 | 1 | 0 (0) | 3.08 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 52 % | 10.4 / 18.2 | 10.3 | 2.94 / 1.43 | 1 | 0 (0) | 3.08 | 0.00 |
| 8, 2, 0.35, 12 | vffT R | 0/16 | 35 % | 18.0 / 22.5 | 17.8 | 3.03 / 1.43 | 1 | 0 (0) | 2.01 | 0.00 |
| 8, 2, 0.25, 12 | vffT R | 0/16 | 35 % | 17.0 / 22.5 | 16.9 | 3.03 / 1.43 | 1 | 0 (0) | 2.00 | 0.00 |
| 8, 3, 0.35, 16 | vffT R | 0/16 | 40 % | 15.3 / 21.2 | 15.2 | 3.03 / 1.43 | 1 | 1 (0) | 2.62 | 0.00 |
| 8, 3, 0.25, 16 | vffT R | 0/16 | 41 % | 15.3 / 21.1 | 15.2 | 3.03 / 1.43 | 1 | 0 (0) | 2.62 | 0.00 |
| 8, 3.5, 0.35, 20 | vffT R | 0/16 | 50 % | 11.1 / 18.0 | 10.4 | 2.90 / 1.43 | 1 | 0 (0) | 3.04 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 0/16 | 50 % | 10.4 / 18.2 | 10.4 | 2.94 / 1.43 | 1 | 0 (0) | 3.04 | 0.00 |

### rs1 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 16 % | 22.5 / 27.3 | 22.3 | 4.93 / 4.39 | 0 | 1 (0) | 1.47 | 0.35 |
| 1.7, 2, 0.25, 12 | vffT R | 0/16 | 20 % | 21.8 / 25.7 | 21.6 | 4.93 / 4.55 | 0 | 0 (0) | 1.60 | 0.27 |
| 1.7, 3, 0.35, 16 | vffT R | 0/16 | 17 % | 21.9 / 26.4 | 21.8 | 4.94 / 4.50 | 0 | 0 (0) | 1.69 | 0.36 |
| 1.7, 3, 0.25, 16 | vffT R | 0/16 | 18 % | 20.8 / 24.5 | 20.6 | 4.88 / 4.46 | 0 | 0 (0) | 1.88 | 0.24 |
| 1.7, 3.5, 0.35, 20 | vffT R | 0/16 | 18 % | 20.7 / 24.5 | 20.5 | 4.90 / 4.17 | 0 | 1 (0) | 1.83 | 0.38 |
| 1.7, 3.5, 0.25, 20 | vffT R | 0/16 | 19 % | 19.0 / 23.1 | 18.9 | 4.86 / 3.88 | 0 | 0 (0) | 2.06 | 0.31 |
| 3, 2, 0.35, 12 | vffT R | 0/16 | 24 % | 21.2 / 26.9 | 21.1 | 4.86 / 3.72 | 0 | 1 (0) | 2.16 | 0.02 |
| 3, 2, 0.25, 12 | vffT R | 0/16 | 25 % | 20.9 / 25.9 | 20.7 | 4.93 / 4.27 | 0 | 1 (0) | 2.08 | 0.01 |
| 3, 3, 0.35, 16 | vffT R | 0/16 | 28 % | 18.5 / 28.3 | 18.4 | 4.77 / 4.57 | 0 | 1 (0) | 2.46 | 0.03 |
| 3, 3, 0.25, 16 | vffT R | 0/16 | 29 % | 18.2 / 23.6 | 18.0 | 4.81 / 4.46 | 0 | 1 (0) | 2.57 | 0.01 |
| 3, 3.5, 0.35, 20 | vffT R | 1/16 | 33 % | 14.8 / 21.7 | 14.6 | 4.78 / 3.80 | 0 | 1 (0) | 2.95 | 0.03 |
| 3, 3.5, 0.25, 20 | vffT R | 0/16 | 26 % | 17.2 / 20.9 | 17.2 | 4.90 / 3.67 | 0 | 1 (0) | 2.81 | 0.01 |
| 4, 2, 0.35, 12 | vffT R | 0/16 | 17 % | 20.4 / 24.8 | 20.2 | 5.01 / 4.24 | 0 | 0 (0) | 1.99 | 0.00 |
| 4, 2, 0.25, 12 | vffT R | 0/16 | 22 % | 20.9 / 25.8 | 20.7 | 5.03 / 4.58 | 0 | 1 (0) | 2.08 | 0.00 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 22 % | 18.3 / 24.1 | 18.0 | 5.04 / 4.07 | 0 | 0 (0) | 2.65 | 0.02 |
| 4, 3, 0.25, 16 | vffT R | 0/16 | 22 % | 18.7 / 24.2 | 18.6 | 4.98 / 4.28 | 0 | 0 (0) | 2.52 | 0.01 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 27 % | 14.9 / 19.0 | 14.9 | 5.05 / 4.43 | 0 | 1 (0) | 2.93 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 22 % | 15.8 / 22.4 | 15.7 | 5.00 / 4.27 | 0 | 1 (0) | 3.02 | 0.01 |
| 6, 2, 0.35, 12 | vffT R | 0/16 | 18 % | 20.6 / 26.0 | 20.4 | 5.08 / 4.51 | 0 | 1 (0) | 2.02 | 0.00 |
| 6, 2, 0.25, 12 | vffT R | 0/16 | 20 % | 20.8 / 28.3 | 20.7 | 5.05 / 4.57 | 0 | 1 (0) | 2.03 | 0.00 |
| 6, 3, 0.35, 16 | vffT R | 0/16 | 25 % | 18.5 / 24.3 | 18.2 | 5.03 / 4.30 | 0 | 0 (0) | 2.56 | 0.02 |
| 6, 3, 0.25, 16 | vffT R | 0/16 | 20 % | 19.4 / 22.9 | 19.2 | 4.99 / 3.15 | 0 | 1 (0) | 2.50 | 0.00 |
| 6, 3.5, 0.35, 20 | vffT R | 0/16 | 28 % | 16.5 / 24.6 | 16.1 | 5.05 / 4.51 | 0 | 0 (0) | 2.98 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 21 % | 16.1 / 21.8 | 16.0 | 4.92 / 4.42 | 0 | 1 (0) | 3.09 | 0.01 |
| 8, 2, 0.35, 12 | vffT R | 0/16 | 19 % | 21.0 / 26.0 | 20.8 | 5.08 / 4.51 | 0 | 1 (0) | 2.05 | 0.00 |
| 8, 2, 0.25, 12 | vffT R | 0/16 | 20 % | 20.8 / 28.3 | 20.7 | 5.05 / 4.57 | 0 | 1 (0) | 2.02 | 0.00 |
| 8, 3, 0.35, 16 | vffT R | 0/16 | 25 % | 18.5 / 24.3 | 18.2 | 5.03 / 4.30 | 0 | 0 (0) | 2.56 | 0.02 |
| 8, 3, 0.25, 16 | vffT R | 0/16 | 20 % | 19.4 / 22.9 | 19.2 | 4.99 / 3.15 | 0 | 1 (0) | 2.50 | 0.00 |
| 8, 3.5, 0.35, 20 | vffT R | 0/16 | 28 % | 16.5 / 24.6 | 16.1 | 4.99 / 4.16 | 0 | 0 (0) | 2.98 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 0/16 | 21 % | 16.1 / 21.8 | 16.0 | 4.92 / 3.91 | 0 | 1 (0) | 3.09 | 0.01 |

### rs2 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | cur R | 0/16 | 22 % | 9.8 / 36.5 | nan | 2.97 / 2.82 | 0 | 1 (0) | 1.48 | 0.38 |
| 4, 3, 0.35, 16 | cur R | 0/16 | 32 % | 6.0 / 12.5 | nan | 3.08 / 2.42 | 0 | 0 (0) | 2.26 | 0.00 |
| 6, 3.5, 0.35, 20 | cur R | 0/16 | 34 % | 5.9 / 35.7 | nan | 3.04 / 1.93 | 1 | 1 (0) | 2.56 | 0.00 |
| 1.7, 2, 0.35, 12 | cur - | 0/16 | 22 % | 9.6 / 40.8 | nan | 2.79 / 1.41 | 1 | 2 (1) | 1.48 | 0.42 |
| 4, 3, 0.35, 16 | cur - | 0/16 | 34 % | 5.9 / 40.8 | nan | 2.62 / 1.33 | 1 | 2 (1) | 2.30 | 0.01 |
| 6, 3.5, 0.35, 20 | cur - | 0/16 | 34 % | 5.8 / 40.8 | nan | 2.63 / 1.33 | 2 | 1 (1) | 2.35 | 0.01 |
| 1.7, 2, 0.35, 12 | vffT - | 0/16 | 26 % | 8.1 / 36.5 | nan | 2.57 / 1.58 | 1 | 1 (0) | 1.50 | 0.46 |
| 4, 3, 0.35, 16 | vffT - | 0/16 | 38 % | 5.5 / 8.4 | nan | 2.37 / 1.26 | 4 | 1 (1) | 2.40 | 0.02 |
| 6, 3.5, 0.35, 20 | vffT - | 0/16 | 40 % | 5.0 / 6.3 | nan | 2.38 / 1.25 | 3 | 1 (1) | 2.56 | 0.03 |

### rs2 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | cur R | 0/16 | 28 % | 19.8 / 23.1 | 19.6 | 3.01 / 2.82 | 0 | 0 (0) | 1.48 | 0.36 |
| 4, 3, 0.35, 16 | cur R | 0/16 | 47 % | 12.6 / 18.4 | 12.6 | 3.08 / 1.50 | 1 | 1 (0) | 2.65 | 0.00 |
| 6, 3.5, 0.35, 20 | cur R | 0/16 | 51 % | 10.9 / 17.7 | 10.7 | 3.00 / 1.47 | 1 | 0 (0) | 3.11 | 0.00 |
| 1.7, 2, 0.35, 12 | cur - | 0/16 | 27 % | 19.9 / 30.2 | 19.7 | 2.80 / 1.41 | 1 | 1 (1) | 1.45 | 0.38 |
| 4, 3, 0.35, 16 | cur - | 0/16 | 45 % | 14.4 / 30.2 | 14.3 | 2.72 / 1.33 | 1 | 2 (1) | 2.65 | 0.01 |
| 6, 3.5, 0.35, 20 | cur - | 0/16 | 43 % | 12.1 / 30.2 | 12.0 | 2.61 / 1.33 | 2 | 2 (2) | 2.90 | 0.01 |
| 1.7, 2, 0.35, 12 | vffT - | 0/16 | 27 % | 19.4 / 30.2 | 19.1 | 2.66 / 1.38 | 1 | 1 (1) | 1.45 | 0.38 |
| 4, 3, 0.35, 16 | vffT - | 0/16 | 41 % | 14.2 / 30.2 | 14.1 | 2.53 / 1.13 | 2 | 3 (2) | 2.53 | 0.01 |
| 6, 3.5, 0.35, 20 | vffT - | 0/16 | 49 % | 11.4 / 30.2 | 11.0 | 2.47 / 1.13 | 1 | 1 (1) | 3.00 | 0.01 |

### rs2 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | cur R | 0/16 | 18 % | 22.9 / 26.9 | 22.7 | 5.17 / 4.65 | 0 | 1 (0) | 1.50 | 0.34 |
| 4, 3, 0.35, 16 | cur R | 0/16 | 27 % | 19.0 / 23.7 | 18.9 | 5.10 / 4.90 | 0 | 1 (0) | 2.52 | 0.00 |
| 6, 3.5, 0.35, 20 | cur R | 0/16 | 30 % | 16.7 / 22.9 | 16.3 | 5.07 / 4.28 | 0 | 1 (0) | 3.06 | 0.01 |
| 1.7, 2, 0.35, 12 | cur - | 0/16 | 17 % | 22.4 / 30.7 | 22.1 | 4.66 / 3.74 | 0 | 1 (1) | 1.47 | 0.34 |
| 4, 3, 0.35, 16 | cur - | 0/16 | 35 % | 17.5 / 21.2 | 17.4 | 4.71 / 2.86 | 0 | 0 (0) | 2.52 | 0.05 |
| 6, 3.5, 0.35, 20 | cur - | 0/16 | 36 % | 14.8 / 20.6 | 14.7 | 4.62 / 3.25 | 0 | 1 (0) | 3.06 | 0.04 |
| 1.7, 2, 0.35, 12 | vffT - | 0/16 | 17 % | 21.4 / 31.1 | 21.1 | 4.48 / 3.77 | 0 | 2 (1) | 1.45 | 0.35 |
| 4, 3, 0.35, 16 | vffT - | 0/16 | 29 % | 18.4 / 29.2 | 18.2 | 4.52 / 3.61 | 0 | 1 (1) | 2.35 | 0.06 |
| 6, 3.5, 0.35, 20 | vffT - | 0/16 | 36 % | 14.6 / 21.1 | 14.5 | 4.51 / 3.09 | 0 | 1 (0) | 2.93 | 0.06 |

### rs3 course a (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 5/16 | 76 % | 4.0 / 7.8 | nan | 2.62 / 2.45 | 0 | 0 (0) | 1.48 | 0.28 |
| 3, 3.5, 0.35, 20 | vffT R | 1/16 | 77 % | 4.1 / 5.3 | nan | 2.84 / 2.15 | 0 | 0 (0) | 1.95 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 1/16 | 77 % | 4.1 / 5.8 | nan | 2.84 / 2.23 | 0 | 0 (0) | 1.95 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 1/16 | 78 % | 4.1 / 5.8 | nan | 2.81 / 2.09 | 0 | 0 (0) | 2.01 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 1/16 | 78 % | 4.1 / 5.8 | nan | 2.81 / 2.09 | 0 | 0 (0) | 2.01 | 0.00 |

### rs3 course b10 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 9/16 | 90 % | 3.9 / 23.7 | nan | 2.62 / 1.78 | 1 | 1 (0) | 1.42 | 0.08 |
| 3, 3.5, 0.35, 20 | vffT R | 4/16 | 86 % | 4.0 / 6.5 | nan | 2.89 / 2.59 | 0 | 0 (0) | 1.90 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 4/16 | 86 % | 4.0 / 5.2 | nan | 2.89 / 2.59 | 0 | 0 (0) | 1.90 | 0.00 |
| 4, 3.5, 0.25, 20 | vffT R | 4/16 | 85 % | 4.0 / 5.2 | nan | 2.88 / 2.58 | 0 | 0 (0) | 1.89 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 4/16 | 85 % | 4.0 / 5.2 | nan | 2.88 / 2.58 | 0 | 0 (0) | 1.89 | 0.00 |

### rs3 course c3 set point 2.8 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 32 % | 19.3 / 22.3 | 19.1 | 2.83 / 2.63 | 0 | 0 (0) | 1.47 | 0.39 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 55 % | 11.7 / 23.9 | 11.6 | 2.89 / 2.41 | 0 | 0 (0) | 2.95 | 0.04 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 53 % | 11.5 / 24.0 | 11.3 | 2.87 / 1.46 | 1 | 1 (0) | 3.09 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 48 % | 11.6 / 24.1 | 11.3 | 2.80 / 1.46 | 2 | 1 (0) | 3.09 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 49 % | 10.9 / 24.1 | 10.7 | 2.80 / 1.46 | 2 | 1 (0) | 3.05 | 0.00 |

### rs3 course c5 set point 4 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 6 % | 21.1 / 24.2 | 20.8 | 3.91 / 3.43 | 0 | 1 (0) | 1.49 | 0.36 |
| 3, 3.5, 0.35, 20 | vffT R | 1/16 | 13 % | 14.2 / 18.5 | 13.7 | 4.03 / 3.14 | 0 | 0 (0) | 2.96 | 0.03 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 10 % | 11.8 / 24.4 | 11.6 | 4.05 / 3.34 | 0 | 0 (0) | 3.06 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 15 % | 13.5 / 19.7 | 13.3 | 4.09 / 3.73 | 0 | 1 (0) | 3.00 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 1/16 | 18 % | 14.9 / 22.2 | 14.9 | 4.08 / 2.99 | 0 | 1 (0) | 2.98 | 0.00 |

### rs3 course d3 set point 2.8 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 35 % | 23.6 / 26.0 | 22.7 | 2.80 / 2.52 | 0 | 0 (0) | 1.56 | 0.43 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 58 % | 17.4 / 20.3 | 17.1 | 2.92 / 2.69 | 0 | 1 (0) | 3.28 | 0.08 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 60 % | 17.8 / 20.3 | 17.5 | 2.92 / 2.65 | 0 | 1 (0) | 3.35 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 59 % | 17.9 / 20.3 | 17.5 | 2.92 / 2.69 | 0 | 1 (0) | 3.37 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 61 % | 17.9 / 20.3 | 17.5 | 2.92 / 2.69 | 0 | 1 (0) | 3.35 | 0.00 |

### rs3 course d3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 33 % | 24.0 / 25.3 | 23.1 | 2.96 / 2.80 | 0 | 0 (0) | 1.55 | 0.42 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 56 % | 17.0 / 21.1 | 16.7 | 3.05 / 2.33 | 0 | 1 (0) | 3.18 | 0.09 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 55 % | 18.0 / 21.1 | 17.5 | 3.06 / 2.33 | 0 | 1 (0) | 3.31 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 55 % | 18.0 / 21.1 | 17.5 | 3.07 / 2.33 | 0 | 1 (0) | 3.31 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 55 % | 17.7 / 23.0 | 17.4 | 3.04 / 1.43 | 1 | 1 (0) | 3.31 | 0.00 |

### rs3 course d5 set point 4 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 6 % | 25.1 / 27.4 | 24.2 | 3.89 / 3.70 | 0 | 0 (0) | 1.54 | 0.33 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 11 % | 19.6 / 24.5 | 19.1 | 4.02 / 3.26 | 0 | 1 (0) | 3.31 | 0.06 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 11 % | 18.9 / 22.4 | 18.3 | 3.96 / 3.55 | 0 | 1 (0) | 3.25 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 16 % | 19.1 / 24.8 | 18.8 | 4.01 / 3.55 | 0 | 1 (0) | 3.36 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 20 % | 19.4 / 24.8 | 18.9 | 4.07 / 3.60 | 0 | 1 (0) | 3.34 | 0.00 |

### rs3 course d5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 18 % | 26.6 / 28.6 | 25.7 | 4.89 / 4.48 | 0 | 1 (0) | 1.57 | 0.38 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 33 % | 22.7 / 26.0 | 22.5 | 4.89 / 4.26 | 0 | 1 (0) | 3.24 | 0.03 |
| 4, 3.5, 0.35, 20 | vffT R | 0/16 | 32 % | 19.5 / 26.1 | 19.2 | 4.80 / 3.85 | 0 | 1 (0) | 3.42 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/16 | 24 % | 20.3 / 24.1 | 20.0 | 4.97 / 3.68 | 0 | 1 (0) | 3.50 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/16 | 22 % | 20.3 / 26.0 | 20.0 | 5.05 / 3.24 | 0 | 1 (0) | 3.50 | 0.01 |

### rs4 course a (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 3/19 | 82 % | 4.1 / 5.2 | nan | 2.66 / 1.39 | 1 | 0 (0) | 2.05 | 0.00 |
| 3, 3.5, 0.25, 20 | vffT R | 3/19 | 82 % | 4.1 / 5.6 | nan | 2.66 / 1.39 | 1 | 0 (0) | 2.11 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 3/19 | 82 % | 4.1 / 5.4 | nan | 2.66 / 1.39 | 1 | 0 (0) | 2.11 | 0.00 |
| 4, 3.5, 0.25, 20 | vffT R | 3/19 | 82 % | 4.1 / 6.7 | nan | 2.65 / 1.39 | 1 | 0 (0) | 2.11 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 3/19 | 82 % | 4.1 / 6.7 | nan | 2.65 / 1.39 | 1 | 0 (0) | 2.11 | 0.00 |
| 8, 3.5, 0.25, 20 | vffT R | 3/19 | 82 % | 4.1 / 6.7 | nan | 2.65 / 1.39 | 1 | 0 (0) | 2.11 | 0.00 |

### rs4 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 0/19 | 51 % | 4.8 / 6.0 | nan | 2.56 / 1.88 | 1 | 0 (0) | 2.62 | 0.01 |
| 3, 3.5, 0.25, 20 | vffT R | 0/19 | 53 % | 4.9 / 6.0 | nan | 2.59 / 1.95 | 1 | 0 (0) | 2.60 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 0/19 | 51 % | 4.8 / 6.4 | nan | 2.62 / 2.15 | 0 | 0 (0) | 2.71 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 4.8 / 6.4 | nan | 2.62 / 2.12 | 0 | 0 (0) | 2.69 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 4.8 / 6.4 | nan | 2.62 / 2.12 | 0 | 0 (0) | 2.69 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 4.8 / 6.4 | nan | 2.62 / 2.12 | 0 | 0 (0) | 2.69 | 0.01 |

### rs4 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 0/19 | 56 % | 9.7 / 15.4 | 9.4 | 2.94 / 1.95 | 1 | 0 (0) | 3.25 | 0.11 |
| 3, 3.5, 0.25, 20 | vffT R | 0/19 | 58 % | 8.9 / 15.3 | 8.8 | 2.94 / 2.26 | 0 | 0 (0) | 3.36 | 0.02 |
| 4, 3.5, 0.35, 20 | vffT R | 0/19 | 56 % | 9.6 / 15.3 | 9.5 | 2.99 / 2.44 | 0 | 0 (0) | 3.38 | 0.00 |
| 4, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 9.6 / 15.3 | 9.2 | 2.97 / 2.02 | 0 | 0 (0) | 3.43 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 9.2 / 15.3 | 8.9 | 2.97 / 2.04 | 0 | 0 (0) | 3.37 | 0.00 |
| 8, 3.5, 0.25, 20 | vffT R | 0/19 | 57 % | 9.2 / 15.3 | 8.9 | 2.97 / 2.04 | 0 | 0 (0) | 3.37 | 0.00 |

### rs4 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 0/19 | 30 % | 14.7 / 23.1 | 14.4 | 4.84 / 4.37 | 0 | 0 (0) | 3.12 | 0.06 |
| 3, 3.5, 0.25, 20 | vffT R | 0/19 | 29 % | 13.4 / 22.1 | 12.8 | 4.82 / 4.03 | 0 | 0 (0) | 3.17 | 0.02 |
| 4, 3.5, 0.35, 20 | vffT R | 0/19 | 31 % | 13.3 / 23.1 | 13.2 | 4.90 / 3.88 | 0 | 0 (0) | 3.11 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/19 | 27 % | 13.9 / 22.1 | 13.9 | 4.93 / 3.87 | 0 | 0 (0) | 3.21 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 1/19 | 27 % | 13.7 / 23.4 | 13.1 | 4.99 / 3.87 | 0 | 0 (0) | 3.15 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 1/19 | 27 % | 13.7 / 23.4 | 13.1 | 4.99 / 4.41 | 0 | 0 (0) | 3.15 | 0.01 |

### rs4 course d3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 0/19 | 58 % | 17.5 / 21.1 | 17.2 | 3.01 / 2.49 | 0 | 0 (0) | 3.52 | 0.12 |
| 3, 3.5, 0.25, 20 | vffT R | 0/19 | 56 % | 17.4 / 20.5 | 17.1 | 3.00 / 1.46 | 1 | 0 (0) | 3.50 | 0.04 |
| 4, 3.5, 0.35, 20 | vffT R | 0/19 | 63 % | 17.1 / 20.1 | 16.9 | 3.01 / 1.60 | 1 | 0 (0) | 3.72 | 0.01 |
| 4, 3.5, 0.25, 20 | vffT R | 0/19 | 62 % | 17.1 / 20.1 | 16.9 | 3.00 / 2.40 | 0 | 0 (0) | 3.70 | 0.00 |
| 6, 3.5, 0.25, 20 | vffT R | 0/19 | 62 % | 17.1 / 20.9 | 16.9 | 3.00 / 2.14 | 0 | 0 (0) | 3.72 | 0.00 |
| 8, 3.5, 0.25, 20 | vffT R | 0/19 | 62 % | 17.1 / 20.9 | 16.9 | 3.00 / 2.14 | 0 | 0 (0) | 3.72 | 0.00 |

### rs4 course d5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3.5, 0.35, 20 | vffT R | 0/19 | 42 % | 20.3 / 24.8 | 20.0 | 4.79 / 4.10 | 0 | 0 (0) | 3.26 | 0.09 |
| 3, 3.5, 0.25, 20 | vffT R | 0/19 | 38 % | 19.5 / 27.6 | 19.1 | 4.80 / 4.08 | 0 | 0 (0) | 3.58 | 0.05 |
| 4, 3.5, 0.35, 20 | vffT R | 0/19 | 35 % | 19.5 / 24.8 | 19.1 | 4.75 / 3.84 | 0 | 0 (0) | 3.56 | 0.03 |
| 4, 3.5, 0.25, 20 | vffT R | 0/19 | 37 % | 19.8 / 27.6 | 19.6 | 4.79 / 3.73 | 0 | 0 (0) | 3.75 | 0.01 |
| 6, 3.5, 0.25, 20 | vffT R | 0/19 | 34 % | 19.8 / 27.6 | 19.6 | 4.78 / 4.00 | 0 | 0 (0) | 3.75 | 0.01 |
| 8, 3.5, 0.25, 20 | vffT R | 0/19 | 34 % | 19.8 / 27.6 | 19.6 | 4.78 / 4.00 | 0 | 0 (0) | 3.75 | 0.01 |

### rs5 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 41 % | 4.3 / 6.7 | nan | 2.73 / 2.53 | 0 | 0 (0) | 1.56 | 0.87 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 47 % | 3.8 / 4.0 | nan | 2.81 / 2.50 | 0 | 0 (0) | 1.92 | 0.00 |
| 4, 3.5, 0.35, 20 | vffT R | 1/16 | 49 % | 3.8 / 4.0 | nan | 2.82 / 2.52 | 0 | 0 (0) | 2.07 | 0.00 |
| 6, 3.5, 0.35, 20 | vffT R | 1/16 | 49 % | 3.8 / 4.0 | nan | 2.82 / 2.52 | 0 | 0 (0) | 2.07 | 0.00 |

### rs5 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 40 % | 15.8 / 18.2 | 15.7 | 2.99 / 2.88 | 0 | 0 (0) | 1.54 | 0.92 |
| 4, 3, 0.35, 16 | vffT R | 15/16 | 65 % | 4.8 / 5.3 | 4.2 | 2.62 / 1.42 | 1 | 0 (0) | 3.02 | 0.21 |
| 4, 3.5, 0.35, 20 | vffT R | 15/16 | 65 % | 4.5 / 5.3 | 4.1 | 2.51 / 1.42 | 1 | 0 (0) | 3.21 | 0.09 |
| 6, 3.5, 0.35, 20 | vffT R | 15/16 | 65 % | 4.5 / 5.2 | 4.1 | 2.51 / 1.42 | 1 | 0 (0) | 3.22 | 0.13 |

### rs5 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 37 % | 18.0 / 20.3 | 17.9 | 4.94 / 4.60 | 0 | 0 (0) | 1.53 | 0.88 |
| 4, 3, 0.35, 16 | vffT R | 6/16 | 61 % | 8.4 / 10.2 | 7.1 | 4.89 / 3.81 | 0 | 1 (0) | 3.12 | 0.01 |
| 4, 3.5, 0.35, 20 | vffT R | 10/16 | 61 % | 7.6 / 9.4 | 6.5 | 4.70 / 2.92 | 0 | 1 (0) | 3.45 | 0.01 |
| 6, 3.5, 0.35, 20 | vffT R | 10/16 | 65 % | 7.6 / 8.5 | 6.4 | 4.84 / 4.08 | 0 | 1 (0) | 3.41 | 0.00 |

### rs5 course d5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.7, 2, 0.35, 12 | vffT R | 0/16 | 37 % | 23.9 / 25.1 | 23.1 | 4.95 / 4.60 | 0 | 0 (0) | 1.61 | 0.85 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 66 % | 13.0 / 14.4 | 12.8 | 4.97 / 2.88 | 0 | 0 (0) | 3.56 | 0.52 |
| 4, 3.5, 0.35, 20 | vffT R | 3/16 | 68 % | 10.4 / 12.1 | 10.0 | 4.94 / 3.08 | 0 | 0 (0) | 4.23 | 0.32 |
| 6, 3.5, 0.35, 20 | vffT R | 3/16 | 63 % | 9.7 / 11.4 | 8.9 | 4.65 / 1.44 | 2 | 0 (0) | 4.75 | 0.01 |

### rs6 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 6, 3.5, 0.35, 20 | vffT R | 3/16 | 51 % | 3.7 / 3.9 | nan | 2.82 / 1.42 | 3 | 0 (0) | 1.80 | 0.00 |

### rs6 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 6, 3.5, 0.35, 20 | vffT R | 15/16 | 66 % | 4.2 / 4.6 | 4.0 | 2.70 / 1.42 | 1 | 0 (0) | 3.05 | 0.23 |

### rs6 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 6, 3.5, 0.35, 20 | vffT R | 15/16 | 66 % | 6.2 / 6.5 | 5.9 | 4.73 / 1.78 | 1 | 0 (0) | 3.10 | 0.00 |

### rs6 course d5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 6, 3.5, 0.35, 20 | vffT R | 13/16 | 73 % | 6.8 / 8.0 | 6.0 | 4.12 / 1.43 | 2 | 0 (0) | 4.77 | 0.11 |

### rs7 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 2, 0.35, 12 | vffT R | 3/16 | 56 % | 8.3 / 11.4 | 8.3 | 2.94 / 1.42 | 1 | 0 (0) | 2.36 | 0.67 |
| 3, 3, 0.35, 16 | vffT R | 13/16 | 65 % | 4.8 / 6.7 | 4.3 | 2.61 / 1.42 | 1 | 0 (0) | 2.73 | 0.38 |
| 3, 3.5, 0.35, 20 | vffT R | 15/16 | 65 % | 4.5 / 5.6 | 4.1 | 2.53 / 1.42 | 1 | 0 (0) | 3.16 | 0.09 |
| 4, 2, 0.35, 12 | vffT R | 5/16 | 54 % | 6.1 / 10.9 | 5.6 | 2.87 / 1.42 | 3 | 1 (0) | 2.67 | 0.05 |
| 4, 3, 0.35, 16 | vffT R | 15/16 | 65 % | 4.8 / 5.3 | 4.2 | 2.62 / 1.42 | 1 | 0 (0) | 3.02 | 0.21 |
| 4, 3.5, 0.35, 20 | vffT R | 15/16 | 65 % | 4.5 / 5.3 | 4.1 | 2.51 / 1.42 | 1 | 0 (0) | 3.21 | 0.09 |
| 6, 3.5, 0.35, 20 | vffT R | 15/16 | 65 % | 4.5 / 5.2 | 4.1 | 2.51 / 1.42 | 1 | 0 (0) | 3.22 | 0.13 |
| 4, 3, 0.35, 16 | vffT - | 9/16 | 21 % | 4.7 / 30.2 | 4.2 | 2.16 / 1.13 | 7 | 7 (7) | 2.95 | 0.16 |
| 4, 3.5, 0.35, 20 | vffT - | 8/16 | 19 % | 4.4 / 30.2 | 4.1 | 2.12 / 1.13 | 7 | 8 (7) | 3.10 | 0.10 |

### rs7 course c5 set point 5 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 4, 3, 0.35, 16 | vffT - | 7/16 | 26 % | 8.0 / 10.0 | 7.3 | 4.19 / 1.37 | 1 | 2 (1) | 3.10 | 0.01 |
| 4, 3.5, 0.35, 20 | vffT - | 11/16 | 26 % | 7.4 / 17.4 | 6.6 | 3.96 / 1.04 | 1 | 3 (2) | 3.40 | 0.01 |

### rs7 course d3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 2, 0.35, 12 | vffT R | 0/16 | 55 % | 16.0 / 18.3 | 15.6 | 2.97 / 1.42 | 2 | 1 (0) | 2.49 | 0.71 |
| 3, 3, 0.35, 16 | vffT R | 0/16 | 64 % | 12.7 / 15.2 | 12.5 | 3.03 / 1.42 | 1 | 0 (0) | 2.91 | 0.79 |
| 3, 3.5, 0.35, 20 | vffT R | 0/16 | 66 % | 9.5 / 12.9 | 9.3 | 3.03 / 1.42 | 1 | 0 (0) | 4.47 | 0.64 |
| 4, 2, 0.35, 12 | vffT R | 0/16 | 61 % | 13.9 / 17.0 | 13.7 | 3.02 / 1.42 | 1 | 0 (0) | 2.88 | 0.40 |
| 4, 3, 0.35, 16 | vffT R | 0/16 | 66 % | 9.5 / 12.1 | 9.4 | 2.91 / 1.42 | 2 | 0 (0) | 3.53 | 0.57 |
| 4, 3.5, 0.35, 20 | vffT R | 5/16 | 73 % | 6.2 / 8.4 | 6.0 | 2.77 / 1.30 | 3 | 0 (0) | 4.54 | 0.34 |
| 6, 3.5, 0.35, 20 | vffT R | 3/16 | 70 % | 6.0 / 7.9 | 5.8 | 2.36 / 1.42 | 5 | 0 (0) | 4.69 | 0.18 |

### rs8 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 4, 3, 0.35, 16 | vffT R | 0/16 | 46 % | 4.0 / 5.0 | nan | 2.75 / 2.47 | 0 | 0 (0) | 2.15 | 0.00 |

### rs8 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 4, 3, 0.35, 16 | vffT R | 7/16 | 61 % | 5.8 / 12.1 | 5.5 | 2.89 / 1.43 | 1 | 1 (0) | 2.98 | 0.01 |

### rs9 course b15 (pass of the 90 % mark)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 4, 3, 0.35, 16 | vffT R | 0/16 | 46 % | 4.9 / 5.1 | nan | 2.83 / 2.57 | 0 | 0 (0) | 2.27 | 0.00 |

### rs9 course c3 set point 3 m (held)

| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |
|---|---|---|---|---|---|---|---|---|---|---|
| 4, 3, 0.35, 16 | vffT R | 1/16 | 61 % | 8.4 / 9.6 | 6.8 | 2.92 / 1.42 | 1 | 1 (0) | 3.10 | 0.02 |

## 6 Files

`RANGE_DESIGN.md`, `mk_range.py`, `rs1.csv` to `rs9.csv` and `laws_rs*.json`, `chain.sh`, `chain2.sh`, `after.sh`, `build_lib_rg.sh` and `lib/libfcsil_rg.dylib` (md5 bba3238e8c5ce6afa357790ffe86a53a),
`wall.m`, `wall.csv`, `range_tables.py`, `tables_range.md`, `summary_range.csv`, `runs/rs*_w*.csv`, `runs/wall_w*.csv`. `ff_params.m`, `ff_run.m`, `ff_sim.py` gained optional fields (G, sa, sT, sp, posture, FF_LIB); the defaults are unchanged.
