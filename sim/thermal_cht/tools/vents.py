#!/usr/bin/env python3
"""Air flow through every opening of the canopy, from a run's latest (or given) time.

    python3 tools/vents.py <runcase> [time]

Openings: the four cap slots (z 22.9 mm, inside the skin thickness, so only a slot's own air is cut) and every window
of the r4 tray floor (z 0.4 mm, mid-thickness of the 0.8 mm floor), found from the printed STL. OpenFOAM sampled cutting
planes (surfaceFieldValue, areaNormalIntegrate of U), normal +z: positive flow is upward, out through a cap slot or
in through a floor window. Writes <runcase>/vents.csv and prints the in, out and exchange totals.
"""
import csv
import glob
import os
import re
import subprocess
import sys

import numpy as np
import trimesh
from shapely.geometry import Polygon

ROOT = "/Users/paing/Documents/pursuit_drone/cad/concepts2/"


def openings():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * 4.6, sx * 6.6))
            y0, y1 = sorted((sy * 13.0, sy * 27.5))
            out.append(("cap_slot_%s%s" % ("p" if sx > 0 else "m", "py" if sy > 0 else "my"), 22.9, x0, x1, y0, y1))
    tray = trimesh.load(ROOT + "quatrefoil_r4/quatrefoil_r4_tray.stl")
    s = tray.section(plane_origin=[0, 0, 0.4], plane_normal=[0, 0, 1])
    loops = [Polygon(np.array(d)[:, :2]) for d in s.discrete if len(d) > 3]
    big = max(loops, key=lambda p: p.area)
    holes = sorted([p for p in loops if p is not big and big.contains(p.representative_point()) and p.area > 20],
                   key=lambda p: -p.area)
    for i, p in enumerate(holes):
        b = p.bounds
        out.append(("tray_window_%d" % i, 0.4, b[0], b[2], b[1], b[3]))
    return out


def main(case, time=None):
    ops = openings()
    if time is None:
        time = max((d for d in os.listdir(case) if re.fullmatch(r"\d+", d) and d != "0"), key=int)
    fos = []
    for n, z, x0, x1, y0, y1 in ops:
        fos.append("%s { type surfaceFieldValue; libs (fieldFunctionObjects); region fluid; fields (U); operation "
                   "areaNormalIntegrate; regionType sampledSurface; name %s; writeFields false; writeArea true; "
                   "sampledSurfaceDict { type cuttingPlane; planeType pointAndNormal; pointAndNormalDict { point (0 0 %g); "
                   "normal (0 0 1); } interpolate true; bounds (%g %g %g) (%g %g %g); } }"
                   % (n, n, z * 1e-3, x0 * 1e-3, y0 * 1e-3, (z - 0.2) * 1e-3, x1 * 1e-3, y1 * 1e-3, (z + 0.2) * 1e-3))
    open(os.path.join(case, "system", "ventsDict"), "w").write(
        "FoamFile { version 2.0; format ascii; class dictionary; object ventsDict; }\nfunctions\n{\n%s\n}\n" % "\n".join(fos))
    subprocess.run(["openfoam", "-c", "postProcess -dict system/ventsDict -region fluid -time %s -fields '(U)' > "
                    "log.vents 2>&1" % time], cwd=case)
    rows = []
    for n, z, x0, x1, y0, y1 in ops:
        fs = sorted(glob.glob(os.path.join(case, "postProcessing", "**", n, "**", "*.dat"), recursive=True), key=os.path.getmtime)
        if not fs:
            continue
        ls = [l for l in open(fs[-1]) if not l.startswith("#")]
        v = ls[-1].split()
        area, q = float(v[1]), float(v[2])
        rows.append({"opening": n, "area_mm2": round(area * 1e6, 1), "Q_cm3_s": round(q * 1e6, 2),
                     "mean_m_s": round(q / area, 3) if area > 0 else 0.0})
    with open(os.path.join(case, "vents.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    up = sum(r["Q_cm3_s"] for r in rows if r["Q_cm3_s"] > 0)
    dn = sum(r["Q_cm3_s"] for r in rows if r["Q_cm3_s"] < 0)
    for r in rows:
        print("%-18s area %7.1f mm2  flow %8.2f cm3/s (+ up)  mean %6.3f m/s" % (r["opening"], r["area_mm2"], r["Q_cm3_s"],
                                                                                 r["mean_m_s"]))
    cap = [r for r in rows if r["opening"].startswith("cap")]
    print("time %s: cap slots net %+.2f cm3/s; all openings up %.2f, down %.2f cm3/s" % (time, sum(r["Q_cm3_s"] for r in cap), up, dn))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
