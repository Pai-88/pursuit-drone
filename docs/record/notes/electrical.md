# Electrical margins, PURSUIT-1

Calculation (ngspice 46, batch mode); nothing is built or measured. Tags: (sim) netlist result, (spec) published value with its source key, (est) assumed here. Section n: `sim/electrical/qn_*.cir` (models written out; `run_all.sh` runs all), chart `docs/record/fig/sim_el_*`.

## 1. Status-light supply and DATA threshold

```
Vpad pad 0 5.00 ; D1 pad vdd D1N4001 ; Istrip vdd 0 30m   ; D(Is=10.4p N=1.30 Rs=45m)
Vio vio 0 3.3 ; Rout vio gp 33 ; R1 gp din 330 ; R2 din 0 100k
```

Inputs (spec): VDD 3.7 to 5.3 V, VIH 0.7 VDD given for VDD 4.5 to 5.5 V [W]; output high at least 0.8 x VDD into a high-impedance load, 2.64 V [E]; 3.3 V rail from an SGM6029 [X], -2 to +2 % [G]; 1N4001 fitted to [D] Fig. 2, checked against [T] 1N4007. (est): pad 4.75 to 5.20 V as asked, junction 0 to 50 C, 10 LEDs at 5 to 60 mA (0.36 A full white), pad output 33 Ohm.

| Pad, junction, strip current | VDD (sim) | VIH = 0.7 VDD judged against | Margin |
|--------------------------|---------------|----------------------------------|-----------------|
| 4.75 V, 0 C, 60 mA | 3.96 V | supply minimum 3.70 V (spec) [W] | +0.26 V |
| 4.75 V, 0 C, 0.36 A | 3.89 V | supply minimum 3.70 V | +0.19 V |
| 5.00 V, 25 C, 30 mA | 4.27 V | DATA high 3.288 V (sim) | +0.30 V |
| 5.20 V, 50 C, 5 mA | 4.60 V | DATA high 3.288 V (sim) | +0.07 V |
| same, 3.3 V rail at -2 % | 4.60 V | DATA high 3.222 V (sim) | +0.005 V |
| whole range | 3.89 to 4.60 V | guaranteed output high 2.64 V [E] | -0.08 to -0.63 V |

VIH is 2.99 V nominally and 2.72 to 3.22 V over the range. At the rail the output clears it by 0.30 V nominally and by about 0 V at the upper corner; on datasheet limits it is not met anywhere. Hand: VF = 1.30 x 25.69 mV x ln(30 mA / 10.4 pA) + 1.4 mV = 0.729 V, VDD 4.271 V (sim 4.271); DATA high 3.3 x 100 / 100.363 = 3.288 V (sim 3.288). Bench: pad, strip VDD and XIAO 3V3 on the meter (strip off, dim, brightest), DATA on the scope at LED 1; pass: VDD 3.7 V or more, DATA high 0.1 V above 0.7 x VDD.

## 2. DATA edge against the bit timing

```
Bdrv src 0 V = 3.3 * V(bit) ; Rout src gp 33 ; R1 gp a 330 ; R2 din 0 100k ; Cin din 0 15p
Cw1 a 0 2.5p ; Rw a b 21.3m ; Lw b din 80n ; Cw2 din 0 2.5p        ; 100 mm of 28 AWG
```

Inputs (spec) [W]: input capacity 15 pF maximum; T0H 220 to 380 ns, T1H 580 ns to 1 us, T0L 580 ns to 1 us, T1L 220 to 420 ns, reset over 280 us. Firmware sends 300, 800, 850, 325 ns. 28 AWG 212.9 mOhm/m [A]. (est): wire 0.8 uH/m, 50 pF/m; pad edge 2 ns.

| Thresholds at | 10 to 90 % rise, fall (sim) | Skew (sim) | T0H, T1L at the LED | Margin to 220, 420 ns |
|-------------------------|---------------------------|-----------|--------------------|----------------------|
| VDD 4.27 V | 15.4, 15.4 ns | 10.3 ns | 290, 335 ns | 70, 85 ns |
| VDD 4.60 V, rail at -2 % | 15.4, 15.4 ns | 39.5 ns | 260, 365 ns | 40, 55 ns |

Skew = delay to VIH (rising) less delay to VIL (falling); the 80 ns that takes T0H to 220 ns needs 147 pF beyond the wire (VDD 4.27 V), 70 pF (4.60 V) or 35 pF (4.60 V, rail at -2 %) (sim). Hand: 2.2 x 363 Ohm x 20 pF = 16.0 ns (sim 15.4: L/R = 0.2 ns comes off the 7.26 ns time constant); skew 7.04 ns x [ln(3.288 / 0.298) - ln(3.288 / 1.281)] = 10.3 ns (sim 10.3). Bench: scope at LED 1 DIN (10x probe, about 10 pF): high level, T0H and T1L at 0.7 and 0.3 x measured VDD.

