# PURSUIT-1 frame B v3: one-piece unibody (supersedes the v2 post-and-ring layout, kept as frame.py).
#
# CHANGELOG
#   2026-11-22  as ordered (docs/review/DECISIONS_2026-11-22.md, FRONTIER_2026-11-21.md section 6.1): the Matrix 1S 4IN1
#     on standoffs at 25.5 (aio_boards keeps the 5IN1 II at 26.0 as the fallback; the VTX antenna ghost only with a VTX);
#     the board air path: every cell height from pod_locate.cell_seat_z(), the cell, saddles, end stops and latch arms up
#     bay_lift (5.0), so the flight board sits in a channel open front and rear under the cell (airflow.py writes the
#     thermal model's numbers); cell end stops from the can (cell_len_caps 65.8, AF-08); feet 8.0 with a 7 mm sole for a
#     foam pad (AF-01, the drop study's soft feet) and a floor check for every part under the plate at the
#     landing_v_check_mps touchdown plus landing_clear_margin, rigid feet and with the pads, the foam tape under the flow
#     sensor and the XIAO in their ghosts; a rear tongue on the core plate (params rear_tongue) with the MaixCAM tray's two
#     holes; two 2.3 mm holes through the camera cheeks for the front range bracket (params cheek_tof_hole); the camera
#     sweep runs the GC4653 and its adapter (onboard_parts.py) against the frame, the front range bracket and module;
#     the XT30 ghost carries the inline cell fuse; ghosts of the strap catch and the 470 uF capacitor. Later the same day:
#     the core plate grows a +y tab (params core_tab_py: x +-11 out to y 26.5) under the +y saddle and latch arms that
#     cell_y moves onto the plate's edge; the foot pads are six layers of foam (DECISIONS section 2.3) and a new rule
#     fails the build if they bottom out below the range-loss touchdown (landing_v_rangeloss_mps); pin_len 0.8 and the
#     latch nubs' underside at 18.4 sit on the 0.2 mm layer grid. FRAME_GUARD=ring FRAME_OUT=out_ring builds the
#     ring-guard frame for PLATE_2_frame_ring (MA-09).
#   v3.4 2026-11-21  review closure (CHANGES_v34.md): lip duct gap 0.85 (throat 52.5) and the worst-case tip stack carries
#     the frame's own deflection under full thrust (tol_thrust_deflection 0.053 per motor, FE case 1_thrust) as a named term;
#     an outward V boss (seam_boss_w 3.4, seam_boss_h 0.25) on the outer wall over each throat relief keeps the wall 0.84;
#     spoke and keel roots: plan-view r 1.0 fillets where each meets the 16 mm pod (bed face to the pod top) and the spoke
#     foot 1.2 over the first 3 mm from the pod (1 mm taper to the 0.8 foot); saddles cut at rc + saddle_pad_t (1 mm foam
#     pad under the cell, axis unchanged at z 19.4); two cell end stops at y +-(cell_len_caps / 2 + 0.5): 1.2 mm U walls
#     from the bed over the cell's bottom quadrant (edge at rc - end_stop_lip, 45 deg flanks into the guard walls), each
#     with a lead slot at the bed for the cell leads (pod_locate.lead_paths); far-end lead, positive lead and XT30 ghosts
#     checked against the frame.
#   v3.3e 2026-11-19  throat seam relief: a 2.4 x 0.25 mm vertical V groove at +y in each lip-duct throat (z_p - 3.7 to
#     z_p + 1); plates.py sets seam_position "back" on the frame, so every throat seam lands in it (checked in the g-code).
#     Worst-case tip clearance now carries a seam term (tol_seam_r 0.1, 0 when the seam sits in the relief) and uses the
#     throat measured on the built solid. Checks that could not fail rewritten: motor base share on the pod, leads clear
#     of the notch walls, built throat against the nominal gap. JST-SH cradle 4.9 between rails (plug sh_plug_w, MEASURE).
#     Vision tray holes 2.0 (M1.4 clearance as printed). Spoke section, saddle y and cell lengths from params.json.
#   v3.3d 2026-11-19  "vision_ready" (default true): two 1.6 mm (v3.3e: 2.0) through holes at vision_tray_hole_xy (rear, -y of the strap slot) for the
#     v2 tail-fin tray (vision_tray.py: Luckfox Pico Mini B + SC3336 C04-swap adapter). M1.4 x 5 self-tappers from below into the
#     tray. Nothing else changes; every v2 part, route and check lives in vision_tray.py. vision_ready false = the v3.3c frame exactly.
#   v3.3c 2026-11-18  canopy receivers behind params "canopy": four latch arms with snap nubs at the saddle ends
#     (y +-19, x +-6.0 to 9.5, cut 0.3 clear of the cell) and a JST-SH in-line connector cradle at (+x, -y). canopy.py
#     builds the canopy that clips onto them.
#   v3.3 2026-11-18  guard from the aero study (docs/deploy/AERO_STUDY_2026-11-18.md section 6), selectable:
#     guard_type "lipduct" (default): the exact section of coupons_aero.py C_lipduct (sim/duct_cfd/guard_profiles.py
#       section("lip")): gap 0.80 (throat 52.40), straight 0.84 wall, inner quarter-round lip r 2.5 from 1.0 above the
#       prop to the top 3.5 above it, nose r 0.5, 45 deg chamfer under the lip, OD 59.0, 1.0 mm flange at the bed
#       (restored: the 2D rounding had erased it since v3.0), 18 diamonds (half 2.6) only between z 2.4 and 7.6
#     guard_type "ring": the v3.2 ring, unchanged (ring_at)
#     motor located by two printed pins in the base's own M2 threads (pod_locate.py; the base is a cross, not a disc,
#       so a round seat recess would not touch it); M1.4 holes stay clearance. Check: worst-case tip clearance >= 0.3
#     checks: battery / camera / prop against the guard actually built, pins, worst-case tip clearance
#   v3.2 2026-11-18  mechanical fixes (aero geometry untouched: ring_at, tip_gap, wall, wb, ring heights, diamonds):
#     1 web polygon sorted by angle (the 45/225 deg webs were bowties); plate layer mirrored from one quadrant (the 2D
#       offsets were 4 % asymmetric); check: quadrant plan areas within 1 %
#     2 camera cradle for the real C04 (14.3 x 14 x 19, M2 side threads, M2x3 clamp the tilt): 14.7 slot, 2.3 pivot holes,
#       pivot at x 29.0 z 16.5 so the camera clears core, strap, board and cell at 0 to 20 deg and the screw axis passes
#       over the ring rim (straight driver); cheeks are tapered towers; thread position = cam_thread_from_back (MEASURE)
#     3 aio_pitch 26.0 (5IN1 II), pilot 1.2 for M1.4 self-tappers
#     4 core_x 47, strap_x 21.0: strap inner face to board edge >= 2 mm by tangent computation (checked)
#     5 ribs 2.2 tall (0.8 below the standoff tops); board ghost touches only the standoffs (checked)
#     6 wire notch: separate cut wire_notch(), 2.6 wide, open from the bed to z 3.6, at 0.30 rad so the leads clear the keel
#     7 foot pin 1.6 into a 2.2 hole (0.3 mm radial for CA); foot radius from params foot_r
#     8 motor bore kept 3.5 (clip/boss size unknown), web 0.65 reported; set 3.0 once the clip is measured
#     9 cell saddles wrap 3.2 mm up the cell (was 1.5): stops roll and x walk, not y slide (strap friction / strip)
#    11 checks with real gaps: bell to frame, leads through the notch, board to ribs, strap to board, camera sweep
#   v3.1 2026-11-18  full-round wall top, ribs, deep core spoke, saddles
#
#   freecadcmd frame.py            parameters from params.json (guard_type picks the guard)
#   FRAME_GUARD=ring FRAME_OUT=<dir> freecadcmd frame.py     the v3.2 ring variant into another folder
#
# Design intent (2026-11-18): one smooth printed part, nothing bolted or glued on, aerodynamic where the air is.
#   - Plan view is a single continuous outline: a rounded core, four guard rings joined to it by filleted webs.
#     Concave corners take a 2.5 mm radius, convex ones 1.5 mm (2D offsets, so the solid stays one clean body).
#   - Each ring is the CFD section (d_l2_L10, scaled: lip r 1.0, 0.84 wall, bead 1 mm above the rotor plane) carried
#     straight down to the bed as a skirt. The skirt below the rotor is a band of 45 deg diamond openings: about half
#     open, so the duct behaves like the short ring the CFD ranked best, and every opening is self-supporting.
#   - The motor hangs on three spokes inside the ring, each a vertical teardrop (round edge up into the downwash,
#     tapered below): the spokes are the only structure in the rotor wake.
#   - Prints flat, lip up, no supports. Feet pin into four pads on the ring flanges (outermost points: widest stance).
import json, math, os, sys
import FreeCAD as App, Part, MeshPart
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "sim", "duct_cfd"))
import guard_profiles as gp                 # noqa: E402  the aero study's sections (read only)
import pod_locate as pl                     # noqa: E402  motor locating pins, shared with coupons_aero.py
import onboard_parts as ob                  # noqa: E402  camera, adapter, range bracket, MaixCAM tray (shared, no files)
P = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
Z_SEAT = pl.cell_seat_z(P)                 # cell underside (bay_lift included)
CELL_Y = pl.cell_y(P)                          # cell offset along its axis (+y): cell, saddles, latch arms, end stops
OUT = os.environ.get("FRAME_OUT", os.path.join(HERE, "out")); os.makedirs(OUT, exist_ok=True)   # v3.3: env overrides
if os.environ.get("FRAME_GUARD"):
    P["guard_type"] = os.environ["FRAME_GUARD"]                     # e.g. FRAME_GUARD=ring FRAME_OUT=/tmp/x freecadcmd frame.py

