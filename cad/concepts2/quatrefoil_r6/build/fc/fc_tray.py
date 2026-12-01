# Quatrefoil r6 tray: the r4/r5 tray STEP with the four Matrix/carrier posts removed, four Matrix posts, two carrier nose hooks with seats, socket windows
# and driver holes. FreeCAD headless.
import sys; sys.path.insert(0, '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/build/fc')
from fc_r6_lib import *
import Mesh, MeshPart, Import
t0 = time.time(); t = read(R5 + 'quatrefoil_r5_tray.step').Solids[0]; v0 = t.Volume
OLD = [(x, y) for x in (12.75, -12.75) for y in (14.75, -10.75)]
for x, y in OLD: t = t.cut(zc(x, y, 0.8, 3.0, 2.4))
# floor windows under the sockets that stood over solid floor (x0, x1, y0, y1)
WIN = [(10.2, 14.8, 6.6, 14.9), (-14.8, -10.2, -5.2, 2.9), (10.2, 13.0, -5.2, -0.9)]
for x, y in OLD: t = t.fuse(zc(x, y, 0, 0.8, 0.7))
WIN.append((10.2, 11.2, -6.4, -5.2))
for w in WIN: t = t.cut(bx(*w, -1, 0.8))
add = []
for x, y in MPOSTS:
    if y > 0: add += [zc(x, y, 0, 0.8, 2.7), zc(x, y, 0, ZPOST, POST_R)]          # fixed +y posts, floor pads
    else:
        s = 1 if x > 0 else -1
        a, b = sorted((s * 10.5, s * 11.3)); add.append(bx(a, b, -11.1, -6.8, 0.4, 1.8))     # fence for the loose corner block
        a, b = sorted((s * 9.6, s * 15.9)); add.append(bx(a, b, -11.6, -10.0, ZP0 - 0.8, ZP0))     # ledge rail widened at the driver hole
# MaixCAM stop wall: r5 height kept (the Matrix comes in from the -y side)
for a in add: t = t.fuse(a)
for x, y in MPOSTS:
    if y > 0: t = t.cut(zc(x, y, -1, ZPOST + 1, PILOT_R))
    else: t = t.cut(zc(x, y, -1, 2, 0.85)).cut(zc(x, y, ZP0 - 1.2, ZP0 + 0.4, 1.7))
t = t.removeSplitter()
print('valid', t.isValid(), 'solids', len(t.Solids), 'shells', len(t.Shells), 'vol', round(t.Volume, 1), 'r5', round(v0, 1), 'g', round(t.Volume * 1.24e-3, 3), flush=True)
t = t.Solids[0]; c = t.CenterOfMass
# loose corner blocks, +x and -x: Matrix post, carrier nose hook and seat in one part, M1.4 from below and from above on the post axis
YE = fy(13.3); YW = YE + 0.15                   # board front edge, hook wall face
def block(s):
    f = lambda a, b: sorted((s * a, s * b)); px, py = s * 12.75, -7.75
    k = bx(*f(11.4, 14.9), YW, -7.0, 0.8, 4.0).fuse(zc(px, py, 0.8, ZPOST, POST_R)).fuse(bx(*f(12.4, 14.9), YW, -9.4, 0.8, 5.2))
    k = k.fuse(bx(*f(12.6, 14.9), fy(14.7), YW + 0.1, 0.8, ZCU))
    p = [(YW + 0.1, 3.15), (YW - 1.0, 4.25), (YW - 1.0, 5.2), (YW + 0.1, 5.2)]; x0, x1 = f(12.4, 14.9)      # 45 deg underside
    k = k.fuse(Part.Face(Part.makePolygon([V(x0, y, z) for y, z in p] + [V(x0, *p[0])])).extrude(V(x1 - x0, 0, 0)))
    k = k.cut(bx(*f(9, 11.4), -12, -4, 0, 8))                                   # flat against the fence, so the block cannot turn
    return k.cut(zc(px, py, 0, ZPOST + 1, PILOT_R)).removeSplitter()
BL = {1: block(1), -1: block(-1)}
R6_ = R6 + 'quatrefoil_r6_'
t.exportBrep(BUILD + 'fc/r6_tray.brep')
doc = App.newDocument('r6'); o = doc.addObject('Part::Feature', 'tray'); o.Shape = t; o.Label = 'quatrefoil_r6_tray'; Import.export([o], R6_ + 'tray.step')
m = MeshPart.meshFromShape(Shape=t, LinearDeflection=0.02, AngularDeflection=math.radians(10), Relative=False); m.write(R6_ + 'tray.stl')
b = read(R6_ + 'tray.step'); bb = b.BoundBox
json.dump(dict(valid=t.isValid(), solids=len(b.Solids), step_valid=b.isValid(), vol=t.Volume, vol_r5=v0, g=t.Volume * 1.24e-3, com=[c.x, c.y, c.z], faces=len(t.Faces), mesh_closed=m.isSolid(), mesh_vol=m.Volume, facets=m.CountFacets,
               bbox=[bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax], openwin=WIN), open(BUILD + 'fc/r6_tray.json', 'w'), indent=1)
print(open(BUILD + 'fc/r6_tray.json').read(), round(time.time() - t0, 1))

for s, n in ((1, 'block_px'), (-1, 'block_nx')):
    k = BL[s]; k.exportBrep(BUILD + 'fc/r6_%s.brep' % n); o = doc.addObject('Part::Feature', n); o.Shape = k; Import.export([o], R6_ + n + '.step')
    mm = MeshPart.meshFromShape(Shape=k, LinearDeflection=0.02, AngularDeflection=math.radians(10), Relative=False); mm.write(R6_ + n + '.stl')
    cc = k.Solids[0].CenterOfMass; print(n, 'valid', k.isValid(), 'solids', len(k.Solids), 'g', round(k.Volume * 1.24e-3, 3), 'com', [round(v, 3) for v in cc], 'closed', mm.isSolid())
