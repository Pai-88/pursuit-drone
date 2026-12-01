# Quatrefoil r6 tray plate: r4_slice.py with the r6 tray and the two corner blocks. Bambu P1S, 0.4 nozzle, PLA Basic,
# Textured PEI at 55 C, 0.20 mm, tree supports from the plate. Settings, orientation and layout as r3_slice.py.
import json, os, re, subprocess, sys, zipfile, glob
import numpy as np, trimesh
sys.dont_write_bytecode = True
ROOT = '/path/to/pursuit_drone/'
R3 = ROOT + 'cad/concepts2/quatrefoil_r3/'; R6 = ROOT + 'cad/concepts2/quatrefoil_r6/'
OUTD = R6 + 'print/'; WORK = OUTD + 'work/'; os.makedirs(WORK, exist_ok=True)
BS = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
PROF = '/Applications/BambuStudio.app/Contents/Resources/profiles/BBL'
BED = 256.0
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0
R = trimesh.transformations.rotation_matrix

def _find(kind, name):
    p = os.path.join(PROF, kind, name + '.json')
    if os.path.exists(p): return p
    for f in glob.glob(os.path.join(PROF, kind, '*.json')):
        try:
            if json.load(open(f)).get('name') == name: return f
        except Exception: pass
    raise SystemExit('profile not found: ' + name)
def flat(kind, name):
    """Resolve the inherits chain of a Bambu Studio system profile into one flat json (the CLI does not do it for --load-settings)."""
    d = json.load(open(_find(kind, name))); chain = [d]
    while chain[-1].get('inherits'): chain.append(json.load(open(_find(kind, chain[-1]['inherits']))))
    out = {}
    for c in reversed(chain):
        for inc in c.get('include', []) or []: out.update({k: v for k, v in json.load(open(_find(kind, inc))).items() if k not in ('name', 'type', 'instantiation', 'from', 'setting_id')})
        out.update(c)
    out.pop('include', None); out.pop('inherits', None); out['name'] = name; out['from'] = 'User'; return out

def adapter_flat(m):
    """Undo the 10 deg display tilt, then stand it on the plate face, bars up."""
    m.apply_transform(R(np.radians(10.0), [0, 1, 0], [XCAM + PIVOT, CAM_Y, ZCAM])); m.apply_transform(R(np.radians(-90.0), [0, 1, 0])); return m
SRC = {'block_px': R6 + 'quatrefoil_r6_block_px.stl', 'block_nx': R6 + 'quatrefoil_r6_block_nx.stl', 'tray_r6': R6 + 'quatrefoil_r6_tray.stl', 'camera_adapter': R3 + 'quatrefoil_r3_camera_adapter.stl',
       'xiao_retainer': R3 + 'quatrefoil_r3_xiao_retainer.stl', 'tail_pin': R3 + 'quatrefoil_r3_tail_pin.stl'}
ORIENT = {'tray_r6': lambda m: m, 'block_px': lambda m: m, 'block_nx': lambda m: m, 'camera_adapter': adapter_flat, 'tail_pin': lambda m: m,
          'xiao_retainer': lambda m: m.apply_transform(R(np.pi, [1, 0, 0])) or m}
PNAME, PARTS = 'P3_tray_r6', ['tray_r6', 'camera_adapter', 'xiao_retainer', 'tail_pin', 'block_px', 'block_nx']
mach = flat('machine', 'Bambu Lab P1S 0.4 nozzle'); fil = flat('filament', 'Bambu PLA Basic @BBL P1S 0.4 nozzle'); proc = flat('process', '0.20mm Standard @BBL X1C')
fil['filament_colour'] = ['#000000']
proc.update({'name': 'quatrefoil_r6', 'wall_loops': '2', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'gyroid', 'top_shell_layers': '4', 'bottom_shell_layers': '3',
             'enable_support': '1', 'support_type': 'tree(auto)', 'support_on_build_plate_only': '1', 'brim_type': 'no_brim', 'curr_bed_type': 'Textured PEI Plate',
             'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28'], 'compatible_printers': [mach['name']],
             'compatible_printers_condition': '', 'wall_generator': 'arachne'})
