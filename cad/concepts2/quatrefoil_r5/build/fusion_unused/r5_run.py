# Quatrefoil r5: staged Fusion run. The r3 master solids (quatrefoil_r3.f3d) go into an own document; only the spoke roots change.
# Fillets (r5, approved): R 1.5 where each spoke side meets the hub rim (z 0 to 1.6), R 1.0 where it meets the hub top (z 1.6, kept at
# r 6.95 and above), R 1.5 where the spoke meets the duct wall (r 26.25). No fillet on the spoke end face: the spoke ends at r 6.95 and
# the motor bell is r 6.75, so the gap is 0.20 mm (CAD) and any radius there would bear under the motor base.
# Tray: r4 tray (quatrefoil_r4_tray.step). Range module: the Pololu 3417 solids of quatrefoil_r4/build/r4_pololu.py in place of the r3 block.
# Stages, one per call, state kept as bodies in the own document, results in r5_fusion.json.partial, log in r5_log.txt:
#   build     own document, r3 import, r4 tray, Pololu solids, component layout as r3 stage_asm
#   probe h   spoke-root edges of hub h, listed
#   rim | top | duct   one fillet set each
#   cadcheck  r5 minus r3 and r3 minus r5, clearances to motors, prop sweep, tray, cap, bought parts
#   pics v    before and after pictures, v = top or iso
#   export    f3d, assembly STEP, frame STEP and STL, body masses and centres
#   cfd1..cfd4  construction fields, then the assembled CFD STL (r5_build.stage_cfd with the root fillet lumps)
#   close     close the own document unsaved
import adsk.core, adsk.fusion, math, json, traceback, time, os
ROOT = '/Users/paing/Documents/pursuit_drone/'
R3 = ROOT + 'cad/concepts2/quatrefoil_r3/'; R4 = ROOT + 'cad/concepts2/quatrefoil_r4/'; OUT = ROOT + 'cad/concepts2/quatrefoil_r5/'; HERE = OUT + 'build/'
F3D_R3 = R3 + 'quatrefoil_r3.f3d'; TRAY_R4 = R4 + 'quatrefoil_r4_tray.step'
LOG = HERE + 'r5_log.txt'; RES = HERE + 'r5_fusion.json'; PIC = OUT + 'pictures/quatrefoil_r5_spoke_root_'
TAG = 'quatrefoil_r5'; NAME = 'quatrefoil_r5'
S_ = 114.0 / 2 / math.sqrt(2)
MOTORS = [(S_, S_, 45.0), (-S_, S_, 135.0), (-S_, -S_, 225.0), (S_, -S_, 315.0)]
R_RIM, R_TOP, R_DUCT = 1.5, 1.0, 1.5
HUB_R, HUB_Z, SPOKE_R0, RI, RP, ZPROP, MOTOR_R = 7.05, 1.6, 6.95, 26.25, 25.4, 11.6, 6.75
PRINTED = ('shell', 'cap', 'tray', 'adapter', 'tail_pin', 'xiao_retainer')

app = adsk.core.Application.get(); tb = adsk.fusion.TemporaryBRepManager.get()
P = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10); V = adsk.core.Vector3D.create
UNI, DIF, INT = adsk.fusion.BooleanTypes.UnionBooleanType, adsk.fusion.BooleanTypes.DifferenceBooleanType, adsk.fusion.BooleanTypes.IntersectionBooleanType


def log(*a): open(LOG, 'a').write(time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a) + '\n')
def load():
    try: return json.load(open(RES + '.partial'))
    except Exception: return {}
def save(R): json.dump(R, open(RES + '.partial', 'w'), indent=1)
def box(x0, x1, y0, y1, z0, z1):
    return tb.createBox(adsk.core.OrientedBoundingBox3D.create(P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), V(1, 0, 0), V(0, 1, 0), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10))
def cyl(a, b, r): return tb.createCylinderOrCone(P(*a), r / 10, P(*b), r / 10)
def op(a, b, k):
    if not tb.booleanOperation(a, b, k): raise RuntimeError('boolean failed')
    return a
def fuse(a, *o):
    for b in o: op(a, b, UNI)
    return a
def minus(a, *o):
    for b in o: op(a, b, DIF)
    return a
