# PURSUIT-1 carrier board, rev A

**Superseded on 1 December 2026 by release f, [`hardware/carrier_f`](../carrier_f/RELEASE.md). Release e does not fit the Matrix: do not order it.**

**Design release, not manufactured.** Nothing here has been ordered, uploaded, built, powered or measured. Values are
tagged (spec) published, (calc) arithmetic, (sim) simulation or (est) estimate.

**Release e.** It is the release-d board (`release_20261123d`) with the release-e changes listed below. Release e is the current
design release. Release d stays the orderable fallback until JLC answers `docs/deploy/JLC_MESSAGE.txt`, and afterwards is kept only as a record.

A 30.0 x 71.8 mm, 2-layer fork-shaped board that sits under the BetaFPV Matrix 1S 4IN1. It carries two pack inputs with a
20 A fuse each, a 4 x 330 uF bank, a Schottky feed for the XIAO, an ideal-diode feed for the MaixCAM, the XIAO ESP32-S3 sockets, the UART and I2C resistors, three
JST-SH plugs and four wire pads for the range sensor. Every IC and SMD part is placed by the board maker, on the top side. The electrical source is wiring sheet
rev E, and the XIAO pin functions are unchanged.

## Changes in release e, against release d

| # | Change | State |
|---|---|---|
| 1 | C1 to C4: 4 x 330 uF, APXF6R3ARA331MF61G, **C133476**, back in stock at JLC (803 live, 29 November, 8 needed for two boards). JLC-style polarity marks on silk and F.Fab. CPL rotations C1 180, C2 0, C3 180, C4 0 | Done |
| 2 | D2 (DSL34) to the discrete ideal diode of `studies/rev_e_5v_uart.md`: Q10 AO3401A, Q11 and Q12 MMBT3906, R10 680 ohm, R11 3.3k, with the F4 fuse site kept, all JLC Basic or Preferred | Done (below) |
| 3 | C5 fitted: 220 pF 0603, C1603 (Basic) | Done |
| 4 | F.Cu ground fill beside the BAT- pad (power study item 9). The second, beside P1-, reached only WP2 and carried no current: removed on review | Done |
| 5 | Ground pour pulled back to 1.0 mm from the Y 56.8 V-score edge, both layers | Done |
| 6 | PACK1 track below the no-copper line at Y 15.0 (release d reached 14.90 on PACK1 and on PACK2) | Done: both tracks start inside their pads, highest copper Y 15.000 |
| 7 | Gates: duct gap as the true minimum over the exact outline, for the gate's duct placement and the r3 body's; keep-outs on the real copper shape of every item; each proved on a planted fault | Done (`checks/planted_faults.md`) |
| 8 | JLC assembly panel | **Dropped from the order on review.** JLC does not support V-cut with Economic PCBA, Standard PCBA would take the order to about GBP 71 (est), JLC reads V-cut lines from the outline layer, and it wants 5 mm connecting edges at 0.8 mm (the tines are 4.5 mm). The order is the bare board. `panel/` stays as an optional study, its checks now demand Edge.Cuts and 5 mm, and it fails on the 5 mm (`studies/rev_e_panel_study/`) |
| 9 | Decks c6 to c9 rerun on the release e netlist in ngspice and LTspice, every gate, live `preorder_check.py`, cost, mass and joints | Done |

**Change 2, the MaixCAM feed.** F4 and Q10 stand at the end of the 5 V strip, (-11.60, 27.50) and (-9.95, 29.80), and 5V_CAM runs down the west edge on the bottom layer as a
pour about 3 mm wide, inboard of H5, to J6 pin 2. Q11, Q12, R10 and R11 are in the band between the C3 and C4 cans and the R5, R8 row. Criteria and result:

