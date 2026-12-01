# Bring-up plan: PURSUIT-1 carrier, rev F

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
   the wire, and use a large chisel tip so the joint heats quickly. On release f the BAT- pad joins the bottom
   ground plane without spokes and BAT+ the top pour, so both take a lot of heat: solder BAT- from the bottom side.
   **BAT+ is the pad at the right (X 3.3, nearer 2-), BAT- the left (X -0.9): the other way round from release e. Read the silk "rev F".**
6. **Matrix battery leads, joints 1 and 2:** lay the BAT+ and BAT- wires together, insulation touching, splayed only over the last
   2 to 3 mm at each end, and trim the pair to **10 mm or shorter. Hard rule: no power on a longer pair.** 10 mm laid together is about
   7.5 nH (est). Three things rest on it (sim, 24 A, 4.90 V set point):
   - **Flow sensor 5 V pin** (limit 4.5 V): 4.52 V or more at 7.5 nH, 4.38 V (4.48 V as a 1 us average) braking at 15 nH.
   - **MaixCAM 5 V pin** (limit 4.40 V): 4.443 V at 7.5 nH. At 15 nH 4.424 V, and one change at a time 4.410 V from a 3.30 V cell through real pads, 4.402 V with Q10's
     Ciss 40 % high, 4.397 V at 85 C, under (`RESULTS_rev_e_sens.md`, LTspice standard.bjt 2N3906 (NXP, TR 250 ns)). Section 9 measures it, and that reading decides.
   - **XIAO UART margin**, J3 lead clear of BAT+: 0.64 V at 7.5 nH, 0.50 V at 15 nH, 0.28 V at 22 nH, 0.085 V at 25 nH (review; 15 nH is c11).
   If the real Matrix does not allow 10 mm, stop: it is a design question, not a workaround. The 30 ns braking edge at a full 4.35 V cell, release-d carrier, is 6.06 V at 15 nH and 5.59 V at 7.5 nH (sim, two
   packs); the 4.20 V charge rule lowers it by 0.15 V, to 5.44 V (sim, est lead).
7. **Keep the J3 lead off the BAT+ wire.** Run it on the far side of the factory pair or along BAT-. Laid along BAT+ it costs up to
   0.2 V of UART margin at both receivers (sim, est coupling).
8. **Meter each A30 pigtail before mating and before stage A.** With nothing plugged in, meter from each pigtail's + contact (marked
   on the housing) to VBAT (continuity, through the fuse) and from its - contact to GND. Then the reverse pairs: open. A swapped
   pigtail reads the other way round. The board has no reverse-polarity protection, and a polymer bank charged backwards can fail.
9. Meter every hand-made lead end to end **before it is mated**, against the pin order in section 4.

## 1. Visual, unpowered

1. Each capacitor's black band marks its negative side. It faces **-X on C1 and C3** and **+X on C2 and C4**, toward the
   outer edges of the board. The silk chamfers (the + side) face the board centre line. JLC's footprint for C133476 has been read
   (pad 1 positive at -X, rotations C1 180, C2 0, C3 180, C4 0 in the CPL), but check polarity and rotation in JLC's placement
   preview before paying, and again on the delivered board.
2. D1's cathode band points toward -X, the X1 socket side. Q10 (P-channel, beside the 5 V strip at X -10, Y 30) has its single drain lead
   toward the tongue. Q11 and Q12, side by side between the rear capacitors and the resistors, have their single leads toward -X. R10 is 680 ohm, on the +X side; R11 is 3.3k, on the -X side.
3. No bridge across X1, X2, J3, J5 or J6.
4. F1 and F2 fitted and marked for 20 A. F3, F4 and F5 sites empty with their copper bridges intact (F4 is beside Q10, in the MaixCAM feed). **JP2 open.** C5 (220 pF) fitted.

## 2. Meter, nothing plugged in

