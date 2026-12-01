* shared copper split 0.93 BAT+, 0.28 BAT-, lead 7.5 nH
* RELEASE F copper (setup_rev_f.py) on: Release e values (bank 1320 uF, copper from copper_solve.py) of net/rev_e_path_split.inc; written by rev_e_c11_gen.py
* PURSUIT-1 carrier board, release e study, item 4: the c7 battery path with the Matrix factory lead split into its
* BAT+ and BAT- conductors, so the Matrix ground (node mgnd) moves against the carrier ground (node 0)
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Packs, leads, A30, fuses, carrier copper and the 880 uF bank exactly as net/carrier_path.inc (release d, c7).
* Changed: release d's rlink (2.45 mOhm) and llink (15 nH, est) were one series element in BAT+ with the Matrix ground
* tied to the carrier ground. Here:
*   rcu    0.85 mOhm  carrier copper shared by both packs, hot (as c7), in BAT+ ahead of the lead
*   rlw    0.8 mOhm   each conductor of the trimmed factory lead (c7's 1.6 mOhm split in two, est)
*   lself, kpn        self inductance of each conductor and their coupling. lself 15 nH and kpn 0.5 give a loop of
*                     2 x lself x (1 - kpn) = 15 nH, c7's value (est). The ground conductor then carries
*                     lself x (1 - kpn) = 7.5 nH of it: release d's "about half"
*   The Matrix's own input capacitance (cbrd, rbrd, lbrd, as c7) and the ESC (net/rev_e_esc_pwm.inc) sit between the
*   Matrix BAT+ pad (pad) and the Matrix ground (mgnd). The STM32G473's ground is mgnd.
* Options, set by each case of the deck:
*   rgw    J3 pin 1 wired to a Matrix ground pad: two SH contacts (40 mOhm max each, spec JST) and 100 mm of 28 AWG
*          (21.3 mOhm, calc), 80 nH (est, as c4 / q4). 1e9 = not wired (release d)
*   rmd    a capacitor across the Matrix BAT pads (the item 2 candidate in net/carrier_path_rev_e.inc: 220 uF polymer,
*          10 mOhm, 3 nH with its terminals, est). 1e9 = absent (release d)
* ltrser: LTspice gives each inductor 1 mOhm when none is stated; decks set it to 1m (LTspice) or 0 (ngspice).
* Each deck defines voc1, voc2, r2c, rfuse, ltrser, kpn, rgw and rmd before this file.
* ------------------------------------------------------------------------------------------------
.param r0p=6m r1p=4m c1p=50 rlead=4.7m llead=50n rcont=3.2m rpcu=1.94m
.param cbk=1320u rbk=2.5m lbk=2n cbrd=20u rbrd=3m lbrd=1n
.param rcu=0.93m rcn=0.28m rlw=0.8m lself=7.5n lsp={lself} lsn={lself}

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

Vibk   vbat  k0    0
Lbk    k0    k1    {lbk}
Rbk    k1    k2    {rbk-ltrser}
Cbk    k2    0     {cbk}

* ---- the factory lead, both conductors. Each inductor's first node is its carrier end (the coupling dot) ----
Rcu    vbat  l0    {rcu}
Vilpp  l0    l0b   0
Rlp    l0b   l1    {rlw-ltrser}
Llp    l1    pad   {lsp}
Vilp   mgnd  n0    0
Rln    n0    n1    {rlw-ltrser}
Rcn    0     gc    {rcn}
Lln    gc    n1    {lsn}
Kpn    Llp   Lln   {kpn}

* ---- the Matrix: input capacitance between its BAT pads ----
Rbrd   pad   e1    {rbrd-ltrser}
Lbrd   e1    e2    {lbrd}
Cbrd   e2    mgnd  {cbrd}

* ---- option: J3 pin 1 to a Matrix ground pad ----
Rgw    mgnd  gw1   {rgw-ltrser}
Lgw    gw1   gw2   80n
Vigw   gw2   0     0

* ---- option: capacitor across the Matrix BAT pads ----
Rmd    pad   md1   {rmd-ltrser}
Lmd    md1   md2   3n
Cmd    md2   mgnd  220u
