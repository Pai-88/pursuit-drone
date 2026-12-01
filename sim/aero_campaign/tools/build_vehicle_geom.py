# CFD geometry of the whole aircraft from the CAD outputs, as STL parts in millimetres (FreeCAD, headless).
#
#   AERO_GEOM_OUT=<dir> /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd tools/build_vehicle_geom.py
#
# Reads (never writes) cad/frame_b: params.json, out/frame_b3_assembly.step (frame and feet), out/canopy.step,
# out/vision_parts.step (tail-fin tray and camera adapter) and, when present, the sensor-bracket STEP; the bought
# parts are the CAD's own ghosts (onboard_parts.py, pod_locate.py, the motor ghost of frame.py): GTS V3 1003 motors as
# solid cans with the prop hub, the GC4653 camera, the VL53L5CX module and bracket when no STEP carries them, the
# MaixCAM Lite on the fin, the flight board in the channel under the cell, the XIAO and the flow sensor under the plate.
# The canopy is filled to its outer envelope later (finalize_geom.py): the air inside it belongs to the board-airflow
# study, not to the external aerodynamics.
#
# The frame is split into regions for the force bookkeeping: duct<i> (the guard ring of rotor i: wall, lip, flange,
# diamonds), spokes<i> (pod and spokes inside ring i, in the rotor wake), core (everything else).
# Rotor numbering (Betaflight quad X): 1 rear right, 2 front right, 3 rear left, 4 front left; x forward, y left, z up.
import json
import math
import os
import sys

sys.dont_write_bytecode = True                       # import the CAD modules without writing into cad/
import FreeCAD as App  # noqa: E402
import Mesh  # noqa: E402
import MeshPart  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

REPO = "/Users/paing/Documents/pursuit_drone"
CAD = os.path.join(REPO, "cad", "frame_b")
OUTC = os.path.join(CAD, "out")
sys.path.insert(0, CAD)
sys.path.insert(1, os.path.join(REPO, "sim", "duct_cfd"))
import onboard_parts as ob  # noqa: E402
import pod_locate as pl  # noqa: E402

OUT = os.environ.get("AERO_GEOM_OUT", os.path.join(REPO, "sim", "aero_campaign", "geom", "vehicle"))
os.makedirs(OUT, exist_ok=True)
P = {k: v for k, v in json.load(open(os.path.join(CAD, "params.json"))).items() if not k.startswith("_")}
T = P["plate_t"]
GAP = P["lipduct_tip_gap"] if P.get("guard_type", "lipduct") == "lipduct" else P["tip_gap"]
Ri = P["prop_d"] / 2 + GAP
r_m = P["wb"] / 2
Z_P = T + P["motor_seat_h"] + P["prop_above_seat"]
# Betaflight numbering: 1 rear right (CW), 2 front right (CCW), 3 rear left (CCW), 4 front left (CW), seen from above
ROTORS = [dict(name="r1", ang=225.0, spin=-1), dict(name="r2", ang=315.0, spin=1),
          dict(name="r3", ang=135.0, spin=1), dict(name="r4", ang=45.0, spin=-1)]
for r in ROTORS:
    r["x"], r["y"] = r_m * math.cos(math.radians(r["ang"])), r_m * math.sin(math.radians(r["ang"]))
LIN, ANG = 0.03, 0.25                                  # tessellation: chord error (mm), angle (rad)
info = dict(sources={}, parts={}, rotors=ROTORS, z_prop=Z_P, Ri=Ri, params_note=P.get("guard_type"))


def tess(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=LIN, AngularDeflection=ANG, Relative=False)


def save(name, shape, note):
    m = tess(shape)
    m.write(os.path.join(OUT, name + ".stl"))
    bb = shape.BoundBox
    info["parts"][name] = dict(note=note, facets=m.CountFacets, closed=bool(m.isSolid()),
                               bbox=[round(bb.XMin, 2), round(bb.XMax, 2), round(bb.YMin, 2), round(bb.YMax, 2),
                                     round(bb.ZMin, 2), round(bb.ZMax, 2)], volume_mm3=round(shape.Volume, 1))
    return m


def read(fname):
    path = os.path.join(OUTC, fname)
    info["sources"][fname] = dict(mtime=os.path.getmtime(path), size=os.path.getsize(path))
    return Part.read(path)


# ---------------------------------------------------------------------------------------------- the frame, in regions
asm = read("frame_b3_assembly.step")
sols = asm.Solids
i_fr = max(range(len(sols)), key=lambda j: sols[j].Volume)
frame = sols[i_fr]
feet = [s_ for j, s_ in enumerate(sols) if j != i_fr]
fm = tess(frame)
regions = {"core": []}
for r in ROTORS:
    regions["duct" + r["name"][1]] = []
    regions["spokes" + r["name"][1]] = []
for f in fm.Facets:
    cx = sum(p[0] for p in f.Points) / 3.0
    cy = sum(p[1] for p in f.Points) / 3.0
    cz = sum(p[2] for p in f.Points) / 3.0
    key = "core"
    for r in ROTORS:
        d = math.hypot(cx - r["x"], cy - r["y"])
        if d < Ri - 0.3 and cz > -0.5:
            key = "spokes" + r["name"][1]
            break
        if d <= Ri + 4.5:
            key = "duct" + r["name"][1]
            break
    regions[key].append(f.Points)
with open(os.path.join(OUT, "frame.stl"), "w") as fo:          # one closed surface, one solid per region
    for k, tris in regions.items():
        fo.write("solid %s\n" % k)
        for a, b, c in tris:
            fo.write("facet normal 0 0 0\n outer loop\n")
            for p in (a, b, c):
                fo.write("  vertex %.6f %.6f %.6f\n" % tuple(p))
            fo.write(" endloop\nendfacet\n")
        fo.write("endsolid %s\n" % k)
