"""The MaixCAM's onboard app (vision/maixcam/main.py) on Simulink's clock.

Nothing here re-implements the app. The objects are the ones main.py builds: OnboardApp (the 30 Hz step: the frame
clock and its stall and 95th-percentile rules, range fusion from the ToF zones, the follow law, the flag rules,
OnboardCommand), UartLink (the UART parser and its clocks), FollowController, TofGeometry, GestureFilter.

What is replaced, exactly as the retired Python SIL replaced the laptop's camera:
  - the camera, detector, tracker and lock: the box a detector would return for one person standing in the scene,
    through pursuit.geometry.CameraModel (the lens and 10 deg tilt of vision/configs/gc4653_portrait.yaml, marked
    calibrated: the follow law refuses to pitch otherwise), and the lock state that follows from it (LOCKED while a box
    exists; COASTING then LOST without one). Face and pose models are not run, so no gesture is ever seen;
  - the UART: bytes from the companion block's ring and bytes handed back to it;
  - the clock: the frame is read at the block's sample hit, the command leaves T_py later.

The camera's outline, noise and timing are sensor models (est), documented in docs/record/notes/sil.md. Nothing here
models flight.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if os.path.join(ROOT, "vision") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "vision"))

from maixcam.camera import PortraitFrame                                 # noqa: E402
from maixcam.main import OnboardApp                                      # noqa: E402
from maixcam.settings import load_settings                               # noqa: E402
from maixcam.uart_link import UartLink, ms_of                            # noqa: E402
from pursuit.control import FollowController                             # noqa: E402
from pursuit.geometry import CameraModel                                 # noqa: E402
from pursuit.lock import LockResult, LockState                           # noqa: E402
from pursuit.protocol import (LIGHT_LOCKED, LIGHT_NONE, OnboardCommand,  # noqa: E402
                              encode_frame)

DEG = math.pi / 180.0
DET_W, DET_H = 180, 320             # the upright detection channel (maixcam/camera.py)
HALF_W = 0.22                       # m, half the person's width (same as sil.md)
N_OUT = 68                          # fcsil.h FCSIL_AICMD_N
LINE_S = 48 * 10 / 460800.0         # the command frame on the UART, about 1.0 ms


class SimClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class SimPort:
    """Stands in for the MaixPy UART object."""

    def __init__(self):
        self.rx = bytearray()
        self.tx = bytearray()

    def read(self, n=-1, timeout=0):
        data = bytes(self.rx)
        self.rx.clear()
        return data

    def write(self, b):
        self.tx += bytes(b)
        return len(b)


class SimTrack:
    def __init__(self, xyxy):
        self.track_id = 1
        self.xyxy = xyxy
        self.predicted = False
        self.is_target = False


class SimCamera:
    scale = 1.0

    def __init__(self):
        self.index = 0
        self.frame = None
        self.next_exposure = 0.0
        self.frozen = False

    def expose(self, t_e):
        if not (self.frozen and self.frame is not None):
            self.index = (self.index + 1) & 0xFFFFFFFF
            self.frame = PortraitFrame(self.index, t_e, None, None, DET_W, DET_H)

    def read(self):
        return self.frame

    def face_crop(self, det_box, now):
        return None


class SimDetector:
    """Returns the box of the scene (set for each frame)."""

    def __init__(self):
        self.box = None

    def __call__(self, frame):
        return [] if self.box is None else [SimTrack(self.box)]


class SimTracker:
    def __init__(self):
        self.last = []

    def update(self, detections, now=None):
        self.last = detections
        return detections

    def with_predicted(self, limit_s):
        return list(self.last)


class SimFaces:
    def read(self, crop):
        return None, ""


class SimPose:
    def read(self, frame):
        return []


class SimIdentity:
    height_m = 1.75


class SimGallery:
    identities = {"subject": SimIdentity()}

    def __contains__(self, k):
        return k in self.identities

    def colour_of(self, k):
        return (0, 255, 255)

    def load_all(self):
        pass


class SimLock:
    """LOCKED while the scene gives a box; COASTING for unlock_frames, then LOST (pursuit/lock.py's timing)."""
    target_id = 1
    pending_id = None

    def __init__(self, unlock_s):
        self.unlock_s = unlock_s
        self.lost_since = None

    def set_context(self, on_ground=False, armed=False):
        pass

    def accept(self, tid):
        pass

    def update(self, bgr, tracks, faces, now=None, faces_read=False):
        if tracks:
            self.lost_since = None
            return LockResult(LockState.LOCKED, track=tracks[0], xyxy=tracks[0].xyxy, confidence=0.9, source="body",
                              target_name="subject", commanding=True)
        if self.lost_since is None:
            self.lost_since = now
        miss = now - self.lost_since
        if miss < self.unlock_s:
            return LockResult(LockState.COASTING, miss_s=miss, commanding=False)
        return LockResult(LockState.LOST, miss_s=miss, commanding=False)


class Sim:
    """One power-up of the vision board."""

    def __init__(self, seed: int, T_py: float, box_sigma: float, gait: float, cam_above: float, lens_h: float,
                 cam_x: float = 0.0, cam_y: float = 0.0):
        self.clock = SimClock()
        self.port = SimPort()
        self.rng = np.random.default_rng(int(seed) + 1000)
        self.T_py = T_py
        self.box_sigma = box_sigma
        self.gait = gait
        self.cam_above = cam_above
        self.cam_x, self.cam_y = cam_x, cam_y      # camera ahead of and right of the CG, m (sensor geometry)
        cfg, dev = load_settings(os.path.join(ROOT, "vision", "configs", "maixcam_device.yaml"))
        dev.target = "subject"
        dev.faces.thresholds_validated = True       # a simulation assumption: VIS-001 passed on the device
        # the placeholder the device profile keeps "from CAD": camera above the 3901-L0X lens (pursuit_params.m)
        cfg.control.camera_height_offset_m = cam_above - lens_h
        self.cam = SimCamera()
        self.det = SimDetector()
        link = UartLink(self.port, clock=self.clock)
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):     # the first controller reads the uncalibrated profile
            self.app = OnboardApp(cfg, dev, camera=self.cam, detector=self.det, faces=SimFaces(), pose=SimPose(),
                                  link=link, recorder=None, gallery=SimGallery(), body_reid=None, clock=self.clock)
        model = CameraModel.from_yaml(dev.profile_path())
        self.model = replace(model, calibrated=True, name="gc4653 nominal, taken as calibrated", _scaled={})
        self.app.controller = FollowController(cfg.control, self.model, subject_height_m=1.75, clock=self.clock)
        self.app.controller.attach_link(link)
        self.app.tracker = SimTracker()
        self.app.lock = SimLock(cfg.lock.unlock_frames / 30.0)
        self.link = link
        self.out = np.zeros(N_OUT)
        self.id = 0
        self.last_total = 0
        self.last_cmd = None
        self.seq = 0
        self.frame_n = 0
        self.script_alt = 0.0
        real_poll = link.poll
        def poll():
            n = real_poll()
            self.clock.now = self.t_send        # the Python stage's time passes after the poll
            return n
        link.poll = poll
        self.t_send = 0.0
        self.log = None

    # ------------------------------------------------------------ the scene --
    def box(self, x, y, h, roll, pitch, yaw, px, py, ph, hidden, speed, t):
        if hidden > 0.5:
            return None
        zc = h + self.cam_above
        cy, sy = math.cos(yaw * DEG), math.sin(yaw * DEG)
        xc = x + self.cam_x * cy - self.cam_y * sy     # the camera's own position (body forward, right to north, east)
        yc = y + self.cam_x * sy + self.cam_y * cy
        dx, dy = px - xc, py - yc
        r = math.hypot(dx, dy)
        if r < 0.3:
            return None
        fwd, right = dx * cy + dy * sy, -dx * sy + dy * cy
        beta = math.degrees(math.atan2(right, fwd))
        dbeta = math.degrees(math.atan2(HALF_W, r))
        b, e = [], []
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            el = math.degrees(math.atan2(frac * ph - zc, r))
            for off in (-dbeta, dbeta):
                b.append(beta + off)
                e.append(el)
        cam = self.model.for_frame(DET_W, DET_H)
        p = cam.pixel_from_angles(b, e, roll, pitch)
        p = p[np.all(np.isfinite(p), axis=1)]
        if len(p) < 6:
            return None
        x1, y1, x2, y2 = p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()
        full = max(x2 - x1, 1e-6) * max(y2 - y1, 1e-6)
        if speed > 0.2 and self.gait:
            y2 = y1 + (y2 - y1) * (1.0 + self.gait * math.sin(2 * math.pi * 1.8 * t))
        n = self.rng.normal(0.0, self.box_sigma, 4)
        x1, y1, x2, y2 = x1 + n[0], y1 + n[1], x2 + n[2], y2 + n[3]
        cx1, cy1 = min(max(x1, 0.0), DET_W - 1.0), min(max(y1, 0.0), DET_H - 1.0)
        cx2, cy2 = min(max(x2, 0.0), DET_W - 1.0), min(max(y2, 0.0), DET_H - 1.0)
        if (cx2 - cx1) * (cy2 - cy1) < 0.35 * full or (cy2 - cy1) < 10.0:
            return None
        return np.array([cx1, cy1, cx2, cy2], dtype=np.float32)

    # ---------------------------------------------------------------- frame --
    def frame_step(self, u):
        t, T_cam = u[0], u[1]
        x, y, h, roll, pitch, yaw = u[3:9]
        px, py, ph, hidden, speed = u[9:14]
        script_on, s_roll, s_pitch, s_yaw, s_alt, s_flags = u[14:20]
        dead, frozen, camfreeze = u[20] > 0.5, u[21] > 0.5, u[22] > 0.5
        total = int(u[23])
        ring = u[24:536]
        if dead:
            self.last_total = total
            return self.out
        # bytes that reached the board since the last frame
        n_new = total - self.last_total
        if n_new > 0:
            n_new = min(n_new, 512)
            idx = (np.arange(total - n_new, total) % 512).astype(int)
            self.port.rx += bytes(np.asarray(ring[idx], dtype=np.uint8).tolist())
        self.last_total = total

        t_e = t - T_cam
        self.t_send = t + max(self.T_py + float(self.rng.uniform(-0.002, 0.002)), 0.001)
        self.clock.now = t                     # the poll below sees the line as it stands now

        if frozen and self.last_cmd is not None:
            # a hung pipeline whose UART side keeps sending: fresh sequence and send stamp, the frame stays
            self.link.poll()
            c = self.last_cmd
            self.seq = (self.seq + 1) & 0xFFFFFFFF
            c = replace(c, seq=self.seq, t_ms=max(ms_of(self.t_send), c.exposure_ms))
            self.last_cmd = c
            self.port.tx.clear()
            self.link.send(c)
        elif script_on > 0.5:
            self.link.poll()
            self.frame_n += 1
            self.seq = (self.seq + 1) & 0xFFFFFFFF
            flags = int(s_flags) & 0x3F
            exp = ms_of(t_e)
            light = LIGHT_LOCKED if flags & 2 else LIGHT_NONE
            c = OnboardCommand(seq=self.seq, t_ms=max(ms_of(self.t_send), exp), exposure_ms=exp, frame=self.frame_n,
                               roll=float(s_roll), pitch=float(s_pitch), yaw_rate=float(s_yaw), alt_sp=float(s_alt),
                               flags=flags, light=light, light_rgb=(0, 255, 255))
            self.last_cmd = c
            self.port.tx.clear()
            self.link.send(c)
        else:
            self.cam.frozen = camfreeze
            self.cam.expose(t_e)
            self.det.box = self.box(x, y, h, roll, pitch, yaw, px, py, ph, hidden, speed, t_e)
            self.port.tx.clear()
            self.app.step()
            if self.log is not None:
                c = self.app.controller
                row = self.app.last_row
                self.log.append((t_e, _f(c.range_est_m), _f(c.r_box_m), _f(c.r_ground_m), _f(c.r_tof_m),
                                 {"box": 0.0, "ground": 1.0, "tof": 2.0}.get(c.range_source, -1.0),
                                 float(row["cmd"][1]), float(row["cmd"][3]), float(row["flags"]),
                                 float(c.posture_upright), float(getattr(c, "crouch_onset", False)), float(c.keepout)))
            # the command the app just sent (for the frozen-pipeline case)
            raw = bytes(self.port.tx)
            if len(raw) >= 48:
                self.last_cmd = OnboardCommand.unpack(raw[4:46])
                self.seq = self.last_cmd.seq
        tx = bytes(self.port.tx)
        self.port.tx.clear()
        if tx:
            self.id += 1
            o = np.zeros(N_OUT)
            o[0] = self.id
            o[1] = math.ceil((self.t_send + LINE_S) * 1000.0)
            n = min(len(tx), N_OUT - 3)
            o[2] = n
            o[3:3 + n] = np.frombuffer(tx[:n], dtype=np.uint8)
            self.out = o
        return self.out


