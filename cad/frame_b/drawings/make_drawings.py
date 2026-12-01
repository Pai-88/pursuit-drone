# PURSUIT-1 printed parts: dimensioned TechDraw sheets and two frameless line views, exported by FreeCAD as PDF and SVG.
#
#   DWG_SHEETS=n python3 runfc.py make_drawings.py 175      one sheet per process, no window (Qt offscreen platform)
#
#    n  file                 drawing      size  content
#    1  dwg_frame_ga         PUR-FRM-001  A3    frame, general arrangement
#    2  dwg_guard_section    PUR-FRM-002  A4    guard, lip-duct section
#    3  dwg_canopy           PUR-FRM-003  A4    canopy
#    4  dwg_assembly         PUR-FRM-004  A3    assembly, exploded, parts list
#    5  dwg_foot             PUR-FRM-005  A4    foot and its pin fit
#    6  dwg_thrust_stand     PUR-TST-001  A3    thrust stand
#    7  dwg_guard_coupons    PUR-TST-002  A3    guard coupons A to D (PLATE_1)
#    8  dwg_fit_coupons      PUR-TST-003  A3    fit coupons (PLATE_3)
#    9  view_iso             -            -     assembled aircraft, isometric line view, no frame or title block
#   10  view_under           -            -     the same from below
#   11  dwg_vision_mounts    PUR-VIS-001  A3    MaixCAM tray and GC4653 camera adapter (PLATE_4)
#   12  dwg_range_brackets   PUR-VIS-002  A3    front and rear range brackets (PLATE_4)
#
# Reads params.json, out/checks.json, out/checks_canopy.json, out/coupons_v32.json, out_aero/checks_aero.json,
# out_stand/checks.json, out/checks_vision.json, out/checks_tof.json and the STEP outputs (frame_b3_assembly.step,
# frame_only.step, canopy.step, stand.step, vision_parts.step, vision_bought_ghosts.step, tof_parts.step,
# tof_bought_ghosts.step). The guard coupons and the snap coupon have no STEP output: they are rebuilt here by the
# definitions in coupons_aero.py and canopy.py (executed up to the point where those scripts start writing files).
# Changes none of the inputs. Writes docs/record/fig/<file>.pdf, <file>.svg and dwg_dims.json (override the folder with
# DWG_OUT; the as-ordered set of 2026-11-22 is in cad/frame_b/drawings/sheets).
#
# Every dimension is a TechDraw dimension attached to model geometry; the number printed is the one FreeCAD measures.
# The list entry "expect" in a sheet only says which params.json, checks or script constant the measured value should
# equal; it is written to dwg_dims.json beside the measured value and never changes what is drawn. Masses are recorded
# the same way (volume of the drawn solid times params.rho, against the checks file).
#
# Notes for whoever edits this:
#   * Dimension lines, balloons and the title block only render through the GUI exporter (TechDrawGui.exportPageAs...).
#   * On the offscreen platform FreeCAD 1.1 deadlocks in its notification area: the Qt warning "This plugin does not
#     support raise()" is sent back into the notifier while it holds its own mutex. Replacing the Qt message handler
#     (first lines of main) removes the loop. The document is created hidden, so no 3D view (OpenGL) is ever opened.
#   * The lip of the guard is a 16 segment polyline revolved, so it is 16 cone bands. With the STEP read option
#     read.encoderegularity.angle = 0.12 rad the band joints (5.6 deg) count as tangent and are not drawn; every other
#     edge of the model stays. Geometry is not touched.
#   * getVertexByIndex / getEdgeByIndex use the same numbering as "VertexN" / "EdgeN" and unscaled view coordinates,
#     y up, origin at the view centre (getVisibleEdges gives scaled ones). Set References2D before Type.
#   * Any property change on a view after its hidden line removal (a moved view, an edge format, a balloon or table
#     added later) reruns that removal at the next recompute: place balloons and tables before the first recompute and
#     hide facet joints after the last one (POST), or a sheet with big views runs into the watchdog.
#   * A section must hang on a base view with the same Source (the section uses the base's shape). A detail of a section
#     is drawn without hatching. Cosmetic lines and circles draw dashed whatever style is passed (FreeCAD 1.1), and are
#     invisible unless the colour's fourth value is 1.0.
#   * CoarseView (polygonal hidden line removal) keeps the silhouette of the faceted lip noses whole in views from above;
#     the exact removal breaks it into dots there.
import json, math, os, re, shutil, subprocess, sys, tempfile, threading, time, traceback

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FRAME_B = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(FRAME_B))
OUT = os.environ.get("DWG_OUT", os.path.join(REPO, "docs", "record", "fig"))
SHEETS = [int(s) for s in os.environ.get("DWG_SHEETS", "1,2,3,4,5,6,7,8,9,10,11,12").replace(" ", "").split(",") if s]
NAMES = {1: "dwg_frame_ga", 2: "dwg_guard_section", 3: "dwg_canopy", 4: "dwg_assembly", 5: "dwg_foot", 6: "dwg_thrust_stand",
         7: "dwg_guard_coupons", 8: "dwg_fit_coupons", 9: "view_iso", 10: "view_under", 11: "dwg_vision_mounts",
         12: "dwg_range_brackets"}
DWG_NO = {1: "PUR-FRM-001", 2: "PUR-FRM-002", 3: "PUR-FRM-003", 4: "PUR-FRM-004", 5: "PUR-FRM-005",
          6: "PUR-TST-001", 7: "PUR-TST-002", 8: "PUR-TST-003", 11: "PUR-VIS-001", 12: "PUR-VIS-002"}
SHEET_NO = {n: k + 1 for k, n in enumerate(sorted(DWG_NO))}      # 9 and 10 are line views, not numbered sheets
N_SHEETS = len(DWG_NO)
LOG = open(os.path.join(HERE, "make_drawings.log"), "a", encoding="utf-8")
T0 = time.time()


def say(*a):
    LOG.write("%7.1f  " % (time.time() - T0) + " ".join(str(x) for x in a) + "\n"); LOG.flush()


WATCHDOG_S = float(os.environ.get("DWG_WATCHDOG", "170"))   # the big views (sheets 1, 4, 9, 10) may need more on a busy machine
threading.Timer(WATCHDOG_S, lambda: (say("WATCHDOG: %.0f s, giving up" % WATCHDOG_S), os._exit(3))).start()

import FreeCAD as App, Part, TechDraw   # noqa: E402
from FreeCAD import Vector as V          # noqa: E402

GUI = bool(App.GuiUp)
if GUI:
    import FreeCADGui as Gui, TechDrawGui   # noqa: E402
    from PySide import QtCore, QtGui        # noqa: E402
    QtCore.qInstallMessageHandler(lambda *a: None)     # see the note on the offscreen deadlock above

P = {k: v for k, v in json.load(open(os.path.join(FRAME_B, "params.json"))).items() if not k.startswith("_")}
CK = json.load(open(os.path.join(FRAME_B, "out", "checks.json")))
CC = json.load(open(os.path.join(FRAME_B, "out", "checks_canopy.json")))
CA = json.load(open(os.path.join(FRAME_B, "out_aero", "checks_aero.json")))
CS = json.load(open(os.path.join(FRAME_B, "out_stand", "checks.json")))
CV = json.load(open(os.path.join(FRAME_B, "out", "coupons_v32.json")))
CVI = json.load(open(os.path.join(FRAME_B, "out", "checks_vision.json")))
CT = json.load(open(os.path.join(FRAME_B, "out", "checks_tof.json")))
DATE = "2026-11-22"
DESIGNER = "Paing Hein Htet"
SMOOTH_RAD = 0.12
FONT = 3.5                                 # dimension text height on paper, mm (2.5 when an A3 sheet is printed on A4)
S2 = math.sqrt(2.0)
THROAT_PM = (round(2 * P["tol_throat_r"], 3), "2 x params.tol_throat_r, the throat print term of the tip clearance stack")

# ---------------------------------------------------------------- model
T = P["plate_t"]
R_M = P["wb"] / 2                          # motor circle radius
MXY = R_M / S2                             # |x| = |y| of every motor axis
RI = P["prop_d"] / 2 + P["lipduct_tip_gap"]     # throat radius
WALL = P["wall"]
Z_P = CK["z_prop"]
Z_TOP = CK["z_ring_top"]
R_OD = CK["tip_clearance"]["guard_od"] / 2
sys.path.insert(0, os.path.join(REPO, "sim", "duct_cfd"))
sys.path.insert(0, FRAME_B)                # pod_locate.py: motor pins, leads, XT30 and antennas (read only)
import guard_profiles as gp                # noqa: E402  the section frame.py revolves into each guard (read only)
import onboard_parts as ob                 # noqa: E402  the vision and range parts as vision_tray.py and tof_mounts.py build them
import pod_locate as plc                   # noqa: E402  cell seat height and cell offset (read only)
GUARD_SEC = gp.section("lip", P["lipduct_tip_gap"], P=dict(gp.P_DEFAULT, prop_d=P["prop_d"], plate_t=T, motor_seat_h=P["motor_seat_h"],
                       prop_above_seat=P["prop_above_seat"], wall=WALL), rl=P["lipduct_rl"], throat_above=P["lipduct_throat_above"])


def read_step(name):
    s = Part.Shape(); s.read(os.path.join(FRAME_B, "out", name)); return s


def load_model():
    """Frame, feet and canopy from the STEP outputs, with band joints under SMOOTH_RAD marked tangent."""
    try:
        Part.setStaticValue("read.encoderegularity.angle", SMOOTH_RAD)
    except Exception:
        read_step("canopy.step")           # the STEP reader registers the option on first use
        Part.setStaticValue("read.encoderegularity.angle", SMOOTH_RAD)
    asm = read_step("frame_b3_assembly.step")
    solids = sorted(asm.Solids, key=lambda s: -s.Volume)
    can = read_step("canopy.step")
    return solids[0], solids[1:], can


def feature(doc, name, shape):
    o = doc.addObject("Part::Feature", name); o.Shape = shape; return o


# ---------------------------------------------------------------- pages and views
def pump(n=4, ms=25):
    if GUI:
        for _ in range(n):
            QtGui.QApplication.processEvents(); QtCore.QThread.msleep(ms)


def n_edges(view):
    try:
        return len(view.getVisibleEdges())
    except Exception:
        return -1


def settle(doc, views, timeout=60.0):
    """Recompute, then wait until the hidden line threads of all views have delivered and stopped changing."""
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


def blank_template(w, h):
    """An empty SVG template w x h mm (a page with no frame and no title block)."""
    path = os.path.join(tempfile.gettempdir(), "pursuit_blank_%.1fx%.1f.svg" % (w, h))
    with open(path, "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<svg width="%.2fmm" height="%.2fmm" viewBox="0 0 %.2f %.2f" '
                'version="1.1" xmlns="http://www.w3.org/2000/svg"></svg>\n' % (w, h, w, h))
    return path


def new_page(doc, name, size, fields, template=None):
    page = doc.addObject("TechDraw::DrawPage", name)
    tpl = doc.addObject("TechDraw::DrawSVGTemplate", name + "_template")
    tpl.Template = template or os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", "ISO",
                                            "%s_Landscape_ISO5457_advanced.svg" % size)
    page.Template = tpl
    dump("DrawPage", page)
    for name_ in ("First Angle", "First angle"):
        try:
            page.ProjectionType = name_; break
        except Exception:
            pass
    doc.recompute()
    if not fields:
        return page
    et = dict(tpl.EditableTexts)
    missing = [k for k in fields if k not in et]
    if missing:
        say("  title block fields not in the template:", missing)
    et.update({k: v for k, v in fields.items() if k in et})
    tpl.EditableTexts = et
    return page


def title_fields(n, subtitle, mass, scale, doctype, material="PLA, FDM"):
    return {"title": "PURSUIT-1", "supplementary_title_1": subtitle, "supplementary_title_2": mass,
            "drawing_number": DWG_NO[n], "sheet_number": "%d / %d" % (SHEET_NO[n], N_SHEETS), "date_of_issue": DATE,
            "creator": DESIGNER, "approval_person": "-", "scale": scale, "part_material": material,
            "general_tolerances": "Not toleranced", "revision_index": "A", "language_code": "EN",
            "document_type": doctype, "document_status": "Issued",
            "responsible_department": "-", "legal_owner_1": DESIGNER, "legal_owner_2": "", "legal_owner_3": "",
            "legal_owner_4": ""}


DUMPED = set()


def dump(tag, obj):
    """Property names of an object type, once per run, to the log (handy when a FreeCAD update renames one)."""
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


def style_view(v, lw, smooth=False):
    v.SmoothVisible = smooth; v.SeamVisible = False; v.IsoVisible = False
    v.HardHidden = False; v.SmoothHidden = False; v.SeamHidden = False; v.IsoHidden = False
    dump(v.TypeId, v)
    if GUI:
        vo = v.ViewObject
        dump(v.TypeId + ".ViewObject", vo)
        for k, val in (("LineWidth", lw), ("HiddenWidth", 0.13), ("IsoWidth", 0.13), ("ExtraWidth", 0.13),
                       ("KeepLabel", False), ("FaceTransparency", 100), ("FaceColor", (1.0, 1.0, 1.0)),
                       ("ArcCenterMarks", False), ("HorizCenterLine", False), ("VertCenterLine", False)):
            if hasattr(vo, k):
                try:
                    setattr(vo, k, val)
                except Exception as e:
                    say("    view style %s: %s" % (k, e))


def hide(v):
    """Keep a view in the document (other views depend on it) but do not draw it."""
    try:
        v.Visibility = False
    except Exception:
        pass
    if GUI:
        v.ViewObject.Visibility = False


def hide_edges(view, geo, test):
    """Switch off the drawing of the view edges for which test(index, edge) is true. Returns how many."""
    n = 0
    for i, e in enumerate(geo.edges):
        if test(i, e):
            view.formatGeometricEdge(i, 1, 0.1, (0.0, 0.0, 0.0, 0.0), False); n += 1
    return n


def add_view(doc, page, name, src, direction, xdir, scale, x, y, lw=0.35, smooth=False):
    v = doc.addObject("TechDraw::DrawViewPart", name); page.addView(v)
    v.Source = src; v.Direction = V(*direction); v.XDirection = V(*xdir)
    v.ScaleType = "Custom"; v.Scale = scale; v.X, v.Y = x, y
    style_view(v, lw, smooth)
    return v


def add_section(doc, page, name, base, src, normal, origin, xdir, scale, x, y, symbol, lw=0.35):
    s = doc.addObject("TechDraw::DrawViewSection", name); page.addView(s)
    s.BaseView = base; s.Source = src
    s.SectionDirection = "Aligned"
    s.SectionNormal = V(*normal); s.SectionOrigin = V(*origin)
    s.Direction = V(*normal); s.XDirection = V(*xdir)
    s.SectionSymbol = symbol
    s.ScaleType = "Custom"; s.Scale = scale; s.X, s.Y = x, y
    style_view(s, lw)
    if GUI:
        for k, val in (("HatchColor", (0.0, 0.0, 0.0)), ("WeightPattern", 0.13)):
            try:
                setattr(s.ViewObject, k, val)
            except Exception as e:
                say("    section style %s: %s" % (k, e))
    return s


def note(doc, page, name, lines, x, y, size=3.5, bold=False):
    a = doc.addObject("TechDraw::DrawViewAnnotation", name); page.addView(a)
    a.Text = list(lines); a.TextSize = size; a.Font = "osifont"; a.X, a.Y = x, y
    try:
        a.TextStyle = "Bold" if bold else "Normal"
    except Exception:
        pass
    return a


def notes(doc, page, name, lines, x, y, size=3.5):
    """NOTES block: a heading, then numbered notes; a line starting with '+' continues the note above it."""
    out, k = ["NOTES"], 0
    for s in lines:
        if s.startswith("+"):
            out.append("\u00a0" * 4 + s[1:])
        else:
            k += 1; out.append("%d. %s" % (k, s))
    return note(doc, page, name, out, x, y, size)


# ---------------------------------------------------------------- finding model features in a view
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
        """Position on paper relative to the view centre (what a dimension's X, Y mean) of a model point."""
        s = self.view.Scale; u, v = self.uv(p); return u * s + dx, v * s + dy

    def _hits(self, off, anchors, tol):
        n = 0
        for a in anchors:
            x, y = self.raw(a); x += off[0]; y += off[1]
            if any(abs(x - vx) < tol and abs(y - vy) < tol for vx, vy in self.verts):
                n += 1
        return n

    def fix_origin(self, anchors, tol=0.05):
        """Section and detail views are centred on the cut shape, not on the source. Find the offset that puts the
        anchor model points (known vertices) on vertices of the view, then remove the mean residual."""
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

    def vertex_at(self, x, y, tol=0.05, what=""):
        """Name of the view vertex at view point (x, y)."""
        if not self.verts:
            return None
        i = min(range(len(self.verts)), key=lambda k: (self.verts[k][0] - x) ** 2 + (self.verts[k][1] - y) ** 2)
        d = math.hypot(self.verts[i][0] - x, self.verts[i][1] - y)
        if d > tol:
            say("    no vertex of %s within %.2f of view point (%.3f, %.3f) %s (nearest %.3f)" % (self.view.Name, tol, x, y, what, d))
            return None
        return "Vertex%d" % i

    def vertex(self, p, tol=0.05):
        """Name of the view vertex at model point p."""
        x, y = self.uv(p)
        return self.vertex_at(x, y, tol, "= model %s" % (tuple(round(c, 3) for c in p),))

    def circle(self, dia, near, tol=0.02, ptol=0.05):
        """Name and centre of a circular edge of diameter dia whose centre is the projection of model point near."""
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
        """Name of the straight edge that runs between model points a and b."""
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


# ---------------------------------------------------------------- dimensions
RECORD = []
POST = []                                  # callables run after a sheet's last recompute, before the export


def style_dim(d, style="ISO Oriented"):
    if not GUI:
        return
    vo = d.ViewObject
    for k, val in (("Fontsize", FONT), ("Font", "osifont"), ("LineWidth", 0.18), ("Arrowsize", 2.5),
                   ("StandardAndStyle", style), ("GapFactorISO", 1.0)):
        if hasattr(vo, k):
            try:
                setattr(vo, k, val)
            except Exception as e:
                say("    dim style %s: %s" % (k, e))


def add_dim(doc, page, sheet, label, view, kind, refs, x, y, key, expect, fmt="%.1f", style="ISO Oriented", ref_note=None,
            tol=0.001, pm=None):
    """A TechDraw dimension on view between the named sub-elements; the text sits at paper position (x, y) from the
    view centre. key/expect/tol: which params.json or checks value the measured one should equal and how closely
    (0.05 for a checks value that was rounded to one decimal); they go to dwg_dims.json only. pm: (value, source) of
    an equal plus-minus tolerance printed after the number."""
    if any(r is None for r in refs):
        say("  SKIPPED dimension '%s': a reference was not found" % label)
        RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "measured": None, "expected_key": key,
                       "expected": expect, "shown": None, "status": "not drawn: reference not found"})
        return None
    d = doc.addObject("TechDraw::DrawViewDimension", "Dim"); page.addView(d)
    d.References2D = [(view, r) for r in refs]
    d.Type = kind
    d.FormatSpec = fmt; d.ShowUnits = False
    d.X, d.Y = x, y
    if pm:
        d.EqualTolerance = True; d.OverTolerance = pm[0]; d.FormatSpecOverTolerance = "%.1f"
    style_dim(d, style)
    if kind == "Radius" and GUI:
        d.ViewObject.RenderingExtent = "Minimal"
    RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "obj": d, "expected_key": key, "expected": expect,
                   "tol": tol, "note": ref_note})
    if pm:
        RECORD[-1]["tolerance"] = "+-%g (%s)" % pm
    return d


def extent(d, sheet, label, view, x, y, key, expect, fmt, tol, ref_note):
    """Place and register an extent dimension made by TechDraw.makeExtentDim."""
    if d is None:
        say("  SKIPPED extent dimension '%s'" % label); return
    d.X, d.Y = x, y; d.FormatSpec = fmt; d.ShowUnits = False; style_dim(d)
    RECORD.append({"sheet": sheet, "label": label, "view": view.Name, "obj": d, "expected_key": key, "expected": expect,
                   "tol": tol, "note": ref_note})


def record_mass(sheet, label, shape, key, expect, tol=0.005):
    """A mass row for dwg_dims.json: the drawn solid's volume times params.rho against a checks value (g)."""
    m = shape.Volume * P["rho"] * 1e-3
    RECORD.append({"sheet": sheet, "label": label, "view": None, "type": "mass", "measured": round(m, 4),
                   "shown": "%.2f g" % m, "expected_key": key, "expected": expect, "tol": tol})
    return m


def record_derived(sheet, label, fn, key, expect, tol=0.001, fmt="%.2f"):
    """A row computed from measured dimensions (fn takes the dimension objects' raw values when the record closes)."""
    RECORD.append({"sheet": sheet, "label": label, "view": None, "type": "derived", "fn": fn, "fmt": fmt,
                   "expected_key": key, "expected": expect, "tol": tol})


def close_record():
    out = []
    for r in RECORD:
        fn = r.pop("fn", None); fmt = r.pop("fmt", None)
        if fn is not None:
            try:
                v = fn(); r["measured"] = round(v, 4); r["shown"] = fmt % v
            except Exception as e:
                r["measured"] = None; r["status"] = "not computed: %s" % e
        d = r.pop("obj", None); tol = r.pop("tol", 0.001)
        if d is not None:
            raw = d.getRawValue()
            r["type"] = d.Type
            r["measured"] = round(raw, 4)
            r["shown"] = (d.FormatSpec % raw).replace("\u2300", "dia ").replace("\u00b0", " deg")
        if r.get("measured") is not None and "status" not in r:
            if r["expected"] is None:
                r["status"] = "reference only"
            else:
                r["difference"] = round(r["measured"] - r["expected"], 4)
                r["status"] = "match" if abs(r["measured"] - r["expected"]) <= tol + 1e-9 else "MISMATCH"
        if not r.get("note"):
            r.pop("note", None)
        out.append(r)
    return out


