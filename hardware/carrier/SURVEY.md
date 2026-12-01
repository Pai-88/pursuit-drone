> Written before the FORK-1 specification. Its joint counts are the starting point, not the released board.

# PURSUIT-1 carrier board: parts survey

Read 22 November 2026. Nothing here is built, bought or measured.

Status of each fact:

- **MAKER**: read in the manufacturer's own document.
- **SHOP**: read on a shop's page. Shops copy each other and can be wrong.
- **INDEX**: seen only in a search result; the page itself refused a direct read (HTTP 429 or 403).
- **REPO**: fixed by this repository's firmware, wiring or CAD.
- **OPEN**: not confirmed. Design so a wrong guess does not kill the board.

Tags: (spec) published, (calc) arithmetic, (sim) simulation, (est) estimate.

## 1. Flight board: BetaFPV Matrix 1S 4IN1

| Fact | Value | Status | Source |
|---|---|---|---|
| Motor sockets | JST1.25, 3-pin (spec) | SHOP | [1] |
| Battery connector | BT2.0 (spec), 9 A continuous, 15 A burst (spec) | SHOP | [1], [2] |
| Mounting pattern | 25.5 x 25.5 mm (spec) | SHOP | [1] |
| Mass | 3.6 +/- 0.1 g without the battery connector, 4.6 +/- 0.1 g with it (spec) | SHOP | [1] |
| 5 V regulator | 5 V, 3 A (spec) | SHOP | [1] |
| UARTs on the 4IN1 | UART1 VTX, UART2 free, UART3 receiver, UART4 none (spec) | SHOP, INDEX | [1], [3] |
| In the box | Type-C to SH1.0 adapter, SH1.0 4-pin adapter cable, 4 x M1.2 x 4, 4 x M1.4 x 5, 4 dampers (spec) | SHOP | [1] |
| Outline | 29.5 mm (est, pattern + 2 x 2.0) | OPEN | `cad/frame_b/params.json` |
| Pad positions and pitch for BAT, 5V, GND, UART | No drawing or readable diagram found | OPEN | |
| Any plug for UART or 5 V | None found. The SH1.0 port is USB | OPEN | [1] |
| ELRS antenna | Probably a 31 mm enamelled wire soldered to the board (est), not U.FL. Pad and exit not known | OPEN | `docs/record/notes/rf_toolbox.md` section 2 |

**Conflict to settle.** `docs/deploy/betaflight_matrix1s.txt` sets `serial UART1` and says UART1 or UART4 is free. That
reading comes from the 5IN1 II. The 4IN1 listing gives UART1 to the VTX, UART2 free and UART4 none. The carrier does not
depend on which is right, but the wires land on different pads and the CLI line may need to change. Read `serial` and
the silk on the real board.

## 2. Motors: RCinpower GTS V3 1003 18000KV

| Fact | Value | Status | Source |
|---|---|---|---|
| Mass | 3.45 g with 5 cm wires (spec) | SHOP | [4] |
| Lead end | "solderless motor connector", type not named | SHOP | [5] |
| Plug is JST1.25 3-pin | Likely, stated by no shop | OPEN | [4], [5] |
| Lead reach | 50 mm lead against about 36 mm straight from a pod at 57 mm to a board corner (calc) | OPEN | `params.json` |

If the plug does not fit, the 12 motor joints come back and the total goes from 23 to 35.

## 3. Battery: GNB 1050 mAh 1S 60C LiHV

| Fact | Value | Status | Source |
|---|---|---|---|
| Mass | 21 g +/- 5 % (spec) | SHOP | [6] |
| Size | 9 x 18.5 x 65 mm without wires (spec) | SHOP | [6] |
| Discharge | 60C continuous, 120C burst (spec) | SHOP | [6] |
| Connector | A30, on a cable extension (spec) | SHOP | [6] |
| Price and stock | GBP 5.10 inc VAT, 4.95 each for 3 or more, in stock | SHOP | [6] |
| Lead gauge and length, internal resistance | Not published | OPEN | [6] |

## 4. A30 connector

| Fact | Value | Status | Source |
|---|---|---|---|
| Amass datasheet | **None found.** Amass's site lists XT, XL/LIFTF, LC and pin families, no A30 | MAKER (absence) | [7] |
| Origin | One shop article credits Flywoo. GNB sells it | SHOP | [8], [9] |
| Current | Up to 15 A continuous, -20 to 120 C (spec, GNB product listing) | INDEX | [9] |
| Current, second source | "over 15 amps", no test or source given | SHOP | [8] |
| Pulse rating | Not published | OPEN | |
| Contact resistance | 1.6 mOhm in one forum table, unverified (est) | INDEX | [10] |
| Footprint, PCB-mount version | Not found. Not stocked at JLC (live search, 0 results) | OPEN | |

## 5. XIAO ESP32-S3

