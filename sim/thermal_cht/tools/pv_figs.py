"""PURSUIT-1 canopy CHT: section figures with ParaView (pvbatch), temperature in C, plain white background.

    /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch tools/pv_figs.py <runcase> <outdir> <tag> [title note]

Writes <outdir>/cht_<tag>_section_x0.png (vertical section on the centre line through the MaixCAM, SoC, Matrix,
carrier, links and XIAO, seen from the nose), cht_<tag>_section_y2.png (vertical section through the Matrix centre,
packs, shield, camera and range module, seen from the right, nose right) and cht_<tag>_section_z5.png (horizontal
section through the Matrix board, from above, nose up). All regions, cell values, one colour scale from room
temperature up; cells within 0.3 K of room are not coloured (white); cut outlines of every region in black; part
names placed from the CAD positions.
"""
import json
import math
import os
import sys

from paraview.simple import *  # noqa: F401,F403

case, out, tag = sys.argv[1], sys.argv[2], sys.argv[3]
note = sys.argv[4] if len(sys.argv) > 4 else ""
os.makedirs(out, exist_ok=True)
room = json.load(open(os.path.join(case, "case.json")))["room_C"]
foam = os.path.join(case, "c.foam")
open(foam, "a").close()
r = OpenFOAMReader(FileName=foam)
r.UpdatePipelineInformation()
r.MeshRegions = [m for m in r.GetProperty("MeshRegions").Available if m.endswith("internalMesh")]
r.CellArrays = ["T"]
r.Createcelltopointfiltereddata = 0
t = max(r.TimestepValues) if r.TimestepValues else 0
r.UpdatePipeline(t)
calc = Calculator(Input=r, AttributeType="Cell Data", ResultArrayName="T_C", Function="T-273.15")
calc.UpdatePipeline(t)
peak = calc.CellData["T_C"].GetRange()[1]
hi = 5 * math.ceil(max(peak, room + 10) / 5.0)
W, H = 2600, 1000

view = CreateView("RenderView")
view.ViewSize = [W, H]
view.OrientationAxesVisibility = 0
view.UseColorPaletteForBackground = 0
view.Background = [1, 1, 1]
view.CameraParallelProjection = 1
lut = GetColorTransferFunction("T_C")
lut.ApplyPreset("Turbo", True)
lut.AutomaticRescaleRangeMode = "Never"


def show_bar():
    lut.RescaleTransferFunction(room, hi)
    b = GetScalarBar(lut, view)
    b.Title = "T (C)"
    b.ComponentTitle = ""
    b.TitleColor = [0, 0, 0]
    b.LabelColor = [0, 0, 0]
    b.TitleFontSize = 22
    b.LabelFontSize = 20
    b.RangeLabelFormat = "{:.0f}"
    b.LabelFormat = "{:.0f}"
    b.AddRangeLabels = 1
    b.WindowLocation = "Any Location"
    b.Orientation = "Vertical"
    b.Position = [0.925, 0.12]
    b.ScalarBarLength = 0.76
    b.Visibility = 1


def label(s, x, y, size=18):
    tx = Text(Text=s)
    d = Show(tx, view)
    d.Color = [0, 0, 0]
    d.FontSize = size
    d.WindowLocation = "Any Location"
    d.Position = [x, y]
    return tx


