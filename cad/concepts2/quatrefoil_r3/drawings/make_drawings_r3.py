# PURSUIT-1 Quatrefoil r3 printed parts: dimensioned TechDraw sheets, ASME Y14.5-2018, third angle, size B, exported by
# FreeCAD as PDF and SVG. Built on cad/frame_b/drawings/make_drawings.py (views, dimensions and export are done the same way).
#
#   DWG_SHEETS=n WINCHECK=<window-list program> python3 runfc.py make_drawings_r3.py 400     one sheet per process, Qt offscreen
#
#    n  file                       title                                 sheet
#    1  dwg_r3_frame               FRAME, QUATREFOIL BODY                1 of 6
#    2  dwg_r3_cap                 CAP, QUATREFOIL BODY                  2 of 6
#    3  dwg_r4_tray                TRAY, QUATREFOIL BODY, R4             3 of 6
#    4  dwg_r3_camera_adapter      ADAPTER, CAMERA                       4 of 6
#    5  dwg_r3_tail_pin            PIN, TAIL                             5 of 6
#    6  dwg_r3_xiao_retainer       RETAINER, XIAO                        6 of 6
#
# Reads the part STEPs in model/ exported from Fusion by quatrefoil_r4/build/r4_pololu.py (stage export, run 3; frame axes:
# x forward, y left, z up from the bed face, mm; the adapter at 0 deg camera tilt; the r4 tray as quatrefoil_r4_tray.step). Every dimension is a TechDraw dimension
# attached to model geometry and the number printed is the one FreeCAD measures; dwg_dims_r3.json lists each against
# the build-script value it should equal (r3_build.py, r3_layout.py, the carrier design). Feature control frames, datum
# feature symbols, centre marks, cutting-plane lines, view titles, notes and the title block are drawn into the sheet's
# own SVG template at page positions read from the views, so they sit on the features they refer to.
#
# Notes carried over from make_drawings.py: dimensions and templates render only through the GUI exporter; the Qt
# message handler is replaced (offscreen deadlock); the document is hidden, so no 3D view opens; any change to a view
# after its hidden-line removal reruns that removal at the next recompute.
import json, math, os, sys, threading, time, traceback

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "model")
OUT = os.environ.get("DWG_OUT", HERE)
SHEETS = [int(s) for s in os.environ.get("DWG_SHEETS", "5").replace(" ", "").split(",") if s]
NAMES = {1: "dwg_r3_frame", 2: "dwg_r3_cap", 3: "dwg_r4_tray", 4: "dwg_r3_camera_adapter", 5: "dwg_r3_tail_pin", 6: "dwg_r3_xiao_retainer"}
TITLES = {1: "FRAME, QUATREFOIL BODY", 2: "CAP, QUATREFOIL BODY", 3: "TRAY, QUATREFOIL BODY, R4", 4: "ADAPTER, CAMERA", 5: "PIN, TAIL", 6: "RETAINER, XIAO"}
N_SHEETS = 6
DATE, DRAWN, REV, SIZE, PROJECT = "2026-11-29", "PAING", "A", "B", "PURSUIT-1"
PW, PH = 431.8, 279.4                       # ASME Y14.1 size B, landscape
FONT, FN = 3.0, "Helvetica"
LOG = open(os.path.join(HERE, "make_drawings_r3.log"), "a", encoding="utf-8")
T0 = time.time()


def say(*a):
    LOG.write("%7.1f  " % (time.time() - T0) + " ".join(str(x) for x in a) + "\n"); LOG.flush()


WATCHDOG_S = float(os.environ.get("DWG_WATCHDOG", "380"))
threading.Timer(WATCHDOG_S, lambda: (say("WATCHDOG: %.0f s, giving up" % WATCHDOG_S), os._exit(3))).start()

import FreeCAD as App, Part, TechDraw   # noqa: E402
from FreeCAD import Vector as V          # noqa: E402

GUI = bool(App.GuiUp)
if GUI:
    import FreeCADGui as Gui, TechDrawGui   # noqa: E402
    from PySide import QtCore, QtGui        # noqa: E402
    QtCore.qInstallMessageHandler(lambda *a: None)

# ---------------------------------------------------------------- design values (r3_build.py, r3_layout.py, carrier design)
S = 114.0 / 2 / math.sqrt(2)                                    # motor axis |x| = |y|
MOTORS = [(S, S, 45.0), (-S, S, 135.0), (-S, -S, 225.0), (S, -S, 315.0)]
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0
XP = XCAM + PIVOT                                               # camera pivot axis x
TOF_X, TOF_Y, TOF_Z = 71.25, -10.2, 8.4
EYE_D, TOF_EYE_D = 2 * 6.95, 2 * 5.4
XR = -10.4 - 66.2                                               # rear bay end
Z_PIN = 12.0
ZCT = 3.3                                                       # carrier top face
H5X, H5Y = 10.7, -46.2                                          # carrier holes H5, H6 in frame axes
PARTS = json.load(open(os.path.join(MODEL, "parts.json")))
RHO = 1.24


def num(q):
    return float(getattr(q, "Value", q))


def read(name, prefix="quatrefoil_r3_"):
    s = Part.Shape(); s.read(os.path.join(MODEL, "%s%s.step" % (prefix, name))); return s.Solids[0]


def feature(doc, name, shape):
    o = doc.addObject("Part::Feature", name); o.Shape = shape; return o


# ---------------------------------------------------------------- pages and views (as make_drawings.py)
def pump(n=4, ms=25):
    if GUI:
        for _ in range(n):
            QtGui.QApplication.processEvents(); QtCore.QThread.msleep(ms)


def n_edges(view):
    try:
        return len(view.getVisibleEdges())
    except Exception:
        return -1


def settle(doc, views, timeout=90.0):
    doc.recompute()
    if not GUI:
        return
    t = time.time(); last = None; same = 0
    while time.time() - t < timeout:
        pump(4, 25)
        cur = [n_edges(v) for v in views]
        same = same + 1 if (cur == last and min(cur) > 0) else 0
        last = cur
        if same >= 6:
            break
    else:
        say("  settle: timeout, edge counts", last)
    doc.recompute(); pump(6, 25)


DUMPED = set()


def dump(tag, obj):
    if not os.environ.get("DWG_DUMP") or tag in DUMPED:
        return
    DUMPED.add(tag)
    say("  PROPS %s: %s" % (tag, ", ".join(sorted(obj.PropertiesList))))
    for k in obj.PropertiesList:
        try:
            en = obj.getEnumerationsOfProperty(k)
            if en:
                say("     enum %s.%s = %s (now %s)" % (tag, k, en, getattr(obj, k)))
        except Exception:
            pass


def style_view(v, lw, smooth=False, hidden=False):
    v.SmoothVisible = smooth; v.SeamVisible = False; v.IsoVisible = False
    v.HardHidden = hidden; v.SmoothHidden = False; v.SeamHidden = False; v.IsoHidden = False
    dump(v.TypeId, v)
    if GUI:
        vo = v.ViewObject
        dump(v.TypeId + ".ViewObject", vo)
        for k, val in (("LineWidth", lw), ("HiddenWidth", 0.25), ("IsoWidth", 0.18), ("ExtraWidth", 0.18),
                       ("KeepLabel", False), ("FaceTransparency", 100), ("FaceColor", (1.0, 1.0, 1.0)),
                       ("ArcCenterMarks", False), ("HorizCenterLine", False), ("VertCenterLine", False), ("ShowSectionLine", False)):
            if hasattr(vo, k):
                try:
                    setattr(vo, k, val)
                except Exception as e:
                    say("    view style %s: %s" % (k, e))


def hide(v):
    try:
        v.Visibility = False
    except Exception:
        pass
    if GUI:
        v.ViewObject.Visibility = False


def add_view(doc, page, name, src, direction, xdir, scale, x, y, lw=0.5, smooth=False, hidden=False):
    v = doc.addObject("TechDraw::DrawViewPart", name); page.addView(v)
    v.Source = src; v.Direction = V(*direction); v.XDirection = V(*xdir)
    v.ScaleType = "Custom"; v.Scale = scale; v.X, v.Y = x, y
    style_view(v, lw, smooth, hidden)
    return v


def add_section(doc, page, name, base, src, normal, origin, xdir, scale, x, y, symbol, lw=0.5):
    s = doc.addObject("TechDraw::DrawViewSection", name); page.addView(s)
    s.BaseView = base; s.Source = src
    s.SectionDirection = "Aligned"
    s.SectionNormal = V(*normal); s.SectionOrigin = V(*origin)
    s.Direction = V(*normal); s.XDirection = V(*xdir)
    s.SectionSymbol = symbol
    s.ScaleType = "Custom"; s.Scale = scale; s.X, s.Y = x, y
    style_view(s, lw)
    if GUI:
        for k, val in (("HatchColor", (0.0, 0.0, 0.0)), ("WeightPattern", 0.18), ("HatchScale", 0.5)):
            try:
                setattr(s.ViewObject, k, val)
            except Exception as e:
                say("    section style %s: %s" % (k, e))
    return s


class Geo:
    """Vertices and edges of a view in its own unscaled coordinates (x right, y up, origin at the view centre)."""

    def __init__(self, view, anchors=()):
        self.view = view
        self.verts = []
        while True:
            try:
                q = view.getVertexByIndex(len(self.verts))
            except Exception:
                break
            self.verts.append((q.X, q.Y))
        self.edges = []
        while True:
            try:
                self.edges.append(view.getEdgeByIndex(len(self.edges)))
            except Exception:
                break
        c = view.projectPoint(view.getGeometricCenter(), False)
        self.off = (-c.x, -c.y)
        if anchors:
            self.fix_origin(anchors)

    def raw(self, p):
        q = self.view.projectPoint(V(*p), False); return q.x, q.y

    def uv(self, p):
        x, y = self.raw(p); return x + self.off[0], y + self.off[1]

    def paper(self, p, dx=0.0, dy=0.0):
        s = self.view.Scale; u, v = self.uv(p); return u * s + dx, v * s + dy

    def page(self, p, dx=0.0, dy=0.0):
        """Absolute page position (mm, y up from the sheet's lower edge) of model point p."""
        a, b = self.paper(p, dx, dy); return num(self.view.X) + a, num(self.view.Y) + b

    def _hits(self, off, anchors, tol):
        n = 0
        for a in anchors:
            x, y = self.raw(a); x += off[0]; y += off[1]
            if any(abs(x - vx) < tol and abs(y - vy) < tol for vx, vy in self.verts):
                n += 1
        return n

    def fix_origin(self, anchors, tol=0.05):
        if self._hits(self.off, anchors, tol) < len(anchors):
            ax, ay = self.raw(anchors[0]); best = (0, self.off)
            for vx, vy in self.verts:
                off = (vx - ax, vy - ay); n = self._hits(off, anchors, tol)
                if n > best[0]:
                    best = (n, off)
            self.off = best[1]
            if best[0] < len(anchors):
                say("    origin of %s: only %d of %d anchors on vertices" % (self.view.Name, best[0], len(anchors)))
        dx = dy = 0.0; n = 0
        for a in anchors:
            x, y = self.uv(a)
            vx, vy = min(self.verts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
            if math.hypot(vx - x, vy - y) < tol:
                dx += vx - x; dy += vy - y; n += 1
        if n:
            self.off = (self.off[0] + dx / n, self.off[1] + dy / n)

    def fix_extent(self, bb):
        """Align on the drawn extent: the centre of the visible edges against the projected centre of the part's tight box
        (TechDraw centres a view on its own box, which for spline faces is not the tight one)."""
        pts = [(x, y, z) for x in (bb[0], bb[3]) for y in (bb[1], bb[4]) for z in (bb[2], bb[5])]
        uv = [self.raw(q) for q in pts]; sc = self.view.Scale; xs, ys = [], []
        for e in self.view.getVisibleEdges():
            b = e.BoundBox; xs += [b.XMin, b.XMax]; ys += [b.YMin, b.YMax]
        if not xs:
            say("    no visible edges to align %s" % self.view.Name); return
        cu = (min(u for u, v in uv) + max(u for u, v in uv)) / 2; cv = (min(v for u, v in uv) + max(v for u, v in uv)) / 2
        self.off = ((min(xs) + max(xs)) / 2 / sc - cu, (min(ys) + max(ys)) / 2 / sc - cv)

    def fix_circles(self, dia, pts, tol=0.02):
        """Align on circles of diameter dia whose centres are the model points pts."""
        cs = [(e.Curve.Center.x, e.Curve.Center.y) for e in self.edges if type(e.Curve).__name__ == "Circle" and abs(2 * e.Curve.Radius - dia) < tol]
        best = (0, None)
        for cx, cy in cs:
            for p_ in pts:
                rx, ry = self.raw(p_); off = (cx - rx, cy - ry)
                k = sum(1 for q in pts if any(math.hypot(self.raw(q)[0] + off[0] - a, self.raw(q)[1] + off[1] - b) < 0.02 for a, b in cs))
                if k > best[0]:
                    best = (k, off)
        if best[1] is None:
            say("    no circle of diameter %.2f to align %s" % (dia, self.view.Name)); return
        self.off = best[1]

    def vertex_at(self, x, y, tol=0.05, what=""):
        if not self.verts:
            return None
        i = min(range(len(self.verts)), key=lambda k: (self.verts[k][0] - x) ** 2 + (self.verts[k][1] - y) ** 2)
        d = math.hypot(self.verts[i][0] - x, self.verts[i][1] - y)
        if d > tol:
            say("    no vertex of %s within %.2f of view point (%.3f, %.3f) %s (nearest %.3f)" % (self.view.Name, tol, x, y, what, d))
            return None
        return "Vertex%d" % i

    def vertex(self, p, tol=0.05):
        x, y = self.uv(p)
        return self.vertex_at(x, y, tol, "= model %s" % (tuple(round(c, 3) for c in p),))

    def circle(self, dia, near, tol=0.02, ptol=0.05):
        x, y = self.uv(near); best = None
        for i, e in enumerate(self.edges):
            c = e.Curve
            if type(c).__name__ != "Circle" or abs(2 * c.Radius - dia) > tol:
                continue
            d = math.hypot(c.Center.x - x, c.Center.y - y)
            if d <= ptol and (best is None or e.Length > best[2]):
                best = ("Edge%d" % i, (c.Center.x, c.Center.y), e.Length)
        if best is None:
            say("    no circle of diameter %.2f at %s in %s" % (dia, tuple(round(c, 3) for c in near), self.view.Name))
            return None, None
        return best[0], best[1]

    def line(self, a, b, tol=0.05):
        (xa, ya), (xb, yb) = self.uv(a), self.uv(b)
        for i, e in enumerate(self.edges):
            if type(e.Curve).__name__ != "Line" or len(e.Vertexes) != 2:
                continue
            p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
            for (px, py, qx, qy) in ((p.x, p.y, q.x, q.y), (q.x, q.y, p.x, p.y)):
                if math.hypot(px - xa, py - ya) < tol and math.hypot(qx - xb, qy - yb) < tol:
                    return "Edge%d" % i
        say("    no straight edge %s to %s in %s" % (tuple(round(c, 3) for c in a), tuple(round(c, 3) for c in b), self.view.Name))
        return None


def cvert(view, geo, p):
    """Cosmetic vertex at model point p; returns its view point (read back after the next settle)."""
    x, y = geo.uv(p); view.makeCosmeticVertex(V(x, y, 0)); return (x, y)


def paper_box(view):
    xs, ys = [], []
    for e in view.getVisibleEdges():
        b = e.BoundBox; xs += [b.XMin, b.XMax]; ys += [b.YMin, b.YMax]
    if not xs:
        return None
    x0, y0 = num(view.X), num(view.Y)
    return x0 + min(xs), y0 + min(ys), x0 + max(xs), y0 + max(ys)


# ---------------------------------------------------------------- dimensions
RECORD = []


def style_dim(d, style="ASME Inlined"):
    if not GUI:
        return
    vo = d.ViewObject
    dump(d.TypeId + ".ViewObject", vo)
    for k, val in (("Fontsize", FONT), ("Font", FN), ("LineWidth", 0.25), ("Arrowsize", 2.6),
                   ("StandardAndStyle", style), ("GapFactorASME", 0.5), ("ArrowStyle", 0)):
        if hasattr(vo, k):
            try:
                setattr(vo, k, val)
            except Exception as e:
                say("    dim style %s: %s" % (k, e))


def add_dim(doc, page, sheet, label, view, kind, refs, x, y, key, expect, fmt="%.1f", basic=False, tol=None,
            style="ASME Inlined", match=0.002, note=None):
    """A TechDraw dimension between the named view sub-elements, text at paper position (x, y) from the view centre.
    basic: boxed (theoretically exact). tol: (over, under) strings printed as the limits, e.g. ("+0.10", "-0.25").
    key/expect: the build value the measured one should equal (dwg_dims_r3.json only)."""
    if any(r is None for r in refs):
        say("  SKIPPED dimension '%s': a reference was not found" % label)
        RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "measured": None, "expected_key": key,
                       "expected": expect, "shown": None, "status": "not drawn: reference not found"})
        return None
    d = doc.addObject("TechDraw::DrawViewDimension", "Dim"); page.addView(d)
    dump("DrawViewDimension", d)
    d.References2D = [(view, r) for r in refs]
    d.Type = kind
    d.FormatSpec = fmt; d.ShowUnits = False
    d.X, d.Y = x, y
    if basic:
        d.TheoreticalExact = True
    if tol and len(tol) == 1:                       # equal bilateral, printed as +/- value
        d.EqualTolerance = True; d.OverTolerance = float(tol[0]); d.FormatSpecOverTolerance = "%.1f"
    elif tol:
        d.EqualTolerance = False; d.ArbitraryTolerances = True
        d.OverTolerance = 0.1; d.UnderTolerance = -0.1
        d.FormatSpecOverTolerance = tol[0]; d.FormatSpecUnderTolerance = tol[1]
    style_dim(d, style)
    RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "obj": d, "expected_key": key, "expected": expect,
                   "tol": match, "note": note, "tolerance": ("+/-" + tol[0] if len(tol) == 1 else "%s / %s" % tol) if tol else ("basic" if basic else None)})
    return d