| # | Check | Pass |
|---|---|---|
| 1 | VBAT to GND, 5V to GND, 3V3 to GND | No short |
| 2 | 1+ to VBAT, 2+ to VBAT | Fuse continuity |
| 3 | Diode test, red on 5V, black on 5VX | About 0.2 to 0.45 V |
| 4 | Diode test, red on 5VX, black on 5V | Open |
| 5 | Diode test, red on 5V, black on 5VC | About 0.4 to 0.7 V: Q10's body diode (est). Open means Q10 is turned or missing |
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
- **With a bench supply:** 4.20 V with a 0.5 A limit, without the resistor. **5V reads 4.90 to 5.10 V** (the set point limits of section 9; 4.75 to 5.25 V was the old acceptance). 5VX and 5VC read at or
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

**Key, once, before the first fit (release e):** clip the XIAO's **D7** header pin flush with the underside of its header plastic
(stub 0.2 mm or less; D7 is not connected on the carrier and not used by the firmware), and press one cut 0.64 mm header pin into
socket X1 contact 1 at (-7.62, 32.88), its top 0.2 to 0.5 mm below the socket's top face. Right way round the D7 position is empty
and the XIAO seats; turned round, its D0 pin lands on the key and the corner stands 5 to 6 mm (est) proud. Check it once: offer the XIAO
reversed without force; it must stand clear by 4 mm or more. The USB arrow check below stays.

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
| 2 | With only the MaixCAM USB connected, 5V at its test pad | 5V_IN stays under 1 V: the ideal diode (Q10) blocks the MaixCAM's USB from the rail (sim 0.00 V) |
| 2b | **Packs on: never plug the MaixCAM's USB into a PC or a charger**, unless the cable's VBUS (red) wire is cut. The ideal diode blocks current into the rail, not out of it: a rail at 5.10 V feeds about 0.7 A into a host at 4.75 V (sim, c12). Whether the MaixCAM blocks VBUS is not verified | Rule. For data with the packs on, use the VBUS-cut cable |
| 3 | Flow sensor powered on the bench, idle TX | **3.45 V or less** before it is connected to the XIAO |
| 4 | Packs | Numbered pair. Meter each at its plug. Connect the second only within 0.05 V |

## 7. With the Matrix and modules, props off

| # | Check | Pass |
|---|---|---|
| 1 | **MaixCAM 5 V pin, measured at the module**, real load, 3.30 V cell or supply. Simulated 4.700 V lowest at a 4.90 V set point with a quiet ground (sim, c12). At 24 A the ground bounce takes it lower: section 9 | 4.40 V or more at the lowest point, with a scope on the pin for the dip. Below it, check row 1b first, then the Matrix set point |
| 1b | Q10 drain to source, MaixCAM running from the aircraft | 0.15 V or less (sim 0.05 to 0.07 V). A reading of 0.5 to 0.8 V means Q10 is not turned on (Q11 or Q12 fitted wrongly, or a lead open) and the MaixCAM runs on its body diode |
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

**This section is a no-fly gate.** No flight, tethered or free, until every part of it has passed and is logged. On any fail, stop at that step.

**Before it, the MaixCAM's input capacitance.** The 4.443 V (7.5 nH) and 4.424 V (15 nH) figures assume 10 uF at 5 V (est). With 4.7 uF the pin falls to **4.280 V** at 15 nH and 4.370 V at 7.5 nH, under the 4.40 V limit, so the lead rule alone does not recover it (sim, `RESULTS_rev_e_sens.md`).

1. Module off, its USB and the J6 lead unplugged. Bench supply at 0.40 V through 1 kOhm to the module's 5 V and GND pins, scope on the 5 V pin. Time to 0.25 V is about 1 ms per uF: 10 ms is 10 uF, 4.7 ms is 4.7 uF. 0.40 V keeps the module's semiconductors off.
   A meter's capacitance range on the same two pins is a cross-check. If a capacitor's value can be read off the board or a schematic, write that down too.
