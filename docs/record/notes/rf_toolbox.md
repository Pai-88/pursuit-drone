# ELRS receiver antenna and link, Antenna Toolbox and Communications Toolbox study

A simulation of the receiver antenna beside the cell, and the link budget that follows from it. Tools: MATLAB R2026a
with Antenna Toolbox 26.1 (method of moments) and Communications Toolbox 26.1 (propagation models and ray tracing).
Model files: `sim/rf_toolbox/`. Nothing is built or measured, and no number here says the link works. The evidence
for the link is the LNK-04 bench test (section 9).
Tags: (spec) published value, (sim) solver result, (calc) arithmetic from stated inputs, (est) assumed here.

Charts in `docs/record/fig/`, each `.pdf` and `.png`: `rf_tb_model` (the geometry), `rf_tb_pattern` (gain against
heading), `rf_tb_match` (match across the band), `rf_tb_margin` (budget against distance), `rf_tb_ray` (ray tracing).

## 1. Summary

For the fitted wire laid along the route drawn in the CAD, at 25 mW:

| Number | Value | Tag |
|---|---|---|
| Change in realized gain from the cell, tail-on | -8.9 dB (nose -0.8, +y side -0.8, -y side -0.3) | (sim) |
| Largest change from the cell at any heading; mean over heading | -13.6 dB at 160 deg; -2.6 dB | (sim) |
| Worst realized gain toward the pilot | -14.4 dBi at 158 deg, 22 deg off the tail toward +y | (sim) |
| Worst margin at 10 m: obstructed path, person between, worst heading | 15.4 dB, which is 2.6 dB above its 12.8 dB fade allowance | (calc on sim gains) |
| Margin at 10 m, line of sight, radio upright, worst heading | 36.1 dB | (calc on sim gains) |
| Worst margin at 10 m if the wire is stood up, clear of the cell | 23.4 dB, 8.0 dB better | (calc on sim gains) |

The worst case keeps its fade allowance out to about 12 m at 25 mW and about 19 m at 100 mW (calc).

## 2. What the receiver antenna is

The CAD (`cad/frame_b/params.json`, `elrs_ant`) and `docs/BUILD.md` assume a U.FL pigtail: 45.3 mm of coax from the
board and a 31 mm element, 76.3 mm in all. The published evidence points to something else on this board:

- BetaFPV's listing of the Matrix 1S P1 HD, a sibling board, gives the receiver antenna as a 31 mm copper wire (spec).
  The text was read from a search extract; the page itself refused the fetch (HTTP 429).
- A retailer's package list for the Matrix 1S 4IN1 names no antenna at all (spec).
- Owners of the Matrix 4IN1 describe an enamelled single wire and warn against sandwiching it between boards
  (IntoFPV thread, April 2026; anecdotal).

No source states the antenna of the plain 4IN1 outright, so the study takes a 31 mm enamelled wire soldered to the
board as the fitted antenna (est), and keeps the drawn pigtail as a comparison case. A 31 mm wire cannot follow a
76.3 mm route: laid along it, the wire ends at about y -38 mm, just past the -y end stop, under the end of the cell.
Read the real board on arrival; this is the first thing that could change the study.

## 3. Method

1. Antenna (`rf_tb_mesh.m`, `rf_tb_antenna.m`). Antenna Toolbox method of moments (`customAntennaStl`, the mesh written
   by the script). Metal parts: the wire as a flat strip of width 4a, the standard equivalent of a round wire of radius
   a; the flight board as a perfectly conducting sheet; the cell as a closed perfectly conducting cylinder, floating.
   The feed is a voltage gap where the wire leaves the board's -y edge. Solved at 2.44 GHz and from 2.30 to 2.60 GHz,
   with and without the cell. Realized gain is the solver's gain less the mismatch into 50 ohm.
2. Three antenna cases: the wire on the drawn route (the baseline), the same wire stood up at the pad and leaning
   15 deg away from the cell, and the pigtail exactly as drawn.
