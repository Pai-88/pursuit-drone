# Firmware architecture: the XIAO companion, PURSUIT-1 (onboard build)

The XIAO ESP32-S3 is the safety computer of the onboard build (FRONTIER_2026-11-21.md sections 2.5 and 6.2,
DECISIONS_2026-11-22.md): Betaflight 2026.6.2 on the Matrix 1S 4IN1 stabilises in ANGLE mode, the MaixCAM sends
setpoints over the UART (protocol version 3), and the companion turns them into MSP stick overrides behind the shield,
holds height on the 3901-L0X, runs the front VL53L5CX and the optional rear VL53L1X, holds or releases Betaflight's
arming, and runs its access point only while Betaflight reports disarmed. Every number below is read from the source
at the line given (2026-11-22) and tagged (spec) for a datasheet or Betaflight value, (calc) for arithmetic and (est)
for an estimate. Nothing has been built, flashed or flown: the behaviour described is what the code and its host tests
say, not a measurement.

Change of 22 Nov 2026 (DECISIONS_2026-11-22.md section 4 item 2): the front VL53L5CX runs 4x4 in continuous mode at
30 Hz instead of 8x8 at 15 Hz, end to end: the guaranteed-range table, the zone mapping, the floor rule, the blind
timing, the frame pacer and the protocol's ToF frame (16 zones, 30 Hz). Sections 1, 4, 5 and 6 describe it; the line
numbers below are those of the changed sources.

## 0 The figures

The four figures `docs/record/fig/arch_fw_signals`, `_timing`, `_states` and `_layers` (code `tools/figures/arch_fw/`,
`run_arch_fw.m`, MATLAB R2026a batch and Simulink) were drawn from the design before this one: no range sensors, no
shield, protocol version 2 on the UART and the laptop's ARM key as a take-off. They need redrawing by their owner.
`arch_fw_consts.m` reads every value from one source line and stops on a pattern that matches no line or several; 11
of its patterns no longer match exactly once:

| Value | Why | Where the value is now |
|---|---|---|
| `poll_status_every` | the poll asks for MSP_STATUS_EX, not MSP_STATUS | `fc_link.cpp:40` |
| `uart_baud`, `uart_header`, `uart_trailer` | `uart_frame.h` aliases the header's constants | `pursuit_link.h:236`, `:228`, `:229` |
| `stick_centre_us`, `stick_half_us` | sticks through `companion_stick_us` | `companion.cpp:43` to `47` |
| `air_min_throttle` | set as `ah_.min_throttle` | `companion.cpp:52` |
| `ground_vz_ms` (field loop) | replaced by `ground_dh_m` and `ground_dwell_s` | `companion.h` (ground contact, EC-04) |
| `bf_angle_limit`, `bf_yaw_rc_rate` | repeated in every profile (four lines each, FC-04) | `betaflight_matrix1s.txt:172` on (profile 0 last), `:225` on |
| `bf_pid_denom` | the line is deleted (FC-08) | `betaflight_matrix1s.txt`, motors section |

## 1 Wiring and links

