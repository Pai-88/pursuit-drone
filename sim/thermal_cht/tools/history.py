#!/usr/bin/env python3
"""Peak temperature history of finished or running cases: python3 tools/history.py [step] run ...  (C, every step its)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stop_when as s  # noqa: E402

a = sys.argv[1:]
step = int(a.pop(0)) if a and a[0].isdigit() else 50
for c in a:
    p = s.peaks(c)
    print(c)
    for reg in ("matrix", "links", "carrier", "soc", "shell"):
        d = p[reg]
        print("  %-8s" % reg, " ".join("%d:%.1f" % (t, d[t] - 273.15) for t in sorted(d) if t % step == 0))
