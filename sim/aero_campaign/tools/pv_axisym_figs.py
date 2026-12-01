# Ground and ceiling effect of the lip duct (axisymmetric cases): ParaView field figures and charts.
#
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_axisym_figs.py <out dir> FIG
#
# FIG: ground_fields, ceiling_fields, ground_chart, ceiling_chart, mesh_chart. One figure per process (textures are lost
# after a few layouts in one pvbatch process). House style of sim/duct_cfd/fig_paraview/pv_record.py: white paper,
# Arial, framed section windows, millimetre axes on the left and bottom, Turbo for speed, charts as XYChartView with
# sizes only. In the field figures z is the height above the rotor plane and r the radius, mm; the air moves down.
import csv
import json
import math
import os
import shutil
import sys
import tempfile

from paraview.simple import *  # noqa: F401,F403
from paraview import servermanager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
RHO = 1.2
FONT = "Arial"
INK = [0.10, 0.10, 0.10]
MARGIN = dict(left=0.21, right=0.20, bottom=0.12, top=0.07)
TOMM = "-1000*coordsX*iHat+1000*coordsY*jHat+1000*coordsZ*kHat"
COL = {"open_r1": ["0.55", "0.55", "0.55"], "open_r15": ["0.10", "0.10", "0.10"],
       "lip_r1": ["0.45", "0.62", "0.85"], "lip_r15": ["0.08", "0.30", "0.65"], "calc": ["0.70", "0.15", "0.15"]}


def leaf(ds):
    while ds is not None and ds.IsA("vtkCompositeDataSet"):
        it = ds.NewIterator()
        it.InitTraversal()
        ds = it.GetCurrentDataObject() if not it.IsDoneWithTraversal() else None
    return ds


def load(case):
    src = os.path.join(ROOT, case)
    d = tempfile.mkdtemp(prefix="pvax_")
    for name in os.listdir(src):
        os.symlink(os.path.join(src, name), os.path.join(d, name))
    foam = os.path.join(d, "c.foam")
    open(foam, "w").close()
    r = OpenFOAMReader(FileName=foam)
    r.MeshRegions = ["internalMesh"]
    r.CellArrays = ["U", "p"]
    r.Createcelltopointfiltereddata = 1
    r.UpdatePipelineInformation()
    t = max(r.TimestepValues) if r.TimestepValues else 0.0
    vol = ExtractBlock(Input=r, Selectors=["//internalMesh"])
    geo = Calculator(Input=vol, CoordinateResults=1, Function=TOMM)
    u2d = Calculator(Input=geo, ResultArrayName="U2D", Function="-U_X*iHat+U_Y*jHat")
    sp = Calculator(Input=u2d, ResultArrayName="speed", Function="mag(U)")
    wd = Calculator(Input=sp, ResultArrayName="w_down", Function="U_X")
    pa = Calculator(Input=wd, ResultArrayName="p_Pa", Function="p*%g" % RHO)
    sl = Slice(Input=pa)
    sl.SliceType = "Plane"
    sl.SliceType.Origin = [0, 0, 0]
    sl.SliceType.Normal = [0, 0, 1]
    sl.Triangulatetheslice = 0
    sl.UpdatePipeline(t)
    return dict(dir=d, slice=sl, time=t, case=json.load(open(os.path.join(src, "case.json"))))


def window(src, win):
    r0, r1, z0, z1 = win
    c = Clip(Input=src)
    c.ClipType = "Box"
    c.ClipType.Position = [z0, r0, -5.0]
    c.ClipType.Length = [z1 - z0, r1 - r0, 10.0]
    c.Invert = 1
    c.Exact = 1
    return c


def solid(rep, color):
    try:
        ColorBy(rep, None)
    except RuntimeError:
        rep.ColorArrayName = ["POINTS", ""]
    rep.AmbientColor = color
    rep.DiffuseColor = color


def render_view(w, h):
    v = CreateView("RenderView")
    v.ViewSize = [w, h]
    v.UseColorPaletteForBackground = 0
    v.Background = [1, 1, 1]
    v.OrientationAxesVisibility = 0
    v.CameraParallelProjection = 1
    return v


