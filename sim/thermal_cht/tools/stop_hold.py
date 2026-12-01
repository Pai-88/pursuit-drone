#!/usr/bin/env python3
"""As stop_when.py, but the 0.5 K rule has to hold for every region at every check over <hold> iterations, so one lucky
window on a wandering peak does not end the run. Prints the first iteration at which the plain rule was met.

    python3 tools/stop_hold.py <runcase> [drift_K] [window] [hold]      defaults 0.5 K, 100, 100 iterations
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stop_when import peaks  # noqa: E402


def worst(ps, it, window):
    w = (0.0, "")
    for reg, d in ps.items():
        a = [v for t, v in d.items() if it - window < t <= it - window / 2]
        b = [v for t, v in d.items() if it - window / 2 < t <= it]
        if a and b:
            w = max(w, (abs(sum(b) / len(b) - sum(a) / len(a)), reg))
    return w


def main(case, drift=0.5, window=100, hold=100):
    start = None
    done = set()
    met = None
    while True:
        time.sleep(30)
        ps = peaks(case)
        if not ps:
            continue
        last = min(max(d) for d in ps.values() if d)
        if start is None:
            start = last
        for it in sorted(next(iter(ps.values()))):
            if it > last or it in done or it < start:
                continue
            done.add(it)
            dd, reg = worst(ps, it, window)
            ok = dd < drift and it >= window + 50
            met = it if ok and met is None else (met if ok else None)
            print("it %d worst drift %.2f K (%s)%s" % (it, dd, reg, " rule met since %d" % met if met else ""), flush=True)
            if met and it - met >= hold and it - start >= window:
                p = os.path.join(case, "system", "controlDict")
                s = open(p).read()
                open(p, "w").write(s.replace("stopAt endTime;", "stopAt writeNow;"))
                print("SETTLED and held from %d to %d" % (met, it), flush=True)
                return
        log = os.path.join(case, "log.solver")
        if os.path.exists(log) and re.search(r"^End|FOAM FATAL", open(log).read()[-3000:], re.M):
            print("solver ended at iteration %d" % last, flush=True)
            return


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], *(float(x) for x in a[1:]))
