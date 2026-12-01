# PURSUIT-1 frame B, onboard vision as ordered (2026-11-22): the MaixCAM Lite tray on the tail fin and the GC4653
# portrait adapter in the camera slot; fit, camera field, centre of gravity and the all-up mass table.
#
#   freecadcmd vision_tray.py              after frame.py and canopy.py (reads out/frame_only.step, out/canopy.step)
#
# -> out/vision_tray.stl          MaixCAM tray (print base down, as it sits, 3 mm brim)
#    out/vision_cam_adapter.stl   GC4653 adapter (print plate-face down, bars up)
#    out/vision_parts.step        tray and adapter in place (frame axes)
#    render/asm3_vision_ghost.stl every vision part in place (tray, adapter, both boards, camera cable, leads)
#    out/checks_vision.json       FAILS must be []
#    out/mass_table.json          all-up mass of the aircraft as ordered, item by item, with the centre of gravity
#
# WHERE AND WHY
#   MaixCAM Lite: the vision computer (SG2002) is about 8.5 g of board (est) against a camera of about 5 g (est) at the
#     nose, so it goes behind the cell, as far forward as the strap allows: it stands in the x-z plane on the frame's
#     centreline, long side up, component side +y, its front edge behind the strap's rear run (x -22 or further aft),
#     between the rear guards and outside every rotor inflow and downwash cylinder, in free air (about 1.6 W, est).
#     Its x is solved for zero x moment of the whole aircraft (vision_board_x "auto"), inside vision_board_x_range.
#     The tray screws to the frame's rear tongue with two M1.4 x 5 from below (frame.py rear_tongue, vision_tray_hole_xy).
#   GC4653 in portrait (51 deg across, 81 deg up and down, Sipeed's 81 x 51 turned): on an adapter whose two bars drop
#     into the camera slot and take the slot's two M2 screws on its pivot, so the 0 to 20 deg tilt stays; the camera
#     itself sits in front of the cheeks, its axis gc4653.axis_z above the bed, so the front time-of-flight module fits
#     under it (tof_mounts.py). The board is taped to the adapter's flat face (foam: vibration isolation as FRONTIER
#     risk 18 asks).
#   Camera cable: the stock cable cannot reach the tail fin; the route (onboard_parts.ffc_route) needs the 22-pin 0.5 mm
#     same-side FFC of 150 mm that ORDER_LEAN.md lists for this case. The 45 deg fold and the turn into the board's plane
#     under the MaixCAM are made by hand.
#   Leads: 5 V (from the flight board's 5 V pad through the second 1N5817), GND, TX and RX (XIAO D8 and D9 through 1 kOhm,
#     460800 8N1) as one bundle, down beside the tongue and under the plate to the XIAO.
import json, math, os, sys
import numpy as np
import FreeCAD as App, Part, Mesh, MeshPart
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pod_locate as pl                                    # noqa: E402
import onboard_parts as ob                                 # noqa: E402
P = ob.P
OUT = os.path.join(HERE, "out"); REN = os.path.join(HERE, "render")
TOL = 0.05
rho_pla = P["rho"]
MATS = P.get("materials", {})
rho_can = MATS.get(P.get("canopy_material", "PLA"), {}).get("rho", rho_pla)

