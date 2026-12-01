# Carrier rev A, release e: fab and protection study (items 5 to 8)

Study of `release_20261123d` (board md5 0b73f20c1094bf061182c011eab71307, unchanged by this study). Nothing here is
built, ordered or measured. Every board measurement was made with KiCad 10.0.4 (pcbnew API and `kicad-cli`) on scratch
copies in `studies/rev_e_fab/`; circuits in ngspice 45 and LTspice 26.0.2. Tags: (spec) published, (calc) arithmetic,
(sim) simulation, (est) estimate. Coordinates are board mm as in `design.py` (origin at the Matrix hole centre, +Y to
the tail).

## Summary

| Item | Recommendation | Board change | Cost (GBP, delivered) | Mass | Hand joints |
|---|---|---|---|---|---|
| 5 SH body to edge, no rails | 1-up panel, 5 mm rails at both ends, V-score at Y -15.0 and Y 56.8, routed sides, **no tabs** | GND pour pulled back to 1.0 mm from the Y 56.8 edge (both layers). Outline, holes, parts unchanged | 0.00 (est, no live quote) | 0.000 g (calc) | 0 |
| 6 Fuse-pad waivers | **Waivers stand**, numbers corrected (one copper item was missing) | None | 0 | 0 | 0 |
| 7 C2161568 rotation | CPL C1 180, C2 0, C3 180, C4 0 (unchanged, now justified). Add JLC-style polarity silk and a full F.Fab polarity outline. Order remark | Silk and F.Fab only | 0 | 0 | 0 |
| 8a Reverse polarity | **No FET in rev A.** Add a pigtail polarity meter check before stage A | None (bring-up text) | 0 | 0 | 0 |
| 8b XIAO 180 deg | **Pin key**: clip XIAO pin D7, plug socket X1 contact 1 | None | 0 (est) | 0.00 g (calc) | 0 |
| Against the limits | | | 43.03, limit 45 | 128.40 g, limit 130 | 25, limit 30 |

Two side findings, outside items 5 to 8, are in section 5.

## 1. Item 5: assembly panel

**Superseded on 30 November 2026: the panel is not ordered.** JLC's help page "pcb-panelization" says V-cut is not supported in Economic Assembly, and its V-cut guide asks for V-cut lines on the outline layer and 5 mm
connecting edges at 0.8 mm and below (the tines here are 4.5 mm). The order is the bare single board (`RELEASE.md`). What follows is kept as the study.

### Rules read (JLCPCB pages, 29 Nov 2026)

- Assembly terms: "The distance between the body of the components and the edge of the board must be equal or greater
  than 2.5mm", and tooling holes, edge rails and fiducials "are required"; for boards under 70 x 70 mm JLC picks its own
  rail method, "for instance, mouse bite method" (spec).
- Rails 5 mm for SMT, 2 mm tooling holes, 1 mm fiducials 3.85 mm from the panel edge (spec, process-edge help page).
- Mouse bites: 0.5 to 0.8 mm holes, minimum tab width **5 mm** with mouse bites, board gap 1.6 or 2 mm (spec,
  capabilities page).
- V-score: panel 70 x 70 mm or more, board 0.6 mm or thicker, copper 0.40 mm from the V-line (1.0 recommended),
  components 1.0 mm, "2.0 mm for tall or stress-sensitive components"; hybrid V-score and routing allowed; no jump
  cuts; arcs should not be V-scored (spec, V-cut guidance).

### Why tabs do not work on this outline

| Edge | Tab possible? | Reason (calc, scratch board) |
|---|---|---|
| Tail sides X +/-12.0 to +/-12.5, Y 30 to 56.8 | No | Duct-critical along the whole side: 1.13 to 1.22 mm minimum gap (section 5), plus the 1.48 mm corner |
| Tail end Y 56.8 | No | Plug mouths span X -11.5 to 11.5; the two gaps between plugs are 1.0 mm, under the 5 mm tab minimum |
| Power-zone sides X +/-15, Y 15 to 27 | No | Range pads 0.30 mm from the +X edge, 5V_IN pad 0.40 mm and T holes 0.80 mm webs on -X |
| Tine tips Y -15 | No | 3.5 mm of straight edge per tine, under 5 mm |
| Tine sides X +/-15, Y -15 to 15 | Yes | But the 42 mm tail beyond them is then unsupported for paste printing |

