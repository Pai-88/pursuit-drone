# Software-in-the-loop simulation

The flight firmware's own objects (FlightState, Madgwick, Battery, AltitudeHold, ControlLaw, ImuWatchdog,
LandingDetector) compiled from `firmware/src` into `libsil.dylib`, flown against a 6-DOF physics model.

```
./build.sh                                              # compile the firmware sources for the laptop
../../vision/.venv/bin/python -m pytest -q -s test_sil.py   # 6 scenarios
```

| Part | Source |
|---|---|
| Control law, state machine, estimator, battery, altitude hold | firmware/src (same files as the aircraft) |
| Sequencing per step | sil_api.cpp, in main.cpp loop() order; no control logic of its own |
| Rotational dynamics | sim/flight/quadrotor.py (roll and yaw moment signs corrected in the plant itself, S-01 fixed 2026-11-18) |
| Translation, ground contact | sil.py: thrust along body z, gravity, linear drag 0.08 N/(m/s) |
| Sensors | gyro deg/s and accelerometer specific force in g, body FLU, white noise, post-calibration bias |
| Commands | vision/pursuit/protocol.py Command.pack(), 30 Hz |

Model: mass 0.076 kg, Tmax 0.343 N per motor, motor lag 35 ms, inertia from Airframe. Hover duty 0.737 (calc).

## Scenarios (2026-11-17: 6 / 6 pass; host test counts: `make counts`)

| Test | Requirement | Result |
|---|---|---|
| Hover 1.0 m, 10 s | PER-07 | Height 0.966 m mean, RMS error 0.038 m; attitude within 0.21 deg |
| 10 deg roll step, 10 deg pitch step | PER-06 | Estimate settles on 10 deg; true attitude 16.3 deg (S-03) |
| Link lost at 5 s | SAF-04 | FAILSAFE at 5.37 s, LANDING at 7.97 s, touchdown 0.01 m/s, disarmed at 10.13 s |
| Pack 3.9 to 2.9 V | SAF-07 | Lands at critical; limiter never below 0.35 |
| IMU lost at 5 s | SAF-06 | Loss declared at 5.05 s; peak tilt 0.65 deg; lands |

## Findings

| No. | Finding | Evidence | Disposition |
|---|---|---|---|
| S-01 | sim/flight/quadrotor.py roll and yaw moment signs disagree with tau = r x F and with the firmware's own test models; sim/flight/cascade.py inverts the same axes, so the pair agreed with each other and not with the aircraft | First SIL run diverged at 0.64 s; hand derivation; firmware test_attitude yaw comment | FIXED 2026-11-18 in quadrotor.py (tau_x, tau_z) and cascade.mix (roll row); both now match mixer.cpp and sil.py. New sim/flight tests test_single_motor_moment_signs_follow_r_cross_F and test_mixer_command_produces_matching_body_moment fail on the old signs (checked). lag_sweep table unchanged (pitch-only, pitch sign was never wrong). PhysQuadrotor in sil.py is now redundant |
| S-02 | Mixer pitch sign inverted against frame.h ("pitch + = nose DOWN") and its own table in mixer.h; test_pitch_forward_lifts_the_back asserted the code, not its name. Positive-feedback pitch loop: the aircraft would have flipped at first lift-off | SIL: rear motors to 1.0 on a nose-down estimate; no closed-loop pitch test existed | FIXED in mixer.cpp. Test corrected. New test_pitch_loop_converges_through_the_mixer fails on the old sign (checked) and passes on the new |
| S-03 | During sustained horizontal acceleration the accelerometer reads thrust direction, so the estimate under-reads tilt (10 deg estimated, 16.3 deg true after 2 s) | Step scenarios | Physics of accelerometer tilt correction at beta 0.06. Recorded; true tilt bounded below the 25 deg limit. Mitigation candidates: lower flight beta, vision horizon. FMEA F-26 |
| S-04 | LANDING capped duty at 0.80 x hover: thrust is duty squared, so 0.64 x hover thrust, a 0.36 g fall; 2.5 m/s touchdown from 1 m | Link-loss scenario | FIXED (control_law.cpp): with a fresh height, the altitude hold flies to 0 m at 0.6 m/s; without one, thrust capped at 0.90 x hover (duty x 0.9487) |
| S-05 | After IMU loss the cascade kept flying on the frozen estimate and gyro sample: constant torque, 92 deg roll | IMU-loss scenario | FIXED: on loss, zero roll/pitch/yaw demand (equal thrust on all four), capped throttle. Peak tilt 0.65 deg |
| S-06 | LANDING_TIMEOUT 2 s cut the motors in mid-air on a controlled descent | Link-loss scenario after S-04 | FIXED: LandingDetector disarms on measured touchdown (height < 5 cm for 0.3 s); timer kept as 5 s backstop for flights without a height |
| S-08 | Altitude hold differentiated a 30 Hz held height at 1 kHz: zero rate on 32 passes, a step/1 ms spike on the 33rd; throttle chattered 0.15 to 0.90 at 30 Hz (the aircraft does the same: g_alt.update every pass, height at TOF_HZ) | ParaView trace of the SIL link-loss flight (sim/sil/out/link_loss_height.png) | FIXED (alt_hold.cpp): rate taken across the interval between new samples. New host test test_a_30hz_height_at_1khz_does_not_chatter_the_throttle fails on the old code (checked), passes now. Hover throttle 0.68 to 0.78 |
| S-07 | First landing fix ran the altitude hold twice per pass (normal target, then 0 m): the setpoint slews cancelled and the aircraft hovered until the backstop | SIL hovered to 13 s | FIXED: single update in LANDING |

## Limits of this model

Rigid body, no blade flapping, no ground effect, no prop wash on the frame, linear translational drag, ideal
motor response beyond a first-order lag, no I2C or Wi-Fi timing. Height is the true height plus noise (the
rangefinder model does not include surface effects). It proves the firmware's logic and signs; it does not
replace the tethered and free-flight test cards.
