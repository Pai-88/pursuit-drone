"""Turning image coordinates into something the control loop can trust.

# Camera model, ray rotation and attitude history, 2026-11-18

The camera is bolted to the airframe with no gimbal, so every degree the drone
tilts moves the whole image. Left uncorrected that is not a small error, it is
a feedback loop:

    chase forward  ->  pitch nose-down  ->  camera tilts down  ->  the subject
    appears HIGHER in frame  ->  altitude loop reads "target too high"  ->
    climb  ->  ...

The fix is to ask where the target is relative to the HORIZON, which is a pure
function of the measured attitude and the lens. Two lens descriptions live
here:

  CameraModel   the real one. Intrinsics K, OpenCV fisheye distortion D, the
                camera's mounting uptilt, and whether any of it was measured
                (`calibrated`). Box points are undistorted one at a time with
                cv2.fisheye.undistortPoints (whole frames are never remapped:
                the detector runs on the raw image), turned into rays, rotated
                through the camera tilt and the aircraft attitude, and read as
                bearing and elevation angles. Exact for any lens and any
                attitude, including off-axis points on a 120+ degree lens.

  level_point / level_box
                the original pinhole shortcut (pitch as a vertical pixel shift,
                roll as an image rotation). Kept only because older tools and
                tests use it. It is an approximation: on a wide lens an
                off-axis point moves along a curve when the aircraft pitches,
                not straight up. The controller no longer uses it.

Frames and signs (matching control.py and the telemetry packet):

    camera   x right, y down, z along the optical axis
    body     x forward, y right, z down (FRD)
    level    body with roll and pitch removed: x forward along the heading,
             z straight down
    roll  + = right wing down
    pitch + = NOSE DOWN (the command convention; aerospace pitch is the
              opposite sign, handled in one place: _R_level_body)
    yaw   + = clockwise seen from above; bearing + = target to the right
    elevation + = above the horizon
    tilt  + = camera pointed UP relative to the body x axis
"""
from __future__ import annotations

import math
import os
import threading
from collections import deque
from dataclasses import dataclass, field, replace
from typing import Optional

import numpy as np


# --------------------------------------------------------------- rotations --
def _Rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _Ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def _R_body_cam(tilt_deg: float) -> np.ndarray:
    """Columns are the camera axes expressed in the body frame.

    With the camera tilted UP by t: the optical axis is (cos t, 0, -sin t)
    (z is down, so up is negative), camera x is body y, and camera y (image
    down) is (sin t, 0, cos t).
    """
    t = math.radians(tilt_deg)
    c, s = math.cos(t), math.sin(t)
    return np.array([[0.0, s, c],
                     [1.0, 0.0, 0.0],
                     [0.0, c, -s]])


def _R_level_body(roll_deg: float, pitch_nd_deg: float) -> np.ndarray:
    """Body -> level frame. ZYX Euler without the yaw term.

    `pitch_nd_deg` is nose-DOWN positive (the telemetry and command sign), so
    the aerospace pitch angle is its negative. Clamped short of 90 degrees,
    where the aircraft has bigger problems than geometry.
    """
    p = math.radians(-max(-80.0, min(80.0, pitch_nd_deg)))
    r = math.radians(roll_deg)
    return _Ry(p) @ _Rx(r)


