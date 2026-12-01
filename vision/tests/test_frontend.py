"""Video front end: health gate, capture thread, pump, recording, detector shape.

Each test here pins one fix from the review and fails on the code before it:

  * frozen / blue / black / snow frames are rejected, count as missing, and
      after 150 ms the pipeline issues a FAILSAFE hold with a reason
  * newest-frame capture with monotonic stamps; the pump sends on submit;
      t_frame reaches the controller
  * lost-but-recent tracks reach the lock marked predicted=True
  * rectangular letterbox; the fixed-shape graph is what runs on CoreML,
      and a dynamic graph never does
"""
from __future__ import annotations

import os
import sys
import threading
import time
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pursuit.config import Config                               # noqa: E402
from pursuit.detect import Detection                            # noqa: E402
from pursuit.frontend import (DetectorPreproc, FileFrameSource,  # noqa: E402
                              FrameHealth, FrontEndConfig, Health,
                              LatestFrameCapture, RawRecorder, VideoWatchdog,
                              deinterlace_field)
from pursuit.link import CommandPump                            # noqa: E402
from pursuit.lock import LockResult, LockState                  # noqa: E402
from pursuit.onnxbase import letterbox                          # noqa: E402
from pursuit.pipeline import Pipeline                           # noqa: E402
from pursuit.protocol import (FLAG_ALT_HOLD, FLAG_FAILSAFE,     # noqa: E402
                              Command)

DATA = os.path.join(ROOT, "tests", "data")
RNG = np.random.default_rng(7)


def _scene(name="zidane.jpg", size=(640, 480)):
    return cv2.resize(cv2.imread(os.path.join(DATA, name)), size)


def _noisy(img, sigma=3.0):
    """A fresh analog-looking frame: same scene, new noise."""
    n = RNG.normal(0.0, sigma, img.shape)
    return np.clip(img.astype(np.float32) + n, 0, 255).astype(np.uint8)


def _fe(**kw):
    fe = FrontEndConfig(frozen_check=True, detector_hw=None)
    for k, v in kw.items():
        setattr(fe, k, v)
    return fe


# ======================================================== health gate ==

def test_real_frames_pass_the_gate():
    gate = FrameHealth(_fe())
    for name in ("zidane.jpg", "bus.jpg"):
        base = _scene(name)
        for sigma in (0.5, 3.0, 10.0, 25.0):
            assert gate.check(_noisy(base, sigma)).ok, (name, sigma)


def test_a_very_dark_real_frame_is_not_called_black():
    """camera_test.jpg is a real webcam frame (mean ~4 grey levels) on which
    the detector still finds a person. It must not be rejected."""
    if not os.path.exists(os.path.join(ROOT, "camera_test.jpg")):
        pytest.skip("camera_test.jpg is kept off the repository")
    gate = FrameHealth(_fe(frozen_check=False))
    img = cv2.resize(cv2.imread(os.path.join(ROOT, "camera_test.jpg")),
                     (640, 480))
    assert gate.check(img).ok, gate.last_stats


def test_a_repeated_frame_is_frozen():
    gate = FrameHealth(_fe())
    frame = _noisy(_scene())
    assert gate.check(frame).ok
    assert gate.check(frame.copy()) == Health(False, "frozen")


def test_a_jpeg_recompressed_repeat_is_still_frozen():
    gate = FrameHealth(_fe())
    frame = _noisy(_scene(), 2.0)
    _, enc = cv2.imencode(".jpg", frame)
    a = cv2.imdecode(enc, 1)
    _, enc = cv2.imencode(".jpg", a)
    b = cv2.imdecode(enc, 1)
    gate.check(a)
    assert gate.check(b).reason == "frozen"


def test_frozen_check_is_off_for_digital_sources():
    gate = FrameHealth(_fe(frozen_check=False))
    frame = _noisy(_scene())
    gate.check(frame)
    assert gate.check(frame.copy()).ok


