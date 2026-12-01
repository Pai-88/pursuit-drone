# Carrier release e: power study, items 1, 2, 9 and 10

29 November 2026. Study only. The board (`release_20261123d`, md5 0b73f20c1094bf061182c011eab71307), the release-d decks and
their logs are unchanged. Nothing here has been built, powered or measured. Tags: (spec) published, (calc) arithmetic,
(sim) simulation, (est) estimate.

## Result

| Item | Target | Recommended change | Result (sim or calc) against release d | Target | Mass | Cost | Joints |
|---|---|---|---|---|---|---|---|
| 1 Bank ripple | Locked clocks, every part at or under 100 % of rating at 24 A | No part change. Build note: lay the Matrix BAT+ and BAT- wires together, 10 mm or shorter if the real Matrix allows (about 7.5 nH, est) | Per part, locked: 4.72 A (124 to 173 %) to 4.14 A (109 to 151 %). Drifting: 2.29 A (60 to 84 %) to 2.01 A (53 to 74 %) | **Not met.** No arrangement inside the board's land and limits reaches it | 0 | 0 | 0 |
| 2 Braking edge | 30 ns edge at the Matrix pads at or under 5.5 V (no published limit found) | The same lead note, at 7.5 nH or less, with the OPS-03 4.20 V charge already in force | Two packs at a 4.35 V cell: 6.06 V (release d at a resolved step; published 5.87 to 6.22) to 5.59 V. At the OPS-03 4.20 V charge: 5.91 to 5.44 V | **Met only at the 4.20 V charge and a 7.5 nH lead (sim, est lead)**. One fuse open: over | 0 | 0 | 0 |
| 9 Copper heat | Worth 2 oz or wider pours? | Two top-layer GND fills beside the BAT pads. Keep 1 oz | 10 s two-pack burst at 24 A, 35 um, still air: 82 C to 77 C (75 C with the item 2 lead note); 105 C at a capacitor pad after 38 s instead of 33 s | Fills: yes. 2 oz (64 C): no, it breaks the cost limit | +0.005 g | 0 | 0 |
| 10 A30 | Check only | None | 15 A continuous (shop listing). 12 A per A30 at 24 A with two packs, 80 % | Unchanged from release d | 0 | 0 | 0 |

Net for release e from these items: 0 placed parts added, 0 Extended types added, cost +GBP 0, mass +0.005 g (calc),
joints +0. Two copper fills on F.Cu and one build note. Item 1 is not met: the ESC's own ripple at locked clocks needs
about 7 parts of this size to share at the catalog rating, and the land holds 4. Item 2 is met in the model only at the
4.20 V charge with a 7.5 nH lead, and the edge depends mostly on the Matrix's own, unpublished input capacitance and ESL,
so the bring-up scope reading decides it.

## Method

Decks, all in `sim/electrical/carrier/` (release-d files untouched):

| File | What |
|---|---|
| `net/carrier_path_rev_e.inc` | Release-d path with the bank split into groups whose currents are read: the 4 bank parts, 2 reference parts under the XIAO, MLCCs beside BAT+, a capacitor across the Matrix BAT pads. Group count 0 opens a branch |
| `c7_bank_rev_e.cir`, `lt/c7_bank_rev_e.net` | c7 copy: ripple at 24 A, 3.60 V, six configurations, four cases, Fourier of each group current |
| `c7_bank_rev_e_lead.cir`, `lt/c7_bank_rev_e_lead.net` | c7 with the lead at 7.5 and 5 nH |
| `c7_bank_rev_e_njcon.cir`, `lt/c7_bank_rev_e_njcon.net` | c7 with 4 x NJCON 22106R30606TR at its printed 50 mOhm |
| `c7b_bus_rev_e.cir`, `lt/c7b_bus_rev_e_a.net`, `lt/c7b_bus_rev_e_b.net` | c7b copy: braking at 24 A. Part A as release d (8 ms, 50 ns step). Part B resolves the 30 ns edge (2 ns step) |
| `c7b_bus_rev_e_lead.cir`, `lt/c7b_bus_rev_e_lead.net` | Part B with the lead swept 15 to 5 nH (LTspice 15 to 7.5 nH. Its 5 nH step was stopped unfinished after about 10 min on a loaded machine; a rerun of the 15 nH step slowed the same way, so this says nothing about the circuit) |
| `c7_bank_rev_e_330.cir`, `lt/c7_bank_rev_e_330.net`, `lt/c7b_bus_rev_e_330.net` | 4 x 330 uF C133476 in the same land: ripple and the 30 ns edge |
| `run_rev_e_pwr.sh`, `summarise_rev_e_pwr.py` | Runs both programs, one at a time, logs in `out/rev_e_pwr/`; prints the tables. Not itself run end to end: the decks were started one by one. LTspice was not capped to 2 threads (its log reads a maximum of 10); sampled load of these runs was about 1.1 to 1.6 cores |

