#!/usr/bin/env python3
"""PURSUIT-1 carrier board: resistance, copper mass and temperature rise of the battery path, from the real copper.

    copper_solve.py <copper.json> <out.md>

Electrical: each net is a resistive sheet on a 0.1 mm grid, with soldered pads as equipotentials and vias as resistors.
Thermal: the whole board is one conducting sheet on a 0.2 mm grid, cooled by still air on both faces, with no prop wash.
This is a design calculation. Nothing here has been measured.
"""
import json
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union

RHO = 1.72e-8        # copper, ohm m, 20 C
K_CU, K_FR4 = 390.0, 0.30         # W/m K
RC_CU, RC_FR4 = 3.45e6, 2.0e6     # J/m3 K
T_BOARD = 0.8e-3     # m
H_AIR = 10.0         # W/m2 K, still air (est)
R_FUSE = 2.3e-3      # Bel 0ACA-9200-TE, the higher of the two 20 A fuses (spec)
ESR = 10e-3          # one APXF capacitor (spec)
PLATE = 25e-6        # via plating (est)
BURST_S = 10.0       # burst length used for the rise (est)
LIMIT_RUN_S = 60.0   # how long a burst is followed when looking for the capacitor limit
CAP_LIMIT_K = 80.0   # capacitor rating 105 C less a 25 C room
FUSE_PADS = {"F1": ("F1.1", "F1.2"), "F2": ("F2.1", "F2.2")}
CASES = {   # pack 1 A, pack 2 A, ripple per capacitor A rms (circuit 7, release e: 4 x 330 uF, clocks locked, ngspice)
    "Hover, two packs": (4.35, 4.35, 2.95),
    "Burst, two packs": (12.0, 12.0, 4.70),
    "Burst, one fuse open": (24.0, 0.0, 4.88),
}


def geom(parts):
    return unary_union([Polygon(p["shell"], p["holes"]).buffer(0) for p in parts if len(p["shell"]) > 2])


class Grid:
    def __init__(self, bounds, h):
        self.h = h
        self.x0, self.y0 = bounds[0], bounds[1]
        self.nx = int(np.ceil((bounds[2] - bounds[0]) / h))
        self.ny = int(np.ceil((bounds[3] - bounds[1]) / h))
        self.xs = self.x0 + (np.arange(self.nx) + 0.5) * h
        self.ys = self.y0 + (np.arange(self.ny) + 0.5) * h
        self.X, self.Y = np.meshgrid(self.xs, self.ys)

    def mask(self, g):
        return shapely.contains_xy(g, self.X, self.Y) if not g.is_empty else np.zeros_like(self.X, bool)

    def cell(self, x, y):
        return (min(self.ny - 1, max(0, int((y - self.y0) / self.h))), min(self.nx - 1, max(0, int((x - self.x0) / self.h))))


def edges(idx, g):
    a, b = [], []
    for u, v in ((idx[:, :-1], idx[:, 1:]), (idx[:-1, :], idx[1:, :])):
        ok = (u >= 0) & (v >= 0)
        a.append(u[ok])
        b.append(v[ok])
    a, b = np.concatenate(a), np.concatenate(b)
    return a, b, np.full(a.size, g)


