* Written by rev_e_c12_gen.py from net/rev_e_rail.inc: only rca and rcb differ (release e routed copper).
* PURSUIT-1 carrier board, release e study: the 5 V rail of c8 with the MaixCAM feed taken out as a pluggable element
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Identical to net/carrier_rail.inc (release d, c8) for the regulator, the flight board's load, the flow sensor, the XIAO
* and the range sensor. Only the MaixCAM branch changes: release d lumped all 172 mOhm ahead of D2. Here it is split
* at the feed element so that an active feed senses its own pins:
*   rca    25 mOhm  carrier copper, 5V_IN centre column to the feed input (half of the 49 mOhm, calc from c8's split)
*   rcb   147 mOhm  carrier copper feed output to J6 (24), two SH contacts (80, spec JST max), 2 x 100 mm 28 AWG (42.6)
* The feed element is defined by each deck's feed include, between node fa (input, anode side) and fk (output,
* cathode side, 5V_CAM). A boost-from-VBAT feed takes its input from node pad instead and leaves fa unused.
* The MaixCAM: 10 uF at its input (est) and a constant-power load pm (W) from V(pmn), as c8.
* Each deck defines vref, fc5, dsel, t33 and vpad, and the sources V(i33n) (A) and V(pmn) (W), before this file.
* ------------------------------------------------------------------------------------------------
.param eta=0.88 cout5=22u esr5=5m tauc=1.6u ilim=4 vuvlo=2.5 vinn=3.3
.param kp={6.2832*fc5*cout5*vref/(eta*vinn)} ki={kp*6.2832*fc5*0.577}
.param ifc=0.15 iflow=0.04 rwt=141m itof=0.150 rlk5=7.2m rxb=54m rcam=172m rflw=155m
Rlk5   v5    vi5a  {rlk5-ltrser}
Llk5   vi5a  vi5   {lw5}

* ---- regulator ----
* integrator of the 5 V error (V(xi) in amperes; Rint makes it leak below 0.16 Hz, far under the loop's crossover,
* which leaves a DC error of a few microvolts and gives the operating point a well-conditioned path); proportional
* part added in Bxc; the command is limited to ilim in Bic by a smooth clamp, within 0.2 % of linear up to
* 0.6 x ilim. After the regulator has been held in its limit or under vuvlo the integrator has wound up, and what
* follows is not a real restart.
Bint   0     xi    I = ki*(vref - V(v5))
Cint   xi    0     1
Rint   xi    0     1
Bxc    xc    0     V = kp*(vref - V(v5)) + V(xi)
Bic    ic    0     V = V(xc)/pow(1 + pow(V(xc)*V(xc)/(ilim*ilim), 4), 0.125)
Ric    ic    icf   1
Cic    icf   0     {tauc}
* drawn from the pads; delivered to the 5 V pad. The regulator stops below vuvlo over a 20 mV band (a smooth
* step, so a dip to the threshold does not stop the simulators; a real part has hysteresis and a restart).
Bbin   pad   0     I = V(icf)*0.5*(1 + tanh((V(pad) - vuvlo)/0.02))
Bbout  0     v5    I = eta*V(pad)*V(icf)*0.5*(1 + tanh((V(pad) - vuvlo)/0.02))/max(V(v5), 0.5)
Cout5  v5    c5    {cout5}
Rc5    c5    0     {esr5}

* Below their working voltage the loads fall away like resistors (only so that the regulator stopping has an
* operating point; it changes nothing above 4 V on the 5 V pad).
* ---- the flight board's own load ----
Bfc    v5    0     I = ifc*min(1, V(v5)/4)

* ---- flow sensor ----
Rwfl   vi5   fl    {rflw}
Cfl    fl    0     1u
Bfl    fl    0     I = iflow*min(1, V(fl)/4)

* ---- XIAO and, on its 3.3 V, the VL53L5CX ----
Rwx    vi5   xa    {rxb}
Rxl    xa    xal   {1u + dsel*1e6}
Dxl    xal   xpin  D1N5817_LIB
Rxm    xa    xam   {1u + (1 - dsel)*1e6}
Dxm    xam   xpin  D1N5817_MAX
Rxlg   xal   0     1e12
Rxmg   xam   0     1e12
C10x   xpin  0     1u
D2x    xpin  xvin  DLMBR4010_MAX
Cinx   xvin  0     6.9u
Bx     xvin  0     I = V(i33n)*min(1, V(xvin)/3)
Bv33   v33   0     V = min(3.3*(1 + t33), V(xvin) - V(i33n)*0.36)
Rv33   v33   0     1e6
Btof   tof   0     V = V(v33) - itof*rwt
Rtof   tof   0     1e6

* ---- MaixCAM branch, split at the feed element ----
.param rca=3.70m rcb=133.98m
Rca    vi5   fa    {rca}
Rfag   fa    0     1e9
Rcb    fk    mx    {rcb}
Cmx    mx    0     10u
Bmx    mx    0     I = V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)
.nodeset V(v5)=5 V(xpin)=4.6 V(xvin)=4.2 V(xi)=1.3 V(xc)=1.3 V(ic)=1.3 V(icf)=1.3
