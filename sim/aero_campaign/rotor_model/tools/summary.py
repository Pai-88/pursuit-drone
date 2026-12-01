"""Tables for RESULTS.md and the chart data for pv_charts.py, from collect.py (OpenFOAM output) and the UIUC files.
Arithmetic only: coefficients, percentage errors, linear interpolation between CFD runs.

    python3 summary.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from collect import case_result, RHO  # noqa: E402
from props import PROPS, measured  # noqa: E402

DATA = os.path.join(ROOT, "figs", "data")
CASES = json.load(open(os.path.join(ROOT, "cases_used.json")))   # {"mesh": [...], "validation": {prop: [...]}, ...}


def done(c):
    return os.path.exists(os.path.join(ROOT, "cases", c, "postProcessing", "loads_r1"))


def pct(a, b):
    return 100.0 * (a - b) / b


def main():
    os.makedirs(DATA, exist_ok=True)
    out = {}
    print("## mesh study")
    rows = [case_result(c) for c in CASES["mesh"] if done(c)]
    for r in rows:
        print("%-22s L%d h/R 1/%d T %.5f N  P %.4f W  CT %.5f CP %.5f FM %.3f dT200 %+.2e" % (
            r["case"], r["level"], round(r["R"] / r["h"]), r["T"], r["P"], r["CT"], r["CP"], r["FM"], r.get("dT200", 0)))
    for a, b in zip(rows[:-1], rows[1:]):
        print("  %s -> %s: T %+.2f %%, P %+.2f %%" % (a["case"], b["case"], pct(b["T"], a["T"]), pct(b["P"], a["P"])))
    out["mesh"] = rows
    print("## validation")
    out["validation"] = {}
    for prop, cases in CASES["validation"].items():
        res = [case_result(c) for c in cases if done(c)]
        with open(os.path.join(DATA, "val_%s_uiuc.csv" % prop), "w") as f:
            f.write("rpm,CT,CP\n")
            for rpm, ct, cp in PROPS[prop]["static"]:
                f.write("%.3f,%.6f,%.6f\n" % (rpm, ct, cp))
        with open(os.path.join(DATA, "val_%s_cfd.csv" % prop), "w") as f:
            f.write("rpm,CT,CP\n")
            for r in sorted(res, key=lambda r: abs(r["rpm"])):
                f.write("%.3f,%.6f,%.6f\n" % (abs(r["rpm"]), r["CT"], r["CP"]))
        for r in res:
            m = measured(prop, abs(r["rpm"]))
            fm_m = m[1] ** 1.5 / (math.sqrt(math.pi / 2) * m[2])
            r.update(CT_meas=m[1], CP_meas=m[2], FM_meas=fm_m, eCT=pct(r["CT"], m[1]), eCP=pct(r["CP"], m[2]),
                     eFM=r["FM"] - fm_m)
            print("%-10s %-24s rpm %6.0f CT %.4f vs %.4f (%+.1f %%)  CP %.4f vs %.4f (%+.1f %%)  FM %.3f vs %.3f" % (
                prop, r["case"], abs(r["rpm"]), r["CT"], m[1], r["eCT"], r["CP"], m[2], r["eCP"], r["FM"], fm_m))
        out["validation"][prop] = res
    if CASES.get("extra"):
        print("## extra")
        out["extra"] = []
        for c in [c for c in CASES["extra"] if done(c)]:
            r = case_result(c)
            m = measured(r["prop"], abs(r["rpm"])) if PROPS[r["prop"]]["static"] else None
            if m:
                r.update(CT_meas=m[1], CP_meas=m[2], eCT=pct(r["CT"], m[1]), eCP=pct(r["CP"], m[2]))
            print(json.dumps({k: r[k] for k in r if k not in ("T_log",)}))
            out["extra"].append(r)
    if CASES.get("sweep"):
        print("## gf2015 sweep")
        res = sorted([case_result(c) for c in CASES["sweep"] if done(c)], key=lambda r: abs(r["rpm"]))
        with open(os.path.join(DATA, "sweep_gf2015.csv"), "w") as f:
            f.write("rpm,thrust_N,power_W,CT,CP,FM\n")
            for r in res:
                f.write("%.1f,%.6f,%.6f,%.6f,%.6f,%.4f\n" % (abs(r["rpm"]), r["T"], r["P"], r["CT"], r["CP"], r["FM"]))
                print("%-24s rpm %6.0f T %.4f N P %.3f W CT %.4f CP %.4f FM %.3f" % (
                    r["case"], abs(r["rpm"]), r["T"], r["P"], r["CT"], r["CP"], r["FM"]))
        Th = CASES.get("hover_thrust", 0.298)
        for a, b in zip(res[:-1], res[1:]):
            if (a["T"] - Th) * (b["T"] - Th) <= 0:
                # CT and CP linear in rpm between the bracketing runs, T = CT rho n^2 D^4 solved for 0.298 N
                ra, rb, D = abs(a["rpm"]), abs(b["rpm"]), 2 * a["R"]
                rpm = ra + (Th - a["T"]) / (b["T"] - a["T"]) * (rb - ra)
                for _ in range(50):
                    f = (rpm - ra) / (rb - ra)
                    ct = a["CT"] + f * (b["CT"] - a["CT"])
                    rpm = 60 * math.sqrt(Th / (ct * RHO * D ** 4))
                f = (rpm - ra) / (rb - ra)
                ct = a["CT"] + f * (b["CT"] - a["CT"])
                cp = a["CP"] + f * (b["CP"] - a["CP"])
                rpm_lin = ra + (Th - a["T"]) / (b["T"] - a["T"]) * (rb - ra)
                n = rpm / 60
                P = cp * RHO * n ** 3 * D ** 5
                fm = ct ** 1.5 / (math.sqrt(math.pi / 2) * cp)
                T_ct = ct * RHO * n ** 2 * D ** 4
                print("hover T %.3f N: rpm %.0f, CT %.4f, CP %.4f, P %.3f W, FM %.3f (T check %.4f N; T linear in rpm "
                      "gives %.0f rpm)" % (Th, rpm, ct, cp, P, fm, T_ct, rpm_lin))
                out["hover"] = dict(T=Th, rpm=rpm, CT=ct, CP=cp, P=P, FM=fm, T_from_CT=T_ct, rpm_linear_T=rpm_lin)
        out["sweep"] = res
    for k in ("mesh",):
        for r in out[k]:
            r.pop("T_log", None)
    json.dump(out, open(os.path.join(ROOT, "summary.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
