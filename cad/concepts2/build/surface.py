# One sculpted top surface per design: a smooth field on a 1 mm grid, low-pass filtered, sampled for the Fusion loft. mm.
import json, sys
import numpy as np, shapely
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator as RGI
from planforms import OUT, FLARE, Q, XR, XF, PW, XFACE
XS = [round(-110 + 4.0 * k, 1) for k in range(50)]
YS = [round(-78 + 3.0 * k, 1) for k in range(53)]
SKIN_T = 0.8
xf = np.arange(-110.0, 100.5, 1.0); yf = np.arange(-92.0, 92.5, 1.0)
XX, YY = np.meshgrid(xf, yf, indexing='ij')
def ss(t):
    t = np.clip(t, 0.0, 1.0); return t * t * t * (t * (6 * t - 15) + 10)
P = {'deck':       dict(base=15.12, peak=23.5, arm=20.9, a1=30.0, b1=30.0, De=(5.0, 15.0), blur=1.6, wt=30.0, wn=40.0, yend=68.0),
     'quatrefoil': dict(base=15.12, peak=23.5, arm=20.9, a1=22.5, b1=22.0, De=(5.0, 10.0), blur=1.6, wt=21.0, wn=31.0, yend=61.0),
     'spine':      dict(base=15.12, peak=23.8, arm=20.7, a1=19.0, b1=19.0, De=(4.2, 7.0), blur=1.8, wt=14.0, wn=28.0, yend=60.0)}
def field(name):
    q = P[name]; rim = OUT[name].buffer(FLARE, Q)
    pts = shapely.points(XX.ravel(), YY.ravel())
    ins = shapely.contains(rim, pts).reshape(XX.shape)
    d = shapely.distance(rim.exterior, pts).reshape(XX.shape)
    ay = np.abs(YY)
    De = q['De'][0] + (q['De'][1] - q['De'][0]) * ss((ay - 18.0) / 26.0)
    fe = ss(d / De) * ins
    xtail = rim.bounds[0]
    fx = ss((XX - xtail) / (XR - 1.5 - xtail)) * (1.0 - 0.13 * ss((XX - 57.0) / 18.0) - 0.08 * ss((XX - 71.5) / 4.7))
    zc = 1.0 - 0.05 * np.minimum(1.0, np.abs(XX + 12.9) / 74.0) ** 2
    # a soft cross vault: full height along the flight axis over the packs and across the carrier arms, falling toward each inlet
    A = 1.0 - ss((ay - 11.4) / (q['a1'] - 11.4))
    kb = (q['arm'] + (q['peak'] - q['arm']) * (1.0 - ss(ay / 24.0)) - q['base']) / (q['peak'] - q['base'])
    B = (1.0 - ss((np.abs(XX) - 11.6) / (q['b1'] - 11.6))) * kb * (1.0 - ss((ay - 54.0) / (q['yend'] - 54.0)))
    f = fx * fe * zc * (A + B - A * B)
    # nose: an arch over the sensor bar, carried straight out to the flat face; tail: the back closes over the pack end
    fn = fx * zc * (1.0 - ss((ay - 17.8) / (q['wn'] - 17.8)))
    ft = fx * zc * (1.0 - ss((ay - 11.6) / (max(q['wt'], 16.0) - 11.6)))
    wn, wt = ss((XX - 43.0) / 11.0), ss((-57.0 - XX) / 9.0)
    f = f * (1 - wn) * (1 - wt) + fn * wn + ft * wt
    f = f * np.where((XX > 52.0) | (XX < -62.0), 1.0, ins)              # the field runs on past the flush nose so filtering cannot pull it down
    z = q['base'] + (q['peak'] - q['base']) * f
    return gaussian_filter(z, q['blur'] / 1.0, mode='nearest')
def offset(z, t):
    gx, gy = np.gradient(z, 1.0, 1.0)
    return z - t * np.sqrt(1.0 + gx ** 2 + gy ** 2)
if __name__ == '__main__':
    out = {'XS': XS, 'YS': YS}
    for n in OUT:
        z = field(n); I = RGI((xf, yf), z)
        out[n] = [[round(float(I((x, y))), 4) for y in YS] for x in XS]
        for key, t in (('_skin', SKIN_T), ('_seat', 2 * SKIN_T)):
            J = RGI((xf, yf), offset(z, t)); out[n + key] = [[round(float(J((x, y))), 4) for y in YS] for x in XS]
        chk = lambda x0, x1, y0, y1: float(I(np.array(np.meshgrid(np.arange(x0, x1 + .1, .5), np.arange(y0, y1 + .1, .5), indexing='ij')).reshape(2, -1).T).min())
        print(n, 'packs need 22.4:', round(chk(XR, XF, -PW, PW), 3), '| XIAO need 19.9:', round(chk(-10.2, 10.2, -51.4, -29.1), 3), '| sensors need 20.6:', round(chk(59.0, 74.0, -16.4, 16.4), 3), '| peak', round(float(z.max()), 2))
    json.dump(out, open('heights.json', 'w'))
