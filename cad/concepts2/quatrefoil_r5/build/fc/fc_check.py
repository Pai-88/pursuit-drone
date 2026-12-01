# SUPERSEDED by fc_hubs.py: OpenCASCADE booleans between the whole r3 and r5 frames do not hold on this STEP (r5 minus r3 came back as 37 solids of 22,350 mm3). Kept as the record.
# Quatrefoil r5 frame checks, FreeCAD headless (freecadcmd fc_check.py). All by OpenCASCADE boolean common or BRepExtrema distance.
# Solid: valid, closed, one solid; r5 minus r3 and r3 minus r5. Keep-outs: motor bell (r 6.75, z 1.6 to 10.8, the bought-part block of
# r3_build.bought), the 0.2 mm gap (r 6.95 from z 1.6), prop sweep (r 25.4, z 11.6 +- 1.0, est blade band), duct throat (r 25.4 to 26.25,
# z 7.0 to 12.6). Interfaces: every part of the r3 assembly STEP, the r4 tray STEP and the Pololu 3417 solids against the added material.
# Print: normals of the new fillet faces. Output: r5_check.json, r5_added.brep.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
import Import
t0 = time.time(); C = {}
r3 = read_step(SRC_FRAME); r5 = Part.Shape(); r5.importBrep(FC + 'r5_frame.brep')
C['r3'] = dict(summary(r3), volume_brep=round(r3.Volume, 3)); C['r5'] = dict(summary(r5), volume_brep=round(r5.Volume, 3))
log('check: r3', C['r3'], '| r5', C['r5'])
add = r5.cut(r3); log('check: r5 minus r3 done s', round(time.time() - t0, 1))
rem = r3.cut(r5); log('check: r3 minus r5 done s', round(time.time() - t0, 1))
add.exportBrep(FC + 'r5_added.brep')
L = []
for s in add.Solids:
    bb = s.BoundBox; c = V((bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2, 0); h = hub_of(c); m = MOTORS[h]
    rc = math.hypot(c.x - m[0], c.y - m[1])
    L.append(dict(hub=h + 1, where='hub root' if rc < 12 else ('duct root' if rc > 20 else 'OTHER'), r_centre=round(rc, 2), volume_mm3=round(s.Volume, 4),
                  z=[round(bb.ZMin, 3), round(bb.ZMax, 3)], bbox=[round(v, 2) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)]))
C['added'] = dict(solids=len(L), volume_mm3=round(sum(q['volume_mm3'] for q in L), 3), by_place={w: sum(1 for q in L if q['where'] == w) for w in ('hub root', 'duct root', 'OTHER')},
                  per_hub={h: sum(1 for q in L if q['hub'] == h) for h in (1, 2, 3, 4)}, zmax=max((q['z'][1] for q in L), default=None), lumps=L)
R_ = [dict(volume_mm3=round(s.Volume, 6), bbox=[round(v, 2) for v in (s.BoundBox.XMin, s.BoundBox.YMin, s.BoundBox.ZMin, s.BoundBox.XMax, s.BoundBox.YMax, s.BoundBox.ZMax)]) for s in rem.Solids]
C['removed'] = dict(solids=len(R_), volume_mm3=round(sum(q['volume_mm3'] for q in R_), 6), largest=sorted(R_, key=lambda q: -q['volume_mm3'])[:5])
log('check: added', {k: v for k, v in C['added'].items() if k != 'lumps'}, '| removed', C['removed'])
K = {}
for i, m in enumerate(MOTORS):
    K['motor_bell_%d' % (i + 1)] = cy((m[0], m[1], HUB_Z), (m[0], m[1], 10.8), MOTOR_R)
    K['motor_gap_r6p95_%d' % (i + 1)] = cy((m[0], m[1], HUB_Z + 0.001), (m[0], m[1], 10.8), SPOKE_R0 - 0.002)
    K['prop_sweep_%d' % (i + 1)] = cy((m[0], m[1], ZPROP - 1.0), (m[0], m[1], ZPROP + 1.0), RP)
    K['duct_throat_%d' % (i + 1)] = cy((m[0], m[1], 7.0), (m[0], m[1], 12.6), RI).cut(cy((m[0], m[1], 6.9), (m[0], m[1], 12.7), RP))
