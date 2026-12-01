# Quatrefoil r4 fit study: Pololu 3417 (VL53L5CX carrier) in the r3 nose. Frame and cap are the r3 solids, untouched; only the tray's range mount changes.
# Board data from Pololu's dimension diagram 0J1873 and drill guide 0J1997 (mil): 500 x 700, 40 thick, sensor centre 301 from the pin edge and 348 from the INT end,
# holes dia 86 at (400, 100) and (400, 600), pins at (50, 50 + 100 k) and I2C_RST at (150, 50), tallest top part 61.
# Placement: top face forward, pin row up, sensor on the r3 bore axis. mm; x forward, y left, z up.
#
# Run 3 (29 Nov): the same geometry and checks as run 2, split into stages so that no single Fusion call runs long:
#   build   own document, r3 import, every solid of the study; state kept as bodies in that document
#   tilt d  camera and adapter at d deg, interference of the new parts (one call per tilt)
#   full    whole assembly at the r3 camera tilt (10 deg), then the install sweep
#   export  tray STL and STEP, the drawing STEPs of the printed parts, the f3d, results json
#   close   close the own document unsaved
# The +0.3 mm tolerance check is the two board-limit solids: check_board_max_edges (board grown 0.3 on every edge) and
# check_board_at_hook_entry (board 0.6 towards -y, as it enters the hook); the toleranced field adds 0.19 slop to the sensor outline.
import adsk.core, adsk.fusion, math, json, traceback, time, os
ROOT = '/Users/paing/Documents/pursuit_drone/'
F3D = ROOT + 'cad/concepts2/quatrefoil_r3/quatrefoil_r3.f3d'
OUT = ROOT + 'cad/concepts2/quatrefoil_r4/'
LOG = OUT + 'build/pololu_log.txt'; RES = OUT + 'build/pololu_fusion.json'
PIC = OUT + 'build/quatrefoil_r4_pololu_fit_'
DWG_STEP = ROOT + 'cad/concepts2/quatrefoil_r3/drawings/model/'
TAG = 'quatrefoil_r4_pololu'
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0
MIL = 0.0254
XB, YS, ZS = 71.25, -10.2, 8.4                 # board back face; sensor centre on the bore axis
W_, L_, T_ = 500 * MIL, 700 * MIL, 40 * MIL
US, VS = 301 * MIL, 348 * MIL
HOLES = [(400 * MIL, 100 * MIL), (400 * MIL, 600 * MIL)]; HOLE_R = 43 * MIL
PINS = {n: (50 * MIL, (50 + 100 * k) * MIL) for k, n in enumerate(('INT', 'LPn', 'SCL', 'SDA', 'GND', 'VIN', 'VDD'))}; PINS['I2C_RST'] = (150 * MIL, 50 * MIL)
PART_H = 1.6                                   # drawing, profile view
CHIP = (1.5, 3.2, 1.5)                         # half width on y, half length on z, height (ST package 6.4 x 3.0 x 1.5)
WIRE_R = 0.30                                  # 30 AWG, 0.6 mm outside (est)
PADS = {'GND': (14.0, -14.15), 'VIN': (14.0, -16.15), 'SDA': (14.0, -18.15), 'SCL': (14.0, -20.15)}   # WP11 to WP14, release d; the pad named 3V3 feeds VIN
RING = (63.2, -9.4, 7.6)
RING_OFF = {'VIN': (.33, .33), 'GND': (.33, -.33), 'SDA': (-.33, .33), 'SCL': (-.33, -.33)}
TILTS = (0, 5, 10, 15, 20)
KEEP = 0.40                                    # no drawn part lies this close to the sensor outline (Pololu top view, nearest about 0.5)
NEW = ('lead', 'field', 'module', 'tray_r4', 'check')
STUDY = ('shell', 'cap', 'flow')               # r3 parts the tilt checks run against, besides camera and adapter
PRINTED = {'shell': 'frame', 'cap': 'cap', 'adapter0': 'camera_adapter', 'tail_pin': 'tail_pin', 'xiao_retainer': 'xiao_retainer'}
def b2f(u, v): return YS + v - VS, ZS + US - u
def log(*a):
    open(LOG, 'a').write(' '.join(str(x) for x in a) + '\n')
