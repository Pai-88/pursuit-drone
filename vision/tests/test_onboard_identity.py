"""Identity rules added for the onboard build (review items 9, 46, 47 and the
perception review's readable-range and edge checks). Thresholds unchanged:
the laptop's 0.36 match and 0.15 veto."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_identity_safety import (FRAME, BoxReid, Face, FTrack,  # noqa: E402
                                  acquire, at_cosine, make_lock, unit)

from pursuit.config import LockConfig                            # noqa: E402
from pursuit.facequality import (FACE_TO_BODY, ReadableRange,    # noqa: E402
                                 ReverifyPolicyConfig, reverify_policy)
from pursuit.geometry import CameraModel                         # noqa: E402
from pursuit.lock import LockState                               # noqa: E402

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lock_with(tmp_path, reid=None, **lock_kw):
    return make_lock(tmp_path, reid=reid, lock_cfg=LockConfig(**lock_kw))


# ---------------------------------------------- body re-acquisition (9) --
def test_body_reacquisition_is_off_by_default(tmp_path):
    """AA-03, PCP-03, IDML-02: after a total loss the body model alone may
    not take the lock back; the loss ends in the failsafe."""
    assert LockConfig().reacquire_enabled is False
    reid = BoxReid()
    body = unit(21, 768)
    reid.by_x[400] = body
    lock, vec = make_lock(tmp_path, reid=reid)
    t = acquire(lock, vec)
    for _ in range(4):                                  # bank fills
        t += 1 / 30
        lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t)
    t += 3.0                                            # gone: LOST
    lock.update(FRAME, [], {}, now=t)
    assert lock.target_id is None
    reid.by_x[700] = body                               # same body, elsewhere
    for _ in range(20):
        t += 1 / 30
        r = lock.update(FRAME, [FTrack(9, 700)], {}, now=t)
    assert r.state is LockState.SEARCHING


# ------------------------------------------------------ veto latch (47) --
def test_a_veto_stops_steering_at_once_and_stays_on_that_track(tmp_path):
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec)
    stranger = at_cosine(vec, 0.0, seed=5)
    r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(stranger)}, now=t)
    assert not r.commanding and r.ambiguous
    r = lock.update(FRAME, [FTrack(1, 400)], {}, now=t + 1 / 30)
    assert not r.commanding, "steered at the vetoed person"
    r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t + 2 / 30)
    assert r.state is LockState.LOCKED and r.commanding


# ------------------------------------- face-anchored learning (PCP-03) --
def test_the_bank_learns_the_turn_in_the_window_after_a_face(tmp_path):
    reid = BoxReid()
    front = unit(21, 768)
    reid.by_x[400] = front
    lock, vec = make_lock(tmp_path, reid=reid)
    t = acquire(lock, vec)
    n0 = len(lock.memory.face)
    rear = at_cosine(front, 0.2, seed=3)                # unlike the front
    reid.by_x[400] = rear
    r = lock.update(FRAME, [FTrack(1, 400)], {}, now=t + 0.5)
    assert r.state is LockState.LOCKED and r.source == "body"
    assert len(lock.memory.face) == n0 + 1               # rear view learned
    # after the window the learned rear view sustains the lock on its own
    r = lock.update(FRAME, [FTrack(1, 400)], {}, now=t + 1.0)
    assert r.state is LockState.LOCKED


def test_no_learning_from_a_clipped_box_or_after_an_overlap(tmp_path):
    reid = BoxReid()
    front = unit(21, 768)
    reid.by_x[400] = front
    lock, vec = make_lock(tmp_path, reid=reid)
    t = acquire(lock, vec)
    n0 = len(lock.memory.face)
    reid.by_x[400] = at_cosine(front, 0.2, seed=4)
    clipped = FTrack(1, 400, cy=FRAME.shape[0] - 90, h=200)   # off the bottom
    lock.update(FRAME, [clipped], {}, now=t + 0.1)
    assert len(lock.memory.face) == n0
    lock2, vec2 = make_lock(tmp_path, reid=reid)
    reid.by_x[400] = front
    t = acquire(lock2, vec2)
    reid.by_x[420] = at_cosine(front, 0.1, seed=6)
    lock2.update(FRAME, [FTrack(1, 400), FTrack(2, 420)], {}, now=t + 0.1)
    reid.by_x[400] = at_cosine(front, 0.2, seed=4)
    n1 = len(lock2.memory.face)
    r = lock2.update(FRAME, [FTrack(1, 400)], {}, now=t + 0.2)
    assert len(lock2.memory.face) == n1, "learned after an overlap"
    assert r.source != "body" or r.confidence > 0.5


# --------------------------------------------- acquisition guards (46) --
def test_acquisition_waits_for_the_accept_and_times_out(tmp_path):
    lock, vec = lock_with(tmp_path, acquire_needs_accept=True)
    t = 0.0
    for _ in range(8):
        r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t)
        t += 1 / 30
    assert r.state is LockState.SEARCHING and r.pending
    assert not r.commanding and lock.pending_id == 1
    assert not lock.accept(track_id=2)                  # not the candidate
    assert lock.accept(track_id=1)
    r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t)
    assert r.state is LockState.LOCKED and r.commanding
    # a candidate nobody accepts is dropped after accept_timeout_s
    lock2, vec2 = lock_with(tmp_path, acquire_needs_accept=True)
    t = 0.0
    for _ in range(8):
        lock2.update(FRAME, [FTrack(1, 400)], {1: Face(vec2)}, now=t)
        t += 1 / 30
    r = lock2.update(FRAME, [FTrack(1, 400)], {}, now=t + 5.5)
    assert not r.pending and lock2.pending_id is None


def test_binding_only_on_the_ground_with_one_person(tmp_path):
    lock, vec = lock_with(tmp_path, acquire_on_ground_only=True,
                          acquire_single_person=True)
    lock.set_context(on_ground=False, armed=True)
    t = 0.0
    for _ in range(10):
        r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t)
        t += 1 / 30
    assert r.state is LockState.SEARCHING and "ground" in r.note
    lock.set_context(on_ground=True, armed=False)
    for _ in range(10):
        r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)],
                        {1: Face(vec)}, now=t)
        t += 1 / 30
    assert r.state is LockState.SEARCHING and "more than one" in r.note
    for _ in range(8):
        r = lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=t)
        t += 1 / 30
    assert r.state is LockState.LOCKED


def test_no_identity_transfer_while_armed(tmp_path):
    lock, vec = lock_with(tmp_path, transfer_while_armed=False)
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, 900)])
    lock.set_context(on_ground=False, armed=True)
    for _ in range(10):
        r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)],
                        {2: Face(vec)}, now=t)
        t += 1 / 30
    assert lock.target_id == 1


# --------------------------------- readable range and edge (PCP-02, IDML-07)
def test_face_to_body_prior_is_the_width_ratio():
    assert FACE_TO_BODY == pytest.approx(0.083)


def test_c04_prior_turns_reverify_off_below_the_floor():
    """IDML-07's host test: the C04 profile, a 1.75 m subject, prior only."""
    cam = CameraModel.from_yaml(os.path.join(VISION, "configs",
                                             "c04_uncalibrated.yaml"))
    readable = ReadableRange().range_m(1.75, cam.fy, 28.0)
    d = reverify_policy(readable, 3.0, ReverifyPolicyConfig())
    assert not d.enabled and "1.5 m floor" in d.reason


