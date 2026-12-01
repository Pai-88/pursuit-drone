# Quatrefoil r5 print check, plate P1 (frame): Bambu P1S, 0.4 nozzle, PLA Basic, Textured PEI at 55 C, 0.20 mm, tree supports
# from the plate. Settings, orientation and layout as quatrefoil_r3/build/r3_slice.py; profile flattening as quatrefoil_r4/build/r4_slice.py.
# Support is counted two ways, never from un-retract moves:
#   by_feature: E of extruding moves (G1/G2/G3 with X or Y and E > 0) under the slicer's own '; FEATURE: Support*' tags
#   off_minus:  the slicer's header filament weight with supports on, less the same plate sliced with supports off
# Usage: python3 r5_slice.py          r5 frame (quatrefoil_r5_frame.stl)
#        python3 r5_slice.py --ref    r3 frame, same settings and counting, as the baseline
import json, os, re, subprocess, sys, zipfile, glob
import numpy as np, trimesh
sys.dont_write_bytecode = True
ROOT = '/Users/paing/Documents/pursuit_drone/'
R3 = ROOT + 'cad/concepts2/quatrefoil_r3/'; R5 = ROOT + 'cad/concepts2/quatrefoil_r5/'
OUTD = R5 + 'print/'; WORK = OUTD + 'work/'; os.makedirs(WORK, exist_ok=True)
BS = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
PROF = '/Applications/BambuStudio.app/Contents/Resources/profiles/BBL'
BED = 256.0
REF = '--ref' in sys.argv
SRC = R3 + 'quatrefoil_r3_frame.stl' if REF else R5 + 'quatrefoil_r5_frame.stl'
PNAME = 'P1_frame_r3ref' if REF else 'P1_frame_r5'


def _find(kind, name):
    p = os.path.join(PROF, kind, name + '.json')
    if os.path.exists(p): return p
    for f in glob.glob(os.path.join(PROF, kind, '*.json')):
        try:
            if json.load(open(f)).get('name') == name: return f
        except Exception: pass
    raise SystemExit('profile not found: ' + name)


def flat(kind, name):
    d = json.load(open(_find(kind, name))); chain = [d]
    while chain[-1].get('inherits'): chain.append(json.load(open(_find(kind, chain[-1]['inherits']))))
    out = {}
    for c in reversed(chain):
        for inc in c.get('include', []) or []: out.update({k: v for k, v in json.load(open(_find(kind, inc))).items() if k not in ('name', 'type', 'instantiation', 'from', 'setting_id')})
        out.update(c)
    out.pop('include', None); out.pop('inherits', None); out['name'] = name; out['from'] = 'User'; return out


mach = flat('machine', 'Bambu Lab P1S 0.4 nozzle'); fil = flat('filament', 'Bambu PLA Basic @BBL P1S 0.4 nozzle'); proc = flat('process', '0.20mm Standard @BBL X1C')
fil['filament_colour'] = ['#000000']
proc.update({'name': 'quatrefoil_r5', 'wall_loops': '2', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'gyroid', 'top_shell_layers': '4', 'bottom_shell_layers': '3',
             'enable_support': '1', 'support_type': 'tree(auto)', 'support_on_build_plate_only': '1', 'brim_type': 'no_brim', 'curr_bed_type': 'Textured PEI Plate',
             'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28'], 'compatible_printers': [mach['name']],
             'compatible_printers_condition': '', 'wall_generator': 'arachne'})
mach['from'] = 'system'; fil['from'] = 'system'; mach.update({'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28']})
M_, F_ = WORK + 'machine.json', WORK + 'filament.json'
json.dump(mach, open(M_, 'w'), indent=1); json.dump(fil, open(F_, 'w'), indent=1)
GPM = np.pi * 0.875 ** 2 * 1.24 / 1000                     # g per mm of 1.75 filament at 1.24 g/cm3, as r3


def place():
    m = trimesh.load(SRC, force='mesh'); m.apply_translation(-m.bounds[0]); m.apply_translation([24.0, 34.0, 0])
    if m.bounds[1, 0] > BED - 6 or m.bounds[1, 1] > BED - 6: raise SystemExit('frame does not fit the plate')
    f = WORK + PNAME + '_frame.stl'; m.export(f); return f


