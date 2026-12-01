# Bring-up plan: PURSUIT-1 carrier, rev A

Nothing here has been done. The board is not described as working until every check passes on real hardware. Stop at the
first failure and diagnose it.

The board prints no reference designators. Top pads read 1+, 1-, BAT+, BAT-, 2-, 2+ and 5V. Plugs read MAIX, FLOW and FC.
The range sensor's four wire pads sit under the TOF label and read GND (the square pad), 3V3, SDA and SCL on the bottom.
Bottom test pads read VBAT, GND, 5V, 5VX, 5VC, 3V3, FTX, FRX, CRX, CTX, FLW, SCL and SDA (positions in `tp_positions.txt`).
Every plug has pin 1 on ground and pin 2 on its supply.

## 0. Soldering order

**Before step 1, identify the range module's IOVDD. Accept only 3.0 to 3.6 V, or fit a level shifter.** Do not solder a module
with a lower IOVDD to the bus.

1. **Range sensor wires first**, before the Matrix and pack leads, while the pads beside them are clear. Four 28 AWG wires in
   **four different colours**, each cut to **80 mm or less**, into GND, 3V3, SDA and SCL. The longest route through the
   Quatrefoil r2 frame is 76.7 mm (calc). Write down which colour is which.
2. Do not bundle the range wires with the pack lead. Route them apart from it.
3. **Meter each range pad to the 2+ pad: no continuity beep on any of the four.** A brief chirp that stops is a pass: the meter is
   charging the bank. A steady tone is a short. The pads sit beside the unfused 2+ input.
4. Pack leads next. BAT+ and BAT- come later, after stage A in section 3.
5. BAT+ and BAT- are large pads on a ground plane and a wide pour. Practise on a spare bare board first. Pre-tin the pad and
   the wire, and use a large chisel tip so the joint heats quickly.
6. Meter every hand-made lead end to end **before it is mated**, against the pin order in section 4.

## 1. Visual, unpowered

1. Each capacitor's black band marks its negative side. It faces **-X on C1 and C3** and **+X on C2 and C4**, toward the
   outer edges of the board. EasyEDA has no footprint for this capacitor, so check polarity and rotation in JLC's placement
   preview before paying, and again on the delivered board.
2. D1 and D2 cathode bands point toward -X, the X1 socket side. The two diode parts number their pins in opposite ways,
   so check the band, not the pin number.
3. No bridge across X1, X2, J3, J5 or J6.
4. F1 and F2 fitted and marked for 20 A. F3, F4, F5 sites empty with their copper bridges intact. **JP2 open.** C5 not fitted.

## 2. Meter, nothing plugged in

| # | Check | Pass |
|---|---|---|
| 1 | VBAT to GND, 5V to GND, 3V3 to GND | No short |
| 2 | 1+ to VBAT, 2+ to VBAT | Fuse continuity |
| 3 | Diode test, red on 5V, black on 5VX | About 0.2 to 0.45 V |
| 4 | Diode test, red on 5VX, black on 5V | Open |
| 5 | Diode test, red on 5V, black on 5VC | About 0.2 to 0.45 V |
| 6 | Diode test, red on 5VC, black on 5V | Open |
| 7 | Each 1 kOhm and 2 kOhm from its test pad to the XIAO socket contact | Within 1 % plus meter error |
| 8 | XIAO D2 socket contact to 3V3 | Open: nothing may pull it up |
| 9 | J3 pin 2 to 5V | Open while JP2 is open |
| 10 | Each plug: pin 1 to GND | Continuity |

## 3. First power, no modules

Keep the XIAO out, and the MaixCAM, flow sensor and range sensor disconnected from power, for all of this section.

**A. Carrier alone, before the Matrix battery lead is soldered.** Connect one charged pack through a **10 ohm, 2 W resistor in
series**, or use a bench supply at 4.20 V with a 0.2 A limit. Meter across the resistor.

- **Pass: under 50 mV** (under 5 mA) after 2 minutes. A reading above 50 mV may still pass if it falls steadily and is
  under 50 mV within **10 minutes**. A steady or rising reading is a fault.
- Read 5V, 5VX and 5VC. Nothing feeds them yet, so each must read **under 0.1 V**.
- Repeat for the second pack input.
- **Discharge the bank before going on.** Disconnect the pack, hold the 10 ohm resistor across VBAT and GND for **1 s**, and
  confirm VBAT reads **under 0.1 V** before soldering the Matrix lead.

**B. Solder the Matrix leads, then meter every joint to its test pad, before the Matrix is powered.**

| Matrix pad | Test pad | Pass |
|---|---|---|
| BAT+ | VBAT | Continuity |
| BAT- | GND | Continuity |
| 5V | 5V | Continuity |
| UART TX, through J3 pin 3 | FTX | Continuity |
| UART RX, through J3 pin 4 | FRX | Continuity |
| Each of the above | Its neighbouring Matrix pads | No continuity beep |

