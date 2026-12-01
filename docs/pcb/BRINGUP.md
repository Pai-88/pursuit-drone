# PURSUIT-1 bring-up

> Archived PCB airframe, not the current aircraft. Files: [archive/pcb_airframe](../../archive/pcb_airframe).

`VERIFICATION.md` is what was checked **before** the gerbers went out. This is
what gets checked **after** the boards come back, on the physical article, in
an order chosen so that no step can destroy the one after it.

Nothing in this project may be described as working until the sign-off table
at the bottom is filled in from real hardware. A passing test suite is not a
flying aircraft: the host and vision test suites (counts: `make counts`) say the logic is right,
and say nothing at all about whether M3 is soldered to the correct pad.

**Status: not started. The aircraft has never flown. PID gains are scaled
from typical brushed-whoop values and have never touched this airframe.**

---

## Rules for the whole procedure

1. **Props off** until step 9 says otherwise. Every check up to that point is
   designed to be safe with bare shafts, and a bare shaft is survivable.
2. **One change at a time.** If two things change between a working and a
   broken state, nothing has been learned.
3. **A step that fails is a STOP, not a warning.** Each one below says what
   failing means. None of them mean "probably fine".
4. Keep a hand on the battery lead for anything involving motors. The fastest
   disarm is physical.

## Needed before starting

- Multimeter with continuity/diode mode
- USB-C **data** cable: a charge-only cable is the most common reason a XIAO
  never enumerates, and it fails without an error
- **Flight pack: GNB 660 mAh 1S 90C LiHV with an XT30 lead** (HobbyRC, about GBP 5
  each, buy two). Rev D is designed around a pack-plus-wiring resistance of 0.10 ohm
  or less (`docs/pcb/REVD_POWER.md` §9). The generic JST-PH pouch cell used on rev A
  measured 0.30 to 0.40 ohm and cannot fly this aircraft, boost or no boost. §8a has
  the test that proves the new pack. HobbyRC had a single 660 in stock on 2026-09-30,
  so the spare is the **GNB 530 mAh 1S 90C LiHV, XT30** from the same range (GBP 4.40,
  59 x 17 x 6 mm, about 13 g). It is thinner than the cradle, so pad it with a strip
  of foam, and it has to pass the same §8a test before it flies.
- **A way to charge it.** Rev D has no on-board charging (J4 is gone). The 6-port
  JST-PH USB charger already on the bench works through an **XT30 male to JST-PH 2.0
  adapter** (Flying Tech, GBP 2.75). Meter the adapter's polarity before the first
  charge and charge at 0.6 A or less. A charger that stops at 4.20 V is fine for a
  LiHV cell, it just leaves a little capacity unused.
- **J1 itself**: an **XT30 male pigtail** (HobbyRC, 16AWG, 200 mm, GBP 1.68). The
  footprint is drawn for a board-mounted Amass XT30UPB-M (3DXR, GBP 0.68), but the
  GNB pack's lead looks far too short to reach one: about 20 mm in the shop photo
  against the 70 mm needed. So plan on the pigtail, and confirm on the real pack: see
  "J1: measure before soldering" under the table in §0.
- Somewhere to clamp the board other than a hand

## Before the PCBA is approved: confirm, do not correct

