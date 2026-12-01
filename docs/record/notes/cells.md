# Cell options for PURSUIT-1

Choice of one Li-ion cell by data sheet values and a constant-power discharge simulation. Nothing is built or measured.
Scripts: `sim/cells/` (`cells_data.m`, `cell_hover.m`, `run_cells.m`, `fig_cells.m`; results `sim/cells/out/results.csv`).
Chart: `docs/record/fig/sim_cell_options.pdf` and `.png`. Tags: (spec) data sheet, (sim), (calc), (CAD), (est).

## 1. Candidates (spec)

Capacity: typical where printed, else the printed minimum (35E, 40T). Mass: sheet maximum, else typical plus tolerance.
Continuous current: with two figures the lower (no temperature cut) is used for the verdict. "nf" = not found on the sheet read.

| Cell | mAh typ / min | g | D x H max mm | A cont. | AC mOhm | DC mOhm | Src |
|---|---|---|---|---|---|---|---|
| P30B (baseline) | 3000 / 2900 | 47 | 18.6 x 65.2 | 30 (80 C cut) | 8 (30 % SOC) | 17 (50 % SOC) | [1] |
| P28A | 2800 / 2700 | 46 typ | 18.6 x 65.2 | 35 | 20 max (1 kHz) | 20 (10 A, 1 s) | [2] |
| VTC6 | 3000 rated (3120 nom.) | 46.6 +-1.5 | 18.5 x 65.2 | 15 (30 with 80 C cut) | 8 to 18 (1 kHz) | nf | [3] |
| 35E | nf / 3350 | 50 | 18.55 x 65.25 | 8 (13 not continuous) | 35 max (1 kHz) | nf | [4] |
| M35A | 3450 / 3350 | 48 | 18.6 x 65.2 | 10 | nf | nf | [5] |
| MJ1 | 3500 nom. / 3350 | 49 | 18.65 x 65.3 | 10 | 40 max (1 kHz) | nf | [6] |
| P45B | 4500 / 4300 (reseller) | 70 | 21.4 +-0.15 x 70.0 +-0.15 | 45 | 7 (30 % SOC) [7b], 8 max [7] | 15 (50 % SOC) [7b] | [7] |
| P50B | 5000 / 4850 | 71 | 21.55 x 70.15 | 60 (80 C cut) | 6.5 (30 % SOC) | 12.8 (50 % SOC) | [8] |
| 40T | 4000 min / 3900 at 10 A | 70.0 | 21.22 x 70.30 | 35 (45 with 80 C cut) | 12 max (1 kHz) | nf | [9] |
| 50S | 5000 / 4800 rated | 72.0 | 21.25 x 70.62 | 25 (45 with 80 C cut) | 14 max (1 kHz) | nf | [10] |

Sources (all PDFs read once; most are distributor mirrors, no manufacturer-site copy was found except [1]):
[1] https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf
[2] https://www.rosebatteries.com/hubfs/INR18650P28A-V2-80093.pdf (Molicel sheet)
[3] https://files.batteryjunction.com/frontend/files/sony_us18650vtc6-2.pdf (Sony tentative specification, 2015)
[4] https://cdn.shopify.com/s/files/1/0613/3327/4870/files/35eDatasheet.pdf (Samsung SDI specification v1.1)
[5] https://cdn.shopify.com/s/files/1/1820/0269/files/INR18650M35A-V3-80096.pdf
[6] https://cdn.shopify.com/s/files/1/0721/2761/1190/files/LG-MJ1.pdf (LG Chem specification, 2016)
[7] https://www.kronium.cz/uploads/p45b-datasheet.pdf (Molicel cell specification INR21700P45B-01 v0.2: 70.0 g, 45 A, AC 8 mOhm max)
[7b] https://www.imrbatteries.com/content/molicel_p45b.pdf: 404 on fetch; the 7 and 15 mOhm values and 4300 mAh minimum are from search-result summaries of that sheet and reseller listings, not read from a file (secondary)
[8] https://www.fsaeonline.com/content/Molicel-TDS--INR-21700-P50B-80122.pdf
[9] https://piekarz.pl/pdf/50840 (Samsung SDI specification v0.0, 2017)
[10] https://www.tme.eu/Document/fa8657d1be7ea11cd7d4c9d19dbefa44/INR21700-50S.pdf (Samsung SDI specification v1.0)

## 2. Model

- All-up mass = 110.2 - 47 + cell mass (frame v3.4), plus 3 g for a 21700 (longer saddle and canopy, est; CAD sum is +1.75 g, see `cell_21700_variant.md`).
- Board power P = 24.4 W x (m / 110.2)^1.5 x 0.95 + 2.3 W (spec, DEPLOY_CORE.md section 3): 25.5 W at 110.2 g (calc).
- Board voltage = OCV(state of charge) - I x (R_cell + 10 mOhm path); I solved from P = V x I; step 0.5 s (calc).
- OCV: zero-current estimate from the digitised P30B curves (`sim/thermal/p30b_curves.csv`: 0.6 A curve plus 15 mV), used
  for every cell on state of charge = Q / capacity (generic NMC curve, est). Reading error of the digitisation 6.3 mV per
  pixel [sim/thermal/README.md]: about 0.03 min on hover time (est).
- R_cell: datasheet DC where printed (P30B, P28A, P45B, P50B); otherwise the AC 1 kHz limit as a stand-in (VTC6, 35E, MJ1,
  40T, 50S; est, AC understates DC by about 2 on the Molicel sheets); M35A prints neither, 17 mOhm (the P30B DC) is
  assumed (est, optimistic). R is constant with state of charge. With the curve-derived R(Q) of the P30B (16 to 19.7 mOhm)
  the baseline is 19.1 min to landing, unchanged.
