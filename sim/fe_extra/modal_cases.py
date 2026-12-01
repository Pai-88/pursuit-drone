"""Modal analyses of the whole aircraft (frame plus lumped masses), CalculiX *FREQUENCY, two threads.

    python3 modal_cases.py                    every case
    python3 modal_cases.py M_flat M_free

Mass model (110.2 g, docs/deploy/DEPLOY_CORE.md section 3; xcommon.MASS_LIST_G): the meshed frame (23.57 g); the cell
with its leads and cell-side XT30 (49 g) bonded to both saddle seats as a rigid cylinder; each motor (3.45 g) rigid on
its seat with the prop (0.5 g) at the blade plane; the AIO and its XT30 pigtail (5.93 g) smeared on the four standoff
tops; XIAO (3.0 g) and flow sensor (2.0 g) smeared on their pads under the plate; C04 camera (2.74 g) on the cradle;
canopy (3.7 g) on the four latch arms; wire, screws, VTX antenna and light strip (4.0 g) over the core plate; feet
(0.42 g) on the foot rings.

Cases (the contact patch is held along the floor normal only: frictionless, bilateral):
  M_flat      the four foot rings held in z: a flat landing, contact phase
  M_g1t10     the bed-face edge of guard 1 at its outboard point held along the floor normal of a 10 deg bank toward
              motor 1: the first contact of a one-guard-first landing
  M_corner    the lip nose of guard 1 at its outboard point held along the motor-1 diagonal: the aircraft on its edge,
              centre of mass above the contact (corner drop)
  M_nose      the lip noses of guards 1 and 4 at their +x points held in x: nose edge down, centre of mass above (nose
              edge drop)
  M_free      no restraint, modes to about 2 kHz: the vibration study (rotor once and twice per revolution)

Writes work/<case>.inp/.frd/.dat and work/<case>_meta.json (lumped masses, constraint nodes, rigid-body references).
"""
import math
import os
import sys

import numpy as np

import xcommon as x

c, fc = x.c, x.fc

N_MODES = {"M_flat": 40, "M_g1t10": 40, "M_corner": 40, "M_nose": 40, "M_free": 150}
CASES = list(N_MODES)
BANK_DEG = 10.0


def floor_normal_g1(theta_deg):
    """World up expressed in body axes for a bank of theta toward motor 1 (motor-1 side down)."""
    s1 = x.motor_frame(0)[1]
    t = math.radians(theta_deg)
    return math.cos(t) * np.array([0.0, 0.0, 1.0]) - math.sin(t) * s1


def oblique_eq(n1, nvec):
    """*EQUATION holding node n1 (1-based) along unit vector nvec; the largest component is the dependent term."""
    order = np.argsort(-np.abs(nvec))
    terms = [(n1, int(k) + 1, float(nvec[k])) for k in order if abs(nvec[k]) > 1e-9]
    return fc.equation(terms)


