# PURSUIT-1 carrier release e: combined worst case of the 5 V supply (c14)

Design calculation. Nothing here is built or measured. `wc_gen.py` (ngspice 46), `wc_lt.py` (LTspice 26), `wc_summarise.py`, `wc_report.py`. Board md5 54d113cb, not touched.
Circuit: c13 with its fixed values turned into parameters, the c11 receive branch (C5 fitted, 50 nH return) on the same bounce, the regulator fed from the real Matrix pads, 2.5 W MaixCAM peak and XIAO burst at the same instant, released again in the run so overshoot shows. Check against c13: 4.424 / 4.440 V at 15 nH (c13 4.424 / 4.441), sim.

## Inputs

| Input | Low | High | Law | Tag and source |
|---|---|---|---|---|
| vref | 4.75 | 5.25 | lin | est range: bringup.md line 99 accepts 4.75 to 5.25 V; regulator unpublished |
| lself | 5e-09 | 1.5e-08 | lin | est: lead loop; 7.5 nH = 10 mm rule, 15 nH = c7/c13 model |
| rlw | 0.0005 | 0.0016 | log | est: each BAT conductor; c13 0.8 mOhm (est) |
| lmx | 4e-08 | 1.6e-07 | log | est: J6 lead pair; c13 80 nH (est) |
| rcb | 0.09 | 0.16 | lin | calc top of c13 133.85 mOhm, half the contact maximum at the low end (est) |
| tj | 0 | 85 | lin | est: cold start to hot board |
| cmx | 4.7e-06 | 3e-05 | log | est: effective MaixCAM input C, range set by the request |
| esrm | 0.002 | 0.01 | log | est: ceramic ESR |
| kc | 0.6 | 1.4 | lin | est +/-40 % on Ciss 645 pF, Crss 55 pF typ (spec, AOS AO3401A Rev 3.1) |
| aq3 | 0.46 | 2.2 | log | est: +/-20 mV pair mismatch, c13 |
| cbk | 0.001056 | 0.001584 | lin | est +/-20 % on 4 x 330 uF (spec nominal); tolerance sheet not reopened |
| rbk | 0.00125 | 0.005 | log | est: 2.5 mOhm is c13's; x0.5 to x2 |
| cout5 | 1e-05 | 4.4e-05 | log | est: regulator output C unpublished |
| esr5 | 0.002 | 0.015 | log | est |
| fc5 | 1e+04 | 4e+04 | log | est: loop crossover, unpublished; 10 to 40 kHz as electrical.md section 8 |
| voc | 3.3 | 4.35 | lin | spec range: LiHV full 4.35 V; 3.30 V the floor used in c8 and c13 |
| ib | 12 | 24 | lin | est: 24 A is the 70 % output limit (ELE-09); 12 A the second bring-up step |
| tedge | 1.5e-08 | 5e-08 | log | est: ESC edge; c11 ran 10 to 50 ns |
| ph | 0 | 1 | lin | calc: load step against the PWM edge, one whole 10.42 us period |
| mode | 0 | 3 | cat | est: locked, drifting (1.007/0.993/1.013) or braking, one third each |

Uniform (lin), log-uniform (log) or one third each (cat), Latin hypercube, seed 20261130. Every width is a bound, not a measured spread, so a share below is a share of this box, NOT a probability of failure. Outside the box: longer leads than 15 nH (the 22 nH point is in c13), regulator loops under 10 kHz, the boost's right-half-plane zero and its current ripple (the regulator is an averaged model, est).

Draws run: 104 without a capacitor, 17 of them with 22 uF (10 uF effective, est) at the MaixCAM end. Corners: 27.
The ngspice runs use a 1e-14 F shunt per node and gmin 1e-11 (the LTspice decks of c13 do too): some draws stall at the first step without it.

## Limits: draws and corners, no capacitor

