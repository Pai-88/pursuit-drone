"""Front ToF range under the box, the ground-plane range, and the rules the
follow law applies on them (review items 16, 17, 42, 48, 85)."""
from __future__ import annotations

import math
import os
import re

import numpy as np
import pytest

from pursuit.config import Config, ControlConfig
from pursuit.control import FollowController
from pursuit.geometry import CameraModel
from pursuit.lock import LockResult, LockState
from pursuit.protocol import (TOF_COLS, TOF_ROWS, TOF_ZONES, ZONE_BLIND,
                              ZONE_FLOOR, ZONE_NO_RETURN, ZONE_VALID,
                              TofFrame, Zone)
from pursuit.rangefuse import (TOF_FRONT_TURNS_CW, RangeObs, TofConfig,
                               TofGeometry, driver_zone_to_wire, ground_range,
                               tof_range)

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.join(VISION, "configs", "gc4653_portrait.yaml")
W, H = 180, 320
PERSON = 1.75
DT = 1 / 30


def cam_model(tilt=0.0, calibrated=True):
    m = CameraModel.from_yaml(PROFILE)
    m = CameraModel(K=m.K, D=None, width=m.width, height=m.height,
                    tilt_deg=tilt, calibrated=calibrated, name="test")
    return m


def person_box(cam, r, cam_h=0.8, height=PERSON, bearing=0.0, top=None):
    """xyxy of an upright person r metres ahead on the detection channel."""
    c = cam.for_frame(W, H)
    top_h = height if top is None else top
    pts = c.pixel_from_angles(
        [bearing, bearing],
        [math.degrees(math.atan((top_h - cam_h) / r)),
         math.degrees(math.atan(-cam_h / r))])
    half_w = 0.22 * c.fx / r
    u = float(pts[0][0])
    return np.array([u - half_w, pts[0][1], u + half_w, pts[1][1]], np.float32)


def tof_frame(r_person, box, cam, wall=5.0, floor_rows=(TOF_ROWS - 1,),
              cover=0.25, sub=8):
    """The sensor's zones (4 x 4) looking at a person in front of a wall: a
    zone reports the person when the box covers at least `cover` of it (the
    nearer target wins the zone), the wall otherwise, the floor in the
    bottom row. In 4 x 4 a person 3 m away fills about a third of the two
    middle columns and covers no zone centre, so the coverage is sampled on
    sub x sub rays a zone through the same camera, not at the centre."""
    fine = TofGeometry(TofConfig(rows=TOF_ROWS * sub, cols=TOF_COLS * sub))
    px = fine.pixels(cam.for_frame(W, H))
    zones = []
    for r in range(TOF_ROWS):
        for k in range(TOF_COLS):
            cell = px[r * sub:(r + 1) * sub, k * sub:(k + 1) * sub]
            covered = float(np.mean((cell[..., 0] >= box[0])
                                    & (cell[..., 0] <= box[2])
                                    & (cell[..., 1] >= box[1])
                                    & (cell[..., 1] <= box[3])))
            if r in floor_rows:
                zones.append(Zone(ZONE_FLOOR, 900))
            elif covered >= cover:
                zones.append(Zone(ZONE_VALID, int(r_person * 1000)))
            else:
                zones.append(Zone(ZONE_VALID, int(wall * 1000)))
    return TofFrame(front=tuple(zones))


def locked(box, tid=1):
    from types import SimpleNamespace
    return LockResult(LockState.LOCKED, track=SimpleNamespace(track_id=tid),
                      xyxy=np.asarray(box, np.float32), confidence=0.9,
                      source="face", commanding=True)


def ctl(**kw):
    base = dict(reverify_enabled=False)
    base.update(kw)
    return FollowController(ControlConfig(**base), cam_model(),
                            subject_height_m=PERSON)


def run(c, box, n=60, **kw):
    cmd = None
    for _ in range(n):
        cmd = c.update(locked(box), W, H, DT, **kw)
    return cmd


