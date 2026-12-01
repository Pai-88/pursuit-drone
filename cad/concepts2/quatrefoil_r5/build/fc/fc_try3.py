# Quatrefoil r5: trials, hub 2. Duct per spoke and by radius; hub top after the rim fillet, by radius. No tessellation.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time(); sh = read_step(SRC_FRAME); E = classify(sh); H2 = [q for q in E if q['hub'] == 2]
rim = [q['idx'] for q in H2 if q['cls'] == 'rim']; duct = [q for q in H2 if q['cls'] == 'duct']
log('try3 read+classify s', round(time.time() - t0, 1))
for q in duct:
    for r in (1.5, 1.25, 1.0, 0.75, 0.5, 0.3):
        t = time.time(); s = fillet(sh, [(q['idx'], r)])
        log('try3 duct edge', q['idx'], 'mid', q['mid'], 'ang', q['ang_from_motor_axis_dir'], 'R', r, 'ok' if s else 'FAILED', 's', round(time.time() - t, 1))
        if s: break
s1 = fillet(sh, [(i, 1.5) for i in rim]); s1.exportBrep(FC + 'try_hub2_rim.brep')
E1 = classify(s1); top1 = [q for q in E1 if q['hub'] == 2 and q['cls'] == 'top']
for q in top1: log('try3 after rim: hub2 top edge', q)
for r in (1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2):
    t = time.time(); s = fillet(s1, [(q['idx'], r) for q in top1])
    log('try3 top after rim, 6 edges, R', r, 'ok' if s else 'FAILED', '' if not s else summary(s), 's', round(time.time() - t, 1))
    if s: break
t = time.time(); s = fillet(s1, [(top1[0]['idx'], 1.0)]); log('try3 top after rim, one edge', top1[0]['idx'], 'R 1.0', 'ok' if s else 'FAILED', 's', round(time.time() - t, 1))
log('try3 done s', round(time.time() - t0, 1))
