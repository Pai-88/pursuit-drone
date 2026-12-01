"""Modal truncation check: static unit loads (Fx, Fy at the blade plane of one rotor) on the free aircraft by inertia
relief in CalculiX, with exactly the model of modal_full (motors, payload on the bosses and cap), against the sum of the
saved elastic modes at 0 Hz. The difference is the stress the modes above 1554 Hz would add.

    FQ_VARIANT=r5 python3 -B fat_static_r5.py ROTOR        (1 to 4)
"""
import json, os, sys
import numpy as np
import fq_common as c
import cases as cs
import post
c.THREADS = 2
OUT = os.path.join(c.HERE, "work_fat_r5"); ir = int(sys.argv[1]) - 1
ms = c.Mesh("L3"); S = cs.surface_sets(ms)
dk = c.Deck(ms, os.path.join(c.WORK, "mesh_L3.inp")); refs = []; extra = {}
for i in range(4):
    mx, my, _ = c.MOTORS[i]; rx = (mx, my, c.T_HUB)
    ref, rot = dk.rigid(ms.nodes_of(S[f"hub_top{i}"]), rx); refs.append((ref, rot, rx))
    for (p, m), nid in zip(c.motor_points(i), dk.carried(ref, rot, rx, c.motor_points(i))):
        extra[nid] = (np.asarray(p, float), m)
m_p, cg_p, I_p = c.payload_props()
ref, rot = dk.rigid(np.concatenate([ms.nodes_of(S[f"boss{k}"]) for k in range(4)]), cg_p)
pts = c.six_points(m_p * 1e-6, cg_p, I_p * 1e-6)
for (p, m), nid in zip(pts, dk.carried(ref, rot, cg_p, pts)):
    extra[nid] = (np.asarray(p, float), m)
parts, M, cg, I = cs.aircraft_mass_model(ms, S)
dk.mass = []                                        # static step: the masses enter as forces
mx, my, _ = c.MOTORS[ir]; pb = np.array([mx, my, c.Z_PROP])
ref, rot, rx = refs[ir]; nb = dk.node(pb); dk.parts.append(c.rigid_rows(nb, pb, ref, rot, rx))
txt = ""; meta = {}
for d, F in (("x", np.array([1.0, 0, 0])), ("y", np.array([0, 1.0, 0]))):
    a = F / M; al = np.linalg.solve(I, np.cross(pb - cg, F)); L = {nb: F.copy()}
    _, X, wf = parts["frame"]; ff = -wf[:, None] * (a + np.cross(al, X - cg))
    for n in np.where(np.abs(wf) > 0)[0]:
        L[int(n) + 1] = L.get(int(n) + 1, 0) + ff[n]
    for n, x, m in zip(*parts["cap"]):
        L[int(n) + 1] = L.get(int(n) + 1, 0) - m * (a + np.cross(al, x - cg))
    for nid, (p, m) in extra.items():
        L[nid] = L.get(nid, 0) - m * (a + np.cross(al, p - cg))
    meta[d] = {"sum": sum(L.values()).tolist()}
    txt += "*STEP\n*STATIC\n*CLOAD, OP=NEW\n" + c.cload(L).split("\n", 1)[1] + "*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT, NSET=NSUP, TOTALS=ONLY\nRF\n*END STEP\n"
bed = np.where(np.abs(ms.xyz[:ms.n, 2]) < 1e-6)[0]
near = lambda p: int(bed[np.argmin(np.linalg.norm(ms.xyz[bed, :2] - np.asarray(p), axis=1))]) + 1
sup = [(near((-10, -12)), (1, 2, 3)), (near((-10, 12)), (1, 3)), (near((-40, 0)), (3,))]
job = f"static_unb{ir + 1}"
open(os.path.join(OUT, job + ".inp"), "w").write(dk.text() + c.nset("NSUP", [s[0] for s in sup]) + "*BOUNDARY\n" + "".join(f"{n},{k},{k}\n" for n, ds in sup for k in ds) + txt)
print(meta, flush=True)
c.run_ccx(job, cwd=OUT)
st = c.read_frd(os.path.join(OUT, job + ".frd"), ms.n)
D = np.load(os.path.join(OUT, "modes_r5.npz")); fq, corner = D["fq"], D["corner"]; el = fq > 1
q = np.load(os.path.join(c.WORK, "mesh_L3.npz"))["quality"]; minq = np.full(ms.n, 9.0)
for k in range(4):
    np.minimum.at(minq, ms.tet10[:, k], q)
lab = post.regions(ms)[corner]; vol = c.node_volume(ms.xyz, ms.tet10, ms.n)[corner]; ok = minq[corner] >= 0.1
H = c.Z_PROP - c.T_HUB; out = {}
for k, F in enumerate((np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))):
    g = D["t_ref"][:, ir] @ F + D["rot"][:, ir] @ np.cross([0, 0, H], F)
    Sm = np.tensordot(g[el] / (2 * np.pi * fq[el]) ** 2, D["S"][el], axes=(0, 0)); St = st[k]["STRESS"][corner]
    for r in sorted(set(lab)):
        s = ok & (lab == r); f = lambda X: [c.p_volume(X, vol[s], 0.1)[0]][0]
        ip = lambda X: np.maximum(np.abs(c.inplane_principal(X)), np.abs(c.inplane_min(X)))
        out[f"{'xy'[k]} {r}"] = {"static": [float(f(ip(St[s]))), float(f(np.abs(St[s][:, 2]))), float(f(c.across_shear(St[s])))],
                                 "modal": [float(f(ip(Sm[s]))), float(f(np.abs(Sm[s][:, 2]))), float(f(c.across_shear(Sm[s])))],
                                 "residual": [float(f(ip((St - Sm)[s]))), float(f(np.abs((St - Sm)[s][:, 2]))), float(f(c.across_shear((St - Sm)[s])))]}
out["load_sums"] = meta
json.dump(out, open(os.path.join(OUT, f"truncation_rotor{ir + 1}.json"), "w"), indent=1)
for k, v in out.items(): print(k, v)
