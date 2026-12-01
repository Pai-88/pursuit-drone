# Rev D power section: design note

> Archived PCB airframe, not the current aircraft. Files: [archive/pcb_airframe](../../archive/pcb_airframe).

Status: **proposed, not drawn, not gated.** Nothing here is on a board yet.

Rev D exists to fix one thing: **the flight controller browns out before the
aircraft can hover.** Everything below serves that, plus a wiring-count
reduction that follows from it for free.

---

## 1. The problem this fixes

Measured, on a fully charged 4.24 V pack, props on:

| duty | pack volts |
| --- | --- |
| 17 % | 3.73 V |
| 23 % | 3.52 V |
| **29 %** | **3.20 V** |

`VBAT_CRITICAL_V` is 3.40 and the XIAO's SGM6029 buck drops out near 3.5 V.
Physics (`alt_hold.cpp`) puts hover at **0.69 to 0.80 duty**. So the brain dies
at well under half the throttle hover needs.

Two failures were conflated here, and only one matters:

1. **The MCU browns out.** Fully fixable. This document.
2. **Motors make less thrust as the pack sags.** Physics. Graceful. The
   firmware throttle limiter already handles it.

Rev C cannot fix (1), because **there is no regulator on the board**: `+3V3`
is the XIAO's own buck output, and that buck is fed raw pack voltage through
J4. The brain sits directly on the motor rail.

---

## 2. Architecture

```
  Battery 1S (3.0 - 4.2 V)
      |
     J1   board-mounted connector (see §5)
      |
      |  VBAT_RAW
      |
     Q5   P-FET reverse protection   (drain = battery, source = load)
      |
      |  VBAT  (protected rail)
      +-----------------------------+-------------------+
      |                             |                   |
   Q1..Q4 motor low-side drive   R11/R12 divider      U3 boost -> +5V
   (unchanged)                   -> VBAT_SENSE          |
                                                        |
                                              U1 pin 8 (XIAO 5V pin)
                                                        |
                                              XIAO internal DCDC -> 3V3
```

### Why the 5V pin, when rev C said no

`design.py` currently rejects feeding U1 pin 8, and it was right **for raw
pack voltage**. Seeed's own block diagram (v1.4 schematic, sheet 3/4):

    USB -> VBUS/5V --+-> BAT charger -> BAT -> [MOSFET] --+
                     |                                    +-> DCDC 3V3
                     +-------------[diode]----------------+

VBUS reaches the 3V3 DCDC through a **diode** (~0.35 V); BAT through a
**MOSFET** (~0.05 V). So on raw pack the 5V pin surrenders ~0.3 V of usable
pack. Correct, and the reason J4 exists.

A regulated 5 V inverts it:

| feed | volts at the DCDC input | DCDC alive until |
| --- | --- | --- |
| raw pack via J4 (rev C) | pack − 0.05 | pack ≈ 3.45 V |
| raw pack via 5V pin | pack − 0.35 | pack ≈ 3.75 V (worse, as stated) |
| **boosted 4.6 V via 5V pin** | **4.25 V** | **pack ≈ 2 V** |

The boost holds 5 V down to ~2 V in, so the XIAO's buck never approaches
dropout at any pack voltage the aircraft can reach. The 0.35 V diode stops
mattering once it is fed 5 V instead of 3.5 V.

**Consequence: J4 is deleted.** The module is powered through the socket it is
already in. Two flying wires and four hand joints go, and with them the exact
failure that destroyed board 1 (reversed pack on the BAT pads).

---

## 3. Part selection

### Q5: reverse-polarity P-FET

Must carry the full motor current, 11 A peak. That rules out SOT-23:

| candidate | Rds(on) | drop @ 11 A | dissipation | verdict |
| --- | --- | --- | --- | --- |
| HL3415A SOT-23 (Preferred) | 41 mΩ @2.5 V | **0.45 V** | 5.0 W | **rejected.** Package rated 1.3 W, and it costs more sag than the boost recovers |
| AONR21357 DFN-8 3×3 | 12.3 mΩ @4.5 V | 0.14 V | 1.5 W | viable, lowest drop |
| **AON7407 (C176756) DFN-8 3×3** | **18 mΩ @1.8 V** | 0.20 V | 2.2 W | **chosen** |

