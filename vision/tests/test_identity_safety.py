"""Identity-safety regressions for the 2026-11-18 review: identity transfer,
body ambiguity, the face quality gate, coasting, durations in seconds, the
fixed-shape detector, and the keyboard deadman.

Every test here fails on the code as it was before the fix: either the unsafe
behaviour shows up (a one-frame transfer, a body match with no margin, a blurry
face vetoing, a frame-count timeout at 13 fps) or the API it needs did not
exist. Thresholds are never changed: face match stays 0.36, veto 0.15.
"""
from __future__ import annotations

import math
import os
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pursuit.bytetrack import ByteTracker, Track                 # noqa: E402
from pursuit.config import (BodyConfig, Config, ControlConfig,   # noqa: E402
                            FaceConfig, LockConfig, TrackerConfig)
from pursuit.detect import Detection                             # noqa: E402
from pursuit.face import ARCFACE_TEMPLATE                        # noqa: E402
from pursuit.facequality import (FaceQuality, FaceQualityConfig,  # noqa: E402
                                 ReverifyGovernor, ReverifyPolicyConfig,
                                 apply_reverify_policy, assess,
                                 landmark_pose, reverify_policy)
from pursuit.gallery import Gallery, Identity                    # noqa: E402
from pursuit.identity import IdentityConfig, PrototypeBank      # noqa: E402
from pursuit.lock import LockState, TargetLock                   # noqa: E402
from pursuit.pilot import KeyboardPilot                          # noqa: E402

MODELS = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "models")
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


# ------------------------------------------------------------------ helpers --

def unit(seed, dim=512):
    v = np.random.default_rng(seed).normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


def at_cosine(v, target, seed=0):
    n = unit(seed, len(v))
    perp = n - (n @ v) * v
    perp /= np.linalg.norm(perp)
    out = target * v + math.sqrt(max(1.0 - target ** 2, 0.0)) * perp
    return (out / np.linalg.norm(out)).astype(np.float32)


GOOD = FaceQuality(60.0, 0.95, 5.0, 0.0, 0.0, True)


class Face:
    """A face as face.py hands it over: box, landmarks, score, embedding,
    and (unless `quality=None`) the quality face.py measured."""

    def __init__(self, vec, xyxy=(0, 0, 60, 60), score=0.95, quality=GOOD):
        self.embedding = np.asarray(vec, dtype=np.float32)
        self.xyxy = np.array(xyxy, dtype=np.float32)
        x1, y1, x2, y2 = self.xyxy
        s = (x2 - x1) / 112.0
        self.kps = ARCFACE_TEMPLATE * s + np.array([x1, y1], np.float32)
        self.score = score
        self.w, self.h = float(x2 - x1), float(y2 - y1)
        self.quality = quality


class FTrack:
    """Minimal track: the lock only reads these attributes."""

    def __init__(self, tid, cx, cy=360.0, w=80.0, h=200.0, predicted=False):
        self.track_id = tid
        self.xyxy = np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                             dtype=np.float32)
        self.predicted_xyxy = self.xyxy.copy()
        self.predicted = predicted
        self.hits = 10
        self.mean = np.zeros(8, dtype=np.float32)
        self.last_dt = 1 / 30
        self.is_target = False


class BoxReid:
    """Learned-ReID stand-in: descriptor chosen by the box's centre x."""

    def __init__(self):
        self.by_x: dict[int, np.ndarray] = {}

    def embed(self, frame, xyxy):
        cx = int(round((float(xyxy[0]) + float(xyxy[2])) * 0.5))
        return self.by_x.get(cx)


def make_lock(tmp_path, reid=None, lock_cfg=None, **id_kw):
    vec = unit(1)
    g = Gallery(str(tmp_path))
    g.identities["alex"] = Identity("alex", vec[None, :])
    lock = TargetLock(lock_cfg or LockConfig(), FaceConfig(), BodyConfig(), g,
                      "alex", reid=reid, id_cfg=IdentityConfig(**id_kw))
    return lock, vec


FRAME = np.full((720, 1280, 3), 60, dtype=np.uint8)