def load():
    try: return json.load(open(RES + '.partial'))
    except Exception: return {}
def save(R): json.dump(R, open(RES + '.partial', 'w'), indent=1)

app = adsk.core.Application.get(); tb = adsk.fusion.TemporaryBRepManager.get()
P = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10); V = adsk.core.Vector3D.create
UNI, DIF, INT = adsk.fusion.BooleanTypes.UnionBooleanType, adsk.fusion.BooleanTypes.DifferenceBooleanType, adsk.fusion.BooleanTypes.IntersectionBooleanType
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
def tilt(t, deg):
    c = tb.copy(t); m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(-deg), V(0, 1, 0), P(XCAM + PIVOT, CAM_Y, ZCAM)); tb.transform(c, m); return c
def frustum(x0, x1, hy, hz):
    """Every ray of a 45 x 45 deg field leaving a hy x hz rectangle: the rectangle grows by tan(22.5 deg) per mm on each axis."""
    s = math.tan(math.radians(22.5)); f = box(x0, x1, YS - 25, YS + 25, ZS - 25, ZS + 25); nn = math.hypot(1, s); H = 60.0
    for sg in (-1, 1):
        d = V(1 / nn, sg * s / nn, 0); n = V(-s / nn, sg / nn, 0)
        c = P(x0 + n.x * H / 2, YS + sg * hy + n.y * H / 2, ZS)
        minus(f, tb.createBox(adsk.core.OrientedBoundingBox3D.create(c, d, n, 30.0, H / 10, 20.0)))
        d = V(1 / nn, 0, sg * s / nn); n = V(-s / nn, 0, sg / nn)
        c = P(x0 + n.x * H / 2, YS, ZS + sg * hz + n.z * H / 2)
        minus(f, tb.createBox(adsk.core.OrientedBoundingBox3D.create(c, d, n, 30.0, H / 10, 20.0)))
    return f
def group(n):
    if n.startswith('wire_') or n == 'range_lead_trunk': return 'lead'
    if n.startswith('field'): return 'field'
    if n.startswith('check_board'): return 'check'
    if n in ('module_pcb', 'module_sensor', 'module_parts', 'm2_screw'): return 'module'
    return n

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
def bodies(root): return {b.name: b for b in root.bRepBodies}
def put(root, t, nm, show=True):
    b = root.bRepBodies.add(t); b.name = nm; b.isLightBulbOn = show; return b

def clash(des, ents):
    c = adsk.core.ObjectCollection.create()
    for b in ents: c.add(b)
    inp = des.createInterferenceInput(c); inp.areCoincidentFacesIncluded = False; res = des.analyzeInterference(inp); out, excl = [], []
    for i in range(res.count):
        r = res.item(i); a, b = r.entityOne.name, r.entityTwo.name; ga, gb = group(a), group(b); v = round(r.interferenceBody.volume * 1000, 4)
        if ga == gb or not (ga in NEW or gb in NEW): continue          # pairs inside one group, and r3 parts against each other, are not this check
        if {ga, gb} in ({'check', 'module'}, {'check', 'lead'}, {'check', 'field'}):
            excl.append((a, b, v, 'board-limit solid stands in for the board')); continue
        if 'field_45x45_with_tolerance' in (a, b) and 'module' in (ga, gb):
            excl.append((a, b, v, 'sensor and the parts round it shift together on the board')); continue
        out.append((a, b, v))
    return out, excl

