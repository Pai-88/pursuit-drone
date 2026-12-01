"""The onboard app on the host: the fake `maix` package (fake_maix.py), a
scripted companion on the UART, and the real shared code in between."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

TESTS = os.path.dirname(os.path.abspath(__file__))
VISION = os.path.dirname(TESTS)
sys.path[:0] = [VISION, TESTS]

import fake_maix                                                 # noqa: E402

from pursuit import consent                                      # noqa: E402
from pursuit.face import ARCFACE_TEMPLATE                        # noqa: E402
from pursuit.facequality import FaceQuality                      # noqa: E402
from pursuit.gallery import Gallery                              # noqa: E402
from pursuit import protocol as P  # noqa: E402
from pursuit.protocol import (FLAG_ARMED, FLAG_FAILSAFE, FLAG_LOCKED,  # noqa
                              FLAG_REQ_HOLD, FLAG_REQ_LAND, MODE_FOLLOW,
                              MODE_GROUNDED, MODE_IDLE, ST_ATT_VALID,
                              ST_FC_ALIVE, ST_FC_ARMED, ST_HEIGHT_VALID,
                              TOF_ZONES, ZONE_ABSENT, ZONE_VALID, Deframer,
                              OnboardCommand, OnboardTelemetry, TofFrame,
                              Zone, decode_onboard, encode_frame)


@pytest.fixture(autouse=True)
def maix():
    fake_maix.install()
    yield
    fake_maix.uninstall()


# ------------------------------------------------------------ portrait --
@pytest.mark.parametrize("rot", [90, 270])
def test_portrait_map_matches_numpy_rot90(rot):
    from maixcam.camera import PortraitMap
    W, H = 32, 18
    m = PortraitMap(W, H, rot)
    a = np.arange(W * H).reshape(H, W)
    b = np.rot90(a, 1 if rot == 90 else 3)
    assert b.shape == (W, H) and m.portrait_size == (H, W)
    for (x, y) in [(0, 0), (5, 3), (W - 1, H - 1), (17, 9)]:
        u, v = m.to_portrait(x + 0.5, y + 0.5)          # pixel centres
        assert b[int(v), int(u)] == a[y, x]
        xs, ys = m.to_sensor(u, v)
        assert (xs, ys) == pytest.approx((x + 0.5, y + 0.5))
    box = (3.0, 2.0, 11.0, 7.0)
    assert m.box_to_sensor(m.box_to_portrait(box)) == pytest.approx(box)


def test_camera_reads_upright_frames_and_crops_the_head_at_5hz():
    from maixcam.camera import CameraSettings, PortraitCamera
    clock = SimpleNamespace(t=100.0)
    cam = PortraitCamera(CameraSettings(), clock=lambda: clock.t)
    f = cam.read()
    assert (f.width, f.height) == (180, 320) and f.bgr.shape == (320, 180, 3)
    assert f.exposure_s == pytest.approx(100.0 - 0.035)
    assert cam.read().index == f.index + 1
    box = (70.0, 100.0, 110.0, 260.0)
    c = cam.face_crop(box, 100.0)
    assert c is not None and c.scale == pytest.approx(8.0)
    assert cam.face_crop(box, 100.05) is None            # 5 Hz
    assert cam.face_crop(box, 100.21) is not None
    # the crop is the head region at full resolution, upright
    x1, y1, x2, y2 = c.det_box
    assert x1 <= 90 <= x2 and y1 <= 100 + 0.1 * 160 and y2 < 260
    h, w = c.bgr.shape[:2]
    assert w == pytest.approx((x2 - x1) * 8, abs=2)
    assert h == pytest.approx((y2 - y1) * 8, abs=2)


def test_face_stage_maps_back_and_refuses_two_faces():
    from maixcam.camera import FaceCrop
    from maixcam.models import FaceStage
    rng = np.random.default_rng(2)
    bgr = rng.integers(0, 255, (200, 160, 3)).astype(np.uint8)
    crop = FaceCrop(fake_maix.Image(bgr), bgr, (50.0, 80.0, 70.0, 105.0), 8.0)
    pts = (ARCFACE_TEMPLATE * (60 / 112.0) + [40, 50]).reshape(-1).tolist()
    feat = rng.normal(size=128).tolist()
    fake_maix.FaceRecognizer.script = lambda img: [
        fake_maix.Obj(40, 50, 60, 60, score=0.9, points=pts, feature=feat)]
    stage = FaceStage("d.mud", "f.mud")
    face, why = stage.read(crop)
    assert why == "" and face.px_scale == 8.0
    assert face.xyxy[0] == pytest.approx(50 + 40 / 8)
    assert face.xyxy[3] == pytest.approx(80 + 110 / 8)
    assert np.linalg.norm(face.embedding) == pytest.approx(1.0)
    assert face.quality.size_px == pytest.approx(60.0)
    fake_maix.FaceRecognizer.script = lambda img: [
        fake_maix.Obj(10, 10, 40, 40, points=pts, feature=feat),
        fake_maix.Obj(100, 100, 40, 40, points=pts, feature=feat)]
    face, why = stage.read(crop)
    assert face is None and "two faces" in why
    fake_maix.FaceRecognizer.script = None


def test_detector_keeps_people_and_clips_to_the_frame():
    from maixcam.camera import PortraitFrame
    from maixcam.models import PersonDetector
    fake_maix.YOLO11.script = lambda img, model: [
        fake_maix.Obj(-5, 10, 40, 100, class_id=0, score=0.8),
        fake_maix.Obj(50, 50, 30, 30, class_id=2, score=0.9)]
    det = PersonDetector("p.mud")
    out = det(PortraitFrame(1, 0.0, None, None, 180, 320))
    assert len(out) == 1 and out[0].xyxy[0] == 0.0 and out[0].area > 0
    fake_maix.YOLO11.script = None


def test_uart_pins_and_watchdog_go_through_the_hal():
    from maixcam import hal
    fake_maix.PIN_CALLS.clear()
    port = hal.open_uart("/dev/ttyS1", 460800, {"A18": "UART1_RX",
                                                "A19": "UART1_TX"})
    assert port.device == "/dev/ttyS1" and port.baud == 460800
    assert ("A18", "UART1_RX") in fake_maix.PIN_CALLS
    assert hal.watchdog(2000).feed() == 0
    assert hal.versions()["maixpy"] == "4.12.5"


# ---------------------------------------------------------------- link --
def telem(clock_ms, **kw):
    base = dict(seq=1, clock_ms=clock_ms, mode=MODE_IDLE,
                status=ST_ATT_VALID | ST_HEIGHT_VALID | ST_FC_ALIVE,
                height_m=0.0, rear=Zone(ZONE_ABSENT, 0))
    base.update(kw)
    return OnboardTelemetry(**base)


def test_uart_link_reads_telemetry_tof_and_times_them():
    from maixcam.uart_link import UartLink, ms_of
    clock = SimpleNamespace(t=50.0)
    port = fake_maix.UART("/dev/ttyS1", 460800)
    link = UartLink(port, clock=lambda: clock.t)
    off = 123456
    cmd = OnboardCommand(seq=7, t_ms=ms_of(49.98), exposure_ms=ms_of(49.95),
                         frame=3)
    assert link.send(cmd)
    got = Deframer().feed(bytes(port.tx))
    assert decode_onboard(got[0].payload).seq == 7
    t = telem(ms_of(50.0) + off, echo_t_ms=cmd.t_ms, echo_age_ms=4,
              roll_deg=2.0, pitch_deg=-3.0, yaw_deg=90.0)
    port.rx += encode_frame(t.pack())
    tof = TofFrame(seq=1, clock_ms=ms_of(49.97) + off,
                   front=tuple(Zone(ZONE_VALID, 3000) for _ in range(TOF_ZONES)))
    port.rx += encode_frame(tof.pack())
    assert link.poll() == 2
    assert link.rtt_ms == pytest.approx(16, abs=1)          # 20 - 4
    assert link.clock_offset_ms == pytest.approx(off, abs=2)
    assert link.tof_age_s(49.99) == pytest.approx(0.02, abs=0.003)
    assert link.on_ground() and not link.fc_armed()
    assert not link.rear_clear()                            # no rear sensor
    assert link.attitude_history.at(50.0)[0] == pytest.approx(2.0)
    clock.t = 50.5                                          # stale
    assert not link.on_ground() and link.height_m() is None


@pytest.mark.parametrize("state,mm,clear", [
    (P.ZONE_VALID, P.REAR_CLEAR_MM, True),
    (P.ZONE_VALID, P.REAR_CLEAR_MM - 1, False),
    (P.ZONE_VALID, 2450, True),
    (P.ZONE_NO_RETURN, P.REAR_CLEAR_MM, True),      # an empty room
    (P.ZONE_NO_RETURN, 600, False),                 # a guard lowered by the bench
    (P.ZONE_FLOOR, 1400, True),
    (P.ZONE_FLOOR, P.REAR_CLEAR_MM - 1, False),
    (P.ZONE_INVALID, 2000, False),
    (P.ZONE_MASKED, 2000, False),
    (P.ZONE_BLIND, 0, False),
    (P.ZONE_ABSENT, 0, False),
])
def test_rear_clear_is_the_companions_rule(state, mm, clear):
    """The companion's shield_rear_clear on the same words: firmware
    test_tof, test_the_companion_and_the_vision_agree_when_the_rear_is_clear."""
    from maixcam.uart_link import UartLink, ms_of
    clock = SimpleNamespace(t=50.0)
    port = fake_maix.UART("/dev/ttyS1", 460800)
    link = UartLink(port, clock=lambda: clock.t)
    port.rx += encode_frame(telem(ms_of(50.0), rear=Zone(state, mm)).pack())
    assert link.poll() == 1
    assert link.rear_clear() is clear
    clock.t = 50.5                                          # stale
    assert not link.rear_clear()


def test_rear_clear_has_one_source_and_stays_over_the_stop():
    """One number, protocol.py's: 0.80 m, in the generated header, with no
    device setting beside it, and never under the shield's stop (0.588 m)."""
    from maixcam.settings import DeviceSettings
    assert P.REAR_CLEAR_MM == 800
    v, T, a, C = 0.5, 0.35, 2.0, 0.35                       # shield.h
    assert P.REAR_CLEAR_M >= v * T + v * v / (2 * a) + C
    assert not hasattr(DeviceSettings(), "rear_clear_m")
    root = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    with open(os.path.join(root, "firmware", "include",
                           "pursuit_link.h")) as fh:
        assert f"PURSUIT_REAR_CLEAR_MM     {P.REAR_CLEAR_MM}u" in fh.read()
    with open(os.path.join(root, "firmware", "src", "companion",
                           "tof.h")) as fh:
        assert "rear_guard_mm = PURSUIT_REAR_CLEAR_MM;" in fh.read()


