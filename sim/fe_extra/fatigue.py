"""Fatigue of the motor arms: steady thrust, thrust cycling of the height loop, rotor vibration and the frame modes.

    python3 fatigue.py          (after static_cases.py F_hover F_torque1 and modal_store.py M_free)

Spots (motor 1; the four arms are alike):
  spoke roots   the pod and the roots of its three spokes and keel: within 10.5 mm of the motor axis (the r 1.0
                fillets end 9.2 mm out); printed at the motor mount temperature
  arm roots     where the guard and its web meet the core: within 20 mm (plan) of the foot-1 point, outside the
                spoke-root zone and 3 mm clear of the held saddle seats; at room temperature
Load blocks per flight of FLIGHT_MIN minutes (each motor; values est unless cited):
  steady        hover, balanced (static_cases F_hover: thrust 0.270 N per motor against the weight of every part,
                the cell held), plus the rotor reaction torque Q_H on motor 1
  height loop   +- A_1HZ of the hover field at 1 Hz (sim/deploy_sil: 1 s throttle moves of 0.08 to 0.10 at a hover
                throttle near 0.6, thrust going as throttle squared), 1 cycle per second of flight
  climb         0 to GAG_FACTOR x hover once per flight (0.70 output limit: 0.7^2 x 107 g = 52 g per motor)
  1/rev         rotating unbalance force at the blade plane of motor 1, F = m e w^2 with the ISO 21940-11 grade G
                (e w = G): G 6.3 is the grade UAV propellers are typically balanced to (Tyto Robotics, citing ISO
                21940-11); G 16 and G 40 bracket an unbalanced prop (est); rotating mass m_rot; speed band
                ROTOR_HZ; damage averaged over the band (and the worst point of the band kept)
  2/rev         vertical force EPS_2REV x hover thrust at twice the rotor speed (est)
  idle          1/rev at the armed-idle speed IDLE_HZ (est) for IDLE_S seconds per flight: the band where the rotor
                harmonic meets the first frame modes (49 to 161 Hz in sim/fe)
Response: modal superposition on the 150 free-free modes of the whole aircraft (M_free) with damping ratio ZETA.
Fatigue: S-N design curve for printed PLA of Ezeh and Susmel (2019): maximum stress 0.1 UTS at 2e6 cycles, negative
inverse slope 5.5, probability of survival over 90 % (median 0.17 UTS from their scatter ratio 2.9). Mean stress:
Goodman on the fully reversed curve (main), Walker with exponent 0.6 fitted to the same paper's endurance limits
(est), and the paper's own maximum-stress rule (bound). Directions: in-plane critical plane against the in-plane UTS,
across-layer normal stress and interface shear against the across-layer UTS. Temperature: UTS scaled by the measured
ratio of Grasso et al. (2018) at the spoke roots. Miner sum per flight; hot spot = level exceeded in 0.1 mm3.

Writes work/fatigue.json and work/plot_fat.mat.
"""
import math
import os

import numpy as np

import hotspot as hs
import xcommon as x

c, fc = x.c, x.fc