| Criterion | Result |
|---|---|
| No 5 V track under 0.5 mm on the feed | Met: 0.5 mm or wider all the way, F4's bridge 0.7 mm (`checks/feed.md`). The Q12 sense line is 0.2 mm and the TP5 stub 0.25 mm, both under 1 mA |
| Feed copper 10 mOhm or less (calc) | **7.40 mOhm** of 5 V copper with F4's bridge (release d 40.97). The ground from J6 pin 1 to BAT- is another 7.66 mOhm (release d 6.60), not counted |
| SDA and SCL against the VBAT pour | No new crossing: SDA 46.2 mm and SCL 25.5 mm as release d, so c9 stands. Both pass under the pour's east end at F2 (X 11.8 and 12.2, Y 22.2 to 26.5) on the bottom layer as they do in release d. No other way past F2 exists with T3 where it is |
| 0 unrouted, every gate | Met |
| Outline, holes, connectors, sockets, wire pads, pin functions, duct gap | Unchanged |
| Hand joints 30, cost GBP 45, mass 130 g | 25; GBP 43.37 to 45.55 (est): the upper end, if JLC charges its placement fee on 150 joints, is over; 128.42 g (est, r5 basis) |
| **MaixCAM pin with the 24 A ground bounce (sim, c13)**, limit 4.40 V | **4.443 V lowest, 43 mV over, at the 10 mm lead (7.5 nH); 4.424 V, 24 mV over, at 15 nH.** Both programs at all 30 points of each (worst: 2.5 W, 24 A, clocks locked, 4.90 V; LTspice at 7.5 nH, ngspice at 15 nH; 4.90 to 5.10 V set points, 0.5 A and 2.5 W, locked, drifting and braking, XIAO and MaixCAM steps at the same instant). Transistor model: LTspice standard.bjt 2N3906 (NXP, TR 250 ns). At 15 nH on it, the first release e build (10k, 47k): 4.12 V locked, 3.94 V braking. 2.2k and 10k: 4.34 and 4.30 V, still under. DSL34: 4.12 and 4.11 V. **Bring-up section 9 decides, not this figure** |
| MaixCAM pin with a quiet ground (sim, c12) | 4.700 V lowest at a 4.90 V set point, 4.641 V with a 2.5 W peak. The quiet ground alone is not the flight figure |
| MaixCAM on its own USB (sim) | Into the rail: 161 mA for an instant at 24 A, net never positive (-0.3 mA at most). Q11 reverse VEB 4.12 V of 5 V (spec) |
| MaixCAM USB in a PC with the packs on (sim, c12) | Not blocked outward: about 0.7 A from a 5.10 V rail into a 4.75 V host. Rule in `bringup.md` section 6, row 2b |

**Flow sensor, found with the same runs.** Its 5 V pin follows 5V_IN, so it sees the bounce too, in release d as well: 4.38 V lowest and 4.48 V as a 1 us average while braking at 24 A on the 15 nH lead and a 4.90 V set point, against 4.5 V.
At a 7.5 nH lead it stays at 4.52 V or more (sim, c13).

**Hard rule: the Matrix BAT lead pair is 10 mm or shorter and laid together (about 7.5 nH, est).** Three things need it, at 24 A and a 4.90 V set point (sim):

| | 7.5 nH | 15 nH | Longer |
|---|---|---|---|
| Flow pin, limit 4.5 V | 4.52 V or more | 4.38 V, 4.48 V as a 1 us average, braking | 4.13 V at 22 nH |
| MaixCAM pin, limit 4.40 V | 4.443 V. One change at a time, ngspice: 4.441 V at 85 C, 4.448 V with Q10's Ciss 40 % high, 4.458 V from a 3.30 V cell through real pads, 4.440 V with the last two together | 4.424 V. The same changes: **4.397 V** at 85 C, under; 4.402 V Ciss; 4.410 V pads; 4.421 V pads and Ciss | 4.400 V at 22 nH, ngspice, nominal |
| XIAO UART margin, J3 clear of BAT+ | 0.64 V | 0.50 V | 0.28 V at 22 nH, 0.085 V at 25 nH |