3. Budget (`rf_tb_link.m`, `rf_tb_worst.m`). Received power = radio output + radio antenna gain + realized receiver
   gain - path loss - body loss, using the toolbox's free-space and close-in models. Four scenarios, section 6.
   Headings: nose-on, both side-ons, tail-on, and the worst of all 360 deg.
4. Ray tracing (`rf_tb_ray.m`). It runs headless on this Mac. Shooting and bouncing rays, 3 reflections, with the
   solved antenna on the receiver site and a vertical dipole on the transmitter site, so pattern and polarisation
   apply ray by ray. The 6 x 5 x 2.6 m room holds the 2 and 5 m paths; 10 and 20 m do not fit, so they run in a
   24 x 5 x 2.6 m hall of the same construction. Walls plasterboard, then concrete. 25 aircraft positions 6 cm apart
   sample the fading, and each ray is re-phased to the 80 ELRS channels from its length.

## 4. Inputs

| Quantity | Value | Tag | Source |
|---|---|---|---|
| Frequency | 2.44 GHz; band 2400.4 to 2479.4 MHz, 80 channels | (spec) | ExpressLRS 3.4.3, `FHSS.cpp` |
| D500 sensitivity | -104 dBm | (spec) | ExpressLRS signal-health page; 3.4.3 `common.cpp`, `RATE_DVDA_500HZ` |
| Radio output | 25 and 100 mW (14 and 20 dBm) | (spec) | `docs/record/notes/rf.md` |
| Radio antenna | -2 dBi, -5 dBi on obstructed paths; vertical | (est) | rf.md; no figure published |
| Wire | 31 mm long | (spec) sibling board, (est) for the 4IN1 | Section 2 |
| Wire diameter | 0.30 mm | (est) | Not published; varied in section 8 |
| Feed position | x 13.5 mm on the board's -y edge | (est) | x of the drawn connector, `params.json` |
| Board | 29.5 mm square, mid-plane z 5.1 mm | (est) | `params.json`, MEASURE entry |
| Cell | 18.6 x 65.2 mm, axis along y at x 0, y 3.5, z 24.4 mm | (spec) size, (calc) position | `params.json`; `cad/frame_b/out/checks.json` |
| Heights | Aircraft 0.8 m, radio 1.2 m | (spec), (est) | FRONTIER_2026-11-21 section 2.4 |
| Receiver port | 50 ohm | (est) | The board's matching is not published |
| One person in the path | 10 dB | (spec) | Januszkiewicz 2018, 2.4 GHz: 9.5 dB simulated, 10 dB measured, median |
| Body close to an antenna | up to 21 dB | (spec) | Same paper, FDTD; used only in section 6 as a bound |
| Path loss | Free space; close-in, exponent 3.0 | (spec) exponent | ITU-R P.1238-10 office coefficient, as cited in rf.md |
| Fade allowance | 10 dB line of sight; 12.8 dB obstructed | (est), (calc) | rf.md section 2 |

## 5. Checks on the model

- Mesh and solver path: a half-wave strip dipole through this study's mesh gives 70.3 - j5.4 ohm and 2.10 dBi; the
  toolbox's catalog dipole gives 70.2 - j5.1 ohm and 2.10 dBi (sim).
- Mesh convergence, study case, 1020 to 3753 triangles: impedance 37.2 + j70.9 to 38.1 + j68.1 ohm; gain at the four
  headings moves by 0.05 dB or less (sim).
- Second mesher (`customAntennaGeometry`, a straight wire off the board edge): 107.5 + j72.7 ohm and -0.24 dBi against
  107.5 + j73.1 ohm and -0.24 dBi here (sim). This agreement is at its 2.5 mm mesh only. On its 1.25 to 2.0 mm meshes
  that mesher's feed returned about 0 + j2 to j4 ohm, an invalid impedance, while its gain stayed within 0.1 dB.
