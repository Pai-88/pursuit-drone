"""Submodel of one duct-wall spoke root (sharp in r3 and r5): is the hot spot there resolved by the global mesh?

    python3 rootsub.py mesh <T1|T2|T3> <A|B>
    python3 rootsub.py run  <T1|T2|T3> <A|B> <global mesh tag> <burst|corner>
    python3 rootsub.py post <T1|T2|T3> <A|B> <global mesh tag> <burst|corner>

Root A: guard 2, the root with the highest across-layer stress of the 3x burst, (-66.4, 33.1) mm. Root B: guard 3's
low spoke, the root with the highest along-layer stress of the corner drop, (-34.3, -65.2) mm. Both stand clear of the
tray bosses, so no concentrated load lies inside the region. The region is the solid within R 7 mm of the root (axis
z, up to z 8), cut from the frame STEP with OpenCASCADE and driven on the cylinder and top cuts by the displacements of the
global result (*SUBMODEL, *BOUNDARY, SUBMODEL). Inside: the frame's own body force (burst) or its d'Alembert force
(corner); the spoke download and lip suction of the burst (under 0.04 N per guard) are left out.
"""
import os
import subprocess
import sys

import numpy as np

import fq_common as c
import post as P

R_SUB, Z_TOP = 7.0, 8.0        # region: cylinder about the root axis, z up to 8 (the roots end below z 6)
ROOTS = {"A": (-66.39, 33.08, 2), "B": (-34.27, -65.23, 3)}          # x, y of the root, motor index (1-based)
LEVELS = {"T1": (0.40, 0.8), "T2": (0.20, 0.7), "T3": (0.10, 0.6)}    # size within 1.5 mm of the root, elsewhere
GEO = """SetFactory("OpenCASCADE");
Merge "{step}";
Cylinder(1000) = {{{x}, {y}, -1, 0, 0, {ztop} + 1, {R}}};
BooleanIntersection{{ Volume{{1}}; Delete; }}{{ Volume{{1000}}; Delete; }}
Mesh.CharacteristicLengthMin = 0.02;
Mesh.CharacteristicLengthMax = {le};
Mesh.CharacteristicLengthFromCurvature = 0;
Mesh.CharacteristicLengthFromPoints = 0;
Mesh.CharacteristicLengthExtendFromBoundary = 0;
Mesh.Algorithm = 5;
Mesh.Algorithm3D = {alg3};
Mesh.MshFileVersion = 2.2;
General.NumThreads = 2;
Field[1] = Cylinder; Field[1].Radius = 1.5; Field[1].XCenter = {x}; Field[1].YCenter = {y}; Field[1].ZCenter = 4.0;
Field[1].XAxis = 0; Field[1].YAxis = 0; Field[1].ZAxis = 5.0; Field[1].VIn = {lr}; Field[1].VOut = 1e3;
Field[2] = Cylinder; Field[2].Radius = 3.0; Field[2].XCenter = {x}; Field[2].YCenter = {y}; Field[2].ZCenter = 4.0;
Field[2].XAxis = 0; Field[2].YAxis = 0; Field[2].ZAxis = 6.0; Field[2].VIn = {lm}; Field[2].VOut = 1e3;
Field[3] = MathEval; Field[3].F = "{le}";
Field[4] = Min; Field[4].FieldsList = {{1:3}};
Background Field = 4;
"""


def tag_of(level, root):
    return f"root{root}_{level}"


def mesh(level, root):
    lr, le = LEVELS[level]
    x, y, _ = ROOTS[root]
    tag = tag_of(level, root)
    msh = os.path.join(c.WORK, tag + ".msh")
    for alg in (10, 1):                                  # HXT, then Delaunay
        geo = os.path.join(c.WORK, tag + ".geo")
        open(geo, "w").write(GEO.format(step=c.FRAME_STEP, x=f"{x:.4f}", y=f"{y:.4f}", R=R_SUB, lr=lr, lm=min(3 * lr, le),
                                        le=le, alg3=alg, ztop=Z_TOP))
        if os.path.exists(msh):
            os.remove(msh)
        with open(os.path.join(c.WORK, tag + "_gmsh.log"), "w") as lg:
            rc = subprocess.call([c.GMSH, geo, "-3", "-o", msh, "-nt", "2"], stdout=lg, stderr=subprocess.STDOUT)
        if rc == 0 and os.path.exists(msh):
            xyz4, tet4 = c.read_msh_tets(msh)
            if len(tet4) > 100:
                break
    else:
        sys.exit("gmsh failed on " + tag)
    xyz, tet10, nc = c.tet4_to_tet10(xyz4, tet4)
    f6 = c.boundary_faces(tet10)
    q, el = c.mesh_quality(xyz, tet10)
    np.savez(os.path.join(c.WORK, f"mesh_{tag}.npz"), xyz=xyz, tet10=tet10, f6=f6, ncorner=nc, quality=q)
    c.write_mesh_inp(os.path.join(c.WORK, f"mesh_{tag}.inp"), xyz, tet10)
    info = {"mesh": tag, "size_root_mm": lr, "size_else_mm": le, "nodes": int(len(xyz)), "elements": int(len(tet10)),
            "volume_mm3": float(c.tet_volumes(xyz, tet10).sum()), "quality_min": float(q.min())}
    c.jdump(info, os.path.join(c.WORK, f"mesh_{tag}.json"))
    c.log(info)