def vol(t): return t.volume * 1000 if t is not None else 0.0
def bbx(b):
    q = b.boundingBox; return [round(v * 10, 3) for v in (q.minPoint.x, q.minPoint.y, q.minPoint.z, q.maxPoint.x, q.maxPoint.y, q.maxPoint.z)]
def inter(a, b):
    x = tb.copy(a); y = tb.copy(b)
    try:
        return vol(x) if tb.booleanOperation(x, y, INT) else 0.0
    except Exception:
        return -1.0


def own_doc():
    for i in range(app.documents.count):
        d = app.documents.item(i); p = d.products.itemByProductType('DesignProductType')
        if not p: continue
        a = adsk.fusion.Design.cast(p).attributes.itemByName('pursuit2', 'design')
        if a and a.value == TAG: return d
    return None
def activate_own():
    doc = own_doc()
    if doc is None: raise RuntimeError('own document not found')
    if app.activeDocument is None or app.activeDocument.name != doc.name: doc.activate()
    if app.activeDocument.name != doc.name: raise RuntimeError('own document not active')
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    if des.attributes.itemByName('pursuit2', 'design').value != TAG: raise RuntimeError('wrong document')
    return doc, des, des.rootComponent
def rb(root, n): return root.bRepBodies.itemByName(n)
def put(root, t, nm, show=True):
    b = root.bRepBodies.add(t); b.name = nm; b.isLightBulbOn = show; return b


# ---------------------------------------------------------------- Pololu 3417 solids, copied from quatrefoil_r4/build/r4_pololu.py stage_build
MIL = 0.0254
XB, YS, ZS = 71.25, -10.2, 8.4
W_, L_, T_ = 500 * MIL, 700 * MIL, 40 * MIL
US, VS = 301 * MIL, 348 * MIL
HOLES = [(400 * MIL, 100 * MIL), (400 * MIL, 600 * MIL)]; HOLE_R = 43 * MIL
PINS = {n: (50 * MIL, (50 + 100 * k) * MIL) for k, n in enumerate(('INT', 'LPn', 'SCL', 'SDA', 'GND', 'VIN', 'VDD'))}; PINS['I2C_RST'] = (150 * MIL, 50 * MIL)
PART_H = 1.6; CHIP = (1.5, 3.2, 1.5); WIRE_R4 = 0.30; KEEP = 0.40
PADS = {'GND': (14.0, -14.15), 'VIN': (14.0, -16.15), 'SDA': (14.0, -18.15), 'SCL': (14.0, -20.15)}
RING = (63.2, -9.4, 7.6)
RING_OFF = {'VIN': (.33, .33), 'GND': (.33, -.33), 'SDA': (-.33, .33), 'SCL': (-.33, -.33)}
def p2f(u, v): return YS + v - VS, ZS + US - u
def pololu_solids():
    y0, y1 = YS - VS, YS + L_ - VS; z0, z1 = ZS + US - W_, ZS + US; xf = XB + T_; out = {}
    pcb = box(XB, xf, y0, y1, z0, z1)
    for u, v in HOLES:
        y, z = p2f(u, v); minus(pcb, cyl((XB - 1, y, z), (xf + 1, y, z), HOLE_R))
    for n, (u, v) in PINS.items():
        y, z = p2f(u, v); minus(pcb, cyl((XB - 1, y, z), (xf + 1, y, z), 20 * MIL))
    out['module_pcb'] = pcb
    out['module_sensor'] = box(xf, xf + CHIP[2], YS - CHIP[0], YS + CHIP[0], ZS - CHIP[1], ZS + CHIP[1])
    vp0, vp1 = 0.9, L_ - 0.9
    parts = box(xf, xf + PART_H, YS + vp0 - VS, YS + vp1 - VS, z0, ZS + US - 2.3)
    minus(parts, box(xf - .1, xf + 2, YS - CHIP[0] - KEEP, YS + CHIP[0] + KEEP, ZS - CHIP[1] - KEEP, ZS + CHIP[1] + KEEP))
    for u, v in HOLES:
        y, z = p2f(u, v); minus(parts, cyl((xf - 1, y, z), (xf + 3, y, z), 2.05))
    out['module_parts'] = parts
    sy, sz = p2f(*HOLES[0])
    out['m2_screw'] = fuse(cyl((xf + .005, sy, sz), (xf + 2.0, sy, sz), 1.9), cyl((XB - 3.98, sy, sz), (xf + .01, sy, sz), .79))
    L = {}
    for n, (px, py) in PADS.items():
        u, v = PINS[n]; y, z = p2f(u, v); dy, dz = RING_OFF[n]
        L[n] = [(px, py, 3.9), (px + .1, py, 5.5), (16.2, -14.2, RING[2]), (17.6, RING[1], RING[2]), (19.0, RING[1], RING[2]), (RING[0], RING[1] + dy, RING[2] + dz), (69.8, y, z), (xf, y, z)]
    for n, q in L.items():
        w = None
        for a, b in zip(q[5:-1], q[6:]):
            u_ = cyl(a, b, WIRE_R4); w = u_ if w is None else fuse(w, u_)
        fuse(w, tb.createSphere(P(*q[6]), WIRE_R4 / 10)); out['wire_' + n] = w
    trunk = None; q = L['SCL'][:5] + [RING]
    for a, b in zip(q[:-1], q[1:]):
        u_ = cyl(a, b, .85); trunk = u_ if trunk is None else fuse(trunk, u_)
    out['range_lead_trunk'] = trunk
    return out


