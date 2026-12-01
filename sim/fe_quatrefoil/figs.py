"""Report figures with ParaView (pvbatch). Reads work/figs_jobs.json (written by report.py), one entry per picture.

    /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch figs.py

House rules (owner, 29 Nov): white ground, one sequential colour map (Viridis) for every magnitude, scalar bar with
units and range, the undeformed outline as a thin grey edge under a deformed field (scale factor in the caption),
the maximum marked with a probe and labelled, the same camera for every view of one kind, no titles.
The VTU files come from CalculiX .frd through FreeCAD's reader (tovtu.py): coordinates mm, displacement m, stress Pa.
"""
import json
import os

from paraview.simple import (Calculator, CSVReader, ExtractSurface, FeatureEdges, GetActiveViewOrCreate,
                             GetColorTransferFunction, GetScalarBar, Glyph, Hide, ResetSession, SaveScreenshot, Show,
                             Sphere, TableToPoints, Text, WarpByVector, XMLUnstructuredGridReader, Clip, ProbeLocation)

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANT = os.environ.get("FQ_VARIANT", "r3")
WORK = os.path.join(HERE, "work" if VARIANT == "r3" else f"work_{VARIANT}")
FIGS = os.path.join(HERE, "figs" if VARIANT == "r3" else f"figs_{VARIANT}")
W, H = 1800, 1150

CAMERAS = {
    # whole frame, from front right above; parallel projection
    "iso": {"pos": (190.0, -230.0, 340.0), "focal": (-4.0, 0.0, 9.0), "up": (0, 0, 1), "scale": 80.0},
    "iso_under": {"pos": (230.0, -260.0, -170.0), "focal": (-4.0, 0.0, 9.0), "up": (0, 0, 1), "scale": 92.0},
    # hub of motor 1, from above and outboard
    "hub1": {"pos": (40.3 + 24.0, 40.3 - 30.0, 34.0), "focal": (40.3, 40.3, 1.0), "up": (0, 0, 1), "scale": 10.5},
    "hub1_under": {"pos": (40.3 + 24.0, 40.3 - 30.0, -30.0), "focal": (40.3, 40.3, 0.8), "up": (0, 0, 1), "scale": 10.5},
}
for _i, (_x, _y) in enumerate(((40.305, 40.305), (-40.305, 40.305), (-40.305, -40.305), (40.305, -40.305))):
    CAMERAS[f"hub{_i + 1}"] = {"pos": (_x + 24.0, _y - 30.0, 34.0), "focal": (_x, _y, 1.0), "up": (0, 0, 1), "scale": 10.5}
    CAMERAS[f"lig{_i + 1}"] = {"pos": (_x + 9.0, _y - 11.0, 22.0), "focal": (_x + 0.8, _y, 0.8), "up": (0, 0, 1), "scale": 6.2}
    CAMERAS[f"ligu{_i + 1}"] = {"pos": (_x + 9.0, _y - 11.0, -22.0), "focal": (_x, _y, 0.8), "up": (0, 0, 1), "scale": 4.6}
    # same hub from the west-south-west: sees the -x faces of the spoke at 75 deg on hub 2, where r5's peak sits
    CAMERAS[f"hub{_i + 1}w"] = {"pos": (_x - 36.0, _y - 13.0, 34.0), "focal": (_x, _y, 1.0), "up": (0, 0, 1), "scale": 10.5}
    # whole guard from outside its corner of the aircraft, high: sees the inner faces of the walls on the body side
    _sx, _sy = (1 if _x > 0 else -1), (1 if _y > 0 else -1)
    CAMERAS[f"guard{_i + 1}"] = {"pos": (_x + 62.0 * _sx, _y + 62.0 * _sy, 105.0), "focal": (_x, _y, 3.0), "up": (0, 0, 1), "scale": 33.0}


