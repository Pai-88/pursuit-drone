"""Nodal stress of the 76 saved r5 flight-set modes (modal_full_L3.frd holds displacements only; nothing is re-solved).

    FQ_VARIANT=r5 python3 -B fat_stress_r5.py

Stress at the four corners of every straight-sided C3D10 from its ten nodal displacements, isotropic E 3000 MPa, nu 0.35
(linear strain, so the corner value equals CalculiX's extrapolation of its four integration points), then the plain
average over the elements at a node, as CalculiX writes it. Checks: the same recovery on flight_L3.frd step 1 against the
stress CalculiX stored there; rigid-body modes against the aircraft mass.
Writes work_fat_r5/modes_r5.npz (float32: fq, S (modes, corner nodes, 6), corner ids, hub motion) and check.json.
"""
import json, os, sys, time
import numpy as np
import fq_common as c
import cases as cs

OUT = os.path.join(c.HERE, "work_fat_r5")
MIDS = {4: (0, 1), 5: (1, 2), 6: (0, 2), 7: (0, 3), 8: (1, 3), 9: (2, 3)}
LAM = c.E_MPA * c.NU / ((1 + c.NU) * (1 - 2 * c.NU)); MU = c.E_MPA / (2 * (1 + c.NU))


class Recover:
    def __init__(self, ms):
        x = ms.xyz[ms.tet10[:, :4]]
        A = np.concatenate([np.ones((len(x), 4, 1)), x], axis=2)            # rows [1 x y z] per corner
        self.G = np.linalg.inv(A)[:, 1:, :].transpose(0, 2, 1)               # grad L_i (nel, 4, 3)
        self.t, self.n = ms.tet10, ms.n
        self.cnt = np.bincount(ms.tet10[:, :4].ravel(), minlength=ms.n)

    def __call__(self, U):
        G, t = self.G, self.t
        Ue = U[t]                                                           # nel, 10, 3
        S = np.zeros((self.n, 6))
        for k in range(4):
            H = np.zeros((len(t), 3, 3))                                    # du_i/dx_j
            for a in range(4):
                H += (3.0 if a == k else -1.0) * Ue[:, a, :, None] * G[:, a, None, :]
            for q, (i, j) in MIDS.items():
                if k in (i, j):
                    o = j if i == k else i
                    H += 4.0 * Ue[:, q, :, None] * G[:, o, None, :]
            e = 0.5 * (H + H.transpose(0, 2, 1)); tr = np.trace(e, axis1=1, axis2=2)
            s = np.c_[LAM * tr + 2 * MU * e[:, 0, 0], LAM * tr + 2 * MU * e[:, 1, 1], LAM * tr + 2 * MU * e[:, 2, 2],
                      2 * MU * e[:, 0, 1], 2 * MU * e[:, 1, 2], 2 * MU * e[:, 0, 2]]
            for m in range(6):
                S[:, m] += np.bincount(t[:, k], weights=s[:, m], minlength=self.n)
        return S / np.maximum(self.cnt, 1)[:, None]


def main():
    ms = c.Mesh("L3"); sets = cs.surface_sets(ms); R = Recover(ms)
    corner = np.where(R.cnt > 0)[0]
    q = np.load(os.path.join(c.WORK, "mesh_L3.npz"))["quality"]
    bad = np.zeros(ms.n, bool); bad[np.unique(ms.tet10[q < 0.01])] = True
    chk = {}
    st = c.read_frd(os.path.join(c.WORK, "flight_L3.frd"), ms.n, only={0})[0]
    S1 = R(np.nan_to_num(st["DISP"])); ok = corner[~bad[corner]]
    d = S1[ok] - st["STRESS"][ok]
    vm0, vm1 = c.von_mises(st["STRESS"][ok]), c.von_mises(S1[ok]); top = np.argsort(-vm0)[:2000]
    chk["flight_step1"] = {"max_abs_component_diff_MPa": float(np.abs(d).max()), "rms_diff_MPa": float(np.sqrt((d ** 2).mean())),
                           "vm_top2000_rel_diff_max": float((np.abs(vm1 - vm0) / vm0)[top].max()), "vm_top2000_rel_diff_med": float(np.median((np.abs(vm1 - vm0) / vm0)[top]))}
    print(chk, flush=True)
    S_hover = st["STRESS"][corner].astype(np.float32)
    fq = c.read_dat_eigen(os.path.join(c.WORK, "modal_full_L3.dat"))[0]
    import mmap
    t0 = time.time()
    steps = c.read_frd(os.path.join(c.WORK, "modal_full_L3.frd"), ms.n, want=("DISP",))
    print("read", len(steps), time.time() - t0, flush=True)
    nm = len(steps); S = np.zeros((nm, len(corner), 6), np.float32); t_ref = np.zeros((nm, 4, 3)); rot = np.zeros((nm, 4, 3)); resid = []
    for k in range(nm):
        U = np.nan_to_num(steps[k]["DISP"]); steps[k] = None
        if fq[k] > 1.0:
            S[k] = R(U)[corner]
        for i, (mx, my, _) in enumerate(c.MOTORS):
            hub = ms.nodes_of(sets[f"hub_top{i}"])
            from post import rigid_fit
            t, phi, xc = rigid_fit(ms.xyz[hub], U[hub])
            p = np.array([mx, my, c.T_HUB]); t_ref[k, i] = t + np.cross(phi, p - xc); rot[k, i] = phi
            fit = t[None] + np.cross(phi[None], ms.xyz[hub] - xc)
            resid.append(float(np.abs(fit - U[hub]).max() / np.abs(U[hub]).max()))
        if k % 10 == 0:
            print("mode", k + 1, round(fq[k], 1), round(time.time() - t0), flush=True)
    # rigid modes: the translation part gives 1/M at the centre of mass: minimise over points is the CG; use hub fits
    A = np.zeros((6, 6))
    X0 = np.array([c.MOTORS[0][0], c.MOTORS[0][1], c.T_HUB])
    P = np.hstack([t_ref[:6, 0], rot[:6, 0]])                                # (6 modes, 6)
    Minv = P.T @ P                                                           # inverse mobility at the hub point
    Mm = np.linalg.inv(Minv)
    chk["mass_from_rigid_modes_g"] = (np.diag(Mm)[:3] * 1e6).tolist()
    chk["hub_rigid_fit_max_rel_residual"] = max(resid); chk["modes"] = nm; chk["top_Hz"] = float(fq[-1])
    from scipy.sparse import coo_matrix
    np.savez(os.path.join(OUT, "modes_r5.npz"), fq=fq, S=S, corner=corner, keep=~bad[corner], S_hover=S_hover, t_ref=t_ref, rot=rot)
    json.dump(chk, open(os.path.join(OUT, "check.json"), "w"), indent=1); print(chk)


main()
