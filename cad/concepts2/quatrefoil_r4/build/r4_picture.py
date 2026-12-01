# Section through the r3 nose at the module centre height, with SEN-19013 at its closest position. Green: module. Red: where it collides. Nothing here changes r3.
import adsk.core, adsk.fusion, math, json
ROOT = '/Users/paing/Documents/pursuit_drone/'
F3D = ROOT + 'cad/concepts2/quatrefoil_r3/quatrefoil_r3.f3d'
RAW = ROOT + 'docs/record/concepts2/raw_quatrefoil_r4_range_fit_top.png'
LOG = ROOT + 'cad/concepts2/quatrefoil_r4/build/picture_log.txt'
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0
XB, YC, SZ = 71.25, -11.0, 8.3            # closest position found by the search, PTH row up
def log(*a):
    open(LOG, 'a').write(' '.join(str(x) for x in a) + '\n')
def run_study():
    app = adsk.core.Application.get(); prev = app.activeDocument; tb = adsk.fusion.TemporaryBRepManager.get()
    P = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10); V = adsk.core.Vector3D.create
    def box(x0, x1, y0, y1, z0, z1):
        return tb.createBox(adsk.core.OrientedBoundingBox3D.create(P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), V(1, 0, 0), V(0, 1, 0), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10))
    def isect(a, b):
        x = tb.copy(a); y = tb.copy(b); ok = tb.booleanOperation(x, y, adsk.fusion.BooleanTypes.IntersectionBooleanType)
        return x if ok and x.volume > 1e-7 else None
    def fuse(a, b): tb.booleanOperation(a, b, adsk.fusion.BooleanTypes.UnionBooleanType); return a
    def tilt(t, deg):
        c = tb.copy(t); m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(-deg), V(0, 1, 0), P(XCAM + PIVOT, CAM_Y, ZCAM)); tb.transform(c, m); return c
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')); des.designType = adsk.fusion.DesignTypes.DirectDesignType
        des.attributes.add('pursuit2', 'design', 'quatrefoil_r4_study')
        if app.activeDocument.name != doc.name: doc.activate()
        root = des.rootComponent; im = app.importManager; o_ = im.createFusionArchiveImportOptions(F3D); o_.isViewFit = False; im.importToTarget(o_, root)
        B = {}
        def walk(c):
            for b in c.bRepBodies: B.setdefault(b.name, b)
        walk(root)
        for o in root.allOccurrences:
            for b in o.bRepBodies: B.setdefault(b.name, b)
        log('names', sorted(B))
        log('bodies', len(B), sorted(B)[:12])
        S = {k: tb.copy(B[k]) for k in ('shell', 'cap', 'adapter', 'camera') if k in B}
        for k, v in S.items():
            q = v.boundingBox; log(k, [round(u * 10, 1) for u in (q.minPoint.x, q.minPoint.y, q.minPoint.z, q.maxPoint.x, q.maxPoint.y, q.maxPoint.z)])
        zb = SZ - 3.81
        M = {'pcb': box(XB, XB + .8, YC - 12.7, YC + 12.7, zb, zb + 12.7), 'sensor': box(XB + .8, XB + 2.3, YC - 3.2, YC + 3.2, SZ - 1.5, SZ + 1.5)}
        z0, z1 = zb + 12.7 - 11.89, zb + 12.7 - 5.89
        M['header_-y'] = box(XB - 4.3, XB, YC - 12.0, YC - 8.788, z0, z1); M['header_+y'] = box(XB - 4.3, XB, YC + 8.788, YC + 12.0, z0, z1)
        for sx in (-1, 1):
            h = tb.createCylinderOrCone(P(XB - 1, YC + sx * 10.16, zb + 12.7 - 2.54), .1651, P(XB + 2, YC + sx * 10.16, zb + 12.7 - 2.54), .1651)
            tb.booleanOperation(M['pcb'], h, adsk.fusion.BooleanTypes.DifferenceBooleanType)
        cheeks = fuse(box(63.6, 70.8, CAM_Y - 10.8, CAM_Y - 9.6, .4, 15.0), box(63.6, 70.8, CAM_Y + 9.6, CAM_Y + 10.8, .4, 15.0))
        cam0 = tilt(S['camera'], -10); ad0 = tilt(S['adapter'], -10); out = {}; red = []
        for mk, mb in M.items():
            tests = {'frame': S['shell'], 'cap': S['cap'], 'camera mount cheek': cheeks}
            for d in (0, 5, 10, 15, 20): tests['camera %d deg' % d] = tilt(cam0, d); tests['adapter %d deg' % d] = tilt(ad0, d)
            for tk, tv in tests.items():
                r = isect(mb, tv)
                if r is not None:
                    out[mk + ' x ' + tk] = round(r.volume * 1000, 2)
                    if tk in ('frame', 'camera 10 deg', 'adapter 10 deg', 'camera mount cheek'): red.append(r)
        log('overlaps mm3', json.dumps(out))
        for i in range(root.occurrences.count): root.occurrences.item(i).isLightBulbOn = False
        for b in root.bRepBodies: b.isLightBulbOn = False
        lib = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count) if 'Appearance' in app.materialLibraries.item(i).name][0]
        def look(n, rgb):
            a = des.appearances.addByCopy(lib.appearances.itemByName('Plastic - Matte (Gray)'), n); a.appearanceProperties.itemById('opaque_albedo').value = adsk.core.Color.create(*rgb, 255); return a
        G_, N_, R_ = look('r4 body', (150, 153, 158)), look('r4 module', (40, 150, 90)), look('r4 clash', (225, 40, 35))
        cut = box(55, 78, -30, 20, -2, 11.0)            # section through the header, lens and adapter bar
        def show(t, ap, nm):
            c = isect(t, cut)
            if c is None: return
            b = root.bRepBodies.add(c); b.name = nm; b.appearance = ap
        show(S['shell'], G_, 'v_frame'); show(cheeks, G_, 'v_cheeks'); show(S['camera'], G_, 'v_camera'); show(S['adapter'], G_, 'v_adapter')
        for k, v in M.items(): show(v, N_, 'v_' + k.replace('+', 'p').replace('-', 'm'))
        for i, r in enumerate(red):
            q = tb.copy(r); m_ = adsk.core.Matrix3D.create(); m_.translation = V(0, 0, 1.3); tb.transform(q, m_); b_ = root.bRepBodies.add(q); b_.name = 'v_red%d' % i; b_.appearance = R_
        root.isOriginFolderLightBulbOn = False; root.isConstructionFolderLightBulbOn = False
        if app.activeDocument.name != doc.name: raise RuntimeError('own document not active')
        vp = app.activeViewport; cam = vp.camera; cam.isSmoothTransition = False; cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        cam.target = P(66.0, -8.0, 5.0); cam.eye = P(66.0, -8.0, 400.0); cam.upVector = V(1, 0, 0); vp.camera = cam; vp.fit(); vp.refresh()
        app.userInterface.activeSelections.clear()
        o = adsk.core.SaveImageFileOptions.create(RAW); o.width, o.height, o.isAntiAliased, o.isBackgroundTransparent = 1800, 1200, True, True
        log('image', vp.saveAsImageFileWithOptions(o))
    except Exception as ex:
        import traceback; log('FAILED', traceback.format_exc()[-700:])
    finally:
        doc.close(False)
        if prev.isValid: prev.activate()
        log('DONE docs', [(app.documents.item(i).name, app.documents.item(i).isModified) for i in range(app.documents.count)], 'active', app.activeDocument.name)