def stage_build():
    t0 = time.time(); R = {'run': 3, 'date': '2026-11-29'}
    if own_doc() is not None: raise RuntimeError('own document already open: close it first')
    prev = app.activeDocument
    R['docs_before'] = [app.documents.item(i).name for i in range(app.documents.count)]
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')); des.designType = adsk.fusion.DesignTypes.DirectDesignType
    des.attributes.add('pursuit2', 'design', TAG)
    doc, des, root = activate_own()
    im = app.importManager; o_ = im.createFusionArchiveImportOptions(F3D); o_.isViewFit = False; im.importToTarget(o_, root)
    B = {}
    for b in root.bRepBodies: B.setdefault(b.name, b)
    for o in root.allOccurrences:
        for b in o.bRepBodies: B.setdefault(b.name, b)
    pp = B['tray'].physicalProperties; c_ = pp.centerOfMass
    R['tray_r3'] = dict(volume_mm3=round(pp.volume * 1000, 3), com=[round(c_.x * 10, 3), round(c_.y * 10, 3), round(c_.z * 10, 3)])
    R['frame_r3_volume_mm3'] = round(B['shell'].physicalProperties.volume * 1000, 3); R['cap_r3_volume_mm3'] = round(B['cap'].physicalProperties.volume * 1000, 3)
    S = {k: tb.copy(v) for k, v in B.items() if k not in ('range', 'range_lead')}
    log('run 3 build: copied', len(S), 's', round(time.time() - t0, 1))
    for i in range(root.occurrences.count - 1, -1, -1): root.occurrences.item(i).deleteMe()
    for i in range(root.bRepBodies.count - 1, -1, -1): root.bRepBodies.item(i).deleteMe()
    # module, from the drawing
    y0, y1 = YS - VS, YS + L_ - VS; z0, z1 = ZS + US - W_, ZS + US; xf = XB + T_
    pcb = box(XB, xf, y0, y1, z0, z1)
    for u, v in HOLES:
        y, z = b2f(u, v); minus(pcb, cyl((XB - 1, y, z), (xf + 1, y, z), HOLE_R))
    for n, (u, v) in PINS.items():
        y, z = b2f(u, v); minus(pcb, cyl((XB - 1, y, z), (xf + 1, y, z), 20 * MIL))
    chip = box(xf, xf + CHIP[2], YS - CHIP[0], YS + CHIP[0], ZS - CHIP[1], ZS + CHIP[1])
    vp0, vp1 = 0.9, L_ - 0.9
    parts = box(xf, xf + PART_H, YS + vp0 - VS, YS + vp1 - VS, z0, ZS + US - 2.3)
    minus(parts, box(xf - .1, xf + 2, YS - CHIP[0] - KEEP, YS + CHIP[0] + KEEP, ZS - CHIP[1] - KEEP, ZS + CHIP[1] + KEEP))
    for u, v in HOLES:
        y, z = b2f(u, v); minus(parts, cyl((xf - 1, y, z), (xf + 3, y, z), 2.05))
    sy, sz = b2f(*HOLES[0])                                 # M2 x 5 pan head at the -y hole (est head 3.8 x 2.0)
    screw = fuse(cyl((xf + .005, sy, sz), (xf + 2.0, sy, sz), 1.9), cyl((XB - 3.98, sy, sz), (xf + .01, sy, sz), .79))
    # tray: r3 tray + screw column + hook for the +y board edge, wire slot opened in the backer
    tray = tb.copy(S['tray'])
    column = box(66.7, XB, -18.2, -14.8, 0.4, 7.6); hook = fuse(box(72.40, 73.15, -1.84, -0.05, 0.4, 10.0), box(71.2, 72.40, -0.85, -0.05, 0.4, 10.0))
    fuse(tray, tb.copy(column), tb.copy(hook))
    minus(tray, box(70.3, XB, -13.8, -4.0, 14.4, 16.2), cyl((67.2, sy, sz), (XB + .1, sy, sz), .8))
    R['tray_r4_lumps'] = tray.shells.count
    R['m2_pilot'] = dict(axis_y=round(sy, 4), axis_z=round(sz, 4), x0=67.2, x1=round(XB + .1, 3), dia=1.6)
    # lead
    L = {}
    for n, (px, py) in PADS.items():
        u, v = PINS[n]; y, z = b2f(u, v); dy, dz = RING_OFF[n]
        L[n] = [(px, py, 3.9), (px + .1, py, 5.5), (16.2, -14.2, RING[2]), (17.6, RING[1], RING[2]), (19.0, RING[1], RING[2]), (RING[0], RING[1] + dy, RING[2] + dz), (69.8, y, z), (xf, y, z)]
    wires = {}
    for n, q in L.items():
        w = None
        for a, b in zip(q[5:-1], q[6:]):
            u_ = cyl(a, b, WIRE_R); w = u_ if w is None else fuse(w, u_)
        fuse(w, tb.createSphere(P(*q[6]), WIRE_R / 10)); wires[n] = w
    trunk = None; q = L['SCL'][:5] + [RING]
    for a, b in zip(q[:-1], q[1:]):
        u_ = cyl(a, b, .85); trunk = u_ if trunk is None else fuse(trunk, u_)
    x0 = xf + CHIP[2] + .02
    fnom = frustum(x0, 80.0, CHIP[0], CHIP[1]); ftol = frustum(x0, 80.0, CHIP[0] + .19, CHIP[1] + .19)   # .19 = hole slop .09 + drill tolerance .1
    R['field_volume_mm3'] = [round(fnom.volume * 1000, 3), round(ftol.volume * 1000, 3)]
    log('solids built, tray lumps', R['tray_r4_lumps'], 'field mm3', R['field_volume_mm3'], 's', round(time.time() - t0, 1))
    for k in STUDY: put(root, tb.copy(S[k]), k)
    put(root, tray, 'tray_r4'); put(root, pcb, 'module_pcb'); put(root, chip, 'module_sensor'); put(root, parts, 'module_parts'); put(root, screw, 'm2_screw'); put(root, trunk, 'range_lead_trunk')
    for n, w in wires.items(): put(root, w, 'wire_' + n)
    put(root, fnom, 'field_45x45'); put(root, ftol, 'field_45x45_with_tolerance')
    put(root, box(XB, xf, y0 - .3, y1 + .3, z0 - .3, z1 + .3), 'check_board_max_edges'); put(root, box(XB, xf, y0 - .6, y1 - .6, z0, z1), 'check_board_at_hook_entry')
    put(root, tilt(S['camera'], -10), 'camera0', False); put(root, tilt(S['adapter'], -10), 'adapter0', False)   # camera and adapter at 0 deg; the r3 file has them at 10
    for k, v in S.items():                                   # the rest of r3, hidden until the full-assembly check
        if k not in STUDY and k not in ('tray', 'camera', 'adapter'): put(root, tb.copy(v), k, False)
    A = bodies(root)
    pp = A['tray_r4'].physicalProperties; c_ = pp.centerOfMass
    R['tray_r4'] = dict(volume_mm3=round(pp.volume * 1000, 3), com=[round(c_.x * 10, 3), round(c_.y * 10, 3), round(c_.z * 10, 3)], mass_g_pla_1p24=round(pp.volume * 1.24, 3))
    for k in ('module_pcb', 'module_sensor', 'module_parts', 'm2_screw', 'field_45x45', 'tray_r4'):
        q = A[k].boundingBox; R['bbox_' + k] = [round(u * 10, 3) for u in (q.minPoint.x, q.minPoint.y, q.minPoint.z, q.maxPoint.x, q.maxPoint.y, q.maxPoint.z)]
    sk = root.sketches.add(root.xYConstructionPlane); R['lead_mm_fusion'] = {}
    for n, q in L.items():
        ln = [sk.sketchCurves.sketchLines.addByTwoPoints(P(*a), P(*b)).length * 10 for a, b in zip(q[:-1], q[1:])]
        R['lead_mm_fusion'][n] = round(sum(ln), 2); R.setdefault('lead_mm_calc', {})[n] = round(sum(math.dist(a, b) for a, b in zip(q[:-1], q[1:])), 2)
    sk.deleteMe()
    R['prev_doc'] = prev.name if prev is not None and prev.isValid else None
    R['interference'] = {}; R['excluded_by_rule'] = {}
    save(R); log('build done, bodies', len(A), 's', round(time.time() - t0, 1))