def extent(d, sheet, label, view, x, y, key, expect, fmt, match):
    if d is None:
        say("  SKIPPED extent dimension '%s'" % label); return
    d.X, d.Y = x, y; d.FormatSpec = fmt; d.ShowUnits = False; style_dim(d)
    RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "obj": d, "expected_key": key, "expected": expect,
                   "tol": match, "tolerance": "reference"})


def record(sheet, label, value, key, expect, match=0.002, shown=None):
    """A value printed in a callout drawn on the sheet (not a TechDraw dimension), read from the B-rep."""
    RECORD.append({"sheet": sheet, "label": label, "view": None, "type": "callout", "measured": round(value, 4),
                   "shown": shown, "expected_key": key, "expected": expect, "tol": match})


def close_record():
    out = []
    for r in RECORD:
        d = r.pop("obj", None); match = r.pop("tol", 0.002)
        if d is not None:
            raw = d.getRawValue()
            r["type"] = d.Type; r["measured"] = round(raw, 4)
            r["shown"] = (d.FormatSpec % raw).replace("⌀", "dia ").replace("°", " deg")
        if r.get("measured") is not None and "status" not in r:
            if r["expected"] is None:
                r["status"] = "reference only"
            else:
                r["difference"] = round(r["measured"] - r["expected"], 4)
                r["status"] = "match" if abs(r["measured"] - r["expected"]) <= match + 1e-9 else "MISMATCH"
        for k in ("note", "tolerance"):
            if not r.get(k):
                r.pop(k, None)
        out.append(r)
    return out


