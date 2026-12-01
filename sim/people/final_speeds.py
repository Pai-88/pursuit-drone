"""Contact speeds of the final build from the saved flight-simulation rows. Reads only; nothing is rerun.

    python3 -B sim/people/final_speeds.py

mc/runs: 300 draws a case, 29 Nov companion, no rear sensor. ff/runs: draws 401 to 440, two laws, 1.6 m/s walker; kb0 is
the code before the keep-out brake (its no-rear rows stand for the current code: the no-rear output is bit-identical,
RESULTS_rear.md section 7), kbC the code as built. Contact = plan range 0.30 m or less in the air (q_hit); closing speed =
range rate over 5 samples at that instant (ff_run.m q_hit_close). Writes out_final/speeds.json and speeds.csv.
"""
import collections, csv, glob, json, os, sys
import numpy as np
csv.field_size_limit(10 ** 8)
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "simulink"); OUT = os.path.join(H, "out_final")
os.makedirs(OUT, exist_ok=True)


def parse(s):
    for a, b in (("true", "True"), ("false", "False"), ("null", "None"), ("NaN", "None"), ("Inf", "None")):
        s = s.replace(a, b)
    return eval(s, {"__builtins__": {}}, {"True": True, "False": False, "None": None})


ff = collections.defaultdict(list)
for fn in sorted(glob.glob(os.path.join(R, "ff/runs/kb[0C]_w*.csv"))):
    for r in csv.reader(open(fn)):
        if r[1].startswith("q_"):
            ff[(r[0], r[1], r[2][-1])].append(parse(r[-1]))
mc = collections.defaultdict(list)
for fn in sorted(glob.glob(os.path.join(R, "mc/runs/runs_w*.csv"))):
    for r in csv.reader(open(fn)):
        if int(r[0]) > 0:
            mc[r[1]].append(parse(r[-1]))


def stat(x):
    x = np.array([v for v in x if v is not None], float)
    return {"n": len(x), "median": float(np.median(x)), "p95": float(np.percentile(x, 95)), "max": float(x.max()), "min": float(x.min())}


rows = {}
for k in sorted(ff):
    L = ff[k]; h = [d for d in L if d["q_hit"]]
    rows["/".join(k)] = {"runs": len(L), "reached": len(h), "close": stat([d["q_hit_close"] for d in h]),
                         "own_vn_at_contact": stat([d["q_hit_vn"] for d in h]), "vback": stat([d["vback"] for d in L]),
                         "descending_at_contact": int(sum(d["q_hit_mode"] == 3 for d in h)), "wall_contact": int(sum(bool(d["back_contact"]) for d in L))}


def m(case, key):
    return stat([d.get(key) for d in mc[case + "_go"] + mc[case + "_b"]])


M = {"s13_vback": m("s13_walkat_norear", "vback_max"), "s13_touchdown": m("s13_walkat_norear", "touchdown_speed"),
     "s13_closest": m("s13_walkat_norear", "closest_to_person"), "s14_speed": m("s14_charge", "speed_max"), "s11_speed": m("s11_follow", "speed_max"),
     "s08_touchdown": m("s08_range_100cm", "touchdown_speed"), "s04_touchdown": m("s04_link_100cm", "touchdown_speed")}
pool = lambda ks: [d for k in ks for d in ff[k] if d["q_hit"]]
cl = lambda ks: stat([d["q_hit_close"] for d in pool(ks)])
nr, wl, op = cl([("kb0", q, "N") for q in ("q_E", "q_A", "q_B")]), cl([("kbC", q, "R") for q in ("q_A", "q_B")]), cl([("kbC", "q_E", "R")])
vb = stat([d["vback"] for q in ("q_E", "q_A", "q_B") for d in ff[("kbC", q, "R")]])
W = 1.6                                                        # m/s, walker of s13 and q
cases = [
    ("walk_norear", "walk-in, no rear sensor (as ordered), all rooms", "sim", "guard", nr["median"], nr["max"]),
    ("walk_rear_wall", "walk-in, rear sensor, wall 1.0 or 1.5 m behind, as built", "sim", "guard", wl["median"], wl["max"]),
    ("walk_rear_open", "walk-in, rear sensor, open room, as built", "sim", "guard", op["median"], op["max"]),
    ("back_norear", "drift back into a standing person, no rear sensor", "sim", "guard", M["s13_vback"]["p95"], M["s13_vback"]["max"]),
    ("back_rear", "backing into a standing person the rear does not see", "sim", "guard", vb["median"], vb["max"]),
    ("back_rear_walk", "same, that person walking in at 1.6 m/s", "calc", "guard", vb["median"] + W, vb["max"] + W),
    ("blind_cap", "front blind: 0.3 m/s cap; upper, person walking in at 1.6 m/s", "calc", "guard", 0.3, 0.3 + W),
    ("charge", "fastest approach the shield passes, no stop made (s14 speed)", "sim", "guard", M["s14_speed"]["median"], M["s14_speed"]["max"]),
    ("follow", "fastest own speed in s11 follow", "sim", "guard", M["s11_speed"]["median"], M["s11_speed"]["max"]),
    ("rangeloss", "range-loss touchdown from 1.0 m (s08)", "sim", "foot", M["s08_touchdown"]["median"], M["s08_touchdown"]["max"]),
    ("linkloss", "link-loss touchdown from 1.0 m (s04)", "sim", "foot", M["s04_touchdown"]["median"], M["s04_touchdown"]["max"])]
json.dump({"cases": [dict(id=a, label=b, tag=t, kind=k, v=[v1, v2]) for a, b, t, k, v1, v2 in cases], "ff": rows, "mc": M},
          open(os.path.join(OUT, "speeds.json"), "w"), indent=1)
for k, v in rows.items():
    print(k, v["runs"], v["reached"], {a: round(b, 2) for a, b in v["close"].items()}, "vback max %.2f" % v["vback"]["max"])
for k, v in M.items():
    print(k, {a: round(b, 3) for a, b in v.items()})
