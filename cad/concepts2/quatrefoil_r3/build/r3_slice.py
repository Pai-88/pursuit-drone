# Quatrefoil r3 print check: Bambu P1S, 0.4 nozzle, PLA Basic, Textured PEI at 55 C, 0.20 mm, tree supports from the plate.
import json, os, re, subprocess, sys, zipfile
import numpy as np, trimesh
sys.path.insert(0, '/Users/paing/Documents/scenario3_pump/home_build/plates_v32')
from flatten import flat
from r3_layout import *
D_ = ROOT + 'cad/concepts2/quatrefoil_r3/'
OUTD = D_ + 'print/'; WORK = OUTD + 'work/'; os.makedirs(WORK, exist_ok=True)
BS = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
BED = 256.0
R = trimesh.transformations.rotation_matrix
def adapter_flat(m):
    """Undo the 10 deg display tilt, then stand it on the plate face, bars up."""
    m.apply_transform(R(np.radians(10.0), [0, 1, 0], [XCAM + PIVOT, CAM_Y, ZCAM])); m.apply_transform(R(np.radians(-90.0), [0, 1, 0])); return m
ORIENT = {'frame': lambda m: m, 'cap': lambda m: m, 'tray': lambda m: m, 'camera_adapter': adapter_flat,
          'tail_pin': lambda m: m.apply_transform(R(np.pi / 2, [0, 1, 0])) or m, 'xiao_retainer': lambda m: m.apply_transform(R(np.pi, [1, 0, 0])) or m}
ORIENT['tail_pin'] = lambda m: m                                     # lies along x on the bed, shaft supported
PLATES = {'P1_frame': ['frame'], 'P2_cap': ['cap'], 'P3_tray_small': ['tray', 'camera_adapter', 'xiao_retainer', 'tail_pin']}
mach = flat('machine', 'Bambu Lab P1S 0.4 nozzle'); fil = flat('filament', 'Bambu PLA Basic @BBL P1S 0.4 nozzle'); proc = flat('process', '0.20mm Standard @BBL X1C')
fil['filament_colour'] = ['#000000']
proc.update({'name': 'quatrefoil_r3', 'wall_loops': '2', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'gyroid', 'top_shell_layers': '4', 'bottom_shell_layers': '3',
             'enable_support': '1', 'support_type': 'tree(auto)', 'support_on_build_plate_only': '1', 'brim_type': 'no_brim', 'curr_bed_type': 'Textured PEI Plate',
             'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28'], 'compatible_printers': [mach['name']],
             'compatible_printers_condition': '', 'wall_generator': 'arachne'})
mach['from'] = 'system'; fil['from'] = 'system'; mach.update({'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28']})
M_, P_, F_ = (WORK + n for n in ('machine.json', 'process.json', 'filament.json'))
json.dump(mach, open(M_, 'w'), indent=1); json.dump(proc, open(P_, 'w'), indent=1); json.dump(fil, open(F_, 'w'), indent=1)
report = {}
for pname, parts in PLATES.items():
    files = []; x0, y0, row = 24.0, 34.0, 0.0
    for n in parts:
        m = trimesh.load(D_ + 'quatrefoil_r3_' + n + '.stl', force='mesh'); m = ORIENT[n](m); m.apply_translation(-m.bounds[0])
        if x0 + m.extents[0] > BED - 6: x0, y0, row = 24.0, y0 + row + 8.0, 0.0
        m.apply_translation([x0, y0, 0]); x0 += m.extents[0] + 8.0; row = max(row, m.extents[1])
        if m.bounds[1, 1] > BED - 6: raise SystemExit('no room on ' + pname + ' for ' + n)
        f = WORK + pname + '_' + n + '.stl'; m.export(f); files.append(f)
    out3 = pname + '.3mf'
    subprocess.run([BS, '--load-settings', M_ + ';' + P_, '--load-filaments', F_, '--arrange', '0', '--slice', '0', '--export-3mf', out3, '--outputdir', OUTD] + files,
                   stdout=open(WORK + 'log_' + pname + '.txt', 'w'), stderr=subprocess.STDOUT, check=True)
    z = zipfile.ZipFile(OUTD + out3); g = z.read('Metadata/plate_1.gcode').decode(); ps = json.loads(z.read('Metadata/project_settings.config')); z.close()
    t = re.search(r'total estimated time: ([^\n;]+)', g).group(1).strip()
    mmf = sum(float(v) for v in re.search(r'total filament length \[mm\] : ([\d.,]+)', g).group(1).split(',') if v)
    gpm = np.pi * 0.875 ** 2 * 1.24 / 1000; feat = ''; sup = 0.0; absolute = False; last = 0.0
    for ln in g.split('\n'):
        if ln.startswith('; FEATURE:'): feat = ln[10:].strip()
        elif ln.startswith(('G1 ', 'G2 ', 'G3 ')) and ' E' in ln:
            e = float(re.search(r' E(-?[\d.]+)', ln).group(1))
            if e > 0 and 'upport' in feat: sup += e
    report[pname] = dict(parts=parts, time=t, grams=round(mmf * gpm, 2), support_g=round(sup * gpm, 2), bed_type=ps.get('curr_bed_type'),
                         bed_55=bool(re.search(r'^M1[49]0 S55\b', g, re.M)), nozzle=sorted(set(re.findall(r'^M10[49] S(\d+)', g, re.M)))[:4], p1s_start='machine: P1S' in g)
    print(pname, report[pname], flush=True)
json.dump(report, open(OUTD + 'slice_report.json', 'w'), indent=1)
