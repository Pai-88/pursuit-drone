# Quatrefoil r5, FreeCAD headless (freecadcmd): shared helpers. mm; x forward, y left, z up, bed z = 0. Frame axes as r3.
import FreeCAD as App, Part, Mesh, math, json, time, os
ROOT = '/Users/paing/Documents/pursuit_drone/'
R3 = ROOT + 'cad/concepts2/quatrefoil_r3/'; R4 = ROOT + 'cad/concepts2/quatrefoil_r4/'; R5 = ROOT + 'cad/concepts2/quatrefoil_r5/'
FC = R5 + 'build/fc/'
SRC_FRAME = R3 + 'drawings/model/quatrefoil_r3_frame.step'      # Fusion export of the r3 frame (quatrefoil_r4/build/r4_pololu.py, stage export)
S_ = 114.0 / 2 / math.sqrt(2)
MOTORS = [(S_, S_, 45.0), (-S_, S_, 135.0), (-S_, -S_, 225.0), (S_, -S_, 315.0)]
HUB_R, HUB_Z, SPOKE_R0, RI, RP, ZPROP, MOTOR_R = 7.05, 1.6, 6.95, 26.25, 25.4, 11.6, 6.75
LOGF = FC + 'fc_log.txt'


def log(*a):
    s = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    open(LOGF, 'a').write(s + '\n'); print(s, flush=True)


def read_step(p):
    s = Part.Shape(); s.read(p); return s


def kind(f):
    s = f.Surface; n = type(s).__name__
    if n == 'Cylinder':
        c = s.Center; return ('cyl', round(s.Radius, 3), c.x, c.y)
    if n == 'Plane':
        if abs(s.Axis.z) > 0.999: return ('zpl', round(f.BoundBox.ZMin, 3))
        return ('vpl',)
    return (n,)


def ancestors(sh):
    a = {}
    for i, f in enumerate(sh.Faces):
        for e in f.Edges:
            a.setdefault(e.hashCode(), set()).add(i)
    return a


def pts(e, n=5):
    return [e.valueAt(e.FirstParameter + (e.LastParameter - e.FirstParameter) * t / (n - 1)) for t in range(n)]


def hub_of(p):
    return min(range(4), key=lambda i: math.hypot(p.x - MOTORS[i][0], p.y - MOTORS[i][1]))


def classify(sh, anc=None):
    """Spoke-root edges (one face a spoke surface, 15 mm or more across; fillet faces are smaller), by the faces each edge joins and its position about its motor axis: rim, top, duct, end (not filleted)."""
    anc = anc or ancestors(sh); out = []
    for j, e in enumerate(sh.Edges):
        fs = anc.get(e.hashCode(), set())
        if len(fs) != 2: continue
        ks = [kind(sh.Faces[i]) for i in fs]
        spk = [i for i in fs if kind(sh.Faces[i])[0] == 'BSplineSurface' and sh.Faces[i].BoundBox.DiagonalLength > 15.0]   # a spoke face runs hub to duct, 19 mm
        if len(spk) != 1: continue
        oth = [kind(sh.Faces[i]) for i in fs if i != spk[0]]
        if len(oth) != 1: continue
        o = oth[0]; P_ = pts(e); h = hub_of(P_[2]); m = MOTORS[h]
        r = [math.hypot(p.x - m[0], p.y - m[1]) for p in P_]; z = [p.z for p in P_]
        c = None
        if o[0] == 'cyl' and abs(o[1] - HUB_R) < 0.01 and max(z) <= HUB_Z + 0.01: c = 'rim'
        elif o[0] == 'zpl' and abs(o[1] - HUB_Z) < 0.01 and min(r) >= SPOKE_R0 - 0.02 and max(r) < 10.0: c = 'top'
        elif o[0] == 'cyl' and abs(o[1] - RI) < 0.01 and max(z) < 6.0: c = 'duct'
        elif o[0] == 'vpl' and min(r) > SPOKE_R0 - 0.02 and max(r) < 7.0: c = 'end'
        if c:
            mid = P_[2]; ang = (math.degrees(math.atan2(mid.y - m[1], mid.x - m[0])) - m[2]) % 360.0
            out.append(dict(idx=j, cls=c, hub=h + 1, len=round(e.Length, 4), mid=[round(mid.x, 3), round(mid.y, 3), round(mid.z, 3)],
                            r=[round(min(r), 3), round(max(r), 3)], z=[round(min(z), 3), round(max(z), 3)], ang_from_motor_axis_dir=round(ang, 1)))
    return out


