#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e study, items 3 and 4: writes the ngspice and LTspice decks from one description.

Item 3 (MaixCAM 5 V feed): rev_e_c8_<v>.cir and lt/rev_e_c8_<v>.net, the c8 transient with each feed candidate;
rev_e_c8bf_<v>.cir and lt/rev_e_c8bf_<v>.net, back-feed with the MaixCAM on its own USB.
Item 4 (UART ground bounce): rev_e_c10_uart.cir and lt/rev_e_c10_uart_<n>.net.
Design calculation only. Nothing here is a measurement. Run from sim/electrical/carrier.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SETPOINTS = ["4.90", "4.95", "5.00", "5.05", "5.10"]

# name: (title, feed include, extra .param text, peak MaixCAM W)
FEEDS = {
    "d34": ("release d, D2 DSL34 as the 1N5817 maximum curve", "d34", "", 2.0),
    "mbr": ("candidate A, MBR120VLSFT1G in the D2 land", "mbr", "", 2.0),
    "pfet": ("candidate B, AO3401A ideal diode, Q12 stronger by 20 mV (largest drop)", "pfet",
             "ra=10k rb=47k aq3=2.2", 2.0),
    "pfetm": ("candidate B, AO3401A ideal diode, matched pair", "pfet", "ra=10k rb=47k aq3=1", 2.0),
    "pfet25": ("candidate B, largest-drop case, MaixCAM peak 2.5 W", "pfet", "ra=10k rb=47k aq3=2.2", 2.5),
    "lm": ("candidate B2, LM66100 with CE on OUT", "lm", "", 2.0),
    "bst": ("candidate C, TPS61023 boost from VBAT at its low corner 4.79 V, cell 3.30 V", "boost",
            "vrefb=4.79", 2.0),
    "bstsag": ("candidate C, boost low corner, VBAT 2.58 V (c7 pad minimum at a 3.30 V cell)", "boost",
               "vrefb=4.79", 2.0),
}

HEAD = """* Worst transient of c8: 10 kHz loop, XIAO diode at maximum, 0 C, XIAO burst 0.305 to 0.545 A with the 150 mA range
* sensor, MaixCAM 1.2 W stepping to the peak below. Same sources and loads as c8_rail.cir (release d).
"""


def c8_ng(name):
    title, inc, extra, ppk = FEEDS[name]
    vpad = "2.58" if name == "bstsag" else "3.30"
    meas = """  meas tran v5min min v(v5) from=0.5m to=14m
  meas tran mxmin min v(mx) from=0.5m to=14m
  meas tran mxend find v(mx) at=10.9m
  meas tran mx12 find v(mx) at=5.9m
  meas tran dfpk find v(df) at=10.9m
  meas tran df12 find v(df) at=5.9m
  meas tran xvmin min v(xvin) from=0.5m to=14m
  meas tran flmin min v(fl) from=0.5m to=14m
  meas tran ipad avg i(Vpad) from=7m to=10.9m
"""
    lines = [f"PURSUIT-1 carrier release e, item 3: MaixCAM feed, {title} (design calculation)",
             f"* Run from sim/electrical/carrier: ngspice -b rev_e_c8_{name}.cir",
             HEAD.rstrip(),
             f".param vpad={vpad} vref=5.00 fc5=10k dsel=1 t33=0 {extra}".rstrip(),
             ".include ../net/models.inc", ".include net/rev_e_models.inc", ".include net/rev_e_rail.inc",
             f".include net/rev_e_feed_{inc}.inc",
             "Vpad   pad   0     {vpad}",
             "Vi33   i33n  0     PULSE(0.305 0.545 1m 10u 10u 2m 100)",
             f"Vpm    pmn   0     PULSE(1.2 {ppk} 6m 10u 10u 5m 100)",
             "* drop across the feed element (for the boost: 0, the feed has no input on the 5 V rail)",
             "Bdf    df    0     V = " + ("0" if inc == "boost" else "V(fa) - V(fk)"),
             "Rdf    df    0     1e6",
             ".options numdgt=7 itl1=1000 itl6=200 gminsteps=50",
             ".temp 0", ".control", "set noaskquit",
             "foreach vr " + " ".join(SETPOINTS),
             "  alterparam vref = $vr", "  reset", "  tran 1u 14m 0 1u", meas.rstrip(),
             f'  echo "result: feed {name} set point $vr V: 5 V pad lowest $&v5min V; MaixCAM lowest $&mxmin V, '
             'at peak $&mxend V, at 1.2 W $&mx12 V; feed drop at peak $&dfpk V, at 1.2 W $&df12 V; '
             'XIAO VIN lowest $&xvmin V; flow lowest $&flmin V; cell current $&ipad A"',
             "end", ".endc", ".end", ""]
    return "\n".join(lines)