T = P["plate_t"]
GUARD = P.get("guard_type", "lipduct")
GAP = P["lipduct_tip_gap"] if GUARD == "lipduct" else P["tip_gap"]
Ri = P["prop_d"] / 2 + GAP; w = P["wall"]; rl = P["lip_r"]
z_p = T + P["motor_seat_h"] + P["prop_above_seat"]
GP = dict(gp.P_DEFAULT, prop_d=P["prop_d"], plate_t=T, motor_seat_h=P["motor_seat_h"], prop_above_seat=P["prop_above_seat"], wall=P["wall"])
if GUARD == "lipduct":
    SEC = gp.section("lip", GAP, P=GP, rl=P["lipduct_rl"], throat_above=P["lipduct_throat_above"])
    z_top = max(z for r, z in SEC)
    R_GUARD = max(r for r, z in SEC)        # outermost radius (the lip nose)
else:
    z_top = z_p + P["rotor_below_bead"] + 3 * rl
    R_GUARD = Ri + w
r_m = P["wb"] / 2
CX, CY = P["core_x"] / 2, P["core_y"] / 2
FL = 1.0                                   # ring flange width outside the wall, at the bed (a brim does the rest)
R_out = Ri + w + FL                        # ring footprint outer radius
MOTORS = [(r_m * math.cos(math.radians(a)), r_m * math.sin(math.radians(a)), math.radians(a)) for a in (45, 135, 225, 315)]
SPOKE_ANG = (math.pi, math.pi / 3, -math.pi / 3)          # relative to outward: one continues the core diagonal
FIN_H, FIN_TOP_R, FIN_FOOT = P["fin_h"], P["fin_w"] / 2, P["fin_foot"]   # spoke section: height, round top, foot
DIA_N, DIA_HALF = 18, 3.4                   # diamond band: 18 per ring (20 deg pitch, struts about 1.9 mm across)
R_CONCAVE, R_CONVEX = 2.5, 1.5
FOOT_R = P["foot_r"]                        # the ring-to-core junction on each diagonal (hypot(21.2, 21.2))
CW = P["cam_w"]                             # cradle slot between the cheeks (camera 14.3 + 0.4)
XP, ZP = P["cam_pivot_x"], P["cam_pivot_z"] # camera pivot = the C04 side-thread axis
RB = 4.0                                    # cheek boss radius round the pivot
RIBS = []


def polar(x0, y0, ang, r):
    return x0 + r * math.cos(ang), y0 + r * math.sin(ang)


def disc(x, y, r):
    return Part.Face(Part.Wire(Part.makeCircle(r, V(x, y, 0))))


def poly(pts):
    return Part.Face(Part.makePolygon([V(x, y, 0) for x, y in pts] + [V(*pts[0], 0)]))


def rounded(face):
    """Fillet a plan outline: close concave corners, then round convex ones (offset in, offset out)."""
    f = face.makeOffset2D(R_CONCAVE, join=0).makeOffset2D(-R_CONCAVE, join=0)
    f = f.makeOffset2D(-R_CONVEX, join=0).makeOffset2D(R_CONVEX, join=0)
    return f


# ---------------------------------------------------------------- plan outline of the plate layer
def plate_outline():
    core = poly([(-CX, -CY), (CX, -CY), (CX, CY), (-CX, CY)])
    shapes = [core]
    for (mx, my, a) in MOTORS:
        ring_annulus = disc(mx, my, R_out).cut(disc(mx, my, Ri))
        # web from the core corner to the ring: tangent-ish quadrilateral on both sides of the diagonal
        cx, cy = math.copysign(CX, mx), math.copysign(CY, my)
        p1 = (cx, cy - math.copysign(14.0, my)); p2 = (cx - math.copysign(12.0, mx), cy)
        q1 = polar(mx, my, a + math.pi + 0.75, Ri + w); q2 = polar(mx, my, a + math.pi - 0.75, Ri + w)
        pts = [p1, q1, q2, p2]                    # v3.2: order by angle about the centroid (the old test was always true)
        gx, gy = sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4
        web = poly(sorted(pts, key=lambda p: math.atan2(p[1] - gy, p[0] - gx)))
        try:
            web = web.cut(disc(mx, my, Ri))
        except Exception:
            pass
        # v3.3 lipduct: no annulus here (the 2D offsets fail on it, and rounding erased it anyway); the guard solid carries
        # its own wall and flange. The ring keeps the v3.2 outline exactly.
        shapes += ([ring_annulus] if GUARD == "ring" else []) + [web, disc(mx, my, P["pod_d"] / 2)]
    solids = [f.extrude(V(0, 0, 1.0)) for f in shapes]
    merged = solids[0].fuse(solids[1:]).removeSplitter()
    bottom = [f for f in merged.Faces if abs(f.Surface.Axis.z) > 0.99 and abs(f.CenterOfMass.z) < 1e-6] if hasattr(merged.Faces[0], "Surface") else []
    bottom = [f for f in merged.Faces if abs(f.BoundBox.ZMax) < 1e-6 and abs(f.BoundBox.ZMin) < 1e-6]
    return bottom                          # main body + the four pods (joined to it only by the 3D spokes)


def outline_faces():
    regs = sorted(plate_outline(), key=lambda f: -f.Area)
    return [rounded(regs[0])] + regs[1:]      # pods are plain discs: nothing to round (offsetting a circle face misbehaves)


def mirrored4(solid):
    """v3.2: the 2D offsets in rounded() come out about 4 % different in the +x and -x quadrants (OCC numerics at the
    thin ring band beside each web). Keep the -x,+y quadrant and mirror it, so the plate layer is exactly symmetric."""
    q = solid.common(Part.makeBox(300, 300, 50, V(-300, 0, -10)))
    upper = q.fuse(q.mirror(V(0, 0, 0), V(1, 0, 0)))
    return upper.fuse(upper.mirror(V(0, 0, 0), V(0, 1, 0))).removeSplitter()


# ---------------------------------------------------------------- ring (wall, lip, diamond skirt)
def ring_at(mx, my, a):
    # v3.1: a full-round wall top (radius w/2) replaces the lip torus and fairing. At a 1.25 mm tip gap the lip gives no
    # thrust (CFD, LOG s8) and cost 0.8 g per frame, which now pays for the ribs and the deep core spoke.
    wall = Part.makeCylinder(Ri + w, z_top - w / 2, V(mx, my, 0)).cut(Part.makeCylinder(Ri, z_top + 1, V(mx, my, -0.5)))
    top = Part.makeTorus(Ri + w / 2, w / 2, V(mx, my, z_top - w / 2))
    ring = wall.fuse(top)
    # diamond band below the rotor: 45 deg sides, so each opening prints without support
    z_lo, z_hi = T + 0.8, z_p - P["guard_below_prop"] + 1.5
    zc = (z_lo + z_hi) / 2; hd = min(DIA_HALF, (z_hi - z_lo) / 2)
    n = DIA_N                               # a multiple of 3, phased so every spoke lands on a solid strut
    cuts = []
    for k in range(n):
        th = a + math.pi / n + 2 * math.pi * k / n
        d = Part.Face(Part.makePolygon([V(0, -hd, zc), V(0, 0, zc + hd), V(0, hd, zc), V(0, 0, zc - hd), V(0, -hd, zc)]))
        pr = d.extrude(V(w + 2.0, 0, 0)); pr.translate(V(Ri - 1.0, 0, 0))
        pr.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(th)); pr.translate(V(mx, my, 0))
        cuts.append(pr)
    return ring.cut(Part.makeCompound(cuts))   # v3.2: the wire notch is wire_notch(), cut from the finished body


def wire_notch(mx, my, a):
    """v3.2: slot through the ring wall and flange beside the core spoke, open at the bed, so the three motor leads drop
    in from below (the connector housing goes round, it does not thread through). Re-apply after any aero change."""
    ang = a + math.pi + P["notch_ang"]
    r0, r1 = Ri - 0.5, Ri + w + FL + 0.2
    n = Part.makeBox(r1 - r0, P["notch_w"], P["notch_h"] + 0.1, V(r0, -P["notch_w"] / 2, -0.1))
    n.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang)); n.translate(V(mx, my, 0))
    return n


def hull2d(pts):
    pts = sorted(set(pts))
    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, up = half(pts), half(pts[::-1])
    return lo[:-1] + up[:-1]


def cheek(y0):
    """Tapered cheek in the x-z plane, from the bed to a round boss of radius RB around the pivot, ct thick from y0."""
    xs = [(P["cam_cheek_x0"], 0.0), (XP + RB, 0.0)]
    xs += [(XP + RB * math.cos(2 * math.pi * k / 48), ZP + RB * math.sin(2 * math.pi * k / 48)) for k in range(48)]
    h = [(round(x, 4), round(z, 4)) for x, z in hull2d(xs)]
    f = Part.Face(Part.makePolygon([V(x, y0, z) for x, z in h] + [V(h[0][0], y0, h[0][1])]))
    return f.extrude(V(0, P["cam_cheek_t"], 0))


def lipduct_at(mx, my, a):
    """v3.3: the aero study's lip duct, revolved from the same section as coupons_aero.py C_lipduct (flange included),
    with 18 diamonds only between lipduct_dia_lo and 4 mm below the prop, phased as ring_at (spokes on struts)."""
    g = Part.Face(Part.makePolygon([V(r, 0, z) for r, z in SEC] + [V(SEC[0][0], 0, SEC[0][1])])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    g = g.cut(Part.makeCompound(diamond_cuts(a)))
    # seam relief: a closed throat loop always carries a wall seam; with seam_position "back" (plates.py) the slicer puts
    # it at each loop's +y point, so a shallow vertical V groove there (apex at +y) holds the seam bump outside the throat
    zr0, zr1 = z_p - P["lipduct_dia_below_prop"] + 0.3, z_p + P["lipduct_throat_above"]     # 0.3 over the diamonds
    g = g.cut(pl.seam_relief(Ri, zr0, zr1, P))
    g = g.fuse(pl.seam_boss(Ri + w, zr0, zr1, P))           # v3.4: the wall over the relief stays 0.84
    g.translate(V(mx, my, 0))
    return g


def diamond_cuts(a, mx=0.0, my=0.0):
    """The lip duct's 18 diamond prisms (lipduct_dia_lo to 4 mm below the prop), about a motor at (mx, my)."""
    z_lo, z_hi = P["lipduct_dia_lo"], z_p - P["lipduct_dia_below_prop"]
    zc = (z_lo + z_hi) / 2; hd = min(P["lipduct_dia_half"], (z_hi - z_lo) / 2)
    cuts = []
    for k in range(DIA_N):
        th = a + math.pi / DIA_N + 2 * math.pi * k / DIA_N
        d = Part.Face(Part.makePolygon([V(0, -hd, zc), V(0, 0, zc + hd), V(0, hd, zc), V(0, 0, zc - hd), V(0, -hd, zc)]))
        pr = d.extrude(V(w + 2.0, 0, 0)); pr.translate(V(Ri - 1.0, 0, 0))
        pr.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(th)); pr.translate(V(mx, my, 0)); cuts.append(pr)
    return cuts


