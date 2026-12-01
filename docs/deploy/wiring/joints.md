# PURSUIT-1 wiring, final build: solder joints

Derived from `pursuit1_wiring.net` by `joints.py`. Design list: nothing here is built.

A joint is one conductor end soldered to a pad, pin or lead by hand. Plug matings, the carrier's own parts and the supplier's terminations are listed apart.

**Total: 25 hand-soldered joints** with the motors plugged into the Matrix sockets, **37** if the motor-contact check fails and the 12 motor leads are soldered (PCB_SPEC section 11 and decision D2).

| # | Stage | Joints |
|---|---|---|
| 1, 2 | flight board battery lead | 2 |
| 3, 4 | 5 V link | 2 |
| 5, 6 | flight board UART | 2 |
| 7 to 10 | packs | 4 |
| 11 to 13 | flow sensor | 3 |
| 14 to 17 | vision computer | 4 |
| 18 to 25 | front range sensor | 8 |
| | **total** | **25** |
| m1 to m12 | motor leads, only if the motor-contact check fails | 12 |
| | **total if the check fails** | **37** |

Assumptions:

- The carrier's own parts are placed and soldered by the board maker. Their copper, and the contacts inside each pad, plug and socket, are not hand joints.
- A lead too short to reach its pad needs an extension: one more joint per splice. If the Matrix's factory battery lead is too thin or too short it is replaced: 2 more joints, and the 10 mm rule still holds. If the range module's LPn floats, one more wire ties it high: 1 more joint (PCB_SPEC section 11).
- MaixCAM input capacitance (carrier bring-up section 9): the 22 uF (spec) capacitor at the MaixCAM end of the J6 lead is 2 more joints. The boost module fallback is about 4 more (est) and the owner's decision.
- The motor leads plug into the Matrix sockets (route A of decision D2). If the motor-contact check fails, each is soldered to the back of its socket pin: 12 more joints, 37 in all.

## Flight board battery lead

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 1 | carrier pad WP3 (BAT+) | battery lead, red | U1 pad BAT+ | Matrix factory battery lead, plug cut off | MATRIX BATTERY LEAD 10 MM MAX, WIRES LAID TOGETHER. PLUG CUT OFF. Hard rule (spec): covers the flow sensor pin, the MaixCAM pin and the UART margin. BAT+ sits on a wide pour: large chisel tip, pre-tin pad and wire |
| 2 | carrier pad WP4 (BAT-) | battery lead, black | U1 pad BAT- | Matrix factory battery lead, plug cut off | the same 10 mm rule, laid against the BAT+ wire. The only ground between carrier and Matrix |

Subtotal: 2.

## 5 V link

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 3 | U1 pad 5V | 5 V link | carrier pad WP7 | 28 AWG silicone |  |
| 4 | carrier pad WP7 (5V_IN) | 5 V link | U1 pad 5V | 28 AWG silicone |  |

Subtotal: 2.

## Flight board UART

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 5 | U1 pad TX | J3 lead wire 3 | J3 contact 3 | JST-SH lead, as bought | wires 1 and 2 cut at the Matrix end |
| 6 | U1 pad RX | J3 lead wire 4 | J3 contact 4 | JST-SH lead, as bought |  |

Subtotal: 2.

## Packs

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 7 | carrier pad WP1 (P1+) | pack 1 pigtail, red | J1 A30 + | A30-F pigtail, 20 AWG, as bought | trim to about 30 mm (spec) |
| 8 | carrier pad WP2 (P1-) | pack 1 pigtail, black | J1 A30 - | A30-F pigtail, 20 AWG, as bought |  |
| 9 | carrier pad WP6 (P2+) | pack 2 pigtail, red | J2 A30 + | A30-F pigtail, 20 AWG, as bought | trim to about 30 mm (spec) |
| 10 | carrier pad WP5 (P2-) | pack 2 pigtail, black | J2 A30 - | A30-F pigtail, 20 AWG, as bought |  |

Subtotal: 4.

## Flow sensor

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 11 | U3 pad 5V | J5 lead wire 2 | J5 contact 2 | JST-SH lead, as bought | wire 4 cut |
| 12 | U3 pad GND | J5 lead wire 1 | J5 contact 1 | JST-SH lead, as bought |  |
| 13 | U3 pad TX | J5 lead wire 3 | J5 contact 3 | JST-SH lead, as bought | meter the sensor's idle TX first: 3.45 V or less (spec) |

Subtotal: 3.

