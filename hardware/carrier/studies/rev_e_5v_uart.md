# Carrier release e study: MaixCAM 5 V feed (item 3) and UART ground bounce (item 4)

29 November 2026. Against `hardware/carrier/release_20261123d` (board md5 0b73f20c1094bf061182c011eab71307). Study only: the
board, design.py and the release are unchanged. Nothing here is built, powered or measured. Tags: (spec) published,
(calc) arithmetic, (sim) ngspice and LTspice, (est) assumed. A simulated figure is given once where ngspice and LTspice
agree to the digits shown, and as "ngspice / LTspice" where they do not.

Decks: `sim/electrical/carrier/rev_e_gen.py` writes every deck, `run_rev_e.sh` runs them one at a time in ngspice 46 and
LTspice 26.0.2, `rev_e_summarise.py` puts the two side by side in `sim/electrical/carrier/RESULTS_rev_e.md`.

## Result

| Item | Change for release e | Against release d (sim) | Cost, delivered | Mass | Hand joints |
|---|---|---|---|---|---|
| 3 | Replace D2 (DSL34) with an ideal diode: AO3401A P-MOSFET Q10, driven by an MMBT3906 pair Q11, Q12 and two resistors. All JLC Basic or Preferred | MaixCAM lowest **4.688** V at a 4.90 V set point (release d **4.318** V), **4.624** V with a 2.5 W peak. No back-feed with the MaixCAM on its own USB | +GBP 0.06 (est) | +0.01 g (est) | 0 |
| 4 | Fit C5 = 220 pF (C1603) in its existing site. Two build rules: the J3 lead is not laid along the factory BAT+ wire, and the trimmed factory lead pair stays together | XIAO receive worst **0.42** V low / **2.88** V high against 0.825 / 2.475 V: 0.41 V margin each side (release d: 28 to 36 mV). STM32 receive worst 0.59 / 2.71 V against 0.99 / 2.31 V: 0.40 to 0.43 V margin | +GBP 0.02 (est) | +0.003 g (est) | 0 |

Against the owner's limits: added cost GBP 43.03 to 43.11 (est), aircraft 128.40 to 128.41 g (est, r5 basis), hand joints 25,
outline, holes and connectors unchanged, XIAO pin functions unchanged, nothing added to the flight power path.

**What this study cannot close within the limits**

- Item 3 holds only if the layout can place five small parts where one stood: about 22 mm2 more top-side courtyard in the
  XIAO zone (calc). The placement below is a proposal, not placed or DRC-checked. If it does not fit, no candidate meets
  4.40 V with margin inside GBP 45: the best drop-in, MBR120VLSFT1G, clears 4.40 V by **18** mV at 4.90 V and
  costs GBP 3.02 (one new feeder), which takes the total to GBP 46.05. Fallback then stays release d's: measure the
  MaixCAM pin at bring-up.
- Item 4, STM32 direction: the carrier cannot filter what the STM32 receives, because the bounce is between the Matrix's
  ground and the carrier's and nothing on the carrier references the Matrix ground. Its margin is 0.40 V with the J3 lead
  kept off BAT+ and falls to 0.20 to 0.23 V if the J3 wires are laid along BAT+ (sim). The routing rule is the
  remedy. The item 2 candidate capacitor across the Matrix BAT pads, if adopted, raises it to about 0.67 V (sim).

## Item 3: MaixCAM 5 V margin

### Target and inputs

