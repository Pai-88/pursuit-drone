# One-motor thrust stand for the go/no-go test (docs/deploy/MOTOR_TEST.md).
#
#   freecadcmd stand.py            uses params.json (same motor pod, posts and ring as frame B)
#
# Layout: a ballast base sits on the scale; a column and a horizontal arm carry the motor pod out past the
# scale platform, so the prop's downwash lands on the table, not on anything the scale weighs. The motor points
# up and blows down, so thrust LIFTS the stand: tare with the motor still, read the scale's negative number.
# The pod is the frame's pod (same screw pattern, fin spokes and pin posts), so the guard ring from ring.stl
# drops on for the open-versus-ring comparison.
#
# Tipping: thrust T at x = ARM acts outside the base. The stand stays down while W (x_cg + B/2) > T (ARM + B/2), W the
# stand and its ballast. The pocket takes COINS 2p coins (7.12 g (spec) each) in four layers of eight, about 214 g (calc),
# so the stand holds about 87 g (calc, checks: thrust_held_g) of thrust: the rows at the 70 % output limit (slider 1700,
# about 50 to 60 g (est), MOTOR_TEST.md) that review PROP-03 needs for the max_throttle choice read on the scale with no
# clamp. The first stand's 21 coins held about 55 g (est). The onboard build's hover point is about 32 g (calc).
# v3.2 (2026-11-18): base 92 with an 80 x 80 x 6.5 pocket, so 2p coins (25.9 dia, 1.85 to 2.03 thick) lie 8 per layer
# (3 x 3 grid less the column): 21 coins = 3 layers = 6.1 mm max. 3.0 x 0.6 counterbores under the pad screws (the
# heads sink in; the one hole over the arm is bored up through the arm). 2026-11-22 as ordered (review MA-05): the
# counterbores are 1.2 deep, so the stack is 1.6 pad - 1.2 + 1.6 coupon pod = 2.0 mm and the flight M1.4 x 3 screws
# engage the motor 1.0 mm (calc), inside the 1.0 to 1.6 rule: the build has one motor-screw length and no M1.4 x 4 is bought
# (it would go 2.4 mm into a motor on the 1.6 mm frame pod). Board seat (review MA-01): the flight board sits on its
# own standoffs (the frame's 25.5 pitch, 3.0 tall, blind 1.2 pilots 0.6 from the seat's underside) on a seat on the
# arm, its near edge SEAT_GAP 31.5 mm from the motor axis: 1.55 mm (calc) in plan outside coupon D's 29.95 mm lip, the
# largest guard (checks_aero.json). The board's corner is then 34.8 mm (calc) from the motor axis against 36.1 mm (calc)
# on the frame, so motor 1 is soldered once at its frame route length and the go/no-go, the thermal step and the
# output-limit step all run through the flight joint. Three triangular webs tie the seat to the arm's sides; it prints
# on the arm's own tree supports (plate 1).
# Wire channel: 2.6 x 1.0 groove down the column's +y face.
import json, math, os
import FreeCAD as App, Part, MeshPart
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
P = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
OUT = os.path.join(HERE, "out_stand"); os.makedirs(OUT, exist_ok=True)