class Net:
    """One net on both layers. terminals: pad name -> True for each soldered pad."""

    def __init__(self, data, name, grid, t_cu, terminals):
        self.grid, self.t = grid, t_cu
        sigma_t = t_cu / RHO
        self.m = {s: grid.mask(geom(data["copper"][s].get(name, []))) for s in "FB"}
        self.idx = {}
        n = 0
        for s in "FB":
            arr = -np.ones(self.m[s].shape, int)
            c = int(self.m[s].sum())
            arr[self.m[s]] = np.arange(n, n + c)
            self.idx[s] = arr
            n += c
        a, b, g = [], [], []
        for s in "FB":
            u, v, w = edges(self.idx[s], sigma_t)
            a.append(u), b.append(v), g.append(w)
        links = [(v["at"], np.pi * (v["drill"] * 1e-3 + PLATE) * PLATE / (RHO * T_BOARD)) for v in data["vias"] if v["net"] == name]
        links += [(p["at"], np.pi * (0.9e-3 + PLATE) * PLATE / (RHO * T_BOARD)) for p in data["pads"].values()
                  if p["net"] == name and p["th"]]
        la, lb, lg = [], [], []
        for at, gv in links:
            r, c = grid.cell(*at)
            if self.idx["F"][r, c] >= 0 and self.idx["B"][r, c] >= 0:
                la.append(self.idx["F"][r, c]), lb.append(self.idx["B"][r, c]), lg.append(gv)
        a.append(np.array(la, int)), b.append(np.array(lb, int)), g.append(np.array(lg, float))
        self.a, self.b, self.g = np.concatenate(a), np.concatenate(b), np.concatenate(g)
        # a soldered pad is one node
        self.rep = np.arange(n)
        self.term = {}
        for key in terminals:
            cells = []
            for s, parts in data["pads"][key]["shape"].items():
                pm = grid.mask(geom(parts)) & self.m[s]
                cells.append(self.idx[s][pm])
            cells = np.concatenate(cells)
            if cells.size == 0:
                raise SystemExit(f"{key} has no copper on {name}")
            self.rep[cells] = cells[0]
            self.term[key] = cells[0]
        keep = np.unique(self.rep)
        self.node = -np.ones(n, int)
        self.node[keep] = np.arange(keep.size)
        ra, rb = self.node[self.rep[self.a]], self.node[self.rep[self.b]]
        ok = ra != rb
        graph = sp.coo_matrix((np.ones(ok.sum()), (ra[ok], rb[ok])), shape=(keep.size, keep.size))
        _, lab = sp.csgraph.connected_components(graph, directed=False)
        main = lab[self.node[next(iter(self.term.values()))]]
        for key, c in self.term.items():
            if lab[self.node[c]] != main:
                raise SystemExit(f"{key} is not connected to the rest of {name}")
        live = np.where(lab == main)[0]
        remap = -np.ones(keep.size, int)
        remap[live] = np.arange(live.size)
        self.ra, self.rb = remap[ra], remap[rb]
        use = ok & (self.ra >= 0) & (self.rb >= 0)
        self.ra, self.rb, self.ge = self.ra[use], self.rb[use], self.g[use]
        self.ca, self.cb = self.a[use], self.b[use]
        self.remap, self.size = remap, live.size
        L = sp.coo_matrix((np.r_[self.ge, self.ge, -self.ge, -self.ge],
                           (np.r_[self.ra, self.rb, self.ra, self.rb], np.r_[self.ra, self.rb, self.rb, self.ra])),
                          shape=(self.size, self.size)).tocsc()
        self.gnd = self.tnode(next(iter(self.term)))
        free = np.delete(np.arange(self.size), self.gnd)
        self.free = free
        self.lu = sl.splu(L[free][:, free].tocsc())
        # cell centres, for moving the heat onto the thermal grid
        self.cx, self.cy = np.zeros(n), np.zeros(n)
        for s in "FB":
            self.cx[self.idx[s][self.m[s]]] = grid.X[self.m[s]]
            self.cy[self.idx[s][self.m[s]]] = grid.Y[self.m[s]]

    def tnode(self, key):
        return self.remap[self.node[self.term[key]]]

    def solve(self, currents):
        i = np.zeros(self.size)
        for key, amps in currents.items():
            i[self.tnode(key)] += amps
        v = np.zeros(self.size)
        v[self.free] = self.lu.solve(i[self.free])
        dv = v[self.ra] - v[self.rb]
        p = self.ge * dv * dv
        return p.sum(), p, v


def add_heat(q, tg, x, y, p):
    r = np.clip(((y - tg.y0) / tg.h).astype(int), 0, tg.ny - 1)
    c = np.clip(((x - tg.x0) / tg.h).astype(int), 0, tg.nx - 1)
    np.add.at(q, (r, c), p)


