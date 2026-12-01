#!/usr/bin/env python3
"""Solder-joint list of the PURSUIT-1 wiring sheet (final build, rev E), derived from its netlist.

Reads pursuit1_wiring.net (kicad-cli sch export netlist) and writes joints.json and joints.md beside it.

A joint is one conductor end soldered to a pad, pin or lead by hand. The netlist says which pins share a net; the
CONDUCTORS table below says which physical conductor joins them (a hand-made wire, a bought lead, or a part's own
lead) and how each end is terminated. The carrier board's own copper, the contacts inside a pad, plug or socket, the
XIAO in its sockets and the antennas on their boards join the rest. Nothing is written unless the two agree:

  - both ends of every conductor are on one net of the netlist,
  - on every net the links connect every pin, with none to spare (nothing left hanging, nothing invented, nothing
    counted twice), and
  - the count matches the joint table drawn on the sheet (gen_wiring.JOINTS, from PCB_SPEC section 11).

The motor leads plug into the Matrix sockets. Only if the motor-contact check fails (PCB_SPEC section 2, decision D2)
is each soldered to the back of its socket pin: those 12 joints are listed apart and not in the total.

Usage:   python3 joints.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NETLIST = os.path.join(HERE, "pursuit1_wiring.net")

# parts placed on the carrier by the board maker; their pins on one net are joined by the board's copper
CARRIER = {"F1", "F2", "F4", "C1", "C2", "C3", "C4", "C5", "D1", "Q10", "Q11", "Q12", "R1", "R2", "R5", "R6", "R7",
           "R8", "R9", "R10", "R11", "JP2", "X1", "X2", "J3", "J5", "J6", "WP1", "WP2", "WP3", "WP4", "WP5", "WP6", "WP7", "WP11", "WP12", "WP13", "WP14"}
# a through part's outer pin (1L on a pad or plug, 7X on a socket, 1P on an A30 pair) is the same contact as its
# inner pin (1, 7)
OUTER = re.compile(r"^(\d+)([LXP])$")

STAGES = ["flight board battery lead", "5 V link", "flight board UART", "packs", "flow sensor", "vision computer",
          "front range sensor"]
CONDITIONAL = "motor leads"

BATT = "Matrix factory battery lead, plug cut off"
LINK = "28 AWG silicone"
SH = "JST-SH lead, as bought"
PIG = "A30-F pigtail, 20 AWG, as bought"
RANGE = "28 AWG silicone, one colour each"

# How an end of a conductor is terminated:
#   solder    a hand-soldered joint
#   own       the conductor is this part's own lead, fixed at this end by its maker
#   plug      a crimped contact in a housing, mated into a socket on the carrier: not a joint
#   factory   made by the supplier (the A30 contacts of a pack lead and of a pigtail): not a joint
#   motor     a motor plug in a Matrix socket: a joint only if the motor-contact check fails
# stage, conductor, wire, (pin, termination), (pin, termination), note
CONDUCTORS = [
    ("flight board battery lead", "battery lead, red", BATT, ("U1.BAT+", "own"), ("WP3.1L", "solder"),
     "MATRIX BATTERY LEAD 10 MM MAX, WIRES LAID TOGETHER. PLUG CUT OFF. Hard rule (spec): covers the flow sensor pin, "
     "the MaixCAM pin and the UART margin. BAT+ sits on a wide pour: large chisel tip, pre-tin pad and wire"),
    ("flight board battery lead", "battery lead, black", BATT, ("U1.BAT-", "own"), ("WP4.1L", "solder"),
     "the same 10 mm rule, laid against the BAT+ wire. The only ground between carrier and Matrix"),
    ("5 V link", "5 V link", LINK, ("U1.5V", "solder"), ("WP7.1L", "solder"), ""),
    ("flight board UART", "J3 lead wire 3", SH, ("J3.3L", "plug"), ("U1.TX", "solder"),
     "wires 1 and 2 cut at the Matrix end"),
    ("flight board UART", "J3 lead wire 4", SH, ("J3.4L", "plug"), ("U1.RX", "solder"), ""),
    ("packs", "pack 1 pigtail, red", PIG, ("J1.1", "factory"), ("WP1.1L", "solder"), "trim to about 30 mm (spec)"),
    ("packs", "pack 1 pigtail, black", PIG, ("J1.2", "factory"), ("WP2.1L", "solder"), ""),
    ("packs", "pack 2 pigtail, red", PIG, ("J2.1", "factory"), ("WP6.1L", "solder"), "trim to about 30 mm (spec)"),
    ("packs", "pack 2 pigtail, black", PIG, ("J2.2", "factory"), ("WP5.1L", "solder"), ""),
    ("packs", "pack 1 lead, red", "pack lead with A30 male", ("BT1.+", "own"), ("J1.1P", "factory"), ""),
    ("packs", "pack 1 lead, black", "pack lead with A30 male", ("BT1.-", "own"), ("J1.2P", "factory"), ""),
    ("packs", "pack 2 lead, red", "pack lead with A30 male", ("BT2.+", "own"), ("J2.1P", "factory"), ""),
    ("packs", "pack 2 lead, black", "pack lead with A30 male", ("BT2.-", "own"), ("J2.2P", "factory"), ""),
    ("flow sensor", "J5 lead wire 2", SH, ("J5.2L", "plug"), ("U3.5V", "solder"), "wire 4 cut"),
    ("flow sensor", "J5 lead wire 1", SH, ("J5.1L", "plug"), ("U3.GND", "solder"), ""),
    ("flow sensor", "J5 lead wire 3", SH, ("J5.3L", "plug"), ("U3.TX", "solder"),
     "meter the sensor's idle TX first: 3.45 V or less (spec)"),
    ("vision computer", "J6 lead wire 2", SH, ("J6.2L", "plug"), ("U4.5V", "solder"), ""),
    ("vision computer", "J6 lead wire 1", SH, ("J6.1L", "plug"), ("U4.GND", "solder"), ""),
    ("vision computer", "J6 lead wire 3", SH, ("J6.3L", "plug"), ("U4.RX", "solder"), "MaixCAM A18"),
    ("vision computer", "J6 lead wire 4", SH, ("J6.4L", "plug"), ("U4.TX", "solder"), "MaixCAM A19"),
    ("front range sensor", "range wire, GND", RANGE, ("WP11.1L", "solder"), ("U5.GND", "solder"),
     "80 mm or less (spec). Solder the range wires first"),
    ("front range sensor", "range wire, 3V3", RANGE, ("WP12.1L", "solder"), ("U5.VIN", "solder"), ""),
    ("front range sensor", "range wire, SDA", RANGE, ("WP13.1L", "solder"), ("U5.SDA", "solder"), ""),
    ("front range sensor", "range wire, SCL", RANGE, ("WP14.1L", "solder"), ("U5.SCL", "solder"), ""),
    *[(CONDITIONAL, f"{m} lead {ph}", "motor lead, as supplied", (f"{m}.{ph}", "own"), (f"U1.{m}{ph}", "motor"),
       "plugged into its Matrix socket") for m in ("M1", "M2", "M3", "M4") for ph in "ABC"],
]

# the XIAO's header pins in the carrier sockets (design.py X1 and X2 pin maps)
SOCKETS = {"5V": "X1.7X", "GND": "X1.6X", "3V3": "X1.5X", "D10": "X1.4X", "D9": "X1.3X", "D8": "X1.2X",
           "D1": "X2.2X", "D3": "X2.4X", "D4": "X2.5X", "D5": "X2.6X"}
SUPPLIED = [
    ("AE1.1", "U1.ELRS", "ELRS antenna: on the flight board as supplied; seat and secure it"),
    ("AE2.1", "U2.ANT", "Wi-Fi antenna: U.FL plug on the XIAO, supplied with it; seat and secure it"),
]
OTHER_MATINGS = [
    ("XIAO in X1 and X2", "14 header pins in the carrier sockets, USB-C toward the plugs. Meter 5VX to D6: no tone"),
    ("J3, J5, J6 leads", "JST-SH plugs into the carrier sockets. Read the silk before mating: the three sockets are "
                         "the same part"),
    ("A30 pairs J1, J2", "pack leads into the A30-F pigtails. Meter every lead before first connection: there is no "
                         "reverse-polarity protection"),
    ("camera FFC", "GC4653 camera into the MaixCAM's camera connector (22-pin, 0.5 mm (spec)), 150 mm cable if the "
                   "stock one does not reach"),
    ("MaixCAM USB", "packs on: never into a PC or a charger, except through a VBUS-cut cable. The ideal diode blocks "
                    "current into the rail, not out of it"),
]
ASSUMPTIONS = [
    "The carrier's own parts are placed and soldered by the board maker. Their copper, and the contacts inside each "
    "pad, plug and socket, are not hand joints.",
    "A lead too short to reach its pad needs an extension: one more joint per splice. If the Matrix's factory "
    "battery lead is too thin or too short it is replaced: 2 more joints, and the 10 mm rule still holds. If the "
    "range module's LPn floats, one more wire ties it high: 1 more joint (PCB_SPEC section 11).",
    "MaixCAM input capacitance (carrier bring-up section 9): the 22 uF (spec) capacitor at the MaixCAM end of the J6 "
    "lead is 2 more joints. The boost module fallback is about 4 more (est) and the owner's decision.",
    "The motor leads plug into the Matrix sockets (route A of decision D2). If the motor-contact check fails, each "
    "is soldered to the back of its socket pin: 12 more joints, 37 in all.",
]


# ------------------------------------------------------------------------------------------------- netlist
def tokenize(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', s)


def parse(tokens, i=0):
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


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def val(node, key, default=""):
    k = kids(node, key)
    return k[0][1].strip('"') if k and len(k[0]) > 1 else default


def read_netlist(path):
    """Components, nets and pin names. The sheet's pin names use no-break spaces: plain spaces here."""
    with open(path, encoding="utf-8") as f:
        tree, _ = parse(tokenize(f.read()))
    comps = {}
    for c in kids(kids(tree, "components")[0], "comp"):
        comps[val(c, "ref")] = {"value": val(c, "value")}
    nets, pin_net, pin_name = {}, {}, {}
    for net in kids(kids(tree, "nets")[0], "net"):
        name = val(net, "name").replace("\u00a0", " ")
        nodes = []
        for node in kids(net, "node"):
            num = val(node, "pin")
            pin = f"{val(node, 'ref')}.{num}"
            nodes.append(pin)
            pin_net[pin] = name
            fn = val(node, "pinfunction").replace("\u00a0", " ")
            pin_name[pin] = fn[:-len(num) - 1] if fn.endswith("_" + num) else fn   # KiCad 10 appends the number
        nets[name] = nodes
    return comps, nets, pin_net, pin_name


