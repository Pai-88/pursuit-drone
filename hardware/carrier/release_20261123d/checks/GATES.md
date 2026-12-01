# Release checks: PURSUIT-1 carrier, rev A

Design release, not manufactured. These are design checks. None of them tests hardware.

| Check | Result | Evidence |
|---|---|---|
| ERC | PASS | 0 errors, 0 warnings |
| DRC, JLCPCB 2-layer rules | PASS | 0 errors, 104 warnings, 0 unconnected, 0 parity |
| DRC, Aisler 2-layer 70 um rules | PASS | 0 errors, 0 warnings, 0 unconnected, 0 parity |
| Aisler rule file is live | PASS | 0.9 mm test clearance gives 458 errors |
| Nets against wiring rev C | PASS | PASS: 18 rev C nets, 0 differences |
| Pour continuity, GND | PASS |   reference plane: B.Cu 724.5 mm2   RESULT: PASS  |
| Pour continuity, VBAT | PASS |   reference plane: F.Cu 182.4 mm2   RESULT: PASS  |
| Pad to pour gap, GND, 0.20 mm | PASS |   RESULT: PASS |
| Pad to pour gap, VBAT, 0.20 mm | PASS |   RESULT: PASS |
| Vias clear of SMD pads | PASS | via-pad: PASS |
| Silk labels by their parts | PASS |   RESULT: PASS |
| Raw copper trace: shorts, opens, ties | PASS | nets 24 shorts 0 opens {} padless copper islands 0; 1 tied group |
| Range-sensor lead, 80 mm limit | PASS | longest lead 76.7 mm against 80 mm |
| Board limits: fork free, top side only, power copper 1.0 mm | PASS | 0 problems, 4 stated fuse-pad waivers |
| Plug walk: same-size leads in every socket | PASS | 16 insertions, 0 unsafe, 2 join two 5 V sources (stated risk) |
| Mechanical: bank, posts, ducts, fiducials, land patterns | PASS | 30 of 30 pass |
| Printed pad names by their pads | PASS | 28 of 28 printed names, 0 problems |
| Silk credit reads Designed by Paing | PASS | exact text on the board |
