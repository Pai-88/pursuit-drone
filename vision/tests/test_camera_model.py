"""Camera profiles, fisheye rays and attitude history.

"""
from __future__ import annotations

import math
import os

import numpy as np
import pytest

from pursuit.config import CameraConfig, Config
from pursuit.geometry import (AttitudeHistory, CameraModel, _R_body_cam,
                              level_point)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C04 = os.path.join(HERE, "configs", "c04_uncalibrated.yaml")


def fisheye(tilt=18.0, calibrated=True, D=(0.0, 0.0, 0.0, 0.0)):
    K = np.array([[293.3, 0, 320.0], [0, 293.3, 240.0], [0, 0, 1.0]])
    return CameraModel(K=K, D=np.array(D, float), width=640, height=480,
                       tilt_deg=tilt, calibrated=calibrated, name="test")


def write_profile(tmp_path, **over):
    import yaml
    data = dict(name="t", model="fisheye", width=640, height=480,
                K=[[290.0, 0, 321.0], [0, 291.0, 239.0], [0, 0, 1]],
                D=[0.01, -0.002, 0.0, 0.0], tilt_deg=17.0, calibrated=True)
    data.update(over)
    p = tmp_path / "cam.yaml"
    p.write_text(yaml.safe_dump(data))
    return str(p)


# ------------------------------------------------------------- profiles --
def test_shipped_c04_profile_loads_and_says_uncalibrated():
    cam = CameraModel.from_yaml(C04)
    assert cam.is_fisheye and not cam.calibrated
    assert 15.0 <= cam.tilt_deg <= 20.0
    # Nominal lens is genuinely wide: the frame edge is >= 60 deg off-axis.
    b, _ = cam.angles([[cam.width - 0.5, cam.height / 2]])
    assert b[0] >= 60.0


def test_profile_round_trips_fields(tmp_path):
    cam = CameraModel.from_yaml(write_profile(tmp_path))
    assert cam.fx == 290.0 and cam.fy == 291.0
    assert cam.D.tolist() == [0.01, -0.002, 0.0, 0.0]
    assert cam.tilt_deg == 17.0 and cam.calibrated


@pytest.mark.parametrize("over,msg", [
    (dict(calibrated="yes"), "calibrated"),
    (dict(D=[0.1, 0.2]), "D"),
    (dict(K=[[0, 0, 1], [0, 1, 1], [0, 0, 1]]), "K"),
    (dict(tilt_deg=95.0), "tilt"),
    (dict(model="omni"), "model"),
])
def test_bad_profiles_are_refused(tmp_path, over, msg):
    with pytest.raises(ValueError, match=msg):
        CameraModel.from_yaml(write_profile(tmp_path, **over))


def test_a_profile_without_calibrated_is_treated_as_uncalibrated(tmp_path):
    import yaml
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(dict(model="pinhole", width=640, height=480,
                                     fx=500, fy=500, cx=320, cy=240)))
    assert not CameraModel.from_yaml(str(p)).calibrated


def test_config_camera_profile_reaches_the_controller_camera(tmp_path):
    """run.py sets cfg.camera_profile; the controller is handed cfg.camera."""
    path = write_profile(tmp_path)
    cfg = Config()
    cfg.camera_profile = path
    assert cfg.camera.profile == path
    from pursuit.config import ControlConfig
    from pursuit.control import FollowController
    ctl = FollowController(ControlConfig(), cfg.camera)
    assert ctl.camera_model.source == path and not ctl.legacy_lens


def test_no_profile_is_the_legacy_pinhole():
    cam = CameraModel.from_camera_config(CameraConfig())
    f = CameraConfig().focal_px(1280)
    assert cam.for_frame(1280, 720).fx == pytest.approx(f)
    assert cam.calibrated and cam.tilt_deg == 0.0 and not cam.is_fisheye


def test_for_frame_rescales_each_axis(tmp_path):
    cam = CameraModel.from_yaml(write_profile(tmp_path)).for_frame(720, 480)
    assert cam.fx == pytest.approx(290.0 * 720 / 640)
    assert cam.fy == pytest.approx(291.0)
    assert cam.K[0, 2] == pytest.approx(321.0 * 720 / 640)


# ----------------------------------------------------------- point maths --
def test_undistort_then_project_is_identity_on_a_distorted_fisheye():
    cam = fisheye(D=(0.02, -0.01, 0.003, -0.0005))
    pts = np.array([[5, 5], [320, 240], [600, 50], [100, 470], [639, 240]],
                   float)
    back = cam.project_cam(cam.rays_cam(pts))
    assert np.allclose(back, pts, atol=0.05)


def test_optical_axis_sits_at_the_tilt_above_the_horizon():
    cam = fisheye(tilt=18.0)
    b, e = cam.angles([[320, 240]])
    assert b[0] == pytest.approx(0.0, abs=1e-9)
    assert e[0] == pytest.approx(18.0, abs=1e-6)
    # Nose down 10 deg lowers it by exactly 10.
    _, e = cam.angles([[320, 240]], 0.0, 10.0)
    assert e[0] == pytest.approx(8.0, abs=1e-6)


def test_angles_and_pixels_are_inverse_at_any_attitude():
    cam = fisheye(D=(0.02, -0.01, 0.0, 0.0))
    rng = np.random.default_rng(3)
    for _ in range(40):
        b, e = rng.uniform(-50, 50), rng.uniform(-30, 40)
        roll, pitch = rng.uniform(-25, 25), rng.uniform(-15, 15)
        px = cam.pixel_from_angles(b, e, roll, pitch)[0]
        if not np.all(np.isfinite(px)):
            continue
        b2, e2 = cam.angles([px], roll, pitch)
        assert b2[0] == pytest.approx(b, abs=1e-4)
        assert e2[0] == pytest.approx(e, abs=1e-4)


