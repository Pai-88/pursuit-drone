# Quatrefoil r5: copy of quatrefoil_r3/build/r3_build.py, paths moved to r5. The r5 run is r5_run.py: r3 master solids imported, spoke-root
# fillets added there (fillet_set). Changed here: stage_cfd fuses those fillets ('roots_added') and the Pololu 3417 of the r4 tray.
# PURSUIT-1 Quatrefoil r3: staged Fusion build. Run after r5_lib.py in the same namespace. mm; x forward, y left, z up, bed z = 0.
import builtins as _b, traceback as _tb
_L = {}
exec(open(HERE + 'r5_layout.py').read(), _L)
for _k in ('XD', 'XF', 'XR', 'PW', 'PACK_L', 'XCAM', 'CAM_Y', 'ZCAM', 'PIVOT', 'TOF_X', 'TOF_Y', 'TOF_Z', 'MAI', 'FLOW', 'WIRE',
           'ZCU', 'ZCT', 'ZM0', 'ZM1', 'ZP0', 'ZP1', 'CARRIER', 'POSTS', 'ZF0', 'ZF1', 'XN', 'XT', 'WIRE_R', 'RANGE_PADS', 'RING_Y', 'RING_Z', 'RING_X', 'PLUG_PAST', 'BEND_MIN', 'MOUTH_Y', 'STEP_FILE', 'fy', 'range_path'):
    globals()[_k] = _L[_k]
b2f = _L['b2f']
D_PLACED = {k: (v[1], v[2]) for k, v in _L['D'].PLACED.items()}
NAME = 'quatrefoil_r5'
ZL0 = ZP0 - 0.8                 # pack ledge underside
Z_PIN = 12.0                    # tail pin axis
ZLUG = 10.0                     # cap lug and tray stop start here, 1.25 below the pin bore
FL_UP = 0.3                     # inner flare cone raised so the 45 deg flare wall stays 0.8 thick
BOSS = [(sx * 19.6, sy * 19.6) for sx in (1, -1) for sy in (1, -1)]
LOGFILE = HERE + 'build_log.txt'


def print(*a):
    _b.print(*a)
    open(LOGFILE, 'a').write(' '.join(str(x) for x in a) + '\n')


def body(comp, n): return comp.bRepBodies.itemByName(n)


def drop(comp, *names):
    for n in names:
        o = comp.bRepBodies.itemByName(n)
        if o: o.deleteMe()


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
    k = zcyl(mx, my, -2.0, 12.6, RI + 0.77)                   # inboard duct wall 0.77; the outline still sits on RW
    fuse(k, cyl((mx, my, 12.6), (mx, my, 13.6), RI + 0.77, 27.38), cyl((mx, my, 13.6), (mx, my, 14.3), 27.38, 28.75), cyl((mx, my, 14.3), (mx, my, 42.0), 30.05, 30.4))
    return k


def stage_form():
    """Outer form. The rim edge is rounded first on the clean top loop; the undercut below the flare is cut afterwards."""
    des, comp = open_design(NAME); clear(comp); d = outlines(); t0 = time.time()
    u_ = extrude_pts(comp, d['rim'], 6.0, 40.0); common(u_, field(comp, 'z'))
    b = add(comp, u_, 'form')
    top = max(b.faces, key=lambda f: f.area if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType else 0)
    done = 0
    for r in (0.35, 0.28, 0.2):
        try:
            fillet(comp, list(top.edges), r); done = r; break
        except Exception as ex:
            print('rim fillet', r, 'failed:', str(ex)[:70])
    t_ = tb().copy(b); b.deleteMe()
    U = extrude_pts(comp, d['ring'], 5.9, ZF1)
    minus(U, extrude_pts(comp, d['wall2p'], 5.0, ZF1 + 1.0), extrude_pts(comp, d['wall'], ZF0 - 0.05, ZF1, 45.0))   # the cone crosses wall and rim cleanly
    minus(t_, U)
    lo = extrude_pts(comp, d['wall2p'], 0.0, 6.05); common(lo, extrude_pts(comp, d['rim'], -1.0, 7.0)); fuse(t_, lo)
    b = add(comp, t_, 'form')
    print('form rim edge R', done, 'faces', b.faces.count, 'lumps', b.shells.count, 'g solid', round(b.volume * 1.24, 1), 's', round(time.time() - t0, 1))


def stage_inlets():
    des, comp = open_design(NAME); t0 = time.time()
    b = body(comp, 'form'); t = tb().copy(b); b.deleteMe()
    fp = funnel(comp)
    for m in MOTORS: minus(t, move(tb().copy(fp), m[0], m[1]))
    b = add(comp, t, 'form')
    print('inlets cut, form lumps', b.shells.count, 's', round(time.time() - t0, 1))


def stage_fields():
    des, comp = open_design(NAME); t0 = time.time(); drop(comp, 'f_skin', 'f_seat')
    a = add(comp, field(comp, 'skin'), 'f_skin'); a.isLightBulbOn = False
    c = add(comp, field(comp, 'seat'), 'f_seat'); c.isLightBulbOn = False
    print('fields s', round(time.time() - t0, 1))


def up(t, dz): return move(tb().copy(t), 0, 0, dz)


def stage_parts():
    """Hollow to a 0.8 skin; split on the one parting line. The cap rests on seats 0.1 below it, so no face of the cap touches the frame."""
    des, comp = open_design(NAME); d = outlines(); t0 = time.time(); drop(comp, 'shell', 'cap')
    c = extrude_pts(comp, d['rim_in'], ZF1 + FL_UP - 0.04, 40.0)
    fuse(c, extrude_pts(comp, d['inner2'], -1.0, ZF1 + FL_UP + 0.06))
    fl = extrude_pts(comp, d['inner'], ZF0 + FL_UP, ZF1 + FL_UP - 0.02, 45.0)
    common(fl, extrude_pts(comp, d['rim_in'], ZF0 - 0.5, ZF1 + FL_UP + 0.5))
    fuse(c, fl)
    skin = tb().copy(body(comp, 'f_skin')); seat = tb().copy(body(comp, 'f_seat'))
    common(c, tb().copy(skin))
    for m in MOTORS: minus(c, keep(m[0], m[1]))
    form = body(comp, 'form'); s0 = tb().copy(form); minus(s0, c)
    print('hollow done s', round(time.time() - t0, 1))
    cap = tb().copy(s0); common(cap, extrude_pts(comp, d['hatch'], 13.2, 40.0))
    minus(s0, extrude_pts(comp, d['hatch_gap'], 13.2, 40.0))
    ring = extrude_pts(comp, d['hatch_out'], 13.2, 40.0)
    minus(ring, extrude_pts(comp, d['hatch_seat'], 12.0, 41.0), box(XR - 1.2, XF + 1.2, -9.62, 9.62, 12, 41))
    common(ring, up(skin, 0.25)); minus(ring, up(seat, -0.1))      # seat stays 0.8 thick under the 0.1 gap
    gc = extrude_pts(comp, d['hatch_gap'], 12.5, 41.0); minus(gc, up(skin, -0.1)); minus(ring, gc)
    common(ring, extrude_pts(comp, d['rim_in'], 12.0, 41.0))
    tabs = None
    for xs in (-72, -44, -26, 26, 50):
        u = box(xs - 2.5, xs + 2.5, -40, 40, 12, 41); tabs = u if tabs is None else fuse(tabs, u)
    for ys in (-55, 40, 55):
        fuse(tabs, box(-20, 20, ys - 2.5, ys + 2.5, 12, 41))
    common(ring, tabs); fuse(s0, ring)
    a = add(comp, s0, 'shell'); k = add(comp, cap, 'cap'); form.isLightBulbOn = False
    print('shell g', round(a.volume * 1.24, 2), 'lumps', a.shells.count, '| cap g', round(k.volume * 1.24, 2), 'lumps', k.shells.count, '| s', round(time.time() - t0, 1))


