# Quatrefoil r5 checks, FreeCAD headless (freecadcmd fc_hubs.py). OpenCASCADE booleans between the whole r3 and r5 frames do not hold on
# this STEP (r3 already carries 1461 BOP-check errors: edge curves off their spline faces; r5 minus r3 came back as 37 solids of
# 22,350 mm3), so the change is isolated by geometry:
#   1 faces: every face of r5 that is not also a face of r3 (type, area, box), and the reverse, must touch a hub root region
#   2 hub pieces: r5 and r3 each cut to a cylinder C (r 9.2, z -0.5 to 3.0) about each motor axis, a primitive that crosses the spokes
#   3 keep-outs and interfaces against the r5 hub pieces, r3 pieces alongside: motor bell (r 6.75, z 1.6 to 10.8), the 0.2 mm gap
#     (r 6.94 from z 1.6), prop-tip circle (r 25.4, z 11.6), every part of the r3 assembly STEP, the r4 tray and the Pololu solids
#   4 the fillet faces: normals sampled inside each face (print without support)
# Output: r5_check.json, hub pieces hub_r5_<h>.brep and hub_r3_<h>.brep.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
import Import
t0 = time.time(); C = {}
r3 = read_step(SRC_FRAME); r5 = Part.Shape(); r5.importBrep(FC + 'r5_frame.brep'); rs = read_step(R5 + 'quatrefoil_r5_frame.step')
C['r3'] = summary(r3); C['r5'] = summary(r5); C['r5_step_reread'] = summary(rs)
log('hubs: r3', C['r3'], '| r5', C['r5'], '| r5 STEP re-read', C['r5_step_reread'])
CYL = [cy((m[0], m[1], -0.5), (m[0], m[1], 3.0), 9.2) for m in MOTORS]
CBB = [c.BoundBox for c in CYL]
def sig(f):
    b = f.BoundBox; return (type(f.Surface).__name__, round(f.Area, 3)) + tuple(round(v, 2) for v in (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax))
def touches_hub(s):
    b = s.BoundBox
    return any(b.XMin <= q.XMax and q.XMin <= b.XMax and b.YMin <= q.YMax and q.YMin <= b.YMax and b.ZMin <= q.ZMax and q.ZMin <= b.ZMax for q in CBB)
from collections import Counter
S3 = Counter(sig(f) for f in r3.Faces); S5 = Counter(sig(f) for f in r5.Faces)
only5 = [(s, f) for f in r5.Faces for s in [sig(f)] if S5[s] > S3.get(s, 0)]
only3 = [(s, f) for f in r3.Faces for s in [sig(f)] if S3[s] > S5.get(s, 0)]
C['faces'] = dict(r3=len(r3.Faces), r5=len(r5.Faces), same=sum((S3 & S5).values()), only_r5=len(only5), only_r3=len(only3),
                  only_r5_away_from_hubs=[s for s, f in only5 if not touches_hub(f)], only_r3_away_from_hubs=[s for s, f in only3 if not touches_hub(f)],
                  only_r5_types=dict(Counter(s[0] for s, f in only5)), only_r3_types=dict(Counter(s[0] for s, f in only3)))
log('hubs: faces', {k: v for k, v in C['faces'].items()}, 's', round(time.time() - t0, 1))
P = {}
for h in range(4):
    for tag, sh in (('r5', r5), ('r3', r3)):
        p = sh.common(CYL[h]); p.exportBrep(FC + 'hub_%s_%d.brep' % (tag, h + 1))
        P[(tag, h)] = p
        log('hubs: piece', tag, 'hub', h + 1, summary(p), 'volume', round(p.Volume, 3))
C['pieces'] = {'hub%d' % (h + 1): dict(r5=dict(summary(P[('r5', h)]), volume_brep=round(P[('r5', h)].Volume, 4)), r3=dict(summary(P[('r3', h)]), volume_brep=round(P[('r3', h)].Volume, 4)),
                                     added_brep=round(P[('r5', h)].Volume - P[('r3', h)].Volume, 4)) for h in range(4)}
