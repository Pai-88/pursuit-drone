# Quatrefoil r5: the faces of hub 2's r5 piece that its r3 piece does not have (read only), each with type, area, tight box, radius span
# about the motor axis and whether the material lies on its concave side (a fillet) or its convex side (a rounded edge).
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
p5 = Part.Shape(); p5.importBrep(FC + 'hub_r5_2.brep'); p3 = Part.Shape(); p3.importBrep(FC + 'hub_r3_2.brep'); m = MOTORS[1]
def sig(f):
    b = f.optimalBoundingBox() if hasattr(f, 'optimalBoundingBox') else f.BoundBox
    return (type(f.Surface).__name__, round(f.Area, 3), round(b.ZMin, 2), round(b.ZMax, 2))
S3 = set(sig(f) for f in p3.Faces); rows = []
for f in p5.Faces:
    s = sig(f)
    if s in S3: continue
    u0, u1, v0, v1 = f.ParameterRange; rr = []; side = []
    for i in range(9):
        for j in range(9):
            u = u0 + (u1 - u0) * i / 8; v = v0 + (v1 - v0) * j / 8; p = f.valueAt(u, v)
            if not f.isInside(p, 1e-4, True): continue
            rr.append(math.hypot(p.x - m[0], p.y - m[1])); n = f.normalAt(u, v)
            if f.Orientation == 'Reversed': n = -n
            c = f.curvatureAt(u, v); side.append(c[0] + c[1])
    b = f.optimalBoundingBox() if hasattr(f, 'optimalBoundingBox') else f.BoundBox
    rows.append(dict(type=s[0], area=s[1], z=[round(b.ZMin, 3), round(b.ZMax, 3)], r=[round(min(rr), 3), round(max(rr), 3)] if rr else None,
                     xy_span=round(math.hypot(b.XLength, b.YLength), 2), mean_curv_sum=round(sum(side) / len(side), 3) if side else None))
for q in sorted(rows, key=lambda q: (q['r'] or [0])[0]): print('NEWFACE', q)
print('NEW', len(rows), 'of', len(p5.Faces), '| r3 piece faces', len(p3.Faces))
