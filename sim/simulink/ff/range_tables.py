"""Tables of the front range study. Airborne draws only, unless n says otherwise."""
import csv, json, sys, glob, os, re
import numpy as np
from agg import load, col, wilson
from mk_range import held, CELLS
rows = []
for st in ('rs1', 'rs2', 'rs3', 'rs4', 'rs5', 'rs6', 'rs7', 'rs8', 'rs9'):
    R = load(st); G = {}
    for (s, c, l, k, q), d in R.items(): G.setdefault((c, l), []).append(d)
    for (c, l), D in G.items():
        m = re.match(r'(G\w+?_a\w+?_T\w+?)_(cur|vffT)_R(\d)(?:_s(\w+))?$', l); cc, base, rear, sp = m.groups()
        A = [d for d in D if np.isfinite(d['rmin_air'])]; n = len(A)
        mk = c in ('a', 'b10', 'b15'); ok = [bool(d['pass']) for d in A] if mk else [held(d) for d in A]
        md = lambda k: float(np.nanmedian(col(A, k))) if n else np.nan
        G0, a, cl, T = CELLS[cc]
        rows.append(dict(stage=st, course=c, G=G0, a=a, T=T, clamp=cl, law=base, rear=int(rear), sp=(sp or '').replace('p', '.'), n=len(D), n_air=n, ok=sum(ok), inband_med=md('frac_geo'),
            gap_med=md('rmax'), gap_max=max((d['rmax'] for d in A), default=np.nan), gap_at_stop_med=md('r_stop'), rmin_med=md('rmin'), rmin_min=min((d['rmin'] for d in A), default=np.nan), under2=sum(d['rmin'] < 2 for d in A),
            landings=sum(bool(d['land']) for d in A), keepout=sum(d['land_reason'] == 22 for d in A), vmax_med=md('vmax'), cap_med=md('cap'), lost_med=md('lost'), clip_med=md('clip')))
if rows:
    rows.sort(key=lambda r: (r['stage'], r['course'], r['sp'], r['law'], -r['rear'], r['G'], r['a'], -r['T']))
    with open('summary_range.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows([{k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()} for r in rows])
out = []; last = None
for r in rows:
    key = (r['stage'], r['course'], r['sp'])
    if key != last:
        out.append(f"\n### {r['stage']} course {r['course']}{' set point ' + r['sp'] + ' m' if r['sp'] else ''} ({'pass of the 90 % mark' if r['course'][0] in 'ab' else 'held'})\n\n| G m, a, T, clamp | law, rear | ok / airborne | in band | gap median / max m | gap at stop | min range median / smallest | under 2.0 | landings (keep-out) | top speed | cap share |\n|---|---|---|---|---|---|---|---|---|---|---|"); last = key
    out.append(f"| {r['G']:g}, {r['a']:g}, {r['T']:g}, {r['clamp']} | {r['law']} {'R' if r['rear'] else '-'} | {r['ok']}/{r['n_air']} | {100*r['inband_med']:.0f} % | {r['gap_med']:.1f} / {r['gap_max']:.1f} | {r['gap_at_stop_med']:.1f} | {r['rmin_med']:.2f} / {r['rmin_min']:.2f} | {r['under2']} | {r['landings']} ({r['keepout']}) | {r['vmax_med']:.2f} | {r['cap_med']:.2f} |")
open('tables_range.md', 'w').write('\n'.join(out) + '\n')
W = {}
for f in glob.glob('runs/wall_w*.csv'):
    for line in open(f):
        n, k, c, v, d = line.strip().split(','); W.setdefault(n.split('_vffT')[0], []).append((float(c), float(v), float(d)))
with open('wall.csv', 'w') as f:
    f.write('G,a,T,clamp,n,clear_min_m,clear_median_m,under_035,top_speed_median\n')
    for cc, v in W.items():
        G0, a, cl, T = CELLS[cc]; v = np.array(v); f.write(f'{G0:g},{a:g},{T:g},{cl},{len(v)},{v[:,0].min():.3f},{np.median(v[:,0]):.3f},{int((v[:,0] < .35).sum())},{np.median(v[:,1]):.2f}\n')
