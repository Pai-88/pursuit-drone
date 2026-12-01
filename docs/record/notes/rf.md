# Radio link budget, PURSUIT-1 onboard build

A textbook hand calculation: Friis free-space loss and the site-general indoor model of ITU-R P.1238-10, with
assumed antennas and losses. It is a calculation, not a simulation: no radio-frequency simulator was used, and
nothing is built or measured. No figure here is a range claim; the evidence is the LNK-04 bench test (section 6).
Tags: (spec) published value, (reg) regulatory limit, (calc) arithmetic here, (est) assumed here.

Chart: `docs/record/fig/rf_elrs_budget.pdf` (and `.png`). MATLAB only evaluates the closed-form budget of section 3
and draws it: `sim/rf/rf_elrs_budget.m`, every row in `sim/rf/rf_elrs_budget.csv`.

## 1. The link

In flight the aircraft carries one radio link: ExpressLRS 2.4 GHz from a BetaFPV LiteRadio 3 (internal antenna) to
the receiver on the BetaFPV Matrix 1S 4IN1 flight board, at packet rate D500 (DECISIONS_2026-11-22, REQUIREMENTS
LNK-04). The XIAO's and the MaixCAM's Wi-Fi are off while armed, and there is no video transmitter (LNK-02, MIS-04),
so nothing else on the aircraft transmits at 2.4 GHz in flight and no coexistence term enters the budget.

## 2. Inputs

| Quantity | Value | Tag | Source |
|---|---|---|---|
| ELRS channels, centre | 80 channels, 2400.4 to 2479.4 MHz; 2440 MHz used | (spec) | ExpressLRS 3.4.3, `src/lib/FHSS/FHSS.cpp` (domain ISM2G4) |
| D500 receiver sensitivity | -104 dBm | (spec) | ExpressLRS 3.4.3, `src/src/common.cpp`, `RATE_DVDA_500HZ` |
| D500 time on air | 389 us per packet, one packet each 1000 us, each sent twice (500 Hz of new data) | (spec) | same file and row |
| LiteRadio 3 output | 25 mW and 100 mW (14 and 20 dBm) | (spec) | YourFPV listing, read 22 Nov 2026 |
| LiteRadio 3 antenna gain | case A -2 dBi, case B -5 dBi | (est) | no figure published |
| Receiver antenna gain (beside the cell and the frame) | case A -2 dBi, case B -5 dBi | (est) | |
| Polarisation and pattern loss | case A 3 dB, case B 10 dB | (est) | |
| Body loss (the pilot, and the followed person in the path) | case A 3 dB, case B 10 dB | (est) | |
| Path loss, case A (one room, line of sight) | Friis: L(1 m) = 20 log10(f_MHz) - 27.55 = 40.20 dB, then 20 log10(d) | (calc) | |
| Path loss, case B (obstructed indoor path) | ITU-R P.1238-10: L(1 m) = 20 log10(f_MHz) - 28 = 39.75 dB, then N log10(d), N = 30 (office, 2.4 GHz) | (spec) N, (calc) L | ITU-R P.1238-10, equation (1), Table 2 |
| Fade allowance | case A 10 dB (est, small-scale multipath); case B 1.28 x 10 dB = 12.8 dB, 90 % of locations | (est) A; (spec) sigma, (calc) 12.8 | ITU-R P.1238-10, Table 4, sigma 10 dB in its 1.8 to 2 GHz office row (no 2.4 GHz row is given) |
| Medium-utilisation limit, EN 300 328, without listen before talk | 10 % of 100 mW EIRP: EIRP x time on air 10 mW or less | (reg) | as stated in the electronics review, item 34; the standard was not re-read here |

## 3. Method

Received power (calc): Prx = Ptx + Gtx + Grx - Lpol - Lbody - [L(1 m) + N log10(d)], with N = 20 (case A) or 30
(case B). Margin = Prx - S, S = -104 dBm. Range at the fade allowance F: d = 10^((Ptx + Gtx + Grx - Lpol - Lbody -
L(1 m) - S - F) / N).

## 4. Budget (calc)

| Case, output | Received at 10 m | Margin at 10 m | Margin less the allowance | Range at the allowance |
|---|---|---|---|---|
| A, 25 mW | -56.2 dBm | 47.8 dB | 37.8 dB | 776 m |
| A, 100 mW | -50.2 dBm | 53.8 dB | 43.8 dB | 1549 m |
| B, 25 mW | -85.8 dBm | 18.3 dB | 5.5 dB | 15.2 m |
| B, 100 mW | -79.8 dBm | 24.3 dB | 11.5 dB | 24.1 m |

