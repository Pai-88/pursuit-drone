# Deployment core: the final build

The aircraft for the follow demo is the final build of 23 November 2026:

| Layer | Part | Source |
|---|---|---|
| Body | Quatrefoil r3, printed PLA, chosen by the owner on 23 November | `cad/concepts2/quatrefoil_r3` |
| Power and connectors | Carrier board rev A, release e, board md5 54d113cb6e464a79e08ad346d1ff8e39. Fallback: release d, md5 0b73f20c1094bf061182c011eab71307 | `hardware/carrier/release_20261129e`; fallback `hardware/carrier/release_20261123d` |
| Battery | Two GNB 1050 mAh 1S 60C LiHV packs, A30 cabled | ORDER_LEAN.md |
| Flight board | BetaFPV Matrix 1S 4IN1, Betaflight 2026.6.2 | [betaflight_matrix1s.txt](betaflight_matrix1s.txt) |
| Safety computer | Seeed XIAO ESP32-S3 | `firmware/src/companion` |
| Vision computer | Sipeed MaixCAM Lite with the GC4653 camera | `vision/maixcam` |

Person detection, the face lock and the follow law run on the aircraft. No laptop, Wi-Fi or video link is in the
loop while it is armed.

Status: designed and simulated. Nothing of this build is bought, printed, manufactured, powered, flown or measured.

Short names used below:

| Name | Document | Content |
|---|---|---|
| FRONTIER | [../review/FRONTIER_2026-11-21.md](../review/FRONTIER_2026-11-21.md) | The onboard design |
| DECISIONS | [../review/DECISIONS_2026-11-22.md](../review/DECISIONS_2026-11-22.md) | Owner decisions of 22 November |
| REVIEW | [../review/REVIEW_2026-11-21.md](../review/REVIEW_2026-11-21.md) | The design review; "item n" is its numbering |
| PCB_SPEC | [../review/PCB_SPEC_2026-11-22.md](../review/PCB_SPEC_2026-11-22.md) | Carrier rev A specification and its three reviews |
| AERO_STUDY | [AERO_STUDY_2026-11-18.md](AERO_STUDY_2026-11-18.md) | The guard study |
| RELEASE | [../../hardware/carrier/RELEASE.md](../../hardware/carrier/RELEASE.md) | Carrier release e: checks, circuit results, limits |
| BRINGUP | [../../hardware/carrier/bringup.md](../../hardware/carrier/bringup.md) | Carrier bring-up, sections 0 to 10 |

Other documents: the order ORDER_LEAN.md (release e), the requirements
[../se/REQUIREMENTS.md](../se/REQUIREMENTS.md), the failure modes [../se/FMEA.md](../se/FMEA.md), wiring rev E
(`wiring_v5.pdf`) in [wiring/](wiring/) and the dated decisions in [CHANGELOG.md](../../CHANGELOG.md). the build steps in [../BUILD.md](../BUILD.md); where they differ, this document and BRINGUP govern. The rev A to E.1 PCB airframe
stays an engineering board ([../pcb/](../pcb/)). The build of 22 November (frame B v3.4, one 18650 cell, hand wiring)
is kept as the record.

Tags: (spec) a published or set value, (calc) arithmetic from stated inputs, (sim) a simulation result, (est) an
estimate. Settings, thresholds, pass marks and board coordinates are set values (spec) unless tagged otherwise.
Identifiers, steps and counts carry no tag. [SIM-nn pending] marks a number the simulations still owe this build;
section 11 is the register.

## 1. Split of authority

| Function | Owner | Why there |
|---|---|---|
| Attitude estimation, rate and angle loops, ESC, motor mixing, the ELRS receiver | Betaflight 2026.6.2 on the Matrix 1S 4IN1 | Flown on many thousands of airframes; 8 kHz (spec) gyro loop |
| ARM, disarm, MSP OVERRIDE on and off | The pilot's BetaFPV LiteRadio 3 (ExpressLRS), ARM on AUX1 and MSP OVERRIDE on AUX2, each on a latching two-position switch | Must work with every other link gone. No packet can arm or move the override switch |
| Height and flow hold, take-off and landings, battery and link rules, the shield and keep-out on the front range sensor, the frame-age HOLD, the pre-arm interlock, the ground and crash disarm, the decision log | XIAO ESP32-S3, the safety computer (`firmware/src/companion`) | A hung vision computer cannot take the safety layer with it; nothing untrusted runs on it once Wi-Fi is off in flight |
| Person detection, tracking, the face lock on full-resolution crops, the follow law, recording | Sipeed MaixCAM Lite (SG2002) with the GC4653 camera, the vision computer (`vision/maixcam`) | No laptop in the loop; faces about 75 px (calc) across at the 3.0 m standoff. It sends setpoints the XIAO checks; it never moves ARM and never transmits while armed |
| Enrolment review, log download, post-flight render; bench source and fallback follow path (`vision/run.py`) | Laptop, on the ground only, with the aircraft disarmed | MIS-04: supervision in flight is line of sight and the radio |

Backstops, outermost first (FRONTIER section 2.5):

1. The pilot's disarm switch, on ELRS, outside every computer.
2. The pilot's override switch: the sticks come back at once.
3. Betaflight returns channels 1 to 4 to the pilot 300 ms after MSP frames stop (rx/msp.c in 2026.6.2). A dead or
   resetting XIAO leaves the pilot flying. A J3 plug that comes out stops MSP the same way (PCB_SPEC section 7).
4. The XIAO's command rules: a command without the ARM flag starts a landing (SAF-03); 400 ms without a valid command
   holds 2 s and then makes a committed landing (SAF-04); a command whose frame is more than 150 ms old is a HOLD
   (SAF-19); throttle cap below 3.30 V and landing below 3.15 V, loaded (SAF-07), reset from the bench stop voltage
   before flight (section 4); the 1.0 m ceiling (SAF-13); no spin-up above 15 deg of tilt; HANDBACK on loss of ARMED,
   override or replies (SAF-11); one command source at a time (LNK-03).
5. The XIAO's shield on every tilt command, whatever its source (SAF-17, SAF-18): the approach speed under what the
   aircraft can stop from, no forward command inside 1.5 m of a front return, and under 1.2 m a hold and landing.
   No rear sensor is fitted, so it never backs away.
6. The XIAO's interlock and disarm (SAF-20, SAF-21, SAF-16): Betaflight's arming held disabled until every sensor
   and link checks out; after a landing or a tip-over on the floor the companion disarms Betaflight. It never arms,
   and never disarms in the air above 0.3 m.
7. The MaixCAM: Linux hardware watchdog; its LOCKED and ARM flags dropped if its own pipeline stalls for 150 ms; a new
   lock needs a face confirmation; gestures may request HOLD or LAND only.
8. Operating rules (section 7): indoors, a 3.0 m standoff, consenting people only, never over or near a seated person
   or a child. The guards are edge guards (section 6). The shield cannot stop a person walking into the aircraft.

## 2. Parts

Quantities, masses and prices: [../BOM.csv](../BOM.csv), 23 rows. Shops, prices and buying order: ORDER_LEAN.md
release e, about GBP 289 (280 to 304, est) in all, nothing bought.

| Item | Part | Mass | Note |
|---|---|---|---|
| Flight board | BetaFPV Matrix 1S G4 4IN1: STM32G473 (Betaflight target BETAFPVG473), ELRS 2.4 GHz receiver, 12 A (spec) ESC, no video transmitter, 25.5 x 25.5 mm (spec) pattern | 3.6 g (spec) | Factory battery lead cut to 10 mm or shorter, the pair laid together (hard rule, BRINGUP section 0 step 6), and soldered to the carrier's BAT+ and BAT- pads. If the 4IN1 has gone, the Matrix 1S 5IN1 II, its transmitter in pit mode (LNK-02); the carrier's slots take 25.5 and 26.0 mm patterns (PCB_SPEC section 4) |
| Motors (4) | RCinpower GTS V3 1003 18000KV | 3.45 g (spec) each | 3 x M1.4 on 6.6 mm (spec), 1.5 mm (spec) shaft. Vendor 1S table with the GF2015: 50 % 3.0 A, 50 g; 100 % 10.8 A, 107 g (spec). Plug taken as JST1.25 3-pin, unconfirmed (PCB_SPEC section 16, item 2) |
| Props | Gemfan 2015 2-blade, 1.5 mm (spec) bore, CW and CCW, two packs | 0.5 g (spec) each | Disk 50.8 mm (spec) nominal: calliper one |
| Packs (2) | GNB 1050 mAh 1S 60C LiHV, A30 cabled | 21 g (spec) each, +/- 5 % | 9 x 18.5 x 65 mm (spec); 60C continuous, 120C burst (spec) (`hardware/carrier/SURVEY.md` section 3). The A30's only rating is 15 A (spec) continuous, from the pack maker's listing; no pulse rating is published (SURVEY.md section 4). Each pack plugs into its own A30-F pigtail on the carrier. One-pack flight is prohibited (PCB_SPEC section 2, D3). The owner declined spot welding (CHANGELOG.md, 23 November) |
| Carrier board | Rev A, release e: 30.0 x 71.8 mm, 2 layers, 0.8 mm, 1 oz; every SMD part placed by the board maker on the top side; 5 made, 2 assembled; GBP 43.37 to 45.55 (est, the top over the GBP 45 limit) | 8.15 g (est) added with its parts, leads and screws (PCB_SPEC section 12, release d), +0.02 g (est, RELEASE) | Section 4. Design release, 21 gates pass, cleared at design review. Order only on JLC's written yes to JLC_MESSAGE.txt: JLC refused this aircraft's earlier board on 2 October 2026. On a no, never resubmit, rename or disguise the design; Aisler is the fallback (ORDER_LEAN.md section 1) |
| Leads | A30-F 80 mm 20 AWG pigtails (5-pack: two for the aircraft, one for the charger); JST-SH pre-crimped wires and 4-pin housings for J3, J5 and J6; 28 AWG silicone wire in four colours for the range sensor | In the carrier figure | Meter every hand-made lead end to end before it is mated (BRINGUP section 0) |
| Safety computer | Seeed XIAO ESP32-S3, plain, headers fitted, with its U.FL Wi-Fi antenna. Owned (owner, 23 November) | 3.7 g (spec) with headers | 160 MHz (spec) CPU clock; Wi-Fi only while disarmed. Plugs into the carrier's sockets X1 and X2 |
| Flow and height | MATEK 3901-L0X (PMW3901 flow, VL53L0X range to 2 m (spec)) | 2.0 g (spec) | Plug J5. UART 115200 to XIAO D1 through R7, 1 kOhm |
| Front range | Pololu 3417 VL53L5CX carrier, 13 x 18 mm (spec), no header fitted | 0.5 g (spec) | Four wires soldered to the carrier's pads WP11 to WP14. Turned 90 deg in the nose on the r4 tray, one M2 x 5 screw (section 6). 45 x 45 deg (spec) field, run as 4x4 zones at 30 Hz (spec; DECISIONS section 4). The SparkFun SEN-19013 does not fit: do not buy it |
| Vision computer | Sipeed MaixCAM Lite (SG2002, 1 TOPS (spec) NPU, 256 MB) with the GC4653 4 MP camera, no screen or case; 22-pin 0.5 mm FFC, 150 mm; microSD 16 to 32 GB | 14.0 g (est) board and camera, 11 to 20 g (est) | Mass not published: weigh it on arrival, 16 g or less (step 8). About 1.6 W (est) at 5 V. Plug J6. Camera in portrait on its adapter, 0 to 20 deg tilt |
| Transmitter | BetaFPV LiteRadio 3 ELRS, built-in 2000 mAh (spec) 1S battery, 8 channels | 0 g | ExpressLRS 3.x checked before binding (the listing states 3.0.0); the Radiomaster T8L is the fallback |
| Charging | TP4056 1 A USB-C module with protection; LiPo safety bag | | Charges to 4.2 V +/- 1.5 % (spec) (FMEA F-43), under the pack's 4.35 V (spec) LiHV full. Charge every pack to 4.20 V only (BRINGUP section 10). Fixed 4.20 V mode, 1 A, attended, on a non-flammable surface (OPS-03) |
| Screws | M1.4 x 4 and x 5 self-tappers (body, Matrix, tray); M1.4 x 3 machine screws for the motors; one M2 x 5 for the range sensor | 0.26 g, 0.36 g, 0.12 g (est) | Never an M1.4 x 4 or x 5 in a motor: it reaches the windings (MOTOR_TEST.md, Kit) |
| Not in the order | Rear VL53L1X, status light, spare motor | | Rev A has no pad for XIAO D0 or D2 (PCB_SPEC section 6), so neither the light nor a rear sensor has a connection on this board. The firmware runs without both |

