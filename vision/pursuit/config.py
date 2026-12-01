"""Every tunable in one place.

The pipeline reads a single `Config`. Nothing else in the package holds a
magic number, so retuning the follow behaviour never means editing logic.
`Config.load()` overlays a YAML file on the defaults, which is how you keep a
"living room" profile and an "outdoors" profile without touching code.
"""
from __future__ import annotations

import dataclasses
import math
import os
import typing
from dataclasses import dataclass, field
from typing import Any, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _path(*parts: str) -> str:
    return os.path.join(ROOT, *parts)


def _default_detector() -> str:
    """YOLO11s if it has been exported (tools/export_yolo11s.sh), else YOLO11n."""
    s = _path("models", "yolo11s_480x640.onnx")
    return s if os.path.exists(s) else _path("models", "yolo11n.onnx")


@dataclass
class SourceConfig:
    """Where frames come from."""
    camera: int = 0             # cv2 device index
    width: int = 1280
    height: int = 720
    fps: int = 30
    flip: bool = True           # mirror the webcam so left/right read naturally
    # A laptop webcam is the *test* rig. On the drone the frames arrive over
    # WiFi, so `url` (an MJPEG/RTSP endpoint) takes priority when set.
    url: str = ""


@dataclass
class CameraConfig:
    """Lens geometry, needed to turn pixels into angles.

    Two ways to describe the lens (2026-11-18, review C1):

      profile   path to a camera profile YAML (pursuit.geometry.CameraModel):
                fisheye K/D, resolution, mounting tilt, and whether it was
                measured. REQUIRED for the aircraft: the BetaFPV C04 is a
                ~120+ degree fisheye mounted with ~15-20 degrees of uptilt, and
                neither fact fits in one number. Set it with
                `Config.camera_profile` (run.py --camera PATH), which mirrors
                into this field so the controller sees it. Make one with
                tools/calibrate_camera.py; configs/c04_uncalibrated.yaml is a
                nominal stand-in that refuses to pitch toward a target.

      hfov_deg  LEGACY desk-webcam path, used only when no profile is set: a
                distortion-free pinhole with this horizontal field of view and
                no tilt. 65 degrees is the old laptop webcam. Do not fly on
                it: on the C04 it puts the metric standoff at about 1.2 m
                instead of 3 m and pins the altitude loop near the floor.
    """
    hfov_deg: float = 65.0
    profile: Optional[str] = None

    def focal_px(self, frame_w: int) -> float:
        """Legacy pinhole focal length from hfov_deg (ignores `profile`)."""
        import math
        half = math.radians(self.hfov_deg) * 0.5
        return (frame_w * 0.5) / max(math.tan(half), 1e-6)


@dataclass
class DetectorConfig:
    """YOLO11s (fixed 480x640) when present, else YOLO11n; person class only.

    YOLO11s: COCO mAP 47.0 vs 39.5, 11.5 ms vs 6.7 ms on CoreML (M5, 2026-11-18).
    It is exported once by tools/export_yolo11s.sh (Ultralytics ships no ONNX
    for it); without that file the detector falls back to YOLO11n.
    """
    model: str = field(default_factory=lambda: _default_detector())
    # 640 is the trained size. 480 is ~40% faster and costs you distant
    # people; 320 is faster still and only sees subjects filling the frame.
    # Must be a multiple of 32.
    imgsz: int = 640
    # Deliberately low, and set from measurement rather than taste. On
    # simulated drone-camera frames (tools/degradation_sweep.py), people found
    # against a reference of 2:
    #
    #                       0.30  0.25  0.20  0.15  0.10
    #     underexposed        1     2     2     2     2
    #     blurred + sheared   0     0     0     1     1
    #
    # Motion blur and underexposure push YOLO's confidence down without
    # destroying the detection, so a threshold tuned on clean images throws
    # away frames that are still perfectly usable. 0.15 is the knee; below it
    # nothing further is recovered.
    #
    # Cheap for two structural reasons. ByteTrack only CREATES tracks above
    # `tracker.new_track_thresh` (0.60), so a weak detection can rescue an
    # existing track without spawning a spurious one. And anything that does
    # get through still has to satisfy the face/ReID identity layer before the
    # drone will follow it. No false positives were observed down to 0.10.
    conf_thres: float = 0.15
    nms_iou: float = 0.55
    max_det: int = 32
    # COCO class 0 is `person`. Nothing else on the drone's mind.
    class_id: int = 0


