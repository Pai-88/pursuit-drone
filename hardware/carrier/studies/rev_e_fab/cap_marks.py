#!/usr/bin/env python3
"""Study only: polarity marks for C1 to C4 (C2161568, no EasyEDA footprint), on a scratch copy.

    cap_marks.py <scratch board in> <scratch board out>

Copies the style of JLC's own footprint for the same F61 case, CAP-SMD_BD6.3-L6.6-W6.6-FD (C133476, C190067): a 6.6 mm
body outline with two 45 deg chamfers on the + pad side, a "+" beside pad 1 and a "-" beside pad 2. Silk lines are broken
around the pads; F.Fab carries the full outline, a band line on the - side and the two signs.
Footprint-local frame: pad 1 (+) at X -2.7, pad 2 at +2.7 (CP_Elec_6.3x5.8_Tight).
"""
import sys

import pcbnew

OX, OY = 150.0, 80.0
H, CH = 3.3, 1.4                 # half body, chamfer leg
GAP_Y = 1.1                      # silk side lines stop at |y| >= 1.1 (pad half-height 0.8 + 0.2 + half line)


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))


def add_line(fp, a, b, layer, w):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(w))
    s.SetStart(P(*a)); s.SetEnd(P(*b)); fp.Add(s)


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    for ref in ("C1", "C2", "C3", "C4"):
        fp = b.FindFootprintByReference(ref)
        c = fp.GetPosition(); cx, cy = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
        rot = round(fp.GetOrientationDegrees()) % 360
        sg = -1 if rot == 180 else 1
        T = lambda x, y: (cx + sg * x, cy + sg * y)   # 0 or 180 deg only on this board
        body = [(-H, -H + CH), (-H + CH, -H), (H, -H), (H, H), (-H + CH, H), (-H, H - CH)]
        for i in range(len(body)):
            add_line(fp, T(*body[i - 1]), T(*body[i]), pcbnew.F_Fab, 0.10)
        add_line(fp, T(1.65, -H), T(1.65, H), pcbnew.F_Fab, 0.10)            # edge of the - band on the can top
        for x0, y0 in ((-0.4, 0.0),):                                          # "+" on F.Fab, inside the body
            add_line(fp, T(x0 - 0.5, y0), T(x0 + 0.5, y0), pcbnew.F_Fab, 0.12)
            add_line(fp, T(x0, y0 - 0.5), T(x0, y0 + 0.5), pcbnew.F_Fab, 0.12)
        add_line(fp, T(0.9, 0.0), T(1.4, 0.0), pcbnew.F_Fab, 0.12)            # "-" on F.Fab
        # silk: top and bottom with the chamfers, side lines broken at the pads
        silk = [((-H, -H + CH), (-H + CH, -H)), ((-H + CH, -H), (H, -H)), ((H, -H), (H, -GAP_Y)), ((H, GAP_Y), (H, H)),
                ((H, H), (-H + CH, H)), ((-H + CH, H), (-H, H - CH)), ((-H, H - CH), (-H, GAP_Y)), ((-H, -GAP_Y), (-H, -H + CH))]
        for a, c2 in silk:
            add_line(fp, T(*a), T(*c2), pcbnew.F_SilkS, 0.15)
        add_line(fp, T(2.4, -1.55), T(3.0, -1.55), pcbnew.F_SilkS, 0.15)      # "-" mirroring the existing "+" at (-2.7, -1.55)
    b.Save(sys.argv[2])


if __name__ == "__main__":
    main()