def wrap180(deg: float) -> float:
    """Wrap an angle to (-180, 180]."""
    d = (float(deg) + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def _radtan_distort(x, y, d):
    """OpenCV's radial-tangential model on normalised coordinates."""
    k1, k2, p1, p2, k3 = d
    r2 = x * x + y * y
    radial = 1.0 + r2 * (k1 + r2 * (k2 + r2 * k3))
    xd = x * radial + 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
    yd = y * radial + p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
    return xd, yd


def _radtan_undistort(xd, yd, d, iters: int = 20) -> np.ndarray:
    """Invert _radtan_distort by fixed-point iteration, as
    cv2.undistortPoints does (to well under 0.01 px on a normal lens)."""
    k1, k2, p1, p2, k3 = d
    x, y = np.array(xd, dtype=np.float64), np.array(yd, dtype=np.float64)
    for _ in range(iters):
        r2 = x * x + y * y
        radial = 1.0 + r2 * (k1 + r2 * (k2 + r2 * k3))
        dx = 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
        dy = p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
        radial = np.where(np.abs(radial) < 1e-6, 1e-6, radial)
        x = (xd - dx) / radial
        y = (yd - dy) / radial
    return np.column_stack([x, y])


# ------------------------------------------------------------ camera model --
@dataclass(eq=False)
class CameraModel:
    """Lens + mounting, everything needed to turn a pixel into a direction.

    `D is None` means a distortion-free pinhole (the desk webcam). Otherwise D
    is the OpenCV fisheye k1..k4 (equidistant base model), which is what an
    FPV micro camera's lens actually is.

    `calibrated` is a statement of provenance, not of quality: False means K,
    D and tilt are nominal numbers derived from a datasheet, and the
    controller will not fly toward a target on them (range from box size
    depends directly on the focal length).
    """
    K: np.ndarray
    D: Optional[np.ndarray]
    width: int
    height: int
    tilt_deg: float = 0.0
    calibrated: bool = False
    name: str = ""
    source: str = ""
    # Legacy pinhole defined by a horizontal FOV: the focal length follows the
    # frame width actually received, with square pixels, exactly as
    # CameraConfig.focal_px did. None for a real profile.
    hfov_deg: Optional[float] = None
    # Pinhole only: OpenCV radial-tangential k1, k2, p1, p2, k3 (a normal,
    # not fisheye, lens such as the GC4653's 3.05 mm). None = no distortion.
    # Handled in numpy, so the onboard computer needs no OpenCV for it.
    radtan: Optional[np.ndarray] = None
    _scaled: dict = field(default_factory=dict, repr=False, compare=False)

    # ------------------------------------------------------------- loading --
    @classmethod
    def from_yaml(cls, path: str) -> "CameraModel":
        """Load a camera profile written by tools/calibrate_camera.py (or the
        shipped nominal configs/c04_uncalibrated.yaml).

        Keys: model (fisheye | pinhole), width, height, K (3x3) or fx/fy/cx/cy,
        D (4 values, fisheye only), tilt_deg, calibrated (must be present and
        boolean: a profile that does not say is treated as uncalibrated, never
        the other way round), name.
        """
        from .miniyaml import load_file      # PyYAML when present
        if not os.path.exists(path):
            raise FileNotFoundError(f"camera profile not found: {path}")
        raw = load_file(path) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"{path}: not a mapping")
        model = str(raw.get("model", "fisheye")).lower()
        if model not in ("fisheye", "pinhole"):
            raise ValueError(f"{path}: model must be fisheye or pinhole, "
                             f"not {model!r}")
        try:
            width, height = int(raw["width"]), int(raw["height"])
        except KeyError as exc:
            raise ValueError(f"{path}: missing {exc.args[0]}") from None
        if width <= 0 or height <= 0:
            raise ValueError(f"{path}: width/height must be positive")
        if "K" in raw:
            K = np.asarray(raw["K"], dtype=np.float64)
        else:
            try:
                K = np.array([[raw["fx"], 0.0, raw["cx"]],
                              [0.0, raw["fy"], raw["cy"]],
                              [0.0, 0.0, 1.0]], dtype=np.float64)
            except KeyError as exc:
                raise ValueError(f"{path}: needs K or fx/fy/cx/cy "
                                 f"(missing {exc.args[0]})") from None
        if K.shape != (3, 3) or not np.all(np.isfinite(K)) \
                or K[0, 0] <= 0 or K[1, 1] <= 0:
            raise ValueError(f"{path}: K must be a finite 3x3 with positive "
                             f"focal lengths")
        D = None
        radtan = None
        if model == "fisheye":
            D = np.asarray(raw.get("D", [0, 0, 0, 0]),
                           dtype=np.float64).reshape(-1)
            if D.shape != (4,) or not np.all(np.isfinite(D)):
                raise ValueError(f"{path}: fisheye D must be 4 finite values")
        elif raw.get("D") is not None:
            # Pinhole with OpenCV's radial-tangential distortion: k1 k2 p1 p2
            # [k3], what cv2.calibrateCamera returns for a non-fisheye lens.
            radtan = np.asarray(raw["D"], dtype=np.float64).reshape(-1)
            if radtan.shape not in ((4,), (5,)) or \
                    not np.all(np.isfinite(radtan)):
                raise ValueError(f"{path}: pinhole D must be 4 or 5 finite "
                                 f"values (k1 k2 p1 p2 [k3])")
            if radtan.shape == (4,):
                radtan = np.append(radtan, 0.0)
            if not np.any(radtan):
                radtan = None
        calibrated = raw.get("calibrated", False)
        if not isinstance(calibrated, bool):
            raise ValueError(f"{path}: calibrated must be true or false")
        tilt = float(raw.get("tilt_deg", 0.0))
        if not math.isfinite(tilt) or abs(tilt) > 60.0:
            raise ValueError(f"{path}: tilt_deg {tilt} is not plausible")
        return cls(K=K, D=D, width=width, height=height, tilt_deg=tilt,
                   calibrated=calibrated,
                   name=str(raw.get("name", os.path.basename(path))),
                   source=path, radtan=radtan)

    @classmethod
    def pinhole_from_hfov(cls, hfov_deg: float, width: int = 1280,
                          height: int = 720, tilt_deg: float = 0.0,
                          calibrated: bool = True,
                          name: str = "pinhole-hfov") -> "CameraModel":
        """The old one-number lens (CameraConfig.hfov_deg): square pixels,
        principal point at the frame centre, no distortion.

        `calibrated=True` by default because this is the desk-webcam path the
        controller always used; it keeps the existing behaviour, it does not
        claim the 65 degree figure was measured."""
        f = (width * 0.5) / max(math.tan(math.radians(hfov_deg) * 0.5), 1e-6)
        K = np.array([[f, 0.0, width * 0.5], [0.0, f, height * 0.5],
                      [0.0, 0.0, 1.0]])
        return cls(K=K, D=None, width=width, height=height, tilt_deg=tilt_deg,
                   calibrated=calibrated, name=name, hfov_deg=hfov_deg)

    @classmethod
    def from_camera_config(cls, camera) -> "CameraModel":
        """Whatever the controller was handed: a CameraModel already, a
        CameraConfig with a `profile` path (set via Config.camera_profile), or
        a bare CameraConfig (legacy pinhole from hfov_deg)."""
        if isinstance(camera, CameraModel):
            return camera
        profile = getattr(camera, "profile", None)
        if profile:
            return cls.from_yaml(profile)
        hfov = float(getattr(camera, "hfov_deg", 65.0))
        return cls.pinhole_from_hfov(hfov)

    # -------------------------------------------------------- resolution --
    @property
    def is_fisheye(self) -> bool:
        return self.D is not None

    @property
    def fx(self) -> float:
        return float(self.K[0, 0])

    @property
    def fy(self) -> float:
        return float(self.K[1, 1])

    def for_frame(self, width: int, height: int) -> "CameraModel":
        """The same lens at the resolution actually received.

        Analog capture cards deliver 640x480, 720x480 or 720x576 depending on
        the dongle; the calibration may have been done at another size. Scale
        x terms by the width ratio and y terms by the height ratio (a 720x480
        capture of a 4:3 sensor has non-square pixels, and this is what
        handles it). Distortion lives in normalised coordinates and does not
        change.
        """
        width, height = int(width), int(height)
        if width == self.width and height == self.height:
            return self
        key = (width, height)
        got = self._scaled.get(key)
        if got is not None:
            return got
        if self.hfov_deg is not None:
            got = CameraModel.pinhole_from_hfov(
                self.hfov_deg, width, height, self.tilt_deg, self.calibrated,
                self.name)
        else:
            sx, sy = width / self.width, height / self.height
            K = self.K.copy()
            K[0, 0] *= sx
            K[0, 1] *= sx
            K[0, 2] *= sx
            K[1, 1] *= sy
            K[1, 2] *= sy
            got = replace(self, K=K, width=width, height=height, _scaled={})
        self._scaled[key] = got
        return got

    # ------------------------------------------------------ point mapping --
    def normalized(self, pts) -> np.ndarray:
        """Pixels (N,2) -> ideal normalised image coordinates (x/z, y/z).

        Only ever called on a handful of box points per frame. Whole frames
        are never undistorted: the detector was trained on raw images and the
        remap would cost more than detection on this laptop.
        """
        p = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
        if self.D is None:
            yd = (p[:, 1] - self.K[1, 2]) / self.K[1, 1]
            xd = (p[:, 0] - self.K[0, 2] - self.K[0, 1] * yd) / self.K[0, 0]
            if self.radtan is None:
                return np.column_stack([xd, yd])
            return _radtan_undistort(xd, yd, self.radtan)
        import cv2
        out = cv2.fisheye.undistortPoints(p.reshape(-1, 1, 2), self.K, self.D)
        return out.reshape(-1, 2)

    def rays_cam(self, pts) -> np.ndarray:
        """Pixels -> unit rays in the camera frame (z forward)."""
        n = self.normalized(pts)
        r = np.column_stack([n, np.ones(len(n))])
        return r / np.linalg.norm(r, axis=1, keepdims=True)

    def project_cam(self, rays) -> np.ndarray:
        """Camera-frame rays (N,3) -> pixels. NaN for rays at or behind the
        image plane, which no real lens on this aircraft can see."""
        r = np.asarray(rays, dtype=np.float64).reshape(-1, 3)
        out = np.full((len(r), 2), np.nan)
        ok = r[:, 2] > 1e-6
        if not np.any(ok):
            return out
        x, y, z = r[ok, 0], r[ok, 1], r[ok, 2]
        fx, fy = self.K[0, 0], self.K[1, 1]
        cx, cy, skew = self.K[0, 2], self.K[1, 2], self.K[0, 1]
        if self.D is None:
            a, b = x / z, y / z
            if self.radtan is not None:
                a, b = _radtan_distort(a, b, self.radtan)
        else:
            # OpenCV fisheye forward model, written out so it accepts any ray
            # (cv2.fisheye.distortPoints wants normalised points and
            # silently misbehaves near 90 degrees).
            rho = np.hypot(x, y)
            theta = np.arctan2(rho, z)
            k1, k2, k3, k4 = self.D
            t2 = theta * theta
            theta_d = theta * (1 + t2 * (k1 + t2 * (k2 + t2 * (k3 + t2 * k4))))
            scale = np.where(rho > 1e-12, theta_d / np.maximum(rho, 1e-12),
                             1.0 / z)
            a, b = x * scale, y * scale
        out[ok, 0] = fx * a + skew * b + cx
        out[ok, 1] = fy * b + cy
        return out

    # ----------------------------------------------------- attitude-aware --
    def level_rays(self, pts, roll_deg: float = 0.0,
                   pitch_deg: float = 0.0) -> np.ndarray:
        """Pixels -> unit rays in the LEVEL frame (x along the heading, z down),
        through the lens model, the mounting tilt and the aircraft attitude."""
        R = _R_level_body(roll_deg, pitch_deg) @ _R_body_cam(self.tilt_deg)
        return self.rays_cam(pts) @ R.T

    def angles(self, pts, roll_deg: float = 0.0, pitch_deg: float = 0.0
               ) -> tuple[np.ndarray, np.ndarray]:
        """(bearing_deg, elevation_deg) of each pixel relative to the heading
        and the horizon. Bearing + = right, elevation + = above the horizon.

        This is the quantity the controller works in: it means the same thing
        on every lens, at every resolution and at every attitude."""
        r = self.level_rays(pts, roll_deg, pitch_deg)
        bearing = np.degrees(np.arctan2(r[:, 1], r[:, 0]))
        elev = np.degrees(np.arctan2(-r[:, 2], np.hypot(r[:, 0], r[:, 1])))
        return bearing, elev

    def pixel_from_angles(self, bearing_deg, elev_deg, roll_deg: float = 0.0,
                          pitch_deg: float = 0.0) -> np.ndarray:
        """Inverse of `angles`: where a direction appears in the image."""
        b = np.radians(np.atleast_1d(np.asarray(bearing_deg, dtype=float)))
        e = np.radians(np.atleast_1d(np.asarray(elev_deg, dtype=float)))
        lv = np.column_stack([np.cos(e) * np.cos(b), np.cos(e) * np.sin(b),
                              -np.sin(e)])
        R = _R_level_body(roll_deg, pitch_deg) @ _R_body_cam(self.tilt_deg)
        return self.project_cam(lv @ R)

    def level_point(self, u: float, v: float, roll_deg: float,
                    pitch_deg: float) -> tuple[float, float]:
        """Where (u, v) would appear if the airframe were level: the ray is
        rotated, not the pixel shifted. Exact off-axis on a wide
        lens, where a pitch change moves a point along a curve."""
        b, e = self.angles([[u, v]], roll_deg, pitch_deg)
        p = self.pixel_from_angles(b, e, 0.0, 0.0)[0]
        return float(p[0]), float(p[1])