def write_dims(done):
    path = os.path.join(OUT, "dwg_dims_r3.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    rows = [r for r in old.get("dimensions", []) if r.get("sheet") not in done] + close_record()
    order = [NAMES[k] for k in sorted(NAMES)]
    rows.sort(key=lambda r: order.index(r["sheet"]) if r["sheet"] in order else 99)
    json.dump({"units": "mm (angles in degrees, masses in g)",
               "measured": "value returned by the TechDraw dimension object (getRawValue), not typed in; a callout value is "
                           "read from the B-rep face (cylinder radius) of the part STEP",
               "sources": {"model": "cad/concepts2/quatrefoil_r3/drawings/model/*.step (split_step.py)",
                           "expected": "cad/concepts2/quatrefoil_r3/build/r3_build.py, r3_layout.py, hardware/carrier/design.py"},
               "dimensions": rows}, open(path, "w"), indent=1)
    return rows


# ---------------------------------------------------------------- the sheet's own SVG template: frame, title block, annotations
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


W_EM = {".": .278, ",": .278, ":": .278, " ": .278, "/": .278, "-": .333, "(": .333, ")": .333, "+": .584, "±": .584,
        "°": .4, "I": .278, "J": .5, "M": .833, "W": .944, "1": .556}


def text_w(s, size):
    return sum(W_EM.get(ch, .556 if ch.isdigit() else (.667 if ch.isupper() else .5)) for ch in s) * size


class Svg:
    def __init__(self):
        self.el = []

    def T(self, x, y):
        return x, PH - y                     # page (y up) to template (y down)

    def line(self, a, b, w=0.25, dash=None, page=True):
        (x1, y1), (x2, y2) = (self.T(*a), self.T(*b)) if page else (a, b)
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.el.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="#000" stroke-width="%.2f" stroke-linecap="butt"%s/>' % (x1, y1, x2, y2, w, d))

    def poly(self, pts, w=0.25, fill="none", close=True, page=True):
        q = [self.T(*p) if page else p for p in pts]
        tag = "polygon" if close else "polyline"
        self.el.append('<%s points="%s" fill="%s" stroke="#000" stroke-width="%.2f" stroke-linejoin="miter"/>' % (tag, " ".join("%.3f,%.3f" % p for p in q), fill, w))

    def circle(self, c, r, w=0.25, fill="none", page=True, dash=None):
        x, y = self.T(*c) if page else c
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.el.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="%s" stroke="#000" stroke-width="%.2f"%s/>' % (x, y, r, fill, w, d))

    def path(self, d, w=0.25, fill="none"):
        self.el.append('<path d="%s" fill="%s" stroke="#000" stroke-width="%.2f"/>' % (d, fill, w))

    def text(self, x, y, s, size=FONT, anchor="start", bold=False, page=True):
        x, y = self.T(x, y) if page else (x, y)
        self.el.append('<text x="%.3f" y="%.3f" font-family="%s" font-size="%.2f" font-weight="%s" text-anchor="%s" fill="#000">%s</text>'
                       % (x, y, FN, size, "bold" if bold else "normal", anchor, esc(s)))

    # ---- GD&T, all in template coordinates (mm, y down)
    def dia_sym(self, x, yc, s=FONT):
        """Diameter symbol drawn as a circle with a slash; x at its left edge, yc the text's mid height. Returns its width."""
        r = 0.36 * s; cx = x + r + 0.15
        self.circle((cx, yc), r, 0.22, page=False)
        self.line((cx - 1.25 * r, yc + 1.25 * r), (cx + 1.25 * r, yc - 1.25 * r), 0.22, page=False)
        return 2 * r + 0.6

    def mmc_sym(self, x, yc, s=FONT):
        r = 0.5 * s; cx = x + r
        self.circle((cx, yc), r, 0.22, page=False)
        self.text(cx, yc + 0.34 * s * 0.8, "M", s * 0.8, "middle", page=False)
        return 2 * r + 0.3

    def char_sym(self, kind, cx, cy):
        k = 1.0
        if kind == "pos":
            self.circle((cx, cy), 1.45, 0.25, page=False)
            self.line((cx - 2.3, cy), (cx + 2.3, cy), 0.25, page=False); self.line((cx, cy - 2.3), (cx, cy + 2.3), 0.25, page=False)
        elif kind == "flat":
            self.poly([(cx - 2.3, cy + 1.0), (cx + 1.3, cy + 1.0), (cx + 2.3, cy - 1.0), (cx - 1.3, cy - 1.0)], 0.25, page=False)
        elif kind == "prof":
            self.path("M %.3f %.3f A 2.0 2.0 0 0 1 %.3f %.3f Z" % (cx - 2.0, cy + 1.0, cx + 2.0, cy + 1.0), 0.25)
        elif kind == "perp":
            self.line((cx, cy - 2.0), (cx, cy + 1.3), 0.25, page=False); self.line((cx - 2.2, cy + 1.3), (cx + 2.2, cy + 1.3), 0.25, page=False)
        elif kind == "par":
            self.line((cx - 1.6, cy + 1.6), (cx - 0.2, cy - 1.6), 0.25, page=False); self.line((cx + 0.2, cy + 1.6), (cx + 1.6, cy - 1.6), 0.25, page=False)
        return k

    def fcf(self, x, y, kind, tol, datums=(), dia=False, mmc=False, h=5.0, page=True):
        """Feature control frame, top-left corner at (x, y). Returns (width, height) in mm."""
        if page:
            x, y = self.T(x, y)
        cells = [6.0]
        wt = text_w(tol, FONT) + 2.4 + (2 * 0.36 * FONT + 0.6 if dia else 0) + (FONT + 0.6 if mmc else 0)
        cells.append(wt)
        cells += [5.0] * len(datums)
        wtot = sum(cells); yc = y + h / 2
        self.poly([(x, y), (x + wtot, y), (x + wtot, y + h), (x, y + h)], 0.3, page=False)
        xx = x
        for c in cells[:-1]:
            xx += c; self.line((xx, y), (xx, y + h), 0.3, page=False)
        self.char_sym(kind, x + 3.0, yc)
        xt = x + 6.0 + 1.2
        if dia:
            xt += self.dia_sym(xt, yc)
        self.text(xt, yc + 0.36 * FONT, tol, FONT, page=False); xt += text_w(tol, FONT) + 0.3
        if mmc:
            self.mmc_sym(xt, yc)
        xx = x + 6.0 + wt
        for dl in datums:
            self.text(xx + 2.5, yc + 0.36 * FONT, dl, FONT, "middle", page=False); xx += 5.0
        return wtot, h

    def datum(self, target, direction, letter, length=6.0, page=True):
        """Datum feature symbol: filled triangle with its base on target, stem along direction (unit, page axes y up), boxed letter."""
        tx, ty = self.T(*target) if page else target
        dx, dy = direction[0], -direction[1] if page else direction[1]
        n = math.hypot(dx, dy); dx, dy = dx / n, dy / n; px, py = -dy, dx
        hb, ht = 1.5, 2.6
        apex = (tx + dx * ht, ty + dy * ht)
        self.poly([(tx + px * hb, ty + py * hb), (tx - px * hb, ty - py * hb), apex], 0.2, "#000", page=False)
        end = (tx + dx * (ht + length), ty + dy * (ht + length))
        self.line(apex, end, 0.25, page=False)
        b = 2.6
        cx, cy = end[0] + dx * b, end[1] + dy * b
        self.poly([(cx - b, cy - b), (cx + b, cy - b), (cx + b, cy + b), (cx - b, cy + b)], 0.3, page=False)
        self.text(cx, cy + 0.36 * 3.2, letter, 3.2, "middle", page=False)

    def datum_on_fcf(self, x, y, letter, page=True):
        """Datum feature symbol hung under a feature control frame whose lower edge passes through (x, y)."""
        if page:
            x, y = self.T(x, y)
        self.poly([(x - 1.5, y), (x + 1.5, y), (x, y + 2.6)], 0.2, "#000", page=False)
        self.line((x, y + 2.6), (x, y + 4.0), 0.25, page=False)
        b = 2.6; cy = y + 4.0 + b
        self.poly([(x - b, cy - b), (x + b, cy - b), (x + b, cy + b), (x - b, cy + b)], 0.3, page=False)
        self.text(x, cy + 0.36 * 3.2, letter, 3.2, "middle", page=False)

    def leader(self, a, b, page=True, arrow=True, dot=False):
        """Leader from a (text end) to b (on the feature), arrowhead at b."""
        (x1, y1), (x2, y2) = (self.T(*a), self.T(*b)) if page else (a, b)
        self.line((x1, y1), (x2, y2), 0.25, page=False)
        if dot:
            self.circle((x2, y2), 0.45, 0.1, "#000", page=False)
        elif arrow:
            L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L; px, py = -uy, ux
            self.poly([(x2, y2), (x2 - ux * 2.6 + px * 0.45, y2 - uy * 2.6 + py * 0.45), (x2 - ux * 2.6 - px * 0.45, y2 - uy * 2.6 - py * 0.45)], 0.1, "#000", page=False)

    def centre_mark(self, c, r, ext=2.0, page=True, axes=((1, 0), (0, 1))):
        """ASME centre mark: a small cross at the centre, centre lines running ext past the circle."""
        cx, cy = self.T(*c) if page else c
        cm = min(0.9, max(0.5, 0.35 * r)); gap = 0.6
        for ax, ay in axes:
            self.line((cx - ax * cm, cy - ay * cm), (cx + ax * cm, cy + ay * cm), 0.2, page=False)
            for sg in (-1, 1):
                a0 = cm + gap; a1 = r + ext
                if a1 - a0 > 0.4:
                    self.line((cx + sg * ax * a0, cy + sg * ay * a0), (cx + sg * ax * a1, cy + sg * ay * a1), 0.2, page=False)

    def centre_line(self, a, b, page=True):
        self.line(a, b, 0.2, "5 0.8 1.2 0.8", page)

    def cut_line(self, a, b, letter, look, page=True):
        """Cutting-plane line a to b (page), arrows along look (unit, page axes) with the section letter."""
        (x1, y1), (x2, y2) = (self.T(*a), self.T(*b)) if page else (a, b)
        lx, ly = look[0], -look[1]
        self.line((x1, y1), (x2, y2), 0.5, "7 1.2 1.6 1.2 1.6 1.2", page=False)
        for (x, y) in ((x1, y1), (x2, y2)):
            self.line((x, y), (x + lx * 5.0, y + ly * 5.0), 0.5, page=False)
            ex, ey = x + lx * 7.5, y + ly * 7.5; px, py = -ly, lx
            self.poly([(ex, ey), (ex - lx * 2.6 + px * 0.9, ey - ly * 2.6 + py * 0.9), (ex - lx * 2.6 - px * 0.9, ey - ly * 2.6 - py * 0.9)], 0.1, "#000", page=False)
            self.text(ex + lx * 3.5, ey + ly * 3.5 + 1.3, letter, 4.0, "middle", True, page=False)

    def title(self, x, y, lines):
        """View title centred under a view: first line 3.5, the rest 3.0."""
        for i, s in enumerate(lines):
            self.text(x, y - i * 4.4, s, 3.5 if i == 0 else 3.0, "middle", i == 0)

    def notes(self, x, y, lines, size=FONT, lead=4.1, width=125.0):
        """NOTES: numbered, uppercase. An item is a string (wrapped to width) or a list of segments: strings,
        ('fcf', kind, tol, datums[, dia]), ('dia',) for the diameter symbol, ('br',) for a line break."""
        self.text(x, y, "NOTES", 3.5, bold=True); y -= lead + 0.9
        for k, item in enumerate(lines, 1):
            self.text(x, y, "%d." % k, size)
            if isinstance(item, str):
                words, line = item.split(" "), ""
                for wd in words:
                    t = (line + " " + wd).strip()
                    if text_w(t, size) > width - 5.0 and line:
                        self.text(x + 5.0, y, line, size); y -= lead; line = wd
                    else:
                        line = t
                self.text(x + 5.0, y, line, size); y -= lead + 0.5
                continue
            xx = x + 5.0; has_fcf = False
            for i_, sg in enumerate(item):
                if isinstance(sg, tuple) and sg[0] == "fcf":
                    w, h = self.fcf(xx, y + 3.3, sg[1], sg[2], sg[3], dia=sg[4] if len(sg) > 4 else False, h=4.4); xx += w + 1.2; has_fcf = True
                elif isinstance(sg, tuple) and sg[0] == "br":
                    y -= lead + (1.1 if any(isinstance(q, tuple) and q[0] == "fcf" for q in item[i_:]) else 0.0); xx = x + 5.0
                elif isinstance(sg, tuple) and sg[0] == "dia":
                    tx, ty = self.T(xx - 0.5, y); xx += self.dia_sym(tx, ty - 0.36 * size, size) - 0.8
                else:
                    self.text(xx, y, sg, size); xx += text_w(sg, size) + 0.9
            y -= lead + (1.4 if has_fcf else 0.5)
        return y

    def frame_and_title(self, sheet_no, title):
        m = 10.0
        self.poly([(m, m), (PW - m, m), (PW - m, PH - m), (m, PH - m)], 0.7, page=False)
        w, h1, h2 = 150.0, 11.0, 8.0
        x0, y0 = PW - m - w, PH - m - h1 - 2 * h2
        self.poly([(x0, y0), (PW - m, y0), (PW - m, PH - m), (x0, PH - m)], 0.5, page=False)
        self.line((x0, y0 + h1), (PW - m, y0 + h1), 0.35, page=False); self.line((x0, y0 + h1 + h2), (PW - m, y0 + h1 + h2), 0.35, page=False)
        def cell(xa, ya, wa, label, value, vs=3.2, bold=False):
            self.text(xa + 1.2, ya + 2.4, label, 1.9, page=False)
            self.text(xa + 2.0, ya + (h1 if label == "TITLE" else h2) - 1.6, value, vs, bold=bold, page=False)
        cell(x0, y0, w, "TITLE", title, 4.6, True)
        cols2 = [("PROJECT", PROJECT, 60.0), ("DRAWN BY", DRAWN, 45.0), ("DATE", DATE, 45.0)]
        cols3 = [("REV", REV, 30.0), ("SIZE", SIZE, 30.0), ("SHEET", "%d OF %d" % (sheet_no, N_SHEETS), 90.0)]
        for cols, ya in ((cols2, y0 + h1), (cols3, y0 + h1 + h2)):
            xa = x0
            for k, (lab, val, wa) in enumerate(cols):
                cell(xa, ya, wa, lab, val)
                xa += wa
                if k < len(cols) - 1:
                    self.line((xa, ya), (xa, ya + h2), 0.35, page=False)
        # third-angle projection symbol, left of the title block
        cy = PH - m - 9.0; xa = x0 - 30.0
        self.poly([(xa, cy - 4.0), (xa + 10.0, cy - 2.4), (xa + 10.0, cy + 2.4), (xa, cy + 4.0)], 0.35, page=False)
        self.line((xa - 1.5, cy), (xa + 11.5, cy), 0.18, "3 0.6 0.8 0.6", page=False)
        cx = xa + 19.0
        self.circle((cx, cy), 4.0, 0.35, page=False); self.circle((cx, cy), 2.4, 0.35, page=False)
        self.line((cx - 5.5, cy), (cx + 5.5, cy), 0.18, "3 0.6 0.8 0.6", page=False); self.line((cx, cy - 5.5), (cx, cy + 5.5), 0.18, "3 0.6 0.8 0.6", page=False)
        return x0, y0

    def table(self, x, y, title, header, rows, cw, rh=4.6, size=2.8, boxed=()):
        """Table, upper-left corner at page (x, y); boxed: column indexes whose non-empty values are basic (framed)."""
        self.text(x, y + 1.6, title, size, bold=True)
        for i, r in enumerate([header] + rows):
            yy = y - i * rh; xx = x
            for j, val in enumerate(r):
                self.poly([(xx, yy), (xx + cw[j], yy), (xx + cw[j], yy - rh), (xx, yy - rh)], 0.25)
                if i > 0 and j in boxed and val:
                    tw = text_w(val, size)
                    self.poly([(xx + cw[j] / 2 - tw / 2 - 0.7, yy - 0.6), (xx + cw[j] / 2 + tw / 2 + 0.7, yy - 0.6),
                               (xx + cw[j] / 2 + tw / 2 + 0.7, yy - rh + 0.6), (xx + cw[j] / 2 - tw / 2 - 0.7, yy - rh + 0.6)], 0.2)
                self.text(xx + cw[j] / 2, yy - rh + 1.3, val, size, "middle", i == 0); xx += cw[j]
        return y - (len(rows) + 1) * rh

    def write(self, path):
        with open(path, "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" xmlns:freecad="http://www.freecad.org/wiki/index.php?title=Svg_Namespace" '
                    'width="%.1fmm" height="%.1fmm" viewBox="0 0 %.1f %.1f" version="1.1">\n' % (PW, PH, PW, PH))
            f.write("\n".join(self.el)); f.write("\n</svg>\n")


def new_page(doc, name, n):
    page = doc.addObject("TechDraw::DrawPage", name)
    tpl = doc.addObject("TechDraw::DrawSVGTemplate", name + "_template")
    s = Svg(); s.frame_and_title(n, TITLES[n]); p0 = os.path.join(HERE, "work", name + "_template0.svg"); s.write(p0)
    tpl.Template = p0; page.Template = tpl
    page.ProjectionType = "Third angle"
    doc.recompute()
    return page, tpl


def finish_template(page, tpl, svg, name):
    p1 = os.path.join(HERE, "work", name + "_template.svg"); svg.write(p1)
    tpl.Template = p1
    page.recompute(); pump(10, 25)


def export(page, name):
    if not GUI:
        say("  no GUI: %s not exported" % name); return
    try:
        page.ViewObject.doubleClicked()
    except Exception as e:
        say("  page view:", e)
    pump(40, 25)
    pdf = os.path.join(OUT, name + ".pdf"); svg = os.path.join(OUT, "work", name + ".svg")
    TechDrawGui.exportPageAsPdf(page, pdf)
    TechDrawGui.exportPageAsSvg(page, svg)
    say("  exported %s.pdf (%d bytes) and .svg (%d bytes)" % (name, os.path.getsize(pdf), os.path.getsize(svg)))


def iso_dir(d):
    n = math.sqrt(sum(c * c for c in d)); d = tuple(c / n for c in d)
    x = (-d[1], d[0], 0.0); m = math.hypot(x[0], x[1]); return d, (x[0] / m, x[1] / m, 0.0)


STD_NOTES = [
    "INTERPRET PER ASME Y14.5-2018. DIMENSIONS IN MILLIMETERS. DO NOT SCALE DRAWING.",
    ["UNLESS OTHERWISE SPECIFIED: LINEAR ±0.2, ANGLES ±1°;", ("br",), "ALL SURFACES", ("fcf", "prof", "0.4", ("A", "B"))],
    "UNDIMENSIONED GEOMETRY IS BASIC, AS THE 3D MODEL, REV A, AND IS CONTROLLED BY THE PROFILE TOLERANCES.",
    "MATERIAL: PLA BASIC, BLACK. FDM, 0.4 MM NOZZLE, 0.20 MM LAYERS, TEXTURED PEI PLATE AT 55 °C.",
]


def std_tail(mass_g):
    return ["REMOVE SUPPORTS AND STRINGS. DO NOT CUT, SAND OR HEAT A DATUM FEATURE.",
            "MASS %.2f G (CALC, 1.24 G/CM³), FOR INFORMATION." % mass_g]


def dpage(view, d):
    """Page position of a dimension's text (its X, Y are from the view centre)."""
    return num(view.X) + num(d.X), num(view.Y) + num(d.Y)


def dim_w(text, tol=None, basic=False):
    """Estimated printed width of a dimension's text with its tolerance block."""
    w = text_w(text.replace("⌀", ""), FONT) + (2.4 if "⌀" in text else 0.0)
    if tol:
        w += 0.9 + (text_w("±" + tol[0], FONT) if len(tol) == 1 else max(text_w(t, 1.9) for t in tol))
    return w + (1.6 if basic else 0.0)


def fcf_below(g, view, d, w_est, kind, tol, datums=(), dia=False, datum=None, dy=-2.6, dx=0.0):
    """Feature control frame under a dimension's text, left-aligned with it; a datum feature symbol under the frame."""
    if d is None:
        return
    cx, cy = dpage(view, d); x0 = cx - w_est / 2 + dx; y0 = cy + dy
    w, h = g.fcf(x0, y0, kind, tol, datums, dia=dia)
    if datum:
        g.datum_on_fcf(x0 + w / 2, y0 - h, datum)


def fcf_beside(g, view, d, w_est, kind, tol, datums=(), dia=False, datum=None):
    """Feature control frame to the right of a dimension's text (vertical dimensions, whose line runs through the text)."""
    if d is None:
        return
    cx, cy = dpage(view, d); x0 = cx + w_est / 2 + 2.0; y0 = cy + 2.5
    w, h = g.fcf(x0, y0, kind, tol, datums, dia=dia)
    if datum:
        g.datum_on_fcf(x0 + w / 2, y0 - h, datum)


def datum_on_dim(g, view, d, w_est, letter):
    """Datum feature symbol attached under a size dimension's text."""
    if d is None:
        return
    cx, cy = dpage(view, d); g.datum_on_fcf(cx, cy - 2.1, letter)


def ref_dims(*ds):
    for d in ds:
        if d is not None:
            d.FormatSpec = "(" + d.FormatSpec + ")"


def dia_style(*ds):
    for d in ds:
        if d is not None and GUI:
            d.ViewObject.StandardAndStyle = "ASME Referencing"; d.ViewObject.RenderingExtent = "Minimal"


def fuzzy_common(a, b):
    c = a.common(b, 0.01)
    return c.Solids[0] if len(c.Solids) == 1 else Part.makeCompound(c.Solids)


def callout(g, at, target, lines, fcf=None, datum=None, side=1):
    """Leader callout: text lines at page point at (left end of the first line), leader to target; an optional FCF
    (kind, tol, datums, dia) under the text and a datum feature symbol under the FCF."""
    x, y = at
    w0 = sum((2 * 0.36 * FONT + 0.4) if sg == ("dia",) else (text_w(sg[1], FONT) + 2.6) if isinstance(sg, tuple) else (text_w(sg, FONT) + 0.8) for sg in lines[0])
    g.leader((x + w0 + 0.6, y + 1.0) if target[0] > x + w0 else (x - 1.0, y + 1.0), target)
    for i, seg in enumerate(lines):
        xx = x; yy = y - i * 4.4
        for sg in seg:
            if sg == ("dia",):
                tx, ty = g.T(xx, yy); xx += g.dia_sym(tx, ty - 0.36 * FONT, FONT) - 0.2
            elif isinstance(sg, tuple) and sg[0] == "box":
                tw = text_w(sg[1], FONT); g.poly([(xx, yy - 1.1), (xx + tw + 1.6, yy - 1.1), (xx + tw + 1.6, yy + 3.2), (xx, yy + 3.2)], 0.25)
                g.text(xx + 0.8, yy, sg[1], FONT); xx += tw + 2.6
            else:
                g.text(xx, yy, sg, FONT); xx += text_w(sg, FONT) + 0.8
    if fcf:
        y0 = y - (len(lines) - 1) * 4.4 - 2.2
        w, h = g.fcf(x, y0, fcf[0], fcf[1], fcf[2], dia=fcf[3] if len(fcf) > 3 else False)
        if datum:
            g.datum_on_fcf(x + w / 2, y0 - h, datum)


def titles(g, view, lines, below=9.0, x=None):
    pb = paper_box(view)
    if pb is None:
        say("    no edges in %s: title not placed" % view.Name); return None
    g.title((pb[0] + pb[2]) / 2 if x is None else x, pb[1] - below, lines)
    return pb


# ================================================================ sheet 5: tail pin
def sheet5(doc):
    n, sheet = 5, NAMES[5]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    pin = read("tail_pin"); o = feature(doc, "Pin", pin)
    XT, XH0, XH1, XB = -76.7, -84.3, -83.3, -85.0          # tip, head back, head face (datum A), tab end
    RS, RH = 1.15, 2.3
    sc = 10.0
    front = add_view(doc, page, "Front", [o], (0, -1, 0), (1, 0, 0), sc, 182, 100)
    top = add_view(doc, page, "Top", [o], (0, 0, 1), (1, 0, 0), sc, 182, 196)
    left = add_view(doc, page, "Left", [o], (-1, 0, 0), (0, -1, 0), sc, 62, 100)
    d_, x_ = iso_dir((-1, -1, 0.9)); iso = add_view(doc, page, "Iso", [o], d_, x_, 10.0, 72, 214, lw=0.35)
    views = [front, top, left, iso]
    settle(doc, views)
    gf, gt, gl = Geo(front), Geo(top), Geo(left)
    # ---- front view
    dS = add_dim(doc, page, sheet, "shaft diameter", front, "DistanceY", [gf.vertex((XT, 0, Z_PIN - RS)), gf.vertex((XT, 0, Z_PIN + RS))],
                 gf.paper((XT, 0, Z_PIN), 13.0)[0], 0.0 + gf.paper((XT, 0, Z_PIN))[1], "r3_build pin_body shaft r 1.15", 2.3, "⌀%.1f", tol=("0", "-0.10"))
    c = gf.paper(((XH1 + XT) / 2, 0, Z_PIN - RH), 0, -10.0)
    add_dim(doc, page, sheet, "shaft length from the head face", front, "DistanceX", [gf.vertex((XH1, 0, Z_PIN - RS)), gf.vertex((XT, 0, Z_PIN - RS))],
            c[0], c[1], "-76.7 - (-83.3)", 6.6, "%.1f")
    c = gf.paper((XH0, 0, Z_PIN - RH), 0, -10.0)
    add_dim(doc, page, sheet, "head thickness", front, "DistanceX", [gf.vertex((XH0, 0, Z_PIN - RH)), gf.vertex((XH1, 0, Z_PIN - RH))],
            c[0] - 14.0, c[1], "1.0", 1.0, "%.1f")
    c = gf.paper((XB, 0, Z_PIN + RH), 0, 9.0)
    add_dim(doc, page, sheet, "tab length", front, "DistanceX", [gf.vertex((XB, 0, Z_PIN + 0.6)), gf.vertex((XH0, 0, Z_PIN + 0.6))],
            c[0] - 14.0, c[1], "85.0 - 84.3", 0.7, "%.1f")
    add_dim(doc, page, sheet, "head diameter", front, "DistanceY", [gf.vertex((XH1, 0, Z_PIN - RH)), gf.vertex((XH1, 0, Z_PIN + RH))],
            gf.paper((XB, 0, Z_PIN))[0] - 12.0, gf.paper((XB, 0, Z_PIN))[1], "r3_build pin_body head r 2.3", 4.6, "⌀%.1f", tol=("0", "-0.10"))
    # ---- left view (from -x): tab across the head
    c = gl.paper((XB, 0, Z_PIN + RH), 0, 8.0)
    add_dim(doc, page, sheet, "tab width", left, "DistanceX", [gl.vertex((XB, 2.2, Z_PIN + 0.6)), gl.vertex((XB, -2.2, Z_PIN + 0.6))],
            c[0], c[1], "4.4", 4.4, "%.1f")
    c = gl.paper((XB, -RH, Z_PIN + 0.6), 9.0, 7.0)
    add_dim(doc, page, sheet, "tab thickness", left, "DistanceY", [gl.vertex((XB, -2.2, Z_PIN - 0.6)), gl.vertex((XB, -2.2, Z_PIN + 0.6))],
            c[0], c[1], "1.2", 1.2, "%.1f")
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, front, ["FRONT VIEW", "SCALE 10:1"], 21.0); titles(g, top, ["TOP VIEW", "SCALE 10:1"]); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 10:1"])
    titles(g, left, ["LEFT SIDE VIEW", "SCALE 10:1"], 21.0 - (paper_box(left)[1] - paper_box(front)[1]))
    g.centre_line(gf.page((XB, 0, Z_PIN), -3.0), gf.page((XT, 0, Z_PIN), 3.0)); g.centre_line(gt.page((XB, 0, Z_PIN), -3.0), gt.page((XT, 0, Z_PIN), 3.0))
    g.centre_mark(gl.page((XB, 0, Z_PIN)), RH * sc, 2.5)
    g.datum(gf.page((XH1, 0, Z_PIN - (RS + RH) / 2 - 0.05)), (1.0, 0.0), "A", 7.0)
    tA = gf.page((XH1, 0, Z_PIN + (RS + RH) / 2)); fx, fy = tA[0] + 10.0, tA[1] + 22.0
    w, h = g.fcf(fx, fy, "flat", "0.05", ()); g.leader((fx, fy - h / 2), tA)
    fcf_beside(g, front, dS, dim_w("⌀2.3", ("0", "-0.10")), "perp", "0.1", ("A",), dia=True, datum="B")
    notes = STD_NOTES + ["BUILD ORIENTATION: AXIS B PARALLEL TO THE PLATE, TAB FLAT. TREE SUPPORTS FROM THE PLATE UNDER THE SHAFT; "
                         "SUPPORT MARKS ALLOWED ON THE SHAFT, NONE ON DATUM A."] + std_tail(PARTS["tail_pin"]["mass_g_pla_1p24"]) + [
        ["FIT: SHAFT IN THE", ("dia",), "2.5 TAIL BORE OF THE FRAME, CAP", ("br",), "AND TRAY; HEAD IN THE", ("dia",), "4.8 RECESS OF THE FRAME."]]
    g.notes(288.0, 259.0, notes)
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


