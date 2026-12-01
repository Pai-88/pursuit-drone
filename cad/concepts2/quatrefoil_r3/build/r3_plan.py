# Quatrefoil r3 plan outlines. The rim (top-view outline) is the approved one and is not changed.
import json, math, sys
from shapely.geometry import Point, Polygon, box, LineString, MultiPoint
from shapely.ops import unary_union
from r3_layout import *
Q = 64
XY = [(m[0], m[1]) for m in MOTORS]
rings = unary_union([Point(m).buffer(RW, Q) for m in XY])
def closing(g, r): return g.buffer(r, Q).buffer(-r, Q)
def opening(g, r): return g.buffer(-r, Q).buffer(r, Q)
def big(g): return max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
sides = closing(rings, 64.0)
head = box(50.0, -18.6, XN - 7.0, 18.6).buffer(7.0, Q)
tailb = box(XT + 8.0, -3.2, -30.0, 3.2).buffer(8.0, Q)
WALL = closing(unary_union([sides, head, Point(XT + 23.0, 0).buffer(23.0, Q)]), 11.0)
RIM = WALL.buffer(FLARE, Q)
def wall_flush():
    """Wall that meets the rim across the nose and the arm ends and leaves it gradually, so the flare runs out with no step."""
    import numpy as np
    from shapely.geometry.polygon import orient
    def ss(t):
        t = np.clip(t, 0.0, 1.0); return t * t * t * (t * (6 * t - 15) + 10)
    c = np.array(orient(RIM, 1.0).segmentize(0.2).exterior.coords)[:-1]
    t = np.roll(c, -1, axis=0) - np.roll(c, 1, axis=0); t = t / np.linalg.norm(t, axis=1, keepdims=True)
    n = np.c_[-t[:, 1], t[:, 0]]                                     # inward on a counter-clockwise ring
    x, ay = c[:, 0], np.abs(c[:, 1])
    fn = ss((x - 50.0) / 10.0) * ss((30.0 - ay) / 15.0)              # across the nose
    fa = ss((ay - 45.0) / 8.0) * ss((21.0 - np.abs(x)) / 14.0)       # across each arm end
    f = np.maximum(fn, fa)
    q = Polygon(c + n * (FLARE * (1.0 - f) + 0.002)[:, None]).buffer(0)
    w = unary_union([WALL, big(q)]).intersection(RIM.buffer(-0.002, Q))
    return big(opening(big(closing(big(w), 1.0)), 0.8))
WALL2 = wall_flush()
wells = unary_union([Point(m).buffer(RS + 0.95, Q) for m in XY])
def hatch():
    want = unary_union([box(XR - 2.2, -12.5, XF + 1.2, 12.5), Point(0, 0).buffer(28.0, Q)])
    g = want.intersection(RIM.buffer(-2.6, Q))
    g = unary_union([g, box(-7.6, -90, 7.6, 90).intersection(RIM.buffer(0.5, Q))]).difference(wells)
    return big(opening(closing(big(g), 5.0), 1.6))
HATCH = hatch()
BOSS = [(sx * 19.6, sy * 19.6) for sx in (1, -1) for sy in (1, -1)]     # tray screw bosses on the inboard duct walls
def tray():
    w2 = WALL2.buffer(-1.0, Q)
    keep = unary_union([box(XR - 1.5, -12.4, XN - 0.4, 12.4), box(-15.4, -58.0, 15.4, 58.7), Point(0, 0).buffer(19.6, Q), box(56.0, -21.6, XN - 0.4, 18.4),
                        box(FLOW['x0'] - 0.6, -8.0, FLOW['x1'] + 0.6, 8.0)] + [Point(p).buffer(3.0, Q) for p in BOSS] + [LineString([(p[0] * 0.6, p[1] * 0.6), p]).buffer(2.8, Q) for p in BOSS])
    g = big(keep.intersection(w2).difference(unary_union([Point(m).buffer(RW + 0.2, Q) for m in XY])))
    return big(opening(closing(g, 1.5), 0.9))