## 3. XIAO supply

```
Vpad pad 0 4.75 ; Rw pad a 42.6m ; Dx a pin D1N5817 ; Gload vin 0 ictl 0 1   ; 0.10 to 0.35 A
C10 pin 0 1u ; D2 pin vin DLMBR4010 ; Cin vin 0 6.9u                         ; inside the XIAO
```

Inputs (spec): [X] sheet 4: 5V pin, D2 LMBR4010BST5G, VIN, U3 SGM6029CYG/TR, a buck with 100 % duty-cycle mode, VIN 1.95 to 5.5 V, high-side switch 310 mOhm maximum [G]. Minimum VIN for 3.3 V out = 3.3 V + I x (0.310 + 0.050 Ohm (est, L4)) = 3.43 V at 350 mA. Maximum VF: 1N5817 0.32 V at 0.1 A, 0.45 V at 1 A [O]; B5819W 0.60 V at 1 A [M]; D2 0.39 V at 0.1 A, 0.50 V at 0.5 A [L]. Transmit peak 340 mA [E]. Parts list: 1N5817; build documents: B5819W.

| Pad 4.75 V, 350 mA, 0 C | 5V pin (sim) | VIN (sim) | Margin over 3.43 V | Pad at zero margin (sim) |
|--------------------------|-------------|----------|-------------------|-------------------------|
| 1N5817, library model [T] | 4.35 V | 3.86 V | +0.43 V | 4.32 V |
| 1N5817 at maximum VF | 4.32 V | 3.83 V | +0.41 V | 4.34 V |
| B5819W at maximum VF | 4.21 V | 3.72 V | +0.29 V | 4.46 V |

Burst 100 to 350 mA: VIN 3.86 to 3.72 V (B5819W), no undershoot; 3.61 V with 0.3 Ohm at the pad (est). 5 V rail total, v1: XIAO 0.35 A peak (est), 3901-L0X 0.04 A (spec) [F], strip 0.06 A, camera 0.15 A (est) = 0.60 A, 20 % of the 3 A BEC maximum (spec, listing) [B]; 0.90 A at full white. Hand: 4.75 - 0.015 (wire) - 0.504 (26.3 mV x ln(0.35 A / 6.4 nA) + 35 mV) - 0.463 (D2) = 3.768 V at 25 C (sim 3.767). Bench: 5V and 3V3 pins on the scope, Wi-Fi streaming, pad loaded as in gate V2-P; pass: 5V pin 3.9 V or more, 3V3 3.23 to 3.37 V.

## 4. UART links

```
Vdrv src 0 PWL(one bit) ; Rdrv src t1 33 ; Rs t1 w1 1k ; Crx rx 0 7p     ; wire as in section 2
Vtx k0 0 3.3 ; Rdk k0 k1 33 ; Rsk k1 k2 1k ; Dk k2 k3 DCLAMP ; Rlk k3 0 10  ; receiver unpowered
```

Inputs (spec): ESP32-S3 pin 2 pF [E]; STM32G4 injected-current limit 5 mA [S]. (est): stray 5 pF, driver 33 Ohm, clamp diode Is 1e-14 A with 10 Ohm, rail load 10 Ohm to 100 kOhm, edge criterion 10 % of a bit. STM32G473 pin capacitance not retrieved: swept 2 to 500 pF.

| Result (sim) | Value | Limit | Margin |
|-----------------------------------|----------------|------------------------|-------------|
| Edge, 7 pF at the pin, 5 pF of wire | 27 ns | 217 ns at 460800 baud | factor 8 |
| Pin capacitance for a 217 ns edge | 91 pF | 7 pF (est) | factor 13 |
| Current into an unpowered board | 2.5 mA at most | 5 mA | factor 2 |
| The same with no resistor | 48 mA | 5 mA | exceeded |

Edge is 10 to 90 %; at 115200 baud the limit is 868 ns (factor 32; 377 pF). An unpowered rail loaded by 1 kOhm is lifted to 1.29 V (sim). Hand: 2.2 x 1033 Ohm x 12 pF = 27.3 ns (sim 27.2); (3.3 - 0.68) V / 1053 Ohm = 2.49 mA (sim 2.49). Bench: scope each RX pin at both rates; with one board powered, voltage across each 1 kOhm (pass under 2.7 V) and the other board's 3.3 V rail (pass under 1 V).

