# PURSUIT-1: Fusion drawing package and simulation studies

Plan of 22 November 2026 for the lead engineer. It sets out everything needed to produce in Autodesk Fusion, as soon as
the Fusion model is complete: (1) the drawing set of the printed parts and the top assembly to ASME Y14.5-2018, and
(2) the Fusion Simulation studies (static, modal, drop, thermal). Section 3 lists what a professional drawing reviewer
would reject in the CAD as it stands, with the fix. Nothing in this plan is built, printed, measured or solved in
Fusion; every result it names is a prediction still to be made.

Tags. (spec) a value set by the CAD (params.json and the scripts), a data sheet, a standard, or a callout this plan
proposes for a drawing; (calc) arithmetic from tagged inputs, with the method given; (est) an estimate or assumption.
Where a table caption carries a tag, it covers every number in the table that has no tag of its own.

Notation (ASCII stand-ins for the symbols drawn in Fusion). A feature control frame is written
[SYMBOL | tolerance | primary | secondary | tertiary]. POS position, PROF profile of a surface, FLAT flatness,
PERP perpendicularity, PARA parallelism; dia the diameter symbol; (M) maximum material condition on a feature, or
maximum material boundary on a datum feature; a number in square brackets, [40.31], is a basic dimension (boxed on
the drawing); 4X four places; "upper / lower" marks the two segments of a composite frame. Coordinates are frame
axes: x forward (camera end), y left, z up from the bed face, origin at the centre of the four motor axes, mm.

## 0. Basis and the state of the CAD

Read for this plan (file times 22 Nov 2026 unless stated): cad/frame_b/params.json (17:23), frame.py (16:59),
canopy.py (16:51), stand.py (17:13), plates.py (17:23), vision_tray.py and pod_locate.py (16:59), onboard_parts.py
(17:07), the new tof_mounts.py (16:56) and airflow.py (16:59); out/checks.json (17:08), checks_canopy.json (17:11),
checks_vision.json (17:12), checks_tof.json (17:09), checks_airflow.json (17:10), mass_table.json, the FE outputs in
out/, out_stand/checks.json (17:19), out_aero/checks_aero.json (21 Nov); the eight sheets dwg_*.pdf in
pursuit1_design_record/sheets (rendered and read); docs/review/DECISIONS_2026-11-22.md; docs/review/REVIEW_2026-11-21.md
(airframe AF, manufacturing MA and propulsion PROP findings); docs/record/notes/fe.md, drop_fatigue.md and heat.md.
The print STLs were scanned for faces that would print in mid-air (downward faces above the plate).

The CAD changed several times while this plan was written: cell_y 3.5 (the cell, saddles, latch arms, end stops and
canopy sit 3.5 toward +y), latch_y 20.5, end_stop_x 18.0, xt30_y0 -36.5; the thrust stand gained 1.2 mm counterbores,
a board seat and a 30-coin pocket; the range brackets now come from tof_mounts.py; plates.py now defines six plates
(PLATE_4 onboard mounts, PLATE_5 canopy in PLA or PETG, PLATE_6 spare frame), not yet sliced. At 17:25 all five FAILS
lists (checks, canopy, vision, tof, airflow) and the stand's were empty. Numbers below are from that state. Wherever a value follows a parameter, the parameter name is given so the
drawing takes the frozen value, not the one printed here.

Release rule (spec): a drawing or a study is released only from a frozen model whose FAILS lists are all empty, and
its title block names that model revision and the hash of its print file.

Key numbers at 17:12. Masses: frame 24.74 g, feet 4 x 0.195 g, canopy 3.64 g, camera adapter 0.70 g, vision tray
1.80 g, front range bracket 0.71 g (all calc, 1.24 g/cm3); all-up mass 131.34 g, 132.65 g with the optional rear
sensor (est, mass_table.json); centre of gravity (-0.25, -0.13, 15.20) mm (calc); PER-02 re-based to 130 g (spec,
DECISIONS section 2). Rotor: prop plane z 11.6, throat dia 52.5, nominal tip gap 0.85 (spec); worst-case tip
clearance 0.307 mm and RSS 0.578 mm (calc, checks.json). Overall frame 139.7 x 139.7 x 20.5 (calc).

The sheets of 21 to 22 Nov (PUR-FRM-001 to 005, PUR-TST-001 to 003) are first-angle, A3 and A4 with ISO 7200 title
blocks, marked "Not toleranced", carry v3.4 masses (23.56 g frame) and show the 5IN1 II board and the C04 camera. This
set supersedes all of them.

## 1. Drawing package

### 1.1 Standards

| Standard | Used for |
|---|---|
| ASME Y14.5-2018 (R2024) | dimensioning and tolerancing; quoted in every tolerance block |
| ASME Y14.1-2020 | sheet sizes and format: B 17 x 11 in (432 x 279 mm), A 11 x 8.5 in (279 x 216 mm), both landscape; title, revision, tolerance and application blocks; zones |
| ASME Y14.2-2014 | line types and lettering |
| ASME Y14.3-2012 | third-angle projection, view placement, sections and details |
| ASME Y14.24-2020 | drawing types: a detail drawing per printed part, an assembly drawing for the aircraft |
| ASME Y14.34-2013 (R2024) | parts list, find numbers, balloons |
| ASME Y14.35 (2014; a 2025 edition is published) | revision letters and the revision block |
| ASME Y14.41-2019 (a 2026 edition is published) | the 3D model as the authority for undimensioned nominal geometry |
| ASME Y14.46-2022 | product definition for additive manufacturing: build orientation, support and post-processing notes |
| ASME Y14.100-2017 | drawing practice: noun-first titles, note wording |
| ISO 965-1 | M2 6H internal thread minor diameter 1.567 to 1.679 mm (spec), used for the motor locating pins |

Y14.5-2018 points that matter here: concentricity and symmetry no longer exist (use position or profile); MMB on
datum features; "ALL OVER" for the general profile; metric values carry no trailing zeros, and a bilateral tolerance
has the same number of decimals on both sides (52.5 +0.1/-0.2).

### 1.2 What makes the set read as professional

The owner's brief: the clearest and easiest to understand drawings, professional, nothing that looks like a default
CAD export. Rules for every sheet (spec):

1. One title block, revision block and tolerance block design across the set; every field filled; no "-" fillers,
   no "Not toleranced", no unused fields.
2. Third-angle symbol in the title block. Views placed by projection and aligned; each view titled under it with its
   scale ("SECTION A-A, 2:1"). View and section letters from A, skipping I, O and Q.
3. Every dimension placed by hand where it says something: grouped by function next to the view that shows the
   feature best; located features dimensioned with basic dimensions from the datums, never chained; no dimension to
   a hidden line; no duplicate dimensions; centre marks on every hole; centre lines on every revolved feature.
4. Lettering uppercase, one sans font: 3.5 mm notes and dimensions, 5 mm view titles, 6 mm drawing number. Lines per
   Y14.2: visible 0.6 mm, hidden, centre and phantom 0.3 mm. Filled 3:1 arrowheads. Leaders straight at 30, 45 or 60
   deg, never crossing.
5. The shaded isometric in the same place on every sheet (upper right), same style (light grey shading with visible
   edges, no dimensions), titled "ISOMETRIC, FOR ORIENTATION, 1:2" (or the scale used).
6. Thin walls (0.6 to 1.2 mm) in sections filled solid, not hatched (Y14.2 allows it); other sections hatched at 45 deg.
7. Notes short, numbered, imperative; local notes as flag notes (number in a triangle) at the feature.
8. Numbers rounded the same way everywhere: overall sizes to 0.1, toleranced sizes to their tolerance's decimals,
   masses to 0.01 g with "(CALC)".
9. No default labels ("Base View 1"), no mixed units, no hidden-line clutter in the isometric, no sketch leftovers.
10. Print each B sheet at 100 % on 11 x 17 in (or A3 with "PRINTED ON A3, DO NOT SCALE") and read it on paper before
    release: every number legible at arm's length.

### 1.3 Sheet list

Table (spec).

| Drawing | Title (noun first) | Size | Sheets | Scales | Replaces |
|---|---|---|---|---|---|
| P1-ASM-001 | AIRCRAFT, PURSUIT-1, TOP ASSEMBLY | B | 2 | 1:1, 1:2 | PUR-FRM-004 |
| P1-FRM-001 | FRAME, UNIBODY, LIP-DUCT GUARDS | B | 4 | 1:1, 2:1, 5:1, 10:1 | PUR-FRM-001, PUR-FRM-002 |
| P1-FRM-002 | FOOT | A | 1 | 5:1, 2:1 | PUR-FRM-005 |
| P1-CAN-001 | CANOPY | B | 2 | 1:1, 2:1, 5:1 | PUR-FRM-003 |
| P1-VIS-001 | ADAPTER, CAMERA, GC4653 | A | 1 | 5:1, 2:1 | new |
| P1-VIS-002 | TRAY, VISION BOARD | A | 1 | 2:1, 5:1 | new |
| P1-RNG-001 | BRACKET, FRONT RANGE SENSOR | A | 1 | 5:1, 2:1 | new |
| P1-RNG-002 | BRACKET, REAR RANGE SENSOR (OPTIONAL) | A | 1 | 5:1, 2:1 | new |
| P1-TST-001 | STAND, THRUST, ONE MOTOR | B | 1 | 1:1, 5:1 | PUR-TST-001 |
| P1-TST-002 | COUPONS, GUARD, A TO D | B | 1 | 1:1, 5:1 | PUR-TST-002 |
| P1-TST-003 | COUPONS, FIT | B | 1 | 2:1, 5:1, 10:1 | PUR-TST-003 |

Sixteen sheets. Only ASME preferred scales (1:2, 1:1, 2:1, 5:1, 10:1). The Fusion model already in progress,
cad/fusion/P1-FRM-001_wip.f3d, uses this numbering; name every Fusion component by its part number so the parts list
fills itself.

### 1.4 Title block, revision block, application block

Title block (lower right), fields and content (spec):

| Field | Content |
|---|---|
| Design activity | PURSUIT-1, the owner's name as on the current sheets |
| Title | noun first, uppercase, as in the sheet list |
| Drawing number | P1-xxx-nnn |
| Size, sheet | B or A; SHEET n OF m |
| Scale | the principal view's scale; other views titled with their own |
| Revision | first release A; drafts carry PRELIMINARY in a band across the title block |
| Drawn, checked, approved | initials and ISO date (2026-mm-dd) each; the checker is a second person; until checked the sheet stays PRELIMINARY |
| Material | BAMBU LAB PLA BASIC, BLACK (TDS V2.0) |
| Finish | AS PRINTED, NO COATING |
| Mass | from the Fusion physical material at 1.24 g/cm3, "24.74 G (CALC)" style |
| Model | Fusion file and version, and the first 8 characters of the SHA-256 of the exported STEP |
| Print file | the released 3MF plate file and the first 8 characters of its SHA-256 |
| Projection | third-angle symbol |
| Standard | INTERPRET PER ASME Y14.5-2018 |

Revision block (upper right): REV, ZONE, DESCRIPTION, DATE, APPROVED (Y14.35). Application block (left of the title
block): NEXT ASSY P1-ASM-001, USED ON PURSUIT-1. Zones on the border per Y14.1 for the sheet size.

### 1.5 General tolerance block and standard notes

