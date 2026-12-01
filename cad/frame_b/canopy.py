# PURSUIT-1 frame B v3.4: clip-on canopy over the 18650, with a "living light" line along its ridge.
#
#   freecadcmd canopy.py           after frame.py (reads params.json and out/frame_only.step)
#   FRAME_GUARD=ring FRAME_OUT=out_ring freecadcmd canopy.py      the same canopy checked against the ring-guard frame
#
# -> out/canopy_body.stl (matte black PLA), out/canopy_diffuser.stl (natural / clear PLA, same print, AMS slot 2),
#    out/canopy.stl (both, one solid, print orientation: the in-place part moved -11.0 in z), out/canopy.step,
#    render/asm3_canopy.stl (in place, frame axes, as asm3_frame.stl), the snap coupon (out/coupon_snap_body.stl,
#    coupon_snap_diffuser.stl, coupon_snap_stub.stl, and coupon_snap.stl in one colour, for PLATE_3),
#    out/checks_canopy.json (FAILS must be []).
#
# CHANGELOG
#   2026-11-22  as ordered: the cell axis from pod_locate.cell_seat_z() (bay_lift: the flight board's air path), so the
#     skirt, latch windows, slits and roof sit bay_lift higher (params moved with it) and the section is unchanged; the
#     straight body follows the shorter tabbed-cell length (cell_len_caps 65.8, AF-08); the camera sweep runs the GC4653
#     on its adapter and the front range bracket (onboard_parts.py); no VTX antenna with the Matrix 1S 4IN1 (aio_vtx
#     false: its ghost and the VTX element rules are skipped); the XT30 ghost carries the inline cell fuse; a material
#     option (canopy_material PLA or PETG, the TH-1 fallback) sets the mass and the snap force, and the report lists both
#     materials with their heat-deflection temperatures. Without the status light (status_light_fitted false) plates.py
#     prints out/canopy.stl in one material, and the snap coupon as out/coupon_snap.stl. Later the same day: the latch
#     nubs' underside at 18.4 (0.2 mm layer grid) gives a 0.6 mm float; FRAME_GUARD and FRAME_OUT check the same canopy
#     against the ring-guard frame (out_ring, MA-09) without touching the renders.
#   v3.4 2026-11-21  review closure (CHANGES_v34.md): slit tops 21.5 to 24.0 (still under the 25.07 shoulder, far from the
#     strap notch), so each snap tab is about 10.5 long; gussets end saddle_pad_t - gusset_pad_preload - latch float
#     (1.0 - 0.2 - 0.5 = 0.3) off the cell, so a 1 mm foam pad under each gusset is still preloaded with the canopy at its
#     upper latch stop (the check expects that gap); the print STLs (canopy.stl, canopy_body.stl, coupon_snap_body.stl)
#     carry sacrificial tie bars 0.4 tall (two layers) across every slit, vent and strap notch at the skirt, snipped after
#     printing (canopy.step and the render are the canopy as used, without them); the XT30 pair, the 30 mm positive lead
#     and the far-end lead (pod_locate.lead_paths) replace the BT2.0 lead ghost and are checked against the canopy, guards,
#     rotor downwash cylinders and the strap; 10 LEDs at 5.0 pitch (same 50 mm strip).
#   v3.3e 2026-11-19  snap tabs 5.2 wide round a 3.2 window, so each ligament is 1.0 (two lines or more, asserted);
#     window bottom lowered to z 12.8 (0.5 under the nub); the eight hold-down pads replaced by 45 deg gussets that
#     grow from the flank to a tip on the cell (no layer starts in mid-air); the clear band runs over the LED strip
#     (y -33.3 to 16.7, LED 1 under clear) with a natural wedge under the roof each side so the black prints onto
#     natural; snap coupon added; checks that could not fail rewritten (gussets must touch the cell, shell must clear it).
#     Later the same day: the strap stays with the canopy on. The roof lines are tangent to the cell radius + 0.3 + strap_t
#     (whole roof, so the top stays one unbroken surface: 1.7 mm taller, same width), the LED shelf sits 0.3 over the
#     strap, and each flank has a notch open from the skirt where the strap passes (strap_w + 0.6 wide, up to 0.25 over
#     the strap, below the shoulder), so the canopy drops onto a strapped cell. Check: strap path to canopy >= 0.2.
#
# SHAPE (v2, 2026-11-18): a smooth ridge pod lying across the frame (along y, over the cell). Section: straight 0.6 mm
# flanks from the skirt (z 11.0) into a soft shoulder, a 45 deg roof and a rounded ridge (inner radius 3.0, outer 3.6).
# The roof clears the strap wrapped over the cell (R_roof = cell + canopy_clear + strap_t); the flanks clear the cell.
# The 45 deg roof lets it print skirt-down with no supports. The top and shoulders are one unbroken surface end to end;
# the glowing ridge strip is the only feature on top. Ends: elliptical domes (7 mm) made by shrinking the section
# uniformly about the skirt centreline, so the 45 deg roof stays 45 deg and the caps flow out of the flanks and roof.
# Cooling stays out of sight: notches in the bottom skirt edge (intake front +x, exhaust rear -x) and the open
# undersides of the end domes. Walls are one 0.6 mm line (Bambu arachne lays a single 0.6 line; checked on a test tube);
# the dome tips are 0.8. v3.4: tie bars close the skirt at every opening in print, so plates.py gives it an outer brim.
#
# RETENTION: four snap windows in the flanks (y +-19, z 12.8 to 14.2) between pairs of slits (tops at z 24.0 since v3.4,
# below the shoulder), so each is a 5.2 mm tab that flexes 0.45 mm outward over a nub on the frame's latch arm (frame.py
# canopy_receivers). The nub underside is flat, so pulling the canopy does not release it; to remove, lift each tab's
# bottom edge outward with a thumbnail. The strap stays: the canopy is a cover and secondary retention (the build keeps
# the strap until a canopy drop test passes). Fit the strap first, then press the canopy down: the strap passes through
# the two flank notches and under the raised roof. Eight 45 deg gussets under the roof (y +-8, +-24, outside the strap
# band) end 0.3 off the cell and press a 1 mm foam pad onto it (v3.4); the frame's end stops hold the cell in y.
#
# LIGHT (read by the firmware):
#   LED type   : WS2812B-2020 (or SK6805-2020), on a 4 mm FPC strip, 200 LEDs/m (5 mm pitch), 10 LEDs
#   LED count  : 10 at 5.0 mm pitch (50 mm), LED 1 at the -y end (the lead end), data flows towards +y
#   Wiring     : 3 wires, run down inside the -y end dome and out its open underside beside the XT30 positive lead, to a JST-SH 1.0 3-pin
#                in-line pair that sits in the frame cradle at (+x, -y). Pin order on the plug, pin 1 to 3:
#                1 = +V (about 4.3 V), 2 = DATA (into LED 1 DIN), 3 = GND
#   Supply     : about 4.3 V (AIO 5 V through a diode, 1N4001, so the XIAO's 3.3 V data meets VIH); the diode lives on
#                the body side (in the frame-side lead before the JST-SH), nothing but the strip is in the canopy;
#                10 x 2020 at full white is about 10 x 12 mA x 3 = 0.36 A; firmware should cap
#                brightness. The diffuser is 0.6 mm of natural PLA about 2.3 mm above the LED tops: at 5.0 mm pitch the line
#                reads as soft beads, not continuous (continuous needs a pitch near 2 to 3 mm); the -y end stop's lead
#                slot (frame.py) passes the 3 wires from the dome underside to the cradle
# The strip lies on a black shelf 0.3 mm above the strap over the cell top (air gap), under the clear ridge strip.
import json, math, os, sys
import FreeCAD as App, Part, MeshPart
from FreeCAD import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pod_locate as pl                                    # noqa: E402  the shared strap path
import onboard_parts as ob                                 # noqa: E402  camera, adapter, front range bracket

