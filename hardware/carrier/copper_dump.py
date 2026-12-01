"""PURSUIT-1 carrier board: dumps every copper polygon, per item and layer, for copper_trace.py."""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); L = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}; E = pcbnew.ERROR_INSIDE
def P(s):
    r = []
    for i in range(s.OutlineCount()):
        o = s.COutline(i); h = []
        for k in range(s.HoleCount(i)):
            c = s.CHole(i, k); h.append([[c.CPoint(j).x/1e6, c.CPoint(j).y/1e6] for j in range(c.PointCount())])
        r.append([[[o.CPoint(j).x/1e6, o.CPoint(j).y/1e6] for j in range(o.PointCount())], h])
    return r
items = []
def shape(x, l):
    s = pcbnew.SHAPE_POLY_SET(); x.TransformShapeToPolygon(s, l, 0, 2000, E); return P(s)
for t in b.GetTracks():
    g = {n: shape(t, l) for n, l in L.items() if t.IsOnLayer(l)}
    items.append({'k': 'via' if isinstance(t, pcbnew.PCB_VIA) else 'track', 'net': t.GetNetname(), 'g': g})
for f in b.GetFootprints():
    for p in f.Pads():
        g = {n: shape(p, l) for n, l in L.items() if p.IsOnLayer(l)}
        items.append({'k': 'pad', 'ref': f.GetReference()+'.'+p.GetNumber(), 'net': p.GetNetname(), 'g': g})
    for d in f.GraphicalItems():
        for n, l in L.items():
            if d.GetLayer() == l: items.append({'k': 'fpcopper', 'ref': f.GetReference(), 'net': '', 'g': {n: shape(d, l)}})
for z in b.Zones():
    for n, l in L.items():
        if z.IsOnLayer(l):
            for q in P(z.GetFilledPolysList(l)):
                items.append({'k': 'zone', 'net': z.GetNetname(), 'g': {n: [q]}})
json.dump(items, open(sys.argv[2], 'w'))
print('items', len(items))
