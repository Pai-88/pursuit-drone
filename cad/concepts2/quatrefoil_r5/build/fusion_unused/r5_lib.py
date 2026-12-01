# Quatrefoil r5: copy of quatrefoil_r3/build/r3_lib.py, paths moved to r5. The r5 run is r5_run.py.
# PURSUIT-1 exterior designs, second round: Fusion geometry. Lengths in mm here; Fusion's API takes cm, P() and L() convert.
# Every design lives in its own unsaved direct-modelling document, tagged with the attribute pursuit2/design.
import adsk.core, adsk.fusion, math, json, time
ROOT = '/Users/paing/Documents/pursuit_drone/'
HERE = ROOT + 'cad/concepts2/quatrefoil_r5/build/'
app = adsk.core.Application.get()
S = 114.0 / 2 / math.sqrt(2)
MOTORS = [(S, S, 45.0), (-S, S, 135.0), (-S, -S, 225.0), (S, -S, 315.0)]
RP, RI, RL, Z1, ZTOP, ZPROP, RW, FLARE = 25.4, 26.25, 2.5, 12.6, 15.1, 11.6, 27.05, 1.95
ZF0, ZF1 = 11.64, 14.1            # the rim flares out between these heights
SKIN = 0.8
UNION = adsk.fusion.BooleanTypes.UnionBooleanType
CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType
ISECT = adsk.fusion.BooleanTypes.IntersectionBooleanType
NEWB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
def P(x, y, z=0.0): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def D(x, y, z=0.0): return adsk.core.Vector3D.create(x, y, z)
def L(mm): return adsk.core.ValueInput.createByReal(mm / 10)
def tb(): return adsk.fusion.TemporaryBRepManager.get()
def outlines(): return json.load(open(HERE + 'outlines.json'))

def design_docs():
    out = {}
    for i in range(app.documents.count):
        d = app.documents.item(i)
        p = d.products.itemByProductType('DesignProductType')
        if not p: continue
        a = adsk.fusion.Design.cast(p).attributes.itemByName('pursuit2', 'design')
        if a: out[a.value] = d
    return out

def open_design(tag):
    """Activate this design's own document, creating it if needed. Refuses to work in any other document."""
    docs = design_docs()
    if tag in docs:
        docs[tag].activate()
    else:
        d = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        des = adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType'))
        des.designType = adsk.fusion.DesignTypes.DirectDesignType
        des.attributes.add('pursuit2', 'design', tag)
    des = adsk.fusion.Design.cast(app.activeProduct)
    a = des.attributes.itemByName('pursuit2', 'design')
    if not a or a.value != tag or app.activeDocument.name.startswith('P1-FRM-001'):
        raise RuntimeError('active document is not design ' + tag)
    return des, des.rootComponent

def clear(comp):
    for c in (comp.bRepBodies, comp.sketches, comp.constructionPlanes):
        for i in range(c.count - 1, -1, -1): c.item(i).deleteMe()

def box(x0, x1, y0, y1, z0, z1):
    c = P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return tb().createBox(adsk.core.OrientedBoundingBox3D.create(c, D(1, 0, 0), D(0, 1, 0), abs(x1 - x0) / 10, abs(y1 - y0) / 10, abs(z1 - z0) / 10))
def cyl(a, b, r, r2=None): return tb().createCylinderOrCone(P(*a), r / 10, P(*b), (r if r2 is None else r2) / 10)
def zcyl(x, y, z0, z1, r): return cyl((x, y, z0), (x, y, z1), r)
def move(b, dx, dy, dz=0.0):
    m = adsk.core.Matrix3D.create(); m.translation = D(dx / 10, dy / 10, dz / 10); tb().transform(b, m); return b
def rot_z(b, deg, cx=0.0, cy=0.0):
    m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(deg), D(0, 0, 1), P(cx, cy, 0)); tb().transform(b, m); return b
def fuse(t, *tools):
    for x in tools: tb().booleanOperation(t, x, UNION)
    return t
def minus(t, *tools):
    for x in tools: tb().booleanOperation(t, x, CUT)
    return t
def common(t, x): tb().booleanOperation(t, x, ISECT); return t
def add(comp, t, name):
    b = comp.bRepBodies.add(t); b.name = name; return b
def grams(b, rho=1.24): return b.volume * rho

def plane_z(comp, z):
    pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.xYConstructionPlane, L(z))
    return comp.constructionPlanes.add(pi)

