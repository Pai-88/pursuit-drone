# Motor, prop and supply operating point in hover (SIM-03), 30 November 2026

Prediction only. Nothing is built, bought or measured. MATLAB R2026a, `motor_op.m`, 200,000 draws, seed 20261130, table in
`out/motor_op.csv`. Tags: (spec), (calc), (sim), (est), (meas, RCinpower).

## Inputs

| Input | Value | Tag |
|---|---|---|
| Hover on body r3, medium mesh | 36,940 rpm, 0.00199 N m per rotor at 1.2594 N | (CFD, calc; `docs/record/notes/cfd.md` 7.3) |
| CFD thrust low by | 3 to 31 % with the matching power error 40 to 4 % high, tied by a line through the two UIUC props, +/-2 and +/-4 points | (CFD against measured; tie (est)) |
| Mass | 128.42 g +/-1.2 % | (est) |
| KV | 18,000 +/-5 % | (est on spec) |
| Winding | 68 mOhm (spec) in 80 % of draws, 162 mOhm (some listings) in 20 % | (est weights) |
| ESC FETs, leads, joints | 10 to 40 mOhm per motor | (est) |
| No-load current | 0.2 to 0.5 A | (est) |
| Output limit | 0.70 of full duty, `motor_output_limit`, provisional | (spec) |
| Vendor check | weight draws by a 15 % match to 107 g and 10.8 A at duty 1, 3.70 V | (meas, RCinpower; match (est)) |

The carry-through is: real speed = CFD speed x sqrt(1 - e), real shaft power = CFD power x (1 - e)^1.5 / (1 + p). Dividing
the CFD power by the power error alone (and keeping the CFD speed) overstates it, because the thrust error lowers the
speed; `rotor_model/RESULTS.md` had it right, and `sim/cells/RESULTS_final_build.md` section 1a did not (corrected).

## Result (sim), 5th / 50th / 95th percentile, vendor-weighted

| Quantity | 5 % | Median | 95 % |
|---|---|---|---|
| Share of the 70 % limit at 3.70 V | 0.735 | 0.776 | 0.843 |
| at 3.40 V (pass mark 0.80) | 0.800 | 0.845 | 0.917 |
| at 3.15 V (pass mark 0.85) | 0.864 | 0.912 | 0.990 |
| Motor current, A | 2.70 | 2.92 | 3.13 |
| Electrical power with 3.6 W avionics, W | 26.2 | 28.8 | 32.0 |
| Minutes on the 4.20 V charge (6.87 Wh) | 12.9 | 14.3 | 15.7 |

All draws, unweighted: 0.827 / 0.916 / 1.049 at 3.40 V, 11.7 / 13.5 / 15.2 min.

- Both pass marks together: 1 % of vendor-weighted draws at the 70 % limit; 90 % at 0.80. Hover is reachable at 3.15 V
  (share under 1.00) in 97 % of vendor-weighted draws and 57 % of all draws, with 1 to 14 % of duty spare.
- Correction, 30 November (review): an earlier version compared the winding current with the 6 A rule, which is pack
  current per motor (bringup section 10, MOTOR_TEST.md). Pack current is limit x winding current / efficiency. Corrected
  (vendor-weighted, sim): at 0.70, 4.3 A median at 4.35 V and nothing over 6 A; at 0.78, 5.4 A at 4.20 V (5 % over) and
  5.7 A at 4.35 V (23 % over); at 0.80, 5.7 A (28 % over) and 6.1 A (57 % over). Both marks with 6 A at 4.20 V:
  1 % of draws at 0.70, 75 % at 0.78, 62 % at 0.80. bringup forbids a 4.35 V charge.
- So the earlier "no one limit passes" was wrong: about 0.78 passes the marks and the 6 A rule in three draws of four.
- **The result is borderline and model-dependent, not a fail.** No draw reaches the vendor row (82 to 103 g and 6.9 to 8.7 A
  weighted against 107 g and 10.8 A). Anchoring on that row (reviewer, calc, not rerun here): open prop 0.74 to 0.78 at 3.40 V and
  0.80 to 0.84 at 3.15 V, both pass; with a duct penalty 0.79 to 0.83 and 0.85 to 0.89, borderline. Idle 1.3 A at 5 V
  (heat.md) is above the 0.2 to 0.5 A used here. Do not change motor, prop, mass or landing voltage on this: stand first.

## What it does not show

The model understates the vendor's full-throttle thrust and current in most draws (82 to 103 g, 6.9 to 8.7 A weighted,
against 107 g and 10.8 A). The vendor figure is one operating point of an unknown bench; the ducted rotor is not it.
No PWM ripple, no temperature, no prop wear, sag only through the stated pad voltages. Betaflight's sag compensation is
not modelled. The thrust stand decides.

## Top level speed against lean, body r3 (calc, `topspeed.m`, 30 November)

Drag = intake (ram) drag of the ducts + body drag, split between them at random but matched to the one CFD speed
(0.264 N at 2.6 m/s); momentum theory for the induced speed; thrust limit 1.15 to 1.55 of weight at the 70 % limit on a sagged
cell (est, from section above), 10 % of it kept for control. 5th / 50th / 95th percentile.

| Lean | Top speed, m/s | Draws with enough thrust |
|---|---|---|
| 12 deg (follow clamp now) | 2.4 / 2.5 / 2.5 | 100 % |
| 20 deg | 3.7 / 3.8 / 3.9 | 93 % |
| 25 deg (Betaflight angle limit now) | 4.4 / 4.5 / 4.8 | 81 % |
| 35 deg | 5.8 / 6.1 / 6.6 | 46 % |

Checks: 12 deg gives 2.5 m/s against the CFD's 11.9 deg at 2.6 m/s. The bands are narrow because one CFD speed sets the drag;
the true uncertainty above 3 m/s is larger. The power limit in the script uses a rough profile term and is not used here.
The same script on a 3-inch ducted body is slower at every lean (more air swallowed, more ram drag), and a 3-inch open body is
much faster; both are (est) and not a design. Not flown. A CFD at 25 deg and 4.5 m/s would check the extrapolation.

Update, 30 November: the CFD at 4.5 m/s and 25 deg (cfd.md 7.4b) has 0.18 N of forward force in hand, so this model was
pessimistic above 3 m/s: 4.5 m/s needs about 17 deg of lean (calc), not 25, and at 25 deg the level top speed is 5.5 to
7.8 m/s by extrapolation (est). The table above is kept as the record of the model.

Review, 30 November: `topspeed.m` adds the rotor drag term after the body area already matches the total CFD drag, a double
count of about 3 to 6 %. Its thrust limit of 1.15 to 1.55 is not from this sweep (1.17 / 1.35 / 1.50 at 3.40 V). It is
kept as a rough model only.
