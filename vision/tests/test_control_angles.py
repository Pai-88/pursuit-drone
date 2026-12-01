"""The controller works in angles through the real lens and tilt.


Scenes are rendered through the same CameraModel the controller uses: a
1.75 m person at a known horizontal range and camera height, projected
through a 125 deg fisheye mounted 18 deg up. What the controller recovers
(range, altitude response) is checked against that ground truth.
"""
from __future__ import annotations

import logging
import math
import os

import numpy as np
import pytest

from pursuit.config import CameraConfig, ControlConfig
from pursuit.control import FollowController
from pursuit.geometry import CameraModel
from pursuit.lock import LockResult, LockState

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C04 = os.path.join(HERE, "configs", "c04_uncalibrated.yaml")
W, H = 640, 480
DT = 1.0 / 30.0
PERSON = 1.75


def c04(calibrated=True, tilt=18.0):
    cam = CameraModel.from_yaml(C04)
    cam.calibrated = calibrated
    cam.tilt_deg = tilt
    return cam


def person_box(cam, r, bearing=0.0, cam_h=1.2, roll=0.0, pitch=0.0):
    e_head = math.degrees(math.atan((PERSON - cam_h) / r))
    e_feet = math.degrees(math.atan(-cam_h / r))
    top = cam.pixel_from_angles(bearing, e_head, roll, pitch)[0]
    bot = cam.pixel_from_angles(bearing, e_feet, roll, pitch)[0]
    u = 0.5 * (top[0] + bot[0])
    return np.array([u - 20, top[1], u + 20, bot[1]], dtype=np.float32)


def locked(box, source="face"):
    return LockResult(LockState.LOCKED, xyxy=box, confidence=0.9,
                      source=source, target_name="t", commanding=True)


def run(ctl, box, n=60, **kw):
    cmd = None
    for _ in range(n):
        cmd = ctl.update(locked(box), W, H, DT, **kw)
    return cmd


def cfg(**over):
    base = dict(reverify_enabled=False)
    base.update(over)
    return ControlConfig(**base)


# ------------------------------------------------------------------ range --
@pytest.mark.parametrize("r", [2.0, 3.0, 5.0, 8.0])
def test_range_is_right_through_a_tilted_fisheye(r):
    cam = c04()
    ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    run(ctl, person_box(cam, r), n=20)
    assert ctl.range_m == pytest.approx(r, rel=0.03)


def test_the_old_65deg_pinhole_misreads_the_same_pixels():
    """The bug as reported: the 65 deg model's focal length is far too long
    for the C04, so it over-reads range and flies in until its reading says
    3 m, which is well under 2 m in reality."""
    cam = c04()

    def old_reading(r):
        old = FollowController(cfg(), CameraConfig(hfov_deg=65.0),
                               subject_height_m=PERSON)
        run(old, person_box(cam, r), n=20)
        return old.range_m

    assert old_reading(3.0) > 4.5
    true = np.linspace(0.8, 3.0, 45)
    settle = true[np.argmin([abs(old_reading(r) - 3.0) for r in true])]
    assert settle < 2.0, f"old model settles at {settle:.2f} m"


def test_standoff_is_held_at_three_metres():
    cam = c04()
    at = FollowController(cfg(standoff_m=3.0), cam, subject_height_m=PERSON)
    assert abs(run(at, person_box(cam, 3.0)).pitch) < 1.0
    close = FollowController(cfg(standoff_m=3.0), cam,
                             subject_height_m=PERSON)
    # Backing away needs the rear known clear (review item 17).
    assert run(close, person_box(cam, 1.2)).pitch >= 0.0
    close = FollowController(cfg(standoff_m=3.0), cam,
                             subject_height_m=PERSON)
    assert run(close, person_box(cam, 1.2), rear_clear=True).pitch < -3.0
    far = FollowController(cfg(standoff_m=3.0), cam, subject_height_m=PERSON)
    assert run(far, person_box(cam, 5.0)).pitch > 3.0


def test_with_a_profile_and_no_enrolled_height_the_prior_gives_metres():
    cam = c04()
    ctl = FollowController(cfg(person_height_prior_m=PERSON), cam)
    run(ctl, person_box(cam, 4.0), n=20)
    assert ctl.range_m == pytest.approx(4.0, rel=0.03)


