# Hover endurance, final build: two GNB 1050 mAh 1S LiHV packs

Quatrefoil r3 body, 128.27 g (est), carrier rev A (`hardware/carrier/release_20261123d`). Prediction only: nothing
is built, charged, flown or measured. Tools: MATLAB R2026a, Simscape 26.1, Simscape Battery 26.1 (Battery
Equivalent Circuit), Simscape Electrical 26.1. Model and scripts: `sim/cells/cells_fb_inputs.m`,
`sim/cells/cells_fb_run.m`, `sim/cells/+fbload/cpload.ssc` (the constant-power load, built to
`sim/cells/fbload_lib.slx`), model `sim/cells/model_fb/cells_fb_two_packs.slx`, run with two compute threads.
Tags: (spec) published value, (meas, source) published measurement, (sim) Simscape result, (calc) arithmetic from
stated inputs, (est) assumed here.

## 1. Result

| Charge | Hover to the 3.30 V throttle cap | Hover to the 3.15 V landing | Tag |
|---|---|---|---|
| 4.35 V (LiHV full) | 20.1 min | 20.4 min | (sim) |
| 4.20 V (TP4056 module, the charger in the order) | 17.9 min | 18.1 min | (sim) |

- Hover load 22.79 W at the Matrix pads (calc): four motors 19.18 W read off RCinpower's published GTS V3 1003 /
  GF2015 table (meas, RCinpower) at 0.298 N per rotor (calc from CFD), plus 3.6 W avionics (est).
- Sensitivity (to the landing threshold): hover power +10 % gives 18.5 and 16.4 min, -10 % gives 22.7 and 20.2 min;
  pack capacity at 90 % gives 18.3 and 16.3 min (4.35 V and 4.20 V charge, sim). Section 4 has the full table.
- The throttle cap comes 0.22 to 0.26 min, about 14 s, before the landing threshold in every case (sim): both
  thresholds sit on the knee of the discharge curve. The single-18650 build had 2.0 min between them (sim,
  `docs/record/notes/cells.md`). The window rests on the bottom 3 % of the borrowed open-circuit curve, which
  MathWorks marks as an approximation, and on thresholds the bench regulator-stop check will reset.
- Against PER-03's 20 min (rev B target): +0.4 min at baseline on a 4.35 V charge, -1.9 min on the TP4056's 4.20 V,
  -1.5 min at 4.35 V with hover power +10 % (sim). The margin rests on the open-air motor table carrying over to the
  ducted rotor and on the assumed 90 % charge at 4.20 V.
- The earlier "about 10 to 11.5 min (est)" came from 32.2 W of board power (sim, FRONTIER section 4), a constant
  4.5 g/W taken at the table's 50 % row. At the MOTOR_TEST.md pass mark of 4.2 g/W (32.54 W) this model gives 14.1 and 12.5 min (sim): the
  difference from the baseline is all hover power, which the motor test decides.

### 1a. Open conflict on hover power, 30 November 2026

The endurance figures above are an upper case, not a prediction to quote. The 4.80 W per motor is an extrapolation below
the lowest published row (50 g), to 6.3 g/W, on an open prop. The ducted rotorDisk CFD needs more:

| Source | Hover power | Minutes to landing, 4.20 V charge |
|---|---|---|
| RCinpower table, extrapolated | 22.8 W electrical | 18.1 (sim) |
| 4.2 g/W motor-test pass mark | 32.5 W electrical | 12.5 (sim) |
| rotorDisk at 37,060 rpm, trim power scaled with rpm^3 | 31.0 W shaft (CFD, calc) | see below |
| The same with both UIUC errors carried through (thrust low, power high, so the rotor turns slower) | 17 to 21 W shaft (calc) | about 12 to 16 (calc; `sim/motor_op/RESULTS.md`) |

The last row takes motor, ESC and lead losses from the motor model (`sim/motor_op`), 3.6 W avionics (est) and the 6.87 Wh the
18.1 min case used (calc): 11.7 to 15.2 min over all draws, 12.9 to 15.7 min with the vendor's full-throttle row (5th to 95th
percentile). An earlier text here gave 8.3 to 13.2 min: it divided the CFD power by the power error but kept the CFD speed,
which overstates power. The motor table's 18.1 min is still the only source above this range and is an extrapolation.
The motor test decides.

## 2. Hover electrical power

Hover thrust per rotor: 0.298 N, 30.39 gf (calc from the Quatrefoil r3 hover CFD at 128.27 g, `docs/record/notes/cfd.md`
section 6). `sim/aero_campaign/rotor_model/RESULTS.md` does not exist on 29 Nov 2026, so the CFD figure is used.

