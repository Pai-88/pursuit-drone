# Carrier circuits c6 to c9: ngspice and LTspice

Release e netlist: 4 x 330 uF bank (C133476), release e copper. Design simulation of the finished layout's copper. Nothing has been built or measured. Each cell reads ngspice / LTspice. Carrier copper comes from `hardware/carrier/copper_results.md`: the battery path is raised 25 % for hot copper, and the 5 V feeds use the 20 C value because they carry under 0.6 A.

## c6: battery path and 20 A fuses

Fuse: JDT JFC2410-2200TS, 20 A, 1.88 mOhm cold (spec). Opening times come from the average time-current curves of the JFC2410TS sheet, revision 11/05/25, read from its vector artwork. They are averages, not limits. One-pack flight is prohibited in rev A, so the one-pack rows describe a fuse that has already opened.

| Packs | Cell V | Pads at 8.7 A | Pads at 24 A | A per fuse at 24 A |
|---|---|---|---|---|
| 2 | 4.35 | 4.232 / 4.232 | 4.026 / 4.026 | 12.00 / 12.00 |
| 2 | 3.70 | 3.582 / 3.582 | 3.376 / 3.376 | 12.00 / 12.00 |
| 2 | 3.40 | 3.282 / 3.282 | 3.076 / 3.076 | 12.00 / 12.00 |
| 1 fuse open | 4.35 | 4.133 / 4.133 | 3.750 / 3.750 | 24.00 / 24.00 |
| 1 fuse open | 3.70 | 3.483 / 3.483 | 3.100 / 3.100 | 24.00 / 24.00 |
| 1 fuse open | 3.40 | 3.183 / 3.183 | 2.800 / 2.800 | 24.00 / 24.00 |

Hard shorts at the Matrix pads, from the curve integrated over the simulated current:

| Short | Packs | Cell V | Peak A in fuse 1 | 20 A fuse opens, ms | 25 A fuse opens, ms |
|---|---|---|---|---|---|
| 1 mOhm | 2 | 4.35 | 176.9 / 176.0 | 16.3 / 16.3 | 27.9 / 27.9 |
| 20 mOhm | 2 | 4.35 | 69.0 / 69.0 | 240.9 / 240.9 | 790.5 / 790.5 |
| 1 mOhm | 2 | 3.40 | 138.3 / 137.5 | 31.5 / 31.5 | 51.3 / 51.3 |
| 20 mOhm | 2 | 3.40 | 53.9 / 53.9 | 875.7 / 875.7 | over 1500 |
| 1 mOhm | 1 fuse open | 4.35 | 202.4 / 201.1 | 11.8 / 11.8 | 20.4 / 20.4 |
| 20 mOhm | 1 fuse open | 4.35 | 106.1 / 106.1 | 60.4 / 60.4 | 92.9 / 92.9 |
| 1 mOhm | 1 fuse open | 3.40 | 157.9 / 157.1 | 22.3 / 22.3 | 37.4 / 37.4 |
| 20 mOhm | 1 fuse open | 3.40 | 82.9 / 82.9 | 123.7 / 123.7 | 231.3 / 231.3 |

Resistive faults, steady current per fuse, with the opening time read from the same curves:

| Fault | Packs | Cell V | A per fuse | Fault power W | 20 A fuse | 25 A fuse |
|---|---|---|---|---|---|---|
| 20 mOhm | 2 | 4.35 | 64.9 / 64.9 | 337 | 280 ms | 882 ms |
| 40 mOhm | 2 | 4.35 | 40.6 / 40.6 | 264 | 4.5 s | 96.3 s |
| 45 mOhm | 2 | 4.35 | 37.2 / 37.2 | 249 | 11.1 s | over 100 s |
| 50 mOhm | 2 | 4.35 | 34.2 / 34.2 | 235 | 32.0 s | over 100 s |
| 55 mOhm | 2 | 4.35 | 31.7 / 31.7 | 222 | 93.4 s | over 100 s |
| 60 mOhm | 2 | 4.35 | 29.6 / 29.6 | 210 | over 100 s | over 100 s |
| 80 mOhm | 2 | 4.35 | 23.3 / 23.3 | 173 | over 100 s | over 100 s |
| 100 mOhm | 2 | 4.35 | 19.2 / 19.2 | 147 | over 100 s | over 100 s |
| 150 mOhm | 2 | 4.35 | 13.3 / 13.3 | 106 | over 100 s | over 100 s |
| 250 mOhm | 2 | 4.35 | 8.3 / 8.3 | 68 | over 100 s | over 100 s |
| 20 mOhm | 2 | 3.40 | 50.7 / 50.7 | 206 | 948 ms | 5.9 s |
| 40 mOhm | 2 | 3.40 | 31.8 / 31.8 | 161 | 92.4 s | over 100 s |
| 45 mOhm | 2 | 3.40 | 29.1 / 29.1 | 152 | over 100 s | over 100 s |
| 50 mOhm | 2 | 3.40 | 26.8 / 26.8 | 143 | over 100 s | over 100 s |
| 55 mOhm | 2 | 3.40 | 24.8 / 24.8 | 135 | over 100 s | over 100 s |
| 60 mOhm | 2 | 3.40 | 23.1 / 23.1 | 128 | over 100 s | over 100 s |
| 80 mOhm | 2 | 3.40 | 18.2 / 18.2 | 106 | over 100 s | over 100 s |
| 100 mOhm | 2 | 3.40 | 15.0 / 15.0 | 90 | over 100 s | over 100 s |
| 150 mOhm | 2 | 3.40 | 10.4 / 10.4 | 65 | over 100 s | over 100 s |
| 250 mOhm | 2 | 3.40 | 6.5 / 6.5 | 42 | over 100 s | over 100 s |