def write_dims(sheets_done):
    path = os.path.join(OUT, "dwg_dims.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    order = [NAMES[k] for k in sorted(NAMES)]
    rows = [r for r in old.get("dimensions", []) if r.get("sheet") not in sheets_done] + close_record()
    rows.sort(key=lambda r: order.index(r["sheet"]) if r["sheet"] in order else 99)
    data = {"units": "mm (angles in degrees, masses in g)",
            "measured": "value returned by the FreeCAD TechDraw dimension object (getRawValue), not typed in; a mass is the "
                        "volume of the drawn solid times params.rho",
            "sources": {"params": "cad/frame_b/params.json", "checks": "cad/frame_b/out/checks.json",
                        "checks_canopy": "cad/frame_b/out/checks_canopy.json", "coupons_v32": "cad/frame_b/out/coupons_v32.json",
                        "checks_aero": "cad/frame_b/out_aero/checks_aero.json", "checks_stand": "cad/frame_b/out_stand/checks.json",
                        "stand.py": "cad/frame_b/stand.py (constants at the top of the script)"},
            "dimensions": rows}
    json.dump(data, open(path, "w"), indent=1)
    return rows


def export(page, name):
    if not GUI:
        say("  no GUI: %s not exported" % name)
        return
    try:
        page.ViewObject.doubleClicked()
    except Exception as e:
        say("  page view:", e)
    pump(40, 25)
    pdf = os.path.join(OUT, name + ".pdf"); svg = os.path.join(OUT, name + ".svg")
    TechDrawGui.exportPageAsPdf(page, pdf)
    TechDrawGui.exportPageAsSvg(page, svg)
    say("  exported %s.pdf (%d bytes) and .svg (%d bytes)" % (name, os.path.getsize(pdf), os.path.getsize(svg)))


def box_at(angle_deg, u0, u1, half_w, z0, z1, about=(0.0, 0.0)):
    """Box u0 to u1 along the direction angle_deg (about the vertical through `about`), half_w either side."""
    b = Part.makeBox(u1 - u0, 2 * half_w, z1 - z0, V(u0, -half_w, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), angle_deg); b.translate(V(about[0], about[1], 0))
    return b


# ---------------------------------------------------------------- sheet 1: frame general arrangement
MOTORS = [(MXY, MXY, 45.0), (-MXY, MXY, 135.0), (-MXY, -MXY, 225.0), (MXY, -MXY, 315.0)]     # x, y, outward angle


def lip_band(e):
    """True for a circle or arc that is a joint between two cone bands of a guard lip (seen along the rotor axis)."""
    c = e.Curve
    return type(c).__name__ == "Circle" and RI + 0.004 < c.Radius < R_OD - 0.004


def tidy_plan(view, geo, motors, cheeks=True, bands=True):
    """In a view along z: do not draw the 30 band joints of each lip (they would print as a black ring), the facet
    joints on the round tops of the spokes, nor the facet joints of the camera cheek bosses. Outlines stay."""
    spokes = []
    for mx, my, a in motors:
        cx, cy = geo.uv((mx, my, 0.0))
        for sa in (180.0, 60.0, -60.0):
            t = math.radians(a + sa); ex, ey = geo.uv((mx + math.cos(t), my + math.sin(t), 0.0))
            spokes.append((cx, cy, ex - cx, ey - cy))
    half = P["fin_w"] / 2

    def spoke_facet(e):
        if len(e.Vertexes) != 2:
            return False
        pts = edge_pts(e)                      # ends and middle: the lofted spoke roots give straight B-spline edges
        for cx, cy, ux, uy in spokes:
            ok = True
            for px, py in pts:
                along = (px - cx) * ux + (py - cy) * uy; off = -(px - cx) * uy + (py - cy) * ux
                if not (P["pod_d"] / 2 - 1.0 < along < RI + 0.5 and abs(off) < half - 0.03):
                    ok = False
            if ok:
                return True
        return False

    x0, _ = geo.uv((P["cam_pivot_x"] - 4.0 + 0.3, 0, 0)); x1, _ = geo.uv((P["cam_pivot_x"] + 4.0 - 0.04, 0, 0))

    def cheek_facet(e):
        if type(e.Curve).__name__ != "Line" or len(e.Vertexes) != 2:
            return False
        p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
        return abs(p.x - q.x) < 1e-3 and x0 < p.x < x1 and abs(abs(p.y - q.y) - P["cam_cheek_t"]) < 0.02 \
            and P["cam_w"] / 2 - 0.1 < min(abs(p.y), abs(q.y))

    n = hide_edges(view, geo, lambda i, e: (bands and lip_band(e)) or spoke_facet(e) or (cheeks and cheek_facet(e)))
    say("  %s: %d facet joints not drawn" % (view.Name, n))


def near_seg(p, a, b, tol):
    dx, dy = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(p[0] - a[0], p[1] - a[1]) <= tol
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2; ln = math.sqrt(l2)
    return -tol / ln <= t <= 1 + tol / ln and abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / ln <= tol


def edge_pts(e):
    """End points and middle of a view edge."""
    pts = [(v.Point.x, v.Point.y) for v in e.Vertexes]
    try:
        m = e.valueAt((e.FirstParameter + e.LastParameter) / 2); pts.append((m.x, m.y))
    except Exception:
        pass
    return pts


def tidy_side(view, geo, motors, seam=True):
    """In a view across the rotor axes, do not draw joints that are tangent in the real part but come out of the model as
    edges: (a) the facet joints on the round top of each spoke (frame.py: half circle of 8 facets; the crest line stays),
    (b) pieces of lip band joints longer than the seam relief is wide, (c) the revolve seam of each guard, a meridian at
    +x of its axis (skipped where that meridian is the outline of the guard in this view)."""
    segs = []                                              # (a, b, tol, min length, is a joint)
    rings = []                                             # band joints: (centre x, centre y, radius) in the view
    sz = abs(view.Direction.z) / view.Direction.Length     # a horizontal circle shows as an ellipse r by r * sz
    r0, r1 = P["pod_d"] / 2 - 0.8, RI + 0.3
    ft = P["fin_w"] / 2; zc = P["fin_h"] - ft
    last_tangent = len(GUARD_SEC) - 6                      # profile points 1 to here are tangent joints (5.6 or 2.8 deg)
    for mx, my, a in motors:
        for sa in (180.0, 60.0, -60.0):
            t = math.radians(a + sa); ax, ay = math.cos(t), math.sin(t)
            for k in (1, 2, 3, 5, 6, 7):
                th = math.pi * k / 8; off = ft * math.cos(th); z = zc + ft * math.sin(th)
                segs.append((geo.uv((mx + r0 * ax - off * ay, my + r0 * ay + off * ax, z)),
                             geo.uv((mx + r1 * ax - off * ay, my + r1 * ay + off * ax, z)), 0.015, 0.0, True))
        cx, cy = geo.uv((mx, my, 0.0))
        for r, z in GUARD_SEC[1:last_tangent + 1]:
            if Z_TOP - z < 0.03:
                continue                                   # the flat top and the joints just under it: the outline is there
            _, v = geo.uv((mx, my, z))
            rings.append((cx, v, r))
        if seam and abs(geo.uv((mx + 1.0, my, 0.0))[0] - cx) < 0.99:
            pl = [geo.uv((mx + r, my, z)) for r, z in GUARD_SEC[:last_tangent + 2]]
            for p_, q_ in zip(pl[:-1], pl[1:]):
                segs.append((p_, q_, 0.02, 0.0, False))

    def on_ring(q, ring):
        cx, cy, r = ring
        if sz < 1e-6:
            return abs(q[1] - cy) <= 0.006 and abs(q[0] - cx) <= r + 0.006
        return abs(math.hypot(q[0] - cx, (q[1] - cy) / sz) - r) <= 0.006

    def test(i, e):
        pts = edge_pts(e)                                  # ends and middle: an edge-on circle arrives as a straight spline
        for a_, b_, tol, lmin, joint in segs:
            if e.Length >= lmin and all(near_seg(q, a_, b_, tol) for q in pts):
                return True
        if e.Length >= P["seam_relief_w"] + 0.2 and any(all(on_ring(q, ring) for q in pts) for ring in rings):
            return True
        if seam and type(e.Curve).__name__ != "Line":      # a seam piece running over several profile segments
            hit = [any(near_seg(q, a_, b_, tol) for a_, b_, tol, lmin, joint in segs if not joint) for q in pts]
            return bool(hit) and all(hit)
        return False

    n = hide_edges(view, geo, test)
    say("  %s: %d tangent joints not drawn" % (view.Name, n))


def centre_marks(view, centres):
    """Cosmetic vertices at 2D view points that were read from circular model edges (their centres)."""
    for c in centres:
        if c is not None:
            view.makeCosmeticVertex(V(c[0], c[1], 0))


def sheet1(doc, frame, feet, canopy):
    n = 1
    m = CK["mass_g"]
    page = new_page(doc, "dwg_frame_ga", "A3", title_fields(n, "Frame, general arrangement",
                    "Mass %.2f g with four feet" % m["total"], "1 : 1", "General arrangement"))
    top_v = max(frame.Vertexes, key=lambda q: (q.Point.z, -q.Point.y)).Point       # highest frame vertex, nearest the viewer
    both = Part.makeCompound([frame] + feet)
    asm = feature(doc, "FrameAndFeet", both)
    # first angle: side view (seen from -y) on top, top view under it
    side = add_view(doc, page, "Side", [asm], (0, -1, 0), (1, 0, 0), 1.0, 112, 258)
    plan = add_view(doc, page, "Top", [asm], (0, 0, 1), (1, 0, 0), 1.0, 112, 150, smooth=True)
    # section A-A: the diagonal plane through the frame centre and the +x +y rotor axis, drawn from the centre outwards.
    # A section view cuts the source of its base view, so the enlarged section hangs on a hidden top view of the clipped
    # body; a hidden twin on the full top view only draws the line A-A there.
    u = (1 / S2, 1 / S2, 0.0); nrm = (1 / S2, -1 / S2, 0.0)
    u0 = 0.0
    # the clip: the whole guard of that rotor, and the core only to 4 mm either side of the cutting plane
    tool = Part.makeCylinder(R_OD + 1.5, 50.0, V(MXY, MXY, -10.0)).fuse(box_at(45.0, u0, R_M - R_OD, 4.0, -10.0, 40.0))
    clip = feature(doc, "ClipA", both.common(tool))
    base = add_view(doc, page, "TopClipA", [clip], (0, 0, 1), (1, 0, 0), 1.0, 112, 150); hide(base)
    sec = add_section(doc, page, "SectionA", base, [clip], nrm, (MXY, MXY, 5.0), u, 2.0, 302, 212, "A")
    twin = add_section(doc, page, "SectionALine", plan, [asm], nrm, (MXY, MXY, 5.0), u, 1.0, 302, 212, "A"); hide(twin)
    views = [side, plan, sec]
    settle(doc, views + [base, twin])

    # ---- top view
    g = Geo(plan)
    tidy_plan(plan, g, MOTORS)
    D = lambda s_, z_: (s_ / S2, s_ / S2, z_)              # section A-A: s along the diagonal from the frame centre, z up
    z1 = Z_P + P["lipduct_throat_above"]
    anch_a = [D(P["lighten_d"] / 2, 0.0), D(P["lighten_d"] / 2, T), D(R_M + RI, z1), D(R_M - R_OD, Z_TOP - 0.5)]
    r_fl = RI + WALL + 1.0
    anch_s = [(MXY + r_fl, -MXY, 0.0), (-MXY - r_fl, -MXY, 0.0),
              (P["cam_pivot_x"], -P["cam_w"] / 2 - P["cam_cheek_t"], P["cam_pivot_z"] + 4.0)]
    tidy_side(sec, Geo(sec, anch_a), [MOTORS[0]])
    tidy_side(side, Geo(side, anch_s), MOTORS)
    bores = [g.circle(P["motor_bore_d"], (mx, my, T)) for mx, my, a in MOTORS]
    h = P["aio_pitch"] / 2
    pilots = [g.circle(P["pilot_d"], (sx * h, sy * h, T + P["standoff_h"])) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    trays = [g.circle(P["vision_tray_hole_d"], (hx_, hy_, T)) for hx_, hy_ in P["vision_tray_hole_xy"]] if P.get("vision_option") == "maixcam" else []
    centre_marks(plan, [c for _, c in bores + pilots + trays])
    # the 2.3 range-bracket holes in the cheeks sit behind the front guard in the side view: PUR-TST-003 (coupon 1) shows them
    ext_y = TechDraw.makeExtentDim(plan, [], 1)
    ext_x = TechDraw.makeExtentDim(side, [], 0)
    settle(doc, views)
    g = Geo(plan)
    cv = lambda c: g.vertex_at(c[0], c[1]) if c is not None else None
    b = [cv(c) for _, c in bores]; pl = [cv(c) for _, c in pilots]; tr = [cv(c) for _, c in trays]
    sheet = "dwg_frame_ga"
    add_dim(doc, page, sheet, "motor centre spacing, adjacent", plan, "DistanceX", [b[2], b[3]], 0, -83.5,
            "params.wb / sqrt(2)", round(P["wb"] / S2, 4), "%.2f", ref_note="between the centres of the two rear-facing motor bores (circle centres of the model)")
    # the dimension line runs 8 mm off the diagonal (not on the keels, ribs and standoffs that lie on it) and the text
    # sits in the empty prop area of the +x -y guard
    sw, cw = 41.0, -8.0
    add_dim(doc, page, sheet, "wheelbase, diagonal motor centres", plan, "Distance", [b[1], b[3]],
            (sw + cw) / S2, (-sw + cw) / S2, "params.wb", P["wb"], "%.1f", ref_note="between the centres of two diagonal motor bores")
    add_dim(doc, page, sheet, "flight-board mount pattern, x", plan, "DistanceX", [pl[1], pl[0]], 0, 28.5,
            "params.aio_pitch", P["aio_pitch"], "%.1f", ref_note="between pilot hole centres on the standoffs")
    add_dim(doc, page, sheet, "flight-board mount pattern, y", plan, "DistanceY", [pl[2], pl[1]], -28.0, 0,
            "params.aio_pitch", P["aio_pitch"], "%.1f", ref_note="between pilot hole centres on the standoffs")
    extent(ext_y, sheet, "overall footprint, y", plan, -80.5, 0, "checks.footprint_mm[1]", CK["footprint_mm"][1], "%.1f", 0.05,
           "vertical extent of the whole top view (TechDraw extent dimension)")
    if len(tr) == 2:
        c = g.paper((P["vision_tray_hole_xy"][0][0], 0.0, T), -21.0, 0)
        add_dim(doc, page, sheet, "MaixCAM tray holes on the rear tongue, y", plan, "DistanceY", [tr[1], tr[0]], c[0], c[1],
                "params.vision_tray_hole_xy (y spacing)", round(abs(P["vision_tray_hole_xy"][0][1] - P["vision_tray_hole_xy"][1][1]), 4),
                "%.1f", ref_note="between the centres of the two tray screw holes in the rear tongue")
        e_tr, _ = trays[0]
        c0 = g.paper((P["vision_tray_hole_xy"][0][0], P["vision_tray_hole_xy"][0][1], T))
        d_ = add_dim(doc, page, sheet, "MaixCAM tray hole", plan, "Diameter", [e_tr], c0[0] - 16.0, c0[1] + 12.0,
                     "params.vision_tray_hole_d", P["vision_tray_hole_d"], "2x ⌀%.1f")
        if d_ is not None and GUI:
            d_.ViewObject.RenderingExtent = "Minimal"; d_.ViewObject.StandardAndStyle = "ISO Referencing"

    # ---- side view
    gs = Geo(side, anch_s)
    zc = (CK["footprint_mm"][2] + CK["lowest_point_mm"]) / 2          # view centre height (frame top and foot bottom)
    extent(ext_x, sheet, "overall footprint, x", side, 0, CK["footprint_mm"][2] - zc + 9.5, "checks.footprint_mm[0]",
           CK["footprint_mm"][0], "%.1f", 0.05, "horizontal extent of the whole side view (TechDraw extent dimension)")
    add_dim(doc, page, sheet, "overall height of the frame", side, "DistanceY",
            [gs.vertex((MXY + r_fl, -MXY, 0.0)), gs.vertex((top_v.x, top_v.y, top_v.z))],
            MXY + R_OD + 9.0, 10.25 - zc, "checks.footprint_mm[2]", CK["footprint_mm"][2], "%.1f", tol=0.05,
            ref_note="frame underside (guard flange) to the highest vertex of the frame, feet not included")

    # ---- section A-A
    r_foot = CK["foot_radius_mm"]
    ga = Geo(sec, anch_a)
    top = ga.paper(D(R_M, Z_TOP))
    add_dim(doc, page, sheet, "guard outer diameter", sec, "DistanceX",
            [ga.vertex(D(R_M - R_OD, Z_TOP - 0.5)), ga.vertex(D(R_M + R_OD, Z_TOP - 0.5))], top[0], top[1] + 17.0,
            "checks.tip_clearance.guard_od", CK["tip_clearance"]["guard_od"], "⌀%.1f", ref_note="across the lip noses in the cut plane")
    add_dim(doc, page, sheet, "guard throat diameter", sec, "DistanceX",
            [ga.vertex(D(R_M - RI, z1)), ga.vertex(D(R_M + RI, z1))], top[0], top[1] + 8.0,
            "checks.tip_clearance.throat_d", CK["tip_clearance"]["throat_d"], "⌀%.1f", ref_note="across the throat at the top of its straight part",
            pm=THROAT_PM)
    pt = ga.paper(D(P["lighten_d"] / 2, T / 2))
    add_dim(doc, page, sheet, "core plate thickness", sec, "DistanceY",
            [ga.vertex(D(P["lighten_d"] / 2, 0.0)), ga.vertex(D(P["lighten_d"] / 2, T))], pt[0] - 9.0, pt[1],
            "params.plate_t", P["plate_t"], "%.1f", ref_note="at the edge of the centre lightening hole")
    r_sole = P.get("foot_sole_d", P["foot_d"] + 1.2) / 2
    pf = ga.paper(D(r_foot - r_sole, -P["foot_h"] / 2))
    add_dim(doc, page, sheet, "foot height", sec, "DistanceY",
            [ga.vertex(D(r_foot - r_sole, -P["foot_h"])), ga.vertex(D(r_foot - P["foot_d"] / 2, 0.0))], pf[0] - 9.0, pf[1],
            "params.foot_h", P["foot_h"], "%.1f", ref_note="foot sole bottom to the frame underside (the foam pad not included)")

    note(doc, page, "T_side", ["SIDE VIEW   1 : 1"], 112, 240)
    note(doc, page, "T_top", ["TOP VIEW   1 : 1"], 112, 54)
    note(doc, page, "T_sec", ["SECTION A-A   2 : 1"], 302, 178)
    notes(doc, page, "Notes1", ["Dimensions in mm, nominal CAD sizes.",
                                "First angle projection. Camera end (front) to the right.",
                                "Guard section: PUR-FRM-002. Feet, 4 off: PUR-FRM-005.",
                                "Slice with seam position \"back\" (plates.py), unrotated:",
                                "+every throat loop then starts in its +y relief.",
                                "MaixCAM tray on the rear tongue, camera adapter",
                                "+in the slot: PUR-VIS-001. Range brackets: PUR-VIS-002."], 300, 110)
    return page, views + [base, twin]


# ---------------------------------------------------------------- sheet 2: lip-duct guard section
def prop_disk(mx, my):
    """Reference body, not part of the frame: a 0.3 mm disc of diameter prop_d whose knife-edge rim lies in the prop
    plane (checks z_prop), so the rim is one sharp circle to dimension from."""
    rp, h = P["prop_d"] / 2, 0.15
    pts = [(0, Z_P - h), (rp - h, Z_P - h), (rp, Z_P), (rp - h, Z_P + h), (0, Z_P + h)]
    f = Part.Face(Part.makePolygon([V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])]))
    d = f.revolve(V(0, 0, 0), V(0, 0, 1), 360); d.translate(V(mx, my, 0)); return d


def circle3(p, q, r):
    """Centre and radius of the circle through three 2D points."""
    ax, ay = p; bx, by = q; cx, cy = r
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def sheet2(doc, frame, feet, canopy):
    sheet = "dwg_guard_section"
    page = new_page(doc, sheet, "A4", title_fields(2, "Guard, lip-duct section", "Frame mass %.2f g" % CK["mass_g"]["frame"],
                    "2 : 1", "Detail drawing"))
    mx, my, a = MOTORS[0]
    ud = (1 / S2, 1 / S2, 0.0)                 # outward along the frame diagonal: the viewing direction of B-B
    ux = (1 / S2, -1 / S2, 0.0)                # to the right in section B-B
    L = lambda u_, z_, w_=0.0: (mx + u_ * ux[0] + w_ * ud[0], my + u_ * ux[1] + w_ * ud[1], z_)
    guard = frame.common(Part.makeCylinder(R_OD + 1.5, 60.0, V(mx, my, -20.0)))
    prop = prop_disk(mx, my)
    og = feature(doc, "Guard", guard); op = feature(doc, "PropDisk", prop)
    nrm = (-ud[0], -ud[1], 0.0)                # the viewer stands on the frame-centre side and looks outwards
    # the top view shows the guard without the disc (it would cover the pod and spokes); section B-B hangs on a hidden
    # top view that has the disc, and a hidden twin section on the visible top view draws the line B-B there
    key = add_view(doc, page, "Key", [og], (0, 0, 1), ux, 0.5, 176, 108, lw=0.25, smooth=True)
    keyp = add_view(doc, page, "KeyWithDisk", [og, op], (0, 0, 1), ux, 1.0, 176, 108); hide(keyp)
    sec = add_section(doc, page, "SectionB", keyp, [og, op], nrm, (mx, my, 5.0), ux, 2.0, 176, 160, "B")
    twin = add_section(doc, page, "SectionBLine", key, [og], nrm, (mx, my, 5.0), ux, 1.0, 176, 160, "B"); hide(twin)
    # enlarged: the right-hand wall of B-B. The clip keeps everything of the guard and disc beyond 24.2 mm from the axis
    # on that side, to full depth, so the only made-up edge is the straight left border of the view.
    r0 = 24.2
    cbox = box_at(-45.0, r0, R_OD + 2.0, R_OD + 2.5, -5.0, 30.0, about=(mx, my))
    cg = feature(doc, "GuardWall", guard.common(cbox)); cp = feature(doc, "PropTip", prop.common(cbox))
    base = add_view(doc, page, "KeyWall", [cg, cp], (0, 0, 1), ux, 1.0, 176, 108); hide(base)
    det = add_section(doc, page, "SectionBWall", base, [cg, cp], nrm, L(RI + WALL / 2, 12.0), ux, 10.0, 64, 107, "B", lw=0.5)
    views = [key, sec, det]
    settle(doc, views + [base, keyp, twin])

    rp = P["prop_d"] / 2; rl = P["lipduct_rl"]
    z1 = Z_P + P["lipduct_throat_above"]; z_open = Z_P - P["lipduct_dia_below_prop"]
    r_fl = RI + WALL + 1.0
    anch_b = [L(-RI, z1), L(RI, z1), L(R_OD, Z_TOP - 0.5), L(-rp, Z_P)]
    anch_d = [L(RI, z1), L(R_OD, Z_TOP - 0.5), L(r_fl, 0.0), L(rp, Z_P)]
    tidy_plan(key, Geo(key), [MOTORS[0]], cheeks=False)
    tidy_side(sec, Geo(sec, anch_b), [MOTORS[0]])
    tidy_side(det, Geo(det, anch_d), [MOTORS[0]])
    settle(doc, views)

    # ---- section B-B
    gb = Geo(sec, anch_b)
    top = gb.paper(L(0.0, Z_TOP))
    add_dim(doc, page, sheet, "prop disk diameter (reference body)", sec, "DistanceX", [gb.vertex(L(-rp, Z_P)), gb.vertex(L(rp, Z_P))],
            top[0], top[1] + 8.0, "params.prop_d", P["prop_d"], "⌀%.1f",
            ref_note="the disc is a reference body made from params.prop_d at checks.z_prop, not part of the frame")
    add_dim(doc, page, sheet, "guard throat diameter", sec, "DistanceX", [gb.vertex(L(-RI, z1)), gb.vertex(L(RI, z1))],
            top[0], top[1] + 16.0, "checks.tip_clearance.throat_d", CK["tip_clearance"]["throat_d"], "⌀%.1f",
            ref_note="across the throat at the top of its straight part", pm=THROAT_PM)

    # ---- wall at 10 : 1
    gd = Geo(det, anch_d)
    lip = [gd.vertex(L(RI, z1)), gd.vertex(L(RI + rl - rl * math.cos(math.pi / 4), z1 + rl * math.sin(math.pi / 4))),
           gd.vertex(L(RI + rl, z1 + rl))]
    arc_edge = None
    if all(lip):
        pts = [gd.verts[int(v[6:])] for v in lip]
        (cx, cy), rad = circle3(*pts)
        say("  lip: circle through 3 section vertices: radius %.4f, centre (%.3f, %.3f) from the view centre" % (rad, cx, cy))
        n0 = len(gd.edges)
        det.makeCosmeticCircleArc(V(cx, cy, 0), rad, 90.0, 180.0)
        settle(doc, views)
        gd = Geo(det, anch_d)
        if len(gd.edges) > n0:
            arc_edge = "Edge%d" % n0
            e = gd.edges[n0]
            say("  lip arc edge: %s r=%.4f ends %s" % (type(e.Curve).__name__, e.Curve.Radius,
                                                      [(round(v.Point.x, 3), round(v.Point.y, 3)) for v in e.Vertexes]))
    tip = gd.vertex(L(rp, Z_P)); wall_i = gd.vertex(L(RI, z_open))
    c = gd.paper(L((rp + RI) / 2, 9.9))
    add_dim(doc, page, sheet, "tip gap, prop disk to throat", det, "DistanceX", [tip, wall_i], c[0], c[1],
            "checks.tip_clearance.gap_measured", CK["tip_clearance"]["gap_measured"], "%.2f",
            ref_note="rim of the reference prop disk to the throat wall")
    c = gd.paper(L(RI + WALL, z_open), 9.0, -8.0)
    add_dim(doc, page, sheet, "guard wall thickness", det, "DistanceX", [gd.line(L(RI, z_open), L(RI + WALL, z_open))], c[0], c[1],
            "params.wall", P["wall"], "%.2f", ref_note="length of the wall's lower edge over the opening, in the cut plane")
    c = gd.paper(L(r0, (Z_P + z_open) / 2), -8.0, 0)
    add_dim(doc, page, sheet, "solid guard below the prop plane", det, "DistanceY", [wall_i, tip], c[0], c[1],
            "params.lipduct_dia_below_prop", P["lipduct_dia_below_prop"], "%.1f",
            ref_note="top of the diamond opening to the prop plane (rim of the reference disk)")
    c = gd.paper(L(R_OD, Z_TOP / 2), 9.0, 0)
    add_dim(doc, page, sheet, "guard top above the frame underside", det, "DistanceY",
            [gd.vertex(L(r_fl, 0.0)), gd.vertex(L(RI + rl + 0.3, Z_TOP))], c[0], c[1],
            "checks.z_ring_top", CK["z_ring_top"], "%.1f", ref_note="flange underside (z 0) to the flat top of the lip")
    if arc_edge:
        c = gd.paper(L(RI - 0.9, Z_TOP + 0.2))
        add_dim(doc, page, sheet, "inlet lip radius", det, "Radius", [arc_edge], c[0], c[1], "params.lipduct_rl", P["lipduct_rl"],
                "R%.1f", ref_note="radius of the circle through three vertices of the lip in the cut plane (start, middle, end); "
                "the lip is a 16 segment polyline in the model, the arc drawn over it is a construction line")
    else:
        say("  SKIPPED the lip radius: no arc")

    note(doc, page, "T_disk", ["PROP DISK (REFERENCE)"], 176, 173.8, size=2.5)
    note(doc, page, "T_secB", ["SECTION B-B   2 : 1"], 176, 136)
    note(doc, page, "T_key", ["TOP VIEW   1 : 2"], 176, 86)
    note(doc, page, "T_wall", ["SECTION B-B, RIGHT-HAND WALL", "10 : 1"], 64, 19)
    notes(doc, page, "Notes2", ["Dimensions in mm, nominal CAD sizes.",
                                "Heights from the frame underside.",
                                "Prop disk: reference body at the",
                                "+prop plane, not part of the frame."], 243, 108, size=3.0)
    return page, views + [base, keyp, twin]