Configuration 1 reproduces release d: 4.72 / 4.72 A per part locked and 2.29 / 2.29 A drifting (ngspice / LTspice),
against 4.72 and 2.29 A in RESULTS.md. Each cell below reads ngspice / LTspice. RMS and 1 us averaged values agree within
0.5 %, bank peaks at 50 ns within 1.5 %, every part B value run in both within 1 mV (the 330 uF edge within 7 mV).
**ngspice only:** the 5 nH edge and the Matrix capacitor ESL sensitivity (cfg 7 and 8). Peak values
inside the 30 ns edge depend on the time step: at 50 ns the lead-drop peak differs by up to a factor of 2 between programs
and is not used for any conclusion here.

**The 30 ns edge needed a finer step.** Release d's 5.87 / 6.22 V came from a 50 ns largest step. On the release-d
circuit (ngspice, braking, two packs, in phase, 4.35 V): 50 ns 5.87 V, 10 ns 6.24 V, 5 ns 6.13 V, 2 ns 6.06 V, 1 ns 6.06 V
(sim). Part B therefore uses 2 ns, where ngspice and LTspice agree within 1 mV on the edge (6.061 / 6.061 V): release d's 6 %
gap between programs was the step. To keep runs short part B moves the same 24 A braking step from 2 ms to 0.2 ms and
reads 0.6 to 1.2 ms; on release d at 50 ns this gives 4.632 / 5.033 / 5.866 V against the 8 ms run's 4.634 / 5.036 / 5.867 V
(bank, 1 us average, edge).

Rating basis for item 1. APXF6R3ARA221MF61G: 3.9 A rms at 105 C and 100 kHz, 10 mOhm; frequency multipliers 0.70 at
50 kHz and 1.00 for 100 to 500 kHz (spec, Chemi-Con PXF catalog E1001Y 2024, page 2). At 96 kHz: 2.73 A on the catalog's
bin, 3.81 A interpolated (calc), as release d. Because the locked-clock current is mostly at 96 and 192 kHz, the table also
gives the harmonic-weighted current, Ieq = sqrt((I1 / k96)^2 + sum In^2 for n of 2 to 8), against 3.9 A (calc).

Model limits that matter: the Matrix's input capacitance (20 uF), its ESL (1 nH) and the factory lead (15 nH) are
estimates; the Matrix is not in hand. The ESC is the release-d pulse model. Every result moves with these.

## Item 1: bank ripple

**Why 4 parts cannot meet it.** At 24 A and 0.70 duty with the four ESC clocks locked, the ESC draws 34.3 A pulses, 15.7 A
rms of ripple (calc). The 15 nH lead and the Matrix's 20 uF resonate near 290 kHz and lift the second harmonic to almost
the size of the first (17.8 A against 18.7 A peak, sim), so the bank carries 18.9 A rms (sim). Shared evenly, that needs
7 parts at 2.73 A (catalog bin) or 5 at 3.81 A (calc). Each part's 96 kHz share alone is 3.31 A, 121 % of 2.73 A (sim,
Fourier). The power zone holds 4.

**Candidates** (3.60 V, 24 A, per part, ngspice / LTspice):

