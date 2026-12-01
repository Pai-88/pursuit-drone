#!/usr/bin/env python3
"""Yaw-loop margins of the real follow law, by sine injection at the commanded yaw rate.

FollowController, TargetKF, the Smith predictor and the device profile run unchanged, with the yaw deadband off and the
slew limit opened, because a margin is a property of the linear loop. The plant is a yaw-rate model and each frame's box
is the projection of a fixed person through the GC4653 model. At each frequency a sine d is added to the command u, and
the loop gain is L = -U / (U + D) from the DFT over a whole number of cycles. Two places to break the loop:
  command   d also enters the predictor's record of what was sent: the loop of docs/record/notes/control.md;
  plant     d reaches the aircraft only, so the predictor does not know about it: how much the real yaw response may
            differ from the model before the loop goes unstable.

Cases: kf_angle_accel_dps2 30 and 45; exposure to command 45, 70, 100, 150 ms; two yaw responses (the 0.10 s the
predictor assumes, and the SIL's 17 ms plus a 50 ms lag); telemetry time stamps exact or 20 ms off either way. The stamp
error is what lets the aircraft's own turning leak through the world-bearing filter, the one path on which the filter's
tuning can reach the loop.

Pass, fixed before the run: phase margin at least 35 deg and gain margin at least 6 dB in every case, at both breaks. Writes
out/yaw_margin.json. All results (calc).
"""
from __future__ import annotations

import dataclasses
import json
import logging
import math
import multiprocessing as mp
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
VISION = os.path.join(ROOT, "vision")
sys.path.insert(0, VISION)

from pursuit.config import Config                       # noqa: E402
from pursuit.control import FollowController            # noqa: E402
from pursuit.geometry import AttitudeHistory, CameraModel  # noqa: E402
from pursuit.lock import LockResult, LockState          # noqa: E402
from pursuit.miniyaml import load_file                  # noqa: E402

logging.disable(logging.WARNING)
W, H = 180, 320
FPS = 30.0
ONE_WAY = 0.002
TEL_T, TEL_AGE = 0.020, 0.015       # 50 Hz telemetry, 15 ms old when it arrives (est)
K_FRAMES, SETTLE = 300, 240         # DFT length (10 s) and settling frames
AMP = 2.0                           # deg/s
PM_MIN, GM_MIN = 35.0, 6.0
PLANTS = {"assumed 0.10 s": (0.102, 0.0), "SIL 17 ms + 50 ms lag": (0.017, 0.050)}
BINS = [3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30, 38, 46, 56, 66, 78, 90, 104, 118, 130, 140, 146]   # cycles per 10 s


class Link:
    def __init__(self):
        self.attitude_history = AttitudeHistory(span_s=3.0, maxlen=400)
        self.one_way_s = ONE_WAY


class Plant:
    """Yaw angle from a rate command held between events, integrated exactly."""

    def __init__(self, tau):
        self.tau, self.t, self.psi, self.r, self.w = tau, 0.0, 0.0, 0.0, 0.0
        self.q = deque()

    def _go(self, t):
        h = t - self.t
        if h <= 0.0:
            return
        if self.tau > 0.0:
            e = math.exp(-h / self.tau)
            self.psi += self.w * h + (self.r - self.w) * self.tau * (1.0 - e)
            self.r = self.w + (self.r - self.w) * e
        else:
            self.psi += self.w * h
            self.r = self.w
        self.t = t

    def advance(self, t):
        while self.q and self.q[0][0] <= t:
            ta, w = self.q.popleft()
            self._go(ta)
            self.w = w
        self._go(t)
        return self.psi


def person_box(cam, rel_deg):
    px = cam.pixel_from_angles([rel_deg, rel_deg], [math.degrees(math.atan((1.75 - 0.5) / 3.0)),
                                                    math.degrees(math.atan(-0.5 / 3.0))])
    half = 0.22 * cam.fx / 3.0
    u = float(px[0][0])
    return np.array([u - half, px[0][1], u + half, px[1][1]], dtype=np.float32)


def loop_gain(cfg, cam_full, latency, plant, skew, bins, brk="command", amp=AMP):
    delay, tau = plant
    out = []
    cam = cam_full.for_frame(W, H)
    for m in bins:
        f = m / (K_FRAMES / FPS)
        clock = [0.0]
        link = Link()
        ctl = FollowController(cfg, cam_full, subject_height_m=1.75, clock=lambda: clock[0])
        ctl.attach_link(link)
        p = Plant(tau)
        tel_k, exp_k = 0, 0
        pending, exposed = deque(), {}
        us, ws = [], []
        for k in range(SETTLE + K_FRAMES):
            t = k / FPS
            issue = t + latency - ONE_WAY
            # exposures and telemetry samples up to this command, in time order: the command is issued after later
            # frames have already been exposed when the latency is longer than a frame
            while min(tel_k * TEL_T, exp_k / FPS) <= issue:
                if exp_k / FPS <= tel_k * TEL_T:
                    exposed[exp_k] = p.advance(exp_k / FPS)
                    exp_k += 1
                else:
                    pending.append((tel_k * TEL_T, p.advance(tel_k * TEL_T)))
                    tel_k += 1
            while pending and pending[0][0] <= issue - TEL_AGE:
                tau_s, yaw = pending.popleft()
                link.attitude_history.add(tau_s + skew, 0.0, 0.0, yaw)
            psi = exposed.pop(k)
            clock[0] = issue
            lock = LockResult(LockState.LOCKED, xyxy=person_box(cam, -psi), source="body", commanding=True,
                              confidence=1.0)
            u = ctl.update(lock, W, H, 1.0 / FPS, armed=True, t_frame=t, height_m=0.5, rear_clear=False).yaw_rate
            w = u + amp * math.sin(2.0 * math.pi * f * t)
            p.q.append((issue + delay, w))
            if brk == "command":                 # the predictor is told about the injected part too
                ctl._cmd_hist[-1] = (ctl._cmd_hist[-1][0], w)
            if k >= SETTLE:
                us.append(u)
                ws.append(w)
        e = np.exp(-2j * np.pi * m * np.arange(K_FRAMES) / K_FRAMES)
        out.append((f, complex(-np.sum(np.array(us) * e) / np.sum(np.array(ws) * e))))
    return out


