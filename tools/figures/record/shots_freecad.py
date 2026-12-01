# FreeCAD GUI screenshots for the engineering log: opens the frame, canopy, vision mounts, range brackets and the bought
# boards' envelopes (cad/frame_b/out STEP files) and drawing sheet 1 (saved first with
# DWG_SHEETS=1 DWG_SAVE=1 DWG_OUT=<tmp> runfc.py make_drawings.py), saves FreeCAD's own window grabs, quits.
# SHOT_OUT=<folder> SHOT_FCSTD=<sheet FCStd> /Applications/FreeCAD.app/Contents/MacOS/FreeCAD shots_freecad.py
import os, sys, time, traceback
import FreeCAD as App, FreeCADGui as Gui
from PySide import QtGui, QtCore
try:
    from PySide import QtWidgets
except Exception:
    QtWidgets = QtGui
OUT = os.environ.get("SHOT_OUT", "/tmp")
LOG = open(os.path.join(OUT, "shots_fc.log"), "w")
def say(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()
def pump(n=30, dt=0.05):
    for _ in range(n):
        QtWidgets.QApplication.processEvents(); time.sleep(dt)
def hide_docks(mw):
    for d in mw.findChildren(QtWidgets.QDockWidget):
        t = (d.windowTitle() or "") + " " + (d.objectName() or "")
        if any(k in t.lower() for k in ("report", "python console", "task", "selection view")):
            d.hide(); say("hid dock", t.strip())
def grab(name, gl_view=None):
    mw = Gui.getMainWindow()
    pix = mw.grab()
    if gl_view is not None:
        try:
            dpr = pix.devicePixelRatio() if hasattr(pix, "devicePixelRatio") else 2.0
            w = gl_view.graphicsView() if hasattr(gl_view, "graphicsView") else None
            if w is None:
                cands = [c for c in mw.findChildren(QtWidgets.QWidget) if "GraphicsView" in type(c).__name__ or "OpenGL" in type(c).__name__ or "Quarter" in type(c).__name__]
                w = max(cands, key=lambda c: c.width() * c.height()) if cands else None
            if w is not None:
                pos = w.mapTo(mw, QtCore.QPoint(0, 0))
                W, H = int(w.width() * dpr), int(w.height() * dpr)
                tmp = os.path.join(OUT, "_gl.png")
                gl_view.saveImage(tmp, W, H, "White")
                img = QtGui.QImage(tmp)
                p = QtGui.QPainter(pix)
                p.drawImage(QtCore.QRectF(pos.x(), pos.y(), w.width(), w.height()), img)
                p.end()
                os.remove(tmp)
                say("composited 3D view", W, H, "at", pos.x(), pos.y(), "dpr", dpr)
        except Exception:
            say("composite failed", traceback.format_exc().splitlines()[-1])
    ok = pix.save(os.path.join(OUT, name))
    say("grab", name, ok, pix.width(), pix.height())
try:
    mw = Gui.getMainWindow()
    mw.showNormal(); mw.resize(1600, 1000); mw.raise_(); pump(40)
    hide_docks(mw); pump(10)
    REPO = "/Users/paing/Documents/pursuit_drone"
    doc = App.newDocument("PURSUIT1")
    import Part
    # printed parts in grey and dark grey, the bought parts' envelopes (MaixCAM Lite and GC4653 boards, range
    # sensor modules) lighter, all from the frame_b STEP outputs as they sit on the aircraft
    for name, label, col in (("frame_b3_assembly.step", "Frame", (0.60, 0.62, 0.65)), ("canopy.step", "Canopy", (0.22, 0.23, 0.25)),
                             ("vision_parts.step", "VisionMounts", (0.22, 0.23, 0.25)), ("tof_parts.step", "RangeBrackets", (0.22, 0.23, 0.25)),
                             ("vision_bought_ghosts.step", "VisionBoards", (0.80, 0.80, 0.78)),
                             ("tof_bought_ghosts.step", "RangeSensors", (0.80, 0.80, 0.78))):
        path = os.path.join(REPO, "cad", "frame_b", "out", name)
        if not os.path.exists(path):
            say("missing", name); continue
        s = Part.Shape(); s.read(path)
        if label in ("RangeBrackets", "RangeSensors") and not os.environ.get("SHOT_REAR_RANGE"):
            s = Part.makeCompound(s.Solids[:1]) if s.Solids else s      # the rear bracket and sensor are optional, not fitted
        o = doc.addObject("Part::Feature", label); o.Shape = s
        o.ViewObject.ShapeColor = col
        o.ViewObject.LineColor = (0.0, 0.0, 0.0)
    doc.recompute()
    Gui.activateWorkbench("PartWorkbench")
    pump(20); hide_docks(mw)
    v = Gui.ActiveDocument.ActiveView
    v.viewIsometric(); v.fitAll(); pump(40)
    Gui.Selection.clearSelection()
    grab("fc_model.png", v)
    d2 = App.openDocument(os.environ["SHOT_FCSTD"])
    pump(60)
    Gui.activateWorkbench("TechDrawWorkbench")
    pump(20); hide_docks(mw)
    pages = [o for o in d2.Objects if o.TypeId == "TechDraw::DrawPage"]
    if pages:
        try:
            pages[0].ViewObject.doubleClicked()
        except Exception:
            pages[0].ViewObject.show()
        pump(120)
        grab("fc_techdraw.png")
except Exception:
    say(traceback.format_exc())
finally:
    LOG.close()
    os._exit(0)
