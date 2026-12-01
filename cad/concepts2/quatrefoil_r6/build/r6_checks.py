# Quatrefoil r5: copy of quatrefoil_r3/build/r3_checks.py on the r5 meshes. Not run yet.
# Quatrefoil r3 checks on the exported meshes: sensor fields by ray casting, wall thickness by section, ELRS wire distance, CG. (CAD) and (calc).
import json, math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from r6_layout import *
import r6_cg as r3_cg
F = ROOT + 'cad/concepts2/quatrefoil_r6/quatrefoil_r6_'
PARTS = {'frame': 'frame', 'cap': 'cap', 'tray': 'tray', 'adapter': 'camera_adapter', 'pin': 'tail_pin', 'retainer': 'xiao_retainer', 'block_px': 'block_px', 'block_nx': 'block_nx'}
def load(k): return trimesh.load(F + PARTS[k] + '.stl', force='mesh')

def crop(m, lo, hi):
    c = m.triangles_center; k = np.all((c >= lo) & (c <= hi), axis=1)
    return trimesh.Trimesh(m.vertices, m.faces[k], process=False)

def rect_rays(h, v, nh, nv):
    a = np.tan(np.radians(np.linspace(-h / 2, h / 2, nh))); b = np.tan(np.radians(np.linspace(-v / 2, v / 2, nv)))
    A, B = np.meshgrid(a, b); d = np.c_[np.ones(A.size), A.ravel(), B.ravel()]
    return d / np.linalg.norm(d, axis=1, keepdims=True)

def blocked(mesh, O, D):
    from trimesh.ray.ray_triangle import RayMeshIntersector
    r = RayMeshIntersector(mesh); hit = np.zeros(len(O), bool)
    for i in range(0, len(O), 4000): hit[i:i + 4000] = r.intersects_any(O[i:i + 4000], D[i:i + 4000])
    return hit

def fields(M):
    out = {}
    nose = trimesh.util.concatenate([crop(M[k], (40, -60, -1), (90, 60, 40)) for k in ('frame', 'cap', 'tray')])
    th = np.linspace(0, 2 * np.pi, 12, endpoint=False); disc = np.r_[[[0, 0]], np.c_[3.0 * np.cos(th), 3.0 * np.sin(th)], np.c_[1.5 * np.cos(th), 1.5 * np.sin(th)]]
    D0 = rect_rays(51.0, 81.0, 27, 41)
    for t in (0, 5, 10, 15, 20):
        q = math.radians(t); R = np.array([[math.cos(q), 0, -math.sin(q)], [0, 1, 0], [math.sin(q), 0, math.cos(q)]])
        c = np.array([XCAM + PIVOT, CAM_Y, ZCAM]) + R @ np.array([14.5 - PIVOT + 0.02, 0, 0])
        Oo = np.array([c + R @ np.array([0, a, b]) for a, b in disc]); Dd = D0 @ R.T
        O = np.repeat(Oo, len(Dd), axis=0); D = np.tile(Dd, (len(Oo), 1)); h = blocked(nose, O, D)
        out['camera_tilt_%d' % t] = dict(rays=int(len(O)), blocked=int(h.sum()), pct=round(100 * float(h.mean()), 3))
    ox = TOF_X + 2.5 + 0.02; yy, zz = np.meshgrid(np.linspace(-3.2, 3.2, 7), np.linspace(-1.5, 1.5, 3))
    Oo = np.c_[np.full(yy.size, ox), TOF_Y + yy.ravel(), TOF_Z + zz.ravel()]; Dd = rect_rays(45.0, 45.0, 33, 33)
    O = np.repeat(Oo, len(Dd), axis=0); D = np.tile(Dd, (len(Oo), 1)); h = blocked(nose, O, D)
    out['range_45x45'] = dict(rays=int(len(O)), blocked=int(h.sum()), pct=round(100 * float(h.mean()), 3))
    low = trimesh.util.concatenate([crop(M[k], (FLOW['x0'] - 25, -40, -1), (FLOW['x1'] + 25, 40, 2.5)) for k in ('frame', 'tray')])
    a = np.radians(np.linspace(0, 360, 48, endpoint=False)); rr = np.tan(np.radians(21.0))
    Dd = np.r_[[[0, 0, -1.0]], np.c_[rr * np.cos(a), rr * np.sin(a), -np.ones(48)], np.c_[.5 * rr * np.cos(a), .5 * rr * np.sin(a), -np.ones(48)]]; Dd /= np.linalg.norm(Dd, axis=1, keepdims=True)
    Oo = np.array([[FLOW['lens'] + u, v, FLOW['z0']] for u, v in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))])
    O = np.repeat(Oo, len(Dd), axis=0); D = np.tile(Dd, (len(Oo), 1)); h = blocked(low, O, D)
    out['flow_down_42deg_cone'] = dict(rays=int(len(O)), blocked=int(h.sum()), pct=round(100 * float(h.mean()), 3))
    return out

