#!/usr/bin/env python3
"""PURSUIT-1 canopy CHT: writes a chtMultiRegionSimpleFoam case on the split mesh of <meshcase>.

    python3 tools/make_case.py <meshcase> <runcase> --room 25 [--iters 3000] [--write 500] [--rad 0] [--np 2]
                                [--init <case> <time>]   (warm start of every region from a run on the same mesh)

Radiation (fvDOM, --rad 1) is written but not part of the base case: it has not been run past start-up (README).

Regions and roles come from <meshcase>/regions.json (tools/regions.py); loads, materials, contacts and limits from
tools/inputs.py; the hover CFD's flow at the open faces and the initial fluid field from <meshcase>/parent_map.npz
(tools/map_parent.py).

Coupling to the hover CFD (one way): the parent velocity, scaled by (0.298 / 0.32)^0.5 to this mass, is fixed face by
face on every open face of the local box and of the four rotor columns, except the top of the box (zmax), which is
open to the room (prghTotalPressure, 1e5 Pa; velocity inlet-outlet) and takes up any imbalance of the mapped fluxes.
(The first smoke leg had the outlet on the box floor; the jets' kinetic energy then drifted into heat there.)
Air enters at room temperature. k and omega of the parent enter on inflow faces. The cut duct wall faces of the PLA
shell (inside the columns) lose heat to the jet with the CFD film coefficient of the ducts, through the 0.38 mm of wall
that lies inside the column. Buoyancy is on (g = -9.81 z), so the vents also carry the chimney flow.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foamio  # noqa: E402
import inputs as I  # noqa: E402

HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; location \"{loc}\"; object {obj}; }}\n"
OPEN = ["xmin", "xmax", "ymin", "ymax", "zmin", "zmax", "col1", "col2", "col3", "col4"]
PARENT, PARENT_TIME = "parent_trim", "673"           # view of quatrefoil_r3_gm_hover_trim (rotorDisk, medium mesh)
OUTLET = "zmax"     # the box top: slow, nearly uniform inflow; zmin (the jets' spread) keeps the parent's velocity
ANISO = {k for k, m in I.MATERIALS.items() if isinstance(m["kappa"], tuple)}


def w(path, text, cls="dictionary", obj=None, loc="system"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(HDR.format(cls=cls, loc=loc, obj=obj or os.path.basename(path)) + text)


# Energy that leaves the air through the open faces, per iteration, from the stored face values (so it also runs after
# the solver: postProcess -dict system/openEnergyDict -region fluid -time <t> -fields '(T U alphat)'):
#   Q_enth = sum phi cp (T_f - T_room); Q_kin = sum phi |U_f|^2 / 2 (the jets' kinetic energy that crosses the box
#   faces, which the energy equation trades with h); Q_diff = cp (mu/Pr + alphat) (T_cell - T_f) deltaCoeffs |Sf|.
OPEN_ENERGY = r"""    open_energy
    {
        type coded; libs (utilityFunctionObjects); name openEnergy; region fluid;
        writeControl timeStep; writeInterval 10;
        codeWrite
        #{
            const fvMesh& m = mesh();
            const volScalarField& T = m.lookupObject<volScalarField>("T");
            const volVectorField& U = m.lookupObject<volVectorField>("U");
            const volScalarField& at = m.lookupObject<volScalarField>("alphat");
            const surfaceScalarField& phi = m.lookupObject<surfaceScalarField>("phi");
            const scalar cp = @CP@, alam = @ALAM@, Troom = @TROOM@;
            const wordList open({"xmin","xmax","ymin","ymax","zmin","zmax","col1","col2","col3","col4"});
            scalar Qh = 0, Qk = 0, Qd = 0, M = 0;
            for (const word& pn : open)
            {
                const label pi = m.boundaryMesh().findPatchID(pn);
                if (pi < 0) { continue; }
                const scalarField Tp(T.boundaryField()[pi]);
                const scalarField Tc(T.boundaryField()[pi].patchInternalField());
                const scalarField& ph = phi.boundaryField()[pi];
                const scalarField& dc = m.deltaCoeffs().boundaryField()[pi];
                const scalarField& A = m.magSf().boundaryField()[pi];
                Qh += sum(ph*cp*(Tp - Troom));
                Qk += sum(ph*0.5*magSqr(U.boundaryField()[pi]));
                Qd += sum(cp*(alam + at.boundaryField()[pi])*(Tc - Tp)*dc*A);
                M += sum(ph);
            }
            reduce(Qh, sumOp<scalar>()); reduce(Qk, sumOp<scalar>()); reduce(Qd, sumOp<scalar>()); reduce(M, sumOp<scalar>());
            if (Pstream::master())
            {
                const fileName dir(m.time().globalPath()/"postProcessing"/"fluid"/"open_energy");
                mkDir(dir);
                OFstream os(dir/("energy_" + m.time().timeName() + ".dat"));
                os << "# Time Q_enth_W Q_kin_W Q_diff_W mass_kg_s" << nl
                   << m.time().timeName() << " " << Qh << " " << Qk << " " << Qd << " " << M << nl;
            }
        #};
    }"""


def open_energy(room_K):
    return (OPEN_ENERGY.replace("@CP@", "%g" % I.AIR["Cp"]).replace("@ALAM@", "%g" % (I.AIR["mu"] / I.AIR["Pr"]))
            .replace("@TROOM@", "%g" % room_K))


def solid_thermo(name):
    m = I.MATERIALS[name]
    if name in ANISO:
        tr, kap = "constAnIso", "kappa (%g %g %g);" % m["kappa"]
        cs = ("coordinateSystem { type cartesian; origin (0 0 0); rotation { type axes; e1 (1 0 0); e3 (0 0 1); } }\n")
    else:
        tr, kap, cs = "constIso", "kappa %g;" % m["kappa"], ""
    return ("thermoType { type heSolidThermo; mixture pureMixture; transport %s; thermo hConst; equationOfState rhoConst;"
            " specie specie; energy sensibleEnthalpy; }\n%smixture\n{\n    specie { molWeight 50; }\n"
            "    thermodynamics { Hf 0; Cp %g; }\n    transport { %s }\n    equationOfState { rho %g; }\n}\n"
            "// %s: %s (%s) %s\n" % (tr, cs, m["Cp"], kap, m["rho"], name, m["note"], m["tag"], m["src"]))


def kappa_method(region):
    return ("kappaMethod directionalSolidThermo;\nalphaAni aniAlpha;" if region in ANISO else "kappaMethod solidThermo;")


def other(patch, region):
    m = re.match(region + r"_to_(\w+)$", patch)
    return m.group(1) if m else None


def main(meshcase, run, room_c, iters=3000, write=500, rad=True, np_=2, init=None, warm=None, linklayer=False,
         scale_esc=None, frozen=False):
    regs = json.load(open(os.path.join(meshcase, "regions.json")))
    if os.path.isdir(run):
        shutil.rmtree(run)
    os.makedirs(run)
    Troom = room_c + 273.15
    solids = [r for r in regs if r != "fluid"]
    for r in regs:
        shutil.copytree(os.path.join(meshcase, "constant", r, "polyMesh"), os.path.join(run, "constant", r, "polyMesh"))
    shutil.copy(os.path.join(meshcase, "constant", "regionProperties"), os.path.join(run, "constant", "regionProperties"))
    # the cut duct-wall faces of the shell are walls (heat leaves there to the jet)
    if "shell" in regs:
        b = os.path.join(run, "constant", "shell", "polyMesh", "boundary")
        s = open(b).read()
        for c in ("col1", "col2", "col3", "col4"):
            s = re.sub(r"(\n\s*%s\s*\n\s*\{[^}]*?type\s+)patch;" % c, r"\1wall;", s)
        open(b, "w").write(s)
    geom = json.load(open(os.path.join(meshcase, "constant", "triSurface", "geom.json")))
    pm = np.load(os.path.join(meshcase, "parent_map.npz"))
    sc = I.U_SCALE

    # ------------------------------------------------------------------ system
    open_re = "(%s)" % "|".join(OPEN)
    fos = ["    residuals_fluid { type solverInfo; libs (utilityFunctionObjects); region fluid; fields (U p_rgh h k omega); }"]
    for r in regs:
        fos.append("    Tmax_%s { type fieldMinMax; libs (fieldFunctionObjects); region %s; fields (T); mode magnitude; "
                   "location yes; writeControl timeStep; writeInterval 10; log false; }" % (r, r))
    for r in solids:
        fos.append("    residuals_%s { type solverInfo; libs (utilityFunctionObjects); region %s; fields (h); }" % (r, r))
    fos.append("    open_mass { type surfaceFieldValue; libs (fieldFunctionObjects); region fluid; regionType patch; "
               "name open; names (\"%s\"); operation sum; fields (phi); writeFields false; writeControl timeStep; "
               "writeInterval 10; log false; }" % open_re)
    fos.append("    open_enthalpy { type surfaceFieldValue; libs (fieldFunctionObjects); region fluid; regionType patch; "
               "name open; names (\"%s\"); operation weightedSum; weightField phi; fields (h); writeFields false; "
               "writeControl timeStep; writeInterval 10; log false; }" % open_re)
    if rad:
        fos.append("    open_rad { type surfaceFieldValue; libs (fieldFunctionObjects); region fluid; regionType patch; "
                   "name open; names (\"%s\"); operation areaIntegrate; fields (qr); writeFields false; "
                   "writeControl timeStep; writeInterval 10; log false; }" % open_re)
    fos.append("    walls_fluid { type wallHeatFlux; libs (fieldFunctionObjects); region fluid; %s writeFields false; "
               "writeControl timeStep; writeInterval 10; log false; }" % ("qr qr;" if rad else "qr none;"))
    fos.append(open_energy(Troom))
    if "shell" in regs:
        fos.append("    duct_cut { type surfaceFieldValue; libs (fieldFunctionObjects); region shell; regionType patch; "
                   "name ductcut; names (\"col.*\"); operation areaIntegrate; fields (T); writeArea true; "
                   "writeFields false; writeControl timeStep; writeInterval 10; log false; }")
    for r in solids:
        fos.append("    Tavg_%s { type volFieldValue; libs (fieldFunctionObjects); region %s; fields (T); operation "
                   "volAverage; regionType all; writeFields false; writeControl timeStep; writeInterval 10; log false; }"
                   % (r, r))
    for r, d in I.LOADS.items():
        for k in d:
            fos.append("    Tzone_%s_%s { type volFieldValue; libs (fieldFunctionObjects); region %s; fields (T); "
                       "operation max; regionType cellZone; name src_%s; writeFields false; writeControl timeStep; "
                       "writeInterval 10; log false; }" % (r, k, r, k))
    w(f"{run}/system/controlDict", """application chtMultiRegionSimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime %d; deltaT 1;
