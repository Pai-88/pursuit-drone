# PURSUIT-1: build of the Quatrefoil r6 aircraft on carrier rev F

From printed parts to the first tethered hover. Each stage ends with a check; start the next only after it passes.
Nothing in this document is bought, printed, built, powered or flown, and no maker has made the carrier.

Figures carry a tag: (spec) a published or set value, (calc) arithmetic from stated inputs, (sim) a simulation result,
(CFD) an OpenFOAM result, (est) an estimate. Settings and pass marks in the steps are set values (spec) unless tagged
otherwise. [SIM-nn pending] marks a number the simulations still owe (DEPLOY_CORE.md section 11).

| What | Where |
|----|----|
| Spec, gates, steps 1 to 21 | [deploy/DEPLOY_CORE.md](deploy/DEPLOY_CORE.md) section 7 |
| Parts and order | [BOM.csv](BOM.csv), deploy/ORDER_LEAN.md, carrier release f |
| Body | `cad/concepts2/quatrefoil_r6/`: tray and two corner blocks (new), frame, cap, camera adapter, tail pin, XIAO retainer (r5 files). Range mount from `cad/concepts2/quatrefoil_r4/`. Steps below that name r3 or r5 files: the r6 part of the same name |
| Carrier | Release f, `hardware/carrier_f/release_20261201f/` (board md5 ec8d2477074f802239f8b588ac9de852), not ordered. [RELEASE.md](../hardware/carrier_f/RELEASE.md), [bringup.md](../hardware/carrier_f/bringup.md). Release e does not fit the Matrix: do not use it |
| Motor test | [deploy/MOTOR_TEST.md](deploy/MOTOR_TEST.md) |
| Betaflight CLI | [deploy/betaflight_matrix1s.txt](deploy/betaflight_matrix1s.txt) |

Short names used below:

```
PCB_SPEC    docs/review/PCB_SPEC_2026-11-22.md     carrier spec: owner decisions (section 2), power (9), joints (11), mass (12), body interface (15)
DECISIONS   docs/review/DECISIONS_2026-11-22.md    standing rules (section 3), foot soles (section 4)
FRONTIER    docs/review/FRONTIER_2026-11-21.md     MaixCAM mass risk (section 7)
REVIEW      docs/review/REVIEW_2026-11-21.md       "review item n"
```

Limits for rev A (`bringup.md` section 10):

- Two packs on every flight. One-pack flight is prohibited. If a fuse opens in flight, land at once.
- One current limit: 6 A per motor, 24 A total, set by the limit-current step of MOTOR_TEST.md. No continuous burst
  over 10 s.
- Battery: throttle cap 3.30 V and committed landing 3.15 V, loaded volts at the flight controller. Set both from the
  regulator stop voltage (`bringup.md` section 8) before flight.
- Packs stay connected under motor power. The ESC's braking current returns to the cells; the 1320 uF bank cannot
  absorb it.
- Charge every pack to 4.20 V only, with the TP4056 (`bringup.md` section 10).
- Matrix battery pair 10 mm or shorter and laid together, hard rule (`bringup.md` section 0 step 6).
- Packs on: never plug the MaixCAM's USB into a PC or a charger, unless the cable's VBUS (red) wire is cut
  (`bringup.md` section 6 row 2b).
- No flight, tethered or free, until the stepped 6, 12, 18 and 24 A burst has passed at every step (`bringup.md`
  section 9).

Standing rules (DECISIONS section 3): disarm at once after any crash; Bluejay 0.21 or later on the ESC; check the motor
joints or plugs after any jammed prop; bench work with props off under about 3 min or with a fan on the flight board;
rooms up to about 25 C until the board thermal model for the closed Quatrefoil body is run [SIM-04 pending].

## 0. Print (Bambu P1S, PLA, Textured PEI at 55 C)

Plates in `cad/concepts2/quatrefoil_r3/print/`, sliced 23 Nov 2026 (`slice_report.json`):

| Plate | Parts | Time (est) | PLA, g (est) | Support in that, g (est) |
|----|----|----|----|----|
| `P1_frame.3mf` | Frame shell with the four lip-duct guards | 1 h 41 min | 29.87 | 8.10 |
| `P2_cap.3mf` | Cap | 1 h 35 min | 18.75 | 13.39 |
| `P3_tray_small.3mf` | Tray, camera adapter, XIAO retainer, tail pin | 56 min | 9.85 | 3.91 |

In all 58.47 g of PLA and 4 h 13 min of printing (calc). Settings in the plates (`print/work/process.json`,
`filament.json`): Bambu PLA Basic, 0.4 mm nozzle at 220 C, Textured PEI Plate at 55 C, 0.2 mm layers, 2 walls, 15 %
gyroid, 4 top and 3 bottom layers, tree supports from the build plate only, no brim, P1S start g-code.

1. Open each 3MF in Bambu Studio and read the plate type before sending: Textured PEI Plate, bed 55 C. Never the Cool
   Plate.
2. Print P1 and P2 as sliced.
3. Print `print/P3_tray_r4.3mf`, not `P3_tray_small.3mf`: it carries the r4 tray with the Pololu mount, plus the r3
   camera adapter, XIAO retainer and tail pin. 57 min, 9.97 g of parts and 3.91 g of support (Bambu Studio,
   `slice_report_r4.json`).
4. The Pololu fit is closed: no clash at 0, 5, 10, 15 and 20 deg camera tilt with the +0.3 mm tolerance solids, none in
   the full assembly at 10 deg (52 bodies) and none in the install sweep (Fusion, `quatrefoil_r4/build/pololu_log.txt`,
   run 3, 29 Nov).
5. Before P3, calliper the Matrix 1S 4IN1's height on its dampers against 5.5 mm (est, `ZM1` in
   `quatrefoil_r3/build/r3_layout.py`). The pack bay floor sits 3.0 mm (spec, `ZP0`) above that height. Stop if it reads
   more than 5.5 mm and take the reading to the owner. Borrow the calliper (ORDER_LEAN.md section 4).

