* patched copy written by wc_gen.py
* PURSUIT-1 carrier board, release e study: device models for the MaixCAM feed candidates
* (design calculation, nothing built or measured; shared unchanged by the ngspice and LTspice decks)
* ------------------------------------------------------------------------------------------------
* DMBR120VL_MAX  onsemi MBR120VLSFT1G (LCSC C223608), fitted to its maximum instantaneous forward voltage table
*                (spec, onsemi MBR120VLSF/D Rev. 5, June 2025, p2): 0.315 V at 0.5 A and 0.340 V at 1.0 A at 25 C,
*                0.270 V and 0.300 V at 85 C. N fixed at 1; the fit is 7 mV under the 0.275 V maximum at 0.1 A.
*                Eg and Xti are set so that the 85 C points are met; below 25 C the curve is extrapolated (est):
*                0.330 V at 0.455 A and 0 C (calc)
* AO3401A_W      AOS AO3401A P-MOSFET (LCSC C15127), worst-case fit (spec, AOS AO3401A Rev 3.1, Dec 2023, p2):
*                threshold at the -1.3 V maximum, on-resistance 60 mOhm at VGS -4.5 V (the maximum; 25 C),
*                143 mOhm at -2.5 V (above the 85 mOhm maximum, so conservative there). Ciss 645 pF, Crss 55 pF (typ),
*                held constant (the feed moves slowly; a voltage-dependent Cgd only slowed LTspice). Body diode about
*                0.83 V at 1 A (0.7 typ, 1 V max)
* Q3906          the PNP set the 29 November study decks used, kept so that they still reproduce. CORRECTION, 30 November: it was labelled
*                "the LTspice standard.bjt entry". It is not. It is a widely circulated 2N3906 Gummel-Poon set whose origin was not
*                traced here, with TF 179.3 ps and TR 33.42 ns in the form used by c13 before 30 November, and without transit times in
*                the study decks. Nothing in release e rests on it
* Q3906_NXP      the model release e rests on, for the MMBT3906 (LCSC C7420354, hongjiacheng; same die family, est). Verbatim from LTspice
*                26.0.2, lib/cmp/standard.bjt, ".model 2N3906 ... mfg=NXP" (file md5 fd8df0c01e6db191b021c9f9a76b1fad), less the Vceo,
*                Icrating and mfg fields, which carry no equation. TR 250 ns and BR 4 give a storage time of about 630 ns at
*                10 mA, 1 mA, 1 mA (calc), against 225 ns maximum in the onsemi MMBT3906L sheet (spec): conservative.
*                No entry for an MMBT3906 by that name is in the library. Mismatch between the two transistors is set by
*                each deck through the area of Q12 (est: +/-20 mV of VBE as a factor 2.2 / 0.46)
* SWLM66         TI LM66100 (LCSC C2869734) as a hysteretic switch with CE tied to OUT (spec, TI SLVSEZ8A, p5):
*                ON resistance 120 mOhm (maximum, VIN 5 V, -40 to 125 C). The comparator closes the switch when
*                VCE - VIN falls below VON (-250 mV, its most negative limit) and opens it when VCE - VIN rises
*                above VOFF (+80 mV, its most positive limit): the latest turn-on and the latest turn-off
* DLM66_BODY     its body diode: 0.62 V at 10 mA (est inside the 0.1 to 1.1 V range of VFWD, spec)
* ------------------------------------------------------------------------------------------------
.model DMBR120VL_MAX D(Is=3.13u N=1.0 Rs=14.4m Eg=0.475 Xti=2 Cjo=150p M=0.4 Tnom=25)
.model AO3401A_W VDMOS(pchan Vto=-1.3 Kp=6.25 Rd=10m Rs=0 lambda=0.01 Cgs={590p*kc} Cgdmax={55p*kc} Cgdmin={55p*kc} Cjo=100p Is=2e-12 N=1.2 Rb=20m)
.model Q3906 PNP(IS=1.41f XTI=3 EG=1.11 VAF=18.7 BF=180.7 NE=1.5 ISE=0 IKF=80m XTB=1.5 BR=4.977 NC=2 ISC=0 IKR=0 RC=2.5 CJC=9.728p MJC=.5776 VJC=.75 FC=.5 CJE=8.063p MJE=.3677 VJE=.75 RB=10)
.model Q3906_NXP PNP(IS=1E-14 VAF=100 BF=200 IKF=0.4 XTB=1.5 BR=4 CJC=4.5E-12 CJE=10E-12 RB=20 RC=0.1 RE=0.1 TR=250E-9 TF=350E-12 ITF=1 VTF=2 XTF=3)
.model SWLM66 SW(Ron=0.12 Roff=1e8 Vt=0.085 Vh=0.165)
.model DLM66_BODY D(Is=1e-9 N=1.5 Rs=0.5)
