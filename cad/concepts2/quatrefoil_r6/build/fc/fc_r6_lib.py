# Quatrefoil r6, FreeCAD headless: shared solids. mm; x forward, y left, z up, bed z = 0.
import sys, json, math, time
sys.dont_write_bytecode = True
BUILD = '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/build/'
sys.path.insert(0, BUILD); sys.path.insert(0, ROOT_STUDY := '/path/to/pursuit_drone/hardware/carrier_f/studies/rev_f')
import FreeCAD as App, Part
from r6_layout import *
R5 = ROOT + 'cad/concepts2/quatrefoil_r5/'
V = App.Vector
def bx(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def zc(x, y, z0, z1, r): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))
def cy(a, b, r):
    a, b = V(*a), V(*b); return Part.makeCylinder(r, (b - a).Length, a, b - a)
def prism(pts, z0, z1): return Part.Face(Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(*pts[0], z0)])).extrude(V(0, 0, z1 - z0))
def read(p):
    s = Part.Shape(); s.read(p); return s
def tube(q, r):
    s = None
    for a, b in zip(q[:-1], q[1:]):
        u = cy(a, b, r); s = u if s is None else s.fuse(u)
    for p in q[1:-1]: s = s.fuse(Part.makeSphere(r, V(*p)))
    return s
def photo():
    """Matrix outline, sockets and points from layout_check.py (photo mm, +/-0.3 est), placed at MATRIX, in frame axes."""
    import os; c = os.getcwd(); os.chdir(ROOT + 'hardware/carrier_f')
    import layout_check as L; os.chdir(c)
    o, s, f, h = L.place(D.MATRIX['arrow_deg'], *D.MATRIX['centre']); g = lambda p: (p[0], 2.0 - p[1])
    return [g(p) for p in o.simplify(0.02).exterior.coords[:-1]], {k: [g(p) for p in v.exterior.coords[:-1]] for k, v in s.items()}, {k: g(p) for k, p in f.items()}
def matrix(grow=0.0):
    """Envelopes: PCB, all-over top parts, sockets, the plug and lead-bend room under each socket, dampers, screw heads. Heights (est)."""
    o, sk, f = photo(); m = {}
    pcb = prism(o, ZMU, ZMU + PCB_T); top = prism(o, ZMU + PCB_T, ZM1)
    for x, y in MPOSTS:
        pcb = pcb.cut(zc(x, y, ZMU - 1, ZMU + 2, 1.8)); top = top.cut(zc(x, y, ZMU, ZM1 + 1, 2.6))
    m['matrix_pcb'], m['matrix_top_env'] = pcb, top
    for k, p in sk.items():
        m['socket_' + k] = prism(p, ZMU - SOCK_H, ZMU); m['plugroom_' + k] = prism(p, 0.0, ZMU - SOCK_H)
    for i, (x, y) in enumerate(MPOSTS):
        m['damper_%d' % i] = zc(x, y, ZMU - DAMP, ZMU + PCB_T + DAMP, 2.5).cut(zc(x, y, 0, 20, 0.8))
        m['screw_%d' % i] = zc(x, y, ZMU + PCB_T + DAMP, ZMU + PCB_T + DAMP + 0.9, 1.3)
    return m
def carrier():
    c = read(STEP_FILE); c.translate(V(0, 2.0, ZCU)); return c
def xiao():
    d = 0.1                                    # X1 X2 centre Y 40.40, was 40.50: +0.1 in frame y
    s = bx(-8.9, 8.9, fy(51.0) + d, fy(30.0) + d, ZCT + 11, ZCT + 12)
    for b in (bx(-8.89, -6.35, fy(49.4) + d, fy(31.6) + d, ZCT + 7.42, ZCT + 11), bx(6.35, 8.89, fy(49.4) + d, fy(31.6) + d, ZCT + 7.42, ZCT + 11),
              bx(-6.5, 6.5, fy(44) + d, fy(31) + d, ZCT + 12, ZCT + 14), bx(-4.5, 4.5, fy(51.9) + d, fy(44.5) + d, ZCT + 12, ZCT + 15.2)): s = s.fuse(b)
    return s
