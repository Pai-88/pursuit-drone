* patched copy written by wc_gen.py
* a: J3 clear of BAT+ (build rule), b: J3 along BAT+ (forbidden), l/h: line held low/high
.param rws=21.3m lwa=12n lwb=68n cwh=2.5p lc5=50n
.model DCLMP D(Is=1e-14 N=1 Rs=10)
V33x v33x 0 3.3
Fdlp 0 dlp Vilpp 1
Ldlp dlp 0 1u
Fdln 0 dln Vilp 1
Ldln dln 0 1u
.param mpa={1e-6*sqrt(lwa*lself)} mpb={0.6*sqrt(lwa*lself)} mnb={0.4*sqrt(lwa*lself)}
Vla la0 mgnd 0
Rdla la0 la1 40
Cw1la la1 mgnd {cwh}
Bela la2 la2m V = (mpa/1u)*V(dlp) - (mpa/1u)*V(dln)
Lwala la2m la1 {lwa}
Lwbla la3 la2 {lwb}
Rwla la3 laj {rws-2*ltrser}
Cw2la laj 0 {cwh}
R1la laj xla 1k
Cpla xla 0 7p
Dhla xla v33x DCLMP
Dlla 0 xla DCLMP
C5la xla lac 220p
Rc5la lac lar {10m+0*ltrser}
Lc5la lar 0 {lc5}
Vha ha0 mgnd 3.3
Rdha ha0 ha1 40
Cw1ha ha1 mgnd {cwh}
Beha ha2 ha2m V = (mpa/1u)*V(dlp) - (mpa/1u)*V(dln)
Lwaha ha2m ha1 {lwa}
Lwbha ha3 ha2 {lwb}
Rwha ha3 haj {rws-2*ltrser}
Cw2ha haj 0 {cwh}
R1ha haj xha 1k
Cpha xha 0 7p
Dhha xha v33x DCLMP
Dlha 0 xha DCLMP
C5ha xha hac 220p
Rc5ha hac har {10m+0*ltrser}
Lc5ha har 0 {lc5}
Vlb lb0 mgnd 0
Rdlb lb0 lb1 40
Cw1lb lb1 mgnd {cwh}
Belb lb2 lb2m V = (mpb/1u)*V(dlp) - (mnb/1u)*V(dln)
Lwalb lb2m lb1 {lwa}
Lwblb lb3 lb2 {lwb}
Rwlb lb3 lbj {rws-2*ltrser}
Cw2lb lbj 0 {cwh}
R1lb lbj xlb 1k
Cplb xlb 0 7p
Dhlb xlb v33x DCLMP
Dllb 0 xlb DCLMP
C5lb xlb lbc 220p
Rc5lb lbc lbr {10m+0*ltrser}
Lc5lb lbr 0 {lc5}
Vhb hb0 mgnd 3.3
Rdhb hb0 hb1 40
Cw1hb hb1 mgnd {cwh}
Behb hb2 hb2m V = (mpb/1u)*V(dlp) - (mnb/1u)*V(dln)
Lwahb hb2m hb1 {lwa}
Lwbhb hb3 hb2 {lwb}
Rwhb hb3 hbj {rws-2*ltrser}
Cw2hb hbj 0 {cwh}
R1hb hbj xhb 1k
Cphb xhb 0 7p
Dhhb xhb v33x DCLMP
Dlhb 0 xhb DCLMP
C5hb xhb hbc 220p
Rc5hb hbc hbr {10m+0*ltrser}
Lc5hb hbr 0 {lc5}