Check:

- Each lip-duct throat, callipered just below the lip at three angles: 52.5 mm (spec, 2 x `RI` 26.25 mm in
  `r3_layout.py`), -0.2 to +0.1 mm.
- No stringing inside the ducts.
- Tray posts against RELEASE.md ("What the frame must provide"): four on the 25.5 mm Matrix pattern, two tail posts at
  H5 and H6 (+/-10.7, 48.2 board mm), 6.1 mm clear over the power zone and 16.0 mm over the XIAO zone (spec).
- Open: frame FE, static, modal [SIM-05 pending], drop [SIM-07 pending], and the 0.66 mm motor-mount ligaments.

## 1. Flight board on the bench (USB only, props off, no motors)

The BetaFPV Matrix 1S 4IN1 (no video transmitter). If the 4IN1 had gone and the 5IN1 II came instead, the steps
marked 5IN1 II apply too. The board ships with one of several gyros and BetaFPV's advice is to run their custom build
that matches it; use the official build only if it has a driver for the gyro fitted.

Before anything is powered, even over USB, fit the ELRS antenna the board ships with and secure its U.FL plug with a
drop of glue or a turn of tape. 5IN1 II: fit its video antenna too (on some boards USB alone powers the transmitter).
Leave the factory battery lead on: section 3 step 6 cuts its plug off and joins it to the carrier.

1. Configurator, CLI: type `status` and write down the gyro it names. Type `version` and write down the target (the
   BETAFPVG473 family).
2. Type `diff all` and save the whole output to a file: the only copy of BetaFPV's factory set-up. Copy its
   `vbat_scale` line (and `ibata_scale` and `ibata_offset` if present) into `docs/deploy/betaflight_matrix1s.txt`.
   The full chip erase below loses them, and the companion's 3.30 V and 3.15 V thresholds depend on that reading.
3. Check that official Betaflight 2026.6.2 has a driver for that gyro on that target. Stop if it does not: flash
   BetaFPV's matching custom build instead, and on that build re-run gate 2 (the MSP override hands channels 1 to 4
   back to the pilot 300 ms after the companion stops) before anything else depends on it.
4. Flash Betaflight **2026.6.2** exactly (the `serial` command changes after it), full chip erase.
5. 5IN1 II only: straight after flashing, load BetaFPV's vtxtable and put the transmitter in pit mode. On the bench,
   armed with props off, a 5.8 GHz receiver finds no carrier (LNK-02). The 4IN1 has nothing to set here.
6. ESC: read the firmware through the flight board's passthrough in the Bluejay configurator. Flash Bluejay 0.21 or
   later if it is older, set its start-up power limit and its temperature protection, and read all three back (SW-09).
7. Battery reading: section 3 step 8, once the carrier is joined.
8. Accelerometer: Setup tab, board level and still on a flat table, "Calibrate Accelerometer". Betaflight reports the
   accelerometer as 0 until this is done, and the companion then refuses every take-off. Repeat it on the finished
   aircraft (section 4 step 11).
9. UART: photograph both sides of the 4IN1 and find the UART with both TX and RX pads. In the CLI type `serial` and
   find that UART's line with function mask 0, never the mask-64 receiver port. The CLI file says UART1 and the 4IN1
   listing says UART2 (PCB_SPEC section 16, item 4): the photographs decide. Edit the file's `serial` line to it
   (`serial UART1 1 115200 57600 0 115200`, or the same with the chosen UART), paste the file, `save`, and check every
   line of its READ BACK list. Photograph the motor outputs too: JST1.25 3-pin sockets are what section 2 step 1
   assumes.
10. Radio: charge the LiteRadio 3's own battery over its USB-C port. Read its ExpressLRS version by the method
    BetaFPV's manual gives for this radio: 3.x, the same major version as the board's receiver (listed at 3.4.3);
    update it first if it is older. Set packet rate D500 (F1000 if D500 is not offered) and the same regulatory domain
    on both ends, then bind.
11. Switches: ARM on AUX1 and MSP OVERRIDE on AUX2, each on a latching two-position switch, never a momentary button
    (a momentary ARM disarms the moment a finger lifts). Write down which physical switch is which and label them on
    the radio.
12. Receiver tab: the sticks move the right bars; AUX1 high arms and AUX2 high is MSP OVERRIDE in the Modes tab; AUX11
    shows the uplink link quality (2012 us at 100 %, calc). Leave `rssi_channel` disabled: setting it stops
    Betaflight's own link-statistics updates.