## 5. Battery path

```
Voc oc 0 3.70 ; R0 oc c1 8m ; R1 c1 cell 9m ; C1 c1 cell 22.2 ; Bload board 0 I = 7 (+17 for 0.5 s)
Rtab cell t1 1.371m ; Rlead t1 x1 3.331m ; Rxt x1 x2 2.400m ; Rpig x2 board 2.933m
```

Inputs (spec): cell DC 17 mOhm (50 % SOC), AC 8 mOhm (30 % SOC), method not stated [P]; nickel 0.096 uOhm m [N]; 20 AWG 33.31, 18 AWG 20.95 mOhm/m [A]; XT30 contact 1.2 mOhm or less (XT30U, reseller manual), 0.65 mOhm (XT30UPB, distributor) [K], 1.2 used. Tabs 2 x 0.15 x 7 mm, 15 mm long, 0.686 mOhm each (8 x 0.2 mm: 0.900); leads 2 x 50 mm; pigtail 2 x 70 mm. (est): AC part at once, the rest with a 0.2 s time constant; welds, joints, cell age and temperature left out.

| Open circuit | Board at 7, 8.4, 24 A (sim) | Loss, W (sim) | Cell | Tabs | Leads | XT30 | Pigtail | Total |
|---------------|--------------------------------|---------------|-------|-------|-------|-------|---------|-------|
| 4.1 V | 3.911, 3.873, 3.451 V | at 7 A | 0.83 | 0.07 | 0.16 | 0.12 | 0.14 | 1.32 |
| 3.7 V | 3.511, 3.473, 3.051 V | at 8.4 A | 1.20 | 0.10 | 0.24 | 0.17 | 0.21 | 1.91 |
| 3.4 V | 3.211, 3.173, 2.751 V | at 24 A | 9.79 | 0.79 | 1.92 | 1.38 | 1.69 | 15.57 |

A 7 A hover reads 3.30 V at 3.489 V open circuit and 3.15 V at 3.339 V (sim); 24 A reads under 3.30 V below 3.949 V and under 3.15 V below 3.799 V. Step 7 to 24 A at 3.7 V: 3.511 V, 3.203 V at once, 3.064 V after 0.5 s; under 3.15 V from 88 ms (the thresholds act after 2 s). 24 A exceeds the XT30U 20 A rating (spec) [K]. Hand: 17 + 1.371 + 3.331 + 2.400 + 2.933 = 27.035 mOhm; 3.7 - 7 x 0.027035 = 3.511 V; 3.30 + 0.189 = 3.489 V; 24 x 24 x 0.017 = 9.79 W. Bench: tethered hover: voltage at the cell tabs, across each XT30 pole (documents: under 30 mV) and at the board pads, with the current; drop / current against 27 mOhm.

Sources. [W] https://cdn.shopify.com/s/files/1/2386/9605/files/WS2812-2020_V1.0_EN.pdf. [E] https://documentation.espressif.com/esp32-s3_datasheet_en.pdf. [X] https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/202003751_XIAO%20ESP32S3_v1.4_SCH_260226.pdf.pdf. [G] https://www.sg-micro.com/rect/assets/3323f5dc-718f-4b81-b820-398ddb702989/SGM6029.pdf. [L] https://static.chipdip.ru/lib/572/DOC042572745.pdf. [O] https://www.onsemi.com/pdf/datasheet/1n5817-d.pdf. [M] https://www.mccsemi.com/pdf/Products/B5817W-B5819W(SOD-123).pdf. [D] https://www.electrokit.com/upload/product/40310/40310003/ds28002.pdf. [T] LTspice `standard.dio` (Analog Devices). [P] https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf. [N] https://www.specialmetals.com/documents/technical-bulletins/nickel-200.pdf. [A] https://en.wikipedia.org/wiki/American_wire_gauge. [K] https://www.rotorama.com/assets/docs/b44c1efac18d74bc06d6cbcc02bbcd47/45426-1/manual-xt30u-en.pdf, https://www.lcsc.com/product-detail/C108769.html. [B] https://betafpv.com/products/matrix-1s-5in1-ii-brushless-flight-controller. [F] https://www.mateksys.com/?p=6403. [S] https://community.st.com/t5/stm32-mcus-products/questions-about-current-injection-on-stm32g431cbt3-pins/m-p/60491.

## Addendum, 2026-11-21 (after the electrical review)

