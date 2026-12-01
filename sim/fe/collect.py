"""Gather every headline number into sim/fe/results.json.

    python3 collect.py

Reads work/<mesh>_<case>_post.json (post_frame.py), work/tab*_post.json (tab_case.py), the mesh summaries and the
earlier summaries in cad/frame_b/out (read only). If FE_LEGACY_DIR points at the scratch folder of the earlier frame run
(mesh arrays and .frd files of 2026-11-18), its result files are re-read with this study's parser as a check of the
measures; without it that block is taken from results.json if it is already there.

Also written: the derived limits (strike force, wall-contact speed, flat-landing speed; method in the block itself) and,
from results_v33d.json (this file as it stood for frame v3.3d, kept unchanged), the v3.3d values beside the new ones.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

import fe_common as c
import frame_cases as fc

OLD_FRAME = os.path.join(c.CAD, "out", "fe_v33_summary.json")
OLD_TAB = os.path.join(c.CAD, "out", "fe_canopy_tab.json")
OUT = os.path.join(c.HERE, "results.json")
PREV = os.path.join(c.HERE, "results_v33d.json")     # results.json of frame v3.3d (2026-11-21 morning), not rewritten

# ---- inputs of the derived limits (estimates, not FE results)
M_ALL_UP_G = 110.17          # all-up mass at frame v3.4: sum of the mass list in docs/deploy/DEPLOY_CORE.md section 3
M_ALL_UP_G_V33D = 109.4      # the same list at frame v3.3d, before the 0.81 g of cell end stops
SIGMA_LIMIT_MPA = 25.0       # elastic limit for the landing: low end of the 25 to 40 MPa across-layer strength of printed PLA
G = 9.81


def load(name):
    fn = f"{c.WORK}/{name}"
    return json.load(open(fn)) if os.path.exists(fn) else None


def r(x, n=3):
    return None if x is None else round(float(x), n)


def sha(fn):
    return hashlib.sha256(open(fn, "rb").read()).hexdigest()[:16]


def stress_brief(p):
    s = p["stress"]
    return {"P99.9_von_mises_MPa": r(s["von_mises"]["P99.9_MPa"], 2), "P99.9_max_principal_MPa": r(s["max_principal"]["P99.9_MPa"], 2),
            "P99.9v_von_mises_MPa": r(s["von_mises"]["P99.9v_MPa"], 2), "P99.9v_max_principal_MPa": r(s["max_principal"]["P99.9v_MPa"], 2),
            "peak_node_von_mises_MPa": r(s["von_mises"]["peak_node_MPa"], 1), "peak_node_max_principal_MPa": r(s["max_principal"]["peak_node_MPa"], 1),
            "peak_node_at_mm": s["von_mises"]["peak_at_mm"], "peak_node_region": s["von_mises"].get("peak_region"),
            "peak_node_max_principal_at_mm": s["max_principal"]["peak_at_mm"],
            "peak_node_max_principal_region": s["max_principal"].get("peak_region"),
            "where_above_P99.9": s["von_mises"].get("where_above_P99.9"),
            "max_von_mises_by_region_MPa": s["von_mises"].get("max_by_region_MPa"),
            "max_principal_by_region_MPa": s["max_principal"].get("max_by_region_MPa")}


def static_brief(p):
    if p is None:
        return None
    out = {"restraint": p["restraint"], "applied_N": [r(v, 4) for v in p["applied_N"]], "reaction_N": [r(v, 6) for v in p["reaction_N"]],
           "equilibrium_residual_N": float("%.2e" % p["equilibrium_residual_N"]), "max_displacement_mm": r(p["max_displacement_mm"], 4),
           "max_displacement_at_mm": p["max_displacement_at_mm"], "hub1_uz_mm": r(p["hub1_uz_mm"], 4),
           "hub_uz_mm_all": [r(v, 4) for v in p["hub_uz_mm_all"]], "hub1_tilt_deg": r(p["hub1_tilt_deg"], 4),
           "load_point_displacement_mm": r(p["load_point_displacement_mm"], 4)}
    out.update(stress_brief(p))
    for k in ("stiffness_N_per_mm", "stiffness_N_per_mm_per_foot", "foot_uz_mm", "load_per_foot_N"):
        if k in p:
            out[k] = r(p[k], 4)
    if "foot_uz_mm_each" in p:
        out["foot_uz_mm_each"] = [r(v, 4) for v in p["foot_uz_mm_each"]]
    if "quarter_hot_count" in p:
        q = p["quarter_hot_count"]
        out["quarter_hot_count"] = {"nodes_counted": q["nodes_counted"], "von_mises_MPa": [r(v, 2) for v in q["von_mises_MPa"]],
                                    "max_principal_MPa": [r(v, 2) for v in q["max_principal_MPa"]],
                                    "meaning": "stress at the n-th hottest node inside each quarter of the frame (nearest motor), "
                                               "n = 0.1 % of all mesh nodes: the P99.9 node count of case 2 applied round each foot"}
    if "gap" in p:
        g = p["gap"]
        out["gap_closing_mm_per_N"] = r(g["closing_mm"], 5)
        out["gap_closing_at_azimuth_deg"] = g["closing_at_azimuth_deg"]
        out["gap_closing_mm_per_N_earlier_measure"] = r(g["closing_mm_hub_translation_only"], 5)
        out["strike_force_N_nominal_gap"] = r(list(p["strike_force_N"].values())[0], 2)
        out["strike_force_N_worst_gap"] = r(list(p["strike_force_N"].values())[1], 2)
        out["P99.9_max_principal_MPa_at_strike"] = {k: r(v, 2) for k, v in p["stress_at_strike_MPa"].items()}
    if "gap_per_case_load" in p:
        out["tip_gap_closing_mm_at_this_load_per_motor"] = [r(g["closing_mm"], 4) for g in p["gap_per_case_load"]]
    for k in ("azimuth_deg", "load_centroid", "load_area_mm2", "legacy_measures", "plot"):
        if k in p:
            out[k] = p[k]
    return out


def modal_brief(p):
    if p is None:
        return None
    return {"restraint": p["restraint"], "lumped_masses_g": p["lumped_masses_g"],
            "elastic_modes_Hz_first5": [r(f, 2) for f in p["elastic_modes_Hz_first5"]],
            "elastic_modes_Hz_first8": [r(f, 2) for f in p["elastic_modes_Hz_first8"]],
            "rigid_body_modes": p["rigid_body_modes"], "rigid_body_max_Hz": r(p["rigid_body_max_Hz"], 4),
            "modes": p["modes"], "plot": p.get("plot")}


def pct(new, old):
    return None if new is None or old in (None, 0) else round(100.0 * (new - old) / old, 1)


class Old:
    """The earlier run's mesh, enough of a Frame for legacy_sets()."""

    def __init__(self, d):
        self.xyz = np.load(os.path.join(d, "nodes.npy"))
        self.n = len(self.xyz)


