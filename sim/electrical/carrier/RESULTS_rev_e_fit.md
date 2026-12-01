# Release e: C5 return (gate 2b), the MaixCAM feed, and the feed with the ground bounce

Design calculation. Nothing here is built or measured. Written by `rev_e_fit_summarise.py`. Decks: `rev_e_c11_gen.py`, `rev_e_c12_gen.py`, `rev_e_c13_gen.py`.

## c11: XIAO FC receive level with the inductance of C5's ground return in series with C5 (sim)

Each receive branch has its own line (the study hung four on one line and read 0.42 / 2.88 V). Thresholds 0.825 and 2.475 V (spec). Margin is the smaller
of the low and the high. 0 nH is an ideal return, 50 nH is the bound for 37.4 mm (44 nH for an isolated 0.3 mm strip plus 6 nH, calc). The released board's
return is 14.3 mm, about 17 nH on the same bound (calc).

| Case | Edge ns | Release d as it is, C5 not fitted: low / high V | Margin V | Release d path with C5: low / high V | Margin V | Release e, C5, 0 nH: low / high V | Margin V | Release e, C5, 50 nH: low / high V | Margin V |
|---|---|---|---|---|---|---|---|---|---|
| 1. Clocks locked, J3 wires away from the lead | 10 | 1.102 / 2.378 | -0.277 | 0.317 / 3.049 | +0.508 | 0.321 / 3.051 | +0.504 | 0.321 / 3.051 | +0.504 |
| 1. Clocks locked, J3 wires away from the lead | 25 | 0.688 / 2.790 | +0.137 | 0.317 / 3.049 | +0.508 | 0.321 / 3.051 | +0.504 | 0.321 / 3.051 | +0.504 |
| 1. Clocks locked, J3 wires away from the lead | 30 | 0.620 / 2.858 | +0.205 | 0.317 / 3.049 | +0.508 | 0.321 / 3.051 | +0.504 | 0.321 / 3.051 | +0.504 |
| 1. Clocks locked, J3 wires away from the lead | 50 | - | - | - | - | 0.321 / 3.051 | +0.504 | 0.321 / 3.051 | +0.504 |
| 3. Clocks locked, J3 along BAT+ | 10 | 1.476 / 2.052 | -0.651 | 0.422 / 2.958 | +0.403 | 0.428 / 2.960 | +0.397 | 0.428 / 2.960 | +0.397 |
| 3. Clocks locked, J3 along BAT+ | 25 | 0.931 / 2.601 | -0.106 | 0.422 / 2.958 | +0.403 | 0.428 / 2.960 | +0.397 | 0.428 / 2.960 | +0.397 |
| 3. Clocks locked, J3 along BAT+ | 30 | 0.840 / 2.693 | -0.015 | 0.422 / 2.958 | +0.403 | 0.428 / 2.960 | +0.397 | 0.428 / 2.960 | +0.397 |
| 3. Clocks locked, J3 along BAT+ | 50 | - | - | - | - | 0.428 / 2.960 | +0.397 | 0.428 / 2.960 | +0.397 |
| 5. Braking 24 A, J3 wires away | 10 | 0.922 / 2.198 | -0.277 | 0.251 / 2.983 | +0.508 | 0.249 / 2.979 | +0.504 | 0.249 / 2.979 | +0.504 |
| 5. Braking 24 A, J3 wires away | 25 | 0.510 / 2.612 | +0.137 | 0.251 / 2.983 | +0.508 | 0.249 / 2.979 | +0.504 | 0.249 / 2.979 | +0.504 |
| 5. Braking 24 A, J3 wires away | 30 | 0.442 / 2.680 | +0.205 | 0.251 / 2.983 | +0.508 | 0.249 / 2.979 | +0.504 | 0.249 / 2.979 | +0.504 |
| 5. Braking 24 A, J3 wires away | 50 | - | - | - | - | 0.249 / 2.979 | +0.504 | 0.249 / 2.979 | +0.504 |
| 9. Braking 24 A, J3 along BAT+ | 10 | 1.248 / 1.824 | -0.651 | 0.342 / 2.878 | +0.403 | 0.340 / 2.872 | +0.397 | 0.340 / 2.872 | +0.397 |
| 9. Braking 24 A, J3 along BAT+ | 25 | 0.699 / 2.369 | -0.106 | 0.342 / 2.878 | +0.403 | 0.340 / 2.872 | +0.397 | 0.340 / 2.872 | +0.397 |
| 9. Braking 24 A, J3 along BAT+ | 30 | 0.607 / 2.460 | -0.015 | 0.342 / 2.878 | +0.403 | 0.340 / 2.872 | +0.397 | 0.340 / 2.872 | +0.397 |
| 9. Braking 24 A, J3 along BAT+ | 50 | - | - | - | - | 0.340 / 2.872 | +0.397 | 0.340 / 2.872 | +0.397 |