LT_STEPS = {"d34": [1, 2, 3, 4, 5], "mbr": [1, 2, 3, 4, 5]}   # the rest cross-check at 4.90 and 5.10 V only


def c8_lt(name):
    title, inc, extra, ppk = FEEDS[name]
    steps = LT_STEPS.get(name, [1, 5])
    vpad = "2.58" if name == "bstsag" else "3.30"
    tab = ",".join(f"{i + 1},{v}" for i, v in enumerate(SETPOINTS))
    lines = [f"* PURSUIT-1 carrier release e, item 3: MaixCAM feed, {title}",
             f".param vpad={vpad} fc5=10k dsel=1 t33=0 {extra}".rstrip(),
             f".param vref={{table(k,{tab})}}",
             ".include ../../net/models.inc", ".include ../net/rev_e_models.inc", ".include ../net/rev_e_rail.inc",
             f".include ../net/rev_e_feed_{inc}.inc",
             "Vpad   pad   0     {vpad}",
             "Vi33   i33n  0     PULSE(0.305 0.545 1m 10u 10u 2m 100)",
             f"Vpm    pmn   0     PULSE(1.2 {ppk} 6m 10u 10u 5m 100)",
             "Bdf    df    0     V = " + ("0" if inc == "boost" else "V(fa) - V(fk)"),
             "Rdf    df    0     1e6",
             ".options numdgt=7 plotwinsize=0" + (" method=gear" if inc in ("pfet", "lm", "boost") else ""), ".temp 0",
             ".save V(v5) V(mx) V(xvin) V(fl) V(df) I(Vpad)",
             ".step param k list " + " ".join(str(i) for i in steps),
             ".tran 0 14m 0 1u",
             ".meas tran v5min MIN V(v5) FROM=0.5m TO=14m",
             ".meas tran mxmin MIN V(mx) FROM=0.5m TO=14m",
             ".meas tran mxend FIND V(mx) AT=10.9m",
             ".meas tran mx12 FIND V(mx) AT=5.9m",
             ".meas tran dfpk FIND V(df) AT=10.9m",
             ".meas tran df12 FIND V(df) AT=5.9m",
             ".meas tran xvmin MIN V(xvin) FROM=0.5m TO=14m",
             ".meas tran flmin MIN V(fl) FROM=0.5m TO=14m",
             ".meas tran ipad AVG I(Vpad) FROM=7m TO=10.9m",
             ".end", ""]
    return "\n".join(lines)


# ---------------- back-feed: the MaixCAM on its own USB ----------------
# scenario: (label, vpad, vref, vusb). USB joins at 0.5 ms through 0.2 Ohm (est: port, cable, MaixCAM input path),
# ramping its conductance over 50 us. MaixCAM load 1.6 W throughout.
BF_CASES = [("aircraft off, USB 5.25 V", "0", "4.90", "5.25"),
            ("aircraft on at 4.90 V, USB 5.25 V", "3.30", "4.90", "5.25"),
            ("aircraft on at 4.90 V, USB 5.00 V", "3.30", "4.90", "5.00"),
            ("aircraft on at 5.10 V, USB 5.15 V", "3.30", "5.10", "5.15")]
BF_FEEDS = {"d34": ("d34", ""), "mbr": ("mbr", ""), "pfet": ("pfet", "ra=10k rb=47k aq3=0.46"),
            "pfetm": ("pfet", "ra=10k rb=47k aq3=1"), "lm": ("lm", ""), "bst": ("boost", "vrefb=5.22")}
BF_NOTE = {"pfet": "Q12 weaker by 20 mV, the case that holds the MOSFET on longest", "pfetm": "matched pair",
           "bst": "boost at its high corner 5.22 V", "d34": "release d", "mbr": "candidate A", "lm": "LM66100"}


