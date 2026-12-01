#!/usr/bin/env python3
"""Peak statistics over the settled part of a run: mean, block standard error, drift, spread per region.

    python3 tools/blocks.py [--from N] [--block 100] run1 run2 ...

The peaks are the region maxima every 10 iterations. SIMPLE does not reach one steady state here, so the mean over
iterations N to the end is reported with the standard error of its block means (independent when the block is longer
than the correlation time of the peak) and the drift between the two halves. The solid has no thermal inertia in this
solver, so each iterate gives the steady solid response to the instantaneous air field; the mean of the peak is the
mean over the air's wander.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inputs as I  # noqa: E402
import stop_when  # noqa: E402


def stats(d, frm, block):
    ts = sorted(t for t in d if t > frm)
    v = [d[t] - 273.15 for t in ts]
    m = sum(v) / len(v)
    nb = max(int((ts[-1] - frm) // block), 1)
    bl = [[] for _ in range(nb)]
    for t, x in zip(ts, v):
        k = min(int((t - frm - 1) // block), nb - 1)
        bl[k].append(x)
    bm = [sum(b) / len(b) for b in bl if b]
    se = math.sqrt(sum((x - sum(bm) / len(bm)) ** 2 for x in bm) / (len(bm) - 1) / len(bm)) if len(bm) > 1 else float("nan")
    half = frm + (ts[-1] - frm) / 2
    a = [x for t, x in zip(ts, v) if t <= half]
    b = [x for t, x in zip(ts, v) if t > half]
    return m, se, sum(b) / len(b) - sum(a) / len(a), max(v) - min(v), max(v), int(ts[-1]), len(bm)


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d: (type(d)(a.pop(a.index(k) + 1)), a.remove(k))[0] if k in a else d
    frm, block = g("--from", 300), g("--block", 100)
    for c in a:
        ps = stop_when.peaks(c)
        print(os.path.basename(c), "from", frm)
        for reg in ("matrix", "carrier", "links", "xiao", "maixcam", "soc", "camera", "sensors", "packs", "shell"):
            m, se, dr, sp, mx, last, nb = stats(ps[reg], frm, block)
            lim = I.LIMITS[reg][0]
            print("  %-8s mean %5.1f  SE %.2f (%d blocks)  drift %+.2f  spread %.1f  max %.1f  limit %g margin %+.1f" % (
                reg, m, se, nb, dr, sp, mx, lim, lim - m))
