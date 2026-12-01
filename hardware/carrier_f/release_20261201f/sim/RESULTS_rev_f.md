# Release f: circuits rerun on the redrawn carrier

Design calculation. Nothing is built or measured. Tags: (sim) both programs unless one is named, (calc), (est), (spec).
Board: `hardware/carrier_f/carrier.kicad_pcb`, md5 **ec8d2477074f802239f8b588ac9de852**. Runs started on the first redraw (md5 ed8826d6) were stopped, deleted and rerun; none is quoted.
ngspice 46 and LTspice 26.0.2 (through the app's wine, as release e). The ltspice MCP was not used. Scripts: `setup_rev_f.py` (inputs), `run_ng.py`, `run_lt.py`, `lt_retry.py`, `rev_e_c13_sens.py`, `worst_case/wc_gen.py` and `wc_lt.py`, `summarise_rev_f.py`.

## What changed in the decks

| Input | Release e | Release f | Tag |
|---|---|---|---|
| Battery copper, two packs / one fuse open, mOhm | 1.61 / 2.89 | 1.74 / 2.51 | calc, `copper_solve.py`, 35 um, 20 C |
| Copper per pack branch, +25 % hot | 3.18 | 1.94 | calc, branch 2 x (2.514 - 1.740) = 1.55 |
| Copper shared by both packs, +25 % hot | 0.43 | 1.21 | calc, 0.965 cold: 0.74 BAT+ and 0.22 BAT- |
| BAT lead loop | 7.5 nH (10 mm rule) and 15 nH | the same | est. As drawn (5.7 and 7.9 mm, 3.3 mm apart, 20 AWG, gauge unread): 5.4 nH loop, 3.5 nH in BAT- (calc), run as case "drawn" |
| 5 V link | 30 mm in resistance (6.4 + 0.8 mOhm), 15 nH | 30 mm: 6.39 + 0.8 mOhm, so unchanged at 7.2; 15, 25, 35 nH | calc / est. Matrix 5V pad (9.44, 10.61) to WP7 is 23.8 mm in plan (calc). A lone 30 mm 28 AWG wire is 31 nH (calc), so 25 and 35 bracket it and 15 is low |
| 5 V feed WP7 to J6.2 | 7.40 mOhm | 7.45 mOhm (2.94 + 0.60 + 0.16 + 3.76) | calc, `check_feed.py`, PASS against 10 |
| GND J6.1 to BAT- | 7.66 mOhm | 7.62 mOhm | calc |
| Q11 tap | 3.6 to 3.9 mV | 3.6 to 3.9 mV | calc |

The shared copper is put in BAT+ as release e did (main case, worse when running). Cases gnd7 and gnd15 put its 0.28 mOhm of GND in BAT- (worse when braking). Both are reported.
The release e numbers below are from release e's own logs.

## Limits

"Worst f" is the worst of the two programs and of 15, 25 and 35 nH, set point 4.90 V, 2.5 W peak and XIAO burst together, unless it says otherwise.

| Limit | Case | Worst e V | Worst f V | Margin f | Result |
|---|---|---|---|---|---|
| MaixCAM pin 4.40 V (est) | c12, quiet ground | 4.641 | 4.640 | +0.240 | PASS |
| MaixCAM pin 4.40 V | c13, 7.5 nH lead (hard rule) | 4.443 (LT) | 4.446 (LT, locked) | +0.046 | PASS, +3 mV on e |
| MaixCAM pin 4.40 V | c13, lead as drawn, link 25 nH (ngspice) | not run | 4.458 (braking) | +0.058 | PASS |
| MaixCAM pin 4.40 V | c13, 15 nH lead | 4.424 | 4.423 | +0.023 | PASS, 1 mV less than e |
| MaixCAM pin 4.40 V | sensitivity, 7.5 nH, MaixCAM 10 uF (Ciss +40 %, 85 C, 3.30 V cell) (ngspice) | 4.440 | 4.441 (85 C, 35 nH) | +0.041 | PASS |
| MaixCAM pin 4.40 V | sensitivity, 7.5 nH, MaixCAM 4.7 uF, nothing added (ngspice) | 4.370 | 4.370 | -0.030 | **FAIL, as e** |
| MaixCAM pin 4.40 V | the same with 10 uF effective added at its end (the 22 uF fit) (ngspice) | 4.476 | 4.479 | +0.079 | PASS |
| MaixCAM pin 4.40 V | sensitivity, 15 nH lead, 85 C (ngspice) | 4.397 | 4.396 | -0.004 | **FAIL, as e (-0.003)** |
| MaixCAM pin 4.40 V | sensitivity, 15 nH lead, 3.30 V cell through real pads and Ciss +40 % (ngspice) | 4.421 | 4.398 (15 nH link), 4.410 (25), 4.420 (35) | -0.002 | **FAIL, 2 mV, at a 15 nH link only; a new crossing against e (+0.021).** At 25 and 35 nH, where a 30 mm wire lies, +10 and +20 mV. The 15 and 25 nH runs needed a 1e-14 F shunt; the 35 nH run gives 4.420 with and without it and the 15 nH run 4.398 at 1e-14 and 1e-13, so it is the circuit, not the shunt. 23 mV under e at the same link, from copper alone, so this point is sensitive |
| MaixCAM pin 4.40 V | sensitivity, 15 nH lead, MaixCAM 4.7 uF (ngspice) | 4.280 | 4.281 | -0.119 | **FAIL, as e** |
| MaixCAM pin 4.40 V | c14 corner, 7.5 nH, 4.7 uF, all else adverse | 4.376 | 4.372 (35 nH) | -0.028 | **FAIL, as e**; with 22 uF 4.449, PASS |
| MaixCAM pin 4.40 V | c14 corner, 7.5 nH, regulator output 10 uF, 4.7 uF | 4.215 | 4.211 (35 nH) | -0.189 | **FAIL, as e**; with 22 uF 4.301, still FAIL by 0.099 |
| Flow 4.5 V (spec), 1 us average | c13, 7.5 nH lead | 4.586 (LT) | 4.590 (LT) | +0.090 | PASS |
| Flow 4.5 V, instant | c13, 7.5 nH lead | 4.495 (LT), 4.521 ngspice | 4.504 (LT), 4.528 ngspice | +0.004 | PASS by 4 mV (e failed by 5 mV in LTspice) |
| Flow 4.5 V, 1 us average | shared GND copper in BAT- (gnd7), and lead as drawn, braking (ngspice) | not run | 4.594, 4.594 | +0.094 | PASS |
| Flow 4.5 V, 1 us average | c13, 15 nH lead, braking | 4.475 | 4.472 (gnd15 4.467) | -0.033 | **FAIL, as e (-0.025)** |
| Flow 4.5 V, instant | c13, 15 nH lead, braking | 4.381 | 4.378 (gnd15 4.370) | -0.130 | **FAIL, as e** |
| Flow 4.5 V, 1 us average | c14, 7.5 nH, 10 uF regulator output | 4.424 | 4.420 (LT, locked) | -0.080 | **FAIL, as e** |
| UART margin, 0 (spec thresholds), J3 clear of BAT+ | c11, 15 nH / 7.5 nH lead | +0.504 | +0.508 / +0.645 | | PASS |
| UART margin, J3 along BAT+ (forbidden) | c11, 15 nH / 7.5 nH | +0.397 ng, +0.407 LT | +0.403 ng, +0.414 LT / +0.551 ng | | PASS; also now over the 0.40 V e missed by 3 mV |
| Pad minimum 2.85 V (BetaFPV's newer board), 24 A locked, 3.15 V loaded reading | c7, 15 nH lead link | 2.709 | 2.715 | -0.135 | **FAIL, as e (-0.141)** |
| Pad minimum 2.85 V | the same, 7.5 nH lead link (ngspice) | not run | 2.966 | +0.116 | PASS |
| Pad minimum 2.5 V (stop assumed, est) | c7, 15 nH, same reading | 2.709 | 2.715 | +0.215 | PASS |
| 5 V rail 5.5 V (est) | c14 HD525, 7.5 nH | 5.714 | 5.716 (ngspice) | -0.216 | **FAIL, as e** |

Not run in release f: c9, c8 and release e's c14 random draws. Four H525 corners at 15 nH and eight H525 ones at 35 nH stalled in ngspice and are missing; the 25 nH H525 corners at 7.5 nH did run. One H525 run (7.5n, 30u, locked) gave a false result (the pin never saw its load step) and was rerun at cshunt 1e-13 (5.007 V lowest, as e). Three LTspice c13 decks stopped with "Iteration limit reached" and were rerun at cshunt 1e-13 (`lt_retry.py`). LTspice runs of 0.5 A are at 4.90 and 5.10 V only. The programs differ by up to 29 mV on the MaixCAM pin in c14 (28 mV in release e) and by 26 mV in c13.
c12 is within 1 mV of release e, the c14 high corners within 10 mV, the c7b capacitor peaks within 30 mV (all lower or within 4 mV). The UART along-BAT+ worst c14 corner is +0.396 V (e +0.392), clear of BAT+ +0.492 V (e +0.488).

## Does the longer 5 V link matter?

No limit fails because of a longer link. One 15 nH lead sensitivity case fails at a 15 nH link and passes at 25 and 35 nH, so there the longer wire helps. From 15 to 35 nH otherwise the MaixCAM pin moves by at most 1 mV at 7.5 nH (2.5 W), at most 5 mV at 15 nH, and the flow 1 us average by at most 6 mV (worst -4 mV at 7.5 nH, braking). In c14 the worst step is -5 mV (4.377 to 4.372).
The resistance is unchanged at 30 mm, so the added loss is 0.
The cause of every failure above is release e's: the 15 nH lead, a 4.7 uF MaixCAM input, the 10 uF regulator output, the 24 A braking ground bounce, or a set point of 4.90 V. None comes from the link. What changing it does:

| What-if, 7.5 nH lead, 25 nH link unless named (ngspice) | MaixCAM lowest locked / braking | Flow 1 us, locked / braking |
|---|---|---|
| 28 AWG, as planned | 4.472 / 4.462 | 4.613 / 4.602 |
| 24 AWG (3.3 mOhm with the 0.8 mOhm return) | 4.475 / 4.460 | 4.615 / 4.605 |
| Second 5 V pad 8 mm away near carrier (9.4, 10.6), 8 nH, 2.5 mOhm (board change) | 4.477 / 4.460 | 4.617 / 4.611 |
| Ground wire twisted with the link, 31 nH, 8.4 mOhm, coupling 0.6 (est) | 4.540 / 4.512 | 4.674 / 4.650 |

The twisted ground is the only one that helps (about +50 to +68 mV on the MaixCAM pin, +48 to +61 mV on the flow), because it is a second ground path around the BAT- lead. It is not needed for any limit here. It also takes a DC share of the motor return of about 9 % (0.8 of 9.2 mOhm, calc, 2 A at 24 A) in 28 AWG, and the design says there is no separate ground link, so it is a wiring rule change that needs its own check. A second 5 V pad and thicker wire gain 5 mV or less on the MaixCAM pin (9 mV on the flow average), so they are not worth a board change.

## Other points

- c6: pads at 24 A with two packs fall 4 mV, with one fuse open rise 11 mV. Hard-short fuse opening with two packs is 16.8 ms (e 16.3) and 32.6 ms (e 31.5) for 1 mOhm; the 20 mOhm short 246 ms (e 241) and 902 ms (e 876). With one fuse open it is 11.3 ms (e 11.8). The resistive residual risk is unchanged: about 40.1 mOhm at 3.40 V and 55.2 mOhm at 4.35 V hold each fuse under 31.6 A (e 40.3, 55.3).
- Unmatched packs at 0.75 V: 17.3 A (e 16.3), because the branch copper is lower (sim). The release e rule for packs is not changed by this.
- c7: A rms per capacitor at 24 A locked 4.67 (e 4.70), drifting 2.27 (e 2.29). Pad ripple 0.889 V (e 0.879).
- Thermal (calc): a capacitor pad reaches 105 C after 37.2 s of a two-pack burst (e 36.0) and 10.8 s with one fuse open (e 8.0), 35 um copper. The 10 s burst limit stands; one fuse open has 0.8 s.
- Bus peaks at 4.35 V: capacitors 4.68 V (e 4.69) two packs and 4.87 V (e 4.90) one fuse open. Pads 6.23 V (e 6.25) and 6.42 V (e 6.45) on the 30 ns edge with a 15 nH link, braking, LTspice.
- c11 was rerun because the battery copper is an input. Release f turns the Matrix: TX2 and RX2 are at (-9.8, -15.2) and (-9.7, -16.7). J3 is at (8, 52.4), 70 mm away straight (calc). The decks assume 100 mm of wire (80 nH, est), which leaves 30 mm for the path round the board. Keep J3 off the BAT+ lead.
- Lead as drawn (5.4 nH): MaixCAM 4.478 / 4.458, flow 1 us 4.621 / 4.594, Matrix ground against carrier ground -0.48 to +0.48 V (ngspice). The 7.5 nH rule case (4.472 / 4.462) is 4 mV above it on the MaixCAM pin and 8 mV on the flow average (4.602) when braking, so it does not quite bound the drawn lead there. Both still pass. Likely cause: weaker coupling (k 0.29 as drawn against 0.5 assumed, calc), so lay the pair together.
- Open, unchanged: Matrix regulator stop voltage and set point, MaixCAM board revision and input capacitance, lead gauge, flow sensor maximum, Matrix pad input limit.

## Tables

### c6 pads under load, V (ngspice; LTspice in brackets)

| Packs | Cell | 8.7 A, e | 8.7 A, f | 24 A, e | 24 A, f | Change at 24 A mV |
|---|---|---|---|---|---|---|
| 2 | 4.35 | 4.232 | 4.231 (4.231) | 4.026 | 4.022 (4.022) | -4 |
| 2 | 3.70 | 3.582 | 3.581 (3.581) | 3.376 | 3.372 (3.372) | -4 |
| 2 | 3.40 | 3.282 | 3.281 (3.281) | 3.076 | 3.072 (3.072) | -4 |
| 1 fuse open | 4.35 | 4.133 | 4.137 (4.137) | 3.750 | 3.761 (3.761) | +11 |
| 1 fuse open | 3.70 | 3.483 | 3.487 (3.487) | 3.100 | 3.111 (3.111) | +11 |
| 1 fuse open | 3.40 | 3.183 | 3.187 (3.187) | 2.800 | 2.811 (2.811) | +11 |

### c6 hard shorts: peak A in fuse 1 and 20 A fuse opening, ms

| Short | Packs | Cell | Peak e | Peak f (LT) | Opens e | Opens f (LT) | 25 A opens e | 25 A opens f |
|---|---|---|---|---|---|---|---|---|
| 1 mOhm | 2 | 4.35 | 176.9 | 172.6 (172.1) | 16.3 | 16.8 (16.8) | 27.9 | 28.7 |
| 20 mOhm | 2 | 4.35 | 69.0 | 68.7 (68.7) | 240.9 | 246.3 (246.3) | 790.5 | 821.3 |
| 1 mOhm | 2 | 3.40 | 138.3 | 134.9 (134.5) | 31.5 | 32.6 (32.6) | 51.3 | 52.9 |
| 20 mOhm | 2 | 3.40 | 53.9 | 53.7 (53.7) | 875.7 | 902.1 (902.1) | over 1500 | over 1500 |
| 1 mOhm | 1 fuse open | 4.35 | 202.4 | 203.2 (202.6) | 11.8 | 11.3 (11.3) | 20.4 | 19.4 |
| 20 mOhm | 1 fuse open | 4.35 | 106.1 | 107.3 (107.3) | 60.4 | 58.6 (58.6) | 92.9 | 90.3 |
| 1 mOhm | 1 fuse open | 3.40 | 157.9 | 158.7 (158.4) | 22.3 | 21.1 (21.1) | 37.4 | 35.5 |
| 20 mOhm | 1 fuse open | 3.40 | 82.9 | 83.9 (83.9) | 123.7 | 118.8 (118.8) | 231.3 | 217.9 |

### c6 resistive faults, two packs: A per fuse (31.6 A is the start of the average curve)

| Fault mOhm | Cell | e | f (LT) |
|---|---|---|---|
| 20 | 4.35 | 64.9 | 64.6 (64.6) |
| 40 | 4.35 | 40.6 | 40.5 (40.5) |
| 45 | 4.35 | 37.2 | 37.1 (37.1) |
| 50 | 4.35 | 34.2 | 34.2 (34.2) |
| 55 | 4.35 | 31.7 | 31.7 (31.7) |
| 60 | 4.35 | 29.6 | 29.5 (29.5) |
| 20 | 3.40 | 50.7 | 50.5 (50.5) |
| 40 | 3.40 | 31.8 | 31.7 (31.7) |
| 45 | 3.40 | 29.1 | 29.0 (29.0) |
| 50 | 3.40 | 26.8 | 26.7 (26.7) |
| 55 | 3.40 | 24.8 | 24.8 (24.8) |
| 60 | 3.40 | 23.1 | 23.1 (23.1) |

Release e, 4.35 V: the fault that holds each fuse at 31.6 A is 55.3 mOhm.

Release e, 3.40 V: the fault that holds each fuse at 31.6 A is 40.3 mOhm.

Release f, 4.35 V: the fault that holds each fuse at 31.6 A is 55.2 mOhm.

Release f, 3.40 V: the fault that holds each fuse at 31.6 A is 40.1 mOhm.

Unmatched packs: by 0.05 V: 1.15099 A between the packs; by 0.30 V: 6.90592 A between the packs; by 0.75 V: 17.2648 A between the packs. Release e: by 0.05 V: 1.08883 A between the packs; by 0.30 V: 6.53296 A between the packs; by 0.75 V: 16.3324 A between the packs

### c7 bank, 24 A, lead link 15 nH as release e, and 7.5 nH

| Cell | Case | Ripple e | Ripple f (LT) | Pads lowest e | Pads lowest f (LT) | Pads lowest f, 7.5 nH | A rms per part e | f (LT) | Mean minus lowest e / f | Lead drop peak e / f / f 7.5 nH |
|---|---|---|---|---|---|---|---|---|---|---|
| 3.60 | 2 packs locked | 0.879 | 0.889 (0.889) | 2.865 | 2.866 (2.867) | 3.117 | 4.70 | 4.67 (4.67) | 0.441 / 0.435 | 1.26 / 1.22 / 0.55 |
| 3.60 | 2 packs drifting | 0.636 | 0.641 (0.642) | 2.931 | 2.933 (2.933) | 3.143 | 2.29 | 2.27 (2.27) | 0.374 / 0.368 | 0.72 / 0.70 / 0.41 |
| 3.60 | 1 fuse open locked | 0.881 | 0.885 (0.886) | 2.619 | 2.640 (2.639) | 2.888 | 4.88 | 4.83 (4.83) | 0.440 / 0.430 | 1.20 / 1.27 / 0.54 |
| 3.60 | 1 fuse open drifting | 0.634 | 0.640 (0.641) | 2.687 | 2.706 (2.705) | 2.914 | 2.37 | 2.35 (2.35) | 0.372 / 0.364 | 0.67 / 0.70 / 0.46 |
| 3.30 | 2 packs locked | 0.883 | 0.889 (0.889) | 2.562 | 2.566 (2.567) | 2.817 | 4.70 | 4.67 (4.67) | 0.443 / 0.435 | 1.26 / 1.22 / 0.55 |
| 3.30 | 2 packs drifting | 0.635 | 0.641 (0.642) | 2.630 | 2.633 (2.633) | 2.843 | 2.29 | 2.27 (2.27) | 0.375 / 0.368 | 0.75 / 0.69 / 0.46 |
| 3.30 | 1 fuse open locked | 0.881 | 0.885 (0.886) | 2.318 | 2.340 (2.339) | 2.588 | 4.88 | 4.83 (4.83) | 0.441 / 0.431 | 1.21 / 1.27 / 0.54 |
| 3.30 | 1 fuse open drifting | 0.634 | 0.640 (0.641) | 2.387 | 2.406 (2.405) | 2.614 | 2.37 | 2.35 (2.35) | 0.372 / 0.364 | 0.74 / 0.70 / 0.46 |

Pads lowest when the loaded reading is 3.15 V, 24 A locked: e 2.709, f 2.715, f with a 7.5 nH lead 2.966 V (ngspice).

### c7b peak bus, 4.35 V cell, V

| Mode | Case | Bank peak e | f (LT) | Pads 1 us e | f (LT) | Pads raw edge e | f (LT) | f 7.5 nH: bank / 1 us / raw |
|---|---|---|---|---|---|---|---|---|
| run | 2 packs locked | 4.311 | 4.314 (4.314) | 4.627 | 4.612 (4.612) | 5.113 | 5.115 (5.459) | 4.354 / 4.390 / 4.982 |
| run | 2 packs drifting | 4.300 | 4.303 (4.303) | 4.461 | 4.456 (4.457) | 4.711 | 4.694 (4.922) | 4.314 / 4.350 / 4.607 |
| run | 1 fuse open locked | 4.211 | 4.219 (4.219) | 4.464 | 4.457 (4.458) | 4.964 | 4.989 (5.264) | 4.242 / 4.293 / 4.810 |
| run | 1 fuse open drifting | 4.202 | 4.210 (4.210) | 4.331 | 4.333 (4.334) | 4.541 | 4.537 (4.653) | 4.216 / 4.244 / 4.461 |
| brake | 2 packs locked | 4.657 | 4.636 (4.675) | 5.053 | 5.049 (5.048) | 5.925 | 5.876 (6.227) | 4.647 / 4.798 / 5.327 |
| brake | 2 packs drifting | 4.641 | 4.624 (4.632) | 4.985 | 4.982 (4.983) | 5.395 | 5.410 (5.446) | 4.633 / 4.773 / 5.087 |
| brake | 1 fuse open locked | 4.862 | 4.838 (4.872) | 5.262 | 5.242 (5.242) | 6.077 | 6.108 (6.417) | 4.852 / 4.993 / 5.550 |
| brake | 1 fuse open drifting | 4.853 | 4.823 (4.831) | 5.194 | 5.175 (5.176) | 5.611 | 5.591 (5.630) | 4.826 / 4.968 / 5.255 |

### c11 UART margin, V (C5 fitted, 50 nH return, worst of edges 10 to 50 ns)

| Case | e, 15 nH lead | f, 15 nH | f, 7.5 nH |
|---|---|---|---|
| locked, J3 away | 0.504 | 0.508 | 0.645 |
| locked, J3 along BAT+ | 0.397 | 0.403 | 0.551 |
| braking, J3 away | 0.504 | 0.508 | 0.645 |
| braking, J3 along BAT+ | 0.397 | 0.403 | 0.551 |

### c11 LTspice margin, V

| Case, edge, return | e | f |
|---|---|---|
| 3, 30 ns, 0 nH | 0.407 | 0.414 |
| 3, 30 ns, 50 nH | 0.407 | 0.414 |
| 3, 10 ns, 50 nH | 0.407 | 0.414 |
| 9, 30 ns, 0 nH | 0.407 | 0.414 |
| 9, 30 ns, 50 nH | 0.407 | 0.414 |
| 9, 10 ns, 50 nH | 0.407 | 0.414 |

### c12 quiet ground, MaixCAM pin lowest V (LTspice in brackets, 4.90 V only)

| Case | Set point | e | f 15 nH | f 25 nH | f 35 nH | Flow lowest e / f 25 nH | Margin to 4.40, f worst |
|---|---|---|---|---|---|---|---|
| 1 | 4.90 | 4.700 | 4.700 (4.699) | 4.700 (4.699) | 4.700 (4.699) | 4.798 / 4.798 | +0.300 |
| 1 | 5.00 | 4.802 | 4.801 | 4.801 | 4.801 | 4.898 / 4.898 | +0.401 |
| 1 | 5.10 | 4.902 | 4.902 | 4.902 | 4.902 | 4.998 / 4.998 | +0.502 |
| 2 | 4.90 | 4.717 | 4.717 (4.716) | 4.717 (4.715) | 4.717 (4.715) | 4.798 / 4.798 | +0.317 |
| 2 | 5.00 | 4.819 | 4.819 | 4.819 | 4.819 | 4.898 / 4.898 | +0.419 |
| 2 | 5.10 | 4.920 | 4.920 | 4.920 | 4.920 | 4.998 / 4.998 | +0.520 |
| 3 | 4.90 | 4.641 | 4.641 (4.640) | 4.641 (4.640) | 4.641 (4.640) | 4.783 / 4.783 | +0.241 |
| 3 | 5.00 | 4.745 | 4.745 | 4.745 | 4.745 | 4.885 / 4.885 | +0.345 |
| 3 | 5.10 | 4.850 | 4.849 | 4.849 | 4.849 | 4.987 / 4.987 | +0.449 |

c12 back-feed (ngspice), largest into the rail mA / Q11 reverse VEB V: e: 0.072 / 4.12 ; f: 0.072 / 4.12

### c13 MaixCAM pin lowest V, lead 7.5 nH, set point 4.90 V. ngspice (LTspice)

| Load | Mode | e (link 15 nH) | f 15 nH | f 25 nH | f 35 nH | Worst margin to 4.40 f | Flow instant, e | f 15 / 25 / 35 | Flow 1 us, e | f 15 / 25 / 35 (LT 25) |
|---|---|---|---|---|---|---|---|---|---|---|
| w25 | locked | 4.470 (4.443) | 4.472 (4.446) | 4.472 (4.446) | 4.472 (4.448) | +0.046 | 4.521 | 4.528 / 4.529 / 4.533 | 4.610 | 4.613 / 4.613 / 4.613 (4.590) |
| w25 | drifting | 4.523 (4.506) | 4.523 (4.506) | 4.523 (4.506) | 4.522 (4.506) | +0.106 | 4.631 | 4.632 / 4.632 / 4.632 | 4.658 | 4.658 / 4.658 / 4.658 (4.643) |
| w25 | braking | 4.450 (4.468) | 4.463 (4.469) | 4.462 (4.467) | 4.463 (4.466) | +0.062 | 4.557 | 4.555 / 4.552 / 4.552 | 4.608 | 4.605 / 4.602 / 4.601 (4.637) |
| a05 | locked | 4.499 (4.474) | 4.501 | 4.500 (4.475) | 4.500 | +0.075 | 4.535 | 4.542 / 4.543 / 4.546 | 4.625 | 4.628 / 4.628 / 4.628 (4.606) |
| a05 | drifting | 4.546 (4.530) | 4.547 | 4.546 (4.530) | 4.546 | +0.130 | 4.647 | 4.648 / 4.648 / 4.648 | 4.673 | 4.674 / 4.674 / 4.674 (4.659) |
| a05 | braking | 4.479 (4.500) | 4.480 | 4.478 (4.498) | 4.478 | +0.078 | 4.573 | 4.571 / 4.566 / 4.564 | 4.624 | 4.623 / 4.621 / 4.619 (4.653) |

### c13 MaixCAM pin lowest V, lead 15 nH, set point 4.90 V. ngspice (LTspice)

| Load | Mode | e (link 15 nH) | f 15 nH | f 25 nH | f 35 nH | Worst margin to 4.40 f | Flow instant, e | f 15 / 25 / 35 | Flow 1 us, e | f 15 / 25 / 35 (LT 25) |
|---|---|---|---|---|---|---|---|---|---|---|
| w25 | locked | 4.424 (4.440) | 4.424 (4.435) | 4.423 (4.435) | 4.423 (4.435) | +0.023 | 4.476 | 4.469 / 4.469 / 4.472 | 4.564 | 4.561 / 4.560 / 4.561 (4.556) |
| w25 | drifting | 4.482 (4.468) | 4.482 (4.468) | 4.482 (4.468) | 4.482 (4.468) | +0.068 | 4.588 | 4.592 / 4.590 / 4.589 | 4.621 | 4.620 / 4.620 / 4.620 (4.612) |
| w25 | braking | 4.441 (4.455) | 4.441 (4.457) | 4.444 (4.459) | 4.446 (4.462) | +0.041 | 4.381 | 4.385 / 4.380 / 4.378 | 4.475 | 4.478 / 4.475 / 4.472 (4.493) |
| a05 | locked | 4.456 (4.465) | 4.458 | 4.457 (4.453) | 4.456 | +0.053 | 4.490 | 4.483 / 4.482 / 4.485 | 4.580 | 4.578 / 4.576 / 4.576 (4.572) |
| a05 | drifting | 4.507 (4.494) | 4.507 | 4.507 (4.493) | 4.507 | +0.093 | 4.602 | 4.607 / 4.604 / 4.602 | 4.638 | 4.636 / 4.636 / 4.636 (4.629) |
| a05 | braking | 4.483 (4.494) | 4.483 | 4.485 (4.499) | 4.487 | +0.083 | 4.397 | 4.400 / 4.395 / 4.394 | 4.491 | 4.494 / 4.491 / 4.488 (4.508) |

Worst of all c13 points at 4.90 V, both programs, release f (release e): lead 7.5 nH mxmin: 4.446 (4.443); lead 7.5 nH flmin: 4.504 (4.495); lead 7.5 nH flfmin: 4.590 (4.586); lead 15 nH mxmin: 4.423 (4.424); lead 15 nH flmin: 4.378 (4.381); lead 15 nH flfmin: 4.472 (4.475)

### c13 all set points, link 25 nH, MaixCAM pin lowest V (ngspice f / LTspice f / worse of e's two)

| Lead | Load | Mode | 4.90 | 4.95 | 5.00 | 5.05 | 5.10 |
|---|---|---|---|---|---|---|---|
| 7.5 | w25 | locked | 4.472 / 4.446 / 4.443 | 4.525 / 4.499 / 4.497 | 4.578 / 4.552 / 4.550 | 4.631 / 4.605 / 4.603 | 4.684 / 4.658 / 4.656 |
| 7.5 | w25 | drifting | 4.523 / 4.506 / 4.506 | 4.575 / 4.558 / 4.558 | 4.627 / 4.610 / 4.610 | 4.679 / 4.662 / 4.662 | 4.731 / 4.714 / 4.714 |
| 7.5 | w25 | braking | 4.462 / 4.467 / 4.450 | 4.513 / 4.520 / 4.503 | 4.562 / 4.573 / 4.555 | 4.612 / 4.627 / 4.608 | 4.662 / 4.680 / 4.660 |
| 7.5 | a05 | locked | 4.500 / 4.475 / 4.474 | 4.551 / - / 4.524 | 4.601 / - / 4.575 | 4.652 / - / 4.625 | 4.702 / 4.677 / 4.676 |
| 7.5 | a05 | drifting | 4.546 / 4.530 / 4.530 | 4.596 / - / 4.580 | 4.646 / - / 4.630 | 4.696 / - / 4.680 | 4.746 / 4.730 / 4.730 |
| 7.5 | a05 | braking | 4.478 / 4.498 / 4.479 | 4.528 / - / 4.529 | 4.578 / - / 4.579 | 4.628 / - / 4.629 | 4.679 / 4.699 / 4.680 |
| 15 | w25 | locked | 4.423 / 4.435 / 4.424 | 4.477 / 4.487 / 4.477 | 4.531 / 4.539 / 4.531 | 4.585 / 4.591 / 4.585 | 4.638 / 4.642 / 4.638 |
| 15 | w25 | drifting | 4.482 / 4.468 / 4.468 | 4.534 / 4.520 / 4.521 | 4.587 / 4.573 / 4.573 | 4.639 / 4.625 / 4.625 | 4.691 / 4.677 / 4.678 |
| 15 | w25 | braking | 4.444 / 4.459 / 4.441 | 4.499 / 4.514 / 4.496 | 4.554 / 4.569 / 4.551 | 4.609 / 4.624 / 4.606 | 4.663 / 4.679 / 4.661 |
| 15 | a05 | locked | 4.457 / 4.453 / 4.456 | 4.507 / - / 4.507 | 4.558 / - / 4.558 | 4.609 / - / 4.608 | 4.659 / 4.649 / 4.659 |
| 15 | a05 | drifting | 4.507 / 4.493 / 4.494 | 4.557 / - / 4.544 | 4.607 / - / 4.594 | 4.657 / - / 4.644 | 4.707 / 4.694 / 4.694 |
| 15 | a05 | braking | 4.485 / 4.499 / 4.483 | 4.536 / - / 4.533 | 4.586 / - / 4.584 | 4.637 / - / 4.635 | 4.688 / 4.701 / 4.685 |

### c13 other cases, 4.90 V, 2.5 W, ngspice (link 25 nH unless named)

| Case | Mode | MaixCAM lowest | Flow instant / 1 us | Matrix GND against carrier GND V | e |
|---|---|---|---|---|---|
| drawn | locked | 4.4780 | 4.540 / 4.621 | -0.48 to 0.45 | - |
| drawn | braking | 4.4583 | 4.519 / 4.594 | -0.46 to 0.48 | - |
| gnd7 | locked | 4.4764 | 4.530 / 4.616 | -0.35 to 0.36 | - |
| gnd7 | braking | 4.4576 | 4.542 / 4.594 | -0.36 to 0.35 | - |
| gnd15 | locked | 4.4287 | 4.468 / 4.563 | -0.36 to 0.53 | - |
| gnd15 | braking | 4.4386 | 4.370 / 4.467 | -0.54 to 0.36 | - |
| lead10 | locked | 4.4544 | 4.484 / 4.585 | -0.35 to 0.42 | 4.454 |
| lead10 | braking | 4.4341 | 4.531 / 4.575 | -0.43 to 0.35 | 4.437 |
| lead22 | locked | 4.4052 | 4.263 / 4.438 | -0.52 to 0.70 | 4.400 |
| lead22 | braking | 4.4172 | 4.130 / 4.303 | -0.70 to 0.51 | 4.412 |
| m1 | locked | 4.4395 | 4.470 / 4.561 | -0.37 to 0.52 | 4.440 |
| m1 | braking | 4.4564 | 4.381 / 4.475 | -0.54 to 0.37 | 4.454 |
| w | locked | 4.4537 | 4.471 / 4.561 | -0.37 to 0.52 | 4.454 |
| w | braking | 4.4686 | 4.382 / 4.476 | -0.54 to 0.37 | 4.466 |
| awg24 | locked | 4.4747 | 4.529 / 4.615 | -0.36 to 0.35 | - |
| awg24 | braking | 4.4596 | 4.552 / 4.605 | -0.36 to 0.36 | - |
| pad2 | locked | 4.4765 | 4.530 / 4.617 | -0.26 to 0.26 | - |
| pad2 | braking | 4.4597 | 4.562 / 4.611 | -0.26 to 0.26 | - |
| twist | locked | 4.5403 | 4.643 / 4.674 | -0.36 to 0.35 | - |
| twist | braking | 4.5118 | 4.629 / 4.650 | -0.35 to 0.36 | - |

### c13 MaixCAM on its own USB: highest instant mA / net mA

| Deck | Mode, set point | e | f |
|---|---|---|---|
| usb 5.25 pair 0.46 |  locked 4.90 | 0 / -2.2 | 0 / -2.2 |
| usb 5.25 pair 0.46 |  braking 4.90 | 1 / -1.8 | 0 / -1.8 |
| usb 5.00 pair 0.46 |  locked 4.90 | 130 / -70.6 | 126 / -70.3 |
| usb 5.00 pair 0.46 |  braking 4.90 | 38 / -19.6 | 40 / -20.6 |
| usb 5.15 pair 0.46 |  locked 5.10 | 161 / -112.3 | 158 / -111.4 |
| usb 5.15 pair 0.46 |  braking 5.10 | 122 / -86.5 | 125 / -88.1 |
| usb 5.25 pair 2.2 |  locked 4.90 | 0 / -0.7 | 0 / -0.7 |
| usb 5.25 pair 2.2 |  braking 4.90 | 1 / -0.3 | 0 / -0.4 |
| usb 5.00 pair 2.2 |  locked 4.90 | 3 / -61.9 | 3 / -61.9 |
| usb 5.00 pair 2.2 |  braking 4.90 | 1 / -7.2 | 0 / -7.8 |
| usb 5.15 pair 2.2 |  locked 5.10 | 4 / -97.1 | 4 / -96.5 |
| usb 5.15 pair 2.2 |  braking 5.10 | 1 / -35.8 | 0 / -37.3 |

### c13 sensitivity, ngspice, worse of locked and braking, 4.90 V

| Lead nH | Case | MaixCAM e | f 15 / 25 / 35 nH | Margin to 4.40, f worst | Flow instant e | f 15 / 25 / 35 | Flow 1 us f 15 / 25 / 35 |
|---|---|---|---|---|---|---|---|
| 7.5 | As c13 | 4.450 | 4.463 / 4.462 / 4.463 | +0.062 | 4.521 | 4.528 / 4.529 / 4.533 | 4.605 / 4.602 / 4.601 |
| 7.5 | Q10 Ciss +40 % | 4.448 | 4.454 / 4.454 / 4.455 | +0.054 | 4.518 | 4.526 / 4.526 / 4.530 | 4.603 / 4.601 / 4.599 |
| 7.5 | 85 C | 4.441 | 4.443 / 4.442 / 4.441 | +0.041 | 4.520 | 4.527 / 4.528 / 4.531 | 4.603 / 4.601 / 4.600 |
| 7.5 | 3.30 V cell through the real pads | 4.458 | 4.459 / 4.459 / 4.460 | +0.059 | 4.511 | 4.518 / 4.519 / 4.523 | 4.601 / 4.601 / 4.602 |
| 7.5 | 3.30 V cell through the real pads and Q10 Ciss +40 % | 4.440 | 4.442 / 4.442 / 4.443 | +0.042 | 4.509 | 4.515 / 4.516 / 4.520 | 4.598 / 4.598 / 4.598 |
| 7.5 | MaixCAM 4.7 uF | 4.370 | 4.374 / 4.370 / 4.370 | -0.030 | 4.514 | 4.522 / 4.522 / 4.525 | 4.603 / 4.599 / 4.596 |
| 7.5 | MaixCAM 4.7 uF, 10 uF added at its end | 4.490 | 4.492 / 4.492 / 4.491 | +0.091 | 4.528 | 4.535 / 4.536 / 4.539 | 4.608 / 4.607 / 4.606 |
| 7.5 | MaixCAM 2.2 uF, 10 uF added at its end | 4.476 | 4.481 / 4.480 / 4.479 | +0.079 | 4.524 | 4.532 / 4.533 / 4.536 | 4.605 / 4.604 / 4.603 |
| 15 | As c13 | 4.424 | 4.424 / 4.423 / 4.423 | +0.023 | 4.381 | 4.385 / 4.380 / 4.378 | 4.478 / 4.475 / 4.472 |
| 15 | Q10 Ciss +40 % | 4.402 | 4.400 / 4.400 / 4.402 | +0.000 | 4.379 | 4.383 / 4.378 / 4.376 | 4.475 / 4.472 / 4.469 |
| 15 | 85 C | 4.397 | 4.397 / 4.396 / 4.396 | -0.004 | 4.379 | 4.382 / 4.378 / 4.376 | 4.476 / 4.472 / 4.470 |
| 15 | 3.30 V cell through the real pads | 4.410 | 4.408 / 4.408 / 4.409 | +0.008 | 4.395 | 4.397 / 4.393 / 4.392 | 4.487 / 4.484 / 4.482 |
| 15 | 3.30 V cell through the real pads and Q10 Ciss +40 % | 4.421 | 4.398 / 4.410 / 4.420 | -0.002 | 4.392 | 4.395 / 4.391 / 4.389 | 4.485 / 4.481 / 4.479 |
| 15 | MaixCAM 4.7 uF | 4.280 | 4.281 / 4.283 / 4.285 | -0.119 | 4.387 | 4.390 / 4.385 / 4.384 | 4.482 / 4.478 / 4.476 |

### c14 corners (ngspice; LTspice in brackets), link 25 nH and, where run, 15 / 35 nH

| Corner | MaixCAM lowest e | f 25 nH | f 15 / 35 | Flow 1 us e | f 25 | 5V_IN highest e | f 25 | MaixCAM highest e | f 25 | UART away e | f | Pad lowest e | f |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C490_7.5n_4.7u_locked | 4.409 | 4.411 (4.400) | 4.412 / 4.411 | 4.609 | 4.610 (4.593) | 5.291 | 5.292 (5.257) | 5.072 | 5.074 (5.048) | 0.648 | 0.650 (0.654) | 1.982 | 1.985 (2.022) |
| C490_7.5n_4.7u_braking | 4.376 | 4.374 (4.397) | 4.377 / 4.372 | 4.585 | 4.583 (4.608) | 5.226 | 5.221 (5.244) | 5.003 | 5.003 (5.023) | 0.644 | 0.645 (0.659) | 2.502 | 2.510 (2.454) |
| C490_7.5n_10u_locked | 4.462 | 4.465 (4.451) | 4.466 / 4.465 | 4.617 | 4.619 (4.603) | 5.289 | 5.289 (5.254) | 5.024 | 5.024 (4.998) | 0.650 | 0.652 (0.654) | 1.982 | 1.984 (2.022) |
| C490_7.5n_10u_braking | 4.430 | 4.429 (4.451) | 4.430 / 4.428 | 4.588 | 4.586 (4.613) | 5.218 | 5.214 (5.235) | 4.957 | 4.957 (4.982) | 0.644 | 0.645 (0.659) | 2.502 | 2.510 (2.454) |
| C490_7.5n_30u_locked | 4.526 | 4.527 | - / - | 4.644 | 4.646 | 5.256 | 5.256 | 4.972 | 4.972 | 0.650 | 0.652 | 1.981 | 1.984 |
| C490_7.5n_30u_braking | 4.487 | 4.487 | - / - | 4.608 | 4.607 | 5.192 | 5.187 | 4.888 | 4.888 | 0.644 | 0.645 | 2.502 | 2.510 |
| C490_15n_4.7u_locked | 4.271 | 4.258 | - / - | 4.531 | 4.530 | 5.437 | 5.431 | 5.136 | 5.138 | 0.490 | 0.497 | 1.621 | 1.646 |
| C490_15n_4.7u_braking | 4.197 | 4.196 (4.225) | - / - | 4.475 | 4.473 (4.491) | 5.315 | 5.316 (5.325) | 5.099 | 5.101 (5.119) | 0.488 | 0.492 (0.511) | 2.403 | 2.412 (2.356) |
| C490_15n_10u_locked | 4.370 | 4.370 (4.383) | - / - | 4.541 | 4.540 (4.541) | 5.425 | 5.417 (5.392) | 5.047 | 5.050 (5.031) | 0.500 | 0.507 (0.516) | 1.621 | 1.645 (1.626) |
| C490_15n_10u_braking | 4.354 | 4.355 | - / - | 4.472 | 4.470 | 5.308 | 5.308 | 5.016 | 5.017 | 0.489 | 0.493 | 2.404 | 2.413 |
| C490_15n_30u_locked | 4.477 | 4.478 | - / - | 4.571 | 4.571 | 5.387 | 5.379 | 4.965 | 4.968 | 0.501 | 0.508 | 1.620 | 1.645 |
| C490_15n_30u_braking | 4.461 | 4.463 | - / - | 4.498 | 4.497 | 5.276 | 5.275 | 4.910 | 4.911 | 0.490 | 0.494 | 2.405 | 2.414 |
| D490_7.5n_4.7u_locked_co10 | 4.242 | 4.241 (4.229) | 4.243 / 4.241 | 4.437 | 4.436 (4.420) | 5.457 | 5.461 (5.437) | 5.261 | 5.263 (5.234) | 0.647 | 0.649 (0.654) | 1.982 | 1.985 (2.020) |
| D490_7.5n_4.7u_braking_co10 | 4.215 | 4.213 (4.235) | 4.215 / 4.211 | 4.424 | 4.422 (4.448) | 5.373 | 5.370 (5.395) | 5.163 | 5.163 (5.187) | 0.643 | 0.644 (0.657) | 2.502 | 2.510 (2.454) |
| D490_7.5n_10u_locked_co10 | 4.300 | 4.300 (4.284) | 4.301 / 4.300 | 4.459 | 4.459 (4.443) | 5.437 | 5.440 (5.413) | 5.192 | 5.193 (5.167) | 0.648 | 0.649 (0.654) | 1.982 | 1.985 (2.021) |
| D490_7.5n_10u_braking_co10 | 4.277 | 4.276 | 4.277 / 4.275 | 4.446 | 4.443 | 5.346 | 5.342 | 5.102 | 5.102 | 0.644 | 0.645 | 2.502 | 2.510 |
| H525_7.5n_4.7u_locked | 4.828 | 4.829 | - / - | 5.013 | 5.014 | 5.587 | 5.586 | 5.473 | 5.474 | 0.650 | 0.652 | 1.816 | 1.839 |
| H525_7.5n_4.7u_braking | 4.807 | 4.807 | - / - | 4.979 | 4.975 | 5.535 | 5.529 | 5.413 | 5.412 | 0.642 | 0.644 | 2.336 | 2.365 |
| H525_7.5n_30u_braking | 4.951 | 4.951 | - / - | 4.985 | 4.983 | 5.506 | 5.500 | 5.295 | 5.296 | 0.644 | 0.645 | 2.336 | 2.366 |
| HD525_7.5n_4.7u_locked_co10 | 4.764 | 4.765 (4.751) | - / 4.764 | 4.875 | 4.875 (4.858) | 5.714 | 5.716 (5.698) | 5.612 | 5.615 (5.582) | 0.647 | 0.649 (0.653) | 1.815 | 1.831 (1.905) |
| HD525_7.5n_4.7u_braking_co10 | 4.724 | 4.723 | - / 4.720 | 4.857 | 4.854 | 5.646 | 5.641 | 5.530 | 5.528 | 0.641 | 0.643 | 2.336 | 2.363 |
| H525_nominal_locked | 4.869 | 4.870 | - / 4.870 | 4.994 | 4.997 | 5.558 | 5.555 | 5.359 | 5.360 | 0.636 | 0.643 | 3.070 | 3.061 |
| H525_nominal_braking | 4.861 | 4.860 | - / 4.859 | 5.005 | 5.001 | 5.562 | 5.553 | 5.334 | 5.333 | 0.642 | 0.650 | 3.483 | 3.492 |
| C490_7.5n_4.7u_locked_22u | 4.479 | 4.486 (4.473) | 4.487 / 4.487 | 4.623 | 4.625 (4.610) | 5.283 | 5.283 (5.247) | 5.007 | 5.007 (4.978) | 0.650 | 0.652 (0.654) | 1.981 | 1.984 (2.022) |
| C490_7.5n_4.7u_braking_22u | 4.450 | 4.450 (4.473) | 4.451 / 4.449 | 4.590 | 4.589 (4.617) | 5.212 | 5.208 (5.228) | 4.933 | 4.933 (4.958) | 0.644 | 0.645 (0.659) | 2.502 | 2.510 (2.454) |
| C490_7.5n_10u_locked_22u | 4.501 | 4.504 | 4.505 / 4.504 | 4.629 | 4.630 | 5.273 | 5.273 | 4.994 | 4.994 | 0.650 | 0.652 | 1.982 | 1.984 |
| C490_7.5n_10u_braking_22u | 4.468 | 4.467 | 4.468 / 4.467 | 4.596 | 4.595 | 5.204 | 5.200 | 4.912 | 4.913 | 0.644 | 0.645 | 2.502 | 2.510 |
| C490_7.5n_30u_locked_22u | 4.544 | 4.547 | - / - | 4.655 | 4.657 | 5.240 | 5.240 | 4.952 | 4.953 | 0.651 | 0.652 | 1.981 | 1.984 |
| C490_7.5n_30u_braking_22u | 4.503 | 4.503 | - / - | 4.617 | 4.616 | 5.181 | 5.176 | 4.870 | 4.870 | 0.644 | 0.645 | 2.502 | 2.510 |
| C490_15n_4.7u_locked_22u | 4.413 | 4.413 | - / - | 4.547 | 4.546 | 5.414 | 5.406 | 5.018 | 5.020 | 0.500 | 0.507 | 1.620 | 1.644 |
| C490_15n_4.7u_braking_22u | 4.402 | 4.403 | - / - | 4.477 | 4.476 | 5.300 | 5.299 | 4.975 | 4.976 | 0.489 | 0.493 | 2.405 | 2.414 |
| C490_15n_10u_locked_22u | 4.444 | 4.445 | - / - | 4.555 | 4.555 | 5.404 | 5.396 | 4.995 | 4.997 | 0.501 | 0.508 | 1.620 | 1.645 |
| C490_15n_10u_braking_22u | 4.430 | 4.431 | - / - | 4.485 | 4.484 | 5.290 | 5.289 | 4.947 | 4.948 | 0.490 | 0.493 | 2.405 | 2.414 |
| C490_15n_30u_locked_22u | 4.500 | 4.501 | - / - | 4.583 | 4.582 | 5.373 | 5.365 | 4.944 | 4.946 | 0.501 | 0.508 | 1.620 | 1.644 |
| C490_15n_30u_braking_22u | 4.482 | 4.483 | - / - | 4.509 | 4.508 | 5.261 | 5.260 | 4.886 | 4.887 | 0.490 | 0.494 | 2.404 | 2.413 |
| D490_7.5n_4.7u_locked_co10_22u | 4.332 | 4.332 | 4.333 / 4.332 | 4.478 | 4.478 | 5.413 | 5.415 | 5.154 | 5.155 | 0.648 | 0.650 | 1.982 | 1.985 |
| D490_7.5n_4.7u_braking_co10_22u | 4.303 | 4.302 | 4.303 / 4.301 | 4.456 | 4.453 | 5.324 | 5.320 | 5.066 | 5.066 | 0.644 | 0.645 | 2.502 | 2.510 |
| D490_7.5n_10u_locked_co10_22u | 4.360 | 4.360 | 4.360 / 4.359 | 4.495 | 4.495 | 5.392 | 5.394 | 5.125 | 5.126 | 0.648 | 0.650 | 1.982 | 1.984 |
| D490_7.5n_10u_braking_co10_22u | 4.329 | 4.329 | 4.330 / 4.328 | 4.470 | 4.468 | 5.300 | 5.297 | 5.036 | 5.036 | 0.644 | 0.645 | 2.502 | 2.510 |
| H525_7.5n_30u_locked | 5.007 | 5.007 | - / - | 5.033 | 5.034 | 5.568 | 5.566 | 5.368 | 5.368 | 0.651 | 0.653 | 1.815 | 1.838 |
