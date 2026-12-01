# Thermal model: 18650 cell, PLA saddle, PLA canopy

Lumped thermal network of the Molicel P30B cell on its printed saddles under the clip-on canopy (frame B v3.3),
solved in MATLAB for a full flight. Simulation only: nothing here is built or measured, and most coefficients are
estimates. Design-record summary: `docs/record/notes/thermal.md`. Charts: `docs/record/fig/sim_th_cell_temperature`
and `sim_th_sensitivity` (PDF and PNG).

Tags: (sim) result of this model, (spec) data sheet or CAD value, (calc) derived by the formula given, (est) estimate.

## 1. Run

```bash
/Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/thermal/run_thermal.m')"
```

From the repository root, about 30 s, no display needed. Base MATLAB only (ode15s, ode45, integral, fzero). The run
stops with an error if the energy balance or the hand bracket fails. It reads `cad/frame_b/params.json` and
`cad/frame_b/out/checks_canopy.json`; run it again after the canopy CAD changes.

| Output | Content |
|---|---|
| `docs/record/fig/sim_th_cell_temperature.pdf`, `.png` | cell surface temperature against time, four cases, three bounds, limits |
| `docs/record/fig/sim_th_sensitivity.pdf`, `.png` | peak against the two strongest coefficients; one-at-a-time swings |
| `out/summary.csv` | peaks, margins, checks for every case and bound |
| `out/cell_temperature.csv` | time series every 30 s (cell, saddle, hottest shell strip, gusset tip, bay air) |
| `out/sensitivity.csv`, `out/sweep.csv` | one-at-a-time swings; two-parameter sweep |
| `out/design_changes.csv`, `out/no_canopy.csv`, `out/room_limit.csv` | design changes; flights without the canopy; hottest room that keeps the limits |
| `out/gate_trace.csv`, `out/heat_paths.csv`, `out/crosscheck.csv` | predicted bench trace; where the heat goes; free-air cross-check |

## 2. Files

| File | Role |
|---|---|
| `run_thermal.m` | all cases, checks, sensitivity, design changes, tables, charts |
| `th_params.m` | every parameter as [best nominal worst] with its basis |
| `th_geometry.m` | canopy section, gaps and areas rebuilt from the CAD parameters |
| `th_network.m` | nodes, heat capacities, links |
| `th_run.m` | time integration (ode15s), energy bookkeeping, peaks |
| `th_cases.m` | load schedules |
| `p30b_polarisation.m`, `p30b_curves.csv` | cell heat from the digitised data sheet discharge curves |
| `th_crosscheck.m` | bare cell in still air against published 23 to 30 A tests |
| `th_fig_cell_temperature.m`, `th_fig_sensitivity.m`, `th_export.m` | charts, using `tools/figures/pf_*.m` |

## 3. Model

Nodes: cell (one lump, reported as the can surface); canopy shell in 22 strips from skirt to ridge, both sides lumped;
canopy ends (domes); air under the canopy (bay air); saddle contact zone; frame core plate. Boundaries: room air and
surroundings; the flight board at room temperature plus a fixed rise.

The shell is cut into strips because a 0.6 mm PLA wall spreads heat sideways over about 1.3 mm only
(sqrt(k t / h), calc); one isothermal shell node would overstate the cooling. Twice as many strips move the nominal
peak by 0.03 K (sim).

| Path | Formula | Basis |
|---|---|---|
| Cell to shell strip | still-air conduction k_air A / gap over the local gap (0.3 mm at the cell equator, 1.5 mm at the roof tangent, 4.7 mm under the ridge), plus radiation between two grey surfaces | gaps (calc) from `params.json`; Rayleigh number of the gaps is far under 1708, so no convection cell |
| Shell strip to room | h_out A plus radiation eps sigma A (T^4 - T_room^4); h_rest with the rotors stopped | h_out (est), range not one number |
| Strip to strip | k_pla t L / spacing | (calc) |
| Cell to room through the strap notches | f_notch h_out A_window plus radiation; 10.6 mm wide windows in both flanks | window (spec, CAD), f_notch (est) |
| Cell ends to domes, domes to room and to bay air | still-air gap 6.8 mm (area-weighted harmonic mean, calc) plus radiation | (calc) |
| Cell underside to bay air; bay air to room | h_bay A; rho cp Vdot | h_bay, Vdot (est); worst case Vdot = 0 ("sealed") |
| Cell underside to board and to plate | still-air gap (3.0 mm est, 8.95 mm calc) plus radiation | board temperature (est) |
| Cell to saddle contact zone | wrap 0.08 mm, Kapton 0.06 mm, fish paper 0.25 mm, dry contact 1000 W/(m2 K), half of the 38 mm2 arc in contact: 4.7 mW/K | (calc on est layers) |
| Saddle to bay air and to plate | fin sqrt(h P k A) tanh(m L); k A / L | (calc) |