| Quantity | Limit (tag) | Lowest or highest in the draws | Share over the limit, draws | Worst corner |
|---|---|---|---|---|
| MaixCAM 5 V pin, lowest | 4.40 V (est) | 4.319 V (L047) | 4 of 104 (4 %) | 4.197 V (C490_15n_4.7u_braking) |
| MaixCAM pin, lowest 1 us average | 4.40 V (est) | 4.335 V (L047) | 3 of 104 (3 %) | 4.239 V (D490_7.5n_4.7u_braking_co10) |
| Flow pin, lowest 1 us average | 4.5 V (spec) | 4.465 V (L012) | 2 of 104 (2 %) | 4.424 V (D490_7.5n_4.7u_braking_co10) |
| Flow pin, lowest instant | 4.5 V (spec, instant) | 4.395 V (L012) | 4 of 104 (4 %) | 4.369 V (D490_7.5n_4.7u_locked_co10) |
| XIAO UART margin, J3 clear of BAT+ | 0 (spec thresholds) | 0.513 V (L022) | 0 of 104 (0 %) | 0.488 V (C490_15n_4.7u_braking) |
| XIAO UART margin, J3 along BAT+ (forbidden) | 0 (spec thresholds) | 0.419 V (L022) | 0 of 104 (0 %) | 0.392 V (C490_15n_4.7u_braking) |
| MaixCAM pin, highest instant | 5.5 V (est, see below) | 5.391 V (L084) | 0 of 104 (0 %) | 5.612 V (HD525_7.5n_4.7u_locked_co10) |
| MaixCAM pin, highest 1 us average | 5.5 V (est, see below) | 5.386 V (L084) | 0 of 104 (0 %) | 5.573 V (HD525_7.5n_4.7u_locked_co10) |
| Flow pin, highest instant | 5.5 V (est, see below) | 5.548 V (L008) | 2 of 104 (2 %) | 5.701 V (HD525_7.5n_4.7u_locked_co10) |
| Flow pin, highest 1 us average | 5.5 V (est, see below) | 5.490 V (L008) | 0 of 104 (0 %) | 5.656 V (HD525_7.5n_4.7u_locked_co10) |
| 5V_IN, highest instant | 5.5 V (est, see below) | 5.560 V (L008) | 3 of 104 (3 %) | 5.714 V (HD525_7.5n_4.7u_locked_co10) |
| 5V_IN, highest 1 us average | 5.5 V (est, see below) | 5.499 V (L008) | 0 of 104 (0 %) | 5.665 V (HD525_7.5n_4.7u_locked_co10) |
| 5 V pad against Matrix ground | 5.5 V (est, see below) | 5.470 V (L084) | 0 of 104 (0 %) | 5.623 V (HD525_7.5n_4.7u_locked_co10) |
| XIAO VIN, highest | 5.5 V (est, see below) | 4.680 V (L084) | 0 of 104 (0 %) | 4.727 V (HD525_7.5n_4.7u_locked_co10) |

At 22 nH (outside the box) the UART margin is 0.28 V (review run quoted in `bringup.md`).

## The rail maximum: reviewer's 5.25 + 0.31 = 5.56 V

