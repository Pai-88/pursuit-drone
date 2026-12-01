#!/usr/bin/env python3
"""PURSUIT-1 airflow over the avionics: drives OpenFOAM v2606 for one case made by gen_case.py.

    python3 pipeline.py mesh  CASE --np 6      blockMesh, surfaceFeatureExtract, snappyHexMesh, checkMesh, disk zones, 0/
    python3 pipeline.py flow  CASE --np 6 --iters 2500       buoyantSimpleFoam, all walls adiabatic (hover) or heated (bench)
    python3 pipeline.py heat  CASE --np 6 --iters 800        hover: switch the heat loads on, coupled, flow and energy
    python3 pipeline.py therm CASE --np 6 [--only NAME ...]  frozen-flow energy runs (thermoFoam), one per variant
    python3 pipeline.py table CASE                           per-patch heat and temperature of every variant, as JSON

Only solver input and solver output pass through this script: the physics is solved by OpenFOAM.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_case as gc                                       # noqa: E402

WALLS = gc.WALLS
T_ROOM = gc.T_ROOM
GROUPS = {"board_top": ["board_top_open", "board_top_shadow"], "board_bottom": ["board_bottom"],
          "cell": ["cell_lower", "cell_upper"], "maixcam": ["maixcam"], "xiao": ["xiao"],
          "canopy_in": ["canopy_in"], "canopy_out": ["canopy_out"]}
# Heat loads, W: docs/review/FUSION_PLAN_2026-11-22.md section 2.8 (hover; on the floor: no ESC or cell heat)
POWER = {"hover": {"board": 3.65, "cell": 2.45, "xiao": 0.45, "flow_sensor": 0.20, "maixcam": 1.30, "camera": 0.30, "tof_front": 0.20},
         "bench": {"board": 0.88, "cell": 0.00, "xiao": 0.45, "flow_sensor": 0.20, "maixcam": 1.30, "camera": 0.30, "tof_front": 0.20}}
SRC_PATCHES = {"board": ["board_top_open", "board_top_shadow", "board_bottom"], "cell": ["cell_lower", "cell_upper"],
               "xiao": ["xiao"], "flow_sensor": ["flow_sensor"], "maixcam": ["maixcam"], "camera": ["camera"], "tof_front": ["tof_front"]}
PLA_K, CANOPY_T = 0.18, 0.6e-3                              # W/(m K) and m: printed PLA (spec), canopy wall (spec)
TEST_FLUX = 50.0                                            # W/m2 on an otherwise unheated face, to find its coefficient


def foam(cmd, cwd, log=None):
    """Run a command in the OpenFOAM environment; stop on failure."""
    full = f"({cmd})" + (f" > {log} 2>&1" if log else "")
    r = subprocess.run(["openfoam", "-c", full], cwd=cwd)
    if r.returncode != 0:
        tail = open(os.path.join(cwd, log), errors="ignore").read()[-1500:] if log else ""
        raise SystemExit(f"FAILED in {cwd}: {cmd}\n{tail}")


def mpi(np, app, cwd, log):
    foam(f"mpirun --oversubscribe -np {np} {app} -parallel", cwd, log)


def case_info(c):
    return json.load(open(os.path.join(c, "case.json")))


def latest(c):
    ts = []
    for d in os.listdir(os.path.join(c, "processor0")):
        try:
            ts.append((float(d), d))
        except ValueError:
            pass
    return max(ts)[1]


def write_ctrl(c, app, start, end, write, every=20, mode=None, fields="U p_rgh h k omega", mon=None):
    t = gc.d("controlDict") + f"""