HERE = os.path.dirname(os.path.abspath(__file__))
P = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
OUT = os.environ.get("FRAME_OUT", os.path.join(HERE, "out"))   # FRAME_GUARD=ring FRAME_OUT=<dir>: checks against the ring frame
if os.environ.get("FRAME_GUARD"):
    P["guard_type"] = os.environ["FRAME_GUARD"]
RENDER = not os.environ.get("FRAME_OUT")                        # the renders stay those of the default (lip-duct) build
T = P["plate_t"]
rc = P["batt_w"] / 2
z0 = pl.cell_seat_z(P) + rc                               # cell axis height (24.4 with bay_lift 5.0)
Wi = rc + P["canopy_clear"]                                # inner half-width at the flanks
tw = P["canopy_wall"]
th = math.radians(P["canopy_roof_deg"])
z_sk = P["canopy_skirt_z"]
# inner roof: lines at th from horizontal tangent to the clearance circle (r Wi about the cell axis)
R_roof = Wi + P["strap_t"]                                 # the roof clears the strap wrapped over the cell by canopy_clear
z_ap = z0 + R_roof / math.cos(th)                          # sharp inner apex
z_sh = z_ap - Wi * math.tan(th)                            # where the roof line meets the flank x = Wi
Lc = P["cell_len_caps"] / 2
Y1 = Lc + P["canopy_end_clear"]                            # where the straight body ends and the end domes start
Ld = P["canopy_dome_len"]
CY = pl.cell_y(P)                                          # the canopy is built about the cell and moved CY along y at the end;
                                                           # the strap stays on the frame centreline (local y = -CY)


def face_xz(pts):
    return Part.Face(Part.makePolygon([V(x, 0, z) for x, z in pts] + [V(pts[0][0], 0, pts[0][1])]))


def soften(face, r):
    """Round the convex corners of a plan face by r (offset in, offset out)."""
    return face.makeOffset2D(-r, join=0).makeOffset2D(r, join=0)


inner_sharp = face_xz([(-Wi, z_sk - 5), (Wi, z_sk - 5), (Wi, z_sh), (0, z_ap), (-Wi, z_sh)])
# FreeCAD offsets need the face in a plane; ours is in XZ: rotate to XY, offset, rotate back
def in_xy(f):
    g = f.copy(); g.rotate(V(0, 0, 0), V(1, 0, 0), 90); return g
def back_xz(f):
    g = f.copy(); g.rotate(V(0, 0, 0), V(1, 0, 0), -90); return g


inner_xy = soften(in_xy(inner_sharp), P["canopy_apex_r_in"])
outer_xy = inner_xy.makeOffset2D(tw, join=0)
inner_f, outer_f = back_xz(inner_xy), back_xz(outer_xy)
above = lambda zmin: face_xz([(-40, zmin), (40, zmin), (40, 80), (-40, 80)])
outer_sec = outer_f.common(above(z_sk)).Faces[0]           # bottom edge on the skirt plane
inner_sec = inner_f.common(above(z_sk - 1.0)).Faces[0]     # runs through the skirt (open bottom)


def dome(sec, y1, L, sgn, zc, n=12, phi_max=84.0):
    """v2 end cap: the section shrinks uniformly about (0, zc) along an ellipse, so the 45 deg roof stays 45 deg
    (prints lip-up) and the cap flows out of the flanks and the roof as one smooth surface."""
    ws = []
    for k in range(n + 1):
        phi = math.radians(phi_max) * k / n
        w = sec.OuterWire.copy(); w.scale(math.cos(phi), V(0, 0, zc)); w.translate(V(0, sgn * (y1 + L * math.sin(phi)), 0))
        ws.append(w)
    return Part.makeLoft(ws, True, False)


def body_of(sec, L, zc, extra=0.0):
    mid = sec.extrude(V(0, 2 * Y1 + 2 * extra, 0)); mid.translate(V(0, -Y1 - extra, 0))
    return mid.fuse([dome(sec, Y1, L, 1, zc), dome(sec, Y1, L, -1, zc)]).removeSplitter()


outer = body_of(outer_sec, Ld, z_sk)
inner = body_of(inner_sec, Ld - P["canopy_dome_tip_wall"], z_sk - 1.0)
Ye_o = outer.BoundBox.YMax
shell = outer.cut(inner).common(Part.makeBox(60, 2 * Ye_o + 10, 60, V(-30, -Ye_o - 5, z_sk)))

# ---- hold-down gussets: a 45 deg strip under the roof at each PAD_Y, rising inward from the flank to a tip on the
# cell. The lower face is the 45 deg line tangent to the cell radius + G_GAP (v3.4, the foam pad), parallel to the roof, and the
# gusset grows from the flank wall layer by layer when printed skirt-down: no layer starts in mid-air.
z_top_cell = z0 + rc
FLOAT = P["latch_nub_z0"] - P["latch_win_z0"]             # the canopy rises this far before the window meets the nub
G_GAP = P["saddle_pad_t"] - P["gusset_pad_preload"] - FLOAT  # v3.4: gusset tip off the cell, seated (0.3)
r_t = rc + G_GAP
xT, zT = r_t * math.sin(th), z0 + r_t * math.cos(th)       # tangent point: the gusset tip on the cell
c_t = xT + zT                                              # lower face: x + z = c_t (45 deg)
PAD_Y = (-27.0, -8.0 - CY, 8.0 - CY, 27.0)                 # the two inner gussets beside the strap, wherever it is; the end
                                                           # pair outside the latch tabs at latch_y
