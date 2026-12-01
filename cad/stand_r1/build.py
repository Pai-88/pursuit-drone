# freecadcmd build.py : stand, yoke, coupons A and C, shield foot, assembly. STEP, STL, checks.json beside this file.
import sys, os, math, json
HERE = '/Users/paing/Documents/pursuit_drone/cad/stand_r1/'
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from params import *
import FreeCAD as App, Part, MeshPart, Mesh
from FreeCAD import Vector as V, Rotation, Placement
ROOT = '/Users/paing/Documents/pursuit_drone/'
FRAME = ROOT + 'cad/concepts2/quatrefoil_r5/quatrefoil_r5_frame.step'
def cyl(r, z0, z1, x=0, y=0): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))
def tube(r1, r0, z0, z1): return cyl(r1, z0, z1).cut(cyl(r0, z0 - 1, z1 + 1))
def rot(s, a):
    q = s.copy(); q.rotate(V(0, 0, 0), V(0, 0, 1), a); return q
def pol(r, a): return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
def hexp(af, z0, z1, x, y):
    R = af / math.sqrt(3); p = [V(x + R * math.cos(math.radians(60 * k)), y + R * math.sin(math.radians(60 * k)), z0) for k in range(7)]
    return Part.Face(Part.makePolygon(p)).extrude(V(0, 0, z1 - z0))
rep = {}
def one(q):
    assert len(q.Solids) == 1, len(q.Solids)
    return q.Solids[0]

# ---------------------------------------------------------------- stand: foot, coin cup, three fins, printed upright
foot = cyl(FOOT_R, 0, FOOT_T); cup = cyl(CUP_ID / 2 + CUP_WALL, 0, CUP_TOP)
fin2 = Part.Face(Part.makePolygon([V(r, -FIN_T / 2, z) for r, z in FIN] + [V(FIN[0][0], -FIN_T / 2, FIN[0][1])])).extrude(V(0, FIN_T, 0))
ZT = ZY - YK_T
for r in R_YS:                                               # screw bosses: 12 tall, 45 deg cone below
    fin2 = fin2.fuse(cyl(BOSS_R, ZT - 14, ZT, r, 0)).fuse(Part.makeCone(0.5, BOSS_R, 4.0, V(r, 0, ZT - 18)))
s = foot.fuse([cup] + [rot(fin2, a) for a in FIN_AZ])
cuts = [cyl(CUP_ID / 2, FOOT_T, ZY)]
for a in FIN_AZ:
    for r in R_YS: cuts.append(cyl(M3_PILOT / 2, ZT - 13, ZT + 1, *pol(r, a)))
    h = Part.makeCylinder(2.0, 30, V(TETHER_R, -15, TETHER_Z), V(0, 1, 0)); cuts.append(rot(h, a))   # tether hole, one per fin
stand = one(s.cut(cuts).removeSplitter())

# ---------------------------------------------------------------- yoke: ring, three lugs, Matrix deck. Printed flat, top up
yk = tube(YK_R1, YK_R0, ZT, ZY)
for a in FIN_AZ:
    lug = Part.makeBox(R_YS[1] + 5 - 50, 12, YK_T, V(50, -6, ZT)); yk = yk.fuse(rot(lug, a))
    yk = yk.fuse(rot(cyl(6.5, ZT, ZY, R_ARM, 0), a))
r0, r1 = R_MATRIX - 18.03 - 3.2, TIE_R + 4.0
deck = Part.makeBox(r1 - r0, 12, YK_T, V(r0, -6, ZT))
cross = Part.makeBox(10, 2 * 18.03 + 7, YK_T, V(R_MATRIX - 5, -18.03 - 3.5, ZT))
yk = yk.fuse([rot(deck, MX_AZ), rot(cross, MX_AZ)])
posts = []
for k in range(4):
    dx, dy = pol(PITCH / math.sqrt(2), 90 * k)
    posts.append((R_MATRIX + dx, dy)); yk = yk.fuse(rot(cyl(2.25, ZT, ZY + 3.0, R_MATRIX + dx, dy), MX_AZ))     # 4.5 dia, 3.0 tall posts (F standoff_d, standoff_h)
cuts = []
for a in FIN_AZ:
    for r in R_YS: cuts.append(cyl(M3_CLR / 2, ZT - 1, ZY + 1, *pol(r, a)))
    x, y = pol(R_ARM, a); cuts += [cyl(M3_CLR / 2, ZT - 1, ZY + 1, x, y), hexp(M3_NUT_AF, ZT - 1, ZT + M3_NUT_T, x, y)]
