#!/usr/bin/env python3
"""Study only: where can a 1.2 mm tie hole sit beside each fuse with 1.0 mm to VBAT and PACK pads and tracks?

    tie_search.py <scratch board> <report.md>

Grid 0.05 mm over X 11.5 to 15 (both sides), Y 15 to 31. A site passes when: web to the outline >= WEB; VBAT or PACK pad
or track copper >= 1.0 mm (zones refill around a moved hole, so they are not obstacles); other pad and track copper
>= 0.5 mm; fiducial centre >= 1.6 mm (mask opening 1.0 + 0.6); other NPTH edge >= 0.8 mm; Y >= 15.0.
Pad shapes are KiCad's own effective polygons (rounded corners included).
"""
import math
import sys

import pcbnew

OX, OY = 150.0, 80.0
R = 0.6
mm = pcbnew.ToMM


def rings(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append([(mm(o.CPoint(k).x) - OX, mm(o.CPoint(k).y) - OY) for k in range(o.PointCount())])
    return out


def seg_d(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0 if l2 == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l2))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def ring_d(px, py, rs):
    return min(seg_d(px, py, r[i], r[i - 1]) for r in rs for i in range(len(r)))


def inside(px, py, r):
    c = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i - 1], r[i]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            c = not c
    return c


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    WEB = 0.8
    edge = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edge, False)
    outline = rings(edge)[0]
    power, other, fids, holes = [], [], [], {}
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref.startswith("FID"):
            p = f.GetPosition(); fids.append((mm(p.x) - OX, mm(p.y) - OY)); continue
        for pd in f.Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                p = pd.GetPosition(); holes[ref] = (mm(p.x) - OX, mm(p.y) - OY, mm(pd.GetDrillSize().x) / 2); continue
            for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
                if pd.IsOnLayer(lay):
                    rs = rings(pd.GetEffectivePolygon(lay, pcbnew.ERROR_INSIDE))
                    (power if pd.GetNetname() in ("/VBAT", "/PACK1", "/PACK2") else other).append((f"{ref}.{pd.GetNumber()}", rs))
    for t in b.GetTracks():
        for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
            if t.IsOnLayer(lay):
                ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, lay, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                (power if t.GetNetname() in ("/VBAT", "/PACK1", "/PACK2") else other).append(("track " + t.GetNetname(), rings(ps)))

    def site(x, y, skip=()):
        if y < 15.0 or not inside(x, y, outline):
            return None
        web = ring_d(x, y, [outline]) - R
        if web < WEB:
            return None
        pw = min(ring_d(x, y, rs) for _n, rs in power) - R
        if pw < 1.0:
            return None
        ot = min(ring_d(x, y, rs) for _n, rs in other) - R
        if ot < 0.5:
            return None
        if fids and min(math.hypot(x - fx, y - fy) for fx, fy in fids) < 1.6:
            return None
        hs = [math.hypot(x - hx, y - hy) - R - hr for k, (hx, hy, hr) in holes.items() if k not in skip]
        if hs and min(hs) < 0.8:
            return None
        return web, pw, ot

    out = ["| Side | Feasible sites (grid 0.05 mm) | X range | Y range | Best power-copper gap | Web there |", "|---|---|---|---|---|---|"]
    found = {}
    for side, xs in (("-X (F1, T1, T2)", (-15.0, -11.5)), ("+X (F2, T3, T4)", (11.5, 15.0))):
        pts = []
        x = xs[0]
        while x <= xs[1] + 1e-9:
            y = 15.0
            while y <= 31.0 + 1e-9:
                r_ = site(round(x, 3), round(y, 3), skip=("T1", "T2", "T3", "T4"))
                if r_:
                    pts.append((round(x, 3), round(y, 3)) + r_)
                y += 0.05
            x += 0.05
        found[side] = pts
        if pts:
            bx = max(pts, key=lambda p: p[3])
            out.append(f"| {side} | {len(pts)} | {min(p[0] for p in pts):.2f} to {max(p[0] for p in pts):.2f} | "
                       f"{min(p[1] for p in pts):.2f} to {max(p[1] for p in pts):.2f} | {bx[3]:.2f} at ({bx[0]}, {bx[1]}) | {bx[2]:.2f} |")
        else:
            out.append(f"| {side} | 0 | | | | |")
    # the released holes, measured the same way
    out += ["", "| Hole | At | Web | Power copper | Other copper |", "|---|---|---|---|---|"]
    for k in ("T1", "T2", "T3", "T4"):
        x, y, _r = holes[k]
        web = ring_d(x, y, [outline]) - R
        pw = min(ring_d(x, y, rs) for _n, rs in power) - R
        pwn = min(power, key=lambda n: ring_d(x, y, n[1]))[0]
        ot = min(ring_d(x, y, rs) for _n, rs in other) - R
        out.append(f"| {k} | ({x:.2f}, {y:.2f}) | {web:.2f} | {pw:.2f} ({pwn}) | {ot:.2f} |")
    # clusters of feasible sites, listed by Y band
    for side, pts in found.items():
        bands = {}
        for p in pts:
            bands.setdefault(round(p[1] * 2) / 2, []).append(p)
        out.append(f"\nFeasible Y bands, {side}: " + ", ".join(f"Y {k:.1f}: X {min(q[0] for q in v):.2f} to {max(q[0] for q in v):.2f}" for k, v in sorted(bands.items())))
    open(sys.argv[2], "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
