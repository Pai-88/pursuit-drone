"""Person detector: YOLO11n, ONNX, person class only.

YOLO11's exported graph emits `(1, 84, N)`: rows 0-3 are the box as
centre-x, centre-y, width, height in letterboxed pixels, rows 4-83 are the 80
COCO class scores (already sigmoid'd, no separate objectness, as in the v8+
anchor-free head). We slice the single row we care about instead of taking an
argmax over 80 classes, which removes most of the post-processing cost.
"""
from __future__ import annotations

import numpy as np

from .config import DetectorConfig
import os

from .onnxbase import Session, letterbox, make_session, nms, static_input_hw


def _fixed_copy(model: str, hw: tuple[int, int]) -> tuple[str, str]:
    """Path of the fixed-shape sibling, generating it if needed.

    Falls back to the dynamic graph (which then runs on CPU) if the copy
    cannot be made, e.g. the `onnx` package is not installed.
    """
    h, w = int(hw[0]), int(hw[1])
    stem, ext = os.path.splitext(model)
    fixed = f"{stem}_{h}x{w}{ext}"
    if os.path.exists(fixed):
        return fixed, f"fixed-shape copy {os.path.basename(fixed)}"
    try:
        import importlib.util
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        spec = importlib.util.spec_from_file_location(
            "_fix_shapes", os.path.join(root, "tools", "fix_shapes.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out = mod.make_fixed(model, h, w, quiet=True)
        return out, f"generated {os.path.basename(out)}"
    except FileNotFoundError:
        raise
    except Exception as exc:                              # pragma: no cover
        return model, f"no fixed copy ({type(exc).__name__}: {exc})"


class Detection:
    """One person box in original-image coordinates."""

    __slots__ = ("xyxy", "score")

    def __init__(self, xyxy: np.ndarray, score: float):
        self.xyxy = xyxy.astype(np.float32)
        self.score = float(score)

    # -- geometry helpers used by the tracker, control loop and HUD --------
    @property
    def cx(self) -> float:
        return float((self.xyxy[0] + self.xyxy[2]) * 0.5)

    @property
    def cy(self) -> float:
        return float((self.xyxy[1] + self.xyxy[3]) * 0.5)

    @property
    def w(self) -> float:
        return float(self.xyxy[2] - self.xyxy[0])

    @property
    def h(self) -> float:
        return float(self.xyxy[3] - self.xyxy[1])

    @property
    def area(self) -> float:
        return self.w * self.h

    def __repr__(self) -> str:                            # pragma: no cover
        return (f"<Detection {self.xyxy.round(0).astype(int).tolist()} "
                f"{self.score:.2f}>")


class PersonDetector:
    """`fixed_hw` = (H, W) asks for a fixed-shape copy of the graph.

    The release yolo11n.onnx has a dynamic input, which CoreML cannot compile
    as one graph (measured: 38.9 ms on "CoreML" vs 18.1 ms on CPU, against
    4.2 ms for a fixed 480x640 copy on CoreML). When `fixed_hw` is
    given and the configured model is dynamic, the detector uses
    `<stem>_<H>x<W>.onnx`, generating it with tools/fix_shapes.py if it is
    missing. CoreML is only used for a static graph; a dynamic one runs on CPU
    on purpose (see onnxbase.Session.static_only_accel).
    """

    def __init__(self, cfg: DetectorConfig, providers,
                 fixed_hw: tuple[int, int] | None = None,
                 model_path: str | None = None):
        self.cfg = cfg
        model = model_path or cfg.model
        self.note = ""
        if fixed_hw is not None and static_input_hw(model) is None:
            model, self.note = _fixed_copy(model, fixed_hw)
        self.model_path = model
        self.session: Session = make_session(model, providers,
                                             static_only_accel=True)
        if self.session.fallback_reason:
            self.note = (self.note + "; " if self.note else "") + \
                self.session.fallback_reason
        # Respect a fixed input size baked into the graph at export time;
        # otherwise the configured square size.
        hw = static_input_hw(model)
        self.input_hw: tuple[int, int] = hw if hw else (cfg.imgsz, cfg.imgsz)
        # Kept for callers that print one number: the long side.
        self.imgsz = max(self.input_hw)
        self.session.warmup((1, 3, *self.input_hw))

    @property
    def last_ms(self) -> float:
        return self.session.last_ms

    # ------------------------------------------------------------------ run --
    def __call__(self, frame: np.ndarray) -> list[Detection]:
        cfg = self.cfg
        padded, scale, dx, dy = letterbox(frame, self.input_hw)

        # BGR->RGB, HWC->CHW, 0-255 -> 0-1.
        blob = padded[:, :, ::-1].transpose(2, 0, 1)[None]
        blob = np.ascontiguousarray(blob, dtype=np.float32) / 255.0

        raw = self.session.run1(blob)[0]

        pred = np.squeeze(raw, axis=0) if raw.ndim == 3 else raw
        # Accept either (84, N) or (N, 84): exporters disagree, and a wrong
        # guess here silently produces garbage boxes rather than an error.
        if pred.shape[0] < pred.shape[1]:
            pred = pred.T                                  # -> (N, 84)

        scores = pred[:, 4 + cfg.class_id]
        keep = scores >= cfg.conf_thres
        if not np.any(keep):
            return []

        pred = pred[keep]
        scores = scores[keep]

        # cxcywh (letterboxed px) -> xyxy (original px)
        cx, cy, w, h = pred[:, 0], pred[:, 1], pred[:, 2], pred[:, 3]
        boxes = np.stack([cx - w * 0.5, cy - h * 0.5,
                          cx + w * 0.5, cy + h * 0.5], axis=1)
        boxes[:, [0, 2]] -= dx
        boxes[:, [1, 3]] -= dy
        boxes /= scale

        fh, fw = frame.shape[:2]
        # Assigned back: np.clip(..., out=boxes[:, [0, 2]]) wrote into a
        # fancy-index COPY and changed nothing (review item 86, GS-12).
        boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, fw - 1)
        boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, fh - 1)

        idx = nms(boxes, scores, cfg.nms_iou, cfg.max_det)
        return [Detection(boxes[i], scores[i]) for i in idx]
