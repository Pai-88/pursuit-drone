"""Regression tests for the 2026-11-19 review fixes.

One section per fix. Each test fails on the code as it was before the fix.
"""
from __future__ import annotations

import math
import socket
import struct
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

import run
from pursuit.arbiter import Arbiter
from pursuit.config import ControlConfig, LinkConfig, LockConfig
from pursuit.control import FollowController, _Axis
from pursuit.frontend import (FileFrameSource, Frame, FrontEndConfig,
                              LatestFrameCapture, RawRecorder, VideoStatus)
from pursuit.link import DroneLink
from pursuit.lock import LockResult, LockState
from pursuit.pilot import PROFILES, HidGamepad, PilotInput
from pursuit.pipeline import FrameResult, expire_labels, label_track
from pursuit.protocol import (FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE,
                              PROTOCOL_VERSION, STATE_FAILSAFE, STATE_FLYING,
                              STATE_IDLE, STATE_LANDING, TELEM_FORMAT,
                              TELEM_MAGIC, Command, ProtocolError, Telemetry,
                              crc16_ccitt)

W, H = 1280, 720
DT = 1 / 30


def locked_at(cx, cy=H * 0.5, h=300.0):
    box = np.array([cx - 60, cy - h / 2, cx + 60, cy + h / 2], np.float32)
    return LockResult(LockState.LOCKED, xyxy=box, confidence=0.9,
                      source="face", target_name="t", commanding=True)


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeClock:
    def __init__(self, t=200.0):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


# ======================================================= 1 pause and ARM ==

class _Src:
    eof = False

    def get(self, timeout=None):
        img = np.zeros((8, 8, 3), np.uint8)
        t = time.monotonic()
        return Frame(img, t, t, 0)


class _Pump:
    def __init__(self):
        self.armed = []
        self.sent = []

    def set_armed(self, a):
        self.armed.append(a)

    def submit(self, cmd):
        self.sent.append(cmd)


class _Pilot:
    def __init__(self):
        self.deadman = True

    def poll(self, now, dt):
        return PilotInput(connected=True, deadman=self.deadman)


def _loop(pilot=None, deadman=None):
    cfg = run.Config()
    sh = run.Shared()
    pump = _Pump()
    link = SimpleNamespace(enabled=False)
    arb = Arbiter(cfg.control) if pilot is not None else None
    loop = run.VisionLoop(cfg, FrontEndConfig(), _Src(), pipe=None,
                          link=link, pump=pump, sh=sh, stats={},
                          pilot=pilot, arbiter=arb, deadman=deadman)
    return loop, sh, pump


def test_releasing_the_deadman_while_paused_clears_arm():
    pilot = _Pilot()
    loop, sh, pump = _loop(pilot=pilot)
    sh.paused = True
    assert loop.step()
    assert sh.armed is True and pump.armed[-1] is True
    pilot.deadman = False
    assert loop.step()
    assert sh.armed is False, "ARM latched through the pause"
    assert pump.armed[-1] is False
    assert not (pump.sent[-1].flags & FLAG_ARMED)


def test_no_pilot_deadman_is_also_polled_while_paused():
    dm = _Pilot()
    loop, sh, pump = _loop(deadman=dm)
    sh.paused = True
    loop.step()
    assert pump.armed[-1] is True
    dm.deadman = False
    loop.step()
    assert pump.armed[-1] is False


# ================================================= 2 non-finite telemetry ==

def _raw_telemetry(roll):
    body = struct.pack(TELEM_FORMAT[:-1], TELEM_MAGIC, PROTOCOL_VERSION, 3,
                       7, 0, 4.0, 0.8, roll, 0.0, 0.0, 50, 0, 40)
    return body + struct.pack("<H", crc16_ccitt(body))


def test_telemetry_with_nan_is_rejected_even_with_a_good_crc():
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ProtocolError):
            Telemetry.unpack(_raw_telemetry(bad))
    assert Telemetry.unpack(_raw_telemetry(2.0)).roll == pytest.approx(2.0)


def test_link_counts_nan_telemetry_as_rejected():
    link = DroneLink(LinkConfig(enabled=False))
    assert link._handle(_raw_telemetry(float("nan")), 10.0) is False
    assert link.stats.rejected == 1 and link.telemetry is None


