#!/usr/bin/env python3
"""Per-stage timing of the ground station pipeline, for the latency budget (arch_cv_latency).

    vision/.venv/bin/python tools/figures/arch_cv/stage_timing.py

Writes tools/figures/arch_cv/data/stage_timing.json.

Runs vision/pursuit/pipeline.py exactly as tools/figures/record/cv_frames.py does for the display frames: the same
two public test photos from vision/tests/data, cropped to 4:3 and scaled to 640 x 480, fed at 30 frames per second
with the monotonic grab time as the frame stamp, and the person to follow enrolled into a temporary gallery from the
MIRROR IMAGE of the zidane.jpg crop (3 vectors). The gallery lives in a temporary folder that is deleted on exit; the
real gallery in vision/targets is not read.

Every number comes from the pipeline's own Timings object (pipeline.py process(): health, detect, track, face,
lock, control, total, in ms). Nothing is timed here except through that object.

Machine load: other jobs share this computer, so ONNX Runtime is held to 2 intra-op threads (SessionOptions is
wrapped before any session is made) and OpenCV to 2 threads. The CoreML provider runs where onnxbase.py puts it.
"""
import json
import os
import platform
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import onnxruntime as ort  # noqa: E402

_SessionOptions = ort.SessionOptions


def _two_threads():
    o = _SessionOptions()
    o.intra_op_num_threads = 2
    o.inter_op_num_threads = 1
    return o


