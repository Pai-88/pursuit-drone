"""ONNX Runtime session factory.

The whole pipeline is ONNX: no torch, no ultralytics. That is partly forced
(this machine runs Python 3.14, which torch has no wheels for) and partly the
better engineering: ORT's CoreML provider puts the detector on the Apple
Neural Engine, the install is ~40MB instead of ~2.5GB, and the same graph
files run unchanged on a Jetson or a Pi later.

CoreML is *requested*, never assumed. Some operators fall back to CPU and some
ORT builds reject the provider outright, so `make_session` degrades quietly and
reports what it actually got in `.provider`.
"""
from __future__ import annotations

import os
import time
from typing import Sequence

import numpy as np
import onnxruntime as ort


def graph_input_shape(path: str) -> list | None:
    """First input's declared shape, read from the file without a session.

    Ints for fixed dims, strings (dim_param) or None for dynamic ones. Uses the
    `onnx` package when installed (no weights loaded); otherwise falls back to
    a throwaway CPU session, which is slower but always available.
    """
    try:
        import onnx
        m = onnx.load(path, load_external_data=False)
        inits = {i.name for i in m.graph.initializer}
        for inp in m.graph.input:
            if inp.name in inits:
                continue
            return [d.dim_value if d.HasField("dim_value") else
                    (d.dim_param or None)
                    for d in inp.type.tensor_type.shape.dim]
        return None
    except ImportError:
        pass
    opts = ort.SessionOptions()
    opts.log_severity_level = 4
    s = ort.InferenceSession(path, sess_options=opts,
                             providers=["CPUExecutionProvider"])
    return list(s.get_inputs()[0].shape)


def is_static_shape(shape) -> bool:
    return (isinstance(shape, (list, tuple)) and len(shape) > 0 and
            all(isinstance(d, int) and d > 0 for d in shape))


def static_input_hw(path: str) -> tuple[int, int] | None:
    """(H, W) of an NCHW graph whose input is fully fixed, else None."""
    shape = graph_input_shape(path)
    if is_static_shape(shape) and len(shape) == 4:
        return int(shape[2]), int(shape[3])
    return None


class Session:
    """A loaded ONNX graph plus the bookkeeping the pipeline wants.

    `static_only_accel`: keep an accelerator provider (CoreML) only when the
    graph's input shape is fully fixed. ORT's CoreML EP cannot compile a
    dynamic-shape graph as one unit; it splits it into CoreML islands joined by
    CPU copies, which measured SLOWER than plain CPU for yolo11n.
    So a dynamic graph is sent to the CPU on purpose, and `fallback_reason`
    says why. Opt-in, so sessions owned by other modules keep their behaviour.
    """

    def __init__(self, path: str, providers: Sequence[str],
                 static_only_accel: bool = False):
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"model not found: {path}\n"
                f"  run:  python fetch_models.py")
        self.fallback_reason = ""
        if static_only_accel:
            shape = graph_input_shape(path)
            if not is_static_shape(shape):
                providers = ["CPUExecutionProvider"]
                self.fallback_reason = (f"dynamic input {shape}: CoreML "
                                        f"skipped, CPU used")

        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        # Camera work is latency-bound, not throughput-bound: one frame at a
        # time, as fast as possible. Sequential execution avoids thread
        # thrash against the capture and control threads.
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.log_severity_level = 3          # errors only

        available = set(ort.get_available_providers())
        wanted = [p for p in providers if p in available]
        if "CPUExecutionProvider" not in wanted:
            wanted.append("CPUExecutionProvider")

        self.sess: ort.InferenceSession | None = None
        last_err: Exception | None = None
        # Walk the preference list down to bare CPU, so an unusable accelerator
        # costs a warning rather than the whole pipeline.
        for i in range(len(wanted)):
            try:
                self.sess = ort.InferenceSession(path, sess_options=opts,
                                                 providers=wanted[i:])
                break
            except Exception as exc:                      # pragma: no cover
                last_err = exc
        if self.sess is None:                             # pragma: no cover
            raise RuntimeError(f"could not load {path}: {last_err}")

        self.path = path
        self.provider = self.sess.get_providers()[0]
        self.inputs = [i.name for i in self.sess.get_inputs()]
        self.outputs = [o.name for o in self.sess.get_outputs()]
        self.input_shape = self.sess.get_inputs()[0].shape
        self.last_ms = 0.0

    def run(self, feed: dict[str, np.ndarray]) -> list[np.ndarray]:
        t0 = time.perf_counter()
        out = self.sess.run(self.outputs, feed)
        self.last_ms = (time.perf_counter() - t0) * 1e3
        return out

    def run1(self, array: np.ndarray) -> list[np.ndarray]:
        """Single-input convenience."""
        return self.run({self.inputs[0]: array})

    def warmup(self, shape: Sequence[int], n: int = 2) -> float:
        """Force graph compilation before the first real frame.

        CoreML compiles on first inference and that can take a second or more.
        Paying it during startup keeps it out of the control loop.
        """
        dummy = np.zeros(tuple(shape), dtype=np.float32)
        for _ in range(n):
            self.run1(dummy)
        return self.last_ms

    def __repr__(self) -> str:                            # pragma: no cover
        return (f"<Session {os.path.basename(self.path)} "
                f"{self.provider.replace('ExecutionProvider','')} "
                f"{self.last_ms:.1f}ms>")


def make_session(path: str, providers: Sequence[str],
                 static_only_accel: bool = False) -> Session:
    return Session(path, providers, static_only_accel=static_only_accel)


# ------------------------------------------------------------------ helpers --

def letterbox(img: np.ndarray, size,
              pad_value: int = 114) -> tuple[np.ndarray, float, int, int]:
    """Resize preserving aspect ratio, pad to the model input.

    `size` is an int (square input) or an (H, W) pair. A rectangular input
    matters for the analog FPV camera: its 640x480 frames fill a 480x640 input
    exactly, with no grey bars, where a square 640 input wastes a quarter of
    every inference on padding.

    Returns the padded image plus the scale and offsets needed to map boxes
    back to original-image coordinates. Getting this inverse wrong is the
    single most common source of "the boxes are shifted" bugs, so the mapping
    lives here next to the forward transform rather than in the detector.
    """
    import cv2

    if isinstance(size, (tuple, list)):
        out_h, out_w = int(size[0]), int(size[1])
    else:
        out_h = out_w = int(size)
    h, w = img.shape[:2]
    scale = min(out_w / w, out_h / h)
    nw = min(out_w, int(round(w * scale)))
    nh = min(out_h, int(round(h * scale)))
    if (nw, nh) == (w, h):
        resized = img
    else:
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)

    out = np.full((out_h, out_w, 3), pad_value, dtype=img.dtype)
    dx, dy = (out_w - nw) // 2, (out_h - nh) // 2
    out[dy:dy + nh, dx:dx + nw] = resized
    return out, scale, dx, dy


# Box helpers live in boxes.py (numpy only, so the onboard tracker can use
# them without ONNX Runtime). Re-exported here for existing callers.
from .boxes import iou_matrix, nms  # noqa: E402,F401

