"""Section polars for the rotorDisk blade stations, from XFOIL 6.99 (~/.local/bin/xfoil). This script only writes XFOIL
command files, runs XFOIL and parses its polar files; every Cl and Cd inside the converged range is XFOIL's.

    python3 xfoil_polars.py PROP RPM [RPM ...] [--thrust N] [--ncrit N (sensitivity; default 9)]

For each blade station of PROP (tools/props.py) at each RPM: Re = W c / nu, nu 1.5e-5, W = sqrt((Omega r)^2 + v^2),
v = sqrt(T / (2 rho A)) the momentum-theory hover inflow at the UIUC measured thrust at that rpm (or --thrust for a
prop without data). Re is rounded to 3 significant figures and each distinct Re is solved once.

Section: NACA 4405 (4 % camber at 40 % chord, 5 % thick), the nominal thin cambered section of the earlier BEMT
(docs/deploy/AERO_STUDY_2026-11-18.md section 3, NACA 3404 / 4405 / 5406, NeuralFoil n_crit 9). 200 panels.
Ncrit 9: e^N transition with N = 9, the XFOIL default and the value for Tu about 0.07 % from Mack's correlation
N = -8.43 - 2.4 ln(Tu). The UIUC static tests run the prop in still laboratory air, and a hovering rotor ingests that
still air (its own wake leaves downwards), so the quiet-flow value applies; it is also the n_crit of the earlier BEMT.
Forced transition is not used.

Sweeps: alpha 0 to +20 deg and -0.5 to -14 deg in 0.5 deg steps, ITER 300, boundary layer re-initialised between the
two sweeps. The converged range kept is the contiguous run of converged points from alpha 0 outwards (gaps of one
missed point are bridged by linear interpolation, flagged 3). Outside it: Viterna-Corrigan (Viterna and Corrigan,
NASA CP-2230, 1982) from the last converged point on each side to +-90 deg, CDmax = 1.11 + 0.018 AR with AR = R / c at
0.75 R; flat plate (Cl = CDmax sin a cos a, Cd = CDmax sin^2 a, Cd floored at the minimum XFOIL Cd) from +-90 to
+-180 deg. The tables cover -180 to +180 deg because rotorDisk's lookup holds the end values outside the table.

Outputs (data, kept):
  polars/naca4405_n9/xfoil_Re<Re>.pol   raw XFOIL polar files (both sweeps)
  polars/naca4405_n9/Re<Re>.dat         extended table: alpha_deg Cl Cd source (0 XFOIL, 1 Viterna-Corrigan,
                                        2 flat plate, 3 bridged gap)
  blades/<PROP>_<RPM>.json              stations: r (m), twist (deg, = beta), chord (m), Re, polar file
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from props import PROPS, RHO, NU, measured  # noqa: E402

XFOIL = os.path.expanduser("~/.local/bin/xfoil")
AIRFOIL, NCRIT = "4405", 9
PDIR = os.path.join(ROOT, "polars", "naca%s_n%d" % (AIRFOIL, NCRIT))
STEP = 0.5


def sig3(x):
    return float("%.3g" % x)


def run_xfoil(re, workdir):
    """Two sweeps in one XFOIL session; returns {alpha: (cl, cd)} of the converged points of each sweep. File names
    are relative to the work folder (XFOIL truncates long paths)."""
    pos, neg = os.path.join(workdir, "pos.pol"), os.path.join(workdir, "neg.pol")
    cmd = "\n".join([
        "PLOP", "G F", "",
        "NACA %s" % AIRFOIL,
        "PPAR", "N 200", "", "",
        "OPER",
        "VISC %.6g" % re,
        "VPAR", "N %g" % NCRIT, "",
        "ITER 300",
        "PACC", "pos.pol", "",
        "ASEQ 0 20 %g" % STEP,
        "PACC",
        "INIT",
        "PACC", "neg.pol", "",
        "ASEQ %g -14 %g" % (-STEP, -STEP),
        "PACC",
        "", "QUIT", ""])
    with open(os.path.join(workdir, "xfoil.in"), "w") as f:
        f.write(cmd)
    with open(os.path.join(workdir, "xfoil.in")) as fin, open(os.path.join(workdir, "xfoil.out"), "w") as fout:
        subprocess.run([XFOIL], stdin=fin, stdout=fout, stderr=subprocess.STDOUT, cwd=workdir, timeout=300)
    return read_pol(pos), read_pol(neg), open(pos).read() if os.path.exists(pos) else "", \
        open(neg).read() if os.path.exists(neg) else ""


def read_pol(fn):
    d = {}
    if not os.path.exists(fn):
        return d
    started = False
    for line in open(fn):
        if line.strip().startswith("------"):
            started = True
            continue
        if not started:
            continue
        p = line.split()
        if len(p) >= 3:
            a, cl, cd = float(p[0]), float(p[1]), float(p[2])
            if cd > 0 and abs(cl) < 3:
                d[round(a / STEP) * STEP] = (cl, cd)
    return d


def contiguous(points, direction):
    """Converged run from alpha 0 outwards in the given direction; one missing point is bridged."""
    out, a, miss = [], 0.0 if direction > 0 else -STEP, 0
    lim = 20.0 if direction > 0 else -14.0
    while (a <= lim + 1e-9) if direction > 0 else (a >= lim - 1e-9):
        if a in points:
            out.append((a, points[a][0], points[a][1], 0))
            miss = 0
        else:
            miss += 1
            if miss > 1:
                break
            out.append((a, None, None, 3))
        a = round((a + direction * STEP) / STEP) * STEP
    while out and out[-1][1] is None:
        out.pop()
    for i, (a, cl, cd, s) in enumerate(out):                     # bridge single gaps
        if cl is None:
            out[i] = (a, 0.5 * (out[i - 1][1] + out[i + 1][1]), 0.5 * (out[i - 1][2] + out[i + 1][2]), 3)
    return out


def viterna(a_deg, a_s, cl_s, cd_s, cdmax):
    a, s = math.radians(a_deg), math.radians(a_s)
    B1, A1 = cdmax, cdmax / 2
    B2 = (cd_s - cdmax * math.sin(s) ** 2) / math.cos(s)
    A2 = (cl_s - cdmax * math.sin(s) * math.cos(s)) * math.sin(s) / math.cos(s) ** 2
    cd = B1 * math.sin(a) ** 2 + B2 * math.cos(a)
    cl = A1 * math.sin(2 * a) + A2 * math.cos(a) ** 2 / math.sin(a)
    return cl, cd


def extend(pos, neg, cdmax):
    """Table from -180 to 180 deg: XFOIL run, Viterna-Corrigan to +-90, flat plate beyond."""
    rows = sorted([r for r in neg] + [r for r in pos])
    cd0 = min(r[2] for r in rows)
    ap, clp, cdp = pos[-1][:3]
    an, cln, cdn = neg[-1][:3] if neg else pos[0][:3]
    ext = []
    grid = sorted(set([x for x in np.arange(-180, 181, 5.0)] + [x for x in np.arange(-40, 41, 1.0)]))
    for a in grid:
        if an - 1e-9 <= a <= ap + 1e-9:
            continue
        if ap < a <= 90:
            cl, cd = viterna(a, ap, clp, cdp, cdmax); src = 1
        elif -90 <= a < an:                               # mirrored anchor on the negative side
            cl, cd = viterna(-a, -an, -cln, cdn, cdmax); cl = -cl; src = 1
        else:
            r = math.radians(a)
            cl, cd = cdmax * math.sin(r) * math.cos(r), max(cdmax * math.sin(r) ** 2, cd0); src = 2
        ext.append((a, cl, max(cd, cd0), src))
    return sorted(rows + ext)


def polar(re, cdmax):
    fn = os.path.join(PDIR, "Re%d.dat" % re)
    if os.path.exists(fn):
        return fn, None
    with tempfile.TemporaryDirectory() as td:
        try:
            p, n, rawp, rawn = run_xfoil(re, td)
        except subprocess.TimeoutExpired:            # XFOIL occasionally loops; the station takes a neighbour's polar
            return None, "XFOIL did not finish in 300 s at Re %d" % re
    with open(os.path.join(PDIR, "xfoil_Re%d.pol" % re), "w") as f:
        f.write("# positive sweep\n" + rawp + "\n# negative sweep\n" + rawn)
    cp, cn = contiguous(p, +1), contiguous(n, -1)
    if len(cp) < 6:
        return None, "XFOIL converged range too short at Re %d (%d points from alpha 0 up)" % (re, len(cp))
    tab = extend(cp, cn, cdmax)
    with open(fn, "w") as f:
        f.write("# NACA %s, XFOIL 6.99, Re %d, Ncrit %g, 200 panels, free transition\n" % (AIRFOIL, re, NCRIT))
        f.write("# XFOIL converged range %.1f to %.1f deg; outside: Viterna-Corrigan (1982) to +-90 deg, CDmax %.3f; "
                "flat plate beyond +-90 deg\n" % (cn[-1][0] if cn else 0.0, cp[-1][0], cdmax))
        f.write("# source: 0 XFOIL, 1 Viterna-Corrigan, 2 flat plate, 3 bridged single unconverged point\n")
        f.write("# alpha_deg  Cl  Cd  source\n")
        for a, cl, cd, s in tab:
            f.write("%8.2f %9.5f %9.5f %d\n" % (a, cl, cd, s))
    return fn, None


def main(prop, rpms, thrust=None):
    os.makedirs(PDIR, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "blades"), exist_ok=True)
    P = PROPS[prop]
    R, B = P["R"], P["B"]
    A = math.pi * R ** 2
    c75 = np.interp(0.75, [s[0] for s in P["stations"]], [s[1] for s in P["stations"]])
    cdmax = 1.11 + 0.018 * (1.0 / c75)
    for rpm in rpms:
        om, n, D = rpm * 2 * math.pi / 60, rpm / 60.0, 2 * R
        if thrust is None:
            mrpm, ct, cpw = measured(prop, rpm)
            T = ct * RHO * n ** 2 * D ** 4
        else:
            T = thrust
        v = math.sqrt(T / (2 * RHO * A))
        st = []
        for x, cR, beta in P["stations"]:
            r, c = x * R, cR * R
            W = math.hypot(om * r, v)
            st.append(dict(rR=x, r=r, twist=beta, chord=c, W=W, Re=sig3(max(W * c / NU, 1.0))))
        res = sorted(set(s["Re"] for s in st))
        with ThreadPoolExecutor(3) as ex:
            out = dict(zip(res, ex.map(lambda re: polar(int(re), cdmax), res)))
        # a station whose Re does not give a usable XFOIL range takes the polar of the nearest higher Re that does
        good = [re for re in res if out[re][0]]
        for s in st:
            fn, err = out[s["Re"]]
            if fn is None:
                hi = [re for re in good if re > s["Re"]]
                sub = min(hi) if hi else max(good)
                s["polar"] = os.path.relpath(out[sub][0], ROOT)
                s["polar_note"] = "%s; polar of Re %d used" % (err, sub)
            else:
                s["polar"] = os.path.relpath(fn, ROOT)
        blade = dict(prop=prop, rpm=rpm, R=R, B=B, hub=P["hub"] * R, section="NACA %s" % AIRFOIL, ncrit=NCRIT,
                     inflow_for_Re=v, thrust_for_Re=T, source=P["source"], stations=st)
        fb = os.path.join(ROOT, "blades", "%s_%d%s.json" % (prop, round(rpm), "" if NCRIT == 9 else "_n%g" % NCRIT))
        json.dump(blade, open(fb, "w"), indent=1)
        print("wrote", fb, "Re %d to %d" % (min(res), max(res)),
              "".join("\n  station r/R %.2f: %s" % (s["rR"], s["polar_note"]) for s in st if "polar_note" in s))


if __name__ == "__main__":
    a = sys.argv[1:]
    th = None
    if "--ncrit" in a:                       # sensitivity only: polars/naca4405_n<N>/, blades/<PROP>_<RPM>_n<N>.json
        i = a.index("--ncrit"); NCRIT = float(a[i + 1]); a = a[:i] + a[i + 2:]
        PDIR = os.path.join(ROOT, "polars", "naca%s_n%g" % (AIRFOIL, NCRIT))
    if "--thrust" in a:
        i = a.index("--thrust"); th = float(a[i + 1]); a = a[:i] + a[i + 2:]
    main(a[0], [float(x) for x in a[1:]], th)
