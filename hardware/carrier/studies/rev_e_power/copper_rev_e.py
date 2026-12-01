#!/usr/bin/env python3
"""PURSUIT-1 carrier, release e power study, item 9: copper heating of the battery path at 24 A bursts.

    copper_rev_e.py <copper.json from copper_extract.py on release d> <out.md>

Reuses hardware/carrier/copper_solve.py (release d, unchanged) for the electrical and thermal model: still air, no prop
wash, 25 C room, Matrix heat left out, 10 s burst from hover. Varied here:
  copper   35 um (1 oz) or 70 um (2 oz finished)
  pour     release d, or release d plus two top-layer GND fills beside the BAT pads (study only, nothing drawn):
           A: X 2.00 to 7.90, Y 15.20 to 17.40, joining BAT- (WP4) to P2- (WP5), 0.30 mm clear of the VBAT column
           B: X -7.90 to -3.90, Y 15.20 to 17.40, from P1- (WP2) toward the VBAT neck, 0.30 mm clear of it
  ripple   capacitor heat from c7 (sim): clocks locked in phase (release-d basis), drifting, or locked with the Matrix
           lead laid together (c7_bank_rev_e cfg 4)
Design calculation only. Nothing here was built or measured.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import copper_solve as cs  # noqa: E402

FILLS = [
    [[2.00, 15.20], [7.90, 15.20], [7.90, 17.40], [2.00, 17.40]],
    [[-7.90, 15.20], [-3.90, 15.20], [-3.90, 17.40], [-7.90, 17.40]],
]
RIPPLE = {  # A rms per capacitor at hover, burst two packs, burst one fuse open (c7, release d, 3.60 V)
    "locked": (2.95, 4.72, 4.85),
    "drifting": (1.26, 2.29, 2.36),
    "locked, lead 10 nH": (2.87, 4.27, 4.39),  # c7_bank_rev_e cfg 4 (sim)
}


def with_fills(data):
    d = copy.deepcopy(data)
    d["copper"]["F"].setdefault("GND", [])
    for poly in FILLS:
        d["copper"]["F"]["GND"].append({"shell": poly, "holes": []})
    return d


def main():
    data = json.load(open(sys.argv[1]))
    rows = []
    for pour, dd in (("release d", data), ("+ BAT fills", with_fills(data))):
        for rip, (rh, rb, r1) in RIPPLE.items():
            cs.CASES = {
                "Hover, two packs": (4.35, 4.35, rh),
                "Burst, two packs": (12.0, 12.0, rb),
                "Burst, one fuse open": (24.0, 0.0, r1),
            }
            for label, t in (("35 um", 35e-6), ("70 um", 70e-6)):
                res = cs.run(dd, t)
                for name, r in res.items():
                    lim = "-" if name.startswith("Hover") else ("over 60" if r["limit"] is None else f"{r['limit']:.1f}")
                    rows.append(f"| {label} | {pour} | {rip} | {name} | {r['r']:.2f} | {r['pcu']:.2f} | {r['pfuse']:.2f} | "
                                f"{r['pcap']:.2f} | {25 + r['max']:.0f} | {25 + r['cap']:.0f} | {lim} | ({r['at'][0]:.1f}, {r['at'][1]:.1f}) |")
                    print(rows[-1], flush=True)
    with open(sys.argv[2], "w") as f:
        f.write("| Copper | Pour | Ripple heat | Case | Copper mOhm | Copper W | Fuses W | Capacitors W | Hottest C | "
                "Capacitor pad C | s to 105 C at a capacitor | Hottest at (x, y) |\n")
        f.write("|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        f.write("\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