# ------------------------------------------------------- attitude history --
class AttitudeHistory:
    """A short, thread-safe record of telemetry attitude, keyed by the time
    the SAMPLE was taken on the laptop's monotonic clock.

    The vision result for a frame describes the world at the frame's exposure
    time, tens of milliseconds before the controller runs. Derotating it with
    the newest telemetry instead of the attitude at that instant puts the
    aircraft's own motion into the target estimate. 50 Hz telemetry makes
    interpolation meaningful; the yaw is unwrapped on insert so interpolating
    across north does not swing through 180 degrees.
    """

    def __init__(self, span_s: float = 2.0, maxlen: int = 256):
        self.span_s = span_s
        self._buf: deque = deque(maxlen=maxlen)
        self._lock = threading.Lock()
        self._yaw_raw: Optional[float] = None
        self._yaw_unwrapped = 0.0

    def clear(self) -> None:
        with self._lock:
            self._buf.clear()
            self._yaw_raw = None
            self._yaw_unwrapped = 0.0

    def add(self, t: float, roll: float, pitch: float, yaw: float) -> None:
        vals = (float(t), float(roll), float(pitch), float(yaw))
        if not all(math.isfinite(v) for v in vals):
            return
        with self._lock:
            if self._buf and vals[0] <= self._buf[-1][0]:
                return                       # out of order: keep it monotonic
            if self._yaw_raw is None:
                self._yaw_unwrapped = vals[3]
            else:
                self._yaw_unwrapped += wrap180(vals[3] - self._yaw_raw)
            self._yaw_raw = vals[3]
            self._buf.append((vals[0], vals[1], vals[2], self._yaw_unwrapped))
            while self._buf and vals[0] - self._buf[0][0] > self.span_s:
                self._buf.popleft()

    def __len__(self) -> int:
        return len(self._buf)

    @property
    def newest(self) -> Optional[tuple[float, float, float, float]]:
        with self._lock:
            return self._buf[-1] if self._buf else None

    @property
    def oldest(self) -> Optional[tuple[float, float, float, float]]:
        with self._lock:
            return self._buf[0] if self._buf else None

    def at(self, t: float) -> Optional[tuple[float, float, float]]:
        """(roll, pitch, unwrapped yaw) at time t, linearly interpolated.

        Outside the recorded span the nearest sample is held (never
        extrapolated: a controller that wants the future asks for it
        explicitly, with a model). None when nothing has arrived."""
        with self._lock:
            buf = list(self._buf)
        if not buf:
            return None
        if t <= buf[0][0]:
            return buf[0][1:]
        if t >= buf[-1][0]:
            return buf[-1][1:]
        lo, hi = 0, len(buf) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if buf[mid][0] <= t:
                lo = mid
            else:
                hi = mid
        t0, r0, p0, y0 = buf[lo]
        t1, r1, p1, y1 = buf[hi]
        a = (t - t0) / max(t1 - t0, 1e-9)
        return (r0 + a * (r1 - r0), p0 + a * (p1 - p0), y0 + a * (y1 - y0))