def acquire(lock, vec, tid=1, cx=400.0, others=(), t0=0.0, dt=1 / 30, n=8):
    t = t0
    for _ in range(n):
        tracks = [FTrack(tid, cx)] + [FTrack(o, x) for o, x in others]
        lock.update(FRAME, tracks, {tid: Face(vec)}, now=t)
        t += dt
    assert lock.state is LockState.LOCKED and lock.target_id == tid
    return t


# --------------------------------------------------- identity transfer --

def test_one_false_face_read_does_not_move_the_lock(tmp_path):
    """One stranger frame scoring over 0.36 used to take the lock."""
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, 900)])
    false_match = at_cosine(vec, 0.45, seed=3)       # stranger, over 0.36
    for k in range(2):                                # 2 reads < 3 required
        lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)],
                    {2: Face(false_match)}, now=t)
        t += 1 / 30
    assert lock.target_id == 1


def test_transfer_blocked_while_own_face_confirms(tmp_path):
    """If the current target's own face confirms, nothing moves the lock."""
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, 900)])
    own = at_cosine(vec, 0.40, seed=4)               # confirms (>= 0.36)
    other = at_cosine(vec, 0.95, seed=5)             # beats own by > 0.08
    for _ in range(10):
        lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)],
                    {1: Face(own), 2: Face(other)}, now=t)
        t += 1 / 30
    assert lock.target_id == 1


def test_transfer_needs_consecutive_reads_spanning_time(tmp_path):
    """At 120 fps three reads span 17 ms; the transfer waits for the span."""
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, 900)], dt=1 / 120,
                n=20)
    ids = []
    for _ in range(12):
        lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)],
                    {2: Face(vec)}, now=t)
        ids.append(lock.target_id)
        t += 1 / 120
    span_frames = math.ceil(lock.id_cfg.transfer_min_s * 120)
    assert ids[2] == 1, "moved on the third read before the time span"
    assert ids[span_frames] == 2, "never transferred to the real target"


def test_rebind_after_target_vanished_needs_a_streak(tmp_path):
    """Re-binding to a new track by face is a transfer too; it used to take
    one frame inside the unlock window."""
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec, tid=1, cx=400)
    stranger = at_cosine(vec, 0.42, seed=6)
    lock.update(FRAME, [FTrack(7, 900)], {7: Face(stranger)}, now=t)
    assert lock.target_id == 1
    assert lock.state is LockState.COASTING


# ------------------------------------------------------ body ambiguity --

def _reid_locked(tmp_path, other_vec, other_x=900.0):
    reid = BoxReid()
    body = unit(21, 768)
    reid.by_x[400] = body
    reid.by_x[int(other_x)] = other_vec
    # The body rules on their own: without the face-anchored learning
    # window, which is tested in test_onboard_identity.py.
    lock, vec = make_lock(tmp_path, reid=reid,
                          lock_cfg=LockConfig(anchor_window_s=0.0))
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, other_x)])
    assert lock.memory.ready
    return lock, body, t


def test_body_needs_a_margin_over_the_second_person(tmp_path):
    """Two similar people: absolute 0.55 passes for both, so the score alone
    says nothing. Identity must go ambiguous, not stay LOCKED on 'body'."""
    body = unit(21, 768)
    lock, _, t = _reid_locked(tmp_path, at_cosine(body, 0.95, seed=8))
    r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)], {}, now=t)
    assert r.state is LockState.COASTING
    assert r.source != "body" and r.ambiguous


def test_body_with_a_clear_margin_still_sustains(tmp_path):
    body = unit(21, 768)
    lock, _, t = _reid_locked(tmp_path, at_cosine(body, 0.20, seed=9))
    r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)], {}, now=t)
    assert r.state is LockState.LOCKED and r.source == "body"


