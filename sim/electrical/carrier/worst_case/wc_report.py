#!/usr/bin/env python3
"""Writes RESULTS_worst_case.md from results.csv and lt_results.csv (c14). Design calculation only."""
import csv, os
import numpy as np
import wc_gen as G
R = list(csv.DictReader(open(os.path.join(G.H, "results.csv")))); D = {r["id"]: r for r in R}; f = lambda r, k: float(r[k])
LT = {r["id"]: r for r in csv.DictReader(open(os.path.join(G.H, "lt_results.csv")))}
A = [r for r in R if r["id"][0] == "L" and not r["id"].endswith("22u")]; B = [r for r in R if r["id"][0] == "L" and r["id"].endswith("22u")]
C = [r for r in R if r["id"][0] in "CDHN" and not r["id"].endswith("22u")]; o = []; w = o.append
mn = lambda X, k: min(X, key=lambda r: f(r, k)); mx = lambda X, k: max(X, key=lambda r: f(r, k))
w("# PURSUIT-1 carrier release e: combined worst case of the 5 V supply (c14)\n")
w("Design calculation. Nothing here is built or measured. `wc_gen.py` (ngspice 46), `wc_lt.py` (LTspice 26), `wc_summarise.py`, `wc_report.py`. Board md5 54d113cb, not touched.")
w(f"Circuit: c13 with its fixed values turned into parameters, the c11 receive branch (C5 fitted, 50 nH return) on the same bounce, the regulator fed from the real Matrix pads, 2.5 W MaixCAM peak and XIAO burst at the same instant, released again in the run so overshoot shows. Check against c13: {f(D['N_locked'],'mxmin'):.3f} / {f(D['N_braking'],'mxmin'):.3f} V at 15 nH (c13 4.424 / 4.441), sim.\n")
w("## Inputs\n\n| Input | Low | High | Law | Tag and source |\n|---|---|---|---|---|")
for k, (n, a, b, s, t) in G.P.items(): w(f"| {k} | {a:.4g} | {b:.4g} | {s} | {t} |")
w("\nUniform (lin), log-uniform (log) or one third each (cat), Latin hypercube, seed 20261130. Every width is a bound, not a measured spread, so a share below is a share of this box, NOT a probability of failure. Outside the box: longer leads than 15 nH (the 22 nH point is in c13), regulator loops under 10 kHz, the boost's right-half-plane zero and its current ripple (the regulator is an averaged model, est).\n")
w(f"Draws run: {len(A)} without a capacitor, {len(B)} of them with 22 uF (10 uF effective, est) at the MaixCAM end. Corners: {len(C)}.")
w("The ngspice runs use a 1e-14 F shunt per node and gmin 1e-11 (the LTspice decks of c13 do too): some draws stall at the first step without it.\n")
w("## Limits: draws and corners, no capacitor\n\n| Quantity | Limit (tag) | Lowest or highest in the draws | Share over the limit, draws | Worst corner |\n|---|---|---|---|---|")
def row(nm, lim, k, lo, bad):
    q = mn(A, k) if lo else mx(A, k); c = mn(C, k) if lo else mx(C, k); n = sum(bad(r) for r in A)
    w(f"| {nm} | {lim} | {f(q,k):.3f} V ({q['id']}) | {n} of {len(A)} ({100*n/len(A):.0f} %) | {f(c,k):.3f} V ({c['id']}) |")
row("MaixCAM 5 V pin, lowest", "4.40 V (est)", "mxmin", 1, lambda r: f(r, "mxmin") < 4.4)
row("MaixCAM pin, lowest 1 us average", "4.40 V (est)", "mxfmin", 1, lambda r: f(r, "mxfmin") < 4.4)
row("Flow pin, lowest 1 us average", "4.5 V (spec)", "flfmin", 1, lambda r: f(r, "flfmin") < 4.5)
row("Flow pin, lowest instant", "4.5 V (spec, instant)", "flmin", 1, lambda r: f(r, "flmin") < 4.5)
row("XIAO UART margin, J3 clear of BAT+", "0 (spec thresholds)", "uart_away", 1, lambda r: f(r, "uart_away") < 0)
row("XIAO UART margin, J3 along BAT+ (forbidden)", "0 (spec thresholds)", "uart_along", 1, lambda r: f(r, "uart_along") < 0)
for nm, k in (("MaixCAM pin, highest instant", "mxmax"), ("MaixCAM pin, highest 1 us average", "mxfmax"), ("Flow pin, highest instant", "flmax"), ("Flow pin, highest 1 us average", "flfmax"), ("5V_IN, highest instant", "vimax"), ("5V_IN, highest 1 us average", "vifmax"), ("5 V pad against Matrix ground", "v5max"), ("XIAO VIN, highest", "xvmax")):
    row(nm, "5.5 V (est, see below)", k, 0, lambda r, k=k: f(r, k) > 5.5)