- Polarised line-of-sight ray against Friis with the solved vertical gain, run once during set-up on the study mesh:
  -46.62 dBm both (sim, calc). That one check is not in `rf_tb_validate.m`.
- The script's ray sum against the toolbox's `sigstrength`: within 0.01 dB at every point compared (sim).
- The toolbox's close-in model adds a term whose mean is Sigma - 5.52 dB, so it is a bias and not a spread. Sigma is
  set to 5.5171 to cancel it, and the output is checked against FSPL(1 m) + 30 log10(d) to 0.01 dB (calc).

## 6. Results: antenna and budget

Gain toward the pilot at the 10 m elevation of 2.3 deg, in the order nose / +y side / -y side / tail (sim):

| Case | Z at 2.44 GHz (ohm) | Mismatch (dB) | Peak (dBi) | Realized gain, any polarisation (dBi) | Realized gain, vertical (dBi) | Worst of 360 deg (dBi) |
|---|---|---|---|---|---|---|
| Wire, drawn route, no cell | 67.7 + j43.6 | 0.66 | 2.3 | -0.6 / -7.0 / -6.8 / 0.9 | -25.0 / -27.4 / -24.1 / -32.4 | -11.1 at 110 deg |
| **Wire, drawn route, cell** | 37.2 + j70.9 | 2.30 | 5.8 | -1.4 / -7.7 / -7.0 / -7.9 | -16.6 / -18.0 / -16.2 / -19.0 | **-14.4 at 158 deg** |
| Wire stood up, no cell | 77.4 + j67.4 | 1.28 | 1.9 | -2.5 / -0.8 / -1.9 / -1.7 | -5.0 / -4.4 / -4.9 / -4.4 | -4.9 at -42 deg |
| Wire stood up, cell | 44.1 + j81.9 | 2.47 | 2.7 | -3.8 / -1.5 / -2.8 / -4.1 | -8.6 / -4.6 / -6.0 / -4.7 | -6.4 at -46 deg |
| Pigtail as drawn, no cell | 62.0 - j180.7 | 5.62 | 4.1 | -13.6 / -10.3 / -10.0 / -11.2 | -28.2 / -25.8 / -28.2 / -34.5 | -24.1 at -66 deg |
| Pigtail as drawn, cell | 35.5 - j174.7 | 7.27 | 5.4 | -9.0 / -11.4 / -11.2 / -11.8 | -22.0 / -24.4 / -24.8 / -29.4 | -23.1 at 110 deg |

What the cell does to the wire on the drawn route (sim):

- It acts as a reflector above the wire and turns the peak toward the floor (5.8 dBi at 80 deg below the horizon).
- It detunes the wire: mismatch goes from 0.66 to 2.30 dB.
- It costs 8.9 dB tail-on and up to 13.6 dB near 160 deg; nose and sides change by less than 1 dB.
- A horizontal wire has almost no vertical polarisation, so an upright radio sees -16 to -19 dBi. The cell raises the
  vertical part by 8 to 13 dB at the four headings, by scattering. These low vertical values depend most on the parts
  left out of the model (section 10).

Received power / margin above -104 dBm, wire on the drawn route with the cell, 25 mW; add 6.0 dB for 100 mW (calc on
sim gains). "Upright" uses the vertical gain. "Obstructed" uses exponent 3.0, the -5 dBi radio antenna and the
any-polarisation gain less 3.01 dB for a mixed polarisation (est).

