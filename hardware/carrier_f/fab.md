# Fab settings: PURSUIT-1 carrier, rev F

Design release, not manufactured. Nothing has been uploaded or ordered.

**Release f (1 December 2026): the outline is 30.0 x 46.8 mm, no fork, no slots. JLCPCB's reported yes was for release e's outline, so `docs/deploy/JLC_MESSAGE_F.txt`
goes first. T1 to T4 are 1.152 mm non-plated with 0.148 mm mask expansion, JLC's tooling hole. Order options: Confirm parts placement yes, Confirm production file yes,
tooling holes T1 and T4, add no others, no rails or tabs. Where a line below gives a slot, a Y 15.0 limit or 71.8 mm, it is release e's.**

The owner reports JLCPCB's written yes to all five questions, 30 November 2026; the text is the owner's to file here. Not ordered.

JLCPCB refused this aircraft's earlier drone board in writing on 2 October 2026, so its written
agreement comes first (spec section 2, D1). The design is the same for either maker and is described plainly to both.
Never rename, reshape, split or strip the design to pass any screening.

## The D1 question to JLCPCB, in one message

Ask all of this before paying for anything:

1. "A power and connector carrier board for a 130 g indoor research quadcopter: capacitors, fuses, sockets and connectors,
   no radio or flight controller on it. Will you make and assemble it?"
2. Body to edge: the SH connector bodies are 1.45 mm from the Y 56.8 board edge and 1.5 mm from the side edges (courtyards 1.3 and 1.0 mm), and Q10's body is 0.55 mm from the X -12.0 side edge
   (0.53 mm at its largest tolerance), against JLC's 2.5 mm. Is that
   accepted for assembly of single boards without rails?
3. Rails: the board has none. If you require rails or tabs, say where and what they cost. **Any tab must stay away from the duct-critical corners
   at (+/-12.5, 46.8)**, where the outline is 1.13 mm from the duct wall (r3 body, calc).
4. Fiducials: the board has three on the top side (1.0 mm dot, 2.0 mm opening) at (10.60, 28.50), (-13.75, 25.70) and
   (-3.00, 48.48). JLC's pages say Economic PCBA does not need them.
5. Any placement or handling fee beyond the quote's own lines.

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

Single board at both makers. No edge rails. No tabs. `panel/` holds a V-scored 1-up panel as an **optional study, not part of the order**: JLC does not support
V-cut with Economic PCBA, reads V-cut lines from the outline layer, and asks for 5 mm connecting edges at 0.8 mm, while the tines are 4.5 mm
(`studies/rev_e_panel_study/panel_checks.md` fails on that row). A panel for Economic PCBA would need mouse bites to JLC's guide (0.6 mm holes, 5 to 8 per set, two sets a side). The V-score depanel
step applies only if that panel is ever ordered. Aisler builds the bare board. No impedance control. No castellations.

## Stated waivers

Distances measured on the release e board with KiCad's own pad, track and pour shapes (calc). Web is hole edge to board edge.

| Item | Rule | Actual, hole | Why |
|---|---|---|---|
| T1 (-13.60, 19.40) | VBAT and PACK copper 1.0 mm from holes | 0.50 mm to the F1.1 pad, 0.62 mm to the PACK1 track, web 0.80 mm | No compliant site on the -X side: the strip beside F1.1 is 2.5 mm wide and needs 3.0 mm |
| T2 (-13.60, 23.20) | same | 0.84 mm to the F1.2 pad, 1.00 mm to the VBAT pour, web 0.80 mm | One site exists at (-13.60, 22.50), not used: the T1 to T2 pitch would drop from 3.8 to 3.1 mm and the body is built around the holes |
| T3 (13.60, 24.05) | same | 0.51 mm to the F2.2 pad, 1.00 mm to the VBAT pour, web 0.80 mm | No compliant site on the +X side: the range pads and FID1 close every position |
| T4 (13.40, 27.10) | same | 0.56 mm to the F2.2 pad, 0.96 mm to the VBAT pour, web **0.46 mm** (release e figure, the hole is 0.048 mm smaller now) | Same. The 0.46 mm web is at the 45 degree edge: do not pull its tie hard |

The 1.0 mm figure is this board's own margin. The fab minimum is 0.20 mm NPTH to track at JLCPCB and 0.25 mm at Aisler, and the ties
are nylon, so the waivers stand. The `constraints.kicad_dru` check reports exactly these four holes.

DRC against the JLCPCB file lists 139 silk notes (release d listed 104; release e adds the capacitor polarity marks): printed text or lines within 0.1 mm of copper under the solder mask. None
touches a pad, and KiCad reports no silk clipped by mask. The Aisler file reports none.

## Copper and mass by maker

| Build | Board copper | Aircraft mass, 124.8 g basis | CAD basis |
|---|---|---|---|
| JLCPCB, 0.8 mm, 35 um | 1.61 mOhm two packs (calc) | 128.59 g (est); r5 basis 128.42 g (est) | 127.23 g |
| Aisler, 0.8 mm, 70 um | 0.80 mOhm (calc) | 129.10 g, 0.90 g margin (est) | 127.74 g |
| Any maker at 1.6 mm, 35 um | 1.61 mOhm | 130.73 g, **0.73 g over the 130 g limit** (est) | 129.37 g |

Release e: copper about 0 against release d, C5 +0.006 g, the MaixCAM feed parts +0.014 g (est), so the aircraft figure moves by +0.02 g.

Full tables are in `copper_results.md`.

## Bank capacitor