**Worst margin, ngspice: release e +0.397 V with the return included, release d as it is -0.651 V (C5 not fitted), release d with C5 +0.403 V.**
The 50 nH return moves the level by at most 10 uV at every edge rate run, and 1000 nH (30 ns edges only) by at most 80 uV.
Release d's 25 ns and faster cases cross a threshold: its margin is a function of the edge, which is an estimate (30 ns, est).

LTspice, 2 ns step (1 ns at 10 ns):

| Case, edge, return | C5 fitted: low / high V | Margin V | ngspice margin V | C5 not fitted: low / high V |
|---|---|---|---|---|
| 3, 30 ns, 0 nH | 0.418 / 2.978 | +0.407 | +0.397 | 0.848 / 2.684 |
| 3, 30 ns, 50 nH | 0.418 / 2.978 | +0.407 | +0.397 | 0.848 / 2.684 |
| 3, 10 ns, 50 nH | 0.418 / 2.978 | +0.407 | +0.397 | 1.485 / 2.045 |
| 9, 30 ns, 0 nH | 0.322 / 2.882 | +0.407 | +0.397 | 0.616 / 2.452 |
| 9, 30 ns, 50 nH | 0.322 / 2.882 | +0.407 | +0.397 | 0.616 / 2.452 |
| 9, 10 ns, 50 nH | 0.322 / 2.882 | +0.407 | +0.397 | 1.255 / 1.815 |

LTspice's worst is +0.407 V, the worse of the two programs is +0.397 V. **That is 3 mV under 0.40 V, with or without the return.**

## c12: the fitted MaixCAM feed on the routed copper, quiet ground (sim)

Q10 AO3401A, Q11 and Q12 as LTspice's standard.bjt 2N3906 (NXP), R10 680 ohm, R11 3.3k, F4 bridged. c8's worst transient (3.30 V cell, 0 C, XIAO burst with the 150 mA range sensor, MaixCAM 1.2 W to its peak).
Copper from the released board (calc, `check_feed.py`): 2.97 mOhm WP7 to F4, 0.60 in F4's bridge, 0.25 to Q10, 3.59 Q10 to J6 pin 2, so **7.40 mOhm of 5 V feed copper** (release d: 40.97),
and 7.66 mOhm of ground from J6 pin 1 to BAT- (release d: 6.60). Q11's emitter taps the 5 V column, 3.9 mV under Q10's drain with the XIAO on (calc, included).

| Case | Set point V | MaixCAM pin lowest V, ngspice | LTspice | Margin to 4.40 V | Feed drop at the peak V, ngspice | LTspice | Flow lowest V | XIAO VIN lowest V |
|---|---|---|---|---|---|---|---|---|
| largest drop, Q12 20 mV strong | 4.90 | 4.700 | 4.700 | +0.300 | 0.072 | 0.072 | 4.798 | 3.805 |
| largest drop, Q12 20 mV strong | 5.00 | 4.802 | not run | +0.402 | 0.071 | not run | 4.898 | 3.905 |
| largest drop, Q12 20 mV strong | 5.10 | 4.902 | not run | +0.502 | 0.071 | not run | 4.998 | 4.005 |
| matched pair | 4.90 | 4.717 | 4.716 | +0.317 | 0.055 | 0.056 | 4.798 | 3.805 |
| matched pair | 5.00 | 4.819 | not run | +0.419 | 0.055 | not run | 4.898 | 3.905 |
| matched pair | 5.10 | 4.920 | not run | +0.520 | 0.054 | not run | 4.998 | 4.005 |
| largest drop, 2.5 W peak | 4.90 | 4.641 | 4.641 | +0.241 | 0.074 | 0.074 | 4.783 | 3.805 |
| largest drop, 2.5 W peak | 5.00 | 4.745 | not run | +0.345 | 0.073 | not run | 4.885 | 3.905 |
| largest drop, 2.5 W peak | 5.10 | 4.850 | not run | +0.450 | 0.073 | not run | 4.987 | 4.005 |

