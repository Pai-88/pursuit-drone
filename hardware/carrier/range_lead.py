#!/usr/bin/env python3
"""PURSUIT-1 carrier board: length of the range-sensor lead through the Quatrefoil r2 frame.

    range_lead.py [report.md]

Plan path: shortest route from each wire pad to the far edge of the sensor's back face, around the duct walls, the flow-sensor
cradle and the tray screw bosses, with 0.6 mm kept for the wire. Added: the climb from the board to the top of the sensor,
and 5 mm of slack. Frame constants are read from cad/concepts2/quatrefoil_r2/build/r2_layout.py. Limit 80 mm.
"""
import heapq
import math
import os
import re
import sys

from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

LAYOUT = os.path.join(HERE, "..", "..", "cad", "concepts2", "quatrefoil_r2", "build", "r2_layout.py")
LIMIT, SLACK = 80.0, 5.0


def constant(text, name):
    for line in text.splitlines():
        m = re.match(r"\s*(.*?)\s*=\s*(.*?)(?:#.*)?$", line)
        if m and name in [x.strip() for x in m[1].split(",")]:
            return float([x.strip() for x in m[2].split(",")][[x.strip() for x in m[1].split(",")].index(name)])
    raise SystemExit(f"{name} not found in r2_layout.py")


def main():
    t = open(LAYOUT).read()
    rw, tx, ty, tz = (constant(t, k) for k in ("RW", "TOF_X", "TOF_Y", "TOF_Z"))
    s = 114.0 / 2 / math.sqrt(2)
    obs = [Point(a * s, b * s).buffer(rw + 0.15 + 0.6, 48) for a in (-1, 1) for b in (-1, 1)]
    obs.append(box(16.4 - 0.6, -7.4 - 0.6, 53.9 + 0.6, 7.4 + 0.6))
    obs += [Point(a * 19.6, b * 19.6).buffer(2.0 + 0.6, 16) for a in (-1, 1) for b in (-1, 1)]
    obs = unary_union(obs)
    inner = obs.buffer(-0.02)
    corners = [c for g in (obs.geoms if hasattr(obs, "geoms") else [obs]) for c in list(g.exterior.coords)[::2]
               if 5 < c[0] < 75 and -60 < c[1] < 5]

    def path(a, b):
        v = [a, b] + corners
        dist = [math.inf] * len(v)
        dist[0] = 0.0
        q = [(0.0, 0)]
        while q:
            d, i = heapq.heappop(q)
            if d > dist[i]:
                continue
            if i == 1:
                return d
            for j in range(len(v)):
                l = math.dist(v[i], v[j])
                if j == i or d + l >= dist[j] or l > 60:
                    continue
                if LineString([v[i], v[j]]).intersects(inner):
                    continue
                dist[j] = d + l
                heapq.heappush(q, (dist[j], j))
        raise SystemExit("no route")

    rise = (tz + 6.0) - 3.3
    rows = []
    for ref in ("WP11", "WP12", "WP13", "WP14"):
        name, x, y, *_ = D.WIRE_PADS[ref]
        plan = max(path((x, -y), (tx - 0.9, ty + dy)) for dy in (-7.0, 7.0))
        rows.append((ref, name, x, y, plan, plan + rise + SLACK))
    worst = max(r[5] for r in rows)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w") as f:
            f.write("# Range-sensor lead through the Quatrefoil r2 frame (calc)\n\n"
                    f"Limit {LIMIT:.0f} mm. Climb {rise:.1f} mm, slack {SLACK:.0f} mm, to the far edge of the sensor back face.\n\n")
            f.write("| Pad | Name | X | Y | Plan mm | Lead mm |\n|---|---|---|---|---|---|\n")
            for r in rows:
                f.write(f"| {r[0]} | {r[1]} | {r[2]:.2f} | {r[3]:.2f} | {r[4]:.1f} | {r[5]:.1f} |\n")
            f.write(f"\nLongest lead {worst:.1f} mm.\n")
    print(f"RESULT: longest lead {worst:.1f} mm against {LIMIT:.0f} mm")
    return 0 if worst <= LIMIT else 1


if __name__ == "__main__":
    sys.exit(main())
