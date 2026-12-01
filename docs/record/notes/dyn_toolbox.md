# Vibration, gyro filters and landing screen, PURSUIT-1

Two studies in MATLAB R2026a toolboxes. Prediction only: nothing is built, flown, dropped or measured. Models and run
files: `sim/dyn_toolbox/` (Simscape Multibody model `pursuit_landing.slx`). Results: `sim/dyn_toolbox/out/`. Date
2026-11-22.

Tags: (spec) a published or set value, (calc) arithmetic or a linear analysis from stated inputs, (sim) a solver
result, (est) an estimate or assumption.

Scope. Study 1 analyses the Betaflight default filter stack against the frame modes. Filter optimisation belongs to
`sim/dsp_advanced`; the settings in section 2.7 are candidates for that study and nothing here changes the CLI file.
Study 2 is a rigid-body screen of sole thickness. It gives foot force and foam bottoming, not frame stress. The result
of record for the drops is the Fusion Event simulation (E1 to E4, `docs/review/FUSION_PLAN_2026-11-22.md` section 2.7).

## 1. Summary

1. The default stack delays the gyro signal by 2.8 to 3.3 ms and the D term by 4.7 to 5.0 ms. It costs 50, 82 and 105 deg
   on the gyro path at 50, 80 and 100 Hz, and 88, 139 and 173 deg with the D-term filters (calc).
2. 50 to 100 Hz is not the crossover at default gains. The rate loop crosses at 5.6 to 8.7 Hz for a 30 to 60 ms motor
   lag, and at 13 to 15 Hz even for 10 ms (calc). There the gyro path costs 6 to 15 deg.
3. The phase margin at default gains is low, 11 to 39 deg for a 30 to 60 ms motor lag (calc). Motor lag and a small D
   set it, not the filters. With hover at throttle 0.775, Betaflight's TPA leaves 57.5 % of D. Removing TPA at hover
   adds 11.7 deg; the largest filter change tried adds 2.6 deg (calc, roll, curve a, 40 ms).
4. Two frame modes do sit between 50 and 100 Hz: the twist at 72.2 Hz and the bounce at 90.6 Hz (sim, 110.2 g model).
   If the cell is free to turn, the twist falls to 48.9 Hz. The mixer's roll and pitch axes barely drive them and the
   board barely rotates in them: their loop gain is at most -39 dB, or -24 dB with the loose cell, on yaw (calc).
5. The modes the gyro does see are the roll bending at 117.8 Hz (-15.8 dB) and the pitch bending at 126.5 to 129.9 Hz
   (-25 to -21 dB) (calc). They cap the loop gain: about 6 times the default before the roll mode reaches gain 1 at
   damping 0.02, about 3 times at 0.01.
6. No mode lies within 5 % of the nominal 1/rev, 465 Hz; the nearest are 431.3 and 488.8 Hz (sim, calc). The rotor speed
   is uncertain enough (392 to 565 Hz) that 11 modes lie in its band, so a coincidence is not excluded.
7. Landing screen: at the 1.44 m/s touchdown, four and five layers of tape bottom when no energy is lost in the foam
   (35.7 and 26.7 N per foot), and six layers do not (18.7 N) (sim). The sole to carry into Fusion E2 is six layers of
   the owned 1.0 mm tape. If the press test shows the tape under 0.76 MPa, use 5 mm EVA. This screen does not show that
   any sole prevents a crack.

## 2. Study 1: vibration and the gyro filters

### 2.1 Inputs

