* PURSUIT-1 carrier board: two packs, per-pack fuses, the 4 x 330 uF bank and the link to the Matrix battery pads
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Values (tag: spec = published, calc = arithmetic here, est = assumed here)
*   r0p, r1p, c1p  6 mOhm, 4 mOhm, 50 F   GNB 1050 mAh 60C pack, ohmic and slow parts (est: not published)
*   rlead  4.7 mOhm   pack lead and A30 pigtail, 70 mm out and back, 20 AWG at 33.3 mOhm/m (calc)
*   llead  50 nH      the same pair, laid together (est)
*   rcont  3.2 mOhm   one mated A30, two contacts of 1.6 mOhm (est, forum table)
*   rfuse  1.36 mOhm  JDT JFC2410-2250TS, cold (spec); Bel 0ACA-9250-TE is 1.7 mOhm (spec)
*   RELEASE F: rpcu 1.94, rlink 1.6 + 1.21 (setup_rev_f.py). The release e text follows.
*   rpcu   3.18 mOhm  carrier copper per pack branch, pad to VBAT and return: 2.54 mOhm at 35 um and 20 C, +25 % hot (calc).
*                     Release e. The branch and the shared part come from copper_solve.py on the release e board: the two-pack
*                     total is 1.61 mOhm and the one-pack total 2.88 mOhm, so the branch is 2.54 and the shared part 0.34 (calc).
*                     Release d was 2.26 and 0.69 (carrier_path_d.inc)
*   cbk, rbk       1320 uF, 2.5 mOhm  4 x APXF6R3ARA331MF61G (C133476), 330 uF, 10 mOhm each (spec, PXF catalog)
*   lbk    2 nH       bank ESL with its pads and vias (est)
*   rlink, llink   1.6 mOhm + 0.43 mOhm carrier copper shared by both packs (0.34 at 35 um, +25 % hot), 15 nH  Matrix factory lead trimmed to 15 mm, gauge unread (est)
*   cbrd, rbrd, lbrd  20 uF, 3 mOhm, 1 nH  the Matrix's own input capacitance (est, as circuit 7)
* ltrser: LTspice gives each inductor 1 mOhm when none is stated; decks set it to 1m (LTspice) or 0 (ngspice).
* Each deck defines voc1, voc2, r2c (1u: pack 2 fitted, 1e9: absent), rfuse and ltrser before this file.
* ------------------------------------------------------------------------------------------------
.param r0p=6m r1p=4m c1p=50 rlead=4.7m llead=50n rcont=3.2m rpcu=1.94m
.param cbk=1320u rbk=2.5m lbk=2n rlink=2.81m llink=7.5n cbrd=20u rbrd=3m lbrd=1n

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

Rlk    vbat  l1    {rlink-ltrser}
Llk    l1    pad   {llink}
Rbrd   pad   e1    {rbrd-ltrser}
Lbrd   e1    e2    {lbrd}
Cbrd   e2    0     {cbrd}
