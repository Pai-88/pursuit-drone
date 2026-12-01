# PURSUIT-1 exterior designs: staged Fusion build. Run after lib2.py in the same namespace. Stages keep each call short.
ZF0, ZF1 = 12.75, 14.7
XD, XF, XR = -11.6, 54.6, -77.8
PW = 9.45
XCAM, CAM_Y, TOF_Y, ZCAM = 59.0, 7.0, -7.95, 11.6
XMAI = 16.8                    # MaixCAM front half, x 16.8 to 52.8
Z_PIN = 12.9
CARRIER_DX, CARRIER_DY = 0.0, 0.0   # move the whole carrier interface here; the floor under it is flat
POSTS = [(-12.75, -12.75), (12.75, -12.75), (-12.75, 12.75), (12.75, 12.75), (-10.2, 48.6), (10.2, 48.6)]   # board X, Y

def field(comp, key, zb=-3.0):
    H = json.load(open(HERE + 'heights.json')); XS, YS, G = H['XS'], H['YS'], H[key]
    li = comp.features.loftFeatures.createInput(NEWB); sks, pls = [], []
    for i, x in enumerate(XS):
        pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.yZConstructionPlane, L(x))
        pl = comp.constructionPlanes.add(pi)
        if abs(pl.geometry.origin.x - x / 10) > 1e-6:
            pl.deleteMe(); pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.yZConstructionPlane, L(-x)); pl = comp.constructionPlanes.add(pi)
        sk = comp.sketches.add(pl); sk.isComputeDeferred = True
        col = adsk.core.ObjectCollection.create()
        for j, y in enumerate(YS): col.add(sk.modelToSketchSpace(P(x, y, G[i][j])))
        sp = sk.sketchCurves.sketchFittedSplines.add(col)
        a = sk.modelToSketchSpace(P(x, YS[0], zb)); b = sk.modelToSketchSpace(P(x, YS[-1], zb)); ln = sk.sketchCurves.sketchLines
        ln.addByTwoPoints(sp.startSketchPoint, a); ln.addByTwoPoints(a, b); ln.addByTwoPoints(b, sp.endSketchPoint)
        sk.isComputeDeferred = False
        li.loftSections.add(sk.profiles.item(0)); sks.append(sk); pls.append(pl)
    li.isSolid = True
    bd = comp.features.loftFeatures.add(li).bodies.item(0); t = tb().copy(bd); bd.deleteMe()
    for q in sks: q.deleteMe()
    for q in pls: q.deleteMe()
    return t

def funnel(comp):
    sk = comp.sketches.add(comp.xZConstructionPlane); q = lambda r, z: sk.modelToSketchSpace(P(r, 0, z))
    ln, ar = sk.sketchCurves.sketchLines, sk.sketchCurves.sketchArcs; c = math.cos(math.radians(45))
    ax = ln.addByTwoPoints(q(0, -3), q(0, 40))
    ln.addByTwoPoints(q(0, -3), q(RI, -3)); ln.addByTwoPoints(q(RI, -3), q(RI, Z1))
    ar.addByThreePoints(q(RI, Z1), q(RI + RL - RL * c, Z1 + RL * c), q(RI + RL, ZTOP))
    ln.addByTwoPoints(q(RI + RL, ZTOP), q(29.25, 15.25)); ln.addByTwoPoints(q(29.25, 15.25), q(29.55, 40)); ln.addByTwoPoints(q(29.55, 40), q(0, 40))
    ri = comp.features.revolveFeatures.createInput(sk.profiles.item(0), ax, NEWB)
    ri.setAngleExtent(False, adsk.core.ValueInput.createByString('360 deg'))
    b = comp.features.revolveFeatures.add(ri).bodies.item(0); t = tb().copy(b); b.deleteMe(); sk.deleteMe()
    return t

def keep(mx, my):
    k = zcyl(mx, my, -2.0, 12.6, RW)
    fuse(k, cyl((mx, my, 12.6), (mx, my, 13.6), RW, 27.38), cyl((mx, my, 13.6), (mx, my, 14.3), 27.38, 28.75), cyl((mx, my, 14.3), (mx, my, 42.0), 30.05, 30.4))
    return k

