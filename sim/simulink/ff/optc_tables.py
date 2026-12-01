"""Before (libfcsil_rear), A (rear2: 0.5 m/s cap), B (rearB: frame-age limit) and C (brake only, scratch library) on draws 401 to 440. Pass rules of rear_tables.py."""
import numpy as np
from agg import load, wilson
R = {'0': {k[1:]: d for k, d in load('rear').items()}, 'A': {k[1:]: d for k, d in load('rk').items()}, 'B': {k[1:]: d for k, d in load('kbB').items()}, 'C': {k[1:]: d for k, d in load('kbC').items()}}
P = {'0': {k[1:]: d for k, d in load('kb0').items()}, 'A': {k[1:]: d for k, d in load('kbA').items()}, 'B': R['B'], 'C': R['C']}
def passed(c, d):
    if c[0] == 'q': return bool(d['s13_pass']) if np.isfinite(d['s13_pass']) else False
    if c[0] == 'z': return bool(d['s14_pass']) if np.isfinite(d['s14_pass']) else False
    if c[0] == 'w': return bool(d['rmin'] >= 2.0 and not d['land'] and d['touch'] == 0)
    return bool(d['pass'])
f = lambda p, n: '%d/%d [%.0f, %.0f]' % (p, n, 100 * wilson(p, n)[0], 100 * wilson(p, n)[1])
C = ['q_E', 'q_A', 'q_B', 'z', 'a', 'b10'] + [f'{w}_{r}' for w in ('w15', 'w30') for r in 'EAB']
cells = sorted({k[:2] for k in R['C']}, key=lambda x: (C.index(x[0]), x[1]))
def rows(S, v, c, l): return [d for k, d in sorted(S[v].items()) if k[0] == c and k[1] == l]
def A(x, k): return np.array([float(d.get(k, np.nan)) for d in x])
print('| Course, law | Pass before | A | B | C | Landings before, A, B, C | Smallest range m before, A, B, C | Fastest backward before, A, B, C |\n|---|---|---|---|---|---|---|---|')
for c, l in cells:
    X = [rows(R, v, c, l) for v in '0ABC']
    print(f'| {c} {l} | ' + ' | '.join(f(sum(passed(c, d) for d in x), len(x)) for x in X) + ' | ' + ', '.join(str(int(A(x, 'land').sum())) for x in X) + ' | ' + ', '.join('%.2f' % A(x, 'rmin').min() for x in X) + ' | ' + ', '.join('%.2f' % np.nanmax(A(x, 'vback')) for x in X) + ' |')
print('\n| Walls | Contact before | A | B | C | Tail under 0.35 m before | A | B | C | Smallest tail before, A, B, C |\n|---|---|---|---|---|---|---|---|---|---|')
for c, l in cells:
    if c not in ('q_A', 'q_B') or l.endswith('_N'): continue
    X = [rows(R, v, c, l) for v in '0ABC']
    print(f'| {c} {l} | ' + ' | '.join(f(sum(bool(d['back_contact']) for d in x), len(x)) for x in X) + ' | ' + ' | '.join(f(int((A(x, 'tail_clear') < .35).sum()), len(x)) for x in X) + ' | ' + ', '.join('%.2f' % A(x, 'tail_clear').min() for x in X) + ' |')
print('\nPerson side (after 22 s; reached: plan range at or under the person half width 0.22 m plus the nose, in the air; closing is range rate over 0.1 s; landing = first DESCEND).')
print('\n| Course, law, code | Runs | Closest m median / min | Reached | Closing at reach m/s median / max | Aircraft vn at reach median / min / max | Time of reach s, median | Landings | Aircraft speed at landing start median / max | Range there median / min | Speed at touchdown median / max | Keep-out landings |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
m = lambda x, q='%.2f': (q % np.nanmedian(x)) if np.isfinite(x).any() else '-'
M = lambda x, g, q='%.2f': (q % g(x)) if np.isfinite(x).any() else '-'
for c, l in cells:
    if c[0] != 'q': continue
    for v in '0ABC':
        x = rows(P, v, c, l); h = A(x, 'q_hit') > 0
        print(f"| {c} {l} {dict(zip('0ABC', ('before', 'A', 'B', 'C')))[v]} | {len(x)} | {m(A(x,'q_rmin'))} / {M(A(x,'q_rmin'),np.nanmin)} | {f(int(h.sum()), len(x))} | {m(A(x,'q_hit_close'))} / {M(A(x,'q_hit_close'),np.nanmax)} | {m(A(x,'q_hit_vn'))} / {M(A(x,'q_hit_vn'),np.nanmin)} / {M(A(x,'q_hit_vn'),np.nanmax)} | {m(A(x,'q_hit_t'))} | {f(int(A(x,'land').sum()), len(x))} | {m(A(x,'q_l_sp'))} / {M(A(x,'q_l_sp'),np.nanmax)} | {m(A(x,'q_l_rg'))} / {M(A(x,'q_l_rg'),np.nanmin)} | {m(A(x,'q_td_sp'))} / {M(A(x,'q_td_sp'),np.nanmax)} | {int((A(x,'land_reason')==22).sum())} |")
def same(a, b): return all(f in b and (b[f] == v or (b[f] != b[f] and v != v)) for f, v in a.items())

print('\nC against before, person side, paired by draw (real differences over 0.01 m or any change of reached / landed):')
for c, l in cells:
    if c[0] != 'q': continue
    o = {k[2]: d for k, d in P['0'].items() if k[0] == c and k[1] == l}; n = {k[2]: d for k, d in P['C'].items() if k[0] == c and k[1] == l}
    print(f"{c} {l}: closer {sum(n[k]['q_rmin'] < o[k]['q_rmin'] - .01 for k in n)}, farther {sum(n[k]['q_rmin'] > o[k]['q_rmin'] + .01 for k in n)}, newly reached {sum(n[k]['q_hit'] > o[k]['q_hit'] for k in n)}, no longer reached {sum(n[k]['q_hit'] < o[k]['q_hit'] for k in n)}, newly landed {sum(n[k]['land'] > o[k]['land'] for k in n)}; tail nearer the wall by over 0.02 m {sum(n[k]['tail_clear'] < o[k]['tail_clear'] - .02 for k in n)}")
