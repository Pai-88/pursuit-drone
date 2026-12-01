"""The shared perception code runs without the laptop's libraries.

The onboard computer (MaixPy) has numpy but is not known to have OpenCV,
SciPy, ONNX Runtime or PyYAML. These tests block all four in a fresh
interpreter, install the fake `maix` package, and run the tracker, lock,
follow law, range fusion, protocol and the onboard app modules there; and
check each numpy fallback against the library it replaces.
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
import textwrap

import numpy as np
import pytest

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(VISION, "tests")

_SCRIPT = textwrap.dedent(r"""
    import sys
    BLOCKED = ("cv2", "scipy", "onnxruntime", "yaml")
    class Block:
        def find_spec(self, name, path=None, target=None):
            if name.split(".")[0] in BLOCKED:
                raise ImportError("blocked " + name)
            return None
    sys.meta_path.insert(0, Block())
    sys.path[:0] = [VISION, TESTS]
    import fake_maix
    fake_maix.install()
    import numpy as np
    from pursuit import (boxes, bytetrack, body, config, consent, control,
                         facequality, fareval, gallery, geometry, identity,
                         lock, miniyaml, protocol, rangefuse, status_light,
                         target_kf)
    from maixcam import (camera, enroll, far_eval, gestures, hal, main,
                         models, recorder, settings, uart_link)
    cfg, dev = settings.load_settings(VISION + "/configs/maixcam_device.yaml")
    cam = geometry.CameraModel.from_yaml(cfg.camera_profile)
    trk = bytetrack.ByteTracker(cfg.tracker)
    D = lambda b: models.Det(b, 0.9)
    t = 0.0
    for i in range(5):
        tracks = trk.update([D((80, 60, 110, 180)), D((20, 70, 45, 170))],
                            now=t)
        t += 1 / 30
    g = gallery.Gallery(TMP)
    g.identities["p"] = gallery.Identity("p", np.eye(4, dtype=np.float32)[:1])
    lk = lock.TargetLock(cfg.lock, cfg.face, cfg.body, g, "p")
    frame = np.zeros((320, 180, 3), np.uint8)
    r = lk.update(frame, tracks, {}, now=t)
    ctl = control.FollowController(cfg.control, cfg.camera)
    cmd = ctl.update(r, 180, 320, 1 / 30, t_frame=t)
    onboard = protocol.OnboardCommand.from_command(cmd, exposure_ms=5,
                                                   frame=1)
    onboard.t_ms = 9
    assert protocol.decode_onboard(onboard.pack()).seq == cmd.seq
    q = facequality.sharpness(np.random.default_rng(0).integers(
        0, 255, (40, 40, 3)).astype(np.uint8))
    assert q > 0
    h = body.describe(np.random.default_rng(1).integers(
        0, 255, (200, 100, 3)).astype(np.uint8), np.array([0, 0, 100, 200.]),
        cfg.body)
    assert h is not None and abs(float(h.sum()) - 1.0) < 1e-5
    left = [m for m in BLOCKED if m in sys.modules]
    assert not left, left
    print("PORTABLE OK")
""")


def test_shared_code_runs_without_opencv_scipy_onnxruntime_yaml(tmp_path):
    code = (f"VISION = {VISION!r}\nTESTS = {TESTS!r}\nTMP = {str(tmp_path)!r}\n"
            + _SCRIPT)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                         text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-3000:]
    assert "PORTABLE OK" in out.stdout


def test_python_assignment_matches_scipy():
    from scipy.optimize import linear_sum_assignment
    from pursuit.boxes import linear_assignment
    rng = np.random.default_rng(7)
    for n, m in [(1, 1), (3, 5), (5, 3), (8, 8), (10, 7), (2, 9)]:
        for _ in range(20):
            c = rng.random((n, m))
            r1, c1 = linear_sum_assignment(c)
            r2, c2 = linear_assignment(c, force_python=True)
            assert len(r2) == min(n, m)
            assert list(r2) == sorted(r2)
            assert len(set(c2.tolist())) == len(c2)
            assert c[r2, c2].sum() == pytest.approx(c[r1, c1].sum(), abs=1e-9)


def test_numpy_image_fallbacks_agree_with_opencv():
    import cv2
    from pursuit import npimg
    rng = np.random.default_rng(3)
    for shape in [(30, 26, 3), (48, 48, 3), (97, 61, 3)]:
        img = cv2.GaussianBlur(rng.integers(0, 255, shape).astype(np.uint8),
                               (3, 3), 0.7)
        g_cv = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        assert np.abs(npimg.bgr2gray(img) - g_cv).max() < 1.0
        # contrast-normalised Laplacian variance (facequality.sharpness)
        a = cv2.resize(g_cv, (48, 48), interpolation=cv2.INTER_AREA)
        b = npimg.resize_area(npimg.bgr2gray(img), 48)
        s_cv = cv2.Laplacian(a, cv2.CV_32F, ksize=3).var() / a.var()
        s_np = npimg.laplacian3(b).var() / b.var()
        assert s_np == pytest.approx(s_cv, rel=0.10)
        hsv_cv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(int)
        diff = np.abs(npimg.bgr2hsv(img).astype(int) - hsv_cv)
        diff[..., 0] = np.minimum(diff[..., 0], 180 - diff[..., 0])
        assert diff.max() <= 1
    lap = npimg.laplacian3(np.arange(36, dtype=np.float32).reshape(6, 6) ** 2)
    ref = cv2.Laplacian((np.arange(36, dtype=np.float32).reshape(6, 6) ** 2),
                        cv2.CV_32F, ksize=3)
    assert np.allclose(lap, ref)


def test_mini_yaml_reads_every_profile_as_pyyaml_does():
    import yaml
    from pursuit import miniyaml
    files = sorted(glob.glob(os.path.join(VISION, "configs", "*.yaml")))
    assert len(files) >= 4
    for f in files:
        with open(f) as fh:
            text = fh.read()
        assert miniyaml.loads(text) == yaml.safe_load(text), f


def test_mini_yaml_refuses_what_it_does_not_understand():
    from pursuit import miniyaml
    for bad in ("a: {b: 1}\n", "a: &x 1\n", "a: 1\na: 2\n", "a:\n\tb: 1\n"):
        with pytest.raises(ValueError):
            miniyaml.loads(bad)


def test_radial_tangential_lens_matches_opencv():
    import cv2
    from pursuit.geometry import CameraModel
    K = np.array([[1499.0, 0, 720], [0, 1499.0, 1280], [0, 0, 1]])
    d = np.array([-0.12, 0.03, 0.001, -0.0005, 0.004])
    cam = CameraModel(K=K, D=None, width=1440, height=2560, radtan=d,
                      calibrated=True)
    pts = np.array([[100.0, 200.0], [720, 1280], [1400, 2500], [50, 2400]])
    ref = cv2.undistortPoints(pts.reshape(-1, 1, 2), K, d, criteria=(
        cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-14)
    ).reshape(-1, 2)
    assert np.abs(cam.normalized(pts) - ref).max() < 1e-6
    rays = np.column_stack([ref, np.ones(len(ref))])
    assert np.abs(cam.project_cam(rays) - pts).max() < 1e-6
    # scaled to the detection channel, the same angles
    small = cam.for_frame(180, 320)
    b1, e1 = cam.angles([[900.0, 600.0]])
    b2, e2 = small.angles([[900.0 / 8, 600.0 / 8]])
    assert b1[0] == pytest.approx(b2[0], abs=1e-6)
    assert e1[0] == pytest.approx(e2[0], abs=1e-6)
