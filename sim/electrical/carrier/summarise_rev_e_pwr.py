#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e power study: reads the ngspice and LTspice logs of c7_bank_rev_e and c7b_bus_rev_e and
prints the comparison tables (ngspice / LTspice) used in hardware/carrier/studies/rev_e_power.md.

    summarise_rev_e_pwr.py            (run from sim/electrical/carrier, after run_rev_e_pwr.sh)

Ratings: APXF6R3ARA221MF61G 3.9 A rms at 105 C, 100 kHz; frequency multipliers 0.70 for 50 kHz and 1.00 for 100 to 500 kHz
(spec, PXF catalog E1001Y). At 96 kHz the rating is 2.73 A (0.70, the catalog's bin) to 3.81 A (0.976, linear between the
bins) (calc). Harmonic-weighted current: Ieq = sqrt((I1 / k96)^2 + sum over n >= 2 of In^2), compared with 3.9 A (calc).
Design calculation only.
"""
import math
import re

OUT = "out/rev_e_pwr"
CFG = {
    1: "release d: 4 x 220 uF, lead 15 nH",
    2: "+ 2 x 0805 22 uF MLCC beside BAT+",
    3: "6 x 220 uF (2 under the XIAO, reference)",
    4: "lead laid together, 10 nH",
    5: "+ 220 uF polymer on the Matrix BAT pads",
    6: "lead 10 nH + 220 uF on the Matrix pads",
    7: "release d, Matrix capacitor ESL 0.5 nH (sensitivity)",
    8: "release d, Matrix capacitor ESL 2 nH (sensitivity)",
}
CASE7 = {1: "two packs, locked", 2: "two packs, drifting", 3: "one fuse open, locked", 4: "one fuse open, drifting"}
CASEB = {1: "two packs, 4.35 V", 2: "one fuse open, 4.35 V", 3: "two packs, 4.20 V"}
NP, NX, NM = 4, 2, 2
RATED, K_BIN, K_INT = 3.9, 0.70, 0.976
TRACES = ["i(vibk)", "i(vixp)", "i(vimc)", "i(vidp)"]


def num(s):
    return float(s)


# ---------------------------------------------------------------- ngspice
def ng_c7():
    txt = open(f"{OUT}/c7_bank_rev_e.log").read()
    res = {}
    for m in re.finditer(r"result: cfg (\d+) case (\d+): bank group (\S+) A rms \(hover (\S+)\), extra polymer group (\S+), "
                         r"MLCC group (\S+), Matrix-pad cap (\S+); pad ripple (\S+) V, pad lowest (\S+) V, lead drop peak (\S+) V", txt):
        c, k = int(m.group(1)), int(m.group(2))
        res[(c, k)] = dict(irb=num(m.group(3)), irh=num(m.group(4)), irx=num(m.group(5)), irm=num(m.group(6)),
                           ird=num(m.group(7)), ppb=num(m.group(8)), vmin=num(m.group(9)), lk=num(m.group(10)))
    four = {}
    for blk in re.split(r"^fourier: ", txt, flags=re.M)[1:]:
        m = re.match(r"cfg (\d+) case (\d+)", blk)
        c = int(m.group(1))
        for tb in re.split(r"Fourier analysis for ", blk)[1:]:
            name = tb.split(":")[0].strip().lower()
            h = {}
            for line in tb.splitlines():
                f = line.split()
                if len(f) >= 3 and f[0].isdigit() and 1 <= int(f[0]) <= 8:
                    h[int(f[0])] = num(f[2])
            four[(c, name)] = h
    return res, four


def ng_c7b():
    txt = open(f"{OUT}/c7b_bus_rev_e.log").read()
    a, b = {}, {}
    for m in re.finditer(r"resultA: cfg (\d+) case (\d+): bank peak (\S+) V, pads 1 us peak (\S+) V, pads raw peak \(50 ns step\) (\S+) V", txt):
        a[(int(m.group(1)), int(m.group(2)))] = (num(m.group(3)), num(m.group(4)), num(m.group(5)))
    for m in re.finditer(r"resultB: cfg (\d+) case (\d+): bank peak (\S+) V, pads 1 us peak (\S+) V, pads raw peak \(2 ns step\) (\S+) V, "
                         r"pads raw lowest (\S+) V", txt):
        b[(int(m.group(1)), int(m.group(2)))] = (num(m.group(3)), num(m.group(4)), num(m.group(5)), num(m.group(6)))
    return a, b


# ---------------------------------------------------------------- LTspice
def lt_meas(path):
    """{name: {step: value}} from an LTspice log with .step"""
    out = {}
    cur = None
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        m = re.match(r"Measurement: (\w+)", line)
        if m:
            cur = m.group(1).lower()
            out[cur] = {}
            continue
        if cur:
            f = line.split()
            if len(f) >= 2 and f[0].isdigit():
                try:
                    out[cur][int(f[0])] = float(f[1])
                except ValueError:
                    pass
            elif not line.strip():
                cur = None
    return out


def lt_four(path, nsteps):
    """list of {trace: {harmonic: amplitude}} per step. LTspice prints each trace's block, then one table per step."""
    steps = [dict() for _ in range(nsteps)]
    trace, step = None, None
    for line in open(path, errors="replace"):
        m = re.match(r"\s*Fourier components of (\S+)", line, re.I)
        if m:
            trace, step = m.group(1).lower(), None
            continue
        m = re.match(r"\s*step (\d+)\s*$", line)
        if m and trace:
            step = int(m.group(1))
            if 1 <= step <= nsteps:
                steps[step - 1][trace] = {}
            continue
        if trace and step and 1 <= step <= nsteps:
            f = line.split()
            if len(f) >= 3 and f[0].isdigit() and 1 <= int(f[0]) <= 8:
                try:
                    steps[step - 1][trace][int(f[0])] = float(f[2])
                except ValueError:
                    pass
    return steps