def test_blue_black_and_snow_screens():
    gate = FrameHealth(_fe())
    blue = np.zeros((480, 640, 3), np.uint8)
    blue[:] = (200, 30, 20)
    assert gate.check(_noisy(blue, 1.0)).reason == "blue"
    black = np.full((480, 640, 3), 4, np.uint8)
    assert gate.check(_noisy(black, 1.0)).reason == "black"
    snow = RNG.integers(0, 256, (480, 640), dtype=np.uint8)
    assert gate.check(cv2.cvtColor(snow, cv2.COLOR_GRAY2BGR)).reason == "snow"
    # Analog snow is correlated along a scan line; still snow.
    streaky = cv2.resize(RNG.integers(0, 256, (480, 320), dtype=np.uint8),
                         (640, 480), interpolation=cv2.INTER_LINEAR)
    assert gate.check(cv2.cvtColor(streaky, cv2.COLOR_GRAY2BGR)).reason == "snow"


def test_watchdog_window():
    wd = VideoWatchdog(0.150)
    assert wd.update(Health(True, ""), 0.0).ok
    s = wd.update(Health(False, "frozen"), 0.100)
    assert not s.ok and not s.failsafe
    s = wd.update(Health(False, "frozen"), 0.150)
    assert s.failsafe and s.reason == "frozen" and "FAILSAFE" in s.text
    assert wd.update(Health(True, ""), 0.2).ok


# ------------------------------------------------- pipeline with stub stages --

class _Det:
    """Scripted detector: returns `script[i]` on call i, records inputs."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0
        self.inputs = []
        self.input_hw = (480, 640)

    def __call__(self, frame):
        self.inputs.append(frame)
        out = self.script[min(self.calls, len(self.script) - 1)]
        self.calls += 1
        return [Detection(np.array(b, np.float32), s) for b, s in out]


class _Faces:
    def __init__(self):
        self.frames = []

    def head_roi(self, xyxy, w, h):
        return (0, 0, 10, 10)

    def detect_in_rois(self, frame, rois):
        self.frames.append(frame)
        return []

    def detect(self, frame):
        self.frames.append(frame)
        return []


class _Lock:
    """Records the tracks it is handed; always SEARCHING."""

    def __init__(self):
        self.state = LockState.SEARCHING
        self.seen = []
        self.gallery = SimpleNamespace(best_match=lambda e: (None, 0.0))

    def update(self, frame, tracks, face_by_track, now=None):
        self.seen.append([(t.track_id, bool(getattr(t, "predicted", None)))
                          for t in tracks])
        return LockResult(LockState.SEARCHING)

    def reset(self):
        pass


class _CtlNew:
    """Controller with the control side's new keyword."""

    def __init__(self):
        self.t_frames = []

    def update(self, lock, w, h, dt, armed=False, attitude=None,
               t_frame=None):
        self.t_frames.append(t_frame)
        return Command(pitch=1.0, alt_sp=1.3, flags=FLAG_ALT_HOLD)

    def reset(self):
        pass


class _CtlOld:
    def __init__(self):
        self.n = 0

    def update(self, lock, w, h, dt, armed=False, attitude=None):
        self.n += 1
        return Command(pitch=1.0, alt_sp=1.3, flags=FLAG_ALT_HOLD)

    def reset(self):
        pass


PERSON = [((200, 100, 320, 460), 0.9)]


def _pipe(det=None, ctl=None, **fe):
    cfg = Config()
    return Pipeline.from_parts(cfg, detector=det or _Det([PERSON]),
                               faces=_Faces(), lock=_Lock(),
                               controller=ctl or _CtlNew(),
                               frontend=_fe(**fe))