pads = []
for yp in PAD_Y:
    for sx in (-1, 1):
        xo = Wi + tw / 2                                   # into the flank wall, so the gusset fuses to it
        gus = face_xz([(sx * xo, c_t - xo), (sx * xT, zT), (sx * xT, zT + 8.0), (sx * xo, zT + 8.0)])
        pad = gus.extrude(V(0, 1.0, 0)); pad.translate(V(0, yp - 0.5, 0))
        pads.append(pad.common(inner))

# ---- v3.4 tie bars for printing: 0.4 tall (two layers) across every opening in the flank at the skirt, snipped after
# printing, so the skirt's first layers are one closed loop (outer brim, plates.py) and no tab starts as a free column
TIE_H = 0.4


def tie_bars(spans):
    out = []
    for y0, y1 in spans:
        b = Part.makeBox(tw, y1 - y0 + 0.6, TIE_H, V(Wi, y0 - 0.3, z_sk))
        out += [b, b.mirror(V(0, 0, 0), V(1, 0, 0))]
    return out


# ---- light channel: black shelf above the cell, LED strip on it, natural-PLA diffuser in the ridge
z_floor0 = z_top_cell + P["strap_t"] + P["light_floor_gap"]   # over the strap, with light_floor_gap to spare
z_floor1 = z_floor0 + P["light_floor_t"]
y_led0 = -Y1                                               # shelf runs from the -y end (the strip slides in from the dome)
y_led1 = y_led0 + P["led_count"] * P["led_pitch"] + 4.0
shelf = Part.makeBox(2 * Wi, y_led1 - y_led0, P["light_floor_t"], V(-Wi, y_led0, z_floor0)).common(inner)
led_strip = Part.makeBox(P["led_strip_w"], P["led_count"] * P["led_pitch"], P["led_h"],
                         V(-P["led_strip_w"] / 2, y_led0 + 2.0, z_floor1))

body = shell.fuse(pads + [shelf])

# ---- latch windows + slits (four), vents
LINE = 0.42                                                # one extrusion line (0.4 nozzle)
lig = (P["latch_tab_w"] - P["latch_win_w"]) / 2           # tab material each side of the window
assert lig >= 2 * LINE, f"latch ligament {lig:.2f} mm is under two lines ({2 * LINE:.2f} mm)"
cuts = []
xw0, xw1 = Wi - 0.5, Wi + tw + 1.0                       # through the +x flank wall; mirrored for -x
plus = []
latch_cuts = {}
for sy in (-1, 1):
    yc = sy * P["latch_y"]
    lc = [Part.makeBox(xw1 - xw0, P["latch_win_w"], P["latch_win_z1"] - P["latch_win_z0"], V(xw0, yc - P["latch_win_w"] / 2, P["latch_win_z0"]))]
    for dy in (-1, 1):
        yy = yc + dy * (P["latch_tab_w"] / 2 + P["latch_slit_w"] / 2) - P["latch_slit_w"] / 2
        lc.append(Part.makeBox(xw1 - xw0, P["latch_slit_w"], P["latch_slit_top"] - z_sk + 1, V(xw0, yy, z_sk - 1)))
        lc.append(Part.makeCylinder(P["latch_slit_w"] / 2 + 0.15, xw1 - xw0, V(xw0, yy + P["latch_slit_w"] / 2, P["latch_slit_top"]), V(1, 0, 0)))   # round slit end
    latch_cuts[sy] = lc
    plus += lc
vents = []
# v2 cooling, out of sight: short notches in the bottom skirt edge, intake on the front (+x) flank, exhaust on the rear
# (-x); the end domes are open underneath too
for yv in P["skirt_vent_y"]:
    for sy in (-1, 1):
        vents.append(Part.makeBox(xw1 - xw0, P["skirt_vent_w"], P["skirt_vent_h"] + 1.0, V(xw0, sy * yv - P["skirt_vent_w"] / 2, z_sk - 1.0)))
plus += vents
# strap notches: open from the skirt, strap_w + 0.6 wide, up to 0.3 over where the strap crosses the flank, so the canopy
# drops onto a strapped cell
STRAP = pl.strap_path(P)
STRAP_L = STRAP.copy(); STRAP_L.translate(V(0, -CY, 0))     # the strap in the canopy's own frame
z_strap_flank = STRAP.common(Part.makeBox(tw, 60, 60, V(Wi, -30, 0))).BoundBox.ZMax   # where it passes the flank wall
hw_n = P["strap_w"] / 2 + 0.3
local = body.common(Part.makeBox(30, 2 * hw_n + 4, 40, V(0, -hw_n - 2 - CY, z_sk - 1)))      # the +x flank by the strap
z_n = z_strap_flank + 0.3
for _ in range(20):                                        # raise the notch top until the strap clears by 0.25
    notch = Part.makeBox(xw1 - xw0, 2 * hw_n, z_n - (z_sk - 1), V(xw0, -hw_n - CY, z_sk - 1))
    if local.cut(notch).distToShape(STRAP_L)[0] >= 0.25:
        break
    z_n += 0.1
plus.append(notch)
cuts += plus + [c.mirror(V(0, 0, 0), V(1, 0, 0)) for c in plus]
spans = [(sy * P["latch_y"] + dy * (P["latch_tab_w"] / 2 + P["latch_slit_w"] / 2) - P["latch_slit_w"] / 2,
          sy * P["latch_y"] + dy * (P["latch_tab_w"] / 2 + P["latch_slit_w"] / 2) + P["latch_slit_w"] / 2) for sy in (-1, 1) for dy in (-1, 1)]
spans += [(sy * yv - P["skirt_vent_w"] / 2, sy * yv + P["skirt_vent_w"] / 2) for yv in P["skirt_vent_y"] for sy in (-1, 1)]
spans += [(-hw_n - CY, hw_n - CY)]
BARS = tie_bars(spans)
body0 = body                                               # before the cuts (the snap coupon makes its own)
body = body.cut(Part.makeCompound(cuts)).removeSplitter()

