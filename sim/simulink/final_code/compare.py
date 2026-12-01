#!/usr/bin/env python3
"""compare.py OUTDIR: recorded out/sil against pre (29 Nov code) and now, every case and numeric metric. Writes cases.csv, changed.csv."""
import csv, json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; O = pathlib.Path(sys.argv[1]); REC = H.parent / 'out' / 'sil'
def load(p): return json.loads(p.read_text())
def flat(d, k=''):
    for a, b in d.items():
        if isinstance(b, dict): yield from flat(b, k + a + '.')
        elif isinstance(b, list):
            for i, x in enumerate(b): yield f'{k}{a}[{i}]', x
        else: yield k + a, b
def diff(a, b):
    A, B, out = dict(flat(a['metrics'])), dict(flat(b['metrics'])), []
    for k in sorted(set(A) | set(B)):
        x, y = A.get(k), B.get(k)
        if x == y or (x is None and y is None): continue
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            if abs(x - y) <= 1e-9 * max(abs(x), 1e-9): continue
        out.append((k, x, y))
    return out
EX = [p.stem for p in sorted(REC.glob('*.json'))]
main = sorted(p.stem for p in (H.parent / 'out' / 'sil_frameB').glob('*.json'))          # the existing 77
rows, ch = [], []
for c in EX:
    r = load(REC / (c + '.json')); v = {}
    for t in ('pre', 'now'):
        p = O / t / (c + '.json'); v[t] = load(p) if p.exists() else None
    d0 = diff(r, v['pre']) if v['pre'] else None; d1 = diff(v['pre'], v['now']) if v['pre'] and v['now'] else None
    f = lambda x: '' if x is None else ('pass' if x['pass'] else 'FAIL')
    rows.append([c, int(c in main), f(r), f(v['pre']), f(v['now']), '' if d0 is None else len(d0), '' if d1 is None else len(d1), len(dict(flat(r['metrics'])))])
    for k, x, y in d0 or []: ch.append([c, 'recorded', 'pre', k, x, y])
    for k, x, y in d1 or []: ch.append([c, 'pre', 'now', k, x, y])
w = csv.writer(open(H / 'cases.csv', 'w')); w.writerow('case,existing_77,recorded,pre,now,metrics_differ_recorded_pre,metrics_differ_pre_now,metrics'.split(',')); w.writerows(rows)
w = csv.writer(open(H / 'changed.csv', 'w')); w.writerow('case,from,to,metric,value_from,value_to'.split(',')); w.writerows(ch)
for s, sel in (('existing', [r for r in rows if r[1]]), ('new', [r for r in rows if not r[1]])):
    print(s, len(sel), {n: (sum(r[i] == 'pass' for r in sel), sum(r[i] == 'FAIL' for r in sel)) for n, i in (('recorded', 2), ('pre', 3), ('now', 4))})
print('recorded vs pre differ:', [r[0] for r in rows if r[5]]); print('pre vs now differ:', [(r[0], r[6]) for r in rows if r[6]])
print('flag changes pre to now:', [(r[0], r[3], r[4]) for r in rows if r[3] != r[4]])
print('FAIL now:', [r[0] for r in rows if r[4] == 'FAIL'])
