#!/usr/bin/env python3
"""PURSUIT-1 carrier board: proves the release e checks on planted faults, then on the real board.

    prove_checks.py <report.md>

Fault 1, copper below Y 15.0: release d, whose 2.8 mm PACK1 and PACK2 tracks end in round caps at Y 14.90. The old
end-point test passed it; the shape test in check_constraints.py must fail it.
Fault 2, duct gap: a scratch board built by gen_pcb.py with the tail sides moved out 0.45 mm (X +/-12.0 to +/-12.45). Its
corner points still clear the gate, its straight side does not. The old corner test passed it; the exact-outline test
in check_mech.py must fail it.
Fault 3, nets: carrier.net with two pins swapped, for C1 to C4, F1, Q10, Q11 and Q12, with Q10's drain ahead of F4, and with the
R10 and R11 parts exchanged, with TP1 moved to GND, with R1 and R8 given each other's part codes, with Q11 and Q12 exchanged, with F4 or C5 removed, with F4
bypassed, and with range pads, battery pads, J6 and XIAO supply pins swapped. The sheet itself is checked too: at another revision, or
without C5, check_nets.py must fail. The release e net check of 29 November passed the capacitor and transistor swaps, because it
dropped every wiring node that was not in its map; check_nets.py must fail each one.
Fault 4, feed copper: the real board with the 5V_CAM strip cut down to 0.40 mm at Y 40, which check_feed.py must fail, and to
0.60 mm, which it must pass. F4's bridge at 0.3 mm must fail.
Exit 0 only if every fault is caught and the real board passes everything.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew  # noqa: E402

import check_mech as M  # noqa: E402
import design as D  # noqa: E402

KPY = sys.executable
OY = 80.0
REAL = os.path.join(HERE, "carrier.kicad_pcb")
REL_E = os.path.join(HERE, "..", "carrier", "release_20261129e", "kicad", "carrier.kicad_pcb")
REL_D = os.path.join(HERE, "..", "carrier", "release_20261123d", "kicad", "carrier.kicad_pcb")
RULES = os.path.join(HERE, "constraints.kicad_dru")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def keepout(board_path):
    """(exit, output lines) of check_constraints.py on a board, with its own DRC report."""
    with tempfile.TemporaryDirectory() as t:
        b = os.path.join(t, "carrier.kicad_pcb")
        shutil.copy(board_path, b)
        shutil.copy(os.path.join(HERE, "carrier.kicad_pro"), t)
        shutil.copy(RULES, os.path.join(t, "carrier.kicad_dru"))
        subprocess.run([CLI, "pcb", "drc", "--severity-all", "--format", "json", "-o", os.path.join(t, "drc.json"), b],
                       capture_output=True)
        r = subprocess.run([KPY, "-B", os.path.join(HERE, "check_constraints.py"), b, os.path.join(t, "drc.json")],
                           capture_output=True, text=True)
    return r.returncode, [x for x in r.stdout.splitlines() if "traits" not in x and "Fontconfig" not in x]


def old_end_points(board_path):
    """The release d test: track and via end points only."""
    b = pcbnew.LoadBoard(board_path)
    n = 0
    for t in b.GetTracks():
        low = min(pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().y)) - OY
        n += low < 15.0
    return n


def mech(board_path, script="check_mech.py"):
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "m.md")
        r = subprocess.run([KPY, "-B", os.path.join(HERE, script), board_path, out], capture_output=True, text=True)
        rows = [x for x in open(out).read().splitlines() if x.startswith("| Outline to the duct")]
        tail = [x for x in r.stdout.splitlines() if x.startswith("RESULT")]
        return r.returncode, rows, tail


def planted_duct(t):
    """A scratch board with the tail sides 0.45 mm further out, built by gen_pcb.py from a changed OUTLINE."""
    for f in ("gen_pcb.py", "design.py", "carrier.net"):
        shutil.copy(os.path.join(HERE, f), t)
    shutil.copytree(os.path.join(HERE, "carrier.pretty"), os.path.join(t, "carrier.pretty"))
    p = os.path.join(t, "design.py")
    s = open(p).read()
    s2 = s.replace("(12.0, 30.0, 0.5), (12.0, 46.0, 0.5)", "(12.45, 30.0, 0.5), (12.45, 46.0, 0.5)")
    s2 = s2.replace("(-12.0, 46.0, 0.5), (-12.0, 30.0, 0.5)", "(-12.45, 46.0, 0.5), (-12.45, 30.0, 0.5)")
    if s2 == s:
        raise SystemExit("the outline to plant was not found in design.py")
    open(p, "w").write(s2)
    r = subprocess.run([KPY, "-B", os.path.join(t, "gen_pcb.py")], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"planted board not built: {r.stdout[-400:]}{r.stderr[-400:]}")
    return os.path.join(t, "carrier.kicad_pcb")


SPY = "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3"


def swapped_netlist(t, what, ref, perm, extra=None):
    """carrier.net with the pins of one part exchanged in the net section."""
    s = open(os.path.join(HERE, "carrier.net"), encoding="utf-8").read()
    i = s.index("(nets")
    head, body = s[:i], s[i:]
    n = 0

    def rep(m):
        nonlocal n
        n += m.group(2) in perm
        return m.group(1) + perm.get(m.group(2), m.group(2)) + m.group(3)
    body = re.sub(r'(\(node\s+\(ref "%s"\)\s+\(pin ")([^"]+)(")' % re.escape(ref), rep, body)
    if extra:
        head, body = extra(head, body)
    elif n != len(perm):
        raise SystemExit(f"{what}: {n} pins changed, {len(perm)} expected")
    p = os.path.join(t, "n.net")
    open(p, "w", encoding="utf-8").write(head + body)
    return p


def net_check(path=None):
    """Exit code and output. A crash is returned as code 99, so that it never counts as a caught fault."""
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "check_nets.py")] + ([path] if path else []), capture_output=True, text=True)
    out = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    if not out or not out[0].startswith(("PASS", "FAIL")):
        return 99, [(r.stderr.strip().splitlines() or ["no output"])[-1]]
    return r.returncode, out


def tp1_on_gnd(head, body):
    """TP1 moved from VBAT to GND."""
    node = re.search(r'\(node\s+\(ref "TP1"\)\s+\(pin "1"\)(?:\s+\([^()]*(?:\([^()]*\)[^()]*)*\))*\s*\)', body)
    if not node:
        raise SystemExit("TP1 not found")
    b = body.replace(node.group(0), "", 1)
    k = re.search(r'\(name "GND"\)(?:\s+\(class "[^"]*"\))?', b)
    return head, b[:k.end()] + " " + node.group(0) + b[k.end():]


NODE = r'\(node\s+\(ref "%s"\)\s+\(pin "%s"\)(?:\s+\([^()]*(?:\([^()]*\)[^()]*)*\))*\s*\)'


def exchange(*pairs):
    """Refs exchanged in the net section: each part sits where the other was."""
    def f(head, body):
        b = body
        for x, y in pairs:
            for r in (x, y):
                if f'(ref "{r}")' not in b:
                    raise SystemExit(f"{r} not found")
            b = b.replace(f'(ref "{x}")', '(ref "@")').replace(f'(ref "{y}")', f'(ref "{x}")').replace('(ref "@")', f'(ref "{y}")')
        return head, b
    return f


def remove_part(ref, pins):
    def f(head, body):
        b = body
        for p in pins:
            m = re.search(NODE % (ref, p), b)
            if not m:
                raise SystemExit(f"{ref}.{p} not found")
            b = b.replace(m.group(0), "", 1)
        return head, b
    return f


def bypass_f4(head, body):
    """F4 pin 2 and Q10 pin 3 moved onto 5V_IN: the site is still there, but shorted in the netlist."""
    b, moved = body, ""
    for ref, p in (("F4", "2"), ("Q10", "3")):
        m = re.search(NODE % (ref, p), b)
        b = b.replace(m.group(0), "", 1)
        moved += " " + m.group(0)
    k = re.search(r'\(name "/5V_IN"\)(?:\s+\(class "[^"]*"\))?', b)
    return head, b[:k.end()] + moved + b[k.end():]


def one_code(ref, old, new):
    def f(head, body):
        i = head.index(f'(ref "{ref}")')
        j = head.index(f'"{old}"', i)
        if "(comp" in head[i:j]:
            raise SystemExit(f"{ref}: {old} is not in its fields")
        return head[:j] + f'"{new}"' + head[j + len(old) + 2:], body
    return f


def parts_exchanged(head, body):
    h = head.replace('"C25130"', '"@"').replace('"C25890"', '"C25130"').replace('"@"', '"C25890"')
    if h == head:
        raise SystemExit("R10 and R11 codes not found")
    return h, body


def drain_before_f4(head, body):
    """Q10 pin 3 moved from 5V_F4 to 5V_IN."""
    node = re.search(r'\(node\s+\(ref "Q10"\)\s+\(pin "3"\)(?:\s+\([^()]*(?:\([^()]*\)[^()]*)*\))*\s*\)', body)
    if not node:
        raise SystemExit("Q10.3 not found")
    b = body.replace(node.group(0), "", 1)
    k = re.search(r'\(name "/5V_IN"\)(?:\s+\(class "[^"]*"\))?', b)
    return head, b[:k.end()] + " " + node.group(0) + b[k.end():]


def feed(board_path, t, w=None, bridge=None):
    """check_feed.py on a copy of the board with the 5V_CAM strip cut to w mm at Y 40, or with F4's bridge at another width."""
    b = pcbnew.LoadBoard(board_path)
    if w is not None:
        x0, x1 = -12.0, -8.0
        poly = next(z for z in b.Zones() if z.GetZoneName() == "5V_CAM strip").GetFilledPolysList(pcbnew.B_Cu)
        xs = [x / 1000 for x in range(-11900, -7900, 5) if poly.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(150 + x / 1000), pcbnew.FromMM(OY + 40)))]
        left = min(xs)
        z = pcbnew.ZONE(b)          # a keep-out from left + w to the strip's right edge
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False), z.SetDoNotAllowVias(False), z.SetDoNotAllowPads(False), z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in ((left + w, 39.7), (x1 + 0.4, 39.7), (x1 + 0.4, 40.3), (left + w, 40.3)):
            ch.Append(pcbnew.VECTOR2I(pcbnew.FromMM(150 + px), pcbnew.FromMM(OY + py)))
        ch.SetClosed(True)
        z.Outline().AddOutline(ch)
        b.Add(z)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    if bridge is not None:
        for g in b.FindFootprintByReference("F4").GraphicalItems():
            if isinstance(g, pcbnew.PCB_SHAPE) and g.GetLayer() == pcbnew.F_Cu:
                g.SetWidth(pcbnew.FromMM(bridge))
    p = os.path.join(t, "feed.kicad_pcb")
    pcbnew.SaveBoard(p, b)          # scratch only, never the project board
    j = os.path.join(t, "cu.json")
    subprocess.run([KPY, "-B", os.path.join(HERE, "copper_extract.py"), p, j], capture_output=True)
    r = subprocess.run([SPY, "-B", os.path.join(HERE, "check_feed.py"), j, os.path.join(t, "f.md")], capture_output=True, text=True,
                       env={**os.environ, "OMP_NUM_THREADS": "1"})
    rows = [x for x in open(os.path.join(t, "f.md")).read().splitlines() if "all the way" in x or "bridge" in x]
    return r.returncode, (r.stdout.strip().splitlines() or ["no output"])[-1], rows