def bf_common(inc, extra, lt):
    up, loc = ("../../net/", "../net/") if lt else ("../net/", "net/")
    return [f".param vpad=3.30 vref=4.90 vusb=5.25 fc5=10k dsel=1 t33=0 {extra}".rstrip(),
            f".include {up}models.inc", f".include {loc}rev_e_models.inc", f".include {loc}rev_e_rail.inc",
            f".include {loc}rev_e_feed_{inc}.inc",
            "Vpad   pad   0     {vpad}",
            "Vi33   i33n  0     0.305",
            "Vpm    pmn   0     1.6",
            "* the MaixCAM's own USB, joined at 0.5 ms",
            "Bus    0     mx    I = 5*min(1, max(0, (time - 0.5m)/50u))*(vusb - V(mx))",
            "* current from the feed back into the 5 V rail (positive = back-feed), through the 25 mOhm copper",
            "Bbk    bk    0     V = (V(fa) - V(vi5))/25m",
            "Rbk    bk    0     1e6"]


def bf_ng(name):
    inc, extra = BF_FEEDS[name]
    body = [f"PURSUIT-1 carrier release e, item 3: back-feed with the MaixCAM on its own USB, {BF_NOTE[name]} "
            "(design calculation)",
            f"* Run from sim/electrical/carrier: ngspice -b rev_e_c8bf_{name}.cir"]
    body += bf_common(inc, extra, False)
    body += [".options numdgt=7 itl1=1000 itl6=200 gminsteps=50", ".temp 0", ".control", "set noaskquit"]
    for i, (lab, vp, vr, vu) in enumerate(BF_CASES, 1):
        body += [f"alterparam vpad = {vp}", f"alterparam vref = {vr}", f"alterparam vusb = {vu}", "reset",
                 "tran 1u 4m 0 1u",
                 "meas tran bkpre avg v(bk) from=0.3m to=0.5m",
                 "meas tran bkmax max v(bk) from=0.5m to=4m",
                 "meas tran bkend avg v(bk) from=3.5m to=4m",
                 "meas tran v5end avg v(v5) from=3.5m to=4m",
                 "meas tran v5max max v(v5) from=0.5m to=4m",
                 "meas tran mxend avg v(mx) from=3.5m to=4m"]
        veb = inc == "pfet"
        if veb:
            body += ["let vebv = v(b1) - v(fa)", "meas tran vebr max vebv from=0.5m to=4m"]
        body += [f'echo "result: backfeed {name} case {i}: into the rail before USB $&bkpre A, highest $&bkmax A, '
                 f'settled $&bkend A; 5V_IN settled $&v5end V, highest $&v5max V; MaixCAM $&mxend V'
                 + ('; Q11 reverse VEB $&vebr V"' if veb else '"')]
    body += [".endc", ".end", ""]
    return "\n".join(body)


def bf_lt(name):
    inc, extra = BF_FEEDS[name]
    vp = ",".join(f"{i},{c[1]}" for i, c in enumerate(BF_CASES, 1))
    vr = ",".join(f"{i},{c[2]}" for i, c in enumerate(BF_CASES, 1))
    vu = ",".join(f"{i},{c[3]}" for i, c in enumerate(BF_CASES, 1))
    body = [f"* PURSUIT-1 carrier release e, item 3: back-feed with the MaixCAM on its own USB, {BF_NOTE[name]}"]
    common = bf_common(inc, extra, True)
    common[0] = f".param fc5=10k dsel=1 t33=0 {extra}".rstrip()
    body += common
    body += [f".param vpad={{table(k,{vp})}} vref={{table(k,{vr})}} vusb={{table(k,{vu})}}",
             ".options numdgt=7 plotwinsize=0" + (" method=gear" if inc in ("pfet", "lm", "boost") else ""), ".temp 0",
             ".save V(bk) V(v5) V(mx)" + (" V(b1) V(fa)" if inc == "pfet" else ""),
             ".step param k list " + " ".join(str(i) for i in range(1, len(BF_CASES) + 1)),
             ".tran 0 4m 0 1u",
             ".meas tran bkpre AVG V(bk) FROM=0.3m TO=0.5m",
             ".meas tran bkmax MAX V(bk) FROM=0.5m TO=4m",
             ".meas tran bkend AVG V(bk) FROM=3.5m TO=4m",
             ".meas tran v5end AVG V(v5) FROM=3.5m TO=4m",
             ".meas tran v5max MAX V(v5) FROM=0.5m TO=4m",
             ".meas tran mxend AVG V(mx) FROM=3.5m TO=4m"]
    if inc == "pfet":
        body += [".meas tran vebr MAX V(b1)-V(fa) FROM=0.5m TO=4m"]
    body += [".end", ""]
    return "\n".join(body)


