"""One frame in, one set of flight setpoints out.

    frame ─► detect people ─► track ─► read faces ─► lock ─► control ─► Command

The face stage is the expensive one and it runs on a cadence rather than every
frame: while the lock is held the appearance model sustains identity, so faces
only need re-checking every few frames. While searching or coasting it runs
flat out, because those are exactly the moments identity is in doubt.

Every stage is timed separately. On a follow-me system the interesting number
is never the average frame rate: it is which stage ate the budget when the
frame rate dropped, and whether the control loop still got its packet out.

2026-11-18, review fixes:
  * every frame passes a health gate first (frontend.FrameHealth). A frozen,
      blue, black or snow frame is treated as MISSING: no detection, no
      tracker step, no fresh command. After `video_fail_s` (150 ms) of them
      the result carries a FAILSAFE hold and `result.video` says why.
  * `process()` takes `t_frame`, the monotonic capture time, uses it for dt
      and hands it to the controller when the controller accepts it.
  * lost-but-recent tracks are passed to the lock as well, each marked
      `predicted=True` (measured tracks carry `predicted=False`), so one
      missed detection is a coast on the prediction rather than a hole.
  * the detector uses a fixed-shape 480x640 graph on CoreML.
  * the lock's re-verify decision (how close to come to read a face, or
      not at all) is applied to the control config every frame, and a
      ReverifyGovernor stops the close-in / give-up / close-in cycle when
      faces stay unreadable.
  Track identity labels are set only from faces that pass the quality gate.
"""
from __future__ import annotations

import inspect
import time

import numpy as np

from .body import describe as describe_body
from .bytetrack import ByteTracker
from .config import Config
from .control import FollowController
from .detect import PersonDetector
from .face import FaceAnalyzer, assign_faces_to_people
from .facequality import (FaceQualityConfig, ReverifyGovernor,
                          apply_reverify_policy, quality_of)
from .frontend import (DetectorPreproc, FrameHealth, FrontEndConfig,
                       VideoStatus, VideoWatchdog)
from .gallery import Gallery
from .status_light import (DEFAULT_RGB, held_light, light_from_lock,
                           with_light)
from . import reid as reid_mod
from .lock import LockResult, LockState, TargetLock
from .protocol import (FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE, Command)


class Timings:
    __slots__ = ("capture", "detect", "track", "face", "lock", "control",
                 "total", "fps", "face_ran", "health", "prep")

    def __init__(self):
        self.health = self.prep = 0.0
        self.capture = self.detect = self.track = 0.0
        self.face = self.lock = self.control = self.total = 0.0
        self.fps = 0.0
        # Explicit, because `face > 0` is not the same question. The timer
        # brackets the whole stage, so a skipped frame still records a few
        # microseconds of overhead and would be miscounted as a face frame.
        self.face_ran = False

    def as_row(self) -> str:                              # pragma: no cover
        return (f"det {self.detect:5.1f}  face {self.face:5.1f}  "
                f"trk {self.track:4.1f}  ctl {self.control:4.1f}  "
                f"tot {self.total:5.1f}ms  {self.fps:4.1f}fps")


class FrameResult:
    """`fresh` is False when the frame was rejected by the health gate and the
    failsafe window has not elapsed yet: `command` is then the previous
    command repeated for display, and must NOT be submitted to the link (the
    frame counts as missing). `video` is the frontend.VideoStatus.
    `t_frame` is the capture time the result was computed from."""

    __slots__ = ("frame", "detections", "tracks", "faces", "lock", "command",
                 "timings", "frame_id", "video", "fresh", "t_frame", "control")

    def __init__(self, frame, detections, tracks, faces, lock, command,
                 timings, frame_id, video: VideoStatus | None = None,
                 fresh: bool = True, t_frame: float | None = None,
                 control: "ControlDiag | None" = None):
        self.control = control
        self.video = video if video is not None else \
            VideoStatus(True, "", 0.0, False)
        self.fresh = fresh
        self.t_frame = t_frame
        self.frame = frame
        self.detections = detections
        self.tracks = tracks
        self.faces = faces
        self.lock: LockResult = lock
        self.command: Command = command
        self.timings: Timings = timings
        self.frame_id = frame_id


    def with_video(self, video: VideoStatus,
                   fresh: bool | None = None) -> "FrameResult":
        """A copy with a different video status. Every slot is copied, so a
        field added later cannot be dropped by a hand-written rebuild."""
        out = FrameResult.__new__(FrameResult)
        for name in self.__slots__:
            setattr(out, name, getattr(self, name))
        out.video = video
        if fresh is not None:
            out.fresh = fresh
        return out


