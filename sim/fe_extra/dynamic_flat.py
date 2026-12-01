"""CalculiX direct time integration of a flat drop: the check of the modal drop model (drop_dynamic.py).

    python3 dynamic_flat.py              write work/T_flat.inp and run it
    python3 dynamic_flat.py post         read the result

Same aircraft and mass model as modal_cases.py. The whole aircraft moves down at 1 m/s (*INITIAL CONDITIONS,
TYPE=VELOCITY); at t = 0 the four foot rings are held in z (step 1, *DYNAMIC, implicit, fixed increment). Step 1 ends
at the separation time of the modal model (drop_dynamic.py, first zero of the floor force); step 2 releases the feet
and follows the free flight. Response is linear, so stresses scale with the impact speed. The default numerical
damping of CalculiX's alpha method (alpha -0.05) is the only damping.

post also checks the momentum: the centre of mass, from the displacements and the mass model, moves at constant speed
in free flight; that speed gives the floor's impulse, compared with the modal model's.

Writes work/T_flat.frd/.dat and work/drop_T_flat.json.
"""
import json
import os
import sys

import numpy as np

import hotspot as hs
import modal_cases as mc
import xcommon as x

c, fc = x.c, x.fc
DT = 1.0e-4          # s
T_FREE = 4.0e-3      # s of free flight
OUT_EVERY = 2        # increments between field outputs (0.2 ms)


def linear_rigid(fr, meta, model):
    """Replace each *RIGID BODY (a nonlinear MPC in CalculiX, which makes every increment iterate) by its linear form:
    u = u_ref + phi x (x - x_ref) for every node of the body, as *EQUATION cards."""
    bodies = [(fr.nodes_of(fr.seat_faces(i)), meta["rigid"][f"motor{i + 1}"]) for i in range(4)]
    bodies.append((fr.nodes_of(fr.saddle_faces()), meta["rigid"]["cell"]))
    eqs = []
    for nodes, r in bodies:
        for n in nodes:
            d = fr.xyz[n] - np.array(r["ref_xyz"])
            rows = ((1, ((2, d[2]), (3, -d[1]))), (2, ((3, d[0]), (1, -d[2]))), (3, ((1, d[1]), (2, -d[0]))))
            for dof, rterms in rows:
                eqs.append(fc.equation([(int(n) + 1, dof, 1.0), (r["ref"], dof, -1.0)]
                                       + [(r["rot"], rd, -cf) for rd, cf in rterms]))
    lines = [l for l in model.split("\n") if not l.startswith("*RIGID BODY")]
    return "\n".join(lines) + "".join(eqs)


def build(fr, t_sep):
    txt, meta = mc.build(fr, "M_flat")
    model = linear_rigid(fr, meta, txt.split("*BOUNDARY\n")[0])
    held = np.array(meta["held_nodes"], dtype=int)
    extra_ids = sorted(int(l.split(",")[0]) for l in model.split("*NODE, NSET=NEXTRA\n")[1].split("*")[0].strip().split("\n"))
    rot = {r["rot"] for r in meta["rigid"].values()}
    move = np.setdiff1d(np.arange(1, fr.n + 1), held)
    move = np.concatenate([move, [e for e in extra_ids if e not in rot]])
    dummy = max(extra_ids) + 1
    model = model.replace("*NODE, NSET=NEXTRA\n", f"*NODE, NSET=NDUMMY\n{dummy},0.,0.,-50.\n*NODE, NSET=NEXTRA\n")
    out = [model, c.nset("NFOOT", held), c.nset("NMOVE", move),
           "*INITIAL CONDITIONS, TYPE=VELOCITY\nNMOVE,3,-1000.\n",
           f"*STEP, INC=100000\n*DYNAMIC, DIRECT\n{DT:.6e},{t_sep:.6e}\n*BOUNDARY\nNFOOT,3,3\nNDUMMY,1,3\n",
           "*NODE PRINT, NSET=NFOOT, TOTALS=ONLY\nRF\n",
           f"*NODE FILE, FREQUENCY={OUT_EVERY}\nU\n*EL FILE, FREQUENCY={OUT_EVERY}\nS\n*END STEP\n",
           f"*STEP, INC=100000\n*DYNAMIC, DIRECT\n{DT:.6e},{T_FREE:.6e}\n*BOUNDARY, OP=NEW\nNDUMMY,1,3\n",
           f"*NODE FILE, FREQUENCY={OUT_EVERY}\nU\n*EL FILE, FREQUENCY={OUT_EVERY}\nS\n*END STEP\n"]
    return "".join(out), meta


