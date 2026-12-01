"""Shared set-up for the drop and fatigue studies of the PURSUIT-1 frame (sim/fe_extra).

Reuses the mesh, deck and result-reading code of the frame study in sim/fe (fe_common.py, frame_cases.py) read-only,
and points every output at sim/fe_extra/work. CalculiX runs on two threads (OMP_NUM_THREADS=2) unless the caller sets
another value.

Units: mm, N, tonne, s (stress in MPa, energy in N mm = mJ). Material as in sim/fe: PLA, E 3000 MPa, Poisson 0.35,
density 1.24 g/cm3, isotropic and linear (est).
"""
import json
import math
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "2")
HERE = os.path.dirname(os.path.abspath(__file__))
FE_DIR = os.path.join(HERE, "..", "fe")
sys.path.insert(0, os.path.abspath(FE_DIR))

import numpy as np                      # noqa: E402

import fe_common as c                   # noqa: E402  (sim/fe, read only)
import frame_cases as fc                # noqa: E402  (sim/fe, read only)

WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)
c.WORK = WORK                           # Frame() and mesh_frame.main() read c.WORK at call time
c.THREADS = int(os.environ["OMP_NUM_THREADS"])
FIG = os.path.join(HERE, "..", "..", "docs", "record", "fig")
TAG = "main"                            # the 0.3 to 1.2 mm reference mesh of sim/fe (366k nodes, solves in SPOOLES)
N_EXTRA = 400                           # room for reference, rotation and mass nodes after the mesh nodes

G = 9.81e3                              # mm/s2


def log(*a):
    c.log(*a)


def run(job):
    """CalculiX on work/<job>.inp with two threads; returns the solve time (s)."""
    return c.run_ccx(job, cwd=WORK)


def jdump(obj, name):
    c.jdump(obj, os.path.join(WORK, name) if not os.path.isabs(name) else name)


def jload(name):
    return json.load(open(os.path.join(WORK, name)))


# ====================================================================================================================
# geometry helpers on the mesh
# ====================================================================================================================
def motor_frame(i):
    """Centre (x, y), outward diagonal unit vector s and hoop unit vector t of motor i (0-based)."""
    mx, my, a = c.MOTORS[i]
    s = np.array([math.cos(a), math.sin(a), 0.0])
    t = np.array([-math.sin(a), math.cos(a), 0.0])
    return np.array([mx, my, 0.0]), s, t


def azimuth_dir(i, az_deg):
    """Outward radial unit vector of guard i at azimuth az_deg from its outboard diagonal point."""
    mx, my, a = c.MOTORS[i]
    b = a + math.radians(az_deg)
    return np.array([math.cos(b), math.sin(b), 0.0])


def boundary_nodes(fr):
    return np.unique(fr.f6)


PATCH_HALF_ARC = 2.5        # mm: a 5 mm long contact patch along the guard, as the squeeze patch of sim/fe
PATCH_DEPTH = {"bottom": 0.5, "nose": 0.1}   # mm inward from the outermost radius that the patch takes


def guard_patch(fr, i, az_deg, where, half_arc=PATCH_HALF_ARC, depth=None):
    """Surface nodes of guard i at azimuth az_deg where a floor touches it first.

    where = "bottom": the outer edge of the bed face (the guard flange, z = 0): bed-face nodes within `depth` (0.5 mm)
            of the largest radius at z = 0, over +-half_arc of arc;
    where = "nose":   the outermost band of the lip (the largest radius of the guard, 29.55 mm at z 14.6 to 14.8):
            nodes within `depth` (0.1 mm) of it.
    Returns zero-based node ids and the outermost radius found."""
    depth = PATCH_DEPTH[where] if depth is None else depth
    surf = boundary_nodes(fr)
    mx, my, a = c.MOTORS[i]
    p = fr.xyz[surf]
    dx, dy = p[:, 0] - mx, p[:, 1] - my
    r = np.hypot(dx, dy)
    th = (np.arctan2(dy, dx) - (a + math.radians(az_deg)) + np.pi) % (2 * np.pi) - np.pi
    arc = th * r
    win = (np.abs(arc) < half_arc + 0.5) & (r > 25.0) & (r < 31.0)
    if where == "bottom":
        win &= p[:, 2] < 0.01
    rmax = r[win].max()
    sel = win & (r > rmax - depth - 1e-6) & (np.abs(arc) <= half_arc)
    return surf[sel], float(rmax)


