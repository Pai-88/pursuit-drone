#!/usr/bin/env python3
"""PURSUIT-1 airflow over the avionics: writes one OpenFOAM v2606 case (as ordered, 22 Nov 2026).

    python3 gen_case.py WORKDIR/NAME --mode hover|bench --base 16 --np 6

hover   four actuator disks at the hover thrust, open room, k-omega SST (buoyantSimpleFoam).
bench   props off, the aircraft standing on a bench, laminar natural convection (buoyantSimpleFoam).

The script only prepares solver input. OpenFOAM's own tools mesh and solve: blockMesh, surfaceFeatureExtract,
snappyHexMesh, topoSet, buoyantSimpleFoam, thermoFoam. Geometry comes from geometry/make_geometry.py (FreeCAD, from the
CAD STEP files). The rotor loading is the radial loading of the guard study (sim/duct_cfd/loading_gf2015.json) scaled to
the hover thrust, as in sim/duct_cfd/gen_case_v4.py, with the swirl force split into 12 sectors per band because a 3D
disk needs its direction to turn round the axis.
"""
import argparse, json, math, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GEO = json.load(open(os.path.join(HERE, "geometry", "geometry.json")))
STL = os.path.join(HERE, "geometry", "stl")
MASS = json.load(open(os.path.join(ROOT, "cad", "frame_b", "out", "mass_table.json")))
LOAD = json.load(open(os.path.join(ROOT, "sim", "duct_cfd", "loading_gf2015.json")))

T_ROOM = 298.15                   # K, 25 C (FUSION_PLAN load case LC1)
P_ATM = 101325.0                  # Pa
G0 = 9.80665
AUW_KG = MASS["total_g (est)"] * 1e-3
THRUST_N = AUW_KG * G0 / 4.0      # per rotor: the weight share, the motor test's hover point
OMEGA = LOAD["rpm"] * math.sqrt(THRUST_N / LOAD["T"]) * 2 * math.pi / 60.0      # rad/s, speed with sqrt(thrust)
NSEC = 12                         # angular sectors per radial band
Z_P = GEO["z_rotor_plane"] * 1e-3
DISK_T = 2.0e-3                   # actuator disk slab thickness, m
MOT = [(x * 1e-3, y * 1e-3) for x, y in GEO["motors_xy"]]
# Betaflight default, no yaw_motors_reversed in docs/deploy/betaflight_matrix1s.txt; seen from above:
# front left (45 deg) CW, rear left (135) CCW, rear right (225) CW, front right (315) CCW. +1 = CCW = omega along +z
SPIN = [-1, +1, -1, +1]

WALLS = ["board_top_open", "board_top_shadow", "board_bottom", "cell_lower", "cell_upper", "canopy_in", "canopy_out",
         "maixcam", "xiao", "flow_sensor", "camera", "tof_front", "frame", "motor1", "motor2", "motor3", "motor4"]

HDR = """FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}
"""


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def d(obj, cls="dictionary"):
    return HDR.format(cls=cls, obj=obj)


def v(p):
    return "(%.7g %.7g %.7g)" % tuple(p)


# ---------------------------------------------------------------------------------------------------- mesh dictionaries
def block_mesh(o, B):
    x0, x1, y0, y1, z0, z1 = B
    nx = int(round((x1 - x0) / (o.base * 1e-3))); ny = int(round((y1 - y0) / (o.base * 1e-3))); nz = int(round((z1 - z0) / (o.base * 1e-3)))
    bottom = "bench { type wall; faces ((0 3 2 1)); }" if o.mode == "bench" else "bottom { type patch; faces ((0 3 2 1)); }"
    return d("blockMeshDict") + f"""
scale 1;
vertices ( ({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0}) ({x0} {y1} {z0})
           ({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y1} {z1}) ({x0} {y1} {z1}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
edges ();
boundary
(
    sides {{ type patch; faces ((0 4 7 3) (1 2 6 5) (0 1 5 4) (3 7 6 2)); }}
    top {{ type patch; faces ((4 5 6 7)); }}
    {bottom}
);
mergePatchPairs ();
""", (nx, ny, nz)


