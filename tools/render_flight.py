#!/usr/bin/env python3
"""Post-flight render of an onboard recording: framed, levelled, and with
every face but the target's blurred.

The aircraft has no gimbal, so the raw 2560 x 1440 recording (sensor
orientation, vision/maixcam/recorder.py) tilts with every follow command.
This turns it into the clip that may be shown, after the flight, on the
laptop:

  upright   turned by the session's rotate_deg (meta.json), as on board;
  level     each frame rotated by minus the logged roll at its exposure, so
            the horizon stays level;
  framing   a fixed-size crop that follows the target's logged box, with the
            head on the upper third line (rule of thirds), its path smoothed
            forward and backward (zero phase) so it does not jitter;
  privacy   every face found in the frame is blurred unless it is the
            target's (inside the top of the target's logged box). With no
            target box on a frame, every face is blurred: when unsure, blur
            (review items 19 and 36: RP-02, RP-05). The face finder runs here,
            on the laptop, on every frame; the aircraft logs no bystander
            face.

    vision/.venv/bin/python tools/render_flight.py SESSION_DIR \\
        --out SESSION_DIR/render.mp4

A summary JSON beside the output gives the two checks of FRONTIER step 20:
the share of frames with the head within 5 % of the frame height of the upper
third line (pass: 80 % or more), and how many faces were blurred and kept.
Publishing a render still needs the publication consent of every
identifiable person (cleared.json in the session, recorder.py).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

VISION = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "vision")
if VISION not in sys.path:
    sys.path.insert(0, VISION)


# ------------------------------------------------------------------ inputs --
def read_session(session: str) -> tuple[dict, list[dict]]:
    with open(os.path.join(session, "meta.json")) as fh:
        meta = json.load(fh)
    rows = []
    with open(os.path.join(session, "flight.jsonl")) as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return meta, rows


def upright(frame: np.ndarray, rotate_deg: int) -> np.ndarray:
    """The same turn as maixcam/camera.py (anticlockwise, np.rot90)."""
    k = {0: 0, 90: 1, 180: 2, 270: 3}[int(rotate_deg) % 360]
    return np.ascontiguousarray(np.rot90(frame, k)) if k else frame


def row_at(rows: list[dict], t_ms: float) -> dict | None:
    """The log row nearest in exposure time, if within 50 ms."""
    if not rows:
        return None
    lo, hi = 0, len(rows) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if rows[mid]["exp_ms"] <= t_ms:
            lo = mid
        else:
            hi = mid
    best = min((rows[lo], rows[hi]), key=lambda r: abs(r["exp_ms"] - t_ms))
    return best if abs(best["exp_ms"] - t_ms) <= 50 else None


# ----------------------------------------------------------------- privacy --
def target_face(faces, box, head_frac: float = 0.30):
    """Index of the face whose centre is in the top of the target box."""
    if box is None:
        return None
    x1, y1, x2, y2 = box
    hy = y1 + head_frac * (y2 - y1)
    best, best_d = None, math.inf
    for i, (fx1, fy1, fx2, fy2) in enumerate(faces):
        cx, cy = (fx1 + fx2) * 0.5, (fy1 + fy2) * 0.5
        if x1 <= cx <= x2 and y1 <= cy <= hy:
            d = abs(cx - (x1 + x2) * 0.5)
            if d < best_d:
                best, best_d = i, d
    return best


def blur_faces(img: np.ndarray, faces, keep=None, pad: float = 0.25
               ) -> int:
    """Blur every face box (padded) except index `keep`, in place."""
    import cv2
    h, w = img.shape[:2]
    n = 0
    for i, (x1, y1, x2, y2) in enumerate(faces):
        if i == keep:
            continue
        bw, bh = x2 - x1, y2 - y1
        a = max(0, int(x1 - pad * bw)), max(0, int(y1 - pad * bh))
        b = min(w, int(x2 + pad * bw) + 1), min(h, int(y2 + pad * bh) + 1)
        if b[0] - a[0] < 2 or b[1] - a[1] < 2:
            continue
        roi = img[a[1]:b[1], a[0]:b[0]]
        k = max(3, (max(roi.shape[:2]) // 3) | 1)
        small = cv2.resize(roi, (max(1, roi.shape[1] // 8),
                                 max(1, roi.shape[0] // 8)),
                           interpolation=cv2.INTER_AREA)
        img[a[1]:b[1], a[0]:b[0]] = cv2.GaussianBlur(
            cv2.resize(small, (roi.shape[1], roi.shape[0]),
                       interpolation=cv2.INTER_LINEAR), (k, k), 0)
        n += 1
    return n


# ----------------------------------------------------------------- framing --
def level(img: np.ndarray, roll_deg: float) -> np.ndarray:
    """Rotate by minus the roll (+ roll = right wing down) about the centre."""
    import cv2
    if not roll_deg or not math.isfinite(roll_deg):
        return img
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), -roll_deg, 1.0)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)


def smooth(values: list, alpha: float) -> list:
    """Forward then backward exponential smoothing (zero phase); None gaps
    are filled from the neighbours."""
    vals = [v for v in values]
    last = next((v for v in vals if v is not None), None)
    if last is None:
        return vals
    filled = []
    for v in vals:
        last = v if v is not None else last
        filled.append(last)
    fwd, acc = [], filled[0]
    for v in filled:
        acc = acc + alpha * (v - acc)
        fwd.append(acc)
    out, acc = [0.0] * len(fwd), fwd[-1]
    for i in range(len(fwd) - 1, -1, -1):
        acc = acc + alpha * (fwd[i] - acc)
        out[i] = acc
    return out


def plan_crops(boxes: list, frame_wh: tuple, crop_wh: tuple,
               alpha: float = 0.15, head_frac: float = 0.06) -> list:
    """Top-left corner of a crop_wh crop per frame: the target's head on
    the upper third line, horizontally centred, path smoothed, kept inside
    the frame. boxes: per frame xyxy or None."""
    W, H = frame_wh
    cw, ch = crop_wh
    cx = [None if b is None else (b[0] + b[2]) * 0.5 for b in boxes]
    hy = [None if b is None else b[1] + head_frac * (b[3] - b[1])
          for b in boxes]
    cx = smooth(cx, alpha) if any(v is not None for v in cx) \
        else [W * 0.5] * len(boxes)
    hy = smooth(hy, alpha) if any(v is not None for v in hy) \
        else [H / 3.0] * len(boxes)
    out = []
    for x, y in zip(cx, hy):
        left = min(max(x - cw * 0.5, 0.0), W - cw)
        top = min(max(y - ch / 3.0, 0.0), H - ch)
        out.append((int(round(left)), int(round(top))))
    return out


def thirds_share(boxes: list, crops: list, crop_h: int,
                 head_frac: float = 0.06, tol: float = 0.05) -> float:
    """Share of frames with a target whose head sits within tol x crop
    height of the crop's upper third line."""
    hits = n = 0
    for b, (_, top) in zip(boxes, crops):
        if b is None:
            continue
        n += 1
        head = b[1] + head_frac * (b[3] - b[1]) - top
        hits += abs(head - crop_h / 3.0) <= tol * crop_h
    return hits / n if n else float("nan")