The cell lead is now 18 AWG with the XT30 at the cell's positive end: positive lead 30 mm or less, negative lead about
110 mm from the far end, outside the canopy along the plate (the mechanical review found no room for it under the
canopy). Lead resistance becomes 0.63 + 2.30 = 2.93 mOhm (calc, 20.95 mOhm/m) in place of the 3.33 mOhm used in
section 5, so the path is 26.6 mOhm and every board voltage in section 5 is about 3 mV per 7 A conservative. A 30 A fast fuse in the positive lead, if
fitted, adds about 2 mOhm (est). The flow sensor's TX line now has a 1 kOhm in series at the XIAO (R7): with a 2 pF pin
and 5 pF of wire the edge is 15 ns, against 8.7 us per bit at 115200 baud (calc).

## Onboard build, 2026-11-22: circuits 6 to 9

Calculation in ngspice 46 and LTspice 26.0.2 on the same circuit files; nothing is built or measured. Tags: (spec)
published value, (calc) arithmetic here, (sim) netlist result, (est) assumed here. Circuits: `sim/electrical/net/*.inc`
(shared, unchanged, by both programs); decks `sim/electrical/q6_battery_fuse.cir` to `q9_i2c_bus.cir` (ngspice) and
`sim/electrical/ltspice/q6_*.net` to `q9_*.net` (LTspice); `sim/electrical/run_onboard.sh` runs both and draws the
charts `docs/record/fig/lt_q6` to `lt_q9` in MATLAB from both programs' raw files (lines LTspice, circles ngspice).
Agreement between the programs and the LTspice schematics: `ltspice.md`. The build as ordered: one Molicel P30B, a 30 A
low-profile blade fuse soldered in at the cell-side XT30, 470 uF 10 V low-ESR across the flight board's battery pads,
BetaFPV Matrix 1S 4IN1 (its 5 V regulator), and on that 5 V the XIAO ESP32-S3 through a 1N5817, the MATEK 3901-L0X,
the MaixCAM Lite through a second 1N5817, and the VL53L5CX on the XIAO's 3.3 V and I2C (D5 SCL, D10 SDA, 400 kHz).

### 6. Battery path with the 30 A fuse

```
Voc oc 0 ; R0 oc c1n 8m ; R1 c1n cell 9m ; C1 c1n cell 22.2 ; Rtab 1.371m ; Rfuse 2.5m ; Vilead (ammeter)
Lld 115n ; Rld 2.933m ; Rxt 2.4m ; Lxt 5n ; Rpg 2.933m ; Lpg 40n ; pads: board 3m 1n 20u ; 470u 0.094 18n
Bhov pad 0 : 32.2 W through a 0.1 s low-pass of the pad voltage ; 24 A burst 0.1 to 0.6 s ; short Rsh at 1 ms
```

Inputs: cell 8 mOhm at once, 17 mOhm DC (spec) [P], slow part 0.2 s (est); fuse 2.5 mOhm (est; a standard-height
Littelfuse MINI 30 A, 0297030, lists 1.85 mOhm cold, 2.9 mOhm hot and 87 mV at 30 A (spec), and a melting I2t of
1130 A2s (spec, distributor table); the low-profile part's own figures were not read); 18 AWG lead 2.933 mOhm (calc,
30 + 110 mm); XT30 pair 2.4 mOhm (spec) [K]; pigtail 2.933 mOhm (calc); loop 160 nH: 115 nH cell and leads (est), 5 nH
XT30 (est), 40 nH pigtail (calc); hover 32.2 W on the 4IN1 board at 127.8 g (sim, FRONTIER section 4); burst 24 A, the
70 % output limit (est).

| Result | With the fuse | Without | |
|---|---|---|---|
| Path, cell to pads | 29.137 mOhm (calc) | 26.637 mOhm (calc) | |
| Open circuit at which the hover reads 3.30 V (throttle cap) | 3.5843 V (sim) | 3.5599 V (sim) | +24 mV |
| Open circuit at which the hover reads 3.15 V (landing) | 3.4478 V (sim) | 3.4223 V (sim) | +26 mV |
| Hover current at the 3.30 V point | 9.758 A (sim) | | |
| 24 A burst from the 3.30 V point: pads at 2 ms, at 0.5 s | 3.012, 2.896 V (sim) | 3.072, 2.956 V (sim) | -60 mV |
| 24 A at 3.5843 V open circuit: pads; fuse loss; path loss | 2.885 V; 1.44 W; 16.78 W (sim) | | |

Loss at the 3.30 V hover point (sim): cell 1.619 W, tabs 0.131, fuse 0.238, leads 0.279, XT30 0.229, pigtail 0.279,
total 2.774 W. Hand: 9.758 A x 29.137 mOhm = 0.2843 V; 3.30 + 0.2843 = 3.5843 V (sim 3.5843); 9.758^2 x 2.5 mOhm =
0.238 W (sim 0.238).

