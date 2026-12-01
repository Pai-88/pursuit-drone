#!/usr/bin/env python3
"""Summary tables from results.csv (c14). Design calculation only. Prints; writes summary_tables.txt."""
import csv, os
import numpy as np
import wc_gen as G
H = G.H; R = list(csv.DictReader(open(os.path.join(H, "results.csv")))); D = {r["id"]: r for r in R}
f = lambda r, k: float(r[k]); out = []
p = lambda *a: (out.append(" ".join(str(x) for x in a)), print(*a))
LIM = [("MaixCAM min < 4.40", lambda r: f(r, "mxmin") < 4.40), ("MaixCAM 1us avg min < 4.40", lambda r: f(r, "mxfmin") < 4.40), ("MaixCAM min < 2.5 (70418 board only)", lambda r: f(r, "mxmin") < 2.5),
  ("flow instant < 4.5", lambda r: f(r, "flmin") < 4.5), ("flow 1us avg < 4.5", lambda r: f(r, "flfmin") < 4.5), ("UART away < 0", lambda r: f(r, "uart_away") < 0), ("UART away < 0.40", lambda r: f(r, "uart_away") < .4), ("UART along < 0", lambda r: f(r, "uart_along") < 0),
  ("5V_IN max > 5.5", lambda r: f(r, "vimax") > 5.5), ("5V_IN 1us max > 5.5", lambda r: f(r, "vifmax") > 5.5), ("MaixCAM max > 5.5", lambda r: f(r, "mxmax") > 5.5), ("MaixCAM 1us max > 5.5", lambda r: f(r, "mxfmax") > 5.5),
  ("flow max > 5.5", lambda r: f(r, "flmax") > 5.5), ("flow 1us max > 5.5", lambda r: f(r, "flfmax") > 5.5), ("5 V pad to Matrix gnd > 5.5", lambda r: f(r, "v5max") > 5.5), ("XIAO VIN max > 5.5", lambda r: f(r, "xvmax") > 5.5)]
L = [r for r in R if r["id"][0] == "L"]; A = [r for r in L if not r["id"].endswith("_22u")]; B = [r for r in L if r["id"].endswith("_22u")]
sets = [("all", lambda r: True), ("set point 4.90 to 5.10", lambda r: 4.9 <= f(r, "vref") <= 5.1), ("set point >= 4.90, lead <= 10 nH", lambda r: f(r, "vref") >= 4.9 and f(r, "lself") <= 10e-9), ("lead <= 10 nH", lambda r: f(r, "lself") <= 10e-9), ("24 A-ish, ib >= 20", lambda r: f(r, "ib") >= 20)]
p("draws, no cap", len(A), "with 22u", len(B))
for nm, s in sets:
    for lab, X in (("none", A), ("22u", B)):
        Y = [r for r in X if s(r)]
        if not Y: continue
        p(f"\n[{nm}] {lab} n={len(Y)}")
        for k in ("mxmin", "mxfmin", "flmin", "flfmin", "uart_away", "uart_along", "xvmin", "padmin"):
            v = np.array([f(r, k) for r in Y]); p(f"  {k} min {v.min():.3f} med {np.median(v):.3f} max {v.max():.3f}  at {Y[int(v.argmin())]['id']}")
        for k in ("vimax", "vifmax", "mxmax", "mxfmax", "flmax", "flfmax", "xpmax", "xvmax", "v5max", "padmax", "mgmax"):
            v = np.array([f(r, k) for r in Y]); p(f"  {k} max {v.max():.3f} med {np.median(v):.3f}  at {Y[int(v.argmax())]['id']}")
        for n, t in LIM: c = sum(t(r) for r in Y); p(f"  {n}: {c}/{len(Y)} = {100 * c / len(Y):.0f} %")
