"""Frozen report laws and jobs. Selection rule (before any test course ran): best J = mean in-band share - 0.5 x share of draws under 2.0 m
on t1, among stage 4 laws (35 deg phase margin and 6 dB at every corner, range noise 0.06 and 0.09 m)."""
import json
T4 = json.load(open('laws_tune4.json'))
st = dict(clamp=12, nocap=0)
def pick(n, **q): return {**{k: v for k, v in T4[n].items() if k not in ('pm', 'gm', 'al')}, **q}
z = dict(est=9, tau=0, tau_dn=-1)
laws = {'cur': dict(law='cur', **st), 'vff0': dict(law='vff', **st), 'ffd0': dict(law='ffd', **st),
  'vffT': pick('v05'), 'ffdT': pick('f02'), 'ffdT16': pick('f02', clamp=16), 'ffdT20': pick('f02', clamp=20),
  'curR': dict(law='cur', rear=1, **st), 'vffTR': pick('v05', rear=1), 'ffdTR': pick('f02', rear=1),
  'ffdTn': pick('f02', nocap=1), 'ffdT20n': pick('f02', clamp=20, nocap=1), 'ffdT20nR': pick('f02', clamp=20, nocap=1, rear=1),
  'orc': pick('f02', **z), 'orcR': pick('f02', rear=1, **z), 'orcRf': pick('f02', rear=1, nofeet=1, **z), 'orcAll': pick('f02', rear=1, nofeet=1, nocap=1, clamp=20, **z),
  'ffdTf': pick('f02', nofeet=1)}
json.dump(laws, open('laws_report.json', 'w'), indent=0)
M = ['cur', 'vff0', 'ffd0', 'vffT', 'ffdT', 'ffdT16', 'ffdT20']; J = []
J += [f'r,{c},{l},1,60,ff' for c in ('a', 'b10', 'b15') for l in M]
J += [f'r,{c},{l},1,40,ff' for c in ('c3', 'd3', 'c5', 'd5') for l in M]
J += [f'r,{c},{l},1,30,ff' for c in ('w15', 'w30', 'w15R', 'w30R') for l in ('cur', 'ffd0', 'vffT', 'ffdT')]
J += [f'r,{c},{l},1,40,ff' for c in ('a', 'b10', 'b15') for l in ('curR', 'vffTR', 'ffdTR')]
J += [f'r,a,{l},1,40,ff' for l in ('orc', 'orcR', 'orcRf', 'orcAll', 'ffdTf', 'ffdTn')]
J += [f'r,{c},{l},1,30,ff' for c in ('b15', 'c3', 'd3', 'c5', 'd5') for l in ('ffdT20n', 'ffdT20nR')]
J += [f'r,a,{l},1,116,mc' for l in ('cur', 'vffT', 'ffdT')]
J += [f'r,{c},{l},1,30,ff' for c in ('wa', 'waR') for l in ('cur', 'vffT', 'ffdT')]
open('report.csv', 'w').write('\n'.join(J) + '\n')
print(len(J), sum(int(j.split(',')[4]) for j in J))
