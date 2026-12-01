"""CalculiX decks and runs for the Quatrefoil r3 frame. Two threads.

    python3 cases.py <mesh tag> <case> [<case> ...]       e.g.  python3 cases.py L3 flight modal_motors
    python3 cases.py <mesh tag> <case> --deck-only

Cases (boundary conditions and loads are justified one line each in RESULTS.md section 3):
  flight         three steps, load factor n = 1 (hover), 2 (2 g pull-up), 3 (3x thrust burst, full throttle).
                 Rotor thrust 0.298 n N per motor up through the three screw heads (no preload credited); rotor torque
                 1.47 n N mm per motor on the two hub pins, alternate senses; airframe air loads of the hover CFD
                 scaled by n (lip suction up, spoke download down); weight and inertia n g on the frame (*DLOAD GRAV),
                 the cap on its seat and the payload on the four tray-screw bosses (least-norm split about the
                 payload centre). Loads balance; a 3-2-1 support on three boss bores removes the rigid motion and its
                 reactions are the check (inertia relief by hand, as sim/fe_extra/ir_cases.py).
  flat           1 m flat drop, energy-equivalent static load (named as such): underside z = 0 held in z (rigid
                 floor), three unit cases: 1 N down on each motor through its rigid base, 1 N down on the cap seat,
                 1 g on the frame's own mass. Post: per-item stiffness, F = v sqrt(k m), superposed stresses.
  corner         1 m drop, 30 deg bank, guard 1 outboard bottom edge first: energy-equivalent static load with
                 inertia relief. 1 N on the contact patch along the floor normal, balanced by the d'Alembert forces of
                 every mass for the rigid-body deceleration a = F/M, alpha = I^-1 (r x F). Post: compliance from the
                 strain energy, effective mass at the contact, F = v sqrt(m_eff / c).
  modal_bare     free-free, frame alone
  modal_motors   free-free, frame with the four motor units as point masses (rigid on the hub top, r < 6.75)
  modal_full     free-free, flight configuration: + payload (rigid on the four boss bores: the stiff bound) + cap
"""
import math
import os
import sys

import numpy as np

import fq_common as c

N_MODES = {"modal_bare": 30, "modal_motors": 40, "modal_full": 60, "modal_motors110": 110}
if c.VARIANT != "r3":
    # r5: enough modes to pass 1294 Hz, the top of the blade-pass band across the rotor_model hover range (+15 %)
    N_MODES.update({"modal_bare": 40, "modal_full": 76, "modal_motors110": 72})
V_DROP = math.sqrt(2 * c.G * 1000.0)            # mm/s, 1 m free fall (calc): 4429 mm/s
BANK_DEG = 30.0


# ====================================================================================================================
# surface sets
# ====================================================================================================================
def surface_sets(ms):
    fn = os.path.join(c.WORK, f"sets_{ms.tag}.npz")
    if os.path.exists(fn):
        d = np.load(fn, allow_pickle=True)
        return {k: d[k] for k in d.files}
    S = {}
    for i in range(4):
        S[f"hub_top{i}"] = ms.hub_top(i)
        S[f"head{i}"] = ms.head_annuli(i)
        S[f"pins{i}"] = ms.pin_faces(i)
        S[f"spokes{i}"] = ms.spoke_faces(i)
        S[f"lip{i}"] = ms.lip_faces(i)
    for k, f in enumerate(ms.boss_bores()):
        S[f"boss{k}"] = f
    S["underside"] = ms.underside()
    S["cap_seat"] = cap_seat_faces(ms)
    np.savez(fn, **S)
    return S


def cap_seat_faces(ms, gap=0.16):
    """Frame faces that face the cap within `gap` of it (the cap rests on seats 0.1 below it, r3_build.py
    stage_parts): found from the cap solid of the same STEP, tessellated (work/cap.stl, extract_frame.py)."""
    import trimesh
    cap = trimesh.load(os.path.join(c.WORK, "cap.stl"), force="mesh")
    up = ms.cen[:, 2] > 9.0
    idx = np.where(up)[0]
    cp, d, tri = trimesh.proximity.closest_point(cap, ms.cen[idx])
    toward = np.einsum("ij,ij->i", ms.nrm[idx], cp - ms.cen[idx]) > 0
    facing = np.einsum("ij,ij->i", ms.nrm[idx], cap.face_normals[tri]) < -0.5
    return idx[(d < gap) & toward & facing & (ms.nrm[idx, 2] > 0.5)]      # the upward faces the cap sits on


