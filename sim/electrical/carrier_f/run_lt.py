#!/usr/bin/env python3
"""PURSUIT-1 carrier release f: LTspice runs, 2 at a time, 1 thread each. 2.5 W in full at 25 nH; 0.5 A, and 15 and 35 nH, at 4.90 and 5.10 V only (LTspice refuses a one-value step). Logs in out/lt_*.log."""
import os, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import rev_e_c13_gen as G
H = G.HERE; W = "/Applications/LTspice.app/Contents/SharedSupport/ltspice/bin/wine"; EXE = r"C:\Program Files\ADI\LTspice\LTspice.exe"; jobs = []
P7, P15 = "rev_e_path_split_e_7.5n.inc", "rev_e_path_split_e.inc"; tend = {"locked": 1.2, "drifting": 2.0, "braking": 1.2}
for n in ("c6_load", "c6_fault", "c6_short", "c7_bank", "c7b_bus"):
    f = os.path.join(H, "lt", n + ".net"); t = open(f).read()
    if "threads=" not in t: open(f, "w").write(t.replace("\n.end\n", "\n.options threads=1\n.end\n"))
    jobs.append(n)
jobs += [f"rev_e_c11_{i}" for i in range(1, 7)]
for lw in (15, 25, 35):
    for i in (1, 2, 3):
        t = open(os.path.join(H, f"lt/rev_e_c12_{i}.net")).read(); n = f"c12_{i}_lw{lw}"; open(os.path.join(H, f"lt/{n}.net"), "w").write(t.replace("lw5=25n", f"lw5={lw}n")); jobs.append(n)
for L, path in (("7", P7), ("15", P15)):
    for lw in (25, 35, 15):
        for tag, ppk in (("w25", 2.5), ("a05", 0)):
            for m in G.MODES:
                if tag == "a05" and lw != 25: continue
                n = f"c13f_{L}_{tag}_{m}_lw{lw}"; G.LW5 = lw * 1e-9
                G.lt(n, n, m, tend[m], ppk, vrs=G.SET if (tag == "w25" and lw == 25) else ["4.90", "5.10"], path=path); jobs.append(n)
def go(n):
    t0 = time.time(); b = os.path.join(H, "lt", n); win = "Z:" + (b + ".net").replace("/", "\\")
    try: subprocess.run([W, "--bottle=ltspice", "--wait-children", EXE, "-b", win], capture_output=True, timeout=1500, stdin=subprocess.DEVNULL, env={**os.environ, "OMP_NUM_THREADS": "1"})
    except subprocess.TimeoutExpired: print("TIMEOUT", n, flush=True); return
    ok = os.path.exists(b + ".log") and b"Total elapsed" in open(b + ".log", "rb").read().replace(b"\0", b"")
    if ok: os.replace(b + ".log", os.path.join(H, "out", "lt_" + n + ".log"))
    for e in (".raw", ".op.raw", ".net.bak", ".db", ".log.raw"):
        if os.path.exists(b + e): os.remove(b + e)
    print(n, "done" if ok else "NO LOG", f"{time.time() - t0:.0f}s", flush=True)
if __name__ == "__main__":
    import sys
    jobs = [j for j in jobs if len(sys.argv) < 2 or sys.argv[1] in j]
    with ThreadPoolExecutor(2) as ex: list(ex.map(go, jobs))
