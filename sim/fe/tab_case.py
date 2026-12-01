"""Canopy latch tab: cut the +x, +y tab region out of cad/frame_b/out/canopy.step, mesh, solve and post-process.

    python3 tab_case.py            mesh size 0.10 to 0.25 mm (the earlier run's size)
    python3 tab_case.py coarse     mesh size 0.16 to 0.40 mm (sensitivity)

Model (the earlier run of 2026-11-19, reproduced): region x 8 to 12, y latch_y - 5 to latch_y + 5, z 10.5 to 25.5 of the
canopy in frame axes. The four cut faces are fixed. The inner face of the tab's bottom bar (the strip under the latch
window that rides over the frame nub) is pushed outward by the nub engagement plus 0.05 mm. The reaction on that strip
is the snap force of one tab. Units mm, N, MPa; PLA values assumed (isotropic).
"""
import subprocess
import sys

import numpy as np

import fe_common as c

P = c.P
X0, X1 = 8.0, 12.0
Y0, Y1 = P["latch_y"] - 5.0, P["latch_y"] + 5.0
Z0, Z1 = 10.5, 25.5
X_IN = P["batt_w"] / 2 + P["canopy_clear"]                      # inner face of the flank, 9.6
ENGAGE = P["latch_arm_x1"] + P["latch_nub_proud"] - X_IN        # nub tip 10.0 past the inner face 9.6 = 0.4 (canopy.py)
PUSH = round(ENGAGE + 0.05, 3)                                   # 0.45 mm, the deflection canopy.py uses
WIN_Z0, WIN_W = P["latch_win_z0"], P["latch_win_w"]              # window bottom 12.8, width 3.2
BAR_Z0 = WIN_Z0 - 0.6                                            # bottom bar strip z 12.2 to 12.8
SIZES = {"main": (0.10, 0.25), "coarse": (0.16, 0.40)}

GEO = """SetFactory("OpenCASCADE");
v() = ShapeFromFile("{step}");
Box(9001) = {{{x0}, {y0}, {z0}, {dx}, {dy}, {dz}}};
BooleanIntersection{{ Volume{{v()}}; Delete; }}{{ Volume{{9001}}; Delete; }}
Mesh.CharacteristicLengthMin = {lmin};
Mesh.CharacteristicLengthMax = {lmax};
Mesh.ElementOrder = 1;
Mesh.Algorithm3D = 10;
Mesh.MshFileVersion = 2.2;
Mesh.Binary = 0;
General.NumThreads = {nt};
"""


def mesh(job, tag):
    lmin, lmax = SIZES[tag]
    geo, msh = f"{c.WORK}/{job}.geo", f"{c.WORK}/{job}.msh"
    open(geo, "w").write(GEO.format(step=c.CANOPY_STEP, x0=X0, y0=Y0, z0=Z0, dx=X1 - X0, dy=Y1 - Y0, dz=Z1 - Z0,
                                    lmin=lmin, lmax=lmax, nt=c.THREADS))
    with open(f"{c.WORK}/{job}_gmsh.log", "w") as lg:
        if subprocess.call([c.GMSH, geo, "-3", "-o", msh, "-nt", str(c.THREADS)], stdout=lg, stderr=subprocess.STDOUT):
            sys.exit(f"gmsh failed, see {c.WORK}/{job}_gmsh.log")
    return msh


