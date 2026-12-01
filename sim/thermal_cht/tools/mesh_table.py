#!/usr/bin/env python3
"""Per-region checkMesh summary of <meshcase>/log.checkMesh (checkMesh -allRegions) to out/mesh_check.csv.

    python3 tools/mesh_table.py <meshcase> <out.csv>
"""
import csv
import json
import os
import re
import sys

case, out = sys.argv[1], sys.argv[2]
s = open(os.path.join(case, "log.checkMesh")).read()
regs = json.load(open(os.path.join(case, "regions.json")))
names = re.findall(r"Create mesh (\w+) for time = constant", s)
chunks = s.split("Checking topology...")[1:]
rows = []
for n, c in zip(names, chunks):
    def g(p):
        m = re.search(p, c)
        return m.group(1) if m else ""
    rows.append({"region": n, "cells": regs[n]["cells"], "disconnected_parts": g(r"Number of regions: (\d+)"),
                 "max_non_orthogonality_deg": round(float(g(r"Mesh non-orthogonality Max: ([\d.]+)")), 1),
                 "max_skewness": round(float(g(r"Max skewness = ([\d.]+)")), 2),
                 "max_aspect_ratio": round(float(g(r"Max aspect ratio = ([\d.]+)")), 1),
                 "failed_checks": len(re.findall(r"\*\*\*", c)), "result": "Mesh OK" if "Mesh OK" in c else "FAILED"})
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
print("total cells", sum(r["cells"] for r in rows), "failed checks", sum(r["failed_checks"] for r in rows))
