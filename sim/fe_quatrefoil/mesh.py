"""Mesh the Quatrefoil r3 frame solid (work/frame_r3.step) with gmsh and convert it to straight-sided C3D10.

    python3 mesh.py L1 | L2 | L3        global meshes, coarse to fine (mesh convergence, section 6 of RESULTS.md)

Size fields: the walls take the global size; the four hub discs (r < 7.6 about each motor axis, z < 3) and the twelve
spokes (r < 26 about each motor axis, z < 6) take finer sizes, the four tray-screw bosses 0.6 times the hub size. The four shallow lip-top cones (z 15.1 to 15.25, a
0.15 mm rise over 3 mm) only mesh with 0.25 mm triangles; they are picked by bounding box. The 58 faces of the CAD
narrower than 0.13 mm (cap-seat gaps and tab cuts, listed by extract_frame.py) get a size graded from 0.02 mm (the four
under 0.01 mm wide) or 0.12 mm at the face to the wall size 0.6 to 0.8 mm away; the tail strip where extract_frame.py
removed the 0.0008 mm face is meshed at 0.3 mm (with coarser triangles two faces there touch along an edge).
Three stages. (1) gmsh meshes the faces of the STEP solid (2D, Delaunay) with these sizes. (2) The surface mesh has two
open 0.1 mm gaps where the lip of guards 1 and 4 meets the nose skin (a B-spline curve gmsh cannot project onto); they
are closed with two to four triangles each (trimesh.repair.fill_holes), and the closed surface is checked watertight
and consistently oriented. (3) gmsh fills the closed surface with tetrahedra (HXT), interior sizes from the same hub and
spoke fields, elsewhere grown from the boundary.
Writes work/mesh_<tag>.npz, work/mesh_<tag>.inp (CalculiX include) and work/mesh_<tag>.json (counts, quality, mass).
"""
import json
import subprocess
import sys

import numpy as np

import fq_common as c

# (walls, hub discs, spokes) element size in mm
SIZES = {"L1": (2.0, 1.0, 0.9), "L2": (1.9, 0.7, 0.62), "L3": (1.7, 0.58, 0.52)}
if c.VARIANT != "r3":
    # r5: same hub and spoke sizes; L3 walls 1.85 instead of 1.7, because r5's surface (fillets, finer tail strip) would
    # otherwise put L3 over the solver's limit (sections 2.2 of RESULTS.md and RESULTS_r5.md)
    SIZES["L3"] = (1.85, 0.58, 0.52)
LIP_CONE = 0.5        # the four shallow lip-top cones
# box about the tail strip where extract_frame.py removed the 0.0008 mm face: r3 0.3 mm over the whole strip; r5 (a
# different STEP export) leaves a small hole and a pinched edge at (-71.3, -19.7, 12.7 to 13.05), meshed at 0.12 mm
TAIL = (dict(tx0=-83.0, tx1=-65.5, ty0=-25.0, ty1=0.0, tz0=12.4, tz1=13.7, ltail=0.3) if c.VARIANT == "r3"
        else dict(tx0=-74.0, tx1=-68.5, ty0=-22.5, ty1=-17.0, tz0=12.3, tz1=13.8, ltail=0.12))