# ---------------------------------------------------------------- build
def stage_build():
    t0 = time.time(); R = {'run': 1, 'date': time.strftime('%Y-%m-%d')}
    if own_doc() is not None: raise RuntimeError('own document already open')
    prev = app.activeDocument; R['docs_before'] = [app.documents.item(i).name for i in range(app.documents.count)]
    R['prev_doc'] = prev.name if prev is not None else None
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')); des.designType = adsk.fusion.DesignTypes.DirectDesignType
    des.attributes.add('pursuit2', 'design', TAG)
    doc, des, root = activate_own()
    im = app.importManager; o_ = im.createFusionArchiveImportOptions(F3D_R3); o_.isViewFit = False; im.importToTarget(o_, root)
    log('build: r3 imported s', round(time.time() - t0, 1))
    top, comps = {}, {}
    for b in root.bRepBodies: top.setdefault(b.name, tb.copy(b))
    for o in root.allOccurrences:
        cn = o.component.name
        if not cn.startswith('asm_'): continue
        for b in o.bRepBodies: comps.setdefault(cn, {}).setdefault(b.name, tb.copy(b))
    if not top:                                                 # the f3d came in as one occurrence: its root bodies are the printed parts
        for o in root.occurrences:
            for b in o.bRepBodies: top.setdefault(b.name, tb.copy(b))
    R['r3_root_bodies'] = sorted(top); R['r3_components'] = {k: sorted(v) for k, v in comps.items()}
    for i in range(root.occurrences.count - 1, -1, -1): root.occurrences.item(i).deleteMe()
    for i in range(root.bRepBodies.count - 1, -1, -1): root.bRepBodies.item(i).deleteMe()
    # r4 tray from its STEP
    h = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); o2 = im.createSTEPImportOptions(TRAY_R4); o2.isViewFit = False; im.importToTarget(o2, h.component)
    tr = [b for b in h.component.bRepBodies] + [b for q in h.component.allOccurrences for b in q.bRepBodies]
    if len(tr) != 1: raise RuntimeError('r4 tray STEP gave %d bodies' % len(tr))
    tray4 = tb.copy(tr[0]); h.deleteMe()
    R['r3_tray_mm3'] = round(vol(top['tray']), 3); R['r4_tray_mm3'] = round(vol(tray4), 3)
    for k in PRINTED:
        put(root, tray4 if k == 'tray' else tb.copy(top[k]), k)
    put(root, tb.copy(top['shell']), 'ref_shell_r3', False)
    m = adsk.core.Matrix3D.create()
    for cn, bs in comps.items():
        if cn in ('asm_range', 'asm_range_lead'): continue          # the r3 range block and lead; the r4 tray carries the Pololu 3417
        o = root.occurrences.addNewComponent(m); o.component.name = cn
        for bn, t in bs.items():
            b = o.component.bRepBodies.add(t); b.name = bn
    po = pololu_solids()
    o = root.occurrences.addNewComponent(m); o.component.name = 'asm_range_pololu3417'
    for bn in ('module_pcb', 'module_sensor', 'module_parts', 'm2_screw'):
        b = o.component.bRepBodies.add(po[bn]); b.name = bn
    o = root.occurrences.addNewComponent(m); o.component.name = 'asm_range_lead_pololu'
    for bn in ('wire_GND', 'wire_VIN', 'wire_SDA', 'wire_SCL', 'range_lead_trunk'):
        b = o.component.bRepBodies.add(po[bn]); b.name = bn
    root.isOriginFolderLightBulbOn = False; root.isConstructionFolderLightBulbOn = False
    R['shell_r3'] = dict(volume_mm3=round(vol(top['shell']), 3), faces=rb(root, 'shell').faces.count, edges=rb(root, 'shell').edges.count, lumps=rb(root, 'shell').shells.count)
    R['components'] = [root.occurrences.item(i).component.name for i in range(root.occurrences.count)]
    save(R); log('build done: root bodies', [b.name for b in root.bRepBodies], 'components', root.occurrences.count, 'shell', R['shell_r3'], 's', round(time.time() - t0, 1))


