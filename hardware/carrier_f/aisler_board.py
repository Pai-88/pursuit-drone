#!/usr/bin/env python3
"""PURSUIT-1 carrier board: a copy of the board whose part fields name the western parts, for Aisler's assembly flow.

    aisler_board.py <board> <board copy> <schematic> <schematic copy>

Only the Manufacturer and MPN fields differ, on the board and the schematic alike. Exits non-zero if any track, via or net changes across the save.
"""
import os
import re
import sys

import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

sys.path.append(os.path.expanduser("~/Documents/rlcar/hardware/rlcar-mainboard/scripts"))
import netguard  # noqa: E402


def snapshot(board):
    return sorted((type(t).__name__, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetNetname(), t.GetLayer())
                  for t in board.GetTracks())


def schematic(src, dst):
    with open(src, encoding="utf-8") as f:
        parts = re.split(r"(\(symbol\s+\(lib_id )", f.read())
    blocks = parts[::2]
    heads = parts[1::2]
    n = 0
    for i, block in enumerate(blocks[1:], 1):
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        placed = D.PLACED.get(ref)
        if placed is None:
            continue
        b = D.BOM[placed[0]]
        for field, value in (("Manufacturer", b[5]), ("MPN", b[6])):
            block, hits = re.subn(rf'(\(property "{field}" ")[^"]*(")', lambda m: m[1] + value + m[2], block, count=1)
            if hits != 1:
                sys.exit(f"{ref} has no {field} field")
        blocks[i] = block
        n += 1
    with open(dst, "w", encoding="utf-8") as f:
        f.write(blocks[0] + "".join(h + b for h, b in zip(heads, blocks[1:])))
    return n


def main():
    src, dst = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(src)
    before = snapshot(board)
    n = 0
    for f in board.GetFootprints():
        placed = D.PLACED.get(f.GetReference())
        if placed is None:
            continue
        b = D.BOM[placed[0]]
        f.SetField("Manufacturer", b[5])
        f.SetField("MPN", b[6])
        n += 1
    netguard.guarded_save(board, dst, "aisler_board")
    if snapshot(pcbnew.LoadBoard(dst)) != before:
        sys.exit("tracks or nets changed in the Aisler copy")
    if schematic(sys.argv[3], sys.argv[4]) != n:
        sys.exit("the board and schematic copies changed a different number of parts")
    print(f"Aisler copy: {n} parts carry the western MPN")


if __name__ == "__main__":
    main()
