"""Tables for the two remade summary charts (drawn by pv_summary_charts.py in ParaView).

    python3 prep_summary_data.py      -> sim/aero_campaign/data/chart_cfd_validation.csv, chart_guard_study.csv

chart_cfd_validation: induced power of the open rotor from the face fluxes of the three stored meshes
(sim/duct_cfd/cases_v4/o_b_sst, _r15, _r225), computed here with sim/duct_cfd/diskflux.py, against momentum theory for
the same 12-band loading; cell counts from each case's checkMesh log.
chart_guard_study: endurance change against the plain ring per guard variant, from
sim/duct_cfd/aero_study_results.json (Monte Carlo model, not CFD): 10th, 50th and 90th percentiles and the probability
of beating the plain ring.
"""
import csv
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STUDY = os.path.join(os.path.dirname(ROOT), "duct_cfd")
sys.path.insert(0, STUDY)
import diskflux  # noqa: E402

OUT = os.path.join(ROOT, "data")
LABELS = {  # the labels of the earlier chart (docs/record/fig/chart_guard_study.json)
    "a_open": "open rotor, no guard (reference only)", "b_ring_g1.25": "plain ring, gap 1.25 mm (baseline)",
    "b1_ring_g0.8": "plain ring, gap 0.8 mm", "b2_ring_g0.6": "plain ring, gap 0.6 mm (rub risk)",
    "c1_lip1.5_g0.8": "lip 1.5 mm, gap 0.8 mm", "c2_lip2.5_g0.8": "lip 2.5 mm, gap 0.8 mm (chosen)",
    "c3_lip4.0_g0.8": "lip 4.0 mm, gap 0.8 mm", "c4_lip2.5_g0.6": "lip 2.5 mm, gap 0.6 mm (rub risk)",
    "c5_lip2.5_g1.25": "lip 2.5 mm, gap 1.25 mm", "d_lip2.5_g0.8_diff5": "lip 2.5 mm, gap 0.8 mm, 5 deg diffuser",
    "e1_ring_g1.25_lattice": "ring, gap 1.25 mm, lattice skirt",
    "e2_lip2.5_g0.8_lattice": "lip 2.5 mm, gap 0.8 mm, lattice skirt",
    "e3_ring_g1.25_holes_at_tip": "ring, gap 1.25 mm, cut-outs at prop plane"}


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for c in ("o_b_sst", "o_b_sst_r15", "o_b_sst_r225"):
        path = os.path.join(STUDY, "cases_v4", c)
        r = diskflux.run(path)
        cells = int(re.search(r"cells:\s+(\d+)", open(os.path.join(path, "log.checkMesh")).read()).group(1))
        rows.append(dict(case=c, cells=cells, kcells=cells / 1000.0, P_flux=r["Pax"], P_mom=r["PAD"],
                         excess_pct=(r["Pax"] / r["PAD"] - 1) * 100))
    with open(os.path.join(OUT, "chart_cfd_validation.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    res = json.load(open(os.path.join(STUDY, "aero_study_results.json")))["results"]
    order = sorted(res, key=lambda k: res[k]["d_endurance_vs_b_pct"][1])          # by median, lowest first
    with open(os.path.join(OUT, "chart_guard_study.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "variant", "label", "p10", "p50", "p90", "p_better"])
        for i, k in enumerate(order):
            v = res[k]
            w.writerow([i + 1, k, LABELS.get(k, k)] + ["%.4f" % x for x in v["d_endurance_vs_b_pct"]] +
                       ["%.4f" % v["p_better_than_b"]])
    print("validation", [(r["case"], r["cells"], round(r["P_flux"], 4), round(r["excess_pct"], 2)) for r in rows])
    print("guard variants", len(order))


if __name__ == "__main__":
    main()
