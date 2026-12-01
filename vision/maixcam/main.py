"""PURSUIT-1 onboard vision: the 30 Hz pipeline on the MaixCAM Lite.

    camera (portrait) -> YOLO11n persons -> ByteTrack -> target lock
        -> face crop of the target at 5 Hz -> range (front ToF under the
        box, else ground plane, else box height) -> follow law
        -> protocol v3 command over UART1 to the XIAO companion

The same pursuit modules as the laptop path (tracker, lock, target filter,
geometry, follow law), so the host tests exercise this code (vision/tests/
test_maixcam_app.py runs OnboardApp against a fake maix package).

What this computer may and may not do (FRONTIER section 2.5, item 7):
  * it sends setpoints the companion checks; it never commands thrust, never
    moves ARM (the pilot's radio holds ARM and MSP OVERRIDE) and never
    transmits by radio: Wi-Fi is switched off at start;
  * FLAG_ARMED means "my pipeline is live and I ask to fly". It is never set
    without an enrolled target (IDML-06), with the device's face thresholds
    still placeholders (unless the bench-only allow_unvalidated), or on the
    first frame after a stall of more than 150 ms; without it the companion
    lands (SAF-03);
  * a lock is bound only on the ground with Betaflight disarmed, one person
    in view, and the candidate accepting with both hands up (IDML-03). In
    the air a lost lock is held and landed, never re-bound, and no identity
    moves while armed; body-only re-acquisition is off (AA-03);
  * gestures may only ask to HOLD or LAND;
  * the 95th percentile frame interval over 2 s above 120 ms holds (AA-05).

Run on the device:  python3 /root/pursuit/vision/maixcam/main.py \\
    --config /root/pursuit/vision/configs/maixcam_device.yaml
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from collections import deque

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:          # run as a script
    sys.path.insert(0, os.path.dirname(_HERE))

from pursuit.bytetrack import ByteTracker                       # noqa: E402
from pursuit.control import FollowController                    # noqa: E402
from pursuit.facequality import FaceQualityConfig               # noqa: E402
from pursuit.gallery import Gallery                             # noqa: E402
from pursuit.lock import LockState, TargetLock                  # noqa: E402
from pursuit.protocol import (FLAG_ARMED, FLAG_FAILSAFE,        # noqa: E402
                              FLAG_LOCKED, FRAME_AGE_MAX_MS,
                              OnboardCommand)
from pursuit.rangefuse import TofGeometry                       # noqa: E402
from pursuit.status_light import (light_from_lock,              # noqa: E402
                                  with_light)

from maixcam.gestures import GestureFilter, match_pose          # noqa: E402
from maixcam.uart_link import ms_of                             # noqa: E402

# Run at start: no radio on this computer while the app runs (FRONTIER
# section 2.3: no Wi-Fi in flight). A ground session uses MaixPy's own
# launcher instead of this app.
RADIO_OFF = (["ip", "link", "set", "wlan0", "down"],)


class FrameClock:
    """Frame intervals: the stall rule and the 95th percentile rule."""

    def __init__(self, stall_ms: float, window_s: float, p95_limit_ms: float):
        self.stall_ms, self.window_s = stall_ms, window_s
        self.p95_limit_ms = p95_limit_ms
        self._prev: float | None = None
        self._hist: deque = deque()
        self.interval_ms = 0.0

    def tick(self, t: float) -> tuple[bool, float]:
        """(stalled, p95 ms) for a frame exposed at t (seconds)."""
        stalled = False
        if self._prev is not None:
            self.interval_ms = (t - self._prev) * 1000.0
            stalled = self.interval_ms > self.stall_ms
            self._hist.append((t, self.interval_ms))
        self._prev = t
        while self._hist and t - self._hist[0][0] > self.window_s:
            self._hist.popleft()
        if len(self._hist) < 5:
            return stalled, 0.0
        vals = sorted(v for _, v in self._hist)
        return stalled, vals[min(len(vals) - 1, int(0.95 * len(vals)))]


def _yaw_rate_dps(history, t: float, span: float = 0.2) -> float:
    if history is None or len(history) < 2:
        return 0.0
    a, b = history.at(t - span), history.at(t)
    if a is None or b is None:
        return 0.0
    return abs(b[2] - a[2]) / span


class OnboardApp:
    def __init__(self, cfg, dev, *, camera, detector, faces, pose, link,
                 recorder=None, gallery=None, body_reid=None,
                 clock=time.monotonic):
        self.cfg, self.dev = cfg, dev
        self.camera, self.detector = camera, detector
        self.faces, self.pose, self.link = faces, pose, link
        self.recorder = recorder
        self.clock = clock
        # Only people with a consent line in force, and only the vectors the
        # device's own model made (review items 35 and 49).
        self.gallery = gallery if gallery is not None else Gallery(
            dev.gallery, require_consent=True, match_domains=("maixcam",))
        if gallery is None:
            self.gallery.load_all()
        # No follow without an explicit, enrolled target (IDML-06).
        if not dev.target or dev.target not in self.gallery:
            raise SystemExit(f"device.target {dev.target!r} is not enrolled "
                             f"in {dev.gallery}: run maixcam/enroll.py first")
        self.validated = bool(dev.faces.thresholds_validated)
        self.unvalidated_bench = (not self.validated) and dev.allow_unvalidated
        qcfg = FaceQualityConfig(min_px=float(cfg.face.min_face_px))
        self.lock = TargetLock(cfg.lock, cfg.face, cfg.body, self.gallery,
                               dev.target, reid=body_reid, quality_cfg=qcfg)
        self.tracker = ByteTracker(cfg.tracker)
        ident = self.gallery.identities[dev.target]
        self.controller = FollowController(cfg.control, cfg.camera,
                                           subject_height_m=ident.height_m,
                                           clock=clock)
        self.controller.attach_link(link)
        self.tof_geometry = TofGeometry(dev.tof)
        self.gestures = GestureFilter(dev.gestures)
        self.pose_every = 1.0 / max(dev.camera.face_hz, 0.1)
        self._pose_t: float | None = None
        self.frames = FrameClock(dev.stall.frame_stall_ms,
                                 dev.stall.p95_window_s,
                                 dev.stall.p95_limit_ms)
        self._prev_exposure: float | None = None
        self.colour = self.gallery.colour_of(dev.target)
        self.last_row: dict = {}

    # ----------------------------------------------------------- helpers --
    def _tracks(self, measured) -> list:
        for tr in measured:
            tr.predicted = False
        limit_s = int(getattr(self.cfg.lock, "coast_frames", 20)) / 30.0
        return list(self.tracker.with_predicted(limit_s))

    def _candidate(self, measured, on_ground: bool):
        """The one person whose face may be read this frame, or None."""
        by_id = {t.track_id: t for t in measured}
        if self.lock.target_id in by_id:
            return by_id[self.lock.target_id]
        if self.lock.pending_id in by_id:
            return by_id[self.lock.pending_id]
        if on_ground and len(measured) == 1:
            return measured[0]
        return None

    # -------------------------------------------------------------- step --
    def step(self) -> dict:
        t0 = time.perf_counter()
        frame = self.camera.read()
        exposure = frame.exposure_s
        self.link.poll()
        on_ground = self.link.on_ground()
        armed_fc = self.link.fc_armed()
        self.lock.set_context(on_ground=on_ground, armed=armed_fc)
        if self.link.resting():
            self.gestures.clear_requests()
        stalled, p95 = self.frames.tick(exposure)
        t_cam = time.perf_counter()

        detections = self.detector(frame)
        measured = self.tracker.update(detections, now=exposure)
        tracks = self._tracks(measured)
        t_det = time.perf_counter()

        # --- face of the target (or the binding candidate) only, 5 Hz -------
        cand = self._candidate(measured, on_ground)
        face_by_track, face_note, read = {}, "", False
        hist = getattr(self.link, "attitude_history", None)
        if cand is not None:
            yaw_rate = _yaw_rate_dps(hist, exposure)
            if yaw_rate > self.dev.faces.max_yaw_rate_dps:
                face_note = f"turning {yaw_rate:.0f} deg/s"
            else:
                crop = self.camera.face_crop(cand.xyxy, exposure)
                if crop is not None:
                    read = True
                    face, face_note = self.faces.read(crop)
                    if face is not None and face.embedding is not None:
                        face_by_track[cand.track_id] = face
        for tr in tracks:
            tr.is_target = False
        lock = self.lock.update(frame.bgr, tracks, face_by_track, now=exposure,
                                faces_read=read)
        if lock.track is not None:
            lock.track.is_target = True
        t_lock = time.perf_counter()

        # --- gestures of the same person, 5 Hz ------------------------------
        shape = None
        g_box = lock.xyxy if lock.has_target else (
            lock.track.xyxy if lock.pending and lock.track is not None
            else None)
        if g_box is not None and (self._pose_t is None or
                                  exposure - self._pose_t >= self.pose_every):
            self._pose_t = exposure
            kps = match_pose(g_box, self.pose.read(frame))
            shape = self.gestures.update(kps, exposure)
            if lock.pending and on_ground and self.gestures.accept_ready:
                self.lock.accept(lock.track.track_id)

        # --- range cues: the follow law applies the rules in rangefuse --------
        att = hist.at(exposure) if hist is not None and len(hist) else None
        height = self.link.height_m()
        if not self.link.following():
            self.controller.seed_altitude(height)        # GS-07
        rear = self.link.rear_clear()

        # --- follow law ------------------------------------------------------
        arm_ok = (self.validated or self.unvalidated_bench) and not stalled
        dt = (exposure - self._prev_exposure) \
            if self._prev_exposure is not None \
            else 1.0 / max(self.dev.camera.fps, 1)
        self._prev_exposure = exposure
        cmd = self.controller.update(lock, frame.width, frame.height, dt,
                                     armed=arm_ok, t_frame=exposure,
                                     height_m=height, rear_clear=rear,
                                     tof_frame=getattr(self.link, "tof", None),
                                     tof_geometry=self.tof_geometry,
                                     tof_age_s=self.link.tof_age_s(exposure))
        flags = cmd.flags
        now = self.clock()
        age_ms = (now - exposure) * 1000.0
        if stalled or not arm_ok:
            flags &= ~(FLAG_ARMED | FLAG_LOCKED)
        if p95 > self.dev.stall.p95_limit_ms or age_ms > FRAME_AGE_MAX_MS:
            flags = (flags | FLAG_FAILSAFE) & ~FLAG_LOCKED
        cmd.flags = flags
        cmd = with_light(cmd, light_from_lock(lock), self.colour)
        out = OnboardCommand.from_command(cmd, exposure_ms=ms_of(exposure),
                                          frame=frame.index,
                                          hold=self.gestures.hold,
                                          land=self.gestures.land)
        out.t_ms = max(ms_of(now), out.exposure_ms)
        self.link.send(out)
        t_end = time.perf_counter()

        k = getattr(self.camera, "scale", 1.0)
        row = {
            "f": frame.index, "exp_ms": out.exposure_ms, "t_ms": out.t_ms,
            "lock": lock.state.value, "src": lock.source,
            "pending": bool(lock.pending), "amb": bool(lock.ambiguous),
            "box": ([round(float(v) * k, 1) for v in lock.xyxy]
                    if lock.has_target else None),
            "range": self.controller.range_est_m,
            "range_src": self.controller.range_source,
            "tof": self.controller.tof_note or self.controller.tof_zones,
            "crouch_onset": self.controller.crouch_onset,
            "upright": self.controller.posture_upright,
            "keepout": self.controller.keepout,
            "no_reverse": self.controller.reverse_inhibited,
            "cmd": [round(out.roll, 2), round(out.pitch, 2),
                    round(out.yaw_rate, 2), round(out.alt_sp, 3)],
            "flags": out.flags, "light": out.light,
            "mode": self.link.mode(), "h": height,
            "att": [round(v, 2) for v in att] if att is not None else None,
            "gesture": shape, "face": face_note,
            "stall": stalled, "p95_ms": round(p95, 1),
            "ms": {"cam": round((t_cam - t0) * 1e3, 1),
                   "det": round((t_det - t_cam) * 1e3, 1),
                   "lock": round((t_lock - t_det) * 1e3, 1),
                   "total": round((t_end - t0) * 1e3, 1)},
        }
        self.last_row = row
        if self.recorder is not None:
            self.recorder.frame(row)
        return row


def build(config_path: str):                             # pragma: no cover
    """The real app on the device, from the HAL."""
    from maixcam import hal
    from maixcam.camera import PortraitCamera
    from maixcam.models import FaceStage, PersonDetector, PoseStage
    from maixcam.recorder import Recorder
    from maixcam.settings import load_settings
    from maixcam.uart_link import UartLink

    cfg, dev = load_settings(config_path)
    camera = PortraitCamera(dev.camera)
    detector = PersonDetector(dev.models.detector, conf_th=cfg.detector.conf_thres,
                              iou_th=cfg.detector.nms_iou)
    faces = FaceStage(dev.models.face_detect, dev.models.face_feature,
                      FaceQualityConfig(min_px=float(cfg.face.min_face_px)))
    pose = PoseStage(dev.models.pose)
    link = UartLink(hal.open_uart(dev.uart.device, dev.uart.baud,
                                  dev.uart.pins))
    c = dev.camera
    recorder = Recorder(dev.record, encoder_factory=lambda path: hal.encoder(
        path, c.full_w, c.full_h, c.fps, dev.record.bitrate))
    app = OnboardApp(cfg, dev, camera=camera, detector=detector, faces=faces,
                     pose=pose, link=link, recorder=recorder)
    return app, hal


def main(argv=None) -> int:                              # pragma: no cover
    ap = argparse.ArgumentParser(description="PURSUIT-1 onboard vision")
    ap.add_argument("--config", required=True,
                    help="device profile (configs/maixcam_device.yaml)")
    args = ap.parse_args(argv)
    for cmd in RADIO_OFF:
        subprocess.run(cmd, check=False)
    app, hal = build(args.config)
    v = hal.versions()
    print(f"MaixPy {v.get('maixpy')}  system {v.get('os')}")
    if app.unvalidated_bench:
        print("BENCH ONLY: device face thresholds not validated "
              "(allow_unvalidated); props off")
    elif not app.validated:
        print("ARMED withheld: device face thresholds are placeholders, "
              "set by VIS-001 on the device")
    session = app.recorder.start({"target": app.dev.target,
                                  "rotate_deg": app.dev.camera.rotate_deg,
                                  "full_upright_w": app.dev.camera.full_h,
                                  "maixpy": v.get("maixpy"),
                                  "profile": args.config})
    if app.recorder.encoder is not None:
        # The encoder pulls the full channel itself, so the loop never
        # copies a 2560 x 1440 frame to record it.
        try:
            app.recorder.encoder.bind_camera(app.camera.main)
        except Exception as exc:
            app.recorder.encoder = None
            app.recorder.why_no_video = f"encoder bind failed: {exc}"
    print(f"session {session}: video "
          f"{'on' if app.recorder.encoder else 'off (' + app.recorder.why_no_video + ')'}")
    dog = hal.watchdog(app.dev.watchdog_ms)
    try:
        while True:
            app.step()
            dog.feed()
    finally:
        app.recorder.close()


if __name__ == "__main__":                               # pragma: no cover
    raise SystemExit(main())
