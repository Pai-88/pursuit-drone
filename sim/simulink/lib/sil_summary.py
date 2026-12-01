"""Read the scenario results (out/sil*/*.json) and print the comparison tables for RESULTS_final_build.md.

python3 -I sim/simulink/lib/sil_summary.py [final_dir] [frameB_dir] [prev_dir]
Reads results only; runs nothing.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = {
    1: ["peak_z", "hold_max_err", "t_handover"], 2: ["peak", "err08", "errceil", "err05"], 3: ["peak_z", "flew"],
    4: ["hold_after", "hold_s", "touchdown_speed"], 5: ["max_dev", "landed"],
    6: ["hold_s", "touchdown_speed", "hold_drift_m"],
    7: ["cap_delay", "land_delay", "hold_err_before_land", "touchdown_speed", "q0_mAh"],
    8: ["touchdown_speed", "peak_after", "z_before"], 9: ["handback_after", "pilot_after"],
    10: ["max_h", "peak_on", "peak_off", "thr_exc_on"], 11: ["frac_inside", "range_min", "walk_mean"],
    12: ["lean_max_deg", "speed_last3", "travel_m", "hold_s"], 13: ["wall_clear_min", "forward_inside_15", "range_min"],
    14: ["wall_clear_min", "speed_max"], 15: ["hold_after", "t_stale"], 16: ["hold_after", "hold_s", "touchdown_speed"],
    17: ["rise", "left_follow_after"], 18: ["v_forward_max", "travel"], 19: ["ve_trim_end", "ve_draft"],
    20: ["range_min", "pitch_max_during"], 21: ["interlock_reason", "max_h"],
    22: ["yaw_rate_mean_dps", "vy_flow_mean_ms", "vy_cg_mean_ms", "roll_cmd_max_deg", "drift_max_m", "drift_end_m"],
    23: ["pitch_cmd_peak_deg", "pitch_cmd_peak_after_s", "first_hold_after_s", "feet_hold_after_s", "posture_after_s",
         "aircraft_pitch_peak_deg", "range_min", "closing_m"],
}


def load(d):
    out = {}
    if not d or not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            with open(os.path.join(d, f)) as fh:
                r = json.load(fh)
            out[r["id"]] = r
    return out


def fmt(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if v is None:
        return "-"
    if isinstance(v, (int, float)):
        if isinstance(v, float) and not math.isfinite(v):
            return "NaN"
        a = abs(v)
        if a >= 100:
            return "%.0f" % v
        if a >= 10:
            return "%.1f" % v
        return "%.3g" % v
    return str(v)


def main():
    a = sys.argv[1:] + [None] * 4
    fin = load(a[0] or os.path.join(HERE, "out", "sil"))
    base = load(a[1] or os.path.join(HERE, "out", "sil_frameB"))
    prev = load(a[2] or os.path.join(HERE, "out", "sil_prev_20261122"))
    cross = load(a[3] or os.path.join(HERE, "out", "sil_frameB_lib1123"))
    ids = sorted(set(fin) | set(base), key=lambda k: (int(k[1:3]), k))
    hdr = "Metrics A / B (sim)" if os.environ.get("SIL_SUMMARY_AB") == "1" else "Metrics A / C / B (sim)"
    print("| Case | 22 Nov record | A: frame B, 22 Nov library | C: frame B, 23 Nov library | B: final build | "
          "%s |" % hdr)
    print("|---|---|---|---|---|---|")
    n = {"A": [0, 0], "B": [0, 0], "C": [0, 0]}

    def pf(r):
        return "-" if r is None else ("pass" if r["pass"] else "FAIL")
    for i in ids:
        f, b, p, c = fin.get(i), base.get(i), prev.get(i), cross.get(i)
        sc = (f or b)["scenario"]
        existing = i in base
        for key, r in (("A", b), ("B", f), ("C", c)):
            if r and existing:
                n[key][0 if r["pass"] else 1] += 1
        parts = []
        two = os.environ.get("SIL_SUMMARY_AB") == "1"      # A and B only (when C equals A everywhere)
        for k in KEYS.get(sc, []):
            vals = [fmt(r["metrics"].get(k)) if r else "-" for r in ((b, f) if two else (b, c, f))]
            if any(v != "-" for v in vals):
                parts.append("%s %s" % (k, " / ".join(vals)))
        if f:
            parts.append("I_peak_A %s" % fmt(f["metrics"].get("I_peak_A")))
        print("| %s | %s | %s | %s | %s | %s |" % (i, pf(p), pf(b), pf(c), pf(f), "; ".join(parts)))
    print()
    for k in ("A", "C", "B"):
        print("existing set (ids in A): %s %d pass %d fail" % (k, n[k][0], n[k][1]))
    for x, y, name in ((base, cross, "A to C (library)"), (cross, fin, "C to B (plant)"), (base, fin, "A to B")):
        flips = [i for i in ids if i in x and i in y and x[i]["pass"] != y[i]["pass"]]
        print(name + ":", ", ".join("%s (%s to %s)" % (i, pf(x[i]), pf(y[i])) for i in flips) or "none")


if __name__ == "__main__":
    main()