# ---------------- item 4: UART ground bounce at 24 A ----------------
# case: (label, stg, fk1, fk2, fk3, ib, ksp, ksn, kpn, rgw, rmd)
LOCK = (0, 1, 1, 1)
DRIFT = (1, 1.007, 0.993, 1.013)
UART_CASES = [
    ("release d: clocks locked, J3 wires away from the lead", *LOCK, 24, 1e-6, 1e-6, 0.5, 1e9, 1e9),
    ("clocks drifting, J3 wires away from the lead", *DRIFT, 24, 1e-6, 1e-6, 0.5, 1e9, 1e9),
    ("clocks locked, J3 wires laid along BAT+ (est k 0.6 / 0.4)", *LOCK, 24, 0.6, 0.4, 0.5, 1e9, 1e9),
    ("clocks locked, J3 wires laid along BAT- (est k 0.4 / 0.6)", *LOCK, 24, 0.4, 0.6, 0.5, 1e9, 1e9),
    ("clocks locked, braking 24 A", *LOCK, -24, 1e-6, 1e-6, 0.5, 1e9, 1e9),
    ("clocks locked, J3 pin 1 wired to a Matrix ground pad", *LOCK, 24, 1e-6, 1e-6, 0.5, 0.1013, 1e9),
    ("clocks locked, lead pair bonded tight (est k 0.7, loop 9 nH)", *LOCK, 24, 1e-6, 1e-6, 0.7, 1e9, 1e9),
    ("clocks locked, 220 uF polymer across the Matrix BAT pads (item 2 candidate)", *LOCK, 24, 1e-6, 1e-6, 0.5,
     1e9, 10e-3),
    ("clocks locked, braking 24 A, J3 wires laid along BAT+", *LOCK, -24, 0.6, 0.4, 0.5, 1e9, 1e9),
]
UART_MEAS = [  # (name, kind, expression or node, window)
    ("gbmax", "max", "mgnd"), ("gbmin", "min", "mgnd"), ("lkmax", "max", "lk"),
    ("xla", "max", "xtla"), ("xlb", "max", "xtlb"), ("xlc", "max", "xtlc"), ("xld", "max", "xtld"),
    ("xha", "min", "xtha"), ("xhb", "min", "xthb"), ("xhc", "min", "xthc"), ("xhd", "min", "xthd"),
    ("srl", "max", "vsrl"), ("srh", "min", "vsrh"),
    ("fxla", "avg", "otla"), ("fxha", "avg", "otha"), ("fxlb", "avg", "otlb"), ("fxhb", "avg", "othb"),
    ("fsrl", "avg", "osrl"), ("fsrh", "avg", "osrh"),
    ("gwavg", "avgi", "Vigw"), ("gwrms", "rmsi", "Vigw"), ("gwmax", "maxi", "Vigw"), ("gwmin", "mini", "Vigw"),
]
UART_INDICATORS = """* indicator nodes: 1 while a receiver sits on the wrong side of its threshold (spec values in net/rev_e_uart.inc)
Blk    lk    0     V = V(vbat) - V(pad)
Rlk1   lk    0     1e6
Botla  otla  0     V = u(V(xtla) - 0.825)
Rotla  otla  0     1e6
Botha  otha  0     V = u(2.475 - V(xtha))
Rotha  otha  0     1e6
Botlb  otlb  0     V = u(V(xtlb) - 0.825)
Rotlb  otlb  0     1e6
Bothb  othb  0     V = u(2.475 - V(xthb))
Rothb  othb  0     1e6
Bosrl  osrl  0     V = u(V(vsrl) - 0.99)
Rosrl  osrl  0     1e6
Bosrh  osrh  0     V = u(2.31 - V(vsrh))
Rosrh  osrh  0     1e6
"""
UART_HEAD = """* Burst to the one 24 A limit at a 3.60 V cell, 96 kHz, two packs, as c7, with the factory lead split into its two
* conductors (net/rev_e_path_split.inc). Throttle steps at 0.5 ms over 0.5 ms; every reading is taken from 2.5 to 4 ms.
* Each UART line is held low and held high on its own copy of the J3 wire, so the receiver's worst level is read
* directly against its threshold. Fractions are the share of the 1.5 ms window a receiver spends past its threshold."""


