#!/usr/bin/env python3
"""Does an orthotropic board diverge on its own, with no air and no coupling? (evidence for the RESULTS text)

    python3 tools/ortho_test.py <meshcase> <region> <outdir>

One solid region of the split mesh, solidFoam, steady, constant film (20 W/(m2 K), 40 C air) on every face, 0.7 W
spread over the region, start 45 C. One run per conductivity set and diffusion scheme, 60 iterations; prints the
temperature range per iteration. No fluid, no mapped interface, no radiation: anything that goes wrong is the solid
equation on that mesh.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}\n"


def run(mesh, region, out, name, kappa, lap, sn, nonorth=0):
    c = os.path.join(out, name)
    if os.path.isdir(c):
        shutil.rmtree(c)
    os.makedirs(c + "/constant")
    os.makedirs(c + "/system")
    os.makedirs(c + "/0")
    shutil.copytree(os.path.join(mesh, "constant", region, "polyMesh"), c + "/constant/polyMesh")
    b = c + "/constant/polyMesh/boundary"
    s = open(b).read()
    s = re.sub(r"type\s+mappedWall;", "type wall;", s)
    for k in ("sampleMode", "sampleRegion", "samplePatch", "offsetMode", "offset", "distance", "sampleFormat"):
        s = re.sub(r"\n\s*%s\s[^;]*;" % k, "", s)
    open(b, "w").write(s)
    aniso = isinstance(kappa, tuple)
    open(c + "/constant/thermophysicalProperties", "w").write(
        HDR.format(cls="dictionary", obj="thermophysicalProperties") +
        "thermoType { type heSolidThermo; mixture pureMixture; transport %s; thermo hConst; equationOfState rhoConst; "
        "specie specie; energy sensibleEnthalpy; }\n" % ("constAnIso" if aniso else "constIso") +
        ("coordinateSystem { type cartesian; origin (0 0 0); rotation { type axes; e1 (1 0 0); e3 (0 0 1); } }\n"
         if aniso else "") +
        "mixture { specie { molWeight 50; } thermodynamics { Hf 0; Cp 960; } transport { kappa %s; } "
        "equationOfState { rho 2190; } }\n" % (("(%g %g %g)" % kappa) if aniso else "%g" % kappa))
    open(c + "/constant/radiationProperties", "w").write(HDR.format(cls="dictionary", obj="radiationProperties") +
                                                          "radiation off;\nradiationModel none;\n")
    open(c + "/system/fvOptions", "w").write(HDR.format(cls="dictionary", obj="fvOptions") +
        "q { type scalarSemiImplicitSource; active true; selectionMode all; volumeMode absolute; sources { h (0.7 0); } }\n")
    open(c + "/system/controlDict", "w").write(HDR.format(cls="dictionary", obj="controlDict") +
        "application solidFoam;\nstartFrom startTime; startTime 0; stopAt endTime; endTime 60; deltaT 1;\n"
        "writeControl timeStep; writeInterval 60; writeFormat ascii; writePrecision 8;\n"
        "functions { mm { type fieldMinMax; libs (fieldFunctionObjects); fields (T); mode magnitude; location yes; "
        "writeControl timeStep; writeInterval 1; log true; } }\n")
    open(c + "/system/fvSchemes", "w").write(HDR.format(cls="dictionary", obj="fvSchemes") +
        "ddtSchemes { default steadyState; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; }\n"
        "laplacianSchemes { default Gauss linear %s; }\ninterpolationSchemes { default linear; }\n"
        "snGradSchemes { default %s; }\n" % (lap, sn))
    open(c + "/system/fvSolution", "w").write(HDR.format(cls="dictionary", obj="fvSolution") +
        "solvers { h { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 1e-3; } }\n"
        "SIMPLE { nNonOrthogonalCorrectors %d; }\nrelaxationFactors { equations { h 1; } }\n" % nonorth)
    names = re.findall(r"\n    (\w+)\n    \{", s)
    open(c + "/0/T", "w").write(HDR.format(cls="volScalarField", obj="T") + "dimensions [0 0 0 1 0 0 0];\n"
        "internalField uniform 318.15;\nboundaryField\n{\n" + "\n".join(
            "    %s { type externalWallHeatFluxTemperature; mode coefficient; Ta constant 313.15; h uniform 20; "
            "kappaMethod %s value uniform 318.15; }" %
            (n, ("directionalSolidThermo; alphaAni aniAlpha;" if aniso else "solidThermo;")) for n in names) + "\n}\n")
    open(c + "/0/p", "w").write(HDR.format(cls="volScalarField", obj="p") + "dimensions [1 -1 -2 0 0 0 0];\n"
        "internalField uniform 100000;\nboundaryField { \".*\" { type calculated; value uniform 100000; } }\n")
    r = subprocess.run(["openfoam", "-c", "solidFoam > log.solidFoam 2>&1"], cwd=c)
    log = open(c + "/log.solidFoam").read()
    mm = re.findall(r"min\(T\) = ([\d.e+-]+).*?\n.*?max\(T\) = ([\d.e+-]+)", log, re.S)
    bad = re.search(r"FOAM FATAL[^\n]*\n([^\n]*)", log)
    mm = [(float(a) - 273.15, float(b) - 273.15) for a, b in mm]
    pick = [mm[i] for i in (0, 1, 2, 4, 9, 19, 59) if i < len(mm)]
    print("%-30s rc %d its %d  min/max C: %s %s" % (name, r.returncode, len(mm),
                                                 "  ".join("%.1f/%.1f" % p for p in pick),
                                                 "| " + bad.group(0)[:80].replace("\n", " ") if bad else ""), flush=True)


if __name__ == "__main__":
    mesh, region, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    k = 17.61
    run(mesh, region, out, "iso_uncorrected", k, "uncorrected", "uncorrected")
    run(mesh, region, out, "ortho28_uncorrected", (k, k, 0.622), "uncorrected", "uncorrected")
    run(mesh, region, out, "ortho28_limited0.5", (k, k, 0.622), "limited corrected 0.5", "limited corrected 0.5")
    run(mesh, region, out, "ortho28_limited0.5_nno3", (k, k, 0.622), "limited corrected 0.5", "limited corrected 0.5", 3)
    run(mesh, region, out, "ortho10_uncorrected", (k, k, k / 10), "uncorrected", "uncorrected")
    run(mesh, region, out, "ortho3_uncorrected", (k, k, k / 3), "uncorrected", "uncorrected")
