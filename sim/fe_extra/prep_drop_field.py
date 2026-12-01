"""Plot data for the stress field of the governing drop case: work/plot_drop_field.mat (read by drop_field.m).

    python3 prep_drop_field.py <case> <speed m/s> <measure> "<label>"

The field is rebuilt from the dynamic drop model (drop_dynamic.py) at the instant its hot spot peaks: the held modes
during contact, the free-free modes in free flight. Shown: the utilisation max(in-plane / in-plane strength,
across-layer normal / across-layer strength, interface shear / across-layer strength) at the central strengths of
drop_energy.STRENGTH, and the displacement magnitude without rigid motion, both at the given impact speed. Nodal values,
so sharp corners read above the hot-spot value. The contact zone (within hotspot.EXCL_R of the held floor contact,
where the frame is crushed locally and which the hot-spot measure leaves out) is written as NaN in the utilisation and
drawn grey.
"""
import math
import os
import sys

import numpy as np

import drop_dynamic as dd
import drop_energy as de
import hotspot as hs
import post_frame as pf      # sim/fe: surface, camera_for
import xcommon as x

c, fc = x.c, x.fc


def field_at(fr, case, t_star):
    h = np.load(os.path.join(x.WORK, f"drop_dyn_{case}_hist.npz"))
    t_sep = float(h["t_sep"])
    if t_star <= t_sep:
        fq, Uh, Sh = dd.load_modes(case)
        el, G, om, V = h["el"], h["G"], h["om"], float(h["V"])
        q = np.where(el, G * V * np.sin(om * t_star) / np.where(el, om, 1.0), 0.0)
        S = np.tensordot(q, Sh, axes=(0, 0))
        U = np.tensordot(q, Uh[:, :fr.n, :], axes=(0, 0))
    else:
        fq, Uf, Sf = dd.load_modes("M_free")
        tt = t_star - t_sep
        elf, omf, a0, b0, wd, z = h["elf"], h["omf"], h["a0"], h["b0"], h["wd"], float(h["zeta"])
        qq = np.exp(-z * omf[elf] * tt) * (a0 * np.cos(wd * tt) + b0 * np.sin(wd * tt))
        q = np.zeros(len(fq))
        q[elf] = qq
        S = np.tensordot(q, Sf, axes=(0, 0))
        U = np.tensordot(q, Uf[:, :fr.n, :], axes=(0, 0))
    return S, U


def main(case, speed, measure, label):
    fr = fc.Frame(x.TAG)
    res = x.jload(f"drop_dyn_{case}.json")
    t_star = res["hot_per_mps"][measure]["t_ms"] * 1e-3
    S, U = field_at(fr, case, t_star)
    S, U = S * speed, U * speed
    m = hs.measures(S)
    st = de.STRENGTH
    util = np.maximum.reduce([m["inplane"] / st["inplane"]["central"], m["across"] / st["across"]["central"],
                              m["shear"] / st["across"]["central"]])
    held = np.array(x.jload(f"{case}_meta.json")["held_nodes"], dtype=int) - 1
    from scipy.spatial import cKDTree
    dist, _ = cKDTree(fr.xyz[held]).query(fr.xyz[:fr.n], k=1, distance_upper_bound=hs.EXCL_R + 1e-9)
    contact = np.isfinite(dist)                     # every node (corner and mid-side) of the contact zone
    util_contact_peak = float(util[contact].max())
    util = np.where(contact, np.nan, util)
    used, tri, edg = pf.surface(fr)
    um = np.linalg.norm(U, axis=1)
    scale = c.nice_scale(um[used].max(), 7.0)
    cam_s, info_s = pf.camera_for(fr, U, scale, np.nan_to_num(util, nan=0.0))
    cam_u, info_u = pf.camera_for(fr, U, scale, um)
    if cam_u != cam_s:
        _, info_same = pf.camera_for(fr, U, scale, um, cameras=[cam_s])
        if info_same["peak_shown"]:
            cam_u, info_u = cam_s, info_same
    c.savemat4(os.path.join(x.WORK, "plot_drop_field.mat"), V=fr.xyz[used], F=tri, E=edg, U=U[used], util=util[used],
               umag=um[used], scale=scale, cam=np.array([cam_s, cam_u]), speed=speed)
    info = {"case": case, "label": label, "speed_mps": speed, "measure": measure, "t_ms": t_star * 1e3,
            "phase": res["hot_per_mps"][measure]["phase"], "deformation_scale": scale, "camera": [cam_s, cam_u],
            "util_peak_node_outside_contact": float(np.nanmax(util)), "util_peak_node_in_contact_zone": util_contact_peak,
            "displacement_max_mm": float(um.max()),
            "stress_panel": info_s, "displacement_panel": info_u}
    x.jdump(info, "plot_drop_field.json")
    x.log(info)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4])
