# Fab settings: PURSUIT-1 carrier, rev A

Design release, not manufactured. Nothing has been uploaded or ordered.

The maker is not settled. JLCPCB refused this aircraft's earlier drone board in writing on 2 October 2026, so its written
agreement comes first (spec section 2, D1). The design is the same for either maker and is described plainly to both.
Never rename, reshape, split or strip the design to pass any screening.

## The D1 question to JLCPCB, in one message

Ask all of this before paying for anything:

1. "A power and connector carrier board for a 130 g indoor research quadcopter: capacitors, fuses, sockets and connectors,
   no radio or flight controller on it. Will you make and assemble it?"
2. Body to edge: the SH connector courtyards sit 1.3 mm from the Y 56.8 board edge and 1.0 mm from the side edges. Is that
   accepted for assembly without rails?
3. Rails: the board has none. If you require rails or tabs, say where. **Any tab must stay away from the duct-critical corners
   at (+/-12.5, 46.8)**, where the outline is 1.48 mm from the duct wall.
4. Fiducials: the board has three on the top side (1.0 mm dot, 2.0 mm opening) at (10.60, 28.50), (-13.75, 25.70) and
   (-3.00, 48.48). Are they enough?

If the answer is no, stop and do not resubmit. **The cost in this release is an estimate and is not final until JLCPCB has
answered these questions**: rails, tabs or a different assembly class would change it.

| Item | JLCPCB route | Aisler route |
|---|---|---|
| Layers | 2 | 2 |
| Thickness | 0.8 mm | 0.8 mm, 2-layer stackup posted 4 Feb 2026. Confirm on the quote: the portfolio page still lists 2-layer at 1.6 mm only |
| Copper | 1 oz (35 um) | 70 um: the only copper Aisler's 0.8 mm 2-layer stackup names |
| Finish | HASL with lead | ENIG: required by Aisler at 0.8 mm to limit warping |
| Mask, silk | Green, white | Aisler default |
| Quantity | 5 bare, 2 assembled | 3 bare (Aisler sells in threes), assembly quoted after upload |
| Assembly | Economic PCBA, top side | Aisler assembly, parts by MPN |
| Rules file | `~/hw/drc/JLCPCB.kicad_dru` | `aisler/AISLER_2L_70um.kicad_dru` |

No edge rails. No tabs. No impedance control. No castellations.

## Stated waivers

| Item | Rule | Actual | Why |
|---|---|---|---|
| F1 pads to T1, T2 | VBAT and PACK copper 1.0 mm from holes | 0.50 mm, 0.76 mm (calc) | Set by the fuse and tie positions. Fab minimum is 0.25 mm |
| F2 output pad to T3, T4 | same | 0.50 mm, 0.48 mm (calc) | T3 and T4 moved toward the tail to clear the range pads. Fab minimum is 0.25 mm |

DRC against the JLCPCB file lists 104 silk notes: printed text or lines within 0.1 mm of copper under the solder mask. None
touches a pad, and KiCad reports no silk clipped by mask. The Aisler file reports none.

## Copper and mass by maker

| Build | Board copper | Aircraft mass, 124.8 g basis | CAD basis |
|---|---|---|---|
| JLCPCB, 0.8 mm, 35 um | 1.82 mOhm two packs (calc) | 128.57 g (est) | 127.21 g |
| Aisler, 0.8 mm, 70 um | 0.91 mOhm (calc) | 129.07 g, 0.93 g margin (est) | 127.71 g |
| Any maker at 1.6 mm, 35 um | 1.82 mOhm | 130.71 g, **0.71 g over the 130 g limit** (est) | 129.35 g |

Full tables are in `copper_results.md`.

## Bank capacitor

C1 to C4 are Chemi-Con APXF6R3ARA221MF61G, C2161568, 220 uF, which read 546 in stock at JLC at 11:03 UTC on 23 November. The same part
showed 1,073 at Mouser and 577 at DigiKey the same morning. **EasyEDA has no footprint for C2161568, so check polarity and rotation in
JLC's placement preview before paying.** The band must face the outer edge on every capacitor. Panasonic 6SVPE220M, C190067, D6.3 x
L5.9, is listed as an **unverified** second source: its land and height have not been checked against this board.