# ---------------------------------------------------------------- spoke-root edges
ST = adsk.core.SurfaceTypes
def samples(e, n=5):
    ev = e.evaluator; ok, a, b = ev.getParameterExtents(); out = []
    for i in range(n):
        ok, p = ev.getPointAtParameter(a + (b - a) * i / (n - 1)); out.append((p.x * 10, p.y * 10, p.z * 10))
    return out
def face_kind(f, m):
    g = f.geometry; t = g.surfaceType
    if t == ST.PlaneSurfaceType:
        n = g.normal
        if abs(n.z) > 0.999: return 'zplane%.2f' % (g.origin.z * 10)
        return 'vplane'
    if t == ST.CylinderSurfaceType:
        o = g.origin; return 'cyl%.2f@%.1f,%.1f' % (g.radius * 10, o.x * 10, o.y * 10)
    return 'nurbs' if t == ST.NurbsSurfaceType else str(t)
def near_hub(e, m, lo, hi, zmax):
    bb = e.boundingBox; cx, cy = m[0] / 10, m[1] / 10
    if bb.minPoint.z * 10 > zmax: return False
    dx = max(bb.minPoint.x - cx, 0, cx - bb.maxPoint.x); dy = max(bb.minPoint.y - cy, 0, cy - bb.maxPoint.y)
    return math.hypot(dx, dy) * 10 < hi
def classify(e, m):
    """'rim', 'top', 'duct' or None for one edge of the shell, from its faces and sample points about motor m."""
    if e.faces.count != 2: return None
    ks = sorted(face_kind(f, m) for f in e.faces)
    if 'nurbs' not in ks: return None
    other = [k for k in ks if k != 'nurbs']
    if len(other) != 1: return None
    o = other[0]; sp = samples(e); r = [math.hypot(p[0] - m[0], p[1] - m[1]) for p in sp]; z = [p[2] for p in sp]
    if o.startswith('cyl7.05') and max(z) <= HUB_Z + 0.01 and min(r) > 6.9 and max(r) < 7.2: return 'rim'
    if o.startswith('zplane1.60') and min(r) >= SPOKE_R0 - 0.01 and max(r) < 10.0: return 'top'
    if o.startswith('cyl26.25') and max(z) < 6.0 and min(r) > 26.0 and max(r) < 26.5: return 'duct'
    return None

def stage_probe(h=2):
    t0 = time.time(); doc, des, root = activate_own(); m = MOTORS[h - 1]; sh = rb(root, 'shell'); rows = []
    for e in sh.edges:
        if not near_hub(e, m, 0, 27.5, 6.0): continue
        fk = sorted(face_kind(f, m) for f in e.faces)
        if 'nurbs' not in fk: continue
        sp = samples(e, 3); r = [round(math.hypot(p[0] - m[0], p[1] - m[1]), 3) for p in sp]; z = [round(p[2], 3) for p in sp]
        rows.append((classify(e, m), round(e.length * 10, 3), fk, r, z))
    R = load(); R['probe_hub%d' % h] = rows; save(R)
    log('probe hub', h, 'edges on spoke faces', len(rows), 'by class', {k: sum(1 for q in rows if q[0] == k) for k in ('rim', 'top', 'duct', None)}, 's', round(time.time() - t0, 1))
    for q in rows: log('   ', q)


