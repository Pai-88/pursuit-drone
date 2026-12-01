#!/usr/bin/env python3
"""PURSUIT-1 carrier circuits c6 to c9, release e: puts the ngspice and LTspice results side by side in RESULTS.md.

Release e netlist: C1 to C4 are 4 x 330 uF (C133476), the battery path carries the release e copper, the SDA and SCL track lengths are
release d's, and C5 is fitted. c8 here is the DSL34 bound of release d, kept for comparison: release e feeds the MaixCAM through an ideal
diode, and its c8 is circuit c12 in RESULTS_rev_e_fit.md. Release d's results are in
`hardware/carrier/release_20261123d/sim`."""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
NUM = r"([-+0-9.eE]+)"
CURVES = json.load(open(os.path.join(HERE, "net", "fuse_curves.json")))
ESR = 0.010              # one capacitor (spec)
RATING = (2.73, 3.81)    # A rms at 96 kHz (calc from the catalogue multipliers)
DT_RATED = 20.0          # K, internal rise at rated ripple (spec, Chemi-Con life-estimation note, 105 C parts)
C_TH = 0.13              # J/K, the wound element, about 0.13 g at 1 J/g K (est)
FUSE_FLOOR = 31.6        # A, lowest current on the 20 A average curve, about 100 s (spec, read from the curve)
V_STOP = 2.5             # V, regulator stop assumed in c8 (est)
BURST_S = 10             # s, the stated limit on a continuous burst
MAIN_BANK, OTHER_BANK = "1320u", "880u"   # release e bank, and release d bank for comparison


def ng(name):
    with open(os.path.join(HERE, "out", f"{name}.log"), errors="ignore") as f:
        return [l[8:].strip() for l in f if l.startswith("result:")]


def lt(name):
    with open(os.path.join(HERE, "out", f"lt_{name}.log"), "rb") as f:
        text = f.read().decode("utf-8", "ignore")
    out, key = {}, None
    for line in text.splitlines():
        if line.startswith("Measurement:"):
            key = line.split()[1]
            out[key] = {}
        elif key and line.strip():
            p = line.split()
            if p[0].isdigit() and len(p) > 1:
                try:
                    out[key][int(p[0])] = float(p[1])
                except ValueError:
                    pass
        elif key:
            key = None
    return out


WORST = {}


def pair(group, a, b, digits=3):
    if a is None or b is None:
        return "not reached" if a is None and b is None else f"{a if a is not None else 'not reached'} / {b if b is not None else 'not reached'}"
    d = abs(a - b) / max(abs(a), 1e-12) * 100
    WORST[group] = max(WORST.get(group, 0.0), d)
    return f"{a:.{digits}f} / {b:.{digits}f}"


def t_open(amps, key):
    """Average opening time from the sheet's curve, or None below its lowest current (about 100 s)."""
    pts = CURVES[key]
    if amps < pts[0][0]:
        return None
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        if amps <= i1:
            f = (math.log10(amps) - math.log10(i0)) / (math.log10(i1) - math.log10(i0))
            return 10 ** (math.log10(t0) + f * (math.log10(t1) - math.log10(t0)))
    return pts[-1][1]


def fmt_t(t):
    if t is None:
        return "over 100 s"
    return f"{t * 1000:.0f} ms" if t < 1 else f"{t:.1f} s"


def hold_time(irms, irated):
    """Seconds of a held burst, from cold rated conditions, before the internal rise passes the rated 20 K."""
    steady = DT_RATED * (irms / irated) ** 2
    if steady <= DT_RATED:
        return None
    tau = C_TH * DT_RATED / (irated * irated * ESR)
    return -tau * math.log(1 - DT_RATED / steady)