AIRMODE is on by default in 2026.6.2; the CLI file turns it off (`feature -AIRMODE`). With it on, an aircraft armed on
the floor at zero throttle (the companion's IDLE and GROUNDED) runs full PID authority against the floor contact. In the
air the companion never commands below 0.15 throttle.

Check: gate 0 in DEPLOY_CORE.md section 7: version, receiver bound, ARM and disarm on the latching switch (fingers off
the radio for 10 s: still armed), motor direction and order in the Motors tab once motors are fitted (props off).

## 2. Motor test (contacts, throttle authority, efficiency, current limit)

[deploy/MOTOR_TEST.md](deploy/MOTOR_TEST.md). Hover point for this build: 0.298 N, about 30.4 gf, of disk thrust per
rotor at 128.27 g (calc from CFD, `docs/record/notes/cfd.md` section 6), 4.4 % (calc from CFD) under frame B.
MOTOR_TEST.md computes its coupon targets at 128 g (est) for frame B guards: recompute them from the weighed aircraft as
its Guard comparison says.

Open before the readings:

- Stand and coupon. MOTOR_TEST.md still names the frame B stand and guard coupons (`cad/frame_b/`). No stand or
  lip-duct coupon for the Quatrefoil duct is drawn.
- Supply lead. MOTOR_TEST.md powers the readings through an XT30 lead with a 1000 uF capacitor. This build has neither:
  the board takes power through the carrier's A30-F pack inputs, and no bench lead with an A30 plug is in ORDER_LEAN.md.
- MOTOR_TEST.md set-up step 2 solders motor 1 and takes no reading through a plug, whatever step 1 below shows. The
  owner settles that against PCB_SPEC section 2 D2.

1. Motor contacts (PCB_SPEC section 2 D2, route A), before any motor lead is cut. Mate one GTS V3 plug with a Matrix
   motor socket and pass 4.0 A for 15 min from the bench supply. Pass: 80 mV or less across the
   mated pair at 4.0 A (calc, the proposed 20 mOhm limit) and 25 K or less rise on the housing (proposed limit,
   thermocouple). On a pass the motors plug in and the hand-joint count is 25. On a fail, or with the check not run,
   each lead is soldered to the back of its socket pin (section 4 step 9) and the count is 37.
2. Readings, as MOTOR_TEST.md Readings. The go / no-go is throttle authority: at the hover thrust the throttle is 0.80
   or less of the limited range at 3.40 V and 0.85 or less at 3.15 V. A NO-GO goes to the owner before any further part
   is bought or printed: a higher output limit (only while one motor at it draws 6 A or less), a higher landing voltage,
   or the onboard stack kept for the rev B airframe.
3. The Betaflight Motors tab ignores `motor_output_limit`. At the 70 % limit never move a slider above 1700
   (1000 + 10 x the limit); slider 2000 is full output whatever the limit says (review item 3).
4. Limit-current step: use MOTOR_TEST.md as rewritten on 30 November, with a shunt in each pack's negative lead. The old step here
   (one meter moved between packs, two readings summed) is WITHDRAWN: it could read half the true current (est). Pass: 6 A or
   less per motor (24 A for four). Write the current and the limit kept into the comment above `motor_output_limit` in the
   CLI file and remove the word "provisional".

## 3. Carrier, XIAO and companion (XIAO ESP32-S3)

Carrier rev A: 30.0 x 71.8 mm, 2 layers, 0.8 mm (spec), under the Matrix. The board maker places every SMD part on the
top side: two pack inputs with a 20 A (spec) fuse each (JFC2410-2200TS), a bank of 4 x 330 uF (APXF6R3ARA331MF61G,
C133476), 1320 uF (spec) in all, a B5817W to the XIAO and an ideal diode behind the F4 site to the MaixCAM (Q10
AO3401A, Q11 and Q12 MMBT3906, R10 680 ohm, R11 3.3k), C5 220 pF, the 1 kOhm UART resistors, the 2 kOhm I2C
pull-ups, the XIAO sockets, and three JST-SH 4-pin plugs: J6 MAIX at X -8, J5 FLOW at X 0 and J3 FC at X 8 (spec,
`hardware/carrier/design.py`). Every plug has pin 1 on ground and pin 2 on its supply. The range sensor solders to four
wire pads at X 14.0 (spec). Order it as ORDER_LEAN.md sections 1 and 3 say; check capacitor polarity and rotation in
JLC's placement preview before paying (RELEASE.md).

Hand work is the 25 joints of PCB_SPEC section 11, 37 if the motor-contact rule stands (section 2 step 1). The order of
work and the first-power steps are `hardware/carrier/bringup.md`; read the section named in each step before doing it.

| Joints (PCB_SPEC section 11) | What | Step |
|----|----|----|
| 18 to 21 | Range wires to WP11 GND (square), WP12 3V3, WP13 SDA, WP14 SCL | 3 |
| 7 to 10 | A30-F pigtails to the 1+, 1-, 2+ and 2- pads | 4 |
| 1, 2 | Matrix factory battery lead, plug cut off, **10 mm or shorter, laid together (hard rule)**, to BAT+ and BAT- | 6 |
| 3, 4 | 28 AWG link, Matrix 5V pad to the carrier's 5V_IN pad | 6 |
| 5, 6 | J3 lead to the Matrix UART TX and RX pads | 6 |
| 11 to 13 | J5 lead to the 3901-L0X 5V, GND and TX | 11 |
| 14 to 17 | J6 lead to the MaixCAM 5V, GND, A18 RX and A19 TX | section 3b step 3 |
| 22 to 25 | Range wires to the Pololu 3417 GND, VIN, SDA and SCL | section 4 step 5 |

Conditional (PCB_SPEC section 11): +12 if the motor rule stands, +2 if the factory battery lead is too thin or short,
+1 if the range module's LPn floats.

1. Visual, unpowered (`bringup.md` section 1). Capacitor polarity: the black band, the negative side, toward -X on C1
   and C3 and +X on C2 and C4, the outer edges; the silk chamfers (the + side) toward the board centre line. D1's
   cathode band toward -X; Q10's single lead toward the tongue; Q11's and Q12's single leads toward -X; R10 (680 ohm) on
   the +X side, R11 (3.3k) on the -X side. No bridge on X1, X2, J3, J5 or J6; F1 and F2 marked 20 A; F3 to F5 empty,
   their bridges intact; JP2 open; C5 (220 pF) fitted.
2. Meter, nothing plugged in: the ten checks of `bringup.md` section 2.
3. Range wires first, before the Matrix and pack leads (`bringup.md` section 0). First identify the module's pins and
   I/O supply (section 3c step 1). Cut four 28 AWG silicone wires in four colours, each 80 mm or less, solder them
   into WP11 GND (square pad), WP12 3V3, WP13 SDA and WP14 SCL, and write down the colours. Meter each of the four pads
   to the 2+ pad: no steady tone. Leave the far ends free; they go through the tray's rings in section 4.
4. Pack leads: one A30-F pigtail into 1+ and 1-, one into 2+ and 2-. Practise on a bare carrier first (5 made, 2
   assembled: 3 bare, calc). Pre-tin pad and wire and use a large chisel tip. Meter each pigtail end to end against
   its pad. Route the range wires apart from the pack leads.
5. First power, no modules (`bringup.md` section 3 A). XIAO out. Bench supply at 4.20 V with a 0.2 A limit into one pack
   input (its lead needs an A30 plug, section 2), or one charged pack through a 10 ohm 2 W resistor, which ORDER_LEAN.md
   does not list. Pass: under 5 mA after 2 min, or falling steadily to it within 10 min; 5V, 5VX and 5VC under 0.1 V.
   Repeat on the second input. Discharge the bank through 10 ohm for 1 s and read VBAT under 0.1 V before step 6.
6. Matrix leads (`bringup.md` section 3 B): the factory battery lead with its plug cut off, trimmed to **10 mm or
   shorter and laid together, to BAT+ and BAT-: hard rule**, for the flow pin, the MaixCAM pin and the UART margin
   (`bringup.md` section 0 step 6). If the Matrix does not allow it, stop; a 28 AWG link from the Matrix 5V pad to 5V_IN; the J3 lead to the UART of section 1 step 9, pin 3
   to Matrix TX and pin 4 to Matrix RX, pins 1 and 2 empty. Meter every joint to its test pad and against its
   neighbours as the section 3 B table says.
7. Matrix on (`bringup.md` section 3 C): bench supply at 4.20 V with a 0.5 A limit. 5V reads 4.90 to 5.10 V; 5VX and
   5VC read at or up to 0.45 V below it. Stop if any of them is over 5.5 V or anything is hot.
8. Battery reading, on the same supply: multimeter on the Matrix BAT pads, adjust `vbat_scale` until the Configurator
   agrees within 0.02 V, `save`, and add `get vbat_scale` to the CLI file's READ BACK list.
9. XIAO (owned, plain ESP32-S3 with headers fitted). Key, once, before the first fit (`bringup.md` section 5): clip the
   D7 header pin flush with the underside of its header plastic (stub 0.2 mm or less) and press one cut 0.64 mm header
   pin into socket X1 contact 1 at (-7.62, 32.88), its top 0.2 to 0.5 mm below the socket's top face. Offer the XIAO
   reversed without force: it must stand clear by 4 mm or more. Then USB-C end toward the USB arrow on the top silk.
   With it seated and nothing powered, meter 5VX to the XIAO's 5V pin: continuity; 5VX to its D6 pin: no beep (`bringup.md`
   section 5). Stop if D6 beeps: the XIAO is reversed. Repeat after every re-seat. Seat its U.FL Wi-Fi antenna and
   secure the plug.