def _uart_meas_ng(name, kind, node):
    w = "from=2.5m to=4m"
    if kind in ("max", "min", "avg"):
        return f"  meas tran {name} {kind} v({node}) {w}"
    k = {"avgi": "avg", "rmsi": "rms", "maxi": "max", "mini": "min"}[kind]
    return f"  meas tran {name} {k} i({node}) {w}"


def _uart_meas_lt(name, kind, node):
    w = "FROM=2.5m TO=4m"
    k = {"max": "MAX", "min": "MIN", "avg": "AVG", "avgi": "AVG", "rmsi": "RMS", "maxi": "MAX", "mini": "MIN"}[kind]
    q = f"V({node})" if kind in ("max", "min", "avg") else f"I({node})"
    return f".meas tran {name} {k} {q} {w}"


def uart_ng():
    lines = ["PURSUIT-1 carrier release e, item 4: UART ground bounce through the BAT- lead at 24 A (design calculation)",
             "* Run from sim/electrical/carrier: ngspice -b rev_e_c10_uart.cir", UART_HEAD,
             ".param ltrser=0 voc1=3.60 voc2=3.60 r2c=1u rfuse=1.88m fpwm=96k stg=0 fk1=1 fk2=1 fk3=1 dh=0.45 db=0.70",
             ".param ih=8.7 ib=24 tstep=0.5m tramp=0.5m tlen=20m ksp=1e-6 ksn=1e-6 kpn=0.5 rgw=1e9 rmd=1e9",
             ".include net/rev_e_path_split.inc", ".include net/rev_e_esc_pwm.inc", ".include net/rev_e_uart.inc",
             UART_INDICATORS.rstrip(),
             ".options method=gear numdgt=7 reltol=0.003", ".control", "set noaskquit"]
    names = ["stg", "fk1", "fk2", "fk3", "ib", "ksp", "ksn", "kpn", "rgw", "rmd"]
    for i, c in enumerate(UART_CASES, 1):
        lines.append(f"* case {i}: {c[0]}")
        lines += [f"alterparam {n} = {v}" for n, v in zip(names, c[1:])]
        lines += ["reset", "tran 20n 4m 0 20n"]
        lines += [_uart_meas_ng(*m) for m in UART_MEAS]
        vals = " ".join(f"{m[0]} $&{m[0]}" for m in UART_MEAS)
        lines.append(f'  echo "result: uart case {i}: {vals}"')
    lines += [".endc", ".end", ""]
    return "\n".join(lines)


def uart_lt(i):
    c = UART_CASES[i - 1]
    names = ["stg", "fk1", "fk2", "fk3", "ib", "ksp", "ksn", "kpn", "rgw", "rmd"]
    pv = " ".join(f"{n}={v}" for n, v in zip(names, c[1:]))
    lines = [f"* PURSUIT-1 carrier release e, item 4: UART ground bounce at 24 A, case {i}: {c[0]}",
             ".param ltrser=1m voc1=3.60 voc2=3.60 r2c=1u rfuse=1.88m fpwm=96k dh=0.45 db=0.70 ih=8.7",
             ".param tstep=0.5m tramp=0.5m tlen=20m", f".param {pv}",
             ".include ../net/rev_e_path_split.inc", ".include ../net/rev_e_esc_pwm.inc",
             ".include ../net/rev_e_uart.inc", UART_INDICATORS.rstrip(),
             ".options numdgt=7 plotwinsize=0 method=gear reltol=0.003 gminsteps=0",
             ".save V(mgnd) V(lk) V(xtla) V(xtlb) V(xtlc) V(xtld) V(xtha) V(xthb) V(xthc) V(xthd) V(vsrl) V(vsrh) "
             "V(otla) V(otha) V(otlb) V(othb) V(osrl) V(osrh) I(Vigw)",
             ".tran 0 4m 0 20n"]
    lines += [_uart_meas_lt(*m) for m in UART_MEAS]
    lines += [".end", ""]
    return "\n".join(lines)


