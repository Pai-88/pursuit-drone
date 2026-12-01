# Rev E: a plain rectangular flight-controller board, built outside China (2026-10-03)

> Archived PCB airframe, not the current aircraft. Files: [archive/pcb_airframe](../../archive/pcb_airframe).

**Why.** JLCPCB cancelled rev D on 2026-10-02: "drone-related sensitive information", drone
applications under "stricter regulatory oversight". Rev E is made openly, as a drone board, by a maker
outside China (UK: PCB Train / Newbury Electronics; EU: Aisler, Eurocircuits). Those makers price by
the board's bounding box, and rev D's 91.9 mm square was GBP 75.71 a board at PCB Train before any
assembly. So the PCB stops being the airframe: the motors move onto 3D-printed arms.

**Status: designed and gated on paper. Not ordered, not built, not tested.**

## What changed against rev D
| | rev D | rev E |
| --- | --- | --- |
| outline | PCB frame, 91.9 mm square bounding box, motor rings | rounded square 64.5 x 64.5 mm (rev E.1, 2026-10-19; rev E was 57 x 64.5), no motor holes |
| motors | press-fit into board rings | in printed arms; leads to MT1-MT4 pads in the board corners |
| motor stages | out along the arms | same diagonal layout, flyback 1 mm in, motor pads from radial 39.5 to 35.0 |
| MT pads | | turned 180: "+"/"-" print outboard; pad 1 (VBAT) at arm perp -1.27 |
| boost U3 | Natlinear LN2220PAR (LCSC only) + D5 Schottky | TI TPS61023DRLR, synchronous, no D5 |
| inductor L1 | Changjiang 4.7 uH 4x4 (LCSC only) | Wurth 74438335010, 1.0 uH, 3x3x1.5 |
| +5V setpoint | 4.60 V (0.600 V ref) | 4.56 V (0.595 V ref), same 100k/15k |
| frame holes | 8 motor zip-tie holes | 4 x 3.2 mm for M3 nylon screws into the printed frame |
| LED1 | arm tip | inboard on arm 2's LED lane, turned 180 |
| parts files | JLCPCB BOM/CPL (LCSC) | + BOM_MPN.csv and PICK_PLACE.csv for a Western maker |

Everything else (centre plate, IMU, I2C, +3V3, test points, P-FET, XT30, ToF header, firmware pins)
is rev D unchanged. The firmware needs no change: same pins, same nets.

## TPS61023 (TI SLVSF14B, Aug 2020, read pp1-10)
Pins 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 VOUT. VREF 0.595 V (0.580-0.610). Runs down to 0.5 V in once
started; UVLO 1.8 V rising (motors are off at power-up). 3.7 A typ / 2.7 A min valley limit.
Synchronous, so with USB holding VOUT above the 4.56 V target it stops switching and the high-side
PMOS is off: USB cannot reach the pack, which was D5's job. L 0.37-2.9 uH effective, Cout >= 4 uF
effective. At 3.0 V in, Eq. 1 gives >1.5 A out against a ~0.45 A load.

## Power path, simulated (sim/reve_powerpath.cir, ngspice, 2026-10-03)
Boost as a constant-power load at a conservative 90 % (2.78 W in), the calibrated motor load:
| pack (rest) | path | V at hover (69 %) | V at full throttle (95 %) |
| --- | --- | --- | --- |
| 4.24 V full | 0.054 ohm | 3.81 | 3.68 |
| 4.24 V full | 0.074 ohm | 3.67 | 3.50 |
| 4.24 V full | 0.10 ohm (budget) | 3.50 | 3.29 |
| 3.70 V mid | 0.054 ohm | 3.31 | 3.20 |
| 3.70 V mid | 0.074 ohm | 3.19 | 3.04 |
| 3.70 V mid | 0.10 ohm (budget) | 3.03 | 2.85 |
Worst case 2.85 V against the boost's 0.5 V running floor. The LTspice batch run hung (the known
Wine issue), so this was run with ngspice directly.

## Gates on the generated board (make board, 2026-10-03)
| check | result |
| --- | --- |
| placement (check_place, real rectangle) | 0 violations; LED1 1.18 mm from the edge (warning, a JLCPCB-only yield rule) |
| ERC | 0 |
| DRC, all severities | 0 violations, 0 unconnected |
| Aisler 4-layer rules on a scratch copy (125/125 um, via 0.25-0.45, rings) | 0 violations |
| independent LVS, pads vs design.py | 146 pads, 0 mismatches |
| pour islands, GND and VBAT plane continuity | PASS |
| preflight | 0 failures, 0 warnings |

## Parts sourcing (stock read 2026-10-03)
Every assembled part has a Western MPN in gerbers/BOM_MPN.csv. Watch-outs:
- **ICM-42688-P**: Mouser 0, DigiKey 0 (5,000 due Jan 2027), **Farnell UK 1,381**. Tell the maker.
- **AON7407 / AO3400A**: DigiKey (Mouser does not list them).
- **L1 is 74438335010**, the 3015 size. 74438357010 is the 4.1 mm MAPI 4030 and does not fit.
- C14/C15 are 16 V parts on purpose: a 6.3 V 0805 keeps too little capacitance at 4.6 V.

