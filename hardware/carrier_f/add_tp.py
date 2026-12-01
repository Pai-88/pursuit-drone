#!/usr/bin/env python3
"""PURSUIT-1 carrier board: places the 13 bottom-side test pads on the routed board (KiCad's bundled Python).

Each pad sits on a bottom-layer track of its net, or beside a via dropped on a top-layer track of its net, as near the
spec's position as the copper allows. Every candidate keeps 0.22 mm from other nets on both layers. The chosen positions
go to tp_positions.txt. The track and via nets are read back after the save and must match.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew  # noqa: E402

import design as D  # noqa: E402

sys.path.append(os.path.expanduser("~/Documents/rlcar/hardware/rlcar-mainboard/scripts"))
import netguard  # noqa: E402
from gen_pcb import OX, OY, P, LIB  # noqa: E402

FromMM = pcbnew.FromMM
GAP = 0.22


def mm(v):
    return pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0 if l2 == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l2))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def rect_dist(px, py, r):
    dx = max(r[0] - px, 0, px - r[2])
    dy = max(r[1] - py, 0, py - r[3])
    return math.hypot(dx, dy)


def inside(px, py):
    pts = [(p[0], p[1]) for p in D.OUTLINE]
    c = False
    for i in range(len(pts)):
        a, b = pts[i], pts[i - 1]
        if (a[1] > py) != (b[1] > py) and px < (b[0] - a[0]) * (py - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


def edge_dist(px, py):
    pts = [(p[0], p[1]) for p in D.OUTLINE]
    return min(seg_dist(px, py, pts[i], pts[i - 1]) for i in range(len(pts)))


class Copper:
    def __init__(self, board):
        self.items = []     # (kind, geometry, half width, net, on F, on B)
        for t in board.GetTracks():
            net = t.GetNetname()
            if isinstance(t, pcbnew.PCB_VIA):
                self.items.append(("c", mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, net, True, True))
            else:
                on_f = t.GetLayer() == pcbnew.F_Cu
                self.items.append(("s", (mm(t.GetStart()), mm(t.GetEnd())), pcbnew.ToMM(t.GetWidth()) / 2, net, on_f, not on_f))
        for fp in board.GetFootprints():
            for p in fp.Pads():
                bb = p.GetBoundingBox()
                x0, y0 = mm(pcbnew.VECTOR2I(bb.GetLeft(), bb.GetTop()))
                x1, y1 = mm(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
                npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                net = "<hole>" if npth else p.GetNetname()
                on_f = p.IsOnLayer(pcbnew.F_Cu) or npth
                on_b = p.IsOnLayer(pcbnew.B_Cu) or npth
                extra = 0.25 if npth else 0.0
                self.items.append(("r", (x0 - extra, y0 - extra, x1 + extra, y1 + extra), 0.0, net, on_f, on_b))
        for _ref, (x, y) in D.SLOTS.items():
            self.items.append(("c", (x, y), D.SLOT_L / 2 + 0.25, "<hole>", True, True))

    def dist(self, it, px, py):
        kind, g, h = it[0], it[1], it[2]
        if kind == "c":
            return math.hypot(px - g[0], py - g[1]) - h
        if kind == "s":
            return seg_dist(px, py, g[0], g[1]) - h
        return rect_dist(px, py, g)

    def clear(self, px, py, r, net, front, back, own_gap=None):
        for it in self.items:
            if not ((front and it[4]) or (back and it[5])):
                continue
            if it[3] == net:
                if own_gap is not None and it[0] == "r" and self.dist(it, px, py) - r < own_gap:
                    return False
                continue
            if self.dist(it, px, py) - r < GAP:
                return False
        return True

    def add_circle(self, p, r, net, front, back):
        self.items.append(("c", p, r, net, front, back))

    def add_seg(self, a, b, h, net, front, back):
        self.items.append(("s", (a, b), h, net, front, back))


def samples(a, b, step=0.2):
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def main():
    path = os.path.join(HERE, "carrier.kicad_pcb")
    board = pcbnew.LoadBoard(path)
    if any(fp.GetReference().startswith("TP") for fp in board.GetFootprints()):
        sys.exit("test pads are already on this board")
    netmap = {str(k): v for k, v in board.GetNetsByName().items()}
    cu = Copper(board)
    import re
    with open(os.path.join(HERE, "carrier.net"), encoding="utf-8") as f:
        text = f.read()
    paths = dict((m.group(1), m.group(2)) for m in re.finditer(
        r'\(comp \(ref "(TP\d+)"\).*?\(tstamps "([^"]+)"\)', text, re.S))
    placed, log = [], []

    def far(px, py):
        return all(math.hypot(px - q[0], py - q[1]) >= 1.7 for q in placed)

    def add_tp(ref, net, x, y):
        fp = pcbnew.FootprintLoad(LIB, "TestPad_B_D1.0")
        fp.SetReference(ref)
        fp.SetValue("Test pad")
        fp.SetFPID(pcbnew.LIB_ID("carrier", "TestPad_B_D1.0"))
        if ref in paths:
            fp.SetPath(pcbnew.KIID_PATH("/" + paths[ref]))
        board.Add(fp)
        fp.SetPosition(P(x, y))
        fp.Flip(P(x, y), False)
        fp.Reference().SetLayer(pcbnew.B_Fab)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(FromMM(0.5), FromMM(0.5)))
        fp.Reference().SetTextThickness(FromMM(0.08))
        fp.Value().SetVisible(False)
        for p in fp.Pads():
            p.SetNet(netmap[net])
        cu.add_circle((x, y), 0.5, net, False, True)
        placed.append((x, y))

    def b_track(net, a, b):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(FromMM(0.25))
        t.SetLayer(pcbnew.B_Cu)
        t.SetNet(netmap[net])
        t.SetLocked(True)
        board.Add(t)
        cu.add_seg(a, b, 0.125, net, False, True)

    def via(net, x, y):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetDrill(FromMM(0.3))
        v.SetWidth(FromMM(0.7))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(netmap[net])
        v.SetLocked(True)
        board.Add(v)
        cu.add_circle((x, y), 0.35, net, True, True)

    for ref, (name, sx, sy) in D.TEST_PADS.items():
        net = name if name == "GND" else "/" + name
        if name == "SDA":
            sx, sy = -7.62, 35.62     # on its own short bottom-layer hop, clear of the I2C return lane
        if name == "GND":
            add_tp(ref, net, sx, sy)
            log.append(f"{ref} {name} {sx:.2f} {sy:.2f} on the ground plane")
            continue
        if name == "VBAT":
            vx, vy = sx, sy - 1.0
            via(net, vx, vy)
            b_track(net, (vx, vy), (sx, sy))
            add_tp(ref, net, sx, sy)
            log.append(f"{ref} {name} {sx:.2f} {sy:.2f} via {vx:.2f} {vy:.2f}")
            continue
        best = None
        fixed_via = None
        if name == "5V_XIAO":     # its only copper is one short run between two pads: tap it with a stub
            fixed_via = (-5.6, 46.85)
            stub = pcbnew.PCB_TRACK(board)
            stub.SetStart(P(-4.6, 47.55))
            stub.SetEnd(P(*fixed_via))
            stub.SetWidth(FromMM(0.4))
            stub.SetLayer(pcbnew.F_Cu)
            stub.SetNet(netmap[net])
            stub.SetLocked(True)
            board.Add(stub)
            cu.add_seg((-4.6, 47.55), fixed_via, 0.2, net, True, False)
        tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == net]
        # first choice: directly on a bottom track of the net
        for t in tracks:
            if t.GetLayer() != pcbnew.B_Cu:
                continue
            for q in samples(mm(t.GetStart()), mm(t.GetEnd())):
                if q[1] < 31.5 or not inside(*q) or edge_dist(*q) < 0.85 or not far(*q):
                    continue
                if cu.clear(q[0], q[1], 0.5, net, False, True):
                    score = math.hypot(q[0] - sx, q[1] - sy)
                    if best is None or score < best[0]:
                        best = (score, q, None)
        # otherwise a via on a top track, the pad beside it on the bottom
        if best is None or best[0] > 4.0:
            for t in tracks:
                if t.GetLayer() != pcbnew.F_Cu:
                    continue
                own = [mm(x.GetPosition()) for x in board.GetTracks()
                       if isinstance(x, pcbnew.PCB_VIA) and x.GetNetname() == net]
                every = [mm(x.GetPosition()) for x in board.GetTracks() if isinstance(x, pcbnew.PCB_VIA)]
                for v in ([fixed_via] if fixed_via else own + samples(mm(t.GetStart()), mm(t.GetEnd()))):
                    if v[1] < 31.5 or not inside(*v) or edge_dist(*v) < 0.75:
                        continue
                    if v not in own:
                        if any(math.hypot(v[0] - e[0], v[1] - e[1]) < 1.0 for e in every):
                            continue
                        if not cu.clear(v[0], v[1], 0.35, net, True, True, own_gap=0.15):
                            continue
                    for k in range(16):
                        a = k * math.pi / 8
                        for d in (1.0, 1.3, 1.6, 2.0, 2.5, 3.0):
                            q = (v[0] + d * math.cos(a), v[1] + d * math.sin(a))
                            if q[1] < 31.5 or not inside(*q) or edge_dist(*q) < 0.85 or not far(*q):
                                continue
                            if not cu.clear(q[0], q[1], 0.5, net, False, True):
                                continue
                            mids = samples(v, q, 0.15)
                            if not all(cu.clear(m[0], m[1], 0.125, net, False, True) for m in mids):
                                continue
                            score = math.hypot(q[0] - sx, q[1] - sy) + 0.5
                            if best is None or score < best[0]:
                                best = (score, q, v)
        if best is None:
            sys.exit(f"no place for {ref} on {name}")
        q, v = best[1], best[2]
        q = (round(q[0], 2), round(q[1], 2))
        if v is not None:
            own = [mm(x.GetPosition()) for x in board.GetTracks()
                   if isinstance(x, pcbnew.PCB_VIA) and x.GetNetname() == net]
            if v in own:
                b_track(net, v, q)
            else:
                v = (round(v[0], 2), round(v[1], 2))
                via(net, v[0], v[1])
                b_track(net, v, q)
        add_tp(ref, net, q[0], q[1])
        log.append(f"{ref} {name} {q[0]:.2f} {q[1]:.2f}" + (f" via {v[0]:.2f} {v[1]:.2f}" if v else " on its bottom track"))

    # net labels for the probes
    short = {"VBAT": "VBAT", "GND": "GND", "5V_IN": "5V", "5V_XIAO": "5VX", "5V_CAM": "5VC", "3V3": "3V3", "FC_TX": "FTX",
             "FC_RX": "FRX", "CAM_RX": "CRX", "CAM_TX": "CTX", "FLOW_TX": "FLW", "SCL": "SCL", "SDA": "SDA"}
    labels = []

    def silk_free(box):
        """Printed names stay off every via and pad on the bottom face."""
        return not any(it[0] == "c" and it[5] and rect_dist(it[1][0], it[1][1], box) < it[2] + 0.15 for it in cu.items)

    for (ref, (name, _sx, _sy)), (x, y) in zip(D.TEST_PADS.items(), placed):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(short[name])
        t.SetLayer(pcbnew.B_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(FromMM(1.0), FromMM(1.0)))
        t.SetTextThickness(FromMM(0.15))
        t.SetMirrored(True)
        w = 0.48 * len(short[name]) + 0.1
        spot = None
        for dx, dy in ((0, 1.55), (0, -1.55), (w + 1.0, 0), (-w - 1.0, 0), (w + 0.8, 1.2), (-w - 0.8, 1.2),
                       (w + 0.8, -1.2), (-w - 0.8, -1.2)):
            box = (x + dx - w, y + dy - 0.62, x + dx + w, y + dy + 0.62)
            if not all(inside(cx, cy) and edge_dist(cx, cy) > 0.3 for cx in (box[0], box[2]) for cy in (box[1], box[3])):
                continue
            if any(rect_dist(q[0], q[1], box) < 0.9 for q in placed):
                continue
            if any(math.hypot(q[0] - x - dx, q[1] - y - dy) <= math.hypot(dx, dy) for q in placed if q != (x, y)):
                continue
            if any(not (box[2] < o[0] or o[2] < box[0] or box[3] < o[1] or o[3] < box[1]) for o in labels):
                continue
            if not silk_free(box):
                continue
            holes = [(hx, hy, d / 2) for hx, hy, d in D.HOLES.values()]
            holes += [(hx, hy, D.SLOT_L / 2) for hx, hy in D.SLOTS.values()]
            if any(rect_dist(hx, hy, box) < hr + 0.3 for hx, hy, hr in holes):
                continue
            spot = (x + dx, y + dy, box)
            break
        if spot is None:
            # no standard spot is free: take the nearest free place that is still closer to this pad than to any other
            holes = [(hx, hy, d / 2) for hx, hy, d in D.HOLES.values()]
            holes += [(hx, hy, D.SLOT_L / 2) for hx, hy in D.SLOTS.values()]
            grid = sorted(((i * 0.1, j * 0.1) for i in range(-45, 46) for j in range(-35, 36)),
                          key=lambda s: math.hypot(s[0], s[1]))
            for dx, dy in grid:
                box = (x + dx - w, y + dy - 0.62, x + dx + w, y + dy + 0.62)
                if not all(inside(cx, cy) and edge_dist(cx, cy) > 0.3 for cx in (box[0], box[2]) for cy in (box[1], box[3])):
                    continue
                if rect_dist(x, y, box) < 0.9 or any(rect_dist(q[0], q[1], box) < 0.9 for q in placed):
                    continue
                if any(not (box[2] < o[0] or o[2] < box[0] or box[3] < o[1] or o[3] < box[1]) for o in labels):
                    continue
                if any(rect_dist(hx, hy, box) < hr + 0.3 for hx, hy, hr in holes) or not silk_free(box):
                    continue
                me = math.hypot(dx, dy)
                if any(math.hypot(q[0] - x - dx, q[1] - y - dy) <= me for q in placed if q != (x, y)):
                    continue
                spot = (x + dx, y + dy, box)
                break
        if spot is None:
            sys.exit(f"no free place for the label of {ref}")
        labels.append(spot[2])
        t.SetPosition(P(spot[0], spot[1]))
        board.Add(t)

    snap = sorted((type(t).__name__, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetNetname())
                  for t in board.GetTracks())
    netguard.guarded_save(board, path, "add_tp")
    again = pcbnew.LoadBoard(path)
    back = sorted((type(t).__name__, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetNetname())
                  for t in again.GetTracks())
    if snap != back:
        sys.exit("track or via nets changed across the save")
    with open(os.path.join(HERE, "tp_positions.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    print(f"nets unchanged across the save: {len(snap)} tracks and vias")


if __name__ == "__main__":
    main()
