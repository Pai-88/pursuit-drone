#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e: the MaixCAM feed with the real ground bounce (c13).

c12 tied the Matrix ground to the carrier ground. Here the 5 V regulator, its capacitor and the flight board's load stand on the
Matrix ground (mgnd), and the ESC current through the factory BAT- conductor moves it against the carrier ground (0): the lead and
ESC model of c11 (net/rev_e_path_split_e.inc, net/rev_e_esc_pwm_te.inc, 15 nH loop, 30 ns edges, 24 A, 96 kHz, est).
The regulator is fed from a separate 3.30 V source on mgnd, as c8, so the cell sag of c7 is not added a second time.
Worse than c8 in one way: the XIAO burst and the MaixCAM peak are on at the same time.

Writes net/rev_e_rail_bounce.inc, net/rev_e_feed_bounce.inc and the decks:
  rev_e_c13_<group>.cir   ngspice
  lt/rev_e_c13_<n>.net    LTspice cross-check points
Design calculation only. Run from sim/electrical/carrier.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
RA, RB = "680", "3.3k"              # R10, R11 as fitted
RCA = 3.82e-3                       # WP7 to F4, the F4 bridge, F4 to Q10 drain (calc, check_feed.py)
RCB = 3.59e-3 + 7.66e-3 + 80e-3 + 42.6e-3
VOS = 3.9e-3
LW5, LMX = 15e-9, 80e-9             # 5 V wire, Matrix pad to WP7, and the MaixCAM lead pair (est)
# locked clocks, drifting clocks, braking: ib, stagger, clock ratios
MODES = {"locked": (24, 0, (1, 1, 1)), "drifting": (24, 1, (1.007, 0.993, 1.013)), "braking": (-24, 0, (1, 1, 1))}
SET = ["4.90", "4.95", "5.00", "5.05", "5.10"]
LOADS = {"0.5 A": ("0.5*min(1, V(mx)/2.5)", 0.0), "2.5 W": ("V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)", 2.5)}
BJT = "Q3906_NXP"                   # LTspice standard.bjt 2N3906, mfg NXP (net/rev_e_models.inc)


def write(name, text):
    with open(os.path.join(HERE, name), "w") as f:
        f.write(text)


def rail():
    t = open(os.path.join(HERE, "net", "rev_e_rail.inc")).read()
    body = t[t.index(".param eta="):]
    subs = [("V(pad)", "V(padr,mgnd)"), ("V(v5)", "V(v5,mgnd)"), ("Bbin   pad   0  ", "Bbin   padr  mgnd"), ("Bbout  0     v5 ", "Bbout  mgnd  v5 "),
            ("Rc5    c5    0  ", "Rc5    c5    mgnd"), ("Bfc    v5    0  ", "Bfc    v5    mgnd"),
            ("Rlk5   v5    vi5   {rlk5}", "Rlk5   v5    vi5a  {rlk5-ltrser}\nLlk5   vi5a  vi5   {lw5}")]
    for a, b in subs:
        assert a in body, a
        body = body.replace(a, b)
    i = body.index("* ---- MaixCAM branch")
    body = body[:i] + """* ---- MaixCAM branch, split at the feed element, lead inductance lmx (est)
Rca    vi5   fa    {rca}
Rfag   fa    0     1e9
Rcb    fk    mxa   {rcb-ltrser}
Lcb    mxa   mx    {lmx}
Cmx    mx    0     10u
.nodeset V(v5)=5 V(xpin)=4.6 V(xvin)=4.2 V(xi)=1.3 V(xc)=1.3 V(ic)=1.3 V(icf)=1.3
"""
    write("net/rev_e_rail_bounce.inc", "* Written by rev_e_c13_gen.py from net/rev_e_rail.inc: the regulator and the flight board stand on mgnd, the carrier's loads on 0.\n" + body)


def feed():
    write("net/rev_e_feed_bounce.inc", """* The fitted feed, nodes camb and camg. Written by rev_e_c13_gen.py. {BJT} is LTspice's standard.bjt 2N3906 (NXP), transit times in.
Mfp    fa    camg  fk    AO3401A_W
Vos    fa    fe    {vos}
Q11    camb  camb  fe    BJT
Q12    camg  camb  fk    BJT {aq3}
Rfb10  camb  0     {ra}
Rfg11  camg  0     {rb}
Ccg    camg  0     2p
Ccb    camb  0     2p
""".replace("{BJT}", BJT).replace("fe    BJT", "fe    " + BJT).replace("fk    BJT", "fk    " + BJT))


def head(title, lt="0", aq="2.2", ra=RA, rb=RB):
    return [title, ".param ltrser=%s voc1=3.60 voc2=3.60 r2c=1u rfuse=1.88m fpwm=96k dh=0.45 db=0.70 ih=8.7 kpn=0.5 rgw=1e9 rmd=1e9 tedge=30n" % lt,
            ".param stg=0 fk1=1 fk2=1 fk3=1 ib=24 tstep=0.1m tramp=0.1m tlen=20m",
            f".param vref=4.90 fc5=10k dsel=1 t33=0 aq3={aq} vos={VOS * 1e3:.1f}m ra={ra} rb={rb} rca={RCA * 1e3:.2f}m rcb={RCB * 1e3:.2f}m lw5={LW5 * 1e9:.0f}n lmx={LMX * 1e9:.0f}n"]