def stage_tilt(d):
    t0 = time.time(); doc, des, root = activate_own(); R = load(); A = bodies(root)
    for k in ('camera_tilt', 'adapter_tilt'):
        if k in A: A[k].deleteMe()
    cm = put(root, tilt(A['camera0'], d), 'camera_tilt'); ad = put(root, tilt(A['adapter0'], d), 'adapter_tilt')
    A = bodies(root)
    ents = [b for k, b in A.items() if k in STUDY or group(k) in NEW or k in ('camera_tilt', 'adapter_tilt')]
    pairs, excl = clash(des, ents)
    R['interference']['tilt_%d' % d] = pairs; R['excluded_by_rule']['tilt_%d' % d] = excl
    cm.deleteMe(); ad.deleteMe(); save(R)
    log('tilt', d, 'bodies', len(ents), 'pairs', pairs, 'excluded', [(a, b, v) for a, b, v, _ in excl], 's', round(time.time() - t0, 1))

def stage_full():
    t0 = time.time(); doc, des, root = activate_own(); R = load(); A = bodies(root)
    for k in ('camera', 'adapter'):
        if k in A: A[k].deleteMe()
    put(root, tilt(A['camera0'], 10), 'camera'); put(root, tilt(A['adapter0'], 10), 'adapter')
    A = bodies(root)
    for k, b in A.items(): b.isLightBulbOn = not k.startswith(('field', 'check')) and k not in ('camera0', 'adapter0')
    ents = [b for k, b in A.items() if not k.startswith(('field', 'check')) and k not in ('camera0', 'adapter0')]
    pairs, excl = clash(des, ents)
    R['interference']['full_assembly_tilt_10'] = pairs; R['full_assembly_bodies'] = len(ents)
    log('full assembly', len(ents), 'bodies, pairs', pairs, 's', round(time.time() - t0, 1)); t1 = time.time()
    # tray goes in from below with the module on it: the module's swept column against the frame
    y0, y1 = YS - VS, YS + L_ - VS; z1 = ZS + US; xf = XB + T_; vp0, vp1 = 0.9, L_ - 0.9; sy, sz = b2f(*HOLES[0])
    sw = fuse(box(XB, xf, y0, y1, -6, z1), box(xf, xf + PART_H, YS + vp0 - VS, YS + vp1 - VS, -6, ZS + US - 2.3), box(xf, xf + CHIP[2], YS - CHIP[0], YS + CHIP[0], -6, ZS + CHIP[1]), box(xf, xf + 2.0, sy - 1.9, sy + 1.9, -6, sz + 1.9))
    q = put(root, sw, 'install_sweep')
    c = adsk.core.ObjectCollection.create(); c.add(q); c.add(A['shell']); inp = des.createInterferenceInput(c); inp.areCoincidentFacesIncluded = False; res = des.analyzeInterference(inp)
    R['install_sweep_vs_frame_mm3'] = [round(res.item(i).interferenceBody.volume * 1000, 4) for i in range(res.count)]; q.deleteMe()
    save(R); log('install sweep', R['install_sweep_vs_frame_mm3'], 's', round(time.time() - t1, 1))

