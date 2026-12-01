#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e: puts the c11 (C5 return), c12 (fitted MaixCAM feed, quiet ground) and c13 (the same with the ground
bounce at 24 A) runs side by side in RESULTS_rev_e_fit.md. ngspice from out/rev_e_c1[123]_*.log, LTspice from out/lt_rev_e_c1[123]_*.log."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
VIL, VIH = 0.825, 2.475


def text(name):
    b = open(os.path.join(OUT, name), "rb").read()
    return b.decode("utf-16-le", "ignore") if b[1:2] == b"\0" else b.decode("latin1")


def meas(name):
    r = {}
    for ln in text(name).splitlines():
        m = re.match(r"^([a-z]\w*): .*?=\s*([-+0-9.eE]+)", ln.strip())
        if m:
            r[m.group(1)] = float(m.group(2))
    return r


def c11(name, tag=""):
    r = {}
    for m in re.finditer(r"result: " + tag + r"case (\d) edge (\d+) ns lc5 (\d+) nH: a low ([0-9.]*) high ([0-9.]*) ; b low ([0-9.]*) high ([0-9.]*)", text(name)):
        v = [float(x) if x else None for x in m.groups()[3:]]
        r[int(m.group(1)), int(m.group(2)), int(m.group(3))] = v
    return r


def mar(lo, hi):
    return min(VIL - lo, hi - VIH)


NAMES = {1: "Clocks locked, J3 wires away from the lead", 3: "Clocks locked, J3 along BAT+", 5: "Braking 24 A, J3 wires away", 9: "Braking 24 A, J3 along BAT+"}


def c13_ng(tag):
    r = {}
    p = os.path.join(OUT, f"rev_e_c13_{tag}.log")
    if os.path.exists(p):
        for ln in text(f"rev_e_c13_{tag}.log").splitlines():
            if ln.startswith("result:"):
                lab, mode, vr, vals = [x.strip() for x in ln[7:].split(";")]
                r[lab, mode, vr] = {k: float(v) for k, v in (x.split("=") for x in vals.split()) if v}
    return r


def c13_lt(tag):
    """Stepped LTspice log: {step index: {name: value}}."""
    r, name = {}, None
    if not os.path.exists(os.path.join(OUT, f"lt_rev_e_c13_{tag}.log")):
        return r
    for ln in text(f"lt_rev_e_c13_{tag}.log").splitlines():
        m = re.match(r"^Measurement: (\w+)", ln.strip())
        if m:
            name = m.group(1)
            continue
        m = re.match(r"^\s*(\d+)\s+([-+0-9.eE]+)\s+[-+0-9.eE]+\s+[-+0-9.eE]+", ln)
        if m and name:
            r.setdefault(int(m.group(1)) - 1, {})[name] = float(m.group(2))
    return r


SET = ["4.90", "4.95", "5.00", "5.05", "5.10"]
MODE = {"locked": "24 A, clocks locked", "drifting": "24 A, clocks drifting", "braking": "Braking 24 A, locked"}


