* Candidate C: a small boost from VBAT for the MaixCAM alone, TI TPS61023DRLR (LCSC C919459), 1 uH Murata
* DFE252012F-1R0M (C435392), 2 x 22 uF out, 10 uF in, divider of two 1 % resistors. Averaged current-mode model
* in the same form as the Matrix regulator of net/carrier_rail.inc, from node pad (VBAT) to fk (5V_CAM):
*   vrefb  set point. Nominal 5.00 V. VREF 580 / 595 / 610 mV (spec, TI SLVSF14B p5) and the divider's 1 %
*          resistors (+/-1.76 % on the ratio, calc) give 4.79 to 5.22 V; each deck sets the corner
*   etab   0.90 at about 2 W from 3.3 V (est, from the typical efficiency curve family)
*   fcb    15 kHz crossover (est); coutb 20 uF after DC bias (est); taub 1 us current-loop lag (est)
*   ilimb  2.7 A, the valley current limit minimum (spec)
* The command cannot go negative: in PFM the converter does not sink, and its high-side body diode blocks VOUT to SW,
* so a MaixCAM on its own USB cannot drive current back into VBAT (est from the topology).
.param etab=0.90 fcb=15k coutb=20u taub=1u ilimb=2.7
.param kpb={6.2832*fcb*coutb*5/(etab*3.3)} kib={kpb*6.2832*fcb*0.577}
Bbi    0     bxi   I = kib*(vrefb - V(fk))
Cbi    bxi   0     1
Rbi    bxi   0     1
Bbc    bxc   0     V = kpb*(vrefb - V(fk)) + V(bxi)
* a smooth clamp at zero (no sinking), (x + sqrt(x^2 + 1e-4))/2, so the operating point has a gradient everywhere
Bbl    bic   0     V = 0.5*(V(bxc) + sqrt(V(bxc)*V(bxc) + 1e-4))/pow(1 + pow(V(bxc)*V(bxc)/(ilimb*ilimb), 4), 0.125)
Rbl    bic   bicf  1
Cbl    bicf  0     {taub}
Bbin2  pad   0     I = V(bicf)
Bbout2 0     fk    I = etab*V(pad)*V(bicf)/max(V(fk), 0.5)
Coutb  fk    0     {coutb}
* DC path for the operating point (50 uA at 5 V, negligible), and starting guesses near the loaded state
Rfkg   fk    0     100k
.nodeset V(fk)=4.9 V(mx)=4.85 V(bxi)=0.6 V(bxc)=0.6 V(bic)=0.6 V(bicf)=0.6