def thin(m, name, tw=0.75, n=70000):
    """True wall thickness: from surface samples, cast along the inward normal to the facing wall (opposed normals only, so edges do not count)."""
    from trimesh.ray.ray_triangle import RayMeshIntersector
    P_, fi = trimesh.sample.sample_surface(m, min(n, int(m.area / 0.25)), seed=1); N = m.face_normals[fi]; r = RayMeshIntersector(m); rows = []
    O = P_ - N * 1e-3; D = -N; idx, ray, loc = [], [], []
    for i in range(0, len(O), 3000):
        a, b, c_ = r.intersects_id(O[i:i + 3000], D[i:i + 3000], multiple_hits=False, return_locations=True)
        idx.append(a); ray.append(b + i); loc.append(c_)
    idx, ray, loc = np.concatenate(idx), np.concatenate(ray), np.concatenate(loc)
    d = np.linalg.norm(loc - P_[ray], axis=1); op = np.einsum('ij,ij->i', N[ray], m.face_normals[idx]) < -0.85
    k = op & (d < tw) & (d > 0.02); per = m.area / len(P_); pts = P_[ray][k]; th = d[k]
    if not len(pts): return dict(samples=len(P_), thin_mm2=0.0, min=None, regions=[])
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    pairs = cKDTree(pts).sparse_distance_matrix(cKDTree(pts), 1.2, output_type='coo_matrix'); nc, lab = connected_components(pairs, directed=False)
    reg = []
    for c_ in range(nc):
        q = lab == c_; A = float(q.sum() * per)
        if A < 0.6: continue
        bb = pts[q]; reg.append(dict(area_mm2=round(A, 1), min_t=round(float(th[q].min()), 2), median_t=round(float(np.median(th[q])), 2), x=[round(float(bb[:, 0].min()), 1), round(float(bb[:, 0].max()), 1)],
                                     y=[round(float(bb[:, 1].min()), 1), round(float(bb[:, 1].max()), 1)], z=[round(float(bb[:, 2].min()), 1), round(float(bb[:, 2].max()), 1)]))
    return dict(samples=len(P_), thin_mm2=round(float(k.sum() * per), 1), min=round(float(th.min()), 2), regions=sorted(reg, key=lambda v: -v['area_mm2']))

def wire():
    a, b = np.array(WIRE[0]), np.array(WIRE[1]); pts = a + np.linspace(0, 1, 200)[:, None] * (b - a)
    lo = np.array([XD + 33.3 - 32.5, -9.25, ZP0 + 0.5]); hi = np.array([XD + 33.3 + 32.5, 9.25, ZP0 + 9.5])
    lo2 = np.array([XD - 33.3 - 32.5, -9.25, ZP0 + 0.5]); hi2 = np.array([XD - 33.3 + 32.5, 9.25, ZP0 + 9.5])
    d = lambda p, l, h: np.linalg.norm(np.maximum(np.maximum(l - p, p - h), 0.0), axis=1) - WIRE_R
    out = dict(to_packs=round(float(min(d(pts, lo, hi).min(), d(pts, lo2, hi2).min())), 2))
    mc0 = np.array([-11.5, MAI['y0'], MAI['z0']]); mc1 = np.array([11.5, MAI['y1'], MAI['z1']]); out['to_maixcam'] = round(float(d(pts, mc0, mc1).min()), 2)
    q = range_path(); out['range_lead_mm'] = round(sum(math.dist(q[i], q[i + 1]) for i in range(len(q) - 1)), 1)
    return out

if __name__ == '__main__':
    M = {k: load(k) for k in PARTS}
    print({k: dict(tris=len(v.faces), watertight=bool(v.is_watertight), g=round(float(abs(v.volume)) * 1.24e-3, 3)) for k, v in M.items()})
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('all', 'fov'):
        r = fields(M); json.dump(r, open('fov.json', 'w'), indent=1); print(r)
    if what in ('all', 'wall'):
        W = {}
        for k in ('tray', 'block_px', 'block_nx'):
            W[k] = thin(M[k], k); print(k, 'samples', W[k]['samples'], 'under 0.75 mm:', W[k]['thin_mm2'], 'mm2 of', round(float(M[k].area)), 'min', W[k]['min'], 'regions', len(W[k]['regions']), flush=True)
            for q in sorted(W[k]['regions'], key=lambda v: v['min_t'])[:9]: print('   ', q, flush=True)
        json.dump(W, open('walls.json', 'w'), indent=1)
    if what in ('all', 'cg'):
        B = json.load(open('body_mass.json')); n = dict(shell='frame', cap='cap', tray='tray', adapter='adapter', tail_pin='tail pin', xiao_retainer='XIAO retainer', block_px='block +x', block_nx='block -x')
        body = {n[k]: (B['g'][k], *B['com'][k]) for k in B['g']}
        m, c = r3_cg.cg(body); print('mass', round(m, 2), 'g  CG (calc)', [round(v, 2) for v in c], '| wire', wire())
        px = sum(i[1] * i[2] for i in r3_cg.items(body)); print('pack shift to null pitch moment', round(-px / 48.0, 2), 'mm')
