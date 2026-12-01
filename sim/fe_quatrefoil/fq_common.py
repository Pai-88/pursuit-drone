"""Shared set-up for the finite-element study of the Quatrefoil r3 frame (PURSUIT-1 final body).

Prediction only: nothing of this body is printed or tested. Units: mm, N, tonne, s (stress in MPa, energy in mJ).

Sources reused, read only:
  sim/fe/fe_common.py        straight-sided C3D10 from gmsh tets, boundary faces, consistent face loads, frd reader,
                             von Mises; material values (PLA, E 3000 MPa, Poisson 0.35, 1.24 g/cm3, est)
  sim/fe/frame_cases.py      six-point cylinder inertia, *EQUATION writer, carried point masses
  sim/fe_extra/xcommon.py    stress split by the print layers, node volumes, hot-spot level (0.1 mm3)
  sim/fe_extra/dynamic_flat.py  linear rigid bodies as *EQUATION (a *RIGID BODY is a nonlinear MPC in CalculiX)
  docs/record/notes/drop_fatigue.md section 2   strength of printed PLA along and across the layers (est)
  cad/concepts2/quatrefoil_r3/build/r3_layout.py, r3_build.py, r3_cg.py, body_mass.json   geometry and masses
The functions copied from sim/fe are copied, not imported, so that this folder does not depend on frame B's params.json.
"""
import json
import math
import mmap
import os
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
# FQ_VARIANT=r3 (default) or r5: which body. r5 = r3 with R 1.5 / R 0.5 fillets at the hub-rim spoke roots
# (cad/concepts2/quatrefoil_r5/README.md); its results go to work_r5/ and figs_r5/
VARIANT = os.environ.get("FQ_VARIANT", "r3")
WORK = os.path.join(HERE, "work" if VARIANT == "r3" else f"work_{VARIANT}")
FIGS = os.path.join(HERE, "figs" if VARIANT == "r3" else f"figs_{VARIANT}")
os.makedirs(WORK, exist_ok=True)
os.makedirs(FIGS, exist_ok=True)
CADDIR = os.path.join(REPO, "cad", "concepts2", f"quatrefoil_{VARIANT}")
STEP_ASM = os.path.join(CADDIR, f"quatrefoil_{VARIANT}_assembly.step")
FRAME_STEP = os.path.join(WORK, f"frame_{VARIANT}.step")    # the frame solid, written by extract_frame.py
BIN = os.environ.get("FE_BIN", "/Applications/FreeCAD.app/Contents/Resources/bin")
GMSH = os.path.join(BIN, "gmsh")
CCX = os.path.join(BIN, "ccx")
FREECADCMD = os.path.join(BIN, "freecadcmd")
PVBATCH = os.environ.get("PVBATCH", "/Applications/ParaView-6.2.1.app/Contents/bin/pvbatch")
THREADS = 2                                                   # OpenFOAM holds the other cores
G = 9.81e3                                                    # mm/s2

# ---- material (est), as sim/fe/fe_common.py ------------------------------------------------------------------------
E_MPA = 3000.0
NU = 0.35
RHO = 1.24e-9                       # t/mm3
# strength of printed PLA, docs/record/notes/drop_fatigue.md section 2 (est): low, central, high
STRENGTH = {"inplane": {"low": 39.0, "central": 45.0, "high": 54.0},
            "across": {"low": 20.0, "central": 27.0, "high": 35.0}}      # interface shear taken equal to across