## 3. Mass, thrust and flight time

Mass. 128.27 g (est) all up, from `cad/concepts2/quatrefoil_r3/build/r3_cg.py` with the CAD body masses of
`build/body_mass.json` (`docs/record/notes/cfd.md` section 6). Centre of gravity (0.65, 0.68, 11.42) mm (calc) from
the rotor centre: x forward, y left, z up from the frame's underside. PER-02 allows 130 g: 1.73 g (calc) of margin.

| Group in `r3_cg.py` | Mass |
|---|---|
| Printed body: frame 23.03, cap 5.74, tray 5.68, camera adapter 0.32, tail pin 0.06, XIAO retainer 0.15 g | 34.97 g (calc, CAD volume at PLA density) |
| Motors, motor screws, props, foam soles | 16.30 g (est) |
| Matrix, its screws and dampers, pads | 4.20 g (est) |
| Two packs | 43.36 g (est) |
| Carrier with its parts, leads and screws (release d; release e +0.02 g, est) | 8.15 g (est) |
| XIAO and its antenna | 3.30 g (est) |
| MaixCAM, camera, camera screws, FFC, microSD | 14.49 g (est) |
| Range module, flow sensor, ELRS element, tray screws | 3.50 g (est) |
| Total | 128.27 g (est) |

Offsets the sum does not yet carry:

| Item | In `r3_cg.py` | Listed | Change |
|---|---|---|---|
| Two packs | 43.36 g (est), from PCB_SPEC's 124.8 g two-pack basis, which has no itemised source (PCB_SPEC section 12) | 42.0 g (spec), 2 x 21 g (SURVEY.md section 3) | -1.36 g (calc) |
| Tray | r3 tray, 5.68 g (calc) | r4 tray, 5.79 g (calc, Fusion volume in `cad/concepts2/quatrefoil_r4/build/pololu_fusion_run1.json`) | +0.12 g (calc) |
| Range module and screw | 1.0 g (est) | Pololu 3417 0.5 g (spec) and M2 x 5 0.12 g (est) (BOM.csv) | -0.38 g (calc) |

RELEASE quotes 128.42 g (est) with release e on the r5 basis (r5 frame, r4 tray) and 128.59 g (est) on the 124.8 g basis;
this document's r3 sum is 128.27 g, and the results below that name a mass were run at it. Aisler's
70 um copper adds 0.50 g (est). Any maker at 1.6 mm adds 2.14 g (est) and breaks PER-02 (PCB_SPEC section 12). The
MaixCAM and the packs carry more uncertainty than the margin: weigh every part on arrival on the 0.01 g scale.
Outdoors in the UK an aircraft of 100 g or more with a camera needs a Flyer ID and an Operator ID (CAA, in force from
1 January 2026). Flight that stays indoors needs neither.

Thrust. The weight share is 32.1 g (calc) per motor at 128.42 g. Hover and forward CFD of the assembled Quatrefoil r3 with
`rotorDisk` (OpenFOAM v2606, `docs/record/notes/cfd.md` section 7, body r3):

| Result | Value |
|---|---|
| Lift at 37,060 rpm, medium mesh | 1.268 N for 1.259 N weight; hover at 36,940 rpm (calc) |
| Rotor shaft power in hover | 31.0 W at the CFD speed, not corrected for the UIUC validation errors (CFD) |
| Forward 2.6 m/s, level | 11.9 deg nose down at 36,200 rpm (calc), 0.264 N drag, 0.101 N per m/s (CFD) |
| Validation | UIUC GWS props: thrust 3 to 31 % low, power 4 to 40 % high (CFD against measured). No measurement of this aircraft |

At 2.6 m/s the follow clamp of 12 deg leaves no pitch to accelerate. The surface holds the earlier range module in the nose.
SIM-08 sweeps 0.05 to 0.15 N per m/s; the CFD value is inside it.

Vendor full output is 4 x 107 g = 428 g (calc): thrust-to-weight 3.3 (calc). The 70 % output limit cuts that to about
1.6 (calc) (FRONTIER section 4: 1.63 at 128.8 g). Throttle authority is thin. On the simulation's pessimistic thrust
curve the hover throttle is 0.78 (calc) of the limited range at 3.7 V and reaches the companion's 0.85 cap near
3.41 V (calc), before the 3.30 V throttle cap (FRONTIER section 4, 128.8 g, thrust scaled with voltage squared). The
motor test decides it (MOTOR_TEST.md: 0.80 or less at 3.40 V and 0.85 or less at 3.15 V). SIM-03 (`sim/motor_op`, MATLAB, 200,000 draws) gives 0.80
to 0.92 at 3.40 V and 0.86 to 0.99 at 3.15 V (sim, vendor-weighted, 5th to 95th percentile). Both pass marks hold together in
1 % of draws at the 70 % limit and 75 % at 0.78, where pack current stays within 6 A at 4.20 V in 95 % (sim). The vendor row would
pass both: borderline, model-dependent. The thrust stand decides before the motors are bought.

Power and flight time.

| Quantity | Value | Source |
|---|---|---|
| Board power at hover | 26.2 to 32.0 W (sim, vendor-weighted, 5th to 95th percentile) | `sim/motor_op/RESULTS.md`; older 32.2 W (sim) was frame B |
| Hover current | 8.7 A (calc) at 3.7 V, 4.4 A (calc) per pack | From the board power, packs sharing evenly |
| Avionics | 3.6 W (est), band 3.2 to 4.2 W (est) | FRONTIER section 4 |
| Hover time on two packs | [SIM-01 pending] | `sim/cells` |

PER-03's 20 min stays the rev B target (DECISIONS section 2, item 5). The motor test's efficiency mark is 4.2 g/W
(est): coupon C at about 32 g for 7.7 W or less at the motor (MOTOR_TEST.md). The minutes each efficiency gives on
two packs are [SIM-02 pending].

## 4. Wiring and power

The carrier board replaces the hand wiring. The aircraft wiring is wiring rev E (`wiring/wiring_v5.pdf`, KiCad 10,
netlist `wiring/pursuit1_wiring.net`, ERC 0 errors and 0 warnings in `wiring/erc.rpt`): two packs on A30 leads into
the carrier, the carrier as one block, the modules on its plugs and pads, 25 hand joints in `wiring/joints.md`. The
release e net gate compares the board with the rev E netlist: 23 nets, 13 test pads, 25 part codes, 0 differences
(RELEASE). Rev D's netlist is kept as `wiring/pursuit1_wiring_revD.net`. The XIAO pin functions and the R1, R2 and R5
to R9 values are those of rev C, so the firmware does not change (PCB_SPEC sections 1 and 6). Rev C (`wiring_v3.pdf`,
netlist kept as `wiring/pursuit1_wiring_revC.net`) drew the hand-wired build and is the record only. **This section
states carrier release e.** Board files: `hardware/carrier/release_20261129e` (schematic, layout, checks, circuit
runs, fab packs for JLCPCB and Aisler, editable KiCad 10 project; GATES is its `checks/GATES.md`). Release d (`release_20261123d`, md5 0b73f20c1094bf061182c011eab71307) is the fallback: 4 x 220 uF
bank, a DSL34 to the MaixCAM in place of Q10, C5 not fitted. If it is the board built, fit C5 (220 pF, C1603) before
the first run, and measure the MaixCAM pin: 4.11 V at a 4.90 V set point and 24 A braking (sim, c13), under 4.40 V.

| Design check (RELEASE) | Result |
|---|---|
| All release checks (GATES) | 21 of 21 pass |
| ERC | 0 errors, 0 warnings |
| DRC, JLCPCB 2-layer rules | 0 errors, 0 unconnected, 0 parity |
| DRC, Aisler 2-layer 70 um rules | 0 errors, 0 warnings |
| Nets against wiring rev E, and the carrier-only tables | 23 nets, 13 test pads, 25 part codes, 0 differences |
| Raw copper trace | 0 shorts, 0 opens |
| Ground return, C1 to C4 and C5 | 21.2 mm longest; C5 14.3 mm against 22.9 mm (calc) |
| MaixCAM feed copper | 7.40 mOhm against 10, 0.5 mm or wider (calc) |
| Plug walk | 16 insertions, 0 unsafe, 2 stated risks with a live MaixCAM |
| Mechanical | 35 of 35 |
| Planted faults | 28 net, 2 feed-copper, 1 keep-out and 1 duct fault, all caught (RELEASE) |
| Stock, live JLC, `--qty 2` | 12 parts, 0 blocked (30 November); C133476 read 753, 8 needed |

These checks cover the design only.

Power path (PCB_SPEC section 3):

```
Pack 1 -- A30 -- A30-F pigtail -- P1+ -- F1 20 A --+
                                                   +-- VBAT -- C1 to C4, 4 x 330 uF -- BAT+ -- Matrix factory lead -- Matrix BAT+
Pack 2 -- A30 -- A30-F pigtail -- P2+ -- F2 20 A --+
P1-, P2- -- GND pour -- BAT- -- Matrix factory lead -- Matrix BAT-        (the only ground between carrier and Matrix)

Matrix 5V pad -- 28 AWG link -- 5V_IN --+-- D1 B5817W -- 5V_XIAO -- X1 5V (XIAO)
                                        +-- F4 -- Q10 ideal diode -- 5V_CAM -- J6 pin 2 (MaixCAM)
                                        +-------------------------- J5 pin 2 (flow sensor)
                                        +-- JP2, open ------------- J3 pin 2
XIAO 3V3 -- WP12 -- range module VIN          R8, R9 2 kOhm from SCL and SDA to XIAO 3V3
Matrix TX -- J3.3 -- R1 1k -- XIAO D4         XIAO D3 -- R2 1k -- J3.4 -- Matrix RX
Flow TX   -- J5.3 -- R7 1k -- XIAO D1
XIAO D8   -- R5 1k -- J6.3 -- MaixCAM A18 (RX)      MaixCAM A19 (TX) -- J6.4 -- R6 1k -- XIAO D9
XIAO D5 (SCL), D10 (SDA) -- WP14, WP13 -- range module
```

No active part sits in the flight power path. An ideal-diode OR is rejected: it would block the ESC's braking current
from returning to the cells, and the bank alone cannot absorb it (PCB_SPEC section 3).

Placed parts (PCB_SPEC sections 5 and 10):

| Ref | Part | Rating | Note |
|---|---|---|---|
| F1, F2 | JDT JFC2410-2200TS | 20 A, 1.88 mOhm cold, 394 A2s melting, 500 A at 72 V (spec) | One per pack. 12 A each at the 24 A limit, 60 % of rating (calc) |
| C1 to C4 | Chemi-Con APXF6R3ARA331MF61G, LCSC C133476 | 330 uF, 6.3 V, 10 mOhm each (spec); bank 1320 uF, 2.5 mOhm (calc) | JLC footprint CAP-SMD_BD6.3-L6.6-W6.6-FD, rotations C1 180, C2 0, C3 180, C4 0. Check polarity in the maker's placement preview. Black band toward -X on C1 and C3, toward +X on C2 and C4 |
| D1 | B5817W, SOD-123 | 1 A, 20 V (spec) | XIAO feed. Pin 1 is the anode |
| Q10, Q11, Q12, R10, R11 | AO3401A, 2 x MMBT3906, 680 ohm, 3.3k | Q10 30 V, 60 mOhm at 4.5 V (spec) | MaixCAM feed, ideal diode behind F4. It blocks the MaixCAM's USB from the rail, not the rail from a PC: packs on, no USB to a PC (BRINGUP section 6, row 2b) |
| R1, R2, R5, R6, R7 | 1 kOhm 1 % 0603 | | Matrix UART, MaixCAM UART, flow TX. Neither board back-powers the other through them |
| R8, R9 | 2 kOhm 1 % 0603 | | I2C pull-ups to XIAO 3V3 |
| X1, X2 | 1 x 7 sockets, 8.5 mm (spec) | | XIAO, friction fit, held by the printed retainer at H5 and H6 |
| J3, J5, J6 | JST-SH 4-pin, XY-SM04B-SRSS-TB | | Matrix UART, flow, MaixCAM |
| C5 | 220 pF 0603, C1603, fitted | | Filters the UART ground bounce with R1 (BRINGUP section 9) |
| F3, F4, F5 | 0603 sites, bridged, not fitted | | To isolate a 5 V branch: cut its bridge and fit a 2 A fuse, TLC F06F2TH (PCB_SPEC section 8) |
| JP2 | Solder jumper, open | | Joins J3 pin 2 to 5V_IN. Close it only for route B of decision D2 |

