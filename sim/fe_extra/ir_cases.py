"""Quasi-static drop cases with inertia relief: a unit floor force on each contact, balanced by the inertia of every
mass of the aircraft. CalculiX, two threads.

    python3 ir_cases.py                 every case
    python3 ir_cases.py IR_flat

The aircraft decelerates as a rigid body under the contact force F: a = F / m, angular acceleration
alpha = I^-1 sum (r_c - cg) x F_c. Each mass then carries the inertia force -m_i (a + alpha x (x_i - cg)): the frame
through its consistent mass matrix (exact for this linear field), the cell (49 g, bonded to the saddle seats) and each
motor with its prop (rigid on its seat) through their six or ten carried points, the board, XIAO, flow sensor, camera,
canopy, wiring and feet as smeared nodal masses (xcommon.MASS_LIST_G). The loads balance; a statically determinate
3-2-1 support on the core plate removes the rigid motion and its reactions are the check (they should be near zero).
The strain energy U = 1/2 sum f.u over all loads gives the compliance of the contact, c = 2 U / F^2: the spring of the
energy method.

Cases (1 N per contact, directions in body axes):
  IR_flat     the four foot rings, +z
  IR_foot1    foot ring 1 alone, +z
  IR_g1b_z    guard 1 bed-face edge at its outboard point, +z
  IR_g1b_in   the same patch, inward along the motor-1 diagonal
  IR_g1n_in   guard 1 lip nose at its outboard point, inward along the motor-1 diagonal (corner first)
  IR_nose_x   lip noses of guards 1 and 4 at their +x points, -x (nose first)
  IR_front_z  bed-face edges of guards 1 and 4 at their +x points, +z
  IR_front_x  the same patches, -x
Writes work/<case>.inp/.frd/.dat, work/<case>_meta.json and work/<case>_field.npz.
"""
import math
import os
import sys

import numpy as np

import drop_dynamic as dd
import static_cases as sc
import xcommon as x

c, fc = x.c, x.fc

CASES = {
    "IR_flat": [("foot", i, (0, 0, 1)) for i in range(4)],
    "IR_foot1": [("foot", 0, (0, 0, 1))],
    "IR_g1b_z": [("patch", "g1b_az0", "z")],
    "IR_g1b_in": [("patch", "g1b_az0", "in")],
    "IR_g1n_in": [("patch", "g1n_az0", "in")],
    "IR_nose_x": [("patch", "g1n_front", "-x"), ("patch", "g4n_front", "-x")],
    "IR_front_z": [("patch", "g1b_front", "z"), ("patch", "g4b_front", "z")],
    "IR_front_x": [("patch", "g1b_front", "-x"), ("patch", "g4b_front", "-x")],
}


def direction(key):
    s1 = x.motor_frame(0)[1]
    return {"z": np.array([0.0, 0.0, 1.0]), "in": -s1, "-x": np.array([-1.0, 0.0, 0.0])}[key]