# ================================================================ sheet 4: camera adapter (0 deg camera tilt)
def sheet4(doc):
    n, sheet = 4, NAMES[4]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    ad = read("camera_adapter"); o = feature(doc, "Adapter", ad)
    X0, X1 = XCAM - 1.5, XCAM - 0.5                     # plate back, plate front face (datum A)
    YL, YR, YWL, YWR = CAM_Y - 8.2, CAM_Y + 8.2, CAM_Y - 9.4, CAM_Y + 9.4
    ZB, ZT, ZW0, ZW1 = ZCAM - 8.0, ZCAM + 8.0, ZCAM - 2.6, ZCAM + 2.6
    CH = 2.13 * math.sqrt(2)                            # top corner chamfer leg
    sc = 5.0
    front = add_view(doc, page, "Front", [o], (1, 0, 0), (0, 1, 0), sc, 88, 94)
    top = add_view(doc, page, "Top", [o], (0, 0, 1), (0, 1, 0), sc, 88, 202)
    right = add_view(doc, page, "Right", [o], (0, 1, 0), (-1, 0, 0), sc, 212, 94)
    d_, x_ = iso_dir((1, -1, 0.9)); iso = add_view(doc, page, "Iso", [o], d_, x_, 3.0, 352, 214, lw=0.35)
    views = [front, top, right, iso]
    settle(doc, views)
    gf, gt, gr = Geo(front), Geo(top), Geo(right)
    cvert(front, gf, (X1, CAM_Y, ZCAM)); cvert(top, gt, (XP, CAM_Y, ZT))
    e_pil, c_pil = gr.circle(1.6, (XP, YWR, ZCAM)); e_boss, _ = gr.circle(3.4, (XP, YWR, ZCAM))
    settle(doc, views)
    gf, gt, gr = Geo(front), Geo(top), Geo(right)
    vc = gf.vertex((X1, CAM_Y, ZCAM)); vb = gt.vertex((XP, CAM_Y, ZT))
    # ---- front view (on datum A)
    c = gf.paper((X1, CAM_Y, ZB), 0, -9.0)
    add_dim(doc, page, sheet, "plate width", front, "DistanceX", [gf.vertex((X1, YL, ZB)), gf.vertex((X1, YR, ZB))], c[0], c[1],
            "2 x 8.2 (r3_build adapter_body)", 16.4, "%.1f", basic=True)
    c = gf.paper((X1, YR, ZB), 12.0, 0)
    d1 = add_dim(doc, page, sheet, "axis B to plate bottom", front, "DistanceY", [vc, gf.vertex((X1, YR, ZB))], gf.paper((X1, YWR, 0))[0] + 9.0,
                 gf.paper((X1, 0, (ZB + ZCAM) / 2))[1], "8.0", 8.0, "%.1f", basic=True)
    d2 = add_dim(doc, page, sheet, "axis B to plate top", front, "DistanceY", [vc, gf.vertex((X1, YR - CH, ZT))], gf.paper((X1, YWR, 0))[0] + 9.0,
                 gf.paper((X1, 0, (ZT + ZCAM) / 2))[1], "8.0", 8.0, "%.1f", basic=True)
    c = gf.paper((X1, CAM_Y, ZCAM - 5.5), 0, 0)
    add_dim(doc, page, sheet, "window width", front, "DistanceX", [gf.vertex((X1, CAM_Y - 5.5, ZCAM - 5.5)), gf.vertex((X1, CAM_Y + 5.5, ZCAM - 5.5))],
            c[0], c[1] + 6.0, "11.0", 11.0, "%.1f")
    c = gf.paper((X1, CAM_Y + 5.5, ZCAM), 0, 0)
    add_dim(doc, page, sheet, "window height", front, "DistanceY", [gf.vertex((X1, CAM_Y + 5.5, ZCAM - 5.5)), gf.vertex((X1, CAM_Y + 5.5, ZCAM + 5.5))],
            c[0] - 7.0, c[1] + 12.0, "11.0", 11.0, "%.1f")
    c = gf.paper((X1, YL, ZT), 0, 8.0)
    add_dim(doc, page, sheet, "top corner chamfer", front, "DistanceX", [gf.vertex((X1, YL, ZT - CH)), gf.vertex((X1, YL + CH, ZT))],
            c[0] - 22.0, c[1] + 2.0, "2.13 x sqrt 2", round(CH, 4), "2X %.1f X 45°")
    c = gf.paper((X1, YWL, ZCAM), -9.0, 0)
    add_dim(doc, page, sheet, "wing height", front, "DistanceY", [gf.vertex((X1, YWL, ZW0)), gf.vertex((X1, YWL, ZW1))], c[0], c[1], "2 x 2.6", 5.2, "%.1f")
    # ---- top view: bars and the pivot axis
    c = gt.paper((X0, CAM_Y, ZT), 0, 17.0)
    dbar = add_dim(doc, page, sheet, "bars, over the outer faces", top, "DistanceX", [gt.vertex((X0, YWL, ZW1)), gt.vertex((X0, YWR, ZW1))], c[0], c[1],
                   "2 x 9.4", 18.8, "%.1f", tol=("0", "-0.20"))
    c = gt.paper(((X1 + XP) / 2, YR, ZT), 0, 0)
    dB = add_dim(doc, page, sheet, "datum A to axis B", top, "DistanceY", [gt.vertex((X1, YR + 0.1, ZT)), vb], gt.paper((0, YWR, 0))[0] + 9.0, c[1],
                 "PIVOT - 0.5", PIVOT + 0.5, "%.1f", basic=True)
    c = gt.paper((X0 + 2.0, YWL, ZT), -8.0, 0)
    add_dim(doc, page, sheet, "bar thickness", top, "DistanceX", [gt.vertex((XP - 1.2, YWL, ZW1)), gt.vertex((XP - 1.2, YWL + 1.1, ZW1))],
            gt.paper((0, YWL, 0))[0] - 9.0, gt.paper((XP - 3.0, 0, 0))[1], "9.4 - 8.3", 1.1, "%.1f")
    # ---- right view (from +y): pilots on axis B
    dpil = add_dim(doc, page, sheet, "pivot pilots", right, "Diameter", [e_pil], gr.paper((XP, YWR, ZCAM))[0] - 32.0, gr.paper((XP, YWR, ZCAM + 1.7))[1] + 27.0,
                   "2 x 0.8 (r3_build)", 1.6, "2X ⌀%.1f", tol=("+0.10", "-0.25"))
    dboss = add_dim(doc, page, sheet, "pivot bosses", right, "Diameter", [e_boss], gr.paper((XP, YWR, ZCAM))[0] - 2.0, gr.paper((XP, YWR, ZB))[1] - 4.0,
                    "2 x 1.7", 3.4, "(2X ⌀%.1f)")
    dia_style(dpil, dboss)
    c = gr.paper((X0, YR, ZB), 0, -8.0)
    add_dim(doc, page, sheet, "plate thickness", right, "DistanceX", [gr.vertex((X1, YR, ZB)), gr.vertex((X0, YR, ZB))], c[0] + 9.0, c[1], "1.0", 1.0, "%.1f")
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, front, ["FRONT VIEW", "SCALE 5:1"], 18.0); titles(g, top, ["TOP VIEW", "SCALE 5:1"], 8.0)
    titles(g, right, ["RIGHT SIDE VIEW", "SCALE 5:1"], 18.0 - (paper_box(right)[1] - paper_box(front)[1])); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 3:1"])
    g.centre_mark(gr.page((XP, YWR, ZCAM)), 1.7 * sc, 2.5)
    g.centre_line(gt.page((XP, YWL, ZT), -4.0), gt.page((XP, YWR, ZT), 4.0))
    g.centre_line(gf.page((X1, YWL, ZCAM), -4.0), gf.page((X1, YWR, ZCAM), 4.0)); g.centre_line(gf.page((X1, CAM_Y, ZB), 0, -4.0), gf.page((X1, CAM_Y, ZT), 0, 4.0))
    # datum A on the plate front face edge (right view), flatness by leader
    g.datum(gr.page((X1, YR, ZB + 2.0)), (-1.0, 0.0), "A", 8.0)
    tA = gr.page((X1, YR, ZT - 1.5)); fx, fy = tA[0] + 14.0, tA[1] + 10.0
    w, h = g.fcf(fx, fy, "flat", "0.1", ()); g.leader((fx, fy - h / 2), (tA[0] + 5.2, tA[1]))
    fcf_below(g, right, dpil, dim_w("2X ⌀1.6", ("+0.10", "-0.25")), "pos", "0.1", ("A", "C"), dia=True, datum="B")
    datum_on_dim(g, top, dbar, 0, "C")
    tP = gf.page((X1, YL, ZB + 2.0)); fx, fy = tP[0] - 30.0, tP[1] + 16.0
    w, h = g.fcf(fx, fy, "prof", "0.2", ("A", "B", "C")); g.leader((fx + w, fy - h / 2), tP)
    notes = STD_NOTES + ["BUILD ORIENTATION: BACK FACE (OPPOSITE A) ON THE PLATE, BARS UP. SUPPORTS: TREE, FROM THE PLATE ONLY."] + std_tail(PARTS["camera_adapter"]["mass_g_pla_1p24"]) + [
        "SHOWN AT 0° CAMERA TILT. THE CAMERA BOARD TAPES FLAT TO DATUM A WITH 0.5 MM FOAM TAPE, LENS ON AXIS B AND PLANE C.",
        "FIT: BARS IN THE 19.2 SLOT BETWEEN THE TRAY CHEEKS; ONE M2 SCREW THROUGH EACH CHEEK INTO B; TILT 0 TO 20° ABOUT B."]
    g.notes(288.0, 152.0, notes)
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


