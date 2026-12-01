#!/usr/bin/env python3
"""Stops a run when the peak temperatures have settled (writes stopAt writeNow into its controlDict).

    python3 tools/stop_when.py <runcase> [drift_K] [window]      defaults 0.5 K, 100 iterations

Peak of a region = the largest T in it (fieldMinMax, every 10 iterations). Settled: for every region the mean of the
last half-window and the mean of the half before it differ by less than drift_K, at window + 50 iterations or more.
Also ends if the solver has ended. Prints one line per check.
"""
import glob
import os
import re
import sys
import time


def peaks(case):
    out = {}
    for f in sorted(glob.glob(os.path.join(case, "postProcessing", "*", "Tmax_*", "*", "fieldMinMax.dat"))):
        reg = f.split("Tmax_")[1].split("/")[0]
        hdr = None
        d = out.get(reg, {})
        for ln in open(f):
            if ln.startswith("#"):
                h = ln[1:].split()
                hdr = h if h and h[0] == "Time" else hdr
                continue
            t = re.findall(r"\([^)]*\)|\S+", ln)
            if hdr and t:
                d[float(t[0])] = float(t[hdr.index("max")])
        out[reg] = d
    return out


def main(case, drift=0.5, window=100):
    while True:
        time.sleep(60)
        ps = peaks(case)
        log = os.path.join(case, "log.solver")
        ended = os.path.exists(log) and re.search(r"^End|FOAM FATAL|exiting", open(log).read()[-3000:], re.M)
        if not ps:
            continue
        last = min(max(d) for d in ps.values() if d)
        if last >= window + 50:
            worst = (0.0, "")
            for reg, d in ps.items():
                a = [v for t, v in d.items() if last - window < t <= last - window / 2]
                b = [v for t, v in d.items() if last - window / 2 < t <= last]
                if a and b:
                    dd = abs(sum(b) / len(b) - sum(a) / len(a))
                    worst = max(worst, (dd, reg))
            print("it %d worst drift %.2f K (%s)" % (last, worst[0], worst[1]), flush=True)
            if worst[0] < drift:
                p = os.path.join(case, "system", "controlDict")
                s = open(p).read()
                open(p, "w").write(s.replace("stopAt endTime;", "stopAt writeNow;"))
                print("SETTLED at iteration %d" % last, flush=True)
                return
        if ended:
            print("solver ended at iteration %d" % last, flush=True)
            return


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.5, int(sys.argv[3]) if len(sys.argv) > 3 else 100)