def test_frozen_video_becomes_failsafe_after_150ms():
    """Before the fix a repeated frame was processed like any other and
    the same box and command went out forever."""
    det = _Det([PERSON])
    pipe = _pipe(det)
    base = _scene()
    t = 100.0
    r = pipe.process(_noisy(base), t_frame=t)
    assert r.fresh and r.video.ok and det.calls == 1
    frozen = _noisy(base)
    pipe.process(frozen, t_frame=t + 0.033)             # last good frame
    calls = det.calls
    seen = []
    for k in range(1, 7):                               # 33 .. 200 ms frozen
        r = pipe.process(frozen.copy(), t_frame=t + 0.033 + 0.033 * k)
        seen.append(r)
    assert det.calls == calls, "a frozen frame reached the detector"
    early = [r for r in seen if r.video.bad_for_s < 0.150]
    late = [r for r in seen if r.video.bad_for_s >= 0.150]
    assert early and late
    for r in early:
        assert not r.fresh and r.video.reason == "frozen"
        assert not (r.command.flags & FLAG_FAILSAFE)
    for r in late:
        assert r.fresh and r.command.flags & FLAG_FAILSAFE
        assert r.command.pitch == 0.0 and r.command.yaw_rate == 0.0
        assert r.command.alt_sp == pytest.approx(1.3)     # holds altitude
        assert "FROZEN" in r.video.text and "FAILSAFE" in r.video.text
    # Video comes back: processing resumes at once.
    r = pipe.process(_noisy(base), t_frame=t + 0.5)
    assert r.fresh and r.video.ok and det.calls == calls + 1


def test_blue_screen_counts_as_missing_then_failsafe():
    pipe = _pipe()
    pipe.process(_noisy(_scene()), t_frame=1.0)
    blue = np.zeros((480, 640, 3), np.uint8)
    blue[:] = (210, 20, 10)
    r = pipe.process(_noisy(blue, 1.0), t_frame=1.05)
    assert not r.fresh and r.video.reason == "blue"
    r = pipe.process(_noisy(blue, 1.0), t_frame=1.2)
    assert r.fresh and r.command.flags & FLAG_FAILSAFE


def test_hud_shows_the_video_reason():
    from pursuit.hud import HEAD_H, Hud
    from pursuit.frontend import VideoStatus
    from pursuit.pipeline import FrameResult
    pipe = _pipe()
    pipe.process(_noisy(_scene()), t_frame=1.0)
    frozen = _noisy(_scene())
    pipe.process(frozen, t_frame=1.03)
    bad = pipe.process(frozen.copy(), t_frame=1.3)
    assert bad.video.failsafe
    ok = FrameResult(bad.frame, bad.detections, bad.tracks, bad.faces,
                     bad.lock, bad.command, bad.timings, bad.frame_id,
                     video=VideoStatus(True, "", 0.0, False),
                     control=bad.control)
    a, b = Hud().draw(bad), Hud().draw(ok)
    band = slice(HEAD_H + 18, HEAD_H + 52)
    assert not np.array_equal(a[band], b[band])
    assert np.array_equal(a[HEAD_H + 80:], b[HEAD_H + 80:])


# ============================================================ t_frame ==

def test_t_frame_reaches_a_controller_that_accepts_it():
    ctl = _CtlNew()
    pipe = _pipe(ctl=ctl)
    for i in range(3):
        pipe.process(_noisy(_scene()), t_frame=50.0 + i / 30)
    assert ctl.t_frames == pytest.approx([50.0, 50.0 + 1 / 30, 50.0 + 2 / 30])


def test_t_frame_is_not_forced_on_an_old_controller():
    ctl = _CtlOld()
    pipe = _pipe(ctl=ctl)
    pipe.process(_noisy(_scene()), t_frame=1.0)
    assert ctl.n == 1


# ============================================================== tracks ==

def test_a_missed_detection_reaches_the_lock_as_a_predicted_track():
    """Before the fix only TRACKED tracks were passed, so the target vanished
    from the lock's view on the first missed detection."""
    det = _Det([PERSON, PERSON, PERSON, [], PERSON])
    pipe = _pipe(det)
    for i in range(5):
        pipe.process(_noisy(_scene()), t_frame=i / 30)
    seen = pipe.lock.seen
    tid = seen[2][0][0]
    assert seen[2] == [(tid, False)]
    assert seen[3] == [(tid, True)], "missed frame dropped the track"
    assert seen[4] == [(tid, False)]


