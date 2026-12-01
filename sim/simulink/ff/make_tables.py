"""Tables of the report runs: tables.md and summary.csv. Post-processing only."""
import json, csv
import numpy as np
from agg import load, col, wilson
R = load('report'); G = {}
for (s, c, l, k, q), d in sorted(R.items(), key=lambda x: x[0][3]): G.setdefault((c, l, q), {})[k] = d
order_c = ['a', 'b10', 'b15', 'c3', 'c5', 'd3', 'd5', 'w15', 'w30', 'w15R', 'w30R', 'wa', 'waR']
order_l = ['cur','vff0','ffd0','vffT','ffdT','ffdT16','ffdT20','curR','vffTR','ffdTR','ffdTf','ffdTn','ffdT20n','ffdT20nR','orc','orcR','orcRf','orcAll']
keys = sorted(G, key=lambda g: (order_c.index(g[0]), g[2], order_l.index(g[1])))
out = []; rows = []
f = lambda x, n=2: '-' if not np.isfinite(x) else f'{x:.{n}f}'
md = lambda x: float(np.nanmedian(x)) if np.isfinite(x).any() else float('nan')
last = None
for (c, l, q) in keys:
    D = list(G[(c, l, q)].values()); n = len(D)
    fr, rm, rx, p95 = col(D, 'frac_geo'), col(D, 'rmin'), col(D, 'rmax'), col(D, 'p95')
    nofly = int(np.sum(~np.isfinite(col(D, 'rmin_air')))); ps = int(col(D, 'pass').sum()); lo, hi = wilson(ps, n)
    ko = int(np.sum(col(D, 'land_reason') == 22)); ld = int(col(D, 'land').sum()); u2 = int(np.sum(rm < 2.0))
    C = G.get((c, 'cur', q), {}); K = [k for k in G[(c, l, q)] if k in C]
    dfr = [G[(c, l, q)][k]['frac_geo'] - C[k]['frac_geo'] for k in K]; better = sum(x > 0.005 for x in dfr)
    worse2 = sum(G[(c, l, q)][k]['rmin'] < 2.0 <= C[k]['rmin'] for k in K)
    in30 = [d for d in D if 0.7 <= d['drag'] / {'c': .102, 'd': .0875}.get(c[0], .10) <= 1.3]
    bv, bd, bt = col(D, 'brake_v'), col(D, 'brake_d'), col(D, 'brake_t')
    r = dict(course=c, law=l, cond=q, n=n, not_airborne=nofly, passes=ps, pass_lo=lo, pass_hi=hi, inband_med=md(fr), inband_best=fr.max(), p95_med=md(p95), rmin_med=md(rm), rmin_min=rm.min(),
        under2=u2, landings=ld, keepout_landings=ko, rmax_med=md(rx), rmax_max=rx.max(), lost_med=md(col(D,'lost')), lost_max=col(D,'lost').max(), cap_med=md(col(D,'cap')), sat_med=md(col(D,'clampsat')), vmax_med=md(col(D,'vmax')),
        crouch_med=md(col(D,'crouch')), notup_med=md(col(D,'notup')), clip_med=md(col(D,'clip')), ask_rms_stand=md(col(D,'ask_rms_stand')), vt_rms=md(col(D,'vt_rms')), brake_v=md(bv), brake_d=md(bd), brake_d_max=float(np.nanmax(bd)) if np.isfinite(bd).any() else np.nan, brake_t=md(bt), brake_rmin_min=float(np.nanmin(col(D,'brake_rmin'))) if np.isfinite(col(D,'brake_rmin')).any() else np.nan,
        d_inband_med_vs_cur=float(np.median(dfr)) if dfr else np.nan, better_than_cur=better, newly_under2=worse2, paired_n=len(K), n30=len(in30), pass30=int(sum(d['pass'] for d in in30)), inband30=md(col(in30,'frac_geo')) if in30 else np.nan, under2_30=int(sum(d['rmin'] < 2 for d in in30)))
    rows.append(r)
if rows:
    with open('summary.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows])
for c in order_c:
    for q in ('ff', 'mc'):
        S = [r for r in rows if r['course'] == c and r['cond'] == q]
        if not S: continue
        out.append(f'\n### {c} ({q})\n\n| Law | n (not airborne) | Pass, 95 % Wilson | In band median / best | p95 err m | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Max gap median / largest m | No box median / largest | Cap / clamp share | Better than cur / newly under 2.0 of n |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
        for r in S:
            pas = f"{r['passes']}/{r['n']} [{100*r['pass_lo']:.1f}, {100*r['pass_hi']:.1f}]" if c in ('a','b10','b15','wa','waR') else 'no mark'
            out.append(f"| {r['law']} | {r['n']} ({r['not_airborne']}) | {pas} | {100*r['inband_med']:.0f} / {100*r['inband_best']:.0f} % | {f(r['p95_med'])} | {f(r['rmin_med'])} / {f(r['rmin_min'])} | {r['under2']} | {r['landings']} ({r['keepout_landings']}) | {f(r['rmax_med'])} / {f(r['rmax_max'])} | {100*r['lost_med']:.0f} / {100*r['lost_max']:.0f} % | {f(r['cap_med'])} / {f(r['sat_med'])} | {r['better_than_cur']} / {r['newly_under2']} of {r['paired_n']} |")
        if c[0] in 'cd':
            out.append('\n| Law | speed toward the person at its stop m/s | distance to under 0.2 m/s, median / largest m | time s | smallest range after the stop m | top speed m/s |\n|---|---|---|---|---|---|')
            for r in S: out.append(f"| {r['law']} | {f(r['brake_v'])} | {f(r['brake_d'])} / {f(r['brake_d_max'])} | {f(r['brake_t'])} | {f(r['brake_rmin_min'])} | {f(r['vmax_med'])} |")
open('tables.md', 'w').write('\n'.join(out) + '\n')
