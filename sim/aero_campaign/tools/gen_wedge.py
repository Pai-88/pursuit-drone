"""Axisymmetric (5 deg wedge) RANS case of one Gemfan 2015 rotor in the lip duct (or open), in free air, above a floor
or below a ceiling.

Derived from sim/duct_cfd/gen_case_v4.py (same actuator disk, same BEMT band loading with swirl, same duct section and
block topology, same solver settings). Additions for the aero campaign:
  --floor F    a no-slip floor F mm below the rotor plane (the downstream end of the domain becomes a wall)
  --ceiling C  a no-slip ceiling C mm above the rotor plane (the upstream end becomes a wall)
  --rfar       radial extent in rotor radii (12 by default: room for the wall jet to leave)
  two-sided cell grading towards a floor or ceiling, force monitors on every wall, a residual log (solverInfo),
  decomposeParDict for a small parallel run, ascii output (the face-flux power reads the final phi).

    python gen_wedge.py CASE [--duct] [--floor MM] [--ceiling MM] [--res 1.0] [--thrust N] [--ranks 2]

Units: metres and newtons in the case, mm on the command line. Axis x along the rotor axis in the direction of the
induced flow (downward in the aircraft), r radial. The duct runs from its lip top x0 to its exit x1 (x0 = -3.5 mm,
x1 = +11.6 mm with the defaults, as the frame: lip top 3.5 mm above the blade plane, guard down to the plate).
"""
import argparse
import json
import math
import os
import shutil

WEDGE = 5.0                        # degrees
RHO = 1.2                          # kg/m3
NU = 1.5e-5                        # m2/s
HERE = os.path.dirname(os.path.abspath(__file__))
LOADFILE = os.path.normpath(os.path.join(HERE, "..", "..", "duct_cfd", "loading_gf2015.json"))


