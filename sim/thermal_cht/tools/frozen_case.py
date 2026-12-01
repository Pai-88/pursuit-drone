#!/usr/bin/env python3
"""A sensitivity case on the frozen flow of a finished run: same fields (with phi), air momentum and pressure not solved.

    python3 tools/frozen_case.py <refcase> <newcase> [--esc W] [--kscale region factor] [--iters 250] [--np 2]

Copies the reference run's last reconstructed time as time 0 (so phi comes along and mass is conserved), sets
frozenFlow yes, changes the Matrix total power (--esc) or a region's isotropic conductivity (--kscale), and writes a new
case that tools/run_case.sh runs. The room and every boundary condition are the reference's.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inputs as I  # noqa: E402


def main(ref, new, esc=None, kscale=None, iters=250, np_=2):
    if os.path.isdir(new):
        shutil.rmtree(new)
    t = max((d for d in os.listdir(ref) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
    shutil.copytree(os.path.join(ref, "constant"), os.path.join(new, "constant"))
    shutil.copytree(os.path.join(ref, "system"), os.path.join(new, "system"))
    shutil.copytree(os.path.join(ref, t), os.path.join(new, "0"))
    for d in ("uniform",):
        shutil.rmtree(os.path.join(new, "0", d), ignore_errors=True)
    p = os.path.join(new, "system", "controlDict")
    s = open(p).read()
    s = re.sub(r"endTime \d+;", "endTime %d;" % iters, s)
    s = s.replace("stopAt writeNow;", "stopAt endTime;")
    s = re.sub(r"startFrom latestTime;", "startFrom startTime;", s)
    s = re.sub(r"writeInterval \d+; purgeWrite", "writeInterval %d; purgeWrite" % iters, s, count=1)
    open(p, "w").write(s)
    p = os.path.join(new, "system", "fluid", "fvSolution")
    s = open(p).read()
    assert s.count("frozenFlow no;") == 1
    open(p, "w").write(s.replace("frozenFlow no;", "frozenFlow yes;"))
    meta = json.load(open(os.path.join(ref, "case.json")))
    if esc:
        p = os.path.join(new, "constant", "matrix", "fvOptions")
        s = open(p).read()
        core = sum(v[0] for k, v in I.LOADS["matrix"].items() if not k.startswith("esc"))
        for k in ("esc1", "esc2", "esc3", "esc4"):
            s, n = re.subn(r"(src_%s\n\{.*?sources \{ h \()([\d.e+-]+)( 0\); \})" % k,
                           lambda m: m.group(1) + "%.6g" % ((esc - core) / 4) + m.group(3), s, flags=re.S)
            assert n == 1, k
        open(p, "w").write(s)
        meta["total_W"] = meta["total_W"] - sum(v[0] for v in I.LOADS["matrix"].values()) + esc
        meta["matrix_total_W"] = esc
    if kscale:
        r, f = kscale
        p = os.path.join(new, "constant", r, "thermophysicalProperties")
        s = open(p).read()
        s, n = re.subn(r"(transport \{ kappa )([\d.]+)(;)", lambda m: m.group(1) + "%g" % (float(m.group(2)) * f) + m.group(3), s)
        assert n == 1
        open(p, "w").write(s)
        meta["kscale"] = [r, f]
    meta["frozen_from"] = [os.path.abspath(ref), t]
    json.dump(meta, open(os.path.join(new, "case.json"), "w"), indent=1)
    print("frozen case", new, "from", ref, t, "total W", round(meta["total_W"], 3))


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    ks = (a[a.index("--kscale") + 1], float(a[a.index("--kscale") + 2])) if "--kscale" in a else None
    main(a[0], a[1], g("--esc", 0.0) or None, ks, g("--iters", 250), g("--np", 2))