writeControl timeStep; writeInterval %d; purgeWrite 2; writeFormat binary; writePrecision 9; writeCompression off;
timeFormat general; timePrecision 6; runTimeModifiable true;
functions
{
%s
}
""" % (iters, write, "\n".join(fos)))
    w(f"{run}/system/openEnergyDict", "functions\n{\n%s\n}\n" % open_energy(Troom), obj="openEnergyDict")
    w(f"{run}/system/fvSchemes", "")
    w(f"{run}/system/fvSolution", "")
    for d in ["system"] + ["system/%s" % r for r in regs]:
        w(f"{run}/{d}/decomposeParDict", "numberOfSubdomains %d;\nmethod scotch;\n" % np_, obj="decomposeParDict")
    w(f"{run}/system/fluid/fvSchemes", """ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; grad(h) cellLimited Gauss linear 1; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,h) bounded Gauss linearUpwind grad(h);
    div(phi,K) bounded Gauss upwind;
    div(phi,k) bounded Gauss upwind;
    div(phi,omega) bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
    div(Ji,Ii_h) bounded Gauss upwind;
}
laplacianSchemes { default Gauss linear limited 0.333; }
interpolationSchemes { default linear; }
snGradSchemes { default limited 0.333; }
wallDist { method meshWave; }
""", obj="fvSchemes")
    w(f"{run}/system/fluid/fvSolution", """solvers
{
    "(rho|rhoFinal)" { solver PCG; preconditioner DIC; tolerance 1e-7; relTol 0; }
    p_rgh { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.01; }
    "(U|h|k|omega)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-8; relTol 0.05; }
    "(Ii.*|ILambda.*)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-4; relTol 0; }
}
SIMPLE { momentumPredictor yes; nNonOrthogonalCorrectors 1; frozenFlow @FROZEN@; rhoMin 0.5; rhoMax 2.0; }
relaxationFactors
{
    fields { p_rgh 0.7; rho 1; }
    equations { U 0.5; h 0.95; "(k|omega)" 0.7; "ILambda.*" 1; }
}
""".replace("@FROZEN@", "yes" if frozen else "no"), obj="fvSolution")
    for r in solids:
        w(f"{run}/system/{r}/fvSchemes", """ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes { default none; }
