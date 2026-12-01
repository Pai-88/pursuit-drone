"""Case specs of the 3D campaign (JSON for gen3d.py), one function per configuration.

    python3 specs.py NAME [NAME ...]      writes specs/<NAME>.json
    python3 specs.py --list

Background cell B = 53.76 mm; refinement level n has cells of B / 2^n: L4 3.36, L5 1.68, L6 0.84, L7 0.42 mm.
Two meshes per configuration: m1 (main) and m2 (finer in the ducts, near wakes and round the body).
Axes: x forward, y left, z up, metres; origin at the frame centre on the bed face (the plate's underside).
Forward flight: the aircraft pitched nose down by theta, flying forward at V; in body axes the air arrives with
U = (-V cos theta, 0, -V sin theta), so one mesh serves every speed and pitch.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
B = 0.05376
RHO, G = 1.2, 9.80665
MASS = 0.13169                                 # kg, all-up as ordered (cad/frame_b/out/checks_vision.json, est)
W = MASS * G                                   # 1.2914 N
T_ROTOR = 0.32                                 # N per disk: the lead's re-base of 22 Nov (32.8 g at about 131 g)
Z_P = 0.0116                                   # blade plane above the bed face
R, HUB = 0.0254, 0.003048
DISK_T = 0.00168                               # 2 cells of 0.84 mm
CG = [-0.0003, -0.00012, 0.01517]              # checks_vision.json (as ordered), front sensor only, camera at 0 deg
VEH_GEOM = os.path.join(ROOT, "geom", "vehicle")
LOW = -0.014                                   # lowest point with the foam pads (checks.json lowest_point_with_pads_mm)
r_m = 0.057
ROTORS = [dict(name="r1", ang=225.0, spin=-1), dict(name="r2", ang=315.0, spin=1),
          dict(name="r3", ang=135.0, spin=1), dict(name="r4", ang=45.0, spin=-1)]   # Betaflight quad X, props in


def rotor_list(thrust=T_ROTOR):
    out = []
    for r in ROTORS:
        x, y = r_m * math.cos(math.radians(r["ang"])), r_m * math.sin(math.radians(r["ang"]))
        out.append(dict(name=r["name"], centre=[x, y, Z_P], axis=[0, 0, 1], spin=r["spin"], thrust=thrust))
    return out


def cyl(x, y, z0, z1, r, level):
    return dict(type="cylinder", p1=[x, y, z0], p2=[x, y, z1], radius=r, level=level)


def box(lo, hi, level):
    return dict(type="box", min=lo, max=hi, level=level)


def iso_bead(mesh):
    """One rotor in the axisymmetric cases' lip duct (revolved), hub rod slip, hover: checks the 3D method.
    m2 refines the wall to level 8 (0.21 mm) and the duct interior and disk to levels 6 and 7."""
    s = dict(case=os.path.join(ROOT, "iso_bead_%s" % mesh), geom=os.path.join(ROOT, "geom", "iso_bead"),
             domain=dict(min=[-6 * B, -6 * B, -6 * B], max=[6 * B, 6 * B, 3 * B]), base=B,
             location=[0.25, 0.25, 0.10], cofr=[0, 0, 0], ranks=3, iters=2500, slip_groups=["hub"],
             rotors=[dict(name="r1", centre=[0, 0, 0], axis=[0, 0, 1], spin=-1, thrust=T_ROTOR)],
             disk=dict(thickness=DISK_T, hub=HUB, R=R), flow=dict(type="hover"), outlet="zmin")
    reg = [box([-0.2, -0.2, -0.3], [0.2, 0.2, 0.12], 1), box([-0.12, -0.12, -0.22], [0.12, 0.12, 0.08], 2),
           cyl(0, 0, -0.18, 0.05, 0.07, 3), cyl(0, 0, -0.12, 0.025, 0.042, 4), cyl(0, 0, -0.045, 0.012, 0.034, 5),
           cyl(0, 0, -0.0025, 0.0025, 0.0275, 6)]
    if mesh == "m1":
        reg.append(dict(type="distance", surface="duct", levels=[[0.0006, 7], [0.0025, 6]]))
    else:
        reg += [cyl(0, 0, -0.09, 0.02, 0.036, 5), cyl(0, 0, -0.016, 0.008, 0.0335, 6),
                cyl(0, 0, -0.0015, 0.0015, 0.0262, 7),
                dict(type="distance", surface="duct", levels=[[0.0003, 8], [0.0012, 7], [0.003, 6]])]
        s["surface_level"] = {"duct": [8, 8]}
    s["regions"] = reg
    return s


def iso_guard(mesh):
    """One as-built guard (ring, spokes, pod, cut from the frame) and its motor, alone, with the aircraft's own mesh
    settings round a duct (m1 main, m2 the coarser second mesh): the isolated reference for the aircraft's rotors
    (front-left rotor r4, clockwise)."""
    s = dict(case=os.path.join(ROOT, "iso_guard_%s" % mesh), geom=os.path.join(ROOT, "geom", "iso_guard"),
             domain=dict(min=[-6 * B, -6 * B, -6 * B], max=[6 * B, 6 * B, 3 * B]), base=B,
             location=[0.25, 0.25, 0.10], cofr=[0, 0, 0], ranks=3, iters=2000,
             rotors=[dict(name="r4", centre=[0, 0, 0], axis=[0, 0, 1], spin=-1, thrust=T_ROTOR)],
             disk=dict(thickness=DISK_T, hub=HUB, R=R), flow=dict(type="hover"), outlet="zmin")
    reg = [box([-0.2, -0.2, -0.3], [0.2, 0.2, 0.12], 1), box([-0.12, -0.12, -0.22], [0.12, 0.12, 0.08], 2),
           cyl(0, 0, -0.18, 0.05, 0.07, 3), cyl(0, 0, -0.112 if mesh == "m1" else -0.072, 0.018, 0.036, 4),
           cyl(0, 0, -0.024, 0.012, 0.0335, 5), cyl(0, 0, -0.0025, 0.0025, 0.0275, 6),
           dict(type="distance", surface="guard",
                levels=[[0.0006, 7], [0.0025, 6]] if mesh == "m1" else [[0.0003, 7], [0.0015, 6]])]
    s["regions"] = reg
    if mesh == "m2":
        s["quality"] = {"nCellsBetweenLevels": 2}
    return s


def vehicle_regions(mesh):
    """Refinement round the aircraft: nested boxes, the four ducts and disks, the wakes below them.
    m1, the main mesh (about 1.4 million cells); m2, the second mesh, coarser: thinner 0.42 and 0.84 mm bands at the
    guards and the frame, shorter fine wakes and two (not three) cells between refinement levels."""
    reg = [box([-0.50, -0.45, -0.80], [0.40, 0.45, 0.30], 1), box([-0.28, -0.25, -0.42], [0.22, 0.25, 0.15], 2),
           box([-0.14, -0.13, -0.20], [0.12, 0.13, 0.07], 3), box([-0.085, -0.085, -0.03], [0.085, 0.085, 0.05], 4)]
    for r in rotor_list():
        x, y, _ = r["centre"]
        reg += [cyl(x, y, -0.10 if mesh == "m1" else -0.06, 0.03, 0.036, 4), cyl(x, y, -0.012, 0.024, 0.0335, 5),
                cyl(x, y, Z_P - 0.0025, Z_P + 0.0025, 0.0275, 6)]
    if mesh == "m1":
        reg.append(dict(type="distance", surface="ducts", levels=[[0.0006, 7], [0.0025, 6]]))
        reg.append(dict(type="distance", surface="frame", levels=[[0.0015, 6]]))
    else:
        reg.append(dict(type="distance", surface="ducts", levels=[[0.0003, 7], [0.0015, 6]]))
        reg.append(dict(type="distance", surface="frame", levels=[[0.0010, 6]]))
    return reg


def vehicle(name, mesh, flow=None, walls=None, domain=None, extra_regions=(), outlet="zmin", iters=1500, **kw):
    dom = domain or dict(min=[-24 * B, -14 * B, -24 * B], max=[14 * B, 14 * B, 10 * B])
    s = dict(case=os.path.join(ROOT, "%s_%s" % (name, mesh)), geom=VEH_GEOM, domain=dom, base=B,
             location=[0.30, 0.30, 0.25], cofr=CG, ranks=3, iters=iters, rotors=rotor_list(),
             disk=dict(thickness=DISK_T, hub=HUB, R=R), flow=flow or dict(type="hover"), walls=walls or {},
             outlet=outlet, regions=vehicle_regions(mesh) + list(extra_regions), mass=MASS, weight=W,
             film=dict(window=500))                 # passive heat transfer, walls at room + 30 K (gen3d.py)
    if mesh == "m2":
        s["quality"] = {"nCellsBetweenLevels": 2}
    s.update(kw)
    return s


def hover(mesh):
    return vehicle("v_hover", mesh, ranks=4 if mesh == "m1" else 3)


def forward(V, theta, mesh):
    """Forward flight at V (m/s), nose down theta (deg): the hover mesh, freestream on every face, started from
    the hover solution."""
    th = math.radians(theta)
    U = [-V * math.cos(th), 0.0, -V * math.sin(th)]
    nm = "v_fwd_V%02d_p%02d" % (round(V * 10), round(theta))
    return vehicle(nm, mesh, flow=dict(type="freestream", U=U, V=V, theta_deg=theta), iters=1500,
                   mesh_from=os.path.join(ROOT, "v_hover_%s" % mesh), init_from=os.path.join(ROOT, "v_hover_%s" % mesh))


def ground(h_mm, mesh):
    """Hover above a floor h_mm below the bed face (the lowest point with the foam pads is 14 mm below it): the
    domain's bottom face is the floor; the wall jet leaves through the open sides. h_mm 14: standing on its pads
    (pads 0.5 mm into the floor); 120: the lead's low hover at 0.12 m."""
    zf = LOW + 0.0005 if h_mm <= 14 else -h_mm / 1000.0
    dom = dict(min=[-14 * B, -14 * B, zf], max=[14 * B, 14 * B, zf + 16 * B])
    s = vehicle("v_ground_h%03d" % h_mm, mesh, walls={"zmin": "floor"}, domain=dom, outlet="none")
    for r in s["regions"]:                       # wake regions stop at the floor
        if r["type"] == "cylinder":
            r["p1"][2] = max(r["p1"][2], zf + 1e-4)
        elif r["type"] == "box":
            r["min"][2] = max(r["min"][2], zf + 1e-4)
    s["regions"] += [box([-0.30, -0.30, zf + 1e-4], [0.30, 0.30, zf + 0.03], 3),
                     box([-0.18, -0.18, zf + 1e-4], [0.18, 0.18, zf + 0.015], 4)]
    s["location"] = [0.30, 0.30, zf + 0.4]
    s["init_from"] = os.path.join(ROOT, "v_hover_%s" % mesh)
    return s


