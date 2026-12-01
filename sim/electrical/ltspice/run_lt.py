#!/usr/bin/env python3
"""PURSUIT-1 electrical circuits in LTspice: run the five KiCad netlists and compare with ngspice.

    python3 run_lt.py              write the decks, run LTspice, write out/*.csv and out/compare.csv
    python3 run_lt.py --no-run     rebuild the CSV from the .log and .raw files of an earlier run
    python3 run_lt.py --keep-raw   keep the LTspice .raw files in raw/ (deleted after reading otherwise)

Each deck (qN_<run>.net in this folder) includes, unchanged, the netlist that kicad-cli exported from sheet N
(../kicad/netlists/qN_*.cir) and adds LTspice cards only: .options, .save, the analysis, .step, .temp, .meas.
Source values that a run needs away from the sheet value are stepped (.step V2 list 0 1) and the runs at the
wanted value are read: LTspice refuses a one-value .step and a second .param of the same name.

LTspice runs one deck at a time in batch mode, at most four solver threads (.options threads=4). On macOS it
is the Windows program in the CrossOver wrapper inside LTspice.app:
    wine --bottle=ltspice "C:\\Program Files\\ADI\\LTspice\\LTspice.exe" -b Z:\\<path to deck>
(LTSPICE_WINE and LTSPICE_BOTTLE override the wrapper and the bottle).

Out: out/lt_qN_*.csv (data for the charts), out/qN_<run>.log (LTspice logs), out/compare.csv (every number
compared with the ngspice result in ../out), out/summary.txt. The q4 edges are also run at a 0.02 ns step
(deck q4_fine) and, in ngspice, on a scratch copy of ../q4_uart_links.cir at the same step (out/ng_q4_fine.csv):
the 2 ns step of the ngspice deck, used by both runs, is what separates the two programs at a few pF. The q3
operating point is also solved in ngspice with RELTOL 1e-6 (out/ng_q3_reltol.csv): the tens of uV between the
programs in DC are ngspice stopping its Newton iteration at the default RELTOL of 1e-3.
Design calculation only: nothing here is a measurement.
"""
import csv
import math
import os
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EL = os.path.dirname(HERE)
NG = os.path.join(EL, "out")                      # ngspice results (run_all.sh)
OUT = os.path.join(HERE, "out")
RAW = os.path.join(HERE, "raw")
WINE = os.environ.get("LTSPICE_WINE", "/Applications/LTspice.app/Contents/SharedSupport/ltspice/bin/wine")
BOTTLE = os.environ.get("LTSPICE_BOTTLE", "ltspice")
EXE = r"C:\Program Files\ADI\LTspice\LTspice.exe"

NET = {1: "q1_led_supply", 2: "q2_led_data_edge", 3: "q3_xiao_supply", 4: "q4_uart_links", 5: "q5_battery_path"}
OPT = ".options threads=4 numdgt=7 plotwinsize=0"   # numdgt > 6: double-precision data; no compression

VH = "V(amp)*100e3/(100e3+363.02)"                # DATA high level for the q2 10 / 90 % points, as in ngspice
VIH_N, VIL_N, VIH_C, VIL_C = 0.7 * 4.271, 0.3 * 4.271, 0.7 * 4.596, 0.3 * 4.596

