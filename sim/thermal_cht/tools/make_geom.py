#!/usr/bin/env python3
"""PURSUIT-1 canopy CHT: geometry for snappyHexMesh, in metres.

    python3 tools/make_geom.py <case>/constant/triSurface

Writes one closed STL per solid part and geom.json (zones, boxes for heat sources, the column cylinders).
Frame axes as the CAD (x forward, y left, z up, bed face z = 0), mm in this file, m in the STL files.
Every position is read from or copied from the CAD scripts (cad/concepts2/quatrefoil_r3/build/r3_layout.py,
r3_build.py stage_cfd and bought(), hardware/carrier/design.py). Values marked est below are not in the CAD.
Printed shell: r3 frame, r3 cap, r4 tray (the final build), camera adapter, XIAO retainer, tail pin, as printed.
Board-level parts are rectilinear unions of boxes, written as closed surfaces (no CAD boolean needed).
"""
import importlib.util
import json
import math
import os
import shutil
import sys

import numpy as np
import trimesh

ROOT = "/Users/paing/Documents/pursuit_drone/"
R3 = ROOT + "cad/concepts2/quatrefoil_r3/"
R4 = ROOT + "cad/concepts2/quatrefoil_r4/"
_s = importlib.util.spec_from_file_location("carrier_design", ROOT + "hardware/carrier/design.py")
D = importlib.util.module_from_spec(_s)
_s.loader.exec_module(D)

# --- r3_layout.py values (copied, mm) ---
S = 114.0 / 2 / math.sqrt(2)                       # rotor centre offset, 40.31
MOTORS = [(S, S), (-S, S), (-S, -S), (S, -S)]
DY = 2.0                                           # carrier interface offset, frame y = -board Y + 2
ZCU, ZCT = 2.5, 3.3                                # carrier underside and top
ZM1 = ZCT + 5.5                                    # Matrix envelope top (r3_layout, est height)
ZP0 = ZM1 + 3.0                                    # pack bay floor, 11.8
XD = -10.4
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0
TOF_X, TOF_Y, TOF_Z = 71.25, -10.2, 8.4
MAI = dict(y0=22.0, y1=58.0, pcb=(1.7, 2.9))
FLOW = dict(x0=17.0, x1=53.0, hw=6.5, z0=0.85)
CAM_TILT = 10.0                                    # deg, as the CFD body (stage_cfd)

R_COL = 26.62                                      # mid-wall of the duct ring (26.24 to 27.01, measured on the frame STL)


def b2f(X, Y):
    return (X, -Y + DY)


def P(ref):
    return b2f(D.PLACED[ref][1], D.PLACED[ref][2])


def bx(x0, x1, y0, y1, z0, z1):
    return [min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)]


# --- solids, each a list of boxes (mm) ---
SOLIDS = {}
# Matrix 1S 4IN1: PCB 29.5 x 29.5 (est outline = 25.5 pattern + 2 x 2.0, SURVEY.md), 1.0 thick (est), on the carrier
# slots (centre at board 0,0), 1.5 mm damper stand-off above the carrier (est)
MX = (0.0, DY)
Z_MX = (ZCT + 1.5, ZCT + 2.5)
SOLIDS["matrix"] = [bx(MX[0] - 14.75, MX[0] + 14.75, MX[1] - 14.75, MX[1] + 14.75, *Z_MX)]
# carrier rev A (release e placements read from design.py), 0.8 thick: outline of design.py as boxes (chamfers squared off), with the four 220 uF cans as
# square prisms of the same plan area (6.3 mm diameter, top at z 9.09 as the CFD body)
car = [bx(-15.0, -10.5, *sorted(b2f(0, -15.0)[1:] + b2f(0, 10.5)[1:]), ZCU, ZCT),
       bx(10.5, 15.0, *sorted(b2f(0, -15.0)[1:] + b2f(0, 10.5)[1:]), ZCU, ZCT),
       bx(-15.0, 15.0, *sorted(b2f(0, 10.4)[1:] + b2f(0, 28.5)[1:]), ZCU, ZCT),
       bx(-12.0, 12.0, *sorted(b2f(0, 28.4)[1:] + b2f(0, 46.4)[1:]), ZCU, ZCT),
       bx(-12.5, 12.5, *sorted(b2f(0, 46.3)[1:] + b2f(0, 56.8)[1:]), ZCU, ZCT)]
