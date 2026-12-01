"""Stage 2: random draws nearer the better stage 1 region (numpy seed 2) plus a diagnosis set. Course t1, draws 301 to 312."""
import json, numpy as np
g = np.random.default_rng(2); laws = {'cur': dict(law='cur', clamp=12, nocap=0)}
def c(law, b):
    return dict(law=law, clamp=12, nocap=0, est=int(g.integers(0, 2)), qp=float(g.choice([3, 5, 8])), tau=float(g.choice([0, .15, .3])), tau_dn=float(g.choice([-1, 0, .1])),
                kp=float(g.choice([7.3, 9, 12, 15])), kd=float(g.choice([9, 12, 15, 18])), lead=float(g.choice([0, .5, 1])), kf=float(g.choice([.7, .85, 1])), bias=float(g.choice(b)))
for i in range(30): laws[f'f{i:02d}'] = c('ffd', [0, .1, .2, .3])
for i in range(10): laws[f'v{i:02d}'] = c('vff', [-.3, -.2, -.1, 0])
B = dict(law='ffd', clamp=12, nocap=0, est=0, qp=5, tau=.15, kp=15, kd=15, lead=0, kf=1)
D = {'d_base': {}, 'd_nofeet': dict(nofeet=1), 'd_oracle': dict(est=9, tau=0), 'd_orc_nf': dict(est=9, tau=0, nofeet=1), 'd_nocap': dict(nocap=1), 'd_nocap20': dict(nocap=1, clamp=20),
     'd_rear': dict(rear=1), 'd_all': dict(est=9, tau=0, nofeet=1, nocap=1, clamp=20, rear=1), 'd_all12': dict(est=9, tau=0, nofeet=1, nocap=1, rear=1)}
for n, q in D.items(): laws[n] = {**B, **q}
json.dump(laws, open('laws_tune2.json', 'w'), indent=0)
open('tune2.csv', 'w').write('\n'.join(f'tune2,t1,{n},301,312,ff' for n in laws) + '\n')