def build(fr, case):
    dk = fc.Deck(fr)
    meta = {"case": case, "mesh": x.TAG, "lumped": [], "rigid": {}}
    rigid_nodes = set()
    # motors with props, rigid on the seats
    for i, (mx, my, _) in enumerate(c.MOTORS):
        seat = fr.nodes_of(fr.seat_faces(i))
        rigid_nodes |= set(seat.tolist())
        ref_xyz = (mx, my, c.T)
        ref, rot = dk.add_rigid(f"SEAT{i + 1}", seat + 1, ref_xyz)
        cg = np.array([mx, my, c.T + c.MOTOR_H / 2])
        pts = [(cg + o, m) for o, m in fc.cyl_points(3.45e-6, c.MOTOR_BASE_R, c.MOTOR_H, "z")]
        pts += [(np.array([mx, my, c.Z_PROP]) + o, 0.5e-6 / 4) for o in x.prop_offsets()]
        first = fr.n + len(dk.extra) + 1
        dk.add_carried_masses(ref, rot, ref_xyz, pts)
        meta["lumped"] += [[first + k, m] for k, (_, m) in enumerate(pts)]
        meta["rigid"][f"motor{i + 1}"] = {"ref": ref, "rot": rot, "ref_xyz": list(ref_xyz)}
    # cell bonded to both saddle seats
    sad = fr.nodes_of(fr.saddle_faces())
    rigid_nodes |= set(sad.tolist())
    cgc = np.array([0.0, 0.0, c.Z_CELL])
    cref, crot = dk.add_rigid("CELL", sad + 1, cgc)
    pts = [(cgc + o, m) for o, m in fc.cyl_points(49.0e-6, c.R_CELL, c.L_CELL, "y")]
    first = fr.n + len(dk.extra) + 1
    dk.add_carried_masses(cref, crot, cgc, pts)
    meta["lumped"] += [[first + k, m] for k, (_, m) in enumerate(pts)]
    meta["rigid"]["cell"] = {"ref": cref, "rot": crot, "ref_xyz": cgc.tolist()}
    # smeared masses on mesh nodes (never on a node of a rigid body)
    sets = x.lumped_sets(fr)
    for name, key in (("AIO + XT30 pigtail", "standoffs"), ("XIAO", "xiao"), ("flow sensor", "flow"),
                      ("C04 camera", "cam"), ("canopy", "latch_arms"), ("wire, screws, VTX antenna, strip", "core_top"),
                      ("feet", "feet")):
        ids = np.array([n for n in sets[key] if n not in rigid_nodes])
        m_each = x.MASS_LIST_G[name] * 1e-6 / len(ids)
        for n in ids:
            dk.add_mass(int(n) + 1, m_each)
            meta["lumped"].append([int(n) + 1, m_each])
    # contact constraints
    bc, eqs, held = "", [], []
    if case == "M_flat":
        held = np.concatenate([x.foot_nodes(fr, i) for i in range(4)])
        bc = "*BOUNDARY\n" + "".join(f"{n + 1},3,3\n" for n in held)
        meta["floor_normal"] = [0.0, 0.0, 1.0]
    elif case == "M_g1t10":
        held, _ = x.guard_patch(fr, 0, 0.0, "bottom")
        nvec = floor_normal_g1(BANK_DEG)
        eqs = [oblique_eq(int(n) + 1, nvec) for n in held]
        meta["floor_normal"] = nvec.tolist()
        meta["bank_deg"] = BANK_DEG
    elif case == "M_corner":
        held, _ = x.guard_patch(fr, 0, 0.0, "nose")
        nvec = -x.motor_frame(0)[1]
        eqs = [oblique_eq(int(n) + 1, nvec) for n in held]
        meta["floor_normal"] = nvec.tolist()
    elif case == "M_nose":
        h1, _ = x.guard_patch(fr, 0, -45.0, "nose")
        h4, _ = x.guard_patch(fr, 3, 45.0, "nose")
        held = np.concatenate([h1, h4])
        bc = "*BOUNDARY\n" + "".join(f"{n + 1},1,1\n" for n in held)
        meta["floor_normal"] = [-1.0, 0.0, 0.0]
        meta["held_groups"] = [(h1 + 1).tolist(), (h4 + 1).tolist()]
    elif case != "M_free":
        raise ValueError(case)
    meta["held_nodes"] = (np.asarray(held, dtype=int) + 1).tolist()
    nm = N_MODES[case]
    txt = dk.text() + "".join(eqs) + bc + f"*STEP\n*FREQUENCY\n{nm}\n*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n"
    meta["n_modes"] = nm
    meta["lumped_total_g"] = float(sum(m for _, m in meta["lumped"]) * 1e6)
    return txt, meta


def main(argv):
    cases = [a for a in argv if not a.startswith("-")] or CASES
    fr = fc.Frame(x.TAG)
    for case in cases:
        txt, meta = build(fr, case)
        open(os.path.join(x.WORK, f"{case}.inp"), "w").write(txt)
        x.jdump(meta, f"{case}_meta.json")
        x.log(case, "lumped mass", round(meta["lumped_total_g"], 3), "g, held nodes", len(meta["held_nodes"]))
        if "--decks-only" in argv:
            continue
        meta["solve_s"] = round(x.run(case), 1)
        x.jdump(meta, f"{case}_meta.json")


if __name__ == "__main__":
    main(sys.argv[1:])