def boxes(o):
    """Refinement boxes (x0 x1 y0 y1 z0 z1 in mm, level). The levels are the same on both meshes; the base cell sets the size."""
    if o.mode == "hover":
        b = [("b1", (-144, 144, -144, 144, -232, 112), 1), ("b2", (-96, 96, -96, 96, -128, 64), 2),
             ("b3", (-76, 76, -76, 76, -26, 46), 3)]
    else:
        b = [("b1", (-120, 120, -120, 120, -20, 180), 1), ("b2", (-88, 88, -88, 88, -20, 100), 2),
             ("b3", (-74, 74, -74, 74, -20, 52), 3)]
    b += [("bay", (-20, 20, -33, 40, -6, 20), 4),                # the channel under the cell and the plate underside
          ("can", (-13, 13, -38, 45, 14, 42), 4),                # canopy and cell
          ("mxc", (-48, -20, -6, 8, 2, 43), 4),                  # MaixCAM on its fin
          ("cam", (25, 55, -12, 12, -1, 37), 4),                 # camera and front range module
          ("brd", (-16, 16, -16.5, 16.5, 1.6, 15.5), 5)]         # round the flight board: 3 mm under it, 7 to 9 mm over it
    return b


def snappy(o):
    surf = {"board_top_open": (5, 5), "board_top_shadow": (5, 5), "board_bottom": (5, 5), "cell_lower": (5, 5),
            "cell_upper": (5, 5), "canopy_in": (5, 6), "canopy_out": (5, 6), "maixcam": (5, 5), "xiao": (5, 5),
            "flow_sensor": (4, 5), "camera": (4, 5), "tof_front": (4, 5), "frame": (o.framelevel, o.framelevel),
            "motor1": (4, 5), "motor2": (4, 5), "motor3": (4, 5), "motor4": (4, 5)}
    geo = "".join(f"    {n}.stl {{ type triSurfaceMesh; name {n}; }}\n" for n in WALLS)
    for nm, (x0, x1, y0, y1, z0, z1), _ in boxes(o):
        geo += f"    {nm} {{ type box; min ({x0*1e-3} {y0*1e-3} {z0*1e-3}); max ({x1*1e-3} {y1*1e-3} {z1*1e-3}); }}\n"
    reg = "".join(f"        {nm} {{ mode inside; levels ((1e15 {lv})); }}\n" for nm, _, lv in boxes(o))
    if o.mode == "hover":
        for i, (mx, my) in enumerate(MOT):
            geo += (f"    rd{i} {{ type cylinder; point1 ({mx} {my} {Z_P - 2e-3}); point2 ({mx} {my} {Z_P + 2e-3}); radius 0.0272; }}\n")
            reg += f"        rd{i} {{ mode inside; levels ((1e15 4)); }}\n"
    feat = "".join(f'        {{ file "{n}.eMesh"; level {5 if n != "frame" else 4}; }}\n' for n in WALLS)
    # thin walls (the 0.84 mm guards, the 0.6 mm canopy): cells inside a solid wall under three cells across are split,
    # up to gaplevel, so the wall stays closed after the cells inside it are removed
    gap = {n: f" gapLevel (3 3 {o.gaplevel}); gapMode inside;" for n in ("frame", "canopy_in", "canopy_out")}
    rs = "".join(f"        {n} {{ level ({a} {b});{gap.get(n, '')} patchInfo {{ type wall; }} }}\n" for n, (a, b) in surf.items())
    return d("snappyHexMeshDict") + f"""
castellatedMesh true;
snap            {"false" if o.castellate_only else "true"};
addLayers       false;
geometry
{{
{geo}}}
castellatedMeshControls
{{
    maxLocalCells 1500000;
    maxGlobalCells 9000000;
    minRefinementCells 10;
    maxLoadUnbalance 0.15;
    nCellsBetweenLevels {o.nbl};
    features
    (
{feat}    );
    refinementSurfaces
    {{
{rs}    }}
    resolveFeatureAngle 30;
    refinementRegions
    {{
{reg}    }}
    locationInMesh (0.1234 0.1357 0.1011);
    allowFreeStandingZoneFaces false;
}}
snapControls
{{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 60;
    nRelaxIter 5;
    nFeatureSnapIter 10;
    implicitFeatureSnap false;
    explicitFeatureSnap true;
    multiRegionFeatureSnap true;
}}
addLayersControls
{{
    relativeSizes true; layers {{ }}; expansionRatio 1.2; finalLayerThickness 0.4; minThickness 0.1; nGrow 0;
    featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
    maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0;
    nLayerIter 30;
}}
meshQualityControls
{{
    maxNonOrtho 65;
    maxBoundarySkewness 20;
    maxInternalSkewness 4;
    maxConcave 80;
    minVol 1e-16;
    minTetQuality 1e-15;
    minArea -1;
    minTwist 0.02;
    minDeterminant 0.001;
    minFaceWeight 0.02;
    minVolRatio 0.01;
    minTriangleTwist -1;
    nSmoothScale 4;
    errorReduction 0.75;
    relaxed {{ maxNonOrtho 75; }}
}}
mergeTolerance 1e-6;
"""