Heat sources: cell I^2 (kR R(Q) + R_con), R(Q) from section 5; half of the status light power in the cell and half in
the two ridge strips; optional sun on the roof. Gusset tips are not a node: the PLA at a tip is taken as
T_cell - 0.15 (T_cell - T_roof wall) (calc on est contact size).

Load cases (`th_cases.m`): 7 A for 22 min; 8.4 A for 18 min; 7 A for 22 min with a 2 s burst at 24 A every 2 min
(ten); two 7 A flights with 10 min on the ground between them, the warm cell left in until a fresh cell at room
temperature goes in. Every case ends with 10 min on the ground in still air.

## 4. Parameters

| Parameter | Best | Nominal | Worst | Tag | Basis |
|---|---|---|---|---|---|
| Room temperature, C | 20 | 25 | 30 | (est) | worst is the 30 C room of the brief |
| Cell mass, g | 47.0 | 46.0 | 45.2 | (spec), (est) | 47 g max [1]; 45.2 g measured [4]; nominal between |
| Cell specific heat, J/(g K) | 1.04 | 0.93 | 0.83 | (spec) | 0.96 and 1.04 on a Sony US-18650 [6]; 0.83 for NCA cells [7] |
| Cell resistance multiplier kR | 0.85 | 1.00 | 1.50 | (est) | on R(Q) of section 5; 0.85 for a warm, low cell (15.39 mOhm lowest [3] against 17 typical [1]); 1.5 for age, spread, reversible heat, reading error |
| Tabs, leads, connector share R_con, mOhm | 4.4 | 6.6 | 11.0 | (calc), (est) | nominal: tabs 2 x 15 mm of 8 x 0.2 mm nickel, 0.096 uOhm m [12], x 1.12 at 45 C = 2.0; welds 0.2 (est); 106 mm of 20 AWG under the canopy at 36.6 mOhm/m = 3.9; XT30 2 x 1.2 mOhm [11], 20 % reaching the cell = 0.5. Worst: XT30 at the BUILD.md limit of 30 mV per pole |
| Outside convection h_out, W/(m2 K) | 30 | 18 | 8 | (est) | four point sinks of 0.015 m3/s (momentum theory, 27 g per rotor, 50.8 mm disk): 0.5 m/s at mid-flank, 2.4 m/s at the canopy ends; Hilpert on a 20.4 mm body: 16, 22, 33 W/(m2 K) at 0.5, 1, 2.4 m/s; 8 is near still air |
| Outside convection, rotors stopped, W/(m2 K) | 7 | 6 | 5 | (est) | natural convection on a 20 mm body |
| Notch window factor f_notch | 0.9 | 0.75 | 0.5 | (est) | recessed cell surface behind the open strap notches |
| Emissivity, wrap and PLA | 0.95 | 0.90 | 0.80 | (est) | non-metallic surfaces |
| Bay convection h_bay, W/(m2 K) | 15 | 8 | 3 | (est) | 3 with the rotors stopped |
| Bay air exchange Vdot, cm3/s | 100 | 20 | 0 | (est) | 10, 5, 0 with the rotors stopped |
| Board temperature over room, K | 15 | 30 | 45 | (est) | not modelled; decays with 180 s after landing |
| Status light power, W | 0.05 | 0.12 | 0.26 | (spec), (est) | cap 60 mA at 4.3 V (DEPLOY_CORE.md section 9) |
| Flank clearance, mm | 0.15 | 0.30 | 0.50 | (spec), (est) | CAD 0.30 (`canopy_clear`); print and fit tolerance |
| Air | k 0.0265 W/(m K), rho 1.16 kg/m3, cp 1007 J/(kg K) | | | (spec) | standard air tables, 35 C |
| PLA | k 0.13 W/(m K), cp 1.4 J/(g K), canopy 3.82 g | | | (est), (spec) | literature ranges 0.11 to 0.20 and 1.2 to 1.8; mass from `checks_canopy.json` |
| Geometry | cell 18.6 x 65.2 mm, wall 0.6 mm, roof 45 deg, skirt z 11.0, saddles 14 x 1.2 mm wrapping 3.2 mm | | | (spec) | `cad/frame_b/params.json`, `frame.py` |