**AON7407 is chosen over the lower-Rds part because its Rds is specified at
Vgs = 1.8 V.** On 1S the gate only ever sees 3.2 to 4.2 V, and it falls as the
pack sags: exactly when the FET must stay on. A part specified at Vgs = 10 V
is far worse than its headline number here. At hover current (~5 A) the drop
is ~0.09 V.

**trap, do not substitute on headline Rds.** Most low-Rds P-FETs are quoted at
Vgs = 10 V, unreachable on 1S. Any substitute must quote Rds at **4.5 V or
below**.

Circuit: drain → `VBAT_RAW`, source → `VBAT`, gate → GND via R15 (100 k).
Body diode (anode at drain) conducts battery→load, so the rail is live before
the channel enhances. Reversed: Vgs = 0, channel off, body diode blocking.
Max Vgs on 1S is 4.2 V, well inside the part's rating, so **no zener needed**.

### U3: boost regulator

| candidate | pkg | Vin | Iout | stock | price | lib |
| --- | --- | --- | --- | --- | --- | --- |
| **LN2220PAR (C2833712)** | SOT-23-6 | **2 to 24 V** | 2 A | 301 k | $0.08 | Extended |
| MT3540-F23 (C181783) | SOT-23-5 | 2.5 to 5.5 V | 1.5 A | 451 k | $0.05 | Extended |
| TPS61040 (C7722) | SOT-23-5 | 1.8 to 6 V | 400 mA | 48 k | $0.75 | Preferred |

**LN2220PAR chosen.** Holds regulation to 2 V in, so the MCU survives any sag
the pack can physically produce. TPS61040 rejected: 400 mA at 5 V is 2 W, and
the XIAO alone needs ~2 W on a Wi-Fi TX burst, leaving no margin.

Load budget: XIAO ~0.6 A at 3.3 V ≈ 2 W → ~0.5 A at 5 V out → ~0.94 A drawn
from a 3.2 V pack. Inside a 2 A part with margin.

Boost is the correct topology, not buck-boost: a 1S pack is *always* below
5 V, so the converter never needs to step down.

#### Resolved: LN2220PAR is non-synchronous, D5 is required

Pinout read from JLC part data:

| pin | name |
| --- | --- |
| 1 | SW |
| 2 | GND |
| 3 | FB |
| 4 | EN |
| 5 | VIN |
| 6 | NC |

**There is no VOUT pin.** The output is taken off SW through an external
Schottky, so D5 exists. This is the classic MT3608 pinout, pin for pin.

Connection: VIN←VBAT, GND←GND, L1 from VBAT to SW, D5 anode at SW and cathode
at +5V, FB from the R16/R17 divider, EN tied to VIN (always on), NC open.

#### Open and blocking: the FB reference voltage

R16/R17 cannot be computed until the FB reference is known. The MT3608 family
uses 0.6 V, and this part is pin-compatible, **but that is an inference, not a
datasheet reading, and it must not be built on.**

The failure mode if it is wrong is severe and one-way. Assume 0.6 V when the
part is really 1.25 V and the divider delivers

    5 V × (1.25 / 0.6) ≈ 10.4 V

into the XIAO's 5V pin, destroying the module.

LCSC currently serves an HTML bot-wall instead of the PDF at both
`lcsc.com/datasheet/...` and `datasheet.lcsc.com/...`. The number must be
obtained before layout, from NATLINEAR directly or another distributor.

#### Mitigation that holds even if the divider is wrong

Independent of the above, and free:

**Power the board with the XIAO socket empty and meter the +5V rail before
the module is ever fitted.** The board is designed to run with nothing in the
socket. If the rail is not 4.6 V ±0.2, the module does not go in.

This slots into BRINGUP group 2, which already powers the board before fitting
the module. It converts a catastrophic, silent, one-way failure into a
measurement, and it costs nothing. **Add it to BRINGUP regardless of what the
datasheet eventually says.**

### Support parts

| ref | value | note |
| --- | --- | --- |
| R15 | 100 k 0603 | Q5 gate pulldown |
| L1 | 4.7 µH, Isat ≥ 2 A | boost inductor, largest new footprint |
| C14 | 10 µF 0805 | boost input, sited at the boost, not at J1 |
| C15 | 22 µF 0805 | boost output |
| R16/R17 | 0603 | feedback divider, 100k/15k, sets 4.6 V (see §12) |
| D5 | Schottky SOD-123 | **only if** LN2220 is non-synchronous |

