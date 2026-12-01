"""Drop to failure by the energy method, calibrated on the CalculiX stiffness of each attitude.

    python3 drop_energy.py          (after ir_cases.py)

The aircraft is a rigid body (110.2 g; centre of mass and inertia from the mesh and the mass list, ir_cases.Model) that
meets a rigid floor through the frame, which acts as a linear spring at each contact. The spring and the stress per
newton come from the quasi-static inertia-relief cases of ir_cases.py: the contact force is balanced by the inertia of
every mass (frame, cell, motors and props, board, XIAO, flow sensor, camera, canopy, wiring, feet), so the masses are
carried where they sit. Compliance c = 2 U / F^2 from the strain energy. No damping, no rebound loss, frictionless
floor, no strain-rate effect.

  flat          level: the four feet together, F = v sqrt(m / c_flat) on each foot (c_flat for 1 N on each foot)
  one guard     banked toward one motor diagonal (10 deg; 5 to 45 deg swept): the bed-face edge of that guard meets the
                floor first. First impact: F = v sqrt(m_eff / c_n), m_eff the mass seen at the edge along the floor
                normal (rigid body), c_n from the 2 x 2 compliance of the edge (axial and inward). The planar model
                then follows the aircraft until it leaves the floor, with springs at the guard edge and at the feet,
                so the feet that come down next are counted (elastic: no energy lost at any contact).
  corner        on edge, centre of mass above the outermost point of one guard (its lip nose): F = v sqrt(m / c)
  nose          nose down, centre of mass above the nose edge: lip noses of guards 1 and 4 at their +x points,
                F = v sqrt(m / c_pair) on each
  (pitched nose down, 10 deg: the bed-face edges of guards 1 and 4 at +x meet the floor first, planar model in the x-z
   plane: the touchdown of a forward-flying aircraft)

Stress: hot-spot values (hotspot.py) of the in-plane principal stress, the across-layer normal stress and the
interface shear. First yield where the hot spot reaches the low end of the strength range of its direction, first
crack where it reaches the central value, crack near certain at the high end (printed PLA is linear to its strength
and brittle, so permanent damage and cracking are separated by the scatter of the strength, not by plasticity).
Writes work/drop_energy.json and work/plot_drop_curves.mat.
"""
import math
import os

import numpy as np

import hotspot as hs
import xcommon as x

c, fc = x.c, x.fc

# (est from cited data, docs/record/notes/drop_fatigue.md section 2)
STRENGTH = {"inplane": {"low": 39.0, "central": 45.0, "high": 54.0},
            "across": {"low": 20.0, "central": 27.0, "high": 35.0}}
V_GRID = np.round(np.arange(0.05, 4.501, 0.05), 3)          # impact speed, m/s
BANK_SWEEP = (5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 45.0)
BANK_REP = 10.0
PITCH_REP = 10.0
D18_V = (1.42, 1.47)       # range-loss touchdown from 1.0 m (docs/record/notes/sil.md D-18)
HALF_M_V = (1.10, 1.14)    # from 0.5 m
G_MS2 = 9.81


def load_ir(name):
    d = np.load(os.path.join(x.WORK, f"{name}_field.npz"))
    meta = x.jload(f"{name}_meta.json")
    return d["S"].astype(np.float64), meta


def full_disp(fr, name):
    """Displacement of the mesh nodes (frd) and of the carried points (dat) of an inertia-relief case."""
    U = np.full((fr.n + x.N_EXTRA, 3), np.nan)
    U[:fr.n] = np.load(os.path.join(x.WORK, f"{name}_field.npz"))["U"]
    for title, rows in c.read_dat_blocks(os.path.join(x.WORK, f"{name}.dat")):
        if title.startswith("displacements"):
            for r in rows:
                U[int(r[0]) - 1] = r[1:4]
    return U


def cross_work(fr, case_f, case_u):
    """sum f.u: the loads of one case (contact and inertia) times the displacement of another (Betti)."""
    ld = np.load(os.path.join(x.WORK, f"{case_f}_loads.npz"))
    U = full_disp(fr, case_u)
    return float((U[ld["nodes"] - 1] * ld["forces"]).sum())