B = 92.0            # base square (v3.2: was 80)
BT = 4.0            # base thickness
POCKET = (80.0, 80.0, 8.5)   # ballast pocket, open top, inside a raised rim (8 coins per layer, four layers)
COIN_D, COIN_T, COINS = 25.9, 2.03, 30
COIN_G = 7.12                 # 2p coin mass (spec, Royal Mint)
CB_D, CB_DEPTH = 3.0, 1.2     # counterbore under each pad screw (MA-05: the M1.4 x 3 engages 1.0 mm)
SEAT_GAP = 31.5               # motor axis to the board seat's near edge (MA-01: 30 or more, clear of coupon D's lip)
SEAT_T = 1.6                  # seat plate
SCREW_L = 3.0                 # the flight motor screw, M1.4 x 3
THRUST_TEST_G = 70.0          # check value over the 50 to 60 g (est) at the 70 % limit, slider 1700 (MOTOR_TEST.md)
GROOVE_W, GROOVE_D = 2.6, 1.0
ARM = 120.0         # column axis to motor axis: rotor (r 25.4) clears a scale platform up to about 180 mm wide
HC = 110.0          # base underside to pod underside: prop plane about 2.4 D above the table
COL = 14.0          # square column, hollow
COL_WALL = 2.0
ARM_W, ARM_H = 3.5, 12.0     # thin and tall: about 3 % of the disk area under the rotor
T = P["plate_t"]
Ri = P["prop_d"] / 2 + P["tip_gap"]; w = P["wall"]
z_p_rel = T + P["motor_seat_h"] + P["prop_above_seat"]
z_rb_rel = z_p_rel - P["guard_below_prop"]
r_post = Ri + w + P["tab_w"] / 2
POST_ANG = (0.0, 2 * math.pi / 3, -2 * math.pi / 3)

parts, holes = [], []
# base with a ballast pocket in a rim
base = Part.makeBox(B, B, BT + POCKET[2], V(-B / 2, -B / 2, 0))
pocket = Part.makeBox(POCKET[0], POCKET[1], POCKET[2] + 1, V(-POCKET[0] / 2, -POCKET[1] / 2, BT))
holes.append(pocket.cut(Part.makeBox(COL + 4, COL + 4, 40, V(-COL / 2 - 2, -COL / 2 - 2, 0))))   # the pocket rings the column
# hollow column
parts.append(Part.makeBox(COL, COL, HC, V(-COL / 2, -COL / 2, 0)))
holes.append(Part.makeBox(COL - 2 * COL_WALL, COL - 2 * COL_WALL, HC - 2 * BT, V(-COL / 2 + COL_WALL, -COL / 2 + COL_WALL, 2 * BT)))
# arm along +x at the top, its top face level with the pod's top face
zp = HC                                      # pod underside
parts.append(Part.makeBox(ARM, ARM_W, ARM_H, V(0, -ARM_W / 2, zp + T - ARM_H)))
# gusset under the arm
g = Part.Face(Part.makePolygon([V(COL / 2, 0, zp - 30), V(COL / 2, 0, zp + T - ARM_H), V(COL / 2 + 30, 0, zp + T - ARM_H), V(COL / 2, 0, zp - 30)]))
gus = g.extrude(V(0, ARM_W, 0)); gus.translate(V(0, -ARM_W / 2, 0)); parts.append(gus)
# motor pad: the test module (frame v3 rotor module, ring or open) sits on it; the flight M1.4 x 3 screws go up through
# the pad and the module's pod into the motor, so swapping modules is three screws (modules: coupons_aero.py)
mx, my = ARM, 0.0
parts.append(Part.makeCylinder(P["pod_d"] / 2, T, V(mx, my, zp)))
holes.append(Part.makeCylinder(P["motor_bore_d"] / 2, 2 * T + 20, V(mx, my, zp - 10)))
for k in range(int(P["motor_holes"])):
    q = math.pi / 4 + 2 * math.pi * k / P["motor_holes"]
    hx, hy = mx + P["motor_pcd"] / 2 * math.cos(q), my + P["motor_pcd"] / 2 * math.sin(q)
    holes.append(Part.makeCylinder(P["motor_hole_d"] / 2 + 0.2, T + 20, V(hx, hy, zp - 10)))
    holes.append(Part.makeCylinder(CB_D / 2, 30 + CB_DEPTH, V(hx, hy, zp - 30)))          # counterbore, from below
