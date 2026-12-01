#!/usr/bin/env python3
"""PURSUIT-1 onboard build, circuits 6 to 9: one KiCad 10 sheet per ngspice deck, A4, on one block grid.

Each sheet is the circuit of one ngspice deck in sim/electrical (q6_battery_fuse.cir to q9_i2c_bus.cir) as
simulated: the same elements, values, models and node names (every net carries the deck's node name as a global
label), drawn with KiCad's SPICE symbols. The deck's .param defaults, .model lines and coupling (K) cards sit on the
sheet as SPICE directives; on sheet 7 the 5 V rail comes in by .include, as in the decks (sheet 8 draws it). Values
are the ngspice ones: ngspice puts no series resistance in an inductor, so ltrser = 0 and each wire carries its full
resistance. Blocks are packed edge to edge with one gutter and fill the frame.

Writes in this folder
    qN_<name>.kicad_pro, qN_<name>.kicad_sch     A4 sheets 6 to 9
    onboard.kicad_wks                             drawing sheet of the set
    netlists/qN_<name>.cir                        kicad-cli sch export netlist --format spice
    erc/qN_<name>.rpt                             kicad-cli sch erc (a gate: any error or warning stops the run)
and in docs/record/fig
    sch_q6.pdf to sch_q9.pdf                      kicad-cli sch export pdf
    sch_q6.png to sch_q9.png                      the PDF at 200 dpi (pdftoppm)

Checks (the run stops on a failure): the layout checks of gen_circuits.py, every caption and wire inside its block;
ERC with no error or warning; the exported netlist equal to the ngspice deck element for element and node for node,
values evaluated with each side's .param defaults, behavioural expressions as text.

Usage:   python3 gen_onboard.py [qN_name ...]   needs kicad-cli 10 and pdftoppm
         python3 gen_onboard.py --no-cli        write the KiCad files and run the layout checks only
"""
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_circuits as g                                                       # noqa: E402
from gen_circuits import CAP, IND, RES, VDC, VPULSE, VPWL, Sheet, q, stock_symbol, sx, uidf  # noqa: E402

HERE, EL, FIG = g.HERE, g.EL, g.FIG
WKS = "onboard.kicad_wks"
IDC = "Simulation_SPICE:IDC"
BSRC = "Simulation_SPICE:BSOURCE"
SWITCH = "Simulation_SPICE:SWITCH"
G = 1.27
PAGE = (297.0, 210.0)                                  # A4
X0, Y0, X1, Y1 = 22.86, 22.86, 274.32, 186.69          # drawing area: the inner frame less one gutter
GUT = 2.54                                             # the gap between blocks
TW, TH = 63.5, 30.48                                   # title block, in the bottom right corner of the area
TS = 1.27                                              # references, values, net names, notes
HS = 1.524                                             # block headings
NS = 1.524                                             # directives and notes
TITLE = "(title block)"


def gq(v):
    """Snap to the 1.27 mm grid."""
    return round(round(v / G) * G, 4)


# ------------------------------------------------------------------------------------------- block grid
def grid(sh, rows):
    """Blocks in rows that fill the drawing area edge to edge: rows = [(height, [(name, width or None), ...])].
    One width per row may be None: it takes what is left. Returns {name: (x0, y0, x1, y1)}."""
    assert abs(sum(h for h, _ in rows) + GUT * (len(rows) - 1) - (Y1 - Y0)) < 1e-6, (sh.key, "row heights")
    rects = {}
    y = Y0
    for h, cells in rows:
        free = (X1 - X0) - GUT * (len(cells) - 1) - sum(w for _, w in cells if w)
        x = X0
        for name, w in cells:
            w = free if w is None else w
            r = (gq(x), gq(y), gq(x + w), gq(y + h))
            rects[name] = r
            if name != TITLE:
                sh.rects.append(r)
                sh.text(name, r[0] + 1.27, r[1] + 0.889, HS, bold=True)
            x += w + GUT
        assert abs(x - GUT - X1) < 1e-6, (sh.key, "row width", cells)
        y += h + GUT
    t = rects.get(TITLE)
    assert t and abs(t[2] - X1) < 1e-6 and abs(t[3] - Y1) < 1e-6 and abs(t[2] - t[0] - TW) < 1e-6 \
        and abs(t[3] - t[1] - TH) < 1e-6, (sh.key, "title block cell", t)
    return rects


def spread(a, b, count):
    """count points evenly from a to b on the grid, centred when the pitch is rounded down."""
    if count == 1:
        return [gq((a + b) / 2)]
    p = math.floor((b - a) / (count - 1) / G + 1e-9) * G
    s = gq(a + ((b - a) - p * (count - 1)) / 2)
    return [gq(s + i * p) for i in range(count)]


def text_block(sh, r, columns, sim=False):
    """Lines of text under a block heading; columns = [(x offset from the block's left, lines)]."""
    for dx, lines in columns:
        sh.text("\n".join(lines), gq(r[0] + dx), gq(r[1] + 4.445), NS, sim=sim)


# --------------------------------------------------------------------------------------------- parts
def raw(sh, ref, model, pins=None):
    """Make a placed part a raw SPICE element: '<ref> <nodes> <model>' in the netlist."""
    f = sh.parts[ref]["fields"]
    for k in ("Sim.Type", "Sim.Pins"):
        f.pop(k, None)
    f["Sim.Device"] = "SPICE"
    f["Sim.Params"] = f'type="{ref[0]}" model="{model}"'
    if pins:
        f["Sim.Pins"] = pins


def half(lib):
    return 3.81 if lib in (RES, CAP, IND) else 5.08


def vp(sh, ref, lib, x, ytop, value, cir, model=None, raw_model=None, pins=None, mirror=None, side="r"):
    """Vertical part with its top pin at (x, ytop), reference and value beside it. Returns (top, bottom) pins.
    model: the expression of a B source; raw_model: the card of a raw SPICE V, I or S source."""
    h = half(lib)
    yc = gq(ytop + h)
    fields = None
    if model is not None:
        fields = {"Sim.Device": "SPICE", "Sim.Params": f'type="B" model="{model}"'}
    sh.place(ref, lib, x, yc, mirror=mirror, value=value, fields=fields, cir=cir)
    if raw_model is not None:
        raw(sh, ref, raw_model, pins)
    d = {RES: 2.54, IND: 2.54, CAP: 3.175}.get(lib, 3.81)
    sgn, just = (1, "left") if side == "r" else (-1, "right")
    sh.show(ref, "Reference", x + sgn * d, yc - 1.016, just, TS)
    sh.show(ref, "Value", x + sgn * d, yc + 1.016, just, TS)
    return (gq(x), gq(ytop)), (gq(x), gq(ytop + 2 * h))


def hp(sh, ref, lib, xc, y, value, cir):
    """R, L or C lying on a horizontal wire, centred at xc. Returns (left, right) pins."""
    sh.place(ref, lib, xc, y, ang=90, value=value, cir=cir)
    sh.show(ref, "Reference", xc, y - 3.175, "center", TS)
    sh.show(ref, "Value", xc, y + 3.175, "center", TS)
    return (gq(xc - 3.81), y), (gq(xc + 3.81), y)


def hs(sh, ref, xc, y, value, cir):
    """Voltage source lying on a horizontal wire, + on the left. Returns (left, right) pins."""
    sh.place(ref, VDC, xc, y, ang=90, value=value, cir=cir)
    sh.show(ref, "Reference", xc, y - 4.064, "center", TS)
    sh.show(ref, "Value", xc, y + 4.064, "center", TS)
    return (gq(xc - 5.08), y), (gq(xc + 5.08), y)