# ---- diffuser: the ridge band |x| <= diffuser_w / 2 through the wall, over the LED strip's length (LED 1 to LED 10), plus
# a natural wedge under the roof each side, from 0.3 under the band to diffuser_flange_w past it. The wedge underside
# rises inward at diffuser_flange_deg (30) from where it meets the roof, so it grows out of the black wall a fraction of
# a line per layer (no layer of it hangs in air), and the black roof then prints onto natural PLA over a real layer area
# instead of only meeting it at a vertical seam. It is thickest (about 0.3) at the band edge and stays 0.2 or more clear of
# the LED strip (checked).
y_d0, L_d = y_led0 + 2.0, P["led_count"] * P["led_pitch"]
z_d0 = z_floor1 + P["led_h"] + 0.2
band = Part.makeBox(P["diffuser_w"], L_d, 20, V(-P["diffuser_w"] / 2, y_d0, z_d0))
R_ap = P["canopy_apex_r_in"]; zc_ap = z_ap - R_ap * math.sqrt(2)


def z_in(x):
    """Inner roof surface height at x (rounded apex, then the 45 deg roof line)."""
    x = abs(x)
    return zc_ap + math.sqrt(R_ap ** 2 - x ** 2) if x <= R_ap * math.sin(th) else z_ap - x


fw, fa = P["diffuser_flange_w"], math.radians(P["diffuser_flange_deg"])
x_f0, x_J = P["diffuser_w"] / 2 - 0.3, P["diffuser_w"] / 2 + fw
xs_ = [x_f0 + (x_J - x_f0) * k / 24 for k in range(25)]
flanges = []
for sx in (-1, 1):
    top = [(sx * x, z_in(x) + 0.3) for x in xs_]                                     # 0.3 into the wall, trimmed below
    bot = [(sx * x, z_in(x_J) + (x_J - x) * math.tan(fa)) for x in reversed(xs_)]
    fl = face_xz(top + bot).extrude(V(0, L_d, 0)); fl.translate(V(0, y_d0, 0))
    flanges.append(fl.common(inner))                                                  # only the part under the roof
diff = body.common(band).fuse(flanges).removeSplitter()
black = body.cut(band).removeSplitter()
whole = black.fuse(diff).removeSplitter()
if not whole.isValid():
    whole.fix(1e-4, 1e-4, 1e-4)
black_p = black.fuse(BARS).removeSplitter()               # as printed (tie bars on)
whole_p = black_p.fuse(diff).removeSplitter()
for sh_ in [whole, black, diff, black_p, whole_p, shell, shelf, led_strip] + pads + flanges:   # in place: with the cell
    sh_.translate(V(0, CY, 0))

# ---- snap coupon (PLATE_3): a 25 mm section round the -y latch with only the +x tab, in the same two colours, and a
# stub of the frame's latch arm and nub on a small base. Pass: 10 snap cycles with no crack at the tab root or the
# window ligaments, and the ridge (black over natural) survives spreading the flanks 1 mm by hand.
yq = -P["latch_y"]
cpn_box = Part.makeBox(60, 25.0, 60, V(-30, yq - 12.5, z_sk - 1))
cbody = body0.cut(Part.makeCompound(latch_cuts[-1] + vents + [v.mirror(V(0, 0, 0), V(1, 0, 0)) for v in vents])).common(cpn_box).removeSplitter()
cpn_diff = cbody.common(band).fuse([f_.common(cpn_box) for f_ in flanges]).removeSplitter()
cpn_black = cbody.cut(band).removeSplitter()
cpn_black_p = cpn_black.fuse([b_.common(cpn_box) for b_ in BARS]).removeSplitter()   # the canopy's tie bars, as printed
xa0, xa1, ha = P["latch_arm_x0"], P["latch_arm_x1"], P["latch_arm_w"] / 2
stub_base = Part.makeBox(xa1 + 3.0 - (xa0 - 3.0), 12.0, T, V(xa0 - 3.0, yq - 6.0, 0))
stub_arm = Part.makeBox(xa1 - xa0, 2 * ha, P["latch_arm_top"] - T, V(xa0, yq - ha, T)).cut(
    Part.makeCylinder(rc + P["canopy_clear"], 40, V(0, yq - 20, z0), V(0, 1, 0)))
nprof = [(xa1, P["latch_nub_z0"]), (xa1 + P["latch_nub_proud"], P["latch_nub_z0"]), (xa1 + P["latch_nub_proud"], P["latch_nub_z0"] + P["latch_nub_flat"]), (xa1, P["latch_nub_z1"])]
stub_nub = Part.Face(Part.makePolygon([V(x, yq - ha, z) for x, z in nprof] + [V(nprof[0][0], yq - ha, nprof[0][1])])).extrude(V(0, 2 * ha, 0))
stub = stub_base.fuse([stub_arm, stub_nub]).removeSplitter()

# ---- exports
MAT = P.get("canopy_material", "PLA")
MATS = P.get("materials", {"PLA": {"rho": P["rho"], "e_mpa": 3000.0, "hdt_c": 54.0}})
rho = MATS[MAT]["rho"] * 1e-3


def stl(shape, path):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1)
    m.write(path)
    return {"solid": m.isSolid(), "non_manifold": m.hasNonManifolds(), "facets": m.CountFacets}


asm = os.path.join(HERE, "render", "asm3_canopy.stl")
gate = {"asm3_canopy.stl": stl(whole, asm)} if RENDER else {}
if RENDER:
    stl(STRAP, os.path.join(HERE, "render", "asm3_strap.stl"))   # the strap path, in place, for the render
dz = -whole_p.BoundBox.ZMin
for nm, shp in (("canopy", whole_p), ("canopy_body", black_p), ("canopy_diffuser", diff)):
    s_ = shp.copy(); s_.translate(V(0, 0, dz)); gate[nm + ".stl"] = stl(s_, os.path.join(OUT, nm + ".stl"))
Part.makeCompound([black, diff]).exportStep(os.path.join(OUT, "canopy.step"))
dzc = -cpn_black_p.BoundBox.ZMin                            # the coupon prints skirt-down like the canopy
for nm, shp in (("coupon_snap_body", cpn_black_p), ("coupon_snap_diffuser", cpn_diff)):
    s_ = shp.copy(); s_.translate(V(0, 0, dzc)); gate[nm + ".stl"] = stl(s_, os.path.join(OUT, nm + ".stl"))
gate["coupon_snap_stub.stl"] = stl(stub, os.path.join(OUT, "coupon_snap_stub.stl"))
s_ = cpn_black_p.fuse(cpn_diff).removeSplitter(); s_.translate(V(0, 0, dzc))     # one colour, when the status light is not fitted
gate["coupon_snap.stl"] = stl(s_, os.path.join(OUT, "coupon_snap.stl"))

