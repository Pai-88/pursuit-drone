# Wall outlines (the vertical outer wall; the rim flares FLARE beyond it) and crown footprints for the three designs.
import json, math, sys
from shapely.geometry import Point, Polygon, box, MultiPoint, LineString
from shapely.ops import unary_union
from shapely import affinity
from layout import *
Q = 64
rings = unary_union([Point(m).buffer(RW, Q) for m in MOTORS])
keep = unary_union([Point(m).buffer(29.95, Q) for m in MOTORS])   # plan keep-out for anything above the lip
def closing(g, r): return g.buffer(r, Q).buffer(-r, Q)
def opening(g, r): return g.buffer(-r, Q).buffer(r, Q)
def lens(x0, x1, w, xmax=None):
    """Plan lens from x0 to x1, half width w at xmax."""
    xm = (x0 + x1) / 2 if xmax is None else xmax
    up = []
    for k in range(81):
        t = k / 80; x = x0 + (x1 - x0) * t
        s = (x - xm) / (x1 - xm) if x > xm else (xm - x) / (xm - x0)
        s = min(abs(s), 1.0); up.append((x, w * max(0.0, 1 - s ** 2.6) ** 0.62))
    return Polygon(up + [(x, -y) for x, y in reversed(up[1:-1])])
XN, XT = XFACE - FLARE + 0.0, XR - 5.4            # wall on the centreline; the nose is trimmed flat at XFACE afterwards
board = Polygon([b2f(*q) for q in CARRIER['outline']])
sides = closing(rings, 64.0)              # four concave arcs, deepest at 58 from the centre; clears the carrier tail
head = box(50.0, -18.6, XN - 7.0, 18.6).buffer(7.0, Q)     # sensor bar: camera and range sensor side by side
tailbox = box(XT + 8.0, -3.2, -30.0, 3.2).buffer(8.0, Q)   # tail end round the rear pack
def ellipse(cx, a, b): return affinity.scale(Point(cx, 0).buffer(1.0, 128), a, b)
def tangent_arc(tip, axis):
    """Large convex arc through the tip on one axis, internally tangent to the two rings on that side."""
    s = 1 if tip > 0 else -1; A = abs(tip) - RW
    c = (A * A - 2 * S * S) / (2 * A - 2 * S)         # centre along the axis, measured toward the tip
    R = abs(tip) - c
    ang = math.atan2(S, S - c)
    pts = []
    for k in range(121):
        th = -ang + 2 * ang * k / 120
        u, v = c + R * math.cos(th), R * math.sin(th)
        pts.append((s * u, v) if axis == 'x' else (v, s * u))
    return pts
def deck():
    arcs_ = tangent_arc(XN, 'x') + tangent_arc(XT, 'x') + tangent_arc(67.65, 'y') + tangent_arc(-67.65, 'y')
    return unary_union([rings, MultiPoint(arcs_).convex_hull]).convex_hull
def quatrefoil():
    tail = Point(XT + 23.0, 0).buffer(23.0, Q)
    return closing(unary_union([sides, head, tail]), 11.0)
def spine():
    side_only = sides.intersection(box(-31, -80, 31, 80))
    up = [(-99.0 + 0.5 * k, 12.6 * max(0.0, 1 - ((-58.0 - (-99.0 + 0.5 * k)) / 41.0) ** 2) ** 0.6) for k in range(83)]
    dart = Polygon(up + [(40.0, 12.6), (40.0, -12.6)] + [(x, -y) for x, y in reversed(up[1:])])
    return closing(unary_union([rings, side_only, head, dart.buffer(0)]), 5.5)
OUT = {'deck': deck(), 'quatrefoil': quatrefoil(), 'spine': spine()}
# Raised crown footprints (at the deck plane). Inboard lips stay clear: r 29.0 from each motor axis.
lips = unary_union([Point(m).buffer(29.3, Q) for m in MOTORS])
xarm = box(XT + 0.4, -11.0, 60.0, 11.0)
yarm = box(-12.6, -57.2, 12.6, 57.2)
hub = Point(0, 0).buffer(21.0, Q)
headc = box(56.0, -18.1, XFACE + 3.0, 18.1)
def crown(name):
    wall = OUT[name].buffer(-0.9, Q)
    if name == 'deck':   g = unary_union([xarm, yarm, hub.buffer(5.0, Q), headc])
    elif name == 'quatrefoil': g = unary_union([xarm, yarm, hub, headc])
    else: g = unary_union([xarm, yarm.intersection(box(-13, -57.2, 13, 57.2)), headc])
    g = g.intersection(wall.union(box(XFACE - 6, -30, XFACE + 6, 30))).difference(lips)
    g = max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
    return opening(closing(g, 6.0 if name != 'spine' else 4.0), 2.5)
