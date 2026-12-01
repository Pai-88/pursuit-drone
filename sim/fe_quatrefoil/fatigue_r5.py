"""Unbalance response and fatigue of the r5 frame by modal superposition on the 76 saved flight-set modes.

    FQ_VARIANT=r5 python3 -B fatigue_r5.py            (after fat_stress_r5.py)

Method and constants of sim/fe_extra/fatigue.py (imported, not copied: S-N design curve, Goodman, rotating mass 1.8 g,
F = m G w, e w = G). Different here: all four rotors; every frame region, not two zones; amplitudes in closed form per
plane (checked against fatigue.cycle_states and fatigue.harmonic); speed band 511 to 616 Hz.
E sweep: the response stress per newton at f with modulus E equals that of E0 at f / sqrt(E / E0) (modal stress and
w^2 both scale with E, the masses do not), so one frequency axis at E0 = 3000 MPa serves every E.
Four rotors: worst single rotor, and the sum of the four amplitudes (equal speeds, worst phase; the peak of a beat).
Nodes of elements of shape quality under 0.1 are left out (displacement print digits; nearly all lip and cap-seat slivers).
Writes work_fat_r5/fatigue_r5.json and work_fat_r5/worst.npz.
"""
import json, math, os, sys, time
import numpy as np
import fq_common as c
import post
sys.path.insert(0, os.path.join(c.REPO, "sim", "fe_extra"))
import types
# fatigue.py imports frame B's fe_common, which stops on a params.json / checks.json mismatch of that frame; its
# functions used here need none of it, so the two modules are stubbed
_x = types.ModuleType("xcommon"); _x.c = types.SimpleNamespace(Z_PROP=c.Z_PROP, T=c.T_HUB); _x.fc = None
sys.modules["xcommon"] = _x; sys.modules["hotspot"] = types.ModuleType("hotspot")
import fatigue as ft

OUT = os.path.join(c.HERE, "work_fat_r5")
BAND = (511.0, 616.0)
HOVER = 36940 / 60.0
E_LIST = (2160.0, 2400.0, 2680.0, 3000.0, 3250.0, 3500.0)
ZETA = (0.008, 0.012, 0.02)
GRADES = ft.G_GRADES
V0 = 0.1
OUTER = os.environ.get("FAT_OUTER", "") != ""      # FAT_OUTER=7.6: leave out hub nodes nearer than that to a motor axis
R_CLEAR = float(os.environ.get("FAT_OUTER", 0) or 0)
SUF = f"_r{R_CLEAR:.2f}" if OUTER else ""
H = c.Z_PROP - c.T_HUB
UTS_LOW = {"inplane": c.STRENGTH["inplane"]["low"], "across": c.STRENGTH["across"]["low"], "shear": c.STRENGTH["across"]["low"]}
UTS_CEN = {"inplane": c.STRENGTH["inplane"]["central"], "across": c.STRENGTH["across"]["central"], "shear": c.STRENGTH["across"]["central"]}
FLIGHT_S = 18.1 * 60.0                           # sim/cells/RESULTS_final_build.md, 4.20 V charge, the upper case
COMPS = ("inplane", "across", "shear")
DIRS = np.linspace(0.0, math.pi, 12, endpoint=False)
PN = np.c_[np.cos(DIRS) ** 2, np.sin(DIRS) ** 2, 2 * np.cos(DIRS) * np.sin(DIRS)]     # sxx syy sxy -> plane normal


def amps(Sh):
    """(n, 6) complex -> in-plane (n, 12), across (n,), shear (n,) amplitudes."""
    ip = np.abs(Sh[:, [0, 1, 3]] @ PN.T)
    a, b = Sh[:, 4], Sh[:, 5]
    sh = np.sqrt(0.5 * (np.abs(a) ** 2 + np.abs(b) ** 2 + np.abs(a * a + b * b)))
    return ip, np.abs(Sh[:, 2]), sh


def hot(v, vol):
    return c.p_volume(v, vol, V0)