def place(v, w, h, win, left, right, bottom, top):
    r0, r1, z0, z1 = win
    Render(v)
    cam = v.GetActiveCamera()
    fx, fy = 1.0 - left - right, 1.0 - bottom - top
    aspect = w / float(h)
    s = max((z1 - z0) / (2.0 * fy), (r1 - r0) / (2.0 * fx * aspect))
    rc, zc = 0.5 * (r0 + r1), 0.5 * (z0 + z1)
    rc -= (0.5 * (left + 1.0 - right) - 0.5) * 2.0 * s * aspect
    zc -= (0.5 * (bottom + 1.0 - top) - 0.5) * 2.0 * s
    cam.SetFocalPoint(zc, rc, 0.0)
    cam.SetPosition(zc, rc, -500.0)
    cam.SetViewUp(1.0, 0.0, 0.0)
    cam.SetParallelScale(s)
    Render(v)


def fit_height(w, win, m):
    r0, r1, z0, z1 = win
    return int(round(w * (1 - m["left"] - m["right"]) / (r1 - r0) * (z1 - z0) / (1 - m["bottom"] - m["top"]) / 10) * 10)


def axes(rep, v, win, step, size=28, rstep=None):
    r0, r1, z0, z1 = win
    g = rep.DataAxesGrid
    g.GridAxesVisibility = 1
    g.XTitle, g.YTitle, g.ZTitle = "", "", ""        # the height title goes above the axis (text below)
    for a in ("X", "Y"):
        setattr(g, f"{a}TitleColor", INK)
        setattr(g, f"{a}LabelColor", INK)
        setattr(g, f"{a}TitleFontFamily", FONT)
        setattr(g, f"{a}LabelFontFamily", FONT)
        setattr(g, f"{a}TitleBold", 0)
        setattr(g, f"{a}LabelBold", 0)
        setattr(g, f"{a}TitleFontSize", size + 2)
        setattr(g, f"{a}LabelFontSize", size)
    g.GridColor = INK
    g.ShowGrid = 0
    g.FacesToRender = 32
    g.AxesToLabel = 3
    g.UseCustomBounds = 1
    g.CustomBounds = [z0, z1, r0, r1, 0.0, 0.0]
    g.XAxisUseCustomLabels = 1
    g.XAxisLabels = [float(z) for z in range(int(math.ceil(z0 / step) * step), int(z1) + 1, step)]
    g.YAxisUseCustomLabels = 1
    rs = rstep or step
    g.YAxisLabels = [float(r) for r in range(int(math.ceil(r0 / rs) * rs), int(r1) + 1, rs)]
    t = Text(Text="Radius r (mm)")
    d = Show(t, v)
    d.Color = INK
    d.FontFamily = FONT
    d.FontSize = size + 2
    d.WindowLocation = "Lower Center"
    ty = Text(Text="Height z (mm)")
    dy = Show(ty, v)
    dy.Color = INK
    dy.FontFamily = FONT
    dy.FontSize = size + 2
    dy.WindowLocation = "Any Location"
    dy.Position = [0.015, 1.0 - MARGIN["top"] + 0.012]


def outline(src, v):
    o = Outline(Input=src)
    d = Show(o, v)
    solid(d, INK)
    d.LineWidth = 1.5
    fe = FeatureEdges(Input=src)
    fe.BoundaryEdges, fe.FeatureEdges, fe.NonManifoldEdges, fe.ManifoldEdges = 1, 0, 0, 0
    e = Show(fe, v)
    solid(e, INK)
    e.LineWidth = 2.0


def panel_title(v, text, size=32):
    t = Text(Text=text)
    d = Show(t, v)
    d.Color = INK
    d.FontFamily = FONT
    d.FontSize = size
    d.WindowLocation = "Upper Center"


def speed_lut(vmax):
    lut = GetColorTransferFunction("speed")
    lut.ApplyPreset("Turbo", True)
    lut.RescaleTransferFunction(0.0, vmax)
    lut.AutomaticRescaleRangeMode = "Never"
    return lut