# A name shown on the HUD for a track lasts this long without a face
# confirming it again. Labels are display only (the lock has its own
# identity rules), but a stale one is how the HUD ends up naming the wrong
# person after two tracks swap.
IDENTITY_TTL_S = 10.0


def label_track(track, name: str | None, sim: float, thres: float,
                now: float) -> None:
    """Name `track` from a quality-gated face, or clear its name.

    A readable face that matches nobody (or matches below threshold) is
    evidence the old name no longer applies, so it clears the label rather
    than leaving it in place."""
    if name and sim >= thres:
        track.identity = name
        track.identity_score = float(sim)
        track.identity_t = now
    else:
        track.identity = None
        track.identity_score = 0.0
        track.identity_t = None


def expire_labels(tracks, now: float, ttl_s: float = IDENTITY_TTL_S) -> None:
    """Clear names that no face has confirmed for `ttl_s` seconds."""
    for tr in tracks:
        if getattr(tr, "identity", None) is None:
            continue
        t_set = getattr(tr, "identity_t", None)
        if t_set is None or now - t_set > ttl_s:
            tr.identity = None
            tr.identity_score = 0.0
            tr.identity_t = None


class ControlDiag:
    """What the controller decided about itself this frame, for the HUD."""

    __slots__ = ("follow_inhibited", "range_m", "horizon_s",
                 "heading_source", "reverifying", "reverify_reason")

    def __init__(self, ctl=None, reverify_reason: str = ""):
        self.follow_inhibited = getattr(ctl, "follow_inhibited", None)
        self.range_m = getattr(ctl, "range_m", None)
        self.horizon_s = float(getattr(ctl, "horizon_s", 0.0) or 0.0)
        self.heading_source = str(getattr(ctl, "heading_source", "none"))
        self.reverifying = bool(getattr(ctl, "reverifying", False))
        self.reverify_reason = reverify_reason