def guard_at(mx, my, a):
    return lipduct_at(mx, my, a) if GUARD == "lipduct" else ring_at(mx, my, a)


# ---------------------------------------------------------------- spokes: vertical teardrops
FOOT_ROOT, ROOT_LEN, RF = P["fin_foot_root"], P["fin_foot_root_len"], P["spoke_root_fillet_r"]   # v3.4 spoke roots


def spoke_wire(x, foot):
    pts = []
    for k in range(9):                     # round top: half circle of radius FIN_TOP_R
        t = math.pi * k / 8
        pts.append((FIN_TOP_R * math.cos(t), FIN_H - FIN_TOP_R + FIN_TOP_R * math.sin(t)))
    pts += [(-foot / 2, 0.0), (foot / 2, 0.0)]
    return Part.makePolygon([V(x, y, z) for y, z in pts] + [V(x, pts[0][0], pts[0][1])])


def spoke(mx, my, ang, r0, r1):
    """Teardrop section (lateral, z) carried along the spoke; v3.4: foot FOOT_ROOT (1.2, straight sides) from the pod out
    to ROOT_LEN past its rim, then a 1 mm taper to FIN_FOOT (0.8)."""
    ra = P["pod_d"] / 2 + ROOT_LEN
    s = Part.makeLoft([spoke_wire(r0, FOOT_ROOT), spoke_wire(ra, FOOT_ROOT), spoke_wire(ra + 1.0, FIN_FOOT), spoke_wire(r1, FIN_FOOT)], True, True)
    s.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang)); s.translate(V(mx, my, 0))
    return s


def root_fillets(mx, my, ang):
    """v3.4: plan-view fillets of radius RF in the two concave corners where a spoke (or the keel, same 1.2 width)
    meets the pod rim, from the bed face to the pod top."""
    Rp, h = P["pod_d"] / 2, FOOT_ROOT / 2
    cx = math.sqrt((Rp + RF) ** 2 - (h + RF) ** 2)
    out = []
    for sg in (-1, 1):
        cy = sg * (h + RF)
        K = (math.sqrt(Rp * Rp - h * h), sg * h); T1 = (cx * Rp / (Rp + RF), cy * Rp / (Rp + RF)); T2 = (cx, sg * h)
        q = Part.Face(Part.makePolygon([V(x, y, 0) for x, y in (K, T1, (cx, cy), T2, K)])).extrude(V(0, 0, T))
        q = q.cut(Part.makeCylinder(RF, T + 2, V(cx, cy, -1)))
        q.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang)); q.translate(V(mx, my, 0)); out.append(q)
    return out


def end_stop(sy):
    """v3.4: cell end stop at y = sy * (cell_len_caps / 2 + end_stop_gap), end_stop_t thick: a wall from the bed below the
    two 45 deg rays that bound the cell's bottom quadrant, less the disc of radius rc - end_stop_lip about the cell axis
    (so it bears on the end face only from that radius out, below the tabs and solder joints), out to end_stop_x where it
    runs into the two guard walls (never into a throat or a diamond), with the lead slot at the bed."""
    y_in, y_out = pl.end_stop_y(P)
    zc = Z_SEAT + P["batt_w"] / 2
    X, ct = P["end_stop_x"], 1.0 / math.tan(math.radians(P["end_stop_half_deg"]))
    f = Part.Face(Part.makePolygon([V(-X, 0, 0), V(X, 0, 0), V(X, 0, zc - X * ct), V(0, 0, zc), V(-X, 0, zc - X * ct), V(-X, 0, 0)]))
    st = f.extrude(V(0, y_out - y_in, 0)); st.translate(V(0, y_in, 0))
    st = st.cut(Part.makeCylinder(P["batt_w"] / 2 - P["end_stop_lip"], 10, V(0, y_in - 1, zc), V(0, 1, 0)))
    sw, sh = P["lead_slot_w"], P["lead_slot_h"]
    st = st.cut(Part.makeBox(sw, y_out - y_in + 2, sh + 1, V(-sw / 2, y_in - 1, -1)))
    if sy < 0:
        st = st.mirror(V(0, 0, 0), V(0, 1, 0))
    st.translate(V(0, CELL_Y, 0))                      # in place: cell_y moves the stop with the cell
    for (mx, my, a) in MOTORS:                     # then trimmed by the throats and diamonds of its own two guards
        if my * sy > 0:
            st = st.cut(Part.makeCylinder(Ri, 30, V(mx, my, -5))).cut(Part.makeCompound(diamond_cuts(a, mx, my)))
    return st