CAN = 6.3 * math.sqrt(math.pi) / 2.0               # side of a square with the can's plan area
for k in ("C1", "C2", "C3", "C4"):
    x, y = P(k)
    car.append(bx(x - CAN / 2, x + CAN / 2, y - CAN / 2, y + CAN / 2, ZCT - 0.05, ZCU + 6.59))
SOLIDS["carrier"] = car
# XIAO ESP32-S3: PCB 17.8 x 21 x 1.0, shield can, USB-C (r3_build bought(), stack from the spec height table)
SOLIDS["xiao"] = [bx(-8.9, 8.9, *sorted(b2f(0, 51.0)[1:] + b2f(0, 30.0)[1:]), ZCT + 11.0, ZCT + 12.0),
                  bx(-6.5, 6.5, *sorted(b2f(0, 44.0)[1:] + b2f(0, 31.0)[1:]), ZCT + 11.95, ZCT + 14.0),
                  bx(-4.5, 4.5, *sorted(b2f(0, 51.9)[1:] + b2f(0, 44.5)[1:]), ZCT + 11.95, ZCT + 15.2)]
# MaixCAM Lite: PCB 23.24 x 36.92 x 1.2 (stage_cfd), low in the +y arm
SOLIDS["maixcam"] = [bx(-11.62, 11.62, MAI["y0"] - 0.92, MAI["y1"], *MAI["pcb"])]
# SG2002 package as a silicon block, 10 x 10 x 1.0 (est), on top at the board centre (side and place est)
YS = 0.5 * (MAI["y0"] - 0.92 + MAI["y1"])
SOLIDS["soc"] = [bx(-5.0, 5.0, YS - 5.0, YS + 5.0, MAI["pcb"][1] - 0.05, MAI["pcb"][1] + 1.0)]
# camera: 16 x 16 x 1 board, 12 x 12 x 4.5 sensor block, 12 mm lens as a square prism of equal area, tilted 10 deg
# about the pivot (r3_build camera_block, tilted); the board back moved 0.45 mm onto the adapter (the 0.5 mm foam
# tape becomes a contact layer, see make_case.py)
LS = 6.0 * math.sqrt(math.pi)
SOLIDS["camera"] = [bx(XCAM - 0.45, XCAM + 1.0, CAM_Y - 8, CAM_Y + 8, ZCAM - 8, ZCAM + 8),
                    bx(XCAM + 0.95, XCAM + 5.5, CAM_Y - 6, CAM_Y + 6, ZCAM - 6, ZCAM + 6),
                    bx(XCAM + 5.45, XCAM + 14.5, CAM_Y - LS / 2, CAM_Y + LS / 2, ZCAM - LS / 2, ZCAM + LS / 2)]
# links: the Matrix battery lead pair to the carrier BAT+ / BAT- pads (WP3, WP4), and the XIAO headers in the X1 / X2
# sockets, as blocks of an equivalent conductivity (make_case.py)
links = []
for wp in ("WP3", "WP4"):
    x, y = b2f(D.WIRE_PADS[wp][1], D.WIRE_PADS[wp][2])
    links.append(bx(x - 1.2, x + 1.2, y - 0.7, MX[1] - 14.75 + 2.0, ZCT - 0.05, Z_MX[0] + 0.05))
for sg in (-1, 1):
    links.append(bx(sg * 6.35, sg * 8.89, *sorted(b2f(0, 49.49)[1:] + b2f(0, 31.51)[1:]), ZCT - 0.05, ZCT + 11.05))
SOLIDS["links"] = links
# packs: GNB 1050 mAh 1S, 9 x 18.5 x 65 (spec), flat on 0.5 mm foam (r3_build bought())
SOLIDS["packs"] = [bx(XD + 0.8, XD + 65.8, -9.25, 9.25, ZP0 + 0.5, ZP0 + 9.5),
                   bx(XD - 65.8, XD - 0.8, -9.25, 9.25, ZP0 + 0.5, ZP0 + 9.5)]
