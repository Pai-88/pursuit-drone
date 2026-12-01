# Downwash and outwash of the aircraft hovering 0.8 m above the floor: the axisymmetric equivalent-disk cases
# (ax_dw_floor800_r04, _r06: one disk of the four rotors' total area and the aircraft's weight in thrust), sampled and
# drawn in ParaView.
#
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_downwash.py <out dir> FIG
#
# FIG: numbers (writes data/downwash.json: speeds at the person's ankle, knee and waist at 1, 2 and 3 m, the wake on
# the axis down to the floor), profiles (chart: speed against height at 1, 2 and 3 m), radial (chart: speed against
# distance at ankle, knee and waist height), field (the wake and wall jet, Turbo, streamlines).
# Heights are above the floor; distances are from the aircraft's axis along the floor.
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
sys.path.insert(0, HERE)
import pv_axisym_figs as ax  # noqa: E402

FLOOR = -800.0                                     # floor, mm below the disk plane
HEIGHTS = {"ankle": 100.0, "knee": 500.0, "waist": 1000.0}
DISTS = (1000.0, 2000.0, 3000.0)
CASES = {"mesh 1": "ax_dw_floor800_r04", "mesh 2": "ax_dw_floor800_r06"}
DONE = {k: v for k, v in CASES.items() if os.path.exists(os.path.join(ROOT, v, "DONE"))}   # solved cases only
FINEST = sorted(DONE)[-1] if DONE else None


def line(c, p1, p2, n=600):
    pl = PlotOverLine(Input=c["slice"])
    pl.Point1, pl.Point2 = p1, p2
    pl.SamplingPattern = "Sample Uniformly"
    pl.Resolution = n
    pl.UpdatePipeline(c["time"])
    d = ax.leaf(servermanager.Fetch(pl))
    pts = d.GetPoints()
    sp = d.GetPointData().GetArray("speed")
    u2 = d.GetPointData().GetArray("U2D")
    rows = []
    for i in range(d.GetNumberOfPoints()):
        s = sp.GetValue(i)
        if s != s:
            continue
        x = pts.GetPoint(i)
        rows.append((x[0], x[1], s, u2.GetTuple3(i)[0], u2.GetTuple3(i)[1]))
    return pl, rows


def numbers(out):
    res = {}
    for lab, case in DONE.items():
        c = ax.load(case)
        r = {}
        for nm, hgt in HEIGHTS.items():
            for dist in DISTS:
                _, rows = line(c, [FLOOR + hgt, dist - 1.0, 0.0], [FLOOR + hgt, dist + 1.0, 0.0], n=4)
                s = sum(x[2] for x in rows) / len(rows)
                ur = sum(x[4] for x in rows) / len(rows)
                uz = sum(x[3] for x in rows) / len(rows)
                r["%s_%dm" % (nm, dist / 1000)] = dict(speed=s, radial=ur, up=uz)
        _, ax_rows = line(c, [-5.0, 6.0, 0.0], [FLOOR + 1.0, 6.0, 0.0], n=800)       # near the axis, disk to floor
        r["axis"] = [dict(height_above_floor_mm=x[0] - FLOOR, speed=x[2], down=-x[3]) for x in ax_rows[::20]]
        hit = [x for x in ax_rows if abs((x[0] - FLOOR) - 50.0) < 2.0]
        r["axis_50mm_above_floor"] = dict(speed=hit[0][2], down=-hit[0][3]) if hit else None
        r["axis_max_down"] = max(-x[3] for x in ax_rows)
        # wall jet: peak speed and its height at each distance
        for dist in DISTS:
            _, prof = line(c, [FLOOR + 0.5, dist, 0.0], [FLOOR + 1200.0, dist, 0.0], n=1200)
            pk = max(prof, key=lambda x: x[2])
            r["walljet_%dm" % (dist / 1000)] = dict(peak_speed=pk[2], peak_height_mm=pk[0] - FLOOR)
        res[lab] = r
        shutil.rmtree(c["dir"], ignore_errors=True)
    os.makedirs(DATA, exist_ok=True)
    json.dump(res, open(os.path.join(DATA, "downwash.json"), "w"), indent=1)
    return os.path.join(DATA, "downwash.json")