# ================================================================ sheet 6: XIAO retainer
def sheet6(doc):
    n, sheet = 6, NAMES[6]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    rt = read("xiao_retainer"); o = feature(doc, "Retainer", rt)
    YC, HX = H5Y, H5X
    ZA, ZF, ZB0, ZB1 = ZCT, ZCT + 1.2, ZCT + 15.25, ZCT + 16.05
    Y0, Y1 = YC - 2.1, YC + 2.6
    sc = 5.0
    front = add_view(doc, page, "Front", [o], (0, -1, 0), (1, 0, 0), sc, 118, 128)
    top = add_view(doc, page, "Top", [o], (0, 0, 1), (1, 0, 0), sc, 118, 226)
    bottom = add_view(doc, page, "Bottom", [o], (0, 0, -1), (1, 0, 0), sc, 118, 48)
    right = add_view(doc, page, "Right", [o], (1, 0, 0), (0, 1, 0), sc, 232, 128)
    d_, x_ = iso_dir((1, -1, 1.0)); iso = add_view(doc, page, "Iso", [o], d_, x_, 3.0, 352, 218, lw=0.35)
    views = [front, top, bottom, right, iso]
    settle(doc, views)
    gf, gt, gb, gr = Geo(front), Geo(top), Geo(bottom), Geo(right)
    e_h = [gb.circle(1.5, (sx * HX, YC, ZA)) for sx in (-1, 1)]
    for e, c_ in e_h:
        if c_:
            bottom.makeCosmeticVertex(V(c_[0], c_[1], 0))
    e_n, _ = gt.circle(2.4, (HX, YC, ZB1))
    settle(doc, views)
    gf, gt, gb, gr = Geo(front), Geo(top), Geo(bottom), Geo(right)
    # ---- front view
    c = gf.paper((0, 0, ZB0), 0, -26.0)
    dgap = add_dim(doc, page, sheet, "XIAO gap between the columns", front, "DistanceX", [gf.vertex((-9.25, YC, ZB0)), gf.vertex((9.25, YC, ZB0))],
                   c[0], c[1], "2 x 9.25 (r3_build retainer_body)", 18.5, "%.1f", tol=("+0.20", "0"))
    c = gf.paper((12.2, YC, (ZA + ZB0) / 2), 10.0, 0)
    dh = add_dim(doc, page, sheet, "bridge underside above datum A", front, "DistanceY", [gf.vertex((12.2, YC, ZA)), gf.vertex((9.25, YC, ZB0))],
                 c[0], c[1], "15.25 (r3_build retainer_body zt0 - ZCT)", 15.25, "%.2f", basic=True)
    c = gf.paper((10.05, YC, ZB1), 9.0, 0)
    add_dim(doc, page, sheet, "bridge thickness", front, "DistanceY", [gf.vertex((9.25, YC, ZB0)), gf.vertex((10.05, YC, ZB1))],
            c[0] + 2.0, c[1] + 7.0, "0.8", 0.8, "%.1f")
    c = gf.paper((-12.2, YC, ZF), -9.0, 7.0)
    add_dim(doc, page, sheet, "foot height", front, "DistanceY", [gf.vertex((-12.2, YC, ZA)), gf.vertex((-12.2, YC, ZF))], c[0], c[1], "1.2", 1.2, "%.1f")
    c = gf.paper((0, YC, ZB1), 0, 10.0)
    add_dim(doc, page, sheet, "overall width", front, "DistanceX", [gf.vertex((-12.2, YC, ZA)), gf.vertex((12.2, YC, ZA))], c[0], c[1],
            "2 x (10.7 + 1.5)", 24.4, "(%.1f)")
    # ---- top view
    c = gt.paper((0, Y0, ZB1), 0, -8.0)
    add_dim(doc, page, sheet, "bridge length", top, "DistanceX", [gt.vertex((-10.05, Y0, ZB1)), gt.vertex((10.05, Y0, ZB1))], c[0], c[1],
            "2 x 10.05", 20.1, "%.1f")
    c = gt.paper((-12.2, (Y0 + Y1) / 2, ZB1), -8.0, 0)
    add_dim(doc, page, sheet, "bridge depth", top, "DistanceY", [gt.vertex((-10.05, Y0, ZB1)), gt.vertex((-10.05, Y1, ZB1))], c[0], c[1], "4.7", 4.7, "%.1f")
    dn = add_dim(doc, page, sheet, "screwdriver clearance at the bridge ends", top, "Diameter", [e_n], gt.paper((HX, YC, 0))[0] + 18.0,
                 gt.paper((HX, Y1, 0))[1] + 9.0, "2 x 1.2", 2.4, "2X ⌀%.1f")
    dia_style(dn)
    # ---- bottom view: feet and holes (datum B)
    vh = [gb.vertex_at(*c_, 0.01) if c_ else None for _, c_ in e_h]
    c = gb.paper((0, Y1, ZA), 0, -9.0)
    add_dim(doc, page, sheet, "foot hole spacing (carrier H5 to H6)", bottom, "DistanceX", [vh[0], vh[1]], c[0], c[1], "2 x 10.7 (carrier design H5, H6)", 21.4, "%.1f", basic=True)
    dhole = add_dim(doc, page, sheet, "foot holes", bottom, "Diameter", [e_h[1][0]], gb.paper((HX, YC, 0))[0] + 22.0, gb.paper((HX, YC, 0))[1] + 6.0,
                    "2 x 0.75 (r3_build)", 1.5, "2X ⌀%.1f", tol=("+0.10", "0"))
    dia_style(dhole)
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, front, ["FRONT VIEW", "SCALE 5:1"], 15.0, x=num(front.X) - 40.0); titles(g, top, ["TOP VIEW", "SCALE 5:1"], 14.0)
    titles(g, bottom, ["BOTTOM VIEW", "SCALE 5:1"], 19.5); titles(g, right, ["RIGHT SIDE VIEW", "SCALE 5:1"], 15.0); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 3:1"])
    for sx in (-1, 1):
        g.centre_mark(gb.page((sx * HX, YC, ZA)), 1.5 * sc, 2.0)
        g.centre_mark(gt.page((sx * HX, YC, ZB1)), 1.2 * sc, 2.0)
        g.centre_line(gf.page((sx * HX, YC, ZA), 0, -3.0), gf.page((sx * HX, YC, ZB1), 0, 3.0))
    g.datum(gf.page((11.45, YC, ZA)), (0.0, -1.0), "A", 6.0)
    tA = gf.page((11.0, YC, ZA)); fx, fy = tA[0] + 22.0, tA[1] - 6.0
    w, h = g.fcf(fx, fy, "flat", "0.1", ()); g.leader((fx, fy - h / 2), gf.page((11.9, YC, ZA)))
    fcf_below(g, bottom, dhole, dim_w("2X ⌀1.5", ("+0.10", "0")), "pos", "0.2", ("A",), dia=True, datum="B")
    fcf_below(g, top, dn, dim_w("2X ⌀2.4"), "pos", "0.3", ("A", "B"), dia=True)
    tP = gf.page((-4.0, YC, ZB0)); fx, fy = tP[0] - 14.0, tP[1] - 9.0
    w, h = g.fcf(fx, fy, "prof", "0.2", ("A", "B")); g.leader((fx + w * 0.5, fy), tP)
    notes = STD_NOTES + ["BUILD ORIENTATION: BRIDGE TOP ON THE PLATE, FEET UP. SUPPORTS: TREE, FROM THE PLATE ONLY."] + std_tail(PARTS["xiao_retainer"]["mass_g_pla_1p24"]) + [
        "DATUM A IS THE OUTBOARD HALF OF EACH FOOT; THE INBOARD HALF IS RELIEVED 0.3 TO STAND CLEAR OF THE SOCKET PADS.",
        "FIT: FEET ON THE CARRIER AT H5 AND H6 UNDER THE CARRIER SCREWS; THE COLUMNS STAND BESIDE THE XIAO, THE BRIDGE CROSSES ABOVE ITS USB-C."]
    g.notes(288.0, 150.0, notes)
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