def test_overlap_with_another_person_freezes_identity(tmp_path):
    """While boxes overlap, the body channel cannot be trusted: COASTING."""
    body = unit(21, 768)
    lock, _, t = _reid_locked(tmp_path, at_cosine(body, 0.10, seed=10),
                              other_x=900)
    lock.reid.by_x[440] = at_cosine(body, 0.10, seed=10)
    # Past face_hold_s since the acquiring face read, so only the body channel
    # vouches for the target here (the hold is tested separately).
    t += IdentityConfig().face_hold_s + 0.05
    r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 440)], {}, now=t)
    assert r.state is LockState.COASTING and r.ambiguous
    # Separated again: body confirms with margin.
    r = lock.update(FRAME, [FTrack(1, 400), FTrack(2, 900)], {},
                    now=t + 1 / 30)
    assert r.state is LockState.LOCKED and r.source == "body"


def test_face_prototypes_are_immutable_and_body_updates_are_anchored():
    bank = PrototypeBank(BodyConfig(), IdentityConfig(), learned=True)
    f = unit(30, 768)
    for _ in range(3):
        bank.observe(f)
    before = [p.copy() for p in bank.face]
    assert not bank.face[0].flags.writeable
    # Far from every face prototype: refused, however often it is seen.
    stranger = at_cosine(f, 0.30, seed=11)
    assert not any(bank.observe_body(stranger) for _ in range(20))
    # Close to a face prototype: admitted as a separate body prototype.
    near = at_cosine(f, 0.85, seed=12)
    assert bank.observe_body(near)
    assert len(bank.body) == 1
    assert all(np.array_equal(a, b) for a, b in zip(before, bank.face))
    assert len(bank.body) <= IdentityConfig().body_protos


def test_no_body_learning_with_someone_nearby(tmp_path):
    body = unit(21, 768)
    reid = BoxReid()
    reid.by_x[400] = body
    reid.by_x[700] = at_cosine(body, 0.0, seed=13)     # 1.5 heights away
    reid.by_x[1200] = at_cosine(body, 0.0, seed=14)    # 4 heights away
    lock, vec = make_lock(tmp_path, reid=reid,
                          lock_cfg=LockConfig(anchor_window_s=0.0))
    t = acquire(lock, vec, tid=1, cx=400, others=[(2, 700)])
    reid.by_x[400] = at_cosine(body, 0.9, seed=15)     # turned a little
    lock.update(FRAME, [FTrack(1, 400), FTrack(2, 700)], {}, now=t)
    assert lock.state is LockState.LOCKED and not lock.memory.body
    lock.update(FRAME, [FTrack(1, 400), FTrack(2, 1200)], {}, now=t + 0.03)
    assert len(lock.memory.body) == 1


# --------------------------------------------------- face quality gate --