# ---- clearance checks against the real frame and the bought-part ghosts
F = Part.read(os.path.join(OUT, "frame_only.step")); B = max(F.Solids, key=lambda q: q.Volume)
z_p = T + P["motor_seat_h"] + P["prop_above_seat"]
r_m = P["wb"] / 2
MOT = [(r_m * math.cos(math.radians(a)), r_m * math.sin(math.radians(a)), math.radians(a)) for a in (45, 135, 225, 315)]
GAP = P["lipduct_tip_gap"] if P.get("guard_type", "lipduct") == "lipduct" else P["tip_gap"]
Rg = P["prop_d"] / 2 + GAP + P["lipduct_rl"] + 0.8 if P.get("guard_type", "lipduct") == "lipduct" else P["prop_d"] / 2 + GAP + P["wall"]
z_lip = z_p + P["lipduct_throat_above"] + P["lipduct_rl"]
disks = [Part.makeCylinder(P["prop_d"] / 2, 3.0, V(mx, my, z_p - 1.5)) for mx, my, a in MOT]
inflow = [Part.makeCylinder(Rg, 60, V(mx, my, z_lip)) for mx, my, a in MOT]          # air drawn in above each lip
ys0, ys1 = pl.end_stop_y(P)                               # v3.4: the cell end stops (frame.py), kept out of the guard zone
stop_boxes = [Part.makeBox(28.2, ys1 - ys0, 30, V(-14.1, sy * (ys0 + ys1) / 2 + CY - (ys1 - ys0) / 2, -1)) for sy in (-1, 1)]
stops = Part.makeCompound([B.common(b_) for b_ in stop_boxes])
guards = Part.makeCompound([B.common(Part.makeCylinder(Rg + 1.5, 40, V(mx, my, -5)).cut(Part.makeCylinder(P["prop_d"] / 2, 50, V(mx, my, -10))))
                            .cut(Part.makeCompound(stop_boxes)) for mx, my, a in MOT])
cell = Part.makeCylinder(rc, P["cell_l"], V(0, -P["cell_l"] / 2 + CY, z0), V(0, 1, 0))
cell70 = Part.makeCylinder(rc, P["cell_len_caps"], V(0, -Lc + CY, z0), V(0, 1, 0))
z_b = T + P["standoff_h"]; ao = P["aio_outline"]
aio = Part.makeBox(ao, ao, 1.0, V(-ao / 2, -ao / 2, z_b)).fuse(Part.makeBox(ao - 2, ao - 2, 2.5, V(-ao / 2 + 1, -ao / 2 + 1, z_b + 1.0)))
hp = P["aio_pitch"] / 2
dampers = Part.makeCompound([Part.makeCylinder(1.7, 1.6, V(sx * hp, sy * hp, z_b - 0.3)) for sx in (-1, 1) for sy in (-1, 1)])


def rod(p0, p1, r):
    a, b = V(*p0), V(*p1); return Part.makeCylinder(r, (b - a).Length, a, b - a)


LP = pl.lead_paths(P); r_ld = P["cell_lead_d"] / 2          # v3.4: XT30 pair and the cell leads (frame.py checks them on the frame)
far_lead, pos_lead, xt = pl.rod_path(LP["far"], r_ld), pl.rod_path(LP["pos"], r_ld), pl.xt30(P)
downwash = [Part.makeCylinder(Rg, z_p + 30.0, V(mx, my, -30.0)) for mx, my, a in MOT]   # prop plane down, the inflow radius
vtx_ant, vtx_el = pl.vtx_ghost(P)                         # v3.4: both antennas from params (vtx_ant, elrs_ant), one source
elrs_ant, elrs_el = pl.elrs_ghost(P)
xiao = Part.makeBox(P["xiao_l"], P["xiao_w"], 3.5, V(-P["xiao_l"] / 2, -P["strap_len"] / 2 - 0.6 - P["xiao_w"], -3.5 - P.get("tape_t", 0.0)))   # as frame.py
XP, ZP = P["cam_pivot_x"], P["cam_pivot_z"]
cam0 = Part.makeCompound([ob.gc4653(), ob.cam_adapter()])          # the GC4653 on its adapter, turned about the pivot
tof_f = Part.makeCompound([ob.tof_front_bracket(), ob.tof_front_module()])
driver = Part.makeCompound([rod((XP, s * (P["cam_w"] / 2 + P["cam_cheek_t"]), ZP), (XP, s * 80.0, ZP), 1.0) for s in (-1, 1)])   # straight driver path


def gap(a, b):
    return round(a.distToShape(b)[0], 2)


def ov(a, b):
    return round(a.common(b).Volume, 3)


tilt = {}
for deg in (0, 5, 10, 15, 20):
    c = cam0.copy(); c.rotate(V(XP, 0, ZP), V(0, 1, 0), -deg); tilt[str(deg)] = gap(c, whole)
# snap tab: cantilever from the slit tops to the window, pushed out by the nub
L_tab = P["latch_slit_top"] - (P["latch_win_z0"] + P["latch_win_z1"]) / 2
delta = (P["latch_arm_x1"] + P["latch_nub_proud"]) - Wi + 0.05
eps = 1.5 * tw * delta / L_tab ** 2
I_tab = P["latch_tab_w"] * tw ** 3 / 12
F_tab = 3 * MATS[MAT]["e_mpa"] * I_tab * delta / L_tab ** 3
gus = Part.makeCompound(pads)
led_y = [y_led0 + 2.0 + P["led_pitch"] * (k + 0.5) + CY for k in range(P["led_count"])]       # LED centres, LED 1 at the -y end
gus_up = gus.copy(); gus_up.translate(V(0, 0, FLOAT))       # canopy at its upper latch stop
slit_top_z = P["latch_slit_top"] + P["latch_slit_w"] / 2 + 0.15
slit_min_y = min(abs(sy * P["latch_y"] + dy * (P["latch_tab_w"] / 2 + P["latch_slit_w"] / 2) + CY) for sy in (-1, 1) for dy in (-1, 1)) - P["latch_slit_w"] / 2 - 0.15
mass = {"canopy_total_g": round(whole.Volume * rho, 2), "black_body_g": round(black.Volume * rho, 2), "diffuser_g": round(diff.Volume * rho, 3),
        "light_printed_parts_g": round((diff.Volume + shelf.Volume) * rho, 3)}