def tail_wedge(offset):
    """Spine only: the underside sweeps up behind the pack, so the tail ends as a thin trailing edge."""
    th = math.atan2(14.6, 23.2); w = box(-70, 0, -60, 60, -40, 0)
    m = adsk.core.Matrix3D.create(); m.setToRotation(th, D(0, 1, 0), P(0, 0, 0)); tb().transform(w, m)
    return move(w, -79.8, 0, offset)

def stage_form(name):
    """Outer form: wall, flare fading at the nose, the sculpted top, rim edge rolled, inlets cut, inlet rims softened."""
    des, comp = open_design(name); clear(comp); d = outlines()[name]; t0 = time.time()
    body = extrude_pts(comp, d['wall2'], 0.0, ZF1)
    fuse(body, extrude_pts(comp, d['wall'], ZF0, ZF1, 45.0), extrude_pts(comp, d['rim'], ZF1, 40.0))
    common(body, field(comp, name))
    b = add(comp, body, 'form')
    top = max(b.faces, key=lambda f: f.area if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType else 0)
    done = 0
    for r in (0.35, 0.28, 0.2):
        try:
            fillet(comp, list(top.edges), r); done = r; break
        except Exception as ex:
            print('rim fillet', r, 'failed:', str(ex)[:70])
    print('form rim edge R', done, 'faces', b.faces.count, 's', round(time.time() - t0, 1))

def stage_inlets(name):
    des, comp = open_design(name); t0 = time.time()
    b = comp.bRepBodies.itemByName('form'); t = tb().copy(b); b.deleteMe()
    if name == 'spine': minus(t, tail_wedge(0.0))
    fp = funnel(comp)
    for m in MOTORS: minus(t, move(tb().copy(fp), m[0], m[1]))
    b = add(comp, t, 'form')
    cand = []
    for e in b.edges:
        bb = e.boundingBox; cx, cy = (bb.minPoint.x + bb.maxPoint.x) * 5, (bb.minPoint.y + bb.maxPoint.y) * 5
        if bb.maxPoint.z > 1.52 and any(abs(math.hypot(bb.maxPoint.x * 10 - m[0], bb.maxPoint.y * 10 - m[1]) - 29.7) < 3.5 for m in MOTORS):
            cand.append(e)
    print('inlet rim candidates', len(cand), 'bodies', comp.bRepBodies.count, 's', round(time.time() - t0, 1))

def carrier_xy(X, Y): return (X + CARRIER_DX, -Y + CARRIER_DY)

def stage_fields(name):
    des, comp = open_design(name); t0 = time.time()
    for n in ('f_skin', 'f_seat'):
        o = comp.bRepBodies.itemByName(n)
        if o: o.deleteMe()
    a = add(comp, field(comp, name + '_skin'), 'f_skin'); a.isLightBulbOn = False
    c = add(comp, field(comp, name + '_seat'), 'f_seat'); c.isLightBulbOn = False
    print('fields s', round(time.time() - t0, 1))

def stage_parts(name):
    """Hollow the form to a 0.8 skin and split it along the one parting line into shell and cap."""
    des, comp = open_design(name); d = outlines()[name]; t0 = time.time()
    for n in ('shell', 'cap'):
        o = comp.bRepBodies.itemByName(n)
        if o: o.deleteMe()
    c = extrude_pts(comp, d['rim_in'], ZF1 - 0.04, 40.0)
    fuse(c, extrude_pts(comp, d['inner2'], -1.0, ZF1 + 0.06))
    fl = extrude_pts(comp, d['inner'], ZF0, ZF1 - 0.02, 45.0)
    common(fl, extrude_pts(comp, d['rim_in'], ZF0 - 0.5, ZF1 + 0.5))
    fuse(c, fl)
    skin = tb().copy(comp.bRepBodies.itemByName('f_skin')); seat = tb().copy(comp.bRepBodies.itemByName('f_seat'))
    common(c, tb().copy(skin))
    for m in MOTORS: minus(c, keep(m[0], m[1]))
    if name == 'spine': minus(c, tail_wedge(0.95))
    form = comp.bRepBodies.itemByName('form')
    s0 = tb().copy(form.bodies.item(0) if False else form); minus(s0, c)
    cap = tb().copy(s0); common(cap, extrude_pts(comp, d['hatch'], 13.2, 40.0))
    minus(s0, extrude_pts(comp, d['hatch_gap'], 13.2, 40.0))
    ring = extrude_pts(comp, d['hatch_out'], 13.2, 40.0)
    minus(ring, extrude_pts(comp, d['hatch_seat'], 12.0, 41.0), box(XR - 1.2, XF + 1.2, -9.62, 9.62, 12, 41))
    common(ring, skin); minus(ring, seat); common(ring, extrude_pts(comp, d['rim_in'], 12.0, 41.0))
    tabs = None                                     # the cap rests on short seats, not a full ledge
    for xs in (-74, -58, -42, -26, 26, 40, 50):
        u = box(xs - 2.5, xs + 2.5, -40, 40, 12, 41); tabs = u if tabs is None else fuse(tabs, u)
    for ys in (-55, 33, 55):
        fuse(tabs, box(-20, 20, ys - 2.5, ys + 2.5, 12, 41))
    common(ring, tabs)
    fuse(s0, ring)
    a = add(comp, s0, 'shell'); k = add(comp, cap, 'cap'); form.isLightBulbOn = False
    print('shell g', round(a.volume * 1.24, 2), 'lumps', a.shells.count, '| cap g', round(k.volume * 1.24, 2), 'lumps', k.shells.count, '| s', round(time.time() - t0, 1))