mach['from'] = 'system'; fil['from'] = 'system'; mach.update({'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28']})
M_, P_, F_ = (WORK + n for n in ('machine.json', 'process.json', 'filament.json'))
json.dump(mach, open(M_, 'w'), indent=1); json.dump(proc, open(P_, 'w'), indent=1); json.dump(fil, open(F_, 'w'), indent=1)
out3 = PNAME + '.3mf'; logf = WORK + 'log_' + PNAME + '.txt'
if '--report-only' not in sys.argv:                      # --report-only: rebuild the report from the existing 3MF, no slicing
    files = []; x0, y0, row = 24.0, 34.0, 0.0
    for n in PARTS:
        m = trimesh.load(SRC[n], force='mesh'); m = ORIENT[n](m); m.apply_translation(-m.bounds[0])
        if x0 + m.extents[0] > BED - 6: x0, y0, row = 24.0, y0 + row + 8.0, 0.0
        m.apply_translation([x0, y0, 0]); x0 += m.extents[0] + 8.0; row = max(row, m.extents[1])
        if m.bounds[1, 1] > BED - 6: raise SystemExit('no room on the plate for ' + n)
        f = WORK + PNAME + '_' + n + '.stl'; m.export(f); files.append(f)
    subprocess.run([BS, '--load-settings', M_ + ';' + P_, '--load-filaments', F_, '--arrange', '0', '--slice', '0', '--export-3mf', out3, '--outputdir', OUTD] + files,
                   stdout=open(logf, 'w'), stderr=subprocess.STDOUT, check=True)
    for by_ in ('plate_1.gcode', 'result.json'):                # slicer by-products written next to the 3MF
        if os.path.exists(OUTD + by_): os.replace(OUTD + by_, WORK + by_)
z = zipfile.ZipFile(OUTD + out3); g = z.read('Metadata/plate_1.gcode').decode(); ps = json.loads(z.read('Metadata/project_settings.config'))
si = z.read('Metadata/slice_info.config').decode() if 'Metadata/slice_info.config' in z.namelist() else ''; z.close()
t = re.search(r'total estimated time: ([^\n;]+)', g).group(1).strip()
mmf = sum(float(v) for v in re.search(r'total filament length \[mm\] : ([\d.,]+)', g).group(1).split(',') if v)
gpm = np.pi * 0.875 ** 2 * 1.24 / 1000; feat = ''; by = {}
for ln in g.split('\n'):
    if ln.startswith('; FEATURE:'): feat = ln[10:].strip()
    elif ln.startswith(('G1 ', 'G2 ', 'G3 ')) and ' E' in ln and (' X' in ln or ' Y' in ln):
        e = float(re.search(r' E(-?[\d.]+)', ln).group(1))
        if e > 0: by[feat] = by.get(feat, 0.0) + e
sup = sum(v for k, v in by.items() if 'upport' in k)
warn_si = [dict(re.findall(r'(\w+)="([^"]*)"', w)) for w in re.findall(r'<warning ([^>]*)/?>', si)]
log_lines = [ln.strip() for ln in open(logf, errors='replace') if re.search(r'\[(warning|error)\]', ln, re.I)]
rep = dict(parts=PARTS, sources={k: os.path.relpath(v, ROOT) for k, v in SRC.items()}, time=t, grams=round(mmf * gpm, 2), filament_mm=round(mmf, 1), support_g=round(sup * gpm, 2),
           grams_by_feature={k: round(v * gpm, 2) for k, v in sorted(by.items())},
           slicer_used_g=re.findall(r'used_g="([\d.]+)"', si), slicer_prediction_s=re.findall(r'key="prediction" value="(\d+)"', si),
           bed_type=ps.get('curr_bed_type'), bed=sorted(set(re.findall(r'^M1[49]0 S(\d+)', g, re.M))), bed_55=bool(re.search(r'^M1[49]0 S55\b', g, re.M)),
           nozzle=sorted(set(re.findall(r'^M10[49] S(\d+)', g, re.M)))[:4], p1s_start='machine: P1S' in g, layer_height=ps.get('layer_height'),
           filament=ps.get('filament_settings_id'), warnings_slice_info=warn_si, warnings_log=log_lines[:40],
           slicer_result=(lambda r: dict(error=r.get('error_string'), return_code=r.get('return_code'), warning_message=[q.get('warning_message') for q in r.get('sliced_plates', [])],
                                          total_prediction_s=[q.get('total_predication') for q in r.get('sliced_plates', [])]))(json.load(open(WORK + 'result.json'))) if os.path.exists(WORK + 'result.json') else None)
json.dump({PNAME: rep}, open(OUTD + 'slice_report_r6.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
