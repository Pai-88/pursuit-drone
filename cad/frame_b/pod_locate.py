# Motor locating features shared by frame.py and coupons_aero.py (v3.3, 2026-11-18), so the frame pod and the aero
# coupon pods locate the motor the same way; the throat seam relief (v3.3e) and the battery strap path (end of file).
# v3.4 2026-11-21: the tip-clearance stack carries the frame's own deflection under full thrust as a named term
# (tol_thrust_deflection, FE case 1_thrust), in the worst case and the RSS; seam_boss() puts a matching outward boss on
# the outer wall over each relief so the wall stays 0.84; the cell lead routes and the XT30 ghost (end of file) are shared
# by frame.py and canopy.py.
# 2026-11-22 (as ordered): every cell height comes from cell_seat_z(), which adds bay_lift (the flight board's air
# path under the cell); xt30() carries the inline blade fuse at the cell-side half (xt30_l = pair + fuse + joints).
#
# Why pins and not a round seat recess: the GTS V3 1003 base is NOT a 13.5 mm disc. 13.5 is the bell (it spins). The
# base is a cross-shaped plate (RCinpower drawing and underside photo in the Rotorama manual) carrying 3 x M1.4 on a
# 6.6 circle and 2 x M2 threads 9 mm apart, lobes reaching about r 6. A round recess would never touch it. The base
# does carry two M2 threaded holes: two printed pins standing 1.0 mm on the pod drop into them and centre the motor;
# the 3 x M1.4 screws only clamp (their 1.8 mm holes stay clearance).
#
# Drawing-derived (MEASURE on arrival, the pod coupon proves it): the M2 axis is 90 deg from one M1.4 hole ("hole 0"),
# and the lead pads sit opposite hole 0. Hole 0 is placed at a + 45 deg, so the leads leave at a + 225 deg, towards
# the core side and the wall notch.
import math
import Part
from FreeCAD import Vector as V


def cell_y(P):
    """Offset of the cell (and its saddles, latch arms, end stops, canopy and lead ends) along the cell axis, +y."""
    return P.get("cell_y", 0.0)


def cell_seat_z(P):
    """Cell underside height: plate, standoffs, the board stack and bay_lift (the open air path over the flight board)."""
    return P["plate_t"] + P["standoff_h"] + P["aio_stack_h"] + P.get("bay_lift", 0.0)


def pin_xy(mx, my, a, P):
    """Centres of the two locating pins for a motor at (mx, my) whose outward direction is a (rad)."""
    ph = a + math.pi / 4 + math.radians(P["motor_m2_phase_deg"])
    r = P["motor_m2_spacing"] / 2
    return [(mx + r * math.cos(ph + k * math.pi), my + r * math.sin(ph + k * math.pi)) for k in (0, 1)]


def locator_pins(mx, my, a, z0, P):
    """Two pins of diameter motor_pin_d, motor_pin_h tall, standing on the pod top at z0."""
    return [Part.makeCylinder(P["motor_pin_d"] / 2, P["motor_pin_h"], V(x, y, z0)) for x, y in pin_xy(mx, my, a, P)]


def seam_relief(Ri, z0, z1, P):
    """Vertical V groove in a throat of radius Ri about the origin, apex at +y (seam_relief_w wide, seam_relief_d deep),
    z0 to z1: with seam_position "back" the slicer starts every throat loop in it, so the seam bump stays outside Ri."""
    rw, rd = P["seam_relief_w"], P["seam_relief_d"]
    return Part.Face(Part.makePolygon([V(-rw / 2, Ri - 1.0, z0), V(rw / 2, Ri - 1.0, z0), V(rw / 2, Ri, z0), V(0, Ri + rd, z0),
                                       V(-rw / 2, Ri, z0), V(-rw / 2, Ri - 1.0, z0)])).extrude(V(0, 0, z1 - z0))


def motor_offset_worst(P):
    """Worst radial motor offset with the pins (mm): thread minor max minus the smallest printed pin, halved, plus the
    pin position error in the same print as the throat."""
    return (P["m2_minor_max"] - (P["motor_pin_d"] - P["tol_pin_print_d"])) / 2 + P["tol_pin_position"]