def support_321(ms):
    """Three bore nodes of three bosses: A fixed in x y z, B (along x from A) in y z, C in z."""
    out = []
    for k, dofs in ((0, (1, 2, 3)), (2, (2, 3)), (1, (3,))):        # BOSS order: (+,+), (+,-), (-,+), (-,-)
        bx, by = c.BOSS[k]
        nodes = ms.nodes_of(ms.boss_bores()[k])
        nodes = nodes[nodes < len(ms.xyz)]
        j = nodes[np.argmin(np.abs(ms.xyz[nodes, 2] - 2.0) + 0.01 * np.hypot(ms.xyz[nodes, 0] - bx, ms.xyz[nodes, 1] - by))]
        out.append((int(j) + 1, dofs))
    return out


def lever_split(points, centre, F, M=np.zeros(3)):
    """Least-norm forces f_i at points p_i with sum f_i = F and sum (p_i - centre) x f_i = M (an RBE3 with equal
    weights): the load of a body carried at its mounts, statically equivalent, no stiffness added."""
    P = np.asarray(points, dtype=float) - np.asarray(centre, dtype=float)
    n = len(P)
    A = np.zeros((6, 3 * n))
    for i, p in enumerate(P):
        A[0:3, 3 * i:3 * i + 3] = np.eye(3)
        A[3:6, 3 * i:3 * i + 3] = np.array([[0, -p[2], p[1]], [p[2], 0, -p[0]], [-p[1], p[0], 0]])
    b = np.r_[F, M]
    f = A.T @ np.linalg.solve(A @ A.T + 1e-12 * np.eye(6), b)
    return f.reshape(n, 3)


def add(loads, more, scale=1.0):
    for n, f in more.items():
        loads[n + 1] = loads.get(n + 1, np.zeros(3)) + scale * np.asarray(f, dtype=float)


def tangential_pin_loads(ms, S, i, torque):
    """Torque (N mm about +z) on the frame through the two pins of motor i: equal tangential tractions."""
    out = {}
    mx, my, _ = c.MOTORS[i]
    faces = S[f"pins{i}"]
    for px, py in c.pin_centres(i):
        sel = faces[np.hypot(ms.cen[faces, 0] - px, ms.cen[faces, 1] - py) < 1.0]
        th = math.atan2(py - my, px - mx)
        et = np.array([-math.sin(th), math.cos(th), 0.0])
        l, _ = ms.traction_loads(sel, torque / (2 * c.R_PIN) * et)
        for n, f in l.items():
            out[n] = out.get(n, 0.0) + f
    return out


# ====================================================================================================================
# flight: hover, 2 g, 3x thrust
# ====================================================================================================================
def flight_loads(ms, S, n):
    k = c.T_HOVER / 0.32                     # CFD air loads were computed at 0.32 N per disk
    cfd = c.AIRFRAME_CFD_AT_032
    m_unit = sum(c.MOTOR_UNIT_G.values()) * 1e-3          # kg
    loads, record = {}, {}
    for i in range(4):
        f_screw = n * (c.T_HOVER + k * cfd["bells"] / 4) - n * m_unit * c.G * 1e-3
        l, a = ms.traction_loads(S[f"head{i}"], (0, 0, f_screw))
        add(loads, l)
        add(loads, tangential_pin_loads(ms, S, i, -c.SPIN[i] * n * c.Q_HOVER_NMM))
        l, _ = ms.traction_loads(S[f"spokes{i}"], (0, 0, n * k * cfd["spokes"] / 4))
        add(loads, l)
        l, _ = ms.traction_loads(S[f"lip{i}"], (0, 0, n * k * cfd["ducts"] / 4))
        add(loads, l)
        record[f"motor{i + 1}_screws_N"] = f_screw
        record[f"motor{i + 1}_head_area_mm2"] = a
    g_cap, _ = c.cap_props()
    f_cap = -n * g_cap * 1e-3 * c.G * 1e-3 + n * k * cfd["canopy"]
    l, a = ms.traction_loads(S["cap_seat"], (0, 0, f_cap))
    add(loads, l)
    m_p, cg_p, _ = c.payload_props()
    f_pay = -n * m_p * 1e-3 * c.G * 1e-3 + n * k * cfd["core"]
    split = lever_split([np.r_[b, 2.2] for b in c.BOSS], cg_p, np.array([0, 0, f_pay]))
    for kk in range(4):
        l, _ = ms.traction_loads(S[f"boss{kk}"], split[kk])
        add(loads, l)
    record.update(cap_N=f_cap, cap_seat_area_mm2=a, payload_N=f_pay, payload_split_N=split.tolist(),
                  rotor_thrust_N=n * c.T_HOVER, rotor_torque_Nmm=n * c.Q_HOVER_NMM)
    return loads, record