application {app};
startFrom startTime; startTime {start}; stopAt endTime; endTime {end}; deltaT 1;
writeControl timeStep; writeInterval {write}; purgeWrite 1; writeFormat binary; writePrecision 8; writeCompression off;
timeFormat general; timePrecision 8; runTimeModifiable true;
functions
{{
    residuals {{ type solverInfo; libs (utilityFunctionObjects); fields ({fields}); writeResidualFields no;
                 writeControl timeStep; writeInterval 10; }}
    #includeIfPresent "monitors"
}}
"""
    open(os.path.join(c, "system", "controlDict"), "w").write(t)
    if mode is None:
        mode = case_info(c)["mode"]
    open(os.path.join(c, "system", "monitors"), "w").write(gc.monitors(every, mode) if mon is None else mon)


# --------------------------------------------------------------------------------------------- mesh
def do_mesh(c, np):
    foam("blockMesh", c, "log.blockMesh")
    foam("surfaceFeatureExtract", c, "log.sfe")
    foam("decomposePar -force", c, "log.dec")
    mpi(np, "snappyHexMesh -overwrite", c, "log.snappy")
    # the canopy is one 0.6 mm PLA wall: its two faces are coupled through that wall (mapped wall patches)
    bnd = gc.d("changeDictionaryDict") + """boundary
{
    canopy_in { type mappedWall; sampleMode nearestPatchFace; sampleRegion region0; samplePatch canopy_out; offsetMode uniform; offset (0 0 0); }
    canopy_out { type mappedWall; sampleMode nearestPatchFace; sampleRegion region0; samplePatch canopy_in; offsetMode uniform; offset (0 0 0); }
}
"""
    open(os.path.join(c, "system", "changeDictionaryDict.mesh"), "w").write(bnd)
    mpi(np, "changeDictionary -constant -dict system/changeDictionaryDict.mesh", c, "log.changeBoundary")
    mpi(np, "renumberMesh -constant -overwrite", c, "log.renumber")
    mpi(np, "checkMesh -constant", c, "log.checkMesh")
    if case_info(c)["mode"] == "hover":
        mpi(np, "topoSet -constant", c, "log.topoSet")
    for p in sorted(glob.glob(os.path.join(c, "processor*"))):
        dst = os.path.join(p, "0")
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        shutil.copytree(os.path.join(c, "0.orig"), dst)


def patch_areas(c, t="."):
    """Mesh area of each wall patch, m2, from the header of the surfaceFieldValue outputs."""
    out = {}
    for n in WALLS:
        fs = sorted(glob.glob(os.path.join(c, "postProcessing", f"T_{n}", "*", "surfaceFieldValue.dat")))
        if not fs:
            raise SystemExit(f"no surfaceFieldValue output for {n} in {c}")
        for line in open(fs[0]):
            if "Area" in line and line.startswith("#"):
                out[n] = float(line.split(":")[1].split()[0])
                break
    return out


def t_bc(p, spec):
    """One T boundary entry from a load spec."""
    kind = spec[0]
    if kind == "adiabatic":
        return "type zeroGradient;"
    if kind == "power":
        return f"type externalWallHeatFluxTemperature; mode power; Q constant {spec[1]:.8g}; kappaMethod fluidThermo; value uniform {T_ROOM};"
    if kind == "flux":
        return f"type externalWallHeatFluxTemperature; mode flux; q uniform {spec[1]:.8g}; kappaMethod fluidThermo; value uniform {T_ROOM};"
    if kind == "coupled":
        other = "canopy_out" if p == "canopy_in" else "canopy_in"
        return ("type compressible::turbulentTemperatureRadCoupledMixed; Tnbr T; qrNbr none; qr none; kappaMethod fluidThermo; "
                f"thicknessLayers ({CANOPY_T}); kappaLayers ({PLA_K}); value uniform {T_ROOM};")
    raise ValueError(kind)


def loads(mode, areas, adiabatic=(), test=()):
    """T boundary spec per wall patch. adiabatic: patch groups with no heat; test: patches given TEST_FLUX."""
    sp = {n: ("adiabatic",) for n in WALLS}
    for src, ps in SRC_PATCHES.items():
        A = sum(areas[q] for q in ps)
        for q in ps:
            Q = POWER[mode][src] * areas[q] / A
            sp[q] = ("power", Q) if Q > 0 else ("adiabatic",)
    sp["canopy_in"] = ("coupled",); sp["canopy_out"] = ("coupled",)
    for q in adiabatic:
        sp[q] = ("adiabatic",)
    if "canopy_in" in adiabatic or "canopy_out" in adiabatic:          # a coupled pair is cut on both faces together
        sp["canopy_in"] = ("adiabatic",); sp["canopy_out"] = ("adiabatic",)
    for q in test:
        if q in ("canopy_in", "canopy_out"):
            sp["canopy_in"] = ("adiabatic",); sp["canopy_out"] = ("adiabatic",)
    for q in test:
        sp[q] = ("flux", TEST_FLUX)
    return sp


def write_change(c, sp, name="changeDictionaryDict.T"):
    body = gc.d("changeDictionaryDict") + "T\n{\n    boundaryField\n    {\n"
    for n, s in sp.items():
        body += f"        {n} {{ {t_bc(n, s)} }}\n"
    body += "    }\n}\n"
    open(os.path.join(c, "system", name), "w").write(body)
    return name


# --------------------------------------------------------------------------------------------- solve
def find_areas(c, np, t):
    """One solver iteration from time t, writing nothing, so the monitors report each patch's meshed area."""
    write_ctrl(c, "buoyantSimpleFoam", t, int(float(t)) + 1, 100000, every=1)
    shutil.rmtree(os.path.join(c, "postProcessing"), ignore_errors=True)
    mpi(np, "buoyantSimpleFoam", c, "log.areas")
    areas = patch_areas(c)
    json.dump(areas, open(os.path.join(c, "areas.json"), "w"), indent=1)
    shutil.rmtree(os.path.join(c, "postProcessing"), ignore_errors=True)
    return areas