class Model:
    """Deck pieces shared by all cases: rigid motors and cell with carried points, smeared masses, 3-2-1 support."""

    def __init__(self, fr):
        self.fr = fr
        self.dk = fc.Deck(fr)
        self.points = []            # (node id 1-based, xyz, mass t): carried points on extra nodes
        rigid_nodes = set()
        for i, (mx, my, _) in enumerate(c.MOTORS):
            seat = fr.nodes_of(fr.seat_faces(i))
            rigid_nodes |= set(seat.tolist())
            ref_xyz = (mx, my, c.T)
            ref, rot = self.dk.add_rigid(f"SEAT{i + 1}", seat + 1, ref_xyz)
            cg = np.array([mx, my, c.T + c.MOTOR_H / 2])
            pts = [(cg + o, m) for o, m in fc.cyl_points(3.45e-6, c.MOTOR_BASE_R, c.MOTOR_H, "z")]
            pts += [(np.array([mx, my, c.Z_PROP]) + o, 0.5e-6 / 4) for o in x.prop_offsets()]
            self._carry(ref, rot, ref_xyz, pts)
        sad = self.fr.nodes_of(fr.saddle_faces())
        rigid_nodes |= set(sad.tolist())
        cgc = np.array([0.0, 0.0, c.Z_CELL])
        cref, crot = self.dk.add_rigid("CELL", sad + 1, cgc)
        self._carry(cref, crot, cgc, [(cgc + o, m) for o, m in fc.cyl_points(49.0e-6, c.R_CELL, c.L_CELL, "y")])
        self.smeared = []           # (node id 1-based, mass t)
        sets = x.lumped_sets(fr)
        for name, key in (("AIO + XT30 pigtail", "standoffs"), ("XIAO", "xiao"), ("flow sensor", "flow"),
                          ("C04 camera", "cam"), ("canopy", "latch_arms"), ("wire, screws, VTX antenna, strip", "core_top"),
                          ("feet", "feet")):
            ids = np.array([n for n in sets[key] if n not in rigid_nodes])
            for n in ids:
                self.smeared.append((int(n) + 1, x.MASS_LIST_G[name] * 1e-6 / len(ids)))
        # 3-2-1 support on the bed face of the core plate
        bed = np.where(np.abs(fr.xyz[:fr.n, 2]) < 1e-6)[0]

        def near(p):
            return int(bed[np.argmin(np.linalg.norm(fr.xyz[bed, :2] - np.asarray(p), axis=1))]) + 1
        self.support = [(near((0.0, -10.0)), (1, 2, 3)), (near((0.0, 10.0)), (1, 3)), (near((15.0, 0.0)), (3,))]
        # mass properties from the same representation as the loads
        self.Ms = dd.mass_matrix(fr, [])
        X = fr.xyz[:fr.n]
        one = np.ones(fr.n)
        mf = float(one @ (self.Ms @ one))
        mX = np.array([float(one @ (self.Ms @ X[:, k])) for k in range(3)])
        J = np.array([[float(X[:, a] @ (self.Ms @ X[:, b])) for b in range(3)] for a in range(3)])
        P = [fr.xyz[n - 1] for n, _ in self.smeared] + [p for _, p, _ in self.points]
        mm = [m for _, m in self.smeared] + [m for _, _, m in self.points]
        P, mm = np.array(P), np.array(mm)
        self.m = mf + mm.sum()
        self.cg = (mX + (P * mm[:, None]).sum(0)) / self.m
        Jt = J + np.einsum("i,ia,ib->ab", mm, P, P)
        Jc = Jt - self.m * np.outer(self.cg, self.cg)
        self.I = np.trace(Jc) * np.eye(3) - Jc

    def _carry(self, ref, rot, ref_xyz, pts):
        first = self.fr.n + len(self.dk.extra) + 1
        self.dk.add_carried_masses(ref, rot, ref_xyz, pts)
        self.dk.mass = []           # no mass elements in a static deck: the points only carry loads
        for k, (p, m) in enumerate(pts):
            self.points.append((first + k, np.asarray(p, dtype=float), m))

    def inertia_loads(self, F, Mc):
        """Nodal inertia forces for total contact force F (N) and contact moment Mc (N mm) about the CG."""
        a = F / self.m                                    # mm/s2 (N / t)
        al = np.linalg.solve(self.I, Mc)                 # rad/s2
        X = self.fr.xyz[:self.fr.n]
        acc = a[None, :] + np.cross(al[None, :], X - self.cg)
        loads = {}
        f_frame = -np.column_stack([self.Ms @ acc[:, k] for k in range(3)])
        for n in range(self.fr.n):
            if np.any(f_frame[n] != 0.0):
                loads[n + 1] = f_frame[n]
        for n, m in self.smeared:
            p = self.fr.xyz[n - 1]
            loads[n] = loads.get(n, 0.0) - m * (a + np.cross(al, p - self.cg))
        for n, p, m in self.points:
            loads[n] = loads.get(n, 0.0) - m * (a + np.cross(al, p - self.cg))
        return loads, a, al


def contact_loads(fr, spec):
    """[(group name, {node1: force}, resultant, application point)] for 1 N per contact."""
    out = []
    for item in spec:
        if item[0] == "foot":
            i, d = item[1], np.array(item[2], dtype=float)
            faces = fr.foot_faces(i)
            l0, area, cen = fr.traction_loads(faces, d)
            out.append((f"foot{i + 1}", {n + 1: f for n, f in l0.items()}, d, cen))
        else:
            name, key = item[1], item[2]
            d = direction(key)
            l, ids, _ = sc.patch_loads(fr, name, d)
            out.append((name, l, d, fr.xyz[ids].mean(0)))
    return out