def main(tag, msh=None):
    lmin, lmax = SIZES[tag]
    job = "tab" if tag == "main" else f"tab_{tag}"
    if msh is None:
        msh = mesh(job, tag)
    else:
        job = "tab_check"                               # an already meshed region, for checks only
    xyz4, tet4, tags = c.read_msh_tets(msh)
    vol = np.abs(c.tet_volumes(xyz4, tet4))
    big = max(set(tags.tolist()), key=lambda t: vol[tags == t].sum())           # the tab piece, not a sliver beside it
    xyz, tet10, ncorner = c.tet4_to_tet10(xyz4, tet4[tags == big])
    f6 = c.boundary_faces(tet10)
    x, y, z = xyz.T
    tol = 1e-3
    fix = np.where((abs(y - Y0) < tol) | (abs(y - Y1) < tol) | (abs(z - Z1) < tol) | (abs(x - X0) < tol))[0]
    yc = P["latch_y"]
    push = np.where((abs(x - X_IN) < 0.02) & (z > BAR_Z0 - tol) & (z < WIN_Z0 + tol) & (abs(y - yc) < WIN_W / 2 + tol))[0]
    info = {"mesh": tag, "size_mm": [lmin, lmax], "nodes": int(len(xyz)), "elements_C3D10": int(len(tet10)),
            "volume_mm3": float(c.tet_volumes(xyz, tet10).sum()), "pieces_in_region": int(len(set(tags.tolist()))),
            "bbox_mm": [xyz.min(0).round(3).tolist(), xyz.max(0).round(3).tolist()], "n_fixed": int(len(fix)), "n_pushed": int(len(push)),
            "push_mm": PUSH, "pushed_strip": {"x": X_IN, "z": [BAR_Z0, WIN_Z0], "y": [yc - WIN_W / 2, yc + WIN_W / 2]}}
    c.log(job, info)
    if len(push) < 6 or len(fix) < 20:
        sys.exit("tab: restraint or push set not found; the canopy geometry has changed")
    c.write_mesh_inp(f"{c.WORK}/{job}_mesh.inp", xyz, tet10)
    with open(f"{c.WORK}/{job}.inp", "w") as f:
        f.write(f"*INCLUDE, INPUT={job}_mesh.inp\n" + c.nset("FIX", fix + 1) + c.nset("PUSH", push + 1))
        f.write(f"*STEP\n*STATIC\n*BOUNDARY\nFIX,1,3,0.\nPUSH,1,1,{PUSH}\n*NODE FILE\nU,RF\n*EL FILE\nS\n"
                "*NODE PRINT, NSET=PUSH, TOTALS=ONLY\nRF\n*NODE PRINT, NSET=FIX, TOTALS=ONLY\nRF\n*END STEP\n")
    info["solve_s"] = round(c.run_ccx(job), 1)
    info["solver"] = c.solver_tail(job)

    st = c.read_frd(f"{c.WORK}/{job}.frd", len(xyz))[0]
    U, S = st["DISP"], st["STRESS"]
    p1, vm = c.max_principal(S), c.von_mises(S)
    blocks = c.read_dat_blocks(f"{c.WORK}/{job}.dat")
    rf_push, rf_fix = blocks[0][1][0], blocks[1][1][0]
    k = int(np.argmax(p1))
    um = np.linalg.norm(U, axis=1)
    res = dict(info, case="canopy latch tab", deflection_mm=PUSH,
               snap_force_N_per_tab=float(abs(rf_push[0])), reaction_push_N=rf_push.tolist(), reaction_fixed_N=rf_fix.tolist(),
               equilibrium_residual_N=float(np.linalg.norm(rf_push + rf_fix)),
               P99_9_max_principal_MPa=float(np.percentile(p1, 99.9)), P99_max_principal_MPa=float(np.percentile(p1, 99.0)),
               peak_node_MPa=float(p1[k]), peak_at_mm=xyz[k].round(2).tolist(),
               P99_9_szz_across_layers_MPa=float(np.percentile(S[:, 2], 99.9)),
               P99_9_von_mises_MPa=float(np.percentile(vm, 99.9)), peak_von_mises_MPa=float(vm.max()),
               max_displacement_mm=float(um.max()), stiffness_N_per_mm=float(abs(rf_push[0]) / PUSH))
    c.jdump(res, f"{c.WORK}/{job}_post.json")
    if job == "tab":
        used = np.unique(f6)
        lut = np.full(len(xyz), -1)
        lut[used] = np.arange(len(used))
        scale = c.nice_scale(um.max(), 1.2)
        outside = [(135.0, 35.264), (45.0, 35.264)]                  # isometric views from outside the canopy
        Xdef, tri = xyz + scale * U, c.subdivide(f6)                  # deformed vertices (P stays the params dict)
        cam_s, info_s = c.pick_camera(Xdef, tri, used[np.argsort(-vm[used])[:150]], outside)
        _, info_u = c.pick_camera(Xdef, tri, used[np.argsort(-um[used])[:150]], [cam_s])
        c.savemat4(f"{c.WORK}/plot_tab.mat", V=xyz[used], F=lut[tri] + 1, E=lut[c.feature_edges(xyz, f6)] + 1,
                   U=U[used], vm=vm[used], umag=um[used], vmcap=res["P99_9_von_mises_MPa"], scale=scale, cam=np.array([cam_s, cam_s]))
        res["plot"] = {"stress_panel": info_s, "displacement_panel": info_u, "deformation_scale": scale,
                       "von_mises_colour_cap_MPa": res["P99_9_von_mises_MPa"]}
        c.jdump(res, f"{c.WORK}/{job}_post.json")
    c.log(job, {k_: v for k_, v in res.items() if k_ not in ("solver", "pushed_strip", "bbox_mm")})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