## Vision computer

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 14 | U4 pad 5V | J6 lead wire 2 | J6 contact 2 | JST-SH lead, as bought |  |
| 15 | U4 pad GND | J6 lead wire 1 | J6 contact 1 | JST-SH lead, as bought |  |
| 16 | U4 pad A18 | J6 lead wire 3 | J6 contact 3 | JST-SH lead, as bought | MaixCAM A18 |
| 17 | U4 pad A19 | J6 lead wire 4 | J6 contact 4 | JST-SH lead, as bought | MaixCAM A19 |

Subtotal: 4.

## Front range sensor

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| 18 | carrier pad WP11 (GND) | range wire, GND | U5 pad GND | 28 AWG silicone, one colour each | 80 mm or less (spec). Solder the range wires first |
| 19 | carrier pad WP12 (3V3) | range wire, 3V3 | U5 pad VIN | 28 AWG silicone, one colour each |  |
| 20 | carrier pad WP13 (SDA) | range wire, SDA | U5 pad SDA | 28 AWG silicone, one colour each |  |
| 21 | carrier pad WP14 (SCL) | range wire, SCL | U5 pad SCL | 28 AWG silicone, one colour each |  |
| 22 | U5 pad GND | range wire, GND | carrier pad WP11 | 28 AWG silicone, one colour each | 80 mm or less (spec). Solder the range wires first |
| 23 | U5 pad VIN | range wire, 3V3 | carrier pad WP12 | 28 AWG silicone, one colour each |  |
| 24 | U5 pad SDA | range wire, SDA | carrier pad WP13 | 28 AWG silicone, one colour each |  |
| 25 | U5 pad SCL | range wire, SCL | carrier pad WP14 | 28 AWG silicone, one colour each |  |

Subtotal: 8.

## Motor leads (only if the motor-contact check fails; not in the total)

| # | Soldered at | Conductor | Far end | Wire | Note |
|---|---|---|---|---|---|
| m1 | U1 M1 A: motor socket | M1 lead A | M1 lead A | motor lead, as supplied | plugged into its Matrix socket |
| m2 | U1 M1 B: motor socket | M1 lead B | M1 lead B | motor lead, as supplied | plugged into its Matrix socket |
| m3 | U1 M1 C: motor socket | M1 lead C | M1 lead C | motor lead, as supplied | plugged into its Matrix socket |
| m4 | U1 M2 A: motor socket | M2 lead A | M2 lead A | motor lead, as supplied | plugged into its Matrix socket |
| m5 | U1 M2 B: motor socket | M2 lead B | M2 lead B | motor lead, as supplied | plugged into its Matrix socket |
| m6 | U1 M2 C: motor socket | M2 lead C | M2 lead C | motor lead, as supplied | plugged into its Matrix socket |
| m7 | U1 M3 A: motor socket | M3 lead A | M3 lead A | motor lead, as supplied | plugged into its Matrix socket |
| m8 | U1 M3 B: motor socket | M3 lead B | M3 lead B | motor lead, as supplied | plugged into its Matrix socket |
| m9 | U1 M3 C: motor socket | M3 lead C | M3 lead C | motor lead, as supplied | plugged into its Matrix socket |
| m10 | U1 M4 A: motor socket | M4 lead A | M4 lead A | motor lead, as supplied | plugged into its Matrix socket |
| m11 | U1 M4 B: motor socket | M4 lead B | M4 lead B | motor lead, as supplied | plugged into its Matrix socket |
| m12 | U1 M4 C: motor socket | M4 lead C | M4 lead C | motor lead, as supplied | plugged into its Matrix socket |

Subtotal: 12.

## Not hand-soldered

| What | Note |
|---|---|
| XIAO in X1 and X2 | 14 header pins in the carrier sockets, USB-C toward the plugs. Meter 5VX to D6: no tone |
| J3, J5, J6 leads | JST-SH plugs into the carrier sockets. Read the silk before mating: the three sockets are the same part |
| A30 pairs J1, J2 | pack leads into the A30-F pigtails. Meter every lead before first connection: there is no reverse-polarity protection |
| camera FFC | GC4653 camera into the MaixCAM's camera connector (22-pin, 0.5 mm (spec)), 150 mm cable if the stock one does not reach |
| MaixCAM USB | packs on: never into a PC or a charger, except through a VBUS-cut cable. The ideal diode blocks current into the rail, not out of it |
| AE1.1, U1.ELRS | ELRS antenna: on the flight board as supplied; seat and secure it |
| AE2.1, U2.ANT | Wi-Fi antenna: U.FL plug on the XIAO, supplied with it; seat and secure it |
| J1.1, J1.1P, J1.2, J1.2P, J2.1, J2.1P, J2.2, J2.2P | A30 contacts, made by the supplier |
| carrier parts and copper | placed and soldered by the board maker |
