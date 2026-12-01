# Copper results: PURSUIT-1 carrier, rev A

Design calculation from the finished copper. Nothing has been built or measured.

Board 1445.4 mm2. Copper 733.6 mm2 top, 855.1 mm2 bottom (calc).

| Item | Mass |
|---|---|
| Laminate at 0.8 mm (est, 1.85 g/cm3) | 2.14 g |
| Copper at 35 um | 0.50 g |
| Copper at 70 um | 1.00 g, so +0.50 g against 35 um |
| Laminate at 1.6 mm instead of 0.8 mm | +2.14 g |

## Battery path

Rise is above room air, in still air with no prop wash, and leaves out heat from the Matrix. Hover is the steady state. Each burst starts from hover and lasts 10 s (est). Fuse loss uses the higher 2.3 mOhm part.

| Copper | Case | Total A | Copper mOhm | Copper W | Fuses W | Capacitors W | Peak rise K | Capacitor pad rise K | Seconds to 105 C at a capacitor | Peak at (x, y) mm |
|---|---|---|---|---|---|---|---|---|---|---|
| JLCPCB, 35 um | Hover, two packs | 8.7 | 1.61 | 0.12 | 0.09 | 0.35 | 30 | 30 | - | (-1.7, 20.5) |
| JLCPCB, 35 um | Burst, two packs | 24.0 | 1.61 | 0.93 | 0.66 | 0.88 | 53 | 52 | 36.0 | (-1.3, 18.1) |
| JLCPCB, 35 um | Burst, one fuse open | 24.0 | 2.89 | 1.66 | 1.32 | 0.95 | 95 | 88 | 8.0 | (-11.7, 19.7) |
| Aisler, 70 um | Hover, two packs | 8.7 | 0.80 | 0.06 | 0.09 | 0.35 | 24 | 24 | - | (-1.9, 20.7) |
| Aisler, 70 um | Burst, two packs | 24.0 | 0.80 | 0.46 | 0.66 | 0.88 | 38 | 38 | over 60 | (-10.9, 19.9) |
| Aisler, 70 um | Burst, one fuse open | 24.0 | 1.45 | 0.83 | 1.32 | 0.95 | 63 | 58 | 26.2 | (-12.1, 19.7) |

Copper mOhm is copper loss divided by total current squared, with both the battery and ground sides counted. The circuit decks in `sim/electrical/carrier` use the 35 um values, raised 25 % for hot copper.
