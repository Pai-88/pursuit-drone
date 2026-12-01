#!/usr/bin/env python3
"""Study only: is there a top-side site for a 4.2 x 4.4 mm courtyard (DOY150N02, TDFN3333-8, plus margin) anywhere on
the board with Y >= 15.0, clear of every courtyard, pad, hole and fiducial, and 1.0 mm inside the outline?

    fet_site.py <scratch board> <report.md>

Grid 0.1 mm over the whole board, both orientations (the footprint is square, so one). Reports every clear site and the
distance from each to the nearest pack - pad (WP2 at (-7.9, 16.3), WP5 at (7.9, 16.3)).
"""
import math
import sys

import pcbnew

OX, OY = 150.0, 80.0
W, H = 4.2, 4.4          # TDFN3333 land 3.5 x 3.6 (calc from the datasheet outline), 0.3 to 0.4 courtyard margin
EDGE = 1.0               # PACK copper keeps 1.0 mm from the edge (constraints.md)
mm = pcbnew.ToMM


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    boxes = []
    for f in b.GetFootprints():
        cy = f.GetCourtyard(pcbnew.F_CrtYd)
        if cy.OutlineCount():
            r = cy.BBox(); boxes.append((mm(r.GetLeft()) - OX, mm(r.GetTop()) - OY, mm(r.GetRight()) - OX, mm(r.GetBottom()) - OY, f.GetReference()))
        for pd in f.Pads():
            if pd.IsOnLayer(pcbnew.F_Cu) or pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                r = pd.GetBoundingBox(); m = 0.2
                boxes.append((mm(r.GetLeft()) - OX - m, mm(r.GetTop()) - OY - m, mm(r.GetRight()) - OX + m, mm(r.GetBottom()) - OY + m, f.GetReference() + " pad"))
    edge = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edge, False)
    o = edge.Outline(0)
    poly = [(mm(o.CPoint(k).x) - OX, mm(o.CPoint(k).y) - OY) for k in range(o.PointCount())]

    def inside(px, py):
        c = False
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i - 1], poly[i]
            if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def seg_d(px, py, a, c):
        dx, dy = c[0] - a[0], c[1] - a[1]; l2 = dx * dx + dy * dy
        t = 0 if l2 == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l2))
        return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)

    def ok(x0, y0):
        x1, y1 = x0 + W, y0 + H
        if y0 < 15.0:
            return False
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            if not inside(cx, cy) or min(seg_d(cx, cy, poly[i - 1], poly[i]) for i in range(len(poly))) < EDGE:
                return False
        for a, c, d, e, _r in boxes:
            if x0 < d and a < x1 and y0 < e and c < y1:
                return False
        return True
    sites = []
    x = -15.0
    while x <= 15.0:
        y = 15.0
        while y <= 57.0:
            if ok(x, y):
                sites.append((round(x, 1), round(y, 1)))
            y += 0.1
        x += 0.1
    lines = [f"Clear 4.2 x 4.4 mm sites (lower-left corner), grid 0.1 mm: {len(sites)}"]
    for pad, (px, py) in (("WP2 (1-)", (-7.9, 16.3)), ("WP5 (2-)", (7.9, 16.3))):
        if sites:
            best = min(sites, key=lambda s: math.hypot(s[0] + W / 2 - px, s[1] + H / 2 - py))
            d = math.hypot(best[0] + W / 2 - px, best[1] + H / 2 - py)
            lines.append(f"Nearest clear site to {pad}: centre ({best[0] + W / 2:.1f}, {best[1] + H / 2:.1f}), {d:.1f} mm from the pad centre")
    ys = sorted({s[1] for s in sites})
    if ys:
        lines.append(f"Clear sites span Y {ys[0]:.1f} to {ys[-1] + H:.1f}")
    open(sys.argv[2], "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
