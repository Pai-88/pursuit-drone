"""Results of rotorDisk cases (gen3d.py layout, rotor_model rotorDisk) and the three-mesh grid-convergence study.

    python3 post_rd.py CASE [CASE ...] [--window 300]          -> one table per case
    python3 post_rd.py --gci COARSE MEDIUM FINE                -> grid-convergence index (Celik et al. 2008, ASME JFE)

Only solver output is read: "Effective lift" of each rotor per iteration (log.simpleFoam), torque and power of each rotor
at the write times (postProcessing/loads_r*, stock exprField and volFieldValue function objects), forces on the patch
groups (postProcessing/F_*, stock forces function object, rho 1.2 kg/m3, N, body axes, moments about the centre of
gravity) and the residuals. Window: the last WINDOW iterations; spread = max - min over it. No model, no fitting of data
beyond the published Richardson and GCI formulas; those are calc from the CFD values and are marked so in the tables.
"""
import glob
import json
import math
import os
import re
import sys

NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
RHO = 1.2


def lifts(case, nrot=4):
    v = [float(l.split("=")[1]) for l in open(f"{case}/log.simpleFoam", errors="replace") if "Effective lift" in l]
    n = len(v) // nrot
    return [v[i * nrot:(i + 1) * nrot] for i in range(n)]


def loads(case, r):
    out = {}
    for f in sorted(glob.glob(f"{case}/postProcessing/loads_{r}/*/*.dat")):
        for l in open(f):
            if l.startswith("#") or not l.strip():
                continue
            v = [float(x) for x in NUM.findall(l)]
            out[int(v[0])] = v[1:4]
    return [out[k] for k in sorted(out)]


def force(case, g):
    rows = {}
    for f in sorted(glob.glob(f"{case}/postProcessing/{g}/*/force.dat")):
        for l in open(f):
            if l.startswith("#") or not l.strip():
                continue
            v = [float(x) for x in NUM.findall(l)]
            rows[int(v[0])] = v
    return rows


def moment(case, g):
    rows = {}
    for f in sorted(glob.glob(f"{case}/postProcessing/{g}/*/moment.dat")):
        for l in open(f):
            if l.startswith("#") or not l.strip():
                continue
            v = [float(x) for x in NUM.findall(l)]
            rows[int(v[0])] = v
    return rows


def stats(vals):
    m = sum(vals) / len(vals)
    return m, max(vals) - min(vals)


def summarise(case, W):
    th = lifts(case)
    n = len(th)
    win = th[-W:]
    res = {"case": os.path.basename(case), "iterations": n, "cells": json.load(open(f"{case}/case.json")).get("cells")}
    res["T"] = [stats([t[k] for t in win]) for k in range(4)]
    res["T_tot"] = stats([sum(t) for t in win])
    P = []
    for k in range(4):
        ld = loads(case, f"r{k + 1}")
        P.append(ld[-1] if ld else [float("nan")] * 3)
    res["Q"] = [p[1] for p in P]
    res["P"] = [p[2] for p in P]
    res["P_tot"] = sum(res["P"])
    res["groups"] = {}
    for d in sorted(glob.glob(f"{case}/postProcessing/F_*")):
        g = os.path.basename(d)
        rows = force(case, g)
        ks = [k for k in sorted(rows) if k > n - W]
        if not ks:
            continue
        mm = [stats([rows[k][1 + a] for k in ks]) for a in range(3)]
        mo = moment(case, g)
        mks = [k for k in ks if k in mo]
        res["groups"][g[2:]] = {"F": mm, "M": [stats([mo[k][1 + a] for k in mks]) for a in range(3)] if mks else None}
    fb = res["groups"].get("body")
    res["F_total_z"] = stats([sum(t) + 0 for t in win])
    # total vertical force from iteration-matched samples of rotor thrust and body force
    rows = force(case, "F_body")
    tot = [sum(th[k - 1]) + rows[k][3] for k in rows if n - W < k <= n]
    res["F_total_z"] = stats(tot) if tot else res["T_tot"]
    res["residuals"] = {}
    for l in open(f"{case}/log.simpleFoam", errors="replace"):
        m = re.match(r"\s*\S*\s*Solving for (\w+), Initial residual = ([^,]+)", l)
        if m:
            res["residuals"][m.group(1)] = float(m.group(2))
    return res