RS = 29.4                                  # inlet rim radius: the parting line runs along it
wells = unary_union([Point(m).buffer(RS, Q) for m in MOTORS])
def star(name, grow=0.0):
    g = OUT[name].buffer(FLARE, Q).intersection(box(-130, -90, XFACE, 90)).difference(wells.buffer(-grow, Q))
    g = g.buffer(grow, Q) if grow else g
    g = opening(g, 1.6)
    return max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
def wall2(name):
    g = OUT[name]; rim = g.buffer(FLARE, Q)
    fill = rim.intersection(box(50.0, -21.0, 120.0, 21.0))
    w = closing(unary_union([g, fill]), 10.0).intersection(rim.buffer(-0.002, Q))
    return max(w.geoms, key=lambda q: q.area) if w.geom_type == 'MultiPolygon' else w
def tray(name):
    # flat service floor: carries the carrier posts, sensors and pack cradle; it enters from below
    w2 = wall2(name).buffer(-1.0, Q)
    keep = unary_union([box(XR - 1.5, -12.4, XFACE - 1.6, 12.4), box(-15.4, -57.2, 15.4, 44.0), Point(0, 0).buffer(19.6, Q),
                        box(-1, -1, 1, 1), box(56.0, -17.2, XFACE - 1.6, 17.2)])
    g = keep.intersection(w2).difference(unary_union([Point(m).buffer(RW + 0.25, Q) for m in MOTORS]))
    g = max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
    return opening(closing(g, 1.5), 1.2)
def hatch(name):
    # the one parting line: a long leaf over the packs and leads, with a narrow arm to each side edge so that lifting the
    # cap also opens the XIAO's USB-C end. It stays clear of every inlet rim.
    rim = OUT[name].buffer(FLARE, Q)
    want = unary_union([box(XR - 2.2, -12.5, XF + 1.2, 12.5), Point(0, 0).buffer(28.0, Q)])
    g = want.intersection(rim.buffer(-2.6, Q))
    g = unary_union([g, box(-7.6, -90, 7.6, 90).intersection(rim.buffer(0.5, Q))])
    g = g.difference(unary_union([Point(m).buffer(RS + 0.95, Q) for m in MOTORS]))
    g = max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
    g = opening(closing(g, 5.0), 1.6)
    return max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
HATCH = {n: hatch(n) for n in OUT}
CROWN = {n: crown(n) for n in OUT}
STAR = {n: star(n) for n in OUT}
def pts(g, step=3.2):
    r = g.exterior; n = max(24, int(r.length / step))
    return [(round(p.x, 3), round(p.y, 3)) for p in (r.interpolate(i / n, normalized=True) for i in range(n))]
def bar_widths(name):
    t = tray(name); out = []
    for xs in BARS:
        hw = 12.4
        for x in (xs - 0.9, xs + 0.9):
            s = t.intersection(LineString([(x, -40), (x, 40)])).bounds; hw = min(hw, abs(s[1]), abs(s[3]))
        out.append([xs, round(hw - 0.02, 2)])
    return out