# ------------------------------------------------------------ gestures --
def kps_for(box, shape):
    x1, y1, x2, y2 = box
    cx, h = (x1 + x2) / 2, y2 - y1
    sw = 0.22 * h
    k = np.full((17, 2), np.nan, np.float32)
    k[0] = (cx, y1 + 0.07 * h)
    k[5], k[6] = (cx - sw / 2, y1 + 0.18 * h), (cx + sw / 2, y1 + 0.18 * h)
    sy = y1 + 0.18 * h
    if shape == "hold":
        k[7], k[8] = (cx - 0.6 * sw, y1 + 0.05 * h), (cx + 0.6 * sw,
                                                     y1 + 0.05 * h)
        k[9], k[10] = (cx - 0.6 * sw, y1 - 0.08 * h), (cx + 0.6 * sw,
                                                      y1 - 0.08 * h)
    elif shape == "land":
        k[7], k[8] = (cx - 1.0 * sw, sy), (cx + 1.0 * sw, sy)
        k[9], k[10] = (cx - 1.6 * sw, sy), (cx + 1.6 * sw, sy)
    else:                                                   # walking
        k[7], k[8] = (cx - 0.55 * sw, y1 + 0.38 * h), (cx + 0.6 * sw,
                                                      y1 + 0.36 * h)
        k[9], k[10] = (cx - 0.5 * sw, y1 + 0.55 * h), (cx + 0.7 * sw,
                                                      y1 + 0.5 * h)
    return k