## 5. Cell heat from the data sheet curves

`p30b_curves.csv` holds the voltages read from the "Discharge Rate Characteristics" chart of the product data sheet
[1] (23 C ambient, CC to 2.5 V; 0.6, 1.5, 3, 10, 20, 30 A) by pixel digitisation of the chart image, 1 px = 6.3 mV and
7.3 mAh, on a 100 mAh grid. Four 30 A points hidden by the legend are interpolated; the 30 A curve stops at 2422 mAh,
3.00 V.

- Open-circuit voltage = 0.6 A curve + 15 mV: up to 2500 mAh the 0.6 A and 3 A curves lie 23 to 28 mOhm apart
  (mean 24.7), and 0.6 A x 24.7 mOhm = 15 mV (calc).
- R(Q) = (V_oc - V_7A) / 7 A, with V_7A interpolated between the 3 A and 10 A curves (calc). Result: 19.7 mOhm at the
  start, 21.0 at 400 mAh, 19.4 at 1500 mAh, 15.6 at 2300 mAh, 18.4 at 2700 mAh; mean 18.6 mOhm over the first
  2570 mAh. The data sheet figure is 17 mOhm DC at 50 % SOC [1].
- The same R(Q) is used at 8.4 A (the interpolation there gives 2 to 10 % less) and for the 24 A bursts.
- The data sheet cell warmed itself during those tests, so R(Q) contains part of the fall of resistance with
  temperature. That fall is large: on the temperature chart (2.8 A [2]) the 45 C curve lies about 25 mV and the
  60 C curve about 45 mV above the 23 C curve at 900 mAh, that is 9 and 16 mOhm less (read from the chart,
  +-6 mV). No further credit is taken, which is conservative for a cell hotter than in the data sheet test.
- Reversible (entropic) heat is not modelled; it is inside the kR range.

## 6. Data sheet values and sources

| Ref | Value | Source |
|---|---|---|
| [1] | P30B: 3000 mAh typ, 2900 min; 3.6 V; discharge cut-off 2.5 V; continuous discharge 30 A with 80 C cut-off; temperature, charge 0 to 60 C, discharge -40 to 60 C; impedance AC 8 mOhm (30 % SOC), DC 17 mOhm (50 % SOC); 18.6 x 65.2 mm max; 47 g max; version 1.0 | https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf |
| [2] | P30B cell specification INR18650P30B-01 rev 0.2 (2023-10-12, tentative; distributor copy): cell surface limit 0 to 70 C on charge, -40 to 80 C on discharge, cut-off at 80 C suggested; operating temperature as [1]; temperature discharge capacity specified at 2.8 A; 18.44 x 65.05 mm, 48.0 g max; cell to be kept away from heat sources, a non-conducting barrier between cell and board recommended | https://www.dnkpower.com/wp-content/uploads/2025/04/Molicel-INR18650P30B.pdf |
| [3] | P30B product page: lowest DCIR 15.39 mOhm, maximum discharge 36 A | https://www.molicel.com/inr-18650-p30b/ |
| [4] | Batemo cell explorer, measured: 45.2 g; 2.90 Ah at C/10 and 25 C; 22.8 A sustained to 2.5 V or 80 C surface; 79.8 C at 123 W; cooling of the tests not stated | https://www.batemo.com/products/batemo-cell-explorer/molicel-inr18650-p30b/ |
| [5] | Tester's 30 A retest: about 78 C at 30 A down to 2.5 V. Search-result summary only, the page could not be read | https://www.e-cigarette-forum.com/threads/bench-retest-results-molicel-p30b-30a-3000mah-18650.989151 |
| [6] | Maleki et al., J. Electrochem. Soc. 146 (3), 1999, DOI 10.1149/1.1391704: Sony US-18650 heat capacity 0.96 +- 0.02 J/(g K) at 2.75 V and 1.04 +- 0.02 at 3.75 V | https://www.osti.gov/biblio/345380 |
| [7] | Compilation: cells 800 to 1100 J/(kg K); NCA 830, NMC 1040, LFP 1130 | https://www.batterydesign.net/specific-heat-capacity-of-lithium-ion-cells/ |
| [8] | Bambu PLA Basic TDS V2.0: heat deflection 54 C at 1.8 MPa and 57 C at 0.45 MPa (ISO 75); Vicat softening 57 C (ISO 306); glass transition 60 C (DSC); melting 160 C; density 1.24 g/cm3; specimens annealed 8 h at 55 C | https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf |
| [9] | Bambu PETG Basic TDS V2.0 (reseller copy): heat deflection 65 C at 1.8 MPa, 69 C at 0.45 MPa; Vicat 78 C; glass transition 68 C | https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330 |
| [10] | Bambu ASA TDS V2.0 (reseller copy): heat deflection 92 C at 1.8 MPa, 100 C at 0.45 MPa; Vicat 106 C | https://www.additive-x.com/shop/mpattachments/file/viewonline/id/612/product_id/2399 |
| [11] | Amass XT30U: contact resistance 1.2 mOhm or less (reseller manual); XT30UPB-F30.G.Y: 0.65 mOhm, 15 A (distributor table) | https://www.rotorama.com/assets/docs/b44c1efac18d74bc06d6cbcc02bbcd47/45426-1/manual-xt30u-en.pdf and https://www.lcsc.com/product-detail/C108769.html |
| [12] | Nickel 200: resistivity 0.096 uOhm m at 20 C, 0.130 at 100 C | https://www.specialmetals.com/documents/technical-bulletins/nickel-200.pdf |

