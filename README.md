<p align="center">
  <img src="docs/media/hero/01_aircraft.jpg" width="100%" alt="PURSUIT-1 Quatrefoil r5 aircraft, CAD render">
</p>

<h1 align="center">PURSUIT-1</h1>

<p align="center">
  A 128 g indoor quadcopter designed to follow one enrolled person, with the whole follow loop on the aircraft.
</p>

<p align="center">
  <a href="https://github.com/Pai-88/pursuit-drone/actions/workflows/ci.yml"><img src="https://github.com/Pai-88/pursuit-drone/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/status-designed%20and%20simulated-lightgrey" alt="Status: designed and simulated">
  <img src="https://img.shields.io/badge/licence-MIT-blue" alt="MIT licence">
</p>

<p align="center">
  <a href="#1-system">System</a> |
  <a href="#2-airframe">Airframe</a> |
  <a href="#3-carrier-board">Carrier board</a> |
  <a href="#4-safety-computer">Safety computer</a> |
  <a href="#5-vision">Vision</a> |
  <a href="#6-aerodynamics">Aerodynamics</a> |
  <a href="#7-structure">Structure</a> |
  <a href="#8-heat">Heat</a> |
  <a href="#9-control-and-flight-simulation">Control</a> |
  <a href="#10-thrust-stand">Thrust stand</a> |
  <a href="#11-what-does-not-meet-its-requirement">Limits</a> |
  <a href="#12-build-and-check">Build</a>
</p>

> **Designed and simulated. This aircraft is not built, flown or measured.** Every number carries its tag: (spec) published
> or set, (calc) arithmetic, (sim) simulation, (est) estimate, (test) run on a desktop computer. The images are CAD, KiCad
> and solver output, not photographs. The aircraft pictures show body r5 with carrier e, before the mounts changed (section 3). An earlier airframe (rev A, August 2026) was built and brought up on the bench.

