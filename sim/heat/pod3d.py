"""3D heat conduction in one motor pod and its arm, gmsh + CalculiX, to check the network's mount.

    python3 pod3d.py            mesh (main and coarse), write the decks, run CalculiX, export results
    python3 pod3d.py post       re-read the solver output only

Geometry: cad/frame_b/out/frame_only.step intersected with a box round motor 1 (axis at x = y = 40.305 mm,
outward direction 45 deg): its pod, three spokes, keel, fillets, lip-duct guard, the web and a corner of the core
plate with one standoff, the rib and part of the end stop. The cut faces of the box are adiabatic.
Boundary conditions from ht_pod_bc.m (work/pod_bc.json): the seat (the pod top under the motor base, radius
r_seat, and the two locating pins) held at +1 K over the room; film coefficients by region for hover and for
rest. The problem is linear, so a temperature anywhere is the room plus (seat - room) x the solution here.

Units: mm, s, tonne, mJ, mW. Conductivity in mW/(mm K) equals W/(m K); film coefficients W/(m2 K) x 1e-3;
specific heat J/(kg K) x 1e6; density kg/m3 x 1e-12. Heat flows come out in mW.
Threads: OMP_NUM_THREADS (2 by default, shared machine). numpy and scipy only; no plotting here (MATLAB draws).
"""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from scipy.io import savemat

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.path.join(HERE, "work")
STEP = os.path.join(REPO, "cad", "frame_b", "out", "frame_only.step")
BIN = os.environ.get("FE_BIN", "/Applications/FreeCAD.app/Contents/Resources/bin")
GMSH, CCX = os.path.join(BIN, "gmsh"), os.path.join(BIN, "ccx")
THREADS = int(os.environ.get("OMP_NUM_THREADS", "2"))
SIZES = {"main": (0.22, 0.9), "coarse": (0.4, 1.6)}
BOX = (10.0, 10.0, -1.0, 62.0, 62.0, 22.0)           # x0 y0 z0 dx dy dz (mm): motor 1 quadrant
EDGES = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))     # C3D10 mid-side order (nodes 5 to 10)
FACES = ((0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3))         # CalculiX F1..F4 (node sets)
FMID = ((4, 5, 6), (4, 8, 7), (5, 9, 8), (6, 9, 7))          # their mid-side nodes in tet10 order


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def read_msh(fn):
    L = open(fn).read().split("\n")
    i = L.index("$Nodes")
    n = int(L[i + 1])
    nd = np.array([l.split() for l in L[i + 2:i + 2 + n]], dtype=float)
    lut = np.zeros(int(nd[:, 0].max()) + 1, dtype=np.int64)
    lut[nd[:, 0].astype(np.int64)] = np.arange(n)
    j = L.index("$Elements")
    m = int(L[j + 1])
    tets = []
    for l in L[j + 2:j + 2 + m]:
        p = l.split()
        if p[1] == "4":
            nt = int(p[2])
            tets.append(p[3 + nt:3 + nt + 4])
    return nd[:, 1:4], lut[np.array(tets, dtype=np.int64)]


def tet_vol(x, t):
    a = x[t[:, 0]]
    return np.einsum("ij,ij->i", np.cross(x[t[:, 1]] - a, x[t[:, 2]] - a), x[t[:, 3]] - a) / 6.0


