#!/usr/bin/env python3
"""PURSUIT-1 carrier release f: every run against release e's logs. Writes tables.md (pasted into RESULTS_rev_f.md). Design calculation only."""
import csv, os, re
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, "..", "carrier")
NUM = r"([-+0-9.eE]+)"
def rd(p):
    b = open(p, "rb").read(); return b.decode("utf-16-le", "ignore") if b[1:2] == b"\0" else b.decode("latin1")
def ng(d, n): return [l[7:].strip() for l in rd(os.path.join(d, "out", n + ".log")).splitlines() if l.startswith("result:")]
def lt(d, n):
    out, key = {}, None; p = os.path.join(d, "out", "lt_" + n + ".log")
    if not os.path.exists(p): return out
    for l in rd(p).splitlines():
        m = re.match(r"^Measurement: (\w+)", l.strip()); s = re.match(r"^([a-z]\w*): .*?=\s*([-+0-9.eE]+)", l.strip())
        if m: key = m[1]; continue
        if s: out.setdefault(s[1], {})[1] = float(s[2]); continue
        q = l.split()
        if key and len(q) > 1 and q[0].isdigit():
            try: out.setdefault(key, {})[int(q[0])] = float(q[1])
            except ValueError: pass
        elif not l.strip(): key = None if not l.strip() and False else key
    return out
