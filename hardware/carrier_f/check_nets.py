#!/usr/bin/env python3
"""PURSUIT-1 carrier board, release e: compares carrier.net with wiring sheet rev E, pin by pin, and writes net_compare.md.

    check_nets.py [netlist]        another netlist is checked without writing net_compare.md (prove_checks.py)

Wiring nets are matched by pin, because several of their names carry a no-break space. A module pin on the wiring sheet
maps to the carrier pad or plug contact that reaches it; a part, plug or pad that is on both maps to itself. The bridged sites
F3, F4 and F5 count as closed; JP2 as open. The MaixCAM ideal diode, F4 and C5 are on the sheet from rev E, so they are compared
with it, and are also held to the table CARRIER, which is written by hand and does not come from the sheet. Part codes are in PARTS.

Exit 0 only if the sheet is rev E and shows every pin it is compared on, every wiring net lands on exactly one carrier net, no two wiring nets share one, every pin that must stay
unconnected does, every wiring node is either mapped or on the list of things that are not on this board, every carrier pin
is checked by something, the carrier-only nets hold exactly their pins, every test pad is on its own net, and every placed part
has its own LCSC code.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVC = os.path.join(HERE, "..", "..", "docs", "deploy", "wiring", "pursuit1_wiring.net")
WIRING_REV = "E"        # the release wiring of release e

# wiring sheet (ref, pin) -> carrier (ref, pin)
MAP = {
    ("U2", "5V"): ("X1", "7"), ("U2", "GND"): ("X1", "6"), ("U2", "3V3"): ("X1", "5"), ("U2", "D10"): ("X1", "4"),
    ("U2", "D9"): ("X1", "3"), ("U2", "D8"): ("X1", "2"), ("U2", "D1"): ("X2", "2"), ("U2", "D3"): ("X2", "4"),
    ("U2", "D4"): ("X2", "5"), ("U2", "D5"): ("X2", "6"),
    ("U1", "BAT+"): ("WP3", "1"), ("U1", "BAT-"): ("WP4", "1"), ("U1", "5V"): ("WP7", "1"), ("U1", "GND"): ("WP4", "1"),
    ("U1", "TX"): ("J3", "3"), ("U1", "RX"): ("J3", "4"),
    ("U3", "5V"): ("J5", "2"), ("U3", "GND"): ("J5", "1"), ("U3", "TX"): ("J5", "3"),
    ("U4", "5V"): ("J6", "2"), ("U4", "GND"): ("J6", "1"), ("U4", "RX"): ("J6", "3"), ("U4", "TX"): ("J6", "4"),
    ("U5", "VIN"): ("WP12", "1"), ("U5", "GND"): ("WP11", "1"), ("U5", "SDA"): ("WP13", "1"), ("U5", "SCL"): ("WP14", "1"),
}
# parts on both: each pin maps to the pin of the same number, written out so that nothing is matched by pattern
for r in ("R1", "R2", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "C1", "C2", "C3", "C4", "C5", "F1", "F2", "F4", "D1", "JP2"):
    for p in "12":
        MAP[(r, p)] = (r, p)
for r in ("Q10", "Q11", "Q12"):
    for p in "123":
        MAP[(r, p)] = (r, p)
for r in ("WP1", "WP2", "WP3", "WP4", "WP5", "WP6", "WP7", "WP11", "WP12", "WP13", "WP14"):
    MAP[(r, "1")] = (r, "1")
for r, pins in (("J3", "1234"), ("J5", "123"), ("J6", "1234"), ("X1", "234567"), ("X2", "2456")):
    for p in pins:
        MAP[(r, p)] = (r, p)
# wiring nodes that are not on this board: modules, cells, motors, pack plugs, and the lead side of a plug or pad (..L, ..P, ..X)
OFF_BOARD = re.compile(r"^(BT\d|J1|J2|M\d|AE\d|U\d)$")
LEAD_SIDE = re.compile(r"^(WP\d+\.\d+L|J[356]\.\d+L|X[12]\.\d+X)$")        # ref.pin, plugs, pads and sockets only
NOT_WIRED = {("J5", "4")}                       # listed in MUST_BE_OPEN
# carrier-only connections: {what: (pins that must be together, a pin that names the net or None for a net of its own)}
CARRIER = {
    "CAM_G": ({("Q10", "1"), ("Q12", "3"), ("R11", "1")}, None),
    "CAM_B": ({("Q11", "1"), ("Q11", "3"), ("Q12", "1"), ("R10", "1")}, None),
    "Q11 emitter on 5V_IN": ({("Q11", "2")}, ("WP7", "1")),
    "Q12 emitter on 5V_CAM": ({("Q12", "2")}, ("J6", "2")),
    "R10, R11 and C5 to GND": ({("R10", "2"), ("R11", "2"), ("C5", "2")}, ("WP4", "1")),
    "C5 on XIAO_RX_FC": ({("C5", "1")}, ("X2", "5")),
}
# each 5 V branch really goes through its fuse site: these pairs share a net before the sites are closed
BRANCH = [(("Q10", "3"), ("F4", "2")), (("Q11", "2"), ("F4", "1")), (("D1", "2"), ("F3", "2")), (("J5", "2"), ("F5", "2")),
          (("WP7", "1"), ("F3", "1")), (("WP7", "1"), ("F4", "1")), (("WP7", "1"), ("F5", "1")), (("WP7", "1"), ("JP2", "1"))]
# every placed part's LCSC code, and every test pad with the pin whose net it must be on
PARTS = {"Q10": "C15127", "Q11": "C7420354", "Q12": "C7420354", "R10": "C25130", "R11": "C25890", "C5": "C1603",
         "C1": "C133476", "C2": "C133476", "C3": "C133476", "C4": "C133476", "F1": "C39833125", "F2": "C39833125", "D1": "C7420328",
         "R1": "C21190", "R2": "C21190", "R5": "C21190", "R6": "C21190", "R7": "C21190", "R8": "C22975", "R9": "C22975",
         "X1": "C55218898", "X2": "C55218898", "J3": "C51940130", "J5": "C51940130", "J6": "C51940130"}
TEST_PADS = {"TP1": ("WP3", "1"), "TP2": ("WP4", "1"), "TP3": ("WP7", "1"), "TP4": ("X1", "7"), "TP5": ("J6", "2"), "TP6": ("X1", "5"),
             "TP7": ("J3", "3"), "TP8": ("J3", "4"), "TP9": ("J6", "3"), "TP10": ("J6", "4"), "TP11": ("J5", "3"), "TP12": ("X2", "6"),
             "TP13": ("X1", "4")}
TIES = ("F3", "F4", "F5")
MUST_BE_OPEN = [("X1", "1", "XIAO D7"), ("X2", "1", "XIAO D0"), ("X2", "3", "XIAO D2, strapping pin"),
                ("X2", "7", "XIAO D6"), ("J5", "4", "flow plug pin 4")]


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


def nets(path):
    with open(path, encoding="utf-8") as f:
        tree, _ = parse(tokenize(f.read()))
    out = {}
    for nd in kids(kids(tree, "nets")[0], "net"):
        out[val(nd, "name")] = {(val(x, "ref"), val(x, "pin")) for x in kids(nd, "node")}
    return out


def lcsc(path):
    with open(path, encoding="utf-8") as f:
        tree, _ = parse(tokenize(f.read()))
    out = {}
    for c in kids(kids(tree, "components")[0], "comp"):
        for fl in kids(c, "fields"):
            for x in kids(fl, "field"):
                if val(x, "name") == "LCSC" and isinstance(x[-1], str):
                    out[val(c, "ref")] = x[-1].strip('"')
    return out


def clean_name(name):
    return name.replace("\xa0", " ")


def wiring_rev():
    m = re.search(r'\(rev "([^"]+)"\)', open(REVC, encoding="utf-8").read())
    return m.group(1) if m else "?"


def main():
    rev = nets(REVC)
    rl = wiring_rev()
    own = len(sys.argv) < 2
    path = os.path.join(HERE, "carrier.net") if own else sys.argv[1]
    car = nets(path)
    parent = {n: n for n in car}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    where = {node: name for name, nodes in car.items() for node in nodes}
    rows, bad, seen = [], [], {}
    if rl != WIRING_REV:
        bad.append(f"the wiring sheet is rev {rl}, release f is checked against rev {WIRING_REV}")
    on_sheet = {n for nodes in rev.values() for n in nodes}
    for node, image in sorted(MAP.items()):
        if node == image and node not in on_sheet:
            bad.append(f"{node[0]}.{node[1]} is not on the wiring sheet, so it is compared with nothing")
    for t in TIES:
        a, b = where.get((t, "1")), where.get((t, "2"))
        if a is None or b is None:
            bad.append(f"{t} is missing: pin 1 on {a}, pin 2 on {b}")
        elif a == b:
            bad.append(f"{t} is bypassed: both pins on {a}")
        else:
            parent[find(a)] = find(b)
    used = {("J5", "4")} | {(r, p) for r, p, _w in MUST_BE_OPEN} | {(t, p) for t in TIES for p in "12"}
    for name, nodes in rev.items():
        for r, p in sorted(nodes):
            if (r, p) in MAP:
                used.add(MAP[(r, p)])
            elif not (OFF_BOARD.match(r) or LEAD_SIDE.match(f"{r}.{p}") or (r, p) in NOT_WIRED):
                bad.append(f"{name}: wiring node {r}.{p} is neither mapped nor off this board")
    for name, nodes in sorted(rev.items(), key=lambda kv: kv[0]):
        mapped = sorted({MAP[n] for n in nodes if n in MAP})
        if not mapped:
            continue
        landed = set()
        for m in mapped:
            if m not in where:
                bad.append(f"{name}: {m} is not in the carrier netlist")
            else:
                landed.add(find(where[m]))
        if len(landed) != 1:
            bad.append(f"{clean_name(name)}: lands on {sorted(landed)}")
        for l in landed:
            if l in seen and seen[l] != name:
                bad.append(f"{name} and {seen[l]} share carrier net {l}")
            seen[l] = name
        clean = clean_name(name)
        carrier = ", ".join(sorted(x.lstrip("/") for x in car if find(x) in landed))
        rows.append((clean, len(mapped), carrier, " ".join(f"{r}.{p}" for r, p in mapped)))
    open_rows = []
    for r, p, what in MUST_BE_OPEN:
        net = where.get((r, p), "")
        ok = net == "" or net.startswith("unconnected-") or len(car.get(net, ())) == 1
        open_rows.append((f"{r}.{p}", what, "open" if ok else f"on {net}"))
        if not ok:
            bad.append(f"{r}.{p} ({what}) is on {net}")
    carrier_rows = []
    for what, (pins, ref) in CARRIER.items():
        used |= pins
        missing = sorted(p for p in pins if p not in where)
        landed = {find(where[p]) for p in pins if p in where}
        err = ""
        if missing:
            err = f"{missing} not in the netlist"
        elif len(landed) != 1:
            err = f"on {sorted(landed)}"
        elif ref is not None and (ref not in where or landed != {find(where[ref])}):
            err = f"on {sorted(landed)}, not with {ref[0]}.{ref[1]}"
        elif ref is None:
            all_pins = {n for x in car if find(x) in landed for n in car[x] if not n[0].startswith("TP")}
            if all_pins != pins:
                err = f"net holds {sorted(all_pins)}"
        carrier_rows.append((what, " ".join(f"{r}.{p}" for r, p in sorted(pins)), err or "as specified"))
        if err:
            bad.append(f"{what}: {err}")
    for a, b in BRANCH:
        if where.get(a) != where.get(b):
            bad.append(f"{a[0]}.{a[1]} on {where.get(a)} is not with {b[0]}.{b[1]} on {where.get(b)}")
    for tp, ref in TEST_PADS.items():
        if where.get((tp, "1")) is None or where.get((tp, "1")) != where.get(ref):
            bad.append(f"{tp} on {where.get((tp, '1'))} is not with {ref[0]}.{ref[1]} on {where.get(ref)}")
    for node in where:
        if node[0].startswith("TP") and node[0] not in TEST_PADS:
            bad.append(f"{node[0]} is not in the test pad table")
    codes = lcsc(path)
    for r in sorted(set(codes) - set(PARTS)):
        bad.append(f"{r} ({codes[r]}) is not in the part code table")
    for r, code in PARTS.items():
        if codes.get(r) != code:
            bad.append(f"{r} is {codes.get(r)}, not {code}")
    for node, net in sorted(where.items()):
        if not node[0].startswith("TP") and node not in used:
            bad.append(f"{node[0]}.{node[1]} on {net} is checked by nothing")
    p2 = car.get(where.get(("J3", "2"), ""), set())
    if p2 != {("J3", "2"), ("JP2", "2")}:
        bad.append(f"J3.2 net is {sorted(p2)}")
    with open(os.path.join(HERE, "net_compare.md") if own else os.devnull, "w") as f:
        f.write(f"# Net comparison: carrier rev F, release e, against wiring sheet rev {rl}\n\n")
        f.write("Generated by `check_nets.py` from `carrier.net` and `docs/deploy/wiring/pursuit1_wiring.net`. F3, F4 and F5 "
                "count as closed, JP2 as open. A design check: nothing is built.\n\n"
                f"Wiring netlist: rev {rl}, md5 {hashlib.md5(open(REVC, 'rb').read()).hexdigest()}.\n\n")
        f.write(f"**Result: {'PASS' if not bad else 'FAIL'}.** {len(rows)} wiring nets compared, {len(bad)} differences.\n\n")
        f.write("| Wiring net | Pins | Carrier net | Carrier pins |\n|---|---|---|---|\n")
        for a, b, c, d in rows:
            f.write(f"| `{a}` | {b} | {c} | {d} |\n")
        f.write("\n## Pins that must stay open\n\n| Pin | What | State |\n|---|---|---|\n")
        for a, b, c in open_rows:
            f.write(f"| {a} | {b} | {c} |\n")
        f.write("| J3.2 | Reaches only JP2, which is open | " + ("open" if p2 == {("J3", "2"), ("JP2", "2")} else "differs") + " |\n")
        f.write("\n## Held by hand as well, independent of the wiring sheet\n\n| Connection | Pins | State |\n|---|---|---|\n")
        for a, b, c in carrier_rows:
            f.write(f"| {a} | {b} | {c} |\n")
        f.write(f"\nEvery carrier pin is checked: {len(TEST_PADS)} test pads against a pin on their net, {len(PARTS)} placed parts by LCSC code, the rest by a row above.\n")
        if bad:
            f.write("\n## Differences\n\n" + "\n".join("- " + b for b in bad) + "\n")
    print(f"{'PASS' if not bad else 'FAIL'}: release f against wiring rev {rl}, {len(rows)} nets, {len(TEST_PADS)} test pads, {len(PARTS)} part codes, {len(bad)} differences")
    for b in bad:
        print(" ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
