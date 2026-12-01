#!/usr/bin/env python3
"""PURSUIT-1 wiring sheet, final build (rev E, 30 Nov 2026): generator for the KiCad 10 project in this folder.

Writes next to this file
    pursuit1_wiring.kicad_pro, pursuit1_wiring.kicad_sch, pursuit1_wiring.kicad_sym, sym-lib-table,
    pursuit1_wiring.kicad_wks (the drawing sheet: frame and title block),
    erc.rpt (kicad-cli sch erc), pursuit1_wiring.net (kicad-cli sch export netlist),
    joints.json, joints.md (joints.py, from the netlist),
    wiring_v5.pdf, wiring_v5.png, wiring_v5.svg, wiring_v5_bw.pdf (kicad-cli sch export, default colour theme, white
    page; the PNG from the PDF with pdftoppm).
The figures go to this folder unless --fig-dir names another one. Revisions B and C (wiring_v2.*, wiring_v3.*, the
hand-wired build of 22 Nov) and D (wiring_v4.*, carrier release d) stay beside them as the record.

The sheet is a design drawing of the final build: one A4 landscape sheet. The carrier board (rev A, release e) is one
dashed block. Inside it the parts and their copper follow hardware/carrier/design.py, the carrier's single source of
truth; outside it every wire is a hand-made lead, a bought lead or a part's own lead. Pads, plugs and sockets are drawn
as through symbols (the same number on both faces is one contact), so a lead and the copper meet on one net.
Connections follow docs/deploy/DEPLOY_CORE.md section 4 and docs/review/PCB_SPEC_2026-11-22.md sections 3, 5, 6, 7
and 11. There is no rear range sensor and no status light: the carrier has no pads for them.

Usage:   python3 gen_wiring.py                    needs kicad-cli 10 (KICAD_CLI overrides the path)
         python3 gen_wiring.py --no-cli           write the KiCad files only
         python3 gen_wiring.py --fig-dir DIR      write the PDF and SVG figures to DIR

Rules the checks in main() enforce: every pin and wire end sits on the 1.27 mm connection grid, no two wires
cross, no caption lies on another caption, on a wire or on a symbol body, every fitted part names its docs/BOM.csv
line, and every carrier pin drawn here sits on the same net as in design.py, with no carrier net split or joined.
"""
import csv
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

# ------------------------------------------------------------------------------------------------ settings
NAME = "pursuit1_wiring"
LIB = NAME                                   # nickname of the project symbol library
TITLE = "Wiring, final build"
REV = "E"
DATE = "2026-11-30"
COMPANY = "Paing Hein Htet"
FIG_STEM = "wiring_v5"

CARRIER_LINE = "Carrier PCB rev A"           # start of the BOM.csv line of every part placed on the carrier

# Value of each part, and the start of the docs/BOM.csv line it comes from (kept on the part as the hidden field
# "BOM"; main() reports any that no longer match the file). An empty BOM start is allowed only for a part outside
# the BOM (in_bom no), such as an antenna supplied with its board or a wire pad, which is copper.
PARTS = {
    "U1": ("BetaFPV Matrix 1S G4 4IN1", "BetaFPV Matrix 1S G4 4IN1 flight board"),
    "M": ("RCinpower GTS V3 1003 18000KV", "RCinPower GTS V3 1003, 18000KV"),
    "U2": ("Seeed XIAO ESP32-S3", "Seeed XIAO ESP32-S3, plain, headers fitted"),
    "U3": ("MATEK 3901-L0X flow and range", "MATEK 3901-L0X flow and range sensor"),
    "U4": ("MaixCAM Lite, GC4653", "Sipeed MaixCAM Lite with GC4653"),
    "U5": ("Pololu 3417, VL53L5CX", "Pololu 3417 VL53L5CX carrier"),
    "BT": ("GNB 1050 mAh 1S LiHV", "GNB 1050 mAh 1S 60C LiHV, A30 cabled"),
    "A30": ("A30 pair", "A30-F 80 mm 20 AWG pigtail"),
    "F": ("20 A", CARRIER_LINE),
    "C": ("330 uF", CARRIER_LINE),
    "C5": ("220 pF", CARRIER_LINE),
    "D1": ("B5817W", CARRIER_LINE),
    "Q10": ("AO3401A", CARRIER_LINE),
    "QPNP": ("MMBT3906", CARRIER_LINE),
    "R680": ("680 Ohm", CARRIER_LINE),
    "R3k3": ("3.3 kOhm", CARRIER_LINE),
    "F4": ("BRIDGED", ""),                   # a copper bridge across an empty 0603 site: no part
    "R1k": ("1 kOhm", CARRIER_LINE),
    "R2k": ("2 kOhm", CARRIER_LINE),
    "JP2": ("open", ""),
    "X": ("1 x 7 socket", CARRIER_LINE),
    "SH": ("SH 4P", CARRIER_LINE),
    "AE1": ("ELRS antenna", ""),
    "AE2": ("Wi-Fi antenna", ""),
}

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CARRIER_DESIGN = os.path.join(REPO, "hardware", "carrier", "design.py")
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
KLIB = os.environ.get("KICAD10_SYMBOL_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")

G = 1.27               # KiCad connection grid, mm
OY = 0.0               # the whole drawing is moved down by this much on the sheet (a multiple of G)
PIN_TXT = 1.778        # pin names
TXT = 1.778            # values, notes
REF_TXT = 2.032        # reference designators
SMALL = 1.27           # contact numbers, power port captions
LBL = 1.524            # wire labels, pad names, small captions
PIN_LEN = 2.54
WKS = NAME + ".kicad_wks"
NBSP = "\u00a0"        # KiCad turns a plain space in a pin name into an underscore; this one draws as a space
NS = uuid.UUID("5f0c1d1e-6f0a-4b61-9d36-1f2b5c1a7e10")


def g(k):
    """k grid steps, in mm."""
    return round(k * G, 4)


def uid(key):
    return str(uuid.uuid5(NS, NAME + ":" + key))


def n(v):
    """A number the way KiCad writes it."""
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def on_grid(v):
    return abs(v / G - round(v / G)) < 1e-6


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


def pins_of(tree):
    """{number: (x, y)} connection points in library coordinates (Y up)."""
    pins = {}

    def walk(node):
        if isinstance(node, list):
            if node and node[0] == "pin" and child(node, "at") is not None:
                at = child(node, "at")
                pins[child(node, "number")[1].strip('"')] = (float(at[1]), float(at[2]))
            for c in node:
                walk(c)

    walk(tree)
    return pins


_stock_cache = {}


def stock_symbol(lib, name):
    """A KiCad library symbol, copied token for token so the sheet's copy matches the library."""
    key = (lib, name)
    if key not in _stock_cache:
        with open(os.path.join(KLIB, lib + ".kicad_sym"), encoding="utf-8") as f:
            tree, _ = parse(tokenize(f.read()))
        for node in tree:
            if isinstance(node, list) and node and node[0] == "symbol" and node[1] == f'"{name}"':
                assert child(node, "extends") is None, f"{lib}:{name} is a derived symbol"
                node = list(node)
                node[1] = f'"{lib}:{name}"'
                _stock_cache[key] = node
                break
        else:
            raise KeyError(f"{lib}:{name}")
    return _stock_cache[key]


# ------------------------------------------------------------------------------------------ project symbols
def font(size, bold=False):
    return f"(font (size {n(size)} {n(size)}){' (bold yes)' if bold else ''})"


def lib_prop(name, value, x=0, y=0, size=SMALL, hide=True):
    h = " (hide yes)" if hide else ""
    return (f"(property {q(name)} {q(value)} (at {n(x)} {n(y)} 0) (show_name no) (do_not_autoplace no){h} "
            f"(effects {font(size)}))")


