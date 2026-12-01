# Vendor documentation: where to get it

The datasheets and reference schematics this design was drawn against are not
redistributed here. They are third-party copyrighted material, and a link is
more useful than a stale copy: manufacturers revise these,
and a PDF frozen in a git history in 2026 will disagree with the part
actually received.

Download these into this directory (it is gitignored) for a local copy.

| Document | Part / board | Where |
|---|---|---|
| ICM-42688-P datasheet | InvenSense/TDK 6-axis IMU, rev 1.7 | [invensense.tdk.com](https://invensense.tdk.com/products/motion-tracking/6-axis/icm-42688-p/) |
| SGM6029 datasheet | SGM Micro boost regulator | [sgmicro.com](https://www.sgmicro.com/product/SGM6029) |
| XIAO ESP32S3 core schematic v1.2 | Seeed Studio | [wiki.seeedstudio.com](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) |
| XIAO ESP32S3 Sense expansion schematic v1.0 | Seeed Studio | [wiki.seeedstudio.com](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) |
| VL53L1X datasheet | STMicroelectronics ToF | [st.com](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html) |
| Carrier board 3415 | Pololu VL53L1X breakout | [pololu.com/product/3415](https://www.pololu.com/product/3415) |
| AO3400A datasheet | Alpha & Omega N-channel MOSFET | [aosmd.com](http://www.aosmd.com/products/mosfets) |
| SS34 datasheet | Schottky rectifier, 3A 40V | vendor-specific; the JLCPCB part is C8678 |
| LN2220 datasheet, rev 1.0 | Natlinear 2 A boost converter (rev D, U3) | vendor-specific; the JLCPCB part is C2833712 |
| AON7407 datasheet | Alpha & Omega P-channel MOSFET (rev D, Q5) | [aosmd.com](http://www.aosmd.com/products/mosfets); the JLCPCB part is C176756 |
| B5819W datasheet | Schottky rectifier, 1A 40V (rev D, D5) | vendor-specific; the JLCPCB part is C8598 |
| FNR4020S4R7MT datasheet | 4.7 uH shielded inductor (rev D, L1) | vendor-specific; the JLCPCB part is C167828 |

## What was taken from where

Facts extracted from these documents and encoded in this repository, so the
provenance of every non-obvious constant is traceable:

- **Register map, `firmware/src/icm42688.cpp`**: bank-0 addresses, the
  `WHO_AM_I` value `0x47`, the big-endian word order, the 1 ms post-reset delay
  and the ~45 ms gyro settling time all come from the ICM-42688-P datasheet
  rev 1.7, section 14. The big-endian detail is the one that matters: read
  little-endian, the values look like plausible noise.
- **`C6`/`C7` marked DNF, `archive/pcb_airframe/scripts/design.py`**, the SGM6029 datasheet's
  maximum output capacitance is the reason those two pads are populated in the
  footprint but deliberately not fitted.
- **Boost converter, U3 in `archive/pcb_airframe/scripts/design.py`**, the pin order (1 SW, 2 GND,
  3 FB, 4 EN, 5 VIN, 6 NC), the 0.600 V feedback reference that makes
  100k/15k come out at 4.60 V, the undervoltage lockout window, and the fact
  that the part is non-synchronous (so D5 is required, not optional) come from
  the Natlinear LN2220 datasheet rev 1.0. The feedback reference is the one
  constant that would put about 10 V on the module if it were wrong, which is
  why bring-up meters the rail before the XIAO is fitted.
- **Reverse-polarity P-FET, Q5 in `archive/pcb_airframe/scripts/design.py`**: the pin map (1 to 3
  source, 4 gate, 5 to 8 and the exposed pad drain) and the 0.65 mm pitch of
  the DFN 3x3 package come from the AON7407 datasheet. The land pattern in
  `archive/pcb_airframe/scripts/footprints.py` is JLCPCB's own footprint for the part (EasyEDA
  `DFN-8_L3.0-W3.0-P0.65-BL`, read from their component API for C176756).
- **Camera pin assignments, `firmware/src/camera.cpp`**: from the XIAO
  ESP32S3 Sense expansion schematic. These are on the module's internal
  connector, which is why they do not appear in `archive/pcb_airframe/scripts/design.py`.
- **The microSD pin conflict**: the Sense expansion wires its card socket to
  D8/D9/D10, which this board uses for M4 PWM, the IMU interrupt and the LED.
  That conflict is why the blackbox logs to PSRAM instead of a card.
