#!/usr/bin/env python3
"""Release e, gate 2b: the XIAO receive level with the inductance of C5's real GND return in series with C5.

Writes rev_e_c11_c5loop.cir (ngspice, every point), rev_e_c11_reld.cir (release d's path, for comparison) and lt/rev_e_c11_<n>.net (LTspice, the cross-check points).
Circuit: net/rev_e_path_split.inc (release e bank and copper), net/rev_e_esc_pwm.inc, the FC_TX half of net/rev_e_uart.inc.
Each line copy drives ONE receive branch, so branches do not load one another (the study's deck hung four on one wire).
Branch a: R1 1 kOhm, C5 not fitted (release d). Branch b: R1 1 kOhm, 7 pF of pin and stray at the pin, and 220 pF in series
with Lc5 and 10 mOhm to the XIAO ground.
Lc5, for the 37.4 mm return that release d has and release e first had (release e as released: 14 to 19 mm, so less): 30 nH is 0.8 nH/mm. 50 nH is the bound used: 1.18 nH/mm for an isolated 0.3 mm strip 37.4 mm long
(partial self inductance, 0.2 x (ln(2 l / (w + t)) + 0.5) nH/mm, calc) = 44 nH, plus 2 vias and the 0603 (6 nH, est). The real
return is a pour several mm wide (about 0.64 nH/mm at 5 mm, calc, 24 nH), so 50 nH is above it. 100 to 1000 nH find the limit.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {1: ("clocks locked, J3 wires away", 24, 1e-6, 1e-6), 3: ("clocks locked, J3 along BAT+", 24, .6, .4),
         5: ("braking, J3 wires away", -24, 1e-6, 1e-6), 9: ("braking, J3 along BAT+", -24, .6, .4)}
LVALS = [1e-12, 30e-9, 50e-9, 100e-9, 300e-9, 1000e-9]
EDGES = [10e-9, 25e-9, 30e-9, 50e-9]
BASE = (".param ltrser={lt} voc1=3.60 voc2=3.60 r2c=1u rfuse=1.88m fpwm=96k stg=0 fk1=1 fk2=1 fk3=1 dh=0.45 db=0.70 ih=8.7\n"
        ".param ib={ib} tstep=0.1m tramp=0.1m tlen=20m ksp={ksp} ksn={ksn} kpn=0.5 rgw=1e9 rmd=1e9 lc5={l}\n")


def body(pre, esc):
    s = [f".include {pre}net/rev_e_path_split_e.inc", f".include {esc}", ".param rws=21.3m lwa=12n lwb=68n cwh=2.5p",
         ".model DCLMP D(Is=1e-14 N=1 Rs=10)", "V33x v33x 0 3.3", ".param msp={ksp*sqrt(lwa*lself)} msn={ksn*sqrt(lwa*lself)}",
         "Fdlp 0 dlp Vilpp 1", "Ldlp dlp 0 1u", "Fdln 0 dln Vilp 1", "Ldln dln 0 1u"]
    for k, v, fit in (("la", 0, 0), ("ha", 3.3, 0), ("lb", 0, 1), ("hb", 3.3, 1)):
        s += [f"V{k} {k}0 mgnd {v}", f"Rd{k} {k}0 {k}1 40", f"Cw1{k} {k}1 mgnd {{cwh}}",
              f"Be{k} {k}2 {k}2m V = (msp/1u)*V(dlp) - (msn/1u)*V(dln)", f"Lwa{k} {k}2m {k}1 {{lwa}}", f"Lwb{k} {k}3 {k}2 {{lwb}}",
              f"Rw{k} {k}3 {k}j {{rws-2*ltrser}}", f"Cw2{k} {k}j 0 {{cwh}}", f"R1{k} {k}j x{k} 1k", f"Cp{k} x{k} 0 7p",
              f"Dh{k} x{k} v33x DCLMP", f"Dl{k} 0 x{k} DCLMP"]
        if fit:
            s += [f"C5{k} x{k} {k}c 220p", f"Rc5{k} {k}c {k}r {{10m+0*ltrser}}", f"Lc5{k} {k}r 0 {{lc5}}"]
    return s


def ng():
    o = ["PURSUIT-1 carrier release e, gate 2b: XIAO receive level with C5's return inductance (design calculation)",
         "* ngspice -b rev_e_c11_c5loop.cir. Read 0.6 to 1.0 ms, 2 ns step at edges of 25 ns and more, 1 ns at 10 ns.",
         BASE.format(lt=0, ib=24, ksp="1e-6", ksn="1e-6", l="1e-12").rstrip()]
    o += body("", "net/rev_e_esc_pwm_te.inc") + [".options method=gear numdgt=7 reltol=0.003", ".control", "set noaskquit"]
    for c, (_n, ib, kp, kn) in CASES.items():
        for te in EDGES:
            ls = LVALS if c in (3, 9) and te == 30e-9 else [1e-12, 50e-9]
            for l in ls:
                st = "1n" if te < 20e-9 else "2n"
                o += [f"alterparam ib = {ib}", f"alterparam ksp = {kp}", f"alterparam ksn = {kn}", f"alterparam tedge = {te}", f"alterparam lc5 = {l}",
                      "reset", f"tran {st} 0.8m 0.5m {st}", "meas tran la max v(xla) from=0.5m to=0.8m", "meas tran ha min v(xha) from=0.5m to=0.8m",
                      "meas tran lb max v(xlb) from=0.5m to=0.8m", "meas tran hb min v(xhb) from=0.5m to=0.8m",
                      f'echo "result: case {c} edge {te*1e9:.0f} ns lc5 {l*1e9:.0f} nH: a low $&la high $&ha ; b low $&lb high $&hb"', "destroy all"]
    return "\n".join(o + [".endc", ".end"]) + "\n"


LTP = [(3, 30e-9, 1e-12), (3, 30e-9, 50e-9), (3, 10e-9, 50e-9), (9, 30e-9, 1e-12), (9, 30e-9, 50e-9), (9, 10e-9, 50e-9)]


def lt(i):
    c, te, l = LTP[i]
    n, ib, kp, kn = CASES[c]
    st = "1n" if te < 20e-9 else "2n"
    o = [f"* PURSUIT-1 carrier release e, gate 2b: case {c}, {n}, edge {te*1e9:.0f} ns, C5 return {l*1e9:.0f} nH",
         BASE.format(lt="1m", ib=ib, ksp=kp, ksn=kn, l=l).rstrip(), f".param tedge={te}"]
    o += body("../", "../net/rev_e_esc_pwm_te.inc")
    o += [".options numdgt=7 plotwinsize=0 method=gear reltol=0.003 gminsteps=0 threads=2", ".save V(xla) V(xha) V(xlb) V(xhb)", f".tran 0 0.8m 0.5m {st}",
          ".meas tran la MAX V(xla)", ".meas tran ha MIN V(xha)", ".meas tran lb MAX V(xlb)", ".meas tran hb MIN V(xhb)", ".end"]
    return "\n".join(o) + "\n"


def reld():
    """The same two branches on release d's path (880 uF, release d copper): branch a is release d as it is, C5 not fitted."""
    o = ["PURSUIT-1 carrier, gate 2b: XIAO receive level on release d's path, C5 not fitted (a) and fitted (b) (design calculation)",
         "* ngspice -b rev_e_c11_reld.cir. 2 ns step throughout.", BASE.format(lt=0, ib=24, ksp="1e-6", ksn="1e-6", l="50e-9").rstrip()]
    o += [x.replace("rev_e_path_split_e.inc", "rev_e_path_split.inc") for x in body("", "net/rev_e_esc_pwm_te.inc")]
    o += [".options method=gear numdgt=7 reltol=0.003", ".control", "set noaskquit"]
    for c, (_n, ib, kp, kn) in CASES.items():
        for te in (10e-9, 25e-9, 30e-9):
            o += [f"alterparam ib = {ib}", f"alterparam ksp = {kp}", f"alterparam ksn = {kn}", f"alterparam tedge = {te}",
                  "reset", "tran 2n 0.8m 0.5m 2n", "meas tran la max v(xla) from=0.5m to=0.8m", "meas tran ha min v(xha) from=0.5m to=0.8m",
                  "meas tran lb max v(xlb) from=0.5m to=0.8m", "meas tran hb min v(xhb) from=0.5m to=0.8m",
                  f'echo "result: reld case {c} edge {te*1e9:.0f} ns lc5 50 nH: a low $&la high $&ha ; b low $&lb high $&hb"', "destroy all"]
    return ("\n".join(o + [".endc", ".end"]) + "\n").replace(" lc5=50e-9\n", " lc5=50e-9 tedge=30n\n", 1)


