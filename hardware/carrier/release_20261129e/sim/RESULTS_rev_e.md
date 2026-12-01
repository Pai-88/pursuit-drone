# Release e study, items 3 and 4: ngspice and LTspice

Design simulation. Nothing has been built or measured. Each cell reads ngspice / LTspice. Decks come from `rev_e_gen.py`, run by `run_rev_e.sh`, read by this script.

## Item 3: MaixCAM feed, c8 worst transient (3.30 V cell, 0 C, XIAO diode at maximum)

Lowest = lowest MaixCAM pin over the run (XIAO burst, then the MaixCAM step to its peak). Drop = across the feed element at the peak.

| Feed | Matrix set point V | MaixCAM lowest V (limit 4.40) | MaixCAM at peak, settled V | Feed drop at peak V | Feed drop at 1.2 W V | Flow lowest V (limit 4.5) |
|---|---|---|---|---|---|---|
| Release d, DSL34 (1N5817 max curve) | 4.90 | 4.318 / 4.318 | 4.389 / 4.389 | 0.426 / 0.426 | 0.400 / 0.400 | 4.799 / 4.799 |
| Release d, DSL34 (1N5817 max curve) | 4.95 | 4.371 / 4.371 | 4.441 / 4.441 | 0.426 / 0.426 | 0.400 / 0.400 | 4.849 / 4.849 |
| Release d, DSL34 (1N5817 max curve) | 5.00 | 4.423 / 4.423 | 4.493 / 4.493 | 0.425 / 0.425 | 0.399 / 0.399 | 4.899 / 4.899 |
| Release d, DSL34 (1N5817 max curve) | 5.05 | 4.475 / 4.475 | 4.544 / 4.544 | 0.425 / 0.425 | 0.398 / 0.398 | 4.949 / 4.949 |
| Release d, DSL34 (1N5817 max curve) | 5.10 | 4.528 / 4.528 | 4.596 / 4.596 | 0.424 / 0.424 | 0.398 / 0.398 | 4.999 / 4.999 |
| A: MBR120VLSFT1G | 4.90 | 4.418 / 4.418 | 4.488 / 4.488 | 0.330 / 0.330 | 0.315 / 0.315 | 4.799 / 4.799 |
| A: MBR120VLSFT1G | 4.95 | 4.471 / 4.471 | 4.539 / 4.539 | 0.329 / 0.329 | 0.314 / 0.314 | 4.849 / 4.849 |
| A: MBR120VLSFT1G | 5.00 | 4.523 / 4.523 | 4.590 / 4.590 | 0.329 / 0.329 | 0.314 / 0.314 | 4.899 / 4.899 |
| A: MBR120VLSFT1G | 5.05 | 4.575 / 4.575 | 4.642 / 4.642 | 0.329 / 0.329 | 0.314 / 0.314 | 4.949 / 4.949 |
| A: MBR120VLSFT1G | 5.10 | 4.626 / 4.626 | 4.693 / 4.693 | 0.328 / 0.328 | 0.314 / 0.314 | 4.999 / 4.999 |
| B: AO3401A ideal diode, Q12 +20 mV | 4.90 | 4.688 / - | 4.754 / - | 0.068 / - | 0.064 / - | 4.799 / - |
| B: AO3401A ideal diode, Q12 +20 mV | 4.95 | 4.740 / - | 4.806 / - | 0.067 / - | 0.064 / - | 4.849 / - |
| B: AO3401A ideal diode, Q12 +20 mV | 5.00 | 4.792 / - | 4.857 / - | 0.067 / - | 0.064 / - | 4.899 / - |
| B: AO3401A ideal diode, Q12 +20 mV | 5.05 | 4.843 / - | 4.908 / - | 0.067 / - | 0.064 / - | 4.949 / - |
| B: AO3401A ideal diode, Q12 +20 mV | 5.10 | 4.895 / - | 4.958 / - | 0.067 / - | 0.064 / - | 4.999 / - |
| B: AO3401A ideal diode, matched | 4.90 | 4.704 / - | 4.770 / - | 0.052 / - | 0.047 / - | 4.799 / - |
| B: AO3401A ideal diode, matched | 4.95 | 4.756 / - | 4.821 / - | 0.052 / - | 0.047 / - | 4.849 / - |
| B: AO3401A ideal diode, matched | 5.00 | 4.808 / - | 4.872 / - | 0.052 / - | 0.047 / - | 4.899 / - |
| B: AO3401A ideal diode, matched | 5.05 | 4.859 / - | 4.923 / - | 0.051 / - | 0.047 / - | 4.949 / - |
| B: AO3401A ideal diode, matched | 5.10 | 4.911 / - | 4.974 / - | 0.051 / - | 0.047 / - | 4.999 / - |
| B: as pfet, MaixCAM peak 2.5 W | 4.90 | 4.624 / - | 4.733 / - | 0.070 / - | 0.064 / - | 4.782 / - |
| B: as pfet, MaixCAM peak 2.5 W | 4.95 | 4.676 / - | 4.784 / - | 0.070 / - | 0.064 / - | 4.833 / - |
| B: as pfet, MaixCAM peak 2.5 W | 5.00 | 4.729 / - | 4.836 / - | 0.069 / - | 0.064 / - | 4.884 / - |
| B: as pfet, MaixCAM peak 2.5 W | 5.05 | 4.781 / - | 4.887 / - | 0.069 / - | 0.064 / - | 4.935 / - |
| B: as pfet, MaixCAM peak 2.5 W | 5.10 | 4.834 / - | 4.938 / - | 0.069 / - | 0.064 / - | 4.986 / - |
| B2: LM66100 | 4.90 | 4.707 / - | 4.772 / - | 0.051 / - | 0.030 / - | 4.799 / - |
| B2: LM66100 | 4.95 | 4.759 / - | 4.823 / - | 0.050 / - | 0.030 / - | 4.849 / - |
| B2: LM66100 | 5.00 | 4.811 / - | 4.874 / - | 0.050 / - | 0.029 / - | 4.899 / - |
| B2: LM66100 | 5.05 | 4.863 / - | 4.926 / - | 0.049 / - | 0.029 / - | 4.949 / - |
| B2: LM66100 | 5.10 | 4.915 / - | 4.977 / - | 0.049 / - | 0.029 / - | 4.999 / - |
| C: TPS61023 boost, low corner 4.79 V | 4.90 | 4.677 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.793 / - |
| C: TPS61023 boost, low corner 4.79 V | 4.95 | 4.677 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.843 / - |
| C: TPS61023 boost, low corner 4.79 V | 5.00 | 4.677 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.893 / - |
| C: TPS61023 boost, low corner 4.79 V | 5.05 | 4.677 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.943 / - |
| C: TPS61023 boost, low corner 4.79 V | 5.10 | 4.677 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.993 / - |
| C: boost, VBAT 2.58 V | 4.90 | 4.667 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.775 / - |
| C: boost, VBAT 2.58 V | 4.95 | 4.667 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.825 / - |
| C: boost, VBAT 2.58 V | 5.00 | 4.667 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.875 / - |
| C: boost, VBAT 2.58 V | 5.05 | 4.667 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.925 / - |
| C: boost, VBAT 2.58 V | 5.10 | 4.667 / - | 4.728 / - | 0.000 / - | 0.000 / - | 4.975 / - |

