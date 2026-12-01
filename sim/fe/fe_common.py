"""Shared constants and helpers for the PURSUIT-1 frame FE study.

Units throughout: mm, N, tonne, s (stress in MPa). Python standard library and numpy only.
Material values are assumed (PLA, isotropic); a printed part is anisotropic and weaker across layers.
"""
import json
import math
import mmap
import os
import re
import struct
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.path.join(HERE, "work")
CAD = os.path.join(REPO, "cad", "frame_b")
FRAME_STEP = os.path.join(CAD, "out", "frame_only.step")
CANOPY_STEP = os.path.join(CAD, "out", "canopy.step")
FIG = os.path.join(REPO, "docs", "record", "fig")
BIN = os.environ.get("FE_BIN", "/Applications/FreeCAD.app/Contents/Resources/bin")
GMSH = os.path.join(BIN, "gmsh")
CCX = os.path.join(BIN, "ccx")
THREADS = int(os.environ.get("OMP_NUM_THREADS", "4"))

P = {k: v for k, v in json.load(open(os.path.join(CAD, "params.json"))).items() if not k.startswith("_")}

# ---- material (assumed, isotropic) ---------------------------------------------------------------------------------
E_MPA = 3000.0
NU = 0.35
RHO = P["rho"] * 1e-9            # 1.24 g/cm3 in tonne/mm3

# ---- geometry taken from params.json (same expressions as cad/frame_b/frame.py) -----------------------------------
T = P["plate_t"]                                         # plate thickness, also the motor seat plane z
Z_PROP = T + P["motor_seat_h"] + P["prop_above_seat"]    # blade plane, 11.6
R_PROP = P["prop_d"] / 2                                 # 25.4
R_THROAT = R_PROP + P["lipduct_tip_gap"]                 # 26.25 (v3.4)
WALL = P["wall"]                                         # 0.84
R_WALL_OUT = R_THROAT + WALL                             # 27.09 (v3.4)
SEAM_BOSS_W = P.get("seam_boss_w", 0.0)                  # v3.4: V boss on the outer wall over each throat seam relief,
SEAM_BOSS_H = P.get("seam_boss_h", 0.0)                  # 3.4 wide, 0.25 proud, apex at the +y point of every guard
SEAM_BOSS_DIR = math.pi / 2
R_M = P["wb"] / 2                                        # motor radius on the diagonal, 57
MOTOR_ANG = (45.0, 135.0, 225.0, 315.0)
MOTORS = [(R_M * math.cos(math.radians(a)), R_M * math.sin(math.radians(a)), math.radians(a)) for a in MOTOR_ANG]
FEET = [(P["foot_r"] * math.cos(math.radians(a)), P["foot_r"] * math.sin(math.radians(a))) for a in MOTOR_ANG]
STANDOFF_XY = [(sx * P["aio_pitch"] / 2, sy * P["aio_pitch"] / 2) for sx in (-1, 1) for sy in (-1, 1)]
Z_STANDOFF = T + P["standoff_h"]                         # 4.6
R_CELL = P["batt_w"] / 2                                 # cell radius, 9.3 (cell inertia and axis height)
Z_CELL = T + P["standoff_h"] + P["aio_stack_h"] + R_CELL  # cell axis height, 19.4 (unchanged by the v3.4 pads)
R_SADDLE = R_CELL + P.get("saddle_pad_t", 0.0)           # saddle seat radius, 10.3 from v3.4 (1 mm pad under the cell)
SADDLE_Y = P["latch_y"]                                  # saddles at y = +-19
MOTOR_BASE_R = 6.75                                      # envelope of the motor base on the seat (frame.py ghost)
MOTOR_BORE_R = P["motor_bore_d"] / 2
MOTOR_H = 9.2                                            # motor height above the seat (frame.py ghost)

# ---- lumped masses (tonne) ----------------------------------------------------------------------------------------
M_CELL = 47.0e-6      # Molicel P30B, on the saddles
M_MOTOR = 3.45e-6     # GTS V3 1003, each, on the pods
M_BOARD = 3.76e-6     # Matrix 1S 5IN1 II, on the standoffs
L_CELL = P["cell_l"]  # 65.2

# ---- clearances from cad/frame_b/out/checks.json -----------------------------------------------------------------
CHECKS = json.load(open(os.path.join(CAD, "out", "checks.json")))
TIP_GAP_NOMINAL = CHECKS["tip_clearance"]["gap_measured"]              # 0.85 (v3.4)
TIP_GAP_WORST = CHECKS["tip_clearance"]["worst_clearance_pins_mm"]     # 0.307 (v3.4, the thrust term included)