def test_gestures_hold_and_land_only_after_consecutive_reads():
    from maixcam.gestures import HOLD, LAND, GestureFilter, classify
    box = (60.0, 80.0, 120.0, 260.0)
    assert classify(kps_for(box, "hold")) == HOLD
    assert classify(kps_for(box, "land")) == LAND
    assert classify(kps_for(box, "walk")) is None
    g = GestureFilter()
    t = 0.0
    for i in range(4):
        g.update(kps_for(box, "land"), t)
        t += 0.2
    assert g.request is None                       # 4 reads: not yet
    g.update(kps_for(box, "land"), t)
    assert g.request == LAND
    g.update(kps_for(box, "walk"), t + 0.2)
    assert g.land                                  # latched
    g.clear_requests()
    assert g.request is None
    g2 = GestureFilter()
    for i in range(5):                             # a gap breaks the count
        g2.update(kps_for(box, "hold"), i * 0.2 + (1.0 if i == 3 else 0.0))
    assert not g2.hold


# ------------------------------------------------------------ recorder --
def test_recording_needs_a_valid_consent_record(tmp_path):
    from maixcam.recorder import RecordConfig, Recorder, check_consent
    today = dt.date(2026, 12, 1)
    cfile = tmp_path / "consent.json"
    cfg = RecordConfig(root=str(tmp_path / "s"), consent_file=str(cfile))
    rec = Recorder(cfg, encoder_factory=lambda p: fake_maix.Encoder(p))
    rec.start({"target": "owner"}, today=today)
    assert rec.encoder is None and "no consent" in rec.why_no_video
    rec.frame({"f": 1, "box": [1, 2, 3, 4]}, image=object())
    rec.close()
    good = {"consent_ref": "C-1", "purpose": "gate evidence",
            "everyone_present_agreed": True, "adults_only": True,
            "date": "2026-12-01", "expires": "2026-12-01"}
    cfile.write_text(json.dumps(good))
    assert check_consent(str(cfile), today)[0] is not None
    for bad in ({"everyone_present_agreed": False}, {"purpose": "fun"},
                {"expires": "2026-11-30"}, {"consent_ref": ""}):
        cfile.write_text(json.dumps({**good, **bad}))
        assert check_consent(str(cfile), today)[0] is None
    cfile.write_text(json.dumps(good))
    rec = Recorder(cfg, encoder_factory=lambda p: fake_maix.Encoder(p),
                   clock=lambda: time.time() + 2)
    d = rec.start({"target": "owner"}, today=today)
    rec.frame({"f": 1}, image=object())
    assert rec.encoder.frames == 1
    rec.close()
    meta = json.load(open(os.path.join(d, "meta.json")))
    assert meta["consent_ref"] == "C-1" and meta["video"] is True