| Short at the pads, board drawing nothing | Current 0.1 ms after | 1130 A2s reached after |
|---|---|---|
| 1 mOhm, 4.1 V open circuit | 193.7 A (sim) | 32 ms (sim) |
| 20 mOhm, 4.1 V | 100.9 A (sim) | 121 ms (sim) |
| 1 mOhm, 3.4 V | 160.6 A (sim) | 48 ms (sim) |
| 20 mOhm, 3.4 V | 83.6 A (sim) | 183 ms (sim) |

Findings. The fuse costs 24 to 26 mV of open-circuit voltage at both thresholds and 60 mV at the pads in a 24 A burst
(sim): the hover reaches the 3.30 V throttle cap 24 mV of cell voltage earlier. In a hard short it reaches its melting
I2t in 32 to 183 ms (sim); the 18 AWG lead needs about 56,000 A2s to melt and about 17,900 A2s to reach 200 C at its
insulation (calc, Onderdonk, from 25 C), so the fuse acts long before the wire is at risk. Through a 24 A burst the
pads sit under the 3.15 V landing level (sim); the thresholds act after 2 s (section 5), so a 0.5 s burst does not
trip them. Chart: `lt_q6`.

### 7. 470 uF bulk capacitor against the lead inductance

```
battery path as in 6 (fuse fitted), at the 3.30 V hover point (3.5843 V open circuit)
Besc pad 0 : four motors, each its average current / (4 x duty) while its PWM is on ; 96 kHz, 30 ns edges
5 V rail and its loads as in 8 (net/rail_5v.inc) ; Iac pad 0 AC 1 for the impedance
```

Inputs: loop 160 nH (est, as in 6); the board's own ceramic capacitance 20 uF (est; the review's range 10 to 100 uF),
3 mOhm, 1 nH (est); 470 uF Rubycon ZLH 6.3 x 11 mm: impedance 0.094 Ohm maximum at 20 C and 0.35 Ohm at -10 C, 100 kHz,
rated ripple 0.54 A rms at 100 kHz (spec), about 0.05 Ohm typical (est), 18 nH with its leads (est); ESC PWM 96 kHz
(spec for the 5IN1 II, est the same for the 4IN1), hover duty 0.45 and 8.44 A to the ESC (est, calc), burst duty 0.70
and 24 A (est); phasing: the four clocks in phase, a quarter period apart, or drifting by +0.7, -0.7 and +1.3 % (est).

Impedance at the pads, 160 nH, board 20 uF (sim): with no 470 uF a resonance of 0.349 Ohm at 88 kHz, 0.295 Ohm at
the 96 kHz PWM; with the 470 uF at 0.094 Ohm, 0.076 Ohm (0.076 at 96 kHz); at 0.35 Ohm (cold), 0.176 Ohm; at 0.05 Ohm,
no peak (0.045 Ohm at 96 kHz). The pigtail and XT30 alone (45 nH, no 470 uF) peak at 0.104 Ohm at 164 kHz.

| Throttle step, 12 ms (ngspice; LTspice in `ltspice.md`) | Pads peak to peak, hover / burst | Pads lowest | 470 uF rms, hover / burst |
|---|---|---|---|
| 1 no 470 uF, clocks in phase | 6.41 / 10.34 V (sim) | -1.78 V (sim) | (none fitted) |
| 2 470 uF, in phase | 1.67 / 2.75 V | 1.88 V | 6.59 / 10.08 A |
| 3 470 uF, a quarter period apart | 0.19 / 0.34 V | 2.82 V | 0.25 / 0.45 A |
| 4 470 uF at 0.35 Ohm (cold), in phase | 3.61 / 5.87 V | 0.35 V | 3.80 / 5.86 A |
| 5 no 470 uF, a quarter period apart | 0.19 / 0.35 V | 2.81 V | |
| 6, 7 no / 470 uF, 48 kHz in phase | 2.45 / 7.40; 1.60 / 3.00 V | -1.29; 1.57 V | 4.66 / 8.63 A |
| 8, 9 no / 470 uF, 24 kHz in phase | 2.86 / 4.80; 1.59 / 2.86 V | 0.39; 1.71 V | 3.48 / 6.15 A |
| 10 470 uF, clocks drifting (step at 8 ms) | 1.57 / 2.30 V | 1.95 V | 3.39 / 5.01 A |
| 11, 12 470 uF, board 47 / 100 uF, in phase | 1.07 / 1.65; 0.66 / 0.89 V | 2.40; 2.49 V | 3.79 / 5.65; 1.61 / 2.48 A |
| 13 470 uF, board 100 uF, drifting | 0.52 / 0.94 V | 2.53 V | 0.80 / 1.24 A |
| 14 no 470 uF, drifting | 5.85 / 8.25 V | -1.34 V | |

