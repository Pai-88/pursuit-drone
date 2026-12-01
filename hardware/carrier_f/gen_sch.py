#!/usr/bin/env python3
"""PURSUIT-1 carrier board: writes the KiCad 10 project, symbol library and one A4 schematic sheet from design.py."""
import json
import os
import re
import uuid

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "carrier"
KLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
NS = uuid.UUID("7b1f6d52-0c3a-4e2b-9f41-2a6c8d10e377")
FS, FR, FT = 1.524, 1.778, 2.032


def uid(key):
    return str(uuid.uuid5(NS, key))


def n(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def tokenize(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', s)


def parse(t, i=0):
    out = []
    i += 1
    while t[i] != ")":
        if t[i] == "(":
            node, i = parse(t, i)
            out.append(node)
        else:
            out.append(t[i])
            i += 1
    return out, i + 1


def sx(node):
    return node if isinstance(node, str) else "(" + " ".join(sx(c) for c in node) + ")"


def child(node, key):
    return next((c for c in node if isinstance(c, list) and c and c[0] == key), None)


def pins_of(tree):
    pins = {}

    def walk(nd):
        if isinstance(nd, list):
            if nd and nd[0] == "pin" and child(nd, "at") is not None:
                at = child(nd, "at")
                pins[child(nd, "number")[1].strip('"')] = (float(at[1]), float(at[2]))
            for c in nd:
                walk(c)

    walk(tree)
    return pins


_stock = {}


def stock(lib, name):
    if (lib, name) not in _stock:
        with open(os.path.join(KLIB, lib + ".kicad_sym"), encoding="utf-8") as f:
            tree, _ = parse(tokenize(f.read()))
        for nd in tree:
            if isinstance(nd, list) and nd and nd[0] == "symbol" and nd[1] == f'"{name}"':
                nd = list(nd)
                nd[1] = f'"{lib}:{name}"'
                _stock[(lib, name)] = nd
                break
        else:
            raise KeyError(name)
    return _stock[(lib, name)]


# ---------------------------------------------------------------------------------------------- own symbols
def prop(name, val, x=0, y=0, hide=True, size=FS):
    h = " (hide yes)" if hide else ""
    return (f"(property {q(name)} {q(val)} (at {n(x)} {n(y)} 0) (show_name no) (do_not_autoplace no){h} "
            f"(effects (font (size {n(size)} {n(size)}))))")


def own_symbol(name, prefix, descr, half_w, top, bottom, pins, qualified):
    """pins: (number, name, side, y). Pin names show inside the body."""
    nm = f"{NAME}:{name}" if qualified else name
    o = [f"(symbol {q(nm)}", "(pin_numbers (hide yes))", "(pin_names (offset 0.762))",
         "(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (duplicate_pin_numbers_are_jumpers no)",
         prop("Reference", prefix, 0, top + 2.54, False, FR), prop("Value", name, 0, bottom - 2.54, False, FS),
         prop("Footprint", ""), prop("Datasheet", ""), prop("Description", descr),
         f"(symbol {q(name + '_0_1')}",
         f"(rectangle (start {n(-half_w)} {n(top)}) (end {n(half_w)} {n(bottom)}) (stroke (width 0.254) (type default)) "
         "(fill (type background)))", ")", f"(symbol {q(name + '_1_1')}"]
    for num, pname, side, y in pins:
        x, a = (-(half_w + 2.54), 0) if side == "L" else (half_w + 2.54, 180)
        o.append(f"(pin passive line (at {n(x)} {n(y)} {a}) (length 2.54) (name {q(pname)} (effects (font (size {n(FS)} "
                 f"{n(FS)})))) (number {q(num)} (effects (font (size 1.27 1.27)))))")
    o += [")", "(embedded_fonts no))"]
    return "\n".join(o)


def pad_symbol(name, prefix, descr, qualified):
    nm = f"{NAME}:{name}" if qualified else name
    return "\n".join([
        f"(symbol {q(nm)}", "(pin_numbers (hide yes))", "(pin_names (hide yes))",
        "(exclude_from_sim no) (in_bom no) (on_board yes) (in_pos_files no) (duplicate_pin_numbers_are_jumpers no)",
        prop("Reference", prefix, 0, 2.54, False, FS), prop("Value", name, 0, -2.54, False, FS),
        prop("Footprint", ""), prop("Datasheet", ""), prop("Description", descr),
        f"(symbol {q(name + '_0_1')}",
        "(circle (center 0 0) (radius 0.762) (stroke (width 0.254) (type default)) (fill (type none)))", ")",
        f"(symbol {q(name + '_1_1')}",
        "(pin passive line (at 2.54 0 180) (length 1.778) (name \"1\" (effects (font (size 1.27 1.27)))) "
        "(number \"1\" (effects (font (size 1.27 1.27)))))", ")", "(embedded_fonts no))"])


XP = [19.05, 12.7, 6.35, 0, -6.35, -12.7, -19.05]
SYM_DEFS = {
    "XIAO_X1": ("X", "XIAO socket, 5V column", 7.62, 21.59, -21.59,
                [(str(7 - i), nm, "L", XP[i]) for i, nm in enumerate(("5V", "GND", "3V3", "D10", "D9", "D8", "D7"))]),
    "XIAO_X2": ("X", "XIAO socket, D0 to D6 column", 7.62, 21.59, -21.59,
                [(str(i + 1), f"D{i}", "R", XP[i]) for i in range(7)]),
    "SH4": ("J", "JST-SH 4-pin header", 5.08, 6.35, -6.35,
            [("1", "1", "L", 3.81), ("2", "2", "L", 1.27), ("3", "3", "L", -1.27), ("4", "4", "L", -3.81)]),
}
PADS = {"WirePad": ("WP", "Plated hand-solder pad"), "TestPad": ("TP", "Test pad, bottom side")}


def own_tree(name):
    if name in SYM_DEFS:
        p, de, h, t, b, pins = SYM_DEFS[name]
        text = own_symbol(name, p, de, h, t, b, pins, True)
    else:
        text = pad_symbol(name, PADS[name][0], PADS[name][1], True)
    return parse(tokenize(text))[0]


def xform(px, py, ang):
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[ang]


# ------------------------------------------------------------------------------------------------- the sheet
class Sheet:
    def __init__(self):
        self.syms, self.wires, self.junctions, self.ncs, self.labels, self.texts, self.lib_ids = [], [], set(), [], [], [], []
        self.pins = {}
        self.npwr = 0

    def place(self, ref, lib_id, x, y, ang=0, value="", fields=None, footprint="", ref_at=None, val_at=None,
              in_bom=True, on_board=True, in_pos=True, dnp=False):
        if lib_id not in self.lib_ids:
            self.lib_ids.append(lib_id)
        lib, nm = lib_id.split(":")
        tree = own_tree(nm) if lib == NAME else stock(lib, nm)
        pins = {}
        for num, (px, py) in pins_of(tree).items():
            dx, dy = xform(px, py, ang)
            pins[num] = (round(x + dx, 4), round(y + dy, 4))
        self.pins[ref] = pins
        self.syms.append(dict(ref=ref, lib_id=lib_id, x=x, y=y, ang=ang, value=value, fields=fields or {},
                              footprint=footprint, ref_at=ref_at, val_at=val_at, in_bom=in_bom, on_board=on_board,
                              in_pos=in_pos, dnp=dnp, nums=list(pins)))
        return pins

    def p(self, ref, num):
        return self.pins[ref][num]

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                assert a[0] == b[0] or a[1] == b[1], (a, b)
                self.wires.append(((round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4))))

    def junction(self, x, y):
        self.junctions.add((round(x, 4), round(y, 4)))

    def nc(self, pt):
        self.ncs.append(pt)

    def label(self, name, x, y, just="left"):
        self.labels.append((name, round(x, 4), round(y, 4), just))

    def text(self, s, x, y, size=FT, bold=False):
        self.texts.append((s, x, y, size, bold))

    def power(self, kind, x, y):
        self.npwr += 1
        pre = "#FLG" if kind == "PWR_FLAG" else "#PWR"
        ref = f"{pre}{self.npwr:02d}"
        self.place(ref, f"power:{kind}", x, y, value=kind, in_bom=False, on_board=False, in_pos=False,
                   val_at=None if kind == "GND" else (x, y - 3.81))
        return ref

    def gnd(self, x, y, drop=2.54):
        self.wire((x, y), (x, y + drop))
        self.power("GND", x, y + drop)

    def stub(self, ref, num, net, dx):
        """A horizontal wire from a pin with a net label at its far end."""
        x, y = self.p(ref, num)
        self.wire((x, y), (x + dx, y))
        self.label(net, x + dx if dx > 0 else x + dx, y, "right" if dx < 0 else "left")

    def part(self, ref, lib_id, x, y, ang, key, ref_at=None, val_at=None):
        b = D.BOM[key]
        fields = {"LCSC": b[2], "Manufacturer": b[3], "MPN": b[4], "Alt Manufacturer": b[5], "Alt MPN": b[6],
                  "Alt Distributors": b[7], "Alt Note": b[8]}
        return self.place(ref, lib_id, x, y, ang, b[0], fields, f"{NAME}:{b[1]}", ref_at, val_at)


def build():
    s = Sheet()
    # ------------------------------------------------------------------ battery inputs, fuses, bulk bank
    s.text("Battery inputs and bulk bank", 17.78, 22.86, FT, True)
    y1, y2, yg = 33.02, 53.34, 62.23
    for ref, y, f in (("WP1", y1, "F1"), ("WP6", y2, "F2")):
        val = D.WIRE_PADS[ref][0]
        s.place(ref, f"{NAME}:WirePad", 20.32, y, 0, val, footprint=f"{NAME}:WirePad_H{D.WIRE_PADS[ref][3]}_D{D.WIRE_PADS[ref][4]}",
                in_bom=False, in_pos=False, ref_at=(20.32, y - 2.54), val_at=(20.32, y + 2.54))
        s.part(f, "Device:Fuse", 35.56, y, 90, "FUSE", ref_at=(35.56, y - 2.54), val_at=(35.56, y + 2.54))
        s.wire(s.p(ref, "1"), s.p(f, "1"))
        s.wire(s.p(f, "2"), (50.8, y))
    s.label("PACK1", 25.4, y1)
    s.label("PACK2", 25.4, y2)
    s.wire((50.8, y1), (50.8, y2))
    s.junction(50.8, y1)
    for ref, y in (("WP2", y1 + 8.89), ("WP5", y2 + 8.89)):
        val = D.WIRE_PADS[ref][0]
        s.place(ref, f"{NAME}:WirePad", 20.32, y, 0, val, footprint=f"{NAME}:WirePad_H{D.WIRE_PADS[ref][3]}_D{D.WIRE_PADS[ref][4]}",
                in_bom=False, in_pos=False, ref_at=(20.32, y - 2.54), val_at=(20.32, y + 2.54))
        x, yy = s.p(ref, "1")
        s.wire((x, yy), (x + 3.81, yy))
        s.gnd(x + 3.81, yy)
    xs = [58.42, 72.39, 86.36, 100.33]
    for i, x in enumerate(xs):
        c = f"C{i + 1}"
        s.part(c, "Device:C_Polarized", x, y1 + 12.7, 0, "CAP", ref_at=(x + 3.81, y1 + 3.81),
               val_at=(x + 3.81, y1 + 13.97))
        s.syms[-1]["val_ang"] = 90
        s.wire((x, y1), s.p(c, "1"))
        s.wire(s.p(c, "2"), (x, yg))
        s.junction(x, y1)
        if i < 3:
            s.junction(x, yg) if i else None
    s.wire((50.8, y1), (xs[-1], y1), (113.03, y1))
    s.junction(xs[-1], y1)
    s.wire((xs[0], yg), (113.03, yg))
    s.junction(xs[-1], yg)
    s.label("VBAT", 104.14, y1)
    s.gnd(66.04, yg)
    s.junction(66.04, yg)
    s.power("PWR_FLAG", 107.95, yg)
    s.junction(107.95, yg)
    for ref, y in (("WP3", y1), ("WP4", yg)):
        val = D.WIRE_PADS[ref][0]
        s.place(ref, f"{NAME}:WirePad", 115.57, y, 180, val,
                footprint=f"{NAME}:WirePad_H{D.WIRE_PADS[ref][3]}_D{D.WIRE_PADS[ref][4]}", in_bom=False, in_pos=False,
                ref_at=(115.57, y - 2.54), val_at=(115.57, y + 2.54))
    # ------------------------------------------------------------------ 5 V feeds
    s.text("5 V from the Matrix", 17.78, 83.82, FT, True)
    xr = 40.64
    rows = [("F3", "D1", 95.25, "5V_F3", "5V_XIAO")]
    ww = D.WIRE_PADS["WP7"]
    s.place("WP7", f"{NAME}:WirePad", 20.32, 95.25, 0, ww[0], footprint=f"{NAME}:WirePad_H{ww[3]}_D{ww[4]}", in_bom=False,
            in_pos=False, ref_at=(20.32, 92.71), val_at=(20.32, 97.79))
    s.wire(s.p("WP7", "1"), (xr, 95.25))
    s.label("5V_IN", 25.4, 95.25)
    s.power("PWR_FLAG", 33.02, 95.25)
    s.junction(33.02, 95.25)
    for t, d, y, mid, out in rows:
        s.place(t, "Device:NetTie_2", 48.26, y, 0, "Bridged site", footprint=f"{NAME}:NetTie_0603_Site", in_bom=False,
                in_pos=False, ref_at=(48.26, y - 2.54), val_at=(48.26, y + 2.54))
        s.wire((xr, y), s.p(t, "1"))
        key = d
        s.part(d, "Device:D_Schottky", 68.58, y, 180, key, ref_at=(68.58, y - 3.175), val_at=(68.58, y + 3.175))
        s.wire(s.p(t, "2"), s.p(d, "2"))
        s.label(mid, 53.34, y)
        s.wire(s.p(d, "1"), (88.9, y))
        s.label(out, 88.9, y)
    y = 118.11
    s.place("F5", "Device:NetTie_2", 48.26, y, 0, "Bridged site", footprint=f"{NAME}:NetTie_0603_Site", in_bom=False,
            in_pos=False, ref_at=(48.26, y - 2.54), val_at=(48.26, y + 2.54))
    s.wire((xr, y), s.p("F5", "1"))
    s.wire(s.p("F5", "2"), (88.9, y))
    s.label("5V_FLOW", 88.9, y)
    y = 129.54
    s.place("JP2", "Jumper:SolderJumper_2_Open", 50.8, y, 0, "Open",
            footprint=f"{NAME}:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", in_bom=False, in_pos=False,
            ref_at=(50.8, y - 3.175), val_at=(50.8, y + 3.175))
    s.wire((xr, y), s.p("JP2", "1"))
    s.wire(s.p("JP2", "2"), (88.9, y))
    s.label("J3_P2", 88.9, y)
    s.wire((xr, 95.25), (xr, 129.54))
    s.place("F4", "Device:NetTie_2", 48.26, 106.68, 0, "Bridged site", footprint=f"{NAME}:{D.TIE_FP['F4']}", in_bom=False,
            in_pos=False, ref_at=(48.26, 104.14), val_at=(48.26, 109.22))
    s.wire((xr, 106.68), s.p("F4", "1"))
    s.wire(s.p("F4", "2"), (88.9, 106.68))
    s.label("5V_F4", 88.9, 106.68)
    for yy in (106.68, 118.11):
        s.junction(xr, yy)
    # ------------------------------------------------------------------ MaixCAM feed, ideal diode
    s.text("MaixCAM feed, ideal diode", 17.78, 172.72, FT, True)
    xs0 = 33.02
    for ref, lib, key, xx, yy, pins in (
            ("Q10", "Transistor_FET:Q_PMOS_GSD", "PFET", xs0, 185.42, (("1", "CAM_G"), ("2", "5V_CAM"), ("3", "5V_F4"))),
            ("Q11", "Transistor_BJT:Q_PNP_BEC", "PNP", xs0 + 35.56, 185.42, (("1", "CAM_B"), ("2", "5V_IN"), ("3", "CAM_B"))),
            ("Q12", "Transistor_BJT:Q_PNP_BEC", "PNP", xs0 + 71.12, 185.42, (("1", "CAM_B"), ("2", "5V_CAM"), ("3", "CAM_G")))):
        s.part(ref, lib, xx, yy, 0, key, ref_at=(xx + 9.525, yy - 1.905), val_at=(xx + 11.43, yy + 0.635))
        for num, net in pins:
            px, py = s.p(ref, num)
            if abs(px - xx) > abs(py - yy):
                s.wire((px, py), (px - 5.08, py)); s.label(net, px - 5.08, py, "right")
            else:
                dy = -2.54 if py < yy else 2.54
                s.wire((px, py), (px, py + dy), (px + 5.08, py + dy)); s.label(net, px + 5.08, py + dy)
    for ref, key, xx, net in (("R10", "R680", xs0 + 101.6, "CAM_B"), ("R11", "R3K3", xs0 + 121.92, "CAM_G")):
        s.part(ref, "Device:R", xx, 184.15, 0, key, ref_at=(xx + 4.445, 182.88), val_at=(xx + 4.445, 185.42))
        px, py = s.p(ref, "1")
        s.wire((px, py), (px, py - 2.54), (px + 5.08, py - 2.54)); s.label(net, px + 5.08, py - 2.54)
        px, py = s.p(ref, "2")
        s.gnd(px, py)
    # ------------------------------------------------------------------ XIAO
    s.text("XIAO ESP32-S3, plugged into X1 and X2", 148.59, 20.32, FT, True)
    xa, xb, yc = 170.18, 195.58, 50.8
    s.place("X1", f"{NAME}:XIAO_X1", xa, yc, 0, "1x7 socket", footprint=f"{NAME}:{D.BOM['SOCKET'][1]}",
            ref_at=(xa, yc - 24.13), val_at=(xa, yc + 24.13),
            fields=dict(zip(("LCSC", "Manufacturer", "MPN", "Alt Manufacturer", "Alt MPN", "Alt Distributors", "Alt Note"),
                            D.BOM["SOCKET"][2:])))
    s.place("X2", f"{NAME}:XIAO_X2", xb, yc, 0, "1x7 socket", footprint=f"{NAME}:{D.BOM['SOCKET'][1]}",
            ref_at=(xb, yc - 24.13), val_at=(xb, yc + 24.13),
            fields=dict(zip(("LCSC", "Manufacturer", "MPN", "Alt Manufacturer", "Alt MPN", "Alt Distributors", "Alt Note"),
                            D.BOM["SOCKET"][2:])))
    s.stub("X1", "7", "5V_XIAO", -7.62)
    s.stub("X1", "6", "GND", -7.62)
    s.stub("X1", "5", "3V3", -7.62)
    s.stub("X1", "4", "SDA", -7.62)
    s.nc(s.p("X1", "1"))
    for num, r, key, near, far in (("3", "R6", "R1K", "XIAO_RX_CAM", "CAM_TX"), ("2", "R5", "R1K", "XIAO_TX_CAM", "CAM_RX")):
        x, y = s.p("X1", num)
        rx = 137.16
        s.part(r, "Device:R", rx, y, 270, key, ref_at=(rx, y - 1.905), val_at=(rx, y + 1.905))
        s.wire((x, y), s.p(r, "1"))
        s.label(near, s.p(r, "1")[0] + 1.27, y)
        s.wire(s.p(r, "2"), (rx - 7.62, y))
        s.label(far, rx - 7.62, y, "right")
    for num in ("1", "3", "7"):
        s.nc(s.p("X2", num))
    for num, r, ang, a, b, near, far in (("5", "R1", 270, "2", "1", "XIAO_RX_FC", "FC_TX"),
                                         ("4", "R2", 270, "2", "1", "XIAO_TX_FC", "FC_RX"),
                                         ("2", "R7", 90, "1", "2", "XIAO_RX_FLOW", "FLOW_TX")):
        x, y = s.p("X2", num)
        rx = 231.14
        s.part(r, "Device:R", rx, y, ang, "R1K", ref_at=(rx, y - 1.905), val_at=(rx, y + 1.905))
        s.wire((x, y), s.p(r, a))
        s.label(near, x + 1.27, y)
        s.wire(s.p(r, b), (rx + 7.62, y))
        s.label(far, rx + 7.62, y)
    s.stub("X2", "6", "SCL", 7.62)
    # ------------------------------------------------------------------ I2C pull-ups
    s.text("I2C pull-ups", 111.76, 96.52, FT, True)
    for r, y, a, b, na, nb in (("R8", 106.68, "2", "1", "3V3", "SCL"), ("R9", 116.84, "1", "2", "3V3", "SDA")):
        s.part(r, "Device:R", 124.46, y, 90 if a == "1" else 270, "R2K", ref_at=(124.46, y - 1.905), val_at=(124.46, y + 1.905))
        s.wire(s.p(r, a), (116.84, y))
        s.label(na, 116.84, y, "right")
        s.wire(s.p(r, b), (132.08, y))
        s.label(nb, 132.08, y)
    # ------------------------------------------------------------------ plugs
    s.text("Module plugs, JST-SH: pin 1 ground, pin 2 supply", 148.59, 81.28, FT, True)
    plugs = (("J3", "FC, Matrix UART", 171.45, 101.6, ("GND", "J3_P2", "FC_TX", "FC_RX"), "SH4"),
             ("J5", "FLOW, flow sensor", 245.11, 101.6, ("GND", "5V_FLOW", "FLOW_TX", None), "SH4"),
             ("J6", "MAIX, MaixCAM", 171.45, 137.16, ("GND", "5V_CAM", "CAM_RX", "CAM_TX"), "SH4"))
    for ref, caption, x, y, nets, sym in plugs:
        s.part(ref, f"{NAME}:{sym}", x, y, 0, sym, ref_at=(x + 7.62, y - 2.54), val_at=(x + 8.89, y + 1.27))
        s.text(caption, x - 5.08, y - 12.7, FS, False)
        for i, net in enumerate(nets):
            num = str(i + 1)
            if net is None:
                s.nc(s.p(ref, num))
            elif net == "GND":
                px, py = s.p(ref, num)
                s.wire((px, py), (px - 5.08, py))
                s.label("GND", px - 5.08, py, "right")
            else:
                s.stub(ref, num, net, -5.08)
    # ------------------------------------------------------------------ range sensor, soldered wires
    s.text("TOF, range sensor, soldered wires", 228.6, 124.46, FS, False)
    for i, ref in enumerate(("WP11", "WP12", "WP13", "WP14")):
        ww = D.WIRE_PADS[ref]
        y = 129.54 + i * 7.62
        s.place(ref, f"{NAME}:WirePad", 233.68, y, 0, ww[0], footprint=f"{NAME}:{D.wire_fp(ref)}", in_bom=False,
                in_pos=False, ref_at=(228.6, y), val_at=None)
        px, py = s.p(ref, "1")
        s.wire((px, py), (px + 7.62, py))
        s.label(ww[5], px + 7.62, py)
    # ------------------------------------------------------------------ filter on the FC receive line, with R1
    s.text("FC receive filter, 220 pF with R1", 111.76, 122.555, FS, False)
    s.part("C5", "Device:C", 124.46, 132.08, 0, "C220P", ref_at=(133.35, 130.81), val_at=(135.89, 134.62))
    px, py = s.p("C5", "1")
    s.wire((px, py), (px, py - 1.27))
    s.label("XIAO_RX_FC", px, py - 1.27)
    px, py = s.p("C5", "2")
    s.gnd(px, py)
    # ------------------------------------------------------------------ test pads
    s.text("Test pads, bottom side", 17.78, 144.78, FT, True)
    for i, (tp, (net, _x, _y)) in enumerate(D.TEST_PADS.items()):
        col, row = i % 7, i // 7
        x, y = 22.86 + col * 27.94, 153.67 + row * 10.16
        s.place(tp, f"{NAME}:TestPad", x, y, 0, "Test pad", footprint=f"{NAME}:TestPad_B_D1.0", in_bom=False, in_pos=False,
                ref_at=(x, y - 2.54))
        px, py = s.p(tp, "1")
        s.wire((px, py), (px + 3.81, py))
        s.label(net, px + 3.81, py)
    s.text(D.STATUS, 17.78, 15.24, FS, False)
    return s


# --------------------------------------------------------------------------------------------------- output
def font(size, bold=False):
    return f"(font (size {n(size)} {n(size)}){' (bold yes)' if bold else ''})"


def field(name, val, at, ang, hide, size=FS):
    h = " (hide yes)" if hide else ""
    return (f"(property {q(name)} {q(val)} (at {n(at[0])} {n(at[1])} {ang}) (show_name no) (do_not_autoplace no){h} "
            f"(effects {font(size)}))")


def emit(s, root):
    out = []
    for a, b in s.wires:
        out.append(f"(wire (pts (xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])})) (stroke (width 0) (type default)) "
                   f"(uuid {q(uid(f'w{a}{b}'))}))")
    for x, y in sorted(s.junctions):
        out.append(f"(junction (at {n(x)} {n(y)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid(f'j{x}{y}'))}))")
    for x, y in s.ncs:
        out.append(f"(no_connect (at {n(x)} {n(y)}) (uuid {q(uid(f'nc{x}{y}'))}))")
    for nm, x, y, just in s.labels:
        ang = 0 if just == "left" else 180
        jj = "left bottom" if just == "left" else "right bottom"
        out.append(f"(label {q(nm)} (at {n(x)} {n(y)} {ang}) (effects {font(FS)} (justify {jj})) "
                   f"(uuid {q(uid(f'l{nm}{x}{y}'))}))")
    for t, x, y, size, bold in s.texts:
        out.append(f"(text {q(t)} (exclude_from_sim no) (at {n(x)} {n(y)} 0) (effects {font(size, bold)} (justify left top)) "
                   f"(uuid {q(uid(f't{t}{x}{y}'))}))")
    for p in s.syms:
        fang = 90 if p["ang"] in (90, 270) else 0
        fang = 0 if p["lib_id"].startswith("power:") else fang
        ref_at = p["ref_at"] or (p["x"], p["y"] - 3.81)
        val_at = p["val_at"] or (p["x"], p["y"] + 3.81)
        hidden_ref = p["ref"].startswith("#")
        hide_val = p["lib_id"] == "power:PWR_FLAG" or p["lib_id"].endswith(":TestPad")
        o = [f"(symbol (lib_id {q(p['lib_id'])}) (at {n(p['x'])} {n(p['y'])} {p['ang']}) (unit 1) (body_style 1) "
             f"(exclude_from_sim no) (in_bom {'yes' if p['in_bom'] else 'no'}) (on_board {'yes' if p['on_board'] else 'no'}) "
             f"(in_pos_files {'yes' if p['in_pos'] else 'no'}) (dnp {'yes' if p['dnp'] else 'no'}) (uuid {q(uid('s' + p['ref']))})",
             field("Reference", p["ref"], ref_at, fang, hidden_ref),
             field("Value", p["value"], val_at, p.get("val_ang", fang), hide_val),
             field("Footprint", p["footprint"], (p["x"], p["y"]), 0, True),
             field("Datasheet", "", (p["x"], p["y"]), 0, True), field("Description", "", (p["x"], p["y"]), 0, True)]
        for k, v in p["fields"].items():
            o.append(field(k, v, (p["x"], p["y"]), 0, True))
        for num in p["nums"]:
            o.append(f"(pin {q(num)} (uuid {q(uid('p' + p['ref'] + num))}))")
        o.append(f"(instances (project {q(NAME)} (path {q('/' + root)} (reference {q(p['ref'])}) (unit 1)))))")
        out.append("\n".join(o))
    return out


WKS = """(page_layout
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


def main():
    root = uid("root")
    s = build()
    libsyms = []
    for lid in s.lib_ids:
        lib, nm = lid.split(":")
        libsyms.append(sx(own_tree(nm)) if lib == NAME else sx(stock(lib, nm)))
    body = [f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {q(root)}) (paper "A4")',
            f'(title_block (title {q(D.TITLE)}) (date {q(D.DATE)}) (rev {q(D.REV)}) (company {q(D.DRAWN)}))',
            "(lib_symbols", *libsyms, ")"]
    body += emit(s, root)
    body += ['(sheet_instances (path "/" (page "1")))', "(embedded_fonts no))"]
    with open(os.path.join(HERE, NAME + ".kicad_sch"), "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")
    lib = ['(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")']
    for nm, (p, de, h, t, b, pins) in SYM_DEFS.items():
        lib.append(own_symbol(nm, p, de, h, t, b, pins, False))
    for nm, (p, de) in PADS.items():
        lib.append(pad_symbol(nm, p, de, False))
    lib.append(")")
    with open(os.path.join(HERE, NAME + ".kicad_sym"), "w", encoding="utf-8") as f:
        f.write("\n".join(lib) + "\n")
    with open(os.path.join(HERE, "sym-lib-table"), "w") as f:
        f.write(f'(sym_lib_table\n  (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")'
                '(options "")(descr "Carrier board symbols"))\n)\n')
    with open(os.path.join(HERE, "fp-lib-table"), "w") as f:
        f.write(f'(fp_lib_table\n  (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.pretty")'
                '(options "")(descr "Carrier board footprints"))\n)\n')
    with open(os.path.join(HERE, NAME + ".kicad_wks"), "w") as f:
        f.write(WKS)
    classes = [
        dict(name="Default", clearance=0.2, track_width=0.2, via_diameter=0.7, via_drill=0.3, microvia_diameter=0.3,
             microvia_drill=0.1, diff_pair_width=0.2, diff_pair_gap=0.25, diff_pair_via_gap=0.25, wire_width=6, bus_width=12,
             line_style=0, pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", priority=2147483647),
        dict(name="P5V", clearance=0.2, track_width=0.6, via_diameter=0.7, via_drill=0.3, microvia_diameter=0.3,
             microvia_drill=0.1, diff_pair_width=0.2, diff_pair_gap=0.25, diff_pair_via_gap=0.25, wire_width=6, bus_width=12,
             line_style=0, pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", priority=0),
    ]
    patterns = [dict(netclass="P5V", pattern="/" + p) for p in ("5V_IN", "5V_F3", "5V_F4", "5V_FLOW", "5V_XIAO", "5V_CAM", "J3_P2")]
    pro = {"meta": {"filename": NAME + ".kicad_pro", "version": 3},
           "board": {"design_settings": {"defaults": {}, "rules": {"min_clearance": 0.127}}},
           "net_settings": {"classes": classes, "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
                            "netclass_patterns": patterns},
           "schematic": {"page_layout_descr_file": NAME + ".kicad_wks", "legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[root, "Root"]], "text_variables": {}}
    with open(os.path.join(HERE, NAME + ".kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)


if __name__ == "__main__":
    main()