def scalar_bar(lut, v, title, labels, size=28):
    b = GetScalarBar(lut, v)
    b.Title = title
    b.ComponentTitle = ""
    b.TitleColor = INK
    b.LabelColor = INK
    b.TitleFontFamily = FONT
    b.LabelFontFamily = FONT
    b.TitleBold = 0
    b.LabelBold = 0
    b.TitleFontSize = size + 2
    b.LabelFontSize = size
    b.Orientation = "Vertical"
    b.WindowLocation = "Any Location"
    b.Position = [0.84, 0.17]
    b.ScalarBarLength = 0.68
    b.AddRangeLabels = 1
    b.RangeLabelFormat = "{:.0f}"
    b.AutomaticLabelFormat = 0
    b.LabelFormat = "{:.0f}"
    b.UseCustomLabels = 1
    lo, hi = lut.RGBPoints[0], lut.RGBPoints[-4]
    b.CustomLabels = [float(x) for x in labels if lo + 1e-6 < x < hi - 1e-6]
    b.Visibility = 1


def flux_seeds(c, z, r0, r1, dq, n=800):
    pl = PlotOverLine(Input=c["slice"])
    pl.Point1 = [z, r0, 0.0]
    pl.Point2 = [z, r1, 0.0]
    pl.SamplingPattern = "Sample Uniformly"
    pl.Resolution = n
    pl.UpdatePipeline(c["time"])
    d = leaf(servermanager.Fetch(pl))
    pts, w = d.GetPoints(), d.GetPointData().GetArray("w_down")
    rr = [pts.GetPoint(i)[1] for i in range(d.GetNumberOfPoints())]
    ww = [w.GetValue(i) if w.GetValue(i) == w.GetValue(i) else 0.0 for i in range(d.GetNumberOfPoints())]
    q, seeds, target = 0.0, [], 0.5 * dq
    for i in range(1, len(rr)):
        ra, rb = rr[i - 1] * 1e-3, rr[i] * 1e-3
        dqi = math.pi * (ww[i - 1] * ra + ww[i] * rb) * (rb - ra)
        if dqi > 0:
            while q + dqi >= target:
                f = (target - q) / dqi
                seeds.append([z, rr[i - 1] + f * (rr[i] - rr[i - 1]), 0.0])
                target += dq
            q += dqi
    Delete(pl)
    return seeds


def streamlines(c, v, win, seeds, maxlen=2000.0):
    src = PolyLineSource(Points=[x for p in seeds for x in p])
    st = StreamTracerWithCustomSource(Input=c["slice"], SeedSource=src)
    st.Vectors = ["POINTS", "U2D"]
    st.SurfaceStreamlines = 1
    st.MaximumStreamlineLength = maxlen
    st.IntegrationDirection = "BOTH"
    tr = Transform(Input=window(st, win))
    tr.Transform.Translate = [0, 0, -1.0]
    s = Show(tr, v)
    solid(s, [1, 1, 1])
    s.LineWidth = 1.6


def save_layout(path, views, w, h):
    lay = CreateLayout(os.path.basename(path))
    cells = [0]
    n = len(views)
    if n > 1:
        cell, cells = 0, []
        for i in range(n - 1):
            left = lay.SplitHorizontal(cell, 1.0 / (n - i))
            cells.append(left)
            cell = left + 1
        cells.append(cell)
    for c_, v in zip(cells, views):
        lay.AssignView(c_, v)
    lay.SetSize(w, h)
    SaveScreenshot(path, lay, ImageResolution=[w, h], TransparentBackground=0)
    return path