def reread_old(d):
    """Re-read the earlier run's .frd/.dat files and recompute its summary with this study's parser."""
    o = Old(d)
    s = fc.legacy_sets(o)
    mx, my, a = c.MOTORS[0]
    er0 = np.array([math.cos(a), math.sin(a)])
    out = {"n_nodes": int(o.n)}
    fq = c.read_dat_eigen(os.path.join(d, "modal.dat"))
    out["elastic_modes_Hz_first5"] = [r(f, 1) for f in fq[fq > 1.0][:5]]
    st = c.read_frd(os.path.join(d, "st_thrust.frd"), o.n)[0]
    p1 = c.max_principal(st["STRESS"])
    out["thrust_hub_uz_mm_per_1.05N"] = r(st["DISP"][s["mot1"], 2].mean(), 3)
    out["thrust_P99.9_MPa"] = r(np.percentile(p1, 99.9), 1)
    out["thrust_peak_node_MPa"] = r(p1.max(), 1)
    out["thrust_P99.9_von_mises_MPa"] = r(np.percentile(c.von_mises(st["STRESS"]), 99.9), 2)
    st = c.read_frd(os.path.join(d, "st_foot.frd"), o.n)[0]
    p1 = c.max_principal(st["STRESS"])
    out["foot_uz_mm_per_10N"] = r(st["DISP"][s["foot"], 2].mean(), 3)
    out["foot_P99.9_MPa_per_10N"] = r(np.percentile(p1, 99.9), 1)
    out["foot_peak_node_MPa"] = r(p1.max(), 1)
    st = c.read_frd(os.path.join(d, "st_impact.frd"), o.n)[0]
    U = st["DISP"]
    p1 = c.max_principal(st["STRESS"])
    out["guard_impact_k_N_per_mm"] = r(-10 / (U[s["impact"], :2] @ er0).mean(), 2)
    out["impact_P99.9_MPa_per_10N"] = r(np.percentile(p1, 99.9), 1)
    out["impact_peak_node_MPa_per_10N"] = r(p1.max(), 1)
    hub = U[s["mot1"]].mean(0)
    x, y = o.xyz[s["throat"], 0], o.xyz[s["throat"], 1]
    th = np.arctan2(y - my, x - mx)
    ur = ((U[s["throat"], :2] - hub[:2]) * np.c_[np.cos(th), np.sin(th)]).sum(1)
    out["throat_gap_closing_mm_per_1N_at_prop_plane"] = r(-ur.min() / 10, 4)
    out["throat_nodes"] = int(len(s["throat"]))
    te = np.load(os.path.join(d, "tets.npy"))
    out["mesh_mass_g"] = r(c.tet_volumes(o.xyz, te).sum() * c.RHO * 1e6, 2)
    return out


