#!/usr/bin/env python3
"""Data for the PURSUIT-1 design-record charts.

    python3 tools/figures/record/prep_record.py

For each chart this writes
    docs/record/fig/data/<name>.csv   long format: panel, series, x, y, label
    docs/record/fig/<name>.json       the source file and key of every number drawn
and tools/figures/record/run_record.m (MATLAB) draws them. Nothing here is measured. PURSUIT-1 is a design, so
every number is an estimate or a simulation result taken from the repository's own documents and result files.

A number quoted from a Markdown document is read out of its text with a pattern, so an edit to the document moves
the chart with it. If a sentence no longer matches, or a drawn number no longer agrees with the figure the document
states, that chart is not written and its old data files are removed: nothing is drawn from a stale copy. Each JSON
records a fingerprint of the files it was read from.

Standard library only.
"""
import csv
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIG = ROOT / "docs" / "record" / "fig"
DATA = FIG / "data"
NUM = r"(\d+(?:\.\d+)?)"

DEPLOY = "docs/deploy/DEPLOY_CORE.md"
AERO = "docs/deploy/AERO_STUDY_2026-11-18.md"
STUDY = "sim/duct_cfd/aero_study_results.json"
SWEEP = "sim/duct_cfd/bemt_sweep.py"
BEMT = "sim/duct_cfd/bemt.py"
CHECKS = "cad/frame_b/out/checks.json"
PARAMS = "cad/frame_b/params.json"
FE = "cad/frame_b/out/fe_v33_summary.json"

NOT_BUILT = "PURSUIT-1 is a design. Nothing in this chart is built or measured."

_used = set()          # files read since the last reset, for the fingerprints in each JSON


class Stop(Exception):
    """A source is missing or disagrees with a figure the documents state."""


class Doc:
    """A text file with its white space collapsed, read by pattern."""

    def __init__(self, rel):
        _used.add(rel)
        self.rel = rel
        self.raw = (ROOT / rel).read_text(encoding="utf-8")
        self.flat = " ".join(self.raw.split())

    def find(self, pattern, where):
        m = re.search(pattern, self.flat)
        if not m:
            raise Stop(f"{self.rel} ({where}): nothing matches /{pattern}/. The text changed: update prep_record.py.")
        return [float(g) for g in m.groups()], src(self.rel, f'{where}: "{m.group(0)}"')


def src(file, key):
    return {"file": file, "key": key}


