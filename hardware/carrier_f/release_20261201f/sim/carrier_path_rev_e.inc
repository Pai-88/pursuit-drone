* PURSUIT-1 carrier, release e power study: the release-d battery path (net/carrier_path.inc) with the bank split into
* branches, so each group's current can be read, plus the rev-e candidates (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Unchanged from release d (see net/carrier_path.inc for the sources):
*   packs, leads, A30, fuses, carrier copper, the Matrix factory lead (rlink, llink) and the Matrix's own input
*   capacitance (cbrd, rbrd, lbrd).
* Bank, split (each group is N parts in parallel, lumped: C x N, R / N, L / N; N = 0 leaves the branch open):
*   np, cp, esrp, lp   polymer parts at the release-d places. 4 x APXF6R3ARA221MF61G: 220 uF, 10 mOhm max (spec, PXF
*                      catalog E1001Y), 8 nH each with pads and vias, so 4 give the release-d 2 nH (est)
*   nx, lxp, rxp       extra polymer parts of the same type placed under the XIAO, behind lxp and rxp of extra VBAT and
*                      GND copper (est 3 nH, 0.5 mOhm). Reference case only: there is no free land for them (study)
*   nm, cm, esrm, lm   MLCCs beside the BAT+ pad, VBAT to GND. 0805 X5R 22 uF 25 V: 13 uF at the 4.2 to 4.9 V bus (est,
*                      DC bias), 3 mOhm (est), 0.6 nH part + 0.6 nH pads and vias (est)
* At the Matrix end of the factory lead (hand fitted, not on the carrier):
*   nd, cd, esrd, ld   capacitor across the Matrix BAT pads. 220 uF polymer, 10 mOhm (spec, as the bank part), 3 nH with
*                      its terminals and the pads (est)
* ltrser: LTspice gives each inductor 1 mOhm when none is stated; decks set it to 1m (LTspice) or 0 (ngspice).
* Each deck defines voc1, voc2, r2c, rfuse, ltrser, llink (release d: 15n) and the counts np, nx, nm, nd before this file.
* ------------------------------------------------------------------------------------------------
.param r0p=6m r1p=4m c1p=50 rlead=4.7m llead=50n rcont=3.2m rpcu=2.8m
.param rlink=2.45m cbrd=20u rbrd=3m lbrd=1n
.param cp=220u esrp=10m lp=8n
.param lxp=3n rxp=0.5m
.param cm=13u esrm=3m lm=1.2n
.param cd=220u esrd=10m ld=3n
.param epsn=1e-9

V1     oc1   0     {voc1}
R01    oc1   a1    {r0p}
R11    a1    c1    {r1p}
C11    a1    c1    {c1p}
Rl1    c1    b1    {rlead+rcont-ltrser}
Ll1    b1    i1    {llead}
Vif1   i1    f1    0
Rf1    f1    vbat  {rfuse+rpcu}

V2     oc2   0     {voc2}
R02    oc2   a2    {r0p}
R12    a2    c2    {r1p}
C12    a2    c2    {c1p}
Rl2    c2    b2    {rlead+rcont-ltrser}
Ll2    b2    i2    {llead}
Vif2   i2    f2    0
Rf2    f2    g2    {rfuse+rpcu}
Rc2    g2    vbat  {r2c}

* polymer parts at the release-d places (Vibk keeps the release-d name)
Vibk   vbat  k0    0
Lbk    k0    k1    {lp/max(np,epsn)}
Rbk    k1    k2    {esrp/max(np,epsn)-ltrser}
Cbk    k2    0     {cp*max(np,epsn)}

* extra polymer parts under the XIAO (reference case)
Vixp   vbat  x0    0
Lxp    x0    x1    {lxp+lp/max(nx,epsn)}
Rxp    x1    x2    {rxp+esrp/max(nx,epsn)-ltrser}
Cxp    x2    0     {cp*max(nx,epsn)}

* MLCCs beside BAT+
Vimc   vbat  m0    0
Lmc    m0    m1    {lm/max(nm,epsn)}
Rmc    m1    m2    {esrm/max(nm,epsn)-ltrser}
Cmc    m2    0     {cm*max(nm,epsn)}

Rlk    vbat  l1    {rlink-ltrser}
Llk    l1    pad   {llink}
Rbrd   pad   e1    {rbrd-ltrser}
Lbrd   e1    e2    {lbrd}
Cbrd   e2    0     {cbrd}

* capacitor fitted across the Matrix BAT pads (hand fitted)
Vidp   pad   d0    0
Ldp    d0    d1    {ld/max(nd,epsn)}
Rdp    d1    d2    {esrd/max(nd,epsn)-ltrser}
Cdp    d2    0     {cd*max(nd,epsn)}
