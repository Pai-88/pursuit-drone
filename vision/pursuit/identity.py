"""Identity-safety tunables and the appearance prototype bank.

Lives apart from config.py on purpose (config.py is shared with other work);
every number here has a default, so `TargetLock` works without being handed an
`IdentityConfig`, and a YAML profile can still steer the old frame-count knobs
in `LockConfig`, which the defaults below are derived from.

Three review findings are answered here.

Durations. Frame counts change meaning when the frame rate moves between 13 and 30
    fps. Every duration below is in SECONDS of real (or caller-supplied)
    time. Where the old constant was a frame count, the default is that count
    at the 30 fps it was tuned for, so behaviour at 30 fps is unchanged and
    at 13 fps a "1.5 s" timeout is 1.5 s again instead of 3.5 s.

Identity transfer. It needs several consecutive confirming face reads
    (count AND span in seconds), with the current target's own face NOT
    confirming at the same time.

Body identity. Body (ReID) identity needs a MARGIN over the best other person, not just
    an absolute score; it freezes while the target overlaps another track;
    and the appearance model is a bank of prototypes in which face-confirmed
    prototypes are immutable and body-only additions are anchored to them.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# The frame rate the old frame-count constants were tuned at.
NOMINAL_FPS = 30.0


@dataclass
class IdentityConfig:
    # --- durations in seconds ----------------------------------------
    # None means "derive from the matching LockConfig frame count at
    # NOMINAL_FPS" (see resolve()), so existing YAML profiles keep working.
    acquire_s: float | None = None      # span of consecutive face confirms
    acquire_min_hits: int | None = None  # and at least this many of them
    unlock_s: float | None = None       # give up after this long unconfirmed
    coast_s: float | None = None        # command from prediction this long
    face_interval_s: float | None = None  # face re-check cadence while LOCKED
    # A streak of "consecutive" confirmations is broken by a gap in time this
    # long even if no contradicting frame arrived (dropped video, stall).
    max_gap_s: float = 0.5

    # --- identity transfer ------------------------------------------
    transfer_min_hits: int = 3          # consecutive confirming face reads
    transfer_min_s: float = 2.0 / NOMINAL_FPS   # and their span, seconds
    transfer_margin: float = 0.08       # challenger must beat own face by this

    # --- body / ReID ambiguity --------------------------------------
    # Target body score must beat the best OTHER visible person by this much
    # (same similarity scale as the backend: cosine for ReID, Bhattacharyya
    # for the histogram). An absolute 0.55 says nothing when two similar
    # people are both at 0.6.
    reid_margin: float = 0.10
    histogram_margin: float = 0.05
    # Target box overlapping another track at or above this IoU => ambiguous:
    # body-only confirmation, prototype learning and transfers are frozen and
    # the lock coasts until the boxes separate.
    overlap_iou: float = 0.05
    # While overlapping, a track whose OWN face confirmed within this window
    # stays LOCKED on the frames between face reads (the face stage runs every
    # face_interval_s while locked, so without this the lock flickers LOCKED /
    # COASTING in any two-person scene). Short on purpose: an ID swap shows up
    # at the next face read through the veto or the transfer streak. Never
    # applies while a transfer is pending. 2026-11-18.
    face_hold_s: float = 0.25
    # Body-only prototype additions only when nobody else is within this many
    # target box-heights (centre to centre).
    clear_heights: float = 2.0
    # Prototype bank sizes.
    face_protos: int = 8
    body_protos: int = 4
    # A body-only sample joins the bank only if it is at least this close to a
    # FACE-confirmed prototype (cosine for ReID). Anchoring to face prototypes
    # rather than to the bank as a whole is what stops a chain of small
    # body-only steps walking the model onto a stranger.
    body_anchor_thres: float = 0.70
    histogram_anchor_thres: float = 0.80
    # Near-duplicate face-confirmed samples are not stored twice.
    dedupe_cos: float = 0.97

    def resolve(self, lock_cfg, face_cfg=None) -> "IdentityConfig":
        """Fill the None fields from the frame-count constants at 30 fps."""
        out = IdentityConfig(**self.__dict__)
        lf = int(getattr(lock_cfg, "lock_frames", 5))
        if out.acquire_min_hits is None:
            out.acquire_min_hits = max(1, lf)
        if out.acquire_s is None:
            # N confirmations at 30 fps span N-1 frame intervals.
            out.acquire_s = max(0, lf - 1) / NOMINAL_FPS
        if out.unlock_s is None:
            out.unlock_s = getattr(lock_cfg, "unlock_frames", 45) / NOMINAL_FPS
        if out.coast_s is None:
            out.coast_s = getattr(lock_cfg, "coast_frames", 20) / NOMINAL_FPS
        if out.face_interval_s is None:
            n = getattr(face_cfg, "interval_locked", 5) if face_cfg else 5
            out.face_interval_s = max(1, int(n)) / NOMINAL_FPS
        return out


# --------------------------------------------------------------- geometry --

def iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = (float(v) for v in a)
    bx1, by1, bx2, by2 = (float(v) for v in b)
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / union if union > 1e-9 else 0.0


def centre_distance_heights(a, b) -> float:
    """Centre-to-centre distance in units of box a's height."""
    ax = (float(a[0]) + float(a[2])) * 0.5
    ay = (float(a[1]) + float(a[3])) * 0.5
    bx = (float(b[0]) + float(b[2])) * 0.5
    by = (float(b[1]) + float(b[3])) * 0.5
    h = max(float(a[3]) - float(a[1]), 1.0)
    return float(np.hypot(ax - bx, ay - by)) / h


