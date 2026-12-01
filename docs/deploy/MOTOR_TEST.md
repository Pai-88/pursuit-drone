# Motor test: throttle authority, hover efficiency, winding and KV, ESC loss, the current limit

Revised 30 November 2026. One motor and one prop on stand r1 (`cad/stand_r1`), the Matrix bare on the bench supply first; the
carrier and both packs only for the limit step, later. Nothing is printed, bought or run. Order in this file: results, kit,
stand, set-up, readings, guard comparison, the limit step, limits of the test, safety. It answers:

1. Throttle authority (PER-04): at hover thrust, 0.80 or less of the limited range at 3.40 V and 0.85 or less at 3.15 V.
2. Grams per watt at the hover thrust with the duct; mark 4.2 g/W (est, PER-08). Duct (coupon C) against open (coupon A).
3. Winding resistance (68 or 162 mOhm, listings disagree) and KV (18,000 (spec)).
4. ESC loss at hover: board input power less motor input power. The thermal model needs the whole Matrix under about
   4.0 W at 25 C for an 80 C peak (sim, `sim/thermal_cht/RESULTS.md` section 8).
5. The current at `motor_output_limit`: 6 A per motor, 24 A total (`hardware/carrier/bringup.md` section 10).

Mass 128.42 g (est). Weight share 32.1 g (calc) per motor; the disk carries less in the aircraft (30.4 g of disk thrust (calc
from CFD, superseded section, `docs/record/notes/cfd.md` section 6)). Judge at 32.1 g, and write the 31.0 g reading beside it.
Recompute from the weighed aircraft: each gram of all-up mass moves the target 0.25 g (calc).

Tags: (spec) published or set value, (calc), (sim), (CFD), (CAD) read off a solid, (est). Steps and pass marks are set values
unless tagged. Uncertainties are k = 2 from `cad/stand_r1/calc_out.txt` (calc on est instrument errors).

## Results and what they mean

Throttle share f = (slider - 1000) / (10 x L), L = `motor_output_limit` (70). U(f) = 0.011 (calc). A mark is judged only outside
its band; inside it the result is INDETERMINATE: repeat five times, then the owner decides.

| Row, coupon C at 32.1 g | Mark | PASS at or under | INDETERMINATE | FAIL at or over |
|---|---|---|---|---|
| 3.40 V at the pads | 0.80, slider 1560 | 0.789, 1552 | 1553 to 1567 | 0.811, 1568 |
| 3.15 V at the pads | 0.85, slider 1595 | 0.839, 1587 | 1588 to 1602 | 0.861, 1603 |

Coupon C is an **isolated duct**: write that on every result. It has no cap, core plate or inboard body wall.

- **PASS is necessary, not sufficient.** It lets the build go on; the no-fly gates still stand.
- **FAIL is final for this motor, prop and duct** when the 31.0 g row fails too. If only the 32.1 g row fails, the result is an owner decision against a
  **written allowance** for what the isolated duct leaves out (cap and core plate about 1 gf per rotor (calc from CFD, superseded section)). Allowance, set before the first reading: ____ g. None set means zero: FAIL is final.

NO-GO goes to the owner before any further part. In this order (FRONTIER step 3): raise `motor_output_limit` only while one motor at it
draws 6 A or less (limit step below); raise the landing voltage; or keep the onboard stack for rev B. SIM-03 gives 0.80 to 0.92 and 0.86 to 0.99
(sim, vendor-weighted, `sim/motor_op`); a FAIL is likely enough to plan for.

| Other result | PASS | U | If not |
|---|---|---|---|
| g/W, coupon C, 32.1 g, 3.70 V | 4.2 or more | 0.08 | 3.7 to 4.2: shorter flights, no part changes. Under 3.7: check prop hand and balance, gap, plug joints, repeat |
| Winding, each pair, 20 C | All three within 5 % of each other; write which listing it is nearer | 1.2 % at 68 mOhm | 162 mOhm: rerun SIM-03 on it before any decision |
| KV | Within 5 % of 18,000 | 4 % (est) | Rerun SIM-03 |
| ESC loss at hover, per motor | Report only, with its U. Four motors, idle and the 5 V load must total 4.0 W or less | 0.22 to 0.42 W per motor (calc) | Cooling change before the cap is printed. If 4 x U is wider than the margin, the answer is "not resolved" |
| Zero return after each set | 0.30 g or less | | Set void: find the cable or pad, repeat |
| A to A and C to C repeat, power at target | 1 % | | Set void |
| Duct against open (PER-05) | Report | 1.5 % of power (est) | No ring variant is drawn: to the owner |

