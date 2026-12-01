#!/usr/bin/env python3
"""Bearing loop margins of the real follow law with the onboard numbers: sim/track_toolbox/yaw_margin.py's own probe (imported, not changed).

Changed inputs: one-way delay 14.6 ms (the SIL's own link, probe_yaw.csv); yaw lag 33, 50, 67 ms after 17 ms; telemetry stamped 0, 20, 40 ms
later than the attitude it carries (the MaixCAM stamps at poll time; MSP age 15 ms plus the wait in the UART queue, 0 to 33 ms, calc).
Disk margin: alpha = 1 / max |S - 1/2| on the probe grid. Writes bearing_law.csv. (calc)"""
import csv, dataclasses, math, multiprocessing as mp, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(H, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(R, "sim", "track_toolbox"))
import yaw_margin as Y
Y.ONE_WAY = 0.0146
BINS = [2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30, 35, 40, 46, 52, 58, 66, 74, 82, 90, 100, 110, 120, 130, 140, 146]
def one(job):
    c, cam, lat, tau, skew, brk = job
    cur = Y.loop_gain(c, cam, lat, (0.017, tau), skew, BINS, brk)
    pm, gm, fc, fg = Y.margins(cur); L = np.array([x[1] for x in cur]); al = min(1 / np.max(np.abs(1 / (1 + L) - .5)), 1.999)
    dm = pm * math.pi / 180 / (2 * math.pi * fc) * 1e3 if fc and math.isfinite(pm) else math.inf
    return [brk, round(lat * 1e3, 1), round(tau * 1e3), round(skew * 1e3), round(pm, 1), fc and round(fc, 3), round(gm, 2), fg and round(fg, 2), dm if math.isinf(dm) else round(dm), round(al, 3),
            round(20 * math.log10((2 + al) / (2 - al)), 2), round(2 * math.degrees(math.atan(al / 2)), 1)]
if __name__ == "__main__":
    base = Y.Config(); base.apply(Y.load_file(os.path.join(Y.VISION, "configs", "maixcam_device.yaml"))["pursuit"], "device profile")
    cam = Y.CameraModel.from_yaml(os.path.join(Y.VISION, "configs", "gc4653_portrait.yaml")); cam = dataclasses.replace(cam, calibrated=True, _scaled={})
    p = dataclasses.replace(base.control, yaw_deadband_deg=0.0, slew_deg_per_s=2000.0)
    Y.ONE_WAY = 0.002                      # the check is against a plant delay of 0.100 + 0.002 s
    print("probe check", Y.ideal_check(p, cam), flush=True)
    Y.ONE_WAY = 0.0146
    if "check" in sys.argv: sys.exit()
    J = [(p, cam, l, t, s, b) for l in (.0575, .045, .1, .15) for t in (.05, .033, .067) for s in (0., .02, .04) for b in ("command", "plant")]
    with open(os.path.join(H, "bearing_law.csv"), "w") as f, mp.Pool(2) as pool:
        w = csv.writer(f); w.writerow("break,lat_ms,tauY_ms,stamp_late_ms,pm_deg,fc_hz,gm_db,fg_hz,delay_ms,disk_alpha,disk_db,disk_deg".split(","))
        for r in pool.imap(one, J): w.writerow(r); f.flush()
