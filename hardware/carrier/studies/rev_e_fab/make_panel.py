#!/usr/bin/env python3
"""Study only: a 1-up JLC assembly panel around the unchanged carrier board, built on a scratch copy.

    make_panel.py <scratch board in> <panel board out>
    make_panel.py --check <panel board> <report out>

Panel: 70.0 x 81.8 mm. 5 mm rails at the fork end (Y -20 to -15) and the tail end (Y 56.8 to 61.8), V-scored to the board
along Y -15.0 and Y 56.8. Side frames X +/-17 to +/-35, separated from the board by routed gaps, no tabs anywhere.
Board coordinates as design.py (origin at the Matrix hole centre, +Y to the tail), KiCad origin offset (150, 80).
"""
import math
import os
import sys

import pcbnew

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import design as D  # noqa: E402

OX, OY = 150.0, 80.0
PX0, PX1, PY0, PY1 = -35.0, 35.0, -20.0, 61.8      # panel outline
VY = (-15.0, 56.8)                                   # V-score lines
FRAME_X = 17.0                                       # side-frame inner edge, |X|
TOOL_D = 2.0
TOOLING = [(-31.5, -17.5), (31.5, -17.5), (-31.5, 59.3), (31.5, 59.3)]
FIDS = [(-25.0, -16.15), (25.0, -16.15), (-25.0, 57.95)]   # 3.85 mm from the panel edge (JLC)


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))


def seg(b, a, c, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*c))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(w)); b.Add(s)


def arc(b, a, m, c, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*a), P(*m), P(*c))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(w)); b.Add(s)


def closed_chain(b, pts):
    """Closed outline through (x, y, r) points; r = 0 is a sharp corner, else a tangent arc as in gen_pcb.outline()."""
    k = len(pts); ends = []
    for i in range(k):
        x, y, r = pts[i]
        if r == 0:
            ends.append(((x, y), (x, y))); continue
        px, py, _ = pts[i - 1]; nx, ny, _ = pts[(i + 1) % k]
        u = (px - x, py - y); v = (nx - x, ny - y)
        lu, lv = math.hypot(*u), math.hypot(*v); u = (u[0] / lu, u[1] / lu); v = (v[0] / lv, v[1] / lv)
        ang = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); t = r / math.tan(ang / 2)
        a = (x + u[0] * t, y + u[1] * t); c = (x + v[0] * t, y + v[1] * t)
        bis = (u[0] + v[0], u[1] + v[1]); lb = math.hypot(*bis); bis = (bis[0] / lb, bis[1] / lb)
        d = r / math.sin(ang / 2); cc = (x + bis[0] * d, y + bis[1] * d); m = (cc[0] - bis[0] * r, cc[1] - bis[1] * r)
        arc(b, a, m, c); ends.append((a, c))
    for i in range(k):
        s, e = ends[i][1], ends[(i + 1) % k][0]
        if math.hypot(s[0] - e[0], s[1] - e[1]) > 1e-6:
            seg(b, s, e)


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    # drop the board's own outer outline (keep the H1 to H4 slot outlines, which sit within 2.5 mm of their centres)
    for d in list(b.GetDrawings()):
        if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == pcbnew.Edge_Cuts:
            c = d.GetStart(); x, y = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
            if min(math.hypot(x - sx, y - sy) for sx, sy in D.SLOTS.values()) > 2.5:
                b.Remove(d)
    r = {(p[0], p[1]): p[2] for p in D.OUTLINE}
    # panel outline
    closed_chain(b, [(PX0, PY0, 0), (PX1, PY0, 0), (PX1, PY1, 0), (PX0, PY1, 0)])
    # routed gap, left and right: board side follows the released outline, V-score ends square
    for s in (-1, 1):
        chain = [(s * FRAME_X, VY[1], 0), (s * 12.5, VY[1], 0), (s * 12.5, 46.8, r[(s * 12.5, 46.8)]),
                 (s * 12.0, 46.0, r[(s * 12.0, 46.0)]), (s * 12.0, 30.0, r[(s * 12.0, 30.0)]),
                 (s * 15.0, 27.0, r[(s * 15.0, 27.0)]), (s * 15.0, VY[0], 0), (s * FRAME_X, VY[0], 0)]
        closed_chain(b, chain)
    # fork slot, open to the fork-end V-score
    closed_chain(b, [(-10.5, VY[0], 0), (-10.5, 10.5, r[(-10.5, 10.5)]), (10.5, 10.5, r[(10.5, 10.5)]), (10.5, VY[0], 0)])
    # V-score lines and notes on User.Comments
    for y in VY:
        seg(b, (PX0, y), (PX1, y), pcbnew.Cmts_User, 0.15)
        t = pcbnew.PCB_TEXT(b); t.SetText(f"V-CUT Y {y:+.1f}"); t.SetPosition(P(-26.0, y - 1.2 if y > 0 else y + 1.2))
        t.SetLayer(pcbnew.Cmts_User); t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0))); b.Add(t)
    # tooling holes and rail fiducials
    lib = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "carrier.pretty")
    for i, (x, y) in enumerate(TOOLING):
        fp = pcbnew.FOOTPRINT(b); fp.SetReference(""); fp.SetPosition(P(x, y))
        pd = pcbnew.PAD(fp); pd.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); pd.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pd.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(TOOL_D), pcbnew.FromMM(TOOL_D)))
        pd.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(TOOL_D), pcbnew.FromMM(TOOL_D)))
        pd.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        fp.Add(pd); pd.SetPosition(P(x, y)); b.Add(fp)
    for i, (x, y) in enumerate(FIDS):
        fp = pcbnew.FOOTPRINT(b.FindFootprintByReference("FID1")); fp.SetReference(f"PFID{i + 1}")
        fp.SetPosition(P(x, y)); b.Add(fp)
    b.Save(sys.argv[2])