# ------------------------------------------------- legacy pinhole helpers --
def level_point(u: float, v: float, roll_deg: float, pitch_deg: float,
                focal_px: float, cx: float, cy: float) -> tuple[float, float]:
    """LEGACY pinhole approximation of where (u, v) would appear level.

    Pitch as a vertical shift of f*tan(pitch), roll as a rotation about the
    principal point. Exact only on the vertical centre line of a pinhole
    camera; off-axis on a wide lens it is wrong, which is why the
    controller now uses CameraModel.level_point, which rotates the ray.
    Kept for older tools and their tests.
    """
    du, dv = u - cx, v - cy
    if roll_deg:
        r = math.radians(roll_deg)
        cos_r, sin_r = math.cos(r), math.sin(r)
        du, dv = du * cos_r - dv * sin_r, du * sin_r + dv * cos_r
    if pitch_deg:
        p = math.radians(max(-80.0, min(80.0, pitch_deg)))
        dv += focal_px * math.tan(p)
    return cx + du, cy + dv


def level_box(xyxy: np.ndarray, roll_deg: float, pitch_deg: float,
              focal_px: float, frame_w: int, frame_h: int) -> np.ndarray:
    """LEGACY: attitude-correct a box by its centre with the pinhole shortcut,
    preserving its size. See `level_point` for why the controller no longer
    uses it."""
    cx_img, cy_img = frame_w * 0.5, frame_h * 0.5
    x1, y1, x2, y2 = (float(v) for v in xyxy)
    w, h = x2 - x1, y2 - y1
    u, v = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    u2, v2 = level_point(u, v, roll_deg, pitch_deg, focal_px, cx_img, cy_img)
    return np.array([u2 - w * 0.5, v2 - h * 0.5,
                     u2 + w * 0.5, v2 + h * 0.5], dtype=np.float32)


