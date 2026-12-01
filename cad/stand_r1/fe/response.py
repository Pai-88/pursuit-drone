# mode 'free' in the tag: free-free modes, foot on 6 foam pads (24.4 N/mm total, 5 dia, 4 layers, E 0.83 MPa, est, cad/frame_b/params.json); reads the pad force.
# Foot reaction and hub motion for a rotating unbalance, by modal sum of the fixed-foot modes (mass-normalised, CalculiX).
# python3 response.py <work> <tag> ; damping ratio 0.02 (est). Unbalance unit: 0.01 g mm, (est) scale only.
import sys, re, json, math, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.dont_write_bytecode = True
from params import *
W, tag = sys.argv[1:3]
d = open(f'{W}/{tag}.dat').read()
fr = [float(m.group(1)) for m in re.finditer(r'^\s+\d+\s+[-\d.E+]+\s+[-\d.E+]+\s+([-\d.E+]+)\s+[-\d.E+]+\s*$', d, re.M)]
pf = []
blk = d[d.index('P A R T I C I P A T I O N'):]
for m in re.finditer(r'^\s+(\d+)\s+([-\d.E+]+)\s+([-\d.E+]+)\s+([-\d.E+]+)\s+[-\d.E+]+\s+[-\d.E+]+\s+[-\d.E+]+\s*$', blk, re.M):
    pf.append([float(m.group(k)) for k in (2, 3, 4)])
    if len(pf) == len(fr): break
nodes = {}; hub = None; phi = []; pads = []; PAD = []
sec = None; cur = []
for ln in open(f'{W}/{tag}.frd'):
    if ln.startswith('    2C'): sec = 'n'; continue
    if ln.startswith(' -4  DISP'): sec = 'd'; cur = []; pd_ = {}; continue
    if ln.startswith(' -3'):
        if sec == 'd': phi.append(np.mean(cur, axis=0)); PAD.append([pd_[n] for n in pn])
        if sec == 'n':
            zt = ZY + ARM_T; hub = {n for n, x in nodes.items() if math.hypot(x[0], x[1]) < 6.01 and zt - POD_T - 9.25 < x[2] < zt - POD_T + 0.01}
            pn = [min((n for n in nodes if abs(nodes[n][2]) < 1e-4), key=lambda n: math.hypot(nodes[n][0] - 32 * math.cos(k * math.pi / 3 + .5), nodes[n][1] - 32 * math.sin(k * math.pi / 3 + .5))) for k in range(6)]
        sec = None; continue
    if ln.startswith(' -1') and sec: 
        n = int(ln[3:13]); v = [float(ln[13 + 12 * k:25 + 12 * k]) for k in range(3)]
        if sec == 'n': nodes[n] = v
        else:
            if n in hub: cur.append(v)
            if n in pn: pd_[n] = v
FREE = '_free_' in tag; K = 24.4e3 / 6
phi = np.array(phi[:len(fr)]); PAD = np.array(PAD[:len(fr)]); fr = np.array(fr)
if FREE:  # units: ccx tonne, so phi is per sqrt(tonne) and forces in N with mm
    fr = np.where(np.abs(fr) < 5, 0, fr)
pf = np.array(pf); w0 = 2 * np.pi * fr; z = 0.02
def resp(f):
    w = 2 * np.pi * f; F = 0.01e-6 * w * w           # N, 0.01 g mm
    q = (phi[:, 0] + 1j * phi[:, 1]) * F / (w0 ** 2 - w ** 2 + 2j * z * w0 * w); u = phi.T @ q
    if FREE: P = np.einsum('mpk,m->pk', PAD, q) * K / 1000; V = abs(P[:, 2].sum()); S = abs(P[:, :2].sum(0)).max()
    else: R = pf.T @ (q * w0 ** 2); V = abs(R[2]); S = abs(R[:2]).max()
    return abs(u[:2]).max(), S, V
g = 9.80665e-3
print(tag, 'modes', [round(float(x), 1) for x in fr]); print('rpm | Hz | hub um | side gf | vertical gf, per 0.01 g mm of unbalance')
for rpm in (15000, 20000, 25000, 28100, 30000, 31600, 33300, 35000, 36940, 40000, 43000):
    r = resp(rpm / 60); print(rpm, round(rpm / 60, 1), round(r[0] * 1000, 2), round(r[1] / g, 2), round(r[2] / g, 3))
band = np.arange(150, 721, 1.0); R = [resp(f) for f in band]
for k, nm in ((1, 'side'), (2, 'vertical')):
    p, f = max((r[k], f) for r, f in zip(R, band)); print('peak', nm, round(p / g, 3), 'gf at', f, 'Hz')