# deck name -> (sheet, cards)
DECKS = {
    "q1_dc": (1, [".save V(vdda) V(vddb)",
                  ".dc V2 0.005 0.4 0.001",
                  ".step V1 list 4.75 5.00 5.20",
                  ".step temp list 0 25 50"]
              + [f".meas dc {v}_{tag} find V({v}) at={i}" for v in ("vdda", "vddb")
                 for tag, i in (("5m", "5m"), ("30m", "30m"), ("60m", "60m"), ("360m", "360m"))]),
    "q1_din": (1, [".save V(din)", ".dc V3 list 3.234 3.300 3.366"]),
    "q2_tran": (2, [".save V(din) V(src) V(amp)",
                    ".tran 0.1n 3.3u 0 0.2n",
                    ".step param cin list 5p 10p 15p 20p 30p 50p 75p 100p 150p 200p",
                    ".step V1 list 3.300 3.234",
                    ".step V2 list 0 1",
                    f".meas tran t10r when V(din)=0.1*{VH} rise=1",
                    f".meas tran t90r when V(din)=0.9*{VH} rise=1",
                    f".meas tran t90f when V(din)=0.9*{VH} fall=1",
                    f".meas tran t10f when V(din)=0.1*{VH} fall=1",
                    f".meas tran trn when V(din)={VIH_N:.4f} rise=1",
                    f".meas tran tfn when V(din)={VIL_N:.4f} fall=1",
                    f".meas tran trc when V(din)={VIH_C:.4f} rise=1",
                    f".meas tran tfc when V(din)={VIL_C:.4f} fall=1"]),
    "q2_op": (2, [".op"]),
    "q3_dc": (3, [".save V(pinA) V(vinA) V(pinB) V(vinB) V(pinC) V(vinC)",
                  ".dc V2 0.10 0.35 0.005",
                  ".step V1 list 4.75 5.00 5.20",
                  ".step temp list 0 25 50"]),
    "q3_pad": (3, [".save V(vinA) V(vinB) V(vinC)",
                   ".temp 0",
                   ".dc V1 3.90 5.20 0.002",
                   ".meas dc pad_a when V(vinA)=3.426",
                   ".meas dc pad_b when V(vinB)=3.426",
                   ".meas dc pad_c when V(vinC)=3.426"]),
    "q3_burst": (3, [".save V(pinB) V(vinB) V(pinC) V(vinC) V(ictl)",
                     ".temp 0",
                     ".tran 5u 6m 0 5u",
                     ".step V2 list 0.10 0.35",
                     ".step V3 list 0 1",
                     ".step param rs list 1u 0.3",
                     ".meas tran pinc_min min V(pinC) from=1m to=3m",
                     ".meas tran vinc_min min V(vinC) from=1m to=3m"]),
    "q4_tran": (4, [".save V(rx) V(src)",
                    ".tran 1n 45u 0 2n",
                    ".step param crx list 2p 5p 7p 10p 20p 50p 100p 200p 500p",
                    ".meas tran t90f when V(rx)=2.97 fall=1",
                    ".meas tran t10f when V(rx)=0.33 fall=1",
                    ".meas tran t10r when V(rx)=0.33 rise=1",
                    ".meas tran t90r when V(rx)=2.97 rise=1",
                    ".meas tran tvil when V(rx)=0.825 fall=1",
                    ".meas tran tvih when V(rx)=2.475 rise=1"]),
    "q4_fine": (4, [".save V(rx)",
                    ".tran 0.01n 22u 0 0.02n",
                    ".step param crx list 2p 5p 7p",
                    ".meas tran t90f when V(rx)=2.97 fall=1",
                    ".meas tran t10f when V(rx)=0.33 fall=1",
                    ".meas tran t10r when V(rx)=0.33 rise=1",
                    ".meas tran t90r when V(rx)=2.97 rise=1",
                    ".meas tran tvil when V(rx)=0.825 fall=1",
                    ".meas tran tvih when V(rx)=2.475 rise=1"]),
    "q4_op": (4, [".step param rload list 10 20 50 100 200 500 1k 2k 5k 10k 20k 50k 100k", ".op"]),
    "q5_dc": (5, [".save V(board) V(cell)", ".dc V2 0 30 0.25", ".step V1 list 4.1 3.7 3.4"]),
    "q5_table": (5, [".dc V2 list 7 8.4 24", ".step V1 list 4.1 3.7 3.4"]),
    "q5_thr": (5, [".save V(board)",
                   ".dc V1 3.0 4.3 0.0005",
                   ".step V2 list 7 8.4 24",
                   ".meas dc v330 when V(board)=3.30",
                   ".meas dc v315 when V(board)=3.15"]),
    "q5_step": (5, [".save V(board) V(istp)",
                    ".tran 1m 1.0 0 1m",
                    ".step V3 list 0 1",
                    ".step V1 list 4.1 3.7 3.4",
                    ".meas tran vb_before find V(board) at=0.09",
                    ".meas tran vb_start find V(board) at=0.102",
                    ".meas tran vb_end find V(board) at=0.599",
                    ".meas tran t330 when V(board)=3.30 fall=1",
                    ".meas tran t315 when V(board)=3.15 fall=1"]),
}
WHEN = re.compile(r"\.meas\s+\w+\s+(\w+)\s+when\b", re.I)


# ------------------------------------------------------------------------------------------------- running
def deck_text(name):
    sheet, cards = DECKS[name]
    return "\n".join([f"* PURSUIT-1 {name}: the KiCad netlist of sheet {sheet}, unchanged, plus LTspice analysis cards",
                      f".include ../kicad/netlists/{NET[sheet]}.cir", OPT, *cards, ".end"]) + "\n"


def winpath(p):
    return "Z:" + os.path.abspath(p).replace("/", "\\")


def run_deck(name):
    deck = os.path.join(HERE, name + ".net")
    for ext in (".log", ".raw", ".op.raw"):
        if os.path.exists(os.path.join(HERE, name + ext)):
            os.remove(os.path.join(HERE, name + ext))
    r = subprocess.run([WINE, f"--bottle={BOTTLE}", "--wait-children", EXE, "-b", winpath(deck)],
                       capture_output=True, text=True, timeout=600)
    log = os.path.join(HERE, name + ".log")
    if not os.path.exists(log):
        sys.exit(f"{name}: LTspice wrote no log (exit {r.returncode})")
    os.makedirs(RAW, exist_ok=True)
    shutil.move(log, os.path.join(OUT, name + ".log"))
    for ext in (".raw", ".op.raw"):
        if os.path.exists(os.path.join(HERE, name + ext)):
            shutil.move(os.path.join(HERE, name + ext), os.path.join(RAW, name + ext))
    for junk in os.listdir(HERE):                  # side files LTspice leaves beside a deck
        if junk.startswith(name + ".") and junk.split(".", 1)[1] in ("db", "log.raw", "net.bak", "fc"):
            os.remove(os.path.join(HERE, junk))


def read_log(name):
    with open(os.path.join(OUT, name + ".log"), "rb") as f:
        b = f.read()
    text = b.decode("utf-16-le") if b[:2] == b"\xff\xfe" or b[1:2] == b"\x00" else b.decode("utf-8", "replace")
    return text.replace("\r", "")


