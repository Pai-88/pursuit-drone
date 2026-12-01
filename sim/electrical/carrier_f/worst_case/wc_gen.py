#!/usr/bin/env python3
"""PURSUIT-1 carrier release f (copied from release e's wc_gen.py): combined worst case of the 5 V supply (c14). Design calculation only, nothing measured.
Circuit: c13 (net/rev_e_rail_bounce.inc, rev_e_feed_bounce.inc, rev_e_path_split_e.inc, rev_e_esc_pwm_te.inc, rev_e_models.inc) with the
fixed values turned into parameters, the c11 receive branch (C5 fitted, 50 nH return) on the same ground bounce, and the load steps released
again so that the overshoot is in the run. No released file is edited: patched copies are written here.
  wc_gen.py run [lhs|corner|extra]   appends to results.csv, skips rows already there
"""
import csv, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); N = os.path.join(H, "..", "net"); NG = "/opt/homebrew/bin/ngspice"
# name: nominal, low, high, scale, tag and source
P = {
 "vref": (4.90, 4.75, 5.25, "lin", "est range: bringup.md line 99 accepts 4.75 to 5.25 V; regulator unpublished"),
 "lself": (15e-9, 5e-9, 15e-9, "lin", "est: lead loop; 7.5 nH = 10 mm rule, 15 nH = c7/c13 model"),
 "rlw": (0.8e-3, 0.5e-3, 1.6e-3, "log", "est: each BAT conductor; c13 0.8 mOhm (est)"),
 "lmx": (80e-9, 40e-9, 160e-9, "log", "est: J6 lead pair; c13 80 nH (est)"),
 "rcb": (133.98e-3, 90e-3, 160e-3, "lin", "calc top of c13 133.85 mOhm, half the contact maximum at the low end (est)"),
 "tj": (0, 0, 85, "lin", "est: cold start to hot board"),
 "cmx": (10e-6, 4.7e-6, 30e-6, "log", "est: effective MaixCAM input C, range set by the request"),
 "esrm": (5e-3, 2e-3, 10e-3, "log", "est: ceramic ESR"),
 "kc": (1.0, 0.6, 1.4, "lin", "est +/-40 % on Ciss 645 pF, Crss 55 pF typ (spec, AOS AO3401A Rev 3.1)"),
 "aq3": (2.2, 0.46, 2.2, "log", "est: +/-20 mV pair mismatch, c13"),
 "cbk": (1320e-6, 1056e-6, 1584e-6, "lin", "est +/-20 % on 4 x 330 uF (spec nominal); tolerance sheet not reopened"),
 "rbk": (2.5e-3, 1.25e-3, 5e-3, "log", "est: 2.5 mOhm is c13's; x0.5 to x2"),
 "cout5": (22e-6, 10e-6, 44e-6, "log", "est: regulator output C unpublished"),
 "esr5": (5e-3, 2e-3, 15e-3, "log", "est"),
 "fc5": (10e3, 10e3, 40e3, "log", "est: loop crossover, unpublished; 10 to 40 kHz as electrical.md section 8"),
 "voc": (3.60, 3.30, 4.35, "lin", "spec range: LiHV full 4.35 V; 3.30 V the floor used in c8 and c13"),
 "ib": (24, 12, 24, "lin", "est: 24 A is the 70 % output limit (ELE-09); 12 A the second bring-up step"),
 "tedge": (30e-9, 15e-9, 50e-9, "log", "est: ESC edge; c11 ran 10 to 50 ns"),
 "ph": (0, 0, 1, "lin", "calc: load step against the PWM edge, one whole 10.42 us period"),
 "mode": (0, 0, 3, "cat", "est: locked, drifting (1.007/0.993/1.013) or braking, one third each"),
}
MODES = ["locked", "drifting", "braking"]; K = list(P)
def rd(f): return open(os.path.join(N, f)).read()
def sub(t, *ab):
    for a, b in ab:
        assert a in t, a
        t = t.replace(a, b)
    return t
