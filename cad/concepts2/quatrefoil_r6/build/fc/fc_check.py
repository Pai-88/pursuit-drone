# Quatrefoil r6 interference and clearance, FreeCAD headless: every pair that has a changed part in it. common mm3 (CAD), min distance mm (CAD).
import sys; sys.path.insert(0, '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/build/fc')
from fc_r6_lib import *
import Import
t = Part.Shape(); t.importBrep(BUILD + 'fc/r6_tray.brep'); t5 = read(R5 + 'quatrefoil_r5_tray.step').Solids[0]
frame = read(R5 + 'quatrefoil_r5_frame.step')
src = App.newDocument('asm'); Import.insert(R5 + 'quatrefoil_r5_assembly.step', src.Name)
old = {}
import re
for o in src.Objects:
    if o.TypeId != 'Part::Feature' or o.Shape.isNull(): continue
    n = o.Label
    if o.InList and any(p.Label.startswith('asm_') for p in o.InList): pass
    old.setdefault(n, []).append(o.Shape.copy())
print({k: [round(v[0].BoundBox.XMin, 1), round(v[0].BoundBox.YMin, 1), round(v[0].BoundBox.ZMin, 1)] for k, v in old.items() if not k.startswith('cr_')})
KEEP = [k for k in old if not k.startswith('cr_') and k not in ('shell', 'tray', 'matrix', 'xiao', 'elrs_coax', 'plug_J6', 'plug_J5', 'plug_J3')]
P = {k: old[k][0] for k in KEEP}
M = matrix(); C = carrier(); pcbs = max(C.Solids, key=lambda s: s.BoundBox.XLength)
P['carrier_pcb'] = bx(-20, 20, -60, 20, ZCT - 0.101, ZCT).common(pcbs) if False else pcbs
P['carrier_parts'] = Part.makeCompound([s for s in C.Solids if not s.isSame(pcbs)])
joint = [zc(*b2f(w[1], w[2]), ZCT - 0.8 - 1.2, ZCT + 1.5, w[4] / 2) for w in D.WIRE_PADS.values()]
P['carrier_joints_1p5up_1p2down'] = Part.makeCompound(joint)
P['xiao'] = xiao()
for k in ('plug_J6', 'plug_J5', 'plug_J3'): P[k] = old[k][0]
_, sk, pt = photo(); a = pt['ANT']
P['elrs_coax_r6'] = tube([(a[0], a[1], ZMU + PCB_T + 1.2), (a[0], a[1], ZM1 + 0.6), WIRE[0]], 0.57)
BLK = {n: (lambda q: (q.importBrep(BUILD + 'fc/r6_%s.brep' % n), q)[1])(Part.Shape()) for n in ('block_px', 'block_nx')}
P.update(BLK)
A = dict(P); A.update(M)
def com(a, b):
    try: return a.common(b).Volume
    except Exception as e: return 'err ' + str(e)[:40]
def dist(a, b):
    try: return a.distToShape(b)[0]
    except Exception as e: return 'err'
res = {}
def rec(n, k, a, b):
    d = dist(a, b); v = com(a, b) if (not isinstance(d, float) or d < 1e-6) else 0.0
    res['%s | %s' % (n, k)] = dict(d=d if isinstance(d, str) else round(d, 3), common=v if isinstance(v, str) else round(v, 4))
for k, s in A.items(): rec('tray_r6', k, t, s)
for k in KEEP: rec('tray_r5', k, t5, P[k])                 # baseline
rec('tray_r5_whole', 'frame', t5, frame); rec('tray_r6_whole', 'frame', t, frame)
for k, s in M.items():
    rec('frame', k, frame, s)
    for j in P: rec(j, k, P[j], s)
for k in BLK: rec('frame', k, frame, BLK[k])
cr = Part.makeCompound([v[0] for k, v in old.items() if k.startswith('cr_')]); rec('BASE xiao_retainer', 'r5 xiao', P['xiao_retainer'], old['xiao'][0]); rec('BASE xiao_retainer', 'r5 carrier', P['xiao_retainer'], cr); rec('BASE cap', 'r5 coax', P['cap'], old['elrs_coax'][0]); rec('BASE r5 xiao', 'r5 carrier', cr, old['xiao'][0])
for k in ('block_px', 'block_nx', 'carrier_pcb', 'carrier_parts', 'carrier_joints_1p5up_1p2down', 'xiao', 'elrs_coax_r6'):
    rec('frame', k, frame, P[k])
    for j in P:
        if j != k and not j.startswith('carrier') and not k == j: rec(j, k, P[j], P[k])
json.dump(res, open(BUILD + 'fc/r6_check.json', 'w'), indent=1)
bad = {k: v for k, v in res.items() if isinstance(v['common'], str) or v['common'] > 0.001}
print('CLASH'); [print('  ', k, v) for k, v in bad.items()]
print('UNDER 0.5 mm'); [print('  ', k, v) for k, v in sorted(res.items(), key=lambda q: str(q[1]['d'])) if not isinstance(v['d'], str) and v['d'] < 0.5 and k not in bad]
# antenna rule
el = cy(WIRE[0], WIRE[1], WIRE_R)
print('ELRS element to', {k: round(dist(el, s), 2) for k, s in (('matrix', M['matrix_top_env']), ('matrix r5 block', old['matrix'][0]), ('maixcam', P['maixcam']), ('pack', P['pack_front']), ('carrier', C), ('carrier r5', Part.makeCompound([v[0] for k, v in old.items() if k.startswith('cr_')])))})
print('coax mm', round(sum(math.dist(p, q) for p, q in (((a[0], a[1], ZM1 + .6), WIRE[0]), ((a[0], a[1], ZMU + PCB_T + 1.2), (a[0], a[1], ZM1 + .6)))), 1), 'r5', round(math.dist((8.0, 17.6, 9.4), WIRE[0]), 1))
