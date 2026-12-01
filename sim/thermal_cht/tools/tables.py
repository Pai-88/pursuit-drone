#!/usr/bin/env python3
"""Markdown tables of the inputs (loads, materials, limits) from tools/inputs.py, for the README.

    python3 tools/tables.py > out/input_tables.md
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inputs as I  # noqa: E402

print("| Region | Source | W | Tag | Basis |")
print("|---|---|---|---|---|")
for r, d in I.LOADS.items():
    for k, (P, tag, note) in d.items():
        print("| %s | %s | %.3f | (%s) | %s |" % (r, k, P, tag, note))
print("| all | | %.2f | (calc) | sum |" % I.total())
print()
print("| Region | k used, W/(m K) | k through the board, not used | rho, kg/m3 | cp, J/(kg K) | Tag | Basis |")
print("|---|---|---|---|---|---|---|")
for r, m in I.MATERIALS.items():
    kz = "%g" % m["kz_true"] if "kz_true" in m else ""
    print("| %s | %g | %s | %g | %g | (%s) | %s; %s |" % (r, m["kappa"], kz, m["rho"], m["Cp"], m["tag"], m["note"],
                                                       m["src"]))
print()
print("| Region | Limit, C | Basis |")
print("|---|---|---|")
for r, (v, s) in I.LIMITS.items():
    print("| %s | %g | %s |" % (r, v, s))