def feature_dict():
    body = d("surfaceFeatureExtractDict")
    for n in WALLS:
        body += f"""{n}.stl
{{
    extractionMethod extractFromSurface;
    includedAngle 150;
    subsetFeatures {{ nonManifoldEdges yes; openEdges yes; }}
    writeObj no;
}}
"""
    return body


def toposet():
    a = []
    bands = LOAD["bands"]
    for i, (mx, my) in enumerate(MOT):
        p1 = v((mx, my, Z_P - DISK_T / 2)); p2 = v((mx, my, Z_P + DISK_T / 2))
        a.append(f"{{ name diskset{i}; type cellSet; action new; source cylinderToCell; p1 {p1}; p2 {p2}; radius {LOAD['R']}; innerRadius {LOAD['hub']}; }}")
        a.append(f"{{ name disk{i}; type cellZoneSet; action new; source setToCellZone; set diskset{i}; }}")
        for b, B in enumerate(bands):
            for s in range(NSEC):
                t0 = 2 * math.pi * s / NSEC; t1 = 2 * math.pi * (s + 1) / NSEC
                n0 = (-math.sin(t0), math.cos(t0), 0); n1 = (math.sin(t1), -math.cos(t1), 0)
                nm = f"r{i}b{b}s{s}"
                a.append(f"{{ name c{nm}; type cellSet; action new; source cylinderToCell; p1 {p1}; p2 {p2}; radius {B['r1']}; innerRadius {B['r0']}; }}")
                a.append(f"{{ name c{nm}; type cellSet; action subset; source clipPlaneToCell; point ({mx} {my} 0); normal {v(n0)}; }}")
                a.append(f"{{ name c{nm}; type cellSet; action subset; source clipPlaneToCell; point ({mx} {my} 0); normal {v(n1)}; }}")
                a.append(f"{{ name {nm}; type cellZoneSet; action new; source setToCellZone; set c{nm}; }}")
    return d("topoSetDict") + "actions\n(\n" + "\n".join("    " + x for x in a) + "\n);\n"


RHO0 = P_ATM / (8314.46 / 28.96 * T_ROOM)      # kg/m3, air at the room state of THERMO below
NU0 = 1.849e-05 / RHO0                          # m2/s


def fv_options(kinematic):
    """Disk forces on the air: N for the compressible solver, N/rho (m4/s2) for simpleFoam."""
    sc = THRUST_N / sum(b["T"] for b in LOAD["bands"])       # the bands sum to the file's total within 2e-5
    k = 1.0 / RHO0 if kinematic else 1.0
    out = [d("fvOptions")]
    tot = 0.0
    for i, (mx, my) in enumerate(MOT):
        for b, B in enumerate(LOAD["bands"]):
            for s in range(NSEC):
                tm = 2 * math.pi * (s + 0.5) / NSEC
                Tb = B["T"] * sc / NSEC; Fb = B["Ft"] * sc / NSEC
                tot += Tb
                f = (-math.sin(tm) * SPIN[i] * Fb * k, math.cos(tm) * SPIN[i] * Fb * k, -Tb * k)   # force on the air
                out.append(f"""r{i}b{b}s{s}
{{
    type vectorSemiImplicitSource; active yes; selectionMode cellZone; cellZone r{i}b{b}s{s}; volumeMode absolute;
    sources {{ U {{ explicit {v(f)}; implicit 0; }} }}
}}""")
    assert abs(tot - 4 * THRUST_N) < 1e-9
    return "\n".join(out) + "\n" + LIMITS


