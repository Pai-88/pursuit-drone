"""CalculiX .frd to VTU with FreeCAD's own reader and writer (feminout.importCcxFrdResults, Fem.writeResult).
Run with FreeCAD's interpreter:

    freecadcmd tovtu.py            (arguments through the environment: TOVTU_FRD, TOVTU_OUT, TOVTU_SETS)

TOVTU_SETS: comma-separated 1-based result-set numbers to write (default: all); each set goes to <out>_<k>.vtu.
Nothing here computes a field: the reader parses the solver's output and the writer stores it.
"""
import os
import sys

import FreeCAD
import ObjectsFem
import Fem
from feminout import importCcxFrdResults as frd
from feminout import importToolsFem as tools

src = os.environ["TOVTU_FRD"]
out = os.environ["TOVTU_OUT"]
want = os.environ.get("TOVTU_SETS", "")
m = frd.read_frd_result(src)
doc = FreeCAD.newDocument("r")
mesh = tools.make_femmesh(m)
mobj = ObjectsFem.makeMeshResult(doc, "mesh")
mobj.FemMesh = mesh
results = m["Results"]
sets = [int(k) for k in want.split(",") if k.strip()] or list(range(1, len(results) + 1))
for k in sets:
    r = results[k - 1]
    res = ObjectsFem.makeResultMechanical(doc, f"res{k}")
    res.Mesh = mobj
    res = tools.fill_femresult_mechanical(res, r)
    doc.recompute()
    fn = f"{out}_{k}.vtu"
    Fem.writeResult(fn, res)
    print("wrote", fn, "time", r.get("time"), flush=True)
