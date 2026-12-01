# Quatrefoil r5 frame, FreeCAD headless (freecadcmd fc_build.py). Input: the r3 frame STEP (Fusion export, quatrefoil_r3/drawings/model).
# Only the spoke roots change. Plan (approved 29 Nov): R 1.5 where a spoke side meets the hub rim, R 1.0 where it meets the hub top
# (kept at r 6.95 and above), R 1.5 where it meets the duct wall, nothing on the spoke end face (motor bell r 6.75, spoke end r 6.95).
# OpenCASCADE fillets (BRepFilletAPI_MakeFillet through Part::Fillet). Every edge picked is logged by position; an edge that will not
# fillet is tried again at the next smaller radius and every attempt is recorded. Output: r5_frame.brep, r5_fillet_edges.json.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time()
R_RIM, R_TOP, R_DUCT = 1.5, 1.0, 1.5
HUB_LADDER = [(1.5, 1.0), (1.5, 0.9), (1.5, 0.8), (1.5, 0.7), (1.5, 0.6), (1.5, 0.5), (1.5, 0.4), (1.5, 0.3), (1.25, 0.5), (1.0, 0.5), (1.0, 0.3)]
DUCT_LADDER = [1.5, 1.25, 1.0, 0.75, 0.5, 0.3]
sh = read_step(SRC_FRAME); E0 = classify(sh)
OUT = dict(source=SRC_FRAME.replace(ROOT, ''), plan=dict(rim=R_RIM, top=R_TOP, duct=R_DUCT, end=None), r3=summary(sh), edges_r3=E0, hubs=[], duct=[])
log('build: r3 frame', OUT['r3'], 'edges by class', {c: sum(1 for q in E0 if q['cls'] == c) for c in ('rim', 'top', 'duct', 'end')}, 's', round(time.time() - t0, 1))
for q in E0: log('  picked', q['cls'], 'hub', q['hub'], 'edge', q['idx'], 'mid', q['mid'], 'r', q['r'], 'z', q['z'], 'deg', q['ang_from_motor_axis_dir'], 'len', q['len'])
for q in [q for q in E0 if q['cls'] == 'end']:
    log('  not filleted by plan: spoke end face, hub', q['hub'], 'mid', q['mid'], '(0.20 mm to the motor bell)')
shape = sh
for h in (1, 2, 3, 4):
    t = time.time(); E = classify(shape)
    rim = [q for q in E if q['hub'] == h and q['cls'] == 'rim']; top = [q for q in E if q['hub'] == h and q['cls'] == 'top']
    rec = dict(hub=h, rim_edges=[q['mid'] for q in rim], top_edges=[q['mid'] for q in top], attempts=[])
    if len(rim) != 6 or len(top) != 6: raise SystemExit('hub %d: %d rim and %d top edges, expected 6 and 6' % (h, len(rim), len(top)))
    for rr, rt in HUB_LADDER:
        s = fillet(shape, [(q['idx'], rr) for q in rim] + [(q['idx'], rt) for q in top])
        rec['attempts'].append(dict(rim=rr, top=rt, ok=bool(s)))
        log('hub', h, 'rim R', rr, '+ top R', rt, 'in one fillet:', 'ok' if s else 'FAILED')
        if s:
            rec['applied'] = dict(rim=rr, top=rt); shape = s; break
    if 'applied' not in rec: log('hub', h, 'NO FILLET APPLIED, every radius in the ladder failed')
    left = [q for q in classify(shape) if q['hub'] == h and q['cls'] in ('rim', 'top')]
    rec['sharp_spoke_edges_left_at_hub'] = [(q['cls'], q['mid']) for q in left]
    rec['summary'] = summary(shape); OUT['hubs'].append(rec)
    log('hub', h, 'done', rec.get('applied'), 'sharp spoke edges left', len(left), rec['summary'], 's', round(time.time() - t, 1))
E = classify(shape); D = [q for q in E if q['cls'] == 'duct']
if len(D) != 12: raise SystemExit('%d duct edges, expected 12' % len(D))
done = []
for q in D:
    rec = dict(hub=q['hub'], mid=q['mid'], deg=q['ang_from_motor_axis_dir'], z=q['z'], attempts=[])
    for r in DUCT_LADDER:
        s = fillet(shape, [(q['idx'], r)])
        rec['attempts'].append(dict(r=r, ok=bool(s))); log('duct hub', q['hub'], 'edge mid', q['mid'], 'deg', q['ang_from_motor_axis_dir'], 'R', r, 'ok' if s else 'FAILED')
        if s: rec['applied'] = r; done.append((q, r)); break
    if 'applied' not in rec: log('duct hub', q['hub'], 'edge mid', q['mid'], 'NOT FILLETED: every radius 1.5 to 0.3 failed')
    OUT['duct'].append(rec)
if done:                                                                 # apply the duct radii that worked, all at once
    E = classify(shape); idx = []
    for q, r in done:
        m = min((x for x in E if x['cls'] == 'duct'), key=lambda x: math.dist(x['mid'], q['mid'])); idx.append((m['idx'], r))
    s = fillet(shape, idx)
    if s: shape = s
    log('duct fillets applied together:', 'ok' if s else 'FAILED', len(idx))
try:
    sh.check(True); OUT['bop_check_r3'] = 'clean'
except Exception as ex:
    OUT['bop_check_r3'] = str(ex).strip().split('\n')[0] + ' ' + str(len(str(ex).split('\n')) - 1) + ' lines'
try:
    shape.check(True); OUT['bop_check_r5'] = 'clean'
except Exception as ex:
    OUT['bop_check_r5'] = str(ex).strip().split('\n')[0] + ' ' + str(len(str(ex).split('\n')) - 1) + ' lines'
OUT['r5'] = summary(shape); shape.exportBrep(FC + 'r5_frame.brep')
json.dump(OUT, open(FC + 'r5_fillet_edges.json', 'w'), indent=1)
log('build done', OUT['r5'], 'bop r3:', OUT['bop_check_r3'], '| bop r5:', OUT['bop_check_r5'], 's', round(time.time() - t0, 1))
