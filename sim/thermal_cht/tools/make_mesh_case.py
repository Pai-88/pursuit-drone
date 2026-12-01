#!/usr/bin/env python3
"""PURSUIT-1 canopy CHT: writes the meshing case (blockMesh, snappyHexMesh multi-region, topoSet, split).

    python3 tools/make_mesh_case.py <meshcase> [--np 2] [--grow 0.02]   (box faces moved out by that much, metres)

Then run tools/mesh.sh <meshcase>. Lengths in metres. Cell sizes: background 4 mm, level 1 2 mm, level 2 1 mm,
level 3 0.5 mm. Every solid and the PLA shell are at level 3, so a 0.76 mm skin always holds at least one cell centre
across it and no face-connected leak can cross it (0.5 mm < 0.76 mm). Inside the body the air is at level 2.

Local box: x -100 to 92, y -84 to 84, z -24 to 48 mm. The four rotor columns (radius 26.62 mm, the middle of the
duct ring wall, measured 26.24 to 27.01 mm on the frame STL) are cut out of the domain: the actuator disks, spokes, hubs
and motors lie inside them and are not in this model. Their side faces become open boundaries (col1 to col4) that
carry the hover CFD's velocity (tools/map_parent.py).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}\n"
H0 = 4.0e-3
BOX = ((-0.100, -0.084, -0.024), (0.092, 0.084, 0.048))
LOC = (0.0, 0.0, 0.040)                         # a point in the outer air above the canopy


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)


def v(p):
    return "(%.9g %.9g %.9g)" % tuple(p)


def main(case, np_=2, grow=0.0):
    tri = os.path.join(case, "constant", "triSurface")
    if os.path.isdir(case):
        shutil.rmtree(case)
    os.makedirs(tri)
    subprocess.check_call([sys.executable, os.path.join(HERE, "make_geom.py"), tri])
    g = json.load(open(os.path.join(tri, "geom.json")))
    lo = tuple(v_ - grow for v_ in BOX[0])
    hi = tuple(v_ + grow for v_ in BOX[1])
    n = [int(round((hi[i] - lo[i]) / H0)) for i in range(3)]
    pts = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]),
           (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
    faces = {"xmin": "(0 4 7 3)", "xmax": "(1 2 6 5)", "ymin": "(0 1 5 4)", "ymax": "(3 7 6 2)",
             "zmin": "(0 3 2 1)", "zmax": "(4 5 6 7)"}
    w(f"{case}/system/blockMeshDict", HDR.format(cls="dictionary", obj="blockMeshDict") + """
convertToMeters 1;
vertices ( %s );
blocks ( hex (0 1 2 3 4 5 6 7) (%d %d %d) simpleGrading (1 1 1) );
edges ();
boundary
(
%s
);
""" % (" ".join(v(p) for p in pts), n[0], n[1], n[2],
       "\n".join("    %s { type patch; faces (%s); }" % (k, f) for k, f in faces.items())))

    geo, surf, feats, limits = [], [], [], []
    files = [(k, g["solids"][k]["file"], k) for k in g["order"]] + [(s["name"], s["file"], "shell") for s in g["shell"]]
    for name, f, zone in files:
        geo.append("    %s { type triSurfaceMesh; file \"%s\"; }" % (name, f))
        surf.append("        %s { level (3 3); faceZone %s; cellZone %s; cellZoneInside inside; }" % (name, name, zone))
        feats.append("        { file \"%s.eMesh\"; level 3; }" % os.path.splitext(f)[0])
    for c in g["columns"]:
        geo.append("    %s { type searchableCylinder; point1 (%.9g %.9g -0.2); point2 (%.9g %.9g 0.2); radius %.9g; }"
                   % (c["name"], c["x"], c["y"], c["x"], c["y"], c["r"]))
        surf.append("        %s { level (2 2); patchInfo { type patch; inGroups (columns); } }" % c["name"])
        limits.append("        %s { mode inside; levels ((1e15 1)); }" % c["name"])
    geo.append("    body { type searchableBox; min (-0.087 -0.071 -0.0015); max (0.078 0.071 0.0255); }")
    geo.append("    near { type searchableBox; min (-0.094 -0.078 -0.010); max (0.086 0.078 0.034); }")
    regs = ["        body { mode inside; levels ((1e15 2)); }", "        near { mode inside; levels ((1e15 1)); }"]
    w(f"{case}/system/snappyHexMeshDict", HDR.format(cls="dictionary", obj="snappyHexMeshDict") + """