def spoke_proto(comp, h, tmax=0.62, r0=6.95, r1=26.65):
    pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.yZConstructionPlane, L(r0)); pl = comp.constructionPlanes.add(pi)
    sk = comp.sketches.add(pl); sk.isComputeDeferred = True
    tc = 2 * tmax / h
    def th(s): return max(0.38, 5 * tc * h * (0.2969 * math.sqrt(s) - 0.126 * s - 0.3516 * s * s + 0.2843 * s ** 3 - 0.1015 * s ** 4)) if s > 0 else 0.0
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
        u = zcyl(0, 0, 0, 1.6, 7.05)
        fuse(u, rot_z(tb().copy(tall), a + 180), rot_z(tb().copy(low), a + 60), rot_z(tb().copy(low), a - 60))
        minus(u, zcyl(0, 0, -1, 3, 1.75))
        for k in (45, 165, 285):
            q = math.radians(a + k); minus(u, zcyl(3.3 * math.cos(q), 3.3 * math.sin(q), -1, 3, 0.9))
        pa = 0.0 if i in (0, 2) else 90.0
        for sg in (-1, 1):
            q = math.radians(pa); fuse(u, zcyl(sg * 4.5 * math.cos(q), sg * 4.5 * math.sin(q), 1.5, 2.6, 0.75))
        out.append(move(u, m[0], m[1]))
    return out


def stage_hubs():
    des, comp = open_design(NAME); t0 = time.time()
    sh = body(comp, 'shell'); t = tb().copy(sh); sh.deleteMe()
    for i, u in enumerate(hub_units(comp)):
        m = MOTORS[i]; fuse(t, u)
        minus(t, move(rot_z(box(25.2, 28.0, -1.3, 1.3, -1, 3.6), m[2] + 180 + 17.2), m[0], m[1]))
    for x, y in BOSS:                       # tray screw bosses on the inboard duct walls
        fuse(t, zcyl(x, y, 0.85, 4.5, 2.4))
    for x, y in BOSS:
        minus(t, zcyl(x, y, 0.5, 3.7, 0.55))
    a = add(comp, t, 'shell')
    print('with hubs and bosses: shell g', round(a.volume * 1.24, 2), 'lumps', a.shells.count, 's', round(time.time() - t0, 1))


DY = CARRIER['dy']
WINDOWS = [(XR + 1.3, -50.9, -11.5, 11.5), (-49.1, -29.9, -11.5, 11.5), (-28.1, -16.6, -11.5, 11.5), (-10.4, 10.4, -15.2 + DY, 15.4 + DY),
           (-14.6, 14.6, -45.8 + DY, -15.2 + DY), (-14.6, 14.6, 15.4 + DY, MAI['y0'] - 1.1), (-10.6, 10.6, MAI['y0'] + 0.8, MAI['y1'] - 0.2),
           (17.6, 29.9, -5.6, 5.6), (30.9, 39.1, -5.6, 5.6), (40.1, 52.4, -5.6, 5.6), (17.6, 52.4, 8.7, 11.5), (17.6, 52.4, -11.5, -8.7),
           (XF + 1.1, 62.8, -14.0, 16.0), (63.6, 70.0, -2.2, 16.2), (63.6, 70.2, -14.6, -4.4)]
HOOPS = (29.0, 46.5)


def wire_z(y):
    (x0, y0, z0), (x1, y1, z1) = WIRE
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def wire_x(y):
    (x0, y0, z0), (x1, y1, z1) = WIRE
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def wire_groove(yh):
    """Open-top cradle along the diagonal element; the skin above is its lid."""
    (x0, y0, z0), (x1, y1, z1) = WIRE; L_ = math.dist(WIRE[0], WIRE[1]); u = ((x1 - x0) / L_, (y1 - y0) / L_, (z1 - z0) / L_)
    c = (wire_x(yh), yh, wire_z(yh)); out = None
    for dz in (0.0, 0.35, 0.7, 1.05):
        q = cyl((c[0] - 3 * u[0], c[1] - 3 * u[1], c[2] - 3 * u[2] + dz), (c[0] + 3 * u[0], c[1] + 3 * u[1], c[2] + 3 * u[2] + dz), WIRE_R + 0.05)
        out = q if out is None else fuse(out, q)
    return out


def windows_cut(comp, d, grow=0.0):
    wn = None
    for a_, b_, c_, e_ in WINDOWS:
        u = box(a_ - grow, b_ + grow, c_ - grow, e_ + grow, -1, 2); wn = u if wn is None else fuse(wn, u)
    common(wn, extrude_pts(comp, d['tray_grow'] if grow else d['tray_in'], -2.0, 3.0))
    return wn


