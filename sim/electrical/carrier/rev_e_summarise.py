#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e study, items 3 and 4: ngspice and LTspice results side by side in RESULTS_rev_e.md.

Reads out/rev_e_*.log (ngspice result lines) and out/lt_rev_e_*.log (LTspice .meas output). Design calculation only.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
NUM = r"([-+0-9.eE]+|nan|inf)"
WORST = {}


def ng(name):
    p = os.path.join(HERE, "out", f"{name}.log")
    if not os.path.exists(p):
        return []
    with open(p, errors="ignore") as f:
        return [l[8:].strip() for l in f if l.startswith("result:")]


def lt(name):
    """LTspice .meas output as {meas: {step: value}}; a run without .step is step 1."""
    p = os.path.join(HERE, "out", f"lt_{name}.log")
    if not os.path.exists(p):
        return {}
    text = open(p, "rb").read().decode("utf-8", "ignore").replace("\x00", "")
    out, key = {}, None
    for line in text.splitlines():
        m = re.match(r"^(\w+): .*?\bAT\s+([-+0-9.eE]+)", line) or re.match(r"^(\w+): .*?=\s*([-+0-9.eE]+)", line)
        if m and not line.startswith("Measurement"):
            out.setdefault(m[1].lower(), {})[1] = float(m[2])
            continue
        if line.startswith("Measurement:"):
            key = line.split()[1].lower()
            out[key] = {}
        elif key and line.strip():
            p_ = line.split()
            if p_[0].isdigit() and len(p_) > 1:
                try:
                    out[key][int(p_[0])] = float(p_[1])
                except ValueError:
                    pass
        elif key:
            key = None
    return out


def pair(group, a, b, digits=3, scale=1.0):
    if a is None and b is None:
        return "-"
    if a is None or b is None:
        fa = f"{a * scale:.{digits}f}" if a is not None else "-"
        fb = f"{b * scale:.{digits}f}" if b is not None else "-"
        return f"{fa} / {fb}"
    if abs(a) > 1e-3 or abs(b) > 1e-3:
        d = abs(a - b) / max(abs(a), abs(b), 1e-12) * 100
        WORST[group] = max(WORST.get(group, 0.0), d)
    return f"{a * scale:.{digits}f} / {b * scale:.{digits}f}"


def vals(line):
    return {k: float(v) for k, v in re.findall(r"(\w+) " + NUM + r"(?= |$|;|,)", line)}


