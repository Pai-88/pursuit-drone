# Can the Matrix (no plugs, no screws, dampers fitted) be brought onto its posts from the -y side of the bare tray, under the pack ledge?
# Sections of the tray STL in x slabs, rigid motion in the y-z plane plus tilt about x, best-first search from the seated pose out to y -38, gap 0.15 kept. (calc)
import sys, os, math, heapq, json, numpy as np, trimesh
sys.dont_write_bytecode = True
from r6_layout import *
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
from shapely.prepared import prep
m = trimesh.load(R6 + 'quatrefoil_r6_tray.stl', force='mesh')
sys.path.insert(0, ROOT + 'hardware/carrier_f/studies/rev_f'); os.chdir(ROOT + 'hardware/carrier_f')
import layout_check as L
os.chdir(R6 + 'build')
o, s, f, h = L.place(D.MATRIX['arrow_deg'], *D.MATRIX['centre'])
fr = lambda g: affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), 0, 2.0)
o = fr(o); s = {k: fr(v) for k, v in s.items()}
from shapely.geometry import Point
damp = [Point(p).buffer(2.5) for p in MPOSTS]
GAP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15
top = float(sys.argv[2]) if len(sys.argv) > 2 else TOP_H
sock = float(sys.argv[3]) if len(sys.argv) > 3 else SOCK_H
edges = np.linspace(-15.0, 15.0, 31); obs, mov = [], []
def ext(g, x0, x1):
    b = g.intersection(box(x0, -60, x1, 60))
    return None if b.is_empty else (b.bounds[1], b.bounds[3])
for x0, x1 in zip(edges[:-1], edges[1:]):
    ps = []
    for x in np.linspace(x0 + 0.02, x1 - 0.02, 5):
        sec = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        if sec is None: continue
        pl = []
        for d in sec.discrete:
            g = Polygon(d[:, 1:3]).buffer(0)
            if g.area > 1e-4: pl.append(g)
        acc = None
        for g in sorted(pl, key=lambda q: -q.area): acc = g if acc is None else acc.symmetric_difference(g)
        if acc is not None: ps.append(acc)
    obs.append(prep(unary_union(ps).buffer(GAP)) if ps else None)
    q = []
    e = ext(o, x0, x1)
    if e: q.append(box(e[0], ZMU, e[1], ZMU + PCB_T + top))
    for k, g in s.items():
        e = ext(g, x0, x1)
        if e: q.append(box(e[0], ZMU - sock, e[1], ZMU + 0.1))
    for g in damp:
        e = ext(g, x0, x1)
        if e: q.append(box(e[0], ZMU - DAMP + GAP + 0.01, e[1], ZMU + PCB_T + DAMP))
    mov.append(unary_union(q) if q else None)
def free(y, z, t):
    for a, b in zip(obs, mov):
        if a is None or b is None: continue
        g = affinity.translate(affinity.rotate(b, t, origin=(5.0, ZMU)), y, z)
        if a.intersects(g): return False
    return True
SY, SZ, ST = 0.25, 0.1, 1.0
st = (0, 0, 0); print('seated free', free(0, 0, 0), flush=True)
pq = [(0, 0, st)]; seen = {st: None}; n = 0; goal = None; far = 0; MAXN = 25000
while pq and n < MAXN:
    _, _, c = heapq.heappop(pq); n += 1; far = min(far, c[0] * SY)
    if c[0] * SY <= -38: goal = c; break
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (-1, 1, 0), (0, 1, 1)):
        k = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
        if k in seen or abs(k[2] * ST) > 45 or k[0] > 8: continue
        if free(k[0] * SY, k[1] * SZ, k[2] * ST): seen[k] = c; heapq.heappush(pq, (k[0] * SY, n, k))
path = []
c = goal
while c: path.append((c[0] * SY, round(c[1] * SZ, 2), c[2] * ST)); c = seen[c]
r = dict(gap=GAP, top=top, sock=sock, found=goal is not None, searched=n, exhausted=not pq, furthest_y=far, path=path[::-1][::max(1, len(path) // 14)])
print(json.dumps(r)); json.dump(r, open('fc/insert_g%s_t%s_s%s.json' % (GAP, top, sock), 'w'))