| Candidate | Locked, A | % of 3.81 to 2.73 A | Harmonic-weighted, % of 3.9 A | Drifting, A | Other part | Verdict |
|---|---|---|---|---|---|---|
| Release d, 4 x C2161568 | 4.72 / 4.72 | 124 to 173 | 122 to 149 | 2.29 / 2.29 | | |
| + 2 x 0805 22 uF MLCC beside BAT+ | 4.82 / 4.82 | 127 to 176 | 125 to 150 | 2.34 / 2.34 | MLCC 1.04 / 1.05 A each | Worse: MLCCs and the polymer parts' inductance form a loop resonance near 0.6 MHz (calc) that raises the 4th and 5th harmonics (sim) |
| 6 parts, 2 more under the XIAO behind 3 nH | 3.49 / 3.49 | 92 to 128 | 90 to 108 | 1.70 / 1.70 | added parts 2.78 A | Not met even with 6, and no land (below) |
| Lead laid together, 10 nH (about 15 mm) | 4.27 / 4.28 | 112 to 156 | 111 to 137 | 2.08 / 2.08 | | |
| Lead 7.5 nH (about 10 mm, laid together) | 4.14 / 4.14 | 109 to 151 | 108 to 134 | 2.01 / 2.01 | | Recommended build note (item 2) |
| Lead 5 nH (reference) | 4.06 / 4.06 | 107 to 149 | 105 to 131 | 1.97 / 1.97 | | Little more to gain from the lead |
| 220 uF polymer across the Matrix BAT pads (hand fitted) | 2.44 / 2.44 | 64 to 89 | 64 to 87 | 1.17 / 1.17 | **pad part 11.43 / 11.44 A, 296 to 366 %** | Rejected: the lead, this part and the bank form a series resonance at 95 to 98 kHz (calc), on the PWM fundamental |
| Lead 10 nH + the Matrix-pad part | 2.54 / 2.54 | 67 to 93 | 67 to 89 | 1.22 / 1.22 | pad part 9.53 / 9.55 A | Rejected, same reason, +2 joints |
| 4 x NJCON 22106R30606TR (5.1 A printed) | 3.65 / 3.65 | 73 to 102 of its 5.1 A | | 1.77 / 1.77 | pack-lead ripple about 4.1 A rms each | Rejected (below) |

Parts searched (live JLC unless marked):

| Part | LCSC | Type | Stock (29 Nov, live) | USD each | Land and height | Finding |
|---|---|---|---|---|---|---|
| Chemi-Con APXF6R3ARA221MF61G, 220 uF | C2161568 | Extended | 546 | 0.2607 | F61, D6.3 x 5.8 | Kept. Two boards need 8 |
| Chemi-Con APXF6R3ARA331MF61G, 330 uF | C133476 | Extended | 803 | 0.297 | F61, D6.3 x 5.8, same land | Back in stock (0 on 23 Nov). Same 3.9 A and 10 mOhm (spec). In the circuit: 4.68 / 4.69 A per part locked, 2.27 / 2.28 A drifting, edge 6.079 / 6.072 V (sim): no gain and no loss. **It has an EasyEDA footprint (JLC live), which C2161568 lacks: see item 7.** +USD 0.29 for two boards, no new Extended type if it replaces C2161568 |
| Panasonic 6SVPE220M | C190067 | Extended | 1,247 | 1.0253 | D6.3 x 5.9 | 3.9 A, 10 mOhm (JLC listing): no gain, 4 x the price |
| NJCON 22106R30606TR, 220 uF | C19270530 | Extended | 815 | 0.1295 | D6.3 x 6.0, no EasyEDA footprint | Printed 5.1 A at 105 C, 100 kHz, with 50 mOhm ESR (spec, NJCON approval sheet 2023-11-24, page 3). At that ESR its own rating means 1.3 W in a 6.3 mm can, against 0.15 W for the APXF at its rating (calc): the rating is not credible. In the circuit it takes 3.65 / 3.65 A per part (ngspice / LTspice) but sends ripple into the packs and lowers the pad minimum to 2.814 / 2.814 V (release d 2.88 V). Rejected |
| Samsung CL21A226MAQNNNE, 0805 22 uF 25 V X5R | C45783 | Basic | 4,286,875 | 0.089 | 0805 | Modelled at 13 uF under bias (est). Raises the polymer current. Also a crack risk 0.3 mm from a hand-soldered 20 AWG pad. Rejected |

