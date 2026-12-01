"""Stop a running 3D case when its integrated results have settled (iterative convergence), through OpenFOAM's own
run-time control: `stopAt writeNow;` in system/controlDict (runTimeModifiable true), so the solver writes the current
iteration and ends normally. This script only reads solver output and edits that one keyword.

    python3 converge_stop.py CASE [CASE ...] [--window 300] [--tol 0.005] [--min-its 800] [--every 300]

A case stops when all of these hold over the last WINDOW iterations:
  1. rotor thrust, each rotor (rotorDisk "Effective lift" in log.simpleFoam): (max - min) / (2 |mean|) <= TOL
  2. total vertical force, rotor thrust plus airframe F_body z (forces function object): same test
  3. rotor power, each rotor, at the last three write times (loads_r*/volIntegrate(rotorP)): same test
  4. at least MIN_ITS iterations run
Iterative convergence only. Grid convergence is the three-mesh study. The decision and its numbers go to
CASE/convergence.log. Residuals are logged beside it for the record; a steady RANS case of four unsteady jets does not
reach residual control, so the integrated quantities decide (as in sim/fe and docs/record/notes/cfd.md).
"""
import glob
import os
import re
import sys
import time

NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def arg(name, default, cast=float):
    a = sys.argv
    return cast(a[a.index(name) + 1]) if name in a else default


def spread(v):
    m = sum(v) / len(v)
    return (max(v) - min(v)) / (2 * abs(m)) if m else float("inf"), m


def thrust_history(case, nrot=4):
    lifts = [float(l.split("=")[1]) for l in open(f"{case}/log.simpleFoam", errors="replace") if "Effective lift" in l]
    n = len(lifts) // nrot
    return [lifts[i * nrot:(i + 1) * nrot] for i in range(n)]


def residuals(case):
    last = {}
    for l in open(f"{case}/log.simpleFoam", errors="replace"):
        m = re.match(r"\S+:\s+Solving for (\w+), Initial residual = ([^,]+)", l.strip())
        if m:
            last[m.group(1)] = float(m.group(2))
    return last


def body_z(case):
    rows = {}
    for f in sorted(glob.glob(f"{case}/postProcessing/F_body/*/force.dat")):
        for l in open(f):
            if l.startswith("#") or not l.strip():
                continue
            v = [float(x) for x in NUM.findall(l)]
            rows[int(v[0])] = v[3]
    return rows


def power(case, r):
    out = []
    for f in sorted(glob.glob(f"{case}/postProcessing/loads_{r}/*/*.dat")):
        for l in open(f):
            if not l.startswith("#") and l.strip():
                v = [float(x) for x in NUM.findall(l)]
                out.append((int(v[0]), v[3]))
    return [p for _, p in sorted(set(out))]


def check(case, W, tol, min_its):
    th = thrust_history(case)
    n = len(th)
    if n < max(min_its, W):
        return False, f"{n} its, waiting for {max(min_its, W)}"
    win = th[-W:]
    msgs, ok = [], True
    for k in range(4):
        s, m = spread([t[k] for t in win])
        ok &= s <= tol
        msgs.append(f"T_r{k + 1} {m:.4f} N +-{100 * s:.2f} %")
    bz = body_z(case)
    first = n - W + 1
    tot = [sum(th[i - 1]) + bz[i] for i in range(first, n + 1) if i in bz]
    if len(tot) < W // 20:
        return False, "too few force samples"
    s, m = spread(tot)
    ok &= s <= tol
    msgs.append(f"F_total_z {m:.4f} N +-{100 * s:.2f} %")
    for k in range(4):
        p = power(case, f"r{k + 1}")
        if len(p) < 3:
            return False, "fewer than three power writes"
        s, m = spread(p[-3:])
        ok &= s <= tol
        msgs.append(f"P_r{k + 1} {m:.3f} W +-{100 * s:.2f} %")
    res = residuals(case)
    msgs.append("residuals " + " ".join(f"{k} {v:.1e}" for k, v in sorted(res.items())))
    return ok, f"{n} its; " + "; ".join(msgs)


def stop(case):
    p = f"{case}/system/controlDict"
    s = open(p).read()
    s2 = re.sub(r"stopAt\s+\w+;", "stopAt writeNow;", s, count=1)
    if s2 != s:
        open(p, "w").write(s2)


def main():
    W, tol = int(arg("--window", 300, int)), arg("--tol", 0.005)
    min_its, every = int(arg("--min-its", 800, int)), int(arg("--every", 300, int))
    cases = [os.path.abspath(c) for c in sys.argv[1:] if not c.startswith("--") and os.path.isdir(c)]
    live = set(cases)
    while live:
        for c in sorted(live):
            run = c + ".runlog"
            if os.path.exists(run) and re.search(r"SOLVED|FAIL", open(run).read()):
                live.discard(c)
                continue
            try:
                ok, msg = check(c, W, tol, min_its)
            except (OSError, ValueError, KeyError) as e:
                ok, msg = False, f"not readable yet: {e}"
            stamp = time.strftime("%Y-%m-%d %H:%M")
            with open(f"{c}/convergence.log", "a") as f:
                f.write(f"{stamp} {'CONVERGED, stopAt writeNow' if ok else 'running'}: {msg}\n")
            if ok:
                stop(c)
                live.discard(c)
                print(f"{stamp} STOP {os.path.basename(c)}: {msg}", flush=True)
        if live:
            time.sleep(every)


if __name__ == "__main__":
    main()