def stage_tray():
    """Service floor from below: carrier posts, pack cradle, shield, MaixCAM rails, flow cradle, camera cheeks, range channel, ELRS guide."""
    des, comp = open_design(NAME); d = outlines(); t0 = time.time(); drop(comp, 'tray')
    t = extrude_pts(comp, d['tray'], 0.0, 0.8)
    minus(t, windows_cut(comp, d))
    A = []
    for i, (X, Y) in enumerate(POSTS):                              # H5 and H6 are 3.0 mm posts (release mechanical check)
        x, y = b2f(X, Y); A.append(zcyl(x, y, 0, ZCU, 2.25 if i < 4 else 1.5))
    for xs, hw in d['bars']:
        for sg in (-1, 1):
            y0, y1 = sorted((sg * (hw - 0.8), sg * hw)); A.append(box(xs - 0.9, xs + 0.9, y0, y1, 0.4, ZP0))
    for sg in (-1, 1):
        y0, y1 = sorted((sg * 8.7, sg * 10.3)); le = box(XR - 0.6, XF + 1.0, y0, y1, ZL0, ZP0)
        for xs, hw in d['bars']:
            q0, q1 = sorted((sg * 10.0, sg * hw)); fuse(le, box(xs - 0.9, xs + 0.9, q0, q1, ZL0, ZP0))
        common(le, extrude_pts(comp, d['tray'], ZL0 - 1.0, ZP0 + 0.5)); A.append(le)
        for xg in (-66.0, -24.0, 31.0, 46.0):
            g0, g1 = sorted((sg * 9.6, sg * 10.4)); A.append(box(xg - 0.9, xg + 0.9, g0, g1, ZP0 - 0.1, ZP0 + 2.8))
    sh_ = box(-16.5, 16.5, -8.7, 8.7, ZL0, ZP0)                     # puncture shield over the Matrix, slotted for air
    minus(sh_, *[box(x_ - 2.6, x_ + 2.6, -7.0, 7.0, ZL0 - 1, ZP0 + 1) for x_ in (-11.0, -3.7, 3.7, 11.0)])
    A.append(sh_)
    A += [box(XD - 0.6, XD + 0.6, -9.4, 9.4, ZL0, ZP0 + 3.0), box(XF + 0.05, XF + 0.9, -9.4, 9.4, ZL0, ZP0 + 1.6),
          box(XR - 0.75, XR + 0.25, -9.4, 9.4, ZLUG, ZP0 + 3.0)]
    MT = MAI['pcb'][1] + 0.8; ym0, ym1 = MAI['y0'] - 0.9, MAI['y1'] + 0.05                    # MaixCAM slides in from the +y end of the tray; the frame wall closes it
    for sg in (-1, 1):
        a, b = sorted((sg * 11.6, sg * 12.5)); A.append(box(a, b, ym0, ym1, 0.4, MT))
        a, b = sorted((sg * 10.7, sg * 11.6)); A.append(box(a, b, ym0, ym1, 0.4, MAI['pcb'][0])); A.append(box(a, b, ym0, ym1, MAI['pcb'][1], MT))
    A.append(box(-12.5, 12.5, ym0, ym0 + 0.8, 0.4, MT))
    F = FLOW                                                        # flow sensor slides in from the rear before the carrier goes on
    for sg in (-1, 1):
        a, b = sorted((sg * (F['hw'] + 0.1), sg * (F['hw'] + 0.9))); A.append(box(F['x0'] - 0.6, F['x1'] + 0.9, a, b, 0.4, F['z1'] + 0.85))
        a, b = sorted((sg * (F['hw'] - 0.9), sg * (F['hw'] + 0.1))); A.append(box(F['x0'], F['x1'] + 0.9, a, b, F['z1'] + 0.05, F['z1'] + 0.85))
    A.append(box(F['x1'] + 0.05, F['x1'] + 0.85, -F['hw'] - 0.9, F['hw'] + 0.9, 0.4, F['z0'] + 4.2))
    for sg in (-1, 1):                                              # camera cheeks
        c0, c1 = sorted((CAM_Y + sg * 9.6, CAM_Y + sg * 10.8)); A.append(box(63.6, 70.8, c0, c1, 0.4, ZCAM + 3.4))
    yc = TOF_Y                                                      # range-sensor channel: backer frame, two grooved posts
    bk = box(TOF_X - 0.9, TOF_X - 0.05, yc - 11.0, yc + 11.0, 0.4, TOF_Z + 7.6)
    minus(bk, box(TOF_X - 1.0, TOF_X, yc - 7.0, yc + 7.0, 2.5, 14.5), box(TOF_X - 1.0, TOF_X, -3.3, -1.1, 8.8, 14.5)); A.append(bk)
    for sg in (-1, 1):
        a, b = sorted((yc + sg * 9.7, yc + sg * 11.0)); p = box(TOF_X - 0.9, TOF_X + 1.9, a, b, 0.4, TOF_Z + 7.5 + 0.6)
        g0, g1 = sorted((yc + sg * 9.6, yc + sg * 10.15)); minus(p, box(TOF_X - 0.05, TOF_X + 1.05, g0, g1, 0.8, 30)); A.append(p)
    for yh in HOOPS:                                                # ELRS wire guide
        zw = wire_z(yh)
        for sg in (-1, 1):
            a, b = sorted((sg * 12.5, sg * 13.3)); A.append(box(a, b, yh - 0.8, yh + 0.8, 0.4, 13.0))
        A.append(box(-13.3, 13.3, yh - 0.8, yh + 0.8, 12.2, 13.0))
        A.append(box(wire_x(yh) - 2.0, wire_x(yh) + 2.0, yh - 0.8, yh + 0.8, 12.2, zw + 0.35))
    for n_, xr in enumerate(RING_X):                                # printed rings carry the four range wires along the tray
        hw_ = 0.5 if n_ < 3 else 0.4
        rg = box(xr - hw_, xr + hw_, RING_Y - 1.85, RING_Y + 1.9, RING_Z - 2.0, RING_Z + 2.0)
        minus(rg, box(xr - 1, xr + 1, RING_Y - 1.05, RING_Y + 1.1, RING_Z - 1.2, RING_Z + 1.2)); A.append(rg)
        if n_ < 3: A.append(box(xr - hw_, xr + hw_, RING_Y + 1.85, -7.3, 5.8, 6.65))
        else: A += [box(xr - hw_, xr + hw_, RING_Y - 1.85, RING_Y - 1.05, 0.4, RING_Z - 1.9), box(xr - hw_, xr + hw_, RING_Y + 1.1, RING_Y + 1.9, 0.4, RING_Z - 1.9)]
    fuse(t, *A)
    minus(t, *[zcyl(m[0], m[1], -2, 30, RW + 0.15) for m in MOTORS])
    cut = [cyl((XCAM + PIVOT, CAM_Y - 12, ZCAM), (XCAM + PIVOT, CAM_Y + 12, ZCAM), 1.15)]
    for X, Y in POSTS:
        x, y = b2f(X, Y); cut.append(zcyl(x, y, -1.0, ZCU + 1.0, 0.6))
    for x, y in BOSS: cut.append(zcyl(x, y, -1.0, 2.0, 0.85))
    for yh in HOOPS:
        cut.append(wire_groove(yh))
    minus(t, *cut)
    b = add(comp, t, 'tray')
    print('tray g', round(b.volume * 1.24, 3), 'lumps', b.shells.count, 's', round(time.time() - t0, 1))


def arc_prism(m, ri, ro, hw, z0, z1):
    arc = zcyl(0, 0, z0, z1, ro); minus(arc, zcyl(0, 0, z0 - 1, z1 + 1, ri)); common(arc, box(28, 40, -hw, hw, z0 - 1, z1 + 1))
    rc = (ri + ro) / 2; q0 = math.asin(hw / rc); e = (ro - ri) / 2
    fuse(arc, zcyl(rc * math.cos(q0), rc * math.sin(q0), z0, z1, e), zcyl(rc * math.cos(q0), -rc * math.sin(q0), z0, z1, e))
    rot_z(arc, m[2] + 180); move(arc, m[0], m[1]); return arc


def cone_cut(o, dirn, s0, s1, r0, half_deg):
    a = (o[0] + dirn[0] * s0, o[1] + dirn[1] * s0, o[2] + dirn[2] * s0); b = (o[0] + dirn[0] * s1, o[1] + dirn[1] * s1, o[2] + dirn[2] * s1)
    return cyl(a, b, r0, r0 + (s1 - s0) * math.tan(math.radians(half_deg)))


EYE = dict(r0=6.95, s0=3.0, s1=14.0)
TOF_EYE = dict(r0=5.4, s0=0.05, s1=7.0)
VENT_X, VENT_Y0, VENT_Y1, VENT_W = 5.6, 14.5, 26.0, 1.6


def slot_prism(x, y0, y1, w, z0, z1):
    p = box(x - w / 2, x + w / 2, y0, y1, z0, z1)
    return fuse(p, zcyl(x, y0, z0, z1, w / 2), zcyl(x, y1, z0, z1, w / 2))


def vents(c, skin):
    """Four identical slots seen from above. Each has a floor 1.2 under the skin. On -y the floor is a louvre hung from its ends, so air
    leaves past its long edges; on +y the floor is a closed pocket, so the cooling path stays Matrix to the -y exits."""
    for sx in (-1, 1):
        x = sx * VENT_X; hw_ = (VENT_W + 1.0) / 2
        minus(c, slot_prism(x, -VENT_Y1, -VENT_Y0, VENT_W, 10, 41))
        st = slot_prism(x, -VENT_Y1, -VENT_Y0, VENT_W + 1.0, 12, 41); common(st, up(skin, -1.2)); minus(st, up(skin, -2.0)); fuse(c, st)
        for y0_, y1_ in ((-VENT_Y1 - 1.75, -VENT_Y1 - 0.88), (-VENT_Y0 + 0.88, -VENT_Y0 + 1.75)):
            p_ = box(x - 0.8, x + 0.8, y0_, y1_, 12, 41); common(p_, up(skin, 0.2)); minus(p_, up(skin, -2.0)); fuse(c, p_)
        pad = slot_prism(x, VENT_Y0, VENT_Y1, VENT_W + 1.6, 12, 41); common(pad, up(skin, 0.2)); minus(pad, up(skin, -2.0)); fuse(c, pad)
        pk = slot_prism(x, VENT_Y0, VENT_Y1, VENT_W, 10, 41); minus(pk, up(skin, -1.2)); minus(c, pk)
    return c