VOL = """Merge "{stl}";
Surface Loop(1) = {{1}};
Volume(1) = {{1}};
Mesh.CharacteristicLengthMax = {lw};
Mesh.CharacteristicLengthExtendFromBoundary = 1;
Mesh.Algorithm3D = 10;
Mesh.MshFileVersion = 2.2;
Mesh.Binary = 0;
General.NumThreads = 2;
mx[] = {{{mx}}}; my[] = {{{my}}};
For i In {{0:3}}
  Field[1+2*i] = Cylinder; Field[1+2*i].Radius = 7.6; Field[1+2*i].XCenter = mx[i]; Field[1+2*i].YCenter = my[i];
  Field[1+2*i].ZCenter = 0; Field[1+2*i].XAxis = 0; Field[1+2*i].YAxis = 0; Field[1+2*i].ZAxis = 6; Field[1+2*i].VIn = {lh}; Field[1+2*i].VOut = 1e3;
  Field[2+2*i] = Cylinder; Field[2+2*i].Radius = 26.0; Field[2+2*i].XCenter = mx[i]; Field[2+2*i].YCenter = my[i];
  Field[2+2*i].ZCenter = 0; Field[2+2*i].XAxis = 0; Field[2+2*i].YAxis = 0; Field[2+2*i].ZAxis = 12; Field[2+2*i].VIn = {ls}; Field[2+2*i].VOut = 1e3;
EndFor
Field[20] = MathEval; Field[20].F = "{lw}";
bx[] = {{19.6, 19.6, -19.6, -19.6}}; by[] = {{19.6, -19.6, 19.6, -19.6}};
For k In {{0:3}}
  Field[41+k] = Cylinder; Field[41+k].Radius = 3.0; Field[41+k].XCenter = bx[k]; Field[41+k].YCenter = by[k];
  Field[41+k].ZCenter = 2.5; Field[41+k].XAxis = 0; Field[41+k].YAxis = 0; Field[41+k].ZAxis = 6; Field[41+k].VIn = {lb}; Field[41+k].VOut = 1e3;
EndFor
Field[21] = Min; Field[21].FieldsList = {{1:8, 20, 41:44}};
Background Field = 21;
"""

GEO = """SetFactory("OpenCASCADE");
Merge "{step}";
Mesh.CharacteristicLengthMin = 0.05;
Mesh.CharacteristicLengthMax = {lw};
Mesh.CharacteristicLengthFromCurvature = 0;
Mesh.CharacteristicLengthFromPoints = 0;
Mesh.CharacteristicLengthExtendFromBoundary = 0;
Mesh.ElementOrder = 1;
Mesh.Algorithm = 5;
Mesh.Algorithm3D = 10;
Mesh.MshFileVersion = 2.2;
Mesh.Binary = 0;
General.NumThreads = 2;
mx[] = {{{mx}}}; my[] = {{{my}}};
For i In {{0:3}}
  Field[1+3*i] = Cylinder; Field[1+3*i].Radius = 7.6; Field[1+3*i].XCenter = mx[i]; Field[1+3*i].YCenter = my[i];
  Field[1+3*i].ZCenter = 0; Field[1+3*i].XAxis = 0; Field[1+3*i].YAxis = 0; Field[1+3*i].ZAxis = 6; Field[1+3*i].VIn = {lh}; Field[1+3*i].VOut = 1e3;
  Field[2+3*i] = Cylinder; Field[2+3*i].Radius = 26.0; Field[2+3*i].XCenter = mx[i]; Field[2+3*i].YCenter = my[i];
  Field[2+3*i].ZCenter = 0; Field[2+3*i].XAxis = 0; Field[2+3*i].YAxis = 0; Field[2+3*i].ZAxis = 12; Field[2+3*i].VIn = {ls}; Field[2+3*i].VOut = 1e3;
  cones[] = Surface In BoundingBox{{mx[i]-31, my[i]-31, 15.05, mx[i]+31, my[i]+31, 15.3}};
  Field[3+3*i] = Constant; Field[3+3*i].VIn = {lc}; Field[3+3*i].VOut = 1e3; Field[3+3*i].SurfacesList = {{cones[]}};
EndFor
Field[20] = MathEval; Field[20].F = "{lw}";
Field[30] = Distance; Field[30].SurfacesList = {{{tiny}}}; Field[30].Sampling = 40;
Field[31] = Threshold; Field[31].InField = 30; Field[31].SizeMin = 0.03; Field[31].SizeMax = {lw}; Field[31].DistMin = 0.03; Field[31].DistMax = 0.8;
Field[32] = Distance; Field[32].SurfacesList = {{{small}}}; Field[32].Sampling = 30;
Field[33] = Threshold; Field[33].InField = 32; Field[33].SizeMin = 0.12; Field[33].SizeMax = {lw}; Field[33].DistMin = 0.05; Field[33].DistMax = 0.6;
Field[40] = Box; Field[40].XMin = {tx0}; Field[40].XMax = {tx1}; Field[40].YMin = {ty0}; Field[40].YMax = {ty1};
Field[40].ZMin = {tz0}; Field[40].ZMax = {tz1}; Field[40].VIn = {ltail}; Field[40].VOut = 1e3;
bx[] = {{19.6, 19.6, -19.6, -19.6}}; by[] = {{19.6, -19.6, 19.6, -19.6}};
For k In {{0:3}}
  Field[41+k] = Cylinder; Field[41+k].Radius = 3.0; Field[41+k].XCenter = bx[k]; Field[41+k].YCenter = by[k];
  Field[41+k].ZCenter = 2.5; Field[41+k].XAxis = 0; Field[41+k].YAxis = 0; Field[41+k].ZAxis = 6; Field[41+k].VIn = {lb}; Field[41+k].VOut = 1e3;
EndFor
Field[21] = Min; Field[21].FieldsList = {{1:12, 20, 31, 33, 40, 41:44}};
Background Field = 21;
"""