def spoke_proto(comp, h, tmax=0.62, r0=6.5, r1=26.65):
    """Symmetric aerofoil section, chord along the rotor wash (leading edge up), run radially along +x."""
    pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.yZConstructionPlane, L(r0)); pl = comp.constructionPlanes.add(pi)
    sk = comp.sketches.add(pl); sk.isComputeDeferred = True
    tc = 2 * tmax / h
    def th(s): return max(0.33, 5 * tc * h * (0.2969 * math.sqrt(s) - 0.126 * s - 0.3516 * s * s + 0.2843 * s ** 3 - 0.1015 * s ** 4)) if s > 0 else 0.0
    ss_ = [1.0, .8, .6, .42, .28, .16, .08, .03, .008, 0.0]
    side = [(th(s), h * (1 - s)) for s in ss_]
    pts3 = side + [(-y, z) for y, z in reversed(side[:-1])]
    col = adsk.core.ObjectCollection.create()
    for y, z in pts3: col.add(sk.modelToSketchSpace(P(r0, y, z)))
    sp = sk.sketchCurves.sketchFittedSplines.add(col)
    sk.sketchCurves.sketchLines.addByTwoPoints(sp.startSketchPoint, sp.endSketchPoint)
    sk.isComputeDeferred = False
    prof = sk.profiles.item(0)
    b = comp.features.extrudeFeatures.addSimple(prof, L(r1 - r0), NEWB).bodies.item(0)
    if b.boundingBox.minPoint.x < (r0 - 1) / 10:
        b.deleteMe(); b = comp.features.extrudeFeatures.addSimple(prof, L(-(r1 - r0)), NEWB).bodies.item(0)
    t = tb().copy(b); b.deleteMe(); sk.deleteMe(); pl.deleteMe()
    return t

def hub_units(comp):
    tall, low = spoke_proto(comp, 5.2), spoke_proto(comp, 3.8); out = []
    for i, m in enumerate(MOTORS):
        a = m[2]
        u = zcyl(0, 0, 0, 1.6, 7.4)
        fuse(u, rot_z(tb().copy(tall), a + 180), rot_z(tb().copy(low), a + 60), rot_z(tb().copy(low), a - 60))
        minus(u, zcyl(0, 0, -1, 3, 1.75))
        for k in (45, 165, 285):
            q = math.radians(a + k); minus(u, zcyl(3.3 * math.cos(q), 3.3 * math.sin(q), -1, 3, 0.9))
        pa = 0.0 if i in (0, 2) else 90.0
        for sg in (-1, 1):
            q = math.radians(pa); fuse(u, zcyl(sg * 4.5 * math.cos(q), sg * 4.5 * math.sin(q), 1.5, 2.6, 0.75))
        out.append(move(u, m[0], m[1]))
    return out