def wall(d_mm, mesh):
    """Hover with a wall d_mm from the aircraft centre on its left (+y): the domain's +y face is the wall."""
    yw = d_mm / 1000.0
    dom = dict(min=[-24 * B, -14 * B, -24 * B], max=[14 * B, yw, 10 * B])
    s = vehicle("v_wall_d%03d" % d_mm, mesh, walls={"ymax": "wall"}, domain=dom)
    s["regions"] = [r for r in s["regions"] if r["type"] == "distance" or
                    (r["type"] == "cylinder") or (r["type"] == "box" and r["min"][1] < yw)]
    for r in s["regions"]:
        if r["type"] == "box" and r["max"][1] > yw:
            r["max"][1] = yw - 1e-4
    s["regions"].append(box([-0.30, yw - 0.04, -0.45], [0.25, yw - 1e-4, 0.12], 3))
    s["location"] = [0.30, -0.30, 0.25]
    s["init_from"] = os.path.join(ROOT, "v_hover_%s" % mesh)
    return s


def downwash(h_mm, mesh):
    """Hover with the floor h_mm below the bed face (0.8 m): the downwash where it meets the floor and the outwash
    out to 1.5 m. The axisymmetric equivalent-disk cases carry it on to 3 m."""
    zf = -h_mm / 1000.0
    half = 28 * B                                  # 1.505 m
    dom = dict(min=[-half, -half, zf], max=[half, half, zf + 26 * B])
    s = vehicle("v_dw_h%03d" % h_mm, mesh, walls={"zmin": "floor"}, domain=dom, outlet="none")
    for r in s["regions"]:
        if r["type"] == "box":
            r["min"][2] = max(r["min"][2], zf + 1e-4)
    s["regions"] += [box([-1.45, -1.45, zf + 1e-4], [1.45, 1.45, zf + 0.12], 1),
                     box([-0.60, -0.60, zf + 1e-4], [0.60, 0.60, zf + 0.06], 2),
                     box([-0.25, -0.25, zf + 1e-4], [0.25, 0.25, zf + 0.03], 3),
                     box([-0.25, -0.25, zf + 1e-4], [0.25, 0.25, -0.40], 2)]
    s["location"] = [0.50, 0.50, zf + 0.6]
    s["init_from"] = os.path.join(ROOT, "v_hover_%s" % mesh)
    return s


