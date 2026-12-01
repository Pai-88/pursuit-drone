#!/usr/bin/env python3
"""Turn a kitchen-scale thrust sweep into hover_ and a first-hover go/no-go.

    python3 tools/thrust_to_hover.py sweep.csv --auw 66

hover_ has been set four times (0.62, 0.79, 0.30, 0.69) and measured zero
times. This is the measurement.

How to take the sweep (bench mode, PROPS ON, fresh charged pack):

  1. Weigh the aircraft ready to fly, pack fitted. That is --auw, in grams.
  2. Invert it over the scale so thrust pushes it DOWN onto the pan.
     Restrain it: it must not be able to flip off. Tare with motors off.
  3. Serial console: T (unlock to 85%), then + to set duty, A to run.
  4. For each duty write one row: the duty the console printed, the grams
     the scale settled on, and the LOWEST `fast` vbat the ALLMOTOR lines
     showed during that run. Stop stepping once grams pass --auw by ~50%.

sweep.csv (header required, one row per step, any order):

    duty_pct,grams,vbat
    30,14,3.98
    45,31,3.85
    ...

Why vbat is in the file: VBAT_LOW_V (3.60) is where the sag limiter starts
cutting throttle, and VBAT_CRITICAL_V (3.40) is where it lands itself. A pack
that sags through either AT hover duty cannot hold a hover, however good the
gains are. That was the open question on the PKCELL pack (1.04 V sag at 29%).
"""
from __future__ import annotations

import argparse
import csv
import sys

# Must match firmware/include/config.h.
VBAT_LOW_V = 3.60
VBAT_CRITICAL_V = 3.40
MAX_THROTTLE = 0.95

# Hover above this leaves under ~15 points of throttle for attitude control
# and for the pack's decline over the flight.
HOVER_CEILING = 0.80


def hover_duty(points: list[tuple[float, float]], auw_g: float) -> float | None:
    """Duty (0..1) at which the four motors together lift auw_g grams.

    points: (duty 0..1, grams) pairs, sorted by duty, grams measured.
    Returns None if no measured thrust reaches auw_g.

    TODO(you): 5-10 lines. Brushed motor thrust is roughly quadratic in
    duty, but not from zero: below ~15-20% the motors barely turn, so the
    curve has a dead band that a pure k*duty^2 fit gets wrong.
    """
    raise NotImplementedError("hover_duty: yours to write, see the docstring")


def interp(x: float, xs: list[float], ys: list[float]) -> float:
    """Linear interpolation, clamped to the measured range."""
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


def load(path: str) -> list[tuple[float, float, float]]:
    rows = []
    with open(path, newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            try:
                d = float(r["duty_pct"]) / 100.0
                g = float(r["grams"])
                v = float(r["vbat"])
            except (KeyError, TypeError, ValueError):
                sys.exit(f"{path}:{i}: need numeric duty_pct,grams,vbat, got {r}")
            if not (0.0 < d <= 1.0) or g < 0 or not (2.5 < v < 4.4):
                sys.exit(f"{path}:{i}: implausible row {r}")
            rows.append((d, g, v))
    rows.sort()
    if len(rows) < 3:
        sys.exit("need at least 3 duty steps to say anything about the curve")
    grams = [g for _, g, _ in rows]
    if any(b < a for a, b in zip(grams, grams[1:])):
        print("WARNING: thrust falls somewhere as duty rises. Scale not "
              "settled, prop wash on the pan, or the pack collapsing. "
              "Re-take those steps before trusting the answer.\n")
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--auw", type=float, required=True,
                    help="all-up weight in grams, pack fitted")
    a = ap.parse_args()

    rows = load(a.csv)
    duties = [d for d, _, _ in rows]
    grams = [g for _, g, _ in rows]
    volts = [v for _, _, v in rows]

    print(f"{'duty':>6} {'grams':>7} {'x AUW':>6} {'vbat':>6}")
    for d, g, v in rows:
        print(f"{d*100:5.0f}% {g:7.1f} {g/a.auw:6.2f} {v:6.2f}")
    print()

    h = hover_duty([(d, g) for d, g, _ in rows], a.auw)
    no_go = []
    if h is None:
        no_go.append(f"no measured step lifts {a.auw:.0f} g "
                     f"(best {max(grams):.0f} g at {duties[-1]*100:.0f}%)")
    else:
        v_hover = interp(h, duties, volts)
        print(f"hover duty      {h:.3f}")
        print(f"vbat at hover   {v_hover:.2f} V (fresh pack, it only falls from here)")
        print(f"thrust margin   {max(grams)/a.auw:.2f}x AUW at "
              f"{duties[-1]*100:.0f}% (measured, not extrapolated)\n")
        if h > HOVER_CEILING:
            no_go.append(f"hover at {h:.2f} leaves under {MAX_THROTTLE-h:.2f} "
                         f"of throttle for control: too heavy or too weak")
        if v_hover < VBAT_CRITICAL_V:
            no_go.append(f"pack sags to {v_hover:.2f} V at hover, under "
                         f"critical {VBAT_CRITICAL_V}: it will land itself "
                         f"the moment it lifts. Higher-C pack.")
        elif v_hover < VBAT_LOW_V:
            no_go.append(f"pack sags to {v_hover:.2f} V at hover, under "
                         f"{VBAT_LOW_V}: the limiter clamps throttle AT "
                         f"hover, so it sinks. Higher-C pack.")

    if no_go:
        print("NO-GO for first hover:")
        for r in no_go:
            print(f"  - {r}")
        return 1

    print("GO for the restrained props-on steps (BRINGUP sections 9-10).")
    print("Set it in firmware/src/alt_hold.cpp, reset_learning():")
    print(f"    hover_ = {h:.2f}f;")
    return 0


if __name__ == "__main__":
    sys.exit(main())
