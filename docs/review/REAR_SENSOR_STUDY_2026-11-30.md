# Rear range sensor: which part, and does release e stand. 30 November 2026

Desk study. Nothing bought, ordered, built, flashed or changed; no file edited but this one. Plain SPICE and host runs were made in a scratch folder.
Tags: (spec) read in the maker's document, (calc), (sim), (est), (live) page opened 30 Nov, (snippet) search result only, unverified.

## 0 Answer

| Question | Answer |
|---|---|
| Can release e be ordered without a board change for the rear sensor? | Yes electrically, on paper. The XIAO D0 and D2 socket pads exist on the top copper with no net and take a wire. I2C, 3V3 and GND are on test pads and wire pads. REV_B_WALK_PLAN section 2 ("cannot be connected") is true of a pad, not of the board |
| What it does not settle | Hand joints go 25 to 35 against a limit of 30; the 80 mm lead rule is broken by about 22 to 30 mm; the tail has no mount, no window and a pin in the way. Owner waivers and a frame change, not a board change |
| Part | Pololu 3415 (VL53L1X), provisional: bench proof of section 6 first. Fallback Pololu 3419 (VL53L8CX). No part is proven on dark cloth in the mode we would run |
| Three defects found on the way | Section 5. The present firmware does not see a Pololu 3415 and would collide it with the front sensor; a wall can be called floor; vision never calls an empty rear clear |
| Mass | +1.1 g (est): 129.5 g on the 128.42 g basis, 129.7 g on 128.59 g. Margin 0.3 to 0.5 g, less than the MaixCAM's own uncertainty |
| Cost | GBP 20.58 inc VAT (live) for one module, postage not read. Board cost unchanged (GBP 43.37 to 45.55 est against the GBP 45 limit) |

## 1 Release e, traced

### 1.1 XIAO pins

| Pin | Use in release e | Evidence |
|---|---|---|
| D1, D3, D4, D5, D8, D9, D10 | flow, FC, I2C SCL, MaixCAM, I2C SDA | `design.py:58-61` |
| D0 (GPIO1) | No net. Pad on F.Cu at (5.97, 48.12), 2.5 x 0.9 mm. Firmware drives it as the status light (`main_companion.cpp:84`, begun at line 608); the light is not in the order | `design.py:60`, `carrier.kicad_pcb` X2 pad 1 "unconnected-(X2-D0-Pad1)", `net_compare.md:40` |
| D2 (GPIO3) | No net. Pad on F.Cu at (5.97, 43.04), 2.5 x 0.9 mm. Firmware's XSHUT pin (`tof_hw.h:31`) | X2 pad 3, `net_compare.md:41` |
| D6, D7 (GPIO43, 44) | No net. Boot log pins; D7's header pin is clipped as the orientation key | `DEPLOY_CORE.md:340-349` |

- No test pad, header or plug carries D0, D2, D6 or D7 (`design.py:122-128`). The socket tail pads are the access. The pad runs 1.65 mm past
  the 2.5 mm socket body (calc, width est), from the inboard side, before the XIAO is plugged in. Plain pad, no IC joint. Reach for an iron tip
  is not proven. The alternative is the fillet on the XIAO's own header.
- "Nothing may pull D2 up" (`bringup.md:64`, PCB_SPEC section 6, `DEPLOY_CORE.md:349`, FMEA F-52) against a module that pulls it up: the rules
  contradict the firmware design. ESP32-S3 datasheet v2.2 Table 3-5 (page 35): with the default eFuses the GPIO3 level is "Ignored"; it only chooses the JTAG source when EFUSE_STRAP_JTAG_SEL is burnt.
  So D2 is safe on an unburnt XIAO (eFuse on this unit not read). D0 is not a strapping pin and breaks no rule; it costs the status light.
  **Use D0.** It needs the light compiled out of that image.

### 1.2 Address and the front sensor's LPn