The DSL34 bound on the same transient: 4.318 V at 4.90 V, 4.423 V at 5.00 V (`RESULTS.md`, `RESULTS_rev_e.md`).

The MaixCAM on its own USB or on a PC, Q12 20 mV weak (est, the case that holds Q10 on longest), ngspice. Q11 tap is F4 pad 1 minus Q11's emitter. A host below the rail
is fed by it: the last column is what flows into a host that does not block VBUS (0.2 ohm, est).

| Case | Back into the rail, highest mA | Settled mA | 5V_IN settled V | Q11 reverse VEB V (limit 5, spec) | Out of the rail into the host A |
|---|---|---|---|---|---|
| aircraft off, USB 5.25 V, Q11 tap 3.9 mV | 0.07 | 0.00 | 0.000 | 4.12 | 0.00 |
| aircraft on at 4.90 V, USB 5.25 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.00 |
| aircraft on at 4.90 V, USB 5.00 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.00 |
| aircraft on at 5.10 V, USB 5.15 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.00 |
| aircraft on at 5.10 V, PC VBUS 5.00 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.04 |
| aircraft on at 5.10 V, PC VBUS 4.75 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.69 |
| aircraft on at 4.90 V, PC VBUS 4.75 V, Q11 tap 3.9 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.16 |
| aircraft off, USB 5.25 V, Q11 tap -0.2 mV | 0.07 | 0.00 | 0.000 | 4.12 | 0.00 |
| aircraft on at 4.90 V, USB 5.25 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.00 |
| aircraft on at 4.90 V, USB 5.00 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.00 |
| aircraft on at 5.10 V, USB 5.15 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.00 |
| aircraft on at 5.10 V, PC VBUS 5.00 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.04 |
| aircraft on at 5.10 V, PC VBUS 4.75 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 5.100 | 0.00 | 0.70 |
| aircraft on at 4.90 V, PC VBUS 4.75 V, Q11 tap -0.2 mV | 0.00 | 0.00 | 4.900 | 0.00 | 0.17 |

LTspice stopped on this transient in the 29 November study; with starting values, gmin 1e-10 and a 0.1 pF shunt it runs in under 3 s and agrees within 0.4 mV. The back-feed decks
are ngspice only here; the study's standalone back-feed decks agree between the two programs within 0.55 %.

## c13: the MaixCAM feed with the ground bounce of the 24 A lead and ESC model (sim)

c12 tied the Matrix ground to the carrier ground. Here the regulator stands on the Matrix ground and c11's lead and ESC model (15 nH loop, 30 ns edges, 96 kHz, est) moves it against the carrier ground
by about -0.5 to +0.5 V, so 5V_IN at the carrier moves with it and the pair has to turn Q10 off and on again at every edge. Harder than c8 in one way: the XIAO burst and the MaixCAM step come at the same
instant. Q12 20 mV strong (largest drop), MaixCAM lead 80 nH and 5 V wire 15 nH (est), MaixCAM 10 uF (est), 2 ns step. Pass: the MaixCAM pin never under 4.40 V.

**Transistor model: LTspice 26.0.2 `lib/cmp/standard.bjt`, 2N3906, mfg NXP (TR 250 ns, TF 350 ps), named Q3906_NXP in `net/rev_e_models.inc`.** Its storage time is about 630 ns at 10 mA / 1 mA / 1 mA (calc)
against 225 ns maximum in onsemi's MMBT3906L sheet (spec), so it is the conservative side of the part. The runs before 30 November used a circulated 2N3906 set (TR 33.42 ns) that was wrongly labelled as the
LTspice entry; their result lines are kept in `out/rev_e_raw_results_old_model.txt`, and these runs' in `out/rev_e_raw_results_nxp.txt`.

### Lead loop 7.5 nH, the 10 mm lead of the hard rule