MaixCAM pin at or above 4.40 V (release d limit) with margin, across a Matrix regulator set point of 4.90 to 5.10 V. BetaFPV
lists the BEC only as 5 V, 3 A maximum (spec) and publishes no set point or tolerance, so the 4.90 to 5.10 V band is the brief's
assumption. Every deck keeps c8's worst transient: 3.30 V cell, 0 C, the XIAO's diode at its maximum curve, the XIAO burst
0.305 to 0.545 A with the 150 mA range sensor, 40 mOhm SH contacts, and the MaixCAM stepping from 1.2 W to a 2.0 W peak (about
1.6 W nominal, est). The MaixCAM branch is split at the feed: 25 mOhm of copper ahead of it, 147 mOhm (copper, two SH contacts,
2 x 100 mm 28 AWG) behind it (calc, from c8's 172 mOhm). With the release d diode the decks reproduce c8: **4.318** V
at 4.90 V and **4.423** V at 5.00 V (RESULTS.md: 4.318 and 4.423).

### Candidates

| Candidate | Feed drop at the 2.0 W peak V | MaixCAM lowest at 4.90 / 5.00 / 5.10 V set point | Margin at 4.90 V | Back-feed, MaixCAM on its own USB | Fit | Cost, delivered | Verdict |
|---|---|---|---|---|---|---|---|
| Release d: DSL34, C22466347, Preferred (1N5817 maximum curve, an upper bound) | 0.426 | 4.318 / 4.423 / 4.528 | -82 mV | None: under 0.1 mA at any instant, 0 settled; 5V_IN 0.04 mV with the aircraft off | Same land | - | Fails 4.40 V below a 4.978 V set point (c8) |
| A. Lower-drop Schottky: onsemi MBR120VLSFT1G, C223608, Extended, 27,332 live, USD 0.2200 | 0.330 | 4.418 / 4.523 / 4.626 | +18 mV | None: under 0.1 mA at any instant, 0 settled; 5V_IN 0.01 mV with the aircraft off | Same SOD-123FL land | +GBP 3.02, one feeder: total 46.05 | Meets 4.40 V with no margin; over the cost limit |
| B. Ideal diode, discrete: AO3401A + 2 x MMBT3906 + 10k + 47k | 0.068 | 4.688 / 4.792 / 4.895 | +288 mV | None: under 1.6 mA at any instant, 0 settled; 5V_IN 0.00 mV with the aircraft off | 5 parts, about 22 mm2 more | +GBP 0.06 | **Recommended** |
| B2. Ideal diode IC: TI LM66100DCKR, C2869734, Extended, 45,465 live, USD 0.1992 | 0.051 | 4.707 / 4.811 / 4.915 | +307 mV | Back-feeds: 579 mA settled in case 2 | SC-70-6 in the D2 area | +GBP 3.00, one feeder: total 46.03 | Fails the back-feed test; over the cost limit |
| C. Boost from VBAT: TI TPS61023DRLR, C919459 (10,119 live, USD 0.2336) + Murata DFE252012F-1R0M 1 uH, C435392 (66,195 live, USD 0.1009), both Extended, 3 capacitors, 2 resistors | No feed on 5V_IN | 4.677 at any set point | +277 mV | Topology: the MaixCAM leaves 5V_IN; the boost does not sink (est) | About 6 x 5 mm, a switching node beside the XIAO | +GBP 6.14, two feeders: total 49.17 | Regulates best; over the cost limit |
| C'. PCB_SPEC section 9 fallback: Pololu U3V16F5 module | Not run | Behaves as C (est) | As C | As C | Off-board, about 4 more hand joints (est) | About GBP 7 (PCB_SPEC): total about 50 | Over the cost limit |

Rows B, B2 and C are ngspice only (see Agreement). Margins are to 4.40 V at the lowest point of the transient. The boost row is at its low corner, 4.79 V (VREF 580 mV minimum,
spec, and 1 % divider resistors, calc); it is independent of the Matrix set point, and with VBAT at c7's 2.58 V pad minimum
the MaixCAM still reads **4.667** V (sim).

Back-feed cases (sim, USB joined through 0.2 Ohm, est): 1 aircraft off, USB 5.25 V; 2 aircraft on at 4.90 V, USB 5.25 V;
3 aircraft on at 4.90 V, USB 5.00 V; 4 aircraft on at 5.10 V, USB 5.15 V. The LM66100 opens only when OUT exceeds IN by
VOFF, up to 80 mV (spec), and its ON resistance is up to 120 mOhm (spec), so up to about 0.67 A can run backward before it
opens (calc). In case 2 the deck settles with **0.58** A flowing from the MaixCAM's USB into 5V_IN: it does not stop
back-feed (the standalone deck, against a stiff 4.90 V source, gives the same: 0.58 A). The discrete circuit's MOSFET
is off whenever 5V_CAM sits at or above 5V_IN, with up to 20 mV of VBE mismatch between Q11 and Q12 (est), and only its body
diode, reverse-biased, remains: settled reverse current under 1 uA in every case, and at most 15 mA for a few
microseconds as USB joins against the stiff source.

### Recommended circuit (B)

```
5V_IN --(F4 removed)-- 5V_F4 ----+---- Q10 drain (pin 3)        Q10 source (pin 2) ----+---- 5V_CAM -- J6 pin 2
                                 |                                                     |
                           Q11 emitter (2)                                       Q12 emitter (2)
                           Q11 base (1) = collector (3) = CAM_B ---------------- Q12 base (1)
                                 |                                               Q12 collector (3) = CAM_G = Q10 gate (pin 1)
                           R10 10k to GND                                        R11 47k to GND
```

| Ref | Part | LCSC | Library | Live stock, 29 Nov | USD each (1+) | Pins |
|---|---|---|---|---|---|---|
| Q10 | AOS AO3401A, P-MOSFET, SOT-23, 30 V | C15127 | Basic | 850,952 | 0.0822 | 1 G, 2 S, 3 D |
| Q11, Q12 | hongjiacheng MMBT3906, PNP, SOT-23 | C7420354 | Preferred | 491,278 | 0.0118 | 1 B, 2 E, 3 C |
| R10 | 10 kOhm 1 % 0402, 0402WGF1002TCE | C25744 | Basic | 30,582,765 | 0.0009 | |
| R11 | 47 kOhm 1 % 0402, 0402WGF4702TCE | C25792 | Basic | 4,679,181 | 0.0019 | |

All five passed `~/hw/scripts/preorder_check.py` live (0 blocked). Basic and Preferred parts carry no feeder fee, so the four
Extended feeders of release d are unchanged.

How it works: Q11 is biased at (V(5V_IN) - 0.65 V) / 10k, about 0.43 mA (calc). While 5V_CAM is below 5V_IN, Q12 carries
less than Q11 and R11 holds the gate low, so Q10 conducts. When 5V_CAM rises to 5V_IN or above, Q12 saturates and pulls the
gate to the source. R11 / R10 = 4.7 lets the pair absorb about 39 mV of VBE mismatch before the off condition is lost (calc);
the decks run 20 mV (est) both ways. The loop holds about 50 to 70 mV across Q10 at 0.4 to 0.5 A with Q10's threshold at its
-1.3 V maximum and its 60 mOhm maximum on-resistance (spec, AOS Rev 3.1), and shows no oscillation (drop ripple under 1 nV,
sim, also at a 2 ns step in the blocking state). Model notes, in `net/rev_e_models.inc`: Q10's Cgd is held at its 55 pF typical
and the MMBT3906 transit times are left out; both only slowed LTspice, and ngspice gives the same results with or without them.

Checked in the decks (sim):

- Drop at the 2.0 W peak: **0.068** V with Q12 20 mV strong (worst), **0.052** V matched. Release d's DSL34
  bound: **0.426** V.
- MaixCAM lowest: **4.688** V at 4.90 V, **4.895** V at 5.10 V; **4.624** V at a 2.5 W peak and 4.90 V.
  Flow sensor and XIAO VIN unchanged from release d (flow 4.80 V lowest at 4.90 V against 4.5 V).
- Power-up, 5V_IN 0 to 4.90 V in 1 ms (est): the body diode carries the MaixCAM until the gate drive arrives, highest drop
  **0.79** V, settled **0.073** V.
- Back-feed: aircraft off with USB 5.25 V, 5V_IN stays at **0.00 mV** (bring-up section 6 check 2 asks for under 1 V).
  Aircraft on, USB 5.25 V: **1.6** mA for a moment as USB joins, then nothing.
- Q11 reverse base-emitter voltage with the aircraft off and USB at 5.25 V: **4.39** V against its 5 V rating (spec,
  LCSC listing). This is the circuit's tightest rating: 5V_CAM above about 5.8 V would exceed it (calc, VEB = V(5V_CAM) - 0.8 V).
- Gate-source voltage at most 5.3 V against +/-12 V (spec). Q10 dissipates 0.46 A x 0.07 V = 32 mW at the peak (calc).

### Placement (proposal, not placed or DRC-checked)

- Remove D2 and the F4 tie site. Q10 goes where D2 and F4 were, leads along X, about X -4.3 to -0.7, Y 41.3 to 44.3 (a
  rotated SOT-23 courtyard is about 3.6 x 3.0 mm), drain toward the 5V_IN centre island at +X, source to the existing 5V_CAM
  run toward J6. Between R9 (courtyard to about Y 41.25) and F3 (from about Y 44.5) there is 3.25 mm (calc); with F4 in place
  there is 1.9 mm, too little.
- Q11, Q12, R10, R11 go in the band under the XIAO between the C3 / C4 cans and the R5 / R8 row: X -4.4 to 4.4, Y 31.7 to
  34.4 (calc from the release d layout). Today it holds GND pour, the via at (1.8, 33.9) and the trace at Y 33.8, which move.
  Two rotated SOT-23s and two 0402s need about 8.8 x 3.0 mm. Q11 and Q12 side by side, within 2 mm, for thermal tracking.
- Sense traces: Q11 emitter from Q10's drain pad and Q12 emitter from Q10's source pad, as their own traces (they carry under
  1 mA), so the 0.46 A in the power copper does not offset the comparator. CAM_G runs to Q10 gate, about 10 mm, 0.2 mm wide.
- If a branch fuse is still wanted, it goes in series with 5V_IN ahead of Q10's drain and the Q11 sense point.
- Silk: Q10, Q11, Q12, R10, R11. JLC placement preview: SOT-23 pin 1 for each.
- PCB_SPEC section 6 "diode polarity trap" no longer applies to D2; it remains for D1 (B5817W).

### Bring-up changes for item 3

- Section 6 check 2 stays: with only the MaixCAM's USB connected, 5V_IN stays under 1 V.
- New, section 7: with the MaixCAM running from the aircraft, meter Q10 drain to source, pass 0.15 V or less (sim 0.05 to 0.07 V).
  A reading near 0.5 to 0.8 V means Q10 is not enhanced (Q11 or Q12 fitted wrongly) and the MaixCAM runs on the body diode.
- New: aircraft on, then plug the MaixCAM's USB: 5V_IN must not rise above its set point by more than 0.05 V.
- Section 7 check 1 (MaixCAM pin 4.40 V or more at the lowest point, scope on the pin) stays as the acceptance test.

## Item 4: UART ground bounce at real current

### The two numbers on file, resolved

| Source | Figures | Where they came from |
|---|---|---|
| PCB_SPEC section 9 | 0.74 V nominal, up to 1.33 V | Release c, the 28 A in-phase case: c7's lead drop was 1.47 V and half of it went to BAT-. The 28 A mode was dropped in release d; this paragraph was not updated |
| RELEASE.md, bringup.md, DEPLOY_CORE (release d) | 0.62 V nominal, up to 1.1 V | Half of c7's 1.23 V lead drop at 24 A. The 1.1 V is not a simulation output: `summarise.py` line 200 scales the lead drop by 1.33 / 1.47, carrying the release c ratio forward |

Neither figure is a receiver level. The rerun below replaces both. c7 lumped the factory lead into BAT+ and tied the Matrix
ground to the carrier ground, so it could not show the bounce itself; here the lead is split into its two conductors.

### Model (`rev_e_c10_uart.cir`, `lt/rev_e_c10_uart_1.net` to `_9.net`)

- Battery path, bank and ESC exactly as c7: 24 A, 96 kHz, two packs, 3.60 V cell, 30 ns edges (est).
- Factory lead: each conductor 15 nH self, coupling 0.5, 0.8 mOhm (est), so the loop is c7's 15 nH and the BAT- conductor
  carries 7.5 nH of it. The Matrix input capacitance and the ESC return to the Matrix ground node.
- J3 lead 100 mm, 80 nH and 5 pF per wire (est, as q4); its 15 mm nearest the Matrix can be coupled to the lead conductors.
- Receivers (spec): XIAO ESP32-S3 VIL 0.825 V, VIH 2.475 V, 2 pF, no hysteresis given (Espressif ESP32-S3 Series Datasheet
  v2.2, Table 5-4). STM32G473 VIL 0.99 V, VIH 2.31 V tested; 1.227 V and 1.877 V by design; 200 mV hysteresis typical; 5 pF
  (ST DS12712 Rev 5, Table 54). Each line is held low and held high through the burst, and the worst level is read against
  its own ground. Time step 20 ns.
- Branches on the XIAO side: a = release d (R1 1 kOhm, C5 not fitted), b = 1 kOhm + 220 pF, c = 1 kOhm + 330 pF,
  d = 2.2 kOhm + 220 pF.

### Results at 24 A (sim)

Each cell reads ngspice / LTspice.

| Case | Matrix GND against carrier GND, highest V | Lowest V | XIAO line low, release d V (VIL 0.825) | With C5 220 pF V | XIAO line high, release d V (VIH 2.475) | With C5 220 pF V | STM32 line low V (VIL 0.99) | STM32 line high V (VIH 2.31) |
|---|---|---|---|---|---|---|---|---|
| 1. Release d: clocks locked, J3 wires away from the lead | 0.80 / 0.73 | -0.62 / -0.56 | 0.58 / 0.59 | 0.31 / 0.30 | 2.89 / 2.88 | 3.05 / 3.07 | 0.41 / 0.39 | 2.71 / 2.74 |
| 2. Clocks drifting, J3 wires away from the lead | 0.39 / 0.37 | -0.33 / -0.35 | 0.34 / 0.34 | 0.25 / 0.24 | 3.06 / 3.01 | 3.13 / 3.10 | 0.24 / 0.28 | 2.96 / 2.97 |
| 3. Clocks locked, J3 wires laid along BAT+ (est k 0.6 / 0.4) | 0.80 / 0.73 | -0.62 / -0.56 | 0.79 / 0.80 | 0.42 / 0.41 | 2.74 / 2.73 | 2.96 / 2.98 | 0.56 / 0.53 | 2.51 / 2.54 |
| 4. Clocks locked, J3 wires laid along BAT- (est k 0.4 / 0.6) | 0.80 / 0.73 | -0.62 / -0.56 | 0.38 / 0.38 | 0.21 / 0.19 | 3.05 / 3.03 | 3.14 / 3.15 | 0.25 / 0.25 | 2.92 / 2.94 |
| 5. Clocks locked, braking 24 A | 0.62 / 0.56 | -0.80 / -0.72 | 0.41 / 0.42 | 0.25 / 0.23 | 2.72 / 2.71 | 2.99 / 3.00 | 0.59 / 0.56 | 2.89 / 2.91 |
| 6. Clocks locked, J3 pin 1 wired to a Matrix ground pad | 0.70 / 0.64 | -0.54 / -0.48 | 0.51 / 0.52 | 0.29 / 0.28 | 2.95 / 2.93 | 3.07 / 3.07 | 0.35 / 0.34 | 2.78 / 2.81 |
| 7. Clocks locked, lead pair bonded tight (est k 0.7, loop 9 nH) | 0.58 / 0.49 | -0.55 / -0.51 | 0.39 / 0.37 | 0.15 / 0.16 | 2.95 / 2.92 | 3.09 / 3.07 | 0.36 / 0.36 | 2.91 / 2.96 |
| 8. Clocks locked, 220 uF polymer across the Matrix BAT pads (item 2 candidate) | 0.48 / 0.41 | -0.48 / -0.45 | 0.31 / 0.30 | 0.11 / 0.11 | 3.00 / 2.96 | 3.20 / 3.16 | 0.31 / 0.32 | 2.99 / 3.02 |
| 9. Clocks locked, braking 24 A, J3 wires laid along BAT+ | 0.62 / 0.56 | -0.80 / -0.73 | 0.56 / 0.57 | 0.34 / 0.32 | 2.51 / 2.50 | 2.88 / 2.89 | 0.79 / 0.76 | 2.74 / 2.78 |

No receiver crosses its threshold in any case (time past threshold 0 %, ngspice).

The Matrix-to-carrier ground difference is a slow swing of about +/-0.2 to 0.33 V at the PWM and lead-ring frequencies (1 us
average +0.22 / -0.17 V, ngspice, case 1) with 20 ns spikes to about +/-0.8 V at each ESC edge. Each lead conductor peaks
at about 0.8 V here where c7 implied about 0.62 V (half of 1.23 V): the 20 ns step resolves the 30 ns edge that c7's 50 ns
step smoothed. That spike is the time-step-dependent part, as RELEASE.md notes for c7b. R1 with the pin capacitance already
removes most of the spike at the XIAO; C5 removes nearly all of it and leaves the slow part.

### Remedies (sim unless marked)

| Remedy | Effect | Verdict |
|---|---|---|
| Fit C5 220 pF, R1 1 kOhm (branch b) | XIAO worst 0.42 V low, 2.88 V high in every case, 0.41 V margin (release d 28 to 36 mV in cases 3 and 9). Adds 0.35 us of delay and a 0.57 us 90-10 edge, 6.6 % of a 115200 bit, both edges alike, so the bit width is kept | **Fit.** C1603, Samsung CL10B221KB8NNNC, 220 pF 50 V X7R 0603, Basic, 1,370,857 live, USD 0.0067 |
| C5 330 pF (branch c) | 0.02 V better than 220 pF; 0.81 us edge, 9.3 % of a bit | Close to the 10 % edge limit for no gain |
| R1 2.2 kOhm + 220 pF (branch d) | 0.04 V better; 1.16 us edge, 13 % of a bit | Fails the 10 % edge limit (q4's criterion) |
| J3 pin 1 wired to a Matrix ground pad | Bounce down only 12 % (0.70 / 0.64 V); the wire carries 1.03 / 1.06 A rms, 2.2 A peak, 0.19 A mean | Rejected: over the SH contact's 1 A rating (spec, JST SH series), and it parallels BAT- as PCB_SPEC section 0 row D says |
| Carrier pour or via change | The bounce sits across the factory lead, off the board. Motor return runs from the BAT- pad (Y 16.3) to the bank's minus vias (Y 19.65, 29.35) and the pack minus pads (Y 16.3), not through the XIAO tail (est, from the placement) | No effect on the board side; not a fix |
| Factory lead pair kept together, coupling 0.7 (est), loop 9 nH | Bounce +0.58 / -0.55 V; every receiver gains 0.05 to 0.2 V | **Build rule**, no cost |
| J3 wires kept off the BAT+ conductor | Laid along BAT+ (coupling 0.6 / 0.4, est) costs up to 0.2 V of margin at both receivers (0.1 V at the XIAO with C5); laid along BAT- gains a little | **Build rule**, no cost |
| Item 2 candidate: 220 uF polymer across the Matrix BAT pads | Bounce about +/-0.45 V; STM32 margins 0.67 to 0.71 V; XIAO with C5 0.69 to 0.72 V | Helps if item 2 adopts it; not counted here |
| Schmitt input | STM32 inputs already have 200 mV typical hysteresis (not guaranteed, not counted). The ESP32-S3 gives none; a 74LVC1G17 buffer would add an Extended feeder (about GBP 2.8) and parts in the XIAO zone | Not needed with C5 |
| Firmware (ESP32-S3 UART glitch filter) | Would be a firmware change | Out of scope (no firmware rewrite) |

### Bring-up changes for item 4

Section 9 keeps its test and pass rule (`msp-drop` does not rise during a 24 A burst), with C5 fitted from the start. Replace
the expected figure with: "Matrix GND against carrier GND swings about +/-0.2 to 0.33 V, with spikes to about +/-0.8 V lasting
about 20 ns at each ESC edge (sim). Record the peak and the 1 us average." Add two build checks before the test: the J3 lead is
not laid along the factory BAT+ wire, and the trimmed factory lead's two conductors are bonded together. If `msp-drop` still
rises, fit the item 2 capacitor at the Matrix BAT pads before any design change.

Documents to update when release e is cut (not edited here): PCB_SPEC section 9 "Ground return" paragraph, RELEASE.md
"Limits", bringup.md section 9, DEPLOY_CORE section 4 "Ground return", `summarise.py` line 200 (remove the 1.33 / 1.47 scaling).

## Agreement between ngspice and LTspice

Run in both: the c8 rail with the release d diode and with candidate A (all five set points), the full-rail back-feed for
those two, the standalone back-feed of every feed, the power-up of every active feed, the edge deck and all nine UART cases.
Largest difference on any value in `RESULTS_rev_e.md`:

| Group | Largest difference on any value |
|---|---|
| c8 | 0.00 % |
| bf | 0.00 % |
| bfs | 0.55 % |
| pu | 0.40 % |
| uart | 16.71 % |
| edge | 0.17 % |

The UART "uart" figure is set by the spike peaks in the Matrix GND column (up to 0.10 V, 17 %): that is the 30 ns edge,
which depends on each program's time step, as in c7b. Every receiver level agrees within 0.06 V, and the margins quoted
above take the worse of the two.

Not completed in LTspice: the c8 transient with an active feed (B, B2, C) and the full-rail back-feed with an active feed.
LTspice fell to nanosecond steps or stalled finding the operating point there, while ngspice ran them in seconds and, checked
at a 2 ns step, shows no oscillation. Those rows are ngspice only. Each half of them is cross-checked: the rail with a diode
feed agrees to 0.01 % (rows d34 and A), and each active feed on its own (power-up and standalone back-feed decks) agrees
within 0.5 %. The LTspice decks are kept in `lt/` and listed in `out/rev_e_lt_run.txt`.

## Files

All in `sim/electrical/carrier/`:

| File | What |
|---|---|
| `rev_e_gen.py` | Writes every deck below from one description |
| `run_rev_e.sh` | Runs them, ngspice then LTspice, one at a time |
| `rev_e_summarise.py`, `RESULTS_rev_e.md` | Both programs side by side |
| `net/rev_e_rail.inc` | c8's rail with the MaixCAM feed split out |
| `net/rev_e_models.inc` | MBR120VLSFT1G, AO3401A, MMBT3906 and LM66100 models, with their sources |
| `net/rev_e_feed_{d34,mbr,pfet,lm,boost}.inc` | The five feeds |
| `rev_e_c8_*.cir`, `lt/rev_e_c8_*.net` | Item 3 transient, set point 4.90 to 5.10 V |
| `rev_e_c8bf_*.cir`, `lt/rev_e_c8bf_*.net` | Item 3 back-feed on the c8 rail |
| `rev_e_c8bfs.cir`, `lt/rev_e_c8bfs.net` | Item 3 back-feed, each feed on its own against a stiff 4.90 V source that can sink |
| `rev_e_c8pu.cir`, `lt/rev_e_c8pu.net` | Item 3 power-up |
| `net/rev_e_path_split.inc`, `net/rev_e_esc_pwm.inc`, `net/rev_e_uart.inc` | Item 4 lead, ESC and UART models |
| `rev_e_c10_uart.cir`, `lt/rev_e_c10_uart_1.net` to `_9.net`, `rev_e_c10_edge.cir`, `lt/rev_e_c10_edge.net` | Item 4 |
| `out/rev_e_*.log`, `out/lt_rev_e_*.log` | Logs |

## Outcome in release e (30 November 2026): the ideal-diode MaixCAM feed is fitted

One bounded layout attempt, about 50 min. Every criterion was met, so D2 (DSL34) is gone and the board carries Q10, Q11, Q12, R10 and R11. **The review section at the end replaces the resistor values, the F4 statement, the 6.55 mOhm and the 4.700 V below.**

**Way 1, a smaller part: ruled out on cost.** JLC live, 30 November: no Basic or Preferred ideal-diode or reverse-blocking part (0 of 137 and 0 of 449 found).
The Extended ones are MX66100T C53121238 (22,983, USD 0.11), LM66100 C2869734 (back-feeds 0.58 A, above), MAX40203 C2653639 (33,546, USD 0.61), MAX40200 C2649430 (13,740, USD 0.71).
One new Extended feeder is USD 3.07, so the cheapest comes to about GBP 46.14 (est), over 45. No dual PNP is Basic or Preferred either. None was simulated.

**Ways 2 and 3 did not need the D2 area.** The earlier placement, with Q10 at D2 and F4, left 40 mOhm of feed copper and three sense links through the resistor rows. Q10 now
stands where the 5 V strip ends, in an empty corner, so drain and source copper are both short and wide:

| Part | X | Y | Rot | Part | X | Y | Rot |
|---|---|---|---|---|---|---|---|
| Q10 AO3401A | -9.95 | 29.80 | 90 | R10 10k | 4.10 | 33.06 | 90 |
| Q11 MMBT3906 | 1.05 | 33.06 | 180 | R11 47k | -3.75 | 33.06 | 270 |
| Q12 MMBT3906 | -1.50 | 33.06 | 180 | | | | |

| Item | Value |
|---|---|
| 5 V feed copper, WP7 to Q10, Q10 to J6 pin 2 (calc) | 2.97 + 3.59 = 6.55 mOhm, limit 10 (release d 24.16 + 16.81 = 40.97) |
| Ground, J6 pin 1 to BAT- (calc) | 7.66 mOhm (release d 6.60). Outside the 10 mOhm: if it were counted, the total would be 14.2 mOhm |
| Narrowest feed copper | 0.5 mm or wider (`check_feed.py`) |
| Q11 emitter tap | On the 5 V column, not at Q10's drain: 3.7 to 3.9 mV lower with the XIAO on (calc). The error is on the safe side for back-feed |
| MaixCAM pin, 4.90 V, worst transient (sim, c12) | 4.700 V, 4.640 V at 2.5 W, ngspice and LTspice within 0.4 mV |
| Back-feed (sim, ngspice) | 1.8 mA for a moment at worst, settled 0 |
| c9 | SDA 46.2 mm and SCL 25.5 mm, unchanged, so unchanged |
| Cost, mass, joints | +GBP 0.06, +0.014 g (est), 0 |

Costs of the change: the 5V_CAM pour takes the bottom-layer ground under the west side of the XIAO, so the bottom ground north of the tail now passes at X 5.4 to 9 (and the top layer's ground carries the rest);
the F4 branch-isolation site is gone; a held two-pack burst reaches the 105 C capacitor limit in 36 s against 38 s without the feed and 33 s in release d (calc).

Gate 2b for C5 (14.3 mm against 22.9) and the UART margin with that return in series (0.397 V ngspice, 0.407 V LTspice) are in `RESULTS_rev_e_fit.md`. Two earlier statements in this study are corrected there:
the 0.42 / 2.88 V levels came from four receive branches hung on one line (isolated branches read 0.422 / 2.878 V on release d's path and 0.428 / 2.872 V on release e's), and the 20 ns time step was not the cause of the difference.

## Review of 30 November: the ground bounce, and what it changed

c8 and c12 hold the Matrix ground on the carrier ground, so they miss the board's own bounce. A review ran the feed on the c11 lead and ESC model: at every edge 5V_IN falls under 5V_CAM, Q12 drives Q10 off, and 47k on
about 0.65 nF takes most of a 10 us PWM period to turn it back on. Rerun here as c13 (`rev_e_c13_gen.py`, ngspice and LTspice, 2N3906 (NXP) from LTspice's standard.bjt, transit times in, XIAO burst and MaixCAM step at the same instant, 4.90 V, 2.5 W, 15 nH, ngspice, lowest level):

| R10, R11 | 24 A locked | Braking 24 A |
|---|---|---|
| 10k, 47k (this study's values, first release e build) | 4.118 V | 3.944 V |
| 2.2k, 10k (the review's proposal) | 4.344 V | 4.295 V |
| **680 ohm, 3.3k (fitted)** | **4.424 V** | **4.441 V** |
| DSL34 | 4.122 V | 4.108 V |

1k and 4.7k pass with 2 mV; 470 ohm and 2.2k give 44 mV but put R10 at 38 mW of 62.5 mW. The ratio stays about 4.8, so the pair still absorbs about 40 mV of mismatch (calc). R10 dissipates 26 mW from the rail, 31 mW from a 5.25 V USB with the
aircraft off (calc). F4 was restored as a 0603 site with a 0.7 mm bridge, at (-11.60, 27.50): feed copper 7.40 mOhm. The 4.700 V quoted above, and the recommended 10k and 47k, hold only for a quiet ground.

## Transistor model correction, 30 November

The study's decks and the first c13 runs labelled `Q3906` in `net/rev_e_models.inc` as LTspice's library 2N3906. It is not: it is a circulated 2N3906 set (TR 33.42 ns), origin not traced. The release e figures now use
`Q3906_NXP`, copied line for line from LTspice 26.0.2 `lib/cmp/standard.bjt` (2N3906, mfg NXP, TR 250 ns, TF 350 ps). Its storage time is about 630 ns at 10/1/1 mA (calc) against 225 ns maximum in onsemi's MMBT3906L sheet (spec), the slow side.

| c13 lowest MaixCAM pin, limit 4.40 V, 60 points in both programs | Old set | NXP |
|---|---|---|
| 7.5 nH lead (10 mm rule) | 4.451 V (ngspice only) | **4.443 V**, 43 mV over (LTspice, 24 A locked, 2.5 W, 4.90 V) |
| 15 nH lead | 4.437 V, 37 mV over | **4.424 V**, 24 mV over (ngspice, 24 A locked, 2.5 W, 4.90 V) |

R10 680 ohm and R11 3.3k are unchanged, so is the bill of materials. Result lines of both sets: `out/rev_e_raw_results_old_model.txt`, `out/rev_e_raw_results_nxp.txt`. The sections above the review keep the old set's quiet-ground figures;
on the NXP entry c12 reads 4.700 V at 4.90 V and Q11's reverse VEB 4.12 V. The rail check in `bringup.md` section 9 is the deciding measurement.