## Parts with no second source

The primary fuse, socket, 4-pin header, diodes and resistors are sold through LCSC or JLC. Every one has a western
alternative in `bom/BOM_portable.csv`.

| Part | Western alternative | Status |
|---|---|---|
| Fuse 20 A, JFC2410-2200TS | Bel 0ACA-9200-TE | In stock at Mouser and DigiKey. 2.3 mOhm, 210 A2s against 1.88 mOhm, 394 A2s |
| Socket, SHOU HAN | Samtec SSM-107-L-SV | Land pattern not confirmed |
| SH 4-pin, XYECONN | JST SM04B-SRSS-TB | Same land |

## Changes from the original spec

| Item | Spec | Board | Why |
|---|---|---|---|
| H1 to H4 slot length | 2.3 mm | 2.5 mm, on Edge.Cuts | Aisler requires a slot longer than 1.5 x its width, cut as outline |
| Via pad | 0.60 mm | 0.70 mm | Aisler's 70 um rule needs a 0.175 mm ring |
| Socket group (X, R, D, F3 to F5) | Y as listed | 0.9 mm toward +Y | A 6.8 mm capacitor plate clears C1 and the socket |
| D1, D2 | Anode toward -X | Cathode toward -X | Each cathode then faces its load on the X1 side |
| H5, H6 | (+/-10.2, 48.6) | (+/-10.7, 48.2) | Room for an M1.4 post with two 0.8 mm walls and a 1.0 mm web to the edge |
| Plug row | Four 4-pin at Y 52.80 | Three 4-pin at X -8, 0, 8, Y 52.40 | The range sensor is soldered to four wire pads. 7.0 mm plugs fit side by side with 1.0 mm between them |
| Range sensor | Plug J7 | Wire pads GND (square), 3V3, SDA, SCL at X 14.0, Y 16.15 to 22.15, 0.7 mm drill, 1.4 mm pad | Owner decision 23 November. Longest lead 76.7 mm against the 80 mm limit |
| Bank | 4 x 330 uF | 4 x 220 uF, APXF6R3ARA221MF61G | The 330 uF part read 0 at JLC on 23 November |
| Tail | +/-14.4 to Y 56.5 | +/-12.0 to Y 46, +/-12.5 from Y 46.8, to Y 56.8 | Narrower with J7 gone. Duct gap 1.48 mm |
| GND_L link and pad | Present | Removed | Ground returns through BAT- |
| Fuses | 25 A | 20 A | Faster clearing |
| F5 | (2.60, 42.10) | (0.62, 45.75), turned 270 | Sits on the 5 V via in the centre channel |
| JP2 | (3.55, 48.40) | (2.95, 48.25) | Clear of the new plug row |
| C5 | None | Not fitted, 0603 at (3.75, 43.00), XIAO_RX_FC to GND | 220 pF site if the UART test at real current fails |
| VBAT band | Y 22.2 to 26.8, X to 12.5 | Y 22.2 to 26.5, X to 12.0 | Keeps 1.0 mm from the T holes and edge |
| PACK tracks | 3.0 mm | 2.8 mm | Keeps 1.0 mm from the edge beside the fuse |
| 5V_IN strip | 9 mOhm or less | 20 to 24 mOhm to the three branches (calc) | Routed around the signal runs. Included in c8 |
| Capacitor ground vias | 0.3 / 0.6 mm at Y 19.9, 29.1 | 0.3 / 0.7 mm at Y 19.65, 29.35, pitch 0.82 | Hole spacing for both makers |
| Test pads | Grid at X +/-6 | Beside their nets, listed in `tp_positions.txt` | The grid sat on other nets' copper |
| Top pour | None on the tail | GND on F.Cu for Y over 31.5 | Return path under the signal leads |
| Pack pad silk | P1+, P1-, P2-, P2+ | 1+, 1-, 2-, 2+ | Fit at 1.0 mm text beside the pads |
| Fiducials | None | Three on the top side | Assembly reference |