TOUCHDOWN_RANGE_LOSS_M_S = (1.42, 1.47)    # range-loss landing from 1.0 m, seed exact (sim/deploy_sil, notes/sil.md D-18)

DERIVED_METHOD = {
    "strike_force": "Squeeze force that brings a blade tip to the throat wall: tip gap / gap closing per N (case 3, rigid "
                    "prop disc, static), at each azimuth of the sweep; range = weakest to strongest azimuth.",
    "wall_contact_speed": "Energy balance with the aircraft as a rigid mass on the guard as a linear spring: 1/2 m v^2 = "
                          "F^2 / (2 k), so the peak guard force is F = v sqrt(k m). The blade reaches the wall when F equals "
                          "the strike force, v = F_strike / sqrt(k m), with k the squeeze stiffness at the load patch and m "
                          "the all-up mass; the lowest speed over the azimuth sweep is quoted, for the worst-case and the "
                          "nominal tip gap. Rigid wall, no rebound loss, no rotor or air damping.",
    "flat_landing_speed": "Rigid floor, the four feet as four equal linear springs that take the whole kinetic energy: "
                          "1/2 m v^2 = 4 F^2 / (2 k), so each foot sees F = v sqrt(k m / 4), k the stiffness of one foot. "
                          "The limit is the speed at which the stress, scaled linearly with the foot force, reaches the "
                          "elastic limit taken as 25 MPa (est, the low end of 25 to 40 MPa across layers). 'one_foot' is "
                          "the v3.3d method: case 2 (10 N on foot 1 alone), its stiffness and its P99.9 von Mises. "
                          "'four_feet' uses case 2b (10 N on every foot at once): the per-foot stiffness and, as the stress, "
                          "the von Mises value at the n-th hottest node of the hottest quarter of the frame, n = 0.1 % of "
                          "the mesh nodes (the P99.9 node count of case 2, counted round each foot). "
                          "'four_feet_whole_frame_P99.9' takes the plain P99.9 of case 2b instead, which shares the 0.1 % "
                          "between four hot spots and so reaches nearer the single-node peaks. Drop height = v^2 / (2 g). "
                          "Static equivalent: no strain-rate effect, no yield, no floor or foot compliance, and all the "
                          "inertia reacts at the saddles (the motors' own inertia, outboard of the feet, is not applied)."}


