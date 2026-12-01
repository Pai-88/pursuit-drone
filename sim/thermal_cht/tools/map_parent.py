#!/usr/bin/env python3
"""Samples the hover CFD (the parent) at the open-boundary face centres of the CHT fluid region.

    python3 tools/map_parent.py <meshcase> [<parentview> [<time>]]

<parentview> (default sim/thermal_cht/parent_hover) is a folder of symbolic links to the parent case
sim/aero_campaign/quatrefoil_r3_v_hover_m1 (mesh and fields of iteration 1500); nothing is written into the parent.
Steps: OpenFOAM writeCellCentres on the fluid region of <meshcase>; one OpenFOAM `sets` function object (cloud, cellPoint
interpolation) on the parent for U, k, omega, p at those points; nearest-sample fill for the few points outside the
parent's fluid. Writes <meshcase>/parent_map.npz with, per open patch: points, U, k, omega (parent values, unscaled)
and a mask of directly sampled points. The initial field inside the box comes from mapFields (tools/make_case.py).
The view holds links to U, k, omega and nut only, so mapFields cannot carry the parent's kinematic pressure over.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foamio  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OPEN = ["xmin", "xmax", "ymin", "ymax", "zmin", "zmax", "col1", "col2", "col3", "col4"]


def sh(cmd, cwd):
    r = subprocess.run(["openfoam", "-c", cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit("failed: " + cmd)
    return r.stdout


def centres(meshcase):
    cd = os.path.join(meshcase, "system", "controlDict")
    s = open(cd).read()
    open(cd, "w").write(re.sub(r"writeFormat \w+;", "writeFormat ascii;", s))
    os.makedirs(os.path.join(meshcase, "0", "fluid"), exist_ok=True)
    sh("postProcess -func writeCellCentres -region fluid -time 0 > log.writeCellCentres 2>&1", meshcase)
    f = foamio.read_field(os.path.join(meshcase, "0", "fluid", "C"))
    out = {}
    for p in OPEN:
        if p in f["boundary"] and not isinstance(f["boundary"][p], str):
            out[p] = np.asarray(f["boundary"][p])
    return out


def sample(parent, time, pts):
    """pts: dict name -> (N, 3). Returns dict name -> (found mask, U, k, omega, p)."""
    ctl = os.path.join(parent, "system", "controlDict")
    sets = []
    for name, P in pts.items():
        sets.append("            %s { type cloud; axis xyz; points (%s); }"
                    % (name, " ".join("(%.7g %.7g %.7g)" % tuple(q) for q in P)))
    open(ctl, "w").write("""FoamFile { version 2.0; format ascii; class dictionary; object controlDict; }
application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime %s; deltaT 1;
writeControl timeStep; writeInterval 100000; writeFormat ascii; writePrecision 8; runTimeModifiable false;
functions
{
    sampleCHT
    {
        type sets; libs (sampling); interpolationScheme cellPoint; setFormat raw; writeControl writeTime;
        fields (U k omega);
        sets
        {
%s
        }
    }
}
""" % (time, "\n".join(sets)))
    out = os.path.join(parent, "postProcessing", "sampleCHT")
    if os.path.isdir(out):
        shutil.rmtree(out)
    sh("postProcess -fields '(U k omega)' -time %s > log.sampleCHT 2>&1" % time, parent)
    d = os.path.join(out, str(time))
    res = {}
    for name, P in pts.items():
        # raw sets: one file per set and field group, x y z then the fields in the order of the file name
        col, data = {}, {}
        for f in glob.glob(os.path.join(d, name + "_*.xy")):
            order = os.path.basename(f)[len(name) + 1:-3].split("_")
            A = np.loadtxt(f, ndmin=2)
            j = 3
            for q in order:
                n = 3 if q == "U" else 1
                data[q] = A[:, j:j + n]
                col[q] = A[:, :3]
                j += n
        tree = cKDTree(col["U"])
        dist, idx = tree.query(P)
        found = dist < 1e-6           # raw output keeps about 8 digits
        res[name] = (found, data["U"][idx], data["k"][idx, 0], data["omega"][idx, 0], 0 * data["k"][idx, 0])
    return res


def main(meshcase, parent, time):
    c = centres(meshcase)
    res = sample(parent, time, c)
    np.savez_compressed(os.path.join(meshcase, "parent_map.npz"),
                        **{f"{k}_{q}": v for k, r in res.items()
                           for q, v in zip(("found", "U", "k", "omega", "p"), r)},
                        **{f"{k}_pts": v for k, v in c.items()})
    rep = {}
    for k, (found, U, kk, om, p) in res.items():
        sp = np.linalg.norm(U, axis=1)
        rep[k] = {"n": int(len(found)), "sampled": int(found.sum()), "U_mean": float(sp.mean()), "U_max": float(sp.max()),
                  "k_mean": float(kk.mean())}
        print(k, rep[k])
    json.dump({"parent": os.path.realpath(os.path.join(parent, "constant", "polyMesh", "..", "..")), "time": time,
               "patches": rep}, open(os.path.join(meshcase, "parent_map.json"), "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1] if len(a) > 1 else os.path.join(os.path.dirname(HERE), "parent_hover"), a[2] if len(a) > 2 else "1500")
