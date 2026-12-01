"""Every pass rate of RESULTS_ff.md (ff condition) with the draws the latency rule keeps on the floor: as quoted, over airborne draws, and with those draws rerun at 140 ms."""
import numpy as np
from agg import load, wilson
R, Z = load('report'), load('lat140'); out = []
for c in ('a', 'b10', 'b15'):
    for l in ('cur', 'vff0', 'ffd0', 'vffT', 'ffdT', 'ffdT16', 'ffdT20', 'curR', 'vffTR', 'ffdTR'):
        D = {k: d for (s, c2, l2, k, q), d in R.items() if c2 == c and l2 == l and q == 'ff'}
        N = {k: d for (s, c2, l2, k, q), d in Z.items() if c2 == c and l2 == f'{l}_140'}
        air = {k: d for k, d in D.items() if np.isfinite(d['rmin_air'])}; lost = [k for k in D if k not in air]
        p = sum(bool(d['pass']) for d in D.values()); n = len(D); M = {**air, **{k: N[k] for k in lost if k in N}}; pm = sum(bool(d['pass']) for d in M.values())
        u = sum(d['rmin'] < 2 for d in D.values()); um = sum(d['rmin'] < 2 for d in M.values()); f = lambda a, b: '%d/%d [%.0f, %.0f]' % (a, b, 100 * wilson(a, b)[0], 100 * wilson(a, b)[1])
        out.append(f"| {c} | {l} | {f(p, n)} | {f(p, len(air))} | {f(pm, len(M))} | {u}/{n} | {u}/{len(air)} | {um}/{len(M)} | {sum(np.isfinite(N[k]['rmin_air']) for k in lost if k in N)} of {len(lost)} |")
open('lat140.md', 'w').write('| Course | Law | As quoted | Airborne draws only | Lost draws at 140 ms | Under 2.0 m quoted | airborne | with 140 ms | Lost draws airborne at 140 ms |\n|---|---|---|---|---|---|---|---|---|\n' + '\n'.join(out) + '\n')