bb = frame.BoundBox
info["parts"]["frame"] = dict(note="frame_b3_assembly.step, largest solid", facets=fm.CountFacets,
                              closed=bool(fm.isSolid()), regions={k: len(v) for k, v in regions.items()},
                              bbox=[round(bb.XMin, 2), round(bb.XMax, 2), round(bb.YMin, 2), round(bb.YMax, 2),
                                    round(bb.ZMin, 2), round(bb.ZMax, 2)], volume_mm3=round(frame.Volume, 1))
fp = P.get("foot_pad", {})
pads = []
if fp.get("fitted"):                                    # foam pads under the soles (params foot_pad), as flown
    t_pad = fp["layers"] * fp["layer_t"]
    for ft in feet:
        b = ft.BoundBox
        pads.append(Part.makeCylinder(fp["d"] / 2, t_pad, V(b.Center.x, b.Center.y, b.ZMin - t_pad)))
info["foot_pads"] = dict(fitted=bool(pads), d=fp.get("d"), thickness=fp.get("layers", 0) * fp.get("layer_t", 0))
save("feet", Part.makeCompound(feet + pads), "frame_b3_assembly.step, the four feet, and the foam pads under them")

# ---------------------------------------------------------------------------------------------- printed parts
can = read("canopy.step")
save("canopy_raw", can, "canopy.step: black body and diffuser (filled to the outer envelope in finalize_geom.py)")
vis = read("vision_parts.step")
vs = vis.Solids
i_tr = min(range(len(vs)), key=lambda j: vs[j].BoundBox.XMin)   # the solid furthest aft
tray = vs[i_tr]
adapter = [s_ for j, s_ in enumerate(vs) if j != i_tr]
cv = json.load(open(os.path.join(OUTC, "checks_vision.json")))
xb = cv.get("board_x", -34.0)


def solids_of(fname, front):
    """Solids of a CAD output on the front (x > 0) or the rear (x < 0) of the aircraft; [] if the file is missing."""
    if not os.path.exists(os.path.join(OUTC, fname)):
        return []
    return [s_ for s_ in read(fname).Solids if (s_.BoundBox.Center.x > 0) == front]


ghost_v = solids_of("vision_bought_ghosts.step", False)            # MaixCAM Lite on the fin
ghost_c = solids_of("vision_bought_ghosts.step", True)             # GC4653 camera
tof_b = solids_of("tof_parts.step", True)                          # front range bracket (the rear one is not fitted)
tof_m = solids_of("tof_bought_ghosts.step", True)                  # VL53L5CX module
info["ghost_sources"] = dict(maixcam="vision_bought_ghosts.step" if ghost_v else "onboard_parts.maixcam",
                             gc4653="vision_bought_ghosts.step" if ghost_c else "onboard_parts.gc4653",
                             tof_bracket="tof_parts.step" if tof_b else "onboard_parts.tof_front_bracket",
                             tof_module="tof_bought_ghosts.step" if tof_m else "onboard_parts.tof_front_module",
                             rear_range="not fitted (params tof_rear.fitted false): left out")
vision = Part.makeCompound([tray] + (ghost_v or [ob.maixcam(xb)]))
save("vision", vision, "tail-fin tray (vision_parts.step) and the MaixCAM Lite")
cam = adapter + (ghost_c or [ob.gc4653()]) + (tof_b or [ob.tof_front_bracket()]) + (tof_m or [ob.tof_front_module()])
save("camera", Part.makeCompound(cam), "camera adapter, GC4653 camera (0 deg), front range bracket and VL53L5CX module")

# ---------------------------------------------------------------------------------------------- bought parts (ghosts)
mot = []
for r in ROTORS:
    can_ = Part.makeCylinder(6.75, 9.2, V(r["x"], r["y"], T))                    # base and bell as one can, T to T + 9.2
    hub = Part.makeCylinder(3.0, Z_P + 2.0 - (T + 9.2), V(r["x"], r["y"], T + 9.2))   # prop hub up through the disk
    mot.append(can_.fuse(hub).removeSplitter())
save("motors", Part.makeCompound(mot), "GTS V3 1003 as a 13.5 mm can, plate top to the bell top, and the prop hub")
ao = P["aio_outline"]
z_b = T + P["standoff_h"]
aio = Part.makeBox(ao, ao, 3.5, V(-ao / 2, -ao / 2, z_b))
tape = P.get("tape_t", 0.0)
flow = Part.makeBox(P["flow_l"], P["flow_w"], P["lens_below_plate"] + tape,
                    V(-P["flow_l"] / 2, P["strap_len"] / 2 + 0.6, -P["lens_below_plate"] - tape))
xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5 + tape, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"],
                                                              -3.5 - tape))
save("boards", Part.makeCompound([aio, flow, xiao]), "flight board in the channel, XIAO and flow sensor under the plate")
z_seat = pl.cell_seat_z(P)
rc = P["batt_w"] / 2
cell = Part.makeCylinder(rc, P["cell_len_caps"], V(0, -P["cell_len_caps"] / 2 + pl.cell_y(P), z_seat + rc), V(0, 1, 0))
save("cell", cell, "18650 with holder caps (inside the canopy envelope)")
info["cg_note"] = "checks_vision.json cg cases"
info["cg"] = cv.get("cg", {})
json.dump(info, open(os.path.join(OUT, "build_info.json"), "w"), indent=1, default=str)
print("GEOM_DONE", OUT)