Motor and prop data: RCinpower's own table for the GTS V3 1003 18000KV with the Gemfan 2015 2-blade, at 3.7 V, from
the RCinpower user manual (Rotorama mirror, the same table `docs/record/notes/heat.md` [M1] quotes). Only two rows are
published for this prop; the product and retailer pages read carry no GF2015 table.

| Throttle | Thrust | Current | Power | g/W (calc) | Tag |
|---|---|---|---|---|---|
| 50 % | 50 g | 3.0 A | 11.1 W | 4.50 | (meas, RCinpower) |
| 100 % | 107 g | 10.8 A | 40.0 W | 2.68 | (meas, RCinpower) |

Hover lies below the lower row, so the point is taken on the power law through both rows and the origin,
P = 11.1 W x (T / 50 g)^n, n = ln(40.0 / 11.1) / ln(107 / 50) = 1.685 (calc).

| Quantity | Value | Tag |
|---|---|---|
| Electrical power per motor at 30.39 gf | 4.80 W, 6.34 g/W | (calc on meas) |
| Current per motor at 3.7 V | 1.30 A | (calc on meas) |
| Bound: momentum-theory exponent 1.5 from the 50 % row | 5.26 W per motor, +9.7 % | (calc on meas) |
| Four motors | 19.18 W | (calc) |
| Avionics from the packs: MaixCAM 1.6 W at 5 V, 1.95 W through the diode and the Matrix regulator; range sensor 0.40 W; XIAO with Wi-Fi off, flow sensor, Matrix logic and ELRS receiver 1.30 W | 3.6 W, band 3.2 to 4.2 W | (est, DEPLOY_CORE.md section 3, FRONTIER section 4) |
| Hover load at the Matrix battery pads | 22.79 W | (calc) |
| Hover current at 3.7 V | 6.16 A, 3.08 A per pack | (calc) |
| Cross-check: ideal (momentum) power of one open 50.8 mm rotor at 0.298 N, air 1.204 kg/m3 | 2.33 W, so 0.49 of the electrical power reaches the air as ideal power (prop figure of merit times motor and ESC efficiency) | (calc) |

The table is for an open prop on the maker's own ESC. The lip-duct guards, the Matrix's ESC and the 1.6 % and 1.0 %
trim differences are not in it. The hover CFD's disk powers (10.41 W and 13.62 W for four disks, two measures) sit 12 %
to 46 % above the open-rotor ideal of 9.33 W (calc), but `cfd.md` limits those values to ratios between airframes, so
they are not used as a power. The motor test (`docs/deploy/MOTOR_TEST.md`) decides the hover power.

## 3. Model

Network, per pack: Battery Equivalent Circuit, then the branch resistance to the shared bus, then the shared path to
the Matrix pads, where the constant-power load draws the hover power at whatever the pad voltage is.