# ================================================================ sheet 2: cap
def sheet2(doc):
    n, sheet = 2, NAMES[2]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    cap = read("cap"); o = feature(doc, "Cap", cap)
    ZA, XL0, XL1 = 13.2, XR - 1.65, XR - 0.8                  # parting face (datum A); lug back, lug front (datum C)
    lugc = fuzzy_common(cap, Part.makeBox(14.0, 12.0, 16.0, V(-84.0, -6.0, 9.0))); ol = feature(doc, "Lug", lugc)
    front = add_view(doc, page, "Front", [o], (0, -1, 0), (1, 0, 0), 1.0, 110, 252); front.CoarseView = True; bbc = tight_bb(cap)
    bottom = add_view(doc, page, "Bottom", [o], (0, 0, -1), (1, 0, 0), 1.0, 110, 168)
    right = add_view(doc, page, "Right", [o], (1, 0, 0), (0, 1, 0), 1.0, 262, 252)
    det = add_view(doc, page, "ViewE", [ol], (-1, 0, 0), (0, -1, 0), 5.0, 246, 166)
    d_, x_ = iso_dir((1, -1, 0.8)); iso = add_view(doc, page, "Iso", [o], d_, x_, 0.5, 372, 222, lw=0.35); iso.CoarseView = True
    views = [front, bottom, right, det, iso]
    settle(doc, views)
    gf, gb, gr, gd = Geo(front), Geo(bottom), Geo(right), Geo(det); gd.fix_circles(2.5, [(XL0, 0.0, Z_PIN)])
    e_bore, c_bore = gd.circle(2.5, (XL0, 0.0, Z_PIN))
    if c_bore:
        det.makeCosmeticVertex(V(c_bore[0], c_bore[1], 0))
    ex_x = TechDraw.makeExtentDim(bottom, [], 0); ex_y = TechDraw.makeExtentDim(bottom, [], 1)
    settle(doc, views)
    gf, gb, gr, gd = Geo(front), Geo(bottom), Geo(right), Geo(det)
    for gg in (gf, gb, gr):
        gg.fix_extent(bbc)
    gd.fix_circles(2.5, [(XL0, 0.0, Z_PIN)])
    # ---- bottom view
    extent(ex_x, sheet, "overall length", bottom, 0, gb.paper((0, 61.0, 0))[1] - 9.0, "cap tight box x", round(bbc[3] - bbc[0], 3), "(%.1f)", 0.06)
    extent(ex_y, sheet, "overall width", bottom, gb.paper((-81.0, 0, 0))[0] - 9.0, gb.paper((0, -30.0, 0))[1], "cap tight box y", round(bbc[4] - bbc[1], 3), "(%.1f)", 0.06)
    # ---- front view
    # ---- view E: the tail lug from -x
    vbore = gd.vertex_at(*c_bore, 0.01) if c_bore else None
    dlw = add_dim(doc, page, sheet, "lug width", det, "DistanceX", [gd.vertex((XL0, 5.0, 10.0)), gd.vertex((XL0, -5.0, 10.0))], gd.paper((XL0, -2.0, 0))[0],
                  gd.paper((XL0, 0, 10.0))[1] - 28.0, "2 x 5.0", 10.0, "%.1f")
    dbo = add_dim(doc, page, sheet, "tail pin bore", det, "Diameter", [e_bore], gd.paper((XL0, 5.0, 0))[0] - 16.0, gd.paper((XL0, 0, 10.0))[1] - 6.0,
                  "2 x 1.25 (r3_build pin_bore)", 2.5, "⌀%.1f", tol=("+0.10", "-0.25"))
    dia_style(dbo)
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, front, ["FRONT VIEW", "SCALE 1:1"], 8.0, x=num(front.X) - 40.0); titles(g, bottom, ["BOTTOM VIEW", "SCALE 1:1"], 17.0)
    titles(g, right, ["RIGHT SIDE VIEW", "SCALE 1:1"], 8.0); titles(g, det, ["VIEW E (PARTIAL), TAIL LUG FROM -X", "SCALE 5:1"], 34.0); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 1:2"])
    if c_bore:
        g.centre_mark(gd.page((XL0, 0.0, Z_PIN)), 1.25 * 5.0, 2.5)
    g.centre_line(gb.page((XL0 - 3.0, 0, 0)), gb.page((61.0, 0, 0)))
    # view-direction mark for view E on the bottom view
    pC = gb.page((XL0, 0, 0)); g.leader((pC[0] - 12.0, pC[1] - 6.0), (pC[0] - 1.0, pC[1] - 6.0)); g.text(pC[0] - 16.0, pC[1] - 7.5, "E", 4.0, "middle", True)
    g.datum(gf.page((-3.0, -60.3, ZA)), (0.0, -1.0), "A", 3.0)
    tA = gf.page((4.0, -60.3, ZA)); fx, fy = tA[0] + 12.0, tA[1] - 8.0
    w, h = g.fcf(fx, fy, "flat", "0.3", ()); g.leader((fx, fy - h / 2), tA)
    g.datum(gb.page((XL1, -3.5, 10.0)), (1.0, 0.0), "C", 10.0)
    tC = gb.page((XL1, 3.0, 10.0)); fx, fy = tC[0] + 10.0, tC[1] - 9.0
    w, h = g.fcf(fx, fy, "perp", "0.2", ("A",)); g.leader((fx, fy - h / 2), tC)
    fcf_below(g, det, dbo, dim_w("⌀2.5", ("+0.10", "-0.25")), "pos", "0.3", ("A", "C"), dia=True, datum="B")
    tT = gb.page((57.2, -6.0, 21.25)); fx, fy = tT[0] - 24.0, tT[1] + 46.0
    w, h = g.fcf(fx, fy, "prof", "0.3", ("A", "B", "C")); g.leader((fx + w / 2, fy - h), tT)
    g.text(fx, fy + 2.0, "2X TONGUE, ALL SURFACES", 2.8)
    notes = STD_NOTES + ["BUILD ORIENTATION: AS SHOWN IN THE FRONT VIEW, SKIN UP. SUPPORTS: TREE, FROM THE PLATE ONLY."] + std_tail(PARTS["cap"]["mass_g_pla_1p24"]) + [
        "DATUM A: THE TWO ARM-END RIM FACES, COPLANAR. FIT: DATUM A RESTS ON THE FRAME SEATS; THE TONGUES ENGAGE UNDER THE FRAME SKIN AT THE NOSE; LUG FACE C BEARS ON THE TRAY STOP; THE TAIL PIN (SHEET 5) PASSES THROUGH B."]
    y_ = g.notes(18.0, 78.0, notes, width=245.0, lead=3.9)
    bz = near(cyl_axes(cap, 1.25, (1, 0, 0)), (XL0, 0.0, Z_PIN)); by_, bz_ = (bz[1].y, bz[1].z) if bz else (float("nan"), float("nan"))
    record(sheet, "bore axis B y (table)", by_, "centre plane", 0.0, shown=fmt2(by_)); record(sheet, "bore axis B below A (table)", ZA - bz_, "13.2 - Z_PIN", ZA - Z_PIN, shown=fmt2(ZA - bz_))
    g.table(300.0, 128.0, "BASIC LOCATION OF B", ("TAG", "Y FROM CENTRE PLANE", "Z BELOW A"), [("B", fmt2(abs(by_)), fmt2(ZA - bz_))], [12.0, 40.0, 26.0], boxed=(1, 2))
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


# ================================================================ sheet 1: frame
def sheet1(doc):
    n, sheet = 1, NAMES[1]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    fr = read("frame"); o = feature(doc, "Frame", fr); bb = tight_bb(fr)
    pod = fuzzy_common(fr, Part.makeCylinder(8.6, 12.0, V(S, S, -1.0))); op = feature(doc, "Pod1", pod)
    nose = fuzzy_common(fr, Part.makeBox(32.0, 45.0, 27.0, V(48.0, -15.0, -1.0))); on = feature(doc, "Nose", nose)
    top = add_view(doc, page, "Top", [o], (0, 0, 1), (1, 0, 0), 1.0, 108, 188)
    front = add_view(doc, page, "Front", [o], (0, -1, 0), (1, 0, 0), 1.0, 108, 92)
    right = add_view(doc, page, "Right", [o], (1, 0, 0), (0, 1, 0), 1.0, 278, 92); right.CoarseView = True
    detB = add_view(doc, page, "DetailB", [op], (0, 0, 1), (1, 0, 0), 5.0, 256, 207)
    secC = add_section(doc, page, "SectionC", detB, [op], (0, -1, 0), (S, S, 1.0), (1, 0, 0), 5.0, 256, 140, "C")
    baseA = add_view(doc, page, "NoseTop", [on], (0, 0, 1), (1, 0, 0), 2.0, 380, 60); hide(baseA)
    secA = add_section(doc, page, "SectionA", baseA, [on], (0, -1, 0), (XP, CAM_Y, ZCAM), (1, 0, 0), 2.0, 372, 214, "A")
    d_, x_ = iso_dir((1, -1, 0.9)); iso = add_view(doc, page, "Iso", [o], d_, x_, 0.5, 378, 150, lw=0.35); iso.CoarseView = True
    views = [top, front, right, detB, secC, secA, iso]
    bbC = tight_bb(fuzzy_common(pod, Part.makeBox(40.0, 40.0, 40.0, V(S - 20.0, S, -10.0))))
    bbA = tight_bb(fuzzy_common(nose, Part.makeBox(60.0, 60.0, 60.0, V(40.0, CAM_Y, -10.0))))
    settle(doc, views + [baseA], 150.0)
    gB = Geo(detB); gB.fix_circles(3.5, [(S, S, 1.6)])
    eb, cb = gB.circle(3.5, (S, S, 1.6))
    pins = [gB.circle(1.5, (S + sx * 4.5, S, 2.6)) for sx in (-1, 1)]
    holes = [gB.circle(1.8, (S + 3.3 * math.cos(math.radians(q)), S + 3.3 * math.sin(math.radians(q)), 1.6)) for q in (90, 210, 330)]
    epod, _ = gB.circle(14.1, (S, S, 1.6), tol=0.05)
    for _, c_ in pins:
        if c_:
            detB.makeCosmeticVertex(V(c_[0], c_[1], 0))
    n0 = len(gB.edges)
    if cb:
        detB.makeCosmeticCircle(V(cb[0], cb[1], 0), 3.3, 4, 0.18, (0.0, 0.0, 0.0, 1.0))
        for q in (90, 210):
            hx, hy = gB.uv((S + 3.3 * math.cos(math.radians(q)), S + 3.3 * math.sin(math.radians(q)), 1.6))
            detB.makeCosmeticLine(V(cb[0], cb[1], 0), V(hx, hy, 0), 4, 0.18, (0.0, 0.0, 0.0, 1.0))
    ex_x = TechDraw.makeExtentDim(top, [], 0); ex_y = TechDraw.makeExtentDim(top, [], 1); ex_z = TechDraw.makeExtentDim(front, [], 1)
    wC = pod.slice(V(0, 1, 0), S); ancC = [tuple(v.Point) for w in wC for v in w.Vertexes][:3]
    wA = nose.slice(V(0, 1, 0), CAM_Y); ptsA = [tuple(v.Point) for w in wA for v in w.Vertexes]; ancA = ptsA[:4]
    lowA = min(ptsA, key=lambda q: (round(q[2], 3), q[0]))           # lowest point of the nose wall in the cut: on datum A
    gA = Geo(secA); gA.fix_extent(bbA); offA = gA.off           # kept: the cosmetic axis lines below run past the part
    q10 = math.radians(10.0)
    pa = gA.uv((XP, CAM_Y, ZCAM)); pb_ = gA.uv((XP + 16.0 * math.cos(q10), CAM_Y, ZCAM + 16.0 * math.sin(q10))); pc_ = gA.uv((XP + 16.0, CAM_Y, ZCAM))
    secA.makeCosmeticVertex(V(pa[0], pa[1], 0)); nA0 = len(gA.edges)
    secA.makeCosmeticLine(V(pa[0], pa[1], 0), V(pb_[0], pb_[1], 0), 4, 0.18, (0.0, 0.0, 0.0, 1.0))
    secA.makeCosmeticLine(V(pa[0], pa[1], 0), V(pc_[0], pc_[1], 0), 4, 0.18, (0.0, 0.0, 0.0, 1.0))
    settle(doc, views + [baseA], 150.0)
    gt, gf, gr = Geo(top), Geo(front), Geo(right)
    for gg in (gt, gf, gr):
        gg.fix_extent(bb)
    gB = Geo(detB); gB.fix_circles(3.5, [(S, S, 1.6)]); gC = Geo(secC); gC.fix_extent(bbC); gA = Geo(secA); gA.off = offA
    # ---- overall sizes (reference)
    extent(ex_x, sheet, "overall length", top, 0, gt.paper((0, 69.3, 0))[1] + 7.0, "frame tight box x", round(bb[3] - bb[0], 3), "(%.1f)", 0.06)
    extent(ex_y, sheet, "overall width", top, gt.paper((-85.2, 0, 0))[0] - 8.0, 0, "frame tight box y", round(bb[4] - bb[1], 3), "(%.1f)", 0.06)
    extent(ex_z, sheet, "overall height", front, gf.paper((-85.2, 0, 0))[0] - 8.0, 0, "frame tight box z", round(bb[5] - bb[2], 3), "(%.1f)", 0.06)
    # ---- detail B: motor seat 1
    vpin = [gB.vertex_at(*c_, 0.01) if c_ else None for _, c_ in pins]
    pB = lambda dx, dy: gB.paper((S + dx, S + dy, 0))
    dbo = add_dim(doc, page, sheet, "motor bore (pattern B)", detB, "Diameter", [eb], pB(-6.0, 0)[0] - 22.0, pB(0, 8.6)[1] + 14.0, "2 x 1.75 (r3_build hub_units)", 3.5,
                  "4X ⌀%.1f", tol=("0.1",))
    dpi = add_dim(doc, page, sheet, "motor locating pins", detB, "Diameter", [pins[1][0]], pB(8.6, 0)[0] + 14.0, pB(0, 7.0)[1] + 4.0, "2 x 0.75 (r3_build hub_units)", 1.5,
                  "8X ⌀%.1f", tol=("0", "-0.10"))
    dho = add_dim(doc, page, sheet, "motor screw holes", detB, "Diameter", [holes[2][0]], pB(8.6, 0)[0] + 14.0, pB(0, -6.0)[1] - 8.0, "2 x 0.9 (r3_build hub_units)", 1.8,
                  "12X ⌀%.1f", tol=("0.1",))
    dia_style(dbo, dpi, dho)
    add_dim(doc, page, sheet, "pin spacing", detB, "DistanceX", [vpin[0], vpin[1]], pB(0, 0)[0], pB(0, -7.05)[1] - 6.0, "2 x 4.5 (r3_build hub_units)", 9.0, "%.1f", basic=True)
    dpcd = add_dim(doc, page, sheet, "screw hole circle", detB, "Diameter", ["Edge%d" % n0] if cb else [None], pB(-8.6, 0)[0] - 14.0, pB(0, -7.0)[1] - 4.0,
                   "2 x 3.3 (r3_build hub_units)", 6.6, "⌀%.1f", basic=True)
    dia_style(dpcd)
    add_dim(doc, page, sheet, "screw hole spacing", detB, "Angle", ["Edge%d" % (n0 + 1), "Edge%d" % (n0 + 2)] if cb else [None],
            pB(-3.0, 3.0)[0] - 2.0, pB(-3.0, 3.0)[1] + 1.0, "3 holes on 120 deg (r3_build hub_units)", 120.0, "%.0f", basic=True, match=0.01)
    if epod:
        dp = add_dim(doc, page, sheet, "seat diameter", detB, "Diameter", [epod], pB(-6.0, -6.0)[0] - 20.0, pB(0, -8.6)[1] - 4.0, "2 x 7.05", 14.1, "(⌀%.1f)", match=0.05)
        dia_style(dp)
    # ---- section C-C: seat height and pin height
    pC = lambda dx, z: gC.paper((S + dx, S, z))
    add_dim(doc, page, sheet, "seat face above A", secC, "DistanceY", [gC.vertex((S - 7.05, S, 0.0), 0.08), gC.vertex((S - 7.05, S, 1.6), 0.08)], pC(-7.05, 0)[0] - 21.0,
            pC(0, 0.8)[1], "hub_units disc 0 to 1.6", 1.6, "%.1f", basic=True)
    add_dim(doc, page, sheet, "pin height above the seat", secC, "DistanceY", [gC.vertex((S - 7.05, S, 1.6), 0.08), gC.vertex((S - 5.25, S, 2.6), 0.08)], pC(-7.05, 0)[0] - 9.0,
            pC(0, 2.6)[1] + 6.0, "2.6 - 1.6 (r3_build hub_units)", 1.0, "%.1f", tol=("0.1",))
    # ---- section A-A: camera bore axis
    add_dim(doc, page, sheet, "camera bore axis angle", secA, "Angle", ["Edge%d" % nA0, "Edge%d" % (nA0 + 1)], gA.paper((XP + 14.0, 0, 0))[0],
            gA.paper((0, CAM_Y, ZCAM + 1.2))[1], "camera eye axis 10 deg up (r3_build stage_detail)", 10.0, "%.0f", basic=True, match=0.01)
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, top, ["TOP VIEW", "SCALE 1:1"], 6.0); titles(g, front, ["FRONT VIEW", "SCALE 1:1"], 7.0); titles(g, right, ["RIGHT SIDE VIEW", "SCALE 1:1"], 7.0)
    titles(g, detB, ["DETAIL B, MOTOR SEAT 1", "SCALE 5:1"], 13.0); titles(g, secC, ["SECTION C-C (PARTIAL)", "SCALE 5:1"], 8.0)
    titles(g, secA, ["SECTION A-A (PARTIAL)", "SCALE 2:1"], 8.0); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 1:2"], 6.0)
    bores = cyl_axes(fr, 1.75, (0, 0, 1)); rows = []
    for k, (mx, my, a) in enumerate(MOTORS, 1):
        m_ = near(bores, (mx, my, 0.0))
        cx, cy = (m_[1].x, m_[1].y) if m_ else (float("nan"), float("nan"))
        record(sheet, "motor axis M%d x (table)" % k, cx, "r3_layout MOTORS", mx, shown=fmt2(cx)); record(sheet, "motor axis M%d y (table)" % k, cy, "r3_layout MOTORS", my, shown=fmt2(cy))
        rows.append(("M%d" % k, fmt2(cx), fmt2(cy), "")); q = gt.page((mx, my, 0))
        g.centre_mark(q, 1.75, 2.0); g.text(q[0] + 3.2 * (1 if mx > 0 else -1), q[1] + 2.6, "M%d" % k, 2.6, "start" if mx > 0 else "end", True)
    eye = near(cyl_axes(fr, EYE_D / 2, (math.cos(q10), 0, math.sin(q10)), 0.01), (XP, CAM_Y, ZCAM), 0.05)
    pz = (eye[1].z + (XP - eye[1].x) * eye[2].z / eye[2].x) if eye else float("nan"); py = eye[1].y if eye else float("nan")
    record(sheet, "camera bore axis z at the pivot x (table)", pz, "ZCAM", ZCAM, shown=fmt2(pz)); record(sheet, "camera bore axis y (table)", py, "CAM_Y", CAM_Y, shown=fmt2(py))
    rows.append(("P", fmt2(XP), fmt2(py), fmt2(pz)))
    tof = near(cyl_axes(fr, TOF_EYE_D / 2, (1, 0, 0)), (TOF_X, TOF_Y, TOF_Z), 0.05)
    ty_, tz_ = (tof[1].y, tof[1].z) if tof else (float("nan"), float("nan"))
    record(sheet, "range eye axis y (table)", ty_, "TOF_Y", TOF_Y, shown=fmt2(ty_)); record(sheet, "range eye axis z (table)", tz_, "TOF_Z", TOF_Z, shown=fmt2(tz_))
    rows.append(("R", "", fmt2(ty_), fmt2(tz_)))
    g.centre_line(gt.page((-60.0, 0, 0)), gt.page((60.0, 0, 0))); g.centre_line(gt.page((0, -60.0, 0)), gt.page((0, 60.0, 0)))
    qP = gt.page((XP, CAM_Y, 0)); g.centre_mark(qP, 0.8, 1.0); g.text(qP[0] - 2.0, qP[1] + 2.4, "P", 2.6, "end", True)
    qR = gr.page((80.0, TOF_Y, TOF_Z)); g.centre_mark(qR, TOF_EYE_D / 2, 2.0); g.text(qR[0] + 4.6, qR[1] + 4.0, "R", 2.6, "start", True)
    g.centre_mark(gB.page((S, S, 0)), 1.75 * 5, 2.5)
    for q in (90, 210, 330):
        g.centre_mark(gB.page((S + 3.3 * math.cos(math.radians(q)), S + 3.3 * math.sin(math.radians(q)), 0)), 0.9 * 5, 1.5)
    for sx in (-1, 1):
        g.centre_mark(gB.page((S + sx * 4.5, S, 0)), 0.75 * 5, 1.5)
    cB = gt.page((S, S, 0)); g.circle(cB, 9.5, 0.35, dash="6 1.2 1.6 1.2"); g.text(cB[0] + 8.0, cB[1] + 8.5, "B", 4.0, "middle", True)
    g.cut_line(gt.page((49.0, CAM_Y, 0)), gt.page((79.0, CAM_Y, 0)), "A", (0.0, 1.0))
    g.cut_line(gB.page((S - 8.6, S, 0), -2.0), gB.page((S + 8.6, S, 0), 2.0), "C", (0.0, 1.0))
    g.datum(gf.page((60.0, 0, 0.0)), (0.0, -1.0), "A", 3.0)
    g.datum(gC.page((S + 6.0, S, 0.0)), (0.0, -1.0), "A", 4.0)
    fcf_below(g, detB, dbo, dim_w("4X ⌀3.5", ("0.1",)), "pos", "0.3", ("A",), dia=True, datum="B")
    fcf_below(g, detB, dpi, dim_w("8X ⌀1.5", ("0", "-0.10")), "pos", "0.2", ("A", "B"), dia=True)
    fcf_below(g, detB, dho, dim_w("12X ⌀1.8", ("0.1",)), "pos", "0.2", ("A", "B"), dia=True)
    tS = gC.page((S + 2.6, S, 1.6)); fx, fy = tS[0] + 6.0, tS[1] + 14.0
    w, h = g.fcf(fx, fy, "prof", "0.2", ("A",)); g.leader((fx, fy - h / 2), tS)
    ux, uz = math.cos(q10), math.sin(q10)
    g.centre_line(gA.page((XP - 3.0 * ux, CAM_Y, ZCAM - 3.0 * uz)), gA.page((XP + 18.0 * ux, CAM_Y, ZCAM + 18.0 * uz)))
    eye_d = record_bore(sheet, nose)
    tb_ = gA.page((73.9, CAM_Y, 19.56))
    callout(g, (tb_[0] - 46.0, tb_[1] + 24.0), tb_, [[("dia",), "%.1f ±0.2" % eye_d]], ("pos", "0.4", ("A", "B"), True))
    tof_d = record_tof(sheet, fr)
    te = (qR[0] - TOF_EYE_D / 2 * 0.7071, qR[1] - TOF_EYE_D / 2 * 0.7071)
    callout(g, (qR[0] - 50.0, qR[1] - 16.0), te, [[("dia",), "%.1f ±0.2" % tof_d]], ("pos", "0.4", ("A", "B"), True))
    g.table(350.0, 100.0, "BASIC, FROM THE CENTRE OF B AND FROM A", ("TAG", "X", "Y", "Z"), rows, [12.0, 18.0, 18.0, 18.0], boxed=(1, 2, 3))
    notes = STD_NOTES + ["BUILD ORIENTATION: DATUM A ON THE PLATE. SUPPORTS: TREE, FROM THE PLATE ONLY."] + std_tail(PARTS["frame"]["mass_g_pla_1p24"]) + [
        "MOTOR SEATS M2, M3, M4: AS DETAIL B AND SECTION C-C, TURNED 90°, 180°, 270° ABOUT THE CENTRE OF B.",
        "CAMERA BORE AXIS: THROUGH P, IN THE PLANE PARALLEL TO X-Z, 10° UP FROM A (SECTION A-A). RANGE EYE AXIS: THROUGH R, ALONG X."]
    g.notes(18.0, 62.0, notes, width=245.0, lead=3.8)
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