| Fact | Value | Status | Source |
|---|---|---|---|
| Header-fitted version | Seeed 102010634. Loose-header version 113991114 | INDEX | [11] |
| JLC placement of the module | Not possible: the JLC entries (C9900...) are customer-consigned, stock 0 | MAKER (live JLC) | pcbparts |
| Fitted header pin length | Not published | OPEN | |
| Pins used | D1, D3, D4, D5, D8, D9, D10, 5V, GND, 3V3. D6 and D7 stay open. D2 is a strapping pin: nothing may pull it up | REPO | `main_companion.cpp`, `tof_hw.h` |

## 6. MaixCAM Lite

| Fact | Value | Status | Source |
|---|---|---|---|
| Header | 2 x 14-pin 2.54 mm, 800 mil spacing (spec, MaixCAM page; the Lite is not named) | MAKER | [12] |
| IO level | 3.3 V, never 5 V (spec) | MAKER | [13] |
| UART0 (A16, A17) | System log and default port: never wire it | MAKER, REPO | [13], `vision/maixcam/README.md` |
| Link UART | UART1, A19 TX, A18 RX, `/dev/ttyS1`, 460800 8N1 | REPO | `vision/maixcam/settings.py` |
| JST or other plug | None found | OPEN | [12] |
| Header fitted on the Lite, position of 5 V and GND | Not confirmed | OPEN | |

## 7. MATEK 3901-L0X

| Fact | Value | Status | Source |
|---|---|---|---|
| Size and mass | 36 x 12 mm (F051) or 36 x 13 mm (L051), about 2 g (spec) | MAKER | [14] |
| Supply | 4.5 to 5.5 V (spec) | MAKER | [14] |
| Link | UART, MSP, 115200 (spec) | MAKER | [14], [15] |
| In the box | The module only; no cable listed (spec) | MAKER | [14] |
| Plug or pads, pin order | Not stated. Assume solder pads | OPEN | |

## 8. VL53L5CX module

| Fact | Value | Status | Source |
|---|---|---|---|
| Ordered part | Unbranded AliExpress module, pads and pin order not read | OPEN | `docs/BOM.csv` |
| Plug-in alternatives | Adafruit 6503 (USD 19.95), SparkFun SEN-19013 (USD 25.95), SEN-18642 (USD 32.50), Pimoroni breakout: Qwiic or STEMMA QT | INDEX | [16] |
| Plug | 1 mm 4-pin JST, Qwiic (spec) | INDEX | [16] |
| I2C address | 0x29 in 7-bit form, 0x52 in 8-bit form: the same address, shops differ only in notation (calc) | INDEX | [16] |

## 9. Bulk capacitor: Panasonic EEFJX0J151RF

| Fact | Value | Status | Source |
|---|---|---|---|
| Rating | 150 uF, 6.3 V at 105 C, **5.0 V category voltage at 125 C** (spec) | MAKER | [17] |
| ESR and ripple | 15 mOhm at 100 kHz, 20 C; 5.1 A at 100 kHz, 45 C (spec) | MAKER | [17] |
| Ripple derating | x 1.0 to 45 C, **x 0.7 from 45 to 85 C, x 0.25 from 85 to 125 C** (spec) | MAKER | [17] |
| Each part, above 85 C | 1.28 A (calc). The drifting-clock hover needs 1.32 A (sim, POWER_FIXES case 19) | MAKER, REPO | [17] |
| Life | 3000 h at 125 C (spec) | MAKER | [17] |
| Size | 7.3 x 4.3 x 1.9 mm (spec) | MAKER | [17] |
| Use limits | A signed specification for aircraft equipment; check with Panasonic for excessive vibration and nearby heat sources (spec) | MAKER | [17] |
| Board rules | Insulated surface under the part; no flow or dip soldering; no simultaneous double-sided reflow (spec) | MAKER | [17] |
| **JLC stock** | **5, live. Two assembled boards need 8** | MAKER (live JLC) | C7182675 |
| DigiKey | 11,274 in stock; USD 3.96 each, 2.645 at 10 | SHOP (live) | 10-EEF-JX0J151RFCT-ND |
| KX or TX, 150 uF 6.3 V at JLC | None listed | MAKER (live JLC) | pcbparts |

JX does not remove the 85 C limit in POWER_FIXES: its ripple derating is the same as CX. It adds life at temperature.

## 10. JLC parts, live stock 22 November 2026, 22:40 to 22:46 UTC

