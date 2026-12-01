# P1S print plates for frame B, sliced in the Bambu Studio CLI as TEXTURED PEI, PLA Basic (55 C bed), 0.20 mm; the PETG
# canopy plate uses Bambu PETG Basic (its profile's 70 C textured-plate bed and 255 C nozzle).
#   python3 plates.py [PLATE ...]   (after frame.py, canopy.py, stand.py, coupons_aero.py, coupons_v32.py, vision_tray.py
#                                     and tof_mounts.py)
# 2026-11-22 as ordered: PLATE_1 re-sliced with the stand's 1.2 mm counterbores (MA-05), its board seat (MA-01) and its
#   30-coin pocket; PLATE_2 is the frame and eight 8 mm feet (four spares, AF-01); the canopy moves to its own plate,
#   PLATE_5, in PLA or in PETG (canopy_material; the PETG plate is the TH-1 fallback), printed as one colour while the
#   status light is not fitted (status_light_fitted false), and the snap coupon on PLATE_3 likewise; PLATE_4 carries the
#   onboard mounts (MaixCAM tray, its fin foot down on the bed so no support, GC4653 adapter, both range brackets);
#   PLATE_6 is a spare frame and four feet, printed twice after the stand test (MA-10, RQ-12); PLATE_2_frame_ring is the
#   ring-guard frame (MA-09), sliced when out_ring/ holds it (FRAME_GUARD=ring FRAME_OUT=out_ring frame.py).
# v3.4 2026-11-21: the canopy gets a 3 mm outer brim (canopy.py now ties every slit, vent and strap notch at the skirt with
#   0.4 mm bars, so its first layers are one closed loop and the brim stays outside); the snap coupon carries the same tie
#   bars and drops its brim (an outer brim on its open section fills the inside, onto the tab face that rides the nub).
# v3.3e 2026-11-19: AMS slot 1 black (#000000, the profile said green); no brim on the canopy; PLATE_3 adds the two-colour
#   canopy snap coupon (canopy.py); the frame prints with seam_position "back" (throat seams into the relief) and is
#   never turned on the bed; the report adds flush and prime tower grams.
# v3.3 2026-11-18: PLATE_1 carries the four aero coupons (coupons_aero.py); PLATE_3 adds coupon_pod.
# v3.2 2026-11-18: PLATE_3_coupons added (camera cradle + board mount coupons, coupons_v32.py), same profiles and settings.
# Profiles are flattened first: the CLI does not resolve 'inherits'/'include', and unflattened plates come out with a
# generic start g-code and Cool Plate temperatures (lesson from the pump build, 2026-11-12).
import json, os, re, shutil, subprocess, sys, zipfile
ONLY = sys.argv[1:]
import numpy as np, trimesh

sys.path.insert(0, "/Users/paing/Documents/scenario3_pump/home_build/plates_v32")
from flatten import flat

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "print_ready"); WORK = os.path.join(OUTD, "work")
os.makedirs(WORK, exist_ok=True)
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
BED, MARG, GAP, BRIM = 256.0, 6.0, 8.0, 3.0
EXCL = (24.0, 34.0)                      # front-left corner kept free (purge / cutter side on the P1S)
BED_TYPE = "Textured PEI Plate"
TREE = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1"}
OBJSET = {"stand": dict(TREE)}           # the arm is an 83 mm overhang, the board seat rides on the same supports
# thin walls / tall cheeks on the bed: a 3 mm outer brim; v3.4: the canopy too (tie bars close its skirt loop), not the
# snap coupon (tie bars only, as on the canopy)
BRIMMED = {"frame", "foot", "coupon_cam", "A_open", "B_ring", "C_lipduct", "D_lip_g125", "canopy_body", "canopy", "vision_tray"}
# v3.3c: parts printed in the same place as their host, in AMS slot 2 (natural PLA): host -> (companion, extruder)
COMPANION = {"canopy_body": ("out/canopy_diffuser", 2), "coupon_snap_body": ("out/coupon_snap_diffuser", 2)}
PRM = {k: v for k, v in json.load(open(os.path.join(HERE, "params.json"))).items() if not k.startswith("_")}
# throat seams go to each loop's +y point, into the seam relief (frame.py, coupons_aero.py); needs the part unrotated
for _n in ("frame", "B_ring", "C_lipduct", "D_lip_g125"):          # the aero coupons too, so the comparison is like for like
    OBJSET[_n] = {"seam_position": PRM["frame_seam_position"]}