def hd(sh, ref, xc, y, model, cir):
    """Schottky diode on a horizontal wire, anode on the left. Returns (anode, cathode) pins."""
    g.diode(sh, ref, xc, y, model, cir, schottky=True)
    sh.show(ref, "Reference", xc, y - 3.175, "center", TS)
    sh.show(ref, "Value", xc, y + 3.175, "center", TS)
    return (gq(xc - 3.81), y), (gq(xc + 3.81), y)


def tag(sh, net, x, y, rise=2.54, junction=True):
    """Net name on a short stub rising from a wire."""
    sh.wire((x, y), (x, y - rise))
    if junction:
        sh.junction(x, y)
    sh.label(net, x, y - rise, 0)


def rtag(sh, net, x, y, dx=1.27):
    """Net name on a short stub to the right of a vertical wire."""
    sh.wire((x, y), (x + dx, y))
    sh.junction(x, y)
    sh.label(net, x + dx, y, 0)


def P(ref, lib, value, cir, net=None, **kw):
    """One part of a stack: net is the node below it, kw goes to vp()."""
    return (ref, lib, value, cir, net, kw)


def stack(sh, x, ytop, ybot, items):
    """Parts in series from the point (x, ytop) to node 0 at (x, ybot), evenly spaced, each inner node named on a
    stub. Returns nothing; the parts' pins are in sh.parts."""
    lens = [2 * half(it[1]) for it in items]
    gap = math.floor((ybot - ytop - sum(lens)) / (len(items) + 1) / G + 1e-9) * G
    assert gap >= G, (sh.key, items[0][0], "stack too tight", ybot - ytop)
    prev = (gq(x), gq(ytop))
    y = ytop
    for (ref, lib, val, cir, net, kw) in items:
        y = gq(y + gap)
        t, b = vp(sh, ref, lib, x, y, val, cir, **kw)
        sh.wire(prev, t)
        if net:
            rtag(sh, net, x, gq(b[1] + round(gap / 2 / G) * G))
        prev = b
        y = b[1]
    sh.wire(prev, (x, gq(ybot)))
    sh.gnd(x, gq(ybot))


def rail(sh, y, xs, end_tag=None):
    """Horizontal wire through the columns xs with a junction at every inner tee; end_tag names it at its left end
    on a stub going left."""
    for a, b in zip(xs, xs[1:]):
        sh.wire((a, y), (b, y))
    for x in xs[1:-1]:
        sh.junction(x, y)
    if end_tag:
        sh.wire((xs[0], y), (gq(xs[0] - 2.54), y))
        sh.label(end_tag, gq(xs[0] - 2.54), y, 180)
        sh.junction(xs[0], y)


def stand(sh, ref, lib, x, ytop, ybot, value, cir, net, rise=2.54, **kw):
    """Source standing on node 0 at ybot, its net named on a stub above it."""
    stack(sh, x, ytop, ybot, [P(ref, lib, value, cir, **kw)])
    tag(sh, net, x, ytop, rise=rise, junction=False)
    return (x, ytop)


def series(sh, y, xs, items):
    """Parts in a row on one wire at height y, centred on xs; items (ref, kind, value, cir, net after); kind 'R', 'L',
    'C' or 'V'. The node between two parts is named on a stub in the gap. Returns (first left pin, last right pin)."""
    first = prev = prev_net = None
    for xc, (ref, kind, val, cir, net) in zip(xs, items):
        if kind == "V":
            a, b = hs(sh, ref, xc, y, val, cir)
        else:
            a, b = hp(sh, ref, {"R": RES, "L": IND, "C": CAP}[kind], xc, y, val, cir)
        if prev is not None:
            sh.wire(prev, a)
            if prev_net:
                tag(sh, prev_net, gq((prev[0] + a[0]) / 2), y)
        first = first or a
        prev, prev_net = b, net
    return first, prev


# --------------------------------------------------------------------------------------------- output
def write_wks():
    o = 4.54                                           # frame 2 + gutter 2.54, from the page-margin corner
    l = o + TW - 1.27                                  # text column
    mid = o + 22.86
    text = f"""(page_layout
  (setup (textsize 1.5 1.5) (linewidth 0.15) (textlinewidth 0.15)
    (left_margin 18.32) (right_margin 18.14) (top_margin 18.32) (bottom_margin 18.77))
  (rect (start 0 0 ltcorner) (end 0 0 rbcorner) (repeat 2) (incrx 2) (incry 2))
  (line (start 43.42 2 ltcorner) (end 43.42 0 ltcorner) (repeat 5) (incrx 43.42))
  (tbtext "1" (pos 21.71 1 ltcorner) (font (size 1.3 1.3)) (repeat 6) (incrx 43.42))
  (line (start 43.42 2 lbcorner) (end 43.42 0 lbcorner) (repeat 5) (incrx 43.42))
  (tbtext "1" (pos 21.71 1 lbcorner) (font (size 1.3 1.3)) (repeat 6) (incrx 43.42))
  (line (start 0 43.23 ltcorner) (end 2 43.23 ltcorner) (repeat 3) (incry 43.23))
  (tbtext "A" (pos 1 21.61 ltcorner) (font (size 1.3 1.3)) (justify center) (repeat 4) (incry 43.23))
  (line (start 0 43.23 rtcorner) (end 2 43.23 rtcorner) (repeat 3) (incry 43.23))
  (tbtext "A" (pos 1 21.61 rtcorner) (font (size 1.3 1.3)) (justify center) (repeat 4) (incry 43.23))
  (rect (comment "title block") (linewidth 0.2) (start {o + TW:.2f} {o + TH:.2f}) (end {o} {o}))
  (line (start {o + TW:.2f} {o + 20.32:.2f}) (end {o} {o + 20.32:.2f}))
  (line (start {o + TW:.2f} {o + 15.24:.2f}) (end {o} {o + 15.24:.2f}))
  (line (start {o + TW:.2f} {o + 10.16:.2f}) (end {o} {o + 10.16:.2f}))
  (line (start {o + TW:.2f} {o + 5.08:.2f}) (end {o} {o + 5.08:.2f}))
  (line (start {mid + 1.27:.2f} {o + 10.16:.2f}) (end {mid + 1.27:.2f} {o}))
  (tbtext "%T" (pos {l:.2f} {o + 25.4:.2f}) (font (size 2.4 2.4) bold) (justify left))
  (tbtext "PURSUIT-1" (pos {l:.2f} {o + 17.78:.2f}) (font (size 1.7 1.7) bold) (justify left))
  (tbtext "Drawn by %Y" (pos {l:.2f} {o + 12.7:.2f}) (font (size 1.5 1.5)) (justify left))
  (tbtext "Date %D" (pos {l:.2f} {o + 7.62:.2f}) (font (size 1.5 1.5)) (justify left))
  (tbtext "Rev %R" (pos {mid:.2f} {o + 7.62:.2f}) (font (size 1.5 1.5)) (justify left))
  (tbtext "Size %Z" (pos {l:.2f} {o + 2.54:.2f}) (font (size 1.5 1.5)) (justify left))
  (tbtext "Sheet %S of 9" (pos {mid:.2f} {o + 2.54:.2f}) (font (size 1.5 1.5)) (justify left))
)
"""
    g.write(os.path.join(HERE, WKS), text)


