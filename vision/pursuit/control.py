"""Target angles and range -> flight setpoints.

Reworked 2026-11-18 (review items C1, C3, H3, M4, M5, M6).

Three independent loops, all in physical units:

  yaw    bearing of the target relative to the heading the aircraft will have
         when this command takes effect (Smith-predictor style: the yaw it is
         still going to do on commands already sent is subtracted)
  pitch  range error in METRES (range from the box's angular height and a
         person height), D from the filtered range rate
  alt    the target's elevation relative to the HORIZON, converted to a
         height offset at the estimated range, integrated into the setpoint

Pixels become angles through pursuit.geometry.CameraModel (fisheye K/D, the
camera's uptilt, the aircraft attitude at the frame's exposure time), so the
same gains mean the same thing on the desk webcam and on the C04.

Delay handling, when update() is given `t_frame` (the frame's capture time on
the monotonic clock):
  * attitude and yaw are interpolated from 50 Hz telemetry at the exposure
    time (t_frame - video latency), not taken from the newest packet;
  * the target filter runs on WORLD bearing (derotated with that yaw), so the
    aircraft's own turning is not mistaken for the subject moving;
  * the target is predicted forward by (now - exposure) + one-way link + the
    flight controller's response time, to when this command will act.
Without `t_frame` the controller behaves as before: no telemetry history, a
fixed lead time, the filter in the camera's level frame.

No integral term anywhere. A drone following a walking person has a permanent
non-zero error, that is what following *is*, and an I term would treat it as
a bias to be eliminated, wind up, and then overshoot every time the subject
stopped. The steady-state offset a P controller leaves behind is exactly the
lag needed to keep up.

Sign conventions, stated once because getting one backwards flies the drone
into a wall:

  yaw_rate  + = rotate right (clockwise seen from above)
  pitch     + = nose down / translate forward
  roll      + = right wing down / translate right
  alt_sp    metres above ground, from the belly ToF

The vertical one is the counter-intuitive one: raising a forward-pointing
camera makes a fixed object appear *lower* in frame, so a target sitting too
high in the image means the drone must climb.
"""
from __future__ import annotations

import logging
import math
import time
from collections import deque

import numpy as np

from .config import CameraConfig, ControlConfig
from .geometry import CameraModel, range_from_tangents, wrap180
from .link import COMPANION_PERIOD_S, current_link
from .lock import LockResult, LockState
from .rangefuse import FeetCheck, RangeObs, ground_range, metric_range
from .target_kf import TargetKF
from .protocol import (FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE, FLAG_LOCKED,
                       Command)

log = logging.getLogger("pursuit.control")


def soft_deadband(x: float, width: float) -> float:
    """Deadband that stays continuous at the edges.

    A hard deadband (`0 if |x|<w else x`) steps discontinuously from 0 to w the
    instant the error crosses the boundary, and the drone twitches. Rescaling
    the remainder over [w, 1] means the output leaves zero smoothly.
    """
    if width <= 0.0:
        return x
    ax = abs(x)
    if ax <= width:
        return 0.0
    span = max(1.0 - width, 1e-6)
    return math.copysign((ax - width) / span, x)


def shift_deadband(x: float, width: float) -> float:
    """Continuous deadband for errors in physical units (degrees, metres).

    `soft_deadband` rescales over [width, 1], which only makes sense for an
    error normalised to [-1, 1]. Here the output is the error minus the
    deadband, so it leaves zero smoothly and keeps unit slope."""
    if width <= 0.0:
        return x
    ax = abs(x)
    if ax <= width:
        return 0.0
    return math.copysign(ax - width, x)


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def _all_finite(*values: float) -> bool:
    return all(math.isfinite(float(v)) for v in values)