def fillet_set(root, kind, r):
    sh = rb(root, 'shell'); col = adsk.core.ObjectCollection.create(); n = {}
    for i, m in enumerate(MOTORS):
        for e in sh.edges:
            if not near_hub(e, m, 0, 27.5, 6.0): continue
            if classify(e, m) == kind: col.add(e); n[i + 1] = n.get(i + 1, 0) + 1
    fi = root.features.filletFeatures.createInput(); fi.edgeSetInputs.addConstantRadiusEdgeSet(col, adsk.core.ValueInput.createByReal(r / 10), True)
    fi.isRollingBallCorner = True
    root.features.filletFeatures.add(fi)
    return n

def stage_fillet(kind):
    t0 = time.time(); doc, des, root = activate_own(); R = load(); sh = rb(root, 'shell'); v0 = vol(sh)
    r = {'rim': R_RIM, 'top': R_TOP, 'duct': R_DUCT}[kind]
    n = fillet_set(root, kind, r); sh = rb(root, 'shell')
    R.setdefault('fillets', {})[kind] = dict(radius_mm=r, edges_per_hub=n, added_mm3=round(vol(sh) - v0, 4), faces=sh.faces.count, lumps=sh.shells.count)
    save(R); log('fillet', kind, R['fillets'][kind], 's', round(time.time() - t0, 1))


# ---------------------------------------------------------------- CAD checks
def stage_cadcheck():
    t0 = time.time(); doc, des, root = activate_own(); R = load(); s5, s3 = rb(root, 'shell'), rb(root, 'ref_shell_r3')
    add_ = tb.copy(s5); op(add_, tb.copy(s3), DIF); rem = tb.copy(s3); op(rem, tb.copy(s5), DIF)
    C = dict(shell_r5_mm3=round(vol(s5), 3), shell_r3_mm3=round(vol(s3), 3), added_mm3=round(vol(add_), 4), removed_mm3=round(vol(rem), 5), added_g=round(vol(add_) * 1.24e-3, 4))
    lumps = []
    for sh_ in add_.shells:
        q = sh_.boundingBox; c = ((q.minPoint.x + q.maxPoint.x) * 5, (q.minPoint.y + q.maxPoint.y) * 5)
        hub = min(range(4), key=lambda i: math.hypot(c[0] - MOTORS[i][0], c[1] - MOTORS[i][1]))
        lumps.append(dict(hub=hub + 1, r_centre=round(math.hypot(c[0] - MOTORS[hub][0], c[1] - MOTORS[hub][1]), 2), zmin=round(q.minPoint.z * 10, 3), zmax=round(q.maxPoint.z * 10, 3)))
    C['added_lumps'] = len(lumps); C['added_zmax'] = max(q['zmax'] for q in lumps); C['added_zmin'] = min(q['zmin'] for q in lumps)
    C['lumps_by_hub'] = {h: sorted([q['r_centre'] for q in lumps if q['hub'] == h]) for h in (1, 2, 3, 4)}
    # keep-outs: motor bell and seat (r 6.75 above z 1.6), 0.2 mm ring kept free round it, prop sweep (r 25.4, z 10.8 to 14.3), throat above z 7.5
    K = {}
    for i, m in enumerate(MOTORS):
        K['motor_bell_%d' % (i + 1)] = cyl((m[0], m[1], HUB_Z), (m[0], m[1], 10.8), MOTOR_R)
        K['motor_gap_ring_%d' % (i + 1)] = cyl((m[0], m[1], HUB_Z + 0.001), (m[0], m[1], 10.8), SPOKE_R0 - 0.005)
        K['prop_sweep_%d' % (i + 1)] = cyl((m[0], m[1], 10.8), (m[0], m[1], 14.3), RP)
        ring = cyl((m[0], m[1], 7.5), (m[0], m[1], 14.3), RI + 0.5); op(ring, cyl((m[0], m[1], 7.0), (m[0], m[1], 15.0), RI - 0.5), DIF); K['throat_wall_z7p5_up_%d' % (i + 1)] = ring
    C['added_vs_keepouts_mm3'] = {k: round(inter(add_, v), 5) for k, v in K.items()}
    oth = {b.name: b for b in root.bRepBodies if b.name in ('cap', 'tray', 'adapter', 'tail_pin', 'xiao_retainer')}
    for o in root.occurrences:
        for b in o.bRepBodies: oth[o.component.name + '/' + b.name] = b
    cl = {}
    for k, b in oth.items():
        v5 = inter(s5, tb.copy(b)) if True else 0
        if v5 > 0.005 or v5 < 0:
            cl[k] = dict(r5=round(v5, 4), r3=round(inter(s3, tb.copy(b)), 4))
    C['shell_clash_mm3_over_0p005'] = cl
    mm = app.measureManager; C['min_dist_added_to'] = {}
    t_ = put(root, add_, 'tmp_added', False)
    for i, m in enumerate(MOTORS):
        mo = [b for o in root.occurrences if o.component.name == 'asm_motor_%d' % (i + 1) for b in o.bRepBodies]
        if mo: C['min_dist_added_to']['motor_%d' % (i + 1)] = round(mm.measureMinimumDistance(t_, mo[0]).value * 10, 3)
    tray = rb(root, 'tray'); C['min_dist_added_to']['tray'] = round(mm.measureMinimumDistance(t_, tray).value * 10, 3)
    t_.name = 'roots_added'
    R['cadcheck'] = C; save(R); log('cadcheck', json.dumps(C), 's', round(time.time() - t0, 1))


