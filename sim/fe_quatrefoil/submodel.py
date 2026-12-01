"""Submodel of one motor hub (the disc, its pins and the three spokes to r = 14 mm) for the 0.66 mm ligaments.

    python3 submodel.py mesh <S1|S2|S3> <motor 1..4>
    python3 submodel.py run  <S1|S2|S3> <motor> <global mesh tag> <case> [...]

The ligament is the wall between the 1.75 mm centre hole and each 0.9 mm screw hole: 3.3 - 0.9 - 1.75 = 0.65 mm (calc
from r3_build.py), 0.66 mm in the CAD wall check (walls.json), 1.6 mm tall (the hub). The submodel is cut from the same
STEP solid with OpenCASCADE (gmsh BooleanIntersection with a cylinder r 14 about the motor axis), meshed finer at the
three ligaments, and driven at its cut faces (the spokes at r = 14) by the displacements of the global result
(CalculiX *SUBMODEL, *BOUNDARY, SUBMODEL). The cut is 7 mm (1.4 to 1.8 spoke heights) from the hub rim.

Cases (loads inside the submodel are the global loads of the same case, restricted to its region):
  hover, g2, burst   flight steps 1, 2, 3 of the global 'flight' job; motor load through the three screw heads (A)
  hoverB             as hover, motor rigid on the hub top (B): the clamped-base bound
  preload            10 N clamp per screw (est, a light hand torque on an M1.4): head annulus up, base annulus down;
                     self-equilibrated, cut held (no global field)
  flat               flat drop, energy-equivalent load (flat_eq): the motor's peak force down through the rigid base and
                     the frame's load factor on the hub, hub underside on the floor (held in z)
  corner             corner drop, energy-equivalent load (corner_eq): the motor's and the hub's d'Alembert forces
"""
import math
import os
import subprocess
import sys

import numpy as np

import cases as cs
import fq_common as c

R_SUB = 14.0
# ligament, hub, spokes size (mm); radii of the three refinement cylinders about each ligament (mm). S3 keeps the hub
# at 0.3 and tightens the cylinders: at 0.045 / 0.25 (405,000 nodes) the bundled SPOOLES stops with a segmentation fault,
# as sim/fe/README.md section 1 found for frame B above about 1.1 million equations
LEVELS = {"S1": (0.16, 0.4, 0.4, (0.55, 1.1, 1.9)), "S2": (0.08, 0.3, 0.35, (0.55, 1.1, 1.9)),
          "S3": (0.055, 0.3, 0.35, (0.42, 0.8, 1.4))}

GEO = """SetFactory("OpenCASCADE");
Merge "{step}";
Cylinder(1000) = {{{mx}, {my}, -1, 0, 0, 9, {R}}};
BooleanIntersection{{ Volume{{1}}; Delete; }}{{ Volume{{1000}}; Delete; }}
Mesh.CharacteristicLengthMin = 0.02;
Mesh.CharacteristicLengthMax = {ls};
Mesh.CharacteristicLengthFromCurvature = 0;
Mesh.CharacteristicLengthFromPoints = 0;
Mesh.CharacteristicLengthExtendFromBoundary = 0;
Mesh.Algorithm = 5;
Mesh.Algorithm3D = 10;
Mesh.MshFileVersion = 2.2;
General.NumThreads = 2;
lx[] = {{{lx}}}; ly[] = {{{ly}}};
For k In {{0:2}}
  Field[1+3*k] = Cylinder; Field[1+3*k].Radius = {r1}; Field[1+3*k].XCenter = lx[k]; Field[1+3*k].YCenter = ly[k];
  Field[1+3*k].ZCenter = 0.8; Field[1+3*k].XAxis = 0; Field[1+3*k].YAxis = 0; Field[1+3*k].ZAxis = 2.0; Field[1+3*k].VIn = {ll}; Field[1+3*k].VOut = 1e3;
  Field[2+3*k] = Cylinder; Field[2+3*k].Radius = {r2}; Field[2+3*k].XCenter = lx[k]; Field[2+3*k].YCenter = ly[k];
  Field[2+3*k].ZCenter = 0.8; Field[2+3*k].XAxis = 0; Field[2+3*k].YAxis = 0; Field[2+3*k].ZAxis = 2.2; Field[2+3*k].VIn = {l2}; Field[2+3*k].VOut = 1e3;
  Field[3+3*k] = Cylinder; Field[3+3*k].Radius = {r3}; Field[3+3*k].XCenter = lx[k]; Field[3+3*k].YCenter = ly[k];
  Field[3+3*k].ZCenter = 0.8; Field[3+3*k].XAxis = 0; Field[3+3*k].YAxis = 0; Field[3+3*k].ZAxis = 2.4; Field[3+3*k].VIn = {l3}; Field[3+3*k].VOut = 1e3;
EndFor
Field[10] = Cylinder; Field[10].Radius = 7.4; Field[10].XCenter = {mx}; Field[10].YCenter = {my}; Field[10].ZCenter = 1.0;
Field[10].XAxis = 0; Field[10].YAxis = 0; Field[10].ZAxis = 4; Field[10].VIn = {lh}; Field[10].VOut = 1e3;
Field[11] = MathEval; Field[11].F = "{ls}";
Field[12] = Min; Field[12].FieldsList = {{1:11}};
Background Field = 12;
"""


