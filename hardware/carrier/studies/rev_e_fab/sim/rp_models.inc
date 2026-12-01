* Models for the reverse-polarity study (design calculation, nothing measured)
* QN: DOINGTER DOY150N02, TDFN3333-8, C45385105. Datasheet V1.0 (spec): RDS(on) 0.8 typ / 1.0 max mOhm at VGS 4.5 V, ID 20 A;
*     1.0 typ / 1.3 max at VGS 2.5 V, ID 10 A; VGS(th) 0.5 to 1.0 V; Ciss 5100 pF, Crss 760 pF; VSD 1.1 V max at 20 A.
*     No maker SPICE model is published: a VDMOS is fitted to the two MAX points (est), body diode to VSD (est).
.model QN VDMOS(Vto=0.8 Kp={kpq} Rd={rdq} Rs={rdq} Rg=1 Rb=10m Is=1e-8 N=1.05 Cgs=4.3n Cgdmax=1.5n Cgdmin=0.25n Cjo=1.5n)
* QK: MMBT3904 class NPN, the standard 2N3904 parameter set
.model QK NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)
.model SWC SW(Ron=100u Roff=1e6 Vt=0.5 Vh=-0.1)
