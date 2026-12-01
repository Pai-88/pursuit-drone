#!/usr/bin/env python3
"""Time the video front end stages on a real frame, at the analog 640x480.

    vision/.venv/bin/python vision/tools/frontend_bench.py [--image PATH]

Prints median / p90 milliseconds for: the frame-health gate, single-field
deinterlace, CLAHE on L, and the detector (fixed 480x640) on the raw, the
deinterlaced and the CLAHE input, plus how many people each found. The point
is that the optional analog preprocessing is chosen from these numbers, not
from taste: both stay OFF by default.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pursuit.config import Config                               # noqa: E402
from pursuit.detect import PersonDetector                       # noqa: E402
from pursuit.frontend import (DetectorPreproc, FrameHealth,      # noqa: E402
                              FrontEndConfig)


def timeit(fn, n=200):
    for _ in range(5):
        fn()
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1e3)
    ts.sort()
    return ts[len(ts) // 2], ts[int(len(ts) * 0.9)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=os.path.join(ROOT, "tests", "data",
                                                    "zidane.jpg"))
    ap.add_argument("--noise", type=float, default=6.0,
                    help="analog-like gaussian noise sigma added")
    args = ap.parse_args()

    img = cv2.resize(cv2.imread(args.image), (640, 480))
    rng = np.random.default_rng(0)
    frame = np.clip(img + rng.normal(0, args.noise, img.shape), 0,
                    255).astype(np.uint8)

    gate = FrameHealth(FrontEndConfig(frozen_check=True))
    di = DetectorPreproc(FrontEndConfig(deinterlace=True))
    cl = DetectorPreproc(FrontEndConfig(clahe=True))
    both = DetectorPreproc(FrontEndConfig(deinterlace=True, clahe=True))

    rows = [("health gate", timeit(lambda: gate.check(frame))),
            ("deinterlace", timeit(lambda: di(frame))),
            ("clahe L", timeit(lambda: cl(frame))),
            ("deint + clahe", timeit(lambda: both(frame)))]
    cfg = Config()
    det = PersonDetector(cfg.detector, cfg.providers, fixed_hw=(480, 640))
    for name, inp in (("detect raw", frame), ("detect deint", di(frame)),
                      ("detect clahe", cl(frame))):
        n = len(det(inp))
        rows.append((f"{name} ({n} people)", timeit(lambda: det(inp), 100)))

    prov = det.session.provider.replace("ExecutionProvider", "")
    print(f"640x480 frame from {os.path.basename(args.image)}, "
          f"noise sigma {args.noise}, detector {prov} 480x640")
    for name, (med, p90) in rows:
        print(f"  {name:26} {med:7.3f} ms  p90 {p90:7.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