def compliance_2x2(fr, case_a, case_b):
    """Compliance (mm/N) of one contact patch in the basis of the two unit directions of case_a and case_b."""
    caa = 2 * x.jload(f"{case_a}_meta.json")["post"]["strain_energy_Nmm"]
    cbb = 2 * x.jload(f"{case_b}_meta.json")["post"]["strain_energy_Nmm"]
    cab = cross_work(fr, case_a, case_b)
    cba = cross_work(fr, case_b, case_a)
    return np.array([[caa, 0.5 * (cab + cba)], [0.5 * (cab + cba), cbb]]), (cab, cba)


def effective_mass(M, cg, I, r_contact, n):
    r = np.asarray(r_contact, dtype=float) - cg
    rxn = np.cross(r, n)
    return 1.0 / (1.0 / M + rxn @ np.linalg.solve(I, rxn))


def planar_impact(v, theta_deg, contacts, M, I_axis, cg_sz, dt=1e-5, t_max=0.08):
    """Planar rigid body (mass M tonne, inertia I_axis tonne mm2 about the CG) falling at v (m/s) with a tilt theta
    (deg, positive = the +s side down) onto a rigid floor through linear springs at body points.

    contacts: list of dicts {name, s, z, k (N/mm) or c_fun(phi) (compliance along the floor normal, mm/N), mult}
    (body coordinates in the vertical plane of the tilt; mult = number of identical contacts the entry stands for).
    Returns per contact the largest force (N, per contact), the tilt at that moment and the floor-normal deflection."""
    vmm = v * 1000.0
    s_g, z_g = cg_sz
    phi = math.radians(theta_deg)

    def heights(Xg, Yg, ph):
        out = []
        for k in contacts:
            ds, dz = k["s"] - s_g, k["z"] - z_g
            out.append((Xg + ds * math.cos(ph) + dz * math.sin(ph), Yg - ds * math.sin(ph) + dz * math.cos(ph)))
        return out
    Yg = -min(y for _, y in heights(0.0, 0.0, phi))
    Xg, vy, om = 0.0, -vmm, 0.0
    best = {k["name"]: {"F_N": 0.0, "phi_deg": theta_deg, "defl_mm": 0.0, "t_ms": 0.0} for k in contacts}
    touched, t = False, 0.0
    while t < t_max:
        Fy, tau, anyc = 0.0, 0.0, False
        for k, (Xk, Yk) in zip(contacts, heights(Xg, Yg, phi)):
            if Yk < 0.0:
                cn = k["c_fun"](math.degrees(phi)) if "c_fun" in k else 1.0 / k["k"]
                F = -Yk / cn
                anyc = True
                Fy += F * k["mult"]
                tau += -(Xk - Xg) * F * k["mult"]
                b = best[k["name"]]
                if F > b["F_N"]:
                    b.update(F_N=F, phi_deg=math.degrees(phi), defl_mm=-Yk, t_ms=t * 1e3)
        touched |= anyc
        vy += (Fy / M - x.G) * dt
        om += tau / I_axis * dt
        Yg += vy * dt
        phi += om * dt
        t += dt
        if touched and not anyc and vy > 0:
            break
    return best