def _textured(size, blur=0.0, seed=0):
    rng = np.random.default_rng(seed)
    patch = rng.integers(0, 255, (size, size, 3), dtype=np.uint8)
    patch = cv2.resize(cv2.resize(patch, (size // 3, size // 3)),
                       (size, size), interpolation=cv2.INTER_CUBIC)
    if blur:
        patch = cv2.GaussianBlur(patch, (0, 0), blur)
    return patch


def _frame_with_face(x, y, size, blur=0.0):
    frame = FRAME.copy()
    frame[y:y + size, x:x + size] = _textured(size, blur)
    return frame


def test_landmark_pose_reads_frontal_and_turned_faces():
    yaw, pitch = landmark_pose(ARCFACE_TEMPLATE)
    assert yaw < 2 and pitch < 3
    turned = ARCFACE_TEMPLATE.copy()
    iod = turned[1, 0] - turned[0, 0]
    turned[2, 0] += 0.6 * iod * math.tan(math.radians(50))
    assert 45 < landmark_pose(turned)[0] < 55


def test_quality_gate_measures_size_blur_and_pose():
    cfg = FaceQualityConfig()
    sharp = _frame_with_face(500, 100, 60)
    ok = assess(sharp, Face(unit(1), (500, 100, 560, 160), quality=None), cfg)
    assert ok.ok, ok.reason
    small = _frame_with_face(500, 100, 16)
    q = assess(small, Face(unit(1), (500, 100, 516, 116), quality=None), cfg)
    assert not q.ok and q.reason.startswith("small")
    blurred = _frame_with_face(500, 100, 60, blur=4.0)
    q = assess(blurred, Face(unit(1), (500, 100, 560, 160), quality=None), cfg)
    assert not q.ok and q.reason.startswith("blur")


def test_unreadable_face_cannot_acquire(tmp_path):
    """A 16 px face matching the gallery used to count toward acquisition."""
    lock, vec = make_lock(tmp_path)
    frame = _frame_with_face(392, 262, 16)
    for k in range(20):
        lock.update(frame, [FTrack(1, 400)],
                    {1: Face(vec, (392, 262, 408, 278), quality=None)},
                    now=k / 30)
    assert lock.state is LockState.SEARCHING


def test_blurred_wrong_face_does_not_veto_but_a_sharp_one_does(tmp_path):
    reid = BoxReid()
    reid.by_x[400] = unit(21, 768)
    lock, vec = make_lock(tmp_path, reid=reid)
    t = acquire(lock, vec, tid=1, cx=400)
    wrong = at_cosine(vec, 0.0, seed=16)           # far below veto 0.15
    box = (370, 262, 430, 322)
    blurred = _frame_with_face(370, 262, 60, blur=4.0)
    r = lock.update(blurred, [FTrack(1, 400)],
                    {1: Face(wrong, box, quality=None)}, now=t)
    assert r.state is LockState.LOCKED and lock.memory.ready, \
        "an unreadable face vetoed the lock"
    sharp = _frame_with_face(370, 262, 60)
    r = lock.update(sharp, [FTrack(1, 400)],
                    {1: Face(wrong, box, quality=None)}, now=t + 0.04)
    assert r.state is not LockState.LOCKED and not lock.memory.ready


def test_reverify_does_not_cycle_when_faces_are_unreadable_at_any_safe_range():
    """Faces 15 px at the 3 m standoff (analog wide lens): readable only
    inside 1.6 m, below the 1.5 m floor after margin. The old schedule closed
    to 2.0 m (22 px, still unreadable), gave up, and repeated forever."""
    readable = 15.0 * 3.0 / 28.0                       # metres, ~1.6
    d = reverify_policy(readable, 3.0, ReverifyPolicyConfig())
    assert not d.enabled
    ctl = ControlConfig()
    assert ctl.reverify_enabled
    apply_reverify_policy(ctl, d)
    assert not ctl.reverify_enabled

    d = reverify_policy(2.6, 3.0, ReverifyPolicyConfig())
    assert d.enabled and d.standoff_m == pytest.approx(2.6 * 0.85)
    apply_reverify_policy(ctl, d)
    assert ctl.reverify_enabled and ctl.reverify_standoff_m < 2.6


def test_reverify_governor_stops_after_a_failed_attempt():
    gov = ReverifyGovernor()
    gov.update(True, False)            # closing in
    gov.update(True, False)
    assert gov.update(False, False) is False, "kept cycling with no face"
    assert gov.update(False, True) is True     # a face confirmed by itself
    gov.update(True, False)
    assert gov.update(False, True) is True     # face arrived as it ended


def test_lock_measures_readable_range_from_the_target(tmp_path):
    lock, vec = make_lock(tmp_path)
    t = acquire(lock, vec, tid=1, cx=400)
    # Target box 200 px tall shows a 16 px face: ratio 0.08.
    for k in range(30):
        lock.update(FRAME, [FTrack(1, 400)],
                    {1: Face(vec, (392, 262, 408, 278),
                             quality=FaceQuality(16, 0.9, 5, 0, 0, False,
                                                 "small 16px"))},
                    now=t + k / 30)
    # EMA from the 60 px faces seen while acquiring (ratio 0.3) toward 0.08.
    assert lock.readable.ratio == pytest.approx(0.08, abs=0.015)
    focal = 600.0
    d = lock.reverify_decision(1.75, focal, 3.0)
    want = 0.08 * 1.75 * focal / 28.0
    assert lock.reverify_decision(1.75, focal, 3.0).enabled == \
        (1.5 <= want * 0.85 < 3.0)
    assert d.reason


def test_gallery_append_keeps_webcam_vectors_and_tags_domains(tmp_path):
    g = Gallery(str(tmp_path))
    web = np.stack([unit(40), unit(41)])
    g.save("alex", web, height_m=1.75)
    g.append("alex", np.stack([unit(42)]), "fpv")
    g2 = Gallery(str(tmp_path))
    g2.load_all()
    ident = g2.identities["alex"]
    assert ident.domains == ["webcam", "webcam", "fpv"]
    assert np.allclose(ident.vectors[:2], web)
    assert ident.height_m == pytest.approx(1.75)


def test_legacy_gallery_file_loads_as_webcam(tmp_path):
    np.savez_compressed(os.path.join(str(tmp_path), "old.npz"), name="old",
                        vectors=np.stack([unit(50)]), created=0.0)
    g = Gallery(str(tmp_path))
    g.load_all()
    assert g.identities["old"].domains == ["webcam"]


def test_enroll_fpv_source_and_vetting(tmp_path):
    import enroll
    cfg = Config()
    assert enroll.parse_source("fpv:2", cfg) == (2, "fpv", False)
    assert enroll.parse_source(None, cfg)[1] == "webcam"
    with pytest.raises(ValueError):
        enroll.parse_source("fpv:x", cfg)
    g = Gallery(str(tmp_path))
    me, other = unit(60), unit(61)
    g.save("me", me[None, :])
    g.save("sam", other[None, :])
    cand = np.stack([at_cosine(me, 0.6, seed=1),      # me, analog-ish
                     at_cosine(me, 0.05, seed=2),     # not me
                     other])                          # someone else
    kept = enroll.vet_vectors(cand, g, "me", cfg)
    assert len(kept) == 1 and float(kept[0] @ me) == pytest.approx(0.6,
                                                                   abs=1e-4)


# ------------------------------------------------ durations in seconds --

def test_unlock_is_in_seconds_at_13_fps(tmp_path):
    lock, vec = make_lock(tmp_path)
    dt = 1 / 13
    t = acquire(lock, vec, tid=1, cx=400, dt=dt)
    last_confirm = t - dt
    while lock.state is not LockState.SEARCHING and t < 10:
        r = lock.update(FRAME, [], {}, now=t)
        if r.state is LockState.LOST:
            break
        t += dt
    lost_after = t - last_confirm
    unlock = LockConfig().unlock_frames / 30.0
    assert unlock < lost_after <= unlock + dt + 1e-6, lost_after


def test_coast_window_is_in_seconds(tmp_path):
    lock, vec = make_lock(tmp_path)
    dt = 1 / 13
    t = acquire(lock, vec, tid=1, cx=400, dt=dt)
    last = t - dt
    commanding = []
    for _ in range(12):
        r = lock.update(FRAME, [FTrack(1, 400, predicted=True)], {}, now=t)
        commanding.append((t - last, r.commanding))
        t += dt
    coast = LockConfig().coast_frames / 30.0
    assert all(c for s, c in commanding if s <= coast)
    assert not any(c for s, c in commanding if s > coast + 1e-6)


def test_acquisition_needs_a_time_span_at_high_frame_rate(tmp_path):
    lock, vec = make_lock(tmp_path)
    for k in range(5):
        lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=k / 120)
    assert lock.state is LockState.SEARCHING, "5 frames in 33 ms acquired"
    k = 5
    while lock.state is not LockState.LOCKED and k < 60:
        lock.update(FRAME, [FTrack(1, 400)], {1: Face(vec)}, now=k / 120)
        k += 1
    assert lock.state is LockState.LOCKED
    assert (k - 1) / 120 >= lock.id_cfg.acquire_s - 1e-6


def test_face_cadence_is_in_seconds(tmp_path):
    lock, vec = make_lock(tmp_path)
    acquire(lock, vec)
    due = [lock.want_faces(k / 13) for k in range(13)]
    # 5/30 s = 0.167 s: every third frame at 13 fps, not every fifth.
    assert sum(due) >= 5


def _det(cx, cy=360, w=80, h=200, score=0.9):
    return Detection(np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                              dtype=np.float32), score)


