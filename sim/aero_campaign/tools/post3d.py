"""Results of a 3D case (gen3d.py layout): rotor monitors, forces on every part, convergence.

    python3 post3d.py CASE [CASE ...]        -> CASE/post.json (and a one-line summary per case)

Rotor monitors ("ROTOR <name> it ..." lines of the solver log, written by the compiled disk source every 10
iterations): applied thrust T (N), torque on the air Q (N m), axial power Pax = sum(F . U) over the force cells (W),
swirl power Psw (W) and the mean downward velocity of each band (m/s). The force-cell velocity reads high on a
collocated grid (sim/duct_cfd/LOG.md section 10); ratios between cases on the same mesh cancel most of it, and the
slab velocities just above and below the disk (U_<rotor>_up / _dn) give a second estimate.
Forces (forces function objects, rho 1.2 kg/m3): force of the air on each patch group, N, body axes, and the moment
about the centre of gravity, N m. Rotor reactions are added for the whole aircraft: thrust T along each rotor axis at
the rotor centre and the reaction torque -Q about the axis.
Values are the mean over the last WINDOW iterations; spread = max - min over that window.
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np

WINDOW = int(os.environ.get("AERO_WINDOW", 500))     # iterations; short tests set a shorter window


def table(path):
    rows = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        vals = re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|nan|inf", line)
        rows.append([float(v) for v in vals])
    return np.array(rows)


def hist(case, fo, fname):
    fs = sorted(glob.glob(f"{case}/postProcessing/{fo}/*/{fname}"), key=lambda p: float(p.split("/")[-2]))
    if not fs:
        return None
    a = np.concatenate([table(f) for f in fs])
    _, idx = np.unique(a[:, 0], return_index=True)             # restarts repeat times: keep the first of each
    return a[np.sort(idx)]


def stat(t, v, window=WINDOW):
    m = t > t[-1] - window
    seg = v[m]
    return dict(mean=float(seg.mean()), last=float(seg[-1]), spread=float(seg.max() - seg.min()))


def rotor_lines(case):
    out = {}
    logs = sorted(glob.glob(f"{case}/log.simpleFoam*"))
    for lg in logs:
        for line in open(lg, errors="replace"):
            if line.startswith("ROTOR "):
                t = line.split()
                name, it = t[1], int(t[3])
                d = dict(T=float(t[5]), Q=float(t[7]), Pax=float(t[9]), Psw=float(t[11]), ub=[float(x) for x in t[13:25]])
                out.setdefault(name, {})[it] = d
    return out


def residuals(case):
    fs = sorted(glob.glob(f"{case}/postProcessing/residuals/*/solverInfo.dat"), key=lambda p: float(p.split("/")[-2]))
    if not fs:
        return {}
    lines = open(fs[-1]).read().splitlines()
    hdr = [l for l in lines if l.startswith("# Time")][0][1:].split()
    last = [l for l in lines if l.strip() and not l.startswith("#")][-1].split()
    return {k.replace("_initial", ""): float(v) for k, v in zip(hdr, last) if k.endswith("_initial")}


def summarise(case):
    j = json.load(open(f"{case}/case.json"))
    cg = np.array(j["cofr"])
    res = dict(case=os.path.basename(case.rstrip("/")))
    try:
        res["cells"] = int(re.search(r"cells:\s+(\d+)", open(f"{case}/log.checkMesh").read()).group(1))
    except (OSError, AttributeError):
        res["cells"] = None
    rl = rotor_lines(case)
    rot = {}
    Ftot = np.zeros(3)
    Mtot = np.zeros(3)
    for r in j["rotors_out"]:
        h = rl.get(r["name"], {})
        if not h:
            continue
        its = np.array(sorted(h))
        res["iterations"] = int(its[-1])
        ax = np.array(r["axis"])
        c = np.array(r["centre"])
        d = {}
        for k in ("T", "Q", "Pax", "Psw"):
            d[k] = stat(its, np.array([h[i][k] for i in its]))
        ub = np.array([h[i]["ub"] for i in its])
        m = its > its[-1] - WINDOW
        d["ub_mean"] = [float(x) for x in ub[m].mean(axis=0)]
        for tag in ("up", "dn"):
            a = hist(case, "U_%s_%s" % (r["name"], tag), "volFieldValue.dat")
            if a is not None and len(a):
                w = -(a[:, 1:4] @ ax)
                d["u_" + tag] = stat(a[:, 0], w)
        rot[r["name"]] = d
        T, Q = d["T"]["mean"], d["Q"]["mean"]
        Ftot += T * ax
        Mtot += np.cross(c - cg, T * ax) - Q * ax
    res["rotors"] = rot
    groups = {}
    for fo in sorted(glob.glob(f"{case}/postProcessing/F_*")):
        g = os.path.basename(fo)[2:]
        f = hist(case, "F_" + g, "force.dat")
        mo = hist(case, "F_" + g, "moment.dat")
        if f is None:
            continue
        t = f[:, 0]
        groups[g] = dict(F=[stat(t, f[:, k])["mean"] for k in (1, 2, 3)],
                         F_spread=[stat(t, f[:, k])["spread"] for k in (1, 2, 3)],
                         F_pressure=[stat(t, f[:, k])["mean"] for k in (4, 5, 6)],
                         F_viscous=[stat(t, f[:, k])["mean"] for k in (7, 8, 9)])
        if mo is not None:
            groups[g]["M"] = [stat(mo[:, 0], mo[:, k])["mean"] for k in (1, 2, 3)]
            groups[g]["M_spread"] = [stat(mo[:, 0], mo[:, k])["spread"] for k in (1, 2, 3)]
    res["groups"] = groups
    if "body" in groups:
        Fb = np.array(groups["body"]["F"])
        Mb = np.array(groups["body"].get("M", [0, 0, 0]))
        res["aircraft"] = dict(F_rotors=Ftot.tolist(), M_rotors=Mtot.tolist(), F_body=Fb.tolist(), M_body=Mb.tolist(),
                               F_total=(Ftot + Fb).tolist(), M_total=(Mtot + Mb).tolist())
    res["residuals"] = residuals(case)
    json.dump(res, open(f"{case}/post.json", "w"), indent=1)
    return res


if __name__ == "__main__":
    for c in sys.argv[1:]:
        r = summarise(c)
        line = "%s cells %s its %s" % (r["case"], r["cells"], r.get("iterations"))
        for n, d in r["rotors"].items():
            line += "  %s Pax %.4f (+-%.4f)" % (n, d["Pax"]["mean"], d["Pax"]["spread"] / 2)
        for g in ("duct", "ducts", "body"):
            if g in r["groups"]:
                line += "  F_%s z %.5f (spread %.5f)" % (g, r["groups"][g]["F"][2], r["groups"][g]["F_spread"][2])
        print(line)
