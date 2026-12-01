* Candidate B2: TI LM66100DCKR (LCSC C2869734) with CE tied to OUT, ST open, GND to the pour. Between fa (VIN) and
* fk (VOUT). Comparator input is VIN - VOUT through a 1 us lag (the 2 us typical turn-off time, est as a lag).
* The device works from VIN of 1.5 V (spec, recommended minimum): below about that the FET is held off here, which
* leaves only the body diode (est; the sheet gives no figure for an unpowered VIN).
Elm    lmc   0     fa    fk    1
Rlmc   lmc   lmf   1k
Clmc   lmf   0     1n
Slmv   fa    lmm   fa    0     SWLM66V
Slm    lmm   fk    lmf   0     SWLM66
Dlm    fa    fk    DLM66_BODY
.model SWLM66V SW(Ron=1m Roff=1e9 Vt=1.45 Vh=0.05)