w(f"\nAt 22 nH (outside the box) the UART margin is 0.28 V (review run quoted in `bringup.md`).\n")
w("## The rail maximum: reviewer's 5.25 + 0.31 = 5.56 V\n")
a = [D[i] for i in ("H525_nominal_locked", "H525_nominal_braking")]
w(f"Confirmed at 5V_IN. Nominal parts, 7.5 nH, 24 A, 5.25 V set point, 4.35 V cell: {max(f(r,'vimax') for r in a):.3f} V instant, {max(f(r,'vifmax') for r in a):.3f} V as a 1 us average; MaixCAM pin {max(f(r,'mxmax') for r in a):.3f} V instant; flow pin {max(f(r,'flmax') for r in a):.3f} V.")
h = [r for r in C if r["id"][0] == "H"]; w(f"Worst corner: 5V_IN {max(f(r,'vimax') for r in h):.3f} V, MaixCAM pin {max(f(r,'mxmax') for r in h):.3f} V, 5V pad {max(f(r,'v5max') for r in h):.3f} V, XIAO VIN {max(f(r,'xvmax') for r in h):.3f} V (the XIAO is behind two Schottkys, so the SGM6029's 5.5 V is not reached).")
w("Parts on it: the feed, the XIAO's Schottky and the flow sensor lead (the flow pin follows 5V_IN). At the MaixCAM pin the highest is under 5.5 V with 22 uF output and 5.25 V (H525), and over it (5.61 V) only with 10 uF regulator output (HD525, corner). The flow sensor's maximum is not verified here. The TMI7003C, if fitted, is 5.5 V recommended, OVP 6.0 V typ, 7.0 V absolute (spec, V1.5). The peaks scale about 1:1 with the set point (calc from the corners): at a 5.10 V set point the 5.71 V corner is about 5.56 V at 5V_IN and 5.46 V at the MaixCAM pin. Which parts have a 5.5 V maximum is not settled: the flow sensor's is not verified here. Bring-up line 97 limits 5V to 5.5 V at no load only.\n")
w("## Inputs that matter\n\nLinear fit on standardised inputs over the draws, in mV per standard deviation of the input (a description of the box, not a prediction):\n")
names = [q for q in G.K if q != "mode"]
def fit(X, k):
    M = []; nn = list(names)
    for q in names:
        v = np.array([f(r, q) for r in X]); v = np.log(v) if G.P[q][3] == "log" else v; M.append((v - v.mean()) / v.std())
    for m in (1, 2): v = np.array([float(int(f(r, "mode")) == m) for r in X]); M.append((v - v.mean()) / v.std()); nn.append(G.MODES[m])
    M = np.array(M).T; y = np.array([f(r, k) for r in X]); z = y - y.mean(); b = np.linalg.lstsq(M, z, rcond=None)[0]; return 1 - ((z - M @ b) ** 2).sum() / (z ** 2).sum(), sorted(zip(nn, b * 1e3), key=lambda t: -abs(t[1]))
for k, nm in (("mxmin", "MaixCAM lowest"), ("flfmin", "flow lowest 1 us"), ("uart_away", "UART margin"), ("mxmax", "MaixCAM highest"), ("vimax", "5V_IN highest")):
    r2, d = fit(A, k); w(f"- {nm}: " + ", ".join(f"{n} {v:+.0f}" for n, v in d[:6]) + f" mV (in-sample fit R2 {r2:.2f}).")
w("\n## The 22 uF\n")
pr = np.array([(f(D[r["id"]], "mxmin"), f(D[r["id"] + "_22u"], "mxmin"), f(D[r["id"]], "mxmax"), f(D[r["id"] + "_22u"], "mxmax")) for r in A if r["id"] + "_22u" in D])
w(f"Pairs (same draw, with and without): {len(pr)}. The gain is {(pr[:,1]-pr[:,0]).min()*1e3:.0f} to {(pr[:,1]-pr[:,0]).max()*1e3:.0f} mV on the lowest, and the highest falls by {(pr[:,2]-pr[:,3]).min()*1e3:.0f} to {(pr[:,2]-pr[:,3]).max()*1e3:.0f} mV.")
w("\n| Corner | Lowest without | Lowest with 22 uF |\n|---|---|---|")
for r in C:
    t = D.get(r["id"] + "_22u")
    if t and r["id"][0] in "CD": w(f"| {r['id']} | {f(r,'mxmin'):.3f} | {f(t,'mxmin'):.3f} |")
