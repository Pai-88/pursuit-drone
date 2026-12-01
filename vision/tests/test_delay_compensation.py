"""Time is real, delay is predicted.


The controller's clock is patched so every timing is exact. A fake link
supplies the telemetry history and the one-way latency the real DroneLink
would.
"""
from __future__ import annotations

import math
from collections import deque

import numpy as np
import pytest

import pursuit.control as control_mod
from pursuit.config import ControlConfig
from pursuit.control import FollowController
from pursuit.geometry import AttitudeHistory, CameraModel
from pursuit.lock import LockResult, LockState

W, H = 640, 480
DT = 1.0 / 30.0
PERSON = 1.75


def cam(tilt=0.0):
    K = np.array([[293.3, 0, 320.0], [0, 293.3, 240.0], [0, 0, 1.0]])
    return CameraModel(K=K, D=np.zeros(4), width=W, height=H, tilt_deg=tilt,
                       calibrated=True, name="test")


class FakeLink:
    enabled = True

    def __init__(self, one_way=0.010):
        self.attitude_history = AttitudeHistory(span_s=5.0)
        self.one_way_s = one_way


class Clock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(control_mod.time, "monotonic", c)
    return c


def box_at(c, bearing, r=3.0, cam_h=1.0, roll=0.0, pitch=0.0):
    e_head = math.degrees(math.atan((PERSON - cam_h) / r))
    e_feet = math.degrees(math.atan(-cam_h / r))
    top = c.pixel_from_angles(bearing, e_head, roll, pitch)[0]
    bot = c.pixel_from_angles(bearing, e_feet, roll, pitch)[0]
    u = 0.5 * (top[0] + bot[0])
    return np.array([u - 20, top[1], u + 20, bot[1]], dtype=np.float32)


def locked(box):
    return LockResult(LockState.LOCKED, xyxy=box, confidence=0.9,
                      source="face", target_name="t", commanding=True)


def make(link=None, **over):
    base = dict(reverify_enabled=False)
    base.update(over)
    ctl = FollowController(ControlConfig(**base), cam(),
                           subject_height_m=PERSON)
    if link is not None:
        ctl.attach_link(link)
    return ctl


# --------------------------------------------------------- interpolation --
def test_attitude_is_taken_at_exposure_not_from_the_newest_packet(clock):
    """The aircraft starts pitching 50 ms after the frame was exposed. The
    newest telemetry says 10 deg nose down; the frame was taken level."""
    link = FakeLink()
    h = link.attitude_history
    for i in range(60):                       # 1.2 s of telemetry at 50 Hz
        t = clock.t - 1.2 + 0.02 * i
        pitch = 0.0 if t < clock.t - 0.08 else 10.0
        h.add(t, 0.0, pitch, 0.0)
    ctl = make(link)
    lat = ctl.cfg.video_latency_s
    t_exposure = clock.t - 0.13
    ctl.update(locked(box_at(cam(), 0.0)), W, H, DT,
               t_frame=t_exposure + lat)
    assert ctl.attitude_applied == pytest.approx((0.0, 0.0), abs=1e-6)
    assert ctl.heading_source == "telemetry"
    assert ctl.range_m == pytest.approx(3.0, rel=0.02)


def test_horizon_is_frame_age_plus_link_plus_fc(clock):
    link = FakeLink(one_way=0.012)
    link.attitude_history.add(clock.t - 0.02, 0, 0, 0)
    ctl = make(link)
    ctl.update(locked(box_at(cam(), 5.0)), W, H, DT, t_frame=clock.t - 0.050)
    want = 0.050 + ctl.cfg.video_latency_s + 0.012 + ctl.cfg.fc_response_s
    assert ctl.horizon_s == pytest.approx(want, abs=1e-9)


# -------------------------------------------------- world-frame filtering --
def _yawing_run(ctl, clock, link, timed, rate=30.0, frames=45):
    """Aircraft yawing right at `rate`, subject standing still at world
    bearing 0. Frames arrive every DT; telemetry runs at 50 Hz."""
    c = cam()
    lat = ctl.cfg.video_latency_s
    t0 = clock.t
    t_tel = clock.t - 0.5
    for _ in range(frames):
        clock.t += DT
        while t_tel < clock.t - 0.025:          # history up to ~25 ms ago
            t_tel += 0.02
            if link is not None:
                link.attitude_history.add(t_tel, 0.0, 0.0,
                                          rate * (t_tel - t0))
        t_exposure = clock.t - 0.04             # exposed 40 ms ago
        box = box_at(c, 0.0 - rate * (t_exposure - t0))
        ctl.update(locked(box), W, H, DT,
                   t_frame=(t_exposure + lat) if timed else None)
    return ctl


def test_own_yaw_is_not_read_as_subject_motion(clock):
    link = FakeLink()
    ctl = _yawing_run(make(link), clock, link, timed=True)
    assert abs(ctl.kf.velocity[0]) < 3.0, \
        f"subject appears to move {ctl.kf.velocity[0]:.1f} deg/s"
    # Untimed (legacy) the filter sits in the turning camera frame and sees
    # the whole yaw rate as motion: this is what the derotation removes.
    clock.t = 100.0
    legacy = _yawing_run(make(), clock, None, timed=False)
    assert legacy.kf.velocity[0] == pytest.approx(-30.0, abs=6.0)