# -------------------------------------------------------------------------------------------------- reading
def read_raw(name):
    """(variable names, data[points, variables]) of an LTspice binary .raw file."""
    with open(os.path.join(RAW, name + ".raw"), "rb") as f:
        b = f.read()
    mark = "Binary:\n".encode("utf-16-le")
    i = b.find(mark)
    head = b[:i].decode("utf-16-le")
    nvar = int(re.search(r"No\. Variables:\s*(\d+)", head).group(1))
    npts = int(re.search(r"No\. Points:\s*(\d+)", head).group(1))
    flags = re.search(r"Flags:(.*)", head).group(1).split()
    names = re.findall(r"^\t\d+\t(\S+)\t", head.split("Variables:")[-1], re.M)
    assert len(names) == nvar, (name, names)
    body = b[i + len(mark):]
    if "double" in flags:
        data = np.frombuffer(body, dtype="<f8", count=npts * nvar).reshape(npts, nvar)
    else:
        dt = np.dtype([("x", "<f8")] + [(f"v{k}", "<f4") for k in range(1, nvar)])
        rec = np.frombuffer(body, dtype=dt, count=npts)
        data = np.column_stack([rec["x"]] + [rec[f"v{k}"].astype(float) for k in range(1, nvar)])
    data = data.copy()
    if names[0] == "time":
        data[:, 0] = np.abs(data[:, 0])            # LTspice marks some time points with a sign
    return names, data


def steps_of(log):
    """One dict per .step line of the log, in run order."""
    out = []
    for line in log.splitlines():
        if line.startswith(".step "):
            out.append({k.lower(): float(v) for k, v in re.findall(r"([\w]+)=([-+0-9.eE]+)", line)})
    return out


def split_runs(names, data, nsteps):
    """The rows of each run of a stepped .raw (the axis restarts at every run)."""
    if nsteps <= 1:
        return [data]
    x = data[:, 0]
    cut = [0] + [k for k in range(1, len(x)) if x[k] < x[k - 1] or (names[0] == "time" and x[k] == 0)] + [len(x)]
    runs = [data[a:b] for a, b in zip(cut, cut[1:])]
    if len(runs) != nsteps:                         # equal blocks (op sweeps with a restarting axis)
        runs = np.array_split(data, nsteps)
    return runs


def meas_of(log, name):
    """{measurement: [value per run]} from an LTspice log; nan where a measurement failed or is missing."""
    deck = DECKS[name][1]
    when = {m.group(1).lower() for c in deck for m in [WHEN.match(c)] if m}
    out = {}
    lines = log.splitlines()
    k = 0
    while k < len(lines):
        line = lines[k]
        m = re.match(r"^Measurement: (\w+)", line)
        if m:                                       # stepped: a table, the first value column is the result
            key = m.group(1).lower()
            vals = {}
            k += 2
            while k < len(lines) and re.match(r"^\s+\d+\s", lines[k]):
                cols = lines[k].split("\t")
                try:
                    vals[int(cols[0])] = float(cols[1])
                except (ValueError, IndexError):
                    vals[int(cols[0])] = float("nan")
                k += 1
            n = max([len(steps_of(log)), *vals.keys()]) if vals else 0
            out[key] = [vals.get(i, float("nan")) for i in range(1, n + 1)]
            continue
        m = re.match(r'^Measurement "(\w+)" FAIL', line)
        if m:
            out[m.group(1).lower()] = [float("nan")]
        m = re.match(r"^(\w+): (.*)$", line)
        if m and m.group(1).lower() in {re.match(r"\.meas\s+\w+\s+(\w+)", c, re.I).group(1).lower()
                                         for c in deck if c.lower().startswith(".meas")}:
            key, rest = m.group(1).lower(), m.group(2)
            if key in when:
                out[key] = [float(re.search(r"\bAT\s+([-+0-9.eE]+)", rest, re.I).group(1))]
            else:
                rest = re.split(r"\s+(?:at|FROM)\s+", rest)[0]
                out[key] = [float(rest.rsplit("=", 1)[1])]
        k += 1
    return out


def col(names, data, sig):
    return data[:, [n.lower() for n in names].index(sig.lower())]


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([f"{v:.9g}" if isinstance(v, float) else v for v in r])


def read_ng(name):
    with open(os.path.join(NG, name + ".csv"), newline="") as f:
        return list(csv.DictReader(f))


