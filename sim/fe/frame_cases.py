"""Build and run the CalculiX frame cases on one mesh.

    python3 frame_cases.py main                 all cases on the reference mesh
    python3 frame_cases.py coarse thrust modal_mass
    python3 frame_cases.py main --decks-only    write the decks, do not solve

Cases (restraints and loads are spelled out in README.md):
    thrust        1.05 N up on each of the four motor seats, both cell saddle seats held
    thrust1       1.05 N up on motor seat 1 only, same restraint (link to the earlier run)
    thrust_so     as thrust, but held at the four board standoff tops (restraint sensitivity)
    landing       10 N up on foot socket 1, saddle seats held
    landing4      10 N up on each of the four foot sockets at once (a flat landing), saddle seats held
    squeeze       10 N radially inward on the guard 1 wall at the prop plane, outboard point, saddle seats held
    squeeze_a<deg>  the same load at another azimuth (deg from the outboard diagonal point)
    squeeze_so    as squeeze, but held at the four board standoff tops (restraint sensitivity)
    modal_bare    free-free, printed frame alone
    modal_mass    free-free, with the cell, four motors and the flight board as lumped masses; cell bonded to both saddles
    modal_mass_slip  the same masses, cell carried by frictionless contact on the saddles (it does not stiffen the core)
    legacy_*      loads, restraints and masses of the earlier run (scratch scripts of 2026-11-18), for a like-for-like check
"""
import math
import sys

import numpy as np

import fe_common as c

SQUEEZE_AZ = (0, 30, 45, 60, 90, 120, -45)       # deg from the outboard diagonal point; 0 is the specified case
STATIC_NEW = (["thrust", "thrust1", "thrust_so", "landing", "landing4"]
              + [f"squeeze_a{a}" if a else "squeeze" for a in SQUEEZE_AZ] + ["squeeze_so"])
MODAL_NEW = ["modal_bare", "modal_mass", "modal_mass_slip"]
LEGACY = ["legacy_thrust", "legacy_foot", "legacy_impact", "legacy_modal"]
ALL = STATIC_NEW + MODAL_NEW + LEGACY
N_MODES = 14                                     # 6 rigid-body modes + 8 elastic