| d (m) | Heading | Line of sight, upright (dBm / dB) | Upright, person between (dBm / dB) | Obstructed, person between (dBm / dB) |
|---|---|---|---|---|
| 2 | nose-on | -48.3 / 55.7 | -58.3 / 45.7 | -55.8 / 48.2 |
| 2 | side-on +y | -56.5 / 47.5 | -66.5 / 37.5 | -61.1 / 42.9 |
| 2 | side-on -y | -44.9 / 59.1 | -54.9 / 49.1 | -59.1 / 44.9 |
| 2 | tail-on | -57.9 / 46.1 | -67.9 / 36.1 | -62.9 / 41.1 |
| 2 | worst of 360 deg | -58.6 / 45.4 | -68.6 / 35.4 | -66.3 / 37.7 |
| 5 | nose-on | -58.1 / 45.9 | -68.1 / 35.9 | -66.8 / 37.2 |
| 5 | side-on +y | -60.9 / 43.1 | -70.9 / 33.1 | -72.9 / 31.1 |
| 5 | side-on -y | -56.5 / 47.5 | -66.5 / 37.5 | -72.0 / 32.0 |
| 5 | tail-on | -62.1 / 41.9 | -72.1 / 31.9 | -73.6 / 30.4 |
| 5 | worst of 360 deg | -62.5 / 41.5 | -72.5 / 31.5 | -79.3 / 24.7 |
| 10 | nose-on | -64.8 / 39.2 | -74.8 / 29.2 | -75.6 / 28.4 |
| 10 | side-on +y | -66.2 / 37.8 | -76.2 / 27.8 | -82.0 / 22.0 |
| 10 | side-on -y | -64.4 / 39.6 | -74.4 / 29.6 | -81.3 / 22.7 |
| 10 | tail-on | -67.2 / 36.8 | -77.2 / 26.8 | -82.2 / 21.9 |
| 10 | **worst of 360 deg** | -67.9 / 36.1 | -77.9 / 26.1 | **-88.6 / 15.4** |
| 20 | nose-on | -71.2 / 32.8 | -81.2 / 22.8 | -84.5 / 19.6 |
| 20 | side-on +y | -71.9 / 32.1 | -81.9 / 22.1 | -91.0 / 13.0 |
| 20 | side-on -y | -71.6 / 32.4 | -81.6 / 22.4 | -90.4 / 13.6 |
| 20 | tail-on | -72.8 / 31.2 | -82.8 / 21.2 | -90.9 / 13.1 |
| 20 | worst of 360 deg | -74.3 / 29.7 | -84.3 / 19.7 | -97.7 / 6.3 |

Hand check of the worst row, 10 m (calc): 14 - 5 + (-14.40 - 3.01) - 70.20 - 10 = -88.61 dBm; -88.61 + 104 = 15.39 dB;
15.39 - 12.8 = 2.59 dB. At 20 m the same stack is 6.5 dB short of its allowance at 25 mW and 0.5 dB short at 100 mW.
With the 21 dB close-body figure in place of 10 dB, the 10 m margin falls to 4.4 dB (calc).

Worst of 360 deg at 10 m, margin in dB; the last column's bracket is what remains after the 12.8 dB allowance (calc on
sim gains):

| Antenna | Output | Line of sight, matched | Line of sight, upright | Upright, person | Obstructed, person (left) |
|---|---|---|---|---|---|
| Wire, drawn route, cell | 25 mW | 41.4 | 36.1 | 26.1 | 15.4 (2.6) |
| Wire, drawn route, cell | 100 mW | 47.4 | 42.1 | 32.1 | 21.4 (8.6) |
| Wire stood up, cell | 25 mW | 49.4 | 47.2 | 37.2 | 23.4 (10.6) |
| Wire stood up, cell | 100 mW | 55.4 | 53.2 | 43.2 | 29.4 (16.6) |

Against the hand calculation of rf.md: its case B at 10 m and 25 mW reads 18.25 dB of margin and 5.45 dB after the
allowance. The solved antenna at its worst heading gives 15.4 and 2.6 dB, 2.9 dB lower (calc). The 100 mW rows need the
EU_CE_2400 listen-before-talk domain on both ends at D500 (rf.md, finding 3).

## 7. Results: ray tracing

Wire on the drawn route with the cell, 25 mW, radio upright. Margin in dB at the 10th percentile over 25 positions and
80 channels, the lower of the two wall materials, open path / person on the direct ray (sim). The last column is the
share of the 80 channels above sensitivity at the single worst position and heading, with the pessimistic -5 dBi radio
antenna, open / person.

