"""Static unit-load cases for the drop study (energy method) and the fatigue study, CalculiX, two threads.

    python3 static_cases.py                 every case
    python3 static_cases.py D_flat F_thrust4

Restraint as in sim/fe: both cell saddle seats held; each motor base rigid on its seat (reference node on the motor
axis in the seat plane). Loads (nodal forces, equal shares over the patch nodes, unless stated):

  D_flat      10 N up on each of the four foot rings (traction, as sim/fe case 2b): a flat landing
  D_foot1     10 N up on the foot-1 ring alone (as sim/fe case 2): one foot first
  D_g1b_z     10 N up (+z) on the bed-face edge of guard 1 at its outboard point (patch 0.5 x 5 mm)
  D_g1b_in    10 N inward along the motor-1 diagonal on the same patch
  D_g1n_in    10 N inward along the motor-1 diagonal on the lip nose of guard 1 at its outboard point
  D_nose_x    10 N in -x on the lip noses of guards 1 and 4 at their +x points (20 N in all)
  D_front_z   10 N up on the bed-face edges of guards 1 and 4 at their +x points (20 N)
  D_front_x   10 N in -x on the same two patches (20 N)
  F_thrust4   1 N up on each of the four motor reference nodes (4 N)
  F_thrust1   1 N up on motor 1 only
  F_torque1   1 N mm about +z on motor 1 (the yaw reaction of its rotor)
  F_hover     hover, balanced: hover thrust on each motor (110.16 g x g / 4 = 0.270 N) less the motor and prop
              weight, the weight of the frame (gravity on the mesh) and of every smeared item; the cell's weight is
              what the held saddle seats react. A vertical acceleration a scales this field by (g + a) / g.

Writes work/<case>.inp/.frd/.dat, work/<case>_meta.json and work/<case>_field.npz (displacement and stress, float32).
"""
import math
import os
import sys

import numpy as np

import xcommon as x

c, fc = x.c, x.fc

PATCHES = {   # name: (guard index, azimuth from its outboard diagonal point in deg, where)
    "g1b_az0": (0, 0.0, "bottom"), "g1n_az0": (0, 0.0, "nose"),
    "g1n_front": (0, -45.0, "nose"), "g4n_front": (3, 45.0, "nose"),
    "g1b_front": (0, -45.0, "bottom"), "g4b_front": (3, 45.0, "bottom"),
}


def patch_loads(fr, patch, F):
    i, az, where = PATCHES[patch]
    ids, rmax = x.guard_patch(fr, i, az, where)
    f = np.asarray(F, dtype=float) / len(ids)
    return {int(n) + 1: f.copy() for n in ids}, ids, rmax


def case_loads(fr, case, refs):
    """[(group name, {node1: force}, resultant force vector)] and a note for the meta file."""
    s1 = x.motor_frame(0)[1]
    ex = np.array([1.0, 0.0, 0.0])
    ez = np.array([0.0, 0.0, 1.0])
    groups = []
    if case == "D_flat":
        for i in range(4):
            l0, area, cen = fr.traction_loads(fr.foot_faces(i), (0, 0, 10.0))
            groups.append((f"foot{i + 1}", {n + 1: f for n, f in l0.items()}, 10.0 * ez))
    elif case == "D_foot1":
        l0, area, cen = fr.traction_loads(fr.foot_faces(0), (0, 0, 10.0))
        groups.append(("foot1", {n + 1: f for n, f in l0.items()}, 10.0 * ez))
    elif case in ("D_g1b_z", "D_g1b_in", "D_g1n_in"):
        patch = "g1n_az0" if case == "D_g1n_in" else "g1b_az0"
        F = 10.0 * (ez if case.endswith("_z") else -s1)
        l, ids, _ = patch_loads(fr, patch, F)
        groups.append((patch, l, F))
    elif case in ("D_nose_x", "D_front_z", "D_front_x"):
        pa = ("g1n_front", "g4n_front") if case == "D_nose_x" else ("g1b_front", "g4b_front")
        F = 10.0 * (ez if case.endswith("_z") else -ex)
        for p in pa:
            l, ids, _ = patch_loads(fr, p, F)
            groups.append((p, l, F))
    elif case == "F_thrust4":
        for i, (r, _) in enumerate(refs):
            groups.append((f"motor{i + 1}", {r: ez.copy()}, ez.copy()))
    elif case == "F_thrust1":
        groups.append(("motor1", {refs[0][0]: ez.copy()}, ez.copy()))
    elif case == "F_torque1":
        groups.append(("motor1_torque", {refs[0][1]: ez.copy()}, ez.copy()))   # rot node: a moment of 1 N mm
    elif case == "F_hover":
        g = 9.81                                                   # m/s2; masses in kg below
        m_total = 110.16e-3
        t_h = m_total * g / 4.0
        for i, (r, _) in enumerate(refs):
            f = (t_h - (3.45e-3 + 0.5e-3) * g) * ez
            groups.append((f"motor{i + 1}", {r: f.copy()}, f.copy()))
        sets = x.lumped_sets(fr)
        for name, key in (("AIO + XT30 pigtail", "standoffs"), ("XIAO", "xiao"), ("flow sensor", "flow"),
                          ("C04 camera", "cam"), ("canopy", "latch_arms"),
                          ("wire, screws, VTX antenna, strip", "core_top"), ("feet", "feet")):
            ids = sets[key]
            f = -x.MASS_LIST_G[name] * 1e-3 * g / len(ids) * ez
            groups.append((key, {int(n) + 1: f.copy() for n in ids}, f * len(ids)))
    else:
        raise ValueError(case)
    return groups


