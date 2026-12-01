# Deployment SIL: companion logic against an estimated plant

Code and full tables: `sim/deploy_sil/` (README.md). Pictures: `docs/record/fig/sim_sil_*`. Tags: (sim) simulation
result, (est) estimated plant or ground-station number, (spec) set, drawn or documented value. Nothing is measured and
nothing has flown. The simulation checks logic, signs, timing and margins of the companion code against the model.

## 1 Model

| Item | Setting | Tag |
|---|---|---|
| Code under test | `firmware/src/companion` compiled for the host (native flags), 50 Hz loop; ground station = `vision/pursuit` | (spec) |
| Airframe | 0.109 kg (the v3.3 estimate; v3.4 is 110.2 g, 1 % heavier and inside the +/- 2 g band, not rerun); collective thrust through a first-order lag of 40 ms (30 to 60 ms swept); linear drag 0.08 N per m/s (0.05 to 0.15) | (spec) mass, (est) rest |
| Thrust curve | a: 107 u^2 g per motor; b: through the vendor points 50 g at 11.1 W, 107 g at 40.0 W; motor output limit 0.70 | (est) a, (spec) b and limit |
| Betaflight ANGLE | second order, 20 rad/s (12 to 30), damping 0.8; 25 deg at full stick; MSP OVERRIDE fresh for 300 ms | (est) dynamics, (spec) limits |
| Cell | 3.0 Ah, open circuit 4.2 to 3.0 V, path 27.5 mOhm (20 to 35), reported at 0.01 V, 2 Hz | (est) |
| Range | 8 cm to 2.0 m, 3 cm noise, 33 ms; no reading below 8 cm; lens 1.4 mm above the floor when landed | (spec) range, lens; (est) noise |
| Accelerometer | 2048 counts per g; 2.5 m/s^2 vibration with motors running | (spec) scale, (est) vibration |
| Vision | detection latency 100 ms (60 to 150), box noise 3 px, subject 1.75 m walking 1.2 m/s | (est) |

## 2 Scenarios

65 cases in 12 scenarios, each on both thrust curves (sim). Criteria quote docs/se/REQUIREMENTS.md rev B.

| Result set | Firmware | Cases failing |
|---|---|---|
| `out_v1_as_designed` | companion as found 2026-11-21 | 22 of 65 (sim) |
| `out` | after the four fixes of section 3 | 13 of 65 (sim) |

## 3 Fixes and their effect

| Finding | Cause | Change | As designed | Now |
|---|---|---|---|---|
| D-01 take-off overshoot | hand-over seeded the integrator with the ramp's surplus, hover_seed + 0.15 (spec) | surplus carried as a feed-forward: bleeds at 0.5 per s (spec) while above the slewing setpoint, kept below it, moved into the integrator once settled; integrator seeded only when the hand-over comes below the cap | peak 1.36 / 1.35 m at a 1.0 m setpoint, 0.89 / 0.85 m at 0.5 m (sim) | 1.09 / 1.07 m, 0.56 / 0.55 m (sim) |
| D-07 scale never learned | hold flew the raw range | no take-off before the scale is learned; ARM refused and latched; USB line | 0.24 / 0.21 m off 0.5 m (sim) | no take-off (sim) |
| D-08 surface step | 0.3 m re-seat read as a climb of metres per second | filter re-seats at the run's mean (agreement 0.12 m (spec), was 0.08 m), also on a correction over 0.05 m after 2 rejections; hold restarts at the new height | throttle move 0.19 to 0.51 (sim) | 0.12 to 0.15 (sim) |
| D-17 sink climbs | sink = hover_seed - 0.06 (spec) with the seed 0.10 high | sink 0.06 below the lower of the hover estimate and a 1 s average of the throttle flown | 2.4 m, 5.7 m/s touchdown (sim) | 1.2 m (height at the loss), worst 2.27 / 2.44 m/s (curve a / b) at seed -0.10 (sim) |

Host tests: 6 added, 5 of them fail on the old logic; 277 of 277 native tests pass; the companion image builds.

