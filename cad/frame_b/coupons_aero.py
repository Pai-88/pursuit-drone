# Aero test coupons for the one-motor thrust stand (docs/deploy/MOTOR_TEST.md, stand.py):
#
#   freecadcmd coupons_aero.py        -> out_aero/*.stl, out_aero/checks_aero.json
#
# Purpose: measure, on day one, open rotor vs the current guard ring vs the recommended lip duct
# (docs/deploy/AERO_STUDY_2026-11-18.md). Every coupon carries the SAME pod, spokes and keel, so the only
# difference between runs is the guard. Unlike the earlier module coupons (cut out of the frame, archived 2026-11-19),
# these are built standalone from params.json and the shared section definitions in sim/duct_cfd/guard_profiles.py
# (the same sections the study used for mass), so the frame need not be rebuilt to test a new guard. Their
# throat seams: B, C and D carry the frame's +y V groove (pod_locate.seam_relief) from 0.3 over the diamonds to 1.0
# above the prop and print with seam_position "back", unrotated (plates.py), so their seams sit in it as on the frame.
#
#   A_open      pod + spokes + keel, no guard (spokes end at r 26.45, as the earlier open module)
#   B_ring      replica of the v3.1 ring: gap 1.25, wall 0.84, full-round top 3.4 above the prop, 18 diamonds
#   C_lipduct   RECOMMENDED: gap 0.8, wall 0.84, inner bellmouth lip r 2.5 (4.9 % D) from 1.0 above the prop to a
#               top 3.5 above the prop, round nose, 45 deg chamfer under the lip (prints lip-up, no supports);
#               solid wall from 4 mm below the prop up; 18 diamonds below that
#   D_lip_g125  optional: C's lip at B's 1.25 gap, to split the lip's share from the gap's share
#
# Interface: the pod is the frame pod (16 mm, plate_t thick) with the stand's hole pattern (3 x 1.8 on 6.6 at
# 45 + 120 k deg) and the 3.5 bore, so each coupon sits on the stand pad and takes the flight 3 x M1.4 x 3 screws
# (2026-11-22, review MA-05: 1.0 mm into the motor through the stand's 1.2 mm counterbores and this 1.6 mm pod).
# Orientation: spoke/keel along -x = over the stand arm (the arm runs from the motor towards -x).
# Print: flat, pod down, lip up, no supports, PLA, same profile as the frame (two 0.42 perimeters = 0.84 wall).
# v3.3 (2026-11-18): every pod carries the frame's two motor locating pins (pod_locate.py: 1.5 mm, 1.0 tall, into the
# GTS base's M2 threads) so the motor sits on the coupon exactly as on the frame; the gaps and lip come from
# params.json (lipduct_*, tip_gap), the same values frame.py builds the flight guard from.
# v3.4 (2026-11-21): C_lipduct follows the frame's v3.4 guard: gap 0.85 (throat 52.5, from lipduct_tip_gap) and the outward
# seam boss over its relief (pod_locate.seam_boss), so its wall stays 0.84 at the seam. A, B and D are unchanged (B and D
# keep the plain relief). The pod, spokes and keel stay the common coupon set (0.8 spoke foot, no root fillets) on all
# four, so the runs still differ only in the guard; the frame's root fillets and 1.2 root foot are structural.
import json, math, os, sys
import FreeCAD as App, Part, MeshPart
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "sim", "duct_cfd"))
import guard_profiles as gp                      # noqa: E402  (pure Python, shared with the analytic study)
sys.path.insert(0, HERE)
import pod_locate as pl                          # noqa: E402  v3.3: the frame's motor locating pins

P = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
OUT = os.path.join(HERE, "out_aero"); os.makedirs(OUT, exist_ok=True)
GP = dict(gp.P_DEFAULT, prop_d=P["prop_d"], plate_t=P["plate_t"], motor_seat_h=P["motor_seat_h"],
          prop_above_seat=P["prop_above_seat"], wall=P["wall"])
T = P["plate_t"]
Rp = P["prop_d"] / 2
z_p = gp.z_prop(GP)
FIN_H, FIN_TOP_R, FIN_FOOT = P["fin_h"], P["fin_w"] / 2, P["fin_foot"]      # spoke section, as frame.py
SPOKES = (math.pi, math.pi / 3, -math.pi / 3)    # one along -x, over the stand arm (the frame's core spoke)
DIA_N, DIA_HALF = 18, 3.4