class Sym:
    """One project symbol: a body (rectangle, circle or square) with pins on its sides.

    A pin has a number (what the netlist sees) and a key (how the sheet finds its end). A through symbol (a pad,
    plug, socket or connector pair) has a pin on each face of a contact and lists the two in a jumper pin group:
    KiCad joins a group into one contact, so the lead and the copper sit on one net."""

    def __init__(self, name, prefix, half_w, top, bottom, descr, body="rect", jumpers=False, hide_names=False,
                 fill="background"):
        self.name, self.prefix, self.half_w, self.top, self.bottom, self.descr = name, prefix, half_w, top, bottom, descr
        self.body, self.jumpers, self.hide_names, self.fill = body, jumpers, hide_names, fill
        self.groups = []      # jumper pin groups: pin numbers joined inside the part
        self.pins = []        # (number, name, electrical type, side, position along the side, key, length, font)
        self.gfx = []         # extra body graphics, library coordinates
        self.texts = []       # (text, x, y, size) drawn in the body

    def pin(self, number, name, etype, side, pos, key=None, length=PIN_LEN, size=PIN_TXT):
        self.pins.append((number, name, etype, side, pos, key or number, length, size))
        return self

    def text(self, s, x, y, size=SMALL):
        self.texts.append((s, x, y, size))
        return self

    def pin_at(self, side, pos, length):
        if side == "L":
            return -(self.half_w + length), pos, 0
        if side == "R":
            return self.half_w + length, pos, 180
        if side == "T":
            return pos, self.top + length, 270
        return pos, self.bottom - length, 90

    def pin_xy(self):
        return {key: self.pin_at(side, pos, length)[:2] for _n, _m, _e, side, pos, key, length, _s in self.pins}

    def numbers(self):
        """Pin numbers in drawing order, each once."""
        out = []
        for number, *_rest in self.pins:
            if number not in out:
                out.append(number)
        return out

    def sexpr(self, qualified):
        nm = f"{LIB}:{self.name}" if qualified else self.name
        names = "(pin_names (offset 1.016) (hide yes))" if self.hide_names else "(pin_names (offset 1.016))"
        o = [f"(symbol {q(nm)}", "(pin_numbers (hide yes))", names,
             "(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) "
             "(duplicate_pin_numbers_are_jumpers no)"
             + ("" if not self.groups else
                " (jumper_pin_groups " + " ".join("(" + " ".join(q(p) for p in grp) + ")" for grp in self.groups) + ")"),
             lib_prop("Reference", self.prefix, 0, self.top + 2.54, REF_TXT, hide=False),
             lib_prop("Value", self.name, 0, self.bottom - 2.54, TXT, hide=False),
             lib_prop("Footprint", ""), lib_prop("Datasheet", ""), lib_prop("Description", self.descr),
             f"(symbol {q(self.name + '_0_1')}"]
        stroke = "(stroke (width 0.254) (type default))"
        fill = f"(fill (type {self.fill}))"
        if self.body == "rect":
            o.append(f"(rectangle (start {n(-self.half_w)} {n(self.top)}) (end {n(self.half_w)} {n(self.bottom)}) "
                     f"{stroke} {fill})")
        elif self.body == "circle":
            o.append(f"(circle (center 0 0) (radius {n(self.half_w)}) {stroke} {fill})")
        o.extend(self.gfx)
        for s, x, y, size in self.texts:
            o.append(f"(text {q(s)} (at {n(x)} {n(y)} 0) (effects {font(size)}))")
        o.append(")")
        o.append(f"(symbol {q(self.name + '_1_1')}")
        for number, name, etype, side, pos, _key, length, size in self.pins:
            x, y, a = self.pin_at(side, pos, length)
            assert on_grid(x) and on_grid(y), (self.name, number, x, y)
            o.append(f"(pin {etype} line (at {n(x)} {n(y)} {a}) (length {n(length)}) "
                     f"(name {q(name.replace(' ', NBSP))} (effects {font(size)})) "
                     f"(number {q(number)} (effects {font(SMALL)})))")
        o.append(")")
        o.append("(embedded_fonts no))")
        return "\n".join(o)


def gline(x0, y0, x1, y1, w=0.254):
    return (f"(polyline (pts (xy {n(x0)} {n(y0)}) (xy {n(x1)} {n(y1)})) (stroke (width {n(w)}) (type default)) "
            "(fill (type none)))")


def through(name, prefix, descr, contacts, faces, side_a, side_b, positions, inner="a", tag="L", marks=None,
            half=1.27, end=1.27):
    """A pad, plug, socket or connector pair drawn as a strip of contacts with a face on each side.

    contacts lists the contact numbers and positions their places along the strip (library units: Y up for a
    vertical strip, X for a horizontal one). faces maps a face ('a' or 'b') to the contacts that have a pin on that
    face; face a is on side_a ('L' or 'T'), face b on side_b ('R' or 'B'). The pin on the inner face (toward the
    carrier copper) carries the contact number itself, as in the carrier netlist; the pin on the other face carries
    the number and `tag` (L for a lead, X for the XIAO, P for a pack). A pin's key is its contact number plus its
    face, e.g. '3a'. The contact number (or its mark) is written in the strip."""
    vertical = side_a in "LR"
    lo, hi = min(positions) - end, max(positions) + end
    if vertical:
        s = Sym(name, prefix, half, hi, lo, descr, hide_names=True)
    else:
        s = Sym(name, prefix, (hi - lo) / 2, half, -half, descr, hide_names=True)
        assert abs(hi + lo) < 1e-9, "a horizontal strip is centred on its origin"
    for c, pos in zip(contacts, positions):
        group = []
        for face, side in (("a", side_a), ("b", side_b)):
            if c in faces.get(face, ()):
                number = c if face == inner else c + tag
                s.pin(number, "", "passive", side, pos, key=c + face)
                group.append(number)
        if len(group) == 2:
            s.groups.append(group)
        mark = (marks or {}).get(c, c)
        s.text(mark, 0, pos) if vertical else s.text(mark, pos, 0)
    return s


# XIAO header rows, library Y, top to bottom: one resistor length apart, so R9 fits between 3V3 and SDA
XROWS = [22.86, 15.24, 7.62, 0.0, -7.62, -15.24, -22.86]


