"""Drop-test plan for a spare frame: the ladder of drops and the predicted heights, work/ladder.json (drop_ladder.m).

    python3 prep_ladder.py        (after drop_energy.py and drop_dynamic.py)

Predicted heights per attitude from both models (energy method and dynamic model; for the flat drop also the CalculiX
direct time integration, work/drop_T_flat.json, when it has been run) at the three strength levels: first yield (low
end of the strength range), first crack (central), crack near certain (high end). Yield and crack take the lowest
speed of the models, crack near certain the highest. Hard floors (tile on
concrete, a wood floor) are far stiffer than the frame (the frame's contacts are 1 to 60 N/mm; a floor under a 5 mm
foot is thousands), so both take the hard-floor prediction. On a foam mat each contact becomes the frame in series
with the foam, which lowers the force for a given speed by sqrt(k_series / k_frame) (energy method; est foam
stiffness under a foot or a lip, FOAM_K): the same stress needs a higher drop.
"""
import json
import math
import os

import numpy as np

import xcommon as x

G = 9.81
FOAM_K = {"foot": 10.0, "edge": 20.0}     # N/mm per contact on a 10 to 20 mm EVA mat (est)
ATT = {"flat": ("M_flat", "flat", "foot"), "one_guard": ("M_g1t10", "one_guard", "edge"),
       "corner": ("M_corner", "corner", "edge"), "nose": ("M_nose", "nose", "edge")}
LEVELS = ("low", "central", "high")
# the ladder (cm): about 1.2 to 1.25 times in speed per step; stop at the first crack
FLAT = [0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.4, 8.0, 10.7, 15.0]
EDGE = [0.25, 0.4, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0]
PLAN = [
    ("A1", "foam mat", "flat", "flat", [1.0, 2.0, 4.0]),
    ("A2", "wood floor", "flat", "flat", FLAT),
    ("A3", "wood floor", "one guard first", "one_guard", [1.0, 1.5, 2.0, 3.0, 4.0, 6.4, 8.0, 10.7]),
    ("A4", "wood floor", "corner first", "corner", EDGE),
    ("A5", "wood floor", "nose first", "nose", EDGE),
    ("B1", "tile", "flat", "flat", [0.75, 0.75, 0.75, 1.0, 1.0, 1.0, 1.5, 2.0, 3.0]),
    ("B2", "tile, soft feet", "flat", "soft", [2.0, 4.0, 6.4, 6.4, 6.4, 10.7, 10.7, 10.7, 15.0, 20.0]),
]


def h_cm(v):
    return v * v / (2 * G) * 100.0


