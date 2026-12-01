"""Target lock: the state machine that decides who the drone is following.

    SEARCHING ──face confirmed for acquire_s──► LOCKED
        ▲                                         │
        │                                         │ no confirmation
        │                                         ▼
        └────────── unlock timeout ─────── COASTING ──►(re-confirm)──► LOCKED
                                                  │
                                                  ▼
                                                LOST  ─► failsafe, then SEARCHING

Two design points carry most of the weight:

**Acquisition is slow, holding is fast.** Locking needs consecutive face
confirmations; holding survives `unlock_s` of nothing at all. Symmetric
thresholds make the lock oscillate between two people standing together,
and the drone yaws back and forth between them.

**Coasting is graded, not binary.** For the first `coast_s` after losing the
subject the drone keeps chasing the Kalman prediction, because that is almost
always a brief occlusion. After that it holds position but *keeps the track
identity*, so when the subject reappears the lock is instant instead of paying
the acquisition cost again.

Identity-safety rework, 2026-11-18 (review M1, M3, H4,
M4, M5). Tunables live in identity.py and facequality.py:

* Every duration is in SECONDS of the caller's clock (`update(now=...)`).
  Without `now` the lock assumes frames at exactly 30 fps, which reproduces
  the old frame-count behaviour.
* Every face passes a quality gate (size, SCRFD score, blur, landmark pose)
  before it may confirm, transfer or veto. A face that fails is no face.
* Moving the lock to another track (identity transfer, or re-binding after
  the target track vanished) needs several consecutive confirming face reads
  spanning a minimum time, while the target's own face is NOT confirming.
* Body/ReID confirmation needs a margin over the best other visible person,
  is frozen while the target's box overlaps another track, and scores
  against a prototype bank whose face-confirmed entries are immutable.
* A track flagged `predicted` (lost this frame, box from the Kalman filter)
  is coasted on, commanding from the prediction for up to `coast_s`; it is
  never confirmed, never acquired and never the target of a transfer.
"""
from __future__ import annotations

import time
from enum import Enum

import numpy as np

from . import body as body_mod
from .config import BodyConfig, FaceConfig, LockConfig
from .facequality import (FaceQuality, FaceQualityConfig, ReadableRange,
                          ReverifyDecision, ReverifyPolicyConfig, quality_of,
                          reverify_policy)
from .gallery import Gallery
from .identity import (NOMINAL_FPS, IdentityConfig, PrototypeBank,
                       centre_distance_heights, iou, point_in_box)

_EPS = 1e-6
NOMINAL_DT = 1.0 / NOMINAL_FPS


class LockState(Enum):
    SEARCHING = "SEARCHING"
    LOCKED = "LOCKED"
    COASTING = "COASTING"
    LOST = "LOST"