NO_ROTATE = {"frame", "B_ring", "C_lipduct", "D_lip_g125"}
LIGHT = bool(PRM.get("status_light_fitted", True))      # the status light needs the two-colour canopy and snap coupon
PLATES = {
    "PLATE_1_test_kit": [("out_stand/stand", 1), ("out_aero/A_open", 1), ("out_aero/B_ring", 1), ("out_aero/C_lipduct", 1),
                         ("out_aero/D_lip_g125", 1)],          # v3.3: the aero coupons replace module_ring / module_open
    "PLATE_2_frame": [("out/frame", 1), ("out/foot", 8)],       # four feet and four spares (AF-01)
    "PLATE_3_coupons": [("out/coupon_cam", 1), ("out/coupon_board", 1), ("out/coupon_pod", 1),
                        ("out/coupon_snap_body" if LIGHT else "out/coupon_snap", 1),     # + coupon_snap_diffuser with the light
                        ("out/coupon_snap_stub", 1)],
    "PLATE_4_onboard_mounts": [("out/vision_tray", 1), ("out/vision_cam_adapter", 1), ("out/tof_front_bracket", 1),
                               ("out/tof_rear_bracket", 1)],     # the rear bracket only matters if the VL53L1X is bought
    "PLATE_5_canopy_PLA": [("out/canopy_body" if LIGHT else "out/canopy", 1)],           # + canopy_diffuser with the light
    "PLATE_5_canopy_PETG": [("out/canopy", 1)],                 # the TH-1 fallback, one colour
    "PLATE_6_spare_frame": [("out/frame", 1), ("out/foot", 4)],  # print twice after the stand test (MA-10, RQ-12)
}
if os.path.exists(os.path.join(HERE, "out_ring", "frame.stl")):     # MA-09: the ring-guard frame, if the motor test picks B
    PLATES["PLATE_2_frame_ring"] = [("out_ring/frame", 1), ("out_ring/foot", 8)]
COPIES = {"PLATE_6_spare_frame": 2}
PLATE_MAT = {"PLATE_5_canopy_PETG": "PETG"}                     # every other plate is PLA Basic
# snap coupon pass criteria (canopy.py): 10 snap cycles with no crack, and the ridge survives a 1 mm spread of the flanks


def overl(a, b):
    return not (a[0] + a[2] + GAP <= b[0] or b[0] + b[2] + GAP <= a[0] or a[1] + a[3] + GAP <= b[1] or b[1] + b[3] + GAP <= a[1])


def fits(rects, r):
    x, y, w, h = r
    if x < MARG or y < MARG or x + w > BED - MARG or y + h > BED - MARG:
        return False
    if x < EXCL[0] and y < EXCL[1]:
        return False
    return all(not overl(r, q) for q in rects)


def place(rects, w, h, allow_rot=True):
    cand = {(MARG, EXCL[1]), (EXCL[0], MARG)}
    for x, y, ww, hh in rects:
        cand |= {(x + ww + GAP, y), (x, y + hh + GAP), (x + ww + GAP, MARG), (MARG, y + hh + GAP), (EXCL[0], y + hh + GAP)}
    best = None
    for (x, y) in sorted(cand, key=lambda q: (q[1], q[0])):
        for (ww, hh, rot) in ((w, h, False), (h, w, True))[:2 if allow_rot else 1]:
            if fits(rects, (x, y, ww, hh)) and (best is None or (y + hh, x) < best[0]):
                best = ((y + hh, x), x, y, ww, hh, rot)
    return best