Hand-solder pads, plated through, in a row at Y 16.3 outside the Matrix silhouette (PCB_SPEC section 5):

| Pad | X | Hole / pad | Net |
|---|---|---|---|
| 5V_IN | -13.7 | 0.9 / 1.8 mm | 5V_IN |
| P1+ | -11.0 | 1.2 / 2.2 mm | PACK1 |
| P1- | -7.9 | 1.2 / 2.2 mm | GND |
| BAT+ | -2.0 | 1.3 / 2.4 mm | VBAT |
| BAT- | 2.0 | 1.3 / 2.4 mm | GND |
| P2- | 7.9 | 1.2 / 2.2 mm | GND |
| P2+ | 11.0 | 1.2 / 2.2 mm | PACK2 |

BAT+ and BAT- sit on a ground plane and a wide pour. Practise on a spare bare board, pre-tin pad and wire, and use a
large chisel tip (BRINGUP section 0).

Circuit results on the routed board, ngspice against LTspice within 0.85 %, except the 30 ns edge (7.2 %, time-step
dependent) (RELEASE):

| Circuit | Result |
|---|---|
| c6 fuses | A 1 mOhm short opens a 20 A fuse in 16 to 31 ms, a 20 mOhm short in 241 to 876 ms, two packs, published average curve (sim) |
| c6 resistive fault | From about 40 mOhm at a 3.40 V cell and 55 mOhm at 4.35 V, may not open within about 100 s, at up to about 220 W (sim) |
| c7 bank at 24 A | Drifting ESC clocks 2.29 A per capacitor, 60 to 84 % of rating; locked clocks 4.70 A, 123 to 172 % (sim). Pads no lower than 2.86 V at a 3.60 V cell and 2.56 V at 3.30 V (sim) |
| c7b braking at 24 A, full 4.35 V packs | Capacitors 4.69 V, 4.90 V with one fuse open, against 6.3 V (spec). Matrix pads 5.05 V averaged over 1 us, 5.92 to 6.25 V on the 30 ns edge (sim). The Matrix input limit is unpublished |
| c8, c12, c13 5 V feeds | MaixCAM pin with the 24 A ground bounce: 4.443 V lowest from 4.90 to 5.10 V set points on a 7.5 nH battery lead (the 10 mm rule), 43 mV over, 4.424 V at 15 nH, 24 mV over, limit 4.40 V (sim, c13, LTspice standard.bjt 2N3906 (NXP, TR 250 ns), 10 uF module capacitance est; the bring-up check decides); 4.280 V at 15 nH and 4.370 V at 7.5 nH with a 4.7 uF module, both under (sim). 4.700 V at 4.90 V with a quiet ground (sim, c12). Flow pin 4.38 V lowest while braking on a 15 nH battery lead, 4.52 V or more at 7.5 nH, limit 4.5 V (sim) |
| c9 I2C | Lead modelled at 90 mm. Rise 15 to 40 ns against 120 ns; lowest level +0.20 V against -0.5 V (sim) |
| c11 UART at the XIAO | Worst level 0.428 V low, 2.872 V high against 0.825 and 2.475 V: 0.397 V margin with J3 along BAT+, 0.504 V with it clear, the build rule (sim, RESULTS_rev_e_fit) |
| Copper | Battery path 1.61 mOhm both poles with two packs, 39 mV and 0.93 W at 24 A (calc, `docs/copper_results.md`). Still air, 25 C room: 55 C at the hottest point in hover, 78 C after a 10 s two-pack burst at 24 A on 35 um copper, 63 C on 70 um; a capacitor pad reaches 105 C after 36 s of it held (calc) |

Consequences, as operating limits (BRINGUP section 10):

- One current limit: 6 A per motor, 24 A total. The 28 A mode is gone. The limit-current step of MOTOR_TEST.md
  proves it (section 5).
- Matrix battery pair 10 mm or shorter and laid together (about 7.5 nH, est): hard rule, no power on a longer pair
  (BRINGUP section 0 step 6). At 24 A and a 4.90 V set point the flow pin (limit 4.5 V) is 4.52 V or more at 7.5 nH
  and 4.38 V at 15 nH braking; the MaixCAM pin 4.443 V and 4.424 V; the XIAO UART margin 0.64 V and 0.50 V (sim).
- Charge every pack to 4.20 V only, with the TP4056 (BRINGUP section 10).
- Packs on: never plug the MaixCAM's USB into a PC or a charger, unless the cable's VBUS (red) wire is cut (BRINGUP
  section 6 row 2b).
- The stepped burst (BRINGUP section 9; 6, 12, 18 and 24 A) is a no-fly gate: no flight, tethered or free, until every
  step has passed and is logged.
- No continuous burst over 10 s, even with drifting ESC clocks. The capacitor rating is a heating limit.
- One-pack flight is prohibited. If a fuse opens in flight, land at once: the other fuse then carries the full burst.
- The fuses clear hard shorts only. Inspect after any smell, heat or sag. Keep each pack lead, A30 and pigtail short,
  strain-relieved and apart: the fuse protects nothing upstream of itself.
- Packs stay connected under power: the ESC's braking current needs the cells.
- A polymer capacitor can fail short. The fuses then open and the aircraft drops: first flights over the foam mat.
- There is no reverse-polarity protection. Meter every hand-made A30 lead before first connection.

Ground return. The only ground between carrier and Matrix is the factory BAT- lead. At 24 A the Matrix ground swings
against the carrier ground by about +/-0.2 to 0.33 V (1 us average), with 20 ns spikes to about +/-0.8 V at each ESC
edge (sim, est lead and 30 ns edges, RESULTS_rev_e). The earlier 1.1 V was a scaling of the 28 A figure, not a simulation.
With C5 (220 pF) fitted, the worst XIAO receive level is 0.43 V low and 2.87 V high against 0.825 and 2.475 V with the
J3 lead along BAT+, 0.397 V of margin, and 0.504 V with it clear, the build rule (sim, RESULTS_rev_e_fit). Run the UART at real current on the tethered stand and
pass on `fc_rx.dropped()` (step 6; BRINGUP section 9, a no-fly gate). There is no second ground wire: a thin one would parallel BAT-
and carry motor return current.

Plugs (PCB_SPEC section 7; BRINGUP section 4). Three JST-SH 4-pin sockets at X -8, 0 and 8, Y 52.40, mouths toward
the tail edge. Every plug has pin 1 on ground and pin 2 on its supply.

| Plug | Silk | X | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Lead |
|---|---|---|---|---|---|---|---|
| J6 | MAIX | -8.0 | GND | 5V_CAM | MaixCAM RX, A18 | MaixCAM TX, A19 | SH 4P, all four wires |
| J5 | FLOW | 0.0 | GND | 5V | Flow TX | NC | SH 4P, wire 4 cut |
| J3 | FC | 8.0 | GND, no wire | 5 V only through JP2, no wire | Matrix TX | Matrix RX | SH 4P, wires 1 and 2 cut at the Matrix end |

The three sockets are the same part, so a lead fits any of them: read the silk before mating. No insertion can reverse
a supply. A MaixCAM on its own USB, plugged into FLOW, or into FC with JP2 closed, joins its 5 V to the rail with no
diode: keep JP2 open and unplug the MaixCAM's USB before moving its plug. Tie each plug to the body.

Range sensor pads (PCB_SPEC section 5 and final review; BRINGUP sections 0 and 4). Four through-hole pads at X 14.0,
2.0 mm pitch, 0.7 mm hole, 1.4 mm pad, under the TOF silk, beside the unfused 2+ input:

| Pad | Y | Net | Pololu 3417 pin |
|---|---|---|---|
| WP11, square | 16.15 | GND | GND |
| WP12 | 18.15 | 3V3 | VIN |
| WP13 | 20.15 | SDA | SDA |
| WP14 | 22.15 | SCL | SCL |

- Solder the range wires first, before the Matrix and pack leads: four 28 AWG wires in four colours, each 80 mm or
  less, soldered at both ends. Record the colours. Route them apart from the pack leads.
- Meter each range pad to the 2+ pad: no continuity tone. A chirp that stops is the bank charging. Meter each module
  pin to its pad, then the six wire pairs: no continuity tone.
- The r4 route to the turned module is 67.7 to 71.8 mm per wire (calc, `quatrefoil_r4/build/pololu_fusion_run1.json`).
  RELEASE's 76.7 mm (calc) is the route through the earlier r2 frame.
- LPn, INT, I2C_RST and VDD stay unwired (`cad/concepts2/quatrefoil_r4/build/r4_pololu.py`). Read LPn high on the
  module before soldering; a floating LPn costs one more joint (PCB_SPEC section 11).
- I2C runs at 400 kHz on D5 (SCL) and D10 (SDA), both pads at drive strength 0 (`TOF_I2C_DRIVE`, circuit 9). The
  VL53L5CX answers at 0x29. With no rear sensor there is no address change.
- BRINGUP section 0 accepts a module only with 3.0 to 3.6 V IOVDD or a level shifter. The Pololu carrier's regulator
  and level shifters (2.5 to 5.5 V (spec) input) come from Pololu's listing and are not filed in the repository:
  confirm them before soldering.

XIAO sockets (PCB_SPEC section 5). The XIAO plugs in components up, USB-C toward +Y (the plugs). Check the map
against Seeed's pinout drawing before the first fit.

| Y | X1, X -7.62 | X2, X +7.62 |
|---|---|---|
| 48.12 | 5V | D0, no connection |
| 45.58 | GND | D1, flow RX |
| 43.04 | 3V3 | D2, no connection, no pull-up |
| 40.50 | D10, SDA | D3, TX to the Matrix |
| 37.96 | D9, RX from the MaixCAM | D4, RX from the Matrix |
| 35.42 | D8, TX to the MaixCAM | D5, SCL |
| 32.88 | D7, no connection | D6, no connection |

The XIAO also fits turned 180 deg, which puts D6 on 5V_XIAO. Key it once, before the first fit (BRINGUP section 5):
clip the D7 header pin flush with the underside of its header plastic (stub 0.2 mm or less) and press one cut 0.64 mm
header pin into socket X1 contact 1 at (-7.62, 32.88), its top 0.2 to 0.5 mm below the socket's top face. Offered
reversed without force, the XIAO must stand clear by 4 mm or more. Then, before the first power with the XIAO fitted,
and after every re-seat:

1. Point the USB-C end at the USB arrow in the top silk.
2. Meter the 5VX test pad to the XIAO's 5V pin: continuity.
3. Meter the 5VX test pad to the XIAO's D6 pin: no continuity tone. A tone means the XIAO is reversed: take it out.

D6 and D7 carry the XIAO's boot log and stay unconnected. D2 is a strapping pin: nothing may pull it up (BRINGUP
section 2, check 8). The tail posts at H5 (-10.7, 48.2) and H6 (10.7, 48.2) carry the retainer; they must be
non-conductive and clear of the J3 and J6 solder fillets on the printed part (RELEASE).

Links:

- Betaflight: MSP at 115200 on a free Matrix UART with both pads, function mask 0 in `serial`, never the mask-64
  receiver port. Which UART is free is open: the CLI file says UART1, the 4IN1 listing says UART2 (PCB_SPEC section
  16, item 4).
- MaixCAM: XIAO D8 and D9 (UART2 on the ESP32-S3) to A18 and A19, 460800 baud 8N1, framing in section 10. Confirm the
  MaixCAM Lite pin positions on arrival (RELEASE, confirm item 11). The GC4653 plugs into the MaixCAM's camera
  connector on the 150 mm FFC.
- Flow: the 3901-L0X TX to XIAO D1 at 115200. Its idle TX must read 3.45 V or less before it is connected (BRINGUP
  section 6).

