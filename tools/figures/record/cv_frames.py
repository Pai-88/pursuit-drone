#!/usr/bin/env python3
"""The ground station's own display in its three lock states, for the design record.

    vision/.venv/bin/python tools/figures/record/cv_frames.py

Writes docs/record/fig/cv_hud_searching.png, cv_hud_locked.png, cv_hud_coasting.png and cv_hud.json.

Every pixel of the overlay is drawn by vision/pursuit/hud.py from the result of vision/pursuit/pipeline.py, the
code the ground station runs: detector, tracker, face stage, lock, controller. Three things differ from a flight:

  * The video is a still public test photo from vision/tests/data, fed 30 times a second, each frame stamped with
    its monotonic grab time as the capture thread stamps it. Each photo is cropped to 4:3 and scaled to 640 x 480,
    the frame size of the analog camera.
  * The person to follow ("SUBJECT") is enrolled into a temporary gallery, deleted on exit, from the MIRROR IMAGE
    of the zidane.jpg crop (3 vectors: as is and after JPEG quality 40 and 70). The face score on the display is
    therefore the same man's face against its mirror image: it shows the display, not the accuracy of the model.
    The real gallery in vision/targets is not read.
  * COASTING is forced: on 4 frames the detector's box for the followed man is removed before the tracker sees
    it, the way a missed detection removes it. Everything after the detector runs unchanged.

SEARCHING uses bus.jpg, where nobody in view is enrolled: every person gets a track number and UNKNOWN.
No aircraft and no link: the display shows OFFLINE: TEST MODE, as run.py does without --link.
"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recdata import FIG, ROOT  # noqa: E402

sys.path.insert(0, str(ROOT / "vision"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from pursuit.bytetrack import Track  # noqa: E402
from pursuit.config import Config  # noqa: E402
from pursuit.face import FaceAnalyzer  # noqa: E402
from pursuit.gallery import Gallery  # noqa: E402
from pursuit.hud import Hud  # noqa: E402
from pursuit.pipeline import Pipeline  # noqa: E402

DATA = ROOT / "vision" / "tests" / "data"
FPS = 30.0
W, H = 640, 480


def crop43(img, cx_frac=0.5, cy_frac=0.5):
    """Largest 4:3 crop around a centre (as fractions of the photo), scaled to 640 x 480."""
    h, w = img.shape[:2]
    cw, ch = (w, int(round(w * 3 / 4))) if w * 3 <= h * 4 else (int(round(h * 4 / 3)), h)
    x0 = int(round(min(max(cx_frac * w - cw / 2, 0), w - cw)))
    y0 = int(round(min(max(cy_frac * h - ch / 2, 0), h - ch)))
    return cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_AREA), (x0, y0, cw, ch)


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def describe(r, k):
    """What the display was drawn from, for the JSON."""
    lk = r.lock
    return {"frame": k, "state": lk.state.value, "source": lk.source, "confidence": round(float(lk.confidence), 3),
            "miss_frames": int(lk.miss_frames),
            "tracks": [{"id": int(t.track_id), "box": [int(round(v)) for v in t.xyxy],
                        "identity": getattr(t, "identity", None),
                        "identity_score": round(float(getattr(t, "identity_score", 0.0)), 3),
                        "target": bool(getattr(t, "is_target", False)),
                        "predicted": bool(getattr(t, "predicted", False))} for t in r.tracks],
            "faces": [{"box": [int(round(v)) for v in f.xyxy], "score": round(float(f.score), 3)} for f in r.faces],
            "command": {"yaw_rate_dps": round(r.command.yaw_rate, 2), "pitch_deg": round(r.command.pitch, 2),
                        "alt_sp_m": round(r.command.alt_sp, 2)},
            "timings_ms": {"detect": round(r.timings.detect, 1), "face": round(r.timings.face, 1),
                           "total": round(r.timings.total, 1)}}


def run(pipe, hud, frame, n, drop=()):
    """Feed `frame` n times on a 30 fps clock. On frames in `drop` the detection of the followed person (the box
    overlapping the last lock box) is removed before the tracker. Returns [(k, result, display, description)]."""
    real = pipe.detector
    last = {"box": None, "drop": False}

    def detector(img):
        ds = real(img)
        if last["drop"] and last["box"] is not None:
            ds = [d for d in ds if iou(d.xyxy, last["box"]) < 0.5]
        return ds

    pipe.detector = detector
    out = []
    due = time.monotonic()
    for k in range(1, n + 1):
        last["drop"] = k in drop
        # Paced like a 30 fps camera and stamped with the monotonic grab time, as the capture thread does, so the
        # controller's latency arithmetic sees a real clock.
        wait = due - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        grab = time.monotonic()
        due = grab + 1.0 / FPS
        r = pipe.process(frame, t_frame=grab)
        if r.lock.has_target and not last["drop"]:
            last["box"] = np.array(r.lock.xyxy, dtype=float)
        # described now: track objects are shared across frames and change after this one
        out.append((k, r, hud.draw(r), describe(r, k)))
    pipe.detector = real
    return out


def main():
    cfg = Config()
    zid = cv2.imread(str(DATA / "zidane.jpg"))
    bus = cv2.imread(str(DATA / "bus.jpg"))
    z_frame, z_crop = crop43(zid, cx_frac=(150 + 480) / zid.shape[1])
    b_frame, b_crop = crop43(bus, cy_frac=0.585)

    gdir = Path(tempfile.mkdtemp(prefix="pursuit_demo_gallery_"))
    try:
        cfg.gallery = str(gdir)
        fa = FaceAnalyzer(cfg.face, cfg.providers)
        mirror = cv2.flip(z_frame, 1)
        vecs = []
        for q in (None, 40, 70):
            img = mirror
            if q is not None:
                ok, buf = cv2.imencode(".jpg", mirror, [cv2.IMWRITE_JPEG_QUALITY, q])
                img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
            faces = sorted(fa.detect_and_embed(img), key=lambda f: (f.xyxy[0] + f.xyxy[2]) / 2)
            vecs.append(faces[-1].embedding)        # mirrored, the shouting man is the face on the right
        Gallery(str(gdir)).save("subject", np.stack(vecs))

        # SEARCHING: nobody enrolled is in view
        Track.reset_ids()
        pipe = Pipeline(cfg, target_name="subject", quiet=True)
        hud = Hud(aim_bias=cfg.control.aim_y_bias)
        seq = run(pipe, hud, b_frame, 12)
        shots = {"searching": seq[-1]}

        # LOCKED, then COASTING through 4 missed detections of the followed man
        Track.reset_ids()
        pipe = Pipeline(cfg, target_name="subject", quiet=True)
        hud = Hud(aim_bias=cfg.control.aim_y_bias)
        drop = set(range(26, 30))
        seq = run(pipe, hud, z_frame, 34, drop=drop)
        locked = [s for s in seq if s[0] < min(drop) and s[1].lock.state.value == "LOCKED"
                  and s[1].timings.face_ran and len(s[1].faces) >= 2]
        coast = [s for s in seq if s[0] in drop and s[1].lock.state.value == "COASTING"]
        if not locked or len(coast) < 3:
            raise SystemExit("the run did not reach LOCKED with a face frame, or did not coast: nothing written")
        shots["locked"] = locked[-1]
        shots["coasting"] = coast[2]                 # third missed frame
        relock = next((s[0] for s in seq if s[0] > max(drop) and s[1].lock.state.value == "LOCKED"), None)
        states = [s[1].lock.state.value for s in seq]
    finally:
        shutil.rmtree(gdir, ignore_errors=True)

    meta = {"chart": "cv_hud",
            "files": [f"docs/record/fig/cv_hud_{n}.png" for n in ("searching", "locked", "coasting")],
            "drawn_by": "tools/figures/record/cv_frames.py: vision/pursuit/pipeline.py and vision/pursuit/hud.py",
            "shows": "The ground station display in its three lock states, at the analog camera's 640 x 480.",
            "status": "Public test photos fed as video; target enrolled from the mirror image of the same photo; "
                      "COASTING forced by removing the followed man's detection on 4 frames. No aircraft, no link.",
            "inputs": {"searching": {"photo": "vision/tests/data/bus.jpg", "crop_xywh": list(b_crop)},
                       "locked_and_coasting": {"photo": "vision/tests/data/zidane.jpg", "crop_xywh": list(z_crop),
                                               "detection_removed_on_frames": sorted(drop)}},
            "enrolment": "3 vectors of the face on the right of the mirrored zidane.jpg crop (as is, JPEG 40, "
                         "JPEG 70), in a temporary gallery deleted after the run",
            "lock_states_by_frame": states, "relocked_on_frame": relock,
            "frames": {n: d for n, (k, r, _, d) in shots.items()},
            "thresholds": {"match_thres": cfg.face.match_thres, "veto_thres": cfg.face.veto_thres}}
    for n, (k, r, img, _) in shots.items():
        p = FIG / f"cv_hud_{n}.png"
        cv2.imwrite(str(p), img)
        print(f"wrote {p.relative_to(ROOT)}  frame {k}  {r.lock.state.value}  {img.shape[1]} x {img.shape[0]}")
    with open(FIG / "cv_hud.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
        fh.write("\n")
    print(json.dumps(meta["frames"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