General tolerance block, left of the title block (spec; the basis is section 2.2 of this plan and the process
capability estimates below):

    UNLESS OTHERWISE SPECIFIED:
    DIMENSIONS ARE IN MILLIMETERS
    LINEAR: 0.5 TO 30 +/-0.2   OVER 30 TO 120 +/-0.3   OVER 120 +/-0.5
    ANGLES: +/-1 DEG
    HOLES WITH AXIS ALONG THE BUILD DIRECTION: +0.1/-0.2
    HOLES WITH AXIS ACROSS THE BUILD DIRECTION: +0.1/-0.25
    ALL SURFACES: [PROF | 0.4 | A | B] ALL OVER (THE PART'S PRIMARY FRAME)
    INSIDE CORNERS IN PLAN: R0.2 MAX AS PRINTED
    INTERPRET PER ASME Y14.5-2018. DO NOT SCALE DRAWING.

Why these values are honest for a Bambu Lab P1S with a 0.4 mm nozzle and PLA (all est until the first prints are
measured): placement of features in one print repeats to a few hundredths of a millimetre, so position between
nearby features is better than size; the size of an outer feature holds about +/-0.1; holes along the build direction
print 0.1 to 0.2 small (polygon chords and bead squeeze); holes across it sag 0.1 to 0.2 at the crown; heights come in
0.20 layers with about 0.05 of first-layer squeeze; PLA shrinks about 0.2 to 0.3 %, which is 0.3 to 0.4 mm over
the 140 mm frame; a 0.4 nozzle leaves inside corners in plan at about R0.2.

Standard notes (numbered N1 to N9, placed on every printed-part sheet; part-specific notes continue from N10):

    N1  MATERIAL: BAMBU LAB PLA BASIC, BLACK (BAMBU TDS V2.0). DRY 55 C FOR 8 H IF THE SPOOL HAS
        BEEN OPEN ABOVE 20 % RH.
    N2  PROCESS: FUSED FILAMENT FABRICATION, BAMBU LAB P1S, 0.4 MM NOZZLE 220 C, TEXTURED PEI PLATE
        55 C, 0.20 MM LAYERS. SLICE ONLY FROM <PLATE FILE>.3MF, SHA-256 <8 CHARS>; NO PROFILE CHANGE.
    N3  BUILD ORIENTATION: AS THE ISOMETRIC, FACE <DATUM> ON THE PLATE. SUPPORTS: <NONE / AS STATED>.
        BRIM: AS IN THE 3MF.
    N4  POST-PROCESS: PEEL THE BRIM; REMOVE THE FIRST-LAYER FLARE ON OUTSIDE EDGES WITH A DEBURRING
        BLADE, 0.2 MAX; REMOVE STRINGS. DO NOT CUT, SAND OR HEAT ANY DATUM FEATURE OR CTF FEATURE.
    N5  INSPECT EVERY PART: EACH CTF BY THE METHOD IN THE CTF TABLE; ALL OTHER FEATURES BY EYE
        AGAINST THE MODEL. RECORD PART NUMBER, REV, PRINT DATE, PLATE HASH AND EACH CTF VALUE.
    N6  REJECT: LAYER SEPARATION, GAPS IN A WALL, STRINGS IN A FUNCTIONAL OPENING, WARP BEYOND THE
        DATUM A FLATNESS, ANY CTF OUT OF TOLERANCE.
    N7  NOMINAL GEOMETRY OF UNDIMENSIONED FEATURES PER MODEL <FILE, VERSION> (ASME Y14.41).
    N8  MARK: DEBOSS "<PART NO> <REV>" 0.2 DEEP, 1.5 HIGH, ON <FACE>, CLEAR OF DATUM AND CTF FEATURES
        BY 2 MIN.
    N9  MASS <x> G (CALC, 1.24 G/CM3), FOR INFORMATION.

Process facts behind N1 to N3 (spec): the Bambu TDS V2.0 gives drying 55 C for 8 h, storage under 20 % RH, nozzle 190
to 230 C, maximum overhang 55 deg and maximum bridge 30 mm; the released plates are sliced at 220 C on the textured PEI
plate at 55 C (plates_report.json; the TDS lists a 35 to 45 C bed for its specimens). The frame and coupons use three
walls of 0.42 and 0.45 mm lines (the 0.84 guard wall is two 0.42 lines), 4 top and 3 bottom layers and 20 % gyroid in
thick features (drop_fatigue.md section 2, from PLATE_2_frame.3mf).

CTF flag: a box "CTF-n" beside the callout. Every sheet with a CTF carries a CTF table: number, characteristic,
requirement, method and gauge, frequency (every part). Gauges assumed: 150 mm digital calliper with depth rod,
feeler set 0.03 to 1.0 mm with a 0.40 and a 1.00 blade, drill shanks as pin gauges, a flat glass plate or tile, a
10x loupe, a 0.01 g scale (review B5 lists the same).

### 1.6 Datum strategy for the printed parts

1. Primary datum: the face printed on the plate when it is also a mating or reference face (frame bed face, canopy
   skirt, tray pad, adapter and bracket front plates); the mating face when the print face is not functional (the
   foot's shoulder).
2. Secondary: the feature that locates the part on its mate (motor bores, pins, pilot pairs, latch windows).
3. Tertiary only where the secondary leaves rotation free; a pattern datum (2X or 4X) gives rotation by itself.
4. No datum on a surface the process leaves uncertain: top skins, the wall seam, support-contact faces, tie-bar stubs.
5. CTF features toleranced directly to the datums that carry the function, so one frame answers one question.

### 1.7 P1-FRM-001 FRAME, UNIBODY, LIP-DUCT GUARDS (B, 4 sheets)

Mass 24.74 g (calc). Print bed face (datum A) down, lips up, no supports, brim as PLATE_2.

Datum reference frame (spec):

| Datum | Feature | Why |
|---|---|---|
| A | bed face: underside of the core plate, webs, pods, spoke feet and guard flanges (the printed first layer) | the frame is printed on it, inspected on it and stands on it; every height (pod seats, prop plane, standoffs, saddles, guards) is measured from it; the flattest face on the part |
| B | 4X dia 3.5 motor bores (motor_bore_d), as a pattern | coaxial with the four motor axes and throats by construction; holes built along z are the roundest features on the part; as a pattern they give the origin and the clocking at once, and the origin is the CAD origin, so every basic dimension on the drawing is the coordinate in params.json and checks.json |
| D, E, F, G | the two locating pins of pods 1, 2, 3, 4 (2X dia 1.5 each), each pair its own datum | the pins, not the bore or the screws, centre the motor on the pod (pod_locate.py); referencing each throat to its own pins puts the radial tip gap into one feature control frame |

Pods are numbered as the CAD: pod 1 at 45 deg (+x, +y), 2 at 135, 3 at 225, 4 at 315 deg. Pin axis along x on pods 1
and 3, along y on pods 2 and 4 (motor_m2_phase_deg 90).

Feature control frames (spec):

| Feature | Callout | Why the value is honest for FDM PLA |
|---|---|---|
| Datum A | [FLAT \| 0.2] | a 140 mm part on a textured PEI plate with bed-mesh levelling lies flat to about 0.1 to 0.2 (est); PLA warps little on a 55 C bed; a tighter value cannot be checked with a feeler on glass |
| Datum B | 4X dia 3.5 +/-0.1 THRU; [POS \| dia 0.3 \| A] | holes along z hold about 0.1 on size (est); over the 114 mm wheelbase a 0.2 to 0.3 % shrink moves a bore 0.11 to 0.17 radially (calc: 57 x 0.002 to 0.003), inside a 0.3 zone; the bore only clears the shaft clip, so its position moves thrust lines, not fits |
| Pins (CTF-3), each pod | 2X dia 1.5 +0/-0.1, 1.0 +/-0.1 above the pod top; upper [POS \| dia 0.3 \| A \| B] / lower [POS \| dia 0.05 (M) \| A] | the lower segment holds the pair's virtual condition at 1.55 (calc), under the 1.567 smallest minor diameter of the motor's M2 6H threads (spec, ISO 965-1), so the motor drops on; two features 9 mm apart in one print repeat to a few hundredths (est), and (M) turns the expected undersize (to 1.40) into bonus; the upper segment only places the motor in the frame |
| Throat (CTF-1), each guard | dia 52.5 +0.1/-0.2 over the band [10.1] to [12.6] above A (chain line), the +y seam relief excluded; [POS \| dia 0.1 (M) \| A \| D] (E, F, G for pods 2 to 4) | virtual condition 52.2 (calc) leaves 26.10 mm of radius at true position; the worst blade reach from the pins' axis is 25.40 + 0.15 (prop radius, tol_prop_r) + 0.14 (motor float on 1.40 pins in 1.679 threads) + 0.05 (runout) + 0.053 (frame deflection at full thrust) = 25.79 (calc), so the worst clearance is 0.31 (calc), the 0.307 of checks.json, over the 0.30 minimum (tip_clearance_min, spec). A closed perimeter loop holds about +/-0.1 on diameter (est); -0.2 is the band of review item 27 (AF-04). dia 0.1 is the stack's own 0.05 radial pin-to-throat term (tol_pin_position): tight for FDM, but in one print the toolpath sets it, not the extrusion (est); the 0.40 feeler test at assembly is the functional proof. D at RMB, because the motor's float on its pins is already a term of the stack |
| Throat form | Rule #1 (perfect form at MMC 52.3); no separate circularity | the envelope at 52.3 is the clearance requirement itself |
| Pod tops (CTF-2), 4X | [PROF \| 0.2 \| A] at [1.6] above A | eight 0.20 layers with first-layer squeeze and a top skin: about +/-0.1 (est). The function (motor screw protrusion 1.40 max against the winding, AF-07) is checked per screw at assembly, because the screw length alone varies +/-0.2 (review item 26) |
| Motor screw holes | 12X dia 1.8 +/-0.1 THRU, 3 per pod on [dia 6.6] at [a + 45], [a + 165], [a + 285] deg (a = pod angle); [POS \| dia 0.2 (M) \| A \| D] (E, F, G) | fixed-fastener sum H - F = 1.70 - 1.40 = 0.30 (calc); 0.2 to the frame leaves 0.1 for the motor's own pattern (est) |
| Standoffs | 4X dia 4.5; tops [PROF \| 0.2 \| A] at [4.6]; pilots 4X dia 1.2 +/-0.1, 4.0 deep from the top (0.6 floor at A); [POS \| dia 0.2 \| A \| B] on a [25.5] square centred on B | M1.4 self-tappers through the board's holes (size MEASURE, about 1.6 est): fixed-fastener sum about 0.2 (calc), all to the frame because PCB holes are drilled to about +/-0.05 (est) |
| Foot holes | 4X dia 2.2 +/-0.1, 1.0 +/-0.1 deep from A; [POS \| dia 0.4 \| A \| B] at [21.20], [21.20] (foot_r 29.98 on the diagonals) | the dia 1.6 foot pin is glued with 0.3 radial clearance; position sets only the stance |
| Cell saddles (CTF-5) | 2X seat [PROF \| 0.3 \| A \| B]: R10.3 (batt_w / 2 + saddle_pad_t) about an axis [24.4] above A on x [0]; centre planes at y = cell_y +/- latch_y ([24.0] and [-17.0]) | two 1.2 mm free-standing walls 13 to 17 mm tall lean, and their arcs step with the layers: +/-0.15 is honest (est); the 1 mm foam pad absorbs it, and the canopy pad preload at the upper latch stop stays about 0.20 to 0.50 (calc: 0.346 +/- 0.15, checks_canopy.json) |
| End stops (CTF-5) | inner faces [PROF \| 0.3 \| A \| B] at y = cell_y +/- (cell_len_caps / 2 + end_stop_gap) ([36.9] and [-29.9]) | the same thin-wall argument; the 0.5 end gap stays 0.35 to 0.65 (calc) against a 65.8 mm tabbed cell (MEASURE) |
| Latch nubs (CTF-4) | 4X [PROF \| 0.2 \| A \| B]: underside [18.3] above A (to move to 18.4, section 3 item 6), outer face [10.0] from x = 0, flat [0.2] | features on a 17.8 mm free-standing arm hold about +/-0.1 (est); the canopy engagement of 0.4 (calc) stays 0.3 to 0.5 with the canopy's own +/-0.1 |
| Camera slot | 14.7 +/-0.15 between the cheeks | the adapter bars and bracket arms are 14.3 over their outer faces (14.3 +0/-0.2 on their drawings): at least 0.25 total clearance (calc) |
| Pivot and range-bracket holes | each a coaxial pair, 2X dia 2.3 +0.1/-0.25 THRU both cheeks (built across z), at [29.0], [16.5] and at [30.5], [6.0] (x, z); upper [POS \| dia 0.3 \| A \| B] / lower [POS \| dia 0.1 \| A] | the upper segment places the camera and the range sensor; the lower keeps the two holes of a pair on one screw line, which is what assembly needs: the mating pilots float with their part, so an M2 (2.0) passes two holes coaxial within 0.1 even at the 2.05 minimum size (calc). Holes across the layers sag at the crown (est): drill to 2.3 by hand if a 2.0 shank does not pass both |
| Tray holes | 2X dia 2.0 +0.1/-0.2 THRU at [-27.6], [+/-7.6]; [POS \| dia 0.2 (M) \| A \| B] | fixed-fastener sum 1.8 - 1.4 = 0.4 at the hole's minimum (calc), split 0.2 to the frame and 0.2 to the tray pilots |
| Guard section, each | [PROF \| 0.3 \| A \| D] (E, F, G) on the lip, nose, chamfer and outer wall | aerodynamic shape; 0.3 is far inside the scale of the CFD lip study's differences (est) |
| Everything else | general [PROF \| 0.4 \| A \| B] ALL OVER | section 1.5 |

CTF table (spec):

| CTF | Characteristic | Requirement | Method and gauge |
|---|---|---|---|
| 1 | throat, each guard | 52.3 to 52.6 at [11.6] above A, POS as above | calliper inside jaws at 11.6 above A at three angles 60 deg apart; at assembly the 0.40 feeler test of P1-ASM-001 CTF-A2 |
| 2 | pod seat height | 1.5 to 1.7 at each screw hole | calliper; screw protrusion at assembly, P1-ASM-001 CTF-A1 |
| 3 | locating pins | dia 1.40 to 1.50; motor drops on | calliper; the GTS base drops onto both pins by hand and all three M1.4 start by hand |
| 4 | latch nubs | proud 0.4 to 0.6, underside height | calliper; the canopy snaps on and holds on all four arms (after the plate 3 snap coupon passes) |
| 5 | cell bay | end-stop faces 66.5 to 67.1 apart; saddle seat height | calliper; the tabbed cell on its pads drops in, a 0.30 feeler passes at each end, a 0.70 does not |
| 6 | datum A | flat within 0.2 | frame on glass; a 0.20 feeler does not pass under a pod, a guard flange or the core |
| 7 | seam | every throat seam inside its +y relief | 10x loupe; none on the throat band |

Dimensions grouped by function (spec):

1. Rotor and guard: motor axes [40.31] from B on each axis (wb 114 on the diagonals, [80.61] square); pod dia 16.0
   x 1.6; bore, pins and screw holes as above; prop plane [11.6] REF (pod top 1.6 + motor_seat_h 9.0 +
   prop_above_seat 1.0, both MEASURE on the real motor); throat band; lip: straight throat to [12.6], bellmouth R2.5
   to the flat top at [15.1], nose R0.5 to dia 59.1 at [14.6], 45 deg chamfer down to the outer wall dia 54.18 at
   12.14 REF, wall 0.84 REF (two lines), flange dia 56.18 x 1.6; diamonds 18X 5.2 x 5.2 at 45 deg between [2.4] and
   [7.6], phased a + 10 deg + k x 20 deg so each spoke lands on a strut; seam relief V 2.4 wide x 0.25 deep at +y
   from [7.9] to [12.6] with the outer boss 3.4 x 0.25; spokes 3X per pod (a + 180, a +/- 60 deg), teardrop 4.0
   high, top R0.6, foot 0.8 (1.2 over the first 3.0 from the pod rim), root fillets R1.0 in plan; keel 1.2 thick,
   4.0 high at r 8 rising to 7.0 at r 11 and on to the wall; wire notch 2.6 x 3.6 from A at a + 180 + 17.2 deg.
2. Flight board mount: standoffs and pilots; ribs 4X 1.2 x 2.2 REF along the diagonals (0.8 under the standoff tops,
   calc); centre hole dia 14.
3. Cell bay: saddles, end stops (1.2 thick, 45 deg flanks to x +/-end_stop_x into the guard walls, bearing edge R6.8
   about the cell axis, lead slot 8.8 x 4.4 at A), latch arms 3.5 x 3.0 from [1.6] to [19.4] with the R9.6 relief
   about the cell axis, nubs; strap slots 2X 2.2 x 11.0 THRU at x [+/-21.0]; JST-SH cradle rails 0.8 x 3.0 high,
   lips 0.3 x 0.5, gap 4.9 (for the optional status light).
4. Camera and range mounts: cheeks 1.2 thick from x [16.5] to the R4.0 boss about the pivot (top 20.5 REF); slot;
   pivot and range-bracket holes.
5. Vision tray mount: rear tongue x [-23.5] to [-31.5], 20.0 wide, 1.6 thick, R1.5 corners, R2.5 root fillets;
   tray holes.
6. Ground contact: foot holes; datum A flatness.

Views and sections:

- Sheet 1 (general arrangement, 1:1): PLAN VIEW (principal, looking down -z, camera end +x to the right, +y up the
  sheet) with datum A (edge view in the side view), datum B on the four bores, pod numbers, an x-y-z triad and
  "CAMERA END" arrow; VIEW FROM -Y below it and VIEW FROM +X to its right (third angle); shaded isometric 1:2; overall
  sizes REF; the notes block and a CTF index pointing to sheets 2 to 4.
- Sheet 2 (rotor and guard): SECTION A-A, 2:1, along the pod 1 diagonal through the motor axis (keel, pod, rib, guard,
  foot hole); DETAIL B, 10:1, the guard wall from A-A with the throat band chain line, the lip, nose, chamfer, flange
  and the prop disk dia 50.8 as a phantom REF; DETAIL C, 5:1, plan of pod 1 with datum D, the bore, the screw holes,
  spoke angles, root fillets and the wire notch; DETAIL D, 10:1, plan section at [10.0] through the +y wall of guard 1
  (seam relief and boss); VIEW E, 2:1, outside elevation of guard 1 (diamond band, notch); a table of pods 2 to 4
  (datum letter, pin axis, notch angle).
- Sheet 3 (cell bay and board mount, 2:1): PLAN of the core region with the standoffs, saddles, end stops, latch arms,
  cradle, strap slots and the rear tongue; SECTION F-F at x = 0 (saddles, end stops with lead slots, cell dia 18.6 x
  65.8 phantom REF); SECTION G-G through the +y latch arms and saddle; DETAIL H, 10:1, the nub.
- Sheet 4 (camera, range and tail mounts, ground contact, tables): VIEW FROM -Y of the cheeks, 2:1; SECTION J-J across
  the cheeks at x = 29.0; DETAIL K, 5:1, a foot hole; DETAIL L, 2:1, the rear tongue; HOLE TABLE (tags H1 to H27 with
  x, y, size, depth, quantity and frame: 4 bores, 12 screw holes, 4 pilots, 4 foot holes, the centre hole, 2 tray
  holes; the cheek holes in the side view); the CTF table; the notes.

Notes: N1 to N9 (plate PLATE_2_frame.3mf; face A down; supports none; mark on the bed face beside the rear tongue,
clear of the taped boards); N10 WALL SEAM POSITION BACK (+Y): EVERY THROAT SEAM MUST START INSIDE THE +Y RELIEF ON
ALL FOUR GUARDS; N11 FEET: P1-FRM-002, 4 OFF, BONDED AT ASSEMBLY; N12 THE RING-GUARD VARIANT (FRAME_GUARD=ring) IS
NOT COVERED BY THIS DRAWING.

### 1.8 P1-FRM-002 FOOT (A, 1 sheet)

Mass 0.195 g (calc). Four per aircraft. Print sole down, pin up, no supports.

Datums: A the shoulder (the top face of the cone, which seats on the frame's bed face: the mating face); B the pin
axis (it locates the foot in the frame hole).

| Feature | Callout | Why |
|---|---|---|
| Sole face | [PARA \| 0.1 \| A] | the sole is the build face, the shoulder the last top layer: about 0.1 over dia 7 (est) |
| Height A to sole (CTF-F1) | 8.0 +/-0.1 | forty 0.20 layers; it sets the floor clearance: with rigid feet the static clearance is 3.30 against 3.42 required, with the four-layer foam soles 7.26 against 6.55 (calc, checks.json floor), so the soles are mandatory and the height must not drop |
| Pin | dia 1.6 +/-0.1; [PERP \| dia 0.1 \| A] | a vertical pin built along z |
| Pin length (CTF-F2) | 0.8 +0/-0.2 (proposed, section 3 item 6) | the pin must never bottom in the 1.0 blind hole, so the shoulder seats |
| Cone, sole | dia 5.2 to dia 4.0 over 7.0; sole dia 7.0 x 1.0 | general |

Views: SIDE VIEW 5:1 (half section through the axis), VIEW FROM BELOW 2:1 (sole), shaded isometric 2:1. Notes N1
to N9 (PLATE_2_frame.3mf; sole down; mark: none, the part is too small; record the batch on the frame's sheet), N10
BOND INTO THE FRAME WITH THIN CA, SHOULDER ON DATUM A OF P1-FRM-001; N11 FIT THE FOAM SOLE (P1-ASM-001 FIND 41).

### 1.9 P1-CAN-001 CANOPY (B, 2 sheets)

Mass 3.64 g (calc). The canopy is built about the cell and moved cell_y along y; its own frame below has the window
pattern centre at the origin. Print skirt (datum A) down, outer brim 3 mm, tie bars on, no supports (45 deg roof
inside the TDS 55 deg overhang limit), on its own plate, PLATE_5_canopy_PLA. With the status light not fitted
(status_light_fitted false) it prints in one material; if fitted, the ridge band and its wedges print natural PLA from
AMS slot 2. plates.py also holds PLATE_5_canopy_PETG, the fallback if the thermal gate TH-1 fails (canopy_material);
that variant needs its own material note (Bambu PETG Basic) and a revision of this drawing.

Datums: A the skirt plane (the build face; every height of windows, slits and gussets is measured from it); B the 4X
latch windows as a pattern (they hook the frame's nubs and set the canopy's x-y place on the aircraft).

| Feature | Callout | Why |
|---|---|---|
| Datum A | [FLAT \| 0.3] | a single-line 0.6 mm shell 80 mm long: about 0.2 to 0.3 of warp and skirt waviness (est) |
| Windows (datum B, CTF-C1) | 4X 3.2 +/-0.1 (along y) x 1.4 +/-0.1; bottom edge [1.8] above A (9 layers); pattern [41.0] along y (2 x latch_y), on both flanks; [POS \| 0.2 \| A] | the bottom edge on a layer boundary; with the frame nub at 18.3 the canopy floats 0.5 (calc) before the window catches the nub |
| Flank inner faces at the tabs (CTF-C2) | [PROF \| 0.2 \| A \| B], half-width [9.6] | snap engagement 0.4 (calc) and the 0.1 nominal clearance to the latch-arm faces at 9.5; the tab flexes 0.45 by design, so a touch at the low limit is acceptable |
| Tab ligaments (CTF-C3) | 1.0 min each side of each window | two 0.42 lines (canopy.py asserts it) |
| Slits | 8X 0.6 wide from the skirt to [13.0] above A, round ends R0.45 | tab length 10.5 (calc) for 0.37 % strain at 0.45 deflection (calc, checks_canopy.json) |
| Gussets (CTF-C4) | lower faces [PROF \| 0.2 \| A \| B], tips 0.3 off the cell (phantom REF) | the 1.0 foam pad stays preloaded about 0.20 to 0.50 at the upper latch stop (calc) |
| Strap notches | 2X 10.6 wide (strap_w + 0.6) at local y [-cell_y], to [13.35] above A | the strap passes with 0.25 (calc, MEASURE the strap) |
| Vents | 20X 4.0 x 1.2 at the skirt edge, 10 on each flank, local y [+/-2], [+/-7], [+/-12], [+/-26], [+/-31] | general |
| Envelope | width 20.4, length 80.3, height 23.0 above A (REF); wall 0.6; roof 45 deg; inner apex R3.0; end domes 7.0 long, tip wall 0.8 | general profile 0.4 |

Views: sheet 1 at 1:1: SIDE VIEW (the +x flank, principal: windows, slits, vents, notch), TOP VIEW above it, END VIEW
FROM +Y, shaded isometric 1:2; SECTION C-C, 2:1, at the window pair (flank, tab, gusset, roof, ridge band). Sheet 2:
DETAIL D, 5:1, window and tab with slits and ligaments; SECTION E-E, 5:1, through a gusset; DETAIL F, 5:1, a tie bar
(phantom, "REMOVE"); SECTION G-G, 2:1, through an end dome.

Notes: N1 to N9 (PLATE_5_canopy_PLA.3mf; skirt down; mark inside the -y dome); N10 TIE BARS 0.4 HIGH ACROSS EVERY SKIRT
OPENING AS PRINTED: CUT FLUSH (+0/-0.1 TO THE SKIRT) WITH FLUSH CUTTERS, NO NICK INTO THE FLANK; N11 STATUS LIGHT NOT
FITTED: THE RIDGE BAND PRINTS BLACK WITH THE BODY; N12 CHECK THE SNAP ON THE PLATE 3 COUPON FIRST (10 CYCLES, NO CRACK
AT THE TAB ROOT OR LIGAMENTS).

### 1.10 P1-VIS-001 ADAPTER, CAMERA, GC4653 (A, 1 sheet)

Mass 0.70 g (calc). Print the plate front face (datum A) down, bars up, no supports (the bars' lower edge rises at
about 41 deg, onboard_parts.py).

Datums: A the plate front face (the camera board is taped flat to it, so the lens axis is normal to it); B the 2X
M2 pilot pair, coaxial on the pivot axis (the tilt axis that places the camera on the frame); C the mid-plane of the
bars' outer faces (centres the camera on the frame's x-z plane).

| Feature | Callout | Why |
|---|---|---|
| Datum A | [FLAT \| 0.1] | the build face, 18 x 18 (est) |
| Pilots (datum B) | 2X dia 1.6 +0.1/-0.25 (built across z), a coaxial pair; [POS \| dia 0.1 \| A] at [6.2] behind A | M2 x 5 self-tap into them through the cheeks; 0.1 matches the cheek holes' coaxiality so one screw line passes all four holes |
| Bars (CTF-V1) | outer faces 14.3 +0/-0.2 | the 14.7 +/-0.15 frame slot leaves at least 0.25 (calc) |
| Pivot axis to A (CTF-V2) | axis B [PARA \| 0.1 \| A] | the camera's yaw: 0.1 over the 14.3 span is 0.4 deg (calc), inside what the lens calibration takes |
| Plate outline and window (CTF-V3) | [PROF \| 0.2 \| A \| B \| C]; lens axis [9.5] above B (gc4653 axis_z 26.0 against the pivot at 16.5) | the camera height above the frame |
| Rear ends of the bars | R3.5 about B | they swing clear in the slot through 0 to 20 deg |

Views: FRONT VIEW (on A) 5:1, VIEW FROM +Y and TOP VIEW 5:1, shaded isometric 2:1. Notes N1 to N9
(PLATE_4_onboard_mounts.3mf; A down; mark on a bar's inner face); N10 TAPE THE CAMERA BOARD FLAT TO DATUM A WITH 1.0 FOAM TAPE; N11 SET THE
TILT, THEN SCRIBE A WITNESS LINE ACROSS A BAR AND THE CHEEK (REVIEW AF-09).

### 1.11 P1-VIS-002 TRAY, VISION BOARD (A, 1 sheet)

Mass 1.80 g (calc). Print the pad underside (datum A) down on PLATE_4_onboard_mounts. As modelled, the fin's foot
and the rails hang 1.2 mm over the plate outside the pad, and plates.py (17:23) prints them on tree supports: until
section 3 item 1 is fixed, N3 must say "TREE SUPPORTS UNDER THE FIN FOOT BEHIND THE PAD" and N4 must add "REMOVE THE
SUPPORTS; THE FIN FOOT MAY CARRY SUPPORT MARKS, NOT A DATUM OR CTF FACE". Section 3 item 2 (the -y screw splits a
gusset; no rail clearance) must be fixed before release.

Datums: A the pad underside (it seats on the frame's rear tongue and is the build face); B the 2X pilot pattern (on
the frame's tray holes; as a pattern it gives position and rotation).

| Feature | Callout | Why |
|---|---|---|
| Datum A | [FLAT \| 0.15] | build face, 7 x 19 (est) |
| Pilots (datum B) | 2X dia 1.2 +/-0.1 (along z), [15.2] apart; [POS \| dia 0.2 \| A] | M1.4 self-tappers from below through the frame's dia 2.0 holes: the other half of the 0.4 fixed-fastener sum (calc, P1-FRM-001 tray holes) |
| Fin front face (CTF-T1) | [PROF \| 0.2 \| A \| B] | 0.3 to the MaixCAM's back parts (MEASURE the board) |
| Card-guide rails (CTF-T2) | inner gap = board length + 0.4 (proposed; section 3 item 2) | the board slides down the rails; FDM inner faces print about 0.1 tight (est) |
| Fin, window, ledges, lips, gussets | general [PROF \| 0.4 \| A \| B] | |

Views: VIEW FROM +Y (component side) 2:1, VIEW FROM +X and TOP VIEW 2:1, DETAIL of a rail and lip 5:1, shaded
isometric 2:1. Notes N1 to N9; N10 HOLD THE BOARD WITH A STRIP OF KAPTON OVER ITS TOP EDGE.

### 1.12 P1-RNG-001 and P1-RNG-002 RANGE SENSOR BRACKETS (A, 1 sheet each)

P1-RNG-001 front (VL53L5CX), 0.71 g (calc); P1-RNG-002 rear, optional (VL53L1X), 0.54 g (calc). Both print bottom
down as they sit, on PLATE_4_onboard_mounts (tof_mounts.py writes the STLs; the scan found no face printed in mid-air
beyond the crowns of the dia 1.6 pilots).

Front bracket datums: A the plate front face (the module's back sits on it; the sensor faces +x normal to it); B the
2X arm pilots, coaxial (the cheek screw axis); C the mid-plane of the arms' outer faces.

| Feature | Callout | Why |
|---|---|---|
| Datum A | [FLAT \| 0.1] | built upright (its bottom edge on the plate): about 0.1 over 16 (est) |
| Pilots (datum B) | 2X dia 1.6 +0.1/-0.25 (across z), a coaxial pair; [POS \| dia 0.1 \| A] at [4.1] behind A | M2 x 4 through the cheeks' dia 2.3 holes; coaxial as the adapter's pilots |
| Arms (CTF-R1) | outer faces 14.3 +0/-0.2 | the 14.7 slot |
| Sensor level (CTF-R2) | axis B [PARA \| 0.1 \| A]; module centre [2.5] above B | the 45 x 45 deg field must stay clear of the aircraft (checks_tof.json: 64 of 64 zones clear) |
| Lips and ledge | 0.1 clearance round the 20.0 x 15.0 module (MEASURE) | |

Rear bracket: A the plate face (-x), B the M2 x 5 clearance hole dia 2.3, C the tab face on the fin's back. Views for
both: FRONT VIEW (on A) 5:1, two projected views 5:1, shaded isometric 2:1. Notes N1 to N9; the rear sheet adds N10
FIT ONLY WITH THE OPTIONAL VL53L1X.

### 1.13 P1-TST-001 to P1-TST-003 test articles (B, 1 sheet each)

P1-TST-001 STAND, THRUST, ONE MOTOR. Datums: A the base underside (it sits on the scale), B the pad's motor bore, C
the arm's side face. CTF-S1 counterbores 3X dia 3.0 x 1.2 deep from below (stand.py CB_DEPTH, changed to 1.2 at
17:13): the M1.4 x 3 engages 1.0 mm in the motor (calc: 3.0 - (2 x 1.6 - 1.2)), inside the script's 1.0 to 1.6 rule;
CTF-S2 pad top [PARA \| 0.2 \| A] (prop axis vertical within 0.7 deg, calc); pad holes 3X dia 2.2 +/-0.1
[POS \| dia 0.2 \| A \| B] on [dia 6.6]; prop plane [123.2] above A REF (2.43 D, calc); the board seat on the arm
(review item 14, MA-01): four standoffs on the [25.5] square from x 59.0 to 88.5 with 4.0 mm pilots, its near edge
31.5 from the motor axis and 9.36 under the prop disk (calc, out_stand/checks.json). Mass 87.6 g (calc), envelope
174 x 92 x 114.6. Views: FRONT 1:1, TOP 1:1, DETAIL of the pad with SECTION through a counterbore 5:1, DETAIL of the
board seat 2:1, isometric 1:2. Notes N1 to N9 (PLATE_1_test_kit.3mf; base down; tree supports under the arm and the
pad, as the 3MF); N10 BALLAST 30 X 2P COINS IN THE 8.5 DEEP POCKET (213.6 G, CALC).

P1-TST-002 COUPONS, GUARD, A TO D. Each coupon carries the frame's pod (datums A bed face, B bore, D pins) and the
frame's callouts; coupon C's throat carries CTF-1 of the frame word for word, so coupon C proves the band before
plate 2; B and D: dia 53.3 +0.1/-0.2 (gap 1.25). Views: four sections 1:1, wall details 5:1, pod detail 5:1.

P1-TST-003 COUPONS, FIT (camera cradle, board mount, motor pod, canopy snap): every feature carries its parent's
callout and CTF number, so a coupon pass predicts the parent. Scales 2:1, 5:1, 10:1.

### 1.14 P1-ASM-001 AIRCRAFT, PURSUIT-1, TOP ASSEMBLY (B, 2 sheets)

Sheet 1: EXPLODED ISOMETRIC 1:1 with balloons, the parts list above the title block, and the drawing tree. Sheet 2:
assembled PLAN, SIDE and END views 1:1, a shaded isometric, assembly notes and the assembly CTF table.

Exploded view (Fusion Animation storyboard, then a drawing base view from it, trail lines on): frame at rest; feet
and foam soles down along -z (15 and 25); XIAO and flow sensor down (30), strap catch down (35); flight board up on
its axis (12) with its screws above (20); motors up (12) with props above (22) and the three M1.4 screws below each pod
(-10); cell up (30), strap above it (40), canopy up (55); camera with its adapter forward along +x (30) with the two
M2 x 5 out along y; front range bracket and module forward (20) and down (5) with its M2 x 4 out along y; tray and
MaixCAM aft along -x (25) and up (10) with the two M1.4 x 5 below the tongue; the cell lead set and XT30 aft along -y
(20). Distances in mm (spec, adjust to avoid overlaps). Balloons: 9 mm circles in tidy rows round the view, one leader
each with a dot on the part's surface, find numbers increasing clockwise from the upper left.

Parts list (Y14.34 columns: FIND, QTY, PART OR IDENTIFYING NO., DESCRIPTION, MATERIAL OR SOURCE, MASS G). Masses from
mass_table.json at 17:12; total 131.3 g (est).

| Find | Qty | Part or identifying no. | Description | Material or source | Mass g |
|---|---|---|---|---|---|
| 1 | 1 | P1-FRM-001 | FRAME, UNIBODY, LIP-DUCT GUARDS | PLA Basic, black | 24.74 (calc) |
| 2 | 4 | P1-FRM-002 | FOOT | PLA Basic, black | 0.195 each (calc) |
| 3 | 1 | P1-CAN-001 | CANOPY | PLA Basic, black | 3.64 (calc) |
| 4 | 1 | P1-VIS-001 | ADAPTER, CAMERA, GC4653 | PLA Basic, black | 0.70 (calc) |
| 5 | 1 | P1-VIS-002 | TRAY, VISION BOARD | PLA Basic, black | 1.80 (calc) |
| 6 | 1 | P1-RNG-001 | BRACKET, FRONT RANGE SENSOR | PLA Basic, black | 0.71 (calc) |
| 7 | AR | P1-RNG-002 | BRACKET, REAR RANGE SENSOR (OPTIONAL) | PLA Basic, black | 0.54 (calc) |
| 11 | 1 | BetaFPV Matrix 1S 4IN1 | FLIGHT BOARD, WITH ELRS ANTENNA | bought | 3.6 (spec) + 0.3 (est) |
| 12 | 4 | RCinpower GTS V3 1003 18000KV | MOTOR | bought | 3.45 each (spec) |
| 13 | 4 | Gemfan 2015, 2-blade, 1.5 shaft | PROPELLER, 2 CW, 2 CCW | bought | 0.5 each (spec) |
| 14 | 1 | Molicel P30B 18650 | CELL, WITH TWO-LAYER NICKEL TABS | bought | 47.0 (spec) + 0.9 (calc) |
| 15 | 1 | - | CELL LEAD SET: 18 AWG POSITIVE 30, NEGATIVE ABOUT 118, XT30 FEMALE, 30 A BLADE FUSE INLINE UNDER HEAT-SHRINK | bought parts | 2.75 (calc and est) |
| 16 | 1 | XT30 male, 70 mm 18 AWG | BATTERY PIGTAIL | bought | 1.8 (spec) |
| 17 | 1 | 470 uF 10 V low-ESR, 6.3 x 11 | CAPACITOR, ACROSS THE BATTERY PADS | bought | 0.7 (est) |
| 18 | 1 | Seeed XIAO ESP32-S3 | COMPANION BOARD, WITH ANTENNA | bought | 3.0 (spec) + 0.3 (est) |
| 19 | 1 | MATEK 3901-L0X | FLOW AND RANGE SENSOR | bought | 2.0 (spec) |
| 20 | 1 | Sipeed MaixCAM Lite | VISION BOARD, WITH MICROSD | bought | 8.5 (est) + 0.3 (spec) |
| 21 | 1 | Sipeed GC4653 | CAMERA | bought | 5.0 (est) |
| 22 | 1 | FFC 22-pin 0.5 pitch, same-side, 150 | CAMERA CABLE | bought | 0.45 (est) |
| 23 | 1 | VL53L5CX module | RANGE SENSOR, FRONT | bought | 1.0 (est) |
| 24 | AR | VL53L1X module | RANGE SENSOR, REAR (OPTIONAL) | bought | 0.5 (est) |
| 25 | 1 | Kevlar 10 x 180, metal catch | STRAP, CELL | bought | 2.5 (est) |
| 26 | 2 | 1N5817 | DIODE, XIAO AND MAIXCAM FEEDS | bought | 0.3 each (spec) |
| 27 | 1 | 28 to 30 AWG | LEAD SET: XIAO, FLOW, MAIXCAM, RANGE | owned | 0.9 (calc and est) |
| 31 | 12 | M1.4 x 3 pan head | SCREW, MOTOR TO POD | bought or motor packets | 0.36 total (est) |
| 32 | 4 | M1.4 x 5 self-tapping | SCREW, BOARD (WITH FIND 11) | with the board | 0.3 with find 33 (est) |
| 33 | 4 | rubber damper | DAMPER, BOARD (WITH FIND 11) | with the board | (in find 32) |
| 34 | 2 | M2 x 5 | SCREW, CAMERA ADAPTER PIVOT | owned | 0.24 total (est) |
| 35 | 2 | M2 x 4 | SCREW, FRONT RANGE BRACKET | owned | 0.2 total (est) |
| 36 | 2 | M1.4 x 5 self-tapping | SCREW, TRAY TO TONGUE | not in BOM.csv (section 3 item 10) | 0.1 total (est) |
| 37 | AR | M2 x 5 | SCREW, REAR RANGE BRACKET | owned | 0.12 (est) |
| 41 | AR | foam tape 1.0 thick | SOLES (4 X 4 LAYERS, DIA 7.0), SADDLE PADS (2), GUSSET PADS (8), UNDER XIAO, FLOW SENSOR AND CAMERA BOARD | owned | 0.4 (est) |
| 42 | AR | Kapton tape | ROUND THE STRAP CATCH AND THE XIAO PIN ROW; TRAY BOARD EDGE | owned | |
| 43 | AR | thin CA | FEET | owned | |

Assembly CTF table (spec):

| CTF | Requirement | Method |
|---|---|---|
| A1 | each M1.4 x 3 protrudes 1.40 max through the 1.6 pod (winding clearance, AF-07) | push each screw through the plate 3 pod coupon and read the protrusion with the calliper depth rod before fitting |
| A2 | a 0.40 feeler passes all the way round between each blade tip and its throat, prop turned by hand; a 1.00 feeler passing somewhere prompts a centring and prop check | at assembly, after any crash or prop change, before each flight (review item 27, AF-04) |
| A3 | cell end gaps 0.35 to 0.65 each end | 0.30 feeler passes, 0.70 does not |
| A4 | four-layer foam soles on all four feet | by eye; the aircraft never stands on rigid feet (floor check fails without them, 3.30 against 3.42, calc) |
| A5 | prop tip diameter 51.1 max (prop_d 50.8 + 2 x tol_prop_r 0.15) | calliper each prop before fitting |
| A6 | mass 131.3 g (est) against PER-02 130 g | weigh the complete aircraft; record |
| A7 | centre of gravity within 1.0 mm of the motor-axis centre in x and y (vision_cg_tol) | balance on a 2 mm rod along x, then along y; the balance line within 1.0 of the centre marks on the plate |

Assembly notes: assemble per docs/BUILD.md; this drawing governs fits and checks. Board screws hand tight, the board
clear of the ribs (0.8, calc). Cell on its pads, strap through the plate slots, catch under the plate at x +11 to +18
wrapped in Kapton (review item 51). Canopy snapped on with the strap through its notches. Camera tilt set, then the
witness line (P1-VIS-001 N11). Bench work props off; disarm at once after any crash (DECISIONS section 3).

### 1.15 Producing the set in Fusion, and the release check

1. One drawing template: ASME standard, third-angle projection, millimetres, B and A sheet formats with the title,
   revision, tolerance and application blocks of 1.4 and 1.5; title-block attributes linked to the component
   properties (part number, description, material, mass) so they never need typing.
2. In the design: every printed and bought part a component named by its part number, with Part Number, Description
   and physical material set (PLA Basic at 1.24 g/cm3; bought parts as envelope bodies with a density that gives
   their listed mass). The parts list and balloons then come from the design.
3. Base view, projected views, section and detail views from the toolbar; datum identifiers and feature control
   frames from the symbol tools; centre marks and centre lines before any dimension; a hole table (or a typed table
   if the release has none) for the frame.
4. Exploded view: an Animation storyboard with the moves of 1.14, then a drawing from that storyboard.
5. Release check for each sheet (spec): the Fusion body volume times 1.24 equals the checks file mass within 0.5 %
   (frame 24.74 g, canopy 3.64 g, and so on); every basic dimension in the hole table equals the params.json value;
   all FAILS lists empty; the 3MF re-sliced from the released STLs and its hash in N2; printed on paper and read.

## 2. Fusion Simulation studies

### 2.1 Common setup

- Geometry: the released Fusion components, or the released STEP files (frame_only.step, canopy.step,
  vision_parts.step, tof_parts.step). Do not defeature the frame: its root fillets, end stops and seam bosses are what
  the studies are about. In the Simplify environment remove only debossed text, and split faces for the load and
  restraint patches: (i) the two saddle seat faces between the latch arms, (ii) each pod top inside r 6.75 (the motor
  base footprint), (iii) each foot ring on A, the annulus r 1.1 to 2.0 about each foot hole, about 9 mm2 (calc).
- Units mm, N, s, C. Gravity on in the event studies only.
- One study per load family, named S1, S2, M1, E1 to E4, T1. Reports saved as PDF to sim/fusion/ with the model
  version in the file name.
- Reading stresses: a hot-spot value is the median of 5 to 10 probe nodes over about 0.5 mm round the spot and 0.3 mm
  or more from a sharp corner; single-node peaks are reported but never compared (as fe.md and drop_fatigue.md do).
  In-plane stress is the 1st principal stress; across-layer stress is the Normal ZZ result, because z is the build
  direction of the frame, canopy and feet (for the adapter, the build direction is frame -x; for the tray and
  brackets, frame z).
- Mesh: parabolic tetrahedra, curved elements on, maximum turn angle 30 deg, absolute sizes as given per study; local
  mesh controls at the named hot spots. Convergence: run S1 at two sizes (global 1.2 and 0.8, local 0.4 and 0.3);
  displacement within 3 % and hot-spot stress within 10 % between them, else refine (spec, as sim/fe section 5).
- Stiffness: run every structural study once at E 3000 MPa, the value of sim/fe and sim/fe_extra, so each Fusion
  result can be set against its CalculiX counterpart; report the TDS values by scaling (calc): displacement x
  3000/2680 and x 3000/2160, frequency x 0.945 and x 0.849, impact force x 0.945 and x 0.849 (square root of the
  stiffness ratio). Stresses under a given load do not change with E in a one-material linear model.
- Fusion simulation materials are isotropic: anisotropy enters through the two strengths (in-plane against the 1st
  principal stress, across-layer against Normal ZZ), as in drop_fatigue.md.

### 2.2 Material: Bambu Lab PLA Basic, FDM

Create a library material "PLA BASIC FDM (P1)" with the "Fusion value" column. Sources are listed in section 4.

| Property | Fusion value | Range for sensitivity | Tag and source |
|---|---|---|---|
| Density | 1.24 g/cm3 | | (spec) [BP] ISO 1183 |
| Young's modulus, in-plane | 3000 MPa for the runs; 2680 reported | 2550 to 2810 | (est) sim/fe convention; (spec) [BP] 2680 +/- 130, ISO 527, annealed 100 % infill specimens |
| Young's modulus, across layers | reported by scaling | 2070 to 2250 | (spec) [BP] 2160 +/- 90 |
| Poisson's ratio | 0.35 | 0.33 to 0.36 | (est) sim/fe convention |
| Tensile strength, in-plane | Fusion "ultimate" 45 MPa; "yield" 39 MPa (only for the safety-factor plot) | 39 to 54 | (spec) [BP] 39 +/- 2 annealed; (est) [VW] 41.9 to 53.9 flat as printed, [ES], [AS] |
| Tensile strength, across layers | 27 MPa central, read against Normal ZZ by hand | 20 to 35 | (est) [VW] 20.1 to 33.8 upright as printed; (spec) [BP] 35 +/- 3 annealed (the optimistic end); [PR] 17 +/- 3 interlayer, own method (a low outlier) |
| Elongation at break | 12.2 % in-plane, 7.5 % across | | (spec) [BP] |
| Behaviour to failure | linear, brittle; no plasticity model | | (spec) [AS]: 0.2 % proof 41.7 MPa against UTS 42.9 |
| Strength against temperature | x1.00, 0.86, 0.68, 0.14, 0.02 at 20, 30, 40, 50, 60 C | | (spec) [GR] via drop_fatigue.md |
| Glass transition, heat deflection | Tg 60 C; HDT 54 C at 1.8 MPa, 57 C at 0.45 MPa; Vicat 57 C | | (spec) [BP] |
| Thermal conductivity | 0.18 W/(m K) | 0.13 to 0.20 (0.202 at 50 C) | (spec) [TK] 0.182 at 21.5 C, 100 % infill, ASTM E1530; 0.13 bulk data sheet [PL1] |
| Specific heat | 1250 J/(kg K) | 1200 to 1800 | (est) [PY] via heat.md; 1800 handbook value [MF]; a steady-state result does not depend on it |
| Emissivity | 0.92 | 0.90 to 0.95 | (spec) [LA] printed PLA and ABS, normal emissivity |
| Thermal expansion | not needed (no thermal-stress study) | | |

Infill note: features thick enough for 20 % gyroid (standoffs, the stand's base) are softer and weaker than this
table (est); the frame's load paths are walls of two or three solid lines.

Other materials (est unless tagged): dummy bodies for bought parts, E 10 GPa, Poisson 0.3, density = group mass /
dummy volume (calc), so they carry the right mass without shortening the explicit time step; rigid floor, steel E
210 GPa or Fusion's rigid option; foam tape E 0.83 MPa (params foot_pad.foam_e_mpa, est), Poisson 0.1, k 0.04
W/(m K); FR4 board k 10 W/(m K) isotropic (5 to 30), emissivity 0.9; cell k 3 W/(m K), cp 1000 J/(kg K), emissivity
0.9 (wrap); silicone damper k 0.2 W/(m K).

### 2.3 Mass model, as ordered

The all-up 131.3 g (est) of mass_table.json, grouped as Fusion will carry it. Masses (est) unless tagged; positions
from mass_table.json.

| Group | Mass g | How carried | Attached to |
|---|---|---|---|
| Frame | 24.74 (calc) | PLA body | |
| Feet and soles | 0.78 (calc) + 0.10 | PLA bodies (soles as foam bodies in E2 only) | bonded in the foot holes |
| Motors with props and screws | 4 x 4.04 | dummy cylinders dia 13.5 x 9.0 on each pod, 3.14 g/cm3 (calc) | bonded to the pod top inside r 6.75 |
| Cell, tabs, pads, strap | 49.7 | dummy cylinder dia 18.6 x 65.8, 2.78 g/cm3 (calc) | M1a, E: bonded to the saddle seats; M1b: two point masses |
| Flight board, screws, dampers, capacitor | 4.6 | dummy plate 29.5 x 29.5 x 3.5, 1.51 g/cm3 (calc) | bonded to the four standoff tops |
| XT30, fuse, positive lead, pigtail, ELRS | 3.7 | point mass at (1, -45, 4) | the -y end stop's outer face |
| Far-end cell lead | 1.16 (calc) | point mass at (-10.2, 6.6, 4.9) | plate top strip at x -17 |
| XIAO with antenna, diode, signal leads | 4.2 | point mass at (0, -15, -2.8) | its tape footprint under the plate |
| Flow sensor | 2.0 (spec) | point mass at (0, 12.6, -2.8) | its tape footprint |
| Strap catch | 1.0 | point mass at (14.5, 0, -3.0) | plate underside |
| Canopy | 3.64 (calc) | point mass at (0, 2.6, 29.3) | the four nub undersides (keeps its shell modes out) |
| Camera adapter | 0.70 (calc) | PLA body | bonded to the cheek inner faces round the pivot |
| Camera, screws, cable | 5.7 | dummy camera body | bonded to datum A of the adapter |
| Front bracket | 0.71 (calc) | PLA body | bonded round its cheek holes |
| Front module, screws, leads | 1.3 | dummy module | bonded to the bracket face |
| Tray, screws | 1.9 (calc and est) | PLA body | bonded to the tongue top over the pad |
| MaixCAM, microSD, diode, leads | 9.2 | dummy plate in the rails | bonded at its two edges |

Before solving any structural study, check in Fusion (Properties) that the model mass is 131.3 +/- 0.5 g and the
centre of gravity is within 0.5 mm of (-0.25, -0.13, 15.20) (calc): the first hand check of M1 and E1 to E4.

### 2.4 S1 Static: thrust

- Bodies: frame; four motor dummies; on each a "tip disk" (aluminium, dia 50.8 x 0.5 at the prop plane [11.6],
  density 0.01 g/cm3 (est), joined to the dummy top through a dia 5 hub) so the blade tip moves with the motor.
- Constraints: fixed on the two saddle seat patches, as sim/fe (all inertia at the cell). Variant S1c: fixed on the
  four standoff tops instead.
- Loads: S1a 1.05 N +z on each motor dummy top (4.2 N in all; the vendor's 107 g at full output on 3.7 V, spec [M1]);
  S1b the same on motor 1 only. Hover is 0.322 N per motor (calc: 131.34 g x 9.81 / 4): scale linearly.
- Contacts: bonded (motor dummies on the base footprint; hub and disk).
- Mesh: global 0.8 mm; local 0.3 mm on each throat band (z 10 to 13), the pods, spoke and keel roots, the saddle
  seats; dummies 2.0 mm.
- Results to read: hub uz (motor dummy top centre); tip-gap closing per motor: probes at 24 azimuths on the throat at
  z 11.6 and on the tip-disk rim at the same azimuths, closing = maximum over azimuth of (radial wall displacement
  toward the axis minus radial rim displacement) (calc in a sheet); hot spots (keel inner ends on the pod tops,
  end-stop to guard junctions, latch-arm roots); the reaction sum.
- Pass criteria (spec): tip-gap closing per motor 0.053 mm or less at 1.05 N, the thrust term the tip stack carries
  (tol_thrust_deflection); reaction sum 4.20 N +/- 1 %; Normal ZZ at every hot spot under 20 MPa (the low end of the
  across-layer band) at 1.05 N.
- Hand checks (calc): equilibrium, sum of reactions = 4.20 N. Hub deflection bracketed by two cantilevers from the
  nearest saddle end to the motor axis (L about 37 mm, calc from (7, 24.0) to (40.3, 40.3)): a 20 mm strip of the 1.6
  plate alone, I = 20 x 1.6^3 / 12 = 6.8 mm4, gives 1.05 x 37^3 / (3 x 3000 x 6.8) = 0.87 mm; the plate with its 1.2 x
  2.2 rib, I about 16 mm4, gives 0.37 mm. The FE hub uz must lie between 0.3 and 1.0 mm (the guard walls stiffen the
  real path). Against CalculiX v3.4 (fe.md: hub uz 0.42 mm, closing 0.046 mm per motor) expect agreement within 25 %;
  the as-ordered saddles are 5 mm taller (bay_lift) and the motor dummy stiffens the pod top, so a difference must be
  explained, not just reported.

### 2.5 S2 Static: landing

- Bodies: S2a frame only; S2b frame with the four feet bonded in their holes.
- Constraints: saddle seats fixed (as sim/fe).
- Loads: S2a 10 N +z on the foot-1 ring (one foot); S2b 10 N +z on each foot sole (40 N). Linear: scale to any
  landing.
- Mesh: as S1, with local 0.3 mm round each foot ring and on the latch-arm and saddle roots.
- Results to read: foot uz and the stiffness per foot (N/mm); hot spots; reactions.
- Pass criteria (spec): stiffness per foot within 15 % of 34 N/mm, the value frame.py's floor check uses
  (foot_k_frame_n_per_mm); outside that, update params.json and rerun the floor check. Stresses scaled to the D-18
  touchdown on the foam soles, 21 N per foot while the foam works (calc: 1.44 x sqrt(6.47 N/mm x 0.1313 kg / 4)), stay
  under 20 MPa Normal ZZ and 39 MPa 1st principal (the first-yield ends of the two bands); report them also at 27 to 37
  N per foot, the load once the soles bottom (section 2.7).
- Hand checks (calc): plate bending beside the saddle for one foot, sigma = 6 F a / (b t^2) with F 10 N, lever a
  14.2 mm (foot at (21.2, 21.2) to the saddle end at x 7), b 48 mm (core width), t 1.6 mm: 6 x 10 x 14.2 / (48 x
  1.6^2) = 6.9 MPa per 10 N, against CalculiX v3.4's 7.9 MPa P99.9 (fe.md). Stiffness lower bound, a 20 mm strip
  cantilever of 14.2 mm: 3 x 3000 x 6.8 / 14.2^3 = 21 N/mm; the FE must be stiffer.

### 2.6 M1 Modal with the as-ordered masses

- Bodies and masses: section 2.3. Free-free, no constraints.
- Coupling of the cell: M1a cell dummy bonded to both saddle seats (upper bound); M1b the cell as two point masses
  of 24.85 g on the two saddle seats, each attached to its own seat only (lower bound, nothing ties the saddles).
  This brackets the foam-padded cell as fe.md's bonded and free-to-turn variants did.
- Contacts: bonded everywhere else.
- Mesh: as S1; local 0.4 mm on pods, spokes, keels, guard walls and the tray fin.
- Number of modes: 60, or the 0 to 1200 Hz range, so the guard and pod modes near the rotor bands are found (review
  item 65, AF-06).
- Results to read: frequencies and shapes; name each: pods alternating, pods in phase against the cell, tail fin
  lateral and fore-aft, camera on its adapter, guard-local modes, pod bounce, pod rocking.
- Pass criteria and report (spec): exactly six rigid-body modes under 1 Hz; the first elastic mode against STR-06's
  80 Hz (fe.md v3.4: 48.9 to 74.7 Hz; review B14 proposes moving the criterion to the gate-3 gyro spectrum); no pod or
  guard mode within +/-5 % of the hover rotation band 430 to 470 Hz or of the two-blade passing band 860 to 940 Hz;
  any mode in 575 to 620 Hz (pod rocking against the climb band, drop_fatigue.md finding 7) flagged for the fatigue
  method of drop_fatigue.md section 3.5.
- Hand checks (calc): mass and centre of gravity against mass_table.json (2.3). First elastic mode from one arm,
  f = (1 / 2 pi) sqrt(k / m) with k = 1.05 N / S1b hub uz and m = 3.95 (motor and prop) + 3.36 (one guard) + 1.0
  (share of the arm) = 8.3 g: with v3.4's 2.28 N/mm (0.46 mm at 1.05 N) this gives 83 Hz against CalculiX's 74.7
  Hz (cell bonded); expect the FE 5 to 15 % under the one-arm value. Tail fin lateral mode: cantilever plate 25 x 1.6,
  I = 25 x 1.6^3 / 12 = 8.5 mm4 (3.4 mm4 across the mass window), about 19 mm to the 9.2 g board centre: f = (1 / 2
  pi) sqrt(3 E I / (L^3 m)) = 110 to 180 Hz; the gussets and the board in its rails raise it. Pod bounce: the pod on
  three spokes and the keel as fixed-guided beams to a rigid ring gives about 1 kHz, an upper bound: the FE pod bounce
  (sim/fe_extra free-free 427 to 431 Hz on v3.4) must lie under it.

### 2.7 E1 to E4 Event simulation: drops

Speeds from drop_fatigue.md (spec as quoted; v3.4 aircraft of 110.2 g on a hard floor) and the runs proposed (spec):

| Attitude | First yield, m/s | First crack, m/s | Crack near certain, m/s | Fusion runs, m/s |
|---|---|---|---|---|
| E1 flat, rigid feet | 0.47 to 0.54 | 0.62 to 0.74 | 0.74 to 0.95 | 1.00; 0.63 |
| E2 flat, four-layer foam soles | | | | 1.44 (the D-18 range-loss touchdown from 1.0 m is 1.42 to 1.47, sim) |
| E3 corner first, centre of gravity over guard 1's lip nose | 0.29 to 0.34 | 0.39 to 0.46 | 0.50 to 0.60 | 1.00; 0.43 |
| E4 nose first, centre of gravity over the +x lip noses of guards 1 and 4 | 0.35 to 0.36 | 0.48 to 0.49 | 0.62 to 0.63 | 1.00; 0.48 |

The 1.00 m/s runs give stress per m/s, directly comparable with the drop study's tables; the second speed is the
attitude's predicted first crack. An optional E5 is the one-guard-first, 10 deg bank case of the drop study.

- Study type: Event Simulation with a fixed rigid plate as the floor (the Drop Test study type, where the licence
  lists it, sets the same up from a drop height). Material linear elastic as 2.2; no damage model, so a stress over
  the strength is read as a crack, not modelled.
- Bodies: section 2.3, the canopy as a point mass; E2 adds a foam sole body dia 7.0 x 4.0 under each foot, bonded.
- Floor: plate 200 x 200 x 5, fixed, its face 0.05 mm from the first contact point and normal to the impact
  direction: E1 and E2 along -z under the feet; E3 along (0.707, 0.707, about 0) at guard 1's lip nose, about (61.2,
  61.2, 14.7) (calc); E4 along +x at the lip noses, x 69.86 (calc).
- Initial condition: every aircraft body at the impact speed toward the floor; where the study type has no initial
  velocity, drive the floor at that speed toward the aircraft at rest (the same relative impact for the few
  milliseconds that matter; gravity adds 0.01 m/s per ms, calc). Gravity 9.81 m/s2 along the impact direction.
- Contacts: aircraft to floor frictional, coefficient 0.3 (est); everything inside bonded (the cell bonded to its
  saddles, as the drop study).
- Mesh: global 1.0 mm; local 0.35 mm at the hot spots: keel and spoke inner ends on each pod top (pod 1 about (35.6,
  34.7, 1.6)); end-stop to guard junctions (about x +/-13.4 at the +y stop and x +/-14.9 at the -y stop, z 5 to 6,
  calc); rib tops over the feet (+/-20.7, +/-20.7, 3.8); guard 1's wall where a spoke meets it, 60 deg round from the
  strike (about (65.6, 33.1, 4.0)); latch-arm and saddle roots; foot rings. Dummies 2.5 mm. Expect a stable time step
  of about 0.1 to 0.2 microseconds (calc: element length over c = sqrt(E / rho) = 1555 m/s).
- Duration and output: E1 6 ms, a frame every 0.05 ms; E2 15 ms, 0.1 ms; E3 25 ms, 0.25 ms; E4 20 ms, 0.2 ms.
- Results to read: floor force against time (the plate's reaction), contact duration, centre-of-gravity velocity
  after the bounce, and 1st principal and Normal ZZ at each hot spot against time.
- Pass criteria (spec). Model agreement: at 1.00 m/s each hot spot's stress per m/s within +/-25 % of the drop
  study's dynamic value at the same place times 1.09 (the force scale for the heavier aircraft, sqrt(131.3 / 110.2),
  calc): flat 53.5 in-plane and 36.7 across (direct integration 57.0 and 42.6), corner 68.4 and 58.2, nose 46.6 and
  56.4 MPa per m/s; or the difference explained by the as-ordered geometry. Design: E2 with no hot spot over 20 MPa
  Normal ZZ or 39 MPa 1st principal.
- Hand checks at 1.00 m/s, m = 0.1313 kg (calc, energy method with the drop study's contact stiffnesses): flat, four
  feet at 60.3 N/mm each, peak floor force sqrt(4 x 60300 x 0.1313) = 178 N (the drop study's 163 N energy and 204 N
  dynamic at 110.2 g scale to 178 and 223 N), half-sine contact pi sqrt(m / 4k) = 2.3 ms against the dynamic model's
  1.25 ms; corner, 5.17 N/mm at the lip nose, 26 N and 15.8 ms (drop study 23.9 N, 14.1 ms); nose, two guards at 4.91
  N/mm, 36 N and 11.5 ms (32.9 to 36.5 N, 9.3 ms). Floor impulse 1.5 to 1.7 m v and a rebound of about 0.55 to 0.65
  m/s at 1 m/s (drop study section 4.3).
- E2 expectation (calc), worth reading before the run: each sole has k = 0.83 MPa x 38.5 mm2 / 4 mm = 8.0 N/mm and
  2.4 mm of usable stroke (60 % strain), so the four soles store 4 x 0.5 x 8.0 x 2.4^2 = 92 mJ, and the frame 22 mJ at
  the soles' bottoming force of 19.2 N per foot (k 34 N/mm). The touchdown at 1.44 m/s brings 0.5 x 0.1313 x 1.44^2
  = 136 mJ, so about 22 mJ is left when the foam bottoms (checks.json already says the soles bottom above 1.3 m/s).
  The frame then takes 27 to 37 N per foot (frame stiffness 34 to 60 N/mm), about a rigid flat drop at 0.8 m/s: in
  the drop study's crack band. To keep the 1.44 m/s touchdown off the bottom, this foam needs to be at least 5 mm
  thick (calc: 23.0 mJ per mm of thickness for four soles, plus the frame's 22 mJ, against 136 mJ); six layers would
  leave some margin, at the cost of a taller stance. E2 is the run that decides the soles.

### 2.8 T1 Thermal, steady state

Purpose: confirm or reject the board air path (DECISIONS section 1, "board airflow"; airflow.py) before plate 2 is
printed, and check every PLA part near a heat source.

- Bodies: frame, feet, canopy, cell dummy with its two saddle pads and eight gusset pads (foam bodies 1.0 thick), the
  flight board as a 29.5 x 29.5 x 1.0 FR4 plate (outline MEASURE) with patches for its sources, four damper discs
  under it, XIAO and flow sensor boards on 1.0 foam tape, the MaixCAM dummy board in the tray, the camera dummy on
  the adapter (foam tape), the front module on its bracket. Motors are not modelled: their seats carry an applied
  temperature.
- Heat sources, hover mid-flight (calc, from heat.md's 110.2 g budget scaled to the 131.34 g aircraft: hover thrust
  per motor 32.8 g against 27.55 g, ratio 1.19; winding and FET current with thrust (torque), copper and FET
  conduction loss with current squared, iron loss with speed to the power 1.8, speed with the square root of thrust,
  cell heat with the cell current squared (9.6 A against 7.39 A); rerun sim/heat at 131.34 g to replace these):

| Source | Hover, W | Placement |
|---|---|---|
| ESC stages | 4 x 0.58 | patches at the four motor-pad corners of the board |
| Flight controller and receiver | 0.55 (heat.md) | MCU footprint, board centre |
| 5 V regulator (XIAO 0.45, MaixCAM 1.6, flow 0.2, front range 0.2 (est) at an efficiency of 0.88) | 0.33 | its footprint |
| Board copper, socket pins, pigtail | 0.45 | spread over the board |
| Board total | 3.65 | |
| Cell | 2.45 | volumetric in the cell dummy |
| XIAO | 0.45 (heat.md) | chip footprint |
| Flow sensor | 0.20 (spec, heat.md) | its board |
| MaixCAM board | 1.3 (est, split of the 1.6 W of params maixcam.power_w) | SoC footprint |
| GC4653 camera | 0.3 (est, the rest of that 1.6 W) | camera board |
| Front range module | 0.2 (est, MEASURE) | module |

- Applied temperature: each pod's seat face (r 6.75) at room + 18.9 K in hover (calc: heat.md's 14.7 K seat rise at
  1.27 W per motor, scaled with the motor heat to 1.63 W); at room temperature in the on-floor case.
- Convection: one film coefficient and one reference temperature per face group, from the OpenFOAM airflow case (its
  requirements below). Interim values until it exists, hover at the as-ordered thrust (speeds from heat.md and
  [CF]; laminar flat plate Nu = 0.664 Re^0.5 Pr^(1/3), cylinders by Churchill and Bernstein; air at 30 C):

| Group | Faces | Interim h, W/(m2 K) | Reference |
|---|---|---|---|
| G1 | board top outside the cell's shadow, 321.5 mm2 (airflow.py) | 23 (calc, 1.0 m/s est, L 29.5) | bay air |
| G2 | board top under the cell, 548.7 mm2 (airflow.py) | 15 (est) | bay air |
| G3 | board underside, 3.0 mm over the plate | 10 (est) | bay air |
| G4 | cell, lower half in the channel | 25 (calc, cylinder dia 18.6 at 1.0 m/s est) | bay air |
| G5 | cell, upper half under the canopy | 5 (est) | canopy air |
| G6 | canopy outside | 18, range 8 to 30 (est, heat.md [TH]) | room |
| G7 | canopy inside | 5 (est) | canopy air |
| G8 | plate top, saddles, end stops, latch arms, standoffs in the bay | 15 (est) | bay air |
| G9 | plate underside, XIAO, flow sensor | 33 (calc, 1.5 m/s heat.md, L 21) | room |
| G10 | pod tops and rims | 83 (calc, 7.2 m/s, 0.6 x the 12 m/s rim speed of [CF], L 16) | room |
| G11 | spokes and keels | 330 (calc, cylinder dia 1.2 at 12 m/s) | room |
| G12 | guards inside and outside | 60 (est) | room |
| G13 | camera, adapter, front module and bracket | 44 (calc, 2.0 m/s heat.md, L 16) | room |
| G14 | MaixCAM board and tray | 25 (calc, 1.5 m/s est, L 36) | room |

  Bay air until the CFD gives it: room + Q_bay / (rho cp U A), with the 233 mm2 front window of airflow.py; at 1.0
  m/s and about 2 W into the bay air this is room + 7 K (calc). Canopy air: room + 10 K (est).
- Radiation: all outer faces to room, emissivity 0.92 (PLA), 0.9 (boards, cell wrap) (est).
- Contacts: bonded, with the foam and damper bodies carrying the contact resistances.
- Load cases: LC1 hover, room 25 C; LC2 hover, room 30 C (the room limit until the airflow change is proved,
  DECISIONS section 3); LC3 powered on the floor, rotors off, room 30 C: no ESC or cell heat (est), natural convection
  5 to 10 W/(m2 K) (est), the XIAO's gap to the floor as k / 1.5 mm = 17 W/(m2 K) to room (calc, heat.md).
- Mesh: global 1.5 mm; local 0.5 mm on the board, saddles, pads, XIAO, tray rails and the adapter.
- Results to read: board temperature at the MCU footprint, at each ESC patch, and its mean; cell maximum; saddle,
  canopy, tray and adapter PLA maxima; XIAO chip footprint; MaixCAM SoC footprint.
- Pass criteria at LC2 (spec, limits from heat.md): board at the MCU 85 C or less (STM32G473, suffix 6 ambient
  rating); XIAO chip area 65 C or less (ESP32-S3R8 ambient rating); cell 60 C or less; saddles, canopy, tray and
  adapter PLA 54 C or less (HDT at 1.8 MPa); ESC patches reported against the 150 C junction limit with a 10 to 30 K
  junction-to-surface allowance (est); MaixCAM reported (no published limit found).
- Hand checks (calc): a lumped balance per body with the same inputs, rise = P / G with G = sum(h A) + h_r A +
  conduction, h_r = 4 eps sigma T^3 = 8.0 W/(m2 K) at 340 K. Board: G1 23 x 321.5e-6 + G2 15 x 548.7e-6 + G3 10 x
  870e-6 + radiation 8.0 x 1.74e-3 + standoffs 0.003 W/K (heat.md) = 0.041 W/K, so 3.65 W gives about 90 K over the bay
  air with the interim values; heat.md's network, with its lead and pigtail paths, had about 0.06 W/K, which gives
  about 60 K. Either way the board passes 85 C at a 30 C room unless the air path at least doubles the board's
  convection, as heat.md finding 3 asked: the CFD film coefficients decide T1, and these placeholders only show that
  the question is open. The Fusion board mean must agree with the lumped rise within 10 % on the same inputs (a check
  of the model, not of the physics). The steady state overstates the cell: its time constant is about 8 min (calc: 47
  g x 1000 J/(kg K) / 0.1 W/K) against a 14 to 18 min flight.
- What the OpenFOAM airflow case must deliver: patches named G1 to G14 as above; the hover case at the as-ordered
  thrust (32.8 g per motor; the lip-duct field of [CF] scales by sqrt(32.8 / 24.25) = 1.163, calc); walls held at room
  + 30 K (est) so h does not depend on the Fusion answer; per patch the area, mean wall heat flux, mean wall
  temperature, the bulk reference temperature and h = q / (T_wall - T_ref); a second pass with Fusion's wall
  temperatures if any h moves more than 10 %; the bay air temperature at the front and rear windows. The open areas of
  airflow.py (two 233 mm2 side windows, two 167.3 mm2 end openings, a 9.0 mm mean gap over the parts) are the geometry
  to mesh.

### 2.9 Summary

| Study | Load | Main result | Pass | Hand check |
|---|---|---|---|---|
| S1 | 4 x 1.05 N thrust; one motor | tip-gap closing per motor | 0.053 mm or less | cantilever bracket 0.3 to 1.0 mm hub uz; CalculiX 0.42 mm, 0.046 mm |
| S2 | 10 N per foot, one and four | stiffness per foot; stresses | within 15 % of 34 N/mm; under first yield at 21 N | 6.9 MPa per 10 N plate bending; 21 N/mm lower bound |
| M1 | free-free, as-ordered masses | modes to 1200 Hz | six rigid modes; none of pods or guards in 430 to 470 or 860 to 940 Hz +/-5 % | mass and CG; one-arm f about 83 Hz; fin 110 to 180 Hz; pod bounce under 1 kHz |
| E1 to E4 | flat, corner, nose at 1.00 m/s and at the predicted crack speed; flat on soles at 1.44 m/s | hot-spot stress per m/s; floor force; contact time | within 25 % of the drop study x 1.09; E2 under first yield | F = v sqrt(k m), t = pi sqrt(m / k); E2 foam bottoms, about 5 mm of foam needed |
| T1 | hover 25 and 30 C, on the floor 30 C | board, cell, PLA, chip temperatures | limits of heat.md at 30 C | lumped rise per body within 10 % |

## 3. What a drawing reviewer would reject in the CAD today, and the fix

State at 17:25 on 22 Nov 2026; recheck each before acting, the CAD was changing during the writing.

1. Vision tray: a support-dependent overhang where none is needed. In onboard_parts.fin_tray the fin, both card-guide
   rails and a lip start at z_fin0 = 2.8, 1.2 mm above the pad's underside, wherever they leave the 7 mm pad. The print
   STL has 36 mm2 of downward faces 1.2 mm over the plate, from x -46.5 to -21.5: a 15.5 mm cantilever in mid-air
   behind the tongue. plates.py (17:23) now prints it on tree supports, which leaves support marks on a 1.6 mm fin
   edge and a fragile removal; the code's own comment promises "a bridge from the pad to the fin" that was never built.
   Fix: run the fin, rails and rear lip down to the pad underside (z = plate_t) behind the tongue's root (x -23.5 and
   aft), so the part prints with no support; forward of that the 2 mm overhang prints; keep the strap clearance (0.66
   now, 0.3 minimum). If the support stays, the drawing carries it in N3 and N4 (1.11).
2. Vision tray: the -y M1.4 x 5 screw splits a gusset, and the rails have no clearance. The screw passes the 1.6 tongue
   and the 1.2 pad and drives 2.2 mm into the 1.2 mm rear gusset at x -28.1 to -26.9, whose faces a dia 1.4 thread
   breaks; the +y screw's tip stands 2.2 mm proud in air, and both bite only 1.2 mm of pad. The rails' inner faces
   sit exactly on the board's estimated edges (zero clearance on a MEASURE outline). Fix: move the mid gusset at
   least 1.0 mm clear of the screw axis; add dia 4.0 bosses 2.4 high round each pilot with a blind dia 1.2 pilot 2.2
   deep, so each screw ends inside its own boss; set the rail gap to the measured board length + 0.4; add both checks
   to vision_tray.py.
3. Frame: the +y saddle and the +y latch arms stand partly off the core plate. With cell_y 3.5 and latch_y 20.5 their
   centre plane is y 24.0, the plate's +y edge (core_y / 2 = 24.0): the arms overhang 1.5 mm and the saddle 0.6 mm
   (17.7 mm2 of downward faces at z 1.6 in frame.stl). That halves the root of the wall that carries the cell, at the
   place where fe.md found the landing peak (the +x +y latch-arm root). Fix: grow the core plate on +y to y 26.5
   between x -11 and 11, with the outline's R1.5 convex and R2.5 concave corners (or core_y 53); rerun frame.py,
   canopy.py and the FE landing case.
4. Frame: sharp inside corners at the known hot spots, so no fillet can be called out. (a) The keel and spoke inner
   ends, cut vertically at r 7.3 where they meet the pod top: the fatigue-governing spot and the flat-drop in-plane hot
   spot (drop_fatigue.md findings 7 and 8); fix with a 45 deg cone from r 7.3 at the pod top to r 9.7 at z 4.0 (an
   inward fillet would reach the motor base at r 6.75). (b) Each end stop meets the guard wall in a sharp vertical T,
   the across-layer hot spot of the flat and nose drops (finding 5); fix with R2.0 fillets in plan at both ends of
   each stop. (c) Latch-arm, saddle and cheek roots at the plate top: fix with R1.0 fillets. (d) Rib tops meeting the
   guard walls over the feet (the energy-method flat-drop hot spot): R1.0. Rerun sim/fe and sim/fe_extra after.
5. Frame: the motor bore dia 3.5 leaves a 0.65 mm web to the M1.4 holes (checks.json motor_pod_web_mm), under two
   0.42 lines. Fix as params.json already plans: measure the shaft clip and set 3.0 (web 0.90).
6. Fit heights off the 0.20 layer grid. The foot pin is 0.9 long (pin_len): it slices to 0.8 or 1.0, and at 1.0 it
   can bottom in the 1.0-deep blind hole whose bridged ceiling sags, so the foot stands proud. The latch-nub underside
   at 18.3 (latch_nub_z0) slices to 18.2 or 18.4, moving the canopy float between 0.4 and 0.6. Fix: pin_len 0.8;
   nub underside 18.4 with canopy.py's hold-down check rerun; set every fit height on a multiple of 0.20 above the
   build face.
7. No datum features or tolerances anywhere, and three throat tolerances: the sheets say "Not toleranced" with the
   CAD origin (not a physical feature) as the only reference; docs/BUILD.md section 0 allows -0.3/+0.1, review item
   27 sets -0.2/+0.1, and the tip stack uses 0.1 on radius. Fix: the datum frame of 1.7 (A bed face, B motor-bore
   pattern, D to G pin pairs) and the single band 52.3 to 52.6 everywhere.
8. Print files out of step with the model. plates.py (17:23) now defines six plates, but the only sliced files in
   print_ready/ are PLATE_1, 2 and 3 of 21 Nov 14:45, which predate the as-ordered frame (bay lift, end stops, cell_y,
   8 mm feet, rear tongue) and the stand's 1.2 mm counterbores, board seat and 30-coin pocket. A drawing whose note N2
   names a plate file that does not match the model is rejected. Fix: once the geometry freezes, run plates.py for all
   six plates and cite each 3MF by its hash in N2.
9. Seam position is a process setting the geometry depends on: the +y throat reliefs work only if every throat loop
   starts in them (seam position "back"). Fix: note N10 on P1-FRM-001, and the released 3MF named in N2.
10. Parts list against the BOM: the tray's 2 x M1.4 x 5 self-tappers are in no BOM line (the board's box holds four,
    all used by the board), while BOM.csv lists "M2 x 5 screws (6 used: vision tray)"; the CAD uses 2 x M2 x 5
    (adapter), 2 x M2 x 4 (front bracket) and 1 x M2 x 5 (optional rear bracket). Fix: one fastener table, copied into
    both the parts list and BOM.csv.

## 4. Sources

Standards (read for edition status 22 Nov 2026): ASME Y14.5-2018 (R2024), Y14.1-2020, Y14.2-2014, Y14.3-2012,
Y14.24-2020, Y14.34-2013 (R2024), Y14.35 (2014 and 2025), Y14.41 (2019 and 2026), Y14.46-2022, Y14.100-2017; ISO 965-1.

Material data:

- [BP] Bambu Lab, PLA Basic Technical Data Sheet V2.0:
  https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf (density, Tg, HDT,
  Vicat, ISO 527 and 178 properties in X-Y and Z, specimen conditions, recommended settings).
- [VW] von Windheim N., Collinson D. W., Lau T., Brinson L. C., Gall K., Rapid Prototyping Journal 27(7) (2021)
  1327 to 1336, DOI 10.1108/RPJ-08-2020-0205 (as-printed strength flat and upright; values as read in
  drop_fatigue.md).
- [ES] Ezeh O. H., Susmel L., International Journal of Fatigue 126 (2019) 319 (in-plane strength, S-N curves).
- [AS] Ahmed A. A., Susmel L., Fatigue and Fracture of Engineering Materials and Structures 41 (2018) 2071 (linear,
  brittle behaviour).
- [PR] Prusament PLA data sheet v1.1 (interlayer adhesion 17 +/- 3 MPa, own method).
- [GR] Grasso M. et al., Rapid Prototyping Journal (2018), DOI 10.1108/RPJ-04-2017-0055 (strength against
  temperature).
- [TK] Tychanicz-Kwiecien M., Grosicki S., Markowicz M., "Experimental Investigation of Thermal Conductivity of
  Selected 3D-Printed Materials", Materials 18(17) (2025) 3950, DOI 10.3390/ma18173950 (printed PLA 0.182 W/(m K) at
  21.5 C and 0.202 at 49.5 C, 100 % infill, ASTM E1530).
- [PL1] PLA material data sheet, 0.13 W/(m K) (heat.md source PL1).
- [PY] Pyda M., Bopp R. C., Wunderlich B., "Heat capacity of poly(lactic acid)", Journal of Chemical Thermodynamics
  36(9) (2004) 731 to 742, DOI 10.1016/j.jct.2004.05.003 (as used in heat.md).
- [MF] MakeItFrom, polylactic acid: specific heat 1800 J/(kg K), citing Harper (1999) and Brydson (1999).
- [LA] Morgan R. V. et al., "Emissivity Measurements of Additively Manufactured Materials", Los Alamos National
  Laboratory report (2017), OSTI 1341825, DOI 10.2172/1341825 (printed PLA and ABS about 0.92).
- [M1] RCinpower GTS V3 1003 18000KV manual (Rotorama), as cited in heat.md (107 g at full output on 3.7 V).
- [CF] docs/record/notes/cfd.md and sim/duct_cfd/fig_record/data/lip/ (lip-duct flow speeds), as used in heat.md.

Project files: the files of section 0; docs/BOM.csv; docs/BUILD.md; docs/deploy/ORDER_LEAN.md.