All read on 2026-11-21 except [5]. No published temperature log of a P30B at 5 to 10 A was found. The data sheet
PDFs are not stored in the repository (rule in `.gitignore`); `docs/vendor/SOURCES.md` has not been updated with
these entries.

## 7. Checks built into the run

| Check | Result |
|---|---|
| Energy balance: heat made = heat stored + heat to the room, every case and bound | closes to 1e-12 % on the solver's own energy states and to 0.03 % by trapezium from the 1 s output (limit 1 %) |
| Hand bracket at the first landing: bare cell in the same flow < simulation < adiabatic | nominal hover: 11.4 K < 20.8 K < 38.1 K; holds in all 12 runs |
| Adiabatic bound by hand, 7 A for 22 min, nominal: 49 A2 x (17 + 6.6) mOhm x 1320 s = 1526 J; 46 g x 0.93 J/(g K) = 42.8 J/K | 35.7 K (calc); with R(Q) in place of 17 mOhm, 38.1 K |
| Strip count doubled | nominal peak moves by 0.03 K |
| Free-air cross-check (`th_crosscheck.m`), bare cell in still air | 30 A to the end of the data sheet curve: 83 C against the 80 C cut-off [1]; 22.8 A: 74 C against 80 C [4]; 30 A to 2700 mAh: 86 C against about 78 C [5]. Within about 15 % of the rise; cooling of the published tests unknown |

## 8. Limits of the model

1. Every convection coefficient is an estimate. The air inside the canopy is treated as still (conduction and
   radiation only) apart from the bay-air exchange; a through-flow along the roof voids is not modelled.
2. One node for the cell: with a radial conductivity of 0.2 to 1 W/(m K) (est) the core is 1 to 6 K above the can
   at the end of a flight (calc, q r^2 / 4k for 0.9 W), not shown.
3. The flight board is a boundary with an assumed temperature; its own heating is not assessed.
4. The return lead from the far end of the cell is not drawn in the build documents; 70 mm of 20 AWG under the
   canopy is assumed. `sim/electrical/q5_battery_path.cir` carries 100 mm of 20 AWG in total and no return run.
5. Lead temperature is not a node. By hand, a 1.8 mm silicone lead at 7 to 8.4 A sits 14 to 21 K above its
   surroundings in still air (calc, 1.8 to 2.6 W/m over h = 22 W/(m2 K), est).
6. Sunlight is outside the base cases; one row of `out/design_changes.csv` shows 800 W/m2 on the roof.
7. PLA limits are the data sheet values on annealed specimens; creep under the strap load below those
   temperatures is not modelled.