def field_panels(out, name, cases, titles, win, step, rstep, seed_z, dq, vmax):
    lut = speed_lut(vmax)
    w = 1000
    h = fit_height(w, win, MARGIN)
    views, loaded = [], []
    for case, title in zip(cases, titles):
        c = load(case)
        loaded.append(c)
        v = render_view(w, h)
        win_c = window(c["slice"], win)
        d = Show(win_c, v)
        ColorBy(d, ("POINTS", "speed"))
        d.LookupTable = lut
        d.SetScalarBarVisibility(v, False)
        outline(win_c, v)
        streamlines(c, v, win, flux_seeds(c, seed_z, c["case"]["hub"] + 0.01, win[1], dq))
        panel_title(v, title)
        axes(d, v, win, step, rstep=rstep)
        place(v, w, h, win, **MARGIN)
        views.append(v)
    lut = speed_lut(vmax)
    scalar_bar(lut, views[-1], "Air speed (m/s)", range(0, int(vmax) + 1, 4))
    p = save_layout(os.path.join(out, name), views, w * len(views), h)
    for c in loaded:
        shutil.rmtree(c["dir"], ignore_errors=True)
    return p


def chart(w, h, title, left, bottom):
    cv = CreateView("XYChartView")
    cv.ViewSize = [w, h]
    cv.ChartTitle = title
    cv.ChartTitleFontSize = 30
    cv.ChartTitleBold = 0
    cv.LeftAxisTitle = left
    cv.BottomAxisTitle = bottom
    for a in ("LeftAxisTitle", "BottomAxisTitle"):
        setattr(cv, a + "FontSize", 28)
        setattr(cv, a + "Bold", 0)
    for a in ("LeftAxisLabel", "BottomAxisLabel"):
        setattr(cv, a + "FontSize", 24)
    cv.ShowLegend = 1
    cv.LegendFontSize = 24
    return cv


def axis(cv, side, lo, hi, step, fmt="%g"):
    setattr(cv, side + "AxisUseCustomRange", 1)
    setattr(cv, side + "AxisRangeMinimum", float(lo))
    setattr(cv, side + "AxisRangeMaximum", float(hi))
    setattr(cv, side + "AxisUseCustomLabels", 1)
    k0 = int(math.ceil(lo / step - 1e-9))
    vals = [k * step for k in range(k0, int(math.floor(hi / step + 1e-9)) + 1)]
    setattr(cv, side + "AxisLabels", [x for v in vals for x in ("%g" % v, fmt % v)])