## Item 3: MaixCAM on its own USB (back-feed)

USB joins at 0.5 ms through 0.2 Ohm (est). Into the rail = current from the feed back into 5V_IN, positive is back-feed. Cases: 1 aircraft off, USB 5.25 V; 2 aircraft on at 4.90 V, USB 5.25 V; 3 on at 4.90 V, USB 5.00 V; 4 on at 5.10 V, USB 5.15 V.

| Feed | Case | Into the rail, highest mA | Into the rail, settled mA | 5V_IN settled V | MaixCAM V |
|---|---|---|---|---|---|
| Release d DSL34 | 1 | 0.04 / 0.04 | 0.00 / 0.00 | 0.000 / 0.000 | 5.188 / 5.188 |
| Release d DSL34 | 2 | 0.00 / 0.00 | 0.00 / 0.00 | 4.900 / 4.900 | 5.188 / 5.188 |
| Release d DSL34 | 3 | 0.00 / 0.00 | 0.00 / 0.00 | 4.900 / 4.900 | 4.935 / 4.935 |
| Release d DSL34 | 4 | 0.00 / 0.00 | -0.00 / -0.00 | 5.100 / 5.100 | 5.087 / 5.087 |
| A: MBR120VL | 1 | 0.03 / 0.03 | 0.00 / 0.00 | 0.000 / 0.000 | 5.188 / 5.188 |
| A: MBR120VL | 2 | 0.00 / 0.00 | 0.00 / 0.00 | 4.900 / 4.900 | 5.188 / 5.188 |
| A: MBR120VL | 3 | 0.00 / 0.00 | 0.00 / 0.00 | 4.900 / 4.900 | 4.935 / 4.935 |
| A: MBR120VL | 4 | 0.00 / 0.00 | -0.00 / -0.00 | 5.100 / 5.100 | 5.087 / 5.087 |
| B: AO3401A, Q12 -20 mV | 1 | 0.04 / - | 0.00 / - | 0.000 / - | 5.188 / - |
| B: AO3401A, Q12 -20 mV | 2 | 1.63 / - | -0.00 / - | 4.900 / - | 5.188 / - |
| B: AO3401A, Q12 -20 mV | 3 | -0.29 / - | -0.31 / - | 4.900 / - | 4.935 / - |
| B: AO3401A, Q12 -20 mV | 4 | -0.43 / - | -0.43 / - | 5.100 / - | 5.087 / - |
| B: AO3401A, matched | 1 | 0.04 / - | 0.00 / - | 0.000 / - | 5.188 / - |
| B: AO3401A, matched | 2 | 0.00 / - | -0.00 / - | 4.900 / - | 5.188 / - |
| B: AO3401A, matched | 3 | -0.20 / - | -0.23 / - | 4.900 / - | 4.935 / - |
| B: AO3401A, matched | 4 | -0.40 / - | -0.41 / - | 5.100 / - | 5.087 / - |
| B2: LM66100 | 1 | 0.00 / - | 0.00 / - | 0.000 / - | 5.188 / - |
| B2: LM66100 | 2 | 578.53 / - | 578.53 / - | 4.900 / - | 5.071 / - |
| B2: LM66100 | 3 | 74.87 / - | 74.87 / - | 4.900 / - | 4.920 / - |
| B2: LM66100 | 4 | -20.71 / - | -20.71 / - | 5.100 / - | 5.091 / - |
| C: boost, high corner 5.22 V | 1 | 0.00 / - | 0.00 / - | -0.000 / - | 5.188 / - |
| C: boost, high corner 5.22 V | 2 | -0.00 / - | -0.00 / - | 4.900 / - | 5.207 / - |
| C: boost, high corner 5.22 V | 3 | -0.00 / - | -0.00 / - | 4.900 / - | 5.100 / - |
| C: boost, high corner 5.22 V | 4 | -0.00 / - | -0.00 / - | 5.100 / - | 5.164 / - |

