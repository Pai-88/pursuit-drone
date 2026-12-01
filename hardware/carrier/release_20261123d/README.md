# PURSUIT-1 carrier board, rev A

**Design release, not manufactured.** Nothing here has been ordered, uploaded, built, powered or measured. Values are
tagged (spec) published, (calc) arithmetic, (sim) simulation or (est) estimate. This release replaces `release_20261123c`.

A 30.0 x 71.8 mm, 2-layer fork-shaped board that sits under the BetaFPV Matrix 1S 4IN1. It carries two pack inputs with a
20 A fuse each, a 4 x 220 uF bank, the two Schottky feeds, the XIAO ESP32-S3 sockets, the UART and I2C resistors, three
JST-SH plugs and four wire pads for the range sensor. Every IC and SMD part is placed by the board maker, on the top side. The electrical source is wiring sheet
rev C, and the XIAO pin functions are unchanged.

## What is in this folder

| Folder | Contents |
|---|---|
| `schematic/` | Schematic PDF |
| `layout/` | Top and bottom copper PDFs, STEP model |
| `renders/` | KiCad 3D renders |
| `checks/` | `GATES.md`, the plug walk, the mechanical checks and every ERC, DRC and net report |
| `sim/` | `RESULTS.md` (ngspice against LTspice) and the logs |
| `bom/` | `BOM_portable.csv`, with a western alternative for every part |
| `jlc/` | Gerbers, drill, BOM and placement in JLCPCB's format |
| `aisler/` | Gerbers, drill, BOM, placement and a KiCad project with Aisler's rules and western part numbers |
| `kicad/` | Editable KiCad 10 project |
| `docs/` | `constraints.md`, `fab.md`, `bringup.md`, `copper_results.md`, `tp_positions.txt` |

## Design checks

| Check | Result |
|---|---|
| ERC | 0 errors, 0 warnings |
| DRC, JLCPCB 2-layer rules | 0 errors, 0 unconnected, 0 parity. 104 silk-proximity notes, none on a pad |
| DRC, Aisler 2-layer 70 um rules | 0 errors, 0 warnings |
| Nets against wiring rev C | 18 nets compared, 0 differences |
| Raw copper trace | 0 shorts, 0 opens, only the intended 5 V bridge ties |
| Range-sensor lead through the r2 frame | 76.7 mm longest, against the 80 mm limit (calc) |
| Plug walk | 16 insertions, 0 unsafe, 2 stated risks with a live MaixCAM |
| Mechanical | Bank, tail posts and webs, duct gap, plug spacing, via gaps, range pads, silk, fiducials and land patterns: 30 of 30 |
| Ground and VBAT pours, pad and via gaps, printed names, credit | Pass |

These are design checks. None of them tests hardware.

## Simulated results (sim), ngspice and LTspice within 0.8 %, except the 30 ns edge (6 %, time-step dependent)

| Circuit | Result |
|---|---|
| c6 fuses | 12 A per fuse at the 24 A limit. With two packs a 1 mOhm short opens a 20 A fuse in 17 to 33 ms and a 20 mOhm short in 249 to 914 ms, from the published average curve |
| c7 bank, 880 uF | At 24 A: drifting clocks 2.29 A per capacitor, 60 to 84 % of rating. Locked 4.72 A, 124 to 173 %. Pads no lower than 2.88 V at a 3.60 V cell and 2.58 V at 3.30 V |
| c7b peak bus | Full 4.35 V cell, braking at 24 A: capacitors 4.67 V (4.88 V with one fuse open) against 6.3 V. Matrix pads 5.04 V averaged over 1 us, 5.87 to 6.22 V on the 30 ns edge, whose limit is unpublished |
| c8 5 V feeds | The MaixCAM reaches 4.40 V at a Matrix set point of 4.978 V. At 4.97 V it is 8 mV under, at 5.00 V it is 23 mV over |
| c9 I2C | Lead modelled at 90 mm (76.7 mm routed). Rise 15 to 40 ns against 120 ns. Lowest level +0.20 V against -0.5 V |

Copper from the finished layout (calc), still air, no prop wash, 25 C room: hover 56 C at the hottest point, a 10 s
two-pack burst at 24 A 82 C on 35 um copper and 64 C on 70 um.

## Limits to know about

- **One current limit: 6 A per motor, 24 A total.** The 28 A mode is gone. `docs/deploy/MOTOR_TEST.md` proves it on the stand.
- **Battery limits, as the firmware has them:** throttle cap at **3.30 V**, committed landing at **3.15 V**, both **loaded volts** at the
  flight controller. The Matrix regulator's real stop voltage is not published: a bench step (`bringup.md` section 8) finds it, and
  **the firmware thresholds must be set from it before flight**.