**Residual risk.** With two packs, a resistive fault from about 40 mOhm at a 3.40 V cell and about 55 mOhm at 4.35 V holds each fuse under the 31.6 A at which the sheet's average curve starts, so it may not open within about 100 s while the fault dissipates up to about 221 W. The fuses protect against hard shorts, not against a slow resistive failure.

Two-pack clearing, average curve: 16 to 31 ms for a 1 mOhm short and 241 to 876 ms for a 20 mOhm short, across 3.40 to 4.35 V.

At the 24 A limit with two packs: 12.0 A per fuse, 60 % of 20 A. If one fuse has opened, the other carries the full 24 A: above its rating but below the 31.6 A at which the sheet's average curve starts (about 100 s), so it may hold for many seconds. Land at once. A cold 20 A fuse at 12 A dissipates 0.27 W.

Packs joined with a voltage difference (ngspice): 0.05 V gives 1.1 A; 0.30 V gives 6.5 A; 0.75 V gives 16.3 A.

## c7: capacitor bank at 96 kHz, 4 x 330 uF

APXF6R3ARA331MF61G (C133476): 330 uF, 6.3 V, surge 7.2 V, 10 mOhm maximum, 3.9 A rms at 105 C and 100 kHz (spec, Chemi-Con PXF catalog, same series as the release d 220 uF part). Rating of one capacitor at 96 kHz: 2.73 to 3.81 A rms (calc, from the catalog's 50 kHz and 100 kHz multipliers). 24 A is the one current limit: 6 A per motor at the Betaflight setting `motor_output_limit = 70` (est until the motor test measures it).

| Cell V | Case | Ripple at 24 A, V | Pads lowest V | A rms per part, hover | A rms per part, 24 A | 24 A as % of rating |
|---|---|---|---|---|---|---|
| 3.60 | Two packs, clocks locked in phase | 0.879 / 0.883 | 2.865 / 2.863 | 2.95 / 2.96 | 4.70 / 4.71 | 123 to 172 % |
| 3.60 | Two packs, clocks drifting | 0.636 / 0.636 | 2.931 / 2.929 | 1.26 / 1.27 | 2.29 / 2.29 | 60 to 84 % |
| 3.60 | One fuse open, in phase | 0.881 / 0.880 | 2.619 / 2.620 | 3.04 / 3.05 | 4.88 / 4.88 | 128 to 179 % |
| 3.60 | One fuse open, drifting | 0.634 / 0.634 | 2.687 / 2.686 | 1.30 / 1.30 | 2.37 / 2.37 | 62 to 87 % |
| 3.30 | Two packs, clocks locked in phase | 0.883 / 0.883 | 2.562 / 2.563 | 2.95 / 2.96 | 4.70 / 4.71 | 123 to 172 % |
| 3.30 | Two packs, clocks drifting | 0.635 / 0.636 | 2.630 / 2.629 | 1.26 / 1.27 | 2.29 / 2.29 | 60 to 84 % |
| 3.30 | One fuse open, in phase | 0.881 / 0.880 | 2.318 / 2.320 | 3.04 / 3.05 | 4.88 / 4.88 | 128 to 179 % |
| 3.30 | One fuse open, drifting | 0.634 / 0.634 | 2.387 / 2.386 | 1.30 / 1.30 | 2.37 / 2.37 | 62 to 87 % |

**The burst limit stays, whatever the clocks do.** The rating is a heating limit: 20 K internal rise at rated ripple (spec, Chemi-Con life-estimation note). Each motor's ESC runs its own clock, so the four phases should drift through every alignment, with beats of about 1 kHz (est). The element's thermal time constant is 18 to 35 s (calc, 0.13 J/K est), so it heats on the beat-averaged current, which is the drifting row:

- Drifting, 24 A: 2.29 A per part, 60 to 84 % of the rating.
- If the clocks were truly locked: 4.70 A would pass the 20 K rise after 14 to 19 s of continuous burst.
- Board heat adds to this: on 35 um copper in still air, a held 24 A burst brings a capacitor pad to 105 C in about 36 s (calc, `copper_results.md`).

**Operating limit:** no continuous burst longer than 10 s, even if the ESC phases are seen to drift, because the limit is set by heat.

**Firmware thresholds, read as loaded volts.** The firmware caps throttle at 3.30 V and lands at 3.15 V on the filtered, loaded reading. The pad minimum under the PWM ripple sits below that reading by the amount shown (sim):

| Loaded reading V | 24 A locked | 24 A drifting | Hover locked | Hover drifting |
|---|---|---|---|---|
| 3.30 | 2.86 | 2.93 | 2.97 | 3.12 |
| 3.15 | 2.71 | 2.78 | 2.82 | 2.97 |

The lowest case is 2.71 V, above the 2.5 V regulator stop assumed in c8 (est) but **below the 2.85 V that BetaFPV states for a newer board**. The Matrix regulator's real stop voltage is not published, so a bench step finds it, and the firmware thresholds must be set from it before flight.

The link between the bank and the Matrix pads (factory lead, 15 nH, est) peaks at 1.26 V at 24 A in phase. About half of that appears across the BAT- lead, now the only ground between the carrier and the Matrix. The lead drop above is an edge quantity and the time step moves it (50 ns step, up to a factor of 2 between the two programs). The receiver levels are in `RESULTS_rev_e_fit.md` (c11): with C5 220 pF fitted, R1 1 kOhm and C5's ground return included, the worst XIAO receive level is 0.43 V low and 2.87 V high against 0.825 and 2.475 V, a margin of 0.397 V (ngspice; LTspice 0.407 V). C5, a 220 pF 0603 from XIAO_RX_FC to ground, is fitted in release e. Bring-up tests the UART at real current on the tethered stand and passes on `fc_rx.dropped()`.

## c7b: peak bus at a full 4.35 V cell

Braking is modelled as the ESC's pulse train with its sign reversed, 24 A returned at 0.70 duty, an upper case (est). The packs stay connected. 

| Mode | Case | Bank peak V | Pads, 1 us average V | Pads, raw 30 ns edge V | Bank peak with 880 uF, the release d bank (ngspice) |
|---|---|---|---|---|---|
| Running | Two packs, in phase | 4.311 / 4.311 | 4.627 / 4.628 | 5.113 / 5.479 | 4.308 |
| Running | Two packs, drifting | 4.300 / 4.300 | 4.461 / 4.462 | 4.711 / 4.914 | 4.301 |
| Running | One fuse open, in phase | 4.211 / 4.211 | 4.464 / 4.465 | 4.964 / 5.250 | 4.212 |
| Running | One fuse open, drifting | 4.202 / 4.202 | 4.331 / 4.332 | 4.541 / 4.668 | 4.203 |
| Braking | Two packs, in phase | 4.657 / 4.690 | 5.053 / 5.053 | 5.925 / 6.245 | 4.639 |
| Braking | Two packs, drifting | 4.641 / 4.649 | 4.985 / 4.986 | 5.395 / 5.466 | 4.631 |
| Braking | One fuse open, in phase | 4.862 / 4.903 | 5.262 / 5.261 | 6.077 / 6.451 | 4.852 |
| Braking | One fuse open, drifting | 4.853 / 4.859 | 5.194 / 5.195 | 5.611 / 5.676 | 4.842 |

**Result.** The capacitors see at most 4.69 V with two packs and 4.90 V with one fuse open, against 6.3 V rated and 7.2 V surge (spec). Going from 880 uF to 1320 uF moves the bank peak by 18 mV at most: at these frequencies ESR and lead inductance set the peak, not the capacitance. The Matrix pads themselves reach 5.05 V as a 1 us average. On the 30 ns edge they reach 5.92 to 6.25 V (6.08 to 6.45 V with one fuse open) at a full 4.35 V cell: the two programs differ there because the edge depends on each one's time step, so treat it as a range. The Matrix's own input limit is not published, so this is an open item and bring-up records the pad peak on a scope. A pack charged to 4.20 V, as OPS-03 requires, lowers every figure by 0.15 V.

**Packs must stay connected under power.** Four rotors at the limit hold about 12 J (est: 2.6e-7 kg m2 each at about 46,000 rpm). Neither 880 uF nor 1320 uF can take that without the packs: the ESC's braking current needs the cells, which is why the path has no ideal diode.

## c8: 5 V feeds, 3.30 V cell, 0 C, both diodes at maximum, worst transient (release d, DSL34 feed)

Release e replaces the DSL34 by an ideal diode, so the MaixCAM column below is the release d bound. The release e figures are 4.443 V lowest at a 7.5 nH lead and 4.424 V at 15 nH with the 24 A ground bounce (sim, c13) and 4.700 V at a 4.90 V set point with a quiet ground (sim, c12), both in `RESULTS_rev_e_fit.md`, transistor model LTspice standard.bjt 2N3906 (NXP, TR 250 ns). The XIAO, flow sensor and range sensor columns apply to both, with a quiet ground; c13 gives the flow pin under the bounce.

SH contacts 40 mOhm each on the MaixCAM and flow sensor (spec, JST maximum). The range sensor is soldered, 150 mA, 90 mm leads. Ground returns through BAT-.

| Matrix set point V | 5 V pad lowest | MaixCAM lowest (limit 4.40) | XIAO VIN lowest | Flow sensor lowest (limit 4.5) | Range sensor lowest |
|---|---|---|---|---|---|
| 4.75 | 4.662 / 4.662 | 4.160 / 4.160 | 3.656 / 3.656 | 4.649 / 4.649 | 3.279 / 3.279 |
| 4.90 | 4.812 / 4.812 | 4.318 / 4.318 | 3.805 / 3.805 | 4.799 / 4.799 | 3.279 / 3.279 |
| 4.95 | 4.862 / 4.862 | 4.371 / 4.371 | 3.855 / 3.855 | 4.849 / 4.849 | 3.279 / 3.279 |
| 4.97 | 4.881 / 4.881 | 4.392 / 4.392 | 3.875 / 3.875 | 4.869 / 4.869 | 3.279 / 3.279 |
| 5.00 | 4.911 / 4.911 | 4.423 / 4.423 | 3.905 / 3.905 | 4.899 / 4.899 | 3.279 / 3.279 |
| 5.05 | 4.961 / 4.961 | 4.475 / 4.475 | 3.955 / 3.955 | 4.949 / 4.949 | 3.279 / 3.279 |
| 5.10 | 5.011 / 5.011 | 4.528 / 4.528 | 4.005 / 4.005 | 4.999 / 4.999 | 3.279 / 3.279 |

**True margin.** MaixCAM reaches 4.40 V at a Matrix set point of 4.978 V (ngspice) and 4.978 V (LTspice). At the old 4.97 V line it would see 4.392 V, 8 mV under its limit. At a nominal 5.00 V it sees 4.423 V, 23 mV over. The Matrix regulator's real set point is not published. The 4.97 V bench gate is dropped: bring-up measures the MaixCAM pin itself under real load at a 3.30 V cell.

## c9: I2C through the carrier, SCL 25.5 mm, SDA 46.2 mm, soldered, lead modelled at 90 mm (76.8 mm routed, limit 80)

| Module pull-up | SCL rise ns (limit 120) | SDA rise ns (limit 120) | SCL lowest V (limit -0.5) | SDA lowest V (limit -0.5) |
|---|---|---|---|---|
| none | 28.1 / 28.1 | 40.3 / 40.3 | 0.204 / 0.204 | 0.219 / 0.219 |
| 10k | 24.0 / 24.0 | 33.6 / 33.6 | 0.242 / 0.242 | 0.260 / 0.260 |
| 4.7k | 19.8 / 20.0 | 28.3 / 28.3 | 0.285 / 0.285 | 0.306 / 0.306 |
| 2.2k | 15.1 / 15.1 | 21.0 / 21.0 | 0.374 / 0.374 | 0.401 / 0.401 |

## Agreement between the two programs

| Circuit | Largest difference on any value above |
|---|---|
| c6 | 0.66 % |
| c7 | 0.40 % |
| c7b | 0.85 % |
| c7b raw 30 ns edge (time-step dependent) | 7.16 % |
| c8 | 0.00 % |
| c9 | 0.71 % |