## Kit

Parts list with owned, needed and to-confirm: `cad/stand_r1/parts_test_only.csv` (no prices). Not started until the owner has
written down, on paper: the scale's capacity, resolution and platform size; the multimeter's DC mV, V and A accuracy and its
mV resolution; the bench supply's volts, amps and whether its minus is bonded to earth; the scope's channels, bandwidth and maths.

| Item | Why this one |
|---|---|
| Two equal shunts, 10 mOhm, 1 %, 3 W or more, four-terminal | 60 mV and 0.36 W at 6 A, 120 mV and 1.44 W at 12 A (calc). Readable to 0.1 mV on the mV range with no meter in the current path. Equal, so the two packs still share (3.67 and 2.33 A with unequal 25 and 45 mOhm paths, 3.86 and 2.14 without shunts, calc) |
| Fuse, 10 A blade, in the + lead | Carries motor plus bleed, 7.7 A at 3.7 V (calc): 7.5 A would be over. Backup only |
| Switch, 10 A DC or more, in the + lead | Emergency stop, within reach from behind the shield |
| Capacitor, 1000 uF, 6.3 V or more, polymer, 10 mOhm or less, 5 A rms or more at 100 kHz | Below |
| Bleed, 2.2 ohm 25 W, on a ceramic or metal base away from PLA and foam | 8.0 W at 4.20 V, 6.2 W at 3.70 V (calc). **Plus on the Matrix side of the switch and fuse**, so it still holds the pads if either opens; **minus on the supply side of shunt 1**, so it is not read. Sinks only about 2.5 A at 5.5 V (calc): it bounds the rise, it does not absorb a braking event |
| Thermocouple or contact thermometer | Matrix, motor base. No thermal result without one |

### The capacitor, and the exemption it needs

`bringup.md` forbids a capacitor across the Matrix pads: it carries 296 to 366 % of its ripple rating at 24 A from four motors
behind a carrier bank (sim, `hardware/carrier/studies/rev_e_power.md`). **Exemption, this bench test only:** no carrier, no bank, one
motor, 6 A or less. With nothing at the pads the supply lead (1 uH, est) is all the Matrix sees. It comes off before the Matrix
joins the carrier, and the pads go to the carrier on a pair of 10 mm or less as `bringup.md` section 0 says.

`cad/stand_r1/elec/bench_bus.cir` (ngspice, 96 kHz, 30 ns edges, lead 7.5 nH = 10 mm laid together, est):

| Case | Capacitor ripple, rms | Pads, high / low |
|---|---|---|
| 1000 uF polymer 10 mOhm, 6 A, duty 0.70 | 4.5 A | 3.72 / 3.17 V |
| The same at hover current | 2.8 A | 3.74 / 3.47 V |
| 1000 uF wet aluminium 60 mOhm, 6 A | 3.0 A (its rating is about 1 to 2 A, est) | 3.81 / 3.30 V |
| Polymer on a 35 mm pair (25 nH), 6 A | 7.0 A | 3.86 / 2.99 V |
| Braking 6 A, polymer 10 mm / wet / polymer 35 mm | 4.5 / 3.0 / 7.0 A | 4.23 / 4.10 / 4.41 V high |

So: polymer, rated 5 A or more (one can at 90 % at 6 A, or two 470 uF in parallel at 45 %), and the 10 mm rule holds here too.
The wet can runs over its rating and sheds less of the edge. Braking edge limit 5.5 V at the pads: 1.1 V clear (sim, linear supply that can sink, so only the edge is shown, not the steady rise); the
Matrix's own capacitor ESL moves it more than anything here (`rev_e_power.md`).

**The steady rise is worse than the edge.** The supply cannot sink. Rotor energy at hover is 0.94 J (0.64 to 1.20, est); 1000 uF takes 8.3 mJ
from 3.7 to 5.5 V, 0.9 % of it, and 6 A returned lifts 1000 uF 6 V per ms (calc). The capacitor does not hold a
braking event. What keeps it safe: slider steps made with the **keyboard only, never the mouse or a drag**, down 50 us or less above 1400, 25 us below it, 0.5 s each (50 us
moves the winding by about 2.0 A against 2.9 A of hover current, so it stays positive; 100 us reverses it (calc)); the bleed; Bluejay
brake on stop OFF; and never a slider jump. Emergency stop is the switch, below.

## Stand