| d (m) | Nose | +y side | -y side | Tail | 158 deg | 42 deg | Channels above sensitivity (%) |
|---|---|---|---|---|---|---|---|
| 2 | 50 / 36 | 41 / 34 | 56 / 42 | 36 / 31 | 39 / 32 | 43 / 32 | 100 / 99 |
| 5 | 40 / 29 | 34 / 26 | 40 / 30 | 32 / 28 | 31 / 27 | 34 / 29 | 99 / 96 |
| 10 | 34 / 33 | 31 / 31 | 31 / 28 | 33 / 28 | 34 / 27 | 31 / 26 | 99 / 94 |
| 20 | 20 / 25 | 24 / 25 | 19 / 25 | 26 / 23 | 27 / 25 | 22 / 22 | 98 / 98 |

- In a room the reflections fill much of the polarisation null: the 10th-percentile margin at 10 m is 31 to 35 dB on
  the headings LNK-04 names (sim).
- Individual channels at individual positions still fade deeply, to within a few dB of sensitivity or below it. The
  lowest 10 m figure is 94 % (75 of 80 channels) at 42 deg with a person on the direct ray and plasterboard walls (sim).
  That is a proxy and not a link quality: D500 sends each packet twice, and the study has no receiver model.
- The stood-up wire at the four named headings, 10 m, plasterboard: 43 dB open and 38 dB with a person, 100 % of
  channels (sim).

## 8. Sensitivity

One input changed at a time on the wire on the drawn route. The gain columns take the worst of the four named headings
at the 10 m elevation; frequency stands in for detuning by the PLA frame and the enamel, which are not modelled (sim).

| Change | Mismatch, no cell / cell (dB) | Worst realized (dBi) | Worst vertical (dBi) | Cell effect, tail (dB) |
|---|---|---|---|---|
| Baseline | 0.66 / 2.30 | -7.9 | -19.0 | -8.9 |
| Wire 0.2 mm | 0.69 / 2.37 | -8.0 | -19.1 | -8.9 |
| Wire 0.5 mm | 0.62 / 2.23 | -7.8 | -18.8 | -8.8 |
| Wire 29 mm | 0.15 / 1.18 | -7.0 | -18.4 | -8.4 |
| Wire 33 mm | 1.36 / 3.44 | -9.3 | -19.7 | -9.2 |
| Board 27.5 mm | 0.74 / 2.47 | -8.5 | -18.7 | -9.3 |
| Board 31.5 mm | 0.45 / 1.86 | -7.5 | -19.2 | -8.3 |
| Feed at x 9.5 mm | 0.10 / 1.11 | -6.9 | -18.5 | -8.3 |
| Frequency -3 % | 0.31 / 1.69 | -8.0 | -18.3 | -9.2 |
| Frequency +3 % | 1.05 / 2.87 | -8.5 | -19.6 | -8.5 |

The tail-on loss from the cell stays between 8.3 and 9.3 dB across these changes. The route of the wire matters far
more than any of them: standing it up moves the worst heading by 8.0 dB (section 6).

## 9. What this means for LNK-04, and the bench test that settles it

LNK-04 asks for uplink link quality of 95 % or more at 10 m, nose-on and side-on, with the MaixCAM running and every
Wi-Fi radio off.

1. On those headings the model leaves 37.8 to 39.6 dB in line of sight with the radio upright (calc on sim gains) and
   31 to 35 dB at the 10th percentile in the traced room (sim). The study predicts no shortfall there. It does not
   show a pass, and LNK-04 stays open until it is read on the bench.
2. LNK-04's headings miss the worst ones. On the drawn route the worst heading is 158 deg, near the tail, which the
   test does not visit, and the thin case is an obstructed path with a person between.