Case B beyond 10 m (calc): at 20 m the margin less the allowance is -3.6 dB at 25 mW and +2.4 dB at 100 mW; at 30 m,
-8.9 and -2.9 dB. Case A at 30 m keeps 28.3 dB (25 mW). Hand check, case B, 25 mW, 10 m: 14 - 5 - 5 - 10 - 10 -
(39.75 + 30) = -85.75 dBm; -85.75 + 104 = 18.25 dB; 18.25 - 12.8 = 5.45 dB.

Time on air at D500: 389 / 1000 = 38.9 % (calc). Under the medium-utilisation rule above, on the ISM2G4 domain the
EIRP may be at most 10 mW / 0.389 = 25.7 mW (calc). The LiteRadio 3 at 25 mW through a -2 to -5 dBi antenna is
7.9 to 15.8 mW EIRP (calc), inside it; at 100 mW it is 31.6 to 63.1 mW (calc), outside it.

## 5. Findings

1. In one room with the pilot in line of sight (case A) the link keeps 37.8 dB over its allowance at 10 m at
   25 mW (calc). There the limit on range is the pilot's sight and the 0.5 s radio failsafe, not the radio budget.
2. On an obstructed indoor path (case B) 25 mW keeps 5.5 dB over the 12.8 dB allowance at 10 m and runs out at
   about 15 m; 100 mW gives about 24 m (calc). Following a person round a wall or a corner is where the link is
   weakest, which matches the existing rule of flying in line of sight.
3. Power setting: 25 mW on ISM2G4 stays inside the medium-utilisation limit at D500 (calc against the review's
   reading of EN 300 328). 100 mW on ISM2G4 does not; 100 mW needs the EU_CE_2400 (listen-before-talk) domain on
   both the LiteRadio 3 and the receiver, which must run the same ExpressLRS major version (review item 34, FMEA
   F-34).
4. The calculation cannot settle the estimated terms: the two antenna gains, polarisation and body loss take 10 dB
   in case A and 30 dB in case B (est). The margin in flight is whatever LNK-04 reads.

## 6. Evidence: LNK-04

LNK-04 (REQUIREMENTS): ExpressLRS 3.x on both ends at D500, uplink link quality 95 % or more at 10 m with the MaixCAM
running and every Wi-Fi radio off, the aircraft nose-on and side-on to the radio, read before props. It is the only
evidence of the link; nothing in this note stands in for it. Run it in the domain and at the power that will be
flown, and repeat it with the pilot's body between the radio and the aircraft (the 10 dB body term of case B).

## 7. What changed from the earlier note (the three-link model of 21 Nov)

The earlier note modelled three links (ELRS from the T8L, the companion's Wi-Fi to a laptop, 5.8 GHz video) with
best, nominal and worst sets, desense and coexistence. The onboard build flies none of the other links, so that
model and its six figures are retired, unused, to `sim/rf/old/` (scripts and tables) and `sim/rf/old/fig/` (the
`sim_rf_*` charts). Nothing calls them; the record must stop citing them.

- Superseded: the Wi-Fi and video budgets and ranges, the companion's channel-1 coexistence and its 93 to 99 % link
  quality, the ELRS-to-VTX antenna isolation, and the T8L antenna-tilt advice (the LiteRadio 3 has an internal
  antenna).
- Changed: receiver sensitivity -108 dBm (250 Hz) becomes -104 dBm (D500), 4 dB less margin everywhere (spec).
  At 10 m the ELRS margin was 47.8 dB nominal and 28.8 dB worst (calc, old sets); it is now 47.8 dB (case A) and
  18.3 dB (case B) at 25 mW (calc), with the worst case now an obstructed indoor path rather than a 30 m open one.
- Kept: the ELRS loss behaviour (Betaflight drops the aircraft 0.5 s after the link is lost, spec) and the review's
  domain rule (item 34), now applied to D500.

Sources. ExpressLRS 3.4.3: https://github.com/ExpressLRS/ExpressLRS/blob/3.4.3/src/src/common.cpp and
`src/lib/FHSS/FHSS.cpp`. ITU-R P.1238-10 (2019): https://www.itu.int/rec/R-REC-P.1238. LiteRadio 3:
https://yourfpv.co.uk/brand/betafpv/ (listing read 22 Nov 2026). EN 300 328 medium utilisation: electronics review
2026-11-21, item 34.