class LockResult:
    """What the control loop needs to know this frame."""

    __slots__ = ("state", "track", "xyxy", "confidence", "source",
                 "target_name", "miss_frames", "commanding", "miss_s",
                 "ambiguous", "pending", "note")

    def __init__(self, state: LockState, track=None, xyxy=None,
                 confidence: float = 0.0, source: str = "none",
                 target_name: str | None = None, miss_frames: int = 0,
                 commanding: bool = False, miss_s: float = 0.0,
                 ambiguous: bool = False, pending: bool = False,
                 note: str = ""):
        self.state = state
        self.track = track
        self.xyxy: np.ndarray | None = xyxy
        self.confidence = confidence
        # "face" | "body" | "reacquired" | "predicted" | "none"
        self.source = source
        self.target_name = target_name
        self.miss_frames = miss_frames
        # True when the vision stack believes it knows where the subject is
        # well enough to steer. False means the controller must go neutral.
        self.commanding = commanding
        # Seconds since the last confirmation (miss_frames is kept for the
        # controller's per-frame decay and the HUD).
        self.miss_s = miss_s
        # True when identity is deliberately frozen: the target overlaps
        # another person, the body margin is too thin, or a transfer is
        # pending.
        self.ambiguous = ambiguous
        # True while an acquisition waits for accept() (state SEARCHING,
        # never commanding); `track` is then the candidate (IDML-03).
        self.pending = pending
        # Why the lock is not acquiring, for the log (empty when it is).
        self.note = note

    @property
    def velocity(self) -> tuple[float, float] | None:
        """Target centre velocity in px per FRAME (last frame interval).

        The tracker now estimates px per second; this keeps the
        controller's px/frame contract by scaling with the interval of the
        frame that produced it. `velocity_px_s` is the native value.
        """
        raw = self._raw_velocity()
        if raw is None:
            return None
        dt = getattr(self.track, "last_dt", None)
        if dt is None:
            return raw          # a track object that still stores px/frame
        return raw[0] * float(dt), raw[1] * float(dt)

    @property
    def velocity_px_s(self) -> tuple[float, float] | None:
        raw = self._raw_velocity()
        if raw is None:
            return None
        if getattr(self.track, "last_dt", None) is None:
            return raw[0] * NOMINAL_FPS, raw[1] * NOMINAL_FPS
        return raw

    def _raw_velocity(self) -> tuple[float, float] | None:
        track = self.track
        if track is None or not hasattr(track, "mean"):
            return None
        # Freshly-created tracks have a zeroed velocity that means "unknown",
        # not "stationary"; leading on it would be leading on noise.
        if getattr(track, "hits", 0) < 3:
            return None
        return float(track.mean[4]), float(track.mean[5])

    @property
    def has_target(self) -> bool:
        return self.xyxy is not None

    def __repr__(self) -> str:                            # pragma: no cover
        return (f"<Lock {self.state.value} {self.source} "
                f"conf={self.confidence:.2f} miss={self.miss_frames}>")


class _Streak:
    """Consecutive confirmations of one candidate, in count and in time."""

    __slots__ = ("tid", "hits", "t0", "last")

    def __init__(self):
        self.clear()

    def clear(self) -> None:
        self.tid: int | None = None
        self.hits = 0
        self.t0 = 0.0
        self.last = 0.0

    def hit(self, tid: int, now: float, max_gap_s: float) -> None:
        if tid == self.tid and (now - self.last) <= max_gap_s + _EPS:
            self.hits += 1
        else:
            self.tid, self.hits, self.t0 = tid, 1, now
        self.last = now

    def expire(self, now: float, max_gap_s: float) -> None:
        if self.tid is not None and (now - self.last) > max_gap_s + _EPS:
            self.clear()

    def satisfied(self, min_hits: int, min_s: float, now: float) -> bool:
        return self.hits >= min_hits and (now - self.t0) >= min_s - _EPS