def write_project(sh):
    root = uidf(sh.key, "root")
    libsyms = [sx(stock_symbol(*lib_id.split(":"))) for lib_id in sh.lib_ids]
    body = [f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {q(root)}) '
            f'(paper "A4")',
            f"(title_block (title {q(sh.title)}) (date {q('2026-11-22')}) (rev {q('A')}) (company {q(g.COMPANY)}))",
            "(lib_symbols", *libsyms, ")"]
    body += sh.emit_rest() + sh.emit_parts(root, sh.key)
    body.append(f'(sheet_instances (path "/" (page "{sh.page}")))')
    body.append("(embedded_fonts no))")
    g.write(os.path.join(HERE, sh.key + ".kicad_sch"), "\n".join(body) + "\n")
    pro = ('{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 3\n  },\n'
           '  "erc": {\n    "rule_severities": {\n      "isolated_pin_label": "ignore"\n    }\n  },\n'
           '  "schematic": {\n    "page_layout_descr_file": "%s",\n    "legacy_lib_dir": "",\n'
           '    "legacy_lib_list": []\n  },\n'
           '  "sheets": [\n    [\n      "%s",\n      "Root"\n    ]\n  ],\n  "text_variables": {}\n}\n'
           % (sh.key, WKS, root))
    g.write(os.path.join(HERE, sh.key + ".kicad_pro"), pro)


def check_geometry(sh):
    """gen_circuits' checks with this sheet's drawing area, plus: every caption and wire inside one block."""
    bad = [b for b in g.check_geometry(sh) if "leaves the drawing area" not in b]
    t = (X1 - TW, Y1 - TH)
    def outside(x0, y0, x1, y1):
        return x0 < X0 - 1e-6 or x1 > X1 + 1e-6 or y0 < Y0 - 1e-6 or y1 > Y1 + 1e-6 or \
            (x1 > t[0] + 1e-6 and y1 > t[1] + 1e-6)
    def inside(x0, y0, x1, y1):
        return any(x0 >= r[0] - 1e-6 and x1 <= r[2] + 1e-6 and y0 >= r[1] - 1e-6 and y1 <= r[3] + 1e-6
                   for r in sh.rects)
    for r in sh.rects:
        if outside(*r):
            bad.append(f"outline {r} leaves the drawing area")
    for ref, x0, y0, x1, y1 in sh.bodies:
        if outside(x0, y0, x1, y1) or not inside(x0, y0, x1, y1):
            bad.append(f"symbol {ref} leaves its block")
    for a, b in sh.wires:
        box = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        if outside(*box) or not inside(*box):
            bad.append(f"wire {a}-{b} leaves its block")
    for la, x0, y0, x1, y1 in sh.boxes:
        if outside(x0, y0, x1, y1) or not inside(x0, y0, x1, y1):
            bad.append(f"caption '{la}' leaves its block ({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f})")
    return bad


# ----------------------------------------------------------------------------------------- netlist check
SUF = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def ev(expr, params):
    e = expr.strip()
    if e.startswith("{") and e.endswith("}"):
        e = e[1:-1]
    env = {"table": _table, "abs": abs, "min": min, "max": max, "sqrt": math.sqrt, "pow": pow}
    def num(m):
        return repr(float(m.group(1) + (m.group(2) or "")) * SUF.get((m.group(3) or "").lower(), 1.0))
    py = re.sub(r"(?<![\w.])(\d+\.?\d*|\.\d+)(e[-+]?\d+)?(meg|[tgkmunpf])?([a-z]*)(?![\w(])", num, e, flags=re.I)
    for name in set(re.findall(r"(?<![\w.])[A-Za-z_]\w*", py)) - set(env):
        env[name] = ev(params[name.lower()], params)
    return eval(py, {"__builtins__": {}}, env)


def _table(x, *p):
    xs, ys = p[0::2], p[1::2]
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[-1]


def cards(path, base, title=True):
    """Cards of a netlist up to .control, includes expanded (relative to base), continuations joined."""
    out = []
    lines = open(path, encoding="utf-8").read().splitlines()
    if title:
        lines = lines[1:]
    for raw_line in lines:
        s = raw_line.strip()
        if not s or s.startswith("*"):
            continue
        if s.lower().startswith(".control"):
            break
        m = re.match(r"(?i)\.include\s+(\S+)", s)
        if m:
            out += cards(os.path.join(base, m.group(1)), base, title=False)
            continue
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
            continue
        out.append(s)
    return out


def parse(cs):
    elems, params, models = {}, {}, {}
    for c in cs:
        lc = c.lower()
        if lc.startswith(".param"):
            for k, v in re.findall(r"(\w+)\s*=\s*(\{[^}]*\}|\S+)", c[6:]):
                params[k.lower()] = v
        elif lc.startswith(".model"):
            m = re.match(r"\.model\s+(\S+)\s+(.*)$", c, re.I)
            models[m.group(1).lower()] = re.sub(r"\s+", "", m.group(2)).lower()
        elif lc.startswith(".") or lc.startswith("title"):
            continue
        else:
            t = c.split()
            k = {"s": 4, "k": 2}.get(t[0][0].lower(), 2)
            elems[t[0].lower()] = ([x.lower() for x in t[1:1 + k]], " ".join(t[1 + k:]))
    return elems, params, models


def compare(sh, knet, deck):
    ke, kp, km = parse(cards(knet, HERE))
    de, dp, dm = parse(cards(deck, EL))
    taken = {r.lower() for r in sh.cirmap} | {v.lower() for v in sh.cirmap.values()}
    for name in set(ke) & set(de):                    # elements both sides take from the same .include file
        if name not in taken:
            sh.cirmap[name.upper()] = name
    inv = {v.lower(): r.lower() for r, v in sh.cirmap.items()}
    bad = []
    seen = set()
    for ref, cname in sh.cirmap.items():
        r, c = ref.lower(), cname.lower()
        if r not in ke:
            bad.append(f"{ref}: not in the KiCad netlist")
            continue
        if c not in de:
            bad.append(f"{ref}: {cname} not in the deck")
            continue
        seen.add(c)
        kn, kv = ke[r]
        dn, dv = de[c]
        if c[0] == "k":
            dn = [inv.get(x, "?" + x) for x in dn]
        if kn != dn and not (c[0] in "rcl" and kn[::-1] == dn):
            bad.append(f"{ref} ({cname}): nodes {kn} against {dn}")
        try:
            if c[0] in "bds":
                kvn = re.sub(r"\bI\((\w+)\)", lambda m: "I(" + sh.cirmap.get(m.group(1).upper(), m.group(1)) + ")",
                             kv, flags=re.I)
                ok = re.sub(r"\s+", "", kvn).lower() == re.sub(r"\s+", "", dv).lower()
            else:
                fk = re.match(r"(?i)^(?:dc\s+)?(pwl|pulse)?\s*\(?(.*?)\)?$", kv.strip())
                fd = re.match(r"(?i)^(?:dc\s+)?(pwl|pulse)?\s*\(?(.*?)\)?$", dv.strip())
                tk = [x for x in re.findall(r"\{[^}]*\}|[^\s,()]+", fk.group(2)) if x.lower() not in ("ac", "dc")]
                td = [x for x in re.findall(r"\{[^}]*\}|[^\s,()]+", fd.group(2)) if x.lower() not in ("ac", "dc")]
                ok = (fk.group(1) or "").lower() == (fd.group(1) or "").lower() and len(tk) == len(td) and all(
                    abs(ev(a, kp) - ev(b, dp)) <= 1e-12 * max(1.0, abs(ev(b, dp))) for a, b in zip(tk, td))
        except Exception as e:                                       # noqa: BLE001
            ok = False
            bad.append(f"{ref} ({cname}): {e}")
        if not ok:
            bad.append(f"{ref} ({cname}): value '{kv}' against '{dv}'")
    for c in de:
        if c not in seen:
            bad.append(f"{c}: in the deck but not on the sheet")
    for r in ke:
        if r.upper() not in {k.upper() for k in sh.cirmap}:
            bad.append(f"{r}: in the KiCad netlist but not mapped to the deck")
    # element values were compared as numbers above; every parameter the sheet itself uses (in a value or a
    # behavioural expression) must be defined on it and equal the deck's
    for e in ke.values():
        for name in set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)(?![\w(])", e[1])):
            nm = name.lower()
            if nm in dp and nm not in kp:
                bad.append(f"param {name}: used on the sheet, not defined there")
    for name in kp:
        if name in dp and abs(ev(kp[name], kp) - ev(dp[name], dp)) > 1e-12 * max(1.0, abs(ev(dp[name], dp))):
            bad.append(f"param {name}: {kp[name]} against {dp[name]}")
    for name, body in dm.items():
        if km.get(name) != body:
            bad.append(f"model {name}: differs or missing")
    return bad


# ------------------------------------------------------------------------------------------------- run
def run_cli(sh, deck):
    sch = os.path.join(HERE, sh.key + ".kicad_sch")
    tag_name = "sch_" + sh.key.split("_")[0]
    g.cli("sch", "upgrade", "--force", sch)
    print(g.cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o",
                os.path.join(HERE, "erc", sh.key + ".rpt"), sch).splitlines()[0])
    net = os.path.join(HERE, "netlists", sh.key + ".cir")
    g.cli("sch", "export", "netlist", "--format", "spice", "-o", net, sch)
    wks = ("--drawing-sheet", os.path.join(HERE, WKS))
    look = ("--theme", "KiCad Default", "--no-background-color")
    pdf = os.path.join(FIG, tag_name + ".pdf")
    g.cli("sch", "export", "pdf", *wks, *look, "-o", pdf, sch)
    subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile", pdf, os.path.join(FIG, tag_name)], check=True)
    for junk in (sh.key + ".kicad_prl", "fp-info-cache"):
        if os.path.exists(os.path.join(HERE, junk)):
            os.remove(os.path.join(HERE, junk))
    return compare(sh, net, os.path.join(EL, deck))