`cad/stand_r1/README.md` has the dimensions and checks. In short:

1. Motor upside down, prop below the pod, wake upward into the room. Thrust presses the pan: **the scale reads positive thrust.**
2. Prop plane 149.4 mm, 2.94 D above the foot and 126.4 mm, 2.49 D above the coin cup (CAD). At 2.5 D the foot changes the inflow by
   about 0.25 % (calc). Pan suction 0.003 gf (calc). Keep 0.5 m clear above and 1 m clear to any wall.
3. Coupon C: duct, pod and spokes of rear-right motor 1 cut from the r5 frame STEP, plus three arms. Gap 0.85 mm (CAD). Coupon A: the same
   pod and spokes, no duct, the same arms.
4. Matrix on the yoke, 58.44 mm (calc) from the motor axis as in the frame, its corner 37.6 mm out. Motor lead path 33 mm to the corner, 43 mm (est) to a socket, of
   50 mm (spec): offer the real board up first.
5. Weighed set 154 g (slicer masses and est, 4 coins), 214 g with 60 g of thrust: scale capacity 300 g (spec) or more. A wrong-way prop lifting 60 g is covered 2.6 times (calc).
6. Foot on six foam pads, 5 mm dia, four 1 mm layers: 24 N/mm, 63 Hz vertical and 13 Hz rocking (calc on est foam). See README.
7. Three 2 mm cords, one through the 4 mm hole of each fin (z 126), to three bench clamps, 3 to 5 mm slack, slack seen on every run: a lost blade is a 52 N (calc) spin imbalance.
   **No unclamped burst at 6 A**: for any burst above the sweep (the limit step) clamp the 72 mm foot to the bench between the fins and leave the scale out.

## Set-up

Do BUILD.md section 1 first. Nothing below uses the carrier.

1. Motor contacts, route A (PCB_SPEC section 2 D2), **before any motor lead is cut**, the Matrix unpowered: mate one GTS plug
   with a Matrix motor socket and pass 4.0 A for 15 min in supply current limit through one mated contact. Pass: 80 mV or
   less across the pair (calc, the proposed 20 mOhm limit) and 25 K or less rise on the housing. Pass: motors plug in (25 joints). Fail or
   not run: solder motor 1's three leads once at flight length (37 joints), as BUILD.md section 4 step 9. No reading through an unproven plug.
2. Print checks on the parts: bores, gap of coupon C at four quadrants with a calliper, pod flat, nuts seat in the yoke.
3. Bolt the yoke to the frame (6 x M3 x 12, snug), 4 coins in the cup with tape over, six foam pads.
   **Motor screws, each coupon:** pin fit first (motor drops onto the two pins by hand, ream if tight, never force), then with no motor fitted put the flight M1.4 x 3 up through the pod and read each screw with a calliper depth rod: it stands 1.00 to 1.40 mm proud of the seat, every screw.
   Over 1.40: stop, it reaches the windings (an M1.4 x 4 does). Under 1.00: pod too thick, trim support, reprint. Then motor on, screws hand tight only.
4. Bring the Matrix lead to 12 mm, capacitor and feed soldered over its last 2 mm, so 10 mm is free; cut at the joint before
   the carrier. Feed 1.2 m pair or less, 20 AWG or heavier. Every lead (power pair, sense, USB, thermocouple) leaves the yoke at one tie slot and makes a free 100 mm loop to an anchor off the pan, not touching the stand or each other. The USB lead is thin, tied at the Matrix end and routed opposite the power pair.
5. Wire: supply + to switch to fuse to the node (bleed plus) to pads +; supply - (bleed minus here) to shunt 1 to pads -. **Meter polarity at the pads end with the supply at 4.0 V, 0.1 A limit and the Matrix NOT joined, before first power**, then off, join. No reverse protection is known on the Matrix. Sense wires from the BAT pads
   (four-wire volts) and from the shunt's Kelvin terminals. **Check supply minus to earth pin with a meter, open.** If it is bonded,
   the scope ground would short the shunt through earth: lift the bond if the maker provides for it, or use no scope ground on BAT-.
   Laptop on its battery, no charger, no external monitor.
