"""gen3d.py specs for the open-rotor rotorDisk cases (static, hover boundary conditions of gen3d.py).

    python3 make_specs.py NAME PROP RPM LEVEL [key=value ...]     -> specs/NAME.json (case in cases/NAME)

Mesh family, all lengths in rotor radii R (so every prop gets the same cell counts):
  domain       x, y in [-6R, 6R], z in [-12R, 6R] (rotor at the origin, axis +z, wake to -z, outlet zmin);
               base cell R/2 (24 x 24 x 36 blocks), z = 0 a face plane at every level
  far box      level 1 (R/4): x, y in [-3R, 3R], z in [-11R, 3R]
  wake         level 2 (R/8): cylinder r 1.5R, z -8R to 0.6R
  near         level LEVEL-1: cylinder r 1.25R, z -0.8R to 0.3R
  disk region  level LEVEL (h = R / 2^(LEVEL+1)): cylinder r 1.15R, z -3.5h to 2.5h
  rotor zone   gen3d.py convention: two cell layers, z -h to h (rotorDisk loads the upper one, the cells whose +z
               face is on the zone boundary); "dn" slab z -2h to -h, "up" slab h to 2h
LEVEL 3, 4, 5: disk-region cell R/16, R/32, R/64.

keys: spin=+1|-1, tip_B=<B>, frame=inflow|blade, cw=mirror|stock, iters=<n>, write_every=<n>, mesh_from=<case>,
      init_from=<case> (initial fields mapped from that case's last time), blade=<blade json> (default
      blades/PROP_RPM.json)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from props import PROPS  # noqa: E402


def spec(name, prop, rpm, level, spin=1, tip_B=1.0, frame="inflow", cw="mirror", iters=1500, write_every=100,
         mesh_from=None, blade=None, init_from=None):
    P = PROPS[prop]
    R = P["R"]
    b = R / 2
    h = b / 2 ** level
    cyl = lambda r, z0, z1, lev: {"type": "cylinder", "p1": [0, 0, z0], "p2": [0, 0, z1], "radius": r, "level": lev}
    s = {
        "case": os.path.join(ROOT, "cases", name),
        "geom": os.path.join(ROOT, "geom_none"),
        "domain": {"min": [-12 * b, -12 * b, -24 * b], "max": [12 * b, 12 * b, 12 * b]},
        "base": b,
        "location": [4.37 * R, 3.91 * R, 3.13 * R],
        "cofr": [0, 0, 0],
        "ranks": 1,
        "iters": iters,
        "write_every": write_every,
        "write": "ascii",
        "rotors": [{"name": "r1", "centre": [0, 0, 0], "axis": [0, 0, 1], "spin": spin}],
        "disk": {"thickness": 2 * h, "hub": P["hub"] * R, "R": R},
        "flow": {"type": "hover"},
        "walls": {},
        "outlet": "zmin",
        "regions": [
            {"type": "box", "min": [-3 * R, -3 * R, -11 * R], "max": [3 * R, 3 * R, 3 * R], "level": 1},
            cyl(1.5 * R, -8 * R, 0.6 * R, 2),
            cyl(1.25 * R, -0.8 * R, 0.3 * R, level - 1),
            cyl(1.15 * R, -3.5 * h, 2.5 * h, level),
        ],
        "relax_U": 0.3,                      # removes rotorDisk's period-2 oscillation (RESULTS.md)
        "rotor_model": "rotorDisk",
        "rotordisk": {"blade": blade or os.path.join(ROOT, "blades", "%s_%d.json" % (prop, round(rpm))),
                      "rpm": rpm, "frame": frame, "tip_B": tip_B, "cw": cw, "rhoRef": 1.2},
        "rotor_test": {"prop": prop, "rpm": rpm, "level": level, "h": h, "R": R},
    }
    bj = json.load(open(s["rotordisk"]["blade"]))
    s["init_downwash"] = round(bj["inflow_for_Re"], 3)          # initial slipstream speed, m/s (calc, blade file)
    if mesh_from:
        s["mesh_from"] = os.path.join(ROOT, "cases", mesh_from)
    if init_from:
        s["init_from"] = os.path.join(ROOT, "cases", init_from)
    os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
    fn = os.path.join(ROOT, "specs", name + ".json")
    json.dump(s, open(fn, "w"), indent=1)
    return fn


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = {}
    for x in a[4:]:
        k, v = x.split("=", 1)
        kw[k] = v if k in ("frame", "cw", "mesh_from", "blade", "init_from") else (int(v) if k in ("spin", "iters", "write_every")
                                                                      else float(v))
    print(spec(a[0], a[1], float(a[2]), int(a[3]), **kw))