| Use | Part | LCSC | Type | Stock | USD each |
|---|---|---|---|---|---|
| Bulk capacitor | EEF-JX0J151RF | C7182675 | Extended | **5** | 2.6358 |
| Fuse, 30 A, 1088.6 A2s melting, 500 A at 72 V (spec, listing) | JFC2410-2300TS | C22937814 | Extended | 8,366 | 0.1587 |
| XIAO socket, 1 x 7, 2.54 mm, 8.5 mm | PM254V-11-07-H85 | C2832270 | Extended, through-hole | 33,001 | 0.0892 |
| JST-SH 4-pin, right angle | XY-SM04B-SRSS-TB | C51940130 | Extended | 17,958 | 0.0393 |
| Schottky, 1 A, 20 V, 0.45 V at 1 A (spec) | B5817W | C7420328 | Preferred, no fee | 421,473 | 0.0190 |
| 1 kOhm 1 % 0603 | 0603WAF1001T5E | C21190 | Basic | 40,405,351 | 0.0016 |
| 2 kOhm 1 % 0603 | 0603WAF2001T5E | C22975 | Basic | 9,275,608 | 0.0024 |

Not selected, for reference:

| Part | LCSC | Stock | Note |
|---|---|---|---|
| EEFCX0J221R, 220 uF 6.3 V | C437663 | 4,684 | USD 1.00. Outside the brief: same ripple rating, shorter life |
| Littelfuse 0456030.ER, 30 A | C187558 | 2,609 | 1.32 mOhm, 81 A2s, very fast acting: nuisance-blow risk at a 28 A burst when hot |
| LTC4412ES6, ideal-diode controller | C514442 | 3,337 | USD 3.33. For hot-plug protection |

The JFC2410 datasheet could not be read. Its cold resistance and its rerating at 83 C are **OPEN**.

## 11. JLC fees

Economic PCBA, from JLC's price page [18]: setup USD 8.18, stencil 1.53, SMT 0.0016 per joint, pre-reflow 0.016 per
joint, manual through-hole 0.0164 per joint, hand-soldering labour 3.58 per order, extended feeder 3.07 per part type.
Preferred parts carry no feeder fee on Economic [19].

**OPEN:** the bare-board price, the UK delivery charge and the VAT route appear only in the live quote tool, which was
not used. The minimum assembled quantity and through-hole on Economic are not stated on the pages read.

USD to GBP 0.757, mid-market, 16 November 2026 [20].

## Sources

1. BlackMarketFPV, Matrix 1S 4IN1: https://blackmarketfpv.com/product/betafpv-matrix-1s-brushless-flight-controller-whoops-4in1/
2. GetFPV, BT2.0: https://www.getfpv.com/learn/fpv-product-reviews-and-comparisons/betafpv-bt2-0-connector/
3. Manual mirror, Matrix 1S G4 4IN1: https://manuals.plus/asin/B0FHQ6373T
4. YourFPV, GTS V3 1003: https://yourfpv.co.uk/product/rcinpower-gts-v3-1003-1s-drone-motor/
5. WREKD, GTS V3 1003: https://tuah.wrekd.com/products/rcinpower-gts-v3-1003-18000kv-micro-motor-choose-color
6. HobbyRC, GNB 1050 mAh: https://www.hobbyrc.co.uk/gnb-1050mah-1s-60c-lihv-battery-a30-cabled
7. Amass: https://www.china-amass.net/
8. ChinaHobbyLine: https://chinahobbyline.com/blogs/news/ph20-vs-bt20-vs-a30-micro-fpv-drone-battery-plugs
9. RaceDayQuads, GNB A30: https://www.racedayquads.com/products/gaoneng-gnb-a30-connector-female-5-pack
10. Connector overview: https://www.dronetrest.com/t/overview-of-whoop-battery-connectors-explained/11339
11. The Pi Hut: https://thepihut.com/products/seeed-studio-xiao-esp32s3 and DigiKey: https://www.digikey.co.uk/en/products/detail/seeed-technology-co-ltd/102010634/26553885
12. Sipeed, MaixCAM: https://wiki.sipeed.com/hardware/en/maixcam/maixcam.html
13. MaixPy pinmap: https://wiki.sipeed.com/maixpy/doc/en/peripheral/pinmap.html
14. Matek, 3901-L0X: https://www.mateksys.com/?p=6403
15. ArduPilot: https://ardupilot.org/copter/docs/common-mateksys-optflow-3901L0X.html
16. Adafruit: https://www.adafruit.com/product/6503, SparkFun: https://sparkfun.com/products/19013 and https://sparkfun.com/products/18642, Pimoroni: https://shop.pimoroni.com/products/vl53l5cx-time-of-flight-tof-sensor-breakout
17. Panasonic SP-Cap JX catalogue, 1 September 2026: https://industrial.panasonic.com/cdbs/www-data/pdf/ABE0000/ast-ind-199072.pdf
18. JLC assembly price: https://jlcpcb.com/help/article/pcb-assembly-price
19. JLC assembly FAQ: https://jlcpcb.com/help/article/pcb-assembly-faqs
20. Rate reference: https://therighttrader.com/convert/usd-to-gbp