**C. Matrix on, through the 10 ohm resistor, for a few seconds only.** The Matrix now draws its own idle current, so the 50 mV
limit no longer applies. About 0.2 A (est) drops about 2 V in the resistor, and its 5 V regulator may not start. That alone is
not a fault.

- Read 5V, 5VX and 5VC, then disconnect. None may exceed **5.5 V**. Anything hot, or a resistor reading near the full cell
  voltage, is a fault.
- **With a bench supply:** 4.20 V with a 0.5 A limit, without the resistor. **5V reads 4.75 to 5.25 V.** 5VX and 5VC read at or
  up to 0.45 V below 5V.
- **With no bench supply:** one charged pack through a **2.2 ohm, 5 W resistor**, for no more than 10 s. The same 5V, 5VX and
  5VC limits apply. If the resistor drops more than 1.5 V, disconnect at once: the Matrix is drawing over 0.7 A with no load
  on it.

## 4. Lead pin order, metered before mating

| Lead | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|
| MAIX (J6) | GND | 5 V | MaixCAM RX, A18 | MaixCAM TX, A19 |
| FLOW (J5) | GND | 5 V | Flow TX | no wire |
| FC (J3) | no wire | no wire, 5 V only if JP2 is closed | Matrix TX | Matrix RX |
| TOF, soldered | Module GND to the square pad | Module VIN to 3V3 | Module SDA to SDA | Module SCL to SCL |

**TOF row, before power:** meter each of the four module pins to its carrier pad (continuity), then **every pair of the four
wires: no continuity beep** (six pairs).

The three sockets are the same 4-pin part, so a lead fits any of them. Check the label before mating. No insertion can reverse
a supply. One case can still do harm: **a MaixCAM with its own USB connected**, plugged into FLOW, or into FC with JP2 closed,
joins its live 5 V to the carrier's 5 V rail. **Keep JP2 open, and disconnect the MaixCAM's USB before moving its plug.**

## 5. XIAO direction, before the first power with the XIAO fitted

The XIAO also fits the sockets turned 180 degrees. Its D6 pin then lands on 5V_XIAO. **Repeat this section after every re-seat.**

1. The **USB-C end of the XIAO goes toward the USB arrow** printed on the top face, beside the socket, toward the plugs.
   Read the arrow before inserting the XIAO.
2. With the XIAO seated and nothing powered, meter from the 5VX test pad to the pad marked **5V** on the XIAO: continuity.
3. Meter from the 5VX test pad to the pad marked **D6** on the XIAO: **no continuity beep**. If it beeps the XIAO is reversed.
   Take it out before anything is powered.

If the XIAO markings are unreadable, identify the pins by position from the USB end. With the component side facing you and the
USB-C end at the top, **5V is the top pin of the right-hand column** and **D6 is the bottom pin of the left-hand column**, the
seventh from the USB end.

## 6. Before each module is connected

| # | Check | Pass |
|---|---|---|
| 1 | With only the XIAO USB connected, 5V at its test pad | 5V_IN stays under 1 V: D1 blocks the XIAO's USB from the rail |
| 2 | With only the MaixCAM USB connected, 5V at its test pad | 5V_IN stays under 1 V: D2 blocks the MaixCAM's USB from the rail |
| 3 | Flow sensor powered on the bench, idle TX | **3.45 V or less** before it is connected to the XIAO |
| 4 | Packs | Numbered pair. Meter each at its plug. Connect the second only within 0.05 V |

## 7. With the Matrix and modules, props off

| # | Check | Pass |
|---|---|---|
| 1 | **MaixCAM 5 V pin, measured at the module**, real load, 3.30 V cell or supply | 4.40 V or more at the lowest point, with a scope on the pin for the dip |
| 2 | XIAO 3V3 | 3.23 to 3.37 V |
| 3 | SCL at the module on the scope | Lowest above -0.5 V, low level under 0.54 V |
| 4 | MSP link, flow frames, MaixCAM frames | Each received by the XIAO |
| 5 | Thermocouple on C1 during TH-1 | Inside the 105 C rating, with the margin recorded |

Smoke gate: if any rail is more than 5 % off, stop and diagnose.

## 7a. Range sensor zone direction, props off

The zone map comes from ST's zone figure (DS13754 Figure 17 and section 7.1.3), Pololu's 3417 dimension diagram and the r4 mount
(spec, calc). It has not been checked on a sensor. A wrong map can put a real obstacle in a zone the firmware treats as floor, so
**do this before the bench mask (`m`) and before any flight.**

1. Aircraft upright and disarmed, props off, USB connected, the sensor facing at least 1 m of open room.
2. Send `z` over USB. It prints the 4 x 4 zones in mm: top row first, and in each row the aircraft's left first, as seen standing
   behind the aircraft looking forward. All zones should read far.
3. Hold a flat card or hand about 150 mm in front of the sensor, covering one half of its view, and send `z`. Do each side:

| Card covers | Pass: the near readings are in |
|---|---|
| Upper half | The top two printed rows |
| Lower half | The bottom two printed rows |
| Aircraft's left half | The left two printed columns |
| Aircraft's right half | The right two printed columns |

**Pass: all four sides correct.** Record the four printouts.

- **All four wrong but turned the same way:** change `TOF_FRONT_TURNS_CW` in `firmware/src/companion/tof.h` and
  `vision/pursuit/rangefuse.py` together. Each +1 moves the printed pattern one quarter turn anticlockwise. Rebuild and repeat.
- **Up and down right but left and right swapped, or the reverse:** stop. A package can turn but cannot mirror, so the mount or the
  derivation is wrong. Do not fly.

## 8. Find the Matrix regulator's real stop voltage

BetaFPV does not publish it. The simulation assumes 2.5 V (est), and BetaFPV states 2.85 V for a newer board.

1. **Disarmed**, props off. Bench supply on BAT+ and BAT-, no pack, 3.70 V, **4 A limit**. All 5 V loads on: XIAO, MaixCAM
   running, flow sensor and range sensor.
2. Watch the supply at the BAT pads, the MaixCAM 5 V pin at the module and the flow sensor's 5 V pin. Step the supply
   **down 0.05 V every 10 s**.
3. The **stop voltage** is the BAT-pad reading at the first of: **MaixCAM pin under 4.40 V, flow pin under 4.5 V, or any
   reset**. Record it and which one came first.
4. Step back up in 0.05 V steps and record where everything recovers.

**The firmware values must be set from this result before flight:**

- Landing threshold at or above **stop + 0.52 V**.
- Throttle cap at or above **landing + 0.15 V**.
- Example: a 2.85 V stop gives a landing threshold of 3.37 V and a cap of 3.52 V.

The firmware holds 3.15 V and 3.30 V in this release. Those values satisfy the rule only for a stop of 2.63 V or lower.

## 9. UART and braking peak at real current, on the tethered stand

**Prerequisite: the limit-current step in `docs/deploy/MOTOR_TEST.md` has passed at 6 A per motor, 24 A total.** Do not run this
section before it.

### UART

The only ground between the carrier and the Matrix is the BAT- lead. At the 24 A limit that lead can lift the Matrix ground by
about **0.62 V nominal, and up to about 1.1 V on inputs whose thresholds have not been measured** (sim, est lead).

1. Tether the aircraft on the stand, props on for this section only, clear of people, with the XIAO logging over USB.
2. Note `msp-drop` in the status line. It prints `fc_rx.dropped()` (`firmware/src/companion/main_companion.cpp`, line 799).
3. Scope **Matrix GND against carrier GND**, ground clip on the carrier, tip on the Matrix ground pad. Record the peak.
4. Run a burst up to the 24 A limit, no longer than 10 s. Record the pad minimum, to compare with the stop voltage from section 8.
5. Read `msp-drop` again.

**Pass: `msp-drop` does not increase during the burst.** If it does, fit C5, 220 pF 0603 from XIAO_RX_FC to GND, and repeat. If
it still increases, stop: rev A has no other ground path, and the fix is a design change.

### Braking peak at the Matrix BAT pads

The simulated peak is **6.22 V, an upper case** (two packs, full 4.35 V cell, 30 ns edge).

1. **Set the limit.** Read the regulator and ESC supply markings on the real Matrix and use the **lowest absolute maximum**. If
   they are unreadable, use **5.5 V at the BAT pads**. That is a conservative provisional limit, not a published rating.
2. **Probe.** Use a scope of about 100 MHz, with the tip on Matrix BAT+ and a **ground spring** to BAT-. Do not use a long ground clip.
3. **Step the cut.** Cut the throttle sharply from **25, 50, 75 and 100 %** of the 24 A limit and record the peak at each step.
   **Stop if the trend will exceed the limit** at the next step.
4. **If it fails:** charge the packs to 4.20 V, add a low-inductance ceramic capacitor across the Matrix BAT pads, and repeat from
   step 3. If it still fails, stop: the fix is a design change.

## 10. Operating limits for rev A

- **One-pack flight is prohibited.** If a fuse opens in flight, land at once. The remaining fuse then carries the full burst.
- **One current limit: 6 A per motor, 24 A total**, proved by the limit-current step in `docs/deploy/MOTOR_TEST.md`.
- **No continuous burst over 10 s**, even if the ESC clocks are seen to drift. The limit is set by heat in the capacitors and copper.
- **Battery, as the firmware has it: throttle cap at 3.30 V, committed landing at 3.15 V, both loaded volts** at the flight
  controller. They must be set from the section 8 result before flight.
- **Packs stay connected under power.** The ESC's braking current needs the cells: the bank cannot absorb it.
- The 20 A fuses clear hard shorts. A resistive fault from about 40 mOhm at a 3.40 V cell and 55 mOhm at 4.35 V may not open
  within about 100 s while dissipating up to about 220 W (sim), so inspect after any smell, heat or sag.
- The board has no reverse-polarity protection, and a polymer capacitor can fail short.