def project_symbols():
    syms = {}

    # --- U1 flight board: motor pads on the sides, battery, 5 V and UART pads on the bottom edge, ELRS on top
    s = Sym("Matrix_1S_G4_4IN1", "U", 29.21, 10.16, -10.16,
            "BetaFPV Matrix 1S G4 4IN1 flight board (no video transmitter): the pads this build uses. Its GND pad "
            "takes no wire: ground returns on the factory battery lead only")
    for i, ph in enumerate("ABC"):
        s.pin(f"M4{ph}", f"M4 {ph}", "passive", "L", 7.62 - 2.54 * i)
        s.pin(f"M3{ph}", f"M3 {ph}", "passive", "L", -2.54 - 2.54 * i)
        s.pin(f"M2{ph}", f"M2 {ph}", "passive", "R", 7.62 - 2.54 * i)
        s.pin(f"M1{ph}", f"M1 {ph}", "passive", "R", -2.54 - 2.54 * i)
    s.pin("BAT+", "BAT+", "passive", "B", -17.78)
    s.pin("BAT-", "BAT-", "passive", "B", -10.16)
    s.pin("5V", "5V", "power_out", "B", 0)
    s.pin("TX", "TX", "output", "B", 15.24, size=1.397)
    s.pin("RX", "RX", "input", "B", 17.78, size=1.397)
    s.pin("ELRS", "ELRS", "passive", "T", 0)
    syms["U1"] = s

    s = Sym("Motor_GTS_V3_1003", "M", 2.54, 3.81, -3.81, "RCinpower GTS V3 1003 18000KV motor: three phase leads")
    for i, ph in enumerate("ABC"):
        s.pin(ph, ph, "passive", "R", 2.54 - 2.54 * i)
    syms["M"] = s

    # --- U2 companion, header pins in socket order: the D0 to D6 row on the left (in X2), the 5V row on the right
    s = Sym("XIAO_ESP32-S3", "U", 12.7, 27.94, -27.94,
            "Seeed XIAO ESP32-S3 (plain, headers fitted): 14 header pins in the carrier's sockets X1 and X2, and the "
            "U.FL antenna socket")
    left = [("D0", "D0", "output"), ("D1", "D1 RX", "input"), ("D2", "D2", "bidirectional"),
            ("D3", "D3 TX", "output"), ("D4", "D4 RX", "input"), ("D5", "D5 SCL", "bidirectional"),
            ("D6", "D6", "bidirectional")]
    right = [("5V", "5V", "passive"), ("GND", "GND", "power_in"), ("3V3", "3V3", "power_out"),
             ("D10", "D10 SDA", "bidirectional"), ("D9", "D9 RX", "input"), ("D8", "D8 TX", "output"),
             ("D7", "D7", "bidirectional")]
    for y, (num, nm, et) in zip(XROWS, left):
        s.pin(num, nm, et, "L", y)
    for y, (num, nm, et) in zip(XROWS, right):
        s.pin(num, nm, et, "R", y)
    s.pin("ANT", "ANT", "passive", "T", 0)
    syms["U2"] = s

    # --- the XIAO's sockets on the carrier: face a on the left, face b on the right
    syms["X2"] = through("Socket_X2", "X", "Carrier X2: 1 x 7 socket, XIAO D0 to D6 row",
                         [str(i) for i in range(1, 8)], {"a": ["2", "4", "5", "6"], "b": ["2", "4", "5", "6"]},
                         "L", "R", XROWS, inner="a", tag="X", end=2.54)
    syms["X1"] = through("Socket_X1", "X", "Carrier X1: 1 x 7 socket, XIAO 5V row",
                         [str(i) for i in range(7, 0, -1)], {"a": list("765432"), "b": list("765432")},
                         "L", "R", XROWS, inner="b", tag="X", end=2.54)

    # --- plugs on the carrier, mouths up: face a the lead, face b the copper. Pin 1 ground, pin 2 its supply
    four = ["1", "2", "3", "4"]
    pos4 = [-3.81, -1.27, 1.27, 3.81]
    syms["J3"] = through("SH4_J3_FC", "J", "Carrier J3, JST-SH 4P: Matrix UART. Lead wires 1 and 2 cut",
                         four, {"a": ["3", "4"], "b": four}, "T", "B", pos4, inner="b")
    syms["J5"] = through("SH4_J5_FLOW", "J", "Carrier J5, JST-SH 4P: flow sensor. Lead wire 4 cut",
                         four, {"a": ["1", "2", "3"], "b": four}, "T", "B", pos4, inner="b")
    syms["J6"] = through("SH4_J6_MAIX", "J", "Carrier J6, JST-SH 4P: MaixCAM", four, {"a": four, "b": four},
                         "T", "B", pos4, inner="b")

    # --- a mated A30 pair: face a the pack's own lead, face b the A30-F pigtail
    syms["A30"] = through("A30_pair", "J", "A30 male on the pack lead, mated with an A30-F pigtail",
                          ["1", "2"], {"a": ["1", "2"], "b": ["1", "2"]}, "T", "B", [-1.27, 1.27],
                          inner="b", tag="P", marks={"1": "+", "2": "-"})
    syms["A30m"] = through("A30_pair_rev", "J", "A30 male on the pack lead, mated with an A30-F pigtail",
                           ["2", "1"], {"a": ["1", "2"], "b": ["1", "2"]}, "T", "B", [-1.27, 1.27],
                           inner="b", tag="P", marks={"1": "+", "2": "-"})

    # --- F4: a 0603 fuse site closed by its copper bridge, so its two pads are one contact here
    s = Sym("Site_0603_bridged", "F", 2.54, 1.016, -1.016,
            "0603 fuse site on the carrier, not fitted, closed by a copper bridge: cut it and fit a 2 A fuse to isolate "
            "the branch", body="none", hide_names=True, fill="none")
    s.pin("1", "", "passive", "L", 0)
    s.pin("2", "", "passive", "R", 0)
    for x0, x1 in ((-2.54, -1.016), (1.016, 2.54)):                  # two bare pads and the copper between them
        s.gfx.append(f"(rectangle (start {n(x0)} 1.016) (end {n(x1)} -1.016) (stroke (width 0.254) (type default)) "
                     "(fill (type none)))")
    s.gfx.append(gline(-1.016, 0, 1.016, 0, 0.762))
    s.groups.append(["1", "2"])
    syms["F4"] = s

    # --- hand-solder pads: a lead lands on top, the copper leaves underneath
    for key, body in (("WP", "circle"), ("WPsq", "rect")):
        s = Sym("Wire_pad" + ("_square" if body == "rect" else ""), "WP", 0.889, 0.889, -0.889,
                "Plated hand-solder pad on the carrier: a lead lands on 1L, the copper leaves 1", body=body,
                hide_names=True, fill="none")
        s.pin("1L", "", "passive", "T", 0, key="1a", length=1.651)
        s.pin("1", "", "passive", "B", 0, key="1b", length=1.651)
        s.groups.append(["1L", "1"])
        syms[key] = s

    # --- modules: their lead pads on the bottom edge, in the order of the carrier contacts below them
    s = Sym("MATEK_3901-L0X", "U", 7.62, 3.81, -3.81, "MATEK 3901-L0X optical flow and range sensor: GND, 5V, TX, RX")
    for x, (num, et) in zip(pos4, (("GND", "power_in"), ("5V", "power_in"), ("TX", "output"), ("RX", "input"))):
        s.pin(num, num, et, "B", x, size=1.397)
    syms["U3"] = s

    s = Sym("MaixCAM_Lite", "U", 7.62, 3.81, -3.81,
            "Sipeed MaixCAM Lite (SG2002): GND, 5 V input, A18 RX and A19 TX; the GC4653 camera plugs into its camera "
            "connector")
    for x, (num, nm, et) in zip(pos4, (("GND", "GND", "power_in"), ("5V", "5V", "passive"),
                                       ("RX", "A18", "input"), ("TX", "A19", "output"))):
        s.pin(num, nm, et, "B", x, size=1.397)
    syms["U4"] = s

    s = Sym("Pololu_3417_VL53L5CX", "U", 13.97, 3.81, -3.81,
            "Pololu 3417 VL53L5CX carrier, 13 x 18 mm, regulator and level shifters on the carrier: VIN, GND, SDA, "
            "SCL wired; VDD, LPn, INT and I2C_RST left unwired")
    for i, (num, et) in enumerate((("GND", "power_in"), ("VIN", "power_in"), ("SDA", "bidirectional"),
                                   ("SCL", "input"))):
        s.pin(num, num, et, "B", -11.43 + 7.62 * i)
    syms["U5"] = s

    s = Sym("GNB_1050_1S", "BT", 3.81, 3.81, -3.81, "GNB 1050 mAh 1S 60C LiHV pack with its A30 male lead")
    s.pin("+", "", "power_out", "B", -1.27)
    s.pin("-", "", "passive", "B", 1.27)
    s.gfx.append(gline(-2.54, 1.016, 2.54, 1.016, 0.254))           # long plate: positive
    s.gfx.append(gline(-1.27, -0.508, 1.27, -0.508, 0.6))           # short plate: negative
    syms["BT"] = s
    s = Sym("GNB_1050_1S_rev", "BT", 3.81, 3.81, -3.81, "GNB 1050 mAh 1S 60C LiHV pack with its A30 male lead")
    s.pin("-", "", "passive", "B", -1.27)
    s.pin("+", "", "power_out", "B", 1.27)
    s.gfx.extend(syms["BT"].gfx)
    syms["BTm"] = s
    return syms


# --------------------------------------------------------------------------------------------- sheet model
def tw(s, size):
    """Estimated width of a KiCad stroke-font string (measured: about 0.86 x size per character)."""
    return max(len(ln) for ln in s.split("\n")) * size * 0.86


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