def test_track_buffer_is_in_seconds_at_13_fps():
    Track.reset_ids()
    tr = ByteTracker(TrackerConfig())          # track_buffer 45 -> 1.5 s
    t = 0.0
    for _ in range(5):
        tracks = tr.update([_det(300)], now=t)
        t += 1 / 13
    tid = tracks[0].track_id
    lost_at = t
    while tr.by_id(tid) is not None and t < 10:
        tr.update([], now=t)
        t += 1 / 13
    gone_after = (t - 1 / 13) - (lost_at - 1 / 13)
    assert 1.5 <= gone_after <= 1.5 + 2 / 13, gone_after


def test_kalman_predicts_by_elapsed_time_with_jittery_frames():
    """Frames alternating 33 ms / 77 ms; the subject walks at 300 px/s. A
    per-frame filter averages the two intervals and mispredicts the gap."""
    Track.reset_ids()
    tr = ByteTracker(TrackerConfig())
    t, x = 0.0, 200.0
    for k in range(40):
        tr.update([_det(x)], now=t)
        step = 1 / 30 if k % 2 else 1 / 13
        t += step
        x += 300.0 * step
    # one missed frame, 77 ms long
    tr.update([], now=t)
    lost = tr.lost[0]
    cx = float((lost.xyxy[0] + lost.xyxy[2]) * 0.5)
    assert abs(cx - x) < 8.0, (cx, x)
    assert lost.predicted