| Input | Value | Tag and source |
|---|---|---|
| Frame modes | CalculiX 2.23 eigenvalues (.dat) and displacement fields (.frd), read and not re-solved | (sim) `sim/fe/work/main_modal_mass`, `main_modal_mass_slip`; `sim/fe_extra/work/M_free` |
| Model behind the modes | Frame v3.4. Whole aircraft 110.2 g, cell bonded, 150 modes to 4.7 kHz; and cell, motors and board with the cell bonded or free to turn, 14 modes each. No vision masses | (sim) `notes/fe.md`, `notes/drop_fatigue.md` |
| Stiffness scaling of frequencies | x 0.945 for E 2680 MPa, x 0.849 for E 2160 MPa | (calc) FUSION_PLAN section 2.1 |
| Mass, centre of gravity | 131.69 g; (-0.30, -0.11, 15.17) mm | (calc) `cad/frame_b/out/mass_table.json` |
| Inertia about the centre of gravity | Ixx 106,760, Iyy 104,840, Izz 180,970 g mm2 | (calc) mass table, with the frame and canopy from their STEP files in FreeCAD |
| Hover thrust per motor | 32.92 g | (calc) |
| Rotor speed | 25,500 rpm (21,500 to 31,000) at 27.55 g, scaled as the square root of thrust: 27,480 rpm at 32.0 g (458 Hz), 27,875 rpm at 32.92 g | (est) `notes/heat.md` section 3; (calc) |
| 1/rev, 2/rev at hover | 465 Hz (392 to 565); 929 Hz (783 to 1130) | (calc) |
| Dynamic idle floor | `dyn_idle_min_rpm` 66 = 6600 rpm = 110 Hz | (spec) CLI file, `flight/mixer_init.c` |
| Thrust against motor output | curve a 107 u^2 g; curve b 93 u + 14 u^2 g | (est), (spec) `notes/sil.md` section 1 |
| Hover throttle | 0.775 (curve a), 0.437 (curve b), between idle 5.5 % and the 70 % output limit | (calc) |
| Motor lag | 40 ms; 10 to 60 ms carried | (est) `notes/sil.md` 30 to 60 ms, widened |
| Modal damping | 0.02 (0.01 checked) | (est) `notes/drop_fatigue.md` |
| Rate-loop gains | Roll P 45, I 80, D 30; pitch 47, 84, 34; yaw 45, 80, 0; scales 0.032029, 0.244381, 0.000529 | (spec) Betaflight 2026.6.2 `flight/pid.h` |
| TPA | D only, rate 65, breakpoint 1350: D x 0.575 at throttle 0.775 | (spec) `flight/pid.c`, `pid_init.c`; (calc) |

### 2.2 The filter stack as configured

`docs/deploy/betaflight_matrix1s.txt` sets no gyro or D-term filter, so every value is the 2026.6.2 default, read from
the source at tag 2026.6.2. The CLI file's `dshot_bidir = ON` and `motor_poles = 12` arm the RPM filter.

| Order | Filter | Default | At hover, curve a | Source file |
|---|---|---|---|---|
| 1 | Sensor anti-alias, ICM-42688-P | `gyro_hardware_lpf` NORMAL: second order, 258 Hz; UI filter 0.2 ms | as set | `accgyro_spi_icm426xx.c`; DS-000347 rev 1.6 |
| 2 | Gyro lowpass 2 | PT1, 500 Hz | 500 Hz | `sensors/gyro.h` |
| 3 | RPM filter | 3 harmonics, 4 motors, Q 5.0, from 100 Hz, fade 50 Hz | notches at 465, 929, 1394 Hz | `pg/rpm_filter.c`, `flight/rpm_filter.c` |
| 4 | Static gyro notches | off | | `sensors/gyro.c` |
| 5 | Gyro lowpass 1 | dynamic PT1, 250 to 500 Hz, expo 5 | 465 Hz | `sensors/gyro.c` |
| 6 | Dynamic notch | 3 notches, Q 3.0, 100 to 600 Hz | start positions 183, 350, 517 Hz | `pg/dyn_notch.c`, `flight/dyn_notch_filter.c` |
| 7 | D lowpass 1 | dynamic PT1, 75 to 150 Hz, expo 5 | 140 Hz | `flight/pid.h`, `pid.c` |
| 8 | D lowpass 2 | PT1, 150 Hz | 150 Hz | `flight/pid.h` |

The gyro rate is 8 kHz for the ICM-42688-P and 3.2 kHz for the BMI270, and the target supports both (spec). The source
default for `pid_process_denom` is 1 and the target's `config.h` does not change it, so the PID loop runs at the gyro
rate unless `status` says otherwise. `notes/control.md` finding 10 assumes a 4 kHz loop; the 4 kHz case is in section
2.3, and it moves the phase by about 2 deg at 80 Hz.

