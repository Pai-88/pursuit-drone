# Whole-aircraft 3D cases: ParaView section figures (house style of sim/duct_cfd/fig_paraview/pv_record.py).
#
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_vehicle_figs.py <out dir> FIG [case]
#
# FIG
#   hover_diag     section through the front-right and rear-left rotors (vertical plane on the diagonal), speed and
#                  in-plane streamlines: the four-rotor hover case
#   hover_centre   the aircraft's centre-line section (x-z plane): download round the body
#   hover_plan     horizontal section 6 mm under the bed face: the four jets and the spokes' wakes
#   fwd_centre     centre-line section of a forward-flight case (case named on the command line)
#   ground_diag    diagonal section of a ground case (case named on the command line)
#   surface_p      the aircraft's surface coloured by static pressure, seen from above and in front
# Coordinates in the sections: height above the bed face (up) and the distance along the section (right), mm. The
# section's own axes are named in each figure. Speeds in m/s (magnitude of the full 3D velocity), pressures in Pa.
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
sys.path.insert(0, HERE)
import pv_axisym_figs as ax  # noqa: E402

RHO = 1.2
FONT = "Arial"
INK = [0.10, 0.10, 0.10]
MARGIN = dict(left=0.16, right=0.16)          # of the width; top and bottom are fixed in pixels (margins_for)
TOP_PX, BOTTOM_PX = 120, 115                    # top: panel title, then the vertical-axis title; bottom: labels, title


def margins_for(w, win):
    """View height for a window drawn at true scale, and the margins as fractions of the view."""
    r0, r1, z0, z1 = win
    plot_h = w * (1.0 - MARGIN["left"] - MARGIN["right"]) * (z1 - z0) / (r1 - r0)
    h = int(round((plot_h + TOP_PX + BOTTOM_PX) / 10.0) * 10)
    return h, dict(left=MARGIN["left"], right=MARGIN["right"], bottom=BOTTOM_PX / float(h), top=TOP_PX / float(h))


