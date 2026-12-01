# FreeCAD 1.1 (GUI): shaded CAD views of the PURSUIT-1 v3.4 assembly for the design record, exported from FreeCAD's
# own 3D view. Design views, not built.
#   /Applications/FreeCAD.app/Contents/MacOS/FreeCAD make_views.py        (needs the window: the 3D view cannot render
#                                                                         offscreen on macOS)
# Writes docs/record/fig/cad_{hero,exploded,top,under,side}.png. Printed parts come from the STEP outputs; bought parts
# are the envelope bodies frame.py checks clearances with (the same formulas as make_drawings.py sheet 4), plus the XT30,
# the cell leads and the two antennas from pod_locate.py. Bought parts are not vendor models.
import json, math, os, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
FRAME_B = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(FRAME_B))
OUT = os.environ.get("VIEW_OUT", os.path.join(REPO, "docs", "record", "fig"))
LOG = open(os.path.join(HERE, "make_views.log"), "w")


def say(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()


import FreeCAD as App, FreeCADGui as Gui, Part   # noqa: E402
from FreeCAD import Vector as V                  # noqa: E402
sys.path.insert(0, FRAME_B)
import pod_locate as pl                          # noqa: E402

P = {k: v for k, v in json.load(open(os.path.join(FRAME_B, "params.json"))).items() if not k.startswith("_")}
CK = json.load(open(os.path.join(FRAME_B, "out", "checks.json")))
S2 = math.sqrt(2.0)
T = P["plate_t"]
MXY = P["wb"] / 2 / S2
Z_P = CK["z_prop"]
MOTORS = [(MXY, MXY), (-MXY, MXY), (-MXY, -MXY), (MXY, -MXY)]
PX_W = 2400                    # width of every image; rendered at twice this and reduced for clean edges


def read_step(name):
    s = Part.Shape(); s.read(os.path.join(FRAME_B, "out", name)); return s


def envelopes():
    z_b = T + P["standoff_h"]; ao = P["aio_outline"]
    board = Part.makeBox(ao, ao, 1.0, V(-ao / 2, -ao / 2, z_b)).fuse(
        Part.makeBox(ao - 2, ao - 2, 2.5, V(-ao / 2 + 1, -ao / 2 + 1, z_b + 1.0))).removeSplitter()
    z_seat = z_b + P["aio_stack_h"]; rc = P["batt_w"] / 2
    cell = Part.makeCylinder(rc, P["cell_l"], V(0, -P["cell_l"] / 2, z_seat + rc), V(0, 1, 0))
    flow = Part.makeBox(P["flow_l"], P["flow_w"], P["lens_below_plate"], V(-P["flow_l"] / 2, P["strap_len"] / 2 + 0.6, -P["lens_below_plate"]))
    xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"], -3.5))
    cam = Part.makeBox(P["cam_body_d"], P["cam_body_w"], P["cam_body_h"],
                       V(P["cam_pivot_x"] - P["cam_thread_from_back"], -P["cam_body_w"] / 2, P["cam_pivot_z"] - P["cam_thread_from_bottom"]))
    r_mot = 13.5 / 2
    motors = [Part.makeCylinder(r_mot, 1.5, V(mx, my, T)).fuse(Part.makeCylinder(r_mot, 9.2 - 3.6, V(mx, my, T + 3.6)))
              for mx, my in MOTORS]
    props = [Part.makeCylinder(P["prop_d"] / 2, 0.6, V(mx, my, Z_P - 0.3)) for mx, my in MOTORS]
    return {"board": board, "cell": cell, "flow": flow, "xiao": xiao, "cam": cam, "motors": motors, "props": props}


def as_shape(x):
    if isinstance(x, (list, tuple)):
        return Part.makeCompound([as_shape(y) for y in x])
    return x


def wires(P):
    """XT30, both cell leads and both antennas, from the same builders the canopy and frame checks use."""
    out = {}
    try:
        out["xt30"] = as_shape(pl.xt30(P))
    except Exception:
        say("xt30:", traceback.format_exc().splitlines()[-1])
    try:
        paths = pl.lead_paths(P)
        items = paths.items() if isinstance(paths, dict) else enumerate(paths)
        for k, pts in items:
            if isinstance(pts, (list, tuple)) and pts and isinstance(pts[0], (list, tuple)):
                out["lead_%s" % k] = pl.rod_path(pts, P.get("cell_lead_d", 2.2) / 2)
    except Exception:
        say("leads:", traceback.format_exc().splitlines()[-1])
    for name, fn in (("elrs", pl.elrs_ghost), ("vtx", pl.vtx_ghost)):
        try:
            g = fn(P)
            out[name] = as_shape(g[0] if isinstance(g, tuple) else g)
        except Exception:
            say(name + ":", traceback.format_exc().splitlines()[-1])
    return out


COL = {"frame": (0.23, 0.24, 0.26), "canopy": (0.20, 0.21, 0.23), "diffuser": (0.80, 0.90, 0.93),
       "cell": (0.42, 0.46, 0.52), "board": (0.10, 0.36, 0.24), "flow": (0.16, 0.26, 0.55), "xiao": (0.16, 0.26, 0.55),
       "cam": (0.08, 0.08, 0.09), "motors": (0.12, 0.50, 0.55), "props": (0.92, 0.92, 0.92), "xt30": (0.93, 0.76, 0.12),
       "lead_pos": (0.80, 0.12, 0.10), "lead_neg": (0.08, 0.08, 0.08), "elrs": (0.08, 0.08, 0.08), "vtx": (0.08, 0.08, 0.08)}


def colour_of(name):
    for k, c in COL.items():
        if name.startswith(k):
            return c
    if name.startswith("lead"):
        return (0.08, 0.08, 0.08)
    return (0.5, 0.5, 0.5)


def build(doc, exploded):
    asm = read_step("frame_b3_assembly.step")
    solids = sorted(asm.Solids, key=lambda s: -s.Volume)
    frame = Part.makeCompound(solids)
    can = read_step("canopy.step")
    cs = sorted(can.Solids, key=lambda s: -s.Volume)
    E = envelopes()
    W = wires(P)
    lift = {"board": 24.0, "cell": 48.0, "canopy": 84.0, "motor": 22.0, "prop": 46.0} if exploded else {}

    def mv(s, key):
        c = s.copy()
        if key in lift:
            c.translate(V(0, 0, lift[key]))
        return c
    parts = [("frame", frame), ("canopy", mv(cs[0], "canopy")), ("diffuser", mv(Part.makeCompound(cs[1:]), "canopy")),
             ("cell", mv(E["cell"], "cell")), ("board", mv(E["board"], "board")), ("flow", E["flow"]), ("xiao", E["xiao"]),
             ("cam", E["cam"] if not exploded else E["cam"].translate(V(24.0, 0, 0)) or E["cam"])]
    for i, (m, p_) in enumerate(zip(E["motors"], E["props"])):
        if exploded and i == 0:
            parts += [("motors%d" % i, mv(m, "motor")), ("props%d" % i, mv(p_, "prop"))]
        else:
            parts += [("motors%d" % i, m), ("props%d" % i, p_)]
    if not exploded:
        parts += sorted(W.items())
    for name, shape in parts:
        o = doc.addObject("Part::Feature", name.replace("-", "_")); o.Shape = shape
        vo = o.ViewObject
        vo.ShapeColor = colour_of(name)
        vo.LineColor = (0.0, 0.0, 0.0)
        vo.LineWidth = 1.0
        vo.DisplayMode = "Flat Lines"
        if name.startswith("props"):
            vo.Transparency = 65
            vo.LineWidth = 0.5
        if name.startswith("diffuser"):
            vo.Transparency = 20
    doc.recompute()
    say("built %s: %d parts" % ("exploded" if exploded else "assembled", len(parts)))


def snap(view, name, direction=None, preset=None, aspect=1.6):
    if preset:
        getattr(view, preset)()
    else:
        view.setViewDirection(V(*direction))
    view.fitAll()
    w, h = PX_W * 2, int(PX_W * 2 / aspect)
    tmp = os.path.join(OUT, "_" + name + ".png")
    view.saveImage(tmp, w, h, "White")
    try:
        from PIL import Image
        im = Image.open(tmp).convert("RGB")
        im = im.resize((PX_W, int(PX_W / aspect)), Image.LANCZOS)
        # crop to the drawn part with a margin, keeping white round it
        px = im.load(); W_, H_ = im.size
        xs = [x for x in range(W_) for y in range(0, H_, 6) if sum(px[x, y]) < 740]
        ys = [y for y in range(H_) for x in range(0, W_, 6) if sum(px[x, y]) < 740]
        if xs and ys:
            m = 40
            im = im.crop((max(0, min(xs) - m), max(0, min(ys) - m), min(W_, max(xs) + m), min(H_, max(ys) + m)))
        im.save(os.path.join(OUT, name + ".png"), dpi=(300, 300))
        os.remove(tmp)
    except Exception:
        os.replace(tmp, os.path.join(OUT, name + ".png"))
    say("wrote", name)


def main():
    pv = App.ParamGet("User parameter:BaseApp/Preferences/View")
    pv.SetInt("AntiAliasing", 3)
    pv.SetBool("ShowAxisCross", False)
    pv.SetBool("ShowNaviCube", False)
    pv.SetBool("CornerCoordSystem", False)
    pv.SetBool("ShowFPS", False)
    for exploded in (False, True):
        doc = App.newDocument("views_%d" % int(exploded))
        build(doc, exploded)
        gd = Gui.getDocument(doc.Name)
        Gui.ActiveDocument = gd
        view = gd.ActiveView
        view.setCameraType("Orthographic")
        try:
            view.setAxisCross(False)
        except Exception:
            pass
        if not exploded:
            snap(view, "cad_hero", direction=(-0.62, 0.55, -0.56), aspect=1.6)
            snap(view, "cad_top", preset="viewTop", aspect=1.0)
            snap(view, "cad_side", preset="viewFront", aspect=2.9)
            snap(view, "cad_under", direction=(-0.55, 0.62, 0.56), aspect=1.4)
        else:
            snap(view, "cad_exploded", direction=(-0.62, 0.55, -0.56), aspect=1.0)
        App.closeDocument(doc.Name)
    say("done")


try:
    main()
except Exception:
    say(traceback.format_exc())
finally:
    LOG.close()
    os._exit(0)
