#!/usr/bin/env python3
"""LTspice decks that stopped with 'Iteration limit reached' at cshunt 1e-14: run again at 1e-13 (and 1e-12), one set point pair per deck. Writes the logs in place."""
import os, re, run_lt as R
for n in ("c13f_7_w25_locked_lw25", "c13f_7_w25_braking_lw25", "c13f_7_w25_drifting_lw15"):
    f = os.path.join(R.H, "lt", n + ".net"); t0 = open(f).read()
    for cs in ("1e-13", "3e-13", "1e-12"):
        open(f, "w").write(t0.replace("cshunt=1e-14", "cshunt=" + cs)); R.go(n)
        if b"Measurement" in open(os.path.join(R.H, "out", "lt_" + n + ".log"), "rb").read().replace(b"\0", b""): print(n, cs, "ok", flush=True); break
