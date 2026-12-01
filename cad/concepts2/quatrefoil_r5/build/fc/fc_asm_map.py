# Quatrefoil r5: what the r3 assembly STEP holds (read only): every object with a shape, its label path, solids and box.
import FreeCAD as App, Part, Import, json, time
t0 = time.time()
doc = App.newDocument('r3asm'); Import.insert('/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/quatrefoil_r3_assembly.step', doc.Name)
rows = []
for o in doc.Objects:
    if not hasattr(o, 'Shape') or o.Shape.isNull() or o.TypeId != 'Part::Feature': continue
    par = [p.Label for p in o.InListRecursive if p.TypeId == 'App::Part']
    s = o.Shape; bb = s.BoundBox
    rows.append(dict(name=o.Name, label=o.Label, parents=par, solids=len(s.Solids), faces=len(s.Faces), bbox=[round(v, 2) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)]))
json.dump(rows, open('/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/r3_assembly_map.json', 'w'), indent=1)
print('ASM objects', len(rows), 's', round(time.time() - t0, 1), flush=True)