def test_axis_resets_on_non_finite_input_instead_of_latching_nan():
    ax = _Axis(2.0, 0.2, 40.0, 0.0, 100.0)
    ax.step(5.0, DT)
    assert ax.step(float("nan"), DT) == 0.0
    out = ax.step(3.0, DT)
    assert math.isfinite(out) and out != 0.0
    assert ax.drive(float("inf"), DT) == 0.0
    assert math.isfinite(ax.relax(float("nan")))


def test_controller_survives_a_nan_attitude():
    ctl = FollowController(ControlConfig())
    for _ in range(10):
        ctl.update(locked_at(W * 0.7), W, H, DT, attitude=(0.0, 0.0))
    cmd = ctl.update(locked_at(W * 0.7), W, H, DT,
                     attitude=(float("nan"), 0.0))
    for v in (cmd.yaw_rate, cmd.pitch, cmd.alt_sp):
        assert math.isfinite(v)
    cmd = ctl.update(locked_at(W * 0.7), W, H, DT, attitude=(0.0, 0.0))
    assert math.isfinite(cmd.yaw_rate) and cmd.yaw_rate > 0.0
    assert math.isfinite(ctl.alt_sp)


# ====================================================== 3 replay time base ==

class _FakeCap:
    def __init__(self, n):
        self.n = n

    def read(self):
        if self.n <= 0:
            return False, None
        self.n -= 1
        return True, np.zeros((8, 8, 3), np.uint8)

    def release(self):
        pass


def _moving(k):
    return locked_at(W * 0.5 + 6.0 * k)


def test_replay_gives_the_same_lead_and_horizon_as_live(tmp_path,
                                                        monkeypatch):
    clock = FakeClock(200.0)
    monkeypatch.setattr(time, "monotonic", clock.now)
    monkeypatch.setattr(time, "sleep", clock.sleep)
    n, proc = 20, 0.012

    # Live: frames grabbed every 1/30 s, processed 12 ms later.
    live = FollowController(ControlConfig())
    t0 = clock.t
    live_out = []
    for k in range(n):
        t_grab = t0 + k / 30
        clock.t = t_grab + proc
        live.update(_moving(k), W, H, DT, t_frame=t_grab)
        live_out.append((live.horizon_s, live.lead_px))

    # The same frames recorded in another epoch (another boot) and replayed.
    path = str(tmp_path / "run.avi")
    with open(path + ".csv", "w") as fh:
        fh.write("frame,t_frame_s,t_grab_s,video\n")
        for k in range(n):
            t = 5000.0 + k / 30
            fh.write(f"{k},{t:.6f},{t:.6f},ok\n")
    clock.t = t0
    src = FileFrameSource(_FakeCap(n), path=path)
    rep = FollowController(ControlConfig())
    rep_out = []
    for k in range(n):
        fr = src.get()
        clock.t += proc
        rep.update(_moving(k), W, H, DT, t_frame=fr.t_frame)
        rep_out.append((rep.horizon_s, rep.lead_px))

    for (h_l, lead_l), (h_r, lead_r) in zip(live_out, rep_out):
        assert h_r == pytest.approx(h_l, abs=1e-9)
        assert lead_r == pytest.approx(lead_l, abs=1e-3)
    assert 0.0 < rep_out[-1][0] < 0.5


# ================================================ 4 sweep removed (also in
# test_control.py) ==

def test_lost_command_is_hold_with_zero_yaw():
    ctl = FollowController(ControlConfig())
    for _ in range(30):
        ctl.update(locked_at(W * 0.9), W, H, DT)
    cmd = ctl.update(LockResult(LockState.LOST, commanding=False), W, H, DT)
    assert cmd.flags & FLAG_FAILSAFE and cmd.yaw_rate == 0.0


# ========================================== 5 telemetry seq after restart ==

def _telem(seq, t_ms=0):
    return Telemetry(seq=seq, t_ms=t_ms, vbat=4.0, state=STATE_FLYING).pack()


def test_link_accepts_a_restarted_telemetry_sequence_after_silence():
    link = DroneLink(LinkConfig(enabled=False, timeout_ms=400))
    assert link._handle(_telem(1000), 10.0)
    link.stats.rtt_ms = 7.0
    link._last_rtt_stamp = 1234
    # The companion rebooted: seq starts again from 1.
    assert not link._handle(_telem(1), 10.05), "accepted inside the window"
    assert link._handle(_telem(2), 10.0 + 0.45)
    assert link.telemetry.seq == 2
    assert link.restarts == 1
    assert link.stats.rtt_ms == 0.0 and link._last_rtt_stamp == 0
    assert link._handle(_telem(3), 10.47)              # then normal order
    assert not link._handle(_telem(2), 10.48)


