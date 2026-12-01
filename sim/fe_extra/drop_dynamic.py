"""Dynamic drop: contact phase on the modes of the held aircraft, then free flight on the free-free modes.

    python3 drop_dynamic.py M_flat M_g1t10 M_corner M_nose      (after modal_store.py for these and for M_free)

1 Contact. While the contact patch stays on the rigid floor it is held along the floor normal (frictionless). With the
  mass-normalised modes phi_i of the held aircraft: q_i(t) = G_i V sin(w_i t) / w_i, G_i = phi_i' M d, d the unit
  direction of travel; modes under 1 Hz (rigid motion about the contact) move as q = G V t. Floor force
  R(t) = V sum G_i^2 w_i sin(w_i t); the contact ends at its first zero (the aircraft leaves the floor).
2 Free flight. The displacement and velocity at that instant are projected on the free-free modes of the same aircraft
  (M_free): q_j = phi_j' M u. Each mode then rings down with damping ratio ZETA. The motor pods, hung on their spokes,
  keep swinging after the frame has stopped; this phase catches that.
M: consistent mass of the straight-sided C3D10 elements (rho V / 420 times 6, 1, -4, -6, 32, 16, 8; rows sum to the
nodal shape-function integrals -V/20 and V/5) plus the lumped masses of the deck. The check phi' M phi = 1 for every
mode tests both this matrix and the rebuilt extra nodes.

Stress: hot-spot values (hotspot.py) over the whole history at the candidate nodes. Results per 1 m/s (linear).
Writes work/drop_dyn_<case>.json and work/drop_dyn_<case>_hist.npz.
"""
import math
import os
import sys

import numpy as np
import scipy.sparse as sp

import hotspot as hs
import xcommon as x

c, fc = x.c, x.fc
ZETA = 0.02            # modal damping in free flight (est; printed PLA and the foam pads)
# modes of the held aircraft below these frequencies turn the aircraft about its contact patch: a floor contact is a
# line or a point and does not resist that turn, so they move as rigid-body modes and carry no stress
RIGID_BELOW_HZ = {"M_flat": 1.0, "M_g1t10": 25.0, "M_corner": 25.0, "M_nose": 25.0}
T_FREE = 0.012         # s of free flight followed
N_CAND = 40000
N_T1, N_T2 = 600, 1200


def mass_pattern():
    E = c.EDGES
    C = np.zeros((10, 10))
    for a in range(4):
        for b in range(4):
            C[a, b] = 6.0 if a == b else 1.0
    for m, (p, q) in enumerate(E):
        for a in range(4):
            v = -4.0 if a in (p, q) else -6.0
            C[a, 4 + m] = C[4 + m, a] = v
        for n, (r, s) in enumerate(E):
            if m == n:
                C[4 + m, 4 + n] = 32.0
            elif len({p, q} & {r, s}) == 1:
                C[4 + m, 4 + n] = 16.0
            else:
                C[4 + m, 4 + n] = 8.0
    assert abs(C.sum() - 420.0) < 1e-9
    return C / 420.0


def mass_matrix(fr, lumped_mesh):
    """Scalar consistent mass (tonne) of the mesh, one direction; lumped masses on mesh nodes on the diagonal."""
    C = mass_pattern()
    V = c.tet_volumes(fr.xyz, fr.tet10) * c.RHO
    T = fr.tet10
    rows = np.repeat(T, 10, axis=1).ravel()
    cols = np.tile(T, (1, 10)).ravel()
    vals = (V[:, None] * C.ravel()[None, :]).ravel()
    M = sp.coo_matrix((vals, (rows, cols)), shape=(fr.n, fr.n)).tocsr()
    if lumped_mesh:
        ids = np.array([a for a, _ in lumped_mesh]) - 1
        ms = np.array([b for _, b in lumped_mesh])
        M = M + sp.coo_matrix((ms, (ids, ids)), shape=(fr.n, fr.n)).tocsr()
    return M


class MassOp:
    """y = M u for displacement fields on the mesh nodes plus the carried (extra) mass nodes."""

    def __init__(self, fr, meta):
        self.n = fr.n
        lump = [(int(a), float(b)) for a, b in meta["lumped"]]
        self.Ms = mass_matrix(fr, [(a, b) for a, b in lump if a <= fr.n])
        self.extra = np.array([a for a, b in lump if a > fr.n], dtype=int)
        self.extra_m = np.array([b for a, b in lump if a > fr.n])

    def inner(self, A, B):
        """a' M b for fields A, B of shape (n_all, 3) (only mesh nodes and carried nodes carry mass)."""
        s = 0.0
        for k in range(3):
            s += float(A[:self.n, k] @ (self.Ms @ B[:self.n, k]))
        if len(self.extra):
            s += float((self.extra_m[:, None] * A[self.extra - 1] * B[self.extra - 1]).sum())
        return s

    def times(self, B):
        out = np.zeros_like(B)
        for k in range(3):
            out[:self.n, k] = self.Ms @ B[:self.n, k]
        if len(self.extra):
            out[self.extra - 1] = self.extra_m[:, None] * B[self.extra - 1]
        return out