class _Axis:
    """One PD channel with deadband, clamp and slew limit.

    A non-finite input (error, target, dt or scale) resets the channel to
    neutral instead of being folded into the state. NaN compares false
    against every clamp bound, so one NaN error would otherwise sit in
    `output` and `prev_error` and come out of every later step as NaN.
    """

    def __init__(self, kp: float, kd: float, limit: float,
                 deadband: float, slew: float, deadband_fn=soft_deadband):
        self.deadband_fn = deadband_fn
        self.kp, self.kd = kp, kd
        self.limit, self.deadband, self.slew = limit, deadband, slew
        self.prev_error = 0.0
        self.output = 0.0
        self.primed = False

    def reset(self) -> None:
        self.prev_error = 0.0
        self.output = 0.0
        self.primed = False

    def step(self, error: float, dt: float, scale: float = 1.0) -> float:
        if not _all_finite(error, dt, scale, self.output, self.prev_error):
            self.reset()
            return self.output
        e = self.deadband_fn(error, self.deadband)

        # The first frame after a reset has no previous error, so the derivative
        # would be the entire error divided by dt: a huge spike right at the
        # moment the drone acquires a target. Skip D until we have two samples.
        if self.primed and dt > 1e-4:
            derivative = (e - self.prev_error) / dt
        else:
            derivative = 0.0
            self.primed = True
        self.prev_error = e

        target = (self.kp * e + self.kd * derivative) * scale
        target = clamp(target, -self.limit, self.limit)

        max_step = self.slew * max(dt, 1e-4)
        delta = clamp(target - self.output, -max_step, max_step)
        self.output += delta
        return self.output

    def relax(self, dt: float) -> float:
        """Slew toward neutral, used when there is nothing to follow."""
        if not _all_finite(dt, self.output):
            self.reset()
            return self.output
        max_step = self.slew * max(dt, 1e-4)
        self.output -= clamp(self.output, -max_step, max_step)
        self.prev_error = 0.0
        self.primed = False
        return self.output

    def drive(self, target: float, dt: float) -> float:
        """Slew toward an explicit output, bypassing the PD term.

        Used by the pitch axis, whose PD law on range and range rate is
        computed in FollowController.update().
        """
        if not _all_finite(target, dt, self.output):
            self.reset()
            return self.output
        max_step = self.slew * max(dt, 1e-4)
        self.output += clamp(target - self.output, -max_step, max_step)
        self.prev_error = 0.0
        self.primed = False
        return self.output