def run(data, t_cu):
    outline = geom(data["outline"])
    eg = Grid(outline.bounds, 0.1)
    nets = {
        "PACK1": Net(data, "/PACK1", eg, t_cu, ["WP1.1", "F1.1"]),
        "PACK2": Net(data, "/PACK2", eg, t_cu, ["WP6.1", "F2.1"]),
        "VBAT": Net(data, "/VBAT", eg, t_cu, ["F1.2", "F2.2", "WP3.1"]),
        "GND": Net(data, "GND", eg, t_cu, ["WP2.1", "WP5.1", "WP4.1"]),
    }
    tg = Grid(outline.bounds, 0.2)
    board = tg.mask(outline)
    mf = tg.mask(unary_union([geom(v) for v in data["copper"]["F"].values()]))
    mb = tg.mask(unary_union([geom(v) for v in data["copper"]["B"].values()]))
    idx = -np.ones(board.shape, int)
    idx[board] = np.arange(int(board.sum()))
    kt = K_FR4 * T_BOARD + K_CU * t_cu * (mf.astype(float) + mb.astype(float))
    area = (tg.h * 1e-3) ** 2
    cap = (area * (RC_FR4 * T_BOARD + RC_CU * t_cu * (mf.astype(float) + mb.astype(float))))[board]
    a, b, g = [], [], []
    for (u, v, ku, kv) in ((idx[:, :-1], idx[:, 1:], kt[:, :-1], kt[:, 1:]), (idx[:-1, :], idx[1:, :], kt[:-1, :], kt[1:, :])):
        ok = (u >= 0) & (v >= 0)
        a.append(u[ok]), b.append(v[ok]), g.append(2 * ku[ok] * kv[ok] / (ku[ok] + kv[ok]))
    a, b, g = np.concatenate(a), np.concatenate(b), np.concatenate(g)
    n = int(board.sum())
    K = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(n, n)).tocsc()
    K = K + sp.diags(np.full(n, 2 * H_AIR * area), format="csc")
    steady = sl.splu(K)
    dt = 0.25
    step = sl.splu((K + sp.diags(cap / dt, format="csc")).tocsc())
    padmask = {}
    for k in ("F1.1", "F1.2", "F2.1", "F2.2") + tuple(f"C{n}.{e}" for n in (1, 2, 3, 4) for e in (1, 2)):
        parts = [x for v in data["pads"][k]["shape"].values() for x in v]
        padmask[k] = tg.mask(geom(parts)) & board
        if not padmask[k].any():
            raise SystemExit(f"{k} has no cells on the thermal grid")
    capcells = np.zeros(board.shape, bool)
    for k, m in padmask.items():
        if k[0] == "C":
            capcells |= m

    def heat(i1, i2, ripple):
        itot = i1 + i2
        cases = {
            "PACK1": {"WP1.1": i1, "F1.1": -i1},
            "PACK2": {"WP6.1": i2, "F2.1": -i2},
            "VBAT": {"F1.2": i1, "F2.2": i2, "WP3.1": -itot},
            "GND": {"WP4.1": itot, "WP2.1": -i1, "WP5.1": -i2},
        }
        q = np.zeros(board.shape)
        pcu = 0.0
        by = {}
        for name, cur in cases.items():
            if not any(cur.values()):
                by[name] = 0.0
                continue
            total, p, _v = nets[name].solve(cur)
            by[name] = total
            pcu += total
            add_heat(q, tg, nets[name].cx[nets[name].ca], nets[name].cy[nets[name].ca], p / 2)
            add_heat(q, tg, nets[name].cx[nets[name].cb], nets[name].cy[nets[name].cb], p / 2)
        pf = {"F1": i1 * i1 * R_FUSE, "F2": i2 * i2 * R_FUSE}
        for ref, (p1, p2) in FUSE_PADS.items():
            for key in (p1, p2):
                m = padmask[key]
                q[m] += pf[ref] / 2 / m.sum()
        pc = ripple * ripple * ESR
        for ref in ("C1", "C2", "C3", "C4"):
            for key in (ref + ".1", ref + ".2"):
                m = padmask[key]
                q[m] += pc / 2 / m.sum()
        return q[board], pcu, sum(pf.values()), pc * 4, by

    out = {}
    q0, *_ = heat(*CASES["Hover, two packs"])
    hover = steady.solve(q0)
    for name, (i1, i2, rip) in CASES.items():
        q, pcu, pfuse, pcap, by = heat(i1, i2, rip)
        if name.startswith("Hover"):
            rise = steady.solve(q)
            limit = None
        else:
            now, at_burst, limit = hover.copy(), None, None
            ci = capcells[board]
            for k in range(1, int(LIMIT_RUN_S / dt) + 1):
                now = step.solve(q + cap / dt * now)
                if limit is None and now[ci].max() >= CAP_LIMIT_K:
                    limit = k * dt
                if k == int(BURST_S / dt):
                    at_burst = now.copy()
            rise = at_burst
        full = np.zeros(board.shape)
        full[board] = rise
        r, c = np.unravel_index(int(np.argmax(full)), full.shape)
        itot = i1 + i2
        out[name] = {"i": itot, "pcu": pcu, "pfuse": pfuse, "pcap": pcap, "r": pcu / (itot * itot) * 1e3,
                     "max": float(rise.max()), "cap": float(full[capcells].max()), "limit": limit,
                     "at": (float(tg.xs[c]), float(tg.ys[r])), "by": by}
    return out


