"""Tables of the realistic rear sensor study."""
import csv, json, re
import numpy as np
from agg import load, col, wilson
R = load('rear'); O = load('rearold'); G = {}
for (s, c, l, k, q), d in list(R.items()) + list(O.items()): G.setdefault((c, l), {})[k] = d
def passed(c, d):
    if c[0] == 'q': return bool(d['s13_pass']) if np.isfinite(d['s13_pass']) else False
    if c[0] == 'z': return bool(d['s14_pass']) if np.isfinite(d['s14_pass']) else False
    if c[0] == 'w': return bool(d['rmin'] >= 2.0 and not d['land'] and d['touch'] == 0)     # working rule: 2.0 m held, no landing
    return bool(d['pass'])
rows = []
for (c, l), D in G.items():
    A = list(D.values()); n = len(A); p = sum(passed(c, d) for d in A); lo, hi = wilson(p, n)
    rmin = col(A, 'rmin'); tc = col(A, 'tail_clear')
    rows.append(dict(course=c, law=l, n=n, passes=p, lo=lo, hi=hi, airborne=sum(np.isfinite(d['rmin_air']) for d in A), inband_med=float(np.median(col(A, 'frac_geo'))), under2=int((rmin < 2).sum()), rmin_min=float(rmin.min()), rmin_med=float(np.median(rmin)),
        landings=int(sum(bool(d['land']) for d in A)), keepout=int(sum(d['land_reason'] == 22 for d in A)), tail_min=float(np.nanmin(tc)) if np.isfinite(tc).any() else np.nan, tail_under_035=int((tc < .35).sum()), wall_contact=int(sum(bool(d['back_contact']) for d in A)),
        false_block=float(np.nanmean(col(A, 'false_block'))), false_clear=float(np.nanmean(col(A, 'false_clear'))), false_clear_max=float(np.nanmax(col(A, 'false_clear'))), vnc=float(np.nanmean(col(A, 'vnc'))), backing=float(np.nanmean(col(A, 'backing'))), vback_max=float(np.nanmax(col(A, 'vback')))))
o = ['a', 'b10', 'b15', 'w15_E', 'w15_A', 'w15_B', 'w30_E', 'w30_A', 'w30_B', 'q_E', 'q_A', 'q_B', 'z']
lo_ = ['cur_N', 'cur_I', 'cur_R', 'vffT_N', 'vffT_I', 'vffT_R', 'oldc_I', 'old_N', 'old_I']
rows.sort(key=lambda r: (o.index(r['course']), lo_.index(r['law'])))
with open('summary_rear.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows([{k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows])
out, last = [], None
for r in rows:
    if r['course'] != last:
        out.append(f"\n### {r['course']}\n\n| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |\n|---|---|---|---|---|---|---|---|---|---|---|"); last = r['course']
    out.append(f"| {r['law']} | {r['passes']}/{r['n']} [{100*r['lo']:.0f}, {100*r['hi']:.0f}] | {100*r['inband_med']:.0f} % | {r['rmin_med']:.2f} / {r['rmin_min']:.2f} | {r['under2']} | {r['landings']} ({r['keepout']}) | {r['tail_min']:.2f} | {r['tail_under_035']} / {r['wall_contact']} | {100*r['false_block']:.1f} / {100*r['false_clear']:.1f} % | {100*r['vnc']:.1f} % | {r['vback_max']:.2f} |")
open('tables_rear.md', 'w').write('\n'.join(out) + '\n')
# the gain kept and paired changes
P = {(r['course'], r['law']): r for r in rows}; g = []
for c in o:
    for b in ('cur', 'vffT'):
        if (c, f'{b}_R') not in P: continue
        N, I, X = (P[(c, f'{b}_{s}')] for s in 'NIR')
        KI, KR = G[(c, f'{b}_I')], G[(c, f'{b}_R')]; ks = [k for k in KI if k in KR]
        lost = sum(passed(c, KI[k]) and not passed(c, KR[k]) for k in ks); gained = sum(passed(c, KR[k]) and not passed(c, KI[k]) for k in ks)
        dk = I['passes'] - N['passes']; g.append((c, b, N['passes'], I['passes'], X['passes'], lost, gained, (X['passes'] - N['passes']) / dk if dk else float('nan'), N['under2'], I['under2'], X['under2'], N['landings'], I['landings'], X['landings']))
with open('gain_rear.csv', 'w') as f:
    f.write('course,law,pass_none,pass_ideal,pass_real,ideal_pass_real_fail,real_pass_ideal_fail,share_of_gain_kept,under2_none,under2_ideal,under2_real,land_none,land_ideal,land_real\n')
    for x in g: f.write(','.join(str(round(v, 3) if isinstance(v, float) else v) for v in x) + '\n')
