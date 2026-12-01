"""Before (stem rear: libfcsil_rear.dylib) against after (argument, default rk) on draws 401 to 440. Pass rules of rear_tables.py."""
import sys
import numpy as np
from agg import load, col, wilson
st = sys.argv[1] if len(sys.argv) > 1 else 'rk'
B, A, V = load('rear'), load(st), load('rkb')
def passed(c, d):
    if c[0] == 'q': return bool(d['s13_pass']) if np.isfinite(d['s13_pass']) else False
    if c[0] == 'z': return bool(d['s14_pass']) if np.isfinite(d['s14_pass']) else False
    if c[0] == 'w': return bool(d['rmin'] >= 2.0 and not d['land'] and d['touch'] == 0)
    return bool(d['pass'])
G = {}
for (s, c, l, k, q), d in A.items(): G.setdefault((c, l), {})[k] = d
f = lambda p, n: '%d/%d [%.0f, %.0f]' % (p, n, 100 * wilson(p, n)[0], 100 * wilson(p, n)[1])
print('| Course, law | Pass before | Pass after | Lost / gained | Landings b, a | Min range med, smallest b | a | Fastest backward b, a | Fwd keep-out m/s max b, a |'); print('|---|---|---|---|---|---|---|---|---|')
T = []
for (c, l), D in G.items():
    o = {k: B[('rear', c, l, k, 'ff2')] for k in D}; n = len(D)
    pb = {k: passed(c, o[k]) for k in D}; pa = {k: passed(c, D[k]) for k in D}
    x, y = list(o.values()), list(D.values())
    r = lambda a: '%.2f / %.2f' % (np.median(col(a, 'rmin')), col(a, 'rmin').min())
    vf = lambda a: np.nanmax([d.get('q_vfwd', np.nan) for d in a]) if c[0] == 'q' else np.nan
    vb = [V[('rkb', c, l, k, 'ff2')] for k in D] if c[0] == 'q' else x
    print(f"| {c} {l} | {f(sum(pb.values()), n)} | {f(sum(pa.values()), n)} | {sum(pb[k] and not pa[k] for k in D)} / {sum(pa[k] and not pb[k] for k in D)} | {int(col(x,'land').sum())}, {int(col(y,'land').sum())} | {r(x)} | {r(y)} | {np.nanmax(col(x,'vback')):.2f}, {np.nanmax(col(y,'vback')):.2f} | {vf(vb):.3f}, {vf(y):.3f} |")
    if c in ('q_A', 'q_B', 'w15_A', 'w15_B', 'w30_A', 'w30_B'): T.append((c, l, x, y, n))
print('\n| Course, law | Tail 0.35 m or more b | a | Tail under 0.35 b, a | Contact b | Contact a | Tail smallest / median b | a | Forward lean over 0.5 deg under 1.5 m range in FOLLOW b, a |'); print('|---|---|---|---|---|---|---|---|---|')
for c, l, x, y, n in T:
    t = lambda a: col(a, 'tail_clear'); g = lambda a: int((t(a) >= .35).sum()); u = lambda a: int((t(a) < .35).sum()); m = lambda a: '%.2f / %.2f' % (t(a).min(), np.median(t(a)))
    h = lambda a: int(sum(d.get('q_fwd', 0) > .5 for d in a)); kc = lambda a: int(sum(bool(d['back_contact']) for d in a))
    print(f"| {c} {l} | {f(g(x), n)} | {f(g(y), n)} | {u(x)}, {u(y)} | {f(kc(x), n)} | {f(kc(y), n)} | {m(x)} | {m(y)} | {h(x)}, {h(y)} |")