_SIM: Sim | None = None


def _f(v):
    return float("nan") if v is None else float(v)


def reset(seed, T_py, box_sigma, gait, cam_above, lens_h, cam_x=0.0, cam_y=0.0):
    global _SIM
    _SIM = Sim(int(seed), float(T_py), float(box_sigma), float(gait), float(cam_above), float(lens_h), float(cam_x),
               float(cam_y))
    return True


def step(u):
    """u: array of doubles (536); returns the fcsil_companion ai_cmd vector (68) as a list."""
    a = np.asarray(u, dtype=float)
    return _SIM.frame_step(a).tolist()


def set_ground(on):
    """A configuration trial: the follow law's ground-plane range cue on or off (ControlConfig.use_ground_range)."""
    _SIM.app.controller.cfg.use_ground_range = bool(on)
    return True


def log_on():
    _SIM.log = []


def log_get():
    """The per-frame log of the follow law (for the record's range plots): a flat list, 12 columns per frame:
    exposure time, range estimate, box range, ground range, ToF range, range source, cmd[1], cmd[3], flags,
    posture upright, crouch-onset hold, keep-out."""
    out = []
    for row in (_SIM.log or []):
        out.extend(row)
    return out


def info():
    """Follow-law internals of the last frame, for the log."""
    s = _SIM
    if s is None:
        return [float("nan")] * 4
    c = s.app.controller
    r = c.range_est_m if c.range_est_m is not None else float("nan")
    return [float(r), float(c.keepout), float(c.reverse_inhibited), float(c.posture_upright)]