# the saddle seat and the cell axis must be where the CAD put them, or the saddle-held cases lose their restraint
_PADS = CHECKS.get("cell_pads")
if _PADS and (abs(_PADS["saddle_cut_r"] - R_SADDLE) > 0.01 or abs(_PADS["cell_axis_z"] - Z_CELL) > 0.01):
    sys.exit(f"fe_common: saddle seat r {R_SADDLE:.2f} / cell axis z {Z_CELL:.2f} from params.json disagree with "
             f"checks.json cell_pads (r {_PADS['saddle_cut_r']}, z {_PADS['cell_axis_z']})")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ====================================================================================================================
# mesh: gmsh .msh (2.2 ASCII, first order) -> straight-sided C3D10
# ====================================================================================================================
def read_msh_tets(fn):
    """Corner nodes (n, 3), tets (m, 4) zero-based and the elementary volume tag of each tet."""
    L = open(fn).read().split("\n")
    i = L.index("$Nodes")
    n = int(L[i + 1])
    nd = np.array([l.split() for l in L[i + 2:i + 2 + n]], dtype=float)
    ids = nd[:, 0].astype(np.int64)
    xyz = nd[:, 1:4]
    lut = np.zeros(ids.max() + 1, dtype=np.int64)
    lut[ids] = np.arange(n)
    j = L.index("$Elements")
    m = int(L[j + 1])
    tets, tags = [], []
    for l in L[j + 2:j + 2 + m]:
        p = l.split()
        if p[1] == "4":
            nt = int(p[2])
            tags.append(int(p[4]) if nt >= 2 else 0)
            tets.append(p[3 + nt:3 + nt + 4])
    tets = lut[np.array(tets, dtype=np.int64)]
    return xyz, tets, np.array(tags)


def tet_volumes(xyz, tet):
    p = xyz[tet[:, :4]]
    return np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), p[:, 3] - p[:, 0]) / 6.0


EDGES = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))      # C3D10 mid-side order (nodes 5 to 10)