def ligament_points(i):
    """Mid-point of each ligament (between the centre hole and the screw hole), xy."""
    mx, my, _ = c.MOTORS[i]
    rm = 0.5 * (c.R_BORE + c.R_SC - c.R_SCREW)
    out = []
    for sx, sy in c.screw_centres(i):
        u = np.array([sx - mx, sy - my]) / c.R_SC
        out.append((mx + rm * u[0], my + rm * u[1]))
    return out


def mesh(level, i):
    ll, lh, ls, (r1, r2, r3) = LEVELS[level]
    mx, my, _ = c.MOTORS[i]
    lp = ligament_points(i)
    tag = f"sub{i + 1}_{level}"
    geo = os.path.join(c.WORK, tag + ".geo")
    open(geo, "w").write(GEO.format(step=c.FRAME_STEP, mx=f"{mx:.5f}", my=f"{my:.5f}", R=R_SUB, ll=ll, l2=min(2 * ll, lh),
                                    l3=min(4 * ll, lh), lh=lh, ls=ls, r1=r1, r2=r2, r3=r3, lx=",".join(f"{p[0]:.5f}" for p in lp),
                                    ly=",".join(f"{p[1]:.5f}" for p in lp)))
    msh = os.path.join(c.WORK, tag + ".msh")
    with open(os.path.join(c.WORK, tag + "_gmsh.log"), "w") as lg:
        rc = subprocess.call([c.GMSH, geo, "-3", "-o", msh, "-nt", "2"], stdout=lg, stderr=subprocess.STDOUT)
    if rc != 0:
        sys.exit("gmsh failed on " + tag)
    xyz4, tet4 = c.read_msh_tets(msh)
    xyz, tet10, nc = c.tet4_to_tet10(xyz4, tet4)
    f6 = c.boundary_faces(tet10)
    q, el = c.mesh_quality(xyz, tet10)
    np.savez(os.path.join(c.WORK, f"mesh_{tag}.npz"), xyz=xyz, tet10=tet10, f6=f6, ncorner=nc, quality=q)
    c.write_mesh_inp(os.path.join(c.WORK, f"mesh_{tag}.inp"), xyz, tet10)
    # elements across the ligament: mean edge length of the elements whose centroid is within 0.35 mm of a ligament
    cen = xyz[tet10[:, :4]].mean(1)
    near = np.zeros(len(tet10), dtype=bool)
    for p in lp:
        near |= np.hypot(cen[:, 0] - p[0], cen[:, 1] - p[1]) < 0.35
    info = {"mesh": tag, "sizes_ligament_hub_spokes_mm": [ll, lh, ls], "nodes": int(len(xyz)), "elements": int(len(tet10)),
            "volume_mm3": float(c.tet_volumes(xyz, tet10).sum()), "quality_min": float(q.min()),
            "ligament_mean_edge_mm": float(el[near].mean()), "elements_across_ligament": float(c.LIGAMENT_T_NOM / el[near].mean())}
    c.jdump(info, os.path.join(c.WORK, f"mesh_{tag}.json"))
    c.log(info)


