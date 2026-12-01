"""Input adapter for a body concept: one watertight CFD STL to the part files gen3d.py reads, with the mesh settings of
v_hover_m1.

    python3 concept_geom.py <name> [--stl PATH]

Reads (never writes) cad/concepts2/<name>/<name>_cfd.stl, else cad/concepts/<name>/<name>_cfd.stl: millimetres, x forward,
y left, z up, bed face at z = 0, canopy filled. Writes geom/concepts/<name>/: m_ducts.stl, m_frame.stl, m_canopy.stl
(metres), the motor and foot ghosts of the baseline (same axes and foot centres), parts.json, build_info.json.
Stops without writing parts.json if the surface is not closed, is not one shell, faces inward, is not on the bed face,
or crosses a rotor's force layer.

Regions by distance d from each motor axis: spokes (d < throat radius - 0.3 mm, at or below the lip top), guard ring
(d up to the lip nose, at or below the lip top), the rest core, and above z 16 mm behind the camera cheeks, canopy.
Levels as v_hover_m1: rings 7 7, frame 6 7, canopy, feet and motors 6 6.
"""
import argparse
import json
import math
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, HERE)
from finalize_geom import read_stl, write_stl  # noqa: E402

R_M, Z_P, R, HUB, T_DISK = 57.0, 11.6, 25.4, 3.048, 1.68      # mm, as specs.py
RI, R_NOSE, Z_TOP = 26.25, 29.55, 15.1                        # throat radius, lip nose radius, lip top
Z_CANOPY, X_CHEEK = 16.0, 24.5
ROTORS = {"1": 225.0, "2": 315.0, "3": 135.0, "4": 45.0}      # numbered as specs.py


def locate(name, stl):
    if stl:
        return os.path.abspath(stl)
    for d in ("concepts2", "concepts"):
        p = os.path.join(REPO, "cad", d, name, name + "_cfd.stl")
        if os.path.exists(p):
            return p
    sys.exit("no %s_cfd.stl in cad/concepts2 or cad/concepts" % name)


def closed_surface(t):
    """Edge, orientation, shell and volume checks on a triangle array (n, 3, 3), in mm."""
    key = np.round(t.reshape(-1, 3) / 1e-4).astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    deg = int(((tri[:, 0] == tri[:, 1]) | (tri[:, 1] == tri[:, 2]) | (tri[:, 0] == tri[:, 2])).sum())
    e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    _, cu = np.unique(np.sort(e, 1), axis=0, return_counts=True)
    _, cd = np.unique(e, axis=0, return_counts=True)
    parent = np.arange(len(u))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in np.unique(np.sort(e, 1), axis=0):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    shells = len({find(i) for i in range(len(u))})
    vol = float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)
    return dict(triangles=len(t), degenerate=deg, open_or_nonmanifold_edges=int((cu != 2).sum()),
                misoriented_edges=int((cd > 1).sum()), shells=shells, volume_mm3=round(vol, 1),
                area_mm2=round(float(0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()), 1),
                bbox_mm=[[round(float(x), 3) for x in t.reshape(-1, 3).min(0)],
                         [round(float(x), 3) for x in t.reshape(-1, 3).max(0)]])


def disk_intrusions(t):
    """Triangles with any of 10 sample points inside a rotor's force layer (hub to tip, blade plane +- half thickness)."""
    w = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3],
                  [2 / 3, 1 / 6, 1 / 6], [1 / 6, 2 / 3, 1 / 6], [1 / 6, 1 / 6, 2 / 3]])
    p = np.einsum("ij,kjl->kil", w, t)
    n = 0
    for ang in ROTORS.values():
        cx, cy = R_M * math.cos(math.radians(ang)), R_M * math.sin(math.radians(ang))
        d = np.hypot(p[..., 0] - cx, p[..., 1] - cy)
        n += int(((d > HUB) & (d < R) & (np.abs(p[..., 2] - Z_P) < T_DISK / 2)).any(axis=1).sum())
    return n