# ================================================================ sheet 3: r4 tray (Pololu 3417 mount)
def sheet3(doc):
    n, sheet = 3, NAMES[3]
    page, tpl = new_page(doc, sheet, n); g = Svg()
    tr = read("tray", "quatrefoil_r4_"); o = feature(doc, "Tray", tr); bb = tight_bb(tr)
    MIL = 0.0254
    XB, YS, ZS = 71.25, -10.2, 8.4                                  # board back face (datum D), sensor centre (r4_pololu.py)
    SY, SZ = YS + 100 * MIL - 348 * MIL, ZS + 301 * MIL - 400 * MIL  # M2 pilot axis: the board's -y hole
    XP0 = 67.2                                                       # pilot bottom
    BOSS_Y0, BOSS_Y1 = -18.2, -14.8
    posts = {"H1": (-12.75, 14.75, 4.5), "H2": (12.75, 14.75, 4.5), "H3": (-12.75, -10.75, 4.5), "H4": (12.75, -10.75, 4.5), "H5": (-10.7, -46.2, 3.0), "H6": (10.7, -46.2, 3.0)}
    tb4 = {"B1": (19.6, 19.6), "B2": (-19.6, 19.6), "B3": (-19.6, -19.6), "B4": (19.6, -19.6)}
    cropD = fuzzy_common(tr, Part.makeBox(20.0, 9.0, 11.0, V(60.0, -21.0, -1.0))); od = feature(doc, "PololuBoss", cropD)
    top = add_view(doc, page, "Top", [o], (0, 0, 1), (1, 0, 0), 1.0, 102, 192)
    front = add_view(doc, page, "Front", [o], (0, -1, 0), (1, 0, 0), 1.0, 102, 92)
    right = add_view(doc, page, "Right", [o], (1, 0, 0), (0, 1, 0), 1.0, 264, 92)
    detD = add_view(doc, page, "DetailD", [od], (1, 0, 0), (0, 1, 0), 5.0, 236, 206)
    baseE = add_view(doc, page, "BossTop", [od], (0, 0, 1), (1, 0, 0), 5.0, 330, 60); hide(baseE)
    secE = add_section(doc, page, "SectionE", baseE, [od], (0, 0, 1), (69.0, SY, SZ), (1, 0, 0), 5.0, 342, 210, "E")
    d_, x_ = iso_dir((1, -1, 0.9)); iso = add_view(doc, page, "Iso", [o], d_, x_, 0.5, 250, 138, lw=0.35); iso.CoarseView = True
    views = [top, front, right, detD, secE, iso]
    settle(doc, views + [baseE], 150.0)
    gd = Geo(detD); gd.fix_circles(1.6, [(XB, SY, SZ)])
    ep, cp = gd.circle(1.6, (XB, SY, SZ))
    gt = Geo(top); gt.fix_extent(bb)
    hb = gt.circle(1.7, (19.6, 19.6, 0.8))
    gf = Geo(front); gf.fix_extent(bb); ecv, ccv = gf.circle(2.3, (XP, CAM_Y - 10.8, ZCAM))
    ex_x = TechDraw.makeExtentDim(top, [], 0); ex_y = TechDraw.makeExtentDim(top, [], 1)
    wE = cropD.slice(V(0, 0, 1), SZ); ancE = [tuple(v.Point) for w in wE for v in w.Vertexes][:3]
    settle(doc, views + [baseE], 150.0)
    gt, gf, gr = Geo(top), Geo(front), Geo(right)
    for gg in (gt, gf, gr):
        gg.fix_extent(bb)
    gd = Geo(detD); gd.fix_circles(1.6, [(XB, SY, SZ)]); gE = Geo(secE, ancE)
    # ---- reference sizes and the fits
    extent(ex_x, sheet, "overall length", top, 0, gt.paper((0, -58.0, 0))[1] - 8.0, "tray tight box x", round(bb[3] - bb[0], 3), "(%.1f)", 0.06)
    extent(ex_y, sheet, "overall width", top, gt.paper((-78.1, 0, 0))[0] - 8.0, 0, "tray tight box y", round(bb[4] - bb[1], 3), "(%.1f)", 0.06)
    dhb = add_dim(doc, page, sheet, "tray screw holes (datum B)", top, "Diameter", [hb[0]], gt.paper((19.6, 19.6, 0))[0] + 34.0, gt.paper((0, 44.0, 0))[1],
                  "2 x 0.85 (r3_build stage_tray)", 1.7, "4X ⌀%.1f", tol=("+0.10", "-0.20"))
    dia_style(dhb)
    dch = add_dim(doc, page, sheet, "camera slot between the cheeks", top, "DistanceY", [gt.vertex((63.6, CAM_Y - 9.6, ZCAM + 3.4)), gt.vertex((63.6, CAM_Y + 9.6, ZCAM + 3.4))],
                  gt.paper((76.0, 0, 0))[0] + 10.0, gt.paper((0, CAM_Y, 0))[1], "2 x 9.6 (r3_build stage_tray)", 19.2, "%.1f", tol=("+0.20", "0"))
    dcv = add_dim(doc, page, sheet, "camera pivot holes", front, "Diameter", [ecv], gf.paper((76.0, 0, 0))[0] + 10.0, gf.paper((0, 0, 21.85))[1] + 3.0,
                  "2 x 1.15 (r3_build stage_tray)", 2.3, "2X ⌀%.1f", tol=("+0.10", "-0.25"))
    dia_style(dcv)
    # ---- detail D (from +x): Pololu boss and the M2 pilot
    dpl = add_dim(doc, page, sheet, "M2 pilot (datum E)", detD, "Diameter", [ep], gd.paper((XB, BOSS_Y1, 0))[0] + 18.0, gd.paper((XB, 0, 9.5))[1] + 6.0,
                  "2 x 0.8 (r4_pololu.py)", 1.6, "⌀%.1f", tol=("+0.10", "-0.25"))
    dia_style(dpl)
    add_dim(doc, page, sheet, "boss width", detD, "DistanceX", [gd.vertex((XB, BOSS_Y0, 7.6)), gd.vertex((XB, BOSS_Y1, 7.6))], gd.paper((XB, (BOSS_Y0 + BOSS_Y1) / 2, 0))[0],
            gd.paper((0, 0, 7.6))[1] + 8.0, "18.2 - 14.8 (r4_pololu.py)", 3.4, "%.1f")
    # ---- section E-E (horizontal through E): pilot depth, seat face D
    add_dim(doc, page, sheet, "pilot depth from D", secE, "DistanceX", [gE.vertex((XP0, SY - 0.8, SZ)), gE.vertex((XB, SY - 0.8, SZ))], gE.paper(((XP0 + XB) / 2, 0, 0))[0],
            gE.paper((0, BOSS_Y0, 0))[1] - 8.0, "71.25 - 67.2 (r4_pololu.py)", round(XB - XP0, 4), "%.2f")
    add_dim(doc, page, sheet, "boss depth", secE, "DistanceX", [gE.vertex((66.7, BOSS_Y1, SZ)), gE.vertex((XB, BOSS_Y1, SZ))], gE.paper(((66.7 + XB) / 2, 0, 0))[0],
            gE.paper((0, BOSS_Y1, 0))[1] + 8.0, "71.25 - 66.7 (r4_pololu.py)", round(XB - 66.7, 4), "%.2f")
    doc.recompute(); pump(10, 25)
    # ---- annotations
    titles(g, top, ["TOP VIEW", "SCALE 1:1"], 15.0); titles(g, front, ["FRONT VIEW", "SCALE 1:1"], 10.0); titles(g, right, ["RIGHT SIDE VIEW", "SCALE 1:1"], 10.0)
    titles(g, detD, ["DETAIL D, SENSOR BOSS FROM +X", "SCALE 5:1"], 12.0); titles(g, secE, ["SECTION E-E (PARTIAL)", "SCALE 5:1"], 13.0); titles(g, iso, ["ISOMETRIC VIEW", "SCALE 1:2"], 6.0)
    rows = []
    hcyl = cyl_axes(tr, 0.85, (0, 0, 1))
    for k, (x, y) in tb4.items():
        m_ = near(hcyl, (x, y, 0.0)); mx, my = (m_[1].x, m_[1].y) if m_ else (float("nan"), float("nan"))
        record(sheet, "hole %s x (table)" % k, mx, "r3_build BOSS", x, shown=fmt2(mx)); record(sheet, "hole %s y (table)" % k, my, "r3_build BOSS", y, shown=fmt2(my))
        rows.append((k, fmt2(mx), fmt2(my), "")); q = gt.page((x, y, 0))
        g.centre_mark(q, 0.85, 1.6); g.text(q[0] + 2.4 * (1 if x > 0 else -1), q[1] - 3.6, k, 2.6, "start" if x > 0 else "end", True)
    pcyl = cyl_axes(tr, 0.6, (0, 0, 1))
    for k, (x, y, dp) in posts.items():
        m_ = near(pcyl, (x, y, 0.0)); mx, my = (m_[1].x, m_[1].y) if m_ else (float("nan"), float("nan"))
        tops = [f.BoundBox.ZMax for f in tr.Faces if type(f.Surface).__name__ == "Cylinder" and abs(f.Surface.Radius - dp / 2) < 0.01 and math.hypot(f.Surface.Center.x - x, f.Surface.Center.y - y) < 0.05]
        mz = max(tops) if tops else float("nan")
        record(sheet, "post %s x (table)" % k, mx, "carrier design %s" % k, x, shown=fmt2(mx)); record(sheet, "post %s y (table)" % k, my, "carrier design %s" % k, y, shown=fmt2(my))
        record(sheet, "post %s top z (table)" % k, mz, "ZCU 2.5 (r3_layout)", 2.5, shown=fmt2(mz))
        rows.append((k, fmt2(mx), fmt2(my), fmt2(mz))); q = gt.page((x, y, 0))
        g.centre_mark(q, dp / 2, 1.2); g.text(q[0] + (dp / 2 + 0.8) * (1 if x > 0 else -1), q[1] + 2.2, k, 2.6, "start" if x > 0 else "end", True)
    dface = [f for f in tr.Faces if type(f.Surface).__name__ == "Plane" and abs(abs(f.normalAt(0, 0).x) - 1) < 1e-6 and f.BoundBox.YMin > BOSS_Y0 - 0.01 and f.BoundBox.YMax < BOSS_Y1 + 0.01 and f.BoundBox.XMin > 70.0]
    dx_ = dface[0].BoundBox.XMin if dface else float("nan")
    record(sheet, "seat face D x (table)", dx_, "XB (r4_pololu.py)", XB, shown=fmt2(dx_)); rows.append(("D", fmt2(dx_), "", ""))
    e_ = near(cyl_axes(tr, 0.8, (1, 0, 0)), (XB, SY, SZ)); ey, ez = (e_[1].y, e_[1].z) if e_ else (float("nan"), float("nan"))
    record(sheet, "pilot axis E y (table)", ey, "r4_pololu.py", SY, shown=fmt2(ey)); record(sheet, "pilot axis E z (table)", ez, "r4_pololu.py", SZ, shown=fmt2(ez))
    rows.append(("E", "", fmt2(ey), fmt2(ez)))
    pv = near(cyl_axes(tr, 1.15, (0, 1, 0)), (XP, CAM_Y, ZCAM)); px_, pz_ = (pv[1].x, pv[1].z) if pv else (float("nan"), float("nan"))
    record(sheet, "camera pivot x (table)", px_, "XCAM + PIVOT", XP, shown=fmt2(px_)); record(sheet, "camera pivot z (table)", pz_, "ZCAM", ZCAM, shown=fmt2(pz_))
    rows.append(("P", fmt2(px_), "", fmt2(pz_)))
    g.centre_line(gt.page((-26.0, 0, 0)), gt.page((26.0, 0, 0))); g.centre_line(gt.page((0, -26.0, 0)), gt.page((0, 26.0, 0)))
    g.centre_line(gt.page((XB - 6.0, SY, 0)), gt.page((XB + 2.5, SY, 0)))
    if ccv:
        q = gf.page((XP, 0, ZCAM)); g.centre_mark(q, 1.15, 2.0); g.text(q[0] - 2.6, q[1] + 2.6, "P", 2.6, "end", True)
    g.centre_mark(gd.page((XB, SY, SZ)), 0.8 * 5, 2.0)
    g.centre_line(gE.page((XP0 - 2.0, SY, SZ)), gE.page((XB + 2.5, SY, SZ)))
    g.cut_line(gd.page((XB, BOSS_Y0 - 2.4, SZ)), gd.page((XB, BOSS_Y1 + 2.4, SZ)), "E", (0.0, -1.0))
    pD = gt.page((76.0, (BOSS_Y0 + BOSS_Y1) / 2, 0)); g.leader((pD[0] + 9.0, pD[1]), (pD[0] + 0.5, pD[1])); g.text(pD[0] + 12.0, pD[1] - 1.5, "D", 4.0, "middle", True)
    g.datum(gf.page((-30.0, 0, 0.0)), (0.0, -1.0), "A", 4.0)
    fcf_below(g, top, dhb, dim_w("4X ⌀1.7", ("+0.10", "-0.20")), "pos", "0.2", ("A",), dia=True, datum="B")
    fcf_below(g, front, dcv, dim_w("2X ⌀2.3", ("+0.10", "-0.25")), "pos", "0.2", ("A", "B"), dia=True)
    tD = gE.page((XB, BOSS_Y0 + 0.5, SZ)); g.datum(tD, (1.0, 0.0), "D", 6.0)
    tDp = gE.page((XB, BOSS_Y1 - 0.5, SZ)); fx, fy = tDp[0] + 6.0, tDp[1] + 16.0
    w, h = g.fcf(fx, fy, "prof", "0.1", ("A", "B")); g.leader((fx, fy - h / 2), tDp)
    fcf_below(g, detD, dpl, dim_w("⌀1.6", ("+0.10", "-0.25")), "pos", "0.2", ("D", "A", "B"), dia=True, datum="E")
    q5 = gt.page((-10.7, -46.2, 0)); q5t = (q5[0] - 1.5 * 0.7071, q5[1] - 1.5 * 0.7071)
    q6 = gt.page((10.7, -46.2, 0)); q6t = (q6[0] + 1.5 * 0.7071, q6[1] - 1.5 * 0.7071)
    callout(g, (q6[0] + 24.0, q6[1] + 1.0), q6t, [["6X", ("dia",), "1.2 ±0.1 PILOT,"], ["POSTS H1 TO H6"]], ("pos", "0.2", ("A", "B"), True))
    q1 = gt.page((-12.75, 14.75, 0)); q1t = (q1[0] - 2.25 * 0.7071, q1[1] + 2.25 * 0.7071)
    callout(g, (q1[0] - 50.0, q1[1] + 30.0), q1t, [["6X POST TOP, Z IN TABLE"]], ("prof", "0.2", ("A",)))
    g.table(330.0, 130.0, "BASIC, FROM THE CENTRE OF B AND FROM A", ("TAG", "X", "Y", "Z"), rows, [12.0, 20.0, 20.0, 18.0], boxed=(1, 2, 3))
    notes = STD_NOTES + ["BUILD ORIENTATION: DATUM A ON THE PLATE. SUPPORTS: TREE, FROM THE PLATE ONLY."] + std_tail(5.793) + [
        "RANGE SENSOR: POLOLU 3417 BOARD, BACK ON D, ONE M2 X 5 SCREW INTO E; ITS +Y EDGE SITS UNDER THE HOOK.",
        "CARRIER BOARD SCREWS INTO THE H1 TO H6 PILOTS; THE XIAO RETAINER FEET SHARE H5 AND H6 (SHEET 6). P: CAMERA PIVOT AXIS, ALONG Y."]
    g.notes(18.0, 64.0, notes, width=250.0, lead=3.9)
    g.frame_and_title(n, TITLES[n])
    finish_template(page, tpl, g, sheet)
    return page, views


