"""3D OpenFOAM case of the aircraft (or one duct) with actuator disks, from a JSON spec. snappyHexMesh on a blockMesh
box; the rotors are BEMT-loaded actuator disks in 12 radial bands with swirl, as the axisymmetric cases.

    python3 gen3d.py SPEC.json            -> writes the case folder named in the spec

Spec keys (lengths in metres, forces in newtons):
  case        case folder
  geom        folder of STL files (metres) and parts.json: [{"name", "file", "level": [min, max], "group"}]
  domain      {"min": [x, y, z], "max": [x, y, z]}; base: background cell size
  regions     [{"type": "box", "min", "max", "level"} | {"type": "cylinder", "p1", "p2", "radius", "level"}
               | {"type": "distance", "surface", "levels": [[d, level], ...]}]
  rotors      [{"name", "centre": [x, y, z], "axis": [0, 0, 1], "spin": +1 (anticlockwise seen from above) or -1,
                "thrust"}]
  disk        {"thickness", "hub", "R"}; loading: BEMT band file (sim/duct_cfd/loading_gf2015.json)
  flow        {"type": "hover"} or {"type": "freestream", "U": [ux, uy, uz]}
  walls       {"zmin": "floor"} etc.: box faces that are no-slip walls
  cofr        moment reference point (the centre of gravity)
  location    a point in the fluid; ranks; iters; features (includedAngle); write ("binary")
Axes: x forward, y left, z up (the frame's own axes), origin at the frame centre on the bed face.

Rotor model (optional; a spec without these keys generates exactly as before):
  rotor_model "coded" (default: the BEMT-band vectorCodedSource above) or "rotorDisk" (OpenFOAM's stock rotorDisk
              fvOption, blade-element forces from the local velocity; rotor "thrust" and "loading" are then unused)
  rotordisk   {"blade": blade JSON (rotor_model/tools/xfoil_polars.py: stations with r m, twist deg, chord m,
                and a polar file of alpha_deg Cl Cd per station), "rpm": rev/min (magnitude),
               "frame": "inflow" (default) or "blade", "tip_B": B (default 1), "cw": "mirror" (default) or "stock",
               "rhoRef": density (default 1.2)}
              Per rotor, "rpm" and "blade" override these. The rpm sign comes from "spin" (+1 anticlockwise seen
              from the +axis side, rpm > 0; -1 clockwise, rpm < 0).
              frame "inflow": rotorDisk puts the lift coefficient along the rotor axis and the drag coefficient
              along the tangent (no rotation by the inflow angle), so the station tables are written as the axial
              and tangential force coefficients Cn = Cl cos(phi) - Cd sin(phi), Ct = Cl sin(phi) + Cd cos(phi),
              phi = twist - alpha (exact at each station: rotorDisk's own alpha is twist - phi with theta0 = 0).
              frame "blade": the raw Cl and Cd (rotorDisk as shipped: no induced torque).
              tip_B: lift set to zero beyond B R (Prandtl's B factor); with frame "inflow" it is applied in the
              tables and rotorDisk's tipEffect is 1, with frame "blade" it is rotorDisk's tipEffect.
              cw "mirror": clockwise rotors get the tables mirrored, (alpha, Cd, Cl) -> (-alpha, -Cd, Cl), because
              rotorDisk at rpm < 0 evaluates the table at minus the true angle of attack and keeps the drag sign of
              an anticlockwise rotor (rotor_model/RESULTS.md, direction test); "stock" leaves them as given.
              Function objects per rotor <name>, executed at write times ("write_every") on the written field
              <name>:rotorForce (force on the rotor per unit volume over density; readFields loads it,
              removeRegisteredObject drops it after use): exprField rotorT_<name>, rotorQ_<name>,
              rotorP_<name> integrated over the cellZone <name>_disk (postProcessing/loads_<name>: thrust along
              +axis N, aerodynamic torque about +axis N m, shaft power -Q omega W), and the mean swirl velocity
              (anticlockwise about +axis positive) in <name>_dn (postProcessing/swirl_<name>).
  relax_U     momentum under-relaxation (default 0.7). rotorDisk's force follows the local velocity explicitly and
              its one loaded cell layer locks into a period-2 oscillation at 0.7 (thrust alternating 0.04 / 0.11 N on
              the GWS 2.5x1 test); 0.3 removes it (rotor_model/RESULTS.md)
"""
import json
import math
import os
import shutil
import sys

