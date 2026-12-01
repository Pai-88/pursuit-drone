"""VIS-001 on the device: the false-accept rate of the onboard face model.

The thresholds of the device profile (face.match_thres and veto_thres) are
placeholders until this runs. It embeds a folder of impostor faces with the
SAME face stage the flight app uses (maixcam/models.py: the MaixCAM face
detector and feature model, the same quality gate), scores each against every
enrolled person's device gallery with the gallery statistic (mean of the top
3), and reports per person and per group, with the 95 % bound counted over
distinct impostor people (review item 50, IDML-04; pursuit/fareval.py).

    # on the MaixCAM, impostor faces copied to the card, one folder per person
    python3 maixcam/far_eval.py --images /root/far/lfw --threshold 0.36 \\
        --config configs/maixcam_device.yaml --out /root/far/far.json

Only aggregate numbers are written. Embeddings stay in memory unless
--keep-embeddings is given (biometric data: the card only, never git). The
impostor set is not part of this repository (separately licensed photographs
of people who did not consent to being in it).

Pass criterion (FRONTIER step 12): 0 false accepts in the 24,110-face set at
the chosen threshold, the owner accepted on 90 of 100 frames or more at
3.0 m, and the two-person swap test of vision_ml.md section 5.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

import numpy as np                                               # noqa: E402

from pursuit.fareval import report                               # noqa: E402

EXTS = (".jpg", ".jpeg", ".png", ".bmp")


class _Whole:
    """A whole picture as a face crop (scale 1, origin 0)."""

    def __init__(self, image, bgr):
        self.image, self.bgr = image, bgr
        h, w = bgr.shape[:2]
        self.det_box, self.scale = (0.0, 0.0, float(w), float(h)), 1.0


def walk(root: str) -> list[tuple[str, str]]:
    """(path, person label = parent folder) for every picture under root."""
    out = []
    for d, _, files in os.walk(root):
        for fn in sorted(files):
            if fn.lower().endswith(EXTS):
                out.append((os.path.join(d, fn), os.path.basename(d)))
    return sorted(out)


def embed_all(items, load, to_bgr, faces) -> tuple[np.ndarray, list, dict]:
    """Embed one face per picture; counts of what was skipped and why."""
    embs, labels, skipped = [], [], {}
    for path, label in items:
        img = load(path)
        face, why = faces.read(_Whole(img, to_bgr(img)))
        if face is None or face.embedding is None or not face.quality.ok:
            reason = why or (face.quality.reason if face is not None
                             else "no face")
            skipped[reason.split()[0]] = skipped.get(reason.split()[0], 0) + 1
            continue
        embs.append(face.embedding.astype(np.float32))
        labels.append(label)
    arr = np.stack(embs) if embs else np.zeros((0, 1), np.float32)
    return arr, labels, skipped


def device_galleries(directory: str) -> dict:
    from pursuit.gallery import Gallery
    g = Gallery(directory, require_consent=True, match_domains=("maixcam",))
    g.load_all()
    out = {}
    for name, ident in g.identities.items():
        keep = [i for i, d in enumerate(ident.domains) if d == "maixcam"]
        if keep:
            out[name] = ident.vectors[keep]
    return out


def read_groups(path: str | None) -> dict | None:
    if not path:
        return None
    with open(path, newline="") as fh:
        return {r["person"]: r["group"] for r in csv.DictReader(fh)}


def main(argv=None) -> int:                              # pragma: no cover
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--images", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--threshold", type=float, required=True)
    ap.add_argument("--groups", help="CSV person,group (e.g. FairFace)")
    ap.add_argument("--out", default="far.json")
    ap.add_argument("--keep-embeddings", metavar="NPZ")
    args = ap.parse_args(argv)

    from maixcam import hal
    from maixcam.models import FaceStage
    from maixcam.settings import load_settings
    from pursuit.facequality import FaceQualityConfig
    cfg, dev = load_settings(args.config)
    faces = FaceStage(dev.models.face_detect, dev.models.face_feature,
                      FaceQualityConfig(min_px=float(cfg.face.min_face_px)))
    embs, labels, skipped = embed_all(walk(args.images), hal.load_image,
                                      hal.to_bgr, faces)
    galleries = device_galleries(dev.gallery)
    if not galleries or not len(embs):
        print("nothing to score: no consented device gallery or no faces")
        return 1
    out = report(galleries, embs, labels, args.threshold,
                 read_groups(args.groups))
    out["skipped"] = skipped
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
    if args.keep_embeddings:
        np.savez_compressed(args.keep_embeddings, embeddings=embs,
                            labels=np.array(labels))
    for name, r in out["persons"].items():
        print(f"{name}: {r['false_accept_people']} of "
              f"{out['impostor_people']} impostor people accepted, bound "
              f"{r['bound_people']:.2e}; genuine kept {r['genuine_kept']}")
    return 0


if __name__ == "__main__":                               # pragma: no cover
    raise SystemExit(main())
