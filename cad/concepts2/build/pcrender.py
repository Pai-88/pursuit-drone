# Offline form check: orthographic z-buffer render of the exterior as a dense point set. No CAD involved.
import sys, numpy as np, shapely
from PIL import Image
from scipy.interpolate import RegularGridInterpolator as RGI
from surface import field, xf, yf, OUT, FLARE, Q
from planforms import wall2
from layout import MOTORS, XFACE, RI, RW
VIEWS = {'iso': (1.0, -0.82, 0.62), 'rear': (-1.0, 0.8, 0.55), 'front': (1, 0, 0.02), 'side': (0, -1, 0.02), 'top': (0, 0, 1)}
def cloud(n, h=0.22):
    z = field(n); gx, gy = np.gradient(z, 1.0, 1.0)
    Iz, Ix, Iy = RGI((xf, yf), z), RGI((xf, yf), gx), RGI((xf, yf), gy)
    rim = OUT[n].buffer(FLARE, Q); wall = wall2(n)
    x, y = np.meshgrid(np.arange(-112, 90, h), np.arange(-82, 82, h), indexing='ij'); x, y = x.ravel(), y.ravel()
    k = shapely.contains_xy(rim, x, y) & (x <= XFACE + 9)
    for m in MOTORS: k &= (x - m[0]) ** 2 + (y - m[1]) ** 2 > 29.4 ** 2
    x, y = x[k], y[k]; q = np.c_[x, y]
    zz = Iz(q); nn = np.c_[-Ix(q), -Iy(q), np.ones(len(q))]
    P, N = [np.c_[x, y, zz]], [nn]
    for m in MOTORS:
        t = np.arange(0, 2 * np.pi, h / 29.0); c, s = np.cos(t), np.sin(t)
        for zv in np.arange(0, 12.6, h):
            P.append(np.c_[m[0] + RI * c, m[1] + RI * s, np.full(len(t), zv)]); N.append(np.c_[-c, -s, 0 * c])
        for ph in np.arange(0, np.pi / 2 + .01, h / 2.5):
            r = 28.75 - 2.5 * np.cos(ph); P.append(np.c_[m[0] + r * c, m[1] + r * s, np.full(len(t), 12.6 + 2.5 * np.sin(ph))]); N.append(np.c_[-np.cos(ph) * c, -np.cos(ph) * s, np.sin(ph) * np.ones(len(t))])
        for r in np.arange(28.75, 29.42, h):
            P.append(np.c_[m[0] + r * c, m[1] + r * s, np.full(len(t), 15.12)]); N.append(np.c_[0 * c, 0 * c, 1 + 0 * c])
        rq = np.c_[m[0] + 29.45 * c, m[1] + 29.45 * s]
        ok = shapely.contains_xy(rim, rq[:, 0], rq[:, 1]) & (rq[:, 0] <= XFACE + 9)
        tops = np.where(ok, Iz(np.clip(rq, [xf[0], yf[0]], [xf[-1], yf[-1]])), 15.12)
        for f in np.arange(0, 1.0001, 0.04):
            P.append(np.c_[rq, 15.12 + f * (tops - 15.12)]); N.append(np.c_[-c, -s, 0.05 + 0 * c])
    def band(g, z0, z1):
        L = g.exterior.length; d = np.arange(0, L, h); pts = shapely.get_coordinates(shapely.line_interpolate_point(g.exterior, d))
        tan = np.gradient(pts, axis=0); nr = np.c_[tan[:, 1], -tan[:, 0]]; nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-9
        if shapely.contains_xy(g, *(pts[0] + nr[0] * .05)): nr = -nr
        return pts, nr
    pw, nw = band(wall, 0, 0); pr, nr = band(rim, 0, 0)
    kw = pw[:, 0] <= XFACE + 9; kr = pr[:, 0] <= XFACE + 9
    for zv in np.arange(0, 11.64, h): P.append(np.c_[pw[kw], np.full(kw.sum(), zv)]); N.append(np.c_[nw[kw], 0 * nw[kw, 0]])
    for f in np.arange(0, 1.0001, 0.07):
        o = pw[kw] + nw[kw] * 2.46 * f; ok = shapely.contains_xy(rim, o[:, 0], o[:, 1]); o = o[ok]; P.append(np.c_[o, np.full(len(o), 11.64 + 2.46 * f)]); N.append(np.c_[nw[kw][ok] * .7, -.7 + 0 * o[:, 0]])
    tr = Iz(np.clip(pr[kr], [xf[0], yf[0]], [xf[-1], yf[-1]]))
    for f in np.arange(0, 1.0001, 0.08): P.append(np.c_[pr[kr], 14.1 + f * (tr - 14.1)]); N.append(np.c_[nr[kr], 0.15 + 0 * nr[kr, 0]])
    return np.vstack(P), np.vstack(N)
def render(P, N, d, W=900, H=640, s=4.6):
    d = np.array(d, float); d /= np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) if abs(d[2]) < .95 else np.array([0, 1.0, 0])
    r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r)
    c = np.array([-3, 0, 9.0]); Q_ = P - c
    a = (W / 2 + s * Q_ @ r).astype(int); b = (H / 2 - s * Q_ @ u).astype(int); dep = Q_ @ d
    n = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    vis = (n @ d) > -0.02; ok = vis & (a >= 0) & (a < W) & (b >= 0) & (b < H)
    a, b, dep, n = a[ok], b[ok], dep[ok], n[ok]
    L1 = np.array([.45, -.35, .82]); L2 = np.array([-.5, .5, .55]); L1 /= np.linalg.norm(L1); L2 /= np.linalg.norm(L2)
    sh = .30 + .58 * np.clip(n @ L1, 0, 1) + .16 * np.clip(n @ L2, 0, 1)
    o = np.argsort(dep); img = np.full((H, W), 238.0); img[b[o], a[o]] = 70 + 150 * np.clip(sh[o], 0, 1)
    return img
if __name__ == '__main__':
    out, names = sys.argv[1], sys.argv[2:] or list(OUT)
    rows = []
    for n in names:
        P, N = cloud(n)
        rows.append(np.hstack([render(P, N, VIEWS['iso']), render(P, N, VIEWS['side'], W=760, s=3.9), render(P, N, VIEWS['front'], W=620, s=3.9)]))
    Image.fromarray(np.vstack(rows).astype(np.uint8)).save(out)