class Frame:
    def __init__(self, tag):
        d = np.load(f"{c.WORK}/frame_{tag}.npz")
        self.tag, self.xyz, self.tet10, self.f6 = tag, d["xyz"], d["tet10"], d["f6"]
        self.n = len(self.xyz)
        self.cen, self.nrm, self.area = c.face_geometry(self.xyz, self.f6)

    # ---- surface patches (boundary faces picked by centroid and normal) --------------------------------------------
    def seat_faces(self, i):
        mx, my, _ = c.MOTORS[i]
        r = np.hypot(self.cen[:, 0] - mx, self.cen[:, 1] - my)
        return np.where((self.nrm[:, 2] > 0.99) & (abs(self.cen[:, 2] - c.T) < 0.02) & (r < c.MOTOR_BASE_R))[0]

    def saddle_faces(self):
        """The cylindrical seat of both saddles (radius R_SADDLE about the cell axis), where the cell bears."""
        rho = np.hypot(self.cen[:, 0], self.cen[:, 2] - c.Z_CELL)
        inward = -(self.nrm[:, 0] * self.cen[:, 0] + self.nrm[:, 2] * (self.cen[:, 2] - c.Z_CELL)) / np.maximum(rho, 1e-9)
        return np.where((abs(rho - c.R_SADDLE) < 0.06) & (inward > 0.9) & (abs(abs(self.cen[:, 1]) - c.SADDLE_Y) < 0.62))[0]

    def standoff_faces(self):
        m = np.zeros(len(self.cen), dtype=bool)
        for sx, sy in c.STANDOFF_XY:
            m |= np.hypot(self.cen[:, 0] - sx, self.cen[:, 1] - sy) < P_STANDOFF_R
        return np.where(m & (self.nrm[:, 2] > 0.99) & (abs(self.cen[:, 2] - c.Z_STANDOFF) < 0.02))[0]

    def foot_faces(self, i):
        fx, fy = c.FEET[i]
        r = np.hypot(self.cen[:, 0] - fx, self.cen[:, 1] - fy)
        return np.where((self.nrm[:, 2] < -0.99) & (abs(self.cen[:, 2]) < 0.02) & (r < c.P["foot_d"] / 2))[0]

    def squeeze_faces(self, i, az_deg, half_h=0.55, half_arc=2.5):
        """Outer surface of guard i in a 2 half_arc by 2 half_h window on the prop plane at azimuth az_deg: the wall at
        R_WALL_OUT and, where the window meets it (v3.4, azimuth 45 on guard 1), the seam boss over the throat relief."""
        mx, my, a = c.MOTORS[i]
        dx, dy = self.cen[:, 0] - mx, self.cen[:, 1] - my
        r = np.hypot(dx, dy)
        ang = np.arctan2(dy, dx)
        th = (ang - (a + math.radians(az_deg)) + np.pi) % (2 * np.pi) - np.pi
        radial = (self.nrm[:, 0] * dx + self.nrm[:, 1] * dy) / np.maximum(r, 1e-9)
        on = abs(r - c.R_WALL_OUT) < 0.05
        if c.SEAM_BOSS_W > 0:
            tb = (ang - c.SEAM_BOSS_DIR + np.pi) % (2 * np.pi) - np.pi
            on |= ((abs(tb * c.R_WALL_OUT) <= c.SEAM_BOSS_W / 2 + 0.05) & (r > c.R_WALL_OUT - 0.05)
                   & (r < c.R_WALL_OUT + c.SEAM_BOSS_H + 0.05))
        return np.where(on & (radial > 0.95) & (abs(self.cen[:, 2] - c.Z_PROP) <= half_h)
                        & (abs(th * c.R_WALL_OUT) <= half_arc))[0]

    def nodes_of(self, faces):
        return np.unique(self.f6[faces])

    def traction_loads(self, faces, force):
        """Uniform traction on the faces with resultant `force`; returns ({node0: vector}, area, load centroid)."""
        a = self.area[faces].sum()
        loads = c.consistent_face_loads(self.xyz, self.f6[faces], np.asarray(force, dtype=float) / a)
        cen = (self.cen[faces] * self.area[faces, None]).sum(0) / a
        return loads, a, cen


P_STANDOFF_R = c.P["standoff_d"] / 2 + 0.01


def cyl_points(m, r, length, axis):
    """Six point masses that reproduce the mass and inertia tensor of a solid cylinder about its centre."""
    a = r * math.sqrt(3) / 2
    b = length / 2
    off = {"y": [(a, 0, 0), (-a, 0, 0), (0, b, 0), (0, -b, 0), (0, 0, a), (0, 0, -a)],
           "z": [(a, 0, 0), (-a, 0, 0), (0, a, 0), (0, -a, 0), (0, 0, b), (0, 0, -b)]}[axis]
    return [(np.array(o, dtype=float), m / 6.0) for o in off]


def equation(terms):
    """*EQUATION card from [(node, dof, coefficient), ...], dependent term first, four terms per line."""
    t = [x for x in terms if abs(x[2]) > 1e-9]
    lines = [",".join(f"{a},{b},{cf:.9e}" for a, b, cf in t[k:k + 4]) for k in range(0, len(t), 4)]
    return f"*EQUATION\n{len(t)}\n" + "\n".join(lines) + "\n"