def main(tag):
    lw, lh, ls = SIZES[tag]
    geo = f"{c.WORK}/mesh_{tag}.geo"
    msh = f"{c.WORK}/mesh_{tag}.msh"
    faces = json.load(open(f"{c.WORK}/frame_faces.json"))["faces"]
    tiny = [f["gmsh_surface"] for f in faces if f["width_mm"] < 0.01]
    small = [f["gmsh_surface"] for f in faces if 0.01 <= f["width_mm"] < 0.11]
    mxs, mys = ",".join(f"{m[0]:.4f}" for m in c.MOTORS), ",".join(f"{m[1]:.4f}" for m in c.MOTORS)
    open(geo, "w").write(GEO.format(step=c.FRAME_STEP, lw=lw, lh=lh, ls=ls, lb=0.6 * lh, lc=LIP_CONE, **TAIL, tiny=",".join(map(str, tiny)),
                                    small=",".join(map(str, small)), mx=mxs, my=mys))
    c.log(f"gmsh {tag}: walls {lw}, hubs {lh}, spokes {ls} mm")
    surf = f"{c.WORK}/mesh_{tag}_surf.stl"
    with open(f"{c.WORK}/mesh_{tag}_gmsh.log", "w") as lg:
        rc = subprocess.call([c.GMSH, geo, "-2", "-o", surf, "-nt", "2"], stdout=lg, stderr=subprocess.STDOUT)
    if rc != 0:
        sys.exit(f"gmsh failed, see {c.WORK}/mesh_{tag}_gmsh.log")
    import trimesh
    sm = trimesh.load(surf, force="mesh", process=True)
    open_before = int(len(sm.edges_unique) - (np.bincount(sm.edges_unique_inverse) == 2).sum())
    trimesh.repair.fill_holes(sm)
    trimesh.repair.fix_normals(sm)
    if not (sm.is_watertight and sm.is_winding_consistent):
        sys.exit(f"surface of {tag} still open after filling its holes")
    closed = f"{c.WORK}/mesh_{tag}_closed.stl"
    sm.export(closed)
    vgeo = f"{c.WORK}/mesh_{tag}_vol.geo"
    open(vgeo, "w").write(VOL.format(stl=closed, lw=lw, lh=lh, ls=ls, lb=0.6 * lh, mx=mxs, my=mys))
    algo3d = "HXT"
    force_delaunay = False
    rc = 1
    if not force_delaunay:
        with open(f"{c.WORK}/mesh_{tag}_gmsh3d.log", "w") as lg:
            rc = subprocess.call([c.GMSH, vgeo, "-3", "-o", msh, "-nt", "2"], stdout=lg, stderr=subprocess.STDOUT)
    if force_delaunay or rc != 0 or "HXT 3D mesh failed" in open(f"{c.WORK}/mesh_{tag}_gmsh3d.log").read():
        algo3d = "Delaunay"                     # HXT could not recover the boundary: gmsh's Delaunay (TetGen-based)
        open(vgeo, "w").write(VOL.format(stl=closed, lw=lw, lh=lh, ls=ls, lb=0.6 * lh, mx=mxs, my=mys).replace(
            "Mesh.Algorithm3D = 10;", "Mesh.Algorithm3D = 1;"))
        with open(f"{c.WORK}/mesh_{tag}_gmsh3d.log", "w") as lg:
            rc = subprocess.call([c.GMSH, vgeo, "-3", "-o", msh, "-nt", "2"], stdout=lg, stderr=subprocess.STDOUT)
    if rc != 0:
        sys.exit(f"gmsh 3D failed, see {c.WORK}/mesh_{tag}_gmsh3d.log")
    xyz4, tet4 = c.read_msh_tets(msh)
    if len(tet4) == 0:
        sys.exit(f"gmsh wrote no tetrahedra, see {c.WORK}/mesh_{tag}_gmsh.log")
    # flat slivers of zero volume (shape quality under 1e-6, all against the hand-closed surface gaps) carry no material;
    # they are dropped so that no element has a vanishing Jacobian (their nodes stay connected through neighbours)
    v4 = np.abs(c.tet_volumes(xyz4, tet4))
    p4 = xyz4[tet4]
    e4 = np.stack([np.linalg.norm(p4[:, a] - p4[:, b], axis=1) for a, b in c.EDGES], axis=1)
    q4 = 6 * np.sqrt(2) * v4 / np.sqrt((e4 ** 2).mean(axis=1)) ** 3
    n_drop = int((q4 < 1e-6).sum())
    tet4 = tet4[q4 >= 1e-6]
    xyz, tet10, ncorner = c.tet4_to_tet10(xyz4, tet4)
    vol = c.tet_volumes(xyz, tet10)
    f6 = c.boundary_faces(tet10)
    q, el = c.mesh_quality(xyz, tet10)
    info = {"mesh": tag, "size_walls_hubs_spokes_mm": [lw, lh, ls], "surface_triangles": int(len(sm.faces)),
            "open_surface_edges_filled": open_before, "volume_algorithm": algo3d, "zero_volume_slivers_dropped": n_drop, "surface_volume_mm3": round(float(sm.volume), 2), "nodes": int(len(xyz)), "corner_nodes": int(ncorner),
            "elements_C3D10": int(len(tet10)), "equations_approx": int(3 * len(xyz)), "boundary_faces": int(len(f6)),
            "volume_mm3": round(float(vol.sum()), 2), "mass_g": round(float(vol.sum() * c.RHO * 1e6), 3),
            "mass_g_cad_body_mass_json": 23.028, "quality_min": round(float(q.min()), 4),
            "quality_p01": round(float(np.percentile(q, 1)), 3), "quality_mean": round(float(q.mean()), 3),
            "share_quality_below_0p1": round(float((q < 0.1).mean()), 5), "mean_edge_mm": round(float(el.mean()), 3),
            "bbox_mm": [xyz.min(0).round(3).tolist(), xyz.max(0).round(3).tolist()]}
    if vol.min() <= 0:
        sys.exit("degenerate element in the mesh")
    np.savez(f"{c.WORK}/mesh_{tag}.npz", xyz=xyz, tet10=tet10, f6=f6, ncorner=ncorner, quality=q)
    c.write_mesh_inp(f"{c.WORK}/mesh_{tag}.inp", xyz, tet10)
    c.jdump(info, f"{c.WORK}/mesh_{tag}.json")
    c.log(info)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "L2")
