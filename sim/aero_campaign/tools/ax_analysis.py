"""Ground and ceiling effect from the axisymmetric cases, against the free-air case of the same mesh.

    python3 ax_analysis.py      -> data/ax_ground.csv, data/ax_ceiling.csv, data/ax_summary.json (and a printed table)

Per case (sim): T_total = disk thrust + guard thrust, P = induced power from the disk face fluxes, both at the fixed
disk thrust of the case. Derived (calc, from the sim values and momentum scaling P ~ T^1.5 at fixed geometry):
  thrust at the free-air power   T_P / T_free = (P_free / P)^(2/3) * T_total / T_total,free
  power at the free-air thrust   P_T / P_free = (P / P_free) * (T_total,free / T_total)^1.5
Comparisons (calc): Cheeseman and Bennett (ARC R&M 3021, 1955), T/T_inf = 1 / (1 - (R / 4z)^2) at equal power, z the
rotor plane height; the ceiling model of Hsiao and Chirarattananon (IEEE/ASME T-Mech 2019, arXiv 1905.04632),
gamma = 1/2 + 1/2 sqrt(1 + (R/D)^2 / 8), T/T_inf = gamma^(2/3) at equal power, D the rotor plane to ceiling distance.
"""
import csv
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = 25.4
D = 50.8
G = 9.80665


def load(name):
    p = os.path.join(ROOT, name, "post.json")
    return json.load(open(p)) if os.path.exists(p) else None


def cb(z):
    return 1.0 / (1.0 - (R / (4.0 * z)) ** 2) if z > R / 4.0 else float("nan")


def hc(dist):
    g = 0.5 + 0.5 * math.sqrt(1.0 + (R / dist) ** 2 / 8.0)
    return g ** (2.0 / 3.0), 1.0 / g


def tm(c, which="mean"):
    """Total thrust (disk + guard) over the last 500 iterations: mean, min or max (post_wedge.py window values)."""
    return c["T_rotor"] + c.get("T_duct_" + which, c["T_duct"])


def pm(c, which="mean"):
    return c.get("P_flux_" + which, c["P_flux"])