# sensors: 3901-L0X board (36 x 13 x 1.0, est thickness) over the floor window; Pololu 3417 (13 x 18 mm, spec)
# turned 90 deg in the nose, 1.0 thick (est), with its sensor package
SOLIDS["sensors"] = [bx(FLOW["x0"], FLOW["x1"], -FLOW["hw"], FLOW["hw"], FLOW["z0"], FLOW["z0"] + 1.0),
                     bx(TOF_X, TOF_X + 1.0, TOF_Y - 9.0, TOF_Y + 9.0, TOF_Z - 6.5, TOF_Z + 6.5),
                     bx(TOF_X + 0.95, TOF_X + 2.5, TOF_Y - 3.2, TOF_Y + 3.2, TOF_Z - 1.5, TOF_Z + 1.5)]

# heat-source boxes (mm), inside the part named; make_case.py sets the power of each
SRC = {
    "matrix": {f"esc{i + 1}": None for i in range(4)},
    "carrier": {},
}
for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):        # ESC stage beside each motor plug (est)
    SRC["matrix"][f"esc{i + 1}"] = bx(MX[0] + sx * 14.75, MX[0] + sx * 5.75, MX[1] + sy * 14.75, MX[1] + sy * 5.75,
                                      Z_MX[0] - 1, Z_MX[1] + 1)
SRC["matrix"]["core"] = bx(MX[0] - 14.75, MX[0] + 14.75, MX[1] - 14.75, MX[1] + 14.75, Z_MX[0] - 1, Z_MX[1] + 1)
for k in ("C1", "C2", "C3", "C4"):
    x, y = P(k)
    SRC["carrier"][k] = bx(x - CAN / 2, x + CAN / 2, y - CAN / 2, y + CAN / 2, ZCU - 1, ZCT + 0.4)
for k in ("F1", "F2"):
    x, y = P(k)
    SRC["carrier"][k] = bx(x - 1.25, x + 1.25, y - 3.05, y + 3.05, ZCU - 1, ZCT + 0.4)
for k in [q for q in ("D1", "D2", "Q10") if q in D.PLACED]:
    x, y = P(k)
    SRC["carrier"][k] = bx(x - 1.8, x + 1.8, y - 1.0, y + 1.0, ZCU - 1, ZCT + 0.4)
SRC["carrier"]["path"] = bx(-15.0, 15.0, *sorted(b2f(0, 13.0)[1:] + b2f(0, 30.0)[1:]), ZCU - 1, ZCT + 0.4)
SRC["xiao"] = {"chip": bx(-6.5, 6.5, *sorted(b2f(0, 44.0)[1:] + b2f(0, 31.0)[1:]), ZCT + 10.5, ZCT + 14.5)}
SRC["soc"] = {"sg2002": SOLIDS["soc"][0]}
SRC["maixcam"] = {"board": bx(-12, 12, 20, 59, 1, 4)}
SRC["camera"] = {"sensor": [XCAM - 1, XCAM + 6, CAM_Y - 9, CAM_Y + 9, ZCAM - 9, ZCAM + 9]}
SRC["sensors"] = {"flow": bx(FLOW["x0"] - 1, FLOW["x1"] + 1, -FLOW["hw"] - 1, FLOW["hw"] + 1, 0, 3),
                  "range": bx(TOF_X - 1, TOF_X + 3, TOF_Y - 10, TOF_Y + 10, TOF_Z - 8, TOF_Z + 8)}
SRC["packs"] = {"front": SOLIDS["packs"][0], "rear": SOLIDS["packs"][1]}

SHELL = [("frame", R3 + "quatrefoil_r3_frame.stl"), ("cap", R3 + "quatrefoil_r3_cap.stl"),
         ("tray", R4 + "quatrefoil_r4_tray.stl"), ("adapter", R3 + "quatrefoil_r3_camera_adapter.stl"),
         ("retainer", R3 + "quatrefoil_r3_xiao_retainer.stl"), ("tailpin", R3 + "quatrefoil_r3_tail_pin.stl")]
ORDER = ["soc", "matrix", "carrier", "xiao", "maixcam", "camera", "sensors", "links", "packs"]   # snappy zone order