def test_sessions_older_than_retention_are_purged_unless_cleared(tmp_path):
    from maixcam.recorder import purge
    root = tmp_path / "s"
    for name, age_days, cleared in (("old", 40, False), ("kept", 40, True),
                                    ("new", 3, False)):
        d = root / name
        d.mkdir(parents=True)
        (d / "meta.json").write_text(json.dumps(
            {"started_unix": time.time() - age_days * 86400}))
        if cleared:
            (d / "cleared.json").write_text("{}")
    assert purge(str(root), 30.0) == ["old"]
    assert sorted(os.listdir(root)) == ["kept", "new"]


# ----------------------------------------------------------- the app --
PERSON_BOX = np.array([75.0, 90.0, 105.0, 250.0], np.float32)


class FakeCamera:
    def __init__(self, clock):
        from maixcam.camera import FaceScheduler
        self.clock, self.index, self.scale = clock, 0, 8.0
        self.sched = FaceScheduler(5.0)

    def read(self):
        from maixcam.camera import PortraitFrame
        self.index += 1
        return PortraitFrame(self.index, self.clock.t - 0.035, None,
                             np.zeros((320, 180, 3), np.uint8), 180, 320)

    def face_crop(self, box, now):
        if not self.sched.due(now):
            return None
        self.sched.took(now)
        self.crops = getattr(self, "crops", 0) + 1
        x1, y1, x2, y2 = box
        return SimpleNamespace(box=tuple(box))


class FakeFaces:
    def __init__(self, vec):
        self.vec, self.boxes = vec, []

    def read(self, crop):
        from maixcam.models import DeviceFace
        x1, y1, x2, y2 = crop.box
        self.boxes.append(crop.box)
        cx, w = (x1 + x2) / 2, (x2 - x1) * 0.4
        fb = (cx - w / 2, y1 + 4, cx + w / 2, y1 + 4 + w)
        kps = ARCFACE_TEMPLATE * (w / 112.0) + [fb[0], fb[1]]
        q = FaceQuality(75.0, 0.95, 5.0, 0.0, 0.0, True)
        return DeviceFace(fb, 0.95, kps, self.vec, q, 8.0), ""