def derived(c, f):
    """Thrust at the free-air power and power at the free-air thrust (calc from the simulated T and P, with T^3/P^2
    fixed for the configuration), from the window means; and the range from the window extremes."""
    tf, pf = tm(f), pm(f)
    tp = (pf / pm(c)) ** (2.0 / 3.0) * tm(c) / tf
    pt = (pm(c) / pf) * (tf / tm(c)) ** 1.5
    tp_lo = (pf / pm(c, "max")) ** (2.0 / 3.0) * tm(c, "min") / tf
    tp_hi = (pf / pm(c, "min")) ** (2.0 / 3.0) * tm(c, "max") / tf
    return tp, pt, tp_lo, tp_hi


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    out = dict(ground=[], ceiling=[])
    rows_g, rows_c = [], []
    for kind in ("d", "o"):
        for mesh in ("r1", "r15"):
            f = load("ax_%s_free_%s" % (kind, mesh))
            if not f:
                continue
            for h in ("025", "050", "100", "200"):
                name = ("ax_d_floor_h%s_%s" if kind == "d" else "ax_o_floor_z%s_%s") % (h, mesh)
                c = load(name)
                if not c:
                    continue
                z = c["floor_mm"]                                   # rotor plane to floor
                tp, pt, tp_lo, tp_hi = derived(c, f)
                row = dict(case=name, rotor="lip duct" if kind == "d" else "open", mesh=mesh, cells=c["cells"],
                           iterations=c["iterations"], exit_to_floor_D=(z - 11.6) / D if kind == "d" else None,
                           z_mm=z, z_over_R=z / R, z_over_D=z / D,
                           T_total=tm(c), T_ratio_fixed_disk=tm(c) / tm(f),
                           T_duct_frac=c.get("T_duct_mean", c["T_duct"]) / c["T_rotor"], P=pm(c),
                           P_ratio_fixed_disk=pm(c) / pm(f), T_ratio_equal_power=tp, T_ratio_equal_power_lo=tp_lo,
                           T_ratio_equal_power_hi=tp_hi, P_ratio_equal_thrust=pt, cheeseman_bennett=cb(z),
                           F_floor=c.get("F_floor"), residual_p=c["residuals"].get("p"), residual_Ux=c["residuals"].get("Ux"),
                           T_duct_spread_pct=c["T_duct_spread_pct"], P_cell_spread_pct=c.get("P_cell_spread_pct"))
                rows_g.append(row)
            if kind == "d":
                for cc in ("025", "050", "100"):
                    name = "ax_d_ceil_c%s_%s" % (cc, mesh)
                    c = load(name)
                    if not c:
                        continue
                    dist = c["ceiling_mm"]                          # rotor plane to ceiling
                    tp, pt, tp_lo, tp_hi = derived(c, f)
                    hc_t, hc_p = hc(dist)
                    rows_c.append(dict(case=name, mesh=mesh, cells=c["cells"], iterations=c["iterations"],
                                       lip_to_ceiling_D=(dist - 3.5) / D, rotor_to_ceiling_mm=dist,
                                       T_total=tm(c), T_ratio_fixed_disk=tm(c) / tm(f),
                                       T_duct_frac=c.get("T_duct_mean", c["T_duct"]) / c["T_rotor"], P=pm(c),
                                       P_ratio_fixed_disk=pm(c) / pm(f), T_ratio_equal_power=tp,
                                       T_ratio_equal_power_lo=tp_lo, T_ratio_equal_power_hi=tp_hi,
                                       P_ratio_equal_thrust=pt, extra_lift_g_per_rotor_equal_power=(tp - 1) * tm(f) / G * 1e3,
                                       hsiao_T_equal_power=hc_t, hsiao_P_equal_thrust=hc_p, F_ceiling=c.get("F_ceiling"),
                                       residual_p=c["residuals"].get("p"), residual_Ux=c["residuals"].get("Ux"),
                                       T_duct_spread_pct=c["T_duct_spread_pct"], P_cell_spread_pct=c.get("P_cell_spread_pct")))
    for name, rows in (("ax_ground.csv", rows_g), ("ax_ceiling.csv", rows_c)):
        if rows:
            with open(os.path.join(ROOT, "data", name), "w", newline="") as fo:
                w = csv.DictWriter(fo, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    free = {k: load(k) for k in ("ax_d_free_r1", "ax_d_free_r15", "ax_o_free_r1", "ax_o_free_r15")}
    out = dict(ground=rows_g, ceiling=rows_c,
               free={k: dict(cells=v["cells"], T_rotor=v["T_rotor"], T_duct=v["T_duct"], T_total=v["T_total"],
                             P=v["P_flux"], P_momentum_bands=v["P_momentum_bands"], residuals=v["residuals"])
                     for k, v in free.items() if v})
    json.dump(out, open(os.path.join(ROOT, "data", "ax_summary.json"), "w"), indent=1)
    for r in rows_g:
        print("%-22s z/R %5.2f  T(fixed disk) %.4f  P(fixed disk) %.4f  T@P %.4f  P@T %.4f  CB %.4f" % (
            r["case"], r["z_over_R"], r["T_ratio_fixed_disk"], r["P_ratio_fixed_disk"], r["T_ratio_equal_power"],
            r["P_ratio_equal_thrust"], r["cheeseman_bennett"]))
    for r in rows_c:
        print("%-22s D %5.1f mm  T(fixed disk) %.4f  P(fixed disk) %.4f  T@P %.4f  P@T %.4f  Hsiao T@P %.4f" % (
            r["case"], r["rotor_to_ceiling_mm"], r["T_ratio_fixed_disk"], r["P_ratio_fixed_disk"],
            r["T_ratio_equal_power"], r["P_ratio_equal_thrust"], r["hsiao_T_equal_power"]))


if __name__ == "__main__":
    main()