# ----------------------------------------------------------------------------------------------- sheets
def battery(sh, r, rfuse, lld):
    """Sheets 6 and 7: the cell to the pads, one row. Returns nothing; the pad end is labelled."""
    x0, y0, x1, y1 = r
    y = gq(y0 + (y1 - y0) / 2 - 3.81)
    xv = gq(x0 + 5.08)
    first = gq(xv + 15.24)
    p = math.floor((x1 - 16.51 - first) / 10 / G + 1e-9) * G
    xs = [gq(first + i * p) for i in range(11)]
    vt, vb = vp(sh, "V1", VDC, xv, y, "{voc}", "Voc")
    sh.gnd(*vb)
    a, end = series(sh, y, xs, [
        ("R1", "R", "8m", "R0", "c1n"), ("R2", "R", "9m", "R1", "cell"), ("R3", "R", "1.371m", "Rtab", "t1"),
        ("R4", "R", rfuse, "Rfuse", "f1"), ("V2", "V", "0", "Vilead", "f2"), ("L1", "L", lld, "Lld", "l1"),
        ("R5", "R", "2.933m", "Rld", "x1"), ("R6", "R", "2.4m", "Rxt", "x2"), ("L2", "L", "5n", "Lxt", "x3"),
        ("R7", "R", "2.933m", "Rpg", "p1"), ("L3", "L", "40n", "Lpg", None)])
    sh.wire(vt, a)
    tag(sh, "oc", gq((vt[0] + a[0]) / 2), y)
    xe = gq(x1 - 8.89)
    sh.wire(end, (xe, y))
    sh.label("pad", xe, y, 0)
    pr = sh.parts["R2"]["pins"]                         # C1 across R2: the cell's slow part
    yc = gq(y + 10.16)
    cl, cr = hp(sh, "C1", CAP, xs[1], yc, "22.2", "C1")
    sh.wire(pr["1"], cl)
    sh.wire(pr["2"], cr)
    sh.junction(*pr["1"])
    sh.junction(*pr["2"])


def ladder(sh, r, cols, xs=None):
    """Branches hanging from the pad rail along the top of block r to one ground row."""
    x0, y0, x1, y1 = r
    ybus, ygnd = gq(y0 + 7.62), gq(y1 - 3.81)
    xs = xs or spread(x0 + 12.7, x1 - 13.97, len(cols))
    for x, items in zip(xs, cols):
        stack(sh, x, ybus, ygnd, items)
    rail(sh, ybus, xs, end_tag="pad")
    return xs, ybus, ygnd


BHOV = "I = hsel*(phov/max(V(vsl), 1.0)*(1 - V(wb)) + ibst*V(wb))"
BI2T = "I = I(V2)*I(V2)*V(shc)"


def build_q6():
    sh = Sheet("q6_battery_fuse", "BATTERY PATH AND FUSE", 6, [])
    b = grid(sh, [(31.75, [("BATTERY PATH", None)]),
                  (62.23, [("PAD LOADS", 198.12), ("BURST AND SHORT", None)]),
                  (31.75, [("SHORT I2T", 127.0), ("SPICE", None)]),
                  (TH, [("NOTES", None), (TITLE, TW)])])
    battery(sh, b["BATTERY PATH"], "{rfuse}", "115n")
    xs, ybus, ygnd = ladder(sh, b["PAD LOADS"], [
        [P("R8", RES, "3m", "Rbrd", "b1"), P("L4", IND, "1n", "Lbrd", "b2"), P("C2", CAP, "20u", "Cbrd")],
        [P("V3", VDC, "0", "Vibk", "k0"), P("L5", IND, "{lbk}", "Lbk", "k1"), P("R9", RES, "94m", "Rbk", "k2"),
         P("C3", CAP, "470u", "Cbk")],
        [P("I1", IDC, "{iload}", "Iload")],
        [P("R10", RES, "1k", "Rlp", "vsl"), P("C4", CAP, "100u", "Clp")],
        [P("B1", BSRC, "Bhov", "Bhov", model=BHOV)],
        [P("S1", SWITCH, "SWSHORT", "Ssh", "sh", raw_model="SWSHORT", pins="1=1 2=2 3=3 4=4"),
         P("R11", RES, "{rsh}", "Rsh")]])
    s = sh.parts["S1"]["pins"]
    sh.wire(s["3"], (gq(s["3"][0] - 2.54), s["3"][1]))
    sh.label("shc", gq(s["3"][0] - 2.54), s["3"][1], 180)
    sh.gnd(*s["4"])
    # burst window and short timing, on the pad block's ground row
    x0, y0, x1, y1 = b["BURST AND SHORT"]
    xa = gq(x0 + 19.05)
    y1t, y1b, y2t, y2b = gq(y0 + 10.16), gq(y0 + 29.21), gq(y0 + 38.1), gq(y1 - 3.81)
    stand(sh, "V4", VPWL, xa, y1t, y1b, "PWL", "Vwb", "wb", raw_model="PWL(0 0 0.1 0 0.101 {bsel} 0.6 {bsel} 0.601 0)")
    stand(sh, "V5", VPULSE, xa, y2t, y2b, "PULSE", "Vshc", "shc", raw_model="PULSE(0 1 {tsh} 1u 1u 10 20)")
    sh.wire((xa, y2t), (gq(xa - 6.35), y2t))
    sh.junction(xa, y2t)
    sh.place("#FLG02", "power:PWR_FLAG", gq(xa - 6.35), y2t, value="PWR_FLAG")   # the switch control is an input
    # integral of i^2 in the lead while shorted
    x0, y0, x1, y1 = b["SHORT I2T"]
    yt, yb = gq(y0 + 10.16), gq(y1 - 3.81)
    xa, xb, xc, xf = spread(x0 + 10.16, x1 - 12.7, 4)
    stack(sh, xa, yt, yb, [P("B2", BSRC, "Bi2t", "Bi2t", model=BI2T, mirror="x")])
    stack(sh, xb, yt, yb, [P("C5", CAP, "1", "Ci2t")])
    stack(sh, xc, yt, yb, [P("R12", RES, "1e15", "Ri2t")])
    rail(sh, yt, [xa, xb, xc])
    tag(sh, "i2t", gq((xa + xb) / 2), yt)
    sh.pwr_flag(xf, yb)
    text_block(sh, b["SPICE"], [(1.27, [
        ".param ltrser=0 lbk=18n voc=3.70 rfuse=2.5m",
        ".param iload=0 phov=32.2 hsel=0 ibst=24",
        ".param bsel=0 rsh=1e9 tsh=1m",
        ".model SWSHORT SW(Ron=1u Roff=1e12 Vt=0.5 Vh=0.1)"])], sim=True)
    text_block(sh, b["NOTES"], [(1.27, [
        "Cell 8 mOhm at once, 17 mOhm DC (spec); 0.2 s (est)",
        "Tabs 1.371, lead 2.933, pigtail 2.933 mOhm (calc)",
        "Fuse 2.5 mOhm (est); XT30 pair 2.4 mOhm (spec)",
        "Loop 160 nH: L1 115, L2 5 (est), L3 40 (calc)",
        "Board 3 mOhm, 1 nH, 20 uF (est)",
        "470 uF: 94 mOhm (spec), 18 nH (est)",
        "Hover 32.2 W (sim), burst 24 A (est)"]),
        (92.71, [
        "Bhov  I = hsel*(phov/max(V(vsl), 1.0)*(1 - V(wb))",
        "        + ibst*V(wb))",
        "Bi2t  I = I(V2)*I(V2)*V(shc)",
        "V4    PWL(0 0 0.1 0 0.101 {bsel} 0.6 {bsel} 0.601 0)",
        "V5    PULSE(0 1 {tsh} 1u 1u 10 20)"])])
    return sh


