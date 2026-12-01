#!/usr/bin/env python3
"""Runs the flight code of vision/pursuit, unchanged, against the MATLAB scenario.

MATLAB holds the truth: the trackingScenario, the camera and VL53L5CX models, the follower and the scoring. Each frame
it sends this process the simulated measurements. This process puts them through the real modules, in the order
vision/maixcam/main.py calls them, and returns the command:

    pursuit.bytetrack.ByteTracker      detections to tracks
    pursuit.lock.TargetLock            the lock, with the device profile
    pursuit.rangefuse.tof_range        the zones under the box to one range
    pursuit.control.FollowController   target filter (pursuit.target_kf.TargetKF) and follow law

Every range rule is the flight code's (FollowController.update and pursuit.rangefuse); this file holds none. Nothing
under vision/ is edited and no bytecode is written there. Stand-ins, all at the module's public edges:
  * the picture: flat coloured blocks for each person (no image of anyone), so the lock's real colour histogram runs;
  * faces: a random unit vector for the enrolled person and vectors at a set cosine, with a passing quality record,
    the pattern of vision/tests/test_identity_safety.py;
  * the camera profile: gc4653_portrait.yaml with calibrated=True, because the follow law refuses to pitch on a nominal
    lens and the simulated lens is exactly the nominal one;
  * for the reference filters only: an object with TargetKF's interface that forwards to the toolbox filter in MATLAB.

Wire format: two named pipes per process, little-endian float64 messages, each prefixed by its length in values.
"""
from __future__ import annotations

import argparse
import dataclasses
import errno
import logging
import math
import os
import select
import struct
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
VISION = os.path.join(ROOT, "vision")
sys.path.insert(0, VISION)

import numpy as np                                                      # noqa: E402

try:
    import cv2                                                          # noqa: E402
    cv2.setNumThreads(1)
except ImportError:
    cv2 = None

from pursuit.bytetrack import ByteTracker, Track                        # noqa: E402
from pursuit.config import Config                                       # noqa: E402
from pursuit.control import FollowController                            # noqa: E402
from pursuit.detect import Detection                                    # noqa: E402
from pursuit.facequality import FaceQuality, FaceQualityConfig          # noqa: E402
from pursuit.gallery import Gallery, Identity                           # noqa: E402
from pursuit.geometry import AttitudeHistory, CameraModel                 # noqa: E402
from pursuit.lock import LockState, TargetLock                          # noqa: E402
from pursuit.miniyaml import load_file                                  # noqa: E402
from pursuit.protocol import TOF_ZONES, TofFrame, Zone                   # noqa: E402
from pursuit.rangefuse import TofConfig, TofGeometry, tof_range          # noqa: E402

logging.disable(logging.WARNING)

W, H = 180, 320
ONE_WAY_S = 0.002               # s, UART command frame and handling (est; 48 B at 460800 is 1.04 ms)
FACE_HZ = 5.0                   # CameraSettings.face_hz
MAX_YAW_FACE_DPS = 10.0         # FaceDeviceSettings.max_yaw_rate_dps
COS_OWN, COS_OTHER = 0.60, 0.05  # face cosine against the enrolled vector (est; match 0.36, veto 0.15)
GOOD = FaceQuality(60.0, 0.95, 5.0, 0.0, 0.0, True)
MSG_RESET, MSG_STEP, MSG_QUIT = 1, 2, 9
REPLY_CMD, REPLY_RPC = 10, 20
RPC_PREDICT, RPC_UPDATE, RPC_RESET = 1, 2, 3
SRC = {"tof": 1, "camera": 1, "ground": 2, "box": 3}
RANGE_BOX, RANGE_CAMERA, RANGE_ASIS, RANGE_GATED, RANGE_CAMRULE = 1, 2, 3, 4, 5