10. Back-feed (`bringup.md` section 6 row 1): with only the XIAO's USB connected, the 5V test pad stays under 1 V.
11. Flow lead: J5 lead, pin 1 GND, pin 2 5 V, pin 3 flow TX, pin 4 no wire, soldered to the 3901-L0X's GND, 5V and TX;
    its RX stays open. Before mating, power the sensor on the bench and read its idle TX: 3.45 V or less (the
    ESP32-S3's absolute maximum is 3.6 V, spec). Meter the lead end to end against `bringup.md` section 4.
12. Firmware: `cp firmware/include/secrets.h.example firmware/include/secrets.h`, set a new access-point passphrase,
    and flash PlatformIO environment `companion`. Before step 10 of DEPLOY_CORE.md section 7 only bench work is done
    on it, and nothing flies on a build whose host tests have not passed.
13. USB readout: send `v` over the XIAO's USB serial (115200) for a 5 Hz line of mode, height, raw range, vx, vy,
    accelerometer counts per g, Betaflight armed / MSP OVERRIDE / alive / replies per second, the command source, the
    vision-link counters and the range sensor's rate and errors. Power up on a 3 cm block: the 3901-L0X needs its lens
    more than 2 cm (spec) from the ground at power-up. Props off, the board powered and disarmed:
    - `acc` reads a plausible counts per g (2048 (spec) on an ICM-42688-P) within a few seconds of sitting still. A
      line "calibrate it in the Configurator" means section 1 step 8 was skipped.
    - `rps` about 50. Under 40: check `serial_update_rate_hz = 500` was saved.
    - Flip MSP OVERRIDE and ARM (props off): `ovr` and `arm` follow the switches. Stop if the boot line "MSP OVERRIDE
      is mode bit N" says NOT FOUND: the companion then never applies throttle.
    - Floor reading: aircraft on the floor, write down `raw` (or "(invalid)"). `land_height_m` in CompanionConfig sits
      above that number with margin (default 0.05 m); if the floor reads 0.05 m or more, raise it and rebuild.
14. Flow calibration and carry gate, on the assembled aircraft (after section 4). Props off, send `c`, rock the
    aircraft by hand 0.5 m over a textured floor for 10 s in pitch and in roll; it saves only on a good fit. Then send
    `v`, hold it level 0.5 m up and carry it 1 m forward, then 1 m to the right. Pass: vx positive going forward, vy
    positive going right. Flip a wrong sign with `flow.vel_sign_x` / `vel_sign_y` in CompanionConfig, rebuild, repeat.
    Never fly HOLD before this passes. Repeat after any re-mount of the sensor or a frame swap (review item 64). The
    lens sits 35.0 mm ahead of and 2.0 mm right of the gyro (calc, `estimator.h`): a 200 deg/s yaw reads as about
    0.12 m/s sideways (calc), with no correction in the firmware; the flight SIL with this error is open.
15. Bench source: the laptop joins the companion's Wi-Fi (20 MHz channel, 8.5 dBm (spec)); `vision/run.py` sends to
    192.168.4.1. The access point runs only while Betaflight reports disarmed; the build that keeps it on while armed
    is for the tethered gates 4 and 5 only.
16. Boot latch: after any companion reset the aircraft stays with the radio until Betaflight has been seen DISARMED,
    the accelerometer scale has been learned (disarmed and still for 1 s), and the commanding source has released and
    re-pressed ARM. A companion reset in flight leaves the pilot flying.

Check: gates 1 and 2 (MSP readback with a pattern; pull J3 and the sticks return to the radio within 350 ms on the
blackbox; the companion cannot move ARM). With the companion streaming and MSP OVERRIDE on, flip override off (props
off): the readout's mode goes to 5 (HANDBACK) and stays there until the source re-arms.

Throttle mark, before any override flight. If the radio's throttle stick does not spring to centre, Betaflight gives
the aircraft whatever that stick says whenever the companion goes silent (HANDBACK, or override flipped off). In the
tethered pilot hover (section 6), find the hover stick position and put a tape mark on the gimbal there; park the stick
on the mark for every override flight. Until review item 4 is fixed, one bad range frame during a link-loss hold also
hands back (SAF-14 PARTIAL). A range loss high up is flown down blind, and the ceiling is 1.0 m until range validity
against true height has been logged. Blind from 1.0 m the aircraft meets the floor at about 1.4 m/s (sim) at 110.2 g,
more at this mass [SIM-07 pending], above the 0.62 to 0.74 m/s (sim) at which frame B first cracks on a hard floor; the
Quatrefoil drop case is not run. Fly over a foam mat.

## 3a. Status light (not in this build)

Skip this section. Carrier rev A brings out no pad for XIAO D0 (`hardware/carrier/design.py`, X2 pin 1 unconnected),
and the Quatrefoil r3 CAD has no light window or plug. The firmware drives a strip on GPIO3 (D2) if one is fitted on a later
board (`src/companion/status_light.cpp`, `led_strip_rmt.cpp`; patterns in DEPLOY_CORE.md section 9). The bench table
below is the pass for that board, props off, laptop as the bench source in FOLLOW and the `v` readout open (its `light`
field is the pattern number). From the second row on, Betaflight is armed with MSP OVERRIDE on and a helper holds the
aircraft level about 0.5 m over a textured floor:

| Do this | Strip shows | `light` |
|----|----|----|
| Power up, Betaflight disarmed | dim white, steady | 1 |
| Arm, override on, source ARM held, nobody in view | soft white breathing | 2 |
| Walk into view (enrolled), lock confirmed | steady, the gallery colour (cyan by default) | 3 |
| Turn half away until the lock is unsure, or stand beside a lookalike | steady amber | 4 |
| Switch the laptop to MANUAL or ASSIST | white on every other LED | 5 |
| Close `run.py` (link lost) or cover the camera until FAILSAFE | red slow pulse (2 s) | 6 |
| Bench supply down to 3.25 V for 2 s (props off) | red fast blink (2 Hz) | 7 |
| Flip MSP OVERRIDE off while armed | solid red | 8 |

Pass: every row as listed, LOCKED in no other row, and the `led` time in the `v` line under 100 us with `skip` at 0.

## 3b. Vision computer: Sipeed MaixCAM Lite

Interface, framing and rules: DEPLOY_CORE.md section 10. Steps 8 and 11 of DEPLOY_CORE.md section 7.

1. On arrival, weigh the board, the GC4653 camera and its cable together on the 0.01 g scale. Stop if it is over 16 g
   and take it to the owner before P3 is printed (FRONTIER section 7, risk 1). `r3_cg.py` carries 8.5 g board, 5.0 g
   camera and 0.45 g cable (est): write the reading down for its mass sum. Read Sipeed's pinout for the 5 V input and
   a 3.3 V UART that is not the Linux console (A18 RX, A19 TX on the carrier's lead).
2. Flash the MaixPy image named in `vision/maixcam/README` onto the microSD card and pin its version; install the
   onboard app. On USB, on the bench: person detection at 25 frames per second or more for 10 min, 1.8 W or less at
   5.0 V, the SoC at 80 C or less in still air with no throttling, a 0.15 m card at 3.0 m measuring 70 px or more in
   the crop channel. Check that the app keeps the MaixCAM's Wi-Fi off while the companion reports Betaflight armed.
3. J6 lead (power off): pin 1 GND, pin 2 5 V, pin 3 MaixCAM RX (A18), pin 4 MaixCAM TX (A19), soldered at the
   MaixCAM (`bringup.md` section 4). A 22 uF 10 V X5R or X7R capacitor goes across 5 V and GND within 10 mm of those pins, sleeved (bringup section 9, step 3; 27 of 30 hand joints). Meter it end to end before mating. Keep JP2 open. Disconnect the MaixCAM's USB
   before moving its plug, and never plug a MaixCAM on its own USB into FLOW. Packs on: no MaixCAM USB to a PC or a
   charger, unless the cable's VBUS (red) wire is cut; a 5.10 V rail feeds about 0.7 A into a host at 4.75 V (sim, c12;
   `bringup.md` section 6 row 2b). The camera cable goes into the MaixCAM's
   camera connector with its contacts the way the connector shows; the 150 mm cable only if the stock one does not
   reach.
4. Back-feed (`bringup.md` section 6 row 2): with only the MaixCAM's USB connected, the carrier's 5V test pad stays
   under 1 V: the ideal diode (Q10) blocks it.
5. Power gate V2-P (`bringup.md` section 7, row 1; ELE-11): every load running, props off, 3.30 V at the cell or
   supply. Pass: 4.40 V or more at the MaixCAM's 5 V pin, read at the module, at the lowest point on the scope.
   On a fail, the fallback is a Pololu U3V16F5 boost for the MaixCAM (PCB_SPEC section 9), not in ORDER_LEAN.md.
6. Check (props off): the MaixCAM sends unarmed commands at 30 Hz with the laptop off; the `v` line shows source 2 and
   the vision-link counters with frames rising and 0 CRC errors over 10 minutes. Then run the laptop first and the
   MaixCAM second: the source stays 1 while the laptop runs; close `run.py` and the USB console prints "command source
   UART (onboard)" about 0.4 s (spec) later.

## 3c. Range sensor: Pololu 3417 (VL53L5CX), front

Step 9 of DEPLOY_CORE.md section 7. Rules: DEPLOY_CORE.md section 4. The SparkFun SEN-19013 does not fit the nose
without moving the nose wall (`quatrefoil_r4/build/fit_change.json`); do not use it. No rear sensor in this build: rev A
brings out no pad for XIAO D2 (`design.py`, X2 pin 3), and D2 stays unpulled (`bringup.md` section 2, check 8).

1. On arrival, before any wire goes on the carrier (section 3 step 3): identify the board's pins from Pololu's
   dimension diagram 0J1873 (VIN, GND, SDA, SCL, LPn, INT, I2C_RST, VDD). `bringup.md` section 0 accepts only an I/O
   supply of 3.0 to 3.6 V or a level shifter; confirm on Pololu's 3417 page that its I2C is level-shifted to VIN,
   which the carrier feeds from 3V3. Meter LPn high and I2C_RST low with VIN powered. Tie a floating LPn to VIN at the
   module (+1 joint).
2. Mount it on the r4 tray, turned 90 deg from the r3 placement: sensor face forward, pin row up, centred on the r3 nose
   bore (y -10.2, z 8.4 mm, spec, `quatrefoil_r4/build/r4_pololu.py`). One M2 x 5 pan-head screw through the board's -y
   hole into the tray's screw column; the +y edge sits in the tray's hook. No header.
3. Wires to the module, in section 4 step 5: thread the four free ends from the carrier through the tray's printed rings
   (x 19, 35, 51 and 63.2 mm, spec, `r3_layout.py`) and solder WP11 GND to GND, WP12 3V3 to VIN, WP13 SDA to SDA and
   WP14 SCL to SCL. The modelled route is 67.7 to 71.8 mm (calc, `pololu_fusion_run1.json`), under the 80 mm limit. Do
   not bundle them with a pack lead. Meter each module pin to its carrier pad (continuity), then the six pairs of the
   four wires: no beep (`bringup.md` section 4, TOF row).
4. Bench, props off, aircraft assembled: the boot line names the front sensor at 0x29 and its rate. Run the zone
   direction check of `bringup.md` section 7a (send `z` over USB) before the bench mask and before any flight. The
   firmware has `TOF_FRONT_TURNS_CW = 1` in `firmware/src/companion/tof.h` and `vision/pursuit/rangefuse.py`. All four
   sides wrong but turned the same way: change both files together and rebuild. Stop if up and down are right but left
   and right are swapped, or the reverse: do not fly.
5. Range within 5 % of a tape at 0.5, 1, 2 and 3 m on white card, grey card and the darkest clothes to be worn, room
   lights on and off; 30 +/- 1 Hz for 10 min with 0 I2C errors; 3.25 V or more at the module with everything running;
   SCL at the module on the scope, lowest above -0.5 V and low level under 0.54 V (`bringup.md` section 7); 10 of 10
   clean boots.
6. Bench mask: send `m` in an empty room, props off. Then gate R5: in an empty room no unmasked zone reads under
   0.5 m. The CAD field check finds no ray of the 45 x 45 deg field blocked (calc, `quatrefoil_r3/build/fov.json`).

## 4. Assembly (Quatrefoil r6 tray and blocks, r5 frame and cap)

x forward, y left, z up, as in `r3_layout.py`. The tray is the service floor and closes the frame from below; the cap
closes the pack hatch on top.

1. Motors into the frame's four pods, 3 x M1.4 x 3 each from the motor packet, never longer (ORDER_LEAN.md section 4).
   Push each screw home and turn the motor by hand: no rub (review item 26). Spin direction and order as the CLI file
   gives: motor 1 rear right, 2 front right, 3 rear left, 4 front left (props off).
2. Flow sensor into the tray's flow cradle from the rear, lens down, before the carrier goes on (`r3_build.py`). Its
   lens sits 35.0 mm ahead of the motor centre (spec, `r3_layout.py`).
3. MaixCAM into the tray's rails from the +y end; the frame wall closes that end when the tray goes in.
4. Range module on its mount (section 3c step 2).
5. Carrier and Matrix (release f, body r6, `cad/concepts2/quatrefoil_r6/README.md`). **Measure the real Matrix first**: holes,
   outline, part and plug heights, which face its lead leaves, motor lead length. The four motor plugs and the USB plug go in
   from below. Matrix component side up, **arrow to the rear left**, on two fixed +y posts and the two loose corner blocks for
   the -y posts; M1.4 x 6 from above, M1.4 x 3 from below into the blocks. The blocks' hooks hold the carrier's front edge,
   H5 and H6 its other end. Motor plugs: 1 rear right to ESC4, 2 front right to ESC3, 3 rear left to ESC2, 4 front left to
   ESC1. **50 mm motor leads (spec) do not reach one socket (51.5 mm in plan before slack) and leave 4.3 and 7.2 mm on two
   others (calc): extend the short ones by about 15 mm.** Solder the BAT pair from below: BAT+ is the right pad (X 3.3), BAT-
   the left (X -0.9), the other way round from release e. Read "rev F" on the board first. Then the two props-off checks of
   the CLI file's board alignment block. Seat the XIAO (section 3 step 9), then the
   XIAO retainer with its feet on H5 and H6 under the two tail screws. Check the H5 and H6 posts against the J6 and J3
   solder fillets (RELEASE.md). Thread and solder the range wires (section 3c step 3).
6. Camera: the GC4653 in portrait on the camera adapter, 0.5 mm foam tape between plate and board back, the adapter's
   two bars on the M2 pivot between the cheeks. The camera field is clear from 0 to 20 deg tilt (calc, `fov.json`), and
   the Pololu fit is clear over the same range (section 0 step 4). Write the tilt into the device's camera profile, draw a witness line across camera and cheek and photograph
   it, and calibrate the lens with a checkerboard before any FOLLOW flight (VIS-04, review item 63).
7. ELRS antenna: its 31 mm (spec) element into the guide across the +y arm crest (`WIRE` in `r3_layout.py`), plug
   secured. No pack, lead or tall part within 15 mm (spec) of it (PCB_SPEC section 15). The RF placement study of the
   antenna is open. The XIAO's Wi-Fi antenna stays on the XIAO, plug secured; it is for the ground only.
8. Tray into the frame from below, 4 x M1.4 x 5 into the bosses on the inboard duct walls (`r3_plan.py` BOSS,
   `r3_cg.py`).
9. Motor leads. Route A passed (section 2 step 1): plug each motor into its Matrix socket. Otherwise solder each lead
   to the back of its socket pin, once: lay the lead along its route before cutting (the leads are 50 mm, spec),
   inspect every joint under magnification (a bridge between two phases does not show on the meter), glue each lead
   within 10 mm of its joint, and give each motor its first spin props off on the bench supply limited to 1 A. Stop if
   the supply sits in current limit with no spin: that is a bridge.
10. Packs, cap and feet. The two numbered GNB packs drop through the hatch into the bay above the Matrix, one each side
    of the divider, on the puncture shield, with 0.5 mm (spec) foam each side (`r3_layout.py`). Close the cap: it pivots
    at the front of the bay and the tail pin goes in along x from the tail (`r3_build.py`). The drop-test criterion for
    the cap's retention is not set. Foot soles: 5 mm of foam or more (DECISIONS section 4, item 3).
11. Accelerometer calibration again, on the finished aircraft standing on its feet on a level surface, and after any
    frame, damper or board swap (review item 22).

Check: weigh it, ready to fly. PER-02 allows 130 g. The r3 sum is 128.27 g with the CG at (0.65, 0.68, 11.42) mm
(calc, `r3_cg.py` with the CAD body masses in `body_mass.json` and estimated bought parts, release d's carrier); with
release e it is 128.42 g on the r5 basis and 128.59 g on PCB_SPEC section 12's 124.8 g two-pack basis (est,
RELEASE.md). Weigh the MaixCAM and the two packs on their own first (RELEASE.md, confirm
item 12). Stop if the aircraft reads over 130 g and take it to the owner before any flight. At 100 g or more, outdoor
flight in the UK needs a Flyer ID and an Operator ID (OPS-01).

## 5. Packs, carrier inputs and charging

Two GNB 1050 mAh 1S 60C LiHV packs, A30 cabled, each into its own A30-F pigtail on the carrier (1+ and 1-, 2+ and 2-),
each behind its own 20 A (spec) fuse.

1. Two packs on every flight (PCB_SPEC section 2 D3; `bringup.md` section 10). At the 24 A limit each pack carries
   12 A (sim) through its fuse; the only A30 rating found is 15 A continuous (spec, PCB_SPEC D3).
2. Number the packs as a pair and charge them together. Meter each at its plug and connect the second only within
   0.05 V, about 1.1 A of cross current (sim). At 0.30 V it is about 6.6 A (sim) and the fuse does not open
   (PCB_SPEC section 9).
3. The carrier has no reverse-polarity protection and its bank fails short. Meter every hand-made A30 lead before its
   first connection: continuity from the A30 + contact to its + pad, none to the - pad.
4. The fuses clear hard shorts only. A resistive fault from about 40 mOhm at a 3.40 V cell to 55 mOhm at 4.35 V may not
   open within about 100 s, at up to about 220 W (sim). Inspect after any smell, heat or sag. The fuse protects nothing
   upstream of itself: keep the pack leads, A30 plugs and pigtails short, strain-relieved and apart (PCB_SPEC
   section 9).
5. Braking peak at the Matrix BAT pads: 6.25 V (sim, upper case) on the 30 ns edge with a full 4.35 V cell, against a
   provisional 5.5 V limit (`bringup.md` section 9). What acts on it is the 10 mm paired lead and the 4.20 V charge:
   5.59 V at 4.35 V and 5.44 V at 4.20 V with 7.5 nH (sim, release-d carrier, two packs; `bringup.md` section 10). The
   check is `bringup.md` section 9, on the tethered stand.
6. Charger: the TP4056 1 A USB-C module with protection (ORDER_LEAN.md section 2), 4.2 V +/- 1.5 % (spec), 1 A
   (spec). Charge every pack to 4.20 V only, with the TP4056 (`bringup.md` section 10), below the packs' 4.35 V LiHV
   full charge. Solder an A30-F pigtail to the module's B+
   and B- pads (the 5-pack gives two to the aircraft, one to the charger, and leaves two, calc); nothing on OUT. Use
   a USB-A to USB-C cable: many such modules lack the resistors a C-to-C charger needs to start. Charging the pair
   together takes a second module and a second pigtail from the same 5-packs.
7. One float rule per module: 30 min after the module stops, the pack reads 4.15 to 4.22 V. Use a module that does
   (review item 69).
8. Charge and store the packs inside the LiPo safety bag, on a non-flammable surface, attended. Before every charge,
   meter the rested pack and scrap it if it is swollen, dented or its wrap is torn. Open: no scrap voltage or storage
   voltage for these packs is set; OPS-03 still carries the 18650's values.
9. Unplug both packs at landing. Inspect them after any crash.
10. Endurance on two packs is not simulated [SIM-01 pending]. The 20 min target stays for rev B (PER-03).

The LiteRadio 3 charges its own battery through its USB-C port; switch it off after flying.

## 6. First power, radio check and tethered hover

1. First power of the assembled aircraft, props off, on the 3 cm block so the 3901-L0X initialises. Write down the
   expected current first: avionics about 3.6 W (est) with the MaixCAM running, so about 1 A (calc) at 3.7 V. Bench
   supply on BAT+ and BAT- with no pack (`bringup.md` section 8), 3.70 V, 1.5 A limit. Pass: current near the written
   figure, supply out of current limit.
2. `bringup.md` section 7, props off: the MaixCAM pin, XIAO 3V3 at 3.23 to 3.37 V, SCL, and the MSP, flow and MaixCAM
   frames each received by the XIAO. Stop if any rail is more than 5 % off.
3. Regulator stop voltage (`bringup.md` section 8): disarmed, props off, bench supply on BAT+ and BAT-, 3.70 V, 4 A
   limit, every 5 V load on. Step down 0.05 V every 10 s. The stop voltage is the BAT pad reading at the first of: the
   MaixCAM pin under 4.40 V, the flow pin under 4.5 V, or any reset. Record it and which came first (ELE-08), then
   step back up and record where everything recovers. Set the landing threshold to stop + 0.52 V or more and the
   throttle cap to landing + 0.15 V or more. The firmware's 3.15 V and 3.30 V hold only for a stop of 2.63 V or lower.
4. Gate V2-P at 3.30 V (section 3b step 5).
5. LNK-04 as flown: at 10 m, the MaixCAM detecting and recording and every Wi-Fi radio off, the aircraft nose-on and
   then side-on to the radio, the radio held normally: the Configurator's AUX11 at 1961 us or more (95 %, calc) every
   time. Repeat with the companion's Wi-Fi on before the tethered gates 4 and 5, which fly on it.
6. Limit-current step (section 2 step 4).
7. UART, 5 V pins and braking peak at real current (`bringup.md` section 9, a no-fly gate: no flight, tethered or
   free, until every part has passed and is logged), tethered on the stand, props on for this step only. Identify the
   MaixCAM's input capacitance first (logged), then the 22 uF part (fitted by default) at the MaixCAM end of the J6
   lead (+2 joints). Step the burst 6, 12, 18 and 24 A: 2 s each, the 24 A step then up to 10 s, 2 min of cooling
   between, every step logged. A fail at a step ends the test there. UART: pass when `msp-drop` does not rise at any
   step; C5 is fitted, so if it rises, stop. 5 V pins: MaixCAM 4.40 V or more at its lowest, flow 4.5 V or more as a
   1 us average, at every step. Braking: scope tip on Matrix BAT+ with a ground spring to BAT-,
   cut the throttle from 25, 50, 75 and 100 % of the limit, and stop if the trend will pass the limit at the next step.

Then, over the foam mat, tethered as DEPLOY_CORE.md section 7 says, each powered up on the 3 cm block:

- Gate 3, tethered hover by the pilot. Read the hover throttle from the blackbox as rcCommand throttle / 1000, which is
  the companion's 0 to 1 throttle now that it maps 1050 + 950 x t; set `hover_seed` in `companion.h` and rebuild. Keep
  the gyro spectrum of this flight (STR-06, ELE-13). Try Betaflight's landing failsafe here, once the hover throttle is
  known (DECISIONS section 2, item 6).
- Gate 4, tethered ALT_HOLD at 0.5 m; gate 5, link loss 5 of 5.
- Gate TH-1 at the hover current (DEPLOY_CORE.md section 7 step 15), thermocouples on a pack, on C1 (`bringup.md`
  section 7, row 5) and on the Matrix beside an ESC stage [SIM-04 pending].

Range log before raising the 1.0 m ceiling (`alt_ceiling_m`): hover at 0.3, 0.6 and 0.9 m over the real floor (and any
dark or shiny patch that will be flown over) with a tape measure beside it, and log `raw` against the true height.
Raise the ceiling only to a height where every reading was valid and within 5 cm.

## Hardware notes

- BAT+, BAT- and the pack pads sit on a ground plane and a wide pour: pre-tin pad and wire and use a large chisel tip.
- Meter every hand-made lead end to end before it is mated. Wire colours on these leads are not standard.
- The three plugs take the same 4-pin lead. Read the MAIX, FLOW or FC label before mating.
- F3 to F5 are bridged 0603 sites: cut a bridge and fit a 2 A fuse to isolate one 5 V branch (`design.py`). F4 is in
  the MaixCAM feed, ahead of Q10. C5 (220 pF) is fitted.
- If the photographs of the Matrix show buzzer pads, a 5 V active buzzer on them sounds Betaflight's battery warning,
  also when disarmed.
- Dry winter air: touch earthed metal before handling the flow sensor, the range module and the boards.
- No low-voltage buzzer is fitted and the LiteRadio has no screen, so the pilot's low-cell cue in flight is the
  companion's own landing below the set threshold.
- The companion's Wi-Fi runs a 20 MHz channel at 8.5 dBm (spec) on channel 1, on the ground only.

## Things the laptop and the companion do differently on purpose

These apply to the laptop bench source. When the laptop's control loop stalls, its sender keeps the link alive with a
level, ALT_HOLD + FAILSAFE packet that keeps the ARM flag of the last command (`vision/pursuit/link.py`), so the
companion levels and holds the height it had until fresh commands return. Only the operator clears ARM, and that takes
effect on the very next packet even during a stall; the companion reads a packet without ARM as "operator released"
and descends under altitude hold, never cutting the motors. Host tests:
`test_stall_substitute_keeps_arm_and_holds`, `test_deadman_release_clears_arm_during_a_stall` (vision) and
`test_laptop_disarmed_packet_lands_not_cuts` (firmware). On the aircraft the MaixCAM drops its LOCKED and ARM flags
itself when its pipeline stalls for 150 ms, and the companion treats a command from a frame older than 150 ms as HOLD.