def stage_hubs(name):
    des, comp = open_design(name); t0 = time.time()
    sh = comp.bRepBodies.itemByName('shell'); t = tb().copy(sh); sh.deleteMe()
    for i, u in enumerate(hub_units(comp)):
        m = MOTORS[i]; fuse(t, u)
        minus(t, move(rot_z(box(25.2, 28.0, -1.3, 1.3, -1, 3.6), m[2] + 180 + 17.2), m[0], m[1]))
    a = add(comp, t, 'shell')
    print('with hubs: shell g', round(a.volume * 1.24, 2), 'lumps', a.shells.count, 's', round(time.time() - t0, 1))

XFLOW = -52.0            # flow sensor lies along x behind the stack, x -52 to -16, its lens over a floor window at x -34
SKIRT = {'deck': 0.0, 'quatrefoil': 0.0, 'spine': 0.0}     # the outer wall between ducts stops at this height

def stage_tray(name):
    """Flat service floor, entered from below: carrier posts, pack cradle, puncture shield, sensor mounts, cooling intakes."""
    des, comp = open_design(name); d = outlines()[name]; t0 = time.time()
    o = comp.bRepBodies.itemByName('tray')
    if o: o.deleteMe()
    t = extrude_pts(comp, d['tray'], 0.0, 0.8)
    W = [(XR + 1.3, -50.9, -11.5, 11.5), (-49.1, -29.9, -11.5, 11.5), (-28.1, -16.6, -11.5, 11.5),
         (-10.4, 10.4, -15.2, 15.2), (17.6, 42.1, -11.5, 11.5), (43.9, XF - 0.9, -11.5, 11.5),
         (-14.6, 14.6, -45.8, -15.2), (-14.6, 14.6, 15.2, 41.5), (XF + 1.1, 60.6, -11.0, 11.0), (62.0, 69.6, -14.6, -2.4), (62.0, 69.6, -0.8, 14.8)]
    wn = None
    for a_, b_, c_, e_ in W:
        u = box(a_, b_, c_, e_, -1, 2); wn = u if wn is None else fuse(wn, u)
    common(wn, extrude_pts(comp, d['tray_in'], -2.0, 3.0))          # every window keeps a 0.9 mm rim, so the floor stays one piece
    minus(t, wn)
    add_ = []
    for X, Y in POSTS:
        x, y = carrier_xy(X, Y); add_.append(zcyl(x, y, 0, 2.3, 2.25))
    for xs, hw in d['bars']:                 # short posts from the floor edge up to the pack ledges
        for sg in (-1, 1):
            y0, y1 = sorted((sg * (hw - 0.8), sg * hw)); add_.append(box(xs - 0.9, xs + 0.9, y0, y1, 0.4, 11.6))
    for sg in (-1, 1):                       # two long ledges carry the pack edges, so nothing crosses the openings
        y0, y1 = sorted((sg * 8.7, sg * 10.3)); le = box(XR - 0.6, XF + 1.0, y0, y1, 10.8, 11.6)
        for xs, hw in d['bars']:
            q0, q1 = sorted((sg * 10.0, sg * hw)); fuse(le, box(xs - 0.9, xs + 0.9, q0, q1, 10.8, 11.6))
        common(le, extrude_pts(comp, d['tray'], 10.0, 12.0)); add_.append(le)
        for xg in (-66.0, -40.0, 31.0, 46.0):
            g0, g1 = sorted((sg * 9.6, sg * 10.4)); add_.append(box(xg - 0.9, xg + 0.9, g0, g1, 11.5, 14.4))
    sh_ = box(-16.5, 16.5, -8.7, 8.7, 10.8, 11.6)                   # shield between the Matrix and the pack, slotted for air
    minus(sh_, *[box(x_ - 2.6, x_ + 2.6, -7.0, 7.0, 10, 12) for x_ in (-11.0, -3.7, 3.7, 11.0)])
    add_.append(sh_)
    add_ += [box(XD - 0.6, XD + 0.6, -9.4, 9.4, 11.5, 14.6), box(XF + 0.05, XF + 0.9, -9.4, 9.4, 10.9, 14.6), box(XR - 0.95, XR - 0.05, -9.4, 9.4, 10.9, 14.6)]
    for sg in (-1, 1):
        y0, y1 = sorted((sg * 10.6, sg * 12.4)); add_.append(box(XMAI + 0.4, XMAI + 36.0, y0, y1, 4.25, 5.05))
        c0, c1 = sorted((CAM_Y + sg * 8.2, CAM_Y + sg * 9.0)); add_.append(box(63.5, 69.5, c0, c1, 0.4, 14.6))
    add_.append(box(70.3, 71.1, TOF_Y - 7.5, TOF_Y + 7.5, 0.4, 9.0))    # range-sensor backer
    fuse(t, *add_)
    minus(t, *[zcyl(m[0], m[1], -2, 30, RW + 0.15) for m in MOTORS])
    cut = [cyl((XCAM + 9, CAM_Y - 11, ZCAM), (XCAM + 9, CAM_Y + 11, ZCAM), 1.15)]
    for X, Y in POSTS:
        x, y = carrier_xy(X, Y); cut.append(zcyl(x, y, 0.5, 3.0, 0.6))
    minus(t, *cut)
    b = add(comp, t, 'tray')
    print('tray g', round(b.volume * 1.24, 2), 'lumps', b.shells.count, 's', round(time.time() - t0, 1))

