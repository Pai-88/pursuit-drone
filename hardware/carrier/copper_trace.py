"""PURSUIT-1 carrier board: traces the raw copper polygons from copper_dump.py and fails on any short or open.

Only the four 5 V nets joined by the F3, F4 and F5 bridges may share copper. Exit 0 only on no shorts and no opens.
"""
import json, sys, collections
from shapely.geometry import Polygon
from shapely.strtree import STRtree
items = json.load(open(sys.argv[1])); par = list(range(len(items)))
def fnd(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for lay in 'FB':
    G, I = [], []
    for i, it in enumerate(items):
        for o, h in it['g'].get(lay, []):
            if len(o) < 3: continue
            p = Polygon(o, [x for x in h if len(x) > 2]).buffer(0)
            if not p.is_empty: G.append(p); I.append(i)
    T = STRtree(G)
    a, c = T.query(G, predicate='intersects')
    for x, y in zip(a, c):
        if x < y: par[fnd(I[x])] = fnd(I[y])
comp = collections.defaultdict(list)
for i in range(len(items)): comp[fnd(i)].append(i)
ok = {'/5V_IN', '/5V_F3', '/5V_F4', '/5V_FLOW', '5V_IN', '5V_F3', '5V_F4', '5V_FLOW'}
bad = 0; netcomp = collections.defaultdict(set); floating = 0
for r, m in comp.items():
    nets = {items[i]['net'] for i in m if items[i]['net'] and not items[i]['net'].startswith('unconnected-')}
    pads = [i for i in m if items[i]['k'] == 'pad']
    if len(nets) > 1 and not nets <= ok:
        bad += 1; print('SHORT:', sorted(nets), [items[i].get('ref') for i in pads][:8])
    if len(nets) > 1: print('tied group:', sorted(nets))
    for n in nets:
        if any(items[i]['net'] == n for i in pads): netcomp[n].add(r)
    if not pads and items[m[0]]['k'] != 'fpcopper': floating += 1
opens = {n: len(v) for n, v in netcomp.items() if len(v) > 1 and n not in ok}
print('components', len(comp), 'nets with pads', len(netcomp), 'shorts', bad, 'opens', opens, 'padless copper islands', floating)
print('RESULT:', 'PASS' if not bad and not opens else 'FAIL')
sys.exit(0 if not bad and not opens else 1)