| Load | Mode | Set point V | MaixCAM pin lowest V, ngspice | LTspice | Margin to 4.40 V, the worse | Lowest 1 us average V | End average V | 5V_IN lowest V | Flow pin lowest / 1 us average V |
|---|---|---|---|---|---|---|---|---|---|
| 2.5 W | 24 A, clocks locked | 4.90 | 4.470 | 4.443 | +0.043 | 4.492 | 4.744 | 4.518 | 4.521 / 4.610 |
| 2.5 W | 24 A, clocks locked | 4.95 | 4.523 | 4.497 | +0.097 | 4.545 | 4.795 | 4.568 | 4.572 / 4.661 |
| 2.5 W | 24 A, clocks locked | 5.00 | 4.577 | 4.550 | +0.150 | 4.598 | 4.847 | 4.619 | 4.623 / 4.712 |
| 2.5 W | 24 A, clocks locked | 5.05 | 4.630 | 4.603 | +0.203 | 4.651 | 4.898 | 4.669 | 4.673 / 4.763 |
| 2.5 W | 24 A, clocks locked | 5.10 | 4.683 | 4.656 | +0.256 | 4.704 | 4.950 | 4.720 | 4.724 / 4.814 |
| 2.5 W | 24 A, clocks drifting | 4.90 | 4.523 | 4.506 | +0.106 | 4.534 | 4.763 | 4.634 | 4.631 / 4.658 |
| 2.5 W | 24 A, clocks drifting | 4.95 | 4.575 | 4.558 | +0.158 | 4.586 | 4.814 | 4.685 | 4.682 / 4.709 |
| 2.5 W | 24 A, clocks drifting | 5.00 | 4.627 | 4.610 | +0.210 | 4.639 | 4.865 | 4.736 | 4.733 / 4.760 |
| 2.5 W | 24 A, clocks drifting | 5.05 | 4.679 | 4.662 | +0.262 | 4.691 | 4.916 | 4.787 | 4.784 / 4.811 |
| 2.5 W | 24 A, clocks drifting | 5.10 | 4.731 | 4.714 | +0.314 | 4.743 | 4.967 | 4.839 | 4.835 / 4.862 |
| 2.5 W | Braking 24 A, locked | 4.90 | 4.450 | 4.468 | +0.050 | 4.471 | 4.714 | 4.555 | 4.557 / 4.608 |
| 2.5 W | Braking 24 A, locked | 4.95 | 4.503 | 4.522 | +0.103 | 4.524 | 4.765 | 4.605 | 4.608 / 4.659 |
| 2.5 W | Braking 24 A, locked | 5.00 | 4.555 | 4.575 | +0.155 | 4.576 | 4.817 | 4.656 | 4.659 / 4.710 |
| 2.5 W | Braking 24 A, locked | 5.05 | 4.608 | 4.628 | +0.208 | 4.629 | 4.868 | 4.707 | 4.710 / 4.761 |
| 2.5 W | Braking 24 A, locked | 5.10 | 4.660 | 4.681 | +0.260 | 4.681 | 4.920 | 4.758 | 4.760 / 4.812 |
| 0.5 A | 24 A, clocks locked | 4.90 | 4.499 | 4.474 | +0.074 | 4.520 | 4.749 | 4.530 | 4.535 / 4.625 |
| 0.5 A | 24 A, clocks locked | 4.95 | 4.550 | 4.524 | +0.124 | 4.570 | 4.799 | 4.580 | 4.585 / 4.675 |
| 0.5 A | 24 A, clocks locked | 5.00 | 4.600 | 4.575 | +0.175 | 4.621 | 4.850 | 4.630 | 4.635 / 4.725 |
| 0.5 A | 24 A, clocks locked | 5.05 | 4.651 | 4.625 | +0.225 | 4.671 | 4.900 | 4.679 | 4.684 / 4.775 |
| 0.5 A | 24 A, clocks locked | 5.10 | 4.701 | 4.676 | +0.276 | 4.722 | 4.951 | 4.729 | 4.734 / 4.825 |
| 0.5 A | 24 A, clocks drifting | 4.90 | 4.546 | 4.530 | +0.130 | 4.558 | 4.767 | 4.650 | 4.647 / 4.673 |
| 0.5 A | 24 A, clocks drifting | 4.95 | 4.596 | 4.580 | +0.180 | 4.607 | 4.817 | 4.700 | 4.697 / 4.723 |
| 0.5 A | 24 A, clocks drifting | 5.00 | 4.646 | 4.630 | +0.230 | 4.657 | 4.868 | 4.750 | 4.746 / 4.773 |
| 0.5 A | 24 A, clocks drifting | 5.05 | 4.696 | 4.680 | +0.280 | 4.707 | 4.918 | 4.800 | 4.796 / 4.823 |
| 0.5 A | 24 A, clocks drifting | 5.10 | 4.746 | 4.730 | +0.330 | 4.757 | 4.968 | 4.850 | 4.846 / 4.873 |
| 0.5 A | Braking 24 A, locked | 4.90 | 4.479 | 4.500 | +0.079 | 4.499 | 4.720 | 4.570 | 4.573 / 4.624 |
| 0.5 A | Braking 24 A, locked | 4.95 | 4.529 | 4.550 | +0.129 | 4.550 | 4.770 | 4.620 | 4.623 / 4.674 |
| 0.5 A | Braking 24 A, locked | 5.00 | 4.579 | 4.601 | +0.179 | 4.600 | 4.820 | 4.670 | 4.673 / 4.724 |
| 0.5 A | Braking 24 A, locked | 5.05 | 4.629 | 4.651 | +0.229 | 4.650 | 4.871 | 4.720 | 4.723 / 4.774 |
| 0.5 A | Braking 24 A, locked | 5.10 | 4.680 | 4.701 | +0.280 | 4.700 | 4.921 | 4.770 | 4.773 / 4.824 |