The 5 V pad stays between 4.907 and 4.999 V at its lowest in every case (sim; the regulator model of 8, which has no
restart after a cut-off). The peaks of the 30 ns switching spikes (peak to peak, lowest and highest) depend on where
the time steps fall and differ between the programs by up to 1.0 V in one case (`ltspice.md`); the rms currents and
the 5 V rail agree within 0.016 A and 0.5 mV.

Findings. Without the 470 uF the 160 nH loop and the board's capacitance resonate just under the PWM frequency and
the pads swing below 0 V (sim); the capacitor is needed. With it, whenever the motors' PWM edges line up (in phase,
or drifting through alignment) the pads still swing about 1.6 V peak to peak in hover and 2.3 to 3.0 V in the burst,
and dip to 1.6 to 2.5 V, at or under the regulator's 2.5 V cut-off (est) for the length of a spike (sim). The 470 uF then carries 3.4 to 10.1 A rms (sim)
against its 0.54 A rms rating (spec): 6 to 19 times over, in every case with the 20 uF board estimate except
staggered clocks; with 100 uF of board capacitance it is 1.6 to 2.5 A (in phase) and 0.8 to 1.2 A (drifting), still
over. Its ripple rating, not its capacitance, is the limit. The ESC's real phasing and the board's real capacitance
decide the number; neither is published (open). Chart: `lt_q7`.

### 8. The 5 V rail at a 3.30 V cell

```
Vpad 3.30 ; Bbin pad 0 / Bbout 0 v5 : averaged current-mode boost, efficiency 0.88, PI loop on V(v5), 4 A limit, cut-off 2.5 V
v5: 22 uF + 5 mOhm ; flight controller 0.15 A ; 100 mm 28 AWG (42.6 mOhm) to: flow sensor 0.04 A ;
XIAO: 1N5817 (library or maximum VF) + LMBR4010 (maximum VF) + 6.9 uF, 3.3 V load ; MaixCAM: 1N5817 + 10 uF, 1.2 to 2.0 W
```

Inputs: regulator set point 4.75, 5.00, 5.25 V, efficiency 0.88, current limit 4 A, cut-off 2.5 V, output 22 uF,
loop crossover 10, 20 and 40 kHz (all est: BetaFPV publishes none of them); flow sensor 0.04 A (spec) [F]; XIAO 3.3 V
load in flight 0.195 A typical (ESP32-S3 with Wi-Fi off 0.10 A (est) plus the VL53L5CX's 0.095 A active ranging
(spec, DS13754 Rev 2 Table 12, AVDD 45 mA + IOVDD 50 mA typical)) and 0.25 A high (its 0.15 A peak, spec: maximum
average 0.13 A plus 10 mA per rail); on the ground with Wi-Fi 0.49 A (0.34 A transmit peak (spec) [E] plus 0.15 A);
MaixCAM Lite 1.6 W in flight and 2.0 W high (est; Sipeed publishes no figure); diodes as in 3; junction 0, 25, 50 C.
Criteria: MaixCAM input 4.40 V or more (est: the lowest VBUS a USB 2.0 device is expected to accept; Sipeed publishes
no input range); XIAO VIN 3.3 V + I x 0.36 Ohm (calc, section 3): 3.37, 3.39, 3.48 V at 0.195, 0.25, 0.49 A; flow sensor
4.5 V (spec); VL53L5CX supply 3.0 V (spec).

| 54 corners at a 3.30 V pad | Least MaixCAM margin | Corners under 4.40 V | Least XIAO VIN margin |
|---|---|---|---|
| Set point 4.75 V | -0.097 V (sim: 4.303 V; diodes at maximum, 0 C, 2.0 W) | 17 of 18 | +0.300 V (sim) |
| Set point 5.00 V | +0.157 V (sim) | 0 of 18 | +0.550 V (sim) |
| Set point 5.25 V | +0.411 V (sim) | 0 of 18 | +0.800 V (sim) |

Regulator input at a 3.30 V pad: 1.257 A (sim, 5.00 V, typical loads); 1.455 A at 2.85 V (sim). VL53L5CX supply
3.296 V (sim). Transients at 0 C with both diodes at their maximum, a 2 ms Wi-Fi burst on the XIAO (0.25 to 0.49 A) and
a MaixCAM step from 1.2 to 2.0 W (sim):