def ap(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("case")
    a.add_argument("--duct", action="store_true")
    a.add_argument("--D", type=float, default=50.8)
    a.add_argument("--hub", type=float, default=3.048)
    a.add_argument("--gap", type=float, default=0.85, help="tip gap, mm (params.json lipduct_tip_gap)")
    a.add_argument("--lip", type=float, default=2.5, help="lip radius, mm (params.json lipduct_rl)")
    a.add_argument("--length", type=float, default=15.1, help="lip top to exit, mm")
    a.add_argument("--wall", type=float, default=0.84)
    a.add_argument("--top", type=float, default=3.5, help="lip top above the rotor plane, mm")
    a.add_argument("--thrust", type=float, default=0.2828, help="rotor (disk) thrust, N")
    a.add_argument("--res", type=float, default=1.0, help="mesh refinement factor")
    a.add_argument("--far", type=float, default=6.0, help="upstream extent without a ceiling, rotor radii")
    a.add_argument("--down", type=float, default=12.0, help="downstream extent without a floor, rotor radii")
    a.add_argument("--rfar", type=float, default=12.0, help="radial extent, rotor radii")
    a.add_argument("--floor", type=float, default=0.0, help="rotor plane to floor, mm (0: no floor)")
    a.add_argument("--ceiling", type=float, default=0.0, help="rotor plane to ceiling, mm (0: no ceiling)")
    a.add_argument("--iters", type=int, default=4000)
    a.add_argument("--ranks", type=int, default=2)
    a.add_argument("--turb", default="sst", choices=["sst", "laminar"])
    a.add_argument("--k0", type=float, default=1e-4)
    a.add_argument("--w0", type=float, default=10.0)
    a.add_argument("--swirl", type=int, default=1)
    a.add_argument("--loadfile", default=LOADFILE)
    a.add_argument("--uniform", action="store_true", help="uniform disk loading (12 equal-area-loading bands), no swirl")
    a.add_argument("--rgrade", type=float, default=8.0, help="radial cell growth over the outer block")
    a.add_argument("--wjet", type=float, default=4.0, help="largest axial cell in the floor block, in units of h")
    return a.parse_args(argv)


def pt(x, r, s):                                 # s = -1 front plane, +1 back plane
    th = math.radians(WEDGE / 2) * s
    return (x, r * math.cos(th), r * math.sin(th))


def fmt(p):
    return "(%.8g %.8g %.8g)" % p


def n(len_m, h):                                 # cell count for a span at target size h
    return max(2, int(round(len_m / h)))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def _series(a, c, r):
    out, s = [], a
    while s < c * 0.999 and len(out) < 400:
        out.append(s)
        s *= r
    return out


def ramp(L, a, b, c, r=1.12):
    """Cells along a span L: about a at the start, b at the end, at most c between, growth r per cell.
    Returns (number of cells, blockMesh grading entry)."""
    cc = c
    for _ in range(200):
        s1, s2 = _series(a, cc, r), _series(b, cc, r)
        if sum(s1) + sum(s2) <= 0.85 * L:
            break
        cc *= 0.95
        if cc <= max(a, b):
            s1, s2 = [], []
            cc = max(a, b)
            break
    Lm = L - sum(s1) - sum(s2)
    nm = max(1, int(round(Lm / cc)))
    segs = []
    if len(s1) >= 2:
        segs.append((sum(s1), len(s1), s1[-1] / s1[0]))
    elif s1:
        Lm += sum(s1); nm += 1
    segs_mid = (Lm, nm, 1.0)
    tail = []
    if len(s2) >= 2:
        tail.append((sum(s2), len(s2), s2[0] / s2[-1]))
    elif s2:
        segs_mid = (Lm + sum(s2), nm + 1, 1.0)
    segs = segs + [segs_mid] + tail
    N = sum(k for _, k, _ in segs)
    if len(segs) == 1:
        return N, "1"
    spec = "(" + " ".join("(%.6g %.6g %.6g)" % (l / L, k / N, e) for l, k, e in segs) + ")"
    return N, spec


HDR = """FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}
"""


def block_mesh(o):
    mm = 1e-3
    Rp = o.D / 2 * mm
    rh = o.hub * mm
    xin = -o.ceiling * mm if o.ceiling > 0 else -o.far * Rp
    xout = o.floor * mm if o.floor > 0 else o.down * Rp
    rfar = o.rfar * Rp
    h = 0.6 * mm / o.res                          # cell size near the rotor and duct
    verts, blocks, edges = [], [], []

    def V(x, r):                                  # returns (front index, back index)
        verts.append(pt(x, r, -1)); verts.append(pt(x, r, +1))
        return len(verts) - 2, len(verts) - 1

    def hexa(a, b, c, d, nx, nr, gx="1", gr="1"):  # a,b,c,d anticlockwise in (x, r)
        f = [a[0], b[0], c[0], d[0]]; k = [a[1], b[1], c[1], d[1]]
        blocks.append("hex (%s) (%d %d 1) simpleGrading (%s %s 1)" % (
            " ".join(map(str, f + k)), nx, nr, gx, gr))

    def poly(i_pair, j_pair, pts):                # same polyline on both planes
        for s, side in ((-1, 0), (1, 1)):
            body = " ".join(fmt(pt(x, r, s)) for x, r in pts)
            edges.append("polyLine %d %d (%s)" % (i_pair[side], j_pair[side], body))

    def upstream(L):                              # first block, towards the disk or duct
        if o.ceiling > 0:
            return ramp(L, 0.8 * h, 0.5 * h, 3 * h)
        return n(L, 4 * h), "%g" % (1 / 8)

    def downstream(L, first):                     # last block, from the disk or duct exit
        if o.floor > 0:
            return ramp(L, first, 0.5 * h, o.wjet * h)
        return n(L, 4 * h), "8"

    if not o.duct:
        X = [xin, -0.5 * mm, 0.5 * mm, xout]
        R = [rh, Rp, rfar]
        g = {}
        for i, x in enumerate(X):
            for j, r in enumerate(R):
                g[i, j] = V(x, r)
        nxs = [upstream(-0.5 * mm - xin), (2, "1"), downstream(xout - 0.5 * mm, 0.5 * mm)]
        nrs = [(n(Rp - rh, h), "1"), (n(rfar - Rp, 4 * h * o.rgrade / 8.0), "%g" % o.rgrade)]
        for i in range(3):
            for j in range(2):
                nx, gx = nxs[i]; nr, gr = nrs[j]
                hexa(g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1], nx, nr, gx, gr)
        duct = None
    else:
        L = o.length * mm; t = o.wall * mm; rl = max(o.lip, o.wall / 2) * mm
        x0 = -o.top * mm                           # lip top (leading edge)
        x1 = x0 + L                                # exit (trailing edge)
        xa = x0 + rl                               # nose meets the straight inner wall
        assert xa < -0.6 * mm, "the rotor disk must sit in the straight part of the duct"
        Ri = Rp + o.gap * mm
        Rnose = Ri + 2 * rl
        Rte = Ri + t

        def nosept(phi):                           # phi = 0 at the inner wall, pi/2 at the leading edge, pi on top
            return (xa - rl * math.sin(phi), Ri + rl - rl * math.cos(phi))
        xp = xa - rl * math.sin(math.pi / 4)
        r1u, r2u = nosept(math.pi / 4)[1], nosept(3 * math.pi / 4)[1]
        xb = xp - max(4 * rl, 3 * mm)              # transition block: takes the nose curvature
        xc = xa + 2 * rl                           # end of the bead's faired back
        assert xc < x1 - 1 * mm, "duct too short for its bead"
        assert xin < xb - 2 * mm, "ceiling too close to the lip for this blocking"
        assert xout > x1 + 2 * mm, "floor too close to the exit for this blocking"
        X = [xin, xb, xp, xa, xc, x1, xout]
        g = {}
        for i, x in enumerate(X):
            g[i, 0] = V(x, rh)
            g[i, 1] = V(x, r1u if i <= 2 else Ri)
            g[i, 2] = V(x, r2u if i <= 2 else (Rnose if i == 3 else Rte))
            g[i, 3] = V(x, rfar)
        up = upstream(xb - xin)
        nx = [up, (max(6, n(xp - xb, h / 2)), "1"), (max(4, n(xa - xp, h / 3)), "1"),
              (max(6, n(xc - xa, h / 2)), "1"), (n(x1 - xc, h), "1"), downstream(xout - x1, h)]
        rspec = [(n(Ri - rh, h), "1"), (max(8, n(2 * rl, h / 3)), "1"), (n(rfar - Rnose, 4 * h), "8")]
        solid = {(2, 1), (3, 1), (4, 1)}
        for i in range(6):
            for j in range(3):
                if (i, j) in solid:
                    continue
                nxx, gx = nx[i]; nr, gr = rspec[j]
                hexa(g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1], nxx, nr, gx, gr)
        k = 12
        poly(g[2, 1], g[2, 2], [nosept(math.pi / 4 + math.pi / 2 * q / k) for q in range(1, k)])
        poly(g[2, 1], g[3, 1], [nosept(math.pi / 4 - math.pi / 4 * q / k) for q in range(1, k)])
        poly(g[2, 2], g[3, 2], [nosept(3 * math.pi / 4 + math.pi / 4 * q / k) for q in range(1, k)])
        fair = [(xa + (xc - xa) * q / k, Rte + (Rnose - Rte) * (1 + math.cos(math.pi * q / k)) / 2) for q in range(1, k)]
        poly(g[3, 2], g[4, 2], fair)
        duct = dict(x0=x0, x1=x1, Ri=Ri, Rnose=Rnose, Rte=Rte, rl=rl, t=t, L=L)
    vs = "\n".join("    " + fmt(p) for p in verts)
    text = HDR.format(cls="dictionary", obj="blockMeshDict") + """
convertToMeters 1;
vertices
(
%s
);
blocks
(
%s
);
edges
(
%s
);
defaultPatch { name walls; type wall; }
boundary
(
%s
);
""" % (vs, "\n".join("    " + b for b in blocks), "\n".join("    " + e for e in edges),
       patches(blocks, verts, o, xin, xout, rfar, rh))
    return text, dict(Rp=Rp, rh=rh, duct=duct, xin=xin, xout=xout, rfar=rfar, h=h)