def point_in_box(x: float, y: float, box) -> bool:
    return float(box[0]) <= x <= float(box[2]) and \
        float(box[1]) <= y <= float(box[3])


# ------------------------------------------------------------- prototypes --

class PrototypeBank:
    """Appearance model of the locked target, as a set of prototypes.

    Replaces the single EMA vector. Two kinds of entry:

      face prototypes  descriptors captured on frames where the FACE confirmed
                       identity. Never modified once stored (FIFO eviction of
                       whole entries only).
      body prototypes  captured on body-only confirmed frames, and only when
                       (a) nobody else is near the target and (b) the sample
                       is close to a face prototype. They let the model follow
                       the subject's appearance as it turns away, without a
                       path for it to walk onto someone else.

    The score of a descriptor is its best similarity to any prototype.

    Same public surface as body.BodyMemory (reset/observe/seed/score/ready/
    vector/match_thres/updates) so callers need not care which one they hold.
    """

    def __init__(self, body_cfg, id_cfg: IdentityConfig | None = None,
                 learned: bool = False):
        self.cfg = body_cfg
        self.id_cfg = id_cfg or IdentityConfig()
        self.learned = learned
        self.face: list[np.ndarray] = []
        self.body: list[np.ndarray] = []
        self.updates = 0          # face-confirmed observations, incl. dupes

    # ------------------------------------------------------------ settings --
    @property
    def match_thres(self) -> float:
        return self.cfg.reid_match_thres if self.learned else self.cfg.match_thres

    @property
    def margin(self) -> float:
        c = self.id_cfg
        return c.reid_margin if self.learned else c.histogram_margin

    @property
    def anchor_thres(self) -> float:
        c = self.id_cfg
        return c.body_anchor_thres if self.learned else c.histogram_anchor_thres

    def _sim(self, a: np.ndarray, b: np.ndarray) -> float:
        if self.learned:
            return float(np.dot(a, b))
        return float(np.sum(np.sqrt(np.maximum(a * b, 0.0))))

    # --------------------------------------------------------------- state --
    def reset(self) -> None:
        self.face = []
        self.body = []
        self.updates = 0

    @property
    def ready(self) -> bool:
        # As before: several face-confirmed observations before the body
        # channel may vouch for anyone.
        return bool(self.face) and self.updates >= 3

    @property
    def vector(self) -> np.ndarray | None:
        """Mean of the face prototypes (for display and legacy callers)."""
        if not self.face:
            return None
        v = np.mean(np.stack(self.face), axis=0)
        if self.learned:
            n = float(np.linalg.norm(v))
            return v / n if n > 1e-9 else v
        s = float(v.sum())
        return v / s if s > 1e-9 else v

    # -------------------------------------------------------------- update --
    def observe(self, descriptor: np.ndarray | None) -> None:
        """Face-confirmed sample: stored as an immutable prototype."""
        if descriptor is None:
            return
        self.updates += 1
        d = np.array(descriptor, dtype=np.float32, copy=True)
        d.setflags(write=False)
        if self.face and max(self._sim(p, d) for p in self.face) \
                >= self.id_cfg.dedupe_cos:
            return
        self.face.append(d)
        if len(self.face) > self.id_cfg.face_protos:
            self.face.pop(0)

    def observe_body(self, descriptor: np.ndarray | None) -> bool:
        """Body-only sample. Caller guarantees nobody else is nearby.

        Admitted only if it is close to a FACE prototype. Returns True when
        stored, for tests and the HUD.
        """
        if descriptor is None or not self.face:
            return False
        anchor = max(self._sim(p, descriptor) for p in self.face)
        if anchor < self.anchor_thres:
            return False
        d = np.array(descriptor, dtype=np.float32, copy=True)
        d.setflags(write=False)
        self.body.append(d)
        if len(self.body) > self.id_cfg.body_protos:
            self.body.pop(0)
        return True

    def seed(self, protos) -> None:
        """Restore a trusted bank (after re-acquisition). Accepts a list of
        face prototypes or a single vector (legacy memento)."""
        if protos is None:
            return
        if isinstance(protos, np.ndarray) and protos.ndim == 1:
            protos = [protos]
        self.face = []
        for p in protos:
            d = np.array(p, dtype=np.float32, copy=True)
            d.setflags(write=False)
            self.face.append(d)
        self.body = []
        self.updates = max(self.updates, 3)

    def snapshot(self) -> list[np.ndarray]:
        return [p.copy() for p in self.face]

    def score(self, descriptor: np.ndarray | None) -> float:
        if descriptor is None or not self.face:
            return 0.0
        return max(self._sim(p, descriptor) for p in self.face + self.body)