The MaixCAM cases are `RESULTS_rev_e_sens.md`, LTspice standard.bjt 2N3906 (NXP, TR 250 ns); step timing against the PWM edges moves one by about 10 to 15 mV (est), which is why pads with Ciss reads above pads alone at 15 nH. The UART figures at 7.5, 22 and 25 nH are the review's runs and do not use the transistor model.
**Model correction, 30 November.** The figures before this (4.437 V, 37 mV at 15 nH; 4.451 V ngspice at 7.5 nH) used a circulated 2N3906 set (TR 33.42 ns) wrongly labelled as the LTspice library entry. R10 and R11 stay 680 ohm and 3.3k: the bill of materials and the copper do not change. The NXP entry stores about 630 ns at 10/1/1 mA (calc) against 225 ns maximum in onsemi's MMBT3906L sheet (spec), so it is the slow side. The rail check in `bringup.md` section 9 is the deciding measurement.
An earlier text here said the MaixCAM does not need the rule: that was wrong, because it looked at the nominal case alone.
**Rear sensor waivers (owner, 30 November):** 37 hand joints (25 in release e, 2 for the 22 uF, 10 for the rear sensor) against the limit of 30, and a rear sensor lead of 95 to 110 mm against the 80 mm rule, for a rear VL53L1X on XIAO D0 (study `docs/review/REAR_SENSOR_STUDY_2026-11-30.md`). The board and its files do not change. Not designed into the tail or the firmware yet.

**22 uF at the MaixCAM end of the J6 lead is fitted by default (30 November): the joint count is 27 of 30, the board does not change.** The MaixCAM's input capacitance is an assumption (10 uF at 5 V, est). With 4.7 uF the pin is 4.280 V at 15 nH and 4.370 V at 7.5 nH, both under 4.40 V (sim). `bringup.md` section 9 identifies it before the 24 A steps, and allows one fix without a board change: 22 uF at the MaixCAM end of the J6 lead (4.49 V at 7.5 nH with 10 uF of it effective, sim). The boost module is the next fallback and breaks the cost limit.

What changed on the board for it: the SDA crossing moved 0.22 mm, to Y 34.62; the 5V_IN run to the centre column moved from Y 32.9 to
Y 30.55; the X1 ground via at (-9.27, 46.70) became two at (-5.45, 45.58) and (-5.45, 44.75); F4 moved from the centre to (-11.60, 27.50) with a 0.7 mm bridge; C1 to C4 and the SOT-23s have courtyards shaped to their bodies and leads; TP3, TP5, TP7, TP9 and TP13 are in `tp_positions.txt`.