def tet4_to_tet10(xyz, tet):
    """Drop unused nodes, orient every tet positively and add mid-side nodes at the edge midpoints (straight edges,
    so no element can have a negative Jacobian)."""
    used = np.unique(tet)
    lut = np.full(len(xyz), -1, dtype=np.int64)
    lut[used] = np.arange(len(used))
    xyz = xyz[used]
    tet = lut[tet]
    v = tet_volumes(xyz, tet)
    flip = v < 0
    tet[flip] = tet[flip][:, [0, 2, 1, 3]]
    n = len(xyz)
    e = np.stack([np.sort(tet[:, list(p)], axis=1) for p in EDGES], axis=1)       # (m, 6, 2)
    key = e[..., 0] * n + e[..., 1]
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    mid = n + inv.reshape(-1, 6)
    xyz10 = np.vstack([xyz, 0.5 * (xyz[uniq // n] + xyz[uniq % n])])
    return xyz10, np.hstack([tet, mid]), n


# local corner triples of the four faces (outward normal by the right-hand rule) and their three mid-side nodes
FACE_C = ((0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2))
FACE_M = ((6, 5, 4), (4, 8, 7), (5, 9, 8), (7, 9, 6))


def boundary_faces(tet10):
    """Six-node boundary triangles [c0, c1, c2, m01, m12, m20] with outward orientation."""
    faces = np.concatenate([tet10[:, list(c) + list(m)] for c, m in zip(FACE_C, FACE_M)])
    key = np.sort(faces[:, :3], axis=1)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    ks = key[order]
    same_prev = np.zeros(len(ks), dtype=bool)
    same_prev[1:] = (ks[1:] == ks[:-1]).all(axis=1)
    same_next = np.zeros(len(ks), dtype=bool)
    same_next[:-1] = same_prev[1:]
    return faces[order[~(same_prev | same_next)]]


def face_geometry(xyz, f6):
    """Centroid, unit outward normal and area of each (straight) boundary triangle."""
    a, b, c = xyz[f6[:, 0]], xyz[f6[:, 1]], xyz[f6[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    return (a + b + c) / 3.0, n / (2 * area[:, None]), area


def feature_edges(xyz, f6, angle_deg=32.0):
    """Corner-node edges of the surface where the two adjacent faces meet at more than angle_deg."""
    _, nrm, _ = face_geometry(xyz, f6)
    tri = f6[:, :3]
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    fid = np.tile(np.arange(len(tri)), 3)
    es = np.sort(e, axis=1)
    order = np.lexsort((es[:, 1], es[:, 0]))
    es, fid = es[order], fid[order]
    pair = (es[1:] == es[:-1]).all(axis=1)
    i = np.where(pair)[0]
    cosang = np.einsum("ij,ij->i", nrm[fid[i]], nrm[fid[i + 1]])
    keep = cosang < math.cos(math.radians(angle_deg))
    return es[i[keep]]


def subdivide(f6):
    """Four linear triangles per six-node face, for plotting with nodal colour."""
    c0, c1, c2, m01, m12, m20 = f6.T
    return np.concatenate([np.c_[c0, m01, m20], np.c_[m01, c1, m12], np.c_[m20, m12, c2], np.c_[m01, m12, m20]])


def consistent_face_loads(xyz, f6, traction):
    """Nodal forces for a uniform traction vector (N/mm2) on straight six-node triangles: a third of each face's
    resultant on each mid-side node, nothing on the corners. Returns {node: force vector}."""
    _, _, area = face_geometry(xyz, f6)
    out = {}
    t = np.asarray(traction, dtype=float)
    for row, a in zip(f6, area):
        for nmid in row[3:]:
            out[int(nmid)] = out.get(int(nmid), 0.0) + t * a / 3.0
    return out


# ====================================================================================================================
# CalculiX decks
# ====================================================================================================================
def write_mesh_inp(fn, xyz, tet10, extra_nodes=()):
    """Nodes (NALL), C3D10 elements (EALL), the assumed PLA and the solid section. extra_nodes follow the mesh."""
    allxyz = np.vstack([xyz] + ([np.asarray(extra_nodes, dtype=float)] if len(extra_nodes) else []))
    with open(fn, "w") as f:
        f.write("** PURSUIT-1 frame, units mm N tonne s. PLA values assumed (isotropic).\n*NODE, NSET=NALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(allxyz) + 1), allxyz], fmt="%d,%.6f,%.6f,%.6f")
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(tet10) + 1), tet10 + 1], fmt="%d", delimiter=",")
        f.write(f"*MATERIAL, NAME=PLA\n*ELASTIC\n{E_MPA:.1f},{NU}\n*DENSITY\n{RHO:.4e}\n"
                "*SOLID SECTION, ELSET=EALL, MATERIAL=PLA\n")


def nset(name, ids):
    ids = [int(i) for i in ids]
    lines = [f"*NSET, NSET={name}"]
    lines += [",".join(map(str, ids[k:k + 12])) for k in range(0, len(ids), 12)]
    return "\n".join(lines) + "\n"


def cload(forces):
    """forces: {node id (1-based): (fx, fy, fz)}."""
    out = ["*CLOAD"]
    for n, f in sorted(forces.items()):
        for d in range(3):
            if abs(f[d]) > 0:
                out.append(f"{n},{d + 1},{f[d]:.8e}")
    return "\n".join(out) + "\n"


def run_ccx(job, cwd=WORK):
    """Run CalculiX on <job>.inp, keep stdout in <job>.log, fail loudly unless the job finished."""
    env = dict(os.environ, OMP_NUM_THREADS=str(THREADS), CCX_NPROC_EQUATION_SOLVER=str(THREADS))
    t0 = time.time()
    with open(os.path.join(cwd, job + ".log"), "w") as lg:
        rc = subprocess.call([CCX, "-i", job], cwd=cwd, stdout=lg, stderr=subprocess.STDOUT, env=env)
    txt = open(os.path.join(cwd, job + ".log")).read()
    ok = rc == 0 and "Job finished" in txt and "*ERROR" not in txt
    log(f"ccx {job}: rc {rc}, {'finished' if ok else 'FAILED'}, {time.time() - t0:.0f} s")
    if not ok:
        sys.exit(f"CalculiX failed on {job}: see {os.path.join(cwd, job + '.log')}")
    return time.time() - t0


def solver_tail(job, cwd=WORK, n=4):
    """Last non-empty lines of the solver log and the .sta table (the convergence record of a linear job)."""
    lg = [l.rstrip() for l in open(os.path.join(cwd, job + ".log")) if l.strip()]
    sta = os.path.join(cwd, job + ".sta")
    st = [l.rstrip() for l in open(sta) if l.strip()] if os.path.exists(sta) else []
    return {"log_tail": lg[-n:], "sta": st}


# ====================================================================================================================
# CalculiX result files
# ====================================================================================================================
_FIX_EXP = re.compile(rb"(\d)([+-]\d{3})")


def _block_to_array(buf, start, ncomp):
    """Parse the ' -1' records of one frd result block starting at byte offset start. Returns ids, values, end."""
    reclen = buf.find(b"\n", start) - start + 1
    end = buf.find(b"\n -3", start)
    nrec = (end + 1 - start) // reclen
    raw = np.frombuffer(buf, dtype=np.uint8, count=nrec * reclen, offset=start).reshape(nrec, reclen)
    ids = np.ascontiguousarray(raw[:, 3:13]).view("S10").ravel().astype(np.int64)
    vals = np.empty((nrec, ncomp))
    for k in range(ncomp):
        col = np.ascontiguousarray(raw[:, 13 + 12 * k:25 + 12 * k]).view("S12").ravel()
        try:
            vals[:, k] = col.astype(float)
        except ValueError:                                  # three-digit exponents are written without the E
            vals[:, k] = [float(_FIX_EXP.sub(rb"\1E\2", c)) for c in col]
    return ids, vals, end


def read_frd(fn, nn, want=("DISP", "STRESS", "FORC")):
    """Result blocks of an frd file as a list of steps: [{'DISP': (nn, 3), 'STRESS': (nn, 6), ...}, ...].
    A new step starts at every DISP block. Rows are indexed by node id - 1; nodes without a value hold NaN."""
    ncomp = {"DISP": 3, "STRESS": 6, "FORC": 3}
    steps = []
    with open(fn, "rb") as fh:
        buf = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        pos = 0
        while True:
            pos = buf.find(b"\n -4  ", pos)
            if pos < 0:
                break
            name = buf[pos + 6:pos + 14].split()[0].decode()
            first = buf.find(b"\n -1", pos)
            if name in want and first > 0:
                ids, vals, end = _block_to_array(buf, first + 1, ncomp[name])
                arr = np.full((nn, ncomp[name]), np.nan)
                ok = ids <= nn
                arr[ids[ok] - 1] = vals[ok]
                if name == "DISP":
                    steps.append({})
                steps[-1][name] = arr
                pos = end
            else:
                pos += 6
        buf.close()
    return steps


def read_dat_eigen(fn):
    """Frequencies (Hz) from the eigenvalue table of a *FREQUENCY job."""
    L = open(fn).read().split("\n")
    i = next(k for k, l in enumerate(L) if "E I G E N V A L U E   O U T P U T" in l)
    fq = []
    for l in L[i + 1:]:
        p = l.split()
        if len(p) == 5 and p[0].isdigit():
            fq.append(float(p[3]))
        elif fq and not p:
            break
    return np.array(fq)


def read_dat_blocks(fn):
    """Node-print blocks of a .dat file: [(title line, array of the numeric rows), ...]."""
    out, title, rows = [], None, []
    for l in open(fn):
        s = l.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith(("displacements", "forces", "total force", "step")) or "for set" in low:
            if title is not None:
                out.append((title, np.array(rows, dtype=float)))
            title, rows = s, []
            continue
        try:
            rows.append([float(v) for v in s.split()])
        except ValueError:
            pass
    if title is not None:
        out.append((title, np.array(rows, dtype=float)))
    return out


# ====================================================================================================================
# stress measures and a MAT-file writer (level 4: plain header + column-major data, read by MATLAB load)
# ====================================================================================================================
def von_mises(S):
    return np.sqrt(0.5 * ((S[:, 0] - S[:, 1]) ** 2 + (S[:, 1] - S[:, 2]) ** 2 + (S[:, 2] - S[:, 0]) ** 2)
                   + 3.0 * (S[:, 3] ** 2 + S[:, 4] ** 2 + S[:, 5] ** 2))


def max_principal(S):
    """Largest principal stress. frd component order: xx, yy, zz, xy, yz, zx."""
    M = np.zeros((len(S), 3, 3))
    M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = S[:, 0], S[:, 1], S[:, 2]
    M[:, 0, 1] = M[:, 1, 0] = S[:, 3]
    M[:, 1, 2] = M[:, 2, 1] = S[:, 4]
    M[:, 0, 2] = M[:, 2, 0] = S[:, 5]
    return np.linalg.eigvalsh(M)[:, 2]


def savemat4(fn, **arrays):
    with open(fn, "wb") as f:
        for name, a in arrays.items():
            a = np.atleast_2d(np.asarray(a, dtype=np.float64))
            nm = name.encode() + b"\0"
            f.write(struct.pack("<5i", 0, a.shape[0], a.shape[1], 0, len(nm)))
            f.write(nm)
            f.write(np.asfortranarray(a).tobytes(order="F"))


ISO_CAMERAS = [(135.0, 35.264), (45.0, 35.264), (225.0, 35.264), (315.0, 35.264),
               (135.0, -35.264), (45.0, -35.264), (225.0, -35.264), (315.0, -35.264)]     # MATLAB view(az, el)


def camera_dir(az, el):
    """Unit vector from the scene towards a MATLAB view(az, el) camera."""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])


class Occlusion:
    """Line-of-sight test for vertices of a triangulated surface seen from a far camera in direction d (orthographic).
    Triangles are pre-projected onto the picture plane, so each vertex is tested only against those that cover it."""

    def __init__(self, P, tri, d):
        self.P, self.tri, self.d = P, tri, np.asarray(d, dtype=float)
        e1 = np.cross(self.d, [0.0, 0.0, 1.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(self.d, e1)
        self.uv = np.c_[P @ e1, P @ e2]
        t = self.uv[tri]                                     # (m, 3, 2)
        self.lo, self.hi = t.min(axis=1), t.max(axis=1)
        nrm = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
        vn = np.zeros_like(P)
        for k in range(3):
            np.add.at(vn, tri[:, k], nrm)
        self.facing = (vn @ self.d) / np.maximum(np.linalg.norm(vn, axis=1), 1e-30)   # cos of angle between normal and view

    def unobstructed(self, node):
        """Moeller-Trumbore ray test from the vertex towards the camera against the triangles that do not use it."""
        p = self.uv[node]
        cand = np.where((self.lo[:, 0] <= p[0]) & (self.hi[:, 0] >= p[0]) & (self.lo[:, 1] <= p[1]) & (self.hi[:, 1] >= p[1]))[0]
        t = self.tri[cand]
        t = t[~(t == node).any(axis=1)]
        if len(t) == 0:
            return True
        o, d, P = self.P[node], self.d, self.P
        a = P[t[:, 0]]
        e1, e2 = P[t[:, 1]] - a, P[t[:, 2]] - a
        h = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, h)
        ok = np.abs(det) > 1e-12
        inv = np.zeros_like(det)
        inv[ok] = 1.0 / det[ok]
        sv = o - a
        u = np.einsum("ij,ij->i", sv, h) * inv
        q = np.cross(sv, e1)
        v = (q @ d) * inv
        tt = np.einsum("ij,ij->i", e2, q) * inv
        return not bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-4)).any())

    def shown(self, node, min_facing=0.2):
        return bool(self.facing[node] > min_facing) and self.unobstructed(node)


