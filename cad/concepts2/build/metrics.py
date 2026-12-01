# Measures on the exported meshes, reported the way CONCEPTS.md reports them. (CAD)
import sys, math, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
S = 114.0 / 2 / math.sqrt(2); MOTORS = [(S, S), (-S, S), (-S, -S), (S, -S)]
RP, ZPROP, ZTOP = 25.4, 11.6, 15.1
ROOT = '/Users/paing/Documents/pursuit_drone/cad/concepts2/'
def load(n, s): return trimesh.load(ROOT + n + '/' + n + s + '.stl')
def plan(tris):
    polys = [Polygon(t[:, :2]) for t in tris]
    return unary_union([p.buffer(0.002) for p in polys if p.area > 1e-5])
def metrics(n):
    m = load(n, '_cfd'); out = {'watertight': bool(m.is_watertight), 'volume_mm3': round(float(m.volume))}
    v = m.vertices[m.faces]; zmin, zmax = m.bounds[0, 2], m.bounds[1, 2]
    out['height_mm'] = round(float(zmax - zmin), 2); out['length_mm'] = round(float(m.extents[0]), 1); out['width_mm'] = round(float(m.extents[1]), 1)
    block, over = [], []
    for c in MOTORS:
        r = np.hypot(v[:, :, 0] - c[0], v[:, :, 1] - c[1]); disc = Point(c).buffer(RP, 128)
        low = v[(r.min(axis=1) < RP) & (v[:, :, 2].min(axis=1) < ZPROP - 0.05) & (np.ptp(v[:, :, 2], axis=1) < 40)]
        low = low[np.abs(np.cross(low[:, 1, :2] - low[:, 0, :2], low[:, 2, :2] - low[:, 0, :2])) > 1e-5]
        block.append(plan(low).intersection(disc).area)
        hi = v[(r.min(axis=1) < RP) & (v[:, :, 2].max(axis=1) > ZPROP + 0.6)]
        hi = hi[np.abs(np.cross(hi[:, 1, :2] - hi[:, 0, :2], hi[:, 2, :2] - hi[:, 0, :2])) > 1e-5]
        over.append(plan(hi).intersection(disc).area if len(hi) else 0.0)
    out['blockage_mm2'] = round(float(np.mean(block)), 1); out['blockage_pct'] = round(100 * float(np.mean(block)) / (math.pi * RP ** 2), 1); out['solid_over_rotor_mm2'] = round(float(max(over)), 2)
    up = v[v[:, :, 2].max(axis=1) > ZTOP + 0.6]; up = up[np.abs(np.cross(up[:, 1, :2] - up[:, 0, :2], up[:, 2, :2] - up[:, 0, :2])) > 1e-5]
    bump = plan(up); near = []
    for c in MOTORS:
        for k in range(720):
            t = 2 * math.pi * k / 720; near.append(bump.distance(Point(c[0] + 29.55 * math.cos(t), c[1] + 29.55 * math.sin(t))) < 4.0)
    out['lip_within_4mm_pct'] = round(100 * float(np.mean(near)), 1)
    for s, key in (('_frame', 'frame'), ('_canopy', 'cap'), ('_tray', 'tray')):
        p = load(n, s); nz = p.face_normals[:, 2]; a = p.area_faces; z = p.triangles_center[:, 2]
        out[key + '_g_mesh'] = round(float(p.volume) * 1.24e-3, 2); out[key + '_watertight'] = bool(p.is_watertight)
        out[key + '_overhang55_mm2'] = round(float(a[(nz < -math.cos(math.radians(55))) & (z > p.bounds[0, 2] + 0.25)].sum()))
    return out
if __name__ == '__main__':
    for n in sys.argv[1:]:
        print(n, metrics(n))