rep = {"design": "as ordered 2026-11-22", "material": MAT, "section": {"inner_half_width": round(Wi, 2), "skirt_z": z_sk, "shoulder_z": round(z_sh, 2), "inner_apex_z": round(z_ap, 2),
                   "outer_top_z": round(whole.BoundBox.ZMax, 2), "length_y": round(whole.BoundBox.YLength, 2),
                   "width_x": round(whole.BoundBox.XLength, 2), "roof_deg": P["canopy_roof_deg"]},
       "mass_g": mass, "pieces": {"whole": len(whole.Solids), "black": len(black.Solids), "diffuser": len(diff.Solids)},
       "valid": whole.isValid(), "stl_gate": gate,
       "clearance_mm": {"to_frame": gap(whole, B), "to_guards": gap(whole, guards), "to_inflow_above_lips": round(min(gap(whole, f) for f in inflow), 2),
                        "to_prop_disks": round(min(gap(whole, d) for d in disks), 2), "to_cell_65": gap(whole, cell),
                        "to_cell_70_caps": gap(whole, cell70), "led_strip_to_cell": gap(led_strip, cell70),
                        "to_board": gap(whole, aio), "to_dampers": gap(whole, dampers), "to_xt30": gap(whole, xt), "to_end_stops": gap(whole, stops),
                        "to_pos_lead": gap(whole, pos_lead), "to_far_lead": gap(whole, far_lead),
                        "to_vtx_antenna": gap(whole, vtx_ant) if vtx_ant is not None else None, "to_elrs_antenna": gap(whole, elrs_ant),
                        "to_front_range_bracket": gap(whole, tof_f),
                        "to_camera_sweep_0_20": tilt, "to_cam_screw_driver_path": gap(whole, driver)},
       "overlap_mm3": {"frame": ov(whole, B), "guards": ov(whole, guards), "inflow": round(sum(ov(whole, f) for f in inflow), 3),
                       "cell70": ov(whole, cell70), "led_strip": ov(led_strip, whole), "xt30": ov(whole, xt),
                       "pos_lead": ov(whole, pos_lead), "far_lead": ov(whole, far_lead)},
       "strap": {"t_w_mm (MEASURE)": [P["strap_t"], P["strap_w"]], "to_canopy_mm": gap(STRAP, whole), "overlap_mm3": ov(STRAP, whole),
                 "to_led_strip_mm": gap(STRAP, led_strip), "to_gussets_mm": gap(STRAP, Part.makeCompound(pads)),
                 "crosses_flank_up_to_z": round(z_strap_flank, 2), "notch_top_z": round(z_n, 2), "shoulder_z": round(z_sh, 2),
                 "roof_clearance_radius_mm": round(R_roof, 2)},
       "hold_down": {"gusset_tip_xz": [round(xT, 2), round(zT, 2)], "gussets_to_cell_mm": gap(gus, cell70),
                     "expected_gap_mm": round(G_GAP, 3), "pad_t_mm (MEASURE)": P["saddle_pad_t"], "latch_float_mm": round(FLOAT, 2),
                     "gussets_to_cell_at_upper_stop_mm": gap(gus_up, cell70),
                     "pad_preload_at_upper_stop_mm": round(P["saddle_pad_t"] - gus_up.distToShape(cell70)[0], 3),
                     "pad_preload_seated_mm": round(P["saddle_pad_t"] - gus.distToShape(cell70)[0], 3),
                     "shell_to_cell_mm": gap(shell, cell70), "gussets_overlap_cell_mm3": ov(gus, cell70)},
       "latch": {"ligament_each_side_mm": round(lig, 2), "two_lines_mm": 2 * LINE, "window_z": [P["latch_win_z0"], P["latch_win_z1"]],
                 "margin_under_nub_mm": round(P["latch_nub_z0"] - P["latch_win_z0"], 2),
                 "slit_top_z": P["latch_slit_top"], "slit_end_under_shoulder_mm": round(z_sh - slit_top_z, 2),
                 "slits_to_strap_notch_y_mm": round(slit_min_y - hw_n, 2)},
       "diffuser": {"y_range": [round(y_d0 + CY, 2), round(y_d0 + L_d + CY, 2)], "led_centres_y": [round(v, 2) for v in led_y],
                    "led1_inside_band_mm": round(led_y[0] - y_d0 - CY, 2), f"led{P['led_count']}_inside_band_mm": round(y_d0 + L_d + CY - led_y[-1], 2),
                    "flange_w_deg": [fw, P["diffuser_flange_deg"]], "flange_to_led_mm": round(min(gap(f_, led_strip) for f_ in flanges), 2), "flange_mm3": round(sum(f_.Volume for f_ in flanges), 1)},
       "coupon": {"body_g": round(cpn_black.Volume * rho, 2), "diffuser_g": round(cpn_diff.Volume * rho, 3), "stub_g": round(stub.Volume * rho, 2),
                  "pieces": [len(cpn_black_p.Solids), len(cpn_diff.Solids), len(stub.Solids)],
                  "valid": cpn_black_p.isValid() and cpn_diff.isValid() and stub.isValid(), "overlap_mm3": ov(cpn_black_p, cpn_diff),
                  "tie_bars_g": round((cpn_black_p.Volume - cpn_black.Volume) * rho, 4)},
       "tie_bars": {"h_mm": TIE_H, "openings_per_flank": len(spans), "canopy_g": round((black_p.Volume - black.Volume) * rho, 4),
                    "printed_canopy_g": round(whole_p.Volume * rho, 2), "pieces_printed": [len(black_p.Solids), len(whole_p.Solids)],
                    "valid_printed": black_p.isValid() and whole_p.isValid()},
       "xt30": {"wxhxl_mm (MEASURE)": [P["xt30_w"], P["xt30_h"], P["xt30_l"]], "to_guards": gap(xt, guards),
                "to_downwash": round(min(gap(xt, d_) for d_ in downwash), 2), "to_canopy": gap(xt, whole), "to_strap": gap(xt, STRAP),
                "downwash_r_mm": round(Rg, 2), "overlap_mm3": round(ov(xt, B) + sum(ov(xt, d_) for d_ in downwash), 3)},
       "pos_lead": {"route_mm": round(pl.path_len(LP["pos"]), 1), "lead_mm (MEASURE)": P["pos_lead_len"], "to_guards": gap(pos_lead, guards),
                    "to_downwash": round(min(gap(pos_lead, d_) for d_ in downwash), 2), "to_canopy": gap(pos_lead, whole),
                    "to_strap": gap(pos_lead, STRAP)},
       "far_lead": {"to_canopy": gap(far_lead, whole), "to_strap": gap(far_lead, STRAP), "overlap_canopy_mm3": ov(far_lead, whole)},
       "snap": {"tab_length_mm": round(L_tab, 2), "deflection_mm": round(delta, 2), "strain_pct": round(100 * eps, 2),
                "force_per_tab_N": round(F_tab, 2), "engagement_mm": round(P["latch_arm_x1"] + P["latch_nub_proud"] - Wi, 2)},
       "light": {"led": "WS2812B-2020 / SK6805-2020, 4 mm FPC", "count": P["led_count"], "pitch_mm": P["led_pitch"],
                 "led_top_to_outer_ridge_mm": round(whole.BoundBox.ZMax - (z_floor1 + P["led_h"]), 2),
                 "depth_over_pitch": round((whole.BoundBox.ZMax - (z_floor1 + P["led_h"])) / P["led_pitch"], 2),
                 "plug": "JST-SH 1.0 3P in-line, pin 1 +V (about 4.3 V, AIO 5 V through a diode), 2 DATA, 3 GND"}}