def test_predicted_tracks_expire():
    det = _Det([PERSON] * 3 + [[]] * 40)
    pipe = _pipe(det, predict_max_s=0.15)
    for i in range(12):
        pipe.process(_noisy(_scene()), t_frame=i / 30)
    # frame 3 + k: lost for k + 1 frames
    assert pipe.lock.seen[3 + 3] and pipe.lock.seen[3 + 3][0][1] is True
    assert pipe.lock.seen[3 + 4] == []


# ================================================ detector-only preprocess ==

def test_preprocessing_never_reaches_the_face_stage():
    det = _Det([PERSON])
    pipe = _pipe(det, clahe=True, deinterlace=True)
    frame = _noisy(_scene())
    pipe.process(frame, t_frame=0.0)
    assert det.inputs[-1] is not frame
    assert not np.array_equal(det.inputs[-1], frame)
    assert pipe.faces.frames and pipe.faces.frames[-1] is frame


def test_deinterlace_keeps_one_field():
    f = np.arange(6 * 4 * 3, dtype=np.uint8).reshape(6, 4, 3)
    out = deinterlace_field(f, 0)
    assert out.shape == f.shape
    assert np.array_equal(out[0], f[0]) and np.array_equal(out[1], f[0])
    assert np.array_equal(out[2], f[2]) and np.array_equal(out[3], f[2])
    assert np.array_equal(deinterlace_field(f, 1)[0], f[1])


def test_preproc_is_off_by_default():
    assert not DetectorPreproc(FrontEndConfig()).active


# ==================================================== letterbox + shape ==

def test_letterbox_native_4x3_into_480x640_needs_no_padding():
    img = _scene()
    out, scale, dx, dy = letterbox(img, (480, 640))
    assert out.shape == (480, 640, 3)
    assert (scale, dx, dy) == (1.0, 0, 0)
    assert np.array_equal(out, img)


def test_letterbox_16x9_into_480x640_maps_boxes_back():
    img = np.zeros((720, 1280, 3), np.uint8)
    img[200:400, 300:500] = 255
    out, scale, dx, dy = letterbox(img, (480, 640))
    assert out.shape == (480, 640, 3)
    assert scale == pytest.approx(0.5) and dx == 0 and dy == 60
    ys, xs = np.where(out[:, :, 0] > 128)
    x1 = (xs.min() - dx) / scale
    y1 = (ys.min() - dy) / scale
    assert abs(x1 - 300) <= 2 and abs(y1 - 200) <= 2


def test_letterbox_square_still_works():
    out, scale, dx, dy = letterbox(np.zeros((720, 1280, 3), np.uint8), 640)
    assert out.shape == (640, 640, 3) and dy == 140 and dx == 0


@pytest.fixture(scope="module")
def detectors():
    from pursuit.detect import PersonDetector
    cfg = Config()
    # The release YOLO11n graph is the dynamic one (the default detector may be
    # the static YOLO11s export), so pin it here.
    cfg.detector.model = os.path.join(os.path.dirname(cfg.detector.model),
                                      "yolo11n.onnx")
    dyn = PersonDetector(cfg.detector, cfg.providers)
    fixed = PersonDetector(cfg.detector, cfg.providers, fixed_hw=(480, 640))
    fixed_cpu = PersonDetector(cfg.detector, ("CPUExecutionProvider",),
                               fixed_hw=(480, 640))
    return dyn, fixed, fixed_cpu


def test_dynamic_graph_never_runs_on_coreml(detectors):
    dyn, _, _ = detectors
    assert dyn.session.provider == "CPUExecutionProvider"
    assert "dynamic" in dyn.session.fallback_reason


def test_fixed_graph_is_used_and_static(detectors):
    import onnxruntime as ort
    _, fixed, _ = detectors
    assert fixed.input_hw == (480, 640)
    assert fixed.model_path.endswith("_480x640.onnx")
    assert list(fixed.session.input_shape) == [1, 3, 480, 640]
    if "CoreMLExecutionProvider" in ort.get_available_providers():
        assert fixed.session.provider == "CoreMLExecutionProvider"