@dataclass
class FaceConfig:
    """SCRFD detection + ArcFace 512-d embedding (InsightFace buffalo_l)."""
    det_model: str = field(
        default_factory=lambda: _path("models", "buffalo_l", "det_10g.onnx"))
    rec_model: str = field(
        default_factory=lambda: _path("models", "buffalo_l", "w600k_r50.onnx"))
    det_size: int = 640
    det_thres: float = 0.5
    nms_iou: float = 0.4
    # Scan each track's head region instead of the whole frame. The person
    # detector has already found everyone worth looking at, and a face outside
    # every person box is a face on somebody the drone could not follow anyway.
    # Roughly a tenth of the cost of the full-frame pass.
    use_roi: bool = True
    roi_size: int = 192            # rounded down to a multiple of 32
    # Cosine similarity on L2-normalised ArcFace vectors. 0.28 is InsightFace's
    # own "same person" operating point at 1e-4 FAR; 0.36 is deliberately
    # stricter because locking onto the WRONG person is the expensive failure.
    match_thres: float = 0.36
    # Below ~28px a face embedding is noise. Skip it and let the body
    # descriptor carry the track instead of poisoning the gallery.
    min_face_px: int = 28
    # A readable face scoring below this is positive evidence that the lock is
    # on the WRONG person, and overrides a body match. Without it, an ID swap
    # between two people in similar clothing is sustained indefinitely by
    # colour alone. Sits in the empty gap between measured strangers (<=0.08)
    # and the worst same-person match (>=0.5 under blur, scale and low light),
    # so it never fires on a bad angle of the right person.
    veto_thres: float = 0.15
    # Face detection is the most expensive stage. While locked, the body
    # descriptor sustains identity between checks, so re-confirming every
    # `interval_locked` frames buys most of the frame rate back without
    # letting the appearance model drift unsupervised for long.
    interval_locked: int = 5


@dataclass
class BodyConfig:
    """Appearance descriptor used when the face is not visible.

    A drone loses the face constantly: the subject turns around, walks away,
    or the frame is simply too small. Face-only re-ID drops lock every few
    seconds. This is a cheap HSV colour-histogram descriptor over the torso,
    which is weak at telling strangers apart but strong at answering the only
    question that matters mid-flight: "is this the same body I saw last frame?"
    """
    bins_h: int = 12
    bins_s: int = 8
    bins_v: int = 4
    # Torso crop as a fraction of the person box: skip head and legs, both of
    # which change appearance fast as the subject moves.
    torso_top: float = 0.18
    torso_bottom: float = 0.62
    torso_inset: float = 0.15
    match_thres: float = 0.55
    # Running gallery of the locked target's appearance, updated only while the
    # face confirms identity, so it cannot drift onto a passer-by.
    ema_alpha: float = 0.12

    # --- learned re-ID (preferred when the model is present) ----------------
    # A 768-d embedding trained for person re-identification, instead of the
    # colour histogram above. It encodes build, clothing structure and texture
    # rather than average torso colour, which is what lets it tell apart two
    # people the histogram sees as identical. 1.1ms per crop on CoreML.
    # Falls back to the histogram automatically if the file is missing.
    use_reid: bool = True
    reid_model: str = field(
        default_factory=lambda: _path("models", "person_reid.onnx"))
    # Cosine similarity, a different scale from the histogram's Bhattacharyya
    # coefficient: hence a separate threshold rather than reusing the one
    # above, which would be a silently wrong operating point.
    reid_match_thres: float = 0.55
    reid_ema_alpha: float = 0.10