def deck_flight(ms, S):
    dk = c.Deck(ms, f"mesh_{ms.tag}.inp")
    sup = support_321(ms)
    txt = dk.text() + c.nset("NSUP", [s[0] for s in sup])
    txt += "*BOUNDARY\n" + "".join(f"{nid},{d},{d}\n" for nid, ds in sup for d in ds)
    meta = {"case": "flight", "mesh": ms.tag, "support_nodes": sup, "steps": {}}
    m_frame = float(c.tet_volumes(ms.xyz, ms.tet10).sum() * c.RHO * 1e3)      # kg
    for n in (1, 2, 3):
        loads, rec = flight_loads(ms, S, n)
        tot = sum(loads.values()) + np.array([0, 0, -n * m_frame * c.G * 1e-3])
        rec["applied_sum_N_incl_frame_weight"] = tot.tolist()
        meta["steps"][n] = rec
        txt += ("*STEP\n*STATIC\n" + "*CLOAD, OP=NEW\n" + c.cload(loads).split("\n", 1)[1]
                + f"*DLOAD, OP=NEW\nEALL,GRAV,{n * c.G:.4f},0.,0.,-1.\n"
                + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NSUP\nRF\n*END STEP\n")
    meta["frame_mass_g_mesh"] = m_frame * 1e3
    return txt, meta


# ====================================================================================================================
# drops
# ====================================================================================================================
def motor_rigid(dk, ms, S, i, with_mass=True):
    mx, my, _ = c.MOTORS[i]
    ref_xyz = (mx, my, c.T_HUB)
    nodes = ms.nodes_of(S[f"hub_top{i}"])
    ref, rot = dk.rigid(nodes, ref_xyz)
    pts = c.motor_points(i)
    ids = dk.carried(ref, rot, ref_xyz, pts) if with_mass else []
    if not with_mass:
        dk.mass = [m for m in dk.mass]
    return ref, rot, ids, pts


def deck_flat(ms, S):
    """Energy-equivalent static unit cases for the flat drop, underside held in z."""
    dk = c.Deck(ms, f"mesh_{ms.tag}.inp")
    refs = []
    for i in range(4):
        mx, my, _ = c.MOTORS[i]
        ref_xyz = (mx, my, c.T_HUB)
        ref, rot = dk.rigid(ms.nodes_of(S[f"hub_top{i}"]), ref_xyz)
        refs.append((ref, rot))
    held = ms.nodes_of(S["underside"])
    held = held[np.isin(held, ms.nodes_of(np.concatenate([S[f"hub_top{i}"] for i in range(4)])), invert=True)]
    hx = held[np.argsort(np.hypot(ms.xyz[held, 0] - 0.0, ms.xyz[held, 1] - 30.0))[0]]
    hy = held[np.argsort(np.hypot(ms.xyz[held, 0] - 30.0, ms.xyz[held, 1] - 0.0))[0]]
    txt = dk.text() + c.nset("NHELD", held + 1) + c.nset("NREF", [r for r, _ in refs])
    txt += f"*BOUNDARY\nNHELD,3,3\n{hx + 1},1,2\n{hy + 1},2,2\n"
    out = "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NREF\nU\n*NODE PRINT, NSET=NHELD, TOTALS=ONLY\nRF\n*END STEP\n"
    # step 1: 1 N down on each motor's rigid base, at the motor centre of mass (load at the reference node + moment
    # of the 4.6 mm offset is zero for a vertical force on the axis)
    l1 = {r: np.array([0, 0, -1.0]) for r, _ in refs}
    txt += "*STEP\n*STATIC\n" + c.cload(l1) + out
    # step 2: 1 N down on the cap seat
    l2 = {}
    l, a_cap = ms.traction_loads(S["cap_seat"], (0, 0, -1.0))
    add(l2, l)
    txt += "*STEP\n*STATIC\n*CLOAD, OP=NEW\n" + c.cload(l2).split("\n", 1)[1] + out
    # step 3: 1 g on the frame's own mass
    txt += f"*STEP\n*STATIC\n*CLOAD, OP=NEW\n*DLOAD\nEALL,GRAV,{c.G:.4f},0.,0.,-1.\n" + out
    meta = {"case": "flat", "mesh": ms.tag, "held_nodes": int(len(held)), "motor_refs": refs,
            "cap_seat_area_mm2": a_cap, "inplane_nodes": [int(hx) + 1, int(hy) + 1], "v_mm_s": V_DROP}
    np.savez(os.path.join(c.WORK, f"flat_{ms.tag}_loads.npz"), cap_nodes=np.array(sorted(l2)),
             cap_f=np.array([l2[k] for k in sorted(l2)]), held=held + 1)
    return txt, meta


def deck_flat_eq(ms, S):
    """The energy-equivalent static load of the flat drop, all items at their peak together (factors from post.py
    flat): F_motor,i down on each rigid motor base, F_cap down on the cap seat, N g on the frame."""
    E = c.jload(f"flat_{ms.tag}_energy.json")
    txt, meta = deck_flat(ms, S)
    head = txt.split("*STEP")[0]
    refs = [r for r, _ in meta["motor_refs"]]
    loads = {r: np.array([0, 0, -E["F_motor_N"][i]]) for i, r in enumerate(refs)}
    l, _ = ms.traction_loads(S["cap_seat"], (0, 0, -E["F_cap_N"]))
    add(loads, l)
    txt = (head + "*STEP\n*STATIC\n" + c.cload(loads) + f"*DLOAD\nEALL,GRAV,{E['frame_load_factor_g'] * c.G:.4f},0.,0.,-1.\n"
           + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NREF\nU\n*NODE PRINT, NSET=NHELD, TOTALS=ONLY\nRF\n*END STEP\n")
    meta.update(case="flat_eq", energy=E)
    return txt, meta


def deck_corner_eq(ms, S):
    """The energy-equivalent static load of the corner drop: the inertia-relief unit case scaled to the impact force."""
    E = c.jload(f"corner_{ms.tag}_energy.json")
    txt, meta = deck_corner(ms, S, scale=E["F_peak_N"])
    meta.update(case="corner_eq", energy=E)
    return txt, meta


def floor_normal():
    """Floor normal (unit, pointing into the aircraft) in body axes for a bank BANK_DEG with guard 1 low."""
    b = math.radians(BANK_DEG)
    s1 = np.array([math.cos(math.radians(45)), math.sin(math.radians(45)), 0.0])
    return math.cos(b) * np.array([0, 0, 1.0]) - math.sin(b) * s1


def corner_patch(ms, nb, depth=0.15, half=2.5):
    """Surface nodes within `depth` of the lowest point along the floor normal, within `half` of it: where a hard
    floor first meets the bottom outer edge of guard 1."""
    surf = np.unique(ms.f6)
    h = ms.xyz[surf] @ nb
    j = surf[np.argmin(h)]
    sel = surf[(h < h.min() + depth) & (np.linalg.norm(ms.xyz[surf] - ms.xyz[j], axis=1) < half)]
    return sel, ms.xyz[j]


def aircraft_mass_model(ms, S):
    """Point-mass model of the whole aircraft (t, mm): frame by consistent nodal weights, motor units, cap on its seat
    nodes (area weights), payload six points. Returns dict with arrays and rigid-body properties."""
    w = c.body_force_weights(ms.xyz, ms.tet10, ms.n) * c.RHO
    parts = {"frame": (np.arange(ms.n), ms.xyz, w)}
    g_cap, _ = c.cap_props()
    seat = S["cap_seat"]
    capn = {}
    for f6, a in zip(ms.f6[seat], ms.area[seat]):
        for nmid in f6[3:]:
            capn[int(nmid)] = capn.get(int(nmid), 0.0) + a / 3.0
    kk = np.array(sorted(capn))
    wc = np.array([capn[k] for k in kk])
    parts["cap"] = (kk, ms.xyz[kk], wc / wc.sum() * g_cap * 1e-6)
    m_p, cg_p, I_p = c.payload_props()
    parts["payload"] = (None, np.array([p for p, _ in c.six_points(m_p * 1e-6, cg_p, I_p * 1e-6)]),
                        np.array([m for _, m in c.six_points(m_p * 1e-6, cg_p, I_p * 1e-6)]))
    for i in range(4):
        pts = c.motor_points(i)
        parts[f"motor{i}"] = (None, np.array([p for p, _ in pts]), np.array([m for _, m in pts]))
    P = np.vstack([v[1] for v in parts.values()])
    m = np.concatenate([v[2] for v in parts.values()])
    M = m.sum()
    cg = (P * m[:, None]).sum(0) / M
    d = P - cg
    I = np.einsum("i,ij->", m, d * d) * np.eye(3) - np.einsum("i,ia,ib->ab", m, d, d)
    return parts, M, cg, I


def deck_corner(ms, S, scale=1.0):
    """Inertia-relief unit case: 1 N along the floor normal on the contact patch, balanced by every mass (all loads
    times `scale` for the energy-equivalent case)."""
    nb = floor_normal()
    patch, p0 = corner_patch(ms, nb)
    parts, M, cg, I = aircraft_mass_model(ms, S)
    F = 1.0 * nb
    r = ms.xyz[patch].mean(0) - cg
    a = F / M                                    # mm/s2 (N / t)
    al = np.linalg.solve(I, np.cross(r, F))      # rad/s2
    dk = c.Deck(ms, f"mesh_{ms.tag}.inp")
    loads = {}
    # contact patch: equal nodal forces (a line of nodes on the edge)
    for nn in patch:
        loads[int(nn) + 1] = loads.get(int(nn) + 1, np.zeros(3)) + F / len(patch)
    # frame: consistent d'Alembert body force, evaluated at the nodes
    kidx, X, wf = parts["frame"]
    acc = a[None, :] + np.cross(al[None, :], X - cg)
    ff = -wf[:, None] * acc
    for nn in np.where(np.abs(wf) > 0)[0]:
        loads[int(nn) + 1] = loads.get(int(nn) + 1, np.zeros(3)) + ff[nn]
    # cap on its seat nodes
    kk, Xc, wc = parts["cap"]
    for nn, x, m in zip(kk, Xc, wc):
        loads[int(nn) + 1] = loads.get(int(nn) + 1, np.zeros(3)) - m * (a + np.cross(al, x - cg))
    # payload: its inertia force and moment about its centre, split over the four boss bores (no stiffness added)
    _, Xp, wp = parts["payload"]
    cgp = (Xp * wp[:, None]).sum(0) / wp.sum()
    fp = -(wp[:, None] * (a[None, :] + np.cross(al[None, :], Xp - cg)))
    Fp = fp.sum(0)
    Mp = np.cross(Xp - cgp, fp).sum(0)
    split = lever_split([np.r_[b, 2.2] for b in c.BOSS], cgp, Fp, Mp)
    for kb in range(4):
        l, _ = ms.traction_loads(S[f"boss{kb}"], split[kb])
        add(loads, l)
    # motors: rigid base on the hub top, inertia on the carried points
    refs = []
    for i in range(4):
        mx, my, _ = c.MOTORS[i]
        ref_xyz = (mx, my, c.T_HUB)
        ref, rot = dk.rigid(ms.nodes_of(S[f"hub_top{i}"]), ref_xyz)
        pts = c.motor_points(i)
        for p, m in pts:
            nid = dk.node(p)
            dk.parts.append(c.rigid_rows(nid, p, ref, rot, ref_xyz))
            loads[nid] = loads.get(nid, np.zeros(3)) - m * (a + np.cross(al, p - cg))
        refs.append((ref, rot))
    if scale != 1.0:
        loads = {k: v * scale for k, v in loads.items()}
    tot = sum(loads.values())
    mom = sum(np.cross((ms.xyz[k - 1] if k <= ms.n else dk.extra[k - ms.n - 1]) - cg, f) for k, f in loads.items())
    # 3-2-1 support on the underside of the body core, far from the patch
    bed = np.where(np.abs(ms.xyz[:ms.n, 2]) < 1e-6)[0]

    def near(p):
        return int(bed[np.argmin(np.linalg.norm(ms.xyz[bed, :2] - np.asarray(p), axis=1))]) + 1
    sup = [(near((-10.0, -12.0)), (1, 2, 3)), (near((-10.0, 12.0)), (1, 3)), (near((-40.0, 0.0)), (3,))]
    txt = dk.text() + c.nset("NSUP", [s[0] for s in sup]) + c.nset("NPATCH", patch + 1) + c.nset("NREF", [q for q, _ in refs])
    txt += "*BOUNDARY\n" + "".join(f"{nid},{d},{d}\n" for nid, ds in sup for d in ds)
    txt += ("*STEP\n*STATIC\n" + c.cload(loads) + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NSUP\nRF\n"
            "*NODE PRINT, NSET=NPATCH\nU\n*NODE PRINT, NSET=NREF\nU\n*NODE PRINT, NSET=NEXTRA\nU\n*END STEP\n")
    lk = np.array(sorted(loads))
    if scale == 1.0:
        np.savez(os.path.join(c.WORK, f"corner_{ms.tag}_loads.npz"), nodes=lk, f=np.array([loads[k] for k in lk]),
                 extra=np.array(dk.extra), patch=patch + 1)
    meta = {"case": "corner", "mesh": ms.tag, "bank_deg": BANK_DEG, "floor_normal_body": nb.tolist(),
            "first_contact_point_mm": p0.tolist(), "patch_nodes": int(len(patch)), "patch_centre_mm": ms.xyz[patch].mean(0).tolist(),
            "mass_g": M * 1e6, "cg_mm": cg.tolist(), "inertia_g_mm2": (I * 1e6).tolist(), "a_mm_s2_per_N": a.tolist(),
            "alpha_rad_s2_per_N": al.tolist(), "load_sum_N": tot.tolist(), "load_moment_Nmm_about_cg": mom.tolist(),
            "payload_split_N": split.tolist(), "support_nodes": sup, "motor_refs": refs, "v_mm_s": V_DROP}
    return txt, meta


# ====================================================================================================================
# modal
# ====================================================================================================================
def deck_modal(ms, S, case):
    dk = c.Deck(ms, f"mesh_{ms.tag}.inp")
    meta = {"case": case, "mesh": ms.tag, "restraint": "none (free-free)"}
    if case in ("modal_motors", "modal_full", "modal_motors110"):
        for i in range(4):
            mx, my, _ = c.MOTORS[i]
            ref_xyz = (mx, my, c.T_HUB)
            ref, rot = dk.rigid(ms.nodes_of(S[f"hub_top{i}"]), ref_xyz)
            dk.carried(ref, rot, ref_xyz, c.motor_points(i))
        meta["motor_unit_g"] = sum(c.MOTOR_UNIT_G.values())
    if case == "modal_full":
        m_p, cg_p, I_p = c.payload_props()
        bores = np.concatenate([ms.nodes_of(S[f"boss{k}"]) for k in range(4)])
        ref, rot = dk.rigid(bores, cg_p)
        dk.carried(ref, rot, cg_p, c.six_points(m_p * 1e-6, cg_p, I_p * 1e-6))
        parts, _, _, _ = aircraft_mass_model(ms, S)
        for nn, m in zip(parts["cap"][0], parts["cap"][2]):
            dk.mass.append((int(nn) + 1, float(m)))
        meta.update(payload_g=m_p, payload_cg_mm=cg_p.tolist(), cap_g=c.cap_props()[0], n_bore_nodes=int(len(bores)))
    txt = dk.text() + f"*STEP\n*FREQUENCY\n{N_MODES[case]}\n*NODE FILE\nU\n*END STEP\n"
    return txt, meta


DECKS = {"flight": deck_flight, "flat": deck_flat, "corner": deck_corner, "flat_eq": deck_flat_eq, "corner_eq": deck_corner_eq}


def main(argv):
    tag, cases = argv[0], [a for a in argv[1:] if not a.startswith("--")]
    ms = c.Mesh(tag)
    S = surface_sets(ms)
    c.log(tag, {k: int(len(v)) for k, v in S.items()})
    for case in cases:
        job = f"{case}_{tag}"
        if case.startswith("modal"):
            txt, meta = deck_modal(ms, S, case)
        else:
            txt, meta = DECKS[case](ms, S)
        open(os.path.join(c.WORK, job + ".inp"), "w").write(txt)
        if "--deck-only" not in argv:
            meta["solve_s"] = round(c.run_ccx(job), 1)
        c.jdump(meta, os.path.join(c.WORK, job + "_meta.json"))


if __name__ == "__main__":
    main(sys.argv[1:])