Q11 base-emitter reverse voltage (rating 5 V, spec): B: AO3401A, Q12 -20 mV, case 1: 4.391 / - V; B: AO3401A, Q12 -20 mV, case 2: -0.493 / - V; B: AO3401A, Q12 -20 mV, case 3: -0.720 / - V; B: AO3401A, Q12 -20 mV, case 4: -0.729 / - V; B: AO3401A, matched, case 1: 4.414 / - V; B: AO3401A, matched, case 2: -0.469 / - V; B: AO3401A, matched, case 3: -0.711 / - V; B: AO3401A, matched, case 4: -0.727 / - V.

## Item 3: back-feed, standalone feed check (no regulator model)

5V_IN is a 4.90 V source behind 7.2 mOhm that can sink, or with the aircraft off 10 Ohm of rail load (est). Cases: 1 aircraft off, USB 5.25 V; 2 aircraft on, USB 5.25 V; 3 aircraft on, USB 5.00 V.

| Feed | Case | Into 5V_IN, highest mA | Into 5V_IN, settled mA | 5V_IN V |
|---|---|---|---|---|
| d34 | 1 | 0.04 / 0.04 | 0.00 / 0.00 | 0.000 / 0.000 |
| mbr | 1 | 0.03 / 0.03 | 0.00 / 0.00 | 0.000 / 0.000 |
| pfet | 1 | 0.04 / 0.05 | 0.00 / 0.00 | 0.000 / 0.000 |
| pfetm | 1 | 0.04 / 0.05 | 0.00 / 0.00 | 0.000 / 0.000 |
| lm | 1 | 0.00 / 0.00 | 0.00 / 0.00 | 0.000 / 0.000 |
| d34 | 2 | 0.01 / 0.01 | 0.00 / 0.00 | 4.896 / 4.896 |
| mbr | 2 | 0.00 / 0.00 | 0.00 / 0.00 | 4.896 / 4.896 |
| pfet | 2 | 15.06 / 15.15 | -0.00 / -0.00 | 4.896 / 4.896 |
| pfetm | 2 | 0.00 / 0.00 | -0.00 / -0.00 | 4.896 / 4.896 |
| lm | 2 | 580.61 / 580.66 | 580.61 / 580.61 | 4.901 / 4.901 |
| d34 | 3 | 0.00 / 0.00 | 0.00 / 0.00 | 4.896 / 4.896 |
| mbr | 3 | 0.00 / 0.00 | 0.00 / 0.00 | 4.896 / 4.896 |
| pfet | 3 | -0.31 / -0.31 | -0.31 / -0.31 | 4.896 / 4.896 |
| pfetm | 3 | -0.23 / -0.23 | -0.23 / -0.23 | 4.896 / 4.896 |
| lm | 3 | 76.93 / 76.95 | 76.93 / 76.93 | 4.897 / 4.897 |