# ------------------------------------------------------------------- wire --
class Pipe:
    """The two named pipes to one MATLAB worker."""

    def __init__(self, path_in: str, path_out: str, timeout_s: float):
        """Opens both ends, giving up after timeout_s so an abandoned runner cannot sit blocked in open()."""
        self.fd_in = os.open(path_in, os.O_RDONLY | os.O_NONBLOCK)
        t_end = time.monotonic() + timeout_s
        while True:
            try:
                self.fd_out = os.open(path_out, os.O_WRONLY | os.O_NONBLOCK)
                break
            except OSError as exc:
                if exc.errno != errno.ENXIO or time.monotonic() > t_end:
                    os.close(self.fd_in)
                    raise TimeoutError("no MATLAB peer") from exc
                time.sleep(0.01)
        os.set_blocking(self.fd_in, True)
        os.set_blocking(self.fd_out, True)

    def read(self, n: int) -> bytes:
        parts, got = [], 0
        while got < n:
            b = os.read(self.fd_in, n - got)
            if not b:
                raise ConnectionError("peer closed")
            parts.append(b)
            got += len(b)
        return b"".join(parts)

    def write(self, b: bytes) -> None:
        view = memoryview(b)
        while len(view):
            k = os.write(self.fd_out, view)
            view = view[k:]

    def close(self) -> None:
        os.close(self.fd_in)
        os.close(self.fd_out)


def recv_msg(conn: Pipe) -> np.ndarray:
    n = int(struct.unpack("<d", conn.read(8))[0])
    return np.frombuffer(conn.read(8 * n), dtype="<f8")


def send_msg(conn: Pipe, values) -> None:
    a = np.asarray(values, dtype="<f8")
    conn.write(struct.pack("<d", float(a.size)) + a.tobytes())


# ------------------------------------------------------------- stand-ins --
class SimLink:
    """What FollowController reads from its link."""

    def __init__(self):
        self.attitude_history = AttitudeHistory(span_s=3.0, maxlen=400)
        self.one_way_s = ONE_WAY_S


class SimFace:
    def __init__(self, vec, xyxy):
        self.embedding = np.asarray(vec, dtype=np.float32)
        self.xyxy = np.array(xyxy, dtype=np.float32)
        self.kps = None
        self.score = 0.95
        self.w = float(self.xyxy[2] - self.xyxy[0])
        self.h = float(self.xyxy[3] - self.xyxy[1])
        self.quality = GOOD


class RefFilter:
    """TargetKF's interface, forwarding to trackingEKF or trackingIMM in MATLAB."""

    NDIM = 6

    def __init__(self, conn):
        self.conn = conn
        self.max_coast_s = 1.0
        self.x = np.zeros(6)
        self.P = np.eye(6)
        self.initialised = False
        self.coast_s = 0.0
        self.updates = 0
        self.t = None
        self._valid = False
        self._now = 0.0

    def _rpc(self, kind, *vals):
        send_msg(self.conn, [REPLY_RPC, kind, self._now, *vals])
        r = recv_msg(self.conn)                  # init valid bearing range bearing-rate range-rate coast updates
        self.initialised = bool(r[0])
        self._valid = bool(r[1])
        if self._valid:
            self.x[0], self.x[2], self.x[3], self.x[5] = r[2], r[3], r[4], r[5]
        self.coast_s, self.updates = float(r[6]), int(r[7])

    def reset(self):
        self._rpc(RPC_RESET)
        self.t = None

    def predict_to(self, t):
        self._now = float(t)
        self._rpc(RPC_PREDICT)
        self.t = float(t)
        return 0.0

    def update(self, cx, cy, h, pos_std=None, h_std=None):
        self._rpc(RPC_UPDATE, float(cx), float(cy), float(h), float(pos_std), float(h_std))

    def innovation_sigmas(self, values, stds, channels=(0, 1, 2)):
        return [0.0] * len(channels)             # the reference filters gate inside MATLAB

    def inflate(self, channel, var):
        return None                              # each cue carries its own noise

    @property
    def valid(self):
        return self._valid

    @property
    def centre(self):
        return float(self.x[0]), float(self.x[1])

    @property
    def box_h(self):
        return float(self.x[2])

    @property
    def h_rate(self):
        return float(self.x[5])

    @property
    def velocity(self):
        return float(self.x[3]), float(self.x[4])


# ----------------------------------------------------------------- a run --
def unit(rng, dim=512):
    v = rng.normal(size=dim)
    return v / np.linalg.norm(v)


def at_cosine(v, c, rng):
    n = unit(rng, v.size)
    p = n - (n @ v) * v
    p /= np.linalg.norm(p)
    return c * v + math.sqrt(max(1.0 - c * c, 0.0)) * p


