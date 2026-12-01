# Charts of the 3D campaign, drawn in ParaView (XYBarChartView and XYChartView), from data/*.json and the cases'
# post.json files. House style: sizes only on chart text (in pvbatch, chart text vanishes when its font or colour is set).
#
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_charts3d.py <out dir> CHART
#
# CHART: duct_check (the 3D method against the wedge cases), hover_rotors, hover_download, forward, ground3d, wall
import csv
import json
import math
import os
import shutil
import sys
import tempfile

from paraview.simple import *  # noqa: F401,F403

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
BLUE = ["0.08", "0.30", "0.65"]
LBLUE = ["0.45", "0.62", "0.85"]
RED = ["0.70", "0.15", "0.15"]
GREY = ["0.55", "0.55", "0.55"]
INK = ["0.10", "0.10", "0.10"]


def post(name):
    p = os.path.join(ROOT, name, "post.json")
    return json.load(open(p)) if os.path.exists(p) else None


def view(kind, w, h, title, left, bottom, legend=True):
    cv = CreateView(kind)
    cv.ViewSize = [w, h]
    cv.ChartTitle = title
    cv.ChartTitleFontSize = 28
    cv.ChartTitleBold = 0
    cv.LeftAxisTitle = left
    cv.BottomAxisTitle = bottom
    for a in ("LeftAxisTitle", "BottomAxisTitle"):
        setattr(cv, a + "FontSize", 26)
        setattr(cv, a + "Bold", 0)
    for a in ("LeftAxisLabel", "BottomAxisLabel"):
        setattr(cv, a + "FontSize", 22)
    cv.ShowLegend = 1 if legend else 0
    cv.LegendFontSize = 22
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


def bars(src, cv, x, names, colors):
    rep = Show(src, cv, "XYBarChartRepresentation")
    rep.UseIndexForXAxis = 0
    rep.XArrayName = x
    rep.SeriesVisibility = names
    rep.SeriesColor = [v for n, c in zip(names, colors) for v in [n] + c]
    return rep


def line(src, cv, x, name, color, width=3, style=1, marker=0, msize=12):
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


def save(path, views, w, h):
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