## 4 Margins that remain at the noise of the hold

| Quantity | Limit | Value | Tag |
|---|---|---|---|
| Gate-3 hold error over 30 s, worst of 5 seeds | 0.1 m (PER-07) | 0.099 to 0.100 m, both result sets | (sim) |
| Throttle move in a 1 s window of plain hover | 0.15 (scenario 10) | median 0.08 to 0.10, largest 0.13 to 0.19 | (sim) |
| Re-seat throttle move | 0.15 | 0.124 to 0.152; one case fails by 0.002 | (sim) |
| Take-off sweep, gate 4 | 0.1 m | 2 of 57 flown runs at 0.1003, 0.1004 m (as designed 0 of 57, worst 0.0999 m) | (sim) |
| FOLLOW take-off peak, follow sweep | 1.1 m | 18 of 118 runs above, at most 1.114 m, 4 s after the hand-over (as designed 118 of 118, median 1.32 m) | (sim) |

## 5 Findings with a written disposition only

| Finding | Value | Disposition |
|---|---|---|
| D-02 compiled seed 0.45 (spec) aborts on curve a | ramp cap 0.60 (spec) under hover 0.66 (sim) | gate-3 seed is a precondition of any override take-off |
| D-03 link-loss touchdown from 1.0 m | 4.9 s (sim) against about 4 s (spec) | documents corrected to about 5 s on 2026-11-21 (DEPLOY_CORE.md section 8) |
| D-05 sink before HANDBACK | 3 passes, 60 ms, hover - 0.06 (sim) | no sink unless Betaflight replied within one range period, or correct the comment and SAF-14 |
| D-18 range-loss touchdown against the frame | 1.42 to 1.47 m/s from 1.0 m, 1.10 to 1.14 m/s from 0.5 m, 2.27 to 2.44 m/s with the seed 0.10 low (sim); the drop study puts a flat landing's first crack on a hard floor at 0.62 to 0.74 m/s and a corner-first one at 0.39 to 0.46 m/s (docs/record/notes/drop_fatigue.md) | a range-loss landing from 1 m or 0.5 m cracks the frame on a hard floor: keep the two spare frames; soft feet of about 8 N/mm (first crack about 1.8 m/s) or a descent-rate hold on the filter's vz keeping touchdown under about 0.5 m/s; the drop ladder decides |
| D-13 curve a, low cell | hover throttle 0.85 (spec limit), sag 0.12 m before 3.15 V (sim) | measure the thrust curve at gate 2; raise `vbat_land_v` or the output limit if it is curve a |

## 6 Range loop (D-09, D-10)

| Variant | Inside 3.0 +/- 0.5 m, drag 0.05 to 0.15 N per m/s (est) | Phase margin at 150 ms, drag 0.2 per s (est) |
|---|---|---|
| As built, PD on range and range rate | 47 to 61 % (sim) | 39.4 deg |
| Velocity feed-forward, nominal drag 0.10 N per m/s (est) | 64 to 91 % (sim); closest 1.58 m (sim) | 25.7 deg |
| Integral 1.5 deg per (m s), clamp 8 deg | 40 to 79 % (sim); closest 0.83 m (sim) | 35.3 deg |

MIS-01 is met in no case. The walk start (1.5 m/s^2 (est) to 1.2 m/s) takes the standoff to 3.6 to 4.7 m (sim) in every
variant; the 12 deg pitch limit (spec) and the latency bound it. No change in `vision/pursuit`. The as-built
re-verification setpoint of 1.87 m (sim) lies outside MIS-01 by design (D-09): a document decision.

## 7 Document wording affected

DEPLOY_CORE.md section 8 (take-off and landing; estimation), BUILD.md sections 1 and 3 and REQUIREMENTS.md (PER-04,
SAF-14, SW-07) were brought into line with the fixed companion on 2026-11-21: the hand-over feed-forward, the sink rule,
the re-seat and the take-off refusal. The link-loss touchdown in DEPLOY_CORE.md now reads about 5 s (D-03).