JLC lists 70 in-stock D6.3 polymer parts at 6.3 to 10 V and 6.1 mm or less (daily snapshot, 29 Nov); the 40 with the highest
listed ripple were read. Three list more than 3.9 A: the two NJCON parts (C19270530, C19270542) and jieerrui MA10V100M6X6
(C48971041, 100 uF, 10 V, 4.1 A, 28 mOhm, 3,745 in stock in the snapshot, USD 0.1733). The last was not simulated and its
datasheet was not read; 4.1 A gives 2.87 to 4.00 A at 96 kHz by the PXF multipliers (calc), so it would not meet the target
unless its higher ESR moved current elsewhere, and its listed rating means 0.47 W (calc). Taller parts (F80, 4.2 A, spec) break the 6.1 mm power-zone height the frame is built around.

**No land for a 5th or 6th part.** Courtyards, release d (calc from the board): C1 to C4 fill X -9.31 to 9.31, Y 17.5 to
31.5; F1 and F2 X +/-9.35 to 12.65, Y 18.2 to 26.8; the pad row fills Y 15.0 to 17.6; no copper below Y 15.0; X1 and X2 start
at Y 31.5. A rotated F61 needs about 7.0 x 9.2 mm. The only area that size is under the XIAO between the sockets
(X -4.62 to 4.62), and it holds R1, R2, R5, R6, R8, R9, D1, D2, F3 to F5, C5, JP2 and FID3; there is nowhere else on the tail
for them. Even with that move the result is 92 to 128 % (row above).

**Recommendation.** No BOM or layout change for item 1. Add the lead note (item 2). Locked-clock ripple stays over the
catalog rating: 4.14 A per part at 7.5 nH, 109 to 151 % (harmonic-weighted 108 to 134 %). The drifting figure, on which the part heats (release d's argument, thermal time constant
18 to 35 s, calc), drops to 2.01 A, 53 to 74 %. **The 10 s burst limit stays.** The same note raises the pad minimum at
24 A locked from 2.88 to 3.12 V (3.60 V cell). The lead-drop peak also falls in both programs, but it is not resolved at the
50 ns step (they differ by up to a factor of 2), so no number for it is claimed here: item 4 should rerun it at 2 ns.

## Item 2: braking peak on the 30 ns edge

**Limit search.** BetaFPV publishes "Power input: 1S Only", BEC 5 V / 3 A, ESC 12 A continuous, 18 A peak, BB51 Bluejay
(spec, BetaFPV Matrix 1S listings as returned by search on 29 Nov; the 4IN1 page itself returned HTTP 429, and the 12 / 18 A
line is printed on the 3IN1 page). No input voltage limit, MOSFET or driver part is published; the repository's
heat study already records the MOSFETs as unpublished ("12 MOS tubes"). So the target is the brief's **5.5 V**.

**What sets the edge** (release d, braking 24 A, two packs, in phase, 4.35 V, 2 ns step, ngspice): bank 4.65 V; the lead
and the Matrix's 20 uF ring the pads to 5.04 V as a 1 us average (+0.39 V); the Matrix's own capacitor ESL adds the 30 ns
edge to 6.06 V (+1.03 V). Carrier parts sit behind the 15 nH lead, so they cannot reach the last term.

**Candidates** (part B, 2 ns step, braking 24 A, clocks in phase, ngspice / LTspice):

