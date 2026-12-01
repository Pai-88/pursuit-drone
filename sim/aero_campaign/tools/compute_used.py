"""Compute used by the campaign: solver and mesher wall time and CPU time per case, from the OpenFOAM logs.

    python3 compute_used.py

CPU time of a parallel run is the master's ExecutionTime times the ranks (the ranks run in step). Prints a table and
the totals; writes data/compute_used.json. The data size of the campaign folder is measured with du.
"""
import glob
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def last_times(log):
    ex = ck = None
    for line in open(log, errors="replace"):
        m = re.match(r"ExecutionTime = ([\d.eE+-]+) s\s+ClockTime = ([\d.eE+-]+) s", line.strip())
        if m:
            ex, ck = float(m.group(1)), float(m.group(2))
    return ex, ck


def ranks(case):
    try:
        s = open(os.path.join(case, "system", "decomposeParDict")).read()
        return int(re.search(r"numberOfSubdomains\s+(\d+)", s).group(1))
    except (OSError, AttributeError):
        return 1


def main():
    rows, tot_cpu, tot_wall = [], 0.0, 0.0
    for case in sorted(d for d in glob.glob(os.path.join(ROOT, "*")) if os.path.isdir(os.path.join(d, "system"))):
        name = os.path.basename(case)
        n = ranks(case)
        parts = {}
        for step, log in (("mesh", "log.snappyHexMesh"), ("solve", "log.simpleFoam")):
            p = os.path.join(case, log)
            if os.path.exists(p):
                ex, ck = last_times(p)
                if ex is not None:
                    nr = n if (step == "solve" and n > 1) or step == "mesh" else 1
                    if step == "mesh" and os.path.exists(os.path.join(case, "log.decomposePar.mesh")) is False:
                        nr = 1
                    parts[step] = dict(cpu_h=ex * nr / 3600.0, wall_h=ck / 3600.0, ranks=nr)
        if parts:
            cpu = sum(v["cpu_h"] for v in parts.values())
            wall = sum(v["wall_h"] for v in parts.values())
            tot_cpu += cpu
            tot_wall += wall
            rows.append(dict(case=name, cpu_h=cpu, wall_h=wall, **{k: v for k, v in parts.items()}))
    size = subprocess.run(["du", "-sk", ROOT], capture_output=True, text=True).stdout.split()[0]
    out = dict(cases=rows, total_cpu_h=tot_cpu, total_wall_h_sum=tot_wall, folder_GB=int(size) / 1024.0 / 1024.0)
    json.dump(out, open(os.path.join(ROOT, "data", "compute_used.json"), "w"), indent=1)
    for r in rows:
        print("%-26s cpu %6.2f h  wall %6.2f h" % (r["case"], r["cpu_h"], r["wall_h"]))
    print("total cpu %.1f h, summed wall %.1f h, folder %.2f GB" % (tot_cpu, tot_wall, out["folder_GB"]))


if __name__ == "__main__":
    main()