def fillet(sh, edges_r):
    """edges_r: [(edge index 0-based, radius)], one OpenCASCADE fillet (BRepFilletAPI_MakeFillet through Part::Fillet)."""
    doc = App.newDocument('fil'); b = doc.addObject('Part::Feature', 'base'); b.Shape = sh
    f = doc.addObject('Part::Fillet', 'fil'); f.Base = b; f.Edges = [(i + 1, r, r) for i, r in edges_r]
    doc.recompute(); s = f.Shape.copy(); ok = (not s.isNull()) and f.isValid()
    App.closeDocument(doc.Name)
    if not ok or len(s.Solids) != 1 or not s.isValid(): return None
    return s


def mesh_volume(s, dev=0.01):
    m = Mesh.Mesh(); m.addFacets(s.tessellate(dev)); return m.Volume


def summary(s):
    return dict(valid=s.isValid(), closed=s.isClosed(), solids=len(s.Solids), shells=len(s.Shells), faces=len(s.Faces), edges=len(s.Edges))


# ---------------------------------------------------------------- Pololu 3417 (VL53L5CX carrier) on the r4 tray: the solids of
# quatrefoil_r4/build/r4_pololu.py stage_build, same numbers (Pololu 0J1873 and 0J1997, mil), as OpenCASCADE solids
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
V = App.Vector
def bx(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def cy(a, b, r):
    a, b = V(*a), V(*b); return Part.makeCylinder(r, (b - a).Length, a, b - a)
def p2f(u, v): return YS + v - VS, ZS + US - u
def pololu_solids():
    y0, y1 = YS - VS, YS + L_ - VS; z0, z1 = ZS + US - W_, ZS + US; xf = XB + T_; out = {}
    pcb = bx(XB, xf, y0, y1, z0, z1)
    for u, v in HOLES:
        y, z = p2f(u, v); pcb = pcb.cut(cy((XB - 1, y, z), (xf + 1, y, z), HOLE_R))
    for n, (u, v) in PINS.items():
        y, z = p2f(u, v); pcb = pcb.cut(cy((XB - 1, y, z), (xf + 1, y, z), 20 * MIL))
    out['module_pcb'] = pcb
    out['module_sensor'] = bx(xf, xf + CHIP[2], YS - CHIP[0], YS + CHIP[0], ZS - CHIP[1], ZS + CHIP[1])
    vp0, vp1 = 0.9, L_ - 0.9
    parts = bx(xf, xf + PART_H, YS + vp0 - VS, YS + vp1 - VS, z0, ZS + US - 2.3)
    parts = parts.cut(bx(xf - .1, xf + 2, YS - CHIP[0] - KEEP, YS + CHIP[0] + KEEP, ZS - CHIP[1] - KEEP, ZS + CHIP[1] + KEEP))
    for u, v in HOLES:
        y, z = p2f(u, v); parts = parts.cut(cy((xf - 1, y, z), (xf + 3, y, z), 2.05))
    out['module_parts'] = parts
    sy, sz = p2f(*HOLES[0])
    out['m2_screw'] = cy((xf + .005, sy, sz), (xf + 2.0, sy, sz), 1.9).fuse(cy((XB - 3.98, sy, sz), (xf + .01, sy, sz), .79)).removeSplitter()
    Lp = {}
    for n, (px, py) in PADS.items():
        u, v = PINS[n]; y, z = p2f(u, v); dy, dz = RING_OFF[n]
        Lp[n] = [(px, py, 3.9), (px + .1, py, 5.5), (16.2, -14.2, RING[2]), (17.6, RING[1], RING[2]), (19.0, RING[1], RING[2]), (RING[0], RING[1] + dy, RING[2] + dz), (69.8, y, z), (xf, y, z)]
    for n, q in Lp.items():
        w = None
        for a, b in zip(q[5:-1], q[6:]):
            u_ = cy(a, b, WIRE_R4); w = u_ if w is None else w.fuse(u_)
        out['wire_' + n] = w.fuse(Part.makeSphere(WIRE_R4, V(*q[6]))).removeSplitter()
    trunk = None; q = Lp['SCL'][:5] + [RING]
    for a, b in zip(q[:-1], q[1:]):
        u_ = cy(a, b, .85); trunk = u_ if trunk is None else trunk.fuse(u_)
    out['range_lead_trunk'] = trunk.removeSplitter()
    return out