@dataclass
class TrackerConfig:
    """ByteTrack association thresholds."""
    high_thresh: float = 0.50      # first association pass
    low_thresh: float = 0.10       # second pass rescues occluded boxes
    new_track_thresh: float = 0.60
    match_thresh: float = 0.80     # 1 - IoU cost ceiling
    track_buffer: int = 45         # frames a lost track survives (~1.5s @30fps)
    min_box_area: float = 400.0

    # Re-acquisition of a coasting track, matched by proximity rather than
    # overlap. Distances are in multiples of the subject's height, so the same
    # numbers work whether they are two metres away or ten.
    reacquire_gate: float = 0.55        # radius immediately after going lost
    reacquire_gate_growth: float = 0.11  # extra radius per frame missing
    reacquire_gate_max: float = 2.2     # never search the whole frame
    reacquire_height_ratio: float = 1.6  # reject implausible size jumps


@dataclass
class LockConfig:
    """Hysteresis on the target lock.

    Without hysteresis the lock flips between two people standing near each
    other and the drone yaws back and forth. Acquiring is deliberately slower
    than holding.
    """
    lock_frames: int = 5           # consecutive confirmations to acquire
    unlock_frames: int = 45        # consecutive misses before giving up (~1.5s)
    coast_frames: int = 20         # keep flying on Kalman prediction this long

    # --- re-acquisition after a total loss -----------------------------
    # Without this, losing the lock means starting over: the appearance model
    # is discarded and only a face can acquire again, which needs the subject
    # within about three metres. So one walk behind a tree ends the follow
    # until you walk back to the drone.
    #
    # Instead the learned embedding is kept for a grace window and a strong
    # body match can recover the lock on its own. Deliberately much stricter
    # than the threshold used to *sustain* a lock: sustaining only has to
    # distinguish the target from the last frame, whereas re-acquiring has to
    # pick them out of everyone in view, with no face to confirm it.
    #
    # OFF by default (review 2026-11-21 item 9: AA-03, PCP-03, IDML-02). The
    # body model has no measured same-person or different-person
    # distribution behind 0.75, and with one person in view the margin test
    # is void, so a lone stranger in similar clothes could take the lock. A
    # total loss therefore ends in the vision failsafe hold and landing until
    # the body re-ID is evaluated on the device and this is switched on by a
    # profile with that evidence cited.
    reacquire_enabled: bool = False
    reacquire_seconds: float = 15.0
    reacquire_thres: float = 0.75   # cosine, vs 0.55 to sustain
    reacquire_frames: int = 8       # consecutive, vs 5 for a face acquire

    # --- body learning right after a face confirmation (PCP-03 fix 2) --------
    # For this long after the target's OWN face confirmed, on the same
    # unbroken track with nobody overlapping or near, a body descriptor is
    # admitted to the bank as face-anchored even without a face read, so the
    # bank learns the subject turning and stepping back. Ships together with
    # the edge rule below: no prototype is taken from a box that touches the
    # top or bottom of the frame (a clipped view), else at bind range the
    # bank would hold only clipped front views (review checker, PCP-03).
    anchor_window_s: float = 3.0
    proto_edge_px: float = 4.0

    # --- veto latch (IDML-12) -----------------------------------------------
    # A readable face that is clearly not the target vetoes the track; the
    # veto stays on that track id until a face confirms the target on it
    # again or the lock is released, so the aircraft never steers at it.
    veto_latch: bool = True

    # --- acquisition guards (IDML-03) ---------------------------------------
    # acquire_needs_accept: after the face streak the lock waits in PENDING
    #   (not commanding) until accept() is called within accept_timeout_s;
    #   on the laptop the operator's key, on the aircraft the candidate's own
    #   both-hands-up gesture on the ground (maixcam/gestures.py).
    # acquire_on_ground_only: new acquisitions and face transfers only while
    #   the caller says the aircraft is on the ground and disarmed
    #   (TargetLock.set_context). In the air a loss is held, then landed.
    # transfer_while_armed: False refuses identity transfers while armed.
    # acquire_single_person: refuse to acquire with more than one measured
    #   person in view (the ground binding).
    acquire_needs_accept: bool = False
    accept_timeout_s: float = 5.0
    acquire_on_ground_only: bool = False
    transfer_while_armed: bool = True
    acquire_single_person: bool = False