fl = [r for r in A if f(r, "mxmin") < 4.4]; w(f"\nFailing draws, no capacitor: {[r['id'] for r in fl]}; with 22 uF: " + ", ".join(f"{r['id']} {f(D[r['id']+'_22u'],'mxmin'):.3f}" if r["id"] + "_22u" in D else r["id"] + " not run" for r in fl) + ".")
w("\n## Step size and LTspice\n\nCaps of 4, 2 and 1 ns give the same extremes to 0.04 mV on the worst low and worst high points. reltol was not swept. LTspice did not finish H525_nominal_locked. About 120 draws were planned; the Mac ran out of battery, so the first 104 of the 120-row hypercube ran and the strata are not complete.\n")
for i in ("V_4n", "C490_15n_4.7u_braking", "V_1n"):
    if i in D: w(f"- {i}: MaixCAM lowest {f(D[i],'mxmin'):.5f} V, highest {f(D[i],'mxmax'):.5f} V, flow 1 us lowest {f(D[i],'flfmin'):.5f} V, 5V_IN highest {f(D[i],'vimax'):.5f} V, UART {f(D[i],'uart_away'):.4f} V")
w("\n| Point | MaixCAM lowest ng / LT | MaixCAM highest ng / LT | Flow 1 us ng / LT | 5V_IN highest ng / LT | UART ng / LT |\n|---|---|---|---|---|---|")
for i, r in LT.items():
    q = D[i]; w(f"| {i} | {f(q,'mxmin'):.3f} / {f(r,'mxmin'):.3f} | {f(q,'mxmax'):.3f} / {f(r,'mxmax'):.3f} | {f(q,'flfmin'):.3f} / {f(r,'flfmin'):.3f} | {f(q,'vimax'):.3f} / {f(r,'vimax'):.3f} | {f(q,'uart_away'):.3f} / {f(r,'uart_away'):.3f} |")
w("\nWorst difference in this set: " + f"{max(abs(f(D[i],'mxmin')-f(r,'mxmin')) for i, r in LT.items())*1e3:.0f} mV on the MaixCAM pin. LTspice ran from the command line through the app's wine, as the repo's run_rev_e_pwr.sh does: mcp__ltspice__run_simulation uses ngspice here by default, and refused an .asc because the macOS app cannot netlist. mcp__ltspice__validate_netlist linted the decks (13 warnings, all from the split .include files).")
w("""
## MaixCAM Lite input limit

Read 30 November 2026.
- LicheeRV Nano schematic 70418 Rev 1.4, 24-3-28 (opened): VBUS carries C25 and C26, 2 x 10 uF (spec), and R65 0R ties VBUS to VSYS; VSYS carries C30 10 uF (spec) and the TMI7003C (U4) VIN1 to VIN3. So 30 uF nominal, about half at 5 V bias (est), on that board.
- TMI7003C V1.5 (opened): 2.5 to 5.5 V input (spec), 2.3 V UVLO typ, 6.0 V OVP typ, 7.0 V absolute maximum (spec).
- **Not verified: that the MaixCAM Lite uses the 70418 board.** Sipeed's MaixCAM pages say MaixCAM is based on the LicheeRV Nano core board and link the Nano schematic folder. No revision, and no Lite schematic, is named there. A Lite is mentioned only as a screenless version.
- The limit stays 4.40 V (est). The board in hand decides: read the silkscreen revision and the PMIC marking, then section 9's capacitance step.
- If it is the 70418 board the pin's true floor is the PMIC UVLO, 2.3 V typ, 2.5 V recommended minimum, and the 4.40 V figure is a comfort margin. Nothing in this study goes near 2.5 V (lowest 4.20 V, sim).

## Verdict on the 22 uF

Justified as the default fit at the MaixCAM end, on this evidence (sim, est inputs): it raised the pin in every pair run, and it lowered the peak in every pair run, and it costs 2 hand joints and about 0.02 g (est). It does not cover the worst corners: see the table, a 10 uF regulator output or a 15 nH lead with a 4.7 uF MaixCAM can stay under 4.40 V. It moves the flow pin by about 5 to 40 mV and the UART not at all, which the lead and the set point set. It is not a substitute for the 10 mm lead or the set point reading. The owner decides.
""")
open(os.path.join(G.H, "RESULTS_worst_case.md"), "w").write("\n".join(o) + "\n")