class FollowController:
    def __init__(self, cfg: ControlConfig,
                 camera: CameraConfig | CameraModel | None = None,
                 subject_height_m: float | None = None, clock=None):
        self.cfg = cfg
        # The monotonic clock frame times are on (time.monotonic unless the
        # caller runs on another, as the host tests of the onboard app do).
        self._now = clock or time.monotonic
        self.camera = camera if camera is not None else CameraConfig()
        # The lens: a loaded profile (CameraConfig.profile, mirrored from
        # Config.camera_profile), a CameraModel handed in directly, or the
        # legacy pinhole from hfov_deg (the desk webcam).
        self.camera_model = CameraModel.from_camera_config(self.camera)
        self.legacy_lens = self.camera_model.hfov_deg is not None
        # Set at enrolment. Without it the range uses a person-height prior.
        self.subject_height_m = subject_height_m
        self.yaw = _Axis(cfg.yaw_kp_dps_per_deg, cfg.yaw_kd_dps_per_dps,
                         cfg.yaw_max, cfg.yaw_deadband_deg,
                         cfg.slew_deg_per_s, deadband_fn=shift_deadband)
        # Pitch is PD on filtered range and range RATE, computed in update();
        # the axis only supplies the limit and the slew.
        self.pitch = _Axis(0.0, 0.0, cfg.pitch_max, 0.0, cfg.slew_deg_per_s)
        self.alt_sp = self._alt_default()
        self.seq = 0
        self._t0 = self._now()
        self._last_error = (0.0, 0.0, 0.0)
        self.vertical_valid = True
        # Diagnostics for the HUD and logs.
        self.attitude_applied = (0.0, 0.0)
        self.heading_source = "none"     # "telemetry" | "model" | "none"
        self.lead_px = (0.0, 0.0)
        self.aim_px: tuple[float, float] | None = None
        self.horizon_s = 0.0
        self.range_m: float | None = None
        self.range_est_m: float | None = None
        self.range_rate_mps = 0.0
        self.coast_scale = 1.0
        self.kf = self._new_filter()
        self._face_age_s = 0.0
        self._reverify_for_s = 0.0
        self.reverifying = False
        self.standoff_used_m = cfg.standoff_m
        self._measured_lead_s: float | None = None
        self._measured_one_way_s: float | None = None
        # Time base for the filter: monotonic seconds when frames carry a
        # timestamp, otherwise the sum of the dt values the caller passes.
        self._timed: bool | None = None
        self._clock = 0.0
        self._coast_s = 0.0
        # Yaw-rate commands issued: (monotonic t, deg/s). The yaw the aircraft
        # will still do on these is what the Smith predictor subtracts.
        self._cmd_hist: deque = deque()
        self._cmd_base = 0.0             # integral of pruned history
        self._link = None
        self._raw_range_prev: float | None = None
        self._raw_rdot = 0.0
        # Why FOLLOW (pitch toward the target) is refused, or None.
        self.follow_inhibited: str | None = None
        # Range cues and the rules on them (review items 16, 17, 48).
        self.range_source = "box"          # "tof" | "ground" | "box"
        self.r_box_m: float | None = None
        self.r_ground_m: float | None = None
        self.r_tof_m: float | None = None
        self.posture_upright = True
        self.keepout = False
        self.reverse_inhibited = False
        self.filter_resets = 0
        self._last_nose_down_t = -math.inf
        self._track_id: int | None = None
        self._range_src_prev: str | None = None
        self.tof_note = ""                 # why the ToF gave no range
        self.tof_zones = 0                 # zones in the range used
        self.tof_detail: tuple = ()        # (row, col, mm) of those zones
        self.crouch_onset = False          # forward held: the feet not moving
        self._feet = FeetCheck(
            cfg.feet_window_frames, cfg.feet_trigger_mps, cfg.feet_confirm,
            cfg.feet_min_hold_s, cfg.feet_max_hold_s, cfg.feet_baseline_s,
            cfg.feet_freeze_ratio)
        if not self.camera_model.calibrated:
            self._inhibit(
                f"camera profile '{self.camera_model.name}' is not calibrated "
                f"(nominal K/D/tilt): range from box size is untrustworthy, "
                f"so pitch toward the target and altitude changes are "
                f"refused; yaw-only tracking. Run tools/calibrate_camera.py.")

    # ------------------------------------------------------------- set-up --
    def _new_filter(self) -> TargetKF:
        c = self.cfg
        # pos_std (deg) and h_std (m) are passed per update, because they
        # depend on the lens at the received resolution and on the range.
        return TargetKF(pos_std=0.5, h_std=0.1,
                        accel_std=c.kf_angle_accel_dps2,
                        h_accel_std=c.kf_range_accel_mps2, max_coast_s=1.0)

    def _alt_limits(self) -> tuple[float, float]:
        """(floor, ceiling) for alt_sp. The ceiling is the lower of alt_max
        and alt_ceiling_m, the companion's own cap (CompanionConfig::
        alt_ceiling_m), so the setpoint cannot wind up past what the aircraft
        will actually fly."""
        c = self.cfg
        hi = min(c.alt_max, c.alt_ceiling_m)
        return min(c.alt_min, hi), hi

    def _alt_default(self) -> float:
        lo, hi = self._alt_limits()
        return clamp(self.cfg.alt_default, lo, hi)

    def _inhibit(self, reason: str | None) -> None:
        if reason != self.follow_inhibited and reason:
            log.warning("FOLLOW refused: %s", reason)
        self.follow_inhibited = reason

    def attach_link(self, link) -> None:
        """Use this link's telemetry history and one-way latency.

        Anything with `attitude_history` (pursuit.geometry.AttitudeHistory)
        and `one_way_s` works. Without an explicit attach, a frame-timestamped
        update looks up the process's current open DroneLink."""
        self._link = link

    def reset(self) -> None:
        self.yaw.reset()
        self.pitch.reset()
        self.alt_sp = self._alt_default()
        self._last_error = (0.0, 0.0, 0.0)
        self.attitude_applied = (0.0, 0.0)
        self.lead_px = (0.0, 0.0)
        self.aim_px = None
        # The old target's motion says nothing about the next one's.
        self.kf.reset()
        self.range_m = None
        self.range_est_m = None
        self.range_rate_mps = 0.0
        self._raw_range_prev = None
        self._raw_rdot = 0.0
        self._coast_s = 0.0
        self._track_id = None
        self._range_src_prev = None
        self.range_source = "box"
        self._feet.reset()
        self.crouch_onset = False

    def seed_altitude(self, height_m: float | None) -> None:
        """Set the altitude setpoint to a measured height, clamped to the
        limits: call it while the aircraft is not being followed (on the
        ground, taking off, holding) so FOLLOW starts where the aircraft is
        rather than where the setpoint drifted (review item 42, GS-07)."""
        if height_m is None or not math.isfinite(float(height_m)):
            return
        lo, hi = self._alt_limits()
        self.alt_sp = clamp(float(height_m), lo, hi)

    def _reset_filter(self) -> None:
        self.kf.reset()
        self._raw_range_prev = None
        self._raw_rdot = 0.0
        self._range_src_prev = None
        self.filter_resets += 1

    def set_measured_latency(self, rtt_ms: float) -> None:
        """Adopt a measured round trip instead of the configured guesses.

        Legacy (untimed) callers: half of it becomes the lead time. Timed
        callers without an attached link: it sets the one-way link estimate
        (the companion's mean half-period wait removed, as in
        DroneLink.one_way_s)."""
        if not math.isfinite(rtt_ms) or rtt_ms <= 0.0:
            return
        self._measured_lead_s = clamp(rtt_ms * 0.5e-3, 0.02, 0.40)
        self._measured_one_way_s = max(
            0.0, (rtt_ms * 1e-3 - 0.5 * COMPANION_PERIOD_S) * 0.5)

    @property
    def lead_time_s(self) -> float:
        return (self._measured_lead_s if self._measured_lead_s is not None
                else self.cfg.lead_time_s)

    @property
    def errors(self) -> tuple[float, float, float]:
        """(yaw deg, range m, vertical deg) errors, for the HUD."""
        return self._last_error

    def _t_ms(self) -> int:
        return int((self._now() - self._t0) * 1000.0) & 0xFFFFFFFF

    # ---------------------------------------------------- time and heading --
    def _telemetry(self):
        return self._link if self._link is not None else current_link()

    def _one_way(self) -> float:
        link = self._telemetry()
        ow = getattr(link, "one_way_s", 0.0) if link is not None else 0.0
        if ow and ow > 0.0:
            return float(ow)
        if self._measured_one_way_s is not None:
            return self._measured_one_way_s
        return self.cfg.one_way_default_s

    def _effect_delay(self) -> float:
        """Command issue -> aircraft responding."""
        return self._one_way() + self.cfg.fc_response_s

    def _fresh_history(self, now: float):
        link = self._telemetry()
        hist = getattr(link, "attitude_history", None) if link else None
        if hist is None:
            return None
        newest = hist.newest
        if newest is None or now - newest[0] > self.cfg.telemetry_max_age_s:
            return None
        return hist

    def _record_yaw(self, t: float, rate: float) -> None:
        h = self._cmd_hist
        if h and t <= h[-1][0]:
            h[-1] = (h[-1][0], rate)
        else:
            h.append((t, rate))
        # Keep 3 s; fold what falls off into the running base so the model
        # heading never jumps.
        while len(h) > 2 and t - h[1][0] > 3.0:
            t0, w0 = h.popleft()
            self._cmd_base += w0 * (h[0][0] - t0)

    def _cmd_integral(self, ta: float, tb: float) -> float:
        """Integral of the commanded yaw rate (deg) over [ta, tb]."""
        if tb <= ta or not self._cmd_hist:
            return 0.0
        h = list(self._cmd_hist)
        total = 0.0
        for i, (t_i, w_i) in enumerate(h):
            t_next = h[i + 1][0] if i + 1 < len(h) else math.inf
            lo, hi = max(ta, t_i), min(tb, t_next)
            if hi > lo:
                total += w_i * (hi - lo)
        return total

    def _heading_at(self, t: float, hist) -> float:
        """Aircraft heading (deg, unwrapped) at time t.

        From telemetry where it exists; beyond the newest sample, that sample
        plus the yaw still owed on commands sent since (each acting
        `_effect_delay` after it was issued). With no telemetry at all, the
        same command model from the start: a dead-reckoned heading."""
        d = self._effect_delay()
        if hist is not None:
            t_s, _r, _p, yaw_s = hist.newest
            if t <= t_s:
                return hist.at(t)[2]
            return yaw_s + self._cmd_integral(t_s - d, t - d)
        first = self._cmd_hist[0][0] if self._cmd_hist else t
        return self._cmd_base + self._cmd_integral(first, t - d)

    def _advance_filter(self, t: float) -> None:
        """predict by REAL elapsed time on every call, measured or
        not, so a measurement after a gap is not read as one frame's motion.
        A filter that has coasted past its shelf life is re-seeded."""
        kf = self.kf
        if kf.initialised and kf.t is not None and t - kf.t > 2.0:
            kf.reset()
        kf.predict_to(t)
        if kf.initialised and not kf.valid:
            kf.reset()
            kf.predict_to(t)

    # ---------------------------------------------------------------- update --
    def update(self, lock: LockResult, frame_w: int, frame_h: int,
               dt: float, armed: bool = False,
               attitude: tuple[float, float] | None = None,
               t_frame: float | None = None,
               range_obs: RangeObs | None = None,
               height_m: float | None = None,
               rear_clear: bool | None = None,
               tof_frame=None, tof_geometry=None,
               tof_age_s: float = 0.0) -> Command:
        """One control step.

        `attitude` is the drone's measured (roll, pitch) in degrees, used when
        no telemetry history is available. `t_frame` is the frame's capture
        time in monotonic seconds; with it the controller interpolates
        attitude and yaw at the exposure time and predicts to when the
        command will act (see the module docstring). None = legacy timing.

        `tof_geometry` turns on the onboard range rules: `tof_frame` (may be
        None) at `tof_age_s` from the exposure goes through
        rangefuse.metric_range, with the camera range, the ground plane and
        the crouch-onset latch this method holds. `range_obs` instead hands
        in a metric range already decided, used as it is. `height_m` is the camera's height
        above the floor at the exposure (telemetry), for the ground-plane
        range. `rear_clear` is True only when a rear sensor reports the rear
        clear; anything else means the aircraft must not back away.
        """
        cfg = self.cfg
        self.seq += 1
        self.crouch_onset = False
        dt_raw = float(dt) if math.isfinite(dt) else 0.0
        dt = clamp(dt_raw, 1e-3, 0.25)
        cam = self.camera_model.for_frame(frame_w, frame_h)

        timed = t_frame is not None and math.isfinite(float(t_frame))
        if self._timed is not None and timed != self._timed:
            self.kf.reset()                  # time bases do not mix
            self._cmd_hist.clear()
            self._cmd_base = 0.0
        self._timed = timed
        if timed:
            now = self._now()
            t_meas = float(t_frame) - cfg.video_latency_s
        else:
            self._clock += clamp(dt_raw, 0.0, 5.0)
            now = t_meas = self._clock

        flags = FLAG_ALT_HOLD
        if armed:
            flags |= FLAG_ARMED
        if lock.state is LockState.LOCKED:
            flags |= FLAG_LOCKED

        self._advance_filter(t_meas)

        box_ok = lock.xyxy is not None and bool(
            np.all(np.isfinite(np.asarray(lock.xyxy, dtype=float))))
        if not lock.commanding or not box_ok:
            self._last_error = (0.0, 0.0, 0.0)
            self.range_m = None
            if lock.state in (LockState.LOST, LockState.SEARCHING):
                # Nothing to follow: HOLD. The companion reads ARM+FAILSAFE
                # as level, hold height, no yaw, and lands after
                # failsafe_land_s (firmware companion.cpp), so any yaw sent
                # here would never reach the airframe. Send what it will do:
                # zero, and record zero in the Smith history.
                flags |= FLAG_FAILSAFE
                self.yaw.reset()
                self.pitch.reset()
                yaw_rate, pitch = 0.0, 0.0
            else:
                yaw_rate, pitch = self.yaw.relax(dt), self.pitch.relax(dt)
            if timed:
                self._record_yaw(now, yaw_rate)
            return Command(
                seq=self.seq, t_ms=self._t_ms(),
                roll=0.0, pitch=pitch,
                yaw_rate=yaw_rate, alt_sp=self.alt_sp, flags=flags)

        # --- attitude and heading at the frame's exposure --------------------
        hist = self._fresh_history(now) if timed else None
        if attitude is not None and not _all_finite(*attitude):
            attitude = None              # a bad sample is no sample
        if hist is not None:
            roll_deg, pitch_deg, _ = hist.at(t_meas)
            if not _all_finite(roll_deg, pitch_deg):
                roll_deg, pitch_deg = 0.0, 0.0
            heading = self._heading_at(t_meas, hist)
            source = "telemetry"
        else:
            roll_deg, pitch_deg = attitude if attitude is not None else (0.0, 0.0)
            heading = self._heading_at(t_meas, None) if timed else 0.0
            source = "model" if timed else "none"
        if source != self.heading_source and self.kf.initialised:
            self.kf.reset()                  # a different world frame
            self.kf.predict_to(t_meas)
        self.heading_source = source
        self.attitude_applied = ((float(roll_deg), float(pitch_deg))
                                 if (hist is not None or attitude is not None)
                                 else (0.0, 0.0))

        # --- the box as angles and range -------------------------
        x1, y1, x2, y2 = (float(v) for v in lock.xyxy)
        if y2 < y1:
            y1, y2 = y2, y1
        u = (x1 + x2) * 0.5
        rays = cam.level_rays([[u, y1], [u, y2], [u, (y1 + y2) * 0.5]],
                              roll_deg, pitch_deg)
        horiz = np.maximum(np.hypot(rays[:, 0], rays[:, 1]), 1e-9)
        tan_e = -rays[:, 2] / horiz
        tan_top, tan_bot = float(max(tan_e[0], tan_e[1])), \
            float(min(tan_e[0], tan_e[1]))
        bearing_c = math.degrees(math.atan2(rays[2, 1], rays[2, 0]))
        elev_mid = math.degrees(math.atan(0.5 * (tan_top + tan_bot)))
        person_h = self.subject_height_m or cfg.person_height_prior_m
        r_meas = range_from_tangents(tan_top, tan_bot, person_h)
        r_meas = clamp(r_meas if math.isfinite(r_meas) else 60.0, 0.3, 60.0)
        b_meas = heading + bearing_c

        # --- metric range cues (review item 16, AA-02) -----------------------
        # The box range assumes an upright person of known height. The ToF
        # zones under the box and the ground plane under the feet do not.
        bottom_lim = frame_h * (1.0 - cfg.mask_bottom_frac) - cfg.edge_margin_px
        feet_visible = max(y1, y2) < bottom_lim
        self.r_box_m = r_meas
        g = None
        if cfg.use_ground_range and feet_visible and height_m is not None \
                and math.isfinite(float(height_m)):
            g = ground_range(tan_bot, float(height_m)
                             + cfg.camera_height_offset_m)
        self.r_ground_m = g.range_m if g is not None else None
        crouched = False
        self.tof_note, self.tof_zones, self.tof_detail = "", 0, ()
        self.crouch_onset = False
        if tof_geometry is not None and range_obs is None:
            track = getattr(lock.track, "track_id", None) \
                if lock.track is not None else None
            if cfg.reset_on_track_change and track is not None \
                    and self._track_id is not None and track != self._track_id:
                self._feet.reset()       # another person, another ratio
            if cfg.feet_check_enabled:
                self.crouch_onset = self._feet.update(t_meas, r_meas,
                                                      self.r_ground_m)
            range_obs, crouched, self.tof_note = metric_range(
                tof_frame, (x1, y1, x2, y2), cam, tof_geometry, r_meas,
                max(cfg.kf_range_rel_std * r_meas, 0.02), self.r_ground_m,
                cfg.tof_gate_margin_m, cfg.posture_ratio, roll_deg, pitch_deg,
                tof_age_s)
            if range_obs is not None:
                self.tof_zones = range_obs.zones
                self.tof_detail = range_obs.detail
        tof = range_obs if (range_obs is not None
                            and math.isfinite(float(range_obs.range_m))
                            and range_obs.range_m > 0.0) else None
        self.r_tof_m = tof.range_m if tof is not None else None
        ref = tof.range_m if tof is not None else self.r_ground_m
        # Box range well over a metric reference: not upright (crouch, sit,
        # fall). No approach and no altitude change while that holds.
        self.posture_upright = not (crouched or (
            ref is not None and r_meas > cfg.posture_ratio * ref))
        if tof is not None:
            r_use, r_std = tof.range_m, max(tof.sigma_m, 0.01)
            src = "camera" if tof.source == "camera" else "tof"
        elif g is not None and g.range_m < r_meas:
            r_use, r_std, src = g.range_m, max(g.sigma_m, 0.02), "ground"
        else:
            r_use = r_meas
            r_std, src = max(cfg.kf_range_rel_std * r_meas, 0.02), "box"
        self.range_source = src

        # --- a new target is a new filter (review item 48, GS-13) ------------
        tid = getattr(lock.track, "track_id", None) \
            if lock.track is not None else None
        if cfg.reset_on_track_change and tid is not None:
            if (self._track_id is not None and tid != self._track_id) or \
                    lock.source == "reacquired":
                self._reset_filter()
            self._track_id = tid

        # --- filter (world bearing, elevation, range) ------------------------
        measured = lock.source != "predicted"
        src_class = "tof" if src == "camera" else src
        self._coast_s = 0.0 if measured else self._coast_s + clamp(dt_raw, 0.0, 1.0)
        kf = self.kf
        vb = ve = 0.0
        if cfg.use_target_kf:
            if measured and _all_finite(b_meas, elev_mid, r_use, r_std):
                pos_std = math.degrees(cfg.kf_angle_std_px / cam.fx)
                if kf.initialised:
                    b_meas = kf.x[0] + wrap180(b_meas - kf.x[0])
                    # A source change steps the range: take it as position.
                    # The camera standing in for the ToF is the same
                    # continuous range, so it does not count as a change.
                    if self._range_src_prev is not None and \
                            src_class != self._range_src_prev:
                        kf.inflate(2, (r_use - kf.x[2]) ** 2)
                    elif cfg.innovation_gate_sigma > 0 and kf.updates >= 5:
                        worst = max(kf.innovation_sigmas(
                            (b_meas, r_use), (pos_std, r_std),
                            channels=(0, 2)))
                        if worst > cfg.innovation_gate_sigma:
                            self._reset_filter()
                kf.update(b_meas, elev_mid, r_use, pos_std=pos_std,
                          h_std=r_std)
                self._range_src_prev = src_class
                if kf.t is None:
                    kf.t = t_meas
            if kf.valid:
                b_est, e_est = kf.centre
                r_est = kf.box_h
                vb, ve = kf.velocity
                rdot = kf.h_rate
            else:
                b_est, e_est, r_est, rdot = b_meas, elev_mid, r_use, 0.0
        else:
            b_est, e_est, r_est = b_meas, elev_mid, r_use
            if self._raw_range_prev is not None and dt_raw > 1e-4:
                a = clamp(dt_raw / (0.1 + dt_raw), 0.0, 1.0)
                self._raw_rdot += a * ((r_use - self._raw_range_prev) / dt_raw
                                       - self._raw_rdot)
            self._raw_range_prev = r_use
            rdot = self._raw_rdot
        r_est = clamp(r_est, 0.3, 60.0)
        rdot = clamp(rdot, -cfg.range_rate_max_mps, cfg.range_rate_max_mps)

        # --- predict to when this command acts --------------------------
        if timed:
            t_eff = now + self._effect_delay()
            horizon = t_eff - t_meas
        else:
            t_eff = None
            horizon = self.lead_time_s
        self.horizon_s = horizon
        lim_b = math.degrees(cfg.lead_max_px / cam.fx)
        lim_e = math.degrees(cfg.lead_max_px / cam.fy)
        lead_b = lead_e = 0.0
        if cfg.use_target_kf and kf.valid and horizon > 0.0:
            lead_b = clamp(vb * horizon, -lim_b, lim_b)
            lead_e = clamp(ve * horizon, -lim_e, lim_e)
        elif not cfg.use_target_kf and lock.velocity is not None \
                and horizon > 0.0:
            # The tracker's velocity is px/FRAME: /dt makes it px/s.
            vx, vy = lock.velocity
            lx = clamp(vx / dt * horizon, -cfg.lead_max_px, cfg.lead_max_px)
            ly = clamp(vy / dt * horizon, -cfg.lead_max_px, cfg.lead_max_px)
            lead_b = math.degrees(lx / cam.fx)
            lead_e = -math.degrees(ly / cam.fy)
        self.lead_px = (math.radians(lead_b) * cam.fx,
                        -math.radians(lead_e) * cam.fy)
        b_pred = b_est + lead_b
        e_pred = e_est + lead_e

        # Yaw error against the heading the aircraft will have when this
        # command acts: Smith predictor on the yaw still owed.
        if timed:
            e_yaw = wrap180(b_pred - self._heading_at(t_eff, hist))
        else:
            e_yaw = wrap180(b_pred - heading)
        # Where that aim point is in this image, for the HUD (the
        # prediction is shifted by the yaw already measured and still owed).
        try:
            px = cam.pixel_from_angles(e_yaw, e_pred, roll_deg, pitch_deg)[0]
            self.aim_px = ((float(px[0]), float(px[1]))
                           if np.all(np.isfinite(px)) else None)
        except Exception:                                  # pragma: no cover
            self.aim_px = None

        # --- vertical: elevation relative to the HORIZON ----------------
        if cfg.aim_elev_deg is not None:
            aim_elev = float(cfg.aim_elev_deg)
        else:
            aim_elev = -math.degrees(math.atan(
                cfg.aim_y_bias * frame_h * 0.5 / cam.fy))
        e_vert = e_pred - aim_elev
        dh = clamp(r_est, 0.3, 30.0) * (
            math.tan(math.radians(clamp(e_pred, -80.0, 80.0)))
            - math.tan(math.radians(aim_elev)))

        # --- identity re-verification schedule -------------------------------
        if lock.source == "face":
            self._face_age_s = 0.0
            self._reverify_for_s = 0.0
            self.reverifying = False
        elif lock.commanding:
            self._face_age_s += dt
        can_reverify = (cfg.reverify_enabled and cfg.use_metric_standoff
                        and bool(self.subject_height_m))
        if can_reverify and not self.reverifying \
                and self._face_age_s > cfg.reverify_after_s:
            self.reverifying = True
            self._reverify_for_s = 0.0
        if self.reverifying:
            self._reverify_for_s += dt
            if self._reverify_for_s > cfg.reverify_give_up_s:
                self.reverifying = False
                self._face_age_s = 0.0
        # Never nearer than the keep-out, whatever a profile says (GS-08).
        floor_m = max(1.5, cfg.keepout_m)
        self.standoff_used_m = max(floor_m, cfg.reverify_standoff_m
                                   if self.reverifying else cfg.standoff_m)

        # --- range setpoint, metres ---------------------------------------
        metric = cfg.use_metric_standoff and (
            bool(self.subject_height_m) or not self.legacy_lens)
        if metric:
            r_set = self.standoff_used_m
            self.range_m = r_est
        else:
            # Legacy desk path: the standoff is where the box would fill
            # target_height_frac of the frame, expressed as a range through
            # the same prior so the law is still linear in metres.
            r_set = person_h * cam.fy / max(cfg.target_height_frac * frame_h,
                                            1.0)
            self.range_m = None
        self.range_est_m = r_est
        self.range_rate_mps = rdot
        e_range = clamp(r_est - r_set, -10.0, 10.0)

        self._last_error = (e_yaw, e_range, e_vert)

        # While coasting on a prediction, fade the command out (seconds).
        scale = 1.0
        if lock.source == "predicted" and self._coast_s > 0.0:
            scale = math.exp(-self._coast_s / max(cfg.coast_decay_tau_s, 1e-3))
        self.coast_scale = scale

        # A box clipped by the top or bottom edge reads SHORT, so the range
        # loop thinks the subject is farther than it is: while
        # clipped, never approach.
        ox1, oy1, ox2, oy2 = (float(v) for v in lock.xyxy)
        if oy2 < oy1:
            oy1, oy2 = oy2, oy1
        self.vertical_valid = (oy1 > cfg.edge_margin_px and
                               oy2 < frame_h - cfg.edge_margin_px)
        clipped_v = not self.vertical_valid

        yaw_rate = self.yaw.step(e_yaw, dt, scale)

        inhibit = not cam.calibrated
        if inhibit:
            pitch_target = 0.0
        else:
            pitch_target = (cfg.range_kp_deg_per_m
                            * shift_deadband(e_range, cfg.range_deadband_m)
                            + cfg.range_kd_deg_per_mps * rdot) * scale
            if clipped_v or not self.posture_upright:
                pitch_target = min(pitch_target, 0.0)
            if self.crouch_onset:
                pitch_target = min(pitch_target, 0.0)
        # Keep-out on the range used (AA-02): no approach inside keepout_m;
        # inside backoff_m back away, but only with the rear known clear.
        self.keepout = r_est < cfg.keepout_m
        if self.keepout:
            pitch_target = min(pitch_target, 0.0)
        if r_est < cfg.backoff_m and rear_clear is True and not inhibit:
            pitch_target = min(pitch_target, cfg.backoff_pitch_deg)
        pitch_target = clamp(pitch_target, -cfg.pitch_max, cfg.pitch_max)
        # No blind reverse (CB-02, AA-08): nose-up only to brake, within
        # reverse_brake_s of the last nose-down command, unless the rear is
        # known clear.
        self.reverse_inhibited = False
        if cfg.no_blind_reverse and rear_clear is not True and \
                pitch_target < 0.0 and \
                now - self._last_nose_down_t > cfg.reverse_brake_s + 1e-9:
            pitch_target = 0.0
            self.reverse_inhibited = True
        pitch = self.pitch.drive(pitch_target, dt)
        if clipped_v or inhibit or self.keepout or self.crouch_onset \
                or not self.posture_upright:
            pitch = min(pitch, 0.0)        # +pitch is nose down, toward them
        if self.reverse_inhibited:
            pitch = max(pitch, 0.0)
        if pitch > 0.05:
            self._last_nose_down_t = now

        # --- altitude: rate-limited integration into the ToF setpoint -------
        # Only on a vertically complete box (tested on the ORIGINAL box: the
        # clip is a fact about the image), and not on an uncalibrated tilt.
        if self.vertical_valid and not inhibit and self.posture_upright \
                and _all_finite(dh, scale):
            e_alt = shift_deadband(dh, cfg.alt_deadband_m)
            alt_rate = clamp(cfg.alt_kp_per_s * e_alt * scale,
                             -cfg.alt_max_rate, cfg.alt_max_rate)
            step = clamp(alt_rate * dt, -cfg.slew_alt_per_s * dt,
                         cfg.slew_alt_per_s * dt)
            lo, hi = self._alt_limits()
            self.alt_sp = clamp(self.alt_sp + step, lo, hi)

        if timed:
            self._record_yaw(now, yaw_rate)

        return Command(
            seq=self.seq, t_ms=self._t_ms(),
            roll=0.0, pitch=pitch, yaw_rate=yaw_rate,
            alt_sp=self.alt_sp, flags=flags)
