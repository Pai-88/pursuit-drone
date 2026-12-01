# Induced power of each actuator disk of a 3D case from the flow through planes just above and below its force
# layer (ParaView integration of the solved field), the 3D counterpart of the face-flux power of the wedge cases.
#
#   /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch sim/aero_campaign/tools/pv_plane_power.py CASE
#   -> CASE/plane_power.json
#
# For each rotor and each of its 12 loading bands: the mean downward velocity through the band's annulus on the plane
# one force-layer half-thickness above (u_up) and below (u_dn) the layer, i.e. through the centres of the cells next to
# the layer; P_plane = sum over bands of T_band * (u_up + u_dn) / 2. Also the whole-disk flow on both planes.
import json
import os
import sys

from paraview.simple import *  # noqa: F401,F403
from paraview import servermanager

case = os.path.abspath(sys.argv[1])
cj = json.load(open(os.path.join(case, "case.json")))
t_layer = cj["disk"]["thickness"]
tmp = os.path.join(case, "pp.foam")
open(tmp, "a").close()
r = OpenFOAMReader(FileName=tmp)
r.MeshRegions = ["internalMesh"]
r.CellArrays = ["U"]
r.UpdatePipelineInformation()
t = max(r.TimestepValues)
out = {}
try:
    for rot in cj["rotors_out"]:
        c, ax = rot["centre"], rot["axis"]
        res = {"bands": []}
        planes = {}
        for tag, sgn in (("up", 1.0), ("dn", -1.0)):
            o = [c[i] + sgn * ax[i] * 0.75 * t_layer for i in range(3)]
            sl = Slice(Input=r)
            sl.SliceType = "Plane"
            sl.SliceType.Origin = o
            sl.SliceType.Normal = ax
            planes[tag] = sl
        P = 0.0
        for (r0, r1, Tb, Fb) in rot["bands"]:
            row = dict(r0=r0, r1=r1, T=Tb)
            for tag, sl in planes.items():
                c1 = Clip(Input=sl)
                c1.ClipType = "Cylinder"
                c1.ClipType.Center = c
                c1.ClipType.Axis = ax
                c1.ClipType.Radius = r1
                c1.Invert = 1
                c2 = Clip(Input=c1)
                c2.ClipType = "Cylinder"
                c2.ClipType.Center = c
                c2.ClipType.Axis = ax
                c2.ClipType.Radius = r0
                c2.Invert = 0
                iv = IntegrateVariables(Input=c2)
                iv.UpdatePipeline(t)
                d = servermanager.Fetch(iv)
                area = d.GetCellData().GetArray("Area").GetValue(0)
                u = d.GetCellData().GetArray("U").GetTuple3(0)
                q = -(u[0] * ax[0] + u[1] * ax[1] + u[2] * ax[2])
                row["u_" + tag] = q / area if area > 0 else float("nan")
                row["area_" + tag] = area
                for f in (iv, c2, c1):
                    Delete(f)
            row["u_mean"] = 0.5 * (row["u_up"] + row["u_dn"])
            P += Tb * row["u_mean"]
            res["bands"].append(row)
        res["P_plane"] = P
        res["T"] = sum(b[2] for b in rot["bands"])
        res["flow_up"] = sum(b["u_up"] * b["area_up"] for b in res["bands"])
        res["flow_dn"] = sum(b["u_dn"] * b["area_dn"] for b in res["bands"])
        out[rot["name"]] = res
finally:
    os.remove(tmp)
json.dump(out, open(os.path.join(case, "plane_power.json"), "w"), indent=1)
print("PLANE_POWER", json.dumps({k: round(v["P_plane"], 4) for k, v in out.items()}))
