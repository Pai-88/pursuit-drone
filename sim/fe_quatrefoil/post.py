"""Read the CalculiX results of the Quatrefoil study and reduce them to numbers (no solving here).

    python3 post.py flight <tag>      flight steps: peaks by region, hot spots, hub deflection, support reactions
    python3 post.py modal <tag> <case>
    python3 post.py flat <tag>        unit cases -> energy factors (work/flat_<tag>_energy.json)
    python3 post.py corner <tag>      unit case -> compliance, effective mass, impact force (work/corner_<tag>_energy.json)
    python3 post.py eq <tag> <flat_eq|corner_eq>
    python3 post.py sub <level> <motor> <gtag> <case>

Stress measures (the frame prints upright, layers in x-y): von Mises; largest in-plane principal (along the layers);
szz (across the layers); interface shear sqrt(syz^2 + szx^2). Hot spot = level exceeded in 0.1 mm3 of material
(sim/fe_extra/hotspot.py); peak node also given. Nodes of elements with shape quality under 0.01 (slivers where the
lip meets the nose skin, 0.0x % of the elements) are left out of every peak and listed.
"""
import math
import os
import sys

import numpy as np

import cases as cs
import fq_common as c

V0 = 0.1


def regions(ms):
    """Region of every node. The spoke roots get their own labels: at the hub (r 6.8 to 8.6 about the motor axis,
    z < 3; r5 puts its R 1.5 / R 0.5 fillets there) and at the duct wall (r 24.6 to 27.2, z < 6, within 3 mm of a spoke
    centreline, at a + 180 and a +- 60 deg; r3_build.py hub_units)."""
    p = ms.xyz
    lab = np.full(ms.n, "body", dtype=object)
    for i, (mx, my, a) in enumerate(c.MOTORS):
        r = np.hypot(p[:, 0] - mx, p[:, 1] - my)
        th = np.arctan2(p[:, 1] - my, p[:, 0] - mx)
        dang = np.min([np.abs((th - math.radians(a + k) + np.pi) % (2 * np.pi) - np.pi) for k in (180.0, 60.0, -60.0)], axis=0)
        arc = dang * r
        lab[(r >= 26.1) & (r < 31.5) & (p[:, 2] < 12.6)] = "duct wall"
        lab[(r >= 26.1) & (r < 31.5) & (p[:, 2] >= 12.6)] = "duct lip"
        lab[(r < 26.1) & (p[:, 2] < 6.0) & (r >= 8.6)] = "spokes"
        lab[(r >= 24.6) & (r < 27.2) & (p[:, 2] < 6.0) & (arc < 3.0)] = "spoke root at duct wall"
        lab[(r >= 6.8) & (r < 8.6) & (p[:, 2] < 3.0)] = "spoke root at hub"
        lab[(r < 6.8) & (p[:, 2] < 3.0)] = "hub disc"
    for bx, by in c.BOSS:
        lab[(np.hypot(p[:, 0] - bx, p[:, 1] - by) < 2.6) & (p[:, 2] < 4.7)] = "tray boss"
    lab[(lab == "body") & (p[:, 2] > 12.0)] = "upper body and cap seat"
    return lab


def motor_of(ms):
    d = np.stack([np.hypot(ms.xyz[:, 0] - m[0], ms.xyz[:, 1] - m[1]) for m in c.MOTORS], axis=1)
    return d.argmin(1) + 1


def bad_nodes(ms):
    q = np.load(os.path.join(c.WORK, f"mesh_{ms.tag}.npz"))["quality"]
    return np.unique(ms.tet10[q < 0.01]), int((q < 0.01).sum())


def measures(S):
    return {"von_mises": c.von_mises(S), "inplane": c.inplane_principal(S), "inplane_min": c.inplane_min(S),
            "across": c.across_normal(S), "across_min": c.across_normal(S), "shear": c.across_shear(S)}


