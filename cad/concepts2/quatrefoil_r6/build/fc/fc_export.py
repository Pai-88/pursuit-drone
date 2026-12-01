# Quatrefoil r6 assembly STEP: the r5 assembly with the r6 tray, corner blocks, carrier f, Matrix envelopes, XIAO (+0.1 y) and coax run. FreeCAD headless.
import sys; sys.path.insert(0, '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/build/fc')
from fc_r6_lib import *
import Import, MeshPart
src = App.newDocument('a'); Import.insert(R5 + 'quatrefoil_r5_assembly.step', src.Name); doc = App.newDocument('b'); root = doc.addObject('App::Part', 'quatrefoil_r6'); n = 0
def feat(name, s):
    global n
    o = doc.addObject('Part::Feature', name); o.Shape = s; o.Label = name; root.addObject(o); n += 1
for o in src.Objects:
    if o.TypeId == 'Part::Feature' and not o.Shape.isNull() and not o.Label.startswith('cr_') and o.Label not in ('tray', 'matrix', 'xiao', 'elrs_coax'): feat(o.Label, o.Shape.copy())
for k in ('tray', 'block_px', 'block_nx'):
    s = Part.Shape(); s.importBrep(BUILD + 'fc/r6_%s.brep' % k); feat(k, s)
for i, s in enumerate(carrier().Solids): feat('cr_%02d' % i, s)
M = matrix(); MM = {k: v for k, v in M.items() if not k.startswith('plugroom')}
for k, s in MM.items(): feat(k, s)
feat('xiao', xiao()); a = photo()[2]['ANT']; feat('elrs_coax', tube([(a[0], a[1], ZMU + PCB_T + 1.2), (a[0], a[1], ZM1 + 0.6), WIRE[0]], 0.57))
Import.export([root], R6 + 'quatrefoil_r6_assembly.step')
def stl(s, f): MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False).write(f)
W = BUILD + 'fc/pic_'; stl(carrier(), W + 'carrier.stl'); stl(M['matrix_pcb'], W + 'matrix.stl'); stl(Part.makeCompound([v for k, v in M.items() if k.startswith(('socket', 'damper', 'screw'))]), W + 'parts.stl')
r = read(R6 + 'quatrefoil_r6_assembly.step'); print('assembly bodies written', n, 'read back solids', len(r.Solids))
