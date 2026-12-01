# Gyro filter study, PURSUIT-1

How low the gyro noise can go on stock Betaflight 2026.6.2 without eating the control margin. MATLAB R2026a with DSP
System Toolbox, Control System Toolbox, Global Optimization Toolbox, Wavelet Toolbox and Simulink. Prediction only:
nothing is built or flown, and there is no real gyro data yet. Date 2026-11-22.

Tags: (spec) a published or set value, (calc) arithmetic or a linear analysis, (sim) a time-domain or Simulink run,
(est) an estimate.

## 1. Result

1. Keep the Betaflight default filters. No stock setting was at least 0.5 dB quieter at both the P and D inputs, on both
   gyro chips and every vibration case, without losing margin or adding delay. The best search result was 0.011 dB (sim).
2. The default stack fails the 45 deg and 6 dB limits. Worst corner: rate loop 8.6 deg and 5.8 dB, attitude loop gain
   margin 0.9 dB. 286 of 1080 corners pass (calc). The limits were not relaxed.
3. Filters cannot fix this. The best rate phase margin any stock filter setting reached on the critical corners was
   13.1 deg. With every software filter removed it is still 31.9, 24.2 and 13.7 deg at 30, 40 and 60 ms of motor lag,
   and the bending modes then break the loop at 10 and 20 ms (calc).
4. Motor lag is the main unknown. With stock gains the default stack meets both limits on every other corner only for a
   motor lag of 11 to 12 ms (calc). The estimate carried so far is 40 ms, range 10 to 60 ms (est).
5. Stacking more filters makes it worse. Static notches on the bending modes cut noise by 2.1 to 5.1 dB at the P input,
   but the worst attitude gain margin goes to -0.9 dB, which is unstable at that corner (calc).
6. Noise cannot reach zero. The sensor alone gives 0.0028 deg/s per root Hz on the ICM-42688-P (spec), and each filter
   that removes more of it adds delay.

## 2. Inputs

| Input | Value | Tag and source |
|---|---|---|
| ICM-42688-P rate noise | 0.0028 deg/s per root Hz, 8 kHz | (spec) DS-000347 rev 1.2, Table 1 |
| BMI270 rate noise | 0.007 deg/s per root Hz, performance mode, 3.2 kHz | (spec) BST-BMI270-DS000-04 rev 1.2, Table 3 |
| Filter settings, types, ranges | All 28 proposed settings checked | (spec) Betaflight 2026.6.2 `cli/settings.c`, `out/cli_settings_checked.csv` |
| PID gains | Roll 45, 80, 30; pitch 47, 84, 34; D max 40, 46; PID denominator 1 | (spec) `flight/pid.h`; the CLI file sets none |
| TPA at hover | 57.5 % of D at throttle 0.775 | (calc) `flight/pid.c` |
| Inertia | Ixx 1.068e-4, Iyy 1.048e-4 kg m2 | (calc) CAD mass table, through `sim/dyn_toolbox/out/study1.mat` |
| Thrust curves, level loop | Curves a, b and go; level gain 5, PT3 50 Hz | (est), (spec) `sim/simulink/pursuit_params.m`, `sim/dyn_toolbox` |
| Motor lag | 10, 20, 30, 40, 60 ms | (est) |
| Frame modes | Whole aircraft, cell bonded, cell free; +/-15 %; damping 0.02 | (sim), (est) `sim/dyn_toolbox/out/fe_modes.mat` |
| Rotor 1/rev | 465 Hz (392 to 565), motors +/-3 %, rpm swing 8 % in follow | (est) |
| Vibration levels | Rotor lines 6, 4, 2 deg/s peak at 1, 2, 3 per rev; frame modes 2 deg/s rms | (est), unmeasured |

`pursuit_params.m` still carries inertias of 6.5e-5 and 5.5e-5 kg m2 (est). This study uses the CAD values. With them
the loop reproduces the 20 rate-loop results of `dyn_toolbox.md` section 2.4 to within 0.003 deg and 0.002 dB (calc).

The 1080 corners are 2 chips, roll and pitch, 5 motor lags, base D and D max, 3 frame cases, modes at 0.85, 1 and 1.15,
and 3 thrust curves. Dynamic notches sit at the bottom of their range for the margin check, the worst place for phase.

## 3. Candidates

Noise is the ICM-42688-P on the nominal vibration case, against the default stack (sim). Default residual: 0.735 deg/s
at the P input, 0.477 deg/s at the D input, 0.113 % of motor output. Lag is the gyro path at 50, 80 and 100 Hz. Margins
are the worst corner over both chips (calc). Every row fails the 45 deg limit.