C['keepouts_common_mm3'] = {k: round(add.common(v).Volume, 6) for k, v in K.items()}
tipd = {}
for i, m in enumerate(MOTORS):
    tip = Part.makeCircle(RP, V(m[0], m[1], ZPROP)); tipd['motor_%d' % (i + 1)] = round(add.distToShape(tip)[0], 3)
C['added_to_prop_tip_circle_mm'] = tipd
log('check: keep-outs', C['keepouts_common_mm3'], '| added to prop-tip circle mm', tipd, 's', round(time.time() - t0, 1))
doc = App.newDocument('r3asm'); Import.insert(R3 + 'quatrefoil_r3_assembly.step', doc.Name)
NAMES = {'COMPOUND': 'frame_r3', 'COMPOUND001': 'cap', 'COMPOUND002': 'tray_r3', 'COMPOUND003': 'camera_adapter', 'COMPOUND004': 'tail_pin', 'COMPOUND005': 'xiao_retainer'}
P_ = {}
for o in doc.Objects:
    if o.TypeId != 'Part::Feature' or o.Shape.isNull(): continue
    n = NAMES.get(o.Label, o.Label)
    if n == 'frame_r3': continue
    P_[n] = o.Shape.copy()
P_['tray_r4'] = read_step(R4 + 'quatrefoil_r4_tray.step')
for k, v in pololu_solids().items(): P_['pololu_' + k] = v
I = {}
for k, v in P_.items():
    I[k] = dict(common_mm3=round(add.common(v).Volume, 6), min_dist_mm=round(add.distToShape(v)[0], 3))
C['interfaces_added_vs_parts'] = I
C['interfaces_nonzero'] = {k: v for k, v in I.items() if v['common_mm3'] > 1e-6}
grp = lambda p: {k: v['min_dist_mm'] for k, v in I.items() if k.startswith(p)}
C['interface_min_dist_mm'] = dict(carrier=min(grp('asm_carrier_release').values()), pack_front=I['asm_pack_front']['min_dist_mm'], pack_rear=I['asm_pack_rear']['min_dist_mm'],
                                  tray_r3=I['tray_r3']['min_dist_mm'], tray_r4=I['tray_r4']['min_dist_mm'], motors=min(grp('asm_motor').values()), cap=I['cap']['min_dist_mm'])
log('check: interfaces, parts', len(I), 'nonzero common', C['interfaces_nonzero'], '| min dist', C['interface_min_dist_mm'], 's', round(time.time() - t0, 1))
# print: normals of the faces of r5 that r3 does not have (the fillet faces), sampled on a grid inside each face
new = []
for f in r5.Faces:
    if type(f.Surface).__name__ in ('Plane', 'Cylinder'): continue
    if f.BoundBox.DiagonalLength > 15.0: continue                     # spoke faces run 19 mm; fillet faces are smaller
    c = f.BoundBox.Center; h = hub_of(c); m = MOTORS[h]; rc = math.hypot(c.x - m[0], c.y - m[1])
    if not (6.0 < rc < 10.5 or 24.0 < rc < 27.5) or f.BoundBox.ZMax > 8.0: continue
    u0, u1, v0, v1 = f.ParameterRange; nz = []
    for i in range(13):
        for j in range(13):
            u = u0 + (u1 - u0) * i / 12; v = v0 + (v1 - v0) * j / 12
            p = f.valueAt(u, v)
            if f.isInside(p, 1e-4, True): nz.append(f.normalAt(u, v).z)
    if nz: new.append(dict(hub=h + 1, r_centre=round(rc, 2), area=round(f.Area, 3), z=[round(f.BoundBox.ZMin, 3), round(f.BoundBox.ZMax, 3)], nz_min=round(min(nz), 3), nz_max=round(max(nz), 3)))
C['fillet_faces'] = dict(count=len(new), nz_min=min((q['nz_min'] for q in new), default=None), faces_facing_down_past_45deg=[q for q in new if q['nz_min'] < -0.707 and q['z'][0] > 0.05])
log('check: fillet faces', C['fillet_faces']['count'], 'lowest normal z', C['fillet_faces']['nz_min'], 'down-facing past 45 deg', len(C['fillet_faces']['faces_facing_down_past_45deg']))
C['fillet_face_list'] = new
json.dump(C, open(FC + 'r5_check.json', 'w'), indent=1)
log('check done s', round(time.time() - t0, 1))