def canopy_receivers(zc, rc):
    """v3.3c: what canopy.py clips into. Four arms at the saddle ends, each with a nub (flat underside, 45 deg ramp on
    top) that snaps into a window in the canopy flank; plus a cradle for the LED lead's JST-SH in-line pair."""
    out = []
    cyl = Part.makeCylinder(rc + P["canopy_clear"], 120, V(0, -60 + CELL_Y, zc), V(0, 1, 0))
    x0, x1, hw = P["latch_arm_x0"], P["latch_arm_x1"], P["latch_arm_w"] / 2
    z0, z1, pr, fl = P["latch_nub_z0"], P["latch_nub_z1"], P["latch_nub_proud"], P["latch_nub_flat"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            yc = sy * P["latch_y"] + CELL_Y
            arm = Part.makeBox(x1 - x0, 2 * hw, P["latch_arm_top"] - T, V(x0 if sx > 0 else -x1, yc - hw, T)).cut(cyl)
            prof = [(x1, z0), (x1 + pr, z0), (x1 + pr, z0 + fl), (x1, z1)]
            nub = Part.Face(Part.makePolygon([V(sx * x, yc - hw, z) for x, z in prof] + [V(sx * prof[0][0], yc - hw, prof[0][1])])).extrude(V(0, 2 * hw, 0))
            out += [arm, nub]
    # JST-SH in-line pair cradle: two rails with 0.3 mm lips, the plug pair presses in from above
    xa, xb, ya, yb, hh = P["sh_cradle_x0"], P["sh_cradle_x1"], P["sh_cradle_y0"], P["sh_cradle_y1"], P["sh_cradle_h"]
    for xr, lip in ((xa - 0.8, 0.3), (xb, -0.3)):
        out.append(Part.makeBox(0.8, yb - ya, hh, V(xr, ya, T)))
        lx = xr + 0.8 if lip > 0 else xb - 0.3
        out.append(Part.makeBox(0.3, yb - ya, 0.5, V(lx, ya, T + hh - 0.5)))
    return out


def rear_tongue():
    """The MaixCAM tray's mount: a bed-level tongue behind the core plate (params rear_tongue), its free corners rounded
    R_CONVEX, R_CONCAVE fillets where it meets the core's rear edge. Added after mirrored4() so it stays at -x only."""
    tg = P["rear_tongue"]; x0, x1, hw = tg["x0"], tg["x1"], tg["w"] / 2
    f = poly([(x1, -hw), (x0 + 1.0, -hw), (x0 + 1.0, hw), (x1, hw)])
    f = f.makeOffset2D(-R_CONVEX, join=0).makeOffset2D(R_CONVEX, join=0)
    s = f.extrude(V(0, 0, T))
    s = s.fuse(Part.makeBox(abs(x0 - x1) * 0.5, 2 * hw, T, V(x0 - abs(x0 - x1) * 0.5, -hw, 0)))   # square at the root
    for sy in (-1, 1):                                       # concave fillets at the root corners
        fil = Part.makeBox(R_CONCAVE, R_CONCAVE, T, V(x0 - R_CONCAVE, hw if sy > 0 else -hw - R_CONCAVE, 0))
        fil = fil.cut(Part.makeCylinder(R_CONCAVE, T + 2, V(x0 - R_CONCAVE, sy * (hw + R_CONCAVE), -1)))
        s = s.fuse(fil)
    return s.removeSplitter()


def plus_y_tab():
    """2026-11-22: the core plate grown on +y (params core_tab_py) under the +y saddle and latch arms, which cell_y puts
    on the plate's +y edge; convex corners R_CONVEX, R_CONCAVE fillets at the root. Added after mirrored4() (+y only)."""
    tb = P["core_tab_py"]; hw, y0 = tb["hw"], CY
    y1 = y0 + tb["out"]
    f = poly([(-hw, y1), (-hw, y0 - 1.0), (hw, y0 - 1.0), (hw, y1)])
    f = f.makeOffset2D(-R_CONVEX, join=0).makeOffset2D(R_CONVEX, join=0)
    s = f.extrude(V(0, 0, T))
    s = s.fuse(Part.makeBox(2 * hw, tb["out"] * 0.5, T, V(-hw, y0, 0)))              # square at the root
    for sx in (-1, 1):                                                               # concave fillets at the root corners
        fil = Part.makeBox(R_CONCAVE, R_CONCAVE, T, V(hw if sx > 0 else -hw - R_CONCAVE, y0, 0))
        fil = fil.cut(Part.makeCylinder(R_CONCAVE, T + 2, V(sx * (hw + R_CONCAVE), y0 + R_CONCAVE, -1)))
        s = s.fuse(fil)
    return s.removeSplitter()


def build():
    regions = [f.extrude(V(0, 0, T)) for f in outline_faces()]
    regions[0] = mirrored4(regions[0])
    plate = regions[0].fuse(regions[1:]) if len(regions) > 1 else regions[0]
    if P.get("vision_option") == "maixcam":
        plate = plate.fuse(rear_tongue()).removeSplitter()
    if P.get("core_tab_py"):
        plate = plate.fuse(plus_y_tab()).removeSplitter()
    parts = []
    for (mx, my, a) in MOTORS:
        parts.append(guard_at(mx, my, a))
        parts += pl.locator_pins(mx, my, a, T, P)            # v3.3: the base's M2 threads drop onto these
        spokes = [spoke(mx, my, a + sa, P["pod_d"] / 2 - 0.8, Ri + 0.3) for sa in SPOKE_ANG]
        for sa in SPOKE_ANG:                                 # v3.4: root fillets (the a + pi spoke shares its root with the keel)
            parts += root_fillets(mx, my, a + sa)
        # deep core spoke: 4 mm tall over the motor base, ramping to 7 mm from r 8 to r 11, so the motor's
        # thrust path to the core no longer bends the ring. Bell clearance: r 8 is outside the 13.5 mm bell.
        keel = Part.Face(Part.makePolygon([V(8.0, 0, 0), V(8.0, 0, FIN_H), V(11.0, 0, 7.0), V(Ri + 0.3, 0, 7.0), V(Ri + 0.3, 0, 0), V(8.0, 0, 0)]))
        keel = keel.extrude(V(0, 1.2, 0)); keel.translate(V(0, -0.6, 0))
        keel.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a + math.pi)); keel.translate(V(mx, my, 0))
        seat = Part.makeCylinder(7.3, 20, V(mx, my, T))     # spokes clear the motor base above the seat
        parts += [s.cut(seat) for s in spokes] + [keel.cut(seat)]
        # diagonal rib from the standoff to the ring wall; v3.2: rib_h 2.2, 0.8 below the standoff top so the board clears it
        sdist = math.hypot(P["aio_pitch"] / 2, P["aio_pitch"] / 2)
        rib_len = (r_m - Ri + w) - sdist
        rib = Part.makeBox(rib_len, P["rib_w"], P["rib_h"], V(sdist, -P["rib_w"] / 2, T))
        rib.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a)); parts.append(rib); RIBS.append(rib)
    # cell saddles: the 47 g cell rests on the frame, aio_stack_h + bay_lift over the soft-mounted board (the air path)
    z_seat = Z_SEAT
    rc = P["batt_w"] / 2
    for sy in (-1, 1):
        sad = Part.makeBox(14.0, 1.2, z_seat + P["saddle_wrap"] - T, V(-7.0, sy * P["latch_y"] + CELL_Y - 0.6, T))   # wraps 3.2 up the cell; the latch arms stand at the saddle ends, one y for both
        sad = sad.cut(Part.makeCylinder(rc + P["saddle_pad_t"], 120, V(0, -60, z_seat + rc), V(0, 1, 0)))   # v3.4: foam pad seat
        parts.append(sad)
        parts.append(end_stop(sy))                           # v3.4
    if P.get("canopy"):
        parts += canopy_receivers(z_seat + rc, rc)
    h = P["aio_pitch"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(Part.makeCylinder(P["standoff_d"] / 2, P["standoff_h"], V(sx * h, sy * h, T)))
    # v3.2 camera cradle at the front (+x): two tapered cheeks, the C04 between them on its two side M2 threads
    for sgn in (-1, 1):
        y0 = sgn * (CW / 2 + P["cam_cheek_t"] / 2) - P["cam_cheek_t"] / 2
        parts.append(cheek(y0))
    body = plate.fuse(parts)
    holes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(Part.makeCylinder(P["pilot_d"] / 2, T + P["standoff_h"] + 1, V(sx * h, sy * h, 0.6)))   # blind 0.6 from the bed
    holes.append(Part.makeCylinder(P["lighten_d"] / 2, T + 2, V(0, 0, -1)))
    for sx in (-1, 1):
        holes.append(Part.makeBox(P["strap_slot"], P["strap_len"], T + 2, V(sx * P["strap_x"] - P["strap_slot"] / 2, -P["strap_len"] / 2, -1)))
        for sy in (-1, 1):
            wy = sy * (P["strap_len"] / 2 + 0.6 + P["window"] / 2 + 6.0)
            if abs(wy) + P["window"] / 2 < CY - 1.5:
                holes.append(Part.makeCylinder(P["window"] / 2, T + 2, V(sx * 9.0, wy, -1)))
    for (mx, my, a) in MOTORS:
        holes.append(Part.makeCylinder(P["motor_bore_d"] / 2, T + 2, V(mx, my, -1)))
        for k in range(int(P["motor_holes"])):
            q = a + math.pi / 4 + 2 * math.pi * k / P["motor_holes"]
            hx, hy = polar(mx, my, q, P["motor_pcd"] / 2)
            holes.append(Part.makeCylinder(P["motor_hole_d"] / 2, T + 2, V(hx, hy, -1)))
        fx, fy = polar(0, 0, a, FOOT_R)          # under the ring-to-core junction, blind
        holes.append(Part.makeCylinder(P["pin_hole_d"] / 2, P["pin_hole_depth"] + 0.01, V(fx, fy, -0.01)))
        holes.append(wire_notch(mx, my, a))
    holes.append(Part.makeCylinder(P["cam_pivot_d"] / 2, CW + 4 * P["cam_cheek_t"], V(XP, -(CW / 2 + 2 * P["cam_cheek_t"]), ZP), V(0, 1, 0)))
    if P.get("cheek_tof_hole"):                  # front range bracket: one M2 x 4 through each cheek into its arm
        hx, hz = P["cheek_tof_hole"]
        holes.append(Part.makeCylinder(P["cam_pivot_d"] / 2, CW + 4 * P["cam_cheek_t"], V(hx, -(CW / 2 + 2 * P["cam_cheek_t"]), hz), V(0, 1, 0)))
    if P.get("vision_ready"):                    # v3.3d: v2 tail-fin tray screws (vision_tray.py), the only v1 change
        for hx, hy in P["vision_tray_hole_xy"]:
            holes.append(Part.makeCylinder(P["vision_tray_hole_d"] / 2, T + 2, V(hx, hy, -1)))
    out = body.cut(holes).removeSplitter()
    if not out.isValid():
        out.fix(1e-4, 1e-4, 1e-4)
    return out


def foot():
    """Cone from foot_d / 2 + 0.6 down to foot_d / 2 at the frame, on a foot_sole_t sole of foot_sole_d that carries the
    foam pad (foot_pad, owned foam tape), and the glued pin on top."""
    h, st = P["foot_h"], P.get("foot_sole_t", 0.0)
    f = Part.makeCone(P["foot_d"] / 2 + 0.6, P["foot_d"] / 2, h - st, V(0, 0, -h + st))
    if st > 0:
        f = f.fuse(Part.makeCylinder(P["foot_sole_d"] / 2, st, V(0, 0, -h)))
    return f.fuse(Part.makeCylinder(P["pin_d"] / 2, P["pin_len"], V(0, 0, 0))).removeSplitter()


def foot_pad():
    """The foam sole as fitted (a ghost: not printed), under the foot."""
    fp = P.get("foot_pad", {})
    t = fp.get("layers", 0) * fp.get("layer_t", 0.0)
    if not fp.get("fitted") or t <= 0:
        return None, 0.0
    return Part.makeCylinder(fp["d"] / 2, t, V(0, 0, -P["foot_h"] - t)), t


B = build()
feet = []
for (mx, my, a) in MOTORS:
    fx, fy = polar(0, 0, a, FOOT_R)
    f = foot(); f.translate(V(fx, fy, 0)); feet.append(f)
doc = App.newDocument("frame_b3")
doc.addObject("Part::Feature", "Frame").Shape = B
for i, f in enumerate(feet):
    doc.addObject("Part::Feature", f"Foot{i+1}").Shape = f
doc.recompute(); doc.saveAs(os.path.join(OUT, "frame_b3.FCStd"))
Part.makeCompound([B] + feet).exportStep(os.path.join(OUT, "frame_b3_assembly.step"))
B.exportStep(os.path.join(OUT, "frame_only.step"))             # FE input


def stl(shape, name):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1)
    m.write(os.path.join(OUT, name))
    return {"solid": m.isSolid(), "non_manifold": m.hasNonManifolds(), "facets": m.CountFacets}


gate = {"frame.stl": stl(B, "frame.stl")}
fp = foot(); fp.translate(V(0, 0, -fp.BoundBox.ZMin))      # wide floor face on the bed, pin up
gate["foot.stl"] = stl(fp, "foot.stl")

rho = P["rho"] * 1e-3
TOL = 0.05                                   # mm3: overlap that counts as zero (boolean noise)
disks = [Part.makeCylinder(P["prop_d"] / 2, 3.0, V(mx, my, z_p - 1.5)) for mx, my, a in MOTORS]
z_b = T + P["standoff_h"]                     # board underside (on the standoff tops)
ao = P["aio_outline"]
pcb = Part.makeBox(ao, ao, 1.0, V(-ao / 2, -ao / 2, z_b))
comps = Part.makeBox(ao - 2, ao - 2, 2.5, V(-ao / 2 + 1, -ao / 2 + 1, z_b + 1.0))      # parts on top, 1 mm in from the edge
aio = pcb.fuse(comps)
z_seat = Z_SEAT
rc = P["batt_w"] / 2
batt = Part.makeCylinder(rc, P["cell_l"], V(0, -P["cell_l"] / 2 + CELL_Y, z_seat + rc), V(0, 1, 0))          # the 18650 itself, on the saddles


