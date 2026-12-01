"""r3 against r5: read both studies' post files (work/ and work_r5/) and print the comparison tables of RESULTS_r5.md.

    python3 compare_r5.py            (after post.py has run for both variants with the same region labels)

Reading only; every number is a CalculiX result or arithmetic on one (strength / stress).
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
W = {"r3": os.path.join(HERE, "work"), "r5": os.path.join(HERE, "work_r5")}
LOW = {"inplane": 39.0, "across": 20.0, "shear": 20.0}
CEN = {"inplane": 45.0, "across": 27.0, "shear": 27.0}


def J(v, name):
    return json.load(open(os.path.join(W[v], name)))


def sf(key, s):
    return LOW[key] / s, CEN[key] / s


def region(v, case, n, reg, key):
    if case == "flight":
        d = J(v, "post_flight_L3.json")[f"n{n}"]["by_region"]
    else:
        d = J(v, f"post_{case}_L3.json")["by_region"]
    return d.get(reg, {}).get(key)


def main():
    out = {}
    rows = []
    for v in ("r3", "r5"):
        for n, lab in ((1, "hover"), (2, "2 g"), (3, "3x burst")):
            for reg in ("spoke root at hub", "spoke root at duct wall", "spokes", "hub disc", "duct wall"):
                for key in ("inplane", "across", "shear", "von_mises"):
                    r = region(v, "flight", n, reg, key)
                    if r:
                        out[(v, lab, reg, key)] = r
        for case in ("corner_eq", "flat_eq"):
            for reg in ("spoke root at hub", "spoke root at duct wall", "spokes", "hub disc", "duct wall", "upper body and cap seat", "tray boss"):
                for key in ("inplane", "across", "shear", "von_mises"):
                    r = region(v, case, 0, reg, key)
                    if r:
                        out[(v, case, reg, key)] = r
    for k, r in sorted(out.items()):
        print(k, round(r["hot_MPa"], 3), round(r["peak_MPa"], 3), r["at"], r["motor"])
    # submodel spoke root at the hub and ligament, S1 to S3
    for v in ("r3", "r5"):
        for case, m in (("hover", 2), ("burst", 2), ("corner", 3), ("flat", 2), ("preload", 2)):
            line = []
            for s in ("S1", "S2", "S3"):
                fn = os.path.join(W[v], f"post_sub{m}_{s}_{case}_L3.json")
                if not os.path.exists(fn):
                    line.append(None)
                    continue
                d = json.load(open(fn))
                root = d.get("spoke_root_at_hub", {})
                lig = max(d["ligaments"], key=lambda l: l["inplane"]["peak_MPa"])
                line.append({"root_inplane_hot": root.get("inplane", {}).get("hot_0p1mm3_MPa"),
                             "root_inplane_peak": root.get("inplane", {}).get("peak_MPa"),
                             "root_vm_hot": root.get("von_mises", {}).get("hot_0p1mm3_MPa"),
                             "root_vm_peak": root.get("von_mises", {}).get("peak_MPa"),
                             "root_across_hot": root.get("across", {}).get("hot_0p1mm3_MPa"),
                             "lig_inplane_peak": lig["inplane"]["peak_MPa"],
                             "lig_vm_peak": max(l["von_mises"]["peak_MPa"] for l in d["ligaments"]),
                             "lig_across_min": min(l["across_min"]["peak_MPa"] for l in d["ligaments"])})
            print("SUB", v, case, json.dumps(line))
    # global convergence of the spoke root at the hub (hover)
    for v in ("r3", "r5"):
        for t in ("L1", "L2", "L3"):
            fn = os.path.join(W[v], f"post_flight_{t}.json")
            if os.path.exists(fn):
                br = json.load(open(fn))["n1"]["by_region"]
                r = br.get("spoke root at hub", {})
                print("GLOB", v, t, {k: (round(r[k]["hot_MPa"], 3), round(r[k]["peak_MPa"], 3)) for k in ("inplane", "von_mises", "across") if k in r},
                      "duct root", {k: round(br["spoke root at duct wall"][k]["hot_MPa"], 3) for k in ("inplane", "across", "von_mises")} if "spoke root at duct wall" in br else None)
    for v in ("r3", "r5"):
        for t in ("L1", "L2", "L3"):
            fn = os.path.join(W[v], f"post_modal_motors_{t}.json")
            if os.path.exists(fn):
                el = [m["Hz"] for m in json.load(open(fn))["modes"] if m["Hz"] > 5]
                print("MODE", v, t, [round(x, 2) for x in el[:6]])


if __name__ == "__main__":
    main()