# ---------------------------------------------------------------- sheet 3: canopy
def add_detail(doc, page, name, base, src, anchor, radius, scale, x, y, ref, lw=0.35):
    """Detail of base about anchor, a point in the base view's own coordinates (Geo.uv of a model point)."""
    d = doc.addObject("TechDraw::DrawViewDetail", name); page.addView(d)
    d.BaseView = base; d.Source = src
    d.Direction = base.Direction; d.XDirection = base.XDirection
    d.AnchorPoint = V(anchor[0], anchor[1], 0.0); d.Radius = radius; d.Reference = ref
    d.ScaleType = "Custom"; d.Scale = scale; d.X, d.Y = x, y
    style_view(d, lw)
    return d


def sheet3(doc, frame, feet, canopy):
    sheet = "dwg_canopy"
    cm = CC["mass_g"]; cs = CC["section"]
    light = bool(P.get("status_light_fitted", True))
    page = new_page(doc, sheet, "A4", title_fields(3, "Canopy", "Mass %.2f g (PLA)" % cm["canopy_total_g"],
                    "1 : 1", "Detail drawing", "PLA, FDM, two colours" if light else "PLA or PETG, FDM"))
    oc = feature(doc, "Canopy", canopy)
    tw = P["canopy_wall"]; wi = P["batt_w"] / 2 + P["canopy_clear"]; wo = wi + tw
    zs = P["canopy_skirt_z"]
    cy = P.get("cell_y", 0.0)                                     # the canopy rides on the cell: frame y = canopy y + cell_y
    y1 = P["cell_len_caps"] / 2 + P["canopy_end_clear"] + cy      # end of the straight body (+y)
    ly = P["latch_y"] + cy; lym = -P["latch_y"] + cy; ww = P["latch_win_w"] / 2
    z0w, z1w = P["latch_win_z0"], P["latch_win_z1"]
    ys0 = ly - P["latch_tab_w"] / 2; ys1 = ly + P["latch_tab_w"] / 2      # inner edges of the two slits
    # first angle: side view (seen from +x) top left, top view under it, view from the left end (-y) to its right
    side = add_view(doc, page, "CanopySide", [oc], (1, 0, 0), (0, 1, 0), 1.0, 75, 172)
    top = add_view(doc, page, "CanopyTop", [oc], (0, 0, 1), (0, 1, 0), 1.0, 75, 130)
    end = add_view(doc, page, "CanopyEnd", [oc], (0, -1, 0), (1, 0, 0), 1.0, 141, 172)
    # section C-C: across the canopy at y = yc, between two skirt vents, with a strip of the frame core under it as
    # the height datum (frame underside = z 0). It hangs on a hidden side view that has the strip; a hidden twin on the
    # visible side view draws the line C-C.
    yc = 9.5 + cy; xs = 17.0
    ystrip = (ly + P["latch_arm_w"] / 2 + 1.0) - (yc - 1.0)       # to 1 mm past the +y latch arm, as drawn before
    strip = frame.common(Part.makeBox(2 * xs, ystrip, 60.0, V(-xs, yc - 1.0, -10.0)))
    ost = feature(doc, "FrameStrip", strip)
    base = add_view(doc, page, "CanopySideWithStrip", [oc, ost], (1, 0, 0), (0, 1, 0), 1.0, 75, 172); hide(base)
    sec = add_section(doc, page, "SectionC", base, [oc, ost], (0, -1, 0), (0.0, yc, 20.0), (1, 0, 0), 2.0, 226, 122, "C")
    twin = add_section(doc, page, "SectionCLine", side, [oc], (0, -1, 0), (0.0, yc, 20.0), (1, 0, 0), 1.0, 226, 122, "C"); hide(twin)
    views = [side, top, end, sec]
    settle(doc, views + [base, twin])
    # detail D: one snap-latch window (+x flank, +y end)
    gs = Geo(side, [(wo, ly - ww, z0w), (wo, ly + ww, z1w), (wo, lym - ww, z0w), (wo, ys0, zs)])
    det = add_detail(doc, page, "DetailD", side, [oc], gs.uv((wo, ly, zs + 5.0)), 6.4, 5.0, 62, 68, "D", lw=0.5)
    views.append(det)
    settle(doc, views)

    # ---- side view: length
    gs = Geo(side, [(wo, ly - ww, z0w), (wo, ly + ww, z1w), (wo, lym - ww, z0w), (wo, ys0, zs)])
    tips = sorted(gs.verts, key=lambda q: q[0])
    lo, hi = tips[0], tips[-1]
    say("  canopy side view: extreme vertices x %.4f and %.4f" % (lo[0], hi[0]))
    c = gs.paper((0, 26.0 + cy, cs["outer_top_z"]), 0, 8.0)
    add_dim(doc, page, sheet, "canopy length", side, "DistanceX", [gs.vertex_at(*lo), gs.vertex_at(*hi)], c[0], c[1],
            "checks_canopy.section.length_y", cs["length_y"], "%.2f", tol=0.005, ref_note="between the tips of the two end domes")

    # ---- top view: width
    gt = Geo(top, [(-P["diffuser_w"] / 2, CC["diffuser"]["y_range"][0], 0), (P["diffuser_w"] / 2, CC["diffuser"]["y_range"][1], 0)])
    va, vb = gt.vertex((wo, y1, zs), tol=0.02), gt.vertex((-wo, y1, zs), tol=0.02)
    c = gt.paper((0, y1 + P["canopy_dome_len"], zs), 9.0, 0)
    if va and vb:
        add_dim(doc, page, sheet, "canopy width", top, "DistanceY", [va, vb], c[0], c[1], "checks_canopy.section.width_x",
                cs["width_x"], "%.1f", tol=0.05, ref_note="across the two flanks at the end of the straight body")
    else:
        ex = TechDraw.makeExtentDim(top, [], 1); settle(doc, views)
        extent(ex, sheet, "canopy width", top, c[0], c[1], "checks_canopy.section.width_x", cs["width_x"], "%.1f", 0.05,
               "vertical extent of the whole top view (TechDraw extent dimension)")

    # ---- section C-C
    anch_c = [(wo, yc, zs), (-wo, yc, zs), (wi, yc, zs), (xs, yc, 0.0), (-xs, yc, T)]
    gc = Geo(sec, anch_c)
    c = gc.paper((xs, yc, zs / 2), 7.0, 0)
    add_dim(doc, page, sheet, "skirt above the frame underside", sec, "DistanceY", [gc.vertex((xs, yc, 0.0)), gc.vertex((wo, yc, zs))],
            c[0], c[1], "params.canopy_skirt_z", P["canopy_skirt_z"], "%.1f", ref_note="frame underside (z 0) to the bottom edge of the flank")
    c = gc.paper((wo, yc, zs), 12.0, -7.0)
    add_dim(doc, page, sheet, "canopy wall", sec, "DistanceX", [gc.line((wi, yc, zs), (wo, yc, zs))], c[0], c[1],
            "params.canopy_wall", P["canopy_wall"], "%.1f", ref_note="length of the bottom edge of the flank in the cut plane")
    # outer top: the ridge is a round, so its highest point is not a vertex; use an extent dimension over the frame
    # underside edge and the outer ridge arcs
    bottom = gc.line((-xs, yc, 0.0), (xs, yc, 0.0))
    arcs = []
    for i, e in enumerate(gc.edges):
        cu = e.Curve
        if type(cu).__name__ == "Circle" and abs(cu.Radius - (P["canopy_apex_r_in"] + tw)) < 0.01:
            arcs.append("Edge%d" % i)
    say("  section C-C: %d outer ridge arcs, underside edge %s" % (len(arcs), bottom))
    ex = TechDraw.makeExtentDim(sec, [bottom] + arcs, 1) if (bottom and arcs) else None
    # roof angle: the outer roof line against the bottom edge of the flank under it (horizontal), on the -x side
    flank = gc.line((-wo, yc, zs), (-wi, yc, zs))
    roof = None; best = None
    for i, e in enumerate(gc.edges):
        if type(e.Curve).__name__ != "Line" or len(e.Vertexes) != 2 or e.Length < 4.0:
            continue
        p_, q_ = e.Vertexes[0].Point, e.Vertexes[1].Point
        dx, dy = q_.x - p_.x, q_.y - p_.y
        if dx * dy > 0 and abs(abs(dx) - abs(dy)) < 0.02 * e.Length and max(p_.x, q_.x) < 0:
            icpt = p_.y - p_.x                                        # the outer line is the upper left one of the two
            if best is None or icpt > best:
                best = icpt; roof = "Edge%d" % i
    say("  section C-C: flank bottom edge %s, outer roof line %s" % (flank, roof))
    settle(doc, views)
    gc = Geo(sec, anch_c)
    c = gc.paper((xs, yc, cs["outer_top_z"] / 2), 15.0, 0)
    extent(ex, sheet, "outer top above the frame underside", sec, c[0], c[1], "checks_canopy.section.outer_top_z", cs["outer_top_z"],
           "%.2f", 0.005, "vertical extent over the frame underside edge and the outer ridge arcs (TechDraw extent dimension)")
    x_apex = -(wo + (cs["shoulder_z"] + tw * (S2 - 1.0) - zs))        # where the outer roof line would meet the skirt plane
    c = gc.paper((x_apex, yc, zs), 11.0, 4.6)
    add_dim(doc, page, sheet, "roof angle to the horizontal", sec, "Angle", [flank, roof], c[0], c[1], "params.canopy_roof_deg",
            P["canopy_roof_deg"], "%.0f", ref_note="outer roof line against the bottom edge of the flank (horizontal), in the cut plane")

    # ---- detail D
    gd = Geo(det, [(wo, ly - ww, z0w), (wo, ly + ww, z0w), (wo, ly + ww, z1w), (wo, ys0, zs), (wo, ys1, zs)])
    c = gd.paper((wo, ly, z0w), 0, -4.5)
    add_dim(doc, page, sheet, "latch window width", det, "DistanceX", [gd.vertex((wo, ly - ww, z0w)), gd.vertex((wo, ly + ww, z0w))],
            c[0], c[1], "params.latch_win_w", P["latch_win_w"], "%.1f")
    c = gd.paper((wo, ly, (z0w + z1w) / 2), 23.0, 0)
    add_dim(doc, page, sheet, "latch window height", det, "DistanceY", [gd.vertex((wo, ly + ww, z0w)), gd.vertex((wo, ly + ww, z1w))],
            c[0], c[1], "params.latch_win_z1 - params.latch_win_z0", round(z1w - z0w, 4), "%.1f")
    c = gd.paper((wo, ly, zs), 0, -13.0)
    add_dim(doc, page, sheet, "snap tab width", det, "DistanceX", [gd.vertex((wo, ys0, zs)), gd.vertex((wo, ys1, zs))],
            c[0], c[1], "params.latch_tab_w", P["latch_tab_w"], "%.1f", ref_note="between the inner edges of the two slits, at the skirt")

    note(doc, page, "T_cside", ["SIDE VIEW   1 : 1"], 46, 153)
    note(doc, page, "T_ctop", ["TOP VIEW   1 : 1"], 75, 112)
    note(doc, page, "T_cend", ["END VIEW   1 : 1"], 141, 153)
    note(doc, page, "T_csec", ["SECTION C-C   2 : 1"], 226, 80)
    note(doc, page, "T_cdet", ["DETAIL D   5 : 1"], 62, 16)
    notes(doc, page, "Notes3", ["Dimensions in mm, nominal CAD sizes.",
                                ("Ridge strip natural PLA, body black PLA." if light else
                                 "One colour (no status light): PLA,"),
                                ] + ([] if light else ["+or PETG (PLATE_5_canopy_PETG)."]) + [
                                "4 latch windows, as detail D.",
                                "Tie bars 0.4 high across the skirt",
                                "+openings: cut off after printing.",
                                "Frame y = canopy y + %.1f (cell_y)." % cy], 150, 96, size=3.0)
    return page, views + [base, twin]


# ---------------------------------------------------------------- sheet 4: assembly
def envelopes():
    """Bought parts as the envelope bodies frame.py, vision_tray.py and tof_mounts.py build for their clearance checks,
    from params.json (same formulas), and the onboard printed parts in place (onboard_parts.py). The bought parts are not
    vendor models and they are not in the STEP outputs."""
    z_b = T + P["standoff_h"]; ao = P["aio_outline"]; tape = P.get("tape_t", 0.0)
    board = Part.makeBox(ao, ao, 1.0, V(-ao / 2, -ao / 2, z_b)).fuse(
        Part.makeBox(ao - 2, ao - 2, 2.5, V(-ao / 2 + 1, -ao / 2 + 1, z_b + 1.0))).removeSplitter()
    z_seat = plc.cell_seat_z(P); rc = P["batt_w"] / 2; cy = plc.cell_y(P)
    cell = Part.makeCylinder(rc, P["cell_l"], V(0, -P["cell_l"] / 2 + cy, z_seat + rc), V(0, 1, 0))
    flow = Part.makeBox(P["flow_l"], P["flow_w"], P["lens_below_plate"], V(-P["flow_l"] / 2, P["strap_len"] / 2 + 0.6, -P["lens_below_plate"] - tape))
    xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"], -3.5 - tape))
    cam = ob.gc4653()                                                   # GC4653 in portrait, 0 deg tilt
    xb = CVI["board_x"]
    r_mot = 13.5 / 2                           # GTS V3 1003: base 1.5 on the seat, bell from 3.6 to 9.2 above it
    motors = [Part.makeCompound([Part.makeCylinder(r_mot, 1.5, V(mx, my, T)), Part.makeCylinder(r_mot, 9.2 - 3.6, V(mx, my, T + 3.6))])
              for mx, my, a in MOTORS]
    props = [Part.makeCylinder(P["prop_d"] / 2, 3.0, V(mx, my, Z_P - 1.5)) for mx, my, a in MOTORS]   # the swept disk
    return {"board": board, "cell": cell, "flow": flow, "xiao": xiao, "cam": cam, "motors": motors, "props": props,
            "adapter": ob.cam_adapter(), "maixcam": ob.maixcam(xb), "tray": ob.fin_tray(xb),
            "tof": ob.tof_front_module(), "tof_bracket": ob.tof_front_bracket()}


def moved(shape, dx=0.0, dy=0.0, dz=0.0):
    c = shape.copy(); c.translate(V(dx, dy, dz)); return c


def balloon(doc, page, view, geo, text, at, bubble):
    """Balloon `text` with its arrow tip on model point `at`; bubble = (x, y) on paper from the view centre."""
    b = doc.addObject("TechDraw::DrawViewBalloon", "Balloon"); page.addView(b)
    b.SourceView = view
    dump("DrawViewBalloon", b)
    u, v = geo.uv(at)
    b.OriginX, b.OriginY = u, v
    b.Text = str(text)
    b.X, b.Y = bubble
    for k, val in (("BubbleShape", "Circular"), ("ShapeScale", 1.0), ("EndType", "Dot"), ("EndTypeScale", 1.0), ("KinkLength", 0.0)):
        try:
            setattr(b, k, val)
        except Exception as e:
            say("    balloon %s: %s" % (k, e))
    if GUI:
        vo = b.ViewObject
        dump("DrawViewBalloon.ViewObject", vo)
        for k, val in (("Fontsize", FONT), ("Font", "osifont"), ("LineWidth", 0.18)):
            if hasattr(vo, k):
                try:
                    setattr(vo, k, val)
                except Exception as e:
                    say("    balloon style %s: %s" % (k, e))
    return b


PARTS = [  # item, part, quantity, description
    ("1", "Frame", "1", "printed PLA, %.2f g, PUR-FRM-001" % CK["mass_g"]["frame"]),
    ("2", "Canopy", "1", "printed PLA or PETG, %.2f g in PLA, PUR-FRM-003" % CC["mass_g"]["canopy_total_g"]),
    ("3", "Cell", "1", "Molicel P30B 18650, %.1f x %.1f" % (P["cell_l"], P["batt_w"])),
    ("4", "Flight board", "1", "BetaFPV Matrix 1S 4IN1, holes %.1f x %.1f" % (P["aio_pitch"], P["aio_pitch"])),
    ("5", "Motor", "4", "GTS V3 1003 18000KV, 13.5 x 9.2"),
    ("6", "Propeller", "4", "Gemfan 2015, swept disk dia %.1f" % P["prop_d"]),
    ("7", "Camera", "1", "Sipeed GC4653, portrait, on item 12"),
    ("8", "XIAO ESP32-S3", "1", "%.0f x %.1f board" % (P["xiao_l"], P["xiao_w"])),
    ("9", "Flow sensor", "1", "MATEK 3901-L0X, %.0f x %.0f" % (P["flow_l"], P["flow_w"])),
    ("10", "Foot", "4 + 4", "printed PLA, %.2f g for four, four spares, PUR-FRM-005" % CK["mass_g"]["feet"]),
    ("11", "Vision computer", "1", "Sipeed MaixCAM Lite, %.0f x %.0f board, in item 13" % (P["maixcam"]["pcb"][0], P["maixcam"]["pcb"][1])),
    ("12", "Camera adapter", "1", "printed PLA, %.2f g, PUR-VIS-001" % CVI["mass_g"]["vision_cam_adapter"]),
    ("13", "MaixCAM tray", "1", "printed PLA, %.2f g, PUR-VIS-001" % CVI["mass_g"]["vision_tray"]),
    ("14", "Front range sensor", "1", "ST VL53L5CX module, %.0f x %.0f, in item 15" % (P["tof_front"]["pcb"][0], P["tof_front"]["pcb"][1])),
    ("15", "Front range bracket", "1", "printed PLA, %.2f g, PUR-VIS-002" % CT["front"]["bracket_mass_g"]),
]


def parts_table(doc, page, x, y):
    sh = doc.addObject("Spreadsheet::Sheet", "PartsList")
    rows = [("ITEM", "PART", "QTY", "DESCRIPTION")] + PARTS
    for r, row in enumerate(rows, start=1):
        for c, val in zip("ABCD", row):
            sh.set("%s%d" % (c, r), "'" + val)
    for c, w in zip("ABCD", (40, 110, 36, 300)):
        sh.setColumnWidth(c, w)
    for r in range(1, len(rows) + 1):
        sh.setRowHeight(str(r), int(os.environ.get("DWG_ROW_PX", "17")))
    sh.recompute()
    t = doc.addObject("TechDraw::DrawViewSpreadsheet", "PartsTable"); page.addView(t)
    t.Source = sh; t.CellStart = "A1"; t.CellEnd = "D%d" % len(rows)
    t.Font = "osifont"; t.TextSize = float(os.environ.get("DWG_TABLE_TEXT", "8.0")); t.LineWidth = 0.25
    t.X, t.Y = x, y
    dump("DrawViewSpreadsheet", t)
    return t