class Deck:
    """Collects extra nodes, node sets, rigid bodies and mass elements on top of the mesh include."""

    def __init__(self, fr):
        self.fr, self.extra, self.sets, self.rigid, self.mass, self.eqs = fr, [], [], [], [], []

    def node(self, p):
        self.extra.append(np.asarray(p, dtype=float))
        return self.fr.n + len(self.extra)                        # 1-based id

    def add_set(self, name, ids1):
        self.sets.append(c.nset(name, ids1))

    def add_rigid(self, name, ids1, ref_xyz):
        ref, rot = self.node(ref_xyz), self.node(ref_xyz)
        self.sets.append(c.nset(name, ids1))
        self.rigid.append(f"*RIGID BODY, NSET={name}, REF NODE={ref}, ROT NODE={rot}\n")
        return ref, rot

    def add_mass(self, node1, m):
        self.mass.append((int(node1), float(m)))

    def add_radial_contact(self, ref, rot, axis_pt, nodes0, pin0):
        """Seat nodes follow a rigid cylinder (axis along y through axis_pt) in the radial direction only, so the
        cylinder can turn in its seats and slide along them; node pin0 is tied in all three directions (it stops the
        cylinder sliding and spinning freely). Rigid motion of the cylinder: u_ref + phi x d."""
        for n in nodes0:
            p = self.fr.xyz[n]
            d = p - np.asarray(axis_pt, dtype=float)
            if n == pin0:
                rows = ((1, ((2, d[2]), (3, -d[1]))), (2, ((3, d[0]), (1, -d[2]))), (3, ((1, d[1]), (2, -d[0]))))
                for dof, rterms in rows:
                    self.eqs.append(equation([(n + 1, dof, 1.0), (ref, dof, -1.0)] + [(rot, rd, -cf) for rd, cf in rterms]))
                continue
            rho = math.hypot(d[0], d[2])
            ex, ez = d[0] / rho, d[2] / rho
            # ex*(u_x - ur_x) + ez*(u_z - ur_z) + ex*d_y*phi_z - ez*d_y*phi_x = 0   (the phi_y term cancels)
            t = [(n + 1, 1, ex), (n + 1, 3, ez), (ref, 1, -ex), (ref, 3, -ez), (rot, 3, ex * d[1]), (rot, 1, -ez * d[1])]
            if abs(ez) > abs(ex):
                t[0], t[1] = t[1], t[0]                 # the dependent term goes first
            self.eqs.append(equation(t))

    def add_carried_masses(self, ref, rot, ref_xyz, points):
        """Point masses that move with a rigid body: u = u_ref + phi x d, written as linear equations (a mass on a
        node listed in the *RIGID BODY set itself stops CalculiX 2.23 with 'add_bo_st: coefficient should be 0')."""
        for xyz, m in points:
            nid = self.node(xyz)
            d = np.asarray(xyz, dtype=float) - np.asarray(ref_xyz, dtype=float)
            # (dependent dof, [(rotation dof, coefficient), ...]) for u_x, u_y, u_z
            rows = ((1, ((2, d[2]), (3, -d[1]))), (2, ((3, d[0]), (1, -d[2]))), (3, ((1, d[1]), (2, -d[0]))))
            for dof, rterms in rows:
                self.eqs.append(equation([(nid, dof, 1.0), (ref, dof, -1.0)] + [(rot, rd, -cf) for rd, cf in rterms]))
            self.add_mass(nid, m)

    def text(self):
        ne = len(self.fr.tet10)
        out = [f"*INCLUDE, INPUT=frame_{self.fr.tag}_mesh.inp\n"]
        if self.extra:
            out.append("*NODE, NSET=NEXTRA\n" + "".join(
                f"{self.fr.n + k + 1},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n" for k, p in enumerate(self.extra)))
        out += self.sets + self.rigid + self.eqs
        for k, (nid, m) in enumerate(self.mass):
            out.append(f"*ELEMENT, TYPE=MASS, ELSET=EM{k + 1}\n{ne + k + 1},{nid}\n*MASS, ELSET=EM{k + 1}\n{m:.9e}\n")
        return "".join(out)


STATIC_OUT = ("*NODE FILE\nU,RF\n*EL FILE\nS\n*NODE PRINT, NSET=NREF\nU\n"
              "*NODE PRINT, NSET=NFIX, TOTALS=ONLY\nRF\n*END STEP\n")