def main():
    w = ["# Carrier circuits c6 to c9: ngspice and LTspice", "",
         "Release e netlist: 4 x 330 uF bank (C133476), release e copper. Design simulation of the finished layout's copper. Nothing has "
         "been built or measured. Each cell reads "
         "ngspice / LTspice. Carrier copper comes from `hardware/carrier/copper_results.md`: the battery path is raised "
         "25 % for hot copper, and the 5 V feeds use the 20 C value because they carry under 0.6 A.", ""]

    # ---- c6
    L = lt("c6_load")
    w += ["## c6: battery path and 20 A fuses", "",
          "Fuse: JDT JFC2410-2200TS, 20 A, 1.88 mOhm cold (spec). Opening times come from the average time-current curves of "
          "the JFC2410TS sheet, revision 11/05/25, read from its vector artwork. They are averages, not limits. "
          "One-pack flight is prohibited in rev A, so the one-pack rows describe a fuse that has already opened.", "",
          "| Packs | Cell V | Pads at 8.7 A | Pads at 24 A | A per fuse at 24 A |", "|---|---|---|---|---|"]
    rows = [r for r in ng("c6_fuse") if r.startswith("load")]
    for k, r in enumerate(rows, 1):
        m = re.search(rf"packs (\d) voc {NUM}: pads {NUM} V at 8.7 A, {NUM} V at 24 A; fuse 1 carries {NUM} A and {NUM} A", r)
        lab = "2" if m[1] == "2" else "1 fuse open"
        w.append(f"| {lab} | {m[2]} | {pair('c6', float(m[3]), L['vp87'][k])} | {pair('c6', float(m[4]), L['vp24'][k])} "
                 f"| {pair('c6', float(m[6]), L['if24'][k], 2)} |")
    S = lt("c6_short")
    w += ["", "Hard shorts at the Matrix pads, from the curve integrated over the simulated current:", "",
          "| Short | Packs | Cell V | Peak A in fuse 1 | 20 A fuse opens, ms | 25 A fuse opens, ms |", "|---|---|---|---|---|---|"]
    rows = [r for r in ng("c6_fuse") if r.startswith("short")]
    for k, r in enumerate(rows, 1):
        m = re.search(rf"short (\S+) packs (\d) voc {NUM}: fuse 1 at {NUM} A after 0.1 ms, peak {NUM} A; opens in\s*{NUM}? ms \(20 A curve\),\s*{NUM}? ms", r)
        def val(x):
            return float(x) if x else None
        lt20 = S.get("t20", {}).get(k)
        lt25 = S.get("t25", {}).get(k)
        a20, b20 = val(m[6]), (lt20 * 1e3 - 1 if lt20 else None)
        a25, b25 = val(m[7]), (lt25 * 1e3 - 1 if lt25 else None)
        w.append(f"| {m[1].replace('m', ' mOhm')} | {'2' if m[2] == '2' else '1 fuse open'} | {m[3]} | {pair('c6', float(m[5]), S['ipk'][k], 1)} "
                 f"| {pair('c6', a20, b20, 1)} | {pair('c6', a25, b25, 1) if a25 is not None or b25 is not None else 'over 1500'} |")
    F = lt("c6_fault")
    w += ["", "Resistive faults, steady current per fuse, with the opening time read from the same curves:", "",
          "| Fault | Packs | Cell V | A per fuse | Fault power W | 20 A fuse | 25 A fuse |", "|---|---|---|---|---|---|---|"]
    rows = [r for r in ng("c6_fuse") if r.startswith("fault")]
    slow = []
    for k, r in enumerate(rows, 1):
        m = re.search(rf"fault {NUM} ohm packs (\d) voc {NUM}: fuse current {NUM} A, fault power {NUM} W", r)
        amps = float(m[4])
        ltv = abs(F["if1"][k]) if k in F.get("if1", {}) else None
        t20 = t_open(amps, "20A")
        if m[2] == "2":
            w.append(f"| {float(m[1]) * 1000:.0f} mOhm | 2 | {m[3]} | {pair('c6', amps, ltv, 1)} | {float(m[5]):.0f} | {fmt_t(t20)} | {fmt_t(t_open(amps, '25A'))} |")
            if t20 is None:
                slow.append(float(m[1]) * 1000)
    limits = {}
    for volts in ("4.35", "3.40"):
        pts_v = []
        for r in rows:
            m = re.search(rf"fault {NUM} ohm packs 2 voc {volts}: fuse current {NUM} A", r)
            if m:
                pts_v.append((float(m[1]), float(m[2])))
        for (r0, i0), (r1, i1) in zip(pts_v, pts_v[1:]):
            if i0 >= FUSE_FLOOR > i1:
                rx = r0 + (1 / FUSE_FLOOR - 1 / i0) / (1 / i1 - 1 / i0) * (r1 - r0)
                limits[volts] = (rx * 1000, (2 * FUSE_FLOOR) ** 2 * rx)
    short2 = [re.search(rf"short (\S+) packs 2 voc {NUM}: fuse 1 at {NUM} A after 0.1 ms, peak {NUM} A; opens in\s*{NUM}? ms", r)
              for r in ng("c6_fuse") if r.startswith("short") and " packs 2 " in r]
    t1 = sorted(float(m[5]) for m in short2 if m[1] == "1m")
    t20r = sorted(float(m[5]) for m in short2 if m[1] == "20m")
    worst_w = max(p for _, p in limits.values())
    w += ["", f"**Residual risk.** With two packs, a resistive fault from about {limits['3.40'][0]:.0f} mOhm at a 3.40 V cell and about "
          f"{limits['4.35'][0]:.0f} mOhm at 4.35 V holds each fuse under the {FUSE_FLOOR} A at which the sheet's average curve starts, so it may not "
          f"open within about 100 s while the fault dissipates up to about {worst_w:.0f} W. The fuses protect against hard shorts, "
          "not against a slow resistive failure.", "",
          f"Two-pack clearing, average curve: {t1[0]:.0f} to {t1[-1]:.0f} ms for a 1 mOhm short and {t20r[0]:.0f} to {t20r[-1]:.0f} ms for a 20 mOhm short, "
          "across 3.40 to 4.35 V.", "",
          "At the 24 A limit with two packs: 12.0 A per fuse, 60 % of 20 A. If one fuse has opened, the other carries the full 24 A: "
          "above its rating but below the 31.6 A at which the sheet's average curve starts (about 100 s), so it may hold for "
          "many seconds. Land at once. A cold 20 A fuse at 12 A dissipates 0.27 W.", ""]
    x = [r for r in ng("c6_fuse") if r.startswith("unmatched")]
    w += ["Packs joined with a voltage difference (ngspice): " + "; ".join(
        re.sub(r"unmatched by (\S+) V: (\S+) A between the packs", lambda q: f"{q[1]} V gives {float(q[2]):.1f} A", r) for r in x) + ".", ""]

    # ---- c7
    B = lt("c7_bank")
    names = {1: "Two packs, clocks locked in phase", 2: "Two packs, clocks drifting", 3: "One fuse open, in phase", 4: "One fuse open, drifting"}
    w += ["## c7: capacitor bank at 96 kHz, 4 x 330 uF", "",
          "APXF6R3ARA331MF61G (C133476): 330 uF, 6.3 V, surge 7.2 V, 10 mOhm maximum, 3.9 A rms at 105 C and 100 kHz (spec, Chemi-Con PXF catalog, same series as the release d 220 uF part). "
          "Rating of one capacitor at 96 kHz: 2.73 to 3.81 A rms (calc, from the catalog's 50 kHz and 100 kHz multipliers). "
          "24 A is the one current limit: 6 A per motor at the Betaflight setting `motor_output_limit = 70` (est until the motor test measures it).", "",
          "| Cell V | Case | Ripple at 24 A, V | Pads lowest V | A rms per part, hover | A rms per part, 24 A | 24 A as % of rating |",
          "|---|---|---|---|---|---|---|"]
    res = {}
    for k, r in enumerate(ng("c7_bank"), 1):
        m = re.search(rf"cell {NUM} burst (\d+) A case (\d): pad ripple {NUM} V hover, {NUM} V burst; pad lowest {NUM} V, burst mean {NUM} V, hover mean {NUM} V, hover lowest {NUM} V, highest {NUM} V \(raw spike {NUM} V\); bank {NUM} A hover, {NUM} A burst; each part {NUM} A, {NUM} A; lead drop peak {NUM} V", r)
        cell, case = m[1], int(m[3])
        part = float(m[15])
        res[(cell, case)] = dict(part=part, low=float(m[6]), mean=float(m[7]), hmean=float(m[8]), hlow=float(m[9]), lead=float(m[16]))
        w.append(f"| {cell} | {names[case]} | {pair('c7', float(m[5]), B['ppb'][k])} | {pair('c7', float(m[6]), B['vmin'][k])} "
                 f"| {pair('c7', float(m[14]), B['irh'][k] / 4, 2)} | {pair('c7', part, B['irb'][k] / 4, 2)} "
                 f"| {part / RATING[1] * 100:.0f} to {part / RATING[0] * 100:.0f} % |")
    drift24, lock24 = res[("3.60", 2)]["part"], res[("3.60", 1)]["part"]
    t_lock24 = [hold_time(lock24, ir) for ir in RATING]
    cu = open(os.path.join(HERE, "..", "..", "..", "hardware", "carrier", "copper_results.md")).read()
    t105 = float(re.search(r"JLCPCB, 35 um \| Burst, two packs(?:[^|]*\|){8}\s*([0-9.]+)", cu)[1])
    w += ["", "**The burst limit stays, whatever the clocks do.** The rating is a heating limit: 20 K internal rise at rated ripple (spec, "
          "Chemi-Con life-estimation note). Each motor's ESC runs its own clock, so the four phases should drift through every alignment, "
          "with beats of about 1 kHz (est). The element's thermal time constant is 18 to 35 s (calc, 0.13 J/K est), so it heats on the "
          "beat-averaged current, which is the drifting row:", "",
          f"- Drifting, 24 A: {drift24:.2f} A per part, {drift24 / RATING[1] * 100:.0f} to {drift24 / RATING[0] * 100:.0f} % of the rating.",
          f"- If the clocks were truly locked: {lock24:.2f} A would pass the 20 K rise after {min(t_lock24):.0f} to {max(t_lock24):.0f} s of continuous burst.",
          f"- Board heat adds to this: on 35 um copper in still air, a held 24 A burst brings a capacitor pad to 105 C in about {t105:.0f} s (calc, `copper_results.md`).", "",
          f"**Operating limit:** no continuous burst longer than {BURST_S} s, even if the ESC phases are seen to drift, because the limit is set by heat.", ""]
    tw = lambda v, case, key_mean, key_low: v - (res[("3.60", case)][key_mean] - res[("3.60", case)][key_low])
    w += ["**Firmware thresholds, read as loaded volts.** The firmware caps throttle at 3.30 V and lands at 3.15 V on the filtered, loaded "
          "reading. The pad minimum under the PWM ripple sits below that reading by the amount shown (sim):", "",
          "| Loaded reading V | 24 A locked | 24 A drifting | Hover locked | Hover drifting |", "|---|---|---|---|---|"]
    for v in (3.30, 3.15):
        w.append(f"| {v:.2f} | {tw(v, 1, 'mean', 'low'):.2f} | {tw(v, 2, 'mean', 'low'):.2f} | {tw(v, 1, 'hmean', 'hlow'):.2f} | {tw(v, 2, 'hmean', 'hlow'):.2f} |")
    worst = tw(3.15, 1, "mean", "low")
    w += ["", f"The lowest case is {worst:.2f} V, above the {V_STOP} V regulator stop assumed in c8 (est) but **below the 2.85 V that BetaFPV states for a newer "
          "board**. The Matrix regulator's real stop voltage is not published, so a bench step finds it, and the firmware thresholds must be set from it before flight.", "",
          f"The link between the bank and the Matrix pads (factory lead, 15 nH, est) peaks at {res[('3.60', 1)]['lead']:.2f} V at 24 A in phase. "
          "About half of that appears across the BAT- lead, now the only ground between the carrier and the Matrix. "
          "The lead drop above is an edge quantity and the time step moves it (50 ns step, up to a factor of 2 between the two programs). The "
          "receiver levels are in `RESULTS_rev_e_fit.md` (c11): with C5 220 pF fitted, R1 1 kOhm and C5's ground return included, the worst XIAO "
          "receive level is 0.43 V low and 2.87 V high against 0.825 and 2.475 V, a margin of 0.397 V (ngspice; LTspice 0.407 V). "
          "C5, a 220 pF 0603 from XIAO_RX_FC to ground, is fitted in release e. Bring-up tests the UART at real current on the "
          "tethered stand and passes on `fc_rx.dropped()`.", ""]

    # ---- c7b
    P = lt("c7b_bus")
    labels = {1: "Two packs, in phase", 2: "Two packs, drifting", 3: "One fuse open, in phase", 4: "One fuse open, drifting"}
    rows = {}
    for r in ng("c7b_bus"):
        m = re.search(rf"bank (\S+) mode (-?\d+) case (\d): bank peak {NUM} V, pads 1 us peak {NUM} V, pads raw peak {NUM} V", r)
        rows[(m[1], int(m[2]), int(m[3]))] = (float(m[4]), float(m[5]), float(m[6]))
    w += ["## c7b: peak bus at a full 4.35 V cell", "",
          "Braking is modelled as the ESC's pulse train with its sign reversed, 24 A returned at 0.70 duty, an upper case (est). "
          "The packs stay connected. ", "",
          "| Mode | Case | Bank peak V | Pads, 1 us average V | Pads, raw 30 ns edge V | Bank peak with 880 uF, the release d bank (ngspice) |", "|---|---|---|---|---|---|"]
    for mi, md in enumerate((24, -24)):
        for c in (1, 2, 3, 4):
            a = rows[(MAIN_BANK, md, c)]
            o = rows[(OTHER_BANK, md, c)]
            k = mi * 4 + c
            w.append(f"| {'Running' if md > 0 else 'Braking'} | {labels[c]} | {pair('c7b', a[0], P['vbk'][k])} | {pair('c7b', a[1], P['vav'][k])} "
                     f"| {pair('c7b raw 30 ns edge (time-step dependent)', a[2], P['vpk'][k])} | {o[0]:.3f} |")
    def both(idx, key, cases):
        return [max(rows[(MAIN_BANK, -24, c)][idx], P[key][4 + c]) for c in cases]
    b2, b1 = max(both(0, "vbk", (1, 2))), max(both(0, "vbk", (3, 4)))
    a2 = max(both(1, "vav", (1, 2)))
    r2lo, r2 = min(rows[(MAIN_BANK, -24, c)][2] for c in (1,)), max(both(2, "vpk", (1, 2)))
    r1lo, r1 = min(rows[(MAIN_BANK, -24, c)][2] for c in (3,)), max(both(2, "vpk", (3, 4)))
    dc = max(abs(rows[(MAIN_BANK, md, c)][0] - rows[(OTHER_BANK, md, c)][0]) for md in (24, -24) for c in (1, 2, 3, 4))
    w += ["", f"**Result.** The capacitors see at most {b2:.2f} V with two packs and {b1:.2f} V with one fuse open, against 6.3 V rated and 7.2 V surge (spec). "
          f"Going from 880 uF to 1320 uF moves the bank peak by {dc * 1000:.0f} mV at most: at these frequencies ESR and lead inductance set the peak, not the capacitance. "
          f"The Matrix pads themselves reach {a2:.2f} V as a 1 us average. On the 30 ns edge they reach {r2lo:.2f} to {r2:.2f} V ({r1lo:.2f} to {r1:.2f} V with one fuse open) at a full 4.35 V cell: "
          "the two programs differ there because the edge depends on each one's time step, so treat it as a range. "
          "The Matrix's own input limit is not published, so this is an open item and bring-up records the pad peak on a scope. A pack charged to 4.20 V, as OPS-03 requires, lowers every figure by 0.15 V.", "",
          "**Packs must stay connected under power.** Four rotors at the limit hold about 12 J (est: 2.6e-7 kg m2 each at about 46,000 rpm). "
          "Neither 880 uF nor 1320 uF can take that without the packs: the ESC's braking current needs the cells, which is why the path has no ideal diode.", ""]

    # ---- c8
    R = lt("c8_rail")
    w += ["## c8: 5 V feeds, 3.30 V cell, 0 C, both diodes at maximum, worst transient (release d, DSL34 feed)", "",
          "Release e replaces the DSL34 by an ideal diode, so the MaixCAM column below is the release d bound. The release e figures are 4.443 V lowest at a 7.5 nH lead and 4.424 V at 15 nH with the 24 A ground "
          "bounce (sim, c13) and 4.700 V at a 4.90 V set point with a quiet ground (sim, c12), both in `RESULTS_rev_e_fit.md`, transistor model LTspice standard.bjt 2N3906 (NXP, TR 250 ns). The XIAO, flow sensor and range sensor columns apply to both, "
          "with a quiet ground; c13 gives the flow pin under the bounce.", "",
          "SH contacts 40 mOhm each on the MaixCAM and flow sensor (spec, JST maximum). The range sensor is soldered, 150 mA, 90 mm leads. Ground returns through BAT-.", "",
          "| Matrix set point V | 5 V pad lowest | MaixCAM lowest (limit 4.40) | XIAO VIN lowest | Flow sensor lowest (limit 4.5) | Range sensor lowest |",
          "|---|---|---|---|---|---|"]
    pts = []
    for k, r in enumerate(ng("c8_rail"), 1):
        m = re.search(rf"set point {NUM} V: 5 V pad lowest {NUM} V; MaixCAM lowest {NUM} V, settled {NUM} V; XIAO VIN lowest {NUM} V; flow lowest {NUM} V; range sensor lowest {NUM} V", r)
        pts.append((float(m[1]), float(m[3]), R["mxmin"][k]))
        w.append(f"| {m[1]} | {pair('c8', float(m[2]), R['v5min'][k])} | {pair('c8', float(m[3]), R['mxmin'][k])} "
                 f"| {pair('c8', float(m[5]), R['xvmin'][k])} | {pair('c8', float(m[6]), R['flmin'][k])} | {pair('c8', float(m[7]), R['tfmin'][k])} |")
    need = []
    for col in (1, 2):
        for a, b in zip(pts, pts[1:]):
            if a[col] < 4.40 <= b[col]:
                need.append(a[0] + (4.40 - a[col]) / (b[col] - a[col]) * (b[0] - a[0]))
    at497 = [p for p in pts if abs(p[0] - 4.97) < 1e-6][0]
    at500 = [p for p in pts if abs(p[0] - 5.00) < 1e-6][0]
    w += ["", f"**True margin.** MaixCAM reaches 4.40 V at a Matrix set point of {need[0]:.3f} V (ngspice) and {need[1]:.3f} V (LTspice). "
          f"At the old 4.97 V line it would see {at497[1]:.3f} V, {abs(at497[1] - 4.40) * 1000:.0f} mV {'under' if at497[1] < 4.40 else 'over'} its limit. "
          f"At a nominal 5.00 V it sees {at500[1]:.3f} V, {(at500[1] - 4.40) * 1000:.0f} mV over. The Matrix regulator's real set point is not published. "
          "The 4.97 V bench gate is dropped: bring-up measures the MaixCAM pin itself under real load at a 3.30 V cell.", ""]

    # ---- c9
    I = lt("c9_i2c")
    w += ["## c9: I2C through the carrier, SCL 25.5 mm, SDA 46.2 mm, soldered, lead modelled at 90 mm (76.8 mm routed, limit 80)", "",
          "| Module pull-up | SCL rise ns (limit 120) | SDA rise ns (limit 120) | SCL lowest V (limit -0.5) | SDA lowest V (limit -0.5) |",
          "|---|---|---|---|---|"]
    for k, r in enumerate(ng("c9_i2c"), 1):
        m = re.search(rf"module pull-ups (\S+): SCL rise {NUM} ns; SDA rise {NUM} ns \(limit 120\); SCL lowest {NUM} V, SDA lowest {NUM} V", r)
        label = "none" if m[1] == "1e9" else m[1]
        w.append(f"| {label} | {pair('c9', float(m[2]), I['trf'][k] * 1e9, 1)} | {pair('c9', float(m[3]), I['tfd'][k] * 1e9, 1)} "
                 f"| {pair('c9', float(m[4]), I['vminf'][k])} | {pair('c9', float(m[5]), I['vmins'][k])} |")
    w += ["", "## Agreement between the two programs", "", "| Circuit | Largest difference on any value above |", "|---|---|"]
    w += [f"| {g} | {v:.2f} % |" for g, v in sorted(WORST.items())]
    with open(os.path.join(HERE, "RESULTS.md"), "w") as f:
        f.write("\n".join(w) + "\n")
    print({k: round(v, 2) for k, v in WORST.items()}, "need", [round(x, 3) for x in need])
    print("hold s", [round(x, 1) for x in t_lock24], "slow from", min(slow))


if __name__ == "__main__":
    main()