A tab-only panel therefore holds the board at the fork and leaves the power zone and tail, 42 mm, cantilevered. V-score
at both straight ends holds it at both ends with no tab anywhere.

### Panel drawing data (built and checked: `studies/rev_e_fab/panel/carrier_panel.kicad_pcb`, `.pdf`)

| Feature | Data |
|---|---|
| Panel outline | Rectangle X -35.0 to 35.0, Y -20.0 to 61.8: **70.0 x 81.8 mm**, 1-up |
| Rails | Fork-end rail Y -20.0 to -15.0, tail-end rail Y 56.8 to 61.8, each 5.0 mm, full width. Conveyor grips these two |
| V-score | Two lines, full panel width: **Y -15.0** (tine tips and fork mouth) and **Y 56.8** (tail end). Drawn on User.Comments with "V-CUT" text, not on Edge.Cuts |
| Side frames | X -35.0 to -17.0 and 17.0 to 35.0, Y -15.0 to 56.8, attached to the rails only through the V-webs |
| Routed gaps (Edge.Cuts) | Left and right: from the frame edge X -/+17.0 to the released outline (-15 to -12.5, through the R0.5 corners at (+/-15, 27), (+/-12, 30), (+/-12, 46), (+/-12.5, 46.8)), closed along the V-lines. Fork slot: X -10.5 to 10.5 to Y 10.5 with the R1.0 corners, open to the Y -15 V-line. H1 to H4 slots and all holes as released |
| Tabs, mouse bites | **None** |
| Tooling holes | 4 x 2.0 mm NPTH at (-31.5, -17.5), (31.5, -17.5), (-31.5, 59.3), (31.5, 59.3) |
| Rail fiducials | 3 x 1.0 mm copper, 2.0 mm mask, at (-25.0, -16.15), (25.0, -16.15), (-25.0, 57.95): 3.85 mm from the panel edge, copper 0.65 mm from the nearest V-line. The three board fiducials stay |

Checks on the panel file (calc, `panel/panel_checks.md`, `panel/drc_panel_jlc_*.json`):

| Check | Value | Rule | State |
|---|---|---|---|
| DRC, JLCPCB 2-layer rules | 0 errors, 0 unconnected; warnings are the released 104 silk notes and library lookups | | Pass |
| SH bodies to the gripped panel edge | 6.45 mm | 2.5 mm | Pass |
| SH bodies (F.Fab) to the Y 56.8 V-line | 1.45 mm | 1.0 general, 2.0 stress-sensitive | Pass on 1.0, **short of 2.0** |
| SH pads to the Y 56.8 V-line | 1.40 mm | 1.0 | Pass |
| GND pour to the Y 56.8 V-line, F.Cu and B.Cu | **0.30 mm** | 0.40 mm | **Fail: pull the pour back to 1.0 mm** |
| Copper to the Y -15.0 V-line | none on the board (rail fiducial 0.65 mm) | 0.40 mm | Pass |
| Panel size | 70.0 x 81.8 mm | 70 x 70 for V-score | Pass |

The only board edit is the GND zone edge clearance along Y 56.8: 0.3 to 1.0 mm on F.Cu and B.Cu (zone keep-out strip Y 55.8
to 56.8, X -12.5 to 12.5). It touches no pad: the nearest pads (SH retention, Y 55.4) stay 0.40 mm clear of the strip.

Corners where a V-line meets a routed side become square instead of R0.5: four tine-tip corners and the two tail-end
corners (+/-12.5, 56.8), at most 0.21 mm (calc) beyond the drawn arc. The tail-end corners are 4.31 mm from the
nearest duct wall (calc, r3 convention), so nothing reaches the duct-critical zone. JLC warns these meets "may leave
small protruding acute angles": dress them with a file after depaneling.

