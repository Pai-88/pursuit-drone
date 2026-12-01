#!/usr/bin/env python3
"""PURSUIT-1 carrier board: dumps the finished copper as polygons for copper_solve.py.

    copper_extract.py <board> <out.json>

Coordinates are millimetres in the design frame (origin at the centre of the Matrix pattern).
"""
import json
import sys

import pcbnew

OX, OY = 150.0, 80.0
LAYERS = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}


def xy(p):
    return [round(pcbnew.ToMM(p.x) - OX, 4), round(pcbnew.ToMM(p.y) - OY, 4)]


def ring(chain):
    return [xy(chain.CPoint(i)) for i in range(chain.PointCount())]


def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        out.append({"shell": ring(ps.Outline(i)), "holes": [ring(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]})
    return out


def shape(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    return polys(ps)


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    copper = {k: {} for k in LAYERS}
    vias, pads = [], {}

    def add(side, net, parts):
        copper[side].setdefault(net, []).extend(parts)

    for t in board.GetTracks():
        net = t.GetNetname()
        if isinstance(t, pcbnew.PCB_VIA):
            vias.append({"net": net, "at": xy(t.GetPosition()), "drill": pcbnew.ToMM(t.GetDrillValue())})
            for side, layer in LAYERS.items():
                add(side, net, shape(t, layer))
        else:
            for side, layer in LAYERS.items():
                if t.GetLayer() == layer:
                    add(side, net, shape(t, layer))
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            net = p.GetNetname()
            key = f"{f.GetReference()}.{p.GetNumber()}"
            pads[key] = {"net": net, "at": xy(p.GetPosition()), "th": p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, "shape": {}}
            for side, layer in LAYERS.items():
                if p.IsOnLayer(layer):
                    s = shape(p, layer)
                    pads[key]["shape"][side] = s
                    add(side, net, s)
    bridges = []
    for f in board.GetFootprints():
        for g in f.GraphicalItems():
            if isinstance(g, pcbnew.PCB_SHAPE) and g.GetLayer() == pcbnew.F_Cu:
                bridges.append({"ref": f.GetReference(), "a": xy(g.GetStart()), "b": xy(g.GetEnd()), "w": round(pcbnew.ToMM(g.GetWidth()), 4)})
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        for side, layer in LAYERS.items():
            if z.IsOnLayer(layer):
                add(side, z.GetNetname(), polys(z.GetFilledPolysList(layer)))
    edge = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(edge, False)
    with open(sys.argv[2], "w") as f:
        json.dump({"copper": copper, "vias": vias, "pads": pads, "outline": polys(edge), "bridges": bridges}, f)
    print("nets:", {k: len(v) for k, v in copper.items()}, "vias:", len(vias), "pads:", len(pads))


if __name__ == "__main__":
    main()
