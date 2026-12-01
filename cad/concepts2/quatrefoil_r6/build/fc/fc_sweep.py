# Quatrefoil r6: assembly sweeps and the +/-0.3 photo allowance. FreeCAD headless.
import sys; sys.path.insert(0, '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/build/fc')
from fc_r6_lib import *
def br(n):
    s = Part.Shape(); s.importBrep(BUILD + 'fc/r6_%s.brep' % n); return s
t, b1, b2 = br('tray'), br('block_px'), br('block_nx'); M = matrix(); C = carrier(); pcb = max(C.Solids, key=lambda s: s.BoundBox.XLength)
def mv(s, *d):
    q = s.copy(); q.translate(V(*d)); return q
print('carrier flat slide, hook lips and tray: d (common mm3)')
for dy in (-3, -2, -1.5, -1, -.5, -.2, 0): q = mv(pcb, 0, dy, 0); print('  y', dy, [(round(q.distToShape(o)[0], 3), round(q.common(o).Volume, 4)) for o in (b1, b2, t)])
J = Part.makeCompound([zc(*b2f(w[1], w[2]), ZCU - 1.2, ZCT + 1.5, w[4] / 2) for w in D.WIRE_PADS.values()]); parts = Part.makeCompound([s for s in C.Solids if not s.isSame(pcb)])
for dy in (-3, -1.5, 0): print('  joints and parts y', dy, [round(mv(o, 0, dy, 0).distToShape(k)[0], 3) for o in (J, parts) for k in (b1, b2, t)])
print('carrier pads to lips at rest (joints vs blocks)', round(J.distToShape(b1)[0], 2), round(J.distToShape(b2)[0], 2))
print('block from -y under a seated Matrix, tray+matrix')
mx = Part.makeCompound([v for k, v in M.items() if not k.startswith(('plugroom', 'screw', 'damper'))])
for b in (b1, b2): print('  ', [(dy, round(mv(b, 0, dy, 0).common(t).Volume, 4), round(mv(b, 0, dy, 0).distToShape(mx)[0], 2)) for dy in (-12, -8, -4, -2, -1, -.4, 0)])
print('carrier lift: pcb +z 0.1 / 0.2 common with blocks', [round(mv(pcb, 0, 0, z).common(b1).Volume, 4) for z in (0.05, 0.1, 0.15, 0.2)])
print('sockets and plug rooms to posts, blocks, tray (photo +/-0.3 not taken off)')
for k, s in M.items():
    if k.startswith(('socket', 'plugroom')): print('  ', k, 'tray', round(s.distToShape(t)[0], 2), 'blocks', round(min(s.distToShape(b1)[0], s.distToShape(b2)[0]), 2), 'carrier pcb', round(s.distToShape(pcb)[0], 2), 'carrier joints', round(s.distToShape(J)[0], 2))
for k in ('matrix_pcb', 'matrix_top_env'): print('  ', k, 'tray', round(M[k].distToShape(t)[0], 2), 'blocks', round(M[k].distToShape(b1)[0], 2), 'carrier parts', round(M[k].distToShape(parts)[0], 2))
led = t.common(bx(-30, 30, -13, 13, 10.5, 12.2)); print('top envelope to ledge and shield', round(M['matrix_top_env'].distToShape(led)[0], 3), 'screw heads', round(min(M['screw_%d' % i].distToShape(led)[0] for i in range(4)), 3))
el = cy(WIRE[0], WIRE[1], WIRE_R); elm = cy((-WIRE[0][0], *WIRE[0][1:]), (-WIRE[1][0], *WIRE[1][1:]), WIRE_R)
print('ELRS element to Matrix PCB', round(el.distToShape(M['matrix_pcb'])[0], 2), 'top env', round(el.distToShape(M['matrix_top_env'])[0], 2), '| mirrored element, top env', round(elm.distToShape(M['matrix_top_env'])[0], 2))
a = photo()[2]['ANT']; print('coax run to mirrored feed', round(math.dist((a[0], a[1], ZM1 + .6), (-10.5, 24.95, 21.5)) + ZM1 + .6 - ZMU - PCB_T - 1.2, 1))
