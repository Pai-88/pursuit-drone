# Quatrefoil r3 top surface: the approved soft cross vault, with the nose rolled over into one blended sensor housing. mm.
import json, sys
import numpy as np, shapely
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator as RGI
from r3_plan import RIM, WALL2, Q
from r3_layout import *
XS = sorted(set([round(-110 + 4.0 * k, 1) for k in range(43)] + [round(58 + 1.0 * k, 1) for k in range(26)] + [round(-30 + 2.0 * k, 1) for k in range(31)]))
YS = sorted(set([round(-78 + 3.0 * k, 1) for k in range(53)] + [round(-36 + 2.0 * k, 1) for k in range(37)]))
xf = np.arange(-110.0, 100.5, 0.5); yf = np.arange(-92.0, 92.5, 0.5)
XX, YY = np.meshgrid(xf, yf, indexing='ij')
BASE, PEAK, ARM, A1, B1, YEND = 15.12, 23.5, 23.3, 22.5, 22.0, 61.0
ROLL_R, ROLL_Z = 4.0, 15.0            # the brow rolls down over this distance from the rim, to this height at the centre of the nose
def ss(t):
    t = np.clip(t, 0.0, 1.0); return t * t * t * (t * (6 * t - 15) + 10)
def field():
    pts = shapely.points(XX.ravel(), YY.ravel())
    ins = shapely.contains(RIM, pts).reshape(XX.shape)
    d = shapely.distance(RIM.exterior, pts).reshape(XX.shape)
    ay = np.abs(YY)
    De = 5.0 + 5.0 * ss((ay - 18.0) / 26.0)
    fe = ss(d / De) * ins
    xtail = RIM.bounds[0]
    fx = ss((XX - xtail) / (XR - 1.5 - xtail)) * (1.0 - 0.13 * ss((XX - 57.0) / 18.0))
    zc = 1.0 - 0.05 * np.minimum(1.0, np.abs(XX - XD) / 74.0) ** 2
    A = 1.0 - ss((ay - 11.4) / (A1 - 11.4))
    kb = (ARM + (PEAK - ARM) * (1.0 - ss(ay / 24.0)) - BASE) / (PEAK - BASE)
    B = (1.0 - ss((np.abs(XX) - 11.6) / (B1 - 11.6))) * kb * (1.0 - ss((ay - 54.0) / (YEND - 54.0)))
    f = fx * fe * zc * (A + B - A * B)
    fn = fx * zc * (1.0 - ss((ay - 17.8) / (31.0 - 17.8)))
    ft = fx * zc * (1.0 - ss((ay - 11.6) / (21.0 - 11.6)))
    wn, wt = ss((XX - 43.0) / 11.0), ss((XR + 20.0 - XX) / 9.0)
    f = f * (1 - wn) * (1 - wt) + fn * wn + ft * wt
    f = f * np.where((XX > 52.0) | (XX < XR + 15.0), 1.0, ins)
    z = gaussian_filter(BASE + (PEAK - BASE) * f, 3.2, mode='nearest')
    sd = np.where(ins, d, -d)
    wr = ss((38.0 - ay) / 16.0) * ss((XX - 52.0) / 8.0)
    prof = np.sin(np.pi / 2 * np.clip(sd / ROLL_R, -1.0, 1.0))
    z = z - wr * np.maximum(z - ROLL_Z, 0.0) * (1.0 - prof)
    return gaussian_filter(z, 0.8, mode='nearest')
def offset(z, t):
    gx, gy = np.gradient(z, 0.5, 0.5); g = np.sqrt(gx ** 2 + gy ** 2)     # a little more on steep, tightly curved skin, so the true wall stays at 0.75 or more
    return z - t * (1.0 + 0.12 * ss(g / 0.25) + 0.18 * ss((g - 0.25) / 0.5)) * np.sqrt(1.0 + g ** 2)
if __name__ == '__main__':
    z = field(); I = RGI((xf, yf), z); Sk = RGI((xf, yf), offset(z, SKIN))
    out = {'XS': XS, 'YS': YS}
    for key, F in (('z', I), ('skin', Sk), ('seat', RGI((xf, yf), offset(z, 2 * SKIN)))):
        out[key] = [[round(float(F((x, y))), 4) for y in YS] for x in XS]
    json.dump(out, open('heights.json', 'w'))
    chk = lambda x0, x1, y0, y1: float(Sk(np.array(np.meshgrid(np.arange(x0, x1 + .1, .4), np.arange(y0, y1 + .1, .4), indexing='ij')).reshape(2, -1).T).min())
    print('stations', len(XS), 'x', len(YS), '| inner skin over packs (need', ZP1, '):', round(chk(XR, XF, -PW, PW), 3), '| over XIAO (need', round(ZCT + 16.0, 2), '):', round(chk(-9.15, 9.15, -52.3, -30.0), 3), '| peak', round(float(z.max()), 2))
    for t in (0, 10, 20):
        q = math.radians(t); bad = []
        for dx, dy, dz in [(-PIVOT, s, h) for s in (-8, 8) for h in (-8, 8)] + [(-PIVOT + 1, s, h) for s in (-8, 8) for h in (-8, 8)] + [(-PIVOT + 5.5, s, h) for s in (-6, 6) for h in (-6, 6)]:
            x = XCAM + PIVOT + dx * math.cos(q) - dz * math.sin(q); zz = ZCAM + dx * math.sin(q) + dz * math.cos(q)
            if float(Sk((x, CAM_Y + dy))) < zz + 0.1: bad.append((round(x, 1), CAM_Y + dy, round(zz, 1)))
        print('camera body under the skin at tilt', t, ':', 'clear' if not bad else bad)
    print('range PCB under skin:', round(chk(TOF_X, TOF_X + 1.0, TOF_Y - 10, TOF_Y + 10), 2), 'need', TOF_Z + 7.5 + 0.1)
    for zt in (17.6, 15.9, 12.0):
        xs = np.arange(60, 80, .02); h = I(np.c_[xs, np.full(len(xs), CAM_Y)]); print('nose surface reaches z', zt, 'at x', round(float(xs[np.where(h >= zt)[0].max()]), 2))