for dx, dy in posts: cuts.append(rot(cyl(0.6, ZT + 1.0, ZY + 4, dx, dy), MX_AZ))           # 1.2 pilot (F pilot_d)
for dy in (-3.4, 3.4): cuts.append(rot(Part.makeBox(1.8, 3.2, 30, V(TIE_R - 0.9, dy - 1.6, ZT - 5)), MX_AZ))   # cable tie slots
yoke = one(yk.cut(cuts).removeSplitter())

# ---------------------------------------------------------------- coupons, flight orientation: z 0 on the bed, lip up
f = Part.Shape(); f.read(FRAME)
f.translate(V(SM, SM, 0))                                   # motor 1 (rear right) axis to the origin
# below z 12.6 the duct wall only; 12.6 to 13.6 the flare to r 28.40 (drops the body wall at 28.45 and out); above, the lip to its outer r 28.75
lo = f.common(cyl(27.16, -0.5, 12.6)); fl = f.common(cyl(28.40, 12.6, 13.6)); li = f.common(cyl(28.75, 13.6, 15.2))
C0 = lo.fuse([fl, li])
C0s = max(C0.Solids, key=lambda q: q.Volume); rep['coupon_C_cut_solids'] = [round(q.Volume, 2) for q in C0.Solids]
A0 = f.common(cyl(RI + 0.35, -0.5, 6.0)); A0 = A0.cut(tube(RI + 5, RI, -1, 7)); A0s = max(A0.Solids, key=lambda q: q.Volume)   # pod, spokes, pins; wall removed
rep['coupon_A_cut_solids'] = [round(q.Volume, 2) for q in A0.Solids]
def arms(r_in):
    out = []
    for i, a in enumerate(SPOKE_AZ):
        b = Part.makeBox(R_ARM - r_in, ARM_W, ARM_T, V(r_in, -ARM_W / 2, 0)).fuse(cyl(5.5, 0, ARM_T, R_ARM, 0))
        out.append(rot(b.cut(cyl(M3_CLR / 2, -1, ARM_T + 1, R_ARM, 0)), a))
    return out
C = C0s.fuse(arms(RI + WT - 0.25)); 
A = A0s.fuse(arms(RI - 0.6))
# A: the arm overlaps the last 0.6 of each spoke (r 25.65 to 26.25), outside the 25.4 tip circle
for n, q in (('C', C), ('A', A)):
    rep['coupon_%s_solids' % n] = len(q.Solids); rep['coupon_%s_valid' % n] = q.isValid()
C = max(C.Solids, key=lambda q: q.Volume); A = max(A.Solids, key=lambda q: q.Volume)
rep['tip_gap_calc_mm'] = round(RI - RP, 3)
# throat check on the cut solid: nothing inside RI above the spokes and below the lip
rep['C_material_inside_RI_z5p5_to_12p6_mm3'] = round(C.common(cyl(RI - 0.02, 5.5, 12.5)).Volume, 4)
gaps = []
for k in range(72):
    c, sn = math.cos(math.radians(5 * k)), math.sin(math.radians(5 * k)); e = Part.makeLine(V(20 * c, 20 * sn, ZPROP), V(34 * c, 34 * sn, ZPROP))
    q = C.common(e); gaps.append(min(math.hypot(v.X, v.Y) for v in q.Vertexes) - RP if q.Vertexes else None)
rep['C_tip_gap_at_blade_plane_min_max_mm'] = [round(min(g for g in gaps if g is not None), 3), round(max(g for g in gaps if g is not None), 3), sum(g is None for g in gaps)]
duct = C0s.cut(cyl(RI - 0.01, -1, 20)); rep['duct_only_g'] = round(duct.Volume * RHO / 1000, 3)

# ---------------------------------------------------------------- shield foot: two off, hold a 3 mm panel upright on the bench (not weighed)
# base reaches 30 mm toward the scale and 80 mm away from it; slot runs the full 24 mm depth, open at both ends (review finding 1)
sh = Part.makeBox(110, 24, 6, V(-30, -12, 0)).fuse(Part.makeBox(26, 24, 26, V(-13, -12, 0)))
shield = one(sh.cut(Part.makeBox(SHIELD_T, 26, 40, V(-SHIELD_T / 2, -13, 6))).removeSplitter())
rep['shield_foot_slot_open_ends_mm3'] = round(shield.common(Part.makeBox(SHIELD_T - 0.1, 24, 19.9, V(-SHIELD_T / 2 + 0.05, -12, 6.05))).Volume, 4)

# ---------------------------------------------------------------- assembly (stand frame), coupon upside down
def hang(q):
    p = q.copy(); p.rotate(V(0, 0, 0), V(1, 0, 0), 180); p.translate(V(0, 0, ZY + ARM_T)); return p
