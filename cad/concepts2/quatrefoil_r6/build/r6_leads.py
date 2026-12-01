# Motor lead runs, plan (calc). Motor edge r 6.75, duct wire slot (frame mesh, 239.5 to 244.5 deg about motor 1's axis, z 0 to 4, the others by 90 deg turns), socket centre.
import sys, os, math, json, itertools
sys.dont_write_bytecode = True
from r6_layout import *
sys.path.insert(0, ROOT + 'hardware/carrier_f/studies/rev_f'); os.chdir(ROOT + 'hardware/carrier_f'); import layout_check as L; os.chdir(R6 + 'build')
def table(arrow):
    o, s, f, h = L.place(arrow, *D.MATRIX['centre']); sk = {k: (v.centroid.x, 2 - v.centroid.y) for k, v in s.items() if k != 'USB'}; T = {}
    for i, (mx, my, _) in enumerate(MOTORS):
        a = math.radians(242 + 90 * i); sl = (mx + 26.7 * math.cos(a), my + 26.7 * math.sin(a)); T[i] = {k: (round(math.dist((mx, my), p) - 6.75, 1), round(26.7 - 6.75 + math.dist(sl, p), 1)) for k, p in sk.items()}
    best = min(itertools.permutations(sk), key=lambda p: (max(T[i][p[i]][1] for i in range(4)), sum(T[i][p[i]][1] for i in range(4))))
    return T, best
for ar in (225, 45, 135, 315):
    T, b = table(ar); print('arrow', ar)
    N = ('front-left +x+y', 'rear-left -x+y', 'rear-right -x-y', 'front-right +x-y')
    for i in T: print('  ', N[i], 'straight from motor edge / via slot:', T[i], '->', b[i], T[i][b[i]])
