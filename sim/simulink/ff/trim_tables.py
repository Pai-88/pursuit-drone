# Tables of TRIM_DESIGN.md from runs/trim[ST]_w*.csv. S = shipped, V = vision rule off, T = V plus the trim.
import glob, json, ast, statistics as st
D = {}
for stem in ('trimS', 'trimT'):
    for f in glob.glob(f'runs/{stem}_w*.csv'):
        for l in open(f):
            a, b = l.rstrip('\n').split(',"', 1)
            _, c, law, k, _ = a.split(',')
            r = json.loads(b[:-1].replace("'", '"'))
            base, x = law.split('_')
            D.setdefault((c, base, 'T' if stem == 'trimT' else {'S': 'S', 'O': 'V'}[x]), {})[int(k)] = r
def q(v, f):
    v = sorted(x for x in v if x is not None); return v[max(0, min(len(v) - 1, int(f * len(v))))] if v else float('nan')
out = ['| Course | Law | Var | n | Landed | In band median % | Under 2.0 m | Mark passed | Back speed p95 m/s | Back speed max | Tail contact | Person reached it |', '|' + '---|' * 12]
for c in ['w15', 'w30', 'w15_B', 'w30_B', 'a', 'b10', 'q_E', 'q_B']:
    for b in ('cur', 'vffT'):
        for v in 'SVT':
            R = list(D.get((c, b, v), {}).values())
            if not R: continue
            qh = sum(bool(r.get('q_hit')) for r in R) if c[0] == 'q' else '-'
            out.append(f"| {c} | {b} | {v} | {len(R)} | {sum(r['land'] for r in R)} | {100*st.median(r['frac_geo'] for r in R):.0f} | {sum((r['rmin_air'] or 9) < 2 for r in R)} | {sum(bool(r['pass']) for r in R)} | {q([r['vback'] for r in R], .95):.3f} | {max(r['vback'] for r in R):.3f} | {sum(bool(r['back_contact']) for r in R)} | {qh} |")
open('tables_trim.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