w = []
def tab(title, head): w.extend(["", "### " + title, "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)])
def row(*a): w.append("| " + " | ".join(str(x) for x in a) + " |")
f3 = lambda x: "-" if x is None else f"{x:.3f}"
PK = {"2": "2", "1": "1 fuse open"}
# c6
for dname in (E, H): pass
Le, Lf = lt(E, "c6_load"), lt(H, "c6_load")
tab("c6 pads under load, V (ngspice; LTspice in brackets)", ["Packs", "Cell", "8.7 A, e", "8.7 A, f", "24 A, e", "24 A, f", "Change at 24 A mV"])
g = lambda l: re.search(rf"packs (\d) voc {NUM}: pads {NUM} V at 8.7 A, {NUM} V at 24 A", l)
for k, (a, b) in enumerate(zip([x for x in ng(E, "c6_fuse") if x.startswith("load")], [x for x in ng(H, "c6_fuse") if x.startswith("load")]), 1):
    a, b = g(a), g(b); row(PK[a[1]], a[2], f3(float(a[3])), f"{float(b[3]):.3f} ({Lf['vp87'][k]:.3f})", f3(float(a[4])), f"{float(b[4]):.3f} ({Lf['vp24'][k]:.3f})", f"{(float(b[4]) - float(a[4])) * 1e3:+.0f}")
S, Se = lt(H, "c6_short"), lt(E, "c6_short")
tab("c6 hard shorts: peak A in fuse 1 and 20 A fuse opening, ms", ["Short", "Packs", "Cell", "Peak e", "Peak f (LT)", "Opens e", "Opens f (LT)", "25 A opens e", "25 A opens f"])
g = lambda l: re.search(rf"short (\S+) packs (\d) voc {NUM}: fuse 1 at {NUM} A after 0.1 ms, peak {NUM} A; opens in\s*{NUM}? ms \(20 A curve\),\s*{NUM}? ms", l)
v = lambda x: None if x is None else float(x); f1 = lambda x: "over 1500" if x is None else f"{x:.1f}"
for k, (a, b) in enumerate(zip([x for x in ng(E, "c6_fuse") if x.startswith("short")], [x for x in ng(H, "c6_fuse") if x.startswith("short")]), 1):
    a, b = g(a), g(b); t = S.get("t20", {}).get(k)
    row(a[1].replace("m", " mOhm"), PK[a[2]], a[3], f1(v(a[5])), f"{v(b[5]):.1f} ({S['ipk'][k]:.1f})", f1(v(a[6])), f"{f1(v(b[6]))} ({f1(t * 1e3 - 1) if t else '-'})", f1(v(a[7])), f1(v(b[7])))
tab("c6 resistive faults, two packs: A per fuse (31.6 A is the start of the average curve)", ["Fault mOhm", "Cell", "e", "f (LT)"])
F = lt(H, "c6_fault"); g = lambda l: re.search(rf"fault {NUM} ohm packs (\d) voc {NUM}: fuse current {NUM} A", l); cr = {"e": {}, "f": {}}
for k, (a, b) in enumerate(zip([x for x in ng(E, "c6_fuse") if x.startswith("fault")], [x for x in ng(H, "c6_fuse") if x.startswith("fault")]), 1):
    a, b = g(a), g(b)
    if a[2] != "2": continue
    cr["e"].setdefault(a[3], []).append((float(a[1]), float(a[4]))); cr["f"].setdefault(a[3], []).append((float(b[1]), float(b[4])))
    if 0.02 <= float(a[1]) <= 0.06: row(f"{float(a[1]) * 1e3:.0f}", a[3], f"{float(a[4]):.1f}", f"{float(b[4]):.1f} ({abs(F['if1'].get(k, 0)):.1f})")
for r in "ef":
    for vc, p in cr[r].items():
        for (r0, i0), (r1, i1) in zip(p, p[1:]):
            if i0 >= 31.6 > i1: w.append(f"\nRelease {r}, {vc} V: the fault that holds each fuse at 31.6 A is {(r0 + (1 / 31.6 - 1 / i0) / (1 / i1 - 1 / i0) * (r1 - r0)) * 1e3:.1f} mOhm.")
w += ["", "Unmatched packs: " + "; ".join(x[10:] for x in ng(H, "c6_fuse") if x.startswith("unm")) + ". Release e: " + "; ".join(x[10:] for x in ng(E, "c6_fuse") if x.startswith("unm"))]
# c7
g = lambda l: [float(x) for x in re.search(rf"pad ripple {NUM} V hover, {NUM} V burst; pad lowest {NUM} V, burst mean {NUM} V, hover mean {NUM} V, hover lowest {NUM} V, highest {NUM} V \(raw spike {NUM} V\); bank {NUM} A hover, {NUM} A burst; each part {NUM} A, {NUM} A; lead drop peak {NUM} V", l).groups()]
CN = ["2 packs locked", "2 packs drifting", "1 fuse open locked", "1 fuse open drifting"]
B = lt(H, "c7_bank")
tab("c7 bank, 24 A, lead link 15 nH as release e, and 7.5 nH", ["Cell", "Case", "Ripple e", "Ripple f (LT)", "Pads lowest e", "Pads lowest f (LT)", "Pads lowest f, 7.5 nH", "A rms per part e", "f (LT)", "Mean minus lowest e / f", "Lead drop peak e / f / f 7.5 nH"])
for k, (a, b, c) in enumerate(zip(ng(E, "c7_bank"), ng(H, "c7_bank"), ng(H, "c7_bank_7n"))):
    cell = re.search(r"cell (\S+)", a)[1]; a, b, c = g(a), g(b), g(c)
    row(cell, CN[k % 4], f3(a[1]), f"{b[1]:.3f} ({B['ppb'][k + 1]:.3f})", f3(a[2]), f"{b[2]:.3f} ({B['vmin'][k + 1]:.3f})", f3(c[2]), f"{a[11]:.2f}", f"{b[11]:.2f} ({B['irb'][k + 1] / 4:.2f})", f"{a[3] - a[2]:.3f} / {b[3] - b[2]:.3f}", f"{a[12]:.2f} / {b[12]:.2f} / {c[12]:.2f}")
    if k < 4: w_t = w
    for vv in (3.15,):
        if k == 0: w0 = (vv - (a[3] - a[2]), vv - (b[3] - b[2]), vv - (c[3] - c[2]))
w += ["", f"Pads lowest when the loaded reading is 3.15 V, 24 A locked: e {w0[0]:.3f}, f {w0[1]:.3f}, f with a 7.5 nH lead {w0[2]:.3f} V (ngspice)."]
P = lt(H, "c7b_bus"); r = {}
for d, n, key in ((E, "c7b_bus", "e"), (H, "c7b_bus", "f"), (H, "c7b_bus_7n", "f7")):
    for l in ng(d, n):
        m = re.search(rf"bank (\S+) mode (-?\d+) case (\d): bank peak {NUM} V, pads 1 us peak {NUM} V, pads raw peak {NUM} V", l)
        if m[1] == "1320u": r[key, int(m[2]), int(m[3])] = [float(m[i]) for i in (4, 5, 6)]
tab("c7b peak bus, 4.35 V cell, V", ["Mode", "Case", "Bank peak e", "f (LT)", "Pads 1 us e", "f (LT)", "Pads raw edge e", "f (LT)", "f 7.5 nH: bank / 1 us / raw"])
for mi, md in enumerate((24, -24)):
    for c in (1, 2, 3, 4):
        a, b, q = r["e", md, c], r["f", md, c], r["f7", md, c]; k = mi * 4 + c
        row("run" if md > 0 else "brake", CN[c - 1], f3(a[0]), f"{b[0]:.3f} ({P['vbk'][k]:.3f})", f3(a[1]), f"{b[1]:.3f} ({P['vav'][k]:.3f})", f3(a[2]), f"{b[2]:.3f} ({P['vpk'][k]:.3f})", f"{q[0]:.3f} / {q[1]:.3f} / {q[2]:.3f}")
# c11
def c11(d, n):
    return {(int(m[1]), int(m[2]), int(m[3])): min(.825 - float(m[4]), float(m[5]) - 2.475) for l in ng(d, n) for m in [re.search(r"case (\d) edge (\d+) ns lc5 (\d+) nH:.*; b low ([0-9.]+) high ([0-9.]+)", l)] if m}
a, b, c = c11(E, "rev_e_c11_c5loop"), c11(H, "rev_e_c11_c5loop"), c11(H, "c11_lead7")
tab("c11 UART margin, V (C5 fitted, 50 nH return, worst of edges 10 to 50 ns)", ["Case", "e, 15 nH lead", "f, 15 nH", "f, 7.5 nH"])
N = {1: "locked, J3 away", 3: "locked, J3 along BAT+", 5: "braking, J3 away", 9: "braking, J3 along BAT+"}
for k in N: row(N[k], *[f3(min(v for (x, _, l), v in q.items() if x == k)) for q in (a, b, c)])
tab("c11 LTspice margin, V", ["Case, edge, return", "e", "f"])
for i, k in enumerate(["3, 30 ns, 0 nH", "3, 30 ns, 50 nH", "3, 10 ns, 50 nH", "9, 30 ns, 0 nH", "9, 30 ns, 50 nH", "9, 10 ns, 50 nH"], 1):
    q = [min(.825 - x["lb"][1], x["hb"][1] - 2.475) if x else None for x in (lt(E, f"rev_e_c11_{i}"), lt(H, f"rev_e_c11_{i}"))]; row(k, *[f3(x) for x in q])
# c12
def c12(d, n):
    return [(m[1], m[2], float(m[3]), float(m[4]), float(m[5]), float(m[6])) for l in ng(d, n) for m in [re.search(rf"feed (\d) .*set point {NUM} V: 5 V pad lowest {NUM} V; MaixCAM lowest {NUM} V.*XIAO VIN lowest {NUM} V; flow lowest {NUM} V", l)] if m]
tab("c12 quiet ground, MaixCAM pin lowest V (LTspice in brackets, 4.90 V only)", ["Case", "Set point", "e", "f 15 nH", "f 25 nH", "f 35 nH", "Flow lowest e / f 25 nH", "Margin to 4.40, f worst"])
e, fs = c12(E, "rev_e_c12_feed"), {lw: c12(H, f"c12_feed_lw{lw}") for lw in (15, 25, 35)}
for k, a in enumerate(e):
    x = []
    for lw in (15, 25, 35):
        q = lt(H, f"c12_{a[0]}_lw{lw}"); x.append(f"{fs[lw][k][3]:.3f}" + (f" ({q['mxmin'][1]:.3f})" if a[1] == "4.90" and q else ""))
    row(a[0], a[1], f3(a[3]), *x, f"{a[5]:.3f} / {fs[25][k][5]:.3f}", f"{min(fs[l][k][3] for l in fs) - 4.4:+.3f}")
w += ["", "c12 back-feed (ngspice), largest into the rail mA / Q11 reverse VEB V: " + " ; ".join(f"{r_}: {max(float(m[1]) for m in q) * 1e3:.3f} / {max(float(m[2]) for m in q):.2f}" for r_, d in (("e", E), ("f", H)) for q in [[re.search(rf"into the rail highest {NUM} A.*VEB {NUM} V", l) for l in ng(d, "rev_e_c12_back")]])]
# c13
def c13(d, n):
    o = {}
    for l in ng(d, n):
        p = [x.strip() for x in l.split(";")]; o[p[1], p[2]] = {a: float(b) for a, b in re.findall(r"(\w+)=([-+0-9.eE]+)", p[3])}
    return o
SET = ["4.90", "4.95", "5.00", "5.05", "5.10"]; WORST = {}
mx4 = lambda x: "-" if x is None else f"{x:.4f}"
for L, pre in (("7", "fit7"), ("15", "fit")):
    tab(f"c13 MaixCAM pin lowest V, lead {'7.5' if L == '7' else '15'} nH, set point 4.90 V. ngspice (LTspice)", ["Load", "Mode", "e (link 15 nH)", "f 15 nH", "f 25 nH", "f 35 nH", "Worst margin to 4.40 f", "Flow instant, e", "f 15 / 25 / 35", "Flow 1 us, e", "f 15 / 25 / 35 (LT 25)"])
    for tag in ("w25", "a05"):
        for m in ("locked", "drifting", "braking"):
            a = c13(E, f"rev_e_c13_{pre}_{tag}_{m}")[m, "4.90"]; le = lt(E, f"rev_e_c13_{pre}_{tag}_{m}")
            q = {lw: c13(H, f"c13f_{L}_{tag}_{m}_lw{lw}")[m, "4.90"] for lw in (15, 25, 35)}; l = {lw: lt(H, f"c13f_{L}_{tag}_{m}_lw{lw}") for lw in q}
            lo = min([x["mxmin"] for x in q.values()] + [x["mxmin"][1] for x in l.values() if x]); allf = [x for x in l.values() if x]
            row(tag, m, f"{a['mxmin']:.3f} ({le['mxmin'][1]:.3f})", *[f"{q[x]['mxmin']:.3f}" + (f" ({l[x]['mxmin'][1]:.3f})" if l[x] else "") for x in q], f"{lo - 4.4:+.3f}", f3(a["flmin"]), " / ".join(f3(q[x]["flmin"]) for x in q), f3(a["flfmin"]), " / ".join(f3(q[x]["flfmin"]) for x in q) + (f" ({l[25]['flfmin'][1]:.3f})" if l[25] else ""))
            for k in ("mxmin", "flmin", "flfmin"):
                z = min([x[k] for x in q.values()] + [x[k][1] for x in l.values() if x]); ze = min(a[k], le[k][1])
                WORST[L, k] = (min(WORST.get((L, k), (9, 9))[0], z), min(WORST.get((L, k), (9, 9))[1], ze))
w += ["", "Worst of all c13 points at 4.90 V, both programs, release f (release e): " + "; ".join(f"lead {'7.5' if L == '7' else 15} nH {k}: {v_[0]:.3f} ({v_[1]:.3f})" for (L, k), v_ in WORST.items())]
tab("c13 all set points, link 25 nH, MaixCAM pin lowest V (ngspice f / LTspice f / worse of e's two)", ["Lead", "Load", "Mode", *SET])
for L, pre in (("7", "fit7"), ("15", "fit")):
    for tag in ("w25", "a05"):
        for m in ("locked", "drifting", "braking"):
            f, l, e_, le = c13(H, f"c13f_{L}_{tag}_{m}_lw25"), lt(H, f"c13f_{L}_{tag}_{m}_lw25"), c13(E, f"rev_e_c13_{pre}_{tag}_{m}"), lt(E, f"rev_e_c13_{pre}_{tag}_{m}")
            ix = (lambda i: i + 1) if tag == "w25" else (lambda i: {0: 1, 4: 2}.get(i))
            row("7.5" if L == "7" else "15", tag, m, *[f"{f[m, s]['mxmin']:.3f} / {f3(l.get('mxmin', {}).get(ix(i))) if l else '-'} / {min(e_[m, s]['mxmin'], le['mxmin'][i + 1]):.3f}" for i, s in enumerate(SET)])
tab("c13 other cases, 4.90 V, 2.5 W, ngspice (link 25 nH unless named)", ["Case", "Mode", "MaixCAM lowest", "Flow instant / 1 us", "Matrix GND against carrier GND V", "e"])
EN = {"m1": "m1", "w": "w", "lead10": "lead10", "lead22": "lead22"}
for nm in ("drawn", "gnd7", "gnd15", "lead10", "lead22", "m1", "w", "awg24", "pad2", "twist"):
    for (m, s), q in c13(H, "c13f_" + nm).items():
        ee = c13(E, "rev_e_c13_" + EN[nm]).get((m, s)) if nm in EN else None
        row(nm, m, f"{q['mxmin']:.4f}", f"{q['flmin']:.3f} / {q['flfmin']:.3f}", f"{q['mgmin']:.2f} to {q['mgmax']:.2f}", f3(ee["mxmin"]) if ee else "-")
tab("c13 MaixCAM on its own USB: highest instant mA / net mA", ["Deck", "Mode, set point", "e", "f"])
for t in ("usb_w", "usb_s"):
    for le_, lf_ in zip(ng(E, "rev_e_c13_" + t), ng(H, "c13f_" + t)):
        q = lambda l: {a: float(b) for a, b in re.findall(r"(\w+)=([-+0-9.eE]+)", l)}; a, b = q(le_), q(lf_)
        row(le_.split(";")[0], le_.split(";")[1] + le_.split(";")[2], f"{max(0, a['bkmax']) * 1e3:.0f} / {a['bkavg'] * 1e3:+.1f}", f"{max(0, b['bkmax']) * 1e3:.0f} / {b['bkavg'] * 1e3:+.1f}")
# sensitivity
se = {}
for l in rd(os.path.join(E, "out", "rev_e_c13_sens.log")).splitlines():
    m = re.match(r"(.*): result: s\d+; (\w+);", l)
    if m: se.setdefault(m[1], {})[m[2]] = {a: float(b) for a, b in re.findall(r"(\w+)=([-+0-9.eE]+)", l)}
sf = {}
for l in rd(os.path.join(H, "out", "sens.log")).splitlines():
    p = [x.strip() for x in l.split(";")]; sf.setdefault((p[0], p[1][5:], int(p[2][5:])), {})[p[4]] = {a: float(b) for a, b in re.findall(r"(\w+)=([-+0-9.eE]+)", l)}
tab("c13 sensitivity, ngspice, worse of locked and braking, 4.90 V", ["Lead nH", "Case", "MaixCAM e", "f 15 / 25 / 35 nH", "Margin to 4.40, f worst", "Flow instant e", "f 15 / 25 / 35", "Flow 1 us f 15 / 25 / 35"])
def ekey(lab, nh):
    for k in (lab, lab + ", lead 7.5 nH", "Lead 7.5 nH"):
        if nh == "15" and k == lab and k in se and "lead 7.5" not in k: return k
        if nh == "7.5" and k in se and ("7.5 nH" in k): 
            if k != "Lead 7.5 nH" or lab == "As c13": return k
    return None
for (lab, nh, lw) in sf:
    if lw != 15: continue
    z = {x: {k: min(sf[lab, nh, x][m][k] for m in sf[lab, nh, x]) for k in ("mxmin", "flmin", "flfmin")} for x in (15, 25, 35)}; ek = ekey(lab, nh); q = {k: min(v_[k] for v_ in se[ek].values()) for k in ("mxmin", "flmin")} if ek else None
    row(nh, lab, f3(q["mxmin"]) if q else "-", " / ".join(f3(z[x]["mxmin"]) for x in z), f"{min(z[x]['mxmin'] for x in z) - 4.4:+.3f}", f3(q["flmin"]) if q else "-", " / ".join(f3(z[x]["flmin"]) for x in z), " / ".join(f3(z[x]["flfmin"]) for x in z))
# c14
C = lambda p: {r_["id"]: r_ for r_ in csv.DictReader(open(p))}
ce, cf = C(os.path.join(E, "worst_case/results.csv")), C(os.path.join(H, "worst_case/results.csv"))
lp = os.path.join(H, "worst_case/lt_results.csv"); cl = C(lp) if os.path.exists(lp) else {}
tab("c14 corners (ngspice; LTspice in brackets), link 25 nH and, where run, 15 / 35 nH", ["Corner", "MaixCAM lowest e", "f 25 nH", "f 15 / 35", "Flow 1 us e", "f 25", "5V_IN highest e", "f 25", "MaixCAM highest e", "f 25", "UART away e", "f", "Pad lowest e", "f"])
for i, r_ in cf.items():
    if "_lw" in i: continue
    o = ce.get(i); G = lambda k, n=3: f"{float(o[k]):.{n}f}" if o else "-"; K = lambda k: f"{float(r_[k]):.3f}" + (f" ({float(cl[i][k]):.3f})" if i in cl else "")
    s = [(f"{float(cf[i + '_lw' + x]['mxmin']):.3f}" if i + "_lw" + x in cf else "-") for x in ("15", "35")]
    row(i, G("mxmin"), K("mxmin"), " / ".join(s), G("flfmin"), K("flfmin"), G("vimax"), K("vimax"), G("mxmax"), K("mxmax"), G("uart_away"), K("uart_away"), G("padmin"), K("padmin"))
open(os.path.join(H, "tables.md"), "w").write("\n".join(w) + "\n"); print("ok", len(w))
