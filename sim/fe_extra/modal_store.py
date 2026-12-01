"""Read the modes of a modal case (work/<case>.frd/.dat) once and keep them compactly in work/<case>_modes.npz.

    python3 modal_store.py M_flat M_g1t10 M_corner M_nose M_free

Kept: frequencies (Hz); displacement of every mesh node and of the deck's extra nodes (reference, rotation and
carried-mass nodes, which a frequency step does not write to the frd: they are rebuilt from the rigid-body motion of
the frame nodes each body is tied to); nodal stress of every mesh node (float32). Modes are mass-normalised by
CalculiX (checked in docs/record/notes/drop_fatigue.md section 3).
"""
import os
import sys

import numpy as np

import xcommon as x

c, fc = x.c, x.fc


def extra_nodes(case):
    """Coordinates of the deck's extra nodes: {id: xyz}."""
    out, on = {}, False
    for l in open(os.path.join(x.WORK, f"{case}.inp")):
        if l.startswith("*"):
            on = l.upper().startswith("*NODE, NSET=NEXTRA")
            continue
        if on:
            p = l.split(",")
            out[int(p[0])] = np.array([float(v) for v in p[1:4]])
    return out


def rigid_fit(fr, U, nodes0, ref_xyz):
    """Translation of the reference point and rotation vector of a rigid body from its node displacements."""
    r = fr.xyz[nodes0] - np.asarray(ref_xyz)
    A = np.zeros((3 * len(nodes0), 6))
    for k in range(3):
        A[k::3, k] = 1.0
    A[0::3, 4], A[0::3, 5] = r[:, 2], -r[:, 1]
    A[1::3, 5], A[1::3, 3] = r[:, 0], -r[:, 2]
    A[2::3, 3], A[2::3, 4] = r[:, 1], -r[:, 0]
    sol, *_ = np.linalg.lstsq(A, U[nodes0].reshape(-1), rcond=None)
    return sol[:3], sol[3:]


def rigid_bodies(fr, meta):
    out = []
    for i in range(4):
        r = meta["rigid"][f"motor{i + 1}"]
        out.append((r["ref"], r["rot"], np.array(r["ref_xyz"]), fr.nodes_of(fr.seat_faces(i))))
    r = meta["rigid"]["cell"]
    out.append((r["ref"], r["rot"], np.array(r["ref_xyz"]), fr.nodes_of(fr.saddle_faces())))
    return out


def fill_extra(fr, U, bodies, extra):
    refs = sorted(b[0] for b in bodies)
    fits = {}
    for ref, rot, rxyz, nodes in bodies:
        u0, ph = rigid_fit(fr, U, nodes, rxyz)
        fits[ref] = (u0, ph, rxyz, rot)
    for e in sorted(extra):
        owner = max(r for r in refs if r <= e)
        u0, ph, rxyz, rot = fits[owner]
        U[e - 1] = ph if e == rot else u0 + np.cross(ph, extra[e] - rxyz)
    return U


def store(fr, case):
    meta = x.jload(f"{case}_meta.json")
    fq = c.read_dat_eigen(os.path.join(x.WORK, f"{case}.dat"))
    extra = extra_nodes(case)
    n_all = max(extra) if extra else fr.n
    bodies = rigid_bodies(fr, meta)
    nm = len(fq)
    U = np.zeros((nm, n_all, 3), dtype=np.float32)
    S = np.zeros((nm, fr.n, 6), dtype=np.float32)
    k = 0
    for st in iter_frd(fr, case, n_all):
        Uk = fill_extra(fr, st["DISP"], bodies, extra)
        U[k] = Uk[:n_all]
        S[k] = np.nan_to_num(st["STRESS"][:fr.n])
        k += 1
    if k != nm:
        raise SystemExit(f"{case}: {k} modes in the frd, {nm} in the dat")
    np.savez(os.path.join(x.WORK, f"{case}_modes.npz"), fq=fq, U=U, S=S, n_mesh=fr.n,
             extra_ids=np.array(sorted(extra)), extra_xyz=np.array([extra[e] for e in sorted(extra)]))
    x.log(case, nm, "modes stored", round(fq[0], 3), "to", round(fq[-1], 1), "Hz")


def iter_frd(fr, case, n_all):
    """One mode at a time (the free case holds 150 modes: not all in memory at once in float64)."""
    import mmap
    fn = os.path.join(x.WORK, f"{case}.frd")
    with open(fn, "rb") as fh:
        buf = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        pos, cur = 0, None
        while True:
            pos = buf.find(b"\n -4  ", pos)
            if pos < 0:
                break
            name = buf[pos + 6:pos + 14].split()[0].decode()
            first = buf.find(b"\n -1", pos)
            if name in ("DISP", "STRESS") and first > 0:
                ncomp = 3 if name == "DISP" else 6
                ids, vals, end = c._block_to_array(buf, first + 1, ncomp)
                arr = np.full((n_all + 1, ncomp), np.nan)
                ok = ids <= n_all
                arr[ids[ok] - 1] = vals[ok]
                if name == "DISP":
                    if cur is not None:
                        yield cur
                    cur = {"DISP": arr}
                else:
                    cur["STRESS"] = arr
                pos = end
            else:
                pos += 6
        if cur is not None:
            yield cur
        buf.close()


if __name__ == "__main__":
    fr = fc.Frame(x.TAG)
    for case in sys.argv[1:]:
        store(fr, case)