def load3d(case, arrays=("U", "p")):
    src = os.path.join(ROOT, case)
    d = tempfile.mkdtemp(prefix="pv3d_")
    for name in os.listdir(src):
        if name.startswith("processor"):
            continue
        os.symlink(os.path.join(src, name), os.path.join(d, name))
    foam = os.path.join(d, "c.foam")
    open(foam, "w").close()
    r = OpenFOAMReader(FileName=foam)
    r.UpdatePipelineInformation()
    regions = r.GetProperty("MeshRegions").Available
    r.MeshRegions = ["internalMesh"] + [x for x in regions if x.startswith("patch/") and not
                                         any(x.endswith(f) for f in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"))]
    r.CellArrays = list(arrays)
    r.Createcelltopointfiltereddata = 1
    r.UpdatePipelineInformation()
    t = max(r.TimestepValues) if r.TimestepValues else 0.0
    vol = ExtractBlock(Input=r, Selectors=["//internalMesh"])
    return dict(dir=d, reader=r, vol=vol, time=t, case=json.load(open(os.path.join(src, "case.json"))))


def section(c, origin, normal, sdir, updir):
    """Slice on a plane; coordinates mapped to X = height along updir (mm), Y = distance along sdir (mm), Z = depth."""
    n, s_, u_ = normal, sdir, updir
    o = origin
    f = ("1000*((coordsX-%g)*%g+(coordsY-%g)*%g+(coordsZ-%g)*%g)*iHat+"
         "1000*((coordsX-%g)*%g+(coordsY-%g)*%g+(coordsZ-%g)*%g)*jHat+"
         "1000*((coordsX-%g)*%g+(coordsY-%g)*%g+(coordsZ-%g)*%g)*kHat") % (
        o[0], u_[0], o[1], u_[1], o[2], u_[2], o[0], s_[0], o[1], s_[1], o[2], s_[2], o[0], n[0], o[1], n[1], o[2], n[2])
    sl = Slice(Input=c["vol"])
    sl.SliceType = "Plane"
    sl.SliceType.Origin = list(origin)
    sl.SliceType.Normal = list(normal)
    sl.Triangulatetheslice = 0
    geo = Calculator(Input=sl, CoordinateResults=1, Function=f)
    u2d = Calculator(Input=geo, ResultArrayName="U2D",
                     Function="(U_X*%g+U_Y*%g+U_Z*%g)*iHat+(U_X*%g+U_Y*%g+U_Z*%g)*jHat" % (
                         u_[0], u_[1], u_[2], s_[0], s_[1], s_[2]))
    sp = Calculator(Input=u2d, ResultArrayName="speed", Function="mag(U)")
    wd = Calculator(Input=sp, ResultArrayName="w_down", Function="-(U_X*%g+U_Y*%g+U_Z*%g)" % tuple(u_))
    pa = Calculator(Input=wd, ResultArrayName="p_Pa", Function="p*%g" % RHO)
    pa.UpdatePipeline(c["time"])
    return dict(slice=pa, time=c["time"], case=c["case"])


def plane_seeds(sec, x_level, y0, y1, dq, n=1200):
    """Seeds along a line at height x_level (mm) where the downward flow per unit depth steps by dq (m2/s)."""
    pl = PlotOverLine(Input=sec["slice"])
    pl.Point1 = [x_level, y0, 0.0]
    pl.Point2 = [x_level, y1, 0.0]
    pl.SamplingPattern = "Sample Uniformly"
    pl.Resolution = n
    pl.UpdatePipeline(sec["time"])
    d = ax.leaf(servermanager.Fetch(pl))
    pts, w = d.GetPoints(), d.GetPointData().GetArray("w_down")
    yy = [pts.GetPoint(i)[1] for i in range(d.GetNumberOfPoints())]
    ww = [w.GetValue(i) if w.GetValue(i) == w.GetValue(i) else 0.0 for i in range(d.GetNumberOfPoints())]
    q, seeds, target = 0.0, [], 0.5 * dq
    for i in range(1, len(yy)):
        dqi = 0.5 * (abs(ww[i - 1]) + abs(ww[i])) * (yy[i] - yy[i - 1]) * 1e-3
        while q + dqi >= target and dqi > 0:
            f = (target - q) / dqi
            seeds.append([x_level, yy[i - 1] + f * (yy[i] - yy[i - 1]), 0.0])
            target += dq
        q += dqi
    Delete(pl)
    return seeds


def lines(sec, v, win, seeds):
    src = PolyLineSource(Points=[x for p in seeds for x in p])
    st = StreamTracerWithCustomSource(Input=sec["slice"], SeedSource=src)
    st.Vectors = ["POINTS", "U2D"]
    st.SurfaceStreamlines = 1
    st.MaximumStreamlineLength = 3000.0
    st.IntegrationDirection = "BOTH"
    tr = Transform(Input=ax.window(st, win))
    tr.Transform.Translate = [0, 0, -1.0]
    s = Show(tr, v)
    ax.solid(s, [1, 1, 1])
    s.LineWidth = 1.5


def axes2(rep, v, win, step, xtitle, ytitle, size=26, top=0.15):
    """Millimetre axes on the left and bottom: X (vertical) titled xtitle, Y (horizontal) titled ytitle."""
    r0, r1, z0, z1 = win
    g = rep.DataAxesGrid
    g.GridAxesVisibility = 1
    g.XTitle, g.YTitle, g.ZTitle = "", "", ""          # the vertical-axis title goes above the axis (text below)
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
    g.YAxisLabels = [float(r) for r in range(int(math.ceil(r0 / step) * step), int(r1) + 1, step)]
    t = Text(Text=ytitle)
    d = Show(t, v)
    d.Color = INK
    d.FontFamily = FONT
    d.FontSize = size + 2
    d.WindowLocation = "Lower Center"
    tx = Text(Text=xtitle)
    dx = Show(tx, v)
    dx.Color = INK
    dx.FontFamily = FONT
    dx.FontSize = size + 2
    dx.WindowLocation = "Any Location"
    dx.Position = [0.012, 1.0 - top + 12.0 / v.ViewSize[1]]


def speed_panel(sec, win, title, vmax, step, xtitle, ytitle, w=1800, seeds=None):
    h, m = margins_for(w, win)
    v = ax.render_view(w, h)
    lut = ax.speed_lut(vmax)
    wc = ax.window(sec["slice"], win)
    d = Show(wc, v)
    ColorBy(d, ("POINTS", "speed"))
    d.LookupTable = lut
    ax.outline(wc, v)
    if seeds and not os.environ.get("NO_LINES"):
        lines(sec, v, win, seeds)
    ax.panel_title(v, title, size=30)
    axes2(d, v, win, step, xtitle, ytitle, top=m["top"])
    ax.place(v, w, h, win, **m)
    lut = ax.speed_lut(vmax)
    ax.scalar_bar(lut, v, "Air speed (m/s)", range(0, int(vmax) + 1, 2), size=26)
    GetScalarBar(lut, v).Position = [0.87, 0.17]
    return v, w, h


def fig_diag(out, case, name, title, win, vmax=18.0, seed_x=-120.0, dq=0.02):
    c = load3d(case)
    rs = c["case"]["rotors_out"]
    r2 = [r for r in rs if r["name"] == "r2"][0]["centre"]
    r3 = [r for r in rs if r["name"] == "r3"][0]["centre"]
    sdir = [r2[0] - r3[0], r2[1] - r3[1], 0.0]
    L = math.hypot(sdir[0], sdir[1])
    sdir = [sdir[0] / L, sdir[1] / L, 0.0]
    normal = [-sdir[1], sdir[0], 0.0]
    sec = section(c, [0.0, 0.0, 0.0], normal, sdir, [0.0, 0.0, 1.0])
    seeds = plane_seeds(sec, seed_x, win[0], win[1], dq)
    v, w, h = speed_panel(sec, win, title, vmax, 20, "Height above the bed face (mm)",
                          "Distance along the diagonal, rear-left rotor to front-right rotor (mm)", seeds=seeds)
    p = ax.save_layout(os.path.join(out, name), [v], w, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p


def fig_centre(out, case, name, title, win, vmax=18.0, seed_x=-120.0, dq=0.02):
    c = load3d(case)
    sec = section(c, [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0])
    seeds = plane_seeds(sec, seed_x, win[0], win[1], dq)
    v, w, h = speed_panel(sec, win, title, vmax, 20, "Height above the bed face (mm)",
                          "Distance forward of the frame centre, x (mm)", seeds=seeds)
    p = ax.save_layout(os.path.join(out, name), [v], w, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p


def fig_side(out, case, name, title, win, vmax=18.0, seed_x=-120.0, dq=0.02):
    """Section across the aircraft (y-z plane through the centre), +y (left side, where the wall is) to the right."""
    c = load3d(case)
    sec = section(c, [0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0])
    seeds = plane_seeds(sec, seed_x, win[0], win[1], dq)
    v, w, h = speed_panel(sec, win, title, vmax, 50, "Height above the bed face (mm)",
                          "Distance to the left of the frame centre, y (mm); the wall is at the right edge", seeds=seeds)
    p = ax.save_layout(os.path.join(out, name), [v], w, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p


def fig_plan(out, case, name, title, z_mm, win, vmax=18.0):
    c = load3d(case)
    # plan view: X (up the page) = forward x, Y (right) = -y (the right side of the aircraft)
    sec = section(c, [0.0, 0.0, z_mm / 1000.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0], [1.0, 0.0, 0.0])
    v, w, h = speed_panel(sec, win, title, vmax, 20, "Forward, x (mm)", "To the right, -y (mm)", w=1700)
    p = ax.save_layout(os.path.join(out, name), [v], w, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p


def fig_surface(out, case, name, title):
    c = load3d(case)
    r = c["reader"]
    surf = ExtractBlock(Input=r, Selectors=["//boundary"])
    mm = Calculator(Input=surf, CoordinateResults=1, Function="1000*coords")
    pa = Calculator(Input=mm, ResultArrayName="p_Pa", Function="p*%g" % RHO)
    pa.AttributeType = "Cell Data"
    pa.UpdatePipeline(c["time"])
    lo, hi = pa.CellData["p_Pa"].GetRange()
    w, h = 1900, 1300
    v = ax.render_view(w, h)
    v.CameraParallelProjection = 0
    d = Show(pa, v)
    ColorBy(d, ("CELLS", "p_Pa"))
    lut = GetColorTransferFunction("p_Pa")
    lut.ApplyPreset("Cool to Warm", True)
    lim = 20.0 * math.ceil(max(abs(lo), abs(hi), 1.0) / 20.0)
    lim = min(lim, 160.0)
    lut.AutomaticRescaleRangeMode = "Never"
    lut.RGBPoints = [-lim, 0.230, 0.299, 0.754, 0.0, 0.865, 0.865, 0.865, lim, 0.706, 0.016, 0.150]
    d.LookupTable = lut
    v.OrientationAxesVisibility = 0
    Render(v)
    cam = v.GetActiveCamera()
    cam.SetFocalPoint(0.0, 0.0, 10.0)
    cam.SetPosition(260.0, -190.0, 230.0)
    cam.SetViewUp(0.0, 0.0, 1.0)
    cam.SetViewAngle(30.0)
    ax.panel_title(v, title, size=30)
    ax.scalar_bar(lut, v, "Static pressure (Pa)", [int(x) for x in range(int(-lim), int(lim) + 1, int(lim / 4))], size=26)
    GetScalarBar(lut, v).Position = [0.88, 0.15]
    p = ax.save_layout(os.path.join(out, name), [v], w, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p, (lo, hi)


def fig_film(out, case, name, title):
    """Film coefficient on the aircraft's walls (field hFilm of the passive heat transfer, walls at room + 30 K):
    from above at the front left, and from below at the front right."""
    c = load3d(case, arrays=("U", "p", "hFilm"))
    r = c["reader"]
    surf = ExtractBlock(Input=r, Selectors=["//boundary"])
    mm = Calculator(Input=surf, CoordinateResults=1, Function="1000*coords")
    mm.UpdatePipeline(c["time"])
    lo, hi = mm.CellData["hFilm"].GetRange()
    top = 50.0 * math.ceil(min(hi, 400.0) / 50.0)
    lut = GetColorTransferFunction("hFilm")
    lut.ApplyPreset("Inferno (matplotlib)", True)
    lut.AutomaticRescaleRangeMode = "Never"
    lut.RescaleTransferFunction(0.0, top)
    w, h = 1300, 1100
    views = []
    for k, (pos, up) in enumerate((((-230.0, 200.0, 210.0), (0.0, 0.0, 1.0)), ((230.0, -200.0, -190.0), (0.0, 0.0, 1.0)))):
        v = ax.render_view(w, h)
        v.CameraParallelProjection = 0
        v.OrientationAxesVisibility = 0
        d = Show(mm, v)
        ColorBy(d, ("CELLS", "hFilm"))
        d.LookupTable = lut
        d.SetScalarBarVisibility(v, False)
        Render(v)
        cam = v.GetActiveCamera()
        cam.SetFocalPoint(0.0, 0.0, 8.0)
        cam.SetPosition(*pos)
        cam.SetViewUp(*up)
        cam.SetViewAngle(30.0)
        ax.panel_title(v, ("From above, front left" if k == 0 else "From below, front right"), size=30)
        views.append(v)
    ax.scalar_bar(lut, views[-1], "Film coefficient at room + 30 K, W/(m2 K)",
                  [int(x) for x in range(0, int(top) + 1, int(top / 4))], size=26)
    GetScalarBar(lut, views[-1]).Position = [0.86, 0.15]
    p = ax.save_layout(os.path.join(out, name), views, w * 2, h)
    shutil.rmtree(c["dir"], ignore_errors=True)
    return p, (lo, hi)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    fig = sys.argv[2]
    case = sys.argv[3] if len(sys.argv) > 3 else "v_hover_m2"
    if fig == "hover_diag":
        p = fig_diag(out, case, "cfd_vehicle_hover_diagonal.png",
                     "Hover, free air: section through the rear-left and front-right rotors", (-110.0, 110.0, -160.0, 60.0))
    elif fig == "hover_diag_near":           # ends above the refinement edge at z -100 mm
        p = fig_diag(out, case, "cfd_vehicle_hover_diagonal_near.png", "", (-110.0, 110.0, -95.0, 55.0), vmax=20.0)
    elif fig == "fwd_centre_near":
        p = fig_centre(out, case, "cfd_vehicle_%s_near.png" % case, "", (-120.0, 110.0, -95.0, 55.0), vmax=20.0)
    elif fig == "hover_centre":
        p = fig_centre(out, case, "cfd_vehicle_hover_centreline.png",
                       "Hover, free air: centre-line section, camera at right, tail fin at left", (-90.0, 90.0, -160.0, 60.0))
    elif fig == "hover_plan":
        p = fig_plan(out, case, "cfd_vehicle_hover_plan.png",
                     "Hover, free air: horizontal section 6 mm under the bed face, nose up the page", -6.0,
                     (-85.0, 85.0, -85.0, 85.0))
    elif fig == "fwd_centre":
        p = fig_centre(out, case, "cfd_vehicle_%s_centreline.png" % case,
                       "Forward flight: centre-line section (%s)" % case, (-160.0, 140.0, -260.0, 60.0), dq=0.03)
    elif fig == "ground_diag":
        fz = json.load(open(os.path.join(ROOT, case, "case.json")))["domain"]["min"][2] * 1000.0     # the floor
        p = fig_diag(out, case, "cfd_vehicle_%s_diagonal.png" % case,
                     "Near the floor: section through the rear-left and front-right rotors (%s)" % case,
                     (-140.0, 140.0, fz - 3.0, 60.0), seed_x=30.0)
    elif fig == "wall_side":
        d = json.load(open(os.path.join(ROOT, case, "case.json")))["domain"]["max"][1] * 1000.0
        p = fig_side(out, case, "cfd_vehicle_%s_side.png" % case, "Beside a wall %.1f m from the centre (%s)" % (d / 1000, case),
                     (-200.0, d, -300.0, 80.0))
    elif fig == "dw_centre":
        p = fig_centre(out, case, "cfd_vehicle_%s_centreline.png" % case,
                       "Hovering 0.8 m above the floor: centre-line section (%s)" % case, (-900.0, 900.0, -800.0, 100.0),
                       vmax=14.0, seed_x=-300.0, dq=0.05)
    elif fig == "film":
        p = fig_film(out, case, "cfd_vehicle_%s_film.png" % case, "Film coefficient (%s)" % case)
    elif fig == "surface_p":
        p = fig_surface(out, case, "cfd_vehicle_surface_pressure.png", "Hover, free air: static pressure on the aircraft")
    print("PV_VEH", p)