def main():
    w = ["# Release e study, items 3 and 4: ngspice and LTspice", "",
         "Design simulation. Nothing has been built or measured. Each cell reads ngspice / LTspice. Decks come from "
         "`rev_e_gen.py`, run by `run_rev_e.sh`, read by this script.", ""]

    # ---- item 3: feed transient
    w += ["## Item 3: MaixCAM feed, c8 worst transient (3.30 V cell, 0 C, XIAO diode at maximum)", "",
          "Lowest = lowest MaixCAM pin over the run (XIAO burst, then the MaixCAM step to its peak). Drop = across the "
          "feed element at the peak.", "",
          "| Feed | Matrix set point V | MaixCAM lowest V (limit 4.40) | MaixCAM at peak, settled V | Feed drop at peak V | "
          "Feed drop at 1.2 W V | Flow lowest V (limit 4.5) |", "|---|---|---|---|---|---|---|"]
    labels = {"d34": "Release d, DSL34 (1N5817 max curve)", "mbr": "A: MBR120VLSFT1G", "pfet": "B: AO3401A ideal "
              "diode, Q12 +20 mV", "pfetm": "B: AO3401A ideal diode, matched", "pfet25": "B: as pfet, MaixCAM peak 2.5 W",
              "lm": "B2: LM66100", "bst": "C: TPS61023 boost, low corner 4.79 V", "bstsag": "C: boost, VBAT 2.58 V"}
    for n, lab in labels.items():
        L = lt(f"rev_e_c8_{n}")
        for r in ng(f"rev_e_c8_{n}"):
            m = re.search(r"set point (\S+) V: 5 V pad lowest " + NUM + r" V; MaixCAM lowest " + NUM +
                          r" V, at peak " + NUM + r" V, at 1.2 W " + NUM + r" V; feed drop at peak " + NUM +
                          r" V, at 1.2 W " + NUM + r" V; XIAO VIN lowest " + NUM + r" V; flow lowest " + NUM, r)
            if not m:
                continue
            sp = m[1]
            k = ["4.90", "4.95", "5.00", "5.05", "5.10"].index(sp) + 1
            g = lambda key: L.get(key, {}).get(k)
            w.append(f"| {lab} | {sp} | {pair('c8', float(m[3]), g('mxmin'))} | {pair('c8', float(m[4]), g('mxend'))} | "
                     f"{pair('c8', float(m[6]), g('dfpk'))} | {pair('c8', float(m[7]), g('df12'))} | "
                     f"{pair('c8', float(m[9]), g('flmin'))} |")
    w.append("")

    # ---- item 3: back-feed
    w += ["## Item 3: MaixCAM on its own USB (back-feed)", "",
          "USB joins at 0.5 ms through 0.2 Ohm (est). Into the rail = current from the feed back into 5V_IN, positive "
          "is back-feed. Cases: 1 aircraft off, USB 5.25 V; 2 aircraft on at 4.90 V, USB 5.25 V; 3 on at 4.90 V, "
          "USB 5.00 V; 4 on at 5.10 V, USB 5.15 V.", "",
          "| Feed | Case | Into the rail, highest mA | Into the rail, settled mA | 5V_IN settled V | MaixCAM V |",
          "|---|---|---|---|---|---|"]
    bl = {"d34": "Release d DSL34", "mbr": "A: MBR120VL", "pfet": "B: AO3401A, Q12 -20 mV", "pfetm": "B: AO3401A, "
          "matched", "lm": "B2: LM66100", "bst": "C: boost, high corner 5.22 V"}
    veb = []
    for n, lab in bl.items():
        L = lt(f"rev_e_c8bf_{n}")
        for r in ng(f"rev_e_c8bf_{n}"):
            m = re.search(r"case (\d): into the rail before USB " + NUM + r" A, highest " + NUM + r" A, settled " + NUM +
                          r" A; 5V_IN settled " + NUM + r" V, highest " + NUM + r" V; MaixCAM " + NUM, r)
            if not m:
                continue
            k = int(m[1])
            g = lambda key: L.get(key, {}).get(k)
            w.append(f"| {lab} | {k} | {pair('bf', float(m[3]), g('bkmax'), 2, 1e3)} | {pair('bf', float(m[4]), g('bkend'), 2, 1e3)}"
                     f" | {pair('bf', float(m[5]), g('v5end'))} | {pair('bf', float(m[7]), g('mxend'))} |")
            mv = re.search(r"Q11 reverse VEB " + NUM, r)
            if mv:
                veb.append(f"{lab}, case {k}: {pair('bf', float(mv[1]), g('vebr'))} V")
    w += ["", "Q11 base-emitter reverse voltage (rating 5 V, spec): " + "; ".join(veb) + ".", ""]

    # ---- item 3: standalone back-feed
    L = lt("rev_e_c8bfs")
    w += ["## Item 3: back-feed, standalone feed check (no regulator model)", "",
          "5V_IN is a 4.90 V source behind 7.2 mOhm that can sink, or with the aircraft off 10 Ohm of rail load (est). Cases: "
          "1 aircraft off, USB 5.25 V; 2 aircraft on, USB 5.25 V; 3 aircraft on, USB 5.00 V.", "",
          "| Feed | Case | Into 5V_IN, highest mA | Into 5V_IN, settled mA | 5V_IN V |", "|---|---|---|---|---|"]
    for r in ng("rev_e_c8bfs"):
        m = re.search(r"bfs (\w+) case (\d): into 5V_IN highest " + NUM + r" A, settled " + NUM + r" A, 5V_IN " + NUM, r)
        if m:
            n, k = m[1], int(m[2])
            g = lambda key: L.get(f"{key}_{n}", {}).get(k)
            w.append(f"| {n} | {k} | {pair('bfs', float(m[3]), g('rev'), 2, 1e3)} | {pair('bfs', float(m[4]), g('end'), 2, 1e3)} | "
                     f"{pair('bfs', float(m[5]), g('v5'))} |")
    w.append("")

    # ---- item 3: power-up
    L = lt("rev_e_c8pu")
    w += ["## Item 3: power-up, 5V_IN 0 to 4.90 V in 1 ms, 1.6 W MaixCAM", "",
          "| Feed | Highest drop during the ramp V | Settled drop V | MaixCAM settled V |", "|---|---|---|---|"]
    for r in ng("rev_e_c8pu"):
        m = re.search(r"powerup (\w+): highest feed drop " + NUM + r" V, settled " + NUM + r" V, MaixCAM " + NUM, r)
        if m:
            n = m[1]
            g = lambda key: L.get(f"{key}_{n}", {}).get(1)
            w.append(f"| {n} | {pair('pu', float(m[2]), g('pk'))} | {pair('pu', float(m[3]), g('end'))} | "
                     f"{pair('pu', float(m[4]), g('mx'))} |")
    w.append("")

    # ---- item 4
    w += ["## Item 4: UART ground bounce through the BAT- lead at 24 A", "",
          "Matrix GND against carrier GND, and each receiver's worst level against its own ground, over 2.5 to 4 ms of "
          "the 24 A burst. XIAO thresholds 0.825 / 2.475 V (spec), STM32G473 0.99 / 2.31 V (spec, tested). Branch a is "
          "release d (1 kOhm, C5 not fitted), b 1 kOhm with 220 pF, c 1 kOhm with 330 pF, d 2.2 kOhm with 220 pF.", "",
          "| Case | Matrix GND V: high (ng / lt) / low (ng / lt) | XIAO low worst a / b / c / d V | XIAO high worst a / b / c / d V | "
          "STM32 low worst V | STM32 high worst V | Time past a threshold, a / b / STM32 | J3 ground wire A rms / peak |",
          "|---|---|---|---|---|---|---|---|"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen", os.path.join(HERE, "rev_e_gen.py"))
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    rows = {int(re.search(r"uart case (\d)", r)[1]): vals(r.split(":", 1)[1]) for r in ng("rev_e_c10_uart")}
    for k, case in enumerate(gen.UART_CASES, 1):
        a = rows.get(k, {})
        L = lt(f"rev_e_c10_uart_{k}")
        b = {kk: L.get(kk, {}).get(1) for kk in a}
        P = lambda key, d=3: pair("uart", a.get(key), b.get(key), d)
        frac = "/".join(f"{max(a.get(x, 0), a.get(y, 0)) * 100:.1f}" for x, y in (("fxla", "fxha"), ("fxlb", "fxhb"),
                                                                                 ("fsrl", "fsrh")))
        gw = f"{P('gwrms', 2)} / {pair('uart', max(abs(a.get('gwmax', 0)), abs(a.get('gwmin', 0))), max(abs(b.get('gwmax') or 0), abs(b.get('gwmin') or 0)), 2)}" \
            if a.get("gwrms", 0) > 1e-3 else "not wired"
        w.append(f"| {k}. {case[0]} | {P('gbmax')} / {P('gbmin')} | {P('xla')}; {P('xlb')}; {P('xlc')}; {P('xld')} | "
                 f"{P('xha')}; {P('xhb')}; {P('xhc')}; {P('xhd')} | {P('srl')} | {P('srh')} | {frac} % (ngspice) | {gw} |")
    w.append("")
    E = lt("rev_e_c10_edge")
    w += ["Edges of a 115200 baud bit at the XIAO pin (no motors):", "",
          "| Branch | Fall delay to 0.825 V ns | Rise delay to 2.475 V ns | 90 to 10 % fall ns | Low width seen ns (8680 sent) |",
          "|---|---|---|---|---|"]
    for r in ng("rev_e_c10_edge"):
        m = re.search(r"edge (\w+): fall delay " + NUM + r" ns, rise delay " + NUM + r" ns, 90-10 fall " + NUM +
                      r" ns, low width seen " + NUM, r)
        if m:
            s = m[1][-1]
            tf, tr = E.get(f"tf{s}", {}).get(1), E.get(f"tr{s}", {}).get(1)
            ltf = (tf - 1.001e-6) * 1e9 if tf else None
            ltr = (tr - 9.682e-6) * 1e9 if tr else None
            w.append(f"| {s} | {pair('edge', float(m[2]), ltf, 1)} | {pair('edge', float(m[3]), ltr, 1)} | {float(m[4]):.0f} | "
                     f"{float(m[5]):.0f} |")
    w += ["", "## Agreement between the two programs", "", "| Group | Largest difference on any value above |",
          "|---|---|"]
    for g_, d in WORST.items():
        w.append(f"| {g_} | {d:.2f} % |")
    w.append("")
    open(os.path.join(HERE, "RESULTS_rev_e.md"), "w").write("\n".join(w))
    print("\n".join(w))


if __name__ == "__main__":
    main()