def iou(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    i = w * h
    return float(i / max((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i, 1e-9))


def hsv_to_bgr(hsv):
    if cv2 is not None:
        px = np.uint8([[hsv]])
        return cv2.cvtColor(px, cv2.COLOR_HSV2BGR)[0, 0].astype(np.int16)
    h, s, v = hsv[0] * 2.0, hsv[1] / 255.0, hsv[2] / 255.0
    c = v * s
    x = c * (1 - abs((h / 60.0) % 2 - 1))
    m = v - c
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60) % 6]
    return np.array([(b + m) * 255, (g + m) * 255, (r + m) * 255], dtype=np.int16)


class Run:
    def __init__(self, m: np.ndarray, conn, gallery_dir: str):
        # filter, range mode, latency, enrolled height, kf tuning x4, gate margin, seed, colours x6
        self.ref = int(m[1]) == 2
        self.range_mode = int(m[2])
        self.L = float(m[3])
        self.h_enrol = float(m[4])
        seed = int(m[10])
        hsv1, hsv2 = m[11:14], m[14:17]
        feet_check = bool(m[17]) if m.size > 17 else True  # the flight code's feet check: 0 off, 1 as configured

        cfg = Config()
        cfg.apply(load_file(os.path.join(VISION, "configs", "maixcam_device.yaml"))["pursuit"], "device profile")
        if not self.ref:
            over = {"kf_angle_std_px": float(m[5]), "kf_angle_accel_dps2": float(m[6]),
                    "kf_range_accel_mps2": float(m[7]), "innovation_gate_sigma": float(m[8])}
            cfg.control = dataclasses.replace(cfg.control, **over)
        cfg.control = dataclasses.replace(cfg.control, tof_gate_margin_m=float(m[9]), feet_check_enabled=feet_check)
        self.cfg = cfg
        cam = CameraModel.from_yaml(os.path.join(VISION, "configs", "gc4653_portrait.yaml"))
        self.cam_full = dataclasses.replace(cam, calibrated=True, _scaled={})
        self.cam = self.cam_full.for_frame(W, H)
        self.tofcfg = TofConfig()
        self.geom = TofGeometry(self.tofcfg)

        Track.reset_ids()
        self.tracker = ByteTracker(cfg.tracker)
        self.t_now = 0.0
        self.link = SimLink()
        self.ctrl = FollowController(cfg.control, self.cam_full, subject_height_m=self.h_enrol,
                                     clock=lambda: self.t_now)
        self.ctrl.attach_link(self.link)
        if self.ref:
            self.ctrl.kf = RefFilter(conn)

        rng = np.random.default_rng(seed)
        self.vec = unit(rng).astype(np.float32)
        self.face_own = at_cosine(self.vec, COS_OWN, rng).astype(np.float32)
        self.face_other = at_cosine(self.vec, COS_OTHER, rng).astype(np.float32)
        g = Gallery(gallery_dir)
        g.identities["target"] = Identity("target", self.vec[None, :], height_m=self.h_enrol)
        self.lock = TargetLock(cfg.lock, cfg.face, cfg.body, g, "target", reid=None,
                               quality_cfg=FaceQualityConfig(min_px=float(cfg.face.min_face_px)))
        self.colour = [hsv_to_bgr([int(v) for v in hsv1]), hsv_to_bgr([int(v) for v in hsv2])]
        self.noise = rng.integers(-14, 15, size=(H, W, 3), dtype=np.int16)
        bg = 120 + rng.integers(-10, 11, size=(H, W, 1), dtype=np.int16)
        self.bg = np.clip(np.repeat(bg, 3, axis=2), 0, 255).astype(np.uint8)
        self.next_face = -1e9
        self.bound = False
        self.ever_lost = False
        self.prev_t = None

    # -------------------------------------------------------------- picture --
    def render(self, boxes, depth):
        img = self.bg.copy()
        for i in np.argsort(-depth):
            b = boxes[i]
            if not np.all(np.isfinite(b)):
                continue
            x1, y1 = max(int(round(b[0])), 0), max(int(round(b[1])), 0)
            x2, y2 = min(int(round(b[2])), W), min(int(round(b[3])), H)
            if x2 <= x1 or y2 <= y1:
                continue
            bh = b[3] - b[1]
            neck = int(round(b[1] + 0.16 * bh))
            hip = int(round(b[1] + 0.51 * bh))
            t1, t2 = max(neck, 0), min(hip, H)
            if y2 > t2:                          # legs, dark trousers
                img[max(t2, y1):y2, x1:x2] = (45, 40, 40)
            if t2 > t1:
                img[t1:t2, x1:x2] = np.clip(self.colour[i] + self.noise[t1:t2, x1:x2], 0, 255).astype(np.uint8)
            if t1 > y1:                          # a plain block for the head
                wx = (x2 - x1) // 4
                img[y1:t1, x1 + wx:x2 - wx] = (110, 140, 170)
        return img

    # ------------------------------------------------- binding on the ground --
    def bind(self, t0, box, depth, tel):
        """The ground binding of the device, target alone in view, faces readable."""
        one = np.array([box[0], [np.nan] * 4])
        d = np.array([depth[0], np.inf])
        self.lock.set_context(on_ground=True, armed=False)
        frame = self.render(one, d)
        for j in range(60, 0, -1):
            t = t0 - j / 30.0
            self.link.attitude_history.add(t, 0.0, tel[1], tel[0])
            tracks = self.tracker.update([Detection(np.array(box[0], dtype=float), 0.85)], now=t)
            for tr in tracks:
                tr.predicted = False
            all_t = list(self.tracker.with_predicted(self.cfg.lock.coast_frames / 30.0))
            face = {}
            if tracks:
                bb = tracks[0].xyxy
                bw, bh = bb[2] - bb[0], bb[3] - bb[1]
                face = {tracks[0].track_id: SimFace(self.face_own, [bb[0] + 0.3 * bw, bb[1] + 0.02 * bh,
                                                                    bb[2] - 0.3 * bw, bb[1] + 0.16 * bh])}
            res = self.lock.update(frame, all_t, face, now=t, faces_read=True)
            if res.pending and res.track is not None:
                self.lock.accept(res.track.track_id)
        self.bound = self.lock.state is LockState.LOCKED
        self.lock.set_context(on_ground=False, armed=True)

    # ----------------------------------------------------------------- step --
    def step(self, m: np.ndarray, conn):
        i = 1
        t, psi, pitch, height, age = m[i:i + 5]
        i += 5
        odo = m[i:i + 4]                         # only MATLAB's filters use the odometry
        i += 4
        nd = int(m[i])
        i += 1
        dets = m[i:i + 6 * nd].reshape(nd, 6) if nd else np.zeros((0, 6))
        i += 6 * nd
        tbox = m[i:i + 8].reshape(2, 4)
        i += 8
        depth = m[i:i + 2]
        i += 2
        faceable = m[i:i + 2] > 0.5
        i += 2
        zs = m[i:i + TOF_ZONES].astype(int)
        i += TOF_ZONES
        zm = m[i:i + TOF_ZONES]
        i += TOF_ZONES

        if not self.bound and self.prev_t is None:
            self.bind(t, tbox, depth, (psi, pitch))
        self.t_now = t + self.L - ONE_WAY_S
        self.link.attitude_history.add(t, 0.0, pitch, psi)
        frame = self.render(tbox, depth)

        detections = [Detection(np.array(d[:4], dtype=float), float(d[4])) for d in dets]
        measured = self.tracker.update(detections, now=t)
        for tr in measured:
            tr.predicted = False
        tracks = list(self.tracker.with_predicted(self.cfg.lock.coast_frames / 30.0))

        # face of the target only, 5 Hz, as OnboardApp.step reads it
        face_by_track, read = {}, False
        cand = next((tr for tr in measured if tr.track_id == self.lock.target_id), None)
        if cand is not None and t >= self.next_face:
            a, b = self.link.attitude_history.at(t - 0.2), self.link.attitude_history.at(t)
            rate = abs(b[2] - a[2]) / 0.2 if a is not None and b is not None else 0.0
            if rate <= MAX_YAW_FACE_DPS:
                self.next_face = t + 1.0 / FACE_HZ
                read = True
                ov = [iou(cand.xyxy, tb) if np.all(np.isfinite(tb)) else 0.0 for tb in tbox]
                who = int(np.argmax(ov))
                if ov[who] > 0.1 and faceable[who]:
                    bb = cand.xyxy
                    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
                    vec = self.face_own if who == 0 else self.face_other
                    face_by_track[cand.track_id] = SimFace(vec, [bb[0] + 0.3 * bw, bb[1] + 0.02 * bh,
                                                                 bb[2] - 0.3 * bw, bb[1] + 0.16 * bh])
        for tr in tracks:
            tr.is_target = False
        lock = self.lock.update(frame, tracks, face_by_track, now=t, faces_read=read)
        if lock.track is not None:
            lock.track.is_target = True

        # range cues
        # The onboard rules are the flight code's (FollowController.update, rangefuse.metric_range); none live here.
        obs, zones_used = None, 0
        use_height = self.range_mode != RANGE_BOX
        tf, geom = None, None
        if self.range_mode in (RANGE_ASIS, RANGE_GATED) and lock.has_target:
            tf = TofFrame(front=tuple(Zone(int(s), int(min(max(round(v), 0), 8191))) for s, v in zip(zs, zm)))
        if self.range_mode == RANGE_ASIS and lock.has_target:   # the fusion with no camera check, for comparison
            obs, _ = tof_range(tf, lock.xyxy, self.cam, self.geom, 0.0, pitch, age)
        elif self.range_mode in (RANGE_GATED, RANGE_CAMRULE):   # RANGE_CAMRULE: the same rules with no ToF frame
            geom = self.geom

        dt = (t - self.prev_t) if self.prev_t is not None else 1.0 / 30.0
        self.prev_t = t
        cmd = self.ctrl.update(lock, W, H, dt, armed=True, t_frame=t, range_obs=obs,
                               height_m=height if use_height else None, rear_clear=False,
                               tof_frame=tf, tof_geometry=geom, tof_age_s=age)
        detail = obs.detail if obs is not None else (self.ctrl.tof_detail if lock.commanding else ())
        for r, c, _mm in detail:
            zones_used |= 1 << (r * 4 + c)

        # readout for the scoring
        state = {LockState.LOCKED: 1, LockState.COASTING: 2}.get(lock.state, 3)
        who = 0                                  # truth id of the detection the lock's track took this frame
        if lock.track is not None and detections and lock.track.time_since_update == 0:
            ov = [iou(lock.track.xyxy, d[:4]) for d in dets]
            j = int(np.argmax(ov))
            if ov[j] > 0.5:
                who = int(dets[j, 5])
        rhat, bhat, rdot = np.nan, np.nan, np.nan
        if lock.commanding and self.ctrl.range_est_m is not None:
            rhat, rdot = self.ctrl.range_est_m, self.ctrl.range_rate_mps
            if self.ctrl.kf.valid:
                bhat = self.ctrl.kf.x[0]
        src = SRC.get(self.ctrl.range_source, 0) if lock.commanding else 0
        rtof = np.nan
        if lock.commanding and self.ctrl.r_tof_m is not None:
            rtof = self.ctrl.r_tof_m
        send_msg(conn, [REPLY_CMD, cmd.pitch, cmd.yaw_rate, state, who, rhat, bhat, rdot, src, rtof,
                        float(self.ctrl.posture_upright), float(self.ctrl.filter_resets), float(zones_used),
                        float(self.ctrl.crouch_onset)])


# ------------------------------------------------------------------ main --
def serve(path_in: str, path_out: str, idle_s: float) -> None:
    gallery_dir = tempfile.mkdtemp(prefix="trk_tb_gallery_")
    while True:
        try:
            conn = Pipe(path_in, path_out, idle_s)
        except TimeoutError:
            return
        run = None
        try:
            while True:
                ready, _, _ = select.select([conn.fd_in], [], [], idle_s)
                if not ready:
                    return
                m = recv_msg(conn)
                kind = int(m[0])
                if kind == MSG_RESET:
                    run = Run(m, conn, gallery_dir)
                    send_msg(conn, [REPLY_CMD])
                elif kind == MSG_STEP:
                    run.step(m, conn)
                elif kind == MSG_QUIT:
                    conn.close()
                    return
        except ConnectionError:
            conn.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fifo-in", required=True)
    ap.add_argument("--fifo-out", required=True)
    ap.add_argument("--idle", type=float, default=300.0)
    a = ap.parse_args()
    serve(a.fifo_in, a.fifo_out, a.idle)
