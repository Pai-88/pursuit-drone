#!/usr/bin/env python3
"""Writes the reverse-polarity study decks, one ngspice (.cir, .control block) and one LTspice (.net, .meas) per case.

    python3 gen_rp.py        then  ./run_rp.sh

Circuit: two packs as in sim/electrical/carrier/net/carrier_path.inc (pack 6 + 4 mOhm || 50 F, lead and A30 7.9 mOhm
split half to each pole, 50 nH split, fuse 1.88 mOhm, carrier copper 2.8 mOhm split half to each pole), a low-side NMOS per
pack (drain to the pack's - pad, source to board GND, gate from the pack's own + pad through 100 kOhm), optional gate
clamp NPN (base from the drain through 10 kOhm, 10 kOhm base-emitter). Bank 880 uF, 2.5 mOhm, 2 nH; Matrix link and
input as carrier_path.inc. Design calculation only.
"""
KP, RD = 1059, "0.3725m"     # fitted in rp0 to the datasheet maxima (1.0 mOhm at 4.5 V, 1.3 mOhm at 2.5 V)

PACK = """
* pack {n}: floating source, sign sets the polarity at the pads
V{n}   pa{n}  pt{n}  {{s{n}*voc{n}}}
R0{n}  pa{n}  pb{n}  6m
R1{n}  pb{n}  pc{n}  4m
C1{n}  pb{n}  pc{n}  50
Rlp{n} pc{n}  pe{n}  3.95m
Llp{n} pe{n}  ph{n}  25n
Rdp{n} pe{n}  ph{n}  5
Sp{n}  ph{n}  pp{n} cn{n} 0 SWC
Rln{n} pt{n}  pf{n}  3.95m
Lln{n} pf{n}  pk{n}  25n
Rdn{n} pf{n}  pk{n}  5
Sn{n}  pk{n}  pn{n} cn{n} 0 SWC
Vcn{n} cn{n} 0     {ctl}
Rfl{n} pt{n}  0     1e9
Rfp{n} pp{n} 0     1e9
Rfn{n} pn{n} 0     1e9
Rf{n}  pp{n} vbat  3.28m
* low-side NMOS, drain at the - pad, source on board GND
Vq{n}  pn{n} d{n}  0
M{n}   d{n}  g{n}  s{n}  QN
Rg{n}  pp{n} g{n}  100k
Rs{n}  s{n}  0     1.4m
* gate clamp: pulls the gate to the source when the drain rises about 1.2 V above it
Rb{n}  d{n}  q{n}  {{rbk}}
Rbe{n} q{n}  s{n}  10k
Qk{n}  g{n}  q{n}  s{n}  QK
"""

BUS = """
Lbk   vbat kb1  2n
Rbk   kb1  kb2  2.5m
Cbk   kb2  0    880u
Rlk   vbat lk1  2.45m
Llk   lk1  pad  15n
Rbrd  pad  mb1  3m
Lbrd  mb1  mb2  1n
Cbrd  mb2  0    20u
Iload pad  0    {iloadspec}
Rld   pad  0    {rld}
Ssh   pad  sh   csh 0 SWC
Rsh   sh   0    1m
Vcsh  csh  0    {shctl}
"""