RHO = 1.2
NU = 1.5e-5
HERE = os.path.dirname(os.path.abspath(__file__))
LOADFILE = os.path.normpath(os.path.join(HERE, "..", "..", "duct_cfd", "loading_gf2015.json"))
CODE = r"""
        const vectorField& C = mesh_.C();
        const scalarField& V = mesh_.V();
        const vectorField& U = eqn.psi().primitiveField();
        vectorField& Su = eqn.source();
        const label it = mesh_.time().timeIndex();
        const scalar sc = (@RAMP@ > 0) ? min(scalar(1), scalar(it)/scalar(@RAMP@)) : scalar(1);
        const vector c0(@C0@);
        const vector ax(@AX@);
        const scalar spin = @SPIN@;
        const scalar rho = @RHO@;
        const label nb = 12;
        const scalar rb[13] = {@RB@};
        const scalar Tb[12] = {@TB@};
        const scalar Fb[12] = {@FB@};
        static List<scalar> Vb(nb, -1.0);
        static label lastPrint = -1;
        if (Vb[0] < 0)
        {
            Vb = 0.0;
            for (const label celli : cells_)
            {
                vector d = C[celli] - c0;
                d -= ax*(ax & d);
                const scalar r = mag(d);
                for (label k = 0; k < nb; ++k)
                {
                    if (r >= rb[k] && r < rb[k + 1]) { Vb[k] += V[celli]; break; }
                }
            }
            for (label k = 0; k < nb; ++k) { reduce(Vb[k], sumOp<scalar>()); }
            Info<< "ROTORZONE @NAME@ band volumes (mm3)";
            for (label k = 0; k < nb; ++k) { Info<< " " << Vb[k]*1e9; }
            Info<< endl;
        }
        scalar T = 0, Q = 0, Pax = 0, Psw = 0;
        List<scalar> ub(nb, 0.0);
        for (const label celli : cells_)
        {
            vector d = C[celli] - c0;
            d -= ax*(ax & d);
            const scalar r = mag(d);
            label b = -1;
            for (label k = 0; k < nb; ++k)
            {
                if (r >= rb[k] && r < rb[k + 1]) { b = k; break; }
            }
            if (b < 0 || Vb[b] <= 0) { continue; }
            const vector et = (ax ^ d)/max(r, SMALL);
            const vector fa = -sc*Tb[b]*ax/(rho*Vb[b]);
            const vector fs = sc*spin*Fb[b]*et/(rho*Vb[b]);
            Su[celli] -= (fa + fs)*V[celli];
            T += sc*Tb[b]*V[celli]/Vb[b];
            Q += sc*spin*Fb[b]*r*V[celli]/Vb[b];
            Pax += rho*(fa & U[celli])*V[celli];
            Psw += rho*(fs & U[celli])*V[celli];
            ub[b] += -(ax & U[celli])*V[celli]/Vb[b];
        }
        if (it % 10 == 0 && it != lastPrint)
        {
            lastPrint = it;
            reduce(T, sumOp<scalar>());
            reduce(Q, sumOp<scalar>());
            reduce(Pax, sumOp<scalar>());
            reduce(Psw, sumOp<scalar>());
            for (label k = 0; k < nb; ++k) { reduce(ub[k], sumOp<scalar>()); }
            Info<< "ROTOR @NAME@ it " << it << " T " << T << " Q " << Q << " Pax " << Pax << " Psw " << Psw << " ub";
            for (label k = 0; k < nb; ++k) { Info<< " " << ub[k]; }
            Info<< endl;
        }
"""
# Passive heat transfer for the film coefficients (the thermal study): theta = (T - T_room) / dT, 1 on the aircraft's
# walls, 0 in the incoming air; D = nu / Pr + nut / Prt with the wall-function nut at the walls. Solved on the frozen
# flow of the last iterations; at the last write, per wall patch: area, heat flow at dT and h = q / dT, and the
# face-by-face h as the field hFilm on the walls.
CP_AIR, PR_AIR, PRT = 1005.0, 0.71, 0.85
FILM_FO = r"""    theta { type scalarTransport; libs (solverFunctionObjects); field theta; phi phi; bounded01 true;
            alphaD %.6g; alphaDt %.6g; nCorr 1; resetOnStartUp false; timeStart @START@; writeControl writeTime; }
    film
    {
        type            coded;
        libs            (utilityFunctionObjects);
        name            filmCoefficients;
        timeStart       @START@;
        writeControl    timeStep;
        writeInterval   25;
        codeInclude
        #{
            #include "wallFvPatch.H"
            #include "OFstream.H"
        #};
        codeWrite
        #{
            const fvMesh& m = mesh();
            if (!m.foundObject<volScalarField>("theta")) { return true; }
            const volScalarField& th = m.lookupObject<volScalarField>("theta");
            const volScalarField& nut = m.lookupObject<volScalarField>("nut");
            const scalar nu = @NU@, rho = @RHO@, cp = @CP@, Pr = @PR@, Prt = @PRT@, dT = @DT@;
            DynamicList<word> names;
            DynamicList<scalar> areas, flows;
            volScalarField hFilm
            (
                IOobject("hFilm", m.time().timeName(), m, IOobject::NO_READ, IOobject::NO_WRITE),
                m,
                dimensionedScalar(dimless, Zero)
            );
            forAll(m.boundary(), pi)
            {
                const fvPatch& p = m.boundary()[pi];
                if (!isA<wallFvPatch>(p) || !p.patch().inGroup("body")) { continue; }
                const scalarField sg(th.boundaryField()[pi].snGrad());
                const scalarField& nw = nut.boundaryField()[pi];
                const scalarField& A = p.magSf();
                hFilm.boundaryFieldRef()[pi] == rho*cp*(nu/Pr + nw/Prt)*sg;     // W/(m2 K), face by face
                scalar At = sum(A);
                scalar Q = sum(rho*cp*(nu/Pr + nw/Prt)*sg*dT*A);
                reduce(At, sumOp<scalar>());
                reduce(Q, sumOp<scalar>());
                names.append(p.name());
                areas.append(At);
                flows.append(Q);
            }
            if (m.time().writeTime()) { hFilm.write(); }
            if (Pstream::master())
            {
                const fileName dir(m.time().globalPath()/"postProcessing"/"film");
                mkDir(dir);
                for (const word& fn : {word("film.dat"), word("film_" + m.time().timeName() + ".dat")})
                {
                    OFstream os(dir/fn);
                    os  << "# patch  area_m2  heat_W_at_dT  h_W_per_m2K   dT " << dT << " K, iteration "
                        << m.time().timeName() << nl;
                    forAll(names, i)
                    {
                        os  << names[i] << " " << areas[i] << " " << flows[i] << " "
                            << (areas[i] > 0 ? flows[i]/(areas[i]*dT) : 0) << nl;
                    }
                }
            }
        #};
    }""" % (1.0 / 0.71, 1.0 / 0.85)
HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}\n"
FACES = ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def vec(v):
    return "(%.9g %.9g %.9g)" % tuple(v)


def _perp(ax):
    """A unit vector perpendicular to the axis (rotorDisk refDirection, the psi = 0 direction)."""
    t = [1.0, 0.0, 0.0] if abs(ax[0]) < 0.9 else [0.0, 1.0, 0.0]
    d = sum(a * b for a, b in zip(t, ax))
    p = [t[i] - d * ax[i] for i in range(3)]
    n = math.sqrt(sum(a * a for a in p))
    return [a / n for a in p]


def _read_polar(fn):
    rows = []
    for line in open(fn):
        if line.strip() and not line.lstrip().startswith("#"):
            p = line.split()
            rows.append((float(p[0]), float(p[1]), float(p[2])))
    return sorted(rows)


def rotordisk_tables(blade, rd, root, clockwise):
    """Blade stations and one lookup table per station for rotorDisk: [(name, r, twist, chord)], {name: rows}.
    rows are (alpha_deg, Cd column, Cl column) as rotorDisk reads them (see the module docstring for frame, tip_B
    and cw)."""
    frame, B, R = rd.get("frame", "inflow"), rd.get("tip_B", 1.0), blade["R"]
    st = [(x["r"], x["twist"], x["chord"], os.path.join(root, x["polar"])) for x in blade["stations"]]
    if B < 1.0 and frame == "inflow":                # sharp lift cut at B R: one station each side of it
        rc = B * R
        k = max(i for i, x in enumerate(st) if x[0] < rc)
        if k + 1 < len(st):
            f = (rc - st[k][0]) / (st[k + 1][0] - st[k][0])
            tw = st[k][1] + f * (st[k + 1][1] - st[k][1])
            ch = st[k][2] + f * (st[k + 1][2] - st[k][2])
            st = st[:k + 1] + [(rc - 1e-7, tw, ch, st[k][3]), (rc + 1e-7, tw, ch, st[k + 1][3])] + st[k + 1:]
    stations, tables = [], {}
    for i, (r, tw, ch, pf) in enumerate(st):
        nm = "s%02d" % i
        lift = 0.0 if (frame == "inflow" and r > B * R) else 1.0
        rows = []
        for a, cl, cd in _read_polar(pf):
            cl *= lift
            if frame == "inflow":
                phi = math.radians(tw - a)
                rows.append((a, cl * math.sin(phi) + cd * math.cos(phi), cl * math.cos(phi) - cd * math.sin(phi)))
            else:
                rows.append((a, cd, cl))
        if clockwise and rd.get("cw", "mirror") == "mirror":
            rows = sorted((-a, -cdc, clc) for a, cdc, clc in rows)
        stations.append((nm, r, tw, ch))
        tables[nm] = rows
    return stations, tables


def rotordisk_option(name, zone, c, ax, rpm, nb, tip, rhoref, stations, incl):
    data = "\n".join("            (%s (%.9g %.9g %.9g))" % (nm, r, tw, ch) for nm, r, tw, ch in stations)
    return """%s
{
    type            rotorDisk;
    selectionMode   cellZone;
    cellZone        %s;
    fields          (U);
    nBlades         %d;
    tipEffect       %.9g;
    inletFlowType   local;
    geometryMode    specified;
    origin          %s;
    axis            %s;
    refDirection    %s;
    rpm             %.9g;
    trimModel       fixedTrim;
    fixedTrimCoeffs { theta0 0; theta1c 0; theta1s 0; }
    flapCoeffs { beta0 0; beta1c 0; beta2s 0; }
    rhoRef          %.9g;
    blade
    {
        data
        (
%s
        );
    }
    profiles
    {
        #include "%s"
    }
}""" % (name, zone, nb, tip, vec(c), vec(ax), vec(_perp(ax)), rpm, rhoref, data, incl)


