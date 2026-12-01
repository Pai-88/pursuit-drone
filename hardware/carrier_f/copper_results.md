# Copper results: PURSUIT-1 carrier, rev F

Design calculation from the finished copper. Nothing has been built or measured.

Board 1182.9 mm2. Copper 773.2 mm2 top, 938.6 mm2 bottom (calc).

| Item | Mass |
|---|---|
| Laminate at 0.8 mm (est, 1.85 g/cm3) | 1.75 g |
| Copper at 35 um | 0.54 g |
| Copper at 70 um | 1.07 g, so +0.54 g against 35 um |
| Laminate at 1.6 mm instead of 0.8 mm | +1.75 g |

## Battery path

Rise is above room air, in still air with no prop wash, and leaves out heat from the Matrix. Hover is the steady state. Each burst starts from hover and lasts 10 s (est). Fuse loss uses the higher 2.3 mOhm part.

| Copper | Case | Total A | Copper mOhm | Copper W | Fuses W | Capacitors W | Peak rise K | Capacitor pad rise K | Seconds to 105 C at a capacitor | Peak at (x, y) mm |
|---|---|---|---|---|---|---|---|---|---|---|
| JLCPCB, 35 um | Hover, two packs | 8.7 | 1.74 | 0.13 | 0.09 | 0.35 | 31 | 31 | - | (1.5, 19.9) |
| JLCPCB, 35 um | Burst, two packs | 24.0 | 1.74 | 1.00 | 0.66 | 0.88 | 51 | 50 | 37.2 | (2.1, 14.3) |
| JLCPCB, 35 um | Burst, one fuse open | 24.0 | 2.51 | 1.45 | 1.32 | 0.95 | 86 | 78 | 10.8 | (-11.9, 19.9) |
| Aisler, 70 um | Hover, two packs | 8.7 | 0.87 | 0.07 | 0.09 | 0.35 | 25 | 25 | - | (1.3, 20.1) |
| Aisler, 70 um | Burst, two packs | 24.0 | 0.87 | 0.50 | 0.66 | 0.88 | 38 | 37 | over 60 | (11.7, 19.9) |
| Aisler, 70 um | Burst, one fuse open | 24.0 | 1.26 | 0.72 | 1.32 | 0.95 | 58 | 53 | 33.0 | (-11.9, 20.1) |

Copper mOhm is copper loss divided by total current squared, with both the battery and ground sides counted. The circuit decks in `sim/electrical/carrier` use the 35 um values, raised 25 % for hot copper.