def sheet4(doc, frame, feet, canopy):
    sheet = "dwg_assembly"
    printed = (CK["mass_g"]["total"] + CC["mass_g"]["canopy_total_g"] + CVI["mass_g"]["vision_tray"] + CVI["mass_g"]["vision_cam_adapter"]
               + CT["front"]["bracket_mass_g"])
    page = new_page(doc, sheet, "A3", title_fields(4, "Assembly, exploded isometric", "Printed parts %.2f g (PLA)" % printed,
                    "1 : 1", "Assembly drawing"))
    E = envelopes()
    mx, my, _ = MOTORS[0]
    lift = {"board": 24.0, "cell": 48.0, "canopy": 84.0, "motor": 22.0, "prop": 46.0, "maixcam": 100.0}
    cam_dx = 24.0; tof_dx = 14.0
    # view 1, from above: the centre stack lifted along z, the +x +y rotor with its motor and prop lifted, the camera
    # drawn forward of its cradle; the other three rotors assembled
    top_src = [("Frame", Part.makeCompound([frame] + feet)), ("CanopyUp", moved(canopy, dz=lift["canopy"])),
               ("CellUp", moved(E["cell"], dz=lift["cell"])), ("BoardUp", moved(E["board"], dz=lift["board"])),
               ("CameraOut", moved(E["cam"], dx=cam_dx)), ("Adapter", E["adapter"]), ("Tray", E["tray"]),
               ("MaixcamUp", moved(E["maixcam"], dz=lift["maixcam"])), ("RangeBracket", E["tof_bracket"]),
               ("RangeOut", moved(E["tof"], dx=tof_dx)),
               ("MotorUp", moved(E["motors"][0], dz=lift["motor"])), ("PropUp", moved(E["props"][0], dz=lift["prop"])),
               ("Motors", Part.makeCompound(E["motors"][1:])), ("Props", Part.makeCompound(E["props"][1:]))]
    objs = [feature(doc, n_, s_) for n_, s_ in top_src]
    d1 = (1.0, -1.0, 1.0); xd = (1 / S2, 1 / S2, 0.0)
    iso = add_view(doc, page, "IsoExploded", objs, d1, xd, 1.0, 128, 142, lw=0.3)
    iso.CoarseView = True                     # polygonal hidden-line removal: keeps the lip silhouettes whole (see line_view)
    # view 2, from below, assembled: what hangs under the plate
    low_src = [("AsmFrame", Part.makeCompound([frame] + feet)), ("AsmCanopy", canopy), ("AsmCamera", E["cam"]),
               ("AsmAdapter", E["adapter"]), ("AsmTray", E["tray"]), ("AsmMaixcam", E["maixcam"]),
               ("AsmRange", Part.makeCompound([E["tof"], E["tof_bracket"]])),
               ("AsmXiao", E["xiao"]), ("AsmFlow", E["flow"]), ("AsmProps", Part.makeCompound(E["props"])),
               ("AsmMotors", Part.makeCompound(E["motors"]))]
    objs2 = [feature(doc, n_, s_) for n_, s_ in low_src]
    under = add_view(doc, page, "IsoUnder", objs2, (1.0, -1.0, -1.0), xd, 0.5, 330, 246, lw=0.25)
    views = [iso, under]
    # balloons, parts list and notes go on before the one recompute: adding them afterwards makes TechDraw rerun the
    # hidden line removal of both views (about 90 s). Balloon tips only need the projection, not the computed edges.
    gi = Geo(iso); gu = Geo(under)
    # facet joints are hidden after the last recompute (a format change would rerun the hidden line removal)
    POST.append(lambda: (say("  iso views: %d and %d edges" % (n_edges(iso), n_edges(under))),
                         tidy_side(iso, Geo(iso), MOTORS), tidy_side(under, Geo(under), MOTORS)))

    zc = plc.cell_seat_z(P) + P["batt_w"] / 2; cy = plc.cell_y(P)           # cell axis height and y offset
    tape = P.get("tape_t", 0.0)
    # balloons: (item, arrow tip on the part, bubble position on paper from the view centre)
    for item, at, bub in (
            ("1", (-MXY - RI - 1.6, -MXY, Z_TOP), (-98.0, -22.0)),                                   # frame: lip of the -x -y guard
            ("2", (0.0, -30.0 + cy, CC["section"]["outer_top_z"] + lift["canopy"] - 2.0), (-58.0, 104.0)),  # canopy
            ("3", (0.0, -P["cell_l"] / 2 + 6.0 + cy, zc + P["batt_w"] / 2 + lift["cell"]), (-66.0, 62.0)),  # cell
            ("4", (-10.0, -10.0, T + P["standoff_h"] + 3.5 + lift["board"]), (-74.0, 30.0)),          # flight board
            ("5", (mx, my, T + 9.2 + lift["motor"]), (96.0, 44.0)),                                   # motor (lifted)
            ("6", (mx + 15.0, my, Z_P + 1.5 + lift["prop"]), (98.0, 78.0)),                           # prop (lifted)
            ("7", (ob.X_LENS0 + ob.LENS_L / 2 + cam_dx, 0.0, ob.ZL + ob.LENS_R), (72.0, -52.0))):     # camera
        balloon(doc, page, iso, gi, item, at, bub)
    xb = CVI["board_x"]; x_t0, x_t1 = ob.tray_x_range(xb)
    for item, at, off in (                                                                     # bubble = tip + offset
            ("11", (xb - ob.MW / 2 + 3.0, ob.MY - ob.MT / 2, ob.MZ0 + ob.MH - 3.0 + lift["maixcam"]), (-34.0, 6.0)),    # MaixCAM
            ("12", (ob.AD_X1, -ob.AD_Y, ob.AD_Z0 + 2.0), (16.0, -24.0)),                                             # adapter
            ("13", (x_t0 + 0.5, ob.FIN_Y0, ob.MZ0 + 10.0), (-32.0, -12.0)),                                          # tray
            ("14", (ob.F_X1 + ob.FT + tof_dx, -ob.FW / 2 + 2.0, ob.F_ZC + ob.FH / 2), (34.0, -10.0)),                # range sensor
            ("15", (ob.F_X1, -ob.FW / 2 + 1.0, ob.F_Z1), (20.0, -40.0))):                                            # range bracket
        tip = gi.paper(at)
        balloon(doc, page, iso, gi, item, at, (tip[0] + off[0], tip[1] + off[1]))
    for item, at, bub in (
            ("8", (0.0, -P["strap_len"] / 2 - 0.6 - P["xiao_w"] / 2, -3.5 - tape), (-52.0, -34.0)),    # XIAO
            ("9", (10.0, P["strap_len"] / 2 + 0.6 + P["flow_w"] / 2, -P["lens_below_plate"] - tape), (56.0, -30.0)),   # flow sensor
            ("10", (CK["foot_radius_mm"] / S2, -CK["foot_radius_mm"] / S2, -P["foot_h"]), (26.0, -50.0)),       # foot
            ("1", (MXY, MXY + RI + 2.0, 0.0), (62.0, 16.0))):                                           # frame
        balloon(doc, page, under, gu, item, at, bub)
    parts_table(doc, page, 322, 162)
    note(doc, page, "T_iso", ["EXPLODED VIEW FROM ABOVE   1 : 1"], 128, 22)
    note(doc, page, "T_under", ["VIEW FROM BELOW, ASSEMBLED   1 : 2"], 330, 206)
    notes(doc, page, "Notes4", ["Items 1, 2, 10, 12, 13 and 15: printed parts.",
                                "Items 3 to 9, 11 and 14: bought parts, drawn as envelopes.",
                                "Exploded view: parts moved up, camera and front range",
                                "+sensor moved forward, MaixCAM lifted out of its tray.",
                                "Optional rear range bracket and VL53L1X (PUR-VIS-002):",
                                "+not fitted, not drawn."], 288, 98, size=3.0)
    return page, views


# ---------------------------------------------------------------- helpers for the part and coupon sheets
def num(q):
    """Plain float of a property that may be a Quantity."""
    return float(getattr(q, "Value", q))


def overlay(view, geo, ref, geo_ref, p):
    """Move view so that model point p lands where it lands in ref (both views at the same scale and direction)."""
    a = geo_ref.paper(p); b = geo.paper(p)
    view.X = num(ref.X) + a[0] - b[0]; view.Y = num(ref.Y) + a[1] - b[1]


def paper_box(view):
    """Paper extent (x0, y0, x1, y1) of the drawn edges of a view, absolute page coordinates (getVisibleEdges gives
    scaled coordinates about the view centre)."""
    xs, ys = [], []
    for e in view.getVisibleEdges():
        b = e.BoundBox; xs += [b.XMin, b.XMax]; ys += [b.YMin, b.YMax]
    if not xs:
        return None
    x0, y0 = num(view.X), num(view.Y)
    return x0 + min(xs), y0 + min(ys), x0 + max(xs), y0 + max(ys)


def centre_vertex(view, geo, dia, near):
    """Cosmetic vertex at the centre of the circular edge of diameter dia nearest model point near; its view point."""
    e, c = geo.circle(dia, near)
    if c is not None:
        view.makeCosmeticVertex(V(c[0], c[1], 0))
    return c


def pcd_circle(view, geo, centre, d):
    """Dash-dot cosmetic circle of diameter d about model point centre (a pitch circle); returns its edge index."""
    n0 = len(geo.edges)
    x, y = geo.uv(centre)
    view.makeCosmeticCircle(V(x, y, 0), d / 2, 4, 0.18, (0.0, 0.0, 0.0, 1.0))
    return n0


def ray(view, geo, a, b):
    """Thin dash-dot cosmetic line from model point a to model point b (a centre line to build an angle on)."""
    (xa, ya), (xb, yb) = geo.uv(a), geo.uv(b)
    view.makeCosmeticLine(V(xa, ya, 0), V(xb, yb, 0), 4, 0.18, (0.0, 0.0, 0.0, 1.0))


def hatch_style(s, rotation=0.0):
    if GUI:
        for k, val in (("HatchRotation", rotation),):
            try:
                setattr(s.ViewObject, k, val)
            except Exception:
                try:
                    setattr(s, k, val)
                except Exception as e:
                    say("    hatch %s: %s" % (k, e))