def stage_detail():
    """Sensor eyes, the cooling exits, nose tongues and the tail pin."""
    des, comp = open_design(NAME); t0 = time.time()
    sh, cp, tr = body(comp, 'shell'), body(comp, 'cap'), body(comp, 'tray')
    s, c, y_ = tb().copy(sh), tb().copy(cp), tb().copy(tr); sh.deleteMe(); cp.deleteMe(); tr.deleteMe()
    skin = tb().copy(body(comp, 'f_skin')); form = body(comp, 'form')
    q = math.radians(10.0); ax = (math.cos(q), 0.0, math.sin(q))
    eye = cone_cut((XCAM + PIVOT, CAM_Y, ZCAM), ax, EYE['s0'], EYE['s1'], EYE['r0'], 0.0)      # one clean bore that clears the lens at every tilt
    tof = cone_cut((TOF_X + 2.5, TOF_Y, TOF_Z), (1.0, 0.0, 0.0), TOF_EYE['s0'], TOF_EYE['s1'], TOF_EYE['r0'], 0.0)
    minus(s, eye, tof)
    vents(c, skin)
    print('eyes and vents s', round(time.time() - t0, 1))
    for sg in (-1, 1):                      # nose tongues follow the skin, 0.2 under the frame
        y0, y1 = sorted((sg * 2.0, sg * 10.0))
        t1 = box(XF + 0.2, XF + 1.1, y0, y1, 15, 41); common(t1, up(skin, 0.25)); minus(t1, up(skin, -1.15))
        t2 = box(XF + 1.05, XF + 2.5, y0, y1, 15, 41); common(t2, up(skin, -0.2)); minus(t2, up(skin, -1.15))
        fuse(c, t1, t2)
    lug = box(XR - 1.65, XR - 0.8, -5.0, 5.0, ZLUG, 30.0); common(lug, up(skin, 0.3)); fuse(c, lug)
    pin_bore = lambda: cyl((-125.0, 0, Z_PIN), (XR + 0.3, 0, Z_PIN), 1.25)
    minus(s, pin_bore(), cyl((-95.0, 0, Z_PIN), (-83.25, 0, Z_PIN), 2.4)); minus(c, pin_bore()); minus(y_, pin_bore())
    a, b, e = add(comp, s, 'shell'), add(comp, c, 'cap'), add(comp, y_, 'tray')
    g = [round(q_.volume * 1.24, 3) for q_ in (a, b, e)]
    print('shell', g[0], 'cap', g[1], 'tray', g[2], 'sum', round(sum(g), 3), 'lumps', a.shells.count, b.shells.count, e.shells.count, 's', round(time.time() - t0, 1))


def tilted(t, deg):
    if deg:
        m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(-deg), D(0, 1, 0), P(XCAM + PIVOT, CAM_Y, ZCAM)); tb().transform(t, m)
    return t


def adapter_body():
    """Camera adapter: flat plate the board tapes to, window for its back parts, two bars to the M2 pivot. Top corners cut to swing past the inlet walls."""
    x0, x1 = XCAM - 1.5, XCAM - 0.5                 # 0.5 foam tape between plate and board back
    a = box(x0, x1, CAM_Y - 8.2, CAM_Y + 8.2, ZCAM - 8.0, ZCAM + 8.0)
    fuse(a, box(x0, x1, CAM_Y - 9.4, CAM_Y + 9.4, ZCAM - 2.6, ZCAM + 2.6))
    minus(a, box(x0 - 1, x1 + 1, CAM_Y - 5.5, CAM_Y + 5.5, ZCAM - 5.5, ZCAM + 5.5))
    for sg in (-1, 1):
        c = box(x0 - 1, x1 + 1, -2.13, 2.13, -2.13, 2.13); m = adsk.core.Matrix3D.create(); m.setToRotation(math.pi / 4, D(1, 0, 0), P(0, 0, 0)); tb().transform(c, m)
        minus(a, move(c, 0, CAM_Y + sg * 8.2, ZCAM + 8.0))
    xp = XCAM + PIVOT
    for sg in (-1, 1):
        y0, y1 = sorted((CAM_Y + sg * 8.3, CAM_Y + sg * 9.4))
        fuse(a, box(x0, xp - 1.2, y0, y1, ZCAM - 2.6, ZCAM + 2.6), box(xp - 1.25, xp, y0, y1, ZCAM - 1.7, ZCAM + 1.7), cyl((xp, y0, ZCAM), (xp, y1, ZCAM), 1.7))
    minus(a, cyl((xp, CAM_Y - 11, ZCAM), (xp, CAM_Y + 11, ZCAM), 0.8))
    return a


def pin_body():
    """Printed T-pin along x: the head sits in a recess in the tail."""
    p = cyl((XR - 0.1, 0, Z_PIN), (-84.3, 0, Z_PIN), 1.15)
    fuse(p, cyl((-83.3, 0, Z_PIN), (-84.3, 0, Z_PIN), 2.3), box(-85.0, -84.25, -2.2, 2.2, Z_PIN - 0.6, Z_PIN + 0.6))
    return p


def retainer_body():
    """XIAO retainer: 3.0 mm feet on H5 and H6 share the carrier screws; one column each side rises beside the module, a bridge crosses above the USB-C."""
    Yc = b2f(0, CARRIER['holes']['H5'][1])[1]; hx = abs(CARRIER['holes']['H5'][0]); zt0, zt1 = ZCT + 15.25, ZCT + 16.05
    r = box(-10.05, 10.05, Yc - 2.1, Yc + 2.6, zt0, zt1)
    for sg in (-1, 1):
        fuse(r, zcyl(sg * hx, Yc, ZCT, ZCT + 1.2, 1.5))
        a, b = sorted((sg * 9.25, sg * 10.6)); fuse(r, box(a, b, Yc - 1.0, Yc + 2.6, ZCT + 0.3, ZCT + 1.2))
        a, b = sorted((sg * 9.25, sg * 10.05)); fuse(r, box(a, b, Yc + 1.25, Yc + 2.6, ZCT + 0.3, zt1))
    for sg in (-1, 1):
        a, b = sorted((sg * 9.0, sg * hx))                         # the inboard half of the foot stands 0.3 off the socket pads
        minus(r, zcyl(sg * hx, Yc, ZCT - 1, ZCT + 3, 0.75), zcyl(sg * hx, Yc, zt0 - 1, zt1 + 1, 1.2), box(a, b, Yc - 1.6, Yc + 1.6, ZCT - 0.1, ZCT + 0.3))
    return r


def stage_small():
    des, comp = open_design(NAME); t0 = time.time(); drop(comp, 'adapter', 'tail_pin', 'xiao_retainer')
    a = add(comp, tilted(adapter_body(), 10), 'adapter'); p = add(comp, pin_body(), 'tail_pin'); r = add(comp, retainer_body(), 'xiao_retainer')
    print('adapter g', round(a.volume * 1.24, 3), 'pin g', round(p.volume * 1.24, 3), 'retainer g', round(r.volume * 1.24, 3), 'lumps', a.shells.count, p.shells.count, r.shells.count, 's', round(time.time() - t0, 1))


def camera_block(tilt):
    x0 = XCAM
    b = box(x0, x0 + 1, CAM_Y - 8, CAM_Y + 8, ZCAM - 8, ZCAM + 8)
    fuse(b, box(x0 + 1, x0 + 5.5, CAM_Y - 6, CAM_Y + 6, ZCAM - 6, ZCAM + 6), cyl((x0 + 5.5, CAM_Y, ZCAM), (x0 + 14.5, CAM_Y, ZCAM), 6))
    return tilted(b, tilt)


