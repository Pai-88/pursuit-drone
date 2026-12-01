* PURSUIT-1 carrier board, release e study, item 4: the Matrix UART through J3, both directions, with each line held
* at a steady low and a steady high while the motors run (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Receiver thresholds (spec):
*   XIAO ESP32-S3, D4 (XIAO_RX_FC): VIL 0.25 x VDD = 0.825 V, VIH 0.75 x VDD = 2.475 V at 3.3 V; pin 2 pF; no input
*     hysteresis given (Espressif ESP32-S3 Series Datasheet v2.2, Table 5-4)
*   STM32G473 (Matrix), its UART RX: VIL 0.3 x VDD = 0.99 V and VIH 0.7 x VDD = 2.31 V (tested); 0.39 x VDD - 0.06 =
*     1.227 V and 0.49 x VDD + 0.26 = 1.877 V by design; hysteresis 200 mV typ; pin 5 pF (ST DS12712 Rev 5, Table 54)
* Assumed (est): STM32 output 40 Ohm, ESP32-S3 output 33 Ohm (as q4), stray 5 pF at the XIAO pin and 3 pF at the STM32
* pin, clamp diodes as q4 (Is 1e-14 A, N 1, Rs 10 Ohm): XIAO pin to its 3.3 V and to GND; STM32 FT pin to its GND only.
* J3 lead: 100 mm SH 4P, each wire 21.3 mOhm (calc), 80 nH and 5 pF (est, as q4). The 15 mm of each wire nearest the
* Matrix (12 nH) may lie along the factory lead: ksp and ksn couple it to the lead's BAT+ and BAT- conductors (est).
* Carrier side (release d): R1 1 kOhm FC_TX to XIAO D4, R2 1 kOhm XIAO D3 to FC_RX, at the XIAO. C5, from XIAO_RX_FC to
* GND, not fitted. Four receive branches hang off each FC_TX wire: a = 1k / none (release d), b = 1k / 220 pF,
* c = 1k / 330 pF, d = 2.2k / 220 pF.
* Each deck defines ksp, ksn and ltrser before this file; net/rev_e_path_split.inc supplies Llp and Lln.
* ------------------------------------------------------------------------------------------------
.param rws=21.3m lwa=12n lwb=68n cwh=2.5p
.model DCLMP D(Is=1e-14 N=1 Rs=10)
V33x   v33x  0     3.3

* ---- FC_TX held low (tl) and high (th), Matrix to XIAO ----
Vtl    tl0   mgnd  0
Rdtl   tl0   tl1   40
Cwtl1  tl1   mgnd  {cwh}
Bemtl  tl2   tl2m  V = (msp/1u)*V(dlp) - (msn/1u)*V(dln)
Lwtla  tl2m  tl1   {lwa}
Lwtlb  tl3   tl2   {lwb}
Rwtl   tl3   j3tl  {rws-2*ltrser}
Cwtl2  j3tl  0     {cwh}
Vth    th0   mgnd  3.3
Rdth   th0   th1   40
Cwth1  th1   mgnd  {cwh}
Bemth  th2   th2m  V = (msp/1u)*V(dlp) - (msn/1u)*V(dln)
Lwtha  th2m  th1   {lwa}
Lwthb  th3   th2   {lwb}
Rwth   th3   j3th  {rws-2*ltrser}
Cwth2  j3th  0     {cwh}
* receive branches at the XIAO, low line
R1tla  j3tl  xtla  1k
C5tla  xtla  0     7p
R1tlb  j3tl  xtlb  1k
C5tlb  xtlb  0     227p
R1tlc  j3tl  xtlc  1k
C5tlc  xtlc  0     337p
R1tld  j3tl  xtld  2.2k
C5tld  xtld  0     227p
Dhtla  xtla  v33x  DCLMP
Dltla  0     xtla  DCLMP
Dhtlb  xtlb  v33x  DCLMP
Dltlb  0     xtlb  DCLMP
Dhtlc  xtlc  v33x  DCLMP
Dltlc  0     xtlc  DCLMP
Dhtld  xtld  v33x  DCLMP
Dltld  0     xtld  DCLMP
* receive branches at the XIAO, high line
R1tha  j3th  xtha  1k
C5tha  xtha  0     7p
R1thb  j3th  xthb  1k
C5thb  xthb  0     227p
R1thc  j3th  xthc  1k
C5thc  xthc  0     337p
R1thd  j3th  xthd  2.2k
C5thd  xthd  0     227p
Dhtha  xtha  v33x  DCLMP
Dltha  0     xtha  DCLMP
Dhthb  xthb  v33x  DCLMP
Dlthb  0     xthb  DCLMP
Dhthc  xthc  v33x  DCLMP
Dlthc  0     xthc  DCLMP
Dhthd  xthd  v33x  DCLMP
Dlthd  0     xthd  DCLMP

* ---- XIAO TX held low (rl) and high (rh), carrier to Matrix ----
Vrl    rl0   0     0
Rdrl   rl0   rl1   33
R2rl   rl1   j3rl  1k
Cwrl2  j3rl  0     {cwh}
Rwrl   j3rl  rl3   {rws-2*ltrser}
Lwrlb  rl3   rl2   {lwb}
Bemrl  rl2   rl2m  V = (msp/1u)*V(dlp) - (msn/1u)*V(dln)
Lwrla  rl2m  srl   {lwa}
Cwrl1  srl   mgnd  {cwh}
Csrl   srl   mgnd  8p
Dsrl   mgnd  srl   DCLMP
Vrh    rh0   0     3.3
Rdrh   rh0   rh1   33
R2rh   rh1   j3rh  1k
Cwrh2  j3rh  0     {cwh}
Rwrh   j3rh  rh3   {rws-2*ltrser}
Lwrhb  rh3   rh2   {lwb}
Bemrh  rh2   rh2m  V = (msp/1u)*V(dlp) - (msn/1u)*V(dln)
Lwrha  rh2m  srh   {lwa}
Cwrh1  srh   mgnd  {cwh}
Csrh   srh   mgnd  8p
Dsrh   mgnd  srh   DCLMP
* STM32 pin voltages against the STM32's own ground
Bsrl   vsrl  0     V = V(srl) - V(mgnd)
Rsrl   vsrl  0     1e6
Bsrh   vsrh  0     V = V(srh) - V(mgnd)
Rsrh   vsrh  0     1e6

* ---- the 15 mm of each J3 wire nearest the Matrix against the lead conductors ----
* The signal currents are microamps, so their pull on the lead is left out and the lead's pull on each wire is a series
* EMF: msp dI+/dt + msn dI-/dt, I+ the BAT+ current toward the Matrix (Vilpp), I- the BAT- current toward the
* Matrix (minus the current in Vilp). It is written from each wire's carrier end (n+) toward its Matrix end.
.param msp={ksp*sqrt(lwa*lself)} msn={ksn*sqrt(lwa*lself)}
* dI/dt of each conductor, read as the voltage on a 1 uH copy driven by the same current (no numerical derivative;
* LTspice's default 1 mOhm in the copy adds under 1 % at these rates)
Fdlp   0     dlp   Vilpp 1
Ldlp   dlp   0     1u
Fdln   0     dln   Vilp  1
Ldln   dln   0     1u
