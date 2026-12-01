# Day-one coupons for frame B (freecadcmd coupons_v32.py after frame.py). Cut from the real frame, printed flat like it,
# each gated watertight (STL solid, no non-manifold edges):
#   coupon_cam:   the front of the core with both cradle cheeks and one strap slot. Prove: the camera adapter's bars drop
#                 in between the cheeks (14.7 slot, bars 14.3 over their outer faces), the M2 screws bite through the 2.3
#                 pivot holes and hold the tilt, the front range bracket's arms take their M2 x 4 screws through the 2.3
#                 holes low in the cheeks (params cheek_tof_hole), a straight driver reaches the screws, the strap threads
#                 the slot.
#   coupon_board: the four standoffs at aio_pitch (25.5 for the Matrix 1S 4IN1) with the rib roots. Prove: the board's
#                 holes land on the pilots, the M1.4 self-tappers bite the 1.2 pilots, the board sits on the standoffs
#                 and not on the ribs.
#   coupon_pod:   one motor pod with the two locating pins, the 3 clamp holes and the spoke roots. Prove: the GTS base
#                 drops onto the pins (pins into its M2 threads, phase per motor_m2_phase_deg) and the M1.4 screws start;
#                 print this before the frame or the aero coupons. Cut from the frame, so it carries the r 1.0 root
#                 fillets and the 1.2 root foot.
import json, math, os
import FreeCAD as App, Part, MeshPart
from FreeCAD import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
P = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
OUT = os.path.join(HERE, "out")
F = Part.read(os.path.join(OUT, "frame_only.step"))
B = max(F.Solids, key=lambda s: s.Volume)
CX = P["core_x"] / 2
cam_x0 = P["cam_pivot_x"] + 4.0 - 25.0                    # the front 25 mm: cheek nose back to x 8 (strap slot inside)
cam_box = Part.makeBox(60, 2 * (P["cam_w"] / 2 + P["cam_cheek_t"] + 2.0), 40, V(cam_x0, -(P["cam_w"] / 2 + P["cam_cheek_t"] + 2.0), -5))
h = P["aio_pitch"] / 2 + P["standoff_d"] / 2 + 1.5
brd_box = Part.makeBox(2 * h, 2 * h, 40, V(-h, -h, -5))
r_m = P["wb"] / 2
pod_box = Part.makeCylinder(P["pod_d"] / 2 + 1.5, 40, V(r_m * math.cos(math.pi / 4), r_m * math.sin(math.pi / 4), -5))
rep = {}
for name, box in (("coupon_cam", cam_box), ("coupon_board", brd_box), ("coupon_pod", pod_box)):
    s = B.common(box).removeSplitter()
    sol = sorted(s.Solids, key=lambda q: -q.Volume)
    main = sol[0]
    crumbs = [round(q.Volume, 3) for q in sol[1:]]
    main.translate(V(-main.BoundBox.XMin, -main.BoundBox.YMin, -main.BoundBox.ZMin))
    m = MeshPart.meshFromShape(Shape=main, LinearDeflection=0.01, AngularDeflection=0.1)
    m.write(os.path.join(OUT, name + ".stl"))
    rep[name] = {"mass_g": round(main.Volume * P["rho"] * 1e-3, 2), "pieces_kept": 1, "crumbs_dropped_mm3": crumbs,
                 "solid": m.isSolid(), "non_manifold": m.hasNonManifolds(),
                 "bbox": [round(main.BoundBox.XLength, 1), round(main.BoundBox.YLength, 1), round(main.BoundBox.ZLength, 1)]}
rep["FAILS"] = [n for n, r in rep.items() if not (r["solid"] and not r["non_manifold"]) or sum(r["crumbs_dropped_mm3"]) > 1.0]
json.dump(rep, open(os.path.join(OUT, "coupons_v32.json"), "w"), indent=1)
print(json.dumps(rep))