class Sheet:
    """Everything is stored in drawing coordinates; OY is added when the file is written."""

    def __init__(self, syms):
        self.syms = syms
        self.lib_ids = []          # in order of first use, for lib_symbols
        self.parts = {}            # ref -> dict
        self.wires = []            # ((x0, y0), (x1, y1))
        self.junctions = set()
        self.ncs = []
        self.labels = []           # (name, x, y): local net labels, text above the wire, reading left to right
        self.texts = []            # (string, x, y, size, justify)
        self.rects = []
        self.boxes = []            # (label, x0, y0, x1, y1): captions, for the overlap check
        self.bodies = []           # (ref, x0, y0, x1, y1): symbol bodies
        self.npwr = self.nflg = 0

    # -- symbols
    def place(self, ref, lib_id, x, y, ang=0, mirror=None, key=None, value=None, dnp=False, in_bom=True):
        x, y = round(x, 4), round(y, 4)
        assert on_grid(x) and on_grid(y), (ref, x, y)
        if lib_id not in self.lib_ids:
            self.lib_ids.append(lib_id)
        lib, name = lib_id.split(":")
        if lib == LIB:
            s = next(s for s in self.syms.values() if s.name == name)
            lp = s.pin_xy()
            corners = [xform(cx, cy, ang, mirror) for cx in (-s.half_w, s.half_w) for cy in (s.top, s.bottom)]
            self.bodies.append((ref, x + min(c[0] for c in corners), y + min(c[1] for c in corners),
                                x + max(c[0] for c in corners), y + max(c[1] for c in corners)))
        else:
            lp = pins_of(stock_symbol(lib, name))
        pins = {}
        for num, (px, py) in lp.items():
            dx, dy = xform(px, py, ang, mirror)
            pins[num] = (round(x + dx, 4), round(y + dy, 4))
            assert on_grid(pins[num][0]) and on_grid(pins[num][1]), (ref, num, pins[num])
        val, bom = PARTS[key] if key else (value, "")
        numbers = s.numbers() if lib == LIB else list(lp)
        self.parts[ref] = dict(lib_id=lib_id, x=x, y=y, ang=ang, mirror=mirror, value=val, bom=bom, dnp=dnp,
                               in_bom=in_bom, pins=pins, numbers=numbers, ref_at=None, val_at=None, extra=[])
        return pins

    def pin(self, ref, num):
        return self.parts[ref]["pins"][num]

    def caption(self, ref, x, y, just="left", value_dy=None, value_x=None, value_just=None, ref_size=REF_TXT,
                val_size=TXT, show_value=True, show_ref=True):
        """Reference at (x, y). The value follows on the same line, or sits value_dy below (or above) it."""
        p = self.parts[ref]
        if not show_ref:
            p["ref_at"], p["val_at"] = None, (x, y, just, val_size)
        elif not show_value:
            p["ref_at"], p["val_at"] = (x, y, just, ref_size), None
        elif value_dy is not None:
            p["ref_at"] = (x, y, just, ref_size)
            p["val_at"] = (x if value_x is None else value_x, y + value_dy, value_just or just, val_size)
        else:
            wr, wv, gap = tw(ref, ref_size), tw(p["value"], val_size), 1.3
            x0 = {"left": x, "right": x - wr - gap - wv, "center": x - (wr + gap + wv) / 2}[just]
            p["ref_at"] = (x0, y, "left", ref_size)
            p["val_at"] = (x0 + wr + gap, y, "left", val_size)

    def _field(self, p, name, value, at):
        if at is None:
            return (f"(property {q(name)} {q(value)} (at {n(p['x'])} {n(p['y'] + OY)} 0) (hide yes) (show_name no) "
                    f"(do_not_autoplace no) (effects {font(SMALL)}))")
        fa, flip = FIELD_RULE[(p["ang"], p["mirror"])]
        x, y, just, size = at
        w = tw(value, size)
        x0 = {"left": x, "right": x - w, "center": x - w / 2}[just]
        self.boxes.append((f"{name} {value}", x0, y - size * 0.62, x0 + w, y + size * 0.62))
        stored = {"left": "right", "right": "left"}.get(just, just) if flip else just
        j = "" if stored == "center" else f" (justify {stored})"
        return (f"(property {q(name)} {q(value)} (at {n(x)} {n(y + OY)} {fa}) (show_name no) (do_not_autoplace no) "
                f"(effects {font(size)}{j}))")

    def emit_parts(self, root):
        out = []
        for ref, p in self.parts.items():
            m = f" (mirror {p['mirror']})" if p["mirror"] else ""
            o = [f"(symbol (lib_id {q(p['lib_id'])}) (at {n(p['x'])} {n(p['y'] + OY)} {p['ang']}){m} (unit 1) "
                 f"(body_style 1) (exclude_from_sim no) (in_bom {'yes' if p['in_bom'] else 'no'}) (on_board yes) "
                 f"(in_pos_files yes) (dnp {'yes' if p['dnp'] else 'no'}) (uuid {q(uid('sym:' + ref))})",
                 self._field(p, "Reference", ref, None if ref.startswith("#") else p["ref_at"]),
                 self._field(p, "Value", p["value"], p["val_at"]),
                 self._field(p, "Footprint", "", None), self._field(p, "Datasheet", "", None),
                 self._field(p, "Description", "", None)]
            if p["bom"]:
                o.append(self._field(p, "BOM", p["bom"], None))
            for name, value, at in p["extra"]:
                o.append(self._field(p, name, value, at))
            for num in p["numbers"]:
                o.append(f"(pin {q(num)} (uuid {q(uid(f'pin:{ref}:{num}'))}))")
            o.append(f"(instances (project {q(NAME)} (path {q('/' + root)} (reference {q(ref)}) (unit 1)))))")
            out.append("\n".join(o))
        return out

    # -- power ports and flags
    def power(self, kind, x, y, down=False, cap_dx=0.0):
        """'GND' points down; a 'PWR_FLAG' points up, or down with down=True."""
        x, y = round(x, 4), round(y, 4)
        if kind == "PWR_FLAG":
            self.nflg += 1
            ref = f"#FLG{self.nflg:02d}"
        else:
            self.npwr += 1
            ref = f"#PWR{self.npwr:02d}"
        up = kind == "PWR_FLAG" and not down
        self.place(ref, f"power:{kind}", x, y, ang=180 if (down and kind == "PWR_FLAG") else 0, value=kind,
                   in_bom=False)
        self.parts[ref]["val_at"] = (x + cap_dx, y - 3.81 if up else y + 3.81, "center", SMALL)
        self.bodies.append((ref, x - 1.27, y - 2.54 if up else y, x + 1.27, y if up else y + 2.54))
        return ref

    # -- wires
    def wire(self, *pts):
        pts = [(round(x, 4), round(y, 4)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            assert on_grid(a[0]) and on_grid(a[1]) and on_grid(b[0]) and on_grid(b[1]), (a, b)
            assert a[0] == b[0] or a[1] == b[1], ("diagonal wire", a, b)
            if a != b:
                self.wires.append((a, b))

    def junction(self, x, y):
        self.junctions.add((round(x, 4), round(y, 4)))

    def nc(self, x, y):
        x, y = round(x, 4), round(y, 4)
        self.ncs.append((x, y))
        self.bodies.append(("no-connect flag", x - 0.7, y - 0.7, x + 0.7, y + 0.7))

    def label(self, name, x, y, left=False):
        """A local net label on the free end (x, y) of a horizontal wire. Its text sits just above the wire and
        runs along it: rightward from (x, y), or with left=True leftward, ending at (x, y)."""
        x, y = round(x, 4), round(y, 4)
        assert on_grid(x) and on_grid(y), (name, x, y)
        assert any(a[1] == b[1] == y and min(a[0], b[0]) <= x <= max(a[0], b[0]) for a, b in self.wires), \
            ("label off its wire", name, x, y)
        self.labels.append((name, x, y, left))
        w = tw(name, LBL)
        self.boxes.append((f"label {name}", x - w if left else x, y - 0.4 - LBL, x if left else x + w, y - 0.4))

    # -- annotation
    def text(self, s, x, y, size=TXT, just="left", bold=False):
        """Plain text; (x, y) is the top left (or top right, or top centre) of the block."""
        w = tw(s, size)
        h = size * 1.62 * len(s.split("\n"))
        x0 = {"left": x, "right": x - w, "center": x - w / 2}[just]
        self.boxes.append((s.split("\n")[0][:30], x0, y, x0 + w, y + h - size * 0.4))
        self.texts.append((s, x, y, size, just, bold))

    def rect(self, x0, y0, x1, y1):
        self.rects.append((x0, y0, x1, y1))

    def emit_rest(self):
        out = []
        for x0, y0, x1, y1 in self.rects:
            out.append(f"(rectangle (start {n(x0)} {n(y0 + OY)}) (end {n(x1)} {n(y1 + OY)}) (stroke (width 0.2) "
                       f"(type dash)) (fill (type none)) (uuid {q(uid(f'rect:{x0}:{y0}:{x1}:{y1}'))}))")
        for s, x, y, size, just, bold in self.texts:
            j = {"left": "left top", "right": "right top", "center": "top"}[just]
            out.append(f"(text {q(s)} (exclude_from_sim no) (at {n(x)} {n(y + OY)} 0) (effects {font(size, bold)} "
                       f"(justify {j})) (uuid {q(uid('txt:' + s[:40] + str(x) + str(y)))}))")
        for name, x, y, left in self.labels:
            out.append(f"(label {q(name)} (at {n(x)} {n(y + OY)} {180 if left else 0}) (effects {font(LBL)} "
                       f"(justify {'right' if left else 'left'} bottom)) (uuid {q(uid(f'label:{name}:{x}:{y}'))}))")
        for x, y in self.ncs:
            out.append(f"(no_connect (at {n(x)} {n(y + OY)}) (uuid {q(uid(f'nc:{x}:{y}'))}))")
        for x, y in sorted(self.junctions):
            out.append(f"(junction (at {n(x)} {n(y + OY)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid(f'j:{x}:{y}'))}))")
        for i, (a, b) in enumerate(self.wires):
            out.append(f"(wire (pts (xy {n(a[0])} {n(a[1] + OY)}) (xy {n(b[0])} {n(b[1] + OY)})) "
                       f"(stroke (width 0) (type default)) (uuid {q(uid(f'wire:{i}:{a}:{b}'))}))")
        return out


# ------------------------------------------------------------------------------------------------ the sheet
# Hand-soldered joints, as numbered in docs/review/PCB_SPEC_2026-11-22.md section 11. joints.py derives the same
# count from the netlist and stops if the two disagree.
JOINTS = [
    ("1, 2", "MATRIX BATTERY LEAD AT BAT+, BAT-", 2),
    ("3, 4", "5V LINK: MATRIX 5V PAD, 5V_IN PAD", 2),
    ("5, 6", "J3 LEAD AT MATRIX TX, RX", 2),
    ("7 TO 10", "A30-F PIGTAILS AT P1+, P1-, P2+, P2-", 4),
    ("11 TO 13", "J5 LEAD AT U3 5V, GND, TX", 3),
    ("14 TO 17", "J6 LEAD AT U4 5V, GND, A18, A19", 4),
    ("18 TO 21", "RANGE WIRES AT PADS GND, 3V3, SDA, SCL", 4),
    ("22 TO 25", "RANGE WIRES AT U5 GND, VIN, SDA, SCL", 4),
]
MOTOR_JOINTS = 12          # if the motor-contact check fails: each motor lead soldered to the back of its socket pin


def build(syms):
    sh = Sheet(syms)
    P = sh.pin
    W = sh.wire
    lib = lambda k: f"{LIB}:{syms[k].name}"

    def gnd(x, y, dx=0.0):
        """A ground port at (x, y); its caption moved dx sideways, clear of a wire beside it."""
        sh.power("GND", x, y, cap_dx=dx)

    def stub(name, x, y, x_end, label_x=None):
        """A horizontal wire from (x, y) to (x_end, y) with the net label `name` on its free end (x_end)."""
        W((x, y), (x_end, y))
        sh.label(name, x_end, y, left=x_end > x)

    # ---------------------------------------------------------------- the top edge of the carrier
    YP = g(43)                    # centres of the top-edge pads and plugs
    YL = YP - 2.54                # their lead faces
    YC = YP + 2.54                # their copper faces
    YM_PIN = YL - 2.54            # the module pads above them

    BX0, BY0, BX1, BY1 = g(10), YP - 1.905, g(223), g(119)
    sh.rect(BX0, BY0, BX1, BY1)
    sh.text("CARRIER BOARD REV A, RELEASE E", BX1 - 1.27, BY1 - 3.81, TXT, just="right", bold=True)

    def pad(ref, x, silk, square=False, cap="right"):
        sh.place(ref, lib("WPsq" if square else "WP"), x, YP, in_bom=False, value=silk)
        cx = x + 1.524 if cap == "right" else x - 1.524
        sh.caption(ref, cx, YP, just="left" if cap == "right" else "right", show_ref=False, val_size=1.397)
        return P(ref, "1a"), P(ref, "1b")

    # ================================================================ range sensor, top left
    XS = g(23)
    sh.place("U5", lib("U5"), XS, YM_PIN - 6.35, key="U5")
    sh.caption("U5", XS - 13.97, YM_PIN - 12.065)
    rng = {}
    for ref, pin, silk in (("WP11", "GND", "GND"), ("WP12", "VIN", "3V3"), ("WP13", "SDA", "SDA"),
                           ("WP14", "SCL", "SCL")):
        x = P("U5", pin)[0]
        top, bot = pad(ref, x, silk, square=(ref == "WP11"))
        W(P("U5", pin), top)
        rng[ref] = bot
    gnd(*rng["WP11"])
    xe = rng["WP14"][0] + 8.89
    for ref, net, k in (("WP14", "SCL", 1), ("WP13", "SDA", 2), ("WP12", "3V3", 3)):
        x, y = rng[ref]
        W((x, y), (x, y + 2.54 * k))
        stub(net, x, y + 2.54 * k, xe, label_x=rng["WP14"][0] + 2.54)

    # ================================================================ flight board and motors
    XM, YM = g(75), YM_PIN - 12.7
    sh.place("U1", lib("U1"), XM, YM, key="U1")
    for ref, dx, y0, mir in (("M4", -39.37, YM - 5.08, None), ("M3", -39.37, YM + 5.08, None),
                             ("M2", 39.37, YM - 5.08, "y"), ("M1", 39.37, YM + 5.08, "y")):
        sh.place(ref, lib("M"), XM + dx, y0, mirror=mir, key="M")
        sh.caption(ref, XM + dx, y0 + (-5.715 if ref in ("M4", "M2") else 5.715), just="center", show_value=False)
        for ph in "ABC":
            W(P(ref, ph), P("U1", ref + ph))
    sh.text("M1 TO M4  GTS V3 1003 18000KV", XM - 44.45, YM - 21.59, LBL)
    xa, ya = P("U1", "ELRS")
    sh.place("AE1", "Device:Antenna", xa, ya - 5.08, key="AE1", in_bom=False)
    sh.caption("AE1", xa + 1.905, ya - 6.35)
    sh.caption("U1", xa - 2.54, ya - 3.81, just="right")

    # battery lead to BAT+ and BAT-, 28 AWG link to 5V_IN, J3 lead to TX and RX
    for ref, pin, silk in (("WP3", "BAT+", "BAT+"), ("WP4", "BAT-", "BAT-"), ("WP7", "5V", "5V_IN")):
        top, _bot = pad(ref, P("U1", pin)[0], silk, cap="left" if ref == "WP3" else "right")
        W(P("U1", pin), top)
    xj3 = P("U1", "TX")[0] - 1.27
    sh.place("J3", lib("J3"), xj3, YP, key="SH")
    sh.parts["J3"]["value"] = "FC"
    W(P("U1", "TX"), P("J3", "3a"))
    W(P("U1", "RX"), P("J3", "4a"))
    sh.caption("J3", xj3 + 6.35, YP)

    c1, c2, c3, c4 = (P("J3", f"{k}b") for k in "1234")
    gnd(*c1, dx=-1.27)
    sh.place("JP2", "Jumper:SolderJumper_2_Open", c2[0], c2[1] + 5.08, ang=90, key="JP2", in_bom=False)
    assert P("JP2", "2") == c2
    yj = P("JP2", "1")[1]
    x7, y7 = P("WP7", "1b")
    W((x7, y7), (x7, yj), P("JP2", "1"))
    sh.label("5V_IN", x7 + 1.27, yj)
    sh.caption("JP2", c2[0] + 1.905, yj - 2.54)
    W(c4, (c4[0], c4[1] + 2.54))
    stub("FC_RX", c4[0], c4[1] + 2.54, c4[0] + 10.16)
    W(c3, (c3[0], c3[1] + 5.08))
    stub("FC_TX", c3[0], c3[1] + 5.08, c4[0] + 10.16, label_x=c4[0] + 1.27)

    # ================================================================ packs, fuses, the bank
    YV = YC + 17.78                                    # VBAT bus

    def pack(bt, j, x, rev):
        sh.place(bt, lib("BTm" if rev else "BT"), x, YM_PIN - 22.86, key="BT")
        sh.place(j, lib("A30m" if rev else "A30"), x, YM_PIN - 11.43, key="A30")
        for k in "+-":
            W(P(bt, k), P(j, ("1" if k == "+" else "2") + "a"))
        sh.caption(bt, x, YM_PIN - 28.575, just="center", show_value=False)
        sh.caption(j, x + (-3.81 if not rev else 3.81), YM_PIN - 11.43, just="right" if not rev else "left",
                   show_value=False)

    XB1, XB2 = g(115), g(132)
    pack("BT1", "J1", XB1, False)
    pack("BT2", "J2", XB2, True)
    for wp, j, k, dx, silk, cap in (("WP1", "J1", "1", -2.54, "P1+", "left"), ("WP2", "J1", "2", 2.54, "P1-", "right"),
                                    ("WP5", "J2", "2", -2.54, "P2-", "left"), ("WP6", "J2", "1", 2.54, "P2+", "right")):
        src = P(j, k + "b")
        top, _bot = pad(wp, src[0] + dx, silk, cap=cap)
        ymid = YL - 2.54
        W(src, (src[0], ymid), (top[0], ymid), top)
    sh.text("BT1, BT2  GNB 1050 mAh 1S LiHV, A30 LEAD", (XB1 + XB2) / 2, YM_PIN - 34.29, LBL, just="center")

    xbp = P("WP3", "1b")[0]
    for wp, f in (("WP1", "F1"), ("WP6", "F2")):
        x, y = P(wp, "1b")
        sh.place(f, "Device:Fuse", x, YV - 3.81, key="F")
        W((x, y), P(f, "1"))
        sh.caption(f, x + 1.905, YV - 3.81)
    W(P("WP3", "1b"), (xbp, YV), P("F2", "2"))
    sh.junction(*P("F1", "2"))
    sh.label("VBAT", xbp + 1.27, YV)
    for ref in ("WP2", "WP4", "WP5"):
        gnd(*P(ref, "1b"))

    xc0 = xbp + 7.62
    for i, ref in enumerate(("C1", "C2", "C3", "C4")):
        xc = xc0 + 5.08 * i
        sh.place(ref, "Device:C_Polarized", xc, YV + 5.08, key="C")
        W((xc, YV), P(ref, "1"))
        sh.junction(xc, YV)
        W(P(ref, "2"), (xc, YV + 10.16))
    W((xc0, YV + 10.16), (xc0 + 15.24, YV + 10.16))
    for i in (1, 2):
        sh.junction(xc0 + 5.08 * i, YV + 10.16)
    gnd(xc0, YV + 10.16)
    flag = sh.power("PWR_FLAG", xc0 + 15.24, YV + 10.16, down=True)
    sh.parts[flag]["val_at"] = None             # the flag only tells the rule check that the packs drive ground
    sh.text("C1 TO C4  4 x 330 uF, C133476\nBANK 1320 uF (CALC)", xc0 + 17.78, YV + 2.54, LBL)

    # ================================================================ MaixCAM and flow sensor, top right
    def module(u, j, x, value_text):
        sh.place(u, lib(u), x, YM_PIN - 6.35, key=u)
        sh.place(j, lib(j), x, YP, key="SH")
        for k, pin in zip("1234", ("GND", "5V", "RX" if u == "U4" else "TX", "TX" if u == "U4" else "RX")):
            if k + "a" in sh.parts[j]["pins"]:
                W(P(u, pin), P(j, k + "a"))
        sh.caption(u, x, YM_PIN - 12.065, just="center")
        return [P(j, f"{k}b") for k in "1234"]

    XC, XF = g(162), g(197)
    m1, m2, m3, m4 = module("U4", "J6", XC, "")
    sh.parts["J6"]["value"] = "MAIX"
    sh.caption("J6", m4[0] + 2.54, YP)
    gnd(*m1, dx=-1.27)
    W(m2, (m2[0], m2[1] + 7.62))
    stub("5V_CAM", m2[0], m2[1] + 7.62, m2[0] - 12.7)
    W(m4, (m4[0], m4[1] + 2.54))
    stub("CAM_TX", m4[0], m4[1] + 2.54, m4[0] + 11.43)
    W(m3, (m3[0], m3[1] + 5.08))
    stub("CAM_RX", m3[0], m3[1] + 5.08, m4[0] + 11.43, label_x=m4[0] + 1.27)

    f1, f2, f3, f4 = module("U3", "J5", XF, "")
    sh.parts["J5"]["value"] = "FLOW"
    sh.caption("J5", f4[0] + 2.54, YP)
    sh.nc(*P("U3", "RX"))
    sh.nc(*f4)
    gnd(*f1, dx=-1.27)
    W(f2, (f2[0], f2[1] + 7.62))
    stub("5V_IN", f2[0], f2[1] + 7.62, f2[0] - 12.7, label_x=f2[0] - 12.7)
    W(f3, (f3[0], f3[1] + 2.54))
    stub("FLOW_TX", f3[0], f3[1] + 2.54, f4[0] + 11.43, label_x=f4[0] + 1.27)

    # ================================================================ companion and its sockets
    XU, YU = g(118), g(92)
    sh.place("U2", lib("U2"), XU, YU, key="U2")
    sh.place("X2", lib("X2"), XU - 19.05, YU, key="X")
    sh.place("X1", lib("X1"), XU + 19.05, YU, key="X")
    for num in ("D0", "D2", "D6", "D7"):
        sh.nc(*P("U2", num))
    sh.caption("U2", XU, YU + 30.48, just="center")
    sh.caption("X2", XU - 19.05, YU - 27.305, just="center", show_value=False)
    sh.caption("X1", XU + 19.05, YU - 27.305, just="center", show_value=False)
    xw, yw = P("U2", "ANT")
    sh.place("AE2", "Device:Antenna", xw, yw - 5.08, key="AE2", in_bom=False)
    sh.caption("AE2", xw + 1.905, yw - 6.35)

    def row(r):
        return YU - XROWS[r]

    xL = XU - 22.86                                   # copper face of X2
    xR = XU + 22.86                                   # copper face of X1
    xl_end = xL - 40.64
    xres = xL - 22.86                                 # centres of R7, R2, R1
    xr_end = xR + 30.48

    # left: D1 flow, D3 and D4 to the flight board, D5 SCL with R8 to 3V3
    for ref, rr, ang, xs_pin, net, key in (("R7", 1, 270, "2a", "FLOW_TX", "R1k"), ("R2", 3, 90, "4a", "FC_RX", "R1k"),
                                           ("R1", 4, 90, "5a", "FC_TX", "R1k")):
        y = row(rr)
        sh.place(ref, "Device:R", xres, y, ang=ang, key=key)
        near, far = ("1", "2") if ang == 270 else ("2", "1")
        W(P("X2", xs_pin), P(ref, near))
        stub(net, P(ref, far)[0], y, xl_end, label_x=xl_end)
        sh.caption(ref, xres, y - 2.159, just="center")
    # C5, 220 pF from the XIAO's flight-board receive line to ground, on the same net by label
    sh.label("XIAO_RX_FC", xL - 13.97, row(4))
    xc5 = xl_end - 25.4
    sh.place("C5", "Device:C", xc5, row(4) + 6.35, key="C5")
    W(P("C5", "1"), (xc5, row(4)))
    stub("XIAO_RX_FC", xc5, row(4), xc5 + 17.78)
    gnd(*P("C5", "2"))
    sh.caption("C5", xc5 + 3.175, row(4) + 6.35)
    y5 = row(5)
    xr8 = xL - 5.08
    sh.place("R8", "Device:R", xr8, y5 + 3.81, key="R2k")
    stub("SCL", P("X2", "6a")[0], y5, xl_end, label_x=xl_end)
    sh.junction(xr8, y5)
    stub("3V3", xr8, y5 + 7.62, xl_end, label_x=xl_end)
    sh.caption("R8", xr8 - 3.175, y5 + 3.81, just="right")

    # right: 5V through D1, GND, 3V3 and SDA with R9 between them, D9 and D8 to the MaixCAM
    y0 = row(0)
    sh.place("D1", "Device:D_Schottky", xR + 6.35, y0, key="D1")
    W(P("X1", "7b"), P("D1", "1"))
    stub("5V_IN", P("D1", "2")[0], y0, xr_end, label_x=xr_end - 7.62)
    sh.caption("D1", xR + 6.35, y0 - 2.921, just="center")
    x1g, y1g = P("X1", "6b")
    W((x1g, y1g), (x1g + 2.54, y1g))
    gnd(x1g + 2.54, y1g)
    xr9 = xR + 5.08
    sh.place("R9", "Device:R", xr9, row(2) + 3.81, key="R2k")
    stub("3V3", P("X1", "5b")[0], row(2), xr_end, label_x=xr_end - 7.62)
    stub("SDA", P("X1", "4b")[0], row(3), xr_end, label_x=xr_end - 7.62)
    sh.junction(xr9, row(2))
    sh.junction(xr9, row(3))
    sh.caption("R9", xr9 + 1.905, row(2) + 3.81)
    for ref, rr, xs_pin, net in (("R6", 4, "3b", "CAM_TX"), ("R5", 5, "2b", "CAM_RX")):
        y = row(rr)
        sh.place(ref, "Device:R", xR + 10.16, y, ang=90, key="R1k")
        W(P("X1", xs_pin), P(ref, "1"))
        stub(net, P(ref, "2")[0], y, xr_end, label_x=xr_end - 7.62)
        sh.caption(ref, xR + 10.16, y - 2.159, just="center")

    # ================================================================ MaixCAM feed, the ideal diode
    yr = g(76)                                        # the 5 V rail: 5V_IN, F4, Q10 drain to source, 5V_CAM
    yq = yr + 22.86                                   # base line of Q11 and Q12
    xq11, xf4, xq10, xq12 = g(174), g(180), g(192), g(202)
    sh.place("F4", lib("F4"), xf4, yr, key="F4", in_bom=False)
    sh.place("Q10", "Transistor_FET:Q_PMOS_GSD", xq10, yr + 2.54, ang=90, key="Q10")
    sh.place("Q11", "Transistor_BJT:Q_PNP_BEC", xq11, yq, ang=180, key="QPNP")
    sh.place("Q12", "Transistor_BJT:Q_PNP_BEC", xq12, yq, mirror="x", key="QPNP")
    xe1, xe2 = P("Q11", "2")[0], P("Q12", "2")[0]
    stub("5V_IN", xe1, yr, xe1 - 10.16)
    W((xe1, yr), P("F4", "1"))
    W(P("F4", "2"), P("Q10", "3"))
    W(P("Q10", "2"), (xe2, yr))
    stub("5V_CAM", xe2, yr, xe2 + 15.24)
    W((xe1, yr), P("Q11", "2"))
    W((xe2, yr), P("Q12", "2"))
    sh.junction(xe1, yr)
    sh.junction(xe2, yr)
    xr10 = g(184)
    yn = yq + 7.62
    sh.place("R10", "Device:R", xr10, yn + 3.81, key="R680")
    W(P("Q11", "1"), (xr10, yq), P("Q12", "1"))
    W((xr10, yq), (xr10, yn))
    W(P("Q11", "3"), (xe1, yn), (xr10, yn))
    sh.junction(xr10, yq)
    sh.junction(xr10, yn)
    sh.label("CAM_B", xr10 + 2.54, yq)
    gnd(*P("R10", "2"))
    sh.place("R11", "Device:R", xe2, yn + 3.81, key="R3k3")
    W(P("Q12", "3"), P("R11", "1"))
    stub("CAM_G", xe2, yn, xe2 + 15.24)
    sh.junction(xe2, yn)
    gnd(*P("R11", "2"))
    xg, yg = P("Q10", "1")
    W((xg, yg), (xg, yg + 2.54))
    stub("CAM_G", xg, yg + 2.54, xg + 10.16)
    sh.text("MAIXCAM FEED, IDEAL DIODE", xe1 - 10.16, yr - 13.335, LBL)
    sh.caption("F4", xf4, yr - 3.175, just="center")
    sh.caption("Q10", xq10 - 2.54, yr - 4.445)
    sh.caption("Q11", xq11 + 3.81, yq - 5.08)
    sh.caption("Q12", xe2 + 2.54, yq)
    sh.caption("R10", xr10 + 1.905, yn + 3.81)
    sh.caption("R11", xe2 + 1.905, yn + 3.81)

    # ---------------------------------------------------------------- notes and the joint table
    notes = [
        "NOTES",
        "1   INSIDE THE DASHED LINE: CARRIER PARTS AND COPPER, PLACED BY THE MAKER.",
        "    OUTSIDE IT: HAND OR BOUGHT LEADS. LABELS OF ONE NAME ARE ONE NET.",
        "2   NO GROUND WIRE TO THE MATRIX: GROUND RETURNS ON THE BAT- LEAD ONLY.",
        "3   MATRIX BATTERY LEAD 10 MM MAX, WIRES LAID TOGETHER. PLUG CUT OFF.",
        "    HARD RULE (SPEC): COVERS FLOW SENSOR PIN, MAIXCAM PIN, UART MARGIN.",
        "4   5V LINK 28 AWG. J3 LEAD: WIRES 1, 2 CUT AT THE MATRIX. JP2 OPEN.",
        "5   TWO PACKS ALWAYS. 2ND PACK WITHIN 0.05 V (SPEC). METER EVERY A30.",
        "6   RANGE WIRES 28 AWG, 4 COLOURS, 80 MM MAX (SPEC). SOLDER FIRST.",
        "7   U5: VDD, LPN, INT, I2C_RST UNWIRED. LPN MUST READ HIGH.",
        "8   J5: WIRE 4 CUT. U3 IDLE TX 3.45 V MAX (SPEC) BEFORE MATING.",
        "9   U4: A18, A19 AT 460800 BAUD (SPEC), NOT THE LINUX CONSOLE.",
        "10  U2: USB-C TOWARD THE PLUGS. 5VX TO D6: NO TONE.",
        "11  PACKS ON: MAIXCAM USB TO A PC OR CHARGER ONLY BY VBUS-CUT CABLE.",
        "12  F4: BRIDGED SITE, NO FUSE FITTED. NOT DRAWN: F3, F5, TEST PADS.",
    ]
    YN = BY1 + 3.175
    sh.text("\n".join(notes), g(11), YN, TXT)
    XJ = g(103)
    sh.text("HAND JOINTS", XJ, YN, TXT)
    sh.text("\n".join(n for n, _w, _c in JOINTS), XJ, YN + TXT * 1.62, TXT)
    sh.text("\n".join(w for _n, w, _c in JOINTS), XJ + 16.51, YN + TXT * 1.62, TXT)
    sh.text("\n".join(str(c) for _n, _w, c in JOINTS), XJ + 81.28, YN + TXT * 1.62, TXT, just="right")
    tail = [f"TOTAL {sum(c for _n, _w, c in JOINTS)}, MOTORS PLUGGED.",
            f"MOTOR LEADS SOLDERED: +{MOTOR_JOINTS}, TOTAL {sum(c for _n, _w, c in JOINTS) + MOTOR_JOINTS}.",
            "+2 MATRIX LEAD TOO THIN OR SHORT. +1 LPN FLOATS.",
            "+2 IF 22 uF (SPEC) IS FITTED AT THE MAIXCAM.",
            "+4 (EST) IF THE MAIXCAM BOOST MODULE IS FITTED."]
    polarity = ["POLARITY",
                "C1 TO C4: BLACK BAND IS NEGATIVE, FACES THE",
                "OUTER EDGE: C1, C3 TO -X. C2, C4 TO +X.",
                "Q10: DRAIN TO F4, SOURCE TO J6 PIN 2.",
                "Q10 SINGLE LEAD IS THE DRAIN, TO THE FORK.",
                "D1 BAND TOWARD X1."]
    sh.text("\n".join(polarity), g(174), YN, LBL)
    sh.text("\n".join(tail), XJ, YN + TXT * 1.62 * (len(JOINTS) + 1), TXT)
    return sh


# ---------------------------------------------------------------------------------------------- file output
def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


DRAWING_SHEET = """(page_layout
  (setup (textsize 1.5 1.5) (linewidth 0.15) (textlinewidth 0.15)
    (left_margin 10) (right_margin 10) (top_margin 10) (bottom_margin 10))
  (rect (start 0 0 ltcorner) (end 0 0 rbcorner))
  (rect (comment "title block") (linewidth 0.2) (start 66 28) (end 0 0))
  (line (start 66 19) (end 0 19))
  (line (start 66 14) (end 0 14))
  (line (start 66 9.5) (end 0 9.5))
  (line (start 66 5) (end 0 5))
  (line (start 28 9.5) (end 28 0))
  (tbtext "%T" (pos 64.5 23.5) (font (size 2.6 2.6) bold) (justify left))
  (tbtext "PURSUIT-1" (pos 64.5 16.5) (font (size 1.8 1.8) bold) (justify left))
  (tbtext "Drawn by %Y" (pos 64.5 11.75) (font (size 1.6 1.6)) (justify left))
  (tbtext "Date %D" (pos 64.5 7.25) (font (size 1.6 1.6)) (justify left))
  (tbtext "Rev %R" (pos 26.5 7.25) (font (size 1.6 1.6)) (justify left))
  (tbtext "Size %Z" (pos 64.5 2.5) (font (size 1.6 1.6)) (justify left))
  (tbtext "Sheet %S of %N" (pos 26.5 2.5) (font (size 1.6 1.6)) (justify left))
)
"""


def write_project(syms, sh):
    root = uid("root")
    libsyms = []
    for lib_id in sh.lib_ids:
        lib, name = lib_id.split(":")
        if lib == LIB:
            libsyms.append(next(s for s in syms.values() if s.name == name).sexpr(True))
        else:
            libsyms.append(sx(stock_symbol(lib, name)))
    body = [f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {q(root)}) '
            f'(paper "A4")',
            f"(title_block (title {q(TITLE)}) (date {q(DATE)}) (rev {q(REV)}) (company {q(COMPANY)}))",
            "(lib_symbols", *libsyms, ")"]
    parts = sh.emit_parts(root)          # fills the caption boxes used by the overlap check
    body += sh.emit_rest() + parts
    body.append('(sheet_instances (path "/" (page "1")))')
    body.append("(embedded_fonts no))")
    write(os.path.join(HERE, NAME + ".kicad_sch"), "\n".join(body) + "\n")

    lib = ['(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")']
    seen = set()
    for s in syms.values():
        if s.name not in seen:
            seen.add(s.name)
            lib.append(s.sexpr(False))
    lib.append(")")
    write(os.path.join(HERE, NAME + ".kicad_sym"), "\n".join(lib) + "\n")
    write(os.path.join(HERE, "sym-lib-table"),
          "(sym_lib_table\n  (version 7)\n"
          f'  (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")(options "")'
          '(descr "PURSUIT-1 wiring sheet: modules, carrier pads, plugs and sockets"))\n)\n')
    write(os.path.join(HERE, WKS), DRAWING_SHEET)
    write(os.path.join(HERE, NAME + ".kicad_pro"),
          '{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 3\n  },\n'
          '  "schematic": {\n    "page_layout_descr_file": "%s",\n    "legacy_lib_dir": "",\n    "legacy_lib_list": []\n  },\n'
          '  "sheets": [\n    [\n      "%s",\n      "Root"\n    ]\n  ],\n  "text_variables": {}\n}\n' % (NAME, WKS, root))


# --------------------------------------------------------------------------------------------------- checks
def check_geometry(sh):
    """Wires that cross, wire ends that touch a wire without a junction, captions that lie on something."""
    bad = []
    ws = sh.wires
    for i, (a, b) in enumerate(ws):
        for c, d in ws[i + 1:]:
            h1, h2 = a[1] == b[1], c[1] == d[1]
            if h1 == h2:
                continue
            h, v = ((a, b), (c, d)) if h1 else ((c, d), (a, b))
            hx0, hx1 = sorted((h[0][0], h[1][0]))
            vy0, vy1 = sorted((v[0][1], v[1][1]))
            pt = (v[0][0], h[0][1])
            if hx0 < pt[0] < hx1 and vy0 < pt[1] < vy1:
                bad.append(f"wires cross at {pt}")
            elif hx0 <= pt[0] <= hx1 and vy0 <= pt[1] <= vy1:
                if sum(pt in seg for seg in ((a, b), (c, d))) < 2 and pt not in sh.junctions:
                    bad.append(f"a wire end touches a wire without a junction at {pt}")
    for i, (la, ax0, ay0, ax1, ay1) in enumerate(sh.boxes):
        for lb, bx0, by0, bx1, by1 in sh.boxes[i + 1:]:
            if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                bad.append(f"captions overlap: '{la}' and '{lb}'")
        for a, b in ws:
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            if ax0 < x1 + 0.3 and x0 - 0.3 < ax1 and ay0 < y1 + 0.3 and y0 - 0.3 < ay1:
                bad.append(f"caption '{la}' lies on the wire {a} {b}")
        for ref, x0, y0, x1, y1 in sh.bodies:
            if ax0 < x1 and x0 < ax1 and ay0 < y1 and y0 < ay1:
                bad.append(f"caption '{la}' lies on the body of {ref}")
        if ax0 < 11 or ax1 > 286 or ay0 + OY < 11 or ay1 + OY > 199 or (ax1 > 220.5 and ay1 + OY > 171.5):
            bad.append(f"caption '{la}' leaves the drawing area")
    return bad


def check_bom(sh):
    """Every fitted part names the BOM.csv line it comes from; the line must still start that way."""
    with open(os.path.join(REPO, "docs", "BOM.csv"), newline="", encoding="utf-8") as f:
        lines = [r["part"] for r in csv.DictReader(f)]
    out = []
    for ref, p in sh.parts.items():
        if ref.startswith("#") or not p["in_bom"]:
            continue
        if not p["bom"]:
            out.append(f"{ref}: no BOM.csv line named")
        elif not any(ln.startswith(p["bom"]) for ln in lines):
            out.append(f"{ref}: no BOM.csv line starts with '{p['bom']}'")
    return out


def read_netlist(path):
    """{net name: [(ref, pin), ...]} from a kicad-cli netlist."""
    with open(path, encoding="utf-8") as f:
        tree, _ = parse(tokenize(f.read()))
    nets = {}
    for nd in child(tree, "nets")[1:]:
        if isinstance(nd, list) and nd and nd[0] == "net":
            name = child(nd, "name")[1].strip('"')
            nets[name] = [(child(x, "ref")[1].strip('"'), child(x, "pin")[1].strip('"'))
                          for x in nd if isinstance(x, list) and x and x[0] == "node"]
    return nets


# carrier parts design.py places that this sheet leaves out: test pads and the bridged sites F3 and F5 (closed, so
# their two nets are one here; F4 is drawn, bridged)
NOT_DRAWN = re.compile(r"^(TP\d+|F3|F5)$")


def check_values(sh):
    """The value drawn on each fitted carrier part is the first word of its design.py value (330uF of 330uF 6.3V)."""
    d, out = carrier_design(), []
    for ref, (key, _x, _y, _r, _pins) in d.PLACED.items():
        if key in ("SOCKET", "SH4"):
            continue                                  # drawn by what they are for
        want = d.BOM[key][0].split()[0]
        got = sh.parts[ref]["value"].replace(" ", "").replace("Ohm", "") if ref in sh.parts else "(not drawn)"
        if want != got:
            out.append(f"{ref}: drawn {got}, design.py has {d.BOM[key][0]}")
    return out


def carrier_design():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("carrier_design", CARRIER_DESIGN)
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    return d


def check_carrier(netlist):
    """Every carrier pin on the sheet sits on its design.py net, and no carrier net is split or joined.

    The bridged sites F3, F4 and F5 count as closed, JP2 as open. A through symbol's outer pin (1L, 7X) is the same
    contact as its inner pin (1, 7)."""
    d = carrier_design()
    want = {}
    for ref, (_k, _x, _y, _r, pins) in d.PLACED.items():
        for p, net in pins.items():
            want[(ref, p)] = net
    for ref, (_x, _y, _r, pins) in d.TIES.items():
        for p, net in pins.items():
            want[(ref, p)] = net
    for ref, (_v, _f, _x, _y, _r, pins) in d.DNP.items():
        for p, net in pins.items():
            want[(ref, p)] = net
    jref, _x, _y, _r, pins = d.JUMPER
    for p, net in pins.items():
        want[(jref, p)] = net
    for ref, w in d.WIRE_PADS.items():
        want[(ref, "1")] = w[5]
    for ref, w in d.TEST_PADS.items():
        want[(ref, "1")] = w[0]
    tie = {}
    for _ref, (_x, _y, _r, pins) in d.TIES.items():
        a, b = pins["1"], pins["2"]
        tie[b] = tie.get(a, a)
    merged = lambda net: tie.get(net, net)

    bad, got = [], {}
    carrier_refs = {r for r, _p in want}
    for name, nodes in read_netlist(netlist).items():
        for ref, pin in nodes:
            if ref in carrier_refs:
                got[(ref, re.sub(r"^(\d+)[LXP]$", r"\1", pin))] = name
    drawn = {r for r, _p in got}
    for key, net in got.items():
        if key not in want:
            bad.append(f"{key[0]}.{key[1]} is not a carrier pin in design.py")
    pairs = {}
    for key, net in want.items():
        if key[0] in drawn:
            if not net:
                others = [k for k, v in got.items() if key in got and v == got[key] and k[0] != key[0]]
                if others:
                    bad.append(f"{key[0]}.{key[1]} must stay open but meets {others}")
                continue
            if key not in got:
                bad.append(f"{key[0]}.{key[1]} ({net}) is missing from the sheet")
                continue
            pairs.setdefault(merged(net), set()).add(got[key])
    seen = {}
    for net, sheet_nets in pairs.items():
        if len(sheet_nets) != 1:
            bad.append(f"carrier net {net} is split on the sheet: {sorted(sheet_nets)}")
        for s in sheet_nets:
            if s in seen and seen[s] != net:
                bad.append(f"carrier nets {seen[s]} and {net} are joined on the sheet as {s}")
            seen[s] = net
    left_out = sorted(r for r in carrier_refs - drawn if not NOT_DRAWN.match(r))
    if left_out:
        bad.append(f"carrier parts missing from the sheet: {', '.join(left_out)}")
    n_pins = sum(1 for k, v in want.items() if k[0] in drawn and v)
    return bad, f"{n_pins} carrier pins of {len(drawn)} parts on {len(pairs)} carrier nets"


def cli(*args):
    """Run kicad-cli and stop on a non-zero exit code. Fontconfig chatter from the system is dropped."""
    r = subprocess.run([KICAD_CLI, *args], capture_output=True, text=True)
    msg = "\n".join(ln for ln in (r.stdout + r.stderr).splitlines() if "Fontconfig" not in ln).strip()
    if r.returncode != 0:
        sys.exit(f"kicad-cli {' '.join(args)}\n{msg}\nexit code {r.returncode}")
    return msg


def run_cli(fig):
    sch = os.path.join(HERE, NAME + ".kicad_sch")
    print(cli("sym", "upgrade", "--force", os.path.join(HERE, NAME + ".kicad_sym")))
    print(cli("sch", "upgrade", "--force", sch))
    print(cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o", os.path.join(HERE, "erc.rpt"), sch))
    print(cli("sch", "export", "netlist", "-o", os.path.join(HERE, NAME + ".net"), sch))
    os.makedirs(fig, exist_ok=True)
    look = ("--drawing-sheet", os.path.join(HERE, WKS), "--theme", "KiCad Default", "--no-background-color")
    print(cli("sch", "export", "pdf", *look, "-o", os.path.join(fig, FIG_STEM + ".pdf"), sch))
    print(cli("sch", "export", "pdf", *look, "--black-and-white", "-o", os.path.join(fig, FIG_STEM + "_bw.pdf"), sch))
    with tempfile.TemporaryDirectory() as tmp:
        print(cli("sch", "export", "svg", *look, "-o", tmp, sch))
        shutil.copyfile(os.path.join(tmp, NAME + ".svg"), os.path.join(fig, FIG_STEM + ".svg"))
    subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile", os.path.join(fig, FIG_STEM + ".pdf"),
                    os.path.join(fig, FIG_STEM)], check=True)
    for junk in (NAME + ".kicad_prl", "fp-info-cache"):
        if os.path.exists(os.path.join(HERE, junk)):
            os.remove(os.path.join(HERE, junk))


def main():
    assert on_grid(OY)
    fig = HERE
    if "--fig-dir" in sys.argv:
        fig = os.path.abspath(sys.argv[sys.argv.index("--fig-dir") + 1])
    syms = project_symbols()
    sh = build(syms)
    write_project(syms, sh)
    problems = check_geometry(sh)
    for p in problems:
        print("LAYOUT:", p)
    bom = check_bom(sh) + check_values(sh)
    for p in bom:
        print("BOM:", p)
    carrier = []
    if "--no-cli" not in sys.argv:
        run_cli(fig)
        carrier, summary = check_carrier(os.path.join(HERE, NAME + ".net"))
        for p in carrier:
            print("CARRIER:", p)
        print(f"carrier: {summary}, {len(carrier)} differences from design.py")
        sys.dont_write_bytecode = True       # no __pycache__ beside the project files
        import joints
        joints.main()
    if problems or bom or carrier:
        sys.exit(f"{len(problems)} layout problems, {len(bom)} parts-list problems, {len(carrier)} carrier differences")


if __name__ == "__main__":
    main()
