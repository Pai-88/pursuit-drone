#!/usr/bin/env python3
"""Make fixed-input-shape copies of the detector graph.

    vision/.venv/bin/python vision/tools/fix_shapes.py            # 480x640
    vision/.venv/bin/python vision/tools/fix_shapes.py --hw 480x640 640x640
    vision/.venv/bin/python vision/tools/fix_shapes.py --bench    # + timings

Why this exists
-----------------------------------
`models/yolo11n.onnx` from the Ultralytics release was exported with
`dynamic=True`: its input is `[batch, 3, height, width]`. ONNX Runtime's CoreML
provider cannot compile a graph whose input shape is unknown, so it either
partitions the graph into many small CoreML pieces with CPU glue between them
or hands most nodes back to the CPU. Measured on this laptop the dynamic graph
on "CoreML" was SLOWER than plain CPU. Fixing every dim lets CoreML compile the
whole graph once for the Neural Engine.

The analog FPV camera (BetaFPV C04 through a UVC receiver) delivers 4:3 frames,
640x480. A square 640x640 input spends a quarter of every inference on grey
letterbox bars; the native 480x640 (H x W) input spends none. Both are multiples
of the stride (32), which the YOLO head requires.

This script is the ONLY way the fixed copies are made: they are build products
of `models/yolo11n.onnx`, generated here, never committed by hand (models/ is
gitignored anyway). `fetch_models.py` calls `make_fixed()` after downloading.
Nothing is downloaded by this script.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
SRC = os.path.join(MODELS, "yolo11n.onnx")
DEFAULT_HW = ((480, 640),)


def fixed_path(src: str, h: int, w: int) -> str:
    stem, ext = os.path.splitext(src)
    return f"{stem}_{h}x{w}{ext}"


def make_fixed(src: str = SRC, h: int = 480, w: int = 640,
               force: bool = False, quiet: bool = False) -> str:
    """Write `<stem>_<h>x<w>.onnx` with input [1,3,h,w] and static outputs.

    Returns the output path. Raises if the source graph is absent or the
    result does not load in ONNX Runtime with the requested shape.
    """
    import onnx
    from onnxruntime.tools.make_dynamic_shape_fixed import (
        fix_output_shapes, make_input_shape_fixed)

    if h % 32 or w % 32:
        raise ValueError(f"{h}x{w}: both dims must be multiples of 32")
    if not os.path.exists(src):
        raise FileNotFoundError(f"model not found: {src}\n"
                                f"  run:  python fetch_models.py")
    dst = fixed_path(src, h, w)
    if (not force and os.path.exists(dst)
            and os.path.getmtime(dst) >= os.path.getmtime(src)):
        if not quiet:
            print(f"  ok    {os.path.basename(dst)} (up to date)")
        return dst

    model = onnx.load(src)
    name = model.graph.input[0].name
    make_input_shape_fixed(model.graph, name, [1, 3, h, w])
    fix_output_shapes(model)
    # Record the fixed size so a reader of the file does not have to guess.
    meta = {p.key: p for p in model.metadata_props}
    for key, val in (("imgsz", f"[{h}, {w}]"), ("fixed_by",
                     "vision/tools/fix_shapes.py")):
        if key in meta:
            meta[key].value = val
        else:
            p = model.metadata_props.add()
            p.key, p.value = key, val
    onnx.checker.check_model(model)
    tmp = dst + ".part"
    onnx.save(model, tmp)

    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.log_severity_level = 4
    sess = ort.InferenceSession(tmp, sess_options=opts,
                                providers=["CPUExecutionProvider"])
    got = sess.get_inputs()[0].shape
    if list(got) != [1, 3, h, w]:
        os.remove(tmp)
        raise RuntimeError(f"fixed graph reports input {got}, wanted "
                           f"[1, 3, {h}, {w}]")
    os.replace(tmp, dst)
    if not quiet:
        out = sess.get_outputs()[0].shape
        print(f"  made  {os.path.basename(dst)}  in={got} out={out}")
    return dst


# ------------------------------------------------------------------ bench --

def bench(paths: list[str], image: str, n: int = 60) -> list[tuple]:
    """Median ms per inference, CPU vs CoreML, on a real frame.

    The frame is letterboxed exactly as the pipeline does it, so the number is
    the detector stage's cost and not a synthetic zeros tensor.
    """
    import cv2
    import numpy as np
    import onnxruntime as ort
    sys.path.insert(0, ROOT)
    from pursuit.onnxbase import letterbox, static_input_hw

    frame = cv2.imread(image)
    if frame is None:
        raise SystemExit(f"cannot read {image}")
    rows = []
    for path in paths:
        hw = static_input_hw(path) or (640, 640)
        padded, *_ = letterbox(frame, hw)
        blob = np.ascontiguousarray(
            padded[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32) / 255.0
        for prov in ("CPUExecutionProvider", "CoreMLExecutionProvider"):
            if prov not in ort.get_available_providers():
                continue
            opts = ort.SessionOptions()
            opts.log_severity_level = 4
            provs = [prov] if prov == "CPUExecutionProvider" else \
                [prov, "CPUExecutionProvider"]
            sess = ort.InferenceSession(path, sess_options=opts,
                                        providers=provs)
            name = sess.get_inputs()[0].name
            for _ in range(5):
                sess.run(None, {name: blob})
            ts = []
            for _ in range(n):
                t0 = time.perf_counter()
                sess.run(None, {name: blob})
                ts.append((time.perf_counter() - t0) * 1e3)
            ts.sort()
            rows.append((os.path.basename(path), f"{hw[0]}x{hw[1]}",
                         prov.replace("ExecutionProvider", ""),
                         ts[len(ts) // 2], ts[int(len(ts) * 0.9)]))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--hw", nargs="*", default=None,
                    help="HxW sizes, default 480x640 (native 4:3)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--bench", action="store_true",
                    help="time CPU vs CoreML, dynamic vs fixed")
    ap.add_argument("--image", default=os.path.join(ROOT, "camera_test.jpg"))
    args = ap.parse_args()

    sizes = DEFAULT_HW
    if args.hw:
        sizes = tuple(tuple(int(v) for v in s.lower().split("x"))
                      for s in args.hw)
    made = [make_fixed(args.src, h, w, force=args.force) for h, w in sizes]

    if args.bench:
        print(f"\nbench on {os.path.basename(args.image)} (median / p90 ms)")
        for name, hw, prov, med, p90 in bench([args.src] + made, args.image):
            print(f"  {name:24} {hw:>8}  {prov:7} {med:7.2f} {p90:7.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