def incs():
    w = lambda f, t: open(os.path.join(H, f), "w").write("* patched copy written by wc_gen.py\n" + t)
    w("wc_rail.inc", sub(rd("rev_e_rail_bounce.inc"), (" cout5=22u esr5=5m", ""), ("Cmx    mx    0     10u", "Cmx    mx    mxe   {cmx}\nRmxe   mxe   0     {esrm}\nCadd   mx    cad   {cadd}\nRadd   cad   0     10m")))
    w("wc_path.inc", sub(rd("rev_e_path_split_e.inc"), ("cbk=1320u rbk=2.5m ", ""), (" rlw=0.8m lself=15n", "")))
    w("wc_models.inc", sub(rd("rev_e_models.inc"), ("Cgs=590p Cgdmax=55p Cgdmin=55p", "Cgs={590p*kc} Cgdmax={55p*kc} Cgdmin={55p*kc}")))
    s = [".param rws=21.3m lwa=12n lwb=68n cwh=2.5p lc5=50n", ".model DCLMP D(Is=1e-14 N=1 Rs=10)", "V33x v33x 0 3.3", "Fdlp 0 dlp Vilpp 1", "Ldlp dlp 0 1u", "Fdln 0 dln Vilp 1", "Ldln dln 0 1u",
         ".param mpa={1e-6*sqrt(lwa*lself)} mpb={0.6*sqrt(lwa*lself)} mnb={0.4*sqrt(lwa*lself)}"]
    for k, v, e in (("la", 0, "(mpa/1u)*V(dlp) - (mpa/1u)*V(dln)"), ("ha", 3.3, "(mpa/1u)*V(dlp) - (mpa/1u)*V(dln)"), ("lb", 0, "(mpb/1u)*V(dlp) - (mnb/1u)*V(dln)"), ("hb", 3.3, "(mpb/1u)*V(dlp) - (mnb/1u)*V(dln)")):
        s += [f"V{k} {k}0 mgnd {v}", f"Rd{k} {k}0 {k}1 40", f"Cw1{k} {k}1 mgnd {{cwh}}", f"Be{k} {k}2 {k}2m V = {e}", f"Lwa{k} {k}2m {k}1 {{lwa}}", f"Lwb{k} {k}3 {k}2 {{lwb}}", f"Rw{k} {k}3 {k}j {{rws-2*ltrser}}",
              f"Cw2{k} {k}j 0 {{cwh}}", f"R1{k} {k}j x{k} 1k", f"Cp{k} x{k} 0 7p", f"Dh{k} x{k} v33x DCLMP", f"Dl{k} 0 x{k} DCLMP", f"C5{k} x{k} {k}c 220p", f"Rc5{k} {k}c {k}r {{10m+0*ltrser}}", f"Lc5{k} {k}r 0 {{lc5}}"]
    w("wc_uart.inc", "* a: J3 clear of BAT+ (build rule), b: J3 along BAT+ (forbidden), l/h: line held low/high\n" + "\n".join(s) + "\n")
def times(r):
    t0 = 0.6 + float(r["ph"]) * 1e3 / 96e3; d = MODES[int(r["mode"])] == "drifting"
    return t0, t0 + (0.7 if d else 0.3), (1.7 if d else 1.2)
MEAS = []
for n, v in (("mx", "mx"), ("mxf", "mxf"), ("vi", "vi5"), ("vif", "vif"), ("fl", "fl"), ("flf", "flf"), ("xv", "xvin"), ("xp", "xpin"), ("mg", "mg"), ("v5", "v5m"), ("pad", "padm")):
    MEAS += [(n + "min", "MIN", v), (n + "max", "MAX", v)]
