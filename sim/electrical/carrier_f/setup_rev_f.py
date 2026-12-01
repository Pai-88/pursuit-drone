#!/usr/bin/env python3
"""PURSUIT-1 carrier, release f: the edits made to the copied release e includes and generators (this folder only). Applied once, kept as the record.
Design calculation only, nothing measured.

Inputs (calc, copper_solve.py and check_feed.py on hardware/carrier_f, board md5 ec8d2477074f802239f8b588ac9de852, 35 um, 20 C):
  battery copper 1.740 mOhm two packs, 2.514 one fuse open (powers at 24 A). Two packs = branch/2 + shared, one = branch + shared, so
  branch 1.55 and shared 0.965 mOhm (release e 2.54 and 0.34). +25 % hot: rpcu 1.94m, shared 1.21m (release e 3.18m, 0.43m).
  The shared part is 0.74 in VBAT and 0.22 in GND (0.709 and 0.197 W against 0.990 and 0.267 W, same method): hot 0.93 and 0.28.
  5 V feed: WP7 to F4 2.94, bridge 0.60, F4 to Q10 0.16, Q10 to J6.2 3.76 (7.45 in all); GND J6.1 to WP4 7.62 mOhm; Q11 tap 3.6 to 3.9 mV.
"""
import os
H = os.path.dirname(os.path.abspath(__file__))
def ed(f, *ab):
    p = os.path.join(H, f); t = open(p).read()
    for a, b in ab:
        assert a in t, (f, a); t = t.replace(a, b)
    open(p, "w").write(t)
ed("net/carrier_path.inc", ("rpcu=3.18m", "rpcu=1.94m"), ("rlink=2.03m", "rlink=2.81m"),
   ("*   rpcu   3.18 mOhm  carrier copper per pack branch, pad to VBAT and return: 2.54 mOhm", "*   RELEASE F: rpcu 1.94, rlink 1.6 + 1.21 (setup_rev_f.py). The release e text follows.\n*   rpcu   3.18 mOhm  carrier copper per pack branch, pad to VBAT and return: 2.54 mOhm"))
ed("net/rev_e_path_split_e.inc", ("rpcu=3.18m", "rpcu=1.94m"), ("rcu=0.43m rlw=0.8m lself=15n", "rcu=1.21m rcn=0.001m rlw=0.8m lself=15n lsp={lself} lsn={lself}"),
   ("Llp    l1    pad   {lself}", "Llp    l1    pad   {lsp}"), ("Lln    0     n1    {lself}", "Rcn    0     gc    {rcn}\nLln    gc    n1    {lsn}"), ("* Release e values", "* RELEASE F copper (setup_rev_f.py) on: Release e values"))
ed("rev_e_c11_gen.py", ('("rpcu=2.8m", "rpcu=3.18m"), ("cbk=880u", "cbk=1320u"), ("rcu=0.85m", "rcu=0.43m")', '("rpcu=2.8m", "rpcu=1.94m"), ("cbk=880u", "cbk=1320u"), ("rcu=0.85m", "rcu=1.21m")'))
ed("rev_e_c12_gen.py", ("RCA = 3.82e-3", "RCA = 3.70e-3"), ("RCB = 3.59e-3 + 7.66e-3", "RCB = 3.76e-3 + 7.62e-3"))
ed("rev_e_c13_gen.py", ("RCA = 3.82e-3", "RCA = 3.70e-3"), ("RCB = 3.59e-3 + 7.66e-3", "RCB = 3.76e-3 + 7.62e-3"), ("LW5, LMX = 15e-9, 80e-9", "LW5, LMX = 25e-9, 80e-9"))
s = open(os.path.join(H, "net/rev_e_path_split_e.inc")).read()
for nh in ("7.5", "10", "22"):
    open(os.path.join(H, f"net/rev_e_path_split_e_{nh}n.inc"), "w").write(f"* lead loop {nh} nH\n" + s.replace("lself=15n", f"lself={nh}n"))
# the lead as drawn (est, calc): BAT+ 5.7 mm, BAT- 7.9 mm, 20 AWG radius 0.41 mm (gauge unread), 3.3 mm apart on average. Partial self 2.94 and 4.58 nH, mutual 1.07 nH (k 0.29): loop 5.4, ground conductor's share 3.5
d = s.replace("lself=15n lsp={lself} lsn={lself}", "lself=7.5n lsp=2.94n lsn=4.58n")
open(os.path.join(H, "net/path_f_drawn.inc"), "w").write("* lead as drawn, deck sets kpn=0.29\n" + d)
for nh in ("7.5", "15"):   # the shared GND copper in the BAT- side instead of all in BAT+
    open(os.path.join(H, f"net/path_f_gnd_{nh}n.inc"), "w").write(f"* shared copper split 0.93 BAT+, 0.28 BAT-, lead {nh} nH\n" + s.replace("rcu=1.21m rcn=0.001m", "rcu=0.93m rcn=0.28m").replace("lself=15n", f"lself={nh}n"))