### 2.3 Method and phase cost

Each filter is a DSP System Toolbox `dsp.SOSFilter` with the firmware's coefficients, evaluated with `freqz` and
`grpdelay` at its own sample rate. The state-variable notch was checked against the firmware's recursion: the impulse
responses agree to 1e-15 (calc). Figures: `docs/record/fig/dyn_tb_filter_stack`, `dyn_tb_filter_phase`.

| Filter stack, default, ICM-42688-P at 8 kHz | 50 Hz | 80 Hz | 100 Hz |
|---|---|---|---|
| Sensor filter 258 Hz (deg) | -15.8 | -25.8 | -32.7 |
| Sensor delay 0.2 ms | -3.6 | -5.8 | -7.2 |
| Gyro lowpass 2 | -5.7 | -9.0 | -11.2 |
| RPM notches | -8.8 | -14.2 | -17.9 |
| Gyro lowpass 1 | -6.1 | -9.7 | -12.0 |
| Dynamic notches at their start positions | -10.2 | -17.7 | -24.1 |
| **Gyro path, read by P** | **-50.2** | **-82.2** | **-105.2** |
| Group delay, gyro path (ms) | 2.87 | 3.08 | 3.34 |
| D lowpass 1 | -19.6 | -29.4 | -34.8 |
| D lowpass 2 | -18.3 | -27.7 | -33.0 |
| **Gyro path plus D filters** | **-88.1** | **-139.2** | **-173.1** |
| Group delay with the D filters (ms) | 4.79 | 4.69 | 4.73 |

All (calc). The D path figures leave out the derivative's own +90 deg.

| Variant, gyro path | 50 Hz | 80 Hz | 100 Hz |
|---|---|---|---|
| BMI270 at 3.2 kHz, about 188 Hz sensor filter (est) | -50.4 | -82.9 | -106.4 |
| ICM-42688-P with the PID loop at 4 kHz | -49.0 | -80.1 | -102.6 |
| Dynamic notches captured by frame modes at 118, 431 and 579 Hz | -53.7 | -93.5 | -134.4 |

The last row is the risk in the default range: a dynamic notch that locks onto the 118 Hz roll mode takes a further
11 deg at 80 Hz and 29 deg at 100 Hz (calc).

### 2.4 Where the rate loop crosses

A Control System Toolbox model of one axis: rigid body from the inertia above, first-order motor lag, one PID period
and the DShot300 frame as delay, Betaflight's PID with the filter stack, and the CalculiX modes in modal state-space
form. Figure: `dyn_tb_rate_loop`.

| Motor lag | Crossover, Hz | Phase margin, deg | Gain margin, dB |
|---|---|---|---|
| 10 ms | 13.3 to 15.0 | 54 to 65 | 9.4 to 11.6 |
| 20 ms | 9.5 to 10.5 | 37 to 50 | 14.1 to 16.0 |
| 30 ms | 7.8 to 8.7 | 27 to 39 | 17.1 to 18.8 |
| 40 ms | 6.8 to 7.6 | 20 to 31 | 19.3 to 20.9 |
| 60 ms | 5.6 to 6.3 | 11 to 20 | 22.5 to 23.9 |

All (calc), default gains, roll and pitch, both thrust curves. The motor lag decides these numbers and is an estimate;
the blackbox step response at gate 3 replaces it.

### 2.5 Frame modes against the control band and the rotor

| Mode | Whole aircraft, Hz | Cell bonded, Hz | Cell free to turn, Hz | Motion | Largest loop gain at the mode |
|---|---|---|---|---|---|
| 1 | 72.2 | 74.7 | 48.9 | twist: diagonal pods in opposite sign, the yaw mixer pattern | yaw, -39 dB (-24 dB, cell free) |
| 2 | 90.6 | 96.4 | 84.8 | bounce: four pods against the cell, the throttle pattern | pitch, -76 dB |
| 3 | 117.8 | 122.8 | 121.1 | roll bending | roll, -15.8 dB |
| 4 to 6 | 125.0 to 129.9 | 131.2 to 147.8 | 131.2 to 144.6 | pitch bending and mixed | pitch, -21 to -32 dB |