class Pipeline:
    def __init__(self, cfg: Config, target_name: str | None = None,
                 quiet: bool = False, frontend: FrontEndConfig | None = None):
        self.cfg = cfg
        self._init_state(frontend)

        def say(msg: str) -> None:
            if not quiet:
                print(msg)

        say("loading models...")
        t0 = time.perf_counter()
        self.detector = PersonDetector(cfg.detector, cfg.providers,
                                       fixed_hw=self.fe.detector_hw)
        h_in, w_in = self.detector.input_hw
        say(f"  detector  {self.detector.session.provider.replace('ExecutionProvider','')}"
            f"  {h_in}x{w_in}  {self.detector.note}".rstrip())

        self.faces = FaceAnalyzer(cfg.face, cfg.providers)
        say(f"  face      {self.faces.det.provider.replace('ExecutionProvider','')}"
            f"  SCRFD + ArcFace-512")

        # When it transmits, only people with a consent line in force are
        # loaded (review item 35, RP-03).
        self.gallery = Gallery(cfg.gallery, require_consent=bool(
            getattr(cfg.link, "enabled", False)))
        n = self.gallery.load_all()
        say(f"  gallery   {n} enrolled: {', '.join(self.gallery.names()) or '(none)'}")

        if target_name and target_name not in self.gallery:
            raise SystemExit(
                f"target '{target_name}' is not enrolled.\n"
                f"  enrolled: {', '.join(self.gallery.names()) or '(none)'}\n"
                f"  run:  python enroll.py --name {target_name}")
        # No follow without an explicit enrolled target (review item 19,
        # IDML-06): without one the lock would take whichever enrolled face
        # it read first and could swap between enrolled people.
        if getattr(cfg.link, "enabled", False) and not target_name:
            raise SystemExit("refusing to transmit with no --target: name "
                             "the one enrolled person to follow")

        self.reid = reid_mod.load(cfg.body, cfg.providers)
        if self.reid is not None:
            say(f"  reid      {self.reid.session.provider.replace('ExecutionProvider','')}"
                f"  {self.reid.dim}-d learned appearance")
        else:
            say("  reid      colour histogram (no learned model)")

        self.tracker = ByteTracker(cfg.tracker)
        self.lock = TargetLock(cfg.lock, cfg.face, cfg.body,
                               self.gallery, target_name, reid=self.reid)

        # A subject height turns the standoff into a real distance instead of
        # a box-height fraction. Recorded at enrolment; absent for anyone
        # enrolled before that existed, which the controller handles.
        height_m = None
        if target_name and target_name in self.gallery:
            height_m = self.gallery.identities[target_name].height_m
        self.controller = FollowController(cfg.control, cfg.camera,
                                           subject_height_m=height_m)
        self._bind_controller()
        if height_m:
            say(f"  standoff  {cfg.control.standoff_m:.1f}m "
                f"(subject {height_m:.2f}m)")
        say(f"  ready in {time.perf_counter()-t0:.1f}s\n")

    # ----------------------------------------------------------- assembly --
    def _init_state(self, frontend: FrontEndConfig | None) -> None:
        self.fe = frontend if frontend is not None else FrontEndConfig()
        self.frame_id = 0
        self._fps_ema = 0.0
        self._last_t: float | None = None
        self.health = FrameHealth(self.fe)
        self.watchdog = VideoWatchdog(self.fe.video_fail_s)
        self.preproc = DetectorPreproc(self.fe)
        self._last_result: FrameResult | None = None
        self.governor = ReverifyGovernor()
        self._reverify_base: bool | None = None
        self.reverify_reason = ""
        self._focal: tuple[tuple[int, int], float] | None = None

    def _bind_controller(self) -> None:
        # The controller grows a `t_frame` keyword on the control side of the
        # review (capture-time latency compensation). Pass it only when the
        # signature has it, so this module works against either version.
        try:
            params = inspect.signature(self.controller.update).parameters
            self._ctl_t_frame = ("t_frame" in params or any(
                p.kind is inspect.Parameter.VAR_KEYWORD
                for p in params.values()))
        except (TypeError, ValueError):                   # pragma: no cover
            self._ctl_t_frame = False
        # Same contract on the lock side: durations in seconds of the
        # caller's clock via `update(now=...)`.
        try:
            params = inspect.signature(self.lock.update).parameters
            self._lock_now = "now" in params
        except (TypeError, ValueError):                   # pragma: no cover
            self._lock_now = False
        try:
            params = inspect.signature(self.tracker.update).parameters
            self._trk_now = "now" in params
        except (TypeError, ValueError):                   # pragma: no cover
            self._trk_now = False

    @classmethod
    def from_parts(cls, cfg: Config, *, detector, faces, lock, controller,
                   tracker=None, frontend: FrontEndConfig | None = None
                   ) -> "Pipeline":
        """Assemble from ready-made stages, no model loading. For tests and
        offline tools that want to swap one stage for a stub."""
        self = cls.__new__(cls)
        self.cfg = cfg
        self._init_state(frontend)
        self.detector, self.faces, self.lock = detector, faces, lock
        self.controller = controller
        self.tracker = tracker if tracker is not None else ByteTracker(
            cfg.tracker)
        self.gallery = getattr(lock, "gallery", None)
        self.reid = None
        self._bind_controller()
        return self

    def _light_rgb(self, lock) -> tuple[int, int, int]:
        """The locked person's status-light colour from the gallery."""
        gallery = getattr(self, "gallery", None)
        name = getattr(lock, "target_name", None)
        if gallery is None or not hasattr(gallery, "colour_of"):
            return DEFAULT_RGB
        return gallery.colour_of(name)

    # ------------------------------------------------------------------ misc --
    def set_target(self, name: str | None) -> None:
        self.lock.set_target(name)
        self.controller.reset()

    def reset(self) -> None:
        self.tracker.reset()
        self.lock.reset()
        self.controller.reset()
        self.health.reset()
        self.watchdog.reset()

    def _lock_tracks(self, measured: list) -> list:
        """Measured tracks plus lost-but-recent ones, each marked.

        Before this only TRACKED tracks reached the lock, so a single missed
        detection removed the target from the lock's view and the frame became
        a non-commanding COASTING frame. The lock decides what a
        predicted track is worth; this only stops hiding it.
        """
        for tr in measured:
            tr.predicted = False
        limit_s = self.fe.predict_max_s
        if limit_s is None:
            limit_s = int(getattr(self.cfg.lock, "coast_frames", 20)) / 30.0
        if hasattr(self.tracker, "with_predicted"):
            # The tracker owns the age bookkeeping (seconds of frame time).
            return list(self.tracker.with_predicted(limit_s))
        limit = int(round(limit_s * 30.0))
        seen = {id(t) for t in measured}
        predicted = [t for t in getattr(self.tracker, "lost", [])
                     if id(t) not in seen and t.time_since_update <= limit]
        for tr in predicted:
            tr.predicted = True
        return list(measured) + predicted

    def _focal_px(self, w: int, h: int) -> float | None:
        if self._focal is not None and self._focal[0] == (w, h):
            return self._focal[1]
        cam = getattr(self.controller, "camera_model", None)
        try:
            f = float(cam.for_frame(w, h).fy)
        except Exception:
            try:
                f = float(self.cfg.camera.focal_px(w))
            except Exception:
                return None
        self._focal = ((w, h), f)
        return f

    def _update_reverify(self, lock: LockResult, w: int, h: int) -> None:
        """Re-verify hookup: the lock decides whether closing in to read a face can
        work (and how close); the governor stops repeated futile attempts.

        Runs after the controller each frame, so it shapes the NEXT frame's
        schedule. The configured `reverify_enabled` is a ceiling: policy and
        governor can only turn re-verify off, never on against the config.
        """
        ccfg = getattr(self.controller, "cfg", None)
        if ccfg is None or not hasattr(ccfg, "reverify_enabled"):
            return
        if self._reverify_base is None:
            self._reverify_base = bool(ccfg.reverify_enabled)
        enabled = self._reverify_base
        if hasattr(self.lock, "reverify_decision"):
            focal = self._focal_px(w, h)
            if focal:
                dec = self.lock.reverify_decision(
                    getattr(self.controller, "subject_height_m", None),
                    focal, float(ccfg.standoff_m))
                apply_reverify_policy(ccfg, dec)
                self.reverify_reason = dec.reason
                if not (dec.enabled and dec.standoff_m is None):
                    enabled = enabled and dec.enabled
        allowed = self.governor.update(
            bool(getattr(self.controller, "reverifying", False)),
            lock.source == "face")
        if not allowed:
            self.reverify_reason = (f"stopped after {self.governor.failed} "
                                    f"attempt(s) without a face")
        ccfg.reverify_enabled = bool(enabled and allowed)

    def _hold_command(self, armed: bool) -> Command:
        """Neutral attitude, hold the last altitude, FAILSAFE flagged."""
        last = self._last_result.command if self._last_result else None
        alt = last.alt_sp if last is not None else self.cfg.control.alt_default
        flags = FLAG_ALT_HOLD | FLAG_FAILSAFE | (FLAG_ARMED if armed else 0)
        seq = (last.seq + 1) & 0xFFFFFFFF if last is not None else 0
        hold = Command(seq=seq, t_ms=last.t_ms if last is not None else 0,
                       roll=0.0, pitch=0.0, yaw_rate=0.0, alt_sp=alt,
                       flags=flags)
        # A bad frame is not a lock: never LOCKED on a hold (status light).
        return with_light(hold, held_light(last.light if last is not None
                                           else 0))

    def _bad_frame(self, frame, status: VideoStatus, armed: bool,
                   t: Timings, now: float) -> FrameResult:
        """A frame the health gate rejected: it counts as missing.

        Nothing downstream advances (detector, tracker, lock, controller), so
        a frozen picture cannot keep producing the same box and command.
        Inside the window the last command is shown but not marked fresh;
        past it a FAILSAFE hold is issued as a fresh command.
        """
        prev = self._last_result
        lock = prev.lock if prev is not None else LockResult(
            LockState.SEARCHING)
        if status.failsafe or prev is None:
            command, fresh = self._hold_command(armed), status.failsafe
        else:
            command, fresh = prev.command, False
        t.fps = self._fps_ema
        diag = prev.control if prev is not None else None
        res = FrameResult(frame, [], [], [], lock, command, t, self.frame_id,
                          video=status, fresh=fresh, t_frame=now,
                          control=diag)
        if fresh:
            # Remember the hold, so the window keeps holding the same altitude.
            self._last_result = FrameResult(
                prev.frame if prev else frame, [], [], [], lock, command, t,
                self.frame_id, video=status, fresh=True, t_frame=now,
                control=diag)
        return res

    def _want_faces(self, now: float | None = None) -> bool:
        # With a real frame clock, let the lock schedule its own face checks
        # in seconds; without one keep the frame-count cadence so offline
        # runs stay deterministic.
        if now is not None and hasattr(self.lock, "want_faces"):
            return bool(self.lock.want_faces(now))
        state = self.lock.state
        if state is LockState.LOCKED:
            every = int(getattr(self.cfg.face, "interval_locked", 1))
            return self.frame_id % max(1, every) == 0
        return True          # SEARCHING / COASTING / LOST: identity in doubt

    # --------------------------------------------------------------- process --
    def process(self, frame: np.ndarray, armed: bool = False,
                attitude: tuple[float, float] | None = None,
                t_frame: float | None = None) -> FrameResult:
        """`attitude` is the drone's measured (roll, pitch) in degrees.

        Feed it from telemetry whenever the link is up. Without it the control
        loop couples: the camera is bolted to the airframe, so tilting to chase
        moves the whole image and the altitude axis reads that as real motion.

        `t_frame` is the monotonic time the frame was captured (the capture
        thread stamps it right after grab, minus the configured video latency).
        It sets dt and is passed to the controller. None means "now".
        """
        t = Timings()
        self.frame_id += 1
        frame_start = time.perf_counter()
        now = t_frame if t_frame is not None else time.monotonic()

        h, w = frame.shape[:2]

        # --- frame health gate -----------------------------------------
        status = VideoStatus(True, "", 0.0, False)
        if self.fe.health_gate:
            t0 = time.perf_counter()
            status = self.watchdog.update(self.health.check(frame), now)
            t.health = (time.perf_counter() - t0) * 1e3
            if not status.ok:
                t.total = (time.perf_counter() - frame_start) * 1e3
                return self._bad_frame(frame, status, armed, t, now)

        # --- detector-only preprocessing --------------------------------------
        det_frame = frame
        if self.preproc.active:
            t0 = time.perf_counter()
            det_frame = self.preproc(frame)
            t.prep = (time.perf_counter() - t0) * 1e3

        # --- people ----------------------------------------------------------
        t0 = time.perf_counter()
        detections = self.detector(det_frame)
        t.detect = (time.perf_counter() - t0) * 1e3

        # --- tracking --------------------------------------------------------
        t0 = time.perf_counter()
        clock = now if t_frame is not None else None
        if self._trk_now and clock is not None:
            measured = self.tracker.update(detections, now=clock)
        else:
            measured = self.tracker.update(detections)
        tracks = self._lock_tracks(measured)
        t.track = (time.perf_counter() - t0) * 1e3

        # --- faces -----------------------------------------------------------
        # On the RAW frame and only for measured tracks: a predicted box is
        # where someone was, and the face models' thresholds were measured on
        # unprocessed pixels.
        t0 = time.perf_counter()
        faces: list = []
        face_by_track: dict[int, object] = {}
        if measured and self._want_faces(clock):
            t.face_ran = True
            if self.cfg.face.use_roi:
                rois = [self.faces.head_roi(tr.xyxy, w, h) for tr in measured]
                faces = self.faces.detect_in_rois(frame, rois)
            else:
                faces = self.faces.detect(frame)
            if faces:
                # Faces are matched to *tracks*, not raw detections, so the
                # identity survives the frames where the detector misses and
                # the tracker is coasting on prediction.
                mapping = assign_faces_to_people(measured, faces)
                for ti, fi in mapping.items():
                    face = faces[fi]
                    if min(face.w, face.h) < self.cfg.face.min_face_px:
                        continue
                    self.faces.embed(frame, face)
                    face_by_track[measured[ti].track_id] = face
                    measured[ti].face_score = face.score
                    # Target or not, never who (review item 19: RP-02,
                    # IDML-06). Each face is compared 1:1 against the
                    # selected target only, so a bystander's face is never
                    # named against the gallery and a second enrolled
                    # person is not identified in a session where they are
                    # not the target; non-targets show as "#id". The
                    # embedding is used for this frame's comparison and is
                    # never labelled, logged or recorded. No target, no
                    # naming. Only a face that passes the lock's quality
                    # gate can name a track.
                    target = getattr(self.lock, "target_name", None)
                    if not target:
                        continue
                    q = quality_of(frame, face, getattr(
                        self.lock, "quality_cfg", None) or FaceQualityConfig())
                    if not q.ok:
                        continue
                    nm, sim = self.lock.gallery.best_match(face.embedding,
                                                           restrict=target)
                    label_track(measured[ti], nm, sim,
                                self.cfg.face.match_thres, now)
        expire_labels(measured, now)
        t.face = (time.perf_counter() - t0) * 1e3

        # --- identity --------------------------------------------------------
        t0 = time.perf_counter()
        for tr in tracks:
            tr.is_target = False
        if self._lock_now and clock is not None:
            lock = self.lock.update(frame, tracks, face_by_track, now=clock)
        else:
            lock = self.lock.update(frame, tracks, face_by_track)
        if lock.track is not None:
            lock.track.is_target = True
        t.lock = (time.perf_counter() - t0) * 1e3

        # --- control ---------------------------------------------------------
        # dt on the CAPTURE clock: the time between the pictures the errors
        # were measured in, not between two moments this loop got scheduled.
        dt = (now - self._last_t) if self._last_t is not None else \
            1.0 / max(self.cfg.source.fps, 1)
        self._last_t = now

        t0 = time.perf_counter()
        if self._ctl_t_frame:
            command = self.controller.update(lock, w, h, dt, armed=armed,
                                             attitude=attitude, t_frame=now)
        else:
            command = self.controller.update(lock, w, h, dt, armed=armed,
                                             attitude=attitude)
        command = with_light(command, light_from_lock(lock),
                             self._light_rgb(lock))
        self._update_reverify(lock, w, h)
        diag = ControlDiag(self.controller, self.reverify_reason)
        t.control = (time.perf_counter() - t0) * 1e3

        t.total = (time.perf_counter() - frame_start) * 1e3
        inst = 1.0 / dt if dt > 1e-6 else 0.0
        self._fps_ema = inst if self._fps_ema == 0.0 else \
            0.9 * self._fps_ema + 0.1 * inst
        t.fps = self._fps_ema

        result = FrameResult(frame, detections, tracks, faces, lock, command,
                             t, self.frame_id, video=status, fresh=True,
                             t_frame=now, control=diag)
        self._last_result = result
        return result
