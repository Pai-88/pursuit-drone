#!/usr/bin/env python3
"""PURSUIT-1 canopy CHT: energy balance, coupling closure and peak temperatures of a run, from postProcessing.

    python3 tools/balance.py <runcase>

Writes <runcase>/balance.csv (every logged iteration) and <runcase>/peaks.csv (last iteration), prints both summaries.
Quantities, W:
  Q_src     heat sources applied (case.json, tools/inputs.py)
  Q_walls   heat entering the air through every fluid wall (conduction plus net radiation), fluid side
  Q_duct    heat leaving the PLA shell through the cut duct walls to the jets (h and layer of make_case.py)
  Q_enth    enthalpy carried out of the open faces, sum of phi (h - h_room)
  Q_rad     net radiation leaving through the open faces
  Q_kin     kinetic energy carried out of the open faces, sum of phi |U|^2 / 2 (the energy equation trades it with h;
            it is the jets' share that crosses the box faces, not heat)
  Q_diff    conduction and turbulent diffusion out through the open faces, cp (mu/Pr + alphat) dT/dn
  (Q_enth, Q_kin, Q_diff from the open_energy monitor when present, else Q_enth from open_enthalpy)
Closures, percent of Q_src:
  coupling  (Q_walls + Q_duct - Q_src): heat the solids give up against heat the air and jets receive
  air       (Q_enth + Q_kin + Q_diff + Q_rad - Q_walls): the air region's own balance
  overall   (Q_enth + Q_kin + Q_diff + Q_rad + Q_duct - Q_src)
"""
import csv
import glob
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inputs as I  # noqa: E402


def dat(case, fo):
    fs = sorted(glob.glob(os.path.join(case, "postProcessing", "**", fo, "**", "*.dat"), recursive=True) +
                glob.glob(os.path.join(case, "postProcessing", fo, "**", "*.dat"), recursive=True))
    fs = sorted(set(fs), key=os.path.getmtime)
    return fs


def table(path):
    """Columns from the last '#' header line; rows of floats (parenthesised vectors kept as text)."""
    hdr, rows = None, []
    for ln in open(path):
        if ln.startswith("#"):
            h = ln[1:].split()
            if h and h[0] == "Time":
                hdr = h
            continue
        t = re.findall(r"\([^)]*\)|\S+", ln)
        if t:
            rows.append(t)
    return hdr, rows


def series(case, fo, col_match):
    out = {}
    for f in dat(case, fo):
        hdr, rows = table(f)
        if not hdr:
            continue
        j = next((i for i, h in enumerate(hdr) if re.search(col_match, h)), None)
        if j is None:
            continue
        for r in rows:
            try:
                out[float(r[0])] = float(r[j])
            except (ValueError, IndexError):
                pass
    return out


def wall_flux(case):
    """Per iteration: sum of the integral heat flux over the fluid's wall patches (wallHeatFlux)."""
    tot = {}
    per = {}
    for f in dat(case, "walls_fluid"):
        hdr, rows = table(f)
        if not hdr:
            continue
        lh = [h.lower() for h in hdr]
        jq = next((i for i, h in enumerate(lh) if h in ("q", "integral", "q[w]") or h.startswith("integral")), None)
        jp = next((i for i, h in enumerate(lh) if h == "patch"), None)
        if jq is None or jp is None:
            continue
        for r in rows:
            t = float(r[0])
            tot[t] = tot.get(t, 0.0) + float(r[jq])
            per.setdefault(t, {})[r[jp]] = float(r[jq])
    return tot, per


def minmax(case, region):
    """Last max T and its location for a region (fieldMinMax)."""
    best = None
    for f in dat(case, "Tmax_" + region):
        hdr, rows = table(f)
        if not rows:
            continue
        r = rows[-1]
        nums = [x for x in r if not x.startswith("(")]
        locs = [x for x in r if x.startswith("(")]
        jmax = hdr.index("max") if hdr and "max" in hdr else None
        # columns: Time field min location(min) [processor] max location(max) [processor]
        vals = [x for x in r[2:] if not x.startswith("(")]
        tmax = float(r[jmax]) if jmax is not None else max(float(v) for v in vals if re.match(r"^-?[\d.eE+-]+$", v))
        best = (float(r[0]), tmax, locs[-1] if locs else "")
    return best


