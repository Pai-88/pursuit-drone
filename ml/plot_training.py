#!/usr/bin/env python3
"""The real training run, benchmarked against the pretrained ArcFace.

    ml/.venv/bin/python ml/plot_training.py

Writes the data for two figures from `ml/runs/history.json` and
`ml/runs/eval.npz`, as CSV next to each figure in docs/media/:

  training_curves.csv    loss and accuracy per epoch — the actual run
  verification_bench.csv ROC of the trained model against ArcFace, on the
                         SAME pairs, plus the size vs accuracy comparison

The figures are drawn from those files by MATLAB (tools/figures/
training_curves.m, verification_bench.m); nothing here plots. Long format,
one value per row: panel, series, x, y.

Nothing here is illustrative. Every point is from the run recorded in
ml/runs/, and the ArcFace numbers are computed live on the same image pairs.
"""
from __future__ import annotations

import csv
import json
import os

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
RUNS = os.path.join(ROOT, "runs")
OUT = os.path.join(REPO, "docs", "media")


def num(v) -> str:
    """Full precision, so the CSV holds exactly the number that was computed."""
    return "" if v is None else repr(float(v))


def write_csv(path: str, rows: list[tuple]) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["panel", "series", "x", "y"])
        for panel, series, x, y in rows:
            w.writerow([panel, series, num(x), num(y)])


def series(panel: str, name: str, xs, ys) -> list[tuple]:
    return [(panel, name, x, y) for x, y in zip(xs, ys)]


def arcface_on_same_pairs(pairs, labels):
    """Score the SAME image pairs with the pretrained ArcFace.

    Caveat stated plainly: ArcFace expects 112x112 faces aligned by five
    landmarks. These are 62x47 LFW crops upscaled, with no landmark
    alignment, so this UNDERSTATES ArcFace — its published LFW number is
    99.8% under the proper protocol. It is still the right comparison to
    show, because it is the same input both models get.
    """
    try:
        import cv2
        import onnxruntime as ort
        from sklearn.datasets import fetch_lfw_people
    except ImportError as e:
        print(f"  (ArcFace comparison skipped: {e})")
        return None

    path = os.path.join(REPO, "vision", "models", "buffalo_l", "w600k_r50.onnx")
    if not os.path.exists(path):
        print("  (ArcFace comparison skipped: weights not fetched)")
        return None

    d = fetch_lfw_people(min_faces_per_person=10, resize=0.5, color=True)
    imgs = (d.images * 255).astype(np.uint8)

    opts = ort.SessionOptions(); opts.log_severity_level = 3
    sess = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name

    need = sorted({int(i) for p in pairs for i in p})
    emb = {}
    B = 64
    for s in range(0, len(need), B):
        chunk = need[s:s+B]
        batch = np.stack([
            cv2.resize(imgs[i], (112, 112), interpolation=cv2.INTER_CUBIC)
            for i in chunk]).astype(np.float32)
        batch = (batch - 127.5) / 127.5
        batch = np.transpose(batch, (0, 3, 1, 2))
        out = sess.run(None, {iname: np.ascontiguousarray(batch)})[0]
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
        for k, i in enumerate(chunk):
            emb[i] = out[k]

    s = np.array([float(emb[int(a)] @ emb[int(b)]) for a, b in pairs])
    order = np.argsort(-s); ls = labels[order]
    tpr = np.cumsum(ls) / max(labels.sum(), 1)
    fpr = np.cumsum(1 - ls) / max((1 - labels).sum(), 1)
    auc = float(np.trapezoid(tpr, fpr))
    ths = np.linspace(-1, 1, 401)
    acc = max(float(((s >= t) == labels).mean()) for t in ths)
    return dict(fpr=fpr, tpr=tpr, auc=auc, acc=acc)


def main() -> int:
    with open(os.path.join(RUNS, "history.json")) as f:
        H = json.load(f)
    E = np.load(os.path.join(RUNS, "eval.npz"))
    h = H["history"]
    ep = [r["epoch"] for r in h]

    # ------------------------------------------------------- training curves --
    d = H["dataset"]; m = H["model"]
    rows: list[tuple] = []
    rows += series("loss", "train", ep, [r["train_loss"] for r in h])
    rows += series("loss", "validation", ep, [r["val_loss"] for r in h])
    rows += series("accuracy", "train", ep, [r["train_acc"] for r in h])
    rows += series("accuracy", "validation", ep, [r["val_acc"] for r in h])
    # Validation went WORSE before it got better: the epoch of the worst
    # validation loss is recorded so the figure can mark it.
    vl = [r["val_loss"] for r in h]
    worst = int(np.argmax(vl))
    rows += [("meta", "worst_val_epoch", None, ep[worst]),
             ("meta", "train_identities", None, d["train_identities"])]
    p1 = os.path.join(OUT, "training_curves.csv")
    write_csv(p1, rows)

    # -------------------------------------------------- verification benchmark --
    v = H["verification"]
    rows = []
    rows += series("roc", "heldout", E["te_fpr"], E["te_tpr"])
    rows += series("roc", "seen", E["tr_fpr"], E["tr_tpr"])

    pairs = None
    af = None
    try:
        # Rebuild the exact held-out pairs to score ArcFace on them.
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "tfe", os.path.join(ROOT, "train_face_embed.py"))
        tfe = importlib.util.module_from_spec(spec); spec.loader.exec_module(tfe)
        rng = np.random.default_rng(tfe.SEED)
        X, y, names, tr, te, tr_ids, te_ids = tfe.load_identity_split(rng)
        # burn the same draws the training script made, so the pairs match
        _ = rng.permutation(len(tr))
        pairs, lab = tfe.make_pairs(y, te, rng)
        af = arcface_on_same_pairs(pairs, lab)
    except Exception as exc:
        print(f"  (ArcFace comparison skipped: {exc})")

    if af:
        rows += series("roc", "arcface", af["fpr"], af["tpr"])

    # size vs accuracy
    sizes = [m["mb_fp32"], 174.4]
    accs = [v["held_out"]["acc"] * 100, (af["acc"] * 100) if af else np.nan]
    rows += [("size", "mine", sizes[0], accs[0]),
             ("size", "arcface", sizes[1], accs[1]),
             ("meta", "auc_heldout", None, v["held_out"]["auc"]),
             ("meta", "auc_seen", None, v["seen_in_training"]["auc"]),
             ("meta", "auc_arcface", None, af["auc"] if af else np.nan)]
    p2 = os.path.join(OUT, "verification_bench.csv")
    write_csv(p2, rows)

    print(f"wrote {os.path.relpath(p1, REPO)}")
    print(f"wrote {os.path.relpath(p2, REPO)}")
    print("draw with tools/figures/training_curves.m, verification_bench.m")
    if af:
        # Cache it: plot_all.py needs the same number, and recomputing a
        # measurement in two places is how two figures come to disagree.
        with open(os.path.join(RUNS, "arcface.json"), "w") as fh:
            json.dump(dict(auc=af["auc"], acc=af["acc"], mb=174.4,
                           note="unaligned 62x47 LFW crops; published LFW "
                                "figure is 99.8% with landmark alignment"), fh, indent=2)
        print(f"\nArcFace on the same pairs: AUC {af['auc']:.4f}, "
              f"acc {af['acc']*100:.1f}%")
        print(f"Mine:                      AUC {v['held_out']['auc']:.4f}, "
              f"acc {v['held_out']['acc']*100:.1f}%  "
              f"({m['mb_fp32']} MB vs 174.4 MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