@dataclass
class ControlConfig:
    """Target angles and range -> flight setpoints.

    Reworked to work in ANGLES and METRES, 2026-11-18
    after a review of the control loops. The old loops worked on pixel offsets normalised by
    the frame size, so their gains silently changed meaning with the lens: the
    same 0.5 "unit" of yaw error was 18 degrees on the 65 degree webcam and
    about 35 on the C04. Every gain below is in physical units, so it means
    the same thing on any camera. Old key names (yaw_kp, pitch_kp, alt_kp,
    coast_decay ...) were renamed rather than reused, so a stale YAML profile
    fails loudly in Config.load instead of being read in the wrong units.

    No integrator on any axis: a drone chasing a moving person has a
    permanently non-zero error, and an I term would wind up and overshoot
    every time the subject stops.
    """
    # --- yaw: bearing of the target from the heading -------------------------
    # ~ the old 95 per half-width on the 65 degree webcam (36 deg half-FOV).
    yaw_kp_dps_per_deg: float = 2.6   # deg/s of yaw rate per deg of bearing
    yaw_kd_dps_per_dps: float = 0.25  # deg/s per deg/s of bearing rate
    yaw_max: float = 46.0          # deg/s = the companion's clamp (CompanionConfig::max_cmd_yaw_dps); a larger
                                   # laptop limit lets its slew state run ahead and the aircraft overshoots
    yaw_deadband_deg: float = 1.5  # stops centre jitter

    # --- pitch: hold standoff RANGE in metres --------------------------------
    # Range comes from the ANGULAR height of the box (head and feet elevation
    # tangents, through the lens model) and a person height: the enrolled
    # subject's, or `person_height_prior_m`. The law is linear in metres, so
    # the command per metre of range error is the same at 2 m and at 8 m
    # (the old law on box-height fraction had a gain falling with
    # range squared and was tuned only at the standoff).
    #
    # D comes from the range RATE of the target filter (box height converted
    # to metres, then filtered), never from a frame difference of the
    # deadbanded error. Gains are kp 22, kd ~19.5 in the old per-unit-height
    # terms at a 3 m standoff. tests/test_range_loop_margin.py proves the
    # phase margin on a linear model (g*tan(theta), drag 0.2-0.5 /s, angle
    # lag 0.1 s, delay 80/150 ms): >= 35 deg at 80 ms, >= 25 deg at 150 ms,
    # including this filter and 30 Hz sampling. The old 34/4.5 had 4-16 deg.
    range_kp_deg_per_m: float = 7.3
    range_kd_deg_per_mps: float = 6.5
    range_deadband_m: float = 0.10     # on the P term only
    range_rate_max_mps: float = 4.0    # bound the D input on a fresh track
    pitch_max: float = 12.0        # deg = the companion's clamp (CompanionConfig::max_cmd_angle_deg)
    # Used when the subject's height is unknown. With a camera PROFILE loaded
    # the standoff is then still metric (from this prior); on the legacy
    # pinhole path the old box-height fraction below sets the standoff.
    person_height_prior_m: float = 1.70
    # Legacy (no camera profile, no enrolled height): standoff is where the
    # box would fill this fraction of the frame height.
    target_height_frac: float = 0.45

    # --- altitude: vertical offset trims the ToF hold setpoint ---------------
    # Vertical error is the target's elevation relative to the HORIZON (not to
    # the optical axis: the C04 looks ~18 degrees up, and centring the subject
    # in its image pinned the aircraft near the floor), converted to metres at
    # the estimated range: dh = range * (tan(elev) - tan(aim_elev)).
    alt_kp_per_s: float = 0.8      # m/s of setpoint rate per metre of offset
    alt_max_rate: float = 0.5      # m/s
    alt_min: float = 0.40          # m - below this the ToF and prop wash argue
    # m. Roughly 30 ft, which needs the BMP390 fitted: the VL53L1X stops
    # existing past 3.5 m and the firmware fuses the two into one height.
    #
    # This number is a REQUEST, not a limit. The aircraft clamps it against
    # what its own fitted sensors can measure (ALT_CEILING_* in the firmware's
    # config.h), because only the aircraft knows whether a barometer is
    # actually soldered to it.
    alt_max: float = 9.00
    # m. The companion's own cap (CompanionConfig::alt_ceiling_m, 1.0 m until
    # range validity against true height has been logged over the real
    # floor). alt_sp never goes above min(alt_max, alt_ceiling_m): a setpoint
    # the aircraft will not fly only winds up, and then takes seconds to
    # unwind when the subject crouches. Raise it with the firmware's, never
    # alone.
    alt_ceiling_m: float = 1.00
    alt_deadband_m: float = 0.10
    alt_default: float = 0.80      # m, where it sits when it first locks (<= alt_ceiling_m)
    # Elevation (deg, + up) at which the middle of the subject's body should
    # sit, from the horizon. +7.0 (review item 20, EC-06) puts the zero of
    # the altitude law at about 0.51 m at 3 m and 0.63 m at 2 m (calc, for a
    # body centre 0.85 m up), under the 1.0 m ceiling, instead of pinning the
    # follow at the ceiling as the lens-derived value did. None derives it
    # from `aim_y_bias` on the lens's optical scale (the old desk behaviour).
    aim_elev_deg: Optional[float] = 7.0

    roll_max: float = 10.0         # deg (unused by default; kept for strafing)

    # A person box that runs off the top or bottom of the frame has a biased
    # centroid and reads short. While clipped, altitude holds and the range
    # loop may only back off.
    edge_margin_px: float = 4.0
    # Fraction of the frame height at the bottom where the aircraft's own
    # guards, props or feet are in view (PCP-06), from the CAD ray cast or a
    # props-off frame. A box whose bottom edge meets it is clipped as at the
    # frame edge. 0 = no mask.
    mask_bottom_frac: float = 0.0

    # --- keep-out and posture (review item 16: AA-02) ------------------------
    # The companion enforces the same rules on measured range; these mirror
    # them so the vision side never asks for what the shield will refuse.
    # No forward pitch while the range used (ToF under the box, else the
    # lower of box range and ground-plane range) is under keepout_m.
    keepout_m: float = 1.5
    # Under backoff_m, at least backoff_pitch_deg of nose-up, but only when
    # the rear is known clear (rear_clear from telemetry); else no reverse.
    backoff_m: float = 1.2
    backoff_pitch_deg: float = -3.0
    # Box range more than posture_ratio x a metric reference (ToF or ground
    # plane) means the person is not upright (crouch, sit, fall): no forward
    # pitch and the altitude held.
    posture_ratio: float = 1.3
    # The camera's check on the front ToF. A 4 x 4 zone (11.25 deg) is wider
    # than a person at 3 m (8.4 deg), so a valid zone under the box is often
    # the wall behind them. A zone further than this from the box range,
    # either way, is not offered to the range fusion (0.35 m: 60 and 200 seed
    # sets in docs/record/notes/track_toolbox.md section 6, sim).
    tof_gate_margin_m: float = 0.35
    # Crouch onset. The box shrinks before box range reaches posture_ratio x
    # the ground-plane range, and that shrinking reads as the person walking
    # away. When the box range rises faster than a person walks, forward
    # pitch is held at zero until the feet confirm the move: the ground range
    # has risen by feet_confirm of the box range's rise (rangefuse.FeetCheck).
    # The hold starts about 0.24 s into a crouch (sim); a forward command can
    # go out before that. Settings: docs/record/notes/track_toolbox.md.
    feet_check_enabled: bool = True
    feet_window_frames: int = 6            # the rise is measured over this
    feet_trigger_mps: float = 1.60         # faster than a person walks
    feet_confirm: float = 0.35
    feet_min_hold_s: float = 0.10
    feet_max_hold_s: float = 0.60
    feet_baseline_s: float = 3.0           # time constant, box over ground
    feet_freeze_ratio: float = 1.15        # baseline frozen above this
    # Ground-plane range r = camera height / tan(depression of the box
    # bottom), from the telemetry height plus this offset of the camera above
    # the height sensor (cad/frame_b; est until measured).
    use_ground_range: bool = True
    camera_height_offset_m: float = 0.0

    # --- no blind reverse (review item 17: CB-02, AA-08) ---------------------
    # Never command nose-up (backing away) unless the rear is known clear,
    # except within reverse_brake_s of the last nose-down command (braking).
    # With no rear sensor the aircraft never backs away (decisions of
    # 22 Nov 2026).
    no_blind_reverse: bool = True
    reverse_brake_s: float = 1.0

    # --- target change (review item 48: GS-13) -------------------------------
    # Reset the target filter when the target's track id changes or a
    # measurement is more than this many sigma from the prediction.
    reset_on_track_change: bool = True
    innovation_gate_sigma: float = 4.0

    # --- shaping ------------------------------------------------------------
    slew_deg_per_s: float = 110.0
    slew_alt_per_s: float = 0.6
    # While COASTING on a prediction, fade the command out with this time
    # constant (seconds: it was 0.85 per FRAME, which meant a
    # different fade at every frame rate). 0.2 s ~ the old 0.85/frame at 30 Hz.
    coast_decay_tau_s: float = 0.20
    # Where the target's centroid should sit, as a fraction of half-height
    # below the frame centre, on the legacy path. See aim_elev_deg.
    aim_y_bias: float = 0.12

    # --- standoff in metres -------------------------------------------------
    standoff_m: float = 3.0
    use_metric_standoff: bool = True

    # --- identity re-verification ----------------------------------------
    # Laptop path (C04 analog camera): faces are readable only inside about
    # 1.4 to 1.6 m, so a lock held at the standoff is sustained by the BODY
    # model alone and the policy in facequality.py turns this off by itself
    # (width-based readable range under its 1.5 m floor). The onboard GC4653
    # reads faces from full-resolution crops at the standoff, and its device
    # profile sets this false. After
    # `reverify_after_s` of body-only confirmations, close to
    # `reverify_standoff_m`, hold until a face confirm resets the clock, and
    # if no face appears within `reverify_give_up_s`, back off anyway.
    reverify_enabled: bool = True
    reverify_after_s: float = 12.0
    reverify_standoff_m: float = 2.0
    reverify_give_up_s: float = 8.0

    # --- target filter and lead --------------------------------------------
    # A constant-velocity Kalman filter on (bearing, elevation, range) in the
    # WORLD frame (bearing derotated with telemetry yaw), with every constant
    # in seconds. See pursuit/target_kf.py.
    use_target_kf: bool = True
    kf_angle_std_px: float = 6.0       # detector jitter, converted per lens
    # 45, not 30: fewer lock losses where two people cross (22 to 3 of 600
    # walks, sim), with the yaw loop at 101 deg and 8.0 dB at the command and
    # 86 deg and 10.5 dB at the aircraft (calc, sim/track_toolbox/yaw_margin.py).
    kf_angle_accel_dps2: float = 45.0  # ~3 m/s^2 lateral at 3-4 m
    kf_range_rel_std: float = 0.03     # 3 % box-height jitter
    # 7.0, not 12 (review item 73, EC-07): 12 made the range-rate D term the
    # main pitch noise; 7.0 passes the 35 deg at 80 ms margin test on every
    # drag case (tests/test_range_loop_margin.py; 6.0 fails it).
    kf_range_accel_mps2: float = 7.0

    # Prediction horizon WITHOUT a frame timestamp (legacy callers): aim this
    # far ahead. Replaced by the measured RTT/2 once the link reports one.
    lead_time_s: float = 0.15
    # Bound on how far the aim may be thrown, as a pixel-equivalent at the
    # lens's focal length (the filter velocity is noisy on a fresh track).
    lead_max_px: float = 220.0

    # --- delay compensation, used when update() gets t_frame ----------------
    # Capture time is stamped when the laptop receives the frame; analog
    # video plus the USB grabber add this much before that. The ONLY place
    # the video latency is applied: the capture thread stamps the grab time
    # and the controller subtracts this once (run.py --latency sets it).
    video_latency_s: float = 0.035
    # From the command reaching the flight controller to the aircraft
    # responding (Betaflight angle-mode lag ~0.1 s).
    fc_response_s: float = 0.10
    # One-way link latency until the link has measured one.
    one_way_default_s: float = 0.010
    # Telemetry history older than this (link down) is not trusted.
    telemetry_max_age_s: float = 0.30