def main():
    fr = fc.Frame(x.TAG)
    F = hs.Field(fr)
    mflat = x.jload("IR_flat_meta.json")
    M = mflat["mass_g"] * 1e-6
    cg = np.array(mflat["cg_mm"])
    I = np.array(mflat["inertia_g_mm2"]) * 1e-6
    s1 = x.motor_frame(0)[1]
    ex = np.array([1.0, 0.0, 0.0])
    out = {"method": "energy method on inertia-relief CalculiX cases (ir_cases.py)",
           "rigid_body": {"mass_g": M * 1e6, "cg_mm": cg.round(3).tolist(), "inertia_g_mm2": (I * 1e6).round(0).tolist()},
           "strength_MPa": STRENGTH, "hot_spot_volume_mm3": hs.V0, "contact_exclusion_mm": hs.EXCL_R}

    S = {k: load_ir(k) for k in ("IR_flat", "IR_foot1", "IR_g1b_z", "IR_g1b_in", "IR_g1n_in", "IR_nose_x",
                                 "IR_front_z", "IR_front_x")}
    cU = {k: 2 * m["post"]["strain_energy_Nmm"] for k, (_, m) in S.items()}          # mm/N for 1 N per contact
    Cg, rec_g = compliance_2x2(fr, "IR_g1b_z", "IR_g1b_in")
    Cf, rec_f = compliance_2x2(fr, "IR_front_z", "IR_front_x")
    out["compliance_mm_per_N"] = {"flat_1N_each_foot": cU["IR_flat"], "one_foot": cU["IR_foot1"],
                                  "guard1_bed_edge_basis_z_inward": Cg.tolist(), "reciprocity_guard": rec_g,
                                  "front_bed_edges_1N_each_basis_z_minus_x": Cf.tolist(), "reciprocity_front": rec_f,
                                  "corner_lip_nose": cU["IR_g1n_in"], "nose_lip_noses_1N_each": cU["IR_nose_x"]}
    out["stiffness_N_per_mm"] = {"flat_per_foot": 4.0 / cU["IR_flat"], "one_foot": 1.0 / cU["IR_foot1"],
                                 "guard_edge_axial": 1.0 / Cg[0, 0], "guard_edge_inward": 1.0 / Cg[1, 1],
                                 "corner": 1.0 / cU["IR_g1n_in"], "nose_per_guard": 2.0 / cU["IR_nose_x"]}

    excl = []
    for k, (_, m) in S.items():
        for g in m["groups"]:
            excl += [n - 1 for n in g["nodes"]]
    keep = F.exclusion(np.unique(excl))

    def hot(Sf):
        return F.hot(Sf, keep)

    unit = {"flat_per_N_each_foot": S["IR_flat"][0], "one_foot_per_N": S["IR_foot1"][0],
            "corner_per_N": S["IR_g1n_in"][0], "nose_per_N_each": S["IR_nose_x"][0]}
    hot_unit = {k: hot(v) for k, v in unit.items()}

    def guard_field(theta):
        t = math.radians(theta)
        return math.cos(t) * S["IR_g1b_z"][0] + math.sin(t) * S["IR_g1b_in"][0]

    def front_field(theta):
        t = math.radians(theta)
        return math.cos(t) * S["IR_front_z"][0] + math.sin(t) * S["IR_front_x"][0]

    def c_guard(phi_deg):
        t = math.radians(phi_deg)
        n = np.array([math.cos(t), math.sin(t)])
        return float(n @ Cg @ n)

    def c_front(phi_deg):
        t = math.radians(phi_deg)
        n = np.array([math.cos(t), math.sin(t)])
        return float(n @ Cf @ n)

    # ---------------- closed-form attitudes: force per contact per m/s (F = v sqrt(m_eff / c))
    att = {}
    for a, mass, cc, n_c, key in (("flat", M, cU["IR_flat"], 4, "flat_per_N_each_foot"),
                                  ("corner", M, cU["IR_g1n_in"], 1, "corner_per_N"),
                                  ("nose", M, cU["IR_nose_x"], 2, "nose_per_N_each")):
        fp = 1000.0 * math.sqrt(mass / cc)            # N per m/s: t and mm/N, v in mm/s
        h = hot_unit[key]
        att[a] = {"contacts": n_c, "effective_mass_g": mass * 1e6, "compliance_mm_per_N": cc,
                  "force_per_contact_N_per_mps": fp, "hot_per_N": h,
                  "hot_per_mps": {k: h[k]["hot_MPa"] * fp for k in hs.COMPONENTS},
                  "contact_deflection_mm_per_mps": fp * cc / n_c if n_c > 1 else fp * cc}
    # one guard, first impact only (closed form)
    p_edge = np.array(S["IR_g1b_z"][1]["groups"][0]["point_mm"])
    p_front = np.array(S["IR_front_z"][1]["groups"][0]["point_mm"])
    gi = {}
    for th in BANK_SWEEP:
        t = math.radians(th)
        n_b = math.cos(t) * np.array([0.0, 0.0, 1.0]) - math.sin(t) * s1
        me = effective_mass(M, cg, I, p_edge, n_b)
        fp = 1000.0 * math.sqrt(me / c_guard(th))
        h = hot(guard_field(th))
        gi[str(th)] = {"effective_mass_g": me * 1e6, "compliance_mm_per_N": c_guard(th),
                       "force_per_mps": fp, "deflection_per_mps_mm": fp * c_guard(th),
                       "foot1_gap_mm": 55.11 * math.sin(t) - 5.0 * math.cos(t),
                       "hot_per_mps": {k: h[k]["hot_MPa"] * fp for k in hs.COMPONENTS},
                       "hot_where": {k: (h[k]["hot_region"], h[k]["hot_at_mm"]) for k in hs.COMPONENTS}}
    out["one_guard_first_impact"] = gi

    # ---------------- planar models: bank toward motor 1 (diagonal plane), pitch nose down (x-z plane)
    sq2 = math.sqrt(2.0)
    cg_s = float(cg @ s1)
    I_t = float(np.array([-1, 1, 0]) / sq2 @ I @ (np.array([-1, 1, 0]) / sq2))
    I_y = float(I[1, 1])
    s_edge = float(p_edge @ s1)
    x_edge = float(p_front[0])
    k_f1 = 1.0 / cU["IR_foot1"]
    foot_s = c.P["foot_r"]
    zf = -c.P["foot_h"]
    xf = foot_s / sq2
    bank_contacts = [
        {"name": "guard1_edge", "s": s_edge, "z": 0.0, "c_fun": c_guard, "mult": 1},
        {"name": "guard3_edge", "s": -s_edge, "z": 0.0, "c_fun": lambda p: c_guard(-p), "mult": 1},
        {"name": "foot1", "s": foot_s, "z": zf, "k": k_f1, "mult": 1},
        {"name": "feet2_4", "s": 0.0, "z": zf, "k": k_f1, "mult": 2},
        {"name": "foot3", "s": -foot_s, "z": zf, "k": k_f1, "mult": 1}]
    pitch_contacts = [
        # Cf is for 1 N on each of the two edges: the compliance of each edge is half of it
        {"name": "front_edges", "s": x_edge, "z": 0.0, "c_fun": lambda p: 0.5 * c_front(p), "mult": 2},
        {"name": "rear_edges", "s": -x_edge, "z": 0.0, "c_fun": lambda p: 0.5 * c_front(-p), "mult": 2},
        {"name": "feet1_4", "s": xf, "z": zf, "k": k_f1, "mult": 2},
        {"name": "feet2_3", "s": -xf, "z": zf, "k": k_f1, "mult": 2}]
    out["planar"] = {"bank_axis_inertia_g_mm2": I_t * 1e6, "pitch_inertia_g_mm2": I_y * 1e6, "cg_s_mm": cg_s,
                     "guard_edge_s_mm": s_edge, "front_edge_x_mm": x_edge, "foot_s_mm": foot_s,
                     "foot_tip_z_mm": zf, "foot_stiffness_N_per_mm": k_f1}
    hot_foot = hot_unit["one_foot_per_N"]
    cache = {}

    def hot_g(theta, front=False):
        key = (round(theta, 1), front)
        if key not in cache:
            cache[key] = hot(front_field(theta) if front else guard_field(theta))
        return cache[key]

    def planar_curve(theta, front, grid=V_GRID):
        cons = pitch_contacts if front else bank_contacts
        Iax = I_y if front else I_t
        cgp = (float(cg[0]), float(cg[2])) if front else (cg_s, float(cg[2]))
        rows = []
        for v in grid:
            b = planar_impact(float(v), theta, cons, M, Iax, cgp)
            g = b["front_edges" if front else "guard1_edge"]
            hg = hot_g(round(g["phi_deg"] if g["F_N"] > 0 else theta), front)
            feet = [b[k]["F_N"] for k in (("feet1_4", "feet2_3") if front else ("foot1", "feet2_4", "foot3"))]
            ff = max(feet)
            row = {"v": float(v), "guard_F_N": g["F_N"], "guard_defl_mm": g["defl_mm"], "foot_F_max_N": ff,
                   "feet_F_N": feet}
            for k in hs.COMPONENTS:
                row[k + "_guard"] = g["F_N"] * hg[k]["hot_MPa"]
                row[k + "_feet"] = ff * hot_foot[k]["hot_MPa"]
                row[k] = max(row[k + "_guard"], row[k + "_feet"])
            rows.append(row)
        return rows

    curves = {}
    for a in ("flat", "corner", "nose"):
        curves[a] = [dict(v=float(v), force_per_contact_N=att[a]["force_per_contact_N_per_mps"] * v,
                          **{k: att[a]["hot_per_mps"][k] * v for k in hs.COMPONENTS}) for v in V_GRID]
    curves["one_guard"] = planar_curve(BANK_REP, False)
    curves["nose_pitched_10"] = planar_curve(PITCH_REP, True)
    grid2 = np.round(np.arange(0.1, 4.501, 0.1), 3)
    sweep = {"bank": {th: planar_curve(th, False, grid2) for th in BANK_SWEEP}}

    def threshold(rows, comp, level):
        Sv = STRENGTH["across" if comp in ("across", "shear") else "inplane"][level]
        vs = np.array([r["v"] for r in rows])
        ss = np.array([r[comp] for r in rows])
        above = np.where(ss >= Sv)[0]
        if len(above) == 0:
            return None
        j = above[0]
        if j == 0:
            return float(vs[0] * Sv / ss[0])
        return float(np.interp(Sv, [ss[j - 1], ss[j]], [vs[j - 1], vs[j]]))

    def summary(rows):
        res = {}
        for level in ("low", "central", "high"):
            per = {comp: threshold(rows, comp, level) for comp in hs.COMPONENTS}
            vals = {k: v for k, v in per.items() if v is not None}
            gov = min(vals, key=vals.get) if vals else None
            v = vals[gov] if gov else None
            res[level] = {"per_measure_mps": per, "governing_measure": gov, "speed_mps": v,
                          "height_mm": (v ** 2 / (2 * G_MS2) * 1000.0) if v else None}
        res["first_yield_mps"] = res["low"]["speed_mps"]
        res["first_crack_mps"] = res["central"]["speed_mps"]
        res["crack_certain_mps"] = res["high"]["speed_mps"]
        return res

    out["attitudes"] = {}
    for a, rows in curves.items():
        d = {"summary": summary(rows)}
        if a in att:
            d.update(att[a])
        for vv, tag in ((D18_V, "d18"), (HALF_M_V, "half_m")):
            vs = [r["v"] for r in rows]
            d[tag] = {k: [float(np.interp(v, vs, [r[k] for r in rows])) for v in vv] for k in hs.COMPONENTS}
            if a in ("one_guard", "nose_pitched_10"):
                for k in ("guard_F_N", "guard_defl_mm", "foot_F_max_N"):
                    d[tag][k] = [float(np.interp(v, vs, [r[k] for r in rows])) for v in vv]
            else:
                d[tag]["force_per_contact_N"] = [att[a]["force_per_contact_N_per_mps"] * v for v in vv]
        out["attitudes"][a] = d
    out["bank_sweep"] = {str(th): summary(rows) for th, rows in sweep["bank"].items()}
    out["bank_sweep_at_1p45"] = {str(th): {k: float(np.interp(1.45, [r["v"] for r in rows], [r[k] for r in rows]))
                                           for k in ("inplane", "across", "shear", "guard_F_N", "foot_F_max_N")}
                                 for th, rows in sweep["bank"].items()}
    out["hot_unit"] = hot_unit
    out["curves"] = curves
    x.jdump(out, "drop_energy.json")
    names = ["flat", "one_guard", "corner", "nose"]
    arr = {}
    for i, a in enumerate(names):
        rows = curves[a]
        arr[f"v{i + 1}"] = np.array([r["v"] for r in rows])
        for k in hs.COMPONENTS:
            arr[f"{k}{i + 1}"] = np.array([r[k] for r in rows])
    c.savemat4(os.path.join(x.WORK, "plot_drop_curves.mat"), **arr)
    for a in names + ["nose_pitched_10"]:
        s = out["attitudes"][a]["summary"]
        x.log(a, "yield", s["first_yield_mps"], "crack", s["first_crack_mps"], "certain", s["crack_certain_mps"],
              "gov", s["central"]["governing_measure"])


if __name__ == "__main__":
    main()