def carrier_block(comp):
    pts = [b2f(*p) for p in CARRIER['outline']]
    segs = [[list(pts[i]), None, list(pts[(i + 1) % len(pts)])] for i in range(len(pts))]
    t = extrude_pts(comp, segs, ZCU, ZCT)
    for X, Y in list(CARRIER['slots'].values()) + [tuple(CARRIER['holes'][k][:2]) for k in ('H5', 'H6')]:
        x, y = b2f(X, Y); minus(t, zcyl(x, y, ZCU - 1, ZCT + 1, 0.8))
    return t


def bought(comp, tilt=10):
    """True-size blocks of every bought part, in place. Values tagged (est) in the layout table stay blocks until measured."""
    e = {}
    e['matrix'] = box(-14.75, 14.75, -14.75, 14.75, ZM0, ZM1)
    e['pack_front'] = box(XD + 33.3 - 32.5, XD + 33.3 + 32.5, -9.25, 9.25, ZP0 + 0.5, ZP0 + 9.5)
    e['pack_rear'] = box(XD - 33.3 - 32.5, XD - 33.3 + 32.5, -9.25, 9.25, ZP0 + 0.5, ZP0 + 9.5)
    xi = box(-8.9, 8.9, fy(51.0), fy(30.0), ZCT + 11.0, ZCT + 12.0)      # PCB, stack from the spec height table (est)
    fuse(xi, box(-8.89, -6.35, fy(49.4), fy(31.6), ZCT + 7.42, ZCT + 11.0), box(6.35, 8.89, fy(49.4), fy(31.6), ZCT + 7.42, ZCT + 11.0),
         box(-6.5, 6.5, fy(44.0), fy(31.0), ZCT + 12.0, ZCT + 14.0), box(-4.5, 4.5, fy(51.9), fy(44.5), ZCT + 12.0, ZCT + 15.2))
    e['xiao'] = xi
    if 'release_20261123d' not in STEP_FILE:                            # release d carries its own fuse models
        for k in ('F1', 'F2'):
            x, y = b2f(*D_PLACED[k]); e['fuse_' + k] = box(x - 1.3, x + 1.3, y - 3.05, y + 3.05, ZCT, ZCT + 2.2)
    mc = box(-11.5, 11.5, MAI['y0'], MAI['y1'], MAI['pcb'][0], MAI['pcb'][1])
    fuse(mc, box(-10.6, 10.6, MAI['y0'] + 0.9, MAI['y1'] - 0.9, MAI['z0'], MAI['pcb'][0] + 0.01), box(-10.6, 10.6, MAI['y0'], MAI['y1'], MAI['pcb'][1] - 0.01, MAI['z1'])); e['maixcam'] = mc
    e['camera'] = camera_block(tilt)
    fl = box(FLOW['x0'], FLOW['x1'], -FLOW['hw'], FLOW['hw'], FLOW['z0'], FLOW['z1']); e['flow'] = fl
    rs = box(TOF_X, TOF_X + 1.0, TOF_Y - 10, TOF_Y + 10, TOF_Z - 7.5, TOF_Z + 7.5); fuse(rs, box(TOF_X + 1.0, TOF_X + 2.5, TOF_Y - 3.2, TOF_Y + 3.2, TOF_Z - 1.5, TOF_Z + 1.5)); e['range'] = rs
    for i, m in enumerate(MOTORS):                                       # the two hub pins seat in holes in the motor base
        mo = zcyl(m[0], m[1], 1.6, 10.8, 6.75); pa = math.radians(0.0 if i in (0, 2) else 90.0)
        for sg in (-1, 1): minus(mo, zcyl(m[0] + sg * 4.5 * math.cos(pa), m[1] + sg * 4.5 * math.sin(pa), 1.5, 2.7, 0.8))
        e['motor_%d' % (i + 1)] = mo
    for k in ('J6', 'J5', 'J3'):                                         # mated plug past the socket mouth (est length)
        x = b2f(D_PLACED[k][0], 0)[0]; e['plug_' + k] = box(x - 3.5, x + 3.5, fy(MOUTH_Y + PLUG_PAST), fy(MOUTH_Y + 0.03), ZCT + 0.3, ZCT + 2.6)
    q_ = range_path()
    rl = None
    for i_ in range(len(q_) - 1):
        u_ = cyl(q_[i_], q_[i_ + 1], 0.85); rl = u_ if rl is None else fuse(rl, u_)
        if i_ < len(q_) - 2: fuse(rl, tb().createSphere(P(*q_[i_ + 1]), 0.085))
    e['range_lead'] = rl
    e['elrs_coax'] = cyl((8.0, 17.6 + DY - 2.0, ZM1 + 0.6), (WIRE[0][0], WIRE[0][1], WIRE[0][2]), 0.57)
    (x0, y0, z0), (x1, y1, z1) = WIRE
    e['elrs_wire'] = cyl((x0, y0, z0), (x1, y1, z1), WIRE_R)
    return e


def stage_step():
    """Import the released carrier STEP as one component and place it: board X = frame x, board Y = frame -y, underside on the posts."""
    des, comp = open_design(NAME); t0 = time.time()
    for i in range(comp.occurrences.count - 1, -1, -1):
        if comp.occurrences.item(i).component.name == 'asm_carrier_release': comp.occurrences.item(i).deleteMe()
    host = comp.occurrences.addNewComponent(adsk.core.Matrix3D.create()); host.component.name = 'asm_carrier_release'
    im = app.importManager; o = im.createSTEPImportOptions(STEP_FILE); o.isViewFit = False
    im.importToTarget(o, host.component)
    bs = [b for b in host.component.allOccurrences for b in b.bRepBodies] + list(host.component.bRepBodies)
    lo = [min(bbx(b)[k] for b in bs) * 10 for k in range(3)]; hi = [max(bbx(b)[k + 3] for b in bs) * 10 for k in range(3)]
    print('carrier STEP bodies', len(bs), 'bbox as imported', [round(v, 2) for v in lo], [round(v, 2) for v in hi], 's', round(time.time() - t0, 1))


def stage_place():
    """Bakes the released carrier into frame axes as one flat component of named bodies (occurrence moves do not persist in a direct design)."""
    des, comp = open_design(NAME)
    host = [o for o in comp.occurrences if o.component.name == 'asm_carrier_release'][0]
    if host.component.allOccurrences.count == 0:
        print('carrier already in frame axes, bodies', host.component.bRepBodies.count); return
    temp = step_bodies(comp); host.deleteMe()
    o = comp.occurrences.addNewComponent(adsk.core.Matrix3D.create()); o.component.name = 'asm_carrier_release'
    for k, x in temp.items():
        b = o.component.bRepBodies.add(x); b.name = k
    q = [bbx(b) for b in o.component.bRepBodies]
    print('carrier placed, bodies', len(q), 'bbox', [round(min(v[i] for v in q) * 10, 2) for i in range(3)], [round(max(v[i + 3] for v in q) * 10, 2) for i in range(3)])


PRINTED = ('shell', 'cap', 'tray', 'adapter', 'tail_pin', 'xiao_retainer')


def stage_asm():
    """Bought parts as named components in this design, printed parts stay as root bodies."""
    des, comp = open_design(NAME); t0 = time.time(); m = adsk.core.Matrix3D.create()
    for i in range(comp.occurrences.count - 1, -1, -1):
        if comp.occurrences.item(i).component.name != 'asm_carrier_release': comp.occurrences.item(i).deleteMe()
    for k, t in bought(comp).items():
        o = comp.occurrences.addNewComponent(m); o.component.name = 'asm_' + k; b = o.component.bRepBodies.add(t); b.name = k
    print('assembly components', comp.occurrences.count, 's', round(time.time() - t0, 1))