# edge timing of the receive filters at 115200 baud, no motors: one low bit from idle high
EDGE_NG = """PURSUIT-1 carrier release e, item 4: FC_TX edges at the XIAO pin for each receive filter (design calculation)
* Run from sim/electrical/carrier: ngspice -b rev_e_c10_edge.cir
* Matrix TX (40 Ohm, est) sends one 8.68 us low bit at 115200 baud through the J3 wire (as net/rev_e_uart.inc) into
* the four receive branches. Delay is from the driver edge to the XIAO thresholds 0.825 V (falling) and 2.475 V (rising).
.param ltrser=0
VtxE   e0    0     PWL(0 3.3 1u 3.3 1.002u 0 9.681u 0 9.683u 3.3 30u 3.3)
RdE    e0    e1    40
LwE    e1    e2    80n
RwE    e2    j3e   21.3m
CwE    j3e   0     5p
R1Ea   j3e   xea   1k
CEa    xea   0     7p
R1Eb   j3e   xeb   1k
CEb    xeb   0     227p
R1Ec   j3e   xec   1k
CEc    xec   0     337p
R1Ed   j3e   xed   2.2k
CEd    xed   0     227p
.control
set noaskquit
tran 2n 30u 0 2n
foreach b xea xeb xec xed
  meas tran tf when v($b)=0.825 fall=1
  meas tran tr when v($b)=2.475 rise=1
  meas tran t90f when v($b)=2.97 fall=1
  meas tran t10f when v($b)=0.33 fall=1
  let df = (tf - 1.001u)*1e9
  let dr = (tr - 9.682u)*1e9
  let ef = (t10f - t90f)*1e9
  let pw = (tr - tf)*1e9
  echo "result: edge $b: fall delay $&df ns, rise delay $&dr ns, 90-10 fall $&ef ns, low width seen $&pw ns of 8680"
end
.endc
.end
"""
EDGE_LT = """* PURSUIT-1 carrier release e, item 4: FC_TX edges at the XIAO pin for each receive filter
.param ltrser=1m
VtxE   e0    0     PWL(0 3.3 1u 3.3 1.002u 0 9.681u 0 9.683u 3.3 30u 3.3)
RdE    e0    e1    40
LwE    e1    e2    80n
RwE    e2    j3e   20.3m
CwE    j3e   0     5p
R1Ea   j3e   xea   1k
CEa    xea   0     7p
R1Eb   j3e   xeb   1k
CEb    xeb   0     227p
R1Ec   j3e   xec   1k
CEc    xec   0     337p
R1Ed   j3e   xed   2.2k
CEd    xed   0     227p
.options numdgt=7 plotwinsize=0
.tran 0 30u 0 2n
.meas tran tfa WHEN V(xea)=0.825 FALL=1
.meas tran tra WHEN V(xea)=2.475 RISE=1
.meas tran tfb WHEN V(xeb)=0.825 FALL=1
.meas tran trb WHEN V(xeb)=2.475 RISE=1
.meas tran tfc WHEN V(xec)=0.825 FALL=1
.meas tran trc WHEN V(xec)=2.475 RISE=1
.meas tran tfd WHEN V(xed)=0.825 FALL=1
.meas tran trd WHEN V(xed)=2.475 RISE=1
.end
"""


# power-up of the active feeds: 5V_IN ramps 0 to 4.90 V in 1 ms (est soft start), MaixCAM 10 uF and 1.6 W behind
PU = {"d34": ("d34", ""), "pfet": ("pfet", "ra=10k rb=47k aq3=2.2"), "lm": ("lm", "")}


