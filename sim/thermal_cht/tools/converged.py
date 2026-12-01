#!/usr/bin/env python3
"""PURSUIT-1 canopy CHT: convergence test of a run (after tools/balance.py).

    python3 tools/converged.py <runcase> [window]

The air flow under the canopy does not settle to one steady state in SIMPLE (the parent's jets are unsteady too), so
the test is on means over the last <window> iterations (default 500), as the hover CFD's forces were:
  - each closure of balance.csv (coupling, air, overall): mean inside 1 % of the heat input;
  - each region's peak temperature: mean of the last half-window minus mean of the half before it, under 0.2 K.
The spread (max - min) over the window is printed with every mean.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import balance  # noqa: E402


def peak_series(case, region):
    out = {}
    for f in balance.dat(case, "Tmax_" + region):
        hdr, rows = balance.table(f)
        j = hdr.index("max") if hdr and "max" in hdr else None
        for r in rows:
            try:
                out[float(r[0])] = float(r[j])
            except (TypeError, ValueError, IndexError):
                pass
    return out


def main(case, window=500):
    rows = [r for r in csv.DictReader(open(os.path.join(case, "balance.csv")))]
    last = int(rows[-1]["iter"])
    win = [r for r in rows if int(r["iter"]) > last - window]
    ok = len(win) > 1 and last >= window
    for k in ("coupling_pct", "air_pct", "overall_pct"):
        v = [float(r[k]) for r in win]
        m = sum(v) / len(v)
        p = abs(m) < 1.0
        ok &= p
        print("%-13s mean %+7.2f %%  spread %6.2f %%  over iterations %d to %d  %s"
              % (k, m, max(v) - min(v), int(win[0]["iter"]), last, "pass" if p else "FAIL"))
    for reg in json.load(open(os.path.join(case, "case.json")))["regions"]:
        s = peak_series(case, reg)
        if not s:
            continue
        t1 = max(s)
        a = [v for t, v in s.items() if t1 - window < t <= t1 - window / 2]
        b = [v for t, v in s.items() if t > t1 - window / 2]
        if not a or not b:
            ok = False
            print("%-8s window too short" % reg)
            continue
        d = sum(b) / len(b) - sum(a) / len(a)
        p = abs(d) < 0.2
        ok &= p
        print("%-8s peak mean %7.2f C  spread %5.2f K  drift %+6.2f K  %s"
              % (reg, sum(b) / len(b) - 273.15, max(a + b) - min(a + b), d, "pass" if p else "FAIL"))
    print("CONVERGED" if ok else "NOT CONVERGED", "at iteration", last)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 500)