def test_tracker_without_timestamps_matches_30_fps():
    def run(stamps):
        Track.reset_ids()
        tr = ByteTracker(TrackerConfig())
        out = None
        for k in range(20):
            out = tr.update([_det(300 + 7 * k)],
                            now=(k / 30.0 if stamps else None))
        return out[0].mean.copy()
    assert np.allclose(run(True), run(False), atol=1e-3)


# -------------------------------------------- coasting on a prediction --

def test_predicted_target_coasts_commanding_from_the_prediction(tmp_path):
    reid = BoxReid()
    reid.by_x[400] = unit(21, 768)
    lock, vec = make_lock(tmp_path, reid=reid)
    t = acquire(lock, vec, tid=1, cx=400)
    track = FTrack(1, 400, predicted=True)
    track.predicted_xyxy = track.xyxy + 5.0
    r = lock.update(FRAME, [track], {}, now=t)
    # The body WOULD match the predicted crop; it must not confirm on it.
    assert r.state is LockState.COASTING
    assert r.commanding and r.source == "predicted"
    assert np.allclose(r.xyxy, track.predicted_xyxy)


def test_faces_on_predicted_tracks_never_acquire(tmp_path):
    lock, vec = make_lock(tmp_path)
    for k in range(20):
        lock.update(FRAME, [FTrack(1, 400, predicted=True)],
                    {1: Face(vec)}, now=k / 30)
    assert lock.state is LockState.SEARCHING


def test_bytetrack_marks_predicted_tracks():
    Track.reset_ids()
    tr = ByteTracker(TrackerConfig())
    for k in range(5):
        tracks = tr.update([_det(300 + 5 * k)])
    assert tracks[0].predicted is False
    tr.update([])
    assert tr.lost and tr.lost[0].predicted is True
    assert tr.lost[0] in tr.with_predicted(max_age_s=0.5)
    assert tr.lost[0] not in tr.with_predicted(max_age_s=0.0)
    back = tr.update([_det(330)])
    assert back and back[0].predicted is False


# ------------------------------------------------ fixed-shape detector --

DET = os.path.join(MODELS, "buffalo_l", "det_10g.onnx")
needs_scrfd = pytest.mark.skipif(not os.path.exists(DET),
                                 reason="SCRFD model not downloaded")


@needs_scrfd
def test_roi_detector_uses_a_fixed_shape_copy_on_the_accelerator():
    from pursuit import face as face_mod
    fixed = face_mod.fixed_det_path(DET, 192)
    if not os.path.exists(fixed):
        pytest.skip("run tools/fix_scrfd_shape.py first")
    cfg = Config()
    s = face_mod.open_det_session(DET, 192, cfg.providers)
    assert s.path == fixed
    import onnxruntime as ort
    if "CoreMLExecutionProvider" in ort.get_available_providers():
        assert s.provider == "CoreMLExecutionProvider"