Frequencies (sim); loop gain (calc) at default gains, damping 0.02, curve a, 40 ms lag. Figure: `dyn_tb_modes_loop`.

What this means:

1. Modes 1 and 2 are inside 50 to 100 Hz but well above the default-gain crossover. They are nearly symmetric about the
   board, so the gyro reads little of them. No Betaflight filter can remove them without costing phase, and at these
   levels none needs to. The vision masses on the nose and tail break that symmetry, so the small coupling here may not
   hold on the built aircraft.
2. The roll and pitch bending modes are the structural limit on tuning. At the printed modulus they fall to 100 to
   111 Hz (roll) and 107 to 123 Hz (pitch) (calc).
3. The 110 Hz idle floor needs a check. At E 2680 MPa the roll mode is at 111 Hz. The RPM notch at 110 Hz is faded to
   a weight of 0.2 because it sits 10 Hz above `rpm_filter_min_hz` (calc). During a descent at the idle floor, 1/rev
   could therefore drive the mode the gyro sees best with little filtering.
4. The nearest modes to the nominal 1/rev are 431.3 Hz (7 % below) and 488.8 Hz (5 % above); 917.6 and 968.4 Hz lie
   within 5 % of 2/rev (sim, calc). The RPM filter takes the rotor lines out of the gyro signal; it does not take them
   out of the frame, so the fatigue finding at the pod rocking modes (`notes/drop_fatigue.md` finding 7) stands.

### 2.6 What to check on the bench

1. Tap test, before first power. Hang the complete aircraft on a thread, tap a guard, record on a phone and read the
   spectrum. Expected: twist 61 to 75 Hz (41 to 49 Hz if the cell is loose in its pads), bounce 77 to 96 Hz, roll and
   pitch bending 100 to 148 Hz (sim, calc). A twist near 45 Hz means the cell mounting needs attention before tuning.
2. Blackbox at gate 3, sample rate 1/2 as the CLI file allows for filter work, in a slow throttle sweep. A peak at a
   fixed frequency is the frame; a peak that moves with throttle is the rotor. Record any fixed peak under 150 Hz on
   roll or pitch.
3. From the same log, read the rate step response. Ringing at about 5 to 15 Hz would confirm the low phase margin of
   section 2.4, and the rise gives the real motor lag.
4. Read `status` for the fitted gyro and the gyro and PID loop rates.

### 2.7 Candidates passed to `sim/dsp_advanced`

Not adopted, not optimised, and not written to the CLI file.

| Candidate | CLI | Gyro path at 80 Hz | Phase margin at crossover (roll, curve a, 40 ms) |
|---|---|---|---|
| Default | | -82.2 deg | 20.5 deg |
| One narrower dynamic notch, kept out of the control band; two RPM harmonics for a two-blade prop | `set dyn_notch_count = 1`, `set dyn_notch_q = 500`, `set dyn_notch_min_hz = 200`, `set rpm_filter_harmonics = 2` | -64.5 deg | 21.9 deg |
| The same, with the sensor filter at 536 Hz | add `set gyro_hardware_lpf = OPTION_1` | -50.7 deg | 23.1 deg |
| No TPA at hover (not a filter), default filters | `set tpa_breakpoint = 1800` in every profile | -82.2 deg | 32.2 deg |

All (calc). The noise these changes let through is not assessed here. On these numbers, filter changes recover phase
at 80 Hz but little at the frequency where the default loop crosses.

## 3. Study 2: landing screen on foam soles

### 3.1 Model

`sim/dyn_toolbox/pursuit_landing.slx`, Simscape Multibody, solver ode23t, maximum step 20 us. Diagrams:
`docs/record/fig/dyn_tb_slx_model`, `dyn_tb_slx_foot`.

- The aircraft is one rigid body on a 6-DOF joint, with the CAD mass and inertia of section 2.1.
- Four feet at (+/-21.2, +/-21.2) mm (spec, `foot_r` 29.98), each a contact point at the free face of its sole, 8 mm
  plus the sole thickness below the bed face. A Spatial Contact Force acts against a rigid floor, with friction 0.7
  static and 0.5 dynamic (est).