# --------------------------------------------------------------- altitude --
def _aim(cam_model):
    """The elevation the altitude law aims the body centre at."""
    c = ControlConfig()
    if c.aim_elev_deg is not None:
        return float(c.aim_elev_deg)
    cam = cam_model.for_frame(W, H)
    return -math.degrees(math.atan(c.aim_y_bias * H * 0.5 / cam.fy))


def test_correctly_framed_subject_holds_altitude_despite_the_uptilt():
    """The floor-pinning bug: with 18 deg of uptilt a well-framed subject sits
    far BELOW the image centre. The old law centred them in the image and so
    descended; measured from the horizon it holds."""
    cam = c04()
    r = 3.0
    aim = _aim(cam)
    cam_h = PERSON / 2 - r * math.tan(math.radians(aim))
    box = person_box(cam, r, cam_h=cam_h)
    # About 11 deg below the image centre with the +7 deg aim (calc).
    assert (box[1] + box[3]) / 2 > H / 2 + 40, "scene does not show the bug"
    ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    start = ctl.alt_sp
    cmd = run(ctl, box, n=120)
    assert cmd.alt_sp == pytest.approx(start, abs=0.02)


def test_subject_centred_in_a_tilted_image_means_climb():
    cam = c04()
    # Centre of the image is 18 deg above the horizon: the subject's middle
    # is up there only if the aircraft is well below them.
    r = 3.0
    cam_h = PERSON / 2 - r * math.tan(math.radians(18.0))
    ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    start = ctl.alt_sp
    cmd = run(ctl, person_box(cam, r, cam_h=max(cam_h, 0.05)), n=60)
    # It climbs, here all the way to the companion's ceiling.
    assert cmd.alt_sp > start + 0.15
    assert cmd.alt_sp <= ctl.cfg.alt_ceiling_m + 1e-9


def test_nose_down_chase_is_compensated_through_the_lens():
    cam = c04()
    r = 3.0
    aim = _aim(cam)
    cam_h = PERSON / 2 - r * math.tan(math.radians(aim))
    box = person_box(cam, r, cam_h=cam_h, pitch=10.0)   # aircraft nose down
    comp = FollowController(cfg(), cam, subject_height_m=PERSON)
    raw = FollowController(cfg(), cam, subject_height_m=PERSON)
    start = comp.alt_sp
    for _ in range(90):
        comp.update(locked(box), W, H, DT, attitude=(0.0, 10.0))
        raw.update(locked(box), W, H, DT)
    assert comp.alt_sp == pytest.approx(start, abs=0.02)
    assert raw.alt_sp > start + 0.1, "scene does not reproduce the coupling"


def test_bearing_drives_yaw_on_the_fisheye():
    cam = c04()
    ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    run(ctl, person_box(cam, 3.0, bearing=20.0), n=5)
    assert ctl.errors[0] == pytest.approx(20.0, abs=1.0)
    left = FollowController(cfg(), cam, subject_height_m=PERSON)
    assert run(left, person_box(cam, 3.0, bearing=-20.0)).yaw_rate < -10.0


# ------------------------------------------------------- uncalibrated gate --
def test_uncalibrated_profile_tracks_yaw_only_and_says_why(caplog):
    cam = CameraModel.from_yaml(C04)
    assert not cam.calibrated
    with caplog.at_level(logging.WARNING, logger="pursuit.control"):
        ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    assert ctl.follow_inhibited and "not calibrated" in ctl.follow_inhibited
    assert any("FOLLOW refused" in r.getMessage() for r in caplog.records)
    start = ctl.alt_sp
    far_right = person_box(cam, 7.0, bearing=25.0, cam_h=0.3)
    for _ in range(60):
        cmd = ctl.update(locked(far_right), W, H, DT)
        assert cmd.pitch <= 0.0, "pitched toward the target on a nominal lens"
    assert cmd.pitch == 0.0
    assert cmd.yaw_rate > 10.0, "yaw-only tracking must still work"
    assert cmd.alt_sp == start


def test_calibrated_profile_is_not_gated():
    cam = c04(calibrated=True)
    ctl = FollowController(cfg(), cam, subject_height_m=PERSON)
    assert ctl.follow_inhibited is None
    assert run(ctl, person_box(cam, 7.0)).pitch > 3.0