FLIGHT_MIN = 19.0
M_TOTAL_G = 110.16
T_H = M_TOTAL_G * 1e-3 * 9.81 / 4.0           # N, hover thrust per motor
Q_H = 1.5                                     # N mm, rotor reaction torque at hover (est: about 4.2 W shaft at 2830 rad/s)
A_1HZ = {"typical": 0.15, "high": 0.30}
GAG_FACTOR = 1.90
ROTOR_HZ = (430.0, 470.0)
IDLE_HZ = (80.0, 130.0)
IDLE_S = 20.0
MANOEUVRE_HZ = (470.0, 620.0)                 # rotor speed above hover: climbs and height steps up to the 0.70 limit
MANOEUVRE_S = 10.0                            # s per flight spread over that band (est)
G_GRADES = (6.3, 16.0, 40.0)                  # mm/s
M_ROT = 1.8e-3                                # kg: prop 0.5 g and motor bell 1.3 g (est)
H_ROTOR = c.Z_PROP - c.T                      # mm above the seat plane (10.0)
EPS_2REV = {"low": 0.02, "central": 0.05, "high": 0.10}
ZETA = {"low": 0.01, "central": 0.02, "high": 0.04}
UTS = {"inplane": 45.0, "across": 27.0}       # MPa, central (drop_energy.STRENGTH)
SN_REF_N = 2.0e6
SN_K = 5.5
SN_R = {"design": 0.10, "median": 0.17}
WALKER_G = 0.6
T_AMBIENT = 23.0
# UTS(T) / UTS(20 C), read from Grasso et al. 2018, Fig. 6 (mean of the three infill orientations)
GRASSO_T = np.array([20.0, 30.0, 40.0, 50.0, 60.0])
GRASSO_R = np.array([1.000, 0.856, 0.683, 0.141, 0.019])
T_SWEEP = np.arange(20.0, 60.01, 1.0)
TARGET_FLIGHTS = 1000.0
N_ALPHA, N_PHASE = 12, 24


def uts_ratio(T):
    return float(np.interp(T, GRASSO_T, GRASSO_R)) / float(np.interp(T_AMBIENT, GRASSO_T, GRASSO_R))


def zones(fr, F):
    mx, my, _ = c.MOTORS[0]
    rp = np.hypot(fr.xyz[:fr.n, 0] - mx, fr.xyz[:fr.n, 1] - my)
    fx, fy = c.FEET[0]
    rf = np.hypot(fr.xyz[:fr.n, 0] - fx, fr.xyz[:fr.n, 1] - fy)
    sad = fr.nodes_of(fr.saddle_faces())
    keep = F.exclusion(sad)
    spoke = F.corner & (rp < 10.5)
    arm = keep & (rf < 20.0) & ~spoke
    # the same spoke roots without the inner ends of the spokes and keel (r 7.3, 0.55 mm from the edge of the motor
    # base, which the model holds as a rigid disc of r 6.75): how much the answer leans on that corner
    outer = F.corner & (rp >= 7.9) & (rp < 10.5)
    return {"spoke_roots": np.where(spoke)[0], "arm_roots": np.where(arm)[0], "spoke_roots_outer": np.where(outer)[0]}


def load_field(name):
    return np.load(os.path.join(x.WORK, f"{name}_field.npz"))["S"].astype(np.float64)


def harmonic(Sz, fq, Uref, Urot, f, F_hat, M_hat, zeta):
    """Complex stress (n, 6) at the zone nodes for a harmonic load at f Hz on motor 1 (force at the reference node,
    moment through the rotation node)."""
    om = 2 * math.pi * f
    w = 2 * math.pi * fq
    el = fq > 1.0
    fj = Uref @ F_hat + Urot @ M_hat                   # (modes,) complex
    q = np.zeros(len(fq), dtype=complex)
    q[el] = fj[el] / (w[el] ** 2 - om ** 2 + 2j * zeta * w[el] * om)
    return np.tensordot(q, Sz, axes=(0, 0))            # (n, 6)


def plane_dirs():
    a = np.linspace(0.0, math.pi, N_ALPHA, endpoint=False)
    return np.c_[np.cos(a), np.sin(a)]


def inplane_normal(S, dirs):
    """Normal stress on vertical planes with in-plane normals dirs: S (..., 6) -> (..., n_dirs)."""
    cx, cy = dirs[:, 0], dirs[:, 1]
    return (S[..., 0:1] * cx ** 2 + S[..., 1:2] * cy ** 2 + 2 * S[..., 3:4] * cx * cy)


