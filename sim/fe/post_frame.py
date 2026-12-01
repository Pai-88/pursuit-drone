"""Post-process the frame cases: CalculiX .frd/.dat -> numbers (work/<job>_post.json) and plot data (work/plot_*.mat).

    python3 post_frame.py main            every solved case of the reference mesh
    python3 post_frame.py coarse thrust

Stress values are nodal (extrapolated and averaged by CalculiX). P99.9 is the 99.9th percentile over the mesh nodes, the
measure of the earlier run; P99.9v weights each corner node by its share of element volume, so it is the stress
exceeded in 0.1 % of the material and does not depend on where the mesh is dense. Single-node peaks sit on sharp
re-entrant corners and do not converge with the mesh.
"""
import json
import math
import os
import sys

import numpy as np

import fe_common as c
import frame_cases as fc

PLOT_CASES = ("thrust", "landing", "squeeze", "modal_mass")
N_EXTRA = 64                     # room for reference, rotation and mass nodes after the mesh nodes


def node_volume(fr):
    """Element volume shared equally between the four corner nodes."""
    w = np.zeros(fr.n)
    v = c.tet_volumes(fr.xyz, fr.tet10)
    for k in range(4):
        np.add.at(w, fr.tet10[:, k], v / 4.0)
    return w


def wpercentile(x, w, q):
    o = np.argsort(x)
    cw = np.cumsum(w[o])
    return float(x[o][np.searchsorted(cw, q / 100.0 * cw[-1])])


def stress_stats(fr, S, wv):
    S = S[:fr.n]
    vm, p1 = c.von_mises(S), c.max_principal(S)
    corner = wv > 0
    out = {}
    for name, a in (("von_mises", vm), ("max_principal", p1)):
        i = int(np.argmax(a))
        out[name] = {"P99.9_MPa": float(np.percentile(a, 99.9)), "P99_MPa": float(np.percentile(a, 99.0)),
                     "P99.9v_MPa": wpercentile(a[corner], wv[corner], 99.9),
                     "peak_node_MPa": float(a[i]), "peak_at_mm": fr.xyz[i].round(2).tolist()}
    return out, vm, p1


def region_of(fr, idx):
    """Name of the part of the frame each node belongs to (for saying where the high stress sits)."""
    p = fr.xyz[idx]
    d = np.stack([np.hypot(p[:, 0] - mx, p[:, 1] - my) for mx, my, _ in c.MOTORS], axis=1)
    r = d.min(axis=1)
    arm = d.argmin(axis=1) + 1
    z = p[:, 2]
    core = (np.abs(p[:, 0]) <= c.P["core_x"] / 2 + 0.1) & (np.abs(p[:, 1]) <= c.P["core_y"] / 2 + 0.1)
    if "end_stop_t" in c.P:                              # v3.4 cell end stops, walls at |y| 35.5 to 36.7 out to |x| 14
        y_in = c.P["cell_len_caps"] / 2 + c.P["end_stop_gap"]
        stop = ((np.abs(p[:, 0]) <= c.P["end_stop_x"]) & (np.abs(p[:, 1]) >= y_in - 0.05)
                & (np.abs(p[:, 1]) <= y_in + c.P["end_stop_t"] + 0.05))
    else:
        stop = np.zeros(len(p), dtype=bool)
    name = np.where(stop, "cell end stops", np.where(r < 8.6, "pod and spoke roots",
           np.where(r < 25.8, "spokes and keel",
           np.where(r <= 29.6, np.where(z > c.Z_PROP + 0.95, "guard lip", np.where(z <= c.T + 0.01, "guard flange and web junction", "guard wall")),
           np.where(core, np.where(z > c.T + 0.05, "saddles, latch arms, standoffs, cheeks", "core plate"), "arm web and rib")))))
    return name, arm