class Field:
    def __init__(self, ms, exclude=()):
        self.ms = ms
        self.vol = c.node_volume(ms.xyz, ms.tet10, ms.n)
        self.lab = regions(ms)
        self.mot = motor_of(ms)
        bad, self.n_bad_el = bad_nodes(ms)
        self.keep = self.vol > 0
        self.keep[bad] = False
        if len(exclude):
            from scipy.spatial import cKDTree
            d, _ = cKDTree(ms.xyz[np.asarray(exclude, dtype=int)]).query(ms.xyz, distance_upper_bound=3.0)
            self.keep &= ~np.isfinite(d)

    def stats(self, S, sel=None):
        m = measures(np.nan_to_num(S[:self.ms.n]))
        keep = self.keep if sel is None else (self.keep & sel)
        idx = np.where(keep)[0]
        out = {}
        for k, v in m.items():
            vals = -v[idx] if k in ("inplane_min", "across_min") else v[idx]
            j = int(idx[np.argmax(vals)])
            hv, jj = c.p_volume(vals, self.vol[idx], V0)
            sgn = -1 if k in ("inplane_min", "across_min") else 1
            out[k] = {"peak_MPa": sgn * float(vals.max()), "peak_at_mm": self.ms.xyz[j].round(2).tolist(),
                      "peak_region": str(self.lab[j]), "peak_motor": int(self.mot[j]),
                      "hot_MPa": sgn * hv, "hot_at_mm": self.ms.xyz[idx[jj]].round(2).tolist(), "hot_region": str(self.lab[idx[jj]]),
                      "peak_node": j + 1}
        return out

    def by_region(self, S):
        out = {}
        for r in sorted(set(self.lab)):
            out[r] = {k: {"peak_MPa": v["peak_MPa"], "hot_MPa": v["hot_MPa"], "at": v["peak_at_mm"], "motor": v["peak_motor"]}
                      for k, v in self.stats(S, self.lab == r).items()}
        return out


def rigid_fit(X, U):
    """Least-squares rigid motion (t, phi) of points X with displacements U: u = t + phi x (x - xc). Returns t, phi, xc."""
    xc = X.mean(0)
    A = np.zeros((3 * len(X), 6))
    for k, x in enumerate(X - xc):
        A[3 * k:3 * k + 3, :3] = np.eye(3)
        A[3 * k:3 * k + 3, 3:] = -np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    sol, *_ = np.linalg.lstsq(A, U.ravel(), rcond=None)
    return sol[:3], sol[3:], xc


def remove_rigid(ms, U, nodes):
    """Displacements with the rigid motion of the listed nodes taken out."""
    t, phi, xc = rigid_fit(ms.xyz[nodes], U[nodes])
    return U - (t[None, :] + np.cross(phi[None, :], ms.xyz - xc))


def tip_gap_change(ms, U, S):
    """Change of the blade-tip-to-throat gap at the prop plane (z 11.6), per motor: throat wall nodes (r 26.25 +- 0.1,
    z 11.6 +- 0.3) against the prop disc carried rigidly by the hub (rigid fit of the hub top). Positive closes the gap.
    Returns the largest closing per motor (mm) and its azimuth (deg from the outboard diagonal)."""
    out = []
    for i, (mx, my, a) in enumerate(c.MOTORS):
        r = np.hypot(ms.xyz[:, 0] - mx, ms.xyz[:, 1] - my)
        w = np.where((np.abs(r - c.RI) < 0.1) & (np.abs(ms.xyz[:, 2] - c.Z_PROP) < 0.3))[0]
        hub = ms.nodes_of(S[f"hub_top{i}"])
        t, phi, xc = rigid_fit(ms.xyz[hub], U[hub])
        er = np.c_[ms.xyz[w, 0] - mx, ms.xyz[w, 1] - my, np.zeros(len(w))] / r[w, None]
        tip = np.c_[mx + c.R_PROP * er[:, 0], my + c.R_PROP * er[:, 1], np.full(len(w), c.Z_PROP)]
        u_tip = t[None, :] + np.cross(phi[None, :], tip - xc)
        closing = np.einsum("ij,ij->i", u_tip - U[w], er)
        j = int(np.argmax(closing))
        az = (math.degrees(math.atan2(er[j, 1], er[j, 0])) - a + 180) % 360 - 180
        out.append({"closing_mm": float(closing[j]), "azimuth_deg": round(az, 1), "n_wall_nodes": int(len(w))})
    return out