SPECS = {"iso_bead_m1": lambda: iso_bead("m1"), "iso_bead_m2": lambda: iso_bead("m2"),
         "iso_guard_m1": lambda: iso_guard("m1"), "iso_guard_m2": lambda: iso_guard("m2"),
         "v_hover_m1": lambda: hover("m1"), "v_hover_m2": lambda: hover("m2")}
for _V in (1.0, 2.0, 2.6):
    for _t in (0, 5, 10):
        for _m in ("m1", "m2"):
            SPECS["v_fwd_V%02d_p%02d_%s" % (round(_V * 10), _t, _m)] = (lambda V=_V, t=_t, m=_m: forward(V, t, m))
for _h in (14, 50, 120):
    for _m in ("m1", "m2"):
        SPECS["v_ground_h%03d_%s" % (_h, _m)] = (lambda h=_h, m=_m: ground(h, m))


for _d in (300, 600):
    for _m in ("m1", "m2"):
        SPECS["v_wall_d%03d_%s" % (_d, _m)] = (lambda d=_d, m=_m: wall(d, m))
for _m in ("m1", "m2"):
    SPECS["v_dw_h800_%s" % _m] = (lambda m=_m: downwash(800, m))


def smoke(name, base):
    """Pipeline smoke test on the current CAD export: a real spec with every refinement level capped at 5 (1.68 mm,
    the 0.84 mm guard wall is not resolved), 60 iterations: checks the domain, walls, boundary conditions, disks and
    monitors run end to end. Not a result."""
    s = base
    s["case"] = os.path.join(ROOT, "smoke_" + name)
    s["level_cap"] = 5
    s["iters"] = 60
    s["ranks"] = 2
    s["ramp"] = 20                                  # thrust ramp (iterations) from rest
    s.pop("init_from", None)
    return s


