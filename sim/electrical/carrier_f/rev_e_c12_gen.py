#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e: the fitted MaixCAM feed (Q10, Q11, Q12, R10, R11) on the release e copper.

Writes rev_e_c12_feed.cir (ngspice, c8 transient), rev_e_c12_back.cir (ngspice, back-feed), their LTspice decks under lt/, and
net/rev_e_rail_fit.inc and net/rev_e_feed_fit.inc. No ground bounce here: c13 (rev_e_c13_gen.py) adds it and sets R10 and R11. Against the study decks (rev_e_c8_pfet, rev_e_c8bf_pfet): the branch copper is
the routed board's (copper_solve.py), and Q11's emitter taps the 5 V column, not Q10's drain, so it sits vos below it.
Design calculation only. Nothing here is a measurement. Run from sim/electrical/carrier.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
RCA = 3.70e-3                       # WP7 to F4, the F4 bridge, F4 to Q10 drain, routed copper, 35 um (calc, check_feed.py)
RCB = 3.76e-3 + 7.62e-3 + 80e-3 + 42.6e-3   # Q10 source to J6.2, J6.1 ground return, two SH contacts (spec), 2 x 100 mm 28 AWG
VOS = 3.9e-3                        # Q10 drain above Q11 emitter with the XIAO and flow loads on (calc, copper_solve.py)
# label: (aq3, peak MaixCAM W)
CASES = [("largest drop, Q12 20 mV strong", 2.2, 2.0), ("matched pair", 1.0, 2.0), ("largest drop, 2.5 W peak", 2.2, 2.5)]
SET = ["4.90", "5.00", "5.10"]
BACK = [("aircraft off, USB 5.25 V", "0", "4.90", "5.25"), ("aircraft on at 4.90 V, USB 5.25 V", "3.30", "4.90", "5.25"),
        ("aircraft on at 4.90 V, USB 5.00 V", "3.30", "4.90", "5.00"), ("aircraft on at 5.10 V, USB 5.15 V", "3.30", "5.10", "5.15"),
        ("aircraft on at 5.10 V, PC VBUS 5.00 V", "3.30", "5.10", "5.00"), ("aircraft on at 5.10 V, PC VBUS 4.75 V", "3.30", "5.10", "4.75"),
        ("aircraft on at 4.90 V, PC VBUS 4.75 V", "3.30", "4.90", "4.75")]
MEAS = [("v5min", "MIN V(v5) FROM=0.5m TO=14m"), ("mxmin", "MIN V(mx) FROM=0.5m TO=14m"), ("mxend", "FIND V(mx) AT=10.9m"),
        ("dfpk", "FIND V(df) AT=10.9m"), ("xvmin", "MIN V(xvin) FROM=0.5m TO=14m"), ("flmin", "MIN V(fl) FROM=0.5m TO=14m"),
        ("vgmax", "MAX V(vsg) FROM=0.5m TO=14m")]


def write(name, text):
    with open(os.path.join(HERE, name), "w") as f:
        f.write(text)


