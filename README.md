# PURSUIT-1

A 128 g indoor quadcopter designed to follow one enrolled person, with the whole follow loop running on the aircraft.

<p align="center">
  <img src="docs/media/hero/01_aircraft.jpg" width="100%" alt="PURSUIT-1 Quatrefoil r5 airframe, CAD render">
</p>

<p align="center">
  <a href="https://github.com/Pai-88/pursuit-drone/actions/workflows/ci.yml"><img src="https://github.com/Pai-88/pursuit-drone/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/status-designed%20and%20simulated-lightgrey" alt="Status: designed and simulated">
  <img src="https://img.shields.io/badge/licence-MIT-blue" alt="MIT licence">
</p>

**Status:** designed and simulated; this airframe has not been built or flown. An earlier PCB airframe (rev A) was built and brought up on the bench.

## At a glance

| | |
|---|---|
| Mass | 128.42 g all up (est) |
| Size | 161 x 139 x 24 mm |
| Propulsion | 4 x 1003 18000KV motors, 2-inch props in lip ducts |
| Power | 2 x 1050 mAh 1S LiHV, 20 A fuse per pack, 1320 uF bank |
| Hover | 36,940 rpm (calc), 12 to 16 min endurance (sim) |
| Flight simulation | 61 of 77 cases pass, running the companion's own C++ (sim) |
| Tests | 414 firmware and 644 vision host tests pass |
| Requirements | 62 in total: 6 met, 22 partial, 29 open, 5 predicted to fail |

Tags: (spec) published or set, (calc) arithmetic, (sim) simulation, (est) estimate. Images are CAD, KiCad and solver output, not photographs.

## How it works

- **Pilot:** an ExpressLRS radio owns arming, disarming and the override switch. No packet can move them.
- **Flight control:** a BetaFPV Matrix 1S on Betaflight 2026.6.2 runs attitude, mixer and ESC, and hands the sticks back to the pilot 300 ms after the safety computer stops.
- **Safety computer:** a XIAO ESP32-S3 runs height and flow hold, a range shield, keep-out, and battery and link rules. It never arms.
- **Vision:** a Sipeed MaixCAM Lite detects the person, locks on by face, tracks and sends setpoints that the safety computer checks.
- One wire protocol, generated from [protocol.py](vision/pursuit/protocol.py), shares byte vectors between C++ and Python.
- No laptop, Wi-Fi or video link is in the loop while armed.

## Main limitations

Following a walker fails in simulation (median 46 % of the time inside 3.0 +/- 0.5 m against a 90 % target), the frame breaks in a simulated 1 m drop, and throttle margin at low battery is borderline. The thrust stand is the first measurement and most estimates wait on it. Full list in [requirements](docs/se/REQUIREMENTS.md) and below.

## Repository layout

| Path | Contents |
|---|---|
| [firmware](firmware) | Safety computer firmware (PlatformIO) and host tests |
| [vision](vision) | Perception, face lock, tracking and follow law; [onboard app](vision/maixcam/README.md) |
| [hardware/carrier](hardware/carrier) | Carrier board, release checks, bring-up |
| [cad](cad) | Airframe, thrust stand, drawings |
| [sim](sim) | CFD, FE, thermal, Simulink and Monte Carlo studies with results |
| [docs](docs) | [Build guide](docs/BUILD.md), [deployment](docs/deploy), [design notes](docs/record), [earlier PCB airframes](docs/pcb) |
| [CHANGELOG.md](CHANGELOG.md) | Decisions by date |

## Getting started

None of this needs an aircraft, a board or a camera:

```bash
make counts      # run the host suites and print their counts
make vision      # perception, control, lock, protocol
make firmware    # companion and flight logic, on the host
make sim         # flight model
make help        # every target
```

Some vision tests skip until the model weights (about 295 MB) are fetched with `python vision/fetch_models.py`.

## Technical detail

<details>
<summary><b>Airframe and carrier board</b></summary>