def post(fr):
    F = hs.Field(fr)
    meta = x.jload("M_flat_meta.json")
    held = np.array(meta["held_nodes"], dtype=int) - 1
    keep = F.exclusion(held)
    steps = c.read_frd(os.path.join(x.WORK, "T_flat.frd"), fr.n + x.N_EXTRA + 1, want=("DISP", "STRESS"))
    info = x.jload("T_flat_meta.json")
    rows = []
    best = {k: (-1e30, -1, 0) for k in hs.COMPONENTS}
    for i, st in enumerate(steps):
        S = np.nan_to_num(st["STRESS"][:fr.n])
        h = F.hot(S, keep)
        tt = info["output_times_s"][i] if i < len(info["output_times_s"]) else None
        rows.append({"t_ms": tt * 1e3 if tt is not None else None, **{k: h[k]["hot_MPa"] for k in hs.COMPONENTS}})
        for k in hs.COMPONENTS:
            if h[k]["hot_MPa"] > best[k][0]:
                best[k] = (h[k]["hot_MPa"], h[k]["hot_node"], i)
    rf = []
    for title, r in c.read_dat_blocks(os.path.join(x.WORK, "T_flat.dat")):
        if title.startswith("total force"):
            rf.append(float(r[0][2]))
    # momentum check: height of the centre of mass from every displacement output (consistent mass of the mesh plus
    # the carried masses). In free flight it moves at constant speed; that speed against the 1 m/s of the drop gives
    # the impulse of the floor, to compare with the modal model's (drop_dyn_M_flat.json, impulse_over_mV).
    # The frd holds the mesh nodes only: the reference, rotation and carried-mass nodes of the rigid bodies (65 g of
    # the 110 g) are rebuilt from the rigid motion of the seat and saddle nodes, as modal_store does for the modes.
    from drop_dynamic import MassOp
    import modal_store as ms
    mop = MassOp(fr, meta)
    extra = ms.extra_nodes("T_flat")
    bodies = ms.rigid_bodies(fr, meta)
    Dz = np.zeros((fr.n + x.N_EXTRA + 1, 3))
    Dz[:, 2] = 1.0
    m_tot = mop.inner(Dz, Dz)
    zc = np.array([mop.inner(Dz, ms.fill_extra(fr, np.nan_to_num(st["DISP"]), bodies, extra)) / m_tot
                   for st in steps])
    tt = np.array(info["output_times_s"][:len(steps)])
    free = tt > info["t_sep_s"] + 1e-9
    v_after = float(np.polyfit(tt[free], zc[free], 1)[0]) if free.sum() >= 2 else None      # mm/s
    fit_rms = float(np.std(zc[free] - np.polyval(np.polyfit(tt[free], zc[free], 1), tt[free]))) if v_after else None
    # floor force from the acceleration of the centre of mass (second difference over the 0.2 ms outputs, z = 0 at
    # t = 0): the printed reaction of the held feet (floor_force_N_history) carries the ringing of the foot rings at
    # the step rate and is not used
    z0 = np.concatenate([[0.0], zc])
    h = tt[1] - tt[0]
    f_cm = m_tot * (z0[2:] - 2 * z0[1:-1] + z0[:-2]) / h ** 2           # t (mm/s2) -> N
    res = {"case": "T_flat", "V_mps": 1.0, "dt_s": DT, "t_sep_s": info["t_sep_s"], "n_outputs": len(steps),
           "floor_force_N_history": rf, "peak_floor_force_N": max(rf) if rf else None,
           "floor_force_from_cm_N": {"t_ms": (tt[:-1] * 1e3).tolist(), "N": f_cm.tolist()},
           "peak_floor_force_from_cm_N": float(f_cm.max()),
           "mass_g": m_tot * 1e6, "z_cm_mm_history": zc.tolist(),
           "v_cm_after_mps": v_after / 1e3 if v_after is not None else None,
           "z_cm_free_fit_rms_mm": fit_rms,
           "impulse_over_mV": (v_after / 1e3 + 1.0) if v_after is not None else None,
           "hot_history": rows,
           "hot_per_mps": {k: {"MPa": best[k][0], "node": best[k][1], "at_mm": fr.xyz[best[k][1]].round(2).tolist(),
                               "region": str(F.name[best[k][1]]), "output": best[k][2],
                               "t_ms": rows[best[k][2]]["t_ms"]} for k in hs.COMPONENTS}}
    x.jdump(res, "drop_T_flat.json")
    x.log("T_flat", {k: (round(v["MPa"], 2), v["region"], v["t_ms"]) for k, v in res["hot_per_mps"].items()},
          "peak floor force", res["peak_floor_force_N"], "mass_g", round(res["mass_g"], 2),
          "impulse/mV", res["impulse_over_mV"], "fit rms mm", res["z_cm_free_fit_rms_mm"],
          "peak floor force from the centre of mass", res["peak_floor_force_from_cm_N"])


def main(argv):
    fr = fc.Frame(x.TAG)
    if argv and argv[0] == "post":
        post(fr)
        return
    t_sep = x.jload("drop_dyn_M_flat.json")["contact_time_ms"] * 1e-3
    n1 = int(round(t_sep / DT))
    t_sep = n1 * DT
    txt, meta = build(fr, t_sep)
    open(os.path.join(x.WORK, "T_flat.inp"), "w").write(txt)
    n2 = int(round(T_FREE / DT))
    times = [DT * k for k in range(OUT_EVERY, n1 + 1, OUT_EVERY)]
    if n1 % OUT_EVERY:
        times.append(n1 * DT)           # the last increment of a step is always written
    times += [t_sep + DT * k for k in range(OUT_EVERY, n2 + 1, OUT_EVERY)]
    info = {"t_sep_s": t_sep, "dt_s": DT, "output_times_s": times}
    x.jdump(info, "T_flat_meta.json")
    if "--deck-only" in argv:
        return
    info["solve_s"] = round(x.run("T_flat"), 1)
    x.jdump(info, "T_flat_meta.json")
    post(fr)


if __name__ == "__main__":
    main(sys.argv[1:])
