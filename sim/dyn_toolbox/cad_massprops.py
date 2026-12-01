"""Volume, centre and inertia of the printed frame and canopy from their STEP files (FreeCAD).

Run: /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd sim/dyn_toolbox/cad_massprops.py
Writes sim/dyn_toolbox/out/cad_massprops.json. Inertia is per unit density (mm^5), about each part's own centre.
"""
import json
import os

import Part

HERE = "/Users/paing/Documents/pursuit_drone/sim/dyn_toolbox"
CAD = os.path.normpath(os.path.join(HERE, "..", "..", "cad", "frame_b", "out"))
out = {}
for key, name in (("frame", "frame_only.step"), ("canopy", "canopy.step")):
    solids = Part.read(os.path.join(CAD, name)).Solids
    vol = sum(s.Volume for s in solids)
    cen = [sum(s.Volume * getattr(s.CenterOfMass, a) for s in solids) / vol for a in "xyz"]
    inertia = [[0.0] * 3 for _ in range(3)]
    for s in solids:
        mat = s.MatrixOfInertia
        d = [getattr(s.CenterOfMass, a) - cen[i] for i, a in enumerate("xyz")]
        d2 = sum(v * v for v in d)
        for i in range(3):
            for j in range(3):
                inertia[i][j] += mat.A[i * 4 + j] + s.Volume * ((d2 if i == j else 0.0) - d[i] * d[j])
    out[key] = {"file": name, "solids": len(solids), "volume_mm3": vol, "centre_mm": cen, "inertia_mm5": inertia}
with open(os.path.join(HERE, "out", "cad_massprops.json"), "w") as fh:
    json.dump(out, fh, indent=1)
print("wrote cad_massprops.json")