# wire channel down the column face (v3.2: the comment promised one; now cut)
holes.append(Part.makeBox(GROOVE_W, GROOVE_D + 0.1, HC - BT, V(-GROOVE_W / 2, COL / 2 - GROOVE_D, BT)))
# MA-01: the flight board's seat on the arm, top flush with the arm's top, near edge SEAT_GAP from the motor axis, the
# board's standoffs and blind pilots at aio_pitch as on the frame, three triangular webs under it from the arm's foot
AO, PITCH = P["aio_outline"], P["aio_pitch"]
sx1 = ARM - SEAT_GAP; sx0 = sx1 - AO; sxc = (sx0 + sx1) / 2
z_arm_top = zp + T
parts.append(Part.makeBox(AO, AO, SEAT_T, V(sx0, -AO / 2, z_arm_top - SEAT_T)))
for xw in (sx0, sxc - 0.6, sx1 - 1.2):
    for sy in (-1, 1):
        web = Part.Face(Part.makePolygon([V(xw, sy * ARM_W / 2, z_arm_top - ARM_H), V(xw, sy * AO / 2, z_arm_top - SEAT_T),
                                          V(xw, sy * ARM_W / 2, z_arm_top - SEAT_T), V(xw, sy * ARM_W / 2, z_arm_top - ARM_H)])).extrude(V(1.2, 0, 0))
        parts.append(web)
hp = PITCH / 2
for qx in (-1, 1):
    for qy in (-1, 1):
        parts.append(Part.makeCylinder(P["standoff_d"] / 2, P["standoff_h"], V(sxc + qx * hp, qy * hp, z_arm_top)))
        holes.append(Part.makeCylinder(P["pilot_d"] / 2, SEAT_T - 0.6 + P["standoff_h"] + 0.5, V(sxc + qx * hp, qy * hp, z_arm_top - SEAT_T + 0.6)))
stand = base.fuse(parts).cut(holes).removeSplitter()
if not stand.isValid():
    stand.fix(1e-4, 1e-4, 1e-4)

doc = App.newDocument("stand")
doc.addObject("Part::Feature", "Stand").Shape = stand
doc.recompute(); doc.saveAs(os.path.join(OUT, "stand.FCStd"))
stand.exportStep(os.path.join(OUT, "stand.step"))
m = MeshPart.meshFromShape(Shape=stand, LinearDeflection=0.01, AngularDeflection=0.1)
m.write(os.path.join(OUT, "stand.stl"))

rho = P["rho"] * 1e-3


def coins_per_layer():
    """Coins on a 3 x 3 grid in the pocket, less any that would overlap the column keep-out square."""
    c = POCKET[0] / 2 - COIN_D / 2
    if 3 * COIN_D > POCKET[0]:
        return 4
    k = COL / 2 + 2
    n = 0
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            dx, dy = max(abs(i * c) - k, 0), max(abs(j * c) - k, 0)
            n += math.hypot(dx, dy) >= COIN_D / 2
    return n


prop_disk = Part.makeCylinder(P["prop_d"] / 2, 3, V(mx, my, zp + T + z_p_rel - 1.5))
rep = {"stand_mass_g": round(stand.Volume * rho, 1), "prop_plane_above_table_mm": round(zp + T + z_p_rel, 1),
       "prop_plane_over_D": round((zp + T + z_p_rel) / P["prop_d"], 2),
       "rotor_inner_edge_from_column_mm": round(ARM - P["prop_d"] / 2, 1),
       "max_scale_platform_width_mm": round(2 * (ARM - P["prop_d"] / 2 - 5), 0),
       "ballast_needed_g_per_g_thrust": round((ARM + B / 2) / (B / 2), 2),
       "coins_per_layer": coins_per_layer(),
       "coin_layers": math.ceil(COINS / coins_per_layer()), "pocket_depth_mm": POCKET[2],
       "coin_stack_mm": round(math.ceil(COINS / coins_per_layer()) * COIN_T, 2),
       "pad_screw_plastic_mm": round(2 * T - CB_DEPTH, 2), "screw_into_motor_M1.4x3_mm": round(SCREW_L - (2 * T - CB_DEPTH), 2),
       "counterbore_depth_mm": CB_DEPTH,
       "prop_interference_mm3": round(prop_disk.common(stand).Volume, 3),
       "pieces": len(stand.Solids), "stl_solid": m.isSolid(), "stl_non_manifold": m.hasNonManifolds(), "valid": stand.isValid(),
       "bbox_mm": [round(stand.BoundBox.XLength, 1), round(stand.BoundBox.YLength, 1), round(stand.BoundBox.ZLength, 1)]}
