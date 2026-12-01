#!/usr/bin/env python3
"""Conjugate bench without air: the 11 solid regions of the split mesh, explicit coupling between them, every
air-side face on a constant film (20 W/(m2 K), 40 C). Isolates solid-to-solid coupling and board orthotropy.

    python3 tools/solids_bench.py <meshcase> <outdir> <variant>

variants: iso             boards isotropic at the in-plane value, kappaMethod solidThermo
          ortho_dir       boards orthotropic, kappaMethod directionalSolidThermo on every board face (first set-up)
          ortho_dir_1side the same, contact layers on the board side only (first set-up, exactly)
          ortho_dir_nolay the same, no contact layers at all
          ortho_dir_air   boards orthotropic, directional, but board-to-board and board-to-shell faces adiabatic
          ortho_scalarBC  boards orthotropic in the solid equation, scalar kappa (kappaMethod solidThermo) on the faces
          ortho_matrix_only  only the Matrix orthotropic (it touches only the lead blocks and air)
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import foamio  # noqa: E402
import inputs as I  # noqa: E402

HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; location \"{loc}\"; object {obj}; }}\n"
VS = "volScalarField"


def main(mesh, out, variant):
    c = os.path.join(out, variant)
    if os.path.isdir(c):
        shutil.rmtree(c)
    regs = json.load(open(os.path.join(mesh, "regions.json")))
    solids = [r for r in regs if r != "fluid"]
    os.makedirs(c + "/constant")
    open(c + "/constant/regionProperties", "w").write(
        HDR.format(cls="dictionary", loc="constant", obj="regionProperties") +
        "regions ( fluid () solid (%s) );\n" % " ".join(solids))
    ortho = variant.startswith("ortho")
    scalar_bc = variant == "ortho_scalarBC"
    matrix_only = variant == "ortho_matrix_only"
    geom = json.load(open(os.path.join(mesh, "constant", "triSurface", "geom.json")))
    for r in solids:
        shutil.copytree(os.path.join(mesh, "constant", r, "polyMesh"), f"{c}/constant/{r}/polyMesh",
                        ignore=shutil.ignore_patterns("sets"))
        b = f"{c}/constant/{r}/polyMesh/boundary"
        s = open(b).read()

        def strip(m):
            t = m.group(0)
            if "to_fluid" not in m.group(1):
                return t
            t = re.sub(r"type\s+mappedWall;", "type wall;", t)
            for k in ("sampleMode", "sampleRegion", "samplePatch", "offsetMode", "offset", "distance", "sampleFormat"):
                t = re.sub(r"\n\s*%s\s[^;]*;" % k, "", t)
            return t
        s = re.sub(r"\n    (\w+)\s*\n    \{.*?\n    \}", strip, s, flags=re.S)
        open(b, "w").write(s)
        m = I.MATERIALS[r]
        k = m["kappa"]
        tup = ortho and "kz_true" in m and not (matrix_only and r != "matrix")
        kap = ("(%g %g %g)" % (k, k, m["kz_true"])) if tup else "%g" % k
        cs = ("coordinateSystem { type cartesian; origin (0 0 0); rotation { type axes; e1 (1 0 0); e3 (0 0 1); } }\n"
              if tup else "")
        open(f"{c}/constant/{r}/thermophysicalProperties", "w").write(
            HDR.format(cls="dictionary", loc="constant", obj="thermophysicalProperties") +
            "thermoType { type heSolidThermo; mixture pureMixture; transport %s; thermo hConst; equationOfState rhoConst; "
            "specie specie; energy sensibleEnthalpy; }\n%smixture { specie { molWeight 50; } thermodynamics { Hf 0; Cp %g; "
            "} transport { kappa %s; } equationOfState { rho %g; } }\n"
            % ("constAnIso" if tup else "constIso", cs, m["Cp"], kap, m["rho"]))
        open(f"{c}/constant/{r}/radiationProperties", "w").write(
            HDR.format(cls="dictionary", loc="constant", obj="radiationProperties") + "radiation off;\nradiationModel none;\n")
        os.makedirs(f"{c}/system/{r}", exist_ok=True)
        open(f"{c}/system/{r}/fvSchemes", "w").write(
            HDR.format(cls="dictionary", loc="system", obj="fvSchemes") +
            "ddtSchemes { default steadyState; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; }\n"
            "laplacianSchemes { default Gauss linear uncorrected; }\ninterpolationSchemes { default linear; }\n"
            "snGradSchemes { default uncorrected; }\n")
        open(f"{c}/system/{r}/fvSolution", "w").write(
            HDR.format(cls="dictionary", loc="system", obj="fvSolution") +
            "solvers { h { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 1e-3; } }\n"
            "SIMPLE { nNonOrthogonalCorrectors 0; }\nrelaxationFactors { equations { h 1; } }\n")
        if r in I.LOADS:
            acts, fvo = [], []
            for kk, (P, _, _) in I.LOADS[r].items():
                if kk not in geom["sources"][r]:
                    continue
                bx = geom["sources"][r][kk]
                acts.append("{ name s_%s; type cellSet; action new; source boxToCell; box (%g %g %g) (%g %g %g); }\n"
                            "{ name s_%s; type cellZoneSet; action new; source setToCellZone; set s_%s; }"
                            % (kk, bx[0], bx[2], bx[4], bx[1], bx[3], bx[5], kk, kk))
                fvo.append("s_%s { type scalarSemiImplicitSource; active true; selectionMode cellZone; cellZone s_%s; "
                           "volumeMode absolute; sources { h (%g 0); } }" % (kk, kk, P))
            open(f"{c}/system/{r}/topoSetDict", "w").write(
                HDR.format(cls="dictionary", loc="system", obj="topoSetDict") + "actions ( %s );\n" % "\n".join(acts))
            open(f"{c}/constant/{r}/fvOptions", "w").write(
                HDR.format(cls="dictionary", loc="constant", obj="fvOptions") + "\n".join(fvo) + "\n")
        T = {}
        for p in regs[r]["patches"]:
            n = p["name"]
            o = n[len(r) + 4:] if n.startswith(r + "_to_") else None
            km = ("kappaMethod directionalSolidThermo;\nalphaAni aniAlpha;" if (tup and not scalar_bc)
                  else "kappaMethod solidThermo;")
            if o == "fluid" or o is None:
                T[n] = ("type externalWallHeatFluxTemperature;\nmode coefficient;\nTa constant 313.15;\nh uniform %d;\n"
                        "%s\nvalue uniform 318.15;" % (20 if o == "fluid" else 60, km))
                continue
            if variant == "ortho_dir_air" and o not in ("links",):
                T[n] = "type zeroGradient;"
                continue
            lay = ""
            if r not in ("links", "trapped") and o not in ("links", "trapped") and variant != "ortho_dir_nolay":
                key = o if r == "shell" else ("soc" if "soc" in (r, o) else r)
                t_, k_, _ = I.CONTACT.get(key, I.CONTACT["default"])
                if not (variant == "ortho_dir_1side" and (r == "shell" or (r == "maixcam" and o == "soc"))):
                    lay = "\nthicknessLayers (%g);\nkappaLayers (%g);" % (t_, k_)
            T[n] = ("type compressible::turbulentTemperatureRadCoupledMixed;\nTnbr T;\n%s\nqrNbr none;\nqr none;%s\n"
                    "value uniform 318.15;" % (km, lay))
        os.makedirs(f"{c}/0/{r}", exist_ok=True)
        foamio.write_field(f"{c}/0/{r}/T", "T", VS, "[0 0 0 1 0 0 0]", "uniform 318.15", T)
        foamio.write_field(f"{c}/0/{r}/p", "p", VS, "[1 -1 -2 0 0 0 0]", "uniform 100000",
                           {".*": "type calculated;\nvalue uniform 100000;"})
    open(c + "/constant/g", "w").write(HDR.format(cls="uniformDimensionedVectorField", loc="constant", obj="g") +
                                       "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);\n")
    open(c + "/system/controlDict", "w").write(HDR.format(cls="dictionary", loc="system", obj="controlDict") +
        "application chtMultiRegionSimpleFoam;\nstartFrom startTime; startTime 0; stopAt endTime; endTime 25; deltaT 1;\n"
        "writeControl timeStep; writeInterval 25; purgeWrite 1; writeFormat ascii; writePrecision 8;\n")
    open(c + "/system/fvSchemes", "w").write(HDR.format(cls="dictionary", loc="system", obj="fvSchemes"))
    open(c + "/system/fvSolution", "w").write(HDR.format(cls="dictionary", loc="system", obj="fvSolution"))
    for r in solids:
        if r in I.LOADS:
            subprocess.run(["openfoam", "-c", "topoSet -region %s > log.topoSet.%s 2>&1" % (r, r)], cwd=c)
    r = subprocess.run(["openfoam", "-c", "chtMultiRegionSimpleFoam > log.solver 2>&1"], cwd=c)
    log = open(c + "/log.solver").read()
    its = log.split("\nTime = ")[1:]
    print("%-16s rc %d, %d iterations" % (variant, r.returncode, len(its)), flush=True)
    for it in its:
        n = it.split("\n", 1)[0]
        if n not in ("1", "2", "4", "8", "15", "25"):
            continue
        rows = re.findall(r"Solving for solid region (\w+)(?:.*?)Min/max T:([\d.e+-]+) ([\d.e+-]+)", it, re.S)
        ext = [(float(a) - 273.15, float(b) - 273.15, q) for q, a, b in rows]
        lo, hi = min(ext), max((x[1], x[0], x[2]) for x in ext)
        print("   it %-3s min %7.1f (%s)  max %7.1f (%s)" % (n, lo[0], lo[2], hi[0], hi[2]), flush=True)
    m = re.search(r"FOAM FATAL[^\n]*\n[^\n]*", log)
    if m:
        print("   FATAL:", m.group(0).replace("\n", " ")[:140], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