# ------------------------------------------------------------------ render --
def render(frames, rows: list, meta: dict, find_faces, out_size=None,
           fps: float = 30.0, zoom: float = 0.8):
    """Two passes over `frames` (a re-iterable callable returning an
    iterator of sensor-orientation images): plan, then draw. Yields the
    output frames; the summary is in `render.summary` afterwards."""
    rot = int(meta.get("rotate_deg", 90))
    first = next(iter(frames()))
    up = upright(first, rot)
    H, W = up.shape[:2]
    cw = int(W * zoom) // 2 * 2
    ch = int(round(cw * 16 / 9)) // 2 * 2
    if ch > H:
        ch = H // 2 * 2
        cw = int(round(ch * 9 / 16)) // 2 * 2
    t0 = rows[0]["exp_ms"] if rows else 0.0
    # log boxes are in full upright pixels of the full channel; the video
    # may be smaller (a fallback resolution), so scale by width
    full_w = float(meta.get("full_upright_w", W))
    scale = W / full_w if full_w else 1.0
    boxes = []
    n_frames = 0
    for i, _ in enumerate(frames()):
        r = row_at(rows, t0 + i * 1000.0 / fps)
        b = r.get("box") if r else None
        boxes.append(None if b is None else [v * scale for v in b])
        n_frames += 1
    crops = plan_crops(boxes, (W, H), (cw, ch))
    summary = {"frames": n_frames, "crop": [cw, ch],
               "thirds_share": thirds_share(boxes, crops, ch),
               "faces_blurred": 0, "faces_kept": 0, "frames_no_target": 0}
    import cv2
    for i, raw in enumerate(frames()):
        img = upright(raw, rot).copy()
        r = row_at(rows, t0 + i * 1000.0 / fps)
        faces = list(find_faces(img))
        keep = target_face(faces, boxes[i])
        if boxes[i] is None:
            summary["frames_no_target"] += 1
        summary["faces_blurred"] += blur_faces(img, faces, keep)
        summary["faces_kept"] += keep is not None
        att = r.get("att") if r else None
        img = level(img, float(att[0]) if att else 0.0)
        left, top = crops[i]
        out = img[top:top + ch, left:left + cw]
        if out_size is not None:
            out = cv2.resize(out, out_size, interpolation=cv2.INTER_AREA)
        yield out
    render.summary = summary


def scrfd_faces():                                       # pragma: no cover
    """The laptop's SCRFD on the whole frame (no embedding is computed)."""
    from pursuit.config import Config
    from pursuit.face import FaceAnalyzer
    cfg = Config()
    cfg.face.use_roi = False
    fa = FaceAnalyzer(cfg.face, cfg.providers)
    return lambda img: [tuple(float(v) for v in f.xyxy) for f in fa.detect(img)]


def main(argv=None) -> int:                              # pragma: no cover
    import cv2
    ap = argparse.ArgumentParser(description="post-flight render")
    ap.add_argument("session")
    ap.add_argument("--video", help="default SESSION/video.h264")
    ap.add_argument("--out", help="default SESSION/render.mp4")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=float, default=30.0)
    args = ap.parse_args(argv)
    meta, rows = read_session(args.session)
    video = args.video or os.path.join(args.session, "video.h264")
    out = args.out or os.path.join(args.session, "render.mp4")
    w, h = (int(v) for v in args.size.lower().split("x"))

    def frames():
        cap = cv2.VideoCapture(video)
        while True:
            ok, f = cap.read()
            if not ok:
                break
            yield f
        cap.release()

    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), args.fps,
                             (w, h))
    for f in render(frames, rows, meta, scrfd_faces(), (w, h), args.fps):
        writer.write(f)
    writer.release()
    with open(out + ".json", "w") as fh:
        json.dump(render.summary, fh, indent=1)
    print(json.dumps(render.summary, indent=1))
    return 0


if __name__ == "__main__":                               # pragma: no cover
    raise SystemExit(main())
