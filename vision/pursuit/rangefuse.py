"""Metric range to the followed person from the front time-of-flight sensor.

The follow law used to take range only from the box's angular height and an
assumed standing height, so a crouch read as nearly twice the distance and the
aircraft closed in (review item 16, AA-02). The onboard build carries a front
VL53L5CX, run in 4 x 4 zones over 45 x 45 deg at 30 Hz (spec;
DECISIONS_2026-11-22.md section 4 item 2), read by the XIAO companion,
which relays every zone to the MaixCAM in the protocol v3 ToF frame
(pursuit.protocol.TofFrame). This module turns the zones that lie under the
person's box into one range with its own noise, and supplies the two other
cues the controller weighs it against:

  tof     the VALID zones whose centre ray projects inside the torso band of
          the person's box (its full width, 15 % to 70 % of its height: no
          head-top, no floor at the feet; widened by half a zone pitch when
          no centre falls inside). The nearest cluster (within max_spread_m
          of the nearest zone) is taken.
  ground  camera height / tan(depression of the box bottom), from the
          companion's height above the floor: right for any posture as long
          as the feet are on the floor and in view.
  box     the old height-based range: the fallback when neither is valid.

The camera checks the ToF (metric_range). A 4 x 4 zone is 11.25 deg and a
person at 3 m about 8.4 deg, so a valid zone under the box is often the wall
behind them or a neighbour, and the nearest-cluster rule cannot tell (sim,
docs/record/notes/track_toolbox.md section 5). Three rules, in this order:

  1. a crouch (box range over posture_ratio x ground range) offers no metric
     range, so the follow law takes the ground plane;
  2. a zone further than the gate margin from the box range, either way, is
     not offered to tof_range;
  3. with no zone left, the box range is the metric range (source "camera").

FeetCheck adds the crouch's first moments, before rule 1 can see it: a rise in
box range faster than a walk holds forward pitch until the feet confirm it.

Geometry. Both sensors are fixed to the airframe, so which zones lie under
the box does not depend on the attitude: each zone's centre direction (body
frame) is projected through the camera model into the image and tested
against the box. Only the slant-to-horizontal conversion uses the attitude.
Zone layout as TofFrame documents it: row 0 the top of the view, column 0 the
aircraft's left, square zones on a tangent grid (the SPAD array is flat).

Numbers here are placeholders until the bench measures them (step 9 of
FRONTIER_2026-11-21.md section 5): 4 cm one sigma per zone (est, from the
FRONTIER's reading of ST's accuracy figures for 3 m indoors), a 1 % range term
(est), and a 2 m/s bound on the person's speed for a frame's age (est).
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field, replace
from typing import Optional

import numpy as np

from .geometry import CameraModel, _R_body_cam, _R_level_body
from .protocol import TOF_COLS, TOF_ROWS, ZONE_INVALID, ZONE_VALID, Zone


# The front sensor's mount: quarter turns clockwise, seen from in front of the
# aircraft, from the package upright in DS13754 Figure 17. Must equal
# TOF_FRONT_TURNS_CW in firmware/src/companion/tof.h, whose header gives the
# derivation (spec, calc); test_rangefuse.py reads that file and compares.
TOF_FRONT_TURNS_CW = 1


def driver_zone_to_wire(i: int, turns_cw: int = TOF_FRONT_TURNS_CW) -> int:
    """Wire index of ST driver zone i. The companion applies this before a
    TofFrame is sent, so frame.front is already in wire order: never apply it
    to a received frame. It is here for raw driver dumps and the parity test."""
    if not 0 <= i < TOF_ROWS * TOF_COLS:
        raise ValueError(f"zone {i} outside {TOF_ROWS} x {TOF_COLS}")
    r, k = i // TOF_COLS, i % TOF_COLS
    for _ in range(turns_cw & 3):
        r, k = TOF_COLS - 1 - k, r
    return r * TOF_COLS + k


@dataclass
class TofConfig:
    enabled: bool = True
    fov_deg: float = 45.0           # VL53L5CX, both axes (spec)
    rows: int = TOF_ROWS
    cols: int = TOF_COLS
    # Mounting relative to the body x axis: + yaw = turned right, + pitch =
    # tilted up. Level and forward by design (FRONTIER section 2.2).
    yaw_deg: float = 0.0
    pitch_up_deg: float = 0.0
    # Torso band of the person box the zone centres must fall inside. In
    # 4 x 4 the zone centres are about 11 to 12 deg apart, wider than a
    # person (about 8.4 deg across at 3 m, calc), so the full box width is
    # used and the nearest-cluster rule keeps the wall behind out; when no
    # centre falls inside (a person past about 2 m, mostly), the band is
    # widened by half a zone pitch on each side, which takes the zones the
    # person half fills.
    band_x_inset: float = 0.0       # each side, as a fraction of box width
    band_top: float = 0.15          # from the box top, fraction of height
    band_bottom: float = 0.70
    max_spread_m: float = 0.50      # nearest-cluster width
    min_zones: int = 1
    sigma_zone_m: float = 0.04      # one zone, 1 sigma (est)
    sigma_rel: float = 0.01         # of range (est)
    speed_bound_mps: float = 2.0    # person speed for the age term (est)
    max_age_s: float = 0.15         # older than this vs the exposure: unused


@dataclass(frozen=True)
class RangeObs:
    """One metric range measurement to the person."""
    range_m: float                  # horizontal, camera to person
    sigma_m: float                  # 1 sigma
    source: str                     # "tof" | "camera" | "ground"
    zones: int = 0                  # zones used (tof)
    age_s: float = 0.0              # measurement age at the camera exposure
    detail: tuple = field(default=(), compare=False)   # (row, col, mm) used


class TofGeometry:
    """Zone centre directions in the body frame (x forward, y right, z down)."""

    def __init__(self, cfg: TofConfig | None = None):
        self.cfg = cfg or TofConfig()
        c = self.cfg
        half = math.tan(math.radians(c.fov_deg) * 0.5)
        dirs = np.zeros((c.rows, c.cols, 3))
        yaw, up = math.radians(c.yaw_deg), math.radians(c.pitch_up_deg)
        # sensor frame -> body: pitch up about y, then yaw about z (FRD).
        cy_, sy_ = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(up), math.sin(up)
        R_yaw = np.array([[cy_, -sy_, 0.0], [sy_, cy_, 0.0], [0.0, 0.0, 1.0]])
        R_up = np.array([[cp, 0.0, -sp], [0.0, 1.0, 0.0], [sp, 0.0, cp]])
        R = R_yaw @ R_up
        for r in range(c.rows):
            for k in range(c.cols):
                x_n = half * (2.0 * (k + 0.5) / c.cols - 1.0)    # + = right
                y_n = half * (1.0 - 2.0 * (r + 0.5) / c.rows)    # + = up
                v = np.array([1.0, x_n, -y_n])
                dirs[r, k] = R @ (v / np.linalg.norm(v))
        self.dirs = dirs
        self._pixels: dict = {}

    def pixels(self, cam: CameraModel) -> np.ndarray:
        """(rows, cols, 2) image position of each zone centre on `cam`, NaN
        where the camera cannot see it. Cached per camera model."""
        key = id(cam)
        got = self._pixels.get(key)
        if got is not None and got[0] is cam:
            return got[1]
        R = _R_body_cam(cam.tilt_deg)            # columns: camera axes in body
        flat = self.dirs.reshape(-1, 3) @ R      # body -> camera frame
        px = cam.project_cam(flat).reshape(self.cfg.rows, self.cfg.cols, 2)
        self._pixels[key] = (cam, px)
        return px

    def horizontal(self, roll_deg: float, pitch_deg: float) -> np.ndarray:
        """(rows, cols) factor turning each zone's slant range into
        horizontal range at this attitude."""
        Rl = _R_level_body(roll_deg, pitch_deg)
        lv = self.dirs.reshape(-1, 3) @ Rl.T
        return np.hypot(lv[:, 0], lv[:, 1]).reshape(self.cfg.rows,
                                                    self.cfg.cols)


def tof_range(frame, box, cam: CameraModel, geometry: TofGeometry,
              roll_deg: float = 0.0, pitch_deg: float = 0.0,
              age_s: float = 0.0) -> tuple[Optional[RangeObs], str]:
    """Range to the person from the ToF zones under `box` (xyxy on `cam`).

    `frame` is a pursuit.protocol.TofFrame. Returns (RangeObs or None, why).
    """
    c = geometry.cfg
    if not c.enabled or frame is None:
        return None, "no ToF frame"
    if not math.isfinite(age_s) or age_s > c.max_age_s or age_s < -0.05:
        return None, f"ToF frame {age_s * 1e3:.0f} ms from the exposure"
    x1, y1, x2, y2 = (float(v) for v in box)
    if x2 <= x1 or y2 <= y1:
        return None, "empty box"
    w, h = x2 - x1, y2 - y1
    bx1, bx2 = x1 + c.band_x_inset * w, x2 - c.band_x_inset * w
    by1, by2 = y1 + c.band_top * h, y1 + c.band_bottom * h
    px = geometry.pixels(cam)
    horiz = geometry.horizontal(roll_deg, pitch_deg)

    def gather(x_lo: float, x_hi: float) -> tuple[list, int]:
        found, inside = [], 0
        for r in range(c.rows):
            for k in range(c.cols):
                u, v = px[r, k]
                if not (x_lo <= u <= x_hi and by1 <= v <= by2):
                    continue
                inside += 1
                z = frame.front[r * c.cols + k]
                if z.state != ZONE_VALID or z.mm <= 0:
                    continue
                found.append((z.mm * 1e-3 * float(horiz[r, k]), r, k, z.mm))
        return found, inside

    picks, inside = gather(bx1, bx2)
    if inside == 0:
        mid_r = c.rows // 2
        pitch_px = float(np.nanmedian(np.abs(np.diff(px[mid_r, :, 0]))))
        if math.isfinite(pitch_px):
            picks, inside = gather(bx1 - 0.5 * pitch_px, bx2 + 0.5 * pitch_px)
    if len(picks) < c.min_zones:
        return None, "no valid zone under the box"
    picks.sort()
    nearest = picks[0][0]
    cluster = [p for p in picks if p[0] <= nearest + c.max_spread_m]
    ranges = [p[0] for p in cluster]
    r_m = float(np.median(ranges))
    n = len(cluster)
    sigma = math.sqrt(c.sigma_zone_m ** 2 / min(n, 3)
                      + (c.sigma_rel * r_m) ** 2
                      + (c.speed_bound_mps * max(age_s, 0.0)) ** 2)
    return RangeObs(r_m, sigma, "tof", n, float(age_s),
                    tuple((p[1], p[2], p[3]) for p in cluster)), ""


def gate_zones(frame, r_cam_m: float, geometry: TofGeometry,
               roll_deg: float, pitch_deg: float, margin_m: float):
    """`frame` with every VALID zone further than margin_m from the camera's
    range, either way and in horizontal metres, marked invalid."""
    horiz = geometry.horizontal(roll_deg, pitch_deg).reshape(-1)
    zones = tuple(
        Zone(ZONE_INVALID, z.mm)
        if z.state == ZONE_VALID
        and abs(z.mm * 1e-3 * float(f) - r_cam_m) > margin_m else z
        for z, f in zip(frame.front, horiz))
    return replace(frame, front=zones)


def metric_range(frame, box, cam: CameraModel, geometry: TofGeometry,
                 r_box_m: float, sigma_box_m: float,
                 r_ground_m: Optional[float], margin_m: float,
                 posture_ratio: float, roll_deg: float = 0.0,
                 pitch_deg: float = 0.0, age_s: float = 0.0,
                 ) -> tuple[Optional[RangeObs], bool, str]:
    """The metric range for the follow law: (obs, crouched, note).

    obs is None only for a crouch, and the follow law then takes its own
    ground-plane path, whose change of source is treated as a position and
    not as a closing speed. See the module docstring for the three rules.
    """
    if r_ground_m is not None and r_box_m > posture_ratio * r_ground_m:
        return None, True, "crouch"
    gated = None if frame is None else gate_zones(
        frame, r_box_m, geometry, roll_deg, pitch_deg, margin_m)
    obs, why = tof_range(gated, box, cam, geometry, roll_deg, pitch_deg, age_s)
    if obs is not None:
        return obs, False, ""
    return RangeObs(r_box_m, sigma_box_m, "camera", 0, 0.0), False, why


class FeetCheck:
    """Holds forward pitch while a rise in box range is not yet in the feet.

    For an upright person on the floor, box range over ground range does not
    depend on distance, so a slow baseline of that ratio puts the ground range
    on the box range's scale and absorbs a wrong enrolled or camera height.
    Walking away moves the box and the feet together; a crouch moves only the
    box. A fast rise in box range starts a hold. The hold ends when the feet
    have risen by `confirm` of the box's rise, when the box stops rising, or
    after max_hold_s (by then a real crouch has crossed the posture ratio).
    """

    def __init__(self, window: int = 6, trigger_mps: float = 1.60,
                 confirm: float = 0.35, min_hold_s: float = 0.10,
                 max_hold_s: float = 0.60, baseline_s: float = 3.0,
                 freeze_ratio: float = 1.15, min_samples: int = 8):
        self.window = max(int(window), 2)
        self.trigger_mps, self.confirm = trigger_mps, confirm
        self.min_hold_s, self.max_hold_s = min_hold_s, max_hold_s
        self.baseline_s, self.freeze_ratio = baseline_s, freeze_ratio
        self.min_samples = min_samples
        self._hist: deque = deque(maxlen=self.window + 1)
        self.reset()

    def reset(self) -> None:
        self._hist.clear()
        self._seed: list = []
        self.baseline: Optional[float] = None
        self.holding = False
        self._armed = True               # no new hold until the rise has ended
        self._t: Optional[float] = None
        self._t0 = 0.0
        self._box0 = 0.0
        self._feet0 = 0.0

    def _feet(self, items) -> float:
        return self.baseline * float(np.median([h[2] for h in items]))

    def update(self, t: float, r_box_m: float,
               r_ground_m: Optional[float]) -> bool:
        if r_ground_m is None or r_ground_m <= 0.0 \
                or not math.isfinite(r_box_m):
            self._hist.clear()           # the feet are not in view
            self.holding = False
            self._armed = True
            self._t = None
            return False
        k = r_box_m / r_ground_m
        if self.baseline is None:
            self._seed.append(k)
            if len(self._seed) >= self.min_samples:
                self.baseline = float(np.median(self._seed))
            self._t = t
            return False
        dt = 0.0 if self._t is None else max(t - self._t, 0.0)
        self._t = t
        if not self.holding and k <= self.freeze_ratio * self.baseline:
            self.baseline += min(dt / max(self.baseline_s, 1e-3), 1.0) \
                * (k - self.baseline)
        self._hist.append((t, r_box_m, r_ground_m))
        if len(self._hist) <= self.window:
            return False
        old, new = self._hist[0], self._hist[-1]
        span = new[0] - old[0]
        rate = (new[1] - old[1]) / span if span > 1e-6 else 0.0
        if not self.holding:
            if rate <= self.trigger_mps:
                self._armed = True
            elif self._armed:
                self.holding = True
                self._armed = False
                self._t0, self._box0 = t, old[1]
                self._feet0 = self._feet(list(self._hist)[:3])
            return self.holding
        rise = r_box_m - self._box0
        feet_rise = self._feet(list(self._hist)[-3:]) - self._feet0
        held = t - self._t0
        if held >= self.max_hold_s or rise <= 0.0 or rate <= 0.0 or (
                held >= self.min_hold_s and feet_rise >= self.confirm * rise):
            self.holding = False
        return self.holding


def ground_range(tan_bottom: float, height_m: float,
                 sigma_h_m: float = 0.03, sigma_ang_rad: float = 0.01
                 ) -> Optional[RangeObs]:
    """Range from the depression of the box bottom (the feet) and the
    camera's height above the floor. None when the feet are not clearly
    below the horizon or the height is not plausible."""
    if not (math.isfinite(tan_bottom) and math.isfinite(height_m)):
        return None
    if height_m <= 0.05 or height_m > 5.0 or tan_bottom > -0.03:
        return None
    r = height_m / (-tan_bottom)
    if not 0.3 <= r <= 30.0:
        return None
    # dr/dh = r/h; dr/dtan = r/|tan| (first order, est).
    sigma = math.hypot(r / height_m * sigma_h_m,
                       r / abs(tan_bottom) * sigma_ang_rad * (1 + tan_bottom ** 2))
    return RangeObs(float(r), float(sigma), "ground")