TRAY = tray()
BARS = [XR + 0.3, -50.0, -29.0, 31.0, 43.0, XF + 0.1]
def bar_widths():
    out = []
    for xs in BARS:
        hw = 12.4
        for x in (xs - 0.9, xs + 0.9):
            s = TRAY.intersection(LineString([(x, -40), (x, 40)])).bounds; hw = min(hw, abs(s[1]), abs(s[3]))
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
    c = list(g.segmentize(0.45).exterior.coords)[:-1]; n = len(c)
    def turn(i):
        a, b, d = c[i - 1], c[i], c[(i + 1) % n]
        return abs(math.atan2((b[0]-a[0])*(d[1]-b[1])-(b[1]-a[1])*(d[0]-b[0]), (b[0]-a[0])*(d[0]-b[0])+(b[1]-a[1])*(d[1]-b[1])))
    s = max(range(n), key=turn); c = c[s:] + c[:s] + [c[s]]
    out, i, N = [], 0, len(c) - 1
    def fits(i, j):
        if j == i + 1: return ('L', None)
        m = (i + j) // 2; q = circle3(c[i], c[m], c[j])
        lx, ly = c[j][0] - c[i][0], c[j][1] - c[i][1]; h = math.hypot(lx, ly)
        if h > 1e-6 and max(abs((c[k][0]-c[i][0])*ly-(c[k][1]-c[i][1])*lx)/h for k in range(i, j+1)) < tol: return ('L', None)
        if q is None or q[2] > 4000: return None
        if max(abs(math.hypot(c[k][0]-q[0], c[k][1]-q[1]) - q[2]) for k in range(i, j+1)) > tol: return None
        return ('A', c[m])
    while i < N:
        j, best, step = i + 1, ('L', None), 1
        while i + step <= N:
            f = fits(i, i + step)
            if f is None: break
            j, best = i + step, f; step += 1 if step < 8 else 4
        while j + 1 <= N:
            f = fits(i, j + 1)
            if f is None: break
            j, best = j + 1, f
        r3 = lambda q: [round(q[0], 4), round(q[1], 4)]
        out.append([r3(c[i]), r3(best[1]) if best[0] == 'A' else None, r3(c[j])]); i = j
    for k in range(len(out)): out[k][2] = out[(k + 1) % len(out)][0]
    return out
if __name__ == '__main__':
    sys.path.insert(0, ROOT + 'cad/concepts2/build')
    import planforms as r1
    print('rim against the approved outline: difference', round(RIM.symmetric_difference(r1.OUT['quatrefoil'].buffer(r1.FLARE, r1.Q)).area, 3), 'mm2 of', round(RIM.area))
    data = dict(wall=arcs(WALL), rim=arcs(RIM), inner=arcs(WALL.buffer(-WT, Q)), wall2=arcs(WALL2), wall2p=arcs(WALL2.buffer(0.02, Q)), ring=arcs(RIM.buffer(3.0, Q)), inner2=arcs(WALL2.buffer(-WT, Q)), rim_in=arcs(WALL.buffer(FLARE - WT, Q)),
                hatch=arcs(HATCH), hatch_gap=arcs(HATCH.buffer(0.15, Q)), hatch_seat=arcs(HATCH.buffer(-1.2, Q)), hatch_out=arcs(HATCH.buffer(1.1, Q)),
                tray=arcs(TRAY), floor_cfd=arcs(TRAY.buffer(0.3, Q)), tray_in=arcs(TRAY.buffer(-0.9, Q)), tray_grow=arcs(TRAY.buffer(-0.87, Q)), bars=bar_widths())
    json.dump(data, open('outlines.json', 'w'))
    print({k: len(v) for k, v in data.items()})
    pk = box(XR, -PW, XF, PW); bd = Polygon([b2f(*p) for p in CARRIER['outline']])
    print('pack drops through hatch', HATCH.contains(pk), '| carrier inside wall', WALL.buffer(-WT, Q).contains(bd), '| carrier to duct wall', round(min(bd.distance(Point(m).buffer(RW, Q)) for m in XY), 3),
          '| carrier end to inner wall', round(bd.distance(WALL2.buffer(-WT, Q).exterior), 2))
    mc = box(-MAI['x'], MAI['y0'], MAI['x'], MAI['y1'])
    print('MaixCAM to duct walls', round(min(mc.distance(Point(m).buffer(RW, Q)) for m in XY), 2), 'to inner wall', round(mc.distance(WALL2.buffer(-WT, Q).exterior), 2))
    print('bars', data['bars'])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, a = plt.subplots(figsize=(8, 7.5))
    for g, c, lw in ((RIM, 'k', 1.3), (WALL2, '0.5', .8), (HATCH, 'tab:orange', .9), (TRAY, 'tab:green', .8)):
        x, y = g.exterior.xy; a.plot(x, y, c, lw=lw)
    a.plot(*bd.exterior.xy, 'g', lw=.8); a.plot(*pk.exterior.xy, 'r', lw=.8); a.plot(*mc.exterior.xy, 'm', lw=.8); a.plot(*box(FLOW['x0'], -FLOW['hw'], FLOW['x1'], FLOW['hw']).exterior.xy, 'b', lw=.7)
    a.plot(*box(XCAM, CAM_Y - 8, XCAM + 14.5, CAM_Y + 8).exterior.xy, 'c', lw=.7); a.plot(*box(TOF_X, TOF_Y - 10, TOF_X + 2.5, TOF_Y + 10).exterior.xy, 'b', lw=.7)
    a.plot([WIRE[0][0], WIRE[1][0]], [WIRE[0][1], WIRE[1][1]], 'r', lw=2)
    for m in XY: a.add_patch(plt.Circle(m, RI, fill=False, color='tab:blue', lw=.6))
    a.set_aspect('equal'); plt.tight_layout(); plt.savefig(sys.argv[1], dpi=80)