def patches(blocks, verts, o, xin, xout, rfar, rh):
    """Boundary faces by geometry: every block face that is a domain or obstacle boundary."""
    faces = {"front": [], "back": [], "inlet": [], "outlet": [], "farfield": [], "hub": [], "duct": []}
    count, allf = {}, []
    for b in blocks:
        ids = list(map(int, b.split("(")[1].split(")")[0].split()))
        f0, f1, f2, f3, k0, k1, k2, k3 = ids
        fs = {"front": (f0, f3, f2, f1), "back": (k0, k1, k2, k3),
              "rlo": (f0, f1, k1, k0), "rhi": (f3, k3, k2, f2),
              "xlo": (f0, k0, k3, f3), "xhi": (f1, f2, k2, k1)}
        for key, f in fs.items():
            sk = tuple(sorted(f))
            count[sk] = count.get(sk, 0) + 1
            allf.append((key, f, sk))
    for key, f, sk in allf:
        if key in ("front", "back"):
            faces[key].append(f); continue
        if count[sk] > 1:
            continue
        xs = [verts[i][0] for i in f]; rs = [math.hypot(verts[i][1], verts[i][2]) for i in f]
        if all(abs(x - xin) < 1e-9 for x in xs):
            faces["inlet"].append(f)
        elif all(abs(x - xout) < 1e-9 for x in xs):
            faces["outlet"].append(f)
        elif all(abs(r - rfar) < 1e-7 for r in rs):
            faces["farfield"].append(f)
        elif all(abs(r - rh) < 1e-7 for r in rs):
            faces["hub"].append(f)
        else:
            faces["duct"].append(f)
    if o.ceiling > 0:
        faces["ceiling"] = faces.pop("inlet")
    if o.floor > 0:
        faces["floor"] = faces.pop("outlet")
    types = {"front": "wedge", "back": "wedge", "inlet": "patch", "outlet": "patch", "farfield": "patch",
             "hub": "wall", "duct": "wall", "floor": "wall", "ceiling": "wall"}
    out = []
    for name, fl in faces.items():
        if not fl:
            continue
        out.append("    %s { type %s; faces ( %s ); }" % (
            name, types[name], " ".join("(%s)" % " ".join(map(str, f)) for f in fl)))
    return "\n".join(out)