def main():
    rail = open(os.path.join(HERE, "net", "rev_e_rail.inc")).read()
    fit = re.sub(r"^\.param rca=25m rcb=147m$", f".param rca={RCA * 1e3:.2f}m rcb={RCB * 1e3:.2f}m", rail, flags=re.M)
    assert fit != rail
    b = "Rlk5   v5    vi5   {rlk5}"
    assert b in fit
    fit = fit.replace(b, "Rlk5   v5    vi5a  {rlk5-ltrser}\nLlk5   vi5a  vi5   {lw5}")
    write("net/rev_e_rail_fit.inc", "* Written by rev_e_c12_gen.py from net/rev_e_rail.inc: only rca and rcb differ (release e routed copper).\n" + fit)
    write("net/rev_e_feed_fit.inc", f"""* The fitted feed. Written by rev_e_c12_gen.py. Circuit as net/rev_e_feed_pfet.inc; Q11's emitter is tapped vos below Q10's drain.
Mfp    fa    g1    fk    AO3401A_W
Vos    fa    fe    {{vos}}
Q11    b1    b1    fe    Q3906_NXP
Q12    g1    b1    fk    Q3906_NXP {{aq3}}
R10    b1    0     680
R11    g1    0     3.3k
Cg1    g1    0     2p
Cb1    b1    0     2p
""")
    # ngspice, c8 transient
    L = ["PURSUIT-1 carrier release e: fitted MaixCAM feed, c8 worst transient (design calculation)",
         "* Run from sim/electrical/carrier: ngspice -b rev_e_c12_feed.cir",
         f".param lw5=25n ltrser=0 vpad=3.30 vref=5.00 fc5=10k dsel=1 t33=0 aq3=2.2 vos={VOS * 1e3:.1f}m ppk=2.0",
         ".include ../net/models.inc", ".include net/rev_e_models.inc", ".include net/rev_e_rail_fit.inc", ".include net/rev_e_feed_fit.inc",
         "Vpad   pad   0     {vpad}", "Vi33   i33n  0     PULSE(0.305 0.545 1m 10u 10u 2m 100)",
         "Vpm    pmn   0     PULSE(1.2 {ppk} 6m 10u 10u 5m 100)", "Bdf    df    0     V = V(fa) - V(fk)", "Rdf    df    0     1e6",
         "Bsg    vsg   0     V = V(fk) - V(g1)", "Rsg    vsg   0     1e6",
         ".options numdgt=7 itl1=1000 itl6=200 gminsteps=50", ".temp 0", ".control", "set noaskquit"]
    for i, (label, aq, p) in enumerate(CASES):
        for vr in SET:
            L += [f"alterparam aq3 = {aq}", f"alterparam ppk = {p}", f"alterparam vref = {vr}", "reset", "tran 1u 14m 0 1u"]
            for k, m in MEAS:
                a = m.split()
                if a[0] == "FIND":
                    L.append(f"meas tran {k} find {a[1].lower()} at={a[2].split('=')[1]}")
                else:
                    L.append(f"meas tran {k} {a[0].lower()} {a[1].lower()} from=0.5m to=14m")
            L.append(f'echo "result: feed {i + 1} ({label}) set point {vr} V: 5 V pad lowest $&v5min V; MaixCAM lowest $&mxmin V, at peak $&mxend V; '
                     'feed drop at peak $&dfpk V; XIAO VIN lowest $&xvmin V; flow lowest $&flmin V; source to gate highest $&vgmax V"')
    write("rev_e_c12_feed.cir", "\n".join(L + [".endc", ".end", ""]))
    # ngspice, back-feed
    for nm, aq in (("back", 0.46),):
        L = ["PURSUIT-1 carrier release e: fitted MaixCAM feed, MaixCAM on its own USB (design calculation)",
             f"* Q12 weaker by 20 mV (est), the case that holds Q10 on longest. Run from sim/electrical/carrier: ngspice -b rev_e_c12_{nm}.cir",
             f".param lw5=25n ltrser=0 vpad=3.30 vref=4.90 vusb=5.25 fc5=10k dsel=1 t33=0 aq3={aq} vos={VOS * 1e3:.1f}m",
             ".include ../net/models.inc", ".include net/rev_e_models.inc", ".include net/rev_e_rail_fit.inc", ".include net/rev_e_feed_fit.inc",
             "Vpad   pad   0     {vpad}", "Vi33   i33n  0     0.305", "Vpm    pmn   0     1.6",
             "Bus    0     mx    I = 5*min(1, max(0, (time - 0.5m)/50u))*(vusb - V(mx))",
             f"Bbk    bk    0     V = (V(fa) - V(vi5))/{RCA * 1e3:.2f}m", "Rbk    bk    0     1e6",
             ".options numdgt=7 itl1=1000 itl6=200 gminsteps=50", ".temp 0", ".control", "set noaskquit"]
        for vo in (VOS, -0.2e-3):
            for i, (label, vp, vr, vu) in enumerate(BACK):
                L += [f"alterparam vos = {vo:.6f}", f"alterparam vpad = {vp}", f"alterparam vref = {vr}", f"alterparam vusb = {vu}", "reset", "tran 1u 4m 0 1u",
                      "meas tran bkmax max v(bk) from=0.5m to=4m", "meas tran bkend avg v(bk) from=3.5m to=4m",
                      "meas tran v5end avg v(v5) from=3.5m to=4m", "meas tran mxend avg v(mx) from=3.5m to=4m",
                      "let vebv = v(b1) - v(fe)", "meas tran vebr max vebv from=0.5m to=4m",
                      f'echo "result: back {i + 1} ({label}, Q11 tap {vo * 1e3:.1f} mV): into the rail highest $&bkmax A, settled $&bkend A; 5V_IN settled $&v5end V; '
                      'MaixCAM $&mxend V; Q11 reverse VEB $&vebr V"']
        write(f"rev_e_c12_{nm}.cir", "\n".join(L + [".endc", ".end", ""]))
    # LTspice, one deck per case at 4.90 V
    for i, (label, aq, p) in enumerate(CASES):
        L = [f"* PURSUIT-1 carrier release e: fitted MaixCAM feed, c8 worst transient, {label}",
             f".param lw5=25n ltrser=0 vpad=3.30 vref=4.90 fc5=10k dsel=1 t33=0 aq3={aq} vos={VOS * 1e3:.1f}m",
             ".include ../../net/models.inc", ".include ../net/rev_e_models.inc", ".include ../net/rev_e_rail_fit.inc", ".include ../net/rev_e_feed_fit.inc",
             "Vpad   pad   0     {vpad}", "Vi33   i33n  0     PULSE(0.305 0.545 1m 10u 10u 2m 100)",
             f"Vpm    pmn   0     PULSE(1.2 {p} 6m 10u 10u 5m 100)", "Bdf    df    0     V = V(fa) - V(fk)", "Rdf    df    0     1e6",
             "Bsg    vsg   0     V = V(fk) - V(g1)", "Rsg    vsg   0     1e6",
             ".options numdgt=7 plotwinsize=0 threads=2 cshunt=1e-13 gmin=1e-10 abstol=1e-9 chgtol=1e-12", ".temp 0",
             ".ic V(v5)=4.90 V(fa)=4.89 V(fk)=4.83 V(mx)=4.80 V(g1)=3.4 V(b1)=4.25 V(xpin)=4.6 V(xvin)=4.3",
             ".save V(v5) V(mx) V(xvin) V(fl) V(df) V(vsg)", ".tran 0 14m 0 2u"]
        L += [f".meas tran {k} {m}" for k, m in MEAS]
        write(f"lt/rev_e_c12_{i + 1}.net", "\n".join(L + [".end", ""]))
    print("wrote", len(CASES), "cases")


if __name__ == "__main__":
    main()