# ============================================================ 6 ceiling ==

def test_altitude_setpoint_never_winds_past_the_companion_ceiling():
    from test_control_angles import H as AH, PERSON, W as AW, c04, person_box
    cfg = ControlConfig(reverify_enabled=False)
    assert cfg.alt_default <= cfg.alt_ceiling_m == pytest.approx(1.0)
    cam = c04()
    ctl = FollowController(cfg, cam, subject_height_m=PERSON)
    # The subject's middle far above the aim for a long time: the loop wants
    # to climb for ever (before the fix, up to alt_max, 9 m).
    box = person_box(cam, 3.0, cam_h=0.05)
    for _ in range(600):
        cmd = ctl.update(LockResult(LockState.LOCKED, xyxy=box,
                                    confidence=0.9, source="face",
                                    target_name="t", commanding=True),
                         AW, AH, DT)
    assert cmd.alt_sp == pytest.approx(cfg.alt_ceiling_m, abs=1e-6)


def test_alt_default_is_clamped_to_a_lower_ceiling():
    cfg = ControlConfig(alt_ceiling_m=0.6, alt_default=0.8)
    ctl = FollowController(cfg)
    assert ctl.alt_sp == pytest.approx(0.6)
    ctl.reset()
    assert ctl.alt_sp == pytest.approx(0.6)


# ===================================================== 7 latency applied once

def test_video_latency_has_one_field_and_the_summary_prints_it():
    assert not hasattr(FrontEndConfig(), "video_latency_s")
    cfg = run.Config()
    cfg.control.video_latency_s = 0.050
    assert "latency 50ms" in run.front_summary(FrontEndConfig(), cfg)


def test_capture_stamp_plus_controller_counts_latency_once(monkeypatch):
    clock = FakeClock(300.0)
    monkeypatch.setattr(time, "monotonic", clock.now)
    ctl = FollowController(ControlConfig())
    t_grab = clock.t - 0.040              # grabbed 40 ms before this update
    ctl.update(locked_at(W / 2), W, H, DT, t_frame=t_grab)
    c = ctl.cfg
    want = 0.040 + c.video_latency_s + c.one_way_default_s + c.fc_response_s
    assert ctl.horizon_s == pytest.approx(want, abs=1e-9)


# ============================================================== 8 keys ==

def test_no_run_key_collides_with_the_keyboard_pilot():
    for key in run.PILOT_KEYS - {ord(" ")}:
        assert run.key_action(key, keyboard_pilot=True) is None, chr(key)
    assert run.key_action(ord("h"), True) == "spotlight"
    assert run.key_action(ord("s"), True) is None
    assert run.key_action(ord("x"), True) == "quit"
    assert run.key_action(27, True) == "quit"
    assert run.key_action(ord("q"), False) == "quit"
    assert run.key_action(ord("p"), True) == "pause"


def test_hud_and_docstring_advertise_the_same_keys():
    import inspect
    from pursuit import hud
    src = inspect.getsource(hud)
    assert "[s] spotlight" not in src and "[h] spotlight" in src
    assert "h   spotlight" in run.__doc__


# ======================================================= 9 fill aspect ==

def test_fill_aspect_is_probed_on_first_use_not_only_at_start():
    calls = []
    fill = run.FillAspect(None, probe=lambda: calls.append(1) or 1.6)
    assert calls == [] and not fill.probed
    assert fill.get() == pytest.approx(1.6)
    assert fill.get() == pytest.approx(1.6)
    assert calls == [1]
    forced = run.FillAspect(1.5, probe=lambda: calls.append(2) or 9.9)
    assert forced.get() == pytest.approx(1.5) and calls == [1]


# ===================================================== 10 raw recorder ==

