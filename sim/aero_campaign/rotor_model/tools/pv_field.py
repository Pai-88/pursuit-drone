"""ParaView (pvbatch) field figure of a rotor_model case: |U| on the plane through the rotor axis (y = 0+), filled
contour bands of one sequential map, scalar bar in m/s, axes in mm, case name and condition as the only text.

    pvbatch pv_field.py CASE "condition text" [xmax_R zmin_R zmax_R]   -> figs/field_CASE.png
"""
import os
import sys

from paraview.simple import (OpenFOAMReader, Slice, Transform, Calculator, Show, CreateView, GetColorTransferFunction,
                             GetScalarBar, Text, SaveScreenshot, ColorBy, GetOpacityTransferFunction,
                             UpdatePipeline)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT = 18


def main(case, cond, xr=2.0, z0=-4.0, z1=1.5):
    import json
    cdir = os.path.join(ROOT, "cases", case)
    R = json.load(open(os.path.join(cdir, "case.json")))["rotor_test"]["R"]
    foam = os.path.join(cdir, "case.foam")
    open(foam, "a").close()
    rd = OpenFOAMReader(FileName=foam)
    rd.MeshRegions = ["internalMesh"]
    rd.CellArrays = ["U"]
    rd.UpdatePipelineInformation()
    t = max(rd.TimestepValues) if rd.TimestepValues else 0
    UpdatePipeline(time=t, proxy=rd)
    sl = Slice(Input=rd)
    sl.SliceType = "Plane"
    sl.SliceType.Origin = [0, 1e-7, 0]
    sl.SliceType.Normal = [0, 1, 0]
    mg = Calculator(Input=sl)                                 # |U| before the transform (scalars are not scaled)
    mg.AttributeType = "Cell Data"
    mg.ResultArrayName = "Umag"
    mg.Function = "mag(U)"
    calc = Transform(Input=mg)
    calc.Transform.Scale = [1000, 1000, 1000]                 # metres to mm for the axes
    v = CreateView("RenderView")
    v.ViewSize = [1200, 1300]
    v.OrientationAxesVisibility = 0
    for p, val in (("UseColorPaletteForBackground", 0), ("Background", [1, 1, 1])):
        try:
            setattr(v, p, val)
        except AttributeError:
            pass
    d = Show(calc, v)
    ColorBy(d, ("CELLS", "Umag"))
    lut = GetColorTransferFunction("Umag")
    lut.ApplyPreset("Viridis", True)
    lut.Discretize = 1
    lut.NumberOfTableValues = 14
    import paraview.servermanager as sm
    rng = calc.CellData["Umag"].GetRange()
    lut.RescaleTransferFunction(0.0, rng[1])
    GetOpacityTransferFunction("Umag").RescaleTransferFunction(0.0, rng[1])
    bar = GetScalarBar(lut, v)
    bar.Title = "velocity magnitude (m/s)"
    bar.RangeLabelFormat = "%-#.1f"
    bar.ComponentTitle = ""
    bar.TitleColor = bar.LabelColor = [0, 0, 0]
    bar.TitleFontSize = FONT
    bar.LabelFontSize = FONT - 2
    bar.Visibility = 1
    bar.WindowLocation = "Any Location"
    bar.Position = [0.90, 0.25]
    bar.ScalarBarLength = 0.5
    d.SetScalarBarVisibility(v, True)
    d.DataAxesGrid.GridAxesVisibility = 1
    g = d.DataAxesGrid
    g.XTitle, g.YTitle, g.ZTitle = "x (mm)", "y (mm)", "z (mm)"
    for a in ("X", "Y", "Z"):
        setattr(g, a + "TitleColor", [0, 0, 0])
        setattr(g, a + "LabelColor", [0, 0, 0])
        setattr(g, a + "TitleFontSize", FONT)
        setattr(g, a + "LabelFontSize", FONT - 2)
    g.GridColor = [0.3, 0.3, 0.3]
    g.ShowGrid = 0
    # crop to the rotor region: x in [-xr R, xr R], z in [z0 R, z1 R] (mm after the transform)
    from paraview.simple import Clip
    cl = Clip(Input=calc)
    cl.ClipType = "Box"
    cl.ClipType.Position = [-xr * R * 1000, -1.0, z0 * R * 1000]
    cl.ClipType.Length = [2 * xr * R * 1000, 2.0, (z1 - z0) * R * 1000]
    cl.Invert = 1
    try:
        cl.Crinkleclip = 0
        cl.Exact = 1
    except AttributeError:
        pass
    from paraview.simple import Hide
    Hide(calc, v)
    d2 = Show(cl, v)
    ColorBy(d2, ("CELLS", "Umag"))
    d2.SetScalarBarVisibility(v, True)
    d2.DataAxesGrid.GridAxesVisibility = 1
    g = d2.DataAxesGrid
    g.XTitle, g.YTitle, g.ZTitle = "x (mm)", "", "z (mm)"
    g.AxesToLabel = 1 + 4                                     # min-x and min-z edges only (bottom and left)
    for a in ("X", "Y", "Z"):
        setattr(g, a + "TitleColor", [0, 0, 0])
        setattr(g, a + "LabelColor", [0, 0, 0])
        setattr(g, a + "TitleFontSize", FONT)
        setattr(g, a + "LabelFontSize", FONT - 2)
    tx = Text(Text="%s: %s" % (case, cond))
    td = Show(tx, v)
    td.Color = [0, 0, 0]
    td.FontSize = FONT
    td.WindowLocation = "Upper Center"
    v.CameraParallelProjection = 1
    v.CameraPosition = [0, -1000, 0.5 * (z0 + z1) * R * 1000]
    v.CameraFocalPoint = [0, 0, 0.5 * (z0 + z1) * R * 1000]
    v.CameraViewUp = [0, 0, 1]
    v.ResetCamera(False)
    v.CameraParallelScale = 0.62 * (z1 - z0) * R * 1000
    out = os.path.join(ROOT, "figs", "field_%s.png" % case)
    SaveScreenshot(out, v, ImageResolution=[1200, 1300], OverrideColorPalette="WhiteBackground")
    print("wrote", out, "max |U| %.3f m/s" % rng[1])


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], *[float(x) for x in a[2:5]])
