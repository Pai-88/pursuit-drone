# Quatrefoil r5 print and CFD meshes (plain python + OpenSCAD 2026.09.18, Manifold backend, for the mesh booleans).
# The r3 meshes have no B-rep behind them in this toolchain, and FreeCAD's mesh of the whole r5 STEP keeps the 22-edge crack that the
# r3 STEP carries (z 13 to 15.1, near x +-68, y -21 to -36), so the unchanged body is taken from r3's own closed meshes:
#   frame STL = (r3 frame STL, Fusion, minus an annulus r 6.80 to 9.0, z -1 to 2.9 about each motor axis) united with the four r5 hub pieces
#               (r5 STEP cut to r 9.2, z -0.5 to 3.0 by OpenCASCADE, meshed by FreeCAD at 0.02 mm, 10 deg)
#   CFD STL   = the same on the r3 CFD surface the aero campaign uses (quatrefoil_r3_assembled_cfd_fixed.stl); inside r 6.80 the r3 hub
#               core, pins and motor blocks stay as they are. Every fillet lies at r 6.95 to 8.35, z 2.1 or less (CAD).
# STLs are written in ASCII (float64): the union seams hold vertices closer than float32 keeps apart, and a binary STL of the
# same union is not manifold. The overlap bands (r 9.0 to 9.2, z 2.9 to 3.0, and the hub disc inside r 6.80) lie on unchanged surface only. Report: r5_meshes.json.
import subprocess, json, math, sys, trimesh, numpy as np
ROOT = '/Users/paing/Documents/pursuit_drone/'
R3 = ROOT + 'cad/concepts2/quatrefoil_r3/'; R5 = ROOT + 'cad/concepts2/quatrefoil_r5/'; FC = R5 + 'build/fc/'
S = 114.0 / 2 / math.sqrt(2); M = [(S, S), (-S, S), (-S, -S), (S, -S)]
rep = {}
def closed_piece(raw, out):
    import os
    if not os.path.exists(raw):                                  # raw meshes cleared after the first run: the closed pieces stand
        m = trimesh.load(out, force='mesh')
        return dict(facets=len(m.faces), watertight=bool(m.is_watertight), volume_mm3=round(float(m.volume), 4), centre=[round(float(v), 3) for v in m.center_mass])
    m = trimesh.load(raw, force='mesh', process=False); m = trimesh.Trimesh(m.vertices, m.faces, process=False)
    m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces()); m.update_faces(m.unique_faces()); m.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(m); m.export(out)
    return dict(facets=len(m.faces), watertight=bool(m.is_watertight), volume_mm3=round(float(m.volume), 4), centre=[round(float(v), 3) for v in m.center_mass])
for tag in ('r5', 'r3'):
    for h in (1, 2, 3, 4):
        rep['piece_%s_%d' % (tag, h)] = closed_piece(FC + 'hub_%s_%d_raw.stl' % (tag, h), FC + 'hub_%s_%d.stl' % (tag, h))
print(json.dumps({k: v for k, v in rep.items() if k.startswith('piece')}), flush=True)
def scad(base, out, motors):
    cut = '\n'.join('      translate([%.6f, %.6f, -1.0]) difference() { cylinder(r = 9.0, h = 3.9, $fn = 360); translate([0, 0, -1]) cylinder(r = 6.80, h = 6, $fn = 360); }' % m for m in M)
    put = '\n'.join('    import("%shub_r5_%d.stl");' % (FC, h) for h in (1, 2, 3, 4))
    mot = ''
    src = 'union() {\n  difference() {\n    import("%s");\n    union() {\n%s\n    }\n  }\n%s\n%s\n}\n' % (base, cut, put, mot)
    f = FC + ('cfd' if motors else 'frame') + '_union.scad'; open(f, 'w').write(src)
    r = subprocess.run(['openscad', '--backend=Manifold', '-o', out, f], capture_output=True, text=True)
    b = trimesh.load(base, force='mesh'); o = trimesh.load(out, force='mesh')
    return dict(base=base.replace(ROOT, ''), out=out.replace(ROOT, ''), tool='OpenSCAD 2026.09.18, --backend=Manifold', rc=r.returncode,
                msgs=[l for l in (r.stderr or '').splitlines() if ('WARNING' in l or 'ERROR' in l)][:8], base_facets=len(b.faces), facets=len(o.faces),
                watertight=bool(o.is_watertight), is_volume=bool(o.is_volume), shells=len(o.split(only_watertight=False)),
                base_volume_mm3=round(float(b.volume), 3), volume_mm3=round(float(o.volume), 3), added_mm3=round(float(o.volume - b.volume), 3),
                centre=[round(float(v), 4) for v in o.center_mass], base_centre=[round(float(v), 4) for v in b.center_mass],
                bbox=np.round(o.bounds, 3).tolist(), base_bbox=np.round(b.bounds, 3).tolist())
rep['frame'] = scad(R3 + 'quatrefoil_r3_frame.stl', R5 + 'quatrefoil_r5_frame.stl', False); print(json.dumps(rep['frame']), flush=True)
rep['cfd'] = scad(R3 + 'quatrefoil_r3_assembled_cfd_fixed.stl', R5 + 'quatrefoil_r5_assembled_cfd.stl', True); print(json.dumps(rep['cfd']), flush=True)
rep['added_by_pieces_mm3'] = round(sum(rep['piece_r5_%d' % h]['volume_mm3'] - rep['piece_r3_%d' % h]['volume_mm3'] for h in (1, 2, 3, 4)), 4)
json.dump(rep, open(R5 + 'build/r5_meshes.json', 'w'), indent=1); print('added by pieces', rep['added_by_pieces_mm3'])
