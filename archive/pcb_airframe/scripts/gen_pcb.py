"""Generate hardware/pursuit.kicad_pcb from design.py via the KiCad 10
pcbnew API. Run with KiCad's bundled python3.

Board coords: origin at board centre, +y = REAR, -y = FRONT (camera end).
Everything below in mm; converted at the API boundary.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import design
import footprints as fplib_mod

try:                      # absent under plain python3 (check_place only
    import pcbnew         # needs the PLACE tables, not the KiCad API)
    from pcbnew import VECTOR2I, FromMM
except ModuleNotFoundError:
    pcbnew = None

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware"))
KFP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
OX, OY = 150.0, 100.0        # canvas offset of board centre

# ---------------------------------------------------------------- geometry --
WHEELBASE = 100.0
MOTOR_R = WHEELBASE / 2                    # 50.0 radial
C45 = math.cos(math.radians(45))
MX = MOTOR_R * C45                         # 35.355 → motor centres (±MX, ±MY)
RING_OUT = 10.6                            # motor ring outer radius
MOTOR_HOLE_D = 8.70                        # CLEARANCE fit, not press fit.
# An 8.45mm hole for an 8.50mm can is a 0.05mm interference, but JLCPCB's
# routed-outline tolerance is +/-0.2mm: at -0.2 the interference becomes
# 0.25mm and the hoop stress at the tie-hole edge reaches ~4.5x FR4's
# tensile strength (the ring cracks as the motor goes in); at +0.2 it is a
# 0.15mm clearance and there is no press fit at all. There is no tolerance
# window, so the fit is made a deliberate clearance and retention comes
# from the zip ties (+ a drop of CA if needed).
ARM_HALF = 6.0                             # arm width 12.0. Research said
# >=10mm for crash survival; 12 also gives the VBAT pour a clear channel
# past the 2mm M_SW jog and the LED lane, which at 10mm pinched the arm
# copper into an island. Costs ~0.7g total.
PLATE_HALF = 21.0                          # centre plate 42x42
# REV D power bay: a rectangular tab off the REAR edge, between the two rear
# arm exits, carrying the XT30 (belly), the P-FET and the boost. Its half-
# width is exactly the arm-exit abscissa p_top.x = PLATE_HALF - 2*ARM_HALF*cos45
# so its side edges meet the arm edges at the existing exit points. Only
# the two +y quadrants carry it; the front is unchanged.
REAR_TAB_DEPTH = 15.0
TAB_HALF = PLATE_HALF - 2 * ARM_HALF * C45          # 12.515
TIE_HOLE_OFFSET = 7.5                      # motor zip-tie holes, perp to arm
# Webs with the above: hole edge -> tie hole = 7.5-1.6-4.35 = 1.55mm,
# tie hole -> ring edge = 10.6-7.5-1.6 = 1.50mm. Worst case at +/-0.2 on
# both routed edges: 1.15 / 1.10mm, still above JLCPCB's 1.0mm minimum.
MOTOR_CU_KEEPOUT_R = 5.7                   # no copper within this radius of
# a motor centre: the metal can spans all 1.6mm of board thickness, and the
# pours otherwise come within 0.41mm of the routed wall on BOTH faces —
# one mask scratch and the can bridges VBAT to GND across the pack.
# Camera-bracket hardware must be NYLON (see BOM). A metal M2 head sits on
# the VBAT pour and a metal nut on the GND pour, 1.6mm apart through the
# board — that is a dead short across the pack if either scratches mask.
ARC_STEP_DEG = 4.0

# REV E: the PCB is no longer the airframe. JLCPCB refused rev D on 2026-10-02
# ("drone-related sensitive information"), so rev E is made OUTSIDE China, and
# makers there price by the board's bounding box: rev D's 91.9mm square was
# GBP 75.71 a board at PCB Train. Rev E keeps rev D's centre plate, power bay
# and motor-drive stages exactly where they were, cuts the arms off just past
# the motor terminals, and fills the outline out to a plain rectangle. The
# motors move onto 3D-printed arms (pursuit_printed) and reach the board by
# their own leads. Rev E.1 (2026-10-19): the rectangle becomes a 64.5 mm
# SQUARE. The nose and tail edges are fixed by the USB-C overhang and the
# rear power bay, so the square is made by widening x, not by shortening y;
# nothing moves, the extra 3.75 mm each side is where the printed frame's
# rails sit. Same bounding-box area class at the outside-China makers.
BOARD_X = 32.25           # half-width (64.5 square)
BOARD_Y_FRONT = -28.5     # nose edge (USB-C end)
BOARD_Y_REAR = 36.0       # tail edge (rear power bay + XT30)
BOARD_CORNER_R = 2.0

FAB = dict(                                # JLCPCB, locked from research
    edge_clearance=0.4, via_drill=0.4, via_dia=0.8,
    sig_w=0.3, pwr_w=0.6, motor_w=2.0, fine_w=0.15, src_w=1.2,
    mid_w=0.8,
)

# Motor numbering: M1 FL(-x,-y)  M2 FR(+x,-y)  M3 RL(-x,+y)  M4 RR(+x,+y)
MOTOR_POS = {1: (-MX, -MX), 2: (MX, -MX), 3: (-MX, MX), 4: (MX, MX)}
SIGN = {1: (-1, -1), 2: (1, -1), 3: (-1, 1), 4: (1, 1)}

# ------------------------------------------------------------- placements --
# ref: (x, y, rot_deg, side)  rot is KiCad CCW; side 'B' flips about x-axis
#
# Architecture: motor-drive stages march out along each arm (gate R + pull-
# down at the plate corner, Q at the corner tip, flyback D on the arm,
# motor pads at radial 39.5) so the centre plate stays uncongested.
def _arm_rot(i):
    sx, sy = SIGN[i]
    return math.degrees(math.atan2(-sy, sx))     # long axis along the arm


def _radial(i, r, perp=0.0):
    sx, sy = SIGN[i]
    ux, uy = sx * C45, sy * C45
    px, py = -uy, ux
    return (r * ux + perp * px, r * uy + perp * py)


PLACE = {
    "U1":  (0.0, -8.0, 0, "F"),      # XIAO, USB/camera edge at -y (front)
    # Test points, rev B. North plate, in a row, 3.5mm apart. This is the
    # only large area of the board that is NOT underneath the module: the
    # XIAO body covers x +-8.9 and y -18.5..+2.5, so anything probed inside
    # that rectangle has to be reached past a seated module -- which is what
    # made bring-up measurements so unreliable in the first place. Ordered
    # VBAT / 3V3 / GND west to east, matching the silkscreen legend.
    "TP1": (2.8, 14.8, 0, "F"),      # VBAT
    "TP2": (6.3, 14.8, 0, "F"),      # 3V3
    "TP3": (9.8, 14.8, 0, "F"),      # GND
    "U2":  (0.0, 10.2, 0, "F"),      # IMU at centre, axes board-aligned
    "C2":  (-4.5, 10.4, 90, "F"),     # VDD bypass
    "C4":  (-6.8, 10.2, 90, "F"),    # VDD bulk
    "C3":  (4.5, 10.4, 90, "F"),      # VDDIO bypass
    "C6":  (5.4, 4.3, 0, "F"),       # 3V3 bulk
    "C7":  (7.3, 11.4, 90, "F"),     # 3V3 WiFi-burst bulk
    "R9":  (-11.9, 10.2, 270, "F"),  # SDA pullup (pad1=SDA south)
    "R10": (-9.4, 10.2, 270, "F"),   # SCL pullup (pad1=SCL south)
    "R11": (19.0, -6.0, 90, "F"),    # VBAT divider top
    "R12": (19.0, -2.0, 90, "F"),    # divider bottom
    "C8":  (19.0, -9.5, 90, "F"),    # sense filter
    # REV D: XT30UPB-M on the BELLY, rear-centre, plug pointing down at the
    # pack, at the tab's rear edge: the ToF carrier hangs rearward on its
    # header to y~20 on the belly, so the connector cannot sit at y 19.5.
    # Pad 1 (-) at (-2.5,31.5), pad 2 (+, VBAT_RAW) at (+2.5,31.5). The two
    # 3mm THT pads are a 3.4mm keep-out on BOTH faces; nothing SMD sits
    # inside |x|<4.2, 29.8<y<33.2.
    "J1":  (-2.5, 31.5, 0, "B"),
    # rev C bulk bank, six 100uF 1206 replacing the single belly polymer C1.
    # Four sit at the arm roots where the FETs draw their current; two more
    # flank the pack entry. Every site was solved against the live courtyard
    # set and the real Edge.Cuts loop, so all six clear 2.5mm to any edge.
    "C1":  (-10.5, 15.8, 0, "B"),    # bulk cap, rear-left belly
    # REV D: 1x04. The row runs toward +x from its origin (MEASURED off the
    # built board, not inferred). Pin 1 sits where the old 1x07's pin 2 was
    # (x -4.86), so
    # the four live pads keep their physical positions and the SDA/SCL/3V3/
    # GND routing is unchanged apart from the pad numbers.
    "J2":  (-4.86, 7.0, 270, "B"),   # ToF header row, belly; breakout lies
                                     # flat rearward (battery is belly-front)
    # ---- REV D power bay, on the rear tab (top face, y 21..35) ----------
    # Row A (y~24.6): VIN bypass, boost IC, feedback divider, P-FET.
    # Row B (y~30):   inductor, Schottky, gate pulldown; output cap at y 33.
    # U3 is rotated 180 so FB (pin 3) faces the divider and SW (pin 1) faces
    # the inductor: FB trace ~3mm, SW loop ~6mm. C14 is rotated 180 so its
    # VBAT pad (1) faces U3's VIN. Iterated against check_place, then DRC.
    # REV E power bay: TPS61023 (SOT-563, synchronous, no D5). U3 pins 1-3
    # (FB, EN, VIN) face west, 4-6 (GND, SW, VOUT) east. SW goes straight east
    # into L1, whose other pad is VBAT beside Q5's source column; C14 sits
    # south across VIN/GND, C15 north on VOUT; the FB divider is west.
    "U3":  (-5.0, 25.0, 0, "F"),
    "L1":  (-1.4, 25.0, 0, "F"),     # WE-MAPI 3015: pad1 SW west, pad2 VBAT east
    "C14": (-5.2, 27.5, 0, "F"),     # VIN bypass: pad1 VBAT west, pad2 GND east
    "C15": (-4.4, 21.95, 0, "F"),     # VOUT: pad1 +5V west, pad2 GND east
    "R16": (-7.9, 23.4, 0, "F"),     # FB top: pad1 +5V west, pad2 FB east
    "R17": (-7.9, 25.0, 180, "F"),   # FB bottom: pad1 FB east, pad2 GND west
    "Q5":  (3.0, 25.0, 0, "F"),      # P-FET: pads 1-3 S west (pour), 5-8 D east
    "R15": (2.5, 28.3, 0, "F"),      # Q5 gate pulldown, north of Q5
    "R13": (10.75, -10.9, 0, "F"),   # LED1 series R
    "R14": (11.5, 19.0, 180, "F"),   # LED2 series R
    # REV E: inboard of the motor terminals, on arm 2's LED lane (perp 5),
    # turned 180 so its anode faces the lane and its cathode faces outboard.
    "LED1": _radial(2, 32.0, 5.0) + (_arm_rot(2) + 180, "F"),
    "LED2": (7.5, 19.5, 0, "F"),     # rear plate edge, red
    **{f"R{i}": _radial(i, 19.2) + (_arm_rot(i), "F") for i in (1, 2, 3, 4)},
    **{f"R{i+4}": _radial(i, 18.65, -2.55) + (_arm_rot(i), "F")
       for i in (1, 2, 3, 4)},
    **{f"Q{i}": _radial(i, 23.2) + (_arm_rot(i), "F") for i in (1, 2, 3, 4)},
    # REV E: flyback 1mm inboard, motor-lead pads from radial 39.5 (the old
    # arm tip) in to 35.0, inside the rectangle's corners.
    **{f"D{i}": _radial(i, 30.0) + (_arm_rot(i), "F") for i in (1, 2, 3, 4)},
    # Turned 180 from rev D (arm + 270): the footprint's "+"/"-" marks print
    # on the OUTBOARD side, clear of the flyback. Pad 1 (VBAT) is now at arm
    # perp -1.27 and pad 2 (M_SW) at +1.27; routes.py follows.
    **{f"MT{i}": _radial(i, 35.0) + (_arm_rot(i) + 270, "F") for i in (1, 2, 3, 4)},
    # VBAT ceramic bypass, one per motor stage, on the BELLY directly
    # opposite the flyback diode (radial 29 = D's VBAT pad). This is where
    # the commutation edge actually happens: the low-side FET chops the
    # pack current 0 -> 2.75A in tens of ns and the loop closes through D.
    # Belly placement puts the GND pad straight into the B.Cu pour with no
    # return routing, and the VBAT side is tied explicitly to D pad 1
    # rather than relying on pour continuity along the arm.
    # rev C: BELLY -> TOP. Perp stays at 3.4.
    #
    # Economic PCBA is single-sided at ANY price, so every belly part pushes
    # the whole order up a tier -- about $58 of fixed fees, roughly ten times
    # what the two extra copper layers cost. Moving these four is most of that
    # saving, and it is free: on the top face their VBAT pad lands directly on
    # the F.Cu VBAT pour, so the B.Cu track that used to lift it is gone.
    #
    # Perp 2.7 was tried, to also clear JLCPCB's 2.5mm component-to-edge rule.
    # It does not fit. At 2.7 the cap's GROUND pad closes to 0.8mm centre-to-
    # centre with the flyback's VBAT via cluster at perp 1.9 -- which is zero
    # copper clearance, and DRC said so nine times. The arm is 12mm wide with a
    # flyback down the middle; there is no perp that satisfies both. The edge
    # rule loses, because it is a yield GUIDELINE and this is a short.
    **{f"C{i+9}": _radial(i, 28.0, 3.4) + (_arm_rot(i), "F")
       for i in (1, 2, 3, 4)},
}

MOUNT_HOLES = [  # (x, y, footprint)
    (-16.3, 6.0, "Strap_Hole_3.2"),            # rear battery strap pair
    (14.6, 2.5, "Strap_Hole_3.2"),             # (front of pack: velcro pad)
]
# No camera-bracket screw holes: every position that suited a bracket sat on
# top of a motor-drive stage or its ground vias, and metal M2 hardware there
# would bridge the VBAT pour (head) to the GND pour (nut) through the board.
# The camera mounts on a foam/printed clip gripping the front edge instead —
# standard practice at this scale, lighter, and non-conductive.
# REV E: the motor zip-tie holes went with the motor rings. Four holes for
# M3 NYLON screws into the printed frame instead: front pair either side of
# the module nose, rear pair outboard of the power bay. Each is >= 7mm off the
# nearest motor-stage diagonal and leaves >= 1.4mm of board to the edge.
# Nylon, because a metal screw head on the F.Cu VBAT pour and its nut on the
# B.Cu GND pour are 1.6mm apart through the board.
MOUNT_HOLES += [(-15.0, -25.5, "Strap_Hole_3.2"), (15.0, -25.5, "Strap_Hole_3.2"),
                (-20.0, 33.0, "Strap_Hole_3.2"), (20.0, 33.0, "Strap_Hole_3.2")]


def P(x, y):
    return VECTOR2I(FromMM(x + OX), FromMM(y + OY))


# ------------------------------------------------------------------ outline --
def quadrant_path(tab=0.0):
    """CCW outline path for quadrant (+x, +y), from (0, PLATE_HALF) to
    (PLATE_HALF, 0), arm + motor-ring arc included. Returns list of (x, y)."""
    c = C45
    m = (MX, MX)
    # arm edge lines: diagonal dir u=(c,c), offsets ±ARM_HALF along p=(-c,c)
    # plate exit points
    p_top = (PLATE_HALF - ARM_HALF / c + ARM_HALF * c, PLATE_HALF)      # on y=PLATE_HALF
    # solved directly: line t*u + a*p crosses y=PLATE_HALF at
    t_top = (PLATE_HALF - ARM_HALF * c) / c
    p_top = (t_top * c - ARM_HALF * c, PLATE_HALF)
    t_right = (PLATE_HALF - ARM_HALF * c) / c
    p_right = (PLATE_HALF, t_right * c - ARM_HALF * c)
    # arm edge / ring intersections (near side), from |Q-M|=RING_OUT
    s = math.sqrt(RING_OUT ** 2 / (2 * c * c) - ARM_HALF ** 2)   # along-diag half-chord
    t_hit = MOTOR_R - s
    q_a = ((t_hit) * c - ARM_HALF * c, (t_hit) * c + ARM_HALF * c)   # +offset edge
    q_b = ((t_hit) * c + ARM_HALF * c, (t_hit) * c - ARM_HALF * c)   # -offset edge
    # arc from q_a around the OUTSIDE (through the tip) to q_b
    a1 = math.degrees(math.atan2(q_a[1] - m[1], q_a[0] - m[0]))
    a2 = math.degrees(math.atan2(q_b[1] - m[1], q_b[0] - m[0]))
    # sweep CCW-negative (clockwise in math coords) from a1 down to a2 passes
    # through 45° (the tip pointing away from origin) — verify and build
    def norm(a):
        while a < 0:
            a += 360
        return a % 360
    a1n, a2n = norm(a1), norm(a2)
    # go from a1 to a2 the long way that includes 45°
    # rear tab: enter the quadrant at the tab's outer corner, drop to p_top
    pts = ([(p_top[0], PLATE_HALF + tab)] if tab else []) + [p_top, q_a]
    # choose direction: try decreasing from a1n, wrapping, until a2n
    sweep_ccw = (a2n - a1n) % 360
    sweep_cw = (a1n - a2n) % 360
    mid_ccw = norm(a1n + sweep_ccw / 2)
    use_ccw = min(abs(mid_ccw - 45), 360 - abs(mid_ccw - 45)) < 90
    sweep = sweep_ccw if use_ccw else -sweep_cw
    n = max(8, int(abs(sweep) / ARC_STEP_DEG))
    for k in range(1, n + 1):
        a = math.radians(a1n + sweep * k / n)
        pts.append((m[0] + RING_OUT * math.cos(a), m[1] + RING_OUT * math.sin(a)))
    pts += [q_b, p_right]
    return pts


def outline_points():
    """REV E: a rounded rectangle. CCW in board coords."""
    x0, x1, y0, y1, r = (-BOARD_X, BOARD_X, BOARD_Y_FRONT, BOARD_Y_REAR,
                         BOARD_CORNER_R)
    pts = []
    for (cx, cy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                         (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(0, 91, 10):
            a = math.radians(a0 + k)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def add_outline(board):
    pts = outline_points()
    layer = pcbnew.Edge_Cuts
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        if abs(x1 - x2) < 1e-9 and abs(y1 - y2) < 1e-9:
            continue
        seg = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(P(x1, y1))
        seg.SetEnd(P(x2, y2))
        seg.SetLayer(layer)
        seg.SetWidth(FromMM(0.1))
        board.Add(seg)
    # REV E: no motor holes. The motors sit in the printed arms.


# ---------------------------------------------------------------- build up --
def load_footprint(comp):
    lib = comp["lib"]
    name = comp["footprint"]
    if lib is None:
        path = os.path.join(HW, "pursuit.pretty")
    else:
        path = os.path.join(KFP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    assert fp, f"footprint {name} not found in {path}"
    return fp


def build():
    assert MOTOR_HOLE_D, "MOTOR_HOLE_D pending research"
    board = pcbnew.CreateEmptyBoard() if hasattr(pcbnew, "CreateEmptyBoard") \
        else pcbnew.BOARD()

    nets = {}
    for name in design.NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    # FOUR LAYERS, rev C. Bought as ROUTING FREEDOM, not as current capacity:
    # JLCPCB's 4-layer stackup (JLC04161H-7628) puts 0.0152mm of copper on the
    # inners, 43% of the outer weight, so the planes parallel the pack path but
    # do not carry it. What they actually buy is somewhere for the belly
    # capacitors' routing to go, which lets C1 and C10-C13 move to the top face
    # and keeps the whole assembly run SINGLE-SIDED -- and Economic PCBA has no
    # double-sided option at any price, so one belly part costs ~$58 in tier
    # fees, roughly ten times what the two extra layers cost.
    board.SetCopperLayerCount(COPPER_LAYERS)

    bds = board.GetDesignSettings()
    bds.SetBoardThickness(FromMM(1.6))
    bds.m_CopperEdgeClearance = FromMM(FAB["edge_clearance"])
    bds.m_TrackMinWidth = FromMM(0.15)
    bds.m_ViasMinSize = FromMM(0.5)
    bds.m_MinThroughDrill = FromMM(0.3)
    # Accept a single thermal spoke. KiCad's default demands two, and on the
    # two pads that cannot get two -- U1.9 (module GND) and J4.1 (VBAT to the
    # module) -- the neighbouring tracks block the other three directions, so
    # the only way to satisfy the default is to go back to a solid pour tie,
    # which is the exact defect this revision exists to remove. One 0.3mm
    # spoke in 1oz copper carries ~0.9A for a 10C rise (IPC-2221 external);
    # both pads serve the XIAO alone, whose worst case is a WiFi TX burst
    # under 0.6A. The pack terminals (J1, J5) are forced solid in build() and
    # are unaffected by this. The motor terminals are relieved as of
    # 2026-09-21; each is fed by its own 1.2mm VBAT spine, so a pad that
    # resolves only one spoke toward the pour is still fully supplied.
    bds.m_MinResolvedSpokes = 1

    placed = {}
    for ref, comp in design.COMPONENTS.items():
        assert comp["pins"] != design.PENDING, f"{ref} PENDING"
        assert ref in PLACE, f"no placement for {ref}"
        fp = load_footprint(comp)
        fp.SetReference(ref)
        fp.SetValue(comp["value"])
        x, y, rot, side = PLACE[ref]
        board.Add(fp)
        if side == "B":
            fp.Flip(P(x, y), False)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            net = comp["pins"].get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        # Battery-current terminals stay solid-connected to the pour: these
        # carry up to ~10A and a 4-spoke relief would be the bottleneck.
        # Everything else keeps thermal relief so it can be hand-soldered.
        #
        # Rev B: U1 has LEFT this list. In rev A it was here for a different
        # and less happy reason -- a 1.8mm pad on a 1.0mm drill leaves a
        # 0.40mm annulus, the thermal spoke was also 0.40mm, so no spoke could
        # be placed and KiCad fell back to solid. That is the whole cold-joint
        # story: three of the five bad joints found during bring-up were on
        # this footprint (two header pins and the 3V3 socket), each presenting
        # as a dead peripheral rather than as a bad joint. The spoke is 0.30mm
        # now (see add_zone), so relief forms in the annulus that already
        # exists and U1 solders like a normal pad. Its pins carry signals and
        # the module's own supply, well under 1A.
        #
        # J4 STAYS. It was the obvious next candidate -- same argument, same
        # kind of pad -- and it was tried. But J4.1 is the only place the F.Cu
        # VBAT pour crosses the waist: relieve it and the pour splits into
        # 2281mm^2 plus a stranded 91mm^2 pocket, which is what the island
        # audit is there to catch. There is no room to route a deliberate
        # bridge instead; the +3V3 corridor at y5.7 and the J2 pad row fence
        # that gap completely. J4 was also not one of the five failures. So it
        # keeps the solid tie, and the plane stays whole.
        #
        # 2026-09-21: MT1-MT4 have LEFT this list. They were kept solid on the
        # argument that they "carry the pack". They do not: a motor terminal
        # carries ONE motor, 2.75A at stall, and each already has its own
        # 1.2mm B.Cu VBAT spine (routes.py) that passes that alone, so motor
        # current never depended on the pour tie. What the solid tie did do is
        # heat-sink the joint -- and two of the five cold joints on rev A were
        # motor pins. Rev B answered with a wider annulus but left the tie;
        # rev C then added In2 and tied the same four pads solidly into a
        # SECOND plane (measured: ring copper 95% on F.Cu, 100% on In2), so the
        # joints with the worst record got harder to solder, not easier. They
        # now take the zone's 0.3mm relief like U1, on both layers. J1 and J5
        # are the real pack terminals (J5 is the 10A pigtail) and stay solid.
        # REV D: J4 and J5 no longer exist. J1 (now the XT30) and Q5 (the
        # P-FET, whose DFN pads carry the full pack current) stay solid.
        if ref == "U3":
            # REV E: SOT-563 at 0.5mm pitch, 0.35mm lands: a 0.15mm pad gap,
            # below the board's general 0.2mm rule. Same treatment as the IMU
            # footprint (local 0.1mm, mask margin 0). Aisler: 0.125mm min.
            fp.SetLocalClearance(FromMM(0.1))
            fp.SetLocalSolderMaskMargin(FromMM(0.0))
        if ref == "Q5":
            for pad in fp.Pads():
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if ref == "J1":
            # REV D: the XT30 is HAND-soldered, so a solid tie into the GND
            # plane would be rev A's cold-joint failure on the one joint that
            # carries the whole pack. Instead: thermal relief with WIDE spokes.
            # 4 x 1.0mm in 1oz is ~12A (IPC-2221, 10C rise) before the In1
            # plane is counted, against an 11A peak and a ~5A hover average.
            # Pad 2 (VBAT_RAW) has no pour on its net; this affects pad 1 (GND).
            for pad in fp.Pads():
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
                # the setter was renamed between KiCad 8 and 10; try each
                # known spelling and FAIL if none exists rather than silently
                # shipping default 0.3mm spokes on the pack terminal.
                for nm in ("SetThermalSpokeWidth", "SetLocalThermalSpokeWidthOverride"):
                    if hasattr(pad, nm):
                        getattr(pad, nm)(FromMM(1.0)); break
                else:
                    raise AttributeError("PAD: no thermal-spoke-width setter")
                for nm in ("SetThermalGap", "SetLocalThermalGapOverride"):
                    if hasattr(pad, nm):
                        getattr(pad, nm)(FromMM(0.3)); break
                else:
                    raise AttributeError("PAD: no thermal-gap setter")
        # Reference designators live on the Fab layer (assembly-drawing
        # convention): at 2.5mm passive pitch, silk refdes collide with each
        # other and sit over pads. The build aid is docs/assembly_*.svg.
        fab = pcbnew.B_Fab if side == "B" else pcbnew.F_Fab
        fp.Reference().SetLayer(fab)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(FromMM(0.8), FromMM(0.8)))
        fp.Reference().SetTextThickness(FromMM(0.12))
        fp.Value().SetLayer(fab)
        fp.Value().SetVisible(False)
        # REV E.1: Aisler read the BOM straight out of this file and auto-
        # assign a part only on a 100 % match of a footprint field named MPN
        # (community.aisler.net/t/kicad/88). Same part table and the same
        # "is this machine-placed" rule as gen_jlcpcb, so the field agrees
        # with BOM_MPN.csv by construction. Hand-fitted parts (THT, bottom
        # side, pads-only) get no MPN and are flagged exclude-from-BOM so a
        # maker's importer lists them as not-for-assembly.
        import gen_jlcpcb as _mpn
        _is_tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        if _is_tht or side == "B" or comp.get("dnf"):
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)
        else:
            _mk = ref if ref in _mpn.MPN else ref.rstrip("0123456789")
            _mfr, _part, _ = _mpn.MPN[_mk]       # KeyError = missing MPN, on purpose
            # KiCad 10 pcbnew: fields, not properties. Created hidden on the
            # Fab layer so they never reach the silk or the gerbers.
            for _fname, _fval in (("MPN", _part), ("Manufacturer", _mfr)):
                fp.SetField(_fname, _fval)
                _f = fp.GetField(_fname)
                _f.SetVisible(False)
                _f.SetLayer(pcbnew.B_Fab if side == "B" else pcbnew.F_Fab)
        placed[ref] = fp

    for i, (x, y, name) in enumerate(MOUNT_HOLES):
        lib = os.path.join(HW, "pursuit.pretty") if name.startswith(("Screw", "Strap")) \
            else os.path.join(KFP, "MountingHole.pretty")
        fp = pcbnew.FootprintLoad(lib, name)
        assert fp, f"hole footprint {name} missing"
        fp.SetReference(f"H{i+1}")
        fp.Reference().SetVisible(False)
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Value().SetVisible(False)
        fp.Value().SetLayer(pcbnew.F_Fab)
        board.Add(fp)
        fp.SetPosition(P(x, y))

    add_outline(board)
    return board, nets, placed


COPPER_LAYERS = 4


def all_copper():
    """Every copper layer, so a keepout cannot be written for only two.

    This exists because `add_keepout`/`add_round_keepout` used to default to
    (F_Cu, B_Cu). That default is silently wrong the moment inner layers are
    added: the motor keepouts stop holding copper away from the metal motor
    cans on In1 and In2, and a can then bridges the In2 VBAT plane to the In1
    GND plane straight through the board. Nothing in DRC objects -- the planes
    are legitimately there, the can is not in the design."""
    order = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu,
             pcbnew.In4_Cu, pcbnew.B_Cu)
    cu = [order[0]] + list(order[1:COPPER_LAYERS - 1]) + [pcbnew.B_Cu]
    assert len(cu) == COPPER_LAYERS, f"{len(cu)} layers for a {COPPER_LAYERS}-layer board"
    return tuple(cu)


def add_zone(board, net, layer, margin=0.0):
    """Full-board rectangular zone; the fill clips to the outline."""
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetLocalClearance(FromMM(0.3))
    z.SetMinThickness(FromMM(0.25))
    # Thermal relief, not solid. Both pours are ~2200mm^2 of 1oz copper; a
    # solid tie makes every hand-soldered plane pad a heat sink that a
    # student's iron cannot wet, which would put cold joints on exactly the
    # pads carrying 10A. Four 0.5mm spokes still pass ~3A. The genuine
    # high-current terminals are overridden back to solid in build().
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    # Delete pour fragments that reach no pad. Floating copper is not
    # harmful here but it hides real islands in the audit, and a fragment
    # that DOES hold a pad must be caught rather than buried in noise.
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(FromMM(0.25))
    # 0.4 -> 0.3. This one number is the whole cold-joint story. A thermal
    # spoke has to fit inside the pad's annular ring, and on this board the
    # ring is 0.40mm nearly everywhere (1.8mm pad, 1.0mm drill) -- exactly the
    # old spoke width, so no spoke could be placed and KiCad silently fell
    # back to a SOLID pour connection. A solid tie into 2200mm^2 of 1oz copper
    # wicks heat out of the joint faster than a 60W iron puts it in, which is
    # how five separate joints on the rev A board came out cold: two motor
    # pins, two header pins and the 3V3 socket. Two 0.3mm spokes at 1oz carry
    # ~1.5A, which is ample for every pad that keeps relief. Only the pack
    # terminals (J1, J5) and J4 are still forced solid in build(); the four
    # motor terminals joined the relieved set on 2026-09-21 (see build()).
    #
    # The alternative fix -- widen the pads until a 0.4mm spoke fits -- was
    # tried first and does not work on this board. The XIAO carrier cannot
    # grow in ANY direction: inboard is the waist where every signal crosses,
    # outboard is the channel carrying SCL, M2_PWM, LED_CTRL and VBAT_SENSE,
    # and the 0.74mm gaps BETWEEN pads in a column are themselves routing
    # lanes. Each attempt put 12-16 tracks into violation for 0.25mm of ring.
    z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetIsFilled(False)
    ext = MX + RING_OUT + 1
    pts = [(-ext, -ext), (ext, -ext), (ext, ext), (-ext, ext)]
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for (x, y) in pts:
        chain.Append(P(x, y))
    chain.SetClosed(True)
    z.Outline().AddOutline(chain)
    board.Add(z)
    return z


def _rule_area(board, pts, name, layers, no_tracks):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowTracks(no_tracks)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for lyr in layers:
        ls.AddLayer(lyr)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for (x, y) in pts:
        chain.Append(P(x, y))
    chain.SetClosed(True)
    z.Outline().AddOutline(chain)
    board.Add(z)


def add_keepout(board, x1, y1, x2, y2, name, layers=None, no_tracks=False):
    """Rectangular no-copper rule area. Spans ALL copper unless told otherwise."""
    if layers is None:
        layers = all_copper()
    _rule_area(board, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
               name, layers, no_tracks)


def add_round_keepout(board, cx, cy, r, name, layers=None, no_tracks=False):
    """Circular no-copper rule area — used to hold both pours away from the
    metal motor cans and the M2 camera-bracket hardware, either of which
    otherwise bridges VBAT (top) to GND (bottom) through the board."""
    if layers is None:
        layers = all_copper()
    n = 32
    pts = [(cx + r * math.cos(2 * math.pi * k / n),
            cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    _rule_area(board, pts, name, layers, no_tracks)


def add_silk(board):
    """Silkscreen: functional markings + brand identity.

    Type hierarchy — wordmark 2.2 / motor IDs 1.8 / brand 1.5 / warnings 1.2
    / labels 1.0. Reference designators are NOT here (they live on the Fab
    layer); see docs/assembly_*.svg.
    """
    def text(s, x, y, layer=pcbnew.F_SilkS, size=1.2, angle=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(P(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(max(0.15, size * 0.15)))
        t.SetTextAngleDegrees(angle)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)

    def line(x1, y1, x2, y2, layer=pcbnew.F_SilkS, width=0.25):
        g = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        g.SetStart(P(x1, y1))
        g.SetEnd(P(x2, y2))
        g.SetLayer(layer)
        g.SetWidth(FromMM(width))
        board.Add(g)

    def arm_text(s, i, radial, perp, size, layer=pcbnew.F_SilkS):
        """Text running along arm i. radial/perp are arm-local coords.

        Arms 1&4 and 2&3 are collinear, so half of them would render
        upside-down at the raw arm angle; rotate those 180 deg so every
        label reads the same way round the airframe.
        """
        sx, sy = SIGN[i]
        ux, uy = sx * C45, sy * C45
        px, py = -uy, ux
        x, y = radial * ux + perp * px, radial * uy + perp * py
        ang = _arm_rot(i)
        if ang > 90 or ang <= -90:
            ang += 180
        text(s, x, y, layer=layer, size=size, angle=ang)

    # ---- front mark: the IMU's +X points this way, so mounting needs it ---
    # (2026-11-17: the chevron became a plain word, generic controller silk.)
    text("FRONT", 0.0, -19.6, layer=pcbnew.B_SilkS, size=1.2)

    # ---- brand, on diagonally opposite arms (front-left / rear-right) -----
    # Test point legend. Three bare pads in a row are useless without it --
    # a probe on the wrong one of VBAT / 3V3 / GND during bring-up is how you
    # get a reading you then spend a day explaining. The labels go on the far
    # side of the row from the plate: the near side is C3 and C7, whose own
    # silk and pads leave nothing free. On the top face, which is the side
    # these are probed from.
    # 0.9mm, not 1.1: at 1.1 the four letters of VBAT reach back over J1's
    # silk outline. Still above JLCPCB's 0.8mm minimum legible height, and
    # the stroke stays at the 0.15mm silk floor.
    for label, tx in (("VBAT", 2.8), ("3V3", 6.3), ("GND", 9.8)):
        text(label, tx, 16.9, size=0.9)

    # REV E: no arms to run along; the brand goes up the left and right edges.
    text("PURSUIT-1", -29.75, -6.0, size=1.5, angle=90)   # 2.5 mm in from the edge
    # Legends moved from perp +3.9 to -3.9. C10-C13 came up from the belly to
    # perp +3.4 in rev C, and silk printed across a mask aperture ends up on
    # the solder. -3.9 is where PURSUIT-1 has always sat on arm 1, so this is
    # now consistent rather than merely clear.
    text("Designed by Paing", 29.75, 6.0, size=1.0, angle=90)
    # Revision mark. Rev A carried none, which was survivable while only one
    # board existed. It stops being survivable the moment a rev B arrives on
    # the bench beside it: the two are the same outline, the same placement
    # and the same silk, and they differ in a pour setting, a resistor decade
    # and three pads. Put the answer on the copper.
    # Arm 3, not arm 2: arm 2 carries LED1 out at perp +2.8 and its silk
    # outline reaches the +3.9 lane the other two legends use.
    arm_text("REV E", 3, 30.0, -3.9, 1.2)

    # ---- motor output IDs, belly ------------------------------------------
    # 2026-11-17: rotation labels removed; spin direction is set by the motor
    # wiring and the printed frame, not by this board.
    for i in (1, 2, 3, 4):
        arm_text(f"M{i}", i, 30.5, 0.0, 1.8, layer=pcbnew.B_SilkS)

    # ---- belly wordmark + safety -----------------------------------------
    # REV D: moved onto the tab belly; the XT30 body now sits at y 16.4..22.6.
    text("PURSUIT-1", 0.0, 22.5, layer=pcbnew.B_SilkS, size=1.6)
    # 16.2 -> 17.1, into the 2.3mm gap between the rev B test point row
    # (y 13.6..16.1) and the PURSUIT-1 wordmark (y 18.1..20.3). Silkscreen
    # printed across a mask aperture ends up on the solder.
    text("BAT: CHECK POLARITY", 0.0, 24.8, layer=pcbnew.B_SilkS, size=1.1)
    text("rev E", 13.0, 19.3, layer=pcbnew.B_SilkS, size=1.0)

    # ---- polarity markings, each one BESIDE ITS OWN PART, ON ITS OWN FACE --
    # A free-floating "PIN1=+" used to sit at (-9.0, 19.6). That is 5.8mm off
    # J1, and it lands over C1's belly outline on the pad-2 (GND) side — so
    # whichever part you read it as, it points at the wrong terminal. Both
    # markers below are glyphs placed at the + pad of the part they belong to.
    # "J1+", not a bare "+": a lone glyph here measures 2.95mm to C4 pad 1
    # and 3.20mm to J1 pad 1, i.e. marginally nearer the wrong part. The
    # designator makes it self-identifying regardless of distance.
    # REV D: the XT30 is on the belly and its "+" is PAD 2 (KiCad's AMASS
    # footprint marks it so). Belly silk, beside pad 2, clear of its annulus.
    text("J1+", 2.5, 27.2, layer=pcbnew.B_SilkS, size=1.0)   # B.SilkS, forward of J1 pad 2
    # C1 is a polymer/tantalum bulk cap directly across an unfused 1S LiPo,
    # hand-fitted on the BELLY, so its marker must be on B.SilkS (mirrored)
    # and on the pad-1 side. Its footprint silk bar is also at this end.
    text("+ C1", -18.0, 15.8, layer=pcbnew.B_SilkS, size=1.1)
    # ---- functional labels ------------------------------------------------
    text("ToF", -12.0, 4.4, layer=pcbnew.B_SilkS, size=1.0)
    text("P1", -7.4, 7.0, layer=pcbnew.B_SilkS, size=1.0)
    text("ANT", -5.0, 0.5, size=1.0)


def enforce_silk_minimums(board):
    """Raise every silk stroke to JLCPCB's 0.153mm floor.

    Our own emitters already clamp, but the STOCK KiCad footprints do not:
    127 of the 141 silk graphics on this board arrive at 0.12mm, including
    C1's polarity bar, all four diode cathode bars, the LED cathode marks and
    U2's pin-1 dot — i.e. precisely the marks a hand-builder reads. Below the
    floor JLCPCB's own DFM either thins them to the edge of legibility or
    drops them. VERIFICATION.md certified this as fixed for two rounds while
    it was only ever true of the text.
    """
    floor = FromMM(0.15)
    n = 0
    silk = (pcbnew.F_SilkS, pcbnew.B_SilkS)
    for it in list(board.GetDrawings()):
        if it.GetLayer() in silk and hasattr(it, "GetWidth"):
            if it.GetWidth() < floor:
                it.SetWidth(floor)
                n += 1
    for fp in board.GetFootprints():
        for it in fp.GraphicalItems():
            if it.GetLayer() in silk and hasattr(it, "GetWidth"):
                if it.GetWidth() < floor:
                    it.SetWidth(floor)
                    n += 1
    print(f"silk: raised {n} stroke(s) to 0.15mm")


def fill_zones(board):
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())


def main():
    board, nets, placed = build()
    # ADDITIVE, not moved. The outer pours stay exactly where rev B put them,
    # so every hand-derived track in routes.py keeps its lane and its
    # clearances -- moving the pours inward would have meant re-deriving the
    # whole waist by hand. The inners are new, solid, and stitched to their
    # outer counterparts, which is where the routing freedom comes from.
    add_zone(board, nets["VBAT"], pcbnew.F_Cu)
    add_zone(board, nets["GND"], pcbnew.B_Cu)
    add_zone(board, nets["GND"], pcbnew.In1_Cu)     # L2: solid ground
    add_zone(board, nets["VBAT"], pcbnew.In2_Cu)    # L3: solid pack rail
    # XIAO U.FL antenna corner (module rear-left) — keep copper clear
    add_keepout(board, -9.5, -2.5, -0.5, 3.0, "xiao-antenna")
    # REV D: the belly "waist pocket" (fenced by the SDA, SCL and +3V3 B.Cu
    # trunks) existed to hold J4's GND pad and was bridged to the main pour
    # over the top face. J4 is gone; a GND island under the I2C lanes with
    # nothing in it is just floating copper coupling into SDA/SCL. Keep the
    # pour out of it altogether. B.Cu only; tracks still allowed.
    add_keepout(board, -0.1, -6.5, 3.8, 6.0, "waist-pocket-nofill",
                layers=[pcbnew.B_Cu])
    # Metal motor cans and M2 camera hardware span the full board thickness
    # and would otherwise sit 0.4mm from live copper on BOTH faces.
    # REV E: no motor cans in the board, so no motor copper keepouts.
    # NOTE: no copper keepout at the camera holes. Sterilising copper there
    # would push the Q1 via cluster and R6's ground via off the arm corner,
    # and the cleaner fix for "metal M2 hardware bridges VBAT to GND" is to
    # not use metal hardware: the BOM specifies NYLON M2 screws and nuts,
    # which are also lighter and are standard for micro-drone camera mounts.
    # no copper/vias under the IMU body on any layer (TDK layout rule)
    # IMU body: F.Cu ONLY. Previously this spanned both layers, which
    # punched a 3.6x3.2mm hole in the B.Cu ground pour 1.6mm below the
    # part — where copper is mechanically irrelevant and actively wanted as
    # the sensor's reference and heat spreader. Restricting it to F.Cu
    # keeps the pour off the mounting layer (no copper plateau under the
    # LGA) and gives the IMU a solid ground plane again.
    # Tracks stay permitted: the AP_CS->VDDIO tie has no legal path around
    # the package (pin 13/SCL owns the only escape corridor north of pin
    # 12), so it is an accepted, documented deviation — see VERIFICATION.md.
    add_keepout(board, -1.8, 8.6, 1.8, 11.8, "imu-body",
                layers=(pcbnew.F_Cu,), no_tracks=False)
    add_silk(board)
    enforce_silk_minimums(board)
    import routes
    routes.add_routes(board, nets, placed, P, FromMM, FAB)
    # zone fill happens out-of-process: the in-process ZONE_FILLER segfaults
    # headless; `kicad-cli pcb drc --refill-zones --save-board` fills instead
    out = os.path.join(HW, "pursuit.kicad_pcb")
    pcbnew.SaveBoard(out, board)
    print("wrote", out)
    # pad position dump for the routing table + audits
    for ref in sorted(placed):
        fp = placed[ref]
        for pad in fp.Pads():
            p = pad.GetPosition()
            print(f"PAD {ref}.{pad.GetNumber()} {pcbnew.ToMM(p.x)-OX:.2f} "
                  f"{pcbnew.ToMM(p.y)-OY:.2f} net={pad.GetNetname()}")


if __name__ == "__main__":
    main()