LIMITS = """limitU { type limitVelocity; active yes; selectionMode all; U U; max 60; }
"""
LIMIT_T = """limitT { type limitTemperature; active yes; selectionMode all; min 280; max 450; }
"""


# ---------------------------------------------------------------------------------------------------- fields
def field(obj, cls, dim, internal, bcs):
    t = d(obj, cls) + f"dimensions {dim};\ninternalField uniform {internal};\nboundaryField\n{{\n"
    t += '    #includeEtc "caseDicts/setConstraintTypes"\n'
    for k, b in bcs.items():
        t += f"    {k} {{ {b} }}\n"
    return t + "}\n"


def fields(o):
    open_p = ["sides", "top"] + ([] if o.mode == "bench" else ["bottom"])
    F = {}
    Ub = {p: "type pressureInletOutletVelocity; value uniform (0 0 0);" for p in open_p}
    for n in WALLS:
        Ub[n] = "type noSlip;"
    if o.mode == "bench":
        Ub["bench"] = "type noSlip;"
    else:
        for i, (mx, my) in enumerate(MOT):
            Ub[f"motor{i+1}"] = f"type rotatingWallVelocity; origin ({mx} {my} 0); axis (0 0 1); omega {SPIN[i] * OMEGA:.3f}; value uniform (0 0 0);"
    F["U"] = field("U", "volVectorField", "[0 1 -1 0 0 0 0]", "(0 0 0)", Ub)
    Pr = {p: f"type totalPressure; p0 uniform {P_ATM}; value uniform {P_ATM};" for p in open_p}
    for n in WALLS + (["bench"] if o.mode == "bench" else []):
        Pr[n] = f"type fixedFluxPressure; value uniform {P_ATM};"
    F["p_rgh"] = field("p_rgh", "volScalarField", "[1 -1 -2 0 0 0 0]", P_ATM, Pr)
    Pc = {p: f"type calculated; value uniform {P_ATM};" for p in Pr}
    F["p"] = field("p", "volScalarField", "[1 -1 -2 0 0 0 0]", P_ATM, Pc)
    if o.mode == "hover":
        Pk = {p: "type totalPressure; p0 uniform 0; value uniform 0;" for p in open_p}
        for n in WALLS:
            Pk[n] = "type zeroGradient;"
        F["p.inc"] = field("p", "volScalarField", "[0 2 -2 0 0 0 0]", 0, Pk)
    Tb = {p: f"type inletOutlet; inletValue uniform {T_ROOM}; value uniform {T_ROOM};" for p in open_p}
    for n in WALLS:
        Tb[n] = "type zeroGradient;"
    if o.mode == "bench":
        Tb["bench"] = f"type fixedValue; value uniform {T_ROOM};"
    F["T"] = field("T", "volScalarField", "[0 0 0 1 0 0 0]", T_ROOM, Tb)
    if o.mode == "hover":
        k0, w0 = 1e-4, 10.0
        walls = WALLS
        ko = {p: f"type inletOutlet; inletValue uniform {k0}; value uniform {k0};" for p in open_p}
        om = {p: f"type inletOutlet; inletValue uniform {w0}; value uniform {w0};" for p in open_p}
        nu = {p: "type calculated; value uniform 0;" for p in open_p}
        al = {p: "type calculated; value uniform 0;" for p in open_p}
        for n in walls:
            ko[n] = f"type kqRWallFunction; value uniform {k0};"
            om[n] = f"type omegaWallFunction; value uniform {w0};"
            nu[n] = "type nutUSpaldingWallFunction; value uniform 0;"
            al[n] = "type compressible::alphatJayatillekeWallFunction; Prt 0.85; value uniform 0;"
        F["k"] = field("k", "volScalarField", "[0 2 -2 0 0 0 0]", k0, ko)
        F["omega"] = field("omega", "volScalarField", "[0 0 -1 0 0 0 0]", w0, om)
        F["nut"] = field("nut", "volScalarField", "[0 2 -1 0 0 0 0]", 0, nu)
        F["alphat"] = field("alphat", "volScalarField", "[1 -1 -1 0 0 0 0]", 0, al)
    return F


