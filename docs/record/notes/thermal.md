# Cell, saddle and canopy temperatures, PURSUIT-1

Lumped thermal network, simulation only. Nothing is built or measured; most coefficients are estimates, so the result
is a set of bounds that gate TH-1 (section 6) replaces.
Tags: (sim) this model, (spec) data sheet or CAD value, (calc) hand calculation, (est) estimate.
Charts: `docs/record/fig/sim_th_cell_temperature.pdf`, `sim_th_sensitivity.pdf` (MATLAB, `sim/thermal/run_thermal.m`).
Full parameter table, digitised cell curves and all URLs: `sim/thermal/README.md`.

## 1. Model

Nodes: cell (one lump = can surface), canopy shell in 22 strips from skirt to ridge, canopy ends, air under the canopy,
saddle contact zone, frame plate; boundaries: room, flight board. Cell to shell: conduction through still air across
the CAD gap (0.3 mm at the cell equator, 1.5 mm at the roof tangent, 4.7 mm under the ridge) plus radiation. Shell to
room: convection h_out plus radiation. Also the open strap notches, end domes, bay air with an exchange flow, the
saddle contact and the board 2 mm under the cell. Heat: I^2 (kR R(Q) + R_con), R(Q) read from the data sheet discharge
curves, plus half of the status light power. Solver ode15s; every case runs on for 10 min after landing.

## 2. Inputs

| Quantity | Best / nominal / worst | Tag | Source |
|---|---|---|---|
| P30B: impedance AC 8 mOhm, DC 17 mOhm; discharge -40 to 60 C, charge 0 to 60 C; 30 A with 80 C cut-off; 18.6 x 65.2 mm, 47 g max | | (spec) | [1] |
| P30B can surface limit: 80 C on discharge, 70 C on charge | | (spec) | [2] |
| R(Q) at 7 A: 15.6 to 21.0 mOhm, mean 18.6; multiplier kR | 0.85 / 1.0 / 1.5 | (calc), (est) | curves of [1], digitised |
| Tabs, leads and XT30 share, R_con | 4.4 / 6.6 / 11.0 mOhm | (calc), (est) | README section 4 |
| Cell mass; specific heat | 47 / 46 / 45.2 g; 1.04 / 0.93 / 0.83 J/(g K) | (spec) | [1]; 0.96 to 1.04 [3], 0.83 [4] |
| PLA Basic: heat deflection 54 C (1.8 MPa), 57 C (0.45 MPa); Vicat 57 C; glass transition 60 C | | (spec) | [5] |
| Outside convection h_out | 30 / 18 / 8 W/(m2 K) | (est) | rotor inflow 0.5 to 2.4 m/s (calc), Hilpert |
| Bay air exchange; board over room; status light; room | 100 / 20 / 0 cm3/s; 15 / 30 / 45 K; 0.05 / 0.12 / 0.26 W; 20 / 25 / 30 C | (est) | worst: sealed, still air |

- [1] https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf
- [2] https://www.dnkpower.com/wp-content/uploads/2025/04/Molicel-INR18650P30B.pdf (cell specification rev 0.2)
- [3] https://www.osti.gov/biblio/345380 and [4] https://www.batterydesign.net/specific-heat-capacity-of-lithium-ion-cells/
- [5] https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf

Limits: cell 60 C (top of the discharge range), can 80 C, PLA 54 C (the lower heat deflection value).

## 3. Peak temperatures (sim), C

| Case | Bound | Cell | Saddle contact | Canopy shell | Gusset tip | Cell to 60 C, K | Hottest PLA to 54 C, K |
|---|---|---|---|---|---|---|---|
| 7 A, 22 min | best | 32 | 29 | 31 | 31 | +28 | +23 |
| | nominal | 46 | 42 | 42 | 44 | +14 | +10 |
| | worst | 73 | 68 | 64 | 70 | -13 | -16 |
| 8.4 A, 18 min | best | 36 | 32 | 34 | 34 | +24 | +20 |
| | nominal | 51 | 46 | 47 | 49 | +9 | +5 |
| | worst | 83 | 75 | 72 | 79 | -23 | -25 |
| 7 A, 22 min, ten 24 A bursts of 2 s | best | 34 | 30 | 32 | 33 | +26 | +21 |
| | nominal | 48 | 44 | 44 | 47 | +12 | +7 |
| | worst | 78 | 72 | 68 | 75 | -18 | -21 |

Back-to-back flights, 10 min swap with the warm cell left in: the PLA is at 36 C (nominal) and 52 C (worst) when the
fresh cell goes in, and that cell peaks 0.1 K and 0.4 K above the first. Shell and saddles hold 5.6 J/K against
43 J/K for the cell (calc). PLA touching the can follows it within 2 to 5 K, so the PLA limit applies to the can.