- **Capacitor placement.** EasyEDA has no footprint for C2161568, so check polarity and rotation in JLC's placement preview.
- **One-pack flight is prohibited in rev A.** If a fuse opens in flight, land at once.
- **Resistive faults may not clear.** With two packs, a fault from about 40 mOhm at a 3.40 V cell and 55 mOhm at 4.35 V may not
  open within about 100 s, at up to about 220 W (sim). The fuses protect against hard shorts: two-pack clearing is 17 to 33 ms
  for a 1 mOhm short and 249 to 914 ms for 20 mOhm (sim).
- **Burst limit, set by heat.** No continuous burst over 10 s, **even with drifting ESC clocks**.
- **The 5 V margin depends on an unpublished set point.** Bring-up measures the MaixCAM pin under real load at a 3.30 V cell.
- **Ground returns only through BAT-.** The UART reference can bounce by about 0.62 V nominal at 24 A, up to about 1.1 V on inputs with
  unmeasured thresholds (sim, est lead). Bring-up tests it at real current on the tethered stand and passes on `fc_rx.dropped()`.
  C5, an unfitted 220 pF site, is the first remedy.
- **The XIAO fits turned 180 degrees**, which puts D6 on 5V_XIAO. Follow the USB arrow and the check before first power.
- **A MaixCAM on its own USB** must not be plugged into FLOW, or into FC with JP2 closed: its 5 V would join the rail with no diode.
- **Range module:** accept only 3.0 to 3.6 V IOVDD, or fit a level shifter.
- **No reverse-polarity protection.** Meter every hand-made lead before mating.

## Build figures

| Item | Value |
|---|---|
| Hand joints | **25** with default route A. **37** if the 4 A motor-contact bench check fails |
| Aircraft mass, JLCPCB 0.8 mm, 35 um | 128.57 g (est), 1.43 g under the 130 g limit |
| Aircraft mass, Aisler 0.8 mm, 70 um | 129.07 g (est), 0.93 g under |
| Aircraft mass at 1.6 mm | 130.71 g (est), **0.71 g over** |
| Added cost through JLCPCB | GBP 43.03 central, 39.03 to 52.78 (est). No live quote. **Not final until JLCPCB answers the body-to-edge, rails and fiducial question** |

## Defaults used, still open

1. Two packs.
2. Motor contacts, route A: 25 joints, with its 4 A bench check still required.
3. Header-fitted XIAO, seller not settled.
4. Maker not settled. JLCPCB declined this aircraft's earlier board in writing on 2 October 2026. Aisler's 0.8 mm 2-layer
   stackup (70 um, ENIG) was posted on 4 February 2026, but its portfolio page still lists 2-layer at 1.6 mm only.

## Confirm before pressing order

1. A maker's written agreement, in one message that also asks about body to edge, rails and fiducials (`docs/fab.md`).
2. Motor plug is JST1.25 3-pin, the lead reaches, and the 4 A contact check is done.
3. The real Matrix: outline, BAT, 5V, GND and UART pads, antenna type and exit, factory lead gauge and length.
4. Which UART is free. The CLI file and the listing disagree.
5. XIAO 102010634: seller, pin length and plastic height against the 8.5 mm socket, and the pin map.
6. Socket C55218898 footprint and retention. C51940130 mouth direction.
7. Four 28 AWG range wires, 80 mm or less, soldered at both ends.
8. Western socket Samtec SSM-107-L-SV land pattern, if the western route is used. It is not confirmed.
9. A30 gender against the pack, wire gauge, stock and a maker's rating.
10. Live quote and stock on the day. Two boards need 8 of C2161568, which read 546 on 23 November.
11. MaixCAM Lite pin positions, 3901-L0X pads and idle TX, VL53L5CX pad order, LPn state, and IOVDD of 3.0 to 3.6 V.
12. Weigh the MaixCAM and packs. The mass margin is smaller than their uncertainty.
13. Diode and capacitor polarity in the maker's placement preview. D1 and D2 number their pins in opposite ways.

## What the frame must provide

Four posts on the 25.5 mm Matrix pattern and two tail posts at H5 (-10.7, 48.2) and H6 (10.7, 48.2), with the Matrix posts cut
0.8 mm shorter. **6.1 mm** clear over the power zone and 16.0 mm over the XIAO zone. A retainer across the XIAO at H5 and H6.
**The H5 and H6 posts must be non-conductive, and must be checked against the J6 and J3 solder fillets on the printed part.**
Access to USB-C near Y 51.5 and an exit for the three plug leads at the Y 56.8 edge. A route for the four range wires from the
pads at X 14.0, Y 16 to 22, 80 mm or less. Tie holes T3 (13.6, 24.05) and T4 (13.4, 27.1) moved toward the tail. A clear path
for the ELRS antenna over the open fork, with no pack, lead or tall part within 15 mm of it.