# ------------------------------------------------------------- geometry --
def test_zone_grid_is_symmetric_and_projects_into_the_portrait_view():
    g = TofGeometry()
    d = g.dirs
    assert np.allclose(d[:, :, 1], -d[:, ::-1, 1])        # left-right
    assert np.allclose(d[:, :, 2], -d[::-1, :, 2])        # top-bottom
    assert d[0, 0, 1] < 0 and d[0, 0, 2] < 0              # top left = up left
    px = g.pixels(cam_model().for_frame(W, H))
    assert np.all(np.isfinite(px))
    # 45 deg square inside 51 x 81 deg: every zone centre is in the frame
    assert d.shape[:2] == (TOF_ROWS, TOF_COLS) == (4, 4)
    assert px[..., 0].min() > 0 and px[..., 0].max() < W
    mid = slice(TOF_ROWS // 2 - 1, TOF_ROWS // 2 + 1)    # the middle 2 x 2
    assert abs(px[mid, mid, 0].mean() - W / 2) < 2
    assert abs(px[mid, mid, 1].mean() - H / 2) < 2


def test_turn_constant_matches_the_firmware():
    path = os.path.join(os.path.dirname(VISION), "firmware", "src",
                        "companion", "tof.h")
    with open(path, encoding="utf-8") as f:
        found = re.findall(r"TOF_FRONT_TURNS_CW\s*=\s*(\d+)\s*;", f.read())
    assert found == [str(TOF_FRONT_TURNS_CW)]


def test_driver_to_wire_table_for_the_r4_mount():
    assert [driver_zone_to_wire(i) for i in range(TOF_ZONES)] == [
        12, 8, 4, 0, 13, 9, 5, 1, 14, 10, 6, 2, 15, 11, 7, 3]
    assert [driver_zone_to_wire(i, 0) for i in range(TOF_ZONES)] \
        == list(range(TOF_ZONES))


@pytest.mark.parametrize("zones, axis, sign", [
    ((3, 7, 11, 15), 2, -1),       # up: body z is down
    ((0, 4, 8, 12), 2, 1),         # down
    ((0, 1, 2, 3), 1, -1),         # left: body y is right
    ((12, 13, 14, 15), 1, 1),      # right
])
def test_driver_zones_point_up_down_left_right(zones, axis, sign):
    dirs = TofGeometry().dirs.reshape(-1, 3)
    tangent = dirs[:, axis] / dirs[:, 0]      # the grid is flat: one value per row
    outer = float(np.max(np.abs(tangent)))
    for z in zones:
        assert sign * tangent[driver_zone_to_wire(z)] \
            == pytest.approx(outer, rel=1e-6)


def test_tof_range_reads_the_person_not_the_wall():
    cam = cam_model()
    box = person_box(cam, 3.0)
    f = tof_frame(3.0, box, cam)
    obs, why = tof_range(f, box, cam.for_frame(W, H), TofGeometry())
    assert why == "" and obs.source == "tof" and obs.zones >= 1
    assert obs.range_m == pytest.approx(3.0, rel=0.02)
    assert 0.01 < obs.sigma_m < 0.06


def test_an_object_in_front_reads_short_and_stale_or_absent_reads_nothing():
    cam = cam_model()
    c = cam.for_frame(W, H)
    box = person_box(cam, 3.0)
    f = tof_frame(3.0, box, cam)
    zones = list(f.front)
    used, _ = tof_range(f, box, c, TofGeometry())
    r0, k0, _ = used.detail[0]
    zones[r0 * TOF_COLS + k0] = Zone(ZONE_VALID, 1200)     # a chair between
    obs, _ = tof_range(TofFrame(front=tuple(zones)), box, c, TofGeometry())
    assert obs.range_m < 1.5                               # holds back
    blind = TofFrame(front=tuple(Zone(ZONE_BLIND, 0)
                                 for _ in range(TOF_ZONES)))
    assert tof_range(blind, box, c, TofGeometry())[0] is None
    nothing = TofFrame(front=tuple(Zone(ZONE_NO_RETURN, 1500)
                                   for _ in range(TOF_ZONES)))
    assert tof_range(nothing, box, c, TofGeometry())[0] is None
    assert tof_range(f, box, c, TofGeometry(), age_s=0.3)[0] is None
    assert tof_range(None, box, c, TofGeometry())[0] is None


def test_ground_plane_range():
    g = ground_range(-0.8 / 3.0, 0.8)
    assert g.range_m == pytest.approx(3.0)
    assert ground_range(0.1, 0.8) is None                  # feet above horizon
    assert ground_range(-0.3, 0.0) is None                 # no height


# -------------------------------------------------------- follow law -----
def test_crouching_person_with_tof_is_not_pulled_in():
    """Review item 16: a crouch halves the box, the box range doubles, and
    the old law closed in. With the ToF under the box the range stays 3 m
    and the posture rule refuses any approach."""
    cam = cam_model()
    crouch = person_box(cam, 3.0, height=PERSON, top=0.9)
    f = tof_frame(3.0, crouch, cam)
    obs, _ = tof_range(f, crouch, cam.for_frame(W, H), TofGeometry())
    c = ctl()
    cmd = run(c, crouch, range_obs=obs)
    assert c.range_source == "tof"
    assert c.range_est_m == pytest.approx(3.0, rel=0.05)
    assert not c.posture_upright
    assert cmd.pitch <= 0.0
    # The old behaviour, box range only: reads about 5.8 m and approaches.
    old = ctl(use_ground_range=False)
    cmd_old = run(old, crouch)
    assert old.range_est_m > 5.0 and cmd_old.pitch > 3.0


def test_ground_plane_range_catches_the_crouch_without_tof():
    cam = cam_model()
    crouch = person_box(cam, 3.0, top=0.9)
    c = ctl()
    cmd = run(c, crouch, height_m=0.8)
    assert c.range_source == "ground"
    assert c.range_est_m == pytest.approx(3.0, rel=0.05)
    assert not c.posture_upright and cmd.pitch <= 0.0


def test_keep_out_and_backing_only_with_a_clear_rear():
    cam = cam_model()
    near = person_box(cam, 1.3)
    obs = RangeObs(1.1, 0.03, "tof", 4)
    hold = ctl(standoff_m=3.0)
    cmd = run(hold, near, range_obs=obs)
    assert hold.keepout and cmd.pitch == 0.0 and hold.reverse_inhibited
    back = ctl(standoff_m=3.0)
    cmd = run(back, near, range_obs=obs, rear_clear=True)
    assert cmd.pitch <= ControlConfig().backoff_pitch_deg + 1e-6
    # no profile can put the standoff inside the keep-out
    with pytest.raises(ValueError):
        Config().apply({"control": {"standoff_m": 0.8}})


def test_braking_is_allowed_after_a_nose_down_command():
    """No blind reverse, but nose-up just after nose-down is braking."""
    cam = cam_model()
    c = ctl()
    run(c, person_box(cam, 4.5), n=40)                     # approaching
    assert c._last_nose_down_t > -math.inf
    cmd = c.update(locked(person_box(cam, 2.4)), W, H, DT)
    assert cmd.pitch < c.pitch.output + 1e-9               # may go nose-up
    for _ in range(60):                                    # > 1 s later
        cmd = c.update(locked(person_box(cam, 2.4)), W, H, DT)
    assert cmd.pitch >= 0.0 and c.reverse_inhibited


def test_target_change_resets_the_filter():
    """Review item 48: a 30 deg, 2 m swap is not read as 100 deg/s."""
    cam = cam_model()
    c = ctl()
    a = person_box(cam, 3.0, bearing=-15.0)
    b = person_box(cam, 5.0, bearing=15.0)
    for _ in range(45):
        c.update(locked(a, tid=1), W, H, DT)
    resets = c.filter_resets
    cmd = c.update(locked(b, tid=2), W, H, DT)
    assert c.filter_resets == resets + 1
    assert abs(c.range_rate_mps) < 0.5
    assert abs(cmd.pitch) < 6.0


def test_altitude_seed_is_bumpless():
    c = ctl()
    c.alt_sp = 1.0
    c.seed_altitude(0.52)
    assert c.alt_sp == pytest.approx(0.52)
    c.seed_altitude(5.0)
    assert c.alt_sp == pytest.approx(ControlConfig().alt_ceiling_m)
    c.seed_altitude(float("nan"))
    assert c.alt_sp == pytest.approx(ControlConfig().alt_ceiling_m)


def test_the_aim_puts_the_follow_height_under_the_ceiling():
    """Review item 20: aim +7 deg holds about 0.5 m at 3 m."""
    cam = cam_model()
    c = ctl()
    cam_h = 0.875 - 3.0 * math.tan(math.radians(7.0))
    box = person_box(cam, 3.0, cam_h=cam_h)
    start = c.alt_sp = 0.5
    cmd = run(c, box, n=90)
    assert cmd.alt_sp == pytest.approx(start, abs=0.06)
    assert cmd.alt_sp < ControlConfig().alt_ceiling_m


def test_profile_values_are_typed_and_bounded():
    cfg = Config()
    cfg.apply({"control": {"standoff_m": "3.5", "use_ground_range": "false"},
               "link": {"send_hz": 30}})
    assert cfg.control.standoff_m == 3.5
    assert cfg.control.use_ground_range is False
    for bad in ({"link": {"send_hz": 2}}, {"control": {"pitch_max": 20}},
                {"control": {"standoff_m": "near"}},
                {"lock": {"lock_frames": 2.5}}):
        with pytest.raises(ValueError):
            Config().apply(bad)
    assert "control.standoff_m = 3.5" in cfg.non_defaults()
