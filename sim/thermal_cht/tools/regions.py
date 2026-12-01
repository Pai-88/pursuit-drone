#!/usr/bin/env python3
"""Lists the regions splitMeshRegions wrote, drops empty ones, writes constant/regionProperties and regions.json.

    python3 tools/regions.py <meshcase>
"""
import json
import os
import re
import shutil
import sys


def ncells(poly):
    s = open(os.path.join(poly, "owner"), "rb").read(4000).decode("latin-1")
    m = re.search(r"nCells:\s*(\d+)", s)
    return int(m.group(1)) if m else -1


def patches(poly):
    s = open(os.path.join(poly, "boundary"), "rb").read().decode("latin-1")
    body = s[s.rfind("\n(") + 2: s.rfind(")")]
    out = []
    for m in re.finditer(r"\n\s*([A-Za-z0-9_]+)\s*\n\s*\{(.*?)\}", body, re.S):
        name, txt = m.group(1), m.group(2)
        g = lambda k: (re.search(k + r"\s+([^;]+);", txt).group(1).strip() if re.search(k + r"\s+([^;]+);", txt) else "")
        out.append({"name": name, "type": g("type"), "nFaces": int(g("nFaces") or 0),
                    "neighbourRegion": g("neighbourRegion"), "samplePatch": g("samplePatch")})
    return out


def main(case):
    const = os.path.join(case, "constant")
    regs = {}
    for d in sorted(os.listdir(const)):
        poly = os.path.join(const, d, "polyMesh")
        if not os.path.isfile(os.path.join(poly, "owner")):
            continue
        n = ncells(poly)
        if n == 0:
            shutil.rmtree(os.path.join(const, d))
            print("dropped empty region", d)
            continue
        regs[d] = {"cells": n, "patches": patches(poly)}
    fluids = [r for r in regs if r == "fluid"]
    solids = [r for r in regs if r != "fluid"]
    open(os.path.join(const, "regionProperties"), "w").write(
        "FoamFile { version 2.0; format ascii; class dictionary; object regionProperties; }\n"
        "regions ( fluid (%s) solid (%s) );\n" % (" ".join(fluids), " ".join(solids)))
    json.dump(regs, open(os.path.join(case, "regions.json"), "w"), indent=1)
    for r, d in regs.items():
        print(r, d["cells"], [(p["name"], p["nFaces"]) for p in d["patches"]])


if __name__ == "__main__":
    main(sys.argv[1])