def main(argv=None):
    o = ap(argv)
    if os.path.exists(o.case):
        shutil.rmtree(o.case)
    bm, geo = block_mesh(o)
    write(f"{o.case}/system/blockMeshDict", bm)
    Rp, rh = geo["Rp"], geo["rh"]
    has_duct = geo["duct"] is not None
    frac = WEDGE / 360.0
    if o.uniform:
        nb = 12
        e = [rh + (Rp - rh) * i / nb for i in range(nb + 1)]
        A = math.pi * (Rp ** 2 - rh ** 2)
        bands = [(e[i], e[i + 1], o.thrust * math.pi * (e[i + 1] ** 2 - e[i] ** 2) / A, 0.0) for i in range(nb)]
    else:
        L = json.load(open(o.loadfile))
        sc = o.thrust / L["T"]
        bands = [(b["r0"], b["r1"], b["T"] * sc, b["Ft"] * sc * o.swirl) for b in L["bands"]]
        bands[0] = (rh, bands[0][1], bands[0][2], bands[0][3])
        bands[-1] = (bands[-1][0], Rp, bands[-1][2], bands[-1][3])
    acts, fvo = [], []
    for i, (r0, r1, Tb, Fb) in enumerate(bands):
        acts.append("""    { name b%dc; type cellSet; action new; source cylinderToCell;
      p1 (-0.0005 0 0); p2 (0.0005 0 0); radius %.8g; innerRadius %.8g; }
    { name band%d; type cellZoneSet; action new; source setToCellZone; set b%dc; }""" % (i, r1, r0, i, i))
        fvo.append("""band%d
{
    type            vectorSemiImplicitSource;
    selectionMode   cellZone;
    cellZone        band%d;
    volumeMode      absolute;
    sources { U { explicit (%.8g 0 %.8g); implicit 0; } }
}""" % (i, i, Tb / RHO * frac, Fb / RHO * frac))
    write(f"{o.case}/system/topoSetDict", HDR.format(cls="dictionary", obj="topoSetDict") +
          "actions\n(\n" + "\n".join(acts) + "\n);\n")
    write(f"{o.case}/constant/fvOptions", HDR.format(cls="dictionary", obj="fvOptions") + "\n".join(fvo) + "\n")
    write(f"{o.case}/constant/transportProperties", HDR.format(cls="dictionary", obj="transportProperties") +
          "transportModel Newtonian;\nnu %g;\n" % NU)
    if o.turb == "sst":
        tp = "simulationType RAS;\nRAS { model kOmegaSST; turbulence on; printCoeffs off; }\n"
    else:
        tp = "simulationType laminar;\n"
    write(f"{o.case}/constant/momentumTransport", HDR.format(cls="dictionary", obj="momentumTransport") + tp)
    write(f"{o.case}/constant/turbulenceProperties", HDR.format(cls="dictionary", obj="turbulenceProperties") +
          tp.replace("model kOmegaSST", "RASModel kOmegaSST"))
    walls = ["hub"] + (["duct"] if has_duct else []) + (["floor"] if o.floor > 0 else []) + \
            (["ceiling"] if o.ceiling > 0 else [])
    openp = ["farfield"] + ([] if o.ceiling > 0 else ["inlet"])
    outp = [] if o.floor > 0 else ["outlet"]

    def field(name, cls, dim, internal, bcs):
        body = HDR.format(cls=cls, obj=name) + "dimensions %s;\ninternalField uniform %s;\nboundaryField\n{\n" % (dim, internal)
        for k, v in bcs.items():
            body += "    %s { %s }\n" % (k, v)
        body += "    front { type wedge; }\n    back { type wedge; }\n}\n"
        write(f"{o.case}/0/{name}", body)

    U = {p: "type pressureInletOutletVelocity; value uniform (0 0 0);" for p in openp}
    U.update({p: "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);" for p in outp})
    U["hub"] = "type slip;"
    U.update({p: "type noSlip;" for p in walls if p != "hub"})
    field("U", "volVectorField", "[0 1 -1 0 0 0 0]", "(0 0 0)", U)
    P = {p: "type totalPressure; p0 uniform 0; value uniform 0;" for p in openp}
    P.update({p: "type fixedValue; value uniform 0;" for p in outp})
    P.update({p: "type zeroGradient;" for p in walls})
    field("p", "volScalarField", "[0 2 -2 0 0 0 0]", "0", P)

    def tbc(val, wallfn):
        d = {p: "type inletOutlet; inletValue uniform %g; value uniform %g;" % (val, val) for p in openp + outp}
        d["hub"] = "type slip;"
        d.update({p: wallfn for p in walls if p != "hub"})
        return d
    field("k", "volScalarField", "[0 2 -2 0 0 0 0]", str(o.k0), tbc(o.k0, "type kqRWallFunction; value uniform %g;" % o.k0))
    field("omega", "volScalarField", "[0 0 -1 0 0 0 0]", str(o.w0),
          tbc(o.w0, "type omegaWallFunction; value uniform %g;" % o.w0))
    nut = {p: "type calculated; value uniform 0;" for p in openp + outp}
    nut["hub"] = "type calculated; value uniform 0;"
    if has_duct:
        nut["duct"] = "type nutLowReWallFunction; value uniform 0;"     # as gen_case_v4
    for p in ("floor", "ceiling"):
        if p in walls:
            nut[p] = "type nutUSpaldingWallFunction; value uniform 0;"
    field("nut", "volScalarField", "[0 2 -1 0 0 0 0]", "0", nut)
    bandfo = "\n".join("""    b%dU { type volFieldValue; libs (fieldFunctionObjects); fields (U); operation volAverage;
            regionType cellZone; name band%d; writeFields false; writeControl timeStep; writeInterval 10; log false; }"""
                       % (i, i) for i in range(len(bands)))
    forcefo = "\n".join("""    %sF { type forces; libs (forces); patches (%s); rho rhoInf; rhoInf %g; CofR (0 0 0);
            writeControl timeStep; writeInterval 10; log false; }""" % (p, p, RHO) for p in walls if p != "hub")
    write(f"{o.case}/system/controlDict", HDR.format(cls="dictionary", obj="controlDict") + """
application simpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime %d; deltaT 1;
writeControl timeStep; writeInterval %d; purgeWrite 1; writeFormat ascii; writePrecision 9;
runTimeModifiable true;
functions
{
    residuals { type solverInfo; libs (utilityFunctionObjects); fields (U p k omega); writeResidualFields no; }
%s
%s
}
""" % (o.iters, o.iters, bandfo, forcefo))
    write(f"{o.case}/system/fvSchemes", HDR.format(cls="dictionary", obj="fvSchemes") + """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U);
             div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind;
             div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""")
    write(f"{o.case}/system/fvSolution", HDR.format(cls="dictionary", obj="fvSolution") + """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.05; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.1; }
}
SIMPLE { nNonOrthogonalCorrectors %d; consistent yes;
         residualControl { p 2e-6; U 2e-7; "(k|omega)" 2e-6; } }
relaxationFactors { equations { U 0.7; ".*" 0.7; } fields { p 0.5; } }
""" % (1 if has_duct else 0))
    write(f"{o.case}/system/decomposeParDict", HDR.format(cls="dictionary", obj="decomposeParDict") +
          "numberOfSubdomains %d;\nmethod scotch;\n" % max(1, o.ranks))
    d = dict(vars(o), bands=bands, wedge=WEDGE, rho=RHO, duct_geo=geo["duct"], Rp=Rp, rh=rh,
             xin=geo["xin"], xout=geo["xout"], rfar_m=geo["rfar"], h=geo["h"], walls=walls,
             rotor_thrust_N=sum(b[2] for b in bands))
    if has_duct:
        d["exit_to_floor_mm"] = (o.floor - (o.length - o.top)) if o.floor > 0 else None
        d["lip_to_ceiling_mm"] = (o.ceiling - o.top) if o.ceiling > 0 else None
    json.dump(d, open(f"{o.case}/case.json", "w"), indent=1)
    print("wrote", o.case)


if __name__ == "__main__":
    main()