def split(t):
    c = t.mean(axis=1)
    label = np.full(len(t), "core", dtype=object)
    label[(c[:, 2] > Z_CANOPY) & (c[:, 0] < X_CHEEK)] = "canopy"
    for i, ang in ROTORS.items():
        cx, cy = R_M * math.cos(math.radians(ang)), R_M * math.sin(math.radians(ang))
        d = np.hypot(c[:, 0] - cx, c[:, 1] - cy)
        low = c[:, 2] <= Z_TOP + 0.05
        label[low & (d <= R_NOSE + 0.1)] = "duct" + i
        label[low & (d < RI - 0.3)] = "spokes" + i
    return {k: t[label == k] for k in sorted(set(label))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--stl")
    ap.add_argument("--no-feet", action="store_true", help="the body has no landing legs: leave out the baseline foot ghosts")
    a = ap.parse_args()
    src = locate(a.name, a.stl)
    sol = read_stl(src)
    t = np.concatenate([np.asarray(v, float) for v in sol.values()])
    chk = closed_surface(t)
    chk["force_layer_intrusions"] = disk_intrusions(t)
    z0 = chk["bbox_mm"][0][2]
    bad = [k for k in ("degenerate", "open_or_nonmanifold_edges", "misoriented_edges", "force_layer_intrusions") if chk[k]]
    if chk["shells"] != 1:
        bad.append("shells")
    if chk["volume_mm3"] <= 0:
        bad.append("inward normals")
    if abs(z0) > 0.05:
        bad.append("bed face not at z = 0 (lowest z %.3f mm)" % z0)
    print(json.dumps(chk))
    if bad:
        sys.exit("REFUSED %s: %s" % (a.name, ", ".join(bad)))
    out = os.path.join(ROOT, "geom", "concepts", a.name)
    os.makedirs(out, exist_ok=True)
    reg = split(t)
    missing = [k for i in ROTORS for k in ("duct" + i, "spokes" + i) if k not in reg] + ([] if "core" in reg else ["core"])
    if missing:
        sys.exit("REFUSED %s: no faces in region %s" % (a.name, ", ".join(missing)))
    ducts = {k: v for k, v in reg.items() if k.startswith("duct")}
    body = {k: v for k, v in reg.items() if k == "core" or k.startswith("spokes")}
    write_stl(os.path.join(out, "m_ducts.stl"), ducts)
    write_stl(os.path.join(out, "m_frame.stl"), body)
    parts = [dict(name="ducts", file="m_ducts.stl", level=[7, 7], group="frame",
                  regions={k: dict(groups=["frame", "ducts", k], level=[7, 7]) for k in ducts}),
             dict(name="frame", file="m_frame.stl", level=[6, 7], group="frame",
                  regions={k: dict(groups=["frame", k] + (["spokes"] if k.startswith("spokes") else []), level=[6, 7])
                           for k in body})]
    if "canopy" in reg:
        write_stl(os.path.join(out, "m_canopy.stl"), {"canopy": reg["canopy"]})
        parts.append(dict(name="canopy", file="m_canopy.stl", level=[6, 6], group="canopy"))
    base = os.path.join(ROOT, "geom", "vehicle")
    for n in (("motors",) if a.no_feet else ("feet", "motors")):
        shutil.copy(os.path.join(base, "m_%s.stl" % n), os.path.join(out, "m_%s.stl" % n))
        parts.append(dict(name=n, file="m_%s.stl" % n, level=[6, 6], group=n))
    json.dump(parts, open(os.path.join(out, "parts.json"), "w"), indent=1)
    info = dict(source=os.path.relpath(src, REPO), source_mtime=time.ctime(os.path.getmtime(src)), checks=chk,
                region_triangles={k: len(v) for k, v in reg.items()},
                ghosts=("motors of geom/vehicle, no feet" if a.no_feet else "motors and feet of geom/vehicle (final frame B export): same motor axes, foot centres at +-21.2 mm"))
    json.dump(info, open(os.path.join(out, "build_info.json"), "w"), indent=1)
    print("CONCEPT_GEOM_DONE", out, info["region_triangles"])


if __name__ == "__main__":
    main()