# ---------------------------------------------------------------- the aircraft around the vision parts (as frame.py)
T = P["plate_t"]; rc = P["batt_w"] / 2
z_b = T + P["standoff_h"]; z_seat = pl.cell_seat_z(P); z0c = z_seat + rc
z_p = T + P["motor_seat_h"] + P["prop_above_seat"]
r_m = P["wb"] / 2
MOT = [(r_m * math.cos(math.radians(a)), r_m * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
GAP = P["lipduct_tip_gap"]; Rg = P["prop_d"] / 2 + GAP + P["lipduct_rl"] + 0.8           # guard lip nose radius (29.55)
z_lip = z_p + P["lipduct_throat_above"] + P["lipduct_rl"]
XP, ZP = P["cam_pivot_x"], P["cam_pivot_z"]; CW = P["cam_w"]
FS = Part.read(os.path.join(OUT, "frame_only.step")); B = max(FS.Solids, key=lambda q: q.Volume)
CAN = Part.read(os.path.join(OUT, "canopy.step")); canopy = Part.makeCompound(CAN.Solids)
STRAP = pl.strap_path(P)
TAPE = P.get("tape_t", 0.0)
disks = [Part.makeCylinder(P["prop_d"] / 2, 3.0, V(mx, my, z_p - 1.5)) for mx, my in MOT]
inflow = [Part.makeCylinder(Rg, 60, V(mx, my, z_lip)) for mx, my in MOT]
downwash = [Part.makeCylinder(Rg, z_p + 30.0, V(mx, my, -30.0)) for mx, my in MOT]
guards = Part.makeCompound([B.common(Part.makeCylinder(Rg + 1.5, 40, V(mx, my, -5)).cut(Part.makeCylinder(P["prop_d"] / 2, 50, V(mx, my, -10)))) for mx, my in MOT])
ao = P["aio_outline"]
aio = Part.makeBox(ao, ao, 1.0, V(-ao / 2, -ao / 2, z_b)).fuse(Part.makeBox(ao - 2, ao - 2, 2.5, V(-ao / 2 + 1, -ao / 2 + 1, z_b + 1.0)))
CY = pl.cell_y(P)
cell70 = Part.makeCylinder(rc, P["cell_len_caps"], V(0, -P["cell_len_caps"] / 2 + CY, z0c), V(0, 1, 0))
flow = Part.makeBox(P["flow_l"], P["flow_w"], P["lens_below_plate"], V(-P["flow_l"] / 2, P["strap_len"] / 2 + 0.6, -P["lens_below_plate"] - TAPE))
xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"], -3.5 - TAPE))
foot_pts = [(P["foot_r"] * math.cos(math.radians(a)), P["foot_r"] * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
feet = [Part.makeCone(P["foot_d"] / 2 + 0.6, P["foot_d"] / 2, P["foot_h"], V(fx, fy, -P["foot_h"])) for fx, fy in foot_pts]
elrs_ant = pl.elrs_ghost(P)[0]
vtx_ant = pl.vtx_ghost(P)[0]
xt = pl.xt30(P)
LP = pl.lead_paths(P)
leads = Part.makeCompound([pl.rod_path(LP["far"], P["cell_lead_d"] / 2), pl.rod_path(LP["pos"], P["cell_lead_d"] / 2)])
driver = Part.makeCompound([ob.rods([(XP, s * (CW / 2 + P["cam_cheek_t"]), ZP), (XP, s * 80.0, ZP)], 1.0) for s in (-1, 1)])
tof_f = Part.makeCompound([ob.tof_front_bracket(), ob.tof_front_module()])
bc = P["bulk_cap"]
cap = pl.bulk_cap(P)


def gap(a, b):
    if a is None or b is None:
        return None
    return round(a.distToShape(b)[0], 2)


def ov(a, b):
    return round(a.common(b).Volume, 3)


def com(shape, rho=rho_pla):
    sol = shape.Solids if shape.Solids else [shape]
    v = sum(q.Volume for q in sol)
    c = sum((q.CenterOfMass * q.Volume for q in sol), V()) * (1 / v)
    return v * rho * 1e-3, (c.x, c.y, c.z)


def cm(shape):
    """Centroid of a solid or of a compound of solids (volume weighted)."""
    return com(shape)[1]


def pts_centroid(pts):
    L = ob.path_len(pts); c = np.zeros(3)
    for i in range(len(pts) - 1):
        c += 0.5 * (np.array(pts[i]) + np.array(pts[i + 1])) * math.dist(pts[i], pts[i + 1])
    return tuple(c / L)


# ---------------------------------------------------------------- the all-up mass list as ordered (est unless tagged)
mF, cF = com(B); mC, cC = com(canopy, rho_can)
foot1 = Part.read(os.path.join(OUT, "frame_b3_assembly.step"))
feet_solids = sorted(foot1.Solids, key=lambda q: -q.Volume)[1:]
mFeet = sum(q.Volume for q in feet_solids) * rho_pla * 1e-3
ADP = ob.cam_adapter(); mA, cA = com(ADP)
CAMG = ob.gc4653()
BRF = ob.tof_front_bracket(); mBF, cBF = com(BRF)
G = P["gc4653"]; MXC = P["maixcam"]; TF = P["tof_front"]; TR = P["tof_rear"]
g_awg18 = 9.8e-3                                           # g per mm, 18 AWG silicone (AF-05)
g_awg28 = 0.7e-3                                           # g per mm, one 28 to 30 AWG lead
far_len, pos_len = pl.path_len(LP["far"]), P["pos_lead_len"]
y0x = P["xt30_y0"]; lf = P["fuse_l"] + P["fuse_joint_l"]
pig_pts = [(1.9, -ao / 2, z_b + 1.0), (1.9, -pl.end_stop_y(P)[1] - 0.6, 1.2), (1.9, y0x - P["xt30_l"], P["xt30_z0"] + P["xt30_h"] / 2)]
fs_cam = lambda deg: ob.tilt_point(cm(CAMG), deg)


def items(xb, deg=0.0, rear=False):
    """(name, g, (x, y, z), tag) for the aircraft as ordered; xb is the MaixCAM board's centre x, deg the camera tilt."""
    tray = ob.fin_tray(xb); mT, cT = com(tray)
    mxc = ob.maixcam(xb)
    f_pts, _ = ob.ffc_route(xb); w_pts, _ = ob.maixcam_wires(xb); tw_pts, _ = ob.tof_front_wires()
    it = [("frame (printed, PLA)", mF, cF, "calc"), ("feet, 4 (printed)", mFeet, (0.0, 0.0, -P["foot_h"] / 2), "calc"),
          ("foam soles, 4 (owned foam tape, %d layers)" % P["foot_pad"]["layers"],
           round(4 * P["foot_pad"]["layers"] * P["foot_pad"]["layer_t"] * math.pi * (P["foot_pad"]["d"] / 2) ** 2 * 0.15e-3, 3),
           (0.0, 0.0, -P["foot_h"] - P["foot_pad"]["layers"] * P["foot_pad"]["layer_t"] / 2), "est (foam tape with its adhesive about 0.15 g/cm3)"),
          ("canopy (printed, %s)" % P.get("canopy_material", "PLA"), mC, cC, "calc"),
          ("flight board, Matrix 1S 4IN1", P["aio_mass_g"], (0.0, 0.0, z_b + 1.5), "spec"),
          ("XT30 board pigtail, 70 mm 18 AWG with the male half", 1.8, pts_centroid(pig_pts), "spec (BOM)"),
          ("board screws and dampers, 4 each", 0.3, (0.0, 0.0, z_b), "est"),
          ("motors, 4", 4 * 3.45, (0.0, 0.0, T + 5.0), "spec"), ("motor screws, 12 x M1.4 x 3", 0.36, (0.0, 0.0, T - 0.5), "est"),
          ("props, 4", 4 * 0.5, (0.0, 0.0, z_p), "spec"),
          ("cell, Molicel P30B", 47.0, (0.0, CY, z0c), "spec"),
          ("nickel tabs, two layers each end", 0.9, (0.0, CY, z0c), "calc (AF-05)"),
          ("far-end cell lead, 18 AWG", far_len * g_awg18, pts_centroid(LP["far"]), "calc"),
          ("positive cell lead, 18 AWG", pos_len * g_awg18, pts_centroid(LP["pos"]), "calc"),
          ("cell-side XT30 (female)", 0.9, (0.0, y0x - lf - P["xt30_pair_l"] / 4, P["xt30_z0"] + P["xt30_h"] / 2), "est (AF-05)"),
          ("30 A blade fuse and its joints", 0.4, (0.0, y0x - lf / 2, P["xt30_z0"] + P["xt30_h"] / 2), "est (BOM)"),
          ("470 uF capacitor", 0.7, tuple(cap.CenterOfMass), "est (BOM)"),
          ("strap, Kevlar 10 x 180, tail trimmed", 1.5, (0.0, 0.0, z0c - 4.0), "est (AF-05: 3.0 g listed with the catch)"),
          ("strap metal catch", 1.0, (P["strap_catch_x"], 0.0, -P["strap_t"] - P["strap_catch"][2] / 2), "est"),
          ("pads and heat-shrink (saddle, gusset, PET, insulator)", 0.3, (0.0, CY, z0c - 8.0), "est (AF-05)"),
          ("XIAO ESP32-S3", 3.0, tuple(xiao.CenterOfMass), "spec"), ("XIAO antenna", 0.3, (0.0, xiao.CenterOfMass.y, xiao.BoundBox.ZMin - 0.5), "est (AF-05)"),
          ("1N5817, XIAO feed", 0.3, (-P["xiao_l"] / 2 + 2.0, xiao.CenterOfMass.y, -1.5), "spec (BOM)"),
          ("MATEK 3901-L0X", 2.0, tuple(flow.CenterOfMass), "spec"),
          ("ELRS antenna and coax", 0.3, pts_centroid([tuple(q) for q in P["elrs_ant"]["route"]]), "est (AF-05)"),
          ("signal leads: XIAO to board, flow sensor", 0.6, (0.0, -6.0, -1.0), "est"),
          ("GC4653 camera", G["mass_g"], fs_cam(deg), "est"),
          ("camera adapter (printed)", mA, ob.tilt_point(cA, deg), "calc"), ("camera screws, 2 x M2 x 5", 0.24, (XP, 0.0, ZP), "est"),
          ("camera cable, 22-pin FFC, 150 mm", 150.0 * P["vision_ffc"]["g_per_mm"], pts_centroid(f_pts), "est"),
          ("MaixCAM Lite board", MXC["mass_g"], cm(mxc), "est"), ("microSD card", 0.3, (xb, MXC["fin_y"] - 1.5, MXC["z0"] + 6.0), "spec (BOM)"),
          ("MaixCAM tray (printed)", mT, cT, "calc"), ("tray screws, 2 x M1.4 x 5", 0.1, (P["vision_tray_hole_xy"][0][0], 0.0, T), "est"),
          ("1N5817, MaixCAM feed", 0.3, (xb + 9.0, 3.0, MXC["z0"] + 3.0), "spec (BOM)"),
          ("MaixCAM leads, 4", 4 * ob.path_len(w_pts) * g_awg28, pts_centroid(w_pts), "calc"),
          ("VL53L5CX module, front", TF["mass_g"], cm(ob.tof_front_module()), "est (BOM)"),
          ("front range bracket (printed)", mBF, cBF, "calc"), ("front bracket screws, 2 x M2 x 4", 0.2, (P["cheek_tof_hole"][0], 0.0, P["cheek_tof_hole"][1]), "est"),
          ("front range leads, 5", 5 * ob.path_len(tw_pts) * g_awg28, pts_centroid(tw_pts), "calc")]
    if rear:
        brr = ob.tof_rear_bracket(xb); mR, cR = com(brr); tr_pts, _ = ob.tof_rear_wires(xb)
        it += [("VL53L1X module, rear (optional)", TR["mass_g"], cm(ob.tof_rear_module(xb)), "est (BOM)"),
               ("rear range bracket (printed, optional)", mR, cR, "calc"), ("rear bracket screw, M2 x 5", 0.12, ob.tof_rear_apex(xb), "est"),
               ("rear range leads, 5 (optional)", 5 * ob.path_len(tr_pts) * g_awg28, pts_centroid(tr_pts), "calc")]
    return it


def cg(its):
    m = sum(i[1] for i in its)
    return m, [sum(i[1] * i[2][k] for i in its) / m for k in range(3)]


MOVES = ("MaixCAM Lite board", "microSD card", "MaixCAM tray (printed)", "1N5817, MaixCAM feed")
lo, hi = P["vision_board_x_range"]
if P["vision_board_x"] == "auto":
    xl = -38.0
    for _ in range(5):
        its = items(xl); m2, c2 = cg(its)
        mv = sum(i[1] for i in its if i[0] in MOVES)
        xl = min(hi, max(lo, round((xl - c2[0] * m2 / mv) * 2) / 2))
else:
    xl = float(P["vision_board_x"])
xb = xl
TRAY = ob.fin_tray(xb); MXC_G = ob.maixcam(xb)
ffc_pts, FFC = ob.ffc_route(xb)
wire_pts, WIR = ob.maixcam_wires(xb)
FFC_L = ob.path_len(ffc_pts)

# ---------------------------------------------------------------- camera field: ray cast against the aircraft
fov_h, fov_v, fov_d = G["fov_deg"]
if G.get("portrait"):
    fov_h, fov_v = fov_v, fov_h                            # 51 across, 81 up and down
obst = Part.makeCompound([B, canopy, tof_f, TRAY, MXC_G])
TRI = ob.tri_mesh(obst, keep=lambda tri: tri[:, :, 0].max(axis=1) > 15.0)
fov = {}
for deg in (0, 10, 20):
    o = np.array(ob.cam_lens_point(deg))
    D = ob.rect_rays(fov_h, fov_v, 35, 55)
    a = math.radians(deg)
    D = np.stack([D[:, 0] * math.cos(a) - D[:, 2] * math.sin(a), D[:, 1], D[:, 0] * math.sin(a) + D[:, 2] * math.cos(a)], 1)
    r1 = ob.first_hit(o, D, TRI, 600.0)
    r2 = ob.disk_hits(o, D, MOT, z_p, P["prop_d"] / 2)
    hit = np.minimum(r1, r2)
    fov[str(deg)] = {"rays": int(len(D)), "blocked_pct": round(100 * float(np.isfinite(hit).mean()), 3),
                     "prop_blocked_pct": round(100 * float(np.isfinite(r2).mean()), 3), "nearest_hit_mm": None if not np.isfinite(hit).any() else round(float(hit[np.isfinite(hit)].min()), 1),
                     "lens_xyz": [round(v, 2) for v in o]}

# ---------------------------------------------------------------- fit checks
rigid = {"frame": B, "canopy": canopy, "aio": aio, "cell70": cell70, "xiao": xiao, "flow": flow, "strap": STRAP,
         "feet": Part.makeCompound(feet), "elrs_antenna": elrs_ant, "xt30": xt, "cell_leads": leads, "capacitor": cap,
         "front_range": tof_f}
if vtx_ant is not None:
    rigid["vtx_antenna"] = vtx_ant
sweep = {}
for deg in (0, 5, 10, 15, 20):
    cam = ob.tilted(CAMG, deg); ad = ob.tilted(ADP, deg); both = Part.makeCompound([cam, ad])
    sweep[str(deg)] = {"overlap_frame_mm3": round(ov(cam, B) + ov(ad, B), 3), "adapter_to_frame": gap(ad, B), "camera_to_frame": gap(cam, B),
                       "to_canopy": gap(both, canopy), "to_aio": gap(both, aio), "to_cell": gap(both, cell70), "to_elrs_antenna": gap(both, elrs_ant),
                       "to_front_range": gap(both, tof_f), "overlap_front_range_mm3": ov(both, tof_f), "to_guards": gap(both, guards),
                       "to_inflow": round(min(gap(both, f) for f in inflow), 2), "to_props": round(min(gap(both, d) for d in disks), 2),
                       "to_driver_path": gap(both, driver), "lens_front_xyz": [round(v, 2) for v in ob.cam_lens_point(deg)]}
tray_fit = {k: gap(TRAY, s) for k, s in rigid.items()}
tray_fit.update({"overlap_frame_mm3": ov(TRAY, B), "on_tongue_contact_mm": gap(TRAY, B), "to_guards": gap(TRAY, guards),
                 "to_inflow": round(min(gap(TRAY, f) for f in inflow), 2), "to_downwash": round(min(gap(TRAY, d) for d in downwash), 2),
                 "to_props": round(min(gap(TRAY, d) for d in disks), 2)})
mxc_fit = {k: gap(MXC_G, s) for k, s in rigid.items()}
mxc_fit.update({"to_tray": gap(MXC_G, TRAY), "overlap_tray_mm3": ov(MXC_G, TRAY), "to_guards": gap(MXC_G, guards),
                "to_inflow": round(min(gap(MXC_G, f) for f in inflow), 2), "to_downwash": round(min(gap(MXC_G, d) for d in downwash), 2),
                "to_props": round(min(gap(MXC_G, d) for d in disks), 2)})
ffc_rigid = Part.makeCompound([B, xiao, flow, Part.makeCompound(feet), aio, canopy, tof_f, ADP, TRAY])
ffc_fit = {"route_mm": round(FFC_L, 1), "overlap_frame_mm3": ov(FFC, B), "to_xiao": gap(FFC, xiao), "to_flow": gap(FFC, flow),
           "to_aio": gap(FFC, aio), "to_canopy": gap(FFC, canopy), "to_feet": gap(FFC, Part.makeCompound(feet)),
           "overlap_tray_mm3": ov(FFC, TRAY), "overlap_adapter_mm3": ov(FFC, ADP), "overlap_front_range_mm3": ov(FFC, tof_f),
           "to_front_range": gap(FFC, tof_f), "to_adapter_bars": gap(FFC, ADP), "to_guards": gap(FFC, guards),
           "to_props": round(min(gap(FFC, d) for d in disks), 2), "overlap_maixcam_mm3": ov(FFC, MXC_G)}
wire_fit = {"route_mm_each": round(ob.path_len(wire_pts), 1), "overlap_frame_mm3": ov(WIR, B), "to_frame": gap(WIR, B), "to_xiao": gap(WIR, xiao),
            "to_flow": gap(WIR, flow), "to_aio": gap(WIR, aio), "to_canopy": gap(WIR, canopy), "overlap_tray_mm3": ov(WIR, TRAY),
            "overlap_maixcam_mm3": ov(WIR, MXC_G), "to_strap": gap(WIR, STRAP), "to_feet": gap(WIR, Part.makeCompound(feet)),
            "to_camera_cable": gap(WIR, FFC), "to_guards": gap(WIR, guards)}
hole_ok = all(TRAY.common(Part.makeCylinder(0.6, 1.0, V(hx, hy, T))).Volume < 1e-3 for hx, hy in P["vision_tray_hole_xy"])

# ---------------------------------------------------------------- centre of gravity and the mass table
cgs = {}
for rear in (False, True):
    for deg in (0, 10, 20):
        m2, c2 = cg(items(xb, deg, rear))
        cgs["%s_%d" % ("with_rear" if rear else "front_only", deg)] = {"auw_g": round(m2, 2), "cg_xyz_mm": [round(c, 2) for c in c2],
                                                                     "cg_xy_off_mm": round(math.hypot(c2[0], c2[1]), 2)}
its0 = items(xb, 0.0, False); m0, c0 = cg(its0)
its_r = items(xb, 0.0, True); m_r, c_r = cg(its_r)
table = {"design": "as ordered 2026-11-22 (docs/deploy/ORDER_LEAN.md); nothing bought, built or weighed",
         "basis": "every mass a part's own figure (spec), a solid's volume times its density (calc) or an estimate (est); "
                  "position in frame axes, mm (x forward, z up from the bed face); the camera at 0 deg tilt",
         "items": [{"item": i[0], "g": round(i[1], 3), "xyz_mm": [round(c, 1) for c in i[2]], "tag": i[3]} for i in its0],
         "optional_rear_range": [{"item": i[0], "g": round(i[1], 3), "xyz_mm": [round(c, 1) for c in i[2]], "tag": i[3]} for i in its_r[len(its0):]],
         "total_g (est)": round(m0, 2), "total_with_rear_range_g (est)": round(m_r, 2),
         "cg_mm": [round(c, 2) for c in c0], "cg_with_rear_range_mm": [round(c, 2) for c in c_r],
         "status_light": "not fitted (optional, about 0.5 g with its lead and diffuser)",
         "against": {"PER-02 re-based limit (DECISIONS 2026-11-22)": 130.0, "FRONTIER estimate with the 4IN1": 127.8,
                     "order sheet estimate": 128.0}}
json.dump(table, open(os.path.join(OUT, "mass_table.json"), "w"), indent=1)

# ---------------------------------------------------------------- exports
def stl(shape, path_):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1)
    m.write(path_)
    return {"solid": m.isSolid(), "non_manifold": m.hasNonManifolds(), "facets": m.CountFacets}


gate = {}
t_ = TRAY.copy(); t_.translate(V(0, 0, -t_.BoundBox.ZMin)); gate["vision_tray.stl"] = stl(t_, os.path.join(OUT, "vision_tray.stl"))
a_ = ADP.copy(); a_.rotate(V(0, 0, 0), V(0, 1, 0), 90)       # plate front face (+x) down on the bed, bars up
a_.translate(V(-a_.BoundBox.XMin, -a_.BoundBox.YMin, -a_.BoundBox.ZMin))
gate["vision_cam_adapter.stl"] = stl(a_, os.path.join(OUT, "vision_cam_adapter.stl"))
bed_face = round(abs(a_.BoundBox.ZMin), 3)
ghost = Part.makeCompound([TRAY, MXC_G, ADP, CAMG, FFC, WIR])
Mesh.Mesh(ghost.tessellate(0.02)).write(os.path.join(REN, "asm3_vision_ghost.stl"))
Part.makeCompound([TRAY, ADP]).exportStep(os.path.join(OUT, "vision_parts.step"))
Part.makeCompound([MXC_G, CAMG]).exportStep(os.path.join(OUT, "vision_bought_ghosts.step"))

std = [50, 60, 80, 100, 120, 150, 200]
rep = {"design": "as ordered 2026-11-22", "vision_option": P.get("vision_option"), "board_x": xb,
       "board_x_mode": "auto (solved for zero x moment, clamped to vision_board_x_range)" if P["vision_board_x"] == "auto" else "param",
       "board_x_range": [lo, hi], "clamped": xb in (lo, hi),
       "maixcam": {"centre_xyz": [round(v, 2) for v in cm(MXC_G)], "x_range": [round(xb - ob.MW / 2, 2), round(xb + ob.MW / 2, 2)],
                   "z_range": [ob.MZ0, ob.MZ0 + ob.MH], "outline_MEASURE": MXC["pcb"], "mass_g (est)": MXC["mass_g"]},
       "gc4653": {"axis_z": G["axis_z"], "board_back_x": G["pcb_back_x"], "lens_front_x": round(ob.X_LENS1, 2), "pivot": [XP, ZP],
                  "field_deg_portrait": [fov_h, fov_v], "mass_g (est)": G["mass_g"]},
       "mass_g": {"vision_tray": round(com(TRAY)[0], 3), "vision_cam_adapter": round(mA, 3)},
       "ffc": {"route_mm": round(FFC_L, 1), "stock_mm (MEASURE)": P["vision_ffc"]["stock_mm"],
               "buy_mm": next(s for s in std if s >= FFC_L + 10), "stock_reaches": P["vision_ffc"]["stock_mm"] >= FFC_L + 10,
               "spec": "22-pin 0.5 mm FFC, same-side contacts as ORDER_LEAN.md lists; check the contact sides against both connectors on arrival",
               "through": "up from the camera's top edge, over the cheek bosses, down between the cheeks in front of the plate's front edge, aft under the plate below the strap, round the rear tongue, a fold under the MaixCAM into its connector"},
       "leads": {"route_mm_each": round(ob.path_len(wire_pts), 1), "power": "flight board 5 V pad through the second 1N5817 (FRONTIER 6.2)",
                 "xiao_pads": {"TX": "D8 (GPIO7) through 1 kOhm", "RX": "D9 (GPIO8) through 1 kOhm", "GND": "common"}, "baud": 460800},
       "camera_sweep": sweep, "camera_field": fov, "tray_fit": tray_fit, "maixcam_fit": mxc_fit, "ffc_fit": ffc_fit, "lead_fit": wire_fit,
       "tray_pilots_on_frame_holes": hole_ok, "stl_gate": gate, "adapter_print_face_flat": bed_face < 1e-6,
       "pieces": {"vision_tray": len(TRAY.Solids), "vision_cam_adapter": len(ADP.Solids)}, "valid": TRAY.isValid() and ADP.isValid(),
       "cg": {"thrust_centre": [0, 0], "tol_mm": P["vision_cg_tol"], "cases": cgs,
              "camera_mass_sensitivity_mm_per_g (calc)": round(cm(CAMG)[0] / m0, 3)},
       "mass_table": "out/mass_table.json", "auw_g (est)": round(m0, 2), "auw_with_rear_range_g (est)": round(m_r, 2),
       "auw_check_g (frame.py floor check)": P["auw_check_g"]}
fails = []
for deg, s in sweep.items():
    if s["overlap_frame_mm3"] > TOL or s["adapter_to_frame"] < 0.15: fails.append(f"camera adapter hits the frame at {deg} deg")
    if min(s["to_canopy"], s["to_aio"], s["to_cell"], s["to_elrs_antenna"], s["to_guards"]) < 0.5:
        fails.append(f"camera or adapter within 0.5 mm of canopy / board / cell / antenna / guard at {deg} deg")
    if s["overlap_front_range_mm3"] > TOL or s["to_front_range"] < 0.3: fails.append(f"camera within 0.3 mm of the front range bracket at {deg} deg")
    if s["to_inflow"] < 0.3 or s["to_props"] < 2.0: fails.append(f"camera in a prop inflow at {deg} deg")
    if s["to_driver_path"] < 0.5: fails.append(f"camera blocks the M2 driver at {deg} deg")
for deg, f in fov.items():
    if f["blocked_pct"] > 0.0: fails.append(f"camera field sees the aircraft at {deg} deg ({f['blocked_pct']} %)")
if tray_fit["overlap_frame_mm3"] > TOL: fails.append("tray overlaps the frame")
if min(tray_fit[k] for k in ("canopy", "aio", "xiao", "flow", "cell70", "elrs_antenna", "xt30", "cell_leads", "capacitor", "to_guards")) < 0.5: fails.append("tray within 0.5 mm of a part")
if tray_fit["strap"] < 0.3 or tray_fit["feet"] < 0.5: fails.append("tray within 0.3 mm of the strap or 0.5 of a foot")
if min(tray_fit["to_inflow"], mxc_fit["to_inflow"], tray_fit["to_downwash"], mxc_fit["to_downwash"]) < 0.5 or min(tray_fit["to_props"], mxc_fit["to_props"]) < 2.0:
    fails.append("tail fin in a rotor inflow or downwash cylinder, or near a prop")
if mxc_fit["overlap_tray_mm3"] > TOL or mxc_fit["frame"] < 0.5 or mxc_fit["to_guards"] < 1.0 or mxc_fit["strap"] < 0.5 or mxc_fit["canopy"] < 1.0:
    fails.append("MaixCAM fit (tray, frame, guards, strap or canopy)")
if ffc_fit["overlap_frame_mm3"] > TOL or ffc_fit["overlap_tray_mm3"] > TOL or ffc_fit["overlap_adapter_mm3"] > TOL or ffc_fit["overlap_front_range_mm3"] > TOL:
    fails.append("camera cable through a rigid part")
if min(ffc_fit["to_xiao"], ffc_fit["to_flow"], ffc_fit["to_feet"]) < 0.3 or min(ffc_fit["to_aio"], ffc_fit["to_canopy"]) < 0.5: fails.append("camera cable on the XIAO / flow / feet / board / canopy")
if wire_fit["overlap_frame_mm3"] > TOL or wire_fit["overlap_tray_mm3"] > TOL or wire_fit["overlap_maixcam_mm3"] > TOL: fails.append("MaixCAM leads through a rigid part")
if min(wire_fit["to_flow"], wire_fit["to_aio"], wire_fit["to_canopy"], wire_fit["to_feet"], wire_fit["to_strap"]) < 0.3: fails.append("MaixCAM leads on the flow / board / canopy / feet / strap")
if not hole_ok: fails.append("tray pilots do not line up with the frame holes")
if not all(g["solid"] and not g["non_manifold"] for g in gate.values()): fails.append("STL gate")
if rep["pieces"] != {"vision_tray": 1, "vision_cam_adapter": 1} or not rep["valid"]: fails.append("tray / adapter not one valid solid each")
if not rep["adapter_print_face_flat"]: fails.append("adapter has no flat print face")
for k, c in cgs.items():
    if c["cg_xy_off_mm"] > P["vision_cg_tol"]: fails.append(f"CG {c['cg_xy_off_mm']} mm from the thrust centre ({k})")
if m_r > P["auw_check_g"]: fails.append("all-up mass over auw_check_g: frame.py's floor check used a lighter aircraft")
# tray screws: M1.4 x 5 up through the rear tongue into the pad bosses; the pilot must be open over the screw's length
scr_block = sum(TRAY.common(Part.makeCylinder(0.55, ob.TRAY_SCREW_L - T, V(hx, hy, T))).Volume for hx, hy in P["vision_tray_hole_xy"])
rep["tray_screws"] = {"screw": "M1.4 x 5 self-tapper, 2 off (est)", "engagement_in_tray_mm (calc)": round(ob.TRAY_SCREW_L - T, 2),
                      "pilot_depth_above_tongue_mm": round(ob.BOSS_TOP - ob.BOSS_TOP_GAP - T, 2), "boss_d_mm": 2 * ob.BOSS_R,
                      "material_in_the_screw_path_mm3": round(scr_block, 3)}
if scr_block > 0.01 or ob.BOSS_TOP - ob.BOSS_TOP_GAP < ob.TRAY_SCREW_L:
    fails.append("a tray screw's path is blocked or its pilot is shorter than the screw")
bbx = lambda q: [round(q.BoundBox.XLength, 2), round(q.BoundBox.YLength, 2), round(q.BoundBox.ZLength, 2)]
rep["bbox_in_place_mm (x, y, z; frame axes, camera at 0 deg)"] = {"vision_tray": bbx(TRAY), "vision_cam_adapter": bbx(ADP)}
rep["FAILS"] = fails
json.dump(rep, open(os.path.join(OUT, "checks_vision.json"), "w"), indent=1)
print("VISION_CHECKS", json.dumps({k: rep[k] for k in ("board_x", "clamped", "auw_g (est)", "auw_with_rear_range_g (est)", "FAILS")}))
print("CG", json.dumps(cgs))