def test_ray_levelling_is_exact_where_the_pixel_shift_is_not():
    """A fixed world point seen off-axis while pitched: the ray
    model recovers its level pixel exactly; the old vertical shift misses by
    tens of pixels on a wide lens."""
    cam = fisheye(tilt=0.0)
    b, e = 45.0, 10.0                                # off-axis world point
    level_px = cam.pixel_from_angles(b, e, 0.0, 0.0)[0]
    pitched_px = cam.pixel_from_angles(b, e, 0.0, 12.0)[0]
    new = cam.level_point(pitched_px[0], pitched_px[1], 0.0, 12.0)
    assert new == pytest.approx(tuple(level_px), abs=1e-3)
    old = level_point(pitched_px[0], pitched_px[1], 0.0, 12.0, cam.fx,
                      320.0, 240.0)
    assert math.hypot(old[0] - level_px[0], old[1] - level_px[1]) > 10.0


def test_camera_axes_are_a_proper_rotation():
    for t in (-10.0, 0.0, 18.0):
        R = _R_body_cam(t)
        assert np.allclose(R @ R.T, np.eye(3))
        assert np.linalg.det(R) == pytest.approx(1.0)


# ------------------------------------------------------ attitude history --
def test_history_interpolates_and_unwraps_yaw():
    h = AttitudeHistory()
    h.add(0.00, 0.0, 0.0, 350.0)
    h.add(0.02, 2.0, -1.0, 356.0)
    h.add(0.04, 4.0, -2.0, 2.0)                      # crossed north
    r, p, y = h.at(0.03)
    assert r == pytest.approx(3.0) and p == pytest.approx(-1.5)
    assert y == pytest.approx(359.0)                 # not 179
    assert h.at(-1.0)[2] == 350.0 and h.at(9.0)[2] == pytest.approx(362.0)


def test_history_drops_out_of_order_and_old_samples():
    h = AttitudeHistory(span_s=0.1)
    h.add(1.0, 1, 1, 1)
    h.add(0.9, 9, 9, 9)
    assert len(h) == 1
    for i in range(20):
        h.add(1.0 + 0.02 * (i + 1), 0, 0, 0)
    assert h.newest[0] - h.oldest[0] <= 0.1 + 1e-9


# ------------------------------------------------- calibration tool maths --
def test_calibration_tool_recovers_lens_and_tilt():
    import cv2
    from tools.calibrate_camera import (board_object_points,
                                        calibrate_fisheye,
                                        tilt_from_floor_board)
    K = np.array([[300.0, 0, 318.0], [0, 300.0, 242.0], [0, 0, 1.0]])
    D = np.array([0.03, -0.01, 0.002, -0.0003])
    obj = board_object_points(9, 6, 0.03)
    rng = np.random.default_rng(7)
    objs, imgs = [], []
    while len(imgs) < 20:
        rvec = rng.uniform(-0.6, 0.6, 3)
        tvec = np.array([rng.uniform(-0.25, 0.1), rng.uniform(-0.15, 0.05),
                         rng.uniform(0.25, 0.6)])
        img, _ = cv2.fisheye.projectPoints(obj, rvec, tvec, K, D)
        R, _ = cv2.Rodrigues(rvec)
        zc = (obj.reshape(-1, 3) @ R.T + tvec)[:, 2]
        p = img.reshape(-1, 2)
        if zc.min() < 0.05 or p.min() < 0 or p[:, 0].max() > 640 \
                or p[:, 1].max() > 480:
            continue
        objs.append(obj)
        imgs.append(img.reshape(-1, 1, 2) + rng.normal(0, 0.1, img.shape)
                    .reshape(-1, 1, 2))
    K2, D2, rms, used = calibrate_fisheye(objs, imgs, (640, 480))
    assert rms < 0.5
    assert K2[0, 0] == pytest.approx(300.0, rel=0.01)
    assert K2[0, 2] == pytest.approx(318.0, abs=3.0)

    # Board flat on the floor 0.6-0.8 m ahead of a level aircraft whose
    # camera, 0.12 m up, is tilted 18 deg.
    tilt = 18.0
    floor = obj.reshape(-1, 3).copy()
    world = np.column_stack([0.55 + floor[:, 1], -0.12 + floor[:, 0],
                             np.zeros(len(floor))])        # x fwd, y right
    cam_pos = np.array([0.0, 0.0, -0.12])                  # z down
    pc = (world - cam_pos) @ _R_body_cam(tilt)             # into camera axes
    img, _ = cv2.fisheye.projectPoints(pc.reshape(-1, 1, 3), np.zeros(3),
                                       np.zeros(3), K, D)
    got, roll = tilt_from_floor_board(K2, D2, obj, img.reshape(-1, 1, 2))
    assert got == pytest.approx(tilt, abs=0.5)
    assert abs(roll) < 1.0
    # A nose-down airframe during the measurement is removed.
    got2, _ = tilt_from_floor_board(K2, D2, obj, img.reshape(-1, 1, 2), 3.0)
    assert got2 == pytest.approx(tilt + 3.0, abs=0.5)


def test_calibration_tool_writes_a_loadable_calibrated_profile(tmp_path):
    from tools.calibrate_camera import write_profile as wp
    K = np.array([[300.0, 0, 320.0], [0, 301.0, 240.0], [0, 0, 1.0]])
    out = str(tmp_path / "c04.yaml")
    wp(out, K, [0.01, 0, 0, 0], (640, 480), 17.3, 0.4, 20)
    cam = CameraModel.from_yaml(out)
    assert cam.calibrated and cam.tilt_deg == pytest.approx(17.3)
    assert cam.fy == pytest.approx(301.0)
