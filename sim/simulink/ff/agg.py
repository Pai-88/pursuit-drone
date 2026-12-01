"""Read runs/<stem>_w*.csv into rows; summarise. Post-processing only."""
import csv, glob, json, sys, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
def load(stem):
    R = {}
    for f in sorted(glob.glob(f'{H}/runs/{stem}_w*.csv')):
        for line in open(f):
            p = line.rstrip('\n').split(',', 5)
            if len(p) < 6: continue
            try: d = json.loads(p[5].strip('"').replace("'", '"'))
            except json.JSONDecodeError: continue
            d = {k: (float('nan') if v is None else (v if not isinstance(v, (list, dict)) else float('nan'))) for k, v in d.items()}
            R[(p[0], p[1], p[2], int(p[3]), p[4])] = d
    return R
def col(rows, k): return np.array([float(r[k]) for r in rows])
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; c = (p + z*z/2/n) / (1 + z*z/n); h = z*np.sqrt(p*(1-p)/n + z*z/4/n/n) / (1 + z*z/n)
    return max(0.0, c - h), min(1.0, c + h)
if __name__ == '__main__':
    R = load(sys.argv[1]); laws = json.load(open(f'{H}/laws_{sys.argv[1]}.json'))
    G = {}
    for (s, c, l, k, q), d in R.items(): G.setdefault((c, l, q), []).append(d)
    out = []
    for (c, l, q), rows in G.items():
        f = col(rows, 'frac_geo'); m = col(rows, 'rmin_air'); n = len(rows)
        J = f.mean() - 0.5*np.mean(m < 2.0)
        out.append((c, -J, l, q, n, f.mean(), np.median(f), np.mean(col(rows,'pass')), np.mean(m < 2.0), np.nanmedian(m), np.nanmin(m), np.median(col(rows,'p95')), np.median(col(rows,'rmax')), np.mean(col(rows,'land')), np.nanmean(col(rows,'cap')), np.nanmean(col(rows,'clampsat')), np.mean(col(rows,'ask_rms_stand')), np.mean(col(rows,'vt_rms')), np.mean(col(rows,'lost')), np.nanmean([r.get('crouch',np.nan) for r in rows]), np.nanmean([r.get('notup',np.nan) for r in rows])))
    out.sort(); last = None
    for o in out:
        if o[0] != last: print('course law n  meanfrac medfrac pass  <2.0 rmin_med rmin_min p95 rmax land cap sat askrms vtrms lost crouch notup'); last = o[0]
        L = laws.get(o[2], {})
        print(o[0], o[2], o[3], o[4], ' '.join(f'{x:.2f}' for x in o[5:]), ' '.join(f'{k}={L[k]:g}' for k in ('est','qp','tau','kp','kd','lead','kf','tau_dn','bias','clamp','nocap','rear','nofeet') if k in L))
