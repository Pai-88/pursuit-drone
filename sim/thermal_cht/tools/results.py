#!/usr/bin/env python3
"""Summary of finished runs: window means, spreads, drift, margins against limits. Markdown on stdout.

    python3 tools/results.py [--window 100] run1 run2 ...
"""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import balance  # noqa: E402
import inputs as I  # noqa: E402
import stop_when  # noqa: E402


def zone_series(case, reg, zone):
    return balance.series(case, "Tzone_%s_%s" % (reg, zone), r"max\(T\)")


def stats(d, win):
    last = max(d)
    w = [v for t, v in d.items() if t > last - win]
    a = [v for t, v in d.items() if last - win < t <= last - win / 2]
    b = [v for t, v in d.items() if t > last - win / 2]
    return (sum(w) / len(w) - 273.15, max(w) - min(w), (sum(b) / len(b) - sum(a) / len(a)) if a and b else float("nan"),
            max(w) - 273.15, len(w))


def summary(case, win=100):
    ps = stop_when.peaks(case)
    out = {"case": case, "last": min(max(d) for d in ps.values()), "regions": {}, "zones": {}}
    for reg, d in ps.items():
        if reg == "trapped":
            continue
        m, spread, drift, mx, n = stats(d, win)
        out["regions"][reg] = {"mean": m, "spread": spread, "drift": drift, "max": mx}
    for r, dd in I.LOADS.items():
        for k in dd:
            z = zone_series(case, r, k)
            if z:
                out["zones"]["%s/%s" % (r, k)] = stats(z, win)[0]
    f = os.path.join(case, "balance.csv")
    if os.path.exists(f):
        rows = [r for r in csv.DictReader(open(f))]
        last = int(rows[-1]["iter"])
        w = [r for r in rows if int(r["iter"]) > last - win]
        out["bal"] = {k: sum(float(r[k]) for r in w) / len(w) for k in ("coupling_pct", "air_pct", "overall_pct")}
    out["meta"] = json.load(open(os.path.join(case, "case.json")))
    return out


def main(a):
    win = 100
    if "--window" in a:
        win = int(a[a.index("--window") + 1])
        del a[a.index("--window"):a.index("--window") + 2]
    S = [summary(c, win) for c in a]
    print("| Region | Limit, C | " + " | ".join(os.path.basename(s["case"]) for s in S) + " |")
    print("|---|---|" + "---|" * len(S))
    for reg in ("matrix", "carrier", "links", "xiao", "maixcam", "soc", "camera", "sensors", "packs", "shell"):
        lim = I.LIMITS[reg][0]
        print("| %s | %g | " % (reg, lim) + " | ".join(
            "%.1f (margin %+.1f, spread %.1f, drift %+.2f)" % (s["regions"][reg]["mean"], lim - s["regions"][reg]["mean"],
            s["regions"][reg]["spread"], s["regions"][reg]["drift"]) for s in S) + " |")
    print()
    for s in S:
        print(os.path.basename(s["case"]), "iterations", int(s["last"]), "window", win, "balance means",
              {k: round(v, 2) for k, v in s.get("bal", {}).items()}, "total W", round(s["meta"]["total_W"], 2))


if __name__ == "__main__":
    main(sys.argv[1:])
