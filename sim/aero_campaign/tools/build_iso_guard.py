# One guard of the aircraft on its own, for the isolated-duct reference of the 3D aircraft cases (FreeCAD, headless).
#
#   AERO_GEOM_OUT=<dir> /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd tools/build_iso_guard.py
#
# The frame solid of cad/frame_b/out/frame_b3_assembly.step cut by a cylinder of radius 31.5 mm round the front-left
# rotor (r4, at 45 deg): the guard ring with its lip, wall, diamonds and flange, its three spokes and pod, and the stubs
# of the plate that reach into that circle; the motor as the same can and prop hub as the aircraft cases. Moved so
# the rotor axis is the z axis, the blade plane at z = 0; metres. Reads the CAD, never writes into it.
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import MeshPart  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

REPO = "/Users/paing/Documents/pursuit_drone"
CAD = os.path.join(REPO, "cad", "frame_b")
OUT = os.environ.get("AERO_GEOM_OUT", os.path.join(REPO, "sim", "aero_campaign", "geom", "iso_guard"))
os.makedirs(OUT, exist_ok=True)
P = {k: v for k, v in json.load(open(os.path.join(CAD, "params.json"))).items() if not k.startswith("_")}
T = P["plate_t"]
Z_P = T + P["motor_seat_h"] + P["prop_above_seat"]
r_m = P["wb"] / 2
mx = my = r_m * math.cos(math.radians(45.0))
asm = Part.read(os.path.join(CAD, "out", "frame_b3_assembly.step"))
sols = asm.Solids
frame = sols[max(range(len(sols)), key=lambda j: sols[j].Volume)]
guard = frame.common(Part.makeCylinder(31.5, 30.0, V(mx, my, -2.0)))
motor = Part.makeCylinder(6.75, 9.2, V(mx, my, T)).fuse(Part.makeCylinder(3.0, Z_P + 2.0 - (T + 9.2),
                                                                         V(mx, my, T + 9.2))).removeSplitter()


def write(shape, name):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.25, Relative=False)
    with open(os.path.join(OUT, name + ".stl"), "w") as f:
        f.write("solid %s\n" % name)
        for fc in m.Facets:
            f.write("facet normal 0 0 0\n outer loop\n")
            for p in fc.Points:
                f.write("  vertex %.9e %.9e %.9e\n" % ((p[0] - mx) * 1e-3, (p[1] - my) * 1e-3, (p[2] - Z_P) * 1e-3))
            f.write(" endloop\nendfacet\n")
        f.write("endsolid %s\n" % name)
    return m.CountFacets, bool(m.isSolid())


info = dict(guard=write(guard, "guard"), motor=write(motor, "motor"), rotor_centre_mm=[mx, my, Z_P],
            guard_volume_mm3=round(guard.Volume, 1))
json.dump([{"name": "guard", "file": "guard.stl", "level": [7, 7], "group": "duct"},
           {"name": "motor", "file": "motor.stl", "level": [6, 6], "group": "motors"}],
          open(os.path.join(OUT, "parts.json"), "w"), indent=1)
json.dump(info, open(os.path.join(OUT, "build_info.json"), "w"), indent=1)
print("ISO_GUARD_DONE", info)
