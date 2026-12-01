"""The onboard model calls, behind the interface the shared lock expects.

The laptop runs ONNX graphs (pursuit/detect.py, face.py, reid.py); the
MaixCAM runs NPU models (.mud files) through maix.nn. The shared tracker,
lock and follow law see only what these return:

  detections   objects with `.xyxy` (float32 x1 y1 x2 y2) and `.score`, in
               upright detection pixels (180 x 320)
  faces        objects with `.xyxy`, `.score`, `.kps` (5 x 2), `.embedding`
               (unit vector), `.quality` (facequality.FaceQuality measured on
               the full-resolution crop) and `.px_scale` (crop px per
               detection px), so the lock's geometry checks work in
               detection pixels and its size gate in crop pixels
  poses        (xyxy, keypoints 17 x 2 with NaN where not seen)

Which face model runs here is open (FRONTIER step 12: choose or convert the
models). Its scores are on a different scale from the laptop's ArcFace R50,
so the device profile's thresholds are placeholders, set by VIS-001 on the
device, and arming is refused until they are (settings.py).
"""
from __future__ import annotations

import numpy as np

from pursuit.facequality import FaceQualityConfig, assess

from . import hal

COCO_PERSON = 0


class Det:
    """What the shared tracker needs of a detection: xyxy, score, area."""
    __slots__ = ("xyxy", "score")

    def __init__(self, xyxy, score: float):
        self.xyxy = np.asarray(xyxy, dtype=np.float32)
        self.score = float(score)

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = (float(v) for v in self.xyxy)
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)


class DeviceFace:
    __slots__ = ("xyxy", "score", "kps", "embedding", "quality", "px_scale")

    def __init__(self, xyxy, score, kps, embedding, quality, px_scale):
        self.xyxy = np.asarray(xyxy, dtype=np.float32)
        self.score = float(score)
        self.kps = np.asarray(kps, dtype=np.float32).reshape(5, 2)
        self.embedding = embedding
        self.quality = quality
        self.px_scale = float(px_scale)

    @property
    def w(self) -> float:
        return float(self.xyxy[2] - self.xyxy[0])

    @property
    def h(self) -> float:
        return float(self.xyxy[3] - self.xyxy[1])


class _CropFace:
    """A face in the crop's own pixels, for facequality.assess."""
    __slots__ = ("xyxy", "score", "kps")

    def __init__(self, xyxy, score, kps):
        self.xyxy, self.score, self.kps = xyxy, score, kps


class PersonDetector:
    """YOLO11n on the NPU, person class only (a portrait 224 x 320 model)."""

    def __init__(self, model: str, conf_th: float = 0.25, iou_th: float = 0.45,
                 min_area: float = 100.0):
        self.net = hal.yolo11(model)
        self.conf_th, self.iou_th, self.min_area = conf_th, iou_th, min_area

    def __call__(self, frame) -> list[Det]:
        out = []
        for o in self.net.detect(frame.image, conf_th=self.conf_th,
                                 iou_th=self.iou_th):
            if int(o.class_id) != COCO_PERSON:
                continue
            x1 = min(max(float(o.x), 0.0), frame.width - 1.0)
            y1 = min(max(float(o.y), 0.0), frame.height - 1.0)
            x2 = min(max(float(o.x + o.w), 0.0), frame.width - 1.0)
            y2 = min(max(float(o.y + o.h), 0.0), frame.height - 1.0)
            if (x2 - x1) * (y2 - y1) < self.min_area:
                continue
            out.append(Det((x1, y1, x2, y2), float(o.score)))
        return out


def _points(flat, n: int) -> np.ndarray:
    """maix keypoints [x0, y0, x1, y1, ...] -> (n, 2), NaN where negative."""
    a = np.full((n, 2), np.nan, dtype=np.float32)
    vals = list(flat or [])
    for i in range(min(n, len(vals) // 2)):
        x, y = float(vals[2 * i]), float(vals[2 * i + 1])
        if x >= 0 and y >= 0:
            a[i] = (x, y)
    return a


class FaceStage:
    """Face detection, landmarks and embedding on the target's head crop."""

    def __init__(self, detect_model: str, feature_model: str,
                 quality: FaceQualityConfig | None = None,
                 conf_th: float = 0.5, iou_th: float = 0.45):
        self.rec = hal.face_recognizer(detect_model, feature_model)
        self.quality_cfg = quality or FaceQualityConfig()
        self.conf_th, self.iou_th = conf_th, iou_th

    def read(self, crop) -> tuple[DeviceFace | None, str]:
        """(face, why-not). None when no face, or more than one readable
        face in the target's head region: then it is not clear whose face
        it is, so none is used."""
        objs = list(self.rec.recognize(crop.image, conf_th=self.conf_th,
                                       iou_th=self.iou_th, compare_th=1.0,
                                       get_feature=True))
        if not objs:
            return None, "no face"
        min_px = self.quality_cfg.min_px
        big = [o for o in objs if min(o.w, o.h) >= min_px]
        if len(big) > 1:
            return None, "two faces in the head region"
        o = max(objs, key=lambda q: q.w * q.h)
        x1, y1 = float(o.x), float(o.y)
        x2, y2 = x1 + float(o.w), y1 + float(o.h)
        kps = _points(getattr(o, "points", None), 5)
        if np.isnan(kps).any():
            return None, "no landmarks"
        q = assess(crop.bgr, _CropFace((x1, y1, x2, y2), float(o.score), kps),
                   self.quality_cfg)
        feat = np.asarray(list(getattr(o, "feature", []) or []),
                          dtype=np.float32)
        norm = float(np.linalg.norm(feat)) if feat.size else 0.0
        emb = feat / norm if norm > 1e-9 else None
        k = float(crop.scale)
        ox, oy = float(crop.det_box[0]), float(crop.det_box[1])
        det_xyxy = (ox + x1 / k, oy + y1 / k, ox + x2 / k, oy + y2 / k)
        det_kps = np.column_stack([ox + kps[:, 0] / k, oy + kps[:, 1] / k])
        face = DeviceFace(det_xyxy, float(o.score), det_kps, emb, q, k)
        return face, ("" if emb is not None else "no feature")


class PoseStage:
    """YOLO11n-pose on the detection frame, for the gestures (5 Hz)."""

    def __init__(self, model: str, conf_th: float = 0.4,
                 keypoint_th: float = 0.5):
        self.net = hal.yolo11(model)
        self.conf_th, self.keypoint_th = conf_th, keypoint_th

    def read(self, frame) -> list[tuple[tuple, np.ndarray]]:
        out = []
        for o in self.net.detect(frame.image, conf_th=self.conf_th,
                                 iou_th=0.45, keypoint_th=self.keypoint_th):
            if int(o.class_id) != COCO_PERSON:
                continue
            box = (float(o.x), float(o.y), float(o.x + o.w),
                   float(o.y + o.h))
            out.append((box, _points(getattr(o, "points", None), 17)))
        return out
