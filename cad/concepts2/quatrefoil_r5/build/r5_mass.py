# Quatrefoil r5 body masses and centres (CAD, calc), written as body_mass.json in the r3 format, and the CG through r5_cg (r3_cg).
# Frame: the r3 Fusion figure (quatrefoil_r3/build/body_mass.json) plus the fillet material: per hub, the r5 hub piece less the r3 hub
# piece (both cut from the STEPs by OpenCASCADE to r 9.2, z -0.5 to 3.0, closed FreeCAD meshes, r5_meshes.json); the B-rep difference
# of the same pieces is in fc/r5_check.json. Tray: the r4 tray (quatrefoil_r4/build/pololu_fusion.json). Cap, camera adapter, tail pin,
# XIAO retainer: r3, unchanged. PLA 1.24 g/cm3 as r3.
import json, numpy as np, sys
sys.dont_write_bytecode = True
R3 = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/'; R4 = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r4/'; R5 = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/'
B3 = json.load(open(R3 + 'build/body_mass.json')); T4 = json.load(open(R4 + 'build/pololu_fusion.json'))['tray_r4']
MJ = json.load(open(R5 + 'build/r5_meshes.json')); CK = json.load(open(R5 + 'build/fc/r5_check.json'))
dV = 0.0; mom = np.zeros(3)
for h in (1, 2, 3, 4):
    p5, p3 = MJ['piece_r5_%d' % h], MJ['piece_r3_%d' % h]; d = p5['volume_mm3'] - p3['volume_mm3']
    dV += d; mom += p5['volume_mm3'] * np.array(p5['centre']) - p3['volume_mm3'] * np.array(p3['centre'])
cA = mom / dV; dV_brep = sum(CK['pieces'][k]['added_brep'] for k in CK['pieces'])
dm = dV * 1.24e-3; g3 = B3['g']['shell']; com3 = np.array(B3['com']['shell'])
g5 = g3 + dm; com5 = (g3 * com3 + dm * cA) / g5
B = {'g': dict(B3['g']), 'com': dict(B3['com'])}
B['g']['shell'] = round(g5, 3); B['com']['shell'] = [round(float(v), 3) for v in com5]
B['g']['tray'] = round(T4['mass_g_pla_1p24'], 3); B['com']['tray'] = [round(v, 3) for v in T4['com']]
B['source'] = dict(shell='r3 Fusion figure + fillets (r5 minus r3 hub pieces, closed FreeCAD meshes)', tray='r4 tray, Fusion (quatrefoil_r4/build/pololu_fusion.json)', others='r3 Fusion (quatrefoil_r3/build/body_mass.json)',
                   fillets=dict(mesh_mm3=round(dV, 3), brep_mm3=round(dV_brep, 3), g=round(dm, 4), centroid=[round(float(v), 2) for v in cA]))
json.dump(B, open(R5 + 'build/body_mass.json', 'w'))
sys.path.insert(0, R5 + 'build'); import r5_cg
nm = dict(shell='frame', cap='cap', tray='tray', adapter='adapter', tail_pin='tail pin', xiao_retainer='XIAO retainer')
def cg(bm): return r5_cg.cg({nm[k]: (bm['g'][k], *bm['com'][k]) for k in nm})
r3m, r3c = cg(B3)
B34 = {'g': dict(B3['g']), 'com': dict(B3['com'])}; B34['g']['tray'] = B['g']['tray']; B34['com']['tray'] = B['com']['tray']; r34m, r34c = cg(B34)
r5m, r5c = cg(B)
out = dict(printed_g=dict(r3=round(sum(B3['g'].values()), 3), r5=round(sum(v for k, v in B['g'].items()), 3)),
           aircraft=dict(r3=dict(g=round(r3m, 2), cg=[round(v, 3) for v in r3c]), r3_with_r4_tray=dict(g=round(r34m, 2), cg=[round(v, 3) for v in r34c]),
                         r5=dict(g=round(r5m, 2), cg=[round(v, 3) for v in r5c])),
           change_r5_minus_r3=dict(g=round(r5m - r3m, 3), cg=[round(a - b, 3) for a, b in zip(r5c, r3c)]),
           change_fillets_only=dict(g=round(r5m - r34m, 3), cg=[round(a - b, 3) for a, b in zip(r5c, r34c)]))
json.dump(out, open(R5 + 'build/r5_mass_cg.json', 'w'), indent=1); print(json.dumps(B['source'], indent=1)); print(json.dumps(out, indent=1))