MEAS += [("ula", "MAX", "xla"), ("uha", "MIN", "xha"), ("ulb", "MAX", "xlb"), ("uhb", "MIN", "xhb")]
def deck(r, lt=False, step="2n", reltol="0.001", cs="1e-14"):
    m = MODES[int(r["mode"])]; ib = float(r["ib"]) * (-1 if m == "braking" else 1); fk = (1.007, .993, 1.013) if m == "drifting" else (1, 1, 1)
    t0, t1, te = times(r); g = lambda k: f"{float(r[k]):.6g}"
    L = ["* PURSUIT-1 c14 worst case, " + str(r["id"]) + " (design calculation)",
     f".param ltrser={'1m' if lt else 0} r2c=1u rfuse=1.88m fpwm=96k dh=0.45 db=0.70 ih=8.7 kpn=0.5 rgw=1e9 rmd=1e9 tstep=0.1m tramp=0.1m tlen=20m",
     f".param stg={int(m == 'drifting')} fk1={fk[0]} fk2={fk[1]} fk3={fk[2]} ib={ib:.5g} voc1={g('voc')} voc2={g('voc')} tedge={g('tedge')} lself={g('lself')} rlw={g('rlw')} cbk={g('cbk')} rbk={g('rbk')}",
     f".param vref={g('vref')} fc5={g('fc5')} cout5={g('cout5')} esr5={g('esr5')} dsel=1 t33=0 aq3={g('aq3')} vos=3.9m ra=680 rb=3.3k rca=3.70m rcb={g('rcb')} lw5={g('lw5')} lmx={g('lmx')} cmx={g('cmx')} esrm={g('esrm')} cadd={float(r['cadd']):.4g} kc={g('kc')}",
     ".include ../../net/models.inc", ".include wc_models.inc", ".include wc_path.inc", ".include ../net/rev_e_esc_pwm_te.inc", ".include wc_rail.inc", ".include ../net/rev_e_feed_bounce.inc", ".include wc_uart.inc",
     "Epadr padr mgnd pad mgnd 1" if not float(r.get("stiff", 0)) else "Vpadr padr mgnd 3.30",
     f"Vi33 i33n 0 PULSE(0.305 0.545 {t0:.5f}m 10u 10u {t1 - t0:.5f}m 100)", f"Vpm pmn 0 PULSE(1.2 2.5 {t0:.5f}m 10u 10u {t1 - t0:.5f}m 100)",
     "Bmx mx 0 I = V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)", "Bmg mg 0 V = V(mgnd)", "Rmg mg 0 1e6", "Bv5m v5m 0 V = V(v5) - V(mgnd)", "Rv5m v5m 0 1e6", "Bpdm padm 0 V = V(pad) - V(mgnd)", "Rpdm padm 0 1e6",
     "Emf mfb 0 mx 0 1", "Rmf mfb mxf 1k", "Cmf mxf 0 1n", "Eff ffb 0 fl 0 1", "Rff ffb flf 1k", "Cff flf 0 1n", "Evf vfb 0 vi5 0 1", "Rvf vfb vif 1k", "Cvf vif 0 1n"]
    sv = sorted({v for _, _, v in MEAS})
    if lt:
        L += [f".options numdgt=7 reltol={reltol} abstol=1e-9 vntol=1e-5 plotwinsize=0 cshunt=1e-14 gmin=1e-11", f".temp {g('tj')}", ".save " + " ".join(f"V({v})" for v in sv), f".tran 0 {te}m 0.3m {step}"]
        L += [f".meas tran {k} {f} V({v}) FROM=0.1m TO={te - 0.3:.3f}m" for k, f, v in MEAS] + [".end", ""]
    else:
        L += [f".options method=gear numdgt=7 reltol={reltol} abstol=1e-9 vntol=1e-5 itl1=1000 itl6=200 gminsteps=50 cshunt={cs} gmin=1e-11", f".temp {g('tj')}", ".control", "set noaskquit", "save " + " ".join(f"v({v})" for v in sv), f"tran {step} {te}m 0.3m {step}"]
        L += [f"meas tran {k} {f.lower()} v({v}) from=0.4m to={te}m" for k, f, v in MEAS] + ['echo "result: ' + " ".join(f"{k}=$&{k}" for k, *_ in MEAS) + '"', ".endc", ".end", ""]
    return "\n".join(L)
COLS = ["id", "cadd", "stiff", "lw5", *K, "step", "reltol", "cshunt", *[m[0] for m in MEAS], "uart_away", "uart_along"]
def done():
    f = os.path.join(H, "results.csv")
    return {r["id"] for r in csv.DictReader(open(f))} if os.path.exists(f) else set()
def one(r, step="2n", reltol="0.001"):
    fn = os.path.join(H, f"_t_{r['id']}.cir"); v = {}; o = ""
    for cs in ("1e-14", "1e-13", "1e-12"):      # shunt to ground on every node; the first step stalls in some draws without it
        open(fn, "w").write(deck(r, step=step, reltol=reltol, cs=cs))
        try: o = subprocess.run([NG, "-b", os.path.basename(fn)], cwd=H, capture_output=True, text=True, timeout=240).stdout
        except subprocess.TimeoutExpired: o = ""
        for l in o.splitlines():
            if l.startswith("result:"): v = {a: b for a, b in re.findall(r"(\w+)=([-+0-9.]+(?:[eE][-+]?[0-9]+)?)", l)}
        if len(v) >= len(MEAS): break
    os.remove(fn)
    if len(v) < len(MEAS): print("FAILED", r["id"], o[-300:], flush=True); return
    f = lambda k: float(v[k])
    v["uart_away"] = f"{min(.825 - f('ula'), f('uha') - 2.475):.4f}"; v["uart_along"] = f"{min(.825 - f('ulb'), f('uhb') - 2.475):.4f}"
    return {**r, "cshunt": cs, "step": step, "reltol": reltol, **v}