def spline_profile(comp, z, segs):
    """Closed profile from exact lines and arcs: [[start, mid or None, end], ...]."""
    pl = plane_z(comp, z); sk = comp.sketches.add(pl); sk.isComputeDeferred = True
    pts = {}
    def pnt(q):
        k = (round(q[0], 3), round(q[1], 3))
        if k not in pts: pts[k] = sk.sketchPoints.add(P(q[0], q[1], 0))
        return pts[k]
    for a, m, e in segs:
        if m is None: sk.sketchCurves.sketchLines.addByTwoPoints(pnt(a), pnt(e))
        else:
            ar = sk.sketchCurves.sketchArcs.addByThreePoints(pnt(a), P(m[0], m[1], 0), pnt(e))
    sk.isComputeDeferred = False
    best = max((sk.profiles.item(i) for i in range(sk.profiles.count)), key=lambda q: q.areaProperties().area)
    return sk, pl, best

def extrude_pts(comp, pts, z0, z1, taper_deg=0.0):
    """Temporary solid: closed spline through pts, extruded from z0 to z1, with an optional taper."""
    sk, pl, prof = spline_profile(comp, z0, pts)
    fe = comp.features.extrudeFeatures
    ei = fe.createInput(prof, NEWB)
    ext = adsk.fusion.DistanceExtentDefinition.create(L(z1 - z0))
    ei.setOneSideExtent(ext, adsk.fusion.ExtentDirections.PositiveExtentDirection, adsk.core.ValueInput.createByString('%g deg' % taper_deg))
    b = fe.add(ei).bodies.item(0)
    t = tb().copy(b); b.deleteMe(); sk.deleteMe(); pl.deleteMe()
    return t

def top_face(body, z):
    best = None
    for f in body.faces:
        if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType:
            bb = f.boundingBox
            if abs(bb.maxPoint.z - z / 10) < 1e-4 and abs(bb.minPoint.z - z / 10) < 1e-4:
                if best is None or f.area > best.area: best = f
    return best

def fillet(comp, edges, r):
    fi = comp.features.filletFeatures.createInput()
    col = adsk.core.ObjectCollection.create()
    for e in edges: col.add(e)
    fi.edgeSetInputs.addConstantRadiusEdgeSet(col, L(r), True)
    return comp.features.filletFeatures.add(fi)

XFACE = 73.4
ZCROWN, RCROWN = 22.6, 2.4

def ring_keep(mx, my):
    k = zcyl(mx, my, -2.0, ZF0, RW)
    fuse(k, cyl((mx, my, ZF0), (mx, my, ZF1), RW, RW + FLARE), zcyl(mx, my, ZF1, 16.0, RW + FLARE))
    return k

def rim_form(comp, name):
    """Outer form of the lower body: wall, flare, plate, rounded rim, flat sensor face, four throats with R2.5 lips."""
    d = outlines()[name]
    a = extrude_pts(comp, d['wall'], 0.0, ZF0)
    fuse(a, extrude_pts(comp, d['wall'], ZF0, ZF1, 45.0), extrude_pts(comp, d['rim'], ZF1, ZTOP))
    b = add(comp, a, name + '_rim')
    top = top_face(b, ZTOP)
    outer = [lp for lp in top.loops if lp.isOuter][0]
    fillet(comp, [e for e in outer.edges], 0.9)
    t = tb().copy(b); b.deleteMe()
    minus(t, box(XFACE, 130, -60, 60, -2, 40))
    minus(t, *[zcyl(m[0], m[1], -2, 20, RI) for m in MOTORS])
    b = add(comp, t, name + '_rim')
    top = top_face(b, ZTOP)
    inner = [e for lp in top.loops if not lp.isOuter for e in lp.edges]
    fillet(comp, inner, RL)
    t = tb().copy(b); b.deleteMe()
    return t

def cavity(comp, name):
    d = outlines()[name]
    c = extrude_pts(comp, d['inner'], -1.0, ZF0)
    fuse(c, extrude_pts(comp, d['inner'], ZF0, 14.3, 45.0))
    minus(c, box(XFACE - 1.2, 130, -60, 60, -3, 40))
    minus(c, *[ring_keep(m[0], m[1]) for m in MOTORS])
    return c

def crown_form(comp, name):
    d = outlines()[name]
    c = extrude_pts(comp, d['crown'], 14.3, ZCROWN, 4.0)
    minus(c, box(XFACE, 130, -60, 60, 0, 40))
    b = add(comp, c, name + '_crown')
    top = top_face(b, ZCROWN)
    outer = [lp for lp in top.loops if lp.isOuter][0]
    fillet(comp, [e for e in outer.edges], RCROWN)
    t = tb().copy(b); b.deleteMe()
    return t

# ---------------------------------------------------------------- one sculpted top surface
def sstep(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)
XT_END, XN_END = -86.5, 75.0
DOME = {
 'deck':       dict(w1=30.0, e1=2.2, w2=30.0, e2=2.2, base=15.25, peak=23.7, arm=21.3, yend=67.0, xpow=5.0),
 'quatrefoil': dict(w1=20.5, e1=2.6, w2=20.5, e2=2.6, base=15.25, peak=23.7, arm=21.2, yend=62.0, xpow=4.0),
 'spine':      dict(w1=15.6, e1=4.2, w2=14.8, e2=3.4, base=15.25, peak=23.9, arm=21.0, yend=60.0, xpow=7.0)}