**Net gate.** `check_nets.py` dropped every wiring node not in its map, so it passed C1 to C4 reversed and a Q12 or Q11 pin swap. **It now compares the release e netlist with wiring sheet rev E, 23 nets**, demands that revision and that the sheet shows every pin it is compared on, maps every wiring node that is on the board pin by pin, holds the MaixCAM feed, C5, the branch fuses, the test pads and the part codes to tables, and fails if any carrier pin is checked by nothing.
Every test pad and all 25 placed part codes are held too. Twenty-eight planted net faults (25 in the carrier netlist, 3 in the wiring sheet) and two planted feed-copper faults (the strip cut to 0.40 mm, F4's bridge at 0.30 mm) are caught; the strip cut to 0.60 mm and the real board pass (`checks/planted_faults.md`).

**Gate 2b, C5.** Solved by rerouting, with the limit (22.9 mm) unchanged: FC_TX and FC_RX moved to X 5.4 and 5.9 and the top-side ground track from X1 pin 6 brought over the MaixCAM columns.
C5's return is **14.3 mm** (37.4 mm in release d and in the first release e build). The return's inductance put in series with C5, 0 against 50 nH at 10 to 50 ns edges, moves the XIAO level by 10 uV or less, and 1000 nH at 30 ns by 80 uV (sim, c11).
**XIAO margin: 0.504 V with the J3 lead off BAT+, which is the build rule, and 0.397 V (ngspice; LTspice 0.407) laid along it.** Release d, C5 not fitted: -0.015 V at 30 ns edges and -0.651 V at 10 ns, along BAT+.

## What is in this folder

| Folder | Contents |
|---|---|
| `schematic/` | Schematic PDF |
| `layout/` | Top and bottom copper PDFs, STEP model |
| `renders/` | KiCad 3D renders |
| `checks/` | `GATES.md`, the plug walk, the mechanical checks, the planted-fault proof and every ERC, DRC and net report |
| `sim/` | `RESULTS.md` (ngspice against LTspice) and the logs |
| `bom/` | `BOM_portable.csv`, with a western alternative for every part |
| `jlc/` | Gerbers, drill, BOM and placement in JLCPCB's format, for the bare single board |
| `aisler/` | Gerbers, drill, BOM, placement and a KiCad project with Aisler's rules and western part numbers |
| `kicad/` | Editable KiCad 10 project |
| `docs/` | `constraints.md`, `fab.md`, `bringup.md`, `copper_results.md`, `tp_positions.txt` |

## Design checks

| Check | Result |
|---|---|
| ERC | 0 errors, 0 warnings |
| DRC, JLCPCB 2-layer rules | 0 errors, 0 unconnected, 0 parity. 139 silk-proximity notes (release d 104, the rest from the capacitor marks), none on a pad |
| DRC, Aisler 2-layer 70 um rules | 0 errors, 0 warnings |
| Nets against wiring rev E, the release wiring (`docs/deploy/wiring/pursuit1_wiring.net`) | 23 nets compared, 13 test pads, 25 part codes, every carrier pin checked, 0 differences |
| Raw copper trace | 0 shorts, 0 opens, only the intended 5 V bridge tie groups |
| Range-sensor lead through the r2 frame | 76.7 mm longest, against the 80 mm limit (calc) |
| Plug walk | 16 insertions, 0 unsafe, 2 stated risks with a live MaixCAM |
| Mechanical | Bank, tail posts and webs, duct gap, plug spacing, via gaps, range pads, silk, fiducials, land patterns and Q10's clearances: 35 of 35. The duct gap is now the true minimum over the exact outline: 1.215 mm with the gate's duct placement and 1.133 mm with the r3 body's, limit 0.78 (calc). Release d's 1.48 mm was from outline corners only |
| Stock, live JLC, `preorder_check.py --qty 2` | 12 parts, 0 blocked, 0 warnings (`checks/preorder_check.txt`, 30 November). C133476: 753, down from 803 on 29 November. C7420354, C25130 and C7420328 are Preferred at JLC (live), no feeder fee |
| Ground return 2b, C1 to C4 to BAT- | Pass, 4 of 4, longest 21.2 mm |
| Ground return 2b, C5 to the XIAO ground pin | Pass, 14.3 mm against 22.9 mm |
| MaixCAM feed copper | Pass, 7.40 mOhm against 10, 0.5 mm or wider (`checks/feed.md`) |
| Ground and VBAT pours, pad and via gaps, printed names, credit | Pass |
| Planted faults | Release d's own board fails the new keep-out check (Y 14.899 on PACK1 and PACK2, the release-d end-point test passed it); the release-e board passes. A scratch board with the tail sides moved out 0.45 mm fails the new duct check (0.765 mm) while the release-d vertex test passed it (1.338 mm) |

These are design checks. None of them tests hardware.


## Simulated results (sim), ngspice and LTspice within 0.85 %, except the 30 ns edge (7.2 %, time-step dependent)

| Circuit | Result |
|---|---|
| c6 fuses, release e | 12 A per fuse at the 24 A limit. With two packs a 1 mOhm short opens a 20 A fuse in 16 to 31 ms and a 20 mOhm short in 241 to 876 ms, from the published average curve |
| c7 bank, 1320 uF | At 24 A: drifting clocks 2.29 A per capacitor, 60 to 84 % of rating. Locked 4.70 A, 123 to 172 %. Pads no lower than 2.86 V at a 3.60 V cell and 2.56 V at 3.30 V |
| c7b peak bus | Full 4.35 V cell, braking at 24 A: capacitors 4.69 V (4.90 V with one fuse open) against 6.3 V. Matrix pads 5.05 V averaged over 1 us, 5.92 to 6.25 V on the 30 ns edge, whose limit is unpublished |
| c12, 5 V feeds, quiet ground | MaixCAM pin 4.700 V lowest at a 4.90 V set point, 4.802 V at 5.00 V. Release d (DSL34): 4.318 and 4.423 V. XIAO and flow sensor unchanged |
| c13, 5 V feeds with the 24 A ground bounce | MaixCAM pin over every set point, load and mode, limit 4.40 V: 4.443 V lowest at a 7.5 nH lead, 4.424 V at 15 nH (LTspice standard.bjt 2N3906 (NXP, TR 250 ns)). Release d (DSL34), 4.90 V: 4.12 V locked, 4.11 V braking |
| c11 UART at the XIAO | Worst level 0.428 V low, 2.872 V high against 0.825 and 2.475 V: 0.397 V margin (ngspice), 0.407 V (LTspice), J3 along BAT+; 0.504 V clear of it |
| c9 I2C | Lead modelled at 90 mm (76.7 mm routed). Rise 15 to 40 ns against 120 ns. Lowest level +0.20 V against -0.5 V |

Copper from the finished layout (calc), still air, no prop wash, 25 C room: hover 55 C at the hottest point, a 10 s
two-pack burst at 24 A 78 C on 35 um copper and 63 C on 70 um. Release d: 56, 82 and 64 C. A capacitor pad reaches 105 C after 36 s of held
two-pack burst at 24 A on 35 um (33 s in release d).

| Simulated against release d | Release d | Release e |
|---|---|---|
| Bank ripple at 24 A, locked clocks, per part | 4.72 A, 124 to 173 % | 4.70 A, 123 to 172 % |
| Bank ripple at 24 A, drifting | 2.29 A, 60 to 84 % | 2.29 A, 60 to 84 % |
| Pads lowest, 24 A locked, 3.60 V cell | 2.88 V | 2.86 V |
| Pads lowest, 24 A locked, 3.30 V cell | 2.58 V | 2.56 V |
| Braking bank peak, two packs / one fuse open | 4.67 / 4.88 V | 4.69 / 4.90 V |
| Braking pads, 1 us average, two packs | 5.04 V | 5.05 V |
| Braking pads, 30 ns edge (time-step dependent) | 5.87 to 6.22 V | 5.92 to 6.25 V |
| Fuse clearing, two packs, 1 mOhm / 20 mOhm short | 17 to 33 / 249 to 914 ms | 16 to 31 / 241 to 876 ms |
| 10 s two-pack burst at 24 A, hottest point, 35 um | 82 C | 78 C |
| MaixCAM pin, 4.90 V, quiet ground | 4.318 V | 4.700 V |
| MaixCAM pin, 4.90 V, 2.5 W, 24 A bounce, locked / braking (15 nH, ngspice) | 4.12 / 4.11 V | 4.42 / 4.44 V |
| XIAO FC receive margin, 30 ns edge | -0.015 V (C5 not fitted) | 0.397 V |

The pad minimum is 14 to 17 mV lower than release d. With the copper held at release d values the 1320 uF bank alone takes 16 mV off it (2.879 to
2.863 V, ngspice, 3.60 V, locked); the copper change moves it by 2 to 3 mV. The branch and shared copper (2.54 and 0.34 mOhm) are a two-case fit to the solved totals. The braking edge depends on the Matrix's own unpublished input
capacitance and ESL (power study): the 10 mm paired lead rule (`bringup.md` section 0) and the 4.20 V charge are what act on it.

## Limits to know about

- **One current limit: 6 A per motor, 24 A total.** The 28 A mode is gone. `docs/deploy/MOTOR_TEST.md` proves it on the stand.
- **Battery limits, as the firmware has them:** throttle cap at **3.30 V**, committed landing at **3.15 V**, both **loaded volts** at the
  flight controller. The Matrix regulator's real stop voltage is not published: a bench step (`bringup.md` section 8) finds it, and
  **the firmware thresholds must be set from it before flight**.
- **Capacitor placement.** C133476 has an EasyEDA footprint (CAP-SMD_BD6.3-L6.6-W6.6-FD, pad 1 positive at -X, so rotations C1 180, C2 0,
  C3 180, C4 0). Check polarity and rotation in JLC's placement preview anyway.
- **Board edge.** The SH bodies are 1.45 mm from the tail edge (Y 56.8), and Q10's body is 0.55 mm from the side edge, against JLC's 2.5 mm. The bare board has no rails: JLC must accept it (`JLC_MESSAGE.txt`, question 2).
- **One-pack flight is prohibited in rev A.** If a fuse opens in flight, land at once.
- **Resistive faults may not clear.** With two packs, a fault from about 40 mOhm at a 3.40 V cell and 55 mOhm at 4.35 V may not
  open within about 100 s, at up to about 220 W (sim). The fuses protect against hard shorts: two-pack clearing in release e
  is 16 to 31 ms for a 1 mOhm short and 241 to 876 ms for 20 mOhm (sim; release d 17 to 33 and 249 to 914 ms).
- **Burst limit, set by heat.** No continuous burst over 10 s, **even with drifting ESC clocks**.
- **The 5 V margin depends on an unpublished set point and on the ground bounce** (43 mV of margin at 4.90 V, 24 A and the 7.5 nH of the hard rule, 24 mV at 15 nH, sim, LTspice standard.bjt 2N3906 (NXP, TR 250 ns), est lead, loads and MaixCAM capacitance). Bring-up measures the MaixCAM and flow pins at a 3.30 V cell and again at 24 A.
- **Never plug the MaixCAM's USB into a PC with the packs on**, unless the cable's VBUS is cut (`bringup.md` section 6, row 2b).
- **The ideal diode's tightest rating** is Q11's reverse base-emitter voltage: 4.12 V of 5 V with the aircraft off and the MaixCAM on a 5.25 V USB (sim). A USB above about 6 V exceeds it (calc).
- **Ground returns only through BAT-.** Matrix GND against carrier GND swings about +/-0.2 to 0.33 V (1 us average) with 20 ns spikes to about
  +/-0.8 V at 24 A (sim, est lead, `RESULTS_rev_e.md`). C5 220 pF is fitted, and the worst XIAO receive level is 0.43 V low and 2.87 V high
  against 0.825 and 2.475 V, a 0.397 V margin with the J3 lead along BAT+ and 0.504 V clear of it, the build rule (sim, c11, `RESULTS_rev_e_fit.md`). The earlier 0.62 and 1.1 V figures were a lumped-lead scaling and are replaced. Bring-up tests it at real current on the
  tethered stand and passes on `fc_rx.dropped()`.
- **The XIAO fits turned 180 degrees**, which puts D6 on 5V_XIAO. Follow the USB arrow and the check before first power, and key it: clip
  D7 and pin socket X1 contact 1 (`bringup.md` section 5).
- **A MaixCAM on its own USB** must not be plugged into FLOW, or into FC with JP2 closed: its 5 V would join the rail with no diode.
- **Range module:** accept only 3.0 to 3.6 V IOVDD, or fit a level shifter.
- **No reverse-polarity protection.** Meter every hand-made lead before mating.

## Build figures

| Item | Value |
|---|---|
| Hand joints | **25** with default route A. **37** if the 4 A motor-contact bench check fails |
| Aircraft mass, r5 basis | 128.42 g (est), 1.58 g under the 130 g limit. Release e against release d: +0.02 g (copper about 0, C5 +0.006 g, feed parts +0.014 g, est) |
| Aircraft mass, JLCPCB 0.8 mm, 35 um, 124.8 g basis | 128.59 g (est), 1.41 g under the 130 g limit |
| Aircraft mass, Aisler 0.8 mm, 70 um | 129.10 g (est), 0.90 g under |
| Aircraft mass at 1.6 mm | 130.73 g (est), **0.73 g over** |
| Added cost through JLCPCB | **GBP 43.37 to 45.55** (est, no live quote) against the GBP 45 limit: 43.37 central, 45.55 if JLC charges its placement fee on 150 joints, which is GBP 0.55 over. Shipping and tax spread 39.37 to 53.12 (est). C133476 +GBP 0.27, C5 +GBP 0.01 and the MaixCAM feed +GBP 0.06 (est) over release d's 43.03. No new Extended feeder. **Not final until JLCPCB answers** |

## Defaults used, still open

1. Two packs.
2. Motor contacts, route A: 25 joints, with its 4 A bench check still required.
3. Header-fitted XIAO, seller not settled.
4. Maker not settled. JLCPCB declined this aircraft's earlier board in writing on 2 October 2026. Aisler's 0.8 mm 2-layer
   stackup (70 um, ENIG) was posted on 4 February 2026, but its portfolio page still lists 2-layer at 1.6 mm only.

## Confirm before pressing order

1. A maker's written agreement, in one message that also asks about the SH bodies 1.45 mm and Q10's body 0.55 mm from the edge, rails, the fiducials and any placement fee (`docs/deploy/JLC_MESSAGE.txt`).
2. Motor plug is JST1.25 3-pin, the lead reaches, and the 4 A contact check is done.
3. The real Matrix: outline, BAT, 5V, GND and UART pads, antenna type and exit, factory lead gauge and length.
4. Which UART is free. The CLI file and the listing disagree.
5. XIAO 102010634: seller, pin length and plastic height against the 8.5 mm socket, and the pin map.
6. Socket C55218898 footprint and retention. C51940130 mouth direction.
7. Four 28 AWG range wires, 80 mm or less, soldered at both ends.
8. Western socket Samtec SSM-107-L-SV land pattern, if the western route is used. It is not confirmed.
9. A30 gender against the pack, wire gauge, stock and a maker's rating.
10. Live quote and stock on the day. Two boards need 8 of C133476, which read 753 on 30 November (fallback C2161568, 546 on 23 November).
11. MaixCAM Lite pin positions, 3901-L0X pads and idle TX, VL53L5CX pad order, LPn state, and IOVDD of 3.0 to 3.6 V.
12. Weigh the MaixCAM and packs. The mass margin is smaller than their uncertainty.
13. Diode, transistor and capacitor orientation in the maker's placement preview. Q10, Q11 and Q12 are SOT-23: the CPL adds 180 degrees for JLC's footprint (read from its library, C15127 and C7420354).

## What the frame must provide

Four posts on the 25.5 mm Matrix pattern and two tail posts at H5 (-10.7, 48.2) and H6 (10.7, 48.2), with the Matrix posts cut
0.8 mm shorter. **6.1 mm** clear over the power zone and 16.0 mm over the XIAO zone. A retainer across the XIAO at H5 and H6.
**The H5 and H6 posts must be non-conductive, and must be checked against the J6 and J3 solder fillets on the printed part.**
Access to USB-C near Y 51.5 and an exit for the three plug leads at the Y 56.8 edge. A route for the four range wires from the
pads at X 14.0, Y 16 to 22, 80 mm or less. Tie holes T3 (13.6, 24.05) and T4 (13.4, 27.1) moved toward the tail. A clear path
for the ELRS antenna over the open fork, with no pack, lead or tall part within 15 mm of it.