def load_modes(case):
    d = np.load(os.path.join(x.WORK, f"{case}_modes.npz"))
    return d["fq"], d["U"], d["S"]


def run_case(fr, F, case, free):
    meta = x.jload(f"{case}_meta.json")
    mo = MassOp(fr, meta)
    fq, Uh, Sh = load_modes(case)
    fqf, Uf, Sf = free
    n_all = max(Uh.shape[1], Uf.shape[1])
    d = -np.array(meta["floor_normal"])
    om = 2 * math.pi * fq
    # normalisation check and participation
    MU = []
    norm = np.zeros(len(fq))
    G = np.zeros(len(fq))
    dfield = np.zeros((Uh.shape[1], 3))
    dfield[:] = d
    held = np.array(meta["held_nodes"], dtype=int) - 1
    for i in range(len(fq)):
        u = Uh[i].astype(np.float64)
        mu = mo.times(u)
        norm[i] = float((mu * u).sum())
        G[i] = float((mu * dfield).sum())
        MU.append(mu)
    el = fq > RIGID_BELOW_HZ.get(case, 1.0)
    Ge, oe = G[el], om[el]
    V = 1000.0
    t = np.linspace(0.0, 4.0 * math.pi / oe.min(), 40000)
    R = V * (Ge ** 2 * oe) @ np.sin(np.outer(oe, t))
    neg = np.where(R[1:] <= 0.0)[0]
    t_sep = float(t[neg[0] + 1]) if len(neg) else float(t[-1])
    # state at separation
    q = np.where(el, G * V * np.sin(om * t_sep) / np.where(el, om, 1.0), G * V * t_sep)
    qd = np.where(el, G * V * np.cos(om * t_sep), G * V)
    # project on the free-free modes: q_f = phi_f' M u
    if Uh.shape[1] != Uf.shape[1]:
        raise SystemExit(f"{case}: extra nodes differ between the held and the free decks")
    MUa = np.stack(MU).reshape(len(fq), -1).astype(np.float32)
    Cfh = (Uf.reshape(len(fqf), -1) @ MUa.T).astype(np.float64)
    qf0, qfd0 = Cfh @ q, Cfh @ qd
    omf = 2 * math.pi * fqf
    elf = fqf > 1.0
    # energy and momentum checks
    E_held = 0.5 * float((qd ** 2).sum() + ((om * q) ** 2)[el].sum())
    E_free = 0.5 * float((qfd0 ** 2).sum() + ((omf * qf0) ** 2)[elf].sum())
    P_held = float((G * qd).sum())
    keep = F.exclusion(held)
    # candidates: largest envelope of either phase
    env = np.zeros(fr.n)
    amp_h = np.abs(G / np.where(el, om, np.inf))
    for i in np.where(el)[0]:
        mm = hs.measures(Sh[i])
        env += amp_h[i] * V * np.maximum.reduce([np.abs(mm[k]) for k in hs.COMPONENTS])
    amp_f = np.sqrt(qf0 ** 2 + (qfd0 / np.where(elf, omf, np.inf)) ** 2)
    for j in np.where(elf)[0]:
        mm = hs.measures(Sf[j])
        env += amp_f[j] * np.maximum.reduce([np.abs(mm[k]) for k in hs.COMPONENTS])
    env[~keep] = -1.0
    cand = np.argsort(-env)[:N_CAND]
    vol = F.vol[cand]
    Shc = Sh[:, cand, :][el].astype(np.float64)
    Sfc = Sf[:, cand, :][elf].astype(np.float64)
    hist = {k: [] for k in hs.COMPONENTS}
    times = []
    best = {k: (-1e30, -1, 0.0, "") for k in hs.COMPONENTS}
    v_alt = (0.03, 0.3, 1.0, 3.0)                     # mm3: sensitivity of the hot-spot volume
    best_alt = {(k, v): -1e30 for k in hs.COMPONENTS for v in v_alt}

    def visit(S, tt, phase):
        mm = hs.measures(S)
        times.append(tt)
        for k in hs.COMPONENTS:
            hv, jn = x.p_volume(mm[k], vol, hs.V0)
            hist[k].append(hv)
            if hv > best[k][0]:
                best[k] = (hv, int(cand[jn]), tt, phase)
            for v in v_alt:
                best_alt[(k, v)] = max(best_alt[(k, v)], x.p_volume(mm[k], vol, v)[0])

    for tt in np.linspace(0.0, t_sep, N_T1):
        qq = Ge * V * np.sin(oe * tt) / oe
        visit(np.einsum("m,mnc->nc", qq, Shc), tt, "contact")
    wd = omf[elf] * math.sqrt(1 - ZETA ** 2)
    a0, b0 = qf0[elf], (qfd0[elf] + ZETA * omf[elf] * qf0[elf]) / wd
    for tt in np.linspace(0.0, T_FREE, N_T2)[1:]:
        qq = np.exp(-ZETA * omf[elf] * tt) * (a0 * np.cos(wd * tt) + b0 * np.sin(wd * tt))
        visit(np.einsum("m,mnc->nc", qq, Sfc), t_sep + tt, "free flight")
    contact_best = {k: max(h for h, tt in zip(hist[k], times) if tt <= t_sep) for k in hs.COMPONENTS}
    res = {"case": case, "floor_normal": meta["floor_normal"], "V_mps": 1.0,
           "modal_mass_check_phiMphi": [float(norm.min()), float(norm.max())],
           "held_modes": int(len(fq)), "held_elastic_from_Hz": float(fq[el].min()), "held_to_Hz": float(fq.max()),
           "free_modes": int(len(fqf)), "free_to_Hz": float(fqf.max()), "zeta_free": ZETA,
           "mass_in_held_elastic_modes_g": float((Ge ** 2).sum() * 1e6), "mass_in_held_rigid_modes_g":
           float((G[~el] ** 2).sum() * 1e6), "contact_time_ms": t_sep * 1e3, "peak_floor_force_N_per_mps":
           float(R[t <= t_sep].max()), "impulse_over_mV": float((Ge ** 2 * (1 - np.cos(oe * t_sep))).sum() * V /
                                                                ((G ** 2).sum() * V)),
           "energy_held_at_sep_mJ": E_held * 1e-3, "energy_projected_free_mJ": E_free * 1e-3,
           "energy_initial_mJ": 0.5 * float((G ** 2).sum()) * V ** 2 * 1e-3,
           "momentum_held_at_sep": P_held, "hot_contact_phase_per_mps": contact_best,
           "hot_per_mps": {k: {"MPa": best[k][0], "node": best[k][1], "at_mm": fr.xyz[best[k][1]].round(2).tolist(),
                               "region": str(F.name[best[k][1]]), "arm": int(F.arm[best[k][1]]),
                               "t_ms": best[k][2] * 1e3, "phase": best[k][3]} for k in hs.COMPONENTS},
           "dominant_held_modes": [{"mode": int(i + 1), "Hz": float(fq[i]), "G2_g": float(G[i] ** 2 * 1e6)}
                                   for i in np.argsort(-(G ** 2))[:6]],
           "hot_per_mps_by_volume_mm3": {str(v): {k: best_alt[(k, v)] for k in hs.COMPONENTS} for v in v_alt}}
    x.jdump(res, f"drop_dyn_{case}.json")
    np.savez(os.path.join(x.WORK, f"drop_dyn_{case}_hist.npz"), t=np.array(times), t_sep=t_sep,
             el=el, G=G, om=om, V=V, elf=elf, omf=omf, a0=a0, b0=b0, wd=wd, zeta=ZETA,
             **{k: np.array(v) for k, v in hist.items()})
    x.log(case, "contact", round(t_sep * 1e3, 2), "ms; hot per m/s",
          {k: (round(best[k][0], 2), best[k][3][:4], round(best[k][2] * 1e3, 2)) for k in hs.COMPONENTS},
          "contact phase", {k: round(v, 2) for k, v in contact_best.items()},
          "phiMphi", np.round(res["modal_mass_check_phiMphi"], 4), "E", round(E_held * 1e-3, 3),
          round(E_free * 1e-3, 3), "of", round(res["energy_initial_mJ"], 3))
    return res


def main(argv):
    fr = fc.Frame(x.TAG)
    F = hs.Field(fr)
    free = load_modes("M_free")
    for case in argv:
        run_case(fr, F, case, free)


if __name__ == "__main__":
    main(sys.argv[1:])