def hot_regions(fr, field, level):
    """Share of the nodes above `level` in each region, and the arm that holds most of them."""
    idx = np.where(field[:fr.n] >= level)[0]
    if len(idx) == 0:
        return {}
    name, arm = region_of(fr, idx)
    out = {}
    for nm in sorted(set(name.tolist()), key=lambda q: -(name == q).sum()):
        m = name == nm
        arms = np.bincount(arm[m], minlength=5)[1:]
        out[nm] = {"share_pct": round(100.0 * m.sum() / len(idx), 1), "nodes_per_arm_1_to_4": arms.tolist(),
                   "max_MPa": round(float(field[idx[m]].max()), 2)}
    return out


def region_max(fr, field):
    """Highest nodal value in each named part of the frame (all nodes, not only those above P99.9)."""
    name, _ = region_of(fr, np.arange(fr.n))
    f = field[:fr.n]
    return {nm: round(float(f[name == nm].max()), 2) for nm in sorted(set(name.tolist()))}


def dat_values(job):
    """Reference/rotation node displacements {node: vector} and the total reaction on the restraint set."""
    ref, rf = {}, None
    for title, rows in c.read_dat_blocks(f"{c.WORK}/{job}.dat"):
        if title.startswith("displacements"):
            ref = {int(r[0]): r[1:4] for r in rows}
        elif title.startswith("total force"):
            rf = rows[0]
    return ref, rf


def gap_change(fr, U, i, u_ref, phi, band=(-1.5, 1.0)):
    """Change of the radial gap between the blade tips of motor i and the throat wall, per unit of the applied load.

    The blade tips ride on the motor, which is rigid on its seat: a tip point at azimuth th and height z moves by
    u_ref + phi x (x_tip - x_ref). The wall node at the same azimuth and height moves by its FE displacement. Their
    difference along the radius is the gap change (negative = closing); a rigid tilt of the whole rotor module gives zero.
    Wall nodes: the cylindrical throat (r = 26.2) within the blade band z_prop + band (the 3 mm prop disk of checks.json,
    cut where the bellmouth starts)."""
    mx, my, a = c.MOTORS[i]
    x, y, z = fr.xyz[:, 0], fr.xyz[:, 1], fr.xyz[:, 2]
    r = np.hypot(x - mx, y - my)
    sel = np.where((abs(r - c.R_THROAT) < 0.03) & (z >= c.Z_PROP + band[0]) & (z <= c.Z_PROP + band[1]))[0]
    th = np.arctan2(y[sel] - my, x[sel] - mx)
    er = np.c_[np.cos(th), np.sin(th), np.zeros(len(sel))]
    tip = np.c_[mx + c.R_PROP * er[:, 0], my + c.R_PROP * er[:, 1], z[sel]]
    u_rb = u_ref + np.cross(phi, tip - np.array([mx, my, c.T]))
    dg = ((U[sel] - u_rb) * er).sum(1)
    dg_translation_only = ((U[sel] - u_ref) * er).sum(1)            # the earlier run's measure: no rotation term
    k = int(np.argmin(dg))
    az = (math.degrees(th[k] - a) + 180) % 360 - 180
    return {"closing_mm": float(-dg.min()), "opening_mm": float(dg.max()), "closing_at_azimuth_deg": round(az, 1),
            "closing_at_z_mm": float(z[sel][k]), "n_wall_nodes": int(len(sel)),
            "closing_mm_hub_translation_only": float(-dg_translation_only.min())}


def surface(fr):
    used = np.unique(fr.f6)
    lut = np.full(fr.n, -1)
    lut[used] = np.arange(len(used))
    return used, lut[c.subdivide(fr.f6)] + 1, lut[c.feature_edges(fr.xyz, fr.f6)] + 1


def camera_for(fr, U, scale, field, n_hot=150, cameras=None):
    """Isometric camera for one plotted field: the one that shows the most of its n_hot highest surface values on the
    deformed part, peak first."""
    surf = np.unique(fr.f6)
    P = fr.xyz + scale * U[:fr.n]
    hot = surf[np.argsort(-field[surf])[:n_hot]]
    cam, info = c.pick_camera(P, c.subdivide(fr.f6), hot, cameras)
    info["peak_at_mm"] = fr.xyz[hot[0]].round(2).tolist()
    return cam, info