class FakeDetector:
    def __init__(self):
        self.people = [PERSON_BOX]

    def __call__(self, frame):
        from maixcam.models import Det
        return [Det(b, 0.9) for b in self.people]


class FakePose:
    def __init__(self):
        self.shape = "walk"

    def read(self, frame):
        return [(tuple(PERSON_BOX), kps_for(PERSON_BOX, self.shape))]


def make_app(tmp_path, validated=False, **dev_kw):
    from maixcam.main import OnboardApp
    from maixcam.settings import load_settings
    from maixcam.uart_link import UartLink
    cfg, dev = load_settings(os.path.join(VISION, "configs",
                                          "maixcam_device.yaml"))
    dev.target = "owner"
    dev.gallery = str(tmp_path / "targets")
    dev.faces.thresholds_validated = validated
    for k, v in dev_kw.items():
        setattr(dev, k, v)
    vec = np.random.default_rng(11).normal(size=128).astype(np.float32)
    vec /= np.linalg.norm(vec)
    g = Gallery(dev.gallery, require_consent=True, match_domains=("maixcam",))
    g.save("owner", np.stack([vec] * 3), height_m=1.75,
           domains=["maixcam"] * 3)
    consent.log_event(dev.gallery, "owner", "enrol", "C-7", "enrol+follow",
                      True, (dt.date.today() + dt.timedelta(days=30)).isoformat())
    clock = SimpleNamespace(t=500.0)
    port = fake_maix.UART("/dev/ttyS1", 460800)
    link = UartLink(port, clock=lambda: clock.t)
    app = OnboardApp(cfg, dev, camera=FakeCamera(clock), detector=FakeDetector(),
                     faces=FakeFaces(vec), pose=FakePose(), link=link,
                     clock=lambda: clock.t)
    return app, clock, port


def drive(app, clock, port, n, telemetry=None, tof_mm=None, dt_s=1 / 30):
    from maixcam.uart_link import ms_of
    rows = []
    for _ in range(n):
        clock.t += dt_s
        if telemetry is not None:
            port.rx += encode_frame(telemetry(ms_of(clock.t) + 1000).pack())
        if tof_mm is not None:
            zones = tuple(Zone(ZONE_VALID, tof_mm) for _ in range(TOF_ZONES))
            port.rx += encode_frame(TofFrame(
                clock_ms=ms_of(clock.t - 0.02) + 1000, front=zones).pack())
        rows.append(app.step())
    return rows


def sent(port):
    return [decode_onboard(f.payload) for f in Deframer().feed(bytes(port.tx))]


def test_app_refuses_to_start_without_an_enrolled_target(tmp_path):
    from maixcam.main import OnboardApp
    from maixcam.settings import DeviceSettings
    from pursuit.config import Config
    dev = DeviceSettings(gallery=str(tmp_path))
    with pytest.raises(SystemExit):
        OnboardApp(Config(), dev, camera=None, detector=None, faces=None,
                   pose=None, link=None)


def test_ground_binding_needs_the_candidates_hands_up(tmp_path):
    app, clock, port = make_app(tmp_path)
    ground = lambda ms: telem(ms)                         # noqa: E731
    rows = drive(app, clock, port, 45, telemetry=ground)
    assert rows[-1]["pending"] and rows[-1]["lock"] == "SEARCHING"
    cmds = sent(port)
    assert all(c.flags & FLAG_FAILSAFE for c in cmds)       # not steering
    assert not any(c.flags & FLAG_ARMED for c in cmds)       # unvalidated
    app.pose.shape = "hold"
    rows = drive(app, clock, port, 45, telemetry=ground)
    assert rows[-1]["lock"] == "LOCKED"
    # faces were read of this one person only, at about 5 Hz
    assert len(app.faces.boxes) <= int(90 / 30 * 5) + 2