def tip_terms(P, motor_offset=None, seam=0.0, thrust=None):
    """Named terms of the radial prop-tip clearance stack (mm). thrust: the frame's own tip-gap closing under full thrust
    per motor (tol_thrust_deflection, FE case 1_thrust), 0 to leave it out."""
    return {"throat_print": P["tol_throat_r"], "motor_offset_pins": motor_offset_worst(P) if motor_offset is None else motor_offset,
            "prop_radius": P["tol_prop_r"], "runout": P["tol_runout"], "seam": seam,
            "thrust_deflection": P.get("tol_thrust_deflection", 0.0) if thrust is None else thrust}


def tip_clearance_worst(gap, P, motor_offset=None, seam=0.0, thrust=None):
    """Worst-case radial prop-tip clearance (linear sum, every term the same way at one point). seam: how far the wall
    seam bump stands into the throat (0 when the seam sits in a relief deeper than the bump)."""
    return gap - sum(tip_terms(P, motor_offset, seam, thrust).values())


def tip_clearance_rss(gap, P, motor_offset=None, seam=0.0, thrust=None):
    """Root-sum-square version of the same stack."""
    return gap - math.sqrt(sum(v * v for v in tip_terms(P, motor_offset, seam, thrust).values()))


def seam_boss(Ro, z0, z1, P):
    """v3.4: outward V boss on the outer wall (radius Ro about the origin) over the seam relief, apex at +y, seam_boss_w
    wide at its base and seam_boss_h proud, z0 to z1: the wall at the relief stays the full wall thickness."""
    bw, bh = P["seam_boss_w"] / 2, P["seam_boss_h"]
    yb = math.sqrt(Ro * Ro - bw * bw)
    return Part.Face(Part.makePolygon([V(-bw, Ro - 0.6, z0), V(bw, Ro - 0.6, z0), V(bw, yb, z0), V(0, Ro + bh, z0),
                                       V(-bw, yb, z0), V(-bw, Ro - 0.6, z0)])).extrude(V(0, 0, z1 - z0))


# The battery strap (shared by frame.py, canopy.py and vision_tray.py, 2026-11-19): from the inner top edge of each plate
# slot, tangent to the cell, then wrapped over the cell top; strap_t thick, strap_w wide (both MEASURE).
def strap_side(P, sx):
    T = P["plate_t"]; rc = P["batt_w"] / 2; zc = cell_seat_z(P) + rc
    px = P["strap_x"] - P["strap_slot"] / 2
    dx, dz = -px, zc - T; d = math.hypot(dx, dz)
    t = math.atan2(dz, dx) - math.asin(rc / d)
    ux, uz = math.cos(t), math.sin(t); L = math.sqrt(d * d - rc * rc)
    nx, nz = uz, -ux                                   # outward normal (away from the cell)
    st = P["strap_t"]
    pts = [(px, T), (px + ux * L, T + uz * L), (px + ux * L + nx * st, T + uz * L + nz * st), (px + nx * st + 0.3, T), (px, T)]
    f = Part.Face(Part.makePolygon([V(sx * x, -P["strap_w"] / 2, z) for x, z in pts]))
    return f.extrude(V(0, P["strap_w"], 0))


def strap_path(P):
    """Both side runs plus the wrap over the cell between the two tangent points."""
    T = P["plate_t"]; rc = P["batt_w"] / 2; zc = cell_seat_z(P) + rc
    px = P["strap_x"] - P["strap_slot"] / 2
    t = math.atan2(zc - T, -px) - math.asin(rc / math.hypot(px, zc - T))
    a_t = t - math.pi / 2                              # angle of the +x tangent point about the cell axis (from +x)
    w = P["strap_w"]
    ring = Part.makeCylinder(rc + P["strap_t"], w, V(0, -w / 2, zc), V(0, 1, 0)).cut(Part.makeCylinder(rc, w, V(0, -w / 2, zc), V(0, 1, 0)))
    big = 4 * rc
    wedge = Part.Face(Part.makePolygon([V(0, -w / 2, zc), V(big * math.cos(a_t), -w / 2, zc + big * math.sin(a_t)),
                                        V(big, -w / 2, zc + big), V(-big, -w / 2, zc + big),
                                        V(-big * math.cos(a_t), -w / 2, zc + big * math.sin(a_t)), V(0, -w / 2, zc)])).extrude(V(0, w, 0))
    return strap_side(P, 1).fuse([strap_side(P, -1), ring.common(wedge)]).removeSplitter()


