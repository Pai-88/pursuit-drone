# Quatrefoil r5: which fillet sets OpenCASCADE accepts, tried on hub 2 alone (no file written but the log).
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time(); sh = read_step(SRC_FRAME); E = classify(sh)
log('try: r3 frame', summary(sh), 'classified', {c: sum(1 for q in E if q['cls'] == c) for c in ('rim', 'top', 'duct', 'end')}, 's', round(time.time() - t0, 1))
H2 = [q for q in E if q['hub'] == 2]
for q in H2: log('  hub2 edge', q)
v0 = sh.Volume
def tryit(name, er):
    t = time.time(); s = fillet(sh, er)
    log('try', name, 'ok' if s else 'FAILED', '' if not s else dict(summary(s), dV_brep=round(s.Volume - v0, 3)), 's', round(time.time() - t, 1))
    return s
rim = [q['idx'] for q in H2 if q['cls'] == 'rim']; top = [q['idx'] for q in H2 if q['cls'] == 'top']; duct = [q['idx'] for q in H2 if q['cls'] == 'duct']
tryit('duct R1.5', [(i, 1.5) for i in duct])
tryit('rim R1.5', [(i, 1.5) for i in rim])
tryit('rim R1.5 + top R1.0 together', [(i, 1.5) for i in rim] + [(i, 1.0) for i in top])
tryit('rim + top R1.5 together', [(i, 1.5) for i in rim + top])
tryit('rim + top R1.0 together', [(i, 1.0) for i in rim + top])