def bbx(b):
    q = b.boundingBox; return (q.minPoint.x, q.minPoint.y, q.minPoint.z, q.maxPoint.x, q.maxPoint.y, q.maxPoint.z)


def bb_hit(a, b, g=0.0):
    return all(a[i] < b[i + 3] + g and b[i] < a[i + 3] + g for i in range(3))


def step_bodies(comp):
    """Released carrier STEP bodies as temporary solids in frame axes."""
    host = [o for o in comp.occurrences if o.component.name == 'asm_carrier_release'][0]; out = {}; m = adsk.core.Matrix3D.create()
    if host.component.allOccurrences.count == 0:
        return {b.name: tb().copy(b) for b in host.component.bRepBodies}
    m.translation = D(-15.0, 8.0 + DY / 10, ZCU / 10)
    for n_, o in enumerate(host.component.allOccurrences):
        for b in o.bRepBodies:
            x = tb().copy(b); tb().transform(x, m); out['cr_%02d_%s' % (n_, o.name.split(':')[0][:18])] = x
    return out


def stage_clash(tilts=(10,)):
    """Every pair of parts, by true boolean after a bounding-box filter."""
    des, comp = open_design(NAME); t0 = time.time(); bad = []; n = 0; np_ = 0; nf = 0
    for tilt in tilts:
        P_ = {k: tb().copy(body(comp, k)) for k in PRINTED}
        if tilt != 10:
            m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(-(tilt - 10)), D(0, 1, 0), P(XCAM + PIVOT, CAM_Y, ZCAM)); tb().transform(P_['adapter'], m)
        P_.update(bought(comp, tilt)); P_.update(step_bodies(comp))
        for k_ in ('J6', 'J5', 'J3'):                                     # the room kept free for each lead to bend
            x_ = b2f(D_PLACED[k_][0], 0)[0]; P_['bend_' + k_] = box(x_ - 3.0, x_ + 3.0, fy(MOUTH_Y + PLUG_PAST + BEND_MIN), fy(MOUTH_Y + PLUG_PAST + 0.03), ZCT + 0.3, ZCT + 6.0)
        ks = list(P_); B_ = {k: bbx(P_[k]) for k in ks}
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                if tilt != 10 and 'camera' not in (ks[i], ks[j]) and 'adapter' not in (ks[i], ks[j]): continue
                if ks[i].startswith('cr_') and ks[j].startswith('cr_'): continue
                if {ks[i], ks[j]} == {'elrs_coax', 'elrs_wire'}: continue
                n += 1
                if not bb_hit(B_[ks[i]], B_[ks[j]]): continue
                np_ += 1
                x = tb().copy(P_[ks[i]]); y = tb().copy(P_[ks[j]])
                try:
                    ok = tb().booleanOperation(x, y, ISECT); v = x.volume * 1000 if ok else 0.0; nf += (0 if ok else 1)
                except Exception as ex:
                    v = -1.0
                if v > 0.005 or v < 0:
                    qb = bbx(x) if v > 0 else (0,) * 6
                    bad.append((tilt, ks[i], ks[j], round(v, 3), [round(u * 10, 1) for u in qb]))
    print('pairs', n, 'boolean-tested', np_, 'boolean returned false', nf, 'clashes', len(bad), 's', round(time.time() - t0, 1))
    for r in bad: print('  clash', r)


def go(*stages):
    """Runs without yielding to the event loop, so no other Fusion job can run while this design is active, then hands the active document back."""
    prev = app.activeDocument
    try:
        for s in stages:
            f, a = (s, ()) if isinstance(s, str) else (s[0], tuple(s[1:]))
            globals()[f](*a)
        print('DONE', '+'.join(x if isinstance(x, str) else x[0] for x in stages))
    except Exception:
        print('FAILED', _tb.format_exc()[-900:]); print('DONE with error')
    finally:
        if prev.isValid and app.activeDocument.name != prev.name: prev.activate()


VIEWS = {'iso': ((1.0, -0.82, 0.62), (0, 0, 1)), 'front': ((1, 0, 0.0), (0, 0, 1)), 'side': ((0, -1, 0.0), (0, 0, 1)),
         'top': ((0, 0, 1), (1, 0, 0)), 'under': ((0.55, -0.62, -0.72), (0, 0, 1))}


def all_shown(comp):
    out = [body(comp, n) for n in PRINTED]
    for o in comp.occurrences:
        out += list(o.bRepBodies)
        for q in o.childOccurrences: out += list(q.bRepBodies)
    return out


def stage_look():
    des, comp = open_design(NAME)
    lib = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count) if 'Appearance' in app.materialLibraries.item(i).name][0]
    ap = None
    for a in des.appearances:
        if a.name == 'PURSUIT matte': ap = a
    if ap is None:
        ap = des.appearances.addByCopy(lib.appearances.itemByName('Plastic - Matte (Gray)'), 'PURSUIT matte')
    pr = ap.appearanceProperties
    pr.itemById('opaque_albedo').value = adsk.core.Color.create(86, 90, 96, 255)
    pr.itemById('surface_roughness').value = 0.55
    for b in all_shown(comp): b.appearance = ap
    for n in ('form', 'f_skin', 'f_seat'):
        o = body(comp, n)
        if o: o.isLightBulbOn = False
    w = [o for o in comp.occurrences if o.component.name == 'asm_elrs_wire']
    comp.isOriginFolderLightBulbOn = False; comp.isConstructionFolderLightBulbOn = False; comp.isSketchFolderLightBulbOn = False
    print('look set on', len(all_shown(comp)), 'bodies')


def stage_shoot(views=None, w=1800, h=1200):
    des, comp = open_design(NAME); vp = app.activeViewport
    out = ROOT + 'cad/concepts2/quatrefoil_r5/pictures/raw_' + NAME
    for v in (views or VIEWS):
        d_, up_ = VIEWS[v]; cam = vp.camera; cam.isSmoothTransition = False
        cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        n = math.sqrt(sum(x * x for x in d_))
        cam.target = adsk.core.Point3D.create(-0.5, 0, 1.0)
        cam.eye = adsk.core.Point3D.create(-0.5 + 40 * d_[0] / n, 40 * d_[1] / n, 1.0 + 40 * d_[2] / n)
        cam.upVector = adsk.core.Vector3D.create(*up_); vp.camera = cam; vp.fit(); vp.refresh()
        app.userInterface.activeSelections.clear()
        o = adsk.core.SaveImageFileOptions.create(out + '_' + v + '.png')
        o.width, o.height, o.isAntiAliased, o.isBackgroundTransparent = w, h, True, True
        vp.saveAsImageFileWithOptions(o)
    print('views saved', list(views or VIEWS))


FOLDER = ROOT + 'cad/concepts2/quatrefoil_r5/'
OUT_NAMES = {'shell': 'frame', 'cap': 'cap', 'tray': 'tray', 'adapter': 'camera_adapter', 'tail_pin': 'tail_pin', 'xiao_retainer': 'xiao_retainer'}


def write_stl(em, b, path, dev=0.03, edge=6.0):
    """Fusion's High preset first; the custom deviation only if a part's mesh does not close (checked after export)."""
    o = em.createSTLExportOptions(b, path); o.isBinaryFormat = True
    if dev is None:
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    else:
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementCustom
        o.surfaceDeviation = dev / 10; o.normalDeviation = math.radians(14); o.maximumEdgeLength = edge / 10; o.aspectRatio = 18
    return em.execute(o)


