#!/usr/bin/env python3
"""PURSUIT-1 electrical circuits: one KiCad 10 sheet per ngspice circuit in sim/electrical, for LTspice.

Each sheet is the circuit of one netlist in sim/electrical (q1 to q5) as simulated: the same elements, values,
models and node names, drawn with SPICE-capable symbols (KiCad Simulation_SPICE library, and Device R, C, L,
whose model KiCad takes from the reference letter and the value). The .model and .param lines sit on the
sheet as SPICE directives, so the exported netlist is complete. Swept values are written {name} with a
.param default equal to the value in the ngspice file.

Writes in this folder
    qN_<name>.kicad_pro, qN_<name>.kicad_sch     the five sheets, A4, sheets 1 to 5 of the set
    circuits.kicad_wks                            drawing sheet: title block with "Sheet n of 5"
    netlists/qN_<name>.cir                        kicad-cli sch export netlist --format spice
    erc/qN_<name>.rpt                             kicad-cli sch erc
and in docs/record/fig
    sch_qN.pdf, sch_qN.svg                        kicad-cli sch export pdf / svg, KiCad default colours

Checks (the run stops on a failure): every pin and wire end on the 1.27 mm grid, no two wires crossing, no
wire end touching a wire without a junction, no wire through a symbol body, no caption on another caption,
a wire or a symbol body; ERC with no error or warning; the exported netlist equal to the ngspice netlist
element for element (nodes, values, models, with {name} replaced by its .param default).

Usage:   python3 gen_circuits.py            needs kicad-cli 10 (KICAD_CLI overrides the path)
         python3 gen_circuits.py --no-cli   write the KiCad files and run the layout checks only
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
EL = os.path.dirname(HERE)                                   # sim/electrical
REPO = os.path.abspath(os.path.join(EL, "..", ".."))
FIG = os.path.join(REPO, "docs", "record", "fig")
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
KLIB = os.environ.get("KICAD10_SYMBOL_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")

DATE = "2026-11-21"
REV = "A"
COMPANY = "Paing Hein Htet"
N_SHEETS = 5
WKS = "circuits.kicad_wks"

G = 1.27                # connection grid, mm
REF = 1.524             # reference designators
VAL = 1.524             # values
ROLE = 1.27             # what a part stands for (italic)
LAB = 1.27              # net labels
NOTE = 1.524            # notes and directives
HEAD = 1.778            # block titles
NS = uuid.UUID("0b7e3c52-1d4f-4f61-a0d2-5e8c7a9b3f14")


def n(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def on_grid(v):
    return abs(v / G - round(v / G)) < 1e-6


def tw(s, size):
    """Width of a KiCad stroke-font string: about 0.86 x size per character (measured for gen_wiring.py)."""
    return max(len(ln) for ln in s.split("\n")) * size * 0.86


# ------------------------------------------------------------------------------------------- s-expressions
def tokenize(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', s)


def parse(tokens, i=0):
    assert tokens[i] == "("
    out = []
    i += 1
    while tokens[i] != ")":
        if tokens[i] == "(":
            node, i = parse(tokens, i)
            out.append(node)
        else:
            out.append(tokens[i])
            i += 1
    return out, i + 1


def sx(node):
    return node if isinstance(node, str) else "(" + " ".join(sx(c) for c in node) + ")"


def child(node, key):
    return next((c for c in node if isinstance(c, list) and c and c[0] == key), None)


def unq(s):
    return s[1:-1].replace('\\"', '"').replace("\\\\", "\\") if s.startswith('"') else s


_stock = {}


def stock_symbol(lib, name):
    """A KiCad library symbol, copied token for token so the sheet's copy matches the library."""
    key = (lib, name)
    if key not in _stock:
        with open(os.path.join(KLIB, lib + ".kicad_sym"), encoding="utf-8") as f:
            tree, _ = parse(tokenize(f.read()))
        for node in tree:
            if isinstance(node, list) and node and node[0] == "symbol" and node[1] == f'"{name}"':
                assert child(node, "extends") is None, f"{lib}:{name} is a derived symbol"
                node = list(node)
                node[1] = f'"{lib}:{name}"'
                _stock[key] = node
                break
        else:
            raise KeyError(f"{lib}:{name}")
    return _stock[key]


def pins_of(tree):
    """{number: (x, y)} connection points in library coordinates (Y up)."""
    pins = {}

    def walk(node):
        if isinstance(node, list):
            if node and node[0] == "pin" and child(node, "at") is not None:
                at = child(node, "at")
                pins[unq(child(node, "number")[1])] = (float(at[1]), float(at[2]))
                return
            for c in node:
                walk(c)

    walk(tree)
    return pins


def body_prims(tree):
    """Point lists of each drawn primitive (rectangle, circle, polyline, arc), library coordinates."""
    prims = []

    def walk(node):
        if not isinstance(node, list) or not node:
            return
        if node[0] in ("pin", "property", "text"):
            return
        if node[0] == "rectangle":
            prims.append([(float(child(node, k)[1]), float(child(node, k)[2])) for k in ("start", "end")])
        elif node[0] == "circle":
            c, r = child(node, "center"), float(child(node, "radius")[1])
            cx, cy = float(c[1]), float(c[2])
            prims.append([(cx - r, cy - r), (cx + r, cy + r)])
        elif node[0] == "polyline":
            prims.append([(float(xy[1]), float(xy[2])) for xy in child(node, "pts")[1:]])
        elif node[0] == "arc":
            prims.append([(float(child(node, k)[1]), float(child(node, k)[2])) for k in ("start", "mid", "end")])
        for c in node:
            walk(c)

    walk(tree)
    return prims


def lib_fields(tree):
    """{name: value} of the library symbol's own properties."""
    return {unq(c[1]): unq(c[2]) for c in tree if isinstance(c, list) and c and c[0] == "property"}


# stored field angle and whether left/right justification is flipped, by (symbol angle, mirror); measured
FIELD_RULE = {(0, None): (0, False), (0, "x"): (0, False), (0, "y"): (0, True), (180, None): (0, True),
              (90, None): (90, True), (270, None): (90, False), (90, "x"): (90, True), (90, "y"): (90, False)}


def xform(px, py, ang, mirror):
    """Library point (Y up) to an offset on the sheet (Y down): mirror first, then rotate."""
    if mirror == "x":
        py = -py
    elif mirror == "y":
        px = -px
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[ang]


def uidf(sheet, key):
    return str(uuid.uuid5(NS, sheet + ":" + key))