mach = flat("machine", "Bambu Lab P1S 0.4 nozzle")
fil = flat("filament", "Bambu PLA Basic @BBL P1S 0.4 nozzle")
fil["filament_colour"] = ["#000000"]                       # AMS slot 1: black PLA Basic (the system profile says green)
proc = flat("process", "0.20mm Standard @BBL X1C")
proc.update({"name": "pursuit_frame_b", "wall_loops": "3", "sparse_infill_density": "20%", "sparse_infill_pattern": "gyroid",
             "top_shell_layers": "4", "bottom_shell_layers": "3", "enable_support": "0", "brim_type": "no_brim",
             "curr_bed_type": BED_TYPE, "printable_area": ["0x0", "256x0", "256x256", "0x256"],
             "bed_exclude_area": ["0x0", "18x0", "18x28", "0x28"], "compatible_printers": [mach["name"]],
             "compatible_printers_condition": "", "wall_generator": "arachne"})
mach["from"] = "system"; fil["from"] = "system"
mach.update({"printable_area": ["0x0", "256x0", "256x256", "0x256"], "bed_exclude_area": ["0x0", "18x0", "18x28", "0x28"]})
M, Pp, F = (os.path.join(WORK, n) for n in ("machine.json", "process.json", "filament.json"))
json.dump(mach, open(M, "w"), indent=1); json.dump(proc, open(Pp, "w"), indent=1); json.dump(fil, open(F, "w"), indent=1)
fil2 = dict(fil); fil2["filament_colour"] = ["#F2EFE6"]          # same PLA Basic profile, natural colour, AMS slot 2
F2 = os.path.join(WORK, "filament_natural.json"); json.dump(fil2, open(F2, "w"), indent=1)
filg = flat("filament", "Bambu PETG Basic @BBL X1C")               # its compatible_printers lists the P1S 0.4 nozzle
filg["filament_colour"] = ["#000000"]; filg["from"] = "system"
FG = os.path.join(WORK, "filament_petg.json"); json.dump(filg, open(FG, "w"), indent=1)
MATF = {"PLA": (F, fil, PRM["rho"]), "PETG": (FG, filg, PRM["materials"]["PETG"]["rho"])}
TOWER = (200.0, 200.0, 50.0, 50.0)                        # prime tower spot reserved on two-filament plates (x, y, w, h)
proc2 = dict(proc); proc2.update({"name": "pursuit_frame_b_2f", "wipe_tower_x": [f"{TOWER[0] + 5:g}"], "wipe_tower_y": [f"{TOWER[1] + 5:g}"]})
Pp2 = os.path.join(WORK, "process_2f.json"); json.dump(proc2, open(Pp2, "w"), indent=1)
sys.path.insert(0, HERE)
from merge3mf import merge_parts, name_objects_by_part