def pick_camera(P, tri, hot_nodes, cameras=None):
    """Isometric camera that shows the most of the listed surface vertices (the highest values of the plotted field,
    hottest first): unobstructed and facing the camera. A camera that shows the peak vertex itself is preferred.
    Returns (az, el) and a short record."""
    cams = cameras or ISO_CAMERAS
    best = None
    for k, (az, el) in enumerate(cams):
        oc = Occlusion(P, tri, camera_dir(az, el))
        peak = oc.shown(hot_nodes[0])
        score = sum(oc.shown(n) for n in hot_nodes)
        key = (peak, score, -k)
        if best is None or key > best[0]:
            best = (key, (az, el), {"view_az_el": [az, el], "peak_shown": bool(peak), "hot_nodes_shown": int(score),
                                    "hot_nodes_tested": int(len(hot_nodes))})
    return best[1], best[2]


def nice_scale(umax, target):
    """Deformation scale factor of the form 1, 2 or 5 x 10^n that brings umax close to target (mm)."""
    raw = target / max(umax, 1e-30)
    e = math.floor(math.log10(raw))
    m = raw / 10 ** e
    return (1 if m < 1.5 else 2 if m < 3.5 else 5 if m < 7.5 else 10) * 10 ** e


def jdump(obj, fn):
    def conv(o):
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    with open(fn, "w") as f:
        json.dump(obj, f, indent=1, default=conv)
        f.write("\n")