castellatedMesh true;
snap true;
addLayers false;
geometry
{
%s
}
castellatedMeshControls
{
    maxLocalCells 3000000;
    maxGlobalCells 6000000;
    minRefinementCells 0;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels 2;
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
    limitRegions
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
    nSolveIter 60;
    nRelaxIter 5;
    nFeatureSnapIter 10;
    implicitFeatureSnap false;
    explicitFeatureSnap true;
    multiRegionFeatureSnap true;
}
addLayersControls { relativeSizes true; layers {} expansionRatio 1.2; finalLayerThickness 0.5; minThickness 0.1;
    nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
    maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0;
    nLayerIter 50; }
meshQualityControls
{
    maxNonOrtho 65;
    maxBoundarySkewness 3.8;
    maxInternalSkewness 3.5;
    maxConcave 80;
    minVol 1e-18;
    minTetQuality 1e-9;
    minArea -1;
    minTwist 0.02;
    minDeterminant 0.001;
    minFaceWeight 0.05;
    minVolRatio 0.01;
    minTriangleTwist -1;
    nSmoothScale 4;
    errorReduction 0.75;
    relaxed { maxNonOrtho 70; }
}
mergeTolerance 1e-6;
""" % ("\n".join(geo), "\n".join(feats), "\n".join(surf), "\n".join(regs), "\n".join(limits), v(LOC)))
    w(f"{case}/system/surfaceFeatureExtractDict", HDR.format(cls="dictionary", obj="surfaceFeatureExtractDict") +
      "\n".join("%s { extractionMethod extractFromSurface; includedAngle 150; subsetFeatures { nonManifoldEdges no; "
                "openEdges yes; } writeObj no; }" % f for _, f, _ in files) + "\n")
    w(f"{case}/system/controlDict", HDR.format(cls="dictionary", obj="controlDict") +
      "application snappyHexMesh;\nstartFrom latestTime; startTime 0; stopAt endTime; endTime 1; deltaT 1;\n"
      "writeControl timeStep; writeInterval 1; writeFormat binary; writePrecision 10; runTimeModifiable false;\n")
    w(f"{case}/system/fvSchemes", HDR.format(cls="dictionary", obj="fvSchemes") +
      "ddtSchemes { default steadyState; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; }\n"
      "laplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\n"
      "snGradSchemes { default corrected; }\n")
    w(f"{case}/system/fvSolution", HDR.format(cls="dictionary", obj="fvSolution") + "solvers {}\n")
    w(f"{case}/system/decomposeParDict", HDR.format(cls="dictionary", obj="decomposeParDict") +
      "numberOfSubdomains %d;\nmethod scotch;\n" % np_)
    w(f"{case}/system/meshQualityDict", HDR.format(cls="dictionary", obj="meshQualityDict") +
      "#includeEtc \"caseDicts/meshQualityDict\"\n")
    # every cell left inside a rotor column goes (snappy kept one column's interior as a zoned island in the first mesh)
    cyl = [("    { name incol; type cellSet; action %s; source cylinderToCell; p1 (%.9g %.9g -0.2); p2 (%.9g %.9g 0.2); "
            "radius %.9g; }" % ("new" if i == 0 else "add", c["x"], c["y"], c["x"], c["y"], c["r"]))
           for i, c in enumerate(g["columns"])]
    w(f"{case}/system/topoSetDict.columns", HDR.format(cls="dictionary", obj="topoSetDict") + "actions\n(\n%s\n"
      "    { name keep; type cellSet; action new; source cellToCell; sets (incol); }\n"
      "    { name keep; type cellSet; action invert; }\n);\n" % "\n".join(cyl))
    zones = list(g["order"]) + ["shell"]
    # fluid = the unzoned cells connected to the outer air; unzoned pockets cut off by solids become 'trapped'
    w(f"{case}/system/topoSetDict", HDR.format(cls="dictionary", obj="topoSetDict") + """actions
(
    { name zoned; type cellSet; action new; source zoneToCell; zones (%s); }
    { name free; type cellSet; action new; source cellToCell; sets (zoned); }
    { name free; type cellSet; action invert; }
    { name fluid; type cellSet; action new; source regionToCell; set free; insidePoints (%s); nErode 0; }
    { name trapped; type cellSet; action new; source cellToCell; sets (free); }
    { name trapped; type cellSet; action subtract; source cellToCell; sets (fluid); }
    { name fluid; type cellZoneSet; action new; source setToCellZone; set fluid; }
    { name trapped; type cellZoneSet; action new; source setToCellZone; set trapped; }
);
""" % (" ".join(zones), v(LOC)))
    json.dump({"box": (lo, hi), "grow_m": grow, "h0": H0, "loc": LOC, "zones": zones, "np": np_}, open(f"{case}/mesh.json", "w"), indent=1)
    print("background", n, "cells", n[0] * n[1] * n[2])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], int(a[a.index("--np") + 1]) if "--np" in a else 2,
         float(a[a.index("--grow") + 1]) if "--grow" in a else 0.0)