| Element | Value | Tag, source |
|---|---|---|
| Capacity per pack | 1050 mAh | (spec, HobbyRC listing GNB10501S60WHV) |
| Open-circuit voltage against state of charge | Simscape Battery predefined parameterization of the Panasonic (Sanyo) UR18650ZTA, a 4.35 V high-voltage LiCoO2-type cell, 101 points | (spec, MathWorks fit to Panasonic's published discharge curves); its use for the GNB pouch is (est) |
| Pack resistance | 6 mOhm ohmic plus 4 mOhm with 0.2 s | (est, the carrier record's pack model, `sim/electrical/carrier/net/carrier_path.inc`) |
| Per-pack branch, both poles | 12.04 mOhm: lead and A30-F pigtail 4.7 (calc), mated A30 3.2 (est), fuse JFC2410-2200TS 1.88 cold (spec), carrier copper 2.26 (calc) | as listed |
| Shared path | 1.53 mOhm: carrier copper 0.68 (calc), Matrix factory lead 0.85 (est) | |
| Carrier copper with two packs | 2.26 / 2 + 0.68 = 1.81 mOhm, the RELEASE figure 1.82 mOhm both poles | (calc) |
| Temperature | Constant, 25 C, no thermal model | (est) |
| Thresholds | 3.30 V throttle cap and 3.15 V landing, loaded, at the flight controller, each held 2 s | (spec, firmware `companion.h` vbat_cap_v, vbat_land_v, vbat_hold_s) |
| Charge state, 4.35 V | Full, state of charge 1.00 | (spec) |
| Charge state, 4.20 V (TP4056 module) | State of charge 0.90: "only using 90% of its capacity" at 4.2 V | (est, from a published figure, oscarliang.com/lihv-battery; not a test of this pack) |

No resistance, discharge curve or open-circuit curve is published for the GNB pack, and no numeric LiHV 1S pouch model
was found in a readable published form. The UR18650ZTA curve is the only 4.35 V cell in the Simscape Battery catalogue.
Its top 1 % (4.18 to 4.31 V) is a fitting artefact of the loaded curves, so read at 4.20 V it would put a 4.20 V
charge at 99.2 % of capacity; the published 90 % is used instead and the 99.2 % run is reported as a bound. One
measured GNB LiHV figure is published: two GNB 2S 550 mAh LiHV packs gave 558 mAh at 20C to 3.3 V per cell (meas,
oscarliang.com/lihv-battery), which supports using the rated capacity.

Each run starts at the stated charge, holds the load, and stops when the pad voltage reaches 3.05 V. The throttle-cap
and landing times are the first crossings of 3.30 V and 3.15 V plus the 2 s hold. Checks on every run: the charge
drawn by the load against the charge the two cells' states of charge give up (agreement in the last column of
`out_fb/cells_fb_results.csv`).

## 4. Runs (sim)

Minutes to the 3.30 V throttle cap / to the 3.15 V landing, each with the 2 s hold.

| Case | Hover load (W) | 4.35 V charge | 4.20 V charge |
|---|---|---|---|
| Baseline | 22.79 | 20.13 / 20.37 | 17.88 / 18.12 |
| Hover power +10 % | 25.06 | 18.25 / 18.47 | 16.21 / 16.43 |
| Hover power -10 % | 20.51 | 22.43 / 22.69 | 19.92 / 20.18 |
| Pack capacity 90 % (945 mAh) | 22.79 | 18.12 / 18.34 | 16.09 / 16.31 |
| Pack resistance x 2 (20 mOhm) | 22.79 | 19.89 / 20.15 | 17.66 / 17.91 |
| Motor power on the T^1.5 law from the 50 % row | 24.64 | 18.58 / 18.80 | 16.50 / 16.72 |
| Motor power at the 4.2 g/W pass mark | 32.54 | 13.93 / 14.11 | 12.36 / 12.54 |
| 4.20 V read on the catalogue curve (99.2 % charge) | 22.79 | | 19.94 / 20.17 |

Baseline detail (sim):

| Quantity | 4.35 V charge | 4.20 V charge |
|---|---|---|
| Pad voltage at take-off | 4.25 V | 4.02 V |
| Current at take-off, at the throttle cap, at landing | 5.36, 6.94, 7.29 A | 5.67, 6.94, 7.29 A |
| Current per pack at landing | 3.65 A; 18 % of each 20 A fuse (calc) | same |
| State of charge at the throttle cap, at landing | 2.5 %, 1.1 % | 2.5 %, 1.1 % |
| Energy delivered at the pads to landing | 7.74 Wh | 6.88 Wh |
| Charge drawn by the load against the cells' state of charge | agrees to 0.001 % | same |

Hand check of the baseline (calc): 2 x 1.05 Ah x (1.000 - 0.011) x 3.73 V mean pad voltage = 7.74 Wh; 7.74 Wh /
22.79 W = 20.4 min.

## 5. What the model leaves out

- Hover power is held constant through the flight. The motor table is at 3.7 V; ESC and motor efficiency at 3.3 to
  4.25 V, the ducts, trim and control activity are not in it. The motor test measures grams per watt at the hover
  thrust (MOTOR_TEST.md step 2).
- The open-circuit curve is a 18650 LiCoO2-type cell's, not the GNB pouch's; the pack resistance is estimated; the
  4.20 V charge state is a published rule of thumb. A bench discharge of one pair at 6 to 7 A to 3.0 V with the
  voltage logged replaces all three.
- Isothermal at 25 C. Cold packs give less capacity and more sag.
- Climb, follow manoeuvres and bursts draw more than hover; these minutes are hover only, with no take-off, landing or
  reserve deducted. Fresh packs; no ageing.
- Throttle authority near 3.30 V (the companion's 0.85 cap, DEPLOY_CORE section 3) is not part of this study.

## 6. Files

- `sim/cells/cells_fb_inputs.m` every input with its source; `sim/cells/cells_fb_run.m` builds the Simscape model, runs
  the cases and reads the simlog; `sim/cells/+fbload/cpload.ssc` the load component.
- Results: `sim/cells/out_fb/cells_fb_results.csv`, `sim/cells/out_fb/cells_fb_runs.mat` (with the simlog series).
- Figure: `sim/cells/fig_fb/cells_fb_hover.png` and `.pdf`: voltage at the Matrix pads (solid) and at the pack terminals
  (dotted) and state of charge against time, 4.35 V and 4.20 V charge, thresholds dashed.
- Superseded and not used: `sim/cells/cells_data.m` and `sim/cells/old/` (the single 18650 study).