def slice_(stl, support, tag):
    p = dict(proc); p['enable_support'] = '1' if support else '0'; pf = WORK + 'process_' + tag + '.json'; json.dump(p, open(pf, 'w'), indent=1)
    out3 = tag + '.3mf'; logf = WORK + 'log_' + tag + '.txt'
    subprocess.run([BS, '--load-settings', M_ + ';' + pf, '--load-filaments', F_, '--arrange', '0', '--slice', '0', '--export-3mf', out3, '--outputdir', OUTD, stl],
                   stdout=open(logf, 'w'), stderr=subprocess.STDOUT, check=True)
    res = None
    for by_ in ('plate_1.gcode', 'result.json'):
        if os.path.exists(OUTD + by_): os.replace(OUTD + by_, WORK + tag + '_' + by_)
    if os.path.exists(WORK + tag + '_result.json'): res = json.load(open(WORK + tag + '_result.json'))
    z = zipfile.ZipFile(OUTD + out3); g = z.read('Metadata/plate_1.gcode').decode(); ps = json.loads(z.read('Metadata/project_settings.config'))
    si = z.read('Metadata/slice_info.config').decode() if 'Metadata/slice_info.config' in z.namelist() else ''; z.close()
    feat = ''; by = {}
    for ln in g.split('\n'):
        if ln.startswith('; FEATURE:'): feat = ln[10:].strip()
        elif ln.startswith(('G1 ', 'G2 ', 'G3 ')) and ' E' in ln and (' X' in ln or ' Y' in ln):
            e = float(re.search(r' E(-?[\d.]+)', ln).group(1))
            if e > 0: by[feat] = by.get(feat, 0.0) + e
    mmf = sum(float(v) for v in re.search(r'total filament length \[mm\] : ([\d.,]+)', g).group(1).split(',') if v)
    return dict(file=os.path.relpath(OUTD + out3, ROOT), time=re.search(r'total estimated time: ([^\n;]+)', g).group(1).strip(),
                header_weight_g=float(re.search(r'total filament weight \[g\] : ([\d.]+)', g).group(1)), filament_mm=round(mmf, 1), grams_1p24=round(mmf * GPM, 2),
                grams_by_feature={k: round(v * GPM, 2) for k, v in sorted(by.items())}, support_by_feature_g=round(sum(v for k, v in by.items() if 'upport' in k) * GPM, 2),
                relative_e=bool(re.search(r'^M83', g, re.M)), bed_type=ps.get('curr_bed_type'), bed=sorted(set(re.findall(r'^M1[49]0 S(\d+)', g, re.M))),
                bed_55=bool(re.search(r'^M1[49]0 S55\b', g, re.M)), cool_plate=('Cool Plate' in str(ps.get('curr_bed_type'))), nozzle=sorted(set(re.findall(r'^M10[49] S(\d+)', g, re.M))),
                p1s_start='machine: P1S' in g, layer_height=ps.get('layer_height'), filament=ps.get('filament_settings_id'), enable_support=ps.get('enable_support'),
                slicer_used_g=re.findall(r'used_g="([\d.]+)"', si), warnings_slice_info=[dict(re.findall(r'(\w+)="([^"]*)"', w)) for w in re.findall(r'<warning ([^>]*)/?>', si)],
                warnings_log=[ln.strip() for ln in open(logf, errors='replace') if re.search(r'\[(warning|error)\]', ln, re.I)][:40],
                slicer_result=None if res is None else dict(error=res.get('error_string'), return_code=res.get('return_code'),
                                                             warning_message=[q.get('warning_message') for q in res.get('sliced_plates', [])]))


stl = place(); on = slice_(stl, True, PNAME); off = slice_(stl, False, PNAME + '_nosupport')
rep = dict(source=os.path.relpath(SRC, ROOT), supports_on=on, supports_off=off,
           support_off_minus_g=round(on['header_weight_g'] - off['header_weight_g'], 2))
path = OUTD + 'slice_report_' + ('r3ref' if REF else 'r5') + '.json'; json.dump({PNAME: rep}, open(path, 'w'), indent=1)
print(json.dumps(rep, indent=1))
