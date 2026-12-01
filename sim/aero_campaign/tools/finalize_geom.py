"""Finish the CFD geometry written by build_vehicle_geom.py: the canopy filled to its outer envelope (convex hull of
its body and diffuser), every part scaled from millimetres to metres, and parts.json for gen3d.py.

    python3 finalize_geom.py GEOMDIR

Levels are snappyHexMesh refinement levels on the 53.76 mm background: 6 = 0.84 mm, 7 = 0.42 mm. Thin printed walls
(the guards' 0.84 mm wall, 1.2 mm spokes and brackets) take level 7, so that at least two cells span them.
"""
import json
import os
import re
import sys

import numpy as np
from scipy.spatial import ConvexHull

PARTS = [  # name, file, level, group(s) for the forces
    ("frame", "frame.stl", (7, 7), None),
    ("feet", "feet.stl", (6, 6), "feet"),
    ("canopy", "canopy.stl", (6, 6), "canopy"),
    ("cell", "cell.stl", (6, 6), "canopy"),
    ("vision", "vision.stl", (6, 7), "vision"),
    ("camera", "camera.stl", (6, 7), "camera"),
    ("motors", "motors.stl", (6, 6), "motors"),
    ("boards", "boards.stl", (6, 6), "boards"),
]


def read_stl(path):
    """ASCII or binary STL -> {solid name: (n, 3, 3) array}."""
    raw = open(path, "rb").read()
    if not raw[:5].lower() == b"solid" or b"facet" not in raw[:400]:
        n = int(np.frombuffer(raw[80:84], dtype="<u4")[0])
        rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        tris = np.frombuffer(raw[84:84 + 50 * n], dtype=rec)["v"].astype(float)
        return {os.path.splitext(os.path.basename(path))[0]: tris}
    out, name, cur = {}, None, []
    for line in open(path):
        t = line.split()
        if not t:
            continue
        if t[0] == "solid":
            name = t[1] if len(t) > 1 else "solid"
            cur = []
        elif t[0] == "vertex":
            cur.append([float(t[1]), float(t[2]), float(t[3])])
        elif t[0] == "endsolid":
            out[name] = np.array(cur).reshape(-1, 3, 3)
    return out


def write_stl(path, solids, scale=1e-3):
    with open(path, "w") as f:
        for name, tris in solids.items():
            f.write("solid %s\n" % name)
            for t in tris * scale:
                n = np.cross(t[1] - t[0], t[2] - t[0])
                l = np.linalg.norm(n)
                n = n / l if l > 0 else n
                f.write("facet normal %.6e %.6e %.6e\n outer loop\n" % tuple(n))
                for p in t:
                    f.write("  vertex %.9e %.9e %.9e\n" % tuple(p))
                f.write(" endloop\nendfacet\n")
            f.write("endsolid %s\n" % name)


def hull(tris):
    pts = np.unique(tris.reshape(-1, 3).round(6), axis=0)
    h = ConvexHull(pts)
    c = pts.mean(axis=0)
    out = []
    for s in h.simplices:
        a, b, d = pts[s]
        if np.dot(np.cross(b - a, d - a), a - c) < 0:     # outward normal
            b, d = d, b
        out.append([a, b, d])
    return np.array(out), h.volume


def main(g):
    raw = read_stl(os.path.join(g, "canopy_raw.stl"))
    allt = np.concatenate(list(raw.values()))
    ht, vol = hull(allt)
    write_stl(os.path.join(g, "canopy_mm.stl"), {"canopy": ht}, scale=1.0)
    parts = []
    for name, fname, lev, grp in PARTS:
        src = os.path.join(g, "canopy_mm.stl" if name == "canopy" else fname)
        sol = read_stl(src)
        if name == "frame":
            # two open surfaces that together close the frame: the four guard rings (level 7 and a level-7 band, so
            # that the 0.84 mm wall has two or more cells across it) and the rest (core plate, spokes and pods)
            ducts = {k: v for k, v in sol.items() if k.startswith("duct")}
            body = {k: v for k, v in sol.items() if not k.startswith("duct")}
            write_stl(os.path.join(g, "m_ducts.stl"), ducts)
            write_stl(os.path.join(g, "m_frame.stl"), body)
            parts.append(dict(name="ducts", file="m_ducts.stl", level=[7, 7], group="frame",
                              regions={k: dict(groups=["frame", "ducts", k], level=[7, 7]) for k in ducts}))
            parts.append(dict(name="frame", file="m_frame.stl", level=[6, 7], group="frame",
                              regions={k: dict(groups=["frame", k] + (["spokes"] if k.startswith("spokes") else []),
                                               level=[6, 7]) for k in body}))
        else:
            merged = {name: np.concatenate(list(sol.values()))}
            write_stl(os.path.join(g, "m_" + fname), merged)
            parts.append(dict(name=name, file="m_" + fname, level=list(lev), group=grp))
    json.dump(parts, open(os.path.join(g, "parts.json"), "w"), indent=1)
    info = json.load(open(os.path.join(g, "build_info.json")))
    info["canopy_hull_volume_mm3"] = round(vol, 1)
    json.dump(info, open(os.path.join(g, "build_info.json"), "w"), indent=1)
    print("parts", [p["name"] for p in parts], "canopy hull %.0f mm3" % vol)


if __name__ == "__main__":
    main(sys.argv[1])