def run(rows, **kw):
    d = done(); rows = [r for r in rows if r["id"] not in d]; p = os.path.join(H, "results.csv"); new = not os.path.exists(p)
    with open(p, "a", newline="") as fh, ThreadPoolExecutor(int(os.environ.get("WC_N", "3"))) as ex:
        w = csv.DictWriter(fh, COLS, extrasaction="ignore")
        if new: w.writeheader()
        for q in ex.map(lambda r: one(r, r.pop("_step", "2n"), r.pop("_rel", "0.001")), rows):
            if q: w.writerow(q); fh.flush(); print(q["id"], MODES[int(q["mode"])], q["mxmin"], q["flfmin"], q["vimax"], q["mxmax"], q["uart_away"], flush=True)
def nom(i, **kw): return {"id": i, "cadd": 1e-15, "stiff": 0, "lw5": 25e-9, **{k: P[k][0] for k in K}, **kw}
def lhs(n=120, seed=20261130):
    g = np.random.default_rng(seed); U = {k: (g.permutation(n) + g.random(n)) / n for k in K}; out = []
    for i in range(n):
        r = {"id": f"L{i:03d}", "cadd": 1e-15, "stiff": 0}
        for k in K:
            _, a, b, s, _ = P[k]; u = U[k][i]
            r[k] = int(3 * u) if s == "cat" else (a + (b - a) * u if s == "lin" else a * (b / a) ** u)
        out.append(r)
    return out
def corners():
    """c13 points first (model check), then adverse corners in groups: electrical stiffness, lead, MaixCAM C, set point, mode"""
    out = [nom("N_locked", stiff=1), nom("N_braking", stiff=1, mode=2), nom("N_7n_braking", stiff=1, mode=2, lself=7.5e-9)]
    bad = dict(kc=1.4, tj=85, rcb=160e-3, rbk=5e-3, cbk=1056e-6, rlw=1.6e-3, voc=3.30)
    for v in (4.75, 4.90):
        for ln in (7.5e-9, 15e-9):
            for c in (4.7e-6, 10e-6, 30e-6):
                for m in (0, 2): out.append(nom(f"C{int(v*100)}_{ln*1e9:g}n_{c*1e6:g}u_{MODES[m]}", vref=v, lself=ln, cmx=c, mode=m, **bad))
    for c in (4.7e-6, 10e-6):
        for m in (0, 2): out.append(nom(f"D490_7.5n_{c*1e6:g}u_{MODES[m]}_co10", vref=4.90, lself=7.5e-9, cmx=c, mode=m, cout5=10e-6, esr5=15e-3, **bad))
    hi = dict(kc=1.4, tj=0, rcb=90e-3, rbk=5e-3, cbk=1056e-6, rlw=1.6e-3, voc=4.35, aq3=0.46, tedge=15e-9, vref=5.25)
    for ln in (7.5e-9, 15e-9):
        for c in (4.7e-6, 30e-6):
            for m in (0, 2): out.append(nom(f"H525_{ln*1e9:g}n_{c*1e6:g}u_{MODES[m]}", lself=ln, cmx=c, mode=m, **hi))
    for m in (0, 2): out.append(nom(f"HD525_7.5n_4.7u_{MODES[m]}_co10", lself=7.5e-9, cmx=4.7e-6, mode=m, cout5=10e-6, esr5=15e-3, **hi))
    for m in (0, 2): out.append(nom(f"H525_nominal_{MODES[m]}", lself=7.5e-9, mode=m, vref=5.25, voc=4.35))
    return out
def with22(rows): return [{**r, "id": r["id"] + "_22u", "cadd": 10e-6} for r in rows]
if __name__ == "__main__":
    incs(); w = sys.argv[2]
    if w == "lhs":
        a = lhs(); run([q for r in a for q in (r, with22([r])[0])])
    if w == "f":
        c = corners()[3:]; c = [r for r in c if r["id"][0] != "C" or r["id"].startswith("C490")]
        lo7 = [r for r in c if "7.5n" in r["id"] and r["id"][0] in "CD"]
        rows = c + with22([r for r in c if r["id"][0] in "CD"])
        for lw in (15, 35): rows += [{**r, "id": f"{r['id']}_lw{lw}", "lw5": lw * 1e-9} for r in lo7 + with22(lo7) if "30u" not in r["id"]]
        rows += [{**r, "id": r["id"] + "_lw35", "lw5": 35e-9} for r in c if r["id"][0] == "H"]
        print(len(rows)); run(rows)
    if w == "corner": run(corners())
    if w == "corner22": run(with22([r for r in corners() if r["id"][0] == "C"]))
