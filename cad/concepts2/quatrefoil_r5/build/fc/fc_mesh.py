# Quatrefoil r5: one shape to STL, FreeCAD headless, in its own process (OCC meshing of these spline faces has crashed once).
# usage: FCMESH=r5|r3|added freecadcmd fc_mesh.py   Same mesher and settings for r3 and r5: BRepMesh, 0.02 mm linear, 10 deg angular.
# Written raw to build/fc/<name>_raw.stl; fc_mesh_fix.py merges vertices and closes the 22-edge crack the r3 STEP carries (z 13 to 15.1).
import sys, os; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
import MeshPart
w = os.environ.get('FCMESH', 'r5'); t0 = time.time()
if w == 'hubs':                                                      # the eight hub pieces of fc_hubs.py, one STL each
    for tag in ('r5', 'r3'):
        for h in (1, 2, 3, 4):
            s = Part.Shape(); s.importBrep(FC + 'hub_%s_%d.brep' % (tag, h))
            m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=math.radians(10.0), Relative=False)
            m.write(FC + 'hub_%s_%d_raw.stl' % (tag, h)); log('mesh hub piece', tag, h, 'facets', m.CountFacets, 'solid', m.isSolid())
    raise SystemExit(0)
src = {'r5': FC + 'r5_frame.brep', 'r3': SRC_FRAME, 'added': FC + 'r5_added.brep'}[w]
out = {'r5': FC + 'r5_frame_raw.stl', 'r3': FC + 'r3_frame_raw.stl', 'added': FC + 'r5_added_raw.stl'}[w]
s = read_step(src) if src.endswith('.step') else Part.Shape()
if not src.endswith('.step'): s.importBrep(src)
log('mesh', w, 'start, faces', len(s.Faces))
m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=math.radians(10.0), Relative=False)
m.write(out); log('mesh', w, 'written', out.replace(ROOT, ''), 'facets', m.CountFacets, 'solid', m.isSolid(), 'volume', round(m.Volume, 3), 's', round(time.time() - t0, 1))
