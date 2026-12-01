#!/usr/bin/env python3
"""PURSUIT-1 carrier release f: ngspice runs, 4 at a time. Writes decks and out/*.log (result lines only). Design calculation only."""
import os, re, subprocess, time, csv
from concurrent.futures import ThreadPoolExecutor
import rev_e_c13_gen as G
H = G.HERE; NG = "/opt/homebrew/bin/ngspice"; jobs = []
def add(n): jobs.append(n)
G.rail(); G.feed()
P7, P15 = "rev_e_path_split_e_7.5n.inc", "rev_e_path_split_e.inc"
tend = {"locked": 1.2, "drifting": 2.0, "braking": 1.2}
def d(name, cases, lw=25, **k):
    G.LW5 = lw * 1e-9; G.deck(name + ".cir", name, cases, **k); add(name)
for L, path in (("7", P7), ("15", P15)):
    for tag, ppk in (("w25", 2.5), ("a05", 0)):
        for m in G.MODES:                                                    # full release e matrix at 25 nH; 15 and 35 nH at 4.90 V
            d(f"c13f_{L}_{tag}_{m}_lw25", [G.case("fit", m, v, tend[m]) for v in G.SET], 25, ppk=ppk, path=path)
            for lw in (15, 35):
                d(f"c13f_{L}_{tag}_{m}_lw{lw}", [G.case("fit", m, "4.90", tend[m])], lw, ppk=ppk, path=path)
two = ("locked", "braking")
for nm, p, x in (("drawn", "path_f_drawn.inc", "kpn=0.29"), ("gnd7", "path_f_gnd_7.5n.inc", ""), ("gnd15", "path_f_gnd_15n.inc", ""), ("lead10", "rev_e_path_split_e_10n.inc", ""), ("lead22", "rev_e_path_split_e_22n.inc", "")):
    d("c13f_" + nm, [G.case(nm, m, "4.90", 1.2) for m in two], 25, path=p)
    if x:
        f = os.path.join(H, "c13f_" + nm + ".cir"); t = open(f).read(); assert "kpn=0.5" in t; open(f, "w").write(t.replace("kpn=0.5", x))
for tag, aq in (("m1", "1"), ("w", "0.46")):
    d("c13f_" + tag, [G.case("pair " + aq, m, "4.90", 1.2) for m in two], 25, aq=aq)
usb = ["Bus    0     mx    I = 5*min(1, max(0, (time - 0.4m)/50u))*(vusb - V(mx))"]
for aq, tag in (("0.46", "w"), ("2.2", "s")):
    d("c13f_usb_" + tag, [G.case(f"usb {vu} pair {aq}", m, vr, 1.6, (f"alterparam vusb = {vu}",)) for vu, vr in (("5.25", "4.90"), ("5.00", "4.90"), ("5.15", "5.10")) for m in two], 25, aq=aq, ppk=1.6, extra=usb + [".param vusb=5.25"])
# what-if on the 5 V link, 7.5 nH lead: a 24 AWG wire, a second 5 V pad 8 mm away, a ground wire twisted with the link (a second ground path)
def whatif(nm, rlk5, lw, sub=()):
    f = os.path.join(H, "c13f_" + nm + ".cir"); G.LW5 = lw * 1e-9
    rail = open(os.path.join(H, "net/rev_e_rail_bounce.inc")).read(); assert "rlk5=7.2m" in rail
    open(os.path.join(H, f"net/rail_{nm}.inc"), "w").write(rail.replace("rlk5=7.2m", f"rlk5={rlk5}m"))
    G.deck("c13f_" + nm + ".cir", nm, [G.case(nm, m, "4.90", 1.2) for m in two], path=P7)
    t = open(f).read().replace("rev_e_rail_bounce.inc", f"rail_{nm}.inc")
    for a, b in sub: assert a in t; t = t.replace(a, b)
    open(f, "w").write(t); add("c13f_" + nm)
whatif("awg24", 3.3, 25); whatif("pad2", 2.5, 8)
tw = open(os.path.join(H, "net", P7)).read(); assert "Lgw    gw1   gw2   80n" in tw
open(os.path.join(H, "net/path_f_twist.inc"), "w").write(tw.replace("Lgw    gw1   gw2   80n", "Lgw    gw1   gw2   31n"))
whatif("twist", 7.2, 31, [(P7, "path_f_twist.inc"), ("rgw=1e9", "rgw=8.4m"), (".options", "Ktw Lgw Llk5 0.6\n.options")])
for n in ("c6_fuse", "c7_bank", "c7b_bus", "rev_e_c11_c5loop", "rev_e_c12_back"): add(n)
# c12 at three link inductances
t = open(os.path.join(H, "rev_e_c12_feed.cir")).read()
for lw in (15, 25, 35): open(os.path.join(H, f"c12_feed_lw{lw}.cir"), "w").write(t.replace("lw5=25n", f"lw5={lw}n")); add(f"c12_feed_lw{lw}")
# c11 with the lead at 7.5 nH, c7 and c7b with a 7.5 nH lead
t = open(os.path.join(H, "rev_e_c11_c5loop.cir")).read(); open(os.path.join(H, "c11_lead7.cir"), "w").write(t.replace("rev_e_path_split_e.inc", P7)); add("c11_lead7")
open(os.path.join(H, "net/carrier_path_7n.inc"), "w").write(open(os.path.join(H, "net/carrier_path.inc")).read().replace("llink=15n", "llink=7.5n"))
for n in ("c7_bank", "c7b_bus"):
    open(os.path.join(H, n + "_7n.cir"), "w").write(open(os.path.join(H, n + ".cir")).read().replace("carrier_path.inc", "carrier_path_7n.inc")); add(n + "_7n")
def go(n):
    t0 = time.time(); o = subprocess.run([NG, "-b", n + ".cir"], cwd=H, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1"})
    r = [l for l in o.stdout.splitlines() if l.startswith("result")]
    open(os.path.join(H, "out", n + ".log"), "w").write("\n".join(r) + "\n"); print(n, len(r), f"{time.time() - t0:.0f}s", flush=True)
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, jobs))
