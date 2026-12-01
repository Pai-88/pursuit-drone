"""Gestures from the followed person: HOLD and LAND, nothing else.

A gesture can only make the aircraft stop or come down (FRONTIER section 2.5,
item 7): never arm, climb, approach or resume. Two arm shapes, read from the
COCO-17 keypoints YOLO11n-pose gives at 5 Hz, and only from the person the
lock holds:

  HOLD   both hands up: each wrist above the nose and above its shoulder by
         half a shoulder width, each elbow above its shoulder.
  LAND   both arms straight out to the sides: each wrist within 0.35 of a
         shoulder width of shoulder height and at least 1.2 shoulder widths
         from the body's centre line, each elbow between shoulder and wrist.

A shape must be read on `reads` consecutive pose reads (5, about 1 s at 5 Hz,
est) with no gap over `max_gap_s`, so a wave while walking does not count
(the pass test is no false trigger in 10 min of walking, FRONTIER step 20).

Both requests latch. LAND wins over HOLD and stays until the companion is on
the ground (GROUNDED, IDLE) or the pilot has the sticks (HANDBACK): then
`reset()`. HOLD stays until LAND or the same reset, because no gesture may
resume a follow; the pilot's switches do that.

On the ground the HOLD shape has one more use: while an acquisition waits for
acceptance (lock PENDING, aircraft disarmed), the candidate's own hands-up
accepts it (`accept_ready`). A stranger the face stage wrongly matched would
not do that, which is the human check of review item 46 (IDML-03) for an
aircraft with no screen.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

NOSE, L_SH, R_SH, L_EL, R_EL, L_WR, R_WR = 0, 5, 6, 7, 8, 9, 10

HOLD, LAND = "hold", "land"


@dataclass
class GestureConfig:
    enabled: bool = True
    reads: int = 5                  # consecutive pose reads (est)
    accept_reads: int = 5
    max_gap_s: float = 0.5
    up_margin: float = 0.5          # x shoulder width above the shoulder
    level_tol: float = 0.35         # x shoulder width from shoulder height
    out_min: float = 1.2            # x shoulder width from the centre line
    min_shoulder_px: float = 4.0    # smaller than this: too far to read


def _ok(*pts) -> bool:
    return all(p is not None and np.all(np.isfinite(p)) for p in pts)


def classify(kps) -> str | None:
    """HOLD, LAND or None for one set of upright keypoints (17 x 2, NaN
    where unseen; image y grows downward)."""
    return _classify(np.asarray(kps, dtype=np.float32).reshape(-1, 2),
                     GestureConfig())


def _classify(k, cfg: GestureConfig) -> str | None:
    if len(k) < 11:
        return None
    ls, rs, le, re, lw, rw = k[L_SH], k[R_SH], k[L_EL], k[R_EL], k[L_WR], \
        k[R_WR]
    if not _ok(ls, rs, le, re, lw, rw):
        return None
    sw = float(np.hypot(*(ls - rs)))
    if sw < cfg.min_shoulder_px:
        return None
    nose = k[NOSE]
    # HOLD: both hands up.
    up = all(w[1] < s[1] - cfg.up_margin * sw and e[1] < s[1]
             for w, e, s in ((lw, le, ls), (rw, re, rs)))
    if up and (not _ok(nose) or (lw[1] < nose[1] and rw[1] < nose[1])):
        return HOLD
    # LAND: both arms out to the sides, level and straight.
    cx = float(ls[0] + rs[0]) * 0.5
    level = all(abs(w[1] - s[1]) <= cfg.level_tol * sw and
                abs(e[1] - s[1]) <= cfg.level_tol * sw
                for w, e, s in ((lw, le, ls), (rw, re, rs)))
    out = abs(lw[0] - cx) >= cfg.out_min * sw and \
        abs(rw[0] - cx) >= cfg.out_min * sw and \
        (lw[0] - cx) * (rw[0] - cx) < 0
    between = all(min(s[0], w[0]) - 1e-6 <= e[0] <= max(s[0], w[0]) + 1e-6
                  for w, e, s in ((lw, le, ls), (rw, re, rs)))
    if level and out and between:
        return LAND
    return None


class GestureFilter:
    """Consecutive-read counting and the latches."""

    def __init__(self, cfg: GestureConfig | None = None):
        self.cfg = cfg or GestureConfig()
        self.reset()

    def reset(self) -> None:
        self._shape: str | None = None
        self._count = 0
        self._last_t: float | None = None
        self.hold = False
        self.land = False

    def update(self, kps, now: float) -> str | None:
        """Feed one pose read of the TARGET (None when the target's pose was
        not read). Returns the shape seen, for the log."""
        cfg = self.cfg
        if not cfg.enabled:
            return None
        if self._last_t is not None and now - self._last_t > cfg.max_gap_s:
            self._shape, self._count = None, 0
        self._last_t = now
        shape = None if kps is None else _classify(
            np.asarray(kps, dtype=np.float32).reshape(-1, 2), cfg)
        if shape is None or shape != self._shape:
            self._shape, self._count = shape, (1 if shape else 0)
        else:
            self._count += 1
        if self._shape == LAND and self._count >= cfg.reads:
            self.land = True
        elif self._shape == HOLD and self._count >= cfg.reads:
            self.hold = True
        return shape

    def clear_requests(self) -> None:
        """Drop the HOLD and LAND latches (the companion is down or the
        pilot has the sticks); the shape count is kept."""
        self.hold = False
        self.land = False

    @property
    def accept_ready(self) -> bool:
        """The HOLD shape held long enough to accept a pending binding."""
        return self._shape == HOLD and self._count >= self.cfg.accept_reads

    @property
    def request(self) -> str | None:
        if self.land:
            return LAND
        if self.hold:
            return HOLD
        return None


def match_pose(target_box, poses, min_iou: float = 0.3):
    """The keypoints of the pose whose box best overlaps the target's."""
    if target_box is None:
        return None
    tx1, ty1, tx2, ty2 = (float(v) for v in target_box)
    best, best_iou = None, min_iou
    for box, kps in poses:
        x1, y1, x2, y2 = box
        iw = max(0.0, min(tx2, x2) - max(tx1, x1))
        ih = max(0.0, min(ty2, y2) - max(ty1, y1))
        inter = iw * ih
        union = (tx2 - tx1) * (ty2 - ty1) + (x2 - x1) * (y2 - y1) - inter
        iou = inter / union if union > 1e-9 else 0.0
        if iou > best_iou:
            best, best_iou = kps, iou
    return best


def shoulder_width_px(kps) -> float:
    k = np.asarray(kps, dtype=np.float32).reshape(-1, 2)
    if len(k) < 7 or not _ok(k[L_SH], k[R_SH]):
        return math.nan
    return float(np.hypot(*(k[L_SH] - k[R_SH])))