laplacianSchemes { default Gauss linear uncorrected; }
interpolationSchemes { default linear; }
snGradSchemes { default uncorrected; }
// uncorrected: bounded on the snapped faces. The boards and packs are axis-aligned slabs, so on their own faces
// n.K.n is exact; the explicit cross terms of the orthotropic tensor drove the first smoke run below room temperature
""", obj="fvSchemes")
        w(f"{run}/system/{r}/fvSolution", """solvers { h { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 1e-3; } }
SIMPLE { nNonOrthogonalCorrectors 0; }
relaxationFactors { equations { h 1; } }
""", obj="fvSolution")

    # ------------------------------------------------------------------ constant
    for d in ("constant", "constant/fluid"):
        w(f"{run}/{d}/g", "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);\n",
          cls="uniformDimensionedVectorField", loc="constant", obj="g")
    w(f"{run}/constant/fluid/thermophysicalProperties", """thermoType { type heRhoThermo; mixture pureMixture; transport const;
    thermo hConst; equationOfState perfectGas; specie specie; energy sensibleEnthalpy; }
mixture
{
    specie { molWeight %g; }
    thermodynamics { Cp %g; Hf 0; }
    transport { mu %g; Pr %g; }
}
// dry air at 300 K (%s)
""" % (I.AIR["W"], I.AIR["Cp"], I.AIR["mu"], I.AIR["Pr"], I.SRC["INC"]), loc="constant")
    tp = "simulationType RAS;\nRAS { RASModel kOmegaSST; model kOmegaSST; turbulence on; printCoeffs off; }\n"
    w(f"{run}/constant/fluid/turbulenceProperties", tp, loc="constant")
    w(f"{run}/constant/fluid/momentumTransport", tp, loc="constant")
    if rad:
        w(f"{run}/constant/fluid/radiationProperties", """radiation on;
