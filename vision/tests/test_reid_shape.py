"""Review item 10 (GS-01, GS-11): no recompiles inside the loop on the
laptop's bench path. Re-ID runs one constant batch-1 shape, so alternating
1, 2, 3, 1 people never recompiles; the face ROI session is built at start.
"""
from __future__ import annotations

import os
import time

import numpy as np
import pytest

from pursuit.config import Config

MODELS = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "models")


@pytest.mark.slow
def test_alternating_people_counts_stay_fast():
    from pursuit import reid as reid_mod
    cfg = Config()
    r = reid_mod.load(cfg.body, cfg.providers)
    if r is None:
        pytest.skip("person re-ID model not fetched")
    frame = np.random.default_rng(0).integers(0, 255, (480, 640, 3)).astype(
        np.uint8)
    boxes = [(50, 60, 150, 400), (250, 50, 350, 420), (450, 70, 560, 430)]
    r.embed_many(frame, boxes[:1])                     # warm
    worst = 0.0
    for n in (1, 2, 3, 1, 3, 2, 1):
        t0 = time.perf_counter()
        out = r.embed_many(frame, boxes[:n])
        per = (time.perf_counter() - t0) * 1e3 / n
        worst = max(worst, per)
        assert len(out) == n and all(v is not None for v in out)
    assert worst < 20.0, f"{worst:.1f} ms per crop: the graph recompiled"


@pytest.mark.slow
def test_face_roi_session_exists_before_the_first_person():
    from pursuit.face import FaceAnalyzer
    cfg = Config()
    if not os.path.exists(cfg.face.rec_model):
        pytest.skip("face model not fetched")
    fa = FaceAnalyzer(cfg.face, cfg.providers)
    assert fa._det_roi is not None and fa._det_full is None
    assert fa.det is fa._det_roi