def section(name, normal, origin, look, up, centre, half_h, title, labels, size=None):
    """centre: (s, t) of the frame centre in screen-right / screen-up world coordinates (m); half_h: half height (m)."""
    w_, h_ = size or (W, H)
    view.ViewSize = [w_, h_]
    for s_ in list(GetSources().values()):
        if s_ not in (r, calc):
            Delete(s_)
    sl = Slice(Input=calc)
    sl.SliceType = "Plane"
    sl.SliceType.Origin = origin
    sl.SliceType.Normal = normal
    th = Threshold(Input=sl)                        # air and parts within 0.3 K of room are left white
    th.Scalars = ["CELLS", "T_C"]
    th.LowerThreshold = room + 0.3
    th.UpperThreshold = 1000.0
    try:
        th.ThresholdMethod = "Between"
    except AttributeError:
        pass
    d = Show(th, view)
    ColorBy(d, ("CELLS", "T_C"))
    d.LookupTable = lut
    ed = FeatureEdges(Input=sl)
    ed.BoundaryEdges, ed.FeatureEdges, ed.NonManifoldEdges, ed.ManifoldEdges = 1, 0, 1, 0
    e = Show(ed, view)
    ColorBy(e, None)
    e.AmbientColor = e.DiffuseColor = [0, 0, 0]
    e.LineWidth = 1.2
    show_bar()
    Render(view)
    right = [up[1] * look[2] - up[2] * look[1], up[2] * look[0] - up[0] * look[2], up[0] * look[1] - up[1] * look[0]]
    right = [-c for c in right]                     # screen right = look x up
    ctr = [right[i] * centre[0] + up[i] * centre[1] + origin[i] * abs(normal[i]) for i in range(3)]
    view.CameraFocalPoint = ctr
    view.CameraPosition = [ctr[i] - 0.5 * look[i] for i in range(3)]
    view.CameraViewUp = up
    view.CameraParallelScale = half_h
    asp = w_ / float(h_)
    label(title, 0.01, 0.955, 22)
    for txt, s_, t_ in labels:
        u = 0.5 + (s_ - centre[0]) / (2 * half_h * asp)
        v = 0.5 + (t_ - centre[1]) / (2 * half_h)
        label(txt, u, v)
    Render(view)
    SaveScreenshot(os.path.join(out, name), view, ImageResolution=[w_, h_], OverrideColorPalette="WhiteBackground")


head = "%s. %s" % (tag, note) if note else tag
mm = 1e-3
# x = 0, from the nose: right = +y, up = +z
section("cht_%s_section_x0.png" % tag, [1, 0, 0], [0, 0, 0], [-1, 0, 0], [0, 0, 1], (0.008, 0.010), 0.030,
        "Section x = 0 mm, seen from the nose (aircraft left on the right). %s. Peak %.1f C" % (head, peak),
        [("MaixCAM and SoC", 28 * mm, -4.5 * mm), ("Matrix", -4 * mm, -4.5 * mm), ("front pack", -8 * mm, 26 * mm),
         ("carrier", -40 * mm, -4.5 * mm), ("XIAO", -44 * mm, 26 * mm), ("-y", -70 * mm, 30 * mm),
         ("+y", 66 * mm, 30 * mm)])
# y = 2 mm, from the aircraft's right: look +y, up +z, right = +x (nose right)
section("cht_%s_section_y2.png" % tag, [0, 1, 0], [0, 0.002, 0], [0, 1, 0], [0, 0, 1], (0.006, 0.010), 0.036,
        "Section y = 2 mm (Matrix centre), seen from the right, nose right. %s" % head,
        [("rear pack", -50 * mm, 26 * mm), ("front pack", 20 * mm, 26 * mm), ("Matrix", -6 * mm, -4.5 * mm),
         ("flow sensor", 28 * mm, -4.5 * mm), ("camera", 60 * mm, 26 * mm), ("tail", -86 * mm, 30 * mm),
         ("nose", 72 * mm, 30 * mm)])
# z = 5.3 mm, from above: look -z, up +x, right = -y (nose up)
section("cht_%s_section_z5.png" % tag, [0, 0, 1], [0, 0, 0.0053], [0, 0, -1], [1, 0, 0], (0.022, -0.010), 0.095,
        "Section z = 5.3 mm (Matrix board), seen from above, nose up. %s" % head,
        [("Matrix", -10 * mm, 19 * mm), ("caps", 17 * mm, 6 * mm), ("MaixCAM arm", -58 * mm, 0 * mm),
         ("carrier arm", 30 * mm, 0 * mm), ("rotor column, not modelled", 18 * mm, 40 * mm),
         ("nose", -45 * mm, 70 * mm)], size=(2000, 1600))
print("peak", peak, "scale", room, hi)