<img src="docs/media/hero/02_exploded.jpg" width="92%" alt="Exploded view of the airframe, CAD render">

- Printed PLA, body r5 (the r3 body with filleted spoke roots); the front range sensor sits on the r4 tray.
- Interference checked in CAD from 0 to 20 deg of camera tilt: no clash, no sensor ray blocked.
- Drawing set to ASME Y14.5-2018: [drawings](cad/concepts2/quatrefoil_r3/drawings/dwg_quatrefoil_set.pdf). Models: [r5](cad/concepts2/quatrefoil_r5), [r3](cad/concepts2/quatrefoil_r3), [r4 tray](cad/concepts2/quatrefoil_r4).
- Carrier rev A, release e: 30.0 x 71.8 mm, two layers, 0.8 mm. A fuse per pack, a 4 x 330 uF bank, an ideal diode to the vision computer, XIAO sockets and three JST-SH plugs. Not manufactured.
- 21 release checks pass, with 32 planted faults caught. Nets are compared with the wiring sheet pin by pin.
- Worst case over 104 combined draws: the vision computer pin falls under its 4.40 V (est) limit in 4 (sim). Fit to the real flight board is not proven.
- [Release](hardware/carrier/RELEASE.md), [bring-up](hardware/carrier/bringup.md), [worst case](sim/electrical/carrier/worst_case/RESULTS_worst_case.md).

</details>

<details>
<summary><b>Safety computer and vision</b></summary>

<img src="docs/media/hero/13_flight_states.jpg" width="92%" alt="Safety computer flight states">

- Take-off and landing ramps, height and flow hold, link-loss policy, battery rules, and a shield that will not approach faster than it can stop.
- 414 host tests; each fix has a test that fails without it. A million-state property check covers the keep-out braking rule (sim).
- The face acquires the target and re-confirms it; body re-identification only sustains the lock between readable faces.
- A readable face scoring under 0.15 counts as evidence against the target. This stopped a swap between two people in similar clothing.
- Bearing and elevation are measured after the reported attitude is removed, and the target is led by the measured delay.
- The onboard app has not yet run on a MaixCAM.
- [Companion source](firmware/src/companion), [host tests](firmware/test), [vision](vision), [architecture](docs/deploy/DEPLOY_CORE.md), [FMEA](docs/se/FMEA.md).

</details>

<details>
<summary><b>Aerodynamics, structure and heat</b></summary>

| Result | Value |
|---|---|
| Hover, weight 1.259 N | 36,940 rpm (calc), 31.0 W rotor shaft power (sim) |
| Level at 2.6 m/s | 11.9 deg nose down (calc), drag 0.264 N (sim) |
| At 4.5 m/s | 0.375 N along the body axis (sim), about 17 to 18 deg (calc) |
| Rotor model against UIUC tests | Thrust 3 to 31 % low, power 4 to 40 % high |
| Mesh study, 1.1 to 3.4 million cells | Not in the asymptotic range, so no grid index is claimed |
| 3 x thrust | Safety factor 7.1 along the layers, 5.3 across (sim) |
| 1 m drop on a hard floor | 0.23 to 0.45, so it breaks (sim, upper bound, no foam soles) |
| Frame modes | Ten lie in the 511 to 616 Hz rotor band; fatigue inconclusive until a tap test |
| Flight board in hover, 25 C room | About 70 C against 80 C (sim), not fully settled |
| ESC loss | 13.4 K per watt, so the limit is near 4 W against 3.5 W assumed |
| Landed, electronics on | Printed body passes 54 C in about 40 s (sim). Packs out at once |

[CFD method](docs/record/notes/cfd.md), [motor operating point](sim/motor_op/RESULTS.md), [strength](sim/fe_quatrefoil/RESULTS_r5.md), [fatigue](sim/fe_quatrefoil/RESULTS_fatigue_r5.md), [people and contact](sim/people/RESULTS_final.md), [heat](sim/thermal_cht/RESULTS.md).