def main():
    p = open(os.path.join(HERE, "net", "rev_e_path_split.inc")).read()
    for a, b in (("rpcu=2.8m", "rpcu=3.18m"), ("cbk=880u", "cbk=1320u"), ("rcu=0.85m", "rcu=0.43m")):
        assert a in p
        p = p.replace(a, b)
    p = "* Release e values (bank 1320 uF, copper from copper_solve.py) of net/rev_e_path_split.inc; written by rev_e_c11_gen.py\n" + p
    open(os.path.join(HERE, "net", "rev_e_path_split_e.inc"), "w").write(p)
    e = open(os.path.join(HERE, "net", "rev_e_esc_pwm.inc")).read()
    assert ".param tedge=30n tsoft=100u" in e
    e = e.replace(".param tedge=30n tsoft=100u", ".param tsoft=100u")
    open(os.path.join(HERE, "net", "rev_e_esc_pwm_te.inc"), "w").write("* rev_e_esc_pwm.inc with tedge left to the deck; written by rev_e_c11_gen.py\n" + e)
    s = ng().replace(" lc5=1e-12\n", " lc5=1e-12 tedge=30n\n", 1)
    open(os.path.join(HERE, "rev_e_c11_c5loop.cir"), "w").write(s)
    open(os.path.join(HERE, "rev_e_c11_reld.cir"), "w").write(reld())
    for i in range(len(LTP)):
        open(os.path.join(HERE, "lt", f"rev_e_c11_{i + 1}.net"), "w").write(lt(i))


main()