Nine new parts including Q5 and U3. All machine-placed: Q5 is DFN-8 and U3 is
SOT-23-6, and neither can be hand-soldered here.

---

## 4. INA226: deferred, deliberately

The rev D audit lists INA226 current sense as Tier 2. **It is not in this
revision.** It is telemetry, not flight capability, and it costs ~4 more parts
and a shunt on a board that is already saturated. Rev D exists to make the
aircraft fly. Adding a measurement nobody is blocked on is how a re-placement
pass fails.

Revisit after first hover.

---

## 5. Wiring reduction

Follows from the above, plus two independent changes.

| item | rev C | rev D | change |
| --- | --- | --- | --- |
| J4 → XIAO BAT pads | 2 wires, 4 joints | **deleted** (§2) | −2 wires, −4 joints |
| Battery pigtail J5 | 2 wires, 2 joints | board connector | −2 wires |
| J2 ToF header | 7 pins, 14 joints | **4 pins**, 8 joints | −6 joints |
| C1 bulk cap | 2 joints, hand-fitted | SMD, machine-placed | −2 joints |
| Motor wires | 8 joints | 8 joints | irreducible |
| XIAO sockets | 14 joints | 14 joints | 0 |
| **total** | **44 joints** | **~32** | **−12** |

Flying wires drop from three sets to one: the four motor pairs.

**J2 is 7 pins carrying 4 signals.** `design.py` already has pins 1, 6 and 7 as
`None`: the Pololu carrier's VDD, XSHUT and GPIO1 are unused, and XSHUT is
pulled up on the carrier so leaving it open enables the sensor. A 1×04 header
on pins 2 to 5 (VIN, GND, SDA, SCL) drops 6 joints. Confirm the carrier is
mechanically sound on 4 pins and that nothing bears on the sensor cap (25 N
max).

### Battery connector

JST-PH contacts are rated **2 A per contact** and this board pulls up to 11 A.
Every sag measurement ever taken on PURSUIT-1 went through J1, a JST-PH, so
the pack has never once been measured through a path rated for its current.
`design.py:185` already says so: *"PH is the sag point at 11 A burst."*

Rev D replaces the JST-PH + soldered-pigtail pair with **one board-mounted
connector rated for the current**.

| candidate | contact R | rated | stock | note |
| --- | --- | --- | --- | --- |
| JST-PH (rev C) | ~10 to 20 mΩ/contact | **2 A** | n/a | the present sag point |
| **XT30UPB-M (C428721)** | **0.65 mΩ** | **15 A** | 58,848 | gold plated, $0.26 |
| XT30PW-M30 (C431092) | 1.2 mΩ | 15 A | 31,693 | right-angle wire exit |
| BT2.0 | n/a | ~9 A | **not on JLC** | 1S whoop standard, lighter |

**XT30UPB-M provisionally chosen.** At 0.65 mΩ it is roughly 20× lower
resistance than a JST-PH contact: 0.007 V drop at 11 A against 0.2 to 0.4 V.
Board side takes the **male**, battery side the female, so the live pack never
presents exposed pins.

Open concern: **weight.** XT30 is chunky for a 66 g airframe, perhaps 1.5 to 2 g.
BT2.0 is the lighter whoop-standard answer but JLC does not carry it, so it
would be hand-fitted to pads (still board-mounted, still 2 joints, no flying
wire). Decide against the measured thrust curve: if thrust margin is tight,
2 g matters.

This removes the flying pigtail *and* the dominant connector resistance.

---

## 6. Board outline

The new parts need area and `design.py` records that the plate is saturated.
Two options were considered:

- **Separate compact PCB + 3D-printed frame.** Lighter by ~10 g (4-layer FR4
  arms are heavy), which lowers hover duty and therefore current. **Rejected:**
  it puts the board in the centre, so each motor needs a ~50 mm wire run from
  the arm tip. That is *more* flying wire, against the stated requirement, and
  more resistance in the motor path.
- **PCB stays the frame, centre plate grows.** Motor pads stay at the arm tips
  so the motors' own short leads reach them directly: minimum possible wire.
  **chosen.** Costs ~3 to 5 g and a little fab area, and keeps the frame-is-the-
  PCB premise the project was built on.

Arms stay 12 mm with pads at the tips. The centre plate grows to hold Q5, U3,
L1 and their passives.

---

## 7. What this does not fix