def rotordisk_fos(name, c, ax, rpm, rhoref):
    """exprField + volFieldValue per rotor: thrust, torque and power from the written <name>:rotorForce field."""
    om = rpm * 2 * math.pi / 60
    F = "'%s:rotorForce'" % name
    d = "('rotorPos' - vector(%.9g, %.9g, %.9g))" % tuple(c)     # rotorPos: pos() through the registry, so dimensionless
    a = "vector(%.9g, %.9g, %.9g)" % tuple(ax)
    ex = {"rotorT_%s" % name: "%.9g*(%s & %s)" % (rhoref, F, a),
          "rotorQ_%s" % name: "%.9g*((%s ^ %s) & %s)" % (rhoref, d, F, a),
          "rotorP_%s" % name: "%.9g*((%s ^ %s) & %s)" % (-om * rhoref, d, F, a),
          "uswirl_%s" % name: "((%s ^ %s) & U)/max(mag(%s ^ %s), 1e-12)" % (a, d, a, d)}
    ctl = "executeControl writeTime; writeControl writeTime;"     # the force field exists on disk at write times
    # rotorDisk writes <name>:rotorForce without registering it, and exprField reads files only in post-processing:
    # readFields loads the file just written, removeRegisteredObject drops it again so the next write is re-read
    out = ['    read_%s { type readFields; libs (fieldFunctionObjects); fields ("%s:rotorForce"); readOnStart false; '
           '%s log false; }' % (name, name, ctl)]
    for fld, e in ex.items():
        out.append('    %s { type exprField; libs (fieldFunctionObjects); field %s; expression "%s"; '
                   '%s log false; }' % (fld, fld, e, ctl))
    out.append("    loads_%s { type volFieldValue; libs (fieldFunctionObjects); fields (rotorT_%s rotorQ_%s rotorP_%s); "
               "operation volIntegrate; regionType cellZone; name %s_disk; writeFields false; %s log true; }"
               % (name, name, name, name, name, ctl))
    out.append("    swirl_%s { type volFieldValue; libs (fieldFunctionObjects); fields (uswirl_%s); operation volAverage; "
               "regionType cellZone; name %s_dn; writeFields false; %s log true; }" % (name, name, name, ctl))
    out.append('    drop_%s { type removeRegisteredObject; libs (utilityFunctionObjects); objects ("%s:rotorForce"); '
               '%s }' % (name, name, ctl))
    return out


def bands_for(thrust, loadfile, hub, R):
    L = json.load(open(loadfile))
    sc = thrust / L["T"]
    b = [[x["r0"], x["r1"], x["T"] * sc, x["Ft"] * sc] for x in L["bands"]]
    b[0][0] = hub
    b[-1][1] = R
    return b