def revolve(pts):
    w = Part.makePolygon([V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])])
    return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), 360)


def diamonds(Ri, z_lo, z_hi, w):
    zc = (z_lo + z_hi) / 2; hd = min(DIA_HALF, (z_hi - z_lo) / 2)
    cuts = []
    for k in range(DIA_N):                       # centred between spokes (spokes at multiples of 60 deg from -x)
        th = math.pi / DIA_N + 2 * math.pi * k / DIA_N
        d = Part.Face(Part.makePolygon([V(0, -hd, zc), V(0, 0, zc + hd), V(0, hd, zc), V(0, 0, zc - hd), V(0, -hd, zc)]))
        pr = d.extrude(V(w + 2.0, 0, 0)); pr.translate(V(Ri - 1.0, 0, 0))
        pr.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(th))
        cuts.append(pr)
    return cuts, hd


def spoke(ang, r0, r1):
    pts = []
    for k in range(9):
        t = math.pi * k / 8
        pts.append((FIN_TOP_R * math.cos(t), FIN_H - FIN_TOP_R + FIN_TOP_R * math.sin(t)))
    pts += [(-FIN_FOOT / 2, 0.0), (FIN_FOOT / 2, 0.0)]
    prof = Part.Face(Part.makePolygon([V(0, x, z) for x, z in pts] + [V(0, pts[0][0], pts[0][1])]))
    s = prof.extrude(V(r1 - r0, 0, 0)); s.translate(V(r0, 0, 0))
    s.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang))
    return s


def core(r_end):
    """Pod + three teardrop spokes + the deep keel along -x, as frame.py, cut clear of the motor base."""
    pod = Part.makeCylinder(P["pod_d"] / 2, T, V(0, 0, 0))
    parts = [spoke(a, P["pod_d"] / 2 - 0.8, r_end) for a in SPOKES]
    keel = Part.Face(Part.makePolygon([V(8.0, 0, 0), V(8.0, 0, FIN_H), V(11.0, 0, 7.0), V(r_end, 0, 7.0), V(r_end, 0, 0), V(8.0, 0, 0)]))
    keel = keel.extrude(V(0, 1.2, 0)); keel.translate(V(0, -0.6, 0)); keel.rotate(V(0, 0, 0), V(0, 0, 1), 180)
    seat = Part.makeCylinder(7.3, 20, V(0, 0, T))
    parts = [p.cut(seat) for p in parts] + [keel.cut(seat)]
    parts += pl.locator_pins(0.0, 0.0, 0.0, T, P)          # same phase as the frame (a = 0 here: keel along -x)
    return pod.fuse(parts)


def holes():
    hs = [Part.makeCylinder(P["motor_bore_d"] / 2, T + 2, V(0, 0, -1))]
    for k in range(int(P["motor_holes"])):
        q = math.pi / 4 + 2 * math.pi * k / P["motor_holes"]     # the stand's pattern (stand.py)
        hs.append(Part.makeCylinder(P["motor_hole_d"] / 2, T + 2, V(P["motor_pcd"] / 2 * math.cos(q), P["motor_pcd"] / 2 * math.sin(q), -1)))
    return hs


COUPONS = {
    "A_open":     dict(guard=None, r_end=Rp + P["tip_gap"] - 0.2),
    "B_ring":     dict(guard=("ring", P["tip_gap"], dict(top_above=3.4)), dia=(T + 0.8, z_p - 2.5)),
    "C_lipduct":  dict(guard=("lip", P["lipduct_tip_gap"], dict(rl=P["lipduct_rl"], throat_above=P["lipduct_throat_above"])),
                       dia=(P["lipduct_dia_lo"], z_p - P["lipduct_dia_below_prop"]), boss=True),
    "D_lip_g125": dict(guard=("lip", P["tip_gap"], dict(rl=P["lipduct_rl"], throat_above=P["lipduct_throat_above"])),
                       dia=(P["lipduct_dia_lo"], z_p - P["lipduct_dia_below_prop"])),
}

