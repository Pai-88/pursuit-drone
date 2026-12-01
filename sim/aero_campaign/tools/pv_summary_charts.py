# The two summary charts of the guard study, remade as ParaView charts (XYChartView) in the house style.
#
#   python3 sim/aero_campaign/tools/prep_summary_data.py           (tables from the stored cases and the study results)
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_summary_charts.py <out dir>
#
# Writes chart_cfd_validation.png and chart_guard_study.png. (This build's vector export of chart views fails in
# pvbatch; the PDFs beside them are the same ParaView images wrapped by macOS sips.)
# Chart text: sizes only (in pvbatch, chart text vanishes when its font family or colour is set).
import csv
import json
import os
import shutil
import sys
import tempfile

from paraview.simple import *  # noqa: F401,F403

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
INK = ["0.10", "0.10", "0.10"]
GREY = ["0.55", "0.55", "0.55"]
LIGHT = ["0.75", "0.75", "0.75"]
BLUE = ["0.08", "0.30", "0.65"]


def chart(w, h, title, left, bottom):
    cv = CreateView("XYChartView")
    cv.ViewSize = [w, h]
    cv.ChartTitle = title
    cv.ChartTitleFontSize = 30
    cv.ChartTitleBold = 0
    cv.LeftAxisTitle = left
    cv.BottomAxisTitle = bottom
    for a in ("LeftAxisTitle", "BottomAxisTitle", "RightAxisTitle"):
        setattr(cv, a + "FontSize", 28)
        setattr(cv, a + "Bold", 0)
    for a in ("LeftAxisLabel", "BottomAxisLabel", "RightAxisLabel"):
        setattr(cv, a + "FontSize", 24)
    return cv


def axis(cv, side, lo, hi, ticks, texts=None):
    setattr(cv, side + "AxisUseCustomRange", 1)
    setattr(cv, side + "AxisRangeMinimum", float(lo))
    setattr(cv, side + "AxisRangeMaximum", float(hi))
    setattr(cv, side + "AxisUseCustomLabels", 1)
    texts = texts or ["%g" % t for t in ticks]
    setattr(cv, side + "AxisLabels", [x for t, s in zip(ticks, texts) for x in ("%g" % t, s)])


def table(tmp, name, cols, rows):
    path = os.path.join(tmp, name + ".csv")
    with open(path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(cols)
        wr.writerows(rows)
    return CSVReader(FileName=[path])


def series(src, cv, x, name, color, width=4, style=1, marker=0, msize=10, corner=0):
    rep = Show(src, cv, "XYChartRepresentation")
    rep.UseIndexForXAxis = 0
    rep.XArrayName = x
    rep.SeriesVisibility = [name]
    rep.SeriesColor = [name] + color
    rep.SeriesLineThickness = [name, str(width)]
    rep.SeriesLineStyle = [name, str(style)]
    rep.SeriesMarkerStyle = [name, str(marker)]
    rep.SeriesMarkerSize = [name, str(msize)]
    if corner:
        rep.SeriesPlotCorner = [name, str(corner)]
    return rep


def save(cv, path, w, h):
    lay = CreateLayout(os.path.basename(path))
    lay.AssignView(0, cv)
    lay.SetSize(w, h)
    SaveScreenshot(path, lay, ImageResolution=[w, h], TransparentBackground=0)
    return [path]


def validation(out, tmp):
    rows = list(csv.DictReader(open(os.path.join(DATA, "chart_cfd_validation.csv"))))
    pm = float(rows[0]["P_mom"])
    w, h = 1700, 1050
    exc = ", ".join("+%.1f" % float(r["excess_pct"]) for r in rows)
    cv = chart(w, h, "Open rotor, %.3f N of thrust on the disk: induced power against mesh size" % 0.2379,
               "Induced power (W)", "Mesh size (thousand cells)")
    sim = "Actuator-disk simulation, face-flux power (%s %% over theory)" % exc
    t1 = table(tmp, "sim", ["kcells", sim], [[r["kcells"], r["P_flux"]] for r in rows])
    series(t1, cv, "kcells", sim, BLUE, width=4, marker=4, msize=14)
    mt = "Momentum theory for the same loading, %.3f W" % pm
    t2 = table(tmp, "mom", ["kcells", mt], [[0.0, pm], [100.0, pm]])
    series(t2, cv, "kcells", mt, GREY, width=3, style=2)
    cv.ShowLegend = 1
    cv.LegendFontSize = 24
    cv.LegendLocation = "TopRight"
    axis(cv, "Left", 1.74, 1.90, [1.74 + 0.02 * k for k in range(9)], ["%.2f" % (1.74 + 0.02 * k) for k in range(9)])
    axis(cv, "Bottom", 0, 100, [0, 20, 40, 60, 80, 100])
    Render(cv)
    return save(cv, os.path.join(out, "chart_cfd_validation.png"), w, h), rows


def guard(out, tmp):
    rows = list(csv.DictReader(open(os.path.join(DATA, "chart_guard_study.csv"))))
    n = len(rows)
    w, h = 2000, 1350
    cv = chart(w, h, "Model estimate (not a simulation): median and 10th to 90th percentile of the endurance change",
               "", "Endurance change against the plain ring (%)")
    cv.RightAxisTitle = "Chance of beating the plain ring"
    for r in rows:
        k = int(r["rank"])
        col = BLUE if "chosen" in r["label"] else (LIGHT if "reference only" in r["label"] else GREY)
        nm = "w%d" % k
        t = table(tmp, nm, ["x", nm], [[r["p10"], k], [r["p90"], k]])
        series(t, cv, "x", nm, col, width=5)
    for tag, sel, col in (("Median", lambda r: "chosen" not in r["label"] and "reference only" not in r["label"], INK),
                          ("Chosen", lambda r: "chosen" in r["label"], BLUE),
                          ("Reference", lambda r: "reference only" in r["label"], LIGHT)):
        t = table(tmp, tag, ["x", tag], [[r["p50"], r["rank"]] for r in rows if sel(r)])
        series(t, cv, "x", tag, col, width=1, style=0, marker=4, msize=18)
    t0 = table(tmp, "zero", ["x", "zero"], [[0.0, 0.4], [0.0, n + 0.6]])
    series(t0, cv, "x", "zero", GREY, width=2)
    tr = table(tmp, "right", ["x", "right"], [[0.0, 0.4], [0.0, n + 0.6]])
    series(tr, cv, "x", "right", ["1", "1", "1"], width=0, style=0, corner=1)        # puts the right axis up
    cv.ShowLegend = 0
    ticks = [int(r["rank"]) for r in rows]
    axis(cv, "Left", 0.4, n + 0.6, ticks, [r["label"] for r in rows])
    axis(cv, "Right", 0.4, n + 0.6, ticks, ["n/a" if "baseline" in r["label"] else "%.2f" % float(r["p_better"])
                                            for r in rows])
    axis(cv, "Bottom", -10, 25, [-10, -5, 0, 5, 10, 15, 20, 25])
    Render(cv)
    return save(cv, os.path.join(out, "chart_guard_study.png"), w, h), rows


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    which = sys.argv[2:] or ["validation", "guard"]
    tmp = tempfile.mkdtemp(prefix="pv_charts_")
    info = {}
    try:
        if "validation" in which:
            info["validation"], _ = validation(out, tmp)
        if "guard" in which:
            info["guard"], _ = guard(out, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("PV_CHARTS", json.dumps(info))