**Q1 to Q4 SOT-23 rotation is already corrected in the CPL** (+180° in
`gen_jlcpcb.py`'s `JLC_ROTATION`, applied 2026-09-21, gated twice in
`preflight.py`, confirmed on JLCPCB's own preview). The shipped CPL carries
315/225/45/135 for Q1 to Q4. At the Confirm-Parts-Placement render the job is
to confirm the drain (single pin) faces outboard on every FET using
`gerbers/ORIENTATION_CHECK.csv`: **not to apply another rotation.** A second
180 puts drain and source back-to-front: the body diode conducts, the gate
does nothing, and no motor ever turns.

Rev D adds three more polarised machine-placed parts to that sheet: Q5
(P-FET, pin-1 corner), U3 (boost, pin 1 = SW toward L1), D5 (Schottky, band
toward +5V). Their JLC rotations were derived 2026-09-30 from JLCPCB's own
footprints (EasyEDA API) and confirmed on JLCPCB's placement preview the same
day: the CPL carries Q5 = 270, U3 = 90, D5 = 0, and the preview showed Q5's
pin-1 dot top-left, U3's bottom-right, D5's cathode bar on the +5V pad. At the
render, confirm that same picture. Do not apply another rotation to them either.
---

## 0. Solder in this order, and test after every group

Added after rev A. On that board everything was soldered first and debugged
afterwards, so when the IMU came back dead there were fifty candidate joints.
Each group below is small enough that a failure has one plausible cause, and
each has a test that runs before the next group goes on.

**Do not proceed to the next group until the current one passes.** A joint that
has to be reworked later is the joint most likely to lift a pad: that is how rev A
finally died, twice.

| # | solder | joints | then test |
| --- | --- | --- | --- |
| 1 | 2× 1×7 **female** sockets | 14 | Continuity from each socket to its net at TP1/TP2/TP3 or the nearest part. **Check for bridges between adjacent pins: this is exactly what went wrong on rev A.** No module fitted yet. |
| 2 | *(none: plug the module in)* | 0 | USB enumerates. `bench 'b'` I²C line test. `bench 's'` finds the IMU at 0x68 and reads `who_am_i = 0x47`. |
| 3 | J1 battery connector (rev D: XT30, **belly**, rear tab) | 2 | **Meter first, battery second.** Pad 2 is `+` (the belly silk `J1+` marks it). Big joints: 400 °C, broad tip, fresh solder, 3 s dwell, the pads are 3 mm on 1 mm spokes. Then pack on: TP1 reads pack volts, **TP2 reads 3.3 V only after the next line**, TP3 is ground. |
| 3a | *(nothing: meter)* | 0 | **REV D gate, socket empty:** with the pack on and NO module fitted, meter the `+5V` net at U1 pad 8 (right column, front pin). It must read **4.6 V ±0.2** (the boost is set below USB on purpose, so that with a USB cable and the pack both connected the computer powers the module and the boost idles). Anything else means the boost divider is wrong and fitting the module would destroy it. Only then plug the module in. |
| 4 | C1 bulk cap (belly, **polarised**) | 2 | `+ C1` on the belly silk marks pad 1. Check for a VBAT-to-GND short at TP1/TP3 **before** reconnecting the pack. |
| 5 | ToF header + carrier (rev D: **4-pin**, carrier positions 2 to 5) | 8 | I²C scan finds 0x29. `bench 's'` reports a plausible height. Carrier must extend rearward (+y). |
| 6 | Motor wires, 4 × 2 | 8 | **Props OFF.** `bench '1'` to `'4'`: each motor spins on its own. A motor that does not spin is one of two joints, not fifty. |
| 7 | *(rev D: J4 no longer exists)* | 0 | The module is fed through its 5V socket pin by the on-board boost. Unplug USB, run on battery alone: this has never worked on rev A/C and is the first thing rev D must prove. |

Running total: **32 joints** (rev D; was 44). The module's own 14 are already done on
the pre-soldered XIAO: which is why the sockets in group 1 must be **female**.

**J1: measure before soldering.** The pack sits across the belly with its centre at
y = −4.5, and its lead has to reach J1 on the rear tab, leaving from the right-hand
end (+x) so that it never crosses under the rangefinder. That takes about 70 mm of
free lead: 47 mm across the belly, the rest to turn round and come up into the plug.
No seller publishes the lead length of the GNB pack. HobbyRC's product photo shows
about 20 mm, so expect the second case below, but check it on the real one:

- **70 mm or longer:** fit the XT30UPB-M as drawn (body on the belly, soldered from
  the top).
- **Shorter:** do not fit the XT30UPB-M. Solder an XT30 male pigtail into the same two
  holes instead (they are 1.8 mm, which takes 16AWG; red to pad 2, the one marked
  `J1+`), cut so that its plug lies at the right-hand end of the cradle, and tie it
  down so the two joints carry no load. Q5 blocks a reversed pigtail, but meter it
  anyway. Electrically it is the same path: 120 mm of 16AWG is under 2 milliohm. With
  no plug hanging under the tab the legs can be shorter: rebuild the printed parts
  with `--set conn_mated_drop=0`.

Decide this before the iron touches J1. Taking a two-pin connector back out of a
four-layer board is exactly the rework that lifts pads. Either way the pack's own
lead is never cut or soldered.

**Before any of it:** solder a spare bare rev A board. They are worthless now.
Fit sockets, fit a header, tack wires to the motor pads, then cut them off and
do it again. Twenty minutes on a board that cannot be damaged is worth more than
being careful on the one that matters.

## 1. Bare board, no components energised

Before the XIAO goes anywhere near the headers.

- [ ] **Visual**: no solder bridges on U2 (0.5 mm pitch LGA-14), no tombstoned
      passives, no missing flyback diodes.
- [ ] **VBAT to GND**: not a short. Any reading under ~1 kΩ means stop.
- [ ] **3V3 to GND**: not a short.
- [ ] **JST-PH polarity.** JST-PH polarity is *not* standardised across
      suppliers, which is why the silkscreen carries a warning. Meter the
      battery lead against the pads. **Do not trust the wire colours.**
      Backwards means the pack vents.
- [ ] **Diode orientation** on D1 to D4: banded end (cathode) inboard, toward
      board centre along the arm.

**STOP if**: any short, or the JST polarity does not match the silk.

## 2. XIAO alone, no board

Proves the module and the toolchain before either can be blamed on the PCB.

```bash
cp firmware/include/secrets.h.example firmware/include/secrets.h
# then edit it and set a new PURSUIT_AP_PASS: the build #errors rather
# than compile with a published default
```

- [ ] XIAO enumerates over USB-C. If not: **different cable first**, then
      double-tap reset to force the bootloader.
- [ ] `pio run -e xiao` builds. That image carries the **rev D** battery limits.
      For the old rev A/C board use `-e xiao_reva` instead: rev D limits on the
      old board let the pack sag through its 3.5 V brownout.
- [ ] `pio run -e xiao -t upload` flashes, and the boot banner says
      `firmware built for board rev D`.
- [ ] Serial at 115200 shows the banner and then:

      =============== BRING-UP mode: NO IMU ===========

      This is **correct** on a bare XIAO. The IMU and rangefinder are on the
      PCB, so both *should* be absent here. The aircraft holds in BOOT and
      the motors cannot be enabled by any path, including a valid armed
      command over the link.

- [ ] `h` prints the bench help.
- [ ] `s` prints the sensor report. **The loop timing in it is meaningless on
      a bare XIAO**: measured 2026-08-11 at mean 7563 µs against a 1000 µs
      budget, 100 % overruns, every sample clustered in 7275 to 8088 µs. That
      tight a cluster is a fixed-cost blocking call, not variable work: it is
      I²C transactions timing out against a bus with nothing on it. Re-measure
      at step 3 with the real board and only believe it then.
- [ ] SoftAP `PURSUIT-1` appears; laptop can join; `192.168.4.1` responds.
- [ ] Camera stream at `http://192.168.4.1:81/` shows a picture. Verify a
      frame actually decodes, not just that boot printed `camera ok`: that
      line only means `camera_begin()` returned. Expect
      `multipart/x-mixed-replace` and **800x600**. If frames come back
      160x120, PSRAM is missing: camera.cpp falls back to QQVGA, at which a
      face is ~6px at 3m and the aircraft cannot re-acquire a target it has
      lost.
- [ ] Blackbox reports its PSRAM allocation at boot (needs the Sense module).
      Expect roughly `blackbox ok: 191380 records (~382s at 500Hz)`. If it
      says **`ABSENT (no PSRAM)`** the build has lost
      `board_build.arduino.memory_type = qio_opi` / `-DBOARD_HAS_PSRAM`, and
      the tuning phase will arrive with no way to tune.

**STOP if**: it does not enumerate with a known-good data cable. Everything
downstream needs this.

## 3. Board powered from USB, XIAO fitted, no battery

- [ ] 3V3 rail measures 3.25 to 3.35 V at a bypass cap.
- [ ] Serial reports `IMU ok (ICM-42688-P)`, WHO_AM_I must read **0x47**.
- [ ] Serial reports `rangefinder ok (VL53L1X)`.
- [ ] If a BMP390 is fitted: `barometer ok (BMP390 @0x77)`, or `@0x76` if
      SDO is pulled low.
- [ ] Press `s`. Sensor report shows:
      - gravity magnitude **0.85 to 1.15 g** (printed as "plausible")
      - gyro bias printed and marked *calibrated*
      - loop timing histogram centred near 1000 µs

**STOP if**: gravity is implausible, that is accel scaling or mounting, and
every attitude estimate downstream is built on it.

**Note**: gyro calibration *refuses* if peak rate exceeds 5 °/s. Hold the
board still. Calibrating while moving bakes that motion in as "level".

## 4. Orientation: the signs

The IMU's own axes versus the FLU body frame cannot be settled from a desk.
This is the ground truth, and it must pass before anything spins.

Press `o`, then tilt slowly and read the numbers:

| Physical motion | Required reading |
|---|---|
| **right edge down** | roll **positive** |
| **NOSE down** | pitch **positive** |

Yes, nose *down* is positive: the protocol and the filter both use
nose-down-positive. See `src/frame.h`.

- [ ] Roll sign correct
- [ ] Pitch sign correct

**If either is wrong**: fix `IMU_ORIENT_*` in `include/config.h`, never the
filter. A wrong sign here means every correction in flight is backwards, and
the aircraft "corrects" a 30° bank by rolling to 60°.

## 5. Motors, props off, USB power

Bench test duty starts at 12% and is capped at 35%. Each run is 2.5 s: a
motor left spinning while nobody is watching is how a bare shaft finds a finger.

Press `1`, `2`, `3`, `4` in turn. For each:

- [ ] The motor that spins is the one named
- [ ] It turns the direction the belly silkscreen says

| | Position | Required rotation (seen from above) |
|---|---|---|
| M1 | front-left | CW |
| M2 | front-right | CCW |
| M3 | rear-left | CCW |
| M4 | rear-right | CW |

To reverse a brushed motor, **swap its two wires**. Never change the mix.

**STOP if**: the wrong motor spins (a pad is miswired) or none spins (check
the Q1 to Q4 rotation question above first, that is the likeliest cause).

## 6. Battery, first plug-in

**reversal gate: this is how rev A died. Do not skip any line.**

A reversed pack puts ~20 A through the Q1 to Q4 body diodes and the SS34s in
series (design.py: FET sources on GND, Schottky cathodes on VBAT). The XIAO
dies in milliseconds through J4. A fuse opens seconds later: it protects the
pack and the wire, not the silicon. The only thing that protects the silicon
is never letting a reversed pack reach J1. So:

- [ ] Build the J5 pigtail first, before any pack exists on the bench. Meter it
      end-to-end. Heat-shrink: **red on +, black on −**. This is the only lead
      that ever plugs into this board.
- [ ] Every new pack, on arrival, before its first plug: meter the pack
      connector. JST-PH polarity is not standardised between vendors: the
      2026-08-20 board was killed by a vendor-mis-pinned pack, not by a slip.
      Write the result on the pack with a marker: `✓ + LEFT` (or whatever
      the metered truth is). A pack with no mark does not get plugged in.
- [ ] Pigtail + marked pack: meter the pair mated, TP1 to TP3, **before** the
      board end goes on. Positive on TP1. If the meter does not read a positive
      voltage, stop.
- [ ] Sign it: `polarity verified ______ (date) ______ (initials)`, here, in
      this file, before the pack meets J1.

A fuse in the pigtail is optional and not a reversal defence. If one is fitted,
it must measure ≤10 mΩ loop resistance (the 9.82 A sag margin is only 0.11 V:
a cheap holder eats all of it) and `sim/worst_case.cir` must be re-run with
the measured resistance before any flight.

- [ ] Pack voltage on the divider matches a meter within ~0.05 V. The
      firmware reads it through `analogReadMilliVolts` (eFuse-calibrated)
      because the S3's raw ADC is 5 to 10 % nonlinear, against a sag window only
      0.45 V wide.
- [ ] `s` reports battery within 0.05 V of the meter.
- [ ] Repeat step 5 on battery power. Watch the rail: the XIAO's buck drops
      out around **3.5 V in**, and SPICE puts a real pack at ~3.6 V during a
      four-motor burst.

**STOP if**: the board browns out or resets during a motor run. That is the
power path, and no amount of PID tuning survives a flight controller that
reboots in the air.

## 7. Barometer, if fitted

Mechanical, not electrical, and it decides whether altitude hold works at all
above 3.5 m.

- [ ] **Open-cell foam over the port. Not tape.** Tape seals it, and a sealed
      barometer measures a fixed trapped volume: it stops working entirely.
      Foam passes pressure and blocks wind and light.
- [ ] Foam is **dark**. Light on the MEMS die shifts the reading outright.
- [ ] Press `s` with props **still**: note the metres of spread over 1 s.
- [ ] Press `s` with props **spinning** (still no props fitted, motors bare):
      spread must not grow materially.

**If the spread grows**: prop wash is reaching the port. The fix is more
foam. It is not a gain change and not a filter setting.

Ceiling is `ALT_CEILING_TOF_M` 2.5 m without a barometer, `ALT_CEILING_BARO_M`
9.5 m with one. The firmware clamps the commanded height to whichever applies,
so the laptop cannot fly the aircraft out of its own sensing.

## 8. Link

- [ ] Laptop joins `PURSUIT-1`, `python vision/run.py --target <name> --link`
- [ ] HUD link panel shows **UP**, telemetry arriving, `tx`/`rx` climbing
- [ ] `bad` and `err` stay at zero
- [ ] RTT is sane (~20 ms). This is not a diagnostic: the controller's lead
      compensation is derived from it, and the stability boundary without
      attitude compensation is ~17 ms.
- [ ] Attitude in the HUD's horizon matches the board when it is tilted
- [ ] Kill the Wi-Fi: aircraft levels off and enters FAILSAFE at 400 ms, then
      LANDING at 3 s. It must **never** hold the last command.
- [ ] **Loop stall check, video on.** With the camera stream open in the vision
      stack for a minute and a serial monitor open, press `p`. No section's
      WORST may exceed 10 ms. The old board once showed a 101 ms stall while
      streaming; the likely cause (USB serial writes waiting 100 ms for the
      host) is fixed in firmware, and this is the test that proves it. This
      one can be run on the OLD board today, flashed with `-e xiao_reva`.

## 8a. Hover throttle, on a scale, before any hover

`hover_` has been wrong three times (0.62, 0.79, 0.30) and the current
0.69 is physics, not measurement. The bench rig in `~/Documents/pursuit_printed/`
exists for this. Stand the rig on the kitchen scale, **do not tare it**: read
W with motors off, run the four-motor ramp, read W−T at each duty step, and
log **pack volts with a meter at TP1** alongside, not the ADC.

- [ ] Thrust vs duty curve recorded (grams against duty against pack volts)
- [ ] Duty that makes AUW noted; `hover_` set to it. Weigh the aircraft ready to fly:
      rev D with the printed parts and the GNB pack models at about 74 g, not 66 g
- [ ] Pack volts at that duty stayed above 3.5 V (else: pack, not tuning)
- [ ] **Pack gate.** TP1 with the motors off, minus TP1 with all four at 29 % duty,
      is **0.32 V or less**. That is 0.10 ohm from the cell to the board, the rev D
      budget. 0.32 to 0.58 V is 0.10 to 0.20 ohm: the brain survives, the thrust
      margin does not, so look for a bad joint or a tired pack before going on.
      The rev A pouch cell lost 1.04 V in this same test
- [ ] `+5V` at U1.8 held 4.6 V through the whole ramp with USB unplugged (the point of rev D)

**STOP if**: the pack falls below the rev D boost floor (2.0 V) at hover duty. The
brain survives that; the motors do not make lift. See `docs/pcb/REVD_POWER.md` §9.

## 9. Props on: first spin, aircraft restrained

Only now. Everything above must have passed.

- [ ] Aircraft tied down so it cannot leave the bench
- [ ] Correct props on the correct motors (CW props on CW motors)
- [ ] Arm and hold idle. ARMED must **hold idle throttle**, not spin to the
      commanded value: a spring-centred stick must not produce 50 % on arm.
- [ ] Raise throttle gently. Nothing oscillates, nothing screams.

## 10. Tuning, restrained, one axis at a time

- [ ] Roll axis: step the setpoint, pull the blackbox, look at gyro vs
      setpoint. Lag = P too low. Overshoot then ringing = P too high or D too
      low. Fast fuzzy oscillation = D too high, amplifying gyro noise.
- [ ] Pitch axis
- [ ] Yaw axis (kd = 0 by design; nothing is fast enough to damp)

```bash
curl -o flight.pbb http://192.168.4.1:82/
python3 tools/decode_blackbox.py flight.pbb --plot flight.png
```

Check `loop_us` sits near 1000 and that **no motor is pinned at 0 or 255**.
A saturated mixer means the limits are being measured, not the gains, and
nothing above it is being tuned.

## 11. First hover

Outdoors is not the place to find out. Large room, nobody within the fall
radius, VLOS, and a finger on the disarm.

- [ ] Hover at ~1 m under the rangefinder alone
- [ ] Altitude hold engages without a step (the learned hover baseline exists
      precisely so it does not sink on engage)
- [ ] Land, pull the blackbox, check the `alt source` breakdown: it should
      read 100 % `tof` at this height
- [ ] Only then climb through 3 to 3.5 m and confirm the `tof → blend → baro`
      handover leaves **no step** in the altitude trace. A step there means
      the datum offset was learned while the port was disturbed.

---

## Sign-off

No entry may be filled in from a simulation, a test suite, or an expectation.

| # | Check | Date | Result | Notes |
|---|---|---|---|---|
| 1 | Bare board, no shorts, JST polarity | | | |
| 2 | XIAO enumerates, flashes, bring-up mode | | | |
| 3 | Rails, IMU 0x47, ToF, baro present | | | |
| 4 | Orientation signs (roll +, pitch +) | | | |
| 5 | Motor identity and rotation ×4 | | | |
| 6 | Battery sense, no brownout under load | | | |
| 7 | Baro foam, spread stable under wash | | | |
| 8 | Link up, failsafe on Wi-Fi loss | | | |
| 9 | First spin, props on, restrained | | | |
| 10 | Roll / pitch / yaw tuned | | | |
| 11 | First hover, handover clean | | | |