- Normal force F = F_table(p) (1 + alpha dp/dt), the Hunt and Crossley form, p being the foot travel. The table holds the
  foam in series with the frame's foot stiffness, 60.3 N/mm (sim, `notes/drop_fatigue.md` 4.1; 34 N/mm checked).
- alpha 0.525 s/m, a restitution of 0.65 at 1 m/s (est), between two published EVA figures: 25 % rebound resilience
  (restitution 0.5) and 65.5 % energy return (restitution 0.81). alpha 0.30 and 0.75 are checked, and alpha 0 is the
  bound where the foam loses no energy.
- The 10 deg case banks the aircraft toward foot 1 across the diagonal, so one foot lands first. Guards have no contact
  in the model; the height of guard 1's lowest edge is logged.

### 3.2 Sole data

| Sole | Law | Bottoms at | Tag and source |
|---|---|---|---|
| Tape, 4, 5 or 6 layers of 1.0 mm, 7.0 mm diameter | E 0.83 MPa, linear; a bottomed foam 30 times stiffer | strain 0.6 (19.2 N) | (est) `cad/frame_b/params.json` `foot_pad`; stiffening (est) |
| EVA 5 mm, 106 kg/m3 | E 5.37 MPa, then 3.349 e^6.493 + 0.354 e^0.323 MPa | densification strain 0.844 | (spec) Chen et al., Polymers 16(1):34, 2023, tables 1 and 3 |
| EVA 5 mm, soft grade | the same curve x 0.625 | 0.844 | (spec) Koepp K/EV100 data sheet, at most 200 kPa at 50 %, 100 kg/m3 |
| Restitution sources | 25 +/- 5 % (ISO 4662); 65.5 % energy return | | (spec) K/EV100; Hoogkamer et al., Sports Med. 48:1009, 2018 |

Figure: `dyn_tb_landing_law`.

### 3.3 Results

Peak force on the worst foot, time from that foot's touchdown to its peak, peak foam strain against the sole's limit,
and rebound speed of the centre of gravity. * marks a sole that bottomed. All (sim). Figures: `dyn_tb_landing_time`,
`dyn_tb_landing_peaks`.

| Case | 4 mm tape | 5 mm tape | 6 mm tape | 5 mm EVA |
|---|---|---|---|---|
| Flat 0.5 m/s: N; ms; strain | 7.6; 2.8; 0.23 | 6.9; 3.1; 0.21 | 6.4; 3.4; 0.19 | 7.4; 1.8; 0.13 |
| Flat 1.0 m/s | 14.8; 2.3; 0.42 | 13.4; 2.6; 0.38 | 12.3; 2.8; 0.35 | 11.2; 1.8; 0.34 |
| Flat 1.44 m/s | 21.4; 2.1; 0.57 | 19.4; 2.3; 0.52 | 17.9; 2.5; 0.48 | 14.7; 2.3; 0.52 |
| Flat 1.44 m/s, no energy lost in the foam | 35.7*; 3.1; 0.62 | 26.7*; 3.7; 0.61 | 18.7; 4.1; 0.58 | 19.7; 4.0; 0.65 |
| 10 deg, 1.0 m/s, one foot first | 41.4*; 4.3; 0.62 | 33.6*; 5.2; 0.61 | 24.7*; 6.1; 0.61 | 23.2; 5.6; 0.68 |
| 10 deg, 1.0 m/s, no energy lost in the foam | not run | not run | 42.8*; 6.2; 0.62 | 32.1; 6.4; 0.75 |
| Lowest guard edge above the floor, 10 deg, mm | -0.2 | 0.4 | 1.2 (0.6 with no loss) | 0.5 (-0.1 with no loss) |

Rebound in the flat cases is 0.42, 0.73 and 0.94 m/s at 0.5, 1.0 and 1.44 m/s for every sole; it follows from the
assumed alpha (0.81 to 1.11 m/s at 1.44 m/s for alpha 0.75 to 0.30). A negative guard height means the guard would reach
the floor, and the peak after that instant is not valid in this model.

Sensitivity at 1.44 m/s, flat (sim):