Checks: energy balance within 0.03 % in all 12 runs (limit 1 %). Adiabatic bound by hand, nominal hover:
49 A2 x (17 + 6.6) mOhm x 1320 s = 1526 J over 46 g x 0.93 J/(g K) = 35.7 K (calc). The simulated rise, 20.8 K, lies
between that and the 11.4 K of a bare cell in the same flow (calc), in every run. Cross-check, bare cell in still
air: 30 A gives 83 C against the 80 C cut-off (spec); 22.8 A gives 74 C against 80 C (Batemo). No published 5 to 10 A
temperature log was found.

## 4. Conclusion

1. Nominal, 25 C room: inside every limit. Smallest margin 5 K, hottest PLA to 54 C in the 8.4 A case.
   MOTOR_TEST.md step 8 passes PLA at 45 C: against that line the nominal PLA is 1 K inside at hover, 4 K over at 8.4 A.
2. Worst, 30 C room: limits exceeded. PLA 54 C is passed by 16 to 25 K and reached after 6 to 9 min of flight;
   the cell 60 C range by 13 to 23 K; the 80 C can limit by 3 K in the 8.4 A case.
3. The spread between the bounds (32 to 73 C at hover) is wider than the nominal margin. The PLA saddle and canopy
   are not cleared by analysis. Hottest room that keeps the PLA at 54 C at hover: 35 C nominal, 13 C worst.
4. Dominant parameter: cell resistance. One parameter at a time from best to worst, hover peak: cell resistance
   8.1 K, outside convection 5.8 K, tab and lead resistance 4.6 K, all others 2.4 K or less; room temperature 1 K
   per K. At landing 63 % of the heat leaves through the shell wall, where the outside film is the larger resistance.

## 5. Design changes, in order of cost (hover case, nominal / worst)

| Change | Cell peak | Hottest PLA | Cost |
|---|---|---|---|
| No canopy, strap only | -8.1 / -12.6 K (38 / 61 C) | saddle 36 / 59 C | none |
| 1 mm foam pads between can and PLA at saddles and gusset tips | +0.1 / +0.1 K | -1.8 / -6.1 K | under GBP 1 |
| Skirt vents three times larger | -0.4 / 0 K | -0.3 / 0 K | canopy reprint, 3.8 g |
| Flank and roof windows, 24 mm more per side | -1.2 / +1.1 K | -1.1 / +1.0 K | canopy reprint |
| 18 AWG leads under the canopy | -1.0 / -1.7 K | -0.9 / -1.6 K | GBP 2 to 3 |
| PETG canopy and frame (the saddles are part of the frame) | 0 | limit +11 K (65 C at 1.8 MPa) | reprint 27 g, FE re-run |
| ASA canopy and frame | 0 | limit +38 K (92 C at 1.8 MPa) | as above |

The skirt vents open below the 0.3 mm pinch at the cell equator onto a wedge already open underneath (spec), so
enlarging them does little. The model has no through-flow term: the true gain of a vent lies between the window row
and the no-canopy row. In the worst bound no change brings the cell under 60 C (no canopy: 61 C at hover, 70 C at
8.4 A). Sun is outside the cases: 800 W/m2 on the black roof adds 6.7 K to the nominal cell peak (sim).

## 6. Bench gate TH-1

Tethered hover, canopy fitted, full cell, to the battery landing (20 min or more). Thermocouple taped to the can at
mid-length, underside, between the saddles; a second sensor in room air 0.5 m away, out of the downwash. Log can, room
and cell current each minute and for 10 min after landing. Stop if the can reaches 50 C.

- Pass: can rise over room at landing 21 K or less, scaled by (7 A / mean current)^2.
- Basis: 54 C less 2 K for the sensor less a 25 C room leaves 27 K in the hottest flight; the 8.4 A case rises
  1.26 times the hover case (sim); 27 / 1.26 = 21 K (calc). In general the highest room for flight with the canopy
  is 52 C - 1.26 x measured rise.
- Predicted rise, best / nominal / worst (sim): 9 / 14 / 28 K at 10 min; 12 / 21 / 43 K at 22 min; 8 / 13 / 26 K
  10 min after landing. The nominal prediction sits on the pass number: the design is marginal.
- Fail: fly without the canopy and repeat, or print canopy and frame in PETG and repeat.

## 7. Limits

1. Convection coefficients are estimates; the air inside the canopy is still except for the bay exchange.
2. One node for the cell: the core is 1 to 6 K above the can (calc on est conductivity). Board temperature is assumed.
3. The return lead from the far end of the cell is not in the build documents; 70 mm of 20 AWG under the canopy is
   assumed. Such a lead sits 14 to 21 K above its surroundings at 7 to 8.4 A (calc): keep it off the PLA.
4. PLA creep below 54 C, reversible cell heat and ageing beyond x 1.5 are not modelled.

## Addendum, 2026-11-21 (after the electrical review)

Limit 4 above is settled: the cell lead is 18 AWG and the long negative lead runs outside the canopy, along the plate
top at x = -17 mm (no room for it under the canopy). Its heat no longer enters the space under the canopy, so the lead
term in the network is conservative. The frame revision v3.4 adds 1 mm foam pads at the saddles and gusset tips, which
the network in section 5 credits with 1.8 K (nominal) to 6.1 K (worst) off the hottest PLA.
