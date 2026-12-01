#!/usr/bin/env python3
"""Data for the degradation chart of the PURSUIT-1 design record.

    vision/.venv/bin/python tools/figures/record/prep_degradation.py

Runs the sweep of vision/tools/degradation_sweep.py (same image, same degradations, same parameters, same
measurement) and writes docs/record/fig/data/ml_degradation.csv and docs/record/fig/ml_degradation.json instead of
printing a table. tools/figures/record/ml_degradation.m draws it.

What it measures: one public photo (vision/tests/data/zidane.jpg). The largest face in the clean photo is the
reference; each degraded copy goes through the flight detector and face stage, and the chart shows the best
cosine similarity of any face found to that reference. It is the same face in every frame, so this shows how far
a degradation pulls a genuine score toward the 0.36 match threshold. One photo and one face: a check of the
degradation path, not a rate.

The degradations model the earlier OV2640 JPEG stream (SVGA, JPEG quality 12 by default), not the analog C04 camera
of the current design.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recdata import ROOT, drawn, write  # noqa: E402

VISION = ROOT / "vision"
sys.path.insert(0, str(VISION))
sys.path.insert(0, str(VISION / "tools"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import degradation_sweep as ds  # noqa: E402
from pursuit.config import Config  # noqa: E402
from pursuit.detect import PersonDetector  # noqa: E402
from pursuit.face import FaceAnalyzer  # noqa: E402

SWEEP = "vision/tools/degradation_sweep.py"
IMAGE = "vision/tests/data/zidane.jpg"
CONFIG = "vision/pursuit/config.py"


def main():
    img = cv2.imread(str(ROOT / IMAGE))
    cfg = Config()
    det = PersonDetector(cfg.detector, cfg.providers)
    fa = FaceAnalyzer(cfg.face, cfg.providers)
    ref_people = det(img)
    ref_faces = sorted(fa.detect_and_embed(img), key=lambda f: -f.w * f.h)
    target = ref_faces[0].embedding

    def measure(frame):                       # degradation_sweep.main().measure, unchanged
        people = det(frame)
        faces = fa.detect_and_embed(frame)
        best = max((float(target @ f.embedding) for f in faces), default=-1.0)
        biggest = max((min(f.w, f.h) for f in faces), default=0.0)
        return len(people), len(faces), best, biggest

    rows, table = [], []

    def add(group, label, x, frame):
        n, nf, sim, px = measure(frame)
        rows.append((group, "match", x, sim if nf else float("nan"), label))
        rows.append((group, "faces", x, nf, label))
        rows.append((group, "people", x, n, label))
        rows.append((group, "face_px", x, px, label))
        table.append((group, label, n, nf, px, sim))

    for name, w, h in ds.RESOLUTIONS:
        add("resolution", f"{name} {w} x {h}", w, ds.as_stream(img, w, h))
    for q in (5, 8, 12, 20, 30):
        add("quality", f"JPEG {q}", q, ds.as_stream(img, 800, 600, quality=q))
    for b in (0, 3, 5, 9, 15):
        add("blur", f"blur {b} px", b, ds.as_stream(img, 800, 600, blur=b))
    for s in (0, 4, 8, 16, 32):
        add("shear", f"shear {s} px", s, ds.as_stream(img, 800, 600, shear=s))
    for g in (0.35, 0.5, 0.75, 1.0, 1.5, 2.2):
        add("exposure", f"gain {g:g}", g, ds.as_stream(img, 800, 600, gain=g))
    combos = [("SVGA calm", dict(w=800, h=600, quality=12, blur=2, shear=2)),
              ("SVGA moving", dict(w=800, h=600, quality=12, blur=6, shear=10)),
              ("SVGA aggressive", dict(w=800, h=600, quality=10, blur=11, shear=22)),
              ("VGA moving", dict(w=640, h=480, quality=12, blur=6, shear=10)),
              ("QVGA moving", dict(w=320, h=240, quality=12, blur=4, shear=6))]
    for i, (label, kw) in enumerate(combos):
        kw = dict(kw)
        w, h = kw.pop("w"), kw.pop("h")
        add("combined", label, i + 1, ds.as_stream(img, w, h, **kw))

    rows += [("meta", "match_thres", 0, cfg.face.match_thres, ""), ("meta", "veto_thres", 0, cfg.face.veto_thres, ""),
             ("meta", "min_face_px", 0, cfg.face.min_face_px, ""), ("meta", "ref_people", 0, len(ref_people), ""),
             ("meta", "ref_faces", 0, len(ref_faces), ""),
             ("meta", "ref_face_px", 0, min(ref_faces[0].w, ref_faces[0].h), "")]
    for g, label, n, nf, px, sim in table:
        print(f"{g:11} {label:18} people {n}  faces {nf}  face {px:5.0f} px  match {sim:6.3f}")

    side = {
        "shows": "Best similarity of a face found in a degraded copy of one public photo to the same face in the "
                 "clean photo, through the flight detector and face stage, for each degradation of "
                 "vision/tools/degradation_sweep.py: stream resolution, JPEG quality, horizontal motion blur, "
                 "rolling-shutter shear, exposure gain and five combined cases.",
        "status": "Measured on one public test photo (vision/tests/data/zidane.jpg) and one face. A check of the "
                  "degradation path, not a rate. Models the earlier OV2640 JPEG stream, not the C04 analog camera.",
        "drawn": [drawn(f"{g}, {label}: similarity to the clean face", sim if nf else -1.0, "cosine", SWEEP,
                        "measure() of main(), rerun", "-1 means no face found") for g, label, n, nf, px, sim in table]
        + [drawn("match threshold", cfg.face.match_thres, "cosine", CONFIG, "FaceConfig.match_thres")]}
    write("ml_degradation", rows, side, [SWEEP, IMAGE, CONFIG], "prep_degradation.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
