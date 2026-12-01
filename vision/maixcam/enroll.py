"""Enrol the person to follow through the aircraft's own camera.

Runs on the MaixCAM with the aircraft on the bench or the floor, props off.
The person stands about 3 m in front of the camera (the follow distance) and
turns slowly; the same face stage as the flight app (5 Hz full-resolution
head crops, the same quality gate) takes `--samples` readable faces at least
`--gap` s apart. Do it in two sessions or more, in different light (FRONTIER
step 12); a second session appends.

Rules (review items 35 and 19: RP-03, IDML-09, IDML-10, UX-10):
  * a consent reference is required and a line goes into the gallery's
    consent_log.csv before anything is saved; the operator confirms the
    person's written agreement at a prompt;
  * exactly one person in view, and one readable face in the head crop, on
    every sample (else the frame is skipped);
  * the samples are vetted: every sample's leave-one-out score against the
    others must reach the device's match threshold, or nothing is saved;
  * vectors are tagged "maixcam" and stay on the card. `--remove` deletes
    the identity and logs the withdrawal.

    python3 maixcam/enroll.py --config configs/maixcam_device.yaml \\
        --name NAME --consent-ref REF --height 1.75
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

import numpy as np                                               # noqa: E402

from pursuit import consent                                      # noqa: E402

DOMAIN = "maixcam"


def collect(read_frame, detect, crop_of, read_face, n: int, gap_s: float,
            max_frames: int = 3000, say=print) -> np.ndarray:
    """Up to n embeddings from frames with one person and one readable face,
    at least gap_s apart (frame time)."""
    out, last_t = [], None
    for _ in range(max_frames):
        frame = read_frame()
        people = detect(frame)
        if len(people) != 1:
            continue
        if last_t is not None and frame.exposure_s - last_t < gap_s:
            continue
        crop = crop_of(people[0].xyxy, frame.exposure_s)
        if crop is None:
            continue
        face, why = read_face(crop)
        if face is None or face.embedding is None:
            continue
        if not face.quality.ok:
            say(f"  unreadable ({face.quality.reason})")
            continue
        out.append(face.embedding.astype(np.float32))
        last_t = frame.exposure_s
        say(f"  sample {len(out)}/{n}")
        if len(out) >= n:
            break
    return np.stack(out) if out else np.zeros((0, 1), np.float32)


def save(gallery, name: str, vectors: np.ndarray, thres: float,
         consent_ref: str, scope: str, expires: str, height_m=None,
         append: bool = True) -> str:
    """Vet and store; raises ValueError (nothing saved) when a sample is
    not plausibly the same person."""
    if len(vectors) < 2:
        raise ValueError("fewer than 2 samples")
    pool = vectors
    if append and name in gallery:
        ident = gallery.identities[name]
        keep = [i for i, d in enumerate(ident.domains) if d == DOMAIN]
        if keep:
            pool = np.concatenate([ident.vectors[keep], vectors])
    bad = consent.worst_sample(pool, thres)
    if bad is not None:
        raise ValueError(f"sample {bad[0] + 1} scores {bad[1]:.2f} against "
                         f"the others (under {thres:.2f}): not plausibly "
                         f"one person")
    consent.log_event(gallery.directory, name, "enrol", consent_ref, scope,
                      True, expires)
    if append and name in gallery:
        return gallery.append(name, vectors, DOMAIN, height_m=height_m)
    return gallery.replace(name, vectors, DOMAIN, height_m=height_m)


def main(argv=None) -> int:                              # pragma: no cover
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--name")
    ap.add_argument("--consent-ref")
    ap.add_argument("--scope", default="enrol+follow")
    ap.add_argument("--expires", help="YYYY-MM-DD, default 90 days")
    ap.add_argument("--height", type=float, help="standing height, m")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--gap", type=float, default=0.6)
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--remove", metavar="NAME")
    args = ap.parse_args(argv)

    from maixcam.camera import PortraitCamera
    from maixcam.models import FaceStage, PersonDetector
    from maixcam.settings import load_settings
    from pursuit.facequality import FaceQualityConfig
    from pursuit.gallery import Gallery
    cfg, dev = load_settings(args.config)
    gallery = Gallery(dev.gallery, match_domains=(DOMAIN,))
    gallery.load_all()
    if args.remove:
        path = gallery.path_for(args.remove)
        if os.path.exists(path):
            os.remove(path)
        consent.log_event(gallery.directory, args.remove, "remove")
        print(f"removed {args.remove}, withdrawal logged")
        return 0
    if not args.name or not args.consent_ref:
        ap.error("--name and --consent-ref are required")
    reply = input(f"{args.name} has agreed in writing (ref {args.consent_ref})"
                  f" to be enrolled and followed by the aircraft, and is an "
                  f"adult [y/N] ").strip().lower()
    if reply != "y":
        print("cancelled: no consent")
        return 1
    expires = args.expires or (_dt.date.today()
                               + _dt.timedelta(days=90)).isoformat()
    cam = PortraitCamera(dev.camera)
    det = PersonDetector(dev.models.detector)
    faces = FaceStage(dev.models.face_detect, dev.models.face_feature,
                      FaceQualityConfig(min_px=float(cfg.face.min_face_px)))
    print(f"stand about 3 m from the camera, alone, and turn slowly")
    t0 = time.monotonic()
    vecs = collect(cam.read, det, cam.face_crop, faces.read, args.samples,
                   args.gap)
    print(f"{len(vecs)} samples in {time.monotonic() - t0:.0f} s")
    try:
        path = save(gallery, args.name, vecs, cfg.face.match_thres,
                    args.consent_ref, args.scope, expires, args.height,
                    append=not args.replace)
    except ValueError as exc:
        print(f"nothing saved: {exc}")
        return 1
    print(f"saved -> {path} (domain {DOMAIN}); consent logged")
    return 0


if __name__ == "__main__":                               # pragma: no cover
    raise SystemExit(main())