| | |
|---|---|
| Mass | 128.19 g all up (calc, body r6, carrier f) |
| Size | 161 x 139 x 24 mm (CAD) |
| Propulsion | 4 x 1003 18000KV motors, 2-inch props in lip ducts |
| Power | 2 x 1050 mAh 1S LiHV, a 20 A fuse per pack, 1320 uF bank; 6 A per motor, 24 A total (spec) |
| Hover | 36,940 rpm (calc), 12 to 16 min (sim) |
| Tests | 415 firmware and 644 vision host tests pass (test, 1 December 2026) |
| Open | Throttle margin, follow performance, drop strength, motor lead length: [section 11](#11-what-does-not-meet-its-requirement) |

---

## 1 System

<p align="center"><img src="docs/media/hero/03_inside.jpg" width="92%" alt="Inside the aircraft with the cap removed, CAD render"></p>
<p align="center"><sub>Cap off: two packs (orange), flight board and carrier (green), MaixCAM (blue). Simplified part models, CAD.</sub></p>

Authority is split so that each layer can fail without taking the one below it.

| Layer | Hardware | Owns |
|---|---|---|
| Pilot | ExpressLRS radio | Arming, disarming and the override switch. No packet can move them |
| Flight control | BetaFPV Matrix 1S, Betaflight 2026.6.2 | Attitude, mixer and ESC. Hands the sticks back to the pilot 300 ms after the safety computer stops (spec) |
| Safety computer | XIAO ESP32-S3 | Height and flow hold, range shield, keep-out, battery and link rules. It never arms |
| Vision | Sipeed MaixCAM Lite | Person detection, face lock, tracking, follow law. Sends setpoints the safety computer checks |

No laptop, Wi-Fi or video link is in the loop while the aircraft is armed. Detail:
[DEPLOY_CORE](docs/deploy/DEPLOY_CORE.md), [requirements](docs/se/REQUIREMENTS.md), [FMEA](docs/se/FMEA.md).

---

## 2 Airframe

<p align="center"><img src="docs/media/hero/02_exploded.jpg" width="92%" alt="Exploded view of the Quatrefoil r5 airframe, CAD render"></p>
<p align="center"><sub>Quatrefoil r5, exploded. Frame with four lip ducts, cap, tray, camera adapter, range sensor, retainer.</sub></p>

<p align="center"><img src="docs/media/hero/04_nose.jpg" width="80%" alt="Nose with camera and range sensor windows, CAD render"></p>

- Printed PLA, body r5: the r3 body with filleted spoke roots. The front range sensor sits on the r4 tray inside the same outer shape.
- Interference checked in CAD from 0 to 20 deg of camera tilt: no clash. Sensor fields of view: no ray blocked.
- Drawing set to ASME Y14.5-2018: [drawings](cad/concepts2/quatrefoil_r3/drawings/dwg_quatrefoil_set.pdf). Model and plates: [r5](cad/concepts2/quatrefoil_r5), [r3](cad/concepts2/quatrefoil_r3), [r4 tray](cad/concepts2/quatrefoil_r4).

---

## 3 Carrier board

<p align="center"><img src="docs/media/hero/05_carrier_board.jpg" width="92%" alt="Carrier board release e, KiCad render"></p>
<p align="center"><img src="docs/media/hero/06_carrier_both_sides.jpg" width="80%" alt="Carrier board, top and bottom, KiCad render"></p>
<p align="center"><sub>Carrier rev F, 30.0 x 46.8 mm, two layers, 0.8 mm. KiCad 10 renders, not manufactured.</sub></p>

- A fuse per pack, a 4 x 330 uF bank, an ideal diode to the vision computer, the XIAO sockets and three JST-SH plugs.
- Release e was stopped before it was ordered: BetaFPV's photos show the flight board's mounting holes turned 45 deg from the
  carrier's slots. Release f removes the fork, stands the flight board on its own body posts beside the carrier, and moves
  the 24 A pads onto a tongue 5 to 7 mm from its battery holes (calc on photos, +/-0.3 mm est).
- 21 release checks pass and every planted fault is caught, release e's own board among them. Battery copper 1.74 mOhm (calc).
- Circuits in ngspice and LTspice. With a 10 mm battery lead the vision computer pin is 46 mV over its limit (sim); a longer
  lead fails. [Circuits](sim/electrical/carrier_f/RESULTS_rev_f.md).
- Not proven: fit to a real flight board, and everything that needs power. [Release](hardware/carrier_f/RELEASE.md),
  [bring-up](hardware/carrier_f/bringup.md), [body r6](cad/concepts2/quatrefoil_r6/README.md).

---

## 4 Safety computer

<p align="center"><img src="docs/media/hero/13_flight_states.jpg" width="92%" alt="Flight states of the safety computer"></p>
<p align="center"><sub>Flight states and transitions. The later range shield and keep-out act on every state and are not drawn.</sub></p>

- PlatformIO firmware for the XIAO ESP32-S3: take-off and landing ramps, height and flow hold, link-loss policy, battery rules, and a shield that will not approach faster than it can stop.
- 415 host tests (test). Each fix has a test that fails without it; a million-state property check covers the keep-out braking rule (sim).
- One wire protocol, generated from [protocol.py](vision/pursuit/protocol.py), with byte vectors shared between C++ and Python.

[Companion source](firmware/src/companion), [host tests](firmware/test).

---

## 5 Vision

<p align="center"><img src="docs/media/hero/11_face_lock.jpg" width="92%" alt="Face match score distributions and error rates"></p>
<p align="center"><sub>Same-person and different-person face scores, with the shipped match and veto thresholds (bench, earlier set-up).</sub></p>

- The face acquires the target and re-confirms it. Body re-identification only sustains the lock between readable faces.
- A readable face under 0.15 is evidence against the target, not missing evidence: it stopped a swap between two people in similar clothing.
- The camera tilts with the aircraft, so bearing and elevation are measured after the reported attitude is removed, and the target is led by the measured delay.
- The onboard app has not yet run on a MaixCAM. [Vision](vision), [onboard app](vision/maixcam/README.md).

---

## 6 Aerodynamics

<p align="center"><img src="docs/media/hero/07_airflow_hover.jpg" width="92%" alt="Air speed section through two rotors in hover, OpenFOAM and ParaView"></p>
<p align="center"><sub>Hover at 37,060 rpm, air speed on the plane through two rotors. OpenFOAM v2606, ParaView.</sub></p>

| Result | Value |
|---|---|
| Hover, weight 1.259 N | 36,940 rpm (calc), 31.0 W rotor shaft power (sim) |
| Level at 2.6 m/s | 11.9 deg nose down (calc), drag 0.264 N (sim) |
| At 4.5 m/s | 0.375 N along the body axis (sim), about 17 to 18 deg (calc) |
| Rotor model against UIUC tests | Thrust 3 to 31 % low, power 4 to 40 % high |
| Three meshes, 1.1 to 3.4 million cells | Not in the asymptotic range, so no grid index is claimed |

[Method and limits](docs/record/notes/cfd.md), [motor operating point](sim/motor_op/RESULTS.md).

---

## 7 Structure

<p align="center"><img src="docs/media/hero/08_frame_mode.jpg" width="92%" alt="Frame mode near 548 Hz, CalculiX"></p>
<p align="center"><sub>A hub mode at 547.9 Hz, inside the rotor speed band. CalculiX, ParaView.</sub></p>

- 3 x thrust: safety factor 7.1 along the layers, 5.3 across (sim).
- 1 m drop on a hard floor: 0.23 to 0.45, so it breaks (sim, upper bound, no foam soles).
- Ten frame modes lie in the 511 to 616 Hz rotor band. Fatigue from prop unbalance is inconclusive until a tap test.

[Strength](sim/fe_quatrefoil/RESULTS_r5.md), [fatigue](sim/fe_quatrefoil/RESULTS_fatigue_r5.md), [people and contact](sim/people/RESULTS_final.md).

---

## 8 Heat

<p align="center"><img src="docs/media/hero/09_heat.jpg" width="92%" alt="Temperature section through the body in hover, OpenFOAM"></p>
<p align="center"><sub>Section through the closed body in hover, 25 C room. OpenFOAM conjugate heat transfer. The hot band is the flight board.</sub></p>

- Hover: flight board about 70 C at a 25 C room against 80 C (sim). Not fully settled, and the box size still changes it.
- The unpublished ESC loss decides it: 13.4 K per watt, so the limit is near 4 W against 3.5 W assumed.
- Landed in still air with the electronics on, the printed body passes 54 C in about 40 s (sim). Rule: packs out at once.

[Results](sim/thermal_cht/RESULTS.md).

---

## 9 Control and flight simulation

<p align="center"><img src="docs/media/hero/10_control_model.jpg" width="92%" alt="Simulink height loop model"></p>
<p align="center"><sub>Height loop. Simulink R2026a.</sub></p>

- The flight simulation runs the companion's own C++ against an estimated plant: 61 of 77 cases pass (sim).
- Monte Carlo, 300 draws: range loss 298 of 300, wall charge 87 %, following a walker 0 of 300 (sim).
- Height loop: 45.4 deg and 12.1 dB nominal, 36.6 deg and 9.2 dB in the worst corner.

[Final-code results](sim/simulink/final_code/RESULTS_final_code.md), [Monte Carlo](sim/simulink/mc/RESULTS_mc.md), [follow studies](sim/simulink/ff).

---

## 10 Thrust stand

<p align="center"><img src="docs/media/hero/12_thrust_stand.jpg" width="75%" alt="Thrust stand for one motor and duct, CAD render"></p>
<p align="center"><sub>One motor, prop and duct, hung inverted so thrust presses on the scale. CAD, not printed.</sub></p>

The first measurement. It decides throttle margin, efficiency, motor lag and ESC loss, which most of the estimates above
wait on. [Stand](cad/stand_r1), [procedure](docs/deploy/MOTOR_TEST.md).

---

## 11 What does not meet its requirement

| Requirement | Result |
|---|---|
| Follow: 90 % of the time inside 3.0 +/- 0.5 m | Median 46 % (sim). 0 of 300 draws pass |
| Follow a runner | No configuration found (sim). The front sensor's guaranteed range and the crouch rules limit it |
| Throttle at low battery | 0.80 to 0.92 of the 70 % limit at 3.40 V against a 0.80 mark (sim). Borderline, model-dependent |
| Endurance 20 min | 12 to 16 min (sim) |
| Survive a 1 m drop | Breaks (sim) |
| Contact with a rigid guard | 2.5 to 2.9 times the face limit (calc on sim) |
| Motor leads, 50 mm (spec) | One of four does not reach its socket, two are tight (calc, body r6) |
| 62 requirements | 6 met, 22 partial, 29 open, 5 predicted to fail |

<details>
<summary><b>Faults found along the way</b></summary>

- Yaw feedback was sign-inverted, a runaway on the first hover. The body frame is FLU, so clockwise yaw reads gyro Z
  negative, but the headers described the frame as "X forward, Y right, Z up", which is left-handed. Fixed in
  `firmware/src/frame.h`; the closed-loop test converges with the fix and diverges without it.
- The mixer's pitch sign was inverted against its own frame definition, and the test asserted the code rather than its
  name. Found by the software-in-the-loop simulation ([sim/sil/README.md](sim/sil/README.md)).
- Accelerometer sign convention. Level and upright, an accelerometer reads +1 g on +Z, not -1 g. With the sign
  inverted the estimate is exactly wrong rather than obviously broken. Caught by a host test.
- Commands were stamped when built, not when sent, so the round-trip calculation compared two unrelated clocks and was
  thrown away. Lead compensation stayed at its 150 ms guess against a true 20 ms. Only `vision/tools/e2e_loop.py`,
  which runs the whole chain with 10 % packet loss and 5 % corruption, could see it.
- `is_newer(5, 5)` returned true, so an exact duplicate command was re-applied. Harmless while each command was sent
  once; live as soon as the link sent three copies.
- Betaflight's angle mode takes its target from the acro rate curve. With the default rates a 12 deg command from the
  companion became 6.4 deg. The CLI file now sets a linear stick map, and a host test reads that file.
- Betaflight's MSP_RAW_IMU sends raw counts (2048 per g on this gyro), not 512 per g. The companion now learns the
  scale on the ground.
- The BT2.0 battery plug is rated about 9 A continuous; four motors at the output limit draw about 24 A. The battery
  connector became an XT30, and now each of the two packs has its own A30 lead and its own 20 A fuse on the carrier.
- A one-pack flight mode was once justified by a 15 A Betaflight limit that does not exist. Betaflight's only limit is
  the output limit, about 24 A (est), so one-pack flight is prohibited on this board.
- The forward-flight CFD path had never run. OpenFOAM's freestream boundary divides by the speed on each outer face,
  and the hover field copied in as the start left some faces at exactly 0 m/s, so the first iteration stopped. The
  case generator now resets those faces to the freestream after the copy.
- An earlier CFD sweep that justified removing the guard's lip had a measurement bias that differed between meshes;
  it was withdrawn ([AERO_STUDY](docs/deploy/AERO_STUDY_2026-11-18.md) section 4).
- The camera was tuned for the wrong failure: the detector tolerates sensor noise but fails under motion blur, so the
  camera now prefers a short, noisy exposure.
- On the rev A board: the IMU mounted 180 deg in yaw (the host tests passed because they use synthetic data), and a
  50 kOhm battery divider that let motor PWM corrupt the ADC.
- The carrier's flight board slots were drawn for a square seen straight on; the real hole pattern stands on its corner. A
  final check against the maker's photos found it before the board was ordered. The gates now read the photo outline.
- The socket numbers were first read from the underside photo without mirroring it, which exchanged left and right in the motor map.
- Battery backstop of 2,450 mAh on packs that hold 2,100 mAh: it could never trigger.
- The motor sweep first compared winding current with a pack-current rule, and overstated the problem.
- The first grid study had its refinement ratios swapped and reported a convergence index that did not hold.
- With a rear sensor, the keep-out removed the lean that brakes backward motion: the aircraft could back into a wall. Braking is now allowed; a person walking at it can still reach it, so a rear sensor is not flown near people.

</details>

---

## 12 Build and check

None of this needs an aircraft, a board or a camera:

```bash
make counts      # runs the host suites and prints their counts
make vision      # perception, control, lock, protocol
make firmware    # companion and flight logic, on the host
make sim         # flight model
```

Some vision tests skip until the model weights (about 295 MB) are fetched with `python vision/fetch_models.py`.

| Where | What |
|---|---|
| [docs/BUILD.md](docs/BUILD.md) | From printing to the first tethered hover |
| [docs/deploy](docs/deploy) | Design, wiring, Betaflight settings, gates |
| [hardware/carrier_f](hardware/carrier_f) | Board rev F, checks, release. [hardware/carrier](hardware/carrier) is release e and earlier, kept as the record |
| [firmware](firmware), [vision](vision) | Code and tests |
| [cad](cad) | Body, stand, drawings |
| [sim](sim) | Scripts and results of every study. Solver fields stay out of git |
| [docs/record](docs/record) | One note per domain |
| [CHANGELOG.md](CHANGELOG.md) | Decisions by date |

## History

Revisions A to E.1 used a printed circuit board as the airframe (rev A built and brought up on the bench; rev D
refused by the fab; rev E.1 designed, not ordered). Their design notes, audit and bring-up records are in
[docs/pcb/](docs/pcb/). Decisions by date: [CHANGELOG.md](CHANGELOG.md).

## UK drone rules

Since 1 January 2026, a drone under 100 g needs no Flyer ID or Operator ID; at 100 g or more a camera drone needs
both. This aircraft is estimated at 128 g, so outdoor flights need both; flight that stays indoors needs neither. Fly within line of sight, and run
person-following tests with a consenting person, indoors or on private open ground, at walking pace.

## Credits

Parts of the design work, reviews and code were produced with AI assistance under the author's direction.