def deck(sm, root, gtag, case):
    x, y, _ = ROOTS[root]
    rr = np.hypot(sm.xyz[:, 0] - x, sm.xyz[:, 1] - y)
    cut = np.where((rr > R_SUB - 0.02) | (sm.xyz[:, 2] > Z_TOP - 0.02))[0]
    dk = c.Deck(sm, f"mesh_{sm.tag}.inp")
    loads, extra = {}, ""
    if case == "burst":
        step, gfrd = 3, f"flight_{gtag}.frd"
        extra = f"*DLOAD\nEALL,GRAV,{3 * c.G:.4f},0.,0.,-1.\n"
    else:
        step, gfrd = 1, f"corner_eq_{gtag}.frd"
        meta = c.jload(f"corner_{gtag}_meta.json")
        Fp = c.jload(f"corner_{gtag}_energy.json")["F_peak_N"]
        a, al, cg = Fp * np.array(meta["a_mm_s2_per_N"]), Fp * np.array(meta["alpha_rad_s2_per_N"]), np.array(meta["cg_mm"])
        w = c.body_force_weights(sm.xyz, sm.tet10, sm.n) * c.RHO
        acc = a[None, :] + np.cross(al[None, :], sm.xyz - cg)
        for nn in np.where(np.abs(w) > 0)[0]:
            loads[int(nn) + 1] = -w[nn] * acc[nn]
    txt = dk.text() + c.nset("NCUT", cut + 1) + f"*SUBMODEL, TYPE=NODE, INPUT={gfrd}\nNCUT\n*STEP\n*STATIC\n"
    txt += f"*BOUNDARY, SUBMODEL, STEP={step}\nNCUT,1,3\n" + c.cload(loads) + extra
    txt += "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NCUT, TOTALS=ONLY\nRF\n*END STEP\n"
    return txt, {"case": case, "global": gfrd, "global_step": step, "cut_nodes": int(len(cut))}


def run(level, root, gtag, case):
    tag = tag_of(level, root)
    sm = c.Mesh(tag)
    job = f"{tag}_{case}_{gtag}"
    txt, meta = deck(sm, root, gtag, case)
    open(os.path.join(c.WORK, job + ".inp"), "w").write(txt)
    meta["solve_s"] = round(c.run_ccx(job), 1)
    c.jdump(meta, os.path.join(c.WORK, job + "_meta.json"))


def post(level, root, gtag, case):
    """Hot spot (0.1 mm3) and peak of the duct-wall root label inside r 5 of the root (clear of the cut)."""
    tag = tag_of(level, root)
    sm = c.Mesh(tag)
    job = f"{tag}_{case}_{gtag}"
    st = c.read_frd(os.path.join(c.WORK, job + ".frd"), sm.n)[0]
    m = P.measures(np.nan_to_num(st["STRESS"][:sm.n]))
    vol = c.node_volume(sm.xyz, sm.tet10, sm.n)
    lab = P.regions(sm)
    x, y, _ = ROOTS[root]
    rr = np.hypot(sm.xyz[:, 0] - x, sm.xyz[:, 1] - y)
    bad, nb = P.bad_nodes(sm)
    keep = (vol > 0) & (lab == "spoke root at duct wall") & (rr < 5.0)
    keep[bad] = False
    sel = np.where(keep)[0]
    out = {"case": case, "level": level, "root": root, "global": gtag, "nodes": int(sm.n), "excluded_sliver_elements": int(nb)}
    for key in ("inplane", "across", "shear", "von_mises"):
        v = m[key][sel]
        j = int(np.argmax(v))
        hv, jj = c.p_volume(v, vol[sel], P.V0)
        out[key] = {"peak_MPa": float(v[j]), "peak_at_mm": sm.xyz[sel[j]].round(2).tolist(), "hot_0p1mm3_MPa": float(hv),
                    "hot_at_mm": sm.xyz[sel[jj]].round(2).tolist()}
    c.jdump(out, os.path.join(c.WORK, f"post_{job}.json"))
    c.log(job, {k: (round(out[k]["hot_0p1mm3_MPa"], 3), round(out[k]["peak_MPa"], 3)) for k in ("inplane", "across", "von_mises")})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "mesh":
        mesh(a[1], a[2])
    elif a[0] == "run":
        run(a[1], a[2], a[3], a[4])
    else:
        post(a[1], a[2], a[3], a[4])
