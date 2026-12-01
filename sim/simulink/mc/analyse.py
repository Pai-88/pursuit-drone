"""mc/runs/*.csv + draws.csv -> summary.csv and the tables of RESULTS_mc.md (stdout). Complete draws only."""
import csv, json, glob, math, collections, pathlib, sys
import numpy as np
H = pathlib.Path(__file__).resolve().parent
def wil(p, n, z=1.96):
    if n == 0: return (0, 1)
    f = p / n; d = 1 + z*z/n; c = (f + z*z/2/n)/d; w = z*math.sqrt(f*(1-f)/n + z*z/4/n/n)/d
    return max(0, c - w), min(1, c + w)
rows = {}
for f in sorted(glob.glob(str(H / 'runs' / 'runs_w*.csv'))):
    for r in csv.reader(open(f), quotechar='"'):
        if len(r) != 8: continue
        try: js = json.loads(r[7].replace("'", '"'))
        except ValueError: continue
        rows[(int(r[0]), r[1])] = dict(p=r[2] == '1', rq=float(r[3]), mg=float(r[4]), air=r[5] == '1', js=js)
ids = list(dict.fromkeys(k[1] for k in rows))
SUP = ('s05_dropout_go@clr', 's05_dropout_b@clr')
main = [i for i in ids if i not in SUP]
ks = collections.Counter(k[0] for k in rows)
full = sorted(k for k in ks if k > 0 and all((k, i) in rows for i in main))
ALL = full
D = {int(float(d['k'])): d for d in csv.DictReader(open(H / 'draws.csv'))}
P = ['m','ts','tauT','tauR','drag','cgx','cgy','vbat','seed_err','rsig','rbias','flown','vib','tofrel','tofabs','fbias','lat','boxs','rdrop','fdrop','wmag']
X = {p: np.array([float(D[k][p]) for k in full]) for p in P}
X['wN'] = np.array([float(D[k]['wmag']) * math.cos(float(D[k]['wdir'])) for k in full])
X['wE'] = np.array([float(D[k]['wmag']) * math.sin(float(D[k]['wdir'])) for k in full])
X['|rbias|'] = abs(X['rbias'])
XA = X
def rank(a): return np.argsort(np.argsort(a)).astype(float)
def spear(a, b):
    ra, rb = rank(a), rank(b)
    return 0 if ra.std() == 0 or rb.std() == 0 else float(np.corrcoef(ra, rb)[0, 1])
def top(y, n=3):
    c = sorted(((spear(X[p], y), p) for p in X), key=lambda t: -abs(t[0]))[:n]
    return ', '.join('%s %+.2f' % (p, r) for r, p in c)
RS = {11:'LINK',12:'STALE',13:'VISION',15:'HOLDREQ',16:'LANDREQ',17:'BATCAP',18:'BATLAND',19:'TOFBLIND',21:'KEEPOUT',22:'KO_LAND',23:'RANGELOST',24:'TIP',25:'CONTACT',10:'TOABORT',2:'FCSILENT',28:'HANDBACK',9:'NOHEIGHT'}
print('complete draws', len(full), 'max', max(full) if full else 0, 'runs', len(rows), 'cases', len(ids))
out = []
for i in ids:
    full = [k for k in ALL if (k, i) in rows]; ix = [ALL.index(k) for k in full]
    X = {p: v[ix] for p, v in XA.items()}
    if not full: continue
    R = [rows[(k, i)] for k in full]; n = len(R)
    ok = np.array([r['p'] for r in R]); air = np.array([r['air'] for r in R])
    val = ok & air
    rq = np.array([r['rq'] for r in R]); mg = np.array([r['mg'] for r in R])
    nom = rows.get((0, i))
    a, b = wil(val.sum(), n); c = None
    hq = not np.all(np.isnan(rq))
    rv = (np.nan_to_num(rq) > 0.5) & air
    fin = mg[np.isfinite(mg) & air]
    rc = collections.Counter(RS.get(r['js'].get('lv_reason'), str(r['js'].get('lv_reason'))) for r, v in zip(R, val) if not v)
    drv = top(val.astype(float)) if 0 < val.sum() < n else ''
    m2 = np.where(np.isfinite(mg), mg, -9.)
    rec = dict(case=i, nominal='' if nom is None else ('pass' if nom['p'] else 'FAIL'), n=n, pass_orig=int(ok.sum()), airborne=int(air.sum()),
      pass_air=int(val.sum()), rate=val.mean(), lo=a, hi=b, pass_corr=int(rv.sum()) if hq else '',
      corr_lo=wil(rv.sum(), n)[0] if hq else '', corr_hi=wil(rv.sum(), n)[1] if hq else '',
      mg_nom=nom['mg'] if nom else '', mg_min=fin.min() if len(fin) else '', mg_p05=np.percentile(fin, 5) if len(fin) else '', mg_med=np.median(fin) if len(fin) else '',
      rho_pass=drv, rho_margin=top(m2), fail_first_exit=dict(rc))
    out.append(rec)
    q = lambda v: '%.2f' % v if isinstance(v, float) else str(v)
    print('%-24s nom %-4s n %d orig %3d air %3d valid %3d %.3f [%.3f %.3f] corr %s | mg nom %s min %s p5 %s med %s | pass~ %s | mg~ %s | %s' % (
      i, rec['nominal'], n, rec['pass_orig'], rec['airborne'], rec['pass_air'], rec['rate'], a, b, rec['pass_corr'], q(rec['mg_nom']), q(rec['mg_min']), q(rec['mg_p05']), q(rec['mg_med']), drv, rec['rho_margin'], dict(rc)))
w = csv.DictWriter(open(H / 'summary.csv', 'w'), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

f3 = lambda v: '-' if v == '' or (isinstance(v, float) and not np.isfinite(v)) else ('%.2f' % v)
with open(H / 'table.md', 'w') as g:
    g.write('| Case | Nominal | n | Pass, criterion as written | Not flying at the stimulus | Counted pass | Rate, 95 % Wilson | Corrected criterion | Margin nominal / 5th pct / min |\n|---|---|---|---|---|---|---|---|---|\n')
    for r in out:
        c = '-' if r['pass_corr'] == '' else '%d/%d, %.1f %% [%.1f, %.1f]' % (r['pass_corr'], r['n'], 100*r['pass_corr']/r['n'], 100*r['corr_lo'], 100*r['corr_hi'])
        g.write('| %s | %s | %d | %d | %d | %d/%d | %.1f %% [%.1f, %.1f] | %s | %s / %s / %s |\n' % (r['case'], r['nominal'], r['n'], r['pass_orig'], r['n']-r['airborne'], r['pass_air'], r['n'], 100*r['rate'], 100*r['lo'], 100*r['hi'], c, f3(r['mg_nom']), f3(r['mg_p05']), f3(r['mg_min'])))