ESC = ("I = V(iav)*(1 - min(1, time/tsoft)) + min(1, time/tsoft)*V(iav)/(4*V(dty))*( 0.5*(1 + tanh((V(dty) - "
       "V(sw0))/wsw)) + 0.5*(1 + tanh((V(dty) - V(sw1))/wsw)) + 0.5*(1 + tanh((V(dty) - V(sw2))/wsw)) + 0.5*(1 + "
       "tanh((V(dty) - V(sw3))/wsw)) )")
TRI = ["V = 1 - abs(2*(time*fpwm - floor(time*fpwm)) - 1)",
       "V = 1 - abs(2*(time*fpwm*fk1 - stg/4 - floor(time*fpwm*fk1 - stg/4)) - 1)",
       "V = 1 - abs(2*(time*fpwm*fk2 - stg/2 - floor(time*fpwm*fk2 - stg/2)) - 1)",
       "V = 1 - abs(2*(time*fpwm*fk3 - 3*stg/4 - floor(time*fpwm*fk3 - 3*stg/4)) - 1)"]


def build_q7():
    sh = Sheet("q7_bulk_cap", "BULK CAPACITOR", 7, [])
    b = grid(sh, [(31.75, [("BATTERY PATH", None)]),
                  (62.23, [("PAD LOADS", 124.46), ("ESC INPUTS", 50.8), ("CARRIERS", None)]),
                  (31.75, [("RAIL LOADS", 66.04), ("SPICE", None)]),
                  (TH, [("NOTES", None), (TITLE, TW)])])
    battery(sh, b["BATTERY PATH"], "2.5m", "{lld}")
    ladder(sh, b["PAD LOADS"], [
        [P("R8", RES, "3m", "Rbrd", "b1"), P("L4", IND, "1n", "Lbrd", "b2"), P("C2", CAP, "{cbrd}", "Cbrd")],
        [P("V3", VDC, "0", "Vibk", "k0"), P("L5", IND, "{lbk}", "Lbk", "k1"), P("R9", RES, "{rbk}", "Rbk", "k2"),
         P("C3", CAP, "{cbk}", "Cbk")],
        [P("B1", BSRC, "Besc", "Besc", model=ESC)],
        [P("I1", IDC, "DC 0 AC 1", "Iac", raw_model="DC 0 AC 1")]])
    pwl = ("PWL(0 {dh} {tstep} {dh} {tstep+tramp} {db} {tstep+tlen} {db} {tstep+tlen+tramp} {dh})",
           "PWL(0 {ih} {tstep} {ih} {tstep+tramp} {ib} {tstep+tlen} {ib} {tstep+tlen+tramp} {ih})")
    x0, y0, x1, y1 = b["ESC INPUTS"]
    xa = gq(x0 + 19.05)
    y1t, y1b, y2t, y2b = gq(y0 + 10.16), gq(y0 + 29.21), gq(y0 + 38.1), gq(y1 - 3.81)
    stand(sh, "V4", VPWL, xa, y1t, y1b, "PWL", "Vdty", "dty", raw_model=pwl[0])
    stand(sh, "V5", VPWL, xa, y2t, y2b, "PWL", "Viav", "iav", raw_model=pwl[1])
    sh.pwr_flag(gq(x1 - 6.35), y2b)
    x0, y0, x1, y1 = b["CARRIERS"]
    xs = spread(x0 + 10.16, x1 - 19.05, 2)
    for i, (x, yt, yb) in enumerate(((xs[0], y1t, y1b), (xs[1], y1t, y1b), (xs[0], y2t, y2b), (xs[1], y2t, y2b))):
        stand(sh, f"B{i + 2}", BSRC, x, yt, yb, f"Btri{i}", f"Btri{i}", f"sw{i}", model=TRI[i])
    x0, y0, x1, y1 = b["RAIL LOADS"]
    yt, yb = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 8.89, x1 - 15.24, 2)
    stand(sh, "V6", VDC, xs[0], yt, yb, "0.23", "Vi33", "i33n")
    stand(sh, "V7", VDC, xs[1], yt, yb, "1.6", "Vpm", "pmn")
    text_block(sh, b["SPICE"], [(1.27, [
        ".param ltrser=0 lbk=18n voc=3.5843 rfuse=2.5m lld=115n",
        ".param cbrd=20u cbk=470u rbk=0.094",
        ".param fpwm=96k stg=0 fk1=1 fk2=1 fk3=1",
        ".param dh=0.45 db=0.70 ih=8.44 ib=24",
        ".param tstep=2m tramp=1m tlen=20m",
        ".param tedge=30n tsoft=100u wsw={tedge*fpwm/1.1}",
        ".param vref=5.00 fc5=20k dsel=0 t33=0",
        ".include ../net/models.inc",
        ".include ../net/rail_5v.inc"])], sim=True)
    text_block(sh, b["NOTES"], [(1.27, [
        "Loop 160 nH: L1 115, L2 5 (est), L3 40 (calc)",
        "Board 3 mOhm, 1 nH, 20 uF (est)",
        "470 uF: 94 mOhm (spec), 18 nH (est)",
        "PWM 96 kHz (est for the 4IN1)",
        "Hover duty 0.45 (est), 8.44 A (calc)",
        "Burst duty 0.70, 24 A (est)",
        "V6 XIAO 3.3 V load, A; V7 MaixCAM, W (est)"]),
        (92.71, [
        "Besc  I = V(iav)*(1 - s) + s*V(iav)/(4*V(dty))*S",
        "      s = min(1, time/tsoft)",
        "      S = sum 0.5*(1 + tanh((V(dty) - V(swN))/wsw))",
        "BtriN V = 1 - abs(2*(u - floor(u)) - 1)",
        "      u = time*fpwm*fkN - N*stg/4, fk0 = 1",
        "V4    PWL duty dh to db, back at tstep + tlen",
        "V5    PWL current ih to ib, same timing"])])
    return sh


