# Panel checks, release e

Design checks on the panel file. Nothing is built.

| Check | Result | Value |
|---|---|---|
| Panel outline 70.0 x 81.8 mm at X -35, Y -20 | PASS | 70.000 x 81.800 at (-35.00, -20.00), 7 inner openings |
| Inner openings: two side gaps, fork slot, H1 to H4 | PASS | 7 |
| Every board footprint unmoved in the panel | PASS | 62 footprints, moved [] |
| Extra footprints: 3 rail fiducials and 4 tooling holes | PASS | ['RFID1', 'RFID2', 'RFID3'], 4 unnamed holes |
| Tracks and vias identical to the board | PASS | 245 tracks and vias |
| Pours identical to the board | PASS | 11 pour groups |
| Extra material beside the board is six corner patches of about 0.054 mm2 | PASS | 6 patches over 0.01 mm2 (6 slivers, 0.0000 mm2), 0.324 mm2 in all, board not covered 0.000004 mm2 |
| V-cut lines at Y -15.0 and Y 56.8, full width on Edge.Cuts, labelled, on no other layer | PASS | [-15.0, 56.8], [70.0, 70.0] mm, 2 labels, 0 on User.Comments |
| Connecting edges on the V-cut lines 5.0 mm or longer (board 0.8 mm) | FAIL | [(-15.0, 4.49), (-15.0, 4.49), (56.8, 24.99)] |
| Rail fiducials 1.0 mm at their positions | PASS | {'RFID1': (-25.0, -16.15), 'RFID2': (25.0, -16.15), 'RFID3': (-25.0, 57.95)} |
| Tooling holes 4 x 2.0 mm | PASS | [(-31.5, -17.5), (-31.5, 59.3), (31.5, -17.5), (31.5, 59.3)] |
| DRC, JLCPCB 2-layer rules, on the panel | PASS | 0 errors, 0 unconnected, 139 silk notes |

The board inside the panel is the released board, unmoved and unchanged. Optional study: the order is the bare board, and V-cut is not available with Economic PCBA.