def export_body(des, root, t, path, stl=False):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); comp = occ.component; comp.name = os.path.splitext(os.path.basename(path))[0]
    b = comp.bRepBodies.add(t); b.name = comp.name; em = des.exportManager
    ok = em.execute(em.createSTEPExportOptions(path, comp))
    if stl:
        o = em.createSTLExportOptions(b, stl); o.isBinaryFormat = True; o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh; ok = ok and em.execute(o)
    occ.deleteMe(); return bool(ok)

def stage_export():
    t0 = time.time(); doc, des, root = activate_own(); R = load(); A = bodies(root)
    os.makedirs(DWG_STEP, exist_ok=True); R['exports'] = {}
    R['exports']['tray_r4'] = export_body(des, root, tb.copy(A['tray_r4']), OUT + 'quatrefoil_r4_tray.step', OUT + 'quatrefoil_r4_tray.stl')
    R['exports']['tray_r4_drawing'] = export_body(des, root, tb.copy(A['tray_r4']), DWG_STEP + 'quatrefoil_r4_tray.step')
    for k, nm in PRINTED.items():
        R['exports'][nm] = export_body(des, root, tb.copy(A[k]), DWG_STEP + 'quatrefoil_r3_%s.step' % nm)
    R['mass_g_pla_1p24'] = {nm: round(A[k].physicalProperties.volume * 1.24, 3) for k, nm in list(PRINTED.items()) + [('tray_r4', 'tray_r4')]}
    log('exports', R['exports'], 's', round(time.time() - t0, 1))
    for k, b in A.items(): b.isLightBulbOn = not k.startswith(('field', 'check')) and k not in ('camera0', 'adapter0', 'camera_tilt', 'adapter_tilt')
    R['f3d'] = bool(des.exportManager.execute(des.exportManager.createFusionArchiveExportOptions(OUT + 'quatrefoil_r4_pololu_fit.f3d')))
    json.dump(R, open(RES, 'w'), indent=1); log('results written, f3d', R['f3d'], 's', round(time.time() - t0, 1))