| Set point, loop crossover | 5 V pad range | MaixCAM lowest | XIAO VIN lowest (needs 3.48 V) | Flow lowest |
|---|---|---|---|---|
| 4.75 V, 10 kHz | 4.660 to 4.840 V | 4.230 V | 3.687 V | 4.659 V |
| 5.00 V, 20 kHz | 4.955 to 5.045 V | 4.522 V | 3.982 V | 4.953 V |
| 5.00 V, 40 kHz | | 4.540 V | | |

Findings. The XIAO and the range module keep their margins in every corner and transient (sim). The MaixCAM's
margin rests on the regulator's set point, which is not published: at 5.00 V it keeps 0.16 V over the 4.40 V
criterion in the worst corner (sim); at 4.75 V it falls under it in 17 of 18 corners and to 4.23 V in a load step
(sim). The criterion itself is an estimate. Chart: `lt_q8`.

### 9. I2C at 400 kHz, XIAO to the VL53L5CX

```
XIAO pins: driver (saturating, strength 0 to 3) + 2 pF + optional pull-ups ; 100 mm 28 AWG pair: 21.3 mOhm, 80 nH,
5 pF per wire, k = 0.5, 2 pF between ; module: 7 / 13 pF + pull-ups to 3.3 V ; rear module optional (150 mm)
```

Inputs: VL53L5CX SCL rise 120 ns maximum, VIH 1.13 V, VIL 0.3 x IOVDD = 0.99 V at 3.3 V (the decks' high-time
measurement ends at the 1.8 V-supply figure, 0.54 V, which is stricter), -0.5 V absolute minimum on SCL and SDA (spec,
DS13754 Rev 2, Tables 16 and 9);
I2C fast mode and the VL53L1X 300 ns (spec); XIAO VIH 0.75 x 3.3 = 2.475 V (spec) [E]; ESP32-S3 drive strength 3:
28 mA at 0.495 V, 17.7 Ohm (spec) [E]; strengths 0 to 2: 141, 71, 35 Ohm (est, halving); internal pull-up 45 kOhm
(spec); lead 21.3 mOhm (calc), 80 nH, 5 pF (est); module capacitance 4 and 10 pF plus 3 pF (est); the module's own
pull-ups unknown (10 kOhm, est, in case 1).

| Pull-ups | SCL rise 30 to 70 % (sim) | Against 120 ns |
|---|---|---|
| 10 kOhm on the module | 135 ns | 15 ns over |
| 4.7 kOhm on the module | 64 ns | |
| 2.2 kOhm on the module | 30 ns | |
| the XIAO's 45 kOhm only | 583 ns | over 300 ns too |
| 10 kOhm + 2.2 kOhm at the XIAO | 24 ns | |
| 10 kOhm + a rear module's 10 kOhm | 129 ns | 9 ns over |
| the same + 2.2 kOhm at the XIAO | 39 ns | |

SCL stays above VIH for 0.91 to 1.19 us of each period (sim; 0.6 us required, spec); acknowledge low 0.008 to 0.205 V
(sim); SDA dips to 2.43 to 2.74 V at the module when SCL falls (sim). Falling edge at the module, 2.2 kOhm: drive
strength 2 (the default) undershoots to -0.78 to -0.89 V over the pull-up cases (sim), past the -0.5 V absolute
minimum; strength 0 none (0.18 V), strength 1 -0.05 V, strength 3 -1.48 V, strength 2 with a 5 ns turn-on -0.39 V
(sim).

Findings. With 10 kOhm on the module the edge is 15 ns too slow for the VL53L5CX (sim); 4.7 kOhm or less on the module,
or 2.2 kOhm at the XIAO, meets it. The default drive strength drives the module's pin past its -0.5 V absolute minimum
through the lead's inductance (sim); strength 0 or 1 on D5 and D10 avoids it (a firmware setting, for the firmware
team). The change to 4x4 at 30 Hz (DECISIONS section 4) moves nothing here: no case assumed a frame rate or a zone
count, and the VL53L5CX's current used in 7 and 8 is its active-ranging figure, which the data sheet gives as the same
for 4x4 and 8x8 (spec, DS13754 Rev 2 Table 12). The owner declined the rear VL53L1X on 22 Nov: cases 6 and 7 do not
apply to the order. Chart: `lt_q9`.

### Addendum, 22 Nov 2026: the fixes for circuits 7, 8 and 9