| Change | 6 mm tape: N; strain of 0.60 | 5 mm EVA: N; strain of 0.84 |
|---|---|---|
| Frame foot 34 N/mm | 17.3; 0.46 | 14.4; 0.51 |
| Foam stress x 0.7 | 15.2; 0.58 | 14.6; 0.65 |
| Foam stress x 1.3 | 20.1; 0.41 | 17.3; 0.43 |
| alpha 0.75 s/m | 18.4; 0.45 | 15.7; 0.48 |
| alpha 0.30 s/m | 17.6; 0.52 | 15.4; 0.57 |

The soft EVA grade reaches 15.2 N and strain 0.68 flat at 1.44 m/s, and 28.0 N and strain 0.80 at 10 deg, where its guard
edge reaches the floor (-0.2 mm) (sim).

Check by hand (calc): with no foam loss, the energy to bottom a sole in series with the frame gives bottoming speeds of
1.26, 1.39 and 1.51 m/s for four, five and six layers, against 34.1 mJ per foot at 1.44 m/s. The simulation agrees: four
and five layers bottom and six do not. The undamped linear force for six layers is 18.27 N against 18.67 N (sim).

### 3.4 Sole to carry into Fusion E2

Six layers of the owned 1.0 mm tape, 6.0 mm thick, 7.0 mm diameter, E 0.83 MPa.

1. It is the sole in the CAD and the mass table, and the thinnest tape that does not bottom in a flat 1.44 m/s touchdown
   even with no energy lost in the foam (18.7 N, strain 0.58 of 0.60) (sim). Four and five layers do bottom in that bound.
2. Its margin is thin and rests on an estimated modulus. With no foam loss it bottoms at 1.44 m/s if E is below
   0.76 MPa, which is a press-test reading above 2.0 mm for 1 kg on one six-layer foot (1.84 mm at 0.83 MPa) (calc). In
   that case carry the 5 mm EVA instead: its energy capacity to densification is 90.8 mJ per foot, 50.7 mJ for the soft
   grade, against 34.1 mJ (calc).
3. FUSION_PLAN section 2.7 still describes E2 with a 4.0 mm sole. E2 should use 6.0 mm.
4. A tilted landing is harder than a flat one. At 10 deg and 1.0 m/s one foot takes the load and six layers bottom,
   at 25 to 43 N depending on the foam's energy loss, which reaches the 27 to 37 N band quoted in FUSION_PLAN or passes
   it (sim). The EVA stays off its limit there, at 23 to 32 N.

Foot force below that band is not evidence that the frame survives. The frame's stress comes from Fusion E1 to E4 and
the drop ladder of `notes/drop_fatigue.md` section 7.

## 4. Limits

1. The modes are of frame v3.4 at 110.2 g, without the MaixCAM, the GC4653 or the tray. The as-ordered aircraft is
   131.7 g with mass at the nose and tail, so frequencies and gyro coupling will move. Fusion study M1 replaces them.
2. The FE model is isotropic with E 3000 MPa, the cell coupling is bonded or frictionless, and the board's silicone
   dampers are not modelled. The dampers add a board mode of their own and change what the gyro reads above it.
3. The sensor filter's shape is taken as a second-order Butterworth at the data-sheet bandwidth (est). The BMI270 OSR4
   bandwidth is a nominal figure from Bosch's forum, and measured reports differ (est).
4. The rate loop is linear, per axis, at hover and default gains. It omits feedforward, D-max, the I-term relax, motor
   saturation and battery sag. The motor lag is an estimate and drives the margins. Yaw coupling is given in magnitude,
   since its sign depends on the propeller direction.
5. The dynamic notch positions are assumed: the real ones follow the noise spectrum, which is not modelled.
6. The landing model is one rigid body, so it gives no frame stress and misses the pods' swing after the bounce (the
   hot spots of `notes/drop_fatigue.md` section 4). The frame enters only as a series spring at each foot.
7. The foam laws are quasi-static with a single rate term. The tape modulus and the restitution are estimates, the EVA
   data come from other grades and thicknesses, and a 7 mm sole of 5 mm thickness will bulge more than the test blocks.
   Guards, floor compliance and repeated bounces are not modelled.
8. No test has been done.
