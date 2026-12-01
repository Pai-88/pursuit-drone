# Quatrefoil r4 fit study: SparkFun SEN-19013 in the r3 nose, with the r3 outer shape, camera and cheeks held fixed. mm; frame axes.
# Module data from SparkFun's Eagle board file (outline, U1, J1, J2, J4, holes, 0.8 mm PCB) and JST's SH catalogue (BM04B-SRSS-TB, 4.25 + 0.05 tall).
import json, math, sys, numpy as np
sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/build')
import os; os.chdir('/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/build')
from scipy.interpolate import RegularGridInterpolator as RG
import shapely
import r3_plan as P_
from r3_layout import *
W, H_, T = 25.4, 12.7, 0.8          # board
US = (12.7, 8.89); UH = (3.2, 1.5, 1.5)   # sensor centre on the board, half length, half width, height
JH = 4.30; JX = (8.788, 12.0); JY = (5.89, 11.89)   # header body, as distance from board centre along X, and board Y
G = 0.15                             # clearance held to every fixed part
H = json.load(open('heights.json')); SK = RG((H['XS'], H['YS']), np.array(H['skin']), bounds_error=False, fill_value=0.0)
INN = P_.WALL2.buffer(-WT, 64).buffer(-G, 16)
BORE = (TOF_Y, TOF_Z, 5.4)
def rot(p, t):
    q = math.radians(t); d = p - np.array([XCAM + PIVOT, CAM_Y, ZCAM]); c, s = math.cos(q), math.sin(q)
    return np.c_[d[:, 0] * c - d[:, 2] * s, d[:, 1], d[:, 0] * s + d[:, 2] * c] + np.array([XCAM + PIVOT, CAM_Y, ZCAM])
def boxes(xb, yc, sz, flip, keep_j=(True, True)):
    global W
    zb = sz - US[1] if not flip else sz - (H_ - US[1])
    out = [(xb, xb + T, yc - W / 2, yc + W / 2, zb, zb + H_), (xb + T, xb + T + UH[2], yc - UH[0], yc + UH[0], sz - UH[1], sz + UH[1])]
    y0, y1 = (zb + JY[0], zb + JY[1]) if not flip else (zb + H_ - JY[1], zb + H_ - JY[0])
    if keep_j[0]: out.append((xb - JH, xb, yc - JX[1], yc - JX[0], y0, y1))
    if keep_j[1]: out.append((xb - JH, xb, yc + JX[0], yc + JX[1], y0, y1))
    return out, zb
def fixed(dcam=0.0):
    F = [(63.6, 70.8, CAM_Y + dcam - 10.8, CAM_Y + dcam - 9.6, .4, ZCAM + 3.4), (63.6, 70.8, CAM_Y + dcam + 9.6, CAM_Y + dcam + 10.8, .4, ZCAM + 3.4),
         (XCAM + PIVOT - 1.9, XCAM + PIVOT + 1.9, CAM_Y + dcam - 12.2, CAM_Y + dcam - 10.8, ZCAM - 1.9, ZCAM + 1.9)]   # cheeks, M2 screw head (est)
    return F
def hit_box(a, b, g=G): return a[0] < b[1] + g and b[0] < a[1] + g and a[2] < b[3] + g and b[2] < a[3] + g and a[4] < b[5] + g and b[4] < a[5] + g
def cam_pts(dcam=0.0):
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False); L = []
    for sx in np.arange(XCAM + 5.5, XCAM + 14.55, .5): L += [(sx, CAM_Y + dcam + 6 * math.cos(a), ZCAM + 6 * math.sin(a)) for a in th]
    for sx in (XCAM + 1, XCAM + 5.5):
        for a in np.linspace(-6, 6, 13):
            for b in (-6, 6): L += [(sx, CAM_Y + dcam + a, ZCAM + b), (sx, CAM_Y + dcam + b, ZCAM + a)]
    for sx in (XCAM - 1.5, XCAM - .5, XCAM, XCAM + 1):
        for a in np.linspace(-8, 8, 17):
            for b in (-8, 8):
                if b > 0 and abs(a) > 5.0 and sx < XCAM: continue                 # the adapter plate's top corners are chamfered 3 mm
                L.append((sx, CAM_Y + dcam + a, ZCAM + b))
                if not (a > 5.0 and sx < XCAM): L.append((sx, CAM_Y + dcam + b, ZCAM + a))
    for sx in np.arange(XCAM - 1.5, XCAM + PIVOT + 1.8, .4):
        for zz in (-2.6, 0, 2.6):
            for yy in (-9.4, -8.3, 8.3, 9.4): L.append((sx, CAM_Y + dcam + yy, ZCAM + zz))
    return np.array(L)
