#!/usr/bin/env python3
"""The numbers behind every plot worth having from the training run.

    ml/.venv/bin/python ml/plot_all.py

Twelve panels, four to a figure, all from recorded runs in ml/runs/. This
script computes the panel data and writes it as CSV next to each figure; the
figures themselves are drawn by MATLAB from that CSV (tools/figures/*.m), so
nothing here plots:

  ml_training.csv    loss · identity accuracy · LR schedule · generalisation gap
  ml_evaluation.csv  score separation · ROC · DET · threshold sweep
  ml_decisions.csv   data scaling · embedding width · size vs accuracy · calibration

The split is by QUESTION, not by convenience. The first figure asks whether the
optimiser worked. The second asks how good the resulting verifier is. The third
asks what to do next, which is the only one that changes an action.

A DET curve is included because this is a verification problem, and biometrics
reports DET rather than ROC: both error rates on log axes, where the operating
region actually has resolution. On an ROC the entire interesting part of a good
verifier is squashed into the top-left pixel.

Every CSV is long format, one value per row: panel, series, x, y. Rows with
panel "meta" carry a single constant (a threshold, an AUC) in y.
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


def main() -> int:
    H = json.load(open(os.path.join(RUNS, "history.json")))
    E = np.load(os.path.join(RUNS, "eval.npz"))
    A = json.load(open(os.path.join(RUNS, "ablations.json")))
    h = H["history"]; ep = [r["epoch"] for r in h]
    d, m = H["dataset"], H["model"]
    v = H["verification"]

    s_ = E["te_scores"]; lab = E["te_labels"].astype(int)

    # ------------------------------------------------------ fig 1: training --
    rows: list[tuple] = []
    rows += series("loss", "train", ep, [r["train_loss"] for r in h])
    rows += series("loss", "validation", ep, [r["val_loss"] for r in h])
    rows += series("accuracy", "train", ep, [r["train_acc"] for r in h])
    rows += series("accuracy", "validation", ep, [r["val_acc"] for r in h])
    rows += series("lr", "lr", ep, [r["lr"] for r in h])
    # The schedule explains the shape of the loss curve: the epoch where
    # validation loss falls furthest is marked on the schedule panel.
    vl = [r["val_loss"] for r in h]
    drop = int(np.argmax(np.array(vl[:-1]) - np.array(vl[1:]))) + 1
    gap = [r["train_acc"] - r["val_acc"] for r in h]
    rows += series("gap", "gap", ep, gap)
    rows += [("meta", "drop_epoch", None, ep[drop]),
             ("meta", "train_identities", None, d["train_identities"]),
             ("meta", "gap_peak", None, max(gap)),
             ("meta", "gap_final", None, gap[-1])]
    p1 = os.path.join(OUT, "ml_training.csv")
    write_csv(p1, rows)

    # ---------------------------------------------------- fig 2: evaluation --
    rows = []
    # Histogram counts are computed here, so the figure draws exactly these.
    bins = np.linspace(-0.6, 1.0, 45)
    c_diff, _ = np.histogram(s_[lab == 0], bins=bins)
    c_same, _ = np.histogram(s_[lab == 1], bins=bins)
    rows += series("hist", "different", bins[:-1], c_diff)
    rows += series("hist", "same", bins[:-1], c_same)
    rows += [("meta", "bin_width", None, bins[1] - bins[0]),
             ("meta", "thr", None, v["held_out"]["thr"]),
             ("meta", "auc_heldout", None, v["held_out"]["auc"]),
             ("meta", "auc_seen", None, v["seen_in_training"]["auc"]),
             ("meta", "test_identities", None, d["test_identities"]),
             ("meta", "pairs", None, len(lab))]

    rows += series("roc", "heldout", E["te_fpr"], E["te_tpr"])
    rows += series("roc", "seen", E["tr_fpr"], E["tr_tpr"])

    far = np.maximum(E["te_fpr"], 1e-4); frr = np.maximum(1 - E["te_tpr"], 1e-4)
    rows += series("det", "heldout", far, frr)
    i = int(np.argmin(np.abs(far - frr)))
    rows += [("det_eer", "eer", far[i], frr[i])]

    ths = np.linspace(-0.4, 1.0, 200)
    FAR = [(s_[lab == 0] >= th).mean() for th in ths]
    FRR = [(s_[lab == 1] < th).mean() for th in ths]
    ACC = [((s_ >= th) == lab).mean() for th in ths]
    rows += series("sweep", "false_accept", ths, FAR)
    rows += series("sweep", "false_reject", ths, FRR)
    rows += series("sweep", "accuracy", ths, ACC)
    p2 = os.path.join(OUT, "ml_evaluation.csv")
    write_csv(p2, rows)

    # ------------------------------------- fig 3: what to do next (4 panels) --
    rows = []
    ds = A["data_scaling"]
    rows += series("scaling", "acc_pct", [r["images"] for r in ds],
                   [r["acc"] * 100 for r in ds])
    es = A["embedding_width"]
    rows += series("width", "acc_pct", [r["emb"] for r in es],
                   [r["acc"] * 100 for r in es])

    # size vs accuracy, against the pretrained model
    afp = os.path.join(RUNS, "arcface.json")
    if os.path.exists(afp):
        af = json.load(open(afp))
        rows += [("size", "mine", m["mb_fp32"], v["held_out"]["acc"] * 100),
                 ("size", "arcface", af["mb"], af["acc"] * 100)]

    # calibration: is a similarity a probability?
    qs = np.quantile(s_, np.linspace(0, 1, 11))
    cx, cy = [], []
    for a, b in zip(qs[:-1], qs[1:]):
        sel = (s_ >= a) & (s_ < b)
        if sel.sum() >= 10:
            cx.append(float(s_[sel].mean())); cy.append(float(lab[sel].mean()))
    rows += series("calibration", "observed", cx, cy)
    rows += [("meta", "epochs", None, A["epochs"]), ("meta", "seed", None, A["seed"])]
    p3 = os.path.join(OUT, "ml_decisions.csv")
    write_csv(p3, rows)

    for p in (p1, p2, p3):
        print(f"wrote {os.path.relpath(p, REPO)}")
    print("draw with tools/figures/ml_training.m, ml_evaluation.m, "
          "ml_decisions.m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
