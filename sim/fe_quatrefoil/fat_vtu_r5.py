"""Corner-node arrays of the worst-case response amplitude (work_fat_r5/worst.npz) for fat_fig_r5.py (ParaView): FQ_VARIANT=r5 python3 -B fat_vtu_r5.py
Scalars: along-layer, across-layer and shear amplitude (MPa) at the unbalance force of the worst G 16, zeta 0.008 point,
the nodes left out of the numbers carry 0 in `used`. Linear tets on the corner nodes of mesh L3; nothing is re-meshed."""
import os, numpy as np, fq_common as c
assert c.VARIANT == "r5"
O = os.path.join(c.HERE, "work_fat_r5"); ms = c.Mesh("L3"); d = np.load(os.path.join(O, "worst.npz"))
a = np.zeros((ms.n, 3)); u = np.zeros(ms.n); a[d["nodes"]] = d["amp_per_N"] * float(d["F"]); u[d["nodes"]] = 1
lut = np.full(ms.n, -1); k = np.unique(ms.tet10[:, :4]); lut[k] = np.arange(len(k))
np.savez(os.path.join(O, "worst_pv.npz"), xyz=ms.xyz[k], tet=lut[ms.tet10[:, :4]], a=a[k], u=u[k])
print("rotor", int(d["rotor"]) + 1, "f", float(d["f"]), "F", float(d["F"]), a.max(0))