K = {}
for h, m in enumerate(MOTORS):
    bell = cy((m[0], m[1], HUB_Z + 0.001), (m[0], m[1], 10.8), MOTOR_R); gap = cy((m[0], m[1], HUB_Z + 0.001), (m[0], m[1], 10.8), SPOKE_R0 - 0.01)
    seat = cy((m[0], m[1], HUB_Z - 0.05), (m[0], m[1], HUB_Z + 0.05), MOTOR_R)
    tip = Part.makeCircle(RP, V(m[0], m[1], ZPROP))
    K['hub%d' % (h + 1)] = dict(
        motor_bell_common_mm3=dict(r5=round(P[('r5', h)].common(bell).Volume, 5), r3=round(P[('r3', h)].common(bell).Volume, 5)),
        gap_r6p94_common_mm3=dict(r5=round(P[('r5', h)].common(gap).Volume, 5), r3=round(P[('r3', h)].common(gap).Volume, 5)),
        seat_band_z1p55_to_1p65_common_mm3=dict(r5=round(P[('r5', h)].common(seat).Volume, 5), r3=round(P[('r3', h)].common(seat).Volume, 5)),
        to_prop_tip_circle_mm=dict(r5=round(P[('r5', h)].distToShape(tip)[0], 3), r3=round(P[('r3', h)].distToShape(tip)[0], 3)),
        zmax=dict(r5=round(P[('r5', h)].BoundBox.ZMax, 3), r3=round(P[('r3', h)].BoundBox.ZMax, 3)))
C['keepouts'] = K
log('hubs: keep-outs', json.dumps(K), 's', round(time.time() - t0, 1))
doc = App.newDocument('r3asm'); Import.insert(R3 + 'quatrefoil_r3_assembly.step', doc.Name)
NAMES = {'COMPOUND': 'frame_r3', 'COMPOUND001': 'cap', 'COMPOUND002': 'tray_r3', 'COMPOUND003': 'camera_adapter', 'COMPOUND004': 'tail_pin', 'COMPOUND005': 'xiao_retainer'}
PT = {}
for o in doc.Objects:
    if o.TypeId != 'Part::Feature' or o.Shape.isNull(): continue
    n = NAMES.get(o.Label, o.Label)
    if n != 'frame_r3': PT[n] = o.Shape.copy()
PT['tray_r4'] = read_step(R4 + 'quatrefoil_r4_tray.step')
for k, v in pololu_solids().items(): PT['pololu_' + k] = v
I = {}
for k, v in PT.items():
    row = {}
    for h in range(4):
        if not touches_hub(v): continue
        a5 = P[('r5', h)].common(v).Volume; a3 = P[('r3', h)].common(v).Volume
        row['hub%d' % (h + 1)] = dict(r5=round(a5, 5), r3=round(a3, 5))
    row['min_dist_to_r5_hub_pieces_mm'] = round(min(P[('r5', h)].distToShape(v)[0] for h in range(4)), 3)
    I[k] = row
C['interfaces'] = I
C['interfaces_changed'] = {k: v for k, v in I.items() if any(isinstance(x, dict) and abs(x['r5'] - x['r3']) > 1e-4 for x in v.values())}
g = lambda p: min(v['min_dist_to_r5_hub_pieces_mm'] for k, v in I.items() if k.startswith(p))
C['interface_min_dist_mm'] = dict(carrier=g('asm_carrier_release'), pack_front=g('asm_pack_front'), pack_rear=g('asm_pack_rear'), tray_r3=g('tray_r3'), tray_r4=g('tray_r4'),
                                  cap=g('cap'), motors=g('asm_motor'), pololu=g('pololu'))
log('hubs: interfaces', len(I), 'parts; changed', C['interfaces_changed'], '| min dist to r5 hub pieces', C['interface_min_dist_mm'], 's', round(time.time() - t0, 1))
new = []
for s, f in only5:
    if type(f.Surface).__name__ in ('Plane', 'Cylinder') or f.BoundBox.DiagonalLength > 15.0: continue
    u0, u1, v0, v1 = f.ParameterRange; nz = []
    for i in range(15):
        for j in range(15):
            u = u0 + (u1 - u0) * i / 14; v = v0 + (v1 - v0) * j / 14; p = f.valueAt(u, v)
            if f.isInside(p, 1e-4, True): nz.append(f.normalAt(u, v).z)
    c = f.BoundBox.Center; h = hub_of(c)
    if nz: new.append(dict(hub=h + 1, r=round(math.hypot(c.x - MOTORS[h][0], c.y - MOTORS[h][1]), 2), area=round(f.Area, 3), z=[round(f.BoundBox.ZMin, 3), round(f.BoundBox.ZMax, 3)], nz_min=round(min(nz), 3), nz_max=round(max(nz), 3), n=len(nz)))
C['fillet_faces'] = dict(count=len(new), nz_min=min((q['nz_min'] for q in new), default=None), down_past_45deg=[q for q in new if q['nz_min'] < -0.707], faces=new)
log('hubs: fillet faces', len(new), 'lowest normal z', C['fillet_faces']['nz_min'], 'facing down past 45 deg', len(C['fillet_faces']['down_past_45deg']))
json.dump(C, open(FC + 'r5_check.json', 'w'), indent=1, default=str)
log('hubs done s', round(time.time() - t0, 1))