| Link | Value | Source |
|---|---|---|
| Betaflight (MSP v1) | UART1 of the XIAO on D3 TX, D4 RX, 115200 baud; the AIO's UART1 (or UART4) with mask 1 | `main_companion.cpp:83`, `:590`; `betaflight_matrix1s.txt:43` |
| 3901-L0X (MSP v2, range and flow) | UART0 RX only on D1, 115200, read in the receive callback 2 idle symbols after a burst | `main_companion.cpp:94`, `:591` to `593` |
| MaixCAM | UART2 on D8 TX, D9 RX, 460800 baud (spec of the link), RX ring 1024 B, TX ring 512 B, RX pull-up | `main_companion.cpp:85` to `88`, `:594` to `597`; `pursuit_link.h:236` |
| commands in | `pursuit_onboard_cmd_t` 42 B (48 B framed), 30 Hz; only onboard commands are taken from the UART | `pursuit_link.h:417`, `:238`; `main_companion.cpp:244` |
| telemetry out | `pursuit_onboard_telem_t` 55 B (61 B framed) every pass | `pursuit_link.h:418`; `main_companion.cpp:351` |
| ToF frames out | `pursuit_tof_t` 58 B (64 B framed): the front's 16 zones (4 x 4), 30 a second on average (every front frame), a burst of two; 154 B at 15 Hz before 22 Nov | `pursuit_link.h:419`, `:240`; `tof.h:194`; `main_companion.cpp:353` |
| UART line load | 1440 B/s in and 4970 B/s out of 46080 B/s: 3.1 % and 10.8 %, 13.9 % added (calc; 14.95 % with the 8x8 frame at 15 Hz) | `uart_frame.h:28` to `29` |
| range sensors | I2C on D5 SCL (GPIO6), D10 SDA (GPIO9), 400 kHz; the rear's XSHUT on D2 (GPIO3, a strapping pin) | `tof_hw.h:29` to `34` |
| front VL53L5CX | 4x4 in continuous mode at 30 Hz (DECISIONS section 4 item 2; UM2884 allows 1 to 60 Hz in 4x4), 45 x 45 deg (spec), 11.25 deg a zone (calc), the driver's other settings at their defaults; at 0x29, moved to 0x30 when a rear is fitted | `tof.h:86`, `tof_hw.cpp:106`, `:205`, `tof_hw.h:34`, `main_companion.cpp:608` |
| rear VL53L1X | optional, not fitted in the build as ordered; detected at boot (pull-down read; a fitted module's pull-up wins), short mode, 50 ms budget, 66 ms period | `tof_hw.cpp:60`, `:118` to `120` |
| ToF task | core 0, 8192 B stack, priority 2, polls every 4 ms; a 4x4 frame is 192 B over I2C, about 5 ms of each 33 ms (calc); bus clear and restart after 5 failures or 500 ms of front silence, 20 restarts at most | `tof_hw.cpp:16` to `19`, `:206` |
| laptop (bench, or on the ground) | UDP 14550 in (version 2, 34 B), 14551 out (38 B), 8 datagrams a pass at most, each read whole and flushed | `pursuit_link.h:49` to `50`; `main_companion.cpp:95`, `:257` to `260`; `companion_io.h:165` |
| Wi-Fi | only while Betaflight reports disarmed for 2 s with the companion on the ground (the laptop bench build keeps it); channel 1, 8.5 dBm, 20 MHz, beacons 500 TU, 11b rates off, all read back at start | `companion_io.h:186`; `main_companion.cpp:770`, `:371` to `385` |
| status light | 10 LEDs on D0 | `main_companion.cpp:89` |
| builds | `env companion` (onboard) and `env companion_laptop` (`PURSUIT_LAPTOP_BENCH=1`: no ToF required, Wi-Fi in flight, either source may take off) | `platformio.ini:92` to `125`; `main_companion.cpp:106` to `113` |
| drivers | SparkFun VL53L5CX Arduino Library 1.0.3 (ST's ultra lite driver), Pololu VL53L1X 1.3.1, outputs limited to distance, status, targets and ambient | `platformio.ini:103` to `116` |

The Betaflight poll is one MSP_MULTIPLE_MSP a pass: ATTITUDE and RAW_IMU every pass, STATUS_EX every 5th (10 Hz),
ANALOG and RC every 25th (2 Hz) (`fc_link.cpp:40` to `42`). An MSP_SET_ARMING_DISABLED takes the poll's slot on the
pass it is sent (`fc_link.cpp:25`). RC gives the ELRS uplink link quality from CRSF channel 15 (`fc_link.h:70`,
`companion_io.h:217`). Image size: RAM 51,736 B (15.8 %), flash 880,769 B (26.4 %) for `env companion` (build output
after the 4x4 change; 52,608 B and 881,321 B before).

## 2 One 20 ms pass (`main_companion.cpp` `loop()`)

1. Sleep to the tick, no catch-up burst after a stall (`:625`, `:630`).
2. Drain the Betaflight UART into `FcLink` (`:636`); copy the 3901-L0X range and flow under the lock.
3. Learn the accelerometer scale while disarmed and still.
4. Commands: the UART first (onboard commands converted with their camera frame's age and counter), then the UDP
   drain while the access point is up; `CommandArbiter` lets one source in (`:241` to `260`).
5. Fill `CompanionInput`: range, its repeat count and age, the sensor streaming flags, attitude, IMU, Betaflight's
   armed and disarmed state from a fresh STATUS, profiles, battery volts, amps, mAh and age, the access point.
6. Range sensors: snapshot the task's newest results and classify them with last pass's height; on the ground, in
   the take-off and the last blind centimetres the landed lens height stands in, so the floor is not an obstacle at the
   hand-over (`:713` to `723`, `tof.h:139`).
7. USB console (bench commands only while known disarmed on the ground), calibration and the bench mask.
8. `Companion::step`.
9. Arming: the interlock's hold or release while known disarmed, the ground disarm while armed on the floor
   (`:740` to `748`, `companion_io.h:202`).
10. MSP_SET_RAW_RC unless HANDBACK, parked (disarmed 5 s) or stopped with `x`; the gate-1 pattern 1300, 1400, 1000,
    1700 with `p` while disarmed (`:751` to `761`).
11. The poll (`:762`), the light, the chip temperature once a second, telemetry and the ToF frame (`:766`).
12. Start or stop the access point (`:770`); the USB `v` line every 10th pass while switched on (`:784`).

Wire times (calc, 10 bits a byte): SET_RAW_RC 14 B, 1.22 ms at 115200; the arming command 7 B, 0.61 ms; replies about
32 B every pass (2.8 ms), about 61 B with STATUS_EX and about 104 B with ANALOG and RC as well (9.0 ms; STATUS_EX taken
as 28 B, est); UART2 telemetry 61 B, 1.32 ms; a ToF frame 64 B, 1.39 ms (160 B, 3.47 ms in 8x8); a command 48 B,
1.04 ms. A pass sends at most one ToF frame: with the telemetry, 125 B, inside the UART's 128 B FIFO.

## 3 `Companion::step`

Stages in program order (`companion.cpp`): the battery reading (`:188`); the height from the range, with the frozen
reading rule, the Kalman filter on a sample moved to now and the 150 ms ride-through (`:198` to `254`); the re-seat
probe (`:258` to `299`); the command and its camera frame (`:316` to `338`); the interlock (`:341`, rules at `:149`);
the ground branch (`:353` to `389`); the air branch (`:390` to `469`); upsets (`:505` to `531`); the battery (`:533` to
`552`); out of control is HANDBACK (`:555`); the modes (`:565` to `660`); the shield (`:662` to `679`); the ground disarm
(`:705`), rest on the floor (`:725`), reasons (`:728`) and the outputs (`:768` to `789`).

| From | To | Guard | Code |
|---|---|---|---|
| reset | HANDBACK | boot latch | `companion.cpp:60` |
| IDLE, GROUNDED, HANDBACK | TAKEOFF | the pilot's ARM edge: Betaflight disarmed in a fresh STATUS on the previous pass and armed on this one, MSP OVERRIDE on, answering; and the interlock passes, a fresh armed ALT_HOLD command with no FAILSAFE, no gesture and a fresh frame, level within 15 deg, on the floor, nothing counted inside 1.2 m ahead, the MaixCAM in control (onboard build), not the pass of a source switch | `:182`, `:364` to `389` |
| IDLE, GROUNDED, HANDBACK | IDLE, disarm | that edge refused on the floor: the props stop and the pilot cycles ARM | `:380` to `387` |
| IDLE, GROUNDED | HANDBACK | Betaflight neither known disarmed nor in the companion's hands | `:360` |
| TAKEOFF | FOLLOW | a trusted height of 0.10 m once the ramp runs (after 1 s at idle, longer while Wi-Fi is up) | `:468`, `:635` |
| TAKEOFF | BLIND_LAND | link lost or ARM released; lifted before the ramp could lift it (under 0.15); no height after 3 s of ramp | `:402`, `:461`, `:644`, `:653` |
| TAKEOFF, ground armed | GROUNDED, disarm | tilted over 25 deg for 2 passes | `:509` |
| FOLLOW | HOLD | FAILSAFE or a camera frame over 150 ms old or unchanged for 150 ms (landing timer 10 s, 3 s without flow); a HOLD gesture (no timer); link lost at 0.15 m or higher (2 s) | `:335`, `:444`, `:457`, `link_policy.cpp:38` to `47` |
| FOLLOW, HOLD | DESCEND | ARM released; committed: a LAND gesture, link lost 2 s, the failsafe timer, a cell under 3.15 V for 2 s, a battery reading stale or implausible for 10 s, 2450 mAh, a non-zero profile, a guard strike (1.5 g from 1 g or 400 deg/s), a counted return inside 1.2 m with no rear to back into | `:435`, `:439`, `:541` to `546`, `:525`, `:674` |
| FOLLOW, HOLD, DESCEND | BLIND_LAND | no height (a reading repeated 15 times, a re-seat the range does not follow, tilt over 30 deg, gone over 150 ms): sink 1.5 s under the lower hover estimate from 0.10 m up, then ramp; also a link-loss HOLD that loses its height while Betaflight answers (FW-01) | `:201`, `:294`, `:347`, `:431`, `:584` to `609` |
| DESCEND | GROUNDED, BLIND_LAND | under 0.05 m for 0.3 s; ground contact (setpoint 0.05 m or less, under 0.20 m, within 3 cm for 1 s) | `:624`, `:627` |
| FOLLOW, HOLD, DESCEND, BLIND_LAND | GROUNDED (cut) | inverted, or over 60 deg for 0.3 s; the disarm waits for the floor | `:518` |
| thrust modes | HANDBACK | Betaflight disarmed, override off, or silent | `:555` |

Numbers (from `companion.h` unless marked): take-off idle 1.0 s (est, `:100`); ramp 0.5 per s to the measured hover
seed + 0.15, at most 0.85; take-off refused under 3.60 V read disarmed within 2 s (`:106`); floor 0.30 m for the ground
disarm (`:110`); frozen range after 15 identical readings (`:147`); ride-through 0.15 s (`:148`); a sample 16.5 ms older
than its age (`:149`, est); re-seat probe 0.08 m down, confirmed by 0.05 m within 1.0 s (`:151` to `153`), never above
the re-seat height (`:332`); frame age 150 ms (`:162`, `pursuit_link.h:242`); HOLD lean 5 deg per m and 10 deg per m/s up
to 8 deg, FOLLOW sideways integral 2 deg per m (`:168`, `:169`); battery cap 3.30 V latched to the ground, landing
3.15 V (`:181`, `:182`); fault landing 10 s, 2450 mAh (`:189`, `:190`); tip-over 25 deg on the floor, 60 deg for 0.3 s in
the air (`:195` to `197`); guard strike 1.5 g, 400 deg/s (`:199`, `:200`, est); ceiling 1.0 m above the take-off floor
(`:84`); the in-air minimum 0.15 holds with the take-off feed-forward (`companion.cpp:113`).

The pre-arm interlock (`companion.cpp:149`), in order: Betaflight answering, the override bit known, PID, rate and
battery profile 0, the accelerometer scale learned, the front ToF streaming (onboard build), a fitted rear not blind, the
front's guaranteed range at least max(1.5 m, the stop from 1.5 m/s = 1.44 m, calc), a streaming rear's at least the stop
from 0.5 m/s (0.59 m, calc), range and flow frames arriving, a disarmed cell of 3.60 V or more under 2 s old, a measured
hover seed. Any failure holds Betaflight's arming disabled. The front's guaranteed range is the shortest over its zones:
in 4x4 at 30 Hz 1.8 m (a corner) in the dark, which passes, and 0.85 m at 5 klux, which holds arming
(`companion.cpp:158` to `162`; host test `test_the_4x4_front_releases_arming_in_the_dark_and_holds_it_in_bright_light`).

## 4 The shield and the range sensors

The shield (`shield.h`, `shield.cpp`) acts on every tilt command in every thrust mode, the HOLD lean included:
v_max(d) = a(-T + sqrt(T^2 + 2(d - C)/a)) with T 0.35 s, a 2.0 m/s^2, C 0.35 m (est, `shield.h:38` to `40`): 1.56 m/s
at 1.5 m, 1.96 m/s at 2 m, 2.63 m/s at 3 m (calc). No forward command inside 1.5 m, winning over braking a backward
drift (`shield.cpp:131`); inside 1.2 m it backs away at 0.5 m/s only with a rear streaming clear of the 0.59 m stop,
otherwise hold and land (`:100` to `102`). A blind sector allows 0.3 m/s toward it; with no rear sensor fitted the
rear allows 0, so a nose-up only brakes (`shield.cpp:20`); sideways 0.3 m/s both ways (`shield.h:43` to `45`). The
governor per direction is lean_max = atan(0.35 v_lim / g) + 10 (v_lim - v) deg (`shield.cpp:14`); with flow invalid
the speed is a drag-model bound (trim error 2 deg, drag 0.35 to 1.5 per s, est, `shield.h:50` to `52`) and the shield
only removes tilt, never brakes on it (`shield.cpp:115`).

The range sensors (`tof.h`, `tof.cpp`). The front VL53L5CX runs 4x4 in continuous mode at 30 Hz: 16 zones of 11.25 deg,
one sector for the shield (the nearest counted zone and the shortest guaranteed range over the zones), the optional
rear VL53L1X's one zone the other. Driver zone i goes to wire zone r * 4 + c, row 0 the top of the view and column 0 the
aircraft's left, the driver's column flipped for the lens (`tof.cpp:44`; driver zone 0 lands on wire zone 3). A valid
status (5, 6, 9, 10) counts at its distance; a no-return (no target, or status 255) and an untrusted status count at
the guaranteed range for a 17 % grey target at the ambient the zone reports, never as open space (`tof.cpp:11`,
`:158`). Guaranteed range, 4x4 continuous at 30 Hz, ST's minimums (spec; DS13754 Rev 13 Table 19 as cited in
DECISIONS section 4 item 2, the same table being Table 17 in Rev 2 and Rev 5, where the values were read): 1900 mm for
inner zones and 1800 mm for the four corner zones in the dark, 900 and 850 mm at 5 klux (`tof.h:105` to `106`).
"Corner" is the four corners only (Rev 5 Figure 17), so the eight edge zones count as inner; the 8x8 rule had treated
the whole outer ring as corner. The 8x8 values (900 and 600 mm dark, 600 and 400 mm at 5 klux, Table 18 in Rev 5) left
the code with the 8x8 mode. The ambient anchors 2 and 40 kcps/SPAD are placeholders (est, `tof.h:109`) until FRONTIER
step 9, now to be set in 4x4 at 30 Hz.

Floor returns are found from height and attitude over the whole zone, not along its centre ray: a valid return at or
beyond the nearest floor point among the zone's four corner rays, less 15 % and 0.10 m, is the floor; a no-return or
untrusted zone is put on the floor only when all four corner rays meet the floor inside its guaranteed range
(`tof.cpp:70`, `:148`, `:150`; finding 9). The bench mask hides a guard or foot, one word per wire zone; a mask saved
by an 8x8 build (128 B) is dropped at boot with a line on USB and must be captured again (`main_companion.cpp:438`).
The front is blind when its newest frame is over 80 ms old: at 30 Hz the newest is at most about 38 ms old, one missed
frame is tolerated (67 to 72 ms) and a second makes it blind 80 to 100 ms after the last frame; the rear keeps 100 ms,
1.5 of its 66 ms periods (`tof.h:97` to `98`, `tof.cpp:110`, `:186`). The 15 Hz design had 100 ms for both, 1.5 frame
periods, so one missed front frame made it blind. The rear's no-return counts at 800 mm (est, `tof.h:114`). The frame
pacer refills at 30 frames a second with a burst of two, so every front frame reaches the MaixCAM (`tof.h:194`).

## 5 Host tests

| Suite | Tests | Exercises |
|---|---|---|
| `test_companion` | 136 (84 before) | the state machine, the take-off rule, the interlock (with the 4x4 front's own output in the dark and at 5 klux), V-01, FW-01, frame age, gestures, the ground disarm, upsets, battery, leans, the shield on the companion, FcLink (STATUS_EX, ANALOG, RC, the arming command), `companion_io.h`, the CLI file |
| `test_vision_link` | 34 (27 committed) | framing with the onboard lengths, the arbiter, the rig with onboard commands on the UART, the switch-pass rule, the telemetry builder |
| `test_status_light` | 26 (24) | the light, the blind-sensor alert, the companion driving it |
| `test_altitude` | 23 | AltitudeHold (shared with the PCB firmware) |
| `test_interop` | 27 (9 committed) | the laptop and MaixCAM packets made by `vision/pursuit/protocol.py` through the companion's path, and the companion's own telemetry and ToF builders against Python's bytes (the 16-zone frame) |
| `test_shield` | 11 (new) | v_max, keep-out, backing, blind and absent sectors, the side cap, the bound |
| `test_tof` | 21 (15 before the 4x4 change) | the 4x4 guarantee table and its four corner zones, the 4 x 4 zone order, the floor over a whole zone (level, the row under the horizon, a 12 deg lean, the tolerance), the no-return rule, the 30 Hz timing (80 ms front, 100 ms rear, the cadence with jitter, one and two missed frames), rear, the 16-zone frame, mask, the 30 Hz pacer, the hand-over floor |
| 8 PCB airframe suites | 110 | flight, attitude, blackbox, altitude fusion, loop stats, BMP390, battery, IMU part |
| all | 388 in 15 suites | 278 in the seven companion suites (167 in five before) |

`pio test -e native` ran 388 of 388 passing; `-e native_reva` 385 of 385 (test_flight's three rev-D tests are not in
that build). Each new rule was removed in turn in a scratch copy of `firmware/`: 62 of 62 removals failed at least one
test. Three rules are held by more than one line (gestures from the camera only, two guards; no ground disarm in
HANDBACK, three guards): those were removed together. For the 4x4 change, 15 edits to `tof.h` and `tof.cpp` (the whole
outer ring as corner, each table value, the floor along the centre ray, the floor without its tolerance, the no-return
floor rule on the nearest point, a no-return as open space, the front timeout at 100 or 50 ms, the rear on the front's
timeout, 15 Hz, the pacer at 15 Hz, the mapping without the lens flip or 8 wide) each failed at least one `test_tof`
test in a scratch copy. `pio run` builds `xiao`, `xiao_reva`, `companion` and `companion_laptop`; `native` and
`native_reva` have no `main()` (they exist for `pio test`), so `pio run` compiles every source there and stops at the
link, as before the change. The vision suite (`python3 -m pytest vision/tests -q`) passes 589 of 589.

## 6 Findings

1. Acted on 22 Nov (DECISIONS section 4 item 2): the 8x8 front sensor could not pass the interlock on the datasheet's
   figures. The interlock needs a guaranteed range of 1.5 m ahead; at 8x8 and 15 Hz ST guarantees 0.9 m (inner) and
   0.6 m (corner) on a 17 % grey target in the dark (spec), so the companion would always have held Betaflight's arming
   disabled (TOF_RANGE_SHORT). The front now runs 4x4 at 30 Hz: 1.8 m at the corners in the dark passes, 0.85 m at
   5 klux holds arming, so a daylit room keeps the aircraft on the floor. The table must still be replaced by ranges
   measured on the darkest clothes to be worn, in 4x4 at 30 Hz (FRONTIER step 9), before any take-off.
2. A tumble cut in the air used to turn into HANDBACK once the companion judged itself off the floor, which would give
   Betaflight the pilot's loose throttle stick on the floor. A cut now streams throttle low until the ARM cycle.
3. On the pass the take-off hands over, the range sensors were classified with the previous pass's (blind) height, so
   the floor in the lower rows counted as an obstacle under 0.4 m and the shield's hold-and-land would fire at lift-off.
   The landed height now stands in for the floor (`tof.h:139`).
4. A height reading while the ramp was under 0.15 (a hand lifting it) used to hand over to FOLLOW; it now aborts. The
   take-off feed-forward could carry the hold under its 0.15 in-air minimum; the minimum now holds.
5. During an unconfirmed re-seat the hold's target now never rises above the re-seat height. With that rule a throttle
   cap at the flown average could never bind and could only stop a sink being arrested, so it was dropped.
6. An ARM edge on the pass a new source takes over is refused (on the floor the companion disarms, and the pilot arms
   again) rather than silently ignored with the props at idle.
7. `fc_disarmed_seen` no longer decides anything: the ARM edge needs a fresh disarmed STATUS on the pass before.
8. Not checkable on the host: `main_companion.cpp` and `tof_hw.cpp` (the drivers, the strapping-pin detection, the bus
   recovery, the access point timing, the sensor's real 4x4 frame rate and read jitter against the 80 ms timeout) and
   Betaflight's handling of MSP_SET_ARMING_DISABLED on the board. These are the bench gates of FRONTIER steps 9 and 10;
   for the front, step 9's rate check of 15 +/- 0.5 Hz now expects 30 Hz (FRONTIER itself is not edited here).
9. The floor rule had to change with the zone size. A 4x4 zone is 11.25 deg tall: level, 0.5 m up on the flow lens,
   the bottom row sees the floor from 1.39 m to 2.72 m, but its centre ray meets it at 1.83 m, so the 8x8 rule (the
   centre ray, less 15 % and 0.10 m) counted a 1.40 m floor return inside the 1.5 m keep-out and took every forward
   command away; leaning 12 deg nose down to follow, the row under the horizon did the same (1.36 m against a 1.39 m
   limit). The rule now starts from the nearest floor point the zone can see. What it gives up: in a zone that also
   looks at or above the horizon, a return past that point is put on the floor, so at 0.5 m an object lower than the
   sensor more than about 2.2 m away is counted only once it is nearer, or by the zones above if it is taller, as a
   person is (host tests `test_the_floor_in_a_tall_zone_is_masked_from_its_nearest_point`,
   `test_only_what_lies_past_the_floor_point_is_masked`, `test_the_floor_under_a_nose_down_lean_is_masked`).
10. The ToF frame now carries the 16 zones the sensor measures (58 B) at 30 Hz instead of 64 words (154 B) at 15 Hz:
    every front frame reaches the MaixCAM and the line load falls from 14.95 % to 13.9 % (calc). Protocol version 3 is
    unchanged; the payload length tells the frames apart, so a MaixCAM built from the older `protocol.py` drops the new
    frame as an unknown length (no ToF range to the person) instead of misreading it: both ends are built from the same
    file. The MaixCAM's range to the person (`vision/pursuit/rangefuse.py`) takes its grid from the protocol and now works
    on zones about 11 to 12 deg wide: a person 3 m away covers no zone centre and is read from the zones they half fill.
