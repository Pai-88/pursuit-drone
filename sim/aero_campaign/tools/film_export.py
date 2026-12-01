"""Film coefficients per patch for the thermal study, from a solved 3D case (gen3d.py's passive temperature).

    python3 film_export.py <case>

Reads <case>/postProcessing/film/film.dat (written at the last iteration by the case's film function object) and the
patch groups in <case>/constant/polyMesh/boundary; writes
    data/film_<case>.csv          one row per wall patch of the aircraft: area, heat flow at 30 K, h
    data/film_<case>_groups.csv   one row per part group: area and area-weighted h
    data/film_<case>.json         both, with the conditions they hold for
Method (gen3d.py): the converged flow is frozen and a passive temperature is carried over its last iterations with
D = nu / Pr + nut / Prt (Pr 0.71, Prt 0.85; nut from the Spalding wall function at the walls); every wall of the
aircraft is held at room + 30 K and the incoming air at room; h = q / 30 K, face by face (field hFilm) and per patch.
All results are simulation (sim); the wall temperature and the air properties are set values (spec).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")

PART_NOTE = {
    "ducts": "guard rings (lip ducts), one patch per rotor",
    "frame": "frame: core plate and keel, spokes and motor pods",
    "feet": "the four feet with their foam pads",
    "canopy": "canopy outer surface (the shell filled to its envelope)",
    "cell": "18650 cell with holder caps, where it shows outside the canopy envelope",
    "vision": "tail fin, vision tray and MaixCAM Lite",
    "camera": "camera adapter, GC4653 module and the front range sensor",
    "motors": "motor bells and hubs",
    "boards": "flight board (AIO) in the channel under the cell, XIAO and flow sensor under the plate",
}


def patch_groups(case):
    s = open(os.path.join(ROOT, case, "constant", "polyMesh", "boundary"), "rb").read().decode("latin-1")
    out = {}
    for name, body in re.findall(r"\n\s*([A-Za-z0-9_]+)\s*\n\s*\{([^}]*)\}", s):
        g = re.search(r"inGroups\s+(?:\d+)?\s*\(([^)]*)\)", body)
        out[name] = g.group(1).split() if g else []
    return out


def main(case):
    rows = []
    hdr = open(os.path.join(ROOT, case, "postProcessing", "film", "film.dat")).readline().strip()
    it = re.search(r"iteration\s+(\S+)", hdr)
    dT = float(re.search(r"dT\s+([\d.eE+-]+)", hdr).group(1))
    groups = patch_groups(case)
    for line in open(os.path.join(ROOT, case, "postProcessing", "film", "film.dat")):
        if line.startswith("#") or not line.strip():
            continue
        name, area, heat, h = line.split()
        g = [x for x in groups.get(name, []) if x not in ("body", "wall")]
        part = name.split("_")[0]
        rows.append(dict(patch=name, part=part, groups=" ".join(g), area_mm2=float(area) * 1e6,
                         heat_W_at_30K=float(heat) * 30.0 / dT, h_W_per_m2K=float(h)))
    agg = {}
    for r in rows:
        for g in set([r["part"]] + r["groups"].split()):
            a = agg.setdefault(g, [0.0, 0.0])
            a[0] += r["area_mm2"]
            a[1] += r["h_W_per_m2K"] * r["area_mm2"]
    grows = [dict(group=g, area_mm2=a, h_area_weighted_W_per_m2K=(q / a if a else 0.0), note=PART_NOTE.get(g, ""))
             for g, (a, q) in sorted(agg.items())]
    cj = json.load(open(os.path.join(ROOT, case, "case.json")))
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "film_%s.csv" % case), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(DATA, "film_%s_groups.csv" % case), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(grows[0]))
        w.writeheader()
        w.writerows(grows)
    flow = cj.get("flow", {})
    meta = dict(case=case, iteration=it.group(1) if it else None,
                condition=("hover" if flow.get("type") == "hover" else
                           "forward flight %.1f m/s, %g deg nose down" % (flow.get("V", 0), flow.get("theta_deg", 0))),
                walls=cj.get("walls"), disk_thrust_N_per_rotor=cj["rotors"][0]["thrust"],
                wall_temperature="room + 30 K on every wall of the aircraft (spec); incoming air at room; floor and room "
                                 "walls adiabatic", air=dict(rho=cj.get("rho"), nu=cj.get("nu"), cp=1005.0, Pr=0.71, Prt=0.85),
                method=("passive temperature on the converged RANS flow (k-omega SST, Spalding wall function), solved over "
                        "the last %d iterations; h = q / 30 K" % cj.get("film", {}).get("window", 0)),
                face_by_face="field hFilm on the wall patches of the last time folder of the case (W/(m2 K))",
                patches=rows, groups=grows)
    json.dump(meta, open(os.path.join(DATA, "film_%s.json" % case), "w"), indent=1)
    for g in grows:
        print("%-10s area %9.0f mm2  h %6.1f W/(m2 K)  %s" % (g["group"], g["area_mm2"], g["h_area_weighted_W_per_m2K"],
                                                          g["note"]))


if __name__ == "__main__":
    main(sys.argv[1])
