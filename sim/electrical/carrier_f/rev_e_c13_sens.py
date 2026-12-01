#!/usr/bin/env python3
"""PURSUIT-1 carrier, release f: what the MaixCAM pin rests on (c13 sensitivity, ngspice).

The worst point of c13 (2.5 W, 24 A locked, 4.90 V, XIAO and MaixCAM steps together) and the braking case, one change at a time:
lead loop 15 and 7.5 nH, MaixCAM input capacitance, a capacitor added at the MaixCAM end of the J6 lead, Q10's Ciss, temperature, and the
regulator fed from the Matrix pads of a 3.30 V cell at 24 A instead of from 3.30 V.
Writes out/sens.log. Design calculation only. Run from sim/electrical/carrier.
"""
import os
import re
import subprocess

import rev_e_c13_gen as G

CASES = [  # label, lead nH, MaixCAM F, added F, Ciss factor, temperature C, real pads of a 3.30 V cell; run at 15, 25 and 35 nH of 5 V link
    ("As c13", "7.5", 10e-6, 0, 1.0, 0, 0), ("Q10 Ciss +40 %", "7.5", 10e-6, 0, 1.4, 0, 0), ("85 C", "7.5", 10e-6, 0, 1.0, 85, 0),
    ("3.30 V cell through the real pads", "7.5", 10e-6, 0, 1.0, 0, 1), ("3.30 V cell through the real pads and Q10 Ciss +40 %", "7.5", 10e-6, 0, 1.4, 0, 1),
    ("MaixCAM 4.7 uF", "7.5", 4.7e-6, 0, 1.0, 0, 0), ("MaixCAM 4.7 uF, 10 uF added at its end", "7.5", 4.7e-6, 10e-6, 1.0, 0, 0),
    ("MaixCAM 2.2 uF, 10 uF added at its end", "7.5", 2.2e-6, 10e-6, 1.0, 0, 0),
    ("As c13", "15", 10e-6, 0, 1.0, 0, 0), ("Q10 Ciss +40 %", "15", 10e-6, 0, 1.4, 0, 0), ("85 C", "15", 10e-6, 0, 1.0, 85, 0),
    ("3.30 V cell through the real pads", "15", 10e-6, 0, 1.0, 0, 1), ("3.30 V cell through the real pads and Q10 Ciss +40 %", "15", 10e-6, 0, 1.4, 0, 1), ("MaixCAM 4.7 uF", "15", 4.7e-6, 0, 1.0, 0, 0),
]
CASES = [(*c, lw) for c in CASES for lw in (15, 25, 35)]


def one(a):
    k, (lab, nh, cm, ca, ci, tc, pads, lw) = a
    r = RAIL.replace("Cmx    mx    0     10u", f"Cmx    mx    0     {cm:.3e}" + (f"\nCadd   mx    cad   {ca:.3e}\nRadd   cad   0     10m" if ca else ""))
    m = MOD.replace("Cgs=590p Cgdmax=55p Cgdmin=55p", f"Cgs={590 * ci:.0f}p Cgdmax={55 * ci:.0f}p Cgdmin={55 * ci:.0f}p")
    assert (ci == 1.0) or m != MOD
    G.write(f"net/_sr{k}.inc", r), G.write(f"net/_sm{k}.inc", m)
    fn = f"_sens{k}.cir"
    t = DECK[k].replace("net/rev_e_rail_bounce.inc", f"net/_sr{k}.inc").replace("net/rev_e_models.inc", f"net/_sm{k}.inc").replace(".temp 0", f".temp {tc}")
    if pads:
        assert t.count("Vpadr  padr  mgnd  3.30") == 1 and t.count("voc1=3.60 voc2=3.60") == 1
        t = t.replace("Vpadr  padr  mgnd  3.30", "Epadr  padr  mgnd  pad  mgnd  1").replace("voc1=3.60 voc2=3.60", "voc1=3.30 voc2=3.30")
    G.write(fn, t)
    o = subprocess.run(["/opt/homebrew/bin/ngspice", "-b", fn], cwd=G.HERE, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1"}).stdout
    if "mxmin= " in o:      # the first step stalled: a 1e-14 F shunt per node and gmin 1e-11, as c14 and the LTspice decks
        G.write(fn, t.replace(".options method=gear", ".options cshunt=1e-14 gmin=1e-11 method=gear")); print("shunt", a, flush=True)
        o = subprocess.run(["/opt/homebrew/bin/ngspice", "-b", fn], cwd=G.HERE, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1"}).stdout
    for f in (f"net/_sr{k}.inc", f"net/_sm{k}.inc", fn): os.remove(os.path.join(G.HERE, f))
    return [f"{lab}; lead {nh}; link {lw}; {l[7:]}" for l in o.splitlines() if l.startswith("result:")]


RAIL = open(os.path.join(G.HERE, "net", "rev_e_rail_bounce.inc")).read()
MOD = open(os.path.join(G.HERE, "net", "rev_e_models.inc")).read()
DECK = {}
for k, c in enumerate(CASES):
    G.LW5 = c[-1] * 1e-9
    G.deck("_s.cir", c[0], [G.case(f"s{k}", md, "4.90", 1.2) for md in ("locked", "braking")], path="rev_e_path_split_e.inc" if c[1] == "15" else f"rev_e_path_split_e_{c[1]}n.inc")
    DECK[k] = open(os.path.join(G.HERE, "_s.cir")).read()
os.remove(os.path.join(G.HERE, "_s.cir"))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex:
    G.write("out/sens.log", "\n".join(x for r in ex.map(one, enumerate(CASES)) for x in r) + "\n")