def derived_limits(cases, m_g, gap_nom, gap_worst):
    """The limits the documents quote, from the case results (method in DERIVED_METHOD)."""
    m = m_g / 1000.0
    rows = []
    for v in cases["3_squeeze"]["azimuth_sweep"].values():      # strike forces as post_frame.py computed them at these gaps
        root = math.sqrt(v["stiffness_N_per_mm"] * 1000.0 * m)
        rows.append({"azimuth_deg": v["azimuth_deg"], "stiffness_N_per_mm": v["stiffness_N_per_mm"],
                     "gap_closing_mm_per_N": v["gap_closing_mm_per_N"],
                     "strike_force_N_nominal_gap": v["strike_force_N_nominal_gap"],
                     "strike_force_N_worst_gap": v["strike_force_N_worst_gap"],
                     "contact_speed_m_s_nominal_gap": r(v["strike_force_N_nominal_gap"] / root, 3),
                     "contact_speed_m_s_worst_gap": r(v["strike_force_N_worst_gap"] / root, 3)})
    rows.sort(key=lambda q: q["azimuth_deg"])
    lo = lambda key: min(rows, key=lambda q: q[key])
    hi = lambda key: max(rows, key=lambda q: q[key])
    out = {"all_up_mass_g": m_g, "tip_gap_nominal_mm": gap_nom, "tip_gap_worst_case_mm": gap_worst,
           "elastic_limit_MPa": SIGMA_LIMIT_MPA, "per_azimuth": rows}
    out["strike_force_N"] = {
        "nominal_gap": {"weakest": lo("strike_force_N_nominal_gap")["strike_force_N_nominal_gap"],
                        "weakest_azimuth_deg": lo("strike_force_N_nominal_gap")["azimuth_deg"],
                        "strongest": hi("strike_force_N_nominal_gap")["strike_force_N_nominal_gap"],
                        "strongest_azimuth_deg": hi("strike_force_N_nominal_gap")["azimuth_deg"]},
        "worst_gap": {"weakest": lo("strike_force_N_worst_gap")["strike_force_N_worst_gap"],
                      "weakest_azimuth_deg": lo("strike_force_N_worst_gap")["azimuth_deg"],
                      "strongest": hi("strike_force_N_worst_gap")["strike_force_N_worst_gap"],
                      "strongest_azimuth_deg": hi("strike_force_N_worst_gap")["azimuth_deg"]}}
    out["wall_contact_speed_m_s"] = {
        "worst_gap": lo("contact_speed_m_s_worst_gap")["contact_speed_m_s_worst_gap"],
        "worst_gap_azimuth_deg": lo("contact_speed_m_s_worst_gap")["azimuth_deg"],
        "nominal_gap": lo("contact_speed_m_s_nominal_gap")["contact_speed_m_s_nominal_gap"],
        "nominal_gap_azimuth_deg": lo("contact_speed_m_s_nominal_gap")["azimuth_deg"]}
    land = {}
    one, four = cases["2_landing"]["main"], cases["2_landing"].get("four_feet_at_once")
    variants = [("one_foot", one, "stiffness_N_per_mm", "P99.9_von_mises_MPa", one["P99.9_von_mises_MPa"])]
    if four:
        variants += [("four_feet", four, "stiffness_N_per_mm_per_foot", "von Mises at the 0.1 % node count, hottest quarter",
                      max(four["quarter_hot_count"]["von_mises_MPa"])),
                     ("four_feet_whole_frame_P99.9", four, "stiffness_N_per_mm_per_foot", "P99.9_von_mises_MPa",
                      four["P99.9_von_mises_MPa"])]
    for name, p, kkey, measure, s10 in variants:
        k = p[kkey] * 1000.0                                    # N/m, one foot
        s = s10 / 10.0                                          # MPa per N on each loaded foot (cases at 10 N per foot)
        root = math.sqrt(k * m / 4.0)                           # N per (m/s), one foot
        v = SIGMA_LIMIT_MPA / s / root
        land[name] = {"stress_measure": measure, "stiffness_N_per_mm_per_foot": p[kkey], "stress_MPa_per_N_per_foot": r(s, 4),
                      "foot_force_N_per_m_s": r(root, 2), "foot_force_at_limit_N": r(SIGMA_LIMIT_MPA / s, 1),
                      "speed_m_s": r(v, 3), "drop_height_mm": r(1000.0 * v * v / (2 * G), 1),
                      "stress_MPa_at_range_loss_touchdown": {f"{t:.2f}_m_s": r(s * t * root, 1) for t in TOUCHDOWN_RANGE_LOSS_M_S}}
    out["flat_landing"] = land
    return out


def dig(d, path):
    for k in path.split("/"):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


