#!/usr/bin/env python3
"""Landed, powered, disarmed, still air: a steady chtMultiRegionSimpleFoam case, and from its result the transient.

    python3 tools/make_landed_case.py steady <meshcase> <runcase> <hovercase> --room 25 [--iters 800] [--rad 0] [--np 2]
    python3 tools/make_landed_case.py transient <steadycase> <runcase> <hovercase> [--end 1800] [--dt 1] [--np 2]

steady: laminar, buoyant; no rotor velocity: the box sides and top are open to the room
(totalPressure on p_rgh 1e5 Pa with hRef at the box top, velocity inlet-outlet); the floor (z -5 mm) is a no-slip
adiabatic wall (foam mat). The rotor columns are adiabatic slip walls: open to the room
they blew up in one cell at col4 (runs/L_T25_a_colopen_failed). Duct-cut faces: 5 W/(m2 K) (est) in place of the hover film. Loads: LANDED below.
transient: chtMultiRegionFoam with the steady case's air velocity frozen (frozenFlow), energy only; every solid starts at
the hover run's last temperatures (mapFields, nearest cell). The motors are off and carry no heat here.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foamio  # noqa: E402
import inputs as I  # noqa: E402
import make_case as MC  # noqa: E402

P_MCU = 0.033                       # W per ESC MCU (est, sim/heat/ht_params.m)
P_EL = I.P_FC + I.P_5V_OUT / I.ETA_5V + 4 * P_MCU
I_BAT = P_EL / I.V_CELL             # about 0.9 A; BUILD.md section 6 step 1 has about 1 A (calc)
F2 = (I_BAT / (2 * I.I_PACK)) ** 2  # battery-current losses against hover
LANDED = {"matrix": {**{"esc%d" % (i + 1): P_MCU for i in range(4)},
                     "core": I.P_FC + I.P_5V_LOSS + I.P_MX_COPPER * F2},
          "carrier": {"C1": 0.0, "C2": 0.0, "C3": 0.0, "C4": 0.0, "F1": I.I_PACK ** 2 * 0.00188 * F2,
                      "F2": I.I_PACK ** 2 * 0.00188 * F2, "D1": I.P_D1, "path": 0.12 * F2 + 0.010},
          "xiao": {"chip": I.LOADS["xiao"]["chip"][0]}, "soc": {"sg2002": 1.10}, "maixcam": {"board": 0.30},
          "camera": {"sensor": 0.20}, "sensors": {"flow": I.P_FLOW, "range": I.P_RANGE},
          "packs": {"front": I.I_PACK ** 2 * 0.010 * F2, "rear": I.I_PACK ** 2 * 0.010 * F2}}
TOTAL = sum(v for d in LANDED.values() for v in d.values())
SIDES = ["xmin", "xmax", "ymin", "ymax", "zmax"]
H_CUT = 5.0                         # W/(m2 K), still-air film on the duct walls (est)


def sub(path, pat, rep, n=1, flags=0):
    s = open(path, encoding="latin-1", newline="").read()
    s, k = re.subn(pat, rep, s, flags=flags)
    assert k == n, (path, pat, k)
    open(path, "w", encoding="latin-1", newline="").write(s)


def patch_faces(meshcase):
    b = open(os.path.join(meshcase, "constant", "fluid", "polyMesh", "boundary")).read()
    return {m[0]: int(m[1]) for m in re.findall(r"\n\s*(\w+)\s*\n\s*\{[^}]*?nFaces\s+(\d+);", b)}


def steady(meshcase, run, hover, room, iters, rad, np_, htime="latest"):
    nf = patch_faces(meshcase)
    z = {}
    for p in MC.OPEN:                                  # zero flow map so make_case.py writes the case
        n = nf[p]
        z.update({p + "_U": np.zeros((n, 3)), p + "_k": np.full(n, 1e-8), p + "_omega": np.full(n, 1.0)})
    np.savez_compressed(os.path.join(meshcase, "parent_map.npz"), **z)
    MC.main(meshcase, run, room, iters, 100, rad, np_, init=(hover, htime))
    Tr = room + 273.15
    regs = json.load(open(os.path.join(meshcase, "regions.json")))
    U, pr, T = {}, {}, {}
    f0 = run + "/0/fluid/"
    for p in (q["name"] for q in regs["fluid"]["patches"]):
        if p in SIDES:
            U[p] = "type pressureInletOutletVelocity;\nvalue uniform (0 0 0);"
            pr[p] = "type totalPressure;\np0 uniform 100000;\nvalue uniform 100000;"
            T[p] = "type inletOutlet;\ninletValue uniform %.6g;\nvalue uniform %.6g;" % (Tr, Tr)
        else:
            U[p] = "type slip;" if p.startswith("col") else "type noSlip;"
            pr[p] = "type fixedFluxPressure;\nvalue uniform 100000;"
            T[p] = "type zeroGradient;"
            o = MC.other(p, "fluid")
            if o:
                T[p] = ("type compressible::turbulentTemperatureRadCoupledMixed;\nTnbr T;\nkappaMethod fluidThermo;\n"
                        "qrNbr none;\nqr %s;\nvalue uniform %.6g;" % ("qr" if rad else "none", Tr))
    VS, VV = "volScalarField", "volVectorField"
    foamio.write_field(f0 + "U", "U", VV, "[0 1 -1 0 0 0 0]", "uniform (0 0 0.01)", U)
    foamio.write_field(f0 + "p_rgh", "p_rgh", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000", pr)
    foamio.write_field(f0 + "p", "p", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000", {".*": "type calculated;\nvalue uniform 100000;"})
    foamio.write_field(f0 + "T", "T", VS, "[0 0 0 1 0 0 0]", "uniform %.6g" % Tr, T)
    for q in ("k", "omega", "nut", "alphat"):
        os.remove(f0 + q)
    MC.w(run + "/constant/fluid/hRef", "dimensions [0 1 0 0 0 0 0];\nvalue 0.107;\n", cls="uniformDimensionedScalarField",
         loc="constant", obj="hRef")
    for q in ("turbulenceProperties", "momentumTransport"):
        MC.w(run + "/constant/fluid/" + q, "simulationType laminar;\n", loc="constant")
    fs = run + "/system/fluid/fvSolution"
    sub(fs, r"p_rgh 0\.7; rho 1;", "p_rgh 0.7; rho 1;")
    sub(fs, r'U 0\.5; h 0\.95; "\(k\|omega\)" 0\.7;', "U 0.4; h 0.9;")
    for q in ("controlDict", "openEnergyDict"):
        s = open(run + "/system/" + q).read()
        s = s.replace('const volScalarField& at = m.lookupObject<volScalarField>("alphat");', "")
        s = s.replace("(alam + at.boundaryField()[pi])", "alam").replace("U p_rgh h k omega", "U p_rgh h")
        open(run + "/system/" + q, "w").write(s)
    sub(run + "/0/shell/T", r"\bh\s+(uniform|nonuniform [^;]{0,4})? ?%g;" % I.H_DUCT, "h uniform %g;" % H_CUT, n=4)
    for r, d in LANDED.items():
        for k, P in d.items():
            sub(run + "/constant/%s/fvOptions" % r, r"(src_%s\n\{.*?sources \{ h \()[\d.e+-]+( 0\); \})" % k,
                lambda m: m.group(1) + "%.6g" % P + m.group(2), flags=re.S)
    meta = json.load(open(run + "/case.json"))
    meta.update(total_W=TOTAL, landed_W=LANDED, parent=None, U_scale=0, H_cut=H_CUT, hover=hover)
    meta["sources_W"] = {r: {"src_" + k: P for k, P in d.items()} for r, d in LANDED.items()}
    json.dump(meta, open(run + "/case.json", "w"), indent=1)
    print("landed steady", run, "room", room, "total W %.3f" % TOTAL, "battery A %.2f" % I_BAT)


def transient(ref, run, hover, end, dt, np_, room=0.0):
    t = max((d for d in os.listdir(ref) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
    if os.path.isdir(run):
        raise SystemExit("exists: " + run)
    for d in ("constant", "system"):
        shutil.copytree(os.path.join(ref, d), os.path.join(run, d))
    shutil.copytree(os.path.join(ref, t), os.path.join(run, "0"))
    shutil.rmtree(run + "/0/uniform", ignore_errors=True)
    meta = json.load(open(ref + "/case.json"))
    # solids: boundary conditions and sources of the steady case, cell values of the hover run
    th = max((d for d in os.listdir(hover) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
    for r in [q for q in meta["regions"] if q != "fluid"]:
        shutil.copy(ref + "/0/%s/T" % r, run + "/0/%s/T" % r)
        q = subprocess.run(["openfoam", "-c", "mapFields %s -mapMethod mapNearest -sourceTime %s -sourceRegion %s -targetRegion %s "
                            "> log.warm.%s 2>&1" % (os.path.abspath(hover), th, r, r, r)], cwd=run)
        if q.returncode:
            raise SystemExit("mapFields failed, see %s/log.warm.%s" % (run, r))
    s = open(run + "/system/controlDict").read()
    s = s.replace("chtMultiRegionSimpleFoam", "chtMultiRegionFoam")
    s = re.sub(r"startFrom latestTime; startTime 0; stopAt \w+; endTime \d+; deltaT 1;",
               "startFrom latestTime; startTime 0; stopAt endTime; endTime %g; deltaT %g; adjustTimeStep no;" % (end, dt), s)
    s = re.sub(r"writeControl timeStep; writeInterval \d+; purgeWrite 2;", "writeControl timeStep; writeInterval 100; purgeWrite 2;", s)
    s = s.replace("writeControl timeStep; writeInterval 10;", "writeControl timeStep; writeInterval 5;")
    s = s.replace("libs (utilityFunctionObjects); region fluid; fields (U p_rgh h);", "libs (utilityFunctionObjects); region fluid; fields (h);")
    open(run + "/system/controlDict", "w").write(s)
    MC.w(run + "/system/fvSolution", "PIMPLE { nOuterCorrectors 4; }\n")
    regs = meta["regions"]
    for r in regs:
        p = run + "/system/%s/fvSchemes" % r
        sub(p, r"ddtSchemes \{ default steadyState; \}", "ddtSchemes { default Euler; }")
    p = run + "/system/fluid/fvSolution"
    s = open(p).read()
    s = re.sub(r'"\(U\|h\|k\|omega\)"', '"(U|h|hFinal)"', s).replace("tolerance 1e-8; relTol 0.05;", "tolerance 1e-8; relTol 0.01;")
    s = re.sub(r"SIMPLE \{.*?\}", "PIMPLE { momentumPredictor yes; nNonOrthogonalCorrectors 1; frozenFlow yes; }", s)
    s = re.sub(r"relaxationFactors\s*\{.*\}\s*$", 'relaxationFactors { equations { ".*" 1; } }\n', s, flags=re.S)
    open(p, "w").write(s)
    for r in regs:
        if r != "fluid":
            p = run + "/system/%s/fvSolution" % r
            s = open(p).read()
            s = s.replace("solvers { h {", 'solvers { "(h|hFinal)" {').replace("SIMPLE {", "PIMPLE {")
            s = s.replace("equations { h 1; }", 'equations { ".*" 1; }')
            open(p, "w").write(s)
    if room and room != meta["room_C"]:                 # other room on the same frozen flow: every room value replaced
        a_, b_ = ("%.6g" % (v + 273.15) for v in (meta["room_C"], room))
        sub(run + "/0/fluid/T", r"(inletValue\s+uniform )%s;" % re.escape(a_), r"\g<1>%s;" % b_, n=len(SIDES))
        sub(run + "/0/shell/T", r"(Ta\s+constant )%s;" % re.escape(a_), r"\g<1>%s;" % b_, n=4)
        for q in ("controlDict", "openEnergyDict"):
            sub(run + "/system/" + q, r"Troom = %s;" % re.escape(a_), "Troom = %s;" % b_)
        meta["room_C"] = room
    meta["transient"] = {"flow_from": [ref, t], "solids_from": [hover, th], "dt_s": dt, "end_s": end}
    json.dump(meta, open(run + "/case.json", "w"), indent=1)
    print("landed transient", run, "flow", ref, t)


if __name__ == "__main__":
    a = sys.argv[1:]
    o = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    if a[0] == "steady":
        steady(a[1], a[2], a[3], o("--room", 25.0), o("--iters", 800), bool(o("--rad", 0)), o("--np", 2), o("--htime", "latest"))
    else:
        transient(a[1], a[2], a[3], o("--end", 1800.0), o("--dt", 1.0), o("--np", 2), o("--room", 0.0))
