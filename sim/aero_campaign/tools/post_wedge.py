"""Results of the axisymmetric (wedge) cases: forces, induced power from the disk face fluxes, convergence.

    python3 post_wedge.py [case ...]        (default: every ax_* case)  -> <case>/post.json, ax_results.json

Per case:
  T_rotor   thrust of the actuator disk, the sum of the 12 band forces (applied exactly, N)
  T_duct    axial pressure and viscous force on the guard, positive upward (towards the inlet), N, x 360/5
  T_total   T_rotor + T_duct (the hub rod is a slip wall and carries no axial force)
  F_floor, F_ceiling  force of the air on the floor or ceiling, positive downward, N
  P_flux    induced (axial) power from the face fluxes through the two faces of the force layer (as
            sim/duct_cfd/diskflux.py: sum over bands of T_band times the mean of the two face-flux velocities), W
  P_swirl   power of the swirl force, from the band volume-mean tangential velocity, W
Window values: mean, minimum and maximum of the guard thrust and of the power over the last 500 iterations (the
face-flux power scaled by the band power history); the ratios in ax_analysis.py use the means.
Convergence: the initial residuals at the last iteration, and the spread (max - min) of T_duct and of the band power
over the last 500 iterations, in % of the mean.
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RHO = 1.2


def _list(path, kind):
    s = open(path).read()
    m = re.search(r"\n(\d+)\n\(\n", s)
    n = int(m.group(1))
    body = s[m.end():]
    if kind == "points":
        v = re.findall(r"\(([-\d.eE+]+) ([-\d.eE+]+) ([-\d.eE+]+)\)", body)[:n]
        return np.array(v, dtype=float)
    if kind == "faces":
        out = []
        for line in body.splitlines()[:n]:
            k = line.index("(")
            out.append([int(t) for t in line[k + 1:line.index(")")].split()])
        return out
    return np.array(body.split(")")[0].split()[:n], dtype=float)


def face_flux_power(case, j, time):
    """Face-flux disk velocity per band and the axial power (method of sim/duct_cfd/diskflux.py)."""
    pm = f"{case}/constant/polyMesh"
    pts = _list(f"{pm}/points", "points")
    faces = _list(f"{pm}/faces", "faces")
    nint = int(re.search(r"nInternalFaces:\s*(\d+)", open(f"{pm}/owner").read(3000)).group(1))
    phi = _list(f"{case}/{time}/phi", "scalar")
    fc = np.array([pts[f].mean(axis=0) for f in faces[:nint]])
    ax = []
    for f in faces[:nint]:
        p = pts[f]
        a = np.zeros(3)
        for k in range(len(f)):
            a += np.cross(p[k], p[(k + 1) % len(f)])
        ax.append(0.5 * a[0])
    ax = np.array(ax)
    r = np.hypot(fc[:, 1], fc[:, 2])
    xs = np.round(fc[:, 0], 9)
    Rp = j["bands"][-1][1]
    planes = np.unique(xs[(np.abs(ax) > 1e-12) & (r < Rp) & (np.abs(xs) < 3e-3)])
    mids = [(a, b) for a, b in zip(planes[:-1], planes[1:]) if abs(0.5 * (a + b)) < 0.5e-3]
    pick = (min(a for a, b in mids), max(b for a, b in mids))
    res = []
    for xf in pick:
        m0 = np.abs(xs - xf) < 1e-9
        row = []
        for (r0, r1, Tb, Fb) in j["bands"]:
            m = m0 & (r >= r0 - 1e-9) & (r < r1 + 1e-9)
            row.append(phi[m].sum() / ax[m].sum() * np.sign(ax[m].sum()) if m.any() else float("nan"))
        res.append(row)
    u = [0.5 * (a + b) for a, b in zip(res[0], res[1])]
    P = sum(b[2] * ui for b, ui in zip(j["bands"], u))
    PAD = sum(b[2] * math.sqrt(max(b[2], 0) / (2 * RHO * math.pi * (b[1] ** 2 - b[0] ** 2))) for b in j["bands"])
    return P, PAD, u, pick


def series(path):
    rows = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        rows.append([float(x) for x in re.findall(r"[-\d.eE+]+", line)])
    return np.array(rows)


def force_hist(case, name, frac):
    fs = sorted(glob.glob(f"{case}/postProcessing/{name}/*/force.dat"))
    if not fs:
        return None
    a = np.concatenate([series(f) for f in fs])
    return a[:, 0], a[:, 1] / frac                        # time, total x-force (whole rotor)


def band_hist(case, j):
    out = None
    t = None
    for i, (r0, r1, Tb, Fb) in enumerate(j["bands"]):
        fs = sorted(glob.glob(f"{case}/postProcessing/b{i}U/*/volFieldValue.dat"))
        if not fs:
            return None, None, None
        a = np.concatenate([series(f) for f in fs])
        t = a[:, 0]
        pax = Tb * a[:, 1]
        psw = Fb * a[:, 3]
        out = (pax, psw) if out is None else (out[0] + pax, out[1] + psw)
    return t, out[0], out[1]


def residuals(case):
    fs = sorted(glob.glob(f"{case}/postProcessing/residuals/*/solverInfo.dat"))
    if not fs:
        return {}
    lines = open(fs[-1]).read().splitlines()
    hdr = [l for l in lines if l.startswith("# Time")][0][1:].split()
    last = [l for l in lines if l.strip() and not l.startswith("#")][-1].split()
    out = {}
    for k, v in zip(hdr, last):
        if k.endswith("_initial"):
            out[k.replace("_initial", "")] = float(v)
    return out


def score(case):
    j = json.load(open(f"{case}/case.json"))
    frac = j["wedge"] / 360.0
    times = [d for d in os.listdir(case) if re.fullmatch(r"\d+(\.\d+)?", d) and d != "0"]
    if not times:
        return None
    time = max(times, key=float)
    cells = int(re.search(r"cells:\s+(\d+)", open(f"{case}/log.checkMesh").read()).group(1))
    out = dict(case=os.path.basename(case), iterations=int(float(time)), cells=cells, duct=j["duct"],
               floor_mm=j["floor"], ceiling_mm=j["ceiling"], res=j["res"], T_rotor=sum(b[2] for b in j["bands"]))
    if j["duct"]:
        out["exit_to_floor_mm"] = j.get("exit_to_floor_mm")
        out["lip_to_ceiling_mm"] = j.get("lip_to_ceiling_mm")
    out["residuals"] = residuals(case)
    out["converged_by_control"] = out["iterations"] < j["iters"]
    win = 500
    fd = force_hist(case, "ductF", frac)
    if fd:
        t, fx = fd
        tail = -fx[t > t[-1] - win]
        out["T_duct"] = float(tail[-1])
        out["T_duct_spread_pct"] = float((tail.max() - tail.min()) / abs(tail.mean()) * 100) if tail.mean() else 0.0
        out["T_duct_mean"], out["T_duct_min"], out["T_duct_max"] = float(tail.mean()), float(tail.min()), float(tail.max())
    else:
        out["T_duct"] = 0.0
        out["T_duct_spread_pct"] = 0.0
        out["T_duct_mean"] = out["T_duct_min"] = out["T_duct_max"] = 0.0
    for wall in ("floor", "ceiling"):
        fw = force_hist(case, wall + "F", frac)
        if fw:
            out["F_" + wall] = float(fw[1][-1])
    out["T_total"] = out["T_rotor"] + out["T_duct"]
    P, PAD, u, pick = face_flux_power(case, j, time)
    out.update(P_flux=float(P), P_momentum_bands=float(PAD), u_band_flux=[float(x) for x in u],
               disk_faces_mm=[float(x * 1e3) for x in pick])
    t, pax, psw = band_hist(case, j)
    if t is not None:
        m = t > t[-1] - win
        out["P_cell_last"] = float(pax[-1])
        out["P_swirl"] = float(psw[-1])
        out["P_cell_spread_pct"] = float((pax[m].max() - pax[m].min()) / pax[m].mean() * 100)
        # the face-flux power is known at the last iteration only; over the window it follows the cell power
        k = out["P_flux"] / pax[-1]
        out["P_flux_mean"], out["P_flux_min"], out["P_flux_max"] = (float(k * pax[m].mean()), float(k * pax[m].min()),
                                                                    float(k * pax[m].max()))
    json.dump(out, open(f"{case}/post.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    cases = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "ax_*")))
    allr = {}
    for c in cases:
        try:
            r = score(c)
        except Exception as e:                      # a case still running or failed
            print("skip", os.path.basename(c), type(e).__name__, e)
            continue
        if r is None:
            continue
        allr[r["case"]] = r
        print("%-22s cells %6d its %5d  T_duct/T_rot %+.4f (spread %.3f %%)  P_flux %.4f W  P_cell spread %.3f %%  res p %.1e Ux %.1e"
              % (r["case"], r["cells"], r["iterations"], r["T_duct"] / r["T_rotor"], r["T_duct_spread_pct"],
                 r["P_flux"], r.get("P_cell_spread_pct", float("nan")), r["residuals"].get("p", float("nan")),
                 r["residuals"].get("Ux", float("nan"))))
    if not sys.argv[1:]:
        json.dump(allr, open(os.path.join(ROOT, "ax_results.json"), "w"), indent=1)