SPECS["smoke_ground"] = lambda: smoke("ground", ground(12, "m1"))
SPECS["smoke_wall"] = lambda: smoke("wall", wall(300, "m1"))
SPECS["smoke_dw"] = lambda: smoke("dw", downwash(800, "m1"))


def pipetest_forward(V, theta):
    """Forward flight on the pipeline-test hover mesh, started from its field: checks the freestream boundaries
    and the field mapping. Not a result."""
    s = forward(V, theta, "m1")
    s["case"] = os.path.join(ROOT, "pipetest_fwd_V%02d_p%02d" % (round(V * 10), round(theta)))
    s["mesh_from"] = s["init_from"] = os.path.join(ROOT, "pipetest_hover_m1")
    s["iters"] = 100
    s["ranks"] = 2
    return s


SPECS["pipetest_fwd"] = lambda: pipetest_forward(2.6, 10)


def concept_spec(n):
    """<concept>_<base case>, for example a_clean_ring_v_hover_m1: the spec of the base case (same rotors, thrust, domain
    and mesh settings) on geom/concepts/<concept> (tools/concept_geom.py), at most 3 ranks. Written only with AERO_CONCEPT=1."""
    for base in sorted(SPECS, key=len, reverse=True):
        if n.endswith("_" + base) and base.startswith("v_"):
            name = n[:-len(base) - 1]
            geom = os.path.join(ROOT, "geom", "concepts", name)
            if not os.path.exists(os.path.join(geom, "parts.json")):
                sys.exit("no adapted geometry for %s: run tools/concept_geom.py %s" % (name, name))
            s = SPECS[base]()
            s.update(geom=geom, case=os.path.join(ROOT, n), concept=name, ranks=min(s["ranks"], 3))
            for k in ("mesh_from", "init_from"):
                if s.get(k):
                    s[k] = os.path.join(ROOT, "%s_%s" % (name, os.path.basename(s[k])))
            return s
    sys.exit("unknown case %s" % n)


if __name__ == "__main__":
    if sys.argv[1:] != ["--list"] and all(n not in SPECS for n in sys.argv[1:]):       # body concepts
        if not os.environ.get("AERO_CONCEPT"):
            sys.exit("held: concept specs are written only with AERO_CONCEPT=1, once the shapes are named")
        os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
        for n in sys.argv[1:]:
            json.dump(concept_spec(n), open(os.path.join(ROOT, "specs", n + ".json"), "w"), indent=1)
            print("spec", n)
        sys.exit()
    if not (os.environ.get("AERO_FINAL") or os.environ.get("AERO_FORCE")):
        sys.exit("held: specs are written only by tools/run_final.sh (AERO_FINAL=1, after the final CAD) or with AERO_FORCE=1")
    if os.path.exists(os.path.join(HERE, "HOLD_3D")) and not os.environ.get("AERO_FORCE"):
        sys.exit("held: tools/HOLD_3D exists (the final CAD has not landed); AERO_FORCE=1 overrides")
    os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
    if sys.argv[1:] == ["--list"]:
        print(" ".join(SPECS))
        sys.exit()
    for n in sys.argv[1:]:
        s = SPECS[n]()
        json.dump(s, open(os.path.join(ROOT, "specs", n + ".json"), "w"), indent=1)
        print("spec", n)