stand_m = stand.Volume * rho
stand_c = sum((q.CenterOfMass * q.Volume for q in stand.Solids), V()) * (1.0 / sum(q.Volume for q in stand.Solids))
w_g = stand_m + COINS * COIN_G                             # ballast at the base centre (x 0)
xcg = (stand_m * stand_c.x) / w_g
rep["ballast"] = {"coins": COINS, "coin_g (spec)": COIN_G, "ballast_g": round(COINS * COIN_G, 1), "stand_and_ballast_g": round(w_g, 1),
                  "cg_x_mm": round(xcg, 1)}
rep["thrust_held_g"] = round(w_g * (xcg + B / 2) / (ARM + B / 2), 1)
seat_pts = [(sxc + qx * hp, qy * hp) for qx in (-1, 1) for qy in (-1, 1)]
CA = json.load(open(os.path.join(HERE, "out_aero", "checks_aero.json")))
guard_r = max(v["guard_od_mm"] for k, v in CA.items() if isinstance(v, dict) and "guard_od_mm" in v) / 2
r_m = P["wb"] / 2
frame_corner = math.hypot(r_m * math.cos(math.pi / 4) - AO / 2, r_m * math.sin(math.pi / 4) - AO / 2)
stand_corner = math.hypot(SEAT_GAP, AO / 2)
rep["board_seat"] = {"x_range_mm": [round(sx0, 2), round(sx1, 2)], "near_edge_from_motor_axis_mm": round(ARM - sx1, 2),
                     "pitch_mm": PITCH, "outline_mm (MEASURE)": AO, "standoff_top_z_mm": round(z_arm_top + P["standoff_h"], 2),
                     "to_prop_disk_mm": round(prop_disk.distToShape(Part.makeBox(AO, AO, SEAT_T + P["standoff_h"], V(sx0, -AO / 2, z_arm_top - SEAT_T)))[0], 2),
                     "plan_gap_to_largest_guard_mm (coupon D lip, checks_aero.json)": round(SEAT_GAP - guard_r, 2),
                     "motor_axis_to_board_corner_mm (stand, frame)": [round(stand_corner, 1), round(frame_corner, 1)],
                     "pilot_depth_mm": round(SEAT_T - 0.6 + P["standoff_h"], 2),
                     "pilots_full": all(stand.common(Part.makeCylinder(P["pilot_d"] / 2 + 0.8, 1.0, V(px, py, z_arm_top + 0.5))).Volume > 0.5 for px, py in seat_pts)}
fails = []
if rep["pieces"] != 1 or not rep["valid"] or not rep["stl_solid"] or rep["stl_non_manifold"]: fails.append("stand is not one valid watertight solid")
if rep["prop_interference_mm3"] > 0: fails.append("prop interference")
if not 1.0 <= rep["screw_into_motor_M1.4x3_mm"] <= 1.6: fails.append("M1.4 x 3 engagement in the motor outside 1.0 to 1.6 mm")
sd = rep["board_seat"]
if sd["near_edge_from_motor_axis_mm"] < 30.0 or sd["to_prop_disk_mm"] < 3.0 or not sd["pilots_full"]: fails.append("board seat within 30 mm of the motor axis or 3 mm of the prop disk")
if SEAT_GAP - guard_r < 1.0: fails.append("board seat within 1 mm (plan) of the largest coupon guard")
if stand_corner > frame_corner: fails.append("motor 1 leads cut at the frame route length do not reach the board on the stand")
if rep["thrust_held_g"] < THRUST_TEST_G: fails.append("stand and ballast do not hold the motor test's highest thrust")
if rep["coin_stack_mm"] > POCKET[2]: fails.append("ballast coins stand proud of the pocket")
rep["FAILS"] = fails
rep["design"] = "as ordered 2026-11-22"
json.dump(rep, open(os.path.join(OUT, "checks.json"), "w"), indent=1)
print("STAND_CHECKS", json.dumps(rep))