report = {}
for pname, items in PLATES.items():
    if ONLY and pname not in ONLY:
        continue
    meshes = []
    for path, n in items:
        for _ in range(n):
            m = trimesh.load(os.path.join(HERE, path + ".stl"), force="mesh")
            m.apply_translation(-m.bounds[0])
            meshes.append((os.path.basename(path), m))
    order = sorted(range(len(meshes)), key=lambda i: -(meshes[i][1].extents[0] * meshes[i][1].extents[1]))
    two = any(os.path.basename(p) in COMPANION for p, _ in items)
    rects, files = ([TOWER] if two else []), []
    for k, i in enumerate(order):
        name, m = meshes[i]
        pad = BRIM if name in BRIMMED else 0.0
        r = place(rects, m.extents[0] + 2 * pad, m.extents[1] + 2 * pad, name not in NO_ROTATE)
        if r is None:
            raise SystemExit(f"NO ROOM on {pname} for {name}")
        _, x, y, w, h, rot = r
        rects.append((x, y, w, h))
        mm = m.copy()
        if rot:
            mm.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])); mm.apply_translation(-mm.bounds[0])
        mm.apply_translation([x + pad, y + pad, 0])
        f = os.path.join(WORK, f"{pname}_{k:02d}_{name}.stl"); mm.export(f); files.append((f, name))
        if name in COMPANION:                                   # same transform as the host, so it sits flush in it
            cpath, _ext = COMPANION[name]
            raw_host = trimesh.load(os.path.join(HERE, next(p for p, _ in items if os.path.basename(p) == name) + ".stl"), force="mesh")
            cm = trimesh.load(os.path.join(HERE, cpath + ".stl"), force="mesh")
            Tm = trimesh.transformations.translation_matrix(-raw_host.bounds[0])
            if rot:
                R = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])
                hb = raw_host.copy(); hb.apply_transform(Tm); hb.apply_transform(R)
                Tm = trimesh.transformations.translation_matrix(-hb.bounds[0]) @ R @ Tm
            Tm = trimesh.transformations.translation_matrix([x + pad, y + pad, 0]) @ Tm
            cm.apply_transform(Tm)
            cf = os.path.join(WORK, f"{pname}_{k:02d}_{os.path.basename(cpath)}.stl"); cm.export(cf); files.append((cf, os.path.basename(cpath)))
    raw = f"{pname}_raw.3mf"
    if two:      # keep every part where it is (an assemble list does; plain STL loading drops the diffuser to the bed)
        ext = {os.path.basename(c): e for c, e in COMPANION.values()}
        AL = os.path.join(WORK, f"{pname}_assemble.json")
        json.dump({"plates": [{"plate_name": pname, "need_arrange": False, "objects": [
            {"path": f, "count": 1, "filaments": [ext.get(n, 1)], "assemble_index": [i], "pos_x": [0.0], "pos_y": [0.0], "pos_z": [0.0]}
            for i, (f, n) in enumerate(files)]}]}, open(AL, "w"), indent=1)
        subprocess.run([BS, "--load-settings", M + ";" + Pp2, "--load-filaments", F + ";" + F2, "--load-assemble-list", AL,
                        "--export-3mf", raw, "--outputdir", WORK],
                       stdout=open(os.path.join(WORK, f"log_raw_{pname}.txt"), "w"), stderr=subprocess.STDOUT, check=True)
    else:
        subprocess.run([BS, "--load-settings", M + ";" + Pp, "--load-filaments", MATF[PLATE_MAT.get(pname, "PLA")][0], "--arrange", "0", "--export-3mf", raw,
                        "--outputdir", WORK] + [f for f, _ in files],
                       stdout=open(os.path.join(WORK, f"log_raw_{pname}.txt"), "w"), stderr=subprocess.STDOUT, check=True)
    z = zipfile.ZipFile(os.path.join(WORK, raw)); data = {nm: z.read(nm) for nm in z.namelist()}; z.close()
    if two:
        for host, (cpath, ext_) in COMPANION.items():
            if any(os.path.basename(p) == host for p, _ in items):
                data = merge_parts(data, host, os.path.basename(cpath), ext_)
        data = name_objects_by_part(data)
    cfg = data["Metadata/model_settings.config"].decode()

    def add_brim(mo):
        base = re.sub(r"(\.stl|_\d+)$", "", re.sub(rf"^{pname}_\d+_", "", mo.group(2)))
        extra = ""
        if base in BRIMMED:
            extra += (f'\n    <metadata key="brim_type" value="outer_only"/>\n    <metadata key="brim_width" value="{BRIM:g}"/>'
                      '\n    <metadata key="brim_object_gap" value="0.1"/>')
        for k_, v_ in OBJSET.get(base, {}).items():
            extra += f'\n    <metadata key="{k_}" value="{v_}"/>'
        return mo.group(0) + extra

    cfg = re.sub(r'(<object id="\d+">\s*<metadata key="name" value="([^"]+)"/>)', add_brim, cfg)
    data["Metadata/model_settings.config"] = cfg.encode()
    mod = os.path.join(WORK, f"{pname}_mod.3mf")
    with zipfile.ZipFile(mod, "w", zipfile.ZIP_DEFLATED) as zo:
        for nm, d in data.items():
            zo.writestr(nm, d)
    final = f"{pname}.3mf"
    subprocess.run([BS, "--slice", "0", "--export-3mf", final, "--outputdir", WORK, mod],
                   stdout=open(os.path.join(WORK, f"log_slice_{pname}.txt"), "w"), stderr=subprocess.STDOUT, check=True)
    shutil.copy(os.path.join(WORK, final), os.path.join(OUTD, final))
    zz = zipfile.ZipFile(os.path.join(WORK, final)); g = zz.read("Metadata/plate_1.gcode").decode()
    ps = json.loads(zz.read("Metadata/project_settings.config")); zz.close()
    t = re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip()
    mmf = sum(float(v) for v in re.search(r"total filament length \[mm\] : ([\d.,]+)", g).group(1).split(",") if v)
    mat = PLATE_MAT.get(pname, "PLA"); _f, fprof, rho_f = MATF[mat]
    bed_c, noz_c = fprof["textured_plate_temp"][0], fprof["nozzle_temperature"][0]
    grams = mmf * np.pi * 0.875 ** 2 * rho_f / 1000
    tool_changes = len(re.findall(r"^M620 S1A", g, re.M))
    # filament spent on colour changes: flush into the purge chute + the prime tower (relative E, mm of 1.75 filament)
    flush_mm = tower_mm = 0.0; feat = ""; in_flush = False
    for ln in g.split("\n"):
        if ln.startswith("; FEATURE:"):
            feat = ln[10:].strip()
        elif ln.startswith("; FLUSH_START"):
            in_flush = True
        elif ln.startswith("; FLUSH_END"):
            in_flush = False
        elif ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")) and " E" in ln:
            e = float(re.search(r" E(-?[\d.]+)", ln).group(1))
            if e > 0 and in_flush:
                flush_mm += e
            elif e > 0 and feat == "Prime tower":
                tower_mm += e
    g_per_mm = np.pi * 0.875 ** 2 * rho_f / 1000
    checks = {"bed_type": ps.get("curr_bed_type"), f"bed_{bed_c}C": bool(re.search(rf"^M1[49]0 S{bed_c}\b", g, re.M)),
              "P1S_start_gcode": "machine: P1S" in g, f"nozzle_{noz_c}": bool(re.search(rf"^M10[49] S{noz_c}\b", g, re.M))}
    report[pname] = {"material": mat, "copies": COPIES.get(pname, 1), "time": t, "grams": round(grams, 1),
                     "objects": [n for _, n in files], "brimmed": sorted({n for _, n in files} & BRIMMED),
                     "supported": sorted({n for _, n in files} & {k for k, v in OBJSET.items() if v.get("enable_support") == "1"}),
                     "slot2_changes": tool_changes,
                     "flush_g": round(flush_mm * g_per_mm, 2), "prime_tower_g": round(tower_mm * g_per_mm, 2),
                     "filament_colours": ps.get("filament_colour"), "flush_volumes_matrix": ps.get("flush_volumes_matrix"), **checks,
                     "OK": checks["bed_type"] == BED_TYPE and all(checks[k] for k in checks if k != "bed_type")}
    print(pname, report[pname])
old = os.path.join(OUTD, "plates_report.json")
full = json.load(open(old)) if (ONLY and os.path.exists(old)) else {}
full.update(report)
full = {k: v for k, v in full.items() if k in PLATES}             # plates no longer built drop out of the report
json.dump(full, open(old, "w"), indent=1)