CP = {d: np.vstack([rot(cam_pts(d), t) for t in (0, 5, 10, 15, 20)]) for d in (0.0,)}
def clash_cam(bx, pts): return any(np.any((pts[:, 0] > b[0] - G) & (pts[:, 0] < b[1] + G) & (pts[:, 1] > b[2] - G) & (pts[:, 1] < b[3] + G) & (pts[:, 2] > b[4] - G) & (pts[:, 2] < b[5] + G)) for b in bx)
def shell_ok(bx):
    for b in bx:
        xs = np.linspace(b[0], b[1], 5); ys = np.arange(b[2], b[3] + .25, .5); X, Y = np.meshgrid(xs, ys, indexing='ij')
        if not shapely.contains_xy(INN, X.ravel(), Y.ravel()).all(): return False
        if np.any(SK(np.c_[X.ravel(), Y.ravel()]) - G < b[5]): return False
        if b[4] < 0.8 + 0.02: return False
    return True
def field_ok(xb, yc, sz):
    """Published apertures on the sensor at +/-2.0 along its length; the 45 x 45 deg field must pass the r3 bore (r 5.4), measured to the outer face x 76.2."""
    xf = xb + T + UH[2]; d = max(0.0, 76.25 - xf); s = math.tan(math.radians(22.5)) * d; worst = 0.0
    for ax in (-2.36, 2.36):
        for ay in (-.5, .5):
            for ca in (-1, 1):
                for cb in (-1, 1):
                    worst = max(worst, math.hypot(yc + ax + ca * s - BORE[0], sz + ay + cb * s - BORE[1]))
    return worst <= BORE[2], worst
def search(keep_j=(True, True), dcam=0.0, xr=(64.0, 74.6), yr=(-19.0, -4.0)):
    F = fixed(dcam); pts = CP[0.0] if dcam == 0.0 else np.vstack([rot(cam_pts(dcam), t) for t in (0, 5, 10, 15, 20)]); out = []; n = 0
    for flip in (False, True):
        for xb in np.arange(xr[0], xr[1], .1):
            for yc in np.arange(yr[0], yr[1], .1):
                for sz in np.arange(3.5, 15.0, .2):
                    bx, zb = boxes(xb, yc, sz, flip, keep_j); n += 1
                    if zb < .82 or any(hit_box(b, f) for b in bx for f in F): continue
                    if not shell_ok(bx): continue
                    if clash_cam(bx, pts): continue
                    fo, w = field_ok(xb, yc, sz); out.append((fo, round(w, 2), flip, round(float(xb), 2), round(float(yc), 2), round(float(sz), 2)))
    return n, out
if __name__ == "__main__":
    pts = CP[0.0]
    print('available y width for the bare 25.4 mm PCB, with lens and nose wall fixed, at each board plane:')
    for xb in np.arange(69.0, 74.6, .5):
        for zc in (6.9, 10.9):
            ys = np.arange(-30, 4, .05); ok = []
            for y in ys:
                bx = [(xb, xb + T, y, y + .02, zc - 6.35, zc + 6.35)]
                ok.append(shell_ok(bx) and not clash_cam(bx, pts) and not any(hit_box(bx[0], f) for f in fixed()))
            ok = np.array(ok); best = 0; run = 0
            for v in ok:
                run = run + 1 if v else 0; best = max(best, run)
            print('  x', round(float(xb), 1), 'board centre z', zc, 'free y run', round(best * .05, 2))