def nsum_rf(fn):
    rows = [r for t, r in c.read_dat_blocks(fn) if t.lower().startswith("forces")]
    return [r[:, 1:4].sum(0).tolist() for r in rows]


def flight(tag):
    ms = c.Mesh(tag)
    F = Field(ms)
    steps = c.read_frd(os.path.join(c.WORK, f"flight_{tag}.frd"), ms.n)
    meta = c.jload(f"flight_{tag}_meta.json")
    S = cs.surface_sets(ms)
    boss = np.concatenate([ms.nodes_of(S[f"boss{k}"]) for k in range(4)])
    out = {"mesh": tag, "nodes": ms.n, "excluded_sliver_elements": F.n_bad_el, "support_reaction_sum_N": nsum_rf(os.path.join(c.WORK, f"flight_{tag}.dat"))}
    for k, st in enumerate(steps):
        n = k + 1
        U = remove_rigid(ms, np.nan_to_num(st["DISP"][:ms.n]), boss)
        hub = [float(U[ms.nodes_of(S[f"hub_top{i}"]), 2].mean()) for i in range(4)]
        out[f"n{n}"] = {"overall": F.stats(st["STRESS"]), "by_region": F.by_region(st["STRESS"]),
                        "max_disp_mm": float(np.nanmax(np.linalg.norm(U, axis=1))),
                        "hub_uz_rel_bosses_mm": hub, "tip_gap_closing": tip_gap_change(ms, U, S),
                        "load_record": meta["steps"][str(n)]}
    c.jdump(out, os.path.join(c.WORK, f"post_flight_{tag}.json"))
    s = out["n1"]["overall"]
    c.log("flight", tag, {k: (round(v["peak_MPa"], 3), round(v["hot_MPa"], 3), v["peak_region"]) for k, v in s.items()},
          "hub uz", [round(h, 4) for h in out["n1"]["hub_uz_rel_bosses_mm"]], "reactions", out["support_reaction_sum_N"])
    return out


def modal(tag, case):
    ms = c.Mesh(tag)
    fq = c.read_dat_eigen(os.path.join(c.WORK, f"{case}_{tag}.dat"))[0]
    lab = regions(ms)
    vol = c.node_volume(ms.xyz, ms.tet10, ms.n)
    steps = c.read_frd(os.path.join(c.WORK, f"{case}_{tag}.frd"), ms.n, want=("DISP",))
    modes = []
    mot = motor_of(ms)
    for k, (f, st) in enumerate(zip(fq, steps)):
        U = np.nan_to_num(st["DISP"][:ms.n])
        a = np.linalg.norm(U, axis=1)
        e = vol * a ** 2
        share = {r: float(e[lab == r].sum() / e.sum()) for r in set(lab)}
        j = int(np.argmax(a))
        # hub = the hub disc and its spoke-root ring (r under 8.6 mm about the motor axis, z under 3 mm)
        hub = (lab == "hub disc") | (lab == "spoke root at hub") | (lab == "hub")
        hubr = [float(a[hub & (mot == i + 1)].max() / max(a.max(), 1e-30)) for i in range(4)]
        modes.append({"mode": k + 1, "Hz": float(f), "max_at_mm": ms.xyz[j].round(1).tolist(), "max_region": str(lab[j]),
                      "hub_to_max_ratio": [round(h, 3) for h in hubr],
                      "max_motor": int(mot[j]), "frame_strain_share": {r: round(v, 3) for r, v in sorted(share.items(), key=lambda x: -x[1])[:3]}})
    out = {"case": case, "mesh": tag, "modes": modes}
    c.jdump(out, os.path.join(c.WORK, f"post_{case}_{tag}.json"))
    c.log(case, tag, [round(m["Hz"], 1) for m in modes[:16]])
    return out


def work_of(loads_nodes, loads_f, U):
    return 0.5 * float(np.einsum("ij,ij->", loads_f, U[loads_nodes - 1]))


