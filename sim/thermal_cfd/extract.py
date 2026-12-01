#!/usr/bin/env python3
"""Film coefficients from the OpenFOAM energy runs (reads solver output only; pipeline.py table writes table.json).

    python3 extract.py WORKDIR/cases --hover hc hf --bench bc bf

For a face j (Moffat's adiabatic heat transfer coefficient, the form a conduction model needs):
    T_air_j = area-mean temperature of face j when j carries no heat and every other load stays on, on the same flow
    h_j     = q_j / (T_j - T_air_j), with q_j and T_j from the run where j carries its load
A face with no load of its own (canopy faces, the cell on the bench) gets a test flux for the second run.
"""
import argparse, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CP = 1006.0
T_ROOM = 298.15
FACES = {"board_top": ("board_top_open", "board_top_shadow"), "board_bottom": ("board_bottom",),
         "cell": ("cell_lower", "cell_upper"), "maixcam": ("maixcam",), "xiao": ("xiao",),
         "canopy_in": ("canopy_in",), "canopy_out": ("canopy_out",)}
SUB = {"board_top_open": ("board_top_open",), "board_top_shadow": ("board_top_shadow",),
       "cell_lower": ("cell_lower",), "cell_upper": ("cell_upper",)}
AD_RUN = {"board_top": "ad_board_top", "board_bottom": "ad_board_bottom", "cell": "ad_cell", "maixcam": "ad_maixcam",
          "xiao": "ad_xiao", "canopy_in": "ad_canopy", "canopy_out": "ad_canopy",
          "board_top_open": "ad_board_top", "board_top_shadow": "ad_board_top", "cell_lower": "ad_cell", "cell_upper": "ad_cell"}
TEST_FLUX = 50.0


def mean_T(run, ps, A):
    return sum(run[p]["T_K"] * A[p] for p in ps) / sum(A[p] for p in ps)


def sum_Q(run, ps):
    return sum(run[p]["Q_W"] for p in ps)


def face(tab, name, ps, mode):
    A, V = tab["areas_m2"], tab["variants"]
    Aj = sum(A[p] for p in ps)
    ad = V[AD_RUN[name]]
    Tair = mean_T(ad, ps, A)
    if name in ("canopy_in", "canopy_out"):
        hot = V["sf_" + name]
        dT = mean_T(hot, ps, A) - Tair
        h = sum_Q(hot, ps) / Aj / dT
        basis = "test flux %.0f W/m2 on this face" % TEST_FLUX
    elif mode == "bench" and name in ("cell", "cell_lower", "cell_upper"):
        hot = V["sf_cell"]
        dT = mean_T(hot, ps, A) - Tair
        h = sum_Q(hot, ps) / Aj / dT
        basis = "test flux %.0f W/m2 on the cell" % TEST_FLUX
    else:
        hot = V["op"]
        dT = mean_T(hot, ps, A) - Tair
        h = sum_Q(hot, ps) / Aj / dT
        basis = "the face's own load"
    op = V["op"]
    return {"h_W_m2K": h, "T_air_rise_K": Tair - T_ROOM, "area_mm2": Aj * 1e6, "Q_operating_W": sum_Q(op, ps),
            "T_wall_rise_operating_K": mean_T(op, ps, A) - T_ROOM, "coefficient_from": basis}


def case_result(d, mode):
    tab = json.load(open(os.path.join(d, "table.json")))
    out = {k: face(tab, k, ps, mode) for k, ps in FACES.items()}
    sub = {k: face(tab, k, ps, mode) for k, ps in SUB.items()}
    return out, sub, tab


def main():
    a = argparse.ArgumentParser()
    a.add_argument("root")
    a.add_argument("--hover", nargs=2, required=True)
    a.add_argument("--bench", nargs=2, required=True)
    a.add_argument("--out", default=os.path.join(HERE, "results_raw.json"))
    o = a.parse_args()
    res = {}
    for mode, (c, f) in (("hover", o.hover), ("bench", o.bench)):
        rc, sc, _ = case_result(os.path.join(o.root, c), mode)
        rf, sf, _ = case_result(os.path.join(o.root, f), mode)
        res[mode] = {"coarse": rc, "fine": rf, "coarse_sub": sc, "fine_sub": sf}
    json.dump(res, open(o.out, "w"), indent=1)
    for mode in res:
        print(mode)
        for k in FACES:
            c, f = res[mode]["coarse"][k], res[mode]["fine"][k]
            print("  %-13s h %7.1f -> %7.1f (%+5.1f %%)   T_air rise %6.2f -> %6.2f K" % (
                k, c["h_W_m2K"], f["h_W_m2K"], 100 * (f["h_W_m2K"] / c["h_W_m2K"] - 1), c["T_air_rise_K"], f["T_air_rise_K"]))


if __name__ == "__main__":
    main()
