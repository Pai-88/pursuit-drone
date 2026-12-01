"""Stage 3: the last tuning stage (numpy seed 3). Course t1, draws 301 to 312."""
import json, numpy as np
g = np.random.default_rng(3); laws = {}
def c(law, b):
    return dict(law=law, clamp=12, nocap=0, est=int(g.integers(0, 2)), qp=float(g.choice([3, 5])), tau=float(g.choice([0, .15, .25])), tau_dn=float(g.choice([-1, .05])),
                kp=float(g.choice([12, 15, 20, 25])), kd=float(g.choice([12, 15, 20])), lead=0.0, kf=float(g.choice([.4, .6, .8, 1])), bias=float(g.choice(b)))
for i in range(28): laws[f'f{i:02d}'] = c('ffd', [-.1, 0, .1, .2])
for i in range(16): laws[f'v{i:02d}'] = c('vff', [-.3, -.2, -.1, 0])
json.dump(laws, open('laws_tune3.json', 'w'), indent=0)
open('tune3.csv', 'w').write('\n'.join(f'tune3,t1,{n},301,312,ff' for n in laws) + '\n')