def stage_skirt(name):
    """Stop the outer wall between ducts at one clean height, so the ducts read as the feet of the form."""
    if SKIRT[name] <= 0: print('full outer wall kept'); return
    des, comp = open_design(name); t0 = time.time()
    sh = comp.bRepBodies.itemByName('shell'); t = tb().copy(sh); sh.deleteMe()
    c = box(-38, 38, -95, 95, -1, SKIRT[name])              # only the side bays; nose and tail keep their full wall
    minus(c, *[zcyl(m[0], m[1], -2, 30, RW + 0.02) for m in MOTORS])
    minus(c, box(47.0, 130, -60, 60, -3, 30))
    minus(t, c)
    a = add(comp, t, 'shell')
    print('skirt at z', SKIRT[name], 'shell g', round(a.volume * 1.24, 2), 'lumps', a.shells.count, 's', round(time.time() - t0, 1))

def pill(x0, x1, y, z0, z1, hw):
    p = cyl((x0, y, z0), (x1, y, z0), hw); fuse(p, cyl((x0, y, z1), (x1, y, z1), hw), box(x0, x1, y - hw, y + hw, z0, z1)); return p

def stage_detail(name):
    """Flush sensor openings, four cooling exits beside the inlet lips, nose tongues and the tail pin."""
    des, comp = open_design(name); t0 = time.time()
    sh = comp.bRepBodies.itemByName('shell'); cp = comp.bRepBodies.itemByName('cap'); tr = comp.bRepBodies.itemByName('tray')
    s, c, y_ = tb().copy(sh), tb().copy(cp), tb().copy(tr); sh.deleteMe(); cp.deleteMe(); tr.deleteMe()
    minus(s, pill(66.0, 95.0, CAM_Y, ZCAM + 0.1, ZCAM + 2.0, 6.7), pill(66.0, 95.0, TOF_Y, 9.9, ZCAM + 2.0, 4.4))
    # cooling exits: arcs concentric with each inlet, 4.5 mm outboard of its rim, on the inboard diagonal
    for m in MOTORS:                        # one clean arc per inlet, concentric with it
        ri_, ro_, hw = 33.7, 35.1, 8.0
        arc = zcyl(0, 0, 10, 40, ro_); minus(arc, zcyl(0, 0, 9, 41, ri_)); common(arc, box(28, 40, -hw, hw, 9, 41))
        rc = (ri_ + ro_) / 2; q0 = math.asin(hw / rc)
        fuse(arc, zcyl(rc * math.cos(q0), rc * math.sin(q0), 10, 40, 0.7), zcyl(rc * math.cos(q0), -rc * math.sin(q0), 10, 40, 0.7))
        rot_z(arc, m[2] + 180); move(arc, m[0], m[1]); minus(c, arc)
    # nose tongues: slide under the shell skin ahead of the hatch; tail pin: one printed pin along x through shell, cap lug and tray
    H = json.load(open(HERE + 'heights.json')); zt = min(H[name + '_skin'][[round(v, 1) for v in H['XS']].index(58.0 if 58.0 in H['XS'] else H['XS'][38])])
    for sg in (-1, 1):
        y0, y1 = sorted((sg * 3.0, sg * 8.5)); fuse(c, box(XF + 0.4, XF + 3.9, y0, y1, 20.0, 20.8), box(XF + 0.4, XF + 1.1, y0, y1, 20.0, 22.7))
    fuse(c, box(XR - 1.95, XR - 1.1, -5.0, 5.0, 11.4, 22.6))
    fuse(y_, box(XR - 1.05, XR - 0.05, -5.0, 5.0, 10.9, 14.6))
    pin = lambda: cyl((-125.0, 0, Z_PIN), (XR + 0.2, 0, Z_PIN), 1.25)
    minus(s, pin()); minus(c, pin()); minus(y_, pin())
    a, b, e = add(comp, s, 'shell'), add(comp, c, 'cap'), add(comp, y_, 'tray')
    g = [round(q.volume * 1.24, 3) for q in (a, b, e)]
    print('shell', g[0], 'cap', g[1], 'tray', g[2], 'sum', round(sum(g), 3), 'lumps', a.shells.count, b.shells.count, e.shells.count, 's', round(time.time() - t0, 1))