**Worst at 7.5 nH: 4.443 V (2.5 W, 24 A, clocks locked, 4.90 V, LTspice), 43 mV over 4.40 V.** All 30 points in both programs.

### Lead loop 15 nH

| Load | Mode | Set point V | MaixCAM pin lowest V, ngspice | LTspice | Margin to 4.40 V, the worse | Lowest 1 us average V | End average V | 5V_IN lowest V | Flow pin lowest / 1 us average V |
|---|---|---|---|---|---|---|---|---|---|
| 2.5 W | 24 A, clocks locked | 4.90 | 4.424 | 4.440 | +0.024 | 4.451 | 4.729 | 4.473 | 4.476 / 4.564 |
| 2.5 W | 24 A, clocks locked | 4.95 | 4.477 | 4.492 | +0.077 | 4.505 | 4.781 | 4.523 | 4.526 / 4.615 |
| 2.5 W | 24 A, clocks locked | 5.00 | 4.531 | 4.545 | +0.131 | 4.558 | 4.834 | 4.574 | 4.577 / 4.666 |
| 2.5 W | 24 A, clocks locked | 5.05 | 4.585 | 4.597 | +0.185 | 4.612 | 4.887 | 4.624 | 4.628 / 4.718 |
| 2.5 W | 24 A, clocks locked | 5.10 | 4.638 | 4.648 | +0.238 | 4.665 | 4.939 | 4.675 | 4.679 / 4.769 |
| 2.5 W | 24 A, clocks drifting | 4.90 | 4.482 | 4.468 | +0.068 | 4.497 | 4.755 | 4.588 | 4.588 / 4.621 |
| 2.5 W | 24 A, clocks drifting | 4.95 | 4.535 | 4.521 | +0.121 | 4.550 | 4.806 | 4.639 | 4.638 / 4.672 |
| 2.5 W | 24 A, clocks drifting | 5.00 | 4.587 | 4.573 | +0.173 | 4.602 | 4.857 | 4.690 | 4.689 / 4.724 |
| 2.5 W | 24 A, clocks drifting | 5.05 | 4.639 | 4.625 | +0.225 | 4.655 | 4.908 | 4.740 | 4.740 / 4.775 |
| 2.5 W | 24 A, clocks drifting | 5.10 | 4.691 | 4.678 | +0.278 | 4.707 | 4.959 | 4.791 | 4.790 / 4.826 |
| 2.5 W | Braking 24 A, locked | 4.90 | 4.441 | 4.455 | +0.041 | 4.468 | 4.723 | 4.378 | 4.381 / 4.475 |
| 2.5 W | Braking 24 A, locked | 4.95 | 4.496 | 4.510 | +0.096 | 4.522 | 4.775 | 4.429 | 4.432 / 4.526 |
| 2.5 W | Braking 24 A, locked | 5.00 | 4.551 | 4.564 | +0.151 | 4.576 | 4.827 | 4.479 | 4.483 / 4.577 |
| 2.5 W | Braking 24 A, locked | 5.05 | 4.606 | 4.619 | +0.206 | 4.630 | 4.880 | 4.530 | 4.534 / 4.628 |
| 2.5 W | Braking 24 A, locked | 5.10 | 4.661 | 4.674 | +0.261 | 4.684 | 4.932 | 4.581 | 4.585 / 4.679 |
| 0.5 A | 24 A, clocks locked | 4.90 | 4.456 | 4.465 | +0.056 | 4.482 | 4.736 | 4.486 | 4.490 / 4.580 |
| 0.5 A | 24 A, clocks locked | 4.95 | 4.507 | 4.515 | +0.107 | 4.533 | 4.787 | 4.535 | 4.540 / 4.630 |
| 0.5 A | 24 A, clocks locked | 5.00 | 4.558 | 4.565 | +0.158 | 4.583 | 4.838 | 4.585 | 4.590 / 4.680 |
| 0.5 A | 24 A, clocks locked | 5.05 | 4.608 | 4.615 | +0.208 | 4.634 | 4.889 | 4.635 | 4.640 / 4.730 |
| 0.5 A | 24 A, clocks locked | 5.10 | 4.659 | 4.665 | +0.259 | 4.685 | 4.941 | 4.685 | 4.690 / 4.781 |
| 0.5 A | 24 A, clocks drifting | 4.90 | 4.507 | 4.494 | +0.094 | 4.522 | 4.759 | 4.603 | 4.602 / 4.638 |
| 0.5 A | 24 A, clocks drifting | 4.95 | 4.557 | 4.544 | +0.144 | 4.572 | 4.809 | 4.653 | 4.652 / 4.688 |
| 0.5 A | 24 A, clocks drifting | 5.00 | 4.607 | 4.594 | +0.194 | 4.622 | 4.859 | 4.702 | 4.702 / 4.738 |
| 0.5 A | 24 A, clocks drifting | 5.05 | 4.657 | 4.644 | +0.244 | 4.672 | 4.909 | 4.752 | 4.752 / 4.788 |
| 0.5 A | 24 A, clocks drifting | 5.10 | 4.707 | 4.694 | +0.294 | 4.722 | 4.960 | 4.802 | 4.801 / 4.837 |
| 0.5 A | Braking 24 A, locked | 4.90 | 4.483 | 4.494 | +0.083 | 4.501 | 4.731 | 4.393 | 4.397 / 4.491 |
| 0.5 A | Braking 24 A, locked | 4.95 | 4.533 | 4.545 | +0.133 | 4.552 | 4.781 | 4.443 | 4.447 / 4.541 |
| 0.5 A | Braking 24 A, locked | 5.00 | 4.584 | 4.596 | +0.184 | 4.603 | 4.832 | 4.493 | 4.496 / 4.591 |
| 0.5 A | Braking 24 A, locked | 5.05 | 4.635 | 4.646 | +0.234 | 4.654 | 4.883 | 4.543 | 4.546 / 4.641 |
| 0.5 A | Braking 24 A, locked | 5.10 | 4.685 | 4.697 | +0.285 | 4.705 | 4.933 | 4.592 | 4.596 / 4.691 |