def table(tmp, name, cols, rows):
    path = os.path.join(tmp, name + ".csv")
    with open(path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(cols)
        wr.writerows(rows)
    return CSVReader(FileName=[path])


def series(src, cv, x, name, color, width=4, style=1, marker=0, msize=12):
    rep = Show(src, cv, "XYChartRepresentation")
    rep.UseIndexForXAxis = 0
    rep.XArrayName = x
    rep.SeriesVisibility = [name]
    rep.SeriesColor = [name] + color
    rep.SeriesLineThickness = [name, str(width)]
    rep.SeriesLineStyle = [name, str(style)]
    rep.SeriesMarkerStyle = [name, str(marker)]
    rep.SeriesMarkerSize = [name, str(msize)]
    return rep


def ground_chart(out, tmp):
    rows = list(csv.DictReader(open(os.path.join(DATA, "ax_ground.csv"))))
    w, h = 1800, 1150
    cv = chart(w, h, "Thrust at the free-air power against the rotor's height above the floor (simulation, wedge)",
               "Thrust in ground effect / thrust in free air", "Height of the blade plane above the floor, z / R")
    zz = [0.30 + 0.02 * k for k in range(236)]
    cbn = "Cheeseman and Bennett (calculation), open rotor"
    series(table(tmp, "cb", ["zR", cbn], [[z, 1.0 / (1.0 - (1.0 / (4 * z)) ** 2)] for z in zz]), cv, "zR", cbn,
           COL["calc"], width=3, style=2)
    lo = 0.95
    for rotor, key in (("open", "open"), ("lip duct", "lip")):
        for mesh, lab in (("r1", "coarse mesh"), ("r15", "fine mesh")):
            sel = sorted([r for r in rows if r["rotor"] == rotor and r["mesh"] == mesh], key=lambda r: float(r["z_over_R"]))
            if not sel:
                continue
            nm = "%s, %s" % ("Open rotor" if rotor == "open" else "Lip duct", lab)
            series(table(tmp, key + mesh, ["zR", nm], [[r["z_over_R"], r["T_ratio_equal_power"]] for r in sel]),
                   cv, "zR", nm, COL[key + "_" + mesh], width=3, marker=4, msize=14)
            lo = min([lo] + [float(r["T_ratio_equal_power_lo"]) for r in sel])
            wide = [r for r in sel if float(r["T_ratio_equal_power_hi"]) - float(r["T_ratio_equal_power_lo"]) > 0.01]
            if wide:
                rn = "%s, range over the last 500 iterations" % nm
                pts = [[r["z_over_R"], r["T_ratio_equal_power_" + e]] for r in wide for e in ("lo", "hi")]
                series(table(tmp, key + mesh + "rg", ["zR", rn], pts), cv, "zR", rn, COL[key + "_" + mesh],
                       width=1, style=0, marker=2, msize=18)
    cv.LegendLocation = "TopRight"
    axis(cv, "Left", math.floor((lo - 0.01) * 20) / 20, 1.40, 0.05, "%.2f")
    axis(cv, "Bottom", 0, 5, 0.5)
    Render(cv)
    return save_layout(os.path.join(out, "cfd_ground_effect.png"), [cv], w, h)


def ceiling_chart(out, tmp):
    rows = list(csv.DictReader(open(os.path.join(DATA, "ax_ceiling.csv"))))
    w, h = 1800, 1150
    cv = chart(w, h, "Pull towards a ceiling: thrust at the free-air power against the gap (simulation, wedge)",
               "Thrust below a ceiling / thrust in free air", "Gap from the lip top to the ceiling, in rotor diameters")
    dd = [0.20 + 0.01 * k for k in range(110)]
    hn = "Hsiao and Chirarattananon (calculation), open rotor"
    series(table(tmp, "hc", ["gD", hn], [[g, (0.5 + 0.5 * math.sqrt(1 + (25.4 / (g * 50.8 + 3.5)) ** 2 / 8)) ** (2 / 3)]
                                          for g in dd]), cv, "gD", hn, COL["calc"], width=3, style=2)
    for mesh, lab in (("r1", "coarse mesh"), ("r15", "fine mesh")):
        sel = sorted([r for r in rows if r["mesh"] == mesh], key=lambda r: float(r["lip_to_ceiling_D"]))
        if not sel:
            continue
        nm = "Lip duct, %s" % lab
        series(table(tmp, "c" + mesh, ["gD", nm], [[r["lip_to_ceiling_D"], r["T_ratio_equal_power"]] for r in sel]),
               cv, "gD", nm, COL["lip_" + mesh], width=3, marker=4, msize=14)
    cv.LegendLocation = "TopRight"
    axis(cv, "Left", 0.98, 1.20, 0.02, "%.2f")
    axis(cv, "Bottom", 0, 1.3, 0.1, "%.1f")
    Render(cv)
    return save_layout(os.path.join(out, "cfd_ceiling_effect.png"), [cv], w, h)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    fig = sys.argv[2]
    tmp = tempfile.mkdtemp(prefix="pvaxc_")
    try:
        if fig == "ground_fields":
            p = field_panels(out, "cfd_ground_fields.png",
                             ["ax_d_free_r15", "ax_d_floor_h025_r15", "ax_d_floor_h050_r15", "ax_d_floor_h100_r15"],
                             ["Free air", "Exit 0.25 D above the floor", "Exit 0.5 D", "Exit 1 D"],
                             (0.0, 90.0, -65.0, 20.0), 10, 20, 15.0, 1.40e-3, 20.0)
        elif fig == "ceiling_fields":
            p = field_panels(out, "cfd_ceiling_fields.png",
                             ["ax_d_free_r15", "ax_d_ceil_c025_r15", "ax_d_ceil_c050_r15", "ax_d_ceil_c100_r15"],
                             ["Free air", "Lip 0.25 D below the ceiling", "0.5 D", "1 D"],
                             (0.0, 90.0, -40.0, 56.0), 10, 20, -35.0, 1.40e-3, 20.0)
        elif fig == "ground_chart":
            p = ground_chart(out, tmp)
        elif fig == "ceiling_chart":
            p = ceiling_chart(out, tmp)
        print("PV_AX", p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