ort.SessionOptions = _two_threads      # onnxbase.py calls ort.SessionOptions() for every session it makes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "figures" / "record"))
sys.path.insert(0, str(ROOT / "vision"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

cv2.setNumThreads(2)

from cv_frames import crop43, iou  # noqa: E402  (same crops and the same detection-removal test as the display)
from pursuit.bytetrack import Track  # noqa: E402
from pursuit.config import Config  # noqa: E402
from pursuit.face import FaceAnalyzer  # noqa: E402
from pursuit.gallery import Gallery  # noqa: E402
from pursuit.pipeline import Pipeline  # noqa: E402

DATA = ROOT / "vision" / "tests" / "data"
OUT = HERE / "data" / "stage_timing.json"
FPS = 30.0
STAGES = ("health", "prep", "detect", "track", "face", "lock", "control", "total")
WARMUP = 10           # frames dropped from the start of each run


def run(pipe, frame, n, drop=()):
    """Feed `frame` n times on a 30 fps clock; frames in `drop` lose the followed man's detection (as cv_frames.py)."""
    real = pipe.detector
    last = {"box": None, "drop": False}

    def detector(img):
        ds = real(img)
        if last["drop"] and last["box"] is not None:
            ds = [d for d in ds if iou(d.xyxy, last["box"]) < 0.5]
        return ds

    pipe.detector = detector
    rows = []
    due = time.monotonic()
    for k in range(1, n + 1):
        last["drop"] = k in drop
        wait = due - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        grab = time.monotonic()
        due = grab + 1.0 / FPS
        r = pipe.process(frame, t_frame=grab)
        if r.lock.has_target and not last["drop"]:
            last["box"] = np.array(r.lock.xyxy, dtype=float)
        t = r.timings
        rows.append({"frame": k, "state": r.lock.state.value, "source": r.lock.source,
                     "face_ran": bool(t.face_ran), "tracks": len(r.tracks), "faces": len(r.faces),
                     **{s: round(float(getattr(t, s)), 4) for s in STAGES}})
    pipe.detector = real
    return rows


def bench_reid(pipe, frame, repeats=60):
    """The body channel's cost inside the lock. In the photo runs the lock never reaches it (the two men's boxes
    overlap, so a recent face read holds the lock), so the call the lock makes is timed directly: one
    PersonReID.embed_many over 1 and over 3 person boxes (lock.py _describe and _describe_many), on the 4 person boxes
    the detector finds in bus.jpg. Also the YUYV to BGR conversion a capture read performs on a 640 x 480 frame."""
    out = {}
    if pipe.reid is not None:
        boxes = [d.xyxy for d in pipe.detector(frame)][:4]
        for n in (1, 3):
            sel = boxes[:n]
            pipe.reid.embed_many(frame, sel)                     # warm
            ts = []
            for _ in range(repeats):
                t0 = time.perf_counter()
                pipe.reid.embed_many(frame, sel)
                ts.append((time.perf_counter() - t0) * 1e3)
            out[f"reid_embed_many_{n}_boxes_ms"] = summary([{"v": t} for t in ts], "v")
    yuyv = np.random.default_rng(0).integers(0, 256, (480, 640, 2), dtype=np.uint8)
    ts = []
    for _ in range(200):
        t0 = time.perf_counter()
        cv2.cvtColor(yuyv, cv2.COLOR_YUV2BGR_YUYV)
        ts.append((time.perf_counter() - t0) * 1e3)
    out["yuyv_to_bgr_640x480_ms"] = summary([{"v": t} for t in ts], "v")
    return out


def summary(rows, key):
    v = [r[key] for r in rows]
    if not v:
        return None
    v = sorted(v)
    return {"n": len(v), "median": round(statistics.median(v), 3),
            "p90": round(v[min(len(v) - 1, int(0.9 * (len(v) - 1) + 0.5))], 3),
            "min": round(v[0], 3), "max": round(v[-1], 3), "mean": round(statistics.fmean(v), 3)}


def main():
    cfg = Config()
    zid = cv2.imread(str(DATA / "zidane.jpg"))
    bus = cv2.imread(str(DATA / "bus.jpg"))
    z_frame, _ = crop43(zid, cx_frac=(150 + 480) / zid.shape[1])
    b_frame, _ = crop43(bus, cy_frac=0.585)

    scratch = Path(os.environ.get("ARCH_CV_SCRATCH", tempfile.gettempdir()))
    gdir = Path(tempfile.mkdtemp(prefix="pursuit_timing_gallery_", dir=str(scratch)))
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
            vecs.append(faces[-1].embedding)
        Gallery(str(gdir)).save("subject", np.stack(vecs))

        Track.reset_ids()
        pipe = Pipeline(cfg, target_name="subject", quiet=True)
        providers = {"detector": pipe.detector.session.provider,
                     "detector_model": os.path.relpath(pipe.detector.model_path, ROOT),
                     "face_roi": pipe.faces._roi_session().provider,
                     "face_roi_model": os.path.relpath(pipe.faces._roi_session().path, ROOT),
                     "arcface": pipe.faces.rec.provider,
                     "reid": pipe.reid.session.provider if pipe.reid is not None else None}
        searching = run(pipe, b_frame, 90)

        Track.reset_ids()
        pipe = Pipeline(cfg, target_name="subject", quiet=True)
        drop = set(range(120, 124))
        following = run(pipe, z_frame, 180, drop=drop)
        reid_bench = bench_reid(pipe, b_frame)
    finally:
        shutil.rmtree(gdir, ignore_errors=True)

    s_rows = searching[WARMUP:]
    f_rows = following[WARMUP:]
    locked = [r for r in f_rows if r["state"] == "LOCKED"]
    groups = {
        "searching_bus_4_people": s_rows,
        "following_all": f_rows,
        "locked_face_frames": [r for r in locked if r["face_ran"]],
        "locked_body_frames": [r for r in locked if not r["face_ran"]],
        "all_face_frames": [r for r in s_rows + f_rows if r["face_ran"]],
        "all_frames": s_rows + f_rows,
    }
    out = {
        "what": "per-stage times of vision/pursuit/pipeline.py Pipeline.process, ms, from its Timings object",
        "inputs": {"searching": "vision/tests/data/bus.jpg, 4:3 crop at 640 x 480, 90 frames, nobody enrolled in view",
                   "following": "vision/tests/data/zidane.jpg, 4:3 crop at 640 x 480, 180 frames, the man on the "
                                "right enrolled from the mirror image; his detection removed on frames "
                                f"{min(drop)} to {max(drop)}"},
        "pace_fps": FPS,
        "warmup_frames_dropped_per_run": WARMUP,
        "threads": "ONNX Runtime intra-op 2, inter-op 1; OpenCV 2",
        "machine": {"system": platform.system(), "release": platform.release(), "machine": platform.machine(),
                    "python": platform.python_version(), "onnxruntime": ort.__version__},
        "providers": providers,
        "states_following": {s: sum(1 for r in f_rows if r["state"] == s)
                             for s in ("SEARCHING", "LOCKED", "COASTING", "LOST")},
        "summary": {g: {s: summary(rows, s) for s in STAGES} for g, rows in groups.items()},
        "microbenchmarks": reid_bench,
        "frames": {"searching": searching, "following": following},
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    for g in ("searching_bus_4_people", "locked_face_frames", "locked_body_frames"):
        print(g, {s: out["summary"][g][s]["median"] for s in STAGES if out["summary"][g][s]})
    print("micro", {k: v["median"] for k, v in reid_bench.items()})
    print("providers", providers)
    print("states", out["states_following"])
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