def static_post(fr, case, wv, plot):
    job = f"{fr.tag}_{case}"
    meta = json.load(open(f"{c.WORK}/{job}_meta.json"))
    st = c.read_frd(f"{c.WORK}/{job}.frd", fr.n + N_EXTRA)[0]
    U, S = st["DISP"], st["STRESS"]
    ref, rf = dat_values(job)
    for nid, v in ref.items():                          # reference and rotation nodes: take the .dat values
        U[nid - 1] = v
    ld = np.load(f"{c.WORK}/{job}_load.npz")
    applied = np.array(meta["applied_N"])
    stress, vm, p1 = stress_stats(fr, S, wv)
    stress["von_mises"]["where_above_P99.9"] = hot_regions(fr, vm, stress["von_mises"]["P99.9_MPa"])
    for sk, field in (("von_mises", vm), ("max_principal", p1)):
        stress[sk]["max_by_region_MPa"] = region_max(fr, field)
        stress[sk]["peak_region"] = str(region_of(fr, np.array([int(np.argmax(field[:fr.n]))]))[0][0])
    um = np.linalg.norm(U[:fr.n], axis=1)
    k = int(np.argmax(um))
    res = {"case": case, "mesh": fr.tag, "restraint": meta["restraint"], "applied_N": applied.tolist(),
           "reaction_N": rf.tolist(), "equilibrium_residual_N": float(np.linalg.norm(rf + applied)),
           "max_displacement_mm": float(um[k]), "max_displacement_at_mm": fr.xyz[k].round(2).tolist(), "stress": stress,
           "solver": meta.get("solver"), "solve_s": meta.get("solve_s")}
    hubs = [{"u_mm": ref[r].tolist(), "rot_rad": ref[q].tolist()} for r, q in zip(meta["ref_nodes"], meta["rot_nodes"])]
    res["hubs"] = hubs
    u1, phi1 = np.array(hubs[0]["u_mm"]), np.array(hubs[0]["rot_rad"])
    res["hub1_uz_mm"] = float(u1[2])
    res["hub_uz_mm_all"] = [h["u_mm"][2] for h in hubs]
    res["hub1_tilt_deg"] = float(math.degrees(math.hypot(phi1[0], phi1[1])))
    F = float(np.linalg.norm(applied))
    # displacement of the load in its own direction, weighted by the nodal forces (work-conjugate)
    d_load = float((U[ld["nodes"] - 1] * ld["forces"]).sum() / F)
    res["load_point_displacement_mm"] = d_load
    if case.startswith(("squeeze", "legacy_impact")):
        g = gap_change(fr, U, 0, u1, phi1)
        res["gap"] = {k_: (v / F if isinstance(v, float) and k_.startswith(("closing_mm", "opening")) else v) for k_, v in g.items()}
        res["gap"]["units"] = "mm per N for closing/opening"
        res["stiffness_N_per_mm"] = F / d_load
        f_nom, f_worst = c.TIP_GAP_NOMINAL / (g["closing_mm"] / F), c.TIP_GAP_WORST / (g["closing_mm"] / F)
        res["strike_force_N"] = {"nominal_gap_%g" % c.TIP_GAP_NOMINAL: f_nom, "worst_gap_%g" % c.TIP_GAP_WORST: f_worst}
        res["stress_at_strike_MPa"] = {"nominal": stress["max_principal"]["P99.9_MPa"] * f_nom / F,
                                       "worst": stress["max_principal"]["P99.9_MPa"] * f_worst / F}
        for kk in ("azimuth_deg", "load_centroid", "load_area_mm2"):
            if kk in meta:
                res[kk] = meta[kk]
    if case.startswith("thrust"):
        res["gap_per_case_load"] = [gap_change(fr, U, i, np.array(h["u_mm"]), np.array(h["rot_rad"])) for i, h in enumerate(hubs)]
    if case == "landing":
        res.update(load_centroid=meta["load_centroid"], load_area_mm2=meta["load_area_mm2"],
                   foot_uz_mm=d_load, stiffness_N_per_mm=F / d_load)
    if case == "landing4":                              # four equal foot loads: d_load is the mean foot displacement
        each = []
        for ids in meta["foot_nodes"]:
            m = np.isin(ld["nodes"], ids)
            each.append(float((U[ld["nodes"][m] - 1] * ld["forces"][m]).sum() / np.linalg.norm(ld["forces"][m].sum(0))))
        res.update(load_area_mm2=meta["load_area_mm2"], load_per_foot_N=meta["load_per_foot_N"], foot_uz_mm=d_load,
                   foot_uz_mm_each=each, stiffness_N_per_mm_per_foot=meta["load_per_foot_N"] / d_load)
    if case in ("landing", "landing4"):
        # The P99.9 over the whole mesh is the stress at its 0.1 % hottest nodes. With one foot loaded they all sit round
        # that foot; with four feet loaded they are shared by four hot spots, so the same percentile reaches deeper into
        # each. Counting the same number of nodes inside each quarter of the frame (nearest motor) keeps the measure of
        # case 2 for every foot; the highest quarter is the one the landing limit uses.
        kq = int(round(0.001 * fr.n))
        _, arm = region_of(fr, np.arange(fr.n))
        res["quarter_hot_count"] = {
            "nodes_counted": kq,
            "von_mises_MPa": [float(np.sort(vm[:fr.n][arm == q])[::-1][kq - 1]) for q in (1, 2, 3, 4)],
            "max_principal_MPa": [float(np.sort(p1[:fr.n][arm == q])[::-1][kq - 1]) for q in (1, 2, 3, 4)]}
    if case.startswith("legacy"):                       # the earlier run's own measures
        s = fc.legacy_sets(fr)
        hub = U[s["mot1"]].mean(0)
        mx, my, a = c.MOTORS[0]
        er0 = np.array([math.cos(a), math.sin(a)])
        leg = {"hub_mean_u_mm": hub.tolist()}
        if case == "legacy_thrust":
            leg["thrust_hub_uz_mm_per_1.05N"] = float(hub[2])
        if case == "legacy_foot":
            leg["foot_uz_mm_per_10N"] = float(U[s["foot"], 2].mean())
        if case == "legacy_impact":
            leg["guard_impact_k_N_per_mm"] = float(-10 / (U[s["impact"], :2] @ er0).mean())
            x, y = fr.xyz[s["throat"], 0], fr.xyz[s["throat"], 1]
            th = np.arctan2(y - my, x - mx)
            ur = ((U[s["throat"], :2] - hub[:2]) * np.c_[np.cos(th), np.sin(th)]).sum(1)
            leg["throat_gap_closing_mm_per_1N_at_prop_plane"] = float(-ur.min() / 10)
            leg["throat_nodes"] = int(len(s["throat"]))
        res["legacy_measures"] = leg
    if plot:
        used, tri, edg = surface(fr)
        cap = stress["von_mises"]["P99.9_MPa"]
        scale = c.nice_scale(um[used].max(), 7.0)
        cam_s, info_s = camera_for(fr, U, scale, vm)
        cam_u, info_u = camera_for(fr, U, scale, um)
        if cam_u != cam_s:                              # one camera for both panels if it also shows the displacement peak
            _, info_same = camera_for(fr, U, scale, um, cameras=[cam_s])
            if info_same["peak_shown"]:
                cam_u, info_u = cam_s, info_same
        c.savemat4(f"{c.WORK}/plot_{case}.mat", V=fr.xyz[used], F=tri, E=edg, U=U[used], vm=vm[used], umag=um[used],
                   vmcap=cap, scale=scale, cam=np.array([cam_s, cam_u]))
        res["plot"] = {"stress_panel": info_s, "displacement_panel": info_u, "deformation_scale": scale,
                       "von_mises_colour_cap_MPa": cap}
    return res