# v3.4 (2026-11-21): the cell leads and the battery connector, shared by frame.py (end stop slots, frame checks) and
# canopy.py (canopy, guard and downwash checks). The cell's far-end lead leaves the +y end tab over the +y end stop, drops
# through the +y canopy dome's open underside behind the stop, comes back under it through the stop slot, runs under the
# cell end onto the core and along the plate top at far_lead_x from y +22 to y -22 (riding over the two diagonal ribs at
# |y| = |far_lead_x|), then under the -y cell end and through the -y stop slot to the XT30. The positive lead leaves the
# -y end tab over the -y stop and drops behind it into the XT30. The mated XT30 lies flat under the -y dome, its mating
# axis along y, cell side (+y face) at xt30_y0, between the two -y guards. Ghost lead centres sit 0.1 over the surface
# they lie on. All sizes MEASURE on arrival (xt30_*, cell_lead_d, pos_lead_len).
def cell_geom(P):
    T = P["plate_t"]; rc = P["batt_w"] / 2
    return T, rc, cell_seat_z(P) + rc, P["cell_len_caps"] / 2


def end_stop_y(P):
    """(inner face, outer face) |y| of the two cell end stops."""
    Lc = P["cell_len_caps"] / 2
    return Lc + P["end_stop_gap"], Lc + P["end_stop_gap"] + P["end_stop_t"]


def lead_paths(P):
    """Polylines (lists of (x, y, z)) of the far-end lead and the positive lead, lead diameter cell_lead_d."""
    T, rc, z0, Lc = cell_geom(P)
    r = P["cell_lead_d"] / 2
    y_in, y_out = end_stop_y(P)
    y_mid = (y_in + y_out) / 2
    y_drop = y_out + r + 0.55                          # where a lead drops behind a stop
    z_tab = z0 - 2.0                                   # lead exit from the solder joint on the end tab
    y_tab = Lc + r + 0.2
    zh = P["lead_slot_lead_z"]                         # lead centre height through the stop slot
    zp = T + r + 0.1                                   # on the plate top
    zr = T + P["rib_h"] + r + 0.1                      # over a rib top
    X = P["far_lead_x"]
    yr = abs(X)                                        # the 45 deg diagonal ribs cross x = X at |y| = |X|
    ya = yr + P["rib_w"] / 2 * math.sqrt(2) + 3.2      # 45 deg ramps that clear the rib top corners across the lead width
    yb = ya - (zr - zp)
    xs = P["lead_slot_lead_x"]
    cy = cell_y(P)                                     # the cell's own points move with it, the plate run does not
    far = [(0.0, y_tab + cy, z_tab), (-1.0, y_drop + cy, z_tab - 3.0), (xs + 0.5, y_drop + cy, zh), (xs, y_mid + cy, zh), (xs - 1.0, Lc - 1.1 + cy, zh),
           (X, 22.0, zp), (X, ya, zp), (X, yb, zr), (X, 2 * yr - yb, zr), (X, 2 * yr - ya, zp),
           (X, -(2 * yr - ya), zp), (X, -(2 * yr - yb), zr), (X, -yb, zr), (X, -ya, zp), (X, -22.0, zp),
           (xs - 1.0, -(Lc - 1.1) + cy, zh), (xs, -y_mid + cy, zh), (-2.5, -y_drop + cy, zh), (-2.5, -y_drop + cy, P["xt30_z0"] + P["xt30_h"] / 2),
           (-2.5, P["xt30_y0"], P["xt30_z0"] + P["xt30_h"] / 2)]
    pos = [(0.0, -y_tab + cy, z_tab), (1.5, -y_drop + cy, z_tab - 3.0), (2.5, -y_drop + cy, P["xt30_z0"] + P["xt30_h"] / 2),
           (2.5, P["xt30_y0"], P["xt30_z0"] + P["xt30_h"] / 2)]
    return {"far": far, "pos": pos}


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def rod_path(pts, r):
    """A lead ghost: cylinders along the polyline with spheres at the joints."""
    segs = [Part.makeCylinder(r, math.dist(a, b), V(*a), V(*b) - V(*a)) for a, b in zip(pts, pts[1:])]
    segs += [Part.makeSphere(r, V(*p)) for p in pts[1:-1]]
    return segs[0].fuse(segs[1:]).removeSplitter()