def c13():
    o = ["## c13: the MaixCAM feed with the ground bounce of the 24 A lead and ESC model (sim)", "",
         "c12 tied the Matrix ground to the carrier ground. Here the regulator stands on the Matrix ground and c11's lead and ESC model (15 nH loop, 30 ns edges, 96 kHz, est) moves it against the carrier ground",
         "by about -0.5 to +0.5 V, so 5V_IN at the carrier moves with it and the pair has to turn Q10 off and on again at every edge. Harder than c8 in one way: the XIAO burst and the MaixCAM step come at the same",
         "instant. Q12 20 mV strong (largest drop), MaixCAM lead 80 nH and 5 V wire 15 nH (est), MaixCAM 10 uF (est), 2 ns step. Pass: the MaixCAM pin never under 4.40 V.", "",
         "**Transistor model: LTspice 26.0.2 `lib/cmp/standard.bjt`, 2N3906, mfg NXP (TR 250 ns, TF 350 ps), named Q3906_NXP in `net/rev_e_models.inc`.** Its storage time is about 630 ns at 10 mA / 1 mA / 1 mA (calc)",
         "against 225 ns maximum in onsemi's MMBT3906L sheet (spec), so it is the conservative side of the part. The runs before 30 November used a circulated 2N3906 set (TR 33.42 ns) that was wrongly labelled as the",
         "LTspice entry; their result lines are kept in `out/rev_e_raw_results_old_model.txt`, and these runs' in `out/rev_e_raw_results_nxp.txt`.", "",
         ]
    worsts = {}
    for pre, name in (("fit7", "7.5 nH, the 10 mm lead of the hard rule"), ("fit", "15 nH")):
        o += [f"### Lead loop {name}", "",
              "| Load | Mode | Set point V | MaixCAM pin lowest V, ngspice | LTspice | Margin to 4.40 V, the worse | Lowest 1 us average V | End average V | 5V_IN lowest V | Flow pin lowest / 1 us average V |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        worst, missing = (9, "", ""), 0
        for tag, lab in (("w25", "2.5 W"), ("a05", "0.5 A")):
            for m in MODE:
                n, l = c13_ng(f"{pre}_{tag}_{m}"), c13_lt(f"{pre}_{tag}_{m}")
                for i, vr in enumerate(SET):
                    a, b = n.get((f"fit {lab}", m, vr)), l.get(i)
                    if not a or not (b and "mxmin" in b):
                        missing += 1
                    if not a:
                        continue
                    for v, pg in ((a["mxmin"], "ngspice"), ((b or {}).get("mxmin"), "LTspice")):
                        if v is not None and v < worst[0]:
                            worst = (v, f"{lab}, {MODE[m]}, {vr} V", pg)
                    lo = min([a["mxmin"]] + ([b["mxmin"]] if b and "mxmin" in b else []))
                    o.append(f"| {lab} | {MODE[m]} | {vr} | {a['mxmin']:.3f} | " + (f"{b['mxmin']:.3f}" if b and "mxmin" in b else "not run") +
                             f" | {lo - 4.4:+.3f} | {a['mxfmin']:.3f} | {a['mxavg']:.3f} | {a['vimin']:.3f} | {a['flmin']:.3f} / {a['flfmin']:.3f} |")
        worsts[pre] = worst
        o += ["", f"**Worst at {name.split(',')[0]}: {worst[0]:.3f} V ({worst[1]}, {worst[2]}), {(worst[0] - 4.4) * 1e3:.0f} mV over 4.40 V.**" + (f" {missing} points missing." if missing else " All 30 points in both programs."), ""]
    o += ["The same transient at 4.90 V and 2.5 W with other parts, 15 nH (ngspice):", "", "| Feed | Mode | MaixCAM pin lowest V | Before the step V | End average V |", "|---|---|---|---|---|"]
    for tag, name in (("d34", "DSL34, release d"), ("old", "Ideal diode, R10 10k, R11 47k (first release e build)"), ("r22", "R10 2.2k, R11 10k"), ("r1k", "R10 1k, R11 4.7k"),
                      ("fit_w25_locked", "**R10 680 ohm, R11 3.3k, as fitted**"), ("fit_w25_braking", "**R10 680 ohm, R11 3.3k, as fitted**")):
        for (lab, m, vr), a in c13_ng(tag).items():
            if vr == "4.90":
                o.append(f"| {name} | {MODE[m]} | {a['mxmin']:.3f} | {a['mxpre']:.3f} | {a['mxavg']:.3f} |")
    o += ["", "As fitted, pair matching and the battery lead loop, 4.90 V, 2.5 W (ngspice):", "", "| Case | Mode | MaixCAM pin lowest V | Flow pin lowest / 1 us average V | Matrix GND against carrier GND V |", "|---|---|---|---|---|"]
    for tag, name in (("m1", "Pair matched"), ("w", "Q12 20 mV weak"), ("fit7_w25_locked", "Lead loop 7.5 nH"), ("fit7_w25_braking", "Lead loop 7.5 nH"), ("lead10", "Lead loop 10 nH"), ("fit_w25_locked", "Lead loop 15 nH, the model"),
                      ("fit_w25_braking", "Lead loop 15 nH, the model"), ("lead22", "Lead loop 22 nH")):
        for (lab, m, vr), a in c13_ng(tag).items():
            if vr == "4.90":
                o.append(f"| {name} | {MODE[m]} | {a['mxmin']:.3f} | {a['flmin']:.3f} / {a['flfmin']:.3f} | {a['mgmin']:.2f} to {a['mgmax']:.2f} |")
    o += ["", "The MaixCAM on its own USB with the aircraft at 24 A, set point and USB as shown, pair weak (holds Q10 on longest) and strong (ngspice). Net is the average over the last 0.2 ms, positive into the rail:", "",
          "| Case | Mode | Set point V | Highest for an instant mA | Net into the rail mA |", "|---|---|---|---|---|"]
    for tag in ("usb_w", "usb_s"):
        for (lab, m, vr), a in c13_ng(tag).items():
            o.append(f"| {lab} | {MODE[m]} | {vr} | {max(0, a['bkmax']) * 1e3:.0f} | {a['bkavg'] * 1e3:+.1f} |")
    return o + [""]


def raw_note():
    """One text file with every result line of the c12 and c13 runs, so that each figure can be traced to its run."""
    import glob
    o = ["# c12 and c13 result lines, transistor model Q3906_NXP (LTspice standard.bjt 2N3906, mfg NXP). ngspice 46 and LTspice 26.0.2.", ""]
    for p in sorted(glob.glob(os.path.join(OUT, "rev_e_c1[23]_*.log"))) + sorted(glob.glob(os.path.join(OUT, "lt_rev_e_c1[23]_*.log"))):
        o.append("## out/" + os.path.basename(p))
        for ln in text(os.path.basename(p)).splitlines():
            if "result:" in ln or ln.startswith("Measurement: ") or re.match(r"^\s+\d+\s+[-0-9.eE+]+\s", ln) or re.match(r"^[a-z]\w*: .*=", ln):
                o.append(ln.strip())
        o.append("")
    open(os.path.join(OUT, "rev_e_raw_results_nxp.txt"), "w").write("\n".join(o))


def main():
    raw_note()
    e, d = c11("rev_e_c11_c5loop.log"), c11("rev_e_c11_reld.log", "reld ")
    lt = {k: meas(f"lt_rev_e_c11_{i}.log") for i, k in enumerate([(3, 30, 0), (3, 30, 50), (3, 10, 50), (9, 30, 0), (9, 30, 50), (9, 10, 50)], 1)}
    o = ["# Release e: C5 return (gate 2b), the MaixCAM feed, and the feed with the ground bounce", "",
         "Design calculation. Nothing here is built or measured. Written by `rev_e_fit_summarise.py`. Decks: `rev_e_c11_gen.py`, `rev_e_c12_gen.py`, `rev_e_c13_gen.py`.", "",
         "## c11: XIAO FC receive level with the inductance of C5's ground return in series with C5 (sim)", "",
         "Each receive branch has its own line (the study hung four on one line and read 0.42 / 2.88 V). Thresholds 0.825 and 2.475 V (spec). Margin is the smaller",
         "of the low and the high. 0 nH is an ideal return, 50 nH is the bound for 37.4 mm (44 nH for an isolated 0.3 mm strip plus 6 nH, calc). The released board's",
         "return is 14.3 mm, about 17 nH on the same bound (calc).", "",
         "| Case | Edge ns | Release d as it is, C5 not fitted: low / high V | Margin V | Release d path with C5: low / high V | Margin V | Release e, C5, 0 nH: low / high V | Margin V | Release e, C5, 50 nH: low / high V | Margin V |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda a, b: "-" if a is None else f"{a:.3f} / {b:.3f}"
    g = lambda a, b: "-" if a is None else f"{mar(a, b):+.3f}"
    worst_e, worst_d, worst_db = 9, 9, 9
    for c in (1, 3, 5, 9):
        for te in (10, 25, 30, 50):
            x = d.get((c, te, 50), [None] * 4)
            y0, y5 = e[c, te, 0], e[c, te, 50]
            o.append(f"| {c}. {NAMES[c]} | {te} | {f(*x[:2])} | {g(*x[:2])} | {f(*x[2:])} | {g(*x[2:])} | {f(*y0[2:])} | {g(*y0[2:])} | {f(*y5[2:])} | {g(*y5[2:])} |")
            worst_e = min(worst_e, mar(*y0[2:]), mar(*y5[2:]))
            if x[0] is not None:
                worst_d, worst_db = min(worst_d, mar(*x[:2])), min(worst_db, mar(*x[2:]))
    big = max(abs(e[c, 30, 1000][k] - e[c, 30, 0][k]) for c in (3, 9) for k in (2, 3))
    fif = max(abs(e[k[0], k[1], 50][j] - e[k[0], k[1], 0][j]) for k in e if k[2] == 50 for j in (2, 3))
    o += ["", f"**Worst margin, ngspice: release e {worst_e:+.3f} V with the return included, release d as it is {worst_d:+.3f} V (C5 not fitted), release d with C5 {worst_db:+.3f} V.**",
          f"The 50 nH return moves the level by at most {fif * 1e6:.0f} uV at every edge rate run, and 1000 nH (30 ns edges only) by at most {big * 1e6:.0f} uV.",
          "Release d's 25 ns and faster cases cross a threshold: its margin is a function of the edge, which is an estimate (30 ns, est).", "",
          "LTspice, 2 ns step (1 ns at 10 ns):", "", "| Case, edge, return | C5 fitted: low / high V | Margin V | ngspice margin V | C5 not fitted: low / high V |", "|---|---|---|---|---|"]
    wl = 9
    for k, m in lt.items():
        wl = min(wl, mar(m["lb"], m["hb"]))
        o.append(f"| {k[0]}, {k[1]} ns, {k[2]} nH | {m['lb']:.3f} / {m['hb']:.3f} | {mar(m['lb'], m['hb']):+.3f} | {mar(*e[k][2:]):+.3f} | {m['la']:.3f} / {m['ha']:.3f} |")
    o += ["", f"LTspice's worst is {wl:+.3f} V, the worse of the two programs is {min(wl, worst_e):+.3f} V. **That is {(0.40 - min(wl, worst_e)) * 1e3:.0f} mV under 0.40 V, with or without the return.**", ""]
    o += ["## c12: the fitted MaixCAM feed on the routed copper, quiet ground (sim)", "",
          "Q10 AO3401A, Q11 and Q12 as LTspice's standard.bjt 2N3906 (NXP), R10 680 ohm, R11 3.3k, F4 bridged. c8's worst transient (3.30 V cell, 0 C, XIAO burst with the 150 mA range sensor, MaixCAM 1.2 W to its peak).",
          "Copper from the released board (calc, `check_feed.py`): 2.97 mOhm WP7 to F4, 0.60 in F4's bridge, 0.25 to Q10, 3.59 Q10 to J6 pin 2, so **7.40 mOhm of 5 V feed copper** (release d: 40.97),",
          "and 7.66 mOhm of ground from J6 pin 1 to BAT- (release d: 6.60). Q11's emitter taps the 5 V column, 3.9 mV under Q10's drain with the XIAO on (calc, included).", "",
          "| Case | Set point V | MaixCAM pin lowest V, ngspice | LTspice | Margin to 4.40 V | Feed drop at the peak V, ngspice | LTspice | Flow lowest V | XIAO VIN lowest V |", "|---|---|---|---|---|---|---|---|---|"]
    ltm = {i: meas(f"lt_rev_e_c12_{i}.log") for i in (1, 2, 3)}
    for m in re.finditer(r"result: feed (\d) \((.*?)\) set point ([0-9.]+) V: 5 V pad lowest ([0-9.]+) V; MaixCAM lowest ([0-9.]+) V, at peak ([0-9.]+) V; feed drop at peak ([0-9.]+) V; "
                         r"XIAO VIN lowest ([0-9.]+) V; flow lowest ([0-9.]+) V", text("rev_e_c12_feed.log")):
        i, lab, vr, _v5, mx, _pk, df, xv, fl = m.groups()
        L = ltm[int(i)] if vr == "4.90" else None
        o.append(f"| {lab} | {vr} | {float(mx):.3f} | {L['mxmin']:.3f} | {float(mx) - 4.4:+.3f} | {float(df):.3f} | {L['dfpk']:.3f} | {float(fl):.3f} | {float(xv):.3f} |" if L else
                 f"| {lab} | {vr} | {float(mx):.3f} | not run | {float(mx) - 4.4:+.3f} | {float(df):.3f} | not run | {float(fl):.3f} | {float(xv):.3f} |")
    o += ["", "The DSL34 bound on the same transient: 4.318 V at 4.90 V, 4.423 V at 5.00 V (`RESULTS.md`, `RESULTS_rev_e.md`).", "",
          "The MaixCAM on its own USB or on a PC, Q12 20 mV weak (est, the case that holds Q10 on longest), ngspice. Q11 tap is F4 pad 1 minus Q11's emitter. A host below the rail",
          "is fed by it: the last column is what flows into a host that does not block VBUS (0.2 ohm, est).", "",
          "| Case | Back into the rail, highest mA | Settled mA | 5V_IN settled V | Q11 reverse VEB V (limit 5, spec) | Out of the rail into the host A |", "|---|---|---|---|---|---|"]
    for m in re.finditer(r"result: back \d \((.*?)\): into the rail highest ([-0-9.Ee+]+) A, settled ([-0-9.Ee+]+) A; 5V_IN settled ([-0-9.Ee+]+) V; MaixCAM ([0-9.]+) V; Q11 reverse VEB ([-0-9.Ee+]+) V", text("rev_e_c12_back.log")):
        lab, hi, se, v5, mx, ve = m.groups()
        vu = float(re.search(r"(?:USB|VBUS) ([0-9.]+) V", lab).group(1))
        o.append(f"| {lab} | {max(0.0, float(hi)) * 1e3:.2f} | {max(0.0, float(se)) * 1e3:.2f} | {float(v5):.3f} | {max(0.0, float(ve)):.2f} | {max(0.0, 5 * (float(mx) - vu)):.2f} |")
    o += ["", "LTspice stopped on this transient in the 29 November study; with starting values, gmin 1e-10 and a 0.1 pF shunt it runs in under 3 s and agrees within 0.4 mV. The back-feed decks",
          "are ngspice only here; the study's standalone back-feed decks agree between the two programs within 0.55 %.", ""]
    o += c13()
    open(os.path.join(HERE, "RESULTS_rev_e_fit.md"), "w").write("\n".join(o))
    print("wrote RESULTS_rev_e_fit.md", worst_e, worst_d, worst_db, wl)


main()
