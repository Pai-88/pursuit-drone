# PURSUIT-1, airflow over the avionics: the wetted surface for OpenFOAM, as ordered 2026-11-22.
#
#   /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd sim/thermal_cfd/geometry/make_geometry.py
#
# Reads the CAD STEP outputs (cad/frame_b/out) and the part dimensions (params.json, pod_locate.py), adds the bought
# parts as their CAD envelopes, fuses everything into one solid so no two surfaces overlap, and writes one binary STL
# per boundary patch in metres to sim/thermal_cfd/geometry/stl/, plus geometry.json (areas, positions, sizes).
#
# Patches (frame axes: x forward, y left, z up from the frame's bed face):
#   board_top_open, board_top_shadow   flight board top: outside / under the cell's shadow (|x| <= cell radius)
#   board_bottom                       flight board underside, 3.0 mm over the plate
#   cell_lower, cell_upper             the 18650 below / above its axis
#   canopy_in, canopy_out              the canopy's inner and outer faces (rims and vent sides go with the outer)
#   maixcam, xiao                      the two computers (envelopes, foam tape side faces excluded)
#   flow_sensor, camera, tof_front     other heat sources
#   motor1 .. motor4                   the spinning part of each motor (bell and prop hub)
#   frame                              everything else: printed parts, feet and soles, strap, catch, capacitor, XT30
#
# Not modelled: wires, FFC, antennas (each under 2.2 mm across), the props (actuator disks in the case).
import json, math, os, struct, sys, time
import numpy as np
import FreeCAD as App, Part, Mesh, MeshPart
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CAD = os.path.join(ROOT, "cad", "frame_b")
OUT = os.path.join(CAD, "out")
sys.path.insert(0, CAD)
import pod_locate as pl                                     # noqa: E402
import onboard_parts as ob                                  # noqa: E402

P = ob.P
STL = os.path.join(HERE, "stl")
os.makedirs(STL, exist_ok=True)
LIN_DEFL, ANG_DEFL = 0.02, 0.25                             # mm, rad: tessellation of the fused solid
t0 = time.time()


def log(*a):
    print("[%6.1f s]" % (time.time() - t0), *a, flush=True)


