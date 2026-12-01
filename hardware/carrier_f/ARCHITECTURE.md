> Superseded by `docs/review/PCB_SPEC_2026-11-22.md` (FORK-1). This file records the earlier stacked-board study and
> does not describe the released board.

# PURSUIT-1 carrier board: architecture and gate

22 November 2026. Design proposal only: no schematic, layout, simulation or order exists. Facts and sources are in
`SURVEY.md`. Tags: (spec), (calc), (sim), (est).

## 1. Gate result: STOPPED before layout

| Gate | Limit | Result | State |
|---|---|---|---|
| Hand joints | 30 or fewer | 23 (35 if the motor plugs do not fit) | Pass, conditional |
| Added cost, delivered | GBP 45 or less | **GBP 57 to 75** (est) for the JLC order | **FAIL** |
| Two-pack aircraft | 130 g or less | 126.7 g (est) | Pass |
| Fits | Inside the frozen outline | 29 x 29 mm, 67 % of the top side used (calc), not routed | Pass, tight |

Two findings decide it:

1. **Price.** Fees and parts alone reach GBP 45.8 (calc) before any bare board or delivery.
2. **Capacitor stock.** JLC holds 5 EEFJX0J151RF (live). Two assembled boards need 8, so the order cannot be placed as
   briefed today.

## 2. Block diagram

```
Pack 1 -- A30 lead -- F1 30 A --+
                                +-- VBAT -- C1 to C4 (4 x 150 uF) -- two short links -- Matrix BAT+ / BAT-
Pack 2 -- A30 lead -- F2 30 A --+

Matrix 5V --+-- D1 B5817W -- XIAO 5V
            +-- D2 B5817W -- J6 MaixCAM 5V
            +-------------- J5 flow sensor 5V

Matrix UART RX <-- R2 1k <-- XIAO D3        Matrix UART TX --> R1 1k --> XIAO D4
Flow TX -------> R7 1k ---> XIAO D1
MaixCAM RX (A18) <-- R5 1k <-- XIAO D8      MaixCAM TX (A19) --> R6 1k --> XIAO D9
ToF SCL <-> XIAO D5, R8 2k to 3V3           ToF SDA <-> XIAO D10, R9 2k to 3V3
ToF VIN <-- XIAO 3V3
```

Rev C nets, XIAO pins and resistor values are unchanged, so the firmware does not change. The one part change is
1N5817 to B5817W, the same 0.45 V maximum at 1 A (spec); q8 must be rerun for it.

## 3. Frozen interface, independent of the body

| Item | Value |
|---|---|
| Outline | 29.0 x 29.0 mm, 2 layers, 0.8 mm, 2 oz copper |
| Mounting | Four 1.6 mm holes on the 25.5 x 25.5 mm pattern, for M1.4 |
| Rotation | Fits the Matrix in any of 4 positions. BAT output pads on two opposite edges |
| Above the carrier | 4.0 mm clear to the Matrix underside; parts 2.9 mm or less |
| Below the carrier | 13.5 mm (est): 8.5 mm socket plus the XIAO with its USB-C |
| Whole stack | About 23.8 mm (est) with the 5.5 mm Matrix placeholder |

The frame must provide four M1.4 posts on the pattern, a clear 30 x 30 x 13.5 mm volume under the carrier, side access
to the XIAO's USB-C, and a way out for the leads at the edges. Nothing on the board depends on the final body or cable
routes.

**Antenna.** The carrier stays inside the Matrix silhouette, so no copper, socket or tall part sits over or beside the
antenna exit, wherever it is. Its pad is **unconfirmed**. Once it is read, choose the rotation that puts the A30 leads on
the far side, and leave the wire free to stand up and away from the battery.

## 4. Remaining hand joints: 23

| # | Joint | Count |
|---|---|---|
| 1 to 4 | BAT+ and BAT- links, each at the Matrix pad and the carrier pad | 4 |
| 5 to 8 | Matrix 5V, GND, UART RX, UART TX (pre-crimped JST-SH lead, bare end) | 4 |
| 9 to 12 | Pack 1 and pack 2 A30 leads, + and -, at the carrier | 4 |
| 13 to 15 | Flow sensor 5V, GND, TX | 3 |
| 16 to 19 | MaixCAM 5V, GND, RX (A18), TX (A19) | 4 |
| 20 to 23 | VL53L5CX VIN, GND, SCL, SDA | 4 |

Every joint is a wire on a large pad or header hole. A Qwiic range module saves joints 20 to 23 (19 total) for about
GBP 12 more (est). JLC places every SMD part and the XIAO sockets. Motors plug in: 0 joints if the plug is JST1.25.

## 5. Connectors, fallbacks and test pads

- J3 Matrix, J5 flow, J6 MaixCAM, J7 range: JST-SH 4-pin. J7 uses the Qwiic order (GND, 3V3, SDA, SCL).
- Beside each JST, on the bottom side: four 2 mm solder pads on the same nets, in case a plug or lead does not suit.
- A30 inputs are large wire pads, because no A30 PCB footprint could be confirmed.
- Labelled test pads: BAT, GND, 5V, 3V3, MSP TX, MSP RX, MaixCAM TX, MaixCAM RX, FLOW, SCL, SDA.
- Spare breakout: XIAO D0 and D2. D2 is a strapping pin and gets no pull-up.