# --------------------------------------------------------------------------------------------- sheet model
class Sheet:
    def __init__(self, key, title, page, comments):
        self.key, self.title, self.page, self.comments = key, title, page, comments
        self.lib_ids = []
        self.parts = {}
        self.wires = []
        self.junctions = set()
        self.labels = []           # (net, x, y, angle)
        self.texts = []            # dict
        self.rects = []
        self.boxes = []            # (what, x0, y0, x1, y1): captions and labels, for the overlap check
        self.bodies = []           # (ref, x0, y0, x1, y1)
        self.cirmap = {}           # reference on the sheet -> element name in the ngspice netlist
        self.ngnd = self.nflg = 0

    # -- symbols
    def place(self, ref, lib_id, x, y, ang=0, mirror=None, value="", fields=None, cir=None):
        x, y = round(x, 4), round(y, 4)
        assert on_grid(x) and on_grid(y), (self.key, ref, x, y)
        if lib_id not in self.lib_ids:
            self.lib_ids.append(lib_id)
        lib, name = lib_id.split(":")
        node = stock_symbol(lib, name)
        pins = {}
        for num, (px, py) in pins_of(node).items():
            dx, dy = xform(px, py, ang, mirror)
            pins[num] = (round(x + dx, 4), round(y + dy, 4))
            assert on_grid(pins[num][0]) and on_grid(pins[num][1]), (self.key, ref, num, pins[num])
        for prim in body_prims(node):
            pts = [xform(px, py, ang, mirror) for px, py in prim]
            self.bodies.append((ref, x + min(p[0] for p in pts), y + min(p[1] for p in pts),
                                x + max(p[0] for p in pts), y + max(p[1] for p in pts)))
        f = {k: v for k, v in lib_fields(node).items() if k.startswith("Sim.")}
        f.update(fields or {})
        self.parts[ref] = dict(lib_id=lib_id, x=x, y=y, ang=ang, mirror=mirror, value=value, fields=f,
                               pins=pins, shown={})
        if cir:
            self.cirmap[ref] = cir
        return pins

    def pin(self, ref, num):
        return self.parts[ref]["pins"][num]

    def show(self, ref, field, x, y, just="left", size=VAL, italic=False):
        """Make one field of a part visible at (x, y) (text centre line), horizontal."""
        self.parts[ref]["shown"][field] = (x, y, just, size, italic)

    def caption(self, ref, side, dx=0.0, dy=0.0, value=True, size=VAL):
        """Reference and value beside a part: 'r' right of a vertical part, 'l' left of it,
        'tb' reference above and value below a horizontal part. (dx, dy) shifts both."""
        p = self.parts[ref]
        x, y = p["x"] + dx, p["y"] + dy
        if side == "r":
            self.show(ref, "Reference", x, y - 1.27, "left", REF)
            if value:
                self.show(ref, "Value", x, y + 1.27, "left", size)
        elif side == "l":
            self.show(ref, "Reference", x, y - 1.27, "right", REF)
            if value:
                self.show(ref, "Value", x, y + 1.27, "right", size)
        elif side == "tb":
            self.show(ref, "Reference", x, y - 3.175, "center", REF)
            if value:
                self.show(ref, "Value", x, y + 3.175, "center", size)
        else:
            raise ValueError(side)

    # -- ground, rule-check flag
    def gnd(self, x, y):
        """SPICE node 0 at (x, y): the triangle hangs below the point."""
        self.ngnd += 1
        ref = f"#GND{self.ngnd:02d}"
        self.place(ref, "Simulation_SPICE:0", x, y, value="0")
        return ref

    def pwr_flag(self, x, y):
        """PWR_FLAG on node 0, standing on its own ground triangle (rule-check marker only)."""
        self.nflg += 1
        self.place(f"#FLG{self.nflg:02d}", "power:PWR_FLAG", x, y, value="PWR_FLAG")
        self.gnd(x, y)

    # -- wires and labels
    def wire(self, *pts):
        pts = [(round(x, 4), round(y, 4)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            assert on_grid(a[0]) and on_grid(a[1]) and on_grid(b[0]) and on_grid(b[1]), (self.key, a, b)
            assert a[0] == b[0] or a[1] == b[1], (self.key, "diagonal wire", a, b)
            if a != b:
                self.wires.append((a, b))

    def junction(self, x, y):
        self.junctions.add((round(x, 4), round(y, 4)))

    def label(self, net, x, y, ang=0):
        """Global label (passive) with its connection point at (x, y); 0 points right, 180 left."""
        x, y = round(x, 4), round(y, 4)
        assert on_grid(x) and on_grid(y), (self.key, net, x, y)
        self.labels.append((net, x, y, ang))
        w, h = tw(net, LAB) + 1.6, 1.4
        x0, x1 = (x, x + w) if ang == 0 else (x - w, x)
        self.boxes.append((f"label {net}", x0, y - h, x1, y + h))

    def flag(self, net, x, y, side="ur", junction=True):
        """Net name on a short stub from a point on a wire: up (u) or down (d), then right (r) or left (l)."""
        dy = -3.81 if side[0] == "u" else 3.81
        dx = 2.54 if side[1] == "r" else -2.54
        self.wire((x, y), (x, y + dy), (x + dx, y + dy))
        if junction:
            self.junction(x, y)
        self.label(net, x + dx, y + dy, 0 if dx > 0 else 180)

    # -- annotation
    def text(self, s, x, y, size=NOTE, just="left", italic=False, bold=False, sim=False):
        """Text block with its top left (top right, top centre) at (x, y). sim=True: a SPICE directive."""
        w = tw(s, size)
        h = size * 1.62 * len(s.split("\n"))
        x0 = {"left": x, "right": x - w, "center": x - w / 2}[just]
        self.boxes.append((s.split("\n")[0][:32], x0, y, x0 + w, y + h - size * 0.4))
        self.texts.append(dict(s=s, x=x, y=y, size=size, just=just, italic=italic, bold=bold, sim=sim))

    def role(self, s, x, y, just="left"):
        """What a part stands for: small italic text, (x, y) on its centre line."""
        self.text(s, x, y - ROLE * 0.5, ROLE, just, italic=True)

    def block(self, x0, y0, x1, y1, title):
        self.rects.append((x0, y0, x1, y1))
        self.text(title, x0 + 2.54, y0 + 1.905, HEAD, bold=True)

    def textblock(self, x0, y0, x1, title, lines, size=NOTE, sim=False):
        """Titled box holding a text block, as tall as its text; returns the bottom edge."""
        h = 7.62 + len(lines) * size * 1.62 + 2.54
        y1 = y0 + G * round(h / G + 0.49)
        self.block(x0, y0, x1, y1, title)
        self.text("\n".join(lines), x0 + 2.54, y0 + 7.62, size, sim=sim)
        return y1

    # -- output
    def _field(self, p, name, value, ref):
        at = p["shown"].get(name)
        if at is None:
            return (f"(property {q(name)} {q(value)} (at {n(p['x'])} {n(p['y'])} 0) (hide yes) (show_name no) "
                    f"(do_not_autoplace no) (effects (font (size 1.27 1.27))))")
        fa, flip = FIELD_RULE[(p["ang"], p["mirror"])]
        x, y, just, size, italic = at
        w = tw(value, size)
        x0 = {"left": x, "right": x - w, "center": x - w / 2}[just]
        self.boxes.append((f"{ref} {name} {value}", x0, y - size * 0.62, x0 + w, y + size * 0.62))
        stored = {"left": "right", "right": "left"}.get(just, just) if flip else just
        j = "" if stored == "center" else f" (justify {stored})"
        it = " (italic yes)" if italic else ""
        return (f"(property {q(name)} {q(value)} (at {n(x)} {n(y)} {fa}) (show_name no) (do_not_autoplace no) "
                f"(effects (font (size {n(size)} {n(size)}){it}){j}))")

    def emit_parts(self, root, project):
        out = []
        for ref, p in self.parts.items():
            m = f" (mirror {p['mirror']})" if p["mirror"] else ""
            power = ref.startswith("#")
            o = [f"(symbol (lib_id {q(p['lib_id'])}) (at {n(p['x'])} {n(p['y'])} {p['ang']}){m} (unit 1) "
                 f"(body_style 1) (exclude_from_sim no) (in_bom {'no' if power else 'yes'}) "
                 f"(on_board {'no' if power else 'yes'}) (in_pos_files {'no' if power else 'yes'}) (dnp no) "
                 f"(uuid {q(uidf(self.key, 'sym:' + ref))})",
                 self._field(p, "Reference", ref, ref),
                 self._field(p, "Value", p["value"], ref),
                 self._field(p, "Footprint", "", ref), self._field(p, "Datasheet", "", ref),
                 self._field(p, "Description", "", ref)]
            for k, v in p["fields"].items():
                o.append(self._field(p, k, v, ref))
            for num in p["pins"]:
                o.append(f"(pin {q(num)} (uuid {q(uidf(self.key, f'pin:{ref}:{num}'))}))")
            o.append(f"(instances (project {q(project)} (path {q('/' + root)} (reference {q(ref)}) (unit 1)))))")
            out.append("\n".join(o))
        return out

    def emit_rest(self):
        out = []
        for i, (x0, y0, x1, y1) in enumerate(self.rects):
            out.append(f"(rectangle (start {n(x0)} {n(y0)}) (end {n(x1)} {n(y1)}) (stroke (width 0.2) (type dash)) "
                       f"(fill (type none)) (uuid {q(uidf(self.key, f'rect:{i}'))}))")
        for i, t in enumerate(self.texts):
            j = {"left": "left top", "right": "right top", "center": "top"}[t["just"]]
            style = (" (italic yes)" if t["italic"] else "") + (" (bold yes)" if t["bold"] else "")
            out.append(f"(text {q(t['s'])} (exclude_from_sim {'no' if t['sim'] else 'yes'}) "
                       f"(at {n(t['x'])} {n(t['y'])} 0) (effects (font (size {n(t['size'])} {n(t['size'])}){style}) "
                       f"(justify {j})) (uuid {q(uidf(self.key, f'txt:{i}'))}))")
        for i, (net, x, y, ang) in enumerate(self.labels):
            j = "left" if ang == 0 else "right"
            out.append(f"(global_label {q(net)} (shape passive) (at {n(x)} {n(y)} {ang}) (fields_autoplaced yes) "
                       f"(effects (font (size {n(LAB)} {n(LAB)})) (justify {j})) (uuid {q(uidf(self.key, f'lab:{i}'))}) "
                       f"(property \"Intersheetrefs\" \"${{INTERSHEET_REFS}}\" (at {n(x)} {n(y)} 0) (hide yes) "
                       f"(show_name no) (do_not_autoplace no) (effects (font (size {n(LAB)} {n(LAB)})) (justify {j}))))")
        for x, y in sorted(self.junctions):
            out.append(f"(junction (at {n(x)} {n(y)}) (diameter 0) (color 0 0 0 0) "
                       f"(uuid {q(uidf(self.key, f'j:{x}:{y}'))}))")
        for i, (a, b) in enumerate(self.wires):
            out.append(f"(wire (pts (xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])})) (stroke (width 0) "
                       f"(type default)) (uuid {q(uidf(self.key, f'wire:{i}'))}))")
        return out


# --------------------------------------------------------------------------------------- common motifs
def vsrc(sh, ref, lib, x, y, value="", fields=None, cir=None, net=None, gnd=True, cap="r"):
    """Source standing upright at (x, y): + pin up, - pin down (to node 0 when gnd)."""
    P = sh.place(ref, lib, x, y, value=value, fields=fields, cir=cir)
    if gnd:
        sh.gnd(*P["2"])
    if net:
        sh.label(net, *P["1"])
    if cap == "r":
        sh.caption(ref, "r", dx=3.81)
    elif cap == "l":
        sh.caption(ref, "l", dx=-3.81)
    return P


def hpart(sh, ref, lib, x, y, value, cir=None, fields=None):
    """Two-pin part lying on a horizontal wire at (x, y): pin 1 left, pin 2 right (R, L rotated 90)."""
    P = sh.place(ref, lib, x, y, ang=90, value=value, cir=cir, fields=fields)
    sh.caption(ref, "tb")
    return P


def diode(sh, ref, x, y, model, cir, ang=180, schottky=False):
    """Diode (Device:D or D_Schottky) with a named model from the sheet's .model directive, as a SPICE
    element: pin 2 (anode) first. ang 180: anode left, cathode right."""
    fields = {"Sim.Device": "SPICE", "Sim.Params": f'type="D" model="{model}"', "Sim.Pins": "1=2 2=1"}
    lib = "Device:D_Schottky" if schottky else "Device:D"
    P = sh.place(ref, lib, x, y, ang=ang, value=model, fields=fields, cir=cir)
    return P


def shunt(sh, ref, lib, x, ytop, value, cir=None, cap=True):
    """Vertical two-pin part with pin 1 at (x, ytop) and pin 2 to node 0."""
    P = sh.place(ref, lib, x, ytop + 3.81, value=value, cir=cir)
    sh.gnd(*P["2"])
    if cap:
        sh.caption(ref, "r", dx=3.175 if lib == "Device:C" else 2.54)
    return P


def gsrc(sh, ref, x, y, cir, ctrl="ictl"):
    """VCCS from N+ (top) to N- (bottom, node 0) set by V(ctrl, 0), control circle on the right."""
    P = sh.place(ref, "Simulation_SPICE:GSOURCE", x, y, mirror="y", value="1 A/V", cir=cir,
                 fields={"Sim.Device": "SPICE", "Sim.Params": 'type="G" model="1"'})
    sh.gnd(*P["2"])
    sh.gnd(*P["4"])
    sh.label(ctrl, *P["3"])
    return P


def bsrc(sh, ref, x, y, expr, cir):
    """Behavioural source, N+ up; the expression is its value."""
    P = sh.place(ref, "Simulation_SPICE:BSOURCE", x, y, value=expr, cir=cir,
                 fields={"Sim.Device": "SPICE", "Sim.Params": f'type="B" model="{expr}"'})
    sh.gnd(*P["2"])
    return P


VDC = "Simulation_SPICE:VDC"
VPWL = "Simulation_SPICE:VPWL"
VPULSE = "Simulation_SPICE:VPULSE"
RES = "Device:R"
CAP = "Device:C"
IND = "Device:L"


def notes_text(lines):
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------ sheet 1
def build_q1():
    sh = Sheet("q1_led_supply", "Status light option: supply and DATA level", 1,
               ["Status light option. Circuit of sim/electrical/q1_led_supply.cir",
                "LTspice decks: sim/electrical/ltspice/q1_*.net"])
    P = sh.pin
    # ---- strip supply
    sh.block(15.24, 17.78, 160.02, 93.98, "Strip supply: one diode from the AIO 5 V pad, two diode models side by side")
    vsrc(sh, "V1", VDC, 25.4, 60.96, "5.00", cir="Vpad")
    sh.role("AIO 5 V pad", 29.21, 64.77)
    yA, yB = 38.1, 71.12
    diode(sh, "D1", 62.23, yA, "D1N4001_DS", "D1a")
    diode(sh, "D2", 62.23, yB, "D1N400X_LIB", "D1b")
    sh.wire(P("V1", "1"), (25.4, yA), P("D1", "2"))
    sh.wire((43.18, yA), (43.18, yB), P("D2", "2"))
    sh.junction(43.18, yA)
    sh.flag("pad", 33.02, yA)
    for d, g, y, net, part in (("D1", "G1", yA, "vdda", "1N4001, datasheet fit"),
                               ("D2", "G2", yB, "vddb", "1N4007, LTspice library")):
        sh.caption(d, "tb")
        sh.role(part, 62.23, y + 5.715, "center")
        gsrc(sh, g, 91.44, y + 10.16, cir={"G1": "Ga", "G2": "Gb"}[g])
        sh.wire(P(d, "1"), (91.44, y), P(g, "1"))
        sh.flag(net, 78.74, y)
        sh.caption(g, "l", dx=-3.81)
        sh.role("strip load", 87.63, y + 13.97, "right")
    vsrc(sh, "V2", VDC, 129.54, 60.96, "0.030", cir="Vctl", net="ictl")
    sh.role("strip current, 1 V = 1 A", 133.35, 64.77)
    sh.pwr_flag(149.86, 86.36)
    # ---- DATA high level
    sh.block(15.24, 100.33, 160.02, 154.94, "DATA high level: XIAO D0 through 330 Ohm to LED 1 DATA")
    y = 121.92
    vsrc(sh, "V3", VDC, 25.4, 139.7, "3.300", cir="Vio")
    sh.role("XIAO 3.3 V rail", 29.21, 143.51)
    hpart(sh, "R1", RES, 55.88, y, "33", cir="Rout")
    sh.role("D0 pad output, assumed", 55.88, y + 5.715, "center")
    hpart(sh, "R2", RES, 88.9, y, "330", cir="R1")
    sh.role("series resistor", 88.9, y + 5.715, "center")
    shunt(sh, "R3", RES, 116.84, y + 5.08, "100k", cir="R2")
    sh.role("pull-down at the plug", 119.38, y + 13.97)
    sh.wire(P("V3", "1"), (25.4, y), P("R1", "1"))
    sh.wire(P("R1", "2"), P("R2", "1"))
    sh.wire(P("R2", "2"), (129.54, y))
    sh.wire((116.84, y), P("R3", "1"))
    sh.junction(116.84, y)
    sh.flag("vio", 35.56, y)
    sh.flag("gp", 72.39, y)
    sh.label("din", 129.54, y)
    sh.role("DATA at LED 1", 129.54, y + 3.81)
    # ---- directives and notes
    yd = sh.textblock(167.64, 17.78, 281.94, "SPICE models (part of the netlist)", [
        "* 1N4001: fit to the DS28002 forward curve (Diodes Inc.)",
        ".model D1N4001_DS  D(Is=10.4p N=1.30 Rs=45m Eg=1.11 Xti=3 Tnom=25)",
        "* 1N400x: LTspice standard.dio, entry 1N4007",
        ".model D1N400X_LIB D(Is=90p N=1.4 Rs=40m Eg=1.11 Xti=3)"], NOTE, sim=True)
    sh.textblock(167.64, yd + 5.08, 281.94, "Notes", [
        "1  Elements, values, models and node names as in",
        "   sim/electrical/q1_led_supply.cir.",
        "2  V2 sets the strip current in both diode branches:",
        "   G1 and G2 each sink 1 A per volt on ictl.",
        "3  LTspice runs: V2 swept from 5 mA to 0.4 A at",
        "   V1 = 4.75, 5.00 and 5.20 V and at 0, 25 and 50 C;",
        "   V3 at 3.234, 3.300 and 3.366 V (3.3 V rail at",
        "   -2, 0 and +2 %).",
        "4  Values in SPICE form: k 1e3, m 1e-3, u 1e-6,",
        "   n 1e-9, p 1e-12. Ohm, F, H, V, A.",
        "5  Triangles: SPICE node 0. PWR_FLAG: rule-check",
        "   marker, not a part.",
    ], NOTE)
    return sh


# ------------------------------------------------------------------------------------------------ sheet 2
def build_q2():
    sh = Sheet("q2_led_data_edge", "Status light option: DATA edge", 2,
               ["Status light option. Circuit of sim/electrical/q2_led_data_edge.cir",
                "LTspice decks: sim/electrical/ltspice/q2_*.net"])
    P = sh.pin
    y = 43.18
    # ---- driver and DATA path
    sh.block(15.24, 17.78, 210.82, 78.74, "DATA path: driver, 330 Ohm, 100 mm of 28 AWG, LED 1 input")
    bsrc(sh, "B1", 25.4, y + 5.08, "V = V(amp) * (V(sel) * V(stp) + (1 - V(sel)) * V(bit))", "Bdrv")
    sh.show("B1", "Reference", 29.21, y + 3.81, "left", REF)
    sh.show("B1", "Value", 22.86, y + 19.05, "left", VAL)
    sh.role("XIAO D0 pad: 3.3 V times the bit pattern (V2 = 0) or times a long pulse (V2 = 1)",
            22.86, y + 22.86)
    hpart(sh, "R1", RES, 50.8, y, "33", cir="Rout")
    sh.role("pad output, assumed", 50.8, y + 5.715, "center")
    hpart(sh, "R2", RES, 76.2, y, "330", cir="R1")
    sh.role("series resistor", 76.2, y + 5.715, "center")
    shunt(sh, "C1", CAP, 96.52, y + 5.08, "2.5p", cir="Cw1")
    hpart(sh, "R3", RES, 116.84, y, "21.3m", cir="Rw")
    sh.place("L1", IND, 139.7, y, ang=90, value="80n", cir="Lw")
    sh.caption("L1", "tb")
    sh.role("100 mm of 28 AWG: C1, R3, L1, C2", 128.27, y + 5.715, "center")
    sh.wire(P("B1", "1"), P("R1", "1"))
    sh.wire(P("R1", "2"), P("R2", "1"))
    sh.wire(P("R2", "2"), P("R3", "1"))
    sh.wire((96.52, y), P("C1", "1"))
    sh.junction(96.52, y)
    sh.wire(P("R3", "2"), P("L1", "1"))
    xs = (160.02, 172.72, 185.42)
    shunt(sh, "C2", CAP, xs[0], y + 5.08, "2.5p", cir="Cw2")
    shunt(sh, "R4", RES, xs[1], y + 5.08, "100k", cir="R2")
    shunt(sh, "C3", CAP, xs[2], y + 5.08, "{cin}", cir="Cin")
    sh.wire(P("L1", "2"), (xs[2], y), P("C3", "1"))
    for x in xs[:2]:
        sh.wire((x, y), (x, y + 5.08))
        sh.junction(x, y)
    sh.role("pull-down at the plug", xs[1], y + 17.78, "center")
    sh.role("LED 1 input", xs[2], y + 20.32, "center")
    sh.flag("src", 38.1, y)
    sh.flag("gp", 63.5, y)
    sh.flag("a", 88.9, y)
    sh.flag("b", 128.27, y)
    sh.flag("din", 152.4, y)
    # ---- stimulus
    sh.block(15.24, 83.82, 210.82, 147.32, "Driver stimulus: B1 reads these four nodes by name")
    y1, y2, y3 = 100.33, 118.11, 135.89
    vsrc(sh, "V1", VDC, 25.4, y1, "3.300", cir="Vamp", net="amp")
    sh.role("3.3 V rail", 29.21, y1 + 3.81)
    vsrc(sh, "V2", VDC, 101.6, y1, "0", cir="Vsel", net="sel")
    sh.role("0: bit pattern, 1: long pulse", 105.41, y1 + 3.81)
    for v, yy, cir, net, pwl, what in (
            ("V3", y2, "Vbit", "bit", "0 0 99n 0 101n 1 399n 1 401n 0 1249n 0 1251n 1 2049n 1 2051n 0 2600n 0",
             "one 0 code then one 1 code, edges at 100, 400, 1250, 2050 ns"),
            ("V4", y3, "Vstp", "stp", "0 0 99n 0 101n 1 1599n 1 1601n 0 3300n 0",
             "long pulse for the edge times: up at 100 ns, down at 1600 ns")):
        vsrc(sh, v, VPWL, 25.4, yy, "PWL", cir=cir, net=net, cap=None, fields={"Sim.Params": f'pwl="{pwl}"'})
        sh.show(v, "Reference", 29.21, yy - 1.27, "left", REF)
        sh.show(v, "Sim.Params", 29.21, yy + 1.27, "left", VAL)
        sh.role(what, 29.21, yy + 3.81)
    # ---- side case
    sh.block(15.24, 152.4, 172.72, 194.31, "Strip unpowered, XIAO on USB, DATA held high")
    y = 170.18
    vsrc(sh, "V5", VDC, 25.4, y + 5.08, "3.300", cir="Vusb")
    sh.role("XIAO 3.3 V rail", 29.21, y + 8.89)
    hpart(sh, "R5", RES, 50.8, y, "33", cir="Rou2")
    hpart(sh, "R6", RES, 76.2, y, "330", cir="R1u")
    shunt(sh, "R7", RES, 96.52, y + 5.08, "100k", cir="R2u")
    diode(sh, "D1", 116.84, y, "DCLAMP", "Dcl")
    sh.caption("D1", "tb")
    sh.role("LED 1 input clamp, assumed", 116.84, y + 5.715, "center")
    shunt(sh, "R8", RES, 137.16, y + 5.08, "100", cir="Rvdd")
    sh.role("unpowered strip VDD, assumed", 139.7, y + 13.97)
    sh.wire(P("V5", "1"), P("R5", "1"))
    sh.wire(P("R5", "2"), P("R6", "1"))
    sh.wire(P("R6", "2"), P("D1", "2"))
    sh.wire((96.52, y), P("R7", "1"))
    sh.junction(96.52, y)
    sh.wire(P("D1", "1"), (137.16, y), P("R8", "1"))
    sh.flag("u1", 35.56, y)
    sh.flag("u2", 63.5, y)
    sh.flag("u3", 86.36, y)
    sh.flag("uvdd", 125.73, y)
    sh.pwr_flag(162.56, 187.96)
    # ---- directives and notes
    yd = sh.textblock(214.63, 17.78, 281.94, "SPICE directives", [
        "* LED 1 input clamp, assumed",
        ".model DCLAMP D(Is=1e-14 N=1 Rs=10)",
        "* capacitance at DATA beyond the",
        "* wire; 15 pF: datasheet maximum",
        "* for one input",
        ".param cin=15p"], NOTE, sim=True)
    sh.textblock(214.63, yd + 5.08, 281.94, "Notes", [
        "1  Elements, values, models and",
        "   node names as in sim/electrical/",
        "   q2_led_data_edge.cir.",
        "2  LTspice runs: cin stepped from",
        "   5 to 200 pF, V1 at 3.300 and",
        "   3.234 V, V2 at 0 and 1. Edge",
        "   times from the V2 = 1 runs.",
        "   Side case: operating point.",
        "3  Thresholds: 0.7 and 0.3 x VDD",
        "   at VDD 4.271 and 4.596 V",
        "   (sheet 1).",
        "4  Values in SPICE form: k 1e3,",
        "   m 1e-3, n 1e-9, p 1e-12.",
        "5  Triangles: SPICE node 0.",
        "   PWR_FLAG: rule-check marker.",
    ], NOTE)
    return sh


# ------------------------------------------------------------------------------------------------ sheet 3
def build_q3():
    sh = Sheet("q3_xiao_supply", "XIAO supply through the series Schottky", 3,
               ["Circuit of sim/electrical/q3_xiao_supply.cir",
                "LTspice decks: sim/electrical/ltspice/q3_*.net"])
    P = sh.pin
    sh.block(15.24, 17.78, 179.07, 116.84,
             "AIO 5 V pad to the XIAO regulator input: three diode options side by side")
    rows = (("A", 40.64, ("R1", "R2", "D1", "C1", "D2", "C2", "G1"), "D1N5817_LIB", "1N5817, LTspice library model"),
            ("B", 68.58, ("R3", "R4", "D3", "C3", "D4", "C4", "G2"), "D1N5817_MAX", "1N5817 at its datasheet maximum VF"),
            ("C", 96.52, ("R5", "R6", "D5", "C5", "D6", "C6", "G3"), "DB5819W_MAX", "B5819W at its datasheet maximum VF"))
    xb = 30.48                                     # bus from the pad to the three rows
    vsrc(sh, "V1", VDC, xb, 107.95, "4.75", cir="Vpad")
    sh.role("AIO 5 V pad", xb + 3.81, 111.76)
    sh.wire((xb, 33.02), P("V1", "1"))
    for _, yy, *_ in rows:
        sh.junction(xb, yy)
    sh.label("pad", xb, 33.02)
    xr, xw, xd, xc10, xd2, xcin, xg = 39.37, 60.96, 82.55, 104.14, 120.65, 138.43, 151.13
    for k, y, refs, model, part in rows:
        rs, rw, dx, c10, d2, cin, g = refs
        sh.text(f"{k}: {part}", 36.83, y - 13.97, ROLE, italic=True)
        hpart(sh, rs, RES, xr, y, "{rs}", cir="Rs" + k)
        hpart(sh, rw, RES, xw, y, "42.6m", cir="Rw" + k)
        diode(sh, dx, xd, y, model, "Dx" + k, schottky=True)
        sh.caption(dx, "tb")
        shunt(sh, c10, CAP, xc10, y + 5.08, "1u", cir="C10" + k)
        diode(sh, d2, xd2, y, "DLMBR4010_MAX", "D2" + k, schottky=True)
        sh.caption(d2, "tb")
        shunt(sh, cin, CAP, xcin, y + 5.08, "6.9u", cir="Cin" + k)
        gsrc(sh, g, xg, y + 10.16, cir="G" + k)
        sh.show(g, "Reference", xg + 8.89, y + 8.89, "left", REF)
        sh.show(g, "Value", xg + 8.89, y + 11.43, "left", VAL)
        sh.wire((xb, y), P(rs, "1"))
        sh.wire(P(rs, "2"), P(rw, "1"))
        sh.wire(P(rw, "2"), P(dx, "2"))
        sh.wire(P(dx, "1"), P(d2, "2"))
        sh.wire((xc10, y), P(c10, "1"))
        sh.junction(xc10, y)
        sh.wire(P(d2, "1"), (xg, y), P(g, "1"))
        sh.wire((xcin, y), P(cin, "1"))
        sh.junction(xcin, y)
        sh.flag("p1" + k, 50.8, y)
        sh.flag("a" + k, 71.12, y)
        sh.flag("pin" + k, 93.98, y, "ul")
        sh.flag("vin" + k, 129.54, y)
    sh.rects.append((96.52, 24.13, 176.53, 114.3))
    sh.text("inside the XIAO: C10, D2, C3 + C4, regulator load", 99.06, 24.765, ROLE, italic=True)
    # ---- load control
    sh.block(15.24, 121.92, 107.95, 194.31, "Regulator load: 1 A per volt on ictl")
    y1, y2 = 140.97, 175.26
    vsrc(sh, "V2", VDC, 25.4, y1, "0.35", cir="Vdc", net="idc")
    sh.role("DC load (A)", 29.21, y1 + 3.81)
    vsrc(sh, "V3", VDC, 60.96, y1, "0", cir="Vsel", net="sel")
    sh.role("1: add the burst", 64.77, y1 + 3.81)
    bsrc(sh, "B1", 93.98, y1, "V = V(idc) + V(sel) * V(ipul)", "Bctl")
    sh.label("ictl", *P("B1", "1"))
    sh.show("B1", "Reference", 97.79, y1 + 1.27, "left", REF)
    sh.show("B1", "Value", 60.96, y1 + 12.7, "left", VAL)
    vsrc(sh, "V4", VPULSE, 25.4, y2, "PULSE", cir="Vpul", net="ipul", cap=None,
         fields={"Sim.Params": "y1=0 y2=0.25 td=1m tr=10u tf=10u tw=2m per=20m"})
    sh.show("V4", "Reference", 29.21, y2 - 1.27, "left", REF)
    sh.show("V4", "Sim.Params", 29.21, y2 + 1.27, "left", VAL)
    sh.role("burst: 0.25 A for 2 ms from 1 ms", 29.21, y2 + 3.81)
    sh.pwr_flag(99.06, 189.23)
    # ---- directives and notes
    yd = sh.textblock(111.76, 121.92, 175.26, "SPICE directives", [
        "* 1N5817, LTspice standard.dio (onsemi)",
        ".model D1N5817_LIB D(Is=31.7u Rs=.051",
        "+ N=1.373 Cjo=190p M=.3 Eg=.69 Xti=2)",
        "* 1N5817 with Is lowered to its maximum VF",
        ".model D1N5817_MAX D(Is=13.6u Rs=.051",
        "+ N=1.373 Cjo=190p M=.3 Eg=.69 Xti=2)",
        "* B5819W at its maximum VF",
        ".model DB5819W_MAX D(Is=6.4n Rs=.10",
        "+ N=1.025 Cjo=110p M=.35 Eg=.69 Xti=2",
        "+ Tnom=25)",
        "* LMBR4010 (D2 on the XIAO), maximum VF",
        ".model DLMBR4010_MAX D(Is=0.195u Rs=.161",
        "+ N=1.10 Eg=.69 Xti=2 Tnom=25)",
        "* AIO output resistance",
        ".param rs=1u"], ROLE, sim=True)
    sh.textblock(182.88, 17.78, 281.94, "Notes", [
        "1  Elements, values, models and node names",
        "   as in sim/electrical/q3_xiao_supply.cir.",
        "2  R2, R4, R6: 2 x 100 mm of 28 AWG.",
        "   R1, R3, R5: AIO output resistance, {rs}.",
        "3  G1 to G3 sink the regulator load. A sink",
        "   equal to the 3.3 V load is the upper",
        "   bound while VIN is above 3.3 V.",
        "4  LTspice runs: V2 swept 0.10 to 0.35 A",
        "   at V1 = 4.75, 5.00, 5.20 V and 0, 25,",
        "   50 C; V1 swept 3.9 to 5.2 V at 0.35 A",
        "   and 0 C; burst (V3 = 1, V2 = 0.10 A) at",
        "   V1 = 4.75 V, 0 C, rs = 1 uOhm and 0.3 Ohm.",
        "5  VIN minimum for 3.3 V out:",
        "   3.3 V + I x (0.310 + 0.050) Ohm.",
        "6  Values in SPICE form: k 1e3, m 1e-3,",
        "   u 1e-6, n 1e-9, p 1e-12.",
        "7  Triangles: SPICE node 0. PWR_FLAG:",
        "   rule-check marker, not a part.",
    ], NOTE)
    return sh


# ------------------------------------------------------------------------------------------------ sheet 4
def build_q4():
    sh = Sheet("q4_uart_links", "UART links with 1 kOhm in series", 4,
               ["Circuit of sim/electrical/q4_uart_links.cir",
                "LTspice decks: sim/electrical/ltspice/q4_*.net"])
    P = sh.pin
    y = 45.72
    sh.block(15.24, 17.78, 190.5, 83.82, "Edge: TX pin, 1 kOhm, 100 mm of 28 AWG, RX pin")
    vsrc(sh, "V1", VPWL, 25.4, y + 5.08, "PWL", cir="Vdrv", cap=None,
         fields={"Sim.Params": 'pwl="0 3.3 0.999u 3.3 1.001u 0 20.999u 0 21.001u 3.3 45u 3.3"'})
    sh.show("V1", "Reference", 29.21, y + 3.81, "left", REF)
    sh.show("V1", "Sim.Params", 22.86, y + 20.32, "left", VAL)
    sh.role("TX pin, 3.3 V: one low bit from idle high, 20 us wide", 22.86, y + 24.13)
    hpart(sh, "R1", RES, 45.72, y, "33", cir="Rdrv")
    sh.role("driver, assumed", 45.72, y + 5.715, "center")
    hpart(sh, "R2", RES, 71.12, y, "1k", cir="Rs")
    sh.role("series resistor", 71.12, y + 5.715, "center")
    shunt(sh, "C1", CAP, 91.44, y + 5.08, "2.5p", cir="Cw1")
    hpart(sh, "R3", RES, 111.76, y, "21.3m", cir="Rw")
    sh.place("L1", IND, 134.62, y, ang=90, value="80n", cir="Lw")
    sh.caption("L1", "tb")
    sh.role("100 mm of 28 AWG: C1, R3, L1, C2", 123.19, y + 5.715, "center")
    xs = (154.94, 167.64)
    shunt(sh, "C2", CAP, xs[0], y + 5.08, "2.5p", cir="Cw2")
    shunt(sh, "C3", CAP, xs[1], y + 5.08, "{crx}", cir="Crx")
    sh.role("RX pin, pad and connector", xs[1], y + 17.78, "center")
    sh.wire(P("V1", "1"), P("R1", "1"))
    sh.wire(P("R1", "2"), P("R2", "1"))
    sh.wire(P("R2", "2"), P("R3", "1"))
    sh.wire((91.44, y), P("C1", "1"))
    sh.junction(91.44, y)
    sh.wire(P("R3", "2"), P("L1", "1"))
    sh.wire(P("L1", "2"), (xs[1], y), P("C3", "1"))
    sh.wire((xs[0], y), P("C2", "1"))
    sh.junction(xs[0], y)
    sh.flag("src", 33.02, y)
    sh.flag("t1", 58.42, y)
    sh.flag("w1", 83.82, y)
    sh.flag("w2", 123.19, y)
    sh.flag("rx", 146.05, y)
    # ---- back-feed
    sh.block(15.24, 90.17, 172.72, 194.31, "One board powered: current into the unpowered board through its RX pin")
    for k, y, refs, with_r in (("k", 115.57, ("V2", "R4", "R5", "D1", "R6"), True),
                               ("n", 157.48, ("V3", "R7", None, "D2", "R8"), False)):
        v, rd, rs, d, rl = refs
        sh.text("with the 1 kOhm" if with_r else "no series resistor, for comparison", 22.86, y - 13.97, ROLE,
                italic=True)
        vsrc(sh, v, VDC, 25.4, y + 5.08, "3.3", cir="Vtx" + k)
        sh.role("TX idles high", 29.21, y + 8.89)
        hpart(sh, rd, RES, 45.72, y, "33", cir="Rd" + k)
        sh.wire(P(v, "1"), P(rd, "1"))
        sh.flag(k + "0", 33.02, y)
        if with_r:
            hpart(sh, rs, RES, 71.12, y, "1k", cir="Rsk")
            sh.wire(P(rd, "2"), P(rs, "1"))
            sh.flag("k1", 58.42, y)
            last = P(rs, "2")
        else:
            last = P(rd, "2")
        diode(sh, d, 99.06, y, "DCLAMP", "D" + k)
        sh.caption(d, "tb")
        sh.role("input clamp, assumed", 99.06, y + 5.715, "center")
        shunt(sh, rl, RES, 121.92, y + 5.08, "{rload}", cir="Rl" + k)
        sh.role("load on the unpowered 3.3 V rail", 124.46, y + 13.97)
        sh.wire(last, P(d, "2"))
        sh.wire(P(d, "1"), (121.92, y), P(rl, "1"))
        sh.flag(k + "2", 86.36, y)
        sh.flag(k + "3", 109.22, y)
    sh.pwr_flag(162.56, 187.96)
    # ---- directives and notes
    yd = sh.textblock(196.85, 17.78, 281.94, "SPICE directives", [
        "* input clamp, assumed",
        ".model DCLAMP D(Is=1e-14 N=1 Rs=10)",
        "* RX pin capacitance; rail load",
        ".param crx=7p rload=1k"], NOTE, sim=True)
    sh.textblock(196.85, yd + 5.08, 281.94, "Notes", [
        "1  Elements, values, models and node",
        "   names as in sim/electrical/",
        "   q4_uart_links.cir.",
        "2  One sheet for both links: XIAO to",
        "   the AIO at 115200 baud and XIAO",
        "   to the onboard vision option at",
        "   460800 baud (bit 8.681, 2.170 us).",
        "3  crx: pin 2 pF plus 5 pF stray.",
        "   LTspice runs: crx stepped 2 to",
        "   500 pF, and 2, 5, 7 pF at a",
        "   0.02 ns step; rload stepped 10 Ohm",
        "   to 100 kOhm (R6 and R8 together).",
        "4  Values in SPICE form: k 1e3,",
        "   m 1e-3, u 1e-6, n 1e-9, p 1e-12.",
        "5  Triangles: SPICE node 0.",
        "   PWR_FLAG: rule-check marker.",
    ], NOTE)
    return sh


# ------------------------------------------------------------------------------------------------ sheet 5
def build_q5():
    sh = Sheet("q5_battery_path", "Battery path, cell to the battery pads", 5,
               ["Circuit of sim/electrical/q5_battery_path.cir",
                "LTspice decks: sim/electrical/ltspice/q5_*.net"])
    P = sh.pin
    y = 50.8
    sh.block(15.24, 17.78, 281.94, 88.9,
             "P30B cell, two nickel tabs, cell lead, XT30 pair, 18 AWG pigtail, AIO battery pads")
    vsrc(sh, "V1", VDC, 25.4, y + 5.08, "3.70", cir="Voc")
    sh.role("open circuit", 29.21, y + 8.89)
    hpart(sh, "R1", RES, 45.72, y, "8m", cir="R0")
    sh.role("cell, at once", 45.72, y + 5.715, "center")
    hpart(sh, "R2", RES, 71.12, y, "9m", cir="R1")
    sh.place("C1", CAP, 71.12, y + 10.16, ang=90, value="22.2", cir="C1")
    sh.show("C1", "Reference", 71.12, y + 5.715, "center", REF)
    sh.show("C1", "Value", 71.12, y + 13.335, "center", VAL)
    sh.role("cell, slow part: 0.2 s", 71.12, y + 15.875, "center")
    sh.wire(P("R1", "2"), P("R2", "1"))
    sh.wire((60.96, y), (60.96, y + 10.16), P("C1", "1"))
    sh.wire(P("C1", "2"), (81.28, y + 10.16), (81.28, y))
    sh.junction(60.96, y)
    sh.junction(81.28, y)
    sh.rects.append((19.05, 30.48, 85.09, 73.66))
    sh.text("cell: Molicel INR-18650-P30B", 21.59, 32.385, ROLE, italic=True)
    segs = (("R3", 104.14, "1.371m", "Rtab", "two nickel tabs"),
            ("R4", 132.08, "3.331m", "Rlead", "cell lead"),
            ("R5", 160.02, "2.400m", "Rxt", "XT30 pair, two contacts"),
            ("R6", 187.96, "2.933m", "Rpig", "pigtail, 2 x 70 mm"))
    prev = P("R2", "2")
    for ref, x, val, cir, part in segs:
        hpart(sh, ref, RES, x, y, val, cir=cir)
        sh.role(part, x, y + 5.715, "center")
        sh.wire(prev, P(ref, "1"))
        prev = P(ref, "2")
    xl = 220.98
    bsrc(sh, "B1", xl, y + 5.08, "I = V(idc) + V(sel) * V(istp)", "Bload")
    sh.show("B1", "Reference", xl + 3.81, y + 3.81, "left", REF)
    sh.show("B1", "Value", xl + 3.81, y + 6.35, "left", VAL)
    sh.role("flight board load", xl + 3.81, y + 8.89)
    sh.wire(prev, P("B1", "1"))
    sh.flag("oc", 33.02, y)
    sh.flag("c1", 55.88, y)
    sh.flag("cell", 88.9, y)
    sh.flag("t1", 118.11, y)
    sh.flag("x1", 146.05, y)
    sh.flag("x2", 173.99, y)
    sh.flag("board", 205.74, y)
    sh.wire(P("V1", "1"), P("R1", "1"))
    sh.pwr_flag(271.78, 82.55)
    # ---- load control
    sh.block(15.24, 95.25, 152.4, 194.31, "Load: V(idc) amperes, plus 17 A for 0.5 s when V(sel) = 1")
    y1, y2 = 118.11, 154.94
    vsrc(sh, "V2", VDC, 25.4, y1, "7", cir="Vdc", net="idc")
    sh.role("hover current, A", 29.21, y1 + 3.81)
    vsrc(sh, "V3", VDC, 71.12, y1, "0", cir="Vsel", net="sel")
    sh.role("1: add the step", 74.93, y1 + 3.81)
    vsrc(sh, "V4", VPULSE, 25.4, y2, "PULSE", cir="Vstp", net="istp", cap=None,
         fields={"Sim.Params": "y1=0 y2=17 td=0.1 tr=1m tf=1m tw=0.499 per=5"})
    sh.show("V4", "Reference", 29.21, y2 - 1.27, "left", REF)
    sh.show("V4", "Sim.Params", 29.21, y2 + 1.27, "left", VAL)
    sh.role("step: 7 A to 24 A at 0.1 s, for 0.5 s", 29.21, y2 + 3.81)
    # ---- notes
    sh.textblock(158.75, 95.25, 281.94, "Notes", [
        "1  Elements, values and node names as in",
        "   sim/electrical/q5_battery_path.cir.",
        "2  R1, R2 and C1: the cell, 8 mOhm at once and",
        "   9 mOhm more with a 0.2 s time constant.",
        "3  R4: 20 AWG, 2 x 50 mm, as simulated. The 18 AWG",
        "   lead now used is 2.93 mOhm (electrical.md).",
        "4  LTspice runs: V2 swept 0 to 30 A at V1 = 4.1,",
        "   3.7 and 3.4 V; V1 swept for the 3.30 V and",
        "   3.15 V thresholds at 7, 8.4 and 24 A; the step",
        "   (V3 = 1) at each V1.",
        "5  Values in SPICE form: m 1e-3. Ohm, F, V, A.",
        "6  Triangles: SPICE node 0. PWR_FLAG: rule-check",
        "   marker, not a part.",
    ], NOTE)
    return sh


BUILDS = (build_q1, build_q2, build_q3, build_q4, build_q5)


# ---------------------------------------------------------------------------------------------- file output
def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_wks():
    """KiCad's default drawing sheet, with "Sheet n of 5" in place of the sheet id and no version field."""
    text = f"""(page_layout
  (setup (textsize 1.5 1.5) (linewidth 0.15) (textlinewidth 0.15)
    (left_margin 10) (right_margin 10) (top_margin 10) (bottom_margin 10))
  (rect (comment "rect around the title block") (linewidth 0.15) (start 110 34) (end 2 2))
  (rect (start 0 0 ltcorner) (end 0 0 rbcorner) (repeat 2) (incrx 2) (incry 2))
  (line (start 50 2 ltcorner) (end 50 0 ltcorner) (repeat 30) (incrx 50))
  (tbtext "1" (pos 25 1 ltcorner) (font (size 1.3 1.3)) (repeat 100) (incrx 50))
  (line (start 50 2 lbcorner) (end 50 0 lbcorner) (repeat 30) (incrx 50))
  (tbtext "1" (pos 25 1 lbcorner) (font (size 1.3 1.3)) (repeat 100) (incrx 50))
  (line (start 0 50 ltcorner) (end 2 50 ltcorner) (repeat 30) (incry 50))
  (tbtext "A" (pos 1 25 ltcorner) (font (size 1.3 1.3)) (justify center) (repeat 100) (incry 50))
  (line (start 0 50 rtcorner) (end 2 50 rtcorner) (repeat 30) (incry 50))
  (tbtext "A" (pos 1 25 rtcorner) (font (size 1.3 1.3)) (justify center) (repeat 100) (incry 50))
  (tbtext "Date: %D" (pos 87 6.9))
  (line (start 110 5.5) (end 2 5.5))
  (tbtext "KiCad schematic, simulated in LTspice" (pos 109 4.1))
  (line (start 110 8.5) (end 2 8.5))
  (tbtext "Rev: %R" (pos 24 6.9) (font bold) (justify left))
  (tbtext "Size: %Z" (pos 109 6.9))
  (tbtext "Sheet %S of {N_SHEETS}" (pos 24 4.1))
  (line (start 110 12.5) (end 2 12.5))
  (tbtext "Title: %T" (pos 109 10.7) (font bold italic (size 2 2)))
  (tbtext "File: %F" (pos 109 14.3))
  (line (start 110 18.5) (end 2 18.5))
  (tbtext "Set: PURSUIT-1 electrical circuits" (pos 109 17))
  (tbtext "%Y" (pos 109 20) (font bold))
  (tbtext "%C0" (pos 109 23))
  (tbtext "%C1" (pos 109 26))
  (tbtext "%C2" (pos 109 29))
  (tbtext "%C3" (pos 109 32))
  (line (start 90 8.5) (end 90 5.5))
  (line (start 26 8.5) (end 26 2))
)
"""
    write(os.path.join(HERE, WKS), text)


def write_project(sh):
    root = uidf(sh.key, "root")
    libsyms = [sx(stock_symbol(*lib_id.split(":"))) for lib_id in sh.lib_ids]
    comments = " ".join(f"(comment {i} {q(c)})" for i, c in enumerate(sh.comments, 1))
    body = [f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {q(root)}) '
            f'(paper "A4")',
            f"(title_block (title {q(sh.title)}) (date {q(DATE)}) (rev {q(REV)}) (company {q(COMPANY)}) {comments})",
            "(lib_symbols", *libsyms, ")"]
    parts = sh.emit_parts(root, sh.key)
    body += sh.emit_rest() + parts
    body.append(f'(sheet_instances (path "/" (page "{sh.page}")))')
    body.append("(embedded_fonts no))")
    write(os.path.join(HERE, sh.key + ".kicad_sch"), "\n".join(body) + "\n")
    pro = ('{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 3\n  },\n'
           '  "erc": {\n    "rule_severities": {\n      "isolated_pin_label": "ignore"\n    }\n  },\n'
           '  "schematic": {\n    "page_layout_descr_file": "%s",\n    "legacy_lib_dir": "",\n'
           '    "legacy_lib_list": []\n  },\n'
           '  "sheets": [\n    [\n      "%s",\n      "Root"\n    ]\n  ],\n  "text_variables": {}\n}\n'
           % (sh.key, WKS, root))
    write(os.path.join(HERE, sh.key + ".kicad_pro"), pro)


# --------------------------------------------------------------------------------------------------- checks
def segs_cross(a, b, c, d):
    """Horizontal/vertical segments: 'cross' (interiors), 'touch' (an end on the other), or None."""
    h1, h2 = a[1] == b[1], c[1] == d[1]
    if h1 == h2:
        if h1 and a[1] == c[1] or (not h1 and a[0] == c[0]):
            k = 0 if h1 else 1
            lo1, hi1 = sorted((a[k], b[k]))
            lo2, hi2 = sorted((c[k], d[k]))
            if min(hi1, hi2) - max(lo1, lo2) > 1e-6:
                return "overlap"
        return None
    h, v = ((a, b), (c, d)) if h1 else ((c, d), (a, b))
    hx0, hx1 = sorted((h[0][0], h[1][0]))
    vy0, vy1 = sorted((v[0][1], v[1][1]))
    pt = (v[0][0], h[0][1])
    if hx0 < pt[0] < hx1 and vy0 < pt[1] < vy1:
        return "cross"
    if hx0 <= pt[0] <= hx1 and vy0 <= pt[1] <= vy1:
        return ("touch", pt)
    return None


def check_geometry(sh):
    bad = []
    ws = sh.wires
    for i, (a, b) in enumerate(ws):
        for c, d in ws[i + 1:]:
            r = segs_cross(a, b, c, d)
            if r == "cross":
                bad.append(f"wires cross: {a}-{b} and {c}-{d}")
            elif r == "overlap":
                bad.append(f"wires overlap: {a}-{b} and {c}-{d}")
            elif r:
                pt = r[1]
                ends = sum(pt in seg for seg in ((a, b), (c, d)))
                if ends < 2 and pt not in sh.junctions:
                    bad.append(f"a wire end touches a wire without a junction at {pt}")
    # wire through a body: the segment enters the body box shrunk by 0.1 mm
    for a, b in ws:
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        for ref, bx0, by0, bx1, by1 in sh.bodies:
            if x0 < bx1 - 0.1 and bx0 + 0.1 < x1 + 1e-9 and y0 < by1 - 0.1 and by0 + 0.1 < y1 + 1e-9:
                bad.append(f"wire {a}-{b} runs through the body of {ref}")
            elif x0 == x1 and bx0 + 0.1 < x0 < bx1 - 0.1 and y0 < by1 - 0.1 and by0 + 0.1 < y1:
                bad.append(f"wire {a}-{b} runs through the body of {ref}")
            elif y0 == y1 and by0 + 0.1 < y0 < by1 - 0.1 and x0 < bx1 - 0.1 and bx0 + 0.1 < x1:
                bad.append(f"wire {a}-{b} runs through the body of {ref}")
    # junctions must join three or more items
    ends = {}
    for a, b in ws:
        for p in (a, b):
            ends[p] = ends.get(p, 0) + 1
    for p in sh.parts.values():
        for xy in p["pins"].values():
            ends[xy] = ends.get(xy, 0) + 1
    for j in sh.junctions:
        through = sum(1 for a, b in ws if j not in (a, b) and segs_point(a, b, j))
        if ends.get(j, 0) + 2 * through < 3:
            bad.append(f"junction at {j} joins fewer than three items")
    # outlines and symbols: inside the frame, clear of the title block
    def outside(x0, y0, x1, y1):
        return x0 < 13.5 or x1 > 283.5 or y0 < 13.5 or y1 > 196.5 or (x1 > 176.0 and y1 > 164.5)
    for x0, y0, x1, y1 in sh.rects:
        if outside(x0, y0, x1, y1):
            bad.append(f"outline {x0, y0, x1, y1} leaves the drawing area")
    for ref, x0, y0, x1, y1 in sh.bodies:
        if outside(x0, y0, x1, y1):
            bad.append(f"symbol {ref} leaves the drawing area")
    for a, b in ws:
        if outside(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])):
            bad.append(f"wire {a}-{b} leaves the drawing area")
    # captions and labels
    for i, (la, ax0, ay0, ax1, ay1) in enumerate(sh.boxes):
        for lb, bx0, by0, bx1, by1 in sh.boxes[i + 1:]:
            if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                bad.append(f"captions overlap: '{la}' and '{lb}'")
        lab = la.startswith("label ")
        for a, b in ws:
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            m = -0.05 if lab else 0.3          # a label's own stub ends on its edge
            if ax0 < x1 + m and x0 - m < ax1 and ay0 < y1 + m and y0 - m < ay1:
                if lab and (abs(a[0] - ax0) < 1e-6 or abs(b[0] - ax0) < 1e-6 or abs(a[0] - ax1) < 1e-6
                            or abs(b[0] - ax1) < 1e-6) and y0 == y1:
                    continue
                bad.append(f"caption '{la}' lies on the wire {a} {b}")
        for ref, x0, y0, x1, y1 in sh.bodies:
            if ax0 < x1 and x0 < ax1 and ay0 < y1 and y0 < ay1:
                bad.append(f"caption '{la}' lies on the body of {ref}")
        if ax0 < 13.5 or ax1 > 283.5 or ay0 < 13.5 or ay1 > 196.5 or (ax1 > 176.0 and ay1 > 164.5):
            bad.append(f"caption '{la}' leaves the drawing area")
    return bad