def to_tet10(x, t):
    used = np.unique(t)
    lut = np.full(len(x), -1, dtype=np.int64)
    lut[used] = np.arange(len(used))
    x, t = x[used], lut[t]
    flip = tet_vol(x, t) < 0
    t[flip] = t[flip][:, [0, 2, 1, 3]]
    n = len(x)
    e = np.stack([np.sort(t[:, list(p)], axis=1) for p in EDGES], axis=1)
    key = e[..., 0] * n + e[..., 1]
    u, inv = np.unique(key.ravel(), return_inverse=True)
    mid = n + inv.reshape(-1, 6)
    return np.vstack([x, 0.5 * (x[u // n] + x[u % n])]), np.hstack([t, mid])


def boundary(t10):
    """Exterior faces: element index, face number 1..4, corner nodes, mid-side nodes."""
    rows = []
    for f, (c, m) in enumerate(zip(FACES, FMID)):
        rows.append((np.arange(len(t10)), np.full(len(t10), f + 1), t10[:, list(c)], t10[:, list(m)]))
    el = np.concatenate([r[0] for r in rows]); fn = np.concatenate([r[1] for r in rows])
    cor = np.concatenate([r[2] for r in rows]); mid = np.concatenate([r[3] for r in rows])
    key = np.sort(cor, axis=1)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    ks = key[order]
    same = np.zeros(len(ks), dtype=bool)
    same[1:] = (ks[1:] == ks[:-1]).all(axis=1)
    dup = same.copy(); dup[:-1] |= same[1:]
    k = order[~dup]
    return el[k], fn[k], cor[k], mid[k]


def classify(x, t10, el, fn, cor, B):
    mx, my = B["motor_xy_mm"]
    a, b, c = x[cor[:, 0]], x[cor[:, 1]], x[cor[:, 2]]
    cen = (a + b + c) / 3.0
    nrm = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(nrm, axis=1)
    nrm /= (2 * area[:, None])
    opp = np.array([np.setdiff1d(t10[e, :4], cr)[0] for e, cr in zip(el, cor)])
    out = np.einsum("ij,ij->i", nrm, cen - x[opp]) > 0
    nrm[~out] *= -1
    dx, dy = cen[:, 0] - mx, cen[:, 1] - my
    r = np.hypot(dx, dy)
    radial = np.einsum("ij,ij->i", nrm[:, :2], np.c_[dx, dy] / np.maximum(r, 1e-9)[:, None])
    z = cen[:, 2]
    tpod = 1.6
    reg = np.full(len(el), "out", dtype=object)
    cut = (np.abs(cen[:, 0] - BOX[0]) < 1e-3) | (np.abs(cen[:, 1] - BOX[1]) < 1e-3) | \
          (np.abs(cen[:, 0] - BOX[0] - BOX[3]) < 1e-3) | (np.abs(cen[:, 1] - BOX[1] - BOX[4]) < 1e-3)
    reg[(r < 26.3) & (z < 7.3)] = "arm"
    reg[(r < 7.6) & (z < tpod + 0.1)] = "podbot"          # bore and screw holes under the motor: low h
    reg[(radial < -0.5) & (r > 25.9) & (r < 27.4)] = "gin"
    reg[(nrm[:, 2] > 0.9) & (np.abs(z - tpod) < 0.05) & (r <= 8.3)] = "podtop"
    reg[(np.abs(nrm[:, 2]) < 0.5) & (r > 7.6) & (r < 8.4) & (z < tpod + 0.1)] = "podtop"   # rim edge
    reg[(nrm[:, 2] < -0.9) & (z < 0.05) & (r <= 8.3)] = "podbot"
    seat = ((nrm[:, 2] > 0.9) & (np.abs(z - tpod) < 0.05) & (r <= B["r_seat_mm"])) | ((z > tpod + 0.02) & (r < 5.4))
    reg[seat] = "seat"
    reg[cut] = "cut"
    cor[~out] = cor[~out][:, [0, 2, 1]]                  # every face wound outward (for the pictures)
    return reg, r, area, cen


def write_deck(job, x, t10, el, fn, mids, cor, reg, r, B, case, transient=False, probes=None):
    H = B[case]
    rr, harm = np.array(H["r_mm"], dtype=float), np.array(H["arm"], dtype=float)
    seatn = np.unique(np.concatenate([cor[reg == "seat"].ravel(), mids[reg == "seat"].ravel()])) + 1
    with open(os.path.join(WORK, job + ".inp"), "w") as f:
        f.write("*HEADING\nPURSUIT-1 motor pod and arm, heat conduction (units mm s tonne mJ mW)\n*NODE, NSET=NALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(x) + 1), x], fmt="%d,%.6f,%.6f,%.6f")
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(t10) + 1), t10 + 1], fmt="%d", delimiter=",")
        f.write(f"*MATERIAL, NAME=PLA\n*CONDUCTIVITY\n{B['k']:.5f}\n*SPECIFIC HEAT\n{B['cp'] * 1e6:.6e}\n"
                f"*DENSITY\n{B['rho'] * 1e-12:.6e}\n*SOLID SECTION, ELSET=EALL, MATERIAL=PLA\n")
        f.write("*NSET, NSET=NSEAT\n")
        for k in range(0, len(seatn), 12):
            f.write(",".join(map(str, seatn[k:k + 12])) + "\n")
        if probes is not None:
            f.write("*NSET, NSET=PROBES\n" + ",".join(str(int(v) + 1) for v in probes) + "\n")
        f.write("*INITIAL CONDITIONS, TYPE=TEMPERATURE\nNALL, 0.0\n")
        if transient:
            f.write("*STEP, INC=3000\n*HEAT TRANSFER, DELTMX=0.25\n0.01, 600., 1e-6, 20.\n")
        else:
            f.write("*STEP\n*HEAT TRANSFER, STEADY STATE\n1., 1.\n")
        f.write("*BOUNDARY\nNSEAT, 11, 11, 1.0\n*FILM\n")
        for e, fnum, rg, rc in zip(el, fn, reg, r):
            if rg in ("seat", "cut"):
                continue
            h = float(np.interp(rc, rr, harm)) if rg == "arm" else float(H[rg])
            f.write(f"{e + 1},F{fnum},0.0,{h * 1e-3:.6e}\n")
        if transient:
            f.write("*NODE PRINT, NSET=NSEAT, TOTALS=ONLY, FREQUENCY=1\nRFL\n")
            f.write("*NODE PRINT, NSET=PROBES, FREQUENCY=1\nNT\n*NODE FILE, FREQUENCY=10000\nNT\n*END STEP\n")
        else:
            f.write("*NODE PRINT, NSET=NSEAT, TOTALS=ONLY\nRFL\n")
            if probes is not None:
                f.write("*NODE PRINT, NSET=PROBES\nNT\n")
            f.write("*NODE FILE\nNT\n*END STEP\n")
    return seatn


def run_ccx(job):
    env = dict(os.environ, OMP_NUM_THREADS=str(THREADS), CCX_NPROC_EQUATION_SOLVER=str(THREADS))
    t0 = time.time()
    with open(os.path.join(WORK, job + ".log"), "w") as lg:
        rc = subprocess.call([CCX, "-i", job], cwd=WORK, stdout=lg, stderr=subprocess.STDOUT, env=env)
    txt = open(os.path.join(WORK, job + ".log")).read()
    ok = rc == 0 and "Job finished" in txt and "*ERROR" not in txt
    log(f"ccx {job}: rc {rc}, {'finished' if ok else 'FAILED'}, {time.time() - t0:.0f} s")
    if not ok:
        sys.exit(f"CalculiX failed on {job}: see work/{job}.log")


def read_dat(job):
    """Time series of the seat heat flow (mW) and probe temperatures from a .dat file."""
    L = open(os.path.join(WORK, job + ".dat")).read().split("\n")
    tq, q, tp, pt = [], [], [], []
    i = 0
    while i < len(L):
        s = L[i].strip().lower()
        if "for set nseat" in s and "time" in s:
            t = float(s.split()[-1]); j = i + 1
            while j < len(L) and not L[j].strip():
                j += 1
            q.append(float(L[j].split()[0])); tq.append(t); i = j
        elif "for set probes" in s and "time" in s:
            t = float(s.split()[-1]); j = i + 1; vals = []
            while j < len(L) and not L[j].strip():
                j += 1
            while j < len(L) and L[j].strip():
                vals.append(float(L[j].split()[1])); j += 1
            tp.append(t); pt.append(vals); i = j
        i += 1
    return np.array(tq), np.array(q), np.array(tp), np.array(pt)


def read_frd_nt(job, nn):
    T = np.full(nn, np.nan)
    with open(os.path.join(WORK, job + ".frd")) as f:
        L = f.read().split("\n")
    i = max(k for k, l in enumerate(L) if l.startswith(" -4  NDTEMP"))
    for l in L[i + 1:]:
        if l.startswith(" -3"):
            break
        if l.startswith(" -1"):
            nid = int(l[3:13]); v = l[13:25]
            try:
                T[nid - 1] = float(v)
            except ValueError:
                T[nid - 1] = float(v.replace("-", "E-", 1) if "E" not in v.upper() else v)
    return T


def mesh(tag):
    lmin, lmax = SIZES[tag]
    geo = os.path.join(WORK, f"pod_{tag}.geo"); msh = os.path.join(WORK, f"pod_{tag}.msh")
    x0, y0, z0, dx, dy, dz = BOX
    open(geo, "w").write(f'SetFactory("OpenCASCADE");\nMerge "{STEP}";\nv() = Volume{{:}};\n'
                         f"Box(9000) = {{{x0}, {y0}, {z0}, {dx}, {dy}, {dz}}};\n"
                         "BooleanIntersection{ Volume{v()}; Delete; }{ Volume{9000}; Delete; }\n"
                         f"Mesh.CharacteristicLengthMin = {lmin};\nMesh.CharacteristicLengthMax = {lmax};\n"
                         "Mesh.CharacteristicLengthFromCurvature = 0;\nMesh.Algorithm = 6;\nMesh.Algorithm3D = 10;\n"
                         f"Mesh.ElementOrder = 1;\nMesh.MshFileVersion = 2.2;\nMesh.Binary = 0;\nGeneral.NumThreads = {THREADS};\n")
    log(f"gmsh pod_{tag}: {lmin} to {lmax} mm")
    with open(os.path.join(WORK, f"pod_{tag}_gmsh.log"), "w") as lg:
        rc = subprocess.call([GMSH, geo, "-3", "-o", msh, "-nt", str(THREADS)], stdout=lg, stderr=subprocess.STDOUT)
    if rc != 0:
        sys.exit(f"gmsh failed, see work/pod_{tag}_gmsh.log")
    x4, t4 = read_msh(msh)
    x, t10 = to_tet10(x4, t4)
    vol = tet_vol(x, t10)
    if vol.min() <= 0:
        sys.exit("degenerate element")
    return x, t10, vol


def probes_xy(B):
    mx, my = B["motor_xy_mm"]
    a = math.radians(45.0)
    pts = {"pod rim": (a, 7.6, 0.8), "spoke root": (a - math.pi / 3, 9.0, 2.0),
           "spoke 4 mm out": (a - math.pi / 3, 12.0, 2.0), "spoke mid": (a - math.pi / 3, 17.0, 2.0),
           "keel root": (a + math.pi, 9.0, 3.0), "keel mid": (a + math.pi, 17.0, 3.0)}
    return {k: (mx + rr * math.cos(an), my + rr * math.sin(an), z) for k, (an, rr, z) in pts.items()}


def main(post_only=False):
    os.makedirs(WORK, exist_ok=True)
    B = json.load(open(os.path.join(WORK, "pod_bc.json")))
    summary = {"box_mm": BOX, "sizes_mm": SIZES, "threads": THREADS}
    out = {}
    for tag in ("main", "coarse"):
        if post_only and os.path.exists(os.path.join(WORK, f"pod_{tag}.npz")):
            d = np.load(os.path.join(WORK, f"pod_{tag}.npz"), allow_pickle=False)
            x, t10, vol = d["x"], d["t10"], d["vol"]
        else:
            x, t10, vol = mesh(tag)
            np.savez(os.path.join(WORK, f"pod_{tag}.npz"), x=x, t10=t10, vol=vol)
        el, fn, cor, mids = boundary(t10)
        reg, r, area, cen = classify(x, t10, el, fn, cor, B)
        pr = probes_xy(B)
        ncorner = int(t10[:, :4].max()) + 1
        pid = [int(np.argmin(np.linalg.norm(x[:ncorner] - np.array(v), axis=1))) for v in pr.values()]
        info = {"nodes": int(len(x)), "elements_C3D10": int(len(t10)), "volume_mm3": float(vol.sum()),
                "mass_g": float(vol.sum() * 1.24e-3),
                "area_mm2": {k: float(area[reg == k].sum()) for k in ("seat", "podtop", "podbot", "arm", "gin", "out", "cut")},
                "probes": {k: [float(v) for v in x[i]] for k, i in zip(pr.keys(), pid)}}
        jobs = [("fly", False), ("rest", False)] + ([("fly", True)] if tag == "main" else [])
        for case, tr in jobs:
            job = f"pod_{tag}_{case}" + ("_tr" if tr else "")
            if not post_only:
                write_deck(job, x, t10, el, fn, mids, cor, reg, r, B, case, transient=tr, probes=pid)
                run_ccx(job)
            tq, q, tp, pt = read_dat(job)
            if tr:
                info["transient"] = {"t_s": tq.tolist(), "Q_mW": q.tolist(), "t_probe_s": tp.tolist(),
                                     "T_probe": pt.tolist(), "probe_names": list(pr.keys())}
                out["tr_t"], out["tr_Q"], out["tr_tp"], out["tr_T"] = tq, q, tp, pt
            else:
                info[f"G_{case}_W_per_K"] = float(-q[-1] * 1e-3) if q[-1] < 0 else float(q[-1] * 1e-3)
                info[f"probe_{case}"] = pt[-1].tolist() if len(pt) else []
                if tag == "main":
                    out[f"T_{case}"] = read_frd_nt(job, len(x))
        summary[tag] = info
        log(tag, json.dumps({k: v for k, v in info.items() if k not in ("transient",)}))
        if tag == "main":
            out["x"], out["t10"], out["reg"] = x, t10, reg
            out["cor"], out["el"] = cor, el
    # surface triangles for MATLAB (corner nodes, 1-based), region code per face
    codes = {"seat": 1, "podtop": 2, "podbot": 3, "arm": 4, "gin": 5, "out": 6, "cut": 7}
    savemat(os.path.join(WORK, "pod3d.mat"), {
        "V": out["x"], "F": out["cor"] + 1, "region": np.array([codes[r] for r in out["reg"]], dtype=float),
        "T_fly": out["T_fly"], "T_rest": out["T_rest"], "motor_xy": np.array(B["motor_xy_mm"]),
        "tr_t": out["tr_t"], "tr_Q": out["tr_Q"], "tr_tp": out["tr_tp"], "tr_T": out["tr_T"]}, do_compression=True)
    json.dump(summary, open(os.path.join(HERE, "out", "pod3d_summary.json"), "w"), indent=1)
    log("wrote work/pod3d.mat and out/pod3d_summary.json")


if __name__ == "__main__":
    main(post_only=len(sys.argv) > 1 and sys.argv[1] == "post")
