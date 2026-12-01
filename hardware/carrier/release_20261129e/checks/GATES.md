# Release checks: PURSUIT-1 carrier, rev A

Design release, not manufactured. These are design checks. None of them tests hardware.

| Check | Result | Evidence |
|---|---|---|
| ERC | PASS | 0 errors, 0 warnings |
| DRC, JLCPCB 2-layer rules | PASS | 0 errors, 139 warnings, 0 unconnected, 0 parity |
| DRC, Aisler 2-layer 70 um rules | PASS | 0 errors, 0 warnings, 0 unconnected, 0 parity |
| Aisler rule file is live | PASS | 0.9 mm test clearance gives 500 errors |
| Nets against wiring rev E | PASS | PASS: release e against wiring rev E, 23 nets, 13 test pads, 25 part codes, 0 differences |
| Pour continuity, GND | PASS |   reference plane: B.Cu 618.7 mm2   RESULT: PASS  |
| Pour continuity, VBAT | PASS |   reference plane: F.Cu 182.4 mm2   RESULT: PASS  |
| Pad to pour gap, GND, 0.20 mm | PASS |   RESULT: PASS |
| Pad to pour gap, VBAT, 0.20 mm | PASS |   RESULT: PASS |
| Ground return 2b, C1 to C4 to BAT- | PASS | VERDICT: PASS 4/4 within max(10.0 mm, 1.5 x straight + 2 x 1.6 mm), longest 21.2 mm  |
| Ground return 2b, C5 to the XIAO ground pin | PASS | VERDICT: PASS 1/1 within max(10.0 mm, 1.5 x straight + 2 x 1.6 mm), longest 14.3 mm  |
| Vias clear of SMD pads | PASS | via-pad: PASS |
| Silk labels by their parts | PASS |   RESULT: PASS |
| Raw copper trace: shorts, opens, ties | PASS | nets 26 shorts 0 opens {} padless copper islands 0; 1 tied group |
| MaixCAM feed copper: 10 mOhm, 0.5 mm wide | PASS | PASS, 7.40 mOhm of 5 V copper against 10, 0.5 mm or wider |
| Range-sensor lead, 80 mm limit | PASS | longest lead 76.7 mm against 80 mm |
| Board limits: fork free, top side only, power copper 1.0 mm | PASS | 0 problems, 4 stated fuse-pad waivers |
| Plug walk: same-size leads in every socket | PASS | 16 insertions, 0 unsafe, 2 join two 5 V sources (stated risk) |
| Mechanical: bank, posts, ducts, fiducials, land patterns | PASS | 35 of 35 pass |
| Printed pad names by their pads | PASS | 28 of 28 printed names, 0 problems |
| Silk credit reads Designed by Paing | PASS | exact text on the board |