def camera(tilt, grow=0.0):
    q = grow; x0 = XCAM
    b = box(x0 - q, x0 + 1 + q, CAM_Y - 8 - q, CAM_Y + 8 + q, ZCAM - 8 - q, ZCAM + 8 + q)
    fuse(b, box(x0 + 1, x0 + 5.5 + q, CAM_Y - 6 - q, CAM_Y + 6 + q, ZCAM - 6 - q, ZCAM + 6 + q), cyl((x0 + 5.5, CAM_Y, ZCAM), (x0 + 14.5 + q, CAM_Y, ZCAM), 6 + q))
    if tilt:
        m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(-tilt), D(0, 1, 0), P(XCAM + 9, CAM_Y, ZCAM)); tb().transform(b, m)
    return b

def envelopes():
    e = {'pack_front': box(XD + 0.6, XF, -PW, PW, 11.6, 21.6), 'pack_rear': box(XR, XD - 0.6, -PW, PW, 11.6, 21.6),
         'matrix': box(-14.75, 14.75, -14.75, 14.75, 3.1, 8.6), 'carrier_stem': box(-15, 15, -27, 15, 2.3, 3.1), 'carrier_tail': box(-12, 12, -49.6, -27, 2.3, 3.1),
         'carrier_end': box(-14.4, 14.4, -56.5, -49.6, 2.3, 3.1), 'xiao_body': box(-9.15, 9.15, -51.4, -29.1, 3.1, 19.1), 'xiao_retainer': box(-11.0, 11.0, -50.0, -47.2, 3.1, 19.1), 'power_zone': box(-15, 15, -27.0, -15, 3.1, 8.9), 'power_zone_2': box(-12, 12, -31.3, -27.0, 3.1, 8.9),
         'plug_row': box(-14.4, 14.4, -56.5, -50, 3.1, 6.0), 'maixcam': box(XMAI, XMAI + 36, -11.5, 11.5, 5.08, 10.78), 'flow': box(XFLOW, XFLOW + 36, -6.5, 6.5, 0.85, 5.85),
         'gc4653_0': camera(0), 'gc4653_10': camera(10), 'gc4653_20': camera(20), 'tof': box(71.2, 73.7, TOF_Y - 7.5, TOF_Y + 7.5, 0.9, 20.9),
         'antenna_wire': cyl((0, 15.3, 4.1), (0, 42.5, 19.0), 0.5)}
    return e

def stage_fit(name):
    des, comp = open_design(name); t0 = time.time(); bad = {}
    parts = [comp.bRepBodies.itemByName(n) for n in ('shell', 'cap', 'tray')]
    for k, env in envelopes().items():
        row = []
        for b in parts:
            x = tb().copy(env); y = tb().copy(b)
            try:
                tb().booleanOperation(x, y, ISECT); row.append(round(x.volume * 1000, 2))
            except Exception:
                row.append(0.0)
        if max(row) > 0.01: bad[k] = row
    pair = []
    for i, j in ((0, 2), (1, 2)):
        x = tb().copy(parts[i]); y = tb().copy(parts[j])
        try:
            tb().booleanOperation(x, y, ISECT); pair.append(round(x.volume * 1000, 2))
        except Exception:
            pair.append(0.0)
    print('interference mm3 (shell, cap, tray):', bad or 'none', '| part overlaps shell-tray, cap-tray', pair, '| s', round(time.time() - t0, 1))