def main(case):
    meta = json.load(open(os.path.join(case, "case.json")))
    room = meta["room_C"] + 273.15
    q_src = meta["total_W"]
    h_room = I.AIR["Cp"] * (room - 298.15)
    m = series(case, "open_mass", r"sum\(phi\)")
    e = series(case, "open_enthalpy", r"weightedSum\(h\)|sum\(h\)")
    rd = series(case, "open_rad", r"areaIntegrate\(qr\)")
    a = series(case, "duct_cut", r"^[Aa]rea$")
    ti = series(case, "duct_cut", r"areaIntegrate\(T\)")
    qw, per = wall_flux(case)
    oe = {}
    for f in glob.glob(os.path.join(case, "postProcessing", "fluid", "open_energy", "energy_*.dat")):
        for ln in open(f):
            if not ln.startswith("#") and ln.split():
                v = [float(x) for x in ln.split()[:5]]
                oe[v[0]] = v[1:]
    U = 1.0 / (1.0 / I.H_DUCT + 0.00038 / I.MATERIALS["shell"]["kappa"])
    rows = []
    for t in sorted((set(e) | set(oe)) & set(qw)):
        if t in oe:
            q_enth, q_kin, q_diff, mass = oe[t]
        else:
            q_enth, q_kin, q_diff, mass = e[t] - h_room * m.get(t, 0.0), float("nan"), float("nan"), m.get(t, 0.0)
        z = lambda x: 0.0 if x != x else x
        q_rad = rd.get(t, 0.0)
        q_duct = U * (ti.get(t, 0.0) - room * a.get(t, 0.0)) if t in ti else 0.0
        q_out = q_enth + z(q_kin) + z(q_diff) + q_rad
        rows.append({"iter": int(t), "Q_src": q_src, "Q_walls": qw[t], "Q_duct": q_duct, "Q_enth": q_enth,
                     "Q_kin": q_kin, "Q_diff": q_diff, "Q_rad": q_rad, "mass_out_kg_s": mass,
                     "coupling_pct": 100 * (qw[t] + q_duct - q_src) / q_src,
                     "air_pct": 100 * (q_out - qw[t]) / q_src,
                     "overall_pct": 100 * (q_out + q_duct - q_src) / q_src})
    if rows:
        with open(os.path.join(case, "balance.csv"), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0]))
            wr.writeheader()
            wr.writerows(rows)
        for r in rows[:: max(1, len(rows) // 12)] + [rows[-1]]:
            print("it %5d  src %.3f  walls %.3f  duct %.3f  enth %.3f  kin %.3f  diff %.3f  rad %.3f  | coupling "
                  "%+.1f %%  air %+.1f %%  overall %+.1f %%" % (r["iter"], r["Q_src"], r["Q_walls"], r["Q_duct"],
                                                               r["Q_enth"], r["Q_kin"], r["Q_diff"], r["Q_rad"],
                                                               r["coupling_pct"], r["air_pct"], r["overall_pct"]))
    pk = []
    for reg in meta["regions"]:
        mm = minmax(case, reg)
        if mm:
            lim = I.LIMITS.get(reg, (float("nan"), ""))
            pk.append({"region": reg, "iter": int(mm[0]), "peak_C": round(mm[1] - 273.15, 2), "at_m": mm[2],
                       "limit_C": lim[0], "margin_K": round(lim[0] - (mm[1] - 273.15), 2) if lim[0] == lim[0] else "",
                       "limit_source": lim[1]})
    if pk:
        with open(os.path.join(case, "peaks.csv"), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(pk[0]))
            wr.writeheader()
            wr.writerows(pk)
        for p in pk:
            print("%-8s peak %7.2f C at it %d  limit %s  margin %s" % (p["region"], p["peak_C"], p["iter"], p["limit_C"],
                                                                     p["margin_K"]))
    zr = []
    for r_, d_ in I.LOADS.items():
        for k_ in d_:
            z = series(case, "Tzone_%s_%s" % (r_, k_), r"max\(T\)")
            if z:
                t1 = max(z)
                zr.append({"region": r_, "source_zone": k_, "iter": int(t1), "peak_C": round(z[t1] - 273.15, 2),
                           "W": round(d_[k_][0], 3)})
    if zr:
        with open(os.path.join(case, "zones.csv"), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(zr[0]))
            wr.writeheader()
            wr.writerows(zr)
        for z in zr:
            print("zone %-8s %-7s %6.3f W  peak %7.2f C" % (z["region"], z["source_zone"], z["W"], z["peak_C"]))
    if per:
        last = max(per)
        json.dump({"iter": last, "patch_W": per[last]}, open(os.path.join(case, "wall_flux_last.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