| Candidate | Class | P, dB | D, dB | Lag, deg | Rate PM, deg | Rate GM, dB | Attitude GM, dB |
|---|---|---|---|---|---|---|---|
| **Default stack (recommended)** | A | 0 | 0 | 50.2, 82.2, 105.2 | 8.6 | 5.8 | 0.9 |
| One narrow dynamic notch, 2 RPM harmonics | A | +7.6 | +6.7 | 40.0, 64.5, 81.2 | 11.3 | 7.4 | 2.8 |
| Same, sensor filter 536 Hz | A | +7.7 | +6.9 | 31.6, 50.7, 63.5 | 12.6 | 8.3 | 3.7 |
| No dynamic notch | A | +7.6 | +6.8 | 40.0, 64.5, 81.1 | 11.5 | 7.6 | 3.0 |
| Static notches on bending modes | A | -4.6 | -3.1 | 67.9, 122.1, 181.5 | 6.8 | 4.9 | -0.9 |
| Everything stacked | A | -7.4 | -5.9 | 99.7, over 170, over 170 | -0.7 | -1.9 | -24.9 |
| Butterworth, order 4 | B | +0.7 | +0.5 | 50.1, 82.2, 105.5 | 8.7 | 5.7 | 0.9 |
| Chebyshev II, order 4 | B | +0.7 | +0.5 | 50.1, 82.2, 105.5 | 8.7 | 5.7 | 0.9 |
| Elliptic, order 4 | B | +0.1 | -0.2 | 49.9, 82.1, 105.7 | 8.5 | 6.7 | 0.1 |
| Gyro Kalman filter | B | +1.9 | +1.8 | 44.4, 82.1, 110.8 | 10.1 | 5.2 | 2.0 |
| NLMS adaptive notch, rpm referenced | B | +1.1 | +1.1 | 42.9, 71.3, 91.2 | 9.5 | 5.1 | 1.5 |
| RLS adaptive notch, rpm referenced | B | +0.3 | +0.2 | 41.9, 68.6, 88.1 | 9.5 | 6.0 | 1.5 |
| Causal Wiener at the default delay | B | +3.7 | +2.9 | 46.6, 72.1, 87.9 | 9.3 | 6.1 | 1.4 |

Class B needs custom firmware and is a benchmark only. None is meaningfully quieter than the default at equal delay.
The RLS notch is the most interesting: about the same noise with 13.6 deg less lag at 80 Hz, but it still fails the limit.

The Wiener filter is the floor on total rate error, noise plus signal distortion, for a fixed causal filter. At the
default delay it is 1.3 dB (ICM-42688-P) and 2.0 dB (BMI270) below the default stack (sim). It passes more noise than the
default because it keeps more of the true motion. That margin depends on an assumed body motion (est).

Class C is for logs and footage only and never goes in the loop. Against the live default stack, total rate error falls
about 5.7 dB with zero-phase Butterworth or Savitzky-Golay and 4.5 dB with wavelet denoising on the ICM-42688-P (sim).

## 4. Margin against motor lag

Default stack, all other corners included (calc).

| Motor lag | Rate PM, deg | Worst rate GM, dB | Worst attitude GM, dB | Corners passing |
|---|---|---|---|---|
| 10 ms | 48.8 to 63.7 | 5.8 | 21.0 | 214 of 216 |
| 20 ms | 33.8 to 54.6 | 10.4 | 16.1 | 63 of 216 |
| 30 ms | 24.5 to 45.6 | 13.3 | 12.1 | 9 of 216 |
| 40 ms | 17.8 to 37.8 | 15.5 | 8.5 | 0 of 216 |
| 60 ms | 8.6 to 25.7 | 18.7 | 0.9 | 0 of 216 |

At short lag the bending modes set the gain margin. At long lag the motor sets the phase margin. Any gain or TPA change
is a separate decision and is not part of this filter result.

## 5. Method and checks

The class A search was a serial `gamultiobj` run of 3151 evaluations over 29 settings, noise against delay, followed by a
pattern search from the default on the time-domain noise with two held-out noise records. The critical corners could not
lose margin. `surrogateopt` looked separately for the highest worst-corner phase margin.

The filter ranking held across rotor and frame vibration levels from 0.25 to 4 times the estimate. The default stack
changed by under 0.2 % with a 3 % rpm error or a 250 ms telemetry dropout (sim). The closed loop has stable poles at the
four corners checked, including the worst, but 8.6 deg of phase margin would ring (calc).

`pursuit_gyro_filter.slx` runs the default stack and the narrow-notch candidate in parallel closed attitude loops at
steady hover rpm. The candidate has 9.0 dB more noise at the P input and 10.8 dB more at the motor command (sim).

## 6. Limits

1. Vibration levels and motor lag are estimates. Results are given as dB against the default for that reason.
2. The dynamic notch tracker is a model of the firmware's. In the spin-up sweep it catches the rotor line better at 8 kHz
   than at 3.2 kHz (default residual 1.1 and 2.8 deg/s). Do not read that as a difference between the chips.
3. The modes from 161 to 470 Hz come from the whole-aircraft model only, and the vision masses are not in it.
4. The ICM-42688-P figure was read from rev 1.2 of the data sheet. TDK's product page gives the same 2.8 mdps per root Hz.

## 7. At the first flight

1. Log `gyroUnfilt` and `eRPM` at blackbox rate 1/2.
2. Run `run_on_blackbox.m` on the decoded CSV. It has only been checked for format, on a CSV generated from this noise
   model.
3. Read the real motor lag from the rate step response. If it is near 40 ms, the limits need a gain change first, and
   the filter question comes after that.

Files: `sim/dsp_advanced/` (`da_run_study.m`, `build_pursuit_gyro_filter.m`, `open_photo_windows.m`, `run_on_blackbox.m`)
and `sim/dsp_advanced/out/` (`results_table.csv`, `pareto_front.csv`, `proposed_cli.txt`).