@needs_scrfd
def test_dynamic_detector_is_kept_off_coreml(monkeypatch):
    from pursuit import face as face_mod
    monkeypatch.setattr(face_mod, "fixed_det_path",
                        lambda path, size: path + ".absent")
    s = face_mod.open_det_session(DET, 192, Config().providers)
    assert s.path == DET and s.provider == "CPUExecutionProvider"


@needs_scrfd
def test_fixed_copy_finds_the_same_faces_and_attaches_quality():
    from pursuit import face as face_mod
    if not os.path.exists(face_mod.fixed_det_path(DET, 192)):
        pytest.skip("run tools/fix_scrfd_shape.py first")
    im = cv2.imread(os.path.join(DATA, "zidane.jpg"))
    cfg = Config()
    fixed = face_mod.FaceAnalyzer(cfg.face, cfg.providers)
    rois = [(600, 0, 1280, 400), (0, 100, 700, 700)]
    a = fixed.detect_in_rois(im, rois)
    dyn = face_mod.FaceAnalyzer.__new__(face_mod.FaceAnalyzer)
    dyn.__dict__.update(fixed.__dict__)
    dyn._det_roi = face_mod.make_session(DET, ["CPUExecutionProvider"])
    b = dyn.detect_in_rois(im, rois)
    assert len(a) == len(b) >= 1
    for fa, fb in zip(sorted(a, key=lambda f: f.xyxy[0]),
                      sorted(b, key=lambda f: f.xyxy[0])):
        assert np.abs(fa.xyxy - fb.xyxy).max() < 2.0
        assert isinstance(fa.quality, FaceQuality)


# -------------------------------------------------------------------- LOW --

def test_keyboard_deadman_survives_the_key_repeat_delay():
    """macOS waits 375 ms to 1.8 s before the first autorepeat. The old
    0.35 s window lapsed inside that gap and the deadman flickered."""
    kp = KeyboardPilot(initial_hold_s=0.675)        # 525 ms delay + margin
    kp.poll(0.0, 1 / 30)
    kp.key(ord(" "))
    assert kp.poll(0.45, 1 / 30).deadman, "dropped before the first repeat"
    kp.key(ord(" "))                                 # first repeat at 0.525
    kp.poll(0.525, 1 / 30)
    kp.key(ord(" "))
    assert kp.poll(0.80, 1 / 30).deadman
    # Released after the last repeat: drops within hold_s, not initial_hold_s.
    assert not kp.poll(0.525 + kp.hold_s + 0.01, 1 / 30).deadman


def test_overlapping_target_does_not_flicker_between_face_reads():
    """Two overlapping people, faces read only every face_interval_s: the
    face-confirmed target must stay LOCKED between reads (face_hold_s), not
    alternate LOCKED / COASTING. Fails without the hold (2026-11-18)."""
    import cv2, tempfile
    from pursuit.config import Config
    from pursuit.gallery import Gallery
    from pursuit.pipeline import Pipeline
    from pursuit.lock import LockState
    from pursuit.face import FaceAnalyzer
    im = cv2.imread(os.path.join(os.path.dirname(__file__), "data", "zidane.jpg"))
    cfg = Config()
    if im is None or not os.path.exists(cfg.face.rec_model):
        pytest.skip("face model or test photo not fetched")
    faces = FaceAnalyzer(cfg.face, cfg.providers).detect_and_embed(im)
    faces.sort(key=lambda f: -f.w * f.h)
    tmp = tempfile.mkdtemp()
    Gallery(tmp).save("target", faces[0].embedding[None, :])
    cfg.gallery, cfg.link.enabled = tmp, False
    pipe = Pipeline(cfg, target_name="target", quiet=True)
    states = [pipe.process(im).lock.state for _ in range(30)]
    first = states.index(LockState.LOCKED)
    held = states[first:]
    assert held.count(LockState.LOCKED) == len(held), [s.value for s in held]