def stage_pics():
    t0 = time.time(); doc, des, root = activate_own(); A = bodies(root)
    lib = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count) if 'Appearance' in app.materialLibraries.item(i).name][0]
    def look(n, rgb):
        a = des.appearances.itemByName(n) or des.appearances.addByCopy(lib.appearances.itemByName('Plastic - Matte (Gray)'), n)
        a.appearanceProperties.itemById('opaque_albedo').value = adsk.core.Color.create(*rgb, 255); return a
    G_, N_, M_, F_, W_c = look('r4 body', (150, 153, 158)), look('r4 module', (40, 150, 90)), look('r4 mount', (225, 130, 40)), look('r4 field', (70, 130, 220)), look('r4 wire', (190, 40, 40))
    STY = {'shell': G_, 'camera': G_, 'adapter': G_, 'tray_r4': M_, 'module_pcb': N_, 'module_sensor': N_, 'module_parts': N_, 'm2_screw': G_, 'wire_VIN': W_c, 'wire_GND': W_c, 'wire_SDA': W_c, 'wire_SCL': W_c, 'field_45x45': F_}
    temp = {k: tb.copy(A[k]) for k in STY}
    for b in root.bRepBodies: b.isLightBulbOn = False
    root.isOriginFolderLightBulbOn = False; root.isConstructionFolderLightBulbOn = False
    def shot(view, cut, eye, target, up, extent):
        made = []
        for k, ap in STY.items():
            if view == 'front' and k == 'field_45x45': continue
            c2 = tb.copy(temp[k])
            try:
                if not tb.booleanOperation(c2, tb.copy(cut), INT): continue
            except Exception: continue
            if c2.volume < 1e-7: continue
            b = root.bRepBodies.add(c2); b.name = 'v_' + k; b.appearance = ap; made.append(b)
        if app.activeDocument.name != doc.name: raise RuntimeError('own document not active')
        vp = app.activeViewport; cam = vp.camera; cam.isSmoothTransition = False; cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType; cam.isFitView = False
        cam.target = P(*target); cam.eye = P(*eye); cam.upVector = V(*up); cam.viewExtents = extent; vp.camera = cam; vp.refresh(); app.userInterface.activeSelections.clear()
        o2 = adsk.core.SaveImageFileOptions.create(PIC + view + '.png'); o2.width, o2.height, o2.isAntiAliased, o2.isBackgroundTransparent = 1800, 1200, True, False
        log('image', view, vp.saveAsImageFileWithOptions(o2))
        for b in made: b.deleteMe()
    shot('top', box(55, 80, -30, 20, -2, ZS), (68, -8, 40), (68, -8, 5), (1, 0, 0), 12.0)
    shot('front', box(50, 74.6, -30, 20, -2, 24), (120, -8, 9), (60, -8, 9), (0, 0, 1), 12.0)
    log('pictures s', round(time.time() - t0, 1))

def stage_close():
    doc = own_doc(); R = load()
    if doc is not None: doc.close(False)
    prev = R.get('prev_doc')
    for i in range(app.documents.count):
        if prev and app.documents.item(i).name == prev: app.documents.item(i).activate()
    log('DONE docs', [(app.documents.item(i).name, app.documents.item(i).isModified) for i in range(app.documents.count)], 'active', app.activeDocument.name if app.activeDocument else None)

def stage(name, *a):
    try:
        {'build': stage_build, 'tilt': stage_tilt, 'full': stage_full, 'export': stage_export, 'pics': stage_pics, 'close': stage_close}[name](*a)
    except Exception:
        log('FAILED', name, a, traceback.format_exc()[-1500:]); raise