def arch(s, e):
    s = min(abs(s), 1.0); return max(0.0, 1.0 - s ** e) ** 0.59
def height(name, x, y):
    q = DOME[name]; ay = abs(y); ax = abs(x)
    zc = q['peak'] - 0.55 * min(1.0, abs(x + 12.9) / 72.0) ** 2   # the back is one long shallow arc
    tail = sstep((x - XT_END) / 7.0)                              # falls to the rim behind the pack end
    nose = 1.0 - 0.16 * sstep((x - 58.0) / 17.0)
    wide = sstep((x - 41.0) / 15.0)                               # the back widens into the sensor bar
    w1 = q['w1'] + (max(q['w1'], 31.0) - q['w1']) * wide
    r1 = arch(ay / w1, q['e1'] + (5.0 - q['e1']) * wide) * tail * nose
    armz = q['arm'] + (zc - q['arm']) * (1.0 - sstep(ay / 30.0))  # the cross vault falls gently toward each arm
    r2 = arch(ax / q['w2'], q['e2']) * (1.0 - sstep((ay - 54.0) / (q['yend'] - 54.0))) * (armz - q['base']) / (zc - q['base'])
    p = q['xpow']
    return q['base'] + (zc - q['base']) * (r1 ** p + r2 ** p) ** (1.0 / p)

YS = sorted(set([round(s * v, 2) for s in (-1, 1) for v in (0, 3, 6, 9, 10.5, 12, 13.5, 15, 17, 19, 21, 23, 25, 27.5, 30, 33, 36, 40, 45, 50, 53, 55.5, 58, 61, 64, 68, 74, 82)]))
XS = [-96, -90, -87, -85, -83, -81, -79, -74, -66, -56, -46, -38, -32, -27, -23.5, -20.5, -17.5, -14.5, -11.5, -8, -4, 0, 4, 8, 11.5, 14.5, 17.5, 20.5, 23.5, 27, 32, 38, 46, 54, 60, 66, 71, 75, 79, 84]

def dome_solid(comp, name, zb=13.0):
    H = json.load(open(HERE + 'heights.json'))
    XS, YS, G = H['XS'], H['YS'], H[name]
    li = comp.features.loftFeatures.createInput(NEWB)
    sks, pls = [], []
    for i, x in enumerate(XS):
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(comp.yZConstructionPlane, L(x))
        pl = comp.constructionPlanes.add(pi)
        if abs(pl.geometry.origin.x - x / 10) > 1e-6:
            pl.deleteMe(); pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.yZConstructionPlane, L(-x)); pl = comp.constructionPlanes.add(pi)
        sk = comp.sketches.add(pl); sk.isComputeDeferred = True
        col = adsk.core.ObjectCollection.create()
        for j, y in enumerate(YS): col.add(sk.modelToSketchSpace(P(x, y, G[i][j])))
        sp = sk.sketchCurves.sketchFittedSplines.add(col)
        a = sk.modelToSketchSpace(P(x, YS[0], zb)); b = sk.modelToSketchSpace(P(x, YS[-1], zb))
        ln = sk.sketchCurves.sketchLines
        ln.addByTwoPoints(sp.startSketchPoint, a); ln.addByTwoPoints(a, b); ln.addByTwoPoints(b, sp.endSketchPoint)
        sk.isComputeDeferred = False
        li.loftSections.add(sk.profiles.item(0)); sks.append(sk); pls.append(pl)
    li.isSolid = True
    bd = comp.features.loftFeatures.add(li).bodies.item(0)
    t = tb().copy(bd); bd.deleteMe()
    for s in sks: s.deleteMe()
    for q in pls: q.deleteMe()
    return t

def cap_form(comp, name, edge_r=1.0):
    """Outer solid of the one-piece cap: the sculpted surface inside the star outline, its edge rolled."""
    d = outlines()[name]
    dome = dome_solid(comp, name)
    prism = extrude_pts(comp, d['star'], 14.3, 40.0)
    common(dome, prism)
    b = add(comp, dome, name + '_cap_outer')
    edges = []
    for e in b.edges:
        bb = e.boundingBox
        if bb.maxPoint.z > 1.44 + 1e-3 or bb.minPoint.z > 1.44 + 1e-3:   # every edge above the flat underside
            if not (abs(bb.maxPoint.z - bb.minPoint.z) > 0.2 and e.geometry.curveType == adsk.core.Curve3DTypes.Line3DCurveType):
                edges.append(e)
    return b, edges