Test pads on the bottom, 1.0 mm round, none facing the Matrix: VBAT, GND, 5V, 5VX, 5VC, 3V3, FTX, FRX, CRX, CTX, FLW,
SCL and SDA (BRINGUP; positions in the release's `docs/tp_positions.txt`).

5 V supply. The Matrix regulator's rating, set point and stop voltage are not published.

| Load on 5V_IN | Draw |
|---|---|
| XIAO, Wi-Fi transmitting on the ground | up to about 350 mA (est) |
| 3901-L0X | a few tens of mA (est) |
| Range sensor, through the XIAO's 3V3 | 150 mA (est, the c8 input) |
| MaixCAM | about 1.6 W (est) at 5 V |

D1 and the ideal diode Q10 keep the XIAO's and the MaixCAM's USB from back-feeding the rail (ELE-12; BRINGUP section 6, checks 1 and
2). Q10 does not stop the rail feeding a PC: no MaixCAM USB to a PC or a charger with the packs on, unless its VBUS wire is cut (BRINGUP section 6 row 2b). The 5 V margin rests on the unpublished set point, the 24 A ground bounce and the MaixCAM's input capacitance (c13 above; BRINGUP section 9). Measure the MaixCAM pin at the module under real
load at a 3.30 V cell, with a scope on the pin for the dip (BRINGUP section 7, check 1; step 14). On a fail, a Pololu
U3V16F5 boost feeds the MaixCAM alone (PCB_SPEC section 9). The XIAO's 3V3 at the range module is [SIM-11 pending].

Battery thresholds (PCB_SPEC section 9; BRINGUP section 8):

| Setting | In the firmware | Rule before flight |
|---|---|---|
| Committed landing, loaded, at the flight controller, 2 s | 3.15 V | At or above the bench stop voltage + 0.52 V |
| Throttle cap, loaded, 2 s | 3.30 V | At or above the landing threshold + 0.15 V |
| Take-off refused, read disarmed | below 3.60 V | |
| Betaflight `vbat_warning_cell_voltage`, `vbat_min_cell_voltage` | 330, 315 | Warnings only |

The firmware values satisfy the rule only for a stop voltage of 2.63 V or lower. At 24 A with locked clocks the pad
minimum sits up to 0.42 V under the loaded reading (sim, release d; release e's minimum is 14 to 17 mV lower, RELEASE):
about 2.71 V at the landing threshold (calc). That is above the 2.5 V
stop assumed in c8 (est) and below the 2.85 V BetaFPV states for a newer board. Example: a 2.85 V stop gives a landing
threshold of 3.37 V and a cap of 3.52 V (calc). Find the stop voltage on the bench (BRINGUP section 8, in step 5 of section 7) and
set both thresholds from it before flight.

Packs. Charge to 4.20 V only, never in a 4.35 V LiHV mode (OPS-03). Rev A has no hot-plug interlock (PCB_SPEC
section 9):

| Pack mismatch at connection | Cross current |
|---|---|
| 0.05 V | about 1.1 A (sim) |
| 0.30 V | about 6.6 A (sim) |
| 0.75 V | about 17 A (sim) |

The fuses do not open on these. Keep the packs as a numbered pair, charge them together, meter each at its plug, and
connect the second only within 0.05 V.

Antenna. On carrier release f the Matrix stands with its arrow rear left, `align_board_yaw` 225 (betaflight_matrix1s.txt,
board alignment block). Keep packs, A30 leads and tall parts 15 mm or more from the ELRS wire (PCB_SPEC section 15). In
body r6 the element is 13.4 mm from the Matrix PCB (CAD), under that rule: owner decision open. [SIM-10 pending].

Hand joints (PCB_SPEC section 11): 25 with the motors plugged into the Matrix sockets (route A of decision D2), 37 if
the motor-contact check fails.

| Joints | Where | Count |
|---|---|---|
| 1, 2 | Matrix factory battery lead, plug cut off, 10 mm or shorter and laid together (hard rule), to BAT+ and BAT- | 2 |
| 3, 4 | 28 AWG link, Matrix 5V pad to 5V_IN | 2 |
| 5, 6 | J3 lead to the Matrix UART TX and RX pads | 2 |
| 7 to 10 | A30-F pigtails of both packs, + and -, at the carrier | 4 |
| 11 to 13 | J5 lead to the flow sensor's 5V, GND and TX | 3 |
| 14 to 17 | J6 lead to the MaixCAM's 5V, GND, A18 and A19 | 4 |
| 18 to 21 | Range wires at the carrier pads | 4 |
| 22 to 25 | Range wires at the Pololu 3417 | 4 |

Route A: mate one real GTS plug with a Matrix socket and pass 4.0 A for 15 min from the bench supply. Accept at
20 mOhm or less across the mated pair and 25 K or less rise on the housing (proposed limits). A failed check puts the
12 motor joints back (37). Add 2 if the factory battery lead is too thin or short, 1 if LPn floats. No IC, castellated
module or fine-pitch part is hand-soldered.

Power-up. The 3901-L0X needs its lens more than 2 cm (spec) from the ground at power-up to initialise the flow
sensor. Power the aircraft up on a 3 cm block.

## 5. Betaflight configuration (2026.6.2 exactly)

Earlier versions hold the last MSP values forever when the companion stops; later ones change the `serial` command.
Check the version on the Configurator's status bar before anything else. The checked CLI is
[betaflight_matrix1s.txt](betaflight_matrix1s.txt), written for the 4IN1 (target BETAFPVG473) with the two-pack
battery block, the 24 A comments and the first-hover PIDs in all four profiles. The lines the companion depends on:

```
serial UART1 1 115200 57600 0 115200    # the free UART with pads (read `serial` first; never the mask-64 port)
set serial_update_rate_hz = 500         # one MSP command per run; the companion sends two per 20 ms
set msp_override_channels_mask = 15     # roll, pitch, throttle, yaw (AETR) from MSP
set msp_override_failsafe = OFF
set force_battery_cell_count = 1        # two packs in parallel, 1S forced
set vbat_max_cell_voltage = 430
set vbat_warning_cell_voltage = 330     # warnings only; the companion caps and lands
set vbat_min_cell_voltage = 315
set angle_limit = 25                    # per axis, every profile; MUST equal CompanionConfig::angle_limit_deg
set motor_output_limit = 70             # every profile; provisional until the limit-current step in MOTOR_TEST.md
set rates_type = ACTUAL
set roll_rc_rate = 50                   # rc_rate = srate, expo 0: angle mode maps stick to angle linearly
set roll_srate = 50
set roll_expo = 0
set pitch_rc_rate = 50
set pitch_srate = 50
set pitch_expo = 0
set yaw_rc_rate = 20                    # 200 deg/s, linear: CompanionConfig::yaw_rate_full_dps
set yaw_srate = 20
set yaw_expo = 0
set thr_mid = 50
set thr_expo = 0                        # linear throttle; the companion maps 1050 + 950 x t (min_check 1050)
feature -AIRMODE                        # on by default; the aircraft sits armed at zero throttle on the floor
save
```

The rest of the file:

| Setting | Value | Why |
|---|---|---|
| `vbat_sag_compensation` | 100, every profile | In 2026.6.2 it lowers the output ceiling only above 3.30 V (REVIEW item 30) |
| `pid_process_denom` | Not set | Betaflight sets it for the gyro fitted; 2 halves a BMI270 loop (REVIEW item 90) |
| `motor_pwm_protocol`, `dshot_bidir`, `motor_poles` | DSHOT300, ON, 12 | RPM filter on the GTS V3 (12 poles) |
| `motor_idle`, `dyn_idle_min_rpm` | 550, 66 | Move the floor to a quiet gap in the gate 3 idle spectrum; the frame modes (STR-06) |
| First-hover PIDs, every profile | Roll 27/30/42, pitch 28/30/43, `d_max` equal to d; yaw 45/30; TPA mode D, 65 at 1800; `angle_p_gain` 50 | Prediction only (`sim/pid_tuning`, `docs/record/notes/pid_tuning.md` section 7). Measure the motor lag first and use its row from the file |
| `acc_lpf_hz` | 25 | The height filter is tuned against it |
| `blackbox_sample_rate` | 1/8 every flight; 1/2 only for gate 3 and filter work | Half rate fills the 16 MB flash and loses the end of a flight (SW-04) |
| `failsafe_procedure`, `failsafe_delay` | DROP, 5 (0.5 s) | A drop from the 1.0 m ceiling meets the floor at about 4.4 m/s (calc). AUTO-LAND only after gate 3 and a gate 5b, radio off at 0.5 m over the mat, 5 of 5 (DECISIONS section 2, item 6) |
| `aux` | ARM on AUX1 high, ANGLE always on, MSP OVERRIDE on AUX2 high; both on latching two-position switches | A momentary ARM disarms the moment a finger lifts (REVIEW item 8) |
| Board alignment | `align_board_yaw` 225, `motor_output_reordering` 3,2,1,0. Motor 1 rear right in ESC4, 2 front right in ESC3, 3 rear left in ESC2, 4 front left in ESC1 | Matrix arrow rear left on carrier release f, body r6. Sign and order read from the 2026.6.2 source; props-off check in the CLI file before any prop |
| `rssi_channel` | 0 | Setting it stops the CRSF link-statistics updates (REVIEW B15) |

Current limit. One limit: 6 A per motor, 24 A total (RELEASE; BRINGUP section 10). `motor_output_limit = 70` is
provisional: about 6 A (est) per motor and 24 A (est) for four at the limit, from the vendor table; four motors at full
output draw about 43 A (est). The limit-current step of MOTOR_TEST.md sets it, on the built carrier with both packs
and the meter in each pack's negative lead in turn. The Motors tab bypasses the limit: burst to slider 1000 + 10 x L
(1700 at 70, DShot 1447 (calc)) and never higher. Stop at once if either pack reads over 4 A (8 A for the motor).
Write the measured current into the comment above `motor_output_limit` and drop the word "provisional".

Modes tab: after saving, read `msp_override_channels_mask` back. Betaflight clears the bit of the AUX channel that
carries MSP OVERRIDE and drops the mode if the mask reaches zero; it raises no error for a mismatch.

Radio: ExpressLRS 3.x on the LiteRadio 3 and on the board's receiver, packet rate D500 (F1000 if D500 is not
offered), the regulatory domain the same on both ends. LNK-04 is read on the Configurator's Receiver tab over USB:
uplink LQ appears as AUX11 (channel 15), 2012 us at 100 % and about 1961 us at 95 % (calc, REVIEW B15). The LiteRadio
has no screen, so downlink LQ is not read. The uplink margin in the Quatrefoil is [SIM-10 pending].

ESC: Bluejay 0.21 or later, with its start-up power limit and temperature protection set (SW-09, DECISIONS section
3), read in the ESC configurator before flashing.

## 6. Frame

Quatrefoil r3 (`cad/concepts2/quatrefoil_r3`): Fusion model `quatrefoil_r3.f3d`, STEP and STL per part, built by the
staged scripts in `build/` (`r3_layout.py` holds the packaging table, `r3_checks.py` the checks). Every carrier value
comes from `hardware/carrier/design.py`, and r3 fits release d with no clash in CAD (CHANGELOG.md, 23 November). Release e keeps the outline, holes, connectors
and sockets (RELEASE); its duct gap is 1.133 mm with the r3 body's placement, limit 0.78 (calc).

Plates, sliced for the Bambu P1S, PLA, Textured PEI at 55 C, nozzle 220 C (`print/slice_report.json`):

| Plate | Parts | CAD mass | Filament with supports | Time |
|---|---|---|---|---|
| `print/P1_frame.3mf` | Frame shell with the four lip-duct guards | 23.03 g (calc) | 29.87 g, 8.1 g of it support (est) | 1 h 41 min (est) |
| `print/P2_cap.3mf` | Cap | 5.74 g (calc) | 18.75 g, 13.39 g of it support (est) | 1 h 35 min (est) |
| `print/P3_tray_small.3mf` | Tray, camera adapter, XIAO retainer, tail pin | 6.20 g (calc) | 9.85 g, 3.91 g of it support (est) | 56 min (est) |

Print P3 as `print/P3_tray_r4.3mf` (the r4 tray with the Pololu mount; 57 min, 9.97 g plus 3.91 g of support,
Bambu Studio). `P3_tray_small.3mf` holds the r3 tray and is not printed. Print the cap only after the thermal result below.

Layout (`r3_layout.py`, x forward, y left, z up from the frame's underside):

| Item | Value |
|---|---|
| Motors | 114 mm (spec) wheelbase, at (+/-40.31, +/-40.31) mm |
| Guards | Lip ducts: prop radius 25.4 mm, inner radius 26.25 mm, tip gap 0.85 mm (calc); lip radius 2.5 mm; outer wall 0.77 mm |
| Outline | Nose wall at x 74.25 mm, tail wall at x -83.2 mm, on the centreline |
| Carrier and Matrix | 2.0 mm toward +y of the motor centre; Matrix on its dampers over the carrier's open fork |
| Packs | Two bays, divider at x -10.4 mm, set for zero pitch moment; 0.5 mm foam each side; a puncture shield over the Matrix, slotted for air (`r3_build.py`) |
| MaixCAM | In the +y arm, low in the floor window |
| Camera | GC4653 on its adapter; tilt 0 to 20 deg about a pivot 9.0 mm ahead of the board back |
| Flow lens | On the centreline, 35.0 mm ahead of the motor centre, 0.85 mm above the frame's underside |
| ELRS element | The stock 31 mm U.FL antenna, diagonal across the arm crest |

Checks on the exported meshes (`r3_checks.py`; `build/fov.json`, `build/walls.json`):

| Check | Result |
|---|---|
| Camera field, 51 x 81 deg, at 0, 5, 10, 15 and 20 deg tilt | 0 of 27,675 rays blocked at each (calc) |
| Range field, 45 x 45 deg, r3 module position | 0 of 22,869 rays blocked (calc) |
| Flow cone, 42 deg | 0 of 485 rays blocked (calc) |
| Frame walls under 0.75 mm | 125.1 mm2 (calc); thinnest 0.56 mm; 0.66 mm at the motor-mount ligaments |
| Cap and XIAO retainer | Thinnest 0.75 mm |

Front range mount (r4, `cad/concepts2/quatrefoil_r4/build/r4_pololu.py`). The Pololu 3417 sits in the r3 nose turned
90 deg: pin row up, VDD toward the aircraft's left, sensor on the r3 bore axis, held by one M2 x 5 screw and a hook on
the tray. Frame and cap are the r3 solids. Only the tray's range mount changes, and the outer shape is unchanged.

| Fusion interference run (`pololu_log.txt`) | Result |
|---|---|
| Camera tilt 0, 5, 10, 15 and 20 deg, with the +0.3 mm tolerance solids | No clash (run 3, 29 Nov) |
| Full assembly at 10 deg, 52 bodies | No clash |
| Install sweep of the tray against the frame | No clash |

Run 1 (`pololu_log_run1.txt`) found a 0.004 mm3 overlap of the module's parts with the nominal field at every tilt.
Tray r4 5.79 g (calc, 4671.6 mm3 at 1.24 g/cm3) against 5.68 g for the r3 tray.

Board airflow. The Matrix keeps its underside air path over the open fork (PCB_SPEC section 3). The cap has four vent
slots (`r3_build.py`). The thermal model of the boards under the closed cap is [SIM-04 pending]; DECISIONS section 1
requires it before the cap is printed.

Guard choice (AERO_STUDY section 7). The lip duct is estimated at +4.6 % (sim) endurance against the plain ring
(10th to 90th percentile -1.5 to +11 % (sim)), mass counted, on frame B. The open-rotor CFD agrees with momentum
theory within 5 to 7 % (sim) over three meshes; the ducted numbers have no such check. On the assembled Quatrefoil the
four ducts carry +92.0 mN at 0.32 N per disk (sim) (cfd.md section 6). Coupon C on the stand has the same 0.85 mm gap.
The stand decides (MOTOR_TEST.md, Guard comparison).

The guards are edge guards (`docs/record/notes/safety_noise.md` finding 2). They stop a finger, a hand or a wall in
the rotor plane. A 12 mm finger reaches a blade from above and below. Never catch or hold the aircraft by its guards
while armed. Contact speeds at this mass and the effect of the keep-out are [SIM-09 pending].

Strength and modes. The only FE so far is of frame B v3.4. Its figures stand until the Quatrefoil FE reports
(static, modal, the 0.66 mm ligaments, drop) [SIM-05 pending] [SIM-07 pending]:

| Frame B v3.4 result | Value |
|---|---|
| Squeeze that closes the worst-case tip gap | 3.4 N (sim) |
| Guard holds against a head | below about 0.5 to 1.3 m/s (sim) |
| Wall contact that puts a blade into the wall | over about 0.13 to 0.36 m/s (sim) |
| First crack, flat landing on a hard floor | 0.62 to 0.74 m/s (sim) |
| Range-loss landing from the 1.0 m ceiling at 110.2 g | 1.42 to 1.47 m/s (sim) at the floor |
| First elastic modes, cell and motors on | 48.9 to 74.7 Hz (sim), under the 80 Hz (spec) target (STR-06) |

Fly first flights over a foam mat and keep two spare frames (STR-03). The carrier tail must be held at H5 and H6:
held only at the Matrix screws, its first mode would be near 70 Hz (calc, PCB_SPEC section 4). The working check is
the gyro spectrum of the first tethered hover: no gyro peak within 5 Hz of an idle rotor harmonic on a frame mode,
and `motor_idle` raised if one is.

## 7. Bring-up, gates and operating rules

Log each step before the next: date, packs, room temperature, result, who. Props stay off the aircraft until step 6;
the stand runs of steps 4 and 5 use one motor in a guard coupon on the built carrier. Stage 1 (steps 1 to 7) flies the airframe on the
bench source. Stage 2 (steps 8 to 18) puts the onboard stack in the loop. Stage 3 (steps 19 to 21) is software. Work
can stop cleanly at a stage boundary.

The carrier's own checks are BRINGUP. Stop at its first failure and diagnose it.

| BRINGUP section | Check | Step |
|---|---|---|
| 0 | Soldering order: range wires first, range pads metered to 2+, pack leads, then BAT+ and BAT- | 4 |
| 1, 2 | Visual (capacitor polarity: black bands toward -X on C1 and C3, +X on C2 and C4; D1's band; Q10, Q11 and Q12 leads; F1 and F2 at 20 A, JP2 open, C5 fitted); meter with nothing plugged in | 4 |
| 3 | First power with no modules: through 10 ohm, under 50 mV across it after 2 min; Matrix leads metered to their test pads; Matrix on, 5V 4.90 to 5.10 V on a 4.20 V supply (bringup section 9) | 4 |
| 4 | Lead pin order metered before mating, the TOF row included | 4 |
| 5 | XIAO key and direction | 4, and after every re-seat |
| 6 | USB isolation of D1 and of the MaixCAM feed, and the MaixCAM USB rule; flow idle TX 3.45 V or less; packs within 0.05 V | 5 |
| 7 | MaixCAM pin 4.40 V or more at a 3.30 V supply; XIAO 3V3 3.23 to 3.37 V; SCL on the scope; MSP, flow and MaixCAM frames received; C1 thermocouple in TH-1 | 5, 14, 15 |
| 7a | Range zone direction by hand | 9 |
| 8 | Matrix regulator stop voltage; battery thresholds set from it | 5 |
| 9 | No-fly gate. MaixCAM input capacitance, then the stepped burst (6, 12, 18 and 24 A): UART, MaixCAM and flow 5 V pins, and the braking peak, on the tethered stand | 6 |

| Step | What | Pass |
|---|---|---|
| 1 | JLC's written answer to JLC_MESSAGE.txt; then the order (ORDER_LEAN.md section 1). Print the thrust stand and guard coupons of MOTOR_TEST.md (Kit), at the 1.2 mm counterbore, while the parts travel | Every line received against ORDER_LEAN.md; every part weighed on the 0.01 g scale; the MaixCAM with its camera 16 g or less |
| 2 | Flight board on the bench (BUILD.md section 1): gyro read, Betaflight 2026.6.2 flashed, CLI loaded, Bluejay 0.21 or later, radio bound | Version 2026.6.2; `diff all` saved; `msp_override_channels_mask` reads 15; ExpressLRS 3.x at D500 on both ends; gate 0 |
| 3 | Carrier: BRINGUP sections 0 to 5. Print P1 and P3 (`P3_tray_r4.3mf`); print P2 after the thermal result [SIM-04 pending]. Assemble into the frame after step 4 | Every BRINGUP check of sections 0 to 5 passed and logged; every A30 lead metered before mating; weighed 130 g or less once assembled (PER-02) |
| 4 | Motor test (MOTOR_TEST.md) on the carrier at the hover point of about 32 g per motor | Throttle authority: 0.80 or less of the limited range at 3.40 V and 0.85 or less at 3.15 V (else the owner's choice of MOTOR_TEST.md); coupon C's g/W recorded |
| 5 | BRINGUP sections 6 to 8 with every 5 V load on (the MaixCAM running its pinned image); gates 0, 1, 2, 2b, 2c; the limit-current step of MOTOR_TEST.md on both packs through the carrier | Each passes and is logged; the stop voltage recorded and both battery thresholds set from it; one motor 6 A or less at the limit |
| 6 | BRINGUP section 9 on the tethered stand; then gate 3: tethered pilot hover over the foam mat on both packs, with ballast at the tray and camera positions for any onboard part not yet fitted | BRINGUP section 9 passed and logged before gate 3: `msp-drop` does not rise at 6, 12, 18 or 24 A (24 A held 10 s or less; a fail stops at that step, C5 is already fitted); MaixCAM pin 4.40 V or more at its lowest and flow pin 4.5 V or more as a 1 us average at every step; braking peak at the BAT pads under the limit set in BRINGUP section 9; `hover_seed` set from the blackbox; no gyro peak within 5 Hz of an idle rotor harmonic on a frame mode; Betaflight's landing failsafe tried here |
| 7 | Gates 4 and 5 with the laptop over Wi-Fi as the bench source (a companion build that keeps Wi-Fi on while armed, for these tethered gates only); the radio check repeated with that Wi-Fi on | Holds 0.5 m within 0.1 m for 30 s; link loss 5 of 5 as `link_loss_policy()` says, never HANDBACK while Betaflight answers |
| 8 | MaixCAM on the bench: weighed; a MaixPy image flashed and its version pinned; person detection with tracking; full-resolution face crops; power; temperature | 16 g or less with the camera (else stop: the onboard path waits); 25 frames per second or more for 10 min; 1.8 W or less at 5.0 V; no thermal throttling and the SoC at 80 C or less in still air over 10 min; a 0.15 m card at 3.0 m measures 70 px or more in the crop channel at 5 Hz or more |
| 9 | Front range sensor on the XIAO, props off: I2C on D5 and D10, 4x4 at 30 Hz; the zone direction hand check (BRINGUP section 7a) before the bench mask (`m`) is set | 7a: all four sides correct, four printouts recorded; a mirrored pattern stops the build. Range within 5 % of a tape at 0.5, 1, 2 and 3 m on white card, grey card and the darkest clothes to be worn, lights on and off; 30 +/- 1 Hz for 10 min with 0 I2C errors; 10 of 10 clean boots with the sensor attached |
| 10 | Companion firmware for this build: shield, keep-out, blind and no-return rules, floor masking on the turned zone map, frame-age HOLD, pre-arm interlock, ground and crash disarm, protocol v3, Wi-Fi only while disarmed, decision log; REVIEW's critical items 1 and 2 and item 4; the flight simulation with a time-of-flight model | Each new rule has a host test that fails with the rule removed; the existing host tests still pass; in the simulation a commanded charge at a wall never brings a guard within 0.35 m, and a person walking toward the aircraft at 1.6 m/s gets no forward command inside 1.5 m and a committed landing as the range falls under 1.2 m [SIM-06 pending]; none of the 65 existing cases gets worse |
| 11 | Lock, target filter, geometry and follow law ported to the MaixCAM; the MaixCAM to XIAO link; latency | The Python stage 10 ms or less per 30 Hz pass; the `v` line shows source 2 and 0 CRC errors over 10 min; an LED toggled by the XIAO reaches a command in 70 ms or less on average and 100 ms or less at worst over 50 samples (VIS-03) |
| 12 | Identity on the device: face models chosen or converted, the owner enrolled through the aircraft's camera in two sessions or more, thresholds re-derived, VIS-001 re-run | 0 false accepts in the 24,110 impostor faces; the owner accepted on 90 of 100 frames or more at 3.0 m (VIS-01); in a two-person swap test the lock stays on the owner for 95 % of frames or more with 0 wrong acquisitions (MIS-02) |
| 13 | Vision parts on the printed aircraft: MaixCAM, camera on its adapter, the Pololu on the r4 tray; cable and lead routes | Each range wire 80 mm or less; no guard, prop, foot or camera inside the sensor's cone beyond the mask distance; CG within 1 mm of the thrust centre (0.94 mm (calc) on the CAD estimate); the aircraft 130 g or less |
| 14 | Gate V2-P with every load at a 3.30 V cell; LNK-04 as flown | The MaixCAM pin at the module 4.40 V or more at its lowest point for 2 min, scope on the pin (BRINGUP section 7, check 1; ELE-11), else the U3V16F5 boost; AUX11 at 1961 us or more at 10 m, nose-on and side-on, the MaixCAM running and every Wi-Fi radio off (LNK-04) |
| 15 | Gate TH-1 at the hover current, tethered, thermocouples on each pack, on the Matrix beside an ESC stage, and on C1 | Each pack under 50 C; the Matrix under 85 C; C1 inside its 105 C rating with the margin recorded (BRINGUP section 7, check 5); on a fail, a PETG cap or no cap, and the airflow change [SIM-04 pending] |
| 16 | Props-off safety gates R1 to R5, a carried-aircraft shield test and the crash disarm | R1: MSP_SET_ARMING_DISABLED stops a spinning motor (props off) within 50 ms, MSP replies hold 50 Hz; R2: a MaixCAM sending fresh sequence numbers on a frozen frame puts the XIAO in HOLD within 150 ms; R3: a silent front sensor refuses ARM; R4: the rails hold with every load (step 14); R5: no unmasked zone reads under 0.5 m in an empty room. Carried toward a wall at walking pace 10 times: forward pitch clamped within 0.1 m of the predicted distance, 10 of 10. Tipped past 25 deg on the floor with the motors spinning, props off: Betaflight disarmed within 0.5 s (SAF-21) |
| 17 | Flights with the onboard source over the foam mat: gates 3 to 5 at the real mass; gate 5 variant with the MaixCAM's power cut at 0.5 m; wall approaches; a foam board pushed toward the aircraft; system identification | Gate 5 variant: hold 2 s then land, 5 of 5. Commanded at 0.5 and 1.0 m/s toward a cardboard wall: stops with 0.3 m or more to it, 10 of 10 each. A 1.7 m board pushed toward the hovering aircraft at 0.5 and 1.0 m/s: no move toward it, no backing move, a landing started within about 87 ms (calc) of the board passing 1.2 m, 10 of 10. From the logs T 0.35 s or less and braking 2.0 m/s^2 or more |
| 18 | Gate 6 and MIS-01 with the onboard source: a consenting person indoors at walking pace, on a course written beforehand and within the pilot's line of sight | 60 s of continuous follow, 90 % or more inside 3.0 +/- 0.5 m from the onboard recording and floor marks, never closer than 2.0 m on the range log, the walk-start excursion logged. A lock that follows anyone else ends the test |
| 19 | Follow quality: the simulation re-centred on step 17's measurements and randomised over 100 to 140 g, drag 0.05 to 0.15 N per m/s and the measured latency | 90 % or more of 60 s in band, closest approach 2.0 m or more and range-loop phase margin 35 deg or more at the measured delay [SIM-08 pending]; a feed-forward or a learned policy flies only if it beats the ported law there |
| 20 | Gestures (HOLD and LAND only), recording with the attitude log, post-flight render with every other face blurred, disarmed perch | LAND gesture 10 of 10 at 3 m and no false trigger in 10 min of walking; every non-target face blurred in 300 sampled frames; perch 10 of 10: lands, props stop, stays down until the pilot cycles ARM |
| 21 | Assurance tooling on the XIAO: one decision table generating the C step, a model check and the host-test oracle | The model check finds no invariant violation and a counterexample for each seeded guard deletion; every shield intervention of a flight is in the decision log |

Gates within the steps:

| Gate | Test | Pass |
|---|---|---|
| 0 | Betaflight version; receiver bound; ARM and disarm on the latching switch (fingers off the radio for 10 s: still armed); motor direction and order in the Motors tab (props off) | All correct |
| 1 | MSP readback: companion streaming, override off, then on; `MSP_RC` shows companion values on channels 1 to 4 only, with a test pattern that differs on each channel | Exact |
| 2 | Dead sender: J3 unplugged with override on | Channels 1 to 4 back on the pilot's sticks within 350 ms, timed on the blackbox |
| 2b | ARM authority | The companion cannot change the ARM channel and never arms |
| 2c | Tilt the aircraft by hand | Telemetry roll and pitch signs match on all axes |
| 3 | Tethered pilot hover in ANGLE over the foam mat; hover throttle from the blackbox | `CompanionConfig::hover_seed` set to it |
| 4 | Tethered hover with override on, ALT_HOLD at 0.5 m | Within 0.1 m for 30 s |
| 5 | Link loss at 0.5 m: the bench source cut (stage 1), the MaixCAM's power cut (stage 2) | As `link_loss_policy()` says, 5 of 5 |
| 6 | Free hover, then follow at walking pace with a consenting person | MIS-01 |
| V2-P, TH-1, R1 to R5 | Steps 14, 15 and 16 | As listed there |
| Stop voltage, UART at 24 A | BRINGUP sections 8 and 9, steps 5 and 6 | As listed there |

Operating rules (REVIEW items 15, 21 and 37; DECISIONS section 3; BRINGUP section 10):

- Crew: two people for steps 6, 7 and 17 (pilot, safety observer), three for step 18 (pilot, subject, observer).
  Work alone only props off.
- Venue: indoors, closed and booked, everyone present told and agreed; away from sunlit windows (the range sensor
  loses range in bright light); never over or near a seated person or a child; rooms up to about 25 C until the
  board airflow change is proved. Name the venue before step 6.
- Tether for the tethered steps: two taut lines from opposite sides along +/- x to floor anchors about 0.6 m apart.
  Never use a vertical line, and never tether from above: either crosses the flow sensor's view and the range cone.
  Foam mat under every flight until the landing failsafe has passed.
- Bench work with props off: under about 3 min, or with a fan on the flight board.
- Packs: both on every flight. One-pack flight is prohibited in rev A. A numbered pair, charged together at 4.20 V,
  metered at the plug, the second connected only within 0.05 V. No continuous burst over 10 s.
- Pre-flight, every flight: each prop pulled by hand; a 0.40 mm feeler round each guard; the range sensor's window
  clean and nothing in its cone; the range wires and pack leads clear of the flow lens; both U.FL antenna plugs seated; the
  XIAO seated with its USB-C at the arrow and the retainer fitted; J3, J5 and J6 seated and tied; both A30 leads
  intact; both packs read disarmed at 3.60 V or more; both radio switches off.
- **Ground time (est, sim, `sim/thermal_cht/RESULTS.md` 9.3):** landed in still air with the motors off and the electronics on, PLA
  reaches 54 C in about 40 s, the MaixCAM chip 70 C in about 75 s and the Matrix 80 C in about 4 min, at 25 C; at 30 C PLA in about
  15 s from a hot start. Unplug both packs at once after landing; no powered waiting on the ground. Not measured: the first bench
  thermocouple run sets the real limit.
- Arming order: radio on, ARM and override off, throttle low; both packs plugged in with the aircraft on its 3 cm
  block; everyone back to 3 m; ARM on (props idle; if they do not start, the interlock is holding: disarm and look on
  the bench); override on, and the companion takes off by its own ramp only when its take-off conditions hold. Its
  take-off rule is being changed for REVIEW item 1: check this order against its host tests before step 17.
- Landing order: the companion lands (LAND gesture, battery, link loss) or the pilot flips override off and flies it
  down. After touchdown the companion disarms Betaflight, and the pilot flips ARM off as well. Approach only once the
  props have stopped and ARM is off. Unplug both packs and meter them.
- If a fuse opens in flight, land at once.
- Disarm at once after any crash, on the radio, whatever the companion is doing. Check the motor joints, the pack
  leads and the ESC after any jammed prop. Inspect the carrier after any smell, heat or sag: a resistive fault may not
  open the fuses.

Deployment ready means: steps 1 to 18 passed and logged, every safety requirement in REQUIREMENTS.md at MET or
dispositioned in its Known deviations table, and a logged flight-hour count with no incident. Until then the aircraft
is in test.

## 8. Companion behaviour

```
cd firmware
pio test -e native               # host tests; counts: make counts
pio run -e companion             # the XIAO companion image
```

The rules below are the companion's design. Those marked "being written" are the additions for this build (FRONTIER
section 6.2, `firmware/src/companion`); no host-test evidence for them is cited yet (REQUIREMENTS.md).

Command sources. In flight the commands come from the MaixCAM over the UART; on the bench the laptop over Wi-Fi is
the second source, never both at once (LNK-03, section 10). The access point runs only while Betaflight reports
disarmed (being written); a build that keeps it on while armed is used only for the tethered gates 4 and 5 of step 7.

Link loss (`src/companion/link_policy.cpp`): below 0.15 m, land; otherwise hold height for 2 s (rides out dropouts;
FOLLOW resumes when commands return), then land. A link-loss landing runs to the floor even if commands return, and
GROUNDED needs an operator un-arm and re-arm. Worst case from the 1.0 m ceiling: about 5 s to touchdown (4.9 s (sim)
at 110.2 g, `sim/deploy_sil/README.md`; at this build's mass [SIM-07 pending]). Each branch has a host test. Known
defect: during the hold one invalid range frame returns HANDBACK while Betaflight still answers, which gives the
aircraft to the throttle stick. The fix lands blind instead (REVIEW item 4, SAF-14 PARTIAL, FMEA F-58).

Frame age (being written): every protocol v3 command carries its camera frame's exposure stamp. A command whose frame
is more than 150 ms old is flown as HOLD, so a frozen pipeline that keeps sending fresh sequence numbers cannot keep
the aircraft following (SAF-19).

Front zone map. The Pololu sits turned 90 deg, so `TOF_FRONT_TURNS_CW = 1` (`firmware/src/companion/tof.h`): driver
zone row r, column c lands on wire row 3 - c, column r. Wire row 0 is the top of the view and column 0 the aircraft's
left. The map comes from ST DS13754 Rev 13 Figure 17 and section 7.1.3, Pololu drawing 0J1873 and the r4 mount.
`vision/pursuit/rangefuse.py` carries the same constant. It has not been checked on a sensor: BRINGUP section 7a,
step 9. All four sides wrong the same way: change the constant in both files together (each +1 turns the printed
pattern a quarter turn anticlockwise). Left and right swapped with up and down right: stop, the mount or the
derivation is wrong.

Shield (being written, `src/companion/shield.{h,cpp}`, `tof.{h,cpp}`; SAF-17, SAF-18). On every tilt command,
whatever its source, the HOLD lean included:

- toward each sensed sector the approach speed is held under v_max(d) = a (-T + sqrt(T^2 + 2 (d - C) / a)), with
  T 0.35 s (est), a 2.0 m/s^2 (est) and C 0.35 m (est) until the system-identification flights (step 17) measure T
  and a: 1.6, 2.0 and 2.6 m/s (calc) at 1.5, 2 and 3 m. Toward a measured return the lean also carries the
  deceleration that holds v_max as d shrinks, a v / (v_max + a T) (calc); without it the SIL's 12 deg charge at a wall
  stopped 0.091 m from it (sim, 29 Nov);
- no forward command while any counted front return is under 1.5 m, the followed person included (one exception, a
  lean that brakes motion away from the person, ending at zero speed: the rear code paragraph below). Under 1.2 m the
  aircraft backs away only if a rear sensor is fitted, streaming and clear far enough to stop in; otherwise it holds at
  once and makes a committed landing once two front frames in a row (67 ms, calc) have shown it. This build has no rear
  sensor, so the aircraft never backs away blind;
- a fitted sensor silent for 100 ms makes its sector blind: 0.3 m/s toward it, and ARM refused until it streams;
- a zone with no return counts as an object at the range the sensor is guaranteed to see a dark target at, at the
  ambient light it reports. Floor returns are recognised from height and attitude and ignored: the sensor's height is
  the lens height plus its offset from the lens at that attitude, and the floor's nearest point is taken at the low end
  of the height filter's own uncertainty beyond its settled 1.7 cm (calc), so a height seeded from one range sample at
  the take-off hand-over does not turn the floor into an object (the SIL landed on it, sim, 29 Nov). Zones that see a
  guard, prop or foot are masked once on the bench (step 9);
- sideways speed capped at 0.3 m/s; the 12 deg follow clamp and the 46 deg/s yaw clamp stay;
- the velocity it uses is the optical flow when valid, otherwise a drag-model bound. It only removes tilt or brakes,
  and never adds thrust.

Rear range sensor code (optional, not in the order). The three known defects of `docs/review/REAR_SENSOR_STUDY_2026-11-30.md`
section 5 are fixed in code with host tests (`test_tof`, `test_shield`, `vision/tests/test_maixcam_app.py`); nothing has
run on a sensor:

- detection (`tof_boot.h`): XSHUT held low, the front moved to 0x30, XSHUT released, a VL53L1X model ID looked for at
  0x29, XSHUT low again and the front put back. It reads no pin level, so a Pololu 3415 (1.35 V on the pin, calc) is
  found. Any doubt leaves the rear in reset and not fitted. The rear runs at 0x31, so nothing runs at 0x29;
- floor rule: a return inside the guaranteed range (0.80 m) is always an object; past it, it is the floor only where the
  beam meets the floor at the known height and attitude, within 2 deg, 0.05 m and three sigma of height (est). Nothing is
  counted past 0.80 m, an object measured farther away included. The study's wall (1.0 m behind, 0.5 m up, 12 deg nose
  up) now reads as an object;
- rear clear is 0.80 m for the companion and the vision (`REAR_CLEAR_MM`, `vision/pursuit/protocol.py`), never under the
  0.588 m (calc) stop from 0.5 m/s. An untrusted return is not clear for either.

Known defect of 30 Nov (s13 with a wall behind): the wall contact is fixed in `shield.cpp` (owner, 1 Dec; SAF-18's one
exception), with host tests (`test_shield`, `test_companion`), simulated only (`sim/simulink/ff/RESULTS_rear.md` section 7).
With a person inside the keep-out the shield took away every forward lean, so an aircraft backing at up to 0.79 m/s coasted
at the wall behind it. Now a forward lean may brake motion away from the person, ending at zero speed, nothing else
(rule 2a of `shield.h`): flow valid, rear streaming with a measured and trusted return, backward speed over 0.05 m/s (est),
at most what the rear governor asks for and at most atan((v - 0.05) / (0.5 s x g)) (est). Otherwise 0, as before. The rear
governor, and everything with no rear sensor, is unchanged. Contact with a wall 1.0 or 1.5 m behind 28 of 320 to 0 of 320, tail
under 0.35 m 279 to 164 of 320, smallest tail clearance -0.56 m to 0.15 m (sim).

Still open, and a known defect: a person walking at the aircraft at 1.6 m/s reaches it in most flights with a wall 1.5 m behind
(106 of 160, 96 before the brake) and in 10 of 40 in an empty room (vffT, realistic rear, as before) (sim). The rear governor
also still allows 0.81 m/s at 0.80 m, whose stop is all 0.80 m (calc). So no flight near people with a rear sensor.

Still open for a rear sensor: 0.80 m is guaranteed only in long mode, 100 ms, on a 17 % grey target filling the field in
the dark (spec, DS12385 Table 17); the code runs short mode, 50 ms, which has no published minimum, and the guard does not
fall with ambient light. The bench proof of the study's section 6 comes first. XSHUT is D0 (GPIO1) in code and the optional status light moved to D2 (GPIO3).

Interlock and disarm (being written; SAF-16, SAF-20, SAF-21). Betaflight's arming is held disabled over MSP
(MSP_SET_ARMING_DISABLED) until the front range sensor, the flow sensor, the MSP replies and the override mask check
out, the battery read disarmed is 3.60 V or more, and the front sensor's guaranteed range at the light it reports is at
least the 1.5 m keep-out and the about 1.44 m (calc) needed to stop from walking pace. After a committed landing on
the floor, or a tip-over on the floor or in the take-off (over 25 deg for two passes), the companion disarms
Betaflight the same way, so the props stop. Only the pilot's ARM cycle relaunches. The companion never arms and never
disarms in the air above 0.3 m. Take-off order: the companion's boot latch must take off only on the arm cycle in
order, never because a lock appeared (REVIEW item 1, FMEA F-53; being changed).

Around it (kept since 18 November): vision FAILSAFE holds for 10 s with flow (3 s without) and then makes a committed
landing; any loss of Betaflight ARMED, MSP OVERRIDE or its replies in the air latches HANDBACK; after an in-air
HANDBACK the pilot lands, and once Betaflight has been seen disarmed a re-arm takes off again; re-arming during an
operator landing that is not yet committed returns to FOLLOW, or to HOLD when the command carries FAILSAFE; a source
that restarts (sequence back at 1) is accepted after 1 s of silence. Ceiling 1.0 m until range validity against true
height has been logged. Telemetry reports HANDBACK as its own state and `loop_hz` as Betaflight poll replies per
second (50 when every poll is answered).

Take-off and landing without legs. The 3901-L0X lens sits 0.85 mm above the frame's underside (`r3_layout.py`), plus
the foam soles, below the VL53L0X's working range. The companion flies the first and last few centimetres open loop.
TAKEOFF ramps throttle at 0.5 per second (cap hover_seed + 0.15) until a height of 10 cm or more is trusted (a valid
reading under 10 cm on the floor also takes off by the ramp), aborting after 3 s. At the hand-over the ramp's surplus
over hover is carried as a feed-forward, so there is no throttle step. BLIND_LAND ramps the last throttle to zero over
0.8 s once the range is lost below 10 cm. A range lost higher up, with Betaflight still answering, sinks for 1.5 s at
0.06 below the lower of the hover estimate and the throttle the height hold has been flying on (1 s average), and then
ramps down the same way. Only a silent flight controller hands the sticks back. A descent also ends on ground contact
(setpoint at the floor, height under 0.20 m, under 5 cm/s for 0.5 s). A tipped-over aircraft (over 15 deg) never
spins up, and nothing spins up unless Betaflight reports ARMED with MSP OVERRIDE on and answered within 150 ms. Palm
launch is not used: the guards are open above and below the blades (`notes/safety_noise.md` finding 3).

Estimation (`firmware/src/companion/estimator.{h,cpp}`, covered by host tests in `test_companion`):

- Accelerometer scale: Betaflight's MSP_RAW_IMU sends raw sensor counts, 2048 (spec) per g on an ICM-42688-P at
  16 g. The companion learns the scale on the ground (mean |acc| over 1 s, disarmed, every gyro axis
  under 2 deg/s) and does not use the IMU, or take off, until it has. A reading of 0 means the accelerometer was
  never calibrated.
- Height: two-state Kalman filter [h, vz], predicted on the flight controller's accelerometer (50 Hz, accel noise
  2.5 m/s^2 (est) for prop vibration) and updated on the tilt-corrected VL53L0X range (3 cm (est) noise) only when a
  new sample has arrived. An innovation gate at 3 sigma drops spikes; six rejections in a row that agree within 12 cm
  re-seat the height on a new surface. Known defect: a reading that is valid but wrong (frozen, or blocked by a lead
  tail or a hand under the lens) re-seats the filter and can command a climb. The fix declares range loss after 15
  identical readings and allows no climb after a shortening re-seat until a 5 cm probe is followed within 1 s
  (REVIEW item 2, critical; PER-07 at risk; FMEA F-54). If more than 30 % of samples are rejected over about 1 s the
  companion flies on the raw range until the filter agrees again.
- Ground velocity: v = (flow rate - body rate) x height, per axis, 4 Hz low-pass, refused below quality 30, outside
  0.08 to 1.8 m, or before calibration. The shield uses it when valid.
- Lever arm: the flow lens is 34.35 mm ahead of, 0.68 mm right of and 10.57 mm below the centre of gravity (calc,
  `estimator.h` from `r3_layout.py` and `r3_cg.py`). The flow velocity is moved to the CG with the three gyro rates,
  v_cg = v_lens - w x r; uncorrected, a 200 deg/s yaw read about 0.12 m/s sideways (calc). The correction takes
  Betaflight's yaw gyro as + nose right (spec); a hand yaw at about 90 deg/s over a textured floor checks the sign on
  the bench (vy within 0.02 m/s, about 0.11 m/s with the sign wrong, calc). In the flight SIL, HOLD drift at 200 deg/s yaw falls from 0.374 m to 0.008 m with the correction (sim, `sim/simulink/RESULTS_final_build.md` section 10).
- Flow calibration: send `c` over USB, rock the aircraft by hand over a textured floor for 10 s; the better axis
  pairing is saved when it fits with r^2 > 0.9 and the two scales agree within 20 %. Then the props-off carry gate
  (BUILD.md section 3).
- Position hold: in HOLD the companion leans against the measured drift, 10 deg per m/s, limited to 8 deg.

Companion heat: CPU 160 MHz, and the 50 Hz loop sleeps to the next tick. The `v` readout shows the chip temperature
and the loop's work per pass (`work` mean, `wmax` worst). With the range-sensor task on core 0 and the shield, the
worst pass must stay under 5 ms of the 20 ms tick (FRONTIER section 7, risk 11). The XIAO's ESP32-S3R8 is rated 65 C
(spec) ambient (`notes/heat.md` finding 6).

## 9. Status light (optional, not in the order)

Ten WS2812B-2020 LEDs (a 200 LEDs/m strip) would show the person being followed what the aircraft thinks. With no
Wi-Fi in flight they would also be the pilot's only readout of the companion's state. The light is optional for
budget (DECISIONS section 1). This build has no place for it: carrier rev A leaves XIAO D0 unconnected with no pad
(PCB_SPEC section 6), and the Quatrefoil r3 scripts carry no seat for a strip. The firmware runs the same without it.
It must never claim a lock that the aircraft does not have, so the companion decides: the vision computer sends a
claim in every command (`light` and `light_r/g/b`), the companion's own state overrides it, and telemetry reports the
pattern actually shown.

| Priority | Condition (at the companion) | Strip | Telemetry `light` |
|---|---|---|---|
| 1 | HANDBACK and Betaflight not known disarmed | solid red | 8 HANDBACK |
| 2 | battery throttle cap (under 3.30 V for 2 s) or battery landing (under 3.15 V for 2 s) | red fast blink, 2 Hz | 7 BATTERY |
| 3 | IDLE, GROUNDED or HANDBACK with Betaflight answering and disarmed | dim white, steady | 1 GROUND |
| 4 | HOLD, DESCEND, BLIND_LAND (link-loss hold, vision failsafe, any landing) | red slow pulse, 2 s | 6 ALERT |
| 5 | no command yet, or the last one older than the 400 ms link timeout | red slow pulse | 6 ALERT |
| 6 | GROUNDED with Betaflight still armed, or Betaflight silent | red slow pulse | 6 ALERT |
| 7 | vision computer says PILOT | white, every other LED | 5 PILOT |
| 7 | vision computer says LOCKED, companion in FOLLOW, command under 150 ms old, ARM and LOCKED flags, no FAILSAFE | steady, the person's colour (default cyan) | 3 LOCKED |
| 7 | says LOCKED but any of those fails: in FOLLOW | steady amber | 4 UNSURE |
| 7 | the same, not in FOLLOW (TAKEOFF, IDLE armed) | soft white breathing | 2 SEARCHING |
| 7 | says UNSURE, or a code the firmware does not know | steady amber | 4 UNSURE |
| 7 | says SEARCHING or nothing | soft white breathing, 3 s | 2 SEARCHING |

A blind range sector is to show as ALERT (being written). Pin D2 (GPIO3), power through a 1N4001 from the 5 V rail so
the XIAO's 3.3 V data clears the strip's input threshold, and the bench test: BUILD.md section 3a. Fitting the light
needs a D0 connection, which rev A does not provide. Its parts beyond the strip and plug (the 1N4001, 330 Ohm,
100 kOhm and 10 uF) are not in BOM.csv.

## 10. Onboard vision interface (MaixCAM, protocol v3)

The MaixCAM Lite (Sophgo SG2002: Linux on a 1 GHz (spec) C906 core, a 1 TOPS (spec) NPU) runs the onboard app
(`vision/maixcam`, being written on MaixPy): the GC4653 camera in portrait, person detection on every frame, the
tracker, the lock ported from `vision/pursuit/lock.py`, face detection and embedding on full-resolution crops of the
target's head at 5 Hz, the follow law ported from `vision/pursuit/control.py`, recording to the microSD card, and the
Linux hardware watchdog. The MaixPy image version is pinned on the card (vendor lock: MaixPy runs only on Sipeed's
MaixCAM boards). It replaces the Luckfox board of the earlier v2 plan, whose UART it takes. The laptop path
(`vision/run.py` over Wi-Fi) stays as the bench source and the fallback follow path, on the ground or tethered only.

Range to the person (`vision/pursuit/rangefuse.py`, `vision/pursuit/config.py`):

| Cue | Source |
|---|---|
| tof | Valid zones whose centre ray falls in the torso band of the person's box (full width, 15 to 70 % of its height); the nearest cluster is taken. About 3 to 4 cm (est) one sigma per zone at 3 m |
| ground | Camera height / tan(depression of the box bottom), from the companion's height above the floor; right for any posture while the feet are on the floor and in view |
| box | The box-height range through the calibrated lens: the fallback |

Rules, in order: a crouch (box range over `posture_ratio` 1.3 (spec) x ground range) offers no metric range, and the
follow law takes the ground plane; a zone further than the gate margin from the box range is not offered; with no
zone left the box range is the metric range. FeetCheck holds forward pitch while a rise in box range faster than
1.60 m/s (spec) is not yet in the feet. The bearing filter's `kf_angle_accel_dps2` is 45 (spec). In the flight SIL the feet hold starts 0.09 to 0.19 s after crouch
onset, pitch peaks at 2.3 deg and the closest approach is 2.67 m against the 2.0 m limit (sim, `sim/simulink/RESULTS_final_build.md`).

Pins. XIAO D8 (GPIO7, TX) through R5 and J6 pin 3 to the MaixCAM's A18 (RX); the MaixCAM's A19 (TX) through J6 pin 4
and R6 to XIAO D9 (GPIO8, RX); GND on J6 pin 1. These are not strapping pins, and not D6 and D7 (boot log). On the
MaixCAM, A18 and A19 must be a 3.3 V UART that is not its Linux console; confirm on arrival.

UART controller. With USB CDC on boot, `Serial` is the USB port and all three ESP32-S3 UARTs are hardware: UART1 =
Betaflight, UART2 = the vision link, UART0 = the 3901-L0X input on D1 (RX only, TX unassigned, so console bytes go
nowhere). UART0 is the chip's console (ROM loader, ESP-IDF logs and the panic handler write to it), so it is never
used for the two-way vision link. After flashing, the floor reading of BUILD.md section 3 must read as before.

Baud: 460800, 8N1. Protocol v3 (`vision/pursuit/protocol.py`, being written) keeps the v2 framing and adds the
command's camera exposure stamp and frame counter, telemetry fields for flow, the shield's state and the command
source, and a 64 B time-of-flight frame at 30 Hz from the XIAO to the MaixCAM: about 13.9 % (calc) of the line in both
directions together, packet sizes set in `protocol.py`. 460800 keeps a frame under a millisecond on the wire. 921600
would double the edge rate beside the receiver and the sensor leads for no gain at this load.

Framing (both directions):

```
A5 5A | LEN | INFO | PAYLOAD (LEN bytes) | FCRC lo hi
LEN   the packet length of the message type (protocol v3 lengths in protocol.py; nothing else is accepted)
INFO  companion -> MaixCAM: bits 0 and 1 source in control (0 none, 1 Wi-Fi, 2 UART), bit 2 Wi-Fi alive, bit 3 UART alive
      MaixCAM -> companion: 0 (ignored)
FCRC  CRC-16/CCITT-FALSE (the protocol's own pursuit_crc16) over LEN, INFO, PAYLOAD
```

The payload is then checked exactly as a UDP packet (magic, version, inner CRC, finite floats, sequence). A sync word
is used in place of COBS: UDP gives packet boundaries and a UART does not, and sync, length and CRC find them with the
CRC the link already has. The receiver never trusts a candidate until its CRC passes, and on any failure backs up to
the byte after the failed sync word, so a real frame behind noise, a truncated frame or a false sync word is recovered
whole (host tests in `test_vision_link` for protocol v2; v3 vectors to follow).

Arbitration (pure function `arbitrate_source`, each rule covered by a host test):

| Rule | As implemented |
|---|---|
| Alive | a CRC-valid command with a new sequence number within 400 ms (the companion's own link timeout). An exact replay of the last sequence number is not progress, so a stuck sender goes dead |
| Exactly one in control | commands from the other source update its liveness and are otherwise ignored, never mixed |
| Acquire | with no source yet, the first alive one takes control at once; UART wins a same-pass tie |
| Keep | a live source is never pre-empted, whatever the priority: two live controllers trading a flying aircraft is the hazard. A deliberate hand-over is: the current controller goes quiet |
| Switch | only when the source in control has been silent for the full 400 ms and the other has been alive without a gap for 500 ms |
| Frozen | never in TAKEOFF, DESCEND or BLIND_LAND (a committed landing finishes under link-loss logic, then GROUNDED) |
| On a switch | the new source's sequence gate is reset; the "operator released ARM" evidence is cleared and an aircraft on the ground is latched, so the new source must send its own un-arm then arm before any thrust; the old source's light claim and LOCKED flag are dropped |
| Link loss | unchanged: HOLD then DESCEND per `link_loss_policy()`, on the active source |

Telemetry goes to the MaixCAM every 20 ms over the UART, framed, with INFO saying who is in control. Over Wi-Fi it
goes to the laptop from its first valid packet, while Wi-Fi is on. The USB `v` line shows the command source (0, 1 or
2) and the vision link's frame, CRC-error and skipped-byte counters.

Power: about 1.6 W (est) at 5 V on J6 pin 2, through F4 and the ideal diode Q10 from 5V_IN. Gate V2-P (step 14, ELE-11) decides
whether the Matrix rail carries it at a low cell; else a Pololu U3V16F5 boost feeds the MaixCAM alone (PCB_SPEC
section 9). The MaixCAM's Wi-Fi is off while Betaflight is armed.

## 11. Numbers awaited from the simulations

Places marked [SIM-nn pending] wait for these numbers for the final build: the Quatrefoil r3 at 128.27 g (est) on two
GNB 1050 mAh packs. Until a number arrives, the figure beside its marker (from FRONTIER, the record or frame B, at
the mass stated there) stands, tagged as it is. `tools/req_status.py` checks that every marker in REQUIREMENTS.md is
in this table.

Results already in for this build:

| Result | Value | Source |
|---|---|---|
| Hover and forward CFD of the assembled Quatrefoil r3, rotorDisk | 36,940 rpm in hover (calc), 11.9 deg trim at 2.6 m/s (calc), 0.101 N per m/s drag (CFD) | `docs/record/notes/cfd.md` section 7; `sim/aero_campaign/quatrefoil_r3_gm_*` |
| Carrier circuits c6 to c9 and c11 to c13 (fuses, bank, peak bus, 5 V feeds, I2C, UART) | Section 4 | RELEASE; `release_20261129e/sim/RESULTS.md`, `RESULTS_rev_e_fit.md` and `RESULTS_rev_e_sens.md` |

| ID | Number wanted | From | Used in | State |
|---|---|---|---|---|
| SIM-01 | Hover endurance on two GNB 1050 mAh packs charged to 4.20 V: to the throttle cap and to the battery landing, board power and hover current per pack, at 128.27 g and the avionics power | `sim/cells` | Section 3; PER-03; BUILD.md section 5 | Done in part: `sim/cells/RESULTS_final_build.md`, 12 to 16 min with the corrected hover power (sim), motor table 18.1 min (sim, extrapolated); the stand decides |
| SIM-02 | Minutes of hover for each motor efficiency at the hover point (the motor test's result table), on two packs | `sim/cells` | MOTOR_TEST.md; PER-08; section 3 | Pending |
| SIM-03 | Hover throttle as a share of the limited range at 3.70, 3.40 and 3.15 V on both thrust curves, the voltage where the 0.85 cap is reached, and thrust-to-weight late in the packs, at 128.27 g | `sim/deploy_sil`, `tools/thrust_to_hover.py` | Section 3; MOTOR_TEST.md; PER-01, PER-04 | Done, `sim/motor_op/RESULTS.md`: 0.80 to 0.92 at 3.40 V, 0.86 to 0.99 at 3.15 V (sim); borderline, about 0.78 limit passes both marks in three draws of four (sim) |
| SIM-04 | Pack, PLA, Matrix and C1 temperatures at the hover current under the closed Quatrefoil cap, rooms of 25 and 30 C | `sim/thermal`, `sim/heat` | Sections 6 and 7 (steps 4 and 15); STR-05 | In part: `sim/thermal_cht/RESULTS.md`, hover, interim; 30 C settled run, larger box and still air not done |
| SIM-05 | Quatrefoil frame FE: static, elastic modes with every part fitted, the 0.66 mm motor-mount ligaments, the squeeze that closes the tip gap | `sim/fe` | Section 6; STR-06 | Done: r5, `sim/fe_quatrefoil/RESULTS_r5.md`; the tip-gap squeeze not done |
| SIM-06 | Shield and keep-out cases: closest approach in a commanded charge at a wall; a person walking toward the aircraft at 1.6 m/s with no rear sensor (forward commands inside 1.5 m, the landing's start and touchdown); a blind sector; a frozen frame with fresh sequence numbers (time to HOLD) | `sim/deploy_sil` | Sections 7 (step 10) and 8; SAF-17, SAF-18, SAF-19; FMEA F-50 | Done: `sim/simulink/RESULTS_final_build.md`, 300-draw Monte Carlo `sim/simulink/mc/RESULTS_mc.md` |
| SIM-07 | Link-loss and range-loss touchdown times and speeds at 128.27 g, and the Quatrefoil's drop margin to its first crack | `sim/deploy_sil`, `sim/fe_extra` | Sections 6 and 8; SAF-04, STR-03 | In part: `sim/simulink` (touchdown), drops 0.23 to 0.45 in `sim/fe_quatrefoil/RESULTS_r5.md` |
| SIM-08 | Follow band at the onboard latency: time inside 3.0 +/- 0.5 m, closest approach, walk-start excursion and range-loop phase margin, over drag 0.05 to 0.15 N per m/s and mass 100 to 140 g | `sim/deploy_sil` (range loop) | Section 7 (step 19); MIS-01 | Done: `sim/simulink/mc/RESULTS_mc.md`, `ff/RESULTS_ff.md`, `ff/RESULTS_range.md`; 0 of 300 at the 90 % mark |
| SIM-09 | Contact speeds at 128.27 g and the effect of the 1.5 m keep-out | `sim/people` | Section 6 | Pending |
| SIM-10 | ELRS uplink margin with the LiteRadio 3, the MaixCAM running and no Wi-Fi in flight, with the antenna as placed in the Quatrefoil (15 mm keep-out) | `sim/rf` | Sections 4 and 5; LNK-04 | Done: `sim/rf/RESULTS_final_build.md` |
| SIM-11 | 5 V and MaixCAM input voltage at a 3.30 V cell with every load, and the XIAO's 3V3 at the range module | `sim/electrical` (carrier c12, c13) | Section 4; ELE-08, ELE-11 | MaixCAM input done in c12 and c13 (4.700 V quiet ground; 4.443 V lowest with the 24 A bounce at a 7.5 nH lead, 4.424 V at 15 nH, LTspice standard.bjt 2N3906 NXP; 4.90 V set point, RELEASE); 3V3 at the module pending |
| SIM-12 | Forces, drag and trim of the Quatrefoil in forward flight at 2.6 m/s, nose 0, 3, 6 and 11 deg down | `sim/aero_campaign/quatrefoil_r3_gm_fwd_V26_p00, p03, p06, p11` (OpenFOAM rotorDisk, cfd.md section 7.4) | Section 3; the drag range of SIM-08 | Done: level trim 11.9 deg (calc), drag 0.264 N (CFD) |
| SIM-13 | Flight SIL additions: the flow error from the lens lever arm in yaw (about 0.12 m/s at 200 deg/s, calc), and the crouch-onset forward command | `sim/deploy_sil`, `sim/simulink` | Sections 8 and 10 | Done 29 Nov: `sim/simulink/RESULTS_final_build.md` |