def segs_point(a, b, p):
    x0, x1 = sorted((a[0], b[0]))
    y0, y1 = sorted((a[1], b[1]))
    return x0 <= p[0] <= x1 and y0 <= p[1] <= y1


# ------------------------------------------------------------------------------------- netlist comparison
SUFFIX = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def num(s, params=None):
    s = s.strip().lower()
    if params is not None and s.startswith("{") and s.endswith("}"):
        return num(params[s[1:-1].strip()], params)
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmunpf])?[a-z]*", s)
    if not m:
        raise ValueError(f"not a number: {s}")
    return float(m.group(1)) * SUFFIX.get(m.group(2), 1.0)


def cards(text, ngspice):
    """Element, model and param cards of a netlist (title line, comments and the .control block left out)."""
    out = []
    lines = text.splitlines()
    if ngspice:
        lines = lines[1:]                               # an ngspice deck's first line is its title
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("*"):
            continue
        if s.lower().startswith(".control"):
            break
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
            continue
        out.append(s)
    return out


def netlist(text, ngspice):
    elems, models, params = {}, {}, {}
    for c in cards(text, ngspice):
        lc = c.lower()
        if lc.startswith(".model"):
            m = re.match(r"\.model\s+(\S+)\s+(\w+)\s*\((.*)\)\s*$", c, re.I)
            models[m.group(1).lower()] = (m.group(2).lower(),
                                          {k.lower(): num(v) for k, v in re.findall(r"(\w+)\s*=\s*([^\s=]+)", m.group(3))})
        elif lc.startswith(".param"):
            for k, v in re.findall(r"(\w+)\s*=\s*(\S+)", c[6:]):
                params[k.lower()] = v
        elif lc.startswith("."):
            continue
        else:
            t = c.split()
            k = 4 if t[0][0].upper() in "GE" else 2
            elems[t[0].lower()] = (t[1:1 + k], " ".join(t[1 + k:]))
    return elems, models, params


