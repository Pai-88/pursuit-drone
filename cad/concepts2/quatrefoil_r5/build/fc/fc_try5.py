# Quatrefoil r5: trials, hub 2. Largest hub-top radius with the rim R1.5 in one fillet; what is left sharp; duct after ShapeFix.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time(); sh = read_step(SRC_FRAME); E = classify(sh); H2 = [q for q in E if q['hub'] == 2]
rim = [q['idx'] for q in H2 if q['cls'] == 'rim']; top0 = [q['idx'] for q in H2 if q['cls'] == 'top']; duct = [q for q in H2 if q['cls'] == 'duct']
best = None
for rt in (0.9, 0.8, 0.7, 0.6, 0.5):
    t = time.time(); s = fillet(sh, [(i, 1.5) for i in rim] + [(i, rt) for i in top0])
    log('try5 rim 1.5 + top', rt, 'together', 'ok' if s else 'FAILED', '' if not s else summary(s), 's', round(time.time() - t, 1))
    if s: best = (rt, s); break
if best:
    rt, s = best; s.exportBrep(FC + 'try_hub2_rimtop.brep')
    E2 = classify(s); left = [q for q in E2 if q['hub'] == 2 and q['cls'] in ('top', 'rim')]
    log('try5 after rim+top', rt, ': spoke-face edges at the hub still sharp', [(q['idx'], q['cls'], q['len'], q['r'], q['z']) for q in left])
    for r in (0.5, 0.3, 0.2):
        if not left: break
        t = time.time(); s2 = fillet(s, [(q['idx'], r) for q in left])
        log('try5 leftover hub-top edges R', r, 'ok' if s2 else 'FAILED', '' if not s2 else summary(s2), 's', round(time.time() - t, 1))
        if s2: s2.exportBrep(FC + 'try_hub2_rimtop_left.brep'); break
fx = sh.copy(); t = time.time(); fx.fix(1e-4, 1e-5, 1e-2); log('try5 ShapeFix s', round(time.time() - t, 1), summary(fx))
try:
    fx.check(True); log('try5 BOP check after fix: clean')
except Exception as ex:
    log('try5 BOP check after fix:', str(ex)[:200])
Ef = classify(fx); df = [q for q in Ef if q['hub'] == 2 and q['cls'] == 'duct']
for q in df:
    for r in (1.5, 1.0, 0.5):
        t = time.time(); s = fillet(fx, [(q['idx'], r)])
        log('try5 duct after fix, edge', q['idx'], 'ang', q['ang_from_motor_axis_dir'], 'R', r, 'ok' if s else 'FAILED', 's', round(time.time() - t, 1))
        if s: break
log('try5 done s', round(time.time() - t0, 1))
