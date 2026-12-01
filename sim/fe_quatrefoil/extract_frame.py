"""Extract the frame solid and the cap from the r3 assembly STEP with OpenCASCADE (FreeCAD's Part module). Run with
FreeCAD's own interpreter:

    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd extract_frame.py

The STEP root bodies are shell (the frame), cap, tray, adapter, tail_pin, xiao_retainer (r3_build.py stage_final).
The frame is the one solid whose bounding box spans the whole aircraft (x -85.2 to 76.2, y +-69.3, z 0 to 23.4);
its OCC tessellation lies within 0.036 mm of quatrefoil_r3_frame.stl (checked when written).
Writes work/frame_r3.step and .brep, work/cap.stl (for finding the cap seat), work/frame_faces.json (each face's
width 2A/P: the CAD has 59 faces narrower than 0.13 mm, from the 0.1 mm cap-seat gaps and the tab cuts; mesh.py grades
the element size down to them).
"""
import json
import os

import FreeCAD
import Import
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
VARIANT = os.environ.get("FQ_VARIANT", "r3")
WORK = os.path.join(HERE, "work" if VARIANT == "r3" else f"work_{VARIANT}")
CAD = os.path.join(HERE, "..", "..", "cad", "concepts2", f"quatrefoil_{VARIANT}")
os.makedirs(WORK, exist_ok=True)
solids = []
if VARIANT == "r3":
    # r3: the frame and cap are root bodies of the assembly STEP
    STEP = os.path.join(CAD, "quatrefoil_r3_assembly.step")
    doc = FreeCAD.newDocument("asm")
    Import.insert(STEP, "asm")
    for o in doc.Objects:
        if hasattr(o, "Shape") and len(o.Shape.Solids) == 1 and o.Shape.ShapeType in ("Solid", "Compound"):
            solids.append((o.Label, o.Shape.Solids[0]))
else:
    # r5: the master is the frame STEP itself (FreeCAD/OCC, cad/concepts2/quatrefoil_r5/README.md); the cap is r3's
    import Part
    STEP = os.path.join(CAD, f"quatrefoil_{VARIANT}_frame.step")
    sh = Part.Shape()
    sh.read(STEP)
    solids.append(("frame", sh.Solids[0]))


def span(s):
    b = s.BoundBox
    return b.XLength * b.YLength


frame = max((s for _, s in solids), key=span)
b = frame.BoundBox
assert b.XLength > 150 and b.YLength > 130 and b.ZMin > -0.5, "frame solid not found"     # OCC boxes are loose on B-splines
cap = [s for _, s in solids if abs(s.BoundBox.ZMax - 23.55) < 0.05 and abs(s.BoundBox.ZMin - 10.0) < 0.05]
if VARIANT != "r3":
    import shutil
    shutil.copy(os.path.join(CAD, f"quatrefoil_{VARIANT}_cap.stl"), os.path.join(WORK, "cap.stl"))
# one face is a 0.0008 mm wide, 22 mm long planar strip at z 13.05 by the tail (a cap-seat gap remnant): no mesher
# closes a surface mesh across it, so it is removed with OCC's defeaturing (BRepAlgoAPI_Defeaturing); the solid stays
# valid and one piece, and the OCC volume changes by 2.2 mm3 (0.003 g)


def width(f):
    P = sum(e.Length for e in f.Edges)
    return 2 * f.Area / P if P > 0 else 0.0


v0 = frame.Volume
worst = [f for f in frame.Faces if width(f) < 0.001]
if worst:
    df = frame.defeaturing(worst)
    assert df.isValid() and len(df.Solids) == 1, "defeaturing failed"
    frame = df.Solids[0]
removed = {"faces_removed": len(worst), "occ_volume_change_mm3": frame.Volume - v0}
frame.exportStep(os.path.join(WORK, f"frame_{VARIANT}.step"))
frame.exportBrep(os.path.join(WORK, f"frame_{VARIANT}.brep"))
if cap:
    m = MeshPart.meshFromShape(Shape=cap[0], LinearDeflection=0.02, AngularDeflection=0.2)
    m.write(os.path.join(WORK, "cap.stl"))
faces = []
for i, f in enumerate(frame.Faces):
    P = sum(e.Length for e in f.Edges)
    faces.append({"gmsh_surface": i + 1, "width_mm": 2 * f.Area / P if P > 0 else 0.0, "type": f.Surface.__class__.__name__})
json.dump({"faces": faces, "n_faces": len(faces), "bbox": [b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax],
           "cap_found": bool(cap) or VARIANT != "r3", "source": STEP, **removed}, open(os.path.join(WORK, "frame_faces.json"), "w"), indent=1)
print(removed, "frame faces", len(faces), "narrow < 0.13 mm:", sum(1 for f in faces if f["width_mm"] < 0.13), "cap", bool(cap))