PREV_KEYS = [
    ("main mesh nodes", "meshes/main/nodes"), ("coarse mesh nodes", "meshes/coarse/nodes"),
    ("frame mass in the main mesh, g", "meshes/main/mass_g"), ("frame mass in CAD, g", "geometry/frame_mass_g_cad"),
    ("tip gap nominal, mm", "geometry/tip_gap_nominal_mm"), ("tip gap worst case, mm", "geometry/tip_gap_worst_case_mm"),
    ("thrust: hub 1 uz, mm", "cases/1_thrust/main/hub1_uz_mm"),
    ("thrust: max displacement, mm", "cases/1_thrust/main/max_displacement_mm"),
    ("thrust: P99.9 von Mises, MPa", "cases/1_thrust/main/P99.9_von_mises_MPa"),
    ("thrust: P99.9 max principal, MPa", "cases/1_thrust/main/P99.9_max_principal_MPa"),
    ("thrust: peak node von Mises, MPa", "cases/1_thrust/main/peak_node_von_mises_MPa"),
    ("thrust: tip gap closing per motor, mm", "cases/1_thrust/main/tip_gap_closing_mm_at_this_load_per_motor"),
    ("thrust, one motor: hub 1 uz, mm", "cases/1_thrust/one_motor_only/hub1_uz_mm"),
    ("thrust, one motor: P99.9 von Mises, MPa", "cases/1_thrust/one_motor_only/P99.9_von_mises_MPa"),
    ("thrust, one motor: peak node von Mises, MPa", "cases/1_thrust/one_motor_only/peak_node_von_mises_MPa"),
    ("thrust, standoff tops held: hub 1 uz, mm", "cases/1_thrust/held_at_standoff_tops_instead/hub1_uz_mm"),
    ("thrust, standoff tops held: P99.9 von Mises, MPa", "cases/1_thrust/held_at_standoff_tops_instead/P99.9_von_mises_MPa"),
    ("landing: foot uz per 10 N, mm", "cases/2_landing/main/load_point_displacement_mm"),
    ("landing: stiffness, N/mm", "cases/2_landing/main/stiffness_N_per_mm"),
    ("landing: P99.9 von Mises per 10 N, MPa", "cases/2_landing/main/P99.9_von_mises_MPa"),
    ("landing: P99.9 max principal per 10 N, MPa", "cases/2_landing/main/P99.9_max_principal_MPa"),
    ("landing: peak node von Mises per 10 N, MPa", "cases/2_landing/main/peak_node_von_mises_MPa"),
    ("squeeze az 0: stiffness, N/mm", "cases/3_squeeze/main/stiffness_N_per_mm"),
    ("squeeze az 0: gap closing, mm/N", "cases/3_squeeze/main/gap_closing_mm_per_N"),
    ("squeeze az 0: P99.9 von Mises per 10 N, MPa", "cases/3_squeeze/main/P99.9_von_mises_MPa"),
    ("squeeze az 0: P99.9 max principal per 10 N, MPa", "cases/3_squeeze/main/P99.9_max_principal_MPa"),
    ("squeeze az 0: peak node von Mises per 10 N, MPa", "cases/3_squeeze/main/peak_node_von_mises_MPa"),
    ("squeeze az 0: pod and spoke roots, highest von Mises per 10 N, MPa",
     "cases/3_squeeze/main/max_von_mises_by_region_MPa/pod and spoke roots",
     "cases/3_squeeze/main/where_above_P99.9/pod and spoke roots/max_MPa"),
    ("thrust, one motor: pod and spoke roots, highest von Mises, MPa",
     "cases/1_thrust/one_motor_only/max_von_mises_by_region_MPa/pod and spoke roots",
     "cases/1_thrust/one_motor_only/where_above_P99.9/pod and spoke roots/max_MPa"),
    ("squeeze az 0, standoff tops held: stiffness, N/mm", "cases/3_squeeze/held_at_standoff_tops_instead/stiffness_N_per_mm"),
    ("squeeze: weakest azimuth for the tip gap, deg", "cases/3_squeeze/weakest_azimuth/azimuth_deg"),
    ("squeeze: largest gap closing, mm/N", "cases/3_squeeze/weakest_azimuth/gap_closing_mm_per_N"),
    ("modes, bare frame, Hz", "cases/4_modal/bare_frame/elastic_modes_Hz_first5"),
    ("modes, cell bonded, Hz", "cases/4_modal/with_masses_cell_bonded/elastic_modes_Hz_first5"),
    ("modes, cell free to turn, Hz", "cases/4_modal/with_masses_cell_free_to_turn/elastic_modes_Hz_first5"),
    ("eighth elastic mode, cell bonded, Hz", "cases/4_modal/with_masses_cell_bonded/elastic_modes_Hz_first8"),
    ("tab: snap force per tab, N", "cases/5_tab/snap_force_N_per_tab"),
    ("tab: P99.9 max principal, MPa", "cases/5_tab/P99_9_max_principal_MPa"),
    ("tab: across-layer P99.9, MPa", "cases/5_tab/P99_9_szz_across_layers_MPa"),
    ("tab: peak node, MPa", "cases/5_tab/peak_node_MPa"),
    ("tab mesh nodes", "cases/5_tab/nodes")]


def previous_version(prev, res):
    """v3.3d values (results_v33d.json) beside the current ones, with the change in percent."""
    vals = {}
    for label, path, *older in PREV_KEYS:
        a, b = dig(prev, path), dig(res, path)
        if a is None and older:                       # a measure added after v3.3d: its v3.3d equivalent
            a = dig(prev, older[0])
        if path.endswith("first8"):
            a, b = (a[-1] if a else None), (b[-1] if b else None)
        if a is None and b is None:
            continue
        if isinstance(a, float):
            a = float("%.5g" % a)
        if isinstance(b, float):
            b = float("%.5g" % b)
        if isinstance(a, list) or isinstance(b, list):
            vals[label] = {"v3.3d": a, "now": b, "change_pct": [pct(y, x) for x, y in zip(a or [], b or [])]}
        else:
            vals[label] = {"v3.3d": a, "now": b, "change_pct": None if "azimuth" in label else pct(b, a)}
    for k, v in res["cases"]["3_squeeze"]["azimuth_sweep"].items():
        pv = dig(prev, f"cases/3_squeeze/azimuth_sweep/{k}")
        if pv:
            vals[f"squeeze az {v['azimuth_deg']:g}: stiffness, N/mm"] = {"v3.3d": pv["stiffness_N_per_mm"], "now": v["stiffness_N_per_mm"],
                                                                         "change_pct": pct(v["stiffness_N_per_mm"], pv["stiffness_N_per_mm"])}
            vals[f"squeeze az {v['azimuth_deg']:g}: gap closing, mm/N"] = {"v3.3d": pv["gap_closing_mm_per_N"], "now": v["gap_closing_mm_per_N"],
                                                                           "change_pct": pct(v["gap_closing_mm_per_N"], pv["gap_closing_mm_per_N"])}
    return {"file": os.path.relpath(PREV, c.REPO), "frame_version_before": dig(prev, "geometry/frame_version_checks_json"),
            "frame_version_now": res["geometry"]["frame_version_checks_json"], "values": vals}