def main():
    t0 = time.time()
    ms = c.Mesh("L3"); d = np.load(os.path.join(OUT, "modes_r5.npz"))
    fq, corner = d["fq"], d["corner"]
    q = np.load(os.path.join(c.WORK, "mesh_L3.npz"))["quality"]
    minq = np.full(ms.n, 9.0)
    for k in range(4):
        np.minimum.at(minq, ms.tet10[:, k], q)
    ok = minq[corner] >= 0.1
    if OUTER:                                       # clear of the rigid motor base: its edge at r 6.75 is a model corner
        x = ms.xyz[corner]
        rm = np.min([np.hypot(x[:, 0] - a, x[:, 1] - b) for a, b, _ in c.MOTORS], axis=0)
        ok &= ~((rm < R_CLEAR) & (x[:, 2] < 3.0))
    use = np.where(ok)[0]
    nodes = corner[use]; S = d["S"][:, use, :]; Sm = d["S_hover"][use].astype(float)
    vol = c.node_volume(ms.xyz, ms.tet10, ms.n)[nodes]; lab = post.regions(ms)[nodes]; mot = post.motor_of(ms)[nodes]
    el = fq > 1.0; w = 2 * np.pi * fq
    tref, rot = d["t_ref"], d["rot"]
    Fh = [np.array([1.0, -1j * s, 0.0]) for s in c.SPIN]
    Mh = [np.cross(np.array([0.0, 0.0, H]), F) for F in Fh]
    gen = [tref[:, i, :] @ Fh[i] + rot[:, i, :] @ Mh[i] for i in range(4)]     # modal force per N, complex
    SS = S[el].reshape(el.sum(), -1).astype(np.float32)

    def resp(i, f, z, sel=None, modes=None, M=None):
        om = 2 * np.pi * f
        qq = gen[i][el] / (w[el] ** 2 - om ** 2 + 2j * z * w[el] * om)
        if modes is not None:
            qq = np.where(np.arange(len(fq))[el] < modes, qq, 0)
        A = SS if M is None else M
        x = qq.real.astype(np.float32) @ A + 1j * (qq.imag.astype(np.float32) @ A)
        return x.reshape(-1, 6)

    res = {"inputs": {"band_Hz": BAND, "hover_1P_Hz": HOVER, "E": E_LIST, "zeta": ZETA, "G": GRADES, "m_rot_kg": ft.M_ROT, "H_mm": H,
                      "UTS_low": UTS_LOW, "UTS_central": UTS_CEN, "SN": {"N": ft.SN_REF_N, "k": ft.SN_K, "ratio": ft.SN_R}, "flight_s": FLIGHT_S,
                      "modes": int(len(fq)), "top_Hz": float(fq[-1]), "nodes_used": int(len(nodes)), "corner_nodes": int(len(corner))}}
    # ---- check against fatigue.py's own functions on 400 nodes
    sel = np.argsort(-np.abs(S).max((0, 2)))[:400]
    a = ft.harmonic(S[:, sel, :].astype(float), fq, tref[:, 1], rot[:, 1], 548.0, Fh[1], Mh[1], 0.012)
    b = resp(1, 548.0, 0.012)[sel]
    st = ft.cycle_states(np.zeros((400, 6)), a); ip, ac, sh = amps(a)
    res["check_vs_fatigue_py"] = {"harmonic_rel": float(np.abs(a - b).max() / np.abs(a).max()),
                                  "inplane_rel": float(np.abs(st["inplane"][1].max(1) - ip.max(1)).max() / ip.max()),
                                  "across_rel": float(np.abs(st["across"][1][:, 0] - ac).max() / ac.max()), "shear_rel": float(np.abs(st["shear"][1][:, 0] - sh).max() / sh.max())}
    print(res["check_vs_fatigue_py"], flush=True)
    # ---- frequency axis at E0: every (f, E) pair
    lo = BAND[0] / math.sqrt(max(E_LIST) / c.E_MPA); hi = BAND[1] / math.sqrt(min(E_LIST) / c.E_MPA)
    ax = np.arange(math.floor(lo) - 1, math.ceil(hi) + 1.01, 0.5)
    regs = sorted(set(lab))
    # ---- prefilter: nodes over 30 % of their region's largest amplitude anywhere on a 2 Hz axis, zeta 0.008
    mx = np.zeros((len(nodes), 3), np.float32)
    for f in ax[::4]:
        tot = np.zeros((len(nodes), 3), np.float32)
        for i in range(4):
            ip, ac, sh = amps(resp(i, f, ZETA[0])); tot += np.c_[ip.max(1), ac, sh].astype(np.float32)
        np.maximum(mx, tot, out=mx)
    keep = np.zeros(len(nodes), bool)
    for r in regs:
        m = lab == r
        for k in range(3):
            o = np.where(m)[0]; hv, _ = hot(mx[o, k], vol[o]); keep[o[mx[o, k] > 0.3 * hv]] = True
    P = np.where(keep)[0]; print("prefilter", len(P), "of", len(nodes), round(time.time() - t0), flush=True)
    Mf = S[el][:, P, :].reshape(el.sum(), -1).astype(np.float32); Smp = Sm[P]; vp = vol[P]; lp = lab[P]; xp = ms.xyz[nodes[P]]
    mean_ip = np.maximum(Smp[:, [0, 1, 3]] @ PN.T, 0); mean_ac = np.maximum(Smp[:, 2], 0); mean_sh = np.hypot(Smp[:, 4], Smp[:, 5])
    R = {r: np.where(lp == r)[0] for r in regs}
    # ---- axis sweep: amplitude per newton (no mean) and, per newton, stored per rotor for the Goodman step
    nA, nP = len(ax), len(P)
    tab = {}                                        # (zeta, mode) -> dict comp -> (nA, nregs) hot-spot MPa per N
    store = {}
    for z in ZETA:
        I = np.zeros((nA, 5, nP, 3), np.float32)      # rotor 1..4, sum; per-node worst-plane Goodman kernel: amp / (1 - mean/UTS)
        for ia, f in enumerate(ax):
            Sip = 0; Sac = 0; Ssh = 0
            for i in range(4):
                ip, ac, sh = amps(resp(i, f, z, M=Mf))
                g = ip / (1 - mean_ip / UTS_LOW["inplane"])
                I[ia, i] = np.c_[g.max(1), ac / (1 - mean_ac / UTS_LOW["across"]), sh / (1 - mean_sh / UTS_LOW["shear"])]
                Sip = Sip + ip; Sac = Sac + ac; Ssh = Ssh + sh
            I[ia, 4] = np.c_[(Sip / (1 - mean_ip / UTS_LOW["inplane"])).max(1), Sac / (1 - mean_ac / UTS_LOW["across"]), Ssh / (1 - mean_sh / UTS_LOW["shear"])]
        store[z] = I
        print("zeta", z, round(time.time() - t0), flush=True)
    # ---- hot-spot Goodman amplitude per newton of unbalance, per region
    HOT = {z: np.zeros((nA, 5, len(regs), 3), np.float32) for z in ZETA}
    for z in ZETA:
        for ia in range(nA):
            for k in range(5):
                for ir, r in enumerate(regs):
                    for m in range(3):
                        HOT[z][ia, k, ir, m] = hot(store[z][ia, k][R[r], m], vp[R[r]])[0]
    np.savez(os.path.join(OUT, f"hot_per_N{SUF}.npz"), ax=ax, regs=np.array(regs), **{f"z{int(z * 1000):03d}": HOT[z] for z in ZETA})
    # ---- table: E, zeta, G -> worst utilisation in the band
    F = lambda G, f: ft.M_ROT * G * 1e-3 * 2 * np.pi * f
    ref = np.array([ft.SN_R["design"] * UTS_LOW[k] for k in COMPS])              # MPa at 2e6 cycles
    N1000 = 1000 * FLIGHT_S * HOVER
    fac = (ft.SN_REF_N / N1000) ** (1 / ft.SN_K)
    res["allowance"] = {"design_2e6_MPa": dict(zip(COMPS, ref.tolist())), "cycles_1000_flights": N1000, "factor_1000_flights": fac,
                        "design_1000_flights_MPa": dict(zip(COMPS, (ref * fac).tolist()))}
    rows = []
    for z in ZETA:
        for E in E_LIST:
            se = math.sqrt(E / c.E_MPA); f = np.arange(BAND[0], BAND[1] + 0.26, 0.5)
            for who, idx in (("single", (0, 1, 2, 3)), ("sum4", (4,))):
                h = np.max([np.stack([[np.interp(f / se, ax, HOT[z][:, k, ir, m]) for m in range(3)] for ir in range(len(regs))]) for k in idx], axis=0)   # regs, comps, f
                for G in GRADES:
                    s = h * F(G, f)
                    u = s / ref[None, :, None]
                    ir, m, jf = np.unravel_index(u.argmax(), u.shape)
                    rows.append({"zeta": z, "E": E, "who": who, "G": G, "F_N_at_worst": float(F(G, f[jf])), "seq_MPa": float(s[ir, m, jf]), "comp": COMPS[m],
                                 "region": regs[ir], "f_Hz": float(f[jf]), "rpm": float(60 * f[jf]), "util_2e6": float(u[ir, m, jf]), "util_1000fl": float(u[ir, m, jf] / fac),
                                 "util_at_hover_1P": float(u[:, :, np.argmin(abs(f - HOVER))].max()),
                                 "share_of_band_over_2e6": float((u.max((0, 1)) > 1).mean()), "N_worst_dwell": float(ft.SN_REF_N / u[ir, m, jf] ** ft.SN_K),
                                 "minutes_worst_dwell": float(ft.SN_REF_N / u[ir, m, jf] ** ft.SN_K / f[jf] / 60),
                                 "flights_band_average": float(1 / np.mean((u ** ft.SN_K / ft.SN_REF_N).max((0, 1)) * f * FLIGHT_S)),
                                 "util_static_SF": float(s[ir, m, jf] / UTS_LOW[COMPS[m]])})
    res["rows"] = rows
    # ---- which node and mode at the worst (E sweep, zeta 0.008, G 16)
    best = max((r for r in rows if r["G"] == 16.0 and r["zeta"] == 0.008 and r["who"] == "single"), key=lambda r: r["util_2e6"])
    fa = best["f_Hz"] / math.sqrt(best["E"] / c.E_MPA); ia = int(np.argmin(abs(ax - fa))); m = COMPS.index(best["comp"]); rr = R[best["region"]]
    k = int(np.argmax([hot(store[0.008][ia, kk][rr, m], vp[rr])[0] for kk in range(4)]))
    hv, j = hot(store[0.008][ia, k][rr, m], vp[rr]); jp = rr[j]
    om = 2 * np.pi * ax[ia]; qq = np.abs(gen[k][el] / (w[el] ** 2 - om ** 2 + 2j * 0.008 * w[el] * om)); mi = np.arange(len(fq))[el]
    con = np.abs(S[el][:, P[jp], :]).max(1) * qq; o = np.argsort(-con)[:5]
    res["worst_G16_z008_single"] = dict(best, rotor=k + 1, at_mm=xp[jp].round(2).tolist(), axis_Hz_at_E0=float(ax[ia]), peak_node_MPa_per_N=float(store[0.008][ia, k][rr, m].max()), hot_MPa_per_N=float(hv),
                                        modes=[{"mode": int(mi[x] + 1), "Hz": float(fq[mi[x]]), "stress_share": float(con[x] / con.sum())} for x in o],
                                        mean_stress_hover_MPa=Smp[jp].tolist())
    # ---- governing component and region table at E0, zeta 0.008, G 16, single rotor, worst f in the band
    ft_ = np.arange(BAND[0], BAND[1] + 0.26, 0.5); T = {}
    for ir, r in enumerate(regs):
        for mm in range(3):
            hb = np.max([np.interp(ft_, ax, HOT[0.008][:, kk, ir, mm]) for kk in range(4)], axis=0) * F(16.0, ft_); jb = int(hb.argmax())
            T[f"{r} / {COMPS[mm]}"] = [float(hb[jb]), float(ft_[jb]), float(hb[jb] / ref[mm])]
    res["table_E0_z008_G16_single_MPa_Hz_util"] = T
    # ---- hub motion: rotating-force response of the blade plane point, mm, G 16, zeta 0.008 and 0.02, E0
    hm = {}
    for z in (0.008, 0.02):
        b_ = 0
        for kk in range(4):
            for f in ft_:
                qq2 = gen[kk][el] / (w[el] ** 2 - (2 * np.pi * f) ** 2 + 2j * z * w[el] * 2 * np.pi * f)
                u = (tref[el][:, kk] + np.cross(rot[el][:, kk], [0, 0, H])).T @ qq2 * F(16.0, f)
                b_ = max(b_, float(np.linalg.norm(np.abs(u))))
        hm[str(z)] = b_
    res["blade_plane_amplitude_mm_G16_E0"] = hm
    # ---- modal truncation at that point: partial sums
    tr = {}
    for nm in (40, 50, 60, 70, 76):
        x = amps(resp(k, ax[ia], 0.008, modes=nm, M=Mf)); v = np.c_[x[0].max(1), x[1], x[2]]; tr[nm] = float(hot(v[rr, m], vp[rr])[0])
    res["truncation_hot_MPa_per_N"] = tr
    full = amps(resp(k, ax[ia], 0.008)); fullv = np.c_[full[0].max(1), full[1], full[2]]
    np.savez(os.path.join(OUT, f"worst{SUF}.npz"), nodes=nodes, amp_per_N=fullv, rotor=k, f=ax[ia], F=F(16.0, best["f_Hz"]))
    # ---- extended: speeds above the hover band, 616 to 1067 Hz (sqrt 3), E0 only, zeta 0.008, single rotor
    ext = []
    for f in np.arange(616, 1068, 2.0):
        g = 0
        for i in range(4):
            ip, ac, sh = amps(resp(i, f, 0.008, M=Mf)); v = np.c_[ip.max(1), ac, sh]
            for r in regs:
                for mm in range(3):
                    g = max(g, hot(v[R[r], mm], vp[R[r]])[0] * F(16.0, f) / ref[mm])
        ext.append((float(f), float(g)))
    res["extended_616_1067_G16_z008_E0_util_2e6"] = {"max": max(ext, key=lambda x: x[1]), "curve": ext[::5]}
    res["runtime_s"] = time.time() - t0
    json.dump(res, open(os.path.join(OUT, f"fatigue_r5{SUF}.json"), "w"), indent=1, default=float)
    print("done", res["runtime_s"])


main()