Stated plainly so nobody reads this as a flight guarantee.

- **It does not make the pack stop sagging.** It stops the sag reaching the
  brain. Motors still lose thrust as the pack droops; that is unavoidable on
  1S and the throttle limiter is the correct response.
- **It does not establish the hover throttle.** `hover_ = 0.69` is physics, not
  measurement, and has been wrong three times (0.62, 0.79, 0.30). The
  scale measurement in BRINGUP is still owed and still gates altitude hold.
- **It does not tune the PID gains.** Never touched this airframe.
- **It does not make the board "working".** Only the 11 sign-off rows in
  `docs/pcb/BRINGUP.md`, filled from real hardware, do that.

---

## 8. Open items before layout

| # | item | state |
| --- | --- | --- |
| 1 | LN2220PAR synchronous? | **RESOLVED.** Non-synchronous, no VOUT pin. D5 Schottky required. |
| 2 | Battery connector | **done.** XT30UPB-M C428721, vertical, belly side of the rear tab. It is through-hole, so it is not in the JLCPCB assembly: hand-fitted, see BRINGUP §0 for the pigtail alternative. |
| 3 | **LN2220 FB reference voltage** | **RESOLVED from the Natlinear rev 1.0 datasheet: 0.600 V (588 to 612 mV).** R16/R17 was 110k/15k for 5.00 V and is now 100k/15k for 4.60 V (§12). The empty-socket meter check in §3 stays in BRINGUP regardless. |
| 4 | J2 4-pin mechanical check | OPEN. Carrier rigidity on 4 pins; nothing may bear on the sensor cap (25 N). |
| 5 | Inductor L1 footprint | **done.** FNR4020S4R7MT (C167828), 4 x 4 mm, KiCad's own footprint. |
| 6 | IMU stock | **live clock.** C1850418 at 305, falling ~17/day, no verified drop-in. Rev D is weeks from fab. |

Item 3 is the only one that blocks drawing the schematic. Items 5 and 2 block
the outline. Item 6 is a clock, not a gate, but it decides whether this board
can be built with the IMU it was designed around.

---

## 9. SPICE verification (done 2026-09-30)

Analog verification before committing a rev, per the hardware workflow.
Netlists: `sim/sag_calibrate.cir`, `sim/revd_powerpath.cir`,
`sim/revd_middischarge.cir`.

**Tooling note.** LTspice could not be run at this point: its batch wrapper's working
directory was `/`, so it tried to create its job folder on a read-only filesystem and
every run errored. It needed a working directory in its configuration and a restart.
These runs were done with **ngspice 46 driven directly**, which is a deviation
from the LTspice verification step and is recorded here deliberately.

### 9.1 The existing simulation was optimistic by 5 to 7x

`sim/worst_case.cir` assumes `Rbat = 0.06`. Calibrating an averaged DC model
against the three measured bench points (4.24 V rest, props on, restrained):

| R_total | V@17% | V@23% | V@29% |
| --- | --- | --- | --- |
| 0.20 Ω | 3.876 | 3.763 | 3.655 |
| **0.30 Ω** | **3.717** | 3.562 | 3.419 |
| **0.35 Ω** | 3.642 | **3.469** | 3.312 |
| **0.40 Ω** | 3.570 | 3.382 | **3.212** |
| **measured** | **3.73** | **3.52** | **3.20** |

**Real R_total is 0.30 to 0.40 Ω.** The board passed simulation and failed on
the bench because the model was wrong, not because the bench was.

R also *rises* with current (0.30 → 0.32 → 0.40). That is a cell past its
rating: ohmic heating plus concentration polarisation. It is a second reason
the pack must change, and it means the numbers below are optimistic.

### 9.2 Neither fix works alone. Both are necessary.

Boost modelled as a constant-power load, `I_in = 2.94 / V_bat`: it draws
*harder* as the rail falls, which is positive feedback on a resistive source.
That costs ~0.3 V of rail at hover versus the unloaded case, and it is the
reason this needed simulating rather than arithmetic.

At hover duty 0.69, on a **mid-discharge pack (3.70 V rest)**, the realistic
flight condition:

| R_total | V_bat @ 69 % | outcome |
| --- | --- | --- |
| **0.40 Ω (present)** | **1.71 V** | **below LN2220's 2.0 V floor: boost drops out** |
| **0.35 Ω (present)** | **1.89 V** | **below 2.0 V: boost drops out** |
| 0.30 Ω | 2.09 V | marginal |
| 0.20 Ω | 2.51 V | workable |
| **0.10 Ω (target)** | **3.03 V** | 1.03 V margin over the boost floor |

