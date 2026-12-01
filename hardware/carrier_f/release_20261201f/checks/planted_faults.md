# Proof of the release f checks on planted faults

Design checks. Nothing is built.

| Case | Result | Evidence |
|---|---|---|
| A ground track run to the tongue end | caught | check_constraints.py exit 1: track on GND on F.Cu reaches Y 9.900, inside the edge strip above Y 10.3 |
| Real board, release f, keep-outs | passes | RESULT: 0 problems, 4 stated fuse-pad waivers |
| Release e's board, Matrix beside the board | caught | C3 to X1 body at a 6.8 mm plate | FAIL | 0.00 mm gap; C4 to X2 body at a 6.8 mm plate | FAIL | 0.00 mm gap; Matrix outline beside the board | FAIL | 0.00 mm gap, 278 outline points over the board (nee |
| Release e's board, socket at its real length | caught | C3 to X1 body at a 6.8 mm plate | FAIL | 0.00 mm gap; C4 to X2 body at a 6.8 mm plate | FAIL | 0.00 mm gap; Matrix outline beside the board | FAIL | 0.00 mm gap, 278 outline points over the board (nee |
| Matrix arrow set to the nose, 0 deg | caught | Matrix holes in design.py against the photo | FAIL | 13.80 mm at most (need 0.30); Matrix outline beside the board | FAIL | 0.03 mm gap, 71 outline points over the board (need 0.60); BAT+ hole of the  |
| Matrix arrow 45 deg, half a turn out | caught | BAT+ hole of the Matrix to WP3, 3 mm height step | FAIL | 26.8 mm in plan, 26.9 mm (need 9.0 for the 10 mm lead); BAT- hole of the Matrix to WP4, 3 mm height step | FAIL | 24.1 mm in plan, 24.3 mm (ne |
| BAT+ and BAT- pads exchanged in place | caught | Battery leads do not cross | FAIL | cross, 0.06 mm apart at least (need 1.80) |
| Matrix centre 0.5 mm toward the board | caught | Matrix holes in design.py against the photo | FAIL | 0.51 mm at most (need 0.30); Matrix outline beside the board | FAIL | 0.48 mm gap, 0 outline points over the board (need 0.60) |
| Tail sides 0.45 mm further out, gate placement | caught | Outline to the duct walls, gate placement  FAIL  0.765 mm at (-12.45, 40.31) (need 0.78; polygon vertices alone 1.338)   Outline to the duct walls, r3 body placement  PASS  0.805 mm at (-12.45, 42.31) (need 0.78; polygon vertices alone 1.047) |
| The same board, old corner test | passes (the fault) | 1.338 mm at the polygon corners against 0.78 |
| Real board, release f, both duct placements | passes | Outline to the duct walls, gate placement  PASS  1.215 mm at (-12.00, 40.31) (need 0.78; polygon vertices alone 1.483) Outline to the duct walls, r3 body placement  PASS  1.133 mm at (12.49, 46.86) (need 0.78; polygon vertices alone 1.130) |
| Nets: C1 reversed | caught | /VBAT: lands on ['/VBAT', 'GND'] |
| Nets: C2 reversed | caught | /VBAT: lands on ['/VBAT', 'GND'] |
| Nets: C3 reversed | caught | /VBAT: lands on ['/VBAT', 'GND'] |
| Nets: C4 reversed | caught | /VBAT: lands on ['/VBAT', 'GND'] |
| Nets: F1 reversed | caught | /VBAT: lands on ['/PACK1', '/VBAT'] |
| Nets: Q12 base and collector swapped | caught | /CAM_B: lands on ['/CAM_B', '/CAM_G'] |
| Nets: Q11 emitter and collector swapped | caught | /5V_IN: lands on ['/5V_FLOW', '/CAM_B'] |
| Nets: Q10 drain and source swapped, body diode reversed | caught | /5V_CAM: lands on ['/5V_CAM', '/5V_FLOW'] |
| Nets: C5 reversed onto ground | caught | /XIAO_RX_FC: lands on ['/XIAO_RX_FC', 'GND'] |
| Nets: R11 turned, gate to ground swap | caught | /CAM_G: lands on ['/CAM_G', 'GND'] |
| Nets: Q10 drain wired ahead of F4 | caught | Q10.3 on /5V_IN is not with F4.2 on /5V_F4 |
| Nets: R10 and R11 parts exchanged | caught | R10 is C25890, not C25130 |
| Nets: test pad TP1 moved to GND | caught | TP1 on GND is not with WP3.1 on /VBAT |
| Nets: R1 with R8's part code | caught | R1 is C22975, not C21190 |
| Nets: R8 with R1's part code | caught | R8 is C21190, not C22975 |
| Nets: Q11 and Q12 exchanged | caught | /5V_CAM: lands on ['/5V_CAM', '/5V_FLOW'] |
| Nets: F4 removed | caught | F4 is missing: pin 1 on None, pin 2 on None |
| Nets: F4 bypassed in the netlist | caught | F4 is bypassed: both pins on /5V_IN |
| Nets: C5 removed | caught | /XIAO_RX_FC: ('C5', '1') is not in the carrier netlist |
| Nets: range pads SDA and SCL exchanged | caught | /SCL: lands on ['/SCL', '/SDA'] |
| Nets: range pads GND and 3V3 exchanged | caught | /3V3: lands on ['/3V3', 'GND'] |
| Nets: BAT+ and BAT- pads exchanged | caught | /VBAT: lands on ['/VBAT', 'GND'] |
| Nets: J6 supply and ground pins swapped | caught | /5V_CAM: lands on ['/5V_CAM', 'GND'] |
| Nets: XIAO 5V and GND pins swapped | caught | GND: lands on ['/5V_XIAO', 'GND'] |
| Nets: Q10 gate and source swapped | caught | /5V_CAM: lands on ['/5V_CAM', '/CAM_G'] |
| Nets: the same netlist, nothing swapped | passes | PASS: release f against wiring rev E, 23 nets, 13 test pads, 25 part codes, 0 differences |
| Nets: wiring sheet set back to rev D | caught | the wiring sheet is rev D, release f is checked against rev E |
| Nets: C5 dropped from the wiring sheet | caught | C5.1 is not on the wiring sheet, so it is compared with nothing |
| Nets: Q10 drain and source swapped on the wiring sheet | caught | /5V_CAM: lands on ['/5V_CAM', '/5V_FLOW'] |
| Feed copper cut to 0.40 mm | caught | RESULT: FAIL, 9.67 mOhm of 5 V copper against 10, 0.5 mm or wider |
| Feed copper cut to 0.60 mm | passes | RESULT: PASS, 8.93 mOhm of 5 V copper against 10, 0.5 mm or wider |
| F4 bridge 0.30 mm wide | caught | RESULT: FAIL, 8.25 mOhm of 5 V copper against 10, 0.5 mm or wider |
| Real board, release f, feed copper | passes | RESULT: PASS, 7.45 mOhm of 5 V copper against 10, 0.5 mm or wider |