def options(sh, x0, y, y2, refs, cirs, nets):
    """From a v5 label at (x0, y): the 100 mm lead, then two series-diode options in rows y and y2, each picked by its
    {rsl} / {rsm} resistor (dsel) and held by a 1 TOhm bleeder, joined on the output node. refs, cirs: lead, select l,
    select m, bleeder l, bleeder m, diode l, diode m; nets: lead end, anode l, anode m, output. Returns the output x."""
    rw, rl, rm, gl, gm, dl, dm = refs
    cw, cl, cm, cgl, cgm, cdl, cdm = cirs
    na, nal, nam, nout = nets
    sh.label("v5", x0, y, 180)
    a, b = hp(sh, rw, RES, gq(x0 + 3.81), y, "42.6m", cw)
    xa = gq(x0 + 15.24)
    sh.wire(b, (xa, y))
    tag(sh, na, xa, y)
    xg, xd = gq(xa + 19.05), gq(xa + 34.29)
    xo = gq(xd + 11.43)
    for r_, cr, g_, cg, d, cd, yy, val, model, net in ((rl, cl, gl, cgl, dl, cdl, y, "{rsl}", "D1N5817_LIB", nal),
                                                       (rm, cm, gm, cgm, dm, cdm, y2, "{rsm}", "D1N5817_MAX", nam)):
        ra, rb = hp(sh, r_, RES, gq(xa + 8.89), yy, val, cr)
        sh.wire((xa, yy), ra)
        gt, gb = vp(sh, g_, RES, xg, yy, "1e12", cg)
        sh.gnd(*gb)
        da, dk = hd(sh, d, xd, yy, model, cd)
        sh.wire(rb, gt)
        sh.wire(gt, da)
        tag(sh, net, gt[0], yy)
        if yy == y:
            sh.wire(dk, (xo, y))
        else:
            sh.wire(dk, (xo, y2), (xo, y))
    sh.wire((xa, y), (xa, y2))
    return xo


