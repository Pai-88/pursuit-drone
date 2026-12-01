"""Mesh cad/frame_b/out/frame_only.step with gmsh and convert to straight-sided C3D10.

    python3 mesh_frame.py main      element size 0.3 to 1.2 mm (the reference mesh)
    python3 mesh_frame.py coarse    element size 0.5 to 1.8 mm (mesh sensitivity)

Writes work/frame_<tag>.npz (nodes, elements, boundary faces) and work/frame_<tag>_mesh.inp (CalculiX include).
"""
import subprocess
import sys

import numpy as np

import fe_common as c

# Solver limit. The SPOOLES solver in the FreeCAD-bundled CalculiX 2.23 (no PARDISO or PaStiX in that build) stops with a
# segmentation fault on the v3.4 frame at 0.3 to 1.15 mm (390 500 nodes, 1.17 million equations). The crash is in
# SPOOLES itself, after the factorisation (FrontMtx_postProcess, FrontMtx_splitUpperMatrices, I2Ohash_insert, lldb
# backtrace of 2026-11-21); the stack limit raised to the 64 MB maximum (ulimit -s 65520), 64 MB OpenMP thread stacks
# and one thread change nothing. 1.10 million equations (v3.3d at 0.3 to 1.15, v3.4 at 0.3 to 1.2) and 1.14 million
# (the 2026-11-18 run) solve. So the reference mesh is 0.3 to 1.2 mm (366 000 nodes on v3.4); keep it at or below about
# 375 000 nodes.
# The iterative solver is no way round: SOLVER=ITERATIVE CHOLESKY on the 0.3 to 1.15 mesh (thrust case) was still at a
# residual of about 3e-4 against a limit of 4e-6 after 2300 iterations, and *FREQUENCY cannot use it.
SIZES = {"main": (0.3, 1.2), "coarse": (0.5, 1.8)}

GEO = """SetFactory("OpenCASCADE");
Merge "{step}";
Mesh.CharacteristicLengthMin = {lmin};
Mesh.CharacteristicLengthMax = {lmax};
Mesh.CharacteristicLengthFromCurvature = 0;
Mesh.ElementOrder = 1;
Mesh.Algorithm = 6;
Mesh.Algorithm3D = 10;
Mesh.MshFileVersion = 2.2;
Mesh.Binary = 0;
General.NumThreads = {nt};
"""


def main(tag):
    lmin, lmax = SIZES[tag]
    geo = f"{c.WORK}/frame_{tag}.geo"
    msh = f"{c.WORK}/frame_{tag}.msh"
    open(geo, "w").write(GEO.format(step=c.FRAME_STEP, lmin=lmin, lmax=lmax, nt=c.THREADS))
    c.log(f"gmsh frame_{tag}: size {lmin} to {lmax} mm")
    with open(f"{c.WORK}/frame_{tag}_gmsh.log", "w") as lg:
        rc = subprocess.call([c.GMSH, geo, "-3", "-o", msh, "-nt", str(c.THREADS)], stdout=lg, stderr=subprocess.STDOUT)
    if rc != 0:
        sys.exit(f"gmsh failed, see {c.WORK}/frame_{tag}_gmsh.log")
    xyz4, tet4, tags = c.read_msh_tets(msh)
    xyz, tet10, ncorner = c.tet4_to_tet10(xyz4, tet4)
    vol = c.tet_volumes(xyz, tet10)
    f6 = c.boundary_faces(tet10)
    # shape quality: 6*sqrt(2)*V / (rms edge length)^3 is 1 for a regular tet
    p = xyz[tet10[:, :4]]
    el = np.stack([np.linalg.norm(p[:, a] - p[:, b], axis=1) for a, b in c.EDGES], axis=1)
    q = 6 * np.sqrt(2) * vol / np.sqrt((el ** 2).mean(axis=1)) ** 3
    info = {"mesh": tag, "size_mm": [lmin, lmax], "nodes": int(len(xyz)), "corner_nodes": int(ncorner),
            "elements_C3D10": int(len(tet10)), "boundary_faces": int(len(f6)), "volumes_in_step": int(len(set(tags.tolist()))),
            "volume_mm3": round(float(vol.sum()), 2), "mass_g": round(float(vol.sum() * c.RHO * 1e6), 3),
            "mass_g_cad_checks_json": c.CHECKS["mass_g"]["frame"], "min_element_volume_mm3": float(vol.min()),
            "quality_min": round(float(q.min()), 4), "quality_p01": round(float(np.percentile(q, 1)), 3),
            "quality_mean": round(float(q.mean()), 3), "mean_edge_mm": round(float(el.mean()), 3),
            "bbox_mm": [xyz.min(0).round(3).tolist(), xyz.max(0).round(3).tolist()]}
    if vol.min() <= 0:
        sys.exit("degenerate element in the mesh")
    np.savez(f"{c.WORK}/frame_{tag}.npz", xyz=xyz, tet10=tet10, f6=f6, ncorner=ncorner)
    c.write_mesh_inp(f"{c.WORK}/frame_{tag}_mesh.inp", xyz, tet10)
    c.jdump(info, f"{c.WORK}/frame_{tag}_mesh.json")
    c.log(info)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