# duct-wall roots of the rootsub.py submodels: from the hub side, above (root A guard 2, root B guard 3)
for _n, (_x, _y, _hx, _hy) in {"A": (-66.39, 33.08, -40.3, 40.3), "B": (-34.27, -65.23, -40.3, -40.3)}.items():
    _d = ((_hx - _x) / 26.0, (_hy - _y) / 26.0)
    _s = 6.0 if _n == "A" else -6.0                      # side of the spoke the peak sits on
    CAMERAS[f"root{_n}"] = {"pos": (_x + 15.0 * _d[0] - _s * _d[1], _y + 15.0 * _d[1] + _s * _d[0], 19.0),
                            "focal": (_x, _y, 3.6), "up": (0, 0, 1), "scale": 6.0}


def view_for(cam):
    v = GetActiveViewOrCreate("RenderView")
    v.ViewSize = [W, H]
    try:
        v.UseColorPaletteForBackground = 0
    except AttributeError:
        pass
    v.Background = [1.0, 1.0, 1.0]
    v.OrientationAxesVisibility = 1
    v.OrientationAxesLabelColor = [0.1, 0.1, 0.1]
    v.CameraParallelProjection = 1
    c = CAMERAS[cam]
    v.CameraPosition = list(c["pos"])
    v.CameraFocalPoint = list(c["focal"])
    v.CameraViewUp = list(c["up"])
    v.CameraParallelScale = c["scale"]
    return v


def text(v, s, where="Lower Left Corner", size=26):
    t = Text(Text=s)
    d = Show(t, v)
    d.Color = [0.0, 0.0, 0.0]
    d.FontSize = size
    d.WindowLocation = where
    return t


def scalar_bar(v, lut, title, fmt="%-#6.3g"):
    sb = GetScalarBar(lut, v)
    sb.Title = title
    sb.ComponentTitle = ""
    sb.TitleColor = [0, 0, 0]
    sb.LabelColor = [0, 0, 0]
    sb.TitleFontSize = 26
    sb.LabelFontSize = 22
    sb.RangeLabelFormat = fmt
    sb.LabelFormat = fmt
    sb.AddRangeLabels = 1
    sb.Visibility = 1
    sb.WindowLocation = "Any Location"
    sb.Position = [0.89, 0.12]
    sb.ScalarBarLength = 0.6
    return sb


def probe(v, p, label, radius):
    s = Sphere(Center=list(p), Radius=radius, ThetaResolution=24, PhiResolution=24)
    d = Show(s, v)
    d.DiffuseColor = [0.0, 0.0, 0.0]
    d.AmbientColor = [0.0, 0.0, 0.0]
    text(v, label, "Lower Left Corner", 24)


def outline(v, src):
    surf = ExtractSurface(Input=src)
    fe = FeatureEdges(Input=surf)
    fe.FeatureAngle = 35.0
    fe.BoundaryEdges = 1
    fe.NonManifoldEdges = 0
    fe.ManifoldEdges = 0
    d = Show(fe, v)
    d.DiffuseColor = [0.55, 0.55, 0.55]
    d.AmbientColor = [0.55, 0.55, 0.55]
    d.LineWidth = 1.0
    d.ColorArrayName = [None, ""]
    return fe


VM = ("sqrt(0.5*((\"Stress xx component\"-\"Stress yy component\")^2+(\"Stress yy component\"-\"Stress zz component\")^2"
      "+(\"Stress zz component\"-\"Stress xx component\")^2)+3*(\"Stress xy component\"^2+\"Stress yz component\"^2"
      "+\"Stress xz component\"^2))/1e6")


