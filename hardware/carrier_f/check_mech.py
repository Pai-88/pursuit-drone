#!/usr/bin/env python3
"""PURSUIT-1 carrier board: mechanical checks that DRC cannot make. Exit 0 only if all pass.

    check_mech.py <board> <report.md>
"""
import json
import math
import os
import sys

import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

OX, OY = 150.0, 80.0
PLATE, CAN = 6.8, 6.8       # largest capacitor base plate and can (spec tolerance stack)
SOCKET_HALF = 9.29          # maker drawing PM2.54-1x7PLT-H8.5-R: body 18.28 +/-0.3, so 9.14 nominal, 9.29 largest
XIAO_HALF_W = 8.9           # XIAO is 17.8 mm wide (spec)
POST_D = 1.4 + 2 * 0.8      # M1.4 with two 0.8 mm printed walls
DUCT_MARGIN = 0.78
HOLE_WEB = 1.0              # board material between H5 or H6 and the nearest edge
PLUG_W = 7.0                # SH plug with protrusions (spec, JST)
VIA_PAD = 0.10              # every via to every SMD pad on its layer
XIAO = (-8.9, 30.0, 8.9, 51.9)   # XIAO board and USB-C in plan


def rect_gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return math.hypot(dx, dy)


# Rear duct walls in board coordinates, two placements. "gate": design.py, ducts at (+/-40.31, +/-40.31), wall 27.09.
# "r3 body": cad/concepts2/quatrefoil_r3/build/r3_layout.py, motors at (+/-S, +/-S) in the frame with S = 114/2/sqrt(2),
# board Y = 2.0 - frame y (carrier dy 2.0), wall RW 27.05.
R3_S, R3_DY, R3_RW = 114.0 / 2 / math.sqrt(2), 2.0, 27.05
DUCTS = {
    "gate placement": ([(sx * D.DUCT_CENTRE, sy * D.DUCT_CENTRE) for sx in (-1, 1) for sy in (-1, 1)], D.DUCT_WALL_R),
    "r3 body placement": ([(sx * R3_S, R3_DY - sy * R3_S) for sx in (-1, 1) for sy in (-1, 1)], R3_RW),
}


def edge_items(board):
    """Every Edge.Cuts segment and arc, exact, in board mm: ("s", a, b) or ("a", centre, r, start, sweep in rad)."""
    out = []
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        mm = lambda v: (pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY)
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            out.append(("s", mm(d.GetStart()), mm(d.GetEnd())))
        elif d.GetShape() == pcbnew.SHAPE_T_ARC:
            c, a, e, m = mm(d.GetCenter()), mm(d.GetStart()), mm(d.GetEnd()), mm(d.GetArcMid())
            r = math.hypot(a[0] - c[0], a[1] - c[1])
            t0 = math.atan2(a[1] - c[1], a[0] - c[0])
            tm = (math.atan2(m[1] - c[1], m[0] - c[0]) - t0) % (2 * math.pi)
            te = (math.atan2(e[1] - c[1], e[0] - c[0]) - t0) % (2 * math.pi)
            sweep = te if tm < te else te - 2 * math.pi       # signed sweep through the mid point
            out.append(("a", c, r, t0, sweep))
        else:
            raise SystemExit(f"unhandled Edge.Cuts shape {d.GetShapeStr()}")
    return out


def nearest_on(item, p):
    """Nearest point of a segment or arc to p."""
    if item[0] == "s":
        _k, a, b = item
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return (a[0] + t * dx, a[1] + t * dy)
    _k, c, r, t0, sweep = item
    ends = [(c[0] + r * math.cos(t0), c[1] + r * math.sin(t0)),
            (c[0] + r * math.cos(t0 + sweep), c[1] + r * math.sin(t0 + sweep))]
    t = math.atan2(p[1] - c[1], p[0] - c[0])
    rel = (t - t0) % (2 * math.pi) if sweep > 0 else (t0 - t) % (2 * math.pi)
    if rel <= abs(sweep):
        ends.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t)))
    return min(ends, key=lambda q: math.hypot(q[0] - p[0], q[1] - p[1]))