rep = {"z_prop_mm": round(z_p, 2), "note": "mass_g = whole coupon; guard_g = guard ring alone (wall, lip, flange, minus cut-outs)"}
rho = P["rho"] * 1e-3
for name, c in COUPONS.items():
    g = c["guard"]
    if g is None:
        body = core(c["r_end"]); guard = None; Ri = None
    else:
        kind, gap, kw = g
        Ri = Rp + gap
        guard = revolve(gp.section(kind, gap, P=GP, **kw))
        cuts, hd = diamonds(Ri, *c["dia"], P["wall"])
        guard = guard.cut(Part.makeCompound(cuts))
        guard = guard.cut(pl.seam_relief(Ri, c["dia"][1] + 0.3, z_p + P["lipduct_throat_above"], P))   # as frame.py: seams at +y
        if c.get("boss"):                                    # v3.4: as frame.py, the wall over the relief stays 0.84
            guard = guard.fuse(pl.seam_boss(Ri + P["wall"], c["dia"][1] + 0.3, z_p + P["lipduct_throat_above"], P))
        body = core(Ri + 0.3).fuse(guard)
    body = body.cut(Part.makeCompound(holes())).removeSplitter()
    if not body.isValid():
        body.fix(1e-4, 1e-4, 1e-4)
    m = MeshPart.meshFromShape(Shape=body, LinearDeflection=0.01, AngularDeflection=0.1)
    m.write(os.path.join(OUT, name + ".stl"))
    disk = Part.makeCylinder(Rp, 3.0, V(0, 0, z_p - 1.5))
    r = {"mass_g": round(body.Volume * rho, 2), "pieces": len(body.Solids), "valid": body.isValid(),
         "stl_solid": m.isSolid(), "stl_non_manifold": m.hasNonManifolds(), "facets": m.CountFacets,
         "prop_interference_mm3": round(disk.common(body).Volume, 3),
         "bbox_mm": [round(body.BoundBox.XLength, 1), round(body.BoundBox.YLength, 1), round(body.BoundBox.ZLength, 1)]}
    if guard is not None:
        r["guard_g"] = round(guard.Volume * rho, 3)
        r["guard_g_pappus"] = round(gp.ring_mass_g(kind, gap, rho=P["rho"], P=GP, dia_lo=c["dia"][0], dia_hi=c["dia"][1], **kw)[0], 3)
        r["tip_gap_mm"] = round(Ri - Rp, 2)
        band = guard.common(Part.makeCylinder(Ri + 5, 3.0, V(0, 0, z_p - 1.5)))
        r["tip_gap_measured_mm"] = round(Part.makeLine(V(0, 0, z_p - 1.5), V(0, 0, z_p + 1.5)).distToShape(band)[0] - Rp, 3)
        r["seam_relief"] = [P["seam_relief_w"], P["seam_relief_d"], round(c["dia"][1] + 0.3, 2), round(z_p + P["lipduct_throat_above"], 2)]
        if c.get("boss"):
            seg = guard.common(Part.makeLine(V(0.05, Ri - 0.6, z_p - 1.0), V(0.05, Ri + P["wall"] + 1.0, z_p - 1.0)))
            r["seam_boss"] = [P["seam_boss_w"], P["seam_boss_h"]]
            r["wall_at_relief_mm"] = round(seg.Length, 3)
        r["min_radius_above_bed_mm"] = round(min(v.Point.x ** 2 + v.Point.y ** 2 for v in guard.Vertexes) ** 0.5, 2)
        r["top_above_prop_mm"] = round(body.BoundBox.ZMax - z_p, 2)
        r["guard_od_mm"] = round(guard.BoundBox.XLength, 2)
        r["diamond_half_mm"] = round(hd, 2)
    rep[name] = r
fails = [n for n, r in rep.items() if isinstance(r, dict) and not (r["stl_solid"] and not r["stl_non_manifold"] and r["pieces"] == 1
                                                                 and r["valid"] and r["prop_interference_mm3"] == 0
                                                                 and r.get("tip_gap_measured_mm", 9) >= r.get("tip_gap_mm", 0) - 0.02)]
rep["FAILS"] = fails
json.dump(rep, open(os.path.join(OUT, "checks_aero.json"), "w"), indent=1)
print("AERO_CHECKS", json.dumps({k_: (v_ if not isinstance(v_, dict) else {q: v_[q] for q in ("mass_g", "tip_gap_measured_mm", "facets") if q in v_})
                                 for k_, v_ in rep.items() if k_ != "note"}))
