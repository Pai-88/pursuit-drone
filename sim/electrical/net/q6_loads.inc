* PURSUIT-1 onboard build, circuit 6: the loads on the battery path (design calculation, nothing built)
* ------------------------------------------------------------------------------------------------
* Shared, unchanged, by the ngspice deck q6_battery_fuse.cir and the LTspice decks ltspice/q6_*.net.
* Each deck defines iload, phov, hsel, ibst, bsel, rsh and tsh before this file.
*
* Iload  a current load for the sweeps.
* Bhov   with hsel = 1, the 32.2 W hover (sim, FRONTIER section 4, 127.8 g on the 4IN1 board) as a constant power,
*        replaced by ibst amperes while V(wb) = 1 (the burst window, 0.1 to 0.6 s, when bsel = 1). The hover holds
*        its power only as fast as the flight board raises the throttle to hold thrust, so the power is divided by
*        the pad voltage through a 0.1 s low-pass (est). Faster than that the motors draw a fixed current; an
*        instantaneous constant-power load would put a spurious negative resistance across the lead inductance.
* Ssh    a short of rsh at the pads, closing at tsh.
* Bi2t   the integral of the lead current squared from the moment the short closes, in A2s, against the fuse's
*        melting I2t of 1130 A2s (spec: Littelfuse MINI 30 A, 0297030, distributor table; the low-profile part's
*        own figure was not read).
* ------------------------------------------------------------------------------------------------
Iload  pad   0     {iload}
Rlp    pad   vsl   1k
Clp    vsl   0     100u
Bhov   pad   0     I = hsel*(phov/max(V(vsl), 1.0)*(1 - V(wb)) + ibst*V(wb))
Vwb    wb    0     PWL(0 0 0.1 0 0.101 {bsel} 0.6 {bsel} 0.601 0)
Vshc   shc   0     PULSE(0 1 {tsh} 1u 1u 10 20)
Ssh    pad   sh    shc   0   SWSHORT
Rsh    sh    0     {rsh}
.model SWSHORT SW(Ron=1u Roff=1e12 Vt=0.5 Vh=0.1)
Bi2t   0     i2t   I = I(Vilead)*I(Vilead)*V(shc)
Ci2t   i2t   0     1
Ri2t   i2t   0     1e15
