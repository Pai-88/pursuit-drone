# Decisions of 22 November 2026: the onboard build at about GBP 200

The owner's instructions on 22 November 2026: follow the design review and the clean-sheet design studies of 21 November
("listen to them"), and keep the whole build at about GBP 200 while making it the best follow aircraft that money
buys. This note records what that settles. The design is [FRONTIER_2026-11-21.md](FRONTIER_2026-11-21.md) (the
onboard design, called PURSUIT-1F there) with the changes below; the order is [../deploy/ORDER_LEAN.md](../deploy/ORDER_LEAN.md),
tagged `order-2026-11-22`.

## 1. What changes from FRONTIER_2026-11-21.md

| Item | FRONTIER | Now | Why |
|---|---|---|---|
| Spend | About GBP 364 in two orders | One order of about GBP 218 (211 to 225, est); the owner kept this total over the about GBP 193 route (the MTF-01 swap) on 22 Nov | The owner's budget; the 3901-L0X is the sensor the firmware and the flight model already use |
| Flight board | Matrix 1S 5IN1 II (4IN1 if in stock) | Matrix 1S 4IN1, no video transmitter; the 5IN1 II only if the 4IN1 has gone, with its transmitter in pit mode | GBP 12.55 less, about 1 g less, and the transmitter overheats in hover (docs/record/notes/heat.md) |
| Radio | Radiomaster T8L and two cells | BetaFPV LiteRadio 3 ELRS, own battery; ARM on AUX1 and MSP OVERRIDE on AUX2, two two-position switches; the T8L if YourFPV cannot confirm ExpressLRS 3.x and delivery | GBP 13.50 less (cost review) |
| Front range | Pololu VL53L8CX carrier | A VL53L5CX module from AliExpress, 3.3 V, I2C, run in 4x4 at 30 Hz (section 4); the Pimoroni VL53L5CX breakout is the UK alternative | About GBP 14 less plus no DigiKey delivery; the VL53L8CX is better in bright light |
| Rear range | Pololu VL53L7CX carrier | Optional single-zone VL53L1X. The firmware must run with no rear sensor: it never backs away blind, and a person inside 1.2 m gives hold and land | Budget; the safe behaviour without the sensor is the design's own blocked-rear rule |
| Status light | In the build | Optional; the firmware runs the same without it | Budget |
| Spare motor, second flight cell | Fifth motor in the order; fourth cell in Order B | Both optional | Budget |
| Cell fuse | Recommended, not bought | 30 A low-profile blade fuse soldered inline at the cell-side XT30, under one heat-shrink with the connector (FMEA F-47, ELE-10) | Mandatory in the safety and power reviews; this placement and part are the power review's |
| Bulk capacitor | None | 470 uF 10 V low-ESR across the board's battery pads, glued to the board edge | Electronics review: about five times the stock supply-loop inductance |
| Props | Amazon UK 16-pack | AliExpress, two packs; Amazon if the motor test must start sooner | GBP 11.66 less, two weeks later |
| Board airflow | Not addressed | A layout change that gets air over the flight board (the board out from under the cell, or a duct), confirmed by the thermal model before plate 2 is printed | heat.md: the board's processor passes 85 C above about a 27 C room |

Everything else in FRONTIER_2026-11-21.md stands: the MaixCAM Lite as the vision computer, the XIAO as the safety
computer, the safety layer of its section 2.5, protocol v3, the build steps of its section 5 and the work list of its
section 6, scaled to the parts above.

## 2. The owner decisions of FRONTIER section 10, settled by "listen to them"

1. Order B: superseded by the single order above.
2. MIS-01 reads: 90 % or more of 60 s inside 3.0 +/- 0.5 m, never closer than 2.0 m, the walk-start excursion logged.
3. SAF-16: the companion may disarm through MSP, never arm, and only on the floor or below 0.3 m.
4. MIS-04: supervision in flight by line of sight and the radio (and the status light when fitted), the laptop on the
   ground; a low-rate 2.4 GHz telemetry link in flight only if LNK-04 passes with it on.