CASES = ["D_flat", "D_foot1", "D_g1b_z", "D_g1b_in", "D_g1n_in", "D_nose_x", "D_front_z", "D_front_x",
         "F_thrust4", "F_thrust1", "F_torque1", "F_hover"]


def build(fr, case):
    dk = fc.Deck(fr)
    refs = []
    for i, (mx, my, _) in enumerate(c.MOTORS):
        refs.append(dk.add_rigid(f"SEAT{i + 1}", fr.nodes_of(fr.seat_faces(i)) + 1, (mx, my, c.T)))
    dk.add_set("NREF", [n for pair in refs for n in pair])
    fix = fr.nodes_of(fr.saddle_faces())
    dk.add_set("NFIX", fix + 1)
    groups = case_loads(fr, case, refs)
    loads = {}
    for _, l, _ in groups:
        for n, f in l.items():
            loads[n] = loads.get(n, 0.0) + f
    grav = "*DLOAD\nEALL,GRAV,9810.,0.,0.,-1.\n" if case == "F_hover" else ""
    txt = (dk.text() + "*BOUNDARY\nNFIX,1,3\n*STEP\n*STATIC\n" + c.cload(loads) + grav
           + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NREF\nU\n*NODE PRINT, NSET=NFIX, TOTALS=ONLY\nRF\n*END STEP\n")
    meta = {"case": case, "mesh": x.TAG, "restraint": "saddle seats", "n_fixed_nodes": int(len(fix)),
            "ref_nodes": [r for r, _ in refs], "rot_nodes": [q for _, q in refs],
            "groups": [{"name": g, "nodes": sorted(int(k) for k in l), "forces": [l[k].tolist() for k in sorted(l)],
                        "resultant_N": F.tolist()} for g, l, F in groups],
            "applied_N": np.sum([F for _, _, F in groups], axis=0).tolist()}
    return txt, meta


def post(fr, case):
    meta = x.jload(f"{case}_meta.json")
    st = c.read_frd(os.path.join(x.WORK, f"{case}.frd"), fr.n + x.N_EXTRA)[0]
    U, S = st["DISP"], st["STRESS"]
    ref, rf = {}, None
    for title, rows in c.read_dat_blocks(os.path.join(x.WORK, f"{case}.dat")):
        if title.startswith("displacements"):
            ref = {int(r[0]): r[1:4] for r in rows}
        elif title.startswith("total force"):
            rf = rows[0]
    for nid, v in ref.items():
        U[nid - 1] = v
    out = []
    for g in meta["groups"]:
        nodes = np.array(g["nodes"])
        f = np.array(g["forces"])
        F = np.array(g["resultant_N"])
        Fn = np.linalg.norm(F)
        u = U[nodes - 1]
        # work-conjugate displacement of the group along its own force, and the force-weighted mean displacement vector
        d_along = float((u * f).sum() / Fn)
        w = np.linalg.norm(f, axis=1)
        d_vec = (u * w[:, None]).sum(0) / w.sum()
        out.append({"name": g["name"], "resultant_N": F.tolist(), "disp_along_load_mm": d_along,
                    "mean_disp_vector_mm": d_vec.tolist(), "stiffness_N_per_mm": Fn / d_along if d_along else None})
    meta["post"] = {"groups": out, "reaction_N": rf.tolist(), "equilibrium_residual_N":
                    float(np.linalg.norm(rf + np.array(meta["applied_N"]))),
                    "hubs": [{"u_mm": ref[r].tolist(), "rot_rad": ref[q].tolist()}
                             for r, q in zip(meta["ref_nodes"], meta["rot_nodes"])]}
    x.jdump(meta, f"{case}_meta.json")
    np.savez(os.path.join(x.WORK, f"{case}_field.npz"), U=U[:fr.n].astype(np.float32), S=S[:fr.n].astype(np.float32),
             applied=np.array(meta["applied_N"]))
    x.log(case, {g["name"]: (round(g["disp_along_load_mm"], 5), round(g["stiffness_N_per_mm"] or 0, 2)) for g in out},
          "residual", round(meta["post"]["equilibrium_residual_N"], 6))


def main(argv):
    cases = [a for a in argv if not a.startswith("-")] or CASES
    fr = fc.Frame(x.TAG)
    for case in cases:
        txt, meta = build(fr, case)
        open(os.path.join(x.WORK, f"{case}.inp"), "w").write(txt)
        if "--decks-only" in argv:
            continue
        meta["solve_s"] = round(x.run(case), 1)
        x.jdump(meta, f"{case}_meta.json")
        post(fr, case)


if __name__ == "__main__":
    main(sys.argv[1:])