def lt_steps(path):
    """[{param: value}] in step order, from the '.step k=1 esrp=0.05' lines"""
    out = []
    for line in open(path, errors="replace"):
        if line.startswith(".step "):
            d = {}
            for tok in line.split()[1:]:
                if "=" in tok:
                    a, b = tok.split("=", 1)
                    d[a.lower()] = float(b)
            out.append(d)
    return out


# ---------------------------------------------------------------- arithmetic
def ieq(h, n, k):
    """harmonic-weighted rms per part of a group of n parts (h: peak amplitudes of the group current)"""
    if not h or 1 not in h:
        return float("nan")
    i1 = h[1] / math.sqrt(2) / n
    rest = sum((h[j] / math.sqrt(2) / n) ** 2 for j in h if j >= 2)
    return math.sqrt((i1 / k) ** 2 + rest)


def pct_plain(i):
    return 100 * i / (RATED * K_INT), 100 * i / (RATED * K_BIN)


def f2(x, d=2):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def main():
    res, four = ng_c7()
    lt = lt_meas(f"{OUT}/lt_c7_bank_rev_e.log")
    ltf = lt_four(f"{OUT}/lt_c7_bank_rev_e.log", 24)

    def ltv(name, c, k):
        return lt.get(name, {}).get((c - 1) * 4 + k)

    print("## c7: A rms per part at 24 A, 3.60 V (ngspice / LTspice)\n")
    print("| Configuration | Case | Bank part | Extra polymer part | MLCC part | Matrix-pad capacitor | Bank part, % of rating (3.81 to 2.73 A) | Pad ripple V | Pad lowest V | Lead drop peak V |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for c in range(1, 7):
        for k in range(1, 5):
            r = res.get((c, k))
            if not r:
                continue
            per = r["irb"] / NP
            lper = (ltv("irb", c, k) or float("nan")) / NP
            lo, hi = pct_plain(per)
            ex = f"{r['irx'] / NX:.2f} / {(ltv('irx', c, k) or 0) / NX:.2f}" if c == 3 else "-"
            ml = f"{r['irm'] / NM:.2f} / {(ltv('irm', c, k) or 0) / NM:.2f}" if c == 2 else "-"
            dp = f"{r['ird']:.2f} / {(ltv('ird', c, k) or 0):.2f}" if c in (5, 6) else "-"
            print(f"| {CFG[c]} | {CASE7[k]} | {per:.2f} / {lper:.2f} | {ex} | {ml} | {dp} | {lo:.0f} to {hi:.0f} | "
                  f"{r['ppb']:.3f} / {f2(ltv('ppb', c, k), 3)} | {r['vmin']:.3f} / {f2(ltv('vmin', c, k), 3)} | "
                  f"{r['lk']:.3f} / {f2(ltv('lkmax', c, k), 3)} |")
    print("\n## c7: locked clocks, harmonic-weighted current per part against 3.9 A (ngspice / LTspice)\n")
    print("| Configuration | Bank part I1 rms | Bank part, n >= 2 rms | Ieq, k96 = 0.976 | Ieq, k96 = 0.70 | % of 3.9 A | Other group, % of its 3.9 A at k96 = 0.976 to 0.70 |")
    print("|---|---|---|---|---|---|---|")
    for c in range(1, 7):
        h = four.get((c, "i(vibk)"), {})
        hl = ltf[(c - 1) * 4].get("i(vibk)", {})
        if not h:
            continue
        i1 = h[1] / math.sqrt(2) / NP
        rest = math.sqrt(sum((h[j] / math.sqrt(2) / NP) ** 2 for j in h if j >= 2))
        a, b = ieq(h, NP, K_INT), ieq(h, NP, K_BIN)
        al, bl = ieq(hl, NP, K_INT), ieq(hl, NP, K_BIN)
        other = "-"
        for tr, n in (("i(vixp)", NX), ("i(vidp)", 1)):
            if (c == 3 and tr == "i(vixp)") or (c in (5, 6) and tr == "i(vidp)"):
                ho = four.get((c, tr), {})
                other = f"{100 * ieq(ho, n, K_INT) / RATED:.0f} to {100 * ieq(ho, n, K_BIN) / RATED:.0f}"
        print(f"| {CFG[c]} | {i1:.2f} | {rest:.2f} | {a:.2f} / {f2(al)} | {b:.2f} / {f2(bl)} | "
              f"{100 * a / RATED:.0f} to {100 * b / RATED:.0f} (LTspice {f2(100 * al / RATED, 0)} to {f2(100 * bl / RATED, 0)}) | {other} |")

    a, b = ng_c7b()
    import os
    la = lt_meas(f"{OUT}/lt_c7b_bus_rev_e_a.log") if os.path.exists(f"{OUT}/lt_c7b_bus_rev_e_a.log") else {}
    lb = lt_meas(f"{OUT}/lt_c7b_bus_rev_e_b.log") if os.path.exists(f"{OUT}/lt_c7b_bus_rev_e_b.log") else {}
    print("\n## c7b part A: braking at 24 A, 4.35 V, 50 ns step as release d (ngspice / LTspice)\n")
    print("| Configuration | Case | Bank peak V | Pads, 1 us average V | Pads, raw at 50 ns step V |")
    print("|---|---|---|---|---|")
    for c in range(1, 7):
        for k in range(1, 5):
            v = a.get((c, k))
            if not v:
                continue
            s = (c - 1) * 4 + k
            print(f"| {CFG[c]} | {CASE7[k]} | {v[0]:.3f} / {f2(la.get('vbk', {}).get(s), 3)} | {v[1]:.3f} / {f2(la.get('vav', {}).get(s), 3)} | "
                  f"{v[2]:.3f} / {f2(la.get('vpk', {}).get(s), 3)} |")
    print("\n## c7b part B: braking at 24 A, clocks locked in phase, 30 ns edge at a 2 ns step (ngspice / LTspice)\n")
    print("| Configuration | Case | Bank peak V | Pads, 1 us average V | Pads, 30 ns edge V | Pads lowest V |")
    print("|---|---|---|---|---|---|")
    for c in range(1, 9):
        for k in range(1, 4):
            v = b.get((c, k))
            if not v:
                continue
            s = (c - 1) * 3 + k
            lt_ok = c <= 6
            g = (lambda key: f2(lb.get(key, {}).get(s), 3)) if lt_ok else (lambda key: "-")
            print(f"| {CFG[c]} | {CASEB[k]} | {v[0]:.3f} / {g('vbk')} | {v[1]:.3f} / {g('vav')} | {v[2]:.3f} / {g('vpk')} | {v[3]:.3f} / {g('vmn')} |")


def extra():
    import os
    # lead sweep, ripple
    txt = open(f"{OUT}/c7_bank_rev_e_lead.log").read()
    lt = lt_meas(f"{OUT}/lt_c7_bank_rev_e_lead.log") if os.path.exists(f"{OUT}/lt_c7_bank_rev_e_lead.log") else {}
    ltf = lt_four(f"{OUT}/lt_c7_bank_rev_e_lead.log", 4) if lt else [dict() for _ in range(4)]
    four = {}
    for blk in re.split(r"^fourierL: ", txt, flags=re.M)[1:]:
        ll = blk.split()[1]
        h = {}
        for line in blk.splitlines()[1:]:
            f = line.split()
            if len(f) >= 3 and f[0].isdigit() and 1 <= int(f[0]) <= 8:
                h[int(f[0])] = num(f[2])
            if line.startswith("result"):
                break
        four[ll] = h
    print("\n## c7 lead sweep: A rms per part at 24 A, 3.60 V (ngspice / LTspice)\n")
    print("| Lead | Case | Bank part | % of 3.81 to 2.73 A | Harmonic-weighted, % of 3.9 A | Pad ripple V | Pad lowest V | Lead drop peak V |")
    print("|---|---|---|---|---|---|---|---|")
    for m in re.finditer(r"resultL: lead (\S+) case (\d+): bank group (\S+) A rms \(hover (\S+)\), pad ripple (\S+) V, pad lowest (\S+) V, lead drop peak (\S+) V", txt):
        ll, k = m.group(1), int(m.group(2))
        st = (0 if ll == "7.5n" else 2) + k
        per = num(m.group(3)) / NP
        lper = lt.get("irb", {}).get(st, float("nan")) / NP
        lo, hi = pct_plain(per)
        hw = "-"
        if k == 1:
            h = four.get(ll, {})
            hl = ltf[st - 1].get("i(vibk)", {})
            hw = (f"{100 * ieq(h, NP, K_INT) / RATED:.0f} to {100 * ieq(h, NP, K_BIN) / RATED:.0f} "
                  f"(LTspice {f2(100 * ieq(hl, NP, K_INT) / RATED, 0)} to {f2(100 * ieq(hl, NP, K_BIN) / RATED, 0)})")
        print(f"| {ll}H | {CASE7[k]} | {per:.2f} / {lper:.2f} | {lo:.0f} to {hi:.0f} | {hw} | {num(m.group(5)):.3f} / {f2(lt.get('ppb', {}).get(st), 3)} | "
              f"{num(m.group(6)):.3f} / {f2(lt.get('vmin', {}).get(st), 3)} | {num(m.group(7)):.3f} / {f2(lt.get('lkmax', {}).get(st), 3)} |")
    # NJCON
    txt = open(f"{OUT}/c7_bank_rev_e_njcon.log").read()
    lt = lt_meas(f"{OUT}/lt_c7_bank_rev_e_njcon.log") if os.path.exists(f"{OUT}/lt_c7_bank_rev_e_njcon.log") else {}
    print("\n## c7 with 4 x NJCON 22106R30606TR, 50 mOhm (ngspice / LTspice)\n")
    print("| Case | Bank part A | % of its 5.1 A at k96 = 0.976 to 0.70 | Pack 1 lead A rms (12 A DC) | Pad ripple V | Pad lowest V |")
    print("|---|---|---|---|---|---|")
    stepmap = {}
    if lt:
        for i, d in enumerate(lt_steps(f"{OUT}/lt_c7_bank_rev_e_njcon.log"), start=1):
            if abs(d.get("esrp", 0) - 0.05) < 1e-6:
                stepmap[int(d["k"])] = i
    for m in re.finditer(r"result: njcon case (\d+): bank group (\S+) A rms, pack 1 lead (\S+) A rms, pad ripple (\S+) V, pad lowest (\S+) V", txt):
        k0 = int(m.group(1))
        k = stepmap.get(k0, -1)
        per = num(m.group(2)) / NP
        print(f"| {CASE7[k0]} | {per:.2f} / {f2(lt.get('irb', {}).get(k, float('nan')) / NP)} | {100 * per / (5.1 * K_INT):.0f} to {100 * per / (5.1 * K_BIN):.0f} | "
              f"{num(m.group(3)):.2f} / {f2(lt.get('ip1', {}).get(k), 2)} | {num(m.group(4)):.3f} / {f2(lt.get('ppb', {}).get(k), 3)} | "
              f"{num(m.group(5)):.3f} / {f2(lt.get('vmin', {}).get(k), 3)} |")
    # lead sweep, edge
    txt = open(f"{OUT}/c7b_bus_rev_e_lead.log").read()
    lt = lt_meas(f"{OUT}/lt_c7b_bus_rev_e_lead.log") if os.path.exists(f"{OUT}/lt_c7b_bus_rev_e_lead.log") else {}
    print("\n## c7b lead sweep: braking 24 A, two packs, in phase, 2 ns step (ngspice / LTspice)\n")
    print("| Lead | Cell V | Bank peak V | Pads, 1 us average V | Pads, 30 ns edge V |")
    print("|---|---|---|---|---|")
    order = {"15n": 0, "12.5n": 1, "10n": 2, "7.5n": 3, "5n": 4}
    kmap = {}
    if lt:
        for i, d in enumerate(lt_steps(f"{OUT}/lt_c7b_bus_rev_e_lead.log"), start=1):
            kmap[int(d["k"])] = i
    # 15 and 10 nH in LTspice come from part B (c7b_bus_rev_e_b, cfg 1 and 4, cases 1 and 3)
    lb = lt_meas(f"{OUT}/lt_c7b_bus_rev_e_b.log") if os.path.exists(f"{OUT}/lt_c7b_bus_rev_e_b.log") else {}
    fromb = {("15n", "4.35"): 1, ("15n", "4.20"): 3, ("10n", "4.35"): 10, ("10n", "4.20"): 12}
    for m in re.finditer(r"resultL: lead (\S+) cell (\S+): bank peak (\S+) V, pads 1 us peak (\S+) V, pads raw peak \(2 ns step\) (\S+) V", txt):
        ll, vc = m.group(1), m.group(2)
        k = order[ll] * 2 + (1 if vc == "4.35" else 2)
        if (ll, vc) in fromb:
            src, st = lb, fromb[(ll, vc)]
        else:
            src, st = lt, kmap.get(k, -1)
        print(f"| {ll}H | {vc} | {num(m.group(3)):.3f} / {f2(src.get('vbk', {}).get(st), 3)} | {num(m.group(4)):.3f} / {f2(src.get('vav', {}).get(st), 3)} | "
              f"{num(m.group(5)):.3f} / {f2(src.get('vpk', {}).get(st), 3)} |")

    # 330 uF parts in the same land
    txt = open(f"{OUT}/c7_bank_rev_e_330.log").read()
    lt = lt_meas(f"{OUT}/lt_c7_bank_rev_e_330.log") if os.path.exists(f"{OUT}/lt_c7_bank_rev_e_330.log") else {}
    ltb = lt_meas(f"{OUT}/lt_c7b_bus_rev_e_330.log") if os.path.exists(f"{OUT}/lt_c7b_bus_rev_e_330.log") else {}
    sm = {}
    if lt:
        for i, d in enumerate(lt_steps(f"{OUT}/lt_c7_bank_rev_e_330.log"), start=1):
            if abs(d.get("cp", 0) - 330e-6) < 1e-9:
                sm[int(d["k"])] = i
    sb = None
    if ltb:
        for i, d in enumerate(lt_steps(f"{OUT}/lt_c7b_bus_rev_e_330.log"), start=1):
            if abs(d.get("cp", 0) - 330e-6) < 1e-9:
                sb = i
    print("\n## 4 x 330 uF (C133476) in the bank lands (ngspice / LTspice)\n")
    print("| Case | Bank part A | Pad ripple V | Pad lowest V |")
    print("|---|---|---|---|")
    for m in re.finditer(r"result330: case (\d+): bank group (\S+) A rms, pad ripple (\S+) V, pad lowest (\S+) V", txt):
        k = int(m.group(1)); st = sm.get(k, -1)
        print(f"| {CASE7[k]} | {num(m.group(2)) / NP:.2f} / {f2(lt.get('irb', {}).get(st, float('nan')) / NP)} | "
              f"{num(m.group(3)):.3f} / {f2(lt.get('ppb', {}).get(st), 3)} | {num(m.group(4)):.3f} / {f2(lt.get('vmin', {}).get(st), 3)} |")
    m = re.search(r"result330B: bank peak (\S+) V, pads 1 us peak (\S+) V, pads raw peak \(2 ns step\) (\S+) V", txt)
    if m:
        print(f"\nBraking, two packs, 4.35 V, 2 ns: bank {num(m.group(1)):.3f} / {f2(ltb.get('vbk', {}).get(sb), 3)} V, "
              f"1 us {num(m.group(2)):.3f} / {f2(ltb.get('vav', {}).get(sb), 3)} V, edge {num(m.group(3)):.3f} / {f2(ltb.get('vpk', {}).get(sb), 3)} V")


if __name__ == "__main__":
    main()
    extra()