def test_fixed_graph_finds_the_same_people(detectors):
    """Same weights, fixed shape: on CPU the boxes must agree with the
    dynamic graph fed the same 480x640 letterbox."""
    from pursuit.detect import PersonDetector
    cfg = Config()
    _, _, fixed_cpu = detectors
    cfg.detector.model = fixed_cpu.cfg.model     # the same YOLO11n weights
    for name in ("zidane.jpg", "bus.jpg"):
        im = cv2.imread(os.path.join(DATA, name))
        a = sorted(fixed_cpu(im), key=lambda d: d.xyxy[0])
        dyn = PersonDetector(cfg.detector, ("CPUExecutionProvider",))
        dyn.input_hw = (480, 640)
        b = sorted(dyn(im), key=lambda d: d.xyxy[0])
        assert len(a) == len(b)
        for da, db in zip(a, b):
            assert np.abs(da.xyxy - db.xyxy).max() < 1.0
            assert da.score == pytest.approx(db.score, abs=1e-3)


# =========================================================== capture ==

class _SlowCam:
    """Fake live device: a new frame every `period` seconds."""

    def __init__(self, period=0.005):
        self.period = period
        self.i = 0

    def read(self):
        time.sleep(self.period)
        self.i += 1
        return True, np.full((48, 64, 3), self.i % 256, np.uint8)


def test_capture_keeps_only_the_newest_frame_and_stamps_it():
    cap = LatestFrameCapture(_SlowCam(0.004)).start()
    try:
        first = cap.get(timeout=1.0)
        time.sleep(0.08)                      # consumer stalls
        t_ask = time.monotonic()
        fr = cap.get(timeout=1.0)
        assert fr.index > first.index + 3, "got a backlog frame, not the newest"
        assert cap.dropped >= 3
        # Stamped with the grab time only: the video latency is applied
        # once, by the controller (ControlConfig.video_latency_s).
        assert fr.t_frame == fr.t_grab
        assert t_ask - fr.t_grab < 0.03       # stamped at grab, recently
    finally:
        cap.stop()


# ============================================================== pump ==

class _RecLink:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, c):
        self.sent.append((time.monotonic(), c))
        return True


def _submit_latency(pump, link):
    """Submit right after a keepalive and measure how long until the new
    command is on the wire."""
    pump.submit(Command(pitch=0.0, flags=FLAG_ALT_HOLD))
    pump.start()
    try:
        deadline = time.monotonic() + 1.0
        while len(link.sent) < 3 and time.monotonic() < deadline:
            time.sleep(0.001)
        n0 = len(link.sent)
        while len(link.sent) == n0 and time.monotonic() < deadline:
            time.sleep(0.0005)
        t_sub = time.monotonic()
        pump.submit(Command(pitch=7.0, flags=FLAG_ALT_HOLD))
        while time.monotonic() < deadline:
            new = [t for t, c in link.sent if c.pitch == 7.0]
            if new:
                return new[0] - t_sub
            time.sleep(0.0005)
        return 1.0
    finally:
        pump.stop()


def test_pump_sends_a_new_command_immediately():
    link = _RecLink()
    lat = _submit_latency(CommandPump(link, 30.0), link)
    assert lat < 0.010, f"{lat * 1e3:.1f} ms from submit to wire"


def test_pump_keepalive_still_runs_without_submits():
    link = _RecLink()
    pump = CommandPump(link, 30.0)
    pump.submit(Command(pitch=1.0, flags=FLAG_ALT_HOLD))
    pump.start()
    time.sleep(0.35)
    pump.stop()
    n = len(link.sent)
    assert 8 <= n <= 14, n                    # ~30 Hz over 0.35 s
    seqs = [c.seq for _, c in link.sent]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)


# ========================================================= recording ==