# ---- geometry (r3_layout.py, r3_build.py hub_units and stage_hubs) -------------------------------------------------
S_ARM = 114.0 / 2 / math.sqrt(2)                                   # 40.305
MOTORS = [(S_ARM, S_ARM, 45.0), (-S_ARM, S_ARM, 135.0), (-S_ARM, -S_ARM, 225.0), (S_ARM, -S_ARM, 315.0)]
R_HUB, T_HUB = 7.05, 1.6           # hub disc radius, thickness (z 0 to 1.6)
R_BORE = 1.75                      # centre hole
R_SC, R_SCREW = 3.3, 0.9           # screw circle, clearance hole radius (M1.4 x 3 machine screws, docs/BOM.csv)
R_HEAD = 1.3                       # M1.4 pan head radius, dk 2.6 (est)
SCREW_ANG = (45.0, 165.0, 285.0)   # deg added to the motor's diagonal angle
R_PIN, PIN_R, PIN_Z = 4.5, 0.75, (1.5, 2.6)
R_BASE = 6.75                      # motor base radius (r3_build.py bought(): motor cylinder r 6.75 from z 1.6)
Z_MOTOR_CG, Z_PROP, Z_SCREWS = 6.2, 11.6, 1.1   # r3_cg.py
MOTOR_H = 9.2                      # motor cylinder z 1.6 to 10.8
R_PROP = 25.4
SPOKE_R = (6.95, 26.65)
RI, WT = 26.25, 0.77               # duct throat radius, inboard duct wall
BOSS = [(sx * 19.6, sy * 19.6) for sx in (1, -1) for sy in (1, -1)]
BOSS_PILOT_R = 0.55                # tray screw pilot, z 0.5 to 3.7
LIGAMENT_T_CAD = 0.66              # (calc) walls.json, the CAD wall-thickness check
LIGAMENT_T_NOM = R_SC - R_SCREW - R_BORE   # 0.65 (calc from the r3_build.py dimensions)


def pin_centres(i):
    mx, my, _ = MOTORS[i]
    pa = 0.0 if i in (0, 2) else 90.0
    q = math.radians(pa)
    return [(mx + sg * R_PIN * math.cos(q), my + sg * R_PIN * math.sin(q)) for sg in (-1, 1)]


def screw_centres(i):
    mx, my, a = MOTORS[i]
    return [(mx + R_SC * math.cos(math.radians(a + k)), my + R_SC * math.sin(math.radians(a + k))) for k in SCREW_ANG]


# ---- masses (g), r3_cg.py with the CAD body masses of body_mass.json ---------------------------------------------
def mass_items():
    """(name, g, x, y, z) of every item of the 128.27 g aircraft, from r3_cg.py with body_mass.json."""
    bdir = os.path.join(CADDIR, "build")
    sys.path.insert(0, bdir)
    cwd = os.getcwd()
    try:
        os.chdir(bdir)
        import importlib
        cgmod = importlib.import_module(f"{VARIANT}_cg")
        B = json.load(open("body_mass.json"))
        n = dict(shell="frame", cap="cap", tray="tray", adapter="adapter", tail_pin="tail pin", xiao_retainer="XIAO retainer")
        body = {n[k]: (B["g"][k], *B["com"][k]) for k in B["g"]}
        return [tuple(v) for v in cgmod.items(body)]
    finally:
        os.chdir(cwd)


MOTOR_UNIT_G = {"motor": 3.45, "screws": 0.09, "prop": 0.5}        # r3_cg.py: 13.8, 0.36, 2.0 for four
CAP_GROUP = ("cap", "tail pin")
FRAME_ITEMS = ("frame",)
MOTOR_ITEMS = ("motors", "motor screws", "props")
# own extent of the larger payload items (est, from r3_layout.py and the carrier outline): box dimensions x, y, z (mm)
BOXES = {"pack 1": (65.0, 18.9, 9.0), "pack 2": (65.0, 18.9, 9.0), "tray": (150.0, 115.0, 0.8),
         "MaixCAM": (23.0, 36.0, 5.7), "Matrix": (29.5, 29.5, 5.5), "carrier PCB": (30.0, 71.8, 0.8)}


def payload_props():
    """Mass (g), centre (mm) and inertia tensor about it (g mm2) of everything the tray carries into the four bosses."""
    m, P, I_own = [], [], np.zeros((3, 3))
    for name, g, x, y, z in mass_items():
        if name in FRAME_ITEMS or name in MOTOR_ITEMS or name in CAP_GROUP:
            continue
        m.append(g)
        P.append((x, y, z))
        if name in BOXES:
            a, b, c = BOXES[name]
            I_own += g / 12.0 * np.diag([b * b + c * c, a * a + c * c, a * a + b * b])
    m, P = np.array(m), np.array(P, dtype=float)
    M = m.sum()
    cg = (m[:, None] * P).sum(0) / M
    d = P - cg
    I = I_own + np.einsum("i,ij->", m, d * d) * np.eye(3) - np.einsum("i,ia,ib->ab", m, d, d)
    return float(M), cg, I