def ng_result(log, pattern):
    """Numbers of the first 'result:' line of an ngspice log that matches pattern."""
    with open(os.path.join(NG, log + ".log"), encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("result:") and re.search(pattern, line):
                return [float(x) for x in re.findall(r"(?<![\w.])[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?", line.split(":", 1)[1])]
    raise KeyError(pattern)


def ng_sweep_corners(stem, nodes, currents=(0.005, 0.030, 0.060, 0.360)):
    """(pad, junction, current, [node voltages]) at the corner points of the ngspice dc sweeps
    (<stem>475/500/520.csv, three junction blocks 0, 25, 50 C each, eight significant figures)."""
    out = []
    for pad, tag in ((4.75, "475"), (5.00, "500"), (5.20, "520")):
        with open(os.path.join(NG, f"{stem}{tag}.csv"), newline="") as f:
            r = list(csv.reader(f))
        head, rows = [h.lower() for h in r[0]], np.array([[float(x) for x in row] for row in r[1:]])
        idx = [head.index(f"v({n.lower()})") for n in nodes]
        n = len(rows) // 3
        for b, tj in enumerate((0, 25, 50)):
            blk = rows[b * n:(b + 1) * n]
            for i in currents:
                k = near(blk[:, 0], i)
                out.append((pad, tj, i, [blk[k, j] for j in idx]))
    return out


def near(x, v):
    return int(np.argmin(np.abs(np.asarray(x) - v)))


def cross(t, y, level, rising, after=0.0):
    """First time after 'after' at which y crosses level (linear interpolation)."""
    for k in range(1, len(t)):
        if t[k] <= after:
            continue
        a, b = y[k - 1] - level, y[k] - level
        if (rising and a < 0 <= b) or (not rising and a > 0 >= b):
            return t[k - 1] + (t[k] - t[k - 1]) * (-a) / (b - a)
    return float("nan")


# ------------------------------------------------------------------------------------------------ circuits
CMP = []       # rows: circuit, quantity, condition, unit, ltspice, ngspice


def add(circ, qty, cond, unit, lt, ng):
    CMP.append([circ, qty, cond, unit, float(lt), float(ng)])


def q1():
    log = read_log("q1_dc")
    st = steps_of(log)
    names, data = read_raw("q1_dc")
    runs = split_runs(names, data, len(st))
    rows = []
    for s, r in zip(st, runs):
        for k in range(len(r)):
            rows.append([s["v1"], s["temp"], col(names, r, "V2")[k], col(names, r, "V(vdda)")[k],
                         col(names, r, "V(vddb)")[k]])
    write_csv(os.path.join(OUT, "lt_q1_vdd.csv"), ["vpad_v", "tj_c", "i_a", "vdd_ds_v", "vdd_lib_v"], rows)
    arr = np.array(rows)
    for p, t, i, ng in ng_sweep_corners("q1_vdd_pad", ("vdda", "vddb")):
        sel = arr[(np.abs(arr[:, 0] - p) < 1e-9) & (np.abs(arr[:, 1] - t) < 1e-9)]
        k = near(sel[:, 2], i)
        cond = f"pad {p:.2f} V, {t:.0f} C, {i * 1e3:.0f} mA"
        add("q1", "VDD, 1N4001 fit", cond, "V", sel[k, 3], ng[0])
        add("q1", "VDD, 1N400x library", cond, "V", sel[k, 4], ng[1])
    # LTspice's own .meas at the corner currents, against the raw read above
    me = meas_of(log, "q1_dc")
    for s, a in zip(st, me["vdda_30m"]):
        sel = arr[(np.abs(arr[:, 0] - s["v1"]) < 1e-9) & (np.abs(arr[:, 1] - s["temp"]) < 1e-9)]
        assert abs(sel[near(sel[:, 2], 0.03), 3] - a) < 1e-9, "q1: .meas and .raw disagree"
    names, data = read_raw("q1_din")
    din = [[data[k, 0], data[k, 1]] for k in range(len(data))]
    write_csv(os.path.join(OUT, "lt_q1_din.csv"), ["v3v3_v", "din_high_v"], din)
    for g in read_ng("q1_din"):
        k = near(data[:, 0], float(g["v3v3_v"]))
        add("q1", "DATA high", f"rail {float(g['v3v3_v']):.3f} V", "V", data[k, 1], g["din_high_v"])


def q2():
    log = read_log("q2_tran")
    st = steps_of(log)
    me = meas_of(log, "q2_tran")
    names, data = read_raw("q2_tran")
    runs = split_runs(names, data, len(st))
    edges, wave = [], []
    for j, (s, r) in enumerate(zip(st, runs)):
        c, rail, sel = s["cin"] * 1e12, s["v1"], s["v2"]
        if sel == 0 and abs(rail - 3.3) < 1e-6 and round(c) in (15, 50, 150):
            t = col(names, r, "time")
            for k in range(len(t)):
                if t[k] <= 2.6e-6:
                    wave.append([round(c), t[k] * 1e9, col(names, r, "V(din)")[k], col(names, r, "V(src)")[k]])
        if sel == 1:
            g = {k2: me[k2][j] for k2 in me}
            tr = (g["t90r"] - g["t10r"]) * 1e9
            tf = (g["t10f"] - g["t90f"]) * 1e9
            drn, dfn = (g["trn"] - 100e-9) * 1e9, (g["tfn"] - 1600e-9) * 1e9
            drc, dfc = (g["trc"] - 100e-9) * 1e9, (g["tfc"] - 1600e-9) * 1e9
            edges.append([round(c), rail, tr, tf, drn, dfn, drn - dfn, drc, dfc, drc - dfc])
    edges.sort(key=lambda e: (-e[1], e[0]))
    hdr = ["c_pf", "rail_v", "tr_ns", "tf_ns", "dr_nom_ns", "df_nom_ns", "skew_nom_ns", "dr_cor_ns", "df_cor_ns",
           "skew_cor_ns"]
    write_csv(os.path.join(OUT, "lt_q2_edges.csv"), hdr, edges)
    write_csv(os.path.join(OUT, "lt_q2_wave.csv"), ["c_pf", "t_ns", "din_v", "src_v"], wave)
    for g in read_ng("q2_edges"):
        c, rail = float(g["c_pf"]), float(g["rail_v"])
        e = next(e for e in edges if e[0] == round(c) and abs(e[1] - rail) < 1e-6)
        cond = f"{c:.0f} pF, rail {rail:.3f} V"
        for k, h in enumerate(hdr[2:], 2):
            add("q2", h.replace("_ns", ""), cond, "ns", e[k], g[h])
    names, data = read_raw("q2_op")
    i_ma = -col(names, data, "I(V5)")[0] * 1e3
    u3 = col(names, data, "V(u3)")[0]
    ng = ng_result("q2_led_data_edge", "strip unpowered")
    add("q2", "clamp current, strip unpowered", "XIAO on USB, DATA high", "mA", i_ma, ng[0])
    add("q2", "DATA pin voltage, strip unpowered", "XIAO on USB, DATA high", "V", u3, ng[-1])
    write_csv(os.path.join(OUT, "lt_q2_clamp.csv"), ["i_ma", "vpin_v"], [[i_ma, u3]])


def q3():
    log = read_log("q3_dc")
    st = steps_of(log)
    names, data = read_raw("q3_dc")
    runs = split_runs(names, data, len(st))
    rows = []
    sig = ["V(pinA)", "V(vinA)", "V(pinB)", "V(vinB)", "V(pinC)", "V(vinC)"]
    for s, r in zip(st, runs):
        for k in range(len(r)):
            rows.append([s["v1"], s["temp"], col(names, r, "V2")[k]] + [col(names, r, x)[k] for x in sig])
    hdr = ["vpad_v", "tj_c", "i_a", "pin_a_v", "vin_a_v", "pin_b_v", "vin_b_v", "pin_c_v", "vin_c_v"]
    write_csv(os.path.join(OUT, "lt_q3_load.csv"), hdr, rows)
    arr = np.array(rows)
    for p, t, i, ng in ng_sweep_corners("q3_load_pad", ("pinA", "vinA", "pinB", "vinB", "pinC", "vinC"),
                                        currents=(0.10, 0.35)):
        sel = arr[(np.abs(arr[:, 0] - p) < 1e-9) & (np.abs(arr[:, 1] - t) < 1e-9)]
        k = near(sel[:, 2], i)
        cond = f"pad {p:.2f} V, {t:.0f} C, {i * 1e3:.0f} mA"
        for j, h in enumerate(hdr[3:], 3):
            add("q3", h.replace("_v", "").replace("_", " "), cond, "V", sel[k, j], ng[j - 3])
    me = meas_of(read_log("q3_pad"), "q3_pad")
    ng = ng_result("q3_xiao_supply", "pad voltage where")
    pads = [me["pad_a"][0], me["pad_b"][0], me["pad_c"][0]]
    for k, b in enumerate("abc"):
        add("q3", f"pad at zero margin, branch {b.upper()}", "350 mA, 0 C", "V", pads[k], ng[-3 + k])
    write_csv(os.path.join(OUT, "lt_q3_pad.csv"), ["branch", "pad_at_zero_margin_v"],
              [[b.upper(), pads[k]] for k, b in enumerate("abc")])
    log = read_log("q3_burst")
    st = steps_of(log)
    me = meas_of(log, "q3_burst")
    names, data = read_raw("q3_burst")
    runs = split_runs(names, data, len(st))
    rows = []
    for j, (s, r) in enumerate(zip(st, runs)):
        if s["v3"] == 1 and abs(s["v2"] - 0.10) < 1e-9:
            t = col(names, r, "time")
            for k in range(len(t)):
                rows.append([s["rs"], t[k] * 1e3, col(names, r, "V(pinB)")[k], col(names, r, "V(vinB)")[k],
                             col(names, r, "V(pinC)")[k], col(names, r, "V(vinC)")[k], col(names, r, "V(ictl)")[k]])
            tag = "0" if s["rs"] < 1e-3 else "0.3 Ohm"
            ngl = ng_result("q3_xiao_supply", "burst, branch C, source resistance " + ("0:" if tag == "0" else "0.3"))
            add("q3", "burst, lowest 5V pin, branch C", f"source resistance {tag}", "V", me["pinc_min"][j], ngl[-2])
            add("q3", "burst, lowest VIN, branch C", f"source resistance {tag}", "V", me["vinc_min"][j], ngl[-1])
    write_csv(os.path.join(OUT, "lt_q3_burst.csv"),
              ["rs_ohm", "t_ms", "pin_b_v", "vin_b_v", "pin_c_v", "vin_c_v", "load_a"], rows)


def q4():
    log = read_log("q4_tran")
    st = steps_of(log)
    me = meas_of(log, "q4_tran")
    names, data = read_raw("q4_tran")
    runs = split_runs(names, data, len(st))
    edges, wave = [], []
    for j, (s, r) in enumerate(zip(st, runs)):
        c = s["crx"] * 1e12
        g = {k: me[k][j] for k in me}
        tf, tr = (g["t10f"] - g["t90f"]) * 1e9, (g["t90r"] - g["t10r"]) * 1e9
        dfl, dri = (g["tvil"] - 1e-6) * 1e9, (g["tvih"] - 21e-6) * 1e9
        edges.append([round(c), tf, tr, dfl, dri, tr / 8680.6 * 100, tr / 2170.1 * 100])
        if round(c) in (7, 100, 500):
            t = col(names, r, "time")
            for k in range(len(t)):
                if t[k] <= 6e-6:
                    wave.append([round(c), t[k] * 1e9, col(names, r, "V(rx)")[k], col(names, r, "V(src)")[k]])
    hdr = ["c_pf", "tf_ns", "tr_ns", "dfall_vil_ns", "drise_vih_ns", "pct_bit_115200", "pct_bit_460800"]
    write_csv(os.path.join(OUT, "lt_q4_edges.csv"), hdr, edges)
    write_csv(os.path.join(OUT, "lt_q4_wave.csv"), ["c_pf", "t_ns", "rx_v", "src_v"], wave)
    for g in read_ng("q4_edges"):
        e = next(e for e in edges if e[0] == round(float(g["c_pf"])))
        for k, h in enumerate(hdr[1:5], 1):
            add("q4", h.replace("_ns", ""), f"{float(g['c_pf']):.0f} pF at the pin", "ns", e[k], g[h])
    log = read_log("q4_fine")                       # the same edges with a 0.02 ns step in place of 2 ns
    st = steps_of(log)
    me = meas_of(log, "q4_fine")
    fine = []
    for j, s in enumerate(st):
        g = {k: me[k][j] for k in me}
        fine.append([round(s["crx"] * 1e12), (g["t10f"] - g["t90f"]) * 1e9, (g["t90r"] - g["t10r"]) * 1e9,
                     (g["tvil"] - 1e-6) * 1e9, (g["tvih"] - 21e-6) * 1e9])
    write_csv(os.path.join(OUT, "lt_q4_fine.csv"), ["c_pf", "tf_ns", "tr_ns", "dfall_vil_ns", "drise_vih_ns"], fine)
    names, data = read_raw("q4_op")
    rows = []
    for k in range(len(data)):
        rows.append([data[k, 0], -col(names, data, "I(V2)")[k] * 1e3, col(names, data, "V(k3)")[k],
                     col(names, data, "V(k2)")[k], -col(names, data, "I(V3)")[k] * 1e3, col(names, data, "V(n3)")[k]])
    hdr = ["rload_ohm", "i_1k_ma", "vrail_1k_v", "vpin_1k_v", "i_none_ma", "vrail_none_v"]
    write_csv(os.path.join(OUT, "lt_q4_backfeed.csv"), hdr, rows)
    arr = np.array(rows)
    for g in read_ng("q4_backfeed"):
        k = near(arr[:, 0], float(g["rload_ohm"]))
        for j, h in enumerate(hdr[1:], 1):
            add("q4", h, f"rail load {float(g['rload_ohm']):g} Ohm", "mA" if h.endswith("ma") else "V", arr[k, j], g[h])


def q5():
    log = read_log("q5_dc")
    st = steps_of(log)
    names, data = read_raw("q5_dc")
    runs = split_runs(names, data, len(st))
    rows = []
    for s, r in zip(st, runs):
        for k in range(len(r)):
            rows.append([s["v1"], col(names, r, "V2")[k], col(names, r, "V(board)")[k], col(names, r, "V(cell)")[k]])
    write_csv(os.path.join(OUT, "lt_q5_load.csv"), ["voc_v", "i_a", "vboard_v", "vcell_v"], rows)
    log = read_log("q5_table")
    st = steps_of(log)
    names, data = read_raw("q5_table")
    runs = split_runs(names, data, len(st))
    tab = []
    for s, r in zip(st, runs):
        for k in range(len(r)):
            i = col(names, r, "V2")[k]
            v = {n: col(names, r, f"V({n})")[k] for n in ("oc", "cell", "t1", "x1", "x2", "board")}
            tab.append([s["v1"], i, v["board"], v["oc"] - v["board"], (v["oc"] - v["cell"]) * i,
                        (v["cell"] - v["t1"]) * i, (v["t1"] - v["x1"]) * i, (v["x1"] - v["x2"]) * i,
                        (v["x2"] - v["board"]) * i, (v["oc"] - v["board"]) * i])
    hdr = ["voc_v", "i_a", "vboard_v", "drop_v", "p_cell_w", "p_tabs_w", "p_leads_w", "p_xt30_w", "p_pigtail_w",
           "p_total_w"]
    write_csv(os.path.join(OUT, "lt_q5_table.csv"), hdr, tab)
    arr = np.array(tab)
    for g in read_ng("q5_table"):
        k = int(np.argmin(np.abs(arr[:, 0] - float(g["voc_v"])) + np.abs(arr[:, 1] - float(g["i_a"]))))
        cond = f"{float(g['voc_v']):.1f} V open circuit, {float(g['i_a']):g} A"
        for j, h in enumerate(hdr[2:], 2):
            add("q5", h.rsplit("_", 1)[0].replace("_", " "), cond, h.rsplit("_", 1)[1].upper(), arr[k, j], g[h])
    log = read_log("q5_thr")
    st = steps_of(log)
    me = meas_of(log, "q5_thr")
    thr = [[s["v2"], me["v330"][j], me["v315"][j]] for j, s in enumerate(st)]
    write_csv(os.path.join(OUT, "lt_q5_thresholds.csv"), ["i_a", "voc_at_3v30_v", "voc_at_3v15_v"], thr)
    for g in read_ng("q5_thresholds"):
        t = next(t for t in thr if abs(t[0] - float(g["i_a"])) < 1e-9)
        add("q5", "open circuit at 3.30 V on the board", f"{float(g['i_a']):g} A", "V", t[1], g["voc_at_3v30_v"])
        add("q5", "open circuit at 3.15 V on the board", f"{float(g['i_a']):g} A", "V", t[2], g["voc_at_3v15_v"])
    log = read_log("q5_step")
    st = steps_of(log)
    me = meas_of(log, "q5_step")
    names, data = read_raw("q5_step")
    runs = split_runs(names, data, len(st))
    rows = []
    for j, (s, r) in enumerate(zip(st, runs)):
        if s["v3"] != 1:
            continue
        t = col(names, r, "time")
        for k in range(len(t)):
            rows.append([s["v1"], t[k], col(names, r, "V(board)")[k], col(names, r, "V(istp)")[k]])
        if abs(s["v1"] - 3.7) < 1e-9:
            ng = ng_result("q5_battery_path", "step at 3.7 V")
            add("q5", "step: board before", "3.7 V open circuit", "V", me["vb_before"][j], ng[1])
            add("q5", "step: board at t = 0.102 s", "3.7 V open circuit", "V", me["vb_start"][j], ng[2])
            add("q5", "step: board at the end of 0.5 s", "3.7 V open circuit", "V", me["vb_end"][j], ng[4])
            w = read_ng("q5_step_oc37")
            tn = np.array([float(x["time"]) for x in w])
            vn = np.array([float(x["v(board)"]) for x in w])
            add("q5", "step: board under 3.15 V after the edge", "3.7 V open circuit", "ms",
                (me["t315"][j] - 0.1) * 1e3, (cross(tn, vn, 3.15, False) - 0.1) * 1e3)
    write_csv(os.path.join(OUT, "lt_q5_step.csv"), ["voc_v", "t_s", "vboard_v", "istp_a"], rows)


def ng_fine():
    """ngspice on a scratch copy of ../q4_uart_links.cir with the .control block replaced by the edge
    measurement at a 0.02 ns step for 2, 5 and 7 pF (the check of the q4 step size). Writes out/ng_q4_fine.csv."""
    import tempfile
    exe = os.environ.get("NGSPICE", "/opt/homebrew/bin/ngspice")
    with open(os.path.join(EL, "q4_uart_links.cir"), encoding="utf-8") as f:
        head = f.read().split(".control")[0]
    ctl = """.control
set noaskquit
option numdgt=10
foreach c 2p 5p 7p
  alter Crx = $c
  tran 0.01n 22u 0 0.02n
  meas tran t90f when v(rx)=2.97 fall=1
  meas tran t10f when v(rx)=0.33 fall=1
  meas tran t10r when v(rx)=0.33 rise=1
  meas tran t90r when v(rx)=2.97 rise=1
  meas tran tvil when v(rx)=0.825 fall=1
  meas tran tvih when v(rx)=2.475 rise=1
  let tf = (t10f - t90f) * 1e9
  let tr = (t90r - t10r) * 1e9
  let dfl = (tvil - 1u) * 1e9
  let dri = (tvih - 21u) * 1e9
  echo "fine: $c $&tf $&tr $&dfl $&dri"
end
.endc
.end
"""
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, "q4_fine_ng.cir")
        with open(deck, "w", encoding="utf-8") as f:
            f.write(head + ctl)
        r = subprocess.run([exe, "-b", deck], capture_output=True, text=True, timeout=600, cwd=tmp)
    rows = []
    for line in (r.stdout + r.stderr).splitlines():
        if line.startswith("fine: "):
            t = line.split()[1:]
            rows.append([round(num_spice(t[0]) * 1e12)] + [float(x) for x in t[1:]])
    if len(rows) != 3:
        sys.exit("ngspice fine-step check did not run:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    write_csv(os.path.join(OUT, "ng_q4_fine.csv"), ["c_pf", "tf_ns", "tr_ns", "dfall_vil_ns", "drise_vih_ns"], rows)


def ng_reltol():
    """ngspice on scratch copies of ../q3_xiao_supply.cir (operating point at pad 4.75 V, 350 mA, 0 C) and
    ../q1_led_supply.cir (pad 4.75 V, 50 C, 5 mA) with the default RELTOL (1e-3) and with RELTOL 1e-6. The DC
    differences between the programs, tens of uV, are ngspice stopping its Newton iteration at the default
    tolerance. Writes out/ng_q3_reltol.csv and out/ng_q1_reltol.csv."""
    import tempfile
    exe = os.environ.get("NGSPICE", "/opt/homebrew/bin/ngspice")
    with open(os.path.join(EL, "q3_xiao_supply.cir"), encoding="utf-8") as f:
        head = f.read().split(".control")[0]
    rows = []
    for tol in ("1e-3", "1e-6"):
        ctl = (".control\nset noaskquit\noption numdgt=12 reltol=" + tol + "\nset temp = 0\nop\n"
               "echo \"op: $&v(pinA) $&v(vinA) $&v(pinB) $&v(vinB) $&v(pinC) $&v(vinC)\"\n.endc\n.end\n")
        with tempfile.TemporaryDirectory() as tmp:
            deck = os.path.join(tmp, "q3_reltol.cir")
            with open(deck, "w", encoding="utf-8") as f:
                f.write(head + ctl)
            r = subprocess.run([exe, "-b", deck], capture_output=True, text=True, timeout=300, cwd=tmp)
        line = next((ln for ln in (r.stdout + r.stderr).splitlines() if ln.startswith("op: ")), None)
        if line is None:
            sys.exit("ngspice reltol check did not run:\n" + r.stdout[-2000:] + r.stderr[-2000:])
        rows.append([float(tol)] + [float(x) for x in line.split()[1:]])
    write_csv(os.path.join(OUT, "ng_q3_reltol.csv"),
              ["reltol", "pin_a_v", "vin_a_v", "pin_b_v", "vin_b_v", "pin_c_v", "vin_c_v"], rows)
    # sheet 1, at its largest difference: pad 4.75 V, 50 C, 5 mA
    with open(os.path.join(EL, "q1_led_supply.cir"), encoding="utf-8") as f:
        head = f.read().split(".control")[0]
    rows = []
    for tol in ("1e-3", "1e-6"):
        ctl = (".control\nset noaskquit\noption numdgt=12 reltol=" + tol + "\nalter Vpad = 4.75\n"
               "dc Vctl 0.005 0.006 0.001 temp 50 50 1\nprint v(vdda) v(vddb)\n.endc\n.end\n")
        with tempfile.TemporaryDirectory() as tmp:
            deck = os.path.join(tmp, "q1_reltol.cir")
            with open(deck, "w", encoding="utf-8") as f:
                f.write(head + ctl)
            r = subprocess.run([exe, "-b", deck], capture_output=True, text=True, timeout=300, cwd=tmp)
        line = next((ln for ln in (r.stdout + r.stderr).splitlines() if re.match(r"^0\s", ln)), None)
        if line is None:
            sys.exit("ngspice reltol check did not run:\n" + r.stdout[-2000:] + r.stderr[-2000:])
        rows.append([float(tol)] + [float(x) for x in line.split()[2:4]])
    write_csv(os.path.join(OUT, "ng_q1_reltol.csv"), ["reltol", "vdd_ds_v", "vdd_lib_v"], rows)


def num_spice(s):
    m = re.fullmatch(r"([-+0-9.eE]+)([pnumk]?)", s.strip().lower())
    return float(m.group(1)) * {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3}[m.group(2)]


# ------------------------------------------------------------------------------------------------- report
def report():
    rows = []
    for c, qty, cond, unit, lt, ng in CMP:
        d = lt - ng
        rel = abs(d) / abs(ng) * 100 if ng != 0 else float("nan")
        rows.append([c, qty, cond, unit, lt, ng, d, rel])
    write_csv(os.path.join(OUT, "compare.csv"),
              ["circuit", "quantity", "condition", "unit", "ltspice", "ngspice", "difference", "difference_pct"], rows)
    lines = []
    ver = read_log("q1_dc").splitlines()[0].strip()
    lines.append(f"{ver}; every compared number in out/compare.csv")
    for c in ("q1", "q2", "q3", "q4", "q5"):
        rc = [r for r in rows if r[0] == c]
        fin = [r for r in rc if not math.isnan(r[7])]
        worst = max(fin, key=lambda r: r[7])
        lines.append(f"{c}: {len(rc)} numbers, largest difference {worst[7]:.3g} % "
                     f"({worst[1]}, {worst[2]}: LTspice {worst[4]:.6g}, ngspice {worst[5]:.6g} {worst[3]})")
    with open(os.path.join(OUT, "lt_q4_fine.csv"), newline="") as f:
        lt = list(csv.DictReader(f))
    with open(os.path.join(OUT, "ng_q4_fine.csv"), newline="") as f:
        ng = list(csv.DictReader(f))
    for a, b in zip(lt, ng):
        lines.append(f"q4 at a 0.02 ns step, {a['c_pf']} pF, LTspice / ngspice: tf {float(a['tf_ns']):.3f} / "
                     f"{float(b['tf_ns']):.3f} ns, tr {float(a['tr_ns']):.3f} / {float(b['tr_ns']):.3f} ns, delay to VIL "
                     f"{float(a['dfall_vil_ns']):.3f} / {float(b['dfall_vil_ns']):.3f} ns")
    with open(os.path.join(OUT, "lt_q3_load.csv"), newline="") as f:
        lt3 = [r for r in csv.DictReader(f) if abs(float(r["vpad_v"]) - 4.75) < 1e-9 and float(r["tj_c"]) == 0
               and abs(float(r["i_a"]) - 0.35) < 1e-9][0]
    with open(os.path.join(OUT, "ng_q3_reltol.csv"), newline="") as f:
        for r in csv.DictReader(f):
            d = max(abs(float(lt3[k]) - float(r[k])) for k in r if k != "reltol")
            lines.append(f"q3 operating point (4.75 V, 350 mA, 0 C), ngspice RELTOL {float(r['reltol']):g}: "
                         f"largest difference from LTspice {d * 1e6:.1f} uV")
    with open(os.path.join(OUT, "lt_q1_vdd.csv"), newline="") as f:
        lt1 = [r for r in csv.DictReader(f) if abs(float(r["vpad_v"]) - 4.75) < 1e-9 and float(r["tj_c"]) == 50
               and abs(float(r["i_a"]) - 0.005) < 1e-9][0]
    with open(os.path.join(OUT, "ng_q1_reltol.csv"), newline="") as f:
        for r in csv.DictReader(f):
            d = max(abs(float(lt1[k]) - float(r[k])) for k in ("vdd_ds_v", "vdd_lib_v"))
            lines.append(f"q1 at 4.75 V, 50 C, 5 mA, ngspice RELTOL {float(r['reltol']):g}: "
                         f"largest difference from LTspice {d * 1e6:.1f} uV")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "summary.txt"), "w") as f:
        f.write(text)
    print(text, end="")