def xt30(P):
    """Mated XT30 pair with the inline cell fuse, cell side at y = xt30_y0, centred on x = 0, the whole assembly xt30_l
    long along -y. From the cell: the blade fuse (fuse_l along y, fuse_w along x, fuse_h along z: the body's long side
    along the lead, the blades along x) and its two joints (fuse_joint_l), then the mated pair (xt30_w x xt30_h x
    xt30_pair_l). One heat-shrink over the fuse and the cell-side half (ORDER_LEAN section 6). Without fuse keys: the pair."""
    w, h, l = P["xt30_w"], P["xt30_h"], P["xt30_l"]
    y0, z0 = P["xt30_y0"], P["xt30_z0"]
    if "fuse_l" not in P:
        return Part.makeBox(w, l, h, V(-w / 2, y0 - l, z0))
    lf = P["fuse_l"] + P["fuse_joint_l"]
    assert abs(lf + P["xt30_pair_l"] - l) < 1e-6, "xt30_l must equal xt30_pair_l + fuse_l + fuse_joint_l"
    fw, fh = P["fuse_w"], P["fuse_h"]
    fuse = Part.makeBox(fw, lf, fh, V(-fw / 2, y0 - lf, z0 + (h - fh) / 2))
    pair = Part.makeBox(w, P["xt30_pair_l"], h, V(-w / 2, y0 - l, z0))
    return pair.fuse(fuse).removeSplitter()


# v3.4 (2026-11-21, later the same day): the two antennas, one source for canopy.py, vision_tray.py and the render
# (params elrs_ant and vtx_ant, frame axes, mm). ELRS: coax from the board connector over the board's -y edge and the
# JST-SH cradle, under the -y cell end, through the -y end-stop slot (beside the far-end lead, the XT30 board pigtail
# and the status-light wires), out along the +x side of the XT30 in the -y channel; the last element_len (31) is the
# radiating element, horizontal along -y, so orthogonal to the vertical VTX element.
def ant_rods(pts, r):
    segs = [Part.makeCylinder(r, math.dist(a, b), V(*a), V(*b) - V(*a)) for a, b in zip(pts, pts[1:])]
    segs += [Part.makeSphere(r, V(*q)) for q in pts[1:-1]]
    return segs[0].fuse(segs[1:]).removeSplitter() if len(segs) > 1 else segs[0]


def elrs_ghost(P):
    """(whole antenna, radiating element) solids; the element is the route's last segment, element_len long."""
    A = P["elrs_ant"]; pts = [tuple(q) for q in A["route"]]
    assert abs(math.dist(pts[-2], pts[-1]) - A["element_len"]) < 1e-6, "elrs_ant: the last segment must be the element"
    return ant_rods(pts, A["d"] / 2), ant_rods(pts[-2:], A["d"] / 2)


def vtx_ghost(P):
    """(whole VTX antenna, its vertical element) solids; None, None when the fitted board has no video transmitter
    (aio_vtx false: the Matrix 1S 4IN1)."""
    if not P.get("aio_vtx", True):
        return None, None
    A = P["vtx_ant"]
    el = ant_rods([tuple(q) for q in A["element"]], A["element_d"] / 2)
    return ant_rods([tuple(q) for q in A["feed"]], A["feed_d"] / 2).fuse(el), el


def slot_bundle(P):
    """What passes the -y end-stop slot besides the far-end lead and the ELRS coax (both their own route ghosts):
    the XT30 board pigtail (two wires) under the coax and the three status-light wires stacked beside the far-end lead,
    as cylinders along y through the stop. name -> (x, z, d)."""
    dp, dl = P["xt30_pigtail_d"], P["led_wire_d"]
    zp = dp / 2 + 0.05                                 # pigtail pair on the bed line, right of the far-end lead
    xl = -P["lead_slot_w"] / 2 + dl / 2 + 0.1          # status-light wires stacked against the slot's -x wall
    return {"pigtail_a": (0.75, zp, dp), "pigtail_b": (3.05, zp, dp),
            "led_1": (xl, dl / 2 + 0.05, dl), "led_2": (xl, dl * 1.5 + 0.15, dl), "led_3": (xl, dl * 2.5 + 0.25, dl)}


def bulk_cap(P):
    """The 470 uF low-ESR capacitor at the board's battery pads (params bulk_cap: centre, axis "x" or "y")."""
    bc = P["bulk_cap"]; x, y, z = bc["xyz"]; L = bc["l"]
    if bc.get("axis", "y") == "x":
        return Part.makeCylinder(bc["d"] / 2, L, V(x - L / 2, y, z), V(1, 0, 0))
    return Part.makeCylinder(bc["d"] / 2, L, V(x, y - L / 2, z), V(0, 1, 0))