T = P["plate_t"]; rc = P["batt_w"] / 2
CY = pl.cell_y(P)
z_seat = pl.cell_seat_z(P); zc = z_seat + rc
z_b = T + P["standoff_h"]
ao = P["aio_outline"]; pcb_t = P["aio_boards"][P["aio_board"]]["pcb_t"]
TAPE = P["tape_t"]
r_m = P["wb"] / 2
MOT = [(r_m * math.cos(math.radians(a)), r_m * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
z_p = T + P["motor_seat_h"] + P["prop_above_seat"]          # rotor plane


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def read(name):
    return Part.read(os.path.join(OUT, name))


# ---------------------------------------------------------------- CAD solids
frame = max(read("frame_only.step").Solids, key=lambda q: q.Volume)
asm = read("frame_b3_assembly.step").Solids
feet = sorted([q for q in asm if q.Volume < 1000.0], key=lambda q: (q.BoundBox.XMin, q.BoundBox.YMin))
assert len(feet) == 4
fp = P["foot_pad"]; t_pad = fp["layers"] * fp["layer_t"]
z_sole = -P["foot_h"]
soles = []
for f in feet:
    b = f.BoundBox
    soles.append(Part.makeCylinder(fp["d"] / 2, t_pad, V((b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, z_sole - t_pad)))
canopy = read("canopy.step").Solids
canopy = canopy[0].fuse(canopy[1:]).removeSplitter() if len(canopy) > 1 else canopy[0]
vis = read("vision_parts.step").Solids
tray = [q for q in vis if q.BoundBox.XMax < 0][0]
adapter = [q for q in vis if q.BoundBox.XMin > 0][0]
ghost = read("vision_bought_ghosts.step").Solids
maixcam = [q for q in ghost if q.BoundBox.XMax < 0][0]
camera = [q for q in ghost if q.BoundBox.XMin > 0][0]
tof_bracket = [q for q in read("tof_parts.step").Solids if q.BoundBox.XMin > 0][0]      # the rear sensor is not fitted
tof_module = [q for q in read("tof_bought_ghosts.step").Solids if q.BoundBox.XMin > 0][0]

# ---------------------------------------------------------------- bought parts, as frame.py places their ghosts
cell = Part.makeCylinder(rc, P["cell_l"], V(0, -P["cell_l"] / 2 + CY, zc), V(0, 1, 0))
# the cell and the board are fed to the fuse in pieces, so the patch borders (the cell's axis plane, the edges of the
# cell's shadow on the board) are real edges of the fused solid and each triangle lies wholly on one side of them
cell_pieces = [cell.common(box(-20, 20, -60, 60, zc - 20, zc)), cell.common(box(-20, 20, -60, 60, zc, zc + 20))]
pcb = box(-ao / 2, ao / 2, -ao / 2, ao / 2, z_b, z_b + pcb_t)
comps = box(-ao / 2 + 1, ao / 2 - 1, -ao / 2 + 1, ao / 2 - 1, z_b + pcb_t, z_b + pcb_t + 2.5)
board = pcb.fuse(comps).removeSplitter()
strips = [box(-20, -rc, -20, 20, 0, 20), box(-rc, rc, -20, 20, 0, 20), box(rc, 20, -20, 20, 0, 20)]
board_pieces = [q.common(s) for q in (pcb, comps) for s in strips]
y_x0 = -P["strap_len"] / 2 - 0.6 - P["xiao_w"]; y_x1 = -P["strap_len"] / 2 - 0.6
xiao = box(-P["xiao_l"] / 2, P["xiao_l"] / 2, y_x0, y_x1, -3.5 - TAPE, 0.0)            # board and its foam tape
y_f0 = P["strap_len"] / 2 + 0.6; y_f1 = y_f0 + P["flow_w"]
flow = box(-P["flow_l"] / 2, P["flow_l"] / 2, y_f0, y_f1, -P["lens_below_plate"] - TAPE, 0.0)
strap = pl.strap_path(P)
sw, st = P["strap_w"] / 2, P["strap_t"]
px = P["strap_x"] - P["strap_slot"] / 2
strap_under = box(-px - st, px + st, -sw, sw, -st, 0.0)    # the run under the plate, slot to slot
strap_slots = [box(px, px + st, -sw, sw, -st, T + 0.05), box(-px - st, -px, -sw, sw, -st, T + 0.05)]
sc_l, sc_w, sc_t = P["strap_catch"]
catch = box(P["strap_catch_x"] - sc_l / 2, P["strap_catch_x"] + sc_l / 2, -sc_w / 2, sc_w / 2, -st - sc_t, -st)
cap = pl.bulk_cap(P)
xt30 = pl.xt30(P)
motors = []
for mx, my in MOT:
    m = Part.makeCylinder(6.75, 9.2, V(mx, my, T)).fuse(Part.makeCylinder(3.0, z_p + 1.0 - T - 9.2, V(mx, my, T + 9.2)))
    motors.append(m.removeSplitter())

named = [("board", board), ("cell", cell), ("canopy", canopy), ("maixcam", maixcam), ("xiao", xiao),
         ("flow_sensor", flow), ("camera", camera), ("tof_front", tof_module)] + \
        [("motor%d" % (i + 1), m) for i, m in enumerate(motors)]
others = feet + soles + [tray, adapter, tof_bracket, strap, strap_under, catch, cap, xt30] + strap_slots
log("solids read:", len(named), "named,", len(others), "others")

# ---------------------------------------------------------------- one fused solid: no overlaps, no internal faces
feed = [q for nm, q in named if nm not in ("board", "cell")] + board_pieces + cell_pieces
U = frame.fuse(feed + others)
log("fused: solids", len(U.Solids), "faces", len(U.Faces), "valid", U.isValid())
if len(U.Solids) > 1:
    for i, q in enumerate(U.Solids):
        b = q.BoundBox
        log("  solid", i, "vol %.1f" % q.Volume, "x[%.1f %.1f] y[%.1f %.1f] z[%.1f %.1f]" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))

m = MeshPart.meshFromShape(Shape=U, LinearDeflection=LIN_DEFL, AngularDeflection=ANG_DEFL, Relative=False, Segments=True)
log("tessellated: facets", m.CountFacets, "points", m.CountPoints, "segments", m.countSegments(), "solid", m.isSolid(),
    "nonmanifold", m.hasNonManifolds())
assert m.countSegments() == len(U.Faces), "one mesh segment per CAD face expected"
pts, tri = m.Topology
pts = np.array([[p.x, p.y, p.z] for p in pts], float)
tri = np.array(tri, int)


def tri_centres_normals(idx):
    a, b, c = pts[tri[idx, 0]], pts[tri[idx, 1]], pts[tri[idx, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    return (a + b + c) / 3.0, n / np.maximum(2 * area, 1e-30)[:, None], area


# ---------------------------------------------------------------- which part does each CAD face belong to?
bbs = [(nm, s, s.BoundBox) for nm, s in named]
owner = []
for i, F in enumerate(U.Faces):
    idx = np.array(m.getSegment(i), int)
    c, _, ar = tri_centres_normals(idx)
    p = c[int(np.argmax(ar))]                                # the centre of the face's largest triangle lies on it
    who = "frame"
    for nm, s, b in bbs:
        if b.XMin - 0.01 <= p[0] <= b.XMax + 0.01 and b.YMin - 0.01 <= p[1] <= b.YMax + 0.01 and b.ZMin - 0.01 <= p[2] <= b.ZMax + 0.01:
            if s.distToShape(Part.Vertex(V(*p)))[0] < 2e-3:
                who = nm
                break
    owner.append(who)
log("faces classified:", {k: owner.count(k) for k in sorted(set(owner))})

# ---------------------------------------------------------------- split each part's triangles into patches
patch_of = np.empty(len(tri), dtype=object)
for i, who in enumerate(owner):
    idx = np.array(m.getSegment(i), int)
    if who == "board":
        c, n, _ = tri_centres_normals(idx)
        lab = np.where(np.abs(c[:, 0]) <= rc, "board_top_shadow", "board_top_open").astype(object)
        lab[(n[:, 2] < -0.9) & (c[:, 2] < z_b + 0.01)] = "board_bottom"
    elif who == "cell":
        c, _, _ = tri_centres_normals(idx)
        lab = np.where(c[:, 2] >= zc, "cell_upper", "cell_lower").astype(object)
    elif who == "canopy":
        c, n, _ = tri_centres_normals(idx)
        yy = np.clip(c[:, 1], -P["cell_l"] / 2 + CY, P["cell_l"] / 2 + CY)    # nearest point on the cell axis
        r = np.stack([c[:, 0], c[:, 1] - yy, c[:, 2] - zc], axis=1)
        r /= np.maximum(np.linalg.norm(r, axis=1), 1e-9)[:, None]
        lab = np.where(np.sum(n * r, axis=1) < -0.15, "canopy_in", "canopy_out").astype(object)
    elif who in ("xiao", "flow_sensor"):
        c, _, _ = tri_centres_normals(idx)
        lab = np.where(c[:, 2] > -TAPE, "frame", who).astype(object)       # the foam tape's side faces are not the board
    elif who.startswith("motor"):
        c, _, _ = tri_centres_normals(idx)
        lab = np.where(c[:, 2] > T + 3.6, who, "frame").astype(object)     # bell and hub spin, the lower stator does not
    else:
        lab = np.full(len(idx), who, dtype=object)
    patch_of[idx] = lab


def write_stl(path, idx):
    a, b, c = pts[tri[idx, 0]], pts[tri[idx, 1]], pts[tri[idx, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    rec = np.zeros(len(idx), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("f", "<u2")])
    rec["n"] = n; rec["a"] = a * 1e-3; rec["b"] = b * 1e-3; rec["c"] = c * 1e-3      # metres
    with open(path, "wb") as f:
        f.write(os.path.basename(path).encode().ljust(80, b" "))
        f.write(struct.pack("<I", len(idx)))
        rec.tofile(f)


rep = {"design": "as ordered 2026-11-22 (cad/frame_b/out STEP files and params.json)",
       "units": "areas mm2, positions mm, frame axes (x forward, y left, z up from the frame's bed face)",
       "tessellation_mm": LIN_DEFL, "fused_solids": len(U.Solids), "cad_faces": len(U.Faces),
       "facets": int(m.CountFacets), "closed_surface": bool(m.isSolid()), "non_manifold": bool(m.hasNonManifolds()),
       "z_rotor_plane": z_p, "cell_axis_z": zc, "motors_xy": MOT, "patches": {}}
for nm in sorted(set(patch_of)):
    idx = np.where(patch_of == nm)[0]
    c, _, ar = tri_centres_normals(idx)
    write_stl(os.path.join(STL, nm + ".stl"), idx)
    rep["patches"][nm] = {"area_mm2": round(float(ar.sum()), 2), "facets": int(len(idx)),
                          "bbox_mm": [round(float(c[:, k].min()), 2) for k in range(3)] + [round(float(c[:, k].max()), 2) for k in range(3)]}
    log("%-18s %9.1f mm2 %8d facets" % (nm, ar.sum(), len(idx)))
write_stl(os.path.join(STL, "allsolid.stl"), np.arange(len(tri)))        # the whole wetted surface, for gap detection
rep["total_area_mm2"] = round(float(sum(v["area_mm2"] for v in rep["patches"].values())), 1)
json.dump(rep, open(os.path.join(HERE, "geometry.json"), "w"), indent=1)
log("done")