def tight_bb(shape):
    """Tight box from a 0.01 mm mesh (Shape.BoundBox and optimalBoundingBox both run loose on spline faces)."""
    import MeshPart
    b = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1).BoundBox
    return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)


def cyl_axes(shape, r, axis, tol=0.01):
    """(centre, unit axis) of every cylindrical face of radius r whose axis is parallel to axis."""
    out = []
    for f in shape.Faces:
        sf = f.Surface
        if type(sf).__name__ == "Cylinder" and abs(sf.Radius - r) < tol and abs(abs(sf.Axis.dot(V(*axis))) - 1) < 1e-6:
            out.append((sf.Center, sf.Axis))
    return out


def near(cands, p, tol=0.05):
    """Centre of the axis in cands passing nearest the point p (distance of p to the axis line)."""
    best = None
    for c, a in cands:
        d = (V(*p) - c); d = d - a * d.dot(a)
        if d.Length < tol and (best is None or d.Length < best[0]):
            best = (d.Length, c, a)
    return best


def fmt2(v):
    return "%.2f" % v


def record_bore(sheet, nose):
    """Camera bore diameter from the B-rep (cylindrical face on the 10 deg axis) and from its two edges in the cut plane."""
    r = None
    for f in nose.Faces:
        s = f.Surface
        if type(s).__name__ == "Cylinder" and abs(abs(s.Axis.x) - math.cos(math.radians(10))) < 1e-3 and s.Radius > 5:
            r = s.Radius
    d = 2 * r if r else EYE_D
    record(sheet, "camera bore (callout)", d, "2 x EYE r0 6.95 (r3_build)", EYE_D, shown="dia %.1f" % d)
    return d


def record_tof(sheet, fr):
    r = None
    for f in fr.Faces:
        s = f.Surface
        if type(s).__name__ == "Cylinder" and abs(abs(s.Axis.x) - 1) < 1e-6 and abs(s.Center.y - TOF_Y) < 0.01 and abs(s.Center.z - TOF_Z) < 0.01:
            r = s.Radius
    d = 2 * r if r else TOF_EYE_D
    record(sheet, "range sensor eye (callout)", d, "2 x TOF_EYE r0 5.4 (r3_build)", TOF_EYE_D, shown="dia %.1f" % d)
    return d


SHEET_FN = {1: "sheet1", 2: "sheet2", 3: "sheet3", 4: "sheet4", 5: "sheet5", 6: "sheet6"}


def main():
    say("=" * 30, "sheets", SHEETS, "GUI", GUI, "platform", QtGui.QGuiApplication.platformName() if GUI else "-")
    os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
    doc = App.newDocument("pursuit_r3_drawings", hidden=True) if GUI else App.newDocument("pursuit_r3_drawings")
    done = []
    for s in SHEETS:
        say("sheet", s, NAMES[s])
        page, views = globals()[SHEET_FN[s]](doc)
        settle(doc, views)
        say("  settled")
        export(page, NAMES[s]); done.append(NAMES[s])
    rows = write_dims(done)
    for r in rows:
        if r["sheet"] in done:
            say("  dim %-22s %-42s measured %-9s shown %-12s expected %-8s %s" % (r["sheet"], r["label"], r.get("measured"), r.get("shown"),
                                                                              r.get("expected"), r.get("status")))
    say("done")


try:
    main()
except Exception:
    say(traceback.format_exc())
finally:
    LOG.close()
    os._exit(0)