def drivers(X, y, k="mxmin"):
    names = [q for q in G.K if q != "mode"]; M = []
    for q in names:
        v = np.array([f(r, q) for r in X]); v = np.log(v) if G.P[q][3] == "log" else v; M.append((v - v.mean()) / v.std())
    for m in (1, 2): v = np.array([float(int(f(r, "mode")) == m) for r in X]); M.append((v - v.mean()) / v.std()); names = names + [G.MODES[m]]
    M = np.array(M).T; rk = lambda a: a.argsort(0).argsort(0).astype(float); z = y - y.mean(); b = np.linalg.lstsq(M, z, rcond=None)[0]; r2 = 1 - ((z - M @ b) ** 2).sum() / (z ** 2).sum()
    return r2, sorted(zip(names, b), key=lambda t: -abs(t[1]))
for k in ("mxmin", "flfmin", "uart_away", "mxmax", "vimax"):
    r2, d = drivers(A, np.array([f(r, k) for r in A])); p(f"\ndrivers {k}: R2 {r2:.2f} " + ", ".join(f"{n} {v * 1e3:+.0f} mV/sd" for n, v in d[:8]))
    r2, d = drivers(B, np.array([f(r, k) for r in B])); p(f"  with 22u: R2 {r2:.2f} " + ", ".join(f"{n} {v * 1e3:+.0f} mV/sd" for n, v in d[:6]))
pr = [(f(D[r["id"]], "mxmin"), f(D[r["id"] + "_22u"], "mxmin"), f(D[r["id"]], "mxmax"), f(D[r["id"] + "_22u"], "mxmax"), f(r, "cmx")) for r in A if r["id"] + "_22u" in D]
q = np.array(pr); g = q[:, 1] - q[:, 0]
p(f"\n22u pairs {len(q)}: gain min {g.min():.3f} med {np.median(g):.3f} max {g.max():.3f}; fixes {((q[:,0]<4.4)&(q[:,1]>=4.4)).sum()} breaks {((q[:,0]>=4.4)&(q[:,1]<4.4)).sum()}; max-pin change med {np.median(q[:,3]-q[:,2]):+.3f} worst {(q[:,3]-q[:,2]).max():+.3f}")
for lo, hi in ((4.7e-6, 1e-5), (1e-5, 2e-5), (2e-5, 3.1e-5)):
    s = (q[:, 4] >= lo) & (q[:, 4] < hi); p(f"  Cmx {lo*1e6:.1f}-{hi*1e6:.0f}u n={s.sum()} gain med {np.median(g[s]):.3f} fail none {(q[s,0]<4.4).mean():.2f} 22u {(q[s,1]<4.4).mean():.2f}")
for lo, hi in ((4.75, 4.85), (4.85, 4.95), (4.95, 5.05), (5.05, 5.15), (5.15, 5.25)):
    X = [r for r in A if lo <= f(r, "vref") < hi]; Y = [r for r in B if lo <= f(r, "vref") < hi]
    if X and Y: p(f"  set {lo}-{hi}: n {len(X)}, fail 4.40 none {sum(f(r,'mxmin')<4.4 for r in X)}, 22u {sum(f(r,'mxmin')<4.4 for r in Y)}; >5.5 at MaixCAM {sum(f(r,'mxmax')>5.5 for r in X)}, at 5V_IN {sum(f(r,'vimax')>5.5 for r in X)}")
p("\ncorners and other points")
for r in R:
    if r["id"][0] != "L": p(f"{r['id']:34s} mx {f(r,'mxmin'):.3f}/{f(r,'mxmax'):.3f} 1us {f(r,'mxfmin'):.3f}/{f(r,'mxfmax'):.3f} fl {f(r,'flmin'):.3f}/{f(r,'flmax'):.3f} flf {f(r,'flfmin'):.3f}/{f(r,'flfmax'):.3f} vi max {f(r,'vimax'):.3f} uart {f(r,'uart_away'):.3f}/{f(r,'uart_along'):.3f} padmin {f(r,'padmin'):.2f}")
open(os.path.join(H, "summary_tables.txt"), "w").write("\n".join(out) + "\n")