def test_raw_recording_has_a_timestamp_sidecar_and_replays(tmp_path):
    from pursuit.frontend import Frame
    path = str(tmp_path / "run.avi")
    rec = RawRecorder(path, fps=30.0)
    frames = [_noisy(_scene(size=(160, 120))) for _ in range(5)]
    for i, f in enumerate(frames):
        rec.put(Frame(f, 10.0 + i / 30, 10.01 + i / 30, i),
                "" if i else "frozen")
    rec.close()
    assert rec.written == 5 and rec.dropped == 0
    rows = open(path + ".csv").read().splitlines()
    assert rows[0] == "frame,t_frame_s,t_grab_s,video"
    assert len(rows) == 6 and rows[1].endswith(",frozen")
    src = FileFrameSource(cv2.VideoCapture(path), path=path)
    got = []
    while True:
        fr = src.get()
        if fr is None:
            break
        got.append(fr)
    assert len(got) == 5 and src.eof
    # Replayed on THIS process's clock (shifted, same spacing as recorded).
    assert [g.t_frame - got[0].t_frame for g in got] == pytest.approx(
        [i / 30 for i in range(5)], abs=1e-5)
    assert [g.t_grab - g.t_frame for g in got] == pytest.approx([0.01] * 5,
                                                                 abs=1e-5)
    assert abs(time.monotonic() - got[-1].t_grab) < 0.5
    # Raw, not annotated: same size as what was recorded.
    assert got[0].image.shape == frames[0].shape


def test_recorder_never_blocks_the_caller(tmp_path):
    from pursuit.frontend import Frame
    rec = RawRecorder(str(tmp_path / "x.avi"), queue_len=2)
    gate = threading.Event()
    real = rec._q.get

    def slow_get(*a, **k):                    # a disk that has stalled
        gate.wait(2.0)
        return real(*a, **k)
    rec._q.get = slow_get
    img = np.zeros((32, 32, 3), np.uint8)
    t0 = time.monotonic()
    for i in range(50):
        rec.put(Frame(img, 0.0, 0.0, i))
    assert time.monotonic() - t0 < 0.05
    assert rec.dropped > 0
    gate.set()
    rec.close()


# ================================================================ run.py ==

def _args(**kw):
    base = dict(link=False, source=None, camera=None)
    base.update(kw)
    return SimpleNamespace(**base)


def test_link_with_fpv_and_no_camera_is_refused():
    import run
    with pytest.raises(SystemExit) as exc:
        run.check_camera_args(_args(link=True, source="fpv:1"))
    assert "--camera" in str(exc.value)


def test_camera_file_is_checked(tmp_path):
    import run
    run.check_camera_args(_args(link=False, source="fpv:1"))
    prof = tmp_path / "c04.yaml"
    prof.write_text("hfov_deg: 150\n")
    run.check_camera_args(_args(link=True, source="fpv:1", camera=str(prof)))
    with pytest.raises(SystemExit):
        run.check_camera_args(_args(link=True, source="fpv:1",
                                    camera=str(tmp_path / "missing.yaml")))


def _largs(**kw):
    base = dict(link=True, source=None, camera=None, target="alex",
                bench_source=False)
    base.update(kw)
    return SimpleNamespace(**base)


def test_only_the_aircraft_camera_may_steer_an_aircraft(tmp_path):
    """Review item 11 (GS-02, GS-03): a webcam, a file or a stream sent to
    the aircraft would steer it open loop; they may only go to loopback."""
    import run
    prof = str(tmp_path / "c04.yaml")
    for source in ("0", "1", "runs/flight1.avi", "rtsp://10.0.0.2/x"):
        with pytest.raises(SystemExit):
            run.check_link_args(_largs(source=source), "192.168.4.1")
        run.check_link_args(_largs(source=source), "127.0.0.1")
    with pytest.raises(SystemExit):                     # no lens model
        run.check_link_args(_largs(source="fpv:1"), "192.168.4.1")
    run.check_link_args(_largs(source="fpv:1", camera=prof), "192.168.4.1")
    # The pilot-only bench source: any picture, no target, FOLLOW refused.
    run.check_link_args(_largs(source="0", target=None, bench_source=True),
                        "192.168.4.1")
    # A bench_only profile never transmits to an aircraft.
    with pytest.raises(SystemExit):
        run.check_link_args(_largs(source="fpv:1", camera=prof),
                            "192.168.4.1", bench_only=True)