def cap_props():
    items = {n: (g, np.array((x, y, z))) for n, g, x, y, z in mass_items()}
    g = sum(items[k][0] for k in CAP_GROUP)
    cg = sum(items[k][0] * items[k][1] for k in CAP_GROUP) / g
    return g, cg


def six_points(m, cg, I):
    """Six point masses that reproduce mass m, centre cg and inertia tensor I (any consistent units)."""
    w, V = np.linalg.eigh(I)
    J = 0.5 * w.sum() - w                     # second moments along the principal axes
    J = np.maximum(J, 1e-9 * w.sum())
    pts = []
    for k in range(3):
        d = math.sqrt(3.0 * J[k] / m)
        for sg in (-1, 1):
            pts.append((np.asarray(cg, dtype=float) + sg * d * V[:, k], m / 6.0))
    return pts


def cyl_points(m, r, length, axis):
    """sim/fe/frame_cases.py: six point masses with the mass and inertia of a solid cylinder about its centre."""
    a = r * math.sqrt(3) / 2
    b = length / 2
    off = {"z": [(a, 0, 0), (-a, 0, 0), (0, a, 0), (0, -a, 0), (0, 0, b), (0, 0, -b)]}[axis]
    return [(np.array(o, dtype=float), m / 6.0) for o in off]


def prop_offsets():
    """sim/fe_extra/xcommon.py: four points that give a 50.8 mm 2-blade prop a disc-like inertia."""
    r = R_PROP / 2
    return [np.array(o, dtype=float) for o in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0))]


def motor_points(i):
    """Carried points (xyz, tonne) of motor unit i: motor cylinder, prop, screws."""
    mx, my, _ = MOTORS[i]
    cg = np.array([mx, my, Z_MOTOR_CG])
    pts = [(cg + o, mm * 1e-6) for o, mm in cyl_points(MOTOR_UNIT_G["motor"], R_BASE, MOTOR_H, "z")]
    pts += [(np.array([mx, my, Z_PROP]) + o, MOTOR_UNIT_G["prop"] * 1e-6 / 4) for o in prop_offsets()]
    pts += [(np.array([mx, my, Z_SCREWS]), MOTOR_UNIT_G["screws"] * 1e-6)]
    return pts


# ---- loads (spec, calc) -------------------------------------------------------------------------------------------
T_HOVER = 0.298            # N per rotor at 128.27 g (calc from the hover CFD, docs/record/notes/cfd.md section 6)
AIRFRAME_CFD_AT_032 = {"ducts": 0.0920, "canopy": 0.0271, "core": 0.0115, "spokes": -0.0508, "bells": -0.0078}  # N, (CFD) at 0.32 N per disk
# rotor torque: Q/T is constant for a fixed-pitch prop (C_Q/C_T); BEMT nominal 1.17e-3 N m at 24.25 gf and 4.94e-3 N m
# at 107 gf (sim/duct_cfd/bemt_gf2015.json) give 1.47 and 4.21 N mm at 30.4 and 91.2 gf (calc)
Q_HOVER_NMM = 1.17 * (30.4 / 24.25)
Q_FULL_NMM = 4.94 * (91.2 / 107.0)
# rotor speed (calc): BEMT nominal 26,066 rpm at 24.25 gf and 36,588 rpm at 50 gf, power law between them, at 30.4 gf;
# the BEMT spread (rpm_min to rpm_max at 24.25 gf, 23,606 to 31,668) scaled the same way
RPM_PTS = {"g": (24.25, 50.0, 107.0), "rpm": (26066.05, 36588.20, 52895.18)}


def rotor_rpm(gf):
    g, r = RPM_PTS["g"], RPM_PTS["rpm"]
    k = 0 if gf <= g[1] else 1
    e = math.log(r[k + 1] / r[k]) / math.log(g[k + 1] / g[k])
    return r[k] * (gf / g[k]) ** e
SPIN = (1, -1, 1, -1)                           # rotor spin sign about +z (reaction torque on the frame is opposite)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ====================================================================================================================
# mesh helpers (copied from sim/fe/fe_common.py)
# ====================================================================================================================
def read_msh_tets(fn):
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
    tets = []
    for l in L[j + 2:j + 2 + m]:
        p = l.split()
        if p[1] == "4":
            nt = int(p[2])
            tets.append(p[3 + nt:3 + nt + 4])
    return xyz, lut[np.array(tets, dtype=np.int64)]