def block_mesh(s):
    lo, hi, h = s["domain"]["min"], s["domain"]["max"], s["base"]
    n = [max(2, int(round((hi[i] - lo[i]) / h))) for i in range(3)]
    walls = s.get("walls", {})
    v = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]),
         (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
    faces = {"xmin": "(0 4 7 3)", "xmax": "(1 2 6 5)", "ymin": "(0 1 5 4)", "ymax": "(3 7 6 2)",
             "zmin": "(0 3 2 1)", "zmax": "(4 5 6 7)"}
    bnd = "\n".join("    %s { type %s; faces (%s); }" % (walls.get(f, f), "wall" if f in walls else "patch", faces[f])
                    for f in FACES)
    return HDR.format(cls="dictionary", obj="blockMeshDict") + """
convertToMeters 1;
vertices ( %s );
blocks ( hex (0 1 2 3 4 5 6 7) (%d %d %d) simpleGrading (1 1 1) );
edges ();
boundary
(
%s
);
""" % (" ".join(vec(p) for p in v), n[0], n[1], n[2], bnd), n


def snappy(s, parts):
    geo, surf, reg, feats = [], [], [], []
    parts = [dict(p, level=s.get("surface_level", {}).get(p["name"], p["level"])) for p in parts]
    cap = s.get("level_cap")                       # smoke tests: every level capped (walls under-resolved)
    if cap:
        parts = [dict(p, level=[min(l, cap) for l in p["level"]],
                      regions={k: dict(v, level=[min(l, cap) for l in v.get("level", p["level"])])
                               for k, v in p.get("regions", {}).items()}) for p in parts]
        s = dict(s, regions=[dict(r, level=min(r["level"], cap)) if "level" in r else
                             dict(r, levels=[[d, min(l, cap)] for d, l in r["levels"]]) for r in s.get("regions", [])])
    for p in parts:
        geo.append("    %s { type triSurfaceMesh; file \"%s\"; }" % (p["name"], p["file"]))
        if p.get("regions"):
            regs = "\n".join("            %s { level (%d %d); patchInfo { type wall; inGroups (body %s); } }"
                             % (k, v.get("level", p["level"])[0], v.get("level", p["level"])[1], " ".join(v["groups"]))
                             for k, v in p["regions"].items())
            surf.append("        %s { level (%d %d); patchInfo { type wall; inGroups (body %s); }\n"
                        "          regions\n          {\n%s\n          }\n        }"
                        % (p["name"], p["level"][0], p["level"][1], p.get("group", p["name"]), regs))
        else:
            surf.append("        %s { level (%d %d); patchInfo { type wall; inGroups (body %s); } }"
                        % (p["name"], p["level"][0], p["level"][1], p.get("group", p["name"])))
        feats.append("        { file \"%s.eMesh\"; level %d; }" % (os.path.splitext(p["file"])[0], p["level"][1]))
    for i, r in enumerate(s.get("regions", [])):
        nm = "reg%d" % i
        if r["type"] == "box":
            geo.append("    %s { type searchableBox; min %s; max %s; }" % (nm, vec(r["min"]), vec(r["max"])))
            reg.append("        %s { mode inside; levels ((1e15 %d)); }" % (nm, r["level"]))
        elif r["type"] == "cylinder":
            geo.append("    %s { type searchableCylinder; point1 %s; point2 %s; radius %.9g; }"
                       % (nm, vec(r["p1"]), vec(r["p2"]), r["radius"]))
            reg.append("        %s { mode inside; levels ((1e15 %d)); }" % (nm, r["level"]))
        elif r["type"] == "distance":
            reg.append("        %s { mode distance; levels (%s); }"
                       % (r["surface"], " ".join("(%.9g %d)" % (d, l) for d, l in r["levels"])))
    q = s.get("quality", {})
    return HDR.format(cls="dictionary", obj="snappyHexMeshDict") + """
castellatedMesh true;
snap true;
addLayers false;
geometry
{
%s
}
castellatedMeshControls
{
    maxLocalCells 4000000;
    maxGlobalCells %d;
    minRefinementCells 10;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels %d;
    features
    (
%s
    );
    refinementSurfaces
    {
%s
    }
    resolveFeatureAngle 30;
    refinementRegions
    {
%s
    }
    locationInMesh %s;
    allowFreeStandingZoneFaces true;
}
snapControls
{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 50;
    nRelaxIter 5;
    nFeatureSnapIter 10;
    implicitFeatureSnap false;
    explicitFeatureSnap true;
    multiRegionFeatureSnap false;
}
addLayersControls { relativeSizes true; layers {} expansionRatio 1.2; finalLayerThickness 0.5; minThickness 0.1;
    nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
    maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0;
    nLayerIter 50; }
meshQualityControls
{
    maxNonOrtho 65;
    maxBoundarySkewness %g;
    maxInternalSkewness %g;
    maxConcave 80;
    minVol 1e-16;
    minTetQuality 1e-15;
    minArea -1;
    minTwist 0.02;
    minDeterminant 0.001;
    minFaceWeight 0.05;
    minVolRatio 0.01;
    minTriangleTwist -1;
    nSmoothScale 4;
    errorReduction 0.75;
    relaxed { maxNonOrtho 75; }
}
mergeTolerance 1e-6;
""" % ("\n".join(geo), q.get("maxGlobalCells", 3000000), q.get("nCellsBetweenLevels", 3), "\n".join(feats),
       "\n".join(surf), "\n".join(reg), vec(s["location"]),
       q.get("maxBoundarySkewness", 20), q.get("maxInternalSkewness", 4))


def main(specfile):
    s = json.load(open(specfile))
    case = s["case"]
    if os.path.exists(case):
        shutil.rmtree(case)
    os.makedirs(case)
    gdir = s["geom"]
    parts = json.load(open(os.path.join(gdir, "parts.json")))
    os.makedirs(f"{case}/constant/triSurface", exist_ok=True)
    for p in parts:
        shutil.copy(os.path.join(gdir, p["file"]), f"{case}/constant/triSurface/{p['file']}")
    bm, ncell = block_mesh(s)
    write(f"{case}/system/blockMeshDict", bm)
    write(f"{case}/system/snappyHexMeshDict", snappy(s, parts))
    write(f"{case}/system/surfaceFeatureExtractDict", HDR.format(cls="dictionary", obj="surfaceFeatureExtractDict") +
          "\n".join("%s { extractionMethod extractFromSurface; includedAngle %g; subsetFeatures { nonManifoldEdges no; "
                    "openEdges no; } writeObj no; }" % (p["file"], s.get("features", 150)) for p in parts) + "\n")
    # actuator disks: one zone per rotor (the disk slab, hub to tip), forces from a compiled source that bins each cell
    # into the 12 BEMT bands by radius and spreads each band's thrust and swirl force over the band's own cells, so
    # the applied totals are exact on any mesh; it also logs, every 10 iterations, the applied thrust and torque, the
    # axial and swirl power sum(F . U) and the mean downward velocity in each band ("ROTOR <name> it ..." lines).
    t = s["disk"]["thickness"]
    acts, fvo, fos, rot_out = [], [], [], []
    rmodel = s.get("rotor_model", "coded")
    if rmodel not in ("coded", "rotorDisk"):
        sys.exit("unknown rotor_model %s" % rmodel)
    rd = s.get("rotordisk", {})
    for rr in s["rotors"]:
        c, ax, spin = rr["centre"], rr.get("axis", [0, 0, 1]), rr.get("spin", 1)
        nrm = math.sqrt(sum(a * a for a in ax)); ax = [a / nrm for a in ax]
        p1 = [c[i] - ax[i] * t / 2 for i in range(3)]
        p2 = [c[i] + ax[i] * t / 2 for i in range(3)]
        z = "%s_disk" % rr["name"]
        acts.append("    { name %sc; type cellSet; action new; source cylinderToCell; p1 %s; p2 %s; radius %.9g; "
                    "innerRadius %.9g; }\n    { name %s; type cellZoneSet; action new; source setToCellZone; set %sc; }"
                    % (z, vec(p1), vec(p2), s["disk"]["R"], s["disk"]["hub"], z, z))
        if rmodel == "rotorDisk":
            # stock rotorDisk on the same zone: forces from the blade stations and the local velocity
            bfile = rr.get("blade", rd["blade"])
            if not os.path.isabs(bfile):
                bfile = os.path.join(os.path.dirname(os.path.abspath(specfile)), bfile)
            blade = json.load(open(bfile))
            rpm = abs(rr.get("rpm", rd.get("rpm", blade.get("rpm")))) * (1 if spin > 0 else -1)
            rhoref = rd.get("rhoRef", RHO)
            # polar paths in the blade file are relative to the folder above blades/
            stations, tables = rotordisk_tables(blade, rd, os.path.dirname(os.path.dirname(os.path.abspath(bfile))),
                                                spin < 0)
            tip = rd.get("tip_B", 1.0) if rd.get("frame", "inflow") == "blade" else 1.0
            incl = "rotorDisk/%s.profiles" % rr["name"]          # #include is relative to constant/fvOptions
            write(f"{case}/constant/{incl}", "".join(
                "%s\n{\n    type lookup;\n    data\n    (\n%s\n    );\n}\n"
                % (nm, "\n".join("        (%.6g %.6g %.6g)" % row for row in tables[nm])) for nm in tables))
            fvo.append(rotordisk_option(rr["name"], z, c, ax, rpm, blade["B"], tip, rhoref, stations, incl))
            if not fos:
                fos.append('    rotorPos { type exprField; libs (fieldFunctionObjects); field rotorPos; expression "pos()"; '
                           'executeControl writeTime; writeControl writeTime; log false; }')
            fos += rotordisk_fos(rr["name"], c, ax, rpm, rhoref)
            rot_out.append(dict(rr, axis=ax, rpm=rpm, blade=bfile, stations=stations))
        else:
            bands = bands_for(rr["thrust"], s.get("loading", LOADFILE), s["disk"]["hub"], s["disk"]["R"])
            rot_out.append(dict(rr, axis=ax, bands=bands))
            edges = [b[0] for b in bands] + [bands[-1][1]]
            code = CODE.replace("@C0@", "%.9g, %.9g, %.9g" % tuple(c)).replace("@AX@", "%.9g, %.9g, %.9g" % tuple(ax))
            code = code.replace("@SPIN@", "%g" % spin).replace("@NAME@", rr["name"]).replace("@RHO@", "%g" % RHO)
            # thrust ramp (iterations) on a start from rest; a case started from a mapped field gets the full thrust
            code = code.replace("@RAMP@", "%d" % s.get("ramp", 0 if s.get("init_from") else 100))
            code = code.replace("@RB@", ", ".join("%.9g" % e for e in edges))
            code = code.replace("@TB@", ", ".join("%.9g" % b[2] for b in bands))
            code = code.replace("@FB@", ", ".join("%.9g" % b[3] for b in bands))
            fvo.append("""%s
{
    type            vectorCodedSource;
    selectionMode   cellZone;
    cellZone        %s;
    fields          (U);
    name            disk_%s;
    codeInclude
    #{
    #};
    codeCorrect
    #{
    #};
    codeConstrain
    #{
    #};
    codeAddSup
    #{
%s
    #};
}""" % (z, z, rr["name"], code))
        # slabs one disk thickness above and below the force layer (velocity entering and leaving the disk)
        for tag, sgn in (("up", 1), ("dn", -1)):
            q1 = [c[i] + sgn * ax[i] * t / 2 for i in range(3)]
            q2 = [c[i] + sgn * ax[i] * t for i in range(3)]          # one half-thickness: one 0.84 mm cell layer
            z = "%s_%s" % (rr["name"], tag)
            acts.append("    { name %sc; type cellSet; action new; source cylinderToCell; p1 %s; p2 %s; radius %.9g; "
                        "innerRadius %.9g; }\n    { name %s; type cellZoneSet; action new; source setToCellZone; set %sc; }"
                        % (z, vec(q1), vec(q2), s["disk"]["R"], s["disk"]["hub"], z, z))
            fos.append("    %s { type volFieldValue; libs (fieldFunctionObjects); fields (U); operation volAverage; "
                       "regionType cellZone; name %s; writeFields false; writeControl timeStep; writeInterval 10; log false; }"
                       % ("U_" + z, z))
    write(f"{case}/system/topoSetDict", HDR.format(cls="dictionary", obj="topoSetDict") + "actions\n(\n" +
          "\n".join(acts) + "\n);\n")
    write(f"{case}/constant/fvOptions", HDR.format(cls="dictionary", obj="fvOptions") + "\n".join(fvo) + "\n")
    write(f"{case}/constant/transportProperties", HDR.format(cls="dictionary", obj="transportProperties") +
          "transportModel Newtonian;\nnu %g;\n" % NU)
    tp = "simulationType RAS;\nRAS { model kOmegaSST; turbulence on; printCoeffs off; }\n"
    write(f"{case}/constant/momentumTransport", HDR.format(cls="dictionary", obj="momentumTransport") + tp)
    write(f"{case}/constant/turbulenceProperties", HDR.format(cls="dictionary", obj="turbulenceProperties") +
          tp.replace("model kOmegaSST", "RASModel kOmegaSST"))
    # boundary conditions
    walls = s.get("walls", {})
    flow = s.get("flow", {"type": "hover"})
    k0, w0 = s.get("k0", 1e-4), s.get("w0", 10.0)
    Uinf = flow.get("U", [0, 0, 0])
    open_faces = [f for f in FACES if f not in walls]
    out_face = s.get("outlet", "zmin")

    def bc(field):
        d = {}
        if field == "theta":                     # passive temperature rise over 30 K: room 0, the aircraft's walls 1
            for f in open_faces:
                d[f] = "type inletOutlet; inletValue uniform 0; value uniform 0;"
            for f in FACES:
                if f in walls:
                    d[walls[f]] = "type zeroGradient;"      # floor and room wall: adiabatic
            d["body"] = "type fixedValue; value uniform 1;"
            for g in s.get("slip_groups") or []:
                d[g] = "type zeroGradient;"
            return d
        for f in open_faces:
            if flow["type"] == "freestream":
                d[f] = {"U": "type freestreamVelocity; freestreamValue uniform %s; value uniform %s;" % (vec(Uinf), vec(Uinf)),
                        "p": "type freestreamPressure; freestreamValue uniform 0; value uniform 0;",
                        "k": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (k0, k0),
                        "omega": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (w0, w0),
                        "nut": "type calculated; value uniform 0;"}[field]
            elif f == out_face:
                d[f] = {"U": "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);",
                        "p": "type fixedValue; value uniform 0;",
                        "k": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (k0, k0),
                        "omega": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (w0, w0),
                        "nut": "type calculated; value uniform 0;"}[field]
            else:
                d[f] = {"U": "type pressureInletOutletVelocity; value uniform (0 0 0);",
                        "p": "type totalPressure; p0 uniform 0; value uniform 0;",
                        "k": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (k0, k0),
                        "omega": "type inletOutlet; inletValue uniform %g; value uniform %g;" % (w0, w0),
                        "nut": "type calculated; value uniform 0;"}[field]
        wallbc = {"U": "type noSlip;", "p": "type zeroGradient;", "k": "type kqRWallFunction; value uniform %g;" % k0,
                  "omega": "type omegaWallFunction; value uniform %g;" % w0,
                  "nut": "type nutUSpaldingWallFunction; value uniform 0;"}[field]
        for f in FACES:
            if f in walls:
                d[walls[f]] = wallbc
        d["body"] = wallbc
        if s.get("slip_groups"):
            for g in s["slip_groups"]:
                d[g] = {"U": "type slip;", "p": "type zeroGradient;", "k": "type slip;", "omega": "type slip;",
                        "nut": "type calculated; value uniform 0;"}[field]
        return d
    dims = {"U": ("volVectorField", "[0 1 -1 0 0 0 0]", vec(Uinf)), "p": ("volScalarField", "[0 2 -2 0 0 0 0]", "0"),
            "k": ("volScalarField", "[0 2 -2 0 0 0 0]", "%g" % k0),
            "omega": ("volScalarField", "[0 0 -1 0 0 0 0]", "%g" % w0), "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "0")}
    if s.get("film"):
        dims["theta"] = ("volScalarField", "[0 0 0 0 0 0 0]", "0")
    for fld, (cls, dim, iv) in dims.items():
        body = HDR.format(cls=cls, obj=fld) + "dimensions %s;\ninternalField uniform %s;\nboundaryField\n{\n" % (dim, iv)
        for k_, v_ in bc(fld).items():
            body += "    %s { %s }\n" % (k_, v_)
        body += "}\n"
        write(f"{case}/0.orig/{fld}", body)
    # forces: every body part, each group, the whole body; moments about the centre of gravity
    groups = set()
    for p in parts:
        groups.add(p.get("group", p["name"]))
        for v in p.get("regions", {}).values():
            groups.update(v["groups"])
    groups = sorted(groups)
    ff = []
    for g in (groups + ["body"]) if parts else []:            # an open-rotor case (no parts) has no body patches
        ff.append("    F_%s { type forces; libs (forces); patches (%s); rho rhoInf; rhoInf %g; CofR %s; "
                  "writeControl timeStep; writeInterval 10; log false; }" % (g, g, RHO, vec(s["cofr"])))
    for f in FACES:
        if f in walls:
            ff.append("    F_%s { type forces; libs (forces); patches (%s); rho rhoInf; rhoInf %g; CofR %s; "
                      "writeControl timeStep; writeInterval 10; log false; }" % (walls[f], walls[f], RHO, vec(s["cofr"])))
    it = s.get("iters", 2000)
    if s.get("film"):
        fl = s["film"]
        ff.append(FILM_FO.replace("@START@", "%d" % max(0, it - fl.get("window", 400)))
                  .replace("@NU@", "%g" % NU).replace("@RHO@", "%g" % RHO).replace("@CP@", "%g" % CP_AIR)
                  .replace("@PR@", "%g" % PR_AIR).replace("@PRT@", "%g" % PRT).replace("@DT@", "%g" % fl.get("dT", 30.0)))
    write(f"{case}/system/controlDict", HDR.format(cls="dictionary", obj="controlDict") + """
application simpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime %d; deltaT 1;
writeControl timeStep; writeInterval %d; purgeWrite 1; writeFormat %s; writePrecision 9; writeCompression off;
runTimeModifiable true;
functions
{
    residuals { type solverInfo; libs (utilityFunctionObjects); fields (U p k omega); writeResidualFields no; }
    minmax { type fieldMinMax; libs (fieldFunctionObjects); fields (U p); mode magnitude; location yes; writeControl timeStep; writeInterval 1; log false; }
%s
%s
}
""" % (it, min(it, s.get("write_every", 100)), s.get("write", "binary"), "\n".join(ff), "\n".join(fos)))
    write(f"{case}/system/fvSchemes", HDR.format(cls="dictionary", obj="fvSchemes") + """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1;
              grad(omega) cellLimited Gauss linear 1; grad(theta) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U);
             div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind;
             div(phi,theta) bounded Gauss linearUpwind grad(theta);
             div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""")
    write(f"{case}/system/fvSolution", HDR.format(cls="dictionary", obj="fvSolution") + """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
    theta { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.01; }
}
SIMPLE { nNonOrthogonalCorrectors 1; consistent yes; }            // full iteration count (the heat window ends it)
relaxationFactors { equations { U @RELAXU@; theta 0.9; ".*" 0.6; } fields { p 0.5; } }
""".replace("@RELAXU@", "%g" % s.get("relax_U", 0.7)))
    write(f"{case}/system/decomposeParDict", HDR.format(cls="dictionary", obj="decomposeParDict") +
          "numberOfSubdomains %d;\nmethod scotch;\n" % s.get("ranks", 4))
    write(f"{case}/system/meshQualityDict", HDR.format(cls="dictionary", obj="meshQualityDict") +
          "#includeEtc \"caseDicts/meshQualityDict\"\n")
    if flow["type"] == "freestream" and s.get("init_from"):
        # mapFields carries the source case's boundary values onto the open faces. freestreamVelocity divides by the
        # face speed (0.5 - 0.5 (U . n)/|U|), so a face left at exactly 0 m/s (a hover outlet face in backflow) stops
        # the solver with a floating point exception. tools/run3d_v3.sh runs changeDictionary after mapFields to set
        # every open face back to the freestream.
        write(f"{case}/system/changeDictionaryDict", HDR.format(cls="dictionary", obj="changeDictionaryDict") +
              "U\n{\n    boundaryField\n    {\n        \"(%s)\"\n        {\n            value uniform %s;\n        }\n    }\n}\n"
              % ("|".join(open_faces), vec(Uinf)))
    if s.get("mesh_from"):                         # same mesh as a meshed case: its polyMesh (with the zones)
        src = os.path.join(s["mesh_from"], "constant", "polyMesh")
        shutil.copytree(src, f"{case}/constant/polyMesh")
        shutil.copy(os.path.join(s["mesh_from"], "log.checkMesh"), f"{case}/log.checkMesh")
    json.dump(dict(s, rotors_out=rot_out, groups=groups, background_cells=ncell, rho=RHO, nu=NU),
              open(f"{case}/case.json", "w"), indent=1)
    print("wrote", case, "background", ncell)


if __name__ == "__main__":
    main(sys.argv[1])