**Worst at 15 nH: 4.424 V (2.5 W, 24 A, clocks locked, 4.90 V, ngspice), 24 mV over 4.40 V.** All 30 points in both programs.

The same transient at 4.90 V and 2.5 W with other parts, 15 nH (ngspice):

| Feed | Mode | MaixCAM pin lowest V | Before the step V | End average V |
|---|---|---|---|---|
| DSL34, release d | 24 A, clocks locked | 4.122 | 4.476 | 4.420 |
| DSL34, release d | Braking 24 A, locked | 4.108 | 4.479 | 4.382 |
| Ideal diode, R10 10k, R11 47k (first release e build) | 24 A, clocks locked | 4.118 | 4.439 | 4.510 |
| Ideal diode, R10 10k, R11 47k (first release e build) | Braking 24 A, locked | 3.944 | 4.441 | 4.439 |
| R10 2.2k, R11 10k | 24 A, clocks locked | 4.344 | 4.682 | 4.643 |
| R10 2.2k, R11 10k | Braking 24 A, locked | 4.295 | 4.651 | 4.641 |
| R10 1k, R11 4.7k | 24 A, clocks locked | 4.402 | 4.706 | 4.693 |
| R10 1k, R11 4.7k | Braking 24 A, locked | 4.421 | 4.711 | 4.710 |
| **R10 680 ohm, R11 3.3k, as fitted** | 24 A, clocks locked | 4.424 | 4.721 | 4.729 |
| **R10 680 ohm, R11 3.3k, as fitted** | Braking 24 A, locked | 4.441 | 4.737 | 4.723 |