# strap ghost: inner face wraps the slot's inner top edge and runs tangent to the cell (both sides), strap_t thick,
# strap_w wide (pod_locate.strap_side, shared with canopy.py and vision_tray.py)
def strap_ghost(sx):
    return pl.strap_side(P, sx)


straps = [strap_ghost(1), strap_ghost(-1)]
TAPE = P.get("tape_t", 0.0)                   # foam tape between the plate and each board under it (AF-01)
flow = Part.makeBox(P["flow_l"], P["flow_w"], P["lens_below_plate"], V(-P["flow_l"] / 2, P["strap_len"] / 2 + 0.6, -P["lens_below_plate"] - TAPE))
xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"], -3.5 - TAPE))
# camera: the GC4653 in portrait on its adapter (onboard_parts.py), turned about the slot's pivot like the C04 it replaces
cam0 = Part.makeCompound([ob.gc4653(), ob.cam_adapter()])
cam_pivot = V(XP, 0, ZP)
tof_f = Part.makeCompound([ob.tof_front_bracket(), ob.tof_front_module()])     # fixed to the cheeks, does not tilt
# strap catch, folded under the plate between the two boards (est), and the 470 uF capacitor at the board's pads
sc_l, sc_w, sc_t = P["strap_catch"]
catch = Part.makeBox(sc_l, sc_w, sc_t, V(P["strap_catch_x"] - sc_l / 2, -sc_w / 2, -P["strap_t"] - sc_t))
bc = P["bulk_cap"]
cap = pl.bulk_cap(P)
# motor ghost from the RCinpower drawing: base 13.5 x 1.5 on the seat (contact expected), bell 13.5 dia from 3.6 above the
# seat to 9.2 (rotates: must clear the frame), leads: 2.4 x 1.0 ribbon from the base edge out through the wire notch
bases, bells, leads = [], [], []
for (mx, my, a) in MOTORS:
    bs = Part.makeCylinder(6.75, 1.5, V(mx, my, T))       # envelope of the cross-shaped base, less its two M2 threads
    for x_, y_ in pl.pin_xy(mx, my, a, P):
        bs = bs.cut(Part.makeCylinder(P["m2_minor_max"] / 2, 2.0, V(x_, y_, T - 0.2)))
    bases.append(bs)
    bells.append(Part.makeCylinder(6.75, 9.2 - 3.6, V(mx, my, T + 3.6)))
    ang = a + math.pi + P["notch_ang"]
    ld = Part.makeBox(Ri + w + FL + 1.5 - 6.75, 2.4, 1.0, V(6.75, -1.2, T + 0.1)); ld.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang))
    ld.translate(V(mx, my, 0)); leads.append(ld)


def gap(a, b):
    return round(a.distToShape(b)[0], 2)


def ov(a, b):
    return round(a.common(b).Volume, 3)


def seat_frac(bs):
    """Share of the motor base footprint that has frame top surface directly under it (0.05 mm slab under z = T)."""
    foot_ = bs.common(Part.makeBox(300, 300, 0.05, V(-150, -150, T)))
    under = foot_.copy(); under.translate(V(0, 0, -0.05))
    return B.common(under).Volume / foot_.Volume


front = [i for i, (mx, my, a) in enumerate(MOTORS) if mx > 0]
ring_zone = Part.makeCompound([B.common(Part.makeCylinder(max(R_out, R_GUARD) + 0.5, 40, V(MOTORS[i][0], MOTORS[i][1], -5)).cut(
    Part.makeCylinder(Ri - 1.0, 50, V(MOTORS[i][0], MOTORS[i][1], -10)))) for i in front])
# board contact: everything of the frame near the board except the standoff columns
h = P["aio_pitch"] / 2
cols = Part.makeCompound([Part.makeCylinder(P["standoff_d"] / 2 + 0.05, 30, V(sx * h, sy * h, -1)) for sx in (-1, 1) for sy in (-1, 1)])
near_board = B.common(Part.makeBox(ao + 10, ao + 10, 12, V(-ao / 2 - 5, -ao / 2 - 5, z_b - 2.0))).cut(cols)
# quadrant plan areas of the outline (web polygon symmetry)
main_slab = mirrored4(outline_faces()[0].extrude(V(0, 0, 1)))
quad = []
for qx, qy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
    qb = Part.makeBox(200, 200, 2, V(0 if qx > 0 else -200, 0 if qy > 0 else -200, -0.5))
    quad.append(round(main_slab.common(qb).Volume, 1))     # 1 mm slab: volume = plan area
q_spread = round(100 * (max(quad) - min(quad)) / (sum(quad) / 4), 3)
mass_frame = B.Volume * rho; mass_feet = 4 * foot().Volume * rho

guards = Part.makeCompound([B.common(Part.makeCylinder(max(R_out, R_GUARD) + 0.5, 40, V(mx, my, -5)).cut(
    Part.makeCylinder(Ri - 1.0, 50, V(mx, my, -10)))) for mx, my, a in MOTORS])
batt70 = Part.makeCylinder(rc, P["cell_len_caps"], V(0, -P["cell_len_caps"] / 2 + CELL_Y, z_seat + rc), V(0, 1, 0))       # with the holder caps
mo_pins = pl.motor_offset_worst(P)
mo_screws = (P["motor_hole_d"] - 1.4) / 2 + P["tol_screw_print_r"]
# throat radius measured on the built solid (motor axis to the guard over the blade band), not taken from GAP
axis = [Part.makeLine(V(mx, my, z_p - 1.5), V(mx, my, z_p + 1.5)) for mx, my, a in MOTORS]
guard_i = [B.common(Part.makeCylinder(max(R_out, R_GUARD) + 0.5, 3.0, V(mx, my, z_p - 1.5)).cut(Part.makeCylinder(Ri - 1.0, 50, V(mx, my, -10))))
           for mx, my, a in MOTORS]                   # the guard wall over the blade band only (the keel is below it)
R_meas = min(axis[i].distToShape(guard_i[i])[0] for i in range(4))
gap_meas = R_meas - P["prop_d"] / 2
relief = GUARD == "lipduct" and P.get("frame_seam_position") == "back"
seam_on_throat = P["tol_seam_r"]
seam_used = max(0.0, P["tol_seam_r"] - P["seam_relief_d"]) if relief else seam_on_throat
tip = {"guard_type": GUARD, "nominal_gap": GAP, "throat_d": round(2 * Ri, 2), "throat_d_measured": round(2 * R_meas, 3),
       "gap_measured": round(gap_meas, 3), "guard_od": round(2 * R_GUARD, 2),
       "terms_mm": {k_: round(v_, 3) for k_, v_ in pl.tip_terms(P, mo_pins, seam_used).items()},
       "thrust_deflection_source": "sim/fe/results.json case 1_thrust, tip gap closing per motor at 1.05 N each (v3.3d frame)",
       "seam": {"bump_assumed_mm": seam_on_throat, "relief_depth_mm": P["seam_relief_d"] if relief else 0.0,
                "seam_position": P.get("frame_seam_position"), "where": "+y of each throat, in the relief" if relief else "on the throat"},
       "worst_clearance_pins_mm": round(pl.tip_clearance_worst(gap_meas, P, seam=seam_used), 3),
       "worst_clearance_pins_seam_on_throat_mm": round(pl.tip_clearance_worst(gap_meas, P, seam=seam_on_throat), 3),
       "worst_clearance_screws_only_mm": round(pl.tip_clearance_worst(gap_meas, P, mo_screws, seam=seam_used), 3),
       "worst_clearance_pins_without_thrust_mm": round(pl.tip_clearance_worst(gap_meas, P, seam=seam_used, thrust=0.0), 3),
       "rss_clearance_pins_mm": round(pl.tip_clearance_rss(gap_meas, P, seam=seam_used), 3),
       "rss_clearance_pins_without_thrust_mm": round(pl.tip_clearance_rss(gap_meas, P, seam=seam_used, thrust=0.0), 3)}
rep = {"design": "as ordered 2026-11-22", "guard_type": GUARD, "z_prop": round(z_p, 2), "z_ring_top": round(z_top, 2), "ring_inner_r": round(Ri, 2), "tip_gap": GAP,
       "tip_clearance": tip,
       "mass_g": {"frame": round(mass_frame, 2), "feet": round(mass_feet, 2), "total": round(mass_frame + mass_feet, 2)},
       "solids_in_frame": len(B.Solids), "valid": B.isValid(), "stl_gate": gate,
       "quadrant_plan_area_mm2": quad, "quadrant_spread_pct": q_spread,
       "prop_interference_mm3": round(sum(d.common(B).Volume for d in disks), 3),
       "spoke_top_below_prop_mm": round(z_p - 1.5 - FIN_H, 2),
       "clearance_mm": {"battery_to_prop": round(min(batt.distToShape(d)[0] for d in disks), 2),
                        "battery_to_guard": gap(batt, guards), "battery70_to_guard": gap(batt70, guards),
                        "prop_to_guard": round(min(gap(d, guards) for d in disks), 2),
                        "guard_to_guard_mm": round(math.hypot(MOTORS[0][0] - MOTORS[1][0], MOTORS[0][1] - MOTORS[1][1]) - 2 * R_GUARD, 2),
                        "battery_to_aio_parts": gap(batt, aio),
                        "strap_inner_to_board": round(min(gap(s_, aio) for s_ in straps), 2),
                        "board_to_frame_except_standoffs": gap(aio, near_board),
                        "board_to_ribs": round(min(gap(aio, r_) for r_ in RIBS), 2),
                        "rib_top_below_standoff_top": round(P["standoff_h"] - P["rib_h"], 2),
                        "motor_bell_to_frame": round(min(gap(b_, B) for b_ in bells), 2),
                        "motor_base_supported_frac": round(min(seat_frac(b_) for b_ in bases), 3),
                        "leads_to_frame": round(min(gap(l_, B) for l_ in leads), 2),
                        "flow_to_feet": None},
       "overlap_mm3": {"battery": ov(batt, B), "aio": ov(aio, B), "flow": ov(flow, B), "xiao": ov(xiao, B),
                       "motor_bells": round(sum(ov(b_, B) for b_ in bells), 3), "motor_bases": round(sum(ov(b_, B) for b_ in bases), 3),
                       "leads": round(sum(ov(l_, B) for l_ in leads), 3), "straps": round(sum(ov(s_, B) for s_ in straps), 3)},
       "motor_pod_web_mm": round(P["motor_pcd"] / 2 - P["motor_hole_d"] / 2 - P["motor_bore_d"] / 2, 2),
       "foot_pin_radial_clearance_mm": round((P["pin_hole_d"] - P["pin_d"]) / 2, 2),
       "saddle_wrap_mm": P["saddle_wrap"],
       "saddle_pad_t_mm": P["saddle_pad_t"],
       "footprint_mm": [round(B.BoundBox.XLength, 1), round(B.BoundBox.YLength, 1), round(B.BoundBox.ZLength, 1)],
       "lowest_point_mm": round(Part.makeCompound([B] + feet).BoundBox.ZMin, 2)}