Three conclusions, and the third is the point of the whole exercise:

1. **Boost alone, on the present pack: FAILS.** At mid-discharge the rail
   reaches 1.7 to 1.9 V, under the boost's own 2 V minimum. The brain still dies.
2. **Pack alone, no boost: FAILS.** Even at 0.10 Ω the rail is 3.03 V at
   hover, below the XIAO buck's ~3.5 V dropout.
3. **Together: works.** 3.03 V against a 2.0 V floor.

**So the pack is not optional and the boost is not optional.** Any plan that
does one and defers the other does not produce a flying aircraft.

### 9.3 Resistance budget

Target **R_total ≤ 0.10 Ω**:

| element | Ω | note |
| --- | --- | --- |
| XT30UPB-M contact | 0.00065 | negligible |
| **AON7407 P-FET** | **0.018** | **18 % of the whole budget** |
| board copper + joints | ~0.005 | estimate |
| **cell, remaining** | **≤ 0.076** | a genuine 1S 75C+ whoop pack is 0.03 to 0.06 |

Two things fall out:

- **The cell is essentially the entire problem.** At 0.30 to 0.38 Ω it is ~95 %
  of present R_total. A 5x better cell does more than every copper change
  combined.
- **Reverse protection costs 18 % of the budget**, which is the price of not
  killing another board. It also retroactively justifies rejecting a SOT-23
  P-FET: at 0.041 Ω that part alone would have eaten **41 %** of the budget.

The XT30 saves roughly what the P-FET costs, so on resistance alone rev D's
connector and protection changes roughly cancel. Their value is elsewhere:
fewer flying wires, and a board that survives a reversed pack.

### 9.4 The pack that closes the budget (chosen 2026-09-30)

The board cannot fix the cell, so the cell is specified instead.

**GNB 660 mAh 1S 90C LiHV, XT30 lead** (HobbyRC UK, GBP 5.05, in stock on
2026-09-30). 59 x 17 x 8 mm, about 16 g plus its lead. It is sold for 1S
brushless toothpicks such as the Emax Nanohawk X, the same current class as this
aircraft.

| | value | source |
| --- | --- | --- |
| cell + its lead | 0.030 to 0.050 ohm | estimate from packs of this size; nobody publishes a measurement for this one |
| XT30 contact | 0.00065 | Amass datasheet |
| AON7407 | 0.018 | datasheet, at the gate drive a 1S pack gives |
| board copper + joints | ~0.005 | estimate |
| **total** | **0.054 to 0.074 ohm** | against a 0.10 ohm budget |

What the model in `sim/revd_powerpath.cir` and `sim/revd_middischarge.cir` gives at
hover duty 0.69, with the boost drawing its worst-case 2.94 W:

| total path | full pack (4.24 V rest) | mid-discharge (3.70 V rest) | margin over the 2.0 V boost floor |
| --- | --- | --- | --- |
| 0.06 ohm | 3.76 V | 3.27 V | 1.27 V |
| 0.08 ohm | 3.62 V | 3.15 V | 1.15 V |
| 0.10 ohm (budget) | 3.49 V | 3.03 V | 1.03 V |
| 0.35 ohm (the rev A pouch cell) | 2.27 V | 1.89 V | **none: drops out** |

Hover current is about 7 A at mid-discharge, so expect four to five minutes from
660 mAh, not more.

**The spare is a 530.** HobbyRC would sell only one 660 on 2026-09-30, so the second
pack is the GNB 530 mAh 1S 90C LiHV, XT30 (GBP 4.40, 59 x 17 x 6 mm, about 13 g).
Scaling the same estimate by capacity gives 0.037 to 0.062 ohm for the cell and its
lead, 0.061 to 0.086 ohm for the whole path: inside the budget, between the 0.06 and
0.10 rows above. It is 3 g lighter, so it hovers at slightly less throttle and lasts
three to four minutes. Same rule as the 660: an estimate until it passes the pack gate.

**The estimate is not the proof.** The proof is the pack gate in BRINGUP §8a: motors
off minus all four at 29 % duty, 0.32 V or less at TP1. That number is 0.10 ohm in
`sim/sag_calibrate.cir`; the same test on the rev A cell read 1.04 V.