def test_flight_uses_the_tof_range_and_carries_the_land_request(tmp_path):
    app, clock, port = make_app(tmp_path, validated=True)
    app.pose.shape = "hold"
    drive(app, clock, port, 90, telemetry=lambda ms: telem(ms))
    assert app.lock.state.value == "LOCKED"
    app.pose.shape = "walk"
    flying = lambda ms: telem(ms, mode=MODE_FOLLOW, height_m=0.8,  # noqa
                              status=ST_ATT_VALID | ST_HEIGHT_VALID
                              | ST_FC_ALIVE | ST_FC_ARMED)
    port.tx.clear()
    # the fixture's box reads 2.0 m, so zones at 2.0 m pass the camera gate
    rows = drive(app, clock, port, 30, telemetry=flying, tof_mm=2000)
    assert rows[-1]["range_src"] == "tof"
    assert rows[-1]["range"] == pytest.approx(2.0, rel=0.08)
    cmds = sent(port)
    assert cmds[-1].flags & FLAG_ARMED and cmds[-1].flags & FLAG_LOCKED
    assert all(c.exposure_ms <= c.t_ms for c in cmds)
    assert [c.frame for c in cmds] == sorted(c.frame for c in cmds)
    app.pose.shape = "land"
    port.tx.clear()
    drive(app, clock, port, 45, telemetry=flying, tof_mm=2000)
    assert sent(port)[-1].flags & FLAG_REQ_LAND
    # the latch clears once the companion is down
    drive(app, clock, port, 3, telemetry=lambda ms: telem(
        ms, mode=MODE_GROUNDED))
    assert not app.gestures.land


def test_the_onboard_app_runs_the_camera_gate_and_the_crouch_rule(tmp_path):
    app, clock, port = make_app(tmp_path, validated=True)
    app.pose.shape = "hold"
    drive(app, clock, port, 90, telemetry=lambda ms: telem(ms))
    app.pose.shape = "walk"
    flying = lambda ms: telem(ms, mode=MODE_FOLLOW, height_m=0.8,  # noqa
                              status=ST_ATT_VALID | ST_HEIGHT_VALID
                              | ST_FC_ALIVE | ST_FC_ARMED)
    rows = drive(app, clock, port, 30, telemetry=flying, tof_mm=2000)
    assert rows[-1]["range_src"] == "tof" and rows[-1]["upright"]
    # zones on a wall 1 m behind the 2.0 m box are not the person
    rows = drive(app, clock, port, 10, telemetry=flying, tof_mm=3000)
    assert rows[-1]["range_src"] == "camera"
    assert rows[-1]["range"] == pytest.approx(2.0, rel=0.08)
    assert rows[-1]["upright"] and not rows[-1]["crouch_onset"]


def test_a_stall_drops_arm_and_lock_and_the_air_never_rebinds(tmp_path):
    app, clock, port = make_app(tmp_path, validated=True)
    app.pose.shape = "hold"
    drive(app, clock, port, 90, telemetry=lambda ms: telem(ms))
    flying = lambda ms: telem(ms, mode=MODE_FOLLOW, height_m=0.8,  # noqa
                              status=ST_ATT_VALID | ST_HEIGHT_VALID
                              | ST_FC_ALIVE | ST_FC_ARMED)
    drive(app, clock, port, 10, telemetry=flying)
    port.tx.clear()
    row = drive(app, clock, port, 1, telemetry=flying, dt_s=0.2)[0]
    assert row["stall"]
    c = sent(port)[-1]
    assert not c.flags & FLAG_ARMED and not c.flags & FLAG_LOCKED
    # the person leaves; in the air the lock is never bound again
    app.detector.people = []
    drive(app, clock, port, 90, telemetry=flying)
    app.detector.people = [PERSON_BOX]
    rows = drive(app, clock, port, 60, telemetry=flying)
    assert rows[-1]["lock"] == "SEARCHING"
    assert all(c.flags & FLAG_FAILSAFE for c in sent(port)[-30:])


def test_unvalidated_thresholds_never_arm(tmp_path):
    app, clock, port = make_app(tmp_path, validated=False)
    app.pose.shape = "hold"
    drive(app, clock, port, 90, telemetry=lambda ms: telem(ms))
    assert app.lock.state.value == "LOCKED"
    assert not any(c.flags & FLAG_ARMED for c in sent(port))


def test_log_rows_hold_no_identity_data(tmp_path):
    app, clock, port = make_app(tmp_path)
    rows = drive(app, clock, port, 20, telemetry=lambda ms: telem(ms))
    text = json.dumps(rows)
    assert "owner" not in text and "embedding" not in text