def body(pre, net, load, feedinc, ppk):
    inc = [f".include {pre}../net/models.inc".replace("../../net", "../../net")]
    inc = [".include ../net/models.inc" if not pre else ".include ../../net/models.inc", f".include {pre}net/rev_e_models.inc",
           f".include {pre}net/rev_e_path_split_e.inc", f".include {pre}net/rev_e_esc_pwm_te.inc", f".include {pre}net/rev_e_rail_bounce.inc",
           f".include {pre}net/{feedinc}.inc"]
    return inc + ["Vpadr  padr  mgnd  3.30", "Vi33   i33n  0     PULSE(0.305 0.545 0.6m 10u 10u 5m 100)",
                  f"Vpm    pmn   0     PULSE(1.2 {ppk} 0.6m 10u 10u 5m 100)" if ppk else "Vpm    pmn   0     PULSE(0.25 0.5 0.6m 10u 10u 5m 100)",
                  "Bmx    mx    0     I = " + ("V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)" if ppk else "V(pmn)*min(1, V(mx)/2.5)"),
                  "Bdf    df    0     V = V(fa) - V(fk)", "Rdf    df    0     1e6", "Bmg    mg    0     V = V(mgnd)", "Rmg    mg    0     1e6",
                  "* 1 us averages of the MaixCAM and flow pins, buffered so that the filters load nothing", "Emf    mfb   0     mx    0  1", "Rmf    mfb   mxf   1k", "Cmf    mxf   0     1n",
                  "Eff    ffb   0     fl    0  1", "Rff    ffb   flf   1k", "Cff    flf   0     1n", "Bbk    bk    0     V = (V(fa) - V(vi5))/{rca}", "Rbkm   bk    0     1e6"]


MEAS = [("mxpre", "MIN", "mx", 0.4, 0.6), ("mxmin", "MIN", "mx", 0.6, None), ("mxavg", "AVG", "mx", -0.1, None), ("mxfmin", "MIN", "mxf", 0.6, None), ("vimin", "MIN", "vi5", 0.6, None),
        ("flmin", "MIN", "fl", 0.6, None), ("flfmin", "MIN", "flf", 0.6, None), ("xvmin", "MIN", "xvin", 0.6, None), ("mgmin", "MIN", "mg", 0.4, None), ("mgmax", "MAX", "mg", 0.4, None),
        ("bkmax", "MAX", "bk", 0.6, None), ("bkavg", "AVG", "bk", -0.2, None)]
OPT = "method=gear numdgt=7 reltol=0.001 abstol=1e-9 vntol=1e-5"


def win(a, b, tend):
    return (tend + a if a < 0 else a), (tend if b is None else b)


def case(label, mode, vr, tend, extra=()):
    ib, stg, fk = MODES[mode]
    L = [f"alterparam ib = {ib}", f"alterparam stg = {stg}", f"alterparam fk1 = {fk[0]}", f"alterparam fk2 = {fk[1]}", f"alterparam fk3 = {fk[2]}", f"alterparam vref = {vr}", *extra,
         "reset", f"tran 2n {tend}m 0.3m 2n"]
    for k, f, n, a, b in MEAS:
        x, y = win(a, b, tend)
        L.append(f"meas tran {k} {f.lower()} v({n}) from={x:.2f}m to={y:.2f}m")
    L += [f'echo "result: {label}; {mode}; {vr}; ' + " ".join(f"{k}=$&{k}" for k, *_ in MEAS) + '"', "destroy all"]
    return L


def deck(name, title, cases, feedinc="rev_e_feed_bounce", ppk=2.5, ra=RA, rb=RB, aq="2.2", extra=(), path="rev_e_path_split_e.inc"):
    L = head("PURSUIT-1 carrier release e, c13: " + title, ra=ra, rb=rb, aq=aq) + [x.replace("rev_e_path_split_e.inc", path) for x in body("", None, None, feedinc, ppk)] + list(extra)
    L += [f".options {OPT} itl1=1000 itl6=200 gminsteps=50", ".temp 0", ".control", "set noaskquit"]
    for c in cases:
        L += c
    write(name, "\n".join(L + [".endc", ".end", ""]))