5. PER-02 is re-based to 130 g and PER-03 records about 14 min for this airframe; 20 min stays the rev B target.
6. ELRS loss: Betaflight's landing failsafe is tested after gate 3 and used if it passes; until then the drop from up
   to 1 m stands and flights are over the foam mat (the drop study: a 1.0 m touchdown cracks the frame on a hard floor).
7. Perching: on gesture only; automatic perching may come later behind a switch position on the radio.

## 3. Rules from the thermal study that carry over

Disarm at once after any crash; Bluejay 0.21 or later on the ESC for its stall protection; check the motor joints
after any jammed prop; bench work props-off under about 3 min or with a fan; rooms up to about 25 C until the board
airflow change is proved.

## 4. The Neo 2 and same-budget study (22 Nov, evening)

[NEO2_STUDY_2026-11-22.md](NEO2_STUDY_2026-11-22.md) judged the order against the DJI Neo 2 and against four
same-budget concepts, with three judges: frontier capability, value per pound and per gram, and safety near people
indoors. Under the owner's rule to follow the design review, the majority verdict stands:

1. Keep the order as it is (value and safety judges). The capability judge would switch now to a 3-inch rotor on the
   same avionics (four GTS V2 1202.5 11500KV, Gemfan 3018 props), about GBP 215 and about 19 to 21 min of hover (calc)
   against about 14 min (est), on the motor maker's published thrust rows. It is larger (plan about 187 to 195 mm),
   every frame, CFD, FE, heat and drop result would be redone, and the 1.5 mm 3018 props read out of stock in the UK
   on 22 Nov. It becomes the rev B candidate, gated on a UK-stocked P45B or P50B cell, the props, and a stand coupon
   at about 36 g per motor for about 6 W or less at 3.7 V (calc).
2. Run the front VL53L5CX in 4x4 at 30 Hz, not 8x8 at 15 Hz (all three judges; GBP 0, 0 g). In 8x8 the guaranteed
   range on 17 % grey is 0.6 m (corner zones) to 0.9 m (inner) even in the dark, under the 1.5 m keep-out, so the
   build would never arm under its own interlock; in 4x4 at 30 Hz it is 1.8 to 1.9 m in the dark but only 0.85 to
   0.9 m at 5 klx (spec, ST DS13754 Rev 13, tables 19 and 20, minimum values). Bright rooms therefore still hold the
   aircraft back from following; fly in normal indoor light. Firmware and documents change together.
3. Foot soles at least 5 mm of foam (six layers of the owned 1.0 mm tape, or 3 to 5 mm EVA): a range-loss touchdown at
   1.44 m/s bottoms out four layers (calc, FUSION_PLAN_2026-11-22.md section 2).
4. Rooms up to about 25 C, not 30 C, until the board airflow change is proved: the 4IN1 at 128 g makes about the same
   board heat as the 5IN1 II did (est).
5. Free rules before gate 3: crash_recovery = DISARM tried on the tether; no palm launch or hand catch while the props
   turn; bench-test the 3901-L0X as the input to Betaflight's optical-flow hold; Gyroflow from the blackbox for footage.
6. Owner's call, each beyond the GBP 218 order: a second P30B (GBP 5.75, a second 14 min flight per session), the rear
   VL53L1X (about GBP 4, est: the aircraft can back away from a person instead of landing in their path), the status
   light (about GBP 4.50 to 9.50 with its parts, est: the pilot's only in-flight readout with Wi-Fi off), and a foam
   mat for the up-to-1 m failsafe drop if none is owned (EVA tiles about GBP 15 to 33, est).
   The owner declined the second cell, the rear sensor and the status light on 22 Nov: the order stays at about
   GBP 218, the firmware runs with no rear sensor (hold and land inside 1.2 m) and with no light. Until Betaflight's
   landing failsafe passes after gate 3, fly over something soft: a foam mat, or a folded duvet or sofa cushions.