def flat(tag):
    ms = c.Mesh(tag)
    meta = c.jload(f"flat_{tag}_meta.json")
    nn = ms.n + 2 * 4 + 10
    steps = c.read_frd(os.path.join(c.WORK, f"flat_{tag}.frd"), nn, want=("DISP",))
    refs = [r for r, _ in meta["motor_refs"]]
    blocks = [r for t, r in c.read_dat_blocks(os.path.join(c.WORK, f"flat_{tag}.dat")) if t.lower().startswith("displacements")]
    # step 1: the motor reference nodes' displacement (printed, they are not element nodes)
    uz_ref = blocks[0][:, 3]
    k_m = [-1.0 / u for u in uz_ref]
    m_m = sum(c.MOTOR_UNIT_G.values()) * 1e-6
    v = meta["v_mm_s"]
    F_m = [v * math.sqrt(k * m_m) for k in k_m]
    # step 2: cap seat, energy -> stiffness
    L = np.load(os.path.join(c.WORK, f"flat_{tag}_loads.npz"))
    U2 = np.nan_to_num(steps[1]["DISP"])
    w2 = work_of(L["cap_nodes"], L["cap_f"], U2)
    k_cap = 1.0 / (2 * w2)
    g_cap, _ = c.cap_props()
    F_cap = v * math.sqrt(k_cap * g_cap * 1e-6)
    # step 3: 1 g on the frame: strain energy of the consistent body force
    w = c.body_force_weights(ms.xyz, ms.tet10, ms.n) * c.RHO * c.G
    U3 = np.nan_to_num(steps[2]["DISP"][:ms.n])
    w3 = 0.5 * float(-(w * U3[:, 2]).sum())
    m_frame = float(c.tet_volumes(ms.xyz, ms.tet10).sum() * c.RHO)
    KE = 0.5 * m_frame * v * v
    N = math.sqrt(KE / w3)
    out = {"mesh": tag, "v_mm_s": v, "k_motor_N_per_mm": k_m, "F_motor_N": F_m, "k_cap_N_per_mm": k_cap, "F_cap_N": F_cap,
           "frame_energy_1g_mJ": w3, "frame_KE_mJ": KE, "frame_load_factor_g": N, "motor_KE_mJ": 0.5 * m_m * v * v,
           "method": "energy-equivalent static load: rigid floor, underside held in z; each item a mass on the frame's "
                     "static spring, 1/2 m v^2 = 1/2 F^2 / k; the frame's own mass by its 1 g deflection shape; the three "
                     "peaks applied together (an upper bound: they ring at different frequencies)"}
    c.jdump(out, os.path.join(c.WORK, f"flat_{tag}_energy.json"))
    c.log("flat", tag, {k: (np.round(v, 2).tolist() if isinstance(v, list) else round(v, 3)) for k, v in out.items() if k not in ("method", "mesh")})
    return out


def corner(tag):
    ms = c.Mesh(tag)
    meta = c.jload(f"corner_{tag}_meta.json")
    L = np.load(os.path.join(c.WORK, f"corner_{tag}_loads.npz"))
    extra = L["extra"]
    nn = ms.n + len(extra)
    st = c.read_frd(os.path.join(c.WORK, f"corner_{tag}.frd"), nn, want=("DISP",))[0]
    U = np.nan_to_num(st["DISP"])
    # extra (carried and reference) nodes are not element nodes: their displacements come from the .dat print
    for t, r in c.read_dat_blocks(os.path.join(c.WORK, f"corner_{tag}.dat")):
        if "for set nextra" in t.lower():
            U[r[:, 0].astype(int) - 1] = r[:, 1:4]
    W = 0.5 * float(np.einsum("ij,ij->", L["f"], U[L["nodes"] - 1]))
    comp = 2 * W / 1.0 ** 2
    nb = np.array(meta["floor_normal_body"])
    M = meta["mass_g"] * 1e-6
    I = np.array(meta["inertia_g_mm2"]) * 1e-6
    r = np.array(meta["patch_centre_mm"]) - np.array(meta["cg_mm"])
    rxn = np.cross(r, nb)
    m_eff = 1.0 / (1.0 / M + rxn @ np.linalg.solve(I, rxn))
    v = meta["v_mm_s"]
    Fpk = v * math.sqrt(m_eff / comp)
    out = {"mesh": tag, "compliance_mm_per_N": comp, "stiffness_N_per_mm": 1 / comp, "m_eff_g": m_eff * 1e6, "mass_g": meta["mass_g"],
           "v_mm_s": v, "F_peak_N": Fpk, "strain_energy_per_N2_mJ": W, "load_sum_N": meta["load_sum_N"],
           "load_moment_Nmm": meta["load_moment_Nmm_about_cg"],
           "method": "energy-equivalent static load with inertia relief: the contact is a spring of the compliance c "
                     "(2 U / F^2 of the 1 N case, every mass in d'Alembert balance) under the effective mass of the "
                     "aircraft at the contact; 1/2 m_eff v^2 = 1/2 c F^2. Rigid floor, no rebound loss, no friction"}
    c.jdump(out, os.path.join(c.WORK, f"corner_{tag}_energy.json"))
    c.log("corner", tag, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items() if k != "method"})
    return out


