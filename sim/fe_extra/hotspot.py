"""Hot-spot measures of a stress field on the frame mesh, split by the direction of the print layers.

The frame prints flat (cad/frame_b/print_ready/PLATE_2_frame.3mf: 0.2 mm layers, three walls, solid plate), so the
layers are the x-y planes. Three measures per node:
  in-plane  largest principal stress of (sxx, syy, sxy): along the layers and beads
  across    szz: normal stress across the layer interfaces
  shear     sqrt(syz^2 + szx^2): shear on the layer interfaces
A hot-spot value is the level exceeded in a material volume V0 = 0.1 mm3 (about one 0.42 x 0.2 mm bead over 1.2 mm),
which does not depend on single-node peaks at sharp corners; the single-node peak and the 0.1 % node count of sim/fe
are kept beside it for comparison.
"""
import numpy as np

import xcommon as x
import post_frame as pf      # sim/fe, read only: region names

c = x.c
V0 = 0.1                     # mm3
EXCL_R = 3.0                 # mm: nodes this close to a loaded or held node belong to the contact, not the frame
COMPONENTS = ("inplane", "across", "shear")


def measures(S):
    S = np.asarray(S, dtype=np.float64)
    return {"inplane": x.inplane_principal(S), "across": x.across_normal(S), "shear": x.across_shear(S)}


class Field:
    """Node volumes, region names and the contact exclusion for one mesh."""

    def __init__(self, fr):
        self.fr = fr
        self.vol = x.node_volume(fr)
        self.name, self.arm = pf.region_of(fr, np.arange(fr.n))
        self.corner = self.vol > 0

    def exclusion(self, nodes0):
        """Mask of corner nodes farther than EXCL_R from every listed node (zero-based)."""
        keep = self.corner.copy()
        if len(nodes0):
            from scipy.spatial import cKDTree
            t = cKDTree(self.fr.xyz[np.asarray(nodes0, dtype=int)])
            d, _ = t.query(self.fr.xyz[:self.fr.n], k=1, distance_upper_bound=EXCL_R + 1e-9)
            keep &= ~np.isfinite(d)
        return keep

    def hot(self, S, keep, regions=None, v0=V0):
        """Hot-spot values of the three measures over the kept nodes (optionally only in the named regions)."""
        m = measures(S)
        sel = keep.copy()
        if regions is not None:
            sel &= np.isin(self.name, list(regions))
        idx = np.where(sel)[0]
        out = {}
        nq = int(round(0.001 * self.fr.n))
        for k in COMPONENTS:
            vals = m[k][idx]
            hv, j = x.p_volume(vals, self.vol[idx], v0)
            node = int(idx[j])
            pk = int(idx[int(np.argmax(vals))])
            srt = np.sort(vals)[::-1]
            out[k] = {"hot_MPa": hv, "hot_node": node, "hot_at_mm": self.fr.xyz[node].round(2).tolist(),
                      "hot_region": str(self.name[node]), "hot_arm": int(self.arm[node]),
                      "peak_node_MPa": float(vals.max()), "peak_at_mm": self.fr.xyz[pk].round(2).tolist(),
                      "count_0p1pct_MPa": float(srt[min(nq, len(srt)) - 1])}
        return out


def utilisation(hot, strength, level="central"):
    """Largest of hot-spot stress / strength over the three measures (shear against the across-layer strength)."""
    u = {"inplane": hot["inplane"]["hot_MPa"] / strength["inplane"][level],
         "across": hot["across"]["hot_MPa"] / strength["across"][level],
         "shear": hot["shear"]["hot_MPa"] / strength["across"][level]}
    k = max(u, key=u.get)
    return u[k], k, u