THERMO = d("thermophysicalProperties") + """
thermoType { type heRhoThermo; mixture pureMixture; transport const; thermo hConst; equationOfState perfectGas;
             specie specie; energy sensibleEnthalpy; }
mixture
{
    specie { molWeight 28.96; }
    thermodynamics { Cp 1006; Hf 0; }
    transport { mu 1.849e-05; Pr 0.713; }
}
"""


def control(o):
    return d("controlDict") + f"""
application buoyantSimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {o.iters}; deltaT 1;
writeControl timeStep; writeInterval {o.write}; purgeWrite 2; writeFormat binary; writePrecision 8; writeCompression off;
timeFormat general; timePrecision 6; runTimeModifiable true;
functions
{{
    residuals {{ type solverInfo; libs (utilityFunctionObjects); fields (U p_rgh h k omega); writeResidualFields no;
                 writeControl timeStep; writeInterval 10; }}
    #includeIfPresent "monitors"
}}
"""


def monitors(every=20, mode="hover"):
    """Function objects: integral wall heat flux and area-mean temperature on every wall patch, and the enthalpy
    leaving through the open boundaries (the energy check: sum over walls = sum over open boundaries)."""
    t = "wallHeat { type wallHeatFlux; libs (fieldFunctionObjects); patches (%s); writeControl timeStep; writeInterval %d; log false; }\n" % (" ".join(WALLS), every)
    for n in WALLS:
        t += ("T_%s { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name %s; operation areaAverage; "
              "fields (T); writeFields false; writeControl timeStep; writeInterval %d; log false; }\n" % (n, n, every))
    for n in ["sides", "top"] + ([] if mode == "bench" else ["bottom"]):
        t += ("phiT_%s { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name %s; operation weightedSum; "
              "weightField phi; fields (T); writeFields false; writeControl timeStep; writeInterval %d; log false; }\n" % (n, n, every))
        t += ("phi_%s { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name %s; operation sum; "
              "fields (phi); writeFields false; writeControl timeStep; writeInterval %d; log false; }\n" % (n, n, every))
    return t


def monitors_flow(every=20):
    """Disk-mean velocity of each rotor, for the convergence of the cold flow."""
    return "".join("disk%d { type volFieldValue; libs (fieldFunctionObjects); fields (U); operation volAverage; regionType cellZone; "
                   "name disk%d; writeFields false; writeControl timeStep; writeInterval %d; log false; }\n" % (i, i, every) for i in range(4))


def fv_schemes(o):
    turb = "div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind;" if o.mode == "hover" else ""
    return d("fvSchemes") + f"""
ddtSchemes {{ default steadyState; }}
gradSchemes {{ default Gauss linear; grad(U) cellLimited Gauss linear 1; grad(h) cellLimited Gauss linear 1; }}
divSchemes
{{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,h) bounded Gauss linearUpwind grad(h);
    div(phi,K) bounded Gauss linear;
    {turb}
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
    div(phiv,p) Gauss linear;
}}
laplacianSchemes {{ default Gauss linear limited corrected 0.33; }}
interpolationSchemes {{ default linear; }}
snGradSchemes {{ default limited corrected 0.33; }}
wallDist {{ method meshWave; }}
"""


def fv_solution_buoyant(mode):
    u_rel, h_rel, p_rel = (0.4, 0.7, 0.7) if mode == "hover" else (0.3, 0.5, 0.6)
    pred = "no" if mode == "hover" else "yes"
    return d("fvSolution") + f"""
solvers
{{
    p_rgh {{ solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; nCellsInCoarsestLevel 200; }}
    "(U|h|k|omega)" {{ solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }}
}}
SIMPLE
{{
    momentumPredictor {pred};
    nNonOrthogonalCorrectors 0;
    pRefCell 0; pRefValue {P_ATM};
    residualControl {{ p_rgh 1e-6; U 1e-6; h 1e-7; "(k|omega)" 1e-6; }}
}}
relaxationFactors
{{
    fields {{ rho 1.0; p_rgh {p_rel}; }}
    equations {{ U {u_rel}; h {h_rel}; "(k|omega)" 0.4; }}
}}
"""