def circle3(a, b, c):
    ax, ay, bx, by, cx, cy = a[0], a[1], b[0], b[1], c[0], c[1]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-7: return None
    ux = ((ax*ax+ay*ay)*(by-cy) + (bx*bx+by*by)*(cy-ay) + (cx*cx+cy*cy)*(ay-by)) / d
    uy = ((ax*ax+ay*ay)*(cx-bx) + (bx*bx+by*by)*(ax-cx) + (cx*cx+cy*cy)*(bx-ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)
def arcs(g, tol=0.012):
    """Closed outline as exact lines and circular arcs: [[x0,y0],[xm,ym],[x1,y1]] (mid None for a line)."""
    c = list(g.segmentize(0.45).exterior.coords)[:-1]    # dense, so a long straight edge can never pass as a shallow arc
    # start at the sharpest change of direction so the first arc does not straddle a junction
    n = len(c)
    def turn(i):
        a, b, d = c[i - 1], c[i], c[(i + 1) % n]
        return abs(math.atan2((b[0]-a[0])*(d[1]-b[1])-(b[1]-a[1])*(d[0]-b[0]), (b[0]-a[0])*(d[0]-b[0])+(b[1]-a[1])*(d[1]-b[1])))
    s = max(range(n), key=turn); c = c[s:] + c[:s] + [c[s]]
    out, i, N = [], 0, len(c) - 1
    def fits(i, j):
        m = (i + j) // 2
        q = circle3(c[i], c[m], c[j]) if j > i + 1 else None
        if j == i + 1: return ('L', None)
        lx, ly = c[j][0] - c[i][0], c[j][1] - c[i][1]; h = math.hypot(lx, ly)
        if h > 1e-6 and max(abs((c[k][0]-c[i][0])*ly-(c[k][1]-c[i][1])*lx)/h for k in range(i, j+1)) < tol: return ('L', None)
        if q is None or q[2] > 4000: return None
        if max(abs(math.hypot(c[k][0]-q[0], c[k][1]-q[1]) - q[2]) for k in range(i, j+1)) > tol: return None
        return ('A', c[m])
    while i < N:
        j, best = i + 1, ('L', None)
        step = 1
        while i + step <= N:
            f = fits(i, i + step)
            if f is None: break
            j, best = i + step, f; step += 1 if step < 8 else 4
        while j + 1 <= N:
            f = fits(i, j + 1)
            if f is None: break
            j, best = j + 1, f
        r3 = lambda q: [round(q[0], 4), round(q[1], 4)]
        out.append([r3(c[i]), r3(best[1]) if best[0] == 'A' else None, r3(c[j])])
        i = j
    for k in range(len(out)): out[k][2] = out[(k + 1) % len(out)][0]
    return out
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 5.4))
    data = {}
    for a, (name, g) in zip(ax, OUT.items()):
        c = CROWN[name]
        data[name] = dict(wall=arcs(g), rim=arcs(g.buffer(FLARE, Q)), inner=arcs(g.buffer(-0.84, Q)), crown=arcs(c), crown_big=arcs(c.buffer(0.15, Q)), star=arcs(STAR[name]), star_big=arcs(STAR[name].buffer(0.15, Q)), hatch=arcs(HATCH[name]), hatch_gap=arcs(HATCH[name].buffer(0.15, Q)), hatch_seat=arcs(HATCH[name].buffer(-1.2, Q)), hatch_out=arcs(HATCH[name].buffer(1.1, Q)), wall2=arcs(wall2(name)), inner2=arcs(wall2(name).buffer(-0.84, Q)), rim_in=arcs(g.buffer(FLARE - 0.84, Q)), tray=arcs(tray(name)), tray_in=arcs(tray(name).buffer(-0.9, Q)), bars=bar_widths(name))
        pk = box(XR, -PW, XF, PW); print(name, 'pack drops through the hatch', HATCH[name].contains(pk), 'hatch area', round(HATCH[name].area), 'bounds', [round(v, 1) for v in HATCH[name].bounds])
        print(name, {k: len(v) for k, v in data[name].items()})
        x, y = g.buffer(FLARE, Q).exterior.xy; a.plot(x, y, 'k', lw=1.4)
        x, y = g.exterior.xy; a.plot(x, y, color='0.6', lw=.8)
        x, y = HATCH[name].exterior.xy; a.fill(x, y, color='tab:orange', alpha=.3)
        for m in MOTORS:
            for r, cc in ((RI, 'tab:blue'), (28.75, 'tab:cyan')):
                a.add_patch(plt.Circle(m, r, fill=False, color=cc, lw=.7))
        x, y = board.exterior.xy; a.plot(x, y, 'g', lw=.8)
        a.add_patch(plt.Rectangle((XR, -PW), XF - XR, 2 * PW, fill=False, color='r', lw=.8))
        a.add_patch(plt.Rectangle((XCAM, CAM_Y - 8), 14.5, 16, fill=False, color='m', lw=.8))
        a.add_patch(plt.Rectangle((XFACE - 3.5, TOF_Y - 7.5), 2.5, 15, fill=False, color='b', lw=.8))
        a.axvline(XFACE, color='0.5', lw=.5)
        a.set_aspect('equal'); a.set_title(f"{name} plan {g.buffer(FLARE).area:.0f} cap {STAR[name].area:.0f} mm2"); a.set_xlim(-95, 85); a.set_ylim(-85, 85)
        pk = box(XR, -PW, XF, PW)
        print(name, 'pack inside crown', c.buffer(0.01).contains(pk.buffer(-0.0)), 'crown to pack side margin', round(c.exterior.distance(pk), 2), 'board inside wall', g.contains(board), 'crown bounds', [round(v,1) for v in c.bounds])
    plt.tight_layout(); plt.savefig(sys.argv[1], dpi=90)
    json.dump(data, open('outlines.json', 'w'))
