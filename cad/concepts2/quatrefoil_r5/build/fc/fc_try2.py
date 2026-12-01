# Quatrefoil r5: trials, hub 2. Rim R1.5 checked by booleans; duct per spoke and by radius; hub top after the rim fillet, by radius.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time(); sh = read_step(SRC_FRAME); E = classify(sh); H2 = [q for q in E if q['hub'] == 2]
rim = [q['idx'] for q in H2 if q['cls'] == 'rim']; duct = [q for q in H2 if q['cls'] == 'duct']
log('try2 step read+classify s', round(time.time() - t0, 1))
vm0 = mesh_volume(sh); log('try2 step mesh volume r3', round(vm0, 3))
s1 = fillet(sh, [(i, 1.5) for i in rim]); log('try2 step rim fillet done')
add_ = s1.cut(sh); log('try2 step cut1 done'); rem = sh.cut(s1); log('try2 step cut2 done')
log('try2 rim R1.5: mesh dV', round(mesh_volume(s1) - vm0, 4), 'added lumps', len(add_.Solids), 'added mesh mm3', round(sum(mesh_volume(x) for x in add_.Solids), 4), 'removed mesh mm3', round(sum(mesh_volume(x) for x in rem.Solids), 5) if rem.Solids else 0.0, 's', round(time.time() - t0, 1))
for q in duct:
    for r in (1.5, 1.25, 1.0, 0.75, 0.5):
        t = time.time(); s = fillet(sh, [(q['idx'], r)])
        log('try2 duct edge', q['idx'], 'ang', q['ang_from_motor_axis_dir'], 'R', r, 'ok' if s else 'FAILED', 's', round(time.time() - t, 1))
        if s: break
E1 = classify(s1); top1 = [q for q in E1 if q['hub'] == 2 and q['cls'] == 'top']
for q in top1: log('  after rim: hub2 top edge', q)
for r in (1.0, 0.8, 0.6, 0.5, 0.4, 0.3):
    t = time.time(); s = fillet(s1, [(q['idx'], r) for q in top1])
    log('try2 top after rim, all 6 edges, R', r, 'ok' if s else 'FAILED', '' if not s else summary(s), 's', round(time.time() - t, 1))
    if s: break
