# Slices three plates with the Bambu Studio CLI: P1S 0.4, PLA Basic, Textured PEI 55 C. Profiles flattened as quatrefoil_r5/build/r5_slice.py.
# S1 stand frame; S2 yoke; S3 coupon C; S4 coupon A; S5 four shield feet. No printing is done here.
import json, os, re, subprocess, sys, zipfile, glob
import numpy as np, trimesh
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)) + '/'; OUT = H + 'print/'; WORK = sys.argv[1] + '/'; os.makedirs(WORK, exist_ok=True)
BS = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'; PROF = '/Applications/BambuStudio.app/Contents/Resources/profiles/BBL'
def _find(kind, name):
    p = os.path.join(PROF, kind, name + '.json')
    if os.path.exists(p): return p
    for f in glob.glob(os.path.join(PROF, kind, '*.json')):
        if json.load(open(f)).get('name') == name: return f
def flat(kind, name):
    d = json.load(open(_find(kind, name))); ch = [d]
    while ch[-1].get('inherits'): ch.append(json.load(open(_find(kind, ch[-1]['inherits']))))
    o = {}
    for c in reversed(ch):
        for inc in c.get('include', []) or []: o.update({k: v for k, v in json.load(open(_find(kind, inc))).items() if k not in ('name', 'type', 'instantiation', 'from', 'setting_id')})
        o.update(c)
    o.pop('include', None); o.pop('inherits', None); o['name'] = name; o['from'] = 'User'; return o
mach, fil, proc = flat('machine', 'Bambu Lab P1S 0.4 nozzle'), flat('filament', 'Bambu PLA Basic @BBL P1S 0.4 nozzle'), flat('process', '0.20mm Standard @BBL X1C')
ex = {'printable_area': ['0x0', '256x0', '256x256', '0x256'], 'bed_exclude_area': ['0x0', '18x0', '18x28', '0x28']}
fil['filament_colour'] = ['#000000']; mach.update(ex); mach['from'] = 'system'; fil['from'] = 'system'
proc.update({'name': 'stand_r1', 'brim_type': 'no_brim', 'curr_bed_type': 'Textured PEI Plate', 'compatible_printers': [mach['name']], 'compatible_printers_condition': '', 'wall_generator': 'arachne',
             'sparse_infill_pattern': 'gyroid', 'top_shell_layers': '4', 'bottom_shell_layers': '4', 'support_type': 'tree(auto)', 'support_on_build_plate_only': '1', **ex})
json.dump(mach, open(WORK + 'm.json', 'w')); json.dump(fil, open(WORK + 'f.json', 'w'))
PL = {'S1_stand_frame': (dict(wall_loops='3', sparse_infill_density='20%', enable_support='0', brim_type='outer_only', brim_width='5', enable_height_slowdown=['1', '1'], slowdown_start_height=['90', '90'], slowdown_start_speed=['60', '60'], slowdown_start_acc=['2000', '2000'], slowdown_end_height=['151', '151'], slowdown_end_speed=['60', '60'], slowdown_end_acc=['2000', '2000']), [('stand_r1_frame', 128, 128)]),
      'S2_yoke': (dict(wall_loops='4', sparse_infill_density='40%', enable_support='0'), [('stand_r1_yoke', 128, 128)]),
      'S3_coupon_C': (dict(wall_loops='2', sparse_infill_density='15%', bottom_shell_layers='3', enable_support='1', support_remove_small_overhang='0'), [('coupon_C_r5duct', 128, 128)]),
      'S4_coupon_A': (dict(wall_loops='2', sparse_infill_density='15%', bottom_shell_layers='3', enable_support='0'), [('coupon_A_open', 128, 128)]),
      'S5_shield_feet': (dict(wall_loops='3', sparse_infill_density='15%', enable_support='0'), [('shield_foot', 128, 60 + 34 * k) for k in range(4)])}
rep = json.load(open(OUT + 'slice_report.json')) if os.path.exists(OUT + 'slice_report.json') else {}
if len(sys.argv) > 2: PL = {k: v for k, v in PL.items() if k in sys.argv[2:]}
for n, (pr, parts) in PL.items():
    ms = []
    for i, (p, x, y) in enumerate(parts):
        m = trimesh.load(H + p + '.stl', force='mesh'); c = (m.bounds[0] + m.bounds[1]) / 2; m.apply_translation([x - c[0], y - c[1], -m.bounds[0][2]]); ms.append(m)
    m = trimesh.util.concatenate(ms); f = WORK + n + '.stl'; m.export(f)
    def run(sup, tag):
        d = dict(proc); d.update(pr)
        if sup is not None: d['enable_support'] = sup
        json.dump(d, open(WORK + 'p.json', 'w'))
        subprocess.run([BS, '--load-settings', WORK + 'm.json;' + WORK + 'p.json', '--load-filaments', WORK + 'f.json', '--arrange', '0', '--slice', '0', '--export-3mf', tag + '.3mf', '--outputdir', WORK, f],
                       stdout=open(WORK + tag + '.log', 'w'), stderr=subprocess.STDOUT, timeout=400)
        z = zipfile.ZipFile(WORK + tag + '.3mf'); g = z.read('Metadata/plate_1.gcode').decode(); si = z.read('Metadata/slice_info.config').decode(); ps = json.loads(z.read('Metadata/project_settings.config')); z.close()
        feat = ''; by = {}
        for ln in g.split('\n'):
            if ln.startswith('; FEATURE:'): feat = ln[10:].strip()
            elif ln.startswith(('G1 ', 'G2 ', 'G3 ')) and ' E' in ln and (' X' in ln or ' Y' in ln):
                e = float(re.search(r' E(-?[\d.]+)', ln).group(1)); by[feat] = by.get(feat, 0) + max(e, 0)
        gpm = np.pi * .875 ** 2 * 1.24e-3
        return dict(time=re.search(r'total estimated time: ([^\n;]+)', g).group(1).strip(), filament_g=float(re.search(r'total filament weight \[g\] : ([\d.]+)', g).group(1)),
                    support_g=round(sum(v for k, v in by.items() if 'upport' in k) * gpm, 2), by_feature_g={k: round(v * gpm, 2) for k, v in by.items() if v * gpm > .05}, bed=ps.get('curr_bed_type'), bed_C=sorted(set(re.findall(r'^M1[49]0 S(\d+)', g, re.M))),
                    warnings=[w for w in re.findall(r'<warning ([^>]*)', si)])
    r = run(None, n); os.replace(WORK + n + '.3mf', OUT + n + '.3mf')
    if pr['enable_support'] == '0': r['support_check'] = 'sliced without support; a floating-region warning would show in warnings'
    r['mesh_solid_g_1p24'] = round(m.volume * 1.24e-3, 2); r['settings'] = pr; rep[n] = r
json.dump(rep, open(OUT + 'slice_report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