Proposal and evidence: `docs/review/POWER_FIXES_2026-11-22.md`. `lbk` is now set by each deck, not in
`net/battery_path.inc`; cases 1 to 14 of circuit 7 and every earlier case of circuits 6 and 9 are unchanged.

- Circuit 7, cases 15 to 21: four SP-Cap polymer capacitors in place of the 470 uF (880 uF, 3.75 mOhm, 10.25 nH; calc from
  the data sheet, ESL and leads est). Each part carries 1.33 A rms in a hover with drifting clocks and 2.65 A in phase,
  against 3.57 A from 45 to 85 C (spec); 4.2 to 4.3 A in an in-phase burst, over that rating for the 0.5 s (sim). Pad ripple
  after a 1 us average falls from 1.65 / 2.71 V to 0.47 / 0.76 V, hover / burst, in phase (sim). Not adopted: awaits the owner.
- Circuit 8: the MaixCAM's 4.40 V criterion (est) holds in the worst transient from a set point of 4.915 V (calc, between
  the 4.75 and 5.00 V cases). The bench pass line is 4.95 V at 1.26 A drawn from 3.30 V.
- Circuit 9, rev C cases 1 to 16: 2 kOhm or 2.2 kOhm at the XIAO, drive strength 0 or 1, the module's pull-ups none to
  2.2 kOhm. Fitted: 2 kOhm, strength 0: SCL rise 14.2 to 27.0 ns, lowest at the module +0.20 to +0.37 V, low level 0.22 to
  0.40 V (sim). Strength 1 reaches -0.07 V. The -0.5 V limit is reached near 45 Ohm of driver resistance (sim).

### Earlier findings that change

1. Section 5: the 7 A hover (est) becomes 9.758 A at the 3.30 V point (sim, the 32.2 W hover of FRONTIER section 4),
   and the path becomes 29.1 mOhm with the fuse (calc) in place of 26.6 mOhm (addendum). The open-circuit voltages at
   which the hover reads 3.30 and 3.15 V move from 3.489 and 3.339 V to 3.584 and 3.448 V (sim). The 7 to 24 A step is
   replaced by the 24 A burst from the 3.30 V point (circuit 6).
2. Addendum: the fuse "about 2 mOhm (est)" is now 2.5 mOhm (est), with the standard-height MINI's 1.85 mOhm cold and
   2.9 mOhm hot (spec) as the bracket.
3. Section 3: the XIAO is fed from the 4IN1's 5 V regulator, not a 4.75 V pad, with Wi-Fi off in flight: its 3.3 V load
   is 0.195 to 0.25 A in flight and 0.49 A on the ground (spec, est). The worst VIN is 3.687 V in a transient at a
   4.75 V set point (sim), 0.21 V over its need; section 3's margins stand.
4. Section 3's 5 V total (0.60 A: XIAO, flow sensor, strip, camera) is replaced by circuit 8: 1.26 A from the cell
   at the 3.30 V point for the flight controller, flow sensor, XIAO and MaixCAM (sim).
5. Sections 1 and 2 (status light) do not apply to the order: the owner declined the light on 22 Nov.
6. New, with no earlier counterpart: the 470 uF's ripple current (circuit 7), the MaixCAM's dependence on the
   regulator's set point (circuit 8), and the I2C pull-ups and drive strength (circuit 9).

### Open

- The flight board's own input capacitance and the ESC's PWM phasing (circuit 7): not published.
- The 4IN1's 5 V regulator: part, set point and tolerance, loop, current limit, cut-off (circuit 8): not published.
- The MaixCAM Lite's input range and power: not published (the 4.40 V criterion is an estimate).
- The low-profile fuse's own resistance and I2t: not read (the standard-height MINI's figures are used).
- The VL53L5CX module's pull-ups (AliExpress listing): unknown.
- The ESP32-S3's drive strengths 0 to 2: estimated from strength 3.
- The 115 nH of the cell and its leads: an estimate (90 to 125 nH, review B11).

Sources (circuits 6 to 9), besides the keys above. VL53L5CX: ST DS13754 Rev 2, August 2021 (current consumption
Table 12, absolute maximum ratings Table 9, I2C levels Table 16, timing tR 120 ns). 470 uF: Rubycon ZLH series data
sheet (6.3 x 11 mm, 10 V: impedance at 100 kHz, 20 C and -10 C, rated ripple current). Fuse: Littelfuse MINI 30 A,
0297030 (cold resistance, voltage drop, melting I2t; distributor table). Hover power and mass: FRONTIER_2026-11-21
section 4. Loop inductance range and board capacitance range: electronics review 2026-11-21, B11.
