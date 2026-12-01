# Carrier circuits c6 to c9: ngspice and LTspice

Design simulation of the finished layout's copper. Nothing has been built or measured. Each cell reads ngspice / LTspice. Carrier copper comes from `hardware/carrier/copper_results.md`: the battery path is raised 25 % for hot copper, and the 5 V feeds use the 20 C value because they carry under 0.6 A.

## c6: battery path and 20 A fuses

Fuse: JDT JFC2410-2200TS, 20 A, 1.88 mOhm cold (spec). Opening times come from the average time-current curves of the JFC2410TS sheet, revision 11/05/25, read from its vector artwork. They are averages, not limits. One-pack flight is prohibited in rev A, so the one-pack rows describe a fuse that has already opened.

| Packs | Cell V | Pads at 8.7 A | Pads at 24 A | A per fuse at 24 A |
|---|---|---|---|---|
| 2 | 4.35 | 4.230 / 4.230 | 4.020 / 4.020 | 12.00 / 12.00 |
| 2 | 3.70 | 3.580 / 3.580 | 3.370 / 3.370 | 12.00 / 12.00 |
| 2 | 3.40 | 3.280 / 3.280 | 3.070 / 3.070 | 12.00 / 12.00 |
| 1 fuse open | 4.35 | 4.132 / 4.132 | 3.749 / 3.749 | 24.00 / 24.00 |
| 1 fuse open | 3.70 | 3.482 / 3.482 | 3.099 / 3.099 | 24.00 / 24.00 |
| 1 fuse open | 3.40 | 3.182 / 3.182 | 2.799 / 2.799 | 24.00 / 24.00 |

Hard shorts at the Matrix pads, from the curve integrated over the simulated current:

| Short | Packs | Cell V | Peak A in fuse 1 | 20 A fuse opens, ms | 25 A fuse opens, ms |
|---|---|---|---|---|---|
| 1 mOhm | 2 | 4.35 | 175.4 / 174.5 | 17.1 / 17.1 | 29.1 / 29.1 |
| 20 mOhm | 2 | 4.35 | 68.5 / 68.5 | 248.7 / 248.7 | 835.0 / 835.0 |
| 1 mOhm | 2 | 3.40 | 137.1 / 136.4 | 33.1 / 33.1 | 53.6 / 53.6 |
| 20 mOhm | 2 | 3.40 | 53.6 / 53.6 | 913.9 / 913.9 | over 1500 |
| 1 mOhm | 1 fuse open | 4.35 | 204.9 / 203.4 | 11.8 / 11.8 | 20.5 / 20.5 |
| 20 mOhm | 1 fuse open | 4.35 | 106.0 / 106.0 | 60.5 / 60.5 | 93.1 / 93.1 |
| 1 mOhm | 1 fuse open | 3.40 | 160.1 / 159.1 | 22.4 / 22.4 | 37.5 / 37.5 |
| 20 mOhm | 1 fuse open | 3.40 | 82.9 / 82.9 | 124.1 / 124.1 | 232.5 / 232.5 |

Resistive faults, steady current per fuse, with the opening time read from the same curves:

| Fault | Packs | Cell V | A per fuse | Fault power W | 20 A fuse | 25 A fuse |
|---|---|---|---|---|---|---|
| 20 mOhm | 2 | 4.35 | 64.5 / 64.5 | 332 | 289 ms | 927 ms |
| 40 mOhm | 2 | 4.35 | 40.5 / 40.5 | 262 | 4.7 s | over 100 s |
| 45 mOhm | 2 | 4.35 | 37.0 / 37.0 | 247 | 11.7 s | over 100 s |
| 50 mOhm | 2 | 4.35 | 34.1 / 34.1 | 233 | 33.7 s | over 100 s |
| 55 mOhm | 2 | 4.35 | 31.6 / 31.6 | 220 | 97.9 s | over 100 s |
| 60 mOhm | 2 | 4.35 | 29.5 / 29.5 | 209 | over 100 s | over 100 s |
| 80 mOhm | 2 | 4.35 | 23.2 / 23.2 | 172 | over 100 s | over 100 s |
| 100 mOhm | 2 | 4.35 | 19.1 / 19.1 | 146 | over 100 s | over 100 s |
| 150 mOhm | 2 | 4.35 | 13.3 / 13.3 | 106 | over 100 s | over 100 s |
| 250 mOhm | 2 | 4.35 | 8.2 / 8.2 | 68 | over 100 s | over 100 s |
| 20 mOhm | 2 | 3.40 | 50.4 / 50.4 | 203 | 987 ms | 6.3 s |
| 40 mOhm | 2 | 3.40 | 31.6 / 31.6 | 160 | 98.2 s | over 100 s |
| 45 mOhm | 2 | 3.40 | 28.9 / 28.9 | 151 | over 100 s | over 100 s |
| 50 mOhm | 2 | 3.40 | 26.7 / 26.7 | 142 | over 100 s | over 100 s |
| 55 mOhm | 2 | 3.40 | 24.7 / 24.7 | 135 | over 100 s | over 100 s |
| 60 mOhm | 2 | 3.40 | 23.1 / 23.1 | 128 | over 100 s | over 100 s |
| 80 mOhm | 2 | 3.40 | 18.1 / 18.1 | 105 | over 100 s | over 100 s |
| 100 mOhm | 2 | 3.40 | 14.9 / 14.9 | 89 | over 100 s | over 100 s |
| 150 mOhm | 2 | 3.40 | 10.4 / 10.4 | 65 | over 100 s | over 100 s |
| 250 mOhm | 2 | 3.40 | 6.4 / 6.4 | 42 | over 100 s | over 100 s |

