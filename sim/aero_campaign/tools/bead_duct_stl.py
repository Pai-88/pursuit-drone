"""The axisymmetric lip duct of gen_wedge.py (and sim/duct_cfd/gen_case_v4.py) revolved into a closed STL, plus the hub
rod, for the 3D isolated-duct check against the axisymmetric result.

    python3 bead_duct_stl.py OUTDIR [--gap 0.85] [--lip 2.5] [--length 15.1] [--wall 0.84] [--top 3.5]
                             [--rod-z0 -0.16 --rod-z1 0.31]

Axes as the 3D cases: z up along the rotor axis, rotor plane at z = 0, metres. The section is the wedge cases' own
(inner wall at Ri = R + gap, a round bead of radius lip on the wall's top end, faired back to the wall, the wall down to
the exit), so the two models mesh the same body.
"""
import argparse
import math
import os

import numpy as np


def section(gap=0.85, lip=2.5, length=15.1, wall=0.84, top=3.5, D=50.8, n=16):
    """Closed (x_axial, r) loop in metres, x downstream (down), as gen_wedge.block_mesh."""
    mm = 1e-3
    Rp = D / 2 * mm
    rl = max(lip, wall / 2) * mm
    t = wall * mm
    x0 = -top * mm
    x1 = x0 + length * mm
    xa = x0 + rl
    Ri = Rp + gap * mm
    Rnose = Ri + 2 * rl
    Rte = Ri + t
    xc = xa + 2 * rl

    def nosept(phi):
        return (xa - rl * math.sin(phi), Ri + rl - rl * math.cos(phi))
    pts = [(x1, Ri)]                                              # exit, inner corner
    pts += [(xa, Ri)]                                             # up the inner wall
    pts += [nosept(math.pi * q / (2 * n)) for q in range(1, 2 * n + 1)]   # round the nose to the top of the bead
    pts += [(xa + (xc - xa) * q / n, Rte + (Rnose - Rte) * (1 + math.cos(math.pi * q / n)) / 2) for q in range(1, n + 1)]
    pts += [(x1, Rte)]                                            # down the outer wall to the exit
    return pts, dict(x0=x0, x1=x1, Ri=Ri, Rnose=Rnose, Rte=Rte, rl=rl)


def revolve(loop, nth=240):
    """Triangles of the surface of revolution of a closed (x, r) loop about the axis; 3D z = -x (up)."""
    tris = []
    th = np.linspace(0, 2 * np.pi, nth + 1)
    L = len(loop)
    for i in range(L):
        (xa, ra), (xb, rb) = loop[i], loop[(i + 1) % L]
        for k in range(nth):
            c0, s0, c1, s1 = math.cos(th[k]), math.sin(th[k]), math.cos(th[k + 1]), math.sin(th[k + 1])
            p00 = (ra * c0, ra * s0, -xa); p01 = (ra * c1, ra * s1, -xa)
            p10 = (rb * c0, rb * s0, -xb); p11 = (rb * c1, rb * s1, -xb)
            tris.append((p00, p10, p11)); tris.append((p00, p11, p01))
    return tris


def cylinder(r, z0, z1, nth=96):
    tris = []
    th = np.linspace(0, 2 * np.pi, nth + 1)
    for k in range(nth):
        a = (r * math.cos(th[k]), r * math.sin(th[k])); b = (r * math.cos(th[k + 1]), r * math.sin(th[k + 1]))
        tris.append(((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1)))
        tris.append(((a[0], a[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)))
        tris.append(((0, 0, z0), (b[0], b[1], z0), (a[0], a[1], z0)))
        tris.append(((0, 0, z1), (a[0], a[1], z1), (b[0], b[1], z1)))
    return tris


def write_stl(path, name, tris):
    with open(path, "w") as f:
        f.write(f"solid {name}\n")
        for a, b, c in tris:
            a, b, c = np.array(a), np.array(b), np.array(c)
            nrm = np.cross(b - a, c - a)
            l = np.linalg.norm(nrm)
            nrm = nrm / l if l > 0 else nrm
            f.write("facet normal %.6e %.6e %.6e\n outer loop\n" % tuple(nrm))
            for p in (a, b, c):
                f.write("  vertex %.9e %.9e %.9e\n" % tuple(p))
            f.write(" endloop\nendfacet\n")
        f.write(f"endsolid {name}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--gap", type=float, default=0.85)
    ap.add_argument("--lip", type=float, default=2.5)
    ap.add_argument("--length", type=float, default=15.1)
    ap.add_argument("--wall", type=float, default=0.84)
    ap.add_argument("--top", type=float, default=3.5)
    ap.add_argument("--rod-r", type=float, default=3.048)
    ap.add_argument("--rod-z0", type=float, default=-0.40)
    ap.add_argument("--rod-z1", type=float, default=0.25)
    o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True)
    loop, geo = section(o.gap, o.lip, o.length, o.wall, o.top)
    write_stl(os.path.join(o.out, "duct.stl"), "duct", revolve(loop))
    write_stl(os.path.join(o.out, "hub.stl"), "hub", cylinder(o.rod_r * 1e-3, o.rod_z0, o.rod_z1))
    print("duct section", {k: round(v * 1e3, 3) for k, v in geo.items()})
