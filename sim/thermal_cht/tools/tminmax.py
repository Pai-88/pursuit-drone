#!/usr/bin/env python3
"""Min and max temperature per region at the last complete iteration of a solver log (C).

    python3 tools/tminmax.py <runcase>/log.solver
"""
import re
import sys

s = open(sys.argv[1]).read()
its = s.split("\nTime = ")
last = its[-2] if len(its) > 2 else its[-1]
n = last.split("\n", 1)[0]
out = {}
for m in re.finditer(r"Solving for (?:solid|fluid) region (\w+)(.*?)Min/max T:([\d.e+-]+) ([\d.e+-]+)", last, re.S):
    out[m.group(1)] = (float(m.group(3)) - 273.15, float(m.group(4)) - 273.15)
print("iteration", n, " ".join("%s %.1f/%.1f" % (k, a, b) for k, (a, b) in out.items()))
