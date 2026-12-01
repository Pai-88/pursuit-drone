"""ParaView (pvbatch) line charts for rotor_model: validation against UIUC, convergence, and the Gemfan rpm sweep.

    pvbatch pv_charts.py validation PROP       figs/validation_PROP.png   (tables figs/data/val_PROP_*.csv)
    pvbatch pv_charts.py convergence CASE      figs/convergence_CASE.png  (cases/CASE/convergence.csv)
    pvbatch pv_charts.py sweep PROP            figs/sweep_PROP.png        (figs/data/sweep_PROP.csv)

Plain white charts, axis titles with units, a legend, measured data as markers, CFD as markers joined by a line.
"""
import os
import sys

from paraview.simple import (CSVReader, CreateView, Show, SaveScreenshot, CreateLayout, AssignViewToLayout,
                             PlotData)  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGS = os.path.join(ROOT, "figs")
DATA = os.path.join(FIGS, "data")
FONT = 18
BLACK, BLUE, RED = ["0", "0", "0"], ["0.0", "0.25", "0.75"], ["0.80", "0.10", "0.10"]


def chart(xtitle, ytitle, logy=False):
    v = CreateView("XYChartView")
    v.ViewSize = [900, 650]
    v.ShowLegend = 1
    v.LegendLocation = "TopRight"
    v.LegendFontSize = FONT
    v.BottomAxisTitle, v.LeftAxisTitle = xtitle, ytitle
    for ax in ("Bottom", "Left"):
        setattr(v, ax + "AxisTitleFontSize", FONT)
        setattr(v, ax + "AxisLabelFontSize", FONT - 2)
        setattr(v, ax + "AxisTitleBold", 0)
    v.LeftAxisLogScale = 1 if logy else 0
    for p, val in (("UseColorPaletteForBackground", 0), ("Background", [1, 1, 1])):
        try:
            setattr(v, p, val)
        except AttributeError:
            pass
    return v


def series(view, csv, x, y, label, color, line=True, marker=4, size=10):
    r = CSVReader(FileName=[csv])
    d = Show(r, view, "XYChartRepresentation")
    d.UseIndexForXAxis = 0
    d.XArrayName = x
    d.SeriesVisibility = [y]
    d.SeriesLabel = [y, label]
    d.SeriesColor = [y] + color
    d.SeriesLineStyle = [y, "1" if line else "0"]
    d.SeriesLineThickness = [y, "2"]
    d.SeriesMarkerStyle = [y, str(marker)]
    d.SeriesMarkerSize = [y, str(size)]
    return d


def save(views, fn, size):
    lay = CreateLayout("l")
    if len(views) == 1:
        AssignViewToLayout(view=views[0], layout=lay, hint=0)
    else:
        lay.SplitHorizontal(0, 0.5)
        AssignViewToLayout(view=views[0], layout=lay, hint=1)
        AssignViewToLayout(view=views[1], layout=lay, hint=2)
    SaveScreenshot(fn, lay, ImageResolution=size, OverrideColorPalette="WhiteBackground")
    print("wrote", fn)


def validation(prop):
    meas = os.path.join(DATA, "val_%s_uiuc.csv" % prop)
    cfd = os.path.join(DATA, "val_%s_cfd.csv" % prop)
    import csv
    views = []
    for q, unit in (("CT", "CT = T / (rho n^2 D^4) (-)"), ("CP", "CP = P / (rho n^3 D^5) (-)")):
        v = chart("rotational speed (rev/min)", unit)
        series(v, meas, "rpm", q, "UIUC measured", BLACK, line=False, marker=4)
        series(v, cfd, "rpm", q, "CFD rotorDisk", BLUE, line=True, marker=3)
        top = max(float(r[q]) for fn in (meas, cfd) for r in csv.DictReader(open(fn)))
        v.LeftAxisUseCustomRange = 1                              # zero-based axes
        v.LeftAxisRangeMinimum, v.LeftAxisRangeMaximum = 0.0, 1.25 * top
        v.BottomAxisUseCustomRange = 1
        v.BottomAxisRangeMinimum, v.BottomAxisRangeMaximum = 0.0, 30000.0
        views.append(v)
    save(views, os.path.join(FIGS, "validation_%s.png" % prop), [1800, 650])


def convergence(case):
    csv = os.path.join(ROOT, "cases", case, "convergence.csv")
    v1 = chart("iteration (-)", "initial residual (-)", logy=True)
    cols = (("res_Ux", "Ux", ["0", "0", "0"]), ("res_Uz", "Uz", ["0.0", "0.25", "0.75"]), ("res_p", "p", ["0.8", "0.1", "0.1"]),
            ("res_k", "k", ["0.1", "0.55", "0.1"]), ("res_omega", "omega", ["0.55", "0.35", "0.0"]))
    r = CSVReader(FileName=[csv])
    d = Show(r, v1, "XYChartRepresentation")
    d.UseIndexForXAxis = 0
    d.XArrayName = "iteration"
    d.SeriesVisibility = [c[0] for c in cols]
    d.SeriesLabel = sum([[c[0], c[1]] for c in cols], [])
    d.SeriesColor = sum([[c[0]] + c[2] for c in cols], [])
    d.SeriesLineThickness = sum([[c[0], "2"] for c in cols], [])
    d.SeriesMarkerStyle = sum([[c[0], "0"] for c in cols], [])
    v2 = chart("iteration (-)", "thrust (N)")
    series(v2, csv, "iteration", "thrust_N", "rotorDisk effective lift", BLUE, line=True, marker=0)
    save([v1, v2], os.path.join(FIGS, "convergence_%s.png" % case), [1800, 650])


def sweep(prop):
    csv = os.path.join(DATA, "sweep_%s.csv" % prop)
    v1 = chart("rotational speed (rev/min)", "thrust (N)")
    series(v1, csv, "rpm", "thrust_N", "CFD rotorDisk", BLUE, line=True, marker=3)
    v2 = chart("rotational speed (rev/min)", "shaft power (W)")
    series(v2, csv, "rpm", "power_W", "CFD rotorDisk", BLUE, line=True, marker=3)
    save([v1, v2], os.path.join(FIGS, "sweep_%s.png" % prop), [1800, 650])


if __name__ == "__main__":
    {"validation": validation, "convergence": convergence, "sweep": sweep}[sys.argv[1]](sys.argv[2])