def field(job):
    ResetSession()
    v = view_for(job["camera"])
    r = XMLUnstructuredGridReader(FileName=[job["vtu"]])
    src = r
    if job.get("clip_box"):
        b = job["clip_box"]
        src = Clip(Input=r)
        src.ClipType = "Box"
        src.ClipType.Position = b[:3]
        src.ClipType.Length = [b[3] - b[0], b[4] - b[1], b[5] - b[2]]
        src.Invert = 1
        src.Crinkleclip = 0
    if job["kind"] == "outline_only":
        pass
    if job.get("outline", True):
        outline(v, src)
    calc = Calculator(Input=src)
    calc.ResultArrayName = "dispmm"
    calc.Function = "Displacement*1000"
    warp = WarpByVector(Input=calc)
    warp.Vectors = ["POINTS", "dispmm"]
    warp.ScaleFactor = job["scale"]
    if job.get("normalise"):
        calc.UpdatePipeline()
        umax = calc.PointData["dispmm"].GetRange(-1)[1]
        warp.ScaleFactor = 6.0 / umax          # largest displacement drawn as 6 mm
        job["norm"] = umax
    q = Calculator(Input=warp)
    if job["kind"] == "vm":
        q.ResultArrayName = "vm"
        q.Function = VM
        title = "von Mises (MPa)"
    else:
        q.ResultArrayName = "umag"
        q.Function = "mag(dispmm)/" + repr(job.get("norm", 1.0))
        title = job.get("bar_title", "Displacement magnitude (mm)")
    d = Show(q, v)
    lut = GetColorTransferFunction(q.ResultArrayName)
    lut.ApplyPreset("Viridis", True)
    d.ColorArrayName = ["POINTS", q.ResultArrayName]
    d.LookupTable = lut
    d.Specular = 0.0
    lut.RescaleTransferFunction(job["range"][0], job["range"][1])
    lut.AutomaticRescaleRangeMode = "Never"
    scalar_bar(v, lut, title, job.get("fmt", "%-#6.3g"))
    if job.get("probe"):
        p0 = list(job["probe"]["at"])
        if warp.ScaleFactor:
            # the marker goes on the deformed surface: the solver's displacement at the peak point, times the same scale
            from paraview import servermanager as sm
            pl = ProbeLocation(Input=calc, ProbeType="Fixed Radius Point Source")
            pl.ProbeType.Center = p0
            pl.ProbeType.Radius = 0.0
            pl.UpdatePipeline()
            arr = sm.Fetch(pl).GetPointData().GetArray("dispmm")
            if arr is not None:
                dd = arr.GetTuple3(0)
                p0 = [p0[k] + warp.ScaleFactor * dd[k] for k in range(3)]
        probe(v, p0, job["probe"]["label"], job["probe"].get("radius", 0.8))
    if job.get("note"):
        text(v, job["note"], "Upper Left Corner", 22)
    SaveScreenshot(job["png"], v, ImageResolution=[W, H], TransparentBackground=0)
    print("wrote", job["png"], flush=True)


def mesh(job):
    ResetSession()
    v = view_for(job["camera"])
    r = XMLUnstructuredGridReader(FileName=[job["vtu"]])
    src = r
    if job.get("clip_box"):
        b = job["clip_box"]
        src = Clip(Input=r)
        src.ClipType = "Box"
        src.ClipType.Position = b[:3]
        src.ClipType.Length = [b[3] - b[0], b[4] - b[1], b[5] - b[2]]
        src.Invert = 1
        src.Crinkleclip = 1
    d = Show(src, v)
    d.SetRepresentationType("Surface With Edges")
    d.ColorArrayName = [None, ""]
    d.DiffuseColor = [0.86, 0.86, 0.86]
    d.EdgeColor = [0.15, 0.15, 0.15]
    d.LineWidth = 0.8
    d.Specular = 0.0
    if job.get("note"):
        text(v, job["note"], "Lower Left Corner", 22)
    SaveScreenshot(job["png"], v, ImageResolution=[W, H], TransparentBackground=0)
    print("wrote", job["png"], flush=True)


