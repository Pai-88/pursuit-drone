#!/usr/bin/env python3
"""LTspice cross-check of chosen rows of results.csv (c14). Writes lt_<id>.net, runs LTspice 26 under the app's own wine (as ../run_rev_e_pwr.sh does),
appends lt_results.csv, keeps the .net, removes .raw and the other output. wc_lt.py ID ...   Design calculation only."""
import csv, os, re, subprocess, sys
import wc_gen as G
W = "/Applications/LTspice.app/Contents/SharedSupport/ltspice/bin/wine"; EXE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
D = {r["id"]: r for r in csv.DictReader(open(os.path.join(G.H, "results.csv")))}
def go(i):
    r = D[i]; b = os.path.join(G.H, "lt_" + i); open(b + ".net", "w").write(G.deck(r, lt=True))
    win = "Z:" + (b + ".net").replace("/", "\\")
    try: subprocess.run([W, "--bottle=ltspice", "--wait-children", EXE, "-b", win], capture_output=True, timeout=400, stdin=subprocess.DEVNULL, env={**os.environ, "OMP_NUM_THREADS": "1"})
    except subprocess.TimeoutExpired: print("TIMEOUT", i, flush=True); return
    if not os.path.exists(b + ".log"): print("no log", i, flush=True); return
    t = open(b + ".log", "rb").read(); t = t.decode("utf-16-le", "ignore") if t[1:2] == b"\0" or t[:2] == b"\xff\xfe" else t.decode("utf-8", "ignore")
    v = {k: m.group(1) for k, *_ in G.MEAS for m in [re.search(rf"(?im)^\s*{k}\s*:.*?=\s*([-+0-9.eE]+)", t)] if m}
    for e in (".raw", ".op.raw", ".log", ".net.bak", ".db", ".log.raw"):
        if os.path.exists(b + e): os.remove(b + e)
    if len(v) < len(G.MEAS): print("INCOMPLETE", i, len(v), t[-400:], flush=True); return
    f = lambda k: float(v[k]); v["uart_away"] = f"{min(.825 - f('ula'), f('uha') - 2.475):.4f}"; v["uart_along"] = f"{min(.825 - f('ulb'), f('uhb') - 2.475):.4f}"
    p = os.path.join(G.H, "lt_results.csv"); new = not os.path.exists(p); C = ["id", *[m[0] for m in G.MEAS], "uart_away", "uart_along"]
    with open(p, "a", newline="") as fh:
        w = csv.DictWriter(fh, C)
        if new: w.writeheader()
        w.writerow({"id": i, **v})
    print(i, "ng", *[f"{float(r[k]):.4f}" for k in ("mxmin", "mxmax", "flfmin", "vimax", "uart_away")], "lt", *[f"{float(v[k]):.4f}" for k in ("mxmin", "mxmax", "flfmin", "vimax", "uart_away")], flush=True)
if __name__ == "__main__":
    for i in sys.argv[1:]: go(i)
