"""Jobs and laws of the front range study (RANGE_DESIGN.md). Usage: mk_range.py 1..4"""
import json, sys, numpy as np
RL = json.load(open('laws_report.json'))
GS = (1.7, 3, 4, 6, 8); PR = ((2.0, 12), (3.0, 16), (3.5, 20)); TS = (0.35, 0.25)
def cell(G, a, cl, T): return f'G{G:g}_a{a:g}_T{T:g}'.replace('.', 'p')
CELLS = {cell(G, a, cl, T): (G, a, cl, T) for G in GS for a, cl in PR for T in TS}
def law(c, base, rear, sp=None):
    G, a, cl, T = CELLS[c]; L = dict(RL[base]); L.update(clamp=cl, nocap=0, rear=rear, sa=a, sT=T, G=0 if G == 1.7 else G)
    if sp: L['sp'] = sp
    return L
def add(laws, jobs, stem, c, base, rear, course, k0, k1, sp=None):
    n = f"{c}_{base}_R{rear}" + (f"_s{sp:g}".replace('.', 'p') if sp else ''); laws[n] = law(c, base, rear, sp); jobs.append(f'{stem},{course},{n},{k0},{k1},ff')
S1C = (('b15', None), ('c3', 3.0), ('c5', 5.0)); REST = (('a', None), ('b10', None), ('c3', 2.8), ('c5', 4.0), ('d3', 2.8), ('d3', 3.0), ('d5', 4.0), ('d5', 5.0))
NOW = cell(1.7, 2.0, 12, .35)
def held(d): return np.isfinite(d['rmin_air']) and d['rmax'] <= d['sp'] + 3.0 and d['rmin'] >= 2.0 and not d['land'] and d['touch'] == 0 and d['lost'] < 0.02
def best(n=6):
    from agg import load
    R = load('rs1'); sc = {}
    for (s, c, l, k, q), d in R.items():
        cc = l.split('_vffT')[0]; ok = (d['pass'] if c == 'b15' else held(d)) and True
        if np.isfinite(d['rmin_air']): sc.setdefault(cc, {}).setdefault(c, []).append((ok, d['rmax']))
    r = sorted(((-np.mean([np.mean([x[0] for x in v]) for v in z.values()]), np.mean([np.median([x[1] for x in v]) for v in z.values()]), cc) for cc, z in sc.items()))
    return r
if __name__ == '__main__':
    st = int(sys.argv[1]); laws, jobs = {}, []; stem = f'rs{st}'
    if st == 1:
        for (co, sp) in S1C:
            for c in CELLS: add(laws, jobs, stem, c, 'vffT', 1, co, 1, 20, sp)
    else:
        B = [c for _, _, c in best()][:6]; print('best', B)
    if st == 2:
        for c in (NOW, 'G4_a3_T0p35', 'G6_a3p5_T0p35'):
            for base, rear in (('cur', 1), ('vffT', 0), ('cur', 0)):
                for co, sp in S1C: add(laws, jobs, stem, c, base, rear, co, 1, 20, sp)
    if st == 3:
        for c in [NOW] + [b for b in B if b != NOW][:4]:
            for co, sp in REST: add(laws, jobs, stem, c, 'vffT', 1, co, 1, 20, sp)
    if st == 4:
        for c in B:
            for co, sp in S1C + (('a', None), ('d3', 3.0), ('d5', 5.0)): add(laws, jobs, stem, c, 'vffT', 1, co, 21, 40, sp)
    if st in (5, 6):
        for c in (NOW, 'G4_a3_T0p35', 'G4_a3p5_T0p35', 'G6_a3p5_T0p35')[0 if st == 5 else 3:]:
            for co, sp in S1C + (('d5', 5.0),): add(laws, jobs, stem, c, 'vffT', 1, co, 1, 20, sp)
        for L in laws.values(): L.update(nofeet=1, posture=100.0)
        if st == 6:
            for L in laws.values(): L.update(est=9, tau=0.0, tau_dn=-1.0)
    if st == 7:
        for c in ('G3_a2_T0p35', 'G3_a3_T0p35', 'G3_a3p5_T0p35', 'G4_a2_T0p35', 'G4_a3_T0p35', 'G4_a3p5_T0p35', 'G6_a3p5_T0p35'):
            for co in ('c3', 'd3'): add(laws, jobs, stem, c, 'vffT', 1, co, 1, 20, 3.0)
        for c in ('G4_a3_T0p35', 'G4_a3p5_T0p35'):
            for co, sp in (('c3', 3.0), ('c5', 5.0)): add(laws, jobs, stem, c, 'vffT', 0, co, 1, 20, sp)
        for L in laws.values(): L.update(nofeet=1, posture=100.0)
    if st in (8, 9):
        for co, sp in (('b15', None), ('c3', 3.0)): add(laws, jobs, stem, 'G4_a3_T0p35', 'vffT', 1, co, 1, 20, sp)
        for L in laws.values(): L.update(**({'nofeet': 1} if st == 8 else {'posture': 100.0}))
    json.dump(laws, open(f'laws_{stem}.json', 'w'), indent=0); open(f'{stem}.csv', 'w').write('\n'.join(jobs) + '\n')
    print(len(jobs), 'jobs')