def fv_solution_inc():
    return d("fvSolution") + """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; nCellsInCoarsestLevel 200; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
SIMPLE
{
    consistent yes;
    nNonOrthogonalCorrectors 0;
    residualControl { p 2e-5; U 2e-6; "(k|omega)" 5e-6; }
}
relaxationFactors { fields { p 1.0; } equations { U 0.7; "(k|omega)" 0.5; } }
"""


def main():
    a = argparse.ArgumentParser()
    a.add_argument("case")
    a.add_argument("--mode", choices=["hover", "bench"], default="hover")
    a.add_argument("--base", type=float, default=16.0, help="background cell, mm")
    a.add_argument("--np", type=int, default=6)
    a.add_argument("--iters", type=int, default=2500)
    a.add_argument("--write", type=int, default=500)
    a.add_argument("--gaplevel", type=int, default=6)
    a.add_argument("--nbl", type=int, default=1, help="buffer cells between refinement levels")
    a.add_argument("--framelevel", type=int, default=4)
    a.add_argument("--castellate-only", action="store_true")
    o = a.parse_args()
    c = o.case
    if os.path.exists(c):
        shutil.rmtree(c)
    B = (-0.208, 0.208, -0.208, 0.208, -0.304, 0.176) if o.mode == "hover" else (-0.16, 0.16, -0.16, 0.16, -0.0138, 0.26)
    bm, n = block_mesh(o, B)
    w(f"{c}/system/blockMeshDict", bm)
    w(f"{c}/system/snappyHexMeshDict", snappy(o))
    w(f"{c}/system/surfaceFeatureExtractDict", feature_dict())
    w(f"{c}/system/decomposeParDict", d("decomposeParDict") + f"numberOfSubdomains {o.np};\nmethod scotch;\n")
    w(f"{c}/system/controlDict", control(o))
    w(f"{c}/system/monitors", monitors(20, o.mode))
    w(f"{c}/system/fvSchemes", fv_schemes(o))
    w(f"{c}/system/fvSolution.buoyant", fv_solution_buoyant(o.mode))
    if o.mode == "hover":
        w(f"{c}/system/fvSolution.inc", fv_solution_inc())
    shutil.copy(f"{c}/system/fvSolution.buoyant", f"{c}/system/fvSolution")
    os.makedirs(f"{c}/constant/triSurface", exist_ok=True)
    for f in os.listdir(STL):
        shutil.copy(os.path.join(STL, f), f"{c}/constant/triSurface/{f}")
    w(f"{c}/constant/g", d("g", "uniformDimensionedVectorField") + f"dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 {-G0});\n")
    w(f"{c}/constant/thermophysicalProperties", THERMO)
    if o.mode == "hover":
        w(f"{c}/constant/turbulenceProperties", d("turbulenceProperties") +
          "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n")
        w(f"{c}/system/topoSetDict", toposet())
        w(f"{c}/constant/fvOptions.kin", fv_options(True))
        w(f"{c}/constant/fvOptions.N", fv_options(False) + LIMIT_T)
        w(f"{c}/constant/transportProperties", d("transportProperties") + f"transportModel Newtonian;\nnu {NU0:.6g};\n")
    else:
        w(f"{c}/constant/turbulenceProperties", d("turbulenceProperties") + "simulationType laminar;\n")
        w(f"{c}/constant/fvOptions", d("fvOptions") + LIMIT_T)
    for k, t in fields(o).items():
        w(f"{c}/0.orig/{k}", t)
    json.dump({"mode": o.mode, "base_mm": o.base, "cells_block": n, "domain_m": B, "T_room_K": T_ROOM, "auw_g": MASS["total_g (est)"],
               "thrust_per_rotor_N": THRUST_N if o.mode == "hover" else 0.0, "omega_rad_s": OMEGA if o.mode == "hover" else 0.0,
               "spin_ccw_positive": SPIN, "motors_m": MOT}, open(f"{c}/case.json", "w"), indent=1)
    print("wrote", c, "block", n, "thrust per rotor %.4f N, %.0f rpm" % (THRUST_N, OMEGA * 60 / 2 / math.pi))


if __name__ == "__main__":
    main()