# camera tilt sweep about the pivot, nose up 0 to 20 deg: the GC4653 on its adapter, against the frame and the fixed
# front range bracket and module under it
tilt = {}
for deg in (0, 5, 10, 15, 20):
    c = cam0.copy(); c.rotate(cam_pivot, V(0, 1, 0), -deg)
    tilt[str(deg)] = {"overlap_frame_mm3": ov(c, B), "to_frame": gap(c, B), "to_strap": round(min(gap(c, s_) for s_ in straps), 2),
                      "to_board": gap(c, aio), "to_cell": gap(c, batt), "to_front_rings": gap(c, ring_zone),
                      "to_front_props": round(min(gap(c, disks[i]) for i in front), 2), "to_tof_front": gap(c, tof_f),
                      "overlap_tof_front_mm3": ov(c, tof_f), "z_min": round(c.BoundBox.ZMin, 2)}
rep["camera_tilt"] = tilt
# screw access: the pivot axis against the ring wall and the ring top (a straight driver passes over the rim)
mx0, my0 = MOTORS[front[0]][0], MOTORS[front[0]][1]
y_wall = abs(my0) - math.sqrt(R_GUARD ** 2 - (XP - mx0) ** 2)     # the guard's outermost radius (lip nose / ring wall)
rep["camera_screw"] = {"pivot_xz": [XP, ZP], "cheek_face_to_ring_wall_y_mm": round(y_wall - (CW / 2 + P["cam_cheek_t"]), 2),
                       "axis_above_ring_top_mm": round(ZP - z_top, 2),
                       "thread_engagement_M2x3_mm": round(3.0 - P["cam_cheek_t"] - (CW - P["cam_body_w"]) / 2, 2)}
rep["foot_radius_mm"] = round(FOOT_R, 2)
rail_gap = P["sh_cradle_x1"] - P["sh_cradle_x0"]
rep["sh_cradle"] = {"rail_gap_mm": round(rail_gap, 2), "plug_w_mm (MEASURE)": P["sh_plug_w"], "clearance_mm": round(rail_gap - P["sh_plug_w"], 2),
                    "lip_retention_mm": round((P["sh_plug_w"] - (rail_gap - 0.6)) / 2, 2)}
if P.get("vision_ready"):                        # where the MaixCAM tray's two holes sit (its fit checks: vision_tray.py)
    hr = P["vision_tray_hole_d"] / 2
    heads = [Part.makeCylinder(1.25, 0.9, V(hx, hy, -0.9)) for hx, hy in P["vision_tray_hole_xy"]]    # M1.4 pan head under the plate
    tg = P["rear_tongue"]
    slots = Part.makeCompound([Part.makeBox(P["strap_slot"], P["strap_len"], T, V(sx * P["strap_x"] - P["strap_slot"] / 2, -P["strap_len"] / 2, 0)) for sx in (-1, 1)])
    ffc_pts, ffc_g = ob.ffc_route(-39.0)
    rep["vision_ready"] = {"tray_holes_xy": P["vision_tray_hole_xy"], "hole_d": P["vision_tray_hole_d"],
                       "hole_wall_to_tongue_edge_mm": round(min(min(abs(hx - tg["x1"]), tg["w"] / 2 - abs(hy)) - hr for hx, hy in P["vision_tray_hole_xy"]), 2),
                       "hole_wall_to_strap_slot_mm": round(min(Part.makeCylinder(hr, T, V(hx, hy, 0)).distToShape(slots)[0] for hx, hy in P["vision_tray_hole_xy"]), 2),
                       "screw_heads_to_xiao": round(min(gap(h_, xiao) for h_ in heads), 2),
                       "screw_heads_to_flow": round(min(gap(h_, flow) for h_ in heads), 2),
                       "screw_heads_to_feet": round(min(gap(h_, f_) for h_ in heads for f_ in feet), 2),
                       "screw_heads_to_camera_cable": round(min(gap(h_, ffc_g) for h_ in heads), 2),
                       "plate_full_thickness_round_holes": all(abs(B.common(Part.makeCylinder(hr + 0.8, T, V(hx, hy, 0))).Volume
                                                                  - (math.pi * ((hr + 0.8) ** 2 - hr ** 2) * T)) < 0.05 for hx, hy in P["vision_tray_hole_xy"])}
rep["clearance_mm"]["flow_to_feet"] = round(min(flow.distToShape(f)[0] for f in feet), 2)
# ---- as ordered (2026-11-22)
# the fitted flight board against its entry in aio_boards (the flat keys are what every script reads)
ab = P["aio_boards"][P["aio_board"]]
rep["aio_board"] = {"fitted": P["aio_board"], "part": ab["part"], "pitch": P["aio_pitch"], "outline (MEASURE)": P["aio_outline"],
                    "mass_g": P["aio_mass_g"], "vtx": P["aio_vtx"],
                    "flat_keys_match": abs(ab["pitch"] - P["aio_pitch"]) < 1e-9 and abs(ab["outline"] - P["aio_outline"]) < 1e-9
                    and abs(ab["mass_g"] - P["aio_mass_g"]) < 1e-9 and bool(ab["vtx"]) == bool(P["aio_vtx"])}
# AF-01: every part under the plate clears the floor by the landing stroke at landing_v_check_mps plus
# landing_clear_margin, on the rigid feet and with the foam pads (stroke x = v sqrt(m / 4 k), rigid floor, calc)
pad, t_pad = foot_pad()
fpp = P.get("foot_pad", {})
k_rig = P["foot_k_frame_n_per_mm"]
k_pad = fpp.get("foam_e_mpa", 0.0) * math.pi * (fpp.get("d", 0.0) / 2) ** 2 / t_pad if t_pad > 0 else float("inf")
k_ser = 1.0 / (1.0 / k_rig + 1.0 / k_pad)
m_kg = P["auw_check_g"] * 1e-3
v_chk = P["landing_v_check_mps"]
stroke = lambda v, k: v * math.sqrt(m_kg / (4 * k * 1000.0)) * 1000.0                    # mm, k in N/mm
under = {"flow lens (with tape)": flow, "XIAO (with tape)": xiao, "strap catch": catch,
         "strap under the plate": Part.makeBox(2 * P["strap_x"], P["strap_w"], P["strap_t"], V(-P["strap_x"], -P["strap_w"] / 2, -P["strap_t"])),
         "camera cable": ffc_g, "MaixCAM leads": ob.maixcam_wires(-39.0)[1], "front range leads": ob.tof_front_wires()[1],
         "tray screw heads": Part.makeCompound(heads) if P.get("vision_ready") else Part.makeBox(1, 1, 0.1, V(0, 0, -0.1))}
z_under = {k_: round(v_.BoundBox.ZMin, 2) for k_, v_ in under.items()}
low_k = min(z_under, key=z_under.get); z_low = z_under[low_k]
clear_rigid = P["foot_h"] + z_low
clear_pad = P["foot_h"] + t_pad + z_low - (m_kg * 9.81 / 4) / k_pad if t_pad > 0 else clear_rigid
x_rig = stroke(v_chk, k_rig); x_pad = stroke(v_chk, k_ser) if t_pad > 0 else x_rig
foam_share = x_pad * k_ser / k_pad if t_pad > 0 else 0.0
v_bottom = (fpp.get("usable_strain", 0.6) * t_pad) * k_pad / k_ser / math.sqrt(m_kg / (4 * k_ser * 1000.0)) / 1000.0 if t_pad > 0 else 0.0
d_guard = (47.0, 55.0)                         # foot line to a guard's bed edge, in plan (AF-01 review figure)
rep["floor"] = {"auw_used_g (est)": P["auw_check_g"], "touchdown_mps (sim)": v_chk, "margin_mm": P["landing_clear_margin"],
                "lowest_under_plate": low_k, "z_under_plate_mm": z_under,
                "rigid": {"foot_h": P["foot_h"], "k_per_foot_n_per_mm (sim)": k_rig, "static_clearance_mm": round(clear_rigid, 2),
                          "stroke_mm (calc)": round(x_rig, 2), "required_mm": round(x_rig + P["landing_clear_margin"], 2),
                          "guard_touch_tilt_deg": [round(math.degrees(math.atan(P["foot_h"] / d_)), 1) for d_ in d_guard[::-1]],
                          "holds_to_mps (calc)": round(max(0.0, clear_rigid - P["landing_clear_margin"]) / stroke(1.0, k_rig), 2)},
                "pads": {"fitted": bool(t_pad > 0), "layers_x_t": [fpp.get("layers"), fpp.get("layer_t")], "d": fpp.get("d"),
                         "k_pad_n_per_mm (est)": round(k_pad, 2) if t_pad > 0 else None, "k_series_n_per_mm": round(k_ser, 2) if t_pad > 0 else None,
                         "static_clearance_mm": round(clear_pad, 2), "stroke_mm (calc)": round(x_pad, 2),
                         "required_mm": round(x_pad + P["landing_clear_margin"], 2), "foam_share_of_stroke_mm": round(foam_share, 2),
                         "foam_usable_mm": round(fpp.get("usable_strain", 0.6) * t_pad, 2), "foam_bottoms_above_mps (calc)": round(v_bottom, 2),
                         "impact_force_vs_rigid (calc)": round(math.sqrt(k_ser / k_rig), 3) if t_pad > 0 else 1.0,
                         "guard_touch_tilt_deg": [round(math.degrees(math.atan((P["foot_h"] + t_pad) / d_)), 1) for d_ in d_guard[::-1]],
                         "landed_flow_lens_height_mm": round(P["foot_h"] + t_pad - P["lens_below_plate"] - TAPE, 2)},
                "landed_flow_lens_height_rigid_mm": round(P["foot_h"] - P["lens_below_plate"] - TAPE, 2)}
