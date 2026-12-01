#!/usr/bin/env python3
"""Mesh case for the landed aircraft: tools/make_mesh_case.py with the box floor at z -5 mm (the foot soles are 5 mm foam,
docs/BUILD.md section 10) and the sides and top moved out 40 mm / to z 107 mm for the plume. The rotor columns stay cut.

    python3 tools/make_mesh_landed.py <meshcase>      then tools/mesh.sh <meshcase> 1
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_mesh_case as M  # noqa: E402

M.BOX = ((-0.140, -0.124, -0.005), (0.132, 0.124, 0.107))
M.main(sys.argv[1], 1, 0.0)
p = os.path.join(sys.argv[1], "system", "snappyHexMeshDict")
s = open(p).read()
assert s.count("-0.071 -0.0015") == 1
open(p, "w").write(s.replace("-0.071 -0.0015", "-0.071 -0.0055"))     # 1 mm cells in the 5 mm gap under the body
