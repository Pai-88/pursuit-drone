# Smallest outward move of the nose wall at the -y corner that would admit SEN-19013, with the camera, cheeks and M2 screw held where they are.
import json, math, numpy as np, shapely
import r4_fit as f
from r4_fit import *
pts = CP[0.0]; FX = fixed(0.0)
def pen(bx):
    worst = 0.0
    for b in bx:
        X, Y = np.meshgrid(np.linspace(b[0], b[1], 4), np.arange(b[2], b[3] + .3, .6), indexing='ij'); xy = np.c_[X.ravel(), Y.ravel()]
        worst = max(worst, float(shapely.distance(f.INN, shapely.points(xy)).max()), float((b[5] + G - SK(xy)).max()))
    return worst
def solve(kj, need_bore):
    best = None
    for flip in (False, True):
        for xb in np.arange(70.95, 73.81, .15):
            for yc in np.arange(-20.0, -8.0, .15):
                for sz in np.arange(3.8, 14.4, .3):
                    bx, zb = boxes(xb, yc, sz, flip, kj)
                    if zb < .82 or any(hit_box(b, q) for b in bx for q in FX) or clash_cam(bx, pts): continue
                    fo, w = field_ok(xb, yc, sz)
                    if need_bore and not fo: continue
                    p = pen(bx)
                    if best is None or p < best['wall_move']:
                        best = dict(wall_move=round(p, 2), flip=flip, xb=round(float(xb), 2), yc=round(float(yc), 2), sz=round(float(sz), 2), r3_bore_ok=bool(fo), bore_shift=round(math.hypot(yc - TOF_Y, sz - TOF_Z), 2))
    return best
R = {}
for name, kj in (('as sold', (True, True)), ('+y header removed', (True, False))):
    R[name + ', r3 bore kept'] = solve(kj, True); R[name + ', bore may move'] = solve(kj, False); print(name, R[name + ', r3 bore kept'], R[name + ', bore may move'], flush=True)
json.dump(R, open('/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r4/build/fit_change.json', 'w'), indent=1); print('DONE')
