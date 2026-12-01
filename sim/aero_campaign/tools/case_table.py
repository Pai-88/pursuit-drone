"""Table of every solved case of the campaign: configuration, cells, iterations, last residuals and main forces.
Reads <case>/post.json (post_wedge.py, post3d.py) and <case>/case.json; writes data/case_table.csv and prints the
table as Markdown.

    python3 case_table.py [--md]

Forces are those of the air on the parts, in N, with z up. Wedge cases: full-rotor values (the wedge result times
360 / wedge angle, as post_wedge.py gives them). Tags: every number here is a simulation result except the set
thrust of the disks.
"""
import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")


def wedge_row(name, p, c):
    if c.get("duct") is False and "dw" in name:
        conf = "equivalent disk (4 rotors), floor %.0f mm below" % c["floor"] if c.get("floor") else \
            "equivalent disk (4 rotors), free air"
    else:
        what = "lip duct + rotor" if c.get("duct", True) else "open rotor"
        if p.get("floor_mm"):
            conf = "%s, floor %.1f mm below the blade plane" % (what, p["floor_mm"])
            if p.get("exit_to_floor_mm"):
                conf += " (exit %.2f D)" % (p["exit_to_floor_mm"] / 50.8)
        elif p.get("ceiling_mm"):
            conf = "%s, ceiling %.1f mm above the blade plane" % (what, p["ceiling_mm"])
            if p.get("lip_to_ceiling_mm"):
                conf += " (lip %.2f D)" % (p["lip_to_ceiling_mm"] / 50.8)
        else:
            conf = "%s, free air" % what
    r = p.get("residuals", {})
    wall = p.get("F_floor") if p.get("floor_mm") else p.get("F_ceiling")
    forces = "T disk %.4f, T total %.4f, duct %+.1f %% (spread %.2f %%), P %.3f W" % (
        p.get("T_rotor", 0), p.get("T_total", 0), 100 * p.get("T_duct", 0) / max(p.get("T_rotor", 1e-9), 1e-9),
        p.get("T_duct_spread_pct", 0), p.get("P_flux", 0))
    if wall is not None:
        forces += ", wall %.4f" % wall
    return dict(case=name, kind="wedge", configuration=conf, mesh="res %.1f" % c.get("res", 0), cells=p.get("cells"),
                iterations=p.get("iterations"), res_p=r.get("p"), res_Ux=r.get("Ux"), main_forces=forces)


def three_d_row(name, p, c):
    g = p.get("groups", {})
    rot = p.get("rotors", {})
    T = sum(d["T"]["mean"] for d in rot.values())
    P = sum(d["Pax"]["mean"] for d in rot.values())
    fb = g.get("body", {}).get("F", [0, 0, 0])
    fd = (g.get("ducts") or g.get("duct") or {}).get("F", [0, 0, 0])
    flow = c.get("flow", {})
    conf = flow.get("type", "hover")
    if conf == "freestream":
        conf = "forward flight %.1f m/s, pitch %g deg nose down" % (flow.get("V", 0), flow.get("theta_deg", 0))
    walls = c.get("walls") or {}
    if walls:
        conf += ", " + ", ".join("%s on %s" % (v, k) for k, v in walls.items())
    r = p.get("residuals", {})
    forces = "T disks %.4f, body Fz %+.4f (guards %+.4f), body Fx %+.4f, P %.2f W" % (T, fb[2], fd[2], fb[0], P)
    for wname in ("floor", "wall"):
        if wname in g:
            forces += ", %s F %s" % (wname, "(%+.4f %+.4f %+.4f)" % tuple(g[wname]["F"]))
    return dict(case=name, kind="3D", configuration=conf, mesh=os.path.basename(c.get("geom", "")) or "",
                cells=p.get("cells"), iterations=p.get("iterations"), res_p=r.get("p"), res_Ux=r.get("Ux"),
                main_forces=forces)


def main():
    rows = []
    for pj in sorted(glob.glob(os.path.join(ROOT, "*", "post.json"))):
        d = os.path.dirname(pj)
        name = os.path.basename(d)
        if name.startswith("held_") or not os.path.exists(os.path.join(d, "case.json")):
            continue
        p, c = json.load(open(pj)), json.load(open(os.path.join(d, "case.json")))
        if not p.get("iterations"):
            continue
        rows.append(three_d_row(name, p, c) if "rotors" in p else wedge_row(name, p, c))
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "case_table.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if "--md" in sys.argv:
        print("| Case | Configuration | Cells | Iterations | Last residual p, Ux | Main forces (N) |")
        print("|---|---|---|---|---|---|")
        for r in rows:
            print("| `%s` | %s | %s | %s | %.1e, %.1e | %s |" % (r["case"], r["configuration"], format(r["cells"] or 0, ","),
                                                             r["iterations"], r["res_p"] or 0, r["res_Ux"] or 0,
                                                             r["main_forces"]))
    else:
        for r in rows:
            print(r["case"], "|", r["configuration"], "|", r["cells"], r["iterations"], "|", r["main_forces"])


if __name__ == "__main__":
    main()