def ligament_nodes(ms, i):
    """Nodes of the three ligaments: within the hub thickness, between the centre hole and each screw hole, in the
    strip of half-width 0.5 mm along the line from the motor axis through the screw axis. Returns list of arrays."""
    mx, my, _ = c.MOTORS[i]
    out = []
    p = ms.xyz
    for sx, sy in c.screw_centres(i):
        u = np.array([sx - mx, sy - my]) / c.R_SC
        d = p[:, :2] - np.array([mx, my])
        s = d @ u
        t = np.abs(d[:, 0] * u[1] - d[:, 1] * u[0])
        out.append(np.where((s > c.R_BORE - 0.05) & (s < c.R_SC - c.R_SCREW + 0.05) & (t < 0.5) & (p[:, 2] > -0.01) & (p[:, 2] < c.T_HUB + 0.01))[0])
    return out


def deck(sm, i, gtag, case):
    S = {"hub_top": sm.hub_top(i), "head": sm.head_annuli(i), "pins": sm.pin_faces(i), "spokes": sm.spoke_faces(i)}
    r_n = np.hypot(sm.xyz[:, 0] - c.MOTORS[i][0], sm.xyz[:, 1] - c.MOTORS[i][1])
    cut = np.where(r_n > R_SUB - 0.02)[0]
    dk = c.Deck(sm, f"mesh_{sm.tag}.inp")
    loads = {}
    extra = ""
    bc = ""
    mx, my, _ = c.MOTORS[i]
    gfrd = {"flat": f"flat_eq_{gtag}.frd", "corner": f"corner_eq_{gtag}.frd"}.get(case, f"flight_{gtag}.frd")
    step = {"hover": 1, "g2": 2, "burst": 3, "hoverB": 1}.get(case, 1)
    if case in ("hover", "g2", "burst", "hoverB"):
        n = step
        k = c.T_HOVER / 0.32
        cfd = c.AIRFRAME_CFD_AT_032
        m_unit = sum(c.MOTOR_UNIT_G.values()) * 1e-3
        f_screw = n * (c.T_HOVER + k * cfd["bells"] / 4) - n * m_unit * c.G * 1e-3
        if case == "hoverB":
            ref, rot = dk.rigid(sm.nodes_of(S["hub_top"]), (mx, my, c.T_HUB))
            loads[ref] = np.array([0, 0, f_screw])
            loads[rot] = np.array([0, 0, -c.SPIN[i] * n * c.Q_HOVER_NMM])
        else:
            l, _ = sm.traction_loads(S["head"], (0, 0, f_screw))
            cs.add(loads, l)
            cs.add(loads, cs.tangential_pin_loads(sm, {f"pins{i}": S["pins"]}, i, -c.SPIN[i] * n * c.Q_HOVER_NMM))
        # spokes download: the global spread it over the whole spoke length (r 7.15 to 25.95); the share inside r 14
        a_in = sm.area[S["spokes"]].sum()
        fr = (R_SUB - 7.15) / (25.95 - 7.15)
        l, _ = sm.traction_loads(S["spokes"], (0, 0, n * k * cfd["spokes"] / 4 * fr))
        cs.add(loads, l)
        extra += f"*DLOAD\nEALL,GRAV,{n * c.G:.4f},0.,0.,-1.\n"
    elif case == "preload":
        P = 10.0
        top = []
        for sx, sy in c.screw_centres(i):
            rr = np.hypot(sm.cen[:, 0] - sx, sm.cen[:, 1] - sy)
            top.append(np.where((rr < c.R_HEAD) & (rr > c.R_SCREW - 0.05) & (sm.nrm[:, 2] > 0.99) & (abs(sm.cen[:, 2] - c.T_HUB) < 0.02))[0])
            bot = np.where((rr < c.R_HEAD) & (rr > c.R_SCREW - 0.05) & (sm.nrm[:, 2] < -0.99) & (abs(sm.cen[:, 2]) < 0.02))[0]
            l, _ = sm.traction_loads(bot, (0, 0, P))
            cs.add(loads, l)
            l, _ = sm.traction_loads(top[-1], (0, 0, -P))
            cs.add(loads, l)
        bc = "*BOUNDARY\nNCUT,1,3\n"
    elif case == "flat":
        E = c.jload(f"flat_{gtag}_energy.json")
        ref, rot = dk.rigid(sm.nodes_of(S["hub_top"]), (mx, my, c.T_HUB))
        loads[ref] = np.array([0, 0, -E["F_motor_N"][i]])
        extra += f"*DLOAD\nEALL,GRAV,{E['frame_load_factor_g'] * c.G:.4f},0.,0.,-1.\n"
        under = sm.nodes_of(np.where((sm.nrm[:, 2] < -0.99) & (abs(sm.cen[:, 2]) < 0.01))[0])
        bc = c.nset("NUNDER", under + 1) + "*BOUNDARY\nNUNDER,3,3\n"
    elif case == "corner":
        meta = c.jload(f"corner_{gtag}_meta.json")
        Fp = c.jload(f"corner_{gtag}_energy.json")["F_peak_N"]
        a, al, cg = Fp * np.array(meta["a_mm_s2_per_N"]), Fp * np.array(meta["alpha_rad_s2_per_N"]), np.array(meta["cg_mm"])
        ref_xyz = (mx, my, c.T_HUB)
        ref, rot = dk.rigid(sm.nodes_of(S["hub_top"]), ref_xyz)
        for p, m in c.motor_points(i):
            nid = dk.node(p)
            dk.parts.append(c.rigid_rows(nid, p, ref, rot, ref_xyz))
            loads[nid] = loads.get(nid, np.zeros(3)) - m * (a + np.cross(al, p - cg))
        w = c.body_force_weights(sm.xyz, sm.tet10, sm.n) * c.RHO
        acc = a[None, :] + np.cross(al[None, :], sm.xyz - cg)
        for nn in np.where(np.abs(w) > 0)[0]:
            loads[int(nn) + 1] = loads.get(int(nn) + 1, np.zeros(3)) - w[nn] * acc[nn]
    else:
        raise ValueError(case)
    txt = dk.text() + c.nset("NCUT", cut + 1)
    if case != "preload":
        txt += f"*SUBMODEL, TYPE=NODE, INPUT={gfrd}\nNCUT\n"
    txt += bc
    txt += "*STEP\n*STATIC\n"
    if case != "preload":
        txt += f"*BOUNDARY, SUBMODEL, STEP={step}\nNCUT,1,3\n"
    txt += c.cload(loads) + extra + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NCUT, TOTALS=ONLY\nRF\n*END STEP\n"
    return txt, {"case": case, "global": gfrd, "global_step": step, "cut_nodes": int(len(cut)),
                 "applied_N": np.sum([v for v in loads.values()], axis=0).tolist() if loads else [0, 0, 0]}


def run(level, i, gtag, cases):
    tag = f"sub{i + 1}_{level}"
    sm = c.Mesh(tag)
    for case in cases:
        job = f"{tag}_{case}_{gtag}"
        txt, meta = deck(sm, i, gtag, case)
        open(os.path.join(c.WORK, job + ".inp"), "w").write(txt)
        meta["solve_s"] = round(c.run_ccx(job), 1)
        c.jdump(meta, os.path.join(c.WORK, job + "_meta.json"))


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        mesh(sys.argv[2], int(sys.argv[3]) - 1)
    else:
        run(sys.argv[2], int(sys.argv[3]) - 1, sys.argv[4], sys.argv[5:])
