#!/usr/bin/env python3
"""Motor test reduction. python3 reduce.py readings.csv [--c 32.1 --c2 31.0 --a 29.4 --limit 70 --shunt 0.010]
CSV: config,set_v,throttle_us,scale_g,zero_g,pads_v,shunt_mv,note. config is C or A, with an optional run suffix (C1, A2).
scale_g is positive (thrust presses the pan). thrust = scale_g - zero_g. Rows with throttle_us 0 give the idle current.
Motor electrical power = pads_v x (I - I idle). U(f), U(g/W) as calc_out.txt. Standard library only."""
import argparse, csv, collections
ap = argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('--c', type=float, default=32.1); ap.add_argument('--c2', type=float, default=31.0)
ap.add_argument('--a', type=float, default=29.4); ap.add_argument('--limit', type=float, default=70); ap.add_argument('--shunt', type=float, default=0.010); a = ap.parse_args()
UF, UG = 0.011, 0.08; MARK = {3.40: 0.80, 3.15: 0.85}
D = collections.defaultdict(list)
for r in csv.DictReader(open(a.csv)):
    if r['config'].strip(): D[(r['config'].strip(), float(r['set_v']))].append({k: float(r[k]) for k in ('throttle_us', 'scale_g', 'zero_g', 'pads_v', 'shunt_mv')})
def interp(x, pts):
    pts = sorted(pts)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
out = collections.defaultdict(list)
for (cfg, v), rows in sorted(D.items()):
    i0 = [r['shunt_mv'] / 1000 / a.shunt for r in rows if r['throttle_us'] == 0]
    if not i0: print(cfg, v, 'no idle row: skipped'); continue
    i0 = sum(i0) / len(i0); R = []
    for r in rows:
        if r['throttle_us'] == 0: continue
        if abs(r['pads_v'] - v) > 0.010: print(f'{cfg} {v}: row {r["throttle_us"]:.0f} pads {r["pads_v"]:.3f} V off by over 10 mV: not used'); continue
        I = r['shunt_mv'] / 1000 / a.shunt
        if I >= 6.0: print(f'{cfg} {v}: row {r["throttle_us"]:.0f} at {I:.2f} A: not used'); continue
        R.append((r['scale_g'] - r['zero_g'], r['throttle_us'], r['pads_v'] * (I - i0)))
    for tgt in ((a.c, a.c2) if cfg[0] == 'C' else (a.a,)):
        us = interp(tgt, [(t, u) for t, u, _ in R]); p = interp(tgt, [(t, w) for t, _, w in R])
        if us is None: print(f'{cfg} {v}: {tgt} g outside the rows'); continue
        f = (us - 1000) / (10 * a.limit); s = ''
        if cfg[0] == 'C' and v in MARK and tgt == a.c:
            m = MARK[v]; s = 'PASS' if f <= m - UF else 'FAIL' if f >= m + UF else 'INDETERMINATE'
        print(f'{cfg} {v:.2f} V {tgt} g: slider {us:.0f}, f {f:.3f} +/-{UF} {s}  power {p:.2f} W, {tgt / p:.2f} +/-{UG} g/W, idle {i0:.3f} A')
        out[(cfg[0], v, tgt)].append((cfg, f, p))
for k, v in sorted(out.items()):
    if len(v) > 1:
        f = [x[1] for x in v]; p = [x[2] for x in v]; print(f'{k}: {len(v)} runs, power spread {100 * (max(p) - min(p)) / (sum(p) / len(p)):.2f} % (1 % or less), f mean {sum(f) / len(f):.3f} spread {max(f) - min(f):.3f}')
