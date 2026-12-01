"""Propeller definitions for the rotorDisk validation: UIUC measured geometry and static data (sim/duct_cfd/data_uiuc,
sources in docs/deploy/AERO_STUDY_2026-11-18.md section 2), and the Gemfan 2015 estimate (sim/duct_cfd/bemt.py
gemfan_2015(), AERO_STUDY section 3: no measured geometry is published).

Each prop: R (m), B (blades), hub (r/R of the first station), stations [(r/R, c/R, beta deg)], and for UIUC props the
static table [(rpm, CT, CP)], UIUC convention CT = T / (rho n^2 D^4), CP = P / (rho n^3 D^5), n in rev/s.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
UIUC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "duct_cfd", "data_uiuc"))
RHO, NU = 1.2, 1.5e-5                       # same as tools/gen3d.py


def _table(fn):
    rows = []
    for line in open(os.path.join(UIUC, fn)):
        p = line.split()
        try:
            rows.append(tuple(float(x) for x in p))
        except ValueError:
            continue
    return rows


def uiuc(name, D_in, static_file):
    g = _table(name + "_geom.txt")
    return dict(name=name, R=D_in * 0.0254 / 2, B=2, hub=g[0][0], stations=g, static=_table(static_file),
                source="UIUC (Brandt, Deters, Selig), data_uiuc/%s_geom.txt, %s" % (name, static_file))


def gemfan_2015():
    """Same numbers as sim/duct_cfd/bemt.py gemfan_2015() at pitch_factor 1, chord_factor 1 (estimate)."""
    R = 0.0254
    rR = [0.12, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]
    cR = [0.20, 0.25, 0.29, 0.30, 0.30, 0.29, 0.27, 0.24, 0.19, 0.15, 0.06]
    pitch = 0.0381
    st = [(x, c, math.degrees(math.atan(pitch / (2 * math.pi * x * R)))) for x, c in zip(rR, cR)]
    return dict(name="gf2015", R=R, B=2, hub=0.12, stations=st, static=[],
                source="estimate, sim/duct_cfd/bemt.py gemfan_2015() (helical twist at 38.1 mm, c/R 0.30 peak)")


PROPS = {
    "gws2.5x1": uiuc("gwsdd_2.5x1", 2.5, "gwsdd_2.5x1_static_0456rd.txt"),
    "gws3x2": uiuc("gwsdd_3x2", 3.0, "gwsdd_3x2_static_0392rd.txt"),
    "mi3.2x2.2": uiuc("mi_3.2x2.2", 3.2, "mi_3.2x2.2_static_0519rd.txt"),
    "gf2015": gemfan_2015(),
}


def measured(prop, rpm):
    """UIUC static row nearest to rpm: (rpm, CT, CP)."""
    return min(PROPS[prop]["static"], key=lambda r: abs(r[0] - rpm))