NAMES = {'deck': 'deck', 'quatrefoil': 'quatrefoil', 'spine': 'spine'}
VIEWS = {'iso': ((1.0, -0.82, 0.62), (0, 0, 1)), 'front': ((1, 0, 0.0), (0, 0, 1)), 'side': ((0, -1, 0.0), (0, 0, 1)),
         'top': ((0, 0, 1), (1, 0, 0)), 'under': ((0.55, -0.62, -0.72), (0, 0, 1))}

def stage_look(name):
    des, comp = open_design(name)
    lib = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count) if 'Appearance' in app.materialLibraries.item(i).name][0]
    ap = None
    for a in des.appearances:
        if a.name == 'PURSUIT matte': ap = a
    if ap is None:
        ap = des.appearances.addByCopy(lib.appearances.itemByName('Plastic - Matte (Gray)'), 'PURSUIT matte')
    pr = ap.appearanceProperties
    pr.itemById('opaque_albedo').value = adsk.core.Color.create(86, 90, 96, 255)
    pr.itemById('surface_roughness').value = 0.55
    for n in ('shell', 'cap', 'tray'):
        comp.bRepBodies.itemByName(n).appearance = ap
    f = comp.bRepBodies.itemByName('form')
    if f: f.isLightBulbOn = False
    comp.isOriginFolderLightBulbOn = False; comp.isConstructionFolderLightBulbOn = False; comp.isSketchFolderLightBulbOn = False
    print(name, 'look set')

def stage_shoot(name, views=None, w=1800, h=1200, prefix=''):
    des, comp = open_design(name); vp = app.activeViewport
    for n_ in ('form', 'f_skin', 'f_seat'):
        o_ = comp.bRepBodies.itemByName(n_)
        if o_: o_.isLightBulbOn = False
    ap_ = comp.bRepBodies.itemByName('shell').appearance
    r1 = add(comp, camera(10), 'ref_camera'); r2 = add(comp, box(71.2, 73.7, TOF_Y - 7.5, TOF_Y + 7.5, 0.9, 20.9), 'ref_tof')
    r1.appearance = ap_; r2.appearance = ap_
    out = ROOT + 'docs/record/concepts2/' + prefix + 'raw_' + NAMES[name]
    for v in (views or VIEWS):
        d_, up = VIEWS[v]; cam = vp.camera; cam.isSmoothTransition = False
        cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        n = math.sqrt(sum(x * x for x in d_))
        cam.target = adsk.core.Point3D.create(-0.5, 0, 1.0)
        cam.eye = adsk.core.Point3D.create(-0.5 + 40 * d_[0] / n, 40 * d_[1] / n, 1.0 + 40 * d_[2] / n)
        cam.upVector = adsk.core.Vector3D.create(*up); vp.camera = cam; vp.fit(); adsk.doEvents(); vp.refresh(); adsk.doEvents()
        app.userInterface.activeSelections.clear()
        o = adsk.core.SaveImageFileOptions.create(out + '_' + v + '.png')
        o.width, o.height, o.isAntiAliased, o.isBackgroundTransparent = w, h, True, True
        vp.saveAsImageFileWithOptions(o)
    r1.deleteMe(); r2.deleteMe()
    print(name, 'views saved')

def stage_export(name):
    """CFD exterior first (outer form plus hubs, no spline-on-spline boolean), then only the three printed parts stay in the file."""
    import os
    des, comp = open_design(name); t0 = time.time(); n = NAMES[name]; folder = ROOT + 'cad/concepts2/' + n + '/'; os.makedirs(folder, exist_ok=True)
    em = des.exportManager
    def stl(body, path):
        o = em.createSTLExportOptions(body, path); o.isBinaryFormat = True; o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh; return em.execute(o)
    t = tb().copy(comp.bRepBodies.itemByName('form'))
    for u in hub_units(comp): fuse(t, u)
    cfd = add(comp, t, 'cfd_tmp'); ok = stl(cfd, folder + n + '_cfd.stl'); adsk.doEvents(); print('cfd lumps', cfd.shells.count, 'stl', ok); cfd.deleteMe()
    for x in ('form', 'f_skin', 'f_seat'):
        o = comp.bRepBodies.itemByName(x)
        if o: o.deleteMe()
    for bn, sfx in (('shell', '_frame'), ('cap', '_canopy'), ('tray', '_tray')): stl(comp.bRepBodies.itemByName(bn), folder + n + sfx + '.stl')
    print('f3d', em.execute(em.createFusionArchiveExportOptions(folder + n + '.f3d')))
    print('step', em.execute(em.createSTEPExportOptions(folder + n + '.step', comp)), 'bodies', [q.name for q in comp.bRepBodies], 's', round(time.time() - t0, 1))