def main():
    data = json.load(open(sys.argv[1]))
    area = {s: unary_union([geom(v) for v in data["copper"][s].values()]).area for s in "FB"}
    board = geom(data["outline"]).area
    total = area["F"] + area["B"]
    m35, m70 = [total * t * 8.96e-3 for t in (0.035, 0.070)]
    rows = []
    res = {}
    for label, t in (("JLCPCB, 35 um", 35e-6), ("Aisler, 70 um", 70e-6)):
        res[label] = run(data, t)
        for name, r in res[label].items():
            rows.append(f"| {label} | {name} | {r['i']:.1f} | {r['r']:.2f} | {r['pcu']:.2f} | {r['pfuse']:.2f} | {r['pcap']:.2f} "
                        f"| {r['max']:.0f} | {r['cap']:.0f} | {'-' if name.startswith('Hover') else ('over 60' if r['limit'] is None else f"{r['limit']:.1f}")} | ({r['at'][0]:.1f}, {r['at'][1]:.1f}) |")
            print(label, name, {k: round(v, 3) for k, v in r["by"].items()})
    fr4 = board * 0.8 * 1.85e-3
    with open(sys.argv[2], "w") as f:
        f.write("# Copper results: PURSUIT-1 carrier, rev F\n\n")
        f.write("Design calculation from the finished copper. Nothing has been built or measured.\n\n")
        f.write(f"Board {board:.1f} mm2. Copper {area['F']:.1f} mm2 top, {area['B']:.1f} mm2 bottom (calc).\n\n")
        f.write("| Item | Mass |\n|---|---|\n")
        f.write(f"| Laminate at 0.8 mm (est, 1.85 g/cm3) | {fr4:.2f} g |\n")
        f.write(f"| Copper at 35 um | {m35:.2f} g |\n| Copper at 70 um | {m70:.2f} g, so {m70 - m35:+.2f} g against 35 um |\n")
        f.write(f"| Laminate at 1.6 mm instead of 0.8 mm | {fr4:+.2f} g |\n\n")
        f.write("## Battery path\n\n")
        f.write(f"Rise is above room air, in still air with no prop wash, and leaves out heat from the Matrix. Hover is the "
                f"steady state. Each burst starts from hover and lasts {BURST_S:.0f} s (est). Fuse loss uses the higher "
                f"{R_FUSE * 1e3:.1f} mOhm part.\n\n")
        f.write("| Copper | Case | Total A | Copper mOhm | Copper W | Fuses W | Capacitors W | Peak rise K | Capacitor pad rise K | Seconds to 105 C at a capacitor | Peak at (x, y) mm |\n")
        f.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
        f.write("\n".join(rows) + "\n\n")
        f.write("Copper mOhm is copper loss divided by total current squared, with both the battery and ground sides counted. "
                "The circuit decks in `sim/electrical/carrier` use the 35 um values, raised 25 % for hot copper.\n")
    print("\n".join(rows))
    print(f"copper {total:.1f} mm2, {m35:.2f} g at 35 um, {m70:.2f} g at 70 um; laminate {fr4:.2f} g")


if __name__ == "__main__":
    main()