def duct_check(out, tmp):
    """Guard (lip) thrust as a share of the disk thrust, and the force-cell power: wedge against 3D."""
    rows = []
    for lab, name, kind in (("Wedge, coarse", "ax_d_free_r1", "2d"), ("Wedge, fine", "ax_d_free_r15", "2d"),
                            ("3D bead duct, main", "iso_bead_m1", "3d"), ("3D bead duct, fine walls", "iso_bead_m2", "3d"),
                            ("3D CAD guard, main", "iso_guard_m1", "3d"), ("3D CAD guard, second", "iso_guard_m2", "3d")):
        p = post(name)
        if not p:
            continue
        if kind == "2d":
            share, pc = p.get("T_duct_mean", p["T_duct"]) / p["T_rotor"], p["P_cell_last"]
        else:
            d = list(p["rotors"].values())[0]
            share = p["groups"]["duct"]["F"][2] / d["T"]["mean"]
            pc = d["Pax"]["mean"]
        rows.append((lab, share * 100, pc))
    w, h = 1900, 1000
    v1 = view("XYBarChartView", w // 2, h, "Guard thrust, % of the disk thrust", "Guard thrust / disk thrust (%)", "",
              legend=False)
    t1 = table(tmp, "share", ["i", "Guard thrust share"], [[i + 1, r[1]] for i, r in enumerate(rows)])
    bars(t1, v1, "i", ["Guard thrust share"], [BLUE])
    axis(v1, "Bottom", 0.4, len(rows) + 0.6, [i + 1 for i in range(len(rows))], [r[0] for r in rows])
    axis(v1, "Left", 0, 14, [0, 2, 4, 6, 8, 10, 12, 14])
    v2 = view("XYBarChartView", w // 2, h, "Induced power from the force cells, W", "Power (W)", "", legend=False)
    t2 = table(tmp, "pow", ["i", "Power"], [[i + 1, r[2]] for i, r in enumerate(rows)])
    bars(t2, v2, "i", ["Power"], [GREY])
    axis(v2, "Bottom", 0.4, len(rows) + 0.6, [i + 1 for i in range(len(rows))], [r[0] for r in rows])
    axis(v2, "Left", 0, 3.5, [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5])
    for v in (v1, v2):
        v.BottomAxisLabelFontSize = 16
    Render(v1)
    Render(v2)
    json.dump(rows, open(os.path.join(DATA, "duct_check.json"), "w"), indent=1)
    return save(os.path.join(out, "cfd_duct_check.png"), [v1, v2], w, h)


def nice_ticks(lo, hi, nmax=12):
    """Round ticks from lo to hi, at most nmax of them (a chart with a wild value still draws quickly)."""
    span = max(hi - lo, 1e-12)
    k = 10.0 ** math.floor(math.log10(span / nmax))
    for m in (1, 2, 5, 10):
        if span / (m * k) <= nmax:
            step = m * k
            break
    n0 = math.floor(lo / step)
    return [round(i * step, 10) for i in range(int(n0), int(math.ceil(hi / step)) + 1)]


def hover_rotors(out, tmp, hover="v_hover_m1", iso="iso_guard_m1", tag=""):
    """Each rotor of the aircraft against the isolated guard: guard (lip) thrust share and force-cell power."""
    hp, ip = post(hover), post(iso)
    rows = []
    for rn in ("r1", "r2", "r3", "r4"):
        d = hp["rotors"][rn]
        g = hp["groups"]
        share = g["duct" + rn[1]]["F"][2] / d["T"]["mean"] * 100
        rows.append((rn, share, d["Pax"]["mean"]))
    iso_share = iso_p = None
    if ip:
        di = list(ip["rotors"].values())[0]
        iso_share = ip["groups"]["duct"]["F"][2] / di["T"]["mean"] * 100
        iso_p = di["Pax"]["mean"]
    names = {"r1": "1 rear right", "r2": "2 front right", "r3": "3 rear left", "r4": "4 front left"}
    w, h = 1900, 950
    v1 = view("XYBarChartView", w // 2, h, "Guard (lip) thrust, %% of the disk thrust%s" % tag, "Guard thrust / disk thrust (%)",
              "Rotor", legend=bool(ip))
    cols = ["i", "Aircraft"] + (["Isolated guard"] if ip else [])
    t1 = table(tmp, "rs", cols, [[i + 1, r[1]] + ([iso_share] if ip else []) for i, r in enumerate(rows)])
    bars(t1, v1, "i", cols[1:], [BLUE, GREY][:len(cols) - 1])
    axis(v1, "Bottom", 0.4, 4.6, [1, 2, 3, 4], [names[r[0]] for r in rows])
    ticks = nice_ticks(0, max([r[1] for r in rows] + [iso_share or 0]) * 1.1 + 1e-9)
    axis(v1, "Left", 0, ticks[-1], ticks)
    v2 = view("XYBarChartView", w // 2, h, "Induced power from the force cells%s" % tag, "Power (W)", "Rotor", legend=bool(ip))
    cols2 = ["i", "Aircraft"] + (["Isolated guard"] if ip else [])
    t2 = table(tmp, "rp", cols2, [[i + 1, r[2]] + ([iso_p] if ip else []) for i, r in enumerate(rows)])
    bars(t2, v2, "i", cols2[1:], [BLUE, GREY][:len(cols2) - 1])
    axis(v2, "Bottom", 0.4, 4.6, [1, 2, 3, 4], [names[r[0]] for r in rows])
    axis(v2, "Left", 0, 4, [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4])
    Render(v1)
    Render(v2)
    return save(os.path.join(out, "cfd_hover_rotors%s.png" % ("_" + hover if tag else "")), [v1, v2], w, h)


def hover_download(out, tmp, hover="v_hover_m1", tag=""):
    """Vertical force of the air on each part in hover (positive down: download)."""
    hp = post(hover)
    g = hp["groups"]
    parts = [("ducts", "Guard rings (lip)"), ("spokes", "Spokes and pods"), ("motors", "Motors"), ("core", "Plate and core"),
             ("canopy", "Canopy and cell"), ("feet", "Feet"), ("vision", "Tail fin and MaixCAM"),
             ("camera", "Camera and range sensor"), ("boards", "Boards")]
    rows = [(lab, -g[k]["F"][2] * 1000) for k, lab in parts if k in g]
    w, h = 1900, 1000
    v = view("XYBarChartView", w, h, "Hover: vertical force of the air on each part, down positive (mN)%s" % tag,
             "Download (mN)", "", legend=False)
    t = table(tmp, "dl", ["i", "Download"], [[i + 1, r[1]] for i, r in enumerate(rows)])
    bars(t, v, "i", ["Download"], [BLUE])
    axis(v, "Bottom", 0.4, len(rows) + 0.6, [i + 1 for i in range(len(rows))], [r[0] for r in rows])
    ticks = nice_ticks(min(0.0, min(r[1] for r in rows)), max(0.0, max(r[1] for r in rows)))
    axis(v, "Left", ticks[0], ticks[-1], ticks)
    v.BottomAxisLabelFontSize = 18
    Render(v)
    return save(os.path.join(out, "cfd_hover_download%s.png" % ("_" + hover if tag else "")), [v], w, h)


def forward(out, tmp, mesh="m1"):
    """Increment over hover of the body's drag, lift and pitching-moment coefficients against pitch, per speed."""
    rows = list(csv.DictReader(open(os.path.join(DATA, "forward_%s.csv" % mesh))))
    speeds = sorted({float(r["V"]) for r in rows})
    cols = {1.0: RED, 2.0: BLUE, 2.6: INK}
    views = []
    w, h = 2100, 900
    for key, lab in (("CD", "Drag coefficient"), ("CL", "Lift coefficient"), ("Cm", "Pitching moment coefficient, nose up")):
        v = view("XYChartView", w // 3, h, lab, lab, "Pitch, nose down (deg)")
        for V in speeds:
            rs = sorted([r for r in rows if float(r["V"]) == V], key=lambda r: float(r["theta_deg"]))
            nm = "%.1f m/s" % V
            line(table(tmp, key + nm, ["th", nm], [[r["theta_deg"], r[key]] for r in rs]), v, "th", nm,
                 cols.get(V, GREY), width=3, marker=4, msize=12)
        v.LegendLocation = "TopRight"
        axis(v, "Bottom", -0.5, 10.5, [0, 2, 4, 6, 8, 10])
        Render(v)
        views.append(v)
    return save(os.path.join(out, "cfd_forward_coefficients.png"), views, w, h)


def ground3d(out, tmp):
    """Aircraft near the floor (3D) and the lip duct near the floor (wedge): thrust at the free-air power."""
    res = json.load(open(os.path.join(DATA, "results3d.json")))
    ax = list(csv.DictReader(open(os.path.join(DATA, "ax_ground.csv"))))
    w, h = 1800, 1100
    v = view("XYChartView", w, h, "Thrust at the free-air power against the height of the guards' exit above the floor",
             "Thrust near the floor / thrust in free air", "Duct exit above the floor, in rotor diameters")
    for mesh, col in (("r15", LBLUE), ("r1", GREY)):
        sel = sorted([r for r in ax if r["rotor"] == "lip duct" and r["mesh"] == mesh], key=lambda r: float(r["exit_to_floor_D"]))
        if sel:
            nm = "One ducted rotor, wedge, %s" % ("fine mesh" if mesh == "r15" else "coarse mesh")
            line(table(tmp, "ax" + mesh, ["h", nm], [[r["exit_to_floor_D"], r["T_ratio_equal_power"]] for r in sel]), v, "h",
                 nm, col, marker=4)
    for mesh, col in (("m1", BLUE), ("m2", RED)):
        pts = []
        for hmm in (14, 50, 120):
            k = "v_ground_h%03d_%s" % (hmm, mesh)
            if k in res:
                pts.append([hmm / 1000.0 / 0.0508, res[k]["T_equal_power_ratio"]])
        if pts:
            nm = "Whole aircraft, 3D, mesh %s" % mesh[1]
            line(table(tmp, "v" + mesh, ["h", nm], pts), v, "h", nm, col, marker=4, msize=16)
    v.LegendLocation = "TopRight"
    axis(v, "Bottom", 0, 2.6, [0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 2.25, 2.5])
    Render(v)
    return save(os.path.join(out, "cfd_ground_aircraft.png"), [v], w, h)


def wall(out, tmp):
    """Side force on the aircraft hovering beside a wall (towards the wall positive)."""
    res = json.load(open(os.path.join(DATA, "results3d.json")))
    rows = []
    for d in (300, 600):
        for mesh in ("m1", "m2"):
            k = "v_wall_d%03d_%s" % (d, mesh)
            if k in res:
                rows.append(("%.1f m, mesh %s" % (d / 1000.0, mesh[1]), res[k]["F_body"][1] * 1000))
    w, h = 1500, 950
    v = view("XYBarChartView", w, h, "Side force towards the wall (mN)", "Side force (mN)", "Wall distance from the centre",
             legend=False)
    t = table(tmp, "wall", ["i", "Side force"], [[i + 1, r[1]] for i, r in enumerate(rows)])
    bars(t, v, "i", ["Side force"], [BLUE])
    axis(v, "Bottom", 0.4, len(rows) + 0.6, [i + 1 for i in range(len(rows))], [r[0] for r in rows])
    Render(v)
    return save(os.path.join(out, "cfd_wall_side_force.png"), [v], w, h)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="pvc3_")
    try:
        a = sys.argv[3:]
        fn = {"duct_check": lambda: duct_check(out, tmp),
              "hover_rotors": lambda: hover_rotors(out, tmp, *(a[:2] or []), tag=(" (pipeline test)" if a else "")),
              "hover_download": lambda: hover_download(out, tmp, *(a[:1] or []), tag=(" (pipeline test)" if a else "")),
              "forward": lambda: forward(out, tmp, *(a[:1] or [])), "ground3d": lambda: ground3d(out, tmp),
              "wall": lambda: wall(out, tmp)}
        p = fn[sys.argv[2]]()
        print("PV_C3", p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
