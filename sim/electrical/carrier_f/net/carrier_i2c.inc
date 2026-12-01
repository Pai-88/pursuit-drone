* PURSUIT-1 carrier board: the XIAO's I2C bus through the carrier copper and the soldered range pads to the VL53L5CX (from net/i2c_bus.inc)
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Shared, unchanged, by the ngspice deck q9_i2c_bus.cir and the LTspice decks ltspice/q9_edges.net and
* q9_drive.net. XIAO D5 (GPIO6) = SCL, D10 (GPIO9) = SDA, on the XIAO's 3.3 V.
*
* Each deck defines before this file: rpm (pull-ups on the front module), rpx (pull-ups added at the XIAO; 1e9 =
* none), rrc (1u = rear module connected, 1e9 = not), rpr (pull-ups on the rear module), ron and isat (the XIAO's
* open-drain driver), and the control sources V(cscl), V(csda) (1 = XIAO pulls the line low) and V(cack)
* (1 = the VL53L5CX pulls SDA low).
*
* Values (tag: spec = published, calc = arithmetic here, est = assumed here)
*   ESP32-S3 pin       2 pF (spec, ESP32-S3 datasheet v2.2 Table 5-4); internal pull-up 45 kOhm (spec, same)
*   XIAO driver        pull-down conductance ramped over 2 ns (est); current isat x tanh(V / (ron x isat)):
*                      ron 17.7 Ohm at drive strength 3 (calc: 0.495 V at 28 mA, spec, Table 5-4); 35, 71 and
*                      141 Ohm at strengths 2 (the default for these pins, spec), 1 and 0 (est, scaled by the
*                      20, 10 and 5 mA nominal strengths); isat 80, 40, 20, 10 mA (est)
*   VL53L5CX           SCL input 4 pF, SDA 10 pF (spec maximum, DS13754 Rev 2 Table 8); its SDA driver 100 Ohm
*                      (calc: VOL 0.4 V at 4 mA, spec, Table 16), limited to 12 mA (est, the table's stated load)
*   VL53L1X (rear)     SCL 4 pF, SDA 10 pF (spec maximum, DS12385 Rev 8 Table 7)
*   module PCB, plug   3 pF per line on each module (est)
*   leads              28 AWG silicone, front 100 mm, rear 150 mm (est); per 100 mm 21.3 mOhm (calc, 212.9
*                      mOhm/m), 80 nH (est, 0.8 uH/m) and 5 pF to the ground wire (est, 50 pF/m), split
*                      between the two ends; SCL and SDA laid together: 2 pF between them at the front module
*                      (est) and inductive coupling k = 0.5 (est)
* ltrser: as in battery_path.inc (1 mOhm in the LTspice decks, 0 in the ngspice decks).
* ------------------------------------------------------------------------------------------------
* Carrier changes: the front lead is 90 mm, the 76.8 mm routed length plus margin (19.2 mOhm, 72 nH, 4.5 pF, scaled from 100 mm). Each deck
* defines rbs, lbs, cbs (SCL) and rbd, lbd, cbd (SDA): the routed board copper, X pin to the range pad, plus a 1 mOhm soldered joint (est).
.param vdd=3.3 rwf=19.2m lwf=72n cwf=4.5p rwr=32m lwr=120n cwr=7.5p cmod=3p kss=0.5 cmf=2p

Vdd    vdd   0     {vdd}

* ---- the XIAO (master) end ----
Cpm1   sclm  0     2p
Cpm2   sdam  0     2p
Rpx1   vdd   sclm  {rpx}
Rpx2   vdd   sdam  {rpx}
Bdr1   sclm  0     I = V(cscl)*isat*tanh(V(sclm)/(ron*isat))
Bdr2   sdam  0     I = V(csda)*isat*tanh(V(sdam)/(ron*isat))

* ---- front lead, 100 mm ----
Rbs    sclm  bs1   {rbs-ltrser}
Lbs    bs1   sclb  {lbs}
Cbs    sclb  0     {cbs}
Cw1a   sclb  0     {cwf/2}
Rw1    sclb  w1    {rwf-ltrser}
Lw1    w1    sclf  {lwf}
Cw1b   sclf  0     {cwf/2}
Rbd    sdam  bd1   {rbd-ltrser}
Lbd    bd1   sdab  {lbd}
Cbd    sdab  0     {cbd}
Cw2a   sdab  0     {cwf/2}
Rw2    sdab  w2    {rwf-ltrser}
Lw2    w2    sdaf  {lwf}
Cw2b   sdaf  0     {cwf/2}
Kw12   Lw1   Lw2   {kss}
Cmf    sclf  sdaf  {cmf}

* ---- front module, VL53L5CX ----
Cfm1   sclf  0     {4e-12+cmod}
Cfm2   sdaf  0     {10e-12+cmod}
Rpm1   vdd   sclf  {rpm}
Rpm2   vdd   sdaf  {rpm}
Bak    sdaf  0     I = V(cack)*0.012*tanh(V(sdaf)/(100*0.012))

* ---- rear lead, 150 mm, and rear module, VL53L1X (connected when rrc = 1u) ----
Rrc1   sclm  rc1   {rrc}
Rrc2   sdam  rc2   {rrc}
Cw3a   rc1   0     {cwr/2}
Rw3    rc1   w3    {rwr-ltrser}
Lw3    w3    sclr  {lwr}
Cw3b   sclr  0     {cwr/2}
Cw4a   rc2   0     {cwr/2}
Rw4    rc2   w4    {rwr-ltrser}
Lw4    w4    sdar  {lwr}
Cw4b   sdar  0     {cwr/2}
Kw34   Lw3   Lw4   {kss}
Crm1   sclr  0     {4e-12+cmod}
Crm2   sdar  0     {10e-12+cmod}
Rpr1   vdd   sclr  {rpr}
Rpr2   vdd   sdar  {rpr}