2. Write the reading down; it no longer decides whether the capacitor goes in. A ceramic keeps about half of this at 5 V (est).
3. **The capacitor, fitted by default (owner, 30 November), no board change:** 22 uF 10 V X5R or X7R, 1206 or 0805, from the 5 V wire to the GND wire of the J6 lead at the MaixCAM end, within 10 mm of its pins, sleeved and tied. Fit it with the packs off.
   It adds 2 hand joints (27 of 30) and about 0.02 g (est). With 10 uF of it effective at 5 V (est), the pin is 4.49 V at 7.5 nH with a 4.7 uF MaixCAM and 4.48 V with a 2.2 uF one (sim). It goes at the MaixCAM end only: not on the board, not across the Matrix pads.
   Combined worst case, 104 draws (sim, `sim/electrical/carrier/worst_case/RESULTS_worst_case.md`): it gains 11 to 116 mV on the lowest MaixCAM level and lowers the peak in all 17 paired draws; a 10 uF regulator output stays at 4.30 to 4.36 V, so it is not a cure by itself.
   The same study: 5V_IN peaks at 5.56 V at a 5.25 V set point (sim), over the 5.5 V (est) limit. **Measure the Matrix set point first; above 5.1 V, or below 4.90 V, stop and log it.**
4. **If the pin still fails with the capacitor:** stop. The fallback is the Pololu U3V16F5 boost for the MaixCAM alone (PCB_SPEC section 9). It needs no board change either: J6 pin 2 stays empty and the module takes VBAT and GND. It is about 4 more joints (29 of 30) and about GBP 7 (est), which takes the
   total over the GBP 45 limit, so it is the owner's decision. Nothing else is allowed without a new board.

**Step the burst.** Tethered on the stand, props on for this section only, clear of people, the XIAO logging over USB. Every test below uses the same steps, total current at the packs:

| Step | Total | Hold | Log before going on |
|---|---|---|---|
| 1 | 6 A | 2 s | `msp-drop` before and after, Matrix GND against carrier GND (peak and 1 us average), MaixCAM pin lowest, flow pin lowest 1 us average, BAT pad minimum |
| 2 | 12 A | 2 s | The same |
| 3 | 18 A | 2 s | The same. Draw a line through the three MaixCAM and flow readings: if it crosses the limit before 24 A, stop here |
| 4 | 24 A | 2 s, then up to 10 s | The same |

Let the board cool for 2 min between steps. A fail at a step ends the test at that step.

### UART

The only ground between the carrier and the Matrix is the BAT- lead. At the 24 A limit the Matrix ground swings against the carrier
ground by about **+/-0.2 to 0.33 V (1 us average), with spikes to about +/-0.8 V lasting about 20 ns at each ESC edge** (sim, est lead,
`RESULTS_rev_e.md`). C5, 220 pF from XIAO_RX_FC to ground, is fitted in release e, and the worst XIAO receive level is then 0.43 V low and
2.87 V high against 0.825 and 2.475 V at 15 nH (sim, c11, `RESULTS_rev_e_fit.md`): 0.397 V of margin with the J3 lead laid along BAT+, which section 0 forbids, and 0.504 V with it clear. **Build checks before this test:** the J3 lead is off the BAT+ wire, and the factory
pair's two conductors are laid together and 10 mm or shorter, as section 0 says.

1. Note `msp-drop` in the status line. It prints `fc_rx.dropped()` (`firmware/src/companion/main_companion.cpp`, line 799).
2. Scope **Matrix GND against carrier GND**, ground clip on the carrier, tip on the Matrix ground pad.
3. Run the steps. Record the pad minimum, to compare with the stop voltage from section 8.

**Pass: `msp-drop` does not increase at any step.** If it does, stop and record the spike and the 1 us average: rev F has no other
ground path and C5 is already fitted, so the fix is a design change. Do not add a capacitor across the Matrix BAT pads: it runs at
296 to 366 % of its ripple rating (sim, study `rev_e_power.md`).

