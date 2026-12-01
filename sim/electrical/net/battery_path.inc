* PURSUIT-1 onboard build: cell to the flight board's battery pads, with the 30 A fuse, the lead inductance, the
* board's own capacitance and the 470 uF bulk capacitor (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Shared, unchanged, by the ngspice decks (sim/electrical/q6_*.cir, q7_*.cir) and the LTspice decks
* (sim/electrical/ltspice/q6_*.net, q7_*.net). Circuit elements and .param defaults only; each deck adds its
* load and its analysis.
*
* P30B cell -> two nickel tabs -> 30 A blade fuse -> 18 AWG cell leads -> XT30 pair -> 18 AWG pigtail -> pads
*
* Element values (tag: spec = published value, calc = arithmetic here, est = assumed here)
*   r0     8 mOhm      cell ohmic part = AC impedance at 30 % SOC (spec, Molicel P30B data sheet v1.0)
*   r1     9 mOhm      cell slow part = DC impedance at 50 % SOC, 17 mOhm (spec), less the AC part (calc)
*   c1     22.2 F      r1 c1 = 0.2 s (est; the data sheet gives no time constant), as in q5
*   rtab   1.371 mOhm  two tabs of two layers of 0.15 x 7 mm nickel, 15 mm long (calc, as in q5)
*   rfuse  2.5 mOhm    30 A low-profile mini blade fuse (est: the order's figure; a standard-height
*                      Littelfuse MINI 30 A, 0297030, lists 1.85 mOhm cold and 87 mV at 30 A, 2.9 mOhm hot)
*   rld    2.933 mOhm  18 AWG cell leads, 30 mm positive + 110 mm negative, 20.95 mOhm/m (calc)
*   rxt    2.4 mOhm    one mated XT30 pair, two contacts of 1.2 mOhm (spec, XT30U reseller manual)
*   rpg    2.933 mOhm  18 AWG pigtail, 70 mm out and 70 mm back (calc)
*   lld    115 nH      loop the cell, its 30 mm positive lead and its 110 mm separated negative lead make
*                      (est; two-conductor estimate 90 to 125 nH plus the can, see ltspice.md)
*   lxt    5 nH        XT30 body (est)
*   lpg    40 nH       70 mm pigtail pair laid together, 2.2 mm centres (calc, 4e-7 x 0.07 x ln(2.2/0.51))
*                      lld + lxt + lpg = 160 nH, the electronics review's figure (review B11); stock 50 mm
*                      pair about 31 nH (same source)
*   cbrd   20 uF       the board's own ceramic capacitance on the battery input, after DC bias (est; the
*                      review's range is 10 to 100 uF), rbrd 3 mOhm, lbrd 1 nH (est)
*   cbk    470 uF      bulk electrolytic across the pads, 6.3 x 11 mm, 10 V, low ESR
*   rbk    0.094 Ohm   its ESR: Rubycon ZLH 6.3 x 11 mm maximum impedance at 20 C, 100 kHz (spec); 0.35 Ohm at
*                      -10 C (spec); typical below the maximum (est 0.05 Ohm); 1 MOhm = capacitor not fitted
*   lbk    18 nH       its ESL, about 8 nH (est), plus about 10 mm of lead each way to the pads, 10 nH (est)
*                      (set by each deck: the polymer bank of circuit 7 has its own value)
* ltrser: LTspice gives every inductor 1 mOhm of series resistance when none is stated, and ngspice does not take
* an Rser on an inductor; each deck sets ltrser (1 mOhm in the LTspice decks, 0 in the ngspice decks) and the
* resistor in series with each inductor is reduced by it, so both programs solve the same circuit.
* Not modelled: the rise of fuse resistance as it heats, joint and weld resistance, the cell's voltage falling
* with charge drawn, skin effect in the leads (at 96 kHz the 18 AWG skin depth, 0.21 mm, is under its 0.51 mm
* radius: about 1.5 times the DC resistance, est), PCB inductance between the pads and the ESC switches.
* ------------------------------------------------------------------------------------------------
* Each deck defines the values it varies, before this file: voc, rfuse, lld, cbrd, cbk, rbk, lbk and ltrser (LTspice
* refuses a second .param of a name, so a value a deck steps cannot also be set here). The rest are fixed here.
.param r0=8m r1=9m c1=22.2 rtab=1.371m rld=2.933m rxt=2.4m rpg=2.933m
.param lxt=5n lpg=40n rbrd=3m lbrd=1n

Voc    oc    0     {voc}
R0     oc    c1n   {r0}
R1     c1n   cell  {r1}
C1     c1n   cell  {c1}
Rtab   cell  t1    {rtab}
Rfuse  t1    f1    {rfuse}
* current in the cell leads (A), positive from the cell toward the board
Vilead f1    f2    0
Lld    f2    l1    {lld}
Rld    l1    x1    {rld-ltrser}
Rxt    x1    x2    {rxt-ltrser}
Lxt    x2    x3    {lxt}
Rpg    x3    p1    {rpg-ltrser}
Lpg    p1    pad   {lpg}
* the board's own capacitance on the battery input
Rbrd   pad   b1    {rbrd-ltrser}
Lbrd   b1    b2    {lbrd}
Cbrd   b2    0     {cbrd}
* the 470 uF bulk capacitor; current through it in Vibk (A), positive into the capacitor
Vibk   pad   k0    0
Lbk    k0    k1    {lbk}
Rbk    k1    k2    {rbk-ltrser}
Cbk    k2    0     {cbk}