As fitted, pair matching and the battery lead loop, 4.90 V, 2.5 W (ngspice):

| Case | Mode | MaixCAM pin lowest V | Flow pin lowest / 1 us average V | Matrix GND against carrier GND V |
|---|---|---|---|---|
| Pair matched | 24 A, clocks locked | 4.440 | 4.476 / 4.564 | -0.30 to 0.47 |
| Pair matched | Braking 24 A, locked | 4.454 | 4.382 / 4.476 | -0.48 to 0.31 |
| Q12 20 mV weak | 24 A, clocks locked | 4.454 | 4.477 / 4.564 | -0.31 to 0.47 |
| Q12 20 mV weak | Braking 24 A, locked | 4.466 | 4.383 / 4.477 | -0.48 to 0.31 |
| Lead loop 7.5 nH | 24 A, clocks locked | 4.470 | 4.521 / 4.610 | -0.32 to 0.31 |
| Lead loop 7.5 nH | Braking 24 A, locked | 4.450 | 4.557 / 4.608 | -0.31 to 0.32 |
| Lead loop 10 nH | 24 A, clocks locked | 4.454 | 4.479 / 4.583 | -0.30 to 0.38 |
| Lead loop 10 nH | Braking 24 A, locked | 4.437 | 4.519 / 4.578 | -0.38 to 0.30 |
| Lead loop 15 nH, the model | 24 A, clocks locked | 4.424 | 4.476 / 4.564 | -0.31 to 0.47 |
| Lead loop 15 nH, the model | Braking 24 A, locked | 4.441 | 4.381 / 4.475 | -0.48 to 0.31 |
| Lead loop 22 nH | 24 A, clocks locked | 4.400 | 4.273 / 4.436 | -0.51 to 0.65 |
| Lead loop 22 nH | Braking 24 A, locked | 4.412 | 4.131 / 4.303 | -0.64 to 0.49 |

The MaixCAM on its own USB with the aircraft at 24 A, set point and USB as shown, pair weak (holds Q10 on longest) and strong (ngspice). Net is the average over the last 0.2 ms, positive into the rail:

| Case | Mode | Set point V | Highest for an instant mA | Net into the rail mA |
|---|---|---|---|---|
| usb 5.25 pair 0.46 | 24 A, clocks locked | 4.90 | 0 | -2.2 |
| usb 5.25 pair 0.46 | Braking 24 A, locked | 4.90 | 1 | -1.8 |
| usb 5.00 pair 0.46 | 24 A, clocks locked | 4.90 | 130 | -70.6 |
| usb 5.00 pair 0.46 | Braking 24 A, locked | 4.90 | 38 | -19.6 |
| usb 5.15 pair 0.46 | 24 A, clocks locked | 5.10 | 161 | -112.3 |
| usb 5.15 pair 0.46 | Braking 24 A, locked | 5.10 | 122 | -86.5 |
| usb 5.25 pair 2.2 | 24 A, clocks locked | 4.90 | 0 | -0.7 |
| usb 5.25 pair 2.2 | Braking 24 A, locked | 4.90 | 1 | -0.3 |
| usb 5.00 pair 2.2 | 24 A, clocks locked | 4.90 | 3 | -61.9 |
| usb 5.00 pair 2.2 | Braking 24 A, locked | 4.90 | 1 | -7.2 |
| usb 5.15 pair 2.2 | 24 A, clocks locked | 5.10 | 4 | -97.1 |
| usb 5.15 pair 2.2 | Braking 24 A, locked | 5.10 | 1 | -35.8 |
