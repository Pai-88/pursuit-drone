# Modal FE of the stand, CalculiX 2.23 and gmsh from the FreeCAD bundle. Work files go to the folder given as argv[1].
# python3 modal.py <work> C|A fixed|free [E_MPa]
# Assumed: solid isotropic PLA E 3000 MPa, nu 0.35, 1.24 g/cm3 (as sim/fe/fe_common.py); every joint bonded; motor and prop a
# rigid-ish block (E 70 GPa) of 3.95 g on the whole pod face; Matrix, capacitor and lead stubs a block of 11.6 g on the four posts;
# coins a bonded block in the cup. Infill, screws, real joints and the scale's own spring are not in the model.
import sys, os, subprocess, re, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.dont_write_bytecode = True
from params import *
W, CP, BC = sys.argv[1], sys.argv[2], sys.argv[3]; E = float(sys.argv[4]) if len(sys.argv) > 4 else 3000.0
H = os.path.dirname(os.path.abspath(__file__)); B = '/Applications/FreeCAD.app/Contents/Resources/bin/'
tag = f'{CP}_{BC}_{int(E)}'; os.makedirs(W, exist_ok=True)
zt = ZY + ARM_T; mh = 9.2; cz0, cz1 = FOOT_T, FOOT_T + COINS * COIN_T
geo = f'''SetFactory("OpenCASCADE");
a() = ShapeFromFile("{H}/_fe_stand.brep"); b() = ShapeFromFile("{H}/_fe_yoke.brep"); c() = ShapeFromFile("{H}/_fe_coupon_{CP}.brep");
m = newv; Cylinder(m) = {{0,0,{zt - POD_T}, 0,0,-{mh}, 6.0}};
k = newv; Cylinder(k) = {{0,0,{cz0}, 0,0,{cz1 - cz0}, {CUP_ID / 2}}};
p = newv; Box(p) = {{{R_MATRIX - AIO / 2},{-AIO / 2},{ZY + 3},{AIO},{AIO},5.5}};
Rotate {{{{0,0,1}},{{{R_MATRIX},0,0}},{math.pi / 4}}} {{ Volume{{p}}; }}
Rotate {{{{0,0,1}},{{0,0,0}},{math.radians(MX_AZ)}}} {{ Volume{{p}}; }}
BooleanFragments{{ Volume{{a(),b(),c()}}; Delete; }}{{ Volume{{m,k,p}}; Delete; }}
Coherence;
Mesh.MeshSizeMin = 0.9; Mesh.MeshSizeMax = 4.0; Mesh.MeshSizeFromCurvature = 8; Mesh.ElementOrder = 2; Mesh.HighOrderOptimize = 0; Mesh.Algorithm3D = 10; Mesh.SecondOrderLinear = 1;
mm() = Volume In BoundingBox {{-6.2,-6.2,{zt - POD_T - mh - .1},6.2,6.2,{zt - POD_T + .1}}};
kk() = Volume In BoundingBox {{-14,-14,{cz0 - .1},14,14,{cz1 + .1}}};
pp() = Volume In BoundingBox {{-200,-200,{ZY + 2.9},200,200,{ZY + 8.7}}};
all() = Volume{{:}}; rest() = all(); rest() -= mm(); rest() -= kk(); rest() -= pp();
Physical Volume("MOT") = {{mm()}}; Physical Volume("COIN") = {{kk()}}; Physical Volume("BRD") = {{pp()}}; Physical Volume("PLA") = {{rest()}};
ff() = Surface In BoundingBox {{-40,-40,-0.1,40,40,0.1}}; Physical Surface("FOOT") = {{ff()}};
'''
g = os.path.join(W, CP + '.geo'); inp = os.path.join(W, CP + '.inp')
if not os.path.exists(inp):
    open(g, 'w').write(geo); subprocess.run([B + 'gmsh', g, '-3', '-nt', '4', '-format', 'inp', '-o', inp, '-save_all', '0'] if False else [B + 'gmsh', g, '-3', '-nt', '4', '-format', 'inp', '-o', inp], stdout=open(g + '.log', 'w'), stderr=subprocess.STDOUT)
t = open(inp).read()
blocks = re.split(r'(?=^\*)', t, flags=re.M); out = []; foot = set(); nvol = 0
for b in blocks:
    h = b.split('\n', 1)[0]
    if h.upper().startswith('*ELEMENT'):
        body = b.split('\n', 1)[1]
        if 'C3D10' in h: out.append(b); nvol += body.count('\n')
        else:
            foot_b = True; s2 = out  # surface and line elements dropped
    elif h.upper().startswith(('*NODE', '*ELSET')) and 'NSET' not in h.upper().split(',')[0]: out.append(b) if h.upper().startswith('*NODE') or any(x in h for x in ('MOT', 'COIN', 'BRD', 'PLA')) else None
    elif h.startswith('*HEADING') or h.startswith('**'): pass
nodes = {}
for ln in re.search(r'\*NODE.*?\n(.*?)(?=^\*)', t, re.S | re.M).group(1).splitlines():
    q = ln.split(',')
    if len(q) >= 4: nodes[int(q[0])] = tuple(map(float, q[1:4]))
foot = [n for n, x in nodes.items() if abs(x[2]) < 1e-4]
vm = math.pi * 36 * mh; vk = math.pi * (CUP_ID / 2) ** 2 * (cz1 - cz0); vp = AIO ** 2 * 5.5
mat = [('PLA', E, 0.35, RHO * 1e-9), ('MOT', 70e3, 0.3, (M_MOTOR + M_PROP) * 1e-6 / vm), ('COIN', 5e3, 0.3, COINS * COIN_G * 1e-6 / vk), ('BRD', 20e3, 0.3, 11.6e-6 / vp)]
deck = ''.join(out)
for n, e, nu, r in mat: deck += f'*MATERIAL, NAME=M{n}\n*ELASTIC\n{e},{nu}\n*DENSITY\n{r:.6e}\n*SOLID SECTION, ELSET={n}, MATERIAL=M{n}\n'
if BC == 'fixed': deck += '*NSET, NSET=FT\n' + '\n'.join(f'{n},' for n in foot) + '\n*BOUNDARY\nFT,1,3\n'
deck += '*STEP\n*FREQUENCY\n%d\n*NODE FILE\nU\n*END STEP\n' % (24 if BC == 'fixed' else 30)
open(os.path.join(W, tag + '.inp'), 'w').write(deck)
env = dict(os.environ, OMP_NUM_THREADS='4', CCX_NPROC_EQUATION_SOLVER='4')
subprocess.run([B + 'ccx', '-i', tag], cwd=W, env=env, stdout=open(os.path.join(W, tag + '.log'), 'w'), stderr=subprocess.STDOUT)
fr = []
d = open(os.path.join(W, tag + '.dat')).read()
for m in re.finditer(r'^\s+(\d+)\s+([-\d.E+]+)\s+([-\d.E+]+)\s+([-\d.E+]+)\s+[-\d.E+]+\s*$', d, re.M):
    fr.append(round(float(m.group(4)), 1))
    if len(fr) >= 30: break
print(tag, 'nodes', len(nodes), 'elements', nvol, fr)