def test_recorder_reports_a_writer_that_did_not_open(tmp_path, monkeypatch,
                                                     capsys):
    import pursuit.frontend as fe_mod

    class _Closed:
        def __init__(self, *a, **k):
            pass

        def isOpened(self):
            return False

        def write(self, img):
            raise AssertionError("wrote to a writer that is not open")

        def release(self):
            pass
    monkeypatch.setattr(fe_mod.cv2, "VideoWriter", _Closed)
    rec = RawRecorder(str(tmp_path / "x.avi"))
    rec.put(Frame(np.zeros((16, 16, 3), np.uint8), 0.0, 0.0, 0))
    assert rec.close(timeout=2.0)
    assert not rec.ok and rec.written == 0
    assert "RECORDING FAILED" in capsys.readouterr().err


def test_recorder_close_is_bounded_when_the_disk_stalls(tmp_path):
    rec = RawRecorder(str(tmp_path / "y.avi"), queue_len=2)
    gate = threading.Event()
    real = rec._q.get

    def stalled_get(*a, **k):
        gate.wait(5.0)
        return real(*a, **k)
    rec._q.get = stalled_get
    img = np.zeros((16, 16, 3), np.uint8)
    for i in range(10):
        rec.put(Frame(img, 0.0, 0.0, i))
    t0 = time.monotonic()
    assert rec.close(timeout=0.2) is False
    assert time.monotonic() - t0 < 1.0
    gate.set()


# ======================================================== 11 enrolment ==

def test_replace_keeps_fpv_vectors_height_and_colour(tmp_path):
    from pursuit.gallery import Gallery
    import enroll
    g = Gallery(str(tmp_path))
    rng = np.random.default_rng(0)
    v = rng.normal(size=(3, 8)).astype(np.float32)
    g.save("al", v[:2], height_m=1.81, light_rgb="magenta")
    g.append("al", v[2:], "fpv")
    new = rng.normal(size=(2, 8)).astype(np.float32)
    g.replace("al", new, "photo")
    ident = g.identities["al"]
    assert ident.domains == ["fpv", "photo", "photo"]
    assert ident.height_m == pytest.approx(1.81)
    assert ident.light_rgb is not None
    assert "1 fpv samples" in enroll.replace_prompt(ident)
    assert enroll.capture_domain(True, "fpv") == "photo"
    assert enroll.capture_domain(False, "fpv") == "fpv"


# ===================================================== 12 stale fields ==

def test_lock_config_has_no_unread_body_sustains_only():
    assert not hasattr(LockConfig(), "body_sustains_only")


def test_header_layout_check_catches_order_and_offset_errors():
    import gen_protocol_header as G
    from pursuit import protocol as P
    assert G.layout_errors(G.CMD_FIELDS, P.CMD_FORMAT) == []
    assert G.layout_errors(G.TELEM_FIELDS, P.TELEM_FORMAT) == []
    # Same total size, two fields swapped: the old total-size check passed.
    t = list(G.TELEM_FIELDS)
    i, j = [k for k, f in enumerate(t) if f[1] in ("light", "temp_c")]
    t[i], t[j] = t[j], t[i]
    assert G.layout_errors(t, P.TELEM_FORMAT)
    t = list(G.TELEM_FIELDS)
    lz = next(k for k, f in enumerate(t) if f[1] == "loop_hz")
    t.insert(lz - 1, t.pop(lz))           # uint16 moved before a float
    errs = G.layout_errors(t, P.TELEM_FORMAT)
    assert any("offset" in e for e in errs)


# ======================================================= 13 sim drone ==

@pytest.fixture
def sim():
    from sim_drone import SimDrone
    d = SimDrone(free_port(), free_port(), "127.0.0.1", 0.0, 0.0)
    d.last_cmd_at = time.monotonic()
    yield d
    d.close()


ARMED = FLAG_ARMED | FLAG_ALT_HOLD


def _fly(d):
    d.apply(Command(flags=FLAG_ALT_HOLD))
    d.apply(Command(flags=ARMED, alt_sp=0.8))
    assert d.state == STATE_FLYING
    for _ in range(100):
        d.step(0.02)


def test_sim_needs_an_unarm_then_arm_cycle(sim):
    sim.apply(Command(flags=ARMED, alt_sp=0.8))
    assert sim.state == STATE_IDLE
    sim.apply(Command(flags=FLAG_ALT_HOLD))
    sim.apply(Command(flags=ARMED, alt_sp=0.8))
    assert sim.state == STATE_FLYING


