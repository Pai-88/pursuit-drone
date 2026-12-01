# Quatrefoil r5: topology of the r3 frame STEP round hub 2 (read only).
import FreeCAD as App, Part, math, json, time
t0 = time.time()
SRC = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/drawings/model/quatrefoil_r3_frame.step'
sh = Part.Shape(); sh.read(SRC)
print('read s', round(time.time() - t0, 1), 'solids', len(sh.Solids), 'faces', len(sh.Faces), 'edges', len(sh.Edges), 'valid', sh.isValid(), flush=True)
S = 114.0 / 2 / math.sqrt(2); m = (-S, S)
def kind(f):
    s = f.Surface; n = type(s).__name__
    if n == 'Cylinder': return 'cyl%.3f' % s.Radius
    if n == 'Plane': 
        nn = s.Axis
        return ('zpl%.3f' % f.BoundBox.ZMin) if abs(nn.z) > 0.999 else 'vpl'
    return n
from collections import Counter
fk = Counter(); near = []
for i, f in enumerate(sh.Faces):
    bb = f.BoundBox; c = ((bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2)
    if math.hypot(c[0] - m[0], c[1] - m[1]) < 28 and bb.ZMin < 6.5:
        near.append((i, kind(f), [round(v, 2) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)], round(f.Area, 2)))
for q in near: print('F', q)
anc = {}
for i, f in enumerate(sh.Faces):
    for e in f.Edges: anc.setdefault(e.hashCode(), []).append(i)
print('edges on BSpline faces near hub 2:')
for j, e in enumerate(sh.Edges):
    fs = anc.get(e.hashCode(), [])
    ks = sorted(kind(sh.Faces[i]) for i in fs)
    if not any(k.startswith('BSpline') for k in ks): continue
    p = [e.valueAt(e.FirstParameter + (e.LastParameter - e.FirstParameter) * t) for t in (0, 0.5, 1)]
    r = [math.hypot(q.x - m[0], q.y - m[1]) for q in p]
    if max(r) > 28 or min(q.z for q in p) > 6.5: continue
    print('E', j, ks, 'len', round(e.Length, 3), 'r', [round(v, 3) for v in r], 'z', [round(q.z, 3) for q in p], 'curve', type(e.Curve).__name__)
print('s', round(time.time() - t0, 1))