C1 to C4 are Chemi-Con APXF6R3ARA331MF61G, C133476, 330 uF 6.3 V, D6.3 x 5.8, F61, back in stock (live 29 November 2026: 803 at JLC).
It is the part the 220 uF C2161568 replaced on 23 November, and it has an EasyEDA footprint (JLC live, 29 November). Two boards need 8.
The land is the same F61 land as C2161568, and C2161568 stays the fallback. JLC's library footprint for this F61 case,
**CAP-SMD_BD6.3-L6.6-W6.6-FD** (on C133476 and C190067), has pad 1 positive at -X at 0 degrees, the same as the board's footprint,
so the CPL rotation offset is 0: C1 180, C2 0, C3 180, C4 0 (verified, fab study). Silk: 6.6 mm body outline with two 45 degree
chamfers on the + side, "+" and "-" marks; F.Fab: full chamfered outline, band line and signs. The black band must face the outer edge on
every capacitor. Panasonic 6SVPE220M, C190067, is listed as an **unverified** second source: its land and height have not been
checked against this board.

## Parts with no second source

The primary fuse, socket, 4-pin header, diode, PNP transistors and resistors are sold through LCSC or JLC. Every one has a western
alternative in `bom/BOM_portable.csv`.

| Part | Western alternative | Status |
|---|---|---|
| Fuse 20 A, JFC2410-2200TS | Bel 0ACA-9200-TE | In stock at Mouser and DigiKey. 2.3 mOhm, 210 A2s against 1.88 mOhm, 394 A2s |
| Socket, SHOU HAN | Samtec SSM-107-L-SV | Land pattern not confirmed |
| SH 4-pin, XYECONN | JST SM04B-SRSS-TB | Same land |

## Changes from the original spec

| Item | Spec | Board | Why |
|---|---|---|---|
| Via pad | 0.60 mm | 0.70 mm | Aisler's 70 um rule needs a 0.175 mm ring |
| Socket group (X, R, D1, F3, F5) | Y as listed | 0.9 mm toward +Y | A 6.8 mm capacitor plate clears C1 and the socket |
| D1 | Anode toward -X | Cathode toward -X | Its cathode then faces its load on the X1 side |
| D2 | Schottky | Removed. Q10, Q11, Q12, R10 680 ohm, R11 3.3k: ideal diode | MaixCAM pin 4.443 V lowest with the 24 A ground bounce at a 7.5 nH lead, 4.424 V at 15 nH (LTspice standard.bjt 2N3906 (NXP, TR 250 ns)), against 4.11 V with the DSL34 (sim, c13) |
| H5, H6 | (+/-10.2, 48.6) | (+/-10.7, 48.2) | Room for an M1.4 post with two 0.8 mm walls and a 1.0 mm web to the edge |
| Plug row | Four 4-pin at Y 52.80 | Three 4-pin at X -8, 0, 8, Y 52.40 | The range sensor is soldered to four wire pads. 7.0 mm plugs fit side by side with 1.0 mm between them |
| Range sensor | Plug J7 | Wire pads GND (square), 3V3, SDA, SCL at X 14.0, Y 16.15 to 22.15, 0.7 mm drill, 1.4 mm pad | Owner decision 23 November. Longest lead 76.7 mm against the 80 mm limit |
| Bank | 4 x 330 uF | 4 x 330 uF, C133476 (release d fitted 4 x 220 uF, C2161568, because the 330 uF part read 0 at JLC on 23 November) | 803 in stock on 29 November |
| Tail | +/-14.4 to Y 56.5 | +/-12.0 to Y 46, +/-12.5 from Y 46.8, to Y 56.8 | Narrower with J7 gone. Duct gap 1.48 mm |
| GND_L link and pad | Present | Removed | Ground returns through BAT- |
| Fuses | 25 A | 20 A | Faster clearing |
| F4 | (-2.60, 41.90) | (-11.60, 27.50), bridge 0.7 mm wide | In the MaixCAM feed, ahead of Q10 |
| F5 | (2.60, 42.10) | (0.62, 45.75), turned 270 | Sits on the 5 V via in the centre channel |
| JP2 | (3.55, 48.40) | (2.95, 48.25) | Clear of the new plug row |
| C5 | None | 220 pF fitted, 0603 at (3.75, 43.00), XIAO_RX_FC to GND | Filters the UART ground bounce with R1 |
| VBAT band | Y 22.2 to 26.8, X to 12.5 | Y 22.2 to 26.5, X to 12.0 | Keeps 1.0 mm from the T holes and edge |
| PACK tracks | 3.0 mm | 2.8 mm | Keeps 1.0 mm from the edge beside the fuse |
| 5V_IN strip | 9 mOhm or less | 3.82 mOhm to Q10 with F4's bridge, 18 to 22 mOhm to F5 and F3 (calc) | Routed around the signal runs. Included in c8 and c12 |
| Capacitor ground vias | 0.3 / 0.6 mm at Y 19.9, 29.1 | 0.3 / 0.7 mm at Y 19.65, 29.35, pitch 0.82 | Hole spacing for both makers |
| Test pads | Grid at X +/-6 | Beside their nets, listed in `tp_positions.txt` | The grid sat on other nets' copper |
| Top pour | None on the tail | GND on F.Cu for Y over 31.5 | Return path under the signal leads |
| Pack pad silk | P1+, P1-, P2-, P2+ | 1+, 1-, 2-, 2+ | Fit at 1.0 mm text beside the pads |
| Fiducials | None | Three on the top side | Assembly reference |
