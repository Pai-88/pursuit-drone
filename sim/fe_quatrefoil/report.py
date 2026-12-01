"""Collect the post-processed numbers, convert the result files for ParaView and list the pictures.

    python3 report.py vtu       frd -> VTU through FreeCAD's reader (tovtu.py); large modal files are first cut to the
                                wanted result sets by copying their blocks verbatim
    python3 report.py jobs      work/figs_jobs.json, load and support marker CSVs for figs.py
    python3 report.py tables    work/results.json and the markdown tables quoted in RESULTS.md
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

import cases as cs
import fq_common as c

G = "L3"
SUBS = {"burst": "sub2_S3", "flat": "sub2_S3", "corner": "sub3_S3"}   # finest submodels for the ligament pictures
F_HOVER = c.rotor_rpm(30.4) / 60.0            # 1P at hover (calc)


def frd_subset(src, dst, sets):
    """Copy the header, the mesh and the result blocks of the listed (1-based) DISP sets of a CalculiX .frd."""
    out = []
    with open(src) as f:
        lines = f.readlines()
    i = 0
    k = 0
    n = len(lines)
    while i < n:
        l = lines[i]
        if l.startswith("    1PSTEP"):
            # a result set: header lines until ' -3' of its block
            j = i
            while not lines[j].startswith(" -4  "):
                j += 1
            name = lines[j][5:13].strip()
            e = j
            while not lines[e].startswith(" -3"):
                e += 1
            if name == "DISP":
                k += 1
            if k in sets:
                out.extend(lines[i:e + 1])
            i = e + 1
            continue
        if k == 0 and not l.startswith("9999"):
            out.append(l)
        i += 1
    out.append("9999\n")
    with open(dst, "w") as f:
        f.writelines(out)


def tovtu(frd, out, sets=""):
    env = dict(os.environ, TOVTU_FRD=frd, TOVTU_OUT=out, TOVTU_SETS=sets)
    rc = subprocess.call([c.FREECADCMD, os.path.join(c.HERE, "tovtu.py")], env=env, stdout=subprocess.DEVNULL,
                         stderr=subprocess.STDOUT)
    c.log("tovtu", os.path.basename(frd), sets, "rc", rc)


def flagged_modes(case):
    P = c.jload(f"post_{case}_{G}.json")["modes"]
    el = [m for m in P if m["Hz"] > 5.0]
    bands = band_table()
    flag = [m for m in el if any(b["lo"] <= m["Hz"] <= b["hi"] for b in bands)]
    return el, flag


def band_table():
    """Rotor bands (Hz) with +/-15 %. r3: BEMT hover speed (section 2.5 of RESULTS.md). r5: the rotorDisk hover range of
    sim/aero_campaign/rotor_model/RESULTS.md, 28,100 to 33,750 rpm at 0.298 N (CFD 33,750; 28,100 to 33,300 after its
    validation errors), checked across the whole range; 3x thrust at sqrt(3) times the speed (constant CT, calc)."""
    out = []
    if c.VARIANT == "r3":
        for name, gf in (("hover", 30.4), ("3x thrust", 91.2)):
            f1 = c.rotor_rpm(gf) / 60.0
            for k, lab in ((1, "1P"), (2, "2P (blade pass)")):
                out.append({"point": name, "order": lab, "Hz": k * f1, "lo": 0.85 * k * f1, "hi": 1.15 * k * f1})
        return out
    lo_rpm, hi_rpm = 28100.0, 33750.0
    for name, s_ in (("hover", 1.0), ("3x thrust", math.sqrt(3.0))):
        for k, lab in ((1, "1P"), (2, "2P (blade pass)")):
            f0, f1 = k * s_ * lo_rpm / 60.0, k * s_ * hi_rpm / 60.0
            out.append({"point": name, "order": lab, "Hz_range": [f0, f1], "lo": 0.85 * f0, "hi": 1.15 * f1})
    return out


def vtu(only_modes=False):
    W = c.WORK
    if not only_modes:
        tovtu(f"{W}/flight_{G}.frd", f"{W}/vtu_flight_{G}", "1,3")
        for case in ("flat_eq", "corner_eq"):
            tovtu(f"{W}/{case}_{G}.frd", f"{W}/vtu_{case}_{G}", "1")
    for case, n_first in (("modal_bare", 6), ("modal_motors110", 6), ("modal_full", 4)):
        el, flag = flagged_modes(case)
        thr = 0.6 if c.VARIANT == "r3" else 0.8
        flag = [m for m in flag if max(m["hub_to_max_ratio"]) >= thr] if case == "modal_full" else []
        want = sorted({m["mode"] for m in el[:n_first]} | {m["mode"] for m in flag})
        # FreeCAD's reader drops the last result set of a displacement-only file: one more mode goes in after the wanted ones
        frd_subset(f"{W}/{case}_{G}.frd", f"{W}/{case}_{G}_sel.frd", set(want) | {max(want) + 1})
        tovtu(f"{W}/{case}_{G}_sel.frd", f"{W}/vtu_{case}_{G}", "")
        json.dump(want, open(f"{W}/vtu_{case}_{G}_modes.json", "w"))
    if only_modes:
        return
    for k in ("burst", "flat", "corner"):
        tovtu(f"{W}/{SUBS[k]}_{k}_{G}.frd", f"{W}/vtu_{SUBS[k]}_{k}", "1")


def nice(x):
    e = math.floor(math.log10(x))
    m = x / 10 ** e
    return (1 if m < 1.5 else 2 if m < 3.5 else 5 if m < 7.5 else 10) * 10 ** e


def hubclip(i, half=16.0, ztop=8.0):
    x, y, _ = c.MOTORS[i - 1]
    return [x - half, y - half, -1, x + half, y + half, ztop]


def jobs():
    W, F = c.WORK, c.FIGS
    J = []
    ms = c.Mesh(G)
    cam2 = "hub2" if c.VARIANT == "r3" else "hub2w"     # r5: its hub-2 peak is on the far face of a spoke from "hub2"
    J.append({"kind": "mesh", "vtu": f"{W}/vtu_flight_{G}_1.vtu", "camera": cam2, "png": f"{F}/mesh_global_hub2.png",
              "clip_box": hubclip(2)})
    J.append({"kind": "mesh", "vtu": f"{W}/vtu_sub2_S3_burst_1.vtu", "camera": "lig2", "png": f"{F}/mesh_sub_ligament.png"})
    meta = c.jload(f"flight_{G}_meta.json")
    S = cs.surface_sets(ms)
    rows = [(mx, my, 1.6, 0, 0, 1) for mx, my, _ in c.MOTORS]              # thrust through the screw heads, up
    rows += [(bx, by, 7.0, 0, 0, -1) for bx, by in c.BOSS]                 # payload on the boss bores, down
    cap = ms.cen[S["cap_seat"]]
    for q in (cap[cap[:, 0].argmin()], cap[cap[:, 0].argmax()], cap[cap[:, 1].argmin()], cap[cap[:, 1].argmax()]):
        rows.append((q[0], q[1], q[2] + 10.0, 0, 0, -1))                    # cap on its seat, down
    np.savetxt(f"{W}/fig_loads.csv", np.array(rows), delimiter=",", header="x,y,z,ux,uy,uz", comments="")
    sup = np.array([ms.xyz[n - 1] for n, _ in meta["support_nodes"]])
    np.savetxt(f"{W}/fig_supports.csv", sup, delimiter=",", header="x,y,z", comments="")
    J.append({"kind": "arrows", "vtu": f"{W}/vtu_flight_{G}_1.vtu", "camera": "iso", "png": f"{F}/bc_flight.png",
              "loads_csv": f"{W}/fig_loads.csv", "supports_csv": f"{W}/fig_supports.csv", "glyph": 10.0, "support_size": 4.5,
              "note": "Arrows up: rotor thrust 0.256 N per hub on the screw heads. Arrows down: payload 0.81 N on the four bosses, cap 0.032 N on its seats.\nRed boxes: 3-2-1 support on three boss bores (x y z, y z, z). Frame weight: body load. Hover, n = 1."})
    P = c.jload(f"post_flight_{G}.json")
    scales = {}
    for n, lab, setno in ((1, "hover", 1), (3, "burst", 3)):
        o = P[f"n{n}"]["overall"]["von_mises"]
        sc = nice(4.0 / P[f"n{n}"]["max_disp_mm"])
        scales[lab] = sc
        lab_ = (f"max (peak node, black sphere) {o['peak_MPa']:.2f} MPa at ({o['peak_at_mm'][0]:.1f}, {o['peak_at_mm'][1]:.1f}, "
                f"{o['peak_at_mm'][2]:.1f}) mm, {o['peak_region']}; colour capped at the hot spot {o['hot_MPa']:.2f} MPa")
        J.append({"kind": "vm", "vtu": f"{W}/vtu_flight_{G}_{setno}.vtu", "camera": "iso", "png": f"{F}/vm_{lab}.png",
                  "scale": sc, "range": [0.0, o["hot_MPa"]], "probe": {"at": o["peak_at_mm"], "label": lab_, "radius": 1.5}})
        # hub 2 close-up: the probe marks the highest node of the hub-2 spoke roots (the overall peak can sit elsewhere)
        hr = P[f"n{n}"]["by_region"]["spoke root at hub"]["von_mises"]
        at2 = hr["at"] if hr.get("motor") == 2 else o["peak_at_mm"]
        lab2 = (f"spoke-root max (black sphere) {hr['peak_MPa']:.2f} MPa at ({at2[0]:.1f}, {at2[1]:.1f}, {at2[2]:.1f}) mm; "
                f"colour capped at the hot spot {o['hot_MPa']:.2f} MPa")
        J.append({"kind": "vm", "vtu": f"{W}/vtu_flight_{G}_{setno}.vtu", "camera": cam2, "png": f"{F}/vm_{lab}_hub2.png",
                  "scale": sc, "range": [0.0, o["hot_MPa"]], "clip_box": hubclip(2), "probe": {"at": at2, "label": lab2, "radius": 0.3}})
    for case in ("flat_eq", "corner_eq"):
        Q = c.jload(f"post_{case}_{G}.json")
        o = Q["overall"]["von_mises"]
        sc = nice(4.0 / Q["max_disp_mm"])
        scales[case] = sc
        lab_ = (f"max (peak node, black sphere) {o['peak_MPa']:.0f} MPa at ({o['peak_at_mm'][0]:.1f}, {o['peak_at_mm'][1]:.1f}, "
                f"{o['peak_at_mm'][2]:.1f}) mm, {o['peak_region']}; colour capped at the hot spot {o['hot_MPa']:.0f} MPa")
        J.append({"kind": "vm", "vtu": f"{W}/vtu_{case}_{G}_1.vtu", "camera": "iso", "png": f"{F}/vm_{case}.png", "scale": sc,
                  "range": [0.0, o["hot_MPa"]], "probe": {"at": o["peak_at_mm"], "label": lab_, "radius": 1.5}})
        if case == "corner_eq":
            hr = Q["by_region"]["spoke root at hub"]["von_mises"]
            lab3 = (f"spoke-root max (black sphere) {hr['peak_MPa']:.0f} MPa at ({hr['at'][0]:.1f}, {hr['at'][1]:.1f}, {hr['at'][2]:.1f}) mm; "
                    f"colour capped at the hot spot {o['hot_MPa']:.0f} MPa")
            J.append({"kind": "vm", "vtu": f"{W}/vtu_{case}_{G}_1.vtu", "camera": "hub3", "png": f"{F}/vm_{case}_hub3.png", "scale": sc,
                      "range": [0.0, o["hot_MPa"]], "clip_box": hubclip(3), "probe": {"at": hr["at"], "label": lab3, "radius": 0.3}})
            # guard 3 whole: the duct-wall spoke roots (r 24.6 to 27.2 about motor 3), the question for a fillet there
            # colour: von Mises capped at this region's own hot spot; sphere: the region's across-layer maximum, the
            # quantity that governs there (section 3.3 of RESULTS_r5.md)
            dr = Q["by_region"]["spoke root at duct wall"]
            dv, da = dr["von_mises"], dr["across"]
            labd = (f"duct-wall spoke roots: across-layer max (black sphere) {da['peak_MPa']:.0f} MPa at ({da['at'][0]:.1f}, {da['at'][1]:.1f}, "
                    f"{da['at'][2]:.1f}) mm\nvon Mises: their max {dv['peak_MPa']:.0f} MPa at ({dv['at'][0]:.1f}, {dv['at'][1]:.1f}, {dv['at'][2]:.1f}) mm; colour capped at their hot spot {dv['hot_MPa']:.0f} MPa")
            J.append({"kind": "vm", "vtu": f"{W}/vtu_{case}_{G}_1.vtu", "camera": "guard3", "png": f"{F}/vm_{case}_guard3.png", "scale": sc,
                      "range": [0.0, dv["hot_MPa"]], "clip_box": hubclip(3, 31.0, 17.0), "probe": {"at": da["at"], "label": labd, "radius": 0.9}})
    for k, cam in (("burst", "lig2"), ("flat", "lig2"), ("corner", "lig3")):
        fn = f"{W}/post_{SUBS[k]}_{k}_{G}.json"
        if not os.path.exists(fn):
            continue
        Q = json.load(open(fn))
        best = max(Q["ligaments"], key=lambda l: l["von_mises"]["peak_MPa"])
        J.append({"kind": "vm", "vtu": f"{W}/vtu_{SUBS[k]}_{k}_1.vtu", "camera": cam, "png": f"{F}/vm_ligament_{k}.png", "scale": 0.0,
                  "range": [0.0, best["von_mises"]["peak_MPa"]], "outline": False,
                  "probe": {"at": best["von_mises"]["at_mm"], "label": f"ligament max (black sphere) {best['von_mises']['peak_MPa']:.2f} MPa at the screw-{best['screw']} hole edge; higher values (spoke roots) shown at the top colour", "radius": 0.07}})
    for root, case in (("A", "burst"), ("B", "corner")):                          # duct-wall root submodels (rootsub.py)
        fn = f"{W}/post_root{root}_T3_{case}_{G}.json"
        if not os.path.exists(fn):
            continue
        Q = json.load(open(fn))
        v = Q["von_mises"]
        J.append({"kind": "vm", "vtu": f"{W}/vtu_root{root}_T3_{case}_1.vtu", "camera": f"root{root}", "png": f"{F}/vm_root{root}_{case}.png",
                  "scale": 0.0, "outline": False, "range": [0.0, v["hot_0p1mm3_MPa"]],
                  "probe": {"at": v["peak_at_mm"], "radius": 0.07,
                            "label": f"root {root}, 0.1 mm mesh: max (black sphere) {v['peak_MPa']:.1f} MPa at ({v['peak_at_mm'][0]:.1f}, {v['peak_at_mm'][1]:.1f}, {v['peak_at_mm'][2]:.1f}) mm, a sharp corner; colour capped at the 0.1 mm3 hot spot {v['hot_0p1mm3_MPa']:.2f} MPa"}})
    for case in ("modal_bare", "modal_motors110", "modal_full"):
        if not os.path.exists(f"{W}/vtu_{case}_{G}_modes.json"):
            c.log("figure jobs: no VTU yet for", case)
            continue
        want = json.load(open(f"{W}/vtu_{case}_{G}_modes.json"))
        P = {m["mode"]: m for m in c.jload(f"post_{case}_{G}.json")["modes"]}
        for k, mode in enumerate(want):
            J.append({"kind": "disp", "vtu": f"{W}/vtu_{case}_{G}_{k + 1}.vtu", "camera": "iso", "png": f"{F}/mode_{case}_{mode:02d}.png",
                      "scale": 1.0, "range": [0.0, 1.0], "bar_title": "Displacement / its maximum", "normalise": True,
                      "Hz": P[mode]["Hz"]})
    json.dump(J, open(f"{W}/figs_jobs.json", "w"), indent=1)
    json.dump(scales, open(f"{W}/figs_scales.json", "w"), indent=1)
    c.log("figure jobs", len(J), scales)


def tables():
    """work/results.json: every number quoted in RESULTS.md, gathered from the post files."""
    W = c.WORK
    R = {"meshes": {t: json.load(open(f"{W}/mesh_{t}.json")) for t in ("L1", "L2", "L3")},
         "flight": {t: json.load(open(f"{W}/post_flight_{t}.json")) for t in ("L1", "L2", "L3")},
         "modes": {}, "drops": {}, "submodel": {}, "rotor": {"bands": band_table(), "hover_rpm": c.rotor_rpm(30.4)}}
    for case in ("modal_bare", "modal_motors", "modal_full", "modal_motors110"):
        for t in ("L1", "L2", "L3"):
            fn = f"{W}/post_{case}_{t}.json"
            if os.path.exists(fn):
                R["modes"][f"{case}_{t}"] = json.load(open(fn))
    for k in ("flat", "corner"):
        R["drops"][k] = {"energy": json.load(open(f"{W}/{k}_{G}_energy.json")), "field": json.load(open(f"{W}/post_{k}_eq_{G}.json"))}
    for fn in sorted(os.listdir(W)):
        if fn.startswith("post_sub") and fn.endswith(".json"):
            R["submodel"][fn[5:-5]] = json.load(open(f"{W}/{fn}"))
    c.jdump(R, f"{W}/results.json")
    c.log("results.json written")


if __name__ == "__main__":
    {"vtu": vtu, "vtu_modes": lambda: vtu(True), "jobs": jobs, "tables": tables}[sys.argv[1]]()
