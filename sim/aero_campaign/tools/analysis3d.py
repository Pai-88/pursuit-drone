"""Tables of the 3D cases: isolated ducts, the aircraft in hover, forward flight (coefficients and trim), near the
floor, near a wall. Reads <case>/post.json (post3d.py); writes data/*.csv and data/results3d.json.

    python3 analysis3d.py

Conventions. Body axes x forward, y left, z up; forces are the air's force on the aircraft. Rotor disks carry a fixed
thrust T (the same in every case); their reaction (T along each rotor axis) is added for the whole-aircraft force.
"Body" is every solid surface (guards, spokes and pods, plate, canopy, motors, feet, vision tray, camera, boards).
Download = minus the vertical force on the body without the guards (the guards' lip force is reported separately).
Trim: the rotor thrust scaled by k so that the aircraft's net vertical force equals the weight, with the body forces
scaled by k as well (they are set by the rotor-induced flow in hover); power then scales by k^1.5 (calc).
Forward flight, aircraft pitched nose down by theta at airspeed V: the air arrives in body axes along
e_v = (-cos theta, 0, -sin theta); drag D = F . e_v, lift L = F . z_w with z_w = (-sin theta, 0, cos theta) the world
up direction; pitching moment nose up positive, M = -M_y about the centre of gravity. Coefficients use the increment
over hover (the hover forces exist at zero airspeed) on q = rho V^2 / 2, S = 4 pi R^2 (the four disks), c = wheelbase.
"""
import csv
import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
RHO, G = 1.2, 9.80665
W = 0.13169 * G                                 # all-up as ordered, 131.69 g (est)
R = 0.0254
S_REF = 4 * math.pi * R ** 2
C_REF = 0.114


def P(name):
    p = os.path.join(ROOT, name, "post.json")
    return json.load(open(p)) if os.path.exists(p) else None


def vec(g, key="F"):
    return g[key] if g else [0.0, 0.0, 0.0]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def hover_table(post, label):
    g = post["groups"]
    rot = post["rotors"]
    T = sum(d["T"]["mean"] for d in rot.values())
    Fb = vec(g.get("body"))
    ducts = vec(g.get("ducts"))
    Fz_total = T + Fb[2]
    k = W / Fz_total
    comp = {}
    for name in ("core", "spokes", "motors", "canopy", "feet", "vision", "camera", "boards"):
        if name in g:
            comp[name] = -g[name]["F"][2]
    rows = []
    for rn in sorted(rot):
        i = rn[1]
        d = rot[rn]
        rows.append(dict(case=label, rotor=rn, T_disk=d["T"]["mean"], F_duct_z=g.get("duct" + i, {}).get("F", [0, 0, 0])[2],
                         F_spokes_z=g.get("spokes" + i, {}).get("F", [0, 0, 0])[2], Pax=d["Pax"]["mean"],
                         Pax_spread=d["Pax"]["spread"], u_up=d.get("u_up", {}).get("mean"), u_dn=d.get("u_dn", {}).get("mean")))
    tot = dict(case=label, cells=post.get("cells"), iterations=post.get("iterations"), T_disks=T, F_body=Fb,
               F_ducts_z=ducts[2], download_without_guards=-(Fb[2] - ducts[2]), download_parts=comp,
               Fz_total=Fz_total, k_trim=k, T_disk_trim=T / len(rot) * k, P_sum=sum(r["Pax"] for r in rows),
               P_trim=sum(r["Pax"] for r in rows) * k ** 1.5, M_body=vec(g.get("body"), "M"),
               M_total=post.get("aircraft", {}).get("M_total"), residuals=post.get("residuals"))
    return rows, tot


def forward_rows(hov, mesh, pattern=None):
    out = []
    Fh = vec(hov["groups"].get("body"))
    Mh = vec(hov["groups"].get("body"), "M")
    Ph = sum(d["Pax"]["mean"] for d in hov["rotors"].values())
    for p in sorted(glob.glob(os.path.join(ROOT, pattern or ("v_fwd_V*_p*_%s" % mesh)))):
        post = P(os.path.basename(p))
        if not post:
            continue
        cj = json.load(open(os.path.join(p, "case.json")))
        V, th = cj["flow"]["V"], math.radians(cj["flow"]["theta_deg"])
        ev = [-math.cos(th), 0.0, -math.sin(th)]
        zw = [-math.sin(th), 0.0, math.cos(th)]
        xw = [math.cos(th), 0.0, math.sin(th)]
        F = vec(post["groups"].get("body"))
        M = vec(post["groups"].get("body"), "M")
        dF = [a - b for a, b in zip(F, Fh)]
        q = 0.5 * RHO * V * V
        T = sum(d["T"]["mean"] for d in post["rotors"].values())
        Ftot = [F[0], F[1], F[2] + T]
        D, L = dot(F, ev), dot(F, zw)
        dD, dL = dot(dF, ev), dot(dF, zw)
        dM = -(M[1] - Mh[1])
        Pax = sum(d["Pax"]["mean"] for d in post["rotors"].values())
        out.append(dict(case=post["case"], mesh=mesh, V=V, theta_deg=cj["flow"]["theta_deg"], iterations=post.get("iterations"),
                        D_body=D, L_body=L, M_body_noseup=-M[1], dD=dD, dL=dL, dM_noseup=dM, CdA_increment=dD / q,
                        CD=dD / (q * S_REF), CL=dL / (q * S_REF), Cm=dM / (q * S_REF * C_REF),
                        F_world_x_total=dot(Ftot, xw), F_world_z_total=dot(Ftot, zw), P_sum=Pax, P_ratio_hover=Pax / Ph,
                        F_spread_z=post["groups"]["body"]["F_spread"][2], F_spread_x=post["groups"]["body"]["F_spread"][0],
                        residuals=post.get("residuals")))
    return out