def tet_volumes(xyz, tet):
    p = xyz[tet[:, :4]]
    return np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), p[:, 3] - p[:, 0]) / 6.0


EDGES = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))


def tet4_to_tet10(xyz, tet):
    used = np.unique(tet)
    lut = np.full(len(xyz), -1, dtype=np.int64)
    lut[used] = np.arange(len(used))
    xyz = xyz[used]
    tet = lut[tet]
    v = tet_volumes(xyz, tet)
    flip = v < 0
    tet[flip] = tet[flip][:, [0, 2, 1, 3]]
    n = len(xyz)
    e = np.stack([np.sort(tet[:, list(p)], axis=1) for p in EDGES], axis=1)
    key = e[..., 0] * n + e[..., 1]
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    mid = n + inv.reshape(-1, 6)
    xyz10 = np.vstack([xyz, 0.5 * (xyz[uniq // n] + xyz[uniq % n])])
    return xyz10, np.hstack([tet, mid]), n


FACE_C = ((0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2))
FACE_M = ((6, 5, 4), (4, 8, 7), (5, 9, 8), (7, 9, 6))


def boundary_faces(tet10):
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
    a, b, c = xyz[f6[:, 0]], xyz[f6[:, 1]], xyz[f6[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    return (a + b + c) / 3.0, n / (2 * area[:, None]), area


def consistent_face_loads(xyz, f6, traction):
    """Uniform traction on straight six-node triangles: a third of each face's resultant on each mid-side node."""
    _, _, area = face_geometry(xyz, f6)
    out = {}
    t = np.asarray(traction, dtype=float)
    for row, a in zip(f6, area):
        for nmid in row[3:]:
            out[int(nmid)] = out.get(int(nmid), 0.0) + t * a / 3.0
    return out


def node_volume(xyz, tet10, n):
    """sim/fe_extra/xcommon.py: element volume shared between the four corner nodes."""
    w = np.zeros(n)
    v = tet_volumes(xyz, tet10)
    for k in range(4):
        np.add.at(w, tet10[:, k], v / 4.0)
    return w


def body_force_weights(xyz, tet10, n):
    """Consistent nodal weights (mm3) of a uniform body force on straight-sided C3D10: corners -V/20, mid-sides V/5."""
    w = np.zeros(n)
    v = tet_volumes(xyz, tet10)
    for k in range(4):
        np.add.at(w, tet10[:, k], -v / 20.0)
    for k in range(4, 10):
        np.add.at(w, tet10[:, k], v / 5.0)
    return w


class Mesh:
    def __init__(self, tag):
        d = np.load(os.path.join(WORK, f"mesh_{tag}.npz"))
        self.tag, self.xyz, self.tet10, self.f6 = tag, d["xyz"], d["tet10"], d["f6"]
        self.n = len(self.xyz)
        self.cen, self.nrm, self.area = face_geometry(self.xyz, self.f6)

    def nodes_of(self, faces):
        return np.unique(self.f6[faces])

    def polar(self, i, pts=None):
        """Radius and angle about motor i's axis, of face centroids (default) or the given points."""
        p = self.cen if pts is None else pts
        mx, my, _ = MOTORS[i]
        return np.hypot(p[:, 0] - mx, p[:, 1] - my), np.arctan2(p[:, 1] - my, p[:, 0] - mx)

    # ---- surface patches ----------------------------------------------------------------------------------------
    def hub_top(self, i):
        """Hub top face under the motor base (z 1.6, r < 6.75), the motor's seat."""
        r, _ = self.polar(i)
        return np.where((self.nrm[:, 2] > 0.99) & (abs(self.cen[:, 2] - T_HUB) < 0.02) & (r < R_BASE))[0]

    def head_annuli(self, i):
        """Hub underside under the three screw heads (r 0.9 to 1.3 about each screw axis, z 0)."""
        sel = np.zeros(len(self.cen), dtype=bool)
        for sx, sy in screw_centres(i):
            rr = np.hypot(self.cen[:, 0] - sx, self.cen[:, 1] - sy)
            sel |= (rr < R_HEAD) & (rr > R_SCREW - 0.05)
        return np.where(sel & (self.nrm[:, 2] < -0.99) & (abs(self.cen[:, 2]) < 0.02))[0]

    def pin_faces(self, i):
        """Side faces of the two hub pins above the hub top (where the motor base bears on them)."""
        sel = np.zeros(len(self.cen), dtype=bool)
        for px, py in pin_centres(i):
            rr = np.hypot(self.cen[:, 0] - px, self.cen[:, 1] - py)
            sel |= (abs(rr - PIN_R) < 0.05) & (self.cen[:, 2] > T_HUB + 0.02)
        return np.where(sel & (abs(self.nrm[:, 2]) < 0.2))[0]

    def spoke_faces(self, i):
        r, _ = self.polar(i)
        return np.where((r > R_HUB + 0.1) & (r < RI - 0.3) & (self.cen[:, 2] > -0.01) & (self.cen[:, 2] < 6.0))[0]

    def lip_faces(self, i):
        """Upward-facing lip of guard i (z above 12.6, r 26 to 30.5 about the motor axis)."""
        r, _ = self.polar(i)
        return np.where((self.nrm[:, 2] > 0.3) & (self.cen[:, 2] > 12.6) & (r > 26.0) & (r < 30.6))[0]

    def boss_bores(self):
        """Pilot bores of the four tray-screw bosses (r 0.55), one face list per boss."""
        out = []
        for bx, by in BOSS:
            rr = np.hypot(self.cen[:, 0] - bx, self.cen[:, 1] - by)
            radial_in = -((self.cen[:, 0] - bx) * self.nrm[:, 0] + (self.cen[:, 1] - by) * self.nrm[:, 1]) / np.maximum(rr, 1e-9)
            out.append(np.where((rr < BOSS_PILOT_R + 0.02) & (rr > 0.6 * BOSS_PILOT_R) & (radial_in > 0.8)
                                & (self.cen[:, 2] > 0.9) & (self.cen[:, 2] < 3.65))[0])
        return out

    def underside(self):
        """Faces of the bed face, z = 0, facing down: what a flat hard floor touches."""
        return np.where((self.nrm[:, 2] < -0.99) & (abs(self.cen[:, 2]) < 0.01))[0]

    def traction_loads(self, faces, force):
        a = self.area[faces].sum()
        loads = consistent_face_loads(self.xyz, self.f6[faces], np.asarray(force, dtype=float) / a)
        return loads, float(a)


def mesh_quality(xyz, tet10):
    p = xyz[tet10[:, :4]]
    vol = tet_volumes(xyz, tet10)
    el = np.stack([np.linalg.norm(p[:, a] - p[:, b], axis=1) for a, b in EDGES], axis=1)
    return 6 * np.sqrt(2) * vol / np.sqrt((el ** 2).mean(axis=1)) ** 3, el


# ====================================================================================================================
# CalculiX decks
# ====================================================================================================================
def write_mesh_inp(fn, xyz, tet10):
    with open(fn, "w") as f:
        f.write("** PURSUIT-1 Quatrefoil r3 frame, mm N t s. PLA (est), isotropic linear.\n*NODE, NSET=NALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(xyz) + 1), xyz], fmt="%d,%.9f,%.9f,%.9f")
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        np.savetxt(f, np.c_[np.arange(1, len(tet10) + 1), tet10 + 1], fmt="%d", delimiter=",")
        f.write(f"*MATERIAL, NAME=PLA\n*ELASTIC\n{E_MPA:.1f},{NU}\n*DENSITY\n{RHO:.4e}\n"
                "*SOLID SECTION, ELSET=EALL, MATERIAL=PLA\n")


def nset(name, ids):
    ids = [int(i) for i in ids]
    lines = [f"*NSET, NSET={name}"] + [",".join(map(str, ids[k:k + 12])) for k in range(0, len(ids), 12)]
    return "\n".join(lines) + "\n"


def cload(forces):
    out = ["*CLOAD"]
    for n, f in sorted(forces.items()):
        for d in range(3):
            if abs(f[d]) > 1e-14:
                out.append(f"{n},{d + 1},{f[d]:.9e}")
    return "\n".join(out) + "\n"


def equation(terms):
    """sim/fe/frame_cases.py: *EQUATION card, dependent term first."""
    t = [x for x in terms if abs(x[2]) > 1e-12]
    lines = [",".join(f"{a},{b},{cf:.10e}" for a, b, cf in t[k:k + 4]) for k in range(0, len(t), 4)]
    return f"*EQUATION\n{len(t)}\n" + "\n".join(lines) + "\n"


def rigid_rows(node1, xyz, ref, rot, ref_xyz):
    """u_node = u_ref + phi x d as three linear equations (sim/fe_extra/dynamic_flat.py linear_rigid)."""
    d = np.asarray(xyz, dtype=float) - np.asarray(ref_xyz, dtype=float)
    rows = ((1, ((2, d[2]), (3, -d[1]))), (2, ((3, d[0]), (1, -d[2]))), (3, ((1, d[1]), (2, -d[0]))))
    return "".join(equation([(node1, dof, 1.0), (ref, dof, -1.0)] + [(rot, rd, -cf) for rd, cf in rterms]) for dof, rterms in rows)


class Deck:
    """Extra nodes, sets, linear rigid bodies, carried masses and point masses on top of the mesh include."""

    def __init__(self, ms, include):
        self.ms, self.include, self.extra, self.parts, self.mass = ms, include, [], [], []

    def node(self, p):
        self.extra.append(np.asarray(p, dtype=float))
        return self.ms.n + len(self.extra)

    def rigid(self, nodes0, ref_xyz):
        """Mesh nodes tied to a rigid body (linear equations). Returns (ref, rot) node ids, 1-based."""
        ref, rot = self.node(ref_xyz), self.node(ref_xyz)
        self.parts.append("".join(rigid_rows(int(n) + 1, self.ms.xyz[n], ref, rot, ref_xyz) for n in nodes0))
        return ref, rot

    def carried(self, ref, rot, ref_xyz, points):
        ids = []
        for xyz, m in points:
            nid = self.node(xyz)
            self.parts.append(rigid_rows(nid, xyz, ref, rot, ref_xyz))
            self.mass.append((nid, m))
            ids.append(nid)
        return ids

    def text(self):
        ne = len(self.ms.tet10)
        out = [f"*INCLUDE, INPUT={self.include}\n"]
        if self.extra:
            out.append("*NODE, NSET=NEXTRA\n" + "".join(f"{self.ms.n + k + 1},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n"
                                                         for k, p in enumerate(self.extra)))
        out += self.parts
        if self.mass:
            out.append("*ELEMENT, TYPE=MASS, ELSET=EMASS\n" + "".join(f"{ne + k + 1},{nid}\n" for k, (nid, _) in enumerate(self.mass)))
            for k, (nid, m) in enumerate(self.mass):
                out.append(f"*ELSET, ELSET=EM{k + 1}\n{ne + k + 1}\n*MASS, ELSET=EM{k + 1}\n{m:.9e}\n")
        return "".join(out)


def run_ccx(job, cwd=WORK):
    env = dict(os.environ, OMP_NUM_THREADS=str(THREADS), CCX_NPROC_EQUATION_SOLVER=str(THREADS),
               CCX_NPROC_RESULTS=str(THREADS), CCX_NPROC_STIFFNESS=str(THREADS))
    t0 = time.time()
    with open(os.path.join(cwd, job + ".log"), "w") as lg:
        rc = subprocess.call([CCX, "-i", job], cwd=cwd, stdout=lg, stderr=subprocess.STDOUT, env=env)
    txt = open(os.path.join(cwd, job + ".log")).read()
    ok = rc == 0 and "Job finished" in txt and "*ERROR" not in txt
    log(f"ccx {job}: rc {rc}, {'finished' if ok else 'FAILED'}, {time.time() - t0:.0f} s")
    if not ok:
        sys.exit(f"CalculiX failed on {job}: see {os.path.join(cwd, job + '.log')}")
    return time.time() - t0


# ====================================================================================================================
# results (sim/fe/fe_common.py)
# ====================================================================================================================
_FIX_EXP = re.compile(rb"(\d)([+-]\d{3})")


def _block_to_array(buf, start, ncomp):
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
        except ValueError:
            vals[:, k] = [float(_FIX_EXP.sub(rb"\1E\2", c)) for c in col]
    return ids, vals, end


def read_frd(fn, nn, want=("DISP", "STRESS"), only=None):
    """Result blocks as a list of steps [{'DISP': (nn, 3), 'STRESS': (nn, 6)}]. A new step starts at every DISP block.
    only: set of 0-based output indices to keep (the others are skipped, for large dynamic files)."""
    ncomp = {"DISP": 3, "STRESS": 6, "FORC": 3}
    steps, k = [], -1
    with open(fn, "rb") as fh:
        buf = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        pos = 0
        while True:
            pos = buf.find(b"\n -4  ", pos)
            if pos < 0:
                break
            name = buf[pos + 6:pos + 14].split()[0].decode()
            first = buf.find(b"\n -1", pos)
            if name == "DISP":
                k += 1
                if only is None or k in only:
                    steps.append({"index": k})
            if name in want and first > 0 and (only is None or k in only):
                ids, vals, end = _block_to_array(buf, first + 1, ncomp[name])
                arr = np.full((nn, ncomp[name]), np.nan)
                ok = ids <= nn
                arr[ids[ok] - 1] = vals[ok]
                steps[-1][name] = arr
                pos = end
            else:
                pos += 6
        buf.close()
    return steps


def frd_times(fn):
    """Step time of every DISP block (the '1PSTEP' / '100CL' header line before it)."""
    out = []
    with open(fn, "rb") as fh:
        buf = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        pos = 0
        last = None
        while True:
            p = buf.find(b"\n  100CL", pos)
            if p < 0:
                break
            line = buf[p + 1:buf.find(b"\n", p + 1)]
            last = float(line[12:24])
            q = buf.find(b"\n -4  ", p)
            if q > 0 and buf[q + 6:q + 10] == b"DISP":
                out.append(last)
            pos = p + 8
        buf.close()
    return out


def read_dat_eigen(fn):
    L = open(fn).read().split("\n")
    out = []
    for i, l in enumerate(L):
        if "E I G E N V A L U E   O U T P U T" in l:
            fq = []
            for l2 in L[i + 1:]:
                p = l2.split()
                if len(p) == 5 and p[0].isdigit():
                    fq.append(float(p[3]))
                elif fq and not p:
                    break
            out.append(np.array(fq))
    return out


def read_dat_blocks(fn):
    out, title, rows = [], None, []
    for l in open(fn):
        s = l.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith(("displacements", "forces", "total force", "step", "velocities")) or "for set" in low:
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
# stress measures (sim/fe/fe_common.py, sim/fe_extra/xcommon.py). The frame prints upright, 0.2 mm layers in x-y
# (print/P1_frame.3mf: identity transform), so in-plane = along the layers, szz = across them.
# ====================================================================================================================
def von_mises(S):
    return np.sqrt(0.5 * ((S[:, 0] - S[:, 1]) ** 2 + (S[:, 1] - S[:, 2]) ** 2 + (S[:, 2] - S[:, 0]) ** 2)
                   + 3.0 * (S[:, 3] ** 2 + S[:, 4] ** 2 + S[:, 5] ** 2))


def inplane_principal(S):
    a, b, t = S[:, 0], S[:, 1], S[:, 3]
    return 0.5 * (a + b) + np.sqrt(0.25 * (a - b) ** 2 + t ** 2)


def inplane_min(S):
    a, b, t = S[:, 0], S[:, 1], S[:, 3]
    return 0.5 * (a + b) - np.sqrt(0.25 * (a - b) ** 2 + t ** 2)


def across_normal(S):
    return S[:, 2]


def across_shear(S):
    return np.hypot(S[:, 4], S[:, 5])


def p_volume(values, vol, v0):
    """Level exceeded in material volume v0 (mm3) among the given nodes (sim/fe_extra/xcommon.py)."""
    o = np.argsort(-values)
    cw = np.cumsum(vol[o])
    k = min(int(np.searchsorted(cw, v0)), len(o) - 1)
    return float(values[o][k]), int(o[k])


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


def jload(name):
    return json.load(open(os.path.join(WORK, name)))
