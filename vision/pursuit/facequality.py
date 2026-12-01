"""Is this face READABLE? A gate in front of every face-based decision.

The drone's camera is a wide-lens analog FPV camera, so at the 3 m
standoff a face is about 14 to 17 px tall. ArcFace on a face that small, or
one that is motion-blurred, or seen at 60 degrees of yaw, returns a vector
that is closer to noise than to anyone. Two things go wrong with such a
vector: it can confirm (or transfer the lock to) a stranger, and it can veto
the real target. So the same gate guards confirm, transfer and veto; a face
that fails it is treated exactly like no face at all.

Four checks, all cheap (no network):
  size       min(w, h) of the SCRFD box, px
  score      SCRFD detection confidence
  sharpness  variance of the Laplacian of the face crop resized to a fixed
             size, divided by the crop's own intensity variance, so the
             number reflects blur rather than contrast or exposure
  pose       yaw and pitch estimated from the 5 SCRFD landmarks

Also here: the readable-range estimate and the re-verify policy built on it
(the controller's "close in to read a face" schedule must not cycle when no
safe distance makes the face readable).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import npimg

try:
    import cv2
except ImportError:                 # onboard image without OpenCV: npimg
    cv2 = None


@dataclass
class FaceQualityConfig:
    min_px: float = 28.0          # same floor as FaceConfig.min_face_px
    # SCRFD confidence for IDENTITY use, decoupled from FaceConfig.det_thres
    # (lowering that for the HUD must not let weaker faces move the lock).
    # Not higher: a clear 120 px face at 50 to 60 deg yaw scores 0.52 to 0.68
    # (tests/data/zidane.jpg), so score alone cannot sort readable from
    # unreadable; size, blur and pose do that.
    min_score: float = 0.50
    # Contrast-normalised Laplacian variance on a 48x48 resample (see
    # sharpness()). Measured 2026-11-18 on the real faces in tests/data, each
    # resampled to the 28 to 48 px a gate-sized face has: sharp faces read
    # 3.0 to 7.4; after a 1.0 px Gaussian blur 0.49 to 1.19; after 1.5 px
    # 0.22 to 0.72. 1.0 keeps a 3x margin under the sharp floor and rejects
    # most 1 px blur. Analog FPV video is soft, so if your own analog
    # enrolment frames read lower, lower this (it only gates, it never
    # changes a match threshold).
    min_sharpness: float = 1.0
    sharp_size: int = 48
    # Pose bounds are where 5-point alignment breaks down (an eye or a mouth
    # corner is hidden and SCRFD's landmark becomes a guess), not merely
    # "off-angle": ArcFace on a well-aligned 60 degree view still separates
    # people (test_e2e enrols one, measured yaw 60). Size and blur do most of
    # the work at standoff; tighten these if flight logs show profile faces
    # producing false matches.
    max_yaw_deg: float = 65.0
    max_pitch_deg: float = 40.0


@dataclass(frozen=True)
class FaceQuality:
    size_px: float
    score: float
    sharpness: float
    yaw_deg: float
    pitch_deg: float
    ok: bool
    reason: str = ""


# ArcFace template proportions (eyes, nose, mouth corners), used as the
# frontal reference for the pose estimate.
_NOSE_DEPTH = 0.60   # nose-tip offset from the eye plane, in inter-ocular units
_FRONTAL_NOSE_ROW = (71.7366 - 51.6) / (92.28 - 51.6)   # ~0.494
_PITCH_GAIN = 0.55


def landmark_pose(kps) -> tuple[float, float]:
    """(yaw_deg, pitch_deg) magnitudes from 5 landmarks.

    Yaw: the nose tip moves sideways off the eye midpoint by about
    depth*sin(yaw) while the eye spacing shrinks by cos(yaw), so the ratio is
    depth*tan(yaw). Pitch: the nose's vertical position between the eye line
    and the mouth line shifts away from its frontal value. Both are coarse
    (a few degrees) and only need to tell a usable face from a profile.
    """
    k = np.asarray(kps, dtype=np.float64).reshape(5, 2)
    le, re, nose, lm, rm = k
    eye_mid = (le + re) * 0.5
    iod = float(np.linalg.norm(re - le))
    if iod < 1e-6:
        return 90.0, 90.0
    # Work in the face's own frame, so a tilted (rolled) head is not read as
    # yaw or pitch.
    ex = (re - le) / iod
    ey = np.array([-ex[1], ex[0]])
    rel = nose - eye_mid
    yaw = math.degrees(math.atan(abs(float(rel @ ex)) / iod / _NOSE_DEPTH))
    mouth_mid = (lm + rm) * 0.5
    span = float((mouth_mid - eye_mid) @ ey)
    if abs(span) < 1e-6:
        return yaw, 90.0
    row = float(rel @ ey) / span
    pitch = math.degrees(math.atan(abs(row - _FRONTAL_NOSE_ROW) / _PITCH_GAIN))
    return yaw, pitch


def sharpness(gray: np.ndarray, size: int = 48) -> float:
    """Contrast-normalised Laplacian variance of a face crop."""
    if gray is None or gray.size == 0:
        return 0.0
    if cv2 is None:
        g = npimg.resize_area(npimg.bgr2gray(gray), size)
        var = float(g.var())
        if var < 1e-3:
            return 0.0
        return float(npimg.laplacian3(g).var()) / var
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(gray, (size, size), interpolation=cv2.INTER_AREA)
    g = g.astype(np.float32)
    var = float(g.var())
    if var < 1e-3:
        return 0.0
    lap = cv2.Laplacian(g, cv2.CV_32F, ksize=3)
    return float(lap.var()) / var


def assess(img: np.ndarray | None, face, cfg: FaceQualityConfig,
           offset=(0.0, 0.0)) -> FaceQuality:
    """Judge one face. `img` holds the face at `face.xyxy - offset`.

    Missing landmarks or pixels FAIL the gate (fail closed): this decides
    whether a face may move the lock.
    """
    x1, y1, x2, y2 = (float(v) for v in face.xyxy)
    size = min(x2 - x1, y2 - y1)
    score = float(getattr(face, "score", 0.0))
    kps = getattr(face, "kps", None)
    if kps is None:
        return FaceQuality(size, score, 0.0, 90.0, 90.0, False, "no landmarks")
    yaw, pitch = landmark_pose(kps)

    sharp = 0.0
    if img is not None:
        ox, oy = offset
        h, w = img.shape[:2]
        cx1, cy1 = max(0, int(x1 - ox)), max(0, int(y1 - oy))
        cx2, cy2 = min(w, int(round(x2 - ox))), min(h, int(round(y2 - oy)))
        if cx2 - cx1 >= 4 and cy2 - cy1 >= 4:
            sharp = sharpness(img[cy1:cy2, cx1:cx2], cfg.sharp_size)

    reason = ""
    if size < cfg.min_px:
        reason = f"small {size:.0f}px"
    elif score < cfg.min_score:
        reason = f"score {score:.2f}"
    elif sharp < cfg.min_sharpness:
        reason = f"blur {sharp:.3f}"
    elif yaw > cfg.max_yaw_deg:
        reason = f"yaw {yaw:.0f}"
    elif pitch > cfg.max_pitch_deg:
        reason = f"pitch {pitch:.0f}"
    return FaceQuality(size, score, sharp, yaw, pitch, not reason, reason)


def quality_of(frame: np.ndarray, face, cfg: FaceQualityConfig) -> FaceQuality:
    """Use the quality face.py attached at detection time, else compute it."""
    q = getattr(face, "quality", None)
    if isinstance(q, FaceQuality):
        # Re-apply THIS config's thresholds to the stored measurements, so a
        # stricter gate here cannot be bypassed by a laxer one upstream.
        reason = ""
        if q.size_px < cfg.min_px:
            reason = f"small {q.size_px:.0f}px"
        elif q.score < cfg.min_score:
            reason = f"score {q.score:.2f}"
        elif q.sharpness < cfg.min_sharpness:
            reason = f"blur {q.sharpness:.3f}"
        elif q.yaw_deg > cfg.max_yaw_deg:
            reason = f"yaw {q.yaw_deg:.0f}"
        elif q.pitch_deg > cfg.max_pitch_deg:
            reason = f"pitch {q.pitch_deg:.0f}"
        if not q.reason and not reason:
            return q
        return FaceQuality(q.size_px, q.score, q.sharpness, q.yaw_deg,
                           q.pitch_deg, False, q.reason or reason)
    return assess(frame, face, cfg)


# ---------------------------------------------------- readable range + policy --

# Face box WIDTH (the smaller side, the one the size gate measures) as a
# fraction of standing body height: about 0.083 from the review's own boxes
# (review IDML-07, PCP-02; the old 0.12 was a height ratio against a width
# gate, so the policy closed in to ranges where faces still failed). Only the
# a-priori value; ReadableRange replaces it with the measured ratio, and the
# first bench session re-derives it on the device's camera.
FACE_TO_BODY = 0.083


class ReadableRange:
    """Measured face-px to body-px ratio for the locked target.

    Fed on frames where the target's face was detected (whatever its
    quality), so the range at which a face clears the size gate can be
    computed for THIS camera and lens instead of assumed.
    """

    def __init__(self, prior: float = FACE_TO_BODY, alpha: float = 0.1):
        self.ratio = prior
        self.samples = 0
        self.alpha = alpha

    def observe(self, face_px: float, body_px: float) -> None:
        if body_px < 20 or face_px <= 0:
            return
        r = float(face_px) / float(body_px)
        if not 0.03 < r < 0.4:
            return
        self.ratio = r if self.samples == 0 else \
            (1 - self.alpha) * self.ratio + self.alpha * r
        self.samples += 1

    def range_m(self, subject_height_m: float, focal_px: float,
                min_px: float) -> float:
        """Distance at which the face is exactly `min_px` tall."""
        return self.ratio * subject_height_m * focal_px / max(min_px, 1e-6)


@dataclass
class ReverifyPolicyConfig:
    # "auto": derive from the readable range (below); "off": never close in;
    # "keep": leave ControlConfig as configured (legacy behaviour).
    mode: str = "auto"
    # Never close in nearer than this just to read a face.
    min_safe_standoff_m: float = 1.5
    # Aim this fraction inside the readable range, so the face clears the
    # gate with some margin rather than sitting exactly on it.
    margin: float = 0.85
    # After this many re-verify attempts in a row end without a face
    # confirmation, stop closing in until a face confirms on its own.
    max_failed_attempts: int = 1


@dataclass(frozen=True)
class ReverifyDecision:
    enabled: bool
    standoff_m: float | None
    reason: str


def reverify_policy(readable_m: float | None, standoff_m: float,
                    cfg: ReverifyPolicyConfig) -> ReverifyDecision:
    """Decide whether closing in to read a face can work, and how close.

    readable_m: distance at which the target's face clears the size gate.
    """
    if cfg.mode == "keep":
        return ReverifyDecision(True, None, "legacy schedule kept")
    if cfg.mode == "off":
        return ReverifyDecision(False, None, "disabled by config")
    if readable_m is None or not math.isfinite(readable_m):
        return ReverifyDecision(False, None, "readable range unknown")
    want = readable_m * cfg.margin
    if want >= standoff_m:
        return ReverifyDecision(False, None,
                                f"faces readable at standoff "
                                f"({readable_m:.1f} m)")
    if want < cfg.min_safe_standoff_m:
        return ReverifyDecision(False, None,
                                f"faces only readable inside "
                                f"{readable_m:.1f} m, below the "
                                f"{cfg.min_safe_standoff_m:.1f} m floor")
    return ReverifyDecision(True, want,
                            f"close to {want:.1f} m (readable "
                            f"{readable_m:.1f} m)")


def apply_reverify_policy(control_cfg, decision: ReverifyDecision) -> None:
    """Write a decision into a ControlConfig (the controller reads it live)."""
    if decision.standoff_m is None and decision.enabled:
        return                      # "keep": leave the config alone
    control_cfg.reverify_enabled = bool(decision.enabled)
    if decision.enabled and decision.standoff_m is not None:
        control_cfg.reverify_standoff_m = float(decision.standoff_m)


class ReverifyGovernor:
    """Stops the close-in / give-up / close-in cycle.

    Feed it the controller's `reverifying` flag and whether this frame was a
    face confirmation. Once `max_failed_attempts` consecutive attempts end
    without a face, `allowed` goes False until a face confirms by itself.
    """

    def __init__(self, cfg: ReverifyPolicyConfig | None = None):
        self.cfg = cfg or ReverifyPolicyConfig()
        self.failed = 0
        self._was = False
        self._got_face = False

    @property
    def allowed(self) -> bool:
        return self.failed < self.cfg.max_failed_attempts

    def update(self, reverifying: bool, face_confirmed: bool) -> bool:
        if face_confirmed:
            self.failed = 0
            self._got_face = True
        if reverifying and not self._was:
            self._got_face = False
        if self._was and not reverifying and not self._got_face:
            self.failed += 1
        self._was = reverifying
        return self.allowed
