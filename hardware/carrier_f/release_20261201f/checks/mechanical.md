# Mechanical checks

Design checks from the board file. Nothing is built.

| Check | Result | Value |
|---|---|---|
| C1 to C3 at a 6.8 mm plate and can | PASS | 0.20 mm gap |
| C2 to C4 at a 6.8 mm plate and can | PASS | 0.20 mm gap |
| C3 to X1 body at a 6.8 mm plate | PASS | 0.26 mm gap |
| C4 to X2 body at a 6.8 mm plate | PASS | 0.26 mm gap |
| Matrix holes in design.py against the photo | PASS | 0.04 mm at most (need 0.30) |
| Matrix outline beside the board | PASS | 0.83 mm gap, 0 outline points over the board (need 0.60) |
| BAT+ hole of the Matrix to WP3, 3 mm height step | PASS | 4.8 mm in plan, 5.7 mm (need 9.0 for the 10 mm lead) |
| BAT- hole of the Matrix to WP4, 3 mm height step | PASS | 7.3 mm in plan, 7.9 mm (need 9.0 for the 10 mm lead) |
| Battery leads do not cross | PASS | clear, 2.20 mm apart at least (need 1.80) |
| H5 post, 3.0 mm, to the XIAO edge | PASS | 0.30 mm |
| H5 post, 3.0 mm, to the nearest J or X pad | PASS | 0.16 mm |
| H6 post, 3.0 mm, to the XIAO edge | PASS | 0.30 mm |
| H6 post, 3.0 mm, to the nearest J or X pad | PASS | 0.16 mm |
| Outline to the duct walls, gate placement | PASS | 1.215 mm at (-12.00, 40.31) (need 0.78; polygon vertices alone 1.483) |
| Outline to the duct walls, r3 body placement | PASS | 1.133 mm at (12.49, 46.86) (need 0.78; polygon vertices alone 1.130) |
| H5 web to the board edge | PASS | 1.00 mm (need 1.0) |
| H6 web to the board edge | PASS | 1.00 mm (need 1.0) |
| Range pads 0.7 mm drill, 1.4 mm pad | PASS | [(0.7, 1.4)] |
| WP11 (GND) is the square pad | PASS | WP11 square, others round |
| Range pads to F2.1 | PASS | 0.80 mm |
| Between range pads | PASS | 0.60 mm |
| Range pads to the board edge | PASS | 0.30 mm |
| 7.0 mm SH plugs side by side | PASS | 1.00 mm between plugs |
| Outer plugs inside the board edge | PASS | 1.00 mm |
| Every via to every SMD pad | PASS | 0.110 mm at C5.2 (need 0.1) |
| MAIX label clear of the fitted XIAO | PASS | 3.20 mm |
| FLOW label clear of the fitted XIAO | PASS | 3.20 mm |
| FC label clear of the fitted XIAO | PASS | 3.20 mm |
| USB label clear of the fitted XIAO | PASS | 1.55 mm |
| USB arrow on bare board outside the XIAO | PASS | 3 strokes, nearest X 10.80 |
| Three top fiducials, not in a line | PASS | 3 fiducials, triangle 262 mm2 |
| Q10 SOT-23 land, pads 1.475 x 0.6 at -0.9375, 0.9375 | PASS | 3 pads |
| Q11 SOT-23 land, pads 1.475 x 0.6 at -0.9375, 0.9375 | PASS | 3 pads |
| Q12 SOT-23 land, pads 1.475 x 0.6 at -0.9375, 0.9375 | PASS | 3 pads |
| Q10 body to the board edge | PASS | 0.54 mm (need 0.40) |
| Q10 body to C3 at a 6.8 mm plate | PASS | 0.31 mm gap |
| Q10 body to the X1 body | PASS | 1.06 mm gap |
| J3 retention pads 1.2 x 2.0 at Y 2.0 | PASS | [(1.2, 2.0)] at Y [2.0] |
| J5 retention pads 1.2 x 2.0 at Y 2.0 | PASS | [(1.2, 2.0)] at Y [2.0] |
| J6 retention pads 1.2 x 2.0 at Y 2.0 | PASS | [(1.2, 2.0)] at Y [2.0] |

## Frame requirement, not checked from the board file

The H5 and H6 posts must be non-conductive, and must be checked against the J6 and J3 solder fillets on the printed part.