**Does it remove the body-to-edge question?** For the assembly line, yes: the conveyor holds the rails, and the SH
bodies are 6.45 mm from the gripped edge against the 2.5 mm rule. What remains is a depaneling question: the SH bodies
are 1.45 mm from the Y 56.8 V-score, inside JLC's 2.0 mm figure for stress-sensitive parts. Replace questions 2 to 4
of the D1 message in `fab.md` with: "We supply a 1-up panel, 70.0 x 81.8 mm, 5 mm rails, V-scored at the two short
ends of the board, no tabs. The SH connector bodies are 1.45 mm from the tail V-score. Is that accepted, and will you
break the rails off (and at what fee), or ship them on?" Default: ship with rails, and the owner snaps the tail rail with
the board clamped flat between two steel rules up to Y 56.0, bending the rail away from the connectors.

Cost and mass: the panel fits under 100 x 100 mm, where JLC's 2-layer price for 5 boards does not change with size
(est, no live quote); none of the pages read lists a fee for V-score or a customer panel. JLC's rail-removal fee is
unpublished, so the default is no removal: **+GBP 0.00 (est)**. The board after depaneling gains 0.32 mm2 at the six square corners,
under 0.001 g (calc). Joints 0.

## 2. Item 6: fuse pads and tie holes

Measured with KiCad's own pad, track and pour shapes (rounded corners included), `studies/rev_e_fab/tie_search.md`:

| Hole | At | Web to edge | VBAT or PACK copper | In `fab.md` now |
|---|---|---|---|---|
| T1 | (-13.60, 19.40) | 0.80 | **0.50** to F1.1 pad, **0.63 to the PACK1 track** | 0.50, track not listed |
| T2 | (-13.60, 23.20) | 0.80 | **0.84** to F1.2 pad; pour 1.00 | 0.76 |
| T3 | (13.60, 24.05) | 0.80 | **0.51** to F2.2 pad; pour 1.00 | 0.50 |
| T4 | (13.40, 27.10) | **0.46** | **0.56** to F2.2 pad, **0.96 to the VBAT pour** | 0.48 |

Search: a 1.2 mm hole on a 0.05 mm grid over X +/-11.5 to +/-15, Y 15 to 31, passing only where it keeps 1.0 mm to
VBAT and PACK pads and tracks (pours refill), 0.5 mm to other copper, 0.8 mm web to the outline, 1.6 mm to a
fiducial centre and 0.8 mm to other holes:

- **-X side: one site only**, X -13.60 to -13.55, Y 22.05 to 22.95, between F1's two pads. Best (-13.60, 22.50) at 1.34 mm.
  T2 could move there. **T1 has no compliant site**: beside F1.1 the strip between the pad (X -12.50) and the edge
  (X -15.0) is 2.5 mm, and 1.0 + 1.2 + 0.8 needs 3.0; below it is the 5V_IN pad, above it the inter-pad site T2 would use.
- **+X side: no compliant site.** The range pads at X 14.0 (Y 15.45 to 22.85), FID1 and the 45 deg edge at Y 27 to 30
  close every position.
- Moving the pads instead: F1.1 must end at X -12.00 for 1.0 mm to T1, which needs a 2.0 mm pad on a 2.5 mm fuse
  terminal, or the fuse 0.5 mm toward +X, which closes the 0.33 mm gap to C1.2 (GND, edge X -9.17) and overlaps it
  by 0.17 mm.

Recommendation: **the waivers stand.** The 1.0 mm figure is this board's own margin; the fab minimum is 0.20 mm NPTH to
track at JLCPCB (spec) and 0.25 mm at Aisler, and the ties are nylon. Correct the `fab.md` waiver table to the numbers
above, including the PACK1 track at T1 and the 0.96 mm pour at T4. Do not move T2: one waiver row less is not
essential, it shortens the T1 to T2 pitch from 3.8 to 3.1 mm, and the body is built around the released holes.
Note for the body: T4 has a 0.46 mm web to the 45 deg edge, against 0.80 at the other three, so its tie should not be
pulled hard.

## 3. Item 7: C2161568 polarity and rotation

C2161568 (APXF6R3ARA221MF61G) has no EasyEDA footprint (live, 29 Nov 2026, stock 546). JLC does not publish a zero
orientation for this package; its CPL rotation is counter-clockwise from its own library footprint. For the same F61
case JLC's library uses **CAP-SMD_BD6.3-L6.6-W6.6-FD** (on C133476, the APXF 330 uF this part replaced, and on C190067):
pads on X at +/-2.67 mm, **pad 1 positive at -X at 0 deg**, with the two chamfered silk corners and a "+" on the pad 1
side and a "-" on pad 2 (read from the EasyEDA library record). The board footprint CP_Elec_6.3x5.8_Tight also has
pad 1 positive at -X (-2.70). **Offset 0 deg.**

