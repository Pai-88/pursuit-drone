# Quatrefoil r3 drawings (no GUI): volumes and masses of the printed parts from the r3 assembly STEP, adapter turned back to 0 deg
# camera tilt; mm, frame axes. Writes model/parts.json only. The part STEPs in model/ are the Fusion exports of run 3
# (quatrefoil_r4/build/r4_pololu.py, stage export); set WRITE_STEP = True to write split STEPs instead.
WRITE_STEP = False
import FreeCAD as App, Part, Import, Mesh, json, os
HERE = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/'
OUT = HERE + 'drawings/model/'
PIV = App.Vector(59.8 + 9.0, 7.0, 11.6)
NAMES = {'COMPOUND': 'frame', 'COMPOUND001': 'cap', 'COMPOUND003': 'camera_adapter', 'COMPOUND004': 'tail_pin', 'COMPOUND005': 'xiao_retainer', 'COMPOUND002': 'tray'}
doc = App.newDocument('r3asm')
Import.insert(HERE + 'quatrefoil_r3_assembly.step', doc.Name)
rep = {}
for o in doc.Objects:
    if o.Label not in NAMES: continue
    n = NAMES[o.Label]; s = o.Shape.Solids[0].copy()
    if n == 'camera_adapter': s.rotate(PIV, App.Vector(0, 1, 0), 10.0)
    s.tessellate(0.01)
    m = Mesh.Mesh(); m.addFacets(s.tessellate(0.005))
    bb = s.optimalBoundingBox() if hasattr(s, 'optimalBoundingBox') else s.BoundBox
    rep[n] = dict(valid=s.isValid(), closed=s.isClosed(), faces=len(s.Faces), edges=len(s.Edges), volume_brep=round(s.Volume, 3), volume_mesh=round(m.Volume, 3),
                  bbox=[round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)])
    if WRITE_STEP and n != 'tray': s.exportStep(OUT + 'quatrefoil_r3_%s.step' % n)
    print('PART', n, rep[n], flush=True)
json.dump(rep, open(OUT + 'parts.json', 'w'), indent=1)