Ch, Ah = hang(C), hang(A)
bell = hang(cyl(BELL_R, POD_T, BELL_Z1)); prop = hang(cyl(RP, ZPROP - 1.5, ZPROP + 1.5))
board = rot(Part.makeBox(AIO, AIO, 5.5, V(-AIO / 2, -AIO / 2, 0)), 45); board.translate(V(R_MATRIX, 0, ZY + 3.0)); board = rot(board, MX_AZ)
zp = ZY + ARM_T - ZPROP
def iv(a, b): return round(a.common(b).Volume, 3)
rep.update({'prop_plane_above_pan_mm': zp, 'prop_plane_above_pan_D': round(zp / D, 2), 'prop_plane_above_coin_cup_mm': zp - CUP_TOP, 'prop_plane_above_cup_D': round((zp - CUP_TOP) / D, 2),
  'fin_inner_edge_r_mm_at_prop_plane': 52.0, 'fin_inner_edge_over_R': round(52 / RP, 2), 'yoke_inner_r_over_R': round(YK_R0 / RP, 2),
  'matrix_corner_r_mm': round(R_MATRIX - AIO / math.sqrt(2), 2), 'deck_inner_r_mm': round(r0, 2),
  'overlap_mm3': {'stand_yoke': iv(stand, yoke), 'yoke_C': iv(yoke, Ch), 'yoke_A': iv(yoke, Ah), 'board_C': iv(board, Ch), 'board_A': iv(board, Ah), 'board_yoke': iv(board, yoke), 'bell_C': iv(bell, Ch), 'prop_C': iv(prop, Ch), 'prop_A': iv(prop, Ah), 'prop_stand_yoke': iv(prop, stand.fuse(yoke))},
  'board_to_duct_lip_mm': round(board.distToShape(Ch)[0], 2), 'board_to_A_mm': round(board.distToShape(Ah)[0], 2), 'prop_to_anything_but_coupon_mm': round(min(prop.distToShape(stand)[0], prop.distToShape(yoke)[0], prop.distToShape(board)[0]), 2)})
parts = {'stand_r1_frame': stand, 'stand_r1_yoke': yoke, 'coupon_C_r5duct': C, 'coupon_A_open': A, 'shield_foot': shield}
for n, q in parts.items():
    q.exportStep(HERE + n + '.step')
    m = MeshPart.meshFromShape(Shape=q, LinearDeflection=0.02, AngularDeflection=0.17); m.write(HERE + n + '.stl')
    rep[n] = {'mass_solid_g': round(q.Volume * RHO / 1000, 2), 'bbox': [round(v, 2) for v in (q.BoundBox.XLength, q.BoundBox.YLength, q.BoundBox.ZLength)], 'zmin': round(m.BoundBox.ZMin, 4), 'solids': len(q.Solids), 'valid': q.isValid(), 'facets': m.CountFacets, 'mesh_closed': m.isSolid(), 'nonmanifold': m.hasNonManifolds()}
asm = Part.makeCompound([stand, yoke, Ch, bell, prop, board]); asm.exportStep(HERE + 'stand_r1_assembly_C.step')
Part.makeCompound([stand, yoke, Ah, bell, prop, board]).exportStep(HERE + 'stand_r1_assembly_A.step')
for n, q in (('_fe_coupon_C', Ch), ('_fe_coupon_A', Ah), ('_fe_stand', stand), ('_fe_yoke', yoke)): q.exportBrep(HERE + 'fe/' + n + '.brep')
# weighed mass and CG (solid PLA), coupon C
items = [(q.Volume * RHO / 1000, q.CenterOfMass) for q in (stand, yoke, Ch)]
items += [(M_MOTOR, V(0, 0, zp + 5)), (M_PROP, V(0, 0, zp)), (M_MATRIX, V(*pol(R_MATRIX, MX_AZ), ZY + 6)), (COINS * COIN_G, V(0, 0, FOOT_T + COINS * COIN_T / 2)), (9.0, V(0, 0, ZY)), (8.0, V(*pol(70, MX_AZ), ZY + 4))]   # screws 9 g, capacitor and lead stubs 8 g (est)
W = sum(m for m, _ in items); cg = sum((c * m for m, c in items), V()) * (1 / W)
rep['weighed'] = {'total_g': round(W, 1), 'cg_mm': [round(v, 1) for v in cg], 'with_60g_thrust_g': round(W + 60, 1), 'tip_angle_deg': round(math.degrees(math.atan((FOOT_R - math.hypot(cg.x, cg.y)) / cg.z)), 1),
  'side_force_to_tip_at_rotor_gf': round(W * (FOOT_R - math.hypot(cg.x, cg.y)) / zp, 1), 'reverse_lift_margin_60g': round(W / 60, 2)}
json.dump(rep, open(HERE + 'checks.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