# -------------------------------------------------------------------------------------------------- checks
def groups(nodes, edges):
    """How many separate groups the edges leave the nodes in."""
    parent = {x: x for x in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        if a in parent and b in parent:
            parent[find(a)] = find(b)
    return len({find(x) for x in nodes})


def links(nets):
    """Every link that joins two pins: conductors, the board's copper, contacts, the XIAO's sockets, antennas."""
    out = [(c[3][0], c[4][0], c[0]) for c in CONDUCTORS]
    out += [(f"U2.{p}", s, "socket") for p, s in SOCKETS.items()]
    out += [(a, b, "supplied") for a, b, _ in SUPPLIED]
    for nodes in nets.values():
        inner = []
        for pin in nodes:
            ref, num = pin.split(".", 1)
            m = OUTER.match(num)
            if m and ref in CARRIER | {"J1", "J2"}:
                out.append((pin, f"{ref}.{m.group(1)}", "contact"))
            elif ref in CARRIER:
                inner.append(pin)
        out += [(a, b, "copper") for a, b in zip(inner, inner[1:])]
    return out


def check(nets, pin_net):
    errors = []
    lk = links(nets)
    for a, b, kind in lk:
        for pin in (a, b):
            if pin not in pin_net:
                errors.append(f"{pin} ({kind}) is not in the netlist")
        if a in pin_net and b in pin_net and pin_net[a] != pin_net[b]:
            errors.append(f"{a} and {b} are joined here but sit on different nets: {pin_net[a]} / {pin_net[b]}")
    for name, nodes in nets.items():
        if len(nodes) < 2:
            continue
        mine = [(a, b) for a, b, _ in lk if pin_net.get(a) == name]
        if groups(nodes, mine) != 1:
            errors.append(f"net {name}: the links do not connect all of {', '.join(nodes)}")
        elif len(mine) != len(nodes) - 1:
            errors.append(f"net {name}: {len(mine)} links for {len(nodes)} pins, one too many somewhere")
    for c in CONDUCTORS:
        if c[0] not in STAGES + [CONDITIONAL]:
            errors.append(f"unknown stage {c[0]}")
        for pin, how in c[3:5]:
            if how not in ("solder", "own", "plug", "factory", "motor"):
                errors.append(f"{pin}: termination '{how}' is not defined")
    return errors


# -------------------------------------------------------------------------------------------------- output
def label(pin, pin_name):
    """What a conductor end is, or lands on, in the words of the sheet."""
    ref, num = pin.split(".", 1)
    name = pin_name.get(pin, "")
    m = OUTER.match(num)
    if ref.startswith("WP"):
        return f"carrier pad {ref}"
    if ref in ("J3", "J5", "J6"):
        return f"{ref} contact {m.group(1) if m else num}"
    if ref in ("J1", "J2"):
        return f"{ref} A30 {'+' if (m.group(1) if m else num) == '1' else '-'}"
    if ref.startswith("BT"):
        return f"{ref} {num}"
    if ref == "U1" and re.fullmatch(r"M[1-4] [ABC]", name):
        return f"U1 {name}: motor socket"
    if ref[0] == "M" and ref[1:].isdigit():
        return f"{ref} lead {num}"
    return f"{ref} pad {name or num}"


SILK = {"WP1": "P1+", "WP2": "P1-", "WP3": "BAT+", "WP4": "BAT-", "WP5": "P2-", "WP6": "P2+", "WP7": "5V_IN",
        "WP11": "GND", "WP12": "3V3", "WP13": "SDA", "WP14": "SCL"}


def build(comps, nets, pin_net, pin_name):
    rows = []
    for i, (stage, cond, wire, end_a, end_b, note) in enumerate(CONDUCTORS):
        for side, ((pin, how), (other, _oh)) in enumerate(((end_a, end_b), (end_b, end_a))):
            if how not in ("solder", "motor"):
                continue
            to = label(pin, pin_name)
            ref = pin.split(".")[0]
            if ref in SILK:
                to += f" ({SILK[ref]})"
            rows.append({"stage": stage, "order": (side, i), "conductor": cond, "to": to,
                         "far_end": label(other, pin_name), "wire": wire, "note": note, "net": pin_net[pin],
                         "pins": [pin, other], "conditional": how == "motor"})
    out = {"netlist": os.path.basename(NETLIST),
           "definition": "A joint is one conductor end soldered to a pad, pin or lead by hand.",
           "assumptions": ASSUMPTIONS, "stages": []}
    k = 0
    for stage in STAGES + [CONDITIONAL]:
        mine = sorted((r for r in rows if r["stage"] == stage), key=lambda r: r["order"])
        for j, r in enumerate(mine, 1):
            del r["order"]
            if stage == CONDITIONAL:
                r["n"] = f"m{j}"
            else:
                k += 1
                r["n"] = k
        out["stages"].append({"stage": stage, "joints": mine, "subtotal": len(mine),
                              "conditional": stage == CONDITIONAL})
    out["total"] = sum(b["subtotal"] for b in out["stages"] if not b["conditional"])
    out["motor_joints_if_rule_stands"] = sum(b["subtotal"] for b in out["stages"] if b["conditional"])
    out["total_if_rule_stands"] = out["total"] + out["motor_joints_if_rule_stands"]
    out["not_hand_soldered"] = {
        "matings": [{"what": a, "note": b} for a, b in OTHER_MATINGS],
        "supplied_on_the_board": [{"pins": [a, b], "what": w} for a, b, w in SUPPLIED],
        "made_by_the_supplier": sorted({c[3][0] for c in CONDUCTORS if c[3][1] == "factory"}
                                       | {c[4][0] for c in CONDUCTORS if c[4][1] == "factory"}),
    }
    out["parts"] = {ref: c["value"] for ref, c in sorted(comps.items())}
    return out


def markdown(d):
    L = ["# PURSUIT-1 wiring, final build: solder joints", "",
         f"Derived from `{d['netlist']}` by `joints.py`. Design list: nothing here is built.", "",
         d["definition"] + " Plug matings, the carrier's own parts and the supplier's terminations are listed apart.",
         "",
         f"**Total: {d['total']} hand-soldered joints** with the motors plugged into the Matrix sockets, "
         f"**{d['total_if_rule_stands']}** if the motor-contact check fails and the "
         f"{d['motor_joints_if_rule_stands']} motor leads are soldered (PCB_SPEC section 11 and decision D2).", "",
         "| # | Stage | Joints |", "|---|---|---|"]
    for b in d["stages"]:
        if b["conditional"]:
            continue
        ns = [j["n"] for j in b["joints"]]
        span = f"{ns[0]}" if len(ns) == 1 else (f"{ns[0]}, {ns[1]}" if len(ns) == 2 else f"{ns[0]} to {ns[-1]}")
        L.append(f"| {span} | {b['stage']} | {b['subtotal']} |")
    L += [f"| | **total** | **{d['total']}** |",
          f"| m1 to m{d['motor_joints_if_rule_stands']} | motor leads, only if the motor-contact check fails | "
          f"{d['motor_joints_if_rule_stands']} |",
          f"| | **total if the check fails** | **{d['total_if_rule_stands']}** |", "", "Assumptions:", ""]
    L += [f"- {a}" for a in d["assumptions"]]
    for b in d["stages"]:
        head = b["stage"][0].upper() + b["stage"][1:] + (" (only if the motor-contact check fails; not in the total)"
                                          if b["conditional"] else "")
        L += ["", f"## {head}", "", "| # | Soldered at | Conductor | Far end | Wire | Note |", "|---|---|---|---|---|---|"]
        for j in b["joints"]:
            L.append(f"| {j['n']} | {j['to']} | {j['conductor']} | {j['far_end']} | {j['wire']} | {j['note']} |")
        L += ["", f"Subtotal: {b['subtotal']}."]
    ns = d["not_hand_soldered"]
    L += ["", "## Not hand-soldered", "", "| What | Note |", "|---|---|"]
    for m in ns["matings"]:
        L.append(f"| {m['what']} | {m['note']} |")
    for s in ns["supplied_on_the_board"]:
        L.append(f"| {', '.join(s['pins'])} | {s['what']} |")
    L.append(f"| {', '.join(ns['made_by_the_supplier'])} | A30 contacts, made by the supplier |")
    L.append("| carrier parts and copper | placed and soldered by the board maker |")
    return "\n".join(L) + "\n"


def sheet_table():
    """The joint table drawn on the sheet: (rows, motor joints)."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, HERE)
    import gen_wiring
    return gen_wiring.JOINTS, gen_wiring.MOTOR_JOINTS


def main():
    comps, nets, pin_net, pin_name = read_netlist(NETLIST)
    errors = check(nets, pin_net)
    if errors:
        sys.exit("joints.py: the conductor table and the netlist disagree:\n  " + "\n  ".join(errors))
    d = build(comps, nets, pin_net, pin_name)
    table, motors = sheet_table()
    drawn = [c for _n, _w, c in table]
    derived = []
    for b in d["stages"]:
        if b["conditional"]:
            continue
        if b["stage"] == "front range sensor":        # drawn as two rows: the carrier pads, then the module
            at_pads = sum(1 for j in b["joints"] if j["pins"][0].startswith("WP"))
            derived += [at_pads, b["subtotal"] - at_pads]
        else:
            derived.append(b["subtotal"])
    if drawn != derived or motors != d["motor_joints_if_rule_stands"]:
        sys.exit(f"joints.py: the sheet's joint table {drawn} (+{motors}) does not match the netlist {derived} "
                 f"(+{d['motor_joints_if_rule_stands']})")
    with open(os.path.join(HERE, "joints.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)
        f.write("\n")
    with open(os.path.join(HERE, "joints.md"), "w", encoding="utf-8") as f:
        f.write(markdown(d))
    print(f"joints: {d['total']} hand-soldered with the motors plugged, {d['total_if_rule_stands']} if the "
          "motor-contact check fails; " + ", ".join(f"{b['stage']} {b['subtotal']}" for b in d["stages"]
                                                    if not b["conditional"]))


if __name__ == "__main__":
    main()
