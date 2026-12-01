# Release e: what the MaixCAM pin rests on (c13 sensitivity)

Design calculation, ngspice, from c13's worst point (2.5 W, 4.90 V set point, XIAO and MaixCAM steps together), transistor model Q3906_NXP (LTspice standard.bjt 2N3906, NXP). `rev_e_c13_sens.py`. Nothing is measured. The release e build before 30 November quoted the same cases on another transistor model.

| Case | MaixCAM pin lowest V, 24 A locked | Braking 24 A | Margin to 4.40 V, the worse | Flow pin lowest V, locked / braking |
|---|---|---|---|---|
| As c13 | 4.424 | 4.441 | +0.024 | 4.476 / 4.381 |
| Lead 7.5 nH | 4.470 | 4.450 | +0.050 | 4.521 / 4.557 |
| Q10 Ciss +40 % | 4.402 | 4.420 | +0.002 | 4.474 / 4.379 |
| 85 C | 4.397 | 4.405 | -0.003 | 4.473 / 4.379 |
| 3.30 V cell through the real pads | 4.410 | 4.450 | +0.010 | 4.439 / 4.395 |
| 3.30 V cell through the real pads and Q10 Ciss +40 % | 4.421 | 4.429 | +0.021 | 4.424 / 4.392 |
| Q10 Ciss +40 %, lead 7.5 nH | 4.452 | 4.448 | +0.048 | 4.518 / 4.556 |
| 85 C, lead 7.5 nH | 4.447 | 4.441 | +0.041 | 4.520 / 4.554 |
| 3.30 V cell through the real pads, lead 7.5 nH | 4.458 | 4.460 | +0.058 | 4.511 / 4.568 |
| 3.30 V cell through the real pads and Q10 Ciss +40 %, lead 7.5 nH | 4.440 | 4.452 | +0.040 | 4.509 / 4.567 |
| MaixCAM 4.7 uF | 4.326 | 4.280 | -0.120 | 4.468 / 4.387 |
| MaixCAM 4.7 uF, lead 7.5 nH | 4.379 | 4.370 | -0.030 | 4.514 / 4.547 |
| MaixCAM 4.7 uF, 10 uF added at its end, lead 7.5 nH | 4.507 | 4.490 | +0.090 | 4.528 / 4.561 |
| MaixCAM 2.2 uF, 10 uF added at its end, lead 7.5 nH | 4.490 | 4.476 | +0.076 | 4.524 / 4.559 |