def stage_export(extra):
    """Printed parts to the design folder; bought parts as meshes for the ray and clearance checks."""
    import os
    des, comp = open_design(NAME); em = des.exportManager; os.makedirs(extra, exist_ok=True); t0 = time.time()
    for k, v in OUT_NAMES.items(): write_stl(em, body(comp, k), FOLDER + NAME + '_' + v + '.stl', dev=None)
    for o in comp.occurrences:
        for b in o.bRepBodies: write_stl(em, b, extra + b.name.replace(' ', '_') + '.stl', dev=None)
    g = {k: round(body(comp, k).volume * 1.24, 3) for k in PRINTED}
    c = {}
    for k in PRINTED:
        p = body(comp, k).physicalProperties.centerOfMass; c[k] = [round(p.x * 10, 3), round(p.y * 10, 3), round(p.z * 10, 3)]
    json.dump({'g': g, 'com': c}, open(HERE + 'body_mass.json', 'w'))
    print('exported', g, 's', round(time.time() - t0, 1))


def overlap(a, b):
    x = tb().copy(a); y = tb().copy(b)
    if not bb_hit(bbx(x), bbx(y)): return 0.0
    try:
        return x.volume * 1000 if tb().booleanOperation(x, y, ISECT) else 0.0
    except Exception:
        return -1.0


def stage_proof():
    """Cap removal by rigid motion, tail-pin path, USB-C plug path and the key clearances, all from the CAD bodies."""
    des, comp = open_design(NAME); t0 = time.time()
    cap = body(comp, 'cap'); O = {k: tb().copy(body(comp, k)) for k in ('shell', 'tray', 'adapter', 'xiao_retainer', 'tail_pin')}
    O.update(bought(comp, 10)); O.update(step_bodies(comp)); pin_free = {k: v for k, v in O.items() if k != 'tail_pin'}
    H = json.load(open(HERE + 'heights.json')); xs = H['XS']; i0 = min(range(len(xs)), key=lambda i: abs(xs[i] - (XF + 1.2))); zp = max(H['z'][i0])
    pv = P(XF + 1.2, 0, zp); print('cap pivot x', round(XF + 1.2, 2), 'z', round(zp, 2))
    def rotated(deg, dx=0.0, dz=0.0):
        c = tb().copy(cap); m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(deg), D(0, 1, 0), pv); tb().transform(c, m)
        if dx or dz: move(c, dx, 0, dz)
        return c
    core = {k: v for k, v in pin_free.items() if not k.startswith('cr_') and not k.startswith('motor') and not k.startswith('plug')}
    def worst(c, parts):
        r = [(round(overlap(c, v), 3), k) for k, v in parts.items()]; r = [q for q in r if q[0] != 0.0]
        return sorted(r, reverse=True)[:3]
    bad_ = 0
    for deg in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15):
        r_ = worst(rotated(deg), core); bad_ += len(r_); print(' pin out, cap tilted', deg, 'deg:', r_ or 'clear')
    for dx in (0.3, 0.6, 0.9):
        r_ = worst(rotated(15, -dx), core); bad_ += len(r_); print(' at 15 deg, slid back', dx, 'mm:', r_ or 'clear')
    for dz in (0.5, 1, 2, 3, 5, 10, 20, 30):
        r_ = worst(rotated(15, -0.9, dz), core); bad_ += len(r_); print(' slid back 0.9, lifted', dz, 'mm:', r_ or 'clear')
    print('cap removal path: positions with any overlap =', bad_)
    pth = cyl((-125.0, 0, Z_PIN), (XR - 0.1, 0, Z_PIN), 1.15); parts = dict(pin_free); parts['cap'] = tb().copy(cap)
    print('tail pin swept path overlaps mm3:', worst(pth, parts) or 'none', '| pin tip to rear pack mm', round((XD - 33.3 - 32.5) - (XR - 0.1), 2))
    usb = box(-6.25, 6.25, -90.0, fy(51.95), ZCT + 10.35, ZCT + 16.85); parts = {k: v for k, v in pin_free.items() if k != 'xiao'}
    print('USB-C plug path, cap off, overlaps mm3:', worst(usb, parts) or 'none')
    mm = app.measureManager; S_ = body(comp, 'shell'); out = {}
    host = [o for o in comp.occurrences if o.component.name == 'asm_carrier_release'][0]
    pcb = [b for b in host.bRepBodies if 'carrier_PCB' in b.name][0]
    print('carrier PCB to frame, min distance mm', round(mm.measureMinimumDistance(pcb, S_).value * 10, 3))
    for b in host.bRepBodies:
        if 'JST' in b.name: print(' socket', b.name, 'to frame mm', round(mm.measureMinimumDistance(b, S_).value * 10, 3))
    for o in comp.occurrences:
        if o.component.name.startswith('asm_plug'):
            for b in o.bRepBodies: print(' mated plug envelope', b.name, 'to frame mm', round(mm.measureMinimumDistance(b, S_).value * 10, 3))
    print('proof s', round(time.time() - t0, 1))


def stage_capdiag():
    des, comp = open_design(NAME); t0 = time.time(); cap = body(comp, 'cap')
    O = {k: tb().copy(body(comp, k)) for k in ('shell', 'tray', 'adapter', 'xiao_retainer')}; bb = bought(comp, 10)
    for k in ('pack_front', 'pack_rear', 'matrix', 'camera'): O[k] = bb[k]
    H = json.load(open(HERE + 'heights.json')); xs = H['XS']; i0 = min(range(len(xs)), key=lambda i: abs(xs[i] - (XF + 1.2))); zp = max(H['z'][i0]); pv = P(XF + 1.2, 0, zp)
    def rot(deg, dx=0.0, dz=0.0):
        c = tb().copy(cap); m = adsk.core.Matrix3D.create(); m.setToRotation(math.radians(deg), D(0, 1, 0), pv); tb().transform(c, m)
        return move(c, dx, 0, dz) if (dx or dz) else c
    def hits(c):
        out = []
        for k, v in O.items():
            x = tb().copy(c); y = tb().copy(v)
            if bb_hit(bbx(x), bbx(y)) and tb().booleanOperation(x, y, ISECT) and x.volume > 1e-6:
                out.append((k, round(x.volume * 1000, 3), [round(u * 10, 1) for u in bbx(x)]))
        return out
    for d_ in (3, 4, 5, 6, 7): print('tilt', d_, hits(rot(d_)) or 'clear')
    for d_ in (8, 10, 12, 15):
        for s_ in (1, 2, 3, 4): print('tilt', d_, 'back', s_, hits(rot(d_, -s_)) or 'clear')
    print('diag s', round(time.time() - t0, 1))