def eq(tag, case):
    ms = c.Mesh(tag)
    excl = []
    if case == "corner_eq":
        excl = np.load(os.path.join(c.WORK, f"corner_{tag}_loads.npz"))["patch"] - 1
    F = Field(ms, exclude=excl)
    st = c.read_frd(os.path.join(c.WORK, f"{case}_{tag}.frd"), ms.n)[0]
    U = np.nan_to_num(st["DISP"][:ms.n])
    S_ = cs.surface_sets(ms)
    out = {"case": case, "mesh": tag, "overall": F.stats(st["STRESS"]), "by_region": F.by_region(st["STRESS"]),
           "tip_gap_closing": tip_gap_change(ms, U, S_),
           "max_disp_mm": float(np.linalg.norm(U, axis=1).max()), "excluded_contact_radius_mm": 3.0 if len(excl) else 0.0,
           "excluded_sliver_elements": F.n_bad_el}
    if case == "corner_eq":
        # peak including the crushed contact zone, for the record
        out["contact_zone_peak"] = Field(ms).stats(st["STRESS"])
    c.jdump(out, os.path.join(c.WORK, f"post_{case}_{tag}.json"))
    c.log(case, tag, {k: (round(v["peak_MPa"], 2), round(v["hot_MPa"], 2), v["peak_region"], v["peak_motor"]) for k, v in out["overall"].items()})
    return out