## Item 3: power-up, 5V_IN 0 to 4.90 V in 1 ms, 1.6 W MaixCAM

| Feed | Highest drop during the ramp V | Settled drop V | MaixCAM settled V |
|---|---|---|---|
| d34 | 0.420 / 0.420 | 0.380 / 0.380 | 4.458 / 4.458 |
| pfet | 0.789 / 0.792 | 0.073 / 0.073 | 4.769 / 4.769 |
| lm | 0.842 / 0.842 | 0.040 / 0.040 | 4.802 / 4.802 |

## Item 4: UART ground bounce through the BAT- lead at 24 A

Matrix GND against carrier GND, and each receiver's worst level against its own ground, over 2.5 to 4 ms of the 24 A burst. XIAO thresholds 0.825 / 2.475 V (spec), STM32G473 0.99 / 2.31 V (spec, tested). Branch a is release d (1 kOhm, C5 not fitted), b 1 kOhm with 220 pF, c 1 kOhm with 330 pF, d 2.2 kOhm with 220 pF.

| Case | Matrix GND V: high (ng / lt) / low (ng / lt) | XIAO low worst a / b / c / d V | XIAO high worst a / b / c / d V | STM32 low worst V | STM32 high worst V | Time past a threshold, a / b / STM32 | J3 ground wire A rms / peak |
|---|---|---|---|---|---|---|---|
| 1. release d: clocks locked, J3 wires away from the lead | 0.803 / 0.725 / -0.624 / -0.555 | 0.583 / 0.586; 0.314 / 0.299; 0.302 / 0.288; 0.282 / 0.269 | 2.894 / 2.878; 3.052 / 3.065; 3.066 / 3.077; 3.086 / 3.094 | 0.406 / 0.388 | 2.714 / 2.742 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 2. clocks drifting, J3 wires away from the lead | 0.391 / 0.372 / -0.328 / -0.348 | 0.342 / 0.336; 0.255 / 0.242; 0.244 / 0.231; 0.226 / 0.213 | 3.064 / 3.008; 3.133 / 3.102; 3.145 / 3.115; 3.162 / 3.136 | 0.237 / 0.283 | 2.956 / 2.969 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 3. clocks locked, J3 wires laid along BAT+ (est k 0.6 / 0.4) | 0.801 / 0.725 / -0.621 / -0.556 | 0.789 / 0.797; 0.418 / 0.408; 0.402 / 0.393; 0.376 / 0.367 | 2.741 / 2.729; 2.962 / 2.981; 2.981 / 2.998; 3.008 / 3.020 | 0.560 / 0.526 | 2.506 / 2.542 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 4. clocks locked, J3 wires laid along BAT- (est k 0.4 / 0.6) | 0.802 / 0.726 / -0.622 / -0.555 | 0.376 / 0.376; 0.210 / 0.190; 0.202 / 0.183; 0.188 / 0.171 | 3.048 / 3.028; 3.142 / 3.149; 3.151 / 3.156; 3.165 / 3.167 | 0.252 / 0.250 | 2.921 / 2.943 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 5. clocks locked, braking 24 A | 0.624 / 0.557 / -0.803 / -0.724 | 0.406 / 0.422; 0.248 / 0.235; 0.234 / 0.223; 0.214 / 0.206 | 2.717 / 2.714; 2.986 / 3.001; 2.998 / 3.012; 3.018 / 3.031 | 0.586 / 0.558 | 2.894 / 2.911 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 6. clocks locked, J3 pin 1 wired to a Matrix ground pad | 0.703 / 0.640 / -0.537 / -0.485 | 0.512 / 0.520; 0.288 / 0.277; 0.276 / 0.266; 0.258 / 0.249 | 2.951 / 2.933; 3.066 / 3.068; 3.079 / 3.080; 3.098 / 3.097 | 0.349 / 0.339 | 2.785 / 2.805 | 0.0/0.0/0.0 % (ngspice) | 1.03 / 1.06 / 2.24 / 2.15 |
| 7. clocks locked, lead pair bonded tight (est k 0.7, loop 9 nH) | 0.585 / 0.487 / -0.552 / -0.508 | 0.391 / 0.370; 0.153 / 0.156; 0.145 / 0.140; 0.136 / 0.115 | 2.945 / 2.917; 3.094 / 3.069; 3.110 / 3.086; 3.133 / 3.110 | 0.359 / 0.356 | 2.911 / 2.962 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 8. clocks locked, 220 uF polymer across the Matrix BAT pads (item 2 candidate) | 0.477 / 0.410 / -0.475 / -0.450 | 0.310 / 0.302; 0.113 / 0.107; 0.103 / 0.097; 0.090 / 0.083 | 2.995 / 2.955; 3.196 / 3.161; 3.206 / 3.170; 3.218 / 3.183 | 0.309 / 0.322 | 2.986 / 3.019 | 0.0/0.0/0.0 % (ngspice) | not wired |
| 9. clocks locked, braking 24 A, J3 wires laid along BAT+ | 0.621 / 0.556 / -0.802 / -0.725 | 0.559 / 0.570; 0.338 / 0.319; 0.319 / 0.302; 0.292 / 0.280 | 2.511 / 2.504; 2.882 / 2.892; 2.898 / 2.907; 2.924 / 2.933 | 0.794 / 0.757 | 2.740 / 2.776 | 0.0/0.0/0.0 % (ngspice) | not wired |

Edges of a 115200 baud bit at the XIAO pin (no motors):

| Branch | Fall delay to 0.825 V ns | Rise delay to 2.475 V ns | 90 to 10 % fall ns | Low width seen ns (8680 sent) |
|---|---|---|---|---|
| a | 12.8 / 12.8 | 12.8 / 12.8 | 28 | 8681 |
| b | 352.8 / 352.8 | 352.8 / 352.8 | 569 | 8681 |
| c | 510.6 / 510.6 | 510.6 / 510.6 | 808 | 8681 |
| d | 738.8 / 738.8 | 738.8 / 738.8 | 1157 | 8681 |

## Agreement between the two programs

| Group | Largest difference on any value above |
|---|---|
| c8 | 0.00 % |
| bf | 0.00 % |
| bfs | 0.55 % |
| pu | 0.40 % |
| uart | 16.71 % |
| edge | 0.17 % |
