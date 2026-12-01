#!/usr/bin/env python3
"""PURSUIT-1 carrier board: builds carrier.kicad_pcb from carrier.net and design.py (KiCad 10's bundled Python).

Writes the outline, holes, footprints, nets, pours, silk and the hand-placed power and short signal copper. Those
tracks are locked, so the router keeps them. The remaining signal nets are routed by route.sh.
"""
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew  # noqa: E402

import design as D  # noqa: E402

sys.path.append(os.path.expanduser("~/Documents/rlcar/hardware/rlcar-mainboard/scripts"))
import netguard  # noqa: E402

OX, OY = 150.0, 80.0
LIB = os.path.join(HERE, "carrier.pretty")
FromMM = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(FromMM(OX + x), FromMM(OY + y))


# ---------------------------------------------------------------------------------------------- netlist
def tokenize(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', s)


def parse(t, i=0):
    out = []
    i += 1
    while t[i] != ")":
        if t[i] == "(":
            nd, i = parse(t, i)
            out.append(nd)
        else:
            out.append(t[i])
            i += 1
    return out, i + 1


def kids(nd, key):
    return [c for c in nd if isinstance(c, list) and c and c[0] == key]


def val(nd, key):
    c = kids(nd, key)
    return c[0][1].strip('"') if c and len(c[0]) > 1 else ""


def read_netlist():
    with open(os.path.join(HERE, "carrier.net"), encoding="utf-8") as f:
        tree, _ = parse(tokenize(f.read()))
    comps, nets = {}, {}
    for c in kids(kids(tree, "components")[0], "comp"):
        fields = {val(x, "name") if False else x[1][1].strip('"'): (x[2].strip('"') if len(x) > 2 else "")
                  for fl in kids(c, "fields") for x in kids(fl, "field")}
        comps[val(c, "ref")] = dict(value=val(c, "value"), footprint=val(c, "footprint"), path=val(c, "tstamps"), fields=fields)
    for nd in kids(kids(tree, "nets")[0], "net"):
        name = val(nd, "name")
        for node in kids(nd, "node"):
            nets[(val(node, "ref"), val(node, "pin"))] = name
    return comps, nets


# ---------------------------------------------------------------------------------------------- geometry
def seg(board, a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(layer)
    s.SetWidth(FromMM(w))
    board.Add(s)


def arc(board, a, m, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*a), P(*m), P(*b))
    s.SetLayer(layer)
    s.SetWidth(FromMM(w))
    board.Add(s)


def outline(board):
    pts = D.OUTLINE
    k = len(pts)
    ends = []
    for i in range(k):
        x, y, r = pts[i]
        px, py, _ = pts[i - 1]
        nx, ny, _ = pts[(i + 1) % k]
        u = (px - x, py - y)
        v = (nx - x, ny - y)
        lu, lv = math.hypot(*u), math.hypot(*v)
        u, v = (u[0] / lu, u[1] / lu), (v[0] / lv, v[1] / lv)
        ang = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        t = r / math.tan(ang / 2)
        a = (x + u[0] * t, y + u[1] * t)
        b = (x + v[0] * t, y + v[1] * t)
        bis = (u[0] + v[0], u[1] + v[1])
        lb = math.hypot(*bis)
        bis = (bis[0] / lb, bis[1] / lb)
        d = r / math.sin(ang / 2)
        c = (x + bis[0] * d, y + bis[1] * d)
        m = (c[0] - bis[0] * r, c[1] - bis[1] * r)
        arc(board, a, m, b)
        ends.append((a, b))
    for i in range(k):
        seg(board, ends[i][1], ends[(i + 1) % k][0])


def slots(board):
    r = D.SLOT_W / 2
    h = (D.SLOT_L - D.SLOT_W) / 2
    for _ref, (x, y) in D.SLOTS.items():
        l = math.hypot(x, y)
        ux, uy = x / l, y / l          # radial
        vx, vy = -uy, ux
        c1 = (x + ux * h, y + uy * h)
        c2 = (x - ux * h, y - uy * h)
        a1 = (c1[0] + vx * r, c1[1] + vy * r)
        b1 = (c1[0] - vx * r, c1[1] - vy * r)
        a2 = (c2[0] + vx * r, c2[1] + vy * r)
        b2 = (c2[0] - vx * r, c2[1] - vy * r)
        arc(board, a1, (c1[0] + ux * r, c1[1] + uy * r), b1)
        arc(board, b2, (c2[0] - ux * r, c2[1] - uy * r), a2)
        seg(board, a1, a2)
        seg(board, b1, b2)


def rule_area(board, cx, cy, r, name, front_only=False):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    if not front_only:
        ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for k in range(24):
        ch.Append(P(cx + r * math.cos(2 * math.pi * k / 24), cy + r * math.sin(2 * math.pi * k / 24)))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    board.Add(z)


def zone(board, net, layer, pts, prio, clearance=0.25, solid=True, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(FromMM(clearance))
    z.SetMinThickness(FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(FromMM(0.25))
    z.SetThermalReliefSpokeWidth(FromMM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetIsFilled(False)
    if name:
        z.SetZoneName(name)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(P(x, y))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    board.Add(z)
    return z


def text(board, s, x, y, layer=pcbnew.F_SilkS, size=1.0, angle=0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(0.15))
    t.SetMirrored(mirror)
    if angle:
        t.SetTextAngleDegrees(angle)
    board.Add(t)


# -------------------------------------------------------------------------------------------------- build
class Router:
    def __init__(self, board, nets):
        self.b, self.nets = board, nets

    def net(self, name):
        return self.nets["/" + name] if "/" + name in self.nets else self.nets[name]

    def track(self, name, layer, w, *pts):
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(FromMM(w))
            t.SetLayer(layer)
            t.SetNet(self.net(name))
            t.SetLocked(True)
            self.b.Add(t)

    def via(self, name, x, y):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetDrill(FromMM(0.3))
        v.SetWidth(FromMM(0.7))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.net(name))
        v.SetLocked(True)
        self.b.Add(v)


def main():
    comps, pin_nets = read_netlist()
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(2)
    bds = board.GetDesignSettings()
    bds.SetBoardThickness(FromMM(0.8))
    bds.m_CopperEdgeClearance = FromMM(0.3)
    bds.m_TrackMinWidth = FromMM(0.2)
    bds.m_ViasMinSize = FromMM(0.7)
    bds.m_MinThroughDrill = FromMM(0.3)
    bds.m_MinResolvedSpokes = 1
    bds.SetAuxOrigin(P(0, 0))
    bds.SetGridOrigin(P(0, 0))
    tb = board.GetTitleBlock()
    tb.SetTitle(D.TITLE)
    tb.SetRevision(D.REV)
    tb.SetDate(D.DATE)
    tb.SetCompany(D.DRAWN)
    nets = {}
    for name in sorted(set(pin_nets.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    outline(board)
    slots(board)

    placed = {}

    def put(ref, fpname, x, y, rot, back=False):
        fp = pcbnew.FootprintLoad(LIB, fpname)
        assert fp, fpname
        fp.SetReference(ref)
        c = comps.get(ref)
        if c:
            fp.SetValue(c["value"])
            fp.SetPath(pcbnew.KIID_PATH("/" + c["path"]))
            for k in ("LCSC", "Manufacturer", "MPN", "Alt Manufacturer", "Alt MPN", "Alt Distributors", "Alt Note"):
                if c["fields"].get(k):
                    fp.SetField(k, c["fields"][k])
                    f = fp.GetField(k)
                    f.SetVisible(False)
                    f.SetLayer(pcbnew.F_Fab)
        fp.SetFPID(pcbnew.LIB_ID("carrier", fpname))
        board.Add(fp)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        if back:
            fp.Flip(P(x, y), False)
        fp.Reference().SetLayer(pcbnew.B_Fab if back else pcbnew.F_Fab)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(FromMM(0.6), FromMM(0.6)))
        fp.Reference().SetTextThickness(FromMM(0.09))
        fp.Reference().SetPosition(P(x, y))
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            key = (ref, pad.GetNumber())
            if key in pin_nets and pad.GetNumber():
                pad.SetNet(nets[pin_nets[key]])
        placed[ref] = fp
        return fp

    for ref, (key, x, y, rot, _p) in D.PLACED.items():
        put(ref, D.BOM[key][1], x, y, rot)
    for ref, (x, y, rot, _p) in D.TIES.items():
        put(ref, D.TIE_FP.get(ref, "NetTie_0603_Site"), x, y, rot)
    put(D.JUMPER[0], "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", D.JUMPER[1], D.JUMPER[2], D.JUMPER[3])
    for ref, (_v, fpn, x, y, rot, _p) in D.DNP.items():
        put(ref, fpn, x, y, rot)
    for ref, (_lab, x, y, drill, dia, _net) in D.WIRE_PADS.items():
        put(ref, D.wire_fp(ref), x, y, 0)
    for ref, (x, y, d) in D.HOLES.items():
        put(ref, f"NPTH_{d}", x, y, 0)
        rule_area(board, x, y, d / 2 + 0.48, "hole " + ref)
    for ref, (x, y) in D.SLOTS.items():
        rule_area(board, x, y, D.SLOT_L / 2 + 0.5, "slot " + ref)
    for ref, (x, y) in D.FIDUCIALS.items():
        put(ref, "Fiducial_1mm_Mask2mm", x, y, 0)
        rule_area(board, x, y, 1.1, "fiducial " + ref, front_only=True)

    def pad(ref, num):
        for p in placed[ref].Pads():
            if p.GetNumber() == num:
                q = p.GetPosition()
                return (pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY)
        raise KeyError((ref, num))

    # the spec's pin map, checked on the placed copper
    for ref, num, x, y in (("X1", "7", -5.97, 48.02), ("X1", "6", -9.27, 45.48), ("X1", "5", -5.97, 42.94),
                           ("X1", "4", -9.27, 40.40), ("X1", "3", -5.97, 37.86), ("X1", "2", -9.27, 35.32),
                           ("X2", "1", 5.97, 48.02), ("X2", "2", 9.27, 45.48), ("X2", "4", 9.27, 40.40),
                           ("X2", "5", 5.97, 37.86), ("X2", "6", 9.27, 35.32),
                           ("F1", "1", -11.0, 19.75), ("F1", "2", -11.0, 25.25), ("F2", "1", 11.0, 19.75),
                           ("J6", "1", -9.50, 50.40), ("J3", "4", 9.50, 50.40), ("F5", "1", 0.62, 44.925)):
        px, py = pad(ref, num)
        assert abs(px - x) < 0.02 and abs(py - y) < 0.02, (ref, num, px, py, x, y)
    for ref, sgn in (("C1", 1), ("C3", 1), ("C2", -1), ("C4", -1)):
        px, _ = pad(ref, "1")
        cx = D.PLACED[ref][1]
        assert (px - cx) * sgn > 0, ref

    # ------------------------------------------------------------------------------------------------ pours
    G = nets["GND"]
    V = nets["/VBAT"]
    # ground pours stop 1.0 mm short of the Y 56.8 edge, which is V-scored in the assembly panel
    zone(board, G, pcbnew.B_Cu, [(-15, 13.3), (-6.4, 13.3), (-6.4, 12.3), (-4.3, 10.0), (4.3, 10.0), (6.4, 12.3), (6.4, 13.3), (15, 13.3), (15, 27), (12, 30), (12, 46), (12.5, 46.8), (12.5, 55.8),
                                 (-12.5, 55.8), (-12.5, 46.8), (-12, 46), (-12, 30), (-15, 27)], 0, 0.25, False,
         "GND plane")
    zone(board, V, pcbnew.F_Cu, [(-3.7, 11.0), (3.7, 11.0), (5.1, 12.6), (5.1, 15.6), (4.2, 17.0), (3.9, 17.4), (3.9, 22.2), (12.0, 22.2),
                                 (12.0, 26.5), (3.9, 26.5), (3.9, 31.2), (-3.9, 31.2), (-3.9, 26.5), (-12.0, 26.5),
                                 (-12.0, 22.2), (-3.9, 22.2), (-3.9, 17.4), (-4.2, 17.0), (-5.1, 15.6), (-5.1, 12.6)], 2, 0.3, True, "VBAT bus")
    for sx in (-1, 1):
        for y0, y1 in ((18.75, 21.35), (26.55, 29.15)):
            a, b = sorted((sx * 4.15, sx * 9.25))
            zone(board, G, pcbnew.F_Cu, [(a, y0), (b, y0), (b, y1), (a, y1)], 1, 0.25, True, "C return")
    # the tongue's top copper is all VBAT, ground has the whole bottom layer: the ground wire pads join the plane without spokes
    for ref in ("WP2", "WP4", "WP5"):
        for p in placed[ref].Pads():
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    # the tail also gets a top-side ground pour, which carries return current across any bottom-layer track
    zone(board, G, pcbnew.F_Cu, [(-12, 31.5), (12, 31.5), (12, 46), (12.5, 46.8), (12.5, 55.8), (-12.5, 55.8),
                                 (-12.5, 46.8), (-12, 46)], 0, 0.25, False, "GND tail")
    for x0, y0, x1, y1 in ((-7.2, 34.32, -0.6, 34.92), (2.2, 34.32, 8.7, 34.92)):
        lane = pcbnew.ZONE(board)
        lane.SetIsRuleArea(True)
        lane.SetDoNotAllowZoneFills(False)
        lane.SetDoNotAllowVias(True)
        lane.SetDoNotAllowTracks(True)
        lane.SetDoNotAllowPads(False)
        lane.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.B_Cu)
        lane.SetLayerSet(ls)
        lane.SetZoneName("I2C return lane")
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ch.Append(P(px, py))
        ch.SetClosed(True)
        lane.Outline().AddOutline(ch)
        board.Add(lane)

    for ref, (x, y, _rot, _p) in D.TIES.items():
        tie = pcbnew.ZONE(board)
        tie.SetIsRuleArea(True)
        tie.SetDoNotAllowZoneFills(True)
        tie.SetDoNotAllowVias(True)
        tie.SetDoNotAllowTracks(True)
        tie.SetDoNotAllowPads(False)
        tie.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        tie.SetLayerSet(ls)
        tie.SetZoneName("bridge " + ref)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in ((x - 0.42, y - 0.42), (x + 0.42, y - 0.42), (x + 0.42, y + 0.42), (x - 0.42, y + 0.42)):
            ch.Append(P(px, py))
        ch.SetClosed(True)
        tie.Outline().AddOutline(ch)
        board.Add(tie)

    # ------------------------------------------------------------------------------------------------ copper
    r = Router(board, nets)
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    # pack inputs
    # each 2.8 mm track starts 0.25 mm inside its pad
    r.track("PACK1", F, 2.8, (-11.0, 16.15), (-10.9, 17.2), (-10.9, 19.75), pad("F1", "1"))
    r.track("PACK2", F, 2.8, (11.0, 16.15), (10.9, 17.2), (10.9, 19.75), pad("F2", "1"))
    # capacitor returns: six vias each, clear of the pad so that an untented via cannot drink its paste
    for sx in (-1, 1):
        for y in (19.15, 28.75):
            for i in range(6):
                r.via("GND", sx * round(8.5 - 0.82 * i, 2), y)
    # 5 V strip on the bottom layer, then a branch to the two feed sites and the flow site in the centre column
    r.track("5V_IN", B, 1.2, pad("WP7", "1"), (-13.1, 17.2), (-12.44, 18.02), (-11.4, 19.0), (-11.2, 19.6))
    r.track("5V_IN", B, 2.5, (-11.2, 19.6), (-11.2, 28.3))
    r.track("5V_IN", B, 1.2, (-11.0, 30.0), (-10.6, 30.55), (-4.4, 30.55), (-2.6, 31.6), (-0.6, 32.9), (0.0, 33.4))
    zone(board, nets["/5V_IN"], B, [(-14.6, 15.6), (-12.9, 15.6), (-11.6, 18.2), (-9.95, 19.6), (-9.95, 27.6), (-9.5, 28.1),
                                    (-9.5, 31.1), (-11.6, 31.1), (-11.65, 30.0), (-12.6, 28.9), (-13.7, 27.6), (-13.7, 25.2), (-12.6, 24.4),
                                    (-12.6, 20.9), (-14.6, 17.4)], 3, 0.25, True, "5V_IN strip")
    r.track("5V_IN", B, 0.6, (0.0, 33.4), (0.0, 43.4), (0.62, 43.9))
    r.track("5V_IN", B, 0.6, (0.0, 43.4), (-4.4, 43.6), (-4.4, 45.2))
    r.via("5V_IN", -4.4, 45.2)
    r.track("5V_IN", F, 0.5, (-4.4, 45.2), pad("F3", "1"))
    # F4 and Q10's drain: three vias from the strip end to F4 pad 1, then F4 pad 2 to the drain, top side
    zone(board, nets["/5V_IN"], F, [(-13.7, 26.95), (-12.0, 26.95), (-12.0, 28.2), (-11.45, 28.3), (-11.45, 29.0), (-12.2, 29.0), (-12.9, 28.5),
                                    (-13.7, 27.6)], 3, 0.25, True, "F4 supply")
    for x, y in ((-13.3, 27.3), (-12.45, 28.5), (-11.65, 28.6)):
        r.via("5V_IN", x, y)
    zone(board, nets["/5V_F4"], F, [(-11.25, 26.95), (-9.55, 26.95), (-9.55, 29.55), (-10.4, 29.55), (-10.8, 28.9), (-10.8, 28.3), (-11.25, 28.0)],
         3, 0.25, True, "Q10 drain")
    # Q11 emitter: its own via on the 5 V column, not the power run to Q10
    r.track("5V_IN", F, 0.25, pad("Q11", "2"), (3.22, 32.0))
    r.via("5V_IN", 3.22, 32.0)
    r.track("5V_IN", B, 0.25, (3.22, 32.0), (0.9, 32.9), (0.0, 33.4))
    r.via("5V_IN", 0.62, 43.9)
    r.track("5V_IN", F, 0.5, (0.62, 43.9), pad("F5", "1"))
    r.track("5V_IN", F, 0.25, (0.62, 43.9), (2.6, 43.9), (2.6, 47.2), pad("JP2", "1"))
    r.track("5V_F3", F, 0.5, pad("F3", "2"), (-0.55, 45.95), pad("D1", "2"))
    r.track("5V_XIAO", F, 0.6, pad("D1", "1"), (-4.6, 47.55), pad("X1", "7"))
    # MaixCAM feed: Q10 source, five vias, a 3.4 mm strip down the west edge on the bottom layer, inboard of H5, to J6 pin 2
    zone(board, nets["/5V_CAM"], F, [(-9.4, 30.0), (-8.6, 30.0), (-8.0, 30.9), (-8.0, 33.35), (-10.45, 33.35), (-10.45, 31.8), (-9.4, 31.5)],
         3, 0.25, True, "Q10 source")
    for x, y in ((-9.2, 32.1), (-8.35, 31.9), (-10.05, 32.5), (-9.2, 32.95), (-8.4, 32.75)):
        r.via("5V_CAM", x, y)
    zone(board, nets["/5V_CAM"], B, [(-11.65, 31.65), (-7.95, 31.65), (-7.95, 33.9), (-8.25, 34.2), (-8.25, 43.0), (-7.2, 44.0), (-7.2, 49.75),
                                     (-7.85, 50.4), (-7.85, 51.0), (-8.0, 51.4), (-8.0, 52.5), (-9.0, 52.5), (-9.0, 51.4), (-9.35, 50.6), (-9.35, 49.0),
                                     (-11.65, 46.4)], 3, 0.25, True, "5V_CAM strip")
    zone(board, nets["/5V_CAM"], F, [(-9.0, 47.6), (-7.6, 47.6), (-7.6, 49.2), (-8.15, 49.5), (-8.15, 51.2), (-8.85, 51.2), (-8.85, 49.5), (-9.0, 49.2)],
         3, 0.25, True, "J6 supply")
    for x, y in ((-8.6, 48.0), (-8.6, 48.85), (-7.9, 48.4)):
        r.via("5V_CAM", x, y)
    r.via("5V_CAM", -8.5, 51.95)
    r.track("5V_CAM", F, 0.6, (-8.5, 51.95), pad("J6", "2"))
    # sense line, Q10 source pad to Q12 emitter, under 1 mA; the gate line runs outside the source vias
    r.track("5V_CAM", F, 0.2, (-9.0, 30.4), (-4.7, 30.4), (-4.45, 30.65), (-4.45, 31.5), (-4.3, 31.65), (-1.4, 31.65), (-0.95, 32.05), pad("Q12", "2"))
    r.track("CAM_G", F, 0.2, pad("Q10", "1"), (-10.9, 31.6), (-11.15, 31.85), (-11.15, 33.4), (-10.7, 33.85), (-4.65, 33.85), (-4.4, 33.6), (-4.4, 32.75), (-4.2, 32.55), pad("R11", "1"))
    r.track("CAM_G", F, 0.2, pad("R11", "1"), (-3.2, 33.06), pad("Q12", "3"))
    r.track("CAM_B", F, 0.2, pad("Q12", "1"), pad("Q11", "1"), (3.7, 34.01), pad("R10", "1"))
    r.track("CAM_B", F, 0.2, pad("Q11", "3"), (0.5, 33.45), (0.5, 34.01))
    r.track("GND", F, 0.25, pad("R11", "2"), (-2.95, 33.9))
    r.via("GND", -2.85, 33.95)
    r.track("GND", F, 0.25, pad("R10", "2"), (3.3, 33.05))
    r.via("GND", 3.3, 33.05)
    # ground ties: the R11 island on the bottom layer to the top pour south of SDA, and the top pour north of SDA to the plane
    r.via("GND", -2.6, 36.3)
    r.via("GND", 8.0, 32.8)
    # I2C: along the top of the tail, then on the bottom layer to the range-sensor pads on the nose side
    r.track("SDA", F, 0.2, (-7.57, 34.588), (9.7, 34.588), (10.0, 34.32), (10.0, 30.7))
    r.via("SDA", 10.0, 30.7)
    r.track("SDA", B, 0.2, (10.0, 30.7), (10.0, 29.9), (11.8, 28.1), (11.8, 20.75), (12.4, 20.2), pad("WP13", "1"))
    # one short bottom-layer hop under the D8 run into R5
    r.via("SDA", -7.57, 34.588)
    r.track("SDA", B, 0.2, (-7.57, 34.588), (-7.62, 34.9), (-7.62, 36.62))
    r.via("SDA", -7.62, 36.62)
    r.track("SDA", F, 0.2, (-7.62, 36.62), (-7.62, 40.5))
    r.track("SCL", F, 0.2, pad("X2", "6"), (10.5, 35.42), (11.0, 34.92), (11.0, 30.0))
    r.via("SCL", 11.0, 30.0)
    r.track("SCL", B, 0.2, (11.0, 30.0), (12.2, 28.8), (12.2, 22.75), (12.8, 22.15), pad("WP14", "1"))
    # short straight runs from the XIAO to its series parts
    for net, a, b in (("XIAO_TX_CAM", ("X1", "2"), ("R5", "1")), ("XIAO_RX_CAM", ("X1", "3"), ("R6", "1")),
                      ("SDA", ("X1", "4"), ("R9", "2")), ("XIAO_RX_FC", ("X2", "5"), ("R1", "2")),
                      ("XIAO_TX_FC", ("X2", "4"), ("R2", "2")), ("XIAO_RX_FLOW", ("X2", "2"), ("R7", "1")),
                      ("SCL", ("X2", "6"), ("R8", "1"))):
        r.track(net, F, 0.25, pad(*a), pad(*b))
    # the optional 220 pF site on the FC receive line
    r.track("XIAO_RX_FC", F, 0.2, (4.35, 37.96), (4.35, 38.75))
    r.via("XIAO_RX_FC", 4.35, 38.75)
    r.track("XIAO_RX_FC", B, 0.2, (4.35, 38.75), (4.35, 41.25))
    r.via("XIAO_RX_FC", 4.35, 41.25)
    r.track("XIAO_RX_FC", F, 0.2, (4.35, 41.25), pad("C5", "1"))
    r.track("GND", F, 0.3, pad("C5", "2"), (4.55, 44.55))
    r.via("GND", 4.55, 44.55)
    # 3V3: the R8 and R9 pull-ups, the XIAO pin and the range-sensor pad
    r.track("3V3", F, 0.25, pad("R9", "1"), (-0.85, 39.75), (0.0, 39.2), (0.0, 36.3), (1.0, 35.8), pad("R8", "2"))
    r.via("3V3", -0.85, 39.75)
    r.track("3V3", B, 0.25, (-0.85, 39.75), (-0.85, 40.95), (-1.15, 41.2), (-5.0, 41.2), (-5.5, 41.9))
    r.via("3V3", -5.5, 41.9)
    r.track("3V3", F, 0.25, (-5.5, 41.9), (-5.5, 43.04), pad("X1", "5"))
    r.track("3V3", F, 0.25, pad("R8", "2"), (1.78, 36.35))
    r.via("3V3", 1.78, 36.35)
    r.track("3V3", B, 0.25, (1.78, 36.35), (1.78, 34.18), (2.03, 33.93), (5.0, 33.93))
    r.via("3V3", 5.0, 33.93)
    r.track("3V3", F, 0.25, (5.0, 33.93), (8.95, 33.93), (9.3, 33.58), (9.3, 33.3))
    r.via("3V3", 9.3, 33.3)
    r.track("3V3", B, 0.25, (9.3, 33.3), (9.0, 33.0), (9.0, 30.2), (11.4, 27.8), (11.4, 18.75), (12.2, 18.2), pad("WP12", "1"))
    r.track("GND", B, 0.3, pad("WP11", "1"), (12.45, 17.05), (11.85, 17.85))
    # MaixCAM UART: bottom layer from the series resistors, down the inboard side of X1 and under the plug row
    r.track("CAM_RX", F, 0.2, pad("R5", "2"), (-0.95, 36.15))
    r.via("CAM_RX", -0.95, 36.15)
    r.track("CAM_RX", B, 0.2, (-0.95, 36.15), (-1.8, 37.0), (-6.85, 37.0), (-6.85, 49.6), (-7.5, 50.35), (-7.5, 51.95))
    r.via("CAM_RX", -7.5, 51.95)
    r.track("CAM_RX", F, 0.2, (-7.5, 51.95), pad("J6", "3"))
    r.track("CAM_TX", F, 0.2, pad("R6", "2"), (-1.78, 38.95))
    r.via("CAM_TX", -1.78, 38.95)
    r.track("CAM_TX", B, 0.2, (-1.78, 38.95), (-1.78, 39.5), (-6.3, 39.5), (-6.3, 50.55), (-6.5, 50.75), (-6.5, 51.95))
    r.via("CAM_TX", -6.5, 51.95)
    r.track("CAM_TX", F, 0.2, (-6.5, 51.95), pad("J6", "4"))
    # Matrix UART: bottom layer between the centre column and the plug
    r.track("FC_TX", F, 0.2, pad("R1", "1"), (0.95, 38.9))
    r.via("FC_TX", 0.95, 38.9)
    # FC_TX and FC_RX turn east of C5 (X 5.4 and 5.9), so that they no longer wall C5's ground off from the XIAO ground pin
    r.track("FC_TX", B, 0.2, (0.95, 38.9), (0.95, 42.0), (1.3, 42.35), (5.0, 42.35), (5.4, 42.75), (5.4, 50.3), (5.8, 50.7), (7.9, 50.7), (8.5, 51.3), (8.5, 51.95))
    r.via("FC_TX", 8.5, 51.95)
    r.track("FC_TX", F, 0.2, (8.5, 51.95), pad("J3", "3"))
    r.track("FC_RX", F, 0.2, pad("R2", "1"), (1.78, 41.5))
    r.via("FC_RX", 1.78, 41.5)
    r.track("FC_RX", B, 0.2, (1.78, 41.5), (2.23, 41.95), (5.5, 41.95), (5.9, 42.35), (5.9, 49.75), (6.3, 50.15), (9.1, 50.15), (9.5, 50.55), (9.5, 51.95))
    r.via("FC_RX", 9.5, 51.95)
    r.track("FC_RX", F, 0.2, (9.5, 51.95), pad("J3", "4"))
    # flow sensor and the optional FC 5 V through JP2
    r.track("FLOW_TX", F, 0.2, pad("R7", "2"), (1.5, 46.4), (1.5, 47.3), (0.6, 48.05), (0.6, 49.3), pad("J5", "3"))
    r.track("5V_FLOW", F, 0.4, pad("F5", "2"), (0.8, 47.1), (-0.5, 48.4), pad("J5", "2"))
    r.track("J3_P2", F, 0.25, pad("JP2", "2"), (4.3, 49.15), (7.2, 49.15), (7.5, 49.45), pad("J3", "2"))
    # ground at each plug and at the XIAO
    for ref in ("J6", "J5", "J3"):
        x, y = pad(ref, "1")
        r.track("GND", F, 0.4, (x, y), (x, 51.95))
        r.via("GND", x, 51.95)
    x, y = pad("X1", "6")
    # C5's return: the top-side ground from X1 pin 6 crosses the MaixCAM columns and drops to the plane east of them
    r.track("GND", F, 0.4, (x, y), (-5.45, 45.58))
    r.via("GND", -5.45, 45.58)
    r.track("GND", F, 0.4, (-5.45, 45.58), (-5.45, 44.75))
    r.via("GND", -5.45, 44.75)

    # --------------------------------------------------------------------------------------------------- silk
    for ref, s in (("WP1", "1+"), ("WP2", "1-"), ("WP5", "2-"), ("WP6", "2+")):
        text(board, s, D.WIRE_PADS[ref][1] - (0.35 if ref == "WP6" else 0.0), 14.07, size=1.0)
    text(board, "BAT+", 3.4, 14.25)
    text(board, "BAT-", -1.2, 14.25)
    text(board, "5V", -13.85, 14.75)
    text(board, "TOF", 13.52, 14.67)
    for ref, s in (("J6", "MAIX"), ("J5", "FLOW"), ("J3", "FC")):
        text(board, s, D.PLACED[ref][1], 55.95)
    # XIAO direction, on bare board outside its footprint: the USB-C end points this way
    text(board, "USB", 11.3, 38.7, pcbnew.F_SilkS, 1.0, 90)
    seg(board, (11.25, 40.7), (11.25, 44.7), pcbnew.F_SilkS, 0.2)
    seg(board, (11.25, 44.7), (10.8, 43.95), pcbnew.F_SilkS, 0.2)
    seg(board, (11.25, 44.7), (11.7, 43.95), pcbnew.F_SilkS, 0.2)
    # range-sensor pad names, on the bottom side beside the pads
    text(board, "GND", 13.2, 14.4, pcbnew.B_SilkS, 1.0, 0, True)
    for ref in ("WP12", "WP13", "WP14"):
        text(board, D.WIRE_PADS[ref][0], 11.45, D.WIRE_PADS[ref][2] + (0.15 if ref == "WP12" else 0), pcbnew.B_SilkS, 1.0, 0, True)
    for ref, s, in (("J6", "MAIXCAM"), ("J5", "FLOW"), ("J3", "MATRIX")):
        text(board, s, D.PLACED[ref][1], 55.95, pcbnew.B_SilkS, 1.0, 0, True)
    text(board, "PURSUIT-1 carrier rev F", 0, 17.9, pcbnew.B_SilkS, 1.0, 0, True)
    text(board, "Designed by Paing", 0, 21.2, pcbnew.B_SilkS, 1.0, 0, True)
    out = os.path.join(HERE, "carrier.kicad_pcb")
    netguard.guarded_save(board, out, "gen_pcb")
    print("wrote", out)


if __name__ == "__main__":
    main()