def main():
    E = x.jload("drop_energy.json")
    st = E["strength_MPa"]
    out = {"attitudes": {}, "plan": [], "ceiling_cm": {"0.5 m": [h_cm(1.10), h_cm(1.14)],
                                                       "1.0 m": [h_cm(1.42), h_cm(1.47)]}}
    for a, (case, ekey, kind) in ATT.items():
        D = x.jload(f"drop_dyn_{case}.json")
        rec = {}
        for meth in ("energy", "dynamic"):
            for lv in LEVELS:
                if meth == "dynamic":
                    s = {k: D["hot_per_mps"][k]["MPa"] for k in ("inplane", "across", "shear")}
                    v = min(st["inplane"][lv] / s["inplane"], st["across"][lv] / s["across"],
                            st["across"][lv] / s["shear"])
                else:
                    v = E["attitudes"][ekey]["summary"][lv]["speed_mps"]
                    if a == "one_guard":
                        # the first impact on the guard edge alone (closed form at 10 deg)
                        g = E["one_guard_first_impact"]["10.0"]["hot_per_mps"]
                        v = min(st["inplane"][lv] / g["inplane"], st["across"][lv] / g["across"],
                                st["across"][lv] / g["shear"])
                rec[f"{meth}_{lv}_mps"] = v
                rec[f"{meth}_{lv}_cm"] = h_cm(v)
        meths = ["energy", "dynamic"]
        if a == "flat" and os.path.exists(os.path.join(x.WORK, "drop_T_flat.json")):
            T = x.jload("drop_T_flat.json")
            s = {k: T["hot_per_mps"][k]["MPa"] for k in ("inplane", "across", "shear")}
            for lv in LEVELS:
                v = min(st["inplane"][lv] / s["inplane"], st["across"][lv] / s["across"], st["across"][lv] / s["shear"])
                rec[f"direct_{lv}_mps"] = v
                rec[f"direct_{lv}_cm"] = h_cm(v)
            meths.append("direct")
        lo = min(rec[f"{m}_low_mps"] for m in meths)
        mid = min(rec[f"{m}_central_mps"] for m in meths)
        hi = max(rec[f"{m}_high_mps"] for m in meths)
        rec.update(yield_mps=lo, crack_mps=mid, certain_mps=hi, yield_cm=h_cm(lo), crack_cm=h_cm(mid),
                   certain_cm=h_cm(hi))
        # the frame stiffness at the contact (energy method) and the foam factor
        k_frame = {"flat": E["stiffness_N_per_mm"]["flat_per_foot"], "one_guard": E["stiffness_N_per_mm"]["guard_edge_axial"],
                   "corner": E["stiffness_N_per_mm"]["corner"], "nose": E["stiffness_N_per_mm"]["nose_per_guard"]}[a]
        kf = FOAM_K[kind]
        k_s = 1.0 / (1.0 / k_frame + 1.0 / kf)
        fac = math.sqrt(k_s / k_frame)
        rec.update(k_frame_N_per_mm=k_frame, k_foam_N_per_mm=kf, foam_force_factor=fac,
                   foam_crack_cm=rec["crack_cm"] / fac ** 2, foam_yield_cm=rec["yield_cm"] / fac ** 2)
        out["attitudes"][a] = rec
    # soft feet: a foot of about 8 N/mm in series with each frame foot (energy method), est
    kf = E["stiffness_N_per_mm"]["flat_per_foot"]
    k_soft = 8.0
    fac = math.sqrt((1.0 / (1.0 / kf + 1.0 / k_soft)) / kf)
    fl = out["attitudes"]["flat"]
    out["soft_feet"] = {"k_foot_N_per_mm": k_soft, "force_factor": fac,
                        "yield_cm": h_cm(fl["energy_low_mps"] / fac), "crack_cm": h_cm(fl["energy_central_mps"] / fac),
                        "certain_cm": h_cm(fl["energy_high_mps"] / fac),
                        "crack_mps": fl["energy_central_mps"] / fac}
    for code, surf, att, key, hs in PLAN:
        if key == "soft":
            pred = [out["soft_feet"]["yield_cm"], out["soft_feet"]["crack_cm"], out["soft_feet"]["certain_cm"]]
        else:
            r = out["attitudes"][key]
            if surf == "foam mat":
                pred = [r["foam_yield_cm"], r["foam_crack_cm"], r["certain_cm"] / r["foam_force_factor"] ** 2]
            else:
                pred = [r["yield_cm"], r["crack_cm"], r["certain_cm"]]
        out["plan"].append({"code": code, "surface": surf, "attitude": att, "heights_cm": hs,
                            "speeds_mps": [math.sqrt(2 * G * h / 100.0) for h in hs],
                            "predicted_yield_crack_certain_cm": pred})
    x.jdump(out, "ladder.json")
    for a, r in out["attitudes"].items():
        x.log(a, "yield %.1f cm, crack %.1f cm, certain %.1f cm; foam crack %.1f cm" % (
            r["yield_cm"], r["crack_cm"], r["certain_cm"], r["foam_crack_cm"]))
    x.log("soft feet", out["soft_feet"])


if __name__ == "__main__":
    main()