def margins(curve):
    fs = np.array([c[0] for c in curve])
    L = np.array([c[1] for c in curve])
    mag = 20.0 * np.log10(np.abs(L))
    ph = np.degrees(np.unwrap(np.angle(L)))
    while ph[0] > 0.0:
        ph -= 360.0
    pm, fc = math.inf, None
    for i in range(len(fs) - 1):
        if mag[i] >= 0.0 > mag[i + 1]:
            a = mag[i] / (mag[i] - mag[i + 1])
            p = ph[i] + a * (ph[i + 1] - ph[i])
            if 180.0 + p < pm:
                pm = 180.0 + p
                fc = float(np.exp(np.log(fs[i]) + a * np.log(fs[i + 1] / fs[i])))
    gm, fg = math.inf, None
    for i in range(len(fs) - 1):
        for level in (-180.0, -540.0):
            if (ph[i] - level) * (ph[i + 1] - level) <= 0.0 and ph[i] != ph[i + 1]:
                a = (level - ph[i]) / (ph[i + 1] - ph[i])
                g = -(mag[i] + a * (mag[i + 1] - mag[i]))
                if g < gm:
                    gm, fg = float(g), float(np.exp(np.log(fs[i]) + a * np.log(fs[i + 1] / fs[i])))
    return pm, gm, fc, fg


def ideal_check(cfg, cam_full):
    """With the predictor exact the loop is C(z) on a discrete integrator: the probe must return that."""
    curve = loop_gain(cfg, cam_full, 0.070, (0.102, 0.0), 0.0, [5, 13, 30, 66, 118])
    T = 1.0 / FPS
    err = 0.0
    for f, L in curve:
        z = np.exp(2j * np.pi * f * T)
        ideal = (cfg.yaw_kp_dps_per_deg + cfg.yaw_kd_dps_per_dps * (1 - 1 / z) / T) * T / (z - 1)
        err = max(err, abs(L / ideal - 1.0))
    return err


def one(job):
    c, cam, acc, lat, name, skew, brk = job
    pm, gm, fc, fg = margins(loop_gain(dataclasses.replace(c, kf_angle_accel_dps2=acc), cam, lat, PLANTS[name], skew, BINS, brk))
    return {"accel": acc, "break": brk, "latency_ms": round(lat * 1000), "plant": name, "skew_ms": round(skew * 1000),
            "pm_deg": pm, "gm_db": gm, "fc_hz": fc, "fg_hz": fg}


def main():
    base = Config()
    base.apply(load_file(os.path.join(VISION, "configs", "maixcam_device.yaml"))["pursuit"], "device profile")
    cam = CameraModel.from_yaml(os.path.join(VISION, "configs", "gc4653_portrait.yaml"))
    cam = dataclasses.replace(cam, calibrated=True, _scaled={})
    probe = dataclasses.replace(base.control, yaw_deadband_deg=0.0, slew_deg_per_s=2000.0)
    check = ideal_check(probe, cam)
    print(f"probe against the exact loop, worst relative error {check:.4f}", flush=True)
    jobs = [(probe, cam, acc, lat, name, skew, brk) for acc in (30.0, 45.0) for lat in (0.045, 0.070, 0.100, 0.150)
            for name in PLANTS for skew in (0.0, 0.020, -0.020) for brk in ("command", "plant")]
    with mp.Pool(3) as pool:
        rows = []
        for r in pool.imap(one, jobs):
            rows.append(r)
            if len(rows) % 8 == 0:
                print(len(rows), "of", len(jobs), flush=True)
    worst = {}
    for acc in ("30", "45"):
        for brk in ("command", "plant"):
            r = [x for x in rows if x["accel"] == float(acc) and x["break"] == brk]
            worst[f"{acc}_{brk}"] = {"pm_deg": min(x["pm_deg"] for x in r), "gm_db": min(x["gm_db"] for x in r)}
    ok = all(worst[f"45_{b}"]["pm_deg"] >= PM_MIN and worst[f"45_{b}"]["gm_db"] >= GM_MIN for b in ("command", "plant"))
    with open(os.path.join(HERE, "out", "yaw_margin.json"), "w") as fh:
        json.dump({"probe_error": check, "pass_rule": {"pm_deg": PM_MIN, "gm_db": GM_MIN}, "worst": worst, "pass_45": ok,
                   "cases": rows}, fh, indent=1)
    print("worst", worst, "pass at 45:", ok)


if __name__ == "__main__":
    main()