# ---------------------------------------------------------------- sheet 5: foot
def sheet5(doc, frame, feet, canopy):
    sheet = NAMES[5]
    rf = P["foot_r"]; fx = fy = rf / S2
    foot = min(feet, key=lambda f: (f.BoundBox.Center.x - fx) ** 2 + (f.BoundBox.Center.y - fy) ** 2)
    m1 = record_mass(sheet, "mass of one foot", foot, "checks.mass_g.feet / 4", CK["mass_g"]["feet"] / 4, tol=0.003)
    page = new_page(doc, sheet, "A4", title_fields(5, "Foot", "Mass %.2f g each, 4 off and 4 spares" % m1, "10 : 1", "Detail drawing"))
    ud = (1 / S2, 1 / S2, 0.0); ux = (1 / S2, -1 / S2, 0.0)
    L = lambda u, z: (fx + u * ud[0], fy + u * ud[1], z)          # u along the frame diagonal from the foot axis
    rb, rt, h = P["foot_d"] / 2 + 0.6, P["foot_d"] / 2, P["foot_h"]
    rs, st = P.get("foot_sole_d", 2 * rb) / 2, P.get("foot_sole_t", 0.0)    # the sole that carries the foam pad
    fpd = P["foot_pad"]; k_pad = fpd["foam_e_mpa"] * math.pi * (fpd["d"] / 2) ** 2 / (fpd["layers"] * fpd["layer_t"])   # N/mm (est)
    rp, lp = P["pin_d"] / 2, P["pin_len"]
    rh, dh = P["pin_hole_d"] / 2, P["pin_hole_depth"]
    of = feature(doc, "Foot", foot)
    XC = 63.0                                                     # the hole and the foot share this vertical axis
    # section E-E: the blind hole in a local patch of the frame (a disc in the cutting plane round the hole); it hangs on
    # a hidden view of the patch, and a hidden twin on the view from below draws the line E-E there
    zc, R = 0.5, 3.2
    disc = Part.makeCylinder(R, 3.0, V(*L(0.0, zc)) - V(*ux) * 1.5, V(*ux))
    patch = feature(doc, "FramePatch", frame.common(disc))
    pbase = add_view(doc, page, "PatchBelow", [patch], (0, 0, -1), (1, 0, 0), 1.0, 236, 150); hide(pbase)
    sec = add_section(doc, page, "SectionE", pbase, [patch], ux, (fx, fy, 0.5), ud, 10.0, XC, 171, "E")
    # the foot under it, pin up, seen the same way, so the pin lines up with the hole
    elev = add_view(doc, page, "FootSide", [of], ux, ud, 10.0, XC, 90)
    # view from below with the four feet; the line E-E crosses the +x +y foot along the diagonal
    ob = feature(doc, "FrameFeet", Part.makeCompound([frame] + feet))
    key = add_view(doc, page, "Below", [ob], (0, 0, -1), (1, 0, 0), 0.5, 236, 150, lw=0.25)
    # same cutting plane (the foot is on the diagonal), origin at the frame centre so the line is centred on the view
    twin = add_section(doc, page, "SectionELine", key, [ob], ux, (0.0, 0.0, 0.5), ud, 1.0, XC, 171, "E"); hide(twin)
    twin.SectionLineStretch = 0.88
    views = [sec, elev, key]
    settle(doc, views + [pbase, twin])
    anch = [L(-rh, 0.0), L(rh, 0.0), L(-rh, dh), L(rh, dh)]
    gs = Geo(sec, anch); ge = Geo(elev)
    sec.X = XC - gs.paper(L(0.0, 0.0))[0]                         # hole axis on x = XC
    sec.Y = 190.0 - gs.paper(L(0.0, zc + R))[1]                   # top of the patch at y 190
    elev.X = XC - ge.paper(L(0.0, 0.0))[0]
    y_under = num(sec.Y) + gs.paper(L(0.0, 0.0))[1]              # frame underside on paper
    elev.Y = y_under - 30.0 - ge.paper(L(0.0, lp))[1]             # pin top 30 under it: room for the diameters between
    doc.recompute(); pump(6, 25)
    gs = Geo(sec, anch); ge = Geo(elev)
    # ---- hole
    gs = Geo(sec, anch)
    c = gs.paper(L(0.0, 0.0), 0, -7.0)
    d_hole = add_dim(doc, page, sheet, "foot pin hole diameter", sec, "DistanceX", [gs.vertex(L(-rh, 0.0)), gs.vertex(L(rh, 0.0))],
                     c[0], c[1], "params.pin_hole_d", P["pin_hole_d"], "⌀%.1f", ref_note="blind hole in the frame underside")
    c = gs.paper(L(-0.45, dh / 2))
    d_depth = add_dim(doc, page, sheet, "foot pin hole depth", sec, "DistanceY", [gs.vertex(L(-rh, 0.0)), gs.vertex(L(-rh, dh))],
                      c[0], c[1], "params.pin_hole_depth", P["pin_hole_depth"], "%.1f", ref_note="frame underside to the hole bottom")
    # ---- foot
    ge = Geo(elev)
    c = ge.paper(L(0.0, -h), 0, -9.0)
    add_dim(doc, page, sheet, "foot sole diameter", elev, "DistanceX", [ge.vertex(L(-rs, -h)), ge.vertex(L(rs, -h))], c[0], c[1],
            "params.foot_sole_d", 2 * rs, "⌀%.1f", ref_note="frame.py foot(): the sole under the cone, carries the foam pad")
    c = ge.paper(L(0.0, -h), 0, -19.0)
    add_dim(doc, page, sheet, "foot cone base diameter", elev, "DistanceX", [ge.vertex(L(-rb, -h + st)), ge.vertex(L(rb, -h + st))], c[0], c[1],
            "params.foot_d + 1.2", P["foot_d"] + 1.2, "⌀%.1f", ref_note="frame.py foot(): cone from foot_d / 2 + 0.6 on the sole")
    c = ge.paper(L(rs, -h + st / 2), 9.0, 0)
    add_dim(doc, page, sheet, "foot sole thickness", elev, "DistanceY", [ge.vertex(L(rs, -h)), ge.vertex(L(rs, -h + st))], c[0], c[1],
            "params.foot_sole_t", st, "%.1f")
    c = ge.paper(L(0.0, lp), 0, 15.0)
    add_dim(doc, page, sheet, "foot top diameter", elev, "DistanceX", [ge.vertex(L(-rt, 0.0)), ge.vertex(L(rt, 0.0))], c[0], c[1],
            "params.foot_d", P["foot_d"], "⌀%.1f")
    c = ge.paper(L(0.0, lp), 0, 6.0)
    d_pind = add_dim(doc, page, sheet, "pin diameter", elev, "DistanceX", [ge.vertex(L(-rp, lp)), ge.vertex(L(rp, lp))], c[0], c[1],
                     "params.pin_d", P["pin_d"], "⌀%.1f")
    c = ge.paper(L(-rs, -h / 2), -9.0, 0)
    add_dim(doc, page, sheet, "foot height", elev, "DistanceY", [ge.vertex(L(-rs, -h)), ge.vertex(L(-rt, 0.0))], c[0], c[1],
            "params.foot_h", P["foot_h"], "%.1f", ref_note="sole bottom to the frame underside; the foam pad adds its own thickness")
    c = ge.paper(L(rt, lp / 2), 9.0, 0)
    d_pin = add_dim(doc, page, sheet, "pin length", elev, "DistanceY", [ge.vertex(L(rp, 0.0)), ge.vertex(L(rp, lp))], c[0], c[1],
                    "params.pin_len", P["pin_len"], "%.1f")
    if d_hole and d_pind:
        record_derived(sheet, "pin radial clearance in the hole, (hole dia - pin dia) / 2",
                       lambda: (d_hole.getRawValue() - d_pind.getRawValue()) / 2, "checks.foot_pin_radial_clearance_mm",
                       CK["foot_pin_radial_clearance_mm"])
    if d_depth and d_pin:
        record_derived(sheet, "gap over the pin end, hole depth - pin length", lambda: d_depth.getRawValue() - d_pin.getRawValue(),
                       "params.pin_hole_depth - params.pin_len", round(P["pin_hole_depth"] - P["pin_len"], 4))

    # ---- view from below: foot positions
    gk = Geo(key)
    cs = [centre_vertex(key, gk, rs * 2, (sx * fx, sy * fy, -h)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    settle(doc, views)
    gk = Geo(key)
    cv = [gk.vertex_at(*c_) if c_ is not None else None for c_ in cs]
    span = round(rf * S2, 4)
    lo = gk.paper((0.0, MXY + R_OD, 0.0))[1]                      # from below +y is down the page: bottom of the view
    rt_ = gk.paper((MXY + R_OD, 0.0, 0.0))[0]
    add_dim(doc, page, sheet, "foot spacing, x", key, "DistanceX", [cv[1], cv[0]], 0, lo - 7.0, "params.foot_r * sqrt(2)", span, "%.1f",
            tol=0.05, ref_note="between foot centres (centres of the sole circles)")
    add_dim(doc, page, sheet, "foot spacing, y", key, "DistanceY", [cv[3], cv[0]], rt_ + 7.0, 0, "params.foot_r * sqrt(2)", span, "%.1f",
            tol=0.05, ref_note="between foot centres (centres of the sole circles)")

    note(doc, page, "T_secE", ["SECTION E-E   10 : 1"], XC + 60, y_under + 18.0)
    note(doc, page, "T_foot", ["FOOT   10 : 1"], XC, num(elev.Y) + ge.paper(L(0.0, -h))[1] - 20.0)
    note(doc, page, "T_below", ["VIEW FROM BELOW   1 : 2"], 236, num(key.Y) + lo - 19.0)
    notes(doc, page, "Notes5", ["Dimensions in mm, nominal CAD sizes.",
                                "Print floor face down, pin up.",
                                "Pin into the blind hole in the frame",
                                "+underside, 0.3 radial clearance,",
                                "+fixed with CA glue.",
                                "8 off: one under each guard, 4 spares.",
                                "Foam pad under each sole: %d layers of the" % fpd["layers"],
                                "+owned %.0f mm foam tape, ⌀%.0f discs," % (fpd["layer_t"], fpd["d"]),
                                "+about %.1f N/mm a foot (est)." % k_pad,
                                "Press test before flight: 1 kg on",
                                "+one foot compresses about %.1f mm." % (9.81 / k_pad)], 152, 122)
    return page, views + [pbase, twin]


# ---------------------------------------------------------------- sheet 6: thrust stand
def script_constants(path):
    """Top-level NAME = number (or tuple of numbers) assignments of a CAD script, read without running it."""
    out = {}
    for ln in open(path):
        m = re.match(r"^([A-Z][A-Z0-9_]*(?:\s*,\s*[A-Z][A-Z0-9_]*)*)\s*=\s*([^#\n]+)", ln)
        if not m:
            continue
        try:
            val = eval(m.group(2), {"__builtins__": {}}, {})
        except Exception:
            continue
        names = [n.strip() for n in m.group(1).split(",")]
        if len(names) == 1:
            out[names[0]] = val
        elif isinstance(val, tuple) and len(val) == len(names):
            out.update(dict(zip(names, val)))
    return out


def sheet6(doc, frame, feet, canopy):
    sheet = NAMES[6]
    K = script_constants(os.path.join(FRAME_B, "stand.py"))
    stand = max(Part.read(os.path.join(FRAME_B, "out_stand", "stand.step")).Solids, key=lambda q: q.Volume)
    m = record_mass(sheet, "stand mass", stand, "checks_stand.stand_mass_g", CS["stand_mass_g"], tol=0.05)
    page = new_page(doc, sheet, "A3", title_fields(6, "Thrust stand", "Mass %.1f g" % m, "1 : 1", "Detail drawing"))
    B, BT, PK = K["B"], K["BT"], K["POCKET"]
    ARM, HC, COL, CW = K["ARM"], K["HC"], K["COL"], K["COL_WALL"]
    AW, AH, GW, GD = K["ARM_W"], K["ARM_H"], K["GROOVE_W"], K["GROOVE_D"]
    CBD, CBH = K["CB_D"], K["CB_DEPTH"]
    SG, ST_ = K["SEAT_GAP"], K["SEAT_T"]; AO = P["aio_outline"]; HP = P["aio_pitch"] / 2
    sx1 = ARM - SG; sx0 = sx1 - AO; sxc = (sx0 + sx1) / 2
    T_ = P["plate_t"]; zp = HC; ztop = zp + T_; zab = ztop - AH                  # pad underside, top, arm underside
    rpd = P["pod_d"] / 2
    hb = P["motor_hole_d"] / 2 + 0.2                                             # pad screw hole radius (stand.py)
    holes = [(ARM + P["motor_pcd"] / 2 * math.cos(q), P["motor_pcd"] / 2 * math.sin(q))
             for q in (math.pi / 4 + 2 * math.pi * k / P["motor_holes"] for k in range(int(P["motor_holes"])))]
    hx, hy = holes[2]                                                            # the 285 deg hole, clear of the arm
    os_ = feature(doc, "Stand", stand)
    front = add_view(doc, page, "Front", [os_], (0, -1, 0), (1, 0, 0), 1.0, 137, 207)
    top = add_view(doc, page, "Top", [os_], (0, 0, 1), (1, 0, 0), 1.0, 137, 87)
    # section K-K: a thin slice across the column and the arm root, seen from above
    zk = zab + 1.5
    slab = feature(doc, "ColumnSlice", stand.common(Part.makeBox(24.0, 20.0, 0.4, V(-10.0, -10.0, zk - 0.2))))
    kbase = add_view(doc, page, "ColumnSliceFront", [slab], (0, -1, 0), (1, 0, 0), 1.0, 137, 207); hide(kbase)
    secK = add_section(doc, page, "SectionK", kbase, [slab], (0, 0, 1), (0.0, 0.0, zk), (1, 0, 0), 2.0, 368, 128, "K")
    twinK = add_section(doc, page, "SectionKLine", front, [os_], (0, 0, 1), (0.0, 0.0, zk), (1, 0, 0), 1.0, 368, 128, "K"); hide(twinK)
    twinK.SectionLineStretch = 0.16
    views = [front, top, secK]
    settle(doc, views + [kbase, twinK])
    gt = Geo(top)
    det = add_detail(doc, page, "DetailG", top, [os_], gt.uv((ARM, 0.0, ztop)), 8.6, 5.0, 279, 221, "G", lw=0.5)
    views.append(det)
    settle(doc, views)
    # section H-H through the 45 deg screw hole, parallel to the front view, of the pad alone (the arm is on the near side)
    pad = feature(doc, "PadOnly", stand.common(Part.makeCylinder(rpd + 0.5, 4.0, V(ARM, 0.0, zp - 1.0))))
    hbase = add_view(doc, page, "PadTop", [pad], (0, 0, 1), (1, 0, 0), 1.0, 279, 221); hide(hbase)
    secH = add_section(doc, page, "SectionH", hbase, [pad], (0, 1, 0), (hx, hy, zp), (-1, 0, 0), 5.0, 286, 141, "H")
    twinH = add_section(doc, page, "SectionHLine", det, [os_], (0, 1, 0), (ARM, hy, zp), (-1, 0, 0), 1.0, 286, 141, "H"); hide(twinH)
    twinH.SectionLineStretch = 0.94
    views.append(secH)
    settle(doc, views + [hbase, twinH])
    # marks in the top view: pad axis (centre of the bore circle), column axis (mid-point of two column corners)
    gt = Geo(top)
    pc = centre_vertex(top, gt, P["motor_bore_d"], (ARM, 0.0, ztop))
    a_ = gt.vertex((-COL / 2, -COL / 2, HC)); b_ = gt.vertex((COL / 2, -COL / 2, HC))
    col_axis = None
    if a_ and b_ and pc:
        pa, pb = gt.verts[int(a_[6:])], gt.verts[int(b_[6:])]
        col_axis = ((pa[0] + pb[0]) / 2, pc[1])
        top.makeCosmeticVertex(V(col_axis[0], col_axis[1], 0))
    settle(doc, views)

    # ---- front view
    yb = -B / 2                                                                  # front face of the base
    ext = TechDraw.makeExtentDim(front, [], 0)
    settle(doc, views)
    gf = Geo(front)
    c = gf.paper((ARM / 2, yb, ztop), 0, 12.0)
    extent(ext, sheet, "overall length", front, c[0], c[1], "checks_stand.bbox_mm[0]", CS["bbox_mm"][0], "%.1f", 0.05,
           "horizontal extent of the front view (TechDraw extent dimension)")
    c = gf.paper((-B / 2, yb, ztop / 2), -22.0, 0)
    add_dim(doc, page, sheet, "overall height", front, "DistanceY",
            [gf.vertex((-B / 2, yb, 0.0)), gf.vertex((sxc - HP - P["standoff_d"] / 2, -HP, ztop + P["standoff_h"]))],
            c[0], c[1], "checks_stand.bbox_mm[2]", CS["bbox_mm"][2], "%.1f", tol=0.05, ref_note="table to the top of the board seat's standoffs")
    c = gf.paper((ARM + rpd, yb, (zab + ztop) / 2), 6.0, 0)
    add_dim(doc, page, sheet, "arm depth", front, "DistanceY", [gf.vertex((ARM, -AW / 2, zab)), gf.vertex((ARM + rpd, -rpd, ztop))],
            c[0], c[1], "stand.py ARM_H", AH, "%.0f", ref_note="arm underside to the pad top (the arm top is level with the pad top)")
    c = gf.paper((-B / 2, yb, HC / 2), -14.0, 0)
    add_dim(doc, page, sheet, "column height", front, "DistanceY", [gf.vertex((-B / 2, yb, 0.0)), gf.vertex((-COL / 2, -COL / 2, HC))],
            c[0], c[1], "stand.py HC", HC, "%.0f")
    c = gf.paper((-B / 2, yb, (BT + PK[2]) / 2), -6.0, 0)
    add_dim(doc, page, sheet, "base height", front, "DistanceY", [gf.vertex((-B / 2, yb, 0.0)), gf.vertex((-B / 2, yb, BT + PK[2]))],
            c[0], c[1], "stand.py BT + POCKET[2]", BT + PK[2], "%.1f")
    zg = zp - 30.0
    c = gf.paper((COL / 2 + 15.0, yb, zg), 0, -7.0)
    add_dim(doc, page, sheet, "gusset length", front, "DistanceX", [gf.vertex((COL / 2, -AW / 2, zg)), gf.vertex((COL / 2 + 30.0, -AW / 2, zab))],
            c[0], c[1], "stand.py gusset 30", 30.0, "%.0f")
    c = gf.paper((COL / 2 + 30.0, yb, (zg + zab) / 2), 8.0, 0)
    add_dim(doc, page, sheet, "gusset height", front, "DistanceY", [gf.vertex((COL / 2, -AW / 2, zg)), gf.vertex((COL / 2 + 30.0, -AW / 2, zab))],
            c[0], c[1], "30 + params.plate_t - stand.py ARM_H", round(30.0 + T_ - AH, 4), "%.1f")

    # ---- top view
    gt = Geo(top)
    zr = BT + PK[2]
    c = gt.paper((0.0, -B / 2, 0.0), 0, -14.0)
    add_dim(doc, page, sheet, "base width, x", top, "DistanceX", [gt.vertex((-B / 2, -B / 2, zr)), gt.vertex((B / 2, -B / 2, zr))],
            c[0], c[1], "stand.py B", B, "%.0f")
    c = gt.paper((-B / 2, 0.0, 0.0), -14.0, 0)
    add_dim(doc, page, sheet, "base width, y", top, "DistanceY", [gt.vertex((-B / 2, -B / 2, zr)), gt.vertex((-B / 2, B / 2, zr))],
            c[0], c[1], "checks_stand.bbox_mm[1]", CS["bbox_mm"][1], "%.0f", tol=0.05)
    c = gt.paper((0.0, -B / 2, 0.0), 0, -6.0)
    add_dim(doc, page, sheet, "ballast pocket, x", top, "DistanceX", [gt.vertex((-PK[0] / 2, -PK[1] / 2, zr)), gt.vertex((PK[0] / 2, -PK[1] / 2, zr))],
            c[0], c[1], "stand.py POCKET[0]", PK[0], "%.0f")
    c = gt.paper((-B / 2, 0.0, 0.0), -6.0, 0)
    add_dim(doc, page, sheet, "ballast pocket, y", top, "DistanceY", [gt.vertex((-PK[0] / 2, -PK[1] / 2, zr)), gt.vertex((-PK[0] / 2, PK[1] / 2, zr))],
            c[0], c[1], "stand.py POCKET[1]", PK[1], "%.0f")
    refs = [gt.vertex_at(*col_axis, 0.01) if col_axis else None, gt.vertex_at(*pc, 0.01) if pc else None]
    # board seat (review MA-01): near edge to the pad axis, seat width, pilot pattern
    c = gt.paper(((sx1 + ARM) / 2, -AO / 2, 0.0), 0, -9.0)
    add_dim(doc, page, sheet, "board seat near edge from the pad axis", top, "DistanceX", [gt.vertex((sx1, -AO / 2, ztop)), refs[1]],
            c[0], c[1], "stand.py SEAT_GAP", SG, "%.1f", ref_note="seat edge to the centre of the pad bore")
    c = gt.paper((sx0, 0.0, 0.0), -8.0, 0)
    add_dim(doc, page, sheet, "board seat width", top, "DistanceY", [gt.vertex((sx0, -AO / 2, ztop)), gt.vertex((sx0, AO / 2, ztop))],
            c[0], c[1], "params.aio_outline", AO, "%.1f")
    c = gt.paper((ARM / 2, B / 2, 0.0), 0, 8.0)
    add_dim(doc, page, sheet, "arm length, column axis to pad axis", top, "DistanceX", refs, c[0], c[1],
            "stand.py ARM", ARM, "%.0f", ref_note="column axis (mid-point of two column corners) to the pad axis (centre of the bore circle)")

    gt = Geo(top)
    cen_s = [centre_vertex(top, gt, P["pilot_d"], (sxc + sx_ * HP, sy_ * HP, ztop + P["standoff_h"])) for sx_, sy_ in ((-1, 1), (1, 1))]
    settle(doc, views)
    gt = Geo(top)
    cvs = [gt.vertex_at(*c_, 0.01) if c_ else None for c_ in cen_s]
    c = gt.paper((sxc, AO / 2, 0.0), 0, 7.0)
    add_dim(doc, page, sheet, "board seat pilot pattern, x", top, "DistanceX", cvs, c[0], c[1], "params.aio_pitch", P["aio_pitch"], "%.1f",
            ref_note="between the pilot centres on the seat's standoffs (the frame's pattern)")

    # ---- section H-H: stepped screw hole in the pad (seen from +y, so +x is to the left)
    xc = hx
    xr = ARM + math.sqrt(rpd ** 2 - hy * hy)                                     # pad ends in the cut plane
    xl = ARM - math.sqrt(rpd ** 2 - hy * hy)
    anch_h = [(xc - hb, hy, ztop), (xc + hb, hy, ztop), (xc - CBD / 2, hy, zp), (xc + CBD / 2, hy, zp)]
    gh = Geo(secH, anch_h)
    c = gh.paper((xc, hy, ztop), 0, 8.0)
    add_dim(doc, page, sheet, "pad screw hole diameter", secH, "DistanceX", [gh.vertex((xc - hb, hy, ztop)), gh.vertex((xc + hb, hy, ztop))],
            c[0], c[1], "params.motor_hole_d + 0.4", round(P["motor_hole_d"] + 0.4, 4), "⌀%.1f", ref_note="clearance for M1.4 (stand.py: motor_hole_d / 2 + 0.2)")
    c = gh.paper((xc, hy, zp), 0, -19.0)
    add_dim(doc, page, sheet, "counterbore diameter", secH, "DistanceX", [gh.vertex((xc - CBD / 2, hy, zp)), gh.vertex((xc + CBD / 2, hy, zp))],
            c[0], c[1], "stand.py CB_D", CBD, "⌀%.1f", ref_note="from below; over the arm it is bored up through the arm")
    c = gh.paper((xc - CBD / 2 + 0.45, hy, zp), 0, -9.0)                         # dimension line inside the counterbore
    add_dim(doc, page, sheet, "counterbore depth", secH, "DistanceY", [gh.vertex((xc - CBD / 2, hy, zp)), gh.vertex((xc - CBD / 2, hy, zp + CBH))],
            c[0], c[1], "stand.py CB_DEPTH", CBH, "%.1f")
    c = gh.paper((xl, hy, zp + T_ / 2), 9.0, 0)
    add_dim(doc, page, sheet, "pad thickness", secH, "DistanceY", [gh.vertex((xl, hy, zp)), gh.vertex((xl, hy, ztop))], c[0], c[1],
            "params.plate_t", T_, "%.1f")

    # ---- section K-K: column wall, wire groove, arm width
    anch_k = [(-COL / 2, -COL / 2, zk), (COL / 2, -COL / 2, zk), (-COL / 2 + CW, -COL / 2 + CW, zk), (-GW / 2, COL / 2, zk)]
    gk = Geo(secK, anch_k)
    c = gk.paper((0.0, -COL / 2, zk), 0, -8.0)
    add_dim(doc, page, sheet, "column width", secK, "DistanceX", [gk.vertex((-COL / 2, -COL / 2, zk)), gk.vertex((COL / 2, -COL / 2, zk))],
            c[0], c[1], "stand.py COL", COL, "%.0f")
    c = gk.paper((-COL / 2, 0.0, zk), -9.0, 0)
    add_dim(doc, page, sheet, "column wall", secK, "DistanceX", [gk.vertex((-COL / 2, -COL / 2, zk)), gk.vertex((-COL / 2 + CW, -COL / 2 + CW, zk))],
            c[0], c[1], "stand.py COL_WALL", CW, "%.1f")
    c = gk.paper((0.0, COL / 2, zk), 0, 8.0)
    add_dim(doc, page, sheet, "wire groove width", secK, "DistanceX", [gk.vertex((-GW / 2, COL / 2, zk)), gk.vertex((GW / 2, COL / 2, zk))],
            c[0], c[1], "stand.py GROOVE_W", GW, "%.1f")
    c = gk.paper((14.0, 0.0, zk), 8.0, 0)
    add_dim(doc, page, sheet, "arm width", secK, "DistanceY", [gk.vertex((14.0, -AW / 2, zk)), gk.vertex((14.0, AW / 2, zk))],
            c[0], c[1], "stand.py ARM_W", AW, "%.1f")

    # ---- detail G: the pad, the M1.4 hole circle
    xa = ARM - math.sqrt(rpd ** 2 - (AW / 2) ** 2)
    anch_g = [(xa, AW / 2, ztop), (xa, -AW / 2, ztop)]
    gd = Geo(det, anch_g)
    e_pad, _ = gd.circle(P["pod_d"], (ARM, 0.0, ztop), tol=0.05)
    e_bore, _ = gd.circle(P["motor_bore_d"], (ARM, 0.0, ztop), tol=0.05)
    e_hole, _ = gd.circle(2 * hb, (holes[2][0], holes[2][1], ztop), tol=0.05)
    pcd_circle(det, gd, (ARM, 0.0, ztop), P["motor_pcd"])
    r_ray = rpd + 0.6
    ray(det, gd, (ARM, 0.0, ztop), (ARM + r_ray, 0.0, ztop))
    for hx_, hy_ in holes[:2]:
        q = math.atan2(hy_, hx_ - ARM)
        ray(det, gd, (ARM, 0.0, ztop), (ARM + r_ray * math.cos(q), r_ray * math.sin(q), ztop))
    settle(doc, views)
    gd = Geo(det, anch_g)
    n = len(gd.edges)
    e_pcd, e_x, e_h0, e_h1 = ("Edge%d" % i for i in range(n - 4, n))
    c0 = gd.paper((ARM, 0.0, ztop))                                                # pad centre on paper, offsets below in mm
    at = lambda dx, dy: (c0[0] + dx, c0[1] + dy)
    add_dim(doc, page, sheet, "pad diameter", det, "Diameter", [e_pad], *at(-38.0, -40.0), "params.pod_d", P["pod_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pad bore", det, "Diameter", [e_bore], *at(-24.0, -12.0), "params.motor_bore_d", P["motor_bore_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pad screw holes", det, "Diameter", [e_hole], *at(17.0, -30.0), "params.motor_hole_d + 0.4",
            round(P["motor_hole_d"] + 0.4, 4), "3x ⌀%.1f")
    add_dim(doc, page, sheet, "screw hole circle", det, "Diameter", [e_pcd], *at(29.0, -7.0), "params.motor_pcd", P["motor_pcd"], "⌀%.1f",
            ref_note="cosmetic circle through the three hole centres")
    add_dim(doc, page, sheet, "first screw hole from the arm axis (pad side)", det, "Angle", [e_x, e_h0], *at(31.0, 12.0), "stand.py pi / 4", 45.0, "%.0f")
    add_dim(doc, page, sheet, "screw hole pitch", det, "Angle", [e_h0, e_h1], *at(-6.0, 31.0), "360 / params.motor_holes", 360.0 / P["motor_holes"], "%.0f")
    for r_ in RECORD:
        o_ = r_.get("obj")
        if o_ is not None and r_["sheet"] == sheet and o_.Type == "Diameter" and GUI:
            try:
                o_.ViewObject.RenderingExtent = "Minimal"
                o_.ViewObject.StandardAndStyle = "ISO Referencing"
            except Exception as e:
                say("    rendering extent:", e)

    note(doc, page, "T_front", ["FRONT VIEW   1 : 1"], num(front.X) + 44.0, num(front.Y) + gf.paper((0, 0, 7.0))[1])
    note(doc, page, "T_top", ["TOP VIEW   1 : 1"], num(top.X) + 44.0, num(top.Y) + gt.paper((0, -30.0, 0))[1])
    note(doc, page, "T_det", ["DETAIL G   5 : 1"], num(det.X), num(det.Y) - 8.6 * 5.0 - 8.0)
    bh = paper_box(secH); bk = paper_box(secK)
    note(doc, page, "T_secH", ["SECTION H-H   5 : 1"], num(secH.X), bh[1] - 33.0)
    note(doc, page, "T_secK", ["SECTION K-K   2 : 1"], num(secK.X), bk[1] - 17.0)
    notes(doc, page, "Notes6", ["Dimensions in mm, nominal CAD sizes.",
                                "First angle projection.",
                                "Print base down, tree supports",
                                "+under the arm.",
                                "Coupon pod on the pad: the flight",
                                "+3 x M1.4 x 3 from below, 1.0 into",
                                "+the motor.",
                                "Hole over the arm: ⌀3.0 counterbore",
                                "+bored up through the arm.",
                                "Wire groove 1.0 deep, full height.",
                                "Board seat: the flight board on its",
                                "+standoffs, its M1.4 x 5 self-tappers.",
                                "Ballast: 30 x 2p coins, 4 layers."], 372, 245, size=3.0)
    return page, views + [hbase, kbase, twinH, twinK]


# ---------------------------------------------------------------- sheet 7: guard coupons A to D
def exec_defs(script, stop):
    """Run a CAD script's source up to the first line that starts with `stop` (where it starts writing files) and
    return its namespace: the coupons are built by the script's own definitions, nothing is copied here."""
    path = os.path.join(FRAME_B, script)
    src = open(path).read()
    g = {"__file__": path, "__name__": script[:-3] + "_defs"}
    exec(compile(src[:src.index(stop)], path, "exec"), g)
    return g


def regular(shape, angle=0.2):
    """The shape through a STEP round trip with band joints under `angle` (rad) marked tangent, as load_model() does
    for the frame: a revolved polyline then draws as its outline, not as rings of facet joints."""
    path = os.path.join(tempfile.gettempdir(), "pursuit_dwg_%d.step" % os.getpid())
    shape.exportStep(path)
    Part.setStaticValue("read.encoderegularity.angle", angle)
    s_ = Part.Shape(); s_.read(path)
    Part.setStaticValue("read.encoderegularity.angle", SMOOTH_RAD)
    os.remove(path)
    return s_


def aero_coupons():
    """The four aero coupons, built as coupons_aero.py builds them (same functions, same order of booleans)."""
    g = exec_defs("coupons_aero.py", "\nrep = {")
    out = {}
    for name, c in g["COUPONS"].items():
        gd = c["guard"]
        if gd is None:
            body = g["core"](c["r_end"]); info = None
        else:
            kind, gap, kw = gd
            Ri = g["Rp"] + gap
            guard = g["revolve"](g["gp"].section(kind, gap, P=g["GP"], **kw))
            cuts, hd = g["diamonds"](Ri, *c["dia"], g["P"]["wall"])
            guard = guard.cut(Part.makeCompound(cuts))
            guard = guard.cut(g["pl"].seam_relief(Ri, c["dia"][1] + 0.3, g["z_p"] + g["P"]["lipduct_throat_above"], g["P"]))
            if c.get("boss"):
                guard = guard.fuse(g["pl"].seam_boss(Ri + g["P"]["wall"], c["dia"][1] + 0.3, g["z_p"] + g["P"]["lipduct_throat_above"], g["P"]))
            body = g["core"](Ri + 0.3).fuse(guard)
            info = dict(kind=kind, gap=gap, Ri=Ri, dia=c["dia"], hd=hd, sec=g["gp"].section(kind, gap, P=g["GP"], **kw), **kw)
        body = body.cut(Part.makeCompound(g["holes"]())).removeSplitter()
        if not body.isValid():
            body.fix(1e-4, 1e-4, 1e-4)
        out[name] = (body, info)
    return out, g


COUPON_TITLES = {"A_open": "A   OPEN ROTOR", "B_ring": "B   PLAIN RING, GAP %.2f", "C_lipduct": "C   LIP DUCT, GAP %.2f",
                 "D_lip_g125": "D   LIP, GAP %.2f"}


def sheet7(doc, frame, feet, canopy):
    sheet = NAMES[7]
    C, g = aero_coupons()
    names = ["A_open", "B_ring", "C_lipduct", "D_lip_g125"]
    for nm in names:
        record_mass(sheet, "mass of coupon %s" % nm, C[nm][0], "checks_aero.%s.mass_g" % nm, CA[nm]["mass_g"])
    page = new_page(doc, sheet, "A3", title_fields(7, "Guard coupons A to D", "Masses %s g" % ", ".join("%.2f" % CA[n]["mass_g"] for n in names),
                    "1 : 1", "Detail drawing"))
    th = math.radians(10.0)                           # cutting planes through the axis and two opposite diamond openings
    uu = (math.cos(th), math.sin(th), 0.0); nn = (math.sin(th), -math.cos(th), 0.0)
    L = lambda u, z: (u * uu[0], u * uu[1], z)
    Rp, w, zpr = P["prop_d"] / 2, P["wall"], g["z_p"]
    XS = {"A_open": 72.0, "B_ring": 165.0, "C_lipduct": 258.0, "D_lip_g125": 351.0}
    Y_PLAN, Y_SEC, Y_WALL = 262.0, 213.0, 136.0
    disk = prop_disk(0.0, 0.0)
    objs, plans, secs, walls, extra = {}, {}, {}, {}, []
    for nm in names:
        body = regular(C[nm][0])
        o = feature(doc, "Cpn" + nm[0], body); objs[nm] = o
        L_ = nm[0]
        plans[nm] = add_view(doc, page, "Plan" + L_, [o], (0, 0, 1), (1, 0, 0), 0.5, XS[nm], Y_PLAN, lw=0.25, smooth=False)
        secs[nm] = add_section(doc, page, "Sec" + L_, plans[nm], [o], nn, (0.0, 0.0, 5.0), uu, 1.0, XS[nm], Y_SEC, L_, lw=0.3)
        if C[nm][1] is not None:
            info = C[nm][1]
            r1 = info["Ri"] + 5.0
            # a slice 0.02 thick on the far side of the cutting plane: the section shows the cut face and nothing behind it
            box = Part.makeBox(r1 - 24.0, 0.02, 22.0, V(24.0, 0.0, -1.0)); box.rotate(V(0, 0, 0), V(0, 0, 1), 10.0)
            slab = feature(doc, "Wall" + L_, Part.makeCompound([C[nm][0].common(box), disk.common(box)]))
            wb = add_view(doc, page, "WallTop" + L_, [slab], (0, 0, 1), (1, 0, 0), 1.0, XS[nm], Y_WALL); hide(wb)
            walls[nm] = add_section(doc, page, "WallSec" + L_, wb, [slab], nn, (0.0, 0.0, 5.0), uu, 5.0, XS[nm], Y_WALL, L_, lw=0.5)
            extra.append(wb)
    # the shared pod, from coupon C: plan and a section through the two locating pins
    pod = C["C_lipduct"][0].common(Part.makeCylinder(9.0, 30.0, V(0, 0, -1.0)))
    opod = feature(doc, "Pod", pod)
    podv = add_view(doc, page, "PodPlan", [opod], (0, 0, 1), (1, 0, 0), 5.0, 72.0, 140.0, lw=0.5)
    pins = g["pl"].pin_xy(0.0, 0.0, 0.0, P)
    qa = math.atan2(pins[0][1], pins[0][0])
    up = (math.cos(qa), math.sin(qa), 0.0); np_ = (math.sin(qa), -math.cos(qa), 0.0)
    cbody = C["C_lipduct"][0]                         # pod disc and pins, without the spoke roots behind the cut
    opods = feature(doc, "PodDisc", cbody.common(Part.makeCylinder(P["pod_d"] / 2, P["plate_t"] + 1.0, V(0, 0, -1.0))).fuse(
        cbody.common(Part.makeCylinder(7.25, 3.0, V(0, 0, P["plate_t"])))).removeSplitter())
    psb = add_view(doc, page, "PodDiscTop", [opods], (0, 0, 1), (1, 0, 0), 1.0, 72.0, 140.0); hide(psb)
    podsec = add_section(doc, page, "PodSec", psb, [opods], np_, (0.0, 0.0, 0.8), up, 5.0, 72.0, 62.0, "E", lw=0.5)
    twinE = add_section(doc, page, "PodSecLine", podv, [opod], np_, (0.0, 0.0, 0.8), up, 1.0, 72.0, 62.0, "E"); hide(twinE)
    twinE.SectionLineStretch = 0.86
    extra += [psb, twinE]
    views = list(plans.values()) + list(secs.values()) + list(walls.values()) + [podv, podsec]
    settle(doc, views + extra)
    say("  coupon views settled")
    for v_ in list(plans.values()) + [podv]:
        tidy_plan(v_, Geo(v_), [(0.0, 0.0, 0.0)], cheeks=False, bands=False)
    for nm in names:
        plans[nm].ViewObject.Visibility = True
    for v_ in list(plans.values()):
        try:
            v_.SectionLineStretch = 1.0
        except Exception:
            pass

    # ---- full sections: throat and outside diameters
    for nm in names:
        sv = secs[nm]; info = C[nm][1]; L_ = nm[0]
        if info is None:
            gs_ = Geo(sv)
            continue
        Ri = info["Ri"]; z_lo, z_hi = info["dia"]
        anch = [L(Ri, z_hi), L(-Ri, z_hi), L(Ri, z_lo), L(-Ri, z_lo)]
        gs_ = Geo(sv, anch)
        top_ = gs_.paper(L(0.0, 15.5))
        gap_key = "params.tip_gap" if info["gap"] == P["tip_gap"] else "params.lipduct_tip_gap"
        add_dim(doc, page, sheet, "coupon %s throat diameter" % nm, sv, "DistanceX", [gs_.vertex(L(-Ri, z_hi)), gs_.vertex(L(Ri, z_hi))],
                top_[0], top_[1] + 7.0, "params.prop_d + 2 x " + gap_key, round(2 * Ri, 4), "⌀%.1f", pm=THROAT_PM,
                ref_note="across the throat at the top of the diamond openings")
        od = CA[nm]["guard_od_mm"]
        if info["kind"] == "ring":
            ro = Ri + w + 1.0; zo = 0.0
        else:
            ro = Ri + info["rl"] + 0.8; zo = max(z for r, z in info["sec"]) - 0.5
        add_dim(doc, page, sheet, "coupon %s outside diameter" % nm, sv, "DistanceX", [gs_.vertex(L(-ro, zo)), gs_.vertex(L(ro, zo))],
                top_[0], top_[1] + 15.0, "checks_aero.%s.guard_od_mm" % nm, od, "⌀%.1f", tol=0.006,
                ref_note="flange edge (ring) or lip nose (lip)")

    # ---- wall sections at 5 : 1
    for nm in names[1:]:
        wv = walls[nm]; info = C[nm][1]; Ri = info["Ri"]; z_lo, z_hi = info["dia"]
        top = max(z for r, z in info["sec"])
        anch = [L(Ri, z_hi), L(Ri + w, z_hi), L(Ri, z_lo), L(Ri + w, z_lo)]
        gw = Geo(wv, anch)
        tip = gw.vertex(L(Rp, zpr))
        c = gw.paper(L(Ri, zpr + 0.9), -9.0, 0)
        add_dim(doc, page, sheet, "coupon %s tip gap" % nm, wv, "DistanceX", [tip, gw.vertex(L(Ri, z_hi))], c[0] - 4.0, c[1] + 6.0,
                "checks_aero.%s.tip_gap_measured_mm" % nm, CA[nm]["tip_gap_measured_mm"], "%.2f", tol=0.003,
                ref_note="rim of the reference prop disk to the throat wall")
        c = gw.paper(L(Ri + w, (z_lo + z_hi) / 2))
        add_dim(doc, page, sheet, "coupon %s wall" % nm, wv, "DistanceX", [gw.vertex(L(Ri, z_hi)), gw.vertex(L(Ri + w, z_hi))],
                c[0] + 9.0, c[1], "params.wall", w, "%.2f", ref_note="over the top of the diamond opening")
        c = gw.paper(L(Ri, (z_lo + z_hi) / 2), -14.0, 0)
        add_dim(doc, page, sheet, "coupon %s opening height" % nm, wv, "DistanceY", [gw.vertex(L(Ri, z_lo)), gw.vertex(L(Ri, z_hi))],
                c[0], c[1], "2 x checks_aero.%s.diamond_half_mm" % nm, round(2 * CA[nm]["diamond_half_mm"], 4), "%.1f", tol=0.011)
        c = gw.paper(L(Ri, (z_hi + zpr) / 2), -14.0, 0)
        below = "params.lipduct_dia_below_prop" if info["kind"] == "lip" else "coupons_aero.py B_ring: z_p - 2.5"
        add_dim(doc, page, sheet, "coupon %s opening top below the prop plane" % nm, wv, "DistanceY", [gw.vertex(L(Ri, z_hi)), tip],
                c[0], c[1], below, round(zpr - z_hi, 4), "%.1f")
        if info["kind"] == "ring":
            ptop = L(Ri + w / 2, top)
        else:
            ptop = L(Ri + info["rl"] + 0.3, top)
        c = gw.paper(L(Ri + w + 1.0, (zpr + top) / 2), 12.0, 0)
        add_dim(doc, page, sheet, "coupon %s top above the prop plane" % nm, wv, "DistanceY", [tip, gw.vertex(ptop)], c[0], c[1],
                "checks_aero.%s.top_above_prop_mm" % nm, CA[nm]["top_above_prop_mm"], "%.1f", tol=0.006)
        c = gw.paper(L(Ri + w + 1.0, top / 2), 21.0, 0)
        add_dim(doc, page, sheet, "coupon %s height" % nm, wv, "DistanceY", [gw.vertex(L(Ri + w + 1.0, 0.0)), gw.vertex(ptop)], c[0], c[1],
                "checks_aero.%s.bbox_mm[2]" % nm, CA[nm]["bbox_mm"][2], "%.1f", tol=0.06)
        if info["kind"] == "lip":
            rl = info["rl"]; z1 = zpr + info["throat_above"]
            lip = [gw.vertex(L(Ri, z1)), gw.vertex(L(Ri + rl - rl * math.cos(math.pi / 4), z1 + rl * math.sin(math.pi / 4))), gw.vertex(L(Ri + rl, z1 + rl))]
            if all(lip):
                pts = [gw.verts[int(v_[6:])] for v_ in lip]
                (cx, cy), rad = circle3(*pts)
                n0 = len(gw.edges)
                wv.makeCosmeticCircleArc(V(cx, cy, 0), rad, 90.0, 180.0)
                extra_settle = True
                doc.recompute(); pump(10, 25)
                gw = Geo(wv, anch)
                if len(gw.edges) > n0:
                    c = gw.paper(L(Ri - 1.3, top + 0.6))
                    add_dim(doc, page, sheet, "coupon %s inlet lip radius" % nm, wv, "Radius", ["Edge%d" % n0], c[0], c[1],
                            "params.lipduct_rl", P["lipduct_rl"], "R%.1f", ref_note="circle through three vertices of the lip in the cut plane")

    # ---- pod (all four coupons)
    gp_ = Geo(podv)
    holes_ = [(P["motor_pcd"] / 2 * math.cos(q), P["motor_pcd"] / 2 * math.sin(q)) for q in (math.pi / 4 + 2 * math.pi * k / 3 for k in range(3))]
    e_pod, _ = gp_.circle(P["pod_d"], (0, 0, 0), tol=0.05)
    e_bore, _ = gp_.circle(P["motor_bore_d"], (0, 0, 0), tol=0.05)
    e_hole, _ = gp_.circle(P["motor_hole_d"], (holes_[2][0], holes_[2][1], 0), tol=0.05)
    e_pin, cpin0 = gp_.circle(P["motor_pin_d"], (pins[0][0], pins[0][1], 0), tol=0.05)
    _, cpin1 = gp_.circle(P["motor_pin_d"], (pins[1][0], pins[1][1], 0), tol=0.05)
    for c_ in (cpin0, cpin1):
        if c_ is not None:
            podv.makeCosmeticVertex(V(c_[0], c_[1], 0))
    pcd_circle(podv, gp_, (0, 0, 0), P["motor_pcd"])
    pcd_circle(podv, gp_, (0, 0, 0), P["motor_m2_spacing"])
    r_ray = 6.2
    ray(podv, gp_, (0, 0, 0), (r_ray * math.cos(math.pi / 4), r_ray * math.sin(math.pi / 4), 0))
    ray(podv, gp_, (0, 0, 0), (r_ray * math.cos(qa), r_ray * math.sin(qa), 0))
    settle(doc, views)
    gp_ = Geo(podv)
    n = len(gp_.edges)
    e_pcd, e_pinc, e_r0, e_rp = ("Edge%d" % i for i in range(n - 4, n))
    c0 = gp_.paper((0, 0, 0)); at = lambda dx, dy: (c0[0] + dx, c0[1] + dy)
    add_dim(doc, page, sheet, "pod diameter", podv, "Diameter", [e_pod], *at(-40.0, -34.0), "params.pod_d", P["pod_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pod bore", podv, "Diameter", [e_bore], *at(-30.0, -14.0), "params.motor_bore_d", P["motor_bore_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pod screw holes", podv, "Diameter", [e_hole], *at(6.0, -47.0), "params.motor_hole_d", P["motor_hole_d"], "3x ⌀%.1f")
    add_dim(doc, page, sheet, "pod screw hole circle", podv, "Diameter", [e_pcd], *at(32.0, -12.0), "params.motor_pcd", P["motor_pcd"], "⌀%.1f",
            ref_note="cosmetic circle through the three hole centres")
    add_dim(doc, page, sheet, "locating pins", podv, "Diameter", [e_pin], *at(-34.0, 30.0), "params.motor_pin_d", P["motor_pin_d"], "2x ⌀%.1f")
    add_dim(doc, page, sheet, "locating pin spacing", podv, "Diameter", [e_pinc], *at(44.0, 32.0), "params.motor_m2_spacing", P["motor_m2_spacing"],
            "⌀%.1f", ref_note="cosmetic circle through the two pin centres (pins on the motor's M2 thread axis)")
    add_dim(doc, page, sheet, "pin axis from the first screw hole", podv, "Angle", [e_r0, e_rp], *at(6.0, 26.0), "params.motor_m2_phase_deg",
            P["motor_m2_phase_deg"], "%.0f")
    for r_ in RECORD:
        o_ = r_.get("obj")
        if o_ is not None and r_["sheet"] == sheet and o_.Type == "Diameter" and r_["view"] == podv.Name and GUI:
            o_.ViewObject.RenderingExtent = "Minimal"; o_.ViewObject.StandardAndStyle = "ISO Referencing"
    gq = Geo(podsec, [(pins[0][0] + P["motor_pin_d"] / 2 * up[0], pins[0][1] + P["motor_pin_d"] / 2 * up[1], P["plate_t"] + P["motor_pin_h"])])
    pa = lambda t, z: (t * up[0], t * up[1], z)
    t0 = math.hypot(*pins[0]); rpin = P["motor_pin_d"] / 2
    c = gq.paper(pa(-t0 - rpin, P["plate_t"] + P["motor_pin_h"] / 2), -9.0, 0)
    add_dim(doc, page, sheet, "locating pin height", podsec, "DistanceY", [gq.vertex(pa(-t0 - rpin, P["plate_t"])), gq.vertex(pa(-t0 - rpin, P["plate_t"] + P["motor_pin_h"]))],
            c[0], c[1], "params.motor_pin_h", P["motor_pin_h"], "%.1f")
    c = gq.paper(pa(-P["pod_d"] / 2, P["plate_t"] / 2), -9.0, 0)
    add_dim(doc, page, sheet, "pod thickness", podsec, "DistanceY", [gq.vertex(pa(-P["pod_d"] / 2, 0.0)), gq.vertex(pa(-P["pod_d"] / 2, P["plate_t"]))],
            c[0], c[1], "params.plate_t", P["plate_t"], "%.1f")

    # ---- titles and labels
    for nm in names:
        t_ = COUPON_TITLES[nm] % (C[nm][1]["gap"] if C[nm][1] else 0.0) if "%" in COUPON_TITLES[nm] else COUPON_TITLES[nm]
        note(doc, page, "T_" + nm, [t_], XS[nm], 281.0, bold=True)
        note(doc, page, "TS_" + nm, ["SECTION %s-%s   1 : 1" % (nm[0], nm[0]), "Mass %.2f g" % CA[nm]["mass_g"]], XS[nm], 193.0)
        if nm in walls:
            note(doc, page, "TW_" + nm, ["WALL, SECTION %s-%s   5 : 1" % (nm[0], nm[0])], XS[nm], 86.0)
    note(doc, page, "T_pod", ["POD, ALL FOUR COUPONS   5 : 1"], 72.0, 86.0)
    note(doc, page, "T_podsec", ["SECTION E-E   5 : 1"], 72.0, 38.0)
    notes(doc, page, "Notes7", ["Dimensions in mm, nominal CAD sizes.",
                                "Print pod down, lip up, no supports,",
                                "+3 mm brim. Throat seams at +y.",
                                "Each coupon sits on the thrust stand",
                                "+pad, PUR-TST-001: 3 x M1.4 x 4.",
                                "Prop disk ⌀%.1f: reference body in the" % P["prop_d"],
                                "+wall sections, at the prop plane."], 172, 42, size=3.0)
    return page, views + extra


# ---------------------------------------------------------------- sheet 8: fit coupons (PLATE_3)
def fit_coupons():
    """The three frame coupons cut as coupons_v32.py cuts them (largest piece kept, frame axes kept), and the snap
    coupon as canopy.py builds it (canopy section without its print tie bars, diffuser strip, latch stub)."""
    F = Part.read(os.path.join(FRAME_B, "out", "frame_only.step"))
    B_ = max(F.Solids, key=lambda q: q.Volume)
    cam_x0 = P["cam_pivot_x"] + 4.0 - 25.0
    hy = P["cam_w"] / 2 + P["cam_cheek_t"] + 2.0
    cam_box = Part.makeBox(60, 2 * hy, 40, V(cam_x0, -hy, -5))
    h = P["aio_pitch"] / 2 + P["standoff_d"] / 2 + 1.5
    brd_box = Part.makeBox(2 * h, 2 * h, 40, V(-h, -h, -5))
    pod_box = Part.makeCylinder(P["pod_d"] / 2 + 1.5, 40, V(MXY, MXY, -5))
    out = {}
    for name, box in (("coupon_cam", cam_box), ("coupon_board", brd_box), ("coupon_pod", pod_box)):
        out[name] = max(B_.common(box).removeSplitter().Solids, key=lambda q: q.Volume)
    g = exec_defs("canopy.py", "# ---- exports")
    out["snap_body"], out["snap_diffuser"], out["snap_stub"] = g["cpn_black"], g["cpn_diff"], g["stub"]
    out["cam_x0"] = cam_x0
    return out, B_


def tidy_cheeks(view, geo, along):
    """Hide the facet joints of the cheek bosses (48-gon) seen edge-on: short lines across a cheek (cam_cheek_t long) whose
    position along `along` ('z' for a view from +x, 'x' for a view from above) is strictly inside the boss."""
    ct = P["cam_cheek_t"]; zc, xc, rb = P["cam_pivot_z"], P["cam_pivot_x"], 4.0
    lo, hi = (geo.uv((0, 0, zc - rb))[1], geo.uv((0, 0, zc + rb))[1]) if along == "z" else (geo.uv((xc - rb, 0, 0))[0], geo.uv((xc + rb, 0, 0))[0])
    lo, hi = min(lo, hi), max(lo, hi)

    def test(i, e):
        if type(e.Curve).__name__ != "Line" or len(e.Vertexes) != 2 or abs(e.Length - ct) > 0.02:
            return False
        p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
        k = 1 if along == "z" else 0
        a_, b_ = (p.y, q.y) if along == "z" else (p.x, q.x)
        return abs(a_ - b_) < 1e-3 and lo + 0.05 < a_ < hi - 0.05
    n = hide_edges(view, geo, test)
    say("  %s: %d cheek facet joints not drawn" % (view.Name, n))


def sheet8(doc, frame, feet, canopy):
    sheet = NAMES[8]
    C, B_ = fit_coupons()
    for nm in ("coupon_cam", "coupon_board", "coupon_pod"):
        record_mass(sheet, "mass of %s" % nm, C[nm], "coupons_v32.%s.mass_g" % nm, CV[nm]["mass_g"])
    record_mass(sheet, "mass of the snap coupon body", C["snap_body"], "checks_canopy.coupon.body_g", CC["coupon"]["body_g"])
    record_mass(sheet, "mass of the snap coupon diffuser strip", C["snap_diffuser"], "checks_canopy.coupon.diffuser_g", CC["coupon"]["diffuser_g"], tol=0.0006)
    record_mass(sheet, "mass of the snap coupon stub", C["snap_stub"], "checks_canopy.coupon.stub_g", CC["coupon"]["stub_g"])
    m_snap = CC["coupon"]["body_g"] + CC["coupon"]["diffuser_g"] + CC["coupon"]["stub_g"]
    masses = (CV["coupon_cam"]["mass_g"], CV["coupon_board"]["mass_g"], CV["coupon_pod"]["mass_g"], m_snap)
    page = new_page(doc, sheet, "A3", title_fields(8, "Fit coupons", "Masses %.2f, %.2f, %.2f, %.2f g" % masses, "2 : 1", "Detail drawing",
                                                   "PLA, FDM; 4: two colours" if P.get("status_light_fitted", True) else "PLA, FDM"))
    T_ = P["plate_t"]; ct, cw = P["cam_cheek_t"], P["cam_w"]; XP_, ZP_ = P["cam_pivot_x"], P["cam_pivot_z"]
    x0 = C["cam_x0"]; yc = cw / 2 + ct + 2.0
    # 1: camera cradle, side view from -y (principal), end view from +x on its left, top view under it
    oc = feature(doc, "CamCoupon", C["coupon_cam"])
    cside = add_view(doc, page, "CamSide", [oc], (0, -1, 0), (1, 0, 0), 2.0, 128, 240)
    cend = add_view(doc, page, "CamEnd", [oc], (1, 0, 0), (0, 1, 0), 2.0, 52, 240)
    ctop = add_view(doc, page, "CamTop", [oc], (0, 0, 1), (1, 0, 0), 2.0, 128, 187)
    # 2: board mount, plan and a section on the diagonal through two pilots and their ribs
    h = P["aio_pitch"] / 2
    ob = feature(doc, "BoardCoupon", C["coupon_board"])
    bplan = add_view(doc, page, "BoardPlan", [ob], (0, 0, 1), (1, 0, 0), 2.0, 266, 115)
    bsec = add_section(doc, page, "BoardSec", bplan, [ob], (0, -1, 0), (0.0, h, 2.0), (1, 0, 0), 2.0, 364, 115, "J", lw=0.4)
    # 3: motor pod, plan and a section through the two locating pins (pod disc and pins only)
    mx, my = MXY, MXY
    op_ = feature(doc, "PodCoupon", C["coupon_pod"])
    pplan = add_view(doc, page, "PodPlan", [op_], (0, 0, 1), (1, 0, 0), 5.0, 286, 229)
    disc = C["coupon_pod"].common(Part.makeCylinder(P["pod_d"] / 2, T_ + 1.0, V(mx, my, -1.0))).fuse(
        C["coupon_pod"].common(Part.makeCylinder(7.25, 3.0, V(mx, my, T_)))).removeSplitter()
    opd = feature(doc, "PodDisc8", disc)
    pdb = add_view(doc, page, "PodDiscTop8", [opd], (0, 0, 1), (1, 0, 0), 1.0, 286, 229); hide(pdb)
    import pod_locate as pl_
    pins = pl_.pin_xy(mx, my, math.radians(45.0), P)
    psec = add_section(doc, page, "PodSec8", pdb, [opd], (0, -1, 0), (mx, my, 0.8), (1, 0, 0), 5.0, 286, 163, "K", lw=0.5)
    ptwin = add_section(doc, page, "PodSec8Line", pplan, [op_], (0, -1, 0), (mx, my, 0.8), (1, 0, 0), 1.0, 286, 163, "K"); hide(ptwin)
    # 4: canopy snap, the canopy piece from +x, a section through the latch with the stub in place, and a detail
    osb = feature(doc, "SnapBody", C["snap_body"]); osd = feature(doc, "SnapStrip", C["snap_diffuser"]); ost = feature(doc, "SnapStub", C["snap_stub"])
    sside = add_view(doc, page, "SnapSide", [osb, osd], (1, 0, 0), (0, 1, 0), 2.0, 50, 108)
    ly = -P["latch_y"]
    sbase = add_view(doc, page, "SnapAllSide", [osb, osd, ost], (1, 0, 0), (0, 1, 0), 1.0, 50, 108); hide(sbase)
    ssec = add_section(doc, page, "SnapSec", sbase, [osb, osd, ost], (0, -1, 0), (0.0, ly, 12.0), (1, 0, 0), 2.0, 118, 108, "S", lw=0.4)
    stwin = add_section(doc, page, "SnapSecLine", sside, [osb, osd], (0, -1, 0), (0.0, ly, 12.0), (1, 0, 0), 1.0, 118, 108, "S"); hide(stwin)
    stwin.SectionLineStretch = 0.72
    views = [cside, cend, ctop, bplan, bsec, pplan, psec, sside, ssec]
    settle(doc, views + [pdb, ptwin, sbase, stwin])
    say("  fit coupon views settled")
    tidy_cheeks(cend, Geo(cend), "z"); tidy_cheeks(ctop, Geo(ctop), "x")
    tidy_plan(pplan, Geo(pplan), [(mx, my, 45.0)], cheeks=False, bands=False)
    xa1 = P["latch_arm_x1"]; zn0, zn1 = P["latch_nub_z0"], P["latch_nub_z1"]
    # detail T of section S-S: the window over the nub
    zc_ = (zn0 + zn1) / 2
    gss = Geo(ssec, [(wo_, ly, zs_) for wo_, zs_ in ((P["batt_w"] / 2 + P["canopy_clear"] + P["canopy_wall"], P["canopy_skirt_z"]),)])
    det = add_detail(doc, page, "SnapDetail", ssec, [osb, osd, ost], gss.uv((xa1 + 0.3, ly, zc_)), 2.4, 10.0, 186, 103, "T", lw=0.5)
    views.append(det)
    settle(doc, views)
    gss = Geo(ssec)

    # ---- 1: camera cradle
    gsd = Geo(cside)
    e_piv, cpv = gsd.circle(P["cam_pivot_d"], (XP_, -yc, ZP_), tol=0.05)
    if cpv:
        cside.makeCosmeticVertex(V(cpv[0], cpv[1], 0))
    hxt, hzt = P["cheek_tof_hole"]
    e_tof, ctf = gsd.circle(P["cam_pivot_d"], (hxt, -yc, hzt), tol=0.05)            # the front range bracket's hole
    if ctf:
        cside.makeCosmeticVertex(V(ctf[0], ctf[1], 0))
    ext_h = TechDraw.makeExtentDim(cside, [], 1)
    settle(doc, views)
    gsd = Geo(cside)
    vpv = gsd.vertex_at(*cpv, 0.01) if cpv else None
    vtf = gsd.vertex_at(*ctf, 0.01) if ctf else None
    vb = gsd.vertex((x0, -yc, 0.0))
    c = gsd.paper((hxt, -yc, (hzt + ZP_) / 2), 11.0, 0)
    add_dim(doc, page, sheet, "range bracket hole below the camera pivot", cside, "DistanceY", [vtf, vpv], c[0], c[1],
            "params.cam_pivot_z - params.cheek_tof_hole[1]", round(ZP_ - hzt, 4), "%.1f",
            ref_note="centre of the 2.3 hole in each cheek (front range bracket, M2 x 4) to the pivot centre")
    c0 = gsd.paper((XP_, -yc, ZP_))
    add_dim(doc, page, sheet, "camera pivot hole", cside, "Diameter", [e_piv], c0[0] + 16.0, c0[1] + 14.0, "params.cam_pivot_d", P["cam_pivot_d"], "⌀%.1f")
    c = gsd.paper((x0, -yc, ZP_ / 2), -8.0, 0)
    add_dim(doc, page, sheet, "camera pivot height", cside, "DistanceY", [vb, vpv], c[0], c[1], "params.cam_pivot_z", ZP_, "%.1f",
            ref_note="frame underside to the pivot hole centre")
    c = gsd.paper(((x0 + XP_) / 2, -yc, 0.0), 0, -8.0)
    add_dim(doc, page, sheet, "camera pivot from the coupon end", cside, "DistanceX", [vb, vpv], c[0], c[1],
            "params.cam_pivot_x - coupons_v32.py cam_x0", round(XP_ - x0, 4), "%.1f", ref_note="cut face of the coupon to the pivot centre")
    c = gsd.paper((x0 + 25.0, -yc, 10.0), 9.0, 0)
    extent(ext_h, sheet, "camera coupon height", cside, c[0], c[1], "coupons_v32.coupon_cam.bbox[2]", CV["coupon_cam"]["bbox"][2], "%.1f", 0.06,
           "vertical extent of the side view (TechDraw extent dimension)")
    ge_ = Geo(cend)
    c = ge_.paper((x0 + 25.0, 0.0, T_), 0, -8.0)
    add_dim(doc, page, sheet, "camera slot between the cheeks", cend, "DistanceX", [ge_.vertex((x0 + 25.0, -cw / 2, T_)), ge_.vertex((x0 + 25.0, cw / 2, T_))],
            c[0], c[1], "params.cam_w", cw, "%.1f", ref_note="between the inner cheek faces, at the plate top")
    c = ge_.paper((x0 + 25.0, -cw / 2 - ct, ZP_), -9.0, 0)
    add_dim(doc, page, sheet, "camera cheek thickness", cend, "DistanceX", [ge_.vertex((x0 + 25.0, -cw / 2 - ct, T_)), ge_.vertex((x0 + 25.0, -cw / 2, T_))],
            c[0], c[1] + 18.0, "params.cam_cheek_t", ct, "%.1f")
    c = ge_.paper((x0 + 25.0, -yc, T_ / 2), -8.0, 0)
    add_dim(doc, page, sheet, "camera coupon plate", cend, "DistanceY", [ge_.vertex((x0 + 25.0, -yc, 0.0)), ge_.vertex((x0 + 25.0, -yc, T_))],
            c[0], c[1], "params.plate_t", T_, "%.1f")
    gt_ = Geo(ctop)
    sx, sl, ss = P["strap_x"], P["strap_len"], P["strap_slot"]
    c = gt_.paper((sx + ss / 2, 1.5, 0.0), 6.0, 0)
    add_dim(doc, page, sheet, "strap slot width", ctop, "DistanceX", [gt_.vertex((sx - ss / 2, -sl / 2, T_)), gt_.vertex((sx + ss / 2, -sl / 2, T_))],
            c[0], c[1], "params.strap_slot", ss, "%.1f")
    c = gt_.paper((sx - ss / 2, 0.0, 0.0), -6.0, 0)
    add_dim(doc, page, sheet, "strap slot length", ctop, "DistanceY", [gt_.vertex((sx - ss / 2, -sl / 2, T_)), gt_.vertex((sx - ss / 2, sl / 2, T_))],
            c[0], c[1] + 4.0, "params.strap_len", sl, "%.1f")
    c = gt_.paper(((x0 + sx - ss / 2) / 2 - 1.0, -6.4, 0.0))
    add_dim(doc, page, sheet, "strap slot from the coupon end", ctop, "DistanceX", [gt_.vertex((x0, -yc, T_)), gt_.vertex((sx - ss / 2, -sl / 2, T_))],
            c[0], c[1], "params.strap_x - params.strap_slot / 2 - coupons_v32.py cam_x0", round(sx - ss / 2 - x0, 4), "%.1f")

    # ---- 2: board mount
    gb = Geo(bplan)
    cen = [centre_vertex(bplan, gb, P["pilot_d"], (sx_ * h, sy_ * h, T_ + P["standoff_h"])) for sx_, sy_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    e_pil, _ = gb.circle(P["pilot_d"], (h, h, 0), tol=0.05)
    e_std, _ = gb.circle(P["standoff_d"], (h, -h, 0), tol=0.05)
    settle(doc, views)
    gb = Geo(bplan)
    cvb = [gb.vertex_at(*c_, 0.01) if c_ else None for c_ in cen]
    hb_ = P["aio_pitch"] / 2 + P["standoff_d"] / 2 + 1.5
    c = gb.paper((0.0, -hb_, 0.0), 0, -7.0)
    add_dim(doc, page, sheet, "board pilot pattern, x", bplan, "DistanceX", [cvb[2], cvb[3]], c[0], c[1], "params.aio_pitch", P["aio_pitch"], "%.1f",
            ref_note="between pilot hole centres")
    c = gb.paper((-hb_, 0.0, 0.0), -7.0, 0)
    add_dim(doc, page, sheet, "board pilot pattern, y", bplan, "DistanceY", [cvb[2], cvb[1]], c[0], c[1], "params.aio_pitch", P["aio_pitch"], "%.1f",
            ref_note="between pilot hole centres")
    c0 = gb.paper((h, h, 0.0))
    add_dim(doc, page, sheet, "board pilot hole", bplan, "Diameter", [e_pil], c0[0] + 14.0, c0[1] + 10.0, "params.pilot_d", P["pilot_d"], "4x ⌀%.1f")
    c0 = gb.paper((h, -h, 0.0))
    add_dim(doc, page, sheet, "board standoff", bplan, "Diameter", [e_std], c0[0] + 15.0, c0[1] - 10.0, "params.standoff_d", P["standoff_d"], "4x ⌀%.1f")
    zst = T_ + P["standoff_h"]
    gj = Geo(bsec, [(h - P["pilot_d"] / 2, h, zst), (h + P["pilot_d"] / 2, h, zst), (-h - P["pilot_d"] / 2, h, zst), (-h + P["pilot_d"] / 2, h, zst)])
    c = gj.paper((h - P["standoff_d"] / 2, h, (T_ + zst) / 2), -6.0, 0)
    add_dim(doc, page, sheet, "board standoff height above the plate", bsec, "DistanceY",
            [gj.vertex((h - P["standoff_d"] / 2, h, T_)), gj.vertex((h - P["standoff_d"] / 2, h, zst))], c[0], c[1],
            "params.standoff_h", P["standoff_h"], "%.1f", ref_note="plate top to the standoff top, on the side towards the frame centre")
    c = gj.paper((-h - P["pilot_d"] / 2, h, zst / 2), 0, 0)
    add_dim(doc, page, sheet, "board pilot depth", bsec, "DistanceY", [gj.vertex((-h - P["pilot_d"] / 2, h, 0.6)), gj.vertex((-h - P["pilot_d"] / 2, h, zst))],
            c[0] - 12.0, c[1], "params.plate_t + params.standoff_h - 0.6", round(zst - 0.6, 4), "%.1f", ref_note="blind, 0.6 above the bed (frame.py)")

    # ---- 3: motor pod
    gpp = Geo(pplan)
    holes = [(mx + P["motor_pcd"] / 2 * math.cos(q), my + P["motor_pcd"] / 2 * math.sin(q)) for q in (math.radians(45.0) + math.pi / 4 + 2 * math.pi * k / 3 for k in range(3))]
    e_pod, _ = gpp.circle(P["pod_d"], (mx, my, 0), tol=0.05)
    e_bore, _ = gpp.circle(P["motor_bore_d"], (mx, my, 0), tol=0.05)
    e_hole, _ = gpp.circle(P["motor_hole_d"], (holes[1][0], holes[1][1], 0), tol=0.05)
    pr_ = max(pins, key=lambda q: q[0]); pl0 = min(pins, key=lambda q: q[0])            # right and left pin
    e_pin, cp0 = gpp.circle(P["motor_pin_d"], (pr_[0], pr_[1], 0), tol=0.05)
    _, cp1 = gpp.circle(P["motor_pin_d"], (pl0[0], pl0[1], 0), tol=0.05)
    for c_ in (cp0, cp1):
        if c_ is not None:
            pplan.makeCosmeticVertex(V(c_[0], c_[1], 0))
    pcd_circle(pplan, gpp, (mx, my, 0), P["motor_pcd"])
    pcd_circle(pplan, gpp, (mx, my, 0), P["motor_m2_spacing"])
    ray(pplan, gpp, (mx, my, 0), (holes[0][0] + 0.9 * (holes[0][0] - mx) / 3.3, holes[0][1] + 0.9 * (holes[0][1] - my) / 3.3, 0))
    ray(pplan, gpp, (mx, my, 0), (pl0[0] + 1.6 * (pl0[0] - mx) / 4.5, pl0[1] + 1.6 * (pl0[1] - my) / 4.5, 0))
    settle(doc, views)
    gpp = Geo(pplan)
    n = len(gpp.edges)
    e_pcd, e_pinc, e_r0, e_rp = ("Edge%d" % i for i in range(n - 4, n))
    c0 = gpp.paper((mx, my, 0)); at = lambda dx, dy: (c0[0] + dx, c0[1] + dy)
    add_dim(doc, page, sheet, "pod coupon: pod diameter", pplan, "Diameter", [e_pod], *at(-46.0, -30.0), "params.pod_d", P["pod_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pod coupon: bore", pplan, "Diameter", [e_bore], *at(8.0, -46.0), "params.motor_bore_d", P["motor_bore_d"], "⌀%.1f")
    add_dim(doc, page, sheet, "pod coupon: screw holes", pplan, "Diameter", [e_hole], *at(-24.0, -40.0), "params.motor_hole_d", P["motor_hole_d"], "3x ⌀%.1f")
    add_dim(doc, page, sheet, "pod coupon: screw hole circle", pplan, "Diameter", [e_pcd], *at(32.0, -30.0), "params.motor_pcd", P["motor_pcd"], "⌀%.1f",
            ref_note="cosmetic circle through the three hole centres")
    add_dim(doc, page, sheet, "pod coupon: locating pins", pplan, "Diameter", [e_pin], *at(40.0, 12.0), "params.motor_pin_d", P["motor_pin_d"], "2x ⌀%.1f")
    add_dim(doc, page, sheet, "pod coupon: pin spacing", pplan, "Diameter", [e_pinc], *at(30.0, 36.0), "params.motor_m2_spacing", P["motor_m2_spacing"],
            "⌀%.1f", ref_note="cosmetic circle through the two pin centres")
    add_dim(doc, page, sheet, "pod coupon: pin axis from the first screw hole", pplan, "Angle", [e_r0, e_rp], *at(-12.0, 19.0),
            "params.motor_m2_phase_deg", P["motor_m2_phase_deg"], "%.0f")
    for r_ in RECORD:
        o_ = r_.get("obj")
        if o_ is not None and r_["sheet"] == sheet and o_.Type == "Diameter" and GUI:
            o_.ViewObject.RenderingExtent = "Minimal"; o_.ViewObject.StandardAndStyle = "ISO Referencing"
    rpin = P["motor_pin_d"] / 2
    gk = Geo(psec, [(pins[0][0] - rpin, my, T_ + P["motor_pin_h"]), (pins[0][0] + rpin, my, T_ + P["motor_pin_h"])])
    lft = min(pins, key=lambda q: q[0])
    c = gk.paper((lft[0] - rpin, my, T_ + P["motor_pin_h"] / 2), -10.0, 0)
    add_dim(doc, page, sheet, "pod coupon: pin height", psec, "DistanceY", [gk.vertex((lft[0] - rpin, my, T_)), gk.vertex((lft[0] - rpin, my, T_ + P["motor_pin_h"]))],
            c[0], c[1], "params.motor_pin_h", P["motor_pin_h"], "%.1f")
    c = gk.paper((mx - P["pod_d"] / 2, my, T_ / 2), -9.0, 0)
    add_dim(doc, page, sheet, "pod coupon: pod thickness", psec, "DistanceY", [gk.vertex((mx - P["pod_d"] / 2, my, 0.0)), gk.vertex((mx - P["pod_d"] / 2, my, T_))],
            c[0] - 6.0, c[1], "params.plate_t", T_, "%.1f")

    # ---- 4: canopy snap
    tw = P["canopy_wall"]; wi = P["batt_w"] / 2 + P["canopy_clear"]; wo = wi + tw; zs = P["canopy_skirt_z"]
    ww, z0w, z1w = P["latch_win_w"] / 2, P["latch_win_z0"], P["latch_win_z1"]
    ys0, ys1 = ly - P["latch_tab_w"] / 2, ly + P["latch_tab_w"] / 2
    sw = P["latch_slit_w"]
    gsn = Geo(sside, [(wo, ly - ww, z0w), (wo, ly + ww, z1w), (wo, ys0, zs), (wo, ys1, zs)])
    c = gsn.paper((wo, ly + ww, z1w + 1.2), 7.0, 0)
    add_dim(doc, page, sheet, "snap window width", sside, "DistanceX", [gsn.vertex((wo, ly - ww, z1w)), gsn.vertex((wo, ly + ww, z1w))],
            c[0], c[1], "params.latch_win_w", P["latch_win_w"], "%.1f", ref_note="placed on the tab, above the window")
    c = gsn.paper((wo, ly, zs), 0, -8.0)
    add_dim(doc, page, sheet, "snap tab width", sside, "DistanceX", [gsn.vertex((wo, ys0, zs)), gsn.vertex((wo, ys1, zs))],
            c[0], c[1], "params.latch_tab_w", P["latch_tab_w"], "%.1f", ref_note="between the inner edges of the two slits, at the skirt")
    c = gsn.paper((wo, ys1 + sw / 2, zs), 0, -15.0)
    add_dim(doc, page, sheet, "snap slit width", sside, "DistanceX", [gsn.vertex((wo, ys1, zs)), gsn.vertex((wo, ys1 + sw, zs))],
            c[0] + 9.0, c[1], "params.latch_slit_w", sw, "%.1f")
    arc_c = None
    for i, e in enumerate(gsn.edges):
        cu = e.Curve
        if type(cu).__name__ == "Circle" and abs(cu.Radius - (sw / 2 + 0.15)) < 0.01:
            x_, y_ = gsn.uv((wo, ys1 + sw / 2, P["latch_slit_top"]))
            if math.hypot(cu.Center.x - x_, cu.Center.y - y_) < 0.05:
                arc_c = (cu.Center.x, cu.Center.y)
    if arc_c:
        sside.makeCosmeticVertex(V(arc_c[0], arc_c[1], 0))
    settle(doc, views)
    gsn = Geo(sside, [(wo, ly - ww, z0w), (wo, ly + ww, z1w), (wo, ys0, zs), (wo, ys1, zs)])
    c = gsn.paper((wo, ys1 + sw, (zs + P["latch_slit_top"]) / 2), 15.0, 0)
    add_dim(doc, page, sheet, "snap slit top above the skirt", sside, "DistanceY",
            [gsn.vertex((wo, ys1 + sw, zs)), gsn.vertex_at(*arc_c, 0.01) if arc_c else None], c[0], c[1],
            "params.latch_slit_top - params.canopy_skirt_z", round(P["latch_slit_top"] - zs, 4), "%.1f", ref_note="skirt to the centre of the slit's round end")
    gse = Geo(ssec, [(wo, ly, zs), (wi, ly, zs)])
    c = gse.paper((wo, ly, zs / 2), 10.0, 0)
    add_dim(doc, page, sheet, "snap stub: skirt above the base underside", ssec, "DistanceY",
            [gse.vertex((P["latch_arm_x1"] + 3.0, ly - 6.0 + 6.0, 0.0)) or gse.vertex((P["latch_arm_x1"] + 3.0, ly, 0.0)), gse.vertex((wo, ly, zs))],
            c[0], c[1], "params.canopy_skirt_z", zs, "%.1f")
    gd = Geo(det, [(wo, ly, z0w), (wo, ly, z1w), (wi, ly, z0w)])
    c = gd.paper((P["latch_arm_x1"] + P["latch_nub_proud"] / 2, ly, zn1), 0, 9.0)
    add_dim(doc, page, sheet, "snap nub proud of the arm", det, "DistanceX",
            [gd.vertex((P["latch_arm_x1"], ly, zn1)), gd.vertex((P["latch_arm_x1"] + P["latch_nub_proud"], ly, zn0 + P["latch_nub_flat"]))],
            c[0], c[1] + 4.0, "params.latch_nub_proud", P["latch_nub_proud"], "%.1f")
    c = gd.paper((wo, ly, (z0w + z1w) / 2), 17.0, 0)
    add_dim(doc, page, sheet, "snap window height", det, "DistanceY", [gd.vertex((wo, ly, z0w)), gd.vertex((wo, ly, z1w))],
            c[0], c[1], "params.latch_win_z1 - params.latch_win_z0", round(z1w - z0w, 4), "%.1f", ref_note="in the cut through the window centre")
    c = gd.paper((wo, ly, (z0w + zn0) / 2), 9.0, 0)
    add_dim(doc, page, sheet, "snap window bottom below the nub", det, "DistanceY",
            [gd.vertex((wo, ly, z0w)), gd.vertex((P["latch_arm_x1"] + P["latch_nub_proud"], ly, zn0))], c[0], c[1],
            "checks_canopy.latch.margin_under_nub_mm", CC["latch"]["margin_under_nub_mm"], "%.1f")

    # ---- labels and notes
    note(doc, page, "T1", ["1   CAMERA CRADLE   2 : 1"], 100.0, 281.0, bold=True)
    note(doc, page, "T2", ["2   BOARD MOUNT   2 : 1"], 364.0, 139.0, bold=True)
    note(doc, page, "T3", ["3   MOTOR POD   5 : 1"], 286.0, 282.0, bold=True)
    note(doc, page, "T4", ["4   CANOPY SNAP   2 : 1"], 100.0, 148.0, bold=True)
    note(doc, page, "T_J", ["SECTION J-J"], num(bsec.X), 96.0)
    note(doc, page, "T_K", ["SECTION K-K"], 358.0, 163.0)
    note(doc, page, "T_S", ["SECTION S-S"], num(ssec.X), 68.0)
    note(doc, page, "T_T", ["DETAIL T   10 : 1"], num(det.X), 72.0)
    notes(doc, page, "Notes8", ["Dimensions in mm, nominal CAD sizes. First angle projection.",
                                "Coupons 1 to 3 are cut from the frame; 4 is a canopy piece and the frame's",
                                "+latch arm on a base. Print as the frame and canopy, PLATE_3.",
                                ("4: ridge strip natural PLA; " if P.get("status_light_fitted", True) else "4: one colour (no status light); ") +
                                "tie bars 0.4 high across the skirt",
                                "+openings, cut off after printing. Pass: 50 snap cycles, no crack."], 110, 36, size=3.0)
    return page, views + [pdb, ptwin, sbase, stwin]


# ---------------------------------------------------------------- 9, 10: frameless line views for the report body
def wiring_ghosts():
    """XT30 pair with its inline fuse, both cell leads, the bulk capacitor and the antennas, from the builders the frame
    and canopy checks use (pod_locate.py), and the camera cable and the MaixCAM and range-sensor leads (onboard_parts.py).
    No video transmitter antenna on the Matrix 1S 4IN1 (aio_vtx false)."""
    import pod_locate as pl_
    out = {"xt30": pl_.xt30(P), "cap": pl_.bulk_cap(P)}
    for k, pts in pl_.lead_paths(P).items():
        out["lead_" + k] = pl_.rod_path(pts, P["cell_lead_d"] / 2)
    out["elrs"] = pl_.elrs_ghost(P)[0]
    vtx = pl_.vtx_ghost(P)[0]
    if vtx is not None:
        out["vtx"] = vtx
    xb = CVI["board_x"]
    out["ffc"] = ob.ffc_route(xb)[1]
    out["maixcam_leads"] = ob.maixcam_wires(xb)[1]
    out["range_leads"] = ob.tof_front_wires()[1]
    return out


def tidy_cheek_joints(view, geo):
    """Hide the joints across the camera cheek bosses (48-gon facets, frame.py cheek()) in any view direction."""
    ct, cw, rb = P["cam_cheek_t"], P["cam_w"], 4.0
    segs = []
    for y0 in (cw / 2, -cw / 2 - ct):
        for k in range(48):
            q = 2 * math.pi * k / 48
            x, z = P["cam_pivot_x"] + rb * math.cos(q), P["cam_pivot_z"] + rb * math.sin(q)
            segs.append((geo.uv((x, y0, z)), geo.uv((x, y0 + ct, z))))
    n = hide_edges(view, geo, lambda i, e: any(all(near_seg(p_, a_, b_, 0.02) for p_ in edge_pts(e)) for a_, b_ in segs)
                   and e.Length > 0.2 * ct)
    say("  %s: %d cheek joints not drawn" % (view.Name, n))


def line_view(doc, name, direction, frame, feet, canopy, coarse, margin=3.0):
    """The assembled aircraft (frame, feet, canopy, bought-part envelopes, leads and antennas) as one line view on a page
    cut to the view: no frame, no title block, no text; hidden lines off. The hidden line removal runs once: the page
    size, position and the hidden facet joints are set after it without another recompute (main() skips its settle)."""
    page = new_page(doc, name, None, None, template=blank_template(420.0, 420.0))
    E = envelopes(); W = wiring_ghosts()
    src = [("Frame", Part.makeCompound([frame] + feet)), ("Canopy", canopy), ("Board", E["board"]), ("Cell", E["cell"]),
           ("Flow", E["flow"]), ("Xiao", E["xiao"]), ("Camera", E["cam"]), ("Adapter", E["adapter"]), ("Tray", E["tray"]),
           ("Maixcam", E["maixcam"]), ("Range", Part.makeCompound([E["tof"], E["tof_bracket"]])),
           ("Motors", Part.makeCompound(E["motors"])),
           ("Props", Part.makeCompound(E["props"]))] + [(k.capitalize().replace("_", ""), v) for k, v in sorted(W.items())]
    objs = [feature(doc, "L" + n_, s_) for n_, s_ in src]
    v = add_view(doc, page, "Line", objs, direction, (1 / S2, 1 / S2, 0.0), 1.0, 210, 210, lw=0.3)
    # coarse = polygonal hidden-line removal: from above, the exact one breaks the silhouette of the faceted lip noses
    # into dots; from below the lip noses are hidden and the exact one is clean and quicker
    v.CoarseView = coarse
    settle(doc, [v])
    say("  %s: %d edges" % (name, n_edges(v)))
    x0, y0, x1, y1 = paper_box(v)
    w, h = x1 - x0 + 2 * margin, y1 - y0 + 2 * margin
    page.Template.Template = blank_template(round(w, 1), round(h, 1))
    page.Template.recompute()
    v.X = num(v.X) - x0 + margin; v.Y = num(v.Y) - y0 + margin
    g_ = Geo(v)
    tidy_side(v, g_, MOTORS)
    tidy_cheek_joints(v, g_)
    say("  %s: page %.1f x %.1f mm" % (name, w, h))
    return page, []


def sheet9(doc, frame, feet, canopy):
    return line_view(doc, NAMES[9], (1.0, -1.0, 1.0), frame, feet, canopy, coarse=True)


def sheet10(doc, frame, feet, canopy):
    return line_view(doc, NAMES[10], (1.0, -1.0, -1.0), frame, feet, canopy, coarse=False)

# ---------------------------------------------------------------- sheet 11: MaixCAM tray and GC4653 camera adapter
def sheet11(doc, frame, feet, canopy):
    sheet = NAMES[11]
    xb = CVI["board_x"]
    tray, adp = ob.fin_tray(xb), ob.cam_adapter()
    m_t = record_mass(sheet, "mass of the MaixCAM tray", tray, "checks_vision.mass_g.vision_tray", CVI["mass_g"]["vision_tray"])
    m_a = record_mass(sheet, "mass of the camera adapter", adp, "checks_vision.mass_g.vision_cam_adapter", CVI["mass_g"]["vision_cam_adapter"])
    page = new_page(doc, sheet, "A3", title_fields(11, "MaixCAM tray, camera adapter", "Masses %.2f g (tray), %.2f g (adapter)" % (m_t, m_a),
                    "2 : 1", "Detail drawing"))
    BB = CVI["bbox_in_place_mm (x, y, z; frame axes, camera at 0 deg)"]
    T_ = P["plate_t"]; M_ = P["maixcam"]; MW_, MH_ = M_["pcb"][0], M_["pcb"][1]
    x0, x1 = ob.tray_x_range(xb); FM, CL = ob.FRAME_M, ob.SLOT_CL
    z_top = ob.MZ0 + MH_ + FM; z_rail = ob.MZ0 + MH_; yb1 = ob.MY + ob.MT / 2
    wx0, wx1 = xb - MW_ / 2 + 4.0, xb + MW_ / 2 - 4.0; wz0, wz1 = ob.MZ0 + 5.0, ob.MZ0 + MH_ - 5.0
    ot = feature(doc, "Tray", tray); oa = feature(doc, "Adapter", adp)
    # tray: from +y (component side, the aircraft's rear to the right), from above under it, from +x on its right
    tface = add_view(doc, page, "TrayFace", [ot], (0, 1, 0), (-1, 0, 0), 2.0, 82, 196)
    ttop = add_view(doc, page, "TrayTop", [ot], (0, 0, 1), (-1, 0, 0), 2.0, 82, 116)
    tside = add_view(doc, page, "TraySide", [ot], (1, 0, 0), (0, 1, 0), 2.0, 160, 196)
    # adapter: from -y (bars and pivot), from +x (the camera face) on its left, from above under it
    aside = add_view(doc, page, "AdapterSide", [oa], (0, -1, 0), (1, 0, 0), 2.0, 300, 200)
    afront = add_view(doc, page, "AdapterFront", [oa], (1, 0, 0), (0, 1, 0), 2.0, 236, 200)
    atop = add_view(doc, page, "AdapterTop", [oa], (0, 0, 1), (1, 0, 0), 2.0, 300, 112)
    views = [tface, ttop, tside, aside, afront, atop]
    settle(doc, views)
    gt = Geo(ttop)
    bosses = [centre_vertex(ttop, gt, 2 * ob.BOSS_R, (hx, hy, ob.BOSS_TOP)) for hx, hy in P["vision_tray_hole_xy"]]
    e_boss, _ = gt.circle(2 * ob.BOSS_R, (P["vision_tray_hole_xy"][0][0], P["vision_tray_hole_xy"][0][1], ob.BOSS_TOP), tol=0.05)
    ga = Geo(aside)
    e_piv, cpv = ga.circle(1.6, (P["cam_pivot_x"], -ob.BAR_Y1, P["cam_pivot_z"]), tol=0.05)
    if cpv:
        aside.makeCosmeticVertex(V(cpv[0], cpv[1], 0))
    ex_th = TechDraw.makeExtentDim(tface, [], 1); ex_tw = TechDraw.makeExtentDim(tface, [], 0)
    ex_ah = TechDraw.makeExtentDim(aside, [], 1); ex_aw = TechDraw.makeExtentDim(aside, [], 0)
    settle(doc, views)

    # ---- tray, view from +y
    gf = Geo(tface)
    c = gf.paper((x0, 0.0, z_top / 2), 12.0, 0)
    extent(ex_th, sheet, "tray overall height", tface, c[0], c[1], "checks_vision.bbox_in_place_mm.vision_tray[2]", BB["vision_tray"][2], "%.1f", 0.05,
           "vertical extent of the view (TechDraw extent dimension): tongue top to the fin top")
    c = gf.paper(((x0 + x1) / 2, 0.0, z_top), 0, 9.0)
    extent(ex_tw, sheet, "tray overall length", tface, c[0], c[1], "checks_vision.bbox_in_place_mm.vision_tray[0]", BB["vision_tray"][0], "%.1f", 0.05,
           "horizontal extent of the view (TechDraw extent dimension)")
    c = gf.paper(((wx0 + wx1) / 2, 0.0, wz1), 0, 6.0)
    add_dim(doc, page, sheet, "tray cooling window, width", tface, "DistanceX", [gf.vertex((wx0, ob.FIN_Y1, wz0)), gf.vertex((wx1, ob.FIN_Y1, wz0))],
            c[0], c[1], "maixcam.pcb[0] - 8", round(MW_ - 8.0, 4), "%.1f")
    c = gf.paper((x1, 0.0, (wz0 + wz1) / 2), -10.0, 0)
    add_dim(doc, page, sheet, "tray cooling window, height", tface, "DistanceY", [gf.vertex((wx1, ob.FIN_Y1, wz0)), gf.vertex((wx1, ob.FIN_Y1, wz1))],
            c[0], c[1], "maixcam.pcb[1] - 10", round(MH_ - 10.0, 4), "%.1f")

    # ---- tray, view from above
    gt = Geo(ttop)
    c = gt.paper(((x0 + x1) / 2, ob.PAD_Y, 0.0), 0, -9.0)
    add_dim(doc, page, sheet, "board slot between the rails", ttop, "DistanceX",
            [gt.vertex((x0 + FM, yb1 + 0.1, z_rail)), gt.vertex((x1 - FM, yb1 + 0.1, z_rail))], c[0], c[1],
            "maixcam.pcb[0] + 2 x maixcam.slot_clear", round(MW_ + 2 * CL, 4), "%.2f", ref_note="between the rails' inner faces, under the lips")
    c = gt.paper((x1 - FM - 0.6, ob.PAD_Y, 0.0), 0, -18.0)
    add_dim(doc, page, sheet, "rail lip", ttop, "DistanceX", [gt.vertex((x1 - FM - 1.0 - CL, yb1 + 0.1, z_rail)), gt.vertex((x1 - FM, yb1 + 0.1, z_rail))],
            c[0] - 16.0, c[1], "1.0 + maixcam.slot_clear", round(1.0 + CL, 4), "%.2f", ref_note="1.0 over the board's edge")
    c = gt.paper((x0, (ob.FIN_Y0 + ob.FIN_Y1) / 2, 0.0), 8.0, 0)
    add_dim(doc, page, sheet, "fin thickness", ttop, "DistanceY", [gt.vertex((x0, ob.FIN_Y0, z_top)), gt.vertex((x0, ob.FIN_Y1, z_top))],
            c[0], c[1], "onboard_parts.FIN_T", ob.FIN_T, "%.1f")
    vb = [gt.vertex_at(*c_, 0.01) if c_ else None for c_ in bosses]
    c = gt.paper((ob.PAD_X1, 0.0, 0.0), -10.0, 0)
    add_dim(doc, page, sheet, "tray screw bosses, y", ttop, "DistanceY", [vb[1], vb[0]], c[0], c[1], "params.vision_tray_hole_xy (y spacing)",
            round(abs(P["vision_tray_hole_xy"][0][1] - P["vision_tray_hole_xy"][1][1]), 4), "%.1f", ref_note="on the frame's tray holes")
    c0 = gt.paper((P["vision_tray_hole_xy"][0][0], P["vision_tray_hole_xy"][0][1], 0.0))
    d_ = add_dim(doc, page, sheet, "tray screw boss", ttop, "Diameter", [e_boss], c0[0] - 18.0, c0[1] - 4.0, "onboard_parts.BOSS_R x 2", 2 * ob.BOSS_R, "2x ⌀%.1f")
    c = gt.paper(((ob.PAD_X0 + ob.PAD_X1) / 2, -ob.PAD_Y, 0.0), 0, 8.0)
    add_dim(doc, page, sheet, "base pad length", ttop, "DistanceX", [gt.vertex((ob.PAD_X0, -ob.PAD_Y, ob.Z_PAD1)), gt.vertex((ob.PAD_X1, -ob.PAD_Y, ob.Z_PAD1))],
            c[0], c[1], "rear_tongue length - 1.0", round(abs(P["rear_tongue"]["x1"] - P["rear_tongue"]["x0"]) - 1.0, 4), "%.1f")
    c = gt.paper((ob.PAD_X0, 0.0, 0.0), 26.0, 0)
    add_dim(doc, page, sheet, "base pad width", ttop, "DistanceY", [gt.vertex((ob.PAD_X0, -ob.PAD_Y, ob.Z_PAD1)), gt.vertex((ob.PAD_X0, ob.PAD_Y, ob.Z_PAD1))],
            c[0], c[1], "rear_tongue.w - 1.0", round(P["rear_tongue"]["w"] - 1.0, 4), "%.1f")

    # ---- tray, view from +x
    gs = Geo(tside)
    hy = P["vision_tray_hole_xy"][0][1]
    c = gs.paper((x1, hy + ob.BOSS_R, (T_ + ob.BOSS_TOP) / 2), 8.0, 0)
    add_dim(doc, page, sheet, "tray screw boss top above the tongue", tside, "DistanceY",
            [gs.vertex((x1, ob.PAD_Y, T_)), gs.vertex((x1, hy + ob.BOSS_R, ob.BOSS_TOP))], c[0], c[1],
            "onboard_parts.BOSS_TOP - params.plate_t", round(ob.BOSS_TOP - T_, 4), "%.1f",
            ref_note="pilot blind 0.4 under the top: an M1.4 x 5 from under the tongue engages 3.4")

    # ---- adapter, view from -y
    ga = Geo(aside)
    vpv = ga.vertex_at(*cpv, 0.01) if cpv else None
    vtb = ga.vertex((ob.AD_X0, -ob.BAR_Y1, ob.AD_Z1))
    c0 = ga.paper((P["cam_pivot_x"], 0.0, P["cam_pivot_z"]))
    add_dim(doc, page, sheet, "adapter pivot pilot", aside, "Diameter", [e_piv], c0[0] - 16.0, c0[1] + 12.0, "onboard_parts adapter pilot (M2)", 1.6, "2x ⌀%.1f")
    c = ga.paper(((P["cam_pivot_x"] + ob.AD_X0) / 2, 0.0, ob.AD_Z1), 0, 8.0)
    add_dim(doc, page, sheet, "pivot axis to the plate's back face", aside, "DistanceX", [vpv, vtb], c[0], c[1],
            "gc4653.pcb_back_x - tape_t - 1.6 - params.cam_pivot_x", round(ob.AD_X0 - P["cam_pivot_x"], 4), "%.1f")
    c = ga.paper((ob.AD_X1, 0.0, (P["cam_pivot_z"] + ob.AD_Z1) / 2), 18.0, 0)
    add_dim(doc, page, sheet, "plate top above the pivot axis", aside, "DistanceY", [vpv, vtb], c[0], c[1],
            "gc4653.axis_z + pcb[1] / 2 + 1.0 - params.cam_pivot_z", round(ob.AD_Z1 - P["cam_pivot_z"], 4), "%.1f")
    c = ga.paper((ob.AD_X1, 0.0, P["cam_pivot_z"] - 3.5), 0, -8.0)
    extent(ex_aw, sheet, "adapter overall depth", aside, c[0], c[1], "checks_vision.bbox_in_place_mm.vision_cam_adapter[0]",
           BB["vision_cam_adapter"][0], "%.1f", 0.05, "horizontal extent of the view (TechDraw extent dimension)")
    c = ga.paper((ob.AD_X1, 0.0, (ob.BAR_Z0 + ob.AD_Z1) / 2), 30.0, 0)
    extent(ex_ah, sheet, "adapter overall height", aside, c[0], c[1], "checks_vision.bbox_in_place_mm.vision_cam_adapter[2]",
           BB["vision_cam_adapter"][2], "%.1f", 0.05, "vertical extent of the view (TechDraw extent dimension)")

    # ---- adapter, view from +x
    gfa = Geo(afront)
    win = 11.0
    c = gfa.paper((ob.AD_X1, 0.0, ob.AD_Z1), 0, 8.0)
    add_dim(doc, page, sheet, "adapter plate width", afront, "DistanceX", [gfa.vertex((ob.AD_X1, -ob.AD_Y, ob.AD_Z1)), gfa.vertex((ob.AD_X1, ob.AD_Y, ob.AD_Z1))],
            c[0], c[1], "gc4653.pcb[0] + 2.0", round(2 * ob.AD_Y, 4), "%.1f")
    c = gfa.paper((ob.AD_X1, -ob.AD_Y, ob.ZL), -8.0, 0)
    add_dim(doc, page, sheet, "adapter plate height", afront, "DistanceY", [gfa.vertex((ob.AD_X1, -ob.AD_Y, ob.AD_Z0)), gfa.vertex((ob.AD_X1, -ob.AD_Y, ob.AD_Z1))],
            c[0], c[1], "gc4653.pcb[1] + 2.0", round(ob.AD_Z1 - ob.AD_Z0, 4), "%.1f")
    c = gfa.paper((ob.AD_X1, 0.0, ob.ZL + win / 2), 0, 3.6)
    add_dim(doc, page, sheet, "adapter window", afront, "DistanceX", [gfa.vertex((ob.AD_X1, -win / 2, ob.ZL + win / 2)), gfa.vertex((ob.AD_X1, win / 2, ob.ZL + win / 2))],
            c[0], c[1], "onboard_parts BACK_PARTS[0] + 1.0", win, "%.1f", ref_note="square, for the parts on the camera board's back")

    # ---- adapter, view from above
    gta = Geo(atop)
    c = gta.paper((ob.AD_X0, 0.0, 0.0), -12.0, 0)
    add_dim(doc, page, sheet, "across the bars", atop, "DistanceY", [gta.vertex((ob.AD_X0, -ob.BAR_Y1, ob.AD_Z1)), gta.vertex((ob.AD_X0, ob.BAR_Y1, ob.AD_Z1))],
            c[0], c[1], "params.cam_body_w", P["cam_body_w"], "%.2f", ref_note="outer faces 0.2 inside the camera cheeks")
    c = gta.paper((ob.BAR_X0, ob.BAR_Y1, 0.0), -8.0, 6.0)
    add_dim(doc, page, sheet, "bar thickness", atop, "DistanceY", [gta.vertex((ob.AD_X0, ob.BAR_Y0, ob.AD_Z1)), gta.vertex((ob.AD_X0, ob.BAR_Y1, ob.AD_Z1))],
            c[0], c[1], "onboard_parts.BAR_T", ob.BAR_T, "%.1f")
    for r_ in RECORD:
        o_ = r_.get("obj")
        if o_ is not None and r_["sheet"] == sheet and o_.Type == "Diameter" and GUI:
            o_.ViewObject.RenderingExtent = "Minimal"; o_.ViewObject.StandardAndStyle = "ISO Referencing"

    pb = paper_box(tface); pt = paper_box(ttop); ps = paper_box(tside)
    note(doc, page, "T11a", ["MAIXCAM TRAY, VIEW FROM +Y   2 : 1"], 82, pb[3] + 16.0, bold=True)
    note(doc, page, "T11b", ["VIEW FROM ABOVE"], 92, pt[1] - 30.0)
    note(doc, page, "T11c", ["VIEW FROM +X"], 160, ps[1] - 8.0)
    pa = paper_box(aside); pf_ = paper_box(afront); pq = paper_box(atop)
    note(doc, page, "T11d", ["CAMERA ADAPTER   2 : 1"], 268, max(pa[3], pf_[3]) + 18.0, bold=True)
    note(doc, page, "T11e", ["VIEW FROM -Y"], 300, pa[1] - 17.0)
    note(doc, page, "T11f", ["VIEW FROM +X"], 236, pf_[1] - 8.0)
    note(doc, page, "T11g", ["VIEW FROM ABOVE"], 300, pq[1] - 10.0)
    notes(doc, page, "Notes11", ["Dimensions in mm, nominal CAD sizes. First angle",
                                 "+projection; frame axes (x forward, z up from the",
                                 "+frame underside), camera at 0 deg.",
                                 "Tray: print base down, 3 mm brim, no supports",
                                 "+(PLATE_4). Two M1.4 x 5 up through the rear",
                                 "+tongue into the bosses. The MaixCAM Lite slides",
                                 "+down the rails",
                                 "+onto the two ledges; Kapton tape over its top edge.",
                                 "Adapter: print plate face down, bars up (PLATE_4).",
                                 "+Two M2 x 5 through the camera cheeks into the",
                                 "+pilots on the pivot; the GC4653 board on one layer",
                                 "+of foam tape on the plate's flat face.",
                                 "Board outlines are estimates (no vendor drawing):",
                                 "+measure on arrival."], 172, 62, size=3.0)
    return page, views


# ---------------------------------------------------------------- sheet 12: front and rear range brackets
def sheet12(doc, frame, feet, canopy):
    sheet = NAMES[12]
    xb = CVI["board_x"]
    brf, brr = ob.tof_front_bracket(), ob.tof_rear_bracket(xb)
    m_f = record_mass(sheet, "mass of the front range bracket", brf, "checks_tof.front.bracket_mass_g", CT["front"]["bracket_mass_g"], tol=0.002)
    m_r = record_mass(sheet, "mass of the rear range bracket", brr, "checks_tof.rear.bracket_mass_g", CT["rear"]["bracket_mass_g"], tol=0.002)
    page = new_page(doc, sheet, "A3", title_fields(12, "Range sensor brackets", "Masses %.2f g (front), %.2f g (rear)" % (m_f, m_r),
                    "3 : 1", "Detail drawing"))
    BB = CT["bbox_in_place_mm (x, y, z; frame axes)"]
    F_ = P["tof_front"]; R_ = P["tof_rear"]; hx, hz = P["cheek_tof_hole"]
    yl = ob.FW / 2 + 0.1; zl = ob.F_ZC - ob.FH / 2 - 0.1
    of = feature(doc, "FrontBracket", brf); orr = feature(doc, "RearBracket", brr)
    fface = add_view(doc, page, "FrontFace", [of], (1, 0, 0), (0, 1, 0), 3.0, 86, 196)
    fside = add_view(doc, page, "FrontSide", [of], (0, -1, 0), (1, 0, 0), 3.0, 172, 196)
    ftop = add_view(doc, page, "FrontTop", [of], (0, 0, 1), (0, 1, 0), 3.0, 86, 104)
    rface = add_view(doc, page, "RearFace", [orr], (-1, 0, 0), (0, -1, 0), 3.0, 330, 196)
    rside = add_view(doc, page, "RearSide", [orr], (0, -1, 0), (1, 0, 0), 3.0, 252, 196)
    views = [fface, fside, ftop, rface, rside]
    settle(doc, views)
    gs = Geo(fside)
    e_fp, cfp = gs.circle(1.6, (hx, -ob.ARM_Y1, hz), tol=0.05)
    if cfp:
        fside.makeCosmeticVertex(V(cfp[0], cfp[1], 0))
    x_rear, xf = ob.tof_rear_geom(xb)
    z0r, z1r = ob.R_ZC - ob.RH / 2 - 0.1 - ob.LIP_T, ob.R_ZC + ob.RH / 2
    gr = Geo(rside)
    e_rh, crh = gr.circle(2.3, (x_rear + 3.0, ob.FIN_Y0 - 1.6, ob.MZ0 + 3.0), tol=0.05)
    if crh:
        rside.makeCosmeticVertex(V(crh[0], crh[1], 0))
    ex_fw = TechDraw.makeExtentDim(fface, [], 0); ex_fh = TechDraw.makeExtentDim(fface, [], 1)
    ex_rw = TechDraw.makeExtentDim(rface, [], 0); ex_rh = TechDraw.makeExtentDim(rface, [], 1)
    settle(doc, views)

    # ---- front bracket, view from +x
    gf = Geo(fface)
    c = gf.paper((ob.F_X1, 0.0, ob.F_Z0), 0, -22.0)
    extent(ex_fw, sheet, "front bracket overall width", fface, c[0], c[1], "checks_tof.bbox_in_place_mm.tof_front_bracket[1]",
           BB["tof_front_bracket"][1], "%.1f", 0.05, "horizontal extent of the view (TechDraw extent dimension)")
    c = gf.paper((ob.F_X1, ob.F_Y, (ob.F_Z0 + ob.F_Z1) / 2), 22.0, 0)
    extent(ex_fh, sheet, "front bracket overall height", fface, c[0], c[1], "checks_tof.bbox_in_place_mm.tof_front_bracket[2]",
           BB["tof_front_bracket"][2], "%.1f", 0.05, "vertical extent of the view (TechDraw extent dimension)")
    c = gf.paper((ob.F_X1, 0.0, zl), 0, -8.0)
    add_dim(doc, page, sheet, "module pocket between the lips", fface, "DistanceX", [gf.vertex((ob.F_X1 + ob.LIP_H, -yl, zl)), gf.vertex((ob.F_X1 + ob.LIP_H, yl, zl))],
            c[0], c[1], "tof_front.pcb[0] + 0.2", round(F_["pcb"][0] + 0.2, 4), "%.1f", ref_note="between the side lips, on the ledge")
    c = gf.paper((ob.F_X1, -ob.F_Y, (ob.F_Z0 + zl) / 2), -10.0, 0)
    add_dim(doc, page, sheet, "ledge", fface, "DistanceY", [gf.vertex((ob.F_X1 + ob.LIP_H, -(ob.F_Y - ob.F_RELIEF[0]), zl - ob.LIP_T)), gf.vertex((ob.F_X1 + ob.LIP_H, -yl, zl))],
            c[0], c[1], "onboard_parts.LIP_T", ob.LIP_T, "%.1f")

    # ---- front bracket, view from -y
    gs = Geo(fside)
    vfp = gs.vertex_at(*cfp, 0.01) if cfp else None
    vbot = gs.vertex((ob.F_X0, -ob.F_Y, ob.F_Z0))
    c0 = gs.paper((hx, 0.0, hz))
    d1 = add_dim(doc, page, sheet, "arm pilot", fside, "Diameter", [e_fp], c0[0] - 16.0, c0[1] + 16.0, "onboard_parts arm pilot (M2)", 1.6, "2x ⌀%.1f")
    c = gs.paper(((hx + ob.F_X0) / 2, 0.0, ob.F_Z0), 0, -9.0)
    add_dim(doc, page, sheet, "pilot axis behind the plate", fside, "DistanceX", [vfp, vbot], c[0], c[1],
            "tof_front.x_face - 1.2 - cheek_tof_hole[0]", round(ob.F_X0 - hx, 4), "%.1f", ref_note="to the plate's back face")
    c = gs.paper((ob.F_X0, 0.0, (hz + ob.F_Z0) / 2), 20.0, 0)
    add_dim(doc, page, sheet, "pilot axis above the bracket bottom", fside, "DistanceY", [vbot, vfp], c[0], c[1],
            "cheek_tof_hole[1] - (tof_front.z_c - pcb[1] / 2 - 1.0)", round(hz - ob.F_Z0, 4), "%.1f")

    # ---- front bracket, view from above
    gt = Geo(ftop)
    c = gt.paper((ob.ARM_X0, 0.0, 0.0), 0, 9.0)
    add_dim(doc, page, sheet, "across the arms", ftop, "DistanceX", [gt.vertex((ob.ARM_X0, -ob.ARM_Y1, ob.ARM_Z1)), gt.vertex((ob.ARM_X0, ob.ARM_Y1, ob.ARM_Z1))],
            c[0], c[1], "params.cam_body_w", P["cam_body_w"], "%.2f", ref_note="outer faces 0.2 inside the camera cheeks")
    c = gt.paper(((ob.ARM_X0 + ob.F_X0) / 2, ob.ARM_Y1, 0.0), 9.0, 0)
    add_dim(doc, page, sheet, "arm length", ftop, "DistanceY", [gt.vertex((ob.ARM_X0, ob.ARM_Y1, ob.ARM_Z1)), gt.vertex((ob.F_X0, ob.ARM_Y1, ob.ARM_Z1))],
            c[0], c[1], "tof_front.x_face - 1.2 - (cheek_tof_hole[0] - 2.5)", round(ob.F_X0 - ob.ARM_X0, 4), "%.1f")

    # ---- rear bracket, view from the rear (-x) and from -y
    gq = Geo(rface)
    c = gq.paper((xf, ob.MY, z0r), 0, -10.0)
    extent(ex_rw, sheet, "rear bracket overall width", rface, c[0], c[1], "checks_tof.bbox_in_place_mm.tof_rear_bracket[1]",
           BB["tof_rear_bracket"][1], "%.1f", 0.05, "horizontal extent of the view (TechDraw extent dimension)")
    c = gq.paper((xf, ob.MY - yl, (z0r + z1r) / 2), 20.0, 0)
    extent(ex_rh, sheet, "rear bracket overall height", rface, c[0], c[1], "checks_tof.bbox_in_place_mm.tof_rear_bracket[2]",
           BB["tof_rear_bracket"][2], "%.1f", 0.05, "vertical extent of the view (TechDraw extent dimension)")
    gr = Geo(rside)
    vrh = gr.vertex_at(*crh, 0.01) if crh else None
    vtb = gr.vertex((x_rear + 6.0, ob.FIN_Y0 - 1.6, z0r))
    c0 = gr.paper((x_rear + 3.0, 0.0, ob.MZ0 + 3.0))
    add_dim(doc, page, sheet, "rear bracket screw hole", rside, "Diameter", [e_rh], c0[0] + 14.0, c0[1] + 16.0, "onboard_parts tab hole (M2 clearance)", 2.3, "⌀%.1f")
    c = gr.paper((x_rear + 4.5, 0.0, z0r), 0, -9.0)
    add_dim(doc, page, sheet, "screw hole from the tab end", rside, "DistanceX", [vrh, vtb], c[0], c[1],
            "6.0 - 3.0 (onboard_parts tab)", 3.0, "%.1f", ref_note="the hole sits on the fin's pilot, 3.0 forward of its rear edge")
    c = gr.paper((x_rear + 6.0, 0.0, (z0r + ob.MZ0 + 3.0) / 2), 14.0, 0)
    add_dim(doc, page, sheet, "screw hole above the bracket bottom", rside, "DistanceY", [vtb, vrh], c[0], c[1],
            "maixcam.z0 + 3.0 - (tof_rear.z_c - pcb[1] / 2 - 1.0)", round(ob.MZ0 + 3.0 - z0r, 4), "%.1f")
    for r_ in RECORD:
        o_ = r_.get("obj")
        if o_ is not None and r_["sheet"] == sheet and o_.Type == "Diameter" and GUI:
            o_.ViewObject.RenderingExtent = "Minimal"; o_.ViewObject.StandardAndStyle = "ISO Referencing"

    p1 = paper_box(fface); p2 = paper_box(fside); p3 = paper_box(ftop); p4 = paper_box(rface); p5 = paper_box(rside)
    note(doc, page, "T12a", ["FRONT BRACKET (VL53L5CX)   3 : 1"], 128, max(p1[3], p2[3]) + 20.0, bold=True)
    note(doc, page, "T12b", ["VIEW FROM +X"], 86, p1[1] - 30.0)
    note(doc, page, "T12c", ["VIEW FROM -Y"], 172, p2[1] - 16.0)
    note(doc, page, "T12d", ["VIEW FROM ABOVE"], 86, p3[1] - 8.0)
    note(doc, page, "T12e", ["REAR BRACKET (VL53L1X, OPTIONAL)   3 : 1"], 292, max(p4[3], p5[3]) + 20.0, bold=True)
    note(doc, page, "T12f", ["VIEW FROM THE REAR"], 330, p4[1] - 18.0)
    note(doc, page, "T12g", ["VIEW FROM -Y"], 252, p5[1] - 16.0)
    notes(doc, page, "Notes12", ["Dimensions in mm, nominal CAD sizes. First angle projection; frame axes",
                                 "+(x forward, z up from the frame underside).",
                                 "Both brackets print bottom down, as they sit, no supports (PLATE_4).",
                                 "Front: two M2 x 4 through the 2.3 holes in the camera cheeks into the",
                                 "+arm pilots; the VL53L5CX module drops in between the lips onto the",
                                 "+ledge, sensor forward.",
                                 "Rear (only with the optional VL53L1X): one M2 x 5 through the tab into",
                                 "+the fin's pilot; the module between the lips, sensor aft.",
                                 "Module outlines are estimates: measure on arrival."], 300, 112, size=3.0)
    return page, views


def main():
    say("=" * 30, "sheets", SHEETS, "GUI", GUI, "platform", QtGui.QGuiApplication.platformName() if GUI else "-")
    os.makedirs(OUT, exist_ok=True)
    frame, feet, canopy = load_model()
    say("model: frame %.2f g, %d feet, canopy solids %d" % (frame.Volume * P["rho"] * 1e-3, len(feet), len(canopy.Solids)))
    doc = App.newDocument("pursuit_drawings", hidden=True) if GUI else App.newDocument("pursuit_drawings")
    for s in SHEETS:
        say("sheet", s, NAMES[s])
        del POST[:]
        page, views = globals()["sheet%d" % s](doc, frame, feet, canopy)
        if views:
            settle(doc, views)
        say("  settled")
        for f_ in POST:
            f_()
        export(page, NAMES[s])
    rows = write_dims([NAMES[s] for s in SHEETS])
    for r in rows:
        if r["sheet"] in [NAMES[s] for s in SHEETS]:
            say("  dim %-18s %-40s measured %-9s shown %-10s expected %-8s %s" % (r["sheet"], r["label"], r.get("measured"), r.get("shown"),
                                                                              r.get("expected"), r.get("status")))
    if os.environ.get("DWG_SAVE"):
        doc.saveAs(os.path.join(HERE, "pursuit_drawings_%s.FCStd" % "".join(str(s) for s in SHEETS)))
    say("done")


try:
    main()
except Exception:
    say(traceback.format_exc())
finally:
    LOG.close()
    os._exit(0)