**Residual risk.** With two packs, a resistive fault from about 40 mOhm at a 3.40 V cell and about 55 mOhm at 4.35 V holds each fuse under the 31.6 A at which the sheet's average curve starts, so it may not open within about 100 s while the fault dissipates up to about 220 W. The fuses protect against hard shorts, not against a slow resistive failure.

Two-pack clearing, average curve: 17 to 33 ms for a 1 mOhm short and 249 to 914 ms for a 20 mOhm short, across 3.40 to 4.35 V.

At the 24 A limit with two packs: 12.0 A per fuse, 60 % of 20 A. If one fuse has opened, the other carries the full 24 A: above its rating but below the 31.6 A at which the sheet's average curve starts (about 100 s), so it may hold for many seconds. Land at once. A cold 20 A fuse at 12 A dissipates 0.27 W.

Packs joined with a voltage difference (ngspice): 0.05 V gives 1.1 A; 0.30 V gives 6.6 A; 0.75 V gives 16.6 A.

## c7: capacitor bank at 96 kHz, 4 x 220 uF

APXF6R3ARA221MF61G: 220 uF, 6.3 V, surge 7.2 V, 10 mOhm maximum, 3.9 A rms at 105 C and 100 kHz (spec, Chemi-Con PXF catalog). Rating of one capacitor at 96 kHz: 2.73 to 3.81 A rms (calc, from the catalog's 50 kHz and 100 kHz multipliers). 24 A is the one current limit: 6 A per motor at the Betaflight setting `motor_output_limit = 70` (est until the motor test measures it).

| Cell V | Case | Ripple at 24 A, V | Pads lowest V | A rms per part, hover | A rms per part, 24 A | 24 A as % of rating |
|---|---|---|---|---|---|---|
| 3.60 | Two packs, clocks locked in phase | 0.858 / 0.862 | 2.879 / 2.877 | 2.95 / 2.96 | 4.72 / 4.72 | 124 to 173 % |
| 3.60 | Two packs, clocks drifting | 0.624 / 0.625 | 2.941 / 2.939 | 1.26 / 1.26 | 2.29 / 2.29 | 60 to 84 % |
| 3.60 | One fuse open, in phase | 0.854 / 0.856 | 2.640 / 2.639 | 3.01 / 3.02 | 4.85 / 4.85 | 127 to 178 % |
| 3.60 | One fuse open, drifting | 0.621 / 0.621 | 2.703 / 2.702 | 1.29 / 1.29 | 2.36 / 2.36 | 62 to 86 % |
| 3.30 | Two packs, clocks locked in phase | 0.858 / 0.861 | 2.579 / 2.577 | 2.95 / 2.96 | 4.72 / 4.72 | 124 to 173 % |
| 3.30 | Two packs, clocks drifting | 0.623 / 0.625 | 2.640 / 2.639 | 1.26 / 1.26 | 2.29 / 2.29 | 60 to 84 % |
| 3.30 | One fuse open, in phase | 0.856 / 0.856 | 2.339 / 2.339 | 3.01 / 3.02 | 4.85 / 4.85 | 127 to 178 % |
| 3.30 | One fuse open, drifting | 0.620 / 0.621 | 2.402 / 2.401 | 1.29 / 1.29 | 2.36 / 2.36 | 62 to 86 % |

**The burst limit stays, whatever the clocks do.** The rating is a heating limit: 20 K internal rise at rated ripple (spec, Chemi-Con life-estimation note). Each motor's ESC runs its own clock, so the four phases should drift through every alignment, with beats of about 1 kHz (est). The element's thermal time constant is 18 to 35 s (calc, 0.13 J/K est), so it heats on the beat-averaged current, which is the drifting row:

- Drifting, 24 A: 2.29 A per part, 60 to 84 % of the rating.
- If the clocks were truly locked: 4.72 A would pass the 20 K rise after 14 to 19 s of continuous burst.
- Board heat adds to this: on 35 um copper in still air, a held 24 A burst brings a capacitor pad to 105 C in about 33 s (calc, `copper_results.md`).

**Operating limit:** no continuous burst longer than 10 s, even if the ESC phases are seen to drift, because the limit is set by heat.

**Firmware thresholds, read as loaded volts.** The firmware caps throttle at 3.30 V and lands at 3.15 V on the filtered, loaded reading. The pad minimum under the PWM ripple sits below that reading by the amount shown (sim):

| Loaded reading V | 24 A locked | 24 A drifting | Hover locked | Hover drifting |
|---|---|---|---|---|
| 3.30 | 2.88 | 2.94 | 2.98 | 3.13 |
| 3.15 | 2.73 | 2.79 | 2.83 | 2.98 |

The lowest case is 2.73 V, above the 2.5 V regulator stop assumed in c8 (est) but **below the 2.85 V that BetaFPV states for a newer board**. The Matrix regulator's real stop voltage is not published, so a bench step finds it, and the firmware thresholds must be set from it before flight.

The link between the bank and the Matrix pads (factory lead, 15 nH, est) peaks at 1.23 V at 24 A in phase. About half of that appears across the BAT- lead, now the only ground between the carrier and the Matrix, so the UART ground can bounce by about 0.62 V nominal, and up to about 1.1 V on inputs whose thresholds have not been measured (sim, est lead). The 1 kOhm series resistors limit the injected current. Bring-up tests the UART at real current on the tethered stand and passes on `fc_rx.dropped()`. C5, a 220 pF 0603 from XIAO_RX_FC to ground, is not fitted and is there if that test fails.

## c7b: peak bus at a full 4.35 V cell

Braking is modelled as the ESC's pulse train with its sign reversed, 24 A returned at 0.70 duty, an upper case (est). The packs stay connected. 

| Mode | Case | Bank peak V | Pads, 1 us average V | Pads, raw 30 ns edge V | Bank peak with 1320 uF (ngspice) |
|---|---|---|---|---|---|
| Running | Two packs, in phase | 4.308 / 4.308 | 4.606 / 4.607 | 5.101 / 5.420 | 4.311 |
| Running | Two packs, drifting | 4.301 / 4.301 | 4.453 / 4.454 | 4.727 / 4.902 | 4.300 |
| Running | One fuse open, in phase | 4.214 / 4.214 | 4.444 / 4.445 | 4.970 / 5.255 | 4.212 |
| Running | One fuse open, drifting | 4.205 / 4.205 | 4.323 / 4.324 | 4.512 / 4.656 | 4.204 |
| Braking | Two packs, in phase | 4.634 / 4.670 | 5.036 / 5.038 | 5.867 / 6.220 | 4.652 |
| Braking | Two packs, drifting | 4.625 / 4.633 | 4.976 / 4.976 | 5.378 / 5.441 | 4.636 |
| Braking | One fuse open, in phase | 4.837 / 4.876 | 5.242 / 5.242 | 6.066 / 6.419 | 4.855 |
| Braking | One fuse open, drifting | 4.832 / 4.840 | 5.179 / 5.179 | 5.608 / 5.645 | 4.842 |

**Result.** The capacitors see at most 4.67 V with two packs and 4.88 V with one fuse open, against 6.3 V rated and 7.2 V surge (spec). Going from 1320 uF to 880 uF moves the bank peak by 18 mV at most: at these frequencies ESR and lead inductance set the peak, not the capacitance. The Matrix pads themselves reach 5.04 V as a 1 us average. On the 30 ns edge they reach 5.87 to 6.22 V (6.07 to 6.42 V with one fuse open) at a full 4.35 V cell: the two programs differ there because the edge depends on each one's time step, so treat it as a range. The Matrix's own input limit is not published, so this is an open item and bring-up records the pad peak on a scope. A pack charged to 4.20 V, as OPS-03 requires, lowers every figure by 0.15 V.

**Packs must stay connected under power.** Four rotors at the limit hold about 12 J (est: 2.6e-7 kg m2 each at about 46,000 rpm). Neither 880 uF nor 1320 uF can take that without the packs: the ESC's braking current needs the cells, which is why the path has no ideal diode.

## c8: 5 V feeds, 3.30 V cell, 0 C, both diodes at maximum, worst transient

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
| c6 | 0.74 % |
| c7 | 0.40 % |
| c7b | 0.81 % |
| c7b raw 30 ns edge (time-step dependent) | 6.26 % |
| c8 | 0.00 % |
| c9 | 0.71 % |