def trim(rows):
    """Pitch at which the horizontal force balances with the vertical force equal to the weight, per speed (calc):
    tan(theta) = D(theta) / (k T_sum cos(theta)) ~ D / (W - L_body); linear interpolation of the computed pitches."""
    res = {}
    for V in sorted({r["V"] for r in rows}):
        rs = sorted([r for r in rows if r["V"] == V], key=lambda r: r["theta_deg"])
        f = [(r["theta_deg"], math.degrees(math.atan2(r["D_body"], W - r["L_body"])) - r["theta_deg"]) for r in rs]
        th = None
        for (a, fa), (b, fb) in zip(f[:-1], f[1:]):
            if fa == 0 or fa * fb < 0:
                th = a + (b - a) * fa / (fa - fb)
                break
        if th is None and f:
            th = f[0][0] + f[0][1]                   # outside the computed range: first-order step
        res[V] = dict(theta_trim_deg=th, rows=len(rs))
    return res


def main():
    os.makedirs(DATA, exist_ok=True)
    out = {}
    for iso in ("iso_bead_m1", "iso_bead_m2", "iso_guard_m1", "iso_guard_m2"):
        p = P(iso)
        if p:
            g = p["groups"]
            d = list(p["rotors"].values())[0]
            out[iso] = dict(cells=p["cells"], iterations=p.get("iterations"), T_disk=d["T"]["mean"],
                            F_duct_z=g.get("duct", {}).get("F", [0, 0, 0])[2], F_motor_z=g.get("motors", {}).get("F", [0, 0, 0])[2],
                            Pax=d["Pax"]["mean"], Pax_spread=d["Pax"]["spread"], u_up=d.get("u_up", {}).get("mean"),
                            u_dn=d.get("u_dn", {}).get("mean"), residuals=p.get("residuals"),
                            F_duct_spread=g.get("duct", {}).get("F_spread", [0, 0, 0])[2])
    rot_rows, hov = [], {}
    for m in ("m1", "m2"):
        p = P("v_hover_%s" % m)
        if p:
            rr, tot = hover_table(p, "v_hover_%s" % m)
            rot_rows += rr
            hov[m] = tot
            fr = forward_rows(p, m)
            out["forward_%s" % m] = fr
            out["trim_%s" % m] = trim(fr)
    out["hover"] = hov
    out["hover_rotors"] = rot_rows
    for kind in ("v_ground_h014", "v_ground_h050", "v_ground_h120", "v_wall_d300", "v_wall_d600", "v_dw_h800"):
        for m in ("m1", "m2"):
            p = P("%s_%s" % (kind, m))
            if p and m in hov:
                rr, tot = hover_table(p, "%s_%s" % (kind, m))
                tot["rotors"] = rr
                tot["Fz_ratio_vs_free"] = tot["Fz_total"] / hov[m]["Fz_total"]
                tot["P_ratio_vs_free"] = tot["P_sum"] / hov[m]["P_sum"]
                tot["T_equal_power_ratio"] = (hov[m]["P_sum"] / tot["P_sum"]) ** (2 / 3) * tot["Fz_total"] / hov[m]["Fz_total"]
                for wall in ("floor", "wall"):
                    if wall in p["groups"]:
                        tot["F_" + wall] = p["groups"][wall]["F"]
                out["%s_%s" % (kind, m)] = tot
    json.dump(out, open(os.path.join(DATA, "results3d.json"), "w"), indent=1, default=float)
    if rot_rows:
        with open(os.path.join(DATA, "hover_rotors.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rot_rows[0]))
            w.writeheader()
            w.writerows(rot_rows)
    for m in ("m1", "m2"):
        fr = out.get("forward_%s" % m)
        if fr:
            with open(os.path.join(DATA, "forward_%s.csv" % m), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=[k for k in fr[0] if k != "residuals"], extrasaction="ignore")
                w.writeheader()
                w.writerows(fr)
    print(json.dumps({k: v for k, v in out.items() if k in ("hover",) or k.startswith("iso") or k.startswith("trim")},
                     indent=1, default=float)[:4000])


def pipetest():
    """The pipeline test on the CAD export of 22 Nov 17:07 to 17:12: same tables, written to data/pipetest_*.
    Not a result: 400 hover iterations, 100 forward-flight iterations."""
    out = {}
    p = P("pipetest_hover_m1")
    if p:
        rr, tot = hover_table(p, "pipetest_hover_m1")
        out["hover"] = tot
        out["hover_rotors"] = rr
        out["forward"] = forward_rows(p, "m1", pattern="pipetest_fwd_V*")
    for k in ("smoke_ground", "smoke_wall", "smoke_dw"):
        q = P(k)
        if q:
            out[k] = dict(cells=q.get("cells"), iterations=q.get("iterations"), F_body=q["groups"].get("body", {}).get("F"),
                          walls={g: q["groups"][g]["F"] for g in ("floor", "wall") if g in q["groups"]})
    json.dump(out, open(os.path.join(DATA, "pipetest_results.json"), "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float)[:3000])


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--pipetest"]:
        pipetest()
    else:
        main()