def stage_finish(name):
    """Opens the range-sensor window to its full 45 deg field, checks USB-C reach with the cap off, re-exports and re-shoots."""
    import os
    des, comp = open_design(name); t0 = time.time(); n = NAMES[name]; folder = ROOT + 'cad/concepts2/' + n + '/'; em = des.exportManager
    sh = comp.bRepBodies.itemByName('shell'); ap = sh.appearance; t = tb().copy(sh); sh.deleteMe()
    minus(t, pill(66.0, 95.0, TOF_Y, 9.9, ZCAM + 2.0, 4.4)); sh = add(comp, t, 'shell'); sh.appearance = ap
    usb = box(-6.25, 6.25, -90.0, -51.4, 13.25, 20.2); u = tb().copy(usb); common(u, tb().copy(sh))
    print(name, 'USB-C plug path against the frame, cap off, mm3:', round(u.volume * 1000, 2))
    if comp.bRepBodies.itemByName('form'):
        stage_export(name)
    else:
        o = em.createSTLExportOptions(sh, folder + n + '_frame.stl'); o.isBinaryFormat = True; o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh; em.execute(o)
        em.execute(em.createFusionArchiveExportOptions(folder + n + '.f3d')); em.execute(em.createSTEPExportOptions(folder + n + '.step', comp))
    stage_shoot(name)
    g_ = {x: round(comp.bRepBodies.itemByName(x).volume * 1.24, 3) for x in ('shell', 'cap', 'tray')}
    print(name, 'final g', g_, 'frame+cap', round(g_['shell'] + g_['cap'], 3), 'all', round(sum(g_.values()), 3), 'bodies', [q.name for q in comp.bRepBodies], 's', round(time.time() - t0, 1))

def rebuild_a(name):
    stage_form(name); stage_inlets(name); stage_fields(name)
def rebuild_b(name):
    stage_parts(name); stage_skirt(name); stage_hubs(name); stage_tray(name); stage_detail(name); stage_look(name)
    des, comp = open_design(name)
    for n in ('shell', 'cap', 'tray'):
        b_ = comp.bRepBodies.itemByName(n); print(n, round(b_.volume * 1.24, 3), 'g, lumps', b_.shells.count)

def overlaps(name):
    des, comp = open_design(name)
    P_ = {n: comp.bRepBodies.itemByName(n) for n in ('shell', 'cap', 'tray')}
    for a_, c_ in (('shell', 'tray'), ('cap', 'tray')):
        x = tb().copy(P_[a_]); y = tb().copy(P_[c_]); tb().booleanOperation(x, y, ISECT)
        out = []
        for s_ in x.shells:
            bb = s_.boundingBox; out.append((round(s_.volume * 1000, 2), [round(v * 10, 1) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]))
        print(a_, c_, sorted(out, key=lambda q: -q[0])[:8])

import builtins as _b
LOGFILE = HERE + 'build_log.txt'
def print(*a):
    _b.print(*a); open(LOGFILE, 'a').write(' '.join(str(x) for x in a) + '\n')
def lumps(name, part):
    des, comp = open_design(name); b = comp.bRepBodies.itemByName(part); L = []
    for s in b.shells:
        bb = s.boundingBox; L.append((round(s.volume * 1000, 1), [round(v * 10, 1) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]))
    print(part, 'lumps', sorted(L, key=lambda q: -q[0]))

def recap(name, dev_mm=0.02):
    """Re-tessellates the cap with a set chord deviation so that its mesh closes."""
    des, comp = open_design(name); em = des.exportManager; n = NAMES[name]
    o = em.createSTLExportOptions(comp.bRepBodies.itemByName('cap'), ROOT + 'cad/concepts2/' + n + '/' + n + '_canopy.stl'); o.isBinaryFormat = True
    o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementCustom
    o.surfaceDeviation = dev_mm / 10; o.normalDeviation = math.radians(8); o.maximumEdgeLength = 0.25; o.aspectRatio = 12
    print(name, 'cap stl', em.execute(o))
