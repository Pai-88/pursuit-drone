#!/usr/bin/env python3
"""One-motor thrust test: grams per watt at the hover point, and what it means for flight time.

    python3 tools/thrust_test.py docs/deploy/motor_test_readings.csv [--auw 110.2]

CSV columns (one row per throttle step, as read off the instruments; see docs/deploy/MOTOR_TEST.md):
    config,throttle_us,scale_g,volts,amps
config is "open" or "ring". scale_g is the scale reading after tare, NEGATIVE when the prop lifts the stand.
One row per config with throttle_us = 0 records the AIO's idle current with the motor stopped.

Motor electrical power = volts x (amps - idle amps of that config). The ESC's own loss stays in, as it does in flight.
"""
import argparse, csv, sys

E_WH = (8.6, 9.5)          # P30B usable energy band, Wh (DEPLOY_CORE.md, endurance build)
AVIONICS_W = 2.3           # AIO + XIAO on Wi-Fi + 25 mW VTX + flow (estimate)
PASS_GW = 4.5              # needed at the hover point for the 20-minute estimate
FLOOR_GW = 3.7             # below this, 20 minutes is out of reach on one 18650


def interp(x, xs, ys):
    pts = sorted(zip(xs, ys))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 != x0 else y0
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--auw", type=float, default=110.2, help="all-up mass, g (DEPLOY_CORE.md)")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv)))
    hover_g = a.auw / 4
    res = {}
    for cfg in sorted({r["config"] for r in rows}):
        rs = [r for r in rows if r["config"] == cfg]
        idle = [float(r["amps"]) for r in rs if int(float(r["throttle_us"])) == 0]
        i0 = sum(idle) / len(idle) if idle else 0.0
        pts = []
        print(f"\n{cfg}: idle {i0:.3f} A")
        print(f"{'throttle':>9} {'thrust g':>9} {'motor W':>8} {'g/W':>6}")
        for r in rs:
            if int(float(r["throttle_us"])) == 0:
                continue
            t = -float(r["scale_g"])
            p = float(r["volts"]) * (float(r["amps"]) - i0)
            if t <= 0 or p <= 0:
                print(f"{r['throttle_us']:>9} {t:9.1f} {p:8.2f}   skip (no lift or no power)")
                continue
            pts.append((t, p))
            print(f"{r['throttle_us']:>9} {t:9.1f} {p:8.2f} {t / p:6.2f}")
        if len(pts) < 2:
            print("  need two or more lifting rows either side of the hover point")
            continue
        p_h = interp(hover_g, [t for t, _ in pts], [p for _, p in pts])
        if p_h is None:
            print(f"  hover point {hover_g:.1f} g is outside the measured range: add rows around it")
            continue
        res[cfg] = (hover_g / p_h, p_h)
        print(f"  at the hover point {hover_g:.1f} g: {p_h:.2f} W, {hover_g / p_h:.2f} g/W")

    if not res:
        sys.exit(1)
    print(f"\nAll-up {a.auw:.1f} g, four motors at {hover_g:.1f} g each, avionics {AVIONICS_W} W, "
          f"usable energy {E_WH[0]} to {E_WH[1]} Wh")
    for cfg, (gw, p_h) in res.items():
        total = 4 * p_h + AVIONICS_W
        lo, hi = 60 * E_WH[0] / total, 60 * E_WH[1] / total
        verdict = "PASS" if gw >= PASS_GW else ("MARGINAL" if gw >= FLOOR_GW else "FAIL")
        print(f"  {cfg:5s}: {gw:.2f} g/W -> {total:.1f} W total -> {lo:.1f} to {hi:.1f} min   [{verdict}]")
    if "open" in res and "ring" in res:
        cost = res["ring"][1] / res["open"][1] - 1
        print(f"  guard ring costs {100 * cost:+.1f} % of rotor power at hover (CFD predicted about +12 %)")
    print("\nThe flight-time line to trust is 'ring': that is how it flies.")


if __name__ == "__main__":
    main()