# ---------------------------------------------------------------- pictures
def stage_pics(view):
    t0 = time.time(); doc, des, root = activate_own()
    lib = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count) if 'Appearance' in app.materialLibraries.item(i).name][0]
    def look(n, rgb):
        a = des.appearances.itemByName(n) or des.appearances.addByCopy(lib.appearances.itemByName('Plastic - Matte (Gray)'), n)
        a.appearanceProperties.itemById('opaque_albedo').value = adsk.core.Color.create(*rgb, 255); return a
    G_, O_ = look('r5 body', (150, 153, 158)), look('r5 fillet', (225, 130, 40))
    m = MOTORS[1]; q = math.radians(m[2] + 180); u = (math.cos(q), math.sin(q))     # hub 2, its tall spoke: the FE hot spot
    if view == 'top':
        cut = cyl((m[0], m[1], -1), (m[0], m[1], 7.0), 10.5)
        eye, tgt, up, ext = (m[0], m[1], 60), (m[0], m[1], 0), (u[0], u[1], 0), 2.3
    else:
        c = (m[0] + u[0] * 9.0, m[1] + u[1] * 9.0)
        cut = cyl((m[0], m[1], -1), (m[0], m[1], 7.0), 13.0); op(cut, box(c[0] - 40, c[0] + 40, c[1] - 40, c[1] + 40, -1, 7), INT)
        d = (-u[1] * 0.75 - u[0] * 0.25, u[0] * 0.75 - u[1] * 0.25, 0.62); n_ = math.sqrt(sum(x * x for x in d))
        rt = (m[0] + u[0] * 7.6, m[1] + u[1] * 7.6, 1.6)
        eye, tgt, up, ext = (rt[0] + 60 * d[0] / n_, rt[1] + 60 * d[1] / n_, rt[2] + 60 * d[2] / n_), rt, (0, 0, 1), 1.25
    hidden = [b for b in root.bRepBodies if b.isLightBulbOn]
    for b in hidden: b.isLightBulbOn = False
    occ_vis = [(o, o.isLightBulbOn) for o in root.occurrences]
    for o, _ in occ_vis: o.isLightBulbOn = False
    add_ = rb(root, 'roots_added')
    for state in ('before', 'after'):
        made = []
        c3 = tb.copy(rb(root, 'ref_shell_r3')); op(c3, tb.copy(cut), INT); b = put(root, c3, 'v_r3'); b.appearance = G_; made.append(b)
        if state == 'after':
            ca = tb.copy(add_); op(ca, tb.copy(cut), INT); b = put(root, ca, 'v_added'); b.appearance = O_; made.append(b)
        if app.activeDocument.name != doc.name: raise RuntimeError('own document not active')
        vp = app.activeViewport; cam = vp.camera; cam.isSmoothTransition = False; cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType; cam.isFitView = False
        cam.target = P(*tgt); cam.eye = P(*eye); cam.upVector = V(*up); cam.viewExtents = ext; vp.camera = cam; vp.refresh(); app.userInterface.activeSelections.clear()
        o2 = adsk.core.SaveImageFileOptions.create(PIC + view + '_' + state + '.png'); o2.width, o2.height, o2.isAntiAliased, o2.isBackgroundTransparent = 1800, 1200, True, False
        log('image', view, state, vp.saveAsImageFileWithOptions(o2))
        for b in made: b.deleteMe()
    for b in hidden: b.isLightBulbOn = True
    for o, v in occ_vis: o.isLightBulbOn = v
    log('pictures', view, 's', round(time.time() - t0, 1))