def do_flow(c, np, iters, write):
    info = case_info(c)
    t = latest(c)
    start = int(float(t))
    if info["mode"] == "hover":
        # cold flow: incompressible, SIMPLEC, the heat comes in the next step
        shutil.copy(os.path.join(c, "constant", "fvOptions.kin"), os.path.join(c, "constant", "fvOptions"))
        shutil.copy(os.path.join(c, "system", "fvSolution.inc"), os.path.join(c, "system", "fvSolution"))
        if start == 0:
            for p in glob.glob(os.path.join(c, "processor*")):
                shutil.copy(os.path.join(c, "0.orig", "p.inc"), os.path.join(p, "0", "p"))
                for f in ("p.inc", "p_rgh", "T", "alphat"):
                    q = os.path.join(p, "0", f)
                    if os.path.exists(q):
                        os.remove(q)
        write_ctrl(c, "simpleFoam", t, start + iters, write, fields="U p k omega", mon=gc.monitors_flow())
        mpi(np, "simpleFoam", c, f"log.flow{start}")
        return
    if start == 0:
        areas = find_areas(c, np, "0")
        nm = write_change(c, loads("bench", areas))
        mpi(np, f"changeDictionary -time 0 -dict system/{nm}", c, "log.changeT")
    write_ctrl(c, "buoyantSimpleFoam", t, start + iters, write)
    mpi(np, "buoyantSimpleFoam", c, f"log.flow{start}")


def do_heat(c, np, iters, write):
    """Hover: from the cold incompressible solution to the compressible solver, then the heat loads on."""
    t = latest(c)
    shutil.copy(os.path.join(c, "constant", "fvOptions.N"), os.path.join(c, "constant", "fvOptions"))
    shutil.copy(os.path.join(c, "system", "fvSolution.buoyant"), os.path.join(c, "system", "fvSolution"))
    if not os.path.exists(os.path.join(c, "processor0", t, "p_rgh")):
        for p in glob.glob(os.path.join(c, "processor*")):
            for f in ("p", "p_rgh", "T", "alphat"):
                shutil.copy(os.path.join(c, "0.orig", f), os.path.join(p, t, f))
            q = os.path.join(p, t, "phi")
            if os.path.exists(q):
                os.remove(q)
    areas = find_areas(c, np, t)
    for pd in glob.glob(os.path.join(c, "processor*")):           # keep the start time's fields, drop the trial step
        for d_ in os.listdir(pd):
            try:
                if float(d_) > float(t):
                    shutil.rmtree(os.path.join(pd, d_))
            except ValueError:
                pass
    nm = write_change(c, loads("hover", areas))
    mpi(np, f"changeDictionary -time {t} -dict system/{nm}", c, "log.changeT")
    write_ctrl(c, "buoyantSimpleFoam", t, int(float(t)) + iters, write)
    mpi(np, "buoyantSimpleFoam", c, f"log.heat{int(float(t))}")


VARIANTS = {"op": {},                                       # every load on, canopy coupled
            "ad_board_top": {"adiabatic": ("board_top_open", "board_top_shadow")},
            "ad_board_bottom": {"adiabatic": ("board_bottom",)},
            "ad_cell": {"adiabatic": ("cell_lower", "cell_upper")},
            "ad_maixcam": {"adiabatic": ("maixcam",)},
            "ad_xiao": {"adiabatic": ("xiao",)},
            "ad_canopy": {"adiabatic": ("canopy_in", "canopy_out")},
            "sf_canopy_in": {"test": ("canopy_in",)},
            "sf_canopy_out": {"test": ("canopy_out",)},
            "sf_cell": {"test": ("cell_lower", "cell_upper")}}