def check(panel, report):
    """Checks on the saved panel file, in a fresh process (pcbnew crashes when a modified board is measured in place)."""
    b = pcbnew.LoadBoard(panel)
    rows = []
    def copper_items(layer):
        out = []
        for f in b.GetFootprints():
            for pd in f.Pads():
                if pd.IsOnLayer(layer) and pd.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                    out.append((f.GetReference(), pd.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE)))
        for t in b.GetTracks():
            if t.IsOnLayer(layer):
                ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                out.append(("track " + t.GetNetname(), ps))
        for z in b.Zones():
            if z.HasFilledPolysForLayer(layer):
                out.append(("zone " + z.GetNetname(), z.GetFilledPolysList(layer)))
        return out
    for layer, ln in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")):
        for vy in VY:
            best = (99.0, "")
            for name, ps in copper_items(layer):
                for i in range(ps.OutlineCount()):
                    o = ps.Outline(i)
                    for k in range(o.PointCount()):
                        dy = abs(pcbnew.ToMM(o.CPoint(k).y) - OY - vy)
                        if dy < best[0]:
                            best = (dy, name)
            rows.append((f"{ln} copper to the V-score at Y {vy:+.1f}", f"{best[0]:.2f} mm ({best[1]})", "0.40 mm (JLC), 1.0 recommended"))
    for ref in ("J3", "J5", "J6"):
        f = next(x for x in b.GetFootprints() if x.GetReference() == ref)
        for lay, nm in ((pcbnew.F_Fab, "body (F.Fab)"), (pcbnew.F_CrtYd, "courtyard")):
            ys = [pcbnew.ToMM(g.GetBoundingBox().GetBottom()) - OY for g in f.GraphicalItems() if g.GetLayer() == lay]
            rows.append((f"{ref} {nm} to the V-score at Y 56.8", f"{56.8 - max(ys):.2f} mm", "1.0 general, 2.0 for stress-sensitive parts (JLC)"))
            if lay == pcbnew.F_Fab:
                fab = max(ys)
        pads = [pcbnew.ToMM(p.GetBoundingBox().GetBottom()) - OY for p in f.Pads()]
        rows.append((f"{ref} pads to the V-score at Y 56.8", f"{56.8 - max(pads):.2f} mm", "1.0 general"))
        rows.append((f"{ref} body to the gripped panel edge Y 61.8", f"{61.8 - fab:.2f} mm", "2.5 mm body to edge (JLC assembly terms)"))
    for x, y in FIDS:
        rows.append((f"Rail fiducial ({x}, {y}) centre to the panel edge", f"{min(y - PY0, PY1 - y):.2f} mm", "3.85 mm (JLC)"))
        rows.append((f"Rail fiducial ({x}, {y}) copper to the nearest V-score", f"{min(abs(y - v) for v in VY) - 0.5:.2f} mm", "0.40 mm"))
    bb = b.GetBoardEdgesBoundingBox()
    rows.append(("Panel size", f"{pcbnew.ToMM(bb.GetWidth()):.1f} x {pcbnew.ToMM(bb.GetHeight()):.1f} mm", "V-cut needs 70 x 70 or more (JLC)"))
    with open(report, "w") as f:
        f.write("| Check | Value | Rule |\n|---|---|---|\n")
        for r_ in rows:
            f.write("| " + " | ".join(r_) + " |\n")
    for r_ in rows:
        print(" | ".join(r_))


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(sys.argv[2], sys.argv[3])
    else:
        main()