def load(rel):
    _used.add(rel)
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def fingerprint(rel):
    p = ROOT / rel
    return {"file": rel,
            "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(sep=" ", timespec="seconds"),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16]}


def r5(v):
    return float(f"{v:.5g}")


def near(got, want, tol, what):
    """A drawn figure against the figure its source states. Stops the chart if they differ."""
    if abs(got - want) > tol:
        raise Stop(f"{what}: computed {got:.4g}, the source states {want:g} (tolerance {tol:g}).")
    return {"check": what, "computed": r5(got), "stated": want, "tolerance": tol}


def aside(got, want, tol, what):
    """A figure the document states that no chart draws. Recorded, never stops a chart."""
    return {"figure": what, "computed": r5(got), "stated": want, "agrees": abs(got - want) <= tol}


def drawn(what, value, unit, source, how=None):
    d = {"what": what, "value": r5(value), "unit": unit}
    d.update(source)
    if how:
        d["derivation"] = how
    return d


def write(name, rows, sidecar, also=()):
    """rows: (panel, series, x, y, label). Called only when the whole chart has been computed."""
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["panel", "series", "x", "y", "label"])
        for panel, series, x, y, label in rows:
            w.writerow([panel, series, f"{x:.7g}", f"{y:.7g}", label])
    out = {"chart": name,
           "files": [f"docs/record/fig/{name}.pdf", f"docs/record/fig/{name}.png", f"docs/record/fig/data/{name}.csv"],
           "drawn_by": f"tools/figures/record/{name}.m from the CSV written by tools/figures/record/prep_record.py"}
    out.update(sidecar)
    out["source_files"] = [fingerprint(f) for f in sorted(_used | set(also))]
    with open(FIG / f"{name}.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print(f"wrote {name}: {len(rows)} rows")


# --------------------------------------------------------------------------------------------- v1 hover point --
def hover_point():
    """The all-up mass DEPLOY_CORE.md section 3 estimates its flight time at, and the hover thrust per motor it
    states."""
    d = Doc(DEPLOY)
    s3 = "section 3"
    (m,), s_m = d.find(rf"Flight time \(estimate, [^)]*?, {NUM} g\)", s3)
    (m4, t_motor, g_per_w), s_t = d.find(rf"{NUM} / 4 = {NUM} g per motor at {NUM} g/W", s3)
    (m_total, m_about), s_total = d.find(rf"Total \*\*{NUM} g, about {NUM} g\*\*", s3)
    checks = [near(m4, m, 0.01, "mass in the per-motor line equals the flight-time mass, g"),
              near(m_total, m, 0.05, "total of the mass list equals the flight-time mass, g"),
              near(m / 4, t_motor, 0.06, "thrust per motor, a quarter of the mass, g")]
    return dict(m=m, t_motor=t_motor, g_per_w=g_per_w, s_m=s_m, s_t=s_t, s_total=s_total, checks=checks)


# ------------------------------------------------------------------------------------------- hover power model --
class HoverModel:
    """DEPLOY_CORE.md section 3: rotor power at the mass the document uses, scaled with mass, less the duct
    saving, plus the avionics; hover time = usable cell energy / total power."""

    formula = ("P_rotors_open(m) = P_ref x (m / m_ref)^k;  P_rotors(m) = P_rotors_open(m) x (1 - duct saving);  "
               "P_total(m) = P_rotors(m) + P_avionics (+ P_v2 for the v2 reserve cases);  "
               "t(m) = E_cell x usable share / P_total(m) x 60 min")

    def __init__(self):
        hp = hover_point()
        self.m_ref = self.m_v1 = hp["m"]                 # the v1 aircraft is the mass the document uses
        self.t_motor, self.g_per_w = hp["t_motor"], hp["g_per_w"]
        self.s_m_ref, self.s_gpw, self.s_total = hp["s_m"], hp["s_t"], hp["s_total"]
        d = Doc(DEPLOY)
        s3 = "section 3"
        (self.p_motor, self.p_rot), self.s_p_rot = d.find(rf"= {NUM} W; x 4 = {NUM} W", s3)
        (self.duct_pct,), self.s_duct = d.find(
            rf"the lip duct needs about {NUM} % less power than the open rotor at equal thrust", s3)
        (self.p_duct_stated,), self.s_p_duct = d.find(rf"not validated\): {NUM} W", s3)
        (self.p_av, p_tot, i_cell, i_motor), self.s_av = d.find(
            rf"Avionics \([^)]*\): about {NUM} W \(estimate\)\. Total about {NUM} W, about {NUM} A from the cell; "
            rf"about {NUM} A per motor", s3)
        (self.ah, self.volt, self.wh, self.u_lo, self.u_hi, e_lo, e_hi), self.s_energy = d.find(
            rf"Energy: {NUM} Ah x {NUM} V = {NUM} Wh; {NUM} to {NUM} % usable at about \d+ A = {NUM} to {NUM} Wh", s3)
        (self.t_lo, self.t_hi), self.s_result = d.find(
            rf"Result: about {NUM} to {NUM} minutes if \d+ to \d+ % of the energy is usable", s3)
        (p_v2_5v, self.p_v2), self.s_v2_p = d.find(
            rf"{NUM} W at 5 V, about \d+ mA \(about {NUM} W from the cell\)", s3)
        (self.m_v2_heavy,), self.s_v2_heavy = d.find(rf"puts the fitted aircraft at about {NUM} g", s3)
        (m_h2, rot_rise, self.k, tot_rise, t2_lo, t2_hi), self.s_v2_scale = d.find(
            rf"At {NUM} g rotor power rises about {NUM} % \(mass to the {NUM}\) and the total about {NUM} %: "
            rf"about {NUM} to {NUM} minutes", s3)
        (cam_g, self.m_v2_light, t3_lo, t3_hi), self.s_v2_light = d.find(
            rf"If the camera weighs about {NUM} g, about {NUM} g and about {NUM} to {NUM} minutes", s3)
        (self.target_min,), self.s_target = d.find(rf"{NUM} minutes of hover on one 18650 is the target", "introduction")

        self.checks = hp["checks"] + [
            near(self.t_motor / self.g_per_w, self.p_motor, 0.05, "power per motor at the document's mass, W"),
            near(4 * self.p_motor, self.p_rot, 0.05, "rotor power at the document's mass, W"),
            near(self.rotors(self.m_ref), self.p_duct_stated, 0.05,
                 "rotor power in the lip duct at the document's mass, W"),
            near(self.total(self.m_ref), p_tot, 0.05, "total power at the document's mass, W"),
            near(self.total(self.m_ref) / self.volt, i_cell, 0.5, "cell current at the document's mass, A"),
            near(self.rotors(self.m_ref) / 4 / self.volt, i_motor, 0.05, "current per motor at the document's mass, A"),
            near(self.ah * self.volt, self.wh, 0.005, "cell energy, Wh"),
            near(self.wh * self.u_lo / 100, e_lo, 0.05, "usable energy, low, Wh"),
            near(self.wh * self.u_hi / 100, e_hi, 0.05, "usable energy, high, Wh"),
            near(self.minutes(self.m_ref, self.u_lo), self.t_lo, 1.0, "hover time at the document's mass, low, min"),
            near(self.minutes(self.m_ref, self.u_hi), self.t_hi, 1.0, "hover time at the document's mass, high, min"),
            near(m_h2, self.m_v2_heavy, 0.01, "v2 mass is the same in both sentences, g"),
            near(self.minutes(self.m_v2_heavy, self.u_lo, self.p_v2), t2_lo, 1.0, "v2 hover time, low, min"),
            near(self.minutes(self.m_v2_heavy, self.u_hi, self.p_v2), t2_hi, 1.0, "v2 hover time, high, min"),
            near(self.minutes(self.m_v2_light, self.u_lo, self.p_v2), t3_lo, 1.0, "v2 with a light camera, low, min"),
            near(self.minutes(self.m_v2_light, self.u_hi, self.p_v2), t3_hi, 1.0, "v2 with a light camera, high, min"),
        ]
        self.asides = [
            aside(((self.m_v2_heavy / self.m_ref) ** self.k - 1) * 100, rot_rise, 1.0,
                  f"rotor power rise at {self.m_v2_heavy:g} g, %"),
            aside((self.total(self.m_v2_heavy, self.p_v2) / self.total(self.m_ref) - 1) * 100, tot_rise, 1.0,
                  f"total power rise at {self.m_v2_heavy:g} g with the v2 load, %"),
        ]
        self.files = set(_used)

    def rotors_open(self, m):
        return self.p_rot * (m / self.m_ref) ** self.k

    def rotors(self, m):
        return self.rotors_open(m) * (1 - self.duct_pct / 100)

    def total(self, m, extra=0.0):
        return self.rotors(m) + self.p_av + extra

    def minutes(self, m, usable_pct, extra=0.0):
        return self.wh * usable_pct / 100 / self.total(m, extra) * 60

    def inputs(self):
        return [
            dict(name="v1 all-up mass, the mass the document uses (m_ref)", value=self.m_ref, unit="g",
                 **self.s_m_ref),
            dict(name="the same mass as the total of the mass list", value=self.m_ref, unit="g", **self.s_total),
            dict(name="hover thrust per motor and the vendor efficiency used", value=[self.t_motor, self.g_per_w],
                 unit="g, g/W", **self.s_gpw),
            dict(name="rotor electrical power at m_ref, open rotor (P_ref)", value=self.p_rot, unit="W",
                 **self.s_p_rot),
            dict(name="mass exponent (k)", value=self.k, unit="", **self.s_v2_scale),
            dict(name="lip-duct power saving", value=self.duct_pct, unit="%", **self.s_duct),
            dict(name="avionics power", value=self.p_av, unit="W", **self.s_av),
            dict(name="cell capacity, voltage and energy", value=[self.ah, self.volt, self.wh], unit="Ah, V, Wh",
                 **self.s_energy),
            dict(name="usable share of the cell energy", value=[self.u_lo, self.u_hi], unit="%", **self.s_energy),
            dict(name="v2 reserve mass, camera at the listing's 12 g", value=self.m_v2_heavy, unit="g",
                 **self.s_v2_heavy),
            dict(name="v2 reserve mass, camera at about 4 g", value=self.m_v2_light, unit="g", **self.s_v2_light),
            dict(name="v2 reserve extra power from the cell", value=self.p_v2, unit="W", **self.s_v2_p),
            dict(name="hover target", value=self.target_min, unit="min", **self.s_target),
        ]

    def aside_notes(self):
        return [f"The document states a {a['figure'][:-3]} of about {a['stated']:g} %. From its present reference "
                f"({self.p_rot:g} W at {self.m_ref:g} g) the same law gives {a['computed']:.1f} %. That percentage "
                "is not drawn." for a in self.asides if not a["agrees"]]


# ------------------------------------------------------------------------------------------------------ charts --
def chart_endurance_mass(h):
    name = "chart_endurance_mass"
    model = src(DEPLOY, "section 3 model, see inputs")
    rows, shown = [], []
    m = 95.0
    while m <= 125.0 + 1e-9:
        rows.append(("band", "usable_lo", m, h.minutes(m, h.u_lo), ""))
        rows.append(("band", "usable_hi", m, h.minutes(m, h.u_hi), ""))
        m += 0.5
    for m_end in (95.0, 125.0):
        shown.append(drawn(f"band edge at {m_end:g} g, {h.u_lo:g} % usable", h.minutes(m_end, h.u_lo), "min", model))
        shown.append(drawn(f"band edge at {m_end:g} g, {h.u_hi:g} % usable", h.minutes(m_end, h.u_hi), "min", model))

    def sub(mass, pct, extra):
        e = f" + {extra:g}" if extra else ""
        return (f"{h.wh:g} x {pct / 100:g} / ({h.p_rot:g} x ({mass:g} / {h.m_ref:g})^{h.k:g} x "
                f"{1 - h.duct_pct / 100:g} + {h.p_av:g}{e}) x 60 = {h.minutes(mass, pct, extra):.2f} min")

    for series, mass, extra, what in (("aircraft", h.m_v1, 0.0, "aircraft"),
                                      (f"vision_{h.m_v2_light:g}", h.m_v2_light, h.p_v2,
                                       "onboard vision option, light camera"),
                                      (f"vision_{h.m_v2_heavy:g}", h.m_v2_heavy, h.p_v2,
                                       "onboard vision option, listed camera")):
        for pct in (h.u_lo, h.u_hi):
            rows.append(("mark", series, mass, h.minutes(mass, pct, extra), what))
            shown.append(drawn(f"{what} at {mass:g} g, {pct:g} % usable", h.minutes(mass, pct, extra), "min", model,
                               sub(mass, pct, extra)))
    for key, val in (("target_min", h.target_min), ("usable_lo_pct", h.u_lo), ("usable_hi_pct", h.u_hi),
                     ("cell_wh", h.wh), ("vision_extra_w", h.p_v2), ("ref_mass_g", h.m_ref),
                     ("aircraft_mass_g", h.m_v1), ("vision_light_g", h.m_v2_light), ("vision_heavy_g", h.m_v2_heavy)):
        rows.append(("meta", key, 0, val, ""))
    shown.append(drawn("hover target line", h.target_min, "min", h.s_target))
    write(name, rows, {
        "shows": "Estimated hover endurance against all-up mass, 95 to 125 g, as a band between the low and the high "
                 "usable share of the cell energy. Markers: the aircraft and the two cases with the onboard vision "
                 "option, each with the range between the two usable shares; the marker sits at the middle of that "
                 "range.",
        "status": "Estimate from the vendor motor table and the cell rating. " + NOT_BUILT,
        "model": h.formula, "inputs": h.inputs(), "drawn": shown,
        "checks_against_the_document": h.checks, "document_figures_not_drawn": h.asides,
        "notes": [f"The document rounds the result at its own mass to 'about {h.t_lo:g} to {h.t_hi:g} minutes'.",
                  f"The v2 reserve masses ({h.m_v2_light:g} g and {h.m_v2_heavy:g} g) are quoted from the document "
                  "as they stand."] + h.aside_notes()}, also=h.files)


def chart_power_budget(h):
    name = "chart_power_budget"
    m = h.m_v1
    p_open, p_duct, p_tot = h.rotors_open(m), h.rotors(m), h.total(m)
    saving = p_open - p_duct
    i_motor, i_cell = p_duct / 4 / h.volt, p_tot / h.volt
    model = src(DEPLOY, "section 3 model, see inputs")
    rows = [("bar", "rotors_open", 0.0, p_open, "rotors, as open rotors"),
            ("bar", "duct_saving", p_open, p_duct, f"lip duct saving, {h.duct_pct:g} %"),
            ("bar", "rotors_duct", 0.0, p_duct, "rotors in the lip duct"),
            ("bar", "avionics", p_duct, p_tot, "avionics"),
            ("bar", "total", 0.0, p_tot, "total from the cell"),
            ("meta", "mass_g", 0, m, ""), ("meta", "cell_v", 0, h.volt, ""),
            ("meta", "i_motor_a", 0, i_motor, ""), ("meta", "i_cell_a", 0, i_cell, ""),
            ("meta", "thrust_per_motor_g", 0, h.t_motor, ""), ("meta", "g_per_w", 0, h.g_per_w, "")]
    shown = [
        drawn("rotors before the duct saving", p_open, "W", h.s_p_rot),
        drawn("duct saving", -saving, "W", model, f"-{h.duct_pct / 100:g} x {p_open:.3f} = -{saving:.3f} W"),
        drawn("rotors in the lip duct", p_duct, "W", model, f"{p_open:.3f} x {1 - h.duct_pct / 100:g} = {p_duct:.3f} W"),
        drawn("avionics", h.p_av, "W", h.s_av),
        drawn("total from the cell", p_tot, "W", model, f"{p_duct:.3f} + {h.p_av:g} = {p_tot:.3f} W"),
        drawn("current per motor in the note", i_motor, "A", model,
              f"{p_duct:.3f} / 4 / {h.volt:g} V = {i_motor:.3f} A"),
        drawn("cell current in the note", i_cell, "A", model, f"{p_tot:.3f} / {h.volt:g} V = {i_cell:.3f} A"),
        drawn("all-up mass in the axis label", m, "g", h.s_m_ref),
    ]
    write(name, rows, {
        "shows": f"Hover power budget of the v1 aircraft at {m:g} g: rotor power before the duct saving, the saving, "
                 "rotor power after it, avionics, and the total from the cell.",
        "status": "Estimate from the vendor motor table. " + NOT_BUILT,
        "model": h.formula, "inputs": h.inputs(), "drawn": shown,
        "checks_against_the_document": h.checks,
        "notes": ["The chart is at the mass the document uses, so the bars are the document's own budget: it "
                  f"states {h.p_rot:g} W for the rotors, {h.p_duct_stated:g} W in the lip duct ({p_duct:.3f} W "
                  f"before rounding) and a total of about {p_tot:.1f} W.",
                  f"The rotor figure rests on one vendor point: {h.g_per_w:g} g/W at 50 g of thrust, applied at "
                  f"{h.t_motor:g} g."]}, also=h.files)


GUARD_LABELS = {
    "a_open": "open rotor, no guard (reference only)",
    "b_ring_g1.25": "plain ring, gap 1.25 mm (baseline)",
    "b1_ring_g0.8": "plain ring, gap 0.8 mm",
    "b2_ring_g0.6": "plain ring, gap 0.6 mm (rub risk)",
    "c1_lip1.5_g0.8": "lip 1.5 mm, gap 0.8 mm",
    "c2_lip2.5_g0.8": "lip 2.5 mm, gap 0.8 mm (chosen)",
    "c3_lip4.0_g0.8": "lip 4.0 mm, gap 0.8 mm",
    "c4_lip2.5_g0.6": "lip 2.5 mm, gap 0.6 mm (rub risk)",
    "c5_lip2.5_g1.25": "lip 2.5 mm, gap 1.25 mm",
    "d_lip2.5_g0.8_diff5": "lip 2.5 mm, gap 0.8 mm, 5 deg diffuser",
    "e1_ring_g1.25_lattice": "ring, gap 1.25 mm, lattice skirt",
    "e2_lip2.5_g0.8_lattice": "lip 2.5 mm, gap 0.8 mm, lattice skirt",
    "e3_ring_g1.25_holes_at_tip": "ring, gap 1.25 mm, cut-outs at prop plane",
}
GUARD_CHOSEN, GUARD_BASE, GUARD_OPEN = "c2_lip2.5_g0.8", "b_ring_g1.25", "a_open"


def chart_guard_study():
    name = "chart_guard_study"
    study = load(STUDY)
    res = study["results"]
    for key in res:
        if key not in GUARD_LABELS:
            raise Stop(f"{STUDY}: variant {key} has no plain-word label in prep_record.py.")
        label = GUARD_LABELS[key]
        for token, word in ((r"lip(\d+(?:\.\d+)?)", "lip {} mm"), (r"_g(\d+(?:\.\d+)?)", "gap {} mm")):
            m = re.search(token, key)
            if m and word.format(m.group(1)) not in label:
                raise Stop(f"label '{label}' does not carry {word.format(m.group(1))} of variant {key}.")
        if ("rub risk" in label) != (res[key]["note"] == "rub risk"):
            raise Stop(f"{STUDY}: the rub-risk note of {key} and its label disagree.")
    if res[GUARD_BASE]["d_endurance_vs_b_pct"] != [0.0, 0.0, 0.0]:
        raise Stop(f"{STUDY}: {GUARD_BASE} is not the zero baseline.")
    if res[GUARD_CHOSEN]["note"] != "RECOMMENDED":
        raise Stop(f"{STUDY}: {GUARD_CHOSEN} is no longer the recommended variant.")
    params = load(PARAMS)
    # v3.4 builds the chosen guard at 0.85 mm (0.05 more, for the thrust-deflection term of the tip stack)
    if (params["guard_type"], params["lipduct_rl"]) != ("lipduct", 2.5) or not 0.8 <= params["lipduct_tip_gap"] <= 0.85:
        raise Stop(f"{PARAMS}: the frame's guard is no longer the lip duct that {GUARD_CHOSEN} names.")
    rows, shown = [], []
    for i, (key, r) in enumerate(res.items(), start=1):
        p10, p50, p90 = r["d_endurance_vs_b_pct"]
        label = GUARD_LABELS[key]
        rows += [("p10", key, i, p10, ""), ("p50", key, i, p50, label), ("p90", key, i, p90, ""),
                 ("p_better", key, i, r["p_better_than_b"], "")]
        for q, v in enumerate((p10, p50, p90)):
            shown.append(drawn(f"{label}: endurance change, {('P10', 'P50', 'P90')[q]}", v, "%",
                               src(STUDY, f"results.{key}.d_endurance_vs_b_pct[{q}]")))
        shown.append(drawn(f"{label}: probability of beating the plain ring", r["p_better_than_b"], "",
                           src(STUDY, f"results.{key}.p_better_than_b")))
    for key, role in ((GUARD_CHOSEN, "chosen"), (GUARD_BASE, "baseline"), (GUARD_OPEN, "open")):
        rows.append(("role", key, 0, 1, role))
    base_auw = res[GUARD_BASE]["auw_g"]
    rows.append(("meta", "baseline_auw_g", 0, base_auw, ""))
    write(name, rows, {
        "shows": "Endurance change against the plain 1.25 mm ring for every guard variant of the aerodynamic study: "
                 "median with the 10th to 90th percentile range, sorted by median, with the probability that the "
                 "variant beats the plain ring.",
        "status": "Monte Carlo estimate from a literature-calibrated model, not validated (AERO_STUDY_2026-11-18.md "
                  "section 5). " + NOT_BUILT,
        "labels_from": [src(AERO, "section 5, results table"), src("sim/duct_cfd/aero_study.py", "variant list V"),
                        src(STUDY, "results.<variant>.note"), src(PARAMS, "guard_type, lipduct_rl, lipduct_tip_gap")],
        "drawn": shown,
        "notes": [f"The study was run at an earlier mass estimate: {base_auw:g} g all-up with the plain ring, "
                  f"{res[GUARD_CHOSEN]['auw_g']:g} g with the chosen lip duct (results.<variant>.auw_g). The charts "
                  "of endurance and power use the present estimate. This chart shows changes relative to the plain "
                  "ring, not minutes.",
                  "The open rotor has no finger guard. It is in the file as a reference only.",
                  "The baseline row is compared with itself, so the file's p_better_than_b of 0 is printed as n/a.",
                  "The 0.6 mm gap rows carry the file's own note, rub risk."]})


def chart_motor_points():
    name = "chart_motor_points"
    hp = hover_point()
    d = Doc(DEPLOY)
    (i50, t50, gpw, i100, t100), s_vendor = d.find(
        rf"Vendor 1S table with GF2015: 50 % {NUM} A, {NUM} g, {NUM} g/W; 100 % {NUM} A, {NUM} g", "section 2")
    a = Doc(AERO)
    (volt, ai50, at50, aw50, agpw, ai100, at100, aw100), s_manual = a.find(
        rf"this motor \+ GF2015R\*2, {NUM} V \| 50 %: {NUM} A, {NUM} g, {NUM} W \({NUM} g/W\); 100 %: {NUM} A, "
        rf"{NUM} g, {NUM} W", "section 2, vendor manual row")
    p50, p100 = t50 / gpw, i100 * volt
    checks = hp["checks"] + [
        near(p50, aw50, 0.05, "vendor 50 % electrical power, W"),
        near(i50 * volt, p50, 0.05, "vendor 50 % power from current x voltage, W"),
        near(p100, aw100, 0.1, "vendor 100 % electrical power, W"),
        near(ai50, i50, 0.001, "vendor 50 % current is the same in both documents, A"),
        near(at50, t50, 0.001, "vendor 50 % thrust is the same in both documents, g"),
        near(agpw, gpw, 0.0001, "vendor 50 % efficiency is the same in both documents, g/W"),
        near(ai100, i100, 0.001, "vendor 100 % current is the same in both documents, A"),
        near(at100, t100, 0.001, "vendor 100 % thrust is the same in both documents, g")]

    nominal = load(STUDY)["bemt"]["nominal"]
    (kg_auw, kg50, kg107), s_pts = Doc(SWEEP).find(
        rf'pts = \{{"hover": {NUM} \* G / 4, "v50": {NUM} \* G, "v107": {NUM} \* G\}}', "thrust points")
    thrust_g = {"hover": kg_auw * 1000 / 4, "v50": kg50 * 1000, "v107": kg107 * 1000}
    (rho,), _ = Doc(BEMT).find(rf"RHO, NU = {NUM},", "air density")
    area = math.pi * (load(PARAMS)["prop_d"] / 2000) ** 2
    rows = [("vendor", "electrical", p50, t50, "50 % throttle"), ("vendor", "electrical", p100, t100, "100 % throttle")]
    shown = [
        drawn("vendor table, 50 % throttle: thrust", t50, "g", s_vendor),
        drawn("vendor table, 50 % throttle: electrical power", p50, "W", s_vendor, f"{t50:g} g / {gpw:g} g/W"),
        drawn("vendor table, 100 % throttle: thrust", t100, "g", s_vendor),
        drawn("vendor table, 100 % throttle: electrical power", p100, "W",
              src(f"{DEPLOY} and {AERO}", f'current: {s_vendor["key"]}; voltage: {s_manual["key"]}'),
              f"{i100:g} A x {volt:g} V"),
    ]
    for key in ("hover", "v50", "v107"):
        n = nominal[key]
        t_newton = thrust_g[key] / 1000 * 9.81
        fm = t_newton ** 1.5 / math.sqrt(2 * rho * area) / n["P"]
        checks.append(near(fm, n["FM"], 0.0005, f"figure of merit of the {key} point from its thrust and power"))
        rows.append(("bemt", "shaft", n["P"], thrust_g[key], key))
        shown.append(drawn(f"blade-element model, {key}: shaft power", n["P"], "W", src(STUDY, f"bemt.nominal.{key}.P")))
        shown.append(drawn(f"blade-element model, {key}: thrust", thrust_g[key], "g", s_pts,
                           "the thrust the model was solved for; confirmed by the stored figure of merit"))
    rows += [("meta", "hover_thrust_g", 0, hp["t_motor"], ""), ("meta", "aircraft_mass_g", 0, hp["m"], ""),
             ("meta", "bemt_hover_thrust_g", 0, thrust_g["hover"], ""), ("meta", "bemt_hover_auw_g", 0, kg_auw * 1000, "")]
    shown += [drawn("hover thrust per motor line", hp["t_motor"], "g", hp["s_t"],
                    f"as the document prints it; {hp['m']:g} / 4 = {hp['m'] / 4:g} g"),
              drawn("all-up mass in the hover label", hp["m"], "g", hp["s_m"])]
    write(name, rows, {
        "shows": "Thrust against power for one motor and prop: the two vendor table points as electrical power, and "
                 "the three nominal blade-element model points as shaft power. The line is the hover thrust per "
                 "motor of the aircraft.",
        "status": "The vendor's own table figures and a calibrated blade-element model (good to about +-20 % on "
                  "hover power, AERO_STUDY_2026-11-18.md section 3). PURSUIT-1 is a design: nothing in this chart "
                  "was measured on it.",
        "drawn": shown, "checks_against_the_documents": checks,
        "notes": ["The two series are different quantities: electrical power into the motor drive, and shaft power "
                  "at the prop. They are not joined.",
                  f"The model's hover point is {thrust_g['hover']:g} g per rotor, the {kg_auw * 1000:g} g aircraft "
                  f"of the aerodynamic study, not the {hp['t_motor']:g} g of the {hp['m']:g} g aircraft.",
                  "The vendor table has no point below 50 g: hover lies below every vendor point."]})


TERM_LABELS = {"throat_print": "throat print error", "motor_offset_pins": "motor offset on its pins",
               "prop_radius": "prop radius", "runout": "bearing runout", "seam": "wall seam, in its relief",
               "thrust_deflection": "guard deflection under thrust"}


def chart_tip_clearance():
    name = "chart_tip_clearance"
    tip = load(CHECKS)["tip_clearance"]
    allowed = load(PARAMS)["tip_clearance_min"]
    nominal, worst, rss = tip["nominal_gap"], tip["worst_clearance_pins_mm"], tip["rss_clearance_pins_mm"]
    for key in tip["terms_mm"]:
        if key not in TERM_LABELS:
            raise Stop(f"{CHECKS}: tolerance term {key} has no label in prep_record.py.")
    if tip["terms_mm"]["seam"] != 0.0 or tip["seam"]["seam_position"] != "back":
        raise Stop(f"{CHECKS}: the seam is no longer in its relief; the seam label is wrong.")
    rows = [("step", "nominal", 0.0, nominal, "nominal gap")]
    shown = [drawn("nominal gap", nominal, "mm", src(CHECKS, "tip_clearance.nominal_gap"))]
    level = nominal
    for key, term in tip["terms_mm"].items():
        rows.append(("step", key, level, level - term, TERM_LABELS[key]))
        shown.append(drawn(f"{TERM_LABELS[key]}: amount removed", term, "mm",
                           src(CHECKS, f"tip_clearance.terms_mm.{key}"), f"{level:.2f} to {level - term:.2f} mm"))
        level -= term
    checks = [near(level, worst, 0.0051, "nominal gap less every term equals the stated worst case, mm"),
              near(nominal - math.sqrt(sum(t * t for t in tip["terms_mm"].values())), rss, 0.0011,
                   "root sum square from the rounded terms, mm")]
    rows += [("step", "worst", 0.0, worst, "worst case, every term at once"),
             ("step", "rss", 0.0, rss, "root sum square"),
             ("meta", "allowed_mm", 0, allowed, ""), ("meta", "nominal_mm", 0, nominal, ""),
             ("meta", "worst_mm", 0, worst, ""), ("meta", "rss_mm", 0, rss, "")]
    shown += [drawn("worst case", worst, "mm", src(CHECKS, "tip_clearance.worst_clearance_pins_mm")),
              drawn("root sum square", rss, "mm", src(CHECKS, "tip_clearance.rss_clearance_pins_mm")),
              drawn("minimum allowed line", allowed, "mm", src(PARAMS, "tip_clearance_min"))]
    write(name, rows, {
        "shows": "Tolerance stack of the radial gap between the prop tip and the lip-duct throat: the nominal gap, "
                 "each term of the stack removed in turn, the worst case with every term at once, the root sum "
                 "square value, and the minimum allowed.",
        "status": "Tolerance estimate from the CAD checks; the terms are assumed tolerances. " + NOT_BUILT,
        "drawn": shown, "checks_against_the_file": checks,
        "notes": ["The file rounds the motor offset to 0.19 mm; its worst case and root sum square use the unrounded "
                  "0.1895 mm (cad/frame_b/pod_locate.py motor_offset_worst).",
                  "This is the case with the motor located by its two printed pins and the wall seam in its relief. "
                  f"The same file gives {tip['worst_clearance_pins_seam_on_throat_mm']:g} mm with the seam on the "
                  f"throat and {tip['worst_clearance_screws_only_mm']:g} mm with screws only, both under the "
                  f"{allowed:g} mm minimum. They are not drawn."]})


FE_V34, MODAL = "sim/fe/results.json", "cases.4_modal.with_masses_cell_bonded.elastic_modes_Hz_first5"


def chart_modes():
    name = "chart_modes"
    modes = load(FE_V34)["cases"]["4_modal"]["with_masses_cell_bonded"]["elastic_modes_Hz_first5"]
    hover = load(STUDY)["bemt"]["nominal"]["hover"]
    (blades,), s_blades = Doc(DEPLOY).find(rf"Gemfan 2015 {NUM}-blade", "section 2")
    (kg_auw,), _ = Doc(SWEEP).find(rf'pts = \{{"hover": {NUM} \* G / 4', "thrust points")
    rotation = hover["rpm"] / 60
    blade_pass = blades * rotation
    rows, shown = [], []
    for i, f in enumerate(modes, start=1):
        rows.append(("frame", "mode", i, f, f"frame mode {i}"))
        shown.append(drawn(f"frame elastic mode {i}", f, "Hz", src(FE_V34, f"{MODAL}[{i - 1}]")))
    rows += [("rotor", "rotation", len(modes) + 1, rotation, "rotor rotation at hover"),
             ("rotor", "blade_pass", len(modes) + 2, blade_pass, f"blade pass, {blades:g} blades"),
             ("meta", "blades", 0, blades, ""), ("meta", "hover_rpm", 0, hover["rpm"], ""),
             ("meta", "hover_thrust_g", 0, kg_auw * 1000 / 4, ""), ("meta", "hover_auw_g", 0, kg_auw * 1000, ""),
             ("meta", "ratio_rotation_to_top_mode", 0, rotation / max(modes), "")]
    shown += [drawn("rotor rotation frequency at hover", rotation, "Hz", src(STUDY, "bemt.nominal.hover.rpm"),
                    f"{hover['rpm']:.1f} rpm / 60"),
              drawn("blade-pass frequency", blade_pass, "Hz",
                    src(f"{STUDY} and {DEPLOY}", f'bemt.nominal.hover.rpm; blades: {s_blades["key"]}'),
                    f"{blades:g} x {rotation:.1f} Hz"),
              drawn("rotation frequency over the highest listed mode", rotation / max(modes), "",
                    src(f"{STUDY} and {FE_V34}", f"bemt.nominal.hover.rpm / 60 / max({MODAL})")),
              drawn("thrust per rotor in the note", kg_auw * 1000 / 4, "g", src(SWEEP, "thrust points, hover"),
                    f"{kg_auw * 1000:g} g / 4")]
    write(name, rows, {
        "shows": "The first five elastic modes of the v3.4 frame with the motors, board and cell as masses and the "
                 "cell bonded (sim/fe, CalculiX), with the rotor "
                 "rotation frequency at hover and the blade-pass frequency, on a log frequency axis.",
        "status": "Finite-element and blade-element model results. " + NOT_BUILT,
        "drawn": shown,
        "notes": ["The summary lists the first five elastic modes only. Higher modes exist and are not in the file, "
                  "so the chart shows how far the rotor frequencies sit above these five, not that no mode lies "
                  "near them.",
                  "The summary does not state the boundary conditions or whether component masses were attached.",
                  f"The hover speed is the model's point for {kg_auw * 1000 / 4:g} g per rotor, the "
                  f"{kg_auw * 1000:g} g aircraft of the aerodynamic study ({SWEEP}, thrust points). A heavier "
                  "aircraft hovers at a higher rotor speed."]})


def chart_cfd_validation():
    name = "chart_cfd_validation"
    a = Doc(AERO)
    (p_mom,), s_mom = a.find(rf"Reference: momentum theory for the same 12-band BEMT loading, P_mom = {NUM} W",
                             "section 4.3")
    (thrust,), s_thrust = a.find(rf"T = {NUM} N on the disk in every case", "section 4.3")
    table = {}
    for line in a.raw.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 8 and cells[0].startswith("o_"):
            table[cells[0]] = cells
    picked = [c for c in table.values() if c[1] == "BEMT" and c[2] == "SST" and c[4] == "6 R"]
    if len(picked) != 3:
        raise Stop(f"{AERO} section 4.3: expected three BEMT, SST, 6 R mesh rows, found {len(picked)}.")
    rows, shown, checks = [], [], []
    for c in sorted(picked, key=lambda c: float(c[3])):
        case, mesh, n_cells, power, ratio = c[0], float(c[3]), int(c[5].replace(",", "")), float(c[6]), float(c[7])
        where = src(AERO, f"section 4.3 table, row {case}")
        checks.append(near(power / p_mom, ratio, 0.0011, f"{case}: power over momentum theory"))
        rows += [("cfd", "face_flux", n_cells, power, case), ("ratio", "face_flux", n_cells, ratio, case),
                 ("mesh", "factor", n_cells, mesh, case)]
        shown += [drawn(f"{case}: cells", n_cells, "cells", where),
                  drawn(f"{case}: induced power from the face flux", power, "W", where),
                  drawn(f"{case}: excess over momentum theory", (ratio - 1) * 100, "%", where,
                        f"column CFD / momentum, {ratio:g}")]
    rows += [("meta", "p_mom_w", 0, p_mom, ""), ("meta", "thrust_n", 0, thrust, "")]
    shown += [drawn("momentum theory line", p_mom, "W", s_mom), drawn("disk thrust in the note", thrust, "N", s_thrust)]
    write(name, rows, {
        "shows": "Open-rotor actuator-disk simulation: induced power from the face flux on three meshes against "
                 "momentum theory for the same blade loading.",
        "status": "Simulation checked against theory, not against a measurement. " + NOT_BUILT,
        "drawn": shown, "checks_against_the_document": checks,
        "recompute": "python3 sim/duct_cfd/diskflux.py sim/duct_cfd/cases_v4/o_b_sst sim/duct_cfd/cases_v4/o_b_sst_r15 "
                     "sim/duct_cfd/cases_v4/o_b_sst_r225 prints the same power and ratio from the stored cases "
                     "(needs numpy; the case folders are large and may not be kept).",
        "notes": ["This validates the open rotor only. The same document states that the ducted runs are not "
                  "validated.",
                  "sim/duct_cfd/LOG.md section 6 holds an older validation on a withdrawn disk-velocity metric "
                  "(+13 to +14 %); it is not what this chart draws."]})


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    stopped = []

    def drop(name, why):
        """A chart that cannot be computed loses its data files, so nothing stale is drawn from them."""
        for path in (DATA / f"{name}.csv", FIG / f"{name}.json"):
            if path.exists():
                path.unlink()
        stopped.append((name, why))

    jobs = [(chart_motor_points, ()), (chart_guard_study, ()), (chart_tip_clearance, ()), (chart_modes, ()),
            (chart_cfd_validation, ())]
    try:
        _used.clear()
        hover = HoverModel()
        jobs = [(chart_endurance_mass, (hover,)), (chart_power_budget, (hover,))] + jobs
        for a in hover.asides:
            if not a["agrees"]:
                print(f"note: {DEPLOY} states a {a['figure'][:-3]} of {a['stated']:g} %; from its present reference "
                      f"the model gives {a['computed']:g} %. Not drawn.", file=sys.stderr)
    except (Stop, KeyError, FileNotFoundError) as e:
        for name in ("chart_endurance_mass", "chart_power_budget"):
            drop(name, f"{type(e).__name__}: {e}")
    for job, args in jobs:
        try:
            _used.clear()
            job(*args)
        except (Stop, KeyError, FileNotFoundError) as e:
            drop(job.__name__, f"{type(e).__name__}: {e}")
    for name, why in stopped:
        print(f"NOT WRITTEN {name}: {why}", file=sys.stderr)
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
