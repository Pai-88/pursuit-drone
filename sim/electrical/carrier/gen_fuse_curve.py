#!/usr/bin/env python3
"""PURSUIT-1 carrier: writes the fuse time-current curves as behavioural sources for ngspice and LTspice.

Points are the average time-current curves of the JDT JFC2410TS datasheet (revision 11/05/25, page 4), taken from the
vector artwork and calibrated on its printed grid. Each source integrates 1 / t(I), so the fuse opens when V(d) reaches 1.
Below the lowest current on the curve (about 100 s) the rate is zero: the sheet gives no opening time there.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURVES = json.load(open(os.path.join(HERE, "net", "fuse_curves.json")))


def table(pts):
    xy = [(-3.0, 12.0), (math.log10(pts[0][0]) - 0.0005, 12.0)]
    for i, t in pts:
        xy.append((math.log10(i), math.log10(t)))
    return ", ".join(f"{x:.5f}, {y:.5f}" for x, y in xy)


def source(name, node, branch, tab, fn):
    arg = f"log10(max(abs(I({branch})), 0.001))"
    return f"B{name} 0 {node} I = V(shc) * pow(10, -{fn}({arg}, {tab}))\nC{name} {node} 0 1\nR{name} {node} 0 1e15\n"


for prog, fn in (("ng", "pwl"), ("lt", "table")):
    out = ["* fuse time-current curves, 20 A and 25 A, from the JDT JFC2410TS sheet rev 11/05/25 (spec, average curve)\n"]
    for rating, key in (("20", "20A"), ("25", "25A")):
        out.append(source(f"d{rating}", f"d{rating}", "Vif1", table(CURVES[key]), fn))
    with open(os.path.join(HERE, "net", f"fuse_{prog}.inc"), "w") as f:
        f.write("".join(out))
print("wrote net/fuse_ng.inc and net/fuse_lt.inc")
