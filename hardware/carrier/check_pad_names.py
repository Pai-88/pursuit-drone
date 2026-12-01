#!/usr/bin/env python3
"""PURSUIT-1 carrier board: each printed name must sit closer to a pad of its own net than to any other pad on that side.

    check_pad_names.py <board>

The board prints no reference designators, so the printed names are what a person probes and solders by.
"""
import math
import os
import sys

import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

BACK = {"VBAT": "VBAT", "GND": "GND", "5V": "5V_IN", "5VX": "5V_XIAO", "5VC": "5V_CAM", "3V3": "3V3", "FTX": "FC_TX",
        "FRX": "FC_RX", "CRX": "CAM_RX", "CTX": "CAM_TX", "FLW": "FLOW_TX", "SCL": "SCL", "SDA": "SDA"}
FRONT = {"1+": "WP1", "1-": "WP2", "BAT+": "WP3", "BAT-": "WP4", "2-": "WP5", "2+": "WP6", "5V": "WP7"}
PLUGS = {"MAIX": "J6", "FLOW": "J5", "FC": "J3"}
RANGE = ("WP11", "WP12", "WP13", "WP14")


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    back_pads = {r: f for r, f in fps.items() if r.startswith("TP") or r in RANGE}
    front_pads = {r: f for r, f in fps.items() if r in FRONT.values() or r == "WP11"}
    seen, bad, n = set(), [], 0
    for t in board.GetDrawings():
        if not isinstance(t, pcbnew.PCB_TEXT):
            continue
        name, p = t.GetText(), t.GetPosition()
        if t.GetLayer() == pcbnew.F_SilkS and name in PLUGS:
            near = min(("J6", "J5", "J3"), key=lambda r: abs(fps[r].GetPosition().x - p.x))
            n += 1
            seen.add(("J", name))
            if near != PLUGS[name]:
                bad.append(f"{name} is nearest {near}")
        elif t.GetLayer() == pcbnew.F_SilkS and name == "TOF":
            n += 1
            seen.add(("R", name))
            if math.hypot(fps["WP11"].GetPosition().x - p.x, fps["WP11"].GetPosition().y - p.y) > 3e6:
                bad.append("TOF is not by the range pads")
        elif t.GetLayer() == pcbnew.F_SilkS and name in FRONT:
            pool = {r: f for r, f in front_pads.items() if r != "WP11"}
            near = min(pool, key=lambda r: math.hypot(pool[r].GetPosition().x - p.x, pool[r].GetPosition().y - p.y))
            n += 1
            seen.add(("WP", name))
            if near != FRONT[name]:
                bad.append(f"{name} is nearest {near}")
        elif t.GetLayer() == pcbnew.B_SilkS and name in BACK:
            near = min(back_pads, key=lambda r: math.hypot(back_pads[r].GetPosition().x - p.x, back_pads[r].GetPosition().y - p.y))
            net = next(iter(back_pads[near].Pads())).GetNetname().lstrip("/")
            n += 1
            seen.add(("B", name, near))
            if net != BACK[name]:
                bad.append(f"{name} is nearest {near} on {net}")
    want = 13 + 3 + 3 + 1 + 7 + 1   # test pads, 3 range names beyond GND, 3 plugs, TOF, front pads, range GND
    for line in bad:
        print(line)
    print(f"RESULT: {n} of {want} printed names, {len(bad)} problems")
    return 1 if bad or n != want else 0


if __name__ == "__main__":
    sys.exit(main())