| Configuration | Case | Bank peak V | Pads, 1 us average V | Pads, 30 ns edge V | Pads lowest V |
|---|---|---|---|---|---|
| release d: 4 x 220 uF, lead 15 nH | two packs, 4.35 V | 4.651 / 4.651 | 5.036 / 5.036 | 6.061 / 6.061 | 3.435 / 3.435 |
| release d: 4 x 220 uF, lead 15 nH | one fuse open, 4.35 V | 4.857 / 4.857 | 5.238 / 5.238 | 6.261 / 6.260 | 3.644 / 3.643 |
| release d: 4 x 220 uF, lead 15 nH | two packs, 4.20 V | 4.501 / 4.501 | 4.886 / 4.886 | 5.911 / 5.911 | 3.285 / 3.285 |
| + 2 x 0805 22 uF MLCC beside BAT+ | two packs, 4.35 V | 4.639 / 4.639 | 5.028 / 5.028 | 6.046 / 6.046 | 3.432 / 3.432 |
| + 2 x 0805 22 uF MLCC beside BAT+ | one fuse open, 4.35 V | 4.845 / 4.845 | 5.229 / 5.229 | 6.245 / 6.245 | 3.641 / 3.641 |
| + 2 x 0805 22 uF MLCC beside BAT+ | two packs, 4.20 V | 4.489 / 4.489 | 4.878 / 4.878 | 5.896 / 5.896 | 3.282 / 3.282 |
| 6 x 220 uF (2 under the XIAO, reference) | two packs, 4.35 V | 4.642 / 4.642 | 5.042 / 5.042 | 6.085 / 6.084 | 3.448 / 3.448 |
| 6 x 220 uF (2 under the XIAO, reference) | one fuse open, 4.35 V | 4.848 / 4.848 | 5.246 / 5.246 | 6.288 / 6.288 | 3.654 / 3.654 |
| 6 x 220 uF (2 under the XIAO, reference) | two packs, 4.20 V | 4.492 / 4.492 | 4.892 / 4.892 | 5.935 / 5.935 | 3.298 / 3.298 |
| lead laid together, 10 nH | two packs, 4.35 V | 4.694 / 4.694 | 4.831 / 4.831 | 5.781 / 5.781 | 3.512 / 3.512 |
| lead laid together, 10 nH | one fuse open, 4.35 V | 4.901 / 4.901 | 5.035 / 5.035 | 5.985 / 5.985 | 3.723 / 3.723 |
| lead laid together, 10 nH | two packs, 4.20 V | 4.544 / 4.544 | 4.681 / 4.681 | 5.631 / 5.631 | 3.362 / 3.362 |
| + 220 uF polymer on the Matrix BAT pads | two packs, 4.35 V | 4.603 / 4.603 | 4.695 / 4.695 | 5.412 / 5.412 | 3.720 / 3.720 |
| + 220 uF polymer on the Matrix BAT pads | one fuse open, 4.35 V | 4.811 / 4.811 | 4.900 / 4.900 | 5.619 / 5.619 | 3.927 / 3.928 |
| + 220 uF polymer on the Matrix BAT pads | two packs, 4.20 V | 4.453 / 4.453 | 4.545 / 4.545 | 5.262 / 5.262 | 3.570 / 3.570 |
| lead 10 nH + 220 uF on the Matrix pads | two packs, 4.35 V | 4.642 / 4.642 | 4.672 / 4.672 | 5.425 / 5.425 | 3.738 / 3.738 |
| lead 10 nH + 220 uF on the Matrix pads | one fuse open, 4.35 V | 4.850 / 4.850 | 4.879 / 4.879 | 5.630 / 5.630 | 3.946 / 3.947 |
| lead 10 nH + 220 uF on the Matrix pads | two packs, 4.20 V | 4.492 / 4.492 | 4.522 / 4.522 | 5.275 / 5.275 | 3.588 / 3.588 |

**Lead inductance needed** (part B, release-d carrier, two packs, ngspice / LTspice):

| Lead | Cell V | Bank peak V | Pads, 1 us average V | Pads, 30 ns edge V |
|---|---|---|---|---|
| 15nH | 4.35 | 4.651 / 4.651 | 5.036 / 5.036 | 6.061 / 6.061 |
| 15nH | 4.20 | 4.501 / 4.501 | 4.886 / 4.886 | 5.911 / 5.911 |
| 12.5nH | 4.35 | 4.677 / 4.677 | 4.934 / 4.934 | 5.970 / 5.970 |
| 12.5nH | 4.20 | 4.527 / 4.527 | 4.784 / 4.784 | 5.820 / 5.820 |
| 10nH | 4.35 | 4.694 / 4.694 | 4.831 / 4.831 | 5.781 / 5.781 |
| 10nH | 4.20 | 4.544 / 4.544 | 4.681 / 4.681 | 5.631 / 5.631 |
| 7.5nH | 4.35 | 4.706 / 4.706 | 4.789 / 4.789 | 5.587 / 5.587 |
| 7.5nH | 4.20 | 4.556 / 4.556 | 4.639 / 4.639 | 5.437 / 5.437 |
| 5nH | 4.35 | 4.760 / - | 4.762 / - | 5.526 / - |
| 5nH | 4.20 | 4.610 / - | 4.612 / - | 5.376 / - |