- Both the VL53L5CX and the VL53L1X wake at 7-bit 0x29 (0x52 in ST's 8-bit form; DS12385 page 13, Pololu 3415 and 3417 pages). Addresses are volatile: lost at reset or power-off (Pololu).
- Front LPn is NOT driven and not on the board. `DEPLOY_CORE.md:319`: "LPn, INT, I2C_RST and VDD stay unwired"; no LPn net in `design.py`. DS13754 Rev 13
  Table 3 (page 7): LPn low disables I2C, high enables it, 47 kOhm pull-up required. Pololu 3417 page: the board pulls LPn up to VDD. So "hold the front off with LPn" needs a new wire to a XIAO pin,
  the same pin count as XSHUT, with a joint on the installed front module. It buys nothing over XSHUT.
- The firmware already has the right order for XSHUT: hold the rear off, move the front to 0x30, release (`tof_hw.cpp:104-142`). It covers a warm restart too: it probes 0x30 first (line 108).
- With no extra line at all: not possible for two parts at 0x29. Both acknowledge the same write. No safe software trick. An RC on XSHUT is fragile (front firmware upload takes seconds) and is rejected.
- A second I2C bus on two spare pins removes the conflict and keeps a rear fault off the front bus. Two more pin wires and D6 or D7 (boot log) in use. Worth it only if the shared bus fails the bench.

### 1.3 Bus, reach, supply

| Item | Finding |
|---|---|
| Pull-ups | R8, R9 2 kOhm on the carrier (`design.py:69,77`), plus 10 kOhm to VIN on each Pololu (schematic 0J1188: R1, R2; 10 kOhm on the 2.8 V side too) |
| Speed | 400 kHz, drive strength 0 (`tof_hw.h:32,41`). VL53L1X maximum is 400 kHz (DS12385 Table 7) |
| Edges, c9 deck with its rear branch switched on, ngspice, front module 10 kOhm, rear 10 kOhm | Rear lead 150 mm: rise SCL 38, SDA 54 ns. 200 mm: 41, 56 ns. Lowest level +0.22 V or higher. With no rear pull-up 200 mm: 48, 67 ns. Limits 120 ns and -0.5 V (sim). Branch at the XIAO end; the Pololu FET shifters are not in the deck |
| Lead rule | 80 mm or less (`constraints.md:53`, `tof_hw.h:9`). The rear needs 95 to 110 mm (calc: shortest plan path round the four ducts to x -79.5, y -8, plus 15 mm climb and slack). The rule was set for the front lead; the rear lead needs its own waiver on the simulation above and a bench check |
| Where the wires land | 3V3 TP6, SCL TP12, SDA TP13, GND TP2: 1.0 mm pads on B.Cu (`carrier.kicad_pcb`, `tp_positions.txt`), or a second wire at WP11 to WP14 (0.7 mm hole, 1.4 mm pad). Two 28 AWG conductors in a 0.7 mm hole is tight (est). TP12 and TP13 were chosen as probe points: a lap joint with strain relief is needed |
| SDA and SCL crossing | SDA crosses under the XIAO zone at Y 34.62 and both pass under the VBAT pour at F2 (`RELEASE.md` lines 35, 60). Tapping at TP12 and TP13 adds nothing to that crossing; tapping at WP13, WP14 carries the branch current through it |
| Board tail against aircraft tail | The carrier's +Y tail points to frame -y, the right arm (`r5_layout.py` b2f), not aft. The aircraft tail is at x -83.2 |
| 3V3 | XIAO regulator, 700 mA (Seeed wiki, live). Present load 0.30 A (est, `constraints.md:28`). VL53L1X 16 mA typical, 18 mA maximum ranging, 40 mA peak (DS12385 Table 15, page 19): about 0.34 A (calc). A VL53L8CX or second VL53L5CX adds 100 mA, 150 mA peak (Pololu): about 0.45 A (calc) |
| Joints | 5 wires, 10 joints: 25 + 10 = 35. Limit 30 (PCB_SPEC section 1). A four-wire part gives 33: no part meets the limit on release e |

## 2 Candidates

Guaranteed means a published minimum. A typical is not one. Shield lines: 0.588 m is the stop from 0.5 m/s (section 3).

| Part | Address | 17 or 18 % target, dark or indoor | Bright | Field, rate | Mass, size, power | Price, UK | Firmware |
|---|---|---|---|---|---|---|---|
| VL53L1X, Pololu 3415 | 0x29, changeable, XSHUT | Min 0.80 m, typ 1.70 m, LONG mode, 100 ms, dark (DS12385 Rev 8 Table 17, page 21). Our SHORT mode, 50 ms: typ 1.30 m, no minimum | Short mode typ 1.20 m at 200 kcps/SPAD (Table 19, page 22). Long mode typ 0.68 m (Table 18). No minimum | 27 deg diagonal; 15 Hz as coded | 0.5 g, 13 x 18 x 2 mm; 18 mA max, 40 mA peak | GBP 20.58 inc VAT, 313 in stock, DigiKey (live); Cool Components GBP 10.99 or 15.99, conflicting (snippet) | Driver in; fix of 5.1, about 20 lines `tof_hw.cpp` (Arduino only, not host-tested) |
| VL53L4CX, Adafruit 5425 | 0x29, changeable, XSHUT | Typ 2.10 m at 90 % detection (DS13805 Rev 6 section 6.3, page 20). No minimum | Typ 1.10 m at 5 klx equivalent | 18 deg | Mass not published | GBP 12.00 Pimoroni (snippet); USD 14.95 (live) | New driver, histogram library |
| VL53L5CX, Pololu 3417 | 0x29, changeable, LPn | **Min 1.80 to 1.90 m** (DS13754 Rev 13 Table 19, page 22) | **Min 0.85 to 0.90 m at 5 klx** | 45 x 45 deg, 4x4, 30 Hz | 0.5 g, 13 x 18 x 3 mm; 100 mA, 150 peak | USD 19.95 (live); GBP 14.91 ex VAT seen on another page (live, stock not read) | Same driver, second instance, rear becomes 16 zones: about 100 to 150 lines over `tof_hw.cpp`, `tof.cpp`, `tof.h`, tests (est) |
| VL53L7CX, Pololu 3418 | 0x29, changeable, LPn | Min 1.20 to 1.30 m (DS13865 Rev 8 Table 19, page 22) | Min 0.45 to 0.50 m at 5 klx: under 0.588 | 90 deg diagonal (DS13865 title) | not read | USD 19.95 (live) | as L5CX, other driver |
| VL53L8CX, Pololu 3419 | 0x29, changeable, LPn | **Min 3.90 to 4.00 m** (DS14161 Rev 12 Table 18, page 25) | **Min 1.50 to 1.60 m at 5 klx** | 65 deg diagonal, 4x4, 30 Hz | 0.7 g, 13 x 23 x 3 mm; 100 mA, 150 peak | GBP 22.37 inc VAT, 166 in stock, DigiKey (live) | New driver, 16 zones: as L5CX plus the library |
| TMF8820, SparkFun SEN-19218 | 0x41, changeable (DS000693 v8 page 38). No XSHUT wire | Typ centre 5.0, edge 4.5, corner 4.0 m, 350 lux, light on target only (Figure 34, page 28). No minimum | Typ 2.0, 1.5, 1.4 m at 5 klx equivalent | 33 x 32 deg, 3x3, 30 Hz | 12.7 x 25.4 mm, mass not published; 57 mA at 3.3 V; 2.7 to 3.6 V | GBP 13.54 inc VAT, 8 in stock, DigiKey (live); Pi Hut GBP 12.30, 5 (snippet); Mouser 12.45, 42 (snippet) | New library and firmware load, status map, zones: about 100 lines (est) |
| TMF8821, TMF8828 | as TMF8820 | 4x4 typ centre 4.0, edge 1.5, corner 1.4 m (page 29); no minimum | 4x4 centre 1.5, edge 0.8, corner 0.7 m at 5 klx | 41 x 52 deg | as above class | not read | as above |
| TMF8806 | 0x41 (DS001097 v4 page 20), change not read | Typ 3.25 m at 33 ms, 350 lux (page 12) | Typ 1.17 m, 830 lux halogen, 5 klx equivalent | not read | chip only, no UK breakout found | none found | new |
| TF-Luna | 0x10, range 0x08 to 0x77 | 2.5 m at 10 %, 0 klux; **minimum 0.2 m** | 2.5 m printed at 90 klux, immunity 70 klux | 2 deg: misses what is beside the line | under 5 g; 35 x 21.25 x 12.5 mm; 3.7 to 5.2 V, 70 mA, 150 peak (A05) | not read | new | 
| TFmini-S | 0x10, 0x01 to 0x7F | 7 m at 10 %; minimum 0.1 m | 7 m at 70 klux | 2 deg | 5 g +/- 0.3 g; 42 x 15 x 16 mm; 5 V, 140 mA, 200 peak (A01) | not read | new |

Ruled out: TF-Luna and TFmini-S (mass 3 times the 1.58 g (calc) of margin, size, 2 deg). VL53L4CX and TMF8806 (no module mass, no minimum). Ultrasonic parts were not opened.
The TMF8820 is the only R2 part (four wires, no pin), but it publishes no minimum, no mass, and at 25.4 mm does not fit the tail.

### Tail space (calc, from the r5 STLs on a 1 mm grid; est)

- Closed pocket between the pack end (XR -76.6, `r5_layout.py`) and the wall (-83.2): about 5 mm deep. At x -80.5 the inside is about +/-9.5 mm wide below z 13; at x -78.5 about +/-12.5 mm. Height to z 18 to 20.
- The tail pin (2.3 mm shaft, x -76.7 to -84.3, at y 0, z 12, `r3_build.py` pin_body) crosses the middle. A 13 x 18 mm board fits the pocket only if the pin moves; beside it at most about 11 mm. Not shown to fit as drawn.
- 13 x 23 (VL53L8CX) and 12.7 x 25.4 mm (TMF8820) need an external mount. There is no bore and no wall recess. r5 is not printed, so it is a drawing change (r6) with new field, wall and interference checks.

## 3 What the shield asks (shield.h, shield.cpp, tof.h)

| Need | Value | Source |
|---|---|---|
| Backing away allowed | rear streaming and d at or over 0.5 x 0.35 + 0.5^2 / 4 + 0.35 = 0.588 m | `shield.cpp:62-65`, (calc) |
| Speed cap at the guard | v_max(0.80) = 0.81 m/s; 0.60 gives 0.52; 0.45 gives 0.24 | `shield.cpp:47-53`, (calc) |
| Free backing at 1.0 m/s | 0.95 m | (calc) |
| Freshness | frame under 100 ms old; blind gives 0.3 m/s | `tof.h:118`, `shield.cpp:35` |
| No return | counted at rear_guard_mm, 800 | `tof.cpp:218` |
| Vision reverse permission | rear VALID or NO_RETURN at 1.0 m or more | `uart_link.py:191`, `settings.py:86` (1.0, est) |

| Part | 0.588 m guaranteed, dark | in bright light | 1.0 m guaranteed for vision |
|---|---|---|---|
| VL53L1X | 0.80 in long mode, 100 ms only; short mode has no minimum | no minimum; typ 1.20 | No. Never, in an empty room |
| VL53L5CX | 1.80 yes | 0.85 yes (5 klx) | dark yes, 5 klx no |
| VL53L8CX | 3.90 yes | 1.50 yes (5 klx) | yes, both |
| TMF8820 | typ only | typ only | unknown |
| VL53L4CX, TMF8806 | typ only | typ only | unknown |
| TF-Luna, TFmini-S | 2.5, 7 m printed, not stated as minimum | same | range yes, 2 deg field no |

The 800 mm in `tof.h:134` is a long-mode dark figure used for short mode. `tof.h` says so. Bright room: unproven. Guard falling under 0.588 m stops backing and returns the hold-and-land rule.

## 4 How far the study's rear sensor flatters the result

What the SIL modelled (`tof_rear.m`, `build_sil_model.m:588-609`): nine rays in a 27 deg cone, 66 ms, 1.2 % + 5 mm noise, one hard cut-off: 1.25 m x sqrt(reflectance / 0.17), 2.35 m on the 0.60 wall (calc). The part's
short mode stops at 1.30 m on white (DS12385 Table 19). No dropout, sunlight, prop or frame return, cover, bus error, boot failure or duct view. No wall behind in the follow courses (walls Inf, `pursuit_params.m:184`; only `wall.m` sets one, ahead).

- In the follow courses the rear returned either nothing (counted 0.80 m, cap 0.81 m/s) or the floor. The 24/40 is therefore already run at the 0.8 m guard, not at infinite range. Range does not flatter it; perfect availability and an empty room do.
- Vision's reverse gate was shut the whole time: a NO_RETURN at 800 mm is not clear at 1.0 m (host check of `UartLink.rear_clear`). `maixcam_sim.py` uses that same class, and `no_blind_reverse` is on unless the diagnosis switch is set, so a backward command held for over 1 s after a nose-down was zeroed. Rates with the gate open are not known: may be better, may be worse.
- Bracket for a sensor that is not there: b10 24/40 (60 %) with, 12/60 (20 %) without (both vffT); a 14/40 (35 %) and 3/60 (5 %). A part-time sensor lies between. The most the ideal can be worth is 40 points on b10 and 30 on a. Draws differ (40 and 60), so it is a bracket and not an estimate.
- Dropout alone costs less than that: host run of `shield_apply`, command -6 deg at zero speed: absent 0.00, blind -3.61, streaming at 0.8 m -6.00 deg. A blind rear still allows 0.3 m/s, enough for the 1.1 deg the tail-draft cases asked for (`diag_rear.txt`). Falsely near returns (under 0.35 m) cost all of it: cap 0. The draft result should survive dropouts; it does not survive a frame or prop return.
- Not exercised: s13_walkat_rear (RESULTS_mc section 1, not run) and any wall or person behind. Nothing in the study tests the rear as an obstacle sensor.

## 5 Defects found (not fixed here)

1. **The firmware would not detect a Pololu 3415.** `rear_detect` reads the pin with the 45 kOhm pull-down (ESP32-S3 Table 5-4, typical). Pololu 0J1188: XSHUT is pulled to 2.8 V by 47 kOhm (R6) through 1 kOhm (R7). The pin sits at 2.8 x 45 / 93 = 1.35 V (calc);
   VIL is 0.825 V and VIH 2.475 V. Undefined, likely low. Not detected means the rear stays on 0x29 and both parts answer at the front's address: the front can fail too. Fix: always pull XSHUT low, always move the front to 0x30, release, then probe 0x29. It removes the guess and the dependence on a module's resistor. About 20 lines in `tof_hw.cpp`, one constant in `tof_hw.h` if D0. Released, the pin floats to 2.8 V, over VIH.
2. **The rear floor rule opens the rear completely.** A VALID return at or beyond 0.85 x floor - 0.10 m becomes FLOOR, is not counted, and d becomes 1e9 (`tof.cpp:213-220`). Host run: a wall at 1.0 m behind at height 0.5 m and 12 deg nose up reads FLOOR, rear clear, cap unlimited. Also 0.8 m at height 0.3 m and 5 deg, and 0.7 m at 0.15 m level. A real object inside the guard can be ignored. Fix: FLOOR counts at no more than rear_guard_mm. Host tests and owner approval.
3. **Vision and firmware disagree.** Guard 800 mm, vision clear 1000 mm. Backing from vision is off in an empty room with any VL53L1X. Either `rear_clear_m` falls to 0.8 or less (shield floor 0.588) or the part must guarantee over 1.0 m. Owner's decision, safety rule.

## 6 Recommendation

**Pololu 3415 on release e, XSHUT on D0, after bench proof.** Reasons: lightest (0.5 g), 18 mA, the driver and the rear rules exist, guard covers the shield's 0.588 m in the one mode with a minimum. Reason against: no published minimum in short mode, and vision's 1.0 m needs a rule change.
If the bench shows under 0.80 m on the darkest cloth in short mode, or under 1.0 m is not acceptable to the owner: VL53L8CX (minimum 1.5 m at 5 klx), same pin scheme, +0.2 g, +100 mA, larger firmware, external mount.

Cheapest proof, no aircraft, no board: one Pololu 3415, the owned XIAO, a breadboard, and the front 3417 when it arrives (it is in the order anyway).

| Step | Pass |
|---|---|
| 1 Meter XSHUT to VDD and to XIAO 3V3; read with the 45 kOhm pull-down | Confirms 5.1 before any code |
| 2 Firmware as 5.1 on a bench build: front moved to 0x30, rear at 0x29, both read | 10 of 10 cold boots, 10 of 10 warm resets, 10 min at 400 kHz with 110 mm rear and 75 mm front leads, 0 I2C errors; scope SCL at the front (rise 120 ns or less, no level under -0.5 V) |
| 3 Short mode, 50 ms, on 17 % grey card and the darkest clothes, filling the 27 deg field, at 0.4, 0.6, 0.8, 1.0, 1.2 m, lights off, room lights, window light: 500 readings each | VALID at 0.80 m in 99 % or more of readings in every light (est criterion); else lower the guard to the last distance that passes, 0.588 m at the least |
| 4 The same, 12 deg nose-up at 0.5 m over the floor, wall at 1.0 m | Shows 5.2 on real returns |
| 5 Nothing in view, module in the tail mock-up beside a spinning prop on the stand (later) | No VALID under 0.5 m |

Step 1 to 4 cost one module. No flight claim follows from them.

### Mass and cost

| Item | Value |
|---|---|
| Module | 0.5 g (spec) |
| Five 28 AWG wires, 110 mm | 0.24 g (calc, scaled from 0.14 g for four at 80 mm, BOM.csv) |
| Printed mount, screw | 0.35 g (est: M2 x 5 0.12 g, PLA about 0.2 g) |
| Total | about 1.1 g (est). 128.42 gives 129.5, 128.59 gives 129.7 g. Limit 130 (PER-02). Aisler 70 um (+0.50 g) goes to 130.0 to 130.2 |
| CG | 1.1 g at x -80 moves it about -0.7 mm (calc); pack shift covers it |
| Money | GBP 20.58 inc VAT (live), wire owned. GBP 45 is the board budget: no change on release e, unknown re-quote on release f |

Weigh the MaixCAM (11 to 20 g, est) before spending the margin.

## 7 What would change this

- Owner refuses 35 joints: release f with a 5-pad or JST-SH rear port and a D0 pad. A 5-way plug saves the 5 board joints (30 total). The GBP 45 limit and JLC's answer would be asked again.
- Owner refuses any gate change in vision (5.3): VL53L8CX or VL53L5CX only.
- XIAO eFuse read or D0 wanted for the light: D2 is the fallback pin.
- Bench step 2 fails on the shared bus: second bus on D6 and D7, two more wires.
- Tail pin cannot move and no external mount is accepted: no rear sensor of 13 x 18 mm fits; R3 is the remaining option and is not recommended.
- A longer front range (RESULTS_range section 3, 3 to 4 m): DS14161 Table 18 gives 3.9 m dark, 1.5 m at 5 klx. Outside this study, but the VL53L8CX answers both ends.

Every ST candidate needs the same five wires and one free pin, so the part choice does not touch the board. Release e can be ordered as it is once the owner has
accepted the 35 joints and the lead waiver in writing, on the rear sensor's account (JLC's written yes and the other conditions stand). If not accepted, release f.

## 8 Sources opened

ST DS12385 Rev 8 (pages 9 to 22), DS13754 Rev 13 (7, 9, 22 to 24), DS14161 Rev 12 (4, 12, 24 to 28), DS13805 Rev 6 (1 to 3, 12 to 15, 20, 26), DS13865 Rev 8 (22). ams-OSRAM DS000693 v8-00 (11, 12, 15, 26 to 30, 36 to 38), DS001097 v4-00 (11 to 15, 20).
Espressif ESP32-S3 v2.2 (Tables 3-1, 3-5, 5-4). Benewake TF-Luna A05, TFmini-S A01. Pololu 3415, 3417, 3419 pages and schematic 0J1188 (viewed). Seeed XIAO ESP32-S3 wiki. Pololu VL53L1X library (`setAddress`, `init`).
DigiKey UK 3415, 3419 (search page), SEN-19218; SparkFun SEN-19218; Adafruit 5425 (live). Datasheet tables were read from extracted text, not all from the page image.
Blocked or not read: Pi Hut, Cool Components and Pimoroni refused (HTTP 429), Mouser UK timed out, SparkFun hookup guide 403.