def static_new(fr, case):
    """Motor bases rigid on their seats (reference node on the motor axis in the seat plane); restraint on a node set."""
    dk = Deck(fr)
    refs = []
    for i, (mx, my, _) in enumerate(c.MOTORS):
        refs.append(dk.add_rigid(f"SEAT{i + 1}", fr.nodes_of(fr.seat_faces(i)) + 1, (mx, my, c.T)))
    dk.add_set("NREF", [n for pair in refs for n in pair])
    so = case.endswith("_so")
    fix_faces = fr.standoff_faces() if so else fr.saddle_faces()
    fix = fr.nodes_of(fix_faces)
    dk.add_set("NFIX", fix + 1)
    meta = {"case": case, "mesh": fr.tag, "restraint": "standoff tops" if so else "saddle seats",
            "n_fixed_nodes": int(len(fix)), "fixed_area_mm2": float(fr.area[fix_faces].sum()),
            "seat_nodes": [int(len(fr.nodes_of(fr.seat_faces(i)))) for i in range(4)],
            "ref_nodes": [r for r, _ in refs], "rot_nodes": [q for _, q in refs]}
    loads, applied = {}, np.zeros(3)
    if case in ("thrust", "thrust_so"):
        for r, _ in refs:
            loads[r] = np.array([0, 0, 1.05])
        applied = np.array([0, 0, 4.2])
    elif case == "thrust1":
        loads[refs[0][0]] = np.array([0, 0, 1.05])
        applied = np.array([0, 0, 1.05])
    elif case == "landing":
        faces = fr.foot_faces(0)
        l0, area, cen = fr.traction_loads(faces, (0, 0, 10.0))
        loads = {n + 1: f for n, f in l0.items()}
        applied = np.array([0, 0, 10.0])
        meta.update(load_area_mm2=float(area), load_centroid=cen.tolist(), n_load_faces=int(len(faces)))
    elif case == "landing4":
        areas, feet = [], []
        for i in range(4):
            faces = fr.foot_faces(i)
            l0, area, _ = fr.traction_loads(faces, (0, 0, 10.0))
            for n, f in l0.items():
                loads[n + 1] = loads.get(n + 1, 0.0) + f
            areas.append(float(area))
            feet.append((fr.nodes_of(faces) + 1).tolist())
        applied = np.array([0, 0, 40.0])
        meta.update(load_area_mm2=sum(areas), load_area_mm2_per_foot=areas, load_per_foot_N=10.0, foot_nodes=feet)
    elif case.startswith("squeeze"):
        az = float(case.split("_a")[1]) if "_a" in case else 0.0
        mx, my, a = c.MOTORS[0]
        er = np.array([math.cos(a + math.radians(az)), math.sin(a + math.radians(az)), 0.0])
        faces = fr.squeeze_faces(0, az)
        l0, area, cen = fr.traction_loads(faces, -10.0 * er)
        loads = {n + 1: f for n, f in l0.items()}
        applied = -10.0 * er
        meta.update(azimuth_deg=az, load_dir=(-er).tolist(), load_area_mm2=float(area), load_centroid=cen.tolist(),
                    n_load_faces=int(len(faces)))
    else:
        raise ValueError(case)
    meta["applied_N"] = applied.tolist()
    txt = dk.text() + "*BOUNDARY\nNFIX,1,3\n*STEP\n*STATIC\n" + c.cload(loads) + STATIC_OUT
    np.savez(f"{c.WORK}/{fr.tag}_{case}_load.npz", nodes=np.array(sorted(loads)), forces=np.array([loads[k] for k in sorted(loads)]),
             fix=fix + 1)
    return txt, meta