3. Bench test, before props, cell fitted, at the power and domain that will be flown:
   - Look at the board first. If its antenna is a soldered wire, the U.FL steps of BUILD.md and the `elrs_ant` route do
     not apply, and the wire's real pad and length replace the assumed ones here.
   - At 10 m, radio upright, read AUX11 at 12 headings 30 deg apart, holding each for 10 s. Pass: 1961 us or more
     (95 %) at every heading, not only nose-on and side-on.
   - Repeat at the lowest heading with a person standing between, and once with the radio laid flat.
4. If the wire can be routed freely, stand it up and away from the cell before that test. The model's worst margin at
   10 m rises from 15.4 to 23.4 dB (calc on sim gains). This position is not checked against the CAD: its tip is about
   2.2 mm in plan from a guard's outer wall (calc), it needs a clip, and it sits in the air drawn into the rotors.

## 10. Limits

- The fitted antenna, its pad and its path are inferred (section 2). None has been read from the real board.
- Metal in the model is the wire, one board sheet and the cell. Motors, ESC and battery leads, the XT30 and fuse, XIAO,
  MaixCAM, camera and range sensors are left out. The cell floats, with no RF path through its negative lead. Any of
  these can move the pattern by several dB and will change the deep vertical-polarisation values most.
- The PLA frame, canopy, enamel and cell wrap are left out; section 8 brackets their detuning by +/- 3 % (est).
- The board's matching network is unknown, so the mismatch figures assume a plain 50 ohm port.
- The LiteRadio 3's antenna is an assumed vertical dipole scaled to -2 or -5 dBi. Its real pattern, polarisation and
  the pilot's hand are not modelled.
- The aircraft is level. A follow tilt of up to 12 deg moves the pilot's direction on the pattern and is not swept.
- The rooms are empty smooth boxes with specular reflections, no furniture, diffraction or scattering. Re-phasing to
  the channels holds pattern and reflection coefficients at 2.44 GHz.
- A person is a flat 10 dB on the direct ray or the path, from one published study, and not a body model.
- -104 dBm is ExpressLRS's lowest theoretical signal, not a 95 % link-quality point, and no receiver, interference or
  MaixCAM emission is modelled. SIM-10's "MaixCAM running" is therefore not answered here.

## 11. Files

- `sim/rf_toolbox/rf_tb_run_all.m` runs everything, in one MATLAB session with no parallel pool.
- Scripts: `rf_tb_inputs.m`, `rf_tb_mesh.m`, `rf_tb_load.m`, `rf_tb_validate.m`, `rf_tb_antenna.m`,
  `rf_tb_cell_effect.m`, `rf_tb_link.m`, `rf_tb_ray.m`, `rf_tb_worst.m`, `rf_tb_sens.m`, `rf_tb_figs.m`.
- Models: `sim/rf_toolbox/model/` (antenna meshes, room and hall as STL).
- Results: `sim/rf_toolbox/results/` (`rf_tb_gains.csv`, `rf_tb_cell_effect.csv`, `rf_tb_budget.csv`, `rf_tb_worst.csv`,
  `rf_tb_ray.csv`, `rf_tb_ray_worst.csv`, `rf_tb_sens.csv`).

Sources (retailer and forum links are for traceability and stay out of the record's PDF).
ExpressLRS signal health: https://www.expresslrs.org/info/signal-health/. ExpressLRS 3.4.3:
https://github.com/ExpressLRS/ExpressLRS/blob/3.4.3/src/src/common.cpp. BetaFPV Matrix 1S P1 HD:
https://betafpv.com/products/matrix-1s-brushless-flight-controller-aio-p1-hd-vtx. Matrix 1S 4IN1 package list:
https://www.mepsking.shop/betafpv-matrix-1s-brushless-flight-controller-3-in-1.html. IntoFPV thread:
https://intofpv.com/archive/index.php/thread-29782.html. L. Januszkiewicz, "Analysis of Human Body Shadowing Effect on
Wireless Sensor Networks Operating in the 2.4 GHz Band", Sensors 18(10), 3412, 2018, https://doi.org/10.3390/s18103412.
ITU-R P.1238-10, as cited in `docs/record/notes/rf.md`; not re-read here.