def check_logs():
    """Error, warning and failed-measurement lines of every log. Expected failures: in q5_step the board never
    falls through 3.30 V or 3.15 V without the step (V3 = 0), nor through 3.15 V at 4.1 V open circuit, and at
    3.4 V open circuit it starts under 3.30 V."""
    bad = []
    for name in DECKS:
        table = None
        for line in read_log(name).splitlines():
            m = re.match(r"^Measurement: (\w+)", line)
            if m:
                table = m.group(1).lower()
            elif not line.strip():
                table = None
            low = line.lower()
            if any(w in low for w in ("error", "syntax", "singular", "timestep too small", "fail", "unknown",
                                      "warning", "not found", "ignored")):
                if name == "q5_step" and table in ("t330", "t315"):
                    continue
                bad.append(f"{name}: {line.strip()}")
    return bad


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--no-run" not in sys.argv:
        for name in DECKS:
            with open(os.path.join(HERE, name + ".net"), "w") as f:
                f.write(deck_text(name))
            run_deck(name)
            print(f"{name}: run")
    for msg in check_logs():
        print("LOG", msg)
    q1()
    q2()
    q3()
    q4()
    q5()
    if "--no-run" not in sys.argv or not os.path.exists(os.path.join(OUT, "ng_q4_fine.csv")):
        ng_fine()
    if "--no-run" not in sys.argv or not os.path.exists(os.path.join(OUT, "ng_q3_reltol.csv")):
        ng_reltol()
    report()
    if "--keep-raw" not in sys.argv and "--no-run" not in sys.argv:
        shutil.rmtree(RAW, ignore_errors=True)


if __name__ == "__main__":
    main()