def modal_new(fr, case):
    dk = Deck(fr)
    meta = {"case": case, "mesh": fr.tag, "restraint": "none (free-free)", "lumped_masses_g": {}}
    if case != "modal_bare":
        refs = []
        for i, (mx, my, _) in enumerate(c.MOTORS):
            cg = np.array([mx, my, c.T + c.MOTOR_H / 2])
            ref, rot = dk.add_rigid(f"SEAT{i + 1}", fr.nodes_of(fr.seat_faces(i)) + 1, (mx, my, c.T))
            dk.add_carried_masses(ref, rot, (mx, my, c.T), [(cg + o, m) for o, m in cyl_points(c.M_MOTOR, c.MOTOR_BASE_R, c.MOTOR_H, "z")])
            refs.append((ref, rot))
        cg = np.array([0.0, 0.0, c.Z_CELL])
        sad = fr.nodes_of(fr.saddle_faces())
        if case == "modal_mass":                       # cell bonded to both saddle seats (stick): upper bound on stiffness
            cell = dk.add_rigid("CELL", sad + 1, cg)
        else:                                          # frictionless bilateral contact (slip): lower bound
            cell = (dk.node(cg), dk.node(cg))
            pin = sad[np.argmin(np.linalg.norm(fr.xyz[sad] - np.array([0.0, c.SADDLE_Y, c.Z_CELL - c.R_SADDLE]), axis=1))]
            dk.add_radial_contact(cell[0], cell[1], cg, sad, pin)
            meta["cell_pin_node_xyz"] = fr.xyz[pin].round(3).tolist()
        dk.add_carried_masses(cell[0], cell[1], cg, [(cg + o, m) for o, m in cyl_points(c.M_CELL, c.R_CELL, c.L_CELL, "y")])
        so = fr.nodes_of(fr.standoff_faces()) + 1
        for nid in so:
            dk.add_mass(nid, c.M_BOARD / len(so))
        meta["lumped_masses_g"] = {"cell_on_saddles": 47.0, "motors_on_seats_rigid_each": 3.45, "board_on_standoffs_smeared": 3.76,
                                   "cell_coupling": "bonded to both saddle seats" if case == "modal_mass" else
                                   "frictionless contact on both saddle seats, one node pinned"}
        meta.update(ref_nodes=[r for r, _ in refs] + [cell[0]], rot_nodes=[q for _, q in refs] + [cell[1]],
                    n_saddle_nodes=int(len(fr.nodes_of(fr.saddle_faces()))), n_standoff_nodes=int(len(so)))
    txt = dk.text() + f"*STEP\n*FREQUENCY\n{N_MODES}\n*NODE FILE\nU\n*END STEP\n"
    return txt, meta


# ---- the earlier run, reproduced from its surviving scratch scripts (build_ccx.py, loads.py of 2026-11-18) ---------
def legacy_sets(fr):
    x, y, z = fr.xyz[:, 0], fr.xyz[:, 1], fr.xyz[:, 2]
    s = {}
    for i, (mx, my, _) in enumerate(c.MOTORS):
        r = np.hypot(x - mx, y - my)
        s[f"mot{i + 1}"] = np.where((r > 1.8) & (r < 6.1) & (abs(z - c.T) < 0.05))[0]
    m = np.zeros(fr.n, dtype=bool)
    for sx, sy in c.STANDOFF_XY:
        m |= (np.hypot(x - sx, y - sy) < 2.3) & (abs(z - 4.6) < 0.05)
    s["batt"] = np.where(m)[0]
    s["xiao"] = np.where((abs(z) < 0.01) & (abs(x) < 10.5) & (y < -6.1) & (y > -23.9))[0]
    s["flow"] = np.where((abs(z) < 0.01) & (abs(x) < 18) & (y > 6.1) & (y < 19.1))[0]
    s["cam"] = np.where((x > 25) & (x < 33.5) & (abs(y) > 7.3) & (abs(y) < 8.6) & (z > 14))[0]
    mx, my, a = c.MOTORS[0]
    r = np.hypot(x - mx, y - my)
    th = (np.arctan2(y - my, x - mx) - a + np.pi) % (2 * np.pi) - np.pi
    s["impact"] = np.where((r > 28.7) & (r < 29.6) & (z > 13.0) & (np.abs(th * 29.2) < 2.5))[0]
    rf = np.hypot(x - 21.2, y - 21.2)
    s["foot"] = np.where((rf > 1.1) & (rf < 2.05) & (abs(z) < 0.01))[0]
    s["throat"] = np.where((abs(r - 26.2) < 0.2) & (abs(z - 11.6) < 0.7))[0]
    return s