def lt(name, title, mode, tend, ppk, vrs=SET, feedinc="rev_e_feed_bounce", ra=RA, rb=RB, aq="2.2", path="rev_e_path_split_e.inc"):
    ib, stg, fk = MODES[mode]
    L = head("* PURSUIT-1 carrier release e, c13, LTspice: " + title, lt="1m", ra=ra, rb=rb, aq=aq)
    L[2] = f".param stg={stg} fk1={fk[0]} fk2={fk[1]} fk3={fk[2]} ib={ib} tstep=0.1m tramp=0.1m tlen=20m"
    L[3] = L[3].replace("vref=4.90 ", "")
    L += [x.replace("rev_e_path_split_e.inc", path) for x in body("../", None, None, feedinc, ppk)]
    L += [f".options {OPT.replace('method=gear ', '')} plotwinsize=0 threads=1 cshunt=1e-14 gmin=1e-11", ".temp 0",
          ".save V(mx) V(mxf) V(vi5) V(fl) V(flf) V(xvin) V(mg) V(bk)", ".step param vref list " + " ".join(vrs), f".tran 0 {tend}m 0.3m 2n"]
    for k, f, n, a, b in MEAS:
        x, y = win(a, b, tend)
        L.append(f".meas tran {k} {f} V({n}) FROM={x - 0.3:.2f}m TO={y - 0.3:.2f}m")      # LTspice counts time from the 0.3 ms start
    write(f"lt/{name}.net", "\n".join(L + [".end", ""]))


def main():
    rail()
    feed()
    src = open(os.path.join(HERE, "net", "rev_e_path_split_e.inc")).read()
    for nh in ("7.5", "10", "22"):
        write(f"net/rev_e_path_split_e_{nh}n.inc", f"* rev_e_path_split_e.inc with the lead loop at {nh} nH; written by rev_e_c13_gen.py\n" + src.replace("lself=15n", f"lself={nh}n"))
    tend = {"locked": 1.2, "drifting": 2.0, "braking": 1.2}
    for tag, ppk in (("w25", 2.5), ("a05", 0)):
        lab = "2.5 W" if ppk else "0.5 A"
        for m in MODES:
            deck(f"rev_e_c13_fit_{tag}_{m}.cir", f"fitted feed, R10 {RA}, R11 {RB}, {lab}, {m}", [case(f"fit {lab}", m, v, tend[m]) for v in SET], ppk=ppk)
            lt(f"rev_e_c13_fit_{tag}_{m}", f"fitted feed, R10 {RA}, R11 {RB}, {lab}, {m}", m, tend[m], ppk)
            # the same at the 10 mm lead of the hard rule, 7.5 nH
            deck(f"rev_e_c13_fit7_{tag}_{m}.cir", f"fitted feed, lead 7.5 nH, R10 {RA}, R11 {RB}, {lab}, {m}", [case(f"fit {lab}", m, v, tend[m]) for v in SET], ppk=ppk, path="rev_e_path_split_e_7.5n.inc")
            lt(f"rev_e_c13_fit7_{tag}_{m}", f"fitted feed, lead 7.5 nH, R10 {RA}, R11 {RB}, {lab}, {m}", m, tend[m], ppk, path="rev_e_path_split_e_7.5n.inc")
    # other values and the DSL34, at 4.90 V and 2.5 W, for comparison
    two = ("locked", "braking")
    for tag, inc, ra, rb, t in (("old", "rev_e_feed_bounce", "10k", "47k", "R10 10k, R11 47k"), ("r22", "rev_e_feed_bounce", "2.2k", "10k", "R10 2.2k, R11 10k"),
                                ("r1k", "rev_e_feed_bounce", "1k", "4.7k", "R10 1k, R11 4.7k"), ("d34", "rev_e_feed_d34", RA, RB, "DSL34")):
        deck(f"rev_e_c13_{tag}.cir", f"{t}, 2.5 W, 4.90 V", [case(f"{tag} 2.5 W", m, "4.90", 1.2) for m in two], feedinc=inc, ppk=2.5, ra=ra, rb=rb)
    # mismatch both ways, and the lead loop
    for tag, aq in (("m1", "1"), ("w", "0.46")):
        deck(f"rev_e_c13_{tag}.cir", f"pair ratio {aq}, 2.5 W, 4.90 V", [case(f"pair {aq} 2.5 W", m, "4.90", 1.2) for m in two], aq=aq)
    for nh in ("10", "22"):
        deck(f"rev_e_c13_lead{nh}.cir", f"lead loop {nh} nH, 2.5 W, 4.90 V", [case(f"lead {nh} nH 2.5 W", m, "4.90", 1.2) for m in two], path=f"rev_e_path_split_e_{nh}n.inc")
    # the MaixCAM on its own USB with the aircraft on, under the bounce: pair weak (holds Q10 on longest) and strong
    usb = ["Bus    0     mx    I = 5*min(1, max(0, (time - 0.4m)/50u))*(vusb - V(mx))"]
    for aq, tag in (("0.46", "w"), ("2.2", "s")):
        cs = []
        for vu, vr in (("5.25", "4.90"), ("5.00", "4.90"), ("5.15", "5.10")):
            for m in two:
                cs.append(case(f"usb {vu} pair {aq}", m, vr, 1.6, (f"alterparam vusb = {vu}",)))
        deck(f"rev_e_c13_usb_{tag}.cir", f"MaixCAM on its own USB, pair ratio {aq}", cs, aq=aq, ppk=1.6, extra=usb + [".param vusb=5.25"])
    # forward into a USB host: aircraft on at 5.10 V, host VBUS 4.75 and 5.00 V through 0.2 Ohm, no bounce
    print("decks written, R10", RA, "R11", RB)


if __name__ == "__main__":
    main()