Confirmed at 5V_IN. Nominal parts, 7.5 nH, 24 A, 5.25 V set point, 4.35 V cell: 5.562 V instant, 5.496 V as a 1 us average; MaixCAM pin 5.359 V instant; flow pin 5.546 V.
Worst corner: 5V_IN 5.714 V, MaixCAM pin 5.612 V, 5V pad 5.623 V, XIAO VIN 4.727 V (the XIAO is behind two Schottkys, so the SGM6029's 5.5 V is not reached).
Parts on it: the feed, the XIAO's Schottky and the flow sensor lead (the flow pin follows 5V_IN). At the MaixCAM pin the highest is under 5.5 V with 22 uF output and 5.25 V (H525), and over it (5.61 V) only with 10 uF regulator output (HD525, corner). The flow sensor's maximum is not verified here. The TMI7003C, if fitted, is 5.5 V recommended, OVP 6.0 V typ, 7.0 V absolute (spec, V1.5). The peaks scale about 1:1 with the set point (calc from the corners): at a 5.10 V set point the 5.71 V corner is about 5.56 V at 5V_IN and 5.46 V at the MaixCAM pin. Which parts have a 5.5 V maximum is not settled: the flow sensor's is not verified here. Bring-up line 97 limits 5V to 5.5 V at no load only.

## Inputs that matter

Linear fit on standardised inputs over the draws, in mV per standard deviation of the input (a description of the box, not a prediction):

- MaixCAM lowest: vref +146, fc5 +43, cout5 +29, cmx +28, lself -17, drifting +13 mV (in-sample fit R2 0.99).
- flow lowest 1 us: vref +142, fc5 +44, cout5 +29, lself -20, drifting +18, ib -13 mV (in-sample fit R2 0.98).
- UART margin: lself -34, ib -29, drifting +25, rbk +4, voc +2, rcb -2 mV (in-sample fit R2 0.95).
- MaixCAM highest: vref +136, fc5 -44, cout5 -29, cmx -21, lself +13, aq3 -11 mV (in-sample fit R2 0.98).
- 5V_IN highest: vref +136, fc5 -45, drifting -30, cout5 -29, lself +27, ib +24 mV (in-sample fit R2 0.98).

## The 22 uF

Pairs (same draw, with and without): 17. The gain is 11 to 116 mV on the lowest, and the highest falls by 14 to 65 mV.

| Corner | Lowest without | Lowest with 22 uF |
|---|---|---|
| C490_7.5n_4.7u_locked | 4.409 | 4.479 |
| C490_7.5n_4.7u_braking | 4.376 | 4.450 |
| C490_7.5n_10u_locked | 4.462 | 4.501 |
| C490_7.5n_10u_braking | 4.430 | 4.468 |
| C490_7.5n_30u_locked | 4.526 | 4.544 |
| C490_7.5n_30u_braking | 4.487 | 4.503 |
| C490_15n_4.7u_locked | 4.271 | 4.413 |
| C490_15n_4.7u_braking | 4.197 | 4.402 |
| C490_15n_10u_locked | 4.370 | 4.444 |
| C490_15n_10u_braking | 4.354 | 4.430 |
| C490_15n_30u_locked | 4.477 | 4.500 |
| C490_15n_30u_braking | 4.461 | 4.482 |
| D490_7.5n_4.7u_locked_co10 | 4.242 | 4.332 |
| D490_7.5n_4.7u_braking_co10 | 4.215 | 4.303 |
| D490_7.5n_10u_locked_co10 | 4.300 | 4.360 |
| D490_7.5n_10u_braking_co10 | 4.277 | 4.329 |

Failing draws, no capacitor: ['L012', 'L041', 'L047', 'L102']; with 22 uF: L012 4.386, L041 4.443, L047 4.371, L102 not run.

## Step size and LTspice

Caps of 4, 2 and 1 ns give the same extremes to 0.04 mV on the worst low and worst high points. reltol was not swept. LTspice did not finish H525_nominal_locked. About 120 draws were planned; the Mac ran out of battery, so the first 104 of the 120-row hypercube ran and the strata are not complete.

- V_4n: MaixCAM lowest 4.19674 V, highest 5.09868 V, flow 1 us lowest 4.47478 V, 5V_IN highest 5.31494 V, UART 0.4881 V
- C490_15n_4.7u_braking: MaixCAM lowest 4.19675 V, highest 5.09868 V, flow 1 us lowest 4.47477 V, 5V_IN highest 5.31495 V, UART 0.4881 V
- V_1n: MaixCAM lowest 4.19676 V, highest 5.09868 V, flow 1 us lowest 4.47478 V, 5V_IN highest 5.31495 V, UART 0.4881 V

| Point | MaixCAM lowest ng / LT | MaixCAM highest ng / LT | Flow 1 us ng / LT | 5V_IN highest ng / LT | UART ng / LT |
|---|---|---|---|---|---|
| D490_7.5n_4.7u_braking_co10 | 4.215 / 4.237 | 5.163 / 5.188 | 4.424 / 4.451 | 5.373 / 5.399 | 0.643 / 0.650 |
| C490_15n_4.7u_braking | 4.197 / 4.225 | 5.099 / 5.115 | 4.475 / 4.493 | 5.315 / 5.322 | 0.488 / 0.507 |
| HD525_7.5n_4.7u_locked_co10 | 4.764 / 4.750 | 5.612 / 5.579 | 4.875 / 4.857 | 5.714 / 5.699 | 0.647 / 0.648 |
| D490_7.5n_4.7u_locked_co10 | 4.242 / 4.229 | 5.261 / 5.232 | 4.437 / 4.420 | 5.457 / 5.437 | 0.647 / 0.648 |
| C490_15n_4.7u_locked | 4.271 / 4.298 | 5.136 / 5.129 | 4.531 / 4.529 | 5.437 / 5.408 | 0.490 / 0.506 |
| C490_15n_10u_braking | 4.354 / 4.380 | 5.016 / 5.039 | 4.472 / 4.489 | 5.308 / 5.314 | 0.489 / 0.508 |
| C490_7.5n_4.7u_braking | 4.376 / 4.399 | 5.003 / 5.024 | 4.585 / 4.610 | 5.226 / 5.250 | 0.644 / 0.652 |
| D490_7.5n_10u_braking_co10 | 4.277 / 4.298 | 5.102 / 5.128 | 4.446 / 4.475 | 5.346 / 5.370 | 0.644 / 0.650 |
| C490_15n_10u_locked | 4.370 / 4.385 | 5.047 / 5.031 | 4.541 / 4.544 | 5.425 / 5.399 | 0.500 / 0.510 |
| C490_7.5n_10u_braking | 4.430 / 4.451 | 4.957 / 4.982 | 4.588 / 4.615 | 5.218 / 5.241 | 0.644 / 0.652 |
| C490_7.5n_4.7u_locked | 4.409 / 4.398 | 5.072 / 5.045 | 4.609 / 4.592 | 5.291 / 5.255 | 0.648 / 0.648 |
| D490_7.5n_10u_locked_co10 | 4.300 / 4.284 | 5.192 / 5.166 | 4.459 / 4.442 | 5.437 / 5.413 | 0.648 / 0.648 |

Worst difference in this set: 28 mV on the MaixCAM pin. LTspice ran from the command line through the app's wine, as the repo's run_rev_e_pwr.sh does: mcp__ltspice__run_simulation uses ngspice here by default, and refused an .asc because the macOS app cannot netlist. mcp__ltspice__validate_netlist linted the decks (13 warnings, all from the split .include files).

## MaixCAM Lite input limit

Read 30 November 2026.
- LicheeRV Nano schematic 70418 Rev 1.4, 24-3-28 (opened): VBUS carries C25 and C26, 2 x 10 uF (spec), and R65 0R ties VBUS to VSYS; VSYS carries C30 10 uF (spec) and the TMI7003C (U4) VIN1 to VIN3. So 30 uF nominal, about half at 5 V bias (est), on that board.
- TMI7003C V1.5 (opened): 2.5 to 5.5 V input (spec), 2.3 V UVLO typ, 6.0 V OVP typ, 7.0 V absolute maximum (spec).
- **Not verified: that the MaixCAM Lite uses the 70418 board.** Sipeed's MaixCAM pages say MaixCAM is based on the LicheeRV Nano core board and link the Nano schematic folder. No revision, and no Lite schematic, is named there. A Lite is mentioned only as a screenless version.
- The limit stays 4.40 V (est). The board in hand decides: read the silkscreen revision and the PMIC marking, then section 9's capacitance step.
- If it is the 70418 board the pin's true floor is the PMIC UVLO, 2.3 V typ, 2.5 V recommended minimum, and the 4.40 V figure is a comfort margin. Nothing in this study goes near 2.5 V (lowest 4.20 V, sim).

## Verdict on the 22 uF

Justified as the default fit at the MaixCAM end, on this evidence (sim, est inputs): it raised the pin in every pair run, and it lowered the peak in every pair run, and it costs 2 hand joints and about 0.02 g (est). It does not cover the worst corners: see the table, a 10 uF regulator output or a 15 nH lead with a 4.7 uF MaixCAM can stay under 4.40 V. It moves the flow pin by about 5 to 40 mV and the UART not at all, which the lead and the set point set. It is not a substitute for the 10 mm lead or the set point reading. The owner decides.