rep["lowest_point_with_pads_mm"] = round(rep["lowest_point_mm"] - t_pad, 2)
# the rear tongue and the front range bracket's cheek holes
tg = P["rear_tongue"]
tongue_cut = B.common(Part.makeBox(abs(tg["x1"] - tg["x0"]) - 1.0, tg["w"] - 1.0, T, V(tg["x1"] + 0.5, -tg["w"] / 2 + 0.5, 0)))
hxo, hzo = P["cheek_tof_hole"]
rep["rear_tongue"] = {"x": [tg["x1"], tg["x0"]], "w": tg["w"], "full_thickness": abs(tongue_cut.Volume - (abs(tg["x1"] - tg["x0"]) - 1.0) * (tg["w"] - 1.0) * T) < 0.5
                      or abs(tongue_cut.Volume - ((abs(tg["x1"] - tg["x0"]) - 1.0) * (tg["w"] - 1.0) * T - sum(math.pi * (P["vision_tray_hole_d"] / 2) ** 2 * T for _ in P["vision_tray_hole_xy"]))) < 0.5,
                      "to_rear_props_mm": round(min(gap(tongue_cut, disks[i]) for i, (mx, my, a) in enumerate(MOTORS) if mx < 0), 2),
                      "to_rear_guards_mm": gap(tongue_cut, guards),
                      "mass_g": round(B.common(Part.makeBox(abs(tg["x1"] - tg["x0"]), tg["w"] + 6, T, V(tg["x1"], -tg["w"] / 2 - 3, 0))).Volume * rho, 3)}
cheek_y = CW / 2 + P["cam_cheek_t"]
rep["front_range_mount"] = {"cheek_hole_xz": P["cheek_tof_hole"], "hole_d": P["cam_pivot_d"],
                            "hole_to_cheek_edge_mm": round(Part.makeBox(30, 0.4, 30, V(10, CW / 2 + 0.4, -1)).cut(B).cut(
                                Part.makeCylinder(P["cam_pivot_d"] / 2 + 0.02, 2.0, V(hxo, CW / 2, hzo), V(0, 1, 0))).distToShape(
                                Part.makeCylinder(P["cam_pivot_d"] / 2, 2.0, V(hxo, CW / 2, hzo), V(0, 1, 0)))[0], 2),
                            "hole_to_pivot_hole_mm": round(math.hypot(hxo - XP, hzo - ZP) - P["cam_pivot_d"], 2),
                            "bracket_to_frame_mm": gap(ob.tof_front_bracket(), B), "bracket_overlap_frame_mm3": ov(ob.tof_front_bracket(), B),
                            "module_to_frame_mm": gap(ob.tof_front_module(), B),
                            "screw_heads_to_front_guards_mm": round(min(gap(s_, ring_zone) for s_ in ob.tof_cheek_screws()), 2)}
above_plate = B.common(Part.makeBox(300, 300, 40, V(-150, -150, T + 0.01)))
rep["ghosts"] = {"strap_catch_lwt": P["strap_catch"], "strap_catch_x": P["strap_catch_x"], "cap_to_cell_mm": gap(cap, batt),
                 "cap_to_frame_above_plate_mm": gap(cap, above_plate), "cap_overlap_frame_mm3": ov(cap, B), "cap_to_board_mm": gap(cap, aio),
                 "cap_overlap_board_mm3": ov(cap, pcb), "catch_to_flow_mm": gap(catch, flow), "catch_to_xiao_mm": gap(catch, xiao)}
# ---- v3.4 checks
def cam_at(deg):
    c_ = cam0.copy(); c_.rotate(cam_pivot, V(0, 1, 0), -deg); return c_


# the four guard solids alone (as built, without webs or ribs), for the lead and XT30 checks
guard_walls = Part.makeCompound([guard_at(mx, my, a) for mx, my, a in MOTORS])
# seam boss: the wall measured on the solid along +y through each relief (several offsets across it), and the bosses
# against every ghost the outer wall is checked against
zr0, zr1 = z_p - P["lipduct_dia_below_prop"] + 0.3, z_p + P["lipduct_throat_above"]
walls = []
for (mx, my, a) in MOTORS:
    for dx in (0.05, 0.6, 1.1, 1.5):
        for zq in (zr0 + 0.4, (zr0 + zr1) / 2, 11.9):
            seg = B.common(Part.makeLine(V(mx + dx, my + Ri - 0.6, zq), V(mx + dx, my + Ri + w + 1.0, zq)))
            walls.append(round(seg.Length, 3) if seg.Edges else 0.0)
bosses = Part.makeCompound([B.common(Part.makeBox(P["seam_boss_w"] + 0.4, 0.8, zr1 - zr0, V(mx - P["seam_boss_w"] / 2 - 0.2, my + Ri + w - 0.3, zr0)))
                            for mx, my, a in MOTORS])
boss_to = {"cell70": gap(bosses, batt70), "aio": gap(bosses, aio), "straps": round(min(gap(bosses, s_) for s_ in straps), 2),
           "camera_0_20": round(min(gap(bosses, cam_at(d_)) for d_ in (0, 5, 10, 15, 20)), 2),
           "flow": gap(bosses, flow), "xiao": gap(bosses, xiao), "feet": round(min(gap(bosses, f_) for f_ in feet), 2)}
rep["seam_boss"] = {"w_h_mm": [P["seam_boss_w"], P["seam_boss_h"]], "z": [round(zr0, 2), round(zr1, 2)],
                    "wall_at_relief_min_mm": min(walls), "wall_nominal_mm": w, "boss_to_mm": boss_to,
                    "boss_mm3_each": round(bosses.Volume / 4, 2)}
# cell pads: a 1 mm foam pad under the cell at each saddle (sector +-33 deg about the bottom, 4 mm long)
rp, tp = rc + P["saddle_pad_t"], P["saddle_pad_t"]
pads = []
for sy in (-1, 1):
    ring_ = Part.makeCylinder(rp, 4.0, V(0, sy * P["latch_y"] + CELL_Y - 2.0, z_seat + rc), V(0, 1, 0)).cut(
        Part.makeCylinder(rc, 4.0, V(0, sy * P["latch_y"] + CELL_Y - 2.0, z_seat + rc), V(0, 1, 0)))
    sec = Part.Face(Part.makePolygon([V(0, 0, z_seat + rc), V(20 * math.sin(math.radians(33)), 0, z_seat + rc - 20 * math.cos(math.radians(33))),
                                      V(-20 * math.sin(math.radians(33)), 0, z_seat + rc - 20 * math.cos(math.radians(33))), V(0, 0, z_seat + rc)]))
    sec = sec.extrude(V(0, 10, 0)); sec.translate(V(0, sy * P["latch_y"] + CELL_Y - 5, 0))
    pads.append(ring_.common(sec))
arms_in = B.common(Part.makeCylinder(rp - 0.01, 60, V(0, -30, z_seat + rc), V(0, 1, 0)))   # frame inside the pad radius: latch arms
saddles = Part.makeCompound([B.common(Part.makeBox(14.2, 1.4, 20, V(-7.1, sy * P["latch_y"] + CELL_Y - 0.7, z_seat - 5))) for sy in (-1, 1)])
rep["cell_pads"] = {"saddle_cut_r": round(rp, 2), "pad_t": tp, "cell_axis_z": round(z_seat + rc, 2),
                    "pad_to_saddle_mm": round(min(gap(p_, saddles) for p_ in pads), 3),
                    "pad_overlap_frame_mm3": round(sum(ov(p_, B) for p_ in pads), 3),
                    "pad_to_latch_arms_mm": round(min(gap(p_, arms_in) for p_ in pads), 2),
                    "cell_to_frame_mm": gap(batt, B)}
# cell end stops
y_in, y_out = pl.end_stop_y(P)
stops = Part.makeCompound([B.common(Part.makeBox(26.6, y_out - y_in, 30, V(-13.3, sy * (y_in + y_out) / 2 + CELL_Y - (y_out - y_in) / 2, -1)))
                           for sy in (-1, 1)])
throats = Part.makeCompound([Part.makeCylinder(Ri - 0.01, 30, V(mx, my, -5)) for mx, my, a in MOTORS])
rep["end_stops"] = {"y_inner_face": round(y_in, 2), "t": P["end_stop_t"], "bears_from_r": round(rc - P["end_stop_lip"], 2),
                    "quadrant_deg": 2 * P["end_stop_half_deg"], "top_z_at_x0": round(z_seat + rc - (rc - P["end_stop_lip"]), 2),
                    "slot_w_h": [P["lead_slot_w"], P["lead_slot_h"]], "to_cell70_mm": gap(stops, batt70), "overlap_cell70_mm3": ov(stops, batt70),
                    "into_throats_mm3": ov(stops, throats), "to_prop_disks_mm": round(min(gap(stops, d_) for d_ in disks), 2),
                    "mass_g_both": round(2 * end_stop(1).Volume * rho, 3)}
# cell leads and the XT30 (pod_locate.lead_paths, shared with canopy.py)
LP = pl.lead_paths(P); rl_ = P["cell_lead_d"] / 2
far, pos = pl.rod_path(LP["far"], rl_), pl.rod_path(LP["pos"], rl_)
xt = pl.xt30(P)
standoffs = Part.makeCompound([B.common(Part.makeCylinder(P["standoff_d"] / 2 + 0.01, P["standoff_h"] + 0.01, V(sx * h, sy * h, T)))
                               for sx in (-1, 1) for sy in (-1, 1)])