def test_sim_unarmed_in_the_air_descends_and_latches(sim):
    _fly(sim)
    assert sim.alt > 0.5
    sim.apply(Command(flags=FLAG_ALT_HOLD))
    assert sim.state == STATE_LANDING
    for _ in range(200):
        sim.step(0.02)
    assert sim.state == STATE_IDLE and sim.alt == 0.0
    sim.apply(Command(flags=ARMED, alt_sp=0.8))
    assert sim.state == STATE_IDLE, "re-armed without an un-arm first"


def test_sim_failsafe_escalates_to_a_committed_landing(sim):
    from sim_drone import FAILSAFE_LAND_S
    _fly(sim)
    sim.apply(Command(flags=ARMED | FLAG_FAILSAFE))
    assert sim.state == STATE_FAILSAFE
    for _ in range(int(FAILSAFE_LAND_S / 0.02) + 2):
        sim.last_cmd_at = time.monotonic()        # link alive throughout
        sim.step(0.02)
    assert sim.state == STATE_LANDING
    sim.apply(Command(flags=ARMED, alt_sp=0.8))
    assert sim.state == STATE_LANDING, "a committed landing was abandoned"


def test_sim_altitude_does_not_chase_the_setpoint_on_the_ground(sim):
    sim.cmd_alt = 1.0
    for _ in range(50):
        sim.step(0.02)
    assert sim.state == STATE_IDLE and sim.alt == 0.0


# =================================================== 14 smaller items ==

def test_identity_labels_clear_on_a_contradicting_face_and_expire():
    tr = SimpleNamespace(identity=None, identity_score=0.0, identity_t=None)
    label_track(tr, "person2", 0.6, 0.36, now=1.0)
    assert tr.identity == "person2"
    expire_labels([tr], now=5.0, ttl_s=10.0)
    assert tr.identity == "person2"
    label_track(tr, "person2", 0.1, 0.36, now=6.0)        # face says otherwise
    assert tr.identity is None
    label_track(tr, "person2", 0.6, 0.36, now=7.0)
    expire_labels([tr], now=17.5, ttl_s=10.0)
    assert tr.identity is None


def test_no_video_rebuild_keeps_the_control_diagnostics():
    diag = object()
    r = FrameResult(None, [], [], [], LockResult(LockState.SEARCHING),
                    Command(), None, 3, t_frame=1.0, control=diag)
    out = r.with_video(VideoStatus(False, "none", 0.3, True), fresh=False)
    assert out.control is diag and out.frame_id == 3 and not out.fresh
    assert r.video.ok, "the original result was modified"


class _BlockingCam:
    def __init__(self):
        self.gate = threading.Event()
        self.in_read = False
        self.released_during_read = False
        self.released = 0

    def read(self):
        self.in_read = True
        self.gate.wait(5.0)
        self.in_read = False
        return False, None

    def release(self):
        if self.in_read:
            self.released_during_read = True
        self.released += 1


def test_capture_close_never_releases_under_a_blocked_read():
    cam = _BlockingCam()
    cap = LatestFrameCapture(cam).start()
    time.sleep(0.05)
    assert cap.close(timeout=0.05) is False
    assert cam.released == 0
    cam.gate.set()
    deadline = time.monotonic() + 2.0
    while cam.released == 0 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert cam.released == 1 and not cam.released_during_read


class _HidDev:
    def __init__(self):
        self.queue = []

    def read(self, n):
        return self.queue.pop(0) if self.queue else b""


def _pad(profile):
    pad = HidGamepad.__new__(HidGamepad)
    pad.dz, pad.profile, pad.dev = 0.08, profile, _HidDev()
    pad.last_report = b""
    pad._timeout_override = None
    pad._last_report_at = None
    return pad


def test_a_silent_gamepad_releases_the_deadman():
    ds = next(p for p in PROFILES if p.name.startswith("DualSense"))
    pad = _pad(ds)
    report = bytearray(64)
    report[6] = 255                                    # R2 fully squeezed
    pad.dev.queue.append(bytes(report))
    assert pad.poll(0.0, DT).deadman
    assert pad.poll(0.1, DT).deadman                   # quiet, but recent
    assert not pad.poll(0.35, DT).deadman, "silent pad still holds ARM"
    pad.dev.queue.append(bytes(report))
    assert pad.poll(0.4, DT).deadman


def test_a_pad_that_reports_on_change_has_no_silence_timeout():
    xb = next(p for p in PROFILES if p.name.startswith("Xbox"))
    assert xb.report_timeout_s is None