def test_smith_predictor_subtracts_the_yaw_still_owed(clock):
    """Telemetry still shows heading 0, but 40 deg/s has been commanded for
    the last half second. By the time this command acts the aircraft will
    have turned through what was commanded up to now: subtract it."""
    link = FakeLink(one_way=0.010)
    for i in range(30):
        link.attitude_history.add(clock.t - 0.6 + 0.02 * i, 0.0, 0.0, 0.0)
    t_s = link.attitude_history.newest[0]
    ctl = make(link)
    ctl._timed = True
    ctl._cmd_hist = deque([(clock.t - 0.5, 40.0)])
    lat = ctl.cfg.video_latency_s
    ctl.update(locked(box_at(cam(), 20.0)), W, H, DT,
               t_frame=t_s - 0.01 + lat)
    d = 0.010 + ctl.cfg.fc_response_s
    t_eff = clock.t + d
    owed = 40.0 * ((t_eff - d) - max(t_s - d, clock.t - 0.5))
    assert ctl.errors[0] == pytest.approx(20.0 - owed, abs=0.6)
    assert owed > 5.0


def test_without_telemetry_the_command_model_still_derotates(clock):
    """Link down: the heading is dead-reckoned from the commands sent."""
    ctl = make()                               # no link at all
    lat = ctl.cfg.video_latency_s
    c = cam()
    # Subject still at world bearing 15; the controller turns toward it and
    # the frames show the turn its own commands produced (delay d).
    heading = 0.0
    d = ctl._effect_delay()
    hist = []
    for _ in range(60):
        clock.t += DT
        t_exposure = clock.t - 0.04
        # true heading at exposure from the commands issued before t-d
        heading = sum(w * max(0.0, min(t_exposure - d, t1) - t0)
                      for (t0, t1, w) in hist)
        box = box_at(c, 15.0 - heading)
        cmd = ctl.update(locked(box), W, H, DT, t_frame=t_exposure + lat)
        if hist:
            hist[-1] = (hist[-1][0], clock.t, hist[-1][2])
        hist.append((clock.t, math.inf, cmd.yaw_rate))
    assert ctl.heading_source == "model"
    assert abs(ctl.kf.velocity[0]) < 4.0
    assert abs(ctl.errors[0]) < 3.0


# ---------------------------------------------- gaps in measurement --
def test_a_gap_of_non_commanding_frames_does_not_inflate_velocity():
    """The filter was not predicted on non-commanding frames, so
    the first measurement after a gap was read as one frame's motion."""
    ctl = make()
    c = cam()
    rate = 10.0                                   # deg/s across the frame
    b = -15.0
    lost = LockResult(LockState.COASTING, commanding=False)
    for i in range(30):
        ctl.update(locked(box_at(c, b)), W, H, DT)
        b += rate * DT
    for _ in range(10):                           # 0.33 s not commanding
        ctl.update(lost, W, H, DT)
        b += rate * DT
    for _ in range(2):
        ctl.update(locked(box_at(c, b)), W, H, DT)
        b += rate * DT
    assert ctl.kf.velocity[0] == pytest.approx(rate, rel=0.15), \
        f"velocity {ctl.kf.velocity[0]:.1f} after the gap, truth {rate}"


# -------------------------------------------- coast fade in seconds --
@pytest.mark.parametrize("fps", [15, 30, 60])
def test_coast_fade_is_per_second_not_per_frame(fps):
    """The same 0.4 s coast fades the command by the same factor
    whatever the frame rate."""
    ctl = make()
    dt = 1.0 / fps
    box = box_at(cam(), 20.0)
    for _ in range(fps):
        ctl.update(locked(box), W, H, dt)
    pred = LockResult(LockState.COASTING, xyxy=box, confidence=0.5,
                      source="predicted", miss_frames=1, commanding=True)
    for _ in range(int(round(0.4 * fps))):
        ctl.update(pred, W, H, dt)
    want = math.exp(-0.4 / ctl.cfg.coast_decay_tau_s)
    assert ctl.coast_scale == pytest.approx(want, rel=1e-6)


def test_no_frame_counted_constants_remain_in_the_filter_config():
    cfg = ControlConfig()
    assert not hasattr(cfg, "coast_decay"), "per-frame decay is back"
    kf = make()._new_filter()
    assert kf.max_coast_s == pytest.approx(1.0)


def test_untimed_update_is_the_legacy_behaviour():
    """t_frame=None: no telemetry lookup, fixed lead, no history kept."""
    ctl = make(FakeLink())
    ctl.update(locked(box_at(cam(), 5.0)), W, H, DT)
    assert ctl.heading_source == "none"
    assert ctl.horizon_s == pytest.approx(ctl.cfg.lead_time_s)
    assert len(ctl._cmd_hist) == 0