def sub(level, motor, gtag, case):
    import submodel as sb
    tag = f"sub{motor}_{level}"
    sm = c.Mesh(tag)
    job = f"{tag}_{case}_{gtag}"
    st = c.read_frd(os.path.join(c.WORK, job + ".frd"), sm.n)[0]
    S = np.nan_to_num(st["STRESS"][:sm.n])
    m = measures(S)
    vol = c.node_volume(sm.xyz, sm.tet10, sm.n)
    lig = sb.ligament_nodes(sm, motor - 1)
    res = {"case": case, "level": level, "motor": motor, "global": gtag, "ligaments": []}
    for k, nodes in enumerate(lig):
        nodes = nodes[vol[nodes] > 0]
        r = {"screw": k + 1, "n_nodes": int(len(nodes))}
        for key in ("von_mises", "inplane", "inplane_min", "across", "across_min", "shear"):
            v = m[key][nodes]
            if key.endswith("_min"):
                j = int(np.argmin(v))
                r[key] = {"peak_MPa": float(v[j]), "at_mm": sm.xyz[nodes[j]].round(3).tolist()}
            else:
                j = int(np.argmax(v))
                hv, _ = c.p_volume(v, vol[nodes], 0.01)
                r[key] = {"peak_MPa": float(v[j]), "hot_0p01mm3_MPa": hv, "at_mm": sm.xyz[nodes[j]].round(3).tolist()}
        res["ligaments"].append(r)
    # whole submodel, away from the cut (r < 12)
    rr = np.hypot(sm.xyz[:, 0] - c.MOTORS[motor - 1][0], sm.xyz[:, 1] - c.MOTORS[motor - 1][1])
    sel = np.where((rr < 12.0) & (vol > 0))[0]
    res["hub_and_spokes_r_lt_12"] = {}
    for key in ("von_mises", "inplane", "across", "shear"):
        v = m[key][sel]
        j = int(np.argmax(v))
        hv, jj = c.p_volume(v, vol[sel], V0)
        res["hub_and_spokes_r_lt_12"][key] = {"peak_MPa": float(v[j]), "at_mm": sm.xyz[sel[j]].round(2).tolist(),
                                              "r_mm": float(rr[sel[j]]), "hot_0p1mm3_MPa": hv,
                                              "hot_at_mm": sm.xyz[sel[jj]].round(2).tolist(), "hot_r_mm": float(rr[sel[jj]])}
    selr = np.where((rr > 6.8) & (rr < 8.6) & (sm.xyz[:, 2] < 3.0) & (vol > 0))[0]
    res["spoke_root_at_hub"] = {}
    for key in ("von_mises", "inplane", "across", "shear"):
        v = m[key][selr]
        j = int(np.argmax(v))
        hv, jj = c.p_volume(v, vol[selr], V0)
        res["spoke_root_at_hub"][key] = {"peak_MPa": float(v[j]), "at_mm": sm.xyz[selr[j]].round(2).tolist(),
                                         "hot_0p1mm3_MPa": hv, "hot_at_mm": sm.xyz[selr[jj]].round(2).tolist()}
    rf = nsum_rf(os.path.join(c.WORK, job + ".dat"))
    res["cut_reaction_sum_N"] = rf
    c.jdump(res, os.path.join(c.WORK, f"post_{job}.json"))
    c.log(job, [(l["screw"], round(l["von_mises"]["peak_MPa"], 3), round(l["inplane"]["peak_MPa"], 3), round(l["across"]["peak_MPa"], 3),
                 round(l["inplane_min"]["peak_MPa"], 3)) for l in res["ligaments"]], "cut RF", rf)
    return res


def roots(tag, case="flight"):
    """Spoke roots hub by hub: hot spot (0.1 mm3) and peak of each hub's ring (r 6.8 to 8.6, z under 3, the region the
    hub submodels report as spoke_root_at_hub) and of each guard's duct-wall roots, every step of the case. Lets the
    global levels L1 to L3 be read on the same footing as the submodels S1 to S3."""
    ms = c.Mesh(tag)
    F = Field(ms)
    steps = c.read_frd(os.path.join(c.WORK, f"{case}_{tag}.frd"), ms.n)
    out = {"mesh": tag, "case": case}
    for k, st in enumerate(steps):
        rec = {}
        for reg in ("spoke root at hub", "spoke root at duct wall"):
            rec[reg] = []
            for i in range(4):
                s_ = F.stats(st["STRESS"], (F.lab == reg) & (F.mot == i + 1))
                rec[reg].append({q: {"hot_MPa": s_[q]["hot_MPa"], "peak_MPa": s_[q]["peak_MPa"], "at": s_[q]["peak_at_mm"],
                                     "hot_at": s_[q]["hot_at_mm"]} for q in ("inplane", "across", "shear", "von_mises")})
        out[f"step{k + 1}"] = rec
    c.jdump(out, os.path.join(c.WORK, f"post_roots_{case}_{tag}.json"))
    c.log("roots", case, tag, [round(h["inplane"]["hot_MPa"], 3) for h in out["step1"]["spoke root at hub"]])
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "roots":
        roots(a[1], a[2] if len(a) > 2 else "flight")
        sys.exit(0)
    if a[0] == "flight":
        flight(a[1])
    elif a[0] == "modal":
        modal(a[1], a[2])
    elif a[0] == "flat":
        flat(a[1])
    elif a[0] == "corner":
        corner(a[1])
    elif a[0] == "eq":
        eq(a[1], a[2])
    elif a[0] == "sub":
        sub(a[1], int(a[2]), a[3], a[4])