## 6. Power path

**A30 verdict: adequate for two packs, not shown adequate for one.** The only rating found is 15 A continuous from the
GNB listing; no Amass datasheet exists for it.

| Case | Per connector, hover | Per connector, burst | Against 15 A |
|---|---|---|---|
| Two packs, even share | 4.35 A | 12 A | Inside, with 20 % margin |
| One pack | 8.7 A | 24 A | **1.6 times over**; no pulse rating published |

Fix for one-pack flight: limit the burst to 15 A in Betaflight, or fit an XT30 pack lead. Otherwise fly two packs.

**Fuse.** One JFC2410-2300TS per pack: 30 A, 1088.6 A2s melting, 500 A interrupt (spec, listing). With about 16 mOhm per
pack (est), a dead short is 211 to 270 A and melts in 15 to 24 ms (calc). Its cold resistance and rerating at 83 C are
unread, so a 24 A one-pack burst is not yet cleared against nuisance blowing.

**Hot-plugging.** Each pack has its own fuse, but a fuse does not stop cross-charging below 30 A:

| Mismatch | Cross current (calc) |
|---|---|
| 0.03 V | 0.9 A, under 1C |
| 0.05 V | 1.6 A |
| 0.30 V | 9.3 A |
| 0.75 V | 23.3 A |

Proposed rule: meter each pack at its plug and connect the second only within 0.03 V. Ideal-diode ORing (LTC4412 and a
P-FET per pack) removes the rule but adds about GBP 20 (calc), so it is left out pending a decision.

**Bulk capacitors.** Full LiHV plus the simulated spike is 5.10 V (calc): inside 6.3 V to 105 C, above the 5.0 V category
voltage at 125 C. **Main thermal risk:** this stack puts the bank 4 mm under a board predicted at 83 C (sim), 2 K below
the 85 C knee where each part falls to 1.28 A, and the carrier also blocks air under the Matrix. The heat model must be
rerun for the stack.

**Copper.** Target 8 mm wide on both 2 oz layers: 0.29 mOhm per pole over 15 mm, 0.33 W at 24 A (calc).

## 7. Mass

| Added | g (est) | Removed | g |
|---|---|---|---|
| PCB | 1.90 | XT30 pigtail | 1.80 |
| 4 JX capacitors | 0.52 | 470 uF capacitor | 0.70 |
| 2 fuses | 0.20 | Blade fuse | 0.40 |
| 2 sockets | 0.90 | 2 x 1N5817 | 0.60 |
| XIAO header pins | 0.70 | Signal leads | 0.60 |
| JST parts and leads | 0.72 | MaixCAM leads | 0.14 |
| 2 A30 leads | 1.00 | Range leads | 0.14 |
| Diodes, resistors, links, solder, spacers | 0.37 | | |
| **Total** | **6.31** | **Total** | **4.38** |

Net **+1.9 g (est)**: 126.7 g with two packs, 104.9 g with one. The 3.3 g margin is smaller than the MaixCAM's own
uncertainty (DEPLOY_CORE section 3).

## 8. Price: 5 boards, 2 assembled

| Item | USD |
|---|---|
| Parts for 2 boards, including 8 JX at 2.64 | 22.49 |
| Assembly fees, 4 extended part types | 27.93 |
| Bare boards (est, not quoted) | 4 to 12 |
| Delivery (est, not quoted) | 8 to 20 |
| **Subtotal** | **62.42 to 82.42** |
| **With 20 % VAT, at 0.757** | **GBP 56.7 to 74.9** |

Also needed: A30 leads, JST leads and the header-fitted XIAO, GBP 5 to 8 (est). Crediting about GBP 6 of parts no longer
bought and GBP 14 for the four capacitors he would otherwise buy gives GBP 41 to 63 net. The gate was read on the JLC
delivered price as the brief defines it.

| Way forward | JLC order | All in (est) | Result |
|---|---|---|---|
| A. Keep JX, raise the limit, get 8 JX at JLC | GBP 57 to 75 | GBP 62 to 83 | **Recommended** |
| B. CX capacitors at JLC | GBP 45 to 63 | GBP 50 to 71 | Over; outside the brief |
| C. Fit 4 JX by hand | GBP 35 to 53 | GBP 54 to 75 plus delivery | Over; 31 joints fails that gate |

## 9. Confirm before pressing order

1. The cost limit, and a supply of 8 JX at JLC (5 today).
2. The motor plug is JST1.25 3-pin and the 50 mm lead reaches.
3. Matrix outline, pattern, and the positions of BAT, 5V, GND, the free UART and the antenna pad, on the real board.
4. Which UART is free on the 4IN1 (the CLI file says UART1, the listing says UART2).
5. One pack or two, and the A30 rating or the one-pack fix.
6. Hot-plug: the 0.03 V rule or ideal diodes.
7. JFC2410 datasheet: cold resistance and rerating at 83 C.
8. Heat model for the bank under the Matrix.
9. MaixCAM Lite: header fitted, and the 5V, GND, A18 and A19 positions.
10. 3901-L0X and VL53L5CX pads and pin order, the sensor's idle TX 3.45 V or less, and LPn high.
11. Header-fitted XIAO (102010634) pin length against the 8.5 mm socket.
12. JLC live quote: bare board, UK delivery and VAT, minimum assembled quantity, through-hole on Economic.