def build_q8():
    sh = Sheet("q8_rail_5v", "5 V RAIL", 8, [])
    b = grid(sh, [(36.83, [("REGULATOR", 119.38), ("REGULATOR LOOP", None)]),
                  (50.8, [("XIAO FEED", 135.89), ("MAIXCAM FEED", None)]),
                  (38.1, [("FLOW SENSOR", 52.07), ("XIAO 3.3 V", 60.96), ("LOAD STEPS", 43.18), ("SPICE", None)]),
                  (TH, [("NOTES", None), (TITLE, TW)])])
    # ---- pads, regulator input, 5 V output
    x0, y0, x1, y1 = b["REGULATOR"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 8.89, x1 - 15.24, 5)
    stack(sh, xs[0], yr, yg, [P("V1", VDC, "{vpad}", "Vpad")])
    stack(sh, xs[1], yr, yg, [P("B1", BSRC, "Bbin", "Bbin", model="I = V(icf)*0.5*(1 + tanh((V(pad) - vuvlo)/0.02))")])
    rail(sh, yr, xs[:2])
    tag(sh, "pad", gq((xs[0] + xs[1]) / 2), yr)
    stack(sh, xs[2], yr, yg, [P("B2", BSRC, "Bbout", "Bbout", mirror="x",
                                model="I = eta*V(pad)*V(icf)*0.5*(1 + tanh((V(pad) - vuvlo)/0.02))/max(V(v5), 0.5)")])
    stack(sh, xs[3], yr, yg, [P("C1", CAP, "22u", "Cout5", "c5"), P("R1", RES, "5m", "Rc5")])
    stack(sh, xs[4], yr, yg, [P("B3", BSRC, "Bfc", "Bfc", model="I = ifc*min(1, V(v5)/4)")])
    rail(sh, yr, xs[2:])
    tag(sh, "v5", gq((xs[2] + xs[3]) / 2), yr)
    # ---- control loop
    x0, y0, x1, y1 = b["REGULATOR LOOP"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 7.62, x1 - 15.24, 6)
    stack(sh, xs[0], yr, yg, [P("B4", BSRC, "Bint", "Bint", mirror="x", model="I = ki*(vref - V(v5))")])
    stack(sh, xs[1], yr, yg, [P("C2", CAP, "1", "Cint")])
    stack(sh, xs[2], yr, yg, [P("R2", RES, "1", "Rint")])
    rail(sh, yr, xs[:3])
    tag(sh, "xi", gq((xs[0] + xs[1]) / 2), yr)
    stand(sh, "B5", BSRC, xs[3], yr, yg, "Bxc", "Bxc", "xc", model="V = kp*(vref - V(v5)) + V(xi)")
    stack(sh, xs[4], yr, yg, [P("B6", BSRC, "Bic", "Bic",
                                model="V = V(xc)/pow(1 + pow(V(xc)*V(xc)/(ilim*ilim), 4), 0.125)")])
    stack(sh, xs[5], yr, yg, [P("C3", CAP, "{tauc}", "Cic")])
    xm = gq((xs[4] + xs[5]) / 2)
    ra, rb = hp(sh, "R3", RES, xm, yr, "1", "Ric")
    sh.wire((xs[4], yr), ra)
    sh.wire(rb, (xs[5], yr))
    tag(sh, "ic", gq((xs[4] + ra[0]) / 2), yr)
    tag(sh, "icf", gq((rb[0] + xs[5]) / 2), yr)
    # ---- XIAO feed
    x0, y0, x1, y1 = b["XIAO FEED"]
    y, y2 = gq(y0 + 14.0), gq(y0 + 36.83)
    xo = options(sh, gq(x0 + 10.16), y, y2, ("R5", "R6", "R7", "R15", "R16", "D1", "D2"),
                 ("Rwx", "Rxl", "Rxm", "Rxlg", "Rxmg", "Dxl", "Dxm"), ("xa", "xal", "xam", "xpin"))
    xc5 = gq(xo + 7.62)
    sh.wire((xo, y), (xc5, y))
    tag(sh, "xpin", xo, y)
    t, b5 = vp(sh, "C5", CAP, xc5, y, "1u", "C10x")
    sh.gnd(*b5)
    xd3 = gq(xc5 + 16.51)
    da, dk = hd(sh, "D3", xd3, y, "DLMBR4010_MAX", "D2x")
    sh.wire(t, da)
    sh.junction(*t)
    xc6 = gq(dk[0] + 8.89)
    t6, b6 = vp(sh, "C6", CAP, xc6, y, "6.9u", "Cinx")
    sh.gnd(*b6)
    xb8 = gq(xc6 + 12.7)
    t8, b8 = vp(sh, "B8", BSRC, xb8, y, "Bx", "Bx", model="I = V(i33n)*min(1, V(xvin)/3)")
    sh.gnd(*b8)
    sh.wire(dk, t6)
    sh.wire(t6, t8)
    tag(sh, "xvin", t6[0], y)
    # ---- MaixCAM feed
    x0, y0, x1, y1 = b["MAIXCAM FEED"]
    y, y2 = gq(y0 + 14.0), gq(y0 + 36.83)
    xo = options(sh, gq(x0 + 10.16), y, y2, ("R11", "R12", "R13", "R17", "R18", "D4", "D5"),
                 ("Rwm", "Rml", "Rmm", "Rmlg", "Rmmg", "Dml", "Dmm"), ("ma", "mal", "mam", "mx"))
    xc7 = gq(xo + 8.89)
    t7, b7 = vp(sh, "C7", CAP, xc7, y, "10u", "Cmx")
    sh.gnd(*b7)
    sh.wire((xo, y), t7)
    tag(sh, "mx", xo, y)
    xb11 = gq(xc7 + 12.7)
    t11, b11 = vp(sh, "B11", BSRC, xb11, y, "Bmx", "Bmx", model="I = V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)")
    sh.gnd(*b11)
    sh.wire(t7, t11)
    sh.junction(*t7)
    # ---- flow sensor
    x0, y0, x1, y1 = b["FLOW SENSOR"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xl = gq(x0 + 10.16)
    sh.label("v5", xl, yr, 180)
    a, c = hp(sh, "R4", RES, gq(xl + 3.81), yr, "42.6m", "Rwfl")
    xc4 = gq(c[0] + 7.62)
    xb7 = gq(xc4 + 12.7)
    stack(sh, xc4, yr, yg, [P("C4", CAP, "1u", "Cfl")])
    stack(sh, xb7, yr, yg, [P("B7", BSRC, "Bfl", "Bfl", model="I = iflow*min(1, V(fl)/4)")])
    sh.wire(c, (xc4, yr))
    sh.wire((xc4, yr), (xb7, yr))
    tag(sh, "fl", xc4, yr)
    # ---- XIAO 3.3 V and the range module's supply
    x0, y0, x1, y1 = b["XIAO 3.3 V"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 7.62, x1 - 13.97, 4)
    stack(sh, xs[0], yr, yg, [P("B9", BSRC, "Bv33", "Bv33", model="V = min(3.3*(1 + t33), V(xvin) - V(i33n)*0.36)")])
    stack(sh, xs[1], yr, yg, [P("R9", RES, "1e6", "Rv33")])
    rail(sh, yr, xs[:2])
    tag(sh, "v33", gq((xs[0] + xs[1]) / 2), yr)
    stack(sh, xs[2], yr, yg, [P("B10", BSRC, "Btof", "Btof", model="V = V(v33) - itof*rwt")])
    stack(sh, xs[3], yr, yg, [P("R10", RES, "1e6", "Rtof")])
    rail(sh, yr, xs[2:])
    tag(sh, "tof", gq((xs[2] + xs[3]) / 2), yr)
    # ---- load commands
    x0, y0, x1, y1 = b["LOAD STEPS"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 7.62, x1 - 17.78, 2)
    stand(sh, "V2", VPULSE, xs[0], yr, yg, "PULSE", "Vi33", "i33n", raw_model="PULSE({i33a} {i33b} 1m 10u 10u 2m 100)")
    stand(sh, "V3", VPULSE, xs[1], yr, yg, "PULSE", "Vpm", "pmn", raw_model="PULSE({pma} {pmb} 6m 10u 10u 5m 100)")
    sh.pwr_flag(gq(x1 - 5.08), yg)
    text_block(sh, b["SPICE"], [(1.27, [
        ".param vpad=3.30 vref=5.00 fc5=20k dsel=0 t33=0",
        ".param i33a=0.195 i33b=0.195 pma=1.6 pmb=1.6",
        ".param eta=0.88 cout5=22u esr5=5m tauc=1.6u",
        ".param ilim=4 vuvlo=2.5 vinn=3.3",
        ".param kp={6.2832*fc5*cout5*vref/(eta*vinn)}",
        ".param ki={kp*6.2832*fc5*0.577}",
        ".param ifc=0.15 iflow=0.04 rw28=42.6m rwt=42.6m itof=0.095",
        ".param rsl={1u + dsel*1e6} rsm={1u + (1 - dsel)*1e6}",
        ".include ../net/models.inc",
        ".nodeset V(v5)=5 V(xpin)=4.6 V(xvin)=4.2 V(mx)=4.6",
        "+ V(xi)=1.3 V(xc)=1.3 V(ic)=1.3 V(icf)=1.3"])], sim=True)
    text_block(sh, b["NOTES"], [(1.27, [
        "Bbin  I = V(icf)*g, g = 0.5*(1 + tanh((V(pad) - vuvlo)/0.02))",
        "Bbout I = eta*V(pad)*V(icf)*g/max(V(v5), 0.5)",
        "Bfc   I = ifc*min(1, V(v5)/4)",
        "Bint  I = ki*(vref - V(v5))",
        "Bxc   V = kp*(vref - V(v5)) + V(xi)",
        "Bic   V = V(xc)/pow(1 + pow(V(xc)*V(xc)/(ilim*ilim), 4), 0.125)",
        "Bfl   I = iflow*min(1, V(fl)/4)",
        "Bx    I = V(i33n)*min(1, V(xvin)/3)",
        "Bv33  V = min(3.3*(1 + t33), V(xvin) - V(i33n)*0.36)"]),
        (92.71, [
        "Btof  V = V(v33) - itof*rwt",
        "Bmx   I = V(pmn)/max(V(mx), 2.5)*min(1, V(mx)/2.5)",
        "V2    PULSE({i33a} {i33b} 1m 10u 10u 2m 100)",
        "V3    PULSE({pma} {pmb} 6m 10u 10u 5m 100)",
        "Set point, eta, limit, cut-off, Cout, crossover (est)",
        "Flow sensor 0.04 A, ToF 0.095 A (spec)",
        "XIAO 3.3 V load 0.195 A, MaixCAM 1.6 W (est)",
        "dsel 0: 1N5817 library model; 1: maximum VF"])])
    return sh


def pull(sh, ref, cir, x, y, value):
    """Pull-up above the line at (x, y), to the vdd rail."""
    t, b_ = vp(sh, ref, RES, x, gq(y - 12.7), value, cir)
    sh.wire(b_, (x, y))
    tag(sh, "vdd", t[0], t[1], junction=False)
    sh.junction(x, y)


def shunt(sh, ref, cir, x, y, value, junction=True):
    """Capacitor from the line at (x, y) to node 0."""
    t, b_ = vp(sh, ref, CAP, x, y, value, cir)
    sh.gnd(*b_)
    if junction:
        sh.junction(x, y)
    return t


def build_q9():
    sh = Sheet("q9_i2c_bus", "I2C BUS", 9, [])
    b = grid(sh, [(86.36, [("FRONT LINES", 147.32), ("REAR LINES", None)]),
                  (41.91, [("DRIVE", 101.6), ("EQUATIONS", None)]),
                  (TH, [("SPICE", 91.44), ("VALUES", None), (TITLE, TW)])])
    # ---- XIAO to the front module
    x0, y0, x1, y1 = b["FRONT LINES"]
    cx = spread(x0 + 8.89, x1 - 12.7, 9)                 # drive, pin, wire a, R, L, wire b, Cmf, module, ack
    y1l, y2l = gq(y0 + 24.13), gq(y0 + 68.58)
    def front(y, drv, nets, refs, cirs, vm, ack=False):
        bdr, cp, rp, ca, rw, lw, cbx, mc, mu = refs
        cbd, ccp, crp, cca, crw, clw, ccb, cmc, cmu = cirs
        t, _ = vp(sh, bdr, BSRC, cx[0], y, cbd, cbd, model=f"I = V({drv})*isat*tanh(V({nets[0]})/(ron*isat))")
        sh.gnd(*_)
        pull(sh, rp, crp, cx[1], y, "{rpx}")
        p = (cx[0], y)
        sh.wire(p, (cx[1], y))
        tag(sh, nets[0], gq((cx[0] + cx[1]) / 2), y)
        shunt(sh, cp, ccp, cx[1], y, "2p")
        sh.wire((cx[1], y), (cx[2], y))
        shunt(sh, ca, cca, cx[2], y, "2.5p")
        ra, rb = hp(sh, rw, RES, cx[3], y, "21.3m", crw)
        la, lb = hp(sh, lw, IND, cx[4], y, "80n", clw)
        sh.wire((cx[2], y), ra)
        sh.wire(rb, la)
        tag(sh, nets[1], gq((rb[0] + la[0]) / 2), y)
        sh.wire(lb, (cx[5], y))
        shunt(sh, cbx, ccb, cx[5], y, "2.5p")
        sh.wire((cx[5], y), (cx[7], y))
        tag(sh, nets[2], gq((cx[5] + cx[6]) / 2), y)
        shunt(sh, mc, cmc, cx[7], y, vm)
        pull(sh, mu, cmu, cx[7], y, "{rpm}")
    front(y1l, "cscl", ("sclm", "w1", "sclf"), ("B1", "C1", "R1", "C2", "R2", "L1", "C3", "C4", "R3"),
          ("Bdr1", "Cpm1", "Rpx1", "Cw1a", "Rw1", "Lw1", "Cw1b", "Cfm1", "Rpm1"), "7p")
    front(y2l, "csda", ("sdam", "w2", "sdaf"), ("B2", "C6", "R4", "C7", "R5", "L2", "C8", "C9", "R6"),
          ("Bdr2", "Cpm2", "Rpx2", "Cw2a", "Rw2", "Lw2", "Cw2b", "Cfm2", "Rpm2"), "13p")
    # coupling capacitance between the two lines at the module end
    yc = gq((y1l + y2l) / 2 - 3.81)
    tc, bc = vp(sh, "C5", CAP, cx[6], yc, "2p", "Cmf")
    sh.wire((cx[6], y1l), tc)
    sh.wire(bc, (cx[6], y2l))
    sh.junction(cx[6], y1l)
    sh.junction(cx[6], y2l)
    # the module's acknowledge on SDA
    sh.wire((cx[7], y2l), (cx[8], y2l))
    t, _ = vp(sh, "B3", BSRC, cx[8], y2l, "Bak", "Bak", model="I = V(cack)*0.012*tanh(V(sdaf)/(100*0.012))")
    sh.gnd(*_)
    # ---- rear module
    x0, y0, x1, y1 = b["REAR LINES"]
    rx = spread(x0 + 11.43, x1 - 12.7, 6)                # Rrc, wire a, R, L, wire b, module
    def rear(y, rnet, refs, cirs, nets, vm):
        rrc, ca, rw, lw, cbx, mc, mu = refs
        crc, cca, crw, clw, ccb, cmc, cmu = cirs
        ra, rb = hp(sh, rrc, RES, rx[0], y, "{rrc}", crc)
        sh.label(rnet, ra[0], y, 180)
        sh.wire(rb, (rx[1], y))
        tag(sh, nets[0], gq((rb[0] + rx[1]) / 2), y)
        shunt(sh, ca, cca, rx[1], y, "3.75p")
        ra2, rb2 = hp(sh, rw, RES, rx[2], y, "32m", crw)
        la, lb = hp(sh, lw, IND, rx[3], y, "120n", clw)
        sh.wire((rx[1], y), ra2)
        sh.wire(rb2, la)
        tag(sh, nets[1], gq((rb2[0] + la[0]) / 2), y)
        sh.wire(lb, (rx[4], y))
        shunt(sh, cbx, ccb, rx[4], y, "3.75p")
        sh.wire((rx[4], y), (rx[5], y))
        tag(sh, nets[2], gq((rx[4] + rx[5]) / 2), y)
        shunt(sh, mc, cmc, rx[5], y, vm, junction=False)
        t_, b_ = vp(sh, mu, RES, rx[5], gq(y - 12.7), "{rpr}", cmu)
        sh.wire(b_, (rx[5], y))
        tag(sh, "vdd", t_[0], t_[1], junction=False)
        sh.junction(rx[5], y)
    rear(y1l, "sclm", ("R7", "C10", "R8", "L3", "C11", "C12", "R9"),
         ("Rrc1", "Cw3a", "Rw3", "Lw3", "Cw3b", "Crm1", "Rpr1"), ("rc1", "w3", "sclr"), "7p")
    rear(y2l, "sdam", ("R14", "C13", "R10", "L4", "C14", "C15", "R11"),
         ("Rrc2", "Cw4a", "Rw4", "Lw4", "Cw4b", "Crm2", "Rpr2"), ("rc2", "w4", "sdar"), "13p")
    # ---- supply and the drive waveforms
    x0, y0, x1, y1 = b["DRIVE"]
    yr, yg = gq(y0 + 10.16), gq(y1 - 3.81)
    xs = spread(x0 + 7.62, x1 - 16.51, 4)
    stand(sh, "V1", VDC, xs[0], yr, yg, "3.3", "Vdd", "vdd")
    stand(sh, "V2", VPULSE, xs[1], yr, yg, "PULSE", "Vcscl", "cscl", raw_model="PULSE(0 1 1.2u {tdr} {tdr} {1.3u-tdr} 2.5u)")
    stand(sh, "V3", VPWL, xs[2], yr, yg, "PWL", "Vcsda", "csda",
          raw_model="PWL(0 0 1.5u 0 1.502u 1 4.0u 1 4.002u 0 6.5u 0 6.502u 1 9.0u 1 9.002u 0)")
    stand(sh, "V4", VPWL, xs[3], yr, yg, "PWL", "Vcack", "cack", raw_model="PWL(0 0 11.5u 0 11.502u 1 14.0u 1 14.002u 0)")
    sh.pwr_flag(gq(x1 - 5.08), yg)
    sh.cirmap["K1"] = "Kw12"
    sh.cirmap["K2"] = "Kw34"
    text_block(sh, b["SPICE"], [(1.27, [
        ".param ltrser=0 rpm=10k rpx=1e9 rrc=1e9 rpr=1e9",
        ".param ron=35 isat=0.04 tdr=2n",
        "K1 L1 L2 0.5",
        "K2 L3 L4 0.5"])], sim=True)
    text_block(sh, b["VALUES"], [(1.27, [
        "Lead 21.3 mOhm (calc), 80 nH, 5 pF (est)",
        "k 0.5, 2 pF between wires (est)",
        "Modules 4, 10 pF (spec) plus 3 pF (est)",
        "Rear 32 mOhm (calc), 120 nH, 7.5 pF (est)",
        "Pin 2 pF (spec); ron 35 Ohm, isat 40 mA (est)",
        "Module SDA 100 Ohm (calc), 12 mA (est)"])])
    text_block(sh, b["EQUATIONS"], [(1.27, [
        "Bdr1  I = V(cscl)*isat*tanh(V(sclm)/(ron*isat))",
        "Bdr2  I = V(csda)*isat*tanh(V(sdam)/(ron*isat))",
        "Bak   I = V(cack)*0.012*tanh(V(sdaf)/(100*0.012))",
        "V2    PULSE(0 1 1.2u {tdr} {tdr} {1.3u-tdr} 2.5u)",
        "V3    PWL(0 0 1.5u 0 1.502u 1 4.0u 1 4.002u 0 6.5u 0",
        "      6.502u 1 9.0u 1 9.002u 0)",
        "V4    PWL(0 0 11.5u 0 11.502u 1 14.0u 1 14.002u 0)"])])
    return sh


BUILDS = [(build_q6, "q6_battery_fuse.cir"), (build_q7, "q7_bulk_cap.cir"), (build_q8, "q8_rail_5v.cir"),
          (build_q9, "q9_i2c_bus.cir")]


def main():
    os.makedirs(FIG, exist_ok=True)
    os.makedirs(os.path.join(HERE, "netlists"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "erc"), exist_ok=True)
    write_wks()
    problems = 0
    only = [a for a in sys.argv[1:] if a.startswith("q")]
    for build, deck in BUILDS:
        sh = build()
        if only and sh.key not in only:
            continue
        write_project(sh)
        bad = check_geometry(sh)
        for b in bad:
            print(f"LAYOUT {sh.key}: {b}")
        problems += len(bad)
        if "--no-cli" not in sys.argv:
            diff = run_cli(sh, deck)
            for d in diff:
                print(f"NETLIST {sh.key}: {d}")
            problems += len(diff)
            print(f"{sh.key}: {len(sh.cirmap)} elements, netlist {'matches' if not diff else 'DIFFERS'}")
    if problems:
        sys.exit(f"{problems} problems")


if __name__ == "__main__":
    main()
