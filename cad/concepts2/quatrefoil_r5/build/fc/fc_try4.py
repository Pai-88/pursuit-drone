# Quatrefoil r5: trials, hub 2. Hub top after the rim fillet with spoke faces only; rim and top together at smaller top radii;
# the duct edge: OCC's own message, the faces round it, the spoke surface.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
t0 = time.time(); sh = read_step(SRC_FRAME); E = classify(sh); H2 = [q for q in E if q['hub'] == 2]
log('try4 classified', {c: sum(1 for q in E if q['cls'] == c) for c in ('rim', 'top', 'duct', 'end')}, 's', round(time.time() - t0, 1))
rim = [q['idx'] for q in H2 if q['cls'] == 'rim']; top0 = [q['idx'] for q in H2 if q['cls'] == 'top']; duct = [q for q in H2 if q['cls'] == 'duct']
s1 = Part.Shape(); s1.importBrep(FC + 'try_hub2_rim.brep')
E1 = classify(s1); top1 = [q for q in E1 if q['hub'] == 2 and q['cls'] == 'top']
log('try4 after rim, hub2 top edges', len(top1), [(q['idx'], q['len'], q['r']) for q in top1])
for r in (1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2):
    t = time.time(); s = fillet(s1, [(q['idx'], r) for q in top1])
    log('try4 top after rim, R', r, 'ok' if s else 'FAILED', '' if not s else summary(s), 's', round(time.time() - t, 1))
    if s: break
for rr, rt in ((1.5, 0.5), (1.5, 0.3), (1.2, 0.5)):
    t = time.time(); s = fillet(sh, [(i, rr) for i in rim] + [(i, rt) for i in top0])
    log('try4 rim', rr, '+ top', rt, 'together', 'ok' if s else 'FAILED', '' if not s else summary(s), 's', round(time.time() - t, 1))
anc = ancestors(sh)
for q in duct[2:]:
    e = sh.Edges[q['idx']]
    try:
        sh.makeFillet(0.5, [e]); log('try4 duct makeFillet 0.5 ok?')
    except Exception as ex:
        log('try4 duct', q['idx'], 'makeFillet 0.5 message:', str(ex)[:200])
    for f in anc[e.hashCode()]:
        F = sh.Faces[f]; S = F.Surface; bb = F.BoundBox
        info = dict(face=f, type=type(S).__name__, valid=F.isValid(), area=round(F.Area, 3), bbox=[round(v, 2) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)])
        if type(S).__name__ == 'BSplineSurface':
            info.update(udeg=S.UDegree, vdeg=S.VDegree, npoles=(S.NbUPoles, S.NbVPoles), uper=S.isUPeriodic(), vper=S.isVPeriodic())
            try: F.check(True); info['check'] = 'ok'
            except Exception as ex: info['check'] = str(ex)[:160]
        log('try4 duct face', info)
    for v in e.Vertexes:
        es = [j for j, x in enumerate(sh.Edges) if any(w.Point.distanceToPoint(v.Point) < 1e-6 for w in x.Vertexes)]
        log('try4 duct end vertex', [round(c, 3) for c in v.Point], 'edges there', [(j, round(sh.Edges[j].Length, 3), type(sh.Edges[j].Curve).__name__) for j in es])
    sp = sh.Faces[[f for f in anc[e.hashCode()] if type(sh.Faces[f].Surface).__name__ == 'BSplineSurface'][0]]
    u0, u1, v0, v1 = sp.ParameterRange; kmax = []
    for i in range(41):
        for j in range(9):
            u = u0 + (u1 - u0) * i / 40; v = v0 + (v1 - v0) * j / 8
            try: kmax.append((max(abs(k) for k in sp.curvatureAt(u, v)), round(u, 3), round(v, 3), [round(c, 3) for c in sp.valueAt(u, v)]))
            except Exception: pass
    kmax.sort(reverse=True); log('try4 spoke surface, highest curvature samples (1/mm, u, v, point)', kmax[:6])
log('try4 done s', round(time.time() - t0, 1))
