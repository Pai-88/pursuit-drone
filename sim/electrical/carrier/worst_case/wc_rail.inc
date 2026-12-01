* patched copy written by wc_gen.py
* Written by rev_e_c13_gen.py from net/rev_e_rail.inc: the regulator and the flight board stand on mgnd, the carrier's loads on 0.
.param eta=0.88 tauc=1.6u ilim=4 vuvlo=2.5 vinn=3.3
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
Bint   0     xi    I = ki*(vref - V(v5,mgnd))
Cint   xi    0     1
Rint   xi    0     1
Bxc    xc    0     V = kp*(vref - V(v5,mgnd)) + V(xi)
Bic    ic    0     V = V(xc)/pow(1 + pow(V(xc)*V(xc)/(ilim*ilim), 4), 0.125)
Ric    ic    icf   1
Cic    icf   0     {tauc}
* drawn from the pads; delivered to the 5 V pad. The regulator stops below vuvlo over a 20 mV band (a smooth
* step, so a dip to the threshold does not stop the simulators; a real part has hysteresis and a restart).
Bbin   padr  mgnd   I = V(icf)*0.5*(1 + tanh((V(padr,mgnd) - vuvlo)/0.02))
Bbout  mgnd  v5    I = eta*V(padr,mgnd)*V(icf)*0.5*(1 + tanh((V(padr,mgnd) - vuvlo)/0.02))/max(V(v5,mgnd), 0.5)
Cout5  v5    c5    {cout5}
Rc5    c5    mgnd   {esr5}

* Below their working voltage the loads fall away like resistors (only so that the regulator stopping has an
* operating point; it changes nothing above 4 V on the 5 V pad).
* ---- the flight board's own load ----
Bfc    v5    mgnd   I = ifc*min(1, V(v5,mgnd)/4)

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

* ---- MaixCAM branch, split at the feed element, lead inductance lmx (est)
Rca    vi5   fa    {rca}
Rfag   fa    0     1e9
Rcb    fk    mxa   {rcb-ltrser}
Lcb    mxa   mx    {lmx}
Cmx    mx    mxe   {cmx}
Rmxe   mxe   0     {esrm}
Cadd   mx    cad   {cadd}
Radd   cad   0     10m
.nodeset V(v5)=5 V(xpin)=4.6 V(xvin)=4.2 V(xi)=1.3 V(xc)=1.3 V(ic)=1.3 V(icf)=1.3
