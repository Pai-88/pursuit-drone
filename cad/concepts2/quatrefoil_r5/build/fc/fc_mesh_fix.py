# Quatrefoil r5: raw FreeCAD meshes to closed STLs (plain python, trimesh). Merge coincident vertices (the mesher writes each face's
# nodes on its own), then fill the holes left where the r3 STEP's edge curves do not lie on their faces (the same 22 edges in r3 and r5).
import trimesh, numpy as np, json, sys
FC = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/'; R5 = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/'
JOBS = {'r3': (FC + 'r3_frame_raw.stl', FC + 'r3_frame_fcmesh.stl'), 'r5': (FC + 'r5_frame_raw.stl', R5 + 'quatrefoil_r5_frame.stl')}
rep = {}
for k in (sys.argv[1:] or JOBS):
    a, b = JOBS[k]; m = trimesh.load(a, force='mesh', process=False); n0 = len(m.faces)
    m = trimesh.Trimesh(m.vertices, m.faces, process=False); m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces()); m.update_faces(m.unique_faces()); m.remove_unreferenced_vertices()
    be = trimesh.grouping.group_rows(m.edges_sorted, require_count=1); pts = m.vertices[m.edges_sorted[be][:, 0]] if len(be) else np.zeros((0, 3))
    trimesh.repair.fill_holes(m); trimesh.repair.fix_normals(m)
    be2 = trimesh.grouping.group_rows(m.edges_sorted, require_count=1)
    m.export(b)
    rep[k] = dict(raw_facets=n0, facets=len(m.faces), boundary_edges_before=int(len(be)), boundary_box=(np.round(pts.min(0), 2).tolist() + np.round(pts.max(0), 2).tolist()) if len(be) else None,
                  boundary_edges_after=int(len(be2)), watertight=bool(m.is_watertight), is_volume=bool(m.is_volume), volume_mm3=round(float(m.volume), 3),
                  centre=[round(float(v), 4) for v in m.center_mass], shells=len(m.split(only_watertight=False)), out=b.replace('/Users/paing/Documents/pursuit_drone/', ''))
    print(k, rep[k], flush=True)
old = {}
try: old = json.load(open(FC + 'mesh_fix.json'))
except Exception: pass
old.update(rep); json.dump(old, open(FC + 'mesh_fix.json', 'w'), indent=1)
