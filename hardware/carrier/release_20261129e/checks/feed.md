# MaixCAM feed copper

Calculated from the board file, 35 um copper at 20 C. Nothing is measured.

| Path | Value | Note |
|---|---|---|
| 5V_IN, WP7.1 to F4.1 | 2.97 mOhm | 0.5 mm copper all the way: yes |
| 5V_F4, F4.2 to Q10.3 | 0.25 mOhm | 0.5 mm copper all the way: yes |
| 5V_CAM, Q10.2 to J6.2 | 3.59 mOhm | 0.5 mm copper all the way: yes |
| F4 bridge, between its pads | 0.60 mOhm | 0.7 mm wide: yes |
| 5 V feed copper in all | 7.40 mOhm | limit 10 mOhm: PASS |
| GND, J6.1 to WP4.1 (BAT-) | 7.66 mOhm | reported, not in the limit |
| Q11 emitter under F4 pad 1, MaixCAM 0.46 A, XIAO 0.70 A, flow 0.06 A | 3.6 mV | reported |
| Q11 emitter under F4 pad 1, MaixCAM 0.0 A, XIAO 0.70 A, flow 0.06 A | 3.9 mV | reported |
