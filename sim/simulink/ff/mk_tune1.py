"""Stage 1 candidates: random draws of the law parameters (numpy seed 1), tuning course t1, tuning draws 301 to 308."""
import json, numpy as np
g = np.random.default_rng(1); laws = {'cur': dict(law='cur', clamp=12, nocap=0)}
def c(law):
    return dict(law=law, clamp=12, nocap=0, est=int(g.integers(0, 2)), qp=float(g.choice([2, 3, 5, 8])), tau=float(g.choice([0, .15, .3, .6])),
                kp=float(g.choice([5, 7.3, 9, 12, 15])), kd=float(g.choice([6.5, 9, 12, 15])), lead=float(g.choice([0, .5, 1])), kf=float(g.choice([.8, 1, 1.2])))
for i in range(36): laws[f'f{i:02d}'] = c('ffd')
for i in range(16): laws[f'v{i:02d}'] = c('vff')
json.dump(laws, open('laws_tune1.json', 'w'), indent=0)
open('tune1.csv', 'w').write('\n'.join(f'tune1,t1,{n},301,308,ff' for n in laws) + '\n')
