"""ParaView pictures of work_fat_r5/worst_pv.npz (fat_vtu_r5.py), house cameras of figs.py:
    FQ_VARIANT=r5 /Applications/ParaView-6.2.1.app/Contents/bin/pvbatch fat_fig_r5.py"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paraview.simple as _ps
from paraview.simple import *
_ps._DisableFirstRenderCameraReset()
import types
# figs.py draws every picture at import: only its definitions are executed (text before its job loop), nothing is written
fg = types.SimpleNamespace(); _ns = {"__file__": os.path.join(HERE, "figs.py"), "__name__": "figs_defs"}
exec(open(os.path.join(HERE, "figs.py")).read().split("# one picture per pvbatch process")[0], _ns); fg.__dict__.update(_ns)
from vtkmodules.vtkCommonDataModel import vtkUnstructuredGrid, vtkCellArray, vtkCellTypes
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from vtkmodules.vtkIOXML import vtkXMLUnstructuredGridWriter
PRESET = os.environ.get("PV_PRESET", "Viridis")
O = os.path.join(HERE, "work_fat_r5"); d = np.load(os.path.join(O, "worst_pv.npz"))
g = vtkUnstructuredGrid(); p = vtkPoints(); p.SetData(numpy_to_vtk(d["xyz"].astype(float), deep=1)); g.SetPoints(p)
t = d["tet"].astype(np.int64); n = len(t)
ca = vtkCellArray(); ca.SetData(numpy_to_vtkIdTypeArray(np.arange(0, 4 * n + 1, 4, dtype=np.int64), deep=1), numpy_to_vtkIdTypeArray(t.ravel(), deep=1))
g.SetCells(10, ca)
for k, nm in enumerate(("along", "across", "shear")):
    x = numpy_to_vtk(d["a"][:, k].astype(float), deep=1); x.SetName(nm); g.GetPointData().AddArray(x)
w = vtkXMLUnstructuredGridWriter(); w.SetFileName(os.path.join(O, "worst.vtu")); w.SetInputData(g); w.Write()
ONLY = os.environ["FAT_FIG"].split("/")                  # one picture per process: along/hub2w etc
for nm, title in (("along", "Along layers (MPa)"), ("across", "Across layers (MPa)")):
    for cam in ("hub2w", "iso"):
        if [nm, cam] != ONLY:
            continue
        ResetSession(); v = fg.view_for(cam); r = XMLUnstructuredGridReader(FileName=[os.path.join(O, "worst.vtu")])
        fg.outline(v, r); s = Show(r, v); lut = GetColorTransferFunction(nm); lut.ApplyPreset(PRESET, True)
        s.ColorArrayName = ["POINTS", nm]; s.LookupTable = lut; s.Specular = 0.0
        hi = 14.5 if nm == "along" else 15.7               # hot spots: along, hub nodes clear of the motor edge; across, all nodes
        lut.RescaleTransferFunction(0.0, hi); lut.AutomaticRescaleRangeMode = "Never"
        fg.scalar_bar(v, lut, title, "%-#6.3g"); v = fg.view_for(cam)
        Render(v); SaveScreenshot(os.path.join(O, f"fat_{nm}_{cam}.png"), v, ImageResolution=[fg.W, fg.H])
        print(nm, cam, "cap", hi)