# ---- v3.4 ELRS antenna: guards, throats, prop disks, the XIAO, the VTX element, and every ghost it passes
# guard envelope: the lip-duct section revolved (frame.py's section, diamonds left solid) plus the seam boss
guard_env = guards
if P.get("guard_type", "lipduct") == "lipduct":
    sys.path.insert(0, os.path.join(HERE, "..", "..", "sim", "duct_cfd"))
    import guard_profiles as gp                                   # noqa: E402  the aero study's sections (read only)
    GPp = dict(gp.P_DEFAULT, prop_d=P["prop_d"], plate_t=T, motor_seat_h=P["motor_seat_h"], prop_above_seat=P["prop_above_seat"], wall=P["wall"])
    SEC = gp.section("lip", GAP, P=GPp, rl=P["lipduct_rl"], throat_above=P["lipduct_throat_above"])
    g0 = Part.Face(Part.makePolygon([V(r_, 0, z_) for r_, z_ in SEC] + [V(SEC[0][0], 0, SEC[0][1])])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    g0 = g0.fuse(pl.seam_boss(P["prop_d"] / 2 + GAP + P["wall"], z_p - P["lipduct_dia_below_prop"] + 0.3, z_p + P["lipduct_throat_above"], P))
    genv = []
    for mx, my, a in MOT:
        g_ = g0.copy(); g_.translate(V(mx, my, 0)); genv.append(g_)
    guard_env = Part.makeCompound(genv)
throats = [Part.makeCylinder(P["prop_d"] / 2 + GAP, 80, V(mx, my, -30)) for mx, my, a in MOT]
ra = P["elrs_ant"]["route"]
de = [ra[-1][i] - ra[-2][i] for i in range(3)]; dv = [P["vtx_ant"]["element"][1][i] - P["vtx_ant"]["element"][0][i] for i in range(3)]
cosv = abs(sum(de[i] * dv[i] for i in range(3))) / (math.sqrt(sum(c * c for c in de)) * math.sqrt(sum(c * c for c in dv))) if P.get("aio_vtx", True) else 0.0
rep["elrs_antenna"] = {"route": ra, "d_mm (MEASURE)": P["elrs_ant"]["d"], "length_mm": round(pl.path_len([tuple(q) for q in ra]), 1),
    "element_mm": P["elrs_ant"]["element_len"], "to_guards": gap(elrs_ant, guard_env),
    "throat_overlap_mm3": round(sum(ov(elrs_ant, t_) for t_ in throats), 3), "to_throats": round(min(gap(elrs_ant, t_) for t_ in throats), 2),
    "prop_disk_overlap_mm3": round(sum(ov(elrs_ant, d_) for d_ in disks), 3), "to_prop_disks": round(min(gap(elrs_ant, d_) for d_ in disks), 2),
    "to_downwash": round(min(gap(elrs_ant, d_) for d_ in downwash), 2),
    "element_to_xiao": gap(elrs_el, xiao), "element_to_vtx_element": gap(elrs_el, vtx_el) if vtx_el is not None else None,
    "element_to_vtx_antenna": gap(elrs_el, vtx_ant) if vtx_ant is not None else None,
    "element_vs_vtx_element_deg": round(math.degrees(math.acos(min(1.0, cosv))), 1) if vtx_el is not None else None,
    "to_end_stops": gap(elrs_ant, stops), "to_xt30": gap(elrs_ant, xt), "to_far_lead": gap(elrs_ant, far_lead), "to_pos_lead": gap(elrs_ant, pos_lead),
    "to_canopy": gap(elrs_ant, whole), "to_strap": gap(elrs_ant, STRAP), "to_frame": gap(elrs_ant, B), "overlap_frame_mm3": ov(elrs_ant, B),
    "to_cell70": gap(elrs_ant, cell70)}
cams = []
for deg in (0, 5, 10, 15, 20):
    c_ = cam0.copy(); c_.rotate(V(XP, 0, ZP), V(0, 1, 0), -deg); cams.append(c_)
rep["elrs_antenna"]["to_camera_0_20"] = round(min(gap(elrs_ant, c_) for c_ in cams), 2)
# the -y end-stop slot: far-end lead, ELRS coax, XT30 board pigtail, status-light wires, side by side through the stop
yb0, yb1 = -ys1 + CY, -ys0 + CY                            # through the stop itself (it moves with the cell)
slab = Part.makeBox(40, yb1 - yb0, 30, V(-20, yb0, -10))
items = {"far_lead": far_lead.common(slab), "elrs_coax": elrs_ant.common(slab)}
for nm_, (x_, z_, d_) in pl.slot_bundle(P).items():
    items[nm_] = Part.makeCylinder(d_ / 2, yb1 - yb0, V(x_, yb0, z_), V(0, 1, 0))
fr_slot = B.common(slab)
names = list(items)
pair = {f"{a_}/{b_}": gap(items[a_], items[b_]) for i_, a_ in enumerate(names) for b_ in names[i_ + 1:]}
rep["slot_bundle"] = {"slot_w_h": [P["lead_slot_w"], P["lead_slot_h"]], "wires_x_z_d": {k_: list(v_) for k_, v_ in pl.slot_bundle(P).items()},
                      "to_frame": {k_: gap(v_, fr_slot) for k_, v_ in items.items()}, "min_pair_gap_mm": min(pair.values()),
                      "closest_pair": min(pair, key=pair.get)}
fails = []
cl, ovl = rep["clearance_mm"], rep["overlap_mm3"]
if mass["canopy_total_g"] > 4.0: fails.append("canopy over the 4.0 g ceiling (light parts included)")
if any(v > 0.05 for v in ovl.values()): fails.append("canopy overlaps something")
if rep["pieces"]["whole"] != 1 or not rep["valid"]: fails.append("canopy is not one valid solid")
if not all(g["solid"] and not g["non_manifold"] for g in gate.values()): fails.append("STL gate")
if cl["to_guards"] < 0.5 or cl["to_inflow_above_lips"] < 0.3: fails.append("canopy too close to a guard / prop inflow")
if cl["to_prop_disks"] < 2.0: fails.append("canopy within 2 mm of a prop")
if min(tilt.values()) < 0.5: fails.append("canopy in the camera sweep")
if cl["to_board"] < 1.0 or cl["to_dampers"] < 1.0: fails.append("canopy near the AIO or its dampers")
st_ = rep["strap"]
if st_["to_canopy_mm"] < 0.2 or st_["overlap_mm3"] > 0.0 or st_["to_led_strip_mm"] < 0.2: fails.append("strap within 0.2 mm of the canopy or the LED strip")
hd = rep["hold_down"]
if abs(hd["gussets_to_cell_mm"] - G_GAP) > 0.05 or hd["gussets_overlap_cell_mm3"] > 0.05 or hd["pad_preload_at_upper_stop_mm"] < 0.1:
    fails.append("gussets not pad - preload - float (0.3) off the cell, or the pad unloaded at the upper latch stop")
if hd["shell_to_cell_mm"] < 0.2 or cl["led_strip_to_cell"] < 0.2: fails.append("shell / LED strip under 0.2 mm from the cell")
if rep["latch"]["ligament_each_side_mm"] < 2 * LINE: fails.append("latch window ligament under two extrusion lines")
if rep["latch"]["margin_under_nub_mm"] < 0.4: fails.append("window bottom under two layers below the nub")
dfu = rep["diffuser"]
if min(dfu["led1_inside_band_mm"], dfu[f"led{P['led_count']}_inside_band_mm"]) < 1.0: fails.append("an LED is not under the clear band")
if dfu["flange_to_led_mm"] < 0.2: fails.append("diffuser wedge within 0.2 mm of the LED strip")
cp = rep["coupon"]
if cp["pieces"] != [1, 1, 1] or not cp["valid"] or cp["overlap_mm3"] > 0.05: fails.append("snap coupon not three valid single solids")
if min([v_ for v_ in (cl["to_vtx_antenna"], cl["to_elrs_antenna"], cl["to_cam_screw_driver_path"]) if v_ is not None]) < 1.0: fails.append("antenna or camera screw path")
if cl["to_front_range_bracket"] < 1.0: fails.append("canopy within 1.0 mm of the front range bracket")
if eps > 0.015: fails.append("snap strain over 1.5 %")
if rep["latch"]["slit_end_under_shoulder_mm"] < 0.3 or rep["latch"]["slits_to_strap_notch_y_mm"] < 1.0:
    fails.append("slit end within 0.3 of the shoulder or 1.0 of the strap notch")
tb = rep["tie_bars"]
if tb["pieces_printed"] != [1, 1] or not tb["valid_printed"]: fails.append("printed canopy (tie bars on) not one valid solid")
xr, pr_, fr_ = rep["xt30"], rep["pos_lead"], rep["far_lead"]
if xr["overlap_mm3"] > 0.05 or xr["to_guards"] < 1.0 or xr["to_downwash"] < 0.3 or xr["to_canopy"] < 0.5 or xr["to_strap"] < 0.5:
    fails.append("XT30 within 1.0 of a guard, 0.3 of a downwash cylinder or 0.5 of the canopy / strap")
if pr_["to_guards"] < 1.0 or pr_["to_downwash"] < 0.3 or pr_["to_canopy"] < 0.3 or pr_["to_strap"] < 0.5 or pr_["route_mm"] > pr_["lead_mm (MEASURE)"]:
    fails.append("positive lead near a guard / downwash / the canopy / the strap, or longer than the lead")
if fr_["to_canopy"] < 0.3 or fr_["to_strap"] < 0.3: fails.append("far-end lead within 0.3 of the canopy or the strap")
ea = rep["elrs_antenna"]
if ea["to_guards"] < 3.0: fails.append("ELRS antenna within 3 mm of a guard")
if ea["throat_overlap_mm3"] > 0 or ea["prop_disk_overlap_mm3"] > 0: fails.append("ELRS antenna inside a throat cylinder or a prop disk")
if ea["element_to_xiao"] < 25.0: fails.append("ELRS element within 25 mm of the XIAO")
if ea["element_to_vtx_element"] is not None and ea["element_to_vtx_element"] < 50.0: fails.append("ELRS element within 50 mm of the VTX element")
if ea["element_vs_vtx_element_deg"] is not None and abs(ea["element_vs_vtx_element_deg"] - 90.0) > 5.0: fails.append("ELRS element not orthogonal to the VTX element")
if min(ea["to_end_stops"], ea["to_xt30"], ea["to_far_lead"], ea["to_pos_lead"], ea["to_canopy"], ea["to_strap"], ea["to_frame"],
       ea["to_camera_0_20"]) < 0.1 or ea["overlap_frame_mm3"] > 0:
    fails.append("ELRS antenna on an end stop, the XT30, a lead, the canopy, the strap, the frame or the camera")
sbn = rep["slot_bundle"]
if sbn["min_pair_gap_mm"] < 0.05 or min(sbn["to_frame"].values()) < 0.05: fails.append("the -y end-stop slot does not take all its wires")
# the material option: the same canopy in each material (mass at its density, snap force at its modulus; HDT: the
# canopy and saddle limit the thermal gate TH-1 uses)
rep["materials"] = {m_: {"printed_canopy_g": round(whole_p.Volume * v_["rho"] * 1e-3, 2), "canopy_as_used_g": round(whole.Volume * v_["rho"] * 1e-3, 2),
                         "snap_force_per_tab_N": round(3 * v_["e_mpa"] * I_tab * delta / L_tab ** 3, 2), "e_mpa": v_["e_mpa"],
                         "hdt_c": v_["hdt_c"], "tag": v_.get("tag", "")} for m_, v_ in MATS.items()}
rep["status_light_fitted"] = bool(P.get("status_light_fitted", False))
rep["FAILS"] = fails
json.dump(rep, open(os.path.join(OUT, "checks_canopy.json"), "w"), indent=1)
print("CANOPY_CHECKS", json.dumps({k_: rep[k_] for k_ in ("mass_g", "pieces", "valid", "snap", "hold_down", "FAILS")}))