def source_value(s, params):
    """(dc, function, numbers) of an independent source's value text."""
    s = s.strip()
    m = re.match(r"(?i)^(?:dc\s+)?([^\s(]+)?\s*(pwl|pulse)?\s*\((.*)\)\s*$", s)
    if m and m.group(2):
        dc = num(m.group(1), params) if m.group(1) and m.group(1).lower() != "dc" else 0.0
        return dc, m.group(2).lower(), [num(x, params) for x in m.group(3).split()]
    m = re.match(r"(?i)^(pwl|pulse)\s*\((.*)\)\s*$", s)
    if m:
        return 0.0, m.group(1).lower(), [num(x, params) for x in m.group(2).split()]
    t = s.split()
    if t and t[0].lower() == "dc":
        t = t[1:]
    return num(t[0], params), None, []


def same(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def compare_netlists(sh, kicad_text, cir_text):
    """Differences between the KiCad export and the ngspice netlist; empty when they match."""
    ke, km, kp = netlist(kicad_text, False)
    ce, cm, cp = netlist(cir_text, True)
    bad = []
    seen = set()
    for ref, cname in sh.cirmap.items():
        kn, kv = ke.get(ref.lower(), (None, None))
        if kn is None:
            bad.append(f"{ref}: not in the KiCad netlist")
            continue
        cn, cv = ce.get(cname.lower(), (None, None))
        if cn is None:
            bad.append(f"{ref}: {cname} not in the ngspice netlist")
            continue
        seen.add(cname.lower())
        if [x.lower() for x in kn] != [x.lower() for x in cn]:
            bad.append(f"{ref} ({cname}): nodes {kn} against {cn}")
        t = ref[0].upper()
        try:
            if t in "RCL":
                ok = same(num(kv.split()[0], kp), num(cv.split()[0], cp))
            elif t == "D":
                ok = kv.split()[0].lower() == cv.split()[0].lower()
            elif t in "VI":
                a, b = source_value(kv, kp), source_value(cv, cp)
                ok = same(a[0], b[0]) and a[1] == b[1] and len(a[2]) == len(b[2]) and all(
                    same(x, y) for x, y in zip(a[2], b[2]))
            elif t == "G":
                ok = same(num(kv, kp), num(cv, cp))
            elif t == "B":
                ok = re.sub(r"\s+", "", kv).lower() == re.sub(r"\s+", "", cv).lower()
            else:
                ok = False
        except (ValueError, KeyError) as e:
            ok = False
            bad.append(f"{ref} ({cname}): {e}")
        if not ok:
            bad.append(f"{ref} ({cname}): value '{kv}' against '{cv}'")
    for cname in ce:
        if cname not in seen:
            bad.append(f"{cname}: in the ngspice netlist but not on the sheet")
    extra = set(ke) - {r.lower() for r in sh.cirmap}
    for e in sorted(extra):
        bad.append(f"{e}: in the KiCad netlist but not mapped to the ngspice netlist")
    for name, (typ, ps) in cm.items():
        if name not in km:
            bad.append(f"model {name}: missing from the KiCad netlist")
            continue
        kt, kps = km[name]
        if kt != typ or set(kps) != set(ps) or any(not same(kps[k], ps[k]) for k in ps):
            bad.append(f"model {name}: {kps} against {ps}")
    for name in km:
        if name not in cm:
            bad.append(f"model {name}: in the KiCad netlist only")
    return bad


# ----------------------------------------------------------------------------------------------------- run
def cli(*args):
    """Run kicad-cli and stop on a non-zero exit code. Fontconfig chatter from the system is dropped."""
    r = subprocess.run([KICAD_CLI, *args], capture_output=True, text=True)
    msg = "\n".join(ln for ln in (r.stdout + r.stderr).splitlines() if "Fontconfig" not in ln).strip()
    if r.returncode != 0:
        sys.exit(f"kicad-cli {' '.join(args)}\n{msg}\nexit code {r.returncode}")
    return msg


def run_cli(sh):
    sch = os.path.join(HERE, sh.key + ".kicad_sch")
    tag = "sch_" + sh.key.split("_")[0]
    os.makedirs(os.path.join(HERE, "netlists"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "erc"), exist_ok=True)
    # KiCad reads the file and saves it in its own format: a file it cannot load stops the run here
    cli("sch", "upgrade", "--force", sch)
    # the rule check is a gate: any error or warning ends the run with a non-zero exit code
    print(cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o",
              os.path.join(HERE, "erc", sh.key + ".rpt"), sch).splitlines()[0])
    net = os.path.join(HERE, "netlists", sh.key + ".cir")
    msg = cli("sch", "export", "netlist", "--format", "spice", "-o", net, sch)
    if "error" in msg.lower():
        sys.exit(f"{sh.key}: netlist export says: {msg}")
    wks = ("--drawing-sheet", os.path.join(HERE, WKS))
    look = ("--theme", "KiCad Default", "--no-background-color")
    cli("sch", "export", "pdf", *wks, *look, "-o", os.path.join(FIG, tag + ".pdf"), sch)
    with tempfile.TemporaryDirectory() as tmp:
        cli("sch", "export", "svg", *wks, *look, "-o", tmp, sch)
        shutil.copyfile(os.path.join(tmp, sh.key + ".svg"), os.path.join(FIG, tag + ".svg"))
    for junk in (sh.key + ".kicad_prl", "fp-info-cache"):
        if os.path.exists(os.path.join(HERE, junk)):
            os.remove(os.path.join(HERE, junk))
    with open(net, encoding="utf-8") as f:
        ktext = f.read()
    with open(os.path.join(EL, sh.key + ".cir"), encoding="utf-8") as f:
        ctext = f.read()
    return compare_netlists(sh, ktext, ctext)


def main():
    os.makedirs(FIG, exist_ok=True)
    write_wks()
    problems = 0
    for build in BUILDS:
        sh = build()
        write_project(sh)
        bad = check_geometry(sh)
        for b in bad:
            print(f"LAYOUT {sh.key}: {b}")
        problems += len(bad)
        if "--no-cli" not in sys.argv:
            diff = run_cli(sh)
            for d in diff:
                print(f"NETLIST {sh.key}: {d}")
            problems += len(diff)
            print(f"{sh.key}: {len(sh.cirmap)} elements, netlist {'matches' if not diff else 'DIFFERS'}")
    if problems:
        sys.exit(f"{problems} problems")


if __name__ == "__main__":
    main()