def profiles(out, tmp):
    w, h = 1800, 1150
    cv = ax.chart(w, h, "Outwash at 1, 2 and 3 m from the aircraft hovering 0.8 m up (simulation, equivalent disk)",
                  "Height above the floor (m)", "Air speed (m/s)")
    cols = {1000.0: ["0.70", "0.15", "0.15"], 2000.0: ["0.08", "0.30", "0.65"], 3000.0: ["0.10", "0.10", "0.10"]}
    for lab, case in DONE.items():
        c = ax.load(case)
        for dist in DISTS:
            _, prof = line(c, [FLOOR + 0.5, dist, 0.0], [FLOOR + 1400.0, dist, 0.0], n=700)
            nm = "%.0f m, %s" % (dist / 1000, lab)
            col = cols[dist] if lab == FINEST else [str(0.5 + 0.5 * float(x)) for x in cols[dist]]
            ax.series(ax.table(tmp, "p%d%s" % (dist, lab[-1]), ["speed", nm],
                               [[x[2], (x[0] - FLOOR) / 1000.0] for x in prof]), cv, "speed", nm, col, width=3)
        shutil.rmtree(c["dir"], ignore_errors=True)
    cv.LegendLocation = "TopRight"
    ax.axis(cv, "Left", 0, 1.4, 0.2, "%.1f")
    ax.axis(cv, "Bottom", 0, 2.0, 0.25, "%.2f")
    Render(cv)
    return ax.save_layout(os.path.join(out, "cfd_outwash_profiles.png"), [cv], w, h)


def radial(out, tmp):
    w, h = 1800, 1150
    cv = ax.chart(w, h, "Air speed at ankle, knee and waist height against distance (simulation, equivalent disk)",
                  "Air speed (m/s)", "Distance from the aircraft's axis (m)")
    cols = {"ankle": ["0.70", "0.15", "0.15"], "knee": ["0.08", "0.30", "0.65"], "waist": ["0.10", "0.10", "0.10"]}
    for lab, case in DONE.items():
        c = ax.load(case)
        for nm, hgt in HEIGHTS.items():
            _, prof = line(c, [FLOOR + hgt, 6.0, 0.0], [FLOOR + hgt, 4000.0, 0.0], n=800)
            sn = "%s, %.1f m, %s" % (nm.capitalize(), hgt / 1000, lab)
            col = cols[nm] if lab == FINEST else [str(0.5 + 0.5 * float(x)) for x in cols[nm]]
            ax.series(ax.table(tmp, "r%s%s" % (nm, lab[-1]), ["r", sn], [[x[1] / 1000.0, x[2]] for x in prof]),
                      cv, "r", sn, col, width=3)
        shutil.rmtree(c["dir"], ignore_errors=True)
    cv.LegendLocation = "TopRight"
    ax.axis(cv, "Left", 0, 3.0, 0.5, "%.1f")
    ax.axis(cv, "Bottom", 0, 4.0, 0.5, "%.1f")
    Render(cv)
    return ax.save_layout(os.path.join(out, "cfd_outwash_radial.png"), [cv], w, h)


def field(out):
    c = ax.load(DONE[FINEST])
    win = (0.0, 3500.0, FLOOR, 300.0)
    w = 2600
    m = dict(left=0.10, right=0.10, bottom=0.12, top=0.08)
    hgt = ax.fit_height(w, win, m)
    v = ax.render_view(w, hgt)
    lut = ax.speed_lut(6.0)
    wc = ax.window(c["slice"], win)
    d = Show(wc, v)
    ColorBy(d, ("POINTS", "speed"))
    d.LookupTable = lut
    ax.outline(wc, v)
    seeds = ax.flux_seeds(c, -300.0, 6.0, 3400.0, 0.06)
    ax.streamlines(c, v, win, seeds, maxlen=9000.0)
    ax.panel_title(v, "Hovering 0.8 m above the floor: downwash and outwash (equivalent disk, %s)" % FINEST)
    ax.axes(d, v, win, 200, size=26, rstep=500)
    ax.place(v, w, hgt, win, **m)
    lut = ax.speed_lut(6.0)
    b = GetScalarBar(lut, v)
    ax.scalar_bar(lut, v, "Air speed (m/s)", [0, 1, 2, 3, 4, 5, 6], size=26)
    b.Position = [0.92, 0.17]
    p = ax.save_layout(os.path.join(out, "cfd_downwash_field.png"), [v], w, hgt)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    fig = sys.argv[2]
    tmp = tempfile.mkdtemp(prefix="pvdw_")
    try:
        p = {"numbers": lambda: numbers(out), "profiles": lambda: profiles(out, tmp), "radial": lambda: radial(out, tmp),
             "field": lambda: field(out)}[fig]()
        print("PV_DW", p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