def show(res):
    t = res
    print(f"{t['case']}: {t['iterations']} its, {t['cells']} cells")
    print("  thrust per rotor N " + " ".join(f"{m:.4f}+-{s:.4f}" for m, s in t["T"]) + f"; sum {t['T_tot'][0]:.4f}")
    print("  torque N m " + " ".join(f"{q:.6f}" for q in t["Q"]) + "; power W " + " ".join(f"{p:.3f}" for p in t["P"]) + f"; sum {t['P_tot']:.3f}")
    for g, d in t["groups"].items():
        f = d["F"]
        print(f"  {g:8s} F {f[0][0]:+.4f} {f[1][0]:+.4f} {f[2][0]:+.4f}  spread {f[2][1]:.4f}"
              + (f"  M {d['M'][0][0]:+.5f} {d['M'][1][0]:+.5f} {d['M'][2][0]:+.5f}" if d["M"] else ""))
    print(f"  total vertical {t['F_total_z'][0]:.4f} (spread {t['F_total_z'][1]:.4f}); residuals "
          + " ".join(f"{k} {v:.1e}" for k, v in t["residuals"].items()))


def gci(cases, W):
    """Celik et al. 2008: 1 fine, 2 medium, 3 coarse. r21 = (N1/N2)^(1/3), r32 = (N2/N3)^(1/3), e21 = phi2 - phi1,
    e32 = phi3 - phi2. Converging needs 0 < e21/e32 < 1, and differences above the iteration spread. When either fails
    the observed order has no meaning and no GCI is given; the medium to fine difference and the spread are."""
    s = [summarise(c, W) for c in cases]
    N = [int(os.popen(f"grep -m1 'cells:' {c}/log.checkMesh").read().split()[-1]) for c in cases]
    print("cells", N)
    r32 = (N[1] / N[0]) ** (1 / 3)
    r21 = (N[2] / N[1]) ** (1 / 3)
    print(f"effective refinement ratios: medium to fine r21 {r21:.3f}, coarse to medium r32 {r32:.3f}")
    keys = {"thrust sum N": lambda d: d["T_tot"], "airframe F_z N": lambda d: d["groups"]["body"]["F"][2],
            "total F_z N": lambda d: d["F_total_z"], "rotor power sum W": lambda d: (d["P_tot"], float("nan"))}
    for name, f in keys.items():
        (p3, s3), (p2, s2), (p1, s1) = f(s[0]), f(s[1]), f(s[2])
        e32, e21 = p3 - p2, p2 - p1
        spread = max(s1, s2, s3)
        head = (f"{name}: coarse {p3:.4f} medium {p2:.4f} fine {p1:.4f}; e32 {e32:+.4f} e21 {e21:+.4f} "
                f"({100 * e21 / p1:+.2f} % of fine); iteration spread (max - min) {spread:.4f}")
        R = e21 / e32 if abs(e32) > 1e-12 else float("inf")
        if not 0 < R < 1:
            why = "oscillatory" if R < 0 else "difference grows with refinement"
            print(f"{head}; R {R:+.2f}, {why}: not in the asymptotic range, no GCI")
            continue
        if not math.isnan(spread) and max(abs(e21), abs(e32)) < spread:
            print(f"{head}; R {R:+.2f}, but both differences are inside the iteration spread: no GCI")
            continue
        q = 1.0
        for _ in range(500):
            q = abs(math.log(1 / R) + math.log((r21 ** q - 1) / (r32 ** q - 1))) / math.log(r21)
        usable = 0.5 <= q <= 3.0
        Fs, pu = (1.25, q) if usable else (3.0, 2.0)
        ext = (r21 ** pu * p1 - p2) / (r21 ** pu - 1)
        G = Fs * abs((p1 - p2) / p1) / (r21 ** pu - 1)
        print(f"{head}; R {R:+.2f} converging; observed order {q:.2f}"
              f"{'' if usable else ' (outside 0.5 to 3: formal order 2, Fs 3)'}; extrapolated {ext:.4f}; GCI_fine {100 * G:.2f} % (calc)")


def main():
    if "--gci" in sys.argv:
        cs = [os.path.abspath(c) for c in sys.argv[1:] if not c.startswith("--") and os.path.isdir(c)]
        gci(cs, 300)
        return
    W = 300
    cases = [os.path.abspath(c) for c in sys.argv[1:] if not c.startswith("--") and os.path.isdir(c)]
    for c in cases:
        show(summarise(c, W))


if __name__ == "__main__":
    main()