def pu_ng(lt=False):
    lines = ["PURSUIT-1 carrier release e, item 3: power-up of the MaixCAM feed candidates (design calculation)",
             "* Run from sim/electrical/carrier: ngspice -b rev_e_c8pu.cir",
             "* 5V_IN ramps from 0 at 0.1 ms to 4.90 V at 1.1 ms (est soft start of the Matrix regulator). Behind the feed:",
             "* 147 mOhm (as net/rev_e_rail.inc), 10 uF and the 1.6 W MaixCAM, which falls away like a resistor below 2.5 V.",
             ".param ra=10k rb=47k aq3=2.2", ".include ../net/models.inc", ".include net/rev_e_models.inc"]
    for n, (inc, _) in PU.items():
        body = open(os.path.join(HERE, "net", f"rev_e_feed_{inc}.inc")).read()
        body = "\n".join(l for l in body.splitlines() if not l.startswith("*"))
        for node in ("fa", "fk", "g1", "b1", "lmc", "lmf", "lmm"):
            body = body.replace(f" {node} ", f" {node}_{n} ").replace(f" {node}\n", f" {node}_{n}\n")
        body = "\n".join((l.split()[0] + f"_{n} " + " ".join(l.split()[1:])) if l and l[0] in "DMQRESC" else l
                         for l in body.splitlines())
        lines += [f"* ---- {n} ----", f"Vin_{n}  vin_{n}  0  PWL(0 0 0.1m 0 1.1m 4.90)",
                  f"Rca_{n}  vin_{n}  fa_{n}  25m", body,
                  f"Rcb_{n}  fk_{n}  mx_{n}  147m", f"Cmx_{n}  mx_{n}  0  10u",
                  f"Bmx_{n}  mx_{n}  0  I = 1.6/max(V(mx_{n}), 2.5)*min(1, V(mx_{n})/2.5)"]
    if lt:
        lines = ["* " + lines[0]] + [l.replace(".include ../net/", ".include ../../net/").replace(".include net/",
                 ".include ../net/") for l in lines[1:]]
        lines += [".options numdgt=7 plotwinsize=0", ".tran 0 3m 0 0.5u"]
        for n in PU:
            lines += [f".meas tran pk_{n} MAX V(fa_{n})-V(fk_{n}) FROM=0.2m TO=3m",
                      f".meas tran end_{n} FIND V(fa_{n})-V(fk_{n}) AT=3m", f".meas tran mx_{n} FIND V(mx_{n}) AT=3m"]
        return "\n".join(lines + [".end", ""])
    lines += [".options numdgt=7", ".control", "set noaskquit", "tran 0.5u 3m 0 0.5u"]
    for n in PU:
        lines += [f"let dd_{n} = v(fa_{n}) - v(fk_{n})", f"meas tran pk_{n} max dd_{n} from=0.2m to=3m",
                  f"meas tran end_{n} find dd_{n} at=3m",
                  f"meas tran mx_{n} find v(mx_{n}) at=3m",
                  f'echo "result: powerup {n}: highest feed drop $&pk_{n} V, settled $&end_{n} V, MaixCAM $&mx_{n} V"']
    lines += [".endc", ".end", ""]
    return "\n".join(lines)


# standalone back-feed check of each feed (no regulator model): 5V_IN is either a 4.90 V source behind 7.2 mOhm that can
# sink (the strictest case for reverse current) or, with the aircraft off, the rail's loads as 10 Ohm (est). The MaixCAM's
# USB (5.25 or 5.00 V, 0.2 Ohm, est) joins at 0.5 ms; the MaixCAM draws 1.6 W throughout.
BFS = {"d34": ("d34", ""), "mbr": ("mbr", ""), "pfet": ("pfet", "aq3=0.46"), "pfetm": ("pfet", "aq3=1"), "lm": ("lm", "")}
BFS_CASES = [("aircraft off, USB 5.25 V", 0, 5.25), ("aircraft on 4.90 V, USB 5.25 V", 1, 5.25),
             ("aircraft on 4.90 V, USB 5.00 V", 1, 5.00)]