def patch_point(fr, i, az_deg, where):
    """Mean position of a contact patch (mm)."""
    ids, _ = guard_patch(fr, i, az_deg, where)
    return fr.xyz[ids].mean(0)


def foot_nodes(fr, i):
    return fr.nodes_of(fr.foot_faces(i))


# ====================================================================================================================
# mass model of the whole aircraft (110.2 g, docs/deploy/DEPLOY_CORE.md section 3)
# ====================================================================================================================
MASS_LIST_G = {                        # (spec) masses of DEPLOY_CORE.md section 3, grouped by where they sit
    "frame (mesh)": None,              # from the mesh volume x 1.24 g/cm3 (23.57 g; CAD 23.56 g)
    "feet": 0.42,                      # checks.json mass_g.feet, at the four foot rings
    "cell + leads, tabs, cell-side XT30": 47.0 + 2.0,
    "motors": 4 * 3.45,
    "props": 4 * 0.5,
    "AIO + XT30 pigtail": 4.13 + 1.8,  # on the four standoff tops
    "XIAO": 3.0,                       # under the plate, -y
    "flow sensor": 2.0,                # under the plate, +y
    "C04 camera": 2.74,                # in the nose cradle
    "canopy": 3.7,                     # on the four latch arms
    "wire, screws, VTX antenna, strip": 3.0 + 0.5 + 0.5,   # smeared over the core plate
}


def lumped_sets(fr):
    """Node sets (zero-based) that carry smeared masses, from the geometry of params.json (legacy sets of sim/fe)."""
    x, y, z = fr.xyz[:fr.n, 0], fr.xyz[:fr.n, 1], fr.xyz[:fr.n, 2]
    s = fc.legacy_sets(fr)
    out = {"standoffs": fr.nodes_of(fr.standoff_faces()), "xiao": s["xiao"], "flow": s["flow"], "cam": s["cam"]}
    surf = boundary_nodes(fr)
    xs, ys, zs = fr.xyz[surf, 0], fr.xyz[surf, 1], fr.xyz[surf, 2]
    P = c.P
    arm = ((np.abs(np.abs(ys) - P["latch_y"]) <= P["latch_arm_w"] / 2 + 0.05) & (np.abs(xs) >= P["latch_arm_x0"] - 0.05)
           & (np.abs(xs) <= P["latch_arm_x1"] + 0.05) & (zs > P["latch_nub_z0"] - 0.5))
    out["latch_arms"] = surf[arm]
    core = (np.abs(xs) < P["core_x"] / 2 - 2) & (np.abs(ys) < P["core_y"] / 2 - 2) & (np.abs(zs - c.T) < 0.02)
    out["core_top"] = surf[core]
    feet = np.concatenate([foot_nodes(fr, i) for i in range(4)])
    out["feet"] = feet
    return {k: np.unique(v) for k, v in out.items()}


def frame_mass_points(fr):
    """Element centroids and masses (tonne) of the printed frame."""
    v = c.tet_volumes(fr.xyz, fr.tet10)
    cen = fr.xyz[fr.tet10[:, :4]].mean(axis=1)
    return cen, v * c.RHO