def cycle_states(S_mean, S_hat):
    """Mean and amplitude of the in-plane plane-normal stresses, the across-layer normal stress and the interface
    shear for steady S_mean plus Re(S_hat e^(i theta)). Returns dict comp -> (sm, sa) arrays (n, planes)."""
    dirs = plane_dirs()
    th = np.linspace(0.0, 2 * math.pi, N_PHASE, endpoint=False)
    ph = np.exp(1j * th)
    St = S_mean[:, None, :] + np.real(S_hat[:, None, :] * ph[None, :, None])     # (n, phases, 6)
    sn = inplane_normal(St, dirs)                                                   # (n, phases, dirs)
    out = {"inplane": (0.5 * (sn.max(1) + sn.min(1)), 0.5 * (sn.max(1) - sn.min(1)))}
    sz = St[..., 2]
    out["across"] = ((0.5 * (sz.max(1) + sz.min(1)))[:, None], (0.5 * (sz.max(1) - sz.min(1)))[:, None])
    # interface shear: magnitude of the steady part as the mean, largest magnitude of the oscillating part as the
    # amplitude (their directions are not combined: on the safe side)
    tm = np.hypot(S_mean[:, 4], S_mean[:, 5])
    Rt = np.real(S_hat[:, None, 4:6] * ph[None, :, None])
    ta = np.hypot(Rt[..., 0], Rt[..., 1]).max(1)
    out["shear"] = (tm[:, None], ta[:, None])
    return out


def eq_amplitude(sm, sa, uts, model):
    smp = np.maximum(sm, 0.0)
    if model == "goodman":
        r = 1.0 - smp / uts
        return np.where(r > 0, sa / np.maximum(r, 1e-12), np.inf)
    smax = smp + sa
    if model == "smax":
        # Ezeh and Susmel tested load ratios -1 to 0.3; a cycle at a higher ratio (a small amplitude on a large mean)
        # is taken at R = 0.3 with its own amplitude, sigma_max = 2 sigma_a / (1 - 0.3)
        return np.minimum(smax, sa * 2.0 / (1.0 - 0.3))
    if model == "walker":
        return np.power(np.maximum(smax, 1e-30), 1 - WALKER_G) * np.power(np.maximum(sa, 0.0), WALKER_G)
    raise ValueError(model)


def cycles_to_failure(seq, uts, curve="design", haibach=False):
    ref = SN_R[curve] * uts
    with np.errstate(divide="ignore", over="ignore"):
        N = SN_REF_N * np.power(ref / np.maximum(seq, 1e-30), SN_K)
        if haibach:
            N2 = SN_REF_N * np.power(ref / np.maximum(seq, 1e-30), 2 * SN_K - 1)
            N = np.where(seq < ref, N2, N)
    return N