def build(model, case):
    fr = model.fr
    groups = contact_loads(fr, CASES[case])
    F = np.sum([g[2] for g in groups], axis=0)
    Mc = np.sum([np.cross(g[3] - model.cg, g[2]) for g in groups], axis=0)
    loads, a, al = model.inertia_loads(F, Mc)
    for _, l, _, _ in groups:
        for n, f in l.items():
            loads[n] = loads.get(n, 0.0) + f
    sup = "".join(f"{n},{d},{d}\n" for n, ds in model.support for d in ds)
    pts = sorted({n for n, _, _ in model.points})
    txt = (model.dk.text() + c.nset("NPTS", pts) + c.nset("NSUP", [n for n, _ in model.support])
           + "*BOUNDARY\n" + sup + "*STEP\n*STATIC\n" + c.cload(loads)
           + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NPTS\nU\n*NODE PRINT, NSET=NSUP, TOTALS=ONLY\nRF\n*END STEP\n")
    meta = {"case": case, "mesh": x.TAG, "method": "inertia relief, 3-2-1 support", "support": model.support,
            "mass_g": model.m * 1e6, "cg_mm": model.cg.tolist(), "inertia_g_mm2": (model.I * 1e6).tolist(),
            "contact_force_N": F.tolist(), "contact_moment_Nmm": Mc.tolist(), "accel_mm_s2": a.tolist(),
            "alpha_rad_s2": al.tolist(),
            "groups": [{"name": g, "nodes": sorted(int(k) for k in l), "forces": [l[k].tolist() for k in sorted(l)],
                        "resultant_N": d.tolist(), "point_mm": p.tolist()} for g, l, d, p in groups]}
    np.savez(os.path.join(x.WORK, f"{case}_loads.npz"), nodes=np.array(sorted(loads)),
             forces=np.array([loads[k] for k in sorted(loads)]))
    return txt, meta


def post(fr, case):
    meta = x.jload(f"{case}_meta.json")
    st = c.read_frd(os.path.join(x.WORK, f"{case}.frd"), fr.n + x.N_EXTRA)[0]
    U, S = st["DISP"], st["STRESS"]
    rf = None
    for title, rows in c.read_dat_blocks(os.path.join(x.WORK, f"{case}.dat")):
        if title.startswith("displacements"):
            for r in rows:
                U[int(r[0]) - 1] = r[1:4]
        elif title.startswith("total force"):
            rf = rows[0]
    ld = np.load(os.path.join(x.WORK, f"{case}_loads.npz"))
    u = U[ld["nodes"] - 1]
    if np.isnan(u).any():
        raise SystemExit(f"{case}: a loaded node has no displacement")
    energy = 0.5 * float((u * ld["forces"]).sum())
    Fn = np.linalg.norm(meta["contact_force_N"])
    groups = []
    for g in meta["groups"]:
        nodes = np.array(g["nodes"])
        f = np.array(g["forces"])
        w = np.linalg.norm(f, axis=1)
        groups.append({"name": g["name"], "mean_disp_vector_mm": ((U[nodes - 1] * w[:, None]).sum(0) / w.sum()).tolist()})
    meta["post"] = {"strain_energy_Nmm": energy, "compliance_mm_per_N2": 2 * energy,
                    "support_reaction_N": rf.tolist(), "contact_force_magnitude_N": Fn, "groups": groups}
    x.jdump(meta, f"{case}_meta.json")
    np.savez(os.path.join(x.WORK, f"{case}_field.npz"), U=U[:fr.n].astype(np.float32), S=S[:fr.n].astype(np.float32))
    x.log(case, "U", round(energy, 5), "N mm for 1 N per contact; support reaction", np.round(rf, 6))


def main(argv):
    cases = [a for a in argv if not a.startswith("-")] or list(CASES)
    fr = fc.Frame(x.TAG)
    model = Model(fr)
    x.log("mass", round(model.m * 1e6, 3), "g, cg", model.cg.round(3), "I", (np.diag(model.I) * 1e6).round(0))
    for case in cases:
        txt, meta = build(model, case)
        open(os.path.join(x.WORK, f"{case}.inp"), "w").write(txt)
        x.jdump(meta, f"{case}_meta.json")
        if "--decks-only" in argv:
            continue
        meta["solve_s"] = round(x.run(case), 1)
        x.jdump(meta, f"{case}_meta.json")
        post(fr, case)


if __name__ == "__main__":
    main(sys.argv[1:])