def box_union(boxes):
    """Closed triangulated surface of a union of axis-aligned boxes: cells of the rectilinear grid of all box planes,
    boundary faces between inside and outside cells, oriented outward."""
    xs = sorted({b[0] for b in boxes} | {b[1] for b in boxes})
    ys = sorted({b[2] for b in boxes} | {b[3] for b in boxes})
    zs = sorted({b[4] for b in boxes} | {b[5] for b in boxes})
    X, Y, Z = np.array(xs), np.array(ys), np.array(zs)
    cx, cy, cz = 0.5 * (X[1:] + X[:-1]), 0.5 * (Y[1:] + Y[:-1]), 0.5 * (Z[1:] + Z[:-1])
    inside = np.zeros((len(cx), len(cy), len(cz)), bool)
    for b in boxes:
        inside |= ((cx[:, None, None] > b[0]) & (cx[:, None, None] < b[1]) & (cy[None, :, None] > b[2]) &
                   (cy[None, :, None] < b[3]) & (cz[None, None, :] > b[4]) & (cz[None, None, :] < b[5]))
    pad = np.pad(inside, 1)
    quads = []
    for ax in range(3):
        a = np.diff(pad.astype(np.int8), axis=ax)          # +1 entering, -1 leaving along +axis
        for sgn in (1, -1):
            idx = np.argwhere(a == sgn)
            for i, j, k in idx:
                ijk = [i - 1, j - 1, k - 1]
                ijk[ax] += 1                               # face plane index
                lo = [ijk[0], ijk[1], ijk[2]]
                P0 = [X, Y, Z]
                o = [P0[d][lo[d]] if d == ax else None for d in range(3)]
                u, v = [d for d in range(3) if d != ax]
                c = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = [0.0, 0.0, 0.0]
                    p[ax] = P0[ax][lo[ax]]
                    p[u] = P0[u][lo[u] + du]
                    p[v] = P0[v][lo[v] + dv]
                    c.append(p)
                # entering (sgn +1) means inside is on the + side: outward normal is -axis
                n_out = -sgn
                q = c if (np.cross(np.subtract(c[1], c[0]), np.subtract(c[2], c[0]))[ax] * n_out > 0) else c[::-1]
                quads.append(q)
    tris = []
    for q in quads:
        tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    m = trimesh.Trimesh(vertices=np.array(tris).reshape(-1, 3), faces=np.arange(3 * len(tris)).reshape(-1, 3),
                        process=True)
    m.merge_vertices()
    return m


def rot_y(m, deg, about):
    """Rotation by -deg about +y through 'about', as Fusion's setToRotation(radians(-deg), +y) in r3_build.tilted()."""
    a = math.radians(-deg)
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    v = (m.vertices - about) @ R.T + about
    return trimesh.Trimesh(vertices=v, faces=m.faces, process=False)


def main(out):
    os.makedirs(out, exist_ok=True)
    info = {"units": "m", "solids": {}, "shell": [], "sources": {}, "columns": [], "order": ORDER}
    for name in ORDER:
        m = box_union(SOLIDS[name])
        if name == "camera":
            m = rot_y(m, CAM_TILT, np.array([XCAM + PIVOT, CAM_Y, ZCAM]))
        assert m.is_watertight and m.is_winding_consistent and m.volume > 0, name
        m.apply_scale(1e-3)
        m.export(os.path.join(out, name + ".stl"))
        info["solids"][name] = {"file": name + ".stl", "volume_mm3": round(m.volume * 1e9, 1),
                                "area_mm2": round(m.area * 1e6, 1), "bbox_mm": (m.bounds * 1e3).round(2).tolist()}
    for name, src in SHELL:
        m = trimesh.load(src)
        assert m.is_watertight, name
        m.apply_scale(1e-3)
        m.export(os.path.join(out, "shell_" + name + ".stl"))
        info["shell"].append({"name": "shell_" + name, "file": "shell_" + name + ".stl", "source": src.replace(ROOT, ""),
                              "volume_mm3": round(m.volume * 1e9, 1)})
    for reg, d in SRC.items():
        info["sources"][reg] = {}
        for k, b in d.items():
            if reg == "camera":                            # source box around the tilted module (loose, inside part)
                pass
            info["sources"][reg][k] = [v * 1e-3 for v in b]
    for i, (x, y) in enumerate(MOTORS):
        info["columns"].append({"name": f"col{i + 1}", "x": x * 1e-3, "y": y * 1e-3, "r": R_COL * 1e-3})
    json.dump(info, open(os.path.join(out, "geom.json"), "w"), indent=1)
    for k, v in info["solids"].items():
        print(f"{k:8s} vol {v['volume_mm3']:9.1f} mm3  bbox {v['bbox_mm']}")


if __name__ == "__main__":
    main(sys.argv[1])