@dataclass
class LinkConfig:
    """UDP to the drone, telemetry back."""
    host: str = "192.168.4.1"      # ESP32 SoftAP default
    port: int = 14550
    telem_port: int = 14551
    send_hz: float = 30.0
    # If the drone hears nothing for this long it must hover then land. The
    # laptop-side mirror of the same number drives the HUD's link warning.
    timeout_ms: int = 400
    enabled: bool = True
    # No per-command copies. Copies sent back to back leave within
    # microseconds of each other and fall inside the same WiFi loss burst,
    # so they bought nothing; the CommandPump's 30 Hz keepalive is what
    # spreads packets out in time (12 packets inside one 400 ms timeout).


@dataclass
class Config:
    source: SourceConfig = field(default_factory=SourceConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    detector: DetectorConfig = field(default_factory=DetectorConfig)
    face: FaceConfig = field(default_factory=FaceConfig)
    body: BodyConfig = field(default_factory=BodyConfig)
    tracker: TrackerConfig = field(default_factory=TrackerConfig)
    lock: LockConfig = field(default_factory=LockConfig)
    control: ControlConfig = field(default_factory=ControlConfig)
    link: LinkConfig = field(default_factory=LinkConfig)

    gallery: str = field(default_factory=lambda: _path("targets"))
    # A tuning profile marked `bench_only: true` may not transmit to a
    # non-loopback host (review item 85, GS-08).
    bench_only: bool = False
    providers: tuple[str, ...] = ("CoreMLExecutionProvider",
                                  "CPUExecutionProvider")
    # Camera profile YAML (pursuit.geometry.CameraModel), set by run.py
    # --camera. Mirrored into `camera.profile` on every assignment, because
    # the controller is handed `cfg.camera`, not the whole Config.
    camera_profile: Optional[str] = None

    def __post_init__(self) -> None:
        self._mirror_profile()

    def __setattr__(self, name: str, value: Any) -> None:
        reassign = name in self.__dict__
        object.__setattr__(self, name, value)
        if name == "camera_profile":
            # Clearing only on a RE-assignment: the dataclass __init__ sets
            # the default None after `camera`, and must not wipe a
            # CameraConfig(profile=...) it was handed.
            self._mirror_profile(clear=reassign)
        elif name == "camera":
            self._mirror_profile()

    def _mirror_profile(self, clear: bool = False) -> None:
        cam = self.__dict__.get("camera")
        prof = self.__dict__.get("camera_profile")
        if cam is not None and (prof is not None or clear):
            cam.profile = prof

    # ---------------------------------------------------------------- load --
    @classmethod
    def load(cls, path: str | None = None) -> "Config":
        cfg = cls()
        if not path:
            return cfg
        try:
            import yaml   # optional: only needed for --config profiles
        except ImportError:
            raise SystemExit(
                "--config needs PyYAML, which is not installed.\n"
                "  .venv/bin/python -m pip install PyYAML") from None
        if not os.path.exists(path):
            raise SystemExit(f"config not found: {path}")
        with open(path) as fh:
            raw = yaml.safe_load(fh) or {}
        cfg.apply(raw, where=path)
        return cfg

    def apply(self, raw: dict, where: str = "profile") -> "Config":
        """Overlay a parsed profile: every value coerced to its field's type
        and checked against SAFE_BOUNDS (review item 85, GS-08). All or
        nothing: a profile that fails a check leaves this Config unchanged."""
        import copy
        trial = copy.deepcopy(self)
        trial._apply_unchecked(raw, where)
        check_bounds(trial, where)
        for f in dataclasses.fields(self):
            object.__setattr__(self, f.name, getattr(trial, f.name))
        return self

    def _apply_unchecked(self, raw: dict, where: str) -> None:
        for section, values in (raw or {}).items():
            if not hasattr(self, section):
                raise KeyError(f"{where}: unknown config section '{section}'")
            target = getattr(self, section)
            if not dataclasses.is_dataclass(target):
                setattr(self, section, _coerce_top(self, section, values,
                                                   where))
                continue
            types = _field_types(type(target))
            for key, value in (values or {}).items():
                if key not in types:
                    raise KeyError(f"{where}: unknown key '{section}.{key}'")
                setattr(target, key,
                        _coerce(value, types[key], f"{where}: {section}.{key}"))

    def non_defaults(self) -> list[str]:
        """`section.key = value` for every value that differs from a fresh
        Config(), for printing at start."""
        base, out = Config(), []
        for f in dataclasses.fields(self):
            mine, ref = getattr(self, f.name), getattr(base, f.name)
            if dataclasses.is_dataclass(mine):
                for g in dataclasses.fields(mine):
                    a, b = getattr(mine, g.name), getattr(ref, g.name)
                    if a != b:
                        out.append(f"{f.name}.{g.name} = {a!r}")
            elif mine != ref:
                out.append(f"{f.name} = {mine!r}")
        return out

    def as_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


# ------------------------------------------------------------- coercion --
# Review item 85 (GS-08): a profile with standoff_m 0.8 flew 0.8 m from a
# person, and a quoted number loaded as a string and raised in the air.

def _field_types(cls) -> dict:
    hints = typing.get_type_hints(cls)
    return {f.name: hints.get(f.name, Any) for f in dataclasses.fields(cls)}


def _coerce(value, kind, where: str):
    origin = typing.get_origin(kind)
    args = [a for a in typing.get_args(kind) if a is not type(None)]
    if origin is typing.Union or (origin is not None and
                                  type(None) in typing.get_args(kind)):
        if value is None:
            return None
        kind = args[0] if len(args) == 1 else Any
        origin = typing.get_origin(kind)
    if kind is Any or value is None and kind is Any:
        return value
    try:
        if kind is bool:
            if isinstance(value, bool):
                return value
            if isinstance(value, str) and value.lower() in ("true", "false"):
                return value.lower() == "true"
            raise ValueError
        if kind is int:
            if isinstance(value, bool):
                raise ValueError
            f = float(value)
            if not math.isfinite(f) or f != int(f):
                raise ValueError
            return int(f)
        if kind is float:
            if isinstance(value, bool):
                raise ValueError
            f = float(value)
            if not math.isfinite(f):
                raise ValueError
            return f
        if kind is str:
            return str(value)
        if origin is tuple:
            return tuple(value)
    except (TypeError, ValueError):
        raise ValueError(f"{where}: {value!r} is not a valid "
                         f"{getattr(kind, '__name__', kind)}") from None
    return value


def _coerce_top(cfg, name: str, value, where: str):
    types = _field_types(type(cfg))
    return _coerce(value, types.get(name, Any), f"{where}: {name}")


# (section, key): (lowest, highest); None = unbounded on that side. The
# standoff floor is the companion's 1.5 m keep-out (FRONTIER section 2.5).
SAFE_BOUNDS = {
    ("control", "standoff_m"): (1.5, None),
    ("control", "reverify_standoff_m"): (1.5, None),
    ("control", "keepout_m"): (1.5, None),
    ("control", "yaw_max"): (0.0, 46.0),
    ("control", "pitch_max"): (0.0, 12.0),
    ("control", "alt_ceiling_m"): (0.0, 1.0),
    ("control", "video_latency_s"): (0.0, 0.3),
    ("control", "mask_bottom_frac"): (0.0, 0.5),
    ("control", "posture_ratio"): (1.05, 2.0),
    ("control", "tof_gate_margin_m"): (0.05, 1.0),
    ("control", "feet_trigger_mps"): (0.2, 3.0),
    ("control", "feet_confirm"): (0.1, 1.0),
    ("control", "feet_max_hold_s"): (0.1, 2.0),
    ("link", "send_hz"): (20.0, 100.0),
    ("lock", "accept_timeout_s"): (0.5, 30.0),
}


def check_bounds(cfg: "Config", where: str = "config") -> None:
    for (section, key), (lo, hi) in SAFE_BOUNDS.items():
        value = getattr(getattr(cfg, section), key)
        if value is None:
            continue
        if (lo is not None and value < lo) or (hi is not None and value > hi):
            raise ValueError(f"{where}: {section}.{key} = {value!r} is outside "
                             f"the safe range [{lo}, {hi}]")
