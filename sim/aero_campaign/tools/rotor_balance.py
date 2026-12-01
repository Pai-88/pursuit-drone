"""Six-component balance of rotorDisk vehicle cases: rotor force fields integrated over the cells, plus airframe forces.

    python3 rotor_balance.py CASE [CASE ...]

Reads solver output only: rN:rotorForce (stock rotorDisk output, kinematic force per volume), V and C (stock
writeCellVolumes, writeCellCentres at the same time), postProcessing/F_body (stock forces, moments about case.json cofr).
Airframe force: mean of the last 300 iterations. Rotor field: the written time. Moments moved to the CG below.
World axes for a nose-down pitch theta (body x forward, z up): forward = Fx cos + Fz sin, up = Fz cos - Fx sin.
"""
import json, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_rd as p

CG = np.array([0.714e-3, 0.664e-3, 11.411e-3])
RHO, W, G = 1.2, 300, 9.80665
MASS = 0.12842


def field(path, comp):
    b = open(path, "rb").read()
    m = re.search(rb"internalField\s+nonuniform List<(?:scalar|vector)>\s*\n(\d+)\s*\n?\(", b)
    n = int(m.group(1))
    a = np.frombuffer(b, "<f8", n * comp, m.end())
    return a.reshape(n, comp) if comp > 1 else a


def balance(case):
    cj = json.load(open(f"{case}/case.json"))
    t = max((d for d in os.listdir(case) if d.isdigit() and d != "0"), key=int)
    V, C = field(f"{case}/{t}/V", 1), field(f"{case}/{t}/C", 3)
    L = p.lifts(case); n = len(L)
    R = []
    for k in range(1, 5):
        f = field(f"{case}/{t}/r{k}:rotorForce", 3)
        i = np.flatnonzero(np.any(f != 0, 1))
        dF = f[i] * V[i, None] * RHO
        F = dF.sum(0); s = math.copysign(1, F[2]); dF *= s
        R.append((dF.sum(0), np.cross(C[i] - CG, dF).sum(0), s))
    fb, mb = p.force(case, "F_body"), p.moment(case, "F_body")
    ks = [k for k in sorted(fb) if n - W < k <= n]
    FB = np.array([fb[k][1:4] for k in ks]); MB = np.array([mb[k][1:4] for k in ks])
    MB = MB + np.cross(np.array(cj["cofr"]) - CG, FB)
    FR, MR = sum(r[0] for r in R), sum(r[1] for r in R)
    F, M = FR + FB.mean(0), MR + MB.mean(0)
    th = math.radians(cj["flow"].get("theta_deg", 0) if isinstance(cj.get("flow"), dict) else 0)
    return dict(case=os.path.basename(case), t=t, theta=math.degrees(th), FR=FR, MR=MR, FB=FB.mean(0), MB=MB.mean(0), F=F, M=M,
                lift_log=np.array(L[-1]), lift_int=np.array([r[0][2] for r in R]), sgn=[r[2] for r in R],
                fwd=F[0] * math.cos(th) + F[2] * math.sin(th), up=F[2] * math.cos(th) - F[0] * math.sin(th),
                fbx=(FB[: len(FB) // 2, 0].mean(), FB[len(FB) // 2 :, 0].mean()),
                mby=(MB[: len(MB) // 2, 1].mean(), MB[len(MB) // 2 :, 1].mean()),
                P=[p.loads(case, f"r{k}")[-1][2] for k in range(1, 5)], lw=np.array(L[-W:]).mean(0))


if __name__ == "__main__":
    print(f"weight {MASS * G:.4f} N")
    for c in sys.argv[1:]:
        r = balance(os.path.abspath(c))
        np.set_printoptions(precision=5, suppress=True)
        print(f"{r['case']} t={r['t']} nose down {r['theta']:.0f} deg\n  rotor lift log {r['lift_log']} integrated {r['lift_int']} sign {r['sgn']}")
        print(f"  rotors F {r['FR']} M {r['MR']}\n  airframe F {r['FB']} M {r['MB']}\n  total F {r['F']} M about CG {r['M']}")
        print(f"  world forward {r['fwd']:+.4f} up {r['up']:.4f}; airframe Fx halves {r['fbx'][0]:+.4f} {r['fbx'][1]:+.4f}; My halves {r['mby'][0]:+.5f} {r['mby'][1]:+.5f}; power {sum(r['P']):.2f} W")
