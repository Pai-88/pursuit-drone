#!/usr/bin/env python3
"""PURSUIT-1 carrier board: checks the limits in constraints.md that neither maker's rule file covers.

    check_constraints.py <board> <drc.json from constraints.kicad_dru>

Exit 0 only if the tongue end stays free of copper, copper keeps 1.0 mm from the Y 56.8 V-score line, every placed part is on
the top side, and the only clearance findings are the F1 and F2 fuse pads against T1 to T4, which fab.md states as waivers.

Keep-outs are tested on each item's real copper shape on each layer (track width and round ends, pad shape, via ring,
filled pour, copper graphics), not on track end points: release d passed the old end-point test with a 2.8 mm PACK1
track whose round end reached Y 14.90.
"""
import json
import os
import re
import sys

import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

OY = 80.0
FORK_END = 10.3             # no copper within 0.3 mm of the tongue end at Y 10.0 (release f: no fork, the Matrix ends before the board)
VSCORE_TAIL = 56.8          # V-score line of the assembly panel at the tail end
VSCORE_GAP = 1.0            # copper back from it (JLC asks 0.40 mm, recommends 1.0)
WAIVED = re.compile(r"\bof (F1|F2)\b")
HOLE = re.compile(r"\bof (T1|T2|T3|T4)\b")


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    bad = []

    def y(v):
        return pcbnew.ToMM(v) - OY

    def shapes():
        """(what, layer name, top y, bottom y) for every copper shape on F.Cu and B.Cu."""
        err = pcbnew.FromMM(0.002)
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            lname = board.GetLayerName(layer)

            def poly_y(item, what):
                ps = pcbnew.SHAPE_POLY_SET()
                item.TransformShapeToPolygon(ps, layer, 0, err, pcbnew.ERROR_OUTSIDE)
                if ps.OutlineCount():
                    bb = ps.BBox()
                    return (what, lname, y(bb.GetTop()), y(bb.GetBottom()))
                return None
            for t in board.GetTracks():
                if t.IsOnLayer(layer):
                    kind = "via" if isinstance(t, pcbnew.PCB_VIA) else "track"
                    r = poly_y(t, f"{kind} on {t.GetNetname() or 'no net'}")
                    if r:
                        yield r
            for f in board.GetFootprints():
                for p in f.Pads():
                    if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and p.IsOnLayer(layer):
                        r = poly_y(p, f"pad {f.GetReference()}.{p.GetNumber()}")
                        if r:
                            yield r
                for g in f.GraphicalItems():
                    if g.GetLayer() == layer:
                        r = poly_y(g, f"copper graphic of {f.GetReference()}")
                        if r:
                            yield r
            for d in board.GetDrawings():
                if d.GetLayer() == layer:
                    r = poly_y(d, "board copper graphic")
                    if r:
                        yield r
            for z in board.Zones():
                if not z.GetIsRuleArea() and z.IsOnLayer(layer):
                    fp_ = z.GetFilledPolysList(layer)
                    if not fp_.IsEmpty():
                        bb = fp_.BBox()
                        yield (f"pour {z.GetZoneName()}", lname, y(bb.GetTop()), y(bb.GetBottom()))

    n_shapes, top, tail = 0, 99.0, -99.0
    for what, lname, y0, y1 in shapes():
        n_shapes += 1
        top, tail = min(top, y0), max(tail, y1)
        if y0 < FORK_END - 1e-4:
            bad.append(f"{what} on {lname} reaches Y {y0:.3f}, inside the edge strip above Y {FORK_END}")
        if y1 > VSCORE_TAIL - VSCORE_GAP + 1e-4:
            bad.append(f"{what} on {lname} reaches Y {y1:.3f}, within {VSCORE_GAP} mm of the Y {VSCORE_TAIL} V-score")
    print(f"keep-out: {n_shapes} copper shapes, highest Y {top:.3f} (limit {FORK_END}), lowest Y {tail:.3f} "
          f"(limit {VSCORE_TAIL - VSCORE_GAP:.1f})")
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref in D.PLACED and f.GetLayer() != pcbnew.F_Cu:
            bad.append(f"{ref} is not on the top side")

    report = json.load(open(sys.argv[2]))
    waived = 0
    for v in report["violations"]:
        if v["type"] not in ("copper_edge_clearance", "hole_clearance"):
            continue
        items = [i["description"] for i in v["items"]]
        if v["type"] == "hole_clearance" and any(WAIVED.search(i) for i in items) and any(HOLE.search(i) for i in items):
            waived += 1
            continue
        bad.append(f"{v['type']}: {v['description']} | " + " | ".join(i[:60] for i in items))
    for line in bad[:30]:
        print(line)
    print(f"RESULT: {len(bad)} problems, {waived} stated fuse-pad waivers")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