| Ref | CPL Mid X, Mid Y | CPL rotation | + pad at | Band (-) faces |
|---|---|---|---|---|
| C1 | -4.720, -21.000 | **180** | X -2.02 | -X edge |
| C2 | 4.720, -21.000 | **0** | X 2.02 | +X edge |
| C3 | -4.720, -28.000 | **180** | X -2.02 | -X edge |
| C4 | 4.720, -28.000 | **0** | X 2.02 | +X edge |

These are the values already in `release_20261123d/jlc/JLCPCB_CPL.csv` and `design.py JLC_ROT["CAP"] = 0`. Pad-centre
difference between the two footprints: 0.03 mm (calc).

Marks, built on a scratch copy (`studies/rev_e_fab/cap_marks.py`, `item7/`), footprint-local (pad 1 at -X):

- F.SilkS: 6.6 x 6.6 mm body outline (+/-3.30) with two 1.4 mm 45 deg chamfers on the pad 1 side, as JLC's footprint;
  side lines broken at |y| < 1.10 around the pads; a "-" bar from (2.40, -1.55) to (3.00, -1.55) mirroring the existing
  "+" at (-2.70, -1.55). Line 0.15 mm.
- F.Fab: the same chamfered outline, full; a band line at x = +1.65; "+" at (-0.40, 0); "-" at (0.90 to 1.40, 0).
  Line 0.10 and 0.12 mm.
- DRC on the scratch copy, JLCPCB rules: 0 errors; 38 more silk notes of the class already accepted (silk within
  0.1 mm of masked copper), **0 on a pad** (calc).
- Order remark: "C1 to C4, C2161568, have no EasyEDA footprint. Please place them as CAP-SMD_BD6.3-L6.6-W6.6-FD at the
  CPL rotation. The + pad (chamfered silk corners) faces the board centre line, the black band faces the outer edge."
  Keep "Confirm parts placement" (USD 0.45, already in the cost) so the engineer's placement comes back for approval.

Cost 0, mass 0, joints 0. Bring-up section 1 check 1 is unchanged.

## 4. Item 8: reverse polarity and the XIAO

### 8a. Low-side NMOS per pack (studied, not recommended)

Circuit: drain to the pack's - pad, source to board GND, gate from the pack's own + pad through 100 kOhm.

Part: **DOINGTER DOY150N02, C45385105**, TDFN3333-8 (3.3 x 3.3 mm), 20 V, VGS +/-12 V, RDS(on) max 1.0 mOhm at 4.5 V and
**1.3 mOhm at 2.5 V** (spec, datasheet V1.0; Vth 0.5 to 1.0 V). JLC extended, stock 3,525, USD 0.2435, EasyEDA footprint
present (live, 29 Nov). The only in-stock part listed under 1.5 mOhm at 2.5 V in a 3 x 3 package. The datasheet has no
curves and Qg reads TBD. Second choice XNRUSEMI XR150N02F, C55372536, PDFN5x6, 1.15 mOhm max at 4.5 V, no 2.5 V figure
(spec). No basic or preferred N-channel MOSFET of 12 to 40 V at JLC is below 16 mOhm (search, 29 Nov), so the FET is
an extended part with a feeder fee.

A VDMOS fitted to the two maxima gives 1.177 mOhm at a 3.0 V gate (sim, same in both simulators). Decks:
`studies/rev_e_fab/sim/` (`gen_rp.py`, `run_rp.sh`), the pack, lead, fuse and bus values of `carrier_path.inc`:

| Case | ngspice | LTspice |
|---|---|---|
| Two packs, 3.30 V cell, 24 A: per FET | 12 A, VDS -13.9 mV, **0.167 W**, VGS 3.07 V | -14.0 mV, VGS 3.05 V |
| Two packs, 4.35 V cell, 24 A | -12.3 mV, 0.148 W | -12.4 mV |
| Braking 24 A into the bus, 4.35 V | **+12 A through the channel, VDS +11.9 mV**, bus 4.63 V | +11.9 mV, bus 4.66 V |
| Pack 1 reversed, alone | 0.37 mA (clamp base resistor), bank -7 mV, VDS 4.34 V blocked | 0.37 mA, -7 mV |
| Pack 1 at 4.20 V on, pack 2 reversed plugged in second, no clamp | **320 A peak** (300 A within 4.5 us), **117 A after 1 ms**, until a fuse opens | not finished |
| Same, with an NPN gate clamp (MMBT3904, 10k/10k from the drain) | **320 A peak**; the FET turns off only 0.51 ms after contact, as the shorted bus drains its gate; 118 V turn-off spike in a model with no avalanche | not finished |
| Two packs, 1 mOhm short at the Matrix pads, clamp fitted | 165 A peak per FET, 160 A after 1 ms, VGS falls to 1.95 V, VDS -0.24 V while the fuse clears | not finished |

The operating points agree within 0.4 % on the FET between the two simulators; the bus differs by 1.6 % because LTspice
adds 1 mOhm to each inductor. LTspice did not finish the three transients: its time step collapses at the contact
event, and D0 was stopped after 300 s (`sim/out/lt_rpD0_stopped_300s.log`). The D and E rows are ngspice only, and
none of the conclusions below rests on their exact values: the 320 A follows from 8.4 V over the loop resistance.

Findings:

1. Loss at 12 A per pack: **0.15 to 0.17 W per FET** at 25 C, about 0.20 W hot (est, x1.2), 1.16 mOhm added to each
   pack branch (sim). It conducts braking current in reverse through the channel, so it meets the "no part that blocks
   braking current" limit.
2. **It protects only a reversed pack connected first.** Once one pack is on, the other pack's + pad is tied to VBAT
   through its 2 mOhm fuse, so that FET's gate is already driven and a reversed second pack closes an 8.4 V series loop (two 4.20 V packs)
   through both fuses: 320 A peak (sim), against the FET's 350 A pulsed rating (spec). A gate clamp on a BJT threshold
   cannot see it, because VDS stays under 0.4 V at that current; the FET only turns off when the collapsing bus has
   drained its gate, 0.51 ms later, and then avalanches: about 4.5 mJ (calc, 100 nH of pack-lead loop, est, at 300 A)
   against its 236 mJ rating (spec). Telling a fault from braking needs a 0.1 V-class comparator per pack, the rev B
   "window comparator". During a hard short at the Matrix pads the same gate drive sags to 1.94 V and each FET drops
   0.24 V at 160 A, about 38 W while the fuse clears, and its added resistance slows the c6 clearing time (not re-run).
3. **It does not fit.** A grid search (0.1 mm) for a clear 4.2 x 4.4 mm top-side site, clear of every courtyard, pad,
   hole and fiducial, 1.0 mm inside the outline, Y 15 or more, finds **none on the whole board** (calc,
   `fet_site.md`). Each pack needs about 42 mm2 (FET 18, NPN 10, three 0603 14) plus a 12 A path from its - pad, which
   today is GND pour. It needs the bank, a fuse or the socket group to move.
4. **It breaks the cost limit.** One new extended type (USD 3.07 feeder) plus 4 x USD 0.2435 and basic parts and joints:
   about USD 4.3, GBP 3.9 with VAT (calc), **GBP 46.9 against 45**.
5. Mass +0.09 g per board (est), joints 0.

**A30 keying.** No GNB drawing of the A30 is published (searched GNB and reseller pages, 29 Nov). Retailers give 15 A
continuous, 1.6 mOhm contact (spec, reseller). GNB says A30 and BT2.0 males both enter an A30 female, and Kiwi Quads
refers to "the notch in A30", so the housing is shaped, but no source shows that an A30 plug cannot enter reversed, and
a forum report has a BT2.0 entering a GNB27 socket reversed. More important: on this aircraft a reversal comes from the
four hand joints (pigtail to 1+, 1-, 2+, 2-). Keying cannot catch a swapped pigtail, and a FET catches it only when that
pack goes on first.

