"""Transient (URANS, pimpleFoam) restart of a wedge case whose steady iterations do not settle, for a true time mean.

    python3 urans_wedge.py make <case> [end_ms]     writes <case>_tr from the case's last steady field
    python3 urans_wedge.py post <case>_tr           mean, minimum and maximum over the second half of the run

The floor case at exit 0.25 D gave opposite signs on its two meshes in steady iterations (+3.5 % at the free-air power
on the coarse mesh, -6.4 % on the fine mesh, which keeps oscillating), so its steady number cannot be used. Settings as
the transient guard cases of sim/duct_cfd (backward in time, PIMPLE, Courant 1). The power follows the band power
history, scaled by the face-flux power of the case's steady last iteration.
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def sanitise(folder):
    """Ascii fields can hold denormals such as -4.9e-324, which OpenFOAM writes but cannot read back: set them to 0."""
    for f in os.listdir(folder):
        p = os.path.join(folder, f)
        if not os.path.isfile(p):
            continue
        t = open(p, errors="surrogateescape").read()
        t2 = re.sub(r"-?\d(?:\.\d+)?e-3[0-9]{2}", "0", t)
        if t2 != t:
            open(p + ".tmp", "w", errors="surrogateescape").write(t2)
            os.replace(p + ".tmp", p)


def make(case, end_ms=80.0):
    src = os.path.join(ROOT, case)
    dst = src + "_tr"
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for d in ("constant", "system"):
        shutil.copytree(os.path.join(src, d), os.path.join(dst, d))
    shutil.copy(os.path.join(src, "case.json"), dst)
    shutil.copy(os.path.join(src, "log.checkMesh"), dst)
    last = max((d for d in os.listdir(src) if re.fullmatch(r"\d+(\.\d+)?", d) and d != "0"), key=float)
    shutil.copytree(os.path.join(src, last), os.path.join(dst, "0"), ignore=shutil.ignore_patterns("uniform"))
    sanitise(os.path.join(dst, "0"))
    p = os.path.join(dst, "system", "controlDict")
    s = open(p).read()
    i = s.index("application")
    j = s.index("functions")
    s = s[:i] + ("application pimpleFoam;\nstartFrom latestTime; startTime 0; stopAt endTime; endTime %g; deltaT 2e-06;\n"
                 "adjustTimeStep yes; maxCo 1.0; maxDeltaT 5e-05;\n"
                 "writeControl adjustableRunTime; writeInterval %g; purgeWrite 1; writeFormat binary; writePrecision 9;\n"
                 "writeCompression off; runTimeModifiable true;\n" % (end_ms / 1000.0, end_ms / 4000.0)) + s[j:]
    open(p, "w").write(s)
    p = os.path.join(dst, "system", "fvSchemes")
    s = open(p).read()
    s2 = re.sub(r"ddtSchemes\s*\{[^}]*\}", "ddtSchemes { default backward; }", s, count=1)
    assert s2 != s
    open(p, "w").write(s2)
    p = os.path.join(dst, "system", "fvSolution")
    s = open(p).read()
    i = s.index("solvers")
    s = s[:i] + """solvers
{
    pFinal { solver GAMG; smoother GaussSeidel; tolerance 1e-6; relTol 0; }
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.05; }
    "(U|k|omega)Final" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.1; }
}
PIMPLE { nOuterCorrectors 3; nCorrectors 2; nNonOrthogonalCorrectors 1; momentumPredictor yes; }
relaxationFactors { equations { ".*" 1; } }
"""
    open(p, "w").write(s)
    p = os.path.join(dst, "system", "decomposeParDict")
    s = open(p).read()
    open(p, "w").write(re.sub(r"numberOfSubdomains\s+\d+;", "numberOfSubdomains 1;", s))
    print("wrote", dst)


def post(case):
    import numpy as np
    import post_wedge as pw
    d = os.path.join(ROOT, case)
    j = json.load(open(os.path.join(d, "case.json")))
    st = json.load(open(os.path.join(ROOT, case[:-3], "post.json")))
    frac = j["wedge"] / 360.0
    t, fx = pw.force_hist(d, "ductF", frac)
    tb, pax, _ = pw.band_hist(d, j)
    tend = t[-1]
    m = t > 0.5 * tend
    mb = tb > 0.5 * tend
    Tr = sum(b[2] for b in j["bands"])
    Td = -fx[m]
    k = st["P_flux"] / st["P_cell_last"]
    out = dict(case=case, end_s=float(tend), window_s=[float(0.5 * tend), float(tend)], samples=int(m.sum()), T_rotor=Tr,
               T_duct_mean=float(Td.mean()), T_duct_min=float(Td.min()), T_duct_max=float(Td.max()),
               P_flux_mean=float(k * pax[mb].mean()), P_flux_min=float(k * pax[mb].min()),
               P_flux_max=float(k * pax[mb].max()))
    fw = pw.force_hist(d, "floorF", frac)
    if fw:
        out["F_floor_mean"] = float(fw[1][fw[0] > 0.5 * tend].mean())
    json.dump(out, open(os.path.join(d, "post_tr.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    else:
        post(sys.argv[2])