**Sensitivity to the Matrix's own capacitor ESL** (ngspice, release-d carrier, two packs, 4.35 V): 0.5 nH gives 5.49 V,
1 nH 6.06 V, 2 nH 7.12 V (sim). This one unpublished value moves the edge by more than any carrier change.

**Rejected:** MLCCs at BAT+/BAT- (2 x 0805, -15 mV; any count stays behind the lead); a 5 V TVS (SMF5.0A, C19077497,
Preferred, 716,671 live, USD 0.0284: breakdown 6.4 to 7 V, clamp 9.2 V at 21.7 A, spec) starts above the target and on
the carrier it is also behind the lead; a capacitor across the Matrix pads meets 5.5 V at two packs (5.41 V) but runs at
296 to 366 % of its ripple rating (item 1) and adds 2 joints; any series element in the lead (ferrite, resistor) blocks
nothing at DC but raises the pad ripple.

**Recommendation: a build note, no part.** Joints 1 and 2 (Matrix factory lead to BAT+ and BAT-): lay the two wires side by
side, insulation touching, splayed only over the last 2 to 3 mm at each end, and cut the lead to 10 mm or less if the real
Matrix's pad position allows. Estimate: 0.53 nH/mm laid together against 0.92 nH/mm at the carrier pads' 4 mm spacing
(calc, 0.4 nH/mm x ln(spacing / radius), radius 0.4 mm and 1.5 mm over insulation, est); 15 mm laid together with 3 mm
splayed at each end is about 10 nH, 10 mm about 7.5 nH (calc on est spacing). Release d's 15 nH matches 15 mm at 4 mm.
Result at 7.5 nH: 5.44 V at the 4.20 V charge OPS-03 already requires (sim), 0.06 V under 5.5 V; 5.59 V at a 4.35 V
charge, which OPS-03 forbids. One fuse open adds about 0.2 V (sim, at 15 and 10 nH), so that case stays over 5.5 V; one-pack
flight is already prohibited.
**This is a model result on three estimated Matrix values**: bring-up section 9 already scopes the Matrix BAT pads with a
ground spring; read that peak against 5.5 V before flight.

## Item 9: copper heat at 24 A bursts

From `hardware/carrier/studies/rev_e_power/copper_rev_e.py` (reuses `copper_solve.py` unchanged; release-d copper extracted
from the release-d board; still air, 25 C room, Matrix heat left out, 10 s burst from hover). It reproduces release d: 56 C
hover, 82 C burst, 33 s to 105 C at a capacitor pad on 35 um.

| Copper | Top pour | Capacitor heat from | Hover C | 10 s two-pack burst at 24 A, hottest C | Capacitor pad C | s to 105 C at a capacitor pad | 10 s, one fuse open, hottest C | Mass | Cost |
|---|---|---|---|---|---|---|---|---|---|
| 35 um | release d | locked clocks (release-d basis) | 56 | **82** | 79 | 33.0 | 121 | | |
| 35 um | + BAT fills | locked | 55 | **77** | 77 | 38.2 | 120 | +0.005 g | 0 |
| 35 um | + BAT fills | locked, lead 10 nH (item 2 note) | 54 | **75** | 74 | 45.8 | 118 | +0.005 g | 0 |
| 70 um | release d | locked | 50 | **64** | 63 | over 60 | 88 | +0.50 g | GBP 10 to 15 (est) |
| 70 um | + BAT fills | locked | 49 | 63 | 63 | over 60 | 87 | +0.50 g | GBP 10 to 15 (est) |
| 35 um | release d | drifting clocks | 41 | 63 | 60 | over 60 | 104 | | |
| 35 um | + BAT fills | drifting | 40 | 58 | 57 | over 60 | 102 | +0.005 g | 0 |