def do_therm(c, np, only, iters):
    info = case_info(c)
    mode = info["mode"]
    areas = json.load(open(os.path.join(c, "areas.json")))
    t = latest(c)
    names = only or [v for v in VARIANTS if not (v == "sf_cell" and mode == "hover")]
    procs = sorted(glob.glob(os.path.join(c, "processor*")))
    keep = ["T", "p", "U", "phi", "alphat", "nut", "k", "omega", "p_rgh"]
    for v in names:
        vd = os.path.join(c, "var", v)
        if os.path.isdir(vd):
            shutil.rmtree(vd)
        os.makedirs(os.path.join(vd, "constant"))
        os.makedirs(os.path.join(vd, "system"))
        for f in ("g", "thermophysicalProperties", "turbulenceProperties"):
            os.symlink(os.path.abspath(os.path.join(c, "constant", f)), os.path.join(vd, "constant", f))
        for f in ("fvSchemes", "decomposeParDict"):
            shutil.copy(os.path.join(c, "system", f), os.path.join(vd, "system", f))
        sol = gc.d("fvSolution") + """
solvers { h { solver PBiCGStab; preconditioner DILU; tolerance 1e-10; relTol 0.001; } }
SIMPLE { nNonOrthogonalCorrectors 0; residualControl { h 1e-7; } }
relaxationFactors { equations { h 0.95; } }
"""
        open(os.path.join(vd, "system", "fvSolution"), "w").write(sol)
        for p in procs:
            q = os.path.join(vd, os.path.basename(p))
            os.makedirs(os.path.join(q, "0"))
            os.symlink(os.path.abspath(os.path.join(p, "constant")), os.path.join(q, "constant"))
            for f in keep:
                s = os.path.join(p, t, f)
                if os.path.exists(s):
                    shutil.copy(s, os.path.join(q, "0", f))
        V = VARIANTS[v]
        nm = write_change(vd, loads(mode, areas, V.get("adiabatic", ()), V.get("test", ())))
        mpi(np, f"changeDictionary -time 0 -dict system/{nm}", vd, "log.changeT")
        write_ctrl(vd, "thermoFoam", 0, iters, iters, every=10, mode=mode)
        t0 = time.time()
        mpi(np, "thermoFoam", vd, "log.thermo")
        res = last_residual(os.path.join(vd, "log.thermo"))
        print(f"{os.path.basename(c)} {v}: {time.time() - t0:.0f} s, h residual {res}", flush=True)


def last_residual(log):
    r = None; n = 0
    for line in open(log, errors="ignore"):
        if "Solving for h" in line:
            m = re.search(r"Initial residual = ([0-9.eE+-]+)", line)
            if m:
                r = float(m.group(1)); n += 1
    return f"{r:.2e} after {n} iterations" if r is not None else "none"


def read_variant(vd):
    """Last wall heat (W, into the air) and area-mean temperature (K) of every wall patch."""
    out = {}
    fs = sorted(glob.glob(os.path.join(vd, "postProcessing", "wallHeat", "*", "wallHeatFlux.dat")))
    last = {}
    for f in fs:
        for line in open(f):
            if line.startswith("#"):
                continue
            s = line.split()
            last[s[1]] = float(s[4])
    for n in WALLS:
        fs = sorted(glob.glob(os.path.join(vd, "postProcessing", f"T_{n}", "*", "surfaceFieldValue.dat")))
        T = None
        for f in fs:
            for line in open(f):
                if not line.startswith("#"):
                    T = float(line.split()[1])
        out[n] = {"Q_W": last.get(n), "T_K": T}
    return out


def do_table(c):
    res = {}
    for v in sorted(os.listdir(os.path.join(c, "var"))):
        res[v] = read_variant(os.path.join(c, "var", v))
    json.dump({"areas_m2": json.load(open(os.path.join(c, "areas.json"))), "variants": res},
              open(os.path.join(c, "table.json"), "w"), indent=1)
    print("wrote", os.path.join(c, "table.json"))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=["mesh", "flow", "heat", "therm", "table"])
    a.add_argument("case")
    a.add_argument("--np", type=int, default=6)
    a.add_argument("--iters", type=int, default=2500)
    a.add_argument("--write", type=int, default=500)
    a.add_argument("--only", nargs="*", default=[])
    o = a.parse_args()
    c = os.path.abspath(o.case)
    if o.step == "mesh":
        do_mesh(c, o.np)
    elif o.step == "flow":
        do_flow(c, o.np, o.iters, o.write)
    elif o.step == "heat":
        do_heat(c, o.np, o.iters, o.write)
    elif o.step == "therm":
        do_therm(c, o.np, o.only, o.iters)
    else:
        do_table(c)


if __name__ == "__main__":
    main()