def main():
    fr = fc.Frame(x.TAG)
    F = hs.Field(fr)
    Z = zones(fr, F)
    meta_free = x.jload("M_free_meta.json")
    d = np.load(os.path.join(x.WORK, "M_free_modes.npz"))
    fq, Uf, Sf = d["fq"], d["U"], d["S"]
    m1 = meta_free["rigid"]["motor1"]
    Uref = Uf[:, m1["ref"] - 1, :].astype(np.float64)
    Urot = Uf[:, m1["rot"] - 1, :].astype(np.float64)
    S_hover = load_field("F_hover")
    S_torque = load_field("F_torque1")
    S_steady = S_hover + Q_H * S_torque
    n_flight_s = FLIGHT_MIN * 60.0
    om_h = 2 * math.pi * np.array(ROTOR_HZ)
    res = {"inputs": {"flight_min": FLIGHT_MIN, "hover_thrust_N": T_H, "reaction_torque_Nmm": Q_H,
                      "height_loop_amplitude": A_1HZ, "climb_factor": GAG_FACTOR, "rotor_Hz": ROTOR_HZ,
                      "idle_Hz": IDLE_HZ, "idle_s": IDLE_S, "G_grades_mm_s": G_GRADES, "rotating_mass_kg": M_ROT,
                      "rotor_height_mm": H_ROTOR, "eps_2rev": EPS_2REV, "zeta": ZETA, "uts_MPa": UTS,
                      "sn": {"N_ref": SN_REF_N, "k": SN_K, "ratio": SN_R}, "walker_gamma": WALKER_G,
                      "grasso_T": GRASSO_T.tolist(), "grasso_ratio": GRASSO_R.tolist(), "free_modes": int(len(fq)),
                      "free_to_Hz": float(fq.max()), "zone_nodes": {k: int(len(v)) for k, v in Z.items()}}}

    # ---------------- frequency sweep of the hot-spot amplitude per newton (both zones)
    sweep_f = np.arange(20.0, 1100.01, 1.0)
    rot_F = np.array([1.0, -1j, 0.0])                                    # rotating unit force in the rotor plane
    rot_M = np.cross(np.array([0.0, 0.0, H_ROTOR]), rot_F)               # its moment about the seat point
    ver_F = np.array([0.0, 0.0, 1.0 + 0j])
    sweep = {}
    for zname, zidx in Z.items():
        Sz = Sf[:, zidx, :].astype(np.float64)
        # candidates: largest modal stress of the zone
        env = np.abs(Sz).max(axis=2).max(axis=0)
        cand = np.argsort(-env)[:3000]
        Szc = Sz[:, cand, :]
        vol = F.vol[zidx][cand]
        rows = {"rot": [], "ver": []}
        for f in sweep_f:
            for key, Fh, Mh in (("rot", rot_F, rot_M), ("ver", ver_F, np.zeros(3, dtype=complex))):
                Sh = harmonic(Szc, fq, Uref, Urot, f, Fh, Mh, ZETA["central"])
                st = cycle_states(np.zeros((len(cand), 6)), Sh)
                a = {k: float(x.p_volume(st[k][1].max(1), vol, hs.V0)[0]) for k in ("inplane", "across", "shear")}
                rows[key].append(a)
        sweep[zname] = rows
    res["sweep_Hz"] = sweep_f.tolist()
    res["sweep_hot_amp_MPa_per_N"] = sweep

    # ---------------- damage per flight on every zone node
    def block_list(zname, G, eps, zeta, a1):
        """[(n cycles per flight, S_mean (n,6), S_hat (n,6) complex)] for one zone."""
        zidx = Z[zname]
        Sz = Sf[:, zidx, :].astype(np.float64)
        Sm = S_steady[zidx]
        blocks = []
        blocks.append(("height loop", n_flight_s * 1.0, Sm, a1 * S_hover[zidx].astype(complex)))
        blocks.append(("climb", 1.0, 0.5 * GAG_FACTOR * S_hover[zidx], 0.5 * GAG_FACTOR * S_hover[zidx].astype(complex)))
        for name, band, nfac, kind in (("1/rev", ROTOR_HZ, 1.0, "rot"), ("2/rev", ROTOR_HZ, 2.0, "ver"),
                                       ("idle 1/rev", IDLE_HZ, 1.0, "rot"), ("manoeuvre 1/rev", MANOEUVRE_HZ, 1.0, "rot")):
            fs = np.linspace(band[0], band[1], 9 if name != "manoeuvre 1/rev" else 31)
            for f in fs:
                fe = nfac * f
                if kind == "rot":
                    F0 = M_ROT * (G * 1e-3) * (2 * math.pi * f)            # N: m e w^2 with e w = G
                    Sh = harmonic(Sz, fq, Uref, Urot, fe, F0 * rot_F, F0 * rot_M, zeta)
                else:
                    F0 = eps * T_H * (f / np.mean(ROTOR_HZ)) ** 2
                    Sh = harmonic(Sz, fq, Uref, Urot, fe, F0 * ver_F, np.zeros(3, dtype=complex), zeta)
                secs = {"idle 1/rev": IDLE_S, "manoeuvre 1/rev": MANOEUVRE_S}.get(name, n_flight_s) / len(fs)
                if name.startswith("idle"):
                    Smean = np.zeros_like(Sm)
                elif name.startswith("manoeuvre"):
                    Smean = Sm * (f / np.mean(ROTOR_HZ)) ** 2            # thrust goes as rotor speed squared
                else:
                    Smean = Sm
                blocks.append((name, secs * fe, Smean, Sh))
        return blocks

    def states_for(zname, G, eps, zeta, a1):
        return [(name, n, cycle_states(Sm, Sh)) for name, n, Sm, Sh in block_list(zname, G, eps, zeta, a1)]

    def damage_from(zname, sts, T, model, curve="design", haibach=False, detail=False):
        zidx = Z[zname]
        r = uts_ratio(T)
        D = {k: np.zeros((len(zidx), N_ALPHA if k == "inplane" else 1)) for k in ("inplane", "across", "shear")}
        per_block = {}
        for name, n, st in sts:
            for k in D:
                uts = UTS["inplane" if k == "inplane" else "across"] * r
                seq = eq_amplitude(st[k][0], st[k][1], uts, model)
                dk = n / cycles_to_failure(seq, uts, curve, haibach)
                D[k] += dk
                if detail:
                    per_block.setdefault(name, {}).setdefault(k, np.zeros_like(D[k]))
                    per_block[name][k] += dk
        vol = F.vol[zidx]
        out = {}
        for k in D:
            Dn = D[k].max(1)
            hv, j = x.p_volume(Dn, vol, hs.V0)
            node = int(zidx[j])
            o = {"damage_per_flight": hv, "life_flights": (1.0 / hv) if hv > 0 else float("inf"), "node": node,
                 "at_mm": fr.xyz[node].round(2).tolist(), "region": str(F.name[node])}
            if detail:
                jp = int(D[k][j].argmax())
                o["share_by_block"] = {b: float(v[k][j, jp] / max(D[k][j, jp], 1e-300)) for b, v in per_block.items()}
            out[k] = o
        g = max(("inplane", "across", "shear"), key=lambda kk: out[kk]["damage_per_flight"])
        out["governing"] = g
        out["life_flights"] = out[g]["life_flights"]
        dg = out[g]["damage_per_flight"]
        out["margin_on_stress_at_target"] = (1.0 / (TARGET_FLIGHTS * dg)) ** (1.0 / SN_K) if dg > 0 else float("inf")
        return out

    models = ("goodman", "walker", "smax")
    base, sens, sts0 = {}, {}, {}
    for zname in Z:
        sts0[zname] = states_for(zname, 6.3, EPS_2REV["central"], ZETA["central"], A_1HZ["typical"])
        base[zname] = {m: damage_from(zname, sts0[zname], T_AMBIENT, m, detail=True) for m in models}
        s = {"haibach": damage_from(zname, sts0[zname], T_AMBIENT, "goodman", haibach=True)["life_flights"],
             "median_curve": damage_from(zname, sts0[zname], T_AMBIENT, "goodman", curve="median")["life_flights"]}
        for G in G_GRADES:
            for zk, zv in ZETA.items():
                st = sts0[zname] if (G == 6.3 and zk == "central") else states_for(zname, G, EPS_2REV["central"], zv,
                                                                                   A_1HZ["typical"])
                s[f"G{G}_zeta_{zk}"] = {m: damage_from(zname, st, T_AMBIENT, m)["life_flights"] for m in models}
                if G == 40.0 and zk == "low" and zname == "spoke_roots":
                    sts_bad = st
                if G == 16.0 and zk == "central" and zname == "spoke_roots":
                    sts_g16 = st
        st = states_for(zname, 6.3, EPS_2REV["high"], ZETA["central"], A_1HZ["typical"])
        s["eps_high"] = damage_from(zname, st, T_AMBIENT, "goodman")["life_flights"]
        st = states_for(zname, 6.3, EPS_2REV["central"], ZETA["central"], A_1HZ["high"])
        s["height_loop_high"] = {m: damage_from(zname, st, T_AMBIENT, m)["life_flights"] for m in models}
        sens[zname] = s
        x.log(zname, {m: (base[zname][m]["life_flights"], base[zname][m]["governing"]) for m in models})
    res["base_room_temperature"] = base
    res["sensitivity_life_flights"] = sens
    # stress states at the hot spot (for the Goodman and S-N charts): per block, on the governing node and plane
    pts = {}
    for zname in Z:
        zidx = Z[zname]
        comp = base[zname]["goodman"]["governing"]
        node = base[zname]["goodman"][comp]["node"]
        j = int(np.where(zidx == node)[0][0])
        merged = {}
        dsum = None
        for name, n, st in sts0[zname]:
            sm, sa = st[comp][0][j], st[comp][1][j]
            if dsum is None:
                dsum = np.zeros_like(sa)
            uts = UTS["inplane" if comp == "inplane" else "across"]
            dsum += n / cycles_to_failure(eq_amplitude(sm, sa, uts, "goodman"), uts)
        p = int(np.argmax(dsum))
        uts = UTS["inplane" if comp == "inplane" else "across"]
        for name, n, st in sts0[zname]:
            sm, sa = float(st[comp][0][j][p]), float(st[comp][1][j][p])
            se = float(eq_amplitude(np.array([sm]), np.array([sa]), uts, "goodman")[0])
            m = merged.setdefault(name, {"n_per_flight": 0.0, "sum_n_sm": 0.0, "sum_n_sa_k": 0.0, "sum_n_se_k": 0.0,
                                         "sigma_amp_max": 0.0})
            m["n_per_flight"] += n
            m["sum_n_sm"] += n * sm
            m["sum_n_sa_k"] += n * sa ** SN_K
            m["sum_n_se_k"] += n * se ** SN_K
            m["sigma_amp_max"] = max(m["sigma_amp_max"], sa)
        for name, m in merged.items():
            nn = m["n_per_flight"]
            m["sigma_mean"] = m.pop("sum_n_sm") / nn
            # damage-equivalent constant amplitude over the band samples (S-N slope k)
            m["sigma_amp"] = (m.pop("sum_n_sa_k") / nn) ** (1.0 / SN_K)
            m["sigma_eq_goodman"] = (m.pop("sum_n_se_k") / nn) ** (1.0 / SN_K)
        merged["uts_MPa"] = uts
        pts[zname] = {"component": comp, "node": node, "at_mm": fr.xyz[node].round(2).tolist(),
                      "region": str(F.name[node]), "blocks": merged}
    res["hot_spot_cycles"] = pts
    # life against mount temperature (spoke roots at the mount temperature; arm roots stay at room temperature)
    life_T = {m: [damage_from("spoke_roots", sts0["spoke_roots"], float(T), m)["life_flights"] for T in T_SWEEP]
              for m in models}
    life_T_G40 = [damage_from("spoke_roots", sts_bad, float(T), "goodman")["life_flights"] for T in T_SWEEP]
    life_T_G16 = [damage_from("spoke_roots", sts_g16, float(T), "goodman")["life_flights"] for T in T_SWEEP]
    life_T_outer = {m: [damage_from("spoke_roots_outer", sts0["spoke_roots_outer"], float(T), m)["life_flights"]
                        for T in T_SWEEP] for m in models}
    res["life_vs_mount_T"] = {"T_C": T_SWEEP.tolist(), **life_T, "goodman_G40_zeta_low": life_T_G40,
                              "goodman_G16": life_T_G16,
                              "outer": life_T_outer,
                              "arm_roots_room_T": {m: base["arm_roots"][m]["life_flights"] for m in models}}
    x.jdump(res, "fatigue.json")
    # plot data
    arr = {"f": sweep_f, "T": T_SWEEP}
    for zi, zname in enumerate(Z):
        for key in ("rot", "ver"):
            for k in ("inplane", "across", "shear"):
                arr[f"sw_{zi + 1}_{key}_{k}"] = np.array([r[k] for r in sweep[zname][key]])
    for m in models:
        arr[f"lifeT_{m}"] = np.array(life_T[m])
    arr["lifeT_G40"] = np.array(life_T_G40)
    for m in models:
        arr[f"lifeT_outer_{m}"] = np.array(life_T_outer[m])
    arr["arm_life"] = np.array([base["arm_roots"][m]["life_flights"] for m in models])
    c.savemat4(os.path.join(x.WORK, "plot_fat.mat"), **arr)
    for zname in Z:
        x.log(zname, {m: (round(base[zname][m]["life_flights"], 1), base[zname][m]["governing"]) for m in models})


if __name__ == "__main__":
    main()