def distance_from_height(box_h_px: float, subject_h_m: float,
                         focal_px: float) -> float:
    """Pinhole range estimate: distance = real height * focal / pixel height.
    The controller now uses `range_from_tangents`, which is the same relation
    expressed in angles and so holds through a fisheye lens and a tilted
    camera."""
    if box_h_px <= 1.0 or subject_h_m <= 0.0:
        return float("inf")
    return (subject_h_m * focal_px) / box_h_px


def height_px_for_distance(distance_m: float, subject_h_m: float,
                           focal_px: float) -> float:
    """Inverse of `distance_from_height`."""
    if distance_m <= 1e-3 or subject_h_m <= 0.0:
        return 0.0
    return (subject_h_m * focal_px) / distance_m


def range_from_tangents(tan_top: float, tan_bottom: float,
                        subject_h_m: float) -> float:
    """Horizontal range to an upright person from the elevation tangents of
    their head and feet (level frame).

    With the camera at height c and the person at horizontal distance r:
    tan(e_top) = (H - c)/r and tan(e_bottom) = -c/r, so r = H / (difference).
    Independent of the camera height, of where in the frame the person is and
    of the lens, and for a level pinhole it reduces to H*f/box_px."""
    span = float(tan_top) - float(tan_bottom)
    if not math.isfinite(span) or span <= 1e-6 or subject_h_m <= 0.0:
        return float("inf")
    return subject_h_m / span