Same order, because rev D cannot be built or charged without them: the J1 connector
itself (through-hole, not in the JLCPCB assembly; an XT30 male pigtail, because the
pack's lead is too short to reach a board-mounted connector) and an XT30 to JST-PH
charging adapter (rev D has no on-board charging). Both are in BRINGUP under "Needed
before starting".

Printed parts: `pursuit_printed/params.py` now carries this pack (59 x 17 x 8). All
gates pass, T:W 1.39 with the always-fitted set, 2.0 g of headroom to the 1.35 target.

---

## 10. Verification plan

This document is a proposal. It becomes a board only through the existing
gates, and "100% working" is established by none of them: only by §7.

1. `design.py` netlist change, then `check_sch.py` (netlist vs schematic) and
   kicad-cli ERC.
2. Re-placement pass on the enlarged centre plate, then `check_place.py`,
   including the component-to-edge and zero-B.Cu-placement gates.
3. `kicad-cli` DRC 0/0 against the project's own rules file: **not** the
   shared `~/hw/drc` symlink, which overrides zone clearance and grew every pour by ~10 % on 2026-09-21.
4. `audit_islands.py` and `check_ground.py` on GND and VBAT, plus the new
   `+5V` net.
5. `~/hw/scripts/pour_gap.py` on every hand-soldered pad. The rev C target
   was 0.30 mm and it measured 0.301 to 0.302.
6. `preflight.py` CLEAR, gerbers hash-matching the board.
7. **New bring-up gate:** meter +5V with the XIAO socket empty, before the
   module is fitted (see §3).

Adversarial review has returned FAIL on rounds 2, 3 and 4 of past revisions,
and round 4 caught errors in the *upload files and the doc claims* rather
than the copper. Budget for that here too.

---

## 10. Layout as built (2026-09-30)

Rear tab x ±12.5, y 21..36 (15 mm deep). Belly: J1 XT30UPB-M vertical, pads
(−2.5, 31.5) − and (+2.5, 31.5) +; the two 3 mm THT pads are a 3.4 mm keep-out on
both faces. Top, the bay: row A y≈24.6, C14 (−9.5) VIN bypass, U3 (−5.5, rot 180
so FB faces the divider and SW faces the inductor), R16/R17 (−0.8) divider, Q5
(3.0, 25.0) with drain column east; row B, L1 (−7.5, 30.0), D5 (−2.0, 28.6), R15
(2.5, 28.3); C15 (−6.0, 33.8). VBAT_RAW: J1 pad 2 → (5.5, 31.5) → (5.5, 27) → Q5
pad 5, 2 mm. SW corridor y 27.4 (U3.1 → L1.2, → D5.A), ~6 mm. FB straight, ~3 mm.
+5V: D5.K → C15, belly return to R16.1, then a belly lane at x 7.8 → 9.1 → up to
F at (8.8, 1.0) → west along y 1.0 across the IMU_INT column → down x 4.6 into
U1 pin 8. J1 pads: 1.0 mm thermal spokes (not solid). Waist pocket: B.Cu no-fill.

## 11. Gate results

check_place 0 / 10 warnings; ERC 0; DRC 0/0; check_sch exact; islands PASS (F,
In1, In2, B); check_ground PASS (GND, VBAT); pour_gap 0.301 mm; silk_label PASS;
preflight 0/0 CLEAR TO ORDER; live stock 0 blocked (IMU 305). Hash 068683ee50f57f4f.
Staged: `~/Documents/pcb_order_20260930_revD/`.

## 12. Two fixes made after the pre-payment check (2026-09-30)

Found by running JLCPCB's DFM tool with the BOM and placement file loaded, and by
asking what happens with a USB cable and the pack connected together. Neither
would have stopped the board working. Both were fixed before it was paid for.
Full record: `VERIFICATION.md` §22.

### 12.1 Q5 sits on the AON7407's real land pattern

KiCad's generic `DFN-8-1EP_3x3mm_P0.65mm_EP1.2x2.15mm` has the right pitch and
the wrong pads for this package, whose drain is one large tab offset toward
pins 5-8 and fused with them. `footprints.aos_dfn3x3_ep()` now emits JLCPCB's
own pattern for C176756 (EasyEDA `DFN-8_L3.0-W3.0-P0.65-BL`), turned to this
board's orientation:

| | generic footprint | now |
| --- | --- | --- |
| pin pads | 0.85 x 0.30 at +/-1.45 | 0.80 x 0.40 at +/-1.50 |
| drain tab | 1.20 x 2.15, centred | 2.10 x 2.40, centred at x +0.35, merged with pins 5-8 |
| tab paste | one 0.97 x 1.73 window | one 2.00 x 2.30 aperture |
| JLCDFM, tab lead-to-paste overlap | 0.35 (danger) | no finding |
| JLCDFM, pin side margin | 9 dangers | no finding |

A four-window paste pattern was tried first and scored worse (0.14): the tool
compares the lead with a single aperture. JLCPCB's own footprint pastes the
whole tab, so that is what ships. Same origin, same pin 1, so the placement
file did not change (Q5 still 270).

### 12.2 The boost is set below USB: 4.6 V, not 5.0 V

The XIAO's 5V pin is the USB VBUS net itself. D5 stops USB back-charging the
pack, which is the half Seeed's wiki warns about. The other half was never
written down: with both connected, a boost regulating to 5.00 V and a host
port sitting a few tens of millivolts lower makes the BOOST the source, and it
pushes current back up the cable into the computer. Every bench step that
uses the serial console with the motors running has both connected.

R16 110k -> 100k: 0.6 x (1 + 100/15) = 4.60 V, 4.43 to 4.77 V over the
feedback and resistor tolerances. A USB host is 4.75 V or more, so USB wins,
the boost idles, and the pack drives only the motors. On the pack alone the
XIAO's regulator sees 4.6 - 0.35 = 4.25 V against a ~3.5 V dropout. 100k is
already R15, so the 110k BOM line (an Extended part) is gone: 20 lines, not 21.

The net is still called `+5V` because it is the module's 5V pin.

### 12.3 Re-verified after both changes

Board hash ab9f68df2a54d6b2. ERC 0; DRC 0 violations, 0 unconnected; netlist
27 nets / 141 pins exact; independent LVS 148 pads, 0 mismatches; JLCPCB 4-layer
rules on a scratch copy: no copper, drill, edge or annular findings; GND and
VBAT planes continuous; pour gap 0.301 mm; preflight 0 failures, 0 warnings;
zip identical to a fresh export; live stock 20 lines, 0 blocked. JLCDFM: bare
board as before (advisories only), assembly analysis **no findings at all**.

## 13. The firmware still had rev A's battery limits (found and fixed 2026-09-30)

Found after the order, while working out flight time. `firmware/include/config.h`
still landed the aircraft at **3.40 V** and began cutting throttle below **3.85 V**,
both measured under load. Those numbers existed only because the rev A/C XIAO sat on
the pack and its buck browned out near 3.5 V. Rev D removed that reason and nobody
moved the numbers. Against the §9.4 model for the GNB 660 at hover:

| pack state | loaded volts at hover | old firmware did |
| --- | --- | --- |
| full | 3.62 to 3.76 V | capped throttle at 0.67 to 0.87 (hover needs about 0.69) |
| mid-discharge | 3.15 to 3.27 V | landed |

So on rev D the old limits could have stopped it holding height on a full pack, and
would have landed it at about half charge.

**Fixed, selected by board revision** (`PURSUIT_BOARD_REV`, default rev D; the old
board builds with `-e xiao_reva` and keeps the old numbers exactly):

| | rev A/B/C | rev D |
| --- | --- | --- |
| land (slow 2 s filter, latches) | 3.40 V | **3.05 V**, about 3.43 to 3.57 V resting |
| warning | 3.60 V | 3.20 V |
| limiter full authority above | 3.85 V | 3.00 V |
| limiter floor (0.35) at | 3.40 V | 2.60 V |
| lowest reading believed | 2.50 V | 1.90 V (the boost runs to 2.0 V) |

Two smaller fixes rode along. Altitude hold's voltage compensation switched itself off
below 3.0 V, dropping the hover baseline by about 19 % in one step at the weakest point
of the pack; it is now continuous. The bench four-motor test's abort point follows the
land threshold (3.00 V rev A/C, 2.65 V rev D).

All of it is estimates until the §8a pack gate and a first flight's blackbox (pack
volts every 2 ms) measure the real sag. Host tests: 133 on rev D limits, 130 on rev A
limits, all pass; both images build.