def test_link_needs_a_target():
    """Review item 19 (IDML-06): no follow without an explicit target."""
    import run
    with pytest.raises(SystemExit):
        run.check_link_args(_largs(source="0", target=None), "127.0.0.1")
    run.check_link_args(_largs(link=False, target=None), "192.168.4.1")


def test_bench_arbiter_never_follows():
    from pursuit.arbiter import Arbiter, FlightMode
    from pursuit.config import ControlConfig
    arb = Arbiter(ControlConfig(), allow_follow=False)
    arb.request_mode(FlightMode.FOLLOW)
    assert arb.mode is FlightMode.MANUAL


class _UvcCap:
    """A receiver that only does MJPG 720x480 at 29.97."""

    def __init__(self, *_a, **_k):
        self.calls = []

    def isOpened(self):
        return True

    def set(self, prop, value):
        self.calls.append((prop, value))
        return True

    def get(self, prop):
        return {cv2.CAP_PROP_FOURCC: float(cv2.VideoWriter_fourcc(*"MJPG")),
                cv2.CAP_PROP_FRAME_WIDTH: 720.0,
                cv2.CAP_PROP_FRAME_HEIGHT: 480.0,
                cv2.CAP_PROP_FPS: 29.97}.get(prop, 0.0)


def test_fpv_asks_for_yuyv_first_and_reports_what_it_got():
    import run
    from unittest import mock
    with mock.patch.object(run.cv2, "VideoCapture", _UvcCap):
        cap, label, live, mirror = run.open_source(Config(), "fpv:2")
    fourccs = [v for p, v in cap.calls if p == cv2.CAP_PROP_FOURCC]
    assert fourccs[0] == cv2.VideoWriter_fourcc(*"YUYV")
    assert cv2.VideoWriter_fourcc(*"MJPG") in fourccs
    sizes = [(p, v) for p, v in cap.calls
             if p in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)]
    assert (cv2.CAP_PROP_FRAME_WIDTH, 640) in sizes
    assert "got MJPG 720x480 @29.97fps" in label
    assert (live, mirror) == (True, False)


def test_camera_profile_is_loaded_and_validated(tmp_path):
    import run
    cfg = Config()
    prof = os.path.join(ROOT, "configs", "c04_uncalibrated.yaml")
    if not os.path.exists(prof):
        pytest.skip("no shipped C04 profile")
    note = run.load_camera(cfg, prof)
    assert cfg.camera_profile == prof
    assert prof in note
    bad = tmp_path / "bad.yaml"
    bad.write_text("model: fisheye\nwidth: 640\n")
    with pytest.raises(SystemExit):
        run.load_camera(Config(), str(bad))


# ======================================================= re-verify hookup ==

class _BodyLock(_Lock):
    """Always LOCKED on body/ReID, never a readable face. Its re-verify
    decision says faces become readable at 2.8 m (standoff is 3.0 m)."""

    def __init__(self, readable_m=2.8):
        super().__init__()
        self.readable_m = readable_m
        self.decisions = 0

    def update(self, frame, tracks, face_by_track, now=None):
        tr = tracks[0] if tracks else None
        return LockResult(LockState.LOCKED, tr,
                          np.array([280, 60, 360, 420], np.float32), 0.9,
                          "body", "x", 0, True)

    def reverify_decision(self, height_m, focal_px, standoff_m, policy=None):
        from pursuit.facequality import ReverifyPolicyConfig, reverify_policy
        self.decisions += 1
        return reverify_policy(self.readable_m, standoff_m,
                               policy or ReverifyPolicyConfig())