rep["leads"] = {"lead_d": P["cell_lead_d"], "far_x": P["far_lead_x"], "far_len_mm": round(pl.path_len(LP["far"]), 1),
                "pos_route_len_mm": round(pl.path_len(LP["pos"]), 1), "pos_lead_len_mm": P["pos_lead_len"],
                "far_to": {"frame": gap(far, B), "standoffs": gap(far, standoffs), "strap": round(min(gap(far, s_) for s_ in straps), 2),
                           "board": gap(far, aio), "guards": gap(far, guard_walls), "end_stops": gap(far, stops), "cell70": gap(far, batt70)},
                "far_overlap_frame_mm3": ov(far, B),
                "pos_to": {"frame": gap(pos, B), "end_stops": gap(pos, stops), "guards": gap(pos, guard_walls), "far_lead": gap(pos, far)},
                "pos_overlap_frame_mm3": ov(pos, B)}
rep["xt30"] = {"wxhxl_mm (MEASURE)": [P["xt30_w"], P["xt30_h"], P["xt30_l"]], "y": [P["xt30_y0"] - P["xt30_l"], P["xt30_y0"]],
               "to_frame": gap(xt, B), "to_guards": gap(xt, guard_walls), "to_end_stops": gap(xt, stops), "overlap_frame_mm3": ov(xt, B)}
cl = rep["clearance_mm"]
fails = []
if q_spread > 1.0: fails.append("quadrant plan areas differ by more than 1 % (web polygon)")
for deg, t_ in tilt.items():
    if t_["overlap_frame_mm3"] > TOL: fails.append(f"camera hits the frame at {deg} deg")
    if min(t_["to_strap"], t_["to_board"], t_["to_cell"], t_["to_front_rings"], t_["to_front_props"]) < 0.5:
        fails.append(f"camera within 0.5 mm of strap/board/cell/ring/prop at {deg} deg")
if rep["camera_screw"]["axis_above_ring_top_mm"] < 1.0: fails.append("camera screw axis not clear over the ring rim")
if rep["prop_interference_mm3"] > 0: fails.append("prop interference")
if tip["worst_clearance_pins_mm"] < P["tip_clearance_min"]: fails.append("worst-case tip clearance under 0.3 mm")
if rep["clearance_mm"]["battery_to_guard"] < 2.0: fails.append("cell within 2 mm of a guard")
if gap_meas < GAP - 0.02 or rep["clearance_mm"]["prop_to_guard"] < GAP - 0.02: fails.append("built throat smaller than the nominal gap")
if rep["solids_in_frame"] != 1: fails.append("frame is not one piece")
for k_ in ("battery", "aio", "flow", "xiao", "motor_bells", "motor_bases", "leads", "straps"):
    if rep["overlap_mm3"][k_] > TOL: fails.append(f"{k_} overlaps the frame")
if cl["battery_to_aio_parts"] < 1.5: fails.append("cell within 1.5 mm of the AIO")
if cl["battery_to_prop"] < 2.0: fails.append("cell within 2 mm of a prop")
if cl["strap_inner_to_board"] < 2.0: fails.append("strap within 2 mm of the board edge")
if cl["board_to_frame_except_standoffs"] < 0.5: fails.append("board touches the frame away from the standoffs")
if cl["board_to_ribs"] < 0.5: fails.append("board within 0.5 mm of a rib")
if cl["motor_bell_to_frame"] < 0.5: fails.append("motor bell within 0.5 mm of the frame")
if cl["motor_base_supported_frac"] < 0.6: fails.append("motor base not seated: under 60 % of its footprint on the pod")
if cl["leads_to_frame"] < 0.05 or rep["overlap_mm3"]["leads"] > TOL: fails.append("leads do not pass the notch with 0.05 mm each side")
sh = rep["sh_cradle"]
if sh["clearance_mm"] < 0.2 or sh["lip_retention_mm"] < 0.05: fails.append("JST-SH cradle: under 0.2 mm clearance or no lip retention")
if rep["foot_pin_radial_clearance_mm"] < 0.25: fails.append("foot pin fit under 0.25 mm radial")
if cl["flow_to_feet"] < 0.3: fails.append("foot on the flow sensor")
if not all(g["solid"] and not g["non_manifold"] for g in gate.values()): fails.append("STL gate")
if not B.isValid(): fails.append("invalid solid")
if P.get("vision_ready"):
    a_ = rep["vision_ready"]
    if min(a_["hole_wall_to_tongue_edge_mm"], a_["hole_wall_to_strap_slot_mm"]) < 0.8: fails.append("tray hole within 0.8 mm of the tongue's edge or a strap slot")
    if min(a_["screw_heads_to_xiao"], a_["screw_heads_to_flow"], a_["screw_heads_to_feet"], a_["screw_heads_to_camera_cable"]) < 0.3:
        fails.append("tray screw head on the XIAO / flow / a foot / the camera cable")
    if not a_["plate_full_thickness_round_holes"]: fails.append("vision tray hole not in full-thickness plate")
sb = rep["seam_boss"]
if sb["wall_at_relief_min_mm"] < w - 0.005: fails.append("guard wall under 0.84 at a seam relief")
if min(sb["boss_to_mm"].values()) < 0.5: fails.append("a seam boss within 0.5 mm of a ghost")
cp_ = rep["cell_pads"]
if cp_["pad_to_saddle_mm"] > 0.05 or cp_["pad_overlap_frame_mm3"] > TOL or cp_["pad_to_latch_arms_mm"] < 0.2:
    fails.append("saddle pad does not sit on the saddle, overlaps the frame or meets a latch arm")
if cp_["cell_to_frame_mm"] < 0.25: fails.append("cell touches the frame (it must sit on the pads)")
es = rep["end_stops"]
if not (P["end_stop_gap"] - 0.05 <= es["to_cell70_mm"] <= P["end_stop_gap"] + 0.05) or es["overlap_cell70_mm3"] > TOL:
    fails.append("end stop not end_stop_gap from the cell")
if es["into_throats_mm3"] > TOL or es["to_prop_disks_mm"] < 1.0: fails.append("end stop in a throat or near a prop")
ld = rep["leads"]
if ld["far_overlap_frame_mm3"] > TOL or ld["pos_overlap_frame_mm3"] > TOL or min(ld["far_to"]["frame"], ld["pos_to"]["frame"]) < 0.05:
    fails.append("a cell lead runs into the frame")
if min(ld["far_to"]["standoffs"], ld["far_to"]["strap"]) < 0.3 or ld["far_to"]["board"] < 0.5:
    fails.append("far-end lead within 0.3 of a standoff / the strap or 0.5 of the board")
if ld["pos_route_len_mm"] > ld["pos_lead_len_mm"]: fails.append("positive lead route longer than the lead")
xr = rep["xt30"]
if xr["overlap_frame_mm3"] > TOL or xr["to_guards"] < 1.0 or xr["to_end_stops"] < 0.5: fails.append("XT30 on the frame, a guard or an end stop")
# as ordered (2026-11-22)
if not rep["aio_board"]["flat_keys_match"]: fails.append("aio_pitch / aio_outline / aio_mass_g / aio_vtx differ from aio_boards[aio_board]")
for deg, t_ in tilt.items():
    if t_["overlap_tof_front_mm3"] > TOL or t_["to_tof_front"] < 0.3: fails.append(f"camera within 0.3 mm of the front range bracket at {deg} deg")
fl = rep["floor"]
as_fitted = fl["pads"] if fl["pads"]["fitted"] else fl["rigid"]       # the check is on the feet as fitted; both are reported
if as_fitted["static_clearance_mm"] < as_fitted["required_mm"]: fails.append("a part under the plate reaches the floor at the check touchdown (feet as fitted)")
if fl["pads"]["fitted"] and fl["pads"]["foam_bottoms_above_mps (calc)"] < P.get("landing_v_rangeloss_mps", 0.0):
    fails.append("the foam soles bottom out below the range-loss touchdown speed (DECISIONS 2026-11-22 section 2.3)")
rt = rep["rear_tongue"]
if not rt["full_thickness"] or rt["to_rear_props_mm"] < 2.0 or rt["to_rear_guards_mm"] < 1.0: fails.append("rear tongue not full plate, or within 2 mm of a rear prop or 1 mm of a guard")
fm = rep["front_range_mount"]
if fm["hole_to_cheek_edge_mm"] < 0.6 or fm["hole_to_pivot_hole_mm"] < 1.0: fails.append("front range bracket hole within 0.6 mm of a cheek edge or 1.0 of the pivot hole")
if fm["bracket_overlap_frame_mm3"] > TOL or fm["bracket_to_frame_mm"] < 0.15 or fm["module_to_frame_mm"] < 0.3 or fm["screw_heads_to_front_guards_mm"] < 1.0:
    fails.append("front range bracket or module on the frame, or a screw head near a guard")
gh = rep["ghosts"]
if min(gh["cap_to_cell_mm"], gh["cap_to_frame_above_plate_mm"], gh["cap_to_board_mm"]) < 0.3 or gh["cap_overlap_board_mm3"] > TOL or gh["cap_overlap_frame_mm3"] > TOL:
    fails.append("capacitor within 0.3 mm of the cell, the board or the frame above the plate, or in either")
if min(gh["catch_to_flow_mm"], gh["catch_to_xiao_mm"]) < 0.05:           # the catch rides the 12.2 gap between the boards (12 wide or less)
    fails.append("strap catch on the flow sensor or the XIAO")
rep["FAILS"] = fails
json.dump(rep, open(os.path.join(OUT, "checks.json"), "w"), indent=1)
print("FRAME_CHECKS", json.dumps({k_: rep[k_] for k_ in ("design", "mass_g", "solids_in_frame", "valid", "FAILS")}))
