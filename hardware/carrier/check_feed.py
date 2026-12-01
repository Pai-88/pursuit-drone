#!/usr/bin/env python3
"""PURSUIT-1 carrier board: the MaixCAM feed copper, from the finished board.

    check_feed.py <copper.json from copper_extract.py> <report.md>

1. 5 V resistance WP7 to F4, the F4 bridge, F4 to Q10 drain, and Q10 source to J6 pin 2, 35 um copper at 20 C: 10 mOhm or less.
2. Width: the same copper with 0.25 mm taken off every edge must still join the same pads, so no part of the path is under 0.5 mm.
   The Q12 sense line and the test pad stub are narrower, and carry under 1 mA. They are not on the path.
3. Reported, not limited: the ground from J6 pin 1 to BAT-, and Q11's emitter tap under F4.
Exit 0 only if 1 and 2 pass.
"""
import json
import sys

from shapely.geometry import Point

import copper_solve as C

LIMIT, WIDTH = 10.0e-3, 0.5
HOPS = [("/5V_IN", "WP7.1", "F4.1"), ("/5V_F4", "F4.2", "Q10.3"), ("/5V_CAM", "Q10.2", "J6.2")]
BRIDGE_GAP = 0.85        # mm between the F4 pads


def solve(d, grid, net, a, b):
    n = C.Net(d, net, grid, 35e-6, [a, b])
    v = n.solve({a: 1.0, b: -1.0})[2]
    return abs(v[n.tnode(a)] - v[n.tnode(b)])


def wide_enough(d, net, a, b, w):
    """Is a joined to b through copper at least w wide? Vias join the layers where the eroded copper reaches their barrel pad."""
    parts = []
    for s in "FB":
        g = C.geom(d["copper"][s].get(net, [])).buffer(-(w / 2 - 0.001))
        parts += [(s, p) for p in getattr(g, "geoms", [g]) if not p.is_empty]
    parent = list(range(len(parts)))

    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for v in d["vias"]:
        if v["net"] == net:
            hit = [i for i, (_s, p) in enumerate(parts) if p.distance(Point(v["at"])) <= 0.35]
            for i in hit[1:]:
                parent[find(i)] = find(hit[0])
    for k, p in d["pads"].items():      # a plated pad joins the layers too
        if p["net"] == net and p["th"]:
            hit = [i for i, (_s, q) in enumerate(parts) if q.distance(Point(p["at"])) <= 0.3]
            for i in hit[1:]:
                parent[find(i)] = find(hit[0])
    ends = []
    for k in (a, b):
        g = C.geom([x for ps in d["pads"][k]["shape"].values() for x in ps])
        ends.append({find(i) for i, (s, p) in enumerate(parts) if s in d["pads"][k]["shape"] and p.intersects(g)})
    return bool(ends[0] & ends[1])


def main():
    d = json.load(open(sys.argv[1]))
    grid = C.Grid(C.geom(d["outline"]).bounds, 0.1)
    rows, total, fail = [], 0.0, 0
    for net, a, b in HOPS:
        r = solve(d, grid, net, a, b)
        total += r
        ok = wide_enough(d, net, a, b, WIDTH)
        fail += not ok
        rows.append((f"{net[1:]}, {a} to {b}", f"{r * 1e3:.2f} mOhm", f"{WIDTH} mm copper all the way: {'yes' if ok else 'NO'}"))
    w = [b["w"] for b in d["bridges"] if b["ref"] == "F4"]
    wb = min(w) if w else 0.0
    r = C.RHO * BRIDGE_GAP / (wb * 35e-6) if wb else 1.0
    total += r
    ok = wb >= WIDTH
    fail += not ok
    rows.append(("F4 bridge, between its pads", f"{r * 1e3:.2f} mOhm", f"{wb} mm wide: {'yes' if ok else 'NO'}"))
    ok = total <= LIMIT
    fail += not ok
    rows.append(("5 V feed copper in all", f"{total * 1e3:.2f} mOhm", f"limit {LIMIT * 1e3:.0f} mOhm: {'PASS' if ok else 'FAIL'}"))
    rows.append(("GND, J6.1 to WP4.1 (BAT-)", f"{solve(d, grid, 'GND', 'J6.1', 'WP4.1') * 1e3:.2f} mOhm", "reported, not in the limit"))
    n = C.Net(d, "/5V_IN", grid, 35e-6, ["WP7.1", "F4.1", "Q11.2", "F3.1", "F5.1"])
    for cam in (0.46, 0.0):
        v = n.solve({"WP7.1": cam + 0.76, "F4.1": -cam, "F3.1": -0.70, "F5.1": -0.06})[2]
        rows.append((f"Q11 emitter under F4 pad 1, MaixCAM {cam} A, XIAO 0.70 A, flow 0.06 A", f"{(v[n.tnode('F4.1')] - v[n.tnode('Q11.2')]) * 1e3:.1f} mV", "reported"))
    with open(sys.argv[2], "w") as f:
        f.write("# MaixCAM feed copper\n\nCalculated from the board file, 35 um copper at 20 C. Nothing is measured.\n\n| Path | Value | Note |\n|---|---|---|\n")
        f.writelines("| " + " | ".join(r) + " |\n" for r in rows)
    print(f"RESULT: {'PASS' if not fail else 'FAIL'}, {total * 1e3:.2f} mOhm of 5 V copper against {LIMIT * 1e3:.0f}, {WIDTH} mm or wider")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