def aircraft_points(fr):
    """The whole aircraft as point masses (tonne) for the rigid-body properties: frame elements, the cell and motor
    cylinders (six points each, inertia of a solid cylinder), props at the blade plane, smeared items at their node
    sets."""
    pts, ms, tags = [], [], []
    cen, m = frame_mass_points(fr)
    pts.append(cen); ms.append(m); tags += ["frame"] * len(m)
    sets = lumped_sets(fr)
    cg_cell = np.array([0.0, 0.0, c.Z_CELL])
    for o, mm in fc.cyl_points(49.0e-6, c.R_CELL, c.L_CELL, "y"):
        pts.append((cg_cell + o)[None]); ms.append(np.array([mm])); tags.append("cell")
    for (mx, my, _) in c.MOTORS:
        cg = np.array([mx, my, c.T + c.MOTOR_H / 2])
        for o, mm in fc.cyl_points(3.45e-6, c.MOTOR_BASE_R, c.MOTOR_H, "z"):
            pts.append((cg + o)[None]); ms.append(np.array([mm])); tags.append("motor")
        for o in prop_offsets():
            pts.append((np.array([mx, my, c.Z_PROP]) + o)[None]); ms.append(np.array([0.5e-6 / 4])); tags.append("prop")
    for name, key in (("AIO + XT30 pigtail", "standoffs"), ("XIAO", "xiao"), ("flow sensor", "flow"),
                      ("C04 camera", "cam"), ("canopy", "latch_arms"), ("wire, screws, VTX antenna, strip", "core_top"),
                      ("feet", "feet")):
        ids = sets[key]
        pts.append(fr.xyz[ids]); ms.append(np.full(len(ids), MASS_LIST_G[name] * 1e-6 / len(ids))); tags += [name] * len(ids)
    return np.vstack(pts), np.concatenate(ms), tags


def prop_offsets():
    """Four points that give a 2-blade 50.8 mm prop of 0.5 g its mass and a disc-like inertia about a diameter."""
    r = c.R_PROP / 2
    return [np.array(o, dtype=float) for o in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0))]


def rigid_properties(fr):
    """Mass (tonne), CG (mm) and inertia tensor about the CG (tonne mm2) of the whole aircraft."""
    P, m, _ = aircraft_points(fr)
    M = m.sum()
    cg = (P * m[:, None]).sum(0) / M
    d = P - cg
    I = np.zeros((3, 3))
    r2 = (d ** 2).sum(1)
    for a in range(3):
        for b in range(3):
            I[a, b] = (m * ((r2 if a == b else 0.0) - d[:, a] * d[:, b])).sum()
    # the cell cylinder's own inertia is in its six points; motors likewise
    return M, cg, I


def effective_mass(M, cg, I, r_contact, n):
    """Mass seen at a contact point along the unit direction n for a rigid body hit there (no friction)."""
    r = np.asarray(r_contact, dtype=float) - cg
    rxn = np.cross(r, n)
    return 1.0 / (1.0 / M + rxn @ np.linalg.solve(I, rxn))


# ====================================================================================================================
# stress fields: in-plane and across-layer measures (the frame prints flat: layers are the x-y planes)
# ====================================================================================================================
def inplane_principal(S):
    """Largest in-plane principal stress (of sxx, syy, sxy), the direction along the layers. S columns: xx yy zz xy yz zx."""
    a, b, t = S[:, 0], S[:, 1], S[:, 3]
    return 0.5 * (a + b) + np.sqrt(0.25 * (a - b) ** 2 + t ** 2)


def across_normal(S):
    return S[:, 2]


def across_shear(S):
    return np.hypot(S[:, 4], S[:, 5])


def node_volume(fr):
    """Element volume shared equally between the four corner nodes (mid-side nodes carry none)."""
    w = np.zeros(fr.n)
    v = c.tet_volumes(fr.xyz, fr.tet10)
    for k in range(4):
        np.add.at(w, fr.tet10[:, k], v / 4.0)
    return w


def p_volume(values, vol, v0):
    """Hot-spot value: the level exceeded in a material volume v0 (mm3) among the given nodes (corner nodes carry the
    volume). Mesh-robust where a single-node peak is not."""
    o = np.argsort(-values)
    cw = np.cumsum(vol[o])
    k = int(np.searchsorted(cw, v0))
    k = min(k, len(o) - 1)
    return float(values[o][k]), int(o[k])
