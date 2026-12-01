import json
RL = json.load(open('laws_report.json')); laws, jobs = {}, []
def L(base, st): return {**RL[base], 'rear': 0 if st == 'N' else 1, 'rmode': 1 if st == 'R' else 0}
for base in ('cur', 'vffT'):
    for st in 'NIR': laws[f'{base}_{st}'] = L(base, st)
C1 = ['a', 'b10', 'b15'] + [f'{w}_{r}' for w in ('w15', 'w30') for r in 'EAB'] + [f'q_{r}' for r in 'EAB']
jobs = [f'rear,{c},{l},401,440,ff2' for c in C1 for l in laws] + [f'rear,z,cur_{s},401,440,ff2' for s in 'NIR']
json.dump(laws, open('laws_rear.json', 'w'), indent=0); open('rear.csv', 'w').write('\n'.join(jobs) + '\n')
old = {'old_I': {**L('vffT', 'I'), 'rear_need': 1.0}, 'old_N': {**L('vffT', 'N'), 'rear_need': 1.0}}
json.dump(old, open('laws_rearold.json', 'w'), indent=0); open('rearold.csv', 'w').write('\n'.join(f'rearold,{c},{l},401,440,ff2' for c in ('a', 'b10') for l in old) + '\n')
# the draws lost to the latency rule: the same draws with latency put at 140 ms
A = {f'{b}_140': {**RL[b], 'lat': 0.140} for b in ('cur', 'vff0', 'ffd0', 'vffT', 'ffdT', 'ffdT16', 'ffdT20', 'vffTR', 'ffdTR', 'curR')}
for k in A: A[k].setdefault('rear', 0)
json.dump(A, open('laws_lat140.json', 'w'), indent=0)
open('lat140.csv', 'w').write('\n'.join(f'lat140,{c},{l},{k},{k},ff' for c in ('a', 'b10', 'b15') for l in A for k in (1, 7, 10, 17, 31, 45, 48, 51) if k <= 40 or not l.startswith(('vffTR', 'ffdTR', 'curR'))) + '\n')
print(len(jobs))
