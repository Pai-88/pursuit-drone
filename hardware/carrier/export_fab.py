#!/usr/bin/env python3
"""PURSUIT-1 carrier board: BOM and placement files for each maker, from design.py and KiCad's position export.

    export_fab.py <pos.csv> <release folder>

Writes bom/BOM_portable.csv, jlc/JLCPCB_BOM.csv, jlc/JLCPCB_CPL.csv, aisler/BOM.csv and aisler/placement.csv.
"""
import csv
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

LCSC_ONLY = {"FUSE", "SOCKET", "SH4", "D1", "PNP", "R1K", "R2K", "R680", "R3K3"}   # primary part sold only through LCSC or JLC


def natural(ref):
    i = len(ref.rstrip("0123456789"))
    return ref[:i], int(ref[i:] or 0)


def main():
    pos_path, out = sys.argv[1], sys.argv[2]
    for sub in ("bom", "jlc", "aisler"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    groups = {}
    for ref, (key, *_rest) in D.PLACED.items():
        groups.setdefault(key, []).append(ref)
    for refs in groups.values():
        refs.sort(key=natural)
    with open(pos_path, newline="") as f:
        pos = {r["Ref"]: r for r in csv.DictReader(f)}
    missing = set(D.PLACED) - set(pos)
    extra = set(pos) - set(D.PLACED)
    if missing or extra:
        sys.exit(f"position file differs from the placed parts: missing {sorted(missing)}, extra {sorted(extra)}")

    with open(os.path.join(out, "bom", "BOM_portable.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Refs", "Qty per board", "Value", "Footprint", "Primary maker", "Primary MPN", "LCSC",
                    "Primary sold only via LCSC or JLC", "Western maker", "Western MPN", "Western distributors",
                    "Note on the western part"])
        for key, refs in groups.items():
            b = D.BOM[key]
            only = "yes" if key in LCSC_ONLY and b[4] != b[6] else "no"
            w.writerow([" ".join(refs), len(refs), b[0], b[1], b[3], b[4], b[2], only, b[5], b[6], b[7], b[8]])

    with open(os.path.join(out, "jlc", "JLCPCB_BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for key, refs in groups.items():
            b = D.BOM[key]
            w.writerow([f"{b[0]} {b[4]}", ",".join(refs), b[1], b[2]])

    with open(os.path.join(out, "jlc", "JLCPCB_CPL.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in sorted(D.PLACED, key=natural):
            key = D.PLACED[ref][0]
            r = pos[ref]
            rot = (float(r["Rot"]) + D.JLC_ROT[key]) % 360
            w.writerow([ref, f"{float(r['PosX']):.3f}mm", f"{float(r['PosY']):.3f}mm", "Top", f"{rot:.1f}"])

    with open(os.path.join(out, "aisler", "BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Refs", "Qty per board", "Value", "Manufacturer", "MPN", "Distributors", "Note"])
        for key, refs in groups.items():
            b = D.BOM[key]
            w.writerow([" ".join(refs), len(refs), b[0], b[5], b[6], b[7], b[8]])

    with open(os.path.join(out, "aisler", "placement.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "X mm", "Y mm", "Rotation (KiCad)", "Side"])
        for ref in sorted(D.PLACED, key=natural):
            r = pos[ref]
            w.writerow([ref, r["PosX"], r["PosY"], r["Rot"], r["Side"]])
    print(f"wrote BOM and placement for {len(D.PLACED)} placed parts, {len(groups)} part types")


if __name__ == "__main__":
    main()
