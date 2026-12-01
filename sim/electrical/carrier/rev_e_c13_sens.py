#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e: what the MaixCAM pin rests on (c13 sensitivity, ngspice).

The worst point of c13 (2.5 W, 24 A locked, 4.90 V, XIAO and MaixCAM steps together) and the braking case, one change at a time:
lead loop 15 and 7.5 nH, MaixCAM input capacitance, a capacitor added at the MaixCAM end of the J6 lead, Q10's Ciss, temperature, and the
regulator fed from the Matrix pads of a 3.30 V cell at 24 A instead of from 3.30 V.
Writes out/rev_e_c13_sens.log and RESULTS_rev_e_sens.md. Design calculation only. Run from sim/electrical/carrier.
"""
import os
import re
import subprocess

import rev_e_c13_gen as G

CASES = [  # label, lead loop nH, MaixCAM capacitance F, added capacitance F, Ciss factor, temperature C, regulator fed from the real pads of a 3.30 V cell
    ("As c13", "15", 10e-6, 0, 1.0, 0, 0), ("Lead 7.5 nH", "7.5", 10e-6, 0, 1.0, 0, 0),
    ("Q10 Ciss +40 %", "15", 10e-6, 0, 1.4, 0, 0), ("85 C", "15", 10e-6, 0, 1.0, 85, 0), ("3.30 V cell through the real pads", "15", 10e-6, 0, 1.0, 0, 1),
    ("3.30 V cell through the real pads and Q10 Ciss +40 %", "15", 10e-6, 0, 1.4, 0, 1),
    ("Q10 Ciss +40 %, lead 7.5 nH", "7.5", 10e-6, 0, 1.4, 0, 0), ("85 C, lead 7.5 nH", "7.5", 10e-6, 0, 1.0, 85, 0),
    ("3.30 V cell through the real pads, lead 7.5 nH", "7.5", 10e-6, 0, 1.0, 0, 1),
    ("3.30 V cell through the real pads and Q10 Ciss +40 %, lead 7.5 nH", "7.5", 10e-6, 0, 1.4, 0, 1),
    ("MaixCAM 4.7 uF", "15", 4.7e-6, 0, 1.0, 0, 0), ("MaixCAM 4.7 uF, lead 7.5 nH", "7.5", 4.7e-6, 0, 1.0, 0, 0),
    ("MaixCAM 4.7 uF, 10 uF added at its end, lead 7.5 nH", "7.5", 4.7e-6, 10e-6, 1.0, 0, 0),
    ("MaixCAM 2.2 uF, 10 uF added at its end, lead 7.5 nH", "7.5", 2.2e-6, 10e-6, 1.0, 0, 0),
]


def main():
    G.rail(), G.feed()
    rail = open(os.path.join(G.HERE, "net", "rev_e_rail_bounce.inc")).read()
    mod = open(os.path.join(G.HERE, "net", "rev_e_models.inc")).read()
    rows, log = [], []
    for k, (lab, nh, cm, ca, ci, tc, pads) in enumerate(CASES):
        r = rail.replace("Cmx    mx    0     10u", f"Cmx    mx    0     {cm:.3e}" + (f"\nCadd   mx    cad   {ca:.3e}\nRadd   cad   0     10m" if ca else ""))
        assert r != rail or cm == 10e-6
        m = mod.replace("Cgs=590p Cgdmax=55p Cgdmin=55p", f"Cgs={590 * ci:.0f}p Cgdmax={55 * ci:.0f}p Cgdmin={55 * ci:.0f}p")
        G.write("net/_sens_rail.inc", r), G.write("net/_sens_models.inc", m)
        fn = "_sens.cir"
        G.deck(fn, lab, [G.case(f"s{k}", md, "4.90", 1.2) for md in ("locked", "braking")],
               path="rev_e_path_split_e.inc" if nh == "15" else f"rev_e_path_split_e_{nh}n.inc")
        t = open(os.path.join(G.HERE, fn)).read()
        t = t.replace("net/rev_e_rail_bounce.inc", "net/_sens_rail.inc").replace("net/rev_e_models.inc", "net/_sens_models.inc").replace(".temp 0", f".temp {tc}")
        if pads:
            assert t.count("Vpadr  padr  mgnd  3.30") == 1 and t.count("voc1=3.60 voc2=3.60") == 1
            t = t.replace("Vpadr  padr  mgnd  3.30", "Epadr  padr  mgnd  pad  mgnd  1").replace("voc1=3.60 voc2=3.60", "voc1=3.30 voc2=3.30")
        G.write(fn, t)
        o = subprocess.run(["/opt/homebrew/bin/ngspice", "-b", fn], cwd=G.HERE, capture_output=True, text=True).stdout
        v = {}
        for ln in o.splitlines():
            if ln.startswith("result:"):
                log.append(f"{lab}: {ln}")
                md = ln.split(";")[1].strip()
                v[md] = {a: float(b) for a, b in re.findall(r"(\w+)=([-+0-9.eE]+)", ln)}
        rows.append((lab, v))
        print(lab, {a: round(b["mxmin"], 3) for a, b in v.items()}, {a: round(b["flmin"], 3) for a, b in v.items()}, flush=True)
    for f in ("net/_sens_rail.inc", "net/_sens_models.inc", "_sens.cir"):
        os.remove(os.path.join(G.HERE, f))
    G.write("out/rev_e_c13_sens.log", "\n".join(log) + "\n")
    o = ["# Release e: what the MaixCAM pin rests on (c13 sensitivity)", "", "Design calculation, ngspice, from c13's worst point (2.5 W, 4.90 V set point, XIAO and MaixCAM steps together), transistor model Q3906_NXP (LTspice standard.bjt 2N3906, NXP). `rev_e_c13_sens.py`. Nothing is measured. The release e build before 30 November quoted the same cases on another transistor model.", "",
         "| Case | MaixCAM pin lowest V, 24 A locked | Braking 24 A | Margin to 4.40 V, the worse | Flow pin lowest V, locked / braking |", "|---|---|---|---|---|"]
    for lab, v in rows:
        a, b = v["locked"], v["braking"]
        o.append(f"| {lab} | {a['mxmin']:.3f} | {b['mxmin']:.3f} | {min(a['mxmin'], b['mxmin']) - 4.4:+.3f} | {a['flmin']:.3f} / {b['flmin']:.3f} |")
    G.write("RESULTS_rev_e_sens.md", "\n".join(o + [""]))


main()