**Recommendation: no FET in rev A.** Add one bring-up check, before stage A of section 3, at zero cost: with nothing
plugged in, meter from each A30 pigtail's + contact (marked on the housing) to the VBAT test pad (continuity through
the fuse) and from its - contact to GND, then the reverse pairs (open). A swapped pigtail reads the other way round,
before any pack sees the bank. Do not rely on the 10 ohm stage A to find it: a reversed pack through 10 ohm charges the
polymer bank to about -4.3 V within about 40 ms (calc, 10 ohm x 880 uF). Keep the FET and comparator for rev B.

### 8b. XIAO turned 180 deg: pin key

The XIAO's two rows are 7 pins at the same Y, so a socket length difference keys nothing: turned 180 deg about
(0, 40.5), each row lands on the other socket's positions, and an extra empty position receives nothing either way.
A key must block one position that is empty only in the right orientation:

- **Clip the XIAO's D7 header pin** flush with the underside of its header plastic (stub 0.2 mm or less). D7 (GPIO44)
  is unconnected on the carrier (X1 pad 1, `unconnected-(X1-D7-Pad1)`) and unused by the firmware
  (`main_companion.cpp`: "not D6/D7"). No pin function changes.
- **Press a key pin into socket X1, contact 1, at (-7.62, 32.88)**: one 0.64 mm square 2.54 mm-pitch header pin, cut so
  its top sits 0.2 to 0.5 mm below the socket's top face. The contact is unconnected, so the metal touches no net.
- Right way round, D7's position is empty and the XIAO seats fully. Turned 180 deg, the XIAO's **D0 pin** (from
  (7.62, 48.12)) lands on (-7.62, 32.88) and stops on the key pin, with that corner held up by the full insertion
  depth (est 5 to 6 mm).
- Check once after keying: offer the XIAO reversed, without force; it must stand clear by 4 mm or more. Bring-up
  section 5 (USB arrow, D6 to 5VX open) stays.

Cost 0 with a spare header pin on hand (est), mass 0.00 g net (calc: a 6 mm brass key pin, about 0.02 g, replaces
about 0.02 g clipped from D7), joints 0, no board change.

A retainer key is weaker. The r3 retainer bridge spans X +/-10.05, Y 45.6 to 50.3, underside 15.25 mm above the
carrier, 0.05 mm over the USB-C (calc, `r3_build.retainer_body` against the r3 XIAO envelope). Turned round, the
antenna end sits there instead: its tallest item, the mated U.FL, is about 2.1 to 2.5 mm against the 3.2 mm USB-C
(est, not measured), so a printed key has under 1.1 mm of band to work in. Only worth drawing after the real XIAO's
far-end height and USB-C overhang are measured.

## 5. Side findings (not items 5 to 8)

1. **Duct gap.** `check_mech.py` tests only polygon vertices. Sampled densely, the outline comes to **1.215 mm** of the
   duct wall at (+/-12.00, 40.31) on that script's own convention (ducts at (+/-40.31, +/-40.31), wall 27.09), not 1.48.
   On the r3 body's layout (`r3_layout.py`: carrier dy 2.0, so ducts at board Y 42.31, wall 27.05) the minimum is
   **1.13 mm** at (+/-12.50, 46.87) (calc). Both are above the gate's 0.78 mm, but the "1.48 mm" figure in the release
   documents is not the minimum, and the whole tail side is duct-critical, not just the corner.
2. **Copper below Y 15.0.** The PACK1 track reaches Y 14.90 at X -11.04 against "no copper on either layer for Y below
   15.0" (calc, round track end under the P1+ pad).

## Files

All under `hardware/carrier/studies/rev_e_fab/`: `scratch/` (copy of the released board), `make_panel.py` and `panel/`
(panel board, PDF and SVG drawing, checks, DRC), `tie_search.py` and `tie_search.md`, `cap_marks.py` and `item7/`
(marked scratch board and DRC), `fet_site.py` and `fet_site.md`, `sim/` (decks, models, logs in `sim/out/`).
Sources read: JLCPCB help "How to add edge rails and fiducials", "Specifications for adding process edges and
positioning holes", "Terms and conditions of JLCPCB assembly service", "PCB assembly FAQs (part 2)", the PCB
capabilities page and the V-cut panelization guide; DOINGTER DOY150N02 datasheet V1.0; XNRUSEMI XR150N02F datasheet;
oscarliang.com A30 article; kiwiquads.co.nz A30 page; the EasyEDA library record of C133476.
