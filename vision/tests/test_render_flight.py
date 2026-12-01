"""tools/render_flight.py: blur coverage, framing and levelling, on
synthetic frames (no person's face in any image: 'faces' are textured
patches a stub finder reports)."""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import render_flight as rf                                       # noqa: E402

W, H = 320, 180            # sensor orientation; upright 180 x 320


def frames_and_rows(n=30, rotate_deg=90):
    rng = np.random.default_rng(4)
    tex = rng.integers(0, 255, (H, W, 3)).astype(np.uint8)
    rows = [{"exp_ms": 1000 + i * 1000 / 30.0,
             "box": [60.0, 40.0, 120.0, 260.0] if i % 10 else None,
             "att": [3.0, 0.0, 0.0]} for i in range(n)]
    return (lambda: iter([tex.copy() for _ in range(n)])), rows, \
        {"rotate_deg": rotate_deg, "full_upright_w": H}


TARGET_FACE = (80.0, 45.0, 100.0, 65.0)     # inside the top of the box
OTHER_FACE = (20.0, 200.0, 40.0, 220.0)


def test_every_face_but_the_targets_is_blurred():
    frames, rows, meta = frames_and_rows()
    seen = {}

    def finder(img):
        seen["img"] = img
        return [TARGET_FACE, OTHER_FACE]

    up = rf.upright(next(frames()), 90)
    ref = up.copy()
    n = rf.blur_faces(up, [TARGET_FACE, OTHER_FACE],
                      keep=rf.target_face([TARGET_FACE, OTHER_FACE],
                                          rows[1]["box"]))
    assert n == 1
    x1, y1, x2, y2 = (int(v) for v in OTHER_FACE)
    assert up[y1:y2, x1:x2].std() < 0.5 * ref[y1:y2, x1:x2].std()
    x1, y1, x2, y2 = (int(v) for v in TARGET_FACE)
    assert np.array_equal(up[y1:y2, x1:x2], ref[y1:y2, x1:x2])
    out = list(rf.render(frames, rows, meta, finder))
    s = rf.render.summary
    assert s["frames"] == 30 and len(out) == 30
    # frames 0, 10, 20 have no target box: both faces blurred there
    assert s["frames_no_target"] == 3
    assert s["faces_blurred"] == 27 + 2 * 3
    assert s["faces_kept"] == 27


def test_crop_follows_the_target_on_the_upper_third():
    boxes = [[30.0 + i, 110.0, 80.0 + i, 300.0] for i in range(40)]
    crops = rf.plan_crops(boxes, (180, 320), (144, 256))
    assert rf.thirds_share(boxes, crops, 256) >= 0.8
    # a head at the very top cannot sit on the third line: the crop stays
    # inside the frame rather than inventing pixels
    high = [[30.0, 5.0, 80.0, 200.0]] * 10
    assert rf.thirds_share(high, rf.plan_crops(high, (180, 320),
                                               (144, 256)), 256) == 0.0
    for (left, top) in crops:
        assert 0 <= left <= 180 - 144 and 0 <= top <= 320 - 256


def test_levelling_turns_against_the_roll():
    img = np.zeros((101, 101, 3), np.uint8)
    img[50, :] = 255                                   # a level line
    tilted = rf.level(img, 10.0)
    ys = np.nonzero(tilted[:, 10, 0] > 128)[0]
    ye = np.nonzero(tilted[:, 90, 0] > 128)[0]
    assert ys.size and ye.size and ys.mean() != pytest.approx(ye.mean())
    assert rf.level(img, 0.0) is img


def test_session_files_round_trip(tmp_path):
    (tmp_path / "meta.json").write_text(json.dumps({"rotate_deg": 270}))
    (tmp_path / "flight.jsonl").write_text(
        json.dumps({"exp_ms": 5, "box": None}) + "\n")
    meta, rows = rf.read_session(str(tmp_path))
    assert meta["rotate_deg"] == 270 and rows[0]["exp_ms"] == 5
    assert rf.row_at(rows, 30)["exp_ms"] == 5 and rf.row_at(rows, 90) is None
