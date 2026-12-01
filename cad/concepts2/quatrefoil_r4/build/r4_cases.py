# Runs the fit cases for SEN-19013: what fits in the r3 nose, and the smallest move of the camera axis that would make it fit.
import json, math, numpy as np
from r4_fit import *
import r4_fit
MOT = (S, S)
def duct_ok(F, pts):
    for b in F:
        if b[5] <= 14.3: continue
        cx = min(max(MOT[0], b[0]), b[1]); cy = min(max(MOT[1], b[2]), b[3])
        if math.hypot(cx - MOT[0], cy - MOT[1]) < 30.05 + G: return False
    q = pts[pts[:, 2] > 14.3]
    return not len(q) or bool((np.hypot(q[:, 0] - MOT[0], q[:, 1] - MOT[1]) > 30.05 + G).all())
def cam_body(dcam):
    return np.vstack([rot(cam_pts(dcam), t) for t in (0, 5, 10, 15, 20)])
def run(keep_j, dcam, step=0.2, need_field=False):
    F = fixed(dcam); pts = CP[0.0] if dcam == 0 else cam_body(dcam); tested = 0; hits = []
    if dcam and not duct_ok(F, pts): return dict(tested=0, fits=0, blocked='camera mount would enter the +y inlet wall')
    for flip in (False, True):
        for xb in np.arange(66.0, 74.61, step):
            for yc in np.arange(-22.0, 2.0 + dcam, step):
                for sz in np.arange(3.8, 14.6, step):
                    tested += 1; bx, zb = boxes(xb, yc, sz, flip, keep_j)
                    if zb < .82 or any(hit_box(b, f) for b in bx for f in F): continue
                    if not shell_ok(bx) or clash_cam(bx, pts): continue
                    fo, w = field_ok(xb, yc, sz)
                    if need_field and not fo: continue
                    hits.append(dict(flip=flip, xb=round(float(xb), 2), yc=round(float(yc), 2), sz=round(float(sz), 2), bore_ok=bool(fo), bore_worst=round(w, 2), bore_shift=round(math.hypot(yc - TOF_Y, sz - TOF_Z), 2)))
    best = min(hits, key=lambda h: h['bore_shift']) if hits else None
    return dict(tested=tested, fits=len(hits), fits_with_r3_bore=sum(h['bore_ok'] for h in hits), best=best)
def skin_cam(pts):
    q = pts[pts[:, 0] < 72.5]; return bool((SK(q[:, :2]) - G > q[:, 2]).all())
import r4_fit as rf
R = {}
print('camera in r3 position passes the inlet and skin checks:', duct_ok(fixed(0.0), CP[0.0]), skin_cam(CP[0.0]), flush=True)
for label, kj in (('module as sold', (True, True)), ('+y header removed', (True, False)), ('both headers removed', (False, False))):
    best = None
    for w in np.arange(25.4, 15.9, -0.2):
        rf.W = float(w); import builtins
        r = run(kj, 0.0, 0.25, need_field=True)
        if r['fits']: best = (round(float(w), 1), r['best']); break
    rf.W = 25.4; R['largest board width that fits r3 nose and bore, ' + label] = best; print(label, 'largest width', best, flush=True)
for name, kj in (('camera moved, module as sold', (True, True)), ('camera moved, +y header removed', (True, False))):
    R[name] = dict(dcam=None)
    for d in np.arange(0.25, 6.01, 0.25):
        F = fixed(float(d)); p = cam_body(float(d))
        if not duct_ok(F, p) or not skin_cam(p): print(name, 'dcam', d, 'camera mount hits inlet or skin', flush=True); R[name]['limit'] = float(d); break
        r = run(kj, float(d), 0.25)
        print(name, 'dcam', d, 'fits', r.get('fits'), r.get('best'), flush=True)
        if r.get('fits'): R[name] = dict(dcam=float(d), **r); break
json.dump(R, open('/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r4/build/fit_cases.json', 'w'), indent=1)
print('DONE')