- Thresholds: cap below 3.30 V and landing below 3.15 V at the board, each for 2 s (firmware, fixed).
- Burst: 24 A at 20 % capacity left. Thrust-to-weight: 4 x 107 g x output^2 / all-up mass at the 70 % limit. Where the
  cell is not rated for 24 A the output limit is 0.70 x I_rated / 24 (current taken as proportional to output, est).
- Energy balance: the time integral of OCV x I against the charge integral of the OCV curve agrees within 0.01 % for every
  cell (limit 1 %); the loss ledger closes exactly.

## 3. Results (sim)

| Cell | All-up g | P W | Hover A | To cap min | To landing min | Path 20 / 5 mOhm min | Usable of rated | Burst V at 20 % | 24 A rated | Limit, T:W 70 % |
|---|---|---|---|---|---|---|---|---|---|---|
| P30B | 110.2 | 25.5 | 6.4 | 17.1 | 19.1 | 17.7 / 19.8 | 0.75 | 2.62 | yes | 70 %, 1.90 |
| P28A | 109.2 | 25.2 | 6.3 | 15.6 | 17.7 | 16.3 / 18.3 | 0.74 | 2.55 | yes | 70 %, 1.92 |
| VTC6 | 111.3 | 25.8 | 6.5 | 16.6 | 18.6 | 17.2 / 19.3 | 0.74 | 2.59 | no (15 A) | 44 %, T:W 0.74 |
| 35E | 113.2 | 26.4 | 6.9 | 14.3 | 17.2 | 15.0 / 18.3 | 0.63 | 2.19 | no (8 A) | 23 %, T:W 0.21 |
| M35A (R est.) | 111.2 | 25.8 | 6.5 | 19.3 | 21.6 | 20.0 / 22.4 | 0.75 | 2.62 | no (10 A) | 29 %, T:W 0.33 |
| MJ1 | 112.2 | 26.1 | 6.8 | 14.1 | 17.1 | 14.9 / 18.3 | 0.59 | 2.07 | no (10 A) | 29 %, T:W 0.32 |
| P45B | 136.2 | 34.1 | 8.7 | 17.6 | 20.3 | 17.8 / 21.4 | 0.71 | 2.67 | yes | 70 %, 1.54 |
| P50B | 137.2 | 34.5 | 8.7 | 20.0 | 22.8 | 20.3 / 23.9 | 0.73 | 2.72 | yes | 70 %, 1.53 |
| 40T | 136.2 | 34.1 | 8.6 | 16.5 | 18.6 | 16.7 / 19.5 | 0.74 | 2.74 | yes | 70 %, 1.54 |
| 50S | 138.2 | 34.9 | 8.8 | 19.3 | 22.2 | 19.5 / 23.4 | 0.72 | 2.69 | yes (25 A) | 70 %, 1.52 |

- Full-output thrust-to-weight: 3.88 (P30B) and 3.12 (P50B) (calc). Without a limit, the burst voltage at 20 % left is
  below the 3.15 V landing threshold for every cell (2.07 to 2.74 V at the board, sim); the cell-level voltage stays above
  2.5 V. How long a burst lasts is not in the sources, so whether the 2 s hold is reached is not determined.
- Baseline against DEPLOY_CORE.md: the document's 80 to 88 % of 10.8 Wh at 25.5 W gives 20.3 to 22.4 min (calc); the model
  gives 19.1 min to landing, 1.2 to 3.3 min lower. Cause: 8.10 Wh reaches the board, 75 % of rated energy, because the
  3.15 V board threshold (cell about 3.34 V under 6.4 A) is reached with about 22 % of the capacity left; the document's
  usable fraction is an assumption. The hover current is 6.4 A (sim) against about 7.1 A at 3.6 V (document).

## 4. Recommendation

1. Best 18650 for the frame as it is: keep the P30B (19.1 min, 110.2 g, rated 30 A). The P28A is 1.4 min shorter, the VTC6
   0.4 min shorter and rated 15 A without temperature cut. The M35A, MJ1 and 35E are rated 10 A or less: at 24 A they
   force a 23 to 29 % output limit and T:W under 1, so the M35A's 2.5 min gain (with an assumed resistance) is unusable.
   No 18650 on the list gains time with a burst rating. Prices were not collected, so no cost argument beyond that.
2. 21700: the P50B gives 22.8 min, +3.8 min (+20 %), and the 50S 22.3 min; the P45B gives only +1.3 min and the 40T -0.4 min.
   The price: +27 g all-up (137.2 g, +25 %), power 25.5 to 34.5 W, T:W at the 70 % limit 1.90 to 1.53, full output 3.88 to
   3.12. The frame does not take it on parameters alone; it needs wheelbase 118 to 119 mm and redesign of the canopy (4.78 g
   against a 4.0 g ceiling), SH cradle latch and BT2 lead, then coupons, plates, structural analysis and drawings
   (`cell_21700_variant.md`). The 50S is 70.62 mm long against 70.3 mm in the CAD.
3. Cheapest way to more flying per session: a second P30B flight cell, swapped on the ground. It adds one flight of about 19
   min (17 min to the throttle cap) for 47 g carried on the ground only, with no change to the airframe, the model or any
   print. Swap time and cell price are not measured or collected.
