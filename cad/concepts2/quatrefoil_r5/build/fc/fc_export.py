# Quatrefoil r5 exports, FreeCAD headless (freecadcmd fc_export.py): the r5 frame STEP and the r5 assembly STEP.
# Assembly = r5 frame + r4 tray + the r3 cap, camera adapter (10 deg, as the r3 assembly), tail pin, XIAO retainer + the r3 bought-part
# blocks and released carrier, with the Pololu 3417 solids of the r4 study in place of the r3 range block and lead. No tessellation here.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc')
from fc_lib import *
import Import
t0 = time.time(); r5 = Part.Shape(); r5.importBrep(FC + 'r5_frame.brep')
doc = App.newDocument('r5')
f = doc.addObject('Part::Feature', 'shell'); f.Shape = r5; f.Label = 'quatrefoil_r5_frame'
Import.export([f], R5 + 'quatrefoil_r5_frame.step'); log('export: frame STEP s', round(time.time() - t0, 1))
src = App.newDocument('r3asm'); Import.insert(R3 + 'quatrefoil_r3_assembly.step', src.Name)
NAMES = {'COMPOUND001': 'cap', 'COMPOUND003': 'adapter', 'COMPOUND004': 'tail_pin', 'COMPOUND005': 'xiao_retainer'}
root = doc.addObject('App::Part', 'quatrefoil_r5'); root.Label = 'quatrefoil_r5'
def feat(parent, name, shape):
    o = doc.addObject('Part::Feature', name.replace('-', '_')); o.Shape = shape; o.Label = name; parent.addObject(o); return o
fr = doc.addObject('Part::Feature', 'shell_asm'); fr.Shape = r5; fr.Label = 'shell'; root.addObject(fr)
feat(root, 'tray', read_step(R4 + 'quatrefoil_r4_tray.step'))
car = doc.addObject('App::Part', 'asm_carrier_release'); car.Label = 'asm_carrier_release'; root.addObject(car)
kept, dropped = [], []
for o in src.Objects:
    if o.TypeId != 'Part::Feature' or o.Shape.isNull(): continue
    if o.Label in NAMES: feat(root, NAMES[o.Label], o.Shape.copy()); kept.append(NAMES[o.Label]); continue
    if o.Label.startswith('COMPOUND'): continue                           # COMPOUND = r3 frame, COMPOUND002 = r3 tray: replaced
    if o.Label in ('asm_range', 'asm_range_lead'): dropped.append(o.Label); continue
    if o.Label.startswith('asm_carrier_release'): feat(car, 'cr_%02d' % len(car.Group), o.Shape.copy()); continue
    g = doc.addObject('App::Part', o.Label); g.Label = o.Label; root.addObject(g); feat(g, o.Label[4:], o.Shape.copy()); kept.append(o.Label)
po = pololu_solids()
g = doc.addObject('App::Part', 'asm_range_pololu3417'); g.Label = 'asm_range_pololu3417'; root.addObject(g)
for k in ('module_pcb', 'module_sensor', 'module_parts', 'm2_screw'): feat(g, k, po[k])
g = doc.addObject('App::Part', 'asm_range_lead_pololu'); g.Label = 'asm_range_lead_pololu'; root.addObject(g)
for k in ('wire_GND', 'wire_VIN', 'wire_SDA', 'wire_SCL', 'range_lead_trunk'): feat(g, k, po[k])
doc.recompute()
Import.export([root], R5 + 'quatrefoil_r5_assembly.step')
n = sum(1 for o in doc.Objects if o.TypeId == 'Part::Feature') - 1
json.dump(dict(kept=kept, dropped=dropped, carrier_bodies=len(car.Group), bodies=n), open(FC + 'r5_assembly_contents.json', 'w'), indent=1)
log('export: assembly STEP, bodies', n, 'carrier bodies', len(car.Group), 'dropped', dropped, 's', round(time.time() - t0, 1))