def legacy(fr, case):
    s = legacy_sets(fr)
    dk = Deck(fr)
    refs = [dk.add_rigid(f"MOT{i + 1}", s[f"mot{i + 1}"] + 1, (mx, my, 6.88)) for i, (mx, my, _) in enumerate(c.MOTORS)]
    meta = {"case": case, "mesh": fr.tag, "set_sizes": {k: int(len(v)) for k, v in s.items()},
            "ref_nodes": [r for r, _ in refs], "rot_nodes": [q for _, q in refs]}
    if case == "legacy_modal":
        for ref, rot in refs:
            dk.add_mass(ref, 3.95e-6)
            dk.add_mass(rot, 130.0e-6)                 # isotropic rotary inertia, tonne mm2, on the rotation node
        bref, brot = dk.add_rigid("BATT", s["batt"] + 1, (0, 0, 19.4))
        dk.add_mass(bref, 52.6e-6)
        dk.add_mass(brot, 2272.0e-6)
        txt = dk.text()
        ne = len(fr.tet10) + len(dk.mass)
        k = 0
        for name, mt in (("xiao", 3.0e-6), ("flow", 2.0e-6), ("cam", 3.6e-6)):
            ids = s[name] + 1
            eids = np.arange(ne + k + 1, ne + k + 1 + len(ids))
            k += len(ids)
            txt += f"*ELEMENT, TYPE=MASS, ELSET=ES_{name.upper()}\n" + "".join(f"{e},{n}\n" for e, n in zip(eids, ids))
            txt += f"*MASS, ELSET=ES_{name.upper()}\n{mt / len(ids):.9e}\n"
        meta["restraint"] = "none (free-free)"
        return txt + f"*STEP\n*FREQUENCY\n{N_MODES}\n*NODE FILE\nU\n*END STEP\n", meta
    dk.add_set("NREF", [n for pair in refs for n in pair])
    dk.add_set("NFIX", s["batt"] + 1)
    meta["restraint"] = "standoff top nodes (r < 2.3 mm) fixed, as a fixed rigid body in the earlier run"
    a = c.MOTORS[0][2]
    if case == "legacy_thrust":
        loads = {refs[0][0]: np.array([0, 0, 1.05])}
    elif case == "legacy_foot":
        loads = {int(n) + 1: np.array([0, 0, 10.0 / len(s["foot"])]) for n in s["foot"]}
    elif case == "legacy_impact":
        f = -10.0 / len(s["impact"]) * np.array([math.cos(a), math.sin(a), 0.0])
        loads = {int(n) + 1: f for n in s["impact"]}
    else:
        raise ValueError(case)
    np.savez(f"{c.WORK}/{fr.tag}_{case}_load.npz", nodes=np.array(sorted(loads)), forces=np.array([loads[k] for k in sorted(loads)]),
             fix=s["batt"] + 1)
    meta["applied_N"] = np.sum(list(loads.values()), axis=0).tolist()
    return dk.text() + "*BOUNDARY\nNFIX,1,3\n*STEP\n*STATIC\n" + c.cload(loads) + STATIC_OUT, meta


def main(argv):
    tag = argv[0] if argv else "main"
    decks_only = "--decks-only" in argv
    cases = [a for a in argv[1:] if not a.startswith("--")] or ALL
    fr = Frame(tag)
    for case in cases:
        job = f"{tag}_{case}"
        txt, meta = (legacy(fr, case) if case.startswith("legacy") else modal_new(fr, case) if case.startswith("modal")
                     else static_new(fr, case))
        open(f"{c.WORK}/{job}.inp", "w").write(txt)
        if not decks_only:
            meta["solve_s"] = round(c.run_ccx(job), 1)
            meta["solver"] = c.solver_tail(job)
        c.jdump(meta, f"{c.WORK}/{job}_meta.json")
        c.log(job, {k: v for k, v in meta.items() if k not in ("solver", "foot_nodes")})


if __name__ == "__main__":
    main(sys.argv[1:])