class TargetLock:
    def __init__(self, cfg: LockConfig, face_cfg: FaceConfig,
                 body_cfg: BodyConfig, gallery: Gallery,
                 target_name: str | None = None,
                 reid=None,
                 id_cfg: IdentityConfig | None = None,
                 quality_cfg: FaceQualityConfig | None = None):
        self.cfg = cfg
        self.face_cfg = face_cfg
        self.body_cfg = body_cfg
        self.gallery = gallery
        self.target_name = target_name
        # Optional learned appearance model. When absent the colour histogram
        # carries the body channel, which works but confuses similarly dressed
        # people: see body.py.
        self.reid = reid
        self.id_cfg = (id_cfg or IdentityConfig()).resolve(cfg, face_cfg)
        self.quality_cfg = quality_cfg or FaceQualityConfig(
            min_px=max(28.0, float(face_cfg.min_face_px)))

        self.state = LockState.SEARCHING
        self.target_id: int | None = None
        self.memory = PrototypeBank(body_cfg, self.id_cfg,
                                    learned=reid is not None)

        self._acq = _Streak()          # acquisition candidate
        self._xfer = _Streak()         # identity-transfer challenger
        self._reacq = _Streak()        # appearance-only re-acquisition
        self.miss_frames = 0
        self.last_confidence = 0.0
        self.last_source = "none"
        self.ambiguous = False

        self.now: float | None = None
        self._last_confirm_t = 0.0
        self._face_due_t: float | None = None
        self._face_conf_t: float | None = None   # last own-face confirm
        self._face_conf_tid: int | None = None   # ... and on which track

        # Per-frame diagnostics for the HUD and tests.
        self.last_quality: dict[int, FaceQuality] = {}
        # Measured face-to-body ratio of the target, for the re-verify policy.
        self.readable = ReadableRange()

        # Kept across a lost lock so the subject can be recovered without
        # walking back into face range: the face-confirmed prototypes and
        # when they were stashed.
        self._memento: list[np.ndarray] | None = None
        self._memento_at: float = 0.0

        # Track ids a readable wrong face has vetoed (IDML-12).
        self._vetoed: set[int] = set()
        # Acquisition waiting for accept() (IDML-03): (track id, since).
        self._pending: tuple[int, float] | None = None
        self._accept_for: int | None = None
        # Caller's context (set_context): on the ground and disarmed, armed.
        self._on_ground = True
        self._armed = False
        # Frame height of the current update, for the edge rules.
        self._frame_h: float | None = None
        # The target's track has stayed unbroken (no overlap, nobody near, no
        # missed detection) since its own face last confirmed: the learning
        # window of PCP-03 applies only while this holds.
        self._anchor_ok = False

    # ------------------------------------------------------------ clock --
    def _tick(self, now: float | None) -> float:
        if now is None:
            now = (self.now if self.now is not None else 0.0) + NOMINAL_DT
        self.now = float(now)
        return self.now

    def want_faces(self, now: float | None = None) -> bool:
        """Face-stage cadence in seconds (replaces the frame-count interval).

        While LOCKED, faces are re-checked every `face_interval_s`; in every
        other state identity is in doubt and they run every frame. Calling
        this when it returns True books the check.
        """
        t = time.monotonic() if now is None else float(now)
        if self.state is not LockState.LOCKED:
            self._face_due_t = t
            return True
        if self._face_due_t is None or \
                (t - self._face_due_t) >= self.id_cfg.face_interval_s - _EPS:
            self._face_due_t = t
            return True
        return False

    # ------------------------------------------------------------ reset --
    def _describe(self, frame: np.ndarray, xyxy) -> np.ndarray | None:
        """Appearance descriptor for a person box, from whichever backend is
        loaded. Single entry point so the two never get mixed in one memory."""
        if self.reid is not None:
            return self.reid.embed(frame, xyxy)
        return body_mod.describe(frame, xyxy, self.body_cfg)

    def _describe_many(self, frame, boxes) -> list:
        if self.reid is not None and hasattr(self.reid, "embed_many"):
            return self.reid.embed_many(frame, boxes)
        return [self._describe(frame, b) for b in boxes]

    def reset(self, keep_memento: bool = False) -> None:
        # Losing the lock discards the appearance model by default, because a
        # stale one is how the drone latches onto a stranger. `keep_memento`
        # is the deliberate exception: an *expiring* copy, used only by the
        # much stricter re-acquisition path below.
        if not keep_memento:
            self._memento = None
            self._reacq.clear()
        self.state = LockState.SEARCHING
        self.target_id = None
        self.memory.reset()
        self._acq.clear()
        self._xfer.clear()
        self.miss_frames = 0
        self.ambiguous = False
        self._vetoed.clear()
        self._pending = None
        self._accept_for = None
        self._anchor_ok = False

    def _stash_memento(self, now: float) -> None:
        """Preserve the appearance model as the lock is being released."""
        if not self.cfg.reacquire_enabled:
            return
        if self.reid is None or not self.memory.ready:
            return          # a colour histogram is far too weak for this
        protos = self.memory.snapshot()
        if not protos:
            return
        self._memento = protos
        self._memento_at = now
        self._reacq.clear()

    def set_target(self, name: str | None) -> None:
        self.target_name = name
        self.reset()

    def set_context(self, on_ground: bool, armed: bool) -> None:
        """Where the aircraft is, from the companion's telemetry: on the
        ground with Betaflight disarmed, and armed. Read by the
        acquire_on_ground_only and transfer_while_armed rules (IDML-03)."""
        self._on_ground = bool(on_ground)
        self._armed = bool(armed)

    def accept(self, track_id: int | None = None) -> bool:
        """Accept the pending acquisition (the operator's key, or the
        candidate's own gesture). With a track id, only that candidate.
        Returns True if a candidate was waiting."""
        if self._pending is None:
            return False
        if track_id is not None and track_id != self._pending[0]:
            return False
        self._accept_for = self._pending[0]
        return True

    @property
    def pending_id(self) -> int | None:
        return self._pending[0] if self._pending is not None else None

    def _at_edge(self, box) -> bool:
        """The box touches the top or bottom of the frame (a clipped view)."""
        h = self._frame_h
        if h is None:
            return False
        m = float(self.cfg.proto_edge_px)
        return float(box[1]) <= m or float(box[3]) >= h - m

    def _learn(self, frame, box, descriptor=None) -> None:
        """Add a face-anchored prototype, never from a clipped box."""
        if self._at_edge(box):
            return
        if descriptor is None:
            descriptor = self._describe(frame, box)
        self.memory.observe(descriptor)

    # ------------------------------------------------------- geometry --
    def _overlaps(self, tid: int, by_id: dict) -> bool:
        box = by_id[tid].xyxy
        thr = self.id_cfg.overlap_iou
        return any(iou(box, t.xyxy) >= thr
                   for o, t in by_id.items() if o != tid)

    def _crowded(self, tid: int, by_id: dict) -> bool:
        box = by_id[tid].xyxy
        lim = self.id_cfg.clear_heights
        return any(centre_distance_heights(box, t.xyxy) < lim
                   for o, t in by_id.items() if o != tid)

    @staticmethod
    def _face_unambiguous(tid: int, face, by_id: dict) -> bool:
        """The face's centre lies in no OTHER track's box, so assigning it to
        `tid` was not a guess between overlapping people."""
        x1, y1, x2, y2 = (float(v) for v in face.xyxy)
        cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
        return not any(point_in_box(cx, cy, t.xyxy)
                       for o, t in by_id.items() if o != tid)

    # ------------------------------------------------------ reacquire --
    def _try_reacquire(self, frame, measured, by_id, now: float):
        """Recover the lock from appearance alone, after a total loss.

        Only ever reached when there is no face to go on. The bar is set much
        higher than the one used to sustain a lock: sustaining only has to
        tell the target apart from the previous frame, whereas this has to
        pick them out of everyone in view with nothing to confirm it. On top
        of the absolute bar it needs the margin over the next-best person and
        a candidate that overlaps nobody.
        """
        cfg = self.cfg
        if self._memento is None or not measured:
            return None
        if (now - self._memento_at) > cfg.reacquire_seconds:
            self._memento = None      # too old to trust
            return None

        ids = list(measured)
        descs = self._describe_many(frame, [measured[t].xyxy for t in ids])
        sims = []
        for tid, desc in zip(ids, descs):
            if desc is None:
                continue
            sims.append((max(float(np.dot(p, desc)) for p in self._memento),
                         tid, desc))
        if not sims:
            self._reacq.clear()
            return None
        sims.sort(key=lambda s: s[0], reverse=True)
        best_sim, best_id, best_desc = sims[0]
        second = sims[1][0] if len(sims) > 1 else -1.0

        if best_sim < cfg.reacquire_thres or \
                best_sim - second < self.id_cfg.reid_margin or \
                self._overlaps(best_id, by_id):
            self._reacq.clear()
            return None

        # Consecutive frames on the SAME track, so a single lucky frame on a
        # passer-by in similar clothing cannot take the lock. Count AND time.
        self._reacq.hit(best_id, now, self.id_cfg.max_gap_s)
        n = int(cfg.reacquire_frames)
        if not self._reacq.satisfied(n, max(0, n - 1) / NOMINAL_FPS, now):
            return None

        track = measured[best_id]
        self.target_id = best_id
        track.is_target = True
        self.state = LockState.LOCKED
        self.miss_frames = 0
        self._last_confirm_t = now
        self.memory.reset()
        # Seeded, not observed: these prototypes were learned over many
        # face-confirmed frames before the loss. The current descriptor is
        # NOT added: it is body-only evidence and the bank's face prototypes
        # are immutable.
        self.memory.seed(self._memento)
        self.last_confidence, self.last_source = best_sim, "reacquired"
        self._memento = None
        self._reacq.clear()
        return LockResult(LockState.LOCKED, track, track.xyxy, best_sim,
                          "reacquired", self.target_name, 0, True)

    # ---------------------------------------------------------- update --
    def update(self, frame: np.ndarray, tracks, face_by_track: dict,
               now: float | None = None,
               faces_read: bool | None = None) -> LockResult:
        """Advance one frame.

        `face_by_track` maps track_id -> Face (with `.embedding` filled in)
        for whichever tracks had a face this frame. `tracks` may include
        LOST tracks flagged `predicted=True`. `now` is the frame time in
        seconds; pass it (see module docstring).
        """
        now = self._tick(now)
        # False: the face stage did not run on this frame (the onboard
        # camera reads faces at 5 Hz), so a missing face is no evidence
        # either way: the acquisition streak waits (up to max_gap_s) instead
        # of starting over. None keeps the laptop's every-frame rule.
        self._faces_read = faces_read
        self._frame_h = float(frame.shape[0]) if hasattr(frame, "shape") \
            else None
        by_id = {t.track_id: t for t in tracks}
        measured = {tid: t for tid, t in by_id.items()
                    if not getattr(t, "predicted", False)}

        # --- quality-gate and score every face -----------------------------
        face_scores: dict[int, float] = {}
        faces_ok: dict[int, object] = {}
        self.last_quality = {}
        for tid, face in face_by_track.items():
            if face is None or face.embedding is None:
                continue
            if tid not in measured:
                continue        # a face on a predicted box is not evidence
            q = quality_of(frame, face, self.quality_cfg)
            self.last_quality[tid] = q
            if tid == self.target_id:
                box = measured[tid].xyxy
                # Not from a clipped box (PCP-02): its height is not the
                # person's. px_scale: face pixels per box pixel when the face
                # was read on a higher-resolution crop (the onboard camera).
                if not self._at_edge(box):
                    self.readable.observe(
                        q.size_px, float(box[3] - box[1])
                        * float(getattr(face, "px_scale", 1.0)))
            if not q.ok:
                continue
            _, sim = self.gallery.best_match(face.embedding,
                                             restrict=self.target_name)
            face_scores[tid] = sim
            faces_ok[tid] = face

        self.ambiguous = False
        if self.target_id is not None and self.target_id in by_id:
            return self._update_locked(frame, by_id, measured, face_scores,
                                       faces_ok, now)
        if self.target_id is not None:
            # Track object is gone from the tracker entirely (buffer expired).
            return self._update_missing(by_id, measured, face_scores,
                                        faces_ok, now)
        return self._update_searching(frame, by_id, measured, face_scores,
                                      faces_ok, now)

    # ------------------------------------------------------- searching --
    def _update_searching(self, frame, by_id, measured, face_scores,
                          faces_ok, now) -> LockResult:
        idc = self.id_cfg
        thres = self.face_cfg.match_thres

        cfg = self.cfg
        note = ""
        if cfg.acquire_on_ground_only and not (self._on_ground
                                               and not self._armed):
            # In the air a lost lock is held and landed, never re-bound
            # (IDML-03, AA-04): binding happens on the ground.
            self._acq.clear()
            self._pending = None
            self.state = LockState.SEARCHING
            return LockResult(LockState.SEARCHING,
                              target_name=self.target_name,
                              note="binding only on the ground, disarmed")
        if cfg.acquire_single_person and len(measured) > 1:
            face_scores = {}
            note = "more than one person in view"

        best_id, best_sim = None, -1.0
        for tid, sim in face_scores.items():
            if sim >= thres and sim > best_sim and \
                    self._face_unambiguous(tid, faces_ok[tid], measured):
                best_id, best_sim = tid, sim

        # A pending candidate: accepted, timed out, or still waiting.
        if self._pending is not None:
            pid, since = self._pending
            if pid not in measured or self._overlaps(pid, by_id) or \
                    (best_id is not None and best_id != pid) or \
                    now - since > cfg.accept_timeout_s + _EPS or note:
                self._pending = None
                self._accept_for = None
                self._acq.clear()
            elif self._accept_for == pid:
                return self._acquire(frame, pid, measured, by_id,
                                     max(best_sim, self.last_confidence),
                                     now)
            else:
                return LockResult(LockState.SEARCHING, measured[pid], None,
                                  self.last_confidence, "none",
                                  self.target_name, pending=True,
                                  note="waiting for accept")

        if best_id is None:
            if self._faces_read is False and not note:
                self._acq.expire(now, idc.max_gap_s)
            else:
                self._acq.clear()
            # No face to go on. Before giving up, see whether the appearance
            # model from a recently-lost lock recognises anyone in view.
            recovered = self._try_reacquire(frame, measured, by_id, now)
            if recovered is not None:
                return recovered
            self.state = LockState.SEARCHING
            return LockResult(LockState.SEARCHING,
                              target_name=self.target_name, note=note)

        # Consecutive confirmations on the *same* track, in count AND time.
        self._acq.hit(best_id, now, idc.max_gap_s)
        if self._acq.satisfied(idc.acquire_min_hits, idc.acquire_s, now):
            if cfg.acquire_needs_accept:
                self._pending = (best_id, now)
                self._accept_for = None
                self.last_confidence = best_sim
                return LockResult(LockState.SEARCHING, measured[best_id],
                                  None, best_sim, "none", self.target_name,
                                  pending=True, note="waiting for accept")
            return self._acquire(frame, best_id, measured, by_id, best_sim,
                                 now)

        return LockResult(LockState.SEARCHING, measured.get(best_id),
                          None, best_sim, "none", self.target_name)

    def _acquire(self, frame, best_id: int, measured, by_id, best_sim: float,
                 now: float) -> LockResult:
        """Bind the lock to `best_id` after a face streak (and accept)."""
        self._pending = None
        self._accept_for = None
        self._vetoed.discard(best_id)
        self.target_id = best_id
        self._face_conf_t, self._face_conf_tid = now, best_id
        self._anchor_ok = True
        self.state = LockState.LOCKED
        self.miss_frames = 0
        self._last_confirm_t = now
        self.memory.reset()
        self._acq.clear()
        self._xfer.clear()
        track = measured[best_id]
        track.is_target = True
        if not self._overlaps(best_id, by_id):
            self._learn(frame, track.xyxy)
        self.last_confidence, self.last_source = best_sim, "face"
        return LockResult(LockState.LOCKED, track, track.xyxy,
                          best_sim, "face", self.target_name, 0, True)

    # ------------------------------------------------- transfer streak --
    def _transfer_step(self, by_id, measured, face_scores, faces_ok,
                       own_sim: float | None, now: float) -> int | None:
        """Advance the identity-transfer streak; return the id to move to.

        A challenger counts on a frame only if its readable face matches the
        target, beats the current target's face by `transfer_margin`, sits in
        no other track's box, overlaps no other track, and the current
        target's own face is NOT confirming on that same frame.
        Frames without any readable face neither add nor break the streak,
        unless the gap exceeds `max_gap_s`.
        """
        idc = self.id_cfg
        thres = self.face_cfg.match_thres
        self._xfer.expire(now, idc.max_gap_s)
        if not face_scores:
            return None
        if (self._armed and not self.cfg.transfer_while_armed) or \
                (self.cfg.acquire_on_ground_only and not self._on_ground):
            # IDML-03: no identity moves while armed; a swap is vetoed,
            # coasts, releases, and ends in the failsafe hold and landing.
            self._xfer.clear()
            return None

        own_conf = own_sim is not None and own_sim >= thres
        floor = max(own_sim if own_sim is not None else -1.0, 0.0) + \
            idc.transfer_margin
        best_id, best_sim = None, -1.0
        if not own_conf:
            for tid, sim in face_scores.items():
                if tid == self.target_id or tid not in measured:
                    continue
                if sim < thres or sim <= floor or sim <= best_sim:
                    continue
                if not self._face_unambiguous(tid, faces_ok[tid], measured):
                    continue
                if self._overlaps(tid, by_id):
                    continue
                best_id, best_sim = tid, sim

        if best_id is None:
            self._xfer.clear()
            return None
        self._xfer.hit(best_id, now, idc.max_gap_s)
        if self._xfer.satisfied(idc.transfer_min_hits, idc.transfer_min_s,
                                now):
            self._xfer.clear()
            return best_id
        return None

    def _bind(self, frame, tid: int, measured, by_id, sim: float,
              now: float) -> LockResult:
        """Move the lock onto `tid` after a face-confirmed transfer."""
        old = by_id.get(self.target_id)
        if old is not None:
            old.is_target = False
        self.target_id = tid
        self._face_conf_t, self._face_conf_tid = now, tid
        self._anchor_ok = True
        track = measured[tid]
        track.is_target = True
        self.memory.reset()
        self._vetoed.discard(tid)
        if not self._overlaps(tid, by_id):
            self._learn(frame, track.xyxy)
        self.miss_frames = 0
        self._last_confirm_t = now
        self.state = LockState.LOCKED
        self.last_confidence, self.last_source = sim, "face"
        return LockResult(LockState.LOCKED, track, track.xyxy, sim, "face",
                          self.target_name, 0, True)

    # ---------------------------------------------------------- locked --
    def _update_locked(self, frame, by_id, measured, face_scores, faces_ok,
                       now) -> LockResult:
        tid = self.target_id
        track = by_id[tid]
        face_thres = self.face_cfg.match_thres
        own_sim = face_scores.get(tid)

        # --- identity transfer ----------------------------------------
        # If some *other* track keeps matching the enrolled face clearly
        # better while ours does not confirm, the tracker swapped IDs during
        # a crossing. Several consecutive reads are needed, never one.
        move_to = self._transfer_step(by_id, measured, face_scores, faces_ok,
                                      own_sim, now)
        if move_to is not None:
            return self._bind(frame, move_to, measured, by_id,
                              face_scores[move_to], now)

        # --- no detection this frame, coast on the prediction ----------
        if getattr(track, "predicted", False):
            self._anchor_ok = False
            return self._coast(track, track.predicted_xyxy, now)

        overlapping = self._overlaps(tid, by_id)
        if overlapping or self._crowded(tid, by_id):
            self._anchor_ok = False
        pending = self._xfer.hits > 0
        descriptor = None

        # A face we could read but that clearly is not the target is evidence
        # AGAINST this lock, not merely an absence of evidence. Treating it as
        # neutral lets the body descriptor sustain an ID swap between two
        # people in similar clothing forever.
        saw_face = own_sim is not None
        wrong_face = saw_face and own_sim < self.face_cfg.veto_thres
        own_conf = saw_face and own_sim >= face_thres and \
            self._face_unambiguous(tid, faces_ok[tid], measured)

        confirmed, source, confidence = False, "none", 0.0
        if own_conf:
            confirmed, source, confidence = True, "face", own_sim
            self._face_conf_t, self._face_conf_tid = now, tid
            self._anchor_ok = not overlapping and not self._crowded(tid, by_id)
            self._vetoed.discard(tid)
            # Only a face-confirmed frame adds an immutable prototype, and
            # not while another person's pixels may be inside the crop.
            if not overlapping:
                descriptor = self._describe(frame, track.xyxy)
                self._learn(frame, track.xyxy, descriptor)
        elif wrong_face:
            # Drop the appearance model too: it was built from the person we
            # are now looking at, so it would happily re-confirm them.
            self.memory.reset()
            if self.cfg.veto_latch:
                # IDML-12: stop steering at once, and stay stopped on this
                # track until the target's face confirms on it again.
                self._vetoed.add(tid)
                self.ambiguous = True
                return self._coast(track, None, now)
        elif self.cfg.veto_latch and tid in self._vetoed:
            self.ambiguous = True
            return self._coast(track, None, now)
        elif (self._anchor_ok and not pending and not saw_face
              and self._face_conf_tid == tid and self._face_conf_t is not None
              and now - self._face_conf_t <= self.cfg.anchor_window_s + _EPS):
            # PCP-03: inside the window after the target's own face read, on
            # the same unbroken track with nobody near, the body is the
            # target's: hold the lock and let the bank learn the turn and the
            # step back (never from a clipped box, see _learn).
            confirmed, source, confidence = True, "body", self.last_confidence
            self._learn(frame, track.xyxy)
        elif (overlapping and not pending and not saw_face
              and self._face_conf_tid == tid and self._face_conf_t is not None
              and now - self._face_conf_t <= self.id_cfg.face_hold_s):
            # Between face reads on the same track, shortly after its own face
            # confirmed: hold the lock (see IdentityConfig.face_hold_s).
            confirmed, source, confidence = True, "face", self.last_confidence
        elif overlapping or pending:
            # Two people's boxes overlap (or another face is challenging
            # this lock): the body channel cannot tell them apart reliably, so
            # identity is frozen and the lock coasts until it is resolved.
            self.ambiguous = True
        elif self.memory.ready:
            descriptor = self._describe(frame, track.xyxy)
            body_sim = self.memory.score(descriptor)
            others = [o for o in measured if o != tid]
            second = -1.0
            if others:
                descs = self._describe_many(
                    frame, [measured[o].xyxy for o in others])
                scores = [self.memory.score(d) for d in descs if d is not None]
                if scores:
                    second = max(scores)
            if body_sim >= self.memory.match_thres and \
                    body_sim - second >= self.memory.margin:
                confirmed, source, confidence = True, "body", body_sim
                # Body-only learning, only with nobody else near, and only
                # if anchored to a face-confirmed prototype.
                if not self._crowded(tid, by_id):
                    self.memory.observe_body(descriptor)
            elif body_sim >= self.memory.match_thres:
                self.ambiguous = True       # absolute pass, margin fail

        if confirmed:
            self.miss_frames = 0
            self._last_confirm_t = now
            self.state = LockState.LOCKED
            self.last_confidence, self.last_source = confidence, source
            return LockResult(LockState.LOCKED, track, track.xyxy,
                              confidence, source, self.target_name, 0, True)

        # Track is alive but unconfirmed: treat exactly like a miss so the
        # same timeout governs "wrong-looking person" and "no person at all".
        return self._coast(track, track.predicted_xyxy, now)

    # --------------------------------------------------------- missing --
    def _update_missing(self, by_id, measured, face_scores, faces_ok,
                        now) -> LockResult:
        """Target track object no longer exists in the tracker.

        Re-binding to a new track by face is an identity transfer too, so it
        uses the same multi-read streak (it used to take one frame).
        """
        move_to = self._transfer_step(by_id, measured, face_scores, faces_ok,
                                      None, now)
        if move_to is not None:
            track = measured[move_to]
            track.is_target = True
            self.target_id = move_to
            self._face_conf_t, self._face_conf_tid = now, move_to
            self.miss_frames = 0
            self._last_confirm_t = now
            self.state = LockState.LOCKED
            sim = face_scores[move_to]
            self.last_confidence, self.last_source = sim, "face"
            return LockResult(LockState.LOCKED, track, track.xyxy, sim,
                              "face", self.target_name, 0, True)
        return self._coast(None, None, now)

    # ----------------------------------------------------------- coast --
    def _coast(self, track, predicted, now: float) -> LockResult:
        idc = self.id_cfg
        self.miss_frames += 1
        miss_s = now - self._last_confirm_t

        if miss_s > idc.unlock_s + _EPS:
            # Preserve the appearance model on the way out, so the subject can
            # be recovered without walking back into face range.
            self._stash_memento(now)
            self.reset(keep_memento=True)
            self.state = LockState.LOST
            return LockResult(LockState.LOST, target_name=self.target_name,
                              miss_frames=self.miss_frames, miss_s=miss_s)

        self.state = LockState.COASTING
        # Inside the coast window keep steering toward the prediction; past it
        # hold station but keep the identity so re-acquisition stays cheap.
        commanding = miss_s <= idc.coast_s + _EPS and predicted is not None
        return LockResult(LockState.COASTING, track,
                          predicted if commanding else None,
                          self.last_confidence if commanding else 0.0,
                          "predicted" if commanding else "none",
                          self.target_name, self.miss_frames, commanding,
                          miss_s=miss_s, ambiguous=self.ambiguous)

    # --------------------------------------------------- re-verify --
    def reverify_decision(self, subject_height_m: float | None,
                          focal_px: float, standoff_m: float,
                          policy: ReverifyPolicyConfig | None = None
                          ) -> ReverifyDecision:
        """Should the controller close in to read a face, and how close?

        Uses the measured face-to-body ratio of the target (prior 0.12 until
        a face has been seen) and the quality gate's minimum size. Feed the
        result to facequality.apply_reverify_policy(cfg.control, ...).
        """
        policy = policy or ReverifyPolicyConfig()
        readable = None
        if subject_height_m:
            readable = self.readable.range_m(subject_height_m, focal_px,
                                             self.quality_cfg.min_px)
        return reverify_policy(readable, standoff_m, policy)