def bfs(lt=False):
    up, loc = ("../../net/", "../net/") if lt else ("../net/", "net/")
    L = [("* " if lt else "") + "PURSUIT-1 carrier release e, item 3: standalone back-feed check of the feeds (design calculation)",
         "* 5V_IN: a 4.90 V source behind 7.2 mOhm that can sink, or with the aircraft off the rail's loads as 10 Ohm (est).",
         "* The MaixCAM's own USB (0.2 Ohm, est) joins at 0.5 ms; the MaixCAM draws 1.6 W throughout. 0 C.",
         ".param ra=10k rb=47k on=1 vusb=5.25", f".include {up}models.inc", f".include {loc}rev_e_models.inc"]
    for n, (inc, extra) in BFS.items():
        body = open(os.path.join(HERE, "net", f"rev_e_feed_{inc}.inc")).read()
        body = "\n".join(l for l in body.splitlines() if not l.startswith("*"))
        for node in ("fa", "fk", "g1", "b1", "lmc", "lmf", "lmm"):
            body = body.replace(f" {node} ", f" {node}_{n} ").replace(f" {node}\n", f" {node}_{n}\n")
        body = "\n".join((l.split()[0] + f"_{n} " + " ".join(l.split()[1:])) if l and l[0] in "DMQRESC" else l
                         for l in body.splitlines())
        if extra:
            body = body.replace("{aq3}", "{" + extra.split("=")[1] + "}")
        if n != "lm":
            body = body.replace(".model SWLM66V SW(Ron=1m Roff=1e9 Vt=1.45 Vh=0.05)", "")
        elif lt is not None:
            pass
        L += [f"* ---- {n} ----", f"Vs_{n}  vs_{n}  0  {{4.90*on}}", f"Rs_{n}  vs_{n}  r_{n}  {{7.2m + (1 - on)*1e9}}",
              f"Rl_{n}  r_{n}  0  10", f"Rca_{n}  r_{n}  fa_{n}  25m", body,
              f"Rcb_{n}  fk_{n}  mx_{n}  147m", f"Cmx_{n}  mx_{n}  0  10u",
              f"Bmx_{n}  mx_{n}  0  I = 1.6/max(V(mx_{n}), 2.5)*min(1, V(mx_{n})/2.5)",
              f"Bus_{n}  0  mx_{n}  I = 5*min(1, max(0, (time - 0.5m)/50u))*(vusb - V(mx_{n}))"]
    L += [".temp 0"]
    if lt:
        tab_on = ",".join(f"{i},{c[1]}" for i, c in enumerate(BFS_CASES, 1))
        tab_u = ",".join(f"{i},{c[2]}" for i, c in enumerate(BFS_CASES, 1))
        L = [l for l in L if not l.startswith(".param ra")]
        L.insert(3, f".param ra=10k rb=47k on={{table(k,{tab_on})}} vusb={{table(k,{tab_u})}}")
        L += [".options numdgt=7 plotwinsize=0 method=gear",
              ".step param k list " + " ".join(str(i) for i in range(1, len(BFS_CASES) + 1)), ".tran 0 1.5m 0 1u"]
        for n in BFS:
            L += [f".meas tran rev_{n} MAX (V(fa_{n})-V(r_{n}))/25m FROM=0.5m TO=1.5m",
                  f".meas tran end_{n} AVG (V(fa_{n})-V(r_{n}))/25m FROM=1.3m TO=1.5m",
                  f".meas tran v5_{n} AVG V(r_{n}) FROM=1.3m TO=1.5m"]
        return "\n".join(L + [".end", ""])
    L += [".options numdgt=7", ".control", "set noaskquit"]
    for i, (lab, on, vu) in enumerate(BFS_CASES, 1):
        L += [f"alterparam on = {on}", f"alterparam vusb = {vu}", "reset", "tran 1u 1.5m 0 1u"]
        for n in BFS:
            L += [f"let rv_{n} = (v(fa_{n}) - v(r_{n}))/25m", f"meas tran rev_{n} max rv_{n} from=0.5m to=1.5m",
                  f"meas tran end_{n} avg rv_{n} from=1.3m to=1.5m", f"meas tran v5_{n} avg v(r_{n}) from=1.3m to=1.5m",
                  f'echo "result: bfs {n} case {i}: into 5V_IN highest $&rev_{n} A, settled $&end_{n} A, 5V_IN $&v5_{n} V"']
    return "\n".join(L + [".endc", ".end", ""])


def main():
    open(os.path.join(HERE, "rev_e_c8pu.cir"), "w").write(pu_ng())
    open(os.path.join(HERE, "rev_e_c8bfs.cir"), "w").write(bfs())
    open(os.path.join(HERE, "lt", "rev_e_c8bfs.net"), "w").write(bfs(True))
    open(os.path.join(HERE, "lt", "rev_e_c8pu.net"), "w").write(pu_ng(True))
    open(os.path.join(HERE, "rev_e_c10_uart.cir"), "w").write(uart_ng())
    for i in range(1, len(UART_CASES) + 1):
        open(os.path.join(HERE, "lt", f"rev_e_c10_uart_{i}.net"), "w").write(uart_lt(i))
    open(os.path.join(HERE, "rev_e_c10_edge.cir"), "w").write(EDGE_NG)
    open(os.path.join(HERE, "lt", "rev_e_c10_edge.net"), "w").write(EDGE_LT)
    os.makedirs(os.path.join(HERE, "lt"), exist_ok=True)
    for n in FEEDS:
        open(os.path.join(HERE, f"rev_e_c8_{n}.cir"), "w").write(c8_ng(n))
        open(os.path.join(HERE, "lt", f"rev_e_c8_{n}.net"), "w").write(c8_lt(n))
    for n in BF_FEEDS:
        open(os.path.join(HERE, f"rev_e_c8bf_{n}.cir"), "w").write(bf_ng(n))
        open(os.path.join(HERE, "lt", f"rev_e_c8bf_{n}.net"), "w").write(bf_lt(n))
    print("decks written:", len(FEEDS) * 2 + len(BF_FEEDS) * 2)


if __name__ == "__main__":
    main()
