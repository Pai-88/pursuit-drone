#!/usr/bin/env python3
"""PURSUIT-1 carrier board: walks every module lead into every plug socket it can enter.

    check_plugs.py <report.md>

All three sockets are 4-pin, so every lead fits every socket. Each insertion is judged with JP2 open and closed, and with the
MaixCAM's own 5 V pin dead and live (it is live whenever the MaixCAM is on USB).
FAIL: reversed supply, a supply on a signal pin, or a voltage over a pin's limit.
RISK: two 5 V sources joined with no diode between them. It is reported, because no pin order can remove it.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

SUPPLY = {"5V_CAM": 5.25, "5V_FLOW": 5.25, "3V3": 3.37}
SIGNAL = {"CAM_RX", "CAM_TX", "FLOW_TX", "FC_TX", "FC_RX"}
# G ground, V supply input with its limit, L a supply pin that can also drive (MaixCAM on USB), S 3.3 V logic, N no wire
LEADS = {
    "MaixCAM": [("G", 0), ("L", 5.5), ("S", 3.6), ("S", 3.6)],
    "Flow sensor": [("G", 0), ("V", 5.5), ("S", 3.6), ("N", 0)],
    "Matrix UART": [("N", 0), ("N", 0), ("S", 3.6), ("S", 3.6)],
}
HOME = {"MaixCAM": "J6", "Flow sensor": "J5", "Matrix UART": "J3"}
DIODE_FED = {"5V_CAM"}      # the ideal diode, Q10, stops a live pin reaching the 5 V rail


def socket(ref, jp2):
    pins = D.PLACED[ref][4]
    out = [pins.get(str(i + 1), "") for i in range(4)]
    return ["5V_IN" if n == "J3_P2" and jp2 else ("" if n == "J3_P2" else n) for n in out]


def judge(kind, limit, net, live):
    if kind == "N" or net == "":
        return None, None
    if kind == "G":
        return (None, None) if net == "GND" else (f"module ground on {net}", None)
    if kind in "VL":
        if net == "GND":
            return "module supply on ground", None
        if net in SIGNAL:
            return f"module supply on signal {net}", None
        v = 5.25 if net == "5V_IN" else SUPPLY[net]
        if v > limit:
            return f"{v} V on a {limit} V supply pin", None
        if kind == "L" and live and net not in DIODE_FED:
            return None, f"live MaixCAM 5 V joined to {net} with no diode"
        return None, None
    if net == "GND":
        return None, None
    if net in SUPPLY or net == "5V_IN":
        return f"supply {net} on a signal pin", None
    return None, None


def main():
    rows, fails, risks, n = [], 0, 0, 0
    for lead, pins in LEADS.items():
        for ref in ("J6", "J5", "J3"):
            for jp2 in (False, True):
                if jp2 and ref != "J3":
                    continue
                for live in ((False, True) if lead == "MaixCAM" else (False,)):
                    sock = socket(ref, jp2)
                    bad, warn = [], []
                    for i, (k, lim) in enumerate(pins):
                        f, r = judge(k, lim, sock[i], live)
                        if f:
                            bad.append(f"pin {i + 1}: {f}")
                        if r:
                            warn.append(f"pin {i + 1}: {r}")
                    n += 1
                    fails += bool(bad)
                    risks += bool(warn)
                    state = ("its own socket" if HOME[lead] == ref else "wrong socket") + (", JP2 closed" if jp2 else "") + (", MaixCAM on USB" if live else "")
                    rows.append((lead, ref, state, "; ".join(bad) or ("RISK: " + "; ".join(warn) if warn else "safe")))
    with open(sys.argv[1], "w") as f:
        f.write("# Plug walk: every lead in every socket\n\nDesign check from the pin tables. Nothing is built. The range sensor is soldered, so it has no plug.\n\n")
        f.write("| Lead | Socket | State | Result |\n|---|---|---|---|\n")
        for r in rows:
            f.write("| " + " | ".join(r) + " |\n")
        f.write(f"\n{n} insertions, {fails} unsafe, {risks} that join two 5 V sources.\n")
    print(f"RESULT: {n} insertions, {fails} unsafe, {risks} join two 5 V sources (stated risk)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
