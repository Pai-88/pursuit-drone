* The fitted feed, nodes camb and camg. Written by rev_e_c13_gen.py. Q3906_NXP is LTspice's standard.bjt 2N3906 (NXP), transit times in.
Mfp    fa    camg  fk    AO3401A_W
Vos    fa    fe    {vos}
Q11    camb  camb  fe    Q3906_NXP
Q12    camg  camb  fk    Q3906_NXP {aq3}
Rfb10  camb  0     {ra}
Rfg11  camg  0     {rb}
Ccg    camg  0     2p
Ccb    camb  0     2p