Copper resistance of the battery path, both poles, two packs: 1.82 mOhm, 1.61 with the fills, 0.91 at 70 um (calc). Fuses
0.66 W and capacitors 0.89 W (locked) or 0.21 W (drifting) add to 1.05 W of copper at 24 A: the copper is under half the
heat, which is why doubling it saves 18 K and not more. With one fuse open, every 35 um case on locked-clock heat passes
105 C within 10 s (102 to 104 C on drifting heat); one-pack flight is already prohibited and the rule stays "land at once".

The two fills (study only, nothing drawn): F.Cu GND, **A** X 2.00 to 7.90, Y 15.20 to 17.40, joining BAT- (WP4) to P2-
(WP5); **B** X -7.90 to -3.90, Y 15.20 to 17.40, from P1- (WP2). Both keep 0.30 mm from the VBAT neck and column and touch
only GND copper (calc against the extracted copper); both stay above the Y 15.0 no-copper line. New copper about 15.8 mm2,
0.005 g (calc). They give the BAT- return a top-side path and move the hot spot off (2.7, 17.3). They make BAT- slightly
harder to hand-solder: the pre-tin and chisel-tip note for BAT+ and BAT- applies to both.

**2 oz:** 82 C to 64 C and no capacitor pad reaches 105 C within 60 s, for +0.50 g (calc, copper_results.md), aircraft
128.90 g (est, r5 basis 128.40 g). Cost: JLC publishes no 2 oz surcharge; one forum figure, seen only in a search summary and not opened, for a 2 oz 2-layer board was about
USD 18 for 10 boards (larger board), so about USD 11 to 16 more than the USD 4.00 bare-board line, GBP 10 to 15 with VAT
(est). Headroom under the GBP 45 limit is GBP 1.97 (43.03 now, est), and whether Economic PCBA accepts 2 oz is not
published. **Not worth it inside the limits.** The 10 s burst limit already keeps every two-pack case under 105 C (calc).

## Item 10: A30 rating (check only)

GNB lists the A30 at 15 A continuous (spec, shop listing, rotorvillage.ca, read 29 Nov). No maker datasheet, pulse rating or
contact resistance was found on a page that could be opened; one reseller sheet quoted in search results gives 30 A peak
and 1.6 mOhm, but its page returned HTTP 429 and is not used. With two packs at 24 A each A30 carries 12 A, 80 % (calc).
With one fuse open the other carries 24 A, 160 %: land at once, as release d says. Nothing in release e changes the A30
current. FMEA F-33 and ELE-07 stand.

## Notes for the other items

- Item 4 (UART ground bounce): the lead-drop peak is not resolved at the 50 ns step, in release d's 1.23 V either. Rerun it
  at 2 ns before quoting it or any gain from the lead note.
- Item 7 (C2161568 has no EasyEDA footprint): C133476, the 330 uF part of the same series in the same F61 land, is in stock
  (803, live) and has one. The circuits above show no change that matters (rows in item 1).
- Item 3 (5 V margin): the lead note raises the pad minimum at 24 A locked by 0.24 V (2.88 to 3.12 V at a 3.60 V cell), which
  feeds the Matrix regulator's input.

## Files

- `hardware/carrier/studies/rev_e_power.md` (this file)
- `hardware/carrier/studies/rev_e_power/copper_rev_e.py`, `copper_rev_e_results.md`
- `sim/electrical/carrier/net/carrier_path_rev_e.inc`, `c7_bank_rev_e*.cir`, `c7b_bus_rev_e*.cir`, `lt/c7_bank_rev_e*.net`,
  `lt/c7b_bus_rev_e*.net`, `run_rev_e_pwr.sh`, `summarise_rev_e_pwr.py`, logs in `out/rev_e_pwr/`
- `c7_bank_rev_e_330.cir`, `lt/c7_bank_rev_e_330.net`, `lt/c7b_bus_rev_e_330.net`: the 330 uF check