</details>

<details>
<summary><b>Control, simulation and requirements not met</b></summary>

- Monte Carlo, 300 draws: range loss 298 of 300, wall charge 87 %, following a walker 0 of 300 (sim).
- Height loop: 45.4 deg and 12.1 dB nominal, 36.6 deg and 9.2 dB in the worst corner.

| Requirement | Result |
|---|---|
| Follow: 90 % of the time inside 3.0 +/- 0.5 m | Median 46 % (sim); 0 of 300 draws pass |
| Follow a runner | No configuration found (sim) |
| Throttle at low battery | 0.80 to 0.92 of the 70 % limit at 3.40 V against a 0.80 mark (sim) |
| Endurance 20 min | 12 to 16 min (sim) |
| Survive a 1 m drop | Breaks (sim) |
| Contact with a rigid guard | 2.5 to 2.9 times the face limit (calc on sim) |

[Final-code results](sim/simulink/final_code/RESULTS_final_code.md), [Monte Carlo](sim/simulink/mc/RESULTS_mc.md), [follow studies](sim/simulink/ff), [thrust stand](cad/stand_r1) and [procedure](docs/deploy/MOTOR_TEST.md).

</details>

<details>
<summary><b>Faults found and fixed</b></summary>

- Yaw feedback was sign-inverted. The body frame is FLU, but the headers described it as "X forward, Y right, Z up", which is left-handed. Fixed in `firmware/src/frame.h`; the closed-loop test converges with the fix and diverges without it.
- The mixer's pitch sign was inverted against its own frame definition. Found by the [software-in-the-loop simulation](sim/sil/README.md).
- Accelerometer sign: level and upright reads +1 g on +Z. Caught by a host test.
- Commands were stamped when built, not when sent, so lead compensation stayed at its 150 ms guess against a true 20 ms. Found by `vision/tools/e2e_loop.py` with 10 % packet loss and 5 % corruption.
- `is_newer(5, 5)` returned true, so an exact duplicate command was re-applied.
- Betaflight's angle mode takes its target from the acro rate curve: a 12 deg command became 6.4 deg. The CLI file now sets a linear stick map, checked by a host test.
- MSP_RAW_IMU sends 2048 counts per g on this gyro, not 512. The companion now learns the scale on the ground.
- The BT2.0 plug is rated about 9 A against about 24 A for four motors. Replaced by XT30, with an A30 lead and 20 A fuse per pack. One-pack flight is prohibited on this board.
- The forward-flight CFD case stopped on its first iteration because some outer faces started at 0 m/s. The case generator now resets them.
- An earlier CFD sweep that justified removing the guard's lip was withdrawn ([AERO_STUDY](docs/deploy/AERO_STUDY_2026-11-18.md) section 4).
- The detector fails under motion blur rather than noise, so the camera now prefers a short, noisy exposure.
- Rev A board: IMU mounted 180 deg in yaw, and a 50 kOhm battery divider that let motor PWM corrupt the ADC.
- A battery backstop of 2,450 mAh on packs holding 2,100 mAh could never trigger.
- The motor sweep first compared winding current with a pack-current rule, and overstated the problem.
- The first grid study had its refinement ratios swapped and reported a convergence index that did not hold.
- With a rear sensor, keep-out removed the lean that brakes backward motion. Braking is now allowed; a rear sensor is not flown near people.

</details>

## History

Revisions A to E.1 used a printed circuit board as the airframe: rev A was built and brought up on the bench, rev D was refused by the fab, rev E.1 was designed but not ordered. Records are in [docs/pcb](docs/pcb).

## UK drone rules

At an estimated 128 g, outdoor flights need a Flyer ID and Operator ID; indoor flight needs neither. Fly within line of sight, and run person-following tests with a consenting person, indoors or on private ground, at walking pace.

## Credits and licence

Parts of the design work, reviews and code were produced with AI assistance under the author's direction. MIT licence, see [LICENSE](LICENSE).