### 5 V pins at 24 A

The bounce above moves 5V_IN against the carrier ground, and the MaixCAM's ideal diode has to follow it. Simulated at 24 A and a 4.90 V set point (c13, `RESULTS_rev_e_fit.md`, `RESULTS_rev_e_sens.md`): MaixCAM pin
4.443 V at 7.5 nH and 4.424 V at 15 nH with 10 uF in the module (LTspice standard.bjt 2N3906 (NXP, TR 250 ns)); these readings, not the simulation, decide. Flow pin 4.52 V at 7.5 nH.

1. Scope the **MaixCAM 5 V pin at the module** (tip on its 5 V pin, ground spring on its ground), then the **flow sensor's 5 V pin**, 20 MHz bandwidth limit off, the MaixCAM running its pinned image.
2. Run the steps, then the throttle cuts of the next test. Record the lowest level and the lowest 1 us average of each pin.
3. **Pass at every step: MaixCAM pin 4.40 V or more at its lowest point, flow pin 4.5 V or more as a 1 us average.** On a fail: check the battery pair is 10 mm or shorter and laid together, then the capacitor above, then R10 and R11 (680 ohm and 3.3k), then the Matrix set point. Do not fly on a fail.

### Braking peak at the Matrix BAT pads

The simulated peak is **6.25 V, an upper case** (two packs, full 4.35 V cell, 30 ns edge at a 50 ns step; resolved at 2 ns the same circuit gives about 6.06 V with the 220 uF release-d bank, sim).

1. **Set the limit.** Read the regulator and ESC supply markings on the real Matrix and use the **lowest absolute maximum**. If
   they are unreadable, use **5.5 V at the BAT pads**. That is a conservative provisional limit, not a published rating.
2. **Probe.** The 6, 12, 18 and 24 A steps above are already logged as passed. Use a scope of about 100 MHz, with the tip on Matrix BAT+ and a **ground spring** to BAT-. Do not use a long ground clip.
3. **Step the cut.** Cut the throttle sharply from **25, 50, 75 and 100 %** of the 24 A limit and record the peak at each step.
   **Stop if the trend will exceed the limit** at the next step.
4. **If it fails:** confirm the packs are charged to 4.20 V (TP4056, no more) and the Matrix battery pair is laid together and trimmed
   to 10 mm or shorter (section 0, step 6). Then repeat from step 3. If it still fails, stop: the fix is a design change. Do not add a
   capacitor across the Matrix pads: it runs at 296 to 366 % of its ripple rating (sim).

## 10. Operating limits for rev F

- **One-pack flight is prohibited.** If a fuse opens in flight, land at once. The remaining fuse then carries the full burst.
- **One current limit: 6 A per motor, 24 A total**, proved by the limit-current step in `docs/deploy/MOTOR_TEST.md`.
- **No continuous burst over 10 s**, even if the ESC clocks are seen to drift. The limit is set by heat in the capacitors and copper.
- **Battery, as the firmware has it: throttle cap at 3.30 V, committed landing at 3.15 V, both loaded volts** at the flight
  controller. They must be set from the section 8 result before flight.
- **Charge every pack to 4.20 V only, with the TP4056.** A higher charge raises the 30 ns braking edge at the Matrix pads by about the
  same amount: simulated 5.44 V at 4.20 V and 5.59 V at 4.35 V with a 7.5 nH lead, the limit being unpublished (sim, two packs).
- **Packs stay connected under power.** The ESC's braking current needs the cells: the bank cannot absorb it.
- The 20 A fuses clear hard shorts. A resistive fault from about 40 mOhm at a 3.40 V cell and 55 mOhm at 4.35 V may not open
  within about 100 s while dissipating up to about 220 W (sim), so inspect after any smell, heat or sag.
- The board has no reverse-polarity protection, and a polymer capacitor can fail short.