def stage_cfd():
    """One closed geometry of the assembled aircraft for later CFD: skin with sensor bores and vents, ladder floor, and every part that shapes the internal flow."""
    des, comp = open_design(NAME); d = outlines(); t0 = time.time(); em = des.exportManager; drop(comp, 'cfd_tmp')
    skin = tb().copy(body(comp, 'f_skin')); form = body(comp, 'form')
    c = extrude_pts(comp, d['rim_in'], ZF1 + FL_UP - 0.04, 40.0); fuse(c, extrude_pts(comp, d['inner2'], -1.0, ZF1 + FL_UP + 0.06))
    fl = extrude_pts(comp, d['inner'], ZF0 + FL_UP, ZF1 + FL_UP - 0.02, 45.0); common(fl, extrude_pts(comp, d['rim_in'], ZF0 - 0.5, ZF1 + FL_UP + 0.5)); fuse(c, fl)
    common(c, tb().copy(skin))
    for m in MOTORS: minus(c, keep(m[0], m[1]))
    t = tb().copy(form); minus(t, c)
    for u in hub_units(comp): fuse(t, u)
    for x, y in BOSS: fuse(t, zcyl(x, y, 0.7, 4.5, 2.4))
    ra = body(comp, 'roots_added')                                   # r5: the spoke-root fillets, as added to the frame
    if ra: fuse(t, tb().copy(ra))
    q = math.radians(10.0)
    minus(t, cone_cut((XCAM + PIVOT, CAM_Y, ZCAM), (math.cos(q), 0.0, math.sin(q)), EYE['s0'], EYE['s1'], EYE['r0'], 0.0),
          cone_cut((TOF_X + 2.5, TOF_Y, TOF_Z), (1.0, 0.0, 0.0), TOF_EYE['s0'], TOF_EYE['s1'], TOF_EYE['r0'], 0.0))
    vents(t, skin)
    f_ = extrude_pts(comp, d['floor_cfd'], 0.01, 0.79); minus(f_, windows_cut(comp, d, 0.03)); fuse(t, f_)
    print('cfd skin and floor, lumps', t.shells.count if hasattr(t, 'shells') else '?', 's', round(time.time() - t0, 1))
    fuse(t, tb().copy(body(comp, 'tray')))
    e = 0.02; I = {}
    I['carrier'] = carrier_block(comp)
    for k in ('C1', 'C2', 'C3', 'C4'):
        x, y = b2f(*D_PLACED[k]); I['cap_' + k] = zcyl(x, y, ZCT - e, ZCU + 6.59, 3.15)
    for k in ('F1', 'F2'):
        x, y = b2f(*D_PLACED[k]); I['fuse_' + k] = box(x - 1.3, x + 1.3, y - 3.05, y + 3.05, ZCT - e, ZCT + 2.2)
    for sg in (-1, 1):
        a, b_ = sorted((sg * 6.35, sg * 8.89)); I['socket_%d' % sg] = box(a, b_, fy(49.49), fy(31.51), ZCT - e, ZCT + 7.4)
    for k in ('J6', 'J5', 'J3'):
        x = b2f(D_PLACED[k][0], 0)[0]; I['jst_' + k] = box(x - 3.0, x + 3.0, fy(MOUTH_Y), fy(MOUTH_Y - 4.95), ZCT - e, ZCU + 3.75)
        I['plug_' + k] = box(x - 3.5, x + 3.5, fy(MOUTH_Y + PLUG_PAST), fy(MOUTH_Y - 0.03), ZCT + 0.3, ZCT + 2.6)
    I['matrix'] = box(-14.75, 14.75, -14.75, 14.75, ZM0 - e, ZM1)
    for n_, (X, Y) in enumerate(POSTS):                                 # the carrier screws fill their pilots
        x, y = b2f(X, Y); I['screw_%d' % n_] = zcyl(x, y, 0.5, (ZM0 + 0.05) if n_ < 4 else (ZCT + 0.6), 0.9)
    I['pack_front'] = box(XD + 0.55, XF + 0.1, -9.45, 9.45, ZP0 - e, ZP1); I['pack_rear'] = box(XR + 0.2, XD - 0.55, -9.45, 9.45, ZP0 - e, ZP1)
    xi = box(-8.9, 8.9, fy(51.0), fy(30.0), ZCT + 11.0, ZCT + 12.0)
    fuse(xi, box(-8.89, -6.35, fy(49.4), fy(31.6), ZCT + 7.38, ZCT + 11.02), box(6.35, 8.89, fy(49.4), fy(31.6), ZCT + 7.38, ZCT + 11.02),
         box(-6.5, 6.5, fy(44.0), fy(31.0), ZCT + 11.98, ZCT + 14.0), box(-4.5, 4.5, fy(51.9), fy(44.5), ZCT + 11.98, ZCT + 15.2)); I['xiao'] = xi
    I['retainer'] = tb().copy(body(comp, 'xiao_retainer'))
    mc = box(-11.62, 11.62, MAI['y0'] - 0.92, MAI['y1'], MAI['pcb'][0] - e, MAI['pcb'][1]); fuse(mc, box(-10.6, 10.6, MAI['y0'] + 0.9, MAI['y1'] - 0.9, MAI['z0'], MAI['pcb'][0] + 0.01), box(-10.6, 10.6, MAI['y0'], MAI['y1'], MAI['pcb'][1] - 0.01, MAI['z1'])); I['maixcam'] = mc
    I['flow'] = box(FLOW['x0'], FLOW['x1'] + 0.1, -FLOW['hw'] - 0.12, FLOW['hw'] + 0.12, 0.75, FLOW['z1'] + 0.08)
    cm = camera_block(0); fuse(cm, box(XCAM - 0.55, XCAM + 0.1, CAM_Y - 8, CAM_Y + 8, ZCAM - 8, ZCAM + 8)); I['camera'] = tilted(cm, 10)
    I['adapter'] = tb().copy(body(comp, 'adapter')); I['camera_pivot'] = cyl((XCAM + PIVOT, CAM_Y - 10.5, ZCAM), (XCAM + PIVOT, CAM_Y + 10.5, ZCAM), 1.25)
    rs = box(TOF_X - 0.1, TOF_X + 1.0, TOF_Y - 10.2, TOF_Y + 10.2, TOF_Z - 7.6, TOF_Z + 7.5); fuse(rs, box(TOF_X + 0.98, TOF_X + 2.5, TOF_Y - 3.2, TOF_Y + 3.2, TOF_Z - 1.5, TOF_Z + 1.5))
    po = {b.name: b for o in comp.occurrences if o.component.name == 'asm_range_pololu3417' for b in o.bRepBodies}
    if po:                                                              # r5: the r4 tray carries the Pololu 3417 in place of the r3 range block
        for k_, b_ in po.items(): I['range_' + k_] = tb().copy(b_)
    else: I['range'] = rs
    for i, m in enumerate(MOTORS): I['motor_%d' % (i + 1)] = zcyl(m[0], m[1], 1.58, 10.8, 6.75)
    fail = []
    for k, u in I.items():
        keep_ = tb().copy(t)
        try:
            tb().booleanOperation(t, u, UNION); _v = t.volume
        except Exception as ex:
            fail.append((k, str(ex)[:60])); t = keep_
    b = add(comp, t, 'cfd_tmp')
    out = FOLDER + NAME + '_assembled_cfd.stl'; ok = write_stl(em, b, out, dev=None)
    voids = sum(1 for s in b.shells if s.isVoid)
    L_ = sorted((round(s.area * 100, 1), s.isVoid, [round(v * 10, 1) for v in (s.boundingBox.minPoint.x, s.boundingBox.minPoint.y, s.boundingBox.minPoint.z, s.boundingBox.maxPoint.x, s.boundingBox.maxPoint.y, s.boundingBox.maxPoint.z)]) for s in b.shells)
    print('assembled cfd: parts fused', len(I) - len(fail), 'failed', fail, '| shells', b.shells.count, 'voids', voids, 'smallest', L_[:4], '| stl', ok, 's', round(time.time() - t0, 1))
    b.deleteMe()


def stage_final():
    """Drops the construction bodies and writes the local master files. Nothing is saved to the cloud."""
    des, comp = open_design(NAME); em = des.exportManager; drop(comp, 'form', 'f_skin', 'f_seat', 'cfd_tmp')
    a = em.execute(em.createFusionArchiveExportOptions(FOLDER + NAME + '.f3d'))
    b = em.execute(em.createSTEPExportOptions(FOLDER + NAME + '_assembly.step', comp))
    print('f3d', a, 'step', b, 'root bodies', [q.name for q in comp.bRepBodies], 'components', comp.occurrences.count)