6. Betaflight as `betaflight_matrix1s.txt`: check motor 1's direction props off. Motor 1 stays motor 1. Bluejay brake on stop OFF (read it back).
7. Limit arithmetic, supply in CC: **steady limit = motor amps + V/2.2.** At 4.20 V the bleed alone takes 1.91 A, so a 0.5 A limit never works with it. First power, no prop, 4.20 V with a 2.4 A limit (0.5 A motor). First session: 3 A motor, limit 4.7 A at 3.70, 4.6 A at 3.40, 4.4 A at 3.15 V (calc); hover is about 1.7 to 2.0 A (sim). Later, 6 A motor: 7.7, 7.6, 7.4 A.
   **The real 6 A stop is shunt 1 reading 60 mV**, not the supply. A supply that will not give 4.7 A ends the first session at what it gives.
8. Screen: three 3 mm polycarbonate panels, 300 x 300 mm, as a U, taped at the two corners, 120 mm (2.4 D) or more from the axis, in four printed feet on the bench (base toward the scale 30 mm), not touching the pan, cords or cables. Top open. The fourth side faces a wall 1 m or more off.
   **Nobody else in the room.** The operator behind the panel, with the switch. One blade is 0.25 g (est) at 54 m/s, 0.4 J, tip speed 98 m/s (calc).

## Readings

Instrument checks, every session, before the motor:

| Check | Pass |
|---|---|
| Scale on, 15 min warm, on a hard bench, draught cover off, no air vents | |
| Zero, then five slides of the stand 3 mm within the cord slack (slide, do not lift: lifting loads the cell and the pads) | Spread 0.10 g or less |
| 10 s at rest, powered, motor still | Spread 0.10 g or less |
| Pad-count repeat: 9 pads for 6, once | Thrust at the hover row within 0.15 g |
| Known mass (the scale's own calibration mass; a 2p coin is 7.12 g (spec) and is only a linearity check) at the centre, and 20 mm off | Reads within 0.10 g at both; a corner error over 0.05 g means move the stand to the centre |
| Cable tug: push the stand 2 mm sideways and release, five times, power connected, motor still | Zero returns within 0.15 g |
| **In-situ span, all leads fitted and powered, at the start and at every coupon swap**: two masses near 20 g and 50 g, first weighed bare on the scale, then set on the cup tape | Both read within 0.10 g of the bare reading. Outside it: find the lead; if it stays, fit a gain from the two points and apply the measured gain to the rows, written in the log |
| Both shunts in series at 1.0 A | mV equal within 0.5 % |
| Meter at the pads against the supply display | Note the difference; the meter wins |
| Order for coupon C: pins, screws, motor, prop, then the gap; trim support flash from the throat and lip first | |
| Gap, coupon C, prop on, by hand, all round | 0.40 feeler passes everywhere; 0.60 tightest (set); four-quadrant mean 0.70 to 1.00. A 1.0 passing at one spot prompts a centring check, not a reject |

Winding and KV, once, before the prop:

1. Winding, motor at 20 C and stationary, plug unmated: 1.00 A through one pair, sense wires on the pair at the plug pins, inside the current connections, 5 s. Three pairs. R = V / I,
   converted by 0.39 % per K to 20 C (spec for copper). Expect 68 mV or 162 mV.
2. KV, prop off, 3.40 V: run motor 1 at slider 1400 for 2 s, then Motors tab switch off (coast). Scope the two phase pins of the
   motor socket, tips to the pins, ground spring BAT-, sum A - B. KV = speed / peak line-to-line volts, speed = 60 f / 6 (12 poles, 6 pole pairs). Read 20 to 100 ms after the cut.
   U 4 % (est): the scope's gain, the trapezoid's definition. Cross-check from the running point: rpm (DShot telemetry) / (d x V - I0 x R).
   No slider above 1700 with a prop on.

**Order: C first, always** (C is the decision coupon and the guarded one): the first session is C alone, then **C A C A**. Scope on the pads for the first sweep of the session: trigger 4.3 V rising, 25 us then 50 us steps down, read the first peaks before any longer sweep.
Coupon swap: switch open, supply off, USB out, zero current on the shunt. **Unplug motor 1** (count the mate; route A pass is for a proven contact, so a swap is one cycle). Three M1.4 out of the pod from above; motor and prop drop out downward through the throat onto a hand, the plug following over the duct edge through the spoke gap. Three M3 out, coupon up. The prop stays on the motor: remove it at most three times (est), then a new prop.
   If the leads are soldered (route A failed): the prop comes off and the motor goes out through a spoke gap, prop replaced at three removals. Dry-run the swap once with everything off before the first powered set.
   After every swap, before power, meter: each phase to each motor screw and each phase to the bell above 10 Mohm (the meter's top range, or open), then screw protrusion as Set-up 3 for a newly fitted coupon.

1. Motor still, powered: idle current row (throttle 0). Zero the scale, log the zero.
2. Motors tab, motor 1 only, 1100 to 1700 in 50 us steps, plus 25 us rows around the target. Never above 1700. Hold 8 s, read scale, volts at the pads, shunt mV in the
   last 5 s. **Set the supply so the pads, not the display, read 3.70 V (3.40, 3.15) within 10 mV.** Shunt 1 at 60 mV or supply in CC: end the sweep, not a reading.
3. Come down 50 us at a time (25 below 1400), 0.5 s each. Zero the scale: if it moved over 0.30 g the set is void.
4. 2 min cooling between sweeps. The thermometer on the Matrix before every sweep: under 40 C.
5. Three sets per coupon per voltage at 3.70, 3.40 and 3.15 V in each C A C A block. Hover target rows: C 32.1 g and A 29.4 g (calc, 128.42 g less 4 x 2.74 g ducts (CAD)), and 31.0 g on C.
6. A 10 s reading spread over 0.10 g, or noise over 1 g pk-pk, or a drift with speed: pads, then cord, then the prop's balance. **Do not skip a hover row because a mode sits there.** Take it, then re-take it with +20 g on the yoke lugs (three 2p coins, one taped to each lug, the zero re-taken): the two must agree within 0.15 g and 1 % power. If not, the row is not reported. The coupon hub modes sit near 480 to 540 Hz, 29,000 to 32,000 rpm (sim, `cad/stand_r1/README.md`); +20 g on the stand barely moves them, so this is a bias check, not a cure.
7. Thermal run: coupon C, hover slider at 3.70 V, 3 min (10 min with a fan on the Matrix, fan off the scale and stand clamped to the bench), thermometer on Matrix and motor base. Pass 45 C or less at the base; Matrix under 75 C. Scale not read in this run.

Enter rows in `docs/deploy/motor_test_readings_r1.csv` and run `python3 cad/stand_r1/reduce.py docs/deploy/motor_test_readings_r1.csv`:
it zeroes the scale, converts shunt mV, interpolates at the targets and prints f, g/W, the repeat and U.

### ESC loss

Board input power is pads volts x shunt current, less idle. Motor input power needs a phase.

- **Method 1, needs the scope and a floating supply confirmed, and a motor whose leads may be touched.** It cuts one motor lead 15 mm from its plug and
  splices shunt 2 in with two sense taps (no IC pin). Flight motors are four in number: the owner decides whether one lead is spliced and
  made good later, or a spare motor is bought. By symmetry motor input power is 3 x the mean of v_A x i_A (any reference, three-wire). Put the scope ground on the phase node at the motor side of shunt 2 (the
  supply floats with it, laptop on battery), channel 1 the shunt, channel 2 BAT- inverted, 8 electrical cycles or more at 1 MS/s or faster, maths mean. Cal both channels first with a DC 3 A through shunts 1 and 2 in series.
  U 0.42 W per motor with 3 % scope gain, 0.22 W after the calibration (calc). Four motors 1.7 W or 0.9 W: it settles whether the ESC loss is near the 2.4 to 6.1 W sim bracket, not its third digit.
- **Method 2, always:** thermocouple on the Matrix over the FETs at hover, coupon C, 3 min no fan, less the idle-only temperature: report kelvin per motor. No watts without Method 1.
- The sum with no lead cut (Pin, R, KV, rpm) does not separate the FETs from the motor: say so in the log.

## Guard comparison

C then A then C then A, as Readings. Compare electrical power at each coupon's own target and the A-to-A, C-to-C spreads. Print, do not judge: the aircraft's cap and core plate lift (+38.6 mN (calc from CFD)) and the body
wall inboard of the flight duct are not in coupon C. No ring coupon exists. PER-05 compares the lip duct with a ring: to the owner.

## Current at the output limit (sets `motor_output_limit`)

**The earlier step 3 and 4 (one meter in one pack's lead, moved to the other pack, sum of two readings) is WITHDRAWN. Do not use it.**
With one meter in one lead the packs share unequally and the sum can be about half the true current: 3.0 A read for a true 6.0 A (calc, 60 mOhm meter and leads, 30 mOhm packs).

**Not now.** It runs on the built carrier with both packs (BUILD.md section 3 done, bring-up sections 0 to 8 passed), never on the bare Matrix. Bench capacitor off.

1. Two equal 10 mOhm shunts, one in EACH pack's negative lead, meeting at a star block; the star feeds both carrier negatives 1- and 2-. Each pack's plus goes to its own pigtail through its own fuse.
   Make the block before the test, sleeved, 20 AWG or heavier, both A30 genders metered end to end and for polarity before the first mate (the board has no reverse-polarity protection).
   In series at 1.0 A the two shunts read within 0.5 %.
2. Clamp the stand by its 72 mm foot to the bench between the fins and leave the scale out. Glasses, shield, coupon C, prop on. Laptop on battery. Scope ground on the star, channel 1 on pack 1's side of its shunt, channel 2 on pack 2's, single shot, 20 ms per division or slower, both reading negative.
   **Check both channels together, in the same burst, at 1 A and 3 A.**
3. Packs 1 and 2 at 4.20 V from the TP4056, metered within 0.05 V. Connect both, then power on.
4. Motors tab, motor 1 only. Bursts of 2 s: slider 1400, 1500, 1600, 1650, 1700. Before each, the fit of the last. Come down in 50 us steps, not straight to 1000. **Stop: either shunt over 4 A, or sum over 6.0 A (over 8 A: cut the slider switch at once), Matrix over 75 C.**
   The pack leads carry PWM ripple: use the scope's mean over 0.5 s or more of the burst, not the trace height. Sum = (mV1 + mV2) / 10 mOhm. Scope U is 3 % (est), 0.18 A: **PASS is a sum of 5.8 A or less** at 1700, three bursts. Over: lower the slider in 50 us steps; `motor_output_limit` = (slider - 1000) / 10. Redo Readings on the bare rig for the new mark (f at the new L).
5. Never above 1700 (the Motors tab ignores `motor_output_limit`; 1700 is 70 %, DShot 1447 (calc)). Raising the limit only after a NO-GO, by the owner, and only while a burst sums to 5.8 A or less.
6. Write the sums, pack volts and the limit kept into the comment above `motor_output_limit` in `betaflight_matrix1s.txt`. Check flown profile: props off, arm, blip, disarm, blackbox `motor[]` tops near DShot 1447 (calc), or 48 + L / 100 x 1999.
7. The carrier then carries on: `bringup.md` section 9 (braking peak and MaixCAM pin at 6, 12, 18, 24 A).

## What the test includes and does not

| | Bare Matrix on the bench | Carrier and packs |
|---|---|---|
| Throttle, thrust, g/W at the pads, KV, winding, ESC loss | Yes | Same motor and ESC |
| Pack impedance, sag shape, fuse and carrier copper | No: the supply is stiff, the pads are set by hand | Yes |
| Four motors together: ground bounce, MaixCAM pin, bank ripple, UART | No | `bringup.md` section 9 |
| Braking into the bank and packs | No: bench capacitor and bleed instead | Yes |
| Plug contact heat at one motor only | Partly | Yes |
| Matrix in the aircraft airflow, under the cap | No | Yes |

Excluded everywhere: one motor and one prop of four; print-to-print duct gap; prop wear; the other three rotors; cap, core plate and the inboard wall of the duct.

## Abort limits

| What | Limit |
|---|---|
| Current | 6.0 A steady, supply limit; 8 A any reading (80 mV), switch open |
| Pads | Under 3.05 V or over 5.0 V on the scope |
| Temperature | Matrix 75 C; motor base 60 C; pod 50 C (PLA limit 54 C (sim), `thermal_cht`); tape or foam warm |
| Scale | Over +60 g, or a zero shift over 0.30 g |
| Noise, vibration | Any change of pitch or a rub; walking on the pan; a screw marked loose; glasses off |

**Stop order: the 10 A switch first (power off, rotor coasts), then Motors tab switch off and slider to 1000, then look.** The USB keeps the flight board alive and it may still hold a throttle: never close the switch again until the slider is at 1000 and the tab switch is off. Never reach over a live rotor.
Prove it props off before the first prop: with motor 1 at slider 1200, pull the USB (does the motor stop, and in how long?); repeat with Configurator killed; repeat with the switch opened. Write the three times down. The USB or Configurator is not a stop until it has been shown to be one.

## Safety

The prop is open in coupon A. Glasses, hair and sleeves tied, shield between operator and rotor plane, no one in the prop plane.
Betaflight's Motors tab runs only with its safety switch on: turn it off before touching anything. Disarm and cut the supply if the prop strikes or the motor
stalls, and inspect the plug or joints after any jam. Packs on the bench only for the limit step, both connected, never one alone under motor power (one-pack flight and one-pack bursts are prohibited).