def bc(job):
    ResetSession()
    v = view_for(job["camera"])
    r = XMLUnstructuredGridReader(FileName=[job["vtu"]])
    d = Show(r, v)
    d.ColorArrayName = [None, ""]
    d.DiffuseColor = [0.85, 0.85, 0.85]
    d.Specular = 0.0
    d.Opacity = 1.0
    outline(v, r)
    for csv, color, kind in ((job["loads_csv"], [0.05, 0.05, 0.05], "arrow"), (job["supports_csv"], [0.75, 0.1, 0.1], "cube")):
        t = CSVReader(FileName=[csv])
        p = TableToPoints(Input=t)
        p.XColumn, p.YColumn, p.ZColumn = "x", "y", "z"
        g = Glyph(Input=p, GlyphType="Arrow" if kind == "arrow" else "Cube")
        if kind == "arrow":
            g.OrientationArray = ["POINTS", "dir"] if False else ["POINTS", "No orientation array"]
        g.ScaleArray = ["POINTS", "No scale array"]
        g.ScaleFactor = job.get("glyph", 9.0) if kind == "arrow" else job.get("glyph", 9.0) * 0.35
        g.GlyphMode = "All Points"
        gd = Show(g, v)
        gd.ColorArrayName = [None, ""]
        gd.DiffuseColor = color
        gd.AmbientColor = color
    if job.get("note"):
        text(v, job["note"], "Lower Left Corner", 22)
    SaveScreenshot(job["png"], v, ImageResolution=[W, H], TransparentBackground=0)
    print("wrote", job["png"], flush=True)


def arrows(job):
    """Load arrows from a CSV with columns x, y, z, ux, uy, uz (unit direction), length."""
    ResetSession()
    v = view_for(job["camera"])
    r = XMLUnstructuredGridReader(FileName=[job["vtu"]])
    d = Show(r, v)
    d.ColorArrayName = [None, ""]
    d.DiffuseColor = [0.85, 0.85, 0.85]
    d.Specular = 0.0
    outline(v, r)
    t = CSVReader(FileName=[job["loads_csv"]])
    p = TableToPoints(Input=t)
    p.XColumn, p.YColumn, p.ZColumn = "x", "y", "z"
    c = Calculator(Input=p)
    c.ResultArrayName = "dir"
    c.Function = "ux*iHat+uy*jHat+uz*kHat"
    g = Glyph(Input=c, GlyphType="Arrow")
    g.OrientationArray = ["POINTS", "dir"]
    g.ScaleArray = ["POINTS", "No scale array"]
    g.ScaleFactor = job.get("glyph", 9.0)
    g.GlyphMode = "All Points"
    g.GlyphType.TipRadius = 0.12
    g.GlyphType.ShaftRadius = 0.035
    gd = Show(g, v)
    gd.ColorArrayName = [None, ""]
    gd.DiffuseColor = [0.05, 0.05, 0.05]
    gd.AmbientColor = [0.05, 0.05, 0.05]
    t2 = CSVReader(FileName=[job["supports_csv"]])
    p2 = TableToPoints(Input=t2)
    p2.XColumn, p2.YColumn, p2.ZColumn = "x", "y", "z"
    g2 = Glyph(Input=p2, GlyphType="Box")
    g2.ScaleArray = ["POINTS", "No scale array"]
    g2.ScaleFactor = job.get("support_size", 2.5)
    g2.GlyphMode = "All Points"
    g2d = Show(g2, v)
    g2d.ColorArrayName = [None, ""]
    g2d.DiffuseColor = [0.7, 0.1, 0.1]
    g2d.AmbientColor = [0.7, 0.1, 0.1]
    if job.get("note"):
        text(v, job["note"], "Lower Left Corner", 22)
    SaveScreenshot(job["png"], v, ImageResolution=[W, H], TransparentBackground=0)
    print("wrote", job["png"], flush=True)


# one picture per pvbatch process (FIGS_INDEX): a session reset inside one process kept the previous picture's
# sources on screen, so run_all.sh loops over the job indices
jobs = json.load(open(os.path.join(WORK, "figs_jobs.json")))
idx = os.environ.get("FIGS_INDEX")
only = os.environ.get("FIGS_ONLY")
for k, job in enumerate(jobs):
    if idx is not None and k != int(idx):
        continue
    if only and only not in job["png"]:
        continue
    {"vm": field, "disp": field, "mesh": mesh, "arrows": arrows}[job["kind"]](job)