radiationModel fvDOM;
fvDOMCoeffs { nPhi 2; nTheta 2; tolerance 1e-3; maxIter 3; }
solverFreq 10;
absorptionEmissionModel none;
scatterModel none;
sootModel none;
""", loc="constant")
        brp = ['".*" { type lookup; emissivity 1.0; absorptivity 1.0; transmissivity 0.0; }']
        for p in regs["fluid"]["patches"]:
            o = other(p["name"], "fluid")
            if o:
                e = I.EMISSIVITY.get(o, I.EMISSIVITY["default"])
                brp.append("%s { type lookup; emissivity %g; absorptivity %g; transmissivity 0.0; }" % (p["name"], e, e))
        w(f"{run}/constant/fluid/boundaryRadiationProperties", "\n".join(brp) + "\n", loc="constant")
    else:
        w(f"{run}/constant/fluid/radiationProperties", "radiation off;\nradiationModel none;\n", loc="constant")
    for r in solids:
        w(f"{run}/constant/{r}/thermophysicalProperties", solid_thermo(r), loc="constant")
        w(f"{run}/constant/{r}/radiationProperties", "radiation off;\nradiationModel none;\n", loc="constant")

    # heat sources: one cellZone per source box (topoSet per region), absolute power in W on h
    zones = {}
    for r, d in I.LOADS.items():
        if r not in regs:
            raise SystemExit("load region missing from the mesh: " + r)
        acts, fvo = [], []
        for k, (P, tag, note) in d.items():
            if scale_esc and r == "matrix" and k.startswith("esc"):
                P = (scale_esc - sum(v[0] for kk, v in d.items() if not kk.startswith("esc"))) / 4.0
            b = geom["sources"][r][k]
            acts.append("    { name src_%s; type cellSet; action new; source boxToCell; box (%g %g %g) (%g %g %g); }\n"
                        "    { name src_%s; type cellZoneSet; action new; source setToCellZone; set src_%s; }"
                        % (k, b[0], b[2], b[4], b[1], b[3], b[5], k, k))
            fvo.append("src_%s\n{\n    type scalarSemiImplicitSource; active true; selectionMode cellZone; cellZone src_%s;\n"
                       "    volumeMode absolute;\n    sources { h (%.6g 0); }\n}\n// %s: %.4f W (%s) %s\n"
                       % (k, k, P, k, P, tag, note))
            zones.setdefault(r, []).append(("src_" + k, P))
        w(f"{run}/system/{r}/topoSetDict", "actions\n(\n%s\n);\n" % "\n".join(acts), obj="topoSetDict")
        w(f"{run}/constant/{r}/fvOptions", "\n".join(fvo), obj="fvOptions", loc="constant")

    # ------------------------------------------------------------------ 0
    T0 = Troom + 20.0
    os.makedirs(f"{run}/0", exist_ok=True)
    # fluid
    fp = [p["name"] for p in regs["fluid"]["patches"]]
    U = {}
    p_rgh, T, k, om, nut, alphat, Ib, qr = {}, {}, {}, {}, {}, {}, {}, {}
    for p in fp:
        o = other(p, "fluid")
        if p in OPEN:
            Up = pm[p + "_U"] * sc
            kp = np.maximum(pm[p + "_k"] * sc ** 2, 1e-8)
            op = np.maximum(pm[p + "_omega"] * sc, 1.0)
            if p == OUTLET:
                U[p] = "type pressureInletOutletVelocity;\nvalue %s;" % foamio.fmt_list(Up)
                p_rgh[p] = "type prghTotalPressure;\np0 uniform 100000;\nvalue uniform 100000;"
            else:
                U[p] = "type fixedValue;\nvalue %s;" % foamio.fmt_list(Up)
                p_rgh[p] = "type fixedFluxPressure;\nvalue uniform 100000;"
            T[p] = "type inletOutlet;\ninletValue uniform %.6g;\nvalue uniform %.6g;" % (Troom, Troom)
            k[p] = "type inletOutlet;\ninletValue %s;\nvalue %s;" % (foamio.fmt_list(kp), foamio.fmt_list(kp))
            om[p] = "type inletOutlet;\ninletValue %s;\nvalue %s;" % (foamio.fmt_list(op), foamio.fmt_list(op))
            nut[p] = "type calculated;\nvalue uniform 0;"
            alphat[p] = "type calculated;\nvalue uniform 0;"
        else:
            U[p] = "type noSlip;"
            p_rgh[p] = "type fixedFluxPressure;\nvalue uniform 100000;"
            if o:
                T[p] = ("type compressible::turbulentTemperatureRadCoupledMixed;\nTnbr T;\nkappaMethod fluidThermo;\n"
                        "qrNbr none;\nqr %s;\nvalue uniform %.6g;" % ("qr" if rad else "none", Troom))
            else:
                T[p] = "type zeroGradient;"
            k[p] = "type kqRWallFunction;\nvalue uniform 1e-6;"
            om[p] = "type omegaWallFunction;\nvalue uniform 100;"
            nut[p] = "type nutUSpaldingWallFunction;\nvalue uniform 0;"
            alphat[p] = "type compressible::alphatJayatillekeWallFunction;\nPrt 0.85;\nvalue uniform 0;"
        Ib[p] = "type greyDiffusiveRadiation;\nvalue uniform 0;"
        qr[p] = "type calculated;\nvalue uniform 0;"
    os.makedirs(f"{run}/0/fluid", exist_ok=True)
    VS, VV = "volScalarField", "volVectorField"
    foamio.write_field(f"{run}/0/fluid/U", "U", VV, "[0 1 -1 0 0 0 0]", "uniform (0 0 0)", U)
    foamio.write_field(f"{run}/0/fluid/p_rgh", "p_rgh", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000", p_rgh)
    foamio.write_field(f"{run}/0/fluid/p", "p", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000",
                       {".*": "type calculated;\nvalue uniform 100000;"})
    foamio.write_field(f"{run}/0/fluid/T", "T", VS, "[0 0 0 1 0 0 0]", "uniform %.6g" % Troom, T)
    foamio.write_field(f"{run}/0/fluid/k", "k", VS, "[0 2 -2 0 0 0 0]", "uniform 1e-4", k)
    foamio.write_field(f"{run}/0/fluid/omega", "omega", VS, "[0 0 -1 0 0 0 0]", "uniform 10", om)
    foamio.write_field(f"{run}/0/fluid/nut", "nut", VS, "[0 2 -1 0 0 0 0]", "uniform 0", nut)
    foamio.write_field(f"{run}/0/fluid/alphat", "alphat", VS, "[1 -1 -1 0 0 0 0]", "uniform 0", alphat)
    if rad:
        foamio.write_field(f"{run}/0/fluid/IDefault", "IDefault", VS, "[1 0 -3 0 0 0 0]", "uniform 0", Ib)
        foamio.write_field(f"{run}/0/fluid/qr", "qr", VS, "[1 0 -3 0 0 0 0]", "uniform 0", qr)
    # solids
    for r in solids:
        Ts = {}
        for p in regs[r]["patches"]:
            n = p["name"]
            o = other(n, r)
            if o:
                # contact layer: on BOTH sides of a solid-solid face (the BC then gives the same series flux on
                # each side, 1 / (1/K_own + 1/K_nbr + t/k)); one-sided layers are not conservative and diverged
                lay = ""
                board = r if o == "links" else (o if r == "links" else None)
                if linklayer and board in I.BOARD_T and o != "fluid":
                    # through-plane resistance of the board under a lead or header pin, (t / 2) / k_through, on both sides
                    lay = "\nthicknessLayers (%g);\nkappaLayers (%g);" % (I.BOARD_T[board] / 2, I.MATERIALS[board]["kz_true"])
                elif o != "fluid" and r not in ("links", "trapped") and o not in ("links", "trapped"):
                    key = o if r == "shell" else ("soc" if "soc" in (r, o) else r)
                    t_, k_, _ = I.CONTACT.get(key, I.CONTACT["default"])
                    lay = "\nthicknessLayers (%g);\nkappaLayers (%g);" % (t_, k_)
                qn = "qr" if (rad and o == "fluid") else "none"
                Ts[n] = ("type compressible::turbulentTemperatureRadCoupledMixed;\nTnbr T;\n%s\nqrNbr %s;\nqr none;%s\n"
                         "value uniform %.6g;" % (kappa_method(r), qn, lay, T0))
            elif r == "shell" and n.startswith("col"):
                Ts[n] = ("type externalWallHeatFluxTemperature;\nmode coefficient;\nTa constant %.6g;\nh uniform %g;\n"
                         "thicknessLayers (0.00038);\nkappaLayers (%g);\nkappaMethod solidThermo;\nvalue uniform %.6g;"
                         % (Troom, I.H_DUCT, I.MATERIALS["shell"]["kappa"], T0))
            else:
                Ts[n] = "type zeroGradient;"
        os.makedirs(f"{run}/0/{r}", exist_ok=True)
        foamio.write_field(f"{run}/0/{r}/T", "T", VS, "[0 0 0 1 0 0 0]", "uniform %.6g" % T0, Ts)
        foamio.write_field(f"{run}/0/{r}/p", "p", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000",
                           {".*": "type calculated;\nvalue uniform 100000;"})
    # initial air field inside the box: the parent's U, k, omega, nut, nearest cell (mapFields; not scaled, start only)
    for d in ["system"] + ["system/%s" % r for r in regs]:
        w(f"{run}/{d}/mapFieldsDict", "patchMap ( );\ncuttingPatches ( );\n", obj="mapFieldsDict")
    if init:
        # warm start: every region's cell values from <init> at <init_time> (same mesh, nearest cell is the same cell, empty patch map,
        # so this case's boundary values stay as written)
        src, t_ = init
        if t_ == "latest":
            t_ = max((d for d in os.listdir(src) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
        for r in regs:
            r_ = subprocess.run(["openfoam", "-c", "mapFields %s -mapMethod mapNearest -sourceTime %s -sourceRegion %s "
                                 "-targetRegion %s > log.mapFields.%s 2>&1" % (os.path.abspath(src), t_, r, r, r)], cwd=run)
            if r_.returncode:
                raise SystemExit("mapFields failed, see %s/log.mapFields.%s" % (run, r))
    else:
        parent = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PARENT)
        r_ = subprocess.run(["openfoam", "-c", "mapFields %s -sourceTime %s -targetRegion fluid -mapMethod mapNearest "
                             "> log.mapFields 2>&1" % (parent, PARENT_TIME)], cwd=run)
        if r_.returncode:
            raise SystemExit("mapFields failed, see %s/log.mapFields" % run)
        if "parent_trim" == PARENT and "Source mesh size: 1985245" not in open("%s/log.mapFields" % run).read():
            raise SystemExit("mapFields did not read the trim mesh (1,985,245 cells)")
        if warm:
            # solids (only) start from another run's temperatures; the air starts from the parent flow at room temperature
            src, t_ = warm
            if t_ == "latest":
                t_ = max((d for d in os.listdir(src) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
            for r in solids:
                r_ = subprocess.run(["openfoam", "-c", "mapFields %s -mapMethod mapNearest -sourceTime %s -sourceRegion %s "
                                     "-targetRegion %s > log.warm.%s 2>&1" % (os.path.abspath(src), t_, r, r, r)], cwd=run)
                if r_.returncode:
                    raise SystemExit("mapFields warm start failed, see %s/log.warm.%s" % (run, r))
    meta = {"room_C": room_c, "iters": iters, "radiation": rad, "np": np_, "U_scale": sc, "regions": list(regs),
            "sources_W": {r: dict(v) for r, v in zones.items()}, "total_W": I.total() if not scale_esc else I.total() - sum(v[0] for k_, v in I.LOADS["matrix"].items()) + scale_esc,
            "meshcase": meshcase, "outlet": OUTLET, "init": init, "parent": PARENT, "parent_time": PARENT_TIME, "warm": warm,
            "linklayer": linklayer, "matrix_total_W": scale_esc}
    json.dump(meta, open(f"{run}/case.json", "w"), indent=1)
    print("case", run, "room", room_c, "C, total heat %.3f W" % I.total())


if __name__ == "__main__":
    a = sys.argv[1:]

    def opt(k, d):
        return type(d)(a[a.index(k) + 1]) if k in a else d
    ini = (a[a.index("--init") + 1], a[a.index("--init") + 2]) if "--init" in a else None
    wm = (a[a.index("--warm") + 1], a[a.index("--warm") + 2]) if "--warm" in a else None
    main(a[0], a[1], opt("--room", 25.0), opt("--iters", 3000), opt("--write", 500), bool(opt("--rad", 0)), opt("--np", 2),
         ini, wm, bool(opt("--linklayer", 0)), opt("--esc", 0.0) or None, bool(opt("--frozen", 0)))