# name: (title, params, tstop, measurements [(name, kind, expr, window)])
CASES = {
    "rpA33": ("two packs at 3.30 V, 24 A load: conduction", dict(voc1=3.30, voc2=3.30, s1=1, s2=1, ton1="0", ton2="0", iload=24, rld="1e9", tsh="1", rbk="10k"), "op",
              [("vds1", "avg", "v(d1)-v(s1)", ("1.5m", "2m")), ("id1", "avg", "i(vq1)", ("1.5m", "2m")), ("vgs1", "avg", "v(g1)-v(s1)", ("1.5m", "2m")), ("vpad", "avg", "v(pad)", ("1.5m", "2m"))]),
    "rpA435": ("two packs at 4.35 V, 24 A load: conduction", dict(voc1=4.35, voc2=4.35, s1=1, s2=1, ton1="0", ton2="0", iload=24, rld="1e9", tsh="1", rbk="10k"), "op",
               [("vds1", "avg", "v(d1)-v(s1)", ("1.5m", "2m")), ("id1", "avg", "i(vq1)", ("1.5m", "2m")), ("vgs1", "avg", "v(g1)-v(s1)", ("1.5m", "2m"))]),
    "rpB": ("two packs at 4.35 V, 24 A braking into the bus: reverse conduction", dict(voc1=4.35, voc2=4.35, s1=1, s2=1, ton1="0", ton2="0", iload=-24, rld="1e9", tsh="1", rbk="10k"), "op",
            [("vds1", "avg", "v(d1)-v(s1)", ("1.5m", "2m")), ("id1", "avg", "i(vq1)", ("1.5m", "2m")), ("vgs1", "avg", "v(g1)-v(s1)", ("1.5m", "2m")), ("vbus", "avg", "v(vbat)", ("1.5m", "2m"))]),
    "rpC": ("pack 1 reversed, alone, connected, Matrix idle 18.5 ohm", dict(voc1=4.35, voc2=4.35, s1=-1, s2=1, ton1="0", ton2="1", iload=0, rld="18.5", tsh="1", rbk="10k"), "op",
            [("ipk", "min", "i(vq1)", ("1m", "4m")), ("iend", "avg", "i(vq1)", ("3.5m", "4m")), ("vbmin", "min", "v(vbat)", ("1m", "4m")), ("vds", "avg", "v(d1)-v(s1)", ("3.5m", "4m"))]),
    "rpD0": ("pack 1 at 4.20 V; pack 2 reversed plugged in at 0.2 ms; no gate clamp", dict(voc1=4.20, voc2=4.20, s1=1, s2=-1, ton1="0", ton2="0.2m", iload=0, rld="18.5", tsh="1", rbk="1e9"), "2.2m",
             [("ipk", "max", "i(vq2)", ("0.2m", "2.2m")), ("i1ms", "avg", "i(vq2)", ("1.15m", "1.25m")), ("vgs_pre", "avg", "v(g2)-v(s2)", ("0.1m", "0.19m")), ("vdsmax", "max", "v(d2)-v(s2)", ("0.2m", "2.2m")), ("vbmin", "min", "v(vbat)", ("0.2m", "2.2m"))]),
    "rpD1": ("pack 1 at 4.20 V; pack 2 reversed plugged in at 0.2 ms; gate clamp fitted", dict(voc1=4.20, voc2=4.20, s1=1, s2=-1, ton1="0", ton2="0.2m", iload=0, rld="18.5", tsh="1", rbk="10k"), "2.2m",
             [("ipk", "max", "i(vq2)", ("0.2m", "2.2m")), ("i1ms", "avg", "i(vq2)", ("1.15m", "1.25m")), ("vgs_pre", "avg", "v(g2)-v(s2)", ("0.1m", "0.19m")), ("vgsend", "avg", "v(g2)-v(s2)", ("2.1m", "2.2m")), ("vds", "avg", "v(d2)-v(s2)", ("2.1m", "2.2m")), ("vdsmax", "max", "v(d2)-v(s2)", ("0.2m", "2.2m")), ("vbmin", "min", "v(vbat)", ("0.2m", "2.2m"))]),
    "rpE": ("two packs at 4.35 V, 1 mOhm short at the Matrix pads at 1 ms, gate clamp fitted", dict(voc1=4.35, voc2=4.35, s1=1, s2=1, ton1="0", ton2="0", iload=0, rld="1e9", tsh="1m", rbk="10k"), "3m",
            [("ipk", "min", "i(vq1)", ("1m", "3m")), ("i1ms", "avg", "i(vq1)", ("1.95m", "2.05m")), ("vgsmin", "min", "v(g1)-v(s1)", ("1m", "3m")), ("vdsmin", "min", "v(d1)-v(s1)", ("1m", "3m"))]),
}


def params(p):
    return ".param " + " ".join(f"{k}={v}" for k, v in p.items() if k != "iload") + f" kpq={KP} rdq={RD}\n"


def body(p):
    ctl = lambda n: "DC 1" if p[f"ton{n}"] == "0" else ("DC 0" if p[f"ton{n}"] == "1" else f"PULSE(0 1 {p[f'ton{n}']} 1u 1u 1 2)")
    sh = "DC 0" if p["tsh"] == "1" else f"PULSE(0 1 {p['tsh']} 1u 1u 1 2)"
    il = p["iload"]
    ils = f"DC {il}" if not isinstance(il, str) else il
    return PACK.format(n=1, ctl=ctl(1)) + PACK.format(n=2, ctl=ctl(2)) + BUS.replace("{shctl}", sh).replace("{iloadspec}", ils)


for name, (title, p, tstop, meas) in CASES.items():
    head = f"PURSUIT-1 carrier rev e study {name}: {title} (design calculation)\n" + params(p) + ".include rp_models.inc\n" + body(p)
    if tstop == "op" and p["s1"] == 1:
        head += f".nodeset v(g1)={p['voc1']} v(g2)={p['voc2']} v(vbat)={p['voc1']} v(pad)={p['voc1']} v(pn1)=0 v(pn2)=0 v(d1)=0 v(d2)=0\n"
    ng = head + ".options method=gear reltol=1e-3 abstol=1e-6 vntol=1e-5\n.control\nset noaskquit\n"
    if tstop == "op":
        ng += "op\n"
        for m, kind, expr, _w in meas:
            ng += f"let {m} = {expr}\n"
    else:
        ng += f"tran 0.2u {tstop} 0 0.5u\n"
        for m, kind, expr, (a, b) in meas:
            ng += f"let x_{m} = {expr}\nmeas tran {m} {kind} x_{m} from={a} to={b}\n"
    ng += "echo \"result: " + name + " " + " ".join(f"{m}=$&{m}" for m, *_ in meas) + "\"\n.endc\n.end\n"
    open(f"{name}.cir", "w").write(ng)
    if tstop == "op":
        lt = head.replace("\n", "\r\n") + ".op\r\n"
        for m, kind, expr, _w in meas:
            lt += f".meas op {m} FIND {expr}\r\n"
    else:
        lt = head.replace("\n", "\r\n") + f".options method=gear reltol=1e-3 abstol=1e-6 vntol=1e-5\r\n.save V(d1) V(s1) V(g1) I(Vq1) V(d2) V(s2) V(g2) I(Vq2) V(vbat)\r\n.tran 0 {tstop} 0 0.5u\r\n"
        for m, kind, expr, (a, b) in meas:
            lt += f".meas tran {m} {kind.upper()} {expr} FROM {a} TO {b}\r\n"
    lt += ".end\r\n"
    open(f"{name}.net", "w").write(lt)
print("decks:", " ".join(CASES))