def duct_gaps(board, corners):
    """True minimum distance from the board outline to each duct wall, on the exact Edge.Cuts segments and arcs, for both
    duct placements. Also returns the old figure, from the outline polygon's vertices alone, for comparison."""
    items = edge_items(board)
    out = {}
    for name, (centres, wall) in DUCTS.items():
        best, where = 1e9, None
        for c in centres:
            for it in items:
                q = nearest_on(it, c)
                g = math.hypot(q[0] - c[0], q[1] - c[1]) - wall
                if g < best:
                    best, where = g, q
        corner = min(math.hypot(q[0] - c[0], q[1] - c[1]) - wall for c in centres for q in corners)
        out[name] = (best, where, corner)
    return out


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    fp = {f.GetReference(): f for f in board.GetFootprints()}
    rows, fails = [], 0

    def row(name, ok, value):
        nonlocal fails
        fails += not ok
        rows.append((name, "PASS" if ok else "FAIL", value))

    def at(ref):
        p = fp[ref].GetPosition()
        return pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY

    # capacitor bank at the largest part size
    box = {r: (at(r)[0] - PLATE / 2, at(r)[1] - PLATE / 2, at(r)[0] + PLATE / 2, at(r)[1] + PLATE / 2) for r in ("C1", "C2", "C3", "C4")}
    g13 = rect_gap(box["C1"], box["C3"])
    row("C1 to C3 at a 6.8 mm plate and can", g13 >= 0.15, f"{g13:.2f} mm gap")
    g24 = rect_gap(box["C2"], box["C4"])
    row("C2 to C4 at a 6.8 mm plate and can", g24 >= 0.15, f"{g24:.2f} mm gap")
    for c, x in (("C3", "X1"), ("C4", "X2")):
        s = (at(x)[0] - 1.27, at(x)[1] - SOCKET_HALF, at(x)[0] + 1.27, at(x)[1] + SOCKET_HALF)
        g = rect_gap(box[c], s)
        row(f"{c} to {x} body at a 6.8 mm plate", g >= 0.15, f"{g:.2f} mm gap")

    # the Matrix beside the board (release f): outline read from BetaFPV's photo, +/-0.3 mm (est), so the gaps carry that and 0.3 mm of print
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "studies", "rev_f"))
    mj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "studies", "rev_f", "matrix_outline.json")))
    th = math.radians(D.MATRIX["arrow_deg"] + 90)
    mx, my = D.MATRIX["centre"]

    def turn(p):
        return (p[0] * math.cos(th) + p[1] * math.sin(th) + mx, p[0] * math.sin(th) - p[1] * math.cos(th) + my)
    mh = [turn(p) for p in mj["holes"]]
    off = max(min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in mh) for a in D.MATRIX["holes"])
    row("Matrix holes in design.py against the photo", off <= 0.3, f"{off:.2f} mm at most (need 0.30)")
    mo = [turn(p) for p in mj["outline"]]
    mi = edge_items(board)
    mg = min(math.hypot(q[0] - p[0], q[1] - p[1]) for p in mo for q in (nearest_on(it, p) for it in mi))
    bp = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(bp, False)
    inside = sum(bp.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(OX + p[0]), pcbnew.FromMM(OY + p[1]))) for p in mo)
    row("Matrix outline beside the board", mg >= 0.6 and inside == 0, f"{mg:.2f} mm gap, {inside} outline points over the board (need 0.60)")
    for nm, ph, wp in (("BAT+", (-4.39, -10.44), "WP3"), ("BAT-", (-4.39, -8.16), "WP4")):
        a = turn(ph)
        d = math.hypot(a[0] - at(wp)[0], a[1] - at(wp)[1])
        row(f"{nm} hole of the Matrix to {wp}, 3 mm height step", math.hypot(d, 3.0) <= 9.0, f"{d:.1f} mm in plan, {math.hypot(d, 3.0):.1f} mm (need 9.0 for the 10 mm lead)")

    # the two battery leads must not cross, and BAT+ must land on the pad that carries it
    pa, pb = turn((-4.39, -10.44)), turn((-4.39, -8.16))
    wa, wb = at("WP3"), at("WP4")

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    crosses = side(pa, wa, pb) * side(pa, wa, wb) < 0 and side(pb, wb, pa) * side(pb, wb, wa) < 0
    sep = min(math.hypot(pa[0] + (wa[0] - pa[0]) * i / 50 - pb[0] - (wb[0] - pb[0]) * k / 50,
                         pa[1] + (wa[1] - pa[1]) * i / 50 - pb[1] - (wb[1] - pb[1]) * k / 50) for i in range(51) for k in range(51))
    row("Battery leads do not cross", not crosses and sep >= 1.8, f"{'cross' if crosses else 'clear'}, {sep:.2f} mm apart at least (need 1.80)")

    # tail posts
    pads = [(pcbnew.ToMM(p.GetBoundingBox().GetLeft()) - OX, pcbnew.ToMM(p.GetBoundingBox().GetTop()) - OY,
             pcbnew.ToMM(p.GetBoundingBox().GetRight()) - OX, pcbnew.ToMM(p.GetBoundingBox().GetBottom()) - OY, r)
            for r in ("J6", "J5", "J3", "X1", "X2") for p in fp[r].Pads()]
    for h, sgn in (("H5", -1), ("H6", 1)):
        x, y = at(h)
        xiao = abs(x) - POST_D / 2 - XIAO_HALF_W
        row(f"{h} post, 3.0 mm, to the XIAO edge", xiao >= 0.1, f"{xiao:.2f} mm")
        near = min(max(math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - e)) - POST_D / 2, -9) for a, b, c, e, _r in pads)
        row(f"{h} post, 3.0 mm, to the nearest J or X pad", near >= 0.1, f"{near:.2f} mm")

    # outline against the rear duct walls, and the web beside each tail hole
    poly = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(poly, False)
    ring = poly.Outline(0)
    pts = [(pcbnew.ToMM(ring.CPoint(i).x) - OX, pcbnew.ToMM(ring.CPoint(i).y) - OY) for i in range(ring.PointCount())]
    gaps = duct_gaps(board, pts)
    for name, (g, where, corner) in gaps.items():
        row(f"Outline to the duct walls, {name}", g >= DUCT_MARGIN,
            f"{g:.3f} mm at ({where[0]:.2f}, {where[1]:.2f}) (need {DUCT_MARGIN}; polygon vertices alone {corner:.3f})")

    def seg_d(px, py, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0 if l2 == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l2))
        return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)
    for h in ("H5", "H6"):
        x, y = at(h)
        web = min(seg_d(x, y, pts[i], pts[i - 1]) for i in range(len(pts))) - D.HOLES[h][2] / 2
        row(f"{h} web to the board edge", web >= HOLE_WEB - 0.005, f"{web:.2f} mm (need {HOLE_WEB})")

    # the four range-sensor wire pads
    rp = {r: next(iter(fp[r].Pads())) for r in ("WP11", "WP12", "WP13", "WP14")}

    def pad_box(pd):
        bb = pd.GetBoundingBox()
        return (pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY, pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)
    sizes = {(round(pcbnew.ToMM(p.GetDrillSize().x), 2), round(pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).x), 2)) for p in rp.values()}
    row("Range pads 0.7 mm drill, 1.4 mm pad", sizes == {(0.7, 1.4)}, f"{sorted(sizes)}")
    row("WP11 (GND) is the square pad", rp["WP11"].GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_RECTANGLE
        and all(rp[r].GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE for r in ("WP12", "WP13", "WP14")), "WP11 square, others round")
    f21 = next(p for p in fp["F2"].Pads() if p.GetNumber() == "1")
    g_f = min(rect_gap(pad_box(p), pad_box(f21)) for p in rp.values())
    row("Range pads to F2.1", g_f >= 0.75, f"{g_f:.2f} mm")
    names = ("WP11", "WP12", "WP13", "WP14")
    g_p = min(pcbnew.ToMM(abs(rp[b].GetPosition().y - rp[a].GetPosition().y)) - 1.4 for a, b in zip(names, names[1:]))
    row("Between range pads", g_p >= 0.59, f"{g_p:.2f} mm")
    g_e = min(seg_d(x, y, pts[i], pts[i - 1]) for r in names for x, y in [((pcbnew.ToMM(rp[r].GetPosition().x) - OX) + 0.7, pcbnew.ToMM(rp[r].GetPosition().y) - OY)] for i in range(len(pts)))
    row("Range pads to the board edge", g_e >= 0.295, f"{g_e:.2f} mm")

    # plugs side by side
    xs = sorted(at(r)[0] for r in ("J6", "J5", "J3"))
    gap = min(b - a for a, b in zip(xs, xs[1:])) - PLUG_W
    row("7.0 mm SH plugs side by side", gap >= 0.5, f"{gap:.2f} mm between plugs")
    edge = min(seg_d(x + sg * PLUG_W / 2, at("J5")[1], pts[i], pts[i - 1]) for x, sg in ((xs[0], -1), (xs[-1], 1)) for i in range(len(pts)))
    row("Outer plugs inside the board edge", edge >= 0.3, f"{edge:.2f} mm")

    # every via against every SMD pad on its layer
    worst, where = 9.0, ""
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            bb = p.GetBoundingBox()
            x0, y0, x1, y1 = [pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]
            circle = p.GetShape(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu) == pcbnew.PAD_SHAPE_CIRCLE
            for v in vias:
                vx, vy = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
                r = pcbnew.ToMM(v.GetWidth(pcbnew.F_Cu)) / 2
                if circle:
                    d = math.hypot(vx - (x0 + x1) / 2, vy - (y0 + y1) / 2) - (x1 - x0) / 2 - r
                else:
                    d = math.hypot(max(x0 - vx, 0, vx - x1), max(y0 - vy, 0, vy - y1)) - r
                if d < worst:
                    worst, where = d, f"{f.GetReference()}.{p.GetNumber() or 'tab'}"
    row("Every via to every SMD pad", worst >= VIA_PAD, f"{worst:.3f} mm at {where} (need {VIA_PAD})")

    # silk that must be readable with the XIAO fitted, or before it goes in
    texts = {t.GetText(): t for t in board.GetDrawings() if isinstance(t, pcbnew.PCB_TEXT) and t.GetLayer() == pcbnew.F_SilkS}

    def outside_xiao(t):
        bb = t.GetBoundingBox()
        a = (pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY, pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)
        return rect_gap(a, XIAO)
    for name in ("MAIX", "FLOW", "FC", "USB"):
        g = outside_xiao(texts[name]) if name in texts else -1
        row(f"{name} label clear of the fitted XIAO", g > 0, f"{g:.2f} mm")
    arrow = [d for d in board.GetDrawings() if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == pcbnew.F_SilkS]
    ax = [min(pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetEnd().x)) - OX for d in arrow]
    row("USB arrow on bare board outside the XIAO", len(arrow) == 3 and min(ax) > XIAO[2], f"{len(arrow)} strokes, nearest X {min(ax) if ax else 0:.2f}")

    # fiducials
    fids = [r for r in fp if r.startswith("FID")]
    ok = len(fids) == 3
    area = 0.0
    if ok:
        a, b, c = [at(r) for r in fids]
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
    row("Three top fiducials, not in a line", ok and area > 50, f"{len(fids)} fiducials, triangle {area:.0f} mm2")

    # land patterns
    def size(ref, num):
        for p in fp[ref].Pads():
            if p.GetNumber() == num:
                s = p.GetSize(pcbnew.F_Cu)
                return round(pcbnew.ToMM(s.x), 3), round(pcbnew.ToMM(s.y), 3)
    for r in ("Q10", "Q11", "Q12"):
        got = {}
        for p in fp[r].Pads():
            q = p.GetFPRelativePosition()
            got[p.GetNumber()] = (round(pcbnew.ToMM(q.x), 3), round(pcbnew.ToMM(q.y), 3)) + size(r, p.GetNumber())
        want = {"1": (-0.938, -0.95), "2": (-0.938, 0.95), "3": (0.938, 0.0)}
        ok = set(got) == set(want) and all(max(abs(got[k][0] - want[k][0]), abs(got[k][1] - want[k][1])) < 0.002
                                           and got[k][2:] == (1.475, 0.6) for k in want)
        row(f"{r} SOT-23 land, pads 1.475 x 0.6 at -0.9375, 0.9375", ok, f"{len(got)} pads")
    # Q10 stands beside the 5 V strip at the board edge: body 3.04 x 1.4 mm maximum (SOT-23), lying along X
    qx, qy = at("Q10")
    qb = (qx - 1.52, qy - 0.7, qx + 1.52, qy + 0.7)
    cs = [(qb[0], qb[1]), (qb[2], qb[1]), (qb[2], qb[3]), (qb[0], qb[3])]
    ge = min(seg_d(x, y, pts[i], pts[i - 1]) for x, y in cs for i in range(len(pts)))
    row("Q10 body to the board edge", ge >= 0.40, f"{ge:.2f} mm (need 0.40)")
    gc = rect_gap(qb, box["C3"])
    row("Q10 body to C3 at a 6.8 mm plate", gc >= 0.15, f"{gc:.2f} mm gap")
    gs = rect_gap(qb, (at("X1")[0] - 1.27, at("X1")[1] - SOCKET_HALF, at("X1")[0] + 1.27, at("X1")[1] + SOCKET_HALF))
    row("Q10 body to the X1 body", gs >= 0.15, f"{gs:.2f} mm gap")
    for r in ("J3", "J5", "J6"):
        tabs = [p for p in fp[r].Pads() if not p.GetNumber()]
        sz = {(round(pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).x), 3), round(pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).y), 3)) for p in tabs}
        ys = {round(pcbnew.ToMM(p.GetPosition().y) - OY - at(r)[1], 3) for p in tabs}
        row(f"{r} retention pads 1.2 x 2.0 at Y 2.0", len(tabs) == 2 and sz == {(1.2, 2.0)} and ys == {2.0}, f"{sorted(sz)} at Y {sorted(ys)}")
    with open(sys.argv[2], "w") as f:
        f.write("# Mechanical checks\n\nDesign checks from the board file. Nothing is built.\n\n| Check | Result | Value |\n|---|---|---|\n")
        for r in rows:
            f.write("| " + " | ".join(r) + " |\n")
        f.write("\n## Frame requirement, not checked from the board file\n\n"
                "The H5 and H6 posts must be non-conductive, and must be checked against the J6 and J3 solder fillets on the printed part.\n")
    print(f"RESULT: {len(rows) - fails} of {len(rows)} pass")
    for r in rows:
        if r[1] == "FAIL":
            print("  ", r)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