# ---------------------------------------------------------------- export
def write_stl(em, b, path):
    o = em.createSTLExportOptions(b, path); o.isBinaryFormat = True; o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh; return bool(em.execute(o))

def stage_export():
    t0 = time.time(); doc, des, root = activate_own(); R = load(); em = des.exportManager; X = {}
    ref = tb.copy(rb(root, 'ref_shell_r3')); add_ = tb.copy(rb(root, 'roots_added'))
    rb(root, 'ref_shell_r3').deleteMe(); rb(root, 'roots_added').deleteMe()            # not part of the design files
    for b in root.bRepBodies: b.isLightBulbOn = True
    X['frame_stl'] = write_stl(em, rb(root, 'shell'), OUT + NAME + '_frame.stl')
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = NAME + '_frame'
    b = occ.component.bRepBodies.add(tb.copy(rb(root, 'shell'))); b.name = 'shell'
    X['frame_step'] = bool(em.execute(em.createSTEPExportOptions(OUT + NAME + '_frame.step', occ.component))); occ.deleteMe()
    X['assembly_step'] = bool(em.execute(em.createSTEPExportOptions(OUT + NAME + '_assembly.step', root)))
    X['f3d'] = bool(em.execute(em.createFusionArchiveExportOptions(OUT + NAME + '.f3d')))
    g = {k: round(rb(root, k).volume * 1.24, 3) for k in PRINTED}; c = {}
    for k in PRINTED:
        p = rb(root, k).physicalProperties.centerOfMass; c[k] = [round(p.x * 10, 3), round(p.y * 10, 3), round(p.z * 10, 3)]
    json.dump({'g': g, 'com': c}, open(HERE + 'body_mass.json', 'w'))
    put(root, ref, 'ref_shell_r3', False); put(root, add_, 'roots_added', False)        # kept for the cfd stage, the f3d is written
    R['exports'] = X; R['body_mass'] = {'g': g, 'com': c}; save(R); log('export', X, g, 's', round(time.time() - t0, 1))


# ---------------------------------------------------------------- assembled CFD geometry, through r5_build.py
def build_ns():
    ns = {'__name__': 'r5_build_ns'}
    exec(open(HERE + 'r5_lib.py').read(), ns); exec(open(HERE + 'r5_build.py').read(), ns)
    ns['clear'] = lambda comp: None                                  # stage_form must not empty the design
    return ns

def stage_cfd(step):
    t0 = time.time(); doc, des, root = activate_own(); ns = build_ns()
    f = {1: 'stage_form', 2: 'stage_inlets', 3: 'stage_fields', 4: 'stage_cfd'}[step]
    ns[f](); activate_own()
    log('cfd step', step, f, 'bodies', [b.name for b in root.bRepBodies], 's', round(time.time() - t0, 1))

def stage_cfdclean():
    doc, des, root = activate_own()
    for n in ('form', 'f_skin', 'f_seat', 'cfd_tmp'):
        b = rb(root, n)
        if b: b.deleteMe()
    log('cfd construction bodies dropped, root bodies', [b.name for b in root.bRepBodies])


def stage_close():
    doc = own_doc(); R = load()
    if doc is not None: doc.close(False)
    prev = R.get('prev_doc')
    for i in range(app.documents.count):
        if prev and app.documents.item(i).name == prev: app.documents.item(i).activate()
    log('DONE docs', [(app.documents.item(i).name, app.documents.item(i).isModified) for i in range(app.documents.count)])
    json.dump(R, open(RES, 'w'), indent=1)


def stage(name, *a):
    try:
        log('START', name, a)
        {'build': stage_build, 'probe': stage_probe, 'fillet': stage_fillet, 'cadcheck': stage_cadcheck, 'pics': stage_pics, 'export': stage_export,
         'cfd': stage_cfd, 'cfdclean': stage_cfdclean, 'close': stage_close}[name](*a)
        log('END', name, a)
    except Exception:
        log('FAILED', name, a, traceback.format_exc()[-1500:]); raise
