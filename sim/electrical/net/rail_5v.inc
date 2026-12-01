* PURSUIT-1 onboard build: the flight board's 5 V regulator and the loads on its 5 V pad
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Shared, unchanged, by the ngspice and LTspice decks q7 and q8. Needs node pad (the battery pads) from the deck.
*
* Regulator. BetaFPV lists the Matrix 1S BEC as 5 V, 3 A maximum and publishes neither the part, its topology nor
* how it regulates (spec, listings). From a 1S cell it must step up, so it is modelled as an averaged
* current-mode boost: the inductor current follows a command ic with a first-order lag tauc, a PI loop on the
* 5 V error sets ic, the input draws ic from the pads and the output receives eta x Vpad x ic / V5 (power
* balance). The loop is set for a crossover fc5 with about 60 deg of phase margin at vinn in. Not modelled: the
* right-half-plane zero of a boost, switching ripple, current-limit foldback; below vuvlo the regulator stops.
* Every regulator value is an estimate:
*   vref   5.00 V   set point (est; 4.75 and 5.25 V are the corners, 4.75 V being the old V2-P pass line)
*   eta    0.88     efficiency (est)
*   fc5    20 kHz   loop crossover (est; 10 to 40 kHz is the sensitivity range)
*   cout5  22 uF    output capacitance after DC bias, esr5 5 mOhm (est)
*   tauc   1.6 us   current-loop lag, a 100 kHz inner loop (est)
*   ilim   4 A      inductor current limit (est, for a 3 A output rating)
*   vuvlo  2.5 V    input below which it stops (est; BetaFPV states 2.85 V for the newer 3IN1 HD regulator)
*
* Loads on the 5 V pad (tag: spec, calc, est):
*   ifc    0.15 A   the flight board's own MCU, gyro, OSD and ELRS receiver (est)
*   flow   MATEK 3901-L0X, 40 mA, input 4.5 to 5.5 V (spec, MATEK page), over 2 x 100 mm of 28 AWG
*   XIAO   2 x 100 mm of 28 AWG (42.6 mOhm, calc), a 1N5817, the XIAO's own C10 1 uF, D2 LMBR4010BST5G, its
*          VIN capacitance 6.9 uF (spec, XIAO schematic v1.4, as in q3) and a sink at VIN equal to the 3.3 V
*          load i33 (an upper bound for a buck); i33 = the ESP32-S3 plus the VL53L5CX, set by each deck.
*          v33 is the XIAO's 3.3 V: 3.3 V x (1 + t33) while VIN is above 3.3 V + i33 x 0.36 Ohm (SGM6029 high
*          side 310 mOhm maximum, spec, plus 50 mOhm for L4, est), VIN less that drop otherwise
*   MaixCAM  2 x 100 mm of 28 AWG (est length), a second 1N5817, 10 uF at its input (est) and a constant-power
*          load pm (W) set by each deck (about 1.6 W at 5 V, est)
*   dsel   0: both 1N5817 on the library model; 1: both at the onsemi maximum forward voltage (the diode not
*          selected sits behind 1 MOhm; 1 TOhm to ground on each diode's anode only quietens a topology check)
* ------------------------------------------------------------------------------------------------
* Each deck defines vref, fc5, dsel and t33 before this file, and the sources V(i33n) (A) and V(pmn) (W).
.param eta=0.88 cout5=22u esr5=5m tauc=1.6u ilim=4 vuvlo=2.5 vinn=3.3
.param kp={6.2832*fc5*cout5*vref/(eta*vinn)} ki={kp*6.2832*fc5*0.577}
.param ifc=0.15 iflow=0.04 rw28=42.6m rwt=42.6m itof=0.095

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
Rwfl   v5    fl    {rw28}
Cfl    fl    0     1u
Bfl    fl    0     I = iflow*min(1, V(fl)/4)

* ---- XIAO and, on its 3.3 V, the VL53L5CX ----
Rwx    v5    xa    {rw28}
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

* ---- MaixCAM ----
Rwm    v5    ma    {rw28}
Rml    ma    mal   {1u + dsel*1e6}
Dml    mal   mx    D1N5817_LIB
Rmm    ma    mam   {1u + (1 - dsel)*1e6}
Dmm    mam   mx    D1N5817_MAX
Rmlg   mal   0     1e12
Rmmg   mam   0     1e12
Cmx    mx    0     10u
Bmx    mx    0     I = V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)
* starting guesses for the operating point. ngspice holds them on the operating point it reports (it leaves about
* 45 mA on the XIAO's VIN node, 4 mV); every ngspice result is therefore read after a transient has settled from
* it, or from a sweep, and LTspice reads its operating point directly.
.nodeset V(v5)=5 V(xpin)=4.6 V(xvin)=4.2 V(mx)=4.6 V(xi)=1.3 V(xc)=1.3 V(ic)=1.3 V(icf)=1.3