## Still to do before ordering
1. Printed frame: arms holding the 8520 motors at the old 100 mm wheelbase, the board on four M3
   nylon screws, the pack cradle and camera mount (pursuit_printed).
2. A live quote with these files (PCB Train account exists; Aisler).
3. Weight: the board loses about 4 g of arm FR4; the printed arms add it back. Re-run the T:W budget.

## Rev E.1: square outline (2026-10-19)
A square outline was requested. The nose edge is fixed by the USB-C overhang and the tail edge by the rear
power bay, so the square is made by widening x from +/-28.5 to +/-32.25 mm: 64.5 x 64.5 mm, corners
R2. Nothing moves; the extra 3.75 mm each side is where the printed frame's rails sit. The edge
brand silk moved out with the edge (2.5 mm in) and now reads "Designed by Paing" in full.

| check (make board, 2026-10-19) | result |
| --- | --- |
| placement, edge, back-side gates | 0 violations, 0 warnings (the LED1 edge warning is gone) |
| ERC | 0 |
| DRC, JLCPCB 4-layer rules, all severities | 0 violations, 0 unconnected |
| DRC, Aisler 4-layer rules (~/hw/drc/AISLER_4L.kicad_dru, scratch copy; values re-read from Aisler's rules page 2026-10-19: 125/125 um, edge 0.3, NPTH gap 0.25, via 0.25 to 0.45 ring 0.1, PTH 0.5 to 5.6 ring 0.3, drill gap 0.3) | 0 violations, 0 unconnected; rule file proved live: clearance tightened to 0.5 mm gives 506. Silk-to-pad is not enforced: KiCad flags 199 outline-over-aperture hits and Aisler trim silk at mask openings themselves |
| netlist parity, pour islands, GND + VBAT plane continuity | PASS |
| preflight | 0 failures, 0 warnings, CLEAR TO ORDER |

Aisler read the parts list out of the .kicad_pcb and auto-assign on a 100 % match of a footprint field
named `MPN` (community.aisler.net/t/kicad/88), so gen_pcb now writes hidden `MPN` + `Manufacturer` fields
on every machine-placed footprint (41 placements, same table as BOM_MPN.csv, asserted equal) and flags
the 13 hand-fitted or pads-only footprints exclude-from-BOM. The per-line checking sheet for their BOM
tool is `~/Documents/pcb_order_rev_e/BOM_MATCH_SHEET.md`.

Edge.Cuts measured from the saved board: 64.50 x 64.50 mm. Aisler's public calculator (2026-10-19): 3 boards,
4 layer, 1.6 mm, ENIG, 35 um, Budget service = EUR 36.01 incl. 19 % VAT (EUR 12.00 a board), dispatch in 10
business days, shipping free. Assembly is quoted after upload. Upload package:
`~/Documents/pcb_order_rev_e/` (the 57 x 64.5 files are kept in `superseded_57x64.5_20261003/`).

## Rev E.1 IMU: ICM-42686-P instead of ICM-42688-P (2026-10-19)
At Aisler's BOM step the ICM-42688-P was out of stock at every distributor they read; DigiKey quotes Jan 2027
and Farnell UK, which had 1,381 on 3 Oct, now quotes 19 Nov 2027. Genuine parts exist only at LCSC (C1850418,
USD 20.83). The wide-range sibling was chosen, **ICM-42686-P** (Mouser 44 pcs, USD 6.24; Aisler EUR 4.83 net).
- Same 2.5 x 3 x 0.91 mm LGA-14; Zephyr's icm4268x driver handles both as variants of one register map.
- WHO_AM_I 0x44 (42688-P: 0x47). FS_SEL table is one step wider: FS_SEL 0 = +/-4000 dps / +/-32 g.
- Firmware: `src/icm42688_part.h` accepts either WHO_AM_I and picks FS_SEL 1 on the 42686 so both parts run
  at +/-2000 dps and +/-16 g, i.e. identical LSB scaling; `test/test_imu_part` pins the three facts.
  137 host tests pass, the ESP32-S3 build is unchanged in size.
- Noise: 5.3 vs 2.8 mdps/rtHz gyro, 70 ug/rtHz accel on both. Below the motor vibration floor at 1 kHz.
- not yet checked against the 42686-P datasheet itself (DS-000639 v1.0 sits behind TDK's free login):
  the pin-for-pin identity rests on the package and family evidence. Anyone with a TDK login: confirm
  pin table 1 = AP_SDO/AD0, 4 = INT1, 5 = VDDIO, 6 = GND, 7 = RESV-to-GND, 8 = VDD, 9 = INT2/FSYNC,
  12 = AP_CS, 13 = AP_SCL, 14 = AP_SDA before the first power-up.
