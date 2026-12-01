#!/usr/bin/env python3
"""Write fixed-input-shape copies of the SCRFD face detector.

    python tools/fix_scrfd_shape.py              # 192 (ROI) and 640 (full)
    python tools/fix_scrfd_shape.py --sizes 192 256

Why: det_10g.onnx declares a dynamic input [1,3,?,?] but its OUTPUT shapes
are annotated for 640 (12800 = (640/8)^2 * 2 anchors). ORT's CoreML EP cannot
compile a dynamic graph as one unit, splits it into islands joined by CPU
copies, and at any size other than 640 trips over the stale 640 output
annotations. A copy with the input pinned and the output shapes re-inferred
is static end to end, so CoreML can take it whole.

Nothing is downloaded: this rewrites the model already in models/buffalo_l.
Each copy is checked numerically against the dynamic original on CPU before
it is kept.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def fixed_path(det_model: str, size: int) -> str:
    """Where the fixed copy for `size` lives (next to the original)."""
    base, ext = os.path.splitext(det_model)
    return f"{base}_fixed{int(size)}{ext}"


def make_fixed(src: str, size: int, dst: str | None = None) -> str:
    import onnx
    from onnx import shape_inference
    from onnxruntime.tools.onnx_model_utils import make_input_shape_fixed

    dst = dst or fixed_path(src, size)
    model = onnx.load(src)
    name = model.graph.input[0].name
    make_input_shape_fixed(model.graph, name, [1, 3, int(size), int(size)])
    # The outputs carry 640-based annotations; drop them and every stale
    # intermediate shape so inference recomputes them from the new input.
    for out in model.graph.output:
        out.type.tensor_type.ClearField("shape")
    del model.graph.value_info[:]
    model = shape_inference.infer_shapes(model, strict_mode=True)
    onnx.checker.check_model(model)
    onnx.save(model, dst)
    return dst


def verify(src: str, dst: str, size: int) -> float:
    """Max abs difference between original and fixed copy on CPU."""
    import onnxruntime as ort
    rng = np.random.default_rng(0)
    x = rng.uniform(-1, 1, (1, 3, size, size)).astype(np.float32)
    a = ort.InferenceSession(src, providers=["CPUExecutionProvider"])
    b = ort.InferenceSession(dst, providers=["CPUExecutionProvider"])
    oa = a.run(None, {a.get_inputs()[0].name: x})
    ob = b.run(None, {b.get_inputs()[0].name: x})
    return max(float(np.max(np.abs(p - q))) for p, q in zip(oa, ob))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", default=os.path.join(
        ROOT, "models", "buffalo_l", "det_10g.onnx"))
    ap.add_argument("--sizes", type=int, nargs="+", default=[192, 640])
    args = ap.parse_args()
    for size in args.sizes:
        if size % 32:
            print(f"skip {size}: SCRFD needs a multiple of 32")
            continue
        dst = make_fixed(args.model, size)
        err = verify(args.model, dst, size)
        if err > 1e-4:
            os.remove(dst)
            print(f"FAIL {size}: max diff {err:.2e}, copy removed")
            return 1
        print(f"ok   {os.path.basename(dst)}  max diff vs original {err:.1e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