def seat_pattern(fr, U):
    """Mean vertical motion of the four motor seats and of the saddle seats, for naming a mode."""
    hz = [float(U[fr.nodes_of(fr.seat_faces(i)), 2].mean()) for i in range(4)]
    return hz, float(U[fr.nodes_of(fr.saddle_faces()), 2].mean())


def modal_post(fr, case, plot):
    job = f"{fr.tag}_{case}"
    meta = json.load(open(f"{c.WORK}/{job}_meta.json"))
    fq = c.read_dat_eigen(f"{c.WORK}/{job}.dat")
    steps = c.read_frd(f"{c.WORK}/{job}.frd", fr.n, want=("DISP",))
    el = np.where(fq > 1.0)[0]
    res = {"case": case, "mesh": fr.tag, "restraint": meta["restraint"], "lumped_masses_g": meta.get("lumped_masses_g", meta.get("set_sizes")),
           "frequencies_Hz_all": fq.tolist(), "rigid_body_modes": int((fq <= 1.0).sum()),
           "rigid_body_max_Hz": float(fq[fq <= 1.0].max()) if (fq <= 1.0).any() else None,
           "elastic_modes_Hz_first5": fq[el][:5].tolist(), "elastic_modes_Hz_first8": fq[el][:8].tolist(),
           "solver": meta.get("solver"), "solve_s": meta.get("solve_s"), "modes": []}
    used, tri, edg = surface(fr) if plot else (None, None, None)
    mat = {}
    for j, k in enumerate(el[:5]):
        U = steps[k]["DISP"][:fr.n]
        U = U / np.abs(np.linalg.norm(U, axis=1)).max()
        hz, sad = seat_pattern(fr, U)
        i = int(np.argmax(np.linalg.norm(U, axis=1)))
        res["modes"].append({"mode": j + 1, "Hz": float(fq[k]), "seat_uz_normalised": [round(v, 3) for v in hz],
                             "saddle_uz_normalised": round(sad, 3), "max_at_mm": fr.xyz[i].round(1).tolist()})
        if plot and j < 3:
            mat[f"U{j + 1}"] = U[used]
            mat[f"f{j + 1}"] = fq[k]
    if plot:
        c.savemat4(f"{c.WORK}/plot_{case}.mat", V=fr.xyz[used], F=tri, E=edg, scale=7.0, cam=np.array([c.ISO_CAMERAS[0]]), **mat)
        res["plot"] = {"view_az_el": list(c.ISO_CAMERAS[0]), "deformation_scale": 7.0}
    return res


def main(argv):
    tag = argv[0] if argv else "main"
    fr = fc.Frame(tag)
    wv = node_volume(fr)
    cases = argv[1:] or [k for k in fc.ALL if os.path.exists(f"{c.WORK}/{tag}_{k}.frd")]
    for case in cases:
        plot = tag == "main" and case in PLOT_CASES
        res = modal_post(fr, case, plot) if "modal" in case else static_post(fr, case, wv, plot)
        c.jdump(res, f"{c.WORK}/{tag}_{case}_post.json")
        brief = {k: v for k, v in res.items() if k in ("hub1_uz_mm", "load_point_displacement_mm", "stiffness_N_per_mm",
                                                       "stiffness_N_per_mm_per_foot", "foot_uz_mm_each", "gap",
                                                       "strike_force_N", "elastic_modes_Hz_first5", "equilibrium_residual_N",
                                                       "legacy_measures", "max_displacement_mm")}
        c.log(tag, case, json.dumps(brief, default=float))
        if "stress" in res:
            c.log("   ", {k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "where_above_P99.9"}
                          for k, v in res["stress"].items()})


if __name__ == "__main__":
    main(sys.argv[1:])