def main():
    old = json.load(open(OLD_FRAME))
    old_tab = json.load(open(OLD_TAB))
    prev = json.load(open(OUT)) if os.path.exists(OUT) else {}
    M = {k: load(f"main_{k}_post.json") for k in fc.ALL}
    C = {k: load(f"coarse_{k}_post.json") for k in fc.ALL}
    meshes = {t: load(f"frame_{t}_mesh.json") for t in ("main", "coarse") if load(f"frame_{t}_mesh.json")}
    tab, tabc = load("tab_post.json"), load("tab_coarse_post.json")

    res = {"study": f"PURSUIT-1 printed frame v{c.CHECKS['version']} and canopy latch tab: linear static and modal "
                    "finite-element analysis",
           "date": time.strftime("%Y-%m-%d"),
           "status": "Prediction only. Nothing is built or measured.",
           "tools": {"gmsh": subprocess.run([c.GMSH, "--version"], capture_output=True, text=True).stderr.strip() or "4.15.0",
                     "calculix": "2.23 (SPOOLES, ARPACK), bundled with FreeCAD", "pictures": "MATLAB R2026a, plot_fe.m"},
           "units": "mm, N, MPa, Hz, g",
           "material": {"E_MPa": c.E_MPA, "poisson": c.NU, "density_g_cm3": c.P["rho"],
                        "note": "Assumed values for PLA, isotropic and linear elastic. A printed part is anisotropic (weaker and "
                                "less stiff across layers and between lines); every result here carries that assumption."},
           "geometry": {"frame_step": os.path.relpath(c.FRAME_STEP, c.REPO), "frame_step_sha256_16": sha(c.FRAME_STEP),
                        "frame_version_checks_json": c.CHECKS["version"], "frame_mass_g_cad": c.CHECKS["mass_g"]["frame"],
                        "canopy_step": os.path.relpath(c.CANOPY_STEP, c.REPO), "canopy_step_sha256_16": sha(c.CANOPY_STEP),
                        "tip_gap_nominal_mm": c.TIP_GAP_NOMINAL, "tip_gap_worst_case_mm": c.TIP_GAP_WORST},
           "meshes": meshes}

    cases = {}
    cases["1_thrust"] = {"load": "1.05 N in +z on each of the four motor seats (4.2 N in total); each seat (pod top face inside r 6.75 mm) "
                                 "is rigid with a reference node on the motor axis",
                         "main": static_brief(M["thrust"]),
                         "one_motor_only": static_brief(M["thrust1"]),
                         "held_at_standoff_tops_instead": static_brief(M["thrust_so"])}
    cases["2_landing"] = {"load": "10 N in +z as a uniform traction on the underside ring that foot 1 bears on (r 1.1 to 2.0 mm round "
                                  "the pin hole at x 21.2, y 21.2)", "main": static_brief(M["landing"]),
                          "four_feet_at_once": static_brief(M.get("landing4")),
                          "four_feet_load": "10 N in +z on each of the four foot rings at once (40 N), a flat landing; saddle seats held"}
    sq = {k: static_brief(M[k]) for k in fc.STATIC_NEW if (k == "squeeze" or "_a" in k) and M.get(k)}
    cases["3_squeeze"] = {"load": "10 N as a uniform traction on a 5 mm x 1.1 mm patch of the outer wall of guard 1 centred on the prop "
                                  "plane (z 11.6), pointing at the guard axis; azimuth measured from the outboard point on the diagonal. "
                                  "At azimuth 45 the patch covers the v3.4 seam boss (3.4 mm wide, 0.25 mm proud) and the wall "
                                  "either side of it",
                          "main": sq.get("squeeze"),
                          "held_at_standoff_tops_instead": static_brief(M.get("squeeze_so")),
                          "azimuth_sweep": {k: dict({kk: v[kk] for kk in ("azimuth_deg", "stiffness_N_per_mm", "gap_closing_mm_per_N",
                                                                          "gap_closing_at_azimuth_deg", "strike_force_N_nominal_gap",
                                                                          "strike_force_N_worst_gap", "P99.9_max_principal_MPa",
                                                                          "P99.9_von_mises_MPa", "peak_node_von_mises_MPa",
                                                                          "peak_node_at_mm", "peak_node_region",
                                                                          "peak_node_max_principal_MPa", "peak_node_max_principal_region",
                                                                          "load_centroid", "load_area_mm2")},
                                                 pod_and_spoke_roots_max_von_mises_MPa=(v.get("max_von_mises_by_region_MPa") or {}).get("pod and spoke roots"))
                                            for k, v in sq.items()}}
    if sq:
        worst = max(sq.values(), key=lambda v: v["gap_closing_mm_per_N"])
        cases["3_squeeze"]["weakest_azimuth"] = {"azimuth_deg": worst["azimuth_deg"], "gap_closing_mm_per_N": worst["gap_closing_mm_per_N"],
                                                 "strike_force_N_nominal_gap": worst["strike_force_N_nominal_gap"],
                                                 "strike_force_N_worst_gap": worst["strike_force_N_worst_gap"]}
    cases["4_modal"] = {"bare_frame": modal_brief(M["modal_bare"]),
                        "with_masses_cell_bonded": modal_brief(M["modal_mass"]),
                        "with_masses_cell_free_to_turn": modal_brief(M["modal_mass_slip"])}
    if tab:
        cases["5_tab"] = {k: tab[k] for k in tab if k not in ("solver",)}
    res["cases"] = cases

    # ---- mesh sensitivity (coarse against reference)
    sens = {}
    def add(name, m, co):
        if m is not None and co is not None:
            sens[name] = {"reference": r(m, 4), "coarse": r(co, 4), "change_pct_coarse_vs_reference": pct(co, m)}
    for case, keys in (("thrust", ("hub1_uz_mm", "max_displacement_mm")), ("thrust1", ("hub1_uz_mm",)),
                       ("landing", ("load_point_displacement_mm",)), ("landing4", ("load_point_displacement_mm",)),
                       ("squeeze", ("stiffness_N_per_mm",))):
        if M.get(case) and C.get(case):
            for k in keys:
                add(f"{case}.{k}", M[case][k], C[case][k])
            for sk in ("von_mises", "max_principal"):
                add(f"{case}.P99.9_{sk}_MPa", M[case]["stress"][sk]["P99.9_MPa"], C[case]["stress"][sk]["P99.9_MPa"])
                add(f"{case}.P99.9v_{sk}_MPa", M[case]["stress"][sk]["P99.9v_MPa"], C[case]["stress"][sk]["P99.9v_MPa"])
                add(f"{case}.peak_node_{sk}_MPa", M[case]["stress"][sk]["peak_node_MPa"], C[case]["stress"][sk]["peak_node_MPa"])
            if case.startswith("thrust"):
                add(f"{case}.tip_gap_closing_mm_motor1", M[case]["gap_per_case_load"][0]["closing_mm"],
                    C[case]["gap_per_case_load"][0]["closing_mm"])
    if M.get("squeeze") and C.get("squeeze"):
        add("squeeze.gap_closing_mm_per_N", M["squeeze"]["gap"]["closing_mm"], C["squeeze"]["gap"]["closing_mm"])
    for case in ("modal_bare", "modal_mass", "modal_mass_slip", "legacy_modal"):
        if M.get(case) and C.get(case):
            for i in range(5):
                add(f"{case}.mode{i + 1}_Hz", M[case]["elastic_modes_Hz_first5"][i], C[case]["elastic_modes_Hz_first5"][i])
    if tab and tabc:
        add("tab.snap_force_N", tab["snap_force_N_per_tab"], tabc["snap_force_N_per_tab"])
        add("tab.P99.9_max_principal_MPa", tab["P99_9_max_principal_MPa"], tabc["P99_9_max_principal_MPa"])
    res["mesh_sensitivity"] = {"meshes": {t: {"nodes": m["nodes"], "elements": m["elements_C3D10"], "size_mm": m["size_mm"]} for t, m in meshes.items()},
                               "values": sens}

    # ---- the earlier run: its numbers, its result files re-read, its method on the current geometry
    like = {}
    if M.get("legacy_thrust"):
        p = M["legacy_thrust"]
        like.update({"thrust_hub_uz_mm_per_1.05N": r(p["legacy_measures"]["thrust_hub_uz_mm_per_1.05N"], 3),
                     "thrust_P99.9_MPa": r(p["stress"]["max_principal"]["P99.9_MPa"], 1),
                     "thrust_peak_node_MPa": r(p["stress"]["max_principal"]["peak_node_MPa"], 1)})
    if M.get("legacy_foot"):
        p = M["legacy_foot"]
        like.update({"foot_uz_mm_per_10N": r(p["legacy_measures"]["foot_uz_mm_per_10N"], 3),
                     "foot_P99.9_MPa_per_10N": r(p["stress"]["max_principal"]["P99.9_MPa"], 1),
                     "foot_peak_node_MPa": r(p["stress"]["max_principal"]["peak_node_MPa"], 1)})
    if M.get("legacy_impact"):
        p = M["legacy_impact"]
        like.update({"guard_impact_k_N_per_mm": r(p["legacy_measures"]["guard_impact_k_N_per_mm"], 2),
                     "impact_P99.9_MPa_per_10N": r(p["stress"]["max_principal"]["P99.9_MPa"], 1),
                     "impact_peak_node_MPa_per_10N": r(p["stress"]["max_principal"]["peak_node_MPa"], 1),
                     "throat_gap_closing_mm_per_1N_at_prop_plane": r(p["legacy_measures"]["throat_gap_closing_mm_per_1N_at_prop_plane"], 4),
                     "throat_gap_closing_mm_per_1N_rigid_prop_disc": r(p["gap"]["closing_mm"], 4),
                     "throat_nodes": p["legacy_measures"]["throat_nodes"]})
    if M.get("legacy_modal"):
        like["elastic_modes_Hz_first5"] = [r(f, 1) for f in M["legacy_modal"]["elastic_modes_Hz_first5"]]
    if meshes.get("main"):
        like["n_nodes"] = meshes["main"]["nodes"]
    d = os.environ.get("FE_LEGACY_DIR")
    reread = reread_old(d) if d and os.path.isdir(d) else prev.get("earlier_run", {}).get("result_files_reread")
    res["earlier_run"] = {"summary_file": os.path.relpath(OLD_FRAME, c.REPO), "summary": old,
                          "result_files_reread": reread,
                          "same_method_on_current_geometry": like,
                          "method": "Read from the surviving scratch scripts of 2026-11-18 (not in the repo): four standoff tops tied in "
                                    "one fixed rigid body; 1.05 N on motor 1 only; 10 N as equal nodal forces on the foot ring; 10 N as "
                                    "equal nodal forces on the lip nose (z above 13) at the outboard point; stress = 99.9th percentile "
                                    "of the nodal maximum principal stress; gap closing = wall radial displacement less the hub "
                                    "translation (hub tilt not removed); modal with motor and prop 3.95 g per pod, cell, board and strap "
                                    "52.6 g rigid on the four standoff tops (isotropic rotary inertia 2272 g mm2), XIAO 3 g, flow sensor "
                                    "2 g and camera 3.6 g smeared; geometry v3.3 of 2026-11-18 18:46 (22.17 g), before the latch arms, "
                                    "cradle, tray holes and seam relief were added"}
    res["earlier_tab_run"] = {"summary_file": os.path.relpath(OLD_TAB, c.REPO),
                              "summary": {k: old_tab[k] for k in ("deflection_mm", "P99.9_max_principal_MPa", "P99_MPa", "peak_node_MPa",
                                                                 "P99.9_szz_across_layers_MPa", "snap_force_N_per_tab", "nodes")}}
    if tabc:
        res["cases"]["5_tab_coarse"] = {k: tabc[k] for k in ("nodes", "snap_force_N_per_tab", "P99_9_max_principal_MPa", "peak_node_MPa")}

    # ---- convergence record: last solver lines and the .sta table of every job
    conv = {}
    for tag, D in (("main", M), ("coarse", C)):
        for k, p in D.items():
            if p and p.get("solver"):
                conv[f"{tag}_{k}"] = {"log_tail": p["solver"]["log_tail"][-2:], "sta_last": p["solver"]["sta"][-1] if p["solver"]["sta"] else None,
                                      "solve_s": p.get("solve_s"), "equilibrium_residual_N": p.get("equilibrium_residual_N"),
                                      "rigid_body_max_Hz": p.get("rigid_body_max_Hz")}
    for name, p in (("tab", tab), ("tab_coarse", tabc)):
        if p:
            conv[name] = {"log_tail": p["solver"]["log_tail"][-2:], "sta_last": p["solver"]["sta"][-1], "solve_s": p.get("solve_s"),
                          "equilibrium_residual_N": p.get("equilibrium_residual_N")}
    res["solver_record"] = conv

    # ---- derived limits, and the v3.3d values beside the new ones
    if res["cases"]["3_squeeze"].get("azimuth_sweep"):
        res["derived_limits"] = {"method": DERIVED_METHOD,
                                 "now": derived_limits(res["cases"], M_ALL_UP_G, c.TIP_GAP_NOMINAL, c.TIP_GAP_WORST)}
    if os.path.exists(PREV):
        pv = json.load(open(PREV))
        if "derived_limits" in res:
            res["derived_limits"]["v3.3d"] = derived_limits(pv["cases"], M_ALL_UP_G_V33D, pv["geometry"]["tip_gap_nominal_mm"],
                                                            pv["geometry"]["tip_gap_worst_case_mm"])
        res["previous_version"] = previous_version(pv, res)
    c.jdump(res, OUT)
    print("wrote", OUT, "with", len(conv), "solver records")


if __name__ == "__main__":
    main()
