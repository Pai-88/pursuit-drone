# Power fixes, 22 November 2026

Three findings from the circuit simulations (`docs/record/notes/electrical.md`, circuits 7, 8 and 9). Nothing here is
built or measured. Tags: (spec) published value, (calc) arithmetic from stated inputs, (sim) ngspice 46 and LTspice
26.0.2 on the decks named, (est) assumed.

| Finding | State | Needs the owner |
|---|---|---|
| 1. Bulk capacitor ripple (circuit 7) | Proposal below. Order and `BOM.csv` not changed | Approve the part and the extra shop |
| 2. I2C edges (circuit 9) | Done: firmware, wiring sheet revision C, parts list | Confirm which ELEGOO kit is owned |
| 3. 5 V set point (circuit 8) | Bench check written, in DEPLOY_CORE step 5 | Run it when the board arrives |

## 1. Bulk capacitor: proposal

Replace the 470 uF 10 V electrolytic (C2) with **four Panasonic SP-Cap EEFCX0J221R in parallel**.

| Item | Value |
|---|---|
| Part | Panasonic EEFCX0J221R, conductive polymer aluminium, 220 uF, 6.3 V, 7.3 x 4.3 x 1.9 mm (spec) |
| Quantity | 4 fitted; the pack of 10 leaves 6 spares (a part removed once may not be reused, spec) |
| Bank | 880 uF, 3.75 mOhm, 10.25 nH with its leads (calc) |
| ESR, each | 15 mOhm maximum at 100 kHz, 20 C (spec) |
| ESL, each | Not published for this part. 1 nH (calc: Panasonic's 3-terminal parts are 0.5 nH typical and "50 % less" than 2-terminal). The 10 nH of leads (est) dominates |
| Ripple rating, each | 5.1 A rms at 100 kHz, up to 45 C; x 0.7 = 3.57 A from 45 to 85 C; x 0.25 = 1.28 A from 85 to 105 C (spec) |
| Voltage | 6.3 V rated. Highest at the pads with a full cell about 4.95 V (calc: 4.20 V plus the largest spike above open circuit, 0.75 V, sim) |
| Mass | 0.52 g for four (spec, 0.13 g each, Mouser), about 0.6 g with leads and solder (est), against 0.7 g (est) for the electrolytic |
| Size | A row of four, 17.2 x 7.3 x 1.9 mm (calc). Not yet checked against the frame |
| Shop | RS Components, stock no. 179-3574, pack of 10 |
| Price | GBP 5.19 ex VAT, 6.23 inc VAT; 3,070 in stock (RS product page as indexed; RS refused a direct read, so confirm at checkout) |
| Delivery | GBP 6.95 on an RS product page, 8.50 in its delivery article, for orders under GBP 50 ex VAT |
| Total | About GBP 15 to 16.50 delivered (est), so the order moves from about 218 to about 233 to 234 after dropping the 0.30 electrolytic |

It cannot join a shop already in the order: no polymer capacitor was found at Bitsbox, and the other shops are drone,
sensor or general retailers. Bitsbox stays for the diodes and the 1000 uF.

### Evidence

Decks: `sim/electrical/q7_bulk_cap.cir` cases 15 to 21, `ltspice/q7_polymer.net`, `ltspice/q7_polydrift.net`. Hover at
the 3.30 V point, burst 24 A, ESC 96 kHz, loop 160 nH, board 20 uF (est). Cases 1 to 14 are unchanged by the new cases.
Pad ripple is the peak to peak after a 1 us average, because the 30 ns spike peaks differ between the two programs by
up to 0.5 V; on the averaged figures they agree within 6 mV, and on rms current within 0.08 A.

| Case | Pad ripple, hover / burst (sim) | Pads lowest, burst (sim) | Bank rms, hover / burst (sim) | Each part (calc) | Hover, burst against 3.57 A | Rise in hover (calc) |
|---|---|---|---|---|---|---|
| 470 uF electrolytic, in phase (2) | 1.65 / 2.71 V | 1.89 V | 6.6 / 10.1 A | one part | 12 to 19 times its 0.54 A | |
| 470 uF electrolytic, drifting (10) | 1.55 / 2.13 V | 2.03 V | 3.4 / 5.0 A | one part | 6 to 9 times its 0.54 A | |
| **4 x 220 uF, clocks drifting (17)** | **0.41 / 0.57 V** | **2.77 V** | **5.3 / 8.5 A** | **1.33 / 2.12 A** | **37 %, 60 %** | **2.8 K** |
| 4 x 220 uF, in phase (15) | 0.47 / 0.76 V | 2.72 V | 10.6 / 16.9 A | 2.65 / 4.23 A | 74 %, 119 % | 11 K |
| 4 x 220 uF, a quarter apart (16) | 0.15 / 0.27 V | 2.85 V | 2.7 / 5.0 A | 0.68 / 1.25 A | 19 %, 35 % | 0.7 K |
| 4 x 220 uF, ESR 9 mOhm, in phase (20) | 0.47 / 0.77 V | 2.70 V | 11.0 / 17.3 A | 2.74 / 4.33 A | 77 %, 121 % | 7 K |
| 4 x 220 uF, ESR 9 mOhm, drifting (21) | 0.42 / 0.60 V | 2.75 V | 5.5 / 8.7 A | 1.37 / 2.17 A | 38 %, 61 % | 1.8 K |
| 4 x 150 uF (JX, below), in phase (18) | 0.44 / 0.73 V | 2.73 V | 10.6 / 16.9 A | 2.64 / 4.22 A | 74 %, 118 % | 11 K |
| 4 x 150 uF (JX), drifting (19) | 0.40 / 0.55 V | 2.78 V | 5.3 / 8.5 A | 1.32 / 2.12 A | 37 %, 59 % | 2.7 K |

Why four. Three parts were run first: 3.44 to 3.59 A each in an in-phase hover, 96 to 101 % of the 3.57 A rating (sim),
with no room for uneven sharing.

What the numbers say:

- Every hover case is inside the 3.57 A rating, at 77 % or less. If one part has 12 mOhm and the others 15 mOhm it takes
  1.14 times its share (calc): 3.0 A in an in-phase hover, 85 %.
- With the clocks in phase, the worst case, a burst reaches 4.2 to 4.3 A a part. That is under the 5.1 A rating up to
  45 C but 118 to 121 % of the 3.57 A rating when hot. A 0.5 s burst heats a part by about 1 K (calc: 0.27 W x 0.5 s
  into 0.13 g at about 1 J/g K, est). A held in-phase burst would not be inside the rating.
- The 30 ns spikes remain: unaveraged, the pads still touch 1.8 to 2.3 V in phase and 2.5 V drifting (sim). They are set
  by the board's own capacitors and 1 nH (est), which the bank cannot reach. The 5 V rail stays at 4.996 V or more.

Temperature rise. Panasonic publishes no thermal resistance. Its derating gives an upper bound: 3.57 A in 15 mOhm is
0.19 W, and that must not lift a part at 85 C past its 105 C limit, so at most 105 K/W (calc). Rise = I^2 x ESR x 105.

### Limits the owner should know

1. **Keep the bank at 85 C or less.** Above that each part is rated 1.28 A, and even the drifting hover (1.33 A) is over.
   The heat model puts the flight board near 83 C in a 25 C room (sim, `heat.md`, on the 5IN1 II). So mount the bank on
   its leads with foam tape, away from the ESC stages, and put a thermocouple on it during TH-1 (step 15).
2. **Panasonic's catalogue does not cover this use.** The September 2026 CX catalogue says the series must not be used
   in "continuous high-load applications" (it names accelerators, switches, routers and base stations), and lists
   excessive vibration, nearby heat sources and sealing in resin as conditions to check with them. It also asks for a
   signed specification for aircraft equipment. Flights of about 14 min (sim) are not continuous duty, but the aircraft
   does vibrate and runs near a hot board, so this is a risk for the owner to accept or refuse.
3. **The failure mode is a short** (spec). A shorted part opens the 30 A fuse and the aircraft falls. First flights are
   over the foam mat. A full cell puts 4.2 V on a 6.3 V part, 67 % of its rating (calc).
4. **Plugging in sparks harder:** about 120 A peak for about 13 us against about 37 A with the electrolytic (calc). The
   I2t is about 0.3 A2s against the fuse's 1130 A2s, so the fuse is safe; the XT30 contacts see more wear.

Fitting: iron at 350 C or less, 10 s or less per joint, no force on the body (spec). Solder within 7 days of opening the
moisture bag (spec). Lay the four in a row on Kapton, join the ends with two short tinned-copper bus wires, and take one
pair of leads of 10 mm or less to BAT+ and GND. Hold it with foam tape, not glue over the body.

### Alternatives

| Option | Stock and price read 22 Nov | Note |
|---|---|---|
| **EEFJX0J151RF x 4** (long-life JX series, 150 uF, 125 C, same ESR and ripple rating) | DigiKey 9,228 at USD 3.96 each; Farnell 3972527, 3,235, minimum 5, GBP price not readable; Mouser 17; RS out of stock | The series Panasonic names for continuous load. Simulated above (cases 18, 19). Choose this if limit 2 is not acceptable; costs more and needs a DigiKey or Farnell order |
| EEFCX0J221R from DigiKey (P18999CT-ND) | 18,583 at USD 2.64 each | UK delivery charge not read |
| EEFCX0J221R from Mouser (667-EEF-CX0J221R) | 461 at USD 2.64 each | UK delivery charge not read |
| EEFCX0J221R from Farnell (2808010) | 10,105, minimum 5 | GBP price not readable |
| Panasonic OS-CON 6SEPC470M, radial | 5.7 A at 105 C, 8 x 13 mm (spec) | Easiest to solder, but one part is rated below the 10.6 A in-phase hover and two are over the mass budget. Marked not recommended for new designs |

If approved: change the C2 line in `docs/BOM.csv`, ORDER_LEAN section 1, the C2 value in `gen_wiring.py`, the notes in
BUILD section 5, and ELE-13.

## 2. I2C edges: done

Firmware. `firmware/src/companion/tof_hw.cpp` sets XIAO D5 (GPIO6) and D10 (GPIO9) to **drive strength 0** after every
`Wire.begin()`, including the bus-recovery restart. The level and pins are in `tof_hw.h`, with a host test in
`firmware/test/test_tof`. Strength 0 was chosen over 1 because the -0.5 V limit is reached at a driver resistance of
about 45 Ohm (sim): strength 1 (71 Ohm, est) has 1.5 times that, strength 0 (141 Ohm, est) has 3 times, and these
resistances are themselves estimates.

Wiring. Sheet revision C (`docs/deploy/wiring/wiring_v3.pdf`) adds R8 from D5 to 3V3 and R9 from D10 to 3V3 at the XIAO.
KiCad ERC 0 errors, 0 warnings. Every other net is identical to revision B. 62 hand-soldered joints, 59 if the flow
sensor arrives with its lead (was 58 and 55).

**The pull-ups are 2 kOhm, not 2.2 kOhm.** ELEGOO's 525-piece resistor kit has 2.2 kOhm, but the kit on record as owned,
the ESP-32 Super Starter Kit, has 10, 100, 220, 330 Ohm, 1, 2, 5.1, 10, 100 kOhm and 1 MOhm, and no 2.2 kOhm. Its 2 kOhm
parts cost nothing and meet the same limits (below). If the 525-piece kit is in fact owned, either value fits.

Circuit 9 again, strength 0 (`q9_i2c_bus.cir` cases 1 to 8, `ltspice/q9_revc.net`). The two programs agree within
0.1 ns and 0.6 mV.

| Module's own pull-ups | SCL rise, limit 120 ns (sim) | SCL lowest at the module, limit -0.5 V (sim) | SCL low level (sim) |
|---|---|---|---|
| None | 27.0 ns | +0.20 V | 0.22 V |
| 10 kOhm | 22.7 ns | +0.24 V | 0.26 V |
| 4.7 kOhm | 19.1 ns | +0.28 V | 0.31 V |
| 2.2 kOhm | 14.2 ns | +0.37 V | 0.40 V |

Before the fix: 135 ns and -0.78 to -0.89 V (sim). With 2.2 kOhm at the XIAO instead of 2 kOhm: 14.6 to 29.8 ns, +0.19 to
+0.36 V (sim). The 0.40 V low level is under the sensor's VIL of 0.99 V at 3.3 V (spec), and just at the I2C limit of
0.4 V at 3 mA, in the one case where the module already has 2.2 kOhm. Check on the bench at step 9: SCL at the module on
the scope, lowest above -0.5 V and low level under 0.54 V.

## 3. Regulator set point: bench check

BetaFPV does not publish the 4IN1's 5 V set point. The MaixCAM passes at 5.00 V and fails at 4.75 V (sim). Interpolating
the worst transient of circuit 8 (10 kHz loop, both diodes at maximum, 0 C, 1.2 to 2.0 W: 4.230 V at a 4.75 V set point,
4.488 V at 5.00 V, sim), the MaixCAM holds its 4.40 V criterion (est) from a set point of 4.915 V (calc).

**Pass line: the 5 V pad reads 4.95 V or more at 1.26 A drawn from a 3.30 V supply.**

Do this at step 5, flight board alone, no props, motors unplugged or idle, nothing else on the 5 V pad:

1. Set the bench supply to 3.30 V with a 2 A limit and connect it to the battery pads. Meter at the pads and trim to
   3.30 V.
2. Read the 5 V pad to GND with nothing on it. Record it.
3. Put a 6.8 Ohm 5 W resistor from the 5 V pad to GND (not in the kit, about 0.74 A and 3.7 W, calc). The supply should
   draw about 1.27 A at 88 % efficiency (est). Trim to 3.30 V at the pads again. Keep it under 30 s, the resistor runs hot.
4. Read the 5 V pad and the supply current. Record both.

| 5 V pad at 1.26 A | Meaning | Action |
|---|---|---|
| 4.95 V or more | Passes with 0.035 V to spare (calc) | Keep the MaixCAM on the 5 V pad through D2 |
| Under 4.95 V, or more than 0.10 V below the unloaded reading | MaixCAM margin not shown | Use the fallback |
| Under 4.5 V, or the supply hits its limit | The regulator cannot carry the load | Use the fallback, and re-check the XIAO's supply |

Fallback: feed the MaixCAM from its own boost converter, a **Pololu U3V16F5** (item 4941): 5 V +/- 4 %, 13.1 x 8.1 x 3 mm,
**0.4 g**, input 1.3 to 16 V running, 2.7 V to start, 2 A switch (spec). Wire BAT+ through D2 (moved to the boost's input,
so a USB lead on the MaixCAM cannot feed the cell) to the boost, and its output to the MaixCAM's 5 V. The MaixCAM then
sees 4.80 V or more (spec). At 2.0 W, 85 % efficiency and a 3.0 V cell the input is about 0.9 A (calc), inside the 1N5817's
1 A. Adds about 0.5 g with leads (est). The Pi Hut lists it at GBP 6.70 to 7.70 plus GBP 3.90 post, with stock read as
both low and sold out; RobotShop UK GBP 6.42. Not ordered.

Gate V2-P (step 14) still reads "5 V pad 4.75 V or more". Its second line, the MaixCAM pin at 4.4 V or more, is the one
that protects the build, and it stands.

## Sources

- Panasonic SP-Cap CS/CT/CX catalogue, ABE0000C49, revision of 1 September 2026: https://industrial.panasonic.com/cdbs/www-data/pdf/ABE0000/ABE0000C49.pdf
- Panasonic SP-Cap JX series catalogue (1 April 2022) and SP-Cap series list: https://industrial.panasonic.com/ww/products/pt/sp-cap/lineup
- RS 179-3574: https://uk.rs-online.com/web/p/polymer-capacitors/1793574 and delivery: https://uk.rs-online.com/web/content/support/all-articles/delivery
- DigiKey and Mouser stock and USD prices, read through their part-data services on 22 November 2026
- ELEGOO kits: https://www.elegoo.com/products/elegoo-resistor-kit and https://www.amazon.co.uk/dp/B0FR4RGDYN
- VL53L5CX: ST DS13754 Rev 2. ESP32-S3: Espressif datasheet (see `electrical.md`, key [E])
- Pololu U3V16F5: https://www.pololu.com/product/4941 and The Pi Hut: https://thepihut.com/products/pololu-5v-step-up-voltage-regulator-u3v16f5