def test_gc4653_full_crops_read_faces_at_the_standoff():
    cam = CameraModel.from_yaml(os.path.join(VISION, "configs",
                                             "gc4653_portrait.yaml"))
    readable = ReadableRange().range_m(1.75, cam.fy, 28.0)
    assert readable > 3.0 / ReverifyPolicyConfig().margin
    d = reverify_policy(readable, 3.0, ReverifyPolicyConfig())
    assert not d.enabled and "readable at standoff" in d.reason


def test_readable_range_ignores_clipped_boxes_and_scales_crops(tmp_path):
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec)
    lock.readable = ReadableRange()
    edge = FTrack(1, 400, cy=FRAME.shape[0] - 99, h=200)     # bottom clipped
    lock.update(FRAME, [edge], {1: Face(vec, xyxy=(380, 270, 410, 300))},
                now=t)
    assert lock.readable.samples == 0
    crop_face = Face(vec, xyxy=(370, 270, 430, 330))          # 60 crop px
    crop_face.px_scale = 8.0                                  # crop px per box px
    lock.update(FRAME, [FTrack(1, 400, h=100)], {1: crop_face}, now=t + 0.03)
    assert lock.readable.ratio == pytest.approx(60.0 / (100.0 * 8.0), rel=0.02)


# ------------------------------------------- bench path (GS-05, GS-07) --
def test_mode_changes_start_from_the_measured_height():
    from types import SimpleNamespace
    from pursuit.arbiter import Arbiter, FlightMode
    from pursuit.config import ControlConfig
    arb = Arbiter(ControlConfig())
    pilot = SimpleNamespace(deadman=True, mode_request=None, roll=0.0,
                            pitch=0.0, yaw=0.0, throttle=0.3)
    arb.update(pilot, None, 0.03, measured_alt=0.47)          # MANUAL
    pilot.mode_request, pilot.throttle = FlightMode.ASSIST, 0.0
    out = arb.update(pilot, None, 0.03, measured_alt=0.47)
    assert abs(out.alt_sp - 0.47) < 0.05


def test_one_failing_frame_costs_one_frame():
    import run
    from types import SimpleNamespace
    loop = run.VisionLoop.__new__(run.VisionLoop)
    loop.stats, loop.arbiter, loop.pump = {}, None, None
    loop.sh = SimpleNamespace(armed=True)
    loop.push_arm = lambda: None
    loop.clock = lambda: 0.0
    assert loop._frame_failed(RuntimeError("bad frame")) is True
    assert loop.stats["frame_errors"] == 1
    for _ in range(run.VisionLoop.FAIL_LIMIT - 2):
        assert loop._frame_failed(RuntimeError("again")) is True
    assert loop._frame_failed(RuntimeError("again")) is False
    assert loop.sh.armed is False


def test_follow_cannot_be_selected_before_the_aircraft_flies():
    """Review item 1 (UX-01): selecting FOLLOW never starts a take-off."""
    from types import SimpleNamespace
    from pursuit.arbiter import Arbiter, FlightMode
    from pursuit.config import ControlConfig
    arb = Arbiter(ControlConfig(), follow_needs_flying=True)
    pilot = SimpleNamespace(deadman=True, mode_request=FlightMode.FOLLOW,
                            roll=0.0, pitch=0.0, yaw=0.0, throttle=0.0)
    arb.update(pilot, None, 0.03, flying=False)
    assert arb.mode is FlightMode.MANUAL
    arb.update(pilot, None, 0.03, flying=True)
    assert arb.mode is FlightMode.FOLLOW