def _reverify_starts(lock, seconds=120):
    from pursuit.control import FollowController
    cfg = Config()
    ctl = FollowController(cfg.control, cfg.camera, subject_height_m=1.75)
    pipe = Pipeline.from_parts(
        cfg, detector=_Det([[((280, 60, 360, 420), 0.9)]]), faces=_Faces(),
        lock=lock, controller=ctl, frontend=_fe(health_gate=False))
    frame = np.zeros((480, 640, 3), np.uint8)
    starts, was = 0, False
    for i in range(30 * seconds):
        pipe.process(frame, t_frame=i / 30)
        if ctl.reverifying and not was:
            starts += 1
        was = ctl.reverifying
    return starts, pipe


def test_reverify_does_not_cycle_when_faces_stay_unreadable():
    """Body-locked for two minutes and no face ever readable: before the
    hookup the controller closed in, gave up, backed off and closed in again
    every ~20 s (6 cycles in 120 s, measured with the governor disabled).
    Now one attempt, then it stays at standoff until a face confirms."""
    lock = _BodyLock()
    starts, pipe = _reverify_starts(lock)
    assert lock.decisions > 0, "lock.reverify_decision was never consulted"
    assert starts == 1, f"{starts} close-in attempts"
    assert pipe.controller.cfg.reverify_enabled is False
    assert "without a face" in pipe.reverify_reason
    # The policy's standoff reached the controller config.
    assert pipe.controller.cfg.reverify_standoff_m == pytest.approx(2.8 * 0.85)


def test_reverify_is_off_when_faces_are_readable_at_standoff():
    starts, pipe = _reverify_starts(_BodyLock(readable_m=10.0), seconds=40)
    assert starts == 0
    assert "readable at standoff" in pipe.reverify_reason


def test_control_diagnostics_reach_the_result():
    from pursuit.control import FollowController
    cfg = Config()
    ctl = FollowController(cfg.control, cfg.camera, subject_height_m=1.75)
    pipe = Pipeline.from_parts(cfg, detector=_Det([PERSON]), faces=_Faces(),
                               lock=_BodyLock(), controller=ctl,
                               frontend=_fe(health_gate=False))
    r = pipe.process(np.zeros((480, 640, 3), np.uint8), t_frame=0.0)
    d = r.control
    assert d is not None
    assert d.heading_source == ctl.heading_source
    assert d.follow_inhibited == ctl.follow_inhibited
    assert d.horizon_s == pytest.approx(ctl.horizon_s)


# ================================================= quality-gated naming ==

class _Face:
    def __init__(self, xyxy, quality):
        self.xyxy = np.array(xyxy, np.float32)
        self.score = 0.9
        self.embedding = np.ones(512, np.float32)
        self.quality = quality

    @property
    def w(self):
        return float(self.xyxy[2] - self.xyxy[0])

    @property
    def h(self):
        return float(self.xyxy[3] - self.xyxy[1])


class _OneFace(_Faces):
    def __init__(self, face):
        super().__init__()
        self.face = face

    def detect_in_rois(self, frame, rois):
        return [self.face]

    def embed(self, frame, face):
        pass


def _named(quality, target="alex"):
    lock = _Lock()
    lock.target_name = target
    # Faces are only ever compared with the target (review item 19).
    lock.gallery = SimpleNamespace(
        best_match=lambda e, restrict=None: (restrict, 0.9) if restrict
        else ("person2", 0.9))
    face = _Face((240, 110, 280, 160), quality)
    pipe = Pipeline.from_parts(Config(), detector=_Det([PERSON]),
                               faces=_OneFace(face), lock=lock,
                               controller=_CtlNew(),
                               frontend=_fe(health_gate=False))
    r = pipe.process(np.zeros((480, 640, 3), np.uint8), t_frame=0.0)
    return r.tracks[0].identity


def test_hud_names_only_quality_gated_faces():
    from pursuit.facequality import FaceQuality
    good = FaceQuality(50.0, 0.9, 5.0, 0.0, 0.0, True, "")
    blurred = FaceQuality(50.0, 0.9, 0.2, 0.0, 0.0, False, "blur 0.200")
    assert _named(good) == "alex"
    assert _named(blurred) is None
    # No target, no naming: nobody is identified against the gallery.
    assert _named(good, target=None) is None