def old_corner_test(board_path):
    """The release d test: outline polygon vertices against the gate's duct position only."""
    b = pcbnew.LoadBoard(board_path)
    poly = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(poly, False)
    ring = poly.Outline(0)
    pts = [(pcbnew.ToMM(ring.CPoint(i).x) - 150.0, pcbnew.ToMM(ring.CPoint(i).y) - OY) for i in range(ring.PointCount())]
    c = D.DUCT_CENTRE
    return min(((x - sx * c) ** 2 + (y - sy * c) ** 2) ** 0.5 - D.DUCT_WALL_R
               for x, y in pts for sx in (-1, 1) for sy in (-1, 1))


def main():
    rows, bad = [], []

    def note(what, ok, text, real=False):
        rows.append((what, ("passes" if real else "caught") if ok else ("FAILS" if real else "MISSED"), text))
        if not ok:
            bad.append(what)

    # fault 1: a track run to the tongue end
    with tempfile.TemporaryDirectory() as t:
        bd = pcbnew.LoadBoard(REAL)
        tr = pcbnew.PCB_TRACK(bd)
        tr.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(148.0), pcbnew.FromMM(91.5)))
        tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(148.0), pcbnew.FromMM(90.2)))
        tr.SetWidth(pcbnew.FromMM(0.6))
        tr.SetLayer(pcbnew.F_Cu)
        tr.SetNet(bd.FindNet("GND"))
        bd.Add(tr)
        p = os.path.join(t, "tongue.kicad_pcb")
        pcbnew.SaveBoard(p, bd)
        rc, out = keepout(p)
        hits = [x for x in out if "inside the edge strip" in x]
        note("A ground track run to the tongue end", rc == 1 and bool(hits), f"check_constraints.py exit {rc}: " + "; ".join(hits)[:160])
    rc, out = keepout(REAL)
    note("Real board, release f, keep-outs", rc == 0, (out[-1] if out else "no output"), real=True)

    # the Matrix rows: release e's board, then this board with the Matrix turned, moved and the BAT pads exchanged
    def mrows(board_path, edit=None):
        with tempfile.TemporaryDirectory() as t:
            for n in ("check_mech.py", "design.py"):
                shutil.copy(os.path.join(HERE, n), t)
            shutil.copytree(os.path.join(HERE, "studies", "rev_f"), os.path.join(t, "studies", "rev_f"))
            if edit:
                d = open(os.path.join(t, "design.py")).read()
                e = d.replace(*edit)
                if e == d:
                    raise SystemExit("planted edit changed nothing")
                open(os.path.join(t, "design.py"), "w").write(e)
            out = os.path.join(t, "m.md")
            r = subprocess.run([KPY, "-B", os.path.join(t, "check_mech.py"), board_path, out], capture_output=True, text=True)
            return r.returncode, [x for x in (open(out).read().splitlines() if os.path.exists(out) else [r.stderr[-200:]]) if "FAIL" in x]
    for what, board, edit, want in (
            ("Release e's board, Matrix beside the board", REL_E, None, "Matrix outline beside"),
            ("Release e's board, socket at its real length", REL_E, None, "C3 to X1 body"),
            ("Matrix arrow set to the nose, 0 deg", REAL, ("arrow_deg=225.0", "arrow_deg=0.0"), "Matrix holes in design.py"),
            ("Matrix arrow 45 deg, half a turn out", REAL, ("arrow_deg=225.0", "arrow_deg=45.0"), "BAT+ hole"),
            ("BAT+ and BAT- pads exchanged in place", "swap", None, "Battery leads do not cross"),
            ("Matrix centre 0.5 mm toward the board", REAL, ("centre=(0.0, -3.0)", "centre=(0.0, -2.5)"), "Matrix outline beside")):
        if board == "swap":
            with tempfile.TemporaryDirectory() as t:
                bd = pcbnew.LoadBoard(REAL)
                f3, f4 = bd.FindFootprintByReference("WP3"), bd.FindFootprintByReference("WP4")
                p3, p4 = f3.GetPosition(), f4.GetPosition()
                p3, p4 = pcbnew.VECTOR2I(p3.x, p3.y), pcbnew.VECTOR2I(p4.x, p4.y)
                f3.SetPosition(p4)
                f4.SetPosition(p3)
                p = os.path.join(t, "swap.kicad_pcb")
                pcbnew.SaveBoard(p, bd)
                rc, fl = mrows(p, None)
        else:
            rc, fl = mrows(board, edit)
        note(what, rc == 1 and any(want in x for x in fl), "; ".join(x.strip("| ") for x in fl)[:200])

    # fault 2
    with tempfile.TemporaryDirectory() as t:
        pb = planted_duct(t)
        rc, lines, tail = mech(pb)
        note("Tail sides 0.45 mm further out, gate placement", rc == 1 and any("gate placement | FAIL" in x for x in lines),
             " ".join(lines).replace("|", "").strip()[:260])
        g_old = old_corner_test(pb)
        rows.append(("The same board, old corner test", "passes (the fault)" if g_old >= M.DUCT_MARGIN else "flags it",
                     f"{g_old:.3f} mm at the polygon corners against {M.DUCT_MARGIN}"))
    rc, lines, tail = mech(REAL)
    note("Real board, release f, both duct placements", rc == 0 and sum("| PASS |" in x for x in lines) == 2,
         " ".join(x.replace("|", "").strip() for x in lines)[:260], real=True)

    # fault 3
    swaps = [(f"{c} reversed", c, {"1": "2", "2": "1"}) for c in ("C1", "C2", "C3", "C4")]
    swaps += [("F1 reversed", "F1", {"1": "2", "2": "1"}), ("Q12 base and collector swapped", "Q12", {"1": "3", "3": "1"}),
              ("Q11 emitter and collector swapped", "Q11", {"2": "3", "3": "2"}), ("Q10 drain and source swapped, body diode reversed", "Q10", {"2": "3", "3": "2"}),
              ("C5 reversed onto ground", "C5", {"1": "2", "2": "1"}), ("R11 turned, gate to ground swap", "R11", {"1": "2", "2": "1"})]
    with tempfile.TemporaryDirectory() as t:
        for what, ref, perm in swaps:
            rc, out = net_check(swapped_netlist(t, what, ref, perm))
            note("Nets: " + what, rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "drain", "-", {}, drain_before_f4))
        note("Nets: Q10 drain wired ahead of F4", rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "parts", "-", {}, parts_exchanged))
        note("Nets: R10 and R11 parts exchanged", rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "tp", "-", {}, tp1_on_gnd))
        note("Nets: test pad TP1 moved to GND", rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "r1", "-", {}, one_code("R1", "C21190", "C22975")))
        note("Nets: R1 with R8's part code", rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "r8", "-", {}, one_code("R8", "C22975", "C21190")))
        note("Nets: R8 with R1's part code", rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        for what, fn in (("Q11 and Q12 exchanged", exchange(("Q11", "Q12"))), ("F4 removed", remove_part("F4", "12")), ("F4 bypassed in the netlist", bypass_f4),
                         ("C5 removed", remove_part("C5", "12")), ("range pads SDA and SCL exchanged", exchange(("WP13", "WP14"))),
                         ("range pads GND and 3V3 exchanged", exchange(("WP11", "WP12"))), ("BAT+ and BAT- pads exchanged", exchange(("WP3", "WP4")))):
            rc, out = net_check(swapped_netlist(t, what, "-", {}, fn))
            note("Nets: " + what, rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        for what, ref, perm in (("J6 supply and ground pins swapped", "J6", {"1": "2", "2": "1"}), ("XIAO 5V and GND pins swapped", "X1", {"6": "7", "7": "6"}),
                                ("Q10 gate and source swapped", "Q10", {"1": "2", "2": "1"})):
            rc, out = net_check(swapped_netlist(t, what, ref, perm))
            note("Nets: " + what, rc == 1, (out[1] if len(out) > 1 else out[0])[:160])
        rc, out = net_check(swapped_netlist(t, "none", "-", {}, lambda h, b: (h, b)))
        note("Nets: the same netlist, nothing swapped", rc == 0, out[0], real=True)
    with tempfile.TemporaryDirectory() as t:
        import check_nets as N
        w = open(N.REVC, encoding="utf-8").read()
        for what, s in (("wiring sheet set back to rev D", w.replace('(rev "E")', '(rev "D")', 1)),
                        ("C5 dropped from the wiring sheet", w[:w.index("(nets")] + remove_part("C5", "12")("", w[w.index("(nets"):])[1]),
                        ("Q10 drain and source swapped on the wiring sheet", w[:w.index("(nets")] + re.sub(
                            r'(\(node\s+\(ref "Q10"\)\s+\(pin ")([23])(")', lambda m: m.group(1) + {"2": "3", "3": "2"}[m.group(2)] + m.group(3), w[w.index("(nets"):]))):
            if s == w:
                raise SystemExit(f"{what}: nothing changed")
            src = open(os.path.join(HERE, "check_nets.py"), encoding="utf-8").read()
            p = os.path.join(t, "w.net")
            open(p, "w", encoding="utf-8").write(s)
            g = os.path.join(t, "gate.py")
            a = src.index("REVC = os.path.join(")
            open(g, "w", encoding="utf-8").write(src[:a] + f"REVC = {p!r}" + src[src.index("\n", a):])
            r = subprocess.run([sys.executable, "-B", g, os.path.join(HERE, "carrier.net")], capture_output=True, text=True)
            out = [x.strip() for x in r.stdout.splitlines() if x.strip()]
            note("Nets: " + what, r.returncode == 1 and len(out) > 1 and out[0].startswith("FAIL"), (out[1] if len(out) > 1 else r.stderr[-120:])[:160])
    # fault 4
    with tempfile.TemporaryDirectory() as t:
        rc, line, rows_ = feed(REAL, t, w=0.40)
        note("Feed copper cut to 0.40 mm", rc == 1 and any("5V_CAM" in x and "NO" in x for x in rows_), line)
        rc, line, rows_ = feed(REAL, t, w=0.60)
        note("Feed copper cut to 0.60 mm", rc == 0, line, real=True)
        rc, line, rows_ = feed(REAL, t, bridge=0.30)
        note("F4 bridge 0.30 mm wide", rc == 1 and any("bridge" in x and "NO" in x for x in rows_), line)
        rc, line, rows_ = feed(REAL, t)
        note("Real board, release f, feed copper", rc == 0, line, real=True)

    with open(sys.argv[1], "w") as f:
        f.write("# Proof of the release f checks on planted faults\n\nDesign checks. Nothing is built.\n\n"
                "| Case | Result | Evidence |\n|---|---|---|\n")
        for r in rows:
            f.write("| " + " | ".join(str(x).replace("\n", " ") for x in r) + " |\n")
    for r in rows:
        print(f"{r[0]}: {r[1]}. {r[2]}")
    print("RESULT:", "PASS" if not bad else f"FAIL, {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
